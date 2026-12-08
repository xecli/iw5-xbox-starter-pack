"""Paints the cx_reskin textures (futuristic armour on the stock Delta Force and Spetsnaz bodies) from your own dump.

    python paint_reskin.py --dump <Unlinker dump of mp_dome> [--out textures]

  --dump  the folder the OpenAssetTools Unlinker wrote for mp_dome.ff (it holds model_export/, materials/, images/)
  --out   where the PNG files go (default: textures/ next to this file)

Every picture is drawn from scratch in the UV layout of a stock image: the patterns are worked out from the stock
mesh only (where a point sits on the body, which way it faces, which bones move it, how far it is from a UV seam).
No stock pixel is read, so the result is your own art. The stock normal maps are not replaced, so the straps,
pouches and folds of the stock bodies stay.

Looks: allies "Gunmetal" (gunmetal plates, black undersuit, cyan trims, dark gloves with cyan accents); axis "Ember" (charcoal plates,
dark undersuit, glowing orange trims, dark gloves with orange accents, dark visor band over the eyes). Change the colours in LOOKS and
run it again; build.py turns the PNG files into the DDS files the game reads.

The 29 pictures written (colour maps, the specular map of each upper body and of both gloves) are the ones in
images.json: the stock image whose UV layout each is drawn in, its team and its size. build.py lays them out in the
atlas images of the mod's own models (see ATLASES there); the stock images keep their stock pictures.
Needs numpy and Pillow 11.2 or later (pip install numpy pillow).
"""
import argparse
import json
import math
import os
import struct

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

MODELS = {
    'allies': ['mp_body_delta_elite_assault_aa', 'head_delta_elite_a'],
    'axis': ['mp_body_russian_military_lmg_a', 'head_russian_military_aa'],
}
VIEWHANDS = {'allies': 'viewhands_delta', 'axis': 'viewhands_russian_a'}

LOOKS = {
    'allies': dict(name='Gunmetal', plate=(0.20, 0.215, 0.235), suit=(0.10, 0.105, 0.115),
                   gear=(0.13, 0.135, 0.145), trim=(0.10, 0.80, 0.92), wear=(0.46, 0.48, 0.51),
                   visor=(0.03, 0.10, 0.12), mask=(0.07, 0.072, 0.078), plate_spc=(0.18, 0.22),
                   suit_spc=(0.07, 0.05), gear_spc=(0.12, 0.10), layout='grid',
                   glove=(0.10, 0.62, 0.72), balaclava=True, knuckle=(0.15, 0.16, 0.175), glove_trim=(0.30, 0.88, 1.00),
                   g_shell=(0.055, 0.060, 0.068), g_palm=(0.16, 0.165, 0.175), g_guard=(0.14, 0.150, 0.165)),
    'axis': dict(name='Ember', plate=(0.15, 0.145, 0.14), suit=(0.075, 0.072, 0.07), gear=(0.11, 0.105, 0.10),
                 trim=(1.00, 0.45, 0.05), wear=(0.44, 0.42, 0.40), visor=(0.04, 0.022, 0.01),
                 mask=(0.065, 0.062, 0.06), plate_spc=(0.18, 0.22), suit_spc=(0.07, 0.05), gear_spc=(0.12, 0.10),
                 layout='chevron', glow=0.45, visor_h=1.10, eye_spc=0.0,
                 glove=(0.88, 0.40, 0.06), mask_design=True, lens_hi=(0.52, 0.25, 0.04),
                 lens_lo=(0.10, 0.035, 0.01), lens_edge=(1.00, 0.72, 0.28), resp=(0.17, 0.17, 0.18), knuckle=(0.13, 0.125, 0.12), glove_trim=(1.00, 0.55, 0.10),
                 g_shell=(0.062, 0.058, 0.054), g_palm=(0.20, 0.165, 0.125), g_guard=(0.13, 0.125, 0.12)),
}

GROUPS = ['torso', 'pelvis', 'thigh', 'shin', 'foot', 'uarm', 'farm', 'hand', 'head']


# ------------------------------------------------------------------------------------------------ glb ------------
def load_glb(path):
    data = open(path, 'rb').read()
    jlen = struct.unpack_from('<I', data, 12)[0]
    g = json.loads(data[20:20 + jlen])
    off = 20 + jlen
    blen = struct.unpack_from('<I', data, off)[0]
    return g, data[off + 8:off + 8 + blen]


COMP = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def accessor(g, binary, i):
    a = g['accessors'][i]
    bv = g['bufferViews'][a['bufferView']]
    n = NCOMP[a['type']]
    dt = np.dtype('<' + COMP[a['componentType']])
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', dt.itemsize * n)
    raw = np.frombuffer(binary, np.uint8, count=stride * (a['count'] - 1) + dt.itemsize * n, offset=off)
    rows = np.lib.stride_tricks.as_strided(raw, (a['count'], dt.itemsize * n), (stride, 1))
    out = np.ascontiguousarray(rows).view(dt).reshape(a['count'], n).astype(np.float64)
    if a.get('normalized') and a['componentType'] in (5121, 5123):
        out /= 255.0 if a['componentType'] == 5121 else 65535.0
    return out if n > 1 else out[:, 0]


def joint_group(n):
    if n.startswith(('j_hip', 'j_hiptwist')):
        return 'thigh'
    if n.startswith('j_knee'):
        return 'shin'
    if n.startswith(('j_ankle', 'j_ball')):
        return 'foot'
    if n.startswith(('j_shoulder', 'j_shouldertwist')):
        return 'uarm'
    if n.startswith(('j_elbow', 'j_wristtwist')):
        return 'farm'
    if n.startswith(('j_wrist', 'j_index', 'j_mid', 'j_pinky', 'j_ring', 'j_thumb', 'tag_weapon', 'j_gun',
                     'tag_inhand')):
        return 'hand'
    if n.startswith(('j_head', 'j_neck', 'j_jaw', 'j_eye', 'j_helmet', 'j_nvg', 'tag_eye', 'j_collar')):
        return 'head'
    if n in ('pelvis', 'j_mainroot', 'tag_origin', 'tag_sync', 'tag_stowed_hip_rear', 'tag_stowed_hip_le'):
        return 'pelvis'
    return 'torso'


