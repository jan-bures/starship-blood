# 05 Materials, BSDFs and texturing

Marks: **read** = I opened the source; **reported** = second hand; **estimate** = my reasoning or hand arithmetic. Nothing was rendered for this report.

## 1. Recommendations, in order of benefit for effort

| # | Build | Expected gain | Serves |
|---|---|---|---|
| 1 | **Bake the film materials.** Large-scale colour, dirt, occlusion and edge wear go into textures per part; fine grain goes into tiling textures. Path hits only read textures. | Aim: most of the film's factor 3-6 (estimate; that factor also contains motion blur) | both |
| 2 | **One small closed BSDF**: metal (GGX, F82 tint, anisotropy, energy compensation), dielectric with diffuse, optional coat. OpenPBR names, not all of OpenPBR. | One shader path, less divergence; correct light between metal parts | both (phones: without the coat) |
| 3 | **Bounded VNDF sampling plus Turquin compensation** | Less noise on rough metal for about 5 extra lines | film |
| 4 | **Ray cones for mip selection**, widened by roughness | About 10 % of frame time in the paper; also less noise | film |
| 5 | **Normal variance moved into roughness**, at baking time and again through the mips | Removes sparkling highlights at 1-64 spp | both, most visible on phones |
| 6 | **Heat tint as a small table** (thickness × angle → RGB) | Correct colour for one texture read | both |
| 7 | **Frost and soot as coverage layers** mixed into the parameters | One BSDF evaluation instead of three | both |
| 8 | Glints for frost, only at the camera hit | Looks only; about 1 ms (section 2) | film, later |


### Why baking comes first
I read our material builder (`src/bl_lib.js`). A typical "steel" hit in the film evaluates:

- an ambient occlusion node with **3 rays** and a bevel node with **4 samples** that trace rays;
- 6 box-projected pictures (up to 3 reads each where projections blend);
- several noises of 2-7 octaves;
- bump chains, which evaluate their height input again at offset points.

So the cost is not only noise: **every shaded hit can start additional rays.** Neither the occlusion nor the bevel depends on the view, so both can be baked completely (read, our code).

## 2. The 4 % darkness: missing energy compensation is not the cause

I compared Retina commit `45162c36` with the Cycles 5.2 kernel source on this machine (**read**, both).

**Both compensate.**

- Cycles: the glTF import uses the Principled BSDF. The importer leaves the GGX variant at the node's default (multiscatter, from memory). Its factor is `1 + Fms·(1-E)/E`, where `Fms = Fss·Eavg/(1-Fss(1-Eavg))`.
- Retina (`reflejo.glsl`): `mas = 1 + F0·(1-E)/E`, with a polynomial for `1-E`. This is exactly Turquin's equation 16 (read).

Hand calculation at roughness 0.5 and cos θ 0.5, where 1-E ≈ 0.14 (estimate):

| F0 | Retina | Cycles |
|---|---|---|
| 0.6 | 1.097 | 1.095 |
| 0.2 | 1.032 | 1.035 |

That is ±0.3 % per bounce. At roughness 1, Retina would even be *brighter*. Leaving compensation out entirely would cost 3-10 % per bounce here, so it matters for our renderer, but it does not explain this difference.

**Better suspect: partly metallic materials.** glTF defines `mix(dielectric, metal, metallic)` between two complete BRDFs (read), and Cycles follows that. Retina instead mixes F0 first and multiplies the diffuse part by `1 - F(mixed F0)`. The metal's high reflectance therefore wrongly dims the diffuse part. Reflectance at normal incidence, by hand (estimate):

| Material | Retina | Correct | Difference |
|---|---|---|---|
| `nozzle_in`, red (m 0.85, c 0.20) | 0.201 | 0.205 | -2.0 % |
| `rvac_in`, red (m 0.85, c 0.33) | 0.322 | 0.334 | -3.7 % |
| steel with dirt (m 0.9, c 0.46) | 0.445 | 0.462 | -3.8 % |
| `gimbal_cast` (m 0.35, c 0.60) | 0.534 | 0.610 | -12 % |

The size is right for one or two bounces. The error grows with brightness, so warm materials lose most in red, as measured (red 0.958, green 0.963, blue 0.967 of Cycles). Our dirt layer also lowers `metallic` on almost all steel, so the case is common.

**This is a hypothesis, not proof.** Other candidates are the clamp and light cache, if the reference was made in the fast mode, and the handling of tilted shading normals. Both programs reject sampled directions below the true surface, so that check is not the difference. The decisive test is in section 5.

## 3. State of the art

**OpenPBR 1.1.2** (October 2026, **read**). Metal uses the F82-tint Fresnel; layers combine by albedo scaling; fuzz follows Zeltner 2022; thin film follows Belcour and Barla 2017 and is non-absorbing. Use it as the parameter language.

