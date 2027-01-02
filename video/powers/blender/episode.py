"""Episode 1 (daylight Roblox-story look): "In this town, nobody has turned off a light in 80 years."
Builds the town, then renders frames; every shot is chosen from audio/words.json so cuts land on words.

usage (bpy venv):  python episode.py <out_dir> <shard_k> <shard_n> [t1,t2,...]   (times = QA stills)
Renders at FPS_RENDER (12, animation "on twos"); the export doubles frames to 24 and adds captions at full rate.
"""
import sys, os, json, math, random, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
from rig import make_character, apply_pose, show_face, _box
import look
from look import box, cyl, sphere, mat_plain, hex2rgb

OUT = sys.argv[1]; K = int(sys.argv[2]); NS = int(sys.argv[3])
ONLY = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
FPS_RENDER = 12
W = json.load(open(os.path.join(HERE, '..', 'audio', 'words.json')))
DUR = W['duration']
LINES = {l['id']: l for l in W['lines']}
IDS = [l['id'] for l in W['lines']]
for i, lid in enumerate(IDS):
    LINES[lid]['end'] = LINES[IDS[i + 1]]['t0'] if i + 1 < len(IDS) else DUR + 1
LINES[IDS[0]]['t0'] = 0.0
WORDS = W['words']
def wf(lid, word, nth=0):
    ws = [w for w in WORDS if w['line'] == lid and w['word'].strip('.,?!').lower() == word.lower()]
    return ws[min(nth, len(ws) - 1)]['start']

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
ATLAS = os.path.join(HERE, 'face_atlas.png')
look.setup_render(sc, 360, 640, 4) if os.environ.get('QA') else look.setup_render(sc, int(os.environ.get('RW', 540)), int(os.environ.get('RH', 960)), int(os.environ.get('RS', 4)))
WORLD = look.world_sky(sc, True)
SUN = look.sun(sc, True)

# ---------------------------------------------------------------- compositor glow (lamps, eyes)
try:
    ct = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
    ct.interface.new_socket('Image', in_out='INPUT', socket_type='NodeSocketColor')
    ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    nin = ct.nodes.new('NodeGroupInput'); nout = ct.nodes.new('NodeGroupOutput'); gl = ct.nodes.new('CompositorNodeGlare')
    for k, v in (('Type', 'Fog Glow'), ('Quality', 'Medium'), ('Threshold', 1.2), ('Strength', 0.5), ('Size', 0.55)):
        try: gl.inputs[k].default_value = v
        except Exception: pass
    ct.links.new(nin.outputs[0], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], nout.inputs[0])
    sc.compositing_node_group = ct; sc.render.use_compositing = True
except Exception as e:
    print('GLARE skipped', e)

# ---------------------------------------------------------------- town layout
GRASS = look.mat_grass()
box((600, 600, .2), (0, 0, -.1), GRASS, 0)
look.road(200, 0)
plaza = cyl(11, .12, (0, 16, .06), mat_plain('plaza', '#cfcac2', .8), 64, 'plaza')
hill = sphere(1, (0, 82, -10), GRASS, (62, 30, 25), 'hill')

LAMPS = []
def lamp(x, y, rot, scale=1.0, name='lamp'):
    root, bm = look.street_lamp(x, y, rot, f'{name}{len(LAMPS)}')
    root.scale = (scale,) * 3
    bpy.ops.object.light_add(type='POINT', location=(0, -1.75, 5.35)); L = bpy.context.object
    L.parent = root; L.data.color = hex2rgb('#ffbe6e'); L.data.shadow_soft_size = .3; L.data.use_shadow = False
    LAMPS.append(dict(root=root, mat=bm, light=L, pos=Vector((x, y, 0)), scale=scale))
    return LAMPS[-1]
for x in (-42, -28, -14, 14, 28, 42): lamp(x, 4.75, 0)
for x in (-35, -21, -7, 7, 21, 35): lamp(x, -4.75, math.pi)
BIG_LAMP = lamp(-30, -6.6, math.pi, 1.55, 'big')
SQ_LAMP = lamp(3.2, 13.0, math.pi / 2, 1.0, 'sq')

palette = ['#5b6270', '#7a3b30', '#3d5a80', '#4f6b3a']
for i, x in enumerate((-48, -36, -24, 36, 48)):
    look.house(x, 13, 0, wall=('brick' if i % 3 == 1 else 'siding'), roof=palette[i % 4], name=f'hn{i}')
for i, x in enumerate((-42, -30, -18, -6, 6, 18, 30, 42)):
    look.house(x, -13, math.pi, wall=('brick' if i % 3 == 2 else 'siding'), roof=palette[(i + 1) % 4], name=f'hs{i}')
MYHOUSE = Vector((-24, 13, 0)); NEIGHBOR = Vector((-36, 13, 0))
for i, x in enumerate(range(-54, 56, 12)):
    look.tree(x + 6, 21, 1.1 + .25 * (i % 2), f'trn{i}'); look.tree(x, -21, 1.0 + .2 * (i % 3), f'trs{i}')
# town hall
brick = look.mat_brick(); white = mat_plain('trim', '#f7f7f7', .5); iron = mat_plain('iron', '#2a2d33', .4)
box((22, 10, 9), (0, 31, 4.5), brick, .1, name='townhall')
box((22.6, 10.6, .6), (0, 31, 9.2), white, .1)
box((6, 6, 9), (0, 29, 13), brick, .1)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.6, depth=4.5, location=(0, 29, 19.7), rotation=(0, 0, math.pi / 4))
bpy.context.object.data.materials.append(mat_plain('townroof', '#3d5a80', .6))
CLOCK = mat_plain('clock', '#fbf6e6', .4, '#fff2cc', 0.0)
cyl(1.8, .25, (0, 25.9, 14.5), CLOCK, 40, 'clock', rot=(math.pi / 2, 0, 0))
ink = mat_plain('ink', '#151515', .4)
box((.15, .1, 1.3), (0, 25.72, 14.9), ink, .02); box((1.0, .1, .15), (.45, 25.72, 14.5), ink, .02)
for cx in (-7, -3.5, 3.5, 7):
    box((1.8, .15, 2.6), (cx, 25.92, 4.2), mat_plain('window_glass', '#a9c8e6', .15), .02)
