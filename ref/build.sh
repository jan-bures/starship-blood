#!/bin/bash
# Program for the browser and the finished page: ref/build.sh
cd "$(dirname "$0")/.."; T=~/.local/share/blood-tc/env.sh; [ -f $T ] && . $T
mkdir -p build/shots; [ -f build/scene.bin ] || cp prebuilt/scene.bin build/scene.bin
[ -x build/tools ] || blood build tools.main -o build/tools || exit 1
blood build app.app_frame --target wasm32-unknown-unknown --emit cdylib -o build/app.wasm > build/build.log 2>&1 || { head -60 build/build.log; exit 1; }
./build/tools page
cp build/index.html index.html
