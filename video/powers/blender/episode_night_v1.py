"""Episode 1: "In this town, nobody has turned off a light in 80 years."
Builds the whole world, then renders frames by setting every shot's state per frame from audio/words.json.

usage (bpy venv):  python episode.py <out_dir> <shard_k> <shard_n> [only_times_comma_separated]
"""
import sys, os, json, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
from rig import make_character, apply_pose, show_face, _mat, hex2rgb, _box

OUT = sys.argv[1]; K = int(sys.argv[2]); NS = int(sys.argv[3])
ONLY = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
FPS = 24
W = json.load(open(os.path.join(HERE, '..', 'audio', 'words.json')))
DUR = W['duration']
LINES = {l['id']: l for l in W['lines']}
ids = [l['id'] for l in W['lines']]
for i, lid in enumerate(ids):
    LINES[lid]['end'] = LINES[ids[i + 1]]['t0'] if i + 1 < len(ids) else DUR
LINES[ids[0]]['t0'] = 0.0
WORDS = W['words']
def wt(lid, n):
    """start time of the n-th word (0-based) of a line"""
    ws = [w for w in WORDS if w['line'] == lid]
    return ws[min(n, len(ws) - 1)]['start']
def wfind(lid, word, nth=0):
    ws = [w for w in WORDS if w['line'] == lid and w['word'].strip('.,?!').lower() == word.lower()]
    return ws[min(nth, len(ws) - 1)]['start']

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
ATLAS = os.path.join(HERE, 'face_atlas.png')

# ---------------------------------------------------------------- render settings
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 6
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'Standard'
looks = [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items]
sc.view_settings.look = 'Medium High Contrast' if 'Medium High Contrast' in looks else 'None'
sc.view_settings.exposure = 0.9
if hasattr(sc.eevee, 'use_shadows'): sc.eevee.use_shadows = True

try:
    ct = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
    ct.interface.new_socket('Image', in_out='INPUT', socket_type='NodeSocketColor')
    ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    nin = ct.nodes.new('NodeGroupInput'); nout = ct.nodes.new('NodeGroupOutput'); gl = ct.nodes.new('CompositorNodeGlare')
    for k, v in (('Type', 'Fog Glow'), ('Quality', 'Medium'), ('Threshold', 0.9), ('Strength', 0.6), ('Size', 0.6)):
        if k in gl.inputs:
            try: gl.inputs[k].default_value = v
            except Exception as e: print('glare input', k, e)
    ct.links.new(nin.outputs[0], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], nout.inputs[0])
    sc.compositing_node_group = ct; sc.render.use_compositing = True; print('GLARE on', [i.name for i in gl.inputs])
except Exception as e:
    print('GLARE skipped', e)

