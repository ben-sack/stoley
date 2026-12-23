"""Download the CC0 sources into the shared AH_ASSETS folder (Poly Haven models and textures at 2K, and the Met's rug photograph)."""
import json, os, urllib.request
from paths import ASSETS as O
from concurrent.futures import ThreadPoolExecutor
MODELS = ['mid_century_lounge_chair', 'potted_plant_02', 'side_table_tall_01', 'industrial_wall_sconce']
TEX = ['red_brick_03', 'plastered_wall_04', 'dark_wooden_planks', 'plank_flooring_04', 'walnut_veneer']
RUG = 'https://images.metmuseum.org/CRDImages/is/original/DP239788.jpg'
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=60).read()
def plan(a):
    f = json.loads(get('https://api.polyhaven.com/files/' + a))
    if a in MODELS:
        g = f['gltf']['2k']['gltf']
        return [(g['url'], f'{O}/models/{a}/{a}.gltf')] + [(i['url'], f'{O}/models/{a}/{p}') for p, i in g['include'].items()]
    return [(f[k]['2k']['jpg']['url'], f'{O}/tex/{a}/{k.lower()}.jpg') for k in f if k.lower() in ('diffuse', 'nor_gl', 'arm')]
def dl(j):
    if not os.path.exists(j[1]): os.makedirs(os.path.dirname(j[1]), exist_ok=True); t = f'{j[1]}.{os.getpid()}'; open(t, 'wb').write(get(j[0])); os.replace(t, j[1])   # other worktrees may be reading
with ThreadPoolExecutor(6) as ex:
    jobs = [j for r in ex.map(plan, MODELS + TEX) for j in r] + [(RUG, O + '/rug_full.jpg')]; list(ex.map(dl, jobs))
print(len(jobs), 'files present')
