"""Turntable: plinth, platter and tonearm. The record on the platter is in records.py."""
from ..kit import *
from ..materials import *

GROUP = 'hifi'
PIVOTS = ('tt_platter', 'tt_tonearm')                 # each turns on its own origin
HIDE_IN_BAKE = ('tt_tonearm',)                        # it moves, so it must not leave a shadow in the lightmap
TX, TY = -.60, 1.70
SPINDLE = (-.055, .0)                                 # relative to the turntable root

def turntable():
    r = empty('turntable', (TX, TY, CT)); S = SPINDLE
    box('tt_plinth', (.47, .37, .072), (0, 0, .056), WALNUT, .005, 3, parent=r)
    box('tt_plinth_band', (.462, .362, .010), (0, 0, .017), BLACK, .002, parent=r)
    box('tt_deck', (.446, .346, .006), (0, 0, .0945), STEEL_D, .0022, parent=r)
    for x in (-.19, .19):
        for y in (-.145, .145): lathe('tt_foot', [(0, 0), (.021, 0), (.023, .004), (.021, .013), (0, .013)], (x, y, 0), RUBBER, 28, parent=r)
    lathe('tt_well', [(.158, .0977), (.1615, .0985), (.163, .0977)], (*S, 0), CHROME, 96, parent=r)
    pl = empty('tt_platter', (*S, .1), 0, r)
    lathe('platter_disc', [(0, 0), (.150, 0), (.153, .003), (.153, .006), (.1515, .0072), (.1515, .0085), (.153, .0097), (.153, .0125), (.1515, .0137), (.1515, .015), (.153, .0162), (.1535, .020), (.1525, .0225), (.147, .0232), (0, .0232)], (0, 0, 0), ALU, 128, parent=pl)
    for i in range(120):   # strobe dots, so rotation reads on camera
        a = 2 * math.pi * i / 120
        box('platter_dot', (.0008, .0042, .0026), (.1531 * math.cos(a), .1531 * math.sin(a), .0189), BLACK, 0, parent=pl, rot=(0, 0, a), scale=None)
    lathe('platter_mat', [(.0, .0232), (.1465, .0232), (.1465, .0258), (.143, .0262), (0, .0262)], (0, 0, 0), RUBBER, 96, parent=pl)
    lathe('platter_spindle', [(.0036, .023), (.0036, .0345), (.0026, .0368), (0, .0374)], (0, 0, 0), CHROME, 20, parent=pl)
    # tonearm base (static)
    P = (.160, .085)
    lathe('arm_base', [(.0, .0975), (.036, .0975), (.0365, .101), (.034, .1035), (.021, .104), (.0205, .127), (.017, .129), (0, .129)], (*P, 0), ALU, 64, parent=r)
    lathe('arm_ring', [(.0365, .0976), (.040, .0976), (.040, .0995), (.0365, .0998)], (*P, 0), BLACK, 64, parent=r)
    lathe('arm_rest', [(0, .097), (.0055, .097), (.0045, .1), (.0032, .101), (.0032, .137), (0, .138)], (P[0] + .0, P[1] - .158, 0), CHROME, 20, parent=r)
    box('arm_rest_clip', (.018, .007, .004), (P[0], P[1] - .158, .139), BLACK, .0012, parent=r)
    arm = empty('tt_tonearm', (*P, .1475), 0, r)     # yaw about the vertical bearing. rest = 0
    lathe('arm_yoke', [(0, -.019), (.013, -.018), (.0135, -.012), (.0085, -.0105), (.0085, .010), (.0065, .012), (0, .0125)], (0, 0, 0), CHROME, 32, parent=arm)
    lathe('arm_axis', [(0, -.017), (.005, -.017), (.005, .017), (0, .017)], (0, 0, 0), STEEL_D, 20, parent=arm, rot=(0, math.pi / 2, 0))
    tube('arm_tube', [(0, .055, .001), (0, .02, .001), (0, -.03, .0), (0, -.075, -.001), (.017, -.11, -.003), (.019, -.15, -.004), (.006, -.180, -.006), (.002, -.198, -.007)], .0043, CHROME, arm)
    lathe('arm_weight', [(0, 0), (.0155, 0), (.0170, .0015), (.0170, .022), (.0155, .0235), (.0155, .0245), (.0125, .025), (.0125, .034), (0, .034)], (0, .034, .001), STEEL_D, 48, parent=arm, rot=(-math.pi / 2, 0, 0))
    # stylus-force dial: closed down to the arm tube (radius .0043) and seated on the weight, so nothing shows through it
    lathe('arm_dial', [(.0040, .0012), (.0112, .0012), (.0122, 0), (.0160, 0), (.0165, .0005), (.0165, .0070), (.0040, .0070)], (0, .027, .001), ALU, 48, parent=arm, rot=(-math.pi / 2, 0, 0))
    hs = empty('arm_headshell', (.002, -.198, -.007), math.radians(-6), arm)
    lathe('hs_collar', [(0, 0), (.0056, 0), (.0056, .009), (0, .009)], (0, .003, 0), ALU, 24, parent=hs, rot=(math.pi / 2, 0, 0))
    box('hs_shell', (.0185, .042, .0026), (0, -.027, .001), BLACK, .001, parent=hs, scale=None)
    tube('hs_lift', [(.009, -.042, .001), (.016, -.044, .0015), (.022, -.046, .005)], .0009, CHROME, hs)
    box('hs_cart', (.0150, .023, .0085), (0, -.031, -.0048), mat('cartridge', color=(.30, .035, .02), rough=.35), .001, parent=hs, scale=None)
    box('hs_stylus', (.0010, .008, .0010), (0, -.0435, -.0098), CHROME, 0, parent=hs, rot=(math.radians(22), 0, 0), scale=None)
    # controls
    lathe('tt_start', [(0, .0975), (.0165, .0975), (.0165, .1005), (.015, .1022), (0, .1022)], (-.195, -.145, 0), ALU, 40, parent=r)
    for i, x in enumerate((-.150, -.126)): box(f'tt_speed_{i}', (.017, .011, .004), (x, -.148, .0990), ALU, .001, parent=r, scale=None)
    box('tt_slot', (.007, .098, .0012), (.205, -.095, .0979), BLACK, .0004, parent=r, scale=None)
    box('tt_fader', (.019, .010, .008), (.205, -.088, .1025), ALU, .0015, parent=r, scale=None)
    lathe('tt_pilot', [(0, .0975), (.0032, .0975), (.0028, .100), (0, .1005)], (-.170, -.118, 0), LED, 16, parent=r)

def build():
    with stream(2001): turntable()
