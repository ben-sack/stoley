"""The floor plan, to scale: the room rendered from above (render.py day <in> --cam top --size 1100x1200, 200 px to the metre), with sizes, the listening triangle, both cameras and the places of the interactions.

  Blender -b --factory-startup --python plan.py -- <top.png> <out.png>"""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room, shell, gear
from studio.sheet import load, words, save

src, out = sys.argv[sys.argv.index('--') + 1:]; BACK_C = (.93, .92, .89); S = 200; top = load(src, 1100); h, w = top.shape[:2]; PAD, SIDE = 60, 640
A = np.tile(np.array(BACK_C), (h + 2 * PAD + 60, w + PAD + SIDE, 1)); A[PAD:PAD + h, PAD:PAD + w] = top; INK, RED_, BLUE = (.10, .10, .10), (.80, .10, .06), (.05, .27, .55)
P = lambda x, y: (PAD + w / 2 + (x - (LEFT + RIGHT) / 2) * S, PAD + h / 2 - (y - (FRONT + BACK) / 2) * S)   # metres to pixels

for e, k in ((LEFT - shell.THICK, 0), (RIGHT + shell.THICK, 1)): i = int(P(e, 0)[0]); A[:, i:PAD + w] = np.where(k, BACK_C, A[:, i:PAD + w]); A[:, :i if not k else 0] = BACK_C
for e, k in ((BACK + shell.THICK, 0), (FRONT - shell.THICK, 1)): j = int(P(0, e)[1]); A[(0 if not k else j):(j if not k else None)] = BACK_C

def dot(px, py, r, c):
    x0, y0 = int(px - r - 1), int(py - r - 1); n = int(2 * r + 3); y, x = np.mgrid[y0:y0 + n, x0:x0 + n]; k = np.clip(r + .5 - np.hypot(x - px, y - py), 0, 1)[..., None]; a = A[y0:y0 + n, x0:x0 + n]; k = k[:a.shape[0], :a.shape[1]]; a[:] = a * (1 - k) + np.array(c) * k
def line(p, q, c, r=1.2, dash=0):
    p, q = np.array(p, float), np.array(q, float); n = max(2, int(np.hypot(*(q - p)) / .8))
    for i in range(n):
        if not dash or int(i * .8 / dash) % 2 == 0: dot(*(p + (q - p) * i / (n - 1)), r, c)
def text(s, x, y, px=17, c=INK, back=BACK_C, mid=False):
    a = words(s, px, c, back); x = int(x - a.shape[1] / 2 if mid else x); y = int(y - a.shape[0] / 2); A[y:y + a.shape[0], x:x + a.shape[1]] = a[:, :A.shape[1] - x]
def turned(s, x, y, px=17):
    a = np.rot90(words(s, px, INK, BACK_C)); x, y = int(x - a.shape[1] / 2), int(y - a.shape[0] / 2); A[y:y + a.shape[0], x:x + a.shape[1]] = a
def measure(p, q, s, up=False):
    a, b = P(*p), P(*q); line(a, b, INK, .8); t = (6, 0) if up else (0, 6)
    for e in (a, b): line((e[0] - t[0], e[1] - t[1]), (e[0] + t[0], e[1] + t[1]), INK, .8)
    (turned if up else text)(s, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, **({} if up else dict(mid=True)))

