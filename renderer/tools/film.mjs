// Renders shots of the film from the scene to finished videos: node tools/film.mjs a1,b2,... --scene FOLDER [--only describe|learn|prep|draw] [--spp 64] [--calm 1.2] [--out shots]
// Runs in the folder of film.exe on the machine with the graphics card. The processor prepares several shots at once (describe, effects, export from Blender, programs of the materials) while the card draws the ones that are ready.
// The first run with a new model: --pick 0,50,100 --only learn collects the materials of all shots, so that the driver has to compile them only once.
// What exists is kept: SHOT.mp4 in the folder --out ends the work on a shot, single pictures are not drawn again, and a file SHOT.away leaves the shot to another machine. --pick 10,50 (percent) draws a few pictures of each shot, --frames 40-60 a stretch; both leave the pictures in OUT/SHOT and make no video.
import { spawn } from 'node:child_process'; import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync, rmSync, readdirSync, renameSync, statSync } from 'node:fs'; import { join, resolve } from 'node:path'; import { createHash } from 'node:crypto'; import os from 'node:os';
const A = process.argv.slice(2), opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; }, has = k => A.includes('--' + k);
const SHOTS = A[0].split(','), HERE = process.cwd(), SCENE = resolve(opt('scene', 'scene')), OUT = resolve(opt('out', 'shots')), JOBS = resolve(opt('jobs', 'jobs')), CYC = join(SCENE, 'flight/out/cyc'), WIN = process.platform === 'win32', EXE = WIN ? '.exe' : '';
const BLENDER = process.env.BLENDER || (WIN ? 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' : 'blender'), PART = +opt('part', 400), SIDE = 4, WAIT = +opt('wait', 6), ONLY = opt('only', '');
// polished steel close up wants every look at a pattern for itself
const CLOSE = opt('close', 'a1,a2,a3,a4,a5,d0').split(',');
// polished steel in the dark of space shows every trace of noise
const CALMER = opt('calmer', 'f1,f2,f3,g1,g2,g3,h1').split(','), draw = s => ({ spp: +opt('spp', 64), calm: 1.2, ...(CLOSE.includes(s) ? { hold: 1, step: 8, more: 0.06, most: 512 } : CALMER.includes(s) ? { hold: 4, step: 16, more: 0.02, most: 1024, calm: 15 } : { hold: 4, step: 16, more: 0.06, most: 512 }), ...(opt('more') ? { more: +opt('more') } : {}), ...(opt('most') ? { most: +opt('most') } : {}), ...(opt('calm') ? { calm: +opt('calm') } : {}) });
const T0 = Date.now(), log = (...x) => { const l = `${((Date.now() - T0) / 1000).toFixed(0).padStart(5)} s  ${x.join(' ')}`; console.log(l); };
for (const d of [OUT, JOBS, 'gen/call', 'gen/mat']) mkdirSync(d, { recursive: true });
const run = (cmd, args, o = {}) => new Promise((good, bad) => {
  const p = spawn(cmd, args, { cwd: o.cwd || HERE, env: { ...process.env, CYC: join(SCENE, 'flight/cyc.py'), ...o.env }, windowsHide: true }); let t = ''; const add = b => { t += b; if (o.each) o.each(String(b)); };
  p.stdout.on('data', add); p.stderr.on('data', add); p.on('error', bad); p.on('close', c => c && !o.weak ? bad(new Error(`${cmd} ${args.slice(0, 4).join(' ')}: ${c}\n${t.slice(-1500)}`)) : good(t));
});
/* as many at a time as `n` */
const gate = n => { let free = n; const q = []; return async f => { if (free > 0) free--; else await new Promise(k => q.push(k)); try { return await f(); } finally { const k = q.shift(); if (k) k(); else free++; } }; };
const describing = gate(+opt('describe', 3)), preparing = gate(+opt('workers', 3)), glsl = gate(+opt('glsl', Math.max(4, os.cpus().length - 6))), video = gate(2);
/* The card draws the shots in turn. A second one joins only while there is room for it: what does not fit into the memory of the card makes everything on it many times slower. */
let drawing = 0, began = 0, line = Promise.resolve(); const nap = ms => new Promise(k => setTimeout(k, ms)), CARD = +opt('card', 2), ROOM = +opt('room', 6500), NEED = +opt('need', 5500);
const spare = () => run('nvidia-smi', ['--query-gpu=memory.free', '--format=csv,noheader,nounits']).then(t => parseInt(t), () => Infinity);
const card = async f => { const turn = line.then(async () => { while (drawing && !(drawing < CARD && Date.now() - began > 45000 && await spare() > ROOM)) await nap(3000); drawing++; began = Date.now(); }); line = turn; await turn; try { return await f(); } finally { drawing--; } };
const meta = s => JSON.parse(readFileSync(join(CYC, s, 'meta.json')));
async function describe(s) {
  if (existsSync(join(CYC, s, 'meta.json'))) return;
  const t = Date.now(), r = await run('node', ['render.mjs', s, '--size', '1920x1080', '--describe', '--cycdir', CYC], { cwd: join(SCENE, 'flight') }); if (!existsSync(join(CYC, s, 'meta.json'))) throw new Error(`${s} not described: ${r.slice(-800)}`);
  log(s, 'described', ((Date.now() - t) / 1000).toFixed(0), 's');
}
/* programs for a set of materials: shade/ translates them, glslang and spirv-val make and check them; the same source is never made twice */
const SOURCES = ['gl', 'rnd', 'bsdf', 'scene', 'pattern', 'media', 'air', 'fire', 'steam', 'glow', 'film', 'draw', 'drops', 'net', 'calm', 'path'].map(n => `core/${n}.blood`), made = new Map(), sum = b => createHash('sha1').update(b).digest('hex').slice(0, 10);
const once = (k, f) => { if (!made.has(k)) made.set(k, f()); return made.get(k); };
const CORE = sum(SOURCES.map(f => readFileSync(f)).join('\n'));
async function spv(src) {
  const o = src.replace(/\.r\w+$/, '.spv'), k = src.replace(/\.r\w+$/, '.src'), text = readFileSync(src); if (existsSync(o) && existsSync(k) && readFileSync(k).equals(text)) return;
  await glsl(async () => { await run('glslang' + EXE, ['--quiet', '-V', '-g0', '--target-env', 'vulkan1.3', '-o', o, src]); await run('spirv-val' + EXE, ['--target-env', 'vulkan1.3', '--scalar-block-layout', o]); }); writeFileSync(k, text);
}
/* All shots use one program with the materials of all of them, because the driver needs a minute or more for every new one. gen/pool.json keeps the materials that came up so far, in their order. */
const POOL = 'gen/pool.json', pool = existsSync(POOL) ? JSON.parse(readFileSync(POOL)) : { order: [], code: {}, holes: {} }, one = gate(1);
function learn(file) {
  const text = String(readFileSync(file)), own = text.match(/^\/\/ programs: (.*)$/m)[1].trim().split(/\s+/), body = text.slice(text.indexOf('namespace sh') + 12), parts = body.split(/^(?=(?:pub )?fn |\/\/)/m); let more = false;
  for (const m of own) if (!pool.code[m]) { pool.code[m] = parts.filter(p => new RegExp(`^(pub )?fn ${m}(_\\w+)?\\(`).test(p)).join(''); pool.order.push(m); more = true; }
  for (const [, f, h] of text.matchAll(/^ {4}if ((?:fam == \d+(?: \|\| )?)+) \{ return (holes\d+)\(c, at\) \}$/gm)) for (const k of f.match(/\d+/g)) { const m = own[k - 1]; if (!pool.holes[m]) { pool.holes[m] = parts.find(p => p.startsWith(`fn ${h}(`)).replace(h, `holes_${m}`); more = true; } }
  if (more) writeFileSync(POOL, JSON.stringify(pool)); return own;
}
const union = () => `namespace sh\n\n${pool.order.map(m => pool.code[m]).join('')}${Object.values(pool.holes).join('')}/// How solid a surface is, for those with holes.\npub fn solid_up(fam: u32, c: Ctx, at: u32) -> f32 {\n${Object.keys(pool.holes).map(m => `    if fam == ${pool.order.indexOf(m) + 1} { return holes_${m}(c, at) }\n`).join('')}    1.0\n}\n`;
const programs = file => { const own = learn(file); writeFileSync(file.replace(/\.blood$/, '.own'), own.join('\n') + '\n'); return one(async () => {
  const text = union(), n = 'm_' + sum(text + CORE); if (existsSync(`gen/${n}.done`)) return n; const t = Date.now(), f = `gen/mat/${n}.blood`, list = [...pool.order]; writeFileSync(f, text);
  await Promise.all([['render', ''], ['bake', '_bake']].map(async ([e, x]) => { await run('gen/shade' + EXE, ['rgen', `gen/${n}${x}.rgen`, e, ...SOURCES, f]); await spv(`gen/${n}${x}.rgen`); }));
  await Promise.all(list.map(c => once('call ' + c, () => glsl(() => run('gen/shade' + EXE, ['call', `gen/call/${c}.rcall`, c, ...SOURCES, f])).then(() => spv(`gen/call/${c}.rcall`)))));
  writeFileSync(`gen/${n}.list`, list.join('\n') + '\n'); writeFileSync(`gen/${n}.done`, ''); log('programs', n, list.length, 'materials', ((Date.now() - t) / 1000).toFixed(0), 's'); return n; }); };
/* `list`: numbers of pictures; the first `lead` and the last `tail` only steady the others */
async function prepare(s, j) {
  const t = Date.now(), n = join(JOBS, j.name), only = j.list.join(','), env = existsSync(join(CYC, s, `env_${String(j.list[0]).padStart(4, '0')}.hdr`)) ? [] : ['--env', n + '.env']; j.star = n;
  if (!existsSync(n + '.ready')) {
    const m = ONLY === 'learn' ? '' : await run('node', ['tools/media.mjs', join(SCENE, 'flight'), s, '--only', only, '--dst', n + '.air', ...env]); if (/failed/.test(m)) throw new Error(m.slice(-1500)); const t1 = Date.now();
    const b = await run(BLENDER, ['-b', join(SCENE, 'blend/build/film.blend'), '-P', 'tools/export_film.py', '--', join(CYC, s), '--only', only, '--force', '--dst', n], { weak: true }); if (!existsSync(n + '.star') || /Traceback/.test(b)) throw new Error(`${j.name}: ${b.slice(-2500)}`);
    if (ONLY === 'learn') { learn(n + '.blood'); clear(n); log(j.name, 'learnt', pool.order.length, 'materials'); return; }
    writeFileSync(n + '.ready', ''); log(j.name, 'ready', j.list.length, 'pictures, effects', ((t1 - t) / 1000).toFixed(0), 's, scene', ((Date.now() - t1) / 1000).toFixed(0), 's,', (statSync(n + '.star').size / 1048576).toFixed(0), 'MB');
  }
  j.prog = await programs(n + '.blood');
}
const clear = n => { for (const x of ['.star', '.air', '.blood', '.own', '.ready', '.ice', '.env']) rmSync(n + x, { recursive: true, force: true }); };
/* how many pictures of a job are there already, from its first one on */
function there(dir, j) {
  if (j.alone) return 0; const own = j.list.slice(j.lead, j.list.length - j.tail), t = statSync(j.star + '.ready').mtimeMs, size = f => { try { const x = statSync(join(dir, `f_${10000 + f}.pam`)); return x.mtimeMs > t ? x.size : 0; } catch { return 0; } };
  const all = size(own[0]); let k = 0; while (k < own.length && all && size(own[k]) === all) k++; return k;
}
async function film(s, j) {
  const q = draw(s), dir = join(OUT, s), t = Date.now(), n = j.list.length - j.lead - j.tail; mkdirSync(dir, { recursive: true }); const book = join(dir, j.name + '.log'), had = there(dir, j); if (!had) writeFileSync(book, '');
  // when the card gives up, because other programs keep it busy for too long, the shot goes on where it stopped
  for (let k = had, go = 1, o = ''; k < n; go++) {
    if (go > 6) throw new Error(`${j.name}: ${o.slice(-1500)}`); if (go > 1) { log(j.name, 'stopped after', k, 'pictures:', o.trim().split('\n').pop()); await nap(20000); for (let i = 0; i < 90 && await spare() < NEED; i++) await nap(10000); }
    const from = Math.max(0, j.lead + k - SIDE);
    o = await run(join(HERE, 'film' + EXE), [j.star + '.star', `gen/${j.prog}`, dir, 'f', '1920', '1080', String(q.spp), '0', 'pfm=0', 'depth=12', 'split=1', `step=${q.step}`, `hold=${q.hold}`, 'limit=3', 'blur=0.5', 'rounds=32', 'net=net.bin', `calm=${j.alone ? 0 : q.calm}`, `more=${q.more}`, `most=${q.most}`, `far=${opt('far', 12)}`, `from=${from}`, `lead=${j.lead + k - from}`, `tail=${j.tail}`, `air=${j.star}.air`, `own=${j.star}.own`, `data=${join(SCENE, 'flight')}`], { weak: true, each: b => appendFileSync(book, b) });
    if (j.alone) { if (!existsSync(join(dir, `f_${10000 + j.list.at(-1)}.pam`))) throw new Error(`${j.name}: ${o.slice(-1500)}`); break; }
    const now = there(dir, j); if (now > k) go = 1; k = now;
  }
  log(j.name, 'drawn', n - had, 'pictures', ((Date.now() - t) / 1000).toFixed(0), 's,', ((Date.now() - t) / 1000 / Math.max(1, n - had)).toFixed(2), 's each'); if (!has('keep')) clear(j.star);
}
const PICK = opt('pick'), SPAN = opt('frames');
const away = s => !PICK && !SPAN && ['.mp4', '.away'].some(x => existsSync(join(OUT, s + x)));
async function shot(s) {
  if (!PICK && !SPAN && existsSync(join(OUT, s + '.mp4'))) return; await describing(() => describe(s)); if (ONLY === 'describe') return;
  const total = Object.keys(meta(s).frames).length, jobs = [];
  if (PICK) for (const p of [PICK.split(',')]) { const list = [...new Set(p.map(x => Math.min(total, Math.max(1, Math.round(+x / 100 * total)))))]; jobs.push({ name: `${s}_pick`, list, lead: 0, tail: 0, alone: true }); }
  else { const [a, b] = SPAN ? SPAN.split('-').map(Number) : [1, total]; for (let i = a; i <= b; i += PART) { const e = Math.min(b, i + PART - 1), l = Math.max(1, i - SIDE), r = Math.min(total, e + SIDE); jobs.push({ name: `${s}_${i}`, list: Array.from({ length: r - l + 1 }, (_, k) => l + k), lead: i - l, tail: r - e }); if (e === b) break; } }
  await Promise.all(jobs.map(async j => { await preparing(() => prepare(s, j)); if (!ONLY || ONLY === 'draw') await card(async () => away(s) || film(s, j)); })); if (ONLY || PICK || SPAN || away(s)) return;
  const dir = join(OUT, s), n = readdirSync(dir).filter(f => f.endsWith('.pam')).length; if (n !== total) throw new Error(`${s}: ${n} of ${total} pictures`);
  await video(() => run('ffmpeg', ['-y', '-v', 'error', '-framerate', '24', '-start_number', '10001', '-i', join(dir, 'f_%05d.pam'), '-vf', 'format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-movflags', '+faststart', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', join(OUT, s + '.part.mp4')])); renameSync(join(OUT, s + '.part.mp4'), join(OUT, s + '.mp4'));
  if (!has('keep')) for (const f of readdirSync(dir)) if (f.endsWith('.pam')) rmSync(join(dir, f)); log(s, 'done');
}
const r = await Promise.allSettled(SHOTS.map(shot)); r.forEach((x, i) => { if (x.status === 'rejected') log(SHOTS[i], 'FAILED', x.reason.stack || x.reason); }); log('finished', r.filter(x => x.status === 'fulfilled').length, 'of', SHOTS.length); process.exit(r.some(x => x.status === 'rejected') ? 1 : 0);
