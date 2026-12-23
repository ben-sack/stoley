"""Grey-box views of a floor plan option inside the real, lit listening corner. For judging space, not finished objects.

  Blender -b --factory-startup --disable-autoexec --python massing.py -- <a|b|c> <out folder> [samples 20] [width 800]

Reads layout.json, written by plan.py. Builds the corner from its own modules and replaces the sketched space beyond it.
Takes the GPU lock. Writes nothing that the site uses."""
import json, os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.normpath(HERE_ + '/../../../art/after-hours'))
from scene.kit import *
from scene import zones, cameras
from scene.materials import *

a = sys.argv[sys.argv.index('--') + 1:]; key, out = a[0], os.path.abspath(a[1]); spp = int(a[2]) if len(a) > 2 else 20; W = int(a[3]) if len(a) > 3 else 800
L = json.load(open(HERE_ + '/layout.json'))[key]
zones.build(['corner']); cameras.build()
LEATHER = mat('m_leather', color=(.10, .045, .022), rough=.45); GREEN = mat('m_cloth', color=(.020, .13, .060), rough=.95); SCREEN = mat('m_screen', color=(.02, .02, .02), rough=.2, emit=(.55, .75, 1), emit_strength=2.2)
TUBE = mat('m_tube', color=(1, .8, .5), emit=(1, .72, .42), emit_strength=9); GLASS = [mat(f'm_glass_{i}', color=c, rough=.12) for i, c in enumerate(((.10, .035, .010), (.02, .035, .014), (.13, .075, .025)))]
BALLS = [mat(f'm_ball_{i}', color=c, rough=.1) for i, c in enumerate(((.75, .70, .60), (.70, .40, .02), (.35, .02, .02), (.02, .05, .30), (.01, .01, .01)))]