**Sampling GGX.**

- Spherical caps (Dupuy and Benyoub 2023, **read**) draw the same distribution as Heitz 2018 with simpler code.
- Bounded VNDF (Tokuyoshi and Eto 2024, **read**) also avoids most directions that end below the surface. In a 4K path-traced room, RMSE fell from 0.122 to 0.063 at 256 spp and from 1.156 to 1.00 at 1 spp, for 9 % more time (Radeon RX 7900 XTX), because fewer paths end early. Little gain for strongly anisotropic metal.
- Cycles 5.2 still uses Heitz 2018 and Retina uses the unbounded cap (read), so this is a cheap advantage.

**Energy compensation.** Turquin (**read**) needs one 32×32 table, or 3D for further parameters. It is not reciprocal, which does not matter for a path tracer that starts at the camera. At α = 1 single scattering loses about 60 %.

**Steel data.** Ellipsometry of film-free 18-8 stainless steel gives n = 2.67, k = 4.03 at 546 nm (Matsuda et al. 1975, **read**, abstract). From that I calculate (estimate):

- F0 ≈ 0.64; our 0.585-0.60 is plausible for used steel;
- reflectance at 82° ≈ 0.63, where Schlick gives 0.81, so **F82 tint ≈ 0.78**;
- plain Schlick therefore makes steel about 4 % too bright per diffuse-like bounce.

I found no open visible-light n,k table for 304 or 304L. Karlsson and Ribbing 1982 measured eleven grades (reported; not readable).

**Heat tint.** A published chart for one hour in air: pale yellow 290 °C, straw 340, brown 390, purple 420-450, blue 540, dark blue 600 (**read**, trade source). Thickness is roughly 20 nm for straw and 50-100 nm for blue (reported). Measured passive films on this steel absorb light (k 0.1-0.6, **read**), while the Belcour-Barla/OpenPBR film does not. Hence a table from a spectral multilayer calculation. Drive the look by thickness; the chart does not hold for seconds of heating.

**Brushed and rolled steel.** Anisotropic GGX is enough at our distances. Resolved scratches belong in the normal map; wave-optical scratches (2018, reported) are not worth it here.

**Glints.** All timings are full-screen shading, **read**:

| Method | Cost | Limits |
|---|---|---|
| Deliot and Belcour 2023 | 2.1 against 1.4 ms, RTX 4090, 4K, one light | No importance sampling; not strictly energy conserving |
| Kneiphof and Klein 2025, sky light | 2.4-3.0 against 1.5-1.8 ms, same card | Twice the environment map memory |
| Kemppinen et al. 2025 | 1.6-3.4 ms, RTX 3090, 1080p, 3 lights | Importance sampling and anisotropy; not energy conserving |

**Layered and neural materials.**

- Position-free simulation (Guo et al. 2018) is the reference but noisy (reported).
- Neural appearance models (Zeltner et al. 2024, **read**): 1.6-4.1× faster frames than *their complex* layered materials (RTX 4090). Ours are simpler.
- Hybrid microfacet and neural (preprint 2026, **read**): RTX 5080, 1080p, 7 bounces: 1.1 ms analytic, 1.6 ms with the network at the first hit, 2.94 ms at every hit; hardly any visible benefit after two bounces.
- Neural Material Adapter (Disney 2026, **read**): a network supplies direction-dependent Principled parameters; perhaps for the tile glaze later.

**Texture detail for rays.** Improved ray cones (Akenine-Möller et al. 2021, **read**): 98 → 90 ms on an RTX 2080 against always reading mip 0; ray differentials gain slightly less. Cycles 5.2 now also picks one randomised mip level and widens the footprint by lobe roughness (read in source).

**Stochastic filtering** (Pharr et al. 2024, **read**). Read one random texel and shade. RTX 4090, 4K: 2.9× for a costly DCT-compressed format, 7.9× together with random triplanar. With ordinary hardware-filtered textures there is little to gain. Under magnification it aliases; the 2025 follow-up shares texels between pixels for 0.04-0.14 ms (**read**).

**Procedural cost.**

- Stochastic noise (Fajardo and Pharr 2023, **read**) evaluates one random octave or term. Fractal Perlin fell from 71.9 to 5.9 ns on an RTX 4090, but a whole scene gained only 1.3× on the GPU; heavier noises gained up to 5.9×. Feeding it into normals or other non-linear inputs adds bias.
- Selective caching (Schüßler et al. 2025, **read**) chooses which graph nodes to cache; total time fell to 38 % at 256 spp. Caching only final outputs often did *not* pay off for one frame. It is a CPU implementation. Our textures serve thousands of frames, which favours full baking.

