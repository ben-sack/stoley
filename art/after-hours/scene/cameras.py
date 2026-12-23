"""Authored viewpoints. The runtime reads them from lib/after-hours/zones/corner.json."""
from .kit import *

CAMS = {   # position, target, vertical fov
    'arrival': ((.42, -2.85, 1.50), (-.06, 1.60, .95), 38),
    'cabinet': ((-.50, .40, 1.40), (-.50, 1.86, 1.06), 43),
    'turntable': ((-.36, 1.16, 1.13), (-.585, 1.70, .83), 32),
    'seat': ((1.05, -.10, 1.16), (-.55, 1.80, .98), 46),
}
def build():
    for n, (p, t, fov) in CAMS.items():
        c = bpy.data.cameras.new('cam_' + n); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); c.clip_start = .02
        o = bpy.data.objects.new('cam_' + n, c); o.location = p
        o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); link(o)
