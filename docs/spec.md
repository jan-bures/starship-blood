# Starship V3 at Starbase Pad 2: model notes

This is an unofficial fan model built from public photographs. It is not affiliated with SpaceX, and it contains no SpaceX data.

## Which vehicle this is

No single vehicle is copied exactly. The model is a composite of finished V3 hardware (mainly S39 to S43 and B19 to B21) and carries the numbers S50 and B21. The aft flaps, the tile border and the logo follow photographs of S43.

- The tile field is complete, as on the finished ships. The hull carries 20,039 separately modelled tiles (the flaps have their own), and none is left out.
- The docking drogues stay on, although some ships, like S43, are built without them.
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
- How far the flaps, the grid fins and the engines turn, and how the actuators of the flaps move. The links and their pins follow photographs of the flaps at rest. How they fold is worked out from their lengths.
- The payload bay, the satellite dispenser and the satellites. Apart from the door they are my own design after public pictures.
- The back of the Raptor 3 powerhead. Good photographs show the front and one side.
- The faces of the tower and mount that point away from the public road. This includes the tower side of the quick-disconnect arm hinge: its position and struts were matched to a photograph, the bearings and rotary pipe joints are my own design.
- The flame bucket below the visible part of the trench.
- The tank farm. It follows the layout in aerial photographs but is simplified. The parked vehicles, lifts, generators and stores are placed at random and do not match any particular day. The second pad in the distance is a copy of Pad 2.
- The inner side of the transport stand under the ship and the parts that no photo shows. Its legs, walkway, stairs, cabinets and transporter were measured on photographs of roll-outs. The booster stand follows a photograph of a real transport stand, which holds the booster by its rim and leaves the engines free.

## Files

| Path | Content |
| --- | --- |
| `web/geo/` | The geometry, in Blood. The page and the film use the same modules. |
| `web/index.html` | The interactive page, described in `web/README.md`. |
| `src/` | Materials of the film and the script that puts the model into a Blender scene |
| `renders/film/`, `flight/` | The flight film and its sources, described in `docs/flight.md`. |

### Rebuilding

- `blood build tools.main -o build/tools` in `web/` builds the program that writes the model. `./build/tools model FILE` writes all meshes, materials and moving parts into one file.
- `./bl_film.sh` runs it and makes `build/film.blend` from it. It needs a Baku session named `starship`.
- `blood test geo` in `web/` checks the geometry.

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
- Typeface: B612, SIL Open Font License.
- Hull maps: painted by `src/paint_hull.py`. No photograph is used as a texture.
- Reference reading and photographs: NASASpaceflight, Space.com, Spaceflight Now, Wikimedia Commons and Wikipedia, Ringwatchers. The photographs were used for measuring and comparison only and are not included.
