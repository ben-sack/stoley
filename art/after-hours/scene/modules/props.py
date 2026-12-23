"""Side table with its book and tumbler, the plant, and the framed wordmark."""
from ..kit import *
from ..materials import *

GROUP = {'logo_frame': 'hifi', '': 'props'}

def side_table():
    SX, SY = .62, .10
    gltf('side_table_tall_01', (SX, SY, .010), .3, .72)
    TZ = .010 + .761 * .72
    box('book_a', (.15, .215, .022), (SX - .015, SY + .02, TZ + .011), mat('book_ox', color=(.13, .032, .024), rough=.6), .002, rot=(0, 0, .35), scale=None)
    box('book_a_pages', (.144, .211, .017), (SX - .0165, SY + .0195, TZ + .011), PAPER, 0, rot=(0, 0, .35), scale=None)
    # tumbler
    lathe('tumbler', [(0, .001), (.034, 0), (.037, .004), (.040, .088), (.0385, .0885), (.0355, .012), (0, .010)], (SX, SY + .01, TZ + .0225), mat('tumbler_glass', color=(.085, .040, .014), rough=.05), 40)
    lathe('whisky', [(0, .0105), (.0352, .0125), (.0370, .036), (0, .036)], (SX, SY + .01, TZ + .0225), mat('whisky', color=(.42, .13, .02), rough=.08), 40)

# wordmark: existing repository PNG in a small frame on the plaster wall
def logo_frame():
    r = empty('logo_frame', (-2.392, .10, 1.52), math.radians(90))
    W, H_ = .62, .42
    for s in (-1, 1):
        box('fr_v', (.020, .024, H_), (s * (W / 2 - .01), -.012, 0), BLACK, .002, parent=r, scale=None)
        box('fr_h', (W, .024, .020), (0, -.012, s * (H_ / 2 - .01)), BLACK, .002, parent=r, scale=None)
    box('fr_mat', (W - .03, .006, H_ - .03), (0, -.004, 0), mat('mat_board', color=(.62, .55, .44), rough=.92), 0, parent=r, scale=None)
    m = bpy.data.materials.new('logo_print'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(PUBLIC + 'logo.png')
    nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .9
    o = bpy.data.objects.new('logo_print', quad('logo_print', .20, .20 * .468, m)); o.location = (0, -.0078, 0); link(o, r)

def build():
    side_table()
    for o in gltf('potted_plant_02', (-2.08, .92, 0), math.radians(70), 1.05):
        if 'dirt' in o.name: o.modifiers.new('d', 'DECIMATE').ratio = .08
    logo_frame()
