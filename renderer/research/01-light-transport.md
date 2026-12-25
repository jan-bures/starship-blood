# 01 Light transport and sampling

December 2026. **[read]** = I opened the source (paper text, code or documentation). **[reported]** = second hand. **[estimate]** = own reasoning, untested. The search quota ran out part way; coverage of late 2026 is incomplete.

## 1. Recommendation first

**One sentence:** build a very clean unidirectional path tracer with explicit sun sampling, then add *one* shared world-space structure (a hash grid holding a small directional model of incoming light) that drives path guiding and Russian roulette in film. Keep ReSTIR for 1 to 4 samples per pixel (spp), where its correlation is worth the price.

What the budget allows **[estimate from the figures in the brief]**: with 42 ms per frame and about 10 ms kept for our own noise removal, 32 ms of tracing buys about 9 spp at the pad, 2 to 3 spp under the engines and 17 spp in orbit. At 64 spp, tracing takes about 230, 770 and 115 ms. The "under the engines" case therefore decides the design: it needs better paths, not only faster rays.

| # | Build | Film 16–256 spp | Real time 1–4 spp, ray traced | Browser/phone | Expected gain | Effort |
|---|---|---|---|---|---|---|
| 1 | Sun as analytic cone, sampled at every non-mirror vertex; sky without sun, with MIS compensation | yes | yes | yes | Mandatory. Published sky-sampling variance gain 2.75x in one scene [read] | days |
| 2 | Owen-scrambled Sobol for film; filter-matched spatiotemporal noise for real time | yes | yes | yes | Clear on smooth direct light, small on deep metal paths [estimate] | days |
| 3 | Roughness floor on secondary metal vertices, plus a separately stored residual | yes | yes | in the baker | Largest firefly reduction per line of code [estimate] | days |
| 4 | Hash-grid light field: guiding through resampling, guided Russian roulette | yes | later | in the baker | 1.5–3x under engines, about 1x in orbit [estimate] | 3–5 weeks |
| 5 | Variance-driven sample allocation | yes | no | no | 1.3–2x on frames with much sky [estimate] | 1 week |
| 6 | Radiance cache as path end after a rough bounce | preview only | yes | no | Shorter paths, bias | 1–2 weeks after 4 |
| 7 | Unified ReSTIR PT, 2026 form | experiment, spatial only | yes | no | Large at 1 spp, uncertain at 16 or more | 6–10 weeks |

Stop after step 5 and measure. Steps 1 to 5 stay unbiased except for the roughness floor.

### Film, 16 to 256 spp
1. Sample sun, sky and engine light at each vertex. No light tree: for 33 engines plus some floodlights, draw 8 to 32 candidates by power over squared distance, resample one, cast one shadow ray **[estimate]**.
2. Guide from the first sample, warm-started from the previous frame. This is our main advantage over still-image results, which pay for training each time. It stays unbiased if the field is frozen during a pass and the exact density is used.
3. Guided roulette with the same field.
4. Adaptive passes of 8 spp; pass independent half-buffers and variance to noise removal.

### Real time, 1 to 4 spp
- **On an RTX card:** direct and indirect light in one ReSTIR PT reservoir, unbiased setting as reference, radiance cache as optional path end.
- **On phones:** no path tracing. Bake indirect light with the film renderer, keep the sun direct, reuse the sampling patterns for soft shadows, plume and fog.

## 2. State of the art

