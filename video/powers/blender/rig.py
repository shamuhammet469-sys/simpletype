"""Blocky R6-style character rig for Blender (original build, no Roblox assets).

Hierarchy (all Empties, so animation = keyframing pivot rotations):
  <name>            root: place + turn the character (location / rotation_euler.z)
    <name>.body     bob/lean
      <name>.head   head pivot (neck)
      <name>.armL / armR   shoulder pivots (rotate X to swing)
      <name>.legL / legR   hip pivots

Facing: the character faces -Y (toward a camera placed at negative Y).
Units: character is ~5 units tall before scale; default scale 0.5 -> 2.5 m.
Faces: a 4x4 atlas; set_face(ch, 'shocked', frame) keys the UV offset with CONSTANT interpolation.
"""
import bpy
from mathutils import Vector

from faces import FACES  # noqa: E402  (blender/ must be on sys.path)


def _mat(name, color, rough=0.55, emit=None, emit_strength=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    return m


def hex2rgb(h):
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(ch * 2 for ch in h)
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)  # sRGB -> linear


def _empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.3
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    e.rotation_mode = 'XYZ'
    return e


def _box(name, size, loc, mat, parent, bevel=0.12):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.location = loc
    o.parent = parent
    mod = o.modifiers.new('bevel', 'BEVEL')
    mod.width = bevel
    mod.segments = 3
    mod.limit_method = 'NONE'
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def face_material(name, atlas_path):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage')
    img = bpy.data.images.get('face_atlas') or bpy.data.images.load(atlas_path)
    img.name = 'face_atlas'
    tex.image = img
    tex.interpolation = 'Closest' if False else 'Linear'
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.name = 'FaceMap'
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Scale'].default_value = (0.25, 0.25, 1)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tex.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.6
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'DITHERED'
    return m


def make_character(name, atlas_path, skin='#f5c99b', shirt='#e8542c', pants='#2b3350', shoes='#f2f2f2',
                   hair=None, hair_style='short', hood=None, accessory=None, scale=0.5):
    S, P, K = _mat(name + '_skin', hex2rgb(skin)), _mat(name + '_shirt', hex2rgb(shirt)), _mat(name + '_pants', hex2rgb(pants))
    root = _empty(name)
    body = _empty(name + '.body', root)
    _box(name + '_torso', (2, 1, 2), (0, 0, 3), P, body)
    head = _empty(name + '.head', body, (0, 0, 4))
    _box(name + '_headm', (1.25, 1.2, 1.2), (0, 0, 0.62), S, head, bevel=0.3)
    # face decal (faces -Y)
    bpy.ops.mesh.primitive_plane_add(size=1.05)
    f = bpy.context.object
    f.name = name + '_face'
    f.rotation_euler = (1.5708, 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    f.location = (0, -0.607, 0.6)
    f.parent = head
    fm = face_material(name + '_facemat', atlas_path)
    f.data.materials.append(fm)
    if hair:
        H = _mat(name + '_hair', hex2rgb(hair), rough=0.7)
        if hair_style == 'short':
            _box(name + '_hair1', (1.35, 1.3, .42), (0, .02, 1.2), H, head, .14)
            _box(name + '_hair2', (1.35, .4, 1.0), (0, .48, .8), H, head, .12)
        elif hair_style == 'spiky':
            _box(name + '_hair1', (1.35, 1.3, .5), (0, .02, 1.22), H, head, .14)
            for i, x in enumerate((-.45, 0, .45)):
                bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=.32, depth=.7, location=(x, -.1 + .2 * (i % 2), 1.7))
                c = bpy.context.object; c.parent = head; c.data.materials.append(H); c.name = f'{name}_spike{i}'
        elif hair_style == 'long':
            _box(name + '_hair1', (1.35, 1.3, .42), (0, .02, 1.2), H, head, .14)
            _box(name + '_hair2', (1.4, .45, 1.9), (0, .5, .35), H, head, .14)
        elif hair_style == 'cap':
            _box(name + '_cap', (1.35, 1.32, .45), (0, 0, 1.22), H, head, .12)
            _box(name + '_brim', (1.3, .8, .12), (0, -.85, 1.05), H, head, .05)
    if hood:
        Hd = _mat(name + '_hood', hex2rgb(hood))
        _box(name + '_hood', (1.55, .55, 1.4), (0, .55, .6), Hd, head, .2)
    if accessory == 'chef':
        W = _mat(name + '_chef', (0.9, 0.9, 0.9), 0.8)
        _box(name + '_chefband', (1.32, 1.28, .35), (0, 0, 1.25), W, head, .1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.85, location=(0, 0, 1.85)); c = bpy.context.object
        c.scale = (1, 1, .7); c.parent = head; c.data.materials.append(W); c.name = name + '_chefpuff'
        for pp in c.data.polygons: pp.use_smooth = True
    if accessory == 'tie':
        _box(name + '_tie', (.32, .08, 1.3), (0, -.52, -1.0), _mat(name + '_tiem', (0.5, 0.02, 0.02), .4), head, .05)
    if accessory == 'bun':
        _box(name + '_bun', (.7, .7, .6), (0, .35, 1.45), bpy.data.materials.get(name + '_hair') or _mat(name + '_bunm', (0.8, 0.8, 0.8)), head, .3)
    if accessory == 'glasses':
        G = _mat(name + '_glass', (0.02, 0.02, 0.02), 0.3)
        _box(name + '_glasses', (1.2, .08, .32), (0, -.66, .72), G, head, .04)
    arms, legs = [], []
    for side, x in (('L', -1.5), ('R', 1.5)):
        a = _empty(f'{name}.arm{side}', body, (x, 0, 3.9))
        _box(f'{name}_arm{side}', (.95, .95, 2), (0, 0, -1), P, a)
        _box(f'{name}_hand{side}', (.9, .9, .5), (0, 0, -1.8), S, a, .16)
        arms.append(a)
        g = _empty(f'{name}.leg{side}', body, (x / 3, 0, 2))
        _box(f'{name}_leg{side}', (.98, .98, 2), (0, 0, -1), K, g)
        _box(f'{name}_shoe{side}', (1.0, 1.15, .38), (0, -.08, -1.82), _mat(name + '_shoes', hex2rgb(shoes)), g, .12)
        legs.append(g)
    root.scale = (scale,) * 3
    return {'root': root, 'body': body, 'head': head, 'armL': arms[0], 'armR': arms[1], 'legL': legs[0], 'legR': legs[1],
            'facemat': fm, 'name': name}


