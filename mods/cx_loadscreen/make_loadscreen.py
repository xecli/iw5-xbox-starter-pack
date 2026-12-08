"""Writes the loading screen of the cx_loadscreen mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python make_loadscreen.py [--png <file.png>]

The picture is drawn here from shapes (no photo, no game art): a dusk sky over a dark ground, a geodesic dome on
the horizon and the map name DOME over a thin rule. It is saved in the layout of the stock image it replaces, loadscreen_mp_dome of the
zone mp_dome_load: 1280 x 720, DXT1, one mip level, as a legacy DX9 DDS (little-endian, not tiled, no DX10 header).

Written: console/_codxe/games/iw5/mods/cx_loadscreen/images/loadscreen_mp_dome.dds (the shipped file); with --png also
the DDS decoded again, what the console shows before the game draws its own text (tip, progress) over the lower part.
Only the Python standard library is used.
"""
import array
import math
import os
import random
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
HORIZON = 470

# ---------------------------------------------------------------- a small stroke font (only the letters used)
# Each letter: polylines on a grid 4 wide and 6 high, y down. Corners are cut for a clean geometric look.
FONT = {
    'A': [[(0, 6), (0, 1.5), (1, 0), (3, 0), (4, 1.5), (4, 6)], [(0, 3.5), (4, 3.5)]],
    'C': [[(4, 0), (1, 0), (0, 1), (0, 5), (1, 6), (4, 6)]],
    'D': [[(0, 0), (0, 6), (2.8, 6), (4, 4.8), (4, 1.2), (2.8, 0), (0, 0)]],
    'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    'L': [[(0, 0), (0, 6), (4, 6)]],
    'M': [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    'N': [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    'O': [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]],
    'R': [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2.2), (3, 3.2), (0, 3.2)], [(2, 3.2), (4, 6)]],
    'S': [[(4, 0.5), (3.5, 0), (0.8, 0), (0, 0.8), (0, 2.2), (0.8, 3), (3.2, 3), (4, 3.8), (4, 5.2), (3.2, 6),
           (0.5, 6), (0, 5.5)]],
    'X': [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    '_': [[(0, 6), (4, 6)]],
    ' ': [],
}


class Canvas:
    def __init__(self):
        self.px = array.array('f', bytes(4 * 3 * W * H))

    def blend(self, x, y, c, a):
        if 0 <= x < W and 0 <= y < H and a > 0:
            o = 3 * (y * W + x)
            p = self.px
            p[o] += (c[0] - p[o]) * a
            p[o + 1] += (c[1] - p[o + 1]) * a
            p[o + 2] += (c[2] - p[o + 2]) * a

    def line(self, x0, y0, x1, y1, width, c, alpha=1.0):
        """An anti-aliased line with round ends."""
        r = width / 2
        dx, dy = x1 - x0, y1 - y0
        ll = dx * dx + dy * dy or 1e-9
        for y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
            for x in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
                px, py = x + 0.5, y + 0.5
                t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / ll))
                d = math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))
                cov = max(0.0, min(1.0, r + 0.5 - d))
                self.blend(x, y, c, cov * alpha)

    def text(self, s, x, y, height, width, c, spacing=1.6, alpha=1.0):
        k = height / 6
        for ch in s:
            for poly in FONT[ch]:
                for (ax, ay), (bx, by) in zip(poly, poly[1:]):
                    self.line(x + ax * k, y + ay * k, x + bx * k, y + by * k, width, c, alpha)
            x += (4 + spacing) * k
        return x

    def text_width(self, s, height, spacing=1.6):
        return len(s) * (4 + spacing) * height / 6 - spacing * height / 6


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def lin(hexrgb):
    """sRGB hex -> linear floats (the drawing is blended in linear light)."""
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(f(int(hexrgb[i:i + 2], 16)) for i in (0, 2, 4))