**Neural texture compression.**

- NVIDIA RTXNTC 0.10.1 beta (**read**): a 2K material takes 2.5 MB against 12 MB in BCn. Needs Vulkan `VK_NV_cooperative_vector`, recommended from Ada upwards; delivers unfiltered texels; NVIDIA licence.
- Extra cost 0.5-0.7 ms per 1440p frame on an RTX 5070 (reported). Intel's variant keeps hardware filtering: 0.55 ms at 1080p on a B580 (2025, **read**).

## 4. What not to do

- **No general node graph at hits.** Keep it only as the baker's input.
- **No occlusion or bevel rays during rendering.** Global light already provides real occlusion; an occlusion mask should only place dirt.
- **No triplanar at path hits** with 3 projections × 4 maps. Bake it, or choose one projection at random with probability equal to its weight. For diffuse colour that is unbiased; for normals it changes the look slightly.
- **No random-walk microfacets**; Cycles removed its version for noise and time (reported).
- **No neural textures before memory is short**: they tie the shader to one vendor.
- **No virtual texture streaming at first.** Bake per shot at the resolution needed.
- **No partly metallic values for dirt.** Store steel plus dirt coverage.

## 5. Traps and details

1. **Metalness.** Mix the results of two complete BRDFs. Never use `(1 - F(mix(0.04, base, m)))` on the diffuse part.
2. **Compensation.** `f_ms = f_ss·(1 + F0·(1-E(α,μ))/E(α,μ))`. Table on roughness rather than α, for more accuracy at low values. Anisotropic: use `α = sqrt(αx·αy)`, as Cycles does; this is an approximation. For dielectrics, scale the diffuse part by `1 - albedo`, not `1 - F`.
3. **Bounded VNDF**, with view direction `i` and `a = min(αx, αy, 1)`:
   `s = 1 + |i.xy|`, `k = (1-a²)s²/(s² + a²·i.z²)`; draw z from `(-k·i_std.z, 1]`.
   PDF: `D/(2(k·i.z + sqrt(αx²ix² + αy²iy² + i.z²)))`. With `i.z < 0` use the paper's old PDF. The weight is no longer `F·G2/G1`: divide by this PDF, also in MIS.
4. **Anisotropy, OpenPBR**: `αt = r²·sqrt(2/(1+(1-a)²))`, `αb = (1-a)·αt`. Cycles uses `aspect = sqrt(1-0.9a)`, so numbers do not transfer. Average brush directions as double angles; they have no sign.
5. **F82**: `F = Schlick - μ(1-μ)⁶·b`, with `b` precomputed per material.
6. **Ray cones**: `λ = ½·log2(texel area/triangle area) + log2|W| - log2|n·d|`. Widen by `σ² = ½·α²/(1-α²)`, using `σ/4` at the camera hit and `σ` later; clamp near α = 1.  NVIDIA holds patents near this area (US11443475, US10460504, reported); the paper's own code is stated to be public domain (reported). Check before any distribution.
7. **Filtering normals.** Store mean slope and slope variance; use `α'² = α² + 2·variance` per axis (LEAN idea, for Beckmann; GGX only approximately). A per-pixel version clamps the added α² to 0.18 (Tokuyoshi and Kaplanyan 2021, **read**). It needs neighbouring pixels, so only for raster and first hits. Do not add variance twice.
8. **Do not filter metal/dielectric borders blindly.** Averaging metalness or thickness over a mip invents materials. Choose a mip or texel at random and shade that.
9. **Film thickness** averages badly too; keep that map at low frequency.
10. **Formats (estimate).** BC7 colour + coverage, BC5 slopes, BC7 roughness/variance/anisotropy/thickness: 3 bytes per texel, 4 with mips. A 9 × 123 m hull has about 3,500 m²: 5 mm texels need 0.55 GB, 2 mm need 3.5 GB. So bake 5-10 mm globally and add shared tiling detail below that.
11. **Baking.** Pad islands for all mips; give instances a random offset; keep animated frost and soot as separate masks.
12. **Divergence.** Sort by one material class, not by texture. NVIDIA reports a further reduction with SER (11 → 24 %, RTX 5080) after reducing live state from 222 to 84 bytes (**read**).

**Parameter starting points (estimate).**

- *Tiles:* glassy black borosilicate coating: dielectric IOR 1.5, dark base, roughness 0.25-0.4 with small tilts per tile. Emittance and solar absorptance are both about 0.85 (reported).
- *Frost:* thin layers lerp from steel to white diffuse (0.8-0.9) by coverage, with ice specular (IOR about 1.31) and raised roughness.
- *Soot:* rough dielectric, albedo 0.03-0.06, by coverage, laid *over* frost and tint. EON (Portsmouth et al., **read** in part) is a suitable energy-preserving rough diffuse for frost, concrete and soot.

