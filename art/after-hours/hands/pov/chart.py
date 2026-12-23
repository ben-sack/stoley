"""Distance, height and speed over the whole movement, for the report.   $AH_ASSETS/venv/bin/python -I chart.py <measure.json> <out.png>"""
import sys, json, math
from PIL import Image, ImageDraw, ImageFont
r = json.load(open(sys.argv[1])); q = r['rows']; W, H, L, T = 1400, 860, 90, 40; im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im); f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 17); end = q[-1]['t']; X = lambda t: L + t / end * (W - L - 30)
C = {'left thumb': (200, 60, 40), 'left pointer': (235, 150, 60), 'right thumb': (30, 90, 170), 'right pointer': (90, 170, 220)}
def panel(y0, h, lo, hi, title, series, step):
    Y = lambda v: y0 + h - (min(hi, max(lo, v)) - lo) / (hi - lo) * h; d.text((L, y0 - 26), title, font=f, fill=(20, 20, 20)); v = lo
    while v <= hi + 1e-9: d.line((L, Y(v), W - 30, Y(v)), fill=(225, 225, 225)); d.text((L - 60, Y(v) - 9), f'{v:g}', font=f, fill=(110, 110, 110)); v += step
    for n, (col, s) in series.items(): d.line([(X(t), Y(v)) for t, v in s], fill=col, width=3)
    for i, (n, (col, _)) in enumerate(series.items()): d.text((L + 560 + i * 170, y0 - 26), n, font=f, fill=col)
tm = [x['t'] for x in q]
panel(T + 10, 210, -1, 12, 'Fingertip to record, mm (0 = touching)', {f'{s} {n}': (C[f'{s} {n}'], [(x['t'], x[s][n + '_mm']) for x in q]) for s in ('left', 'right') for n in ('thumb', 'pointer')}, 3)
panel(T + 290, 190, 0, 60, 'Height of the record above the platter, mm', {'record': ((60, 60, 60), [(x['t'], x['record_height_mm']) for x in q])}, 20)
sp = lambda s: [(b['t'], math.dist(a[s]['wrist'], b[s]['wrist']) / (b['t'] - a['t'])) for a, b in zip(q, q[1:])]
panel(T + 550, 190, 0, 1.2, 'Speed of the wrists, m/s', {'left': (C['left thumb'], sp('left')), 'right': (C['right thumb'], sp('right'))}, .4)
rel = {s: next(x['t'] for x in q if not x[s]['held']) for s in ('left', 'right')}
for t, n in ((next(x['t'] for x in q if abs(x['record_height_mm']) < .15), 'record lies flat'), (rel['left'], 'left lets go'), (rel['right'], '   right lets go')): d.line((X(t), T + 10, X(t), T + 740), fill=(150, 150, 150))
for i, (t, n) in enumerate(((next(x['t'] for x in q if abs(x['record_height_mm']) < .15), 'lies flat'), (rel['left'], 'left lets go'), (rel['right'], 'right lets go'))): d.text((X(t) + 5, T + (764 if i == 1 else 744)), n, font=f, fill=(90, 90, 90))
for i in range(int(end * 2) + 1): d.text((X(i / 2) - 10, T + 786), f'{i / 2:g} s', font=f, fill=(110, 110, 110))
im.save(sys.argv[2])