def draw():
    cv = Canvas()
    top, mid, glow, ground = lin('10142b'), lin('3a3f6b'), lin('e08a4f'), lin('15120f')
    # sky: deep blue at the top, through violet, to a warm glow at the horizon; ground dark, lighter at the horizon
    for y in range(H):
        if y < HORIZON:
            t = y / HORIZON
            c = lerp(top, mid, min(1, t / 0.7)) if t < 0.7 else lerp(mid, glow, ((t - 0.7) / 0.3) ** 1.6)
        else:
            t = (y - HORIZON) / (H - HORIZON)
            c = lerp(lerp(glow, ground, 0.82), ground, min(1, t * 3))
        o = 3 * y * W
        for x in range(W):
            cv.px[o + 3 * x:o + 3 * x + 3] = array.array('f', c)
    # a sun glow on the horizon behind the dome
    cx, R = 880, 250
    for y in range(HORIZON - 260, HORIZON):
        for x in range(cx - 520, cx + 520):
            d = math.hypot((x - cx) / 1.6, y - HORIZON)
            cv.blend(x, y, lin('ffc27a'), 0.35 * math.exp(-(d / 170) ** 2))
    # stars
    rnd = random.Random(5)
    for _ in range(140):
        x, y = rnd.uniform(0, W), rnd.uniform(0, HORIZON * 0.55)
        if x > 60:
            cv.line(x, y, x, y, rnd.uniform(1.0, 2.2), lin('ffffff'), rnd.uniform(0.25, 0.8) * (1 - y / (HORIZON * 0.6)))
    # the dome: a dark half disc with an anti-aliased rim
    dark = lin('0d0f1c')
    for y in range(HORIZON - R - 2, HORIZON + 1):
        for x in range(cx - R - 2, cx + R + 3):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - HORIZON)
            cv.blend(x, y, dark, max(0.0, min(1.0, R + 0.5 - d)) * 0.92)
    # its frame: rings and zigzag struts of a geodesic sphere seen from the side, lit warm from behind
    line_c = lin('ffcf8a')
    rings = [0, 15, 30, 45, 60, 74]
    pts = []
    for k, el in enumerate(rings):
        n = max(1, 12 - 2 * k)
        off = 0.5 * (k % 2)
        row = []
        for i in range(n + 1):
            th = math.radians(-90 + 180 * min(n, max(0, i - off)) / n)
            row.append((cx + R * math.cos(math.radians(el)) * math.sin(th), HORIZON - R * math.sin(math.radians(el))))
        pts.append(row)
    for k, row in enumerate(pts):
        for a, b in zip(row, row[1:]):
            cv.line(a[0], a[1], b[0], b[1], 2.0, line_c, 0.55)
        if k + 1 < len(pts):
            up = pts[k + 1]
            for i, a in enumerate(row):
                j = min(len(up) - 1, round(i * (len(up) - 1) / max(1, len(row) - 1)))
                for jj in (j - 1, j, j + 1):
                    if 0 <= jj < len(up) and abs(up[jj][0] - a[0]) < R * 0.42:
                        cv.line(a[0], a[1], up[jj][0], up[jj][1], 1.6, line_c, 0.4)
    top_pt = (cx, HORIZON - R)
    for a in pts[-1]:
        cv.line(a[0], a[1], top_pt[0], top_pt[1], 1.6, line_c, 0.4)
    for th in range(0, 180, 2):  # the outline
        a, b = math.radians(th - 90), math.radians(th - 88)
        cv.line(cx + R * math.sin(a), HORIZON - R * math.cos(a), cx + R * math.sin(b), HORIZON - R * math.cos(b), 3.0,
                line_c, 0.85)
    cv.line(0, HORIZON, W, HORIZON, 2.0, lin('f2a865'), 0.6)  # the horizon line
    # the title, on the left, and a small caption under a thin rule
    warm_white = lin('fff1dc')
    cv.text('DOME', 110, 210, 120, 13, warm_white)
    wd = cv.text_width('DOME', 120)
    cv.line(112, 362, 110 + wd, 362, 2.0, lin('f2a865'), 0.9)
    return cv


# ---------------------------------------------------------------- DXT1, DDS, PNG

def srgb_bytes(px):
    lut = bytes(int(round((12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055) * 255))
                for v in (i / 4095 for i in range(4096)))
    return bytes(lut[min(4095, max(0, int(v * 4095 + 0.5)))] for v in px)