def quat_m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def node_worlds(g):
    nodes = g['nodes']
    parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    cache = {}

    def world(i):
        if i not in cache:
            n = nodes[i]
            m = np.eye(4)
            m[:3, :3] = quat_m(n.get('rotation', [0, 0, 0, 1])) * np.array(n.get('scale', [1, 1, 1]))
            m[:3, 3] = n.get('translation', [0, 0, 0])
            cache[i] = world(parent[i]) @ m if i in parent else m
        return cache[i]
    return {n.get('name', str(i)): world(i) for i, n in enumerate(nodes)}


def load_model(dump, name, attach=None):
    """Triangles of a model's lod0 (glTF frame: x forward, y up, z right) with normals, uvs and bone groups."""
    g, b = load_glb(os.path.join(dump, 'model_export', name + '_lod0.glb'))
    W = node_worlds(g)
    joints = [g['nodes'][i]['name'] for i in g['skins'][0]['joints']]
    jgrp = np.array([GROUPS.index(joint_group(n)) for n in joints])
    M = np.eye(4)
    if attach is not None:  # a head: its vertices are in its j_spine4 frame
        M = attach['j_spine4'] @ np.linalg.inv(W['j_spine4'])
        W = {k: M @ v for k, v in W.items()}
    prims = []
    for mesh in g['meshes']:
        for p in mesh['primitives']:
            a = p['attributes']
            pos = accessor(g, b, a['POSITION']) @ M[:3, :3].T + M[:3, 3]
            nrm = accessor(g, b, a['NORMAL']) @ M[:3, :3].T
            uv = accessor(g, b, a['TEXCOORD_0'])
            J = accessor(g, b, a['JOINTS_0']).astype(int)
            Wt = accessor(g, b, a['WEIGHTS_0'])
            idx = accessor(g, b, p['indices']).astype(int).reshape(-1, 3)
            G = np.zeros((len(pos), len(GROUPS)))
            for k in range(J.shape[1]):
                np.add.at(G, (np.arange(len(pos)), jgrp[J[:, k]]), Wt[:, k])
            prims.append({'mat': g['materials'][p['material']]['name'], 'P': pos[idx], 'N': nrm[idx],
                          'UV': uv[idx], 'G': G[idx]})
    return prims, W


def material(dump, mt):
    p = os.path.join(dump, 'materials', mt + '.json')
    if not os.path.exists(p):
        return None
    j = json.load(open(p))
    return {t['name']: t['image'] for t in j['textures'] if 'name' in t}


# ------------------------------------------------------------------------------------------------ helpers --------
def _hash(ix, iy, iz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFF).astype(np.float32) / 65535.0


