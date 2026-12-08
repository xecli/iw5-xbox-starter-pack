"""Draws the HUD and kill icon of cx_wpnicon and converts it for the Xbox.

    python make_icon.py --oat <OpenAssetTools folder> [--png <file.png>]

The picture: a side view of a carbine in light gunmetal with a dark edge, drawn here from shapes (nothing is taken
from the game), 128 x 64 DXT5 with one level like the game's hud_acr. The muzzle points LEFT, as in every stock HUD
icon: the weapon file keeps the ACR's flipKillIcon 1, so the kill feed shows it mirrored, muzzle toward the victim,
the same way round as the game's own guns. The DDS goes through XenonImageConverter (--semantic 2, as the console
test) and is written to assets/images/cx_wpnicon.xbox360.img next to this file.
Needs numpy and Pillow 11.2 or later (pip install numpy pillow).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'images'))
import make_dds  # noqa: E402

W, H, SS = 128, 64, 8


def S(pts):
    return [(x * SS, y * SS) for x, y in pts]


def picture():
    m = Image.new('L', (W * SS, H * SS), 0)
    d = ImageDraw.Draw(m)
    d.rectangle(S([(6, 27.5), (24, 30)]), fill=255)                      # barrel
    d.rectangle(S([(3, 26.5), (8, 31)]), fill=255)                       # muzzle brake
    d.polygon(S([(22, 25), (52, 25), (52, 33), (24, 33), (22, 31)]), fill=255)   # handguard
    d.rectangle(S([(30, 22.5), (88, 25)]), fill=255)                     # top rail
    d.polygon(S([(50, 24), (96, 24), (96, 34), (50, 34)]), fill=255)     # receiver
    d.polygon(S([(57, 34), (68, 34), (70, 40), (68, 49), (61, 49), (58, 42)]), fill=255)   # magazine
    d.polygon(S([(80, 34), (88, 34), (86, 46), (79, 46)]), fill=255)     # grip
    d.rectangle(S([(70, 34), (81, 38)]), fill=255)                       # trigger guard
    d.polygon(S([(94, 24), (110, 25), (122, 25), (124, 37), (119, 39), (102, 35), (94, 34)]), fill=255)  # stock
    d.rectangle(S([(40, 33), (46, 38)]), fill=255)                       # foregrip stub
    d.rectangle(S([(64, 19), (80, 22.5)]), fill=255)                     # optic body
    d.polygon(S([(62, 17.5), (66, 17.5), (66, 22.5), (62, 22.5)]), fill=255)
    d.polygon(S([(78, 17.5), (82, 17.5), (82, 22.5), (78, 22.5)]), fill=255)
    cut = Image.new('L', m.size, 0)
    c = ImageDraw.Draw(cut)
    c.rectangle(S([(72, 34), (79.5, 36.5)]), fill=255)                   # trigger guard opening
    c.polygon(S([(103, 28), (115, 28), (115, 32), (106, 32)]), fill=255)  # stock cut-out
    for x in range(26, 50, 5):
        c.rectangle(S([(x, 28), (x + 2.5, 30)]), fill=255)               # handguard vents
    m = Image.fromarray((np.asarray(m, np.int16) - np.asarray(cut, np.int16)).clip(0, 255).astype(np.uint8))
    edge = m.filter(ImageFilter.MaxFilter(2 * SS + 1))
    yy = np.linspace(0, 1, H * SS, dtype=np.float32)[:, None]
    shade = (232 - 70 * yy)[..., None] * np.array([1.0, 1.0, 1.04], np.float32)
    rgb = np.where(np.asarray(m)[..., None] > 0, shade, np.array([22, 24, 26], np.float32))
    alpha = np.maximum(np.asarray(m, np.float32), np.asarray(edge, np.float32) * 0.9)
    a = np.concatenate([rgb, alpha[..., None]], -1).astype(np.float32)
    return np.clip(make_dds.resize(a, (W, H)), 0, 255)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True, help='the OpenAssetTools folder (with XenonImageConverter.exe)')
    p.add_argument('--png', help='also write the picture as a PNG')
    a = p.parse_args()
    arr = picture()
    if a.png:
        Image.fromarray(make_dds.to_u8(arr), 'RGBA').save(a.png)
    with tempfile.TemporaryDirectory() as tmp:
        dds = os.path.join(tmp, 'cx_wpnicon.dds')
        make_dds.save_dds(arr, dds, 'DXT5', 1)
        conv = os.path.join(a.oat, 'XenonImageConverter.exe')
        r = subprocess.run([conv, '--semantic', '2', 'cx_wpnicon.dds'], cwd=tmp)
        if r.returncode:
            sys.exit('XenonImageConverter failed')
        dst = os.path.join(HERE, 'assets', 'images', 'cx_wpnicon.xbox360.img')
        shutil.copyfile(os.path.join(tmp, 'cx_wpnicon.xbox360.img'), dst)
    print(dst, os.path.getsize(dst), 'bytes')


if __name__ == '__main__':
    main()