def c565(r, g, b):
    return ((r * 31 + 127) // 255) << 11 | ((g * 63 + 127) // 255) << 5 | ((b * 31 + 127) // 255)


def rgb565(c):
    r, g, b = c >> 11 & 31, c >> 5 & 63, c & 31
    return (r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2)


def dxt1_block(pix):
    """16 (r, g, b) -> 8 bytes: the inset bounding box, its diagonal by the colour covariance, four-colour mode,
    each texel the nearest of the four colours."""
    rs, gs, bs = [p[0] for p in pix], [p[1] for p in pix], [p[2] for p in pix]
    mnr, mxr, mng, mxg, mnb, mxb = min(rs), max(rs), min(gs), max(gs), min(bs), max(bs)
    ir, ig, ib = (mxr - mnr) >> 4, (mxg - mng) >> 4, (mxb - mnb) >> 4
    mnr, mng, mnb = min(255, mnr + ir), min(255, mng + ig), min(255, mnb + ib)
    mxr, mxg, mxb = max(0, mxr - ir), max(0, mxg - ig), max(0, mxb - ib)
    ar, ag, ab = sum(rs) / 16, sum(gs) / 16, sum(bs) / 16
    lr = [r - ar for r in rs]
    lg = [g - ag for g in gs]
    lb = [b - ab for b in bs]
    # orient against the channel with the largest spread
    spread = [mxr - mnr, mxg - mng, mxb - mnb]
    ref = [lr, lg, lb][spread.index(max(spread))]
    if sum(a * b for a, b in zip(lr, ref)) < 0:
        mnr, mxr = mxr, mnr
    if sum(a * b for a, b in zip(lg, ref)) < 0:
        mng, mxg = mxg, mng
    if sum(a * b for a, b in zip(lb, ref)) < 0:
        mnb, mxb = mxb, mnb
    a, b = c565(mxr, mxg, mxb), c565(mnr, mng, mnb)
    if a == b:
        return struct.pack('<HHI', a, b, 0)
    if a < b:
        a, b = b, a
    p0, p1 = rgb565(a), rgb565(b)
    pal = [p0, p1, tuple((2 * x + y) // 3 for x, y in zip(p0, p1)), tuple((x + 2 * y) // 3 for x, y in zip(p0, p1))]
    bits = 0
    for k, (r, g, bb) in enumerate(pix):
        best, bi = 1 << 30, 0
        for q, (pr, pg, pb) in enumerate(pal):
            d = (r - pr) * (r - pr) + (g - pg) * (g - pg) + (bb - pb) * (bb - pb)
            if d < best:
                best, bi = d, q
        bits |= bi << (2 * k)
    return struct.pack('<HHI', a, b, bits)


def dxt1_encode(rgb):
    out = bytearray()
    for by in range(0, H, 4):
        for bx in range(0, W, 4):
            out += dxt1_block([tuple(rgb[3 * ((by + y) * W + bx + x):3 * ((by + y) * W + bx + x) + 3])
                               for y in range(4) for x in range(4)])
    return bytes(out)


def dxt1_decode(data):
    rgb = bytearray(3 * W * H)
    o = 0
    for by in range(0, H, 4):
        for bx in range(0, W, 4):
            a, b, bits = struct.unpack_from('<HHI', data, o)
            o += 8
            p0, p1 = rgb565(a), rgb565(b)
            if a > b:
                pal = [p0, p1, tuple((2 * x + y) // 3 for x, y in zip(p0, p1)),
                       tuple((x + 2 * y) // 3 for x, y in zip(p0, p1))]
            else:
                pal = [p0, p1, tuple((x + y) // 2 for x, y in zip(p0, p1)), (0, 0, 0)]
            for k in range(16):
                d = 3 * ((by + k // 4) * W + bx + k % 4)
                rgb[d:d + 3] = bytes(pal[bits >> (2 * k) & 3])
    return bytes(rgb)


def write_dds(path, data):
    """Legacy DDS header: 2D, one level, DXT1."""
    hdr = (b'DDS ' + struct.pack('<7I', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, H, W, len(data), 0, 1) + bytes(44) +
           struct.pack('<II4sIIIII', 32, 0x4, b'DXT1', 0, 0, 0, 0, 0) + struct.pack('<4I', 0x1000, 0, 0, 0) + bytes(4))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(hdr + data)


def write_png(path, w, h, rgb):
    raw = b''.join(b'\0' + rgb[3 * w * y:3 * w * (y + 1)] for y in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--png', help='also write the decoded DDS as a PNG')
    a = p.parse_args()
    rgb = srgb_bytes(draw().px)
    data = dxt1_encode(rgb)
    dds = os.path.join(HERE, '..', '..', 'console', '_codxe', 'games', 'iw5', 'mods', 'cx_loadscreen', 'images',
                       'loadscreen_mp_dome.dds')
    write_dds(dds, data)
    print(f'images/loadscreen_mp_dome.dds: {W}x{H} DXT1, 1 level, {os.path.getsize(dds)} bytes')
    if a.png:
        write_png(a.png, W, H, dxt1_decode(data))
        print(a.png)


if __name__ == '__main__':
    main()