def bb(p): return min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)
def b(n, x0, y0, z0, x1, y1, z1, m, **k): return box(n, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, k.pop('bevel', .006), **k)
with stream('massing'):
    for r in L['areas']:
        x0, y0, x1, y1 = bb(r); y0 = 2.3 if y0 < 2.3 else y0
        b('m_floor', x0 - .2, y0, -.05, x1 + .2, y1 + .1, 0, FLOOR, bevel=0, scale=2.0); b('m_ceiling', x0 - .2, y0, H, x1 + .2, y1 + .1, H + .05, TIMBER, bevel=0, scale=2.0, grain='y')
        light('m_ambient', 'AREA', ((x0 + x1) / 2, (y0 + y1) / 2, 2.7), 14, 2.0)
    for s in L['solids']:
        x0, y0, x1, y1 = bb(s['poly']); i, z0, z1 = s['id'], s['z0'], s['z1']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if s['kind'] == 'wall':
            brick = i.startswith('far_wall') or i == 'brick_ext'; b(i, x0, y0, z0, x1, y1, z1, BRICK if brick else PLASTER, bevel=0, scale=1.15 if brick else 3.2, grain='z')
        elif i == 'pool_table':
            px0, py0, px1, py1 = bb(L['play']); b('m_pool', x0, y0, .45, x1, y1, .765, WALNUT_D)
            for q in ((x0, y0, px0, y1), (px1, y0, x1, y1), (px0, y0, px1, py0), (px0, py1, px1, y1)): b('m_rail', q[0], q[1], .76, q[2], q[3], z1, WALNUT)
            b('m_cloth_top', px0, py0, .755, px1, py1, .767, GREEN, bevel=0, scale=None)
            for sx in (x0 + .2, x1 - .2):
                for sy in (y0 + .2, y1 - .2): b('m_leg', sx - .08, sy - .08, 0, sx + .08, sy + .08, .46, WALNUT_D)
            for k in range(9):
                q = rng.uniform(px0 + .1, px1 - .1), rng.uniform(py0 + .1, py1 - .1), .796
                lathe('m_ball', [(.0286 * math.sin(math.pi * j / 12), -.0286 * math.cos(math.pi * j / 12)) for j in range(13)], q, BALLS[k % 5], 20)
        elif i == 'pool_lamp':
            b(i, x0, y0, z0 + .03, x1, y1, z1, STEEL_D); b('m_tube', x0 + .04, y0 + .04, z0 + .015, x1 - .04, y1 - .04, z0 + .029, TUBE, bevel=0, scale=None)
            for e in (-.5, .5): b('m_rod', cx + (e if x1 - x0 > 1 else 0) - .005, cy + (0 if x1 - x0 > 1 else e) - .005, z1, cx + (e if x1 - x0 > 1 else 0) + .005, cy + (0 if x1 - x0 > 1 else e) + .005, H, BLACK, bevel=0)
            for e in (-.5, 0, .5): light('m_pool_light', 'SPOT', (cx + (e if x1 - x0 > 1 else 0), cy + (0 if x1 - x0 > 1 else e), z0), 70, .08, WARM, (cx + (e if x1 - x0 > 1 else 0), cy + (0 if x1 - x0 > 1 else e), 0), 130, .7)
        elif i == 'sofa':
            back = 1 if key == 'a' else -1; b('m_seat', x0 + .16, y0 + .02, .10, x1 - .16, y1 - .02, .42, LEATHER, bevel=.04, seg=4)
            b('m_back', x0 + .1, y1 - .24 if back > 0 else y0, .12, x1 - .1, y1 if back > 0 else y0 + .24, z1, LEATHER, bevel=.05, seg=4)
            for q in ((x0, x0 + .18), (x1 - .18, x1)): b('m_arm', q[0], y0, .10, q[1], y1, .60, LEATHER, bevel=.05, seg=4)
        elif i == 'tv':
            b(i, x0, y0, z0 + .52, x1, y1, z1, WALNUT); c = L['screen']['c']; n = L['screen']['n'][1]
            b('m_tv_screen', c[0] - .19, c[1] - .004, c[2] - .15, c[0] + .19, c[1] + .004, c[2] + .15, SCREEN, bevel=0, scale=None); light('m_tv_glow', 'AREA', (c[0], c[1] + n * .05, c[2]), 6, .35, (.6, .78, 1), (c[0], c[1] + n, c[2]))
        elif 'bottles' in i or i == 'far_shelf':
            b(i, x0, y0, 1.60, x1, y1, 1.635, WALNUT); along = x1 - x0 > y1 - y0; n = int(max(x1 - x0, y1 - y0) / .17)
            for k in range(n):
                h = rng.uniform(.2, .30); rr = rng.uniform(.03, .042); t = .1 + k * .17
                lathe('m_bottle', [(0, 0), (rr, 0), (rr, h * .62), (rr * .35, h * .78), (rr * .35, h), (0, h)], (x0 + t, cy, 1.636) if along else (cx, y0 + t, 1.636), GLASS[k % 3], 16)
            light('m_shelf_light', 'AREA', (cx, y0 - .25, 2.4) if along else (x0 - .25, cy, 2.4), 9, .5, WARM, (cx, cy, 1.4))
        elif i.startswith('stool'):
            lathe(i, [(0, 0), (.17, 0), (.17, .02), (.02, .04), (.02, .68), (.17, .69), (.18, .75), (0, .76)], (cx, cy, 0), LEATHER, 24)
        elif i == 'counter':
            b(i, x0 + .04, y0 + .04, 0, x1 - .04, y1 - .04, z1 - .05, WALNUT_D, grain='z'); b('m_counter_top', x0, y0, z1 - .05, x1, y1, z1, WALNUT)
            along = x1 - x0 > y1 - y0
            for e in (-.7, .7): light('m_bar_light', 'SPOT', (cx + (e if along else 0), cy + (0 if along else e), 2.2), 60, .04, WARM, (cx + (e if along else 0), cy + (0 if along else e), 0), 100, .6)
        else: b(i, x0, y0, z0, x1, y1, z1, WALNUT)
    s = next(s for s in L['solids'] if s['id'] == 'sofa'); x0, y0, x1, y1 = bb(s['poly']); light('m_lounge', 'POINT', (x0 + .1, (y0 + y1) / 2, 1.5), 22, .08)

def add_cam(n, p, t, fov):
    c = bpy.data.cameras.new(n); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); c.clip_start = .02; o = link(bpy.data.objects.new('cam_' + n, c)); o.location = p
    o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
add_cam('threshold', (2.35, 1.35, 1.5), (1.75, 6.0, .95), 52)
w = bpy.data.worlds.new('w') if not scene.world else scene.world; scene.world = w
gpu('floor plan massing ' + key); scene.cycles.samples = spp; os.makedirs(out, exist_ok=True)
for v in ('arrival', 'threshold'):
    scene.camera = bpy.data.objects['cam_' + v]; scene.render.resolution_x, scene.render.resolution_y = W, W * 10 // 16
    scene.render.image_settings.file_format = 'JPEG'; scene.render.image_settings.quality = 88
    scene.render.filepath = f'{out}/massing-{key}-{v}.jpg'; bpy.ops.render.render(write_still=True)
