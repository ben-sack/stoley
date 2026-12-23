"""Every light source in the corner with its fixture: table lamp, floor lamp, wall sconce, two ceiling spots."""
from ..kit import *
from ..materials import *
import tempfile
import numpy as np

GROUP = {'table_lamp': 'hifi', 'floor_lamp': 'props', 'src_industrial_wall_sconce': 'props', 'spot_': 'shell'}

# ------------------------------------------------------------------ linen shades
TMP = tempfile.TemporaryDirectory(prefix='ah_lamps_')   # painted textures go through files so that mat() can load them; the export embeds them
GLOW = 1.25                               # light from the cloth level with the bulb. The bulb lights the room; this is under 1% of its output
TILES = 4                                 # texture repeats around a shade
HEM = .009                                # the tape that binds the top and bottom edges

def linen(px, threads):
    """Plain weave that repeats at its edges. Returns surface height, how much light comes through, and yarn colour, all around 1 on average."""
    r = np.random.default_rng(5); y, x = np.mgrid[0:px, 0:px] / px * threads
    f = np.fft.rfftfreq(px, 1 / px)
    def yarn(along, across):
        """One set of parallel threads: each has its own thickness, and thicker slubs along its length."""
        i = across.astype(int) % threads; at = (along / threads * px).astype(int) % px
        slub = np.fft.irfft(np.fft.rfft(r.normal(0, 1, (threads, px)), axis=1) * np.exp(-(f / 14) ** 2), px, axis=1); slub /= slub.std()
        w = np.clip(1 + r.normal(0, .10, (threads, 1)) + .15 * slub + .22 * np.clip(slub - 1.5, 0, 2), .55, 1.7)[i, at]
        body = np.sqrt(np.clip(1 - ((across % 1 - .5) * 2 / np.minimum(w, 1.15)) ** 2, 0, 1))
        over = np.cos(np.pi * (along - .5)) * np.where(i % 2, -1, 1)          # above, then below, each crossing thread
        return body * w, body * w * .5 + over * .35, w
    (a, ha, wa), (b, hb, wb) = yarn(y, x), yarn(x, y)
    through = np.exp(-1.0 * (a + b)); top = np.where(ha > hb, wa, wb)
    return np.maximum(ha, hb), through / through.mean(), 1 + .5 * (top - top.mean())

def save(name, a, data=False):
    """Linear 0..1 pixels, first row at the bottom, to a PNG that mat() can load."""
    a = np.clip(a, 0, 1)
    if not data: a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h); i.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel())
    p = i.filepath_raw = f'{TMP.name}/{name}.png'; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
    return p

