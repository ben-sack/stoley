"""The desk's pieces, the television, the chair and the flight case for the browser. Files of their own: what stands on the record side of the room is not touched.

  B = python ~/Projects/stoley-tools/ah-blender.py, <raw> = a work folder, N = STUDIO_NODE=<checkout with node_modules> node
  B art/studio/desk/web.py -- <raw> shape                the full models as plain meshes, without what only becomes a picture
  N art/studio/desk/simplify.mjs <raw>                   fewer triangles, within a given distance of the full model
  B art/studio/desk/web.py -- <raw> model                joined, cleared of what nobody sees, with coordinates
  B art/studio/desk/web.py -- <raw> paint gear|keys|chair|crt|monitor   colour, roughness, glow and relief from the full models; may run side by side
  B art/studio/desk/web.py -- <raw> light <raw folder of ../web.py> <groups> <samples>   the baked light, on the very meshes the page loads: ../pack.mjs leaves room-plain.glb and table-plain.glb there
  B art/studio/desk/web.py -- <raw> glb
  N art/studio/desk/pack.mjs <raw> public/studio         finishes the files

One set of coordinates serves an atlas and its light. Cloth has a weave of its own that repeats."""
import os, sys, json, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.common import *
from studio.desk.parts import *
from studio.desk import place, launchkey as LK
from studio import room
from studio.table import console
from studio.export import bsdf

a = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(a[0]).replace('\\', '/'); MODE = a[1]; os.makedirs(OUT, exist_ok=True); T0 = time.time(); D = bpy.data.objects
log = lambda *q: print('[desk %s %.0fs]' % (' '.join(a[1:3]), time.time() - T0), *q, flush=True)
base = lambda o: o.name.split('.')[0]
def borrow(*names, of='web.py'):
    """Functions of ../web.py as they stand there. It cannot be imported, because it is a script that runs at once."""
    import ast; tree = ast.parse(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), of), encoding='utf-8').read()); tree.body = [n for n in tree.body if getattr(n, 'name', None) in names or (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) in names)]; exec(compile(tree, of, 'exec'), globals())
import zlib, struct
borrow('TOP', 'png', 'encode', 'second_uv', 'eyes', 'sides', 'bvh', 'turn')

# ------------------------------------------------------------------ what belongs to which file, and what is only a picture there
GEAR = ('ak_', 'ap_', 'at_', 'cable_speaker', 'cable_display', 'cable_mains', 'cable_keys', 'cable_interface', 'cable_crt', 'dp_', 'display_picture', 'fc_', 'hd_', 'la_', 'lk_', 'mouse', 'mug', 'nb_', 'rk_', 'ua_', 'vu_')
PIECE = dict(gear='room_gear', keys='keys', chair='room_chair', crt='static_tv', monitor='monitor')      # file: its mesh
KEYS = dict(lk_white=LK.WHITE_KEYS, lk_black_keys=LK.BLACK_KEYS)            # the piano's keys: one mesh in a file of its own, every point with its key's MIDI number
CLOTH = ('ch_seat', 'ch_back', 'ch_piping', 'ch_back_piping')
ALONE = ('display_picture', 'ap_bulb', 'vu_needle', 'tv_screen')          # nodes of their own: they shine or move
NEVER = ('vu_glass', 'ch_stitch', 'lk_dark')                                       # neither shape nor picture
PRINT = set('''tv_print tv_tick tv_rule tv_mark tv_key_gap tv_key_lamp tv_knob_grip_line tv_led tv_screw tv_vents tv_top_vents tv_tally tv_tally_rim tv_grille tv_grille_rim tv_grille_dark tv_knob_well
 gn_name gn_led gn_led_ring gn_screw gn_iec gn_xlr gn_panel gn_port
 lk_print lk_tick lk_rule lk_key lk_key_text lk_key_mark lk_key_gap lk_key_frame lk_loop lk_lcd lk_lcd_text lk_lcd_window lk_sign lk_sign_bar lk_pad_gap lk_slot lk_slider_line lk_dial_foot lk_dial_line lk_wheel_ribs lk_well lk_foot
 ak_print ak_key la_print la_tick la_line la_rule la_hole la_nut la_hinge la_foot rk_screw rk_slot rk_sign ua_print ua_dot ua_line ua_mark ua_trim ua_knob_cap ua_small_cap ua_well ua_foot vu_print vu_tick vu_line
 at_print at_bar at_led at_button at_button_gap at_window at_wing at_strip at_mic at_shine at_foot at_jack at_front at_collar ap_slot ap_nut ap_pin ap_switch ap_band
 hd_sign hd_field hd_wire hd_well hd_frame hd_foam ch_bolt ch_pin nb_pencil_lead nb_sheets dp_foot_pad mug_coffee'''.split()) - {'mug_coffee'}
MM = dict(lk_white=.22, lk_black_keys=.30, lk_pad=.35, tv_hood=.30, tv_glass=.40, tv_bezel=.45, tv_gasket=.40, tv_knob_grip=.50, gn_front=.13, gn_back=.40, gn_dome_mesh=.30, gn_seam=.40, gn_basket=.20, gn_surround=.25, gn_pod=.90, gn_throat=.35, gn_cradle=.8, lk_dial=.50, ua_knob=.55, ua_small=.45, la_knob=.70, la_grip=.45,
          hd_cushion=.45, hd_pad=.50, hd_lead=.55, hd_cup=.45, hd_band=.50, hd_joint=.55, hd_jack=.40, hd_arm=.40, cable_speaker=.80, cable_display=.70, cable_mains=.9, cable_keys=.60, cable_interface=.70, cable_crt=1.1, ap_flex=.70, ap_bell=.45, ap_inside=.60, ap_collar=.45, ap_bar=.35,
          mouse_top=.50, mug=.45, mug_handle=.60, nb_block=.30, nb_pages=.25, nb_cover=.30, ch_seat=.90, ch_back=.90, ch_piping=.90, ch_back_piping=.90, ch_wheel=1.1, ch_shell=1.1, ch_spoke=.9, fc_corners=.6, fc_edges=.45, fc_wheel=.9, fc_handle=.7, at_knob=.40)      # how far the web's shape may lie from the full one; .45 for the rest
