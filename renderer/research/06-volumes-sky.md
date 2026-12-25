# 06 Volumes, fire, plasma and sky

Marks: **read** = I opened the source or our own code; **reported** = second hand; **estimate** = my reasoning. Timings from other cards and scenes do not transfer directly. The search quota ran out near the end; gaps are listed in section 5.

## 1. Recommendation

We do not start from zero. The film already has a compressible gas solver for the exhaust (WebGPU), a gas solver for the pad clouds, Hillaire-style sky tables and a hand-tuned plasma shell (`flight/src/cfd.js`, `sim/smoke.c`, `atmos.js`, `fx.js`; **read**). Today Cycles draws the solids and a second program adds the volumes; both must share one light transport. Build in this order:

| # | Build | Serves | Expected gain (estimate) |
|---|---|---|---|
| 1 | **Split media into three classes.** (a) Emission-only: exhaust, plasma. (b) Dense scattering: steam. (c) Smooth and analytic: atmosphere. Never run one general tracker over all three. | both | Largest saving: (a) needs no scattering, (c) no tracking |
| 2 | **Exhaust as a precomputed emission grid**, averaged over the shutter, integrated along every camera and bounce ray, plus light sampling from bright bricks | film; reduced form in browser | Correct violet light and reflections on 33 bells, deck and tower; almost noise-free in direct view |
| 3 | **Sky from the existing tables, queried by the path tracer** (single scattering plus multiple-scattering table) | both | Sky, haze and orbit limb without random walks |
| 4 | **Brick volume + coarse majorant grid + jackknife shadow transmittance** | film | Fixed, predictable shadow-ray cost |
| 5 | **Steam: 1 to 3 real scattering events, then a lookup in a solved light grid** | film; same grid baked for browser | Avoids tens to hundreds of bounces; small, measurable bias |
| 6 | **Separate volume layer for noise removal** | film | Keeps cloud detail that a surface denoiser smears |
| 7 | **Finer steam simulation** (sparse, GPU) and spectral emission basis | film | Realism rather than speed |

Budget target at 1080p, 64 spp, 4070 Ti (**estimate**, to be tested): exhaust shots +20 to 60 ms, steam-filled frames +100 to 300 ms, sky under 5 ms. Steam is the only item that threatens "close to real time".

**Browser:** no path-traced volumes. Use the same exhaust grids cut down to a few looped, axis-aligned 3D textures, baked steam lighting, the sky tables and temporal upscaling.

## 2. State of the art

### Transmittance and free flight

