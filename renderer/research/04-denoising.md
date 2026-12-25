# 04 Noise removal, reconstruction and upscaling

December 2026. **[R]** = I opened the source, **[S]** = second hand, **[E]** = my own estimate. Timings from other hardware and scenes are guides only.

## 1. Recommendation

One pipeline with two back ends: the same buffers, reprojection and filter stage, driven first by hand-written weights and later by a small network that only *predicts filter weights*.

| # | Build | Serves | Expected gain |
|---|---|---|---|
| 1 | **Signal split and test bench.** Separate buffers for diffuse, specular, volume and transmittance; albedo divided out; per-pixel variance; reference images; metrics | both | Precondition for everything. Best benefit per hour |
| 2 | **Own temporal + spatial filter** (SVGF/ReBLUR class) with surface and virtual motion, history confidence, firefly control | both | About 1.5–3 ms at 1080p on the 4070 Ti [E]. A usable moving image at 1–4 spp |
| 3 | **Own inference engine** in Blood-generated Vulkan compute, checked by running OIDN's published weights through it | film | Removes the external dependency before any training. Target: match today's 45 ms |
| 4 | **Film network:** kernel prediction on a pyramid, 5–7 frames both ways, trained on our renderer | film | The largest quality step. Hope: 32 spp looks like 64–128 spp with today's single-frame filter [E] |
| 5 | **Small real-time network:** same design, past frames only, 8-bit or fp16, optionally 540p/720p to 1080p | real time, desktop | 4–7 ms [E] |
| 6 | Learned adaptive sampling | film first | Only after 4 is stable |

**Non-neural reach:** good enough for real-time preview, diffuse light, sun shadows and smooth reflections. Weak on noisy indirect light between metal parts, on disocclusions and on trusses. For film it is a safe fallback at perhaps 128–256 spp, not at 16–32 [E]. Evidence: Disney and Pixar reported render times 2–4 times shorter with their learned denoiser than with their previous hand-designed ones [R, 1]; in NVIDIA's surface-and-volume test, two SVGF passes scored 25–30 dB against 30–36 dB for the network, at 5 ms against 12 ms [R, 2].

**Is a self-trained network realistic for one person? Yes, if it is narrow** (our materials, our scenes, our renderer). Published trainings are small:

- NVIDIA surface + volume: 12,800 frames of 512×512, about 24 h on one V100 [R, 2]
- Partitioning pyramids, small version: 2–3 days on one A40; large: 4–5 days on four A40 [R, 3]
- Adaptive sampling 2026: about 5 days on one H100 [R, 4]

A general rival to DLSS is not realistic. Data and repeated experiments are the hard part.

**Cost rule:** denoising must beat simply tracing longer. By our measurements 45 ms buys about 12 spp on the pad but only about 4 spp under the engines. A 200 ms film network costs about 55 or 17 spp respectively. Judge every network at **equal total time**, not equal spp.

## 2. State of the art

### Hand-written filters
- **SVGF** (Schied et al., 2017): temporal accumulation, variance estimate, five edge-aware wavelet passes. 10.2 ms at 1080p on a Titan X Pascal [R, 5]. On an RTX 3070 a later paper measured 3.3–3.8 ms at **1440p** including TAA [R, 6].
- **A-SVGF** (2018): retraces one old sample per 3×3 block with its old random numbers; the difference shows where history is stale. The temporal filter takes about 2 ms at 1080p on a Titan Xp [R, 7]. NRD now recommends the same idea at 1/5×1/5 resolution, under 5 % of frame time [R, 8].
- **NRD 4.18.1**: ReBLUR (recurrent blur, diffuse + specular) 2.55 ms, ReLAX (wavelet, made for ReSTIR-type input) 3.25 ms, SIGMA (shadows only) 0.40 ms, all at **1440p on an RTX 4080**. SH mode, which stores light direction and restores normal detail afterwards, costs 3.40/4.80 ms. ReBLUR needs 148 MB at 1080p [R, 8]. NVIDIA calls SH quality comparable to DLSS-RR; that is a vendor claim. No native volume support.
- **NFOR** (2016): regression filter for film. Unreal ships it with a default of 2 past and 2 future frames [R, 9]. Best non-neural film baseline.

