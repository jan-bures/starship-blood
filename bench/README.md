# Test bench for renderers

Three shots of the Starship film as neutral scenes, so that any renderer can be measured against Blender Cycles and Retina on the same picture.

| Scene | Film shot | What it tests |
| --- | --- | --- |
| `day` | a3 | Tower, ship and pad in the sun, 9.8 million triangles, long thin parts |
| `engines` | a2 | Under the 33 engines, light almost only from other surfaces, 13.5 million triangles |
| `orbit` | g2 | Ship in orbit in hard sun, black space, reflections of the earth |

## Files of a scene

`export.py` writes them from `film.blend`; axes as in glTF (Y up), metres, linear light.

- `scene.glb` geometry, colour, roughness and metal of every material, tint per vertex, painted maps of the hulls and the ground, lamps as glowing balls
- `sky.hdr` sky and earth, `sky.pan` the same in RGB9E5 with a quarter turn for Retina
- `shot.json` and `shot.txt` sun and the camera of eight frames

Left out on purpose: frost, soot, noise textures, bump maps, smoke, exhaust, motion blur.

## Adding a renderer

1. Read `scene.glb`, `shot.txt` and the sky, render 1920 x 1080, 12 bounces, no light limit, Blackman-Harris pixel filter 1.5 pixels wide.
2. Write linear pictures `out/SCENE/NAME/RUN_0049.exr` (or `.pfm`), frames 49 to 51, and one very finely sampled run called `ref4096`.
3. `score.py -- series OUT.json out day engines orbit` compares every run with the renderer's own reference and the references with each other. The first is the noise, the second shows whether the light is right.
4. Measure time without writing files, 24 frames in a row, and take the fastest; the graphics card lowers its clock between files, and other programs disturb single frames.

`results/` holds the measurement of 24 December 2026 on an RTX 4070 Ti: pictures, times in milliseconds, quality in dB and the chart.

## Result of 25 December 2026

Whole frames of 1920 x 1080 on an RTX 4070 Ti, noise removal included, fastest of a series, until frame 49 has the same error as Cycles with 64 samples (relMSE 0.00054, 0.00087, 0.00075). Each renderer is compared with its own reference of 4096 samples or more; ours and that of Cycles differ by 0.5 % in brightness at most, that of Retina is 4 % darker under the engines.

| Scene | Cycles, 64 samples | Retina, tuned | This renderer |
| --- | --- | --- | --- |
| `day` | 1114 ms | 172 ms (48 samples) | 99 ms (72 samples, `split=1`) |
| `engines` | 2326 ms | 133 ms (8) | 64 ms (10, `split=2`) |
| `orbit` | 492 ms | 61 ms (14) | 26 ms (34, `split=2`) |

The renderer in `../renderer` used a network that never saw these scenes. Retina ran with `clean exact ... 12 rays`; the older, slower times in `results/` used its defaults (`fast`, reordering).

## Programs

| File | Runs in | Task |
| --- | --- | --- |
| `export.py` | Blender | writes a scene |
| `cycles.py` | Blender | renders with Cycles |
| `nave.blood` | Retina, as `src/cortos/nave.blood` | renders with Retina |
| `score.py` | Blender | compares pictures |
| `film_time.py` | Blender | times the original film scene with all its materials |

## Two findings about Retina (24 December 2026)

- Its default (ray tracing pipeline with reordering) is slower here than the plain pipeline: use `... 12 rays` as the last arguments of `nave.exe`. The times in `results/` were taken with the default.
- It darkens partly metallic materials. With metal values rounded to 0 or 1 it matches Cycles within 0.2 % under the engines, otherwise it is 3 to 4 % darker.
