# Geometry, acceleration structures and detail

Marks: **[read]** source opened, **[reported]** second hand, **[estimate]** own reasoning. No measurement was made for this report. BLAS = structure over triangles, TLAS = structure over instances.

## 1. Recommendation

The scene is small for this card. Published NVIDIA triangle BLAS sizes come to 21 to 26 bytes per triangle [read, computed from the table in S1]. All 13.5 million triangles, with every copy written out, would need roughly 0.3 GB, perhaps twice that before compaction [estimate]. So we should spend memory to remove instance overlap, and not build a system for streaming or saving geometry.

| Order | Build | Serves | Expected gain |
|---|---|---|---|
| 1 | **Regroup the scene for rays.** One merged BLAS per rigid group and region: ship, booster, engine bay, tower in sections, each chopstick arm, pad, ground. Keep instances only where copies are far apart. | film | Largest unknown and probably the largest gain. Guess: 10 to 40 % of trace time at tower and engines, little in orbit [estimate] |
| 2 | **Static BLAS:** fast trace, compacted, opaque flag, no update flag. **TLAS:** fast trace, always rebuilt. | film | Up to about 50 % BLAS memory [read, S2, S3]; speed gain small |
| 3 | **Camera-relative coordinates and error-bounded ray offsets.** | both | Correct contact shadows and no leaks; no speed gain |
| 4 | **Motion blur with a ring of TLASes,** each at another time; each pixel picks one. | film | Exact curved motion, works with ray query, no vendor extension. Guess: a few percent [estimate] |
| 5 | **Real geometry for near tiles and gratings; analytic coverage and roughness when they become smaller than a pixel.** | both | Less noise and flicker, which costs more samples than traversal does |
| 6 | **Browser: keep rasterising.** Add WebGPU clusters with GPU culling later. Use a software BVH only for a few rays at rest. | browser | Fewer hidden and tiny triangles; phone gain must be measured |
| 7 | Clusters (CLAS), partitioned TLAS, opacity micromaps | film | Only if a test in section 5 asks for them |

### How to merge without losing the data savings
A triangle geometry in a BLAS build may have its own `transformData` matrix. The BLAS can therefore contain many placed copies while vertex, index and material buffers stay shared; only BLAS memory grows. Give every BLAS a base index and look up `base + geometryIndex` for mesh, material and normal matrix. Position fetch returns positions with that geometry transform already applied [read, S4], so do not apply it twice.

NVIDIA's rules fit us directly [read, S2]: merge instances whose world boxes overlap much, even if that means copying geometry; split a BLAS with much empty space; trace speed does not depend on the number of geometries in a BLAS; avoid long thin triangles.

For trusses:
- Merge the bars of a tower section. A diagonal beam as its own instance has a huge empty world box; inside one BLAS the builder can separate its triangles.
- Cut long diagonal beams into pieces about 4 to 8 widths long before the build. Axis-aligned beams gain nothing. This is manual pre-splitting; drivers do not document whether they do it [estimate].
- Do not merge the whole tower with the ground, or parts that move against each other.

An engine is a nested stack (bell, pipes, shielding). Merge the 33 engines by gimbal unit, not by part. A steering engine that moves is one instance; fixed engines can join the engine-bay BLAS.

## 2. State of the art

### Clusters and partitioned TLAS
- **Status, December 2026.** Vulkan still has only `VK_NV_cluster_acceleration_structure` and `VK_NV_partitioned_acceleration_structure`; I found no KHR or EXT successor. Microsoft previewed both features for DirectX on 28 October 2026, with drivers for all NVIDIA RTX cards, AMD RX 9000 and recent Intel; retail release is still open [read, S5]. A Vulkan standard is plausible but not announced as far as I found.
- **How it works.** Up to 256 triangles and 256 vertices form a cluster in the DirectX version. A BLAS is then assembled from clusters. Refit does not exist; templates replace it [read, S5]. In Vulkan, query the limits.
- **Cost.** NVIDIA's animated sample, 8.43 million moving triangles, RTX 6000 Ada, 2560x1440 [read, S6]:

