# stills.py - renders the stills of the master with Cycles on the graphics card, without the Baku session:
# blender -b --enable-autoexec Starship_V3_Pad2.blend -P src/stills.py -- OUTDIR [--only 01,02] [--scale 100] [--spp 256]
import bpy, sys, os, time
A = sys.argv[sys.argv.index('--') + 1:]; out = A[0]; opt = lambda k, d: type(d)(A[A.index('--' + k) + 1]) if '--' + k in A else d; only = [x for x in opt('only', '').split(',') if x]
PAD, SIDE, ENG = '1 Launch pad', '2 Stages side by side', '3 Raptor 3 studio'; N = {}; UP = dict(lift=9.5, qd_retract=45.)
L = [('01_stacked_portrait', PAD, 'CAM_Portrait', 2400, 3000, N), ('02_stacked_wide', PAD, 'CAM_Hero', 3000, 1875, N), ('03_press_site_match', PAD, 'CAM_Press', 3000, 2001, N), ('04_aerial', PAD, 'CAM_Aerial', 2700, 1800, N), ('05_launch_mount', PAD, 'CAM_Mount', 2560, 1600, N), ('06_flame_trench', PAD, 'CAM_Trench', 2560, 1600, N), ('07_mount_deck', PAD, 'CAM_Deck', 2560, 1600, N), ('08_chopsticks', PAD, 'CAM_Arms', 2560, 1600, N), ('09_ship_quick_disconnect', PAD, 'CAM_QD', 2560, 1600, N), ('10_heat_shield_and_hot_stage', PAD, 'CAM_Gap', 2560, 1600, N), ('15_booster_quick_disconnects', PAD, 'CAM_Hoods', 2560, 1600, N),
  ('11_separated_in_chopsticks', PAD, 'CAM_Lifted', 2560, 1600, UP), ('12_hot_stage_truss', PAD, 'CAM_Truss', 2560, 1600, UP), ('13_ship_from_booster_top', PAD, 'CAM_ShipBay', 2560, 1600, UP), ('14_leeward_qd_swung', PAD, 'CAM_Lee', 2560, 1600, UP), ('16_ship_lifted_wide', PAD, 'CAM_Press', 3000, 2001, UP),
  ('20_stages_side_by_side', SIDE, 'CAM_Stages', 3000, 1875, N), ('21_booster_33_engines', SIDE, 'CAM_Booster_33', 2560, 1600, dict(hide='Booster_Stand')), ('22_booster_on_stand', SIDE, 'CAM_BoosterEngines', 2560, 1600, N), ('23_booster_aft', SIDE, 'CAM_Booster_Aft', 2560, 1600, N), ('24_grid_fins', SIDE, 'CAM_Booster_Fins', 2560, 1600, N), ('25_booster_hot_stage', SIDE, 'CAM_Booster_HotStage', 2560, 1600, N), ('26_ship_engine_bay', SIDE, 'CAM_ShipEnginesClose', 2560, 1600, N), ('27_ship_nose_leeward', SIDE, 'CAM_Ship_Nose', 2560, 1600, N), ('28_ship_nose_windward', SIDE, 'CAM_Ship_NoseWindward', 2560, 1600, N), ('29_catch_pin', SIDE, 'CAM_Ship_CatchPin', 2560, 1600, N), ('30_ship_aft_leeward', SIDE, 'CAM_Ship_AftLeeward', 2560, 1600, N), ('31_flap_edge', SIDE, 'CAM_Ship_FlapEdge', 2560, 1600, N), ('32_rcs_thrusters', SIDE, 'CAM_Ship_RCS', 2560, 1600, N), ('33_ship_qd_panel', SIDE, 'CAM_Ship_QD', 2560, 1600, N), ('34_flap_inner_side', SIDE, 'CAM_Ship_FlapInner', 2560, 1600, N), ('35_ship_solo', SIDE, 'CAM_ShipSolo', 2000, 2500, N), ('36_booster_solo', SIDE, 'CAM_BoosterSolo', 2000, 2500, N),
  ('37_booster_without_engines', SIDE, 'CAM_Booster_Thrust', 2560, 1600, dict(hide='Booster_Stand,Booster_EngineFit,Booster_Engines')),
  ('40_raptor3_pair', ENG, 'CAM_Engines', 2560, 1600, N), ('41_raptor3_sea_level', ENG, 'CAM_RaptorSL', 2000, 2500, N), ('42_raptor3_powerhead', ENG, 'CAM_Powerhead', 2560, 1600, N), ('43_raptor3_vacuum', ENG, 'CAM_RaptorVac', 2000, 2500, N)]
if '--cpu' not in A:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
C = bpy.data.objects['STARSHIP_CONTROL']
def hide(pre, v):
    for o in bpy.data.objects:
        if any(o.name.startswith(x) for x in pre.split(',')):
            for q in (o, *o.children_recursive): q.hide_render = v
for n, sc, cam, w, h, st in L:
    if only and n[:2] not in only or not only and os.path.exists(f'{out}/{n}.png') and '--force' not in A: continue
    if cam not in bpy.data.objects: print('STILL no camera', cam); continue
    s = bpy.data.scenes[sc]; r = s.render; r.engine = 'CYCLES'; s.cycles.device = 'CPU' if '--cpu' in A else 'GPU'; s.cycles.samples = opt('spp', 256); s.cycles.adaptive_threshold = .008; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, opt('scale', 100); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '8'; r.filepath = f'{out}/{n}.png'
    for k in ('lift', 'arms_open', 'qd_retract'): C[k] = float(st.get(k, 0))
    C.update_tag(); C.location = C.location; bpy.context.window.scene = s; s.frame_set(s.frame_current); bpy.context.view_layer.update()
    if 'hide' in st: hide(st['hide'], True)
    s.camera = bpy.data.objects[cam]; t = time.time(); bpy.ops.render.render(write_still=True, scene=sc); print('STILL', n, round(time.time() - t, 1), 's', flush=True)
    if 'hide' in st: hide(st['hide'], False)
print('STILLSDONE')