def group(o):
    n = o.name
    if o.type != 'MESH' or base(o) in NEVER: return None
    if n.startswith('tv_'): return 'crt'
    if n.startswith('gn_'): AT = room.places(); mid = o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8); return 'monitor' if (mid - AT['monitor_l'].translation).length < (mid - AT['monitor_r'].translation).length else 'monitor_r'
    if base(o) in KEYS: return 'keys'
    return 'gear' if n.startswith(GEAR) else 'chair' if n.startswith('ch_') else None
def build(night=True): room.REAL = True; room.build(night); console.clear(); console.move(); bpy.context.view_layer.update(); return {o.name: g for o in D if (g := group(o))}
def flat_mesh(o):
    """Evaluated, in the room's axes: corners, triangles, and for cloth its coordinates."""
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); M = np.array(o.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; F = np.empty(len(me.loop_triangles) * 3, np.int32)
    if base(o) not in CLOTH: me.loop_triangles.foreach_get('vertices', F); return V, F, None
    L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); uv = np.empty(len(L) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); key = np.column_stack([L, np.round(uv.reshape(-1, 2), 5)]); u, inv = np.unique(key, axis=0, return_inverse=True); me.loop_triangles.foreach_get('loops', F); return V[u[:, 0].astype(int)], inv.ravel()[F], u[:, 1:]

if MODE == 'shape':
    own = build(); parts = []; blob = b''
    for n, g in sorted(own.items()):
        o = D[n]; b = base(o)
        if b in PRINT or b in ALONE or g == 'monitor_r': continue
        if b == 'ap_spring':                                              # a wound spring: a thin rod that carries its picture
            l = max(v.co.z for v in o.data.vertices); m0 = bpy.data.materials[0]; c = lathe('rod', [(.0014, .003), (.0014, .0165), (.0064, .0165), (.0064, l - .0165), (.0014, l - .0165), (.0014, l - .003)], (0, 0, 0), m0, 8); c.matrix_world = o.matrix_world.copy(); bpy.context.view_layer.update(); V, F, U = flat_mesh(c); mm = .05
        else:
            if b == 'nb_pages': o.modifiers.clear(); bpy.context.view_layer.update()      # a sheet needs one side
            V, F, U = flat_mesh(o); mm = .65 * MM.get(b, .45)
        if b in KEYS:                                                     # key by key: they are built one after the other, each with as many points
            k = len(V) // len(KEYS[b]); F = F.reshape(-1, 3); assert (F // k == F[:, :1] // k).all(), 'a key hangs together with its neighbour'
            for i, number in enumerate(KEYS[b]): v, f = V[i * k:i * k + k], F[F[:, 0] // k == i] - i * k; parts.append(dict(name=b, group=g, mm=mm, key=number, verts=k, tris=len(f), at=len(blob), uv=False)); blob += v.astype(np.float32).tobytes() + f.astype(np.uint32).tobytes()
            continue
        e = dict(name=n, group=g, mm=mm, verts=len(V), tris=len(F) // 3, at=len(blob), uv=U is not None); blob += V.astype(np.float32).tobytes() + F.astype(np.uint32).tobytes() + (U.astype(np.float32).tobytes() if U is not None else b''); parts.append(e)
    open(f'{OUT}/shape.bin', 'wb').write(blob); json.dump(parts, open(f'{OUT}/shape.json', 'w')); log(len(parts), 'parts', {g: sum(p['tris'] for p in parts if p['group'] == g) for g in PIECE})
    walls = [flat_mesh(o)[:2] for o in D if o.type == 'MESH' and not o.hide_render and o.name.startswith(('desk_', 'bridge_', 'chassis', 'end_plates', 'wall_', 'floor', 'crate', 'cr_box'))]; k = np.cumsum([0] + [len(v) for v, _ in walls]); np.savez(f'{OUT}/walls.npz', v=np.concatenate([v for v, _ in walls]), f=np.concatenate([f.reshape(-1, 3) + q for (_, f), q in zip(walls, k)]))
    for o in [o for o in D if base(o) in ALONE]:                          # what stays a node of its own, bare
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.materials.clear(); q = bpy.data.objects.new('alone_' + base(o), me); q.matrix_world = o.matrix_world.copy(); q['of'] = base(o); COL.objects.link(q)
    t = bpy.data.objects.new('alone_tv', None); COL.objects.link(t); t.matrix_world = D['tv'].matrix_world.copy()
    for k in ('power', 'channel', 'volume'): e = bpy.data.objects.new('alone_tv_knob_' + k, None); COL.objects.link(e); e.matrix_world = D['tv_knob_' + k].matrix_world.copy()
    borrow('run', 'lamps', of='manifest.py'); json.dump(lamps(), open(f'{OUT}/lamps.json', 'w'))
    bpy.context.view_layer.update(); bpy.data.libraries.write(f'{OUT}/alone.blend', {o for o in D if o.name.startswith('alone_')}); sys.exit(0)
if MODE == 'old':                                                         # where the approved pieces were, so that prep.mjs finds them in room.glb. Needs STUDIO_LITE=1
    assert LITE; room.REAL = False; room.build(True); bpy.context.view_layer.update(); got = dict(wood=('desk_', 'bridge_'), out=('ch_', 'fc_')); d = {}
    for k, names in got.items(): v = np.concatenate([flat_mesh(o)[0] for o in D if o.type == 'MESH' and o.name.startswith(names) and base(o) not in CLOTH] + [np.array([o.matrix_world @ q.co for q in bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())).vertices], np.float32) for o in D if base(o) in CLOTH and k == 'out']); np.column_stack([v[:, 0], v[:, 2], -v[:, 1]]).astype(np.float32).tofile(f'{OUT}/old_{k}.bin'); log(k, len(v))
    sys.exit(0)