### Neural, real time
- **Joint denoising and supersampling** (Thomas et al., Intel, 2022): 8-bit U-Net plus predicted filters. 720p to 1440p in **5.19 ms on an RTX 3070**: 4.08 ms network, 1.11 ms filtering. The authors still miss undersampled highlights, on a metal object among others [R, 6].
- **Surfaces and volumes** (Hofmann et al., 2023): two networks, 1080p, 12 ms on an RTX 4090, split equally; per half, 5 ms U-Net and 1 ms filters. A shared version takes 7 ms at lower quality [R, 2]. A 4070 Ti has roughly half the compute, so expect about 24 ms unshrunk [E].
- **Multi-branch network** (Kazmierczyk et al., AMD, 2025): only 0.644 M parameters; a small branch handles the clean guide buffers. 248 ms, but in unoptimised PyTorch for 4K output. Admits weakness on strong reflections, because its guides describe only the first surface [R, 10].
- **FSR Ray Regeneration 1.2.1**: denoiser only, separate from upscaling. On an RX 9070 XT at 1080p: 3.74 ms for four signals, 2.57 ms for indirect specular alone [R, 11].
- **DLSS Ray Reconstruction** (guide of June 2026, preset F): "performance mode" with **1080p output** takes 1.33 ms on a 4070 and 1.06 ms on a 4080; with 4K output 4.96/3.95 ms [R, 12]. The DLSS 4 transformer has four times the computation of the older network and runs in FP8 [R, 13]. Closed; a yardstick only.
- **Sampling instead of upscaling** (Bálint et al., February 2026): places fewer than one sample per pixel by a learned map and learns its own albedo division. Reports better highlights and shadow edges than uniform sparse sampling. Code was only promised on acceptance [R, 4].

### Neural, film
- **Disney/Pixar** (Vogels et al., 2018): features extracted once per frame, then aligned and combined over a sliding window of up to 7 frames, with 21×21 predicted kernels. 10.2 s per frame on a Titan X Pascal [R, 14]. Production lessons [R, 1]: seven-frame window, missing frames replaced by black during training, diffuse/specular split, variance as input, optical flow because it follows volumes and things behind glass. The asymmetric loss gives the artist a strength control.
- **Partitioning pyramids** (Bálint et al., 2023): predicts how radiance is split over five pyramid levels. Small: **32 ms at 1080p**, better than OptiX 7.6 in their tests; large: about 500 ms, better than retrained OIDN 1.4.3 at 8 and 32 spp. Timing GPU not stated beside the number. No motion blur or depth of field; weaker on mirror-like surfaces [R, 3]. **Our best template.**
- **OIDN 2.5.1** is the newest release I found. Its filter is explicitly not temporally stable [R, 15]. **OIDN 3** (new architecture, temporal, up to 3× upscaling) was still called "upcoming" at the Blender conference in September 2026 [R, 16], and unreleased by a third party on 6 December [S, 17]. I found no published design or timing.

I found no open 2024–2026 paper showing a transformer clearly beating kernel-predicting U-Nets for film.

### Network speed
OIDN's base network has 0.92 M parameters and, by my count from its source, 262 billion multiply-adds at 1080p; the small one 130 [R code, 18; E count]. If our 45 ms belongs to the base network, that is about 6 billion per millisecond. The real-time network must therefore stay near **30 billion**. OIDN's small layout on 2×2-packed input is about 33.

