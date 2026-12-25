// bl_scene.js - make a scene active for rendering: {"scene":"2 Stages side by side"}
const s = D.scenes.get(params.scene) || D.scenes[0]; C.window.scene = s; console.log('active', C.scene.name, s.objects.length);
