# Publishing the page

How the page works, how to build and how to test it: [web/README.md](../web/README.md). It is live at https://janbures.dev/starship.

1. After a new bake: `cp build/scene.bin prebuilt/scene.bin` in `web/`.
2. `./ref/build.sh`, test, commit and push.
3. Copy `web/index.html` and `web/assets/preview.jpg` into the folder of the website and publish that. After a change of the preview picture (`ref/card.sh`), raise `?v=` in the two picture tags in `page/index.html`, because Discord and X keep the old picture per address. One file may have 25 MiB at most; the page has 20.

`node web/ref/dump.mjs` writes the geometry of `src/*.js` as `web/build/ref.raw`. `./build/tools check` compares the Blood geometry with it.