box((3, .2, 3.8), (0, 25.9, 1.9), mat_plain('thdoor', '#5a3520', .6), .03)
def text(body, loc, size, mat, rot=(math.pi / 2, 0, 0), name='t'):
    bpy.ops.object.text_add(location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.data.body = body; o.data.size = size; o.data.extrude = .05; o.data.align_x = 'CENTER'; o.data.materials.append(mat); return o
text('TOWN HALL', (0, 25.8, 6.6), 1.2, white, name='th')
# bench in the square (faces the road)
wood = mat_plain('benchwood', '#8a5a34', .7)
box((2.8, .7, .14), (0, 13.2, .62), wood, .04, name='bench'); box((2.8, .14, .75), (0, 13.62, 1.05), wood, .04)
for bx in (-1.2, 1.2): box((.14, .7, .62), (bx, 13.25, .31), iron, .02)
# pizza shop
look.house(24, 13, 0, wall='brick', roof='#7a3b30', name='pizza')
box((7, 1.6, .2), (24, 8.6, 3.2), mat_plain('awning', '#d8342a', .6), .05, rot=(-.35, 0, 0))
PIZZA_SIGN = mat_plain('pizzasign', '#ff5a2a', .4, '#ff6a3a', 4.0)
text('PIZZA', (24.6, 9.35, 4.2), 1.1, PIZZA_SIGN, name='pizzatext')
# light-bulb factory far away
box((16, 12, 10), (58, 48, 5), mat_plain('factory', '#9aa0a8', .7), .1, name='factory')
FBULB = mat_plain('fbulb', '#fff4c0', .2, '#fff0b0', 6.0)
sphere(3.4, (58, 48, 14), FBULB, name='fbulb'); cyl(1.6, 2.2, (58, 48, 10.6), mat_plain('lamp_grey', '#4a4f57', .4), 24)
text('BULB CO.', (58, 41.9, 7), 1.6, white, name='bulbco')
# moving truck
truck = [box((3, 6.5, 3.2), (-31.0, 2.2, 1.9), mat_plain('truckbox', '#f0f0f0', .4), .2, name='truckbox', rot=(0, 0, math.pi / 2)),
         box((2.6, 3, 2.6), (-35.7, 2.2, 1.6), mat_plain('truckcab', '#2c6fd6', .35), .25, rot=(0, 0, math.pi / 2))]
for wx in (-35.0, -32.5, -28.5):
    for wy in (.9, 3.5): truck.append(cyl(.6, .4, (wx, wy, .6), mat_plain('tyre', '#18181a', .6), 20, rot=(math.pi / 2, 0, 0)))

# ---------------------------------------------------------------- interiors (far away)
def mat_wood(name='woodfloor', c1='#a0744a', c2='#8a6038'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; Lk = m.node_tree.links.new
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .55
    br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = .9; br.inputs['Mortar Size'].default_value = .006
    br.offset = .5; br.inputs['Brick Width'].default_value = 3.0; br.inputs['Row Height'].default_value = .35
    br.inputs['Color1'].default_value = (*hex2rgb(c1), 1); br.inputs['Color2'].default_value = (*hex2rgb(c2), 1)
    br.inputs['Mortar'].default_value = (*hex2rgb('#5a3d24'), 1)
    Lk(br.outputs['Color'], b.inputs['Base Color']); return m
def room(cx, wall_hex, size=(10, 10, 5), floor=None, name='room'):
    wm = mat_plain(name + '_wall', wall_hex, .85); fm = floor or mat_wood()
    box((size[0], size[1], .2), (cx, 0, -.1), fm, 0)
    box((size[0], .3, size[2]), (cx, size[1] / 2, size[2] / 2), wm, 0)
    box((.3, size[1], size[2]), (cx - size[0] / 2, 0, size[2] / 2), wm, 0)
    box((.3, size[1], size[2]), (cx + size[0] / 2, 0, size[2] / 2), wm, 0)
    box((size[0], size[1], .2), (cx, 0, size[2]), mat_plain('ceiling', '#f2f0ea', .9), 0)
    box((size[0], .08, .35), (cx, size[1] / 2 - .19, .17), white, .01)
    bpy.ops.object.light_add(type='AREA', location=(cx, 0, size[2] - .15)); L = bpy.context.object
    L.data.size = min(size[0], size[1]) * .6; L.data.energy = 900; L.data.color = hex2rgb('#fff1de'); L.name = name + '_ceil'
    return L
def emis(m, v): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v
# bedroom (x=200)
BR = Vector((200, 0, 0))
BR_CEIL = room(BR.x, '#8fb3d9', name='bed')
box((2.6, 4.2, .6), (BR.x - 3, 1.9, .5), mat_plain('bedframe', '#6b4a30', .6), .12)
box((2.5, 3.0, .3), (BR.x - 3, 1.5, .95), mat_plain('blanket', '#d9534f', .85), .12)
box((1.9, .8, .35), (BR.x - 3, 3.5, 1.0), white, .15)
box((1.1, 1.0, 1.1), (BR.x - 1.15, 3.9, .55), mat_plain('nightstand', '#8a5a34', .6), .06)
BEDLAMP = mat_plain('bedlampm', '#fff0c8', .4, '#ffd89a', 8.0)
cyl(.38, .5, (BR.x - 1.15, 3.9, 1.6), BEDLAMP, 20, 'bedlamp'); cyl(.06, .4, (BR.x - 1.15, 3.9, 1.25), iron, 8)
bpy.ops.object.light_add(type='POINT', location=(BR.x - 1.15, 3.6, 2.0)); BEDL = bpy.context.object
BEDL.data.color = hex2rgb('#ffc27a'); BEDL.data.shadow_soft_size = .4
BRWIN = mat_plain('brwin', '#1d2a5a', .2, '#cfe6ff', 1.5)
box((2.4, .1, 2), (BR.x + 2.6, 4.82, 2.9), white, .03); box((2.1, .12, 1.75), (BR.x + 2.6, 4.8, 2.9), BRWIN, .02)
bpy.ops.object.light_add(type='AREA', location=(BR.x + 2.6, 4.0, 2.9)); MOONIN = bpy.context.object
MOONIN.data.size = 2; MOONIN.data.color = hex2rgb('#7f9fff'); MOONIN.rotation_euler = (math.radians(-90), 0, 0)
box((.5, .08, .75), (BR.x + .4, 4.82, 1.8), mat_plain('switchhole', '#202020', .5), .03)
tape = mat_plain('tape', '#d62828', .6)
for a in (.7, -.7): box((.13, .1, 1.15), (BR.x + .4, 4.76, 1.8), tape, .02, rot=(0, a, 0))
box((1.6, .06, 1.2), (BR.x - 1.0, 4.82, 3.2), mat_plain('poster', '#f2c14e', .6), .02)
# classroom (x=300)
CR = Vector((300, 0, 0))
CR_CEIL = room(CR.x, '#e8dcc0', (16, 12, 5), name='class')
box((7, .15, 2.6), (CR.x, 5.8, 2.6), mat_plain('chalk', '#2f5a3e', .9), .04)
box((7.3, .2, .2), (CR.x, 5.75, 1.25), mat_plain('chalktray', '#8a5a34', .6), .02)
text('LIGHTS ON = SAFE', (CR.x, 5.68, 2.8), .45, white, name='chalktext')
for wy in (-3, 1.5):
    box((.12, 2.6, 2.0), (CR.x + 7.82, wy, 2.8), mat_plain('daywin', '#cfe6ff', .2, '#cfe6ff', 2.5), .02)
DESKS = []
for ix in range(4):
    for iy in range(3):
        p = Vector((CR.x - 4.8 + ix * 3.2, -3.0 + iy * 2.8, 0))
        box((1.7, 1.05, .12), (p.x, p.y, 1.1), mat_plain('desk', '#c08a52', .55), .03)
        for lx in (-.72, .72): box((.1, .1, 1.1), (p.x + lx, p.y, .55), iron, .02)
        DESKS.append(p)
# grandma's kitchen (x=400)
GR = Vector((400, 0, 0))
GR_CEIL = room(GR.x, '#f4d9a6', name='kitchen')
box((3.2, 2.2, 1.2), (GR.x, 1.5, .6), mat_plain('table', '#8a5a34', .6), .06)
box((3.4, 2.4, .08), (GR.x, 1.5, 1.22), mat_plain('tablecloth', '#f4f4f4', .8), .02)
WAX = mat_plain('wax', '#fff3c4', .45)
for i in range(7):
    cyl(1.05 - i * .1, .5, (GR.x + math.sin(i * 1.3) * .07, 1.5, 1.5 + i * .46), WAX if i else mat_plain('cake', '#f6c6d6', .6), 28)
for i in range(10):
    a = i / 10 * 6.28; cyl(.08, .9, (GR.x + math.cos(a) * .98, 1.5 + math.sin(a) * .98, 2.0 + (i % 3) * .5), WAX, 8)
FLAMES = []
FLAME = mat_plain('flame', '#ffb347', .3, '#ffa53a', 18.0)
for k in range(9):
    a = k / 9 * 6.28; x = GR.x + math.cos(a) * .32; y = 1.5 + math.sin(a) * .32
    cyl(.05, .35, (x, y, 4.62), mat_plain('candle', '#e8f0ff', .5), 8); FLAMES.append(sphere(.08, (x, y, 4.88), FLAME, (1, 1, 1.9)))
bpy.ops.object.light_add(type='POINT', location=(GR.x, 1.2, 5.3)); CAKEL = bpy.context.object; CAKEL.data.color = hex2rgb('#ffb060')
text('HAPPY BIRTHDAY SINCE 1946', (GR.x, 4.78, 3.6), .42, mat_plain('banner', '#c2362f', .6), name='since')
box((.5, .08, .75), (GR.x + 3.2, 4.82, 1.8), mat_plain('switchhole', '#202020', .5), .03, name='gswitch')
for a in (.7, -.7): box((.13, .1, 1.15), (GR.x + 3.2, 4.76, 1.8), tape, .02, rot=(0, a, 0))
# pizza interior (x=500)
PZ = Vector((500, 0, 0))
PZ_CEIL = room(PZ.x, '#f0e2c8', (10, 8, 5), name='pzin')
for wx in (-4.8, 4.8): box((.1, 8, 5), (PZ.x + wx, 0, 2.5), look.mat_brick('pzbrick'), 0)
box((5.2, 1.3, 1.2), (PZ.x, 1.6, .6), mat_plain('counter', '#8a5a34', .6), .05)
cyl(.85, .06, (PZ.x - 1.2, 1.6, 1.25), mat_plain('sauce', '#c2362f', .6), 28); cyl(.85, .06, (PZ.x + 1.2, 1.6, 1.25), mat_plain('cheese', '#f2c14e', .6), 28)
box((2.6, 1.3, 2.4), (PZ.x + 2.5, 3.3, 1.2), mat_plain('ovenstone', '#8a8680', .8), .2)
OVEN = mat_plain('ovenfire', '#ff7a2a', .3, '#ff7a2a', 6.0)
box((1.4, .1, .8), (PZ.x + 2.5, 2.62, 1.2), OVEN, .05)
text('MENU', (PZ.x - 2, 3.82, 3.4), .5, mat_plain('menu', '#2a2a2a', .5), name='menu')
SHADOWWALL = box((7, .2, 3.8), (PZ.x - 20, 3.55, 1.9), mat_plain('shadowm', '#000000', 1.0), .6, name='shadowwall')

# ---------------------------------------------------------------- characters
def C(name, skin='#f5c99b', shirt='#e8542c', pants='#2b3350', shoes='#f2f2f2', scale=.45, accessory=None, items=()):
    ch = make_character(name, ATLAS, skin=skin, shirt=shirt, pants=pants, shoes=shoes, hair=None, accessory=accessory, scale=scale)
    look.dress(ch, name, list(items)); return ch
ME = C('Me', shirt='#2f9e6f', pants='#2b3350', items=['hair_messy:#3a2616', 'collar'])
MOM = C('Mom', shirt='#d0609f', pants='#3a3f55', scale=.48, items=['hair_bob:#5a3520'])
BABY = C('Baby', shirt='#a9d6ff', pants='#a9d6ff', scale=.22, accessory='glasses')
GRANDMA = C('Grandma', shirt='#8e6bbf', pants='#5a4b6e', scale=.46, accessory='glasses', items=['hair_bun:#dcdcdc'])
MAN = C('Man', shirt='#e0a030', pants='#3a3a3a', scale=.5, items=['hair_part:#2a1a10'])
WOMAN = C('Woman', shirt='#8fa3c2', pants='#3a3f4a', scale=.47, items=['hair_part:#c8672b'])
KID = C('Kid', shirt='#4a7bd6', pants='#2a2a2a', scale=.38, items=['hair_messy:#e8c24a'])
PABLO = C('Pablo', shirt='#f4f4f4', pants='#333333', scale=.5, accessory='chef', items=['mustache', 'apron'])
MAYOR = C('Mayor', skin='#f4efe8', shirt='#4a5878', pants='#4a5878', shoes='#2a2a2a', scale=.52,
          items=['tophat:#5b3d9e', 'mustache', 'suit:#4a5878', 'sash', 'medal'])
EXTRAS = [C(f'Ex{i}', shirt=c, pants=p, scale=s, items=[f'{h}:{hc}'] + (['collar'] if i % 2 else []))
          for i, (c, p, h, hc, s) in enumerate([
              ('#6bbf59', '#333333', 'hair_part', '#222222', .5), ('#f08a24', '#2a2a40', 'hair_bob', '#7a4a20', .47),
              ('#5a6bd6', '#222222', 'hair_messy', '#e0c050', .4), ('#d65a8a', '#333333', 'hair_bob', '#111111', .46),
              ('#2fa3c9', '#444444', 'hair_messy', '#8a5a30', .42), ('#c9b22f', '#333333', 'hair_part', '#2a1a10', .48)])]
CHARS = [ME, MOM, BABY, GRANDMA, MAN, WOMAN, KID, PABLO, MAYOR] + EXTRAS
for ch, nm in ((MOM, 'Mom'), (EXTRAS[0], 'Ex0'), (EXTRAS[3], 'Ex3')):   # sunglasses: 80 years of light
    _box(nm + '_shades', (1.2, .08, .32), (0, -.66, .72), mat_plain('shades', '#0c0c0e', .2), ch['head'], .04)
for ch in CHARS: ch['objs'] = [o for o in ch['root'].children_recursive]
MAYOR_HAT = [o for o in MAYOR['objs'] if o.name.startswith('Mayor_brim') or o.name.startswith('Mayor_crown')]
PABLO_HAT = [o for o in PABLO['objs'] if 'chef' in o.name]
MSKIN = bpy.data.materials['Mayor_skin'].node_tree.nodes['Principled BSDF']
MSKIN.inputs['Roughness'].default_value = .08
if 'Coat Weight' in MSKIN.inputs: MSKIN.inputs['Coat Weight'].default_value = 1.0
MSKIN.inputs['Emission Color'].default_value = (1, .85, .5, 1)

# stroller
str_root = bpy.data.objects.new('stroller', None); sc.collection.objects.link(str_root)
stroller = [box((1.3, 1.9, .8), (0, 0, 1.0), mat_plain('strol', '#3d5a80', .5), .25, parent=str_root),
            box((1.35, .8, .9), (0, .65, 1.55), mat_plain('strolhood', '#2c4060', .5), .3, parent=str_root)]
for dx in (-.6, .6):
    for dy in (-.65, .65): stroller.append(cyl(.24, .14, (dx, dy, .3), mat_plain('tyre', '#18181a', .6), 14, rot=(0, math.pi / 2, 0), parent=str_root))
# dog with a flashlight on its head
dog = bpy.data.objects.new('dog', None); sc.collection.objects.link(dog)
fur = mat_plain('fur', '#c98b4a', .9); black = mat_plain('black', '#121214', .5)
dparts = [box((1.0, 2.0, 1.0), (0, 0, 1.0), fur, .22, parent=dog), box((1.05, 1.0, 1.0), (0, -1.3, 1.75), fur, .25, parent=dog),
          box((.62, .52, .45), (0, -1.9, 1.55), fur, .15, parent=dog), box((.26, .1, .2), (0, -2.17, 1.66), black, .05, parent=dog)]
DLEGS = []
for dx in (-.35, .35):
    for dy in (-.7, .7):
        p = bpy.data.objects.new('dleg', None); sc.collection.objects.link(p); p.parent = dog; p.location = (dx, dy, .7)
        dparts.append(box((.32, .32, .7), (0, 0, -.35), fur, .08, parent=p)); DLEGS.append(p)
for dx in (-.3, .3): dparts.append(box((.14, .05, .22), (dx, -1.82, 1.9), black, .03, parent=dog))
for dx in (-.42, .42): dparts.append(box((.25, .5, .5), (dx, -1.15, 2.35), mat_plain('ear', '#8a5a30', .9), .1, rot=(0, dx, 0), parent=dog))
TAIL = box((.2, .9, .2), (0, 1.25, 1.55), fur, .06, rot=(.8, 0, 0), parent=dog); dparts.append(TAIL)
dparts.append(cyl(.2, .65, (0, -1.3, 2.45), iron, 12, rot=(math.pi / 2, 0, 0), parent=dog))
LENS = mat_plain('lens', '#fff6d0', .2, '#fff6d0', 12.0)
dparts.append(cyl(.21, .05, (0, -1.64, 2.45), LENS, 12, rot=(math.pi / 2, 0, 0), parent=dog))
bpy.ops.object.light_add(type='SPOT', location=(0, -1.7, 2.45)); DOGSPOT = bpy.context.object; DOGSPOT.parent = dog
DOGSPOT.data.energy = 600; DOGSPOT.data.spot_size = math.radians(35); DOGSPOT.rotation_euler = (math.radians(95), 0, 0); dparts.append(DOGSPOT)
dog.scale = (.5, .5, .5)
# fallen chef hat
hat_root = bpy.data.objects.new('hat', None); sc.collection.objects.link(hat_root)
hatp = [cyl(.5, .35, (0, 0, .18), white, 20, parent=hat_root), sphere(.56, (0, 0, .62), white, (1, 1, .7), parent=hat_root)]

# ---------------------------------------------------------------- the giant shadow
GI = bpy.data.objects.new('giant', None); sc.collection.objects.link(GI)
gmat = mat_plain('giantm', '#0d0a1a', .9, '#1c1440', .25)
_box('g_body', (18, 12, 20), (0, 0, 10), gmat, GI, 4)
GHEAD = bpy.data.objects.new('g_head', None); sc.collection.objects.link(GHEAD); GHEAD.parent = GI; GHEAD.location = (0, 0, 21)
_box('g_headm', (16, 13, 12), (0, 0, 5), gmat, GHEAD, 4.5)
EYE = mat_plain('geye', '#fff6c0', .3, '#fff2a8', 5.0)
LIDS = []
for ex in (-3.6, 3.6):
    sphere(1.9, (ex, -6.3, 6), EYE, (1, .35, 1), 'g_eye', parent=GHEAD)
    sphere(.7, (ex, -6.9, 5.6), black, (1, .4, 1), 'g_pupil', parent=GHEAD)
    LIDS.append(_box('g_lid', (4.6, 1.2, 2.6), (ex, -6.6, 7.2), gmat, GHEAD, .6))
    _box('g_bag', (3.6, .6, .5), (ex, -6.5, 3.6), mat_plain('gbag', '#2a1c4a', .9), GHEAD, .2)
MOUTH = _box('g_mouth', (3, .5, .6), (0, -6.4, 2.2), black, GHEAD, .25)
GARMS = []
for s, ax in ((-1, -10), (1, 10)):
    a = bpy.data.objects.new('g_arm', None); sc.collection.objects.link(a); a.parent = GI; a.location = (ax, 0, 17)
    _box('g_armm', (5, 5, 16), (s * 1.5, 0, -8), gmat, a, 2.2); GARMS.append(a)
GI_OBJS = list(GI.children_recursive)
ZMAT = mat_plain('zzz', '#dfe6ff', .3, '#cfd8ff', 3.0)
ZZZ = [text('Z', (0, 0, 0), 3, ZMAT, name='zzz') for _ in range(3)]

# ---------------------------------------------------------------- camera + lights that follow the subject
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.clip_end = 900
camT = bpy.data.objects.new('camT', None); sc.collection.objects.link(camT)
cc = cam.constraints.new('TRACK_TO'); cc.target = camT
FOC = bpy.data.objects.new('focus', None); sc.collection.objects.link(FOC)
cam.data.dof.use_dof = True; cam.data.dof.focus_object = FOC
bpy.ops.object.light_add(type='AREA'); FILL = bpy.context.object; FILL.data.size = 4; FILL.data.color = hex2rgb('#fff4e8')
fcn = FILL.constraints.new('TRACK_TO'); fcn.target = FOC
bpy.ops.object.light_add(type='AREA'); RIM = bpy.context.object; RIM.data.size = 3; RIM.data.color = hex2rgb('#b8c8ff')
rcn = RIM.constraints.new('TRACK_TO'); rcn.target = FOC
bpy.ops.object.light_add(type='POINT'); GLOW = bpy.context.object; GLOW.data.color = hex2rgb('#ffd27a'); GLOW.data.use_shadow = False

# ---------------------------------------------------------------- helpers
def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))) if b != a else float(x >= b); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def L3(a, b, t): return Vector(a).lerp(Vector(b), t)
PARK = Vector((0, 0, -800))

