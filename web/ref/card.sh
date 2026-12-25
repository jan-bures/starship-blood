#!/bin/bash
# The picture for link previews (Discord, X and others): ref/card.sh, after a build. Writes assets/preview.jpg, 1200x630; it goes next to the page on the web
set -e
cd "$(dirname "$0")/.."
node ref/shot.mjs 1200x630@2 build/shots ! card_view=43,-55,64,-36,-5,125 > /dev/null
d=$(mktemp -d); "${CHROME:-google-chrome}" --headless=new --no-first-run --no-sandbox --user-data-dir="$d" --allow-file-access-from-files --hide-scrollbars --window-size=1200,630 --force-device-scale-factor=2 --virtual-time-budget=4000 --screenshot="$PWD/build/shots/card.png" "file://$PWD/page/card.html" 2> /dev/null
ffmpeg -v error -y -i build/shots/card.png -vf scale=1200:630:flags=lanczos -pix_fmt yuvj420p -q:v 3 assets/preview.jpg
ls -la assets/preview.jpg
