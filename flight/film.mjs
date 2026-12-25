// film.mjs - renders the film on one computer, unattended and resumable (every step skips what is there already).
// node film.mjs cyc  SHOT[,SHOT…|all] [--size 1920x1080] [--spp 96] [--dir out/cyc] [--part 1-96]   describe the shots and path trace them with Cycles
// node film.mjs comp SHOT[,SHOT…|all] [--size 1920x1080] [--sub 10] [--dir out/cyc] [--out out/film]   sky, clouds, smoke, exhaust and lens on top; waits for the path tracer
import { spawnSync } from 'node:child_process'; import { mkdirSync, appendFileSync, openSync, closeSync, existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'; import { fileURLToPath } from 'node:url';
const here = fileURLToPath(new URL('.', import.meta.url)).replace(/\\/g, '/'), A = process.argv.slice(2), [mode, which] = A, opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; }, size = opt('size', '1920x1080'), dir = here + opt('dir', 'out/cyc'), out = here + opt('out', 'out/film');
const ORDER = 'a1,a2,a5,a3,a4,b1,b2,b3,b7,b4,b5,b6,c1,c2,c3,d1,d0,d6,d7,d2,d3,d4,f1,d5,e1,e5,e2,e4,e3,f2,f3,g1,g2,g3,h1,i1,i4,i2,i3,j0,j1,j2,j3,j4,k1', shots = (which === 'all' ? ORDER : which).split(',');
mkdirSync(dir, { recursive: true }); mkdirSync(out, { recursive: true }); const say = s => { s = new Date().toTimeString().slice(0, 8) + ' ' + s; console.log(s); appendFileSync(`${out}/${mode}.log`, s + '\n'); }, sleep = ms => new Promise(k => setTimeout(k, ms));
const BLENDER = process.env.BLENDER || (process.platform === 'win32' ? 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' : 'blender'), BLEND = opt('blend', existsSync(here + '../build/film.blend') ? here + '../build/film.blend' : here + '../blend/build/film.blend');
// dim interiors and dark sides need more samples than sunlit steel
const SPP = { a2: 1.7, a5: 2, d0: 2, g1: 1.7, f3: 1.5, k1: 1.3, i1: 1.2, i3: 1.2, i4: 1.2, c1: 1.2, d6: 1.2, j0: 1.2 }, SUB = { a2: 6, a5: 6, d0: 8, b4: 16 };
const run = (log, cmd, args, min) => { const f = openSync(log, 'a'), r = spawnSync(cmd, args, { stdio: ['ignore', f, f], timeout: min * 60e3 }); closeSync(f); return r.status; };
const total = n => JSON.parse(readFileSync(`${dir}/${n}/meta.json`)).total, have = (n, p) => readdirSync(`${dir}/${n}`).filter(f => f.startsWith(p)).length;
if (mode === 'cyc') {
  const todo = shots.filter(n => !existsSync(`${dir}/${n}/done`)); // descriptions first: they need the browser's renderer only once
  const nd = todo.filter(n => !existsSync(`${dir}/${n}/meta.json`)); for (let i = 0; i < nd.length; i += 4) { const g = nd.slice(i, i + 4), a = Date.now(); for (let t = 0; t < 3; t++) if (run(`${out}/describe.log`, process.execPath, [here + 'render.mjs', g.join(), '--size', size, '--describe', '--cycdir', dir], 40) === 0) break; say(`described ${g} ${Math.round((Date.now() - a) / 1000)} s`); }
  const me = opt('name', 'main'), claim = n => `${dir}/${n}/claim`, fin = n => existsSync(`${dir}/${n}/done`), who = n => existsSync(claim(n)) ? readFileSync(claim(n), 'utf8') : ''; // other computers may hold shots: farm.mjs
  if (opt('part', '')) { // only some frames of one shot, side by side with other computers: farm.mjs --part
    const n = todo[0], [f, t] = opt('part', '').split('-'), a = Date.now(), N = total(n), left = () => Array.from({ length: Math.min(+t, N) - f + 1 }, (_, i) => +f + i).filter(i => !existsSync(`${dir}/${n}/f_${String(i).padStart(4, '0')}.exr`)).length;
    for (let k = 0; k < 4 && left(); k++) run(`${out}/${n}_${f}.cyc.log`, BLENDER, ['-b', BLEND, '-P', here + 'cyc.py', '--', `${dir}/${n}`, '--spp', String(Math.round(+opt('spp', 96) * (SPP[n] || 1))), '--thr', opt('thr', '.015'), '--from', f, '--to', t], 180);
    if (have(n, 'f_') >= N) writeFileSync(`${dir}/${n}/done`, 'parts'); say(`${n} ${f}-${t} ${left() ? 'FAILED' : 'path traced'} ${Math.round((Date.now() - a) / 1000)} s`); process.exit(left() ? 1 : 0); }
  while (todo.some(n => !fin(n))) {
    const n = todo.find(n => !fin(n) && ['', me].includes(who(n))); if (!n) { await sleep(10000); continue; } writeFileSync(claim(n), me);
    const a = Date.now(), N = total(n); let ok = false; for (let t = 0; t < 4 && !ok; t++) { const s = run(`${out}/${n}.cyc.log`, BLENDER, ['-b', BLEND, '-P', here + 'cyc.py', '--', `${dir}/${n}`, '--spp', String(Math.round(+opt('spp', 96) * (SPP[n] || 1))), '--thr', opt('thr', '.015')], 180); ok = have(n, 'f_') >= N; if (!ok) { say(`${n} try ${t + 1} ended with ${s}, ${have(n, 'f_')} of ${N} frames`); await sleep(5000); } } if (ok) writeFileSync(`${dir}/${n}/done`, me); else todo.splice(todo.indexOf(n), 1); say(`${n} ${ok ? 'path traced' : 'FAILED'} ${N} frames ${Math.round((Date.now() - a) / 1000)} s`); }
  say('CYCALL');
} else {
  const me = opt('name', 'comp'), lock = n => `${out}/${n}.comp`, mine = n => !existsSync(lock(n)) || readFileSync(lock(n), 'utf8') === me, left = new Set(shots); // several of these may run side by side with different names
  while ([...left].some(n => !existsSync(`${out}/${n}.ok`))) {
    const n = [...left].find(n => !existsSync(`${out}/${n}.ok`) && existsSync(`${dir}/${n}/done`) && mine(n)); if (!n) { await sleep(5000); continue; } try { writeFileSync(lock(n), me, { flag: 'wx' }); } catch { if (readFileSync(lock(n), 'utf8') !== me) continue; } // 'wx': only one of two workers asking at the same moment gets the shot
    const a = Date.now(); let ok = false; for (let t = 0; t < 5 && !ok; t++) { ok = run(`${out}/${n}.log`, process.execPath, [here + 'render.mjs', n, '--size', size, '--sub', String(SUB[n] || opt('sub', 10)), '--chunk', '48', '--cyc', '--cycdir', dir, '--out', out], 60) === 0; if (!ok) { say(`${n} try ${t + 1} failed`); await sleep(5000); } } if (ok) writeFileSync(`${out}/${n}.ok`, ''); else left.delete(n); say(`${n} ${ok ? 'composed' : 'FAILED'} ${Math.round((Date.now() - a) / 1000)} s`); }
  say('COMPALL');
}
