#!/bin/sh
# builds the Cycles scene of the film in the Baku session and saves it: ./bl_film.sh [out.blend]
cd "$(dirname "$0")" && viewer/node_modules/.bin/esbuild src/bl_film.js --bundle --format=esm --target=es2022 --outfile=build/bl_film.js --log-level=warning && ./log.sh build/bl_film.js '{}' | tail -5 | cut -c1-600
O=${1:-$PWD/build/film.blend}; ba --session starship session.save --json "{\"path\":\"$O\"}" | cut -c1-160; ./log.sh src/bl_finish.js '{}' | cut -c1-200; ba --session starship session.save --json "{\"path\":\"$O\"}" | cut -c1-160