- **Vulkan:** use `VK_KHR_cooperative_matrix`; on NVIDIA also `VK_NV_cooperative_matrix2` (flexible sizes, workgroup scope, tensor addressing). `VK_EXT_cooperative_vector` now exists, but vectors are meant for small per-pixel networks, not for convolutions over the image [R, 19]. I found no published U-Net timing with cooperative matrices on a 40-series card.
- **WebGPU:** the matrix proposal is still a draft [R, 20]. A hand-written WGSL port of OIDN takes 33.6 ms (small) and 67 ms (base) at 1080p on an Apple **M5 Pro**; its experimental matrix path was *slower* there, though it ran fp32 against fp16 [R, 21]. So no full-resolution network on phones: precomputed light plus TAA, and filter 2 at half resolution where rays are traced.

## 3. What not to do

- **Predict colours directly.** Predicting weights trains more stably and cannot invent bright detail.
- **Denoise the finished picture.** Bloom, grain and tone mapping come afterwards.
- **Start with upscaling.** Trusses, gratings and tile edges lose most.
- **Train only on public interiors.** Noisebase has 1,024 sequences of 64 frames at 256×256 and 32 spp [R, 22]. Good for pre-training; it has little of our brushed metal and no plumes [E].
- **Denoise each motion-blur sub-frame separately**: the cost multiplies.
- **Copy NRD source into Blood.** Its RTX SDK licence is restrictive and carries notice duties [R, 23]. Implement from papers and measured behaviour. OIDN is Apache 2.0 [R, 15].

## 4. Traps and details

**Buffers.** At the first non-mirror surface:

    D = L_diffuse / max(albedo, e)        S = L_specular / max(F_env(F0, NoV, roughness), e)
    image = D*albedo + S*F_env + emission  (surface part)

Multiply back with exactly the same noise-free values, and pass dark albedo (soot, tiles) through a floor. `F_env` is the integrated reflectance. For brushed steel it must include anisotropy and tangent direction, plus the multiple-scattering term; an isotropic fit leaves streaks in the signal [E]. Metals have no diffuse lobe, so specular gets the full ray budget. Store mean, second moment, sample count and **first-bounce hit distance** separately from colour. fp16 is adequate for colour; use fp32 for depth, position, and moments of the sun or plume.

**Reflections move differently from surfaces.** Reproject specular twice, by surface and by virtual position, and blend by roughness and match. Flat mirror: extend the primary ray by the reflected hit distance and project that point with the previous camera. Curved reflector, with signed curvature C and hit distance d (convex positive):

    image distance = d / (1 + 2*C*d)

This is the mirror equation; NRD uses it with extra safeguards [R, 24]. **The rocket is a cylinder**: curvature is 1/radius around the body and zero along it. One curvature value cannot describe its astigmatic reflection. Use directional curvature or test both candidates [E]. For near-mirrors, primary surface replacement stores the reflected object's guides; NVIDIA's description covers flat static mirrors only [R, 25]. Add guides for the first reflected surface (normal, albedo, distance), averaged over samples: both AMD and Bálint name primary-surface guides as the weakness.

**Sun shadows.** Send visibility through its own small filter, guided by blocker distance and the sun's angular size. Grating holes otherwise merge.

**Volumes.** Keep surface light, volume light and transmittance T separate:

    image = T * surface + volume

T appears once: if surface light is stored already weighted by T, do not multiply again. Hofmann divides by the event probability and also denoises T. They found no reliable motion vectors for animated voxel grids and no notable benefit from voxel velocity [R, 2]; compare our own velocity with optical flow. Exhaust and plasma that are only marched and emissive are noise-free: composite them after denoising. Their *light on metal* remains noisy.

**Temporal stability.** Use mean + variance clipping, normal/depth/instance tests, Catmull-Rom history sampling, and previous-frame object matrices. A 32-frame history at 24 fps spans 1.3 s, too long for flickering plume light; retrace old samples to detect change. Film uses past and future frames and resets at cuts.

