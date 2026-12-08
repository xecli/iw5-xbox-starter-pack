"""Draws the 27 pictures of cx_icons and writes them as loose DDS files.

    python make_art.py --dome-minimap <compass_map_mp_dome.dds> [--out <folder>] [--png <folder>]

Every picture is drawn here from shapes (no picture of the game is copied), at four times the size and then scaled
down, so the edges are smooth:
  - cardicon_dogtags_1 (emblem): a compass rose badge;
  - iw5_cardtitle_camo_classic (title): a grey digital camo band in a steel frame;
  - iw5_prestige_1..10: bronze discs (1-3 chevrons), silver shields (1-3 stars), gold eight-point stars (1-3 pips)
    and a winged platinum star;
  - master_prestige_01..07: crimson diamonds with a gold star and 1 to 7 small stars;
  - master_prestige_08..10: onyx hexagons in a platinum frame with a gold star and 1 to 3 ruby gems, the last
    (prestige 20) also in a gold laurel wreath;
  - scope_overlay_iw5_720, _iw5_svd_720, _m40a3_720: three reticles (mil-dot cross, chevron and stadia, duplex)
    in a black tube with a faint lens tint;
  - damage_feedback: a white hit marker with a dark edge (top half; the bottom half stays clear, as in the game);
  - compass_map_mp_dome: the Dome minimap redrawn as a blue plan. Only the shape of the map is taken from the stock
    minimap you name with --dome-minimap (its alpha channel: floor, walls); colours and lines are drawn here.
Each file gets the stock picture's size, format and level count (the table NAMES below), written by the pack's
tools/images/make_dds.py. Default output: console/_codxe/games/iw5/mods/cx_icons/images/.
Needs numpy and Pillow 11.2 or later (pip install numpy pillow).
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'images'))
import make_dds  # noqa: E402

SS = 4  # drawn at four times the size, then scaled down

# name: (width, height, format, levels), the stock picture's
NAMES = {
    'cardicon_dogtags_1': (64, 64, 'DXT5', 1),
    'iw5_cardtitle_camo_classic': (240, 48, 'DXT5', 1),
    **{f'iw5_prestige_{n}': (128, 128, 'DXT5', 1) for n in range(1, 11)},
    **{f'master_prestige_{n:02d}': (128, 128, 'DXT5', 1) for n in range(1, 11)},
    'scope_overlay_iw5_720': (720, 720, 'DXT5', 1),
    'scope_overlay_iw5_svd_720': (720, 720, 'DXT5', 1),
    'scope_overlay_m40a3_720': (720, 720, 'DXT5', 1),
    'damage_feedback': (36, 72, 'DXT5', 1),
    'compass_map_mp_dome': (512, 512, 'DXT5', 10),
}

BRONZE, SILVER, GOLD, PLAT = (176, 112, 62), (196, 202, 210), (220, 176, 78), (226, 234, 242)
DARK, NAVY, CRIMSON, STEEL = (24, 26, 30), (28, 40, 70), (130, 22, 30), (92, 100, 112)


# ---------- drawing helpers (all coordinates in final pixels; masks are drawn at SS times) ----------

def new_mask(w, h):
    m = Image.new('L', (w * SS, h * SS), 0)
    return m, ImageDraw.Draw(m)


def S(pts):
    return [(x * SS, y * SS) for x, y in pts]


def star_pts(cx, cy, ro, ri, n, rot=-90):
    pts = []
    for i in range(2 * n):
        r = ro if i % 2 == 0 else ri
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def poly_reg(cx, cy, r, n, rot=-90):
    return [(cx + r * math.cos(math.radians(rot + i * 360 / n)), cy + r * math.sin(math.radians(rot + i * 360 / n)))
            for i in range(n)]


def grow(mask, px):
    k = 2 * int(abs(px) * SS) + 1
    return mask.filter(ImageFilter.MaxFilter(k)) if px > 0 else mask.filter(ImageFilter.MinFilter(k))


class Canvas:
    """RGBA float canvas at SS times; layers are painted through masks."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h * SS, w * SS, 4), np.float32)

    def paint(self, mask, colour, alpha=1.0):
        m = np.asarray(mask, np.float32)[..., None] / 255.0 * alpha
        col = np.asarray(colour, np.float32)
        if col.ndim == 1:
            col = np.broadcast_to(col[:3], self.a.shape[:2] + (3,))
        rgb = self.a[..., :3] * (1 - m) + col * m
        al = self.a[..., 3:] + (255.0 - self.a[..., 3:]) * m
        self.a[..., :3], self.a[..., 3:] = rgb, al

    def metal(self, mask, base, edge=2.0, light=1.25, dark=0.65):
        """a bevelled metal shape: dark rim, vertical shine, light inner top edge"""
        H = self.a.shape[0]
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        shade = light - (light - dark) * y
        col = np.clip(np.asarray(base, np.float32) * shade, 0, 255)
        col = np.broadcast_to(col, self.a.shape[:2] + (3,))
        self.paint(grow(mask, edge * 0.5), [c * 0.25 for c in base])
        self.paint(mask, col)
        inner = grow(mask, -edge)
        rim = Image.fromarray((np.asarray(mask, np.int16) - np.asarray(inner, np.int16)).clip(0, 255).astype(np.uint8))
        top = Image.fromarray((np.asarray(rim, np.float32) * (1 - y[..., 0]) ** 2).astype(np.uint8))
        self.paint(top, (255, 255, 255), 0.45)

    def image(self):
        a = self.a
        rgb = a[..., :3] * (a[..., 3:] > 0)
        im = np.concatenate([rgb, a[..., 3:]], -1)
        out = make_dds.resize(im.astype(np.float32), (self.w, self.h))
        return np.clip(out, 0, 255)