def hide(objs, h=True):
    for o in objs:
        if o.hide_render != h: o.hide_render = h
def place(ch, pos, yaw=0, pose='stand', face='neutral', **over):
    hide(ch['objs'], False); ch['root'].location = Vector(pos); ch['root'].rotation_euler = (0, 0, math.radians(yaw))
    apply_pose(ch, pose, **over); show_face(ch, face)
def head_of(ch):
    bpy.context.view_layer.update(); return ch['head'].matrix_world @ Vector((0, 0, .62))
def walk(t, speed=9, amp=.55):
    s = math.sin(t * speed); return dict(aL=s * amp, aR=-s * amp, lL=-s * amp, lR=s * amp, lift=abs(math.cos(t * speed)) * .06)
def yaw_to(a, b): return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
def shot(pos, look_at, lens=35, focus=None, fstop=2.4, fill=50, rim=0, t=0.0, drift=0.0, shake=0.0):
    p = Vector(pos); p.x += math.sin(t * .8) * drift + math.sin(t * 31) * shake; p.z += math.sin(t * .6) * drift * .7 + math.sin(t * 27) * shake
    cam.location = p; camT.location = Vector(look_at); cam.data.lens = lens
    f = Vector(focus) if focus is not None else Vector(look_at)
    FOC.location = f; cam.data.dof.aperture_fstop = fstop
    d = (f - p); side = d.cross(Vector((0, 0, 1))).normalized()
    FILL.location = p + side * -1.2 + Vector((0, 0, 1.2)) + d * .25; FILL.data.energy = fill
    RIM.location = f + d.normalized() * 2.5 + side * 1.5 + Vector((0, 0, 1.5)); RIM.data.energy = rim