| | refit triangles | clusters with templates |
|---|---|---|
| build | 2.78 ms | 0.80 ms |
| render | 1.45 ms | 1.52 ms |

  The authors say that fast-trace triangle BLASes remain best for static content. Remedy lost about 0.5 ms of trace time in Alan Wake 2 and kept triangle BLASes for static geometry [reported, S1].
- **Memory.** About half of a triangle BLAS on the Moana scene [read, S1].
- **Partitioned TLAS.** With 3 million instances, the build fell from 1.94 to 0.42 ms, while tracing rose from 1.26 to 1.45 ms [read, S7; the table does not name the card]. We have 3,700 instances, so there is almost no build cost to save.

### Level of detail for rays
- **Nanite-style clusters:** NVIDIA's `vk_lod_clusters` selects detail by camera distance and builds the BLASes from it; a hybrid mode rasterises primary visibility and matches the BLAS of visible instances to that detail [read, S9]. Useful for scenes that exceed memory. Ours does not.
- **True per-ray detail:** Haydel, Yuksel and Seiler, 2023, choose detail inside traversal, but in a simulated hardware design [read, S10]. It does not run on RTX cards.
- **Tetrahedral cages** (AMD, 2026) animate a coarse cage around fixed small BLASes [read, S11]. Good for plants, irrelevant for rigid steel.

### Micromaps
- **Displaced micromesh is finished.** The Vulkan extension is marked deprecated, with clusters named as the successor, though not a one-to-one replacement [read, S12]. Do not start on it.
- **Opacity micromaps are alive** and became `VK_KHR_opacity_micromap` in 2026 (Vulkan 1.4.351 [reported]). They replace any-hit alpha tests by 1 or 2 bits per small triangle [read, S13]. In Indiana Jones the main trace pass fell from 7.90 to 3.58 ms on an RTX 5080, in dense vegetation [read, S14]. Our gratings cover far less of the picture, so expect much less.

### Motion blur
`VK_NV_ray_tracing_motion_blur` interpolates two vertex sets, or two instance transforms, over a normalised time. It requires the ray tracing pipeline [read, S15]; there is no time parameter in the ray query extension. The motion trace functions also exist for shader execution reordering [read, S16]. I found no measured cost on Ada.

### Software BVHs
- **CWBVH** (Ylitie, Karras, Laine, 2017): 80-byte nodes with eight children, 35 to 60 % of the memory and 1.9 to 2.1 times the incoherent ray speed of the earlier methods, on 2015 and 2016 NVIDIA cards [read, S17].
- **H-PLOC** (Benthin et al., 2024): one GPU kernel, 0.8 to 1 billion triangles per second for large models on an RX 7900 XT; path tracing 4 to 17 % slower than with the best but slow builder [read, S18].
- **Merged nodes** (Haydel et al., HPG 2026): 48 % smaller and 32 % faster to render in one shown case, against a modern wide BVH [read, S19]. Watch it, but it targets hardware.
- **TinyBVH** (MIT licence) offers spatial splits, H-PLOC, CWBVH and an offline optimiser, and is already used from WebGPU by EA's Gigi [read, S20]. Use it as reference and test oracle for our Blood version.
- **Phones:** CrossRT (2024) traced about 4.2 million primary rays in 13 to 69 ms on an Adreno 730, so 60 to 320 million rays per second [read, computed, S21]. That is a native program with a simple BVH and coherent rays. Bounce rays in a browser will be clearly slower. Building 0.87 million triangles took 109 ms.

