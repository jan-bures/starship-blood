# 09 Camera, colour, realism and proof of correctness

Status of claims: **read** = I opened the source. **reported** = second hand. **estimate** = my reasoning or my own small calculation (section 4.1). **bench** = computed from our own `bench/results/*.json` of 24 December 2026.

## 1. Recommendation, in order of benefit for effort

| # | Build | Serves | Expected gain |
|---|---|---|---|
| 1 | **Proof harness before features:** furnace and chi-square tests per material, Welch test per 32x32 tile against Cycles, fixed seeds | both | Finds errors like the 4 % gap in minutes. That gap is now larger than the denoised noise |
| 2 | **Energy-preserving rough metal** (table-based multiple-scattering compensation) | both | Avoids losing about 1 to 16 % per bounce on metal of roughness 0.3 to 0.5 (estimate) |
| 3 | **Light transport in linear Rec.2020 RGB**, scene-referred, half float. Store the *film* EXR untouched; put the look afterwards | both | Same cost as now; fewer impossible flame colours |
| 4 | **Exposure fixed in absolute units** (EV100), flame and sun in one scale, highlights left to clip | both | Probably the strongest "real footage" cue for launches |
| 5 | **One view transform baked to a 3D table**, AgX first, ACES 2 as second look | both | One table lookup, same look in browser and film |
| 6 | **Camera chain as a post pass:** optical blur and glare on linear light, then exposure, noise, response, compression. Time and lens sampled in the path tracer | film; reduced version in browser | High realism for low cost |
| 7 | **Optional spectral build, 4 wavelengths per path** | film, reference mode | Correct tinted metal, narrow flame bands, low sun. Measured extra cost 2 to 36 % elsewhere |
| 8 | Heat shimmer field, measured ghosts | film, a few shots | Only for long lenses and hot air |

**Decision on spectral:** do not make it the default, but design for it now. Write the material and light interface with a type `Spectrum` that is three numbers today and four tomorrow, and generate both variants from the same Blood source. Cost is no longer the argument against it; data and duplicate testing are.

## 2. State of the art

### 2.1 Spectral or RGB

