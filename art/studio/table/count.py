"""Triangles of each piece as built for the stills.   Blender -b --factory-startup --python count.py"""
import os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.common import *
from studio import room
from studio.table import console
room.build(True); print('LEDGE', [(o.name, [m.name for m in o.data.materials]) for o in bpy.data.objects if o.name.startswith('ledge')]); tri = lambda o: sum(len(p.vertices) - 2 for p in (o.data if o.type == 'MESH' else bpy.data.meshes.new_from_object(o)).polygons); print('OLD bench and deck', sum(tri(o) for o in bpy.data.objects if o.type in ('MESH', 'CURVE') and (o.name.startswith(('rs_', 'pre_', 'cable_deck', 'cable_line')) or o in bpy.data.objects['turntable'].children_recursive)))
console.build('oak'); T = {}
for o in bpy.data.objects:
    if o.type not in ('MESH', 'CURVE'): continue
    r = o
    while r.parent: r = r.parent
    n = r.name if r.name in ('djm', 'cdj1', 'cdj2', 'tt2', 'turntable', 'speaker') else o.name.split('_')[0] if o.name.startswith(('dj_', 'lp_', 'plant_', 'dish')) else 'cables' if o.name.startswith(('cable_deck', 'cable_line', 'cable_speaker_line')) else None
    if n: k = 'print' if 'print' in o.name or o.name.endswith(('_lights', '_wave', '_overview', '_readout', '_display', '_dots', '_jogdisplay')) else 'form'; T.setdefault(n, {'print': 0, 'form': 0})[k] += tri(o)
for n, t in T.items(): print('PIECE %-10s form %7d  print %7d' % (n, t['form'], t['print']))