**Motion blur.** One motion vector cannot describe a blurred edge. Average albedo and normals over the same shutter samples, pass variance and motion spread, and train with real blur. Both template papers exclude blur, so this is unproven for us. Use box or importance-sampled pixel filters, never splatted overlapping filters before denoising: correlated noise breaks OIDN [R, 15].

**Fireflies and brightness.** Clamping loses energy: log what is removed. L1/SMAPE losses favour the median and can darken skewed noise [E]. Add a loss on blurred, linear mean radiance. Find the existing 4 % darkness first, or the network will learn it.

**Film network.** Input per frame: log-compressed D, S and V, relative variance, T, normal, roughness, albedo, hit distance, reflected guides. Shared encoder per frame, cached; align; predict per-frame weights with five pyramid levels; normalise with softmax over **all** frames. Mark missing frames with a validity mask. Loss: SMAPE + brightness + temporal difference against the *reference's* temporal difference, never plain frame-to-frame equality. Artist strength = blend with noisy input. Target 100–400 ms [E].

**Data and training [E from our measurements].** 800 clips × 16 frames at 512×512 and 4,096 spp cost roughly 7–22 h of tracing with simplified materials, and perhaps 1–3 days with full ones. About 40 fp16 channels need about 270 GB per noise level. Use independent seeds for input and target. Randomise camera, sun, roughness, brushing, exposure, 1–128 spp, volumes and engine states; **hold out whole shots and one vehicle configuration**, not just frames. Crops of 256×256, 8–16 frames, mixed precision and checkpointing should fit in 12 GB at small batches. Plan 10–20 experiments: about 200–600 GPU hours in total, so rent cloud cards for parallel runs. Train in PyTorch; only weights and inference enter Blood. Noise2Noise [R abstract, 26] allows noisy targets, but non-linear losses bias it [E].

**Inference.** Check every layer against fp32. Keep final radiance filtering in fp16/fp32 even if the network is 8-bit. Fuse convolution, activation and pooling. Query supported matrix types at run time.

**Patents.** Disney/Pixar hold US 11,532,073 on temporal denoising with neural networks [R, 27]; NVIDIA holds US 12,347,076 on joint surface/volume denoising [S, 28]. I did not analyse the claims. Seek advice before commercial distribution.

## 5. Open questions and tests

Use 48-frame clips of all three scenes, with 16k+ spp references checked with two independent halves. Test 1, 4, 16, 32, 64 and 128 spp. Measure FLIP, HDR relative error, mean brightness, and temporal error (difference of output changes from reference changes), plus video.

| Question | Test | Decision |
|---|---|---|
| Is virtual motion good enough on the cylinder? | Pad orbit; roughness 0.05–0.4; surface / single-curvature / directional / both | Least ghosting at equal sharpness |
| Can hand filters handle engine-bay light? | 4–128 spp, own filter against OIDN and DLSS-RR | If neural wins at equal time, prioritise step 4 |
| Does temporal film denoising earn its cost? | 1, 3, 5, 7 frames against more spp | Smallest window on the time/error curve |
| Does the network cope with motion blur? | Spinning/launching vehicle at 180° shutter, trusses | Else layered or sharp-render fallback |
| Can we reach 30 billion multiply-adds in 5 ms? | Untrained network, random weights, fp16/int8, matrix on/off, **before collecting data** | Fixes network size |
| Volume velocity or optical flow? | Steam with moving camera; re-entry glow separately | Better temporal error |

**First gate:** 50–100 clips, a small single-frame network, one week. If it does not beat OIDN with identical inputs on held-out shots, fix the data before enlarging the model.

## 6. Sources

