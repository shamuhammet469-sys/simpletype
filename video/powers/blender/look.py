"""Daylight "Roblox story" look: sky with clouds, textured grass, asphalt, brick, siding,
modern street lamps, trees, plus character dressing (hair meshes, top hat, mustache, sash, suit).
Everything is procedural and original (no downloaded assets)."""
import bpy, math, random
from mathutils import Vector
from rig import _mat, _box, hex2rgb


# ------------------------------------------------------------------ render / colour
def setup_render(sc, w=720, h=1280, samples=8):
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = samples
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = 'PNG'
    vt = [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items]
    sc.view_settings.view_transform = 'AgX' if 'AgX' in vt else 'Filmic'
    looks = [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items]
    for cand in ('AgX - Punchy', 'Punchy', 'AgX - Medium High Contrast', 'Medium High Contrast'):
        if cand in looks:
            sc.view_settings.look = cand; break
    sc.view_settings.exposure = 0.0
    for attr, val in (('use_gtao', True), ('gtao_distance', 1.5), ('use_shadows', True), ('shadow_ray_count', 2),
                      ('shadow_step_count', 8), ('use_raytracing', False)):
        if hasattr(sc.eevee, attr):
            try: setattr(sc.eevee, attr, val)
            except Exception: pass


# ------------------------------------------------------------------ node helpers
def _nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links


