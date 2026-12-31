"""The page's cameras, Blender axes: position, point looked at, vertical angle. `wide` is for desktop, 16:10, `tall` for a phone, 390 x 844.

start    from the chair, eyes on the middle of the CRT's glass: the end of the opening. The console is at the left hand, the desk at the right; the page turns there, about the eyes (GAZE).
room     the approved picture.
records  the DJ console from its middle: at 16:10 both players with their whole jog wheels, the mixer on the centre line. On a phone the whole console under the photo; the page's list covers what is below the first row of records, crate and bag with it.
deck     the live site's own `deck` (lib/after-hours/scene-manifest.ts), gone along with the live deck.
near     phone only: the STOLEY-01 in three parts, left to right, because the whole machine across a phone makes its letters 3 pixels high."""
import math
from mathutils import Vector, Matrix

GLASS = Vector((1.078, 1.572, .792))                                     # middle of the CRT's glass
ROOM = {'wide': ((-.14, -1.80, 1.74), (.74, .94, 1.19), 51), 'tall': ((-.34, -2.05, 1.72), (1.42, .52, 1.14), 60)}
live = lambda p, t, f: ((p[0], -p[2], p[1]), (t[0], -t[2], t[1]), f)
SEAT = (.72, .20, 1.20)                                                  # the eyes of somebody in the chair; room.CHAIR stands under them
GAZE = dict(television=tuple(GLASS), console=(-.36, 1.80, .90), desk=(1.60, .25, .82))      # what they look at
M = Vector((1.405, .010, .778)); q = lambda pitch, d, y=0: (round(M.x - d * math.cos(math.radians(pitch)), 3), round(M.y + y, 3), round(M.z + d * math.sin(math.radians(pitch)), 3))
VIEWS = {
    'start': {'wide': (SEAT, tuple(GLASS), 46), 'tall': (SEAT, tuple(GLASS), 58)},
    'room': ROOM,
    'records': {'wide': live((-.36, 1.46, -.108), (-.36, 1.04, -1.86), 43), 'tall': live((-.36, 1.5, 1.0), (-.36, 1.51, -1.86), 75.2)},
    'deck': {'wide': live((-.5554, 1.13, -1.16), (-.7804, .83, -1.7), 32), 'tall': live((-.6954, 1.42, -.72), (-.7954, .76, -1.7), 42)},
    'instrument': {'wide': (q(56, .70), (1.400, .010, .770), 26), 'tall': (q(60, 1.02), (1.400, .010, .740), 54)},
    'crt': {'wide': ((.62, .49, .95), (1.10, 1.572, .795), 34), 'tall': ((.56, .35, .98), (1.078, 1.572, .80), 48)},
}
# What the page looks from: the chair, and on his feet at the console. `room` above is
# only for the outside stills.
WORK = ((.95, .12, 1.25), (1.41, .01, .74))
PAGE = VIEWS | {
    'room': VIEWS['start'],
    'keys': {'wide': ((.84, .40, 1.24), (1.40, .46, .75), 48), 'tall': ((.96, .56, 1.2), (1.36, .60, .76), 38)},
    'records': {'wide': ((-.36, .85, 1.68), (-.36, 1.76, .95), 61), 'tall': ((.55, .9, 1.66), (-.2, 1.7, .83), 66)},
    'instrument': {'wide': (*WORK, 37), 'tall': (*WORK, 38)},
}
NEAR = [(q(60, .56, y), (1.400, .010 + y, .775), 44) for y in (.135, 0, -.135)]
ASPECT = {'wide': 1.6, 'tall': 390 / 844}
def lens(o, v):
    """Camera object o becomes view v."""
    p, t, f = v; o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.data.sensor_fit = 'VERTICAL'; o.data.angle = math.radians(f)
def seen(v, aspect, P):
    """Where the points P lie in the picture, as shares from its left and top edge."""
    p, t, f = v; p = Vector(p); R = (Vector(t) - p).to_track_quat('-Z', 'Y').to_matrix().transposed(); h = math.tan(math.radians(f) / 2); out = []
    for c in P: x, y, z = R @ (Vector(c) - p); out.append((.5 + x / -z / h / aspect / 2, .5 - y / -z / h / 2))
    return out