- **Peters, "Spectral rendering" parts 1 to 3, November 2025** ([part 2](https://momentsingraphics.de/SpectralRendering2Rendering.html), [part 3](https://momentsingraphics.de/SpectralRendering3Results.html)). One random number gives four jittered wavelengths; an 8 KiB table per light spectrum does the importance sampling; textures are converted to Fourier sRGB. **Read**, on an RTX 5070 Ti with locked clocks, 1080p, one path per pixel:

  | Scene | Path length | RGB | Spectral |
  |---|---|---|---|
  | Cornell box | 2 / 8 | 0.26 / 0.83 ms | 0.31 / 1.13 ms |
  | Bistro | 2 / 8 | 2.71 / 14.3 ms | 2.89 / 14.6 ms |

  So at most 0.3 ms. With a constant spectrum the pictures are nearly identical, with D65 slightly different in reds, and very different under narrow-band light. Limit: many different light spectra in one scene are an open sampling problem. The numbers do not transfer directly to our card, scenes or volumes.
- **Hero wavelength sampling, Wilkie et al. 2014** ([paper](https://cgg.mff.cuni.cz/wp-content/uploads/2021/05/WNDWH14HWSS.pdf)). Four equidistant wavelengths, combined with the balance heuristic when sampling densities depend on wavelength. **Read:** 3 to 10 % slower than a *single wavelength* on a CPU. That is not a comparison with RGB, although it is often quoted as one. At a dispersive interface the path falls back to one wavelength.
- **Choice of RGB primaries.** Langlands' colour checker test in Arnold, 10 bounces ([page](https://www.colour-science.org/anders-langlands)): RMS error against spectral, for a Rec.709 display, 0.0070 for Rec.2020, 0.0138 for Rec.709, 0.0154 for ACES primaries. **Read**; one scene only. I found no newer systematic study.

**Does it matter for us?** My calculation (4.1) gives a clear split:

| Case | RGB versus spectral |
|---|---|
| Clean steel in sunlight, 8 bounces | dE00 0.2 (Rec.709), 1.1 (Rec.2020): practically invisible |
| Clean steel lit by a 2200 K flame, 8 bounces | dE00 6 (Rec.709), 2 (Rec.2020) |
| Strongly heat-tinted metal, sunlight, 4 bounces | dE00 16 (Rec.709), 9 (Rec.2020); brightness 20 to 34 % wrong |
| Rayleigh path at 10 air masses, fitted coefficients | dE00 0.7 and 2.4 |
| Same at the horizon, 38 air masses | dE00 11 (Rec.709), 5.5 (Rec.2020); brightness 15 to 21 % wrong |

Hence: daylight pad and orbit in RGB; tinted engine bells, sunset from orbit and plasma lines are the cases that justify spectral. Precompute the **sky spectrally** and store Rec.2020 colours. That removes most of the sky error without a spectral path tracer.

**Flame.** A 2026 DLR study measures OH*, CH* and C2* in methane engine plumes ([EGU26 abstract](https://meetingorganizer.copernicus.org/EGU26/EGU26-11387.html), **read**; no numbers published there). C2 bands lie near 474, 516 and 564 nm (**reported**). A pure 516 nm line has red -0.77 relative to green in linear Rec.709 but -0.18 in Rec.2020 (**estimate**). I found no public calibrated spectrum of the Raptor plume.

### 2.2 View transforms

- **ACES 2** ([documentation](https://docs.acescentral.com/system-components/output-transforms/), **read**): tone curve on lightness, chroma compression, gamut compression, in a simplified Hellwig 2022 appearance model. Apache 2.0 ([code](https://github.com/ampas/aces-core)). Users report hard transitions around the sun and in saturated blue; developers name invertibility and reaching the gamut corners as the trade-off ([thread](https://community.acescentral.com/t/aces-2-0-seeing-a-few-issues/5812), **read**). Those are our sky and our flame.
- **AgX**, Blender's version ([repository](https://github.com/EaryChow/AgX), **read**): 16.5 stops, picture formed in BT.2020, bright saturated light fades smoothly to white. This suits flame. The page did not show a licence: check before copying its tables.
- **Khronos PBR Neutral** ([specification](https://github.com/KhronosGroup/ToneMapping/blob/main/PBR_Neutral/README.md), **read**): reproduces base colours exactly, compresses only above about 0.8, SDR only. Made for product pictures, so use it as a *material inspection view*, not for film.

### 2.3 Camera

- **Lens flare and lens models.** *Precomputed Lens Transport Maps*, Chen et al. 2026 ([arXiv 2605.04017](https://arxiv.org/abs/2605.04017), **read**): a small network replaces tracing through the lens, 12 to 15 times faster (74 s against 1180 s at 32,768 spp), includes ghosts. Limits: rotationally symmetric, fixed focal length and aperture, retraining otherwise. Polynomial optics also exist for real time ([Bodonyi et al. 2024](https://link.springer.com/article/10.1007/s00371-024-03625-7), **reported**; page unavailable).
- **Glare.** Convolution with a measured or diffraction kernel conserves energy; the cheap mip-chain bloom in Unreal does not, per Epic ([documentation](https://dev.epicgames.com/documentation/en-us/unreal-engine/bloom-in-unreal-engine), **read**).
- **Air turbulence.** Chimitt et al. 2022 ([arXiv 2210.06713](https://arxiv.org/abs/2210.06713), **read**): correlated random fields of tilt and blur made by Fourier transform, 25 ms per 512x512 frame; about 8 fps on a GTX 1080 Ti with interface. For film we need only the tilt field plus one blur.

### 2.4 What viewers judge as real

Rademacher's controlled studies ([dissertation 2003](https://techreports.cs.unc.edu/papers/03-031.pdf), **read**) found significant effects for **soft shadows** and **rough, uneven surfaces**, and none for number of objects, variety of shapes or number of lights. Simple scenes, old study, but it argues for correct sun size, dents, weld seams, soot and roughness variation over more geometry. I found no study on rockets or industrial metal.

### 2.5 Error measures

| Measure | Use | Limits |
|---|---|---|
| relMSE, linear light | noise and speed of convergence | fireflies dominate; report the trimmed value *and* the removed energy |
| [FLIP / HDR-FLIP](https://github.com/NVlabs/flip), BSD-3, version 1.7 (**read**) | maps for single frames; HDR version covers all exposures | no time |
| [ColorVideoVDP](https://github.com/gfxdisp/ColorVideoVDP), MIT, 0.5.8 of December 2026 (**read**) | video, colour, HDR, result in "just objectionable differences" | needs absolute nits and a display description; no glare; needs a reference |
| [CGVQM](https://arxiv.org/html/2506.11546v1), Intel 2025, Apache 2.0 (**read**) | video of rendering faults. Correlation with viewers 0.87, against 0.74 for ColorVideoVDP and 0.69 for FLIP, on its *own* data set | 80 videos, no display model, heavy network |

**Use:** relMSE for research, ColorVideoVDP for "is this shot good enough", CGVQM as second opinion on denoiser faults, and the user's eye for release.

### 2.6 Statistical tests

- **Welch's t-test per tile**, Jung, Hanika, Dachsbacher 2020 ([paper](https://cg.ivd.kit.edu/publications/2020/welch/Jung2020Bias-lowres.pdf), **read**): finds small bias at low sample counts, sometimes at 10 spp. Testing single pixels is unreliable, and so is comparing two low-discrepancy renders.
- **Mitsuba 3** ([documentation](https://mitsuba.readthedocs.io/en/latest/src/developer_guide/testing.html), [source](https://github.com/mitsuba-renderer/mitsuba3/blob/master/src/render/tests/test_renders.py), **read**): chi-square for every sampler; whole pictures by z-test against 32,000 spp references with stored variance, 1 % level, Šidák correction, 0.25 % of pixels may fail.

## 3. What not to do

- **No verdict from PSNR against a renderer's own reference.** This hides bias completely. **Bench:** under the engines Retina at 64 spp denoised reaches 37.2 dB against itself, but the two references agree only to 34.8 dB.
- **No tone mapping, clamping or denoising before a correctness test.**
- **No light transport in ACES AP0**; its primaries are partly imaginary and it did worst above.
- **No neural lens now.** Zoom launch shots need changing focal length; thin lens plus measured glare is sufficient.
- **No bit-exact picture tests across cards or drivers.** Vulkan does not promise this ([invariance appendix](https://docs.vulkan.org/spec/latest/appendices/invariance.html), **read**).

## 4. Traps and details

### 4.1 How my spectral numbers were made (estimate)
2 nm steps, analytic colour matching functions, black-body lights, Johnson and Christy optical constants mixed 72 % Fe, 18 % Cr, 10 % Ni ([database](https://refractiveindex.info)), normal incidence, reflectance to the power of the bounce count, spectral result exposed to 50 % of white. "Tinted" is a synthetic steep curve and so close to a worst case. Real stainless steel has an oxide layer; mixing reflectances is only an approximation.

### 4.2 Colour
- Convert *lights and reflectances* consistently; textures are sRGB, so linearise, then matrix. Never multiply Rec.709 reflectance by Rec.2020 light.
- Fit RGB extinction coefficients to band averages, not to single wavelengths. In Rec.709 at 10 air masses this cuts the error from dE00 2.4 to 0.7 (estimate).
- Table for the view: logarithmic input, 33 to 65 points per axis, tetrahedral interpolation; test a grey ramp and flame ramp for banding; dither before 8 bits.

### 4.3 Order of the camera chain
Path tracer (time, lens position, pixel filter) → denoise → shimmer warp → glare convolution → exposure → shot and read noise → clip → view transform and response → light sharpening → chroma subsampling and compression.

- **Glare** must see unclipped values. A kernel with sum 1 moves energy; it does not add it.
- **Exposure:** a launch photographer's usual daylight setting is ISO 200, f/8, 1/2000 s (**reported** from an interview with Ben Cooper). That is EV100 = log2(f²/t × 100/ISO) ≈ 16.0, about 1.3 stops darker than the "sunny 16" rule. At 24 fps with a 180-degree shutter (1/48 s), f/8 and ISO 100, this requires about 4.4 stops of neutral filter (estimate). Real tracking cameras often use short shutters instead, so **shutter time must be free per shot**.
- I found no calibrated plume luminance. Set it by matching which parts clip in dated footage with known settings.
- **Rolling shutter:** `t = t_row + shutter × u`, with `t_row = row/height × readout`. Cycles itself calls its version not fully physical ([source](https://github.com/blender/blender/blob/main/intern/cycles/kernel/camera/camera.h), **read**). Evaluate engine flicker and vibration at that `t`; default off.
- **Motion blur and focus:** sample time, lens and pixel in *one* well-distributed sequence. Curved motion needs several transform keys. For pad shots at hundreds of metres depth of field is almost nil; pay for it only in close-ups.
- **Shimmer:** one-axis tilt variance for a point source is about `1.09 Cn² L D^(-1/3)`. For a 10 cm aperture, 500 mm lens, 5 µm pixels and 1 km path: 0.5, 1.5 or 5 pixels RMS at Cn² of 1e-14, 1e-13 or 1e-12 (estimate). Move one spatially smooth field with the wind; do not redraw it per frame. Add haze in the volume, not here.

### 4.4 Material tests
1. **White furnace:** Fresnel 1, uniform light 1, result must be 1 at every roughness and angle. Single-scatter GGX fails by design: about 60 % loss at alpha 1 ([Turquin](https://blog.selfshadow.com/publications/turquin/ms_comp_final.pdf), **read**). My simulation gives a loss of 1 to 5 % at roughness 0.3, 3 to 11 % at 0.4 and 9 to 16 % at 0.5.
2. **Weak white furnace** ([Heitz 2014](https://www.jcgt.org/published/0003/02/03/paper.pdf), **read**): tests masking alone, exact even for single scatter.
3. **Chi-square** of sampled directions against the integrated density, at grazing angles, roughness 0.001 to 1, anisotropy, float and half. Pool cells with fewer than about 5 expected hits; correct the threshold for the number of tests.
4. `sample`, `pdf` and `eval` agree; reciprocity holds. Turquin's scaling is energy-preserving but not reciprocal, which matters for bidirectional methods.

### 4.5 Whole-picture bias test
Sum one sample from each pixel of a 32x32 tile to get one value `X`; keep sums of `X` and `X²` per tile and channel.

`t = (mean1 - mean2) / sqrt(s1²/N1 + s2²/N2)`, with Welch-Satterthwaite degrees of freedom.

- Use independent random numbers in this mode, not blue noise or Sobol.
- First test the reference against itself with another seed. If p-values are not flat, tails are too heavy and the test is invalid there.
- Small p-values prove a difference; large ones prove nothing. Also report the **size** with a confidence interval, and accept only if it lies within, say, ±0.5 %. Otherwise more samples will eventually reject any two renderers.
- Which renderer is right requires analytic scenes or a third renderer (Mitsuba 3 or pbrt).

### 4.6 The 4 % gap
**Bench:** mean ratio Retina to Cycles is 0.958, 0.963, 0.967 (R, G, B) under the engines, but 0.996 in orbit and 0.998 to 0.999 on the pad. The gap appears mainly where light bounces often. This fits a small loss per bounce, for example missing multiple scattering, early path ending or a clamp. It is not proof.

Cycles' usual biases are not the cause as far as the script shows: `bench/cycles.py` already sets clamping and glossy filter to 0. (Blender's *defaults* are indirect clamp 10 and filter glossy 1, **read** in [source](https://github.com/blender/blender/blob/main/intern/cycles/blender/addon/properties.py); always override them.) Cycles' Principled material defaults to multiple-scattering GGX (**read**). **Cheapest test:** set Cycles to single-scatter GGX. If the gap closes, the cause is found.

### 4.7 Two warnings about our present bench
- **Flicker measure:** if errors in successive frames are independent, flicker should be √2 × RMS error. Retina raw matches this (0.86 to 0.99 of it). Cycles raw reaches only 0.22 to 0.74, so part of its error stands still, from fixed patterns, skewed noise after tone mapping, or reference error. "Less flicker" can therefore mean "frozen dirt". Report the static and changing part separately.
- **Speed at equal quality:** the brief's equal-sample times are not equal quality. **Bench, denoised, each against its own reference:**

  | Scene | Cycles | Retina |
  |---|---|---|
  | engines | 34.1 dB, 2326 ms (64 spp) | 35.1 dB, 251 ms (16 spp) |
  | pad | 40.6 dB, 1114 ms (64 spp) | 39.8 dB, 283 ms (64 spp) |

  The first is about 9 times faster at better noise quality; the second is 4 times faster at slightly worse quality. Always draw error against time, not a single ratio.

### 4.8 Timing and replay
- Lock core and memory clocks with `nvidia-smi`; a stable-power mode alone does not lock memory ([NVIDIA](https://developer.nvidia.com/blog/advanced-api-performance-setstablepowerstate/), **read**). Log clocks and temperature. Also report one unlocked figure for actual film time.
- GPU timestamps may be written at any *later* stage than requested ([Vulkan specification](https://docs.vulkan.org/spec/latest/chapters/queries.html), **read**). Put barriers around the measured block, multiply by `timestampPeriod`, and measure CPU wall time too.
- Report median and 95th percentile over at least 100 frames after warm-up, alternating A-B-B-A. State separately: shader compile, acceleration structure build, tracing, denoising, readback, file. The bench README asks for the fastest frame while `cycles.py` stores a median: use one rule for both.
- Random number = hash of (scene seed, frame, pixel, sample, dimension); never a shared counter or thread order. Reordered shaders then keep the same samples.
- Floating-point atomics add in varying order and change the last bits. NVIDIA Warp shows that making them deterministic can cost 10 to 24 times at low contention ([documentation](https://nvidia.github.io/warp/stable/user_guide/execution_and_performance/deterministic_execution.html), RTX 4090, **read**). Give each pixel one writer instead.
- Save with every failed test: commit, shader hash, driver, scene hash, seed, frame, pixel. A "replay pixel" command prints every bounce, on GPU and in CPU Blood code.

### 4.9 Regression ladder
Every commit, under a minute: furnace, chi-square, analytic scenes at 128x128. Nightly: Welch on crops of three scenes, relMSE at fixed time, speed. Release: ColorVideoVDP on 5-second clips and visual comparison with photographs. Keep references at least 10 times more finely sampled than the tests, as Whittle et al. 2017 recommend ([paper](https://www.cl.cam.ac.uk/~rkm38/pdfs/whittle2017mc_error.pdf), **read**).

Small scenes to add: furnace sphere set, metal box with known albedo (geometric series), sun on a plane, light through one hole, truss against the sky, homogeneous fog with known transmission, glowing volume, moving edge with known coverage. For outside comparison use [pbrt-v4 scenes](https://github.com/mmp/pbrt-v4-scenes) or Mitsuba's gallery, checking licences per scene.

## 5. Open questions and tests on our scenes

1. **Under engines:** single-scatter versus multiple-scatter in Cycles, then bounce limits 1, 2, 4, 8, 12 and 32 in both. The depth at which the ratio starts to fall shows the culprit.
2. **Under engines:** RGB versus 4-wavelength variant with measured steel and an estimated flame spectrum; time and dE00. Go spectral for this shot only if the difference is visible in a side-by-side.
3. **Orbit, sun on the horizon:** RGB sky versus spectrally precomputed sky.
4. **Pad:** one real launch clip with known lens and exposure. Match clipped area, edge spread, haze contrast with distance, noise and compression, then ask viewers to pick the real one in 2-second clips. Change one effect at a time.
5. **All scenes:** same frame, 32 seeds, to separate fixed error from noise and explain Cycles' low flicker value.
6. **AgX versus ACES 2** on flame, blue sky and steel in one frame, at five exposures.

**Biggest uncertainty:** the true spectrum and absolute brightness of the plume. Without them, spectral transport computes precisely with guessed input.

**Not found or not opened:** Raptor radiometry, a GPU cost for ACES 2, a recent RGB-primaries study, a measured glare kernel for launch lenses, the timing chapter in Ray Tracing Gems II (unavailable), and newer realism studies (search limit reached).

## 6. Sources

Links stand at each claim. Core reading: [Peters 2025](https://momentsingraphics.de/SpectralRenderingOverview.html), [Wilkie 2014](https://cgg.mff.cuni.cz/wp-content/uploads/2021/05/WNDWH14HWSS.pdf), [Jung 2020](https://cg.ivd.kit.edu/publications/2020/welch/Jung2020Bias-lowres.pdf), [Heitz 2014](https://www.jcgt.org/published/0003/02/03/paper.pdf), [Turquin](https://blog.selfshadow.com/publications/turquin/ms_comp_final.pdf), [OpenPBR implementation 2025](https://arxiv.org/html/2512.23696), [ColorVideoVDP 2024](https://arxiv.org/html/2401.11485v2), [CGVQM 2025](https://arxiv.org/html/2506.11546v1), [Chimitt 2022](https://arxiv.org/abs/2210.06713), [Chen 2026](https://arxiv.org/abs/2605.04017). The exposure figure comes from a search excerpt of [Shutterbug's interview](https://cdn.shutterbug.com/content/real-rocket-man-how-ben-cooper-captures-his-spectacular-space-launch-photos); the page itself refused access.
