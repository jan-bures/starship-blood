// bl_hide.js - hide or show objects by name prefix in renders: {"prefix":"Booster_Stand","hide":true}
let n = 0; for (const o of D.objects) if (o.name.startsWith(params.prefix)) { o.hide_render = !!params.hide; n++; } console.log('changed', n);
