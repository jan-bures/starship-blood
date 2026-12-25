# Times the original film scene in Cycles (all materials, motion blur, film settings). Renders into memory only, touches no file of the film.
# blender -b film.blend -P film_time.py -- SHOTDIR --from 49 --to 52 --force        (environment: CYC = path of flight/cyc.py)
import os, time
src = open(os.environ['CYC']).read(); exec(compile(src[:src.index('t0 = time.time()\nfor k, i in')], 'cyc', 'exec'))
S.render.filepath = os.path.join(os.environ['TEMP'], 'film_time.exr')
for i in todo:
    env(i); t0 = time.time(); S.frame_set(i); t1 = time.time(); bpy.ops.render.render(write_still=False); print('BENCH film', meta['name'], i, 'scene %.0f ms, render %.0f ms' % ((t1 - t0) * 1000, (time.time() - t1) * 1000), S.cycles.samples, 'samples', flush=True)
