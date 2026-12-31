"""The opening clip: one shot of Stoley's name on stage at The Pinnacle,
Nashville, from his own footage, forward and back, so that it loops without
a cut or a dissolve. (An earlier version dissolved into a second shot, in
which the name goes dark for a moment: it looked like a change of scene.)

The camera drifts a little, so the lettering is followed in every frame and
held still. The frames come at twice the source's size from enhance.py.

python make.py "<5. The Pinnacle, Nashville 2.mov>" <frames.npy> <out folder> wide|tall|small
"""
import subprocess as sp, sys
import numpy as np
from PIL import Image

W, H, FPS = 1080, 1350, 24
SHOT = (68.9, 83)  # start in seconds, frames
src, big, out = sys.argv[1:4]

def read(start, n):
    raw = sp.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', src, '-an', '-r', str(FPS), '-frames:v', str(n),
                  '-vf', 'scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int+bicubic', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=sp.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)

def word(f, k=1, x=0, y=0):
    # The lettering alone, small and slightly soft: bright in all channels.
    m = Image.fromarray(np.clip((f[:560].min(2).astype(float) - 90) * 2.5, 0, 255).astype(np.uint8))
    return np.asarray(m.resize((270, 140), Image.BOX, box=(0, 0, W, 560)).transform((270, 140), Image.AFFINE,
        (k, 0, x / 4, 0, k, y / 4), Image.BILINEAR).crop((50, 25, 215, 122)), float)

def follow(frames, ref):
    # Scale and position that lay each frame's word over the reference.
    at, path = (1., 0., 0.), []
    for f in frames:
        cost = lambda v: np.abs(word(f, *v) - ref).mean()
        best = cost(at)
        for step in (8, 4, 2, 1, .5):
            moved = True
            while moved:
                moved = False
                for d in ((step / 540, -step, -step / 2), (-step / 540, step, step / 2), (0, step, 0), (0, -step, 0), (0, 0, step), (0, 0, -step)):
                    v = tuple(p + q for p, q in zip(at, d)); e = cost(v)
                    if e < best - 1e-4: at, best, moved = v, e, True
        path.append(at)
    path = np.array(path); t = np.arange(len(path)); keep = np.ones(len(path), bool)
    # The camera move is steady; drop frames where a flare wins.
    for _ in range(4):
        fit = np.stack([np.polyval(np.polyfit(t[keep], path[keep, k], 3), t) for k in range(3)], 1)
        off = np.abs((path - fit) * (540, 1, 1)).max(1); keep = off <= max(1.5, np.median(off[keep]) * 3)
    print(len(path), 'from', fit[0].round(3), 'to', fit[-1].round(3), 'left over px', off[keep].max().round(2), 'used', keep.mean().round(2))
    return fit

shot = read(*SHOT)
# The closest view is the reference, so that frames only ever enlarge.
track = follow(shot[::-1], word(shot[-1]))[::-1]
fine = np.load(big, mmap_mode='r')  # 16 bits, 2160 by 2700
S = fine.shape[1] / H

# One resample only, from the fine frames to the size on the page, in float,
# so that nothing is softened twice and the dark blues do not band.
def sizes(f, v, box, w, h):
    k, x, y = v; u = box[2] / w * S
    c = [np.asarray(Image.fromarray(f[..., i].astype(np.float32) / 257).transform((w, h), Image.AFFINE,
        (k * u, 0, S * (x + k * box[0]) + k * (u - 1) / 2, 0, k * u, S * (y + k * box[1]) + k * (u - 1) / 2), Image.BICUBIC)) for i in range(3)]
    return np.stack(c, 2)

plan = [*range(len(fine)), *range(len(fine) - 2, 0, -1)]
tag = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
av1 = lambda q: ['-c:v', 'libsvtav1', '-preset', '4', '-crf', str(q), '-pix_fmt', 'yuv420p10le', '-svtav1-params', 'tune=0:film-grain=6']
hevc = lambda q: ['-c:v', 'libx265', '-preset', 'slow', '-crf', str(q), '-pix_fmt', 'yuv420p10le', '-tag:v', 'hvc1', '-x265-params', 'aq-mode=3:log-level=error']
h264 = lambda q: ['-c:v', 'libx264', '-preset', 'slow', '-crf', str(q), '-pix_fmt', 'yuv420p', '-aq-mode', '3']

def make(name, box, w, h, codecs):
    pipes = [sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-',
        '-vf', 'unsharp=5:5:0.3:3:3:0,scale=out_color_matrix=bt709:out_range=tv', *c, *tag, '-g', '127', '-movflags', '+faststart',
        f'{out}/name-{name}-{ext}.mp4'], stdin=sp.PIPE) for ext, c in codecs]
    for i in plan:
        f = sizes(fine[i], track[i], box, w, h)
        if i == 0 and w > 1000: Image.fromarray(np.clip(f + .5, 0, 255).astype(np.uint8)).save(f'{out}/first-{name}.png')
        raw = np.clip(f * 257 + .5, 0, 65535).astype('<u2').tobytes()
        for p in pipes: p.stdin.write(raw)
    for p in pipes: p.stdin.close()
    assert not any([p.wait() for p in pipes])

kind = sys.argv[4]
if kind == 'wide': make('wide', (0, 70, 1080, 810), 2560, 1920, [('av1', av1(31)), ('hevc', hevc(24))])
elif kind == 'small': make('wide', (0, 70, 1080, 810), 1600, 1200, [('h264', h264(23))])
else: make('tall', (0, 0, 1080, 1350), 1620, 2024, [('av1', av1(31)), ('hevc', hevc(25)), ('h264', h264(25))])
