"""Writes public/studio/scene.json, what the page needs to know about the room. Files, sizes and nodes are read from what is there; cameras, places and lamps from the room itself.

  Blender -b --factory-startup --python manifest.py -- <raw folder>/light.json"""
import os, sys, json, struct
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); PUB = os.path.dirname(os.path.dirname(HERE)) + '/public/studio/'
from studio.common import *
from studio import room, cams, gear as G
from studio.table import console
from studio.desk import place, launchkey as LK
LIGHT = os.path.abspath(sys.argv[-1]) if sys.argv[-1].endswith('.json') else ''                       # light.mjs writes it

run = lambda p: [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]
view = lambda v: dict(position=run(v[0]), target=run(v[1]), fov=round(v[2], 2))
def glb(path):
    """Size, triangles as drawn, draw calls, nodes and materials of a file."""
    b = open(path, 'rb').read(); j = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); tri = draws = 0
    for n in j['nodes']:
        for p in j['meshes'][n['mesh']]['primitives'] if 'mesh' in n else (): tri += j['accessors'][p['indices']]['count'] // 3; draws += 1
    names = [n['name'] for n in j['nodes'] if n.get('name')]; pads = [n for n in names if n.startswith('pad_')]; return dict(bytes=len(b), triangles=tri, drawCalls=draws, nodes=[n for n in names if n not in pads] + (['pad_<track 0-3>_<step 00-15>'] if pads else []), materials=[m.get('name') for m in j.get('materials', ())])
def lamps():
    """What shines in the room, as three.js wants it: Blender's watts / 4 pi, measured on a white card under each kind of lamp. A sun's strength stays as it is. An area lamp has the strength it gives straight ahead, as a spot of 60 degrees to each side."""
    out = []
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        l = o.data; p = o.matrix_world.translation; d = o.matrix_world.to_quaternion() @ Vector((0, 0, -1)); e = dict(name=o.name, type='directional' if l.type == 'SUN' else 'spot' if l.type in ('AREA', 'SPOT') else 'point', position=run(p), color=[round(c, 3) for c in l.color])
        if l.type == 'SUN': e |= dict(target=run(p + d), intensity=round(l.energy, 3))
        elif l.type == 'AREA': e |= dict(target=run(p + d), intensity=round(l.energy / math.pi, 3), angle=1.0472, penumbra=1, size=[round(l.size, 3), round(l.size_y if l.shape == 'RECTANGLE' else l.size, 3)])
        elif l.type == 'SPOT': e |= dict(target=run(p + d), intensity=round(l.energy / 4 / math.pi, 3), angle=round(l.spot_size / 2, 4), penumbra=round(l.spot_blend, 2))
        else: e |= dict(intensity=round(l.energy / 4 / math.pi, 3))
        if o.name in ('L_door', 'L_dusk', 'L_room', 'L_sky', 'L_bounce', 'sun', 'L_monitor_l', 'L_monitor_r', 'L_strip'): e['bakedOnly'] = True      # broad light, or kept off by walls in the bake: at runtime it is in the reflection picture, and nothing would stop it
        out.append(e)
    glow = [e for e in out if e['name'].startswith('L_neon')]; out = [e for e in out if e not in glow]
    if glow: k = sum(e['intensity'] for e in glow); out.append(dict(name='L_neon', type='point', position=[round(sum(e['position'][i] * e['intensity'] for e in glow) / k, 3) for i in range(3)], color=glow[0]['color'], intensity=round(k / 4, 3), bakedOnly=True))      # many small patches in the bake: here one lamp for things that move
    return out

if __name__ == '__main__':
    room.build(True); console.build('oak'); night = lamps(); AT = room.places(); g = bpy.data.objects['tv_screen']; P = [g.matrix_world @ v.co for v in g.data.vertices]; glass = {}
    for k in ('wide', 'tall'): x, y = zip(*cams.seen(cams.VIEWS['start'][k], cams.ASPECT[k], P)); glass[k] = dict(x=round((min(x) + max(x)) / 2, 4), y=round((min(y) + max(y)) / 2, 4), w=round(max(x) - min(x), 4), h=round(max(y) - min(y), 4))
    S = room.desk_frame() @ at(0, 0, G.DESK[2]) @ at(*room.INSTRUMENT[:2], 0, room.INSTRUMENT[2]); places = {k: yup(m) for k, m in AT.items()} | dict(deck=dict(position=[0, 0, 0], quaternion=[0, 0, 0, 1]), stoley01=yup(S))
    H = place.hinge(room.desk_frame()); places['keys'] = yup(H); tip = lambda x: run(H @ Vector((x, 0, 0))); board = H @ Matrix.Translation(LK.HINGE).inverted()      # the piano: its file's own x axis is the hinge
    keys = dict(mesh='keys', attribute='_KEY', hinge=[tip(LK.X_(284)), tip(LK.X_(2023))], axis=run(H.to_3x3() @ Vector((1, 0, 0))), angle=round(LK.PRESS, 5), travel=LK.TRAVEL, keys=[dict(midi=n, middle=run(board @ Vector(k['middle'])), width=round(k['width'], 4), length=round(k['length'], 4), black=k['black']) for n, k in LK.keys().items()])
    files = {n[:-4]: dict(url='/studio/' + n, **glb(PUB + n)) for n in sorted(os.listdir(PUB)) if n.endswith('.glb')}
    for n in [n for n in files if n.endswith('-small')]: q = files.pop(n); files[n[:-6]]['small'] = dict(url=q['url'], bytes=q['bytes'])      # for phones
    d = dict(version=2, axes='metres, Y up; (x, y, z) here is (x, -z, y) in Blender', cameras={n: {k: view(v) for k, v in q.items()} for n, q in cams.PAGE.items()}, aspect={k: round(v, 4) for k, v in cams.ASPECT.items()}, glass=glass, placements=places, seat=dict(eyes=run(cams.SEAT), gaze={k: dict(target=run(t), chair=yup(room.chair_at(math.atan2(t[1] - cams.SEAT[1], t[0] - cams.SEAT[0])))['quaternion']) for k, t in cams.GAZE.items()}), keys=keys,
             files=files, stills={}, lamps=dict(night=night), hide=['record_test-loop-b'], tone=dict(curve='AgX', look='Medium High Contrast', contrast=1.2, pivot=.60606, gamma=2.4, exposure=dict(night=round(2 ** .4, 3))))
    for n in sorted(os.listdir(PUB + 'stills')): k = n.rsplit('.', 1)[0]; d['stills'].setdefault(k, {})[n.rsplit('.', 1)[1]] = dict(url='/studio/stills/' + n, bytes=os.path.getsize(PUB + 'stills/' + n))
    if os.path.exists(LIGHT): d |= json.load(open(LIGHT))
    d['lightmaps'] |= json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/desk/light.json'))              # desk, television and loudspeakers bring their own
    whole = lambda q: {k: whole(v) for k, v in q.items()} if isinstance(q, dict) else [whole(v) for v in q] if isinstance(q, (list, tuple)) else int(q) if isinstance(q, float) and q == int(q) else q      # 1, not 1.0 or -0.0, as JavaScript writes it
    json.dump(whole(d), open(PUB + 'scene.json', 'w', newline='\n'), indent=1); print('SCENE', json.dumps(d['glass']), json.dumps(d['placements']['stoley01']), {k: (v['triangles'], v['drawCalls'], v['bytes']) for k, v in d['files'].items()})
