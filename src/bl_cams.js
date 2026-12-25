// bl_cams.js - create/update cameras only: params.cams = {name:[loc,target,lens,opts]}
import { cam } from './bl_lib.js'; for (const [n, a] of Object.entries(params.cams || {})) cam(n, a[0], a[1], a[2] || 50, a[3] || {});
