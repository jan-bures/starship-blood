# A renderer in Blood

Draws the Starship film and the interactive viewer. Everything that runs, on the processor and on the graphics card, is written in [Blood](https://github.com/anomalyco/blood): the shaders are Blood too, and `shade/` translates them.

| Folder | What is in it |
| --- | --- |
| `shade/` | Translator from Blood to GLSL (ray tracing, compute and WebGL programs) |
| `core/` | The light itself: materials, path tracing, sky, sea, clouds, smoke, exhaust, plasma, lens, noise removal, and the rays that light the viewer (`rays.blood`). The viewer uses parts of the same files |
| `vk/` | Thin layer over Vulkan: memory, programs, ray tracing trees |
| `film/` | Program that reads a scene and writes frames |
| `tools/` | Python and JavaScript helpers: the whole way from shots to videos (`film.mjs`), export from Blender, export of the film's effects, training of the noise removal |
| `tests/` | Tests of the materials |
| `research/` | What the design is based on; `11-synthesis.md` sums it up |

## One frame

1. **Set.** Moving bodies get their places for several moments of the exposure, painted surfaces that change (frost, soot, heat) are baked per vertex, the trees for the rays are refitted.
2. **Trace.** Paths start at the camera with a moment and a place in the lens. The first hit is shared by `split` paths. Every material is a callable program translated from the nodes in Blender. At every hit the sun, the lamps and a direction of the material are sampled and combined.
3. **Clean** (`net=`). A small network looks at light, colour, normals and distance and says which neighbours belong together; five rounds of averages follow, from far to near, the last one with 25 own shares per pixel. It can't invent anything, because the light is always an average of traced light. It runs on the matrix units of the card (`VK_KHR_cooperative_matrix`).
4. **More where it is needed** (`more=`). The network cleans the picture twice, once after half of the ways and once after all. Where the two differ by more than a few percent, thin bright lines for example, a pixel takes up to 1024 ways (`most=`). The pixels that need more go into a list, so that no lane of the card waits for a finished neighbour. They take at least 32 ways in one go (`grain=`): starting a go, with its patterns, costs as much as 20 ways.
5. **Calm** (`calm=`). Every picture is averaged with the four before and the four after it (`core/calm.blood`). The places of the surfaces tell where a point was. Reflections wander, so pictures count in pairs, one before and one after, and a pair that differs from the middle by more than its noise does not count. `calm=1.2` follows moving light closely. The orbital shots take `calm=15`: on polished steel and fine grids, small differences are accepted too, which takes away far more flicker than four times as many ways and costs nothing. A picture is finished four pictures after it was traced.
6. **Air** (`air=`). Sky, clouds, sea haze, smoke, exhaust, vapour cones and plasma are marched and laid over the picture with the depth and motion of the traced surfaces. More than 4 km up, sky and Earth are drawn on their own with few rounds (`far=`) and averaged over time as well, along the turning ground.
7. **Lens.** Glare, exposure and film curve, the same as in the viewer.

## Build and run

`./build.sh all gen/mat/NAME.blood` translates the shaders with the materials of a scene and builds `film.exe` on the machine with the graphics card (Windows, Vulkan 1.3 with ray tracing pipelines). `./build.sh local` stops after the translation.

```
film SCENE.star gen/NAME OUTDIR NAME 1920 1080 160 0 split=1 step=32 hold=8 depth=12 limit=3 blur=0.5 rounds=32 net=data/net.bin air=SCENE.air data=FOLDER
```

The head of `film/main.blood` lists all options. Tests: `blood test core`.

**The whole film**: `node tools/film.mjs a1,b2,... --scene FOLDER`, in the folder of `film.exe`. It describes the shots, exports them from Blender, builds the programs of the materials and draws, all at the same time, and continues where it stopped, down to the single picture. `--pick 10,50,90` draws only a few pictures of every shot. All shots share one program with the materials of the whole film, because the driver needs up to two minutes for every new program; after changes to the model, `--pick 0,50,100 --only learn` collects the materials of all shots first (about two minutes). A file `SHOT.away` in the folder of the videos leaves a shot to another machine.

One shot needs 4 to 6 GB on the card. When other programs take that memory, everything on the card gets many times slower, so a second shot (`--card 2`) only starts while there is room for it.

`tools/shot.ps1 SHOT -video` does the same for one shot in the older, simpler way. With 160 paths per pixel two shots at once on an RTX 4070 Ti gave a finished film frame every 1.3 s on average, reading, effects and writing included (4737 frames). `./build.sh linux FILE` builds the program for rented cards.

- `split`: paths per visible point. Fine detail in the sun wants 1, light from many sides 2.
- `hold` and `step`: the patterns of the film's materials (noise, cracks, bumps) cost four times as much as all rays together. With `hold=8 step=32` the program looks what 32 samples of a pixel meet, works out four patterns in all pixels at the same time and lets the samples share them. Bumps come from two points, a fine one and the average slope over the pixel; every second sample takes the fine one mirrored about the average, so that its scatter cancels and its shade stays. Noise finer than a pixel is left out. Traced part: 3.6 s to 1.0 s for the liftoff, 3.5 s to 1.2 s for the catch on a T4; brightness within 1 %, 41 dB to 2048 samples (45 dB without `hold`).
- `limit` and `blur`: a mirror behind a rough surface is blurred and its light held below the limit, because such paths only make single glaring dots. Light that only met mirrors keeps seven times as much room, so glints stay.

## Writing shaders in Blood

A shader is a normal Blood function. Notes in front of a function tell the translator what the card has instead of it:

| Note | Meaning |
| --- | --- |
| `//! is NAME`, `//! as EXPRESSION` | becomes a built-in function or this expression |
| `//! read`, `//! write`, `//! at` | reads or writes a buffer |
| `//! raw` | line of GLSL as it is |
| `//! has` | declaration in front of the program |
| `//! choice`, `//! web` | constant chosen at the start, declaration for WebGL |

Because of that the same functions run in tests on the processor.

## Teaching the noise removal

`film ... pairs=6` writes pictures with few samples and one with many. `tools/crops.py` cuts squares out of them, `tools/learn.py FOLDER net.bin --hours 3` learns from the squares (CUDA or Metal; an L4 does about 5 steps a second, 20000 are enough) and writes the file for `net=`.

## Speed

Whole frames of 1920 x 1080 on an RTX 4070 Ti, noise removal included, fastest of a series, until frame 49 has the same error as Cycles with 64 samples (relMSE 0.00054, 0.00087, 0.00075). Each renderer is compared with its own reference of 4096 samples or more; ours and that of Cycles differ by 0.5 % in brightness at most, that of Retina is 4 % darker under the engines.

| Scene | Cycles, 64 samples | Retina, tuned | This renderer |
| --- | --- | --- | --- |
| `day` | 1114 ms | 172 ms (48 samples) | 99 ms (72 samples, `split=1`) |
| `engines` | 2326 ms | 133 ms (8) | 64 ms (10, `split=2`) |
| `orbit` | 492 ms | 61 ms (14) | 26 ms (34, `split=2`) |

- The network for these numbers never saw the three scenes. `data/net.bin` learned from all shots of the film and needs 81, 53 and 24 ms.
- With so few samples the picture under the engines is 1.3 % too dark; with 32 samples 0.5 %.
- Retina runs with its plain ray tracing pipeline and exact materials, its fastest settings here.
- The numbers hold for these three scenes and this card.

## Tried and left out

- **Sharing patterns inside the loop of the paths**: no gain, because neighbours on the card are at different points of their paths and wait for whoever computes a pattern.

- **More samples where it is noisy, for single pictures** (half of them given out by the noise of the first half): the same error for the same time on `day` and `orbit`, 2 % too dark under the engines. The noisy pixels are the expensive ones, and rays of scattered pixels run half as fast. In a film it pays off all the same, because what is left after averaging over time sits in just these pixels.
- **Fewer steps through the clouds**: they get darker and coarser.
- **Dividing by a clean surface colour instead of the traced one** before the noise is removed: up to four and a half times the error, because colour and light of an edge belong to the same samples.
