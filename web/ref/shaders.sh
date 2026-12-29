#!/bin/bash
# Translates the functions of shaders/look/, which are Blood like everything else, into the language of WebGL and writes them to app/glsl.blood: ref/shaders.sh
cd "$(dirname "$0")/.."; T=~/.local/share/blood-tc/env.sh; [ -f $T ] && . $T
# RENDERER=folder of the path tracer: takes over the files that both use
[ -n "$RENDERER" ] && for f in gl rnd bsdf film; do cp "$RENDERER/core/$f.blood" shaders/look/; done && for f in head lex main tr; do cp "$RENDERER/shade/$f.blood" shaders/shade/; done
# the table of the materials must have exactly the size that the page sends: five numbers of four for each
n=$(sed -n 's/^pub const MATS: \[Mat; \([0-9]*\)\].*/\1/p' geo/mats.blood); sed -i "s/uMat\[[0-9]*\];/uMat[$((n * 5))];/" shaders/look/page.blood
mkdir -p build/glsl; (cd shaders && blood build shade.main -o ../build/shade) > build/shade.log 2>&1 || { cat build/shade.log; exit 1; }
{ echo "// Written by ref/shaders.sh from shaders/look/; changes belong there."; echo "namespace app"
for e in corners corners_plant corners_depth corners_all surface hull shield ground grating pattern leaf nothing bars_depth sky copy slice side_from_sky side_from_bay; do
    build/shade web build/glsl/$e.glsl $e $(ls shaders/look/*.blood | grep -v package) || exit 1
    printf '\nconst GL_%s: str = r#"\n%s\n"#\n' "$(echo $e | tr a-z A-Z)" "$(sed 's/^ *//' build/glsl/$e.glsl)"
done; } > build/glsl.blood && cp build/glsl.blood app/glsl.blood