def shade(name, r0, z0, r1, z1, bulb, pitch, px, parent, relief=True):
    """Fabric cone from (r0, z0) up to (r1, z1), lit by a bulb at height `bulb`. Its light is painted into the emission: brightest level with
    the bulb, falling off as the wall gets further away, dark at the double-thickness hems."""
    L = math.hypot(r0 - r1, z1 - z0); v = (np.arange(px) + .5) / px; R = r0 + (r1 - r0) * v; dz = z0 + (z1 - z0) * v - bulb
    height, through, yarn = linen(px, 2 * round(L / pitch / 2))
    e = R / (R * R + dz * dz) ** 1.5; e = .05 + .95 * (e / e.max()) ** 1.7    # direct light on the wall, plus what bounces around inside
    hem = np.clip((np.minimum(v, 1 - v) * L - HEM) / .0012 + .5, 0, 1); e *= .34 + .66 * hem
    heat = np.clip(e, 0, 1)[:, None] ** np.array((0, .24, .60))               # thinner light is redder
    lum = (e[:, None] * heat)[:, None, :] * (.45 + .55 * through[..., None]) * np.array((1, .51, .19)) * GLOW
    k = float(np.percentile(lum, 99.9)); gx, gy = (np.roll(height, -1, i) - np.roll(height, 1, i) for i in (1, 0))
    n = np.dstack([-gx * .5, -gy * .5, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    m = mat(name + '_linen', color=(.60, .44, .27), rough=.95, col=save(name + '_col', np.repeat(np.clip(.80 * yarn, 0, 1)[..., None], 3, 2)),
            nortex=save(name + '_nor', n * .5 + .5, True) if relief else None, nor=.7, emit=(1, 1, 1), emit_tex=save(name + '_glow', lum / k), emit_strength=k)
    # one closed skin, 1.2 mm thick, with a slightly proud, rounded hem at each end
    t, h = .0012, .0009; s = HEM / L; at = lambda v, d: (r0 + (r1 - r0) * v + d * (z1 - z0) / L, z0 + (z1 - z0) * v + d * (r0 - r1) / L)
    outer = [(0, 0), (.0008 / L, h), (s - .0008 / L, h), (s, 0), (.25, 0), (.5, 0), (.75, 0), (1 - s, 0), (1 - s + .0008 / L, h), (1 - .0008 / L, h), (1, 0)]
    prof = outer + [(1, -t), (0, -t), (0, 0)]
    ob = lathe(name + '_shade', [at(*q) for q in prof], (0, 0, 0), m, 72, parent=parent, smooth=50)
    uv = ob.data.uv_layers['UVMap'].data
    for p in ob.data.polygons:
        a0 = math.atan2(p.center.y, p.center.x)
        for l in p.loop_indices:
            co = ob.data.vertices[ob.data.loops[l].vertex_index].co; a = math.atan2(co.y, co.x)
            a += 2 * math.pi * round((a0 - a) / (2 * math.pi)); uv[l].uv = (a / (2 * math.pi) * TILES, min(max((co.z - z0) / (z1 - z0), .002), .998))

def fitter(name, z, r, z1, r1, parent):
    """Wire carrier: a ring on the lamp holder and three arms out to the shade."""
    lathe(name + '_ring', [(r, z - .0012), (r + .0014, z), (r, z + .0012), (r - .0014, z), (r, z - .0012)], (0, 0, 0), BRASS, 24, parent=parent)
    for k in range(3):
        c, s = math.cos(k * 2.0944 + .5), math.sin(k * 2.0944 + .5); tube(name + '_arm', [(c * r, s * r, z), (c * r * 2.2, s * r * 2.2, z), (c * r1 * .9, s * r1 * .9, z1), (c * r1, s * r1, z1)], .0011, BRASS, parent, 4)

def table_lamp(x, y, z):
    r = empty('table_lamp', (x, y, z))
    lathe('lamp_base', [(0, 0), (.062, 0), (.064, .004), (.060, .010), (.026, .017), (.014, .030), (.012, .05), (.022, .075), (.034, .105), (.036, .13), (.026, .158), (.012, .178), (.009, .20), (.009, .30), (0, .30)], (0, 0, 0), BRASS, 56, parent=r)
    shade('table', .128, .235, .082, .405, .325, .0015, 512, r); fitter('lamp_fitter', .299, .0105, .385, .0862, r)
    lathe('lamp_bulb', [(0, .30), (.012, .302), (.022, .33), (.016, .355), (0, .362)], (0, 0, 0), BULB, 20, parent=r)
    light('L_table', 'POINT', (x, y, z + .325), 34, .028)

def floor_lamp(x, y):
    r = empty('floor_lamp', (x, y, 0))
    lathe('fl_base', [(0, 0), (.135, 0), (.137, .006), (.13, .014), (.03, .024), (.013, .04), (.011, .06), (.011, 1.36), (0, 1.36)], (0, 0, 0), BRASS, 56, parent=r)
    shade('floor', .215, 1.27, .150, 1.55, 1.40, .0017, 512, r, relief=False); fitter('fl_fitter', 1.358, .0125, 1.52, .1558, r)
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
