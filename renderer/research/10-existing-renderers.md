> **Note, 24 December 2026:** the engine targets below (400 and 210 ms) are slower than Retina already is at the same error. Use the table in `11-synthesis.md`.

# Existing renderers, the limits of the RTX 4070 Ti, and what it takes to beat them

Marks: **read** = I opened the source; **reported** = second hand; **estimate** = my reasoning; **brief** = our own measurements in `00-brief.md`.

## 1. Recommendation

**"The most optimised renderer ever written" cannot be shown, because nobody has a neutral ranking.** What we can defend is: *the lowest measured time to a stated error on our three scenes, on one named card, against tuned Cycles and Retina.* I propose that as the goal.

Tracing speed is probably not where the big win is. Retina's numbers already sit inside the range of incoherent ray rates I would expect from this card (section 3). The gain must come from **fewer rays for the same error, less memory traffic per ray, and a cheaper denoiser**.

| Order | Build | Expected gain (estimate unless marked) | Serves |
|---|---|---|---|
| 1 | Measuring rig first: rays per path, ns per ray, bytes per path, error against a converged reference | None directly; every later claim needs it | both |
| 2 | Compact ray tracing pipeline with shader execution reordering (SER), small live state, compiled only for our materials, opacity micromaps for gratings | 1.2 to 1.5x in divergent scenes; more where gratings dominate | film |
| 3 | Better sampling: exact sun and sky sampling, guided metal bounces, blue-noise sequences, per-pixel sample allocation | 1.5 to 3x fewer samples | film |
| 4 | Own denoiser on the GPU, no copies, using several frames | 45 ms to 10 to 15 ms, and fewer samples | film; small version for browser |
| 5 | Reuse between frames, with disocclusion and glossy tests | 1.5 to 3x fewer samples; less on polished metal | both |
| 6 | World-space light cache, only after the first rough bounce, filled across the shot | Up to 2x under the engines, small elsewhere | both: baked output feeds the browser |

**Targets, 1080p, 4070 Ti, simplified materials as in the brief:**

| | pad | under engines | orbit |
|---|---|---|---|
| Cycles, 64 spp + denoise (brief) | 1,100 ms | 2,300 ms | 490 ms |
| Retina, 64 spp + denoise (brief) | 280 ms | 870 ms | 140 ms |
| **Commit**: 32 spp + 15 ms, same error as Cycles at 64 | 130 ms (8x Cycles) | 400 ms (6x) | 75 ms (7x) |
| **Aim**: 16 spp + 15 ms, same error | 75 ms (15x) | 210 ms (11x) | 45 ms (11x) |
| **Preview**: 42 ms per frame, lower quality | about 7 spp | about 2 spp | about 15 spp |

These rows are arithmetic from Retina's 1 spp times, not predictions of finished code. The condition "same error" carries all the difficulty. Full film materials, motion blur and volumes come on top. Until measured, plan 0.2 to 0.7 s per film frame, against 1.9 to 6.7 s in Cycles (estimate).

Final-quality film at 24 fps is **not a defensible promise** for the engine scene.

## 2. State of the art

### Production renderers

