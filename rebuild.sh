#!/bin/sh
# full rebuild: launch pad scene, then the side-by-side and engine studio scenes
cd "$(dirname "$0")"; ./run.sh src/bl_scene.js '{"scene":"1 Launch pad"}' >/dev/null 2>&1; ./run.sh src/bl_build.js "${1:-{\}}" 2>/dev/null | grep -o '"error".*' | head -c 900; ./log.sh src/bl_scenes.js '{}' 2>/dev/null | tail -3
