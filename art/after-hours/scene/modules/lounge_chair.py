"""The lounge chair: Poly Haven mid_century_lounge_chair (CC0)."""
from ..kit import *
from ..materials import *

GROUP = 'props'

def build():
    chair = gltf('mid_century_lounge_chair', (1.20, .52, .008), math.radians(-38), .92)
    for m in {m for o in chair for m in o.data.materials}:   # lift the leather toward the brief's cognac
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); l = b.inputs['Base Color'].links[0]
        x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
        x.inputs[7].default_value = (1, .84, .66, 1); nt.links.new(l.from_socket, x.inputs[6]); nt.links.new(x.outputs[2], b.inputs['Base Color'])
