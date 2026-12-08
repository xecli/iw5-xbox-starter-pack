"""Offline camo check: renders a weapon view model with its default material and with every stock camo, using the
MW3 camo shader maths, and writes a contact sheet. Needs numpy and Pillow.

    python camo_preview.py --dump <unpacked common_mp> --heron <viewmodel glb> --textures <folder> --out <sheet.png>
                           [--compare viewmodel_l96a1_iw5] [--json <stats.json>]

  --heron     the Heron's whole view rifle (.glb with materials mq/mtl_cx_heron and mq/mtl_cx_heron_glow)
  --textures  the folder with cx_heron_col/nml/spc/cos.png and cx_heron_glow_col.png
  --compare   a stock view model drawn beside it with the same camo (default viewmodel_l96a1_iw5), from the dump

How a pixel is shaded (technique set mq_l_sm_r0c0d0n0s0p0_sat, the stock weapon and camo materials):
    detail = tex(detailMap, uv * detailScale)     the camo pattern (default material: a fine paint grain)
    col    = tex(colorMap, uv)                    alpha = camo weight
    albedo = col.rgb + (detail.rgb - 0.5) * col.a gamma space, not clamped; linear = albedo^2
    normal = normalMap x, y = 4.015748 * c - 2.015748 in the face's tangent frame
    out    = linear * (sun * N.L + ambient) + spec^2 * fresnel(envMapParms) * (sun lobe(gloss) + environment)
The gold camo is the stock gold form: colorMap a flat grey, detailMap the gun's occlusion map at scale 1, the gold
specular map, strong fresnel. The light rig is fixed and neutral; the pictures compare guns and camos, they are not
the game's exact lighting.

Each camo is flagged when, on the Heron's camo-weighted texels, the albedo goes below 0 (the game would square it to
a wrong bright value) on more than 1 % of them, or the camo's contrast is under half of the stock gun's.
"""
import argparse
import json
import math
import os
import struct

import numpy as np
from PIL import Image, ImageDraw

CAMOS = ['classic', 'snow', 'multi', 'd_urban', 'hex', 'choco', 'snake', 'blue', 'red', 'autumn', 'gold', 'marine',
         'winter']
L_DIR = np.array([-0.35, 0.75, 0.56])
L_DIR /= np.linalg.norm(L_DIR)
SUN, AMBIENT = 1.6, 0.25


# ------------------------------------------------------------------ files
def load_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20 + n]), b[20 + n + 8:]


def accessor(j, b, i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}[a['componentType']]
    size = np.dtype(dt).itemsize * nc
    stride = v.get('byteStride') or size
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(b, np.uint8, a['count'] * stride - (stride - size) if a['count'] else 0, off)
    rows = np.lib.stride_tricks.as_strided(raw, (a['count'], size), (stride, 1)) if a['count'] else raw.reshape(0, size)
    return np.ascontiguousarray(rows).view(dt).reshape(a['count'], nc).astype(np.float64)


def image(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0


def mip_chain(img):
    out = [img]
    while min(out[-1].shape[:2]) > 1:
        a = out[-1]
        h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        a = a[:h, :w]
        out.append(0.25 * (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]))
    return out


def sample(chain, uv, lod):
    lv = np.clip(np.round(lod), 0, len(chain) - 1).astype(int)
    out = np.zeros((len(uv), 4), np.float32)
    for k in np.unique(lv):
        m = lv == k
        t = chain[k]
        h, w = t.shape[:2]
        x = uv[m, 0] * w - 0.5
        y = uv[m, 1] * h - 0.5
        x0, y0 = np.floor(x), np.floor(y)
        fx, fy = (x - x0)[:, None], (y - y0)[:, None]
        x0, y0 = x0.astype(int) % w, y0.astype(int) % h
        x1, y1 = (x0 + 1) % w, (y0 + 1) % h
        out[m] = (t[y0, x0] * (1 - fx) * (1 - fy) + t[y0, x1] * fx * (1 - fy) + t[y1, x0] * (1 - fx) * fy
                  + t[y1, x1] * fx * fy)
    return out


