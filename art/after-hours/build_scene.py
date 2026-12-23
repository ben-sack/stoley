"""After Hours: the whole scene, from the camera positions the site uses (Blender 5.x, metres, Z-up).

  Blender -b --factory-startup --python build_scene.py -- preview <cam,cam> <out.png,out.png> [samples] [width]
  Blender -b --factory-startup --python build_scene.py -- save

Modules live in scene/modules, zones in scene/zones.py. To look at one module on its own use preview.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene.kit import *
from scene import zones, cameras
zones.build(); cameras.build()

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if a and a[0] == 'preview':
        gpu('scene preview ' + a[1]); scene.cycles.samples = int(a[3]) if len(a) > 3 else 48
        W = int(a[4]) if len(a) > 4 else 960
        for c, o in zip(a[1].split(','), a[2].split(',')):
            scene.camera = bpy.data.objects['cam_' + c]; scene.render.resolution_x = W; scene.render.resolution_y = W * 10 // 16
            scene.render.filepath = os.path.abspath(o); bpy.ops.render.render(write_still=True)
    elif a and a[0] == 'save':
        os.makedirs(HERE + '/build', exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=HERE + '/build/after-hours.blend', compress=True)