# ------------------------------------------------------------------ joined, cleared, unwrapped
FINE = dict(la_plate=1.6, la_ear=.7, ua_plate=2.0, at_body=1.7, vu_face=2.0, vu_frame=.7, lk_top=1.25, lk_guide=.2, lk_tray=.25, ak_body=1.7, tv_drawer=2.0, tv_bezel=1.3, tv_case=1., tv_back=.3, tv_hood=.8, tv_glass=.35, tv_foot=.3, tv_gasket=.5, tv_knob_grip=1., gn_back=.45, gn_pod=.45, gn_cradle=.2, gn_mesh=.30, gn_cone=.8, gn_basket=.3,
            dp_front=.25, dp_frame=.5, dp_puck=.3, dp_arm=.5, dp_foot=.5, dp_joint=.3, dp_lead=.4, nb_cover=.3, nb_pages=.75, nb_block=.5, la_case=.25, ua_case=.3, mug=.6, ap_inside=.6, ap_flex=.4, ch_seat=.6, ch_back=.6, ch_piping=.5, ch_back_piping=.5)      # points a metre, against the rest of the same atlas
FINE_KIN = dict(cable=.30, fc=.36, ap=.65, mouse=.8)
MATERIAL = {'gn_mesh': 'monitor_mesh', 'gn_dome_mesh': 'monitor_mesh', **{k: 'gear_wool' for k in CLOTH}}
WEAVE, HOLES = 32 * .0023, (.0019 * 8, .0019 * 3 ** .5 * 4)                                     # metres of cloth and of perforated steel in one picture
def new_mesh(name, V, F, mats): me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); [me.materials.append(m) for m in mats]; return me
def material(n): return bpy.data.materials.get(n) or (lambda m: (setattr(m, 'use_nodes', True), setattr(m, 'use_backface_culling', True), m)[2])(bpy.data.materials.new(n))
def low():
    J = json.load(open(f'{OUT}/low.json')); B = open(f'{OUT}/low.bin', 'rb').read()
    for p in J: n, t = p['verts'], p['tris']; V = np.frombuffer(B, np.float32, n * 3, p['at']).reshape(-1, 3); F = np.frombuffer(B, np.uint32, t * 3, p['at'] + n * 12).reshape(-1, 3); U = np.frombuffer(B, np.float32, n * 2, p['at'] + n * 12 + t * 12).reshape(-1, 2) if p['uv'] else None; yield p, V, F, U
if MODE == 'model':
    G = {}; pos = room.places(); L = pos['monitor_l']; R = pos['monitor_r']
    for p, V, F, U in low():
        if not len(F): continue
        g = p['group']; n = p['name'].split('.')[0]; m = MATERIAL.get(n, g + '_atlas'); me = new_mesh(n, V, F, [material(g + '_atlas')] + ([material(m)] if m != g + '_atlas' else [])); o = link(bpy.data.objects.new(n, me)); me.polygons.foreach_set('material_index', [len(me.materials) - 1] * len(F))
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(52)); uv = me.uv_layers.new(name='UVMap').data
        if U is not None: uv.foreach_set('uv', (U[np.array(F).ravel()] / WEAVE).astype(np.float32).ravel())
        elif n in ('gn_mesh', 'gn_dome_mesh'): q = (np.array(L.inverted())[:3, :3] @ V.T).T[:, [0, 2]] / np.array(HOLES); uv.foreach_set('uv', q[np.array(F).ravel()].astype(np.float32).ravel())
        me.attributes.new('fine', 'FLOAT', 'FACE').data.foreach_set('value', [FINE.get(n, FINE_KIN.get(n.split('_')[0], 1.))] * len(F))
        if 'key' in p:                                                    # sides that show only while the next key is down need little; what lies behind the case's edge, nothing
            to = np.array(place.hinge(room.desk_frame()).inverted())[:3, :3]; N_ = np.array([to @ np.array(q.normal) for q in me.polygons]); me.attributes['fine'].data.foreach_set('value', np.where(np.abs(N_[:, 0]) > .8, .4, 1.).astype(np.float32)); me.attributes.new('_KEY', 'FLOAT', 'POINT').data.foreach_set('value', [float(p['key'])] * len(V)); b_ = bmesh.new(); b_.from_mesh(me); b_.faces.ensure_lookup_table(); bmesh.ops.delete(b_, geom=[b_.faces[i] for i in np.flatnonzero(N_[:, 1] > .9)] if n == 'lk_white' else [], context='FACES'); b_.to_mesh(me); b_.free()
        G.setdefault(g, []).append(o)
    done = {}
    for g, obs in G.items():
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); o = obs[0]; o.name = o.data.name = PIECE[g]; done[g] = o
    z = np.load(f'{OUT}/walls.npz'); wall = link(bpy.data.objects.new('walls', new_mesh('walls', z['v'], z['f'], []))); other = link(bpy.data.objects.new('other', done['monitor'].data.copy())); other.matrix_world = R @ L.inverted(); bpy.context.view_layer.update(); E = eyes(); near = np.array([tuple(M @ Vector(e)) for M in (Matrix(), L @ R.inverted()) for e in E]); log('joined', {g: len(o.data.polygons) for g, o in done.items()})
    P_ = pos['chair']; chair = np.array([tuple(P_ @ Matrix.Rotation(math.radians(w), 4, 'Z') @ P_.inverted() @ Vector(e)) for w in (0, 75, 25, -50) for e in E])      # it turns with the gaze: every eye, turned the other way
    tree = bvh([*(o for g, o in done.items() if g not in ('chair', 'keys')), other, wall]); solid = link(done['monitor'].copy()); solid.data = solid.data.copy(); q = bmesh.new(); q.from_mesh(solid.data); bmesh.ops.delete(q, geom=[f for f in q.faces if f.material_index], context='FACES'); q.to_mesh(solid.data); q.free()      # one sees through the perforated sheet
    for g, o in done.items():
        if g == 'keys': log('keys', len(o.data.polygons), 'faces, all kept: any of them may show')
        else: q = sides(o.data, bvh([solid]) if g == 'monitor' else bvh([o]) if g == 'chair' else tree, near if g == 'monitor' else chair if g == 'chair' else E); h = turn(o, q); h and D.remove(h); log(g, 'never seen %d, inside out %d, open %d, left %d' % ((q == 0).sum(), (q == 2).sum(), (q == 3).sum(), len(o.data.polygons)))
        second_uv(o, dict(gear=.0013, keys=.0045, chair=.003, crt=.002, monitor=.003)[g]); me = o.data; me.calc_loop_triangles(); lm = me.uv_layers['Lightmap'].data; uv = me.uv_layers['UVMap'].data; used = area = 0.
        for p in me.polygons:
            if p.material_index == 0:
                for i in p.loop_indices: uv[i].uv = lm[i].uv
        for t in me.loop_triangles: used += abs((lm[t.loops[1]].uv - lm[t.loops[0]].uv).cross(lm[t.loops[2]].uv - lm[t.loops[0]].uv)) / 2
        log(g, 'covers %.0f%%, %.0f points a metre at 2048' % (used * 100, 2048 * (used / sum(p.area for p in me.polygons)) ** .5))
        k = o.modifiers.new('n', 'WEIGHTED_NORMAL'); k.keep_sharp = True; k.weight = 60; bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = new
    bpy.data.libraries.write(f'{OUT}/low.blend', set(done.values()), compress=False); log('WROTE'); sys.exit(0)