def chevron(cx, cy, w, h, t):
    return [(cx - w / 2, cy), (cx, cy - h), (cx + w / 2, cy), (cx + w / 2, cy + t), (cx, cy - h + t),
            (cx - w / 2, cy + t)]


def leaf(cx, cy, length, width, ang):
    pts = []
    for i in range(16):
        t = i / 15 * math.pi
        x = math.cos(t) * length / 2
        y = math.sin(t) * width / 2
        pts.append((x, y))
    pts += [(x, -y) for x, y in reversed(pts)]
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def wreath(d, cx, cy, r, leaves, size, span=(200, 340)):
    for side in (-1, 1):
        for i in range(leaves):
            t = math.radians(span[0] + (span[1] - span[0]) * i / max(1, leaves - 1))
            a = t if side == 1 else math.pi - t
            x, y = cx + r * math.cos(a), cy - r * math.sin(a)
            d.polygon(S(leaf(x, y, size, size * 0.42, -a + side * math.pi / 2 + side * 0.5)), fill=255)


# ---------- the pictures ----------

def emblem():
    c = Canvas(64, 64)
    m, d = new_mask(64, 64)
    d.ellipse(S([(4, 4), (60, 60)]), fill=255)
    c.metal(m, (60, 74, 62), 1.5)
    m, d = new_mask(64, 64)
    d.ellipse(S([(9, 9), (55, 55)]), outline=255, width=int(1.5 * SS))
    c.paint(m, (196, 170, 104))
    m, d = new_mask(64, 64)
    d.polygon(S(star_pts(32, 32, 27, 5, 4, -90)), fill=255)
    c.metal(m, (236, 236, 228), 1.0)
    m, d = new_mask(64, 64)
    d.polygon(S(star_pts(32, 32, 16, 4, 4, -45)), fill=255)
    c.metal(m, (196, 170, 104), 0.8)
    m, d = new_mask(64, 64)
    d.polygon(S([(32, 5), (35.5, 32), (28.5, 32)]), fill=255)
    c.paint(m, (178, 40, 36))
    return c.image()