# ------------------------------------------------------------------ geometry
def gbuffer(glb, W=520, H=200, ss=2, yaw=24.0, pitch=10.0):
    """the model's right side, a little from the front and above, orthographic. glb positions are glTF space
    (x forward, y up, z = -IW left)"""
    j, b = load_glb(glb)
    mats = [m.get('name', '') for m in j.get('materials', [])]
    P, N, UV, M = [], [], [], []
    for me in j['meshes']:
        for p in me['primitives']:
            if 'indices' not in p or p.get('material') is None:
                continue
            idx = accessor(j, b, p['indices']).astype(int).reshape(-1, 3)
            P.append(accessor(j, b, p['attributes']['POSITION'])[idx])
            N.append(accessor(j, b, p['attributes']['NORMAL'])[idx])
            UV.append(accessor(j, b, p['attributes']['TEXCOORD_0'])[idx])
            M.append(np.full(len(idx), p['material']))
    P, N, UV, M = map(np.concatenate, (P, N, UV, M))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    flip = np.diag([1.0, 1.0, -1.0])            # view from the gun's right side (glTF -z ... IW -y)
    R = rx @ ry @ flip
    Pc, Nc = P @ R.T, N @ R.T
    Wp, Hp = W * ss, H * ss
    lo, hi = Pc.reshape(-1, 3).min(0), Pc.reshape(-1, 3).max(0)
    scale = 0.94 * min(Wp / (hi[0] - lo[0]), Hp / (hi[1] - lo[1]))
    sx = (Pc[..., 0] - (lo[0] + hi[0]) / 2) * scale + Wp / 2
    syy = Hp / 2 - (Pc[..., 1] - (lo[1] + hi[1]) / 2) * scale
    z = Pc[..., 2]
    zbuf = np.full((Hp, Wp), -np.inf)
    tri = np.full((Hp, Wp), -1, np.int64)
    bu = np.zeros((Hp, Wp))
    bv = np.zeros((Hp, Wp))
    x0, y0 = sx[:, 0], syy[:, 0]
    e1x, e1y, e2x, e2y = sx[:, 1] - x0, syy[:, 1] - y0, sx[:, 2] - x0, syy[:, 2] - y0
    det = e1x * e2y - e2x * e1y
    for t in np.nonzero(np.abs(det) > 1e-9)[0]:
        xa, xb = int(max(0, math.floor(sx[t].min()))), int(min(Wp - 1, math.ceil(sx[t].max())))
        ya, yb = int(max(0, math.floor(syy[t].min()))), int(min(Hp - 1, math.ceil(syy[t].max())))
        if xa > xb or ya > yb:
            continue
        xs = np.arange(xa, xb + 1) + 0.5
        ys = np.arange(ya, yb + 1)[:, None] + 0.5
        dx, dy = xs - x0[t], ys - y0[t]
        u = (dx * e2y[t] - dy * e2x[t]) / det[t]
        v = (dy * e1x[t] - dx * e1y[t]) / det[t]
        inside = (u >= 0) & (v >= 0) & (u + v <= 1)
        zz = z[t, 0] + u * (z[t, 1] - z[t, 0]) + v * (z[t, 2] - z[t, 0])
        zb = zbuf[ya:yb + 1, xa:xb + 1]
        win = inside & (zz > zb)
        zb[win] = zz[win]
        tri[ya:yb + 1, xa:xb + 1][win] = t
        bu[ya:yb + 1, xa:xb + 1][win] = u[win]
        bv[ya:yb + 1, xa:xb + 1][win] = v[win]
    cov = tri >= 0
    t = tri[cov]
    u, v = bu[cov][:, None], bv[cov][:, None]
    w0 = 1 - u - v
    uv = UV[t, 0] * w0 + UV[t, 1] * u + UV[t, 2] * v
    n = Nc[t, 0] * w0 + Nc[t, 1] * u + Nc[t, 2] * v
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    dp1, dp2 = Pc[:, 1] - Pc[:, 0], Pc[:, 2] - Pc[:, 0]
    du1, du2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]
    r = du1[:, 0] * du2[:, 1] - du2[:, 0] * du1[:, 1]
    r = np.where(np.abs(r) < 1e-12, 1e-12, r)
    T = (dp1 * du2[:, 1:2] - dp2 * du1[:, 1:2]) / r[:, None]
    B = (dp2 * du1[:, 0:1] - dp1 * du2[:, 0:1]) / r[:, None]
    foot = np.sqrt((np.abs(r) / 2) / np.maximum(np.abs(det) / 2, 1e-9)) * ss
    Tt = T[t] - n * (T[t] * n).sum(1, keepdims=True)
    Tt /= np.linalg.norm(Tt, axis=1, keepdims=True) + 1e-12
    Bt = B[t] - n * (B[t] * n).sum(1, keepdims=True)
    Bt /= np.linalg.norm(Bt, axis=1, keepdims=True) + 1e-12
    return dict(W=Wp, H=Hp, ss=ss, cov=cov, mat=M[t], mats=mats, uv=uv, n=n, t=Tt, b=Bt, foot=foot[t])


