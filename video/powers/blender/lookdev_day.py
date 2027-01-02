"""Look-dev for the daylight style. usage: python lookdev_day.py <out_prefix>"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from rig import make_character, apply_pose, show_face
import look

out = sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
look.setup_render(sc, 720, 1280, 8)
look.world_sky(sc, True); look.sun(sc, True)
look.box((300, 300, .2), (0, 0, -.1), look.mat_grass(), 0)
look.road(160, 6)
for i, x in enumerate(range(-40, 41, 11)):
    look.house(x, 17, 0, wall=('brick' if i % 3 == 1 else 'siding'), roof=('#5b6270', '#7a3b30', '#3d5a80')[i % 3], name=f'h{i}')
    look.tree(x + 5.5, 14.5, 1.0 + .2 * (i % 2), f'tr{i}')
for x in (-14, 0, 14):
    look.street_lamp(x, 11.2, math.pi, f'lamp{x}')
atlas = os.path.join(HERE, 'face_atlas.png')
mayor = make_character('Mayor', atlas, skin='#f2f2f2', shirt='#4a5878', pants='#4a5878', shoes='#2a2a2a', scale=.5)
look.dress(mayor, 'Mayor', ['tophat:#5b3d9e', 'mustache', 'suit:#4a5878', 'sash', 'medal'])
kid = make_character('Kid', atlas, skin='#f5c99b', shirt='#1d1d1f', pants='#2a2a33', shoes='#eeeeee', scale=.45)
look.dress(kid, 'Kid', ['hair_messy:#15151a', 'apron', 'nametag'])
girl = make_character('Girl', atlas, skin='#f5c99b', shirt='#8fa3c2', pants='#3a3f4a', scale=.46)
look.dress(girl, 'Girl', ['hair_part:#c8672b'])

bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt
# fill light that follows the camera so faces never go dark
bpy.ops.object.light_add(type='AREA'); fill = bpy.context.object; fill.data.energy = 60; fill.data.size = 4
fc = fill.constraints.new('TRACK_TO'); fc.target = tgt

def shoot(name, cam_pos, target, lens, focus):
    cam.location = cam_pos; tgt.location = target; cam.data.lens = lens
    fill.location = (cam_pos[0] - 1.5, cam_pos[1], cam_pos[2] + 1.5)
    look.dof(cam, focus, 2.0)
    sc.render.filepath = f'{out}_{name}.png'; bpy.ops.render.render(write_still=True)

# shot 1: mayor close-up, arms up, shocked ("You woke it up!")
for ch in (kid, girl): ch['root'].location = (0, 0, -100)
mayor['root'].location = (0, 2.5, .22); mayor['root'].rotation_euler = (0, 0, math.radians(-12))
apply_pose(mayor, 'stand', aL=-2.2, aR=-2.2, aLy=1.0, aRy=-1.0); show_face(mayor, 'talk')
shoot('mayor', (.5, -.6, 2.5), (0, 2.5, 2.35), 35, mayor['head'])
# shot 2: two-shot talking
mayor['root'].location = (.8, 2.5, .22); mayor['root'].rotation_euler = (0, 0, math.radians(35))
apply_pose(mayor, 'stand', aL=-1.4, aR=-.2); show_face(mayor, 'happy')
girl['root'].location = (-.8, 2.5, .22); girl['root'].rotation_euler = (0, 0, math.radians(-35))
apply_pose(girl, 'stand', aR=-1.2); show_face(girl, 'worried')
shoot('twoshot', (0, -1.6, 2.0), (0, 2.5, 1.7), 35, girl['head'])
# shot 3: kid waving, medium close-up
mayor['root'].location = girl['root'].location = (0, 0, -100)
kid['root'].location = (0, 2.5, .22); kid['root'].rotation_euler = (0, 0, 0)
apply_pose(kid, 'wave'); show_face(kid, 'grin')
shoot('kid', (.3, -.4, 1.85), (0, 2.5, 1.75), 40, kid['head'])
kid['root'].location = (-2, 4, .22); apply_pose(kid, 'stand'); show_face(kid, 'happy')
girl['root'].location = (0, 4.3, .22); girl['root'].rotation_euler = (0, 0, 0); show_face(girl, 'happy'); apply_pose(girl, 'stand')
mayor['root'].location = (2, 4, .22); mayor['root'].rotation_euler = (0, 0, 0); show_face(mayor, 'happy'); apply_pose(mayor, 'stand')
shoot('wide', (3, -9, 2.2), (0, 6, 3.0), 24, girl['head'])
print('DONE')
