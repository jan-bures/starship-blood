#!/bin/sh
# writes the full model with the Blood program of web/ and makes the scene of the film from it in the Baku session: ./bl_film.sh [out.blend]
cd "$(dirname "$0")" || exit
mkdir -p build && web/build/tools model build/model.smdl || exit
web/build/tools joints > flight/src/joints.json || exit
flight/node_modules/.bin/esbuild src/bl_film.js --bundle --format=esm --target=es2022 --outfile=build/bl_film.js --log-level=warning || exit
r=$(./log.sh build/bl_film.js '{}'); echo "$r" | tail -5 | cut -c1-900; echo "$r" | grep -q 'materials [0-9]' || exit 1
O=${1:-$PWD/build/film.blend}; ba --session starship session.save --json "{\"path\":\"$O\"}" | cut -c1-160; ./log.sh src/bl_finish.js '{}' | cut -c1-200; ba --session starship session.save --json "{\"path\":\"$O\"}" | cut -c1-160
