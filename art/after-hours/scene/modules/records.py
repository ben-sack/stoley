"""The five sleeves on their ledge, and the one record that lies on the platter."""
from ..kit import *
from ..materials import *

GROUP = 'hifi'
SLEEVES = ['kilimanjaro', 'annie', 'seeking-pleasure', 'push-that', 'yesu']     # same ids as lib/after-hours/content.ts
PIVOTS = ('tt_record', *('sleeve_' + s for s in SLEEVES))
SEPARATE = ('sleeve_',)                               # exported as individual meshes: the card and its cover
LEDGE_Z = 1.20
PLATTER_TOP = .0263                                   # above the tt_platter pivot

def ledge():
    W = 1.78
    box('ledge_shelf', (W, .085, .022), (CX, 1.957, LEDGE_Z), WALNUT, .003)
    box('ledge_lip', (W, .010, .024), (CX, 1.919, LEDGE_Z + .004), WALNUT, .002)
    for i, s in enumerate(SLEEVES):
        e = empty('sleeve_' + s, (CX + (i - 2) * .345, 1.937, LEDGE_Z + .0115)); e.rotation_euler = (math.radians(-8), 0, 0)
        box('card_' + s, (.315, .0032, .315), (0, 0, .1575), CARD, .0008, 1, parent=e, scale=None)
        me = quad('cover_' + s, .1570, .1570, mat('cover_' + s, col=f'{PUBLIC}covers/{s}.jpg', rough=.42))
        o = bpy.data.objects.new('cover_' + s, me); o.location = (0, -.0019, .1575); link(o, e)

def record():
    """Parented to the platter, so it turns with it. Built at the origin when previewed without the turntable."""
    rec = empty('tt_record', (0, 0, PLATTER_TOP), 0, bpy.data.objects.get('tt_platter'))
    lathe('record_vinyl', [(.0036, 0), (.1495, 0), (.1508, .0008), (.1508, .0013), (.1495, .0020), (.1455, .0017), (.0525, .0017), (.0505, .0021), (.0036, .0021)], (0, 0, 0), VINYL, 128, parent=rec)
    lathe('record_label', [(.0037, .00225), (.0500, .00225), (.0502, .0020)], (0, 0, 0), LABEL, 64, parent=rec)

def before_export():
    for m in bpy.data.materials:                      # covers are bound at runtime from /covers
        if m.name.startswith('cover_'):
            nt = m.node_tree; b = nt.nodes['Principled BSDF']
            for n in [n for n in nt.nodes if n.type in ('TEX_IMAGE', 'MIX')]: nt.nodes.remove(n)
            b.inputs['Base Color'].default_value = (1, 1, 1, 1)

def build():
    with stream(2053): ledge()
    record()