def lamps(v=1.0, mask=None, flick=None, day=True):
    for i, Lp in enumerate(LAMPS):
        k = v if mask is None else mask(i, Lp)
        if flick: k *= flick(i)
        emis(Lp['mat'], (3.0 if day else 14.0) * k)
        Lp['light'].data.energy = (0 if day else 900 * Lp['scale']) * k

GLASS = bpy.data.materials['window_glass'].node_tree.nodes['Principled BSDF']
GLASS.inputs['Emission Color'].default_value = (*hex2rgb('#ffcf7a'), 1)
def windows(v): GLASS.inputs['Emission Strength'].default_value = 5.0 * v

def set_time(day=True, stars=0.0):
    look.set_sky(WORLD, day, stars); look.sun(sc, day)
    sc.view_settings.exposure = 0.0 if day else 0.15
    windows(0.0 if day else 1.0); lamps(1.0, day=day); emis(CLOCK, 0 if day else 3)

def giant(loc, yaw=0, lean=0.0, tilt=0.0, lid=0.0, arms=(0, 0), mouth=1.0):
    hide(GI_OBJS, False); GI.location = Vector(loc); GI.rotation_euler = (lean, 0, math.radians(yaw)); GHEAD.rotation_euler = (tilt, 0, 0)
    for l in LIDS:
        h = 1.3 + 3.3 * lid; l.scale.z = h / 2.6; l.location.z = 8.5 - h / 2
    GARMS[0].rotation_euler = (arms[0], 0, 0); GARMS[1].rotation_euler = (arms[1], 0, 0)
    MOUTH.scale = (1, 1, mouth)
def giant_head():
    bpy.context.view_layer.update(); return GHEAD.matrix_world @ Vector((0, -6.5, 5.5))
def dark_inside():
    PZ_CEIL.data.energy = 0; WORLD.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.05
def night_room():
    set_time(False); BR_CEIL.data.energy = 0; MOONIN.data.energy = 140
    WORLD.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.08
    BRWIN.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*hex2rgb('#3a4f9a'), 1)

