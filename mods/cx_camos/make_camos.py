"""Draws the three camos of cx_camos and writes the nine DDS files of the set.

    python make_camos.py [--out <folder>] [--png <folder>]

The camos, drawn here from random noise with a fixed seed (nothing is taken from the game); every pattern tiles
without a seam, because the gun repeats it:
  row 1 (classic): BASALT, a grey and charcoal digital pattern;
  row 2 (snow):    TIDEWATER, blue-green woodland blotches on sand;
  row 3 (multi):   EMBER, black tiger stripes over rust and orange.
For each camo three files, with the stock picture's size, format and level count:
  weapon_camo_<camo>.dds          the pattern on the gun, 128 x 128 DXT1, 8 levels;
  weapon_camo_menu_<camo>_sm.dds  the swatch of the camo list, 128 x 128 DXT5, 1 level;
  weapon_camo_menu_<camo>.dds     the band of Create a Class, 408 x 152 DXT5, 1 level (it fades to the right,
                                  as the game's own bands do).
Default output: console/_codxe/games/iw5/camos/cx_camos/. Needs numpy and Pillow 11.2 or later (pip install numpy pillow).
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'images'))
import make_dds  # noqa: E402

N = 128


def noise(seed, scale, stretch=(1.0, 1.0)):
    """seamless smooth noise on the 128 x 128 torus: white noise low-pass filtered in the frequency domain"""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((N, N)))
    ky = np.fft.fftfreq(N)[:, None] * stretch[0]
    kx = np.fft.fftfreq(N)[None, :] * stretch[1]
    g = np.exp(-(kx ** 2 + ky ** 2) * (scale ** 2) * 2 * np.pi ** 2)
    n = np.real(np.fft.ifft2(f * g))
    return (n - n.mean()) / n.std()


def levels(n, fractions):
    """indices 0..len(fractions) by quantiles: fractions are the shares of each colour"""
    cuts = np.quantile(n, np.cumsum(fractions)[:-1])
    return np.searchsorted(cuts, n)


def basalt():
    cell = 4
    small = N // cell
    rng_n = noise(11, 5.0)[::cell, ::cell] + 0.6 * noise(12, 2.0)[::cell, ::cell]
    idx = levels(rng_n, [0.30, 0.30, 0.25, 0.15])
    pal = np.array([[44, 47, 50], [78, 82, 86], [118, 121, 122], [160, 160, 156]], np.float32)
    img = pal[idx].repeat(cell, 0).repeat(cell, 1)
    assert img.shape[:2] == (N, N) and small * cell == N
    return img


def tidewater():
    n1 = noise(21, 7.0) + 0.35 * noise(22, 2.5)
    n2 = noise(23, 6.0) + 0.35 * noise(24, 2.0)
    img = np.empty((N, N, 3), np.float32)
    img[:] = (176, 162, 128)                         # sand
    img[n1 > -0.2] = (64, 112, 104)                  # sea green
    img[n2 > 0.55] = (34, 64, 70)                    # deep teal
    img[(n1 < -0.9) & (n2 < 0.2)] = (120, 140, 120)  # sage
    return img


def ember():
    base = noise(31, 6.0)
    img = np.empty((N, N, 3), np.float32)
    img[:] = (196, 104, 40)                          # orange
    img[base > 0.3] = (128, 58, 30)                  # rust
    stripes = noise(32, 1.8, (1.0, 4.0)) + 0.4 * noise(33, 1.2, (1.0, 2.5))
    img[stripes > 0.75] = (24, 20, 18)               # black stripes
    return img


CAMOS = [('classic', 'BASALT', basalt), ('snow', 'TIDEWATER', tidewater), ('multi', 'EMBER', ember)]


def with_alpha(rgb, alpha):
    return np.concatenate([rgb, np.broadcast_to(alpha, rgb.shape[:2])[..., None]], -1).astype(np.float32)


def band(pattern):
    """408 x 152: the pattern tiled at twice its size, fading out to the right, soft at top and bottom"""
    big = np.asarray(Image.fromarray(pattern.astype(np.uint8)).resize((2 * N, 2 * N), Image.NEAREST), np.float32)
    tile = np.tile(big, (1, 2, 1))[:152, :408]
    x = np.linspace(0, 1, 408, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, 152, dtype=np.float32)[:, None]
    fade = 210 - 170 * x
    edge = np.clip(np.minimum(y, 1 - y) / 0.06, 0, 1)
    return with_alpha(tile, fade * edge)


def swatch(pattern):
    return with_alpha(pattern, np.full((N, N), 255, np.float32))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', default=os.path.join(HERE, '..', '..', 'console', '_codxe', 'games', 'iw5', 'camos',
                                                  'cx_camos'))
    p.add_argument('--png', help='also write each picture as a PNG to this folder')
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for camo, name, draw in CAMOS:
        pat = draw()
        files = {f'weapon_camo_{camo}': (with_alpha(pat, 255), 'DXT1', 8),
                 f'weapon_camo_menu_{camo}_sm': (swatch(pat), 'DXT5', 1),
                 f'weapon_camo_menu_{camo}': (band(pat), 'DXT5', 1)}
        for fname, (arr, fmt, lv) in files.items():
            dst = os.path.join(a.out, fname + '.dds')
            make_dds.save_dds(arr, dst, fmt, lv)
            if a.png:
                os.makedirs(a.png, exist_ok=True)
                Image.fromarray(make_dds.to_u8(arr), 'RGBA').save(os.path.join(a.png, fname + '.png'))
            print(name, fname, *make_dds.info(dst)[:4])


if __name__ == '__main__':
    main()
