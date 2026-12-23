"""Zone registry for the Blender side: which modules make up each zone, and how it is baked.
To add a zone: write its module(s), add an entry here, bake it, then register it in components/after-hours/zones/registry.ts."""
import importlib
from .kit import *

ZONES = {
    'corner': dict(
        modules=['room_shell', 'cabinet', 'turntable', 'records', 'speakers', 'lamps', 'lounge_chair', 'props'],
        context=['beyond'],          # zones whose light and surfaces must be there while this one bakes
        lightmap=1.0,                # lightmap size relative to the px argument
        # spend texels where the camera looks: ceiling, side wall and floor edge get about a tenth
        texels={'shell': lambda c: .32 if c.z > 2.6 or c.x > 4 else 1},
        # brightest light each lightmap can hold, brighter is clipped. Fixed at v0.2's values so highlights do not shift when
        # objects change; a group left out gets its own 99.6th percentile
        white={'shell': 1.923, 'hifi': 4.4467, 'props': 1.8506},
        cameras=True),
    'beyond': dict(modules=['beyond'], context=['corner'], lightmap=1.0, texels={}, white={'beyond': 1.923}, cameras=False),
}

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
            for n in ZONES[z]['modules']: build_module(n)
    w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)

def zone_of(o): return next(z for z, d in ZONES.items() if o['ah_module'] in d['modules'])

def match(table, name, default=None):
    """Look a name up by exact key, or by prefix for keys ending in '_'. The key '' matches anything."""
    if name in table: return table[name]
    return next((v for k, v in table.items() if k.endswith('_') and name.startswith(k)), table.get('', default))
