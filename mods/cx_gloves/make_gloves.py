"""Draws the gloves of cx_gloves and writes the six loose DDS files.

    python make_gloves.py [--out <folder>] [--png <folder>]

The gloves become coyote tan suede with a fine stitched weave, matte. Nothing is taken from the game: the picture is
drawn here from noise with a fixed seed, as one even material, so it fits any part of the glove's texture layout.
Three stock gloves get it (the Delta Force, Spetsnaz and desert ghillie hands; "rissian" is the game's own spelling),
each in two images:
  viewmodel_<glove>_glove_col           the colour map: 1024 x 1024 DXT1, 11 levels;
  ~viewmodel_<...>_glove_spc-...         the specular map: 1024 x 1024 DXT5, 11 levels. Its colour is how strong the
                                         highlight is and its alpha how sharp (gloss). Both are kept low and even
                                         (colour about 14 of 255, gloss about 18; the game's own glove maps average
                                         about 38 and 33 with bright creases), so the gloves do not shine.
The specular names begin with "~" and end in a hash: that is the game's own name of the image (see the glove
material, for example mtl_viewmodel_delta_glove, in an Unlinker dump of mp_dome).
Every file has the stock size, format and level count; make_dds.py builds each level from the full picture with the
alpha channel scaled on its own (no premultiplication, like texconv -sepalpha), so the gloss holds at every level.
Default output: console/_codxe/games/iw5/mods/cx_gloves/images/. Needs numpy and Pillow 11.2 or later (pip install numpy pillow).
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'images'))
import make_dds  # noqa: E402

SIZE = 1024
COLOUR = ['viewmodel_delta_glove_col', 'viewmodel_rissian_glove_col', 'viewmodel_ghillie_desert_glove_col']
SPECULAR = ['~viewmodel_delta_glove_spc-rg~bc20b282', '~viewmodel_rissian_glove_spc-~6a69ac74',
            '~viewmodel_ghillie_glove_spc-~fba37a81']


def noise(seed, scale):
    """seamless smooth noise, unit variance"""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    k = np.fft.fftfreq(SIZE)
    g = np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) * scale ** 2 * 2 * np.pi ** 2)
    n = np.real(np.fft.ifft2(f * g))
    return ((n - n.mean()) / n.std()).astype(np.float32)


def colour_map():
    base = np.array([150, 122, 86], np.float32)               # coyote tan
    mottling = noise(1, 60) * 0.06 + noise(2, 14) * 0.04      # soft dye variation
    nap = noise(3, 1.2) * 0.05                                # suede nap
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    weave = (np.sin((x + y) * np.pi / 3) * np.sin((x - y) * np.pi / 3)).astype(np.float32) * 0.025
    shade = 1 + mottling + nap + weave
    rgb = base[None, None, :] * shade[..., None]
    return np.concatenate([rgb, np.full((SIZE, SIZE, 1), 255, np.float32)], -1)


def specular_map():
    v = 14 + noise(4, 3) * 2.0
    gloss = 18 + noise(5, 8) * 3.0
    return np.stack([v, v, v, gloss], -1).astype(np.float32)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', default=os.path.join(HERE, '..', '..', 'console', '_codxe', 'games', 'iw5', 'mods',
                                                  'cx_gloves', 'images'))
    p.add_argument('--png', help='also write the two pictures as PNG files to this folder')
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    col, spc = colour_map(), specular_map()
    if a.png:
        os.makedirs(a.png, exist_ok=True)
        Image.fromarray(make_dds.to_u8(col), 'RGBA').save(os.path.join(a.png, 'gloves_col.png'))
        Image.fromarray(make_dds.to_u8(spc), 'RGBA').save(os.path.join(a.png, 'gloves_spc.png'))
    for names, arr, fmt in ((COLOUR, col, 'DXT1'), (SPECULAR, spc, 'DXT5')):
        for name in names:
            dst = os.path.join(a.out, name + '.dds')
            make_dds.save_dds(arr, dst, fmt, 11)
            print(name, *make_dds.info(dst)[:4], os.path.getsize(dst), 'bytes')


if __name__ == '__main__':
    main()