# ------------------------------------------------------------------ shading
def shade(gb, materials):
    """materials: material name -> dict(col, nml, spc, det (mip chains), scale, env, camo_weight (bool))"""
    out = np.zeros((gb['cov'].sum(), 3))
    stats = []
    v = np.array([0, 0, 1.0])
    for mi in np.unique(gb['mat']):
        m = gb['mat'] == mi
        mt = materials.get(gb['mats'][mi])
        n = gb['n'][m]
        if mt is None:
            out[m] = 0.02
            continue
        uv, foot = gb['uv'][m], gb['foot'][m]

        def tex(chain, scale=1.0):
            s = float(np.max(scale))
            return sample(chain, uv * scale, np.log2(np.maximum(foot * chain[0].shape[0] * s, 1e-6)))
        col = tex(mt['col'])
        if mt.get('emissive'):
            out[m] = col[:, :3] ** 2 * 1.4
            continue
        if mt.get('nml') is not None:
            nm = tex(mt['nml'])
            dx, dy = nm[:, 0] * 4.015748 - 2.015748, nm[:, 1] * 4.015748 - 2.015748
            n = n + dx[:, None] * gb['t'][m] + dy[:, None] * gb['b'][m]
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        spc = tex(mt['spc']) if mt.get('spc') is not None else np.zeros((m.sum(), 4))
        a = col[:, 3:4]
        if mt.get('det') is not None:
            det = tex(mt['det'], mt['scale'])
            alb = col[:, :3] + (det[:, :3] - 0.5) * a
        else:
            alb = col[:, :3]
        if mt.get('camo_weight'):
            w = a[:, 0] > 0.05
            if w.any():
                stats.append(dict(neg=float((alb[w] < 0).any(1).mean()), contrast=float(alb[w].mean(1).std()),
                                  mean=float(alb[w].mean())))
        lin = alb * alb
        ndl = np.clip(n @ L_DIR, 0, 1)[:, None]
        ndv = np.clip(n @ v, 0, 1)
        rr = 2 * (n @ v)[:, None] * n - v
        gloss = spc[:, 3]
        lobe = np.clip(2.0 ** (((rr @ L_DIR) - 0.99925) * (1.4427 * 2.0 ** (9.37752 * gloss) + 10.0989)), 0, 1)[:, None]
        e = mt['env']
        fres = (e[0] + (e[1] - e[0]) * (1 - ndv) ** e[2])[:, None]
        env = (0.06 + 0.40 * np.clip(rr[:, 1:2] * 0.5 + 0.5, 0, 1) ** 1.5)
        out[m] = lin * (ndl * SUN + AMBIENT) + spc[:, :3] ** 2 * fres * 0.25 * (lobe * SUN + env)
    img = np.full((gb['H'], gb['W'], 3), 0.42)
    img[gb['cov']] = np.clip(out, 0, 1) ** (1 / 2.2)
    ss = gb['ss']
    img = img.reshape(gb['H'] // ss, ss, gb['W'] // ss, ss, 3).mean((1, 3))
    agg = {}
    if stats:
        agg = {k: float(np.mean([s[k] for s in stats])) for k in stats[0]}
    return (img * 255 + 0.5).astype(np.uint8), agg


def material_set(dump, glb_mats, own, camo):
    """the materials of a model with the given camo (None = default). own: image name -> mip chain of the Heron's
    images (used in place of a dump image of the same name)"""
    cache = {}

    def chain(name):
        if name not in cache:
            cache[name] = own[name] if name in own else mip_chain(image(os.path.join(dump, 'images', name + '.dds')))
        return cache[name]
    out = {}
    for name in glb_mats:
        if name.endswith('_glow'):
            out[name] = dict(col=chain('cx_heron_glow_col'), emissive=True)
            continue
        src = own.get('@material:' + name, name)
        if camo:
            src = f'{src}_{camo}'
        p = os.path.join(dump, 'materials', src + '.json')
        if not os.path.exists(p):
            continue
        j = json.load(open(p, encoding='utf8'))
        tx = {t['name']: t['image'] for t in j['textures']}
        ren = own.get('@rename', {})
        tx = {k: ren.get(v, v) for k, v in tx.items()}
        consts = {c['name']: c['literal'] for c in j.get('constants', [])}
        out[name] = dict(col=chain(tx['colorMap']), nml=chain(tx['normalMap']) if 'normalMap' in tx else None,
                         spc=chain(tx['specularMap']) if 'specularMap' in tx else None,
                         det=chain(tx['detailMap']) if 'detailMap' in tx else None,
                         scale=np.array((consts.get('detailScale') or [1, 1])[:2]),
                         env=consts.get('envMapParms') or [0.5, 1.0, 2.0], camo_weight=True)
    return out


def label(img, text):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 7 * len(text), 16], fill=(20, 20, 20))
    d.text((4, 2), text, fill=(240, 240, 240))
    return np.asarray(im)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--dump', required=True)
    p.add_argument('--heron', required=True)
    p.add_argument('--textures', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--compare', default='viewmodel_l96a1_iw5')
    p.add_argument('--json')
    a = p.parse_args()
    own = {f'cx_heron_{k}': mip_chain(image(os.path.join(a.textures, f'cx_heron_{k}.png')))
           for k in ('col', 'nml', 'spc', 'cos', 'glow_col')}
    # The Heron's materials are the stock L96A1 materials with the gun's images replaced by the Heron's (as build.py
    # writes them).
    own['@rename'] = {'weapon_l_96_a1_col': 'cx_heron_col', 'weapon_l_96_a1_nml': 'cx_heron_nml',
                      '~weapon_l_96_a1_spc-rgb&weapo~8180928d': 'cx_heron_spc', 'weapon_l_96_a1_cos': 'cx_heron_cos',
                      'detail_kaki_paint_02': 'detail_black_paint_b'}
    own['@material:mq/mtl_cx_heron'] = 'mq/mtl_weapon_l_96_a1'
    hg = gbuffer(a.heron)
    sg = gbuffer(os.path.join(a.dump, 'model_export', f'{a.compare}_lod0.glb'))
    stock_mats = [m for m in sg['mats']]
    rows, report = [], {}
    for camo in [None] + CAMOS:
        hm = material_set(a.dump, hg['mats'], own, camo)
        heron, hs = shade(hg, hm)
        sm = material_set(a.dump, stock_mats, {}, camo)
        stock, ss_ = shade(sg, sm)
        name = camo or 'default'
        flags = []
        if hs and hs['neg'] > 0.01:
            flags.append(f'albedo below 0 on {hs["neg"]:.1%} of camo texels')
        if camo and camo != 'gold' and hs and ss_ and hs['contrast'] < 0.5 * ss_['contrast']:
            flags.append(f'contrast {hs["contrast"]:.3f} under half of stock {ss_["contrast"]:.3f}')
        report[name] = dict(heron=hs, stock=ss_, flags=flags)
        tag = f'{name}' + ('  FLAG: ' + '; '.join(flags) if flags else '')
        rows.append(np.hstack([label(heron, 'S1 Heron - ' + tag), label(stock, 'stock ' + a.compare + ' - ' + name)]))
    sheet = np.vstack(rows)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    Image.fromarray(sheet).save(a.out, optimize=True)
    if a.json:
        with open(a.json, 'w', encoding='utf8', newline='\n') as f:
            json.dump(report, f, indent=1)
    for k, r in report.items():
        h = r['heron'] or {}
        s = r['stock'] or {}
        print(f'{k:8s} heron mean {h.get("mean", 0):.3f} contrast {h.get("contrast", 0):.3f} below0 '
              f'{h.get("neg", 0):.2%} | stock mean {s.get("mean", 0):.3f} contrast {s.get("contrast", 0):.3f}'
              f'{"  FLAG " + "; ".join(r["flags"]) if r["flags"] else ""}')
    print('camo_preview:', a.out, 'flags:', sum(1 for r in report.values() if r['flags']))


if __name__ == '__main__':
    main()
