# What the research was for

## Goal
A renderer written end to end in Blood (github.com/anomalyco/blood, a systems language with native and WebAssembly output), as realistic and as fast as possible. No existing engine is adopted; others are yardsticks. Two renderers share one core (scene format, materials, sky, exhaust, plasma), written once in Blood; our own translator turns a subset of Blood into shader code (a small Blood to GLSL prototype works).

- **Film renderer:** path tracer on the desktop, Vulkan, hardware ray tracing. Main card NVIDIA RTX 4070 Ti (Ada, 12 GB, supports shader execution reordering). 1920x1080 at 24 fps, cinematic quality, motion blur, own noise removal. Offline, but "ideally close to real time".
- **Real-time renderer:** in the browser including phones, now WebGL 2 with precomputed light, WebGPU possible.

## Scenes
A stainless-steel rocket with black heat shield tiles, launch tower of thin trusses, 33 engines, pad, coast; also in orbit and during re-entry. 3.2 million unique triangles, up to 13.5 million with instances, up to 3,700 instances. Hard sun plus sky, much brushed and rough metal, strong light bounced between metal parts, frost, soot, gratings with holes. Volumes: methane engine exhaust with shock diamonds, steam and smoke clouds hundreds of metres wide, re-entry plasma, atmosphere from ground to orbit.

## Measured, 1080p, RTX 4070 Ti, simplified materials
| | pad in sun | under engines (mostly indirect) | orbit |
|---|---|---|---|
| Blender Cycles 5.2 (OptiX), 64 spp + denoise | 1.1 s | 2.3 s | 0.49 s |
| Retina (Vulkan, ray query/RT pipeline/SER), 64 spp + denoise | 0.28 s | 0.87 s | 0.14 s |
| Retina, tracing alone at 1 spp, 12 bounces | 3.6 ms | 12 ms | 1.8 ms |

OIDN noise removal alone takes about 45 ms. The full film scene in Cycles, with procedural materials and motion blur, takes 1.9 to 6.7 s. Retina is 4 % darker than Cycles under the engines, cause unknown. Real time at 24 fps is 42 ms.

## How to read the reports

Important claims are marked: **read** (the source was opened), **reported** (second hand) or **estimate** (own reasoning). Numbers from other hardware or scenes do not transfer directly.
