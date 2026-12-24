"""Zone registry for the Blender side: which modules make up each zone, and how it is baked.
To add a zone: write its module(s), add an entry here, bake it, then register it in components/after-hours/zones/registry.ts."""
import importlib, os
from .kit import *

ZONES = {
    'corner': dict(
        modules=['room_shell', 'cabinet', 'turntable', 'records', 'speakers', 'lamps', 'lounge_chair', 'props', 'foreground'],
        context=['beyond', 'lounge', 'bar', 'shelf', 'posters', 'entrance', 'tvcorner', 'games', 'cornerwalls'],  # zones whose light and surfaces must be there while this one bakes
        lightmap=1.0,                # lightmap size relative to the px argument
        # spend texels where the camera looks: ceiling, side wall and floor edge get about a tenth
        texels={'shell': lambda c: .32 if c.z > 2.6 or c.x > 4 else 1},
        # brightest light each lightmap can hold, brighter is clipped. Fixed at v0.2's values so highlights do not shift when
        # objects change; a group left out gets its own 99.6th percentile
        white={'shell': 1.923, 'hifi': 4.4467, 'props': 1.8506},
        # light above the white value keeps its colour past this runtime z, behind the arrival camera, where a lamp stands close to the plaster.
        # In front of it the wall lamp's glow stays as it was approved
        hue={'shell': 1.0},
        cameras=True),
    # One back room. The shell is all in `beyond`, so nothing has to match across the furniture zones that stand in it
    'beyond': dict(modules=['beyond', 'pool'], context=['corner', 'lounge', 'bar', 'shelf', 'posters', 'wall', 'tvcorner', 'games'], lightmap=1.0,
        texels={'beyond': lambda c: .32 if c.z > 2.6 else 1, 'pool': lambda c: .35 if c.z < .74 or c.z > 1.7 else 1},
        white={'beyond': 3.0, 'pool': 2.5}, cameras=False),
    'lounge': dict(modules=['tv', 'sofa'], context=['corner', 'beyond', 'bar', 'shelf', 'posters', 'wall', 'tvcorner', 'games'], lightmap=1.0, texels={}, white={'tv': 2.6, 'sofa': 2.2}, cameras=False),
    'bar': dict(modules=['bar'], context=['corner', 'beyond', 'lounge', 'shelf', 'posters', 'tvcorner', 'games'], lightmap=1.0, texels={'bar': lambda c: 2.5 if abs(c.x + 1.95) < .06 and 7.38 < c.y < 7.60 and c.z > 1.075 else 1}, white={'bar': 3.0}, cameras=False),
    # The bottles over the posters. The only part of the bar that the arrival camera sees
    'shelf': dict(modules=['bar_shelf'], context=['corner', 'beyond', 'lounge', 'bar', 'posters', 'tvcorner', 'games'], lightmap=.25, texels={}, white={'shelf': 2.0}, cameras=False),
    'posters': dict(modules=['posters'], context=['corner', 'beyond', 'lounge', 'bar', 'shelf', 'tvcorner', 'games'], lightmap=.5, texels={}, white={'posters': 1.7}, cameras=False),
    # The left plaster wall of the lounge and the shelf by the television. Its three small lamps light `beyond` and `lounge`
    'wall': dict(modules=['wall_frames'], context=['corner', 'beyond', 'lounge', 'bar', 'shelf', 'posters', 'tvcorner', 'games'], lightmap=.75,
        texels={'wall': lambda c: .5 if c.y < 3.1 or c.z < .45 else 1}, white={'wall': 3.0}, cameras=False),
    # Rugs and the things on the brick behind the television. Its bulbs and lava lamp light `beyond` and `lounge`
    'tvcorner': dict(modules=['tv_corner'], context=['corner', 'beyond', 'lounge', 'bar', 'shelf', 'posters', 'wall', 'games'], lightmap=.5, texels={}, white={'rugwall': 4.0}, cameras=False),
    # Left wall by the bar: cues, chalkboard, the neon, papers. And a rug, crates and a flight case. `beyond` carries the neon's light on the plaster
    'games': dict(modules=['wall_games', 'floor_clutter'], context=['corner', 'beyond', 'lounge', 'bar', 'shelf', 'posters', 'wall', 'tvcorner'], lightmap=1.25,
        texels={'games': lambda c: .3 if c.z < .06 else .55 if c.y > 8.5 or c.y < 6.03 else 1}, white={'games': 4.0}, cameras=False),
    # in the front wall, behind the arrival camera. Its wall light also lights the corner
    'entrance': dict(modules=['entrance'], context=['corner', 'cornerwalls'], lightmap=.5, texels={}, white={}, cameras=False),
    # What was collected along the walls behind the arrival camera. Its two lamps light `corner` and `entrance`
    'cornerwalls': dict(modules=['corner_walls'], context=['corner', 'entrance'], lightmap=.75, texels={}, white={'cornerwalls': 3.0}, hue={'cornerwalls': None}, cameras=False),
    'pool': dict(modules=['pool_play'], context=[], lightmap=1.0, texels={}, white={}, cameras=False),       # nothing here is baked
}

# Pieces that other people are still modelling have their entry already. They count from the moment their file is there.
here = lambda m: os.path.exists(f'{HERE}/scene/modules/{m}.py')
for z in list(ZONES):
    ZONES[z]['modules'] = [m for m in ZONES[z]['modules'] if here(m)]
    if not ZONES[z]['modules']: del ZONES[z]
for d in ZONES.values(): d['context'] = [z for z in d['context'] if z in ZONES]

# Modules built at the origin: where they stand (x, y) and how far they are turned about Z, in degrees. preview.py ignores this
PLACE = {
    'pool': (2.375, 5.785, 0), 'pool_play': (2.375, 5.785, 0),
    'tv': (-2.088, 2.535, 180),          # stand 25 mm off the brick; the middle of the screen is at x -2.01, as in the plan
}

def place(name):
    x, y, turn = PLACE.get(name, (0, 0, 0)); m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o['ah_module'] == name and not o.parent]: o.matrix_world = m @ o.matrix_world

def module(name): return importlib.import_module('.modules.' + name, __package__)

def build_module(name):
    """Build one module and mark its objects with the module that owns them."""
    before = set(bpy.data.objects); m = module(name)
    with stream(name): m.build()
    for o in bpy.data.objects:
        if o not in before: o['ah_module'] = name
    return m

def build(zones=ZONES):
    """Build whole zones, in registry order, whatever order they are asked for in."""
    for z in ZONES:
        if z in zones:
            for n in ZONES[z]['modules']:
                build_module(n)
                if n in PLACE: place(n)
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)

def zone_of(o): return next(z for z, d in ZONES.items() if o['ah_module'] in d['modules'])

def match(table, name, default=None):
    """Look a name up by exact key, or by prefix for keys ending in '_'. The key '' matches anything."""
    if name in table: return table[name]
    return next((v for k, v in table.items() if k.endswith('_') and name.startswith(k)), table.get('', default))