# ---------------------------------------------------------------- world (night sky + stars)
world = bpy.data.worlds.new('sky'); sc.world = world; world.use_nodes = True
nt = world.node_tree; N = nt.nodes; Lk = nt.links.new
bg = N['Background']; out = N['World Output']
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Generated'], sep.inputs[0])
grad = N.new('ShaderNodeValToRGB'); Lk(sep.outputs['Z'], grad.inputs['Fac'])
grad.color_ramp.elements[0].position = .45; grad.color_ramp.elements[0].color = (*hex2rgb('#2b2f66'), 1)
grad.color_ramp.elements[1].position = .75; grad.color_ramp.elements[1].color = (*hex2rgb('#080a1e'), 1)
vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 260; Lk(tc.outputs['Generated'], vor.inputs['Vector'])
lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .06; Lk(vor.outputs['Distance'], lt.inputs[0])
up = N.new('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = .52; Lk(sep.outputs['Z'], up.inputs[0])
m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; Lk(lt.outputs[0], m1.inputs[0]); Lk(up.outputs[0], m1.inputs[1])
starAmt = N.new('ShaderNodeValue'); starAmt.name = 'STARS'; starAmt.outputs[0].default_value = 0.0
m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; Lk(m1.outputs[0], m2.inputs[0]); Lk(starAmt.outputs[0], m2.inputs[1])
mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'ADD'
Lk(m2.outputs[0], mix.inputs['Factor']); Lk(grad.outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = (6, 6, 5, 1)
Lk(mix.outputs[2], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
def set_stars(v): N['STARS'].outputs[0].default_value = v
def set_sky(strength): bg.inputs['Strength'].default_value = strength

# ---------------------------------------------------------------- materials
M = {k: _mat('m_' + k, hex2rgb(v), r) for k, v, r in [
    ('grass', '#2f6b34', .95), ('road', '#3b3d45', .85), ('cobble', '#6e6a66', .8), ('pole', '#1e1f24', .4),
    ('hill', '#2b5e30', .95), ('wood', '#6b4226', .7), ('roof1', '#a63a2b', .7), ('roof2', '#2c4f8a', .7), ('roof3', '#5a3a22', .7),
    ('wall1', '#efe2c8', .8), ('wall2', '#cfe0ee', .8), ('wall3', '#f0cdc7', .8), ('wall4', '#dff0c8', .8), ('door', '#5b3220', .7),
    ('stone', '#9b958c', .85), ('white', '#f2f2f2', .6), ('black', '#0c0c10', .6), ('floor', '#8a6a48', .7), ('roomwall', '#6f7fb0', .9),
    ('desk', '#c08a52', .6), ('bed', '#d9534f', .8), ('sheet', '#f4efe6', .9), ('cake', '#f6c6d6', .6), ('wax', '#fff3c4', .5),
    ('truck', '#e0e0e0', .4), ('truck2', '#2c6fd6', .4), ('bush', '#24592b', .9), ('leaf', '#2a6e35', .85), ('trunk', '#5a3b24', .8)]}
def emat(name, color, strength):
    m = _mat('e_' + name, hex2rgb(color), .3, hex2rgb(color), strength); return m
def set_emit(m, s): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = s

def box(size, loc, mat, bevel=.08, rot=(0, 0, 0), name='b'):
    o = _box(name, size, loc, mat, None, bevel); o.rotation_euler = rot; return o
def cyl(r, h, loc, mat, v=16, name='c'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc); o = bpy.context.object; o.name = name
    o.data.materials.append(mat); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
def sphere(r, loc, mat, scale=(1, 1, 1), name='s'):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12); o = bpy.context.object; o.name = name
    o.scale = scale; o.data.materials.append(mat); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
def plight(loc, color='#ffc27a', energy=300, radius=.3, shadow=False, name='pl'):
    bpy.ops.object.light_add(type='POINT', location=loc); l = bpy.context.object; l.name = name
    l.data.energy = energy; l.data.color = hex2rgb(color); l.data.shadow_soft_size = radius; l.data.use_shadow = shadow; return l
def text(body, loc, size, mat, rot=(math.pi / 2, 0, 0), name='t'):
    bpy.ops.object.text_add(location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.data.body = body; o.data.size = size; o.data.extrude = .05; o.data.align_x = 'CENTER'; o.data.materials.append(mat); return o

# ---------------------------------------------------------------- town
ground = box((400, 400, .2), (0, 0, -.1), M['grass'], 0)
box((8, 90, .06), (0, -10, .03), M['road'], .02)                        # main street (along Y)
cyl(9, .08, (0, 0, .04), M['cobble'], 48, 'square')
hill = sphere(30, (0, 62, -8), M['hill'], (1.4, .8, .62), 'hill')

LAMPS = []   # each: dict(bulb_mat, light, pos)
def streetlamp(x, y, tall=4.2, big=1.0, light=True, name='lamp'):
    cyl(.12 * big, tall, (x, y, tall / 2), M['pole'], 8, name + '_pole')
    box((.9 * big, .9 * big, .25), (x, y, tall + .1), M['pole'], .05)
    bm = emat(f'{name}_{len(LAMPS)}', '#ffb85c', 5.0)
    b = sphere(.42 * big, (x, y, tall - .25), bm, (1, 1, 1.1), name + '_bulb')
    l = plight((x, y, tall - .6), color='#ffb25c', energy=520 * big, radius=.4, name=name + '_L') if light else None
    LAMPS.append(dict(mat=bm, light=l, pos=Vector((x, y, tall)), base=520 * big))
    return LAMPS[-1]
for y in range(-40, 30, 10):
    for x in (-5, 5):
        if abs(y) < 9 and abs(x) < 9: continue
        streetlamp(x, y + (2 if x > 0 else 0))
SQUARE_LAMP = streetlamp(0, 0, 5.2, 1.3, True, 'sqlamp')
BIG_LAMP = streetlamp(0, -47, 6.5, 1.8, True, 'biglamp')
# bench in the square
box((2.6, .7, .15), (0, -1.6, .6), M['wood'], .04, name='bench'); box((2.6, .15, .7), (0, -1.2, 1.0), M['wood'], .04)
for bx in (-1.1, 1.1): box((.15, .6, .6), (bx, -1.6, .3), M['pole'], .02)

HOUSES = []
def house(x, y, face_dir, wall, roof, name='house', w=7, d=6, h=5):
    """face_dir: +1 means front faces +X, -1 faces -X"""
    g = []
    g.append(box((d, w, h), (x, y, h / 2), M[wall], .12, name=name))
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=w * .75, depth=3, location=(x, y, h + 1.5), rotation=(0, 0, math.pi / 4))
    r = bpy.context.object; r.scale = (d / w, 1, 1); r.data.materials.append(M[roof]); g.append(r)
    fx = x + face_dir * (d / 2 + .02)
    box((.12, 1.4, 2.4), (fx, y, 1.2), M['door'], .04)
    wm = emat(f'{name}_win', '#ffcf7a', 6.0)
    wins = [box((.14, 1.3, 1.3), (fx, y + dy, 3.3), wm, .05) for dy in (-2.2, 2.2)]
    HOUSES.append(dict(x=x, y=y, dir=face_dir, winmat=wm, front=Vector((fx, y, 0))))
    return HOUSES[-1]
walls = ['wall1', 'wall2', 'wall3', 'wall4']; roofs = ['roof1', 'roof2', 'roof3']
for i, y in enumerate(range(-42, 26, 9)):
    if -10 < y < 12: continue
    if y not in (12, 21): house(-11, y, +1, walls[i % 4], roofs[i % 3], f'hw{i}')
    house(11, y + 3, -1, walls[(i + 2) % 4], roofs[(i + 1) % 3], f'he{i}')
MYHOUSE = house(-13, 12, +1, 'wall2', 'roof2', 'myhouse')
NEIGHBOR = house(-13, 1, +1, 'wall3', 'roof1', 'neighbor')
# town hall (north of square)
box((16, 8, 8), (0, 18, 4), M['stone'], .15, name='townhall')
box((5, 5, 7), (0, 18, 11), M['stone'], .15)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4, depth=4, location=(0, 18, 16.5), rotation=(0, 0, math.pi / 4)); bpy.context.object.data.materials.append(M['roof2'])
clock = cyl(1.4, .2, (0, 15.4, 11.5), emat('clock', '#fff2cc', 4), 32, 'clock'); clock.rotation_euler = (math.pi / 2, 0, 0)
text('TOWN HALL', (0, 13.9, 6.2), .9, M['white'], name='th_text')
# pizza shop (east side near square)
PIZ = Vector((12, -4, 0))
box((7, 8, 5), (PIZ.x, PIZ.y, 2.5), M['wall3'], .12, name='pizza')
box((7.4, 8.4, .5), (PIZ.x, PIZ.y, 5.2), M['roof1'], .1)
pizza_sign_mat = emat('pizzasign', '#ff5533', 8)
text('PIZZA', (PIZ.x - 3.55, PIZ.y, 4.0), 1.2, pizza_sign_mat, rot=(math.pi / 2, 0, -math.pi / 2), name='pz_text')
pizza_win = emat('pizzawin', '#ffd28a', 6)
box((.12, 4.5, 2.2), (PIZ.x - 3.52, PIZ.y, 1.9), pizza_win, .04)
pizza_light = plight((PIZ.x - 5, PIZ.y, 3), '#ffb070', 400, .5, False, 'pizzaL')
# light bulb factory (far east) with a giant bulb
box((14, 10, 9), (30, 10, 4.5), M['stone'], .1, name='factory')
fbulb = emat('factorybulb', '#fff2b0', 10); sphere(3, (30, 10, 12), fbulb, name='fbulb')
# trees + bushes
for i in range(40):
    x = random.choice([-1, 1]) * random.uniform(18, 60); y = random.uniform(-60, 40)
    box((.8, .8, 3), (x, y, 1.5), M['trunk'], .1); box((3.4, 3.4, 3), (x, y, 4.4), M['leaf'], .6)
for h in HOUSES:
    box((1.6, 2.4, 1.2), (h['front'].x + h['dir'] * 1.2, h['y'] + 3.2, .6), M['bush'], .5)
# moving truck
truck = [box((3, 6, 3.2), (-5.5, 8, 1.9), M['truck'], .2, name='truckbox'), box((3, 2.4, 2.4), (-5.5, 4, 1.5), M['truck2'], .2)]
for wy in (4.5, 9.5):
    for wx in (-7.1, -3.9): c = cyl(.6, .5, (wx, wy, .6), M['black'], 16); c.rotation_euler = (0, math.pi / 2, 0)

# ---------------------------------------------------------------- interior sets (far away)
def room(cx, wallmat, floormat, size=(10, 10, 5)):
    box((size[0], size[1], .2), (cx, 0, -.1), M[floormat], 0)
    box((size[0], .3, size[2]), (cx, size[1] / 2, size[2] / 2), M[wallmat], 0)
    box((.3, size[1], size[2]), (cx - size[0] / 2, 0, size[2] / 2), M[wallmat], 0)
    box((.3, size[1], size[2]), (cx + size[0] / 2, 0, size[2] / 2), M[wallmat], 0)
    box((size[0], size[1], .2), (cx, 0, size[2]), M[wallmat], 0)
# bedroom at x=200
BR = Vector((200, 0, 0))
room(BR.x, 'roomwall', 'floor')
box((2.4, 4, .6), (BR.x - 3, 2, .5), M['bed'], .15); box((2.3, 2.6, .25), (BR.x - 3, 1.3, .9), M['sheet'], .1); box((1.8, .8, .35), (BR.x - 3, 3.4, 1.0), M['white'], .15)
box((1, 1, 1.1), (BR.x - 1.2, 3.8, .55), M['wood'], .06)
bed_lamp_mat = emat('bedlamp', '#ffd58a', 10); sphere(.35, (BR.x - 1.2, 3.8, 1.5), bed_lamp_mat, (1, 1, 1.2), 'bedlamp')
bed_light = plight((BR.x - 1.2, 3.6, 2.2), '#ffc27a', 250, .4, True, 'bedL')
room_light = plight((BR.x, 0, 4.5), '#ffe0b0', 500, 1.5, True, 'roomL')
sw = box((.45, .08, .7), (BR.x + 1.5, 4.82, 1.9), M['black'], .03, name='switchhole')
_tape = _mat('tape', hex2rgb('#d62828'), .6)
for _a in (.7, -.7): box((.12, .1, 1.1), (BR.x + 1.5, 4.76, 1.9), _tape, .02, rot=(0, _a, 0))
win_br = emat('moonwin', '#8fb0ff', 1.5); box((2.2, .1, 2), (BR.x + 3, 4.85, 3), win_br, .05, name='brwindow')
moon_in = plight((BR.x + 3, 3.5, 3), '#7f9fff', 60, 1, True, 'moonL')
# classroom at x=300
CR = Vector((300, 0, 0))
room(CR.x, 'wall2', 'floor', (16, 12, 5))
box((6, .2, 2.6), (CR.x, 5.85, 2.6), M['bush'], .05, name='chalkboard')
DESKS = []
for ix in range(4):
    for iy in range(3):
        p = Vector((CR.x - 5 + ix * 3.2, -2.5 + iy * 2.6, 0)); box((1.6, 1, .12), (p.x, p.y, 1.1), M['desk'], .04)
        for lx in (-.7, .7): box((.1, .1, 1.1), (p.x + lx, p.y, .55), M['pole'], .02)
        DESKS.append(p)
class_light = plight((CR.x, -1, 3.9), '#fff0d0', 900, 3, True, 'classL')
# grandma's kitchen at x=400
GR = Vector((400, 0, 0))
room(GR.x, 'wall3', 'floor')
box((3, 2, 1.2), (GR.x, 1.5, .6), M['wood'], .06, name='table')
for i in range(6):   # the wax cake tower, melting
    cyl(1.0 - i * .1, .5, (GR.x + math.sin(i) * .08, 1.5, 1.45 + i * .45), M['wax'] if i else M['cake'], 24)
CANDLE_FLAMES = []
cmat = emat('flame', '#ffb347', 14)
for k in range(9):
    a = k / 9 * 6.28; x = GR.x + math.cos(a) * .35; y = 1.5 + math.sin(a) * .35
    cyl(.05, .35, (x, y, 4.2), M['wax'], 8); CANDLE_FLAMES.append(sphere(.08, (x, y, 4.45), cmat, (1, 1, 1.8)))
cake_light = plight((GR.x, 1.2, 5), '#ffb060', 400, .5, True, 'cakeL')
kitchen_light = plight((GR.x, -1, 4.6), '#ffe2b8', 900, 2, True, 'kitchenL')
text('SINCE 1946', (GR.x, 4.8, 3.4), .55, M['roof1'], name='since')
# pizza interior at x=500
PZ = Vector((500, 0, 0))
room(PZ.x, 'wall3', 'cobble', (10, 8, 5))
box((5, 1.2, 1.2), (PZ.x, 1.5, .6), M['wood'], .05, name='counter')
cyl(.8, .06, (PZ.x - 1, 1.5, 1.25), M['roof1'], 24); cyl(.8, .06, (PZ.x + 1.2, 1.5, 1.25), _mat('cheese', hex2rgb('#f2c14e')), 24)
oven = box((2.4, 1.2, 2.2), (PZ.x + 2.5, 3.2, 1.1), M['stone'], .1)
oven_mat = emat('oven', '#ff7a2a', 6); box((1.4, .1, .8), (PZ.x + 2.5, 2.58, 1.1), oven_mat, .04)
pz_light = plight((PZ.x, 0, 4.4), '#ffd6a0', 600, 1.2, True, 'pzL')
shadow_wall = box((6, .2, 3.5), (PZ.x - 1, 3.6, 1.75), _mat('shadowmat', (0.0, 0.0, 0.0), 1.0), .05, name='shadowwall')  # sliding shadow

# ---------------------------------------------------------------- characters
def C(name, **kw): return make_character(name, ATLAS, **kw)
ME = C('Me', shirt='#1fb58f', pants='#2b3350', hair='#2a1c12', hair_style='short', hood='#159070', scale=.45)
MOM = C('Mom', shirt='#c2509c', pants='#333a55', hair='#5a3520', hair_style='long', scale=.5)
BABY = C('Baby', shirt='#9fd3ff', pants='#9fd3ff', hair=None, scale=.22)
GRANDMA = C('Grandma', shirt='#8e6bbf', pants='#5a4b6e', hair='#d9d9d9', hair_style='short', accessory='bun', scale=.47)
MAN = C('Man', shirt='#e0a030', pants='#3a3a3a', hair='#3a2a1a', hair_style='short', scale=.52)
WOMAN = C('Woman', shirt='#e64b5a', pants='#2a2a40', hair='#c2802e', hair_style='long', scale=.5)
KID = C('Kid', shirt='#4a7bd6', pants='#2a2a2a', hair='#f0c040', hair_style='spiky', scale=.4)
PABLO = C('Pablo', shirt='#f4f4f4', pants='#333', hair='#2a1a10', hair_style='short', accessory='chef', scale=.52)
MAYOR = C('Mayor', skin='#f0c8a0', shirt='#222a3a', pants='#222a3a', shoes='#111', hair=None, accessory='tie', scale=.56)
mayor_head_mat = bpy.data.materials['Mayor_skin']
mb = mayor_head_mat.node_tree.nodes['Principled BSDF']; mb.inputs['Roughness'].default_value = .05
if 'Coat Weight' in mb.inputs: mb.inputs['Coat Weight'].default_value = 1.0
EXTRAS = [C(f'Ex{i}', shirt=c, pants=p, hair=h, hair_style=hs, scale=s) for i, (c, p, h, hs, s) in enumerate([
    ('#6bbf59', '#333', '#222', 'short', .5), ('#f08a24', '#2a2a40', '#7a4a20', 'long', .48), ('#5a6bd6', '#222', '#e0c050', 'spiky', .42),
    ('#d65a8a', '#333', '#111', 'cap', .5), ('#2fa3c9', '#444', '#8a5a30', 'short', .4), ('#c9b22f', '#333', '#2a1a10', 'long', .45)])]
CHARS = [ME, MOM, BABY, GRANDMA, MAN, WOMAN, KID, PABLO, MAYOR] + EXTRAS
for ch in CHARS:
    ch['objs'] = [o for o in ch['root'].children_recursive]
# sunglasses for the baby (always on)
_box('Baby_shades', (1.2, .1, .35), (0, -.66, .72), _mat('shades', (0.01, 0.01, 0.01), .2), BABY['head'], .05)
BABY['objs'] = [o for o in BABY['root'].children_recursive]
# stroller
stroller = [box((1.4, 2, .9), (0, 0, 1.0), M['roof2'], .2, name='stroller')]
for dx in (-.6, .6):
    for dy in (-.7, .7): stroller.append(cyl(.25, .15, (dx, dy, .3), M['black'], 12))
for o in stroller[1:]: o.rotation_euler = (0, math.pi / 2, 0)
str_root = bpy.data.objects.new('stroller_root', None); sc.collection.objects.link(str_root)
for o in stroller: o.parent = str_root
# dog with flashlight
dog_root = bpy.data.objects.new('dog', None); sc.collection.objects.link(dog_root)
dm = _mat('dogfur', hex2rgb('#c98b4a'), .9)
dparts = [_box('dogbody', (1.0, 2.0, 1.0), (0, 0, 1.0), dm, dog_root, .2), _box('doghead', (1.0, 1.0, 1.0), (0, -1.3, 1.7), dm, dog_root, .25),
          _box('dogsnout', (.6, .5, .45), (0, -1.9, 1.5), dm, dog_root, .15), _box('dognose', (.25, .1, .2), (0, -2.17, 1.6), M['black'], dog_root, .05)]
for dx in (-.35, .35):
    for dy in (-.7, .7): dparts.append(_box('dogleg', (.32, .32, .7), (dx, dy, .35), dm, dog_root, .08))
for dx in (-.3, .3): dparts.append(_box('dogeye', (.14, .05, .2), (dx, -1.81, 1.85), M['black'], dog_root, .03))
dparts.append(_box('dogtail', (.2, .9, .2), (0, 1.2, 1.5), dm, dog_root, .06)); dparts[-1].rotation_euler = (.8, 0, 0)
dparts.append(cyl(.18, .6, (0, -1.3, 2.35), M['pole'], 10, 'flashlight')); dparts[-1].rotation_euler = (math.pi / 2, 0, 0); dparts[-1].parent = dog_root
flash_lens = emat('lens', '#fff6d0', 15); dparts.append(cyl(.19, .05, (0, -1.62, 2.35), flash_lens, 10)); dparts[-1].rotation_euler = (math.pi / 2, 0, 0); dparts[-1].parent = dog_root
bpy.ops.object.light_add(type='SPOT', location=(0, -1.7, 2.35)); dogspot = bpy.context.object; dogspot.parent = dog_root
dogspot.data.energy = 900; dogspot.data.spot_size = math.radians(30); dogspot.rotation_euler = (math.radians(100), 0, 0); dogspot.data.color = (1, .95, .8)
dog_root.scale = (.55, .55, .55)
# fallen chef hat prop
hat = [cyl(.5, .35, (0, 0, .18), M['white'], 16, 'hatband'), sphere(.55, (0, 0, .6), M['white'], (1, 1, .7), 'hatpuff')]
hat_root = bpy.data.objects.new('hat', None); sc.collection.objects.link(hat_root)
for o in hat: o.parent = hat_root

# ---------------------------------------------------------------- the giant shadow
GI = bpy.data.objects.new('giant', None); sc.collection.objects.link(GI)
gmat = _mat('giantmat', (0.006, 0.005, 0.012), .9, (0.02, 0.015, 0.06), 0.4)
eye_mat = emat('gianteye', '#fff2a8', 7)
gbody = _box('g_body', (18, 12, 20), (0, 0, 10), gmat, GI, 4)
ghead = bpy.data.objects.new('g_head', None); sc.collection.objects.link(ghead); ghead.parent = GI; ghead.location = (0, 0, 21)
_box('g_headm', (16, 13, 12), (0, 0, 5), gmat, ghead, 4.5)
EYES, LIDS = [], []
for ex in (-3.6, 3.6):
    e = sphere(1.9, (ex, -6.3, 6), eye_mat, (1, .35, 1), 'g_eye'); e.parent = ghead; EYES.append(e)
    p = sphere(.7, (ex, -6.9, 5.6), M['black'], (1, .4, 1), 'g_pupil'); p.parent = ghead
    lid = _box('g_lid', (4.6, 1.2, 2.6), (ex, -6.6, 7.2), gmat, ghead, .6); LIDS.append(lid)
    bag = _box('g_bag', (3.6, .6, .5), (ex, -6.5, 3.6), _mat('bagmat', (0.03, 0.02, 0.06), .9), ghead, .2)
mouth = _box('g_mouth', (3, .5, .6), (0, -6.4, 2.2), M['black'], ghead, .25)
GARMS = []
for s, ax in ((-1, -10), (1, 10)):
    a = bpy.data.objects.new('g_arm', None); sc.collection.objects.link(a); a.parent = GI; a.location = (ax, 0, 17)
    _box('g_armm', (5, 5, 16), (s * 1.5, 0, -8), gmat, a, 2.2); GARMS.append(a)
GI_objs = list(GI.children_recursive)
mayor_glow = plight((0, 0, -500), '#ffd27a', 0, .3, False, 'mayorglow')
ZZZ = [text('Z', (0, 0, 0), 3, emat('zzz', '#cfd8ff', 4), name='zzz') for _ in range(3)]

# ---------------------------------------------------------------- lights & camera
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(-30))); moon = bpy.context.object
moon.data.energy = .6; moon.data.color = hex2rgb('#9aaeff'); moon.data.angle = math.radians(2)
bpy.ops.object.light_add(type='AREA', location=(0, -5, 4)); key = bpy.context.object
key.data.energy = 120; key.data.size = 3; key.data.color = hex2rgb('#ffd9b0')
keyT = bpy.data.objects.new('keyT', None); sc.collection.objects.link(keyT)
kc = key.constraints.new('TRACK_TO'); kc.target = keyT
bpy.ops.object.light_add(type='AREA', location=(0, 5, 4)); rim = bpy.context.object
rim.data.energy = 80; rim.data.size = 3; rim.data.color = hex2rgb('#9fb4ff')
rc = rim.constraints.new('TRACK_TO'); rc.target = keyT
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
camT = bpy.data.objects.new('camT', None); sc.collection.objects.link(camT)
cc = cam.constraints.new('TRACK_TO'); cc.target = camT
cam.data.clip_end = 600

