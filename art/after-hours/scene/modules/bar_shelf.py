"""The shelf of bottles over the posters. The arrival camera sees it through the opening, so it loads with the first view; the bar itself comes
later. No brackets: posters hang right below. The bottles are the bar's own, and the texture atlas is published once for both zones."""
from . import bar
from .bar import *

GROUP = 'shelf'
PREVIEW = dict(angle=(-10, 6))
FAR_ROW = ('burgundy_dark', 'whisky_amber', 'slim_gold', 'gin_clear', 'bubbly_foil', 'bourbon_cork', 'slim_red', 'burgundy_red', 'flask_rye', 'vermouth_green', 'gin_teal', 'whisky_full', 'decanter', 'burgundy_red', 'slim_gold')
def build():
    bar.materials(); shelf('far_shelf', 1.9, 4.1); g = Geo()
    with stream('far shelf bottles'): row(g, 1.98, 4.02, 8.79, SHELF, FAR_ROW, 12)
    g.make('far_shelf_bottles', [bar.PROPS])
    light('L_shelf', 'POINT', (3.0, 8.40, 1.50), 14, .1)                      # as it was: it also lights the posters under the shelf