ROOM_LIGHTS = [BR_CEIL, CR_CEIL, GR_CEIL, PZ_CEIL]
def reset():
    for ch in CHARS:
        hide(ch['objs'])
        if ch['root'].location != PARK: ch['root'].location = PARK
    hide(stroller + dparts + hatp + GI_OBJS + ZZZ + truck)
    str_root.location = dog.location = hat_root.location = PARK
    GI.location = PARK; MOUTH.scale = (1, 1, 1)
    for Lr in ROOM_LIGHTS: Lr.data.energy = 900
    emis(BEDLAMP, 8); BEDL.data.energy = 250
    MOONIN.data.energy = 0; BRWIN.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*hex2rgb('#cfe6ff'), 1)
    emis(PIZZA_SIGN, 4); emis(OVEN, 6)
    SHADOWWALL.location.x = PZ.x - 20
    hide(FLAMES, False); CAKEL.data.energy = 300
    MSKIN.inputs['Emission Strength'].default_value = 0; GLOW.data.energy = 0; GLOW.location = PARK
    set_time(True)

GX = -13.0                          # giant's x (beside the town hall, not behind its clock)
SQ = Vector((0, 12.3, .22))          # where I stand in the square
RING = [SQ + Vector((math.sin(a) * 4.0, math.cos(a) * 4.0 - .6, 0)) for a in [(i - 4.5) * .5 for i in range(10)]]