def vnoise(p):
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * \
                    (u[..., 2] if dz else 1 - u[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
    return out


def fbm(p, octaves=4):
    s, a, t = 0, 0.5, 0
    for k in range(octaves):
        s = s + a * vnoise(p * (2 ** k) + k * 17.3)
        t += a
        a *= 0.5
    return s / t


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def line(f, c, w, aa):
    return 1 - sstep(w / 2, w / 2 + aa, np.abs(f - c))


def hex_edge(u, v, size):
    p = np.stack([u, v], -1) / size
    r = np.array([1.0, 1.7320508])
    h = r * 0.5
    a = np.mod(p, r) - h
    b = np.mod(p - h, r) - h
    g = np.where(((a * a).sum(-1) < (b * b).sum(-1))[..., None], a, b)
    d = np.maximum(np.abs(g[..., 0]) * 0.5 + np.abs(g[..., 1]) * 0.8660254, np.abs(g[..., 0]))
    return (0.5 - d) * size


def twill(u, v, size):
    p, q = u / size, v / size
    par = (np.floor(p) + np.floor(q)) % 2
    along = np.where(par == 0, p, q)
    return 0.55 + 0.45 * np.clip(np.sin(np.pi * np.mod(along, 1.0)), 0, 1) ** 0.5


def triplanar_uv(P, N):
    ax = np.argmax(np.abs(N), -1)
    x, y, z = P[..., 0], P[..., 1], np.abs(P[..., 2])
    return np.where(ax == 0, z, x), np.where(ax == 1, z, y)


def blur(a, sigma):
    r = int(3 * sigma + 0.5)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    p = np.pad(a, r, mode='edge')
    p = sum(k[i] * p[:, i:i + a.shape[1]] for i in range(2 * r + 1))
    return sum(k[i] * p[i:i + a.shape[0], :] for i in range(2 * r + 1))


def fill_and_edges(cov, arrays, steps=24):
    """Spreads covered texels outward (for the small mip levels) and measures each covered texel's distance to the
    island edge in texels (up to `steps`)."""
    arrays = [a.copy() for a in arrays]
    known = cov.copy()
    for _ in range(steps):
        if known.all():
            break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src = np.roll(known, (dy, dx), (0, 1))
            new = src & ~known
            if new.any():
                for a in arrays:
                    a[new] = np.roll(a, (dy, dx), (0, 1))[new]
                known |= new
    for a in arrays:  # anything still empty: the mean of the covered texels
        if (~known).any():
            a[~known] = a[known].mean(0) if known.any() else 0
    edge = np.zeros(cov.shape, np.float32)
    cur = cov.copy()
    for k in range(steps):
        er = cur & np.roll(cur, 1, 0) & np.roll(cur, -1, 0) & np.roll(cur, 1, 1) & np.roll(cur, -1, 1)
        edge[cur & ~er] = k + 0.5
        cur = er
    edge[cur] = steps
    return arrays, edge


def raster_uv(tris, W, H):
    """tris: list of (UV (T,3,2), attrs (T,3,K), P (T,3,3)). Returns cov, attrs (filled), units per texel, edge
    distance in units."""
    K = tris[0][1].shape[-1]
    A = np.zeros((H, W, K), np.float32)
    D = np.zeros((H, W), np.float32)
    cov = np.zeros((H, W), bool)
    for UV, At, P3 in tris:
        for t in range(len(UV)):
            uv = UV[t] - np.floor(UV[t].mean(0))
            sx, sy = uv[:, 0] * W, uv[:, 1] * H
            x0, y0 = sx[0], sy[0]
            e1x, e1y, e2x, e2y = sx[1] - x0, sy[1] - y0, sx[2] - x0, sy[2] - y0
            det = e1x * e2y - e2x * e1y
            if abs(det) < 1e-9:
                continue
            xa, xb = int(max(0, math.floor(sx.min()))), int(min(W - 1, math.ceil(sx.max())))
            ya, yb = int(max(0, math.floor(sy.min()))), int(min(H - 1, math.ceil(sy.max())))
            if xa > xb or ya > yb:
                continue
            dx = np.arange(xa, xb + 1) + 0.5 - x0
            dy = np.arange(ya, yb + 1)[:, None] + 0.5 - y0
            u = (dx * e2y - dy * e2x) / det
            v = (dy * e1x - dx * e1y) / det
            ins = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1 + 1e-4)
            if not ins.any():
                continue
            val = (1 - u - v)[..., None] * At[t, 0] + u[..., None] * At[t, 1] + v[..., None] * At[t, 2]
            A[ya:yb + 1, xa:xb + 1][ins] = val[ins]
            p = P3[t]
            a3 = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2
            D[ya:yb + 1, xa:xb + 1][ins] = math.sqrt(a3 / max(abs(det) / 2, 1e-9))
            cov[ya:yb + 1, xa:xb + 1][ins] = True
    (A, D), edge_px = fill_and_edges(cov, [A, D])
    dens = float(np.median(D[cov])) if cov.any() else 0.05
    D = np.where(D > 0, D, dens)
    return cov, A, D, edge_px * D


# ------------------------------------------------------------------------------------------------ painting -------
def role_of(mt):
    m = mt.lower()
    if 'lense' in m:
        return None
    if 'eye' in m and 'eyeglass' not in m:
        return 'eye'
    if 'viewmodel' in m and 'alpha' in m:
        return 'vknuckle'
    if 'alpha' in m or 'eyeglass' in m:
        return 'lens'
    if 'viewmodel' in m and 'glove' in m:
        return 'vglove'
    if 'viewmodel' in m and 'sleeve' in m:
        return 'vsleeve'
    if 'headgear' in m:
        return 'helmet'
    if 'head' in m and 'russian_military_head_d' not in m:
        return 'face'
    if any(k in m for k in ('loadout', 'rpg', 'lmg', 'smg', 'shotgun', 'sidearm', 'assault')):
        return 'gear'
    return 'body'


class Land:
    """Landmarks from the body (and head) skeleton, glTF frame."""

    def __init__(self, W, HW=None):
        p = {k: v[:3, 3] for k, v in W.items()}
        g = lambda k, d=None: p[k] if k in p else d  # noqa: E731
        self.hip = g('j_hip_le', np.zeros(3))[1]
        self.knee = g('j_knee_le', np.zeros(3))[1]
        self.ankle = g('j_ankle_le', np.zeros(3))[1]
        self.sp4 = g('j_spine4', np.zeros(3))[1]
        self.neck = g('j_neck', np.zeros(3))[1]
        self.spl = g('j_spinelower', np.zeros(3))[1]
        self.sh, self.el, self.wr = g('j_shoulder_le'), g('j_elbow_le'), g('j_wrist_le')
        self.knuckles = np.array([p[k] for k in p if k.startswith(('j_index_', 'j_mid_', 'j_ring_', 'j_pinky_'))
                                  and k.endswith('_1')])
        self.wrists = np.array([p[k] for k in ('j_wrist_le', 'j_wrist_ri') if k in p])
        self.hands = []
        for sd in ('le', 'ri'):
            if 'j_wrist_' + sd not in p:
                continue
            ch = {}
            for f in ('index', 'mid', 'ring', 'pinky', 'thumb'):
                ks = sorted(k for k in p if k.startswith(f'j_{f}_{sd}_') and k[-1].isdigit())
                if len(ks) >= 3:
                    j = [p[k] for k in ks[:3]]
                    d = j[2] - j[1]
                    ch[f] = j + [j[2] + d * 0.85]  # fingertip: the last bone continued
            if len(ch) == 5:
                self.hands.append(hand_frame(p['j_wrist_' + sd], ch))
        if HW is not None:
            hp = {k: v[:3, 3] for k, v in HW.items()}
            self.head = hp['j_head']
            eyes = [hp[k] for k in ('j_eyeball_le', 'j_eyeball_ri') if k in hp]
            self.eye = np.mean(eyes, 0) if eyes else hp['j_head'] + np.array([3.0, 1.0, 0])
            self.eye_half = (abs(eyes[0][2] - eyes[1][2]) / 2) if len(eyes) == 2 else 1.3


def hand_frame(w, ch):
    """Axes of one hand from its joints: fwd (wrist to knuckles), across (little finger to index), back (the side
    away from the curl of the fingers: the back of the hand)."""
    mcp = np.array([ch[f][0] for f in ('index', 'mid', 'ring', 'pinky')])
    fwd = mcp.mean(0) - w
    L = np.linalg.norm(fwd)
    fwd = fwd / L
    across = ch['index'][0] - ch['pinky'][0]
    across = across - fwd * (across @ fwd)
    span = np.linalg.norm(across)
    across = across / span
    n = np.cross(fwd, across)
    curl = np.mean([(ch[f][2] - ch[f][0]) @ n for f in ('index', 'mid', 'ring', 'pinky')])
    back = -n if curl > 0 else n
    return dict(w=w, ch=ch, mcp=mcp, fwd=fwd, across=across, back=back, L=L, span=span,
                vc=float(np.mean((mcp - w) @ across)))


def _seg(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    o = P - (a + t[..., None] * ab)
    d = np.linalg.norm(o, axis=-1)
    return t, d, o / np.maximum(d, 1e-6)[..., None], float(np.linalg.norm(ab))


def glove_layer(P, N, D, L, look):
    """Tactical glove: dark synthetic shell, grey synthetic-suede palm with silicone grip dots, moulded knuckle
    guards and finger pads, a back-of-hand plate with a thin team-colour inlay, suede fingertip caps, stitched side
    seams and a neoprene cuff with a hook-and-loop strap whose pull tab is in the team colour. Every shape is placed
    from the finger, thumb and wrist joints of the skeleton the picture belongs to."""
    aa = D * 1.2
    sh = P.shape[:2]
    shell = np.array(look.get('g_shell', (0.06, 0.062, 0.068)))
    palm_c = np.array(look.get('g_palm', (0.17, 0.17, 0.175)))
    guard = np.array(look.get('g_guard', (0.12, 0.125, 0.135)))
    accent = np.array(look['glove_trim'])
    n_lo = fbm(P * 1.6, 3)
    n_hi = fbm(P * 9.0, 2)
    tu, tv = triplanar_uv(P, N)
    knit = 0.93 + 0.07 * twill(tu, tv, 0.045)
    if not L.hands:  # no finger joints: plain shell
        col = shell * knit[..., None] * (0.95 + 0.1 * n_lo)[..., None]
        return col, np.full(sh, 0.06), np.full(sh, 0.10)
    # nearest hand per point
    dw = np.stack([np.linalg.norm(P - h['w'], axis=-1) for h in L.hands], -1)
    hid = np.argmin(dw, -1)
    pick = lambda vals: np.choose(hid, vals) if len(vals) > 1 else vals[0]  # noqa: E731

    per = []
    for h in L.hands:
        fwd, acr, back, w = h['fwd'], h['across'], h['back'], h['w']
        u = (P - w) @ fwd / h['L']            # 0 at the wrist, 1 at the knuckles
        v = ((P - w) @ acr - h['vc']) / h['span']   # across the back, 0 in the middle
        nb = N @ back                         # +1 back of the hand, -1 palm
        # fingers: nearest bone of the four fingers and the thumb
        best_d = np.full(sh, 1e9); dors = np.zeros(sh); seg_t = np.zeros(sh); seg_k = np.zeros(sh, int)
        seg_len = np.ones(sh); fing = np.zeros(sh, int)
        for fi, f in enumerate(('index', 'mid', 'ring', 'pinky', 'thumb')):
            j = h['ch'][f]
            ax = acr if f != 'thumb' else np.cross(back, (j[1] - j[0]) / np.linalg.norm(j[1] - j[0]))
            for k in range(3):
                t, d, oh, ln = _seg(P, j[k], j[k + 1])
                s_dir = (j[k + 1] - j[k]) / ln
                dk = np.cross(s_dir, ax)
                dk = dk / max(np.linalg.norm(dk), 1e-6)
                if k == 0:
                    sgn = 1.0 if dk @ back >= 0 else -1.0
                dk = dk * sgn
                m = d < best_d
                best_d = np.where(m, d, best_d); dors = np.where(m, oh @ dk, dors); seg_t = np.where(m, t, seg_t)
                seg_k = np.where(m, k, seg_k); seg_len = np.where(m, ln, seg_len); fing = np.where(m, fi, fing)
        per.append(dict(u=u, v=v, nb=nb, fd=best_d, dors=dors, t=seg_t, k=seg_k, ln=seg_len, fing=fing,
                        span=h['span'], L=h['L']))
    g = {key: pick([q[key] for q in per]) for key in per[0]}
    u, v, nb = g['u'], g['v'], g['nb']
    t, k, ln, dors, fing = g['t'], g['k'], g['ln'], g['dors'], g['fing']
    Lh = pick([np.full(sh, q['L']) for q in per])

    # finger membership: past the knuckle line and near a finger bone (the thumb counts from its base)
    on_f = sstep(0.92, 1.02, u) * (fing < 4) + (fing == 4) * sstep(0.35, 0.65, np.where(k > 0, 1.0, t))
    on_f = np.clip(on_f, 0, 1)
    back_s = np.where(on_f > 0.5, dors, nb)   # back-ness on fingers from the bone, on the hand from the normal

    # base: shell on the back, suede on the palm, seam between
    palm = sstep(-0.05, -0.25, back_s)
    col = shell * knit[..., None] * (0.94 + 0.10 * n_lo)[..., None]
    suede = palm_c * (0.90 + 0.12 * n_hi)[..., None] * (0.95 + 0.08 * n_lo)[..., None]
    col = col * (1 - palm[..., None]) + suede * palm[..., None]
    sr = 0.07 * (1 - palm) + 0.035 * palm
    gl = 0.12 * (1 - palm) + 0.05 * palm

    # silicone grip dots on the palm and the finger pads
    hx = hex_edge(tu, tv, 0.20)
    dots = sstep(0.045 + aa, 0.045 - aa, 0.10 - hx) * palm * (1 - sstep(-0.4, -0.2, u))
    col = col * (1 - 0.55 * dots[..., None])
    sr = sr + 0.10 * dots
    gl = gl + 0.30 * dots

    # fingertip caps (suede all round the last bone), with a seam
    tip_s = ((t - 0.30) * ln) * (k == 2) - 9 * (k != 2)
    cap = sstep(-aa, aa, tip_s) * on_f
    col = col * (1 - cap[..., None]) + suede * cap[..., None]
    sr = sr * (1 - cap) + 0.035 * cap
    gl = gl * (1 - cap) + 0.05 * cap
    seam = np.maximum(line(tip_s, 0, 0.05, aa) * on_f, line(back_s, -0.15, 0.05, aa) * (1 - cap))
    col = col * (1 - 0.55 * seam[..., None])
    # stitching beside the seams: short light dashes
    q = (P @ np.array([0.57, 0.57, 0.57]))
    dash = sstep(0.2, 0.5, np.sin(q * 2 * np.pi / 0.13))
    st = np.maximum(line(tip_s, 0.07, 0.025, aa) * on_f, line(back_s, -0.05, 0.025, aa) * (1 - cap)) * dash
    col = col * (1 - st[..., None]) + (shell + 0.20) * st[..., None]

    # moulded pads on the back of the first two finger bones
    r = 0.40
    pad_s = np.minimum((dors - 0.45) * r, np.minimum(t - 0.18, 0.84 - t) * ln) - 9 * (k == 2) - 9 * (fing == 4) * (k == 0)
    pad = sstep(-aa, aa, pad_s) * on_f
    gd = guard * (0.93 + 0.12 * n_lo)[..., None]
    col = col * (1 - pad[..., None]) + gd * pad[..., None]
    rim = line(pad_s, 0.0, 0.05, aa) * on_f
    col = col * (1 - 0.6 * rim[..., None])
    sr = sr * (1 - pad) + 0.16 * pad
    gl = gl * (1 - pad) + 0.30 * pad

    # knuckle guard: a moulded bar over the four knuckles, one bump per knuckle
    kb = np.minimum.reduce([(0.25 - np.abs(u - 1.0)) * Lh, (0.62 - np.abs(v)) * 3.0, (nb - 0.15) * 1.2])
    kn = sstep(-aa, aa, kb) * (1 - on_f * (k > 0))
    col = col * (1 - kn[..., None]) + gd * kn[..., None]
    col = col * (1 - 0.6 * line(kb, 0.0, 0.05, aa) * (kb > -0.2))[..., None]
    sr = sr * (1 - kn) + 0.16 * kn
    gl = gl * (1 - kn) + 0.32 * kn

    # back plate: a tapered shield over the back of the hand, groove and team-colour inlay
    half = 0.30 + 0.12 * np.clip((u - 0.30) / 0.42, 0, 1)
    bp = np.minimum.reduce([(u - 0.30) * Lh, (0.72 - u) * Lh, (half - np.abs(v)) * 3.0, (nb - 0.30) * 1.2])
    plate = sstep(-aa, aa, bp)
    col = col * (1 - plate[..., None]) + gd * plate[..., None]
    col = col * (1 - 0.65 * line(bp, 0.0, 0.06, aa) * (bp > -0.2))[..., None]
    sr = sr * (1 - plate) + 0.18 * plate
    gl = gl * (1 - plate) + 0.34 * plate
    if look.get('layout') == 'chevron':   # a chevron pointing at the fingers
        cv = (u - 0.42) * Lh - np.abs(v) * 3.0 * 0.55
        inl = line(cv, 0.0, 0.07, aa) * sstep(-aa, aa, bp - 0.12)
    else:                                 # two parallel bars along the hand
        inl = np.maximum(line(v * 3.0, 0.32, 0.07, aa), line(v * 3.0, -0.32, 0.07, aa)) * sstep(-aa, aa, bp - 0.15)
    col = col * (1 - inl[..., None]) + accent * inl[..., None]
    sr = sr * (1 - inl) + 0.20 * inl
    gl = gl * (1 - inl) + 0.40 * inl

    # cuff: neoprene (ribbed), a hook-and-loop strap across the back, the pull tab in the team colour
    cu = u * Lh   # distance from the wrist along the hand
    cuff = sstep(-0.20 + aa, -0.20 - aa, cu)
    rib = 0.92 + 0.08 * np.sin(cu * 2 * np.pi / 0.12)
    neo = shell * 0.85 * rib[..., None] * (0.95 + 0.08 * n_lo)[..., None]
    col = col * (1 - cuff[..., None]) + neo * cuff[..., None]
    sr = sr * (1 - cuff) + 0.05 * cuff
    gl = gl * (1 - cuff) + 0.10 * cuff
    sp = np.minimum.reduce([(-0.35 - cu), (cu + 1.15), (nb + 0.35) * 1.5])
    strap = sstep(-aa, aa, sp)
    col = col * (1 - strap[..., None]) + (guard * 0.9 * knit[..., None]) * strap[..., None]
    col = col * (1 - 0.6 * line(sp, 0.0, 0.05, aa) * (sp > -0.2))[..., None]
    tab = sstep(-aa, aa, np.minimum.reduce([sp - 0.06, (v * 3.0 - 0.62) * 0.8, (0.98 - v * 3.0) * 0.8])) * strap
    col = col * (1 - tab[..., None]) + accent * 0.85 * tab[..., None]
    sr = sr * (1 - strap) + 0.10 * strap + 0.08 * tab
    gl = gl * (1 - strap) + 0.18 * strap + 0.15 * tab
    tl = line(cu, -0.20, 0.05, aa)
    col = col * (1 - tl[..., None]) + accent * tl[..., None]
    sr = sr * (1 - tl) + 0.18 * tl
    gl = gl * (1 - tl) + 0.40 * tl
    return col, sr, gl


def knuckle_overlay(P):
    """The Delta viewhands' see-through shell over the back of the hand: our own faint scuffs (alpha 0.04-0.30)."""
    sc = sstep(0.55, 0.80, fbm(P * 2.2, 4))
    col = np.broadcast_to(np.array([0.32, 0.33, 0.34]), P.shape[:2] + (3,)) * (0.9 + 0.2 * fbm(P * 7, 2))[..., None]
    return col, 0.04 + 0.26 * sc


def face_mask(base, sr, gl, trim, P, N, D, L, look):
    """Axis helmet mask on the face picture: an amber visor band over the eyes (bright edge, glow towards its middle),
    a respirator below it (dark grey panel, centre and cross seams, two filter discs with orange rims) and a chin
    plate. Everything is placed from the eye joints of the head skeleton."""
    aa = D * 1.2
    y, z = P[..., 1], P[..., 2]
    az = np.abs(z)
    ey = y - L.eye[1]
    front = sstep(-0.15, 0.15, N[..., 0])
    trim = np.zeros_like(trim)
    # visor band: wraps the face, rises a little towards the temples, notch over the nose bridge
    mid = 0.05 + 0.06 * az * az
    half = 0.80 - 0.18 * sstep(0.6, 0.0, az)
    s_v = np.minimum.reduce([half - np.abs(ey - mid), (L.eye_half + 2.3) - az, (N[..., 0] + 0.25) * 4])
    v = sstep(-aa, aa, s_v)
    glow = np.clip(s_v / 0.7, 0, 1) ** 1.6
    lens = np.array(look['lens_lo']) + (np.array(look['lens_hi']) - np.array(look['lens_lo'])) * glow[..., None]
    streak = line(ey - mid + 0.45 * z, 0.25, 0.22, aa) * 0.35 + line(ey - mid + 0.45 * z, -0.15, 0.08, aa) * 0.25
    lens = lens + streak[..., None] * np.array([1.0, 0.85, 0.7]) * 0.5  # painted reflection streaks on the glass
    gap = line(s_v, -0.10, 0.10, aa)
    edge = line(s_v, 0.04, 0.07, aa)
    # respirator
    hw = 2.0 + 0.30 * (ey + 1.9)
    s_r = np.minimum.reduce([-1.75 - ey, ey + 4.45, hw - az]) * front
    r = sstep(-aa, aa, s_r)
    seam = (line(az, 0.0, 0.06, aa) + line(ey, -3.25, 0.05, aa)) * sstep(0.05, 0.12, s_r)
    bevel = line(s_r, 0.08, 0.08, aa)
    rd = np.sqrt((ey + 3.05) ** 2 + (az - 1.30) ** 2)
    disc = sstep(0.58 + aa, 0.58 - aa, rd) * front
    ring = line(rd, 0.52, 0.07, aa) * front
    ang = np.arctan2(ey + 3.05, az - 1.30)
    slots = (np.cos(ang * 8) > 0.6) * sstep(0.45, 0.1, rd) * sstep(0.08, 0.15, rd) * disc
    # chin plate
    s_c = np.minimum.reduce([-4.55 - ey, ey + 5.35, (1.7 + 0.4 * (ey + 4.55)) - az]) * front
    c = sstep(-aa, aa, s_c)
    cb = line(s_c, 0.06, 0.07, aa)
    resp = np.array(look['resp'])
    steel = np.array(look['plate']) * 1.35
    out = base.copy()
    out = out * (1 - r[..., None]) + resp * r[..., None]
    out = out * (1 - 0.6 * seam[..., None]) + 0.10 * bevel[..., None]
    out = out * (1 - disc[..., None]) + (resp * 0.55) * disc[..., None]
    out = out * (1 - 0.7 * slots[..., None])
    out = out * (1 - c[..., None]) + steel * c[..., None] + 0.08 * cb[..., None]
    out = out * (1 - v[..., None]) + lens * v[..., None]
    out = out * (1 - gap[..., None] * 0.8)
    out = out * (1 - edge[..., None]) + np.array(look['lens_edge']) * edge[..., None]
    sr = sr * (1 - r) + 0.14 * r
    gl = gl * (1 - r) + 0.18 * r
    sr = sr * (1 - c) + 0.22 * c
    gl = gl * (1 - c) + 0.30 * c
    sr = sr * (1 - v) + 0.60 * v
    gl = gl * (1 - v) + 0.88 * v
    trim = np.maximum(ring, 0)  # orange filter rims, drawn with the trim colour (and glow) by paint()
    return out, sr, gl, trim


def balaclava(base, sr, P, N, D, L):
    """Allies balaclava: a stitched centre seam front and back, a seam under the chin and a small mouth vent."""
    aa = D * 1.2
    y, z = P[..., 1], P[..., 2]
    az = np.abs(z)
    ey = y - L.eye[1]
    front = sstep(-0.1, 0.2, N[..., 0])
    seam = line(az, 0.0, 0.05, aa) * (ey < -0.9) + line(ey, -4.9 + 0.25 * az, 0.05, aa) * (az < 3.0)
    stitch = seam * (np.mod(y * 4.0 + az * 4.0, 1.0) < 0.5)
    vent = (np.mod((ey + 3.0) * 6.0, 1.0) < 0.45) * sstep(0.62, 0.55, np.abs(ey + 3.0)) *         sstep(0.95, 0.85, az) * front
    out = base * (1 - 0.55 * seam[..., None]) + 0.05 * stitch[..., None]
    out = out * (1 - 0.6 * vent[..., None])
    sr = sr + 0.05 * vent
    return out, sr


def paint(role, A, D, edge, L, look):
    """Colour (0..1, HxWx3) and specular (rgb spec level, alpha gloss, HxWx4) of one image."""
    P, N, G = A[..., 0:3], A[..., 3:6], A[..., 6:6 + len(GROUPS)]
    N = N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9)
    aa = D * 1.2
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    az = np.abs(z)
    gi = {g: G[..., i] for i, g in enumerate(GROUPS)}
    plate_c, suit_c, gear_c = (np.array(look[k]) for k in ('plate', 'suit', 'gear'))
    trim_c, wear_c, visor_c = (np.array(look[k]) for k in ('trim', 'wear', 'visor'))
    sh = P.shape[:2]
    n_lo = fbm(P * 0.18, 3)
    n_hi = fbm(P * 1.7 + 5.0, 4)
    tu, tv = triplanar_uv(P, N)
    plate = np.zeros(sh, np.float32)
    pd = np.full(sh, 9.0, np.float32)
    trim = np.zeros(sh, np.float32)
    groove = np.zeros(sh, np.float32)
    if role in ('body', 'helmet', 'vsleeve'):
        if role == 'helmet':
            s = np.full(sh, 3.0, np.float32)
        elif role == 'vsleeve':  # first-person sleeve: a plate on the top of the forearm
            s = np.minimum((N[..., 1] - 0.35) * 3.0, (L.wr[0] - 1.2) - x)
        else:
            torso = gi['torso'] + 0.5 * gi['pelvis'] * (y > L.spl)
            s_t = (torso - 0.55) * 6.0 + np.minimum(L.neck - 0.6 - y, 9)
            s_t = np.minimum(s_t, y - (L.hip - 1.0))
            fwd_leg = N[..., 0]
            out_arm = N[..., 1] * 0.6 + np.sign(z) * N[..., 2] * 0.8
            s_th = np.minimum.reduce([(gi['thigh'] - 0.5) * 6, (fwd_leg - 0.30) * 3.0, y - (L.knee + 3.0),
                                      (L.hip - 2.5) - y])
            s_sh = np.minimum.reduce([(gi['shin'] + gi['thigh'] * (y < L.knee + 2) - 0.5) * 6,
                                      (fwd_leg - 0.25) * 3.0, y - (L.ankle + 2.5), (L.knee + 2.2) - y])
            Pf = np.stack([x, y, az], -1)
            fold = lambda q: np.array([q[0], q[1], abs(q[2])])  # noqa: E731
            el, wr, shp = fold(L.el), fold(L.wr), fold(L.sh)
            tt = (Pf - el) @ (wr - el) / ((wr - el) @ (wr - el))
            s_fa = np.minimum.reduce([(gi['farm'] - 0.45) * 6, (out_arm - 0.15) * 2.6, (tt - 0.12) * 10,
                                      (0.80 - tt) * 10])
            t2 = (Pf - shp) @ (el - shp) / ((el - shp) @ (el - shp))
            s_ua = np.minimum.reduce([(gi['uarm'] + gi['torso'] * 0.3 - 0.45) * 6, (out_arm - 0.05) * 2.6,
                                      (0.45 - t2) * 10, (t2 + 0.6) * 10])
            s_ft = np.minimum((gi['foot'] - 0.5) * 6, (L.ankle + 1.0) - y + 2)
            s = np.maximum.reduce([s_t, s_th, s_sh, s_fa, s_ua, s_ft])
        pd = s
        plate = sstep(-aa, aa, s)
        groove = np.maximum(groove, line(s, 0.0, 0.10, aa) * (s > -0.3))
        tw = 0.11 if look['layout'] == 'grid' else 0.08
        trim = np.maximum(trim, line(s, 0.32, tw, aa) * (role in ('body', 'vsleeve')) * (gi['torso'] < 0.5))
        if role == 'body':
            on_t = (gi['torso'] > 0.5)
            if look['layout'] == 'grid':
                pl = np.maximum.reduce([line(y, L.sp4 - 2.2, 0.12, aa), line(y, L.sp4 + 3.8, 0.12, aa),
                                        line(y, L.sp4 - 7.0, 0.12, aa), line(az, 6.2, 0.12, aa) * (y < L.sp4 + 1),
                                        line(az, 3.1, 0.10, aa) * (y < L.sp4 + 3.8),
                                        line(az, 0.0, 0.10, aa) * (x < 0)])
                tr = np.maximum(line(y, L.sp4 + 2.6, 0.12, aa) * (x > 0) * (az < 5.5),
                                line(az, 0.45, 0.09, aa) * (x < -2) * (y > L.spl))
            else:
                ch = y - 0.55 * az
                pl = np.maximum.reduce([line(ch, L.sp4 - 3.5, 0.10, aa), line(ch, L.sp4 + 0.5, 0.10, aa),
                                        line(ch, L.sp4 - 7.5, 0.10, aa), line(az, 0.0, 0.10, aa) * (x < 0)])
                tr = np.maximum(line(ch, L.sp4 + 1.4, 0.09, aa) * (az < 6.5),
                                line(az, 4.0, 0.08, aa) * (y > L.sp4 + 1) * (x > 0))
            groove = np.maximum(groove, pl * on_t * plate)
            trim = np.maximum(trim, tr * on_t * plate)
        elif role == 'helmet':
            hy = y - L.head[1]
            groove = np.maximum.reduce([groove, line(hy, 2.3, 0.10, aa), line(az, 0.0, 0.10, aa) * (hy > 2.5)])
            trim = np.maximum(trim, line(hy, 1.5, 0.09, aa) * (az > 2.0))
    visor = None
    if role == 'face':
        ey = y - L.eye[1]
        curve = 0.10 * az * az
        s_v = np.minimum.reduce([look.get('visor_h', 0.85) - np.abs(ey + 0.10 - curve * 0.5 + 0.25 * (ey < 0)),
                                 (N[..., 0] + 0.15) * 3, (L.eye_half + 2.6) - az])
        visor = sstep(-aa, aa, s_v)
        trim = np.maximum(trim, line(s_v, -0.12, 0.08, aa) * (az < L.eye_half + 2.7) * (N[..., 0] > -0.1))
    trim = trim * (1 - sstep(0.3, 0.6, gi['hand']))
    soft = 1 - plate
    if role == 'gear':
        base = gear_c * (0.92 + 0.16 * twill(tu, tv, 0.22))[..., None]
        sr = np.full(sh, look['gear_spc'][0])
        gl = np.full(sh, look['gear_spc'][1])
        base = base * (0.85 + 0.15 * sstep(0.0, 0.35, edge))[..., None]
    elif role == 'eye' and look.get('mask_design'):
        base = np.broadcast_to(np.array(look['lens_hi']) * 0.85, sh + (3,)).copy()
        sr = np.full(sh, 0.55)
        gl = np.full(sh, 0.85)
    elif role in ('eye', 'lens'):
        base = np.broadcast_to(visor_c, sh + (3,)).copy()
        sr = np.full(sh, look.get('eye_spc', 0.15) if role == 'eye' else 0.35)
        gl = np.full(sh, 0.75)
    elif role == 'vglove':
        base, sr, gl = glove_layer(P, N, D, L, look)
    elif role == 'vknuckle':
        base, _ = knuckle_overlay(P)
        sr = np.full(sh, 0.08)
        gl = np.full(sh, 0.15)
    else:
        he = hex_edge(tu, tv, 0.42)
        weave = 0.90 + 0.10 * sstep(0.0, 0.05, he)
        suit = (np.array(look['mask']) if role == 'face' else suit_c) * weave[..., None]
        pl_col = np.broadcast_to(plate_c, sh + (3,)) * (0.92 + 0.16 * n_lo)[..., None]
        base = pl_col * plate[..., None] + suit * soft[..., None]
        sr = look['plate_spc'][0] * plate + look['suit_spc'][0] * soft + 0.03 * (1 - weave) * soft
        gl = look['plate_spc'][1] * plate + look['suit_spc'][1] * soft
        if visor is not None and look.get('mask_design'):
            base, sr, gl, trim = face_mask(base, sr, gl, trim, P, N, D, L, look)
        elif visor is not None:
            base = base * (1 - visor[..., None]) + visor_c * visor[..., None]
            sr = sr * (1 - visor) + 0.55 * visor
            gl = gl * (1 - visor) + 0.78 * visor
            if look.get('balaclava'):
                base, sr = balaclava(base, sr, P, N, D, L)
    if role not in ('eye', 'lens', 'vglove', 'vknuckle'):
        bevel = line(pd, 0.22, 0.14, aa) * plate
        base = base * (1 - 0.70 * groove[..., None]) + 0.10 * bevel[..., None] * wear_c
        sr = sr * (1 - 0.6 * groove) + 0.06 * bevel
        near = np.maximum.reduce([line(pd, 0.15, 0.55, aa), groove, sstep(0.45, 0.0, edge) * 0.8]) * plate
        chips = sstep(0.60, 0.68, n_hi) * near
        base = base * (1 - chips[..., None]) + wear_c * chips[..., None]
        sr = sr * (1 - chips) + 0.30 * chips
        gl = gl * (1 - chips) + 0.25 * chips
        if look.get('glow'):
            sig = max(1.0, 0.14 / float(np.median(D)))
            halo = np.clip(blur(trim, sig) * 1.6, 0, 1) * look['glow']
            base = base * (1 - halo[..., None]) + (base + trim_c * 0.55) * halo[..., None]
        base = base * (1 - trim[..., None]) + trim_c * trim[..., None]
        sr = sr * (1 - trim) + 0.18 * trim
        gl = gl * (1 - trim) + 0.40 * trim
        if role == 'body' and 'glove' in look:  # third-person hands: the same gloves as in first person
            hand = sstep(0.45, 0.65, gi['hand'])
            gc, gs, gg = glove_layer(P, N, D, L, look)
            base = base * (1 - hand[..., None]) + gc * hand[..., None]
            sr = sr * (1 - hand) + gs * hand
            gl = gl * (1 - hand) + gg * hand
        base = base * ((0.94 + 0.08 * n_lo) * (1 - 0.10 * sstep(10, 0, y)))[..., None]
    col = np.clip(base, 0, 1).astype(np.float32)
    spc = np.zeros(sh + (4,), np.float32)
    spc[..., 0:3] = np.clip(sr, 0, 1)[..., None]
    spc[..., 3] = np.clip(gl, 0, 1)
    return col, spc


def paint_set(dump, team, wanted):
    """{stock image name: HxWx4 float} for every wanted image the team's models use."""
    look = LOOKS[team]
    body, BW = load_model(dump, MODELS[team][0])
    head, HW = load_model(dump, MODELS[team][1], attach=BW)
    vh, VW = load_model(dump, VIEWHANDS[team])
    jobs = []
    for prims, L in ((body + head, Land(BW, HW)), (vh, Land(VW))):
        by = {}
        for pr in prims:
            role = role_of(pr['mat'])
            tex = material(dump, pr['mat']) if role else None
            if not tex or 'colorMap' not in tex:
                continue
            by.setdefault((tex['colorMap'], tex.get('specularMap'), role), []).append(pr)
        jobs += [(k, v, L) for k, v in by.items()]
    out = {}
    for (col_im, spc_im, role), ps, L in jobs:
        if col_im not in wanted and spc_im not in wanted:
            continue
        W, H = wanted.get(col_im, {}).get('size') or wanted[spc_im]['paint_size']
        tris = [(p['UV'], np.concatenate([p['P'], p['N'], p['G']], -1), p['P']) for p in ps]
        cov, A, D, edge = raster_uv(tris, W, H)
        col, spc = paint(role, A, D, edge, L, look)
        if col_im in wanted:
            a = np.full(col.shape[:2], 0.88 if role == 'lens' else 1.0, np.float32)
            if role == 'vknuckle':
                a = knuckle_overlay(A[..., 0:3])[1].astype(np.float32)
            out[col_im] = np.concatenate([col, a[..., None]], -1)
        if spc_im in wanted:
            sw, shh = wanted[spc_im]['size']
            im = Image.fromarray((spc * 255 + 0.5).astype(np.uint8), 'RGBA')
            if (sw, shh) != (W, H):
                im = im.resize((sw, shh), Image.BOX)
            out[spc_im] = np.asarray(im).astype(np.float32) / 255
    return out


def file_name(image):
    return image.replace('&', '+') + '.png'


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--dump', required=True)
    p.add_argument('--out', default=os.path.join(HERE, 'textures'))
    a = p.parse_args()
    manifest = json.load(open(os.path.join(HERE, 'images.json')))
    os.makedirs(a.out, exist_ok=True)
    done = []
    for team in ('allies', 'axis'):
        wanted = {k: v for k, v in manifest.items() if v['team'] == team}
        for k, v in wanted.items():
            v['size'] = tuple(v['size'])
            v['paint_size'] = tuple(v.get('paint_size', v['size']))
        got = paint_set(a.dump, team, wanted)
        for k in wanted:
            if k not in got:
                raise SystemExit(f'{k}: no model of team {team} uses this image (wrong dump?)')
            Image.fromarray((np.clip(got[k], 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(
                os.path.join(a.out, file_name(k)))
            done.append(k)
    print(f'{len(done)} pictures written to {a.out}')


if __name__ == '__main__':
    main()
