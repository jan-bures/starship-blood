#!/bin/bash
# Bakes the scene on a Windows machine with a graphics card that traces rays: ref/bake.sh [arguments of tools]; without any it bakes with 256 rays and fetches build/scene.bin. HOST names the machine; GET what comes back.
set -o pipefail; cd "$(dirname "$0")/.."; H=${HOST_CARD:-$(sed -n 's/^H=//p' "${RENDERER:-../renderer}/host.sh" 2>/dev/null)}; [ -n "$H" ] || { echo 'no machine: HOST_CARD=NAME ref/bake.sh'; exit 1; }
[ $# = 0 ] && { set -- 256; GET=${GET-build/scene.bin}; }
./ref/rays.sh windows || exit 1
tar cf - geo codec tools app assets/env.f32 lib workspace.blood build/rays/*.comp ref/bake.ps1 $SEND | ssh $H '(if not exist bloodweb-card mkdir bloodweb-card) & tar xf - -C bloodweb-card' || exit 1
ssh $H "powershell -NoProfile -ExecutionPolicy Bypass -File bloodweb-card\\ref\\bake.ps1 $*" 2>&1 | stdbuf -oL tr -d '\r' || exit 1
for f in $GET; do ssh $H "tar cf - -C bloodweb-card $f" | tar xf - || exit 1; done
