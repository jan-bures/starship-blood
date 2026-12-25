#!/bin/sh
# renders every still of the master file into renders/ with Cycles on the graphics card: ./final_all.sh [samples] [more options of stills.py, e.g. --only 01,40 --cpu]
# BLENDER names the program (5.2 or newer). About a minute per picture on an RTX 4070 Ti. Pictures that exist are skipped unless --force is given.
cd "$(dirname "$0")"; q=${1:-256}; [ $# -gt 0 ] && shift
"${BLENDER:-blender}" -b --enable-autoexec Starship_V3_Pad2.blend -P src/stills.py -- "$PWD/renders" --spp "$q" "$@" | grep '^STILL'