# ---------------------------------------------------------------- the shots
def state(t):
    reset()
    L = LINES
    def u(lid): return max(0.0, min(1.0, (t - L[lid]['t0']) / (L[lid]['end'] - L[lid]['t0'])))
    lid = [i for i in IDS if L[i]['t0'] <= t < L[i]['end']][0]
    T0 = L[lid]['t0']

    if lid == 'l01':   # hook: a bright town where every lamp is on in broad daylight
        place(EXTRAS[0], (-6 + t * .9, 5.4, .22), -90, 'stand', 'happy', **walk(t))
        place(MOM, (4 - t * .7, 5.6, .22), 90, 'stand', 'happy', **walk(t + 1))
        if t < wf('l01', 'light'):
            k = smooth(0, wf('l01', 'light'), t)
            shot(L3((1.5, -14, 15), (1.0, -6, 4.5), k), (0, 20, 3), 26, (0, 8, 2), 8, 0, t=t)
        else:
            shot((-13.0, 1.6, .9), (-14, 3.0, 6.0), 24, (-14, 3.0, 5.8), 2.8, 0, t=t)
    elif lid == 'l02':   # streetlamps never sleep
        k = u(lid); shot(L3((-46, 5.6, 1.0), (-44, 5.6, 1.2), k), (40, 4.2, 5.2), 30, (-28, 3.0, 5.6), 4, 0, t=t)
    elif lid == 'l03':   # babies nap in sunglasses
        hide(stroller, False); str_root.location = (-6, 5.3, .22); str_root.rotation_euler = (0, 0, 0)
        place(BABY, (-6, 5.75, 1.7), 180, 'stand', 'sleepy', bx=-1.5)
        place(MOM, (-6, 7.0, .22), 0, 'stand', 'happy', aL=-1.15, aR=-1.15)
        shot((-6.5, 3.2, 3.2), (-6, 5.3, 1.8), 36, (-6, 5.0, 1.9), 2.4, 40, t=t)
    elif lid == 'l04':   # the dog wears a flashlight
        hide(dparts, False); k = u(lid); dog.location = L3((-1.5, 6.5, .22), (-1.5, 4.9, .22), k); dog.rotation_euler = (0, 0, 0)
        for i, p in enumerate(DLEGS): p.rotation_euler = (math.sin(t * 12 + i * math.pi) * .5, 0, 0)
        TAIL.rotation_euler = (.8, 0, math.sin(t * 14) * .6)
        shot((-.9, 2.2, .75), dog.location + Vector((0, -.6, .75)), 35, dog.location + Vector((0, -.8, .9)), 2.2, 30, t=t)
    elif lid == 'l05':   # grandma's candles since 1946
        for i, f in enumerate(FLAMES): f.scale.z = 1.9 + .45 * math.sin(t * 17 + i)
        if t < wf('l05', 'The'):
            place(GRANDMA, (GR.x + 2.2, .0, 0), -40, 'stand', 'happy', aL=-.9, aLy=.3)
            k = smooth(T0, wf('l05', 'The'), t)
            shot(L3((GR.x + 2.0, -4.2, 2.6), (GR.x + 1.5, -3.6, 3.2), k), (GR.x + .8, 1.2, 3.0), 30, (GR.x + .6, 1.5, 3.0), 2.8, 40, t=t)
        else:
            place(GRANDMA, (GR.x + 1.35, .2, 0), -30, 'stand', 'grin', aL=-1.2)
            shot((GR.x + 2.4, -4.2, 3.3), (GR.x + .9, 1.0, 3.2), 34, head_of(GRANDMA), 2.6, 40, t=t)
    elif lid == 'l06':
        if t < wf('l06', 'They'):   # nobody owns a light switch
            shot((GR.x + 3.1, 2.8, 1.9), (GR.x + 3.2, 4.8, 1.8), 40, (GR.x + 3.2, 4.8, 1.8), 2.8, 30, t=t, drift=.02)
        else:                         # the dark beyond the last lamp... two tired eyes
            set_time(False)
            lamps(1.0, mask=lambda i, Lp: 1.0 if Lp['pos'].x < -40 else 0.0, day=False)
            giant((-112, 1, -14), yaw=90, lid=.55)
            place(EXTRAS[4], (-50, 1.5, .22), -90, 'stand', 'scared', hz=.5)
            k = smooth(wf('l06', 'They'), L[lid]['end'], t)
            shot(L3((-45.5, -1.2, 1.9), (-46.5, -.8, 1.9), k), (-90, 2, 4.5), 30, (-50, 1.5, 1.9), 3.5, 15, 40, t=t)
    elif lid == 'l07':   # we moved in on Monday
        hide(truck, False)
        if t < wf('l07', 'and'):
            k = min(1.0, u(lid) * 2)
            place(ME, L3((-29.0, 5.4, .22), (-25.6, 5.4, .22), k), 90, 'wave', 'happy', lL=math.sin(t * 9) * .5 * (k < 1), lR=-math.sin(t * 9) * .5 * (k < 1))
            place(MOM, (-28.2, 4.6, .22), 160, 'stand', 'happy', aL=-1.3, aR=-1.3)
            shot((-23.0, 1.0, 2.0), head_of(ME) + Vector((0, 0, -.4)), 32, head_of(ME), 2.8, 40, t=t)
        else:
            place(ME, (-24.4, 5.6, .22), -10, 'wave', 'grin')
            place(EXTRAS[1], (-21.4, 9.0, .22), 200, 'stand', 'shocked', aL=-2.0, aR=-2.0, aLy=.2, aRy=-.2)
            place(EXTRAS[5], (-27.5, 9.6, .22), 160, 'stand', 'scared')
            shot((-24.0, 2.9, 2.1), (-24.2, 5.6, 2.0), 40, head_of(ME), 2.0, 40, t=t)
    elif lid == 'l08':   # that night, I turned off my bedroom light
        night_room()
        off = wf('l08', 'off'); on = 1.0 if t < off else 0.0
        emis(BEDLAMP, 8 * on); BEDL.data.energy = 250 * on
        place(ME, (BR.x - 1.2, 2.5, 0), 180, 'point', 'smirk' if on else 'blink', aR=-1.75 if on else -1.2)
        shot((BR.x + 1.5, 4.2, 2.2), (BR.x - 1.1, 2.9, 1.6), 30, head_of(ME), 2.4, 25 * on + 6, 40, t=t)
    elif lid == 'l09':   # nothing happened
        night_room(); BEDL.data.energy = 0; emis(BEDLAMP, 0)
        place(ME, (BR.x - 1.0, 2.4, 0), -15, 'stand', 'blink' if (t * 1.7) % 1 < .15 else 'neutral', aLy=.5, aRy=-.5, aL=.2, aR=.2)
        shot((BR.x - .7, -.2, 2.0), (BR.x - 1.0, 2.4, 1.9), 42, head_of(ME), 2.0, 14, 60, t=t)
    elif lid == 'l10':   # next door, a man fell out of his window
        set_time(False); k = u(lid); fx, fy = NEIGHBOR.x - 1.5, NEIGHBOR.y - 3.6
        f = smooth(.35, .62, k)
        place(MAN, (fx, fy - 1.3 * f, 3.4 - 3.2 * f), 0, 'fall' if f > 0 else 'stand', 'shocked', bx=-.9 * f, aL=-2.6 * (f > 0), aR=-2.6 * (f > 0))
        shot((NEIGHBOR.x + 2.5, 3.2, 2.2), (fx, fy, 2.4), 30, (fx, fy, 2.5), 3.0, 30, 30, t=t, shake=.03 * (smooth(.6, .63, k) - smooth(.7, .8, k)))
    elif lid == 'l11':   # a woman screamed into a lamp
        set_time(False); Lp = LAMPS[1]['pos']
        place(WOMAN, (Lp.x, Lp.y + .62, .22), 180, 'stand', 'scared', aL=-1.45, aR=-1.45, aLy=-.55, aRy=.55, hx=.1)
        shot((Lp.x - 1.6, Lp.y + 3.4, 2.1), (Lp.x, Lp.y + .5, 2.0), 40, head_of(WOMAN), 2.2, 30, 30, t=t, shake=.008)
    elif lid == 'l12':   # a kid across the street fainted, into a bigger lamp
        set_time(False); k = u(lid); Lp = BIG_LAMP['pos']
        f = smooth(.55, .75, k)
        place(KID, (Lp.x, Lp.y + 1.05, .22), 180, 'stand', 'shocked' if k < .55 else 'sleepy', bx=-.5 * f, aL=-.9 * f, aR=-.9 * f)
        shot((Lp.x + 1.6, Lp.y + 5.2, 1.7), (Lp.x, Lp.y + .8, 1.9), 32, head_of(KID), 2.6, 30, 20, t=t)
    elif lid == 'l13':   # school
        crowd = [EXTRAS[0], EXTRAS[1], EXTRAS[2], KID, EXTRAS[4], EXTRAS[5]]
        lo = wf('l13', 'They')
        place(ME, DESKS[1] + Vector((0, -.95, 0)), -20, 'sad', 'sad')
        for i, ch in enumerate(crowd):
            p = DESKS[9 + i % 3] + Vector((.55 * (i // 3) - .3, -.95, 0))
            pointing = t >= lo and i % 2 == 0
            place(ch, p, -100 if t >= lo else -170, 'point' if pointing else 'stand',
                  'grin' if t >= wf('l13', 'Lights') else ('smirk' if t >= lo else 'worried'), aR=-1.5 if pointing else 0)
        if t < lo:
            shot((CR.x - 7.4, -4.6, 3.2), (CR.x - .8, -1.0, 1.2), 24, head_of(ME), 3.2, 40, t=t)
        else:
            shot((CR.x + .2, -5.3, 2.2), (CR.x + 4.6, -2.0, 1.8), 30, head_of(crowd[1]), 2.6, 40, t=t)
    elif lid == 'l14':   # every shadow leaned toward the hill
        if t < wf('l14', 'Every'):
            place(ME, (-10, 5.4, .22), 0, 'stand', 'worried', hz=.35 * math.sin(t * 2))
            shot((-9.6, 2.6, 2.0), (-10, 5.4, 2.0), 42, head_of(ME), 2.0, 40, t=t)
        else:
            SUN.rotation_euler = (math.radians(77), 0, 0); SUN.data.energy = 5.0
            for ch, p in zip([ME, MAN, WOMAN, KID, EXTRAS[0], EXTRAS[3]], [(-3, 5.4), (2.5, 5.6), (-8, 5.3), (6.5, 5.2), (-12, 5.6), (10, 5.4)]):
                place(ch, (p[0], p[1], .22), 0, 'stand', 'neutral')
            k = smooth(wf('l14', 'Every'), L[lid]['end'], t)
            shot(L3((0, -10, 9), (0, -9, 12), k), (0, 30, 2), 24, (0, 6, 1), 8, 0, t=t)
    elif lid == 'l15':
        if t < wf('l15', 'And'):     # I heard a yawn (in bed, scared)
            night_room(); BEDL.data.energy = 0; emis(BEDLAMP, 0)
            place(ME, (BR.x - 3, 1.8, .85), 0, 'stand', 'scared', lL=-1.5, lR=-1.5, aL=-.6, aR=-.6, hz=-.5)
            shot((BR.x - 2.0, -1.8, 2.3), head_of(ME) + Vector((0, 0, -.35)), 34, head_of(ME), 2.2, 14, 60, t=t, shake=.004)
        else:                          # the streetlamps flickered
            set_time(False)
            lamps(1.0, flick=lambda i: .15 + .85 * (math.sin(t * 21 + i * 1.9) > -.1), day=False)
            shot((-20, -2.2, 1.6), (20, 4, 4.5), 28, (-7, -4.5, 5.5), 4, 0, t=t)
    elif lid == 'l16':   # pizza shop power went out; Pablo in the dark
        out = wf('l16', 'out')
        if t < wf('l16', 'Pablo'):
            emis(PIZZA_SIGN, 4 if t < out else 0)
            k = smooth(T0, wf('l16', 'Pablo'), t)
            shot(L3((20, -3, 2.2), (21, -1.5, 2.4), k), (24, 9.5, 3.5), 28, (24, 9.5, 3.5), 5, 0, t=t)
        else:
            dark_inside(); emis(OVEN, 2.0)
            place(PABLO, (PZ.x, .3, 0), 0, 'stand', 'worried', aL=-.2, aR=-.2)
            shot((PZ.x + .7, -3.2, 2.3), (PZ.x, .3, 2.2), 38, head_of(PABLO), 2.2, 8, 30, t=t)
    elif lid == 'l17':   # oh no
        dark_inside(); emis(OVEN, 2.0)
        place(PABLO, (PZ.x, .3, 0), 0, 'shock', 'shocked')
        shot((PZ.x + .3, -2.2, 2.5), (PZ.x, .3, 2.45), 45, head_of(PABLO), 2.0, 8, 40, t=t, shake=.01)
    elif lid == 'l18':   # the shadow slides over the wall; Pablo gone; only the hat
        dark_inside(); emis(OVEN, 2.0)
        gone = wf('l18', 'Pablo')
        SHADOWWALL.location.x = lerp(PZ.x - 12, PZ.x + .5, smooth(T0, gone, t))
        if t < gone:
            place(PABLO, (PZ.x, .3, 0), 0, 'shock', 'scared')
            shot((PZ.x + .9, -4.2, 2.2), (PZ.x, 1.5, 2.0), 30, head_of(PABLO), 2.8, 8, 30, t=t)
        elif t < wf('l18', 'Only'):
            shot((PZ.x + .9, -4.2, 2.2), (PZ.x, 1.5, 2.0), 30, (PZ.x, .3, 2.0), 2.8, 8, 30, t=t)
        else:
            hide(hatp, False); hat_root.location = (PZ.x, .2, 0)
            shot((PZ.x + .9, -2.6, 1.3), (PZ.x, .2, .5), 38, (PZ.x, .2, .5), 2.2, 10, 40, t=t)
    elif lid == 'l19':   # the town surrounded me; the mayor; shiny head; bulb factory
        up, sh, fa = wf('l19', 'Up'), wf('l19', 'Shiniest'), wf('l19', 'He')
        crowd = [MAN, WOMAN, KID, GRANDMA, MOM] + EXTRAS
        for i, ch in enumerate(crowd[:10]):
            place(ch, RING[i], yaw_to(RING[i], SQ), 'stand', 'angry' if i % 2 else 'worried')
        place(ME, SQ, 0, 'stand', 'worried')
        if t < up:
            k = smooth(T0, up, t)
            shot(L3((0, 9, 14), (0, 9.5, 12), k), (0, 12, 0), 26, (0, 12.3, 1), 8, 20, t=t)
        elif t < sh:     # low hero shot of the mayor stepping in
            k = smooth(up, sh, t)
            place(MAYOR, (0, lerp(6.6, 7.6, k), .22), 180, 'stand', 'smirk', **walk(t, 7, .35 * (1 - k)))
            shot((.9, 11.0, .9), (0, 7.3, 2.6), 26, head_of(MAYOR), 2.6, 40, t=t)
        elif t < fa:     # hat off: shiniest head in town
            place(MAYOR, (0, 7.6, .22), 180, 'stand', 'smirk', aR=-2.9, aRy=-.3)
            hide(MAYOR_HAT)
            GLOW.location = head_of(MAYOR) + Vector((.8, 1.2, .9)); GLOW.data.energy = 60
            shot((.5, 9.9, 2.8), (0, 7.6, 2.6), 50, head_of(MAYOR), 2.0, 60, 40, t=t)
        else:            # the light bulb factory
            k = smooth(fa, L[lid]['end'], t)
            shot(L3((40, 20, 6), (42, 22, 7), k), (58, 48, 10), 30, (58, 46, 10), 8, 0, t=t)
    elif lid == 'l20':   # mayor: tonight you sit in the square
        place(MAYOR, (0, 9.6, .22), 180, 'point', 'angry', aR=-1.6)
        place(ME, SQ, 0, 'stand', 'scared')
        for i, ch in enumerate([MAN, WOMAN, EXTRAS[0], EXTRAS[1], EXTRAS[3]]):
            p = RING[(i * 2 + 1) % 10] + Vector((0, 1.2, 0)); place(ch, p, yaw_to(p, SQ), 'stand', 'angry')
        tn, iff = wf('l20', 'Tonight'), wf('l20', 'If')
        if t < tn:
            shot((1.1, 13.6, 2.6), (0, 9.6, 2.5), 45, head_of(MAYOR), 2.0, 50, 30, t=t)
        elif t < iff:
            shot((-2.4, 10.0, 2.1), (0, 12.3, 1.95), 45, head_of(ME), 2.0, 50, 30, t=t)
        else:
            show_face(MAYOR, 'evil')
            shot((0.1, 11.0, 2.5), (0, 9.6, 2.55), 38, head_of(MAYOR), 1.8, 60, 30, t=t)
    elif lid == 'l21':   # they turned off one lamp. Mine.
        set_time(False); mine = wf('l21', 'Mine')
        lamps(1.0, mask=lambda i, Lp: 0.0 if (Lp is SQ_LAMP and t >= mine - .2) else 1.0, day=False)
        place(ME, (0, 12.95, .3), 0, 'sad', 'worried' if t < mine else 'sad', lL=-1.5, lR=-1.5, lift=-.55)
        if t < wf('l21', 'And'):
            shot((2.6, 6.8, 3.2), (0.8, 13.2, 2.4), 28, head_of(ME), 3.0, 20 if t < mine else 8, 30, t=t)
        else:
            shot((.4, 10.2, 1.8), head_of(ME) + Vector((0, 0, -.3)), 40, head_of(ME), 2.0, 8, 40, t=t)
    elif lid == 'l22':   # the hill moved: a shadow taller than town hall, two tired eyes
        set_time(False); lamps(1.0, mask=lambda i, Lp: 0.0 if Lp is SQ_LAMP else 1.0, day=False)
        k = u(lid); rise = smooth(.05, .45, k); ey = wf('l22', 'with')
        giant((GX, 62, lerp(-36, -1, rise)), lid=lerp(1.0, .5, smooth(ey, ey + .6, t)))
        place(ME, (0, 12.95, .3), 0, 'sad', 'scared', lL=-1.5, lR=-1.5, lift=-.55)
        if t < ey:
            shot(L3((1.6, 3.5, 1.5), (1.4, 2.5, 1.2), k), (GX * .5, 30, 12 + 14 * rise), 24, head_of(ME), 5, 14, 20, t=t,
                 shake=.04 * (smooth(.08, .2, k) - smooth(.6, .7, k)))
        else:
            gh = giant_head(); shot(gh + Vector((-9, -14, -2)), gh, 40, gh, 4, 250, t=t)
    elif lid == 'l23':   # it bent down and whispered: is it bedtime yet?
        set_time(False); lamps(1.0, mask=lambda i, Lp: 0.0 if Lp is SQ_LAMP else 1.0, day=False)
        k = u(lid); bend = smooth(0, .45, k); talk = t > wf('l23', 'Is')
        giant((GX, 44, -4 - 3 * bend), yaw=-15 * bend, lean=.45 * bend, lid=.5, arms=(-.5 * bend, -.5 * bend), mouth=1 + .6 * talk * abs(math.sin(t * 10)))
        place(ME, SQ, yaw_to(SQ, (GX, 44)), 'stand', 'shocked')
        if not talk:
            shot((2.6, 7.0, 1.2), (GX * .6, 30, 18), 24, head_of(ME), 4, 10, 30, t=t)
        else:
            gh = giant_head(); shot(gh + Vector((-7, -9, -2.5)), gh, 35, gh, 4, 250, t=t)
    elif lid == 'l24':   # it wasn't hungry. It was tired. 80 years of lights.
        set_time(False); lamps(1.0, mask=lambda i, Lp: 0.0 if Lp is SQ_LAMP else 1.0, day=False)
        hu, ei = wf('l24', 'It'), wf('l24', 'Eighty')
        yawn = smooth(hu + .5, hu + .9, t) - smooth(ei - .5, ei - .1, t)
        giant((GX, 44, -7), yaw=-15, lean=.45, lid=.55 + .35 * yawn, arms=(-.5, -.5), mouth=1 + 5 * yawn)
        if t < hu:
            place(ME, SQ, -15, 'stand', 'determined')
            shot((-.6, 9.5, 2.0), (0, 12.3, 2.0), 45, head_of(ME), 2.0, 30, 40, t=t)
        elif t < ei:
            gh = giant_head(); shot(gh + Vector((-8, -11, -1)), gh + Vector((0, 0, -2)), 32, gh, 4, 300, t=t)
        else:   # the town from the giant's eyes: all lights blazing
            k = smooth(ei, L[lid]['end'], t)
            shot(L3((-34, 28, 22), (-32, 26, 20), k), (0, 0, 2), 24, (0, 0, 2), 8, 0, t=t)
    elif lid == 'l25':   # took them to sing it lullabies
        set_time(False); lamps(1.0, mask=lambda i, Lp: 0.0 if Lp is SQ_LAMP else 1.0, day=False)
        giant((GX, 44, -7), yaw=-15, lean=.45, lid=.7, arms=(-.9, -.9))
        place(ME, SQ, yaw_to(SQ, (GX, 44)), 'stand', 'worried')
        shot((2.5, 4.5, 2.0), (GX * .6, 30, 14), 26, head_of(ME), 5, 10, 30, t=t)
    elif lid == 'l26':   # behind the hill: everyone who vanished, singing
        set_time(False)
        sway = math.sin(t * 2.2) * .14
        for i, ch in enumerate([PABLO, EXTRAS[2], EXTRAS[3], EXTRAS[5], WOMAN]):
            place(ch, (-4.5 + i * 2.2, 103, 10.0 - abs(i - 2) * .3), 180, 'stand', 'sleepy', bz=sway * (1 if i % 2 else -1), aL=-2.5, aR=-.2)
        hide(PABLO_HAT)
        k = u(lid); shot(L3((3, 114, 12.5), (1, 113, 12.0), k), (0, 103, 11.5), 30, head_of(PABLO), 3.0, 120, 60, t=t)
    elif lid == 'l27':   # one minute of dark
        set_time(False); lamps(1.0, mask=lambda i, Lp: 0.0 if Lp is SQ_LAMP else 1.0, day=False)
        crowd = [MAN, WOMAN, GRANDMA, MAYOR, MOM, EXTRAS[0]]
        for i, ch in enumerate(crowd):
            p = SQ + Vector((-4.5 + i * 1.8, -4.5 - (i % 2) * .8, 0)); place(ch, p, yaw_to(p, SQ), 'stand', 'worried')
        place(ME, SQ + Vector((0, .6, .62)), 0, 'point', 'determined', aR=-1.8)
        if t < wf('l27', 'One', 1):
            shot((.8, 9.4, 2.4), SQ + Vector((0, .6, 2.6)), 40, head_of(ME), 2.0, 40, 30, t=t)
        else:
            shot((1.0, 11.5, 2.6), (0, 7.5, 1.8), 30, head_of(MAYOR), 2.6, 40, 30, t=t)
    elif lid == 'l28':   # lamps off one by one; the stars
        k = u(lid); st = wf('l28', 'we')
        set_time(False, stars=smooth(st - .6, st + .6, t))
        order = lambda i, Lp: 0.0 if (Lp['pos'] - Vector((-45, 0, 0))).length / 95 < smooth(0, .5, k) * 1.05 else 1.0
        lamps(1.0, mask=order, day=False); windows(1 - smooth(0, .5, k))
        giant((GX, 62, -2), lid=.75)
        if t < wf('l28', 'And'):
            shot((-48, -1.5, 2.2), (30, 3, 3.5), 26, (-20, 3, 4), 6, 0, t=t)
        else:
            for i, ch in enumerate([ME, MAN, WOMAN, KID, GRANDMA]):
                place(ch, SQ + Vector((-2.4 + i * 1.2, -.6 * (i % 2), 0)), 180, 'stand', 'happy' if t > st else 'neutral', hx=.6 if t > st else 0)
            shot((.4, 6.6, .7), (0, 20, 14), 20, head_of(ME), 4, 20, 40, t=t)
    elif lid == 'l29':   # curled up snoring; grandma blows the candles
        gb = wf('l29', 'Grandma')
        if t < gb:
            set_time(False, stars=1.0); lamps(0.0, day=False); windows(0)
            giant((0, 52, -10), lid=1.0, lean=-.1, arms=(.7, .7))
            for i, z in enumerate(ZZZ):
                z.hide_render = False; ph = (t * .5 + i / 3) % 1
                z.location = (5 + ph * 7, 44, 22 + ph * 10); z.rotation_euler = (math.pi / 2, 0, 0); z.scale = (1 + ph,) * 3
            shot((26, -26, 16), (0, 24, 6), 22, (0, 30, 6), 10, 0, t=t)
        else:
            k = smooth(gb, L[lid]['end'], t); blow = smooth(.25, .6, k)
            GR_CEIL.data.energy = 250
            for i, f in enumerate(FLAMES): f.hide_render = (i / 9) < blow
            CAKEL.data.energy = 300 * (1 - blow)
            place(GRANDMA, (GR.x + 1.5, -.1, 0), -45, 'stand', 'talk' if k < .65 else 'sleepy', bx=.15)
            shot((GR.x + 3.4, -3.4, 3.0), (GR.x + .8, 1.0, 3.2), 30, head_of(GRANDMA), 2.6, 30, 30, t=t)
    elif lid == 'l30':   # the mayor is the shadow's night light
        set_time(False, stars=1.0); lamps(0.0, day=False); windows(0)
        if t < wf('l30', 'The', 1):
            place(MAYOR, (0, 9.6, .22), 180, 'stand', 'worried')
            shot((.6, 12.4, 2.5), (0, 9.6, 2.5), 45, head_of(MAYOR), 2.0, 50, 40, t=t)
        else:
            giant((9, 44, -10), lid=1.0, lean=.2, arms=(-.9, -.9))
            place(MAYOR, (5.8, 27.3, 9.5), 0, 'stand', 'sad', aL=-.3, aR=-.3)
            hide(MAYOR_HAT)
            g = smooth(wf('l30', 'The', 1) + .5, wf('l30', 'The', 1) + 1.3, t)
            MSKIN.inputs['Emission Strength'].default_value = 4.0 * g
            GLOW.location = head_of(MAYOR) + Vector((0, -.6, .3)); GLOW.data.energy = 500 * g
            shot((8.5, 19.5, 11.0), (7.0, 32, 14.5), 30, head_of(MAYOR), 4, 20, 0, t=t)
    else:                # l31: like & subscribe, then lights off
        night_room(); MOONIN.data.energy = 100
        off = wf('l31', "It's"); on = 1.0 if t < off else 0.0
        emis(BEDLAMP, 8 * on); BEDL.data.energy = 250 * on
        place(ME, (BR.x - 3, 1.7, .85), 0, 'wave' if t < wf('l31', 'Then') else 'stand', 'happy' if on else 'sleepy', lL=-1.5, lR=-1.5)
        shot((BR.x - 2.0, -2.0, 2.4), head_of(ME) + Vector((0, 0, -.4)), 34, head_of(ME), 2.2, 30 * on + 5, 30, t=t)

# ---------------------------------------------------------------- render loop
ALL_LIGHTS = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name != 'SUN']
if os.environ.get('NOGLARE'): sc.render.use_compositing = False
os.makedirs(OUT, exist_ok=True)
times = ONLY if ONLY else [i / FPS_RENDER for i in range(int(DUR * FPS_RENDER) + 1)]
import shutil
def signature():
    """everything that can change between frames; equal signature = identical image, so copy instead of render."""
    bpy.context.view_layer.update()
    sig = [round(sc.view_settings.exposure, 4), cam.data.lens, round(cam.data.dof.aperture_fstop, 3)]
    for o in bpy.data.objects:
        if o.type in ('MESH', 'LIGHT', 'CAMERA', 'FONT') and not o.hide_render:
            sig.append((o.name, tuple(round(v, 4) for row in o.matrix_world for v in row)))
            if o.type == 'LIGHT': sig.append(round(o.data.energy, 3))
    for m in bpy.data.materials:
        if m.node_tree:
            n = m.node_tree.nodes
            if 'FaceMap' in n: sig.append(tuple(n['FaceMap'].inputs['Location'].default_value))
            b = n.get('Principled BSDF')
            if b: sig.append(round(b.inputs['Emission Strength'].default_value, 3))
    for n in WORLD.node_tree.nodes:
        if n.type == 'VALUE': sig.append(round(n.outputs[0].default_value, 3))
        if n.type == 'BACKGROUND': sig.append(round(n.inputs['Strength'].default_value, 3))
    return hashlib.md5(repr(sig).encode()).hexdigest()
import hashlib

def render_one(i, t, path, prev):
    """prev = (sig, path) of the last rendered frame; returns the new prev."""
    t0 = time.time(); state(t)
    for o in ALL_LIGHTS:
        h = o.data.energy <= 0.001
        if o.hide_render != h: o.hide_render = h
    sg = signature() if not ONLY else None
    if sg is not None and sg == prev[0] and prev[1] and os.path.exists(prev[1]):
        shutil.copyfile(prev[1], path); print('COPY', i, flush=True); return (sg, path)
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    print('FRAME', i, round(time.time() - t0, 1), flush=True)
    return (sg, path)

ONLY_IDX = set(int(x) for x in open(os.environ['IDX_FILE']).read().split()) if os.environ.get('IDX_FILE') else None
todo = []
for i, t in enumerate(times):
    if not ONLY and i % NS != K: continue
    if ONLY_IDX is not None and i not in ONLY_IDX: continue
    path = os.path.join(OUT, f't{t:07.3f}.png' if ONLY else f'f{i:05d}.png')
    if not ONLY and os.path.exists(path) and os.path.getsize(path) > 10000: continue
    todo.append((i, t, path))

# Blender's software renderer segfaults after ~18 renders in one process. The scene is built once here;
# each batch renders in a forked child, so a crash costs one frame instead of a full rebuild.
BATCH = int(os.environ.get('BATCH', 12))
STATE = os.path.join(OUT, f'_prev_{K}.json')
while todo:
    batch = todo[:BATCH]
    pid = os.fork()
    if pid == 0:
        try:
            prev = tuple(json.load(open(STATE))) if os.path.exists(STATE) else (None, None)
            for i, t, path in batch:
                prev = render_one(i, t, path, prev)
                json.dump(list(prev), open(STATE, 'w'))
        finally:
            sys.stdout.flush(); os._exit(0)
    os.waitpid(pid, 0)
    done = [b for b in batch if os.path.exists(b[2]) and os.path.getsize(b[2]) > 10000]
    if not done:
        print('batch failed, retrying', batch[0][0], flush=True)
    todo = [b for b in todo if b not in done]
print('DONE shard', K)