### ReSTIR family
| Work | Result and cost at 1080p | Limits |
|---|---|---|
| GRIS / ReSTIR PT, Lin et al. 2022 [1] | Theory for reusing whole paths; 88-byte reservoir; measured on RTX 3090 | Temporal reuse slows convergence when frames are averaged. The authors use **spatial-only** reuse with independent iterations offline [read] |
| Conditional RIS, Kettunen et al. 2023 [2] | Reuses path suffixes, much less correlation; prototype 74 ms with 8 prefixes, 207 ms with 32 (RTX 4090) | Described by its authors as mostly theoretical [read] |
| Area ReSTIR, Zhang et al. 2024 [3] | Reuse over pixel area and lens; 14.0 ms against 9.5 ms for ReSTIR PT (RTX 4090) | More shifts and more cost [read] |
| Reservoir Splatting, Liu et al. 2025 [4] | Forward projection; first ReSTIR motion blur; 5–10 % faster and 10–20 % less error than Area ReSTIR's fast mode (RTX 4090) | Does not solve disocclusion [read] |
| ReSTIR BDPT, Hedstrom et al. 2025 [5] | Light paths plus caustic reservoirs (RTX 4090) | 8.2 GB unoptimised at 1080p. Offline, plain bidirectional tracing sometimes converges **faster** than resampling [read] |
| ReSTIR PG, Zeng et al. 2025 [6] | Fits guiding from resampled paths. Two scenes go from 21.0 to 34.1 ms and 9.6 to 13.4 ms, with error 0.46→0.31 and 0.30→0.20 (RTX 6000 Ada) | About 103 MB per bounce of path data; 152 bytes per cell [read; scene columns taken from the figure layout] |
| **ReSTIR PT Enhanced, Lin et al. 2026** [7] | 35.7→15.5 ms average of four scenes (RTX 5880 Ada), 2 × 64 bytes per pixel, one reservoir for all light | Its decorrelation is biased: 3.25 % mean absolute in a hard scene, worse on glossy surfaces. It can be switched off [read] |
| Compatibility-guided neighbours, Junkins et al. 2026 [8] | 6–29 % less error, 22–49 % less temporal covariance, for 2–5 % extra cost (RTX 5880 Ada) | Improves neighbour choice only [read] |

The 2026 version suits us best. Ray footprints replace hand-tuned limits, and its test with metal walls of roughness 0.3 shows clearly less noise. On our weaker card the published 15.5 ms could become 25 to 30 ms **[estimate]**, the price of roughly two plain samples under the engines and of about seven at the pad. It must beat *that*, after noise removal.

For volumes, ReSTIR exists since 2021 [9] but cost 82–96 ms in one comparison (RTX 3090) **[read]**.

**Film use:** noise removal may take correlated blobs for detail; NVIDIA's documentation describes discarding resampled reservoirs at random to suit its neural denoiser [10] **[read]**. I found no published evidence of ReSTIR in film production.