def digital_camo(w, h, cols, cell, seed):
    rng = np.random.default_rng(seed)
    gw, gh = w // cell + 2, h // cell + 2
    base = rng.random((gh, gw))
    blob = np.asarray(Image.fromarray((base * 255).astype(np.uint8)).resize((gw * 3, gh * 3), Image.BICUBIC)
                      .filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0
    blob = blob[:gh, :gw]
    q = np.clip((blob - blob.min()) / (np.ptp(blob) + 1e-6) * len(cols), 0, len(cols) - 1e-3).astype(int)
    pal = np.asarray(cols, np.float32)
    img = pal[q]
    img = img.repeat(cell, 0).repeat(cell, 1)[:h, :w]
    return img


def title_band():
    w, h = 240, 48
    c = Canvas(w, h)
    m, d = new_mask(w, h)
    d.rounded_rectangle(S([(2, 6), (238, 42)]), radius=4 * SS, fill=255)
    c.metal(m, STEEL, 1.5)
    camo = digital_camo(w * SS, h * SS, [(52, 56, 60), (88, 92, 96), (128, 132, 134), (170, 172, 170)], 3 * SS, 7)
    m, d = new_mask(w, h)
    d.rectangle(S([(7, 11), (233, 37)]), fill=255)
    c.paint(m, camo)
    m, d = new_mask(w, h)
    d.rectangle(S([(7, 11), (233, 37)]), outline=255, width=SS)
    c.paint(m, (20, 22, 24), 0.8)
    return c.image()


def prestige(n):
    c = Canvas(128, 128)
    if n <= 3:  # bronze disc with 1-3 chevrons
        m, d = new_mask(128, 128)
        d.ellipse(S([(10, 10), (118, 118)]), fill=255)
        c.metal(m, BRONZE, 3)
        m, d = new_mask(128, 128)
        d.ellipse(S([(22, 22), (106, 106)]), fill=255)
        c.metal(m, (70, 44, 28), 2, 0.9, 1.2)
        m, d = new_mask(128, 128)
        top = 64 - (n - 1) * 9
        for i in range(n):
            d.polygon(S(chevron(64, top + 18 * i + 8, 58, 22, 11)), fill=255)
        c.metal(m, (232, 172, 110), 1.6)
    elif n <= 6:  # silver shield with 1-3 stars
        k = n - 3
        sh = [(64, 116), (20, 88), (16, 22), (64, 10), (112, 22), (108, 88)]
        m, d = new_mask(128, 128)
        d.polygon(S(sh), fill=255)
        c.metal(m, SILVER, 3)
        m, d = new_mask(128, 128)
        d.polygon(S([(64, 104), (30, 82), (27, 30), (64, 21), (101, 30), (98, 82)]), fill=255)
        c.metal(m, (38, 52, 84), 2, 0.8, 1.2)
        m, d = new_mask(128, 128)
        if k == 1:
            pos = [(64, 62, 26)]
        elif k == 2:
            pos = [(46, 62, 17), (82, 62, 17)]
        else:
            pos = [(64, 46, 15), (44, 74, 15), (84, 74, 15)]
        for x, y, r in pos:
            d.polygon(S(star_pts(x, y, r, r * 0.42, 5)), fill=255)
        c.metal(m, PLAT, 1.4)
    elif n <= 9:  # gold eight-point star with 1-3 pips
        k = n - 6
        m, d = new_mask(128, 128)
        d.polygon(S(star_pts(64, 64, 58, 34, 8, -90)), fill=255)
        c.metal(m, GOLD, 3)
        m, d = new_mask(128, 128)
        d.ellipse(S([(36, 36), (92, 92)]), fill=255)
        c.metal(m, CRIMSON, 2, 1.3, 0.7)
        m, d = new_mask(128, 128)
        xs = {1: [64], 2: [54, 74], 3: [46, 64, 82]}[k]
        for x in xs:
            d.polygon(S(poly_reg(x, 64, 8, 4, -90)), fill=255)
        c.metal(m, PLAT, 1.0)
    else:  # P10: winged platinum star
        m, d = new_mask(128, 128)
        for side in (-1, 1):
            for i in range(5):
                y0 = 46 + i * 9
                L = 52 - i * 7
                x0 = 64 + side * 14
                d.polygon(S([(x0, y0), (x0 + side * L, y0 - 14 + i * 3), (x0 + side * (L - 6), y0 + 2),
                             (x0, y0 + 9)]), fill=255)
        c.metal(m, SILVER, 1.6)
        m, d = new_mask(128, 128)
        d.polygon(S(star_pts(64, 60, 40, 17, 5)), fill=255)
        c.metal(m, PLAT, 3)
        m, d = new_mask(128, 128)
        d.polygon(S(poly_reg(64, 62, 11, 6, -90)), fill=255)
        c.metal(m, (190, 30, 40), 1.2, 1.5, 0.6)
    return c.image()


def master(n):
    c = Canvas(128, 128)
    m, d = new_mask(128, 128)
    d.polygon(S([(64, 6), (122, 64), (64, 122), (6, 64)]), fill=255)
    c.metal(m, GOLD, 3)
    m, d = new_mask(128, 128)
    d.polygon(S([(64, 18), (110, 64), (64, 110), (18, 64)]), fill=255)
    c.metal(m, CRIMSON, 2, 1.3, 0.6)
    m, d = new_mask(128, 128)
    d.polygon(S(star_pts(64, 70, 24, 10, 5)), fill=255)
    c.metal(m, GOLD, 1.6)
    m, d = new_mask(128, 128)
    for i in range(n):
        a = math.radians(-90 + (i - (n - 1) / 2) * 22)
        x, y = 64 + 34 * math.cos(a), 72 + 34 * math.sin(a)
        d.polygon(S(star_pts(x, y, 5.5, 2.3, 5)), fill=255)
    c.paint(m, (250, 236, 190))
    return c.image()


def master_top(k):
    """Prestige 18-20: onyx hexagon, platinum frame, gold star, k ruby gems; prestige 20 adds a gold laurel."""
    c = Canvas(128, 128)
    r_out = 46 if k == 3 else 58
    if k == 3:
        m, d = new_mask(128, 128)
        for side in (-1, 1):  # laurel: a stem arc with leaf pairs, from the bottom up each side
            stem = []
            for i in range(11):
                t = math.radians(282 + 128 * i / 10)
                a = t if side == 1 else math.pi - t
                stem.append((64 + 55 * math.cos(a), 64 - 55 * math.sin(a)))
            d.line(S(stem), fill=255, width=2 * SS)
            for i in range(9):
                t = math.radians(290 + 118 * i / 8)
                a = t if side == 1 else math.pi - t
                tan = math.atan2(-math.cos(a), -math.sin(a)) + (math.pi if side == -1 else 0)
                for off, tilt in ((4.5, 0.75), (-4.5, -0.75)):
                    x = 64 + (55 + off) * math.cos(a)
                    y = 64 - (55 + off) * math.sin(a)
                    d.polygon(S(leaf(x, y, 12 - i * 0.4, 5, tan + side * tilt)), fill=255)
        c.metal(m, GOLD, 1.4)
    m, d = new_mask(128, 128)
    d.polygon(S(poly_reg(64, 64, r_out, 6, -90)), fill=255)
    c.metal(m, PLAT, 3)
    m, d = new_mask(128, 128)
    d.polygon(S(poly_reg(64, 64, r_out - 10, 6, -90)), fill=255)
    c.metal(m, (30, 30, 36), 2, 1.5, 0.6)
    m, d = new_mask(128, 128)
    d.polygon(S(star_pts(64, 58, r_out * 0.5, r_out * 0.2, 5)), fill=255)
    c.metal(m, GOLD, 1.8)
    m, d = new_mask(128, 128)
    xs = {1: [64], 2: [54, 74], 3: [46, 64, 82]}[k]
    for x in xs:
        d.polygon(S(poly_reg(x, 64 + r_out * 0.50, 7.0, 4, -90)), fill=255)
    c.metal(m, (200, 28, 44), 1.0, 1.6, 0.6)
    return c.image()


def scope(kind):
    W = 720
    s = 2  # scopes drawn at 2x only (large)
    big = W * s
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    r = np.hypot(xx - big / 2, yy - big / 2) / (big / 2)
    R = 0.94
    a = np.zeros((big, big, 4), np.float32)
    # lens: faint tint, darker toward the rim
    t = np.clip((r - 0.55) / (R - 0.55), 0, 1)
    a[..., :3] = np.stack([200 - 140 * t, 210 - 140 * t, 214 - 140 * t], -1)
    a[..., 3] = 18 + 150 * t ** 3
    # tube: black outside, a thin dark-blue reflection ring inside it
    outside = r >= R
    a[outside] = (0, 0, 0, 255)
    ring = np.exp(-((r - R + 0.012) / 0.006) ** 2)
    a[..., :3] = a[..., :3] * (1 - ring[..., None] * 0.6) + np.array([60, 80, 110]) * ring[..., None] * 0.6
    a[..., 3] = np.maximum(a[..., 3], ring * 220 * (~outside) + outside * 255)
    m = Image.new('L', (big, big), 0)
    d = ImageDraw.Draw(m)
    c = big / 2
    u = big / 2 * R  # lens radius in pixels

    def line(x0, y0, x1, y1, wpx):
        d.line([(c + x0 * u, c + y0 * u), (c + x1 * u, c + y1 * u)], fill=255, width=max(1, int(wpx * s)))

    if kind == 'iw5':  # mil-dot cross with thick outer posts
        line(-1, 0, 1, 0, 2)
        line(0, -1, 0, 1, 2)
        for p in (-1, 1):
            line(p * 1.0, 0, p * 0.55, 0, 8)
            line(0, p * 1.0, 0, p * 0.55, 8)
        for i in range(1, 5):
            for p in (-1, 1):
                q = p * i * 0.1
                rr = 0.012
                d.ellipse([c + q * u - rr * u, c - rr * u, c + q * u + rr * u, c + rr * u], fill=255)
                d.ellipse([c - rr * u, c + q * u - rr * u, c + rr * u, c + q * u + rr * u], fill=255)
    elif kind == 'svd':  # chevron with three smaller chevrons below, stadia lines left and right
        def chev(y, size, wpx):
            line(-size, y + size, 0, y, wpx)
            line(0, y, size, y + size, wpx)
        chev(0, 0.07, 3)
        for i in range(1, 4):
            chev(0.12 * i, 0.04, 2)
        for p in (-1, 1):
            line(p * 0.18, 0, p * 0.62, 0, 2)
            for i in range(1, 6):
                x = p * (0.18 + i * 0.08)
                line(x, 0, x, -0.03 if i % 2 else -0.05, 2)
        # rangefinder curve lower left
        pts = []
        for i in range(25):
            x = -0.62 + i * 0.016
            pts.append((c + x * u, c + (0.32 + 0.2 * (1 - (i / 24)) ** 2 * -1 + 0.2) * u))
        d.line(pts, fill=255, width=2 * s)
        line(-0.62, 0.32, -0.62, 0.52, 2)
        line(-0.62, 0.52, -0.236, 0.52, 2)
    else:  # m40a3: duplex with a fine centre, a centre dot and drop marks below
        line(-1, 0, 1, 0, 1.6)
        line(0, -1, 0, 1, 1.6)
        for p in (-1, 1):
            line(p * 1.0, 0, p * 0.4, 0, 10)
            line(0, p * 1.0, 0, p * 0.4, 10)
        rr = 0.008
        d.ellipse([c - rr * u, c - rr * u, c + rr * u, c + rr * u], fill=255)
        for i, wdt in enumerate((0.05, 0.04, 0.035, 0.03), 1):
            y = i * 0.075
            line(-wdt, y, wdt, y, 1.6)
    mk = np.asarray(m, np.float32)[..., None] / 255.0
    a[..., :3] *= (1 - mk)
    a[..., 3:] = a[..., 3:] * (1 - mk) + 255 * mk
    return np.clip(make_dds.resize(a.astype(np.float32), (W, W)), 0, 255)


def hit_marker():
    w, h = 36, 72
    c = Canvas(w, h)
    m, d = new_mask(w, h)
    for sx in (-1, 1):
        for sy in (-1, 1):
            d.line(S([(18 + sx * 5, 18 + sy * 5), (18 + sx * 14, 18 + sy * 14)]), fill=255, width=int(3 * SS))
    c.paint(grow(m, 1.0), (20, 20, 20), 0.85)
    c.paint(m, (255, 255, 255))
    return c.image()


def dome_minimap(stock):
    al = np.asarray(Image.open(stock).convert('RGBA'), np.float32)[..., 3]
    big = 512 * SS
    # the play area: the one large dark region of the alpha (dark patches of ground outside it are dropped)
    low = Image.fromarray(((al < 140) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    best, keep = 0, None
    for y in range(128, 400, 16):
        for x in range(128, 400, 16):
            if low.getpixel((x, y)) == 255 and (keep is None or not keep[y, x]):
                trial = low.copy()
                ImageDraw.floodfill(trial, (x, y), 128)
                region = np.asarray(trial) == 128
                if region.sum() > best:
                    best, keep = region.sum(), region
    seed = Image.fromarray((keep * 255).astype(np.uint8))

    def around(px):  # the play area grown by px pixels, at the drawing size
        g = np.asarray(seed.filter(ImageFilter.MaxFilter(2 * px + 1)).resize((big, big), Image.BILINEAR))
        return g > 127

    A = np.asarray(Image.fromarray(al.astype(np.uint8)).resize((big, big), Image.BICUBIC), np.float32)
    # floor pieces near the play area (rooms of the buildings) and the walls of the buildings around it;
    # the ground outside is left out
    A = np.where(around(50), A, 200.0)
    A = np.where((A < 140) & ~around(16), 200.0, A)
    floor = np.asarray(Image.fromarray(((A < 140) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(9))
                       .filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255.0
    walls = np.asarray(Image.fromarray(((A > 232) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))
                       .filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255.0
    yy, xx = np.mgrid[0:big, 0:big]
    grid = ((xx % (32 * SS) < SS) | (yy % (32 * SS) < SS)).astype(np.float32)
    fine = ((xx % (8 * SS) < SS // 2 + 1) | (yy % (8 * SS) < SS // 2 + 1)).astype(np.float32)
    bg = np.array([18, 30, 48], np.float32)
    img = np.broadcast_to(bg, (big, big, 3)).copy()
    img += fine[..., None] * np.array([6, 10, 16]) + grid[..., None] * np.array([14, 24, 36])
    fl = np.array([40, 74, 112], np.float32)
    img = img * (1 - floor[..., None]) + (fl + grid[..., None] * 14) * floor[..., None]
    img = img * (1 - walls[..., None]) + np.array([196, 228, 246]) * walls[..., None]
    alpha = np.full((big, big, 1), 214, np.float32)
    out = np.concatenate([img, alpha], -1).astype(np.float32)
    return np.clip(make_dds.resize(out, (512, 512)), 0, 255)


def pictures(dome):
    out = {'cardicon_dogtags_1': emblem(), 'iw5_cardtitle_camo_classic': title_band()}
    for n in range(1, 11):
        out[f'iw5_prestige_{n}'] = prestige(n)
    for n in range(1, 8):
        out[f'master_prestige_{n:02d}'] = master(n)
    for n in range(8, 11):
        out[f'master_prestige_{n:02d}'] = master_top(n - 7)
    out['scope_overlay_iw5_720'] = scope('iw5')
    out['scope_overlay_iw5_svd_720'] = scope('svd')
    out['scope_overlay_m40a3_720'] = scope('m40a3')
    out['damage_feedback'] = hit_marker()
    out['compass_map_mp_dome'] = dome_minimap(dome)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--dome-minimap', required=True, help='compass_map_mp_dome.dds from an Unlinker dump of mp_dome')
    p.add_argument('--out', default=os.path.join(HERE, '..', '..', 'console', '_codxe', 'games', 'iw5', 'mods',
                                                  'cx_icons', 'images'))
    p.add_argument('--png', help='also write each picture as a PNG to this folder')
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for name, arr in pictures(a.dome_minimap).items():
        w, h, fmt, levels = NAMES[name]
        assert arr.shape[:2] == (h, w), (name, arr.shape)
        dst = os.path.join(a.out, name + '.dds')
        make_dds.save_dds(arr, dst, fmt, levels)
        if a.png:
            os.makedirs(a.png, exist_ok=True)
            Image.fromarray(make_dds.to_u8(arr), 'RGBA').save(os.path.join(a.png, name + '.png'))
        print(name, *make_dds.info(dst)[:4])


if __name__ == '__main__':
    main()
