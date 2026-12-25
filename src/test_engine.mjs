import { raptorSL, raptorVac } from './engine.js'; import { nan } from './check.js';
for (const f of [raptorSL, raptorVac]) { const t = Date.now(), g = f({ sn: 57, num: 91, gimbal: true }); console.log(g.name, g.faces, g.P.length / 3, 'nan', nan(g), Date.now() - t, 'ms', g.mats.join(' ')); }
