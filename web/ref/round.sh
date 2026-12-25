#!/bin/bash
# After a change of the levels of detail: pack again, rebuild the page, compare the phone with the finest level, picture of the worst views
cd "$(dirname "$0")/.."; if [ -x ref/desk.sh ]; then GET=build/scene.bin ./ref/desk.sh pack; else ./build/tools pack; fi > build/pack.log; grep "layers\|packed\|BROKEN" build/pack.log | grep -v "terrain\|Raptor3_[FS]" | cut -c1-170; ./ref/build.sh 2>&1 | tail -1
node ref/same.mjs ${1:-80} ${2:-1} 2>&1 | tail -9; cd build/shots; ../../ref/sheet.sh b.png 2 990 same_0.png same_1.png same_2.png same_3.png same_4.png same_5.png
