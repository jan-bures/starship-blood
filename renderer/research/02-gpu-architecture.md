# 02 GPU path tracer architecture (Vulkan, RTX 4070 Ti)

Labels: **read** = I opened the source; **reported** = second hand; **estimate** = my reasoning. "Bench" = our own `bench/results/times.json`. Nothing was run for this report. Figures from other cards and scenes show direction, not what we will get.

## 1. Recommendation

Build **one ray generation shader that follows the whole path in a loop, with shader execution reordering (SER)**. Do not start with a wavefront renderer. Write path state and stages (trace, shade, sample light, scatter) as pure Blood functions over one small `PathState`, so a wavefront version can be generated later if measurements demand it.

| # | Step | Expected gain | Serves |
|---|---|---|---|
| 1 | Counters and timers from day one: rays, path segments, any-hit candidates, active threads, spilled bytes | None itself; makes the rest testable | both |
| 2 | Raygen loop, ray query, all solid geometry opaque, specialised pipeline | About Retina's speed: 1.3 / 3.7 / 13 ms per sample per pixel (orbit / day / engines) | film |
| 3 | SER with good keys, skipped while rays are coherent | Published path-tracing cases: 11 to 48 % less pass time; best case 3.7x | film |
| 4 | Live state at the reorder at most about 64 to 80 bytes | 15 % in the one clean published test | film; packing helps both |
| 5 | Flat loop: a finished path starts the next sample in the same thread | Estimate 0 to 20 %, most under the engines | film |
| 6 | Real triangles for gratings where possible, opacity micromaps for the rest | Large only where cut-outs are common (55 % in a jungle) | film |
| 7 | Heavy volumes in their own pass or hit group | Estimate; protects the solid-surface shader | film |
| 8 | Denoise frame N on async compute while frame N+1 is traced | Film throughput, not latency; estimate 10 to 25 % | film |

**What this means for 42 ms.** From the bench, one more sample per pixel costs Retina 1.3 ms (orbit), 3.7 ms (day) and 13 ms (engines). A 20 ms tracing budget therefore buys about 15, 5 and 1.5 samples. Architecture alone will not make the engine shot real time at high sample counts; better sampling and a denoiser well under 45 ms matter more (estimate).

## 2. Why Retina is 3 to 4 times faster than Cycles here

### What the bench shows
Fitting time = fixed + samples x cost between the 16 and 64 sample runs, without denoising:

| | Cycles ms per sample | Retina exact mode | Ratio | Cycles fixed part |
|---|---|---|---|---|
| day | 15.0 | 3.8 | 4.0 | 76 ms |
| engines | 33.9 | 13.1 | 2.6 | 91 ms |
| orbit | 5.9 | 1.3 | 4.7 | 36 ms |

Conclusions (estimate, from our data):
- **Start-up is not the main reason:** only 4 to 9 % of Cycles' 64-sample time.
- **Retina's shortcuts are not the reason.** `exacto` mode takes about the same time as the fast mode.
- **It is not noisier.** At 64 samples Retina has equal or lower error against its own reference in all three scenes. That says nothing about bias; the 4 % difference under the engines remains.
- **The gap shrinks as light gets more incoherent.** Both programs then probably pay the same bill for scattered traversal and memory misses.