| Renderer | Design | Published evidence | Lesson |
|---|---|---|---|
| [RenderMan XPU](https://graphics.pixar.com/library/RenderManXPU) (Christensen et al., HPG 2025) | Wavefront; CPU and GPU share most code; sorts rays and hits | **Read**: 4.9 to 9.7x over its older CPU renderer on five characters (RTX A6000 vs 31 CPU cores). 176 Mrays/s for occlusion rays, using CUDA, not the RT cores | Early OptiX was rejected because motion blur and custom shapes fell off the hardware path. Volumes gained only 3.4x. Many lights were named the most important missing feature |
| [Hyperion](https://media.disneyanimation.com/uploads/production/publication_asset/177/asset/a.pdf) (Burley et al., 2018) | Sorted batches of up to 33 million rays | **Read**: poor scaling beyond 16 cores, starved batches on long paths | Two automatic level-of-detail systems and a shading LOD were removed: artefacts, no real speed gain. Biased cones were dropped because errors were hard to reason about |
| [Manuka](https://jo.dreggn.org/home/2018_manuka.pdf) (Fascione et al., 2018) | Shades all vertices **before** tracing; spectral | **Read**: 32.6 path vertices per shaded vertex in converged renders; 4x over shade-on-hit in a complex scene | Pre-evaluating materials pays when materials are heavy. Slow for look development |
| [MoonRay](https://docs.openmoonray.org/user-reference/execution-modes/) | Vectorised CPU; GPU only intersects rays | **Read**: no benchmark given; more than two motion samples unsupported on GPU. [1.3 to 2.3x](https://diglib.eg.org/handle/10.1145/3105762-3105768) from vectorising (**reported**) | A co-processor design limits the gain |
| Cycles | Wavefront, sorted by shader, OptiX | [Design notes](https://docs.google.com/presentation/d/13Zo2gafKyIFEyZCBucEfFHrrrwz9RBQoIImC6nBCgEE/htmlpresent) (**read**): target of about 512 bytes of state per path | General materials cost memory. Branched path tracing was removed in Cycles X |
| [Karma XPU](https://www.sidefx.com/docs/houdini/solaris/karma_xpu.html) | OptiX plus Embree | **Read**: no absolute numbers; first shader compile 1 to 2 minutes; texture eviction slows it greatly | Keep everything within 12 GB |
| [Unreal path tracer](https://dev.epicgames.com/documentation/en-us/unreal-engine/path-tracer-in-unreal-engine) | One dispatch per bounce, compacted up to bounce 6, then a loop | **Read**: albedo above 0.8 warned against as slow; animation denoiser uses neighbouring frames | A hybrid of compaction and loop is worth copying |

For Arnold GPU, Redshift, Octane, V-Ray GPU and Unity I could not open useful primary architecture or absolute performance pages. I make no ranking of them.

### Research and open renderers

- **[LuisaRender](https://www.cs.ucr.edu/~ygu/papers/SIGASIA22/LuisaRender.pdf)** (Zheng et al., 2022, **read**): 5 to 11x faster than pbrt-v4 and 4 to 16x faster than Mitsuba 3. On an RTX 3080 Ti, wavefront brought little or was *slower* than one large kernel, except where shading was heavy. On an M1 Max without ray tracing hardware it doubled speed. Beating pbrt or Mitsuba is therefore a weak claim.
- **[Dr.Jit](https://arxiv.org/pdf/2202.01284)** (Jakob et al., 2022, **read**): the engine under Mitsuba 3, with specialised kernels per scene. Geometric mean 2.14x over pbrt-v4 on an RTX A6000. Supports compiling for one scene.
- **[RTXPT 1.9](https://github.com/NVIDIA-RTX/RTXPT)** (2026, **read**): NVIDIA's successor to the Falcor path tracer. About 20 % over 1.8.1 by its own statement, partly by overlapping denoising with the next frame's tracing. Its Vulkan SER and micromap support is still marked in progress.
- **[ReSTIR PT Enhanced](https://research.nvidia.com/labs/rtr/publication/lin2026restirptenhanced/)** (Lin, Kettunen, Wyman, 2026, **read**): 1080p on an RTX 5880 Ada; 37.1 to 12.6 ms and 50.0 to 16.4 ms in two scenes, with lower error. The authors say its bias flattens convergence, and that for noise-free unbiased images, accumulation with temporal reuse off is usually more efficient. Good for preview, doubtful for final frames.
- **[kajiya](https://github.com/EmbarkStudios/kajiya)** (**read**): hybrid with an irradiance cache; archived in June 2026.
- **[Retina](https://github.com/BenGFly/retina)** (2026, **read**, MIT): in its author's test on a Tesla T4 it beats Cycles at equal time in two diffuse interiors but **loses on glossy spheres**, because merging neighbouring frames hurts there. At equal samples without denoising, Cycles had less error in all 19 test scenes. So Retina wins by throughput and its sampling can be beaten. Metal is our main material, so this is the most relevant warning here.

### Games

- **Cyberpunk 2077** ([Chips and Cheese](https://chipsandcheese.com/2023/05/07/cyberpunk-2077s-path-tracing-update/), 2023, **read**): path tracing pass 26.4 ms at 1080p on an RTX 4070, with only 11.6 of 32 threads active on average. NVIDIA's [white paper](https://images.nvidia.com/aem-dam/Solutions/geforce/ada/nvidia-ada-gpu-architecture.pdf) states up to 44 % from SER in this game (**read**, vendor).
- **Indiana Jones** (RTX 5080, tracing at 1080p, **read**, vendor): [SER](https://developer.nvidia.com/blog/path-tracing-optimization-in-indiana-jones-shader-execution-reordering-and-live-state-reductions/) gave 11 % at first and 24 % after spilled state fell from 222 to 84 bytes. [Opacity micromaps](https://developer.nvidia.com/blog/path-tracing-optimizations-in-indiana-jones-opacity-micromaps-and-compaction-of-dynamic-blass) cut the main pass from 7.90 to 3.58 ms in a jungle.
- **MegaLights** ([Narkowicz, Costa, 2025](https://www.advances.realtimerendering.com/s2025/content/MegaLights_Stochastic_Direct_Lighting_2025.pdf), **read**): direct light from 941 area lights in 5.5 ms at 1080p, 1 spp, on a PS5.
- **id Tech 8** ([Sousa, 2025](https://www.advances.realtimerendering.com/s2025/content/SOUSA_SIGGRAPH_2025_Final.pdf), **read**): cached global illumination in roughly 1.7 to 2.1 ms across its test platforms. This is what caching buys if approximation is accepted.
- **Denoising**: [NRD](https://github.com/NVIDIA-RTX/NRD) takes 2.55 to 3.25 ms at 1440p on an RTX 4080 (**read**, vendor). Scaling by pixels and bandwidth gives about 2 to 2.6 ms for us (estimate). It is not film quality, but shows that 45 ms is not a law of nature.

### Independent tests at equal quality

I found one real attempt: [Blender Guru, 2022](https://www.blenderguru.com/posts/2022/1/27/which-3d-render-engine-is-the-fastest) (**read**), noise matched against a clean reference for eight engines. On GPU the winner changed with the scene: Octane for global illumination, E-Cycles for subsurface, Redshift for volumes, V-Ray for the interior. The page does not state the hardware, and all versions are obsolete. A [2026 render farm study](https://superrendersfarm.com/article/render-farm-gpu-benchmark-methodology-2026) and [Techgage](https://techgage.com/print/mid-2021-gpu-rendering-performance) compare cards, not renderers. I found **no current equal-quality comparison**.

## 3. Upper limits of the RTX 4070 Ti

**Data.** 7,680 cores, 2.61 GHz, 12 GB, 192-bit, 93 RT-TFLOPS ([NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4070-4070ti/), **read**). Bandwidth 504 GB/s and 60 RT cores ([Wikipedia](https://en.wikipedia.org/wiki/GeForce_40_series), **read**; it lists the bandwidth under the card's original name). 48 MB L2 ([Wccftech](https://wccftech.com/review/nvidia-geforce-rtx-4070-ti-12-gb-ada-review-relaunching-the-unlaunched/2/), **read**). NVIDIA staff say no official gigaray numbers exist since Turing ([forum](https://forums.developer.nvidia.com/t/what-is-the-performance-of-the-rtx-4090-measured-in-gigarays/358704), **read**).

**Ray rate.** The best measurement I found is [Meister et al., 2020](https://arxiv.org/pdf/2506.11273) (**read**) on an RTX 2080 Ti in DirectX, unsorted:

- secondary rays: 655 Mrays/s (Bistro, 2.8 million triangles) to 2,436 Mrays/s (simpler rooms)
- shadow rays: 1,805 to 4,345 Mrays/s

The 2080 Ti was advertised at about 10 Grays/s, so incoherent rays reached 7 to 24 % of that.

Transfer to our card (**estimate**): bandwidth ratio 504 / 616 = 0.82; RT-TFLOPS ratio 93 / 42.9 = 2.17.

- Bistro-like secondary rays: 0.655 x 0.82 to 2.17 = **0.54 to 1.4 Grays/s**
- Easier scenes: 2.436 x 0.82 to 2.17 = **2.0 to 5.3 Grays/s**

Working assumption: 1 to 3 Grays/s incoherent, without heavy shading.

**What Retina already does.** 1920 x 1080 = 2.074 million paths per spp.

| | Time (brief) | Paths/s | If a path has | Rays/s | Memory budget per path at 504 GB/s |
|---|---|---|---|---|---|
| pad | 3.6 ms | 576 M | 3 to 5 rays | 1.7 to 2.9 G | 875 bytes |
| engines | 12 ms | 173 M | 8 to 16 rays | 1.4 to 2.8 G | 2,920 bytes |
| orbit | 1.8 ms | 1,152 M | 1.5 to 3 rays | 1.7 to 3.5 G | 438 bytes |

The rays per path are my guess. If they hold, Retina is already near the expected rate and nobody will trace 5x faster on this card. **Counting them is the most valuable first experiment.** If the true count is 4 under the engines, there is a large gain left in tracing.

**Memory argument against large queues.** Reading and writing 128 bytes of path state per bounce costs 8 bounces x 2 x 128 = 2,048 bytes per path. That is 70 % of the engine scene's *entire* bandwidth budget, before any BVH access. A 48 MB L2 holds 375,000 such states, fewer in practice. So either keep state in registers with SER, or work in tiles of well under 300,000 paths.

**Rays per frame.**

| Rate | in 27 ms (preview) | in 100 ms | in 250 ms |
|---|---|---|---|
| 1 Gray/s | 13 rays/pixel | 48 | 121 |
| 2 Grays/s | 26 | 96 | 241 |
| 3 Grays/s | 39 | 145 | 362 |

27 ms is 42 minus an assumed 10 for denoising, 3 for post-processing and 2 for scene updates. It gives 27 / 3.6 = 7.5 spp on the pad, 2.25 under the engines and 15 in orbit.

**Where time goes against Cycles.** Subtracting 45 ms of denoising from both: pad 1,055 / 230 = 4.6x, engines 2,255 / 768 = 2.9x, orbit 445 / 115 = 3.9x tracing advantage for Retina. The remaining factor to 10x must come from samples.

## 4. The advantage of one known scene and one film

- **Compile only what exists.** Fixed materials, no node interpreter, separate pipelines per shot, 16-bit values where checked.
- **Evaluate procedural materials once.** Manuka's reuse ratio shows why. Bake soot, frost and tile variation per surface point; keep fine brushed detail as a filtered roughness, not as noise.
- **Known lights.** Trace the sun disk explicitly. Tabulate sky, exhaust and plasma for importance sampling. A few engine lights need no general many-light system.
- **Light cache, with arithmetic.** 10 million surface cells x 16 bytes = 160 MB. Filling each cell with 64 paths at the engine rate takes 640 M / 173 M = 3.7 s. Spread over a 240-frame shot this is **15 ms per frame**. With 1,024 paths it is 59 s, or 247 ms per frame, which is no longer worthwhile. The cache must therefore be coarse, demand-driven and used only after a rough bounce. Moving parts or changing exhaust shorten its life.
- **Both time directions.** An offline film may use past *and* future frames; games cannot. Five perfectly matching frames give at most 5x the samples; I assume 1.5 to 3x after rejections.
- **Overlap work.** Denoise frame N while tracing N+1. This improves film throughput, not latency.
- **Spend per shot.** Choose sample counts per shot from measured error.

If all pre-computation takes P seconds for F frames, report **P/F added to every frame**. Hiding it would be cheating.

## 5. What not to do

- Do not build a full wavefront renderer by default. Evidence on RT hardware is mixed.
- Do not sort rays yourself. Meister et al. gained 1.3 to 2.0x in tracing but **lost overall** on RTX because moving the data cost more.
- Do not make final frames depend on ReSTIR before testing correlation and flicker.
- Do not build automatic geometry LOD; Hyperion removed it twice. A manual LOD per shot is fine.
- Do not cache light on brushed or polished metal.
- Do not claim victory from equal spp, denoised beauty shots or another vendor's percentages.

## 6. Traps

- **Error arithmetic:** unbiased variance falls as 1/N, so half the RMS error costs 4x samples. Efficiency = 1 / (MSE x time). Clamping, caches and denoisers break this rule.
- **Bias:** Retina's missing 4 % under the engines is an error floor. No sample count removes it. Check bounce limit, clamping, roulette, metal energy compensation and light cache separately.
- **SER** helps only after live state is small. Test tracing, reordering and shading as separate steps.
- **Motion blur** may lose hardware speed with more than two time steps. Test it early; our timings exclude it.
- **Volumes** have uneven step counts and starve batches; RenderMan XPU names this as unsolved.
- **Licences:** Retina is MIT, OIDN Apache 2.0, LuisaRender BSD-3; NVIDIA SDKs have their own terms. I did not research patents.

## 7. Fair claim protocol

1. Freeze three scenes plus one moving shot each. Same geometry, camera, light, bounces and matched materials.
2. Make a converged reference **per renderer** and first check that references agree within 1 %. Otherwise compare each with its own and state the difference.
3. Tune each competitor honestly, including adaptive sampling, and publish the settings.
4. Report linear-light relative MSE (robust), FLIP and a temporal error after motion compensation, for raw and denoised images.
5. Plot error against time at 4 to 1,024 spp; compare times at equal error, with at least five seeds.
6. Count tracing, denoising, scene updates and P/F. State load and compile time separately. Give card, driver, power limit and median plus 95th percentile.
7. Suggested wording: *"On these three scenes and this card, N times faster than Cycles 5.2 at equal error."*

## 8. Open questions and tests

| Question | Test |
|---|---|
| Real rays per path and Grays/s? | Counters per ray type; then empty shading, same rays |
| Limited by RT cores, shading or memory? | Vary memory clock, shading complexity and state size separately |
| Does SER help simple metal? | On/off, sorted by material and by roughness, engine scene |
| Do 16 spp with our methods equal 64? | Error-time curves; highlights and trusses judged separately |
| Does frame reuse help brushed steel? | Moving pad shot; 0, 1 and 2 neighbours per side |
| Does the light cache pay? | Engine scene, with P/F included |
| What do real materials cost? | Full film scene with procedural versus baked materials |

**Biggest uncertainty:** whether 16 to 32 spp can match Cycles at 64 spp on moving brushed metal. Diffuse interiors say yes, Retina's glossy test says no.

## 9. Sources and gaps

All links above were opened unless marked reported. The RenderMan XPU paper redirected at Pixar's site, so I read the full text from an Internet Archive copy; the Cycles X announcement ([Blender, 2021](https://code.blender.org/2021/04/cycles-x/)) was also read in an archived copy because the site refused automated access. The search allowance ran out during the work, so coverage of late 2025 and 2026 is incomplete, especially for commercial renderers and for the Unity, Portal and Alan Wake path tracers. I found no measured incoherent ray rate for any RTX 40 card.
