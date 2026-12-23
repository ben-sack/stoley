"""Photos, clips and small poster pictures for the poster panels (lib/after-hours/posters/content.ts).
Reads AH_ASSETS/stoley-media, writes public/after-hours/posters/. Run with AH_ASSETS/venv/bin/python -I (Pillow, numpy); needs ffmpeg and clang++.
  make_poster_media.py            all photos, the clips that are missing, then the flash screening of every finished clip
  make_poster_media.py --again    encodes every clip again
Pictures are re-encoded from their pixels, so no EXIF, GPS or camera data is left. Clips have no sound track at all."""
import io, json, os, subprocess as sp, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms, ImageOps
ASSETS = Path(os.environ.get('AH_ASSETS', Path.home() / 'Projects/stoley-assets')); MEDIA = ASSETS / 'stoley-media'
OUT = Path(__file__).resolve().parents[2] / 'public/after-hours/posters'; OUT.mkdir(parents=True, exist_ok=True)

PHOTOS = {  # name: press photo
    'pinnacle-1': '1. The Pinnacle - Nashville, TN.jpg', 'pinnacle-2': '1.2. The Pinnacle - Nashville, TN.jpg',
    'sound-1': '13. Sound Nightclub - with Deeper Purpose.jpg', 'sound-2': '6. Sound Nightclub - with Deeper Purpose.jpg',
    'sound-3': '12. Sound Nightclub - with JACKIE HOLLANDER.JPG',
    'brooklyn-1': '7. Teksupport - FISHER Tour.jpeg', 'brooklyn-2': '8. Teksupport - FISHER Tour.HEIC', 'london-1': '10. Gunnersbury Park - FISHER Tour.jpeg',
}
CLIPS = {  # name: clip, size, [start, end] in seconds, kbit/s, softening (ah-tv's method: mix three frames and lower the contrast where lamps flicker)
    'pinnacle': ('5. The Pinnacle, Nashville 2.mov', (576, 720), [(24.5, 28.4), (39.4, 42.9), (54.2, 58.0)], 900, ''),
    'sound': ('14. Sound Nightclub, LA - Deeper Purpose.m4v', (540, 960), [(10.4, 20.2)], 1000, 'tmix=frames=3:weights=1 3 1,eq=contrast=0.88:brightness=-0.03,'),
    'bridge': ('2. Stranger Than - Dennis Ferrer, LA 2.mp4', (540, 960), [(10.0, 13.55), (13.7, 17.15), (21.2, 24.8)], 950, ''),
    'brooklyn': ('12. Teksupport - Brooklyn Store House, New York.mov', (540, 960), [(2.6, 13.0)], 950, ''),
}
WIDE = {'london-1': 1024}  # a photo on its own fills the panel, so its thumbnail is larger
POSTERS = 'milton london brooklyn sound street bridge pinnacle twilight artique'.split()
SRGB = ImageCms.createProfile('sRGB')

def load(src, tmp):
    """Pillow cannot read HEIC, so macOS turns it into a PNG first, with its colour profile."""
    if src.suffix.lower() == '.heic': png = Path(tmp) / (src.stem + '.png'); sp.run(['sips', '-s', 'format', 'png', src, '--out', png], check=True, stdout=sp.DEVNULL); src = png
    return Image.open(src)

def picture(im, name, side, q):
    im = ImageOps.exif_transpose(im)
    if im.info.get('icc_profile'): im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(im.info['icc_profile'])), SRGB, outputMode='RGB')
    im = Image.fromarray(np.asarray(im.convert('RGB'))); im.thumbnail((side, side), Image.LANCZOS); im.save(OUT / f'{name}.webp', quality=q, method=6)  # never enlarged
    return im.size