### What the code shows
**Retina** (read, commit 45162c3, MIT). [`trazador.comp`](https://github.com/BenGFly/retina/blob/45162c36eaa3f85c84aa38f4a66269034b38cd85/shaders/trazador.comp) is a single file compiled three ways: compute, raygen, raygen with SER. Tracing uses inline ray queries even inside raygen; there are no hit shaders and recursion depth is 1. After each closest-hit query it calls `reorderThreadEXT(class, 6)`, where class is sky or the material index. Shadow rays do not reorder. A specialisation constant holds a bit mask that removes unused features. State stays in the shader's local variables; buffers are reached by address.

**Cycles 5.2** (read, tag v5.2.0) is a wavefront renderer:
- [`path_trace_work_gpu.cpp`](https://github.com/blender/cycles/blob/v5.2.0/src/integrator/path_trace_work_gpu.cpp): the CPU repeatedly picks the kernel with the longest queue, launches it, copies the counters back and **waits**. The [OptiX queue](https://github.com/blender/cycles/blob/v5.2.0/src/device/optix/queue.cpp) also synchronises before every OptiX launch.
- The [pool](https://github.com/blender/cycles/blob/v5.2.0/src/device/cuda/queue.cpp) is at least 1,048,576 paths, about half of one 1080p sample. [State](https://github.com/blender/cycles/blob/v5.2.0/src/kernel/integrator/state_template.h) lives in video memory, roughly 150 bytes per path by my count, plus shadow state, sorting and compaction.
- [`bvh.h`](https://github.com/blender/cycles/blob/v5.2.0/src/kernel/device/optix/bvh.h) sets `ENFORCE_ANYHIT` on ordinary closest-hit and shadow rays. Any-hit code checks visibility and self-intersection, **even for opaque geometry**. Our Retina scenes stay opaque and finish traversal in hardware.
- Materials run through a general node interpreter, and the state supports many features our scenes do not use.
- I found no `optixReorder` call in the files I read, nor in a code search of the repository. Cycles sorts by shader in software.

### Likely causes, in order (estimate; not separated by measurement)
1. Forced any-hit calls interrupt hardware traversal in Cycles.
2. Path state goes through video memory at every stage, and the CPU waits between launches.
3. General shading against a small specialised shader.
4. SER in Retina, instead of a software sort.
5. Slightly shorter paths: Retina's survival probability after the third bounce is the largest throughput component (at most 0.95); Cycles uses its square root.

Against this, Retina can cast separate shadow rays to the sun, the sky and an emitting triangle at one hit, so it is not simply tracing fewer rays per hit. **The advantage belongs to simplified materials.** It will shrink as we add frost, soot, bump, volumes and true motion blur.

## 3. State of the art and measurements

### Megakernel, wavefront or SER

| Source | Hardware | Result | Limits |
|---|---|---|---|
| [Laine, Karras, Aila 2013](https://research.nvidia.com/sites/default/files/publications/laine2013hpg_paper.pdf) (read) | Tesla K20 | Wavefront 36 to 221 % faster; 212 bytes per path; structure-of-arrays 80 % faster than array-of-structures | Before RT cores and SER; expensive materials |
| [Padilla, Webster, Kim 2026](https://arxiv.org/abs/2605.27323) (read) | RTX 3060 Ti, Vulkan ray query | Wavefront 13.58 ms, megakernel 15.47 ms (14 % by these figures; the paper says 16 %) | One scene, student-scale project, card cannot reorder |
| [Khronos SER article](https://www.khronos.org/blog/boosting-ray-tracing-performance-with-shader-execution-reordering-introducing-vk-ext-ray-tracing-invocation-reorder) (read) | Card not stated | vk_gltf_renderer 38.34 to 20.02 ms; one shared hit shader, no hint; coherence 23 to 54 % | One scene |
| Same article, Black Myth: Wukong | **RTX 4070 Ti** | ReSTIR GI pass 15.10 to 4.08 ms | Many complex materials; the article calls it close to a perfect case |
| [Indiana Jones, Bavoil 2025](https://developer.nvidia.com/blog/path-tracing-optimization-in-indiana-jones-shader-execution-reordering-and-live-state-reductions/) (read) | RTX 5080, Vulkan | SER alone -11 %; after cutting spilled state from 222 to 84 bytes, -24 % | Short paths |
| [RE Engine, GDC 2026](https://wccftech.com/re-engine-path-tracing-ser-restir-gi-dlss-rr/) (reported) | RTX 5090, 4K | Compute wavefront 21 ms, 17.7 after cheaper sampling; first SER port 23.5; SER on 20.8; bindless about 16.9; newer driver 13.3 | Press report of a talk; steps are mixed |
| [Photon transport 2026](https://arxiv.org/abs/2608.21396) (read) | RTX 4090, OptiX | 14.5x; reordering every 4th bounce slightly better than every bounce | Extreme path-length spread; 3x of it came from pipeline settings alone |

I found **no controlled comparison on Ada of a well-tuned wavefront path tracer and a well-tuned SER one**. My choice rests on the SER results, on Retina, and on lower complexity. The RE Engine case is the warning: SER did not beat wavefront until instruction-cache stalls were fixed.

[Meister et al. 2020](https://arxiv.org/abs/2506.11273) (read; on arXiv since 2025) sorted rays before tracing on an RTX 2080 Ti. Tracing became 1.3 to 2.0x faster, but sorting usually ate the gain.

### RTXPT
NVIDIA's [RTXPT](https://github.com/NVIDIA-RTX/RTXPT) (read, October 2026) uses the same basic shape: a raygen loop, inline query, conversion to a hit object, reorder, then a hit shader. Useful details:
- The path payload is **80 bytes**: throughput and radiance in 16-bit floats, flags and counters packed.
- Reordering starts only after the path's first scatter, not at the first hit.
- The hint is **one bit**: will this path end at the next bounce? Misses are shaded inline before reordering.
- Its README says SER and micromaps on Vulkan are still in progress, so copy the design, not the Vulkan path. Its licence is NVIDIA's own; do not copy code.
- Version notes credit about 20 % to a group of changes including overlapping the denoiser with the next frame on async compute.

### Vendor guidance
- **[NVIDIA](https://developer.nvidia.com/blog/best-practices-for-using-nvidia-rtx-ray-tracing-updated/)** (read): mark geometry opaque; keep payloads small; for divergent shading use the ray tracing pipeline, not inline queries in compute; avoid long thin triangles and overlapping instance boxes. Our trusses have both problems.
- **[AMD](https://gpuopen.com/learn/rdna-performance-guide/)** (read): inline tracing in compute, 8x4 groups, one active query, little shared memory.
- **[Intel](https://www.intel.com/content/www/us/en/developer/articles/guide/real-time-ray-tracing-in-games.html)** (read through an extraction tool): prefers the pipeline, since inline queries bypass its sorting hardware.
- **[Evolve benchmark](https://www.evolvebenchmark.com/blog-posts/inline-vs-pipeline-ray-tracing)** (read): inline and pipeline are similar on RTX 5070 Ti and Arc B580; pipeline is much better on RX 9070 XT.

Keep a compute fallback, as Retina does; it costs one compile flag.

### Any-hit and opacity micromaps
In the [Indiana Jones vegetation scene](https://developer.nvidia.com/blog/path-tracing-optimizations-in-indiana-jones-opacity-micromaps-and-compaction-of-dynamic-blass) (read, RTX 5080), micromaps cut the main pass from 7.90 to 3.58 ms. Compacting moving acceleration structures saved 41 % of their memory. `VK_EXT_opacity_micromap` was promoted to KHR in Vulkan 1.4.351, May 2026 (reported). Ada accelerates micromaps in hardware. For regular gratings, geometry is simpler and exact; use micromaps when holes are tiny, numerous and seen by many secondary rays.

## 4. What not to do

- **No CPU round trip per bounce.** If we build a wavefront, use indirect dispatch and GPU counters only.
- **No reorder before shadow rays or at coherent first hits.** NVIDIA's [SER white paper](https://developer.nvidia.cn/sites/default/files/akamai/gameworks/ser-whitepaper.pdf) (read) warns against both.
- **No any-hit for self-intersection.** Offset the origin instead.
- **No single shader with every feature.** Volumes, plasma and procedural noise enlarge code and registers even for steel pixels.
- **No pipeline per material either.** Start with a few classes: steel, tile, general, volume.

## 5. Traps and details

**State layout, about 44 bytes** (estimate, a starting point): origin 12; direction octahedral 4; throughput 3 x 16-bit 6; radiance 3 x 16-bit 6; scattering pdf 32-bit 4; bounce and flags 4; sample index 4; medium and ray cone 4. Rebuild the pixel from the launch index. Write denoiser features at the first suitable hit; do not carry them.
- 16-bit floats stop at 65,504 and have about 11 bits of precision. Scale by exposure and keep a 32-bit reference mode, or the hard sun will clip.
- Do not put pdfs of sharp metal lobes in 16 bits.
- Retina keeps origins, throughput, radiance, albedo, normal and several accumulators live over the reorder. That is a visible place to beat it (estimate; its spill size is unmeasured).

**Reorder key.** Bits only express our knowledge; the shader in the hit object has priority. Highest bit: path ends now. Then two or three bits for expensive branches (volume, tile, coat). Avoid a raw material index: Retina's 6 bits must fold together scenes with more than 63 materials. Without a hit object the implementation also loses hit location. Compare `reorderThreadEXT(hint, bits)` with `hitObjectRecordFromQueryEXT` plus hint. Use the same bit count in all threads (SER white paper).

**Where it works.** `reorderThreadEXT` is allowed only in raygen. Check the reported reordering hint, not just the extension: older RTX cards accept it as a no-op. The EXT version entered NVIDIA's [beta Linux driver](https://developer.nvidia.com/vulkan-driver) 580.94.10 in November 2025 (read).

**Subgroups.** Membership changes at a reorder, so never carry a ballot or "first lane" value over it. Useful for compacting queues and summing counters.

**Long tails.** Our bench shows one sample costs the same whether 1 or 64 are requested, so Retina gains nothing from batching. In a nested loop, threads can wait for the slowest path. A flat loop is `trace; reorder; shade; if dead: store, start next sample`. Laine found only 1 to 5 % from regeneration in a megakernel without reordering, so test before believing more. Limit samples per dispatch to avoid driver timeouts.

**Specialisation.** Use constants for features, bounce type limits and debug counters; cache pipelines on disk. Watch instruction count: the RE Engine report describes 24,000 instructions causing stalls, reduced to 12,000 with bindless access. Our Blood translator should print code size per variant.

**Memory.** Fetch 12 to 16 bytes per material decision first, full vertices later. Pack normals and tangents; use a separate position fetch. For path queues use structure-of-arrays; for data read together at one hit use compact 16 or 32 byte records. Compact acceleration structures: Retina does not request it (read).

**Compiler.** Retina's [build script](https://github.com/BenGFly/retina/blob/45162c36eaa3f85c84aa38f4a66269034b38cd85/shaders.ps1) notes that `spirv-opt -O` made texture reads return zero in the SER variant on an RTX 5070 (read). Validate SPIR-V, compare optimised and unoptimised pictures, and test compute against SER for identical statistics.

**Profiling.** In Nsight Graphics GPU Trace, read predicated-on active threads per warp, ray tracing live state, L1 and L2 traffic, RT core load and instruction stalls. High coherence with high L2 traffic points to memory or spills. Lock clocks and alternate A and B.

## 6. Open questions and tests

Run each at 1, 4 and 16 samples in day, engines and orbit, 1080p, denoiser off, clocks locked, with ray and segment counts recorded.

1. **Does SER help our scenes?** Retina already offers compute, raygen and raygen+SER. Compare all three first; this costs almost nothing. Expect most in engines, perhaps a loss in orbit.
2. **Which key?** None, end bit, class, material, hit object, and first-bounce skipping.
3. **Live state:** 44, 80 and 160 bytes, by adding dummy fields.
4. **Flat or nested sample loop,** especially under the engines.
5. **Any-hit cost:** mark all geometry non-opaque and accept every hit. If day slows by a large factor, the main Cycles explanation is supported.
6. **Is wavefront better with real materials?** Build only trace, sort and shade stages, with frost and tile noise enabled. Switch if it wins by more than 15 % in two scenes.
7. **Gratings:** triangles, any-hit and micromaps on the tower close-up.
8. **Async denoising:** measure frame rate over 24 frames, not single-frame delay; both jobs share shader cores and bandwidth.
9. **The 4 % darkness:** Retina ends a path when a sampled direction falls behind the geometric surface (read). Count the lost throughput under the engines; this is one candidate, not a diagnosis.

**Not established:** the exact split of the Cycles gap, any spill figures for Retina, and AMD's current SER driver state. WebGPU limits belong to another report.

## 7. Sources

Main sources are linked where used. Also read: [SER proposal, Vulkan](https://docs.vulkan.org/features/latest/features/proposals/VK_EXT_ray_tracing_invocation_reorder.html); [Microsoft on SER, 2026](https://devblogs.microsoft.com/directx/shader-execution-reordering/) (its 40 and 90 % gains are a synthetic test); [Ada white paper](https://images.nvidia.com/aem-dam/Solutions/geforce/ada/nvidia-ada-gpu-architecture.pdf); [Falcor path tracer](https://github.com/NVIDIAGameWorks/Falcor/blob/master/Source/RenderPasses/PathTracer/TracePass.rt.slang) (four-bit hint). Reported only: [Vulkan 1.4.351 micromaps](https://www.igorslab.de/en/vulkan-1-4-351-opacity-micromaps-ray-tracing/).
