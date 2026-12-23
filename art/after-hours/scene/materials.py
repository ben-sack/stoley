"""Materials used by more than one module. A material only one module uses belongs in that module: call mat() there.
Scanned sets (tex=...) are published once and shared by every zone at runtime, so reuse them freely."""
from .kit import *

MATS = {}
def mat(name, tex=None, color=(1, 1, 1), rough=None, metal=0.0, nor=1.0, col=None, nortex=None,
        roughtex=None, emit=None, emit_tex=None, emit_strength=0.0, two_sided=False, coat=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    m.use_backface_culling = not two_sided
    def image(p, data):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(p, data); return n
    cp = C + f'tex/{tex}/diffuse.jpg' if tex else col
    if cp:
        t = image(cp, False)
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1
        nt.links.new(t.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*color, 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*color, 1)
    np_ = C + f'tex/{tex}/nor_gl.jpg' if tex else nortex
    if np_ and nor > 0:
        t = image(np_, True); n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = nor
        nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
    rp = C + f'tex/{tex}/arm.jpg' if tex else roughtex
    if rp and rough is None:
        t = image(rp, True); s = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = 0.5 if rough is None else rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .15
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    if emit_tex:
        t = image(emit_tex, False); nt.links.new(t.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit_strength
    if tex: m['ah_scan'] = tex                       # its images are published once for all zones: see externalize.mjs
    MATS[name] = m
    return m

WALNUT = mat('walnut', 'walnut_veneer', (.36, .235, .145), nor=.6)
WALNUT_D = mat('walnut_dark', 'walnut_veneer', (.17, .10, .07), nor=.6)
BRICK = mat('brick', 'red_brick_03', (.62, .47, .40), nor=1.3)
PLASTER = mat('plaster', 'plastered_wall_04', (.62, .47, .33), nor=1.0)
FLOOR = mat('floor', 'plank_flooring_04', (.85, .72, .62), nor=1.0)
TIMBER = mat('timber', 'dark_wooden_planks', (.42, .30, .22), nor=1.0)
RUG = mat('rug', col=C + 'gen/rug.jpg', color=(.72, .64, .58), rough=.95, nortex=C + 'gen/rug_nor.png', nor=.5)
BLACK = mat('black_satin', color=(.012, .011, .010), rough=.42)
RUBBER = mat('rubber', color=(.014, .014, .014), rough=.78)
CONE = mat('cone_paper', color=(.060, .052, .044), rough=.85)
CLOTH = mat('grille_cloth', color=(.055, .042, .030), rough=.95, nortex=C + 'gen/cloth_nor.png', nor=.8)
ALU = mat('aluminium', color=(.78, .77, .75), rough=.28, metal=1)
FACE = mat('faceplate', color=(.66, .62, .55), rough=.38, metal=1)
CHROME = mat('chrome', color=(.86, .85, .83), rough=.12, metal=1)
BRASS = mat('brass_aged', color=(.55, .37, .17), rough=.34, metal=1)
STEEL_D = mat('steel_dark', color=(.05, .046, .042), rough=.42, metal=1)
PAPER = mat('paper', color=(.50, .43, .33), rough=.9)
SHADE = mat('lamp_shade', color=(.62, .47, .30), rough=.9, emit=(1, .47, .17), emit_strength=.62, two_sided=True)
BULB = mat('bulb', color=(1, .8, .5), rough=.5, emit=(1, .62, .28), emit_strength=22)
VU = mat('vu_face', color=(.1, .08, .05), rough=.5, emit_tex=C + 'gen/vu.png', emit_strength=.55)
LED = mat('pilot', color=(.1, .02, .01), rough=.4, emit=(1, .22, .06), emit_strength=4)
VINYL = mat('vinyl', col=C + 'gen/vinyl_col.png', roughtex=C + 'gen/vinyl_rough.png')
LABEL = mat('record_label', color=(.45, .25, .14), rough=.7)
CARD = mat('sleeve_card', color=(.33, .29, .24), rough=.8)