def fetch(names=tuple(PIECE.values())):
    with bpy.data.libraries.load(f'{OUT}/low.blend') as (src, dst): dst.objects = [n for n in src.objects if n in names]
    for o in dst.objects: COL.objects.link(o)
    bpy.context.view_layer.update(); return {o.name.split('.')[0]: o for o in dst.objects}

# ------------------------------------------------------------------ pictures from the full models
def near(m, k, f): return f.reduce([np.roll(f.reduce([np.roll(m, i, 0) for i in range(-k, k + 1)]), j, 1) for j in range(-k, k + 1)])
def rim(on, k):
    """Which points of the islands count: not the outermost, where a point can see past the edge what lies behind it, except on islands too narrow to have others."""
    inner = near(on, k, np.logical_and); return on & (inner | ~near(inner, 2 * k + 1, np.logical_or))
def grow(q, w, n=8):
    """The nearest colour first, a point further each time: a black key's edge stays black beside a white one's."""
    c = q / np.maximum(w, 1e-6); m = w > 0
    for _ in range(n):
        s = np.zeros_like(c); k = np.zeros(m.shape, np.float32)
        for a, d in ((0, 1), (0, -1), (1, 1), (1, -1)): r = np.roll(m, d, a); s += np.roll(c, d, a) * r; k += r
        new = ~m & (k > 0); c = np.where(new, s / np.maximum(k, 1), c); m = m | new
    return c * m, m.astype(np.float32)
def fill(q, w):
    """Colour for the gaps between the islands, from their surroundings: no dark seams at a distance, and less to download."""
    if q.shape[0] % 2 or q.shape[0] < 8: return q / np.maximum(w, 1e-6) if w.sum() else q
    h, k = q.shape[0] // 2, q.shape[1] // 2; m = (w > 0).astype(np.float32); c = q / np.maximum(w, 1e-6) * m; Q = c.reshape(h, 2, k, 2, 3).sum((1, 3)); M = m.reshape(h, 2, k, 2, 1).sum((1, 3)); small = fill(Q, M); return np.where(m > 0, c, small.repeat(2, 0).repeat(2, 1))
METAL = .5                                                               # the page has no lamps for metal to mirror: half of it takes the baked light instead
WEB = dict(ak_body=(.45, .8), dp_foot=(.42, .8), dp_arm=(.42, .8), dp_frame=(.42, .8), dp_joint=(.42, .8), gn_name=(1.1, 0), tv_mark=(1.1, 0), tv_hood=(3.2, 0), ch_bolt=((.52, .28, .16), .3), ap_spring=(1., .3))      # colour times, metal, where the page needs its own
GLOW = 2.5                                                               # the brightest light in the atlas
def socket_value(t, s):
    if s.links: return s.links[0].from_socket
    if hasattr(s.default_value, '__len__'): n = t.nodes.new('ShaderNodeRGB'); n.outputs[0].default_value = (*s.default_value[:3], 1); return n.outputs[0]
    n = t.nodes.new('ShaderNodeValue'); n.outputs[0].default_value = s.default_value; return n.outputs[0]
def shine(mats, kind):
    """Lets the materials give off one of their own properties, for the bake to pick up."""
    for m in mats:
        t = m.node_tree; b = bsdf(m); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); e = t.nodes.get('web_out') or t.nodes.new('ShaderNodeEmission'); e.name = 'web_out'; [t.links.remove(l) for q in e.inputs for l in list(q.links)]; e.inputs[1].default_value = 1; v = lambda k: socket_value(t, b.inputs[k])
        num = lambda x: (lambda n: (setattr(n.outputs[0], 'default_value', x), n.outputs[0])[-1])(t.nodes.new('ShaderNodeValue')); mul = lambda x, y: (lambda n: (setattr(n, 'operation', 'MULTIPLY'), t.links.new(x, n.inputs[0]), t.links.new(y, n.inputs[1]), n.outputs[0])[-1])(t.nodes.new('ShaderNodeMath'))
        if kind == 'color': x = t.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; t.links.new(v('Base Color'), x.inputs[0]); x.inputs[1].default_value = m.get('web_color', (1, 1, 1)); t.links.new(x.outputs[0], e.inputs[0]); t.links.new(v('Alpha'), e.inputs[1])
        if kind == 'orm': c = t.nodes.new('ShaderNodeCombineColor'); c.inputs[0].default_value = 1; t.links.new(v('Roughness'), c.inputs[1]); t.links.new(num(m['web_metal']) if 'web_metal' in m else mul(v('Metallic'), num(METAL)), c.inputs[2]); t.links.new(c.outputs[0], e.inputs[0])
        if kind == 'glow': t.links.new(v('Emission Color'), e.inputs[0]); t.links.new(mul(v('Emission Strength'), num(1 / GLOW)), e.inputs[1])
        if kind == 'normal': t.links.new(b.outputs[0], out.inputs[0])
        else: t.links.new(e.outputs[0], out.inputs[0])
