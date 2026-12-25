# Synthesis: what the research means for our renderer

24 December 2026. Combines reports 01 to 10 with two tests of our own. Gains marked *estimate* are nobody's measurement. The reports were written by separate researchers; their web search allowance ran out part way, so late 2026 work on spectral skies, plasma spectra, soot, snow and commercial renderers is covered thinly.

## Tested ourselves today (RTX 4070 Ti, 1080p, 16 samples, tracing only)

**1. Shader reordering (SER) slows down our simplified scenes.** Reports 02 and 10 recommend it. Retina's three variants, identical pictures:

| | pad | engines | orbit |
|---|---|---|---|
| compute | 69.6 ms | 280 ms | 24.3 ms |
| ray tracing pipeline | **42.2 ms** | **170 ms** | **17.3 ms** |
| the same with reordering (Retina's default) | 58.3 ms | 204 ms | 20.4 to 23.5 ms |

Reordering pays when materials are expensive and different, and these are cheap and alike. This tests Retina's sorting key only. So: build the ray tracing pipeline first, make reordering a switch, and decide again with the full materials and volumes. It also means Retina's best is 15 to 28 % faster than our benchmark table says; that is the mark to beat.

**2. The 4 % darkness under the engines comes from partly metallic materials.** Reports 05 and 09 disagreed (material mixing against missing energy compensation). With every metal value rounded to 0 or 1, Retina reaches 99.8 % of Cycles' brightness instead of 96 to 97 %. Report 05 was right. Our rule: blend two complete materials, metal and non-metal.

## Where the time can come from

The card's ray speed is nearly used up already (report 10, estimate). What is left, largest first:

1. **Bake the film materials.** Each steel hit in the film can start extra rays for occlusion and rounded edges. Likely most of the film's factor 3 to 6 (estimate; motion blur is in it too).
2. **Own noise removal:** 45 ms down to 2 to 3 ms (hand-written, preview) or 4 to 7 ms (small network), estimates. Film: a network that looks at 5 to 7 neighbouring frames.
3. **Better paths:** learn where light comes from and send rays there (path guiding), carried over from frame to frame. 1.5 to 3x under the engines, nothing in orbit (estimate).
4. **Merge overlapping parts** into few ray structures. 10 to 40 % at tower and engines (estimate). The bench has 6,000 to 9,800 separate objects.
5. **Keep the shader small:** opaque geometry, compiled for our materials, at most 64 to 80 bytes carried along a path.

## Decisions

| Topic | Decision | Left out |
|---|---|---|
| Language | Own translator in Blood: compiler's parser, small typed intermediate form, GLSL for Vulkan and WebGL 2 from one writer; WGSL later | Direct SPIR-V, compiler changes |
| Kernel | One ray generation program with a loop, ray queries inside, reordering as a switch | Wavefront, manual sorting |
| Geometry | Merged static BLASes, camera-relative coordinates, 8 to 32 TLASes over the shutter for motion blur | Nanite clone, displaced micromesh |
| Light, film | Sun as a cone, sky with MIS compensation, Owen-scrambled Sobol, guiding, adaptive sampling | Temporal ReSTIR, photon maps, neural guiding |
| Light, live on RTX | ReSTIR PT Enhanced plus radiance cache, as a later stage | |
| Materials | One closed model with OpenPBR names: GGX, F82 metal, anisotropy, coat, bounded VNDF, Turquin compensation | Neural materials |
| Volumes | Three classes: glowing gas as grids, steam with tracking, sky as tables | ReSTIR volumes, NanoVDB traversal |
| Colour | Linear Rec.2020, `Spectrum` type so that a 4-wavelength build stays possible | Spectral by default |
| Browser | Baked light plus **baked local reflections** from our film renderer; WebGPU beside WebGL 2; a few traced rays when the picture stands still | Waiting for ray tracing hardware in browsers |
| Proof | Furnace, chi-square and per-tile tests before features | |

## Targets

Same error as Cycles at 64 samples after noise removal, simplified scenes, same card. Calculated from measured Retina times; not a promise:

| | pad | engines | orbit |
|---|---|---|---|
| Cycles today | 1,110 ms | 2,330 ms | 490 ms |
| Retina today | over 280 ms (64 samples fall just short) | about 165 ms (about 10 samples) | about 90 ms |
| Commit | 130 ms | 120 ms | 75 ms |
| Aim | 75 ms | 85 ms | 45 ms |

**Correction to report 10:** its engine targets (400 and 210 ms) are slower than Retina already is at that error, so they are replaced here. Commit: 10 samples through the plain pipeline (106 ms) plus 15 ms for the rest. Aim: 1.5x fewer samples through guiding. Pad and orbit are report 10's figures (32 and 16 samples plus 15 ms) and assume that our sampling and noise removal beat Retina's.

Full film frames: plan 0.2 to 0.7 s plus 0.1 to 0.3 s for steam (estimates), against 1.9 to 6.7 s plus 1 to 5 s now. At 24 frames per second only preview quality is defensible on this card.

"The most optimised renderer ever written" cannot be proven; there is no neutral ranking. The claim we can prove: *lowest time to the same error on these three scenes and this card, against tuned Cycles and Retina.*

## Largest risks, in the order to test them

1. Does guiding work for light bouncing between narrow brushed-metal reflections? No published test found.
2. Can 16 to 32 samples plus our noise removal match 64 on moving brushed steel?
3. Can a package outside the Blood compiler use its parser? Otherwise copy it (MIT).
4. The true colour of the flame: no calibrated spectrum of a full-size methane engine found; fit it to footage.
5. Ray speed and heat on real phones: no reliable figures found.

## Source check

Six key pages were read a second time by another agent:

- **Confirmed:** WebGPU ray query is an open proposal from 13 October 2026. NVIDIA's NRD filter takes 2.55 ms at 1440p on an RTX 4080, so 1.5 to 3 ms at 1080p is plausible. ReSTIR PT Enhanced claims 2 to 3x faster with less error.
- **Against our test, with other content:** in Indiana Jones on an RTX 5080, reordering saved 11 % alone and 24 % in the final version with less data carried along. Reordering may therefore pay once our materials are complete and the carried data is small.
- **Not confirmed:** ReSTIR's 15.5 ms (the page has only the abstract; report 01 cites the paper) and the 2 to 36 % cost of spectral rendering (the page checked has no times; they should be in the part before it). Check both before relying on them.
