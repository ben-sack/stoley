"""CPU only: fits both hands to a record and prints how well they touch it. Blender -b ... --python fit_check.py"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, time
bpy.ops.wm.read_factory_settings(use_empty=True)
import holds
for side in ('right', 'left'):
    t = time.time(); r = holds.fit(side); print('FIT', side, f'{time.time() - t:.1f}s', *(f'\n   {k}: {v}' for k, v in r['report'].items()))
