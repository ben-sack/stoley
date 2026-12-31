"""Where everything stands, and the two lights. The records and the turntable come from the live modules, at their own places; the room is built round them.

The listener sits at the desk and looks at +x, at the cloth panels; the window is at the left hand, the records behind the left shoulder."""
from .common import *
from . import gear as G, shell
from scene import zones

DESK_Y = .34                                                             # middle of the desk along the right wall
DESK_OUT = .45                                                           # its back edge, from the wall: air behind the loudspeakers, and the instrument nearer to the camera
CHAIR = (.72, .20, math.atan2(1.372, .358))                              # its foot under the eyes of the page's opening (cams.SEAT), turned to the television. It turns about this point
CASE_AT = (1.175, 1.665, math.radians(-7))
CRATE_AT = (.552, 1.60, math.radians(4))
BAG_AT = (-.03, 1.385, math.radians(-6))
SIGN = (1.62, 2.02, .92)                                                  # left end along the wall, height, width
CAMS = {'main': ((-.14, -1.80, 1.74), (.74, .94, 1.19), 51), 'phone': ((-.34, -2.05, 1.72), (1.42, .52, 1.14), 60)}
REAL = True                                                              # the desk, television, chair and case as real products (art/studio/desk), with web files of their own. False: the pieces before them
INSTRUMENT = (.33, -.690, 0)                                             # on the desk, in the desk's own frame

def desk_frame(): return on_wall('right', DESK_Y, 0, DESK_OUT)

def chair_at(heading=CHAIR[2]): return at(*CHAIR[:2], 0, heading + math.pi / 2)      # its foot on the floor, its front towards `heading`

def places():
    """Where the pieces stand that are exported on their own: export.py and proof.py use the same."""
    b = desk_frame() @ at(0, 0, G.BRIDGE[0]); return dict(chair=chair_at(), crt=at(*CASE_AT[:2], 0, CASE_AT[2]) @ at(.02, -.02, .562, math.radians(-16)), neon=on_wall('right', SIGN[0], SIGN[1]), monitor_l=b @ at(-.615, -.165, 0, math.radians(30)), monitor_r=b @ at(.615, -.165, 0, -math.radians(30)))

