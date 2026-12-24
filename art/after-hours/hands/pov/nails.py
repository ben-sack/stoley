"""The nails in the arm's skin picture, which the photograph has greyish white: a little pinker, and a map that makes them smoother than skin.
Outlines read off the picture that build_arm.py lays out (856 x 397, here at twice that): middle, half length, half width, direction to the tip."""
import numpy as np
from PIL import Image, ImageFilter
NAILS = {'thumb': (734.8, 590.3, 13.1, 11.9, .399, .917), 'pointer': (585.4, 751.8, 14.4, 9.7, .107, .994), 'middle': (359.6, 758.4, 14., 9.2, -.147, .989), 'ring': (228.3, 637.1, 12.7, 7.8, -.765, .644), 'little': (208.9, 489.5, 9.9, 4.9, -.932, .362)}
def masks(size):
    W, H = size; y, x = np.mgrid[:H, :W]; on, tip = np.zeros((H, W)), np.zeros((H, W))
    for cx, cy, a, b, dx, dy in NAILS.values():
        u, v = ((x - cx) * dx + (y - cy) * dy) / a, ((x - cx) * -dy + (y - cy) * dx) / b; r = (np.abs(u) ** 2.6 + np.abs(v) ** 2.6) ** (1 / 2.6); m = np.clip((1.08 - r) / .16, 0, 1); on = np.maximum(on, m); tip = np.maximum(tip, m * np.clip((u - .72) / .2, 0, 1))
    return on, tip
def paint(im):
    """The photograph's light and dark stay, at half strength; the colour becomes that of a nail."""
    assert im.size == (1712, 794), im.size
    on, tip = masks(im.size); c = np.asarray(im, float); lum = c @ (.3, .59, .11); mid = np.array([np.median(lum[on > .9])])[0]; pink = np.array((226, 158, 143.)) * (1 + (lum / mid - 1) * .45)[..., None]; pale = np.array((236, 200, 184.)); n = pink * (1 - .55 * tip[..., None]) + pale * .55 * tip[..., None]
    return Image.fromarray((c * (1 - .88 * on[..., None]) + n * .88 * on[..., None]).clip(0, 255).astype('uint8'))
def smooth(size):
    """Green is the share of the material's roughness: 1 on skin, 0.62 on nails."""
    on, _ = masks((1712, 794)); g = Image.fromarray(((1 - .38 * on) * 255).round().astype('uint8')).resize(size, Image.LANCZOS); return Image.merge('RGB', (Image.new('L', size, 255), g, Image.new('L', size, 0)))