### Path guiding
- **OpenPGL** (Apache 2.0) is the production reference, used in Blender, V-Ray, Karma and Hyperion. Its December 2025 presentation reports 1.6x average speedup in complex lighting at Disney (33x peak), and two Chaos scenes at 50:35→34:11 and 1:53:59→41:41 min [11] **[read, project's own numbers]**. GPU support was in progress; in the Cycles source I opened only the CPU device enables guiding [12] **[read]**.
- **Guiding through resampling** [13] **[read, course abstract only]**: plain mixing of material sampling and guiding can be *worse* than material sampling alone. Resampling candidates from both stays robust and approaches full product sampling: the right form for narrow steel lobes.
- **Real-time Markov chain guiding**, Alber et al. 2025 [14]: vMF lobes in hash grids, states of 44 bytes, unbiased, 13.0 ms full frame in a Quake scene on RX 7900 XTX; needs about 100 frames to settle. It reports effective sampling of *moderately* glossy reflection; many lights remain a weakness **[read]**. The simplest GPU starting point.
- **Illumination-aware subdivision**, Zheng et al. 2026 [15]: splits cells where light changes, not where samples pile up. Error 0.164 at 85 MB against 0.179 at 111 MB for a uniformly fine tree; total structure overhead 11.5 % **[read]**. It uses a k-d tree; moving it to a hash grid is our work.
- **Neural guiding** [16, 17] learns the product with the material. Both were tested without light sampling and roulette (RTX 3070, RTX 3080) **[read]**, so their gains do not transfer to us. Postpone.

### Radiance caches
- **SHaRC** [18]: hash grid, 40 bytes per voxel, 160 MiB for 2²² entries; the directional variant takes 64 bytes and 256 MiB. Traces about 4 % of pixels to update **[read]**.
- **Neural radiance cache**, Müller et al. 2021 [19]: about 2.6 ms for updates and queries at 1080p on RTX 3090, with little but non-zero bias **[read]**. Needs GPU training code: a second project for our translator.
- For metal, light leaving a surface depends strongly on direction, and a non-directional cache loses that. Cache *incoming* light and apply the exact material **[estimate]**. The same data then serves guiding.

### MIS, roulette and sample allocation
- **MIS compensation**, Karlík et al. 2019 [20]: subtract a constant from the sky density and renormalise. No run-time cost; 2.75x lower error in one scene, 3.28x with normal dependence **[read]**.
- **Correction factors**, Hua et al. 2025 [21]: learned multipliers on MIS weights. Up to 17.9x for *correlated bidirectional* samples, but 1.27x for resampled direct light **[read]**. Not worth it for our unidirectional core.
- **EARS 2022** [22] and **MARS 2024** [23] learn roulette and splitting; MARS reports 65 % better efficiency in a 10-minute bidirectional example **[read]**. Take the idea only.

### Caustics
Sunlight reflected from *rough* steel onto the pad needs no manifold solver: sample the pad's hemisphere, hit steel, sample the sun there. Only polished metal needs more. Specular manifold sampling with partitioning and ReSTIR (Hong et al. 2025 [24]) works at 1 spp on an RTX 4090, with an equal-time comparison at 24 ms. Its reuse is formulated for perfectly specular materials, and the test scenes are simple **[read]**.

### Sampling patterns
- **Hash-based Owen scrambling**, Burley 2020 [25]: no tables, any length, any order; bounded error in unfavourable cases **[read]**.
- **Screen-space blue noise** by shuffled Morton order [26] is easy but appears only at the full planned sample count **[read]**. It conflicts with adaptive sampling.
- **FAST noise**, Donnelly et al. 2024 [27] fits noise to the filter that follows; BSD-3 code and textures **[read]**. For the browser and the 1 spp renderer, not for film.

## 3. What not to do
- **No temporal ReSTIR in final frames.** Correlated error, flicker risk and trouble for noise removal.
- **No bidirectional tracing, vertex merging or photon maps in version 1.** Sun and sky are easily reached from the camera side; most light paths would be wasted.
- **No light tree, no neural guiding, no neural cache** before the simple forms are measured.
- **No radiance cache as path end in final film** without a residual test; it blurs contact light between tiles and trusses.
- **No global clamp as firefly cure.** It removes exactly the metal interreflection we want.
- **No copying from RTXDI or SHaRC.** Their NVIDIA SDK licence [28] demands notices and restricts distribution. Write from the papers. I did **not** check patents.

## 4. Traps and details

**Sun.** Half-angle about 0.266°, solid angle Ω ≈ 6.8·10⁻⁵ sr, uniform cone density 1/Ω ≈ 14,700 sr⁻¹. The GGX reflection density peaks near 1/(4πα²), with α = roughness² and normal incidence. It passes the sun density only for α < 0.0024. For real steel sun sampling therefore always wins; keep MIS only for near-mirrors. In 32-bit floats compute 1−cosθ as 2·sin²(θ/2). If the sun stays in the sky image as well, it is counted twice.

**Sky density.** p' = max(0, p − 2(1−c)·p̄) / b, with c the share of sky samples, p̄ the mean density over the sphere and b the normalising constant; equal shares subtract the mean itself. The material technique must cover every direction where p' = 0. Evaluate p' and not p in the weights.

**Guiding by resampling.** Draw M = 2 to 4 directions from the mixture q = c·p_bsdf + (1−c)·p_guide. Weight wᵢ = p̂(ωᵢ)/q(ωᵢ), with p̂ = lum(f·cosθ)·(L̃(ω) + ε·L̄). Choose one in proportion to w; the contribution factor is W = (1/p̂)·(1/M)·Σw.
- Combining with light sampling needs a density, but the resampled one is unknown. Use q as stand-in in *both* MIS weights: the weights still sum to one, so the result is unbiased, only not optimal.
- Learn from light that arrives through sampled directions. Leave out the sun's direct part, which light sampling already covers, or the lobes will all point to the sun.
- For lobes narrower than the guide can represent (α below about 0.05) use the material alone **[estimate]**.
- vMF density: κ/(2π(1−e^(−2κ)))·e^(κ(μ·ω−1)). This form avoids overflow. From mean cosine r: κ ≈ (3r − r³)/(1 − r²). Cap κ and shrink r towards 0 at low sample counts.

**Hash grid.** Key: quantised position, level by distance, dominant normal, material class. Four lobes at 152 bytes (figure from [6]) × 2¹⁹ cells ≈ 80 MB. Jitter lookup positions, or cell borders become visible in the noise. Moving rocket: store cells in *object* space per rigid part, otherwise learned light smears at lift-off. Two buffers: read one, atomically add to the other, fit between passes. Thin sheets need the normal in the key or light leaks through.

**Roulette.** Survival q = clamp(throughput × expected remaining light / pixel estimate, 0.05, 1), starting after bounce 3. Throughput-only roulette with guiding ends good paths too early [13]. Splitting at most 4, first rough vertex only.

**Roughness floor.** After the first rough scatter use α' = max(α, α_floor), with α_floor from 0.1 to 0.2 falling with spp. The second moment from a sunlit metal vertex scales roughly with 1/α², so 0.05→0.15 gives about nine times less **[estimate]**. This is bias in shape, small in energy if the material conserves energy. Log the difference on test frames.

**Cache path ends.** SHaRC's test: cone width 2L·√(0.5a²/(1−a²)) with a = roughness², compared with voxel size. For roughness 0.3 this gives 0.13·L: after 5 m a 0.6 m spread, after 1 m only 0.13 m. Use it only if the previous vertex was rough and the segment is longer than a voxel.

**ReSTIR.** Reconnect if both footprints, 1/(p·G) forward and backward, are at least 0.0002 × the primary footprint; keep a floor on the vertex before the connection. The paper uses the value 0.2 for that floor; copy its roughness convention, not only the number. Confidence cap 20. Shade with the vector sum of weights to reduce colour noise. Do not replay roulette inside a shift. Keep the unbiased mode as a test path. Reuse across different shutter times needs a time-aware shift: reject such neighbours, or replay at the neighbour's time.

**Sobol.** Give the best early dimensions to pixel, time and first sun sample, in 2D or 4D groups; pad later bounces with shuffled copies. One scramble seed per dimension group and pixel, a new seed per frame. For the fast Owen hash use the corrected constants in [29], and randomise seeds first: consecutive seeds are not sufficient.

**Adaptive sampling.** Decide in passes, from the difference between half-buffers, at least 16 spp, and widen the mask by a few pixels. Cycles does nearly this [12]. An all-black pixel under the engines may just have found no light yet, so compare with neighbours.

**The 4 % darkness against Cycles.** This may be energy loss compounding: 1 % lost per metal bounce over four bounces is 4 % **[estimate]**. Check multiple-scattering compensation in the material, then bounce limits, shading normals and clamps.

## 5. Open questions and tests

Common method: reference of at least 16,384 spp from our *own* renderer with all bias off, cross-checked with Cycles. Measure error against **time**, before and after noise removal, using relative squared error, FLIP and signed mean error. Use 48-frame clips, since a still hides correlation.

| Question | Test | Decision |
|---|---|---|
| Does guiding pay under the engines? | Material sampling against guided resampling at 16, 64, 256 spp; include training time | Keep if ≥1.4x at 64 spp; disable per scene if <1.05x (likely orbit) |
| Does a warm start work? | 48 frames, field reset or carried over | Error in frame 2 onward at 16 spp; look for trails behind moving parts |
| Which directional model for brushed steel? | 1, 4, 8 vMF lobes; roughness 0.1, 0.2, 0.3, 0.5; streaks included | Smallest model within 10 % of the best |
| Is spatial-only ReSTIR useful for film? | 4, 16, 64 independent iterations against equal-time guiding, through *our* noise remover | Adopt only if better after noise removal in motion |
| What does the roughness floor lose? | Difference images of pad and engine bay | <1 % mean energy and no visible loss of glints |
| Can a cache serve previews? | Cache ends after first or second rough bounce | Leaks at tiles and trusses, signed error <2 % |
| Why 4 % darker? | Furnace test, then rough metal box at 1, 2, 4, 8, 12, 32 bounces | Loss per bounce identifies material or path cut |

**Biggest uncertainty:** whether a small vMF model captures the narrow, many-times-reflected light between brushed panels well enough. Published gains come mostly from diffuse or mixed scenes, and none of the work I read tests a scene dominated by metal under sunlight. Test row 1 with a simple uniform grid first.

## 6. Sources
1. [GRIS / ReSTIR PT](https://graphics.cs.utah.edu/research/projects/gris/sig22_GRIS.pdf)
2. [Conditional RIS](https://research.nvidia.com/labs/rtr/publication/kettunen2023conditional/kettunen2023conditional.pdf)
3. [Area ReSTIR](https://graphics.cs.utah.edu/research/projects/area-restir/AreaReSTIR-SIGGRAPH2024.pdf)
4. [Reservoir Splatting](https://research.nvidia.com/labs/rtr/publication/liu2025splatting/liu2025splatting_paper.pdf)
5. [ReSTIR BDPT](https://research.nvidia.com/labs/rtr/publication/hedstrom2025restir/hedstrom2025restir.pdf)
6. [ReSTIR PG](https://research.nvidia.com/labs/rtr/publication/zeng2025restirpg/zeng2025restirpg_paper.pdf)
7. [ReSTIR PT Enhanced](https://research.nvidia.com/labs/rtr/publication/lin2026restirptenhanced/lin2026restirptenhanced.pdf), [supplement](https://research.nvidia.com/labs/rtr/publication/lin2026restirptenhanced/lin2026restirptenhanced_supplemental.pdf)
8. [Compatibility-Guided Neighbor Selection](https://research.nvidia.com/labs/rtr/publication/junkins2026compatibility/junkins2026compatibility.pdf)
9. [Volumetric ReSTIR](https://graphics.cs.utah.edu/research/projects/volumetric-restir/volumetric_restir.pdf)
10. [RTXDI, ReSTIR PT documentation](https://github.com/NVIDIA-RTX/RTXDI/blob/main/Doc/RestirPT.md)
11. [OpenPGL proposal to the Academy Software Foundation, December 2025](https://tac.aswf.io/meetings/2025-12-10/OpenPGL-ASWF-project-proposal.pdf); [repository](https://github.com/OpenPathGuidingLibrary/openpgl)
12. Cycles source: [CPU device](https://github.com/blender/cycles/blob/main/src/device/cpu/device.cpp), [OptiX device](https://github.com/blender/cycles/blob/main/src/device/optix/device.cpp), [sampling pattern](https://github.com/blender/cycles/blob/main/src/kernel/sample/pattern.h), [adaptive sampling](https://github.com/blender/cycles/blob/main/src/kernel/film/adaptive_sampling.h)
13. [Path Guiding in Production, SIGGRAPH 2025 course abstract](https://sherholz.github.io/siggraph2025-path-guiding-course/static/pdfs/siggraph2025-course-path-guiding-extended-abstract.pdf)
14. [Real-Time Markov Chain Path Guiding](https://publikationen.bibliothek.kit.edu/1000183700/163345225)
15. [Illumination-Aware Spatial Subdivision, EGSR 2026](https://studios.disneyresearch.com/app/uploads/2026/06/Illumination-aware-Spatial-Subdivision-for-Path-Guiding-paper.pdf)
16. [Neural Parametric Mixtures for Path Guiding](https://arxiv.org/abs/2504.04315)
17. [Neural Path Guiding with Distribution Factorization](https://arxiv.org/abs/2506.00839)
18. [SHaRC integration guide](https://github.com/NVIDIA-RTX/SHARC/blob/main/docs/Integration.md)
19. [Real-time Neural Radiance Caching](https://arxiv.org/abs/2106.12372)
20. [MIS Compensation](https://cgg.mff.cuni.cz/~jaroslav/papers/2019-mis-compensation/2019-karlik-mis-compensation-paper.pdf)
21. [Correct your balance heuristic](https://graphics.cg.uni-saarland.de/papers/hua-2025-sig-correct-balance.pdf)
22. [EARS](https://graphics.cg.uni-saarland.de/publications/rath-sig2022.html) (abstract only)
23. [MARS](https://graphics.cg.uni-saarland.de/papers/meyer-2024-sigasia-mars.pdf)
24. [Partitioned specular manifold sampling with ReSTIR](https://research.nvidia.com/labs/rtr/publication/hong2025partition/hong2025partition_paper.pdf)
25. [Practical Hash-based Owen Scrambling](https://jcgt.org/published/0009/04/01/paper.pdf)
26. [Dithered blue noise by Owen scrambling, N. Vegdahl](https://psychopath.io/post/2022_07_24_owen_scrambling_based_dithered_blue_noise_sampling)
27. [FAST noise paper](https://media.contentapi.ea.com/content/dam/ea/seed/presentations/seed-id3-2024-spatio-temporal-sampling-paper.pdf), [code](https://github.com/electronicarts/fastnoise)
28. [RTXDI licence](https://github.com/NVIDIA-RTX/RTXDI/blob/main/LICENSE.txt), [SHaRC licence](https://github.com/NVIDIA-RTX/SHARC/blob/main/License.md)
29. [Building a Better LK Hash](https://psychopath.io/post/2021_01_30_building_a_better_lk_hash)
