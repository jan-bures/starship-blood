// bl_day.js - tries the daylight set-up on the open scene: {"el":33,"az":0,"exposure":0,"look":"..."}
import { daylight, grade, LOOK, ROOT } from './bl_lib.js'; void LOOK; const p = (typeof params !== 'undefined' && params) || {};
daylight({ clouds: p.cloud === 0 ? null : ROOT + '/textures/hdri/kloofendal_48d_partly_cloudy_puresky_4k.hdr', cloudRot: 38, ...p }); grade(p.look || 'AgX - Medium High Contrast', p.exposure ?? 0, p.vt || 'AgX'); console.log('ok');
