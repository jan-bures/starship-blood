# Reference pictures of a film shot from Cycles: the film's own set-up without its shortcuts (no denoising, no limits on bright light, all caustics), sky visible.
# CYC=…/cyc.py blender -b film.blend -P ref_film.py -- SHOTDIR --only 49 --spp 1024 --force --dst OUTDIR/NAME [--film 1 keeps the film's settings and only times them]
import bpy, sys, os
src = open(os.environ['CYC']).read(); exec(compile(src[:src.index('t0 = time.time()\nfor k, i in')], 'cyc', 'exec'))
DST = opt('dst', '')
for o in bpy.data.objects: # the renderer leaves the sea away: the film draws it itself
    if o.type == 'MESH' and [m.name for m in o.data.materials if m] == ['SH_water']: o.hide_render = True
r.film_transparent = False
if not opt('film', 0): c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = c.diffuse_bounces = c.glossy_bounces = 12; c.sample_clamp_indirect = 0; c.blur_glossy = 0; c.caustics_reflective = c.caustics_refractive = True
def nodes_of(t): # with all groups inside
    for n in t.nodes:
        yield n
        if n.type == 'GROUP' and n.node_tree: yield from nodes_of(n.node_tree)
for m in bpy.data.materials:
    for n in nodes_of(m.node_tree) if m.node_tree and m.name in opt('smooth', '').split(',') else (): # --smooth SH_a,SH_b: without bumps
        if n.type == 'BUMP': n.mute = True
for m in bpy.data.materials:
    for n in nodes_of(m.node_tree) if m.node_tree and m.name in opt('dull', '').split(',') else (): # --dull SH_a: without the clear reflection
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Specular IOR Level'].default_value = 0
if opt('passes', 0): [(setattr(v_, 'use_pass_normal', True), [setattr(v_, 'use_pass_' + q_, True) for q_ in ('diffuse_color', 'diffuse_direct', 'glossy_direct', 'diffuse_indirect', 'glossy_indirect', 'glossy_color')]) for v_ in S.view_layers]; r.use_compositing = r.use_sequencer = False; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '32'
for i in todo:
    env(i); S.frame_set(i); r.filepath = '%s_%04d.exr' % (DST, i); t = time.time(); bpy.ops.render.render(write_still=True); print('BENCH', i, round(time.time() - t, 2), 's', flush=True)
    if opt('passes', 0): # normals and colours of the first hit beside it, to find out where two renderers differ
        import OpenImageIO as oiio, numpy as np
        a = oiio.ImageInput.open(r.filepath); names, ps, u = [], [], 0
        while a.seek_subimage(u, 0): sp = a.spec(); names += list(sp.channelnames); ps.append(a.read_image(u, 0, 0, sp.nchannels, 'float').reshape(sp.height, sp.width, sp.nchannels)); u += 1
        p = np.concatenate(ps, 2); h, w = p.shape[:2]; print('BENCH', names)
        for k, q in (('normal', 'Normal.X|Normal.Y|Normal.Z'), ('colour', 'Diffuse Color.R|Diffuse Color.G|Diffuse Color.B'), ('dd', 'Diffuse Direct.R|Diffuse Direct.G|Diffuse Direct.B'), ('di', 'Diffuse Indirect.R|Diffuse Indirect.G|Diffuse Indirect.B'), ('gd', 'Glossy Direct.R|Glossy Direct.G|Glossy Direct.B'), ('gi', 'Glossy Indirect.R|Glossy Indirect.G|Glossy Indirect.B'), ('gc', 'Glossy Color.R|Glossy Color.G|Glossy Color.B'), ('light', 'Combined.R|Combined.G|Combined.B')):
            j = [next(i_ for i_, n_ in enumerate(names) if n_.endswith(c_)) for c_ in q.split('|')]
            with open('%s_%s_%04d.pfm' % (DST, k, i), 'wb') as f: f.write(b'PF\n%d %d\n-1.0\n' % (w, h) + p[::-1, :, j].astype('<f4').tobytes())