def instrument(finish):
    """The STOLEY-01 as ss-instrument made it (codex/ss-instrument efaa381), untouched."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stoley01')); import model; return model.build(finish, playing=4)

def cables():
    """Each runs from a socket to a socket: loudspeakers and rack to the tray, tray to the wall; turntable to preamplifier; preamplifier along the skirting to the rack; monitor to the rack."""
    D = desk_frame(); d = lambda x, y, z: tuple(D @ Vector((x, y, z))); B = G.BRIDGE[0]; k = lambda n, p, r=.0032, m=SOFT: None if REAL and n in ('speaker', 'display', 'mains', 'crt') else tube('cable_' + n, p, r, m, None, 6)
    if REAL: from .desk import place; place.cables(D, places()); place.tv_cable(places()['crt'], RIGHT)
    for s in (-1, 1): k('speaker', [d(s * .62, -.035, B + .10), d(s * .62, .035, B + .06), d(s * .60, .045, .72), d(s * .50, .010, .60), d(s * .40, -.12, .585)])
    k('display', [d(0, -.09, B + .16), d(.02, .03, B + .02), d(.02, .040, .74), d(.06, -.02, .62), d(.12, -.13, .585)]); k('mains', [d(-.45, -.14, .585), d(-.62, -.02, .52), d(-.66, .06, .30), d(-.70, .105, .24)], .0040)
    k('sign', [(RIGHT - .022, SIGN[0], SIGN[1] + .058), (RIGHT - .010, SIGN[0] + .035, SIGN[1] + .030), (RIGHT - .008, SIGN[0] + .11, SIGN[1] - .004), (RIGHT - .030, 1.80, SIGN[1])], .0028, WHITE); box('sign_box', (.045, .13, .085), (RIGHT - .0225, 1.84, SIGN[1]), CHAR, .004, 2, scale=None)
    boxes('socket', [((.016, .15, .085), (RIGHT - .008, DESK_Y + .70, .24)), ((.090, .016, .085), (.47, BACK - .008, .24))], WHITE, .003)
    T = OLD_CABINET[5]; k('deck', [(-.45, 1.885, T + .05), (-.40, 1.94, T + .02), (-.25, 1.95, T + .006), (-.10, 1.93, T + .008), (.03, 1.85, T + .04)], .0024); k('deck_mains', [(-.75, 1.885, T + .045), (-.78, 1.965, T + .02), (-.78, 1.975, T - .10), (-.70, 1.975, .20), (.10, 1.975, .115), (.45, 1.975, .20)], .0028)
    k('line', [(.12, 1.85, T + .04), (.17, 1.965, T + .02), (.20, 1.972, .50), (.26, 1.968, .16), (.40, 1.965, .018), (1.5, 1.960, .012), (2.42, 1.93, .012), (2.48, 1.70, .012), (2.49, 1.10, .015), (2.47, .75, .30), d(-.50, -.02, .60)], .0030)
    c = Matrix.Translation((CASE_AT[0], CASE_AT[1], 0)); k('crt', [tuple(c @ Vector(p)) for p in ((.08, .19, .80), (.10, .26, .74), (.16, .275, .50), (.24, .27, .05), (.60, .25, .010), (1.00, .10, .010), (1.25, -.20, .010), (1.31, -.45, .015))], .0036)

def things(night, wood, wall_m, finish, floor):
    shell.build(night, wall_m, floor); G.station(wood); D = desk_frame(); d = D @ at(0, 0, G.DESK[2]); b = D @ at(0, 0, G.BRIDGE[0]); at_ = places()
    placed(lambda: G.desk(wood), D)
    if REAL:
        from .desk import place
        with stream('desk'): place.desk(D, at_, night)
    else: placed(G.racks, D); [G.nearfield(at_[k]) for k in ('monitor_l', 'monitor_r')]; placed(G.display, b @ at(0, -.150)); placed(G.controller, d @ at(-.330, -.835)); placed(G.keyboard, d @ at(-.30, -.475)); placed(G.mug, d @ at(.115, -.425, 0, .6))
    placed(lambda: instrument(finish), d @ at(*INSTRUMENT[:2], 0, INSTRUMENT[2])); REAL or (placed(G.headphones, d @ at(.69, -.462, 0, math.radians(-28))), placed(G.notebook, d @ at(.725, -.695, 0, math.radians(-6)))); REAL or placed(lambda: G.desk_lamp(night), d @ at(-.80, -.40))
    placed(place.soft.chair if REAL else G.chair, chair_at() @ at(0, 0, .012)); placed(lambda: G.rug(1.75, 2.55), at(.42, -.02, .001, math.radians(1.5)))
    C_ = at(*CASE_AT[:2], 0, CASE_AT[2]); power = 2.7 if night else 2.2
    if REAL:
        with stream('television'): place.television(at_, C_, STILL, power)
        rng.getrandbits(32 * 32)                                          # as many as the old pieces drew: the records in the crate stay as they are
    else: placed(G.flight_case, C_); G.crt(at_['crt'], STILL, power)
    placed(lambda: G.crate(wood, 'back-to-the-funk', ('yesu', 'here-we-go-again', 'shake-that-thang', 'let-it-whip', 'forget-her', 'brrr', 'slave', 'lies-to-be-told')), at(*CRATE_AT[:2], 0, CRATE_AT[2])); placed(lambda: G.record_bag(('forget-her', 'twilight-zone')), at(*BAG_AT[:2], 0, BAG_AT[2], math.radians(-6)))
    for y, m in ((-.36, WOOL), (.28, WOOL), (.92, WOOL_R)): placed(lambda: G.acoustic(h=1.05, m=m), on_wall('right', y, 1.42))
    placed(lambda: G.neon(SIGN[2], 3.4 if night else .75, .50 if night else .10, not night), at_['neon']); placed(G.cable_hooks, on_wall('right', 1.56, 1.70))
    P = PUBLIC + 'site/press/stoley-'; placed(lambda: G.framed('pinnacle', P + 'pinnacle-bw.jpg', .90, .60, mount=0), on_wall('back', -.50, 2.045)); placed(lambda: G.picture_light(night), on_wall('back', -.50, 2.480)); cables()
STILL = PUBLIC + 'site/tv/brooklyn.webp', (.16, 0, 1, .84)                  # and the part of it that is shown, from the left and the top

def lights(night):
    W = shell.WIN; w, h = W['x1'] - W['x0'], W['z1'] - W['z0']; X, Z = (W['x0'] + W['x1']) / 2, (W['z0'] + W['z1']) / 2; out = (X, BACK + shell.THICK + .62, Z + .1)                    # far enough that no corner of the tilted lamp comes through the wall
    bg = bpy.data.worlds.new('w'); scene.world = bg; bg.use_nodes = True; bg.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    if night:
        panel('L_dusk', (w * 1.3, h * 1.2), out, 8, (.30, .45, 1), (X, 0, 1.2)); panel('L_display', (.60, .34), (RIGHT - .40, DESK_Y, 1.272 if REAL else 1.21), 2.6, (1, .84, .66), (0, DESK_Y, 1.0)); panel('L_room', (2.4, 2.4), (.2, -1.4, TOP - .22), 9.0, (1, .76, .56), (.2, -1.4, 0))      # what the other rooms' light gives through the open door
        panel('L_door', (.80, 1.90), (shell.DOOR[0], FRONT + .06, 1.05), 5.0, (1, .76, .54), (.9, .2, .1)); spot('L_deck', (-.6177, .66, 2.4366), (-.5875, 1.55, 1.02), DECK_SPOT, (1, .74, .50))
    else:
        panel('L_sky', (w * 1.5, h * 1.3), out, 225, (.86, .93, 1), (X - .3, 0, 1.0), True); panel('L_bounce', (3.2, 2.0), (-.2, FRONT + .15, 1.7), 78, (1, .97, .92), (0, 2, 1.2))
        sun(14.0)

DECK_SPOT = 60                                                           # watts; the live room's lamp over its deck has 210, from the same place, and the arms are made for its direction
def spot(name, loc, aim, power, color, angle=.52, blend=.95):
    l = bpy.data.lights.new(name, 'SPOT'); l.energy = power; l.color = color; l.spot_size = 2 * angle; l.spot_blend = blend; l.shadow_soft_size = .05; o = link(bpy.data.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o

def sun(energy, az=36, el=45):
    """Over the roofs opposite, from the right: its patch lies on rug and boards and keeps clear of the instrument."""
    s = bpy.data.lights.new('sun', 'SUN'); s.energy = energy; s.color = (1, .93, .82); s.angle = math.radians(1.2); o = link(bpy.data.objects.new('sun', s)); az, el = math.radians(az), math.radians(el); o.rotation_euler = Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), -math.sin(el))).to_track_quat('-Z', 'Y').to_euler()

def build(night=False, wall='plaster', wood='walnut', finish='alu', floor='wood'):
    for m in ('turntable', 'records'): zones.build_module(m)              # by the live modules, where they stand: hands and cameras are fitted to them
    fixed = set(bpy.data.objects)
    for o in bpy.data.objects:                                            # the site shows this second test record only when it is chosen
        if o.parent and o.parent.name == 'record_test-loop-b': o.hide_render = True
    with stream('studio'): things(night, TOP_WALNUT() if wood == 'walnut' else TOP_OAK(), WALL_PLASTER() if wall == 'plaster' else WALL_CONCRETE(), finish, floor)
    lights(night); bpy.context.view_layer.update(); return fixed