# ---------------------------------------------------------------- per-frame state
def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))) if b != a else float(x >= b); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def V3(*a): return Vector(a)
def L3(a, b, t): return Vector(a).lerp(Vector(b), t)

PARK = Vector((0, 0, -500))
def hide_char(ch, h=True):
    for o in ch['objs']: o.hide_render = h
def place(ch, pos, yaw_deg=0, pose='stand', face='neutral', **over):
    hide_char(ch, False); ch['root'].location = Vector(pos); ch['root'].rotation_euler = (0, 0, math.radians(yaw_deg))
    apply_pose(ch, pose, **over); show_face(ch, face)
def walk(t, speed=9, amp=.6):
    s = math.sin(t * speed); return dict(aL=s * amp, aR=-s * amp, lL=-s * amp, lR=s * amp, lift=abs(math.cos(t * speed)) * .08)
def yaw_to(a, b): return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
def shot_cam(pos, look, lens=35, shake=0.0, t=0.0):
    p = Vector(pos); p.x += math.sin(t * 1.1) * .04 + math.sin(t * 37) * shake; p.z += math.sin(t * .9) * .03 + math.sin(t * 29) * shake
    cam.location = p; camT.location = Vector(look); cam.data.lens = lens
def key_on(target, offset=(-2.5, -4, 3), energy=120):
    keyT.location = Vector(target); key.location = Vector(target) + Vector(offset); key.data.energy = energy
    rim.location = Vector(target) + Vector((-offset[0], -offset[1] + 2, offset[2] + 1))

