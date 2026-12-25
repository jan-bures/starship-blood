#!/bin/sh
# final.sh SCENE_NUMBER "NAME:CAMERA:W:H:SAMPLES ..." - render stills of one scene into renders/
cd "$(dirname "$0")"; case $1 in 1) s='1 Launch pad';; 2) s='2 Stages side by side';; 3) s='3 Raptor 3 studio';; esac
./run.sh src/bl_scene.js "{\"scene\":\"$s\"}" >/dev/null 2>&1
for j in $2; do IFS=: read -r n c w h q <<X
$j
X
t=$(date +%s); ./render.sh renders/$n.png $w $h $q $c 2>/dev/null | grep -o '"error".*' | head -c 300; echo "$n $(( $(date +%s) - t ))s"; done
