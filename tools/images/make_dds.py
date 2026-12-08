"""Turns a PNG (or any picture Pillow reads) into a DDS with its full mip chain, the way the images
that work on the console were made, prints what a DDS holds, and writes the camo mask of a weapon colour map.

Commands:
    python make_dds.py info <file.dds> [...]
        width, height, format and number of levels of each DDS (for example a stock image from an Unlinker dump)

    python make_dds.py convert <in.png> <out.dds> [--format DXT1|DXT3|DXT5|BC5] [--size WxH] [--levels N]
                       [--match <stock.dds>] [--alpha N]
        --match takes width, height, format and level count from a stock DDS, so the new file can replace it
        (a replaced image must have the same size, format and levels: the game streams the levels of big images
        separately). Default format DXT5, default levels: the full chain down to 1x1. --alpha N sets every alpha
        value to N (0-255).

    python make_dds.py camo <colour.png> <out.dds> (--mask <mask.png> | --mask-from-alpha) [--size WxH]
        writes the colour map of a weapon that takes camos: rgb = the colour picture, alpha = the MW3 camo mask.
        MW3 draws the camo pattern where the colour map's alpha is high: alpha = mask x 1.5 x brightness (clamped
        to 1), the same ratio of alpha to brightness as the stock weapon colour maps. --mask is a greyscale picture,
        white where the camo goes and black where the gun keeps its colours. --mask-from-alpha uses the colour
        picture's own alpha the BO2 way round (alpha 1 = keep the colour, 0 = camo), as BO2 colour maps store it.

    python make_dds.py --self-test

Examples:
    python make_dds.py info dump/images/weapon_camo_classic.dds
    python make_dds.py convert my_camo.png images/weapon_camo_classic.dds --match dump/images/weapon_camo_classic.dds
    python make_dds.py convert hud_icon.png assets/images/my_icon.dds --format DXT5 --size 128x128
    python make_dds.py camo my_gun_col.png my_gun_col.dds --mask my_gun_camo_mask.png

The DDS is the ordinary PC kind (no DX10 header for DXT1/DXT5), as the loose images folder of CodXe IW5 takes it and
as XenonImageConverter reads it for a zone. Every level is made from the one above with a 2x2 average per channel
in floating point, so pixels with low alpha keep their colour (an RGBA resize in most editors darkens them).

Needs numpy and Pillow 11.2 or later (pip install numpy pillow).
"""
import argparse
import os
import struct
import sys
import tempfile

import numpy as np

try:
    from PIL import Image
except ImportError:  # info works without Pillow
    Image = None

DDSD_MIPMAPCOUNT = 0x20000
DDSCAPS_COMPLEX_MIPMAP = 0x400008
CAMO_ALPHA_GAIN = 1.5  # stock MW3 weapon colour maps: alpha / brightness in the camo regions is about 1.44-1.65
DXGI = {71: 'DXT1', 74: 'DXT3', 77: 'DXT5', 80: 'BC4', 82: 'BC5', 83: 'BC5', 87: 'B8G8R8A8', 28: 'R8G8B8A8'}


def info(path):
    """(width, height, format, levels, cube) of a DDS."""
    if not os.path.isfile(path):
        raise SystemExit(f'{path}: no such file')
    d = open(path, 'rb').read(160)
    if d[:4] != b'DDS ':
        raise SystemExit(f'{path} is not a DDS file')
    h, w = struct.unpack_from('<II', d, 12)
    levels = max(1, struct.unpack_from('<I', d, 28)[0])
    pf_flags = struct.unpack_from('<I', d, 80)[0]
    fourcc = d[84:88]
    if fourcc == b'DX10':
        fmt = DXGI.get(struct.unpack_from('<I', d, 128)[0], 'DXGI %d' % struct.unpack_from('<I', d, 128)[0])
    elif pf_flags & 4:
        fmt = {b'ATI2': 'BC5', b'BC5U': 'BC5', b'ATI1': 'BC4'}.get(fourcc, fourcc.decode('latin1'))
    else:
        fmt = '%d-bit uncompressed' % struct.unpack_from('<I', d, 88)[0]
    cube = bool(struct.unpack_from('<I', d, 112)[0] & 0x200)
    return w, h, fmt, levels, cube


def load(path):
    """The picture as float32 RGBA 0..255, no alpha premultiplication."""
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)


def resize(a, size):
    """Resizes a float HxWxC array channel by channel (no alpha premultiplication)."""
    w, h = size
    if a.shape[1] == w and a.shape[0] == h:
        return a.copy()
    return np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(a[..., c]), 'F').resize((w, h), Image.LANCZOS))
                     for c in range(a.shape[2])], -1)


