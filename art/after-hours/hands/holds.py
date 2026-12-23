"""The one hold tested so far: a record level above the platter, between two hands, fingers on its edge."""
import bpy, numpy as np, math
import sources, grip
from mathutils import Vector

CENTRE = (-.655, 1.70, .905)                 # underside of the record: 6 cm above where it lies on the platter
R = .1508                                    # record radius, from scene/modules/records.py
HOLD = {   # rim angle of the middle finger (0 = right, 90 = far side), where the elbow is
    # The right hand has only been fitted, not rendered in the room: from this side its forearm crosses in front of the turntable camera.
    'right': dict(phi=-38, elbow=(-.24, 1.22, 1.0)),
    'left': dict(phi=238, elbow=(-.78, 1.12, .99)),
}
_cache = {}
def hand(which='aksel', target='caucasian-male-young'):
    if (which, target) not in _cache: _cache[which, target] = (o := sources.makehuman(which, target))[0], grip.Hand(*o)
    return _cache[which, target]

def fit(side, which='aksel', target='caucasian-male-young', **over):
    ob, h = hand(which, target); k = {**HOLD[side], **over}; s = 1 if side == 'right' else -1
    c = (s * CENTRE[0], *CENTRE[1:]); phi = math.radians(k['phi']); phi = phi if s == 1 else math.pi - phi; e = (s * k['elbow'][0], *k['elbow'][1:])
    # start: palm up under the edge, fingers pointing in, thumb coming over the top
    out = np.array((math.cos(phi), math.sin(phi), 0)); up = np.array((0, 0, 1.))
    tang = np.array((-out[1], out[0], 0)); best = None
    for pitch in (-.8, 0):                             # several starts: the fit has more than one resting place
        for roll in (-1, 0, 1):
            fwd = grip.unit(-out + up * pitch); palm = grip.unit(up + tang * roll); palm = grip.unit(palm - fwd * (palm @ fwd)); thumbwards = np.cross(fwd, palm)
            B = np.stack((fwd, palm, thumbwards), 1) @ np.stack((h.fwd, h.palm, np.cross(h.fwd, h.palm)), 1).T
            t = grip.solve(h, c, R, math.degrees(phi), e, B, **k.get('solve', {}))
            if k.get('log'): print('  start', pitch, roll, t[3]['cost'], 'elbow off', t[3]['elbow off degrees'], 'deg', *list(t[3]['degrees'].values())[:2])
            if best is None or t[3]['cost'] < best[3]['cost']: best = t; t[3]['start'] = (pitch, roll)
    p, M, v, rep = best
    if s == -1: v = v * (-1, 1, 1)
    return dict(object=ob, hand=h, params=p, matrices=M, verts=v, report=rep, sign=s)

def build(side, **kw):
    """Posed copy as a plain mesh, smoothed once. Returns the object and the fit."""
    f = fit(side, **kw); me = f['object'].data.copy(); me.name = 'hand_' + side; me.vertices.foreach_set('co', f['verts'].ravel().astype('f'))
    if f['sign'] == -1: me.flip_normals()
    me.update(); o = bpy.data.objects.new('hand_' + side, me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 2; return o, f
