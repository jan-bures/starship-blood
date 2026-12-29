# Starship V3 flight film: notes

The film shows one complete mission from Pad 2: countdown, ascent, booster catch, orbit, Starlink deployment, entry and ship catch. It uses the same geometry as the interactive page (`web/geo/`). It is an unofficial fan work, not affiliated with SpaceX.

## What the numbers are based on

The mission combines two flights, because neither one shows everything:

- **Flight 16** for the ascent, stage separation, boostback and the booster's descent.
- **Flight 15** for the booster's landing burn (its engine layout is the nominal one), the entry, the ship's landing burn and the ship catch.

Speeds and altitudes were read off both broadcasts and joined with smooth curves. Path, attitude and places were then corrected with the recorded flight data that [StarDash](https://stardash.live) shows in its replays. The overlay shows the smooth curves, not a trajectory calculation.

| Mission time | Event | Basis |
| --- | --- | --- |
| T-41 s | Engine gimbal check | order from past flights, time chosen |
| T-34 s | Tank vents | order from the broadcast, time chosen |
| T-11 s | Water deluge | broadcast shows full clouds at T-5 |
| T-3 s | Ignition, centre engines first | broadcast, about a second either way |
| T+0.6 s | Liftoff; height above the pad and way along the ground for the whole ascent | satellite navigation data of Flight 16 |
| T+4 to 20 s | Pad avoidance: the vehicle leans up to 2.6 degrees to the south and straightens again | attitude data of Flight 16 |
| T+18 to 47 s | Roll program, half a turn, together with the pitchover | attitude data of Flight 16 |
| T+0:58 | Max q | broadcast |
| T+1:43 to 2:10 | Second roll, a good part of a quarter turn, tiles towards space | attitude data of Flight 16 |
| T+2:18 to 2:20 | Main engine cutoff in three steps: eight engines of the middle ring, then every second one of the outer ring, then the other ten. Five engines stay lit | order from the engine display of Flight 16, own notes |
| T+2:22 | Ship engines light in half a second: the two vacuum engines on the tile side, then the steering engine between them and the third vacuum engine, last the other two steering engines. Each steering engine leans outwards as soon as it lights | engine display of Flight 16, own notes |
| T+2:22 | Clamps open at once, booster starts its flip | own notes |
| T+5:05 to 5:50 | Ship rolls a quarter turn, one pair of flaps to the ground, one to space | attitude data of Flight 16 |
| T+2:27 to 2:29 | Boostback burn starts in three steps: 13, 23, 33 engines | own notes, attitude display of Flight 16 |
| T+2:40, 2:50, 3:03 | Outer 20, middle ten and centre three engines shut down | own notes |
| T+6:05 | Booster landing burn: 13, then 5, then 3 engines | Flight 15 layout |
| T+6:16 to 6:28 | Booster slides in, leaning up to 22 degrees away from the tower, and stands up in the last three seconds | measured in footage of a real catch |
| T+6:28 | Booster catch | broadcast |
| T+8:07 | Ship engine cutoff | broadcast |
| T+25:39 | Orbital insertion burn, one engine | flight coverage |
| T+1:05:05 | Starlink deployment: 12 rows of two, one satellite behind the other, long side to the door; the outer one leaves first, the inner one 2.2 s later, then a pause of about 50 s while the next row is lowered | own notes, exact lengths estimated |
| T+21:34:50 | Deorbit burn | flight coverage |
| T+22:10:01 | Entry, nose about 65 degrees up, tiles facing forward | broadcast attitude display |
| T+22:32:10 | Landing burn and flip, about 470 m behind the catch position and 690 m above it | broadcast, path measured in footage of a real catch |
| T+22:32:28 | Ship catch | broadcast |

## The two catches

Paths and tilts of both vehicles were measured frame by frame in telephoto footage of a real booster catch and a real ship catch, then smoothed (`flight/fit_catch.py`, tables in `flight/src/catch.js`). The horizontal acceleration is tied to the tilt, because the thrust acts along the hull, so the motion obeys the forces that the engines can give.

- **Booster:** comes in over the coast from the open side of the tower, engines first. The arms close around it while its upper end is still outside of their tips.
- **Ship:** falls belly first from behind the tower, lights three engines while it is still flat, turns upright and further back to 38 degrees to brake, crosses about 190 m above the tower and sinks straight down between the arms.
- Both end 10.4 m in from the tips of the arms, as measured.
- **Landing beams:** the arms stay still. On each of them a black beam stands out by 1.1 m on hydraulic cylinders; the pins touch it at about 2.8 m/s and push it down within a second and a half, half of the way in the first 0.3 s, without springing back. This was tracked in a video from the camera on the tower.
- The engines swivel as far as the measured turning needs.
- The real arms of Pad 2 point about 22 degrees further to the east than in this model, which has them due south. The approach directions were kept relative to the arms.

## Exhaust and water

The exhaust is shaped by the simulated flow and coloured to match footage of V3 flights: the Flight 15 and 16 broadcasts and two 4K drone recordings of the catches.

- **33 engines, low altitude:** the jets merge below the engines into one clear flame with a large Mach diamond, salmon in the middle and violet at the rim.
- **13 engines (booster landing burn):** one transparent flame with a pink middle, a peach core and a lavender rim, orange threads between the nozzles and a cloud on one side that thins out within seconds. It follows the Flight 16 broadcast; the yellow flash seen there came from a failing engine and is left out.
- **5, 3, 2 and 1 engines:** separate thin jets, each with its row of small diamonds. They are transparent, blue-violet, softened along the flow by the exposure time, and end in pink-orange tongues.
- **Ship, flip and catch:** every engine carries its own whole exhaust, which turns with the nozzle. While the ship falls flat and swings up, the wind from the side bends the streams back, drives them apart far from the nozzles and tears their ends; there the flame is salmon. Upright, the streams stand side by side and are pale lavender. This follows two videos of a flip and catch.
- **After a cut-off:** methane left in the engines burns below them in an orange flame, for about two seconds on the booster and one and a half on the ship. On the ship a ball of fire falls away from the engine that stops, and a small one flares up beside each engine that starts.
- **Near space:** the gas spreads so far that the exhaust is almost invisible.

Every engine also shows cold white gas (the ship on its landing only a trace after the cut-off, as in the two videos): for about half a second before it lights, when propellant already runs through the pumps, and for up to two seconds after it stops. This follows a filmed Raptor 3 test and hot staging footage of Flight 16.

- **Near the ground:** a narrow straight jet and a small cloud that the wind takes away.
- **In space:** the gas opens into a wide soft fan.
- **Next to engines that still burn:** their exhaust pushes the gas aside into thin streams, which gives the star shape at main engine cutoff.

The deluge follows the Flight 16 broadcast. Water shoots out along the flame trench on both sides and out of the top deck of the pad, as streams that break into strands and drops. It runs for the launch and for the booster catch. The pad stays dry for the ship catch, so only a thin haze rises there.

## Frost

Steel stays white as long as cold propellant stands behind it, and for about a minute and a half after the level has passed. So the frost does not fade evenly. It follows the tanks (`frost()` in `flight/cyc.py`):

- **Booster, ascent:** white from the base to the forward dome, with a narrow dark band at the common dome.
- **Booster, staging and boostback:** each tank turns bare from the top down, along a ragged edge that follows the stringers. By T+3:50 the steel is bare.
- **Booster, descent:** what is left in the LOX tank keeps a white patch at its lower end, higher on the side where the liquid lies. A comb of streaks stays above the common dome. The patch shrinks during the landing burn.
- **Base of the booster:** the black thermal paint is frosted over and its outline is barely visible. The lower ring of the base is white all around and the pipes above it are partly white.
- **Ship:** white until staging, then bare from the top of each tank down. A few patches are left at engine cutoff.

Photos of Flight 16 and of a booster catch set the look at T+1:30, T+6:00 and at the catch. The times in between come from assumed, evenly falling propellant levels.

**After liftoff** cold vapour wraps the booster in a thick lumpy coat that streams down the hull and tears off below the engines. It thins out from about T+10 s and is gone by T+46 s. Its shape follows daylight close-ups of a launch.

**After hot staging** the top of the booster stays scorched for the rest of its flight: brown and violet on the dome, bronze and smoke streaks on the steel below it (`tint()` in `flight/cyc.py`).

## Venting on the pad

The booster vents at its top, and below that cold air sinks along the frosted wall as one unbroken sheet down to the deck of the mount. Its outer side billows and drifts off with the wind. This follows the Flight 16 broadcast from T-35 s to T-2 s. The ship vents in small puffs, only on its steel side. The gas solver computes both clouds.

## Entry plasma

The glowing air lies on the tile side only. The model has one boundary between glowing air and wake. It follows the hull and the aerocover to the tip of the aft flap, leaves the flap in the direction of its surface and bends round into the airflow. When the flap is folded far back, the boundary leaves at the aerocover. Behind it nothing glows, so the steel side, the inner faces of the flaps and the sky aft of them stay clear, and no lamp stands in for the light of the plasma.

The gas that leaves the tiles still flows past both flanks as a thin hollow shell around the wake and fades downstream. Against the bright Earth it is too weak to see. In the outside view it stands against black space, so it covers the sides of the ship and trails behind it. In front of the tiles the layer is thin and ends at the bow shock, about 1.1 m away in the film and about half a metre at the nose tip; it opens out towards the flanks. Belly, tip and the upper edge of the trail are one layer with one thickness, so its outer edge runs round the tip without a step. No footage shows this view, so the distance of the shock and the brightness of the trail are estimates.

The colours follow the broadcasts: yellow at the tiles, then coral, pink and violet at 84 km, more violet at 75 km, and a weak sandy orange at 62 km. The shape comes from the pictures of Flights 15 and 16 and is not a flow simulation.

## Onboard cameras

The views along the side of the ship come from cameras on the lower edge of the forward flaps, as in the broadcasts. During entry and the belly flop the picture therefore moves with the flap. During ascent the flaps are locked and the camera is still. One entry shot uses a camera on the hull to show an aft flap working.

The engine bay of the ship is shown from low between the vacuum engines, lit from below and behind, with a fisheye lens. The onboard views have the faults of small cameras: fisheye, haze on the lens, worn and dusty surfaces, dark bands when the shutter meets flickering flame, and highlights that clip.

The separation is seen from the camera low on the hull of the booster, and the booster catch is repeated from a camera above the arms. Just before the catch, a drone view from the north-east shows booster and tower against the sun. All three views follow published footage of real flights. The view from above the arms shows the same seconds again, which the overlay marks as a replay.

One satellite carries a camera too. It looks back past its camera housing at the ship and at the satellite behind it, as in the pictures from the real deployment. A long-lens view from the ground, just after the tower is cleared, shows the rocket leaning away from the pad.

## What is estimated or simplified

- Engine gimbal angles, thruster firings and flap movements. The times are plausible, but they are not telemetry.
- The payload bay and the dispenser. Apart from the door opening they are my own design after public pictures. The satellites follow photos of real ones; the details on their hidden sides are guesses.
- Propellant levels, and with them the exact place of the frost edge between the photographed moments.
- The weather for the ship's return is clear. Flight 15 came back under an overcast sky.
- The position of the sun in some orbital shots was shifted so that the ship is readable.
- All sound is synthesised, none of it is recorded. In space there would be none; there the film plays only what a microphone fixed to the structure would pick up.
- The time the sound needs to travel is shortened or left out. At the real distances of the cameras it would lag the picture by up to several seconds.

## Sound

There are no recordings in the film. Every source is computed from a simple physical model and placed on the same timeline as the picture.

- **Engines.** Jet noise with the spectrum of a very large nozzle. The waves are then steepened the way loud sound steepens in air, which turns them into the small shocks that are heard as crackle. The level follows the thrust, and distant shots lose the high tones that air swallows on the way. The result was compared with a clip of a real Raptor: each octave is within about 5 dB.
- **Ignition and cut-off.** Every engine is computed on its own, at the same time at which it lights or stops in the picture. A start has four parts: the valves open with a thump, gas rushes through the nozzle and rings in it, the chamber lights 0.85 seconds later with a tearing bang, and after a short dip the roar builds up. At a cut-off the roar breaks off, the chamber flutters empty, thumps once more and hisses out. Order, timing and levels were measured on the filmed Raptor 3 test. On the pad 33 of these starts overlap.
- **Wind.** Gusts and a broad rush whose pitch rises with the speed, and edges and wires that begin to sing. Onboard shots add the buffeting of air tearing past the hull.
- **Pad and tower.** Water, vents, sea, insects, motors of the arms, and the ringing and groaning of the steel when a vehicle settles on the arms.
- **Sonic booms** of the returning booster and ship.
- **Music.** Only a very quiet pad below the calm shots.

## How it is made

A renderer written in Blood for this film ([`renderer/`](../renderer/README.md)) draws every frame: it path traces the vehicles, the tower, the pad and the ground around it, and adds sky, Earth, clouds, exhaust, plasma, water and lens in the same program. JavaScript describes each shot (where everything is, which engines burn, where the camera looks), and Blender only holds the scene the renderer reads. No picture comes out of Blender.

| Path | Content |
| --- | --- |
| `renders/film/` | Finished films: with overlay and without |
| `flight/src/shots.js` | Every shot: camera, time, place, exposure |
| `flight/src/flight.js` | Paths, attitude, engines and vents over time |
| `flight/fit_catch.py`, `flight/src/catch.js` | Measurements of the two catches, and the smooth paths made from them |
| `flight/src/telemetry.js`, `hudpage.js` | Overlay |
| `flight/cfd.mjs`, `flight/src/flow.js` | Flow of the exhaust near the ground: a 3D compressible gas simulation on the graphics card for every set of engines, and its colours |
| `flight/src/water.js` | Drops and streams of the water deluge |
| `flight/src/plume.js`, `smoke.js`, `fx.js`, `atmos.js`, `world.js` | Exhaust, clouds of the pad, plasma and thrusters, sky, Earth |
| `flight/cyc.py` | Puts the description of a shot into the Blender scene; `renderer/tools/export_film.py` takes it from there |
| `flight/sim/smoke.c`, `scenes.h` | Gas solver for the pad clouds, vents and catches |
| `flight/synth.py`, `audio.py` | Sound: the models of the sources, and the mix shot by shot |

Rebuilding (each step can be repeated and skips what exists):

1. `./bl_film.sh` writes the model and the joints of the flaps with `web/build/tools`, and from them the scene of the film (`build/film.blend`).
2. `cd flight/sim && gcc -O3 -march=native -ffast-math -fopenmp smoke.c -lm -o smoke && ./smoke launch launch`, and the same for `wide`, `vent` and `catch`.
   In `flight/`: `node cfd.mjs b33,b33h,b13,b5,b3,s3,s2,s1 --count 40` computes the exhaust (WebGPU, about 13 minutes per set on an RTX 4070 Ti).
3. In `flight/`: `node tools/film.mjs a1,a2,... --scene FOLDER`, on the machine with the graphics card, describes the shots (`node render.mjs SHOT --describe`), exports them, renders them and makes a video of each (see [renderer/README.md](../renderer/README.md)). Copy the videos to `flight/out/film/SHOT.mp4`. The cut `i1` consists of two shots, `i0` and the end of `i1`; `assemble.mjs` puts them together. The orbital shots `f1` to `h1` then go through `python calm.py SHOT.mp4 OUT.mp4 grain=0 crf=12`, which averages each picture with two neighbours on each side; without it thin bright lines, such as the grid of the solar panels, still glitter a little.
4. `./hud_all.sh` renders the overlay.
5. `python audio.py out/mix.wav out/cuts.json` makes the sound (about a minute; needs numpy and scipy)
6. `node assemble.mjs hud` and `node assemble.mjs clean`

`python jumps.py out/film b1 b2` looks for single frames that jump inside a shot, for example in the smoke.

`node render.mjs i2 --stills 10%,90%` gives single frames of a shot.

## Credits

- Ground around the pad: USGS National Agriculture Imagery Program through The National Map (public domain).
- Earth: NASA GIBS (HLS, VIIRS, Black Marble, Blue Marble). We acknowledge the use of imagery provided by services from NASA's Global Imagery Browse Services (GIBS), part of NASA's Earth Science Data and Information System (ESDIS).
- Broadcast footage was used for measuring and comparison only. None of it is in the film.
- Overlay typeface: D-DIN PRO by Datto, SIL Open Font License (`flight/assets/font/OFL.txt`). Some of the preparation uses three.js, MIT License.