ALL_LIGHTS = [o for o in bpy.data.objects if o.type == 'LIGHT']
def town_lights(on=1.0, lamp_mask=None, windows=1.0, flicker=None, t=0):
    for i, L in enumerate(LAMPS):
        v = on if lamp_mask is None else lamp_mask(i, L)
        if flicker is not None: v *= flicker(i)
        set_emit(L['mat'], 5.0 * v)
        if L['light']: L['light'].data.energy = L['base'] * v
    for h in HOUSES: set_emit(h['winmat'], 6.0 * windows)

def reset(t):
    for ch in CHARS: hide_char(ch, True); ch['root'].location = PARK
    for o in stroller + dparts + hat + GI_objs + ZZZ: o.hide_render = True
    dogspot.hide_render = True
    str_root.location = dog_root.location = hat_root.location = PARK
    GI.location = PARK; GI.rotation_euler = (0, 0, 0); ghead.rotation_euler = (0, 0, 0)
    for a in GARMS: a.rotation_euler = (0, 0, 0)
    for l in LIDS: l.scale.z = 1.0; l.location.z = 7.2
    town_lights(1.0); set_stars(0); set_sky(1.0); moon.data.energy = .6
    set_emit(pizza_sign_mat, 8); set_emit(pizza_win, 6); pizza_light.data.energy = 400
    set_emit(bed_lamp_mat, 10); bed_light.data.energy = 250; room_light.data.energy = 500; set_emit(win_br, 1.5)
    pz_light.data.energy = 600; set_emit(oven_mat, 6); shadow_wall.location.x = PZ.x - 12
    for f in CANDLE_FLAMES: f.hide_render = False
    cake_light.data.energy = 400
    key.data.energy = 120; rim.data.energy = 80; mayor_glow.data.energy = 0
    for ch in CHARS: apply_pose(ch, 'stand')