def clip(name, tmp):
    src, (w, h), cuts, rate, soft = CLIPS[name]; n = len(cuts)
    f = ''.join(f"[0:v:0]trim={a}:{b},setpts=PTS-STARTPTS,fps=24,{soft}scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[v{i}];" for i, (a, b) in enumerate(cuts))
    f += ''.join(f'[v{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[v]'; out = OUT / f'{name}.mp4'
    for p in () if out.exists() and '--again' not in sys.argv else (1, 2):
        sp.run(['ffmpeg', '-v', 'error', '-y', '-i', MEDIA / 'clips' / src, '-filter_complex', f, '-map', '[v]', '-an', '-sn', '-dn', '-map_metadata', '-1', '-map_chapters', '-1',
                '-c:v', 'libx264', '-profile:v', 'high', '-level', '3.1', '-preset', 'veryslow', '-b:v', f'{rate}k', '-maxrate', f'{rate * 2}k', '-bufsize', f'{rate * 3}k', '-pass', str(p),
                '-passlogfile', tmp + '/' + name, '-fflags', '+bitexact', '-flags:v', '+bitexact', '-bsf:v', 'filter_units=remove_types=6', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                *(['-f', 'null', '/dev/null'] if p == 1 else ['-movflags', '+faststart', out])], check=True, stdin=sp.DEVNULL)
    png = sp.run(['ffmpeg', '-v', 'error', '-i', out, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], check=True, stdout=sp.PIPE, stdin=sp.DEVNULL).stdout
    picture(Image.open(io.BytesIO(png)), name + '-clip', 960, 74)
    info = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', out])); s, = info['streams']
    return dict(size=[w, h], seconds=round(float(s['duration']), 2), frames=int(s['nb_frames']), bytes=out.stat().st_size, codec=s['codec_name'], tags=[info['format'].get('tags'), s.get('tags')])

def screen(name, tmp):
    """ah-tv's detector and limits: at most 3 general and 3 red flashes a second on a quarter of the picture, and less than 25% of any ninth of it above 3."""
    w, h = CLIPS[name][1]; n = int(sp.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', OUT / f'{name}.mp4'])); res = {}
    for kind in ('flash', 'bright'):
        exe = f'{tmp}/{kind}'
        if not os.path.exists(exe): sp.run(['clang++', '-O3', '-std=c++17', '-o', exe, ASSETS / f'reviews/tv-clips/analysis/{kind}.cpp'], check=True)
        # one second of the end first, so the join of the loop is measured too
        ff = sp.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '1', '-i', OUT / f'{name}.mp4', '-vf', f'trim=start_frame={n - 24},format=rgb24', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=sp.PIPE, stdin=sp.DEVNULL)
        x = np.loadtxt(io.BytesIO(sp.run([exe, str(w), str(h), '24', '24'], stdin=ff.stdout, stdout=sp.PIPE, check=True).stdout)); m = x.max(0)
        assert ff.wait() == 0 and len(x) == n, (len(x), n)
        res[kind] = dict(general=int(m[1]), red=int(m[2]), local_general=round(m[5], 1), local_red=round(m[6], 1), ok=bool(m[1] <= 3 and m[2] <= 3 and max(m[5:7]) < 25))
    return res

with tempfile.TemporaryDirectory(prefix='poster-media-') as tmp:
    report = {'photos': {}, 'clips': {}}
    for name, src in PHOTOS.items():
        im = load(MEDIA / 'photos' / src, tmp); report['photos'][name] = dict(source=src, size=picture(im, name, 1600, 80), thumb=picture(im, name + '-thumb', WIDE.get(name, 720), 72))
    for name in POSTERS: report['photos']['poster-' + name] = dict(size=picture(Image.open(ASSETS / f'reviews/posters/posters/{name}.jpg'), 'poster-' + name, 640, 78))
    for name in CLIPS: report['clips'][name] = dict(source=CLIPS[name][0], cuts=CLIPS[name][2], **clip(name, tmp), flash=screen(name, tmp))
    report['total_bytes'] = sum(p.stat().st_size for p in OUT.iterdir())
    print(json.dumps(report, indent=1))
    if not all(k['ok'] for c in report['clips'].values() for k in c['flash'].values()) or any(c['bytes'] > 1.5e6 for c in report['clips'].values()): sys.exit('A clip is over a limit')
