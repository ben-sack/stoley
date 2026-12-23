"""Every light source in the corner with its fixture: table lamp, floor lamp, wall sconce, two ceiling spots."""
from ..kit import *
from ..materials import *

GROUP = {'table_lamp': 'hifi', 'floor_lamp': 'props', 'src_industrial_wall_sconce': 'props', 'spot_': 'shell'}

def table_lamp(x, y, z):
    r = empty('table_lamp', (x, y, z))
    lathe('lamp_base', [(0, 0), (.062, 0), (.064, .004), (.060, .010), (.026, .017), (.014, .030), (.012, .05), (.022, .075), (.034, .105), (.036, .13), (.026, .158), (.012, .178), (.009, .20), (.009, .30), (0, .30)], (0, 0, 0), BRASS, 56, parent=r)
    lathe('lamp_shade', [(.128, .235), (.082, .405)], (0, 0, 0), SHADE, 64, parent=r)
    for R, z_ in ((.1285, .236), (.0825, .404)): lathe('lamp_trim', [(R, -.002), (R + .0012, 0), (R, .002)], (0, 0, z_), BRASS, 64, parent=r)
    lathe('lamp_bulb', [(0, .30), (.012, .302), (.022, .33), (.016, .355), (0, .362)], (0, 0, 0), BULB, 20, parent=r)
    light('L_table', 'POINT', (x, y, z + .325), 34, .028)

def floor_lamp(x, y):
    r = empty('floor_lamp', (x, y, 0))
    lathe('fl_base', [(0, 0), (.135, 0), (.137, .006), (.13, .014), (.03, .024), (.013, .04), (.011, .06), (.011, 1.36), (0, 1.36)], (0, 0, 0), BRASS, 56, parent=r)
    lathe('fl_shade', [(.215, 1.27), (.150, 1.55)], (0, 0, 0), SHADE, 72, parent=r)
    for R, z_ in ((.2155, 1.271), (.1505, 1.549)): lathe('fl_trim', [(R, -.003), (R + .0015, 0), (R, .003)], (0, 0, z_), BRASS, 72, parent=r)
    lathe('fl_bulb', [(0, 1.36), (.014, 1.362), (.028, 1.40), (.02, 1.435), (0, 1.445)], (0, 0, 0), BULB, 20, parent=r)
    light('L_floor', 'POINT', (x, y, 1.40), 80, .035)

# ceiling spot fixture that motivates the light on deck and sleeves
def track_spot(name, x, target, power, angle):
    p = Vector((x, .62, 2.50)); d = (Vector(target) - p).normalized()
    lathe(name + '_can', [(.0, -.07), (.028, -.07), (.032, -.06), (.034, .06), (.030, .06), (.028, .02), (0, .02)], p, STEEL_D, 32, rot=d.to_track_quat('Z', 'Y').to_euler())
    lathe(name + '_stem', [(.006, 0), (.006, .14)], p, STEEL_D, 10)
    light('L_' + name, 'SPOT', p + d * .075, power, .022, (1, .74, .50), target, angle, .9)

def build():
    table_lamp(-1.14, 1.72, CT)
    floor_lamp(1.60, 1.38)
    track_spot('spot_deck', -.62, (-.56, 1.68, .82), 210, 44)
    track_spot('spot_ledge', .12, (-.42, 1.95, 1.34), 130, 60)
    gltf('industrial_wall_sconce', (-2.40, 1.30, 1.62), math.radians(90), 1.0)
    light('L_sconce', 'SPOT', (-2.215, 1.30, 1.585), 46, .03, WARM, (-2.24, 1.30, 0), 130, .7)
