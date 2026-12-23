"""The bar of floor plan A in the simple style of the first sketch: counter, back counter, two shelves of bottles, two pendants.
A placeholder. The camera never goes there, and it is not a destination in the zone menu until it is modelled properly."""
from ..kit import *
from ..materials import *
from .beyond import pendant

GROUP = 'bar'
PREVIEW = dict(angle=(-18, 14))

def bottles(name, x0, x1, y, z):
    n = int((x1 - x0) / .17)
    for i in range(n):
        h = rng.uniform(.2, .31); r = rng.uniform(.03, .042)
        lathe(f'{name}_{i}', [(0, 0), (r, 0), (r, h * .62), (r * .35, h * .78), (r * .35, h), (0, h)], (x0 + .085 + i * .17 + rng.uniform(-.03, .03), y, z), mat(f'glass_{i % 3}', color=[(.10, .035, .010), (.02, .035, .014), (.13, .075, .025)][i % 3], rough=.12), 16)

def shelf(name, x0, x1):
    box(name, (x1 - x0, .22, .035), ((x0 + x1) / 2, 8.785, 1.62), WALNUT, .004)
    with stream(name): bottles(name + '_bottle', x0 + .05, x1 - .05, 8.785, 1.638)

def build():
    box('counter', (2.42, .47, 1.02), (-1.99, 7.375, .51), WALNUT_D, .01, grain='z')
    box('counter_top', (2.50, .59, .05), (-1.95, 7.355, 1.045), WALNUT, .008)
    box('back_bar', (2.50, .33, .95), (-1.95, 8.735, .475), WALNUT_D, .006, grain='z')
    shelf('back_shelf', -3.0, -.9); shelf('far_shelf', 1.9, 4.1)
    for i, x in enumerate((-2.55, -1.35)): pendant(f'pendant_bar_{i}', x, 7.375, 1.88, 110, 120)
    light('L_shelf', 'POINT', (3.0, 8.40, 1.50), 14, .1); light('L_back_shelf', 'POINT', (-1.95, 8.40, 1.50), 14, .1)
    # a strip under the lip of the counter, washing its front: without it the bar is a black box on the way to the television. Bake only
    l = bpy.data.lights.new('L_bar_strip', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 2.3, .03; l.energy = 26; l.color = WARM
    o = link(bpy.data.objects.new('L_bar_strip', l)); o.location = (-1.97, 7.085, 1.012); o.rotation_euler = (math.radians(-24), 0, 0)
