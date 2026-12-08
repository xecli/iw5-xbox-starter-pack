"""Paints the S1 Heron's default finish: colour map (with the camo mask in its alpha), normal map, specular map and the
gold camo's occlusion map, all in the model's UV atlas.

    python paint_heron.py <tris.json> <out folder>

<tris.json> is what blender_make_heron.py writes as its 6th argument (run it with part 'all' on the view model; see
../build.py --repaint). It lists every triangle of the atlas with its gun-frame position (u forward along the bore,
y left, w up, inches), UVs, part name and class. Each texel of the atlas gets the position, part and class of the
triangle it lies in, then:

  colour    black polymer stock and forend, dark gunmetal receiver and chassis (cerakote), parkerised barrel, rails
            and brake, polished bolt, black rubber, matte black scope, blue-black lenses, worn edges (bare metal on
            metal parts, lighter scuffs on polymer), faint tone variation, a small engraved "S1 HERON" on both forend
            sides.
  alpha     the camo mask, as on stock MW3 weapons. The game shades every weapon pixel as
                colour + (detail - 0.5) * alpha        (gamma space)
            where detail is the camo pattern, or with no camo picked the base material's flat paint image. Stock
            guns use that: their colour map is a mid grey where the camo goes (L96A1 median 0.39, alpha 0.48) and
            the paint image (detail_kaki_paint_02 on the L96A1) gives the default colour. The Heron's base material
            takes the stock flat paint detail_black_paint_b (0.212), so the colour map here holds
                look + (0.5 - 0.212) * alpha
            and the default look is the black/gunmetal finish below, while a camo shows at stock strength
            (look + (camo - 0.212) * alpha). Camo goes on the stock, forend, receiver, chassis and magazine (alpha
            0.44-0.52, as stock), less on worn edges; barrel, bolt, rubber, scope, lenses and small parts get none
            (alpha 0: the colour map is the look itself).
  normal    stock encoding (BC5: R = x along +u, G = y along +v (image down), 128 = flat): polymer stipple, gunmetal
            grain, brushed barrel, forend groove and vent slots, engraving.
  specular  RGB = specular colour, A = gloss, in the ranges of the stock sniper maps (L96A1 median colour 104, gloss 29).
  cos       the gold camo's occlusion map (stock gold materials use one per gun, mean about 29 of 255): dark in the
            grooves, slots and engraving.

Empty texels are filled from their neighbours, then with the mean, so mip levels do not bleed foreign colours into
chart edges. Original work for the Starter Pack; needs numpy and Pillow.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAINT = 0.212                  # detail_black_paint_b, the base material's detail image (flat grey)
#            default look, sRGB   camo alpha  (specular grey, gloss)
FINISH = {
    'polymer':  ((44, 45, 47),    0.46,  (58, 26)),
    'gunmetal': ((64, 67, 70),    0.52,  (96, 34)),
    'metal':    ((58, 60, 63),    0.0,   (100, 38)),
    'steel':    ((150, 153, 157), 0.0,   (150, 62)),
    'rubber':   ((30, 31, 32),    0.0,   (16, 14)),
    'mag':      ((50, 52, 54),    0.44,  (60, 28)),
    'scope':    ((38, 40, 42),    0.0,   (70, 40)),
    'glass':    ((14, 24, 34),    0.0,   (150, 110)),
    'accent':   ((72, 72, 70),    0.0,   (90, 36)),
    'dark':     ((20, 20, 21),    0.0,   (30, 20)),
}
WORN_METAL = (128, 131, 135)   # bare steel where the finish has worn through
WORN_POLY = (88, 90, 93)       # scuffed polymer
POLYMER_PARTS = {'butt', 'stock_toe', 'cheek_rest', 'stock_spar', 'wrist', 'forend'}
SIZES = {'col': 1024, 'nml': 512, 'spc': 512, 'cos': 512}


# ------------------------------------------------------------------ noise
def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 144269504) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0 * 2.0 - 1.0


def vnoise(p, seed):
    """3-D value noise, p (N,3) -> (N,) in about -1..1"""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(p, seed, octaves=3):
    out, amp, tot = 0, 1.0, 0
    for o in range(octaves):
        out = out + amp * vnoise(p * (2 ** o), seed + o * 17)
        tot += amp
        amp *= 0.5
    return out / tot


# ------------------------------------------------------------------ atlas
def rasterise(tris, size):
    """per texel: gun-frame position, part index, face normal, chart axis"""
    pos = np.zeros((size, size, 3), np.float32)
    nrm = np.zeros((size, size, 3), np.float32)
    part = np.full((size, size), -1, np.int32)
    axis = np.zeros((size, size), np.int8)
    names = []
    for t in tris:
        if t['part'] not in names:
            names.append(t['part'])
        pid = names.index(t['part'])
        uv = np.array(t['uv'], np.float64) * size - 0.5
        P = np.array(t['p'], np.float64)
        x0, y0 = np.floor(uv.min(0)).astype(int) - 1
        x1, y1 = np.ceil(uv.max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        (ax, ay), (bx, by), (cx, cy) = uv
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
        l1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
        l2 = 1 - l0 - l1
        m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
        if not m.any():
            continue
        yy, xx = ys[m], xs[m]
        pos[yy, xx] = l0[m, None] * P[0] + l1[m, None] * P[1] + l2[m, None] * P[2]
        nrm[yy, xx] = t['n']
        part[yy, xx] = pid
        axis[yy, xx] = t['axis']
    return pos, nrm, part, axis, names


def dilate(img, filled, passes=16):
    img = img.astype(np.float64).copy()
    filled = filled.copy()
    for _ in range(passes):
        acc = np.zeros_like(img)
        cnt = np.zeros(filled.shape, np.float64)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(filled, dy, 0), dx, 1)
            acc += np.roll(np.roll(img, dy, 0), dx, 1) * sh[..., None]
            cnt += sh
        new = (~filled) & (cnt > 0)
        img[new] = acc[new] / cnt[new, None]
        filled = filled | new
    if filled.any():
        img[~filled] = img[filled].mean(0)
    return img


def text_mask(text, w_units, h_units, ppu=96):
    W, H = max(8, int(w_units * ppu)), max(8, int(h_units * ppu))
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default()
    for path in ('C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/arial.ttf', 'DejaVuSans-Bold.ttf'):
        try:
            font = ImageFont.truetype(path, H)
            break
        except OSError:
            pass
    px = H
    while px > 6 and hasattr(font, 'font_variant'):
        font = font.font_variant(size=px)
        bb = d.textbbox((0, 0), text, font=font)
        if bb[2] - bb[0] <= W * 0.96 and bb[3] - bb[1] <= H * 0.9:
            break
        px -= 1
    bb = d.textbbox((0, 0), text, font=font)
    d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], (H - (bb[3] - bb[1])) / 2 - bb[1]), text, font=font, fill=255)
    return np.asarray(im).astype(np.float32) / 255.0


def stamp(mask, u0, u1, w0, w1, U, Wv, Y):
    """a text mask on the rectangle u0..u1 x w0..w1 of a side; on the left side (+y) the text runs toward -u so it
    reads left to right for someone looking at that side"""
    h, w = mask.shape
    s = np.where(Y > 0, (u1 - U) / (u1 - u0), (U - u0) / (u1 - u0))
    t = (w1 - Wv) / (w1 - w0)
    inside = (s >= 0) & (s < 1) & (t >= 0) & (t < 1)
    out = np.zeros(U.shape, np.float32)
    xi = np.clip((s * w).astype(int), 0, w - 1)
    yi = np.clip((t * h).astype(int), 0, h - 1)
    out[inside] = mask[yi[inside], xi[inside]]
    return out


def finish_of(part_name, cls):
    if cls == 'camo':
        return 'polymer' if part_name in POLYMER_PARTS else 'gunmetal'
    return cls


# ------------------------------------------------------------------ painting
def paint(tris_json, size=1024):
    data = json.load(open(tris_json, encoding='utf8'))
    pos, fn, part, axis, names = rasterise(data['tris'], size)
    filled = part >= 0
    idx = np.nonzero(filled)
    P = pos[idx].astype(np.float64)
    N = fn[idx].astype(np.float64)
    A = axis[idx]
    U, Y, Wv = P[:, 0], P[:, 1], P[:, 2]
    pn = np.array(names)[part[idx]]
    fin = np.array([finish_of(n, data['parts'][n]) for n in names])[part[idx]]
    rng = np.random.default_rng(1860)
    grain = rng.standard_normal((size, size)).astype(np.float32)[idx]

    col = np.zeros((len(P), 3))
    spc = np.zeros((len(P), 2))
    camo = np.zeros(len(P))
    h = np.zeros(len(P))
    for k, (c, cm, sp) in FINISH.items():
        m = fin == k
        col[m] = c
        spc[m] = sp
        camo[m] = cm

    # Faint large-scale tone variation (+-3 %) so flat panels do not look printed.
    tone = fbm(P * 0.35 + 7.0, 4)
    col *= (1 + 0.03 * tone)[:, None]

    # Surface texture (height, for the normal map).
    poly = fin == 'polymer'
    h[poly] += 0.35 * fbm(P[poly] * 9.0, 11, octaves=2)              # stipple
    gm = (fin == 'gunmetal') | (fin == 'mag')
    h[gm] += 0.12 * fbm(P[gm] * 14.0, 12, octaves=1)                  # cerakote grain
    met = (fin == 'metal') | (fin == 'steel')
    h[met] += 0.10 * fbm(P[met] * np.array([0.6, 24.0, 24.0]), 13, octaves=2)   # brushed along the bore
    rub = fin == 'rubber'
    h[rub] += 0.9 * np.clip(fbm(P[rub] * 6.0, 9, octaves=1), 0, None)

    # Edge wear: the bevel strips of box-shaped parts (faces turned away from the part's axis-aligned faces) and
    # their surroundings, broken up by noise. Parts that are mostly round (barrel, scope, rings) get none.
    aligned = np.abs(N).max(1) > 0.985
    box_like = {n for n in names if aligned[pn == n].mean() > 0.6}
    on_box = np.isin(pn, list(box_like))
    wear_n = fbm(P * 2.2 + 3.0, 21, octaves=3) * 0.7 + fbm(P * 11.0, 22, octaves=1) * 0.3
    wear = (on_box & ~aligned & (wear_n > -0.05)).astype(np.float64)
    wear *= np.clip((wear_n + 0.05) / 0.35, 0, 1)
    wear[fin == 'rubber'] = 0
    wear[fin == 'glass'] = 0
    wear[fin == 'dark'] = 0
    worn_metal = np.isin(fin, ['gunmetal', 'metal', 'steel', 'scope', 'accent'])
    target = np.where(worn_metal[:, None], np.array(WORN_METAL, float), np.array(WORN_POLY, float))
    col = col * (1 - wear[:, None]) + target * wear[:, None]
    spc[:, 0] = spc[:, 0] * (1 - wear) + np.where(worn_metal, 150, 70) * wear
    spc[:, 1] = spc[:, 1] * (1 - wear) + np.where(worn_metal, 50, 26) * wear
    camo *= 1 - 0.8 * wear

    # Forend details: a groove and five vent slots on each side.
    side = np.abs(A) == 2
    fore = (pn == 'forend') & side
    cav = np.zeros(len(P))
    groove = fore & (np.abs(Wv + 0.95) < 0.06)
    depth = 1 - np.abs(Wv[groove] + 0.95) / 0.06
    h[groove] -= 1.5 * depth
    col[groove] *= 0.6
    cav[groove] = depth
    for k in range(5):
        u0 = 5.6 + k * 1.75
        slot = fore & (U > u0) & (U < u0 + 1.0) & (Wv > -1.86) & (Wv < -1.62)
        edge = np.minimum.reduce([U - u0, u0 + 1.0 - U, Wv + 1.86, -1.62 - Wv])
        d = np.clip(edge[slot] / 0.05, 0, 1)
        h[slot] -= d * 2.0
        col[slot] = np.array(FINISH['dark'][0], float)
        spc[slot] = FINISH['dark'][2]
        camo[slot] = 0
        cav[slot] = 1.0
    # Engraving "S1 HERON" (cut into the polymer, a little lighter than the surface), both sides.
    txt = stamp(text_mask('S1 HERON', 4.6, 0.42), 9.4, 14.0, -0.70, -0.28, U, Wv, Y) * fore
    col = col * (1 - txt[:, None]) + np.array((104, 106, 108), float) * txt[:, None]
    h -= 0.5 * txt
    cav = np.maximum(cav, 0.6 * txt)
    camo *= 1 - txt

    # Glass: a soft blue sheen toward the top of the lens.
    g = fin == 'glass'
    col[g] += np.clip((Wv[g] - data['scope_w']) * 20, 0, 18)[:, None] * np.array([0.4, 0.8, 1.0])

    # Fine grain over everything.
    h += 0.05 * grain
    col += grain[:, None] * 1.5

    lum = col.mean(1) / 255.0           # the default look's brightness
    alpha = np.clip(camo, 0, 1)
    col = col + (0.5 - PAINT) * 255.0 * alpha[:, None]   # so that colour + (paint - 0.5) * alpha = the look

    def to_map(values, channels):
        img = np.zeros((size, size, channels))
        img[idx] = values.reshape(len(P), channels)
        return dilate(img, filled)

    colour = to_map(np.clip(col, 0, 255), 3)
    amap = to_map(alpha * 255.0, 1)[..., 0]
    spec = to_map(spc, 2)
    cos = to_map(np.clip(30 - 22 * cav + 2 * tone, 0, 255), 1)[..., 0]
    hgt = np.zeros((size, size))
    hgt[idx] = h
    # Normal from the height field (x along +u = columns, y along +v = rows); no gradient across chart borders.
    gx = np.zeros_like(hgt)
    gy = np.zeros_like(hgt)
    gx[:, 1:-1] = (hgt[:, 2:] - hgt[:, :-2]) / 2
    gy[1:-1, :] = (hgt[2:, :] - hgt[:-2, :]) / 2
    same_x = np.zeros_like(filled)
    same_y = np.zeros_like(filled)
    same_x[:, 1:-1] = (part[:, 2:] == part[:, 1:-1]) & (part[:, :-2] == part[:, 1:-1]) & filled[:, 1:-1]
    same_y[1:-1, :] = (part[2:, :] == part[1:-1, :]) & (part[:-2, :] == part[1:-1, :]) & filled[1:-1, :]
    gx[~same_x] = 0
    gy[~same_y] = 0
    ln = np.sqrt(gx * gx + gy * gy + 1)
    nx, ny = -gx / ln, -gy / ln

    out = {
        'col': np.dstack([colour, amap]),
        'nml': np.dstack([nx * 127.5 + 127.5, ny * 127.5 + 127.5, np.zeros((size, size)), np.full((size, size), 255)]),
        'spc': np.dstack([spec[..., 0], spec[..., 0], spec[..., 0], spec[..., 1]]),
        'cos': np.dstack([cos, cos, cos, np.full((size, size), 255)]),
    }
    imgs = {}
    for k, a in out.items():
        im = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA')
        if SIZES[k] != size:
            im = im.resize((SIZES[k], SIZES[k]), Image.LANCZOS)
        imgs[k] = im
    camo_area = alpha > 0.02
    stats = dict(filled=round(float(filled.mean()), 3), parts=len(names), box_like_parts=len(box_like),
                 worn_texels=round(float((wear > 0.1).mean()), 3),
                 camo_texels=round(float(camo_area.mean()), 3),
                 camo_alpha_median=round(float(np.median(alpha[camo_area])), 3) if camo_area.any() else 0,
                 camo_lum_median=round(float(np.median(lum[camo_area])), 3) if camo_area.any() else 0)
    return imgs, stats


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    imgs, stats = paint(sys.argv[1])
    os.makedirs(sys.argv[2], exist_ok=True)
    for k, im in imgs.items():
        im.save(os.path.join(sys.argv[2], f'cx_heron_{k}.png'), optimize=True)
    print('paint_heron:', json.dumps(stats))


if __name__ == '__main__':
    main()
