"""OpenImageDenoise for finished lightmaps. Cycles' own denoising switch does nothing for bakes, so this runs the image through the compositor.
CPU only. Call it last: it leaves the scene on another render engine."""
from .kit import *
import numpy as np

def denoise(a, tmp):
    """Linear RGB, any size, first row on top. `tmp` is a path without extension for the two files in between."""
    h, w = a.shape[:2]; im = bpy.data.images.new('dn', w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel()); im.update()
    im.filepath_raw = tmp + '_in.exr'; im.file_format = 'OPEN_EXR'; im.save(); bpy.data.images.remove(im)
    i = bpy.data.images.load(tmp + '_in.exr', check_existing=False); i.colorspace_settings.name = 'Non-Color'
    g = bpy.data.node_groups.new('dn', 'CompositorNodeTree'); scene.compositing_node_group = g; g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    n, d, o = (g.nodes.new(t) for t in ('CompositorNodeImage', 'CompositorNodeDenoise', 'NodeGroupOutput')); n.image = i
    g.links.new(n.outputs[0], d.inputs[0]); g.links.new(d.outputs[0], o.inputs[0])
    if not scene.camera or scene.camera.name not in bpy.data.objects: scene.camera = link(bpy.data.objects.new('dn', bpy.data.cameras.new('dn')))
    r = scene.render; r.engine = 'BLENDER_WORKBENCH'; r.use_compositing = True; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    scene.view_settings.view_transform = 'Raw'; s = r.image_settings; s.file_format = 'OPEN_EXR'; s.color_depth = '32'; s.color_mode = 'RGB'
    r.filepath = tmp + '_out.exr'; bpy.ops.render.render(write_still=True)
    q = bpy.data.images.load(tmp + '_out.exr', check_existing=False); q.colorspace_settings.name = 'Non-Color'
    b = np.empty(w * h * 4, np.float32); q.pixels.foreach_get(b); bpy.data.images.remove(q); bpy.data.images.remove(i); bpy.data.node_groups.remove(g)
    return b.reshape(h, w, 4)[..., :3]
