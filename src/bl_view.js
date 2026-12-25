// bl_view.js - change the view transform only: {"vt":"AgX","look":"...","exposure":0,"gamma":1}
const v = C.scene.view_settings; v.view_transform = params.vt; try { v.look = params.look || 'None'; } catch (e) { console.log(String(e)); } v.exposure = params.exposure ?? 0; v.gamma = params.gamma ?? 1; console.log(v.view_transform, v.look, v.exposure);