### WebGPU
- Ray query and acceleration structures are **draft proposals** opened on 13 October 2026, with active review in December and a Chromium prototype mentioned [read, S22]. Nothing to ship on yet. Design our `trace()` interface so that software BVH and ray query are interchangeable.
- 64-bit atomic min/max is now merged into the specification. The proposal cites only 31 % Android support by one count and under 5 % by another [read, S23].
- `three-virtual-geometry` reports 147 to 230 fps at 1080p for billions of source triangles on an M4 Pro, with 6 to 9 million drawn and hardware rasterisation only [read, author's own figures, S24]. This shows that clusters work without a software rasteriser. I found no phone figures.

## 3. What not to do

- **No Nanite clone for the film.** Building structures is not our bottleneck, and clusters trace slightly slower.
- **No refit for rigid parts.** Move the instance. Refit only for truly bending geometry, and rebuild after large changes.
- **No opacity micromap for thick gratings.** It is a flat cut-out. A real grating closes as the view slants; the cut-out does not.
- **No intersection shaders for tiles.** They leave the triangle hardware and call a program during traversal. A tile is a few dozen triangles.
- **No sky or Earth sphere in the TLAS.** Its box overlaps everything [read, S2].
- **Not one instance per tile.** 20,039 touching hull tiles mean many overlapping boxes. Merge them.
- **No level switching between primary and shadow rays at the same point.** Different surfaces cause false shadows.
- **No full path tracing in the phone viewer** [estimate]. Keep baked light plus rasterisation.

## 4. Traps and details

### Build
1. Use fast trace for static BLASes and the TLAS. Request compaction, read the size back, copy with compact mode, then free the originals. Place many BLASes in one buffer at 256-byte alignment.
2. Set the opaque flag per geometry. Put leaves of any alpha-tested material into separate geometries.

### Motion blur by TLAS ring
- Keep K TLASes in a descriptor array. In pass `p`, slice `k` has time `t = open + (k + jitter_p) / K * shutter`. All moving instances get exact transforms from the flight path at `t`, including rotation and engine gimbal.
- Every pixel chooses `k` with blue noise, permuted over passes so that it sees all slices. Use the same slice for **all** bounces and shadow rays of the path. Evaluate camera, sun direction and lamps at exactly that time.
- Start with K = 8 and 64 samples in 8 passes: 64 distinct times. Images of hard edges are about blur length / 64 apart, so 200 pixels of blur give 3-pixel steps, too coarse without more times or a wider filter. Use K = 16 or 32 in shots with long blur [estimate].
- All builds go into one build call with separate scratch memory. H-PLOC needed 1.1 ms for half a million instances on an RX 7900 XT [read, S18], so 64 builds of 3,700 should cost a few milliseconds at most, mainly fixed overhead [estimate].
- The NVIDIA extension remains the alternative. Matrix motion interpolates components linearly, which shrinks rotating objects; its scale-rotation-translation form interpolates a quaternion. An ordinary trace against a motion structure silently uses time 0 [read, S25].

### Precision
- Float32 has steps of 0.0076 mm between 64 and 128 m, 0.5 mm between 4 and 8 km, and 0.5 m at Earth's radius (6,371 km).
- Keep world state as f64 in Blood. Each frame subtract the camera position in f64, then write f32 instance matrices. Centre each BLAS near its own middle. Intersect Earth and atmosphere analytically with a formula that uses height above ground, never `|p|^2 - R^2` in f32.
- NVIDIA's analysis finds about 1 mm of necessary offset per 4 km from the world origin; near the camera this becomes tiny in camera-relative space [read, S26].
- Offset, following S26, for vertex `v0`, edges `e1, e2`, object normal `n = cross(e1,e2)`, matrices `M` and `M^-1`:

```
objPos  = v0 + (b1*e1 + b2*e2)              // add v0 last
extent  = max component of (|e1| + |e2| + ||e1| - |e2||)   // per axis
objErr  = c0*|v0| + c1*extent
wldErr  = c1*(|M3x3| * |objPos|) + c2*|M.translation|
objErr += c2*(|M^-1| * (|wldPos|, 1))
offset  = dot(objErr,|n|) / length(M^-T n) + dot(wldErr,|N|)
c0 = 2^-24,  c1 = 3*2^-24,  c2 = 2^-23
```

- `c1` is tuned for NVIDIA RTX hardware. Mark these expressions `precise`; our translator must keep the order of operations and must not merge or rearrange them. Offset both ends of shadow rays, and shorten the maximum distance by one step.
- With `transformData`, take `v0, e1, e2` from position fetch, or add the rounding error of the baked matrix. Fetch needs the data-access build flag; check its memory and speed cost.
- Watertightness is expected only for triangles with identical transforms inside one instance and with exactly equal shared positions [read, S27]. Weld vertices bitwise; never quantise neighbouring parts on different grids. Overlap adjoining parts on purpose.
- A fixed ray start distance or oversized offset loses light in narrow gaps. This is one candidate for the 4 % that Retina is darker under the engines, but untested.
- In our own BVH, multiply the exit distance of the box test by 1.00000024. Ize (2013) shows that one float step still leaves holes and two close them [read, S28]. Use a watertight triangle test on shared edges.

### Tiles
- **Film:** real chamfered tiles, one BLAS per hull region. At 40 triangles each, all hull tiles need 0.8 million triangles, about 17 MB [estimate]. Store a tile number per geometry or triangle for colour, wear and height variation.
- **Far away:** the row table that the viewer already uses. The ray footprint gives a filter width; replace vanished gaps by their area share, and move lost normal variation into roughness. Blend the two by footprint, at a distance where both are below a pixel.

### Gratings
- **Near:** bars as triangles. A grating with 10,000 cells needs some 0.2 million triangles, about 4 MB [estimate].
- **Far:** a surface with direction-dependent transmission. For slots of pitch `p`, bar thickness `b` and depth `h`: `T = max(0, 1 - (b + h*s)/p)`, where `s` is the tangent of the angle from vertical; multiply for the second bar direction. Light reflected by the bars is not included. Pass rays stochastically, or multiply shadow light by `T`.
- **Opacity micromaps** only for thin perforated sheets. Level `n` has `4^n` small triangles. Share one map between all identical cells; a unique map for a whole sheet can become huge.

### Software BVH for the browser
Build offline in Blood: spatial splits, optimisation, conversion to eight children, then ship the finished nodes. Start with a plain four-child layout; add CWBVH only if it wins on real phones, since its bit work was tuned for NVIDIA. Build only the small TLAS at run time, on the CPU in WebAssembly. H-PLOC as a compute shader is needed only if geometry changes.

### Compression
For the web: positions on one shared grid per object, stored as a cluster anchor plus up to 16-bit offsets. A grid shared by all clusters prevents cracks; meshoptimizer describes this scheme [read, S29]. For the film keep f32: memory is not scarce and BLAS builds unpack the data anyway.

Patents: NVIDIA and Apple hold some on motion blur in ray tracing hardware [reported]. I made no legal assessment.

## 5. Open questions and tests

| Question | Test | Decision |
|---|---|---|
| How much does overlap cost? | Bench scenes `day`, `engines`, `orbit`, same rays, 1 spp and 12 bounces: (A) export as is, (B) all static geometry in one BLAS, (C) merged by region | Ship the fastest; if A is within 5 %, stop |
| Does cutting beams help? | C with diagonals cut at 4, 8 and 16 widths | Keep if at least 3 % faster on `day` |
| Are clusters slower for us? | C as triangles against clusters of 64 and 128 triangles | Only adopt for memory or a real gain |
| TLAS ring or extension? | Same moving shot, K = 8, 16, 32 against motion instances; reference with 4,096 random times | Lowest time at equal error; also compare edge steps |
| Is geometry the cause of the 4 %? | `engines`: offset factor 0.5, 1, 2, 10 and f64 CPU reference rays; compare with Cycles | Offset is guilty only if brightness follows the factor |
| Holes or leaks? | Closed hull lit from inside, 10^9 rays; repeat at 0, 10 km and 400 km world position | Zero escaped rays |
| When may tiles and gratings become analytic? | Zoom series of both versions: brightness, flicker | Switch where they differ less than the final noise |
| Phone budget | Browser BVH2, BVH4, CWBVH: primary, shadow and bounce rays per second on Android and iPhone | Decide whether rays at rest are worthwhile |

**Biggest uncertainty:** the overlap gain. Drivers do not document whether they open overlapping instances themselves, and I had no trace statistics. Test A against B before any other work; it takes only a different scene loader.

**Not found or not opened:** motion-extension cost on Ada; WebGPU phone benchmarks for clusters or bounce rays; whether motion and clusters can be combined; an Intel report of a 7-fold faster partitioned TLAS update (page no longer available).

## 6. Sources

- S1 [Moana with RTX Mega Geometry, Kim 2025](https://mavenkim2.github.io/2025/11/09/interactive-moana-part2.html)
- S2 [NVIDIA ray tracing best practices](https://developer.nvidia.com/blog/best-practices-for-using-nvidia-rtx-ray-tracing-updated/)
- S3 [NVIDIA on compaction](https://developer.nvidia.com/blog/tips-acceleration-structure-compaction/)
- S4 [Vulkan: HitTriangleVertexPositionsKHR](https://docs.vulkan.org/refpages/latest/refpages/source/HitTriangleVertexPositionsKHR.html)
- S5 [DirectX preview of clusters and partitioned TLAS, 2026](https://devblogs.microsoft.com/directx/clas-ptlas-preview/)
- S6 [vk_animated_clusters](https://github.com/nvpro-samples/vk_animated_clusters)
- S7 [vk_lod_clusters: partitions](https://github.com/nvpro-samples/vk_lod_clusters/blob/main/docs/partitions_and_ptlas.md)
- S9 [vk_lod_clusters](https://github.com/nvpro-samples/vk_lod_clusters)
- S10 [Locally-adaptive LOD, Haydel et al. 2023](https://hwrt.cs.utah.edu/papers/siga23_ray_tracing_lod.pdf)
- S11 [Tetrahedral cages, AMD 2026](https://gpuopen.com/learn/ray-tracing-massive-amounts-animated-geometry/)
- S12 [VK_NV_displacement_micromap](https://docs.vulkan.org/refpages/latest/refpages/source/VK_NV_displacement_micromap.html)
- S13 [VK_KHR_opacity_micromap](https://docs.vulkan.org/features/latest/features/proposals/VK_KHR_opacity_micromap.html)
- S14 [Indiana Jones: micromaps and compaction](https://developer.nvidia.com/blog/path-tracing-optimizations-in-indiana-jones-opacity-micromaps-and-compaction-of-dynamic-blass)
- S15 [VK_NV_ray_tracing_motion_blur](https://docs.vulkan.org/refpages/latest/refpages/source/VK_NV_ray_tracing_motion_blur.html)
- S16 [GLSL_EXT_shader_invocation_reorder](https://github.com/KhronosGroup/GLSL/blob/main/extensions/ext/GLSL_EXT_shader_invocation_reorder.txt)
- S17 [Compressed wide BVHs, 2017](https://research.nvidia.com/sites/default/files/publications/ylitie2017hpg-paper.pdf)
- S18 [H-PLOC, 2024](https://gpuopen.com/download/publications/HPLOC.pdf)
- S19 [Merged nodes, HPG 2026](https://graphics.cs.utah.edu/research/projects/bvh-merged-nodes/)
- S20 [TinyBVH](https://github.com/jbikker/tinybvh)
- S21 [CrossRT, 2024](https://arxiv.org/pdf/2409.12617)
- S22 WebGPU drafts: [acceleration structure](https://github.com/gpuweb/gpuweb/pull/11054), [ray query](https://github.com/gpuweb/gpuweb/pull/11056)
- S23 [WebGPU 64-bit atomics](https://github.com/gpuweb/gpuweb/blob/main/proposals/atomic-64-min-max.md)
- S24 [three-virtual-geometry](https://unpkg.com/three-virtual-geometry@0.1.3/README.md)
- S25 Vulkan specification: [acceleration structures](https://docs.vulkan.org/spec/latest/chapters/accelstructures.html), [ray traversal](https://docs.vulkan.org/spec/latest/chapters/raytraversal.html)
- S26 [Self-intersection, NVIDIA](https://developer.nvidia.com/blog/solving-self-intersection-artifacts-in-directx-raytracing/)
- S27 [Vulkan: watertightness](https://docs.vulkan.org/spec/latest/chapters/raytraversal.html)
- S28 [Robust BVH traversal, Ize 2013](https://jcgt.org/published/0002/02/02/paper.pdf)
- S29 [meshoptimizer](https://github.com/zeux/meshoptimizer)