1. [Dahlberg, Adler, Newlin 2019, film production](https://media.disneyanimation.com/technology/publications/2019/2019-ILM-Disney-Pixar-ML-Talk-Denoising-In-Feature-Film-Production.pdf)
2. [Hofmann et al. 2023, surfaces and volumes](https://d1qx31qr3h6wln.cloudfront.net/publications/hofmann_i3d2023.pdf)
3. [Bálint et al. 2023, partitioning pyramids](https://www.cl.cam.ac.uk/~rkm38/pdfs/balint2023neural_partitioning_pyramids.pdf)
4. [Bálint et al. 2026, sample adaptively](https://arxiv.org/abs/2602.08642)
5. [Schied et al. 2017, SVGF](https://research.nvidia.com/sites/default/files/pubs/2017-07_Spatiotemporal-Variance-Guided-Filtering%3A/svgf_preprint.pdf)
6. [Thomas et al. 2022, joint denoising and supersampling](https://diglib.eg.org/server/api/core/bitstreams/3886d450-d301-4428-bba5-5b4a45ddd70e/content)
7. [Schied et al. 2018, A-SVGF](https://cg.ivd.kit.edu/publications/2018/adaptive_temporal_filtering/adaptive_temporal_filtering.pdf)
8. [NRD documentation](https://github.com/NVIDIA-RTX/NRD)
9. [Unreal NFOR documentation](https://dev.epicgames.com/documentation/unreal-engine/nfor-denoiser-in-unreal-engine)
10. [Kazmierczyk et al. 2025](https://dl.acm.org/doi/10.1145/3728297) ([PDF](https://gpuopen.com/download/I3D25_Joint_Denoising_Upscaling_Multi-branch_Multi-scale_Feature%20Network.pdf))
11. [FSR Ray Regeneration manual](https://gpuopen.com/manuals/fsr_sdk/techniques/denoising/)
12. [DLSS-RR integration guide](https://github.com/NVIDIA/DLSS/blob/main/doc/DLSS-RR%20Integration%20Guide.pdf)
13. [DLSS 4 technical report](https://research.nvidia.com/labs/adlr/DLSS4)
14. [Vogels et al. 2018](https://studios.disneyresearch.com/wp-content/uploads/2019/03/Denoising-with-Kernel-Prediction-and-Asymmetric-Loss-Functions-1.pdf)
15. [OIDN documentation](https://github.com/RenderKit/oidn), [releases](https://github.com/RenderKit/oidn/releases)
16. [OIDN 3 talk, Blender Conference 2026](https://conference.blender.org/2026/presentations/4172/)
17. [OIDN 3 runtime issue](https://github.com/pmndrs/denoiser/issues/16)
18. [OIDN network source](https://github.com/RenderKit/oidn/blob/master/training/model.py)
19. [Vulkan registry](https://github.com/KhronosGroup/Vulkan-Docs/blob/main/xml/vk.xml), [cooperative matrix 2](https://github.com/KhronosGroup/Vulkan-Docs/blob/main/appendices/VK_NV_cooperative_matrix2.adoc), [cooperative vector](https://github.com/KhronosGroup/Vulkan-Docs/blob/main/appendices/VK_NV_cooperative_vector.adoc)
20. [WebGPU subgroup matrix draft](https://github.com/gpuweb/gpuweb/blob/main/proposals/subgroup-matrix.md)
21. [WebGPU denoiser runtime measurements](https://github.com/pmndrs/denoiser/blob/main/docs/site/guides/choosing-a-runtime.mdx)
22. [Noisebase SampleSet v1](https://balint.io/noisebase/datasets/sampleset_v1.html)
23. [NRD licence](https://github.com/NVIDIA-RTX/NRD/blob/master/LICENSE.txt)
24. [NRD virtual position code](https://github.com/NVIDIA-RTX/NRD/blob/master/Shaders/Common.hlsli)
25. [Primary surface replacement](https://developer.nvidia.com/blog/rendering-perfect-reflections-and-refractions-in-path-traced-games/)
26. [Lehtinen et al. 2018, Noise2Noise](https://arxiv.org/abs/1803.04189)
27. [US 11,532,073](https://patents.google.com/patent/US11532073B2/en)
28. [US 12,347,076](https://patents.google.com/patent/US12347076)
