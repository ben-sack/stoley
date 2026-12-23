"""What wall_games.py and floor_clutter.py share: the atlas, and flat things on the wall. The building blocks are the bar's."""
import json
from .kit import *
from .materials import *
from .modules import bar, barware
from .modules.bar import Geo, revolve, block, pipe, at, cell, bottle

WALL = -3.20                                           # the plaster, facing +X. On it: a runs along +Y, which is to the right as you look, b up
ATLAS = json.load(open(C + 'gen/games/atlas.json')); bar.CELL.update(ATLAS['cells'])
def materials():
    """Three in all: the atlas, and two that the bar brings as well: bar_props for bottles and brass, bar_clear for glasses."""
    barware.materials(); P = mat('games_props', col=C + 'gen/games/props.png', roughtex=C + 'gen/games/rough.png', emit=(1, 1, 1), emit_tex=C + 'gen/games/glow.png', emit_strength=GLOW); return P, bar.PROPS, barware.CLEAR
GLOW = 2.0                                             # the site shows the tubes in the picture's own red, past the tone curve (pureGlow in registry.ts); above 1 their edges light up
def paper_material(P):
    """The atlas again, for paper on the wall while it is baked: light on its way to anything else passes through it. Sheets lying on each other
    half a millimetre apart would otherwise bake black, and that black creeps out round their edges. one_material() turns it back into the atlas."""
    if 'games_paper' in bpy.data.materials: return bpy.data.materials['games_paper']
    m = P.copy(); m.name = 'games_paper'; nt = m.node_tree; o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); src = o.inputs[0].links[0].from_socket
    lp, a, mx, t = (nt.nodes.new('ShaderNode' + k) for k in ('LightPath', 'Math', 'MixShader', 'BsdfTransparent')); a.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Shadow Ray'], a.inputs[0]); nt.links.new(lp.outputs['Is Diffuse Ray'], a.inputs[1]); nt.links.new(a.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); return m
def one_material():
    for o in bpy.data.objects:
        if o.type != 'MESH' or 'games_paper' not in o.data.materials: continue
        n = [m.name for m in o.data.materials]; a, b = n.index('games_paper'), n.index('games_props')
        for p in o.data.polygons:
            if p.material_index == a: p.material_index = b
def plank(g, m, length, w, t, n=0, bevel=0, skip=()):
    """Wood from the atlas, its grain along the x of m; w is its y, t its z. Mostly without bevels: strips that thin bake dirty."""
    block(g, (length, w, t), m, f'g_wood_{n}', bevel, full=True, skip=skip)
def on_wall(a, b, out=0, tilt=0):
    """Frame for something hung on the wall: its own x to the right, z up, and -y out into the room."""
    return at(WALL + out, a, b, math.pi / 2, ry=math.radians(tilt))
def flat(g, m, w, h, tex, lift=0, curl=0, n=1):
    """A sheet facing -Y of m. curl lifts its lower edge off the wall by that much."""
    c = m.to_3x3() @ Vector((0, -1, 0)); y = lambda v: -lift - curl * (1 - v) ** 2.2
    for i in range(n):
        v0, v1 = i / n, (i + 1) / n; q = [m @ Vector((s * w / 2, y(v), (v - .5) * h)) for s, v in ((-1, v0), (1, v0), (1, v1), (-1, v1))]; g.face(q, [cell(tex, s, v) for s, v in ((0, v0), (1, v0), (1, v1), (0, v1))], lambda q: c)
        if curl: b = m.to_3x3() @ Vector((0, .0003, 0)); g.face([p + b for p in q], [cell('g_napkin')] * 4, lambda q: -c)      # the site hides backs, so curled paper needs one
def disc(g, m, r, tex, lift=0, n=16):
    c = m.to_3x3() @ Vector((0, -1, 0)); p = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]; g.face([m @ Vector((r * x, -lift, r * z)) for x, z in p], [cell(tex, .5 + .46 * x, .5 + .46 * z) for x, z in p], lambda q: c)
