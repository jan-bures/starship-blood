#!/bin/sh
# saves the open model as the master file, but only when it is complete: ./save.sh
cd "$(dirname "$0")"; O=$PWD/Starship_V3_Pad2.blend
r=$(./log.sh src/bl_finish.js '{"count":1}'); n=$(echo "$r" | grep -o 'objects [0-9]*' | grep -o '[0-9]*')
[ "${n:-0}" -ge 800 ] || { echo "only ${n:-0} objects in the session, not saved. Run ./rebuild.sh first."; exit 1; }
echo "$r" | grep -q 'control yes' || { echo "the session holds another scene (the film?), not the master model, not saved."; exit 1; } # the film scene has no STARSHIP_CONTROL
ba --session starship session.save --json "{\"path\":\"$O\"}" | cut -c1-120; ./log.sh src/bl_finish.js '{}' | cut -c1-200; ba --session starship session.save --json "{\"path\":\"$O\"}" | cut -c1-120; ls -la "$O"
