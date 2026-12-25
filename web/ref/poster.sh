#!/bin/bash
# Pictures of the start view for the time until the model is there: one wide, one tall. Run after a build, then build the page again.
set -e
cd "$(dirname "$0")/.."
mkdir -p assets/poster
node ref/shot.mjs 1440x900 build/shots ! wide > /dev/null
node ref/shot.mjs 412x915@2m build/shots ! tall > /dev/null
ffmpeg -v error -y -i build/shots/wide.png -c:v libwebp -quality 72 assets/poster/wide.webp
ffmpeg -v error -y -i build/shots/tall.png -vf scale=618:-2 -c:v libwebp -quality 70 assets/poster/tall.webp
ls -la assets/poster
