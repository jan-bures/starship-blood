#!/bin/sh
# render.sh out.png W H SAMPLES CAMERA [ENGINE]
cd "$(dirname "$0")" && exec ba --session starship render.frame --params "{\"path\":\"$PWD/$1\",\"width\":$2,\"height\":$3,\"samples\":$4,\"camera\":\"$5\",\"engine\":\"${6:-CYCLES}\",\"device\":\"CPU\"}"
