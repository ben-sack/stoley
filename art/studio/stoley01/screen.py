"""The picture on the display: white on black, 3 to 1. The material gives it the amber colour, in the export as at runtime."""
from parts import *
import model

DIM = .35 / 3.2                                                                    # a step mark that is not sounding, against a lit one
_S = {}
def _setup(w):
    s = bpy.data.scenes.new('screen'); s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 24; s.cycles.use_denoising = False; s.cycles.max_bounces = 0
    r = s.render; r.resolution_x, r.resolution_y = w, w // 3; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.world = bpy.data.worlds.new('black'); s.world.color = (0, 0, 0)
    s.world.use_nodes = True; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    c = bpy.data.cameras.new('screen'); c.type = 'ORTHO'; c.ortho_scale = model.SCREEN[0] * MM; c.clip_start = .001; o = bpy.data.objects.new('screen_cam', c); o.location = (0, 0, .1); s.collection.objects.link(o); s.camera = o
    for k, v in (('amber', 1), ('dim', DIM)):
        m = _S[k] = bpy.data.materials.new('screen_' + k); m.use_nodes = True; nt = m.node_tree; e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (v, v, v, 1); nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
    _S['scene'] = s

def draw(path, tempo=128, swing=54, step=0, w=768):
    """step: which of the 16 marks is lit, None for none. Runs on the processor, so it needs no turn on the graphics card."""
    if not _S or not _S['scene'].camera: _setup(w)                                  # also after a script has emptied the file
    s = _S['scene']; me = model.readout(_S, f'{tempo:.1f}', f'{swing:.0f}', step); o = bpy.data.objects.new('readout', me); s.collection.objects.link(o)
    s.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True, scene=s.name); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return os.path.abspath(path)
