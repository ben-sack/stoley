"""The back room of floor plan A, 7.7 x 6.7 m: its shell, beams, skirting and the pendant over the lounge. pool.py puts the table in it.

Positions: docs/after-hours/plans/layout.json, option "a". The sofa (sofa.py) stands at x -2.95 to -0.95, y 4.728 to 5.672, up to 0.934 high.
The floor between it and the television stays free: that is where the television is watched from."""
from ..kit import *
from ..materials import *
from .room_shell import FAR as Y1, WALL_END, through

GROUP = 'beyond'
KEEP = {'far_floor_': (0, 0, 1), 'far_ceiling_': (0, 0, -1), 'far_wall': (0, -1, 0), 'far_left': (1, 0, 0),
        'far_right_wall': (-1, 0, 0), 'far_near_wall': (0, 1, 0)}
PREVIEW = dict(hide=('far_left', 'far_ceiling', 'far_right_wall', 'far_beam'), angle=(-18, 14))

X0, X1, Y0 = -3.2, 4.5, 2.22         # inside faces; Y1, the far wall, comes with the ceiling

def shell():
    # the wall behind the corner is the corner's; this is only its far side, which nothing else shows
    box('far_near_wall', (WALL_END - X0 + .1, .02, H), ((WALL_END + X0 - .1) / 2, Y0 - .01, H / 2), BRICK, 0, scale=1.15, grain='z')
    box('far_wall', (X1 - X0 + .4, .2, H), ((X0 + X1) / 2, Y1 + .1, H / 2), BRICK, 0, scale=1.15, grain='z')
    box('far_left', (.2, Y1 - Y0 + .2, H), (X0 - .1, (Y0 + Y1) / 2, H / 2), PLASTER, 0, scale=3.2, grain='z')

def floor():
    # boards run on from the corner's floor, whose centre is x 1.1, y .15. The second piece is the strip along the brick
    for n, (x0, x1, y0, y1) in enumerate(((X0 - .1, X1 + .1, ZONE_Y, Y1 + .1), (X0 - .1, WALL_END, Y0 - .1, ZONE_Y))):
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        box(f'far_floor_{n}', (x1 - x0, y1 - y0, .05), (x, y, -.025), FLOOR, 0, scale=2.0, grain='x', offs=((y - .15) / 2, (x - 1.1) / 2))

def beams():
    # same section as the corner's. Placed clear of the pool lamp's cords
    for i, y in enumerate((3.04, 4.36, 5.785, 7.10, 8.36)): box(f'far_beam_{i}', (X1 - X0, .14, .17), ((X0 + X1) / 2, y, H - .085), TIMBER, .008, scale=2.0, grain='y')

def skirting():
    m, t, h = WALNUT_D, .022, .12; mid = (Y0 + Y1) / 2; lx, ly = X1 - X0, Y1 - Y0
    box('far_skirt_near', (WALL_END - X0, t, h), ((WALL_END + X0) / 2, Y0 + t / 2, h / 2), m, .004)
    box('far_skirt_far', (lx, t, h), ((X0 + X1) / 2, Y1 - t / 2, h / 2), m, .004)
    box('far_skirt_left', (t, ly - .1, h), (X0 + t / 2, mid + .05, h / 2), m, .004, grain='y')
    box('far_skirt_right', (t, Y1 - ZONE_Y, h), (X1 - t / 2, (Y1 + ZONE_Y) / 2, h / 2), m, .004, grain='y')     # goes on from the listening room's

def pendant(name, x, y, z, power, angle=140):
    """Dark metal shade on a cord, with its light. bar.py uses it too."""
    lathe(name + '_shade', [(.022, .15), (.045, .145), (.06, .10), (.17, .02), (.175, 0), (.168, .004), (.055, .092), (.02, .13)], (x, y, z), STEEL_D, 40)
    lathe(name + '_bulb', [(0, -.005), (.02, .0), (.028, .025), (.02, .05), (0, .07)], (x, y, z), BULB, 16)
    lathe(name + '_cord', [(.003, .14), (.003, H - z)], (x, y, z), RUBBER, 6)
    light('L_' + name, 'SPOT', (x, y, z + .02), power, .03, WARM, (x, y, 0), angle, .5)

def tv_spot():
    """A ceiling spot like the two over the records, on the front of the television: the dials have to be readable with the set off."""
    p = Vector((-1.05, 4.36, 2.50)); at = Vector((-2.09, 2.65, .62)); d = (at - p).normalized()
    lathe('spot_tv_can', [(.0, -.07), (.028, -.07), (.032, -.06), (.034, .06), (.030, .06), (.028, .02), (0, .02)], p, STEEL_D, 32, rot=d.to_track_quat('Z', 'Y').to_euler())
    lathe('spot_tv_stem', [(.006, 0), (.006, .13)], p, STEEL_D, 10)
    light('L_spot_tv', 'SPOT', p + d * .075, 260, .022, (1, .74, .50), at, 34, .8)

def ceiling_fill():
    """Bake only, and it is not a lamp anybody could point to: light scattered back up from floor and table, so that beams and boards do not
    merge into one black slab above the opening."""
    l = bpy.data.lights.new('L_far_fill', 'AREA'); l.energy = 60; l.size = 5; l.color = (1, .72, .48)
    link(bpy.data.objects.new('L_far_fill', l)).location = (1.2, 5.4, 2.05); bpy.data.objects['L_far_fill'].rotation_euler = (math.pi, 0, 0)

def sofa_fill():
    """Bake only, like ceiling_fill: what comes back from the bar's front onto the rear of the sofa. Leather and seams should just be seen, darker
    than the front. NOT JUDGED YET: the wall and games zones bring lamps of their own, so set the strength when they are in."""
    l = bpy.data.lights.new('L_sofa_fill', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = 1.8, .4, 5, (1, .72, .48)
    o = link(bpy.data.objects.new('L_sofa_fill', l)); o.location = (-1.95, 6.55, 1.0); o.rotation_euler = (Vector((-1.95, 5.67, .5)) - o.location).to_track_quat('-Z', 'Y').to_euler()

def build():
    floor(); shell(); through(far=True); beams(); skirting()
    pendant('pendant_lounge', -1.95, 3.90, 1.75, 420, 156)     # wide enough for the top of the sofa's back
    tv_spot(); ceiling_fill(); sofa_fill()