| Method | Result | Limits |
|---|---|---|
| Delta/ratio tracking with rescaled path weights, [PBRT-v4](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/Volume_Scattering_Integrators) | Unbiased; combines wavelengths and light sampling by MIS; adds emission at every tentative collision (**read**) | Cost depends on majorant tightness and is random |
| [Unbiased ray marching](https://arxiv.org/pdf/2102.10294), Kettunen et al. 2021 | Paper states 1.5 to 13 times lower error than earlier methods (**read**) | In Peters' tests, extreme outliers on sparse media |
| [Jackknife transmittance](https://repository.tudelft.nl/record/uuid:00213b16-cadf-4a24-9449-994a0f66952e), Peters, TOG Dec 2025 | Two optical depth estimates of 10 samples each. One transmittance ray per pixel took 0.26 to 0.79 ms at 1080p on an RTX 5070 Ti, against 0.65 to 2.26 ms for ratio tracking and unbiased ray marching (**read**) | Slightly biased; fails when a ray crosses many non-empty blocks without touching gas |
| [Progressive null tracking](https://cs.dartmouth.edu/~wjarosz/publications/misso23progressive.pdf), Misso et al. 2023 | Consistent when the true maximum is unknown, e.g. procedural detail (**read**) | Majorants must be updated between passes |

I recommend delta tracking for camera free flight and jackknife for shadow rays: we render few samples and denoise, so tiny bias is better than outliers. Keep ratio tracking as the reference mode. [Scattering probability guiding](https://studios.disneyresearch.com/app/uploads/2025/04/Volume-Scattering-Probability-Guiding-Paper.pdf) (Xu et al. 2024) is a later option; it was tested on CPUs only (**read**).

### Reuse (ReSTIR)

[Volumetric ReSTIR](https://graphics.cs.utah.edu/research/projects/volumetric-restir/volumetric_restir.pdf) (Lin, Wyman, Yuksel 2021) costs 13 to over 100 ms per 1080p frame **for one shaded path** on an RTX 3090. It is unbiased only for a static camera and volume; motion adds slight bias (**read**). I found no unified surface-and-volume successor from 2024 to 2026. At 64 spp it does not fit us. Simpler: insert points of the bright exhaust as extra light candidates into the *surface* ReSTIR.

### Thick white clouds

- **Exact path tracing** is the reference, not the product. [Path graphs](https://arxiv.org/pdf/2404.11894) (Hu et al. 2023) reuse paths well, but are compared at 300 s per image on an RTX 3090 (**read**).
- **Neural:** [MRPNN](https://sites.cs.ucsb.edu/~lingqi/publications/paper_mrpnn.pdf) (Hu et al. 2023) needs about 5 ms at 1024² on an RTX 2080 with 50,000 parameters. It assumes one albedo and phase function for the whole volume and needs about 4 days of training (**read**). [Neural six-way lightmaps](https://arxiv.org/html/2604.03748v1) (Li et al. 2026) render smoke in under 4 ms on a 24 GB card, but train on single scattering and lose fidelity outside the training set (**read**). Both are weak fits for sun, sky and violet fire lighting the same steam.
- **Game approximations:** scattering octaves and a precomputed light grid. [Nubis Cubed](https://advances.realtimerendering.com/s2023/Nubis%20Cubed%20(Advances%202023).pdf) (Schneider 2023) stores 512x512x64 voxels, refines them with detail noise, and updates summed sun density for 0.1 to 0.2 ms every 8 frames, cutting render time by 40 %. Its density sampling costs 10 ms at 960x540 (**read**; hardware not confirmed).
- **Phase function:** use the [HG + Draine fit](https://research.nvidia.com/labs/rtr/approximate-mie/publications/approximate-mie.pdf) (Jendersie, d'Eon 2023): analytic, matches the forward 95 % of water droplet scattering (**read**).

### Storage

- [VDB compression study](https://arxiv.org/html/2504.04564v2) (Zellmann et al. 2025, NVIDIA A100): dense textures were mostly 5 to 36 % faster than NanoVDB while everything fitted in memory; hierarchical skipping brought little over a uniform majorant grid (**read**).
- [Dynamic NanoVDB](https://research.nvidia.com/labs/prl/sifakis2026dynamic/dynamic_grids.pdf) (Sifakis et al., TOG Dec 2026): topology is now editable on the GPU; growing a 567-million-voxel grid took 2.0 ms on a 96 GB workstation card (**read**). Useful for *simulation*.
- [Gaussian volume primitives](https://arxiv.org/pdf/2405.15425) (Condor et al. 2025): a 480 MB cloud in 224 KB, but 19 minutes at 1024 spp on an RTX 3080 (**read**). Interesting for browser size, not for speed.

Therefore: hardware-filtered 3D brick atlas plus an indirection grid, not NanoVDB traversal.

### Exhaust: what glows

- NASA's model of hydrocarbon plumes covers OH, two CH systems, C2 Swan, CO, CN and NO between 300 and 850 nm ([Tejwani et al.](https://ntrs.nasa.gov/api/citations/20060053334/downloads/20060053334.pdf), **read**). CH near 431 nm and C2 near 516 nm are the textbook blue and green flame bands.
- **But a Raptor is not a simple methane flame.** A [2019 plume report](https://www.faa.gov/sites/faa.gov/files/space/stakeholder_engagement/spacex_starship/Appendix_G_Exhaust_Plume_Calculations.pdf) for an early Raptor gives exit mass fractions: H2O 0.413, CO2 0.400, CO 0.121, O2 0.055, H2 0.0075, CH4 only 0.00007. It predicts no soot, methane gone within 1 ms, a strong barrel shock, and air mixing over about 65 m for one engine and 3 to 4 times that for the full cluster (**read**).
- So most afterburning is CO and H2. The reaction CO + O emits a quasi-continuum across the visible with maxima in green and violet ([Raposo et al. 2021](https://www.differ.nl/sites/default/files/attachments/biblio/2021_4843.pdf), **read**). My hypothesis (**estimate**): the clear violet flame is mainly this continuum plus shock-heated gas, with CH and C2 mostly from the fuel film and from start-up and shutdown; orange is soot or slow afterburning; pink is a mix, probably with sodium and water bands.
- **I found no published calibrated visible spectrum of a full-size methane engine.** DLR measured OH*, CH* and C2* in LOX/methane plumes and related them to the Mach disk ([EGU 2026](https://meetingorganizer.copernicus.org/EGU26/EGU26-11387.html)); the abstract has no results (**read**).
- Shock cells: first cell length about 1.2 D √(Mj² − 1), with Mj the fully expanded jet Mach number; surrounding flow lengthens it ([Dhungana et al. 2026](https://arxiv.org/pdf/2608.18923), air jets, **read**). At altitude the plume widens and dims because emission by two-body reactions falls with density squared (**estimate**).

### Re-entry plasma

The best spectra are of faster, ablating capsules. Hayabusa2 at 12 km/s showed CN, CH and C2 from its carbon shield, plus a heat shield continuum of 2720 to 3080 K ([Abe et al. 2026](https://arxiv.org/pdf/2611.16291)). [Hayabusa](https://ntrs.nasa.gov/api/citations/20190002714/downloads/20190002714.pdf) showed strong O lines at 777 and 845 nm and N lines near 745 nm (**read**). Silica tiles at roughly 7.5 km/s do not produce carbon bands in that way (**estimate**), so keep the broadcast-matched colours, and treat tile glow (Planck) and gas glow as separate terms.

### Sky

- [Hillaire 2020](https://diglib.eg.org/items/8a3e5350-18b3-46bd-9274-3add5af88c75/full): 0.31 ms at 720p on a GTX 1080, about 1 ms in a shipped game on an iPhone 6s. Its multiple-scattering table also speeds up a path tracer: 0.74 to 0.29 ms at 720p for five orders. From space the sky-view table wastes resolution, so march directly (**read**).
- [Bruneton 2017](https://ebruneton.github.io/precomputed_atmospheric_scattering/): ozone, and precomputed luminance close to a full spectral result (**read**). Use as cross-check.
- [Prague model](https://cgg.mff.cuni.cz/wp-content/uploads/2021/05/atmo_model.pdf) (Wilkie et al. 2021): fitted to spectral path tracing with 11 bands (fewer gave visible colour shifts), observers up to 15 km (**read**). It is our ground truth for low altitude, not for orbit.
- Neural skies such as [AllSky](https://arxiv.org/abs/2512.15632v1) (Maquignaz 2025, abstract **read**) learn sky images, not haze between camera and rocket. Not suitable.

Clouds from orbit: a lit, displaced shell from satellite maps with cast shadows and aerial perspective; volumetric clouds only below roughly 20 km camera altitude (**estimate**).

### Browser evidence

- [three-clouds](https://cdn.jsdelivr.net/npm/@takram/three-clouds@0.7.4/README.md) reports 36 to 53 fps on an iPhone 13 at the low preset, by marching 1/16 of the pixels per frame; ghosting is a listed problem (**read**).
- A [TU Wien thesis](https://www.cg.tuwien.ac.at/research/publications/2026/muth-2026-clouds/muth-2026-clouds-thesis.pdf) (Muth 2026) measured at most 2.25 ms mean GPU time for WebGPU clouds marched at 1280x720 with BC4 tiles, but natively on an RTX 5070 Ti (**read**).

## 3. What not to do

- **One unified delta tracker** for flame, steam and air. Air alone would add collisions over kilometres to every ray.
- **ReSTIR for volumes, path graphs or photon methods** in version one: cost, or bias in motion.
- **Neural cloud lighting now.** The solved light grid needs no training and can be checked.
- **Emission from temperature with a blackbody curve** for the clear flame. Thin hot gas is not a blackbody; it would turn orange-white. Use Planck only for soot, tiles and metal.
- **Sharp instantaneous turbulence in the exhaust.** Our solver uses 3350 m/s; in 1/48 s the gas moves 70 m. Shock diamonds stay, eddies blur away.
- **NanoVDB or live exhaust simulation in the browser.**

## 4. Traps and details

**Bricks (film).** 8³ voxels plus one border voxel per side (10³ stored). R8 with per-brick minimum and range, or BC4 at 0.5 byte per voxel. Indirection at brick resolution; a separate 16³ super-voxel grid with *minimum, mean and maximum*. Round maxima up and minima down (Peters uses 16³ and recommends finer blocks for sparse media). The border costs 1.95 times the memory, so 200 million active voxels need about 200 MB in BC4 (**estimate**). Stochastic filtering, one jittered nearest read instead of eight, needs majorants from overlapping blocks. Detail noise added at render time must be included in the majorant.

**Jackknife.** From independent estimates X0 and X1: `T = cos(|X0 - X1| / 2) * exp(-(X0 + X1) / 2)`. Do not clamp negative values; that adds bias. Traverse the coarse grid twice: integral first, then sample placement.

**Exhaust integration.** Store emission per metre and very small absorption. For camera and bounce rays, step the brick grid and sum; no random free flight. To light surfaces: choose a brick by power, then a point inside it. Contribution is `ε T f cosθ / r²` divided by the volume density `p_V`. It explodes near the flame, so combine with the ray hit using the matching solid-angle density `p_ω = ∫ p_V(r) r² dr` along the ray. Mirror-like steel depends on it. Flame also lights steam: add it as a source to the light grid.

**Shutter average.** Average the *emitted light* of the solver frames (4.5 ms apart, about 5 per 1/48 s), not density or temperature; the emission law is strongly nonlinear. Rotate with gimbal at shading time.

**Emission basis.** Four fixed spectra with scalar weights per voxel: CO continuum, CH + C2, sodium/water red, soot at a temperature. Convert through a camera curve in a wide working space. Pure 431 nm light lies outside sRGB: gamut-map the *final* image, never clip negative channels per voxel. Fit weights to several exposures; camera clipping may be what makes diamonds white (**estimate**).

**Better simulation input.** `cfd.js` uses one ratio of specific heats and carries the exhaust and cooling film shares, so afterburning is a shader formula. Add one reaction-progress value for CO/H2 burning with released heat.

**Steam.** Extinction is `3 LWC / (2 ρ_water r_eff)`: 1 g/m³ at 10 µm gives 0.15 per metre, a mean free path of 6.7 m (**estimate**). At 200 m that is optical depth 30. Our current look uses 0.55 per metre. Water absorbs almost nothing in visible light, so albedo is effectively 1 and Russian roulette by albedo never ends a path. Keep brown dust a separate absorbing species.

**Light grid.** Solve diffusion on the coarse grid: `∇·(D∇φ) = σa φ − Q`, `D = 1/(3σt')`, `σt' = σa + (1 − g)σs`, with g about 0.86 for 10 µm drops (my numerical check of the fit). Q is the attenuated sun, sky, flame and ground light. The multigrid solver in `smoke.c` can be reused. Diffusion is wrong at thin edges and blows up in empty cells: limit the flux, and take the lookup only after 1 to 3 real events *and* at least one transport length from the edge. When replacing g by g' use `σs' = σs (1 − g)/(1 − g')`. The lookup must exclude energy already sampled explicitly, or edges glow twice. One grid per source (sun, sky, engine group) lets light change without a new solve.

**Volume motion blur.** For steam, look up `density(x − v(x) (t − t0))` per ray time. Majorants must cover the whole swept region: dilate by maximum speed times half the shutter. [Temporal volumes](https://jcgt.org/published/0005/01/01/paper.pdf) (2016) handle curved motion better, at higher build cost (**read**).

**Atmosphere.** Scale heights are 8 km (Rayleigh) and 1.2 km (Mie); ozone is a tent at 25 km. Evaluate `r − R` as `h(2R + h)` forms, as `atmos.js` already does; 32-bit floats break otherwise in orbit. Three RGB coefficients are weakest at twilight: compute tables in 8 to 11 bands offline and store RGB results. At dusk the Earth's shadow must cross the air itself. Apply atmosphere *between* camera and volume samples.

**Noise removal.** [OIDN](https://www.openimagedenoise.org/documentation.html) documents no volume features and says its filter is not temporally stable (**read**). [Hofmann et al. 2021/23](https://research.nvidia.com/labs/rtr/publication/hofmann2021volumerecon) split surface and volume, filter each and combine using denoised transmittance, from 4 spp (**read**, abstract page). Output: volume radiance, transmittance, transmittance-weighted depth and velocity. Keep the noise-free exhaust out of the filter altogether.

**Browser limits.** [WebGPU](https://www.w3.org/TR/webgpu/) guarantees 2048 per 3D texture side, 256 MiB buffers and 128 MiB storage bindings by default; compressed 3D textures are optional (**read**). Plan an R8 path. Suggested packs: exhaust 64x64x256 for each engine set, 8 looped frames; steam density and light 128³, 16 key frames with flow-warped blending; load on demand. March a quarter of the pixels with depth-aware upsampling, 24 to 48 steps, and refine at rest, as the page already does for antialiasing. All sizes are **estimates**.

**Simulation resolution.** Our launch cloud has 1.6 m cells (**read**), hence the heavy procedural detail. EmberGen 2 alpha shows the present GPU ceiling: about 300 million active voxels on 8 GB, and a 364-million-voxel fire at 3 to 5 fps on an RTX 6000 ([report](https://digitalproduction.com/2026/12/01/embergen-2-alpha-sparse-smoke-simulation/), **reported**). A 0.4 m launch cloud is therefore plausible on 12 GB if sparse.

**Patent.** The surface/volume denoiser has a related [US patent](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12347076) (seen in search results only); check it before copying that exact design.

## 5. Open questions and tests

1. **Under engines:** compare the light received by a white sphere and a brushed bell with camera-ray-only, light-sampling-only and combined estimators. All must converge to the same value.
2. **Pad:** a 30-, 60- and 100-depth steam cloud, long unbiased reference with at least 1,000 bounces. Accept the light grid if mean error is below 2 % and edges below 5 %; test 1, 2 and 3 real events.
3. **Pad:** jackknife with 2x10 samples against ratio tracking at equal time, measured *after* denoising.
4. **Orbit:** RGB tables against 11-band tables and against the Prague model at 0, 5 and 15 km.
5. **Colour of the flame:** fit the four-spectrum basis to footage with known exposure. If CO continuum alone reproduces clear violet, the hypothesis stands. This is the largest physical uncertainty.
6. **Browser:** quarter-resolution march of one exhaust and one steam pack on a mid-range phone; limit 5 ms.

Not found or not verified: a 2024 to 2026 ReSTIR paper unifying surfaces and volumes; LEO-speed visible spectra for a silica-tiled vehicle; droplet sizes in launch steam clouds; 2025/26 spectral real-time sky work; the original papers on flux-limited diffusion and similarity theory (those formulas are from general knowledge).

## 6. Sources

Every source is linked at the place where it is used. Own code read: `starship/flight/src/{cfd,flow,atmos,smoke}.js`, `starship/flight/sim/smoke.c`, `starship/docs/flight.md`.
