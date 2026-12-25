# Starship V3 at Starbase Pad 2: model notes

This is an unofficial fan model built from public photographs. It is not affiliated with SpaceX, and it contains no SpaceX data.

## Which vehicle this is

No single vehicle is copied exactly. The model is a composite of finished V3 hardware (mainly S39 to S42 and B19 to B21) and carries the numbers S41 and B21.

- The tile field is complete, as on the finished ships. The hull carries 20,039 separately modelled tiles (the flaps have their own), and none is left out.
- The docking drogues stay on, although some of the later ships fly without them.
- The booster has three grid fins with the catch point built into the fin root. It has no separate catch pins.

## Dimensions in the model

Metres. "Published" figures come from public sources. "Measured" figures were scaled from photographs through a camera fitted to known points, so treat them as good to a few centimetres on the ship and roughly a decimetre on the tower.

| Item | Value | Basis |
| --- | --- | --- |
| Hull diameter | 9.0 | published |
| Stack height | 124.4 | published |
| Booster, engine exit plane to hot-stage ring top | 72.3 | published total, split measured |
| Ship, skirt to nose tip | 52.1 | published total, split measured |
| Raptor 3 exit diameter, sea level | 1.31 | measured |
| Raptor 3 exit diameter, vacuum | 2.32 | measured |
| Engines | 33 on the booster, 3 + 3 on the ship | published |
| Grid fins | 3 | published, positions measured |
| Chopsticks, hinge to tip | 24.5 | measured |
| Landing rail height above datum | 123.17 | measured |
| Mount deck above datum | 16.45 | measured |
| Tower column spacing | 11.0 | measured |

The datum (z = 0) is the vehicle reference used in the source files. The pad surface is at 1.95, the booster exit plane at 12.1 and the ship skirt at 84.4. Azimuth 0 is the tiled (windward) side and 180 faces the tower.

### Leeward fittings on the ship

Azimuth in degrees, height in metres above the skirt. These came from a camera fit to one 7.5k photograph of a finished V3 ship (residual about 3 to 4 cm), cross-checked against photographs of S41 and S42.

| Fitting | Azimuth | Height |
| --- | --- | --- |
| Forward thruster pairs | 180 ± 29.3 and 180 ± 42.0 | 30.17 |
| Mid thruster and oval port | 220.2 and 227.9 | 21.2 |
| Mid thruster, single | 122.5 | 21.26 |
| Large round vent, upper | 136.3 | 24.62 |
| Large round vent, lower | 223.7 | 8.32 |
| Docking drogues, forward | 141.5 and 218.5 | 33.52 |
| Docking drogues, aft | 140.2 and 219.8 | 3.51 |
| Payload door centre | 180 | 34.92 |
| Raceways | 180 ± 17.3 | 3.4 to 30.4 |
| Catch pins | 90 and 270 | 38.95 |

## What is estimated

- Hidden structure: engine bay plumbing behind the first row of engines, the inside of the hot-stage section, and the thrust-section piping.
- The aft end of the booster behind the engines (thermal tiles in the centre, engine rings, sealing boots) and the gimbal hardware of the Raptors. Both follow photographs and a video of the real parts. Their depth and everything the pictures do not show is estimated.
- The payload bay, the satellite dispenser and the satellites. Apart from the door they are my own design after public pictures.
- The back of the Raptor 3 powerhead. Good photographs show the front and one side.
- The faces of the tower and mount that point away from the public road. This includes the tower side of the quick-disconnect arm hinge: its position and struts were matched to a photograph, the bearings and rotary pipe joints are my own design.
- The flame bucket below the visible part of the trench.
- The tank farm. It follows the layout in aerial photographs but is simplified. The parked vehicles, lifts, generators and stores are placed at random and do not match any particular day. The second pad in the distance is a copy of Pad 2.
- The stand under the ship. It is my own design, so that the engine bay can be seen. The booster stand follows a photograph of a real transport stand, which holds the booster by its rim and leaves the engines free.

## Files

