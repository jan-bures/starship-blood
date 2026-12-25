# 07 Real-time rendering in the browser and on phones

As of 24 December 2026. **read** = I opened the source; **reported** = second hand, or a claim I could not check; **estimate** = my reasoning. No programs were run: there are no measurements of our own viewer here. Figures from other scenes and devices do not transfer directly.

Starting point (**read**, `starship/web`): WebGL 2, five detail levels per piece, cluster culling and level choice on the CPU, multi-draw, cached sun shadow maps, sky and bounce light baked per mesh corner as colour plus openness, 4x MSAA while moving, 36 to 48 averaged frames at rest. That is a sound base. The weak part is what brushed metal reflects: one sky picture, faded to the local ambient colour where the point is enclosed.

## 1. Recommendation, in order of benefit for effort

All items serve the real-time renderer; items 1 and 3 reuse film code.

1. **Bake local reflections with our own path tracer.** Two levels:
   - *Rough metal:* several hundred to 2,000 small probes stored as spherical-harmonic exponentials (99 numbers each, about 200 bytes in half floats, so under 0.5 MB in total; **estimate** from the paper's coefficient count).
   - *Smoother metal:* 32 to 64 octahedral probes with distance, at engine bays, hot-stage ring, launch mount and tower arms. 64 probes at 128x128 with mip levels take about 6 MB on the GPU at 4 bytes per texel, plus distance (**estimate**).

   Expected gain: the largest visible step under the engines and between tower and hull, for a few texture reads per pixel.
2. **Add a WebGPU backend; keep WebGL 2 as an equal fallback.** Do it for compute (item 3), for GPU timing on phones, and for tile-memory attachments, not for raw triangle speed. Keep geometry in vertex buffers so that both backends share one layout. The translator needs a WGSL output besides GLSL.
3. **At rest, trace rays instead of only averaging frames.** Rasterise the first hit, then trace one reflection ray and one sun ray per pixel and frame in compute, and *read the bake at the hit point*. This removes the probe error where it is most visible, without a full path tracer. Stop after a fixed number of samples.
4. **Send binary files instead of base64 on the website, and load coarse levels first.** Keep the single HTML file as a second build.
5. **Finer clusters with GPU culling** only if timing shows that vertices limit phones. Write one compacted index buffer in compute and issue one indirect draw per material.
6. **Temporal upscaling** last, only if pixels limit phones. MSAA plus accumulation at rest suits thin trusses better.

Hardware ray tracing in the browser cannot be planned for 2027. Keep the ray interface (`trace(ray) -> hit`) separate so that it can replace the software version later.

## 2. State of the art

### 2.1 WebGPU status

Current stable versions (**read**): Chrome 159, with 160 starting on Android; Firefox 162.0.2; Safari 27.3 (14 December 2026) [1, 2, 3].

| Platform | Status |
|---|---|
| Windows, macOS, ChromeOS: Chrome, Edge | since 113; Windows on ARM64 behind a flag |
| Android: Chrome | Android 12+ on ARM, Qualcomm and Intel GPUs since 121; Imagination on Android 16+ since 139; Samsung Xclipse "to be decided" |
| Linux: Chrome | Intel Gen 12+ since 144; NVIDIA (driver 535+) **on Wayland** since 147; otherwise flags |
| iOS, iPadOS, macOS, visionOS: Safari | on by default since 26 |
| Firefox | Windows since 141, Apple silicon since 145/147; Linux Nightly only; Android behind a preference |

Source: the working group's status page, edited 2 October 2026 [4] (**read**). Firefox notes for 148 to 163 mention no release for Linux or Android (**read**).

A survey of real visitors finds a working adapter in 82.8 % of reports: iOS 86 %, Android 75 %, Windows 87 %, macOS 91 %, **Linux 18 %** [5] (**read**; its visitors are not our visitors). So WebGL 2 stays necessary. Chrome 146 also offers a *compatibility mode* over OpenGL ES 3.1 on Android [6]; there vertex shaders may have **no** storage buffers [7] (**read**).

### 2.2 Optional features and limits

Shares are from survey [5] (**read**).

| Feature | State |
|---|---|
| `timestamp-query` | Android 98 %, iOS 99.99 %. WebGL 2 timer queries: **Android 0.4 %, iOS 3 %** |
| `shader-f16` | Android 87 %, iOS 99.99 %; NVIDIA on Linux since Chrome 155/156 [8] |
| `subgroups` | Android 84 %, iOS 7 %, Firefox about 0 %. WebKit's current source enables it for Metal 3 devices [9]; I found no release note that says when it shipped |
| `primitive-index` | Android 98 %, iOS 77 % |
| Transient (tile-memory) attachments | Chrome 146, Firefox 157; must be feature-tested [6, 2] |
| 64-bit atomics | **Shipped**: `atomic-vec2u-min-max`, minimum and maximum only, storage buffers only [10]; intent to ship names Chrome 156 for desktop and Android [11]. Needs Apple family 9; the matching Vulkan feature exists on 31 % of Android entries [12]. Absent from WebKit's current feature list [13] |
| Multi-draw indirect | **Not standard**; Chrome experiment, 0.12 % of reports. Proposal open under Milestone 2; in April 2026 a Chrome developer called it not highly prioritised and tied to a Metal rewrite [14] |
| Bindless | Preview behind a flag on Android, Linux and Windows since October 2026 [15]; proposal is a draft |
| Mesh shaders | Open request, Milestone 4, no design [16] |
| Ray tracing | Draft proposals for acceleration structures and ray queries opened **13 October 2026** [17, 18]; the group agreed on 27 October to accept the ray-query text as a starting document, with many open questions. A Chromium prototype is mentioned in the comments. Nothing usable |
| Temporal upscalers in the driver | Tracking issue only, November 2026 [19] |

Guaranteed limits (**read**, specification of 16 November 2026 [20]): buffer 256 MiB, storage binding 128 MiB, 8 storage buffers per stage, 16 sampled textures per stage, 32 bytes of colour output per sample. Only 74 % of Android reports exceed 128 MiB per binding [5], so split buffers at 128 MiB. On iOS WebKit caps a buffer at 1 GB or a third of the device maximum [9].

Memory is the harder limit: an iOS 26 log shows a page process with a 2,048 MB ceiling, and the page crashed after about 1.48 GB [21] (**reported**, one case). Aim for under 500 MB in total (**estimate**).

### 2.3 Geometry on tile-based GPUs

- **Arm, Nanite on Mali, March 2026** [22] (**read**; vendor, own scene, 30 fps target). 1.2 M triangles: 29.7 ms without and 23.8 ms with Nanite. 2.2 M: 37.4 and 22.8 ms. 18 M: 199 and 26 ms. Arm credits cluster culling for much of the gain. The software rasteriser needs 64-bit atomics.
- **Devsh, GPU-driven rendering on Quest 2 and 3, Vulkanised, February 2026** [23] (**read**). Resuming a pass after building a depth pyramid costs over 0.5 ms; a trivial full-screen copy about 1.1 ms; roughly 1 M triangles per frame at 72 fps. They call a visibility buffer impractical on Adreno, especially the 600 series, because storage reads are uncached. Their answer: draw occluders at 1/4 or 1/8 resolution, test bounding boxes in the same pass, then write one index buffer. Fixed cost about 0.18 ms. This maps to WebGPU without multi-draw.
- **nanite-webgpu** (Scthe) [24] (**read**): works in the browser, but without a visibility buffer because 64-bit atomics were missing. That obstacle is now gone on part of the hardware.

Conclusion (**estimate**): 3 M triangles is a storage figure, not a drawing figure. With our levels, plan 300,000 to 500,000 drawn triangles per phone frame including shadows. Our CPU culling handles hundreds of clusters, so moving it to the GPU saves little by itself; the gain comes from smaller clusters and occlusion behind the hull.

### 2.4 Precomputed light

- **Spherical Harmonic Exponentials**, Silvennoinen, Sloan, Iwanicki, Nowrouzezahrai, HPG 2025 [25] (**read**). 33 coefficients per colour channel, over 200 times less memory than prefiltered maps, lower error in 95 % of their 192 cases, about 0.1 ms extra at 1080p on an RTX A6000. Weak below α = 0.25. No phone timing.
- **Glossy Probe Reprojection**, Rodriguez et al., SIGGRAPH Asia 2020 [26] (abstract **read**): probes baked at lower roughness and filtered at run time, combined with lightmaps. The run-time search looks too heavy for phones (**estimate**).
- **Neural Dynamic GI**, Wu et al., CVPR 2026 [27] (**read**): many lightmaps for changing light in one small network plus block-compressed features; about 0.67 bits per pixel at 45.8 dB. Decoding 1024x1024 takes 0.20 ms on an RTX 4060 **with CUDA and tensor cores**, which browsers do not offer. Useful only for many times of day.
- **Lightmap compression**, Chen et al., Eurographics 2026 [28] (abstract **read**): 83 % less storage with ordinary block formats.

Per-corner light suits us: no lightmap seams on 3 M small triangles and no extra texture reads. Light is **4.6 of 10.9 MB** of our packed scene (**read**, build log), so it is the best target for compression. Changing to lightmaps is worthwhile only on large smooth surfaces such as hull and pad.

**Moving parts.** Bake each part in a few states (arms open/closed, ship lifted/stacked) and blend. Attach a probe set to each rigid part, and subtract the direct sun everywhere because it stays live. Blended states cannot follow contact shadows between them; add a small occlusion term there.

### 2.5 Shadows and screen-space methods

**Sundial**, October 2026 [29] (**read**; author's own figures): cached virtual shadow pages in WebGPU with 128x128 pages. On an Intel integrated GPU at 1600x900: 3.8 ms without shadows, 6.4 ms with Sundial, 7.1 ms with 3x2048² cascades, 10.8 ms with 4x4096². Arm advises against Unreal's virtual shadow maps on Mali, citing missing clip distance [22].

Our sun is nearly fixed and the maps are already cached, so virtual pages promise little. Better: a third cached level, plus traced soft sun shadows at rest. Use screen-space reflections at most as a detail layer over probes on desktop: they miss everything off screen, which under the engines is most of the light, and full-screen passes are expensive on tile-based GPUs.

### 2.6 Software ray tracing at rest

- **tinybvh** (MIT) [30] (**read**, author's claim): up to 5 billion rays/s in Sponza on an RTX 5080 *laptop* without ray tracing hardware.
- **Stucki and Ackermann, WebGPU path tracer, 2024** [31] (**read**): 512x512 at 100 samples in 2.3 s of GPU time on an M1 Max and 1.06 s on an AMD/NVIDIA machine with 1.07 M triangles; expressly unoptimised.
- I found **no** trustworthy ray rate for phones in a browser.

Estimate: a phone view at 1 M pixels with two rays each needs 2 M rays per sample frame. At an assumed 20 to 60 million incoherent rays/s that is 33 to 100 ms per sample, so 32 samples take 1 to 3 s. This is acceptable at rest and unusable in motion. Structure for 1.5 M unique triangles with instancing: about 60 to 100 MB; tracing a coarser level halves it.

### 2.7 Antialiasing and upscaling

**Arm ASR** (MIT, derived from FSR 2) [32]: Arm reports 53 % higher frame rate at 2800x1260 on an Immortalis-G720 (**reported**, vendor). It needs motion vectors and several passes. A WebGPU upscaler of February 2026 raised one scene from 16 to 24 fps at 0.6 scale on an integrated GPU [33] (**read**).

Keep 4x MSAA with transient colour and depth for motion: on tile-based GPUs the samples need not leave the chip.

### 2.8 WebAssembly

- **SIMD:** use it. Relaxed SIMD reached Safari only in 27.3 [3].
- **Threads:** need cross-origin isolation headers [34]. Cloudflare's `_headers` file can set them [35], but not for a page opened from disk. Make threads optional; use them for decoding and building the ray structure.
- **Memory64:** in Firefox 134, Chrome 133 and now Safari 27.3 [36, 3]. Mozilla reports 10 % to over 100 % slowdown and advises it only above 4 GB [36] (**read**). Useless for us, given the iOS ceiling.

### 2.9 Download and compression

Base64 adds a third; the scene is 10.9 MB but 14.6 MB in the page (**read**). HTTP compression recovers much of this in transfer (**estimate**), but the page cannot start until the block is decoded.

- **meshoptimizer 1.3** (MIT) [37] (**read**): meshlet codec at 5 to 7 bits per triangle, 9 to 12 with vertex references, decoded at 7 to 10 GB/s natively on desktop. Our format is already compact, so use this as a yardstick.
- **Basis Universal 2.5** (Apache 2.0) [38] (**read**): portable KTX2 files that transcode to ASTC or BC, now including HDR.
- ASTC covers 99.8 % of Android and 99.9 % of iOS reports but 0.06 % of Windows, where BC is the choice [5].

WebP pictures unpack to 4 bytes per pixel; 4x4 block formats need 1 byte, saving 75 % of memory and bandwidth. Either transcode Basis or compress on the GPU after decoding, as spark.js does [39].

### 2.10 Gaussian splats and radiance fields

PlayCanvas on an iPhone 13 Pro Max: 1 M splats at 38 fps in WebGL 2 and 78 fps in WebGPU; 4 M at 20 and 42 fps [40] (**read**). WebSplatter (February 2026) on a Snapdragon 8 Gen 3 phone: 34 to 76 ms for 1.0 to 2.5 M splats [41] (**read**).

They do not help for the rocket. We have exact geometry; splats blur edges and tile gaps, sharp metal highlights need many view-dependent coefficients, and parts could not move under live sun.

### 2.11 Battery and heat

I found no sound study comparing WebGL and WebGPU energy use on phones. A 2026 study of sustained *language-model* load found that an iPhone 16 Pro lost about 40 % of its throughput within three runs, and a Galaxy S24 Ultra about 15 % over twenty [42] (**read**; different workload, same heat problem).

Budget therefore (**estimate**): at most 8 ms GPU time at 60 fps on a cool phone, cap at 30 fps when it slows, draw nothing when nothing changes, and limit work at rest to about 3 s.

## 3. What not to do

- **No visibility buffer or software rasteriser as the base path.** Poor on Adreno, dependent on features that iOS lacks, and overkill for under 500,000 drawn triangles.
- **No design that waits for multi-draw indirect, bindless, mesh shaders or ray queries.**
- **No full path tracer in motion on phones**, and no neural decoding per pixel there.
- **No two-pass depth-pyramid culling on phones** without measurement: it splits the main pass.
- **Do not drop WebGL 2**: Linux, Firefox on Android and older phones would lose the page.
- **No memory64; no splats for the rocket.**

## 4. Traps and details

- **Parallax for probes.** With probe centre `c`, proxy sphere radius `s`, point `p`, `d = p - c`, reflection `R`: `t = -d·R + sqrt((d·R)² - d·d + s²)`, look up `d + tR`. The viewer does this for engine bays. With stored distance, refine by one or two steps along the ray.
- **Do not count light twice.** Leave the sun's first hit out of the bake, but keep sun light bounced by other surfaces. At rest, a traced ray that misses reads the sky; one that hits reads bake plus shadowed sun.
- **Metal needs directional light.** The colour stored per corner is diffuse; multiplying it into a mirror term gives flat, wrong steel. Fade between SH probes (α above about 0.25) and picture probes (below).
- **Sparkle.** The current widening of roughness from normal derivatives must also select the mip level of the new probes, or edges sparkle.
- **HDR formats.** WebGPU's ASTC formats are 8-bit normalised only, while BC6H is desktop only. For probes on phones use `rgb9e5ufloat` or a shared scale in an alpha channel.
- **Indirect draws.** Chrome on Windows validates arguments: 412 draws in separate buffers cost 3 ms, in one shared buffer about 10 µs [43] (**read**). Safari before 27.3 could **hang the GPU** on repeated indirect draws from one buffer, and 27.2 fixed a severe slowdown with bundles [3] (**read**). Test iOS versions separately.
- **Compaction.** Reserve space for a cluster with one 32-bit atomic: cluster count in the high half, triangles/32 in the low half [23]. This avoids 64-bit atomics.
- **WGSL output.** No 64-bit integers; derivatives and implicit-level texture reads must be in uniform control flow, so emit explicit gradients inside branches; test for `shader-f16` and provide a 32-bit version. `fragment_depth` hints are disabled in Chrome because of compiler errors [8]; keep the layer offset in the vertex shader.
- **Safari compiler bugs.** 27.3 fixed several silent miscompilations (packed `vec3` swizzles, large structs, array aliases) [3]. Compare GLSL, WGSL and CPU results per function.
- **Long dispatches.** Split tracing into tiles of a few milliseconds, or the phone's interface stalls and the device may be lost.
- **Licences.** meshoptimizer, tinybvh and Arm ASR are MIT, Basis Apache 2.0. If we copy algorithms into Blood, keep their notices. I did not search patents, nor check the spark.js licence.

## 5. Open questions and tests

| Question | Test |
|---|---|
| What limits phones: vertices, pixels or CPU? | Port one view to WebGPU; read pass times on a mid-range Adreno, a Mali and an iPhone. Repeat at half resolution and with a level coarser. |
| Do local probes suffice for metal? | *Under engines* and *pad*: compare with our reference at equal exposure. Try 0, 64 and 512 probes, with and without distance; report error on metal pixels only. |
| Actual ray rate on phones | Trace primary, sun and reflection rays in all three scenes, 5 s each, on the same phones. Go ahead at over 20 M incoherent rays/s. |
| Is bake lookup at the hit good enough? | *Under engines*: 1 traced bounce plus bake against 12 bounces. |
| Finer clusters | Split into 64 to 128 triangles; count drawn triangles before changing the renderer. |
| Heat | 10 minutes of constant orbiting, frame time each second, at 30 and 60 fps. |
| *Orbit* | Few triangles, strong sun and dark sky: check probe switching when stages separate, and precision far from the origin. |

**Biggest uncertainty:** ray throughput and heat on real phones. No source I found settles either; the first two tests should precede any large rewrite.

## 6. Sources

1. Chrome releases: https://chromiumdash.appspot.com/fetch_releases?channel=Stable&platform=Android&num=3
2. Firefox versions and notes: https://product-details.mozilla.org/1.0/firefox_versions.json , https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/157
3. Safari notes: https://developer.apple.com/documentation/safari-release-notes/safari-27_3-release-notes , https://developer.apple.com/documentation/safari-release-notes/safari-27_2-release-notes
4. https://github.com/gpuweb/gpuweb/wiki/Implementation-Status
5. https://web3dsurvey.com/webgpu , https://web3dsurvey.com/webgpu/limits/maxStorageBufferBindingSize , https://web3dsurvey.com/webgl2/extensions/EXT_disjoint_timer_query_webgl2
6. https://developer.chrome.com/blog/new-in-webgpu-146
7. https://webgpufundamentals.org/webgpu/lessons/webgpu-compatibility-mode.html
8. https://developer.chrome.com/blog/new-in-webgpu-155-156
9. https://github.com/WebKit/WebKit/blob/main/Source/WebGPU/WebGPU/HardwareCapabilities.mm
10. https://developer.chrome.com/blog/new-in-webgpu-157-160
11. https://groups.google.com/a/chromium.org/d/msgid/blink-dev/6ab1a50b.89f37149.359470.01dc.GAE%40google.com
12. https://github.com/gpuweb/gpuweb/blob/main/proposals/atomic-64-min-max.md
13. https://github.com/WebKit/WebKit/blob/main/Source/WebCore/Modules/WebGPU/GPUFeatureName.idl
14. https://github.com/gpuweb/gpuweb/issues/1354 , https://github.com/gpuweb/gpuweb/pull/2315
15. https://toji.dev/2026/10/06/webgpu-bindless.html , https://github.com/gpuweb/gpuweb/blob/main/proposals/bindless.md
16. https://github.com/gpuweb/gpuweb/issues/3015
17. https://github.com/gpuweb/gpuweb/pull/11054
18. https://github.com/gpuweb/gpuweb/pull/11056 , https://github.com/gpuweb/gpuweb/issues/11055
19. https://github.com/gpuweb/gpuweb/issues/11088
20. https://www.w3.org/TR/webgpu/
21. https://discourse.threejs.org/t/memory-limit-crash-on-ios-26/86978
22. https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/mali-and-unreal-engine-s-nanite-enabling-the-future-of-mobile-graphics
23. https://vulkan.org/user/pages/09.events/vulkanised-2026/1415-Lucas-Silva-DevshGraphicsProgramming.pptx.pdf
24. https://github.com/Scthe/nanite-webgpu
25. https://arisilvennoinen.github.io/Publications/HPG_2025_CRC.pdf
26. https://research.nvidia.com/publication/2020-11_glossy-probe-reprojection-interactive-global-illumination
27. https://arxiv.org/abs/2604.12625
28. https://magicdawn.tencent.com/academic/pages/uv.html
29. https://discourse.threejs.org/t/sundial-paged-virtual-sun-shadows-for-three-js-webgpurenderer-mit-on-npm/94912
30. https://github.com/jbikker/tinybvh
31. https://arxiv.org/abs/2407.19977
32. https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/introducing-arm-accuracy-super-resolution
33. https://discourse.threejs.org/t/temporal-upscaling-webgpu/89989
34. https://web.dev/articles/coop-coep
35. https://developers.cloudflare.com/workers/static-assets/headers/
36. https://spidermonkey.dev/blog/2025/01/15/is-memory64-actually-worth-using.html
37. https://github.com/zeux/meshoptimizer , https://meshoptimizer.org/v1.html
38. https://github.com/BinomialLLC/basis_universal
39. https://www.ludicon.com/sparkjs/
40. https://blog.playcanvas.com/new-in-supersplat-webgpu-and-streaming-bring-huge-performance-wins
41. https://arxiv.org/abs/2602.03207
42. https://arxiv.org/abs/2603.23640
43. https://toji.dev/webgpu-best-practices/indirect-draws.html
