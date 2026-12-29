# Starship V3 at Pad 2

A Starship V3 ship and Super Heavy V3 booster on their launch pad, modelled in code: as an interactive page, and as a film of a whole flight from the countdown to both catches. The page and the renderer of the film are written in [Blood](https://github.com/anomalyco/blood), from the shaders to the camera.

**See it:** [janbures.dev/starship](https://janbures.dev/starship)

![The page](web/assets/preview.jpg)

Unofficial model built from public photographs. Some hidden parts are estimated. Not affiliated with SpaceX.

## Folders

| Folder | Content |
| --- | --- |
| [`web/`](web/README.md) | The model itself (`web/geo/`, used by the page and the film), and the interactive page: light bake, mesh format, renderer and controls. All in Blood, compiled to WebAssembly. One HTML file that also runs on a phone. |
| [`renderer/`](renderer/README.md) | The path tracer that draws the film: Vulkan ray tracing, sky, smoke, exhaust, plasma, lens and noise removal, all in Blood. Includes its own translator from Blood to GLSL. |
| [`flight/`](docs/flight.md) | The film: flight path, engines, 45 shots, gas simulations, overlay, sound and the final cut. JavaScript, C and Python. |
| [`src/`](docs/spec.md) | Materials of the film, hull painting, and the script that puts the model into a Blender scene |
| [`bench/`](bench/README.md) | Speed and quality of the renderer compared with Blender Cycles and Retina |
| `docs/` | Dimensions and sources of the model, notes on the film, publishing the page |

## From the model to the film

1. `web/build/tools model` writes the model, and `src/bl_film.js` puts it into a Blender scene, from which the renderer takes meshes and materials.
2. `flight/src/` says for every moment where the vehicles are, which engines burn and where the camera looks. `flight/sim/smoke.c` and `flight/cfd.mjs` compute smoke and exhaust.
3. `renderer/tools/` writes both into scene files, and `renderer/film/` draws the frames: about 1.3 s each in 1920 x 1080 on an RTX 4070 Ti.
4. `flight/assemble.mjs` joins the shots with the overlay and the sound.

The commands are in the README files and notes linked above.

## Building

The page needs only this repository, Blood 0.0.20 and LLVM:

```
cd web && ./ref/build.sh
```

The film needs large files that are not here. They can be downloaded again or computed:

| Missing | Where it comes from |
| --- | --- |
| `textures/hdri/`, `textures/pbr/` | `python src/fetch_polyhaven.py` (Poly Haven, CC0); the names are in `docs/spec.md` |
| `textures/grunge/` | Smears, dust and scratches from ambientCG, CC0; the names are in `docs/spec.md` |
| `textures/hull/` | Painted by `python src/paint_hull.py` |
| `flight/data/` | `python flight/fetch_earth.py`, `python flight/fetch_hls.py` (USGS and NASA) |
| Blender scenes | `bl_film.sh`, with Blender and a Baku session named `starship` |
| Simulations, frames, films | See `docs/flight.md` |

## Credits

- Clouds and ground materials: [Poly Haven](https://polyhaven.com), CC0
- Smears, dust, scratches and stains: [ambientCG](https://ambientcg.com), CC0
- Ground around the pad: aerial photographs of the USGS National Agriculture Imagery Program, public domain
- Earth: we acknowledge the use of imagery provided by services from NASA's Global Imagery Browse Services (GIBS), part of NASA's Earth Science Data and Information System (ESDIS)
- Typeface of the page: [B612](https://github.com/polarsys/b612), SIL Open Font License 1.1 (`web/assets/font/OFL.txt`)
- Typeface of the film overlay: D-DIN PRO by Datto, SIL Open Font License 1.1 (`flight/assets/font/OFL.txt`)
- Effects of the film: [three.js](https://threejs.org), MIT License

Photographs and recordings of the real vehicles were used for measuring and comparison only and are not included.

© 2026 Jan Bureš · [janbures.dev](https://janbures.dev)
