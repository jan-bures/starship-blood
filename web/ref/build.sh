#!/bin/bash
# Program for the browser and the finished page: ref/build.sh
cd "$(dirname "$0")/.."; T=~/.local/share/blood-tc/env.sh; [ -f $T ] && . $T
mkdir -p build/shots; [ -f build/scene.bin ] || cp prebuilt/scene.bin build/scene.bin
[ -x build/tools ] || { ./ref/rays.sh && blood build tools.main -o build/tools; } || exit 1
# new materials need a longer table in the shaders
n=$(sed -n 's/^pub const MATS: \[Mat; \([0-9]*\)\].*/\1/p' geo/mats.blood); grep -q "uMat\[$((n * 5))\]" app/glsl.blood || ./ref/shaders.sh || exit 1
blood build app.app_frame --target wasm32-unknown-unknown --emit cdylib -o build/app.wasm > build/build.log 2>&1 || { head -60 build/build.log; exit 1; }
./build/tools page
cp build/index.html index.html
