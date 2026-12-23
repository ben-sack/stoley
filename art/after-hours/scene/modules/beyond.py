"""The sketched space seen through the opening: bench, bottles, one pendant. Placeholder until the floor plan is approved."""
from ..kit import *
from ..materials import *
from .room_shell import through

GROUP = 'beyond'
KEEP = {'floor_far': (0, 0, 1), 'far_wall': (0, -1, 0), 'far_left': (1, 0, 0), 'far_ceiling': (0, 0, -1), 'far_right_wall': (-1, 0, 0)}
PREVIEW = dict(hide=('far_left', 'far_ceiling', 'far_right_wall'), angle=(-18, 14))

def shell():
    box('far_wall', (7.4, .2, H), (1.1, 6.0, H / 2), BRICK, 0, scale=1.15, grain='z')
    box('far_left', (.2, 3.8, H), (.0, 4.1, H / 2), PLASTER, 0, scale=3.2, grain='z')

def bench():
    box('far_counter', (2.6, .55, 1.02), (2.55, 5.2, .51), WALNUT_D, .01, grain='z')
    box('far_counter_top', (2.72, .64, .05), (2.55, 5.18, 1.045), WALNUT, .008)
    box('far_shelf', (2.4, .22, .035), (2.55, 5.78, 1.62), WALNUT, .004)
    for i in range(13):
        h = rng.uniform(.2, .31); r = rng.uniform(.03, .042)
        lathe(f'far_bottle_{i}', [(0, 0), (r, 0), (r, h * .62), (r * .35, h * .78), (r * .35, h), (0, h)], (1.5 + i * .17 + rng.uniform(-.03, .03), 5.78, 1.638),
              mat(f'glass_{i % 3}', color=[(.10, .035, .010), (.02, .035, .014), (.13, .075, .025)][i % 3], rough=.12), 16)

def pendant(name, x, y, z):
    lathe(name + '_shade', [(.022, .15), (.045, .145), (.06, .10), (.17, .02), (.175, 0), (.168, .004), (.055, .092), (.02, .13)], (x, y, z), STEEL_D, 40)
    lathe(name + '_bulb', [(0, -.005), (.02, .0), (.028, .025), (.02, .05), (0, .07)], (x, y, z), BULB, 16)
    lathe(name + '_cord', [(.003, .14), (.003, H - z)], (x, y, z), RUBBER, 6)

def build():
    box('floor_far', (7.4, 3.8, .05), (1.1, 4.2, -.025), FLOOR, 0, scale=2.0, grain='x', offs=(0, 4.05 / 2))
    with stream(44): shell()
    through(far=True)
    with stream(60): bench()
    pendant('pendant_far', 2.25, 4.35, 1.92)
    light('L_far', 'SPOT', (2.25, 4.35, 1.94), 300, .03, WARM, (2.25, 4.35, 0), 140, .5)
    light('L_bar', 'POINT', (2.9, 5.45, 1.50), 30, .1)