## 6. Open questions and tests

1. **The 4 %:** in the `engines` scene, round every `metallicFactor` to 0 or 1 and render both references. If the difference falls below 1 %, the cause is found. Then change only Retina's mixing formula. Also check that its reference used `exact`.
2. **White furnace:** a sphere for each material (metal 0, 0.35, 0.85, 1; roughness 0.05-1; α ratios to 10) under uniform light. A base-1 metal must return 1.00 ± 0.01.
3. **Where the film time goes:** in `film_time.py`, separately remove (a) occlusion and bevel, (b) bumps, (c) all textures and noise, (d) motion blur. This decides how much baking can really bring.
4. **Baking quality:** three close-ups with 2, 5 and 10 mm texels, against the procedural film picture.
5. **Bounded VNDF:** `engines` at equal *time*, isotropic and anisotropic.
6. **Variance in mips:** `day`, slow camera move, 4 spp denoised; measure flicker.
7. **F82 0.78 against 1.0** on the hull, beside photographs at grazing angles.

**Not found:** a measured BRDF for used 304L, frost on metal or a flown tile; a published Ada timing for baked against procedural film materials. The shared web search allowance ran out, so snow, soot and 2026 filtering papers are covered thinly.

## 7. Sources

- [OpenPBR specification](https://academysoftwarefoundation.github.io/OpenPBR/)
- [Bounded VNDF Sampling](https://gpuopen.com/download/publications/Bounded_VNDF_Sampling_for_the_Smith-GGX_BRDF.pdf), [Spherical caps](https://arxiv.org/abs/2306.05044), [Turquin](https://blog.selfshadow.com/publications/turquin/ms_comp_final.pdf)
- [Retina source, `reflejo.glsl`](https://github.com/BenGFly/retina/blob/45162c36eaa3f85c84aa38f4a66269034b38cd85/shaders/reflejo.glsl); Cycles 5.2 kernel: `closure/bsdf_microfacet.h`, `closure/bsdf_util.h`, `closure/bsdf.h`, `svm/closure.h`, `util/image_2d.h`; [Cycles change to albedo scaling](https://projects.blender.org/blender/blender/pulls/107958) (reported)
- [glTF 2.0 specification, Appendix B](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/Specification.adoc)
- [Steel constants, 1975](https://www.jstage.jst.go.jp/article/jinstmet1952/39/8/39_8_848/_article/-char/ja), [Steel and its oxides, 1982](https://doi.org/10.1063/1.331503) (reported), [heat tint chart](https://tubingchina.com/Heat-tint-temper-colours-on-stainless-steel-surfaces-heated-in-air.htm), [oxide thickness](https://www.heattreattoday.com/?p=69814) (reported)
- [Glints, area lights](https://arxiv.org/abs/2408.13611), [Glints, sky light](https://arxiv.org/abs/2507.02674), [Glinty NDFs in constant time](https://perso.telecom-paristech.fr/boubek/papers/Glinty/), [Wave-optical scratches](https://light.informatik.uni-bonn.de/?p=373)
- [Neural appearance models](https://arxiv.org/abs/2305.02678), [Hybrid neural-microfacet](https://arxiv.org/abs/2608.09604), [Neural Material Adapter](https://studios.disneyresearch.com/app/uploads/2026/06/Neural-Material-Adapter-Transforming-Complex-Materials-into-Efficient-Analytic-BSDFs-Paper.pdf)
- [Ray cones](https://jcgt.org/published/0010/01/01/paper.pdf), [Projected-space NDF filtering](https://www.jcgt.org/published/0010/02/02/paper-lowres.pdf), [Filtering after shading](https://arxiv.org/abs/2407.06107), [Sample reuse](https://arxiv.org/abs/2504.05562)
- [Fast procedural noise](https://diglib.eg.org/bitstream/handle/10.2312/sr20231141/131-137.pdf), [Selective caching](https://diglib.eg.org/bitstreams/a04df5a8-f723-4735-b42c-e15b64278484/download)
- [RTXNTC](https://github.com/NVIDIA-RTX/RTXNTC), [Neural block compression](https://arxiv.org/abs/2506.06040), [RTX 5070 measurement](https://www.tomshardware.com/pc-components/gpus/benchmarking-nvidias-rtx-neural-texture-compression-tech-that-can-reduce-vram-usage-by-over-80-percent) (reported)
- [SER and live state](https://developer.nvidia.com/blog/path-tracing-optimization-in-indiana-jones-shader-execution-reordering-and-live-state-reductions/), [EON](https://arxiv.org/abs/2410.18026)
