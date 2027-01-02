"""Look-dev still: two rigged characters, warm light, small town. Run with the bpy venv:
python test_scene.py <atlas.png> <out.png>
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from rig import make_character, set_face, key_pose, _mat, hex2rgb, _box

atlas, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
random.seed(4)

# world: warm sky gradient
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
sky = nt.nodes.new('ShaderNodeTexSky')
if hasattr(sky, 'sky_type'):
    try: sky.sky_type = 'MULTIPLE_SCATTERING'
    except TypeError: pass
try:
    sky.sun_elevation = math.radians(12); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = .35

# ground + road
bpy.ops.mesh.primitive_plane_add(size=200); g = bpy.context.object; g.data.materials.append(_mat('grass', hex2rgb('#4f9a3e'), .9))
_box('road', (6, 200, .05), (0, 0, .02), _mat('road', hex2rgb('#5b5d66'), .8), None, .02)
# houses
def house(x, y, wall, roof):
    _box(f'h{x}{y}', (6, 6, 5), (x, y, 2.5), _mat('w' + wall, hex2rgb(wall)), None, .15)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=5, depth=3, location=(x, y, 6.5), rotation=(0, 0, math.pi / 4))
    r = bpy.context.object; r.data.materials.append(_mat('r' + roof, hex2rgb(roof), .7))
    _box(f'd{x}{y}', (1.4, .2, 2.4), (x, y - 3.02, 1.2), _mat('door', hex2rgb('#6b3d22')), None, .05)
    for wx in (-1.8, 1.8):
        _box(f'win{x}{y}{wx}', (1.2, .2, 1.2), (x + wx, y - 3.02, 3.2), _mat('win', hex2rgb('#ffd98a'), .2, hex2rgb('#ffb347'), 3.0), None, .05)
for i, (x, y) in enumerate([(-9, 6), (9, 8), (-10, 18), (10, 20), (-9, 32), (9, 34)]):
    house(x, y, ['#f2e3c6', '#c9e2f2', '#f2c9c9', '#e0f2c9', '#f2d9a8', '#d9c9f2'][i], ['#b5402e', '#2e5cb5', '#7a3e1c', '#3e7a2e', '#8a2e5c', '#444'][i])
# trees
for i in range(14):
    x = random.choice([-1, 1]) * random.uniform(14, 24); y = random.uniform(-6, 45)
    _box(f'tr{i}', (.7, .7, 2.5), (x, y, 1.25), _mat('trunk', hex2rgb('#6b4a2e')), None, .1)
    _box(f'lf{i}', (3, 3, 2.6), (x, y, 3.6), _mat('leaf', hex2rgb('#2f7d3a'), .8), None, .5)

A = make_character('Kai', atlas, shirt='#2f6fe8', pants='#22283a', hair='#2a1c12', hair_style='short', scale=.5)
B = make_character('Rex', atlas, shirt='#d9342b', pants='#1c1c1c', hair='#e8c14a', hair_style='spiky', scale=.56)
A['root'].location = (-1.2, 0, 0); A['root'].rotation_euler.z = math.radians(-25)
B['root'].location = (1.4, 1.2, 0); B['root'].rotation_euler.z = math.radians(30)
set_face(A, 'worried', 1); set_face(B, 'smirk', 1)
key_pose(A, 1, 'stand', aL=.1, aR=.1); key_pose(B, 1, 'cast', aL=-.3)

# lights: warm key + per-character fill
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(-35))); s = bpy.context.object.data
s.energy = 4.0; s.color = (1, .78, .55); s.angle = math.radians(3)
for ch, loc in ((A, (-2.5, -3.5, 3)), (B, (3, -3, 3.4))):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object
    L.data.energy = 60; L.data.size = 2; L.data.color = (1, .9, .78)
    c = L.constraints.new('TRACK_TO'); c.target = ch['head']

bpy.ops.object.camera_add(location=(0.4, -7.5, 2.2)); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 35
c = cam.constraints.new('TRACK_TO'); t = bpy.data.objects.new('camt', None); sc.collection.objects.link(t); t.location = (0, .4, 1.5); c.target = t

sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'Medium High Contrast' if 'Medium High Contrast' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
sc.view_settings.exposure = -0.3
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out.replace('.png', '.blend'))
