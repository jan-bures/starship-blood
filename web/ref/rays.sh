#!/bin/bash
# Programs for the graphics card that the bake asks (from renderer/core/rays.blood), and the packages of the renderer that it needs, in lib/: ref/rays.sh [windows]
cd "$(dirname "$0")/.."; T=~/.local/share/blood-tc/env.sh; [ -f $T ] && . $T; R=${RENDERER:-$(cd ../renderer && pwd)}
rm -rf lib; mkdir -p lib build/rays; cp -r $R/vk $R/core lib/
# the driver has another name on Linux
[ "$1" = windows ] || { sed -i 's/"LoadLibraryA"/"dlopen"/; s/"GetProcAddress"/"dlsym"/' lib/vk/mem.blood lib/vk/package.blood; sed -i 's/vulkan-1.dll/libvulkan.so.1/' lib/vk/dev.blood; }
[ -x $R/gen/shade ] || (cd $R && mkdir -p gen && blood build shade.main -o gen/shade) || exit 1
C="$R/core/gl.blood $R/core/rnd.blood $R/core/scene.blood $R/core/draw.blood $R/core/net.blood $R/core/rays.blood $R/core/plain.blood"
for f in gather sun look eyes leaks holes; do $R/gen/shade comp build/rays/rays_$f.comp rays_$f $C || exit 1; done