D = room.desk_frame(); W = shell.WIN; d = lambda x, y: tuple((D @ Vector((x, y, 0)))[:2]); spk = [d(s * .615, -.165) for s in (-1, 1)]; half = .615; ear = d(0, -.165 - half * math.sqrt(3))
measure((LEFT, FRONT - .17), (RIGHT, FRONT - .17), f'{RIGHT - LEFT:.2f} m'); measure((LEFT - .16, FRONT), (LEFT - .16, BACK), f'{BACK - FRONT:.2f} m', True)
line(P(*spk[0]), P(*spk[1]), RED_, 1.4, 9); [line(P(*s), P(*ear), RED_, 1.4, 9) for s in spk]; dot(*P(*ear), 8, RED_); text('1.23 m each side', *[a + b for a, b in zip(P(*ear), (-92, 26))], 15, RED_)
for i, (n, c) in enumerate((('main', BLUE), ('phone', (.35, .50, .20)))):                                         # cameras: place and the edges of what they see
    pos, aim, fov = room.CAMS[n]; asp = 1.6 if n == 'main' else 390 / 844; wide = 2 * math.atan(math.tan(math.radians(fov) / 2) * asp); a = math.atan2(aim[1] - pos[1], aim[0] - pos[0]); p = P(*pos[:2]); dot(*p, 9, c)
    for s in (-1, 1): e = (pos[0] + 1.15 * math.cos(a + s * wide / 2), pos[1] + 1.15 * math.sin(a + s * wide / 2)); line(p, P(*e), c, 1.2, 5)
    text(('Camera, desktop' if n == 'main' else 'Camera, phone'), p[0] - 158, p[1] + (22 if i else -4), 15, c)
T = OLD_CABINET; marks = [((-.655, 1.70), 'Records: turntable, sleeves on the ledge', 'at the live site\'s own places, unchanged'), (d(*room.INSTRUMENT[:2]), 'STOLEY-01', f'desk height {gear.DESK[2]:.2f} m, square to the seat'), ((room.CASE_AT[0], room.CASE_AT[1]), 'CRT on the flight case', f'on a case {0.56:.2f} m high, turned to the room'), ((RIGHT - .05, room.SIGN[0] - room.SIGN[2] / 2), 'Sign', f'{room.SIGN[2]:.2f} m wide, lowest point {room.SIGN[1]:.2f} m')]
X = PAD + w + 34; text('Studio room, plan', X, 62, 26); text('Scale 200 pixels to the metre. Ceiling 3.05 m.', X, 100, 15); y = 160; text('Interactions', X, y, 20)
for i, (p, a, b) in enumerate(marks):
    q = P(*p); dot(*q, 17, (1, 1, 1)); dot(*q, 15, RED_); text(str(i + 1), q[0] + 2, q[1], 15, (1, 1, 1), RED_, True); y += 58; dot(X + 13, y, 13, RED_); text(str(i + 1), X + 15, y, 14, (1, 1, 1), RED_, True); text(a, X + 40, y - 10, 17); text(b, X + 40, y + 13, 14, (.35, .35, .35))
y += 74; text('Sizes', X, y, 20)
for a in (f'Window {W["x1"] - W["x0"]:.2f} x {W["z1"] - W["z0"]:.2f} m, sill {W["z0"]:.2f} m, the middle sash open', f'Door {shell.DOOR[1]:.2f} x {shell.DOOR[2]:.2f} m, behind the desktop camera', f'Desk {gear.DESK[0]:.2f} x {gear.DESK[1]:.2f} m, {gear.DESK[2]:.2f} m high, {room.DESK_OUT:.2f} m off the wall', f'Record station {T[3] - T[0]:.2f} x {T[4] - T[1]:.2f} m, {T[5]:.2f} m high', 'Rug 1.75 x 2.55 m', 'Loudspeakers: tweeters 1.24 m high, 30 degrees in', 'Listening triangle 1.23 m, equal sides (red)'): y += 32; text(a, X, y, 15)
for s, x0, x1, yy in (('Window', W['x0'], W['x1'], BACK + .13), ('Door', shell.DOOR[0] - shell.DOOR[1] / 2, shell.DOOR[0] + shell.DOOR[1] / 2, FRONT - .06)): line(P(x0, yy), P(x1, yy), BLUE, 2.4); text(s, *P((x0 + x1) / 2, yy + (.10 if yy > 0 else 0)), 15, BLUE, BACK_C, True)
save(A, out)