def mat_grass(name='grass'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); N, L = _nodes(m)
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .95
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 6; n1.inputs['Detail'].default_value = 4
    n2 = N.new('ShaderNodeTexVoronoi'); n2.inputs['Scale'].default_value = 90
    L.new(tc.outputs['Object'], n1.inputs['Vector']); L.new(tc.outputs['Object'], n2.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .35; ramp.color_ramp.elements[0].color = (*hex2rgb('#3f8a2f'), 1)
    ramp.color_ramp.elements[1].position = .7; ramp.color_ramp.elements[1].color = (*hex2rgb('#6cb94a'), 1)
    mix = N.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; mix.inputs[1].default_value = .35
    L.new(n2.outputs['Distance'], mix.inputs[0]); L.new(n1.outputs['Fac'], mix.inputs[2])
    L.new(mix.outputs[0], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .55; bump.inputs['Distance'].default_value = .05
    L.new(n2.outputs['Distance'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_asphalt(name='asphalt'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); N, L = _nodes(m)
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .9
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 120; n.inputs['Detail'].default_value = 2
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*hex2rgb('#4a4d53'), 1); ramp.color_ramp.elements[1].color = (*hex2rgb('#6a6d73'), 1)
    L.new(n.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .25
    L.new(n.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_brick(name='brick', c1='#9c4a32', c2='#b8614a', mortar='#d8d0c4'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); N, L = _nodes(m)
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .85
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 1.6; br.inputs['Mortar Size'].default_value = .018
    br.inputs['Color1'].default_value = (*hex2rgb(c1), 1); br.inputs['Color2'].default_value = (*hex2rgb(c2), 1)
    br.inputs['Mortar'].default_value = (*hex2rgb(mortar), 1)
    # brick texture on vertical walls: use object coords swizzled (x+y, z)
    sep = N.new('ShaderNodeSeparateXYZ'); comb = N.new('ShaderNodeCombineXYZ'); add = N.new('ShaderNodeMath')
    L.new(tc.outputs['Object'], sep.inputs[0]); L.new(sep.outputs['X'], add.inputs[0]); L.new(sep.outputs['Y'], add.inputs[1])
    L.new(add.outputs[0], comb.inputs['X']); L.new(sep.outputs['Z'], comb.inputs['Y'])
    L.new(comb.outputs[0], br.inputs['Vector']); L.new(br.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .4; bump.invert = True
    L.new(br.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_siding(name='siding', color='#eef0f0'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); N, L = _nodes(m)
    b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .6; b.inputs['Base Color'].default_value = (*hex2rgb(color), 1)
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    w = N.new('ShaderNodeMath'); w.operation = 'FRACT'; mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 3.2
    L.new(sep.outputs['Z'], mul.inputs[0]); L.new(mul.outputs[0], w.inputs[0])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .5
    L.new(w.outputs[0], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_plain(name, color, rough=.55, emit=None, strength=0.0):
    return _mat(name, hex2rgb(color), rough, hex2rgb(emit) if emit else None, strength)


# ------------------------------------------------------------------ world
def world_sky(sc, day=True):
    w = bpy.data.worlds.get('sky') or bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
    N = w.node_tree.nodes; L = w.node_tree.links
    for n in list(N):
        if n.type not in ('BACKGROUND', 'OUTPUT_WORLD'): N.remove(n)
    bg = N['Background']
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    grad = N.new('ShaderNodeValToRGB'); L.new(sep.outputs['Z'], grad.inputs['Fac'])
    e = grad.color_ramp.elements
    e[0].position = .5; e[1].position = .62
    # clouds: stretched noise, only above the horizon
    noise = N.new('ShaderNodeTexNoise'); noise.name = 'CLOUDN'
    noise.inputs['Scale'].default_value = 4.0; noise.inputs['Detail'].default_value = 6; noise.inputs['Roughness'].default_value = .55
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 3.2)
    L.new(tc.outputs['Generated'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], noise.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.name = 'CLOUDR'
    cr.color_ramp.elements[0].position = .6; cr.color_ramp.elements[1].position = .75
    L.new(noise.outputs['Fac'], cr.inputs['Fac'])
    up = N.new('ShaderNodeMapRange'); up.inputs['From Min'].default_value = .5; up.inputs['From Max'].default_value = .56
    L.new(sep.outputs['Z'], up.inputs['Value'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(cr.outputs['Color'], mul.inputs[0]); L.new(up.outputs['Result'], mul.inputs[1])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.name = 'CLOUDMIX'
    L.new(mul.outputs[0], mix.inputs['Factor']); L.new(grad.outputs['Color'], mix.inputs[6])
    # stars for the night
    vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 300; L.new(tc.outputs['Generated'], vor.inputs['Vector'])
    lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .05; L.new(vor.outputs['Distance'], lt.inputs[0])
    sv = N.new('ShaderNodeValue'); sv.name = 'STARS'
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(lt.outputs[0], m2.inputs[0]); L.new(sv.outputs[0], m2.inputs[1])
    m3 = N.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L.new(m2.outputs[0], m3.inputs[0]); L.new(up.outputs['Result'], m3.inputs[1])
    add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs[7].default_value = (5, 5, 4.5, 1)
    L.new(m3.outputs[0], add.inputs['Factor']); L.new(mix.outputs[2], add.inputs[6])
    L.new(add.outputs[2], bg.inputs['Color'])
    set_sky(w, day)
    return w


def set_sky(w, day=True, stars=0.0):
    N = w.node_tree.nodes
    grad = [n for n in N if n.type == 'VALTORGB' and n.name != 'CLOUDR'][0]
    e = grad.color_ramp.elements
    mix = N['CLOUDMIX']
    if day:
        e[0].color = (*hex2rgb('#a9d2f5'), 1); e[1].color = (*hex2rgb('#2f7fe0'), 1)
        mix.inputs[7].default_value = (1.0, 1.0, 1.0, 1); N['Background'].inputs['Strength'].default_value = 1.0
    else:
        e[0].color = (*hex2rgb('#3a4d8f'), 1); e[1].color = (*hex2rgb('#121a3d'), 1)
        mix.inputs[7].default_value = (*hex2rgb('#4a5a94'), 1); N['Background'].inputs['Strength'].default_value = 0.45
    N['STARS'].outputs[0].default_value = stars


def sun(sc, day=True):
    s = bpy.data.objects.get('SUN')
    if not s:
        bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.name = 'SUN'
    if day:
        s.data.energy = 4.2; s.data.color = hex2rgb('#fff1dc'); s.data.angle = math.radians(4)
        s.rotation_euler = (math.radians(48), 0, math.radians(-35))
    else:
        s.data.energy = 1.4; s.data.color = hex2rgb('#8ea6ff'); s.data.angle = math.radians(3)
        s.rotation_euler = (math.radians(55), 0, math.radians(150))
    return s


# ------------------------------------------------------------------ props
def box(size, loc, mat, bevel=.06, rot=(0, 0, 0), name='b', parent=None):
    o = _box(name, size, loc, mat, parent, bevel); o.rotation_euler = rot; return o


def cyl(r, h, loc, mat, v=24, name='c', rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat); o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = min(.04, r * .3); bv.segments = 2; bv.limit_method = 'ANGLE'
    return o


def sphere(r, loc, mat, scale=(1, 1, 1), name='s', parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=28, ring_count=14)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(mat); o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    return o


def street_lamp(x, y, facing=0.0, name='lamp'):
    """modern lamp: grey pole, arm, flat head (like a town street)."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    root.location = (x, y, 0); root.rotation_euler = (0, 0, facing)
    pm = mat_plain('lamp_grey', '#4a4f57', .4)
    cyl(.13, 6.0, (0, 0, 3.0), pm, 12, name + '_pole', parent=root)
    box((.2, 1.9, .2), (0, -.9, 5.95), pm, .06, parent=root)
    box((.5, .9, .22), (0, -1.75, 5.85), pm, .06, parent=root)
    bm = mat_plain(name + '_bulb', '#fff2c8', .3, '#ffd89a', 0.0)
    box((.4, .75, .06), (0, -1.75, 5.72), bm, .02, name=name + '_glass', parent=root)
    return root, bm


def tree(x, y, s=1.0, name='tree'):
    tm = mat_plain('trunk', '#6b4a30', .9); lm = mat_plain('pine', '#2f6b3a', .85)
    cyl(.22 * s, 1.4 * s, (x, y, .7 * s), tm, 8, name + '_t')
    for i, (r, z) in enumerate(((1.6, 1.8), (1.25, 2.9), (.85, 3.9))):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r * s, depth=1.6 * s, location=(x, y, z * s))
        c = bpy.context.object; c.data.materials.append(lm); c.name = f'{name}_c{i}'


def house(x, y, rot=0.0, w=8, d=7, h=5.5, wall='siding', roof='#5b6270', name='house'):
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    root.location = (x, y, 0); root.rotation_euler = (0, 0, rot)
    wm = mat_siding() if wall == 'siding' else (mat_brick() if wall == 'brick' else mat_plain(name + '_w', wall, .7))
    box((w, d, h), (0, 0, h / 2), wm, .05, name=name + '_body', parent=root)
    rm = mat_plain(name + '_roof', roof, .7)
    bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=d * .62, depth=w + .6, location=(0, 0, h + d * .3), rotation=(0, math.pi / 2, 0))
    r = bpy.context.object; r.data.materials.append(rm); r.parent = root; r.scale = (1, 1, .9)
    trim = mat_plain('trim', '#f7f7f7', .5)
    dm = mat_plain(name + '_door', '#7a4b2a', .6)
    box((1.3, .16, 2.4), (-1.5, -d / 2 - .02, 1.2), dm, .03, parent=root)
    glass = mat_plain('window_glass', '#a9c8e6', .15)
    for wx in (1.6, -1.5):
        for wz in ((2.0,) if wx > 0 else ()) + (4.0,):
            box((1.6, .12, 1.3), (wx, -d / 2 - .03, wz), trim, .02, parent=root)
            box((1.35, .14, 1.05), (wx, -d / 2 - .05, wz), glass, .01, parent=root)
    return root


def road(length=120, y0=0, width=8, axis='x'):
    am = mat_asphalt(); ym = mat_plain('yellow_line', '#e6c22e', .6); sm = mat_plain('sidewalk', '#c9c8c4', .8)
    cm = mat_plain('curb', '#a9a8a4', .8)
    if axis == 'x':
        box((length, width, .1), (0, y0, .05), am, .0)
        for i in range(-int(length / 2) + 2, int(length / 2), 4):
            box((2.0, .16, .02), (i, y0, .11), ym, .0)
        for s in (-1, 1):
            box((length, 2.2, .22), (0, y0 + s * (width / 2 + 1.1), .11), sm, .02)
            box((length, .2, .26), (0, y0 + s * (width / 2 + .1), .13), cm, .02)
    manhole = mat_plain('manhole', '#3a3c40', .5)
    cyl(.6, .03, (3, y0 - 1.5, .11), manhole, 24, 'manhole')


# ------------------------------------------------------------------ character dressing
def dress(ch, name, items):
    """items: list of strings: tophat:<hex>, mustache, sash, medal, suit:<hex>, apron, tie:<hex>, collar,
    hair_messy:<hex>, hair_bob:<hex>, hair_part:<hex>, hair_bun:<hex>, nametag"""
    head, body = ch['head'], ch['body']
    for it in items:
        k, _, v = it.partition(':')
        if k == 'tophat':
            m = mat_plain(name + '_hat', v, .6)
            cyl(1.55, .14, (0, 0, 1.3), m, 40, name + '_brim', parent=head)
            cyl(.78, 1.5, (0, 0, 2.05), m, 32, name + '_crown', parent=head)
        elif k == 'mustache':
            m = mat_plain('black_hair', '#121212', .5)
            for s in (-1, 1):
                o = box((.5, .14, .2), (s * .26, -.66, .36), m, .07, rot=(0, s * -.25, 0), name=name + '_stache', parent=head)
        elif k == 'sash':
            m = mat_plain(name + '_sashy', '#e3b92c', .5); m2 = mat_plain(name + '_sashb', '#2350b8', .5)
            box((.42, 1.08, 2.7), (0, 0, 3.0), m, .04, rot=(0, .72, 0), name=name + '_sash', parent=body)
            box((.16, 1.1, 2.72), (0, 0, 3.0), m2, .02, rot=(0, .72, 0), parent=body)
        elif k == 'medal':
            m = mat_plain('gold', '#e8c33a', .3); m2 = mat_plain('medalblue', '#2350b8', .4)
            cyl(.24, .08, (.6, -.55, 2.5), m, 20, rot=(math.pi / 2, 0, 0), parent=body)
            cyl(.14, .1, (.6, -.57, 2.5), m2, 16, rot=(math.pi / 2, 0, 0), parent=body)
        elif k == 'suit':
            m = mat_plain(name + '_suitc', v, .6); w = mat_plain('shirtwhite', '#f2f2f2', .6); t = mat_plain(name + '_tiec', '#2a3350', .5)
            box((.9, .06, .9), (0, -.52, 3.55), w, .02, rot=(0, math.pi / 4, 0), parent=body)   # white V
            box((.22, .08, 1.0), (0, -.55, 3.2), t, .03, parent=body)                          # tie
            for s in (-1, 1):
                box((.55, .07, 1.1), (s * .42, -.53, 3.35), m, .03, rot=(0, s * .45, 0), parent=body)  # lapels
            for bz in (2.5, 2.85):
                cyl(.06, .05, (.12, -.53, bz), mat_plain('button', '#2a2a2a', .4), 10, rot=(math.pi / 2, 0, 0), parent=body)
        elif k == 'apron':
            m = mat_plain('apron', '#f4f4f4', .7)
            box((1.5, .06, 2.6), (0, -.54, 2.4), m, .03, parent=body)
        elif k == 'collar':
            w = mat_plain('shirtwhite', '#f2f2f2', .6)
            box((.8, .06, .5), (0, -.52, 3.78), w, .02, rot=(0, math.pi / 4, 0), parent=body)
        elif k == 'nametag':
            r = mat_plain('tagred', '#d42a2a', .5); w = mat_plain('tagwhite', '#ffffff', .5)
            box((.9, .05, .6), (.45, -.56, 3.35), w, .02, parent=body); box((.9, .06, .2), (.45, -.57, 3.55), r, .02, parent=body)
        elif k.startswith('hair_'):
            H = mat_plain(name + '_hairm', v, .65)
            if k == 'hair_messy':     # messy spiky hair: a cap plus tapered strands
                box((1.40, 1.36, .42), (0, .03, 1.28), H, .18, parent=head)
                box((1.40, .42, 1.05), (0, .52, .86), H, .16, parent=head)
                for s in (-1, 1): box((.18, 1.0, .8), (s * .71, .12, .95), H, .06, parent=head)
                rnd = random.Random(sum(map(ord, name)))
                def strand(loc, rot, L=.75, R=.2):
                    bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=R, depth=L, location=loc, rotation=rot)
                    c = bpy.context.object; c.data.materials.append(H); c.parent = head
                    for p in c.data.polygons: p.use_smooth = False
                for i in range(12):                    # crown strands flaring out and up
                    a = i / 12 * 2 * math.pi + rnd.uniform(-.2, .2)
                    x, y = math.cos(a) * .5, math.sin(a) * .48 + .05
                    tilt = rnd.uniform(.7, 1.1)
                    strand((x * 1.25, y * 1.25, 1.52 + rnd.uniform(-.05, .08)), (math.sin(a) * -tilt, math.cos(a) * tilt, 0), rnd.uniform(.6, .85), .19)
                for i, x in enumerate((-.42, -.08, .28, .55)):   # bangs falling over the forehead
                    strand((x, -.62, 1.02), (math.radians(-160), math.radians(rnd.uniform(-25, 25)), 0), rnd.uniform(.5, .7), .17)
            elif k == 'hair_bob':     # straight bob with side bangs
                box((1.46, 1.42, .45), (0, .02, 1.28), H, .2, parent=head)
                for s in (-1, 1): box((.3, 1.35, 1.35), (s * .74, .05, .62), H, .12, parent=head)
                box((1.46, .35, 1.4), (0, .58, .6), H, .15, parent=head)
                box((.95, .22, .35), (-.2, -.6, 1.08), H, .1, rot=(0, .25, 0), parent=head)
            elif k == 'hair_part':    # swoopy side-part (like ref 2, ginger)
                box((1.44, 1.4, .5), (0, .02, 1.3), H, .2, parent=head)
                box((1.44, .4, 1.0), (0, .56, .82), H, .15, parent=head)
                for i in range(4):
                    box((.45, .6, .28), (.5 - i * .32, -.5, 1.12 - i * .05), H, .12, rot=(.5, .2, -.5), parent=head)
                for s in (-1, 1): box((.2, .9, 1.0), (s * .73, .1, .8), H, .08, parent=head)
            elif k == 'hair_bun':
                box((1.42, 1.38, .4), (0, .02, 1.25), H, .2, parent=head)
                sphere(.42, (0, .35, 1.65), H, name=name + '_bun', parent=head)
    ch['objs'] = [o for o in ch['root'].children_recursive]


def dof(cam, target_obj, fstop=2.2):
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target_obj
    cam.data.dof.aperture_fstop = fstop