def above(o, n):
    """1 on what one always sees of the keys, 0 on what shows only while a key beside is down. One sample: places are added up, not averaged."""
    uv = o.data.uv_layers; uv.active = uv['Lightmap']; im = bpy.data.images.new('height', n, n, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'
    for m in {m for m in o.data.materials}: k = m.node_tree.nodes.new('ShaderNodeTexImage'); k.name = 'height'; k.image = im; m.node_tree.nodes.active = k
    old = [q for q in bpy.context.selected_objects]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; spp = scene.cycles.samples; scene.cycles.samples = 1; bpy.ops.object.bake(type='POSITION', margin=4, use_clear=True); scene.cycles.samples = spp; q = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(q); [m.node_tree.nodes.remove(m.node_tree.nodes['height']) for m in {m for m in o.data.materials}]; bpy.data.images.remove(im); [k.select_set(True) for k in old]
    z = q.reshape(n, n, 4)[::-1, :, 2:3] - place.hinge(room.desk_frame()).translation.z; return np.clip((z + .0026) / .0012, 0, 1)
if MODE == 'paint':
    g = a[2]; own = build(); PX = {'gear': 4096, 'keys': 4096, 'chair': 2048, 'crt': 3072, 'monitor': 3072}[g]; keep = [n for n, k in own.items() if k == g and base(D[n]) not in ALONE + CLOTH + ('gn_mesh', 'gn_dome_mesh')]; o = fetch()[PIECE[g]]; o.data.uv_layers.active = o.data.uv_layers['Lightmap']
    for q in D:
        if q.type == 'LIGHT' or (q.type in ('MESH', 'CURVE') and q != o and q.name not in keep): q.hide_render = True
    gpu('desk paint ' + g); s = scene.cycles; s.use_adaptive_sampling = False; s.samples = 1; s.max_bounces = 0; scene.world.light_settings.distance = .0035
    for n in keep:
        if base(D[n]) in WEB:
            for q in D[n].material_slots: m = q.material = q.material.copy(); k, metal = WEB[base(D[n])]; m['web_color'] = k if isinstance(k, tuple) else (float(k),) * 3; m['web_metal'] = float(metal)
    mats = {m for n in keep for m in D[n].data.materials if m and m.node_tree}
    # one mesh of all, or every point of the picture would be held against hundreds of parts. Their own coordinates come along: the materials are drawn in them
    for m in mats:
        t = m.node_tree
        for n in [n for n in t.nodes if n.type == 'TEX_COORD']:
            for l in list(n.outputs['Object'].links): k = t.nodes.new('ShaderNodeAttribute'); k.attribute_name = 'own'; t.links.new(k.outputs['Vector'], l.to_socket)
    bolts = [n for n in keep if base(D[n]) == 'ch_bolt']; high = [n for n in bolts if D[n].matrix_world.translation.z < sum(D[k].matrix_world.translation.z for k in bolts) / len(bolts)]      # the lower two stand further out of the strap
    parts = []; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ready = {n: (bpy.data.meshes.new_from_object(D[n].evaluated_get(dg)), D[n].matrix_world.copy()) for n in keep}
    for n in keep:
        q = D[n]; me = ready[n][0]; c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); me.attributes.new('own', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', c); me.transform(q.matrix_world @ Matrix.Translation((0, 0, -.003 if n in high else 0)))      # not above where the rays start, or they start inside the bolt
        if q.matrix_world.determinant() < 0: me.flip_normals()
        l = me.uv_layers.active or me.uv_layers.new(name='UVMap'); [me.uv_layers.remove(k) for k in [k for k in me.uv_layers if k.name != l.name]]; me.uv_layers[0].name = 'UVMap'      # joined by name
        w = bpy.data.objects.new('full', me); COL.objects.link(w); parts.append(w); q.hide_render = True
    bpy.ops.object.select_all(action='DESELECT'); [w.select_set(True) for w in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); full = parts[0]; full.data.uv_layers['UVMap'].active_render = True; log('full model', len(full.data.polygons), 'faces')
    bpy.ops.object.select_all(action='DESELECT'); full.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
    # the first picture has a full red wherever the full model was hit; what was missed is filled from beside it, not black
    for kind in ('orm', 'ao', 'color', 'glow', 'normal'):
        im = bpy.data.images.new('bake_' + kind, PX, PX, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'
        for m in {m for m in o.data.materials}: n = m.node_tree.nodes.get('web_bake') or m.node_tree.nodes.new('ShaderNodeTexImage'); n.name = 'web_bake'; n.image = im; m.node_tree.nodes.active = n
        kind == 'ao' or shine(mats, kind); s.samples = 24 if kind == 'ao' else 1; bpy.ops.object.bake(type={'normal': 'NORMAL', 'ao': 'AO'}.get(kind, 'EMIT'), use_selected_to_active=True, cage_extrusion=dict(monitor=.0015, keys=.0004).get(g, .0042), max_ray_distance=dict(monitor=.0024, keys=.0012).get(g, .0095), margin=0, use_clear=True, **({'normal_space': 'TANGENT'} if kind == 'normal' else {}))
        q = np.empty(PX * PX * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(PX, PX, 4)[::-1].reshape(PX // 2, 2, PX // 2, 2, 4)
        if kind == 'orm': hit = rim(q[..., 3].reshape(PX, PX) > .5, 2).reshape(PX // 2, 2, PX // 2, 2, 1) & (q[..., :1] > .5)
        w = q[..., 3:] * hit; q, w = (q[..., :3] * w).sum((1, 3)), w.sum((1, 3)); bpy.data.images.remove(im)
        if kind == 'ao': shade = .25 + .75 * q / np.maximum(w, 1e-6); shade = np.maximum(shade, 1 - above(o, PX // 2)) if g == 'keys' else shade; log('narrow places', 'mean', shade[w[..., 0] > 0].mean().round(3)); continue      # gaps and slots, darker
        if kind == 'color': q *= shade
        q = fill(*(grow(q, w) if g == 'keys' else (q, w)))
        if kind == 'normal': q = q * 2 - 1; q = np.where(q[..., 2:] < 0, -q, q); n = np.linalg.norm(q, axis=2, keepdims=True); q = np.where(n > .2, q / np.maximum(n, 1e-6), (0, 0, 1)) * .5 + .5
        if kind in ('color', 'glow'): q = np.clip(q, 0, 1); q = np.where(q <= .0031308, q * 12.92, 1.055 * q ** (1 / 2.4) - .055)
        png(f'{OUT}/{g}_{kind}.png', (q.clip(0, 1) * 255 + .5).astype(np.uint8)); log(kind, 'mean', q.reshape(-1, 3).mean(0).round(3))
    sys.exit(0)

# ------------------------------------------------------------------ the light, on the meshes of the page
if MODE == 'light':
    JOIN = os.path.abspath(a[2]); ONLY, SPP = a[3].split(','), int(a[4]); KIND = 'night'; from studio import cams
    build(); at_ = room.places(); gone = ('desk_', 'bridge_', 'tv_', 'gn_') + GEAR; keep_lamp = D['tv_screen'].copy(); keep_lamp.data = keep_lamp.data.copy(); M = D['tv_screen'].matrix_world.copy(); COL.objects.link(keep_lamp); keep_lamp.parent = None; keep_lamp.matrix_world = M; keep_lamp.name = 'screen_light'; pic = D['display_picture'].copy(); COL.objects.link(pic); pic.name = 'web_display'; bulb = D['ap_bulb'].copy(); COL.objects.link(bulb); bulb.name = 'web_bulb'
    lit_ = {o.name: o for o in D if o.type == 'LIGHT'}; [setattr(o, 'parent', None) or setattr(o, 'matrix_world', m) for o, m in [(o, o.matrix_world.copy()) for o in lit_.values()]]
    for r in ('tt_tonearm', 'tt_record'):
        for o in D[r].children_recursive: o.hide_render = True
    for r in [o for o in D if o.name.startswith('sleeve_')]:
        for o in r.children_recursive: o.hide_render = True
    B0 = set(D); [bpy.ops.import_scene.gltf(filepath=f'{JOIN}/{k}-plain.glb') for k in ('room', 'table')]; new = [o for o in D if o not in B0 and o.type == 'MESH']; ROOM = {o.name.split('.')[0]: o for o in new if o.name.split('.')[0] in ('room_desk', 'room_rest', 'room_shell', 'room_table', 'table_crate')}      # exactly what the browser has
    for o in new:
        if o not in ROOM.values(): D.remove(o)
    stay = ('lk_dark', 'outside', 'window_pane', 'pinnacle_glass', 'pl_strip', 'neon_', 'cable_sign', 'sign_box', 'tt_', 'platter', 'arm_', 'hs_', 'web_', 'screen_light', 'wall_front', 'door_', 'floor_under') ; live = {o.name for r in ('turntable', 'stoley01') for o in D[r].children_recursive}
    for o in [o for o in B0 if o.name in D and o.type == 'MESH' and o.name not in live and not o.name.startswith(stay) and not o.name.startswith('sleeve')]: D.remove(o)
    low_ = fetch(); BAKE = {'gear': low_['room_gear'], 'keys': low_['keys'], 'chair': low_['room_chair'], 'crt': low_['static_tv'], 'monitor_l': low_['monitor']}; r_ = low_['monitor'].copy(); r_.data = r_.data.copy(); COL.objects.link(r_); r_.matrix_world = at_['monitor_r'] @ at_['monitor_l'].inverted(); BAKE['monitor_r'] = r_; log('meshes', {k: len(o.data.polygons) for k, o in BAKE.items()})
    for m in [m for m in bpy.data.materials if m.name.split('.')[0] in [g + '_atlas' for g in PIECE]]:
        g = m.name.split('_')[0]; t = m.node_tree; b = bsdf(m); u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'Lightmap'
        for k, sock in (('color', 'Base Color'), ('glow', 'Emission Color')): n = t.nodes.new('ShaderNodeTexImage'); n.image = img(f'{OUT}/{g}_{k}.png'); t.links.new(u.outputs[0], n.inputs[0]); t.links.new(n.outputs[0], b.inputs[sock])
        b.inputs['Emission Strength'].default_value = GLOW
    for m in bpy.data.materials:
        if m.name.startswith('gear_wool'): bsdf(m).inputs['Base Color'].default_value = (.088, .139, .132, 1)
        if m.name.startswith('monitor_mesh'): bsdf(m).inputs['Base Color'].default_value = (.02, .02, .021, 1); bsdf(m).inputs['Alpha'].default_value = .42; m.use_backface_culling = False
        if m.name.startswith(('room_wool', 'room_canvas', 'room_floor', 'room_walnut')) and m.node_tree:
            t = m.node_tree; b = bsdf(m); l = b.inputs['Base Color'].links
            if l and l[0].from_node.type == 'TEX_IMAGE': v = t.nodes.new('ShaderNodeVertexColor'); x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; f = l[0].from_socket; t.links.new(f, x.inputs[6]); t.links.new(v.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], b.inputs['Base Color'])
    own_lamp = {'monitor_l': 'L_monitor_l', 'monitor_r': 'L_monitor_r', 'crt': 'L_strip'}; only_ = {k: lit_.pop(k) for k in own_lamp.values() if k in lit_}      # lamps for one piece alone. A bake does not know light linking: they get a turn of their own
    for o in only_.values(): o.light_linking.receiver_collection = None; o.hide_render = True
    for m in bpy.data.materials:
        for n in [n for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == 'BSDF_PRINCIPLED']:
            for k in ('Normal', 'Metallic'): [m.node_tree.links.remove(l) for l in list(n.inputs[k].links)]
            n.inputs['Metallic'].default_value = 0
    gpu('desk light'); s = scene.cycles; s.samples = SPP; s.use_adaptive_sampling = False; s.max_bounces = 8; s.diffuse_bounces = 6; s.transparent_max_bounces = 12; s.sample_clamp_indirect = 5; from scene.denoise import denoise; raw = {}
    def bake(o, n_):
        im = bpy.data.images.new('lm', n_, n_, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; uv = o.data.uv_layers; uv.active = uv.get('Lightmap') or uv[1]; tmp = []
        for m in {m for m in o.data.materials if m}: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; tmp.append((m, n))
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True)
        q = np.empty(n_ * n_ * 4, np.float32); im.pixels.foreach_get(q); [m.node_tree.nodes.remove(n) for m, n in tmp]; bpy.data.images.remove(im); q = q.reshape(n_, n_, 4)[::-1]; return q[..., :3] * (q[..., 3:] > .5), rim(q[..., 3] > .5, 1)[..., None].astype(np.float32)
    for g in ONLY:
        raw[g] = bake(BAKE[g], dict(gear=2048).get(g, 1024))
        if g == 'keys':                                                   # what a key down uncovers: once with every other white one down, once with the rest
            o = BAKE[g]; me = o.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); K = np.empty(len(me.vertices), np.float32); me.attributes['_KEY'].data.foreach_get('value', K); H = place.hinge(room.desk_frame()); press = np.array(H @ Matrix.Rotation(LK.PRESS, 4, 'X') @ H.inverted()); up = above(o, 1024); more = []; [setattr(q, 'hide_render', True) for q in D if base(q) == 'lk_dark']
            for odd in (0, 1): W_ = V.reshape(-1, 3).copy(); d_ = np.isin(K, LK.WHITE_KEYS[odd::2]); W_[d_] = W_[d_] @ press[:3, :3].T + press[:3, 3]; me.vertices.foreach_set('co', W_.ravel()); me.update(); more.append(bake(o, 1024)[0])
            me.vertices.foreach_set('co', V); me.update(); [setattr(q, 'hide_render', False) for q in D if base(q) == 'lk_dark']; q = raw[g][0]; raw[g] = (q * up + np.maximum.reduce([q, *more]) * (1 - up), raw[g][1])
        log('baked', g, 'mean %.3f max %.2f' % (raw[g][0].mean(), raw[g][0].max()))
    turns = [g for g in ONLY if own_lamp.get(g) in only_]
    if turns:
        for m in bpy.data.materials:
            for n in [n for n in (m.node_tree.nodes if m.node_tree else ()) if n.type in ('BSDF_PRINCIPLED', 'EMISSION')]: k = n.inputs['Emission Strength' if n.type == 'BSDF_PRINCIPLED' else 'Strength']; [m.node_tree.links.remove(l) for l in list(k.links)]; k.default_value = 0
    for g in turns:
        for o in D:
            if o.type == 'LIGHT': o.hide_render = o != only_[own_lamp[g]]
        o = BAKE[g]
        if g == 'crt':                                                    # only the drawer with the controls
            o = o.copy(); o.data = o.data.copy(); COL.objects.link(o); low = bmesh.new(); low.from_mesh(o.data); zt = min(v.co.z for v in low.verts) + .0845 + .014; bmesh.ops.delete(low, geom=[f for f in low.faces if max(v.co.z for v in f.verts) > zt], context='FACES'); low.to_mesh(o.data); low.free(); BAKE[g].hide_render = True
        q = bake(o, len(raw[g][0]))[0]; raw[g][0][:] += np.maximum(0, q); log('own lamp', g, 'mean %.3f' % q.mean()); BAKE[g].hide_render = False
    for g, (q, on) in raw.items(): encode(denoise(fill(q * on, on), f'{OUT}/dn_{g}_{KIND}'), g, KIND)
    sys.exit(0)

# ------------------------------------------------------------------ files
def weave(n=32, k=12):
    """The cloth of soft.py as a picture that repeats: n yarns each way, k points a yarn."""
    N = n * k; r = np.random.default_rng(7); y, x = np.mgrid[0:N, 0:N] / k; tau = 2 * math.pi / n; wob = lambda s: sum(np.sin(tau * (a * x + b * y) + c) for a, b, c in zip(r.integers(-9, 10, 8), r.integers(-9, 10, 8), r.uniform(0, 6.3, 8))) * .045
    X, Y = x + wob(0), y + wob(1); ix, iy = np.floor(X).astype(int), np.floor(Y).astype(int); h = lambda f: np.sqrt(np.maximum(np.sin(f * math.pi), 0)); A, B = h(X - ix), h(Y - iy); up = (ix + iy) % 2 == 1; H = np.where(up, A * (.62 + .38 * B), B * (.62 + .38 * A)); fib = r.random((N, N)); fib = (fib + np.roll(fib, 1, 0) + np.roll(fib, 1, 1)) / 3
    warp, weft = r.random(n), r.random(n); tone = np.where(up, warp[ix % n], weft[iy % n]); c = np.where(up[..., None], np.array((.108, .159, .148)), np.array((.070, .119, .112))) * (.72 + .56 * tone)[..., None] * (.42 + .72 * H)[..., None] * (.82 + .36 * fib)[..., None]
    g = H * 1.6 + fib * .12; q = np.dstack([-(np.roll(g, -1, 1) - np.roll(g, 1, 1)), (np.roll(g, -1, 0) - np.roll(g, 1, 0)), np.ones((N, N)) * 1.3]); q /= np.linalg.norm(q, axis=2, keepdims=True); return c, q * .5 + .5
def holes(n=256):
    """Six-sided holes in dark steel: 8 across, 4 pairs of rows down. Colour and what is left of the sheet."""
    y, x = (np.mgrid[0:n, 0:n] + .5) / n; x, y = x * 8, y * 4; cell = lambda ox, oy: (lambda a, b: np.maximum(a, a * .5 + b * 3 ** .5 / 2))(np.abs((x + ox) % 1 - .5), np.abs((y + oy) % 1 - .5) * 3 ** .5); d = np.minimum(cell(0, 0), cell(.5, .5)); return np.clip((d - .5 * 1.48 / 1.9) * n / 8 + .5, 0, 1)
if MODE == 'glb':
    srgb = lambda q: np.where(q <= .0031308, q * 12.92, 1.055 * np.maximum(q, 1e-9) ** (1 / 2.4) - .055); q8 = lambda q: (q.clip(0, 1) * 255 + .5).astype(np.uint8); L = fetch(); c, n = weave(); png(f'{OUT}/wool_color.png', q8(srgb(c))); png(f'{OUT}/wool_normal.png', q8(n)); A = holes(); im = bpy.data.images.new('holes', 256, 256, alpha=True); im.pixels.foreach_set(np.dstack([np.full((256, 256, 3), .155), A]).astype(np.float32).ravel()); im.filepath_raw = f'{OUT}/holes.png'; im.file_format = 'PNG'; im.save()
    with bpy.data.libraries.load(f'{OUT}/alone.blend') as (src, dst): dst.objects = list(src.objects)
    alone = list(dst.objects); [COL.objects.link(o) for o in alone]; bpy.context.view_layer.update(); at_ = room.places(); W = {o.name: o.matrix_world.copy() for o in alone}
    def dress(m, color=None, orm=None, glow=None, normal=None, uv='UVMap', rough=None, k=1., alpha=False, strength=GLOW):
        t = m.node_tree; b = bsdf(m); u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = uv; T = lambda f, d: (lambda q: (setattr(q, 'image', img(f'{OUT}/{f}.png', d)), t.links.new(u.outputs[0], q.inputs[0]), q)[-1])(t.nodes.new('ShaderNodeTexImage'))
        if color: q = T(color, False); t.links.new(q.outputs[0], b.inputs['Base Color']); alpha and t.links.new(q.outputs[1], b.inputs['Alpha'])
        if orm: q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(T(orm, True).outputs[0], q.inputs[0]); t.links.new(q.outputs[1], b.inputs['Roughness']); t.links.new(q.outputs[2], b.inputs['Metallic'])
        if glow: t.links.new(T(glow, False).outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = strength
        if normal: q = t.nodes.new('ShaderNodeNormalMap'); q.inputs[0].default_value = k; t.links.new(T(normal, True).outputs[0], q.inputs[1]); t.links.new(q.outputs[0], b.inputs['Normal'])
        if rough is not None: b.inputs['Roughness'].default_value = rough
        return m
    for m in list(bpy.data.materials):
        n_ = m.name.split('.')[0]; g = n_.split('_')[0]
        if n_.endswith('_atlas'): dress(m, g + '_color', g + '_orm', None if g in ('chair', 'keys') else g + '_glow', None if g == 'keys' else g + '_normal')      # the keys are smooth: a packed relief only made blotches in their shine
        if n_ == 'gear_wool': dress(m, 'wool_color', None, None, 'wool_normal', rough=.95)
        if n_ == 'monitor_mesh': dress(m, 'holes', alpha=True, rough=.5); m.surface_render_method = 'BLENDED'
    def solo(name, of, mat_, M, parent=None):
        o = next(o for o in alone if o.get('of') == of); q = bpy.data.objects.new(name, o.data.copy()); COL.objects.link(q); q.data.materials.clear(); q.data.materials.append(mat_); q.parent = parent; q.matrix_basis = M; return q
    def write(name, obs, **more):
        for o in obs: o.name = o.name.split('.')[0]
        bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_image_format='AUTO', export_extras=True, **more); log('WROTE', name, [o.name for o in obs])
    # the desk: atlas and cloth, the picture on the screen, the bulb, two needles that turn about their own height
    shot = plain('room_display', (0, 0, 0), .06); b = bsdf(shot); x = shot.node_tree.nodes.new('ShaderNodeTexImage'); x.image = img(os.path.join(HERE_DESK, 'screen.webp')); shot.node_tree.links.new(x.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.7
    bulb = plain('lamp_desk', (0, 0, 0), .5); bsdf(bulb).inputs['Emission Color'].default_value = (1, .66, .36, 1); bsdf(bulb).inputs['Emission Strength'].default_value = 9.; ink = plain('vu_needle', (.012, .010, .009), .8)
    face = solo('display', 'display_picture', shot, Matrix.Translation(W['alone_display_picture'].to_3x3() @ Vector((0, -.0006, 0))) @ W['alone_display_picture']); out = [L['room_gear'], face, solo('glow_desk', 'ap_bulb', bulb, W['alone_ap_bulb'])]
    for o in [o for o in alone if o.get('of') == 'vu_needle']:
        l = max(v.co.y for v in o.data.vertices); w = .00042; q = bpy.data.objects.new('vu_1176' if o.matrix_world.translation.y > room.DESK_Y else 'vu_la2a', new_mesh('needle', [(-w, l * .62, 0), (w, l * .62, 0), (w * .5, 2 * l * .98, 0), (-w * .5, 2 * l * .98, 0)], [(0, 1, 2), (0, 2, 3)], [ink])); COL.objects.link(q); q.data.transform(Matrix.Translation((0, 0, 0))); q.matrix_basis = o.matrix_world @ Matrix.Translation((0, -l, 0)); out.append(q); log('needle', q.name, tuple(round(v, 3) for v in q.matrix_basis.translation), 'length', round(2 * l, 4))
    write('gear', out)
    root = bpy.data.objects.new('room_keys', None); COL.objects.link(root); m = L['keys']; m.data.transform(place.hinge(room.desk_frame()).inverted()); m.parent = root; write('keys', [root, m], export_attributes=True)      # their hinge is the file's own x axis; room_keys is where the page looks for the light
    m = L['room_chair']; m.data.transform(at_['chair'].inverted()); write('chair', [m])      # from the foot of its column on the floor, the point it turns about; its front is +z
    m = L['monitor']; m.data.transform(at_['monitor_l'].inverted()); write('monitor', [m])
    root = bpy.data.objects.new('tv', None); COL.objects.link(root); T = W['alone_tv']; root.matrix_basis = at_['crt'].inverted() @ T; s = L['static_tv']; s.data.transform(T.inverted()); s.parent = root; g = plain('tv_screen', (.01, .012, .011), .1); kids = [s, solo('tv_screen', 'tv_screen', g, T.inverted() @ W['alone_tv_screen'], root)]
    for k in ('power', 'channel', 'volume'): e = bpy.data.objects.new('tv_knob_' + k, None); COL.objects.link(e); e.parent = root; e.matrix_basis = T.inverted() @ W['alone_tv_knob_' + k]; kids.append(e)
    write('crt', [root, *kids]); sys.exit(0)
