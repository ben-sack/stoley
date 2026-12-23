"""The sixteen balls and the cue of free play. Their shapes, and the order they rack in, are in pool.py. They have no baked light."""
from ..kit import *
from . import pool

PIVOTS = tuple(f'pool_ball_{i}' for i in range(16)) + ('pool_cue',)
HIDE_IN_BAKE = PIVOTS
PREVIEW = {'angle': (-38, 20)}

def build():
    pool.materials()
    with stream('pool balls'): pool.balls()
    pool.cue()
