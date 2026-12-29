#!/bin/bash
set -o pipefail
# Translates the shaders, copies everything to the desktop and builds there: ./build.sh [shaders|program|all] [materials.blood ...]
# The desktop is the Windows machine with the graphics card, reached over ssh. Its name comes from H=NAME ./build.sh ... or from a line H=NAME in host.sh, which stays out of git.
# ./build.sh linux FILE builds the program for Linux here, for rented cards; the shaders (gen/) are the same, compiled there with glslang -V --target-env vulkan1.3.
# Every file of materials, as tools/export_film.py writes them, gets a program gen/NAME.spv and a list of the programs of its materials in gen/call/; plain scenes use gen/plain.
cd "$(dirname "$0")"; T=~/.local/share/blood-tc/env.sh; [ -f $T ] && . $T; [ -z "$H" ] && [ -f host.sh ] && . ./host.sh; W=${1:-all}; shift; mkdir -p gen/call; R=${R:-starship-renderer}
if [ $W = linux ]; then
    L=$(mktemp -d); cp -r core vk film package.lock $L/; echo 'Workspace { members: ["core", "vk", "film"] }' > $L/workspace.blood
    sed -i 's/"LoadLibraryA"/"dlopen"/; s/"GetProcAddress"/"dlsym"/' $L/vk/mem.blood $L/vk/package.blood; sed -i 's/vulkan-1.dll/libvulkan.so.1/' $L/vk/dev.blood
    (cd $L && blood build film.main -o film.bin) && cp $L/film.bin "$1"; exit
fi
rm -f gen/*.rgen gen/*.comp gen/*.list gen/call/*
blood build shade.main -o gen/shade > gen/shade.log 2>&1 || { cat gen/shade.log; exit 1; }
C="core/gl.blood core/rnd.blood core/bsdf.blood core/scene.blood core/pattern.blood core/media.blood core/air.blood core/fire.blood core/steam.blood core/glow.blood core/film.blood core/draw.blood core/drops.blood core/net.blood core/calm.blood core/path.blood"
FX="draw_air draw_steam draw_exhaust draw_jet draw_puffs draw_glow draw_all fill_way fill_many fill_sky fill_noise fill_cells fill_crowd fill_lit draw_less draw_more draw_film spray_cells spray_body spray_none spray_paint spray_lay net_meter net_see net_fold net_pool net_grow net_mean net_last net_done calm_keep calm_need calm_find calm_mix draw_far far_keep far_find"
CREW="net_layer net_tell"
if [ $W != program ]; then
    gen/shade rgen gen/plain.rgen render $C core/plain.blood && gen/shade rgen gen/plain_bake.rgen bake $C core/plain.blood && : > gen/plain.list || exit 1
    for f in $FX; do gen/shade comp gen/$f.comp $f $C core/plain.blood || exit 1; done
    for f in $CREW; do gen/shade crew gen/$f.comp $f $C core/plain.blood || exit 1; done
    for f in "$@"; do
        n=$(basename $f .blood); gen/shade rgen gen/$n.rgen render $C $f && gen/shade rgen gen/${n}_bake.rgen bake $C $f || exit 1; sed -n 's,^// programs: ,,p' $f | tr ' ' '\n' > gen/$n.list
        xargs -P 8 -I{} sh -c "[ -f gen/call/{}.rcall ] || gen/shade call gen/call/{}.rcall {} $C $f || exit 255" < gen/$n.list || exit 1
    done
fi
[ $W = local ] && exit 0
[ -n "$H" ] || { echo 'no machine to build on: H=NAME ./build.sh ... or host.sh'; exit 1; }
ssh $H "if not exist $R mkdir $R" 2>/dev/null
tar cf - --exclude=gen/shade --exclude='*.log' --exclude=gen/mat shade core vk film gen win tools | ssh $H "(if exist $R\\core rmdir /s /q $R\\core $R\\film $R\\vk $R\\shade) & tar xf - -C $R" || exit 1
[ $W = local ] && exit 0
ssh $H "powershell -NoProfile -ExecutionPolicy Bypass -File $R\\win\\build.ps1 $W $R" 2>&1 | tr -d '\r'