| Path | Content |
| --- | --- |
| `Starship_V3_Pad2.blend` | Blender 5.3 master with three scenes: launch pad, stages side by side, Raptor 3 studio. Needs the folders `textures/` and `flight/data/` next to it. |
| `renders/` | Cycles stills. The two-digit prefix groups them: 0x and 1x on the pad, 2x and 3x the separated stages, 4x the engines. |
| `viewer/index.html` | Self-contained interactive viewer. Open it in a browser. |
| `web/index.html` | The same viewer rewritten in Blood: faster, also on phones. Described in `docs/web.md`. |
| `exports/*.glb` | Ship, booster and pad as glTF. Plain PBR materials, hull textures included. |
| `src/` | Geometry, materials and scene scripts. Blender, the viewer and the film use the same modules. |
| `renders/film/`, `flight/` | The flight film and its sources, described in `docs/flight.md`. |

### Moving parts in Blender

In scene "1 Launch pad", select the empty `STARSHIP_CONTROL` and change its custom properties:

- `lift`: 0 to 9.5 m. The chopsticks and the ship move up together.
- `arms_open`: 0 to 40 degrees. Only use it with the ship hidden or on the booster, because the arms carry the ship by its pins.
- `qd_retract`: 0 to 70 degrees. Swings the ship quick-disconnect arm. The arm turns on two bearings held by brackets on the tower column; the brackets and supply pipes (`Ship_QD_Hinge`) stay still.

### Assembling the glTF files

Each stage has its origin on its own axis at its lowest reference plane (glTF, Y up). To stack them, raise the booster by 12.1 and the ship by 84.4. The pad file is already in place.

### Rebuilding

- Blender file: start a Baku session named `starship`, then run `./rebuild.sh` and `./save.sh`. `save.sh` refuses to overwrite the master when the session does not hold the complete model. After a change to the quick-disconnect arm alone, `./run.sh src/bl_qd.js` replaces just that part.
- Stills: `./final_all.sh` renders all of them with Blender alone, no Baku session needed. `src/stills.py` lists the cameras and has options for single pictures and smaller sizes.
- Viewer: `cd viewer && npm install && node build.mjs`. The sky and the light of the viewer are baked from the Blender scene: `blender -b --enable-autoexec Starship_V3_Pad2.blend -P src/pano.py -- DIR`, then `python viewer/bake_day.py DIR`.
- Loose parts: `node --stack-size=4000 src/floating.mjs ship 0.02` (or `booster`, `pad`, `engine`, `vac`) lists every group of parts that touches nothing else. The ship, the booster and both engines come out as one connected group each.
- glTF: `cd viewer && python bake_glb_maps.py build/glb_maps && node export_glb.mjs`

### Textures

They are not in the repository.

- `python src/fetch_polyhaven.py textures/hdri 4k hdri kloofendal_48d_partly_cloudy_puresky`
- `python src/fetch_polyhaven.py textures/pbr 2k pbr brown_mud_dry brushed_concrete coast_sand_01 concrete_floor_worn_001 concrete_wall_008 sandy_gravel`
- `python src/paint_hull.py booster textures/hull`, and the same with `ship` and `nose`
- `textures/grunge/g_*.jpg` were made from these ambientCG sets: Metal 009, 021, 027, 038, 063; Scratches 003 to 005; Smear 002, 004, 006; SurfaceImperfections 003, 008, 011, 013, 016, 018.

## Credits

- Clouds and ground materials: Poly Haven, CC0. Sky `kloofendal_48d_partly_cloudy_puresky`; concrete, sand, mud and gravel texture sets. The clear sky behind the clouds and the sunlight come from Blender's physical sky.
- Smears, dust, scratches and stains on metal and paint: ambientCG, CC0.
- Ground around the pad: aerial photographs of the USGS National Agriculture Imagery Program through The National Map (public domain).
- Viewer typeface: B612, SIL Open Font License. Renderer: three.js, MIT License.
- Hull maps: painted by `src/paint_hull.py`. No photograph is used as a texture.
- Reference reading and photographs: NASASpaceflight, Space.com, Spaceflight Now, Wikimedia Commons and Wikipedia, Ringwatchers. The photographs were used for measuring and comparison only and are not included.