def set_face(ch, face, frame):
    i = FACES.index(face)
    mp = ch['facemat'].node_tree.nodes['FaceMap']
    # atlas row 0 is at the top of the image; UV v grows upward
    mp.inputs['Location'].default_value = ((i % 4) * .25, (3 - i // 4) * .25, 0)
    mp.inputs['Location'].keyframe_insert('default_value', frame=frame)
    _constant(ch['facemat'].node_tree)


def _constant(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


def _fcurves(action):
    if hasattr(action, 'fcurves') and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except Exception:
            pass
    out = []  # Blender 4.4+/5.x layered actions
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in getattr(strip, 'channelbags', []):
                out += list(bag.fcurves)
    return out


POSES = {
    'stand':  dict(aL=0, aR=0, lL=0, lR=0, bx=0),
    'wave':   dict(aR=-2.7, aRy=-.4),
    'point':  dict(aR=-1.5),
    'cheer':  dict(aL=-2.8, aR=-2.8, aLy=.4, aRy=-.4),
    'shock':  dict(aL=-.6, aR=-.6, aLy=.5, aRy=-.5, bx=-.12),
    'fight':  dict(aL=-1.2, aR=-.6, lL=.3, lR=-.3, bx=.1),
    'cast':   dict(aL=-1.6, aR=-1.6, aLy=.2, aRy=-.2, bx=.1),
    'sad':    dict(aL=.1, aR=.1, hx=.35, bx=.15),
    'fall':   dict(aL=-2.9, aR=-2.9, lL=.6, lR=-.4, bx=-.4),
}


def key_pose(ch, frame, pose='stand', **over):
    p = dict(aL=0, aR=0, aLy=0, aRy=0, lL=0, lR=0, bx=0, hx=0, hz=0)
    p.update(POSES.get(pose, {}))
    p.update(over)
    # arm swing = rotation about X; side raise = Y
    for k, obj, rot in (('aL', ch['armL'], (p['aL'], p['aLy'], 0)), ('aR', ch['armR'], (p['aR'], p['aRy'], 0)),
                        ('lL', ch['legL'], (p['lL'], 0, 0)), ('lR', ch['legR'], (p['lR'], 0, 0)),
                        ('b', ch['body'], (p['bx'], 0, 0)), ('h', ch['head'], (p['hx'], 0, p['hz']))):
        obj.rotation_euler = rot
        obj.keyframe_insert('rotation_euler', frame=frame)


def key_walk(ch, f0, f1, start, end, run=False):
    """Move root from start to end between frames, with a limb cycle."""
    root = ch['root']
    d = Vector(end) - Vector(start)
    import math
    root.rotation_euler.z = math.atan2(d.x, -d.y)  # face direction of travel (-Y forward)
    root.keyframe_insert('rotation_euler', frame=f0)
    root.location = start; root.keyframe_insert('location', frame=f0)
    root.location = end; root.keyframe_insert('location', frame=f1)
    step = 4 if run else 6
    amp = 1.0 if run else .6
    s = 1
    for f in range(f0, f1 + 1, step):
        key_pose(ch, f, aL=s * amp, aR=-s * amp, lL=-s * amp, lR=s * amp, bx=.15 if run else 0)
        s = -s


def apply_pose(ch, pose='stand', **over):
    """Set a pose directly (no keyframes) - used by the per-frame renderer."""
    p = dict(aL=0, aR=0, aLy=0, aRy=0, lL=0, lR=0, bx=0, by=0, bz=0, hx=0, hz=0, lift=0)
    p.update(POSES.get(pose, {}))
    p.update(over)
    ch['armL'].rotation_euler = (p['aL'], p['aLy'], 0)
    ch['armR'].rotation_euler = (p['aR'], p['aRy'], 0)
    ch['legL'].rotation_euler = (p['lL'], 0, 0)
    ch['legR'].rotation_euler = (p['lR'], 0, 0)
    ch['body'].rotation_euler = (p['bx'], p['by'], p['bz'])
    ch['body'].location = (0, 0, p['lift'])
    ch['head'].rotation_euler = (p['hx'], 0, p['hz'])


def show_face(ch, face):
    i = FACES.index(face)
    ch['facemat'].node_tree.nodes['FaceMap'].inputs['Location'].default_value = ((i % 4) * .25, (3 - i // 4) * .25, 0)