def show(objs, loc=None, root=None):
    for o in objs: o.hide_render = False
    if root is not None and loc is not None: root.location = Vector(loc)

def giant_pose(loc, yaw=0, lean=0, head_tilt=0, lid=0.0, arms=(0, 0)):
    show(GI_objs); GI.location = Vector(loc); GI.rotation_euler = (lean, 0, math.radians(yaw)); ghead.rotation_euler = (head_tilt, 0, 0)
    for l in LIDS:
        h = 1.3 + 3.3 * lid; l.scale.z = h / 2.6; l.location.z = 8.5 - h / 2
    GARMS[0].rotation_euler = (arms[0], 0, 0); GARMS[1].rotation_euler = (arms[1], 0, 0)

SQ = Vector((0, -1.6, .6))   # bench seat
CROWD_RING = [Vector((math.sin(a) * 5, -1.6 + math.cos(a) * 5, 0)) for a in [i / 10 * 6.283 for i in range(10)]]

def state(t):
    reset(t)
    L = LINES
    def u(lid): return max(0.0, min(1.0, (t - L[lid]['t0']) / (L[lid]['end'] - L[lid]['t0'])))
    def inl(lid): return L[lid]['t0'] <= t < L[lid]['end']

    if inl('l01'):     # HOOK: descending over the glowing town
        k = smooth(0, L['l01']['end'], t)
        shot_cam(L3((18, -60, 34), (9, -34, 10), k), L3((0, 0, 0), (0, 0, 3), k), 28)
        place(ME, (-3.5, -20, 0), 20, 'stand', 'neutral'); place(EXTRAS[0], (3, -12, 0), 180 - 30, **walk(t))
        EXTRAS[0]['root'].location.y += t * .8
        key_on((0, -20, 1.5), energy=0)
    elif inl('l02'):   # streetlamps never sleep
        k = u('l02'); shot_cam(L3((-2.2, -44, .6), (-2.0, -40, .8), k), (-4.6, -10, 4.2), 22, t=t)
    elif inl('l03'):   # babies nap in sunglasses
        show(stroller, (1.5, -33, 0), str_root); str_root.rotation_euler = (0, 0, 0)
        place(BABY, (1.5, -33.3, 1.05), 0, 'stand', 'sleepy', bx=1.25, lift=0)
        place(MOM, (1.5, -31.0, 0), 0, 'stand', 'happy', aR=-1.1, aL=-1.1)
        k = u('l03'); shot_cam(L3((-.6, -37.5, 2.8), (-.2, -36.6, 2.5), k), (1.5, -33, 1.3), 32, t=t); key_on((1.5, -33, 1.5), (-3, -3, 3), 140)
    elif inl('l04'):   # the dog wears a flashlight
        show(dparts); dogspot.hide_render = False
        k = u('l04'); dog_root.location = L3((-1.5, -14, 0), (-1.5, -20, 0), k); dog_root.rotation_euler = (0, 0, 0)
        for i, o in enumerate(dparts[4:8]): o.rotation_euler = (math.sin(t * 12 + i * 3.14) * .5, 0, 0)
        dparts[8].rotation_euler = (.8, 0, math.sin(t * 14) * .6)
        shot_cam((-1.5 + 1.2, dog_root.location.y - 3.4, .9), dog_root.location + Vector((0, 0, .7)), 32, t=t); key_on(dog_root.location + Vector((0, 0, 1)), (3, -3, 2), 90)
    elif inl('l05'):   # grandma's candles since 1946
        place(GRANDMA, (GR.x + 2.3, -.4, 0), -30, 'stand', 'happy', aL=-.6)
        for i, f in enumerate(CANDLE_FLAMES): f.scale.z = 1.8 + .4 * math.sin(t * 17 + i)
        k = u('l05'); shot_cam(L3((GR.x + 1.5, -4.5, 2.8), (GR.x + .8, -6.5, 3.2), k), (GR.x + .6, 1.2, 2.8), 30, t=t)
        key_on((GR.x + 1.5, 0, 2.5), (-2, -4, 3), 150)
    elif inl('l06'):   # no light switch / shadows take you
        split = wfind('l06', 'They')
        if t < split:  # a switch that was removed: wall with a taped plate
            k = smooth(L['l06']['t0'], split, t)
            shot_cam(L3((BR.x + 1.5, 2.5, 1.9), (BR.x + 1.5, 3.3, 1.9), k), (BR.x + 1.5, 4.8, 1.9), 30, t=t)
            sw.hide_render = False
        else:          # darkness at the edge of town
            town_lights(1.0, lamp_mask=lambda i, Lp: 1.0 if Lp['pos'].y > -30 else 0.0)
            k = smooth(split, L['l06']['end'], t)
            shot_cam(L3((0, -24, 2.2), (0, -30, 2.0), k), (0, -60, 1.5), 26, t=t)
            place(EXTRAS[4], (-1.4, -31, 0), 0, 'shock', 'scared')
            key_on((-1.4, -31, 1.2), (2, 3, 2), 40)
    elif inl('l07'):   # moved in on Monday
        show(truck)
        k = u('l07'); place(ME, L3((-3.6, 5, 0), (-2.2, 1.5, 0), smooth(.2, .9, k)), 22, 'wave', 'happy', **({} if k < .2 else {'lL': math.sin(t * 9) * .5, 'lR': -math.sin(t * 9) * .5}))
        place(MOM, (-3.2, 7.0, 0), 10, 'stand', 'happy', aL=-1.2, aR=-1.2)
        shot_cam((3.2, -6.5, 2.6), (-3.2, 3.5, 1.6), 30, t=t); key_on((-2.5, 2, 1.5), (3, -4, 3), 120)
    elif inl('l08'):   # turned off my bedroom light
        off_t = wfind('l08', 'off')
        place(ME, (BR.x - 1.2, 2.55, 0), 180, 'point', 'smirk' if t < off_t else 'blink', aR=-1.7 if t < off_t else -1.2)
        on = 0.0 if t >= off_t else 1.0
        set_emit(bed_lamp_mat, 10 * on); bed_light.data.energy = 250 * on; room_light.data.energy = 500 * on
        shot_cam((BR.x + 1.6, 4.3, 2.3), (BR.x - 1.1, 2.9, 1.4), 30, t=t); key_on((BR.x - 1.2, 2.6, 1.5), (2, 1.5, 1.5), 90 * on + 12)
    elif inl('l09'):   # nothing happened
        set_emit(bed_lamp_mat, 0); bed_light.data.energy = 0; room_light.data.energy = 0
        place(ME, (BR.x - 1.0, 2.5, 0), -10, 'stand', 'blink' if (t * 2) % 1 < .12 else 'neutral', aL=.3, aR=.3, aLy=.6, aRy=-.6)
        shot_cam((BR.x - .6, -.9, 1.5), (BR.x - 1.0, 2.5, 1.4), 32, t=t); key_on((BR.x - 1.0, 2.5, 1.3), (2, -3, 2), 25)
    elif inl('l10'):   # man fell out of his window
        k = u('l10'); h = NEIGHBOR; fx = h['front'].x
        z = 3.0 - 3.0 * smooth(.25, .6, k); place(MAN, (fx + .4 + 1.2 * smooth(.25, .6, k), h['y'] - 2.2, z), 90, 'fall', 'shocked', bx=-1.2 * smooth(.2, .6, k))
        shot_cam((fx + 6.5, h['y'] - 8.5, 3.0), (fx + 1, h['y'] - 2, 2.0), 28, shake=.02 * smooth(.55, .6, k), t=t); key_on((fx + 1, h['y'] - 2, 2), (3, -3, 2), 160)
    elif inl('l11'):   # a woman screamed into a lamp
        Lp = LAMPS[6]['pos']; place(WOMAN, (Lp.x, Lp.y - .75, 0), 0, 'stand', 'scared', aL=-1.3, aR=-1.3, aLy=-.5, aRy=.5, bx=.1)
        shot_cam((Lp.x + 1.2, Lp.y - 4.5, 1.7), (Lp.x, Lp.y - .6, 1.7), 30, shake=.01, t=t); key_on((Lp.x, Lp.y - .7, 1.6), (-2, -3, 1), 80)
    elif inl('l12'):   # kid fainted into a bigger lamp
        k = u('l12'); Lp = BIG_LAMP['pos']
        faint = smooth(.55, .8, k); place(KID, (Lp.x, Lp.y - 1.1, 0), 0, 'stand', 'shocked' if k < .55 else 'sleepy', bx=-.55 * faint, aL=-.8 * faint, aR=-.8 * faint)
        shot_cam((Lp.x - 2.2, Lp.y - 6.0, 2.2), (Lp.x - .6, Lp.y - .9, 1.5), 30, t=t); key_on((Lp.x - .6, Lp.y - 1, 1.3), (-2, -3, 2), 100)
    elif inl('l13'):   # school: alone, "Lights Out"
        lo = wfind('l13', 'Lights')
        place(ME, DESKS[4] + Vector((0, -.9, 0)), -30, 'sad', 'sad')
        crowd = EXTRAS[:5] + [KID]
        for i, ch in enumerate(crowd):
            p = DESKS[9 + i % 3] + Vector((0.6 * (i // 3) - .3, -.9, 0)); face = 'evil' if t >= lo else 'worried'
            place(ch, p, -90, 'point' if (t >= lo and i % 2 == 0) else 'stand', face, aR=-1.5 if t >= lo and i % 2 == 0 else 0)
        k = u('l13'); shot_cam(L3((CR.x - 7.2, -5.0, 3.2), (CR.x - 6.6, -4.4, 3.0), k), (CR.x + 1.2, -.2, 1.2), 22, t=t); key_on((CR.x - 1.8, -.8, 1.5), (-3, -3, 3), 110)
    elif inl('l14'):   # every shadow leaned toward the hill
        moon.data.energy = 3.0; moon.rotation_euler = (math.radians(80), 0, math.radians(180))
        for i, (ch, p) in enumerate(zip([MAN, WOMAN, KID, EXTRAS[0], EXTRAS[1]], [(-2, -8, 0), (2.5, -12, 0), (-3.5, -16, 0), (1, -20, 0), (-1, -4, 0)])):
            place(ch, p, 180, 'stand', 'neutral')
        k = u('l14'); shot_cam(L3((0, -34, 6), (0, -30, 5), k), (0, 40, 2), 30, t=t); key_on((0, -10, 1), energy=0)
    elif inl('l15'):   # a giant yawn; lamps flicker like someone blowing
        k = u('l15'); fl = wfind('l15', 'streetlamps')
        if t < fl:
            place(ME, (MYHOUSE['front'].x + .9, MYHOUSE['y'] - 2.2, 2.2), 90 + 60, 'stand', 'worried', hz=.2)
            shot_cam((MYHOUSE['front'].x + 3, MYHOUSE['y'] - 5, 3.2), (MYHOUSE['front'].x + .9, MYHOUSE['y'] - 2.2, 3.2), 30, t=t)
            key_on((MYHOUSE['front'].x + .9, MYHOUSE['y'] - 2.2, 3.0), (2, -3, 1), 60)
        else:
            town_lights(1.0, flicker=lambda i: .25 + .75 * (math.sin(t * 23 + i * 1.7) > -.2))
            shot_cam((0, -44, 3.2), (0, 20, 3.5), 24, t=t); key_on((0, 0, 0), energy=0)
    elif inl('l16'):   # pizza shop power went out; Pablo in the dark
        out_t = wfind('l16', 'out')
        on = 1.0 if t < out_t else 0.0
        pz_light.data.energy = 600 * on; set_emit(oven_mat, 6 * on + .3)
        place(PABLO, (PZ.x, 0, 0), 0, 'stand', 'happy' if on else 'worried', aR=-1.0 if on else -.3)
        shot_cam((PZ.x + 1.2, -5, 2.1), (PZ.x, 0, 1.8), 30, t=t); key_on((PZ.x, 0, 1.6), (-2, -3, 2), 120 * on + 6)
    elif inl('l17'):   # oh no.
        pz_light.data.energy = 0; set_emit(oven_mat, .3)
        place(PABLO, (PZ.x, 0, 0), 0, 'shock', 'shocked')
        shot_cam((PZ.x + .2, -1.8, 1.9), (PZ.x, 0, 2.0), 45, shake=.01, t=t); key_on((PZ.x, 0, 1.9), (1, -2, .5), 14)
    elif inl('l18'):   # a huge shadow slid over the wall; only his hat
        pz_light.data.energy = 0; set_emit(oven_mat, .3)
        gone = wfind('l18', 'Pablo')
        shadow_wall.location.x = lerp(PZ.x - 12, PZ.x + 2, smooth(L['l18']['t0'], gone, t))
        if t < gone: place(PABLO, (PZ.x, 0, 0), 0, 'shock', 'scared')
        else: show(hat, (PZ.x, -.2, 0), hat_root)
        shot_cam((PZ.x + .8, -5.5, 2.0), (PZ.x, .5, 1.4), 28, t=t); key_on((PZ.x, 0, 1.5), (1, -3, 2), 20)
    elif inl('l19'):   # town surrounded me; the mayor
        fr = wfind('l19', 'Up'); sh = wfind('l19', 'Shiniest'); fa = wfind('l19', 'He')
        place(ME, (0, -1.6, 0), 0, 'stand', 'worried')
        crowd = [MAN, WOMAN, KID, GRANDMA, MOM, PABLO] + EXTRAS
        for i, ch in enumerate(crowd[:10]):
            if ch is PABLO: continue
            p = CROWD_RING[i]; place(ch, p, yaw_to(p, (0, -1.6)), 'stand', 'angry' if i % 2 else 'worried')
        if t >= fr: place(MAYOR, (0, -5.0 + 1.0 * smooth(fr, fr + .8, t), 0), 0, 'stand', 'smirk')
        if t < fr: shot_cam((0, -1.6, 16), (0, -1.5, 0), 22, t=t); key_on((0, -1.6, 1), (0, -4, 4), 120)
        elif t < sh: shot_cam((2.5, -10, 2.2), (0, -4.5, 1.6), 30, t=t); key_on((0, -4.5, 1.5), (-2, -4, 2), 140)
        elif t < fa:  # shiny head close-up (with a glint light)
            shot_cam((.4, -6.2, 3.0), (0, -4.0, 2.8), 45, t=t); key_on((0, -4.0, 2.8), (1.5, -2, 2), 400)
        else:        # the light bulb factory
            k = smooth(fa, L['l19']['end'], t); shot_cam(L3((14, -14, 5), (16, -10, 6), k), (30, 10, 8), 30, t=t); key_on((30, 10, 5), energy=0)
    elif inl('l20'):   # mayor: tonight, you sit in the square
        place(MAYOR, (0, -4.0, 0), 180, 'point', 'angry', aR=-1.5)
        place(ME, (0, -1.6, 0), 0, 'stand', 'scared')
        for i, ch in enumerate([MAN, WOMAN, EXTRAS[0], EXTRAS[1]]): p = CROWD_RING[(i * 3 + 1) % 10]; place(ch, p, yaw_to(p, (0, -1.6)), 'stand', 'angry')
        sw_t = wfind('l20', 'Tonight')
        if t < sw_t: shot_cam((1.5, 1.6, 2.5), (0, -4.0, 1.9), 40, t=t); key_on((0, -4, 1.9), (1, 3, 1), 160)
        else: shot_cam((-3.2, -6.0, 2.0), (0, -1.6, 1.4), 38, t=t); key_on((0, -1.6, 1.3), (-1, -3, 1), 120)
    elif inl('l21'):   # they turned off one lamp. Mine.
        mine = wfind('l21', 'Mine')
        town_lights(1.0, lamp_mask=lambda i, Lp: 0.0 if (Lp is SQUARE_LAMP and t >= mine - .25) else 1.0)
        place(ME, (0, -1.75, .3), 0, 'sad', 'worried', lL=-1.5, lR=-1.5, lift=-.55)
        shot_cam((3.5, -8.5, 4.5), (0, -1.2, 2.5), 28, t=t); key_on((0, -1.6, 1), (1, -3, 2), 18)
    elif inl('l22'):   # the hill moved: a giant shadow with two tired eyes
        town_lights(1.0, lamp_mask=lambda i, Lp: 0.0 if Lp is SQUARE_LAMP else 1.0)
        k = u('l22'); rise = smooth(.05, .65, k)
        giant_pose((-13, 50, lerp(-38, -2, rise)), lid=lerp(1, .45, smooth(.75, .95, k)))
        place(ME, (0, -1.75, .3), 0, 'sad', 'scared', lL=-1.5, lR=-1.5, lift=-.55)
        shot_cam(L3((1.5, -9, 1.4), (1.2, -10, 1.0), k), (-4, 20, 14 * rise + 4), 24, shake=.03 * (smooth(.05, .2, k) - smooth(.6, .7, k)), t=t)
        key_on((0, -1.6, 1), (1, -3, 2), 15); moon.data.energy = .2
    elif inl('l23'):   # bends down: "is it bedtime yet?"
        town_lights(1.0, lamp_mask=lambda i, Lp: 0.0 if Lp is SQUARE_LAMP else 1.0)
        k = u('l23'); bend = smooth(0, .5, k)
        giant_pose((0, 22, -4 - 4 * bend), lean=.5 * bend, lid=.5, arms=(-.6 * bend, -.6 * bend))
        place(ME, (0, -1.6, 0), 180, 'stand', 'shocked', hx=-.5)
        shot_cam((2.5, -7.5, 1.0), (0, 6, 9), 22, t=t); key_on((0, -1.6, 1.2), (1, -3, 2), 20)
    elif inl('l24'):   # tired, 80 years of lights
        k = u('l24'); yawn = smooth(.1, .3, k) - smooth(.45, .6, k)
        giant_pose((0, 22, -8), lean=.5, lid=.55 + .3 * yawn, arms=(-.6, -.6))
        mouth.scale = (1, 1, 1 + 5 * yawn)
        town_lights(1.0, lamp_mask=lambda i, Lp: 0.0 if Lp is SQUARE_LAMP else 1.0)
        shot_cam(L3((-3, -4, 3), (-2, -2, 4), k), (0, 14, 17), 26, t=t); key_on((0, 14, 16), (0, -10, 0), 0)
    elif inl('l25'):   # took them to sing lullabies
        mouth.scale = (1, 1, 1)
        giant_pose((0, 22, -8), lean=.5, lid=.6, arms=(-.9, -.9))
        place(ME, (0, -1.6, 0), 180, 'stand', 'worried', hx=-.5)
        town_lights(1.0, lamp_mask=lambda i, Lp: 0.0 if Lp is SQUARE_LAMP else 1.0)
        shot_cam((0, -12, 3), (0, 10, 9), 22, t=t); key_on((0, -1.6, 1), (1, -3, 2), 25)
    elif inl('l26'):   # behind the hill: everyone, singing, exhausted
        sway = math.sin(t * 2.2) * .12
        for i, ch in enumerate([PABLO, EXTRAS[2], EXTRAS[3], EXTRAS[5], WOMAN]):
            place(ch, (-5 + i * 2.5, 80, 4.1), 180, 'stand', 'sleepy', bz=sway * (1 if i % 2 else -1), aL=-2.6, aR=-.2)
        PABLO['objs'] and None
        for o in PABLO['objs']:
            if 'chef' in o.name: o.hide_render = True
        shot_cam((2, 91, 5.5), (0, 80, 5.2), 28, t=t); key_on((0, 80, 5.5), (0, 6, 3), 300)
    elif inl('l27'):   # one minute of dark
        place(ME, (0, -1.6, 0), 0, 'point', 'determined', aR=-1.8)
        for i, ch in enumerate([MAN, WOMAN, GRANDMA, MAYOR]):
            p = CROWD_RING[i + 3] * 1.6; place(ch, p, yaw_to(p, (0, -1.6)), 'stand', 'worried')
        shot_cam((-1.5, -6.5, 1.5), (0, -1.6, 1.5), 30, t=t); key_on((0, -1.6, 1.5), (-1, -3, 2), 110)
    elif inl('l28'):   # lamps off one by one; the stars
        k = u('l28'); st = wfind('l28', 'we')
        order = lambda i, Lp: 0.0 if (Lp['pos'] - Vector((0, -30, 0))).length / 70 < smooth(0, .55, k) * 1.1 else 1.0
        town_lights(1.0, lamp_mask=order, windows=1 - smooth(0, .55, k))
        set_stars(smooth(st - .5, st + .8, t)); set_sky(1.0)
        place(ME, (0, -1.6, 0), 180, 'stand', 'happy' if t > st else 'neutral', hx=-.6 if t > st else 0)
        giant_pose((0, 50, -2), lid=.7)
        shot_cam(L3((0, -34, 4), (0, -34, 6), k), L3((0, 0, 4), (0, 0, 30), smooth(.5, 1, k)), 20, t=t); key_on((0, -1.6, 1), energy=0)
        moon.data.energy = .25
    elif inl('l29'):   # curled up snoring; grandma blows out candles
        gb = wfind('l29', 'Grandma')
        town_lights(0.0, windows=0.0); set_stars(1.0)
        if t < gb:
            giant_pose((0, 48, -9), yaw=0, lid=1.0, lean=-.15, arms=(.6, .6))
            for i, z in enumerate(ZZZ):
                z.hide_render = False; ph = (t * .5 + i / 3) % 1
                z.location = (6 + ph * 6, 40, 20 + ph * 10); z.rotation_euler = (math.pi / 2, 0, 0); z.scale = (1 + ph,) * 3
            shot_cam((24, -30, 18), (0, 20, 6), 22, t=t); key_on((0, 0, 0), energy=0); moon.data.energy = .6
        else:
            k = smooth(gb, L['l29']['end'], t); blow = smooth(.3, .6, k)
            for i, f in enumerate(CANDLE_FLAMES): f.hide_render = (i / 9) < blow
            cake_light.data.energy = 250 * (1 - blow)
            place(GRANDMA, (GR.x + 1.6, -.2, 0), -50, 'stand', 'talk' if k < .7 else 'sleepy', bx=.2)
            shot_cam((GR.x + 3.5, -4.5, 3), (GR.x + .6, 1, 3), 28, t=t); key_on((GR.x + 1.5, 0, 2.5), (-2, -4, 3), 120)
    elif inl('l30'):   # the mayor is the giant's night light
        town_lights(0.0, windows=0.0); set_stars(1.0)
        giant_pose((0, 30, -9), lid=1.0, lean=.2, arms=(-.9, -.9))
        place(MAYOR, (3.5, 14.8, 8.0), 0, 'stand', 'sad', aL=-.3, aR=-.3)
        set_emit(bpy.data.materials['Mayor_skin'], 0)
        mb.inputs['Emission Color'].default_value = (1, .85, .5, 1); mb.inputs['Emission Strength'].default_value = 3.0 * smooth(L['l30']['t0'] + .6, L['l30']['t0'] + 1.4, t)
        mayor_glow.location = (3.5, 14.0, 11.0); mayor_glow.data.energy = 400 * smooth(L['l30']['t0'] + .6, L['l30']['t0'] + 1.4, t)
        shot_cam((5, 3, 7.5), (3, 17, 11), 40, t=t); key_on((3.5, 14.8, 9), (2, -4, 2), 40)
    else:              # l31: like & subscribe, then lights off
        mb.inputs['Emission Strength'].default_value = 0
        off = wfind('l31', 'turn')
        place(ME, (BR.x - 3, .8, .95), 0, 'stand', 'happy' if t < off else 'sleepy', bx=-1.5, aR=-1.6 if t < off else -.2)
        on = 1.0 if t < off + .5 else 0.0
        set_emit(bed_lamp_mat, 10 * on); bed_light.data.energy = 250 * on; room_light.data.energy = 0
        shot_cam((BR.x - 1.6, -2.2, 3.4), (BR.x - 3, 2.2, 1.1), 28, t=t); key_on((BR.x - 3, 2.2, 1.4), (2, -3, 2), 70 * on)
    # global: always reset mayor glow outside l30
    if not inl('l30'):
        mb.inputs['Emission Strength'].default_value = 0

# ---------------------------------------------------------------- render loop
os.makedirs(OUT, exist_ok=True)
times = ONLY if ONLY else [i / FPS for i in range(int(DUR * FPS))]
for i, t in enumerate(times):
    if not ONLY and i % NS != K: continue
    name = f't{t:07.3f}.png' if ONLY else f'f{i:05d}.png'
    path = os.path.join(OUT, name)
    if not ONLY and os.path.exists(path) and os.path.getsize(path) > 10000: continue
    import time as _tm; _t0 = _tm.time()
    state(t)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAMETIME', round(_tm.time() - _t0, 2), flush=True)
print('DONE shard', K)
