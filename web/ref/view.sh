#!/bin/bash
# Quick traced picture of a part before a full cook: ref/view.sh hopper|dome|ship out.png width height eye(3) target(3) tangent brightness
set -e
cd "$(dirname "$0")/.."; T=~/.local/share/blood-tc/env.sh; [ -f $T ] && . $T; mkdir -p build
[ -n "$BUILD" ] && { blood check > build/view.log 2>&1 || { head -30 build/view.log; exit 1; }; blood build tools.main -o build/tools > build/view.log 2>&1 || { head -30 build/view.log; exit 1; }; }
n=$1; o=$2; shift 2; ./build/tools view "$n" "$@"
ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s "$1x$2" -i build/view.rgb -frames:v 1 "$o"