def half(a):
    """The next mip level: a 2x2 box average per channel."""
    h, w = a.shape[:2]
    nh, nw = max(1, h // 2), max(1, w // 2)
    if h >= 2:
        a = a[:nh * 2].reshape(nh, 2, a.shape[1], -1).mean(1)
    if w >= 2:
        a = a[:, :nw * 2].reshape(a.shape[0], nw, 2, -1).mean(2)
    return a


def to_u8(a):
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def full_chain(w, h):
    return max(w, h).bit_length()


def save_dds(a, path, fmt='DXT5', levels=None):
    """Writes the float RGBA array a and its mip chain as one DDS; Pillow encodes each level. Returns the levels."""
    if fmt not in ('DXT1', 'DXT3', 'DXT5', 'BC5'):
        raise SystemExit(f'format {fmt}: use DXT1, DXT3, DXT5 or BC5')
    mode = {'DXT1': 'RGB', 'DXT3': 'RGBA', 'DXT5': 'RGBA', 'BC5': 'RGB'}[fmt]
    want = levels or full_chain(a.shape[1], a.shape[0])
    cur = a[..., :3] if mode == 'RGB' else a
    parts = []
    tmp = path + '.level.dds'
    while True:
        Image.fromarray(to_u8(cur), mode).save(tmp, pixel_format=fmt)
        data = open(tmp, 'rb').read()
        hdr = 148 if data[84:88] == b'DX10' else 128
        parts.append((data[:hdr], data[hdr:]))
        if len(parts) == want or (cur.shape[0] == 1 and cur.shape[1] == 1):
            break
        cur = half(cur)
    os.remove(tmp)  # the one-level file Pillow wrote, joined into the output below
    head = bytearray(parts[0][0])
    struct.pack_into('<I', head, 8, struct.unpack_from('<I', head, 8)[0] | DDSD_MIPMAPCOUNT)
    struct.pack_into('<I', head, 28, len(parts))
    if len(parts) > 1:
        struct.pack_into('<I', head, 108, struct.unpack_from('<I', head, 108)[0] | DDSCAPS_COMPLEX_MIPMAP)
    if len(head) == 148 and struct.unpack_from('<I', head, 128)[0] == 82:
        struct.pack_into('<I', head, 128, 83)  # BC5_UNORM, as the stock dumps and XenonImageConverter use
    with open(path, 'wb') as f:
        f.write(bytes(head) + b''.join(p for _h, p in parts))
    return len(parts)


def parse_size(text):
    w, h = text.lower().split('x')
    return int(w), int(h)


def convert(src, out, fmt='DXT5', size=None, levels=None, match=None, alpha=None):
    a = load(src)
    if match:
        w, h, mfmt, mlevels, cube = info(match)
        if cube:
            raise SystemExit(f'{match} is a cube map; this tool writes 2D images only')
        if mfmt not in ('DXT1', 'DXT3', 'DXT5', 'BC5'):
            raise SystemExit(f'{match} is {mfmt}; this tool writes DXT1, DXT3, DXT5 or BC5')
        size, fmt, levels = (w, h), mfmt, mlevels
    if size:
        a = resize(a, size)
    if alpha is not None:
        a[..., 3] = float(alpha)
    n = save_dds(a, out, fmt, levels)
    return a.shape[1], a.shape[0], fmt, n


def camo_alpha(rgb, mask):
    """MW3 camo mask: mask (0..1, 1 = camo) x CAMO_ALPHA_GAIN x brightness, clamped; returns 0..255."""
    lum = rgb[..., :3].mean(-1) / 255.0
    return np.clip(np.clip(mask, 0, 1) * np.clip(CAMO_ALPHA_GAIN * lum, 0, 1), 0, 1) * 255.0


def camo(src, out, mask=None, mask_from_alpha=False, size=None):
    a = load(src)
    if size:
        a = resize(a, size)
    h, w = a.shape[:2]
    if mask_from_alpha:
        m = 1.0 - a[..., 3] / 255.0
    else:
        m = resize(load(mask), (w, h))[..., :3].mean(-1) / 255.0
    a[..., 3] = camo_alpha(a, m)
    return w, h, 'DXT5', save_dds(a, out, 'DXT5')


def self_test():
    with tempfile.TemporaryDirectory() as d:
        # a 64x32 picture: left half red with a white stripe, right half blue with alpha 0
        a = np.zeros((32, 64, 4), np.uint8)
        a[:, :32] = (200, 30, 30, 255)
        a[:, 32:] = (30, 30, 200, 0)
        a[10:14, :32] = (250, 250, 250, 255)
        png = os.path.join(d, 'in.png')
        Image.fromarray(a, 'RGBA').save(png)
        out = os.path.join(d, 'out.dds')
        w, h, fmt, n = convert(png, out, 'DXT5')
        assert (w, h, fmt, n) == (64, 32, 'DXT5', 7), (w, h, fmt, n)
        assert info(out)[:4] == (64, 32, 'DXT5', 7)
        blocks = sum(max(1, (64 >> i) // 4) * max(1, (32 >> i) // 4) for i in range(7)) * 16
        assert os.path.getsize(out) == 128 + blocks, os.path.getsize(out)
        top = np.asarray(Image.open(out).convert('RGBA')).astype(int)
        assert abs(top[0, 0, 0] - 200) < 12 and abs(top[0, 63, 2] - 200) < 12 and top[0, 63, 3] < 10
        # the colour of transparent pixels survives in the small levels (no premultiplied resize)
        assert half(half(a[:, 32:].astype(np.float32)))[0, 0, 2] > 100
        # --match copies size, format and levels from a stock file
        stock = os.path.join(d, 'stock.dds')
        convert(png, stock, 'DXT1', size=(32, 32), levels=4)
        assert info(stock)[:4] == (32, 32, 'DXT1', 4)
        new = os.path.join(d, 'new.dds')
        convert(png, new, match=stock)
        assert info(new)[:4] == (32, 32, 'DXT1', 4) and os.path.getsize(new) == os.path.getsize(stock)
        # BC5 (normal maps)
        nrm = os.path.join(d, 'nrm.dds')
        convert(png, nrm, 'BC5', size=(16, 16))
        assert info(nrm)[:4] == (16, 16, 'BC5', 5)
        # camo mask from a separate mask (white = camo on the right half)
        mask = np.zeros((32, 64), np.uint8)
        mask[:, 32:] = 255
        mpng = os.path.join(d, 'mask.png')
        Image.fromarray(mask, 'L').save(mpng)
        cam = os.path.join(d, 'camo.dds')
        camo(png, cam, mask=mpng)
        c = np.asarray(Image.open(cam).convert('RGBA')).astype(int)
        lum = (30 + 30 + 200) / 3 / 255
        assert c[0, 5, 3] < 10, 'no camo where the mask is black'
        assert abs(c[0, 60, 3] - round(min(1, 1.5 * lum) * 255)) < 12, c[0, 60, 3]
        # the same mask taken from the BO2-style alpha (alpha 0 = camo) gives the same alpha
        cam2 = os.path.join(d, 'camo2.dds')
        camo(png, cam2, mask_from_alpha=True)
        c2 = np.asarray(Image.open(cam2).convert('RGBA')).astype(int)
        assert np.abs(c2[..., 3] - c[..., 3]).max() < 12
    print('make_dds self-test passed: DXT5 with 7 levels and exact size, --match, BC5, camo mask from a mask '
          'and from alpha')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--self-test':
        return self_test()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    pi = sub.add_parser('info')
    pi.add_argument('files', nargs='+')
    pc = sub.add_parser('convert')
    pc.add_argument('src')
    pc.add_argument('out')
    pc.add_argument('--format', default='DXT5', choices=['DXT1', 'DXT3', 'DXT5', 'BC5'])
    pc.add_argument('--size')
    pc.add_argument('--levels', type=int)
    pc.add_argument('--match')
    pc.add_argument('--alpha', type=int)
    pk = sub.add_parser('camo')
    pk.add_argument('src')
    pk.add_argument('out')
    g = pk.add_mutually_exclusive_group(required=True)
    g.add_argument('--mask')
    g.add_argument('--mask-from-alpha', action='store_true')
    pk.add_argument('--size')
    a = p.parse_args()
    if a.cmd == 'info':
        for f in a.files:
            w, h, fmt, levels, cube = info(f)
            print(f'{f}: {w}x{h} {fmt}, {levels} level{"s" if levels != 1 else ""}{", cube map" if cube else ""}')
        return
    if Image is None:
        raise SystemExit('Pillow is needed: pip install pillow')
    if a.cmd == 'convert':
        r = convert(a.src, a.out, a.format, parse_size(a.size) if a.size else None, a.levels, a.match, a.alpha)
    else:
        r = camo(a.src, a.out, a.mask, a.mask_from_alpha, parse_size(a.size) if a.size else None)
    print(f'{a.out}: {r[0]}x{r[1]} {r[2]}, {r[3]} levels')


if __name__ == '__main__':
    sys.exit(main())
