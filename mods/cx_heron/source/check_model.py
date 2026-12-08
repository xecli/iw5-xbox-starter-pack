"""Offline model and image checks for own-made weapon models, used by ../build.py.

surfaces(path)   OAT console xmodelsurfs (X5XS, XModelSurfsDumperIW5Xenon.cpp layout): per surface flags, stride,
                 vertex/triangle counts, |N|, |T|, N.T, binormal signs, colours, and the tangent frame against the UV
                 gradients (stock: T along +dP/du and (N x T) * sign along +dP/dv on 99.5-100 % of corners; vertex
                 layout: BE16 x,y,z * scale, BE16 sign, DEC3N normal, DEC3N tangent, half u, half v, [colour]).
outward(glb)     every closed part (vertices welded by position) of a glb: vertex normals agree with the winding and
                 point out of the solid (generalised winding number just outside ~0, just inside ~1).
mips(dds)        mean RGBA of every mip level (texconv to R8G8B8A8); a level whose RGB mean is far from level 0's
                 (e.g. black) is reported: a colour map whose smaller levels are all black looks wrong at a distance.
surface_info(x)  the per-surface half floats at the end of an OAT console xmodel file (physPreset and physCollmap
                 null), or None.
python -I check_model.py surfs <file> | outward <glb> | mips <dds> ...
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np

TEXCONV = 'texconv'   # DirectXTex texconv; build.py sets the path given with --texconv


class _R:
    def __init__(s, b):
        s.b, s.p = b, 0

    def take(s, n):
        v = s.b[s.p:s.p + n]
        s.p += n
        return v

    def u8(s):
        return s.take(1)[0]

    def u16(s):
        return struct.unpack('<H', s.take(2))[0]

    def u32(s):
        return struct.unpack('<I', s.take(4))[0]

    def string(s):
        n = s.u16()
        return None if n == 0xFFFF else s.take(n).decode()


def _buf(r):
    k = r.u8()
    if k == 0:
        return None
    if k == 1:
        return r.take(r.u32())
    owner = r.string()
    surf = r.u16()
    off = r.u32()
    return ('alias', owner, surf, off)


def _dec3n(w):
    out = []
    for i in range(3):
        c = (w >> (10 * i)) & 0x3FF
        if c & 0x200:
            c -= 0x400
        out.append(c / 511.0)
    return out


def _half(h):
    return float(np.frombuffer(struct.pack('<H', h), np.float16)[0])


def _parse_surfs(path):
    r = _R(open(path, 'rb').read())
    if r.take(4) != b'X5XS':
        raise ValueError(f'{path}: not an X5XS file')
    r.u32()
    rec = r.take(36)
    r.u8()
    n = struct.unpack_from('>H', rec, 0x08)[0]
    recs = [r.take(128) for _ in range(n)]
    out = []
    for s in recs:
        flags = s[1]
        vc, tc = struct.unpack_from('>HH', s, 2)
        scale = struct.unpack_from('>f', s, 8)[0]
        _buf(r)
        verts = _buf(r)
        k = r.u8()
        if k == 1:
            for _ in range(struct.unpack_from('>I', s, 0x40)[0]):
                r.take(12)
                tk = r.u8()
                if tk == 1:
                    r.take(40)
                    for _ in range(2):
                        if r.u8() == 1:
                            r.take(r.u32())
                elif tk == 2:
                    r.string(); r.u16(); r.u32()
        elif k == 2:
            r.string(); r.u16(); r.u32()
        tris = _buf(r)
        out.append(dict(flags=flags, vc=vc, tc=tc, scale=scale, verts=verts, tris=tris))
    # buffers equal to an earlier surface's are stored once and aliased (owner '' = this file)
    for s in out:
        for key, size in (('verts', None), ('tris', s['tc'] * 6)):
            v = s[key]
            if isinstance(v, tuple):
                _, owner, surf, off = v
                src = out if not owner else _parse_surfs(os.path.join(os.path.dirname(path),
                                                                      owner + '.xbox360.xmodelsurfs'))
                data = src[surf][key]
                if isinstance(data, bytes):
                    s[key] = data[off:off + size] if size else data[off:]
        s['stride'] = len(s['verts']) // s['vc'] if isinstance(s['verts'], bytes) and s['vc'] else 0
    return out


def _vertices(s):
    v, st = s['verts'], s['stride']
    if not isinstance(v, bytes):
        return None
    P, N, T, S, UV, C = [], [], [], [], [], []
    for i in range(s['vc']):
        o = i * st
        if st == 32:
            P.append(struct.unpack_from('>3f', v, o))
            S.append(struct.unpack_from('>f', v, o + 12)[0])
            C.append(struct.unpack_from('>I', v, o + 16)[0])
            uvw = struct.unpack_from('>HH', v, o + 20)
            N.append(_dec3n(struct.unpack_from('>I', v, o + 24)[0]))
            T.append(_dec3n(struct.unpack_from('>I', v, o + 28)[0]))
        else:
            q = struct.unpack_from('>3h', v, o)
            P.append([c * s['scale'] for c in q])
            S.append(-1.0 if struct.unpack_from('>H', v, o + 6)[0] == 0xFFFF else 1.0)
            N.append(_dec3n(struct.unpack_from('>I', v, o + 8)[0]))
            T.append(_dec3n(struct.unpack_from('>I', v, o + 12)[0]))
            uvw = struct.unpack_from('>HH', v, o + 16)
            C.append(struct.unpack_from('>I', v, o + 20)[0] if st == 24 else 0xFFFFFFFF)
        UV.append((_half(uvw[0]), _half(uvw[1])))
    tri = np.frombuffer(s['tris'], '>u2').reshape(-1, 3).astype(int) if isinstance(s['tris'], bytes) else None
    return dict(P=np.array(P), N=np.array(N), T=np.array(T), S=np.array(S), UV=np.array(UV),
                C=np.array(C, np.uint64), tri=tri)


def surfaces(path):
    """list of result dicts, one per surface"""
    res = []
    for s in _parse_surfs(path):
        d = _vertices(s)
        r = dict(flags=s['flags'], stride=s['stride'], verts=s['vc'], tris=s['tc'])
        if d is None:
            r['note'] = 'vertices aliased'
            res.append(r)
            continue
        r['n_len'] = (float(np.linalg.norm(d['N'], axis=1).min()), float(np.linalg.norm(d['N'], axis=1).max()))
        r['t_len'] = (float(np.linalg.norm(d['T'], axis=1).min()), float(np.linalg.norm(d['T'], axis=1).max()))
        r['nt_max'] = float(np.abs((d['N'] * d['T']).sum(1)).max())
        r['signs'] = {int(k): int(v) for k, v in zip(*np.unique(d['S'], return_counts=True))}
        r['colours'] = sorted({hex(int(c)) for c in d['C']})[:4]
        if d['tri'] is not None:
            P, UV, N, T, S = d['P'], d['UV'], d['N'], d['T'], d['S']
            n = at = ab = wind = 0
            for a, b, c in d['tri']:
                e1, e2 = P[b] - P[a], P[c] - P[a]
                fn = np.cross(e1, e2)
                d1, d2 = UV[b] - UV[a], UV[c] - UV[a]
                det = d1[0] * d2[1] - d2[0] * d1[1]
                # stock triangles wind clockwise seen from the normal side (left-handed game frame)
                wind += np.dot(fn, N[[a, b, c]].mean(0)) < 0
                if abs(det) < 1e-12:
                    continue
                tu = (e1 * d2[1] - e2 * d1[1]) / det
                tv = (e2 * d1[0] - e1 * d2[0]) / det
                for i in (a, b, c):
                    n += 1
                    at += np.dot(T[i], tu) > 0
                    ab += np.dot(np.cross(N[i], T[i]) * S[i], tv) > 0
            r['frame_t'] = at / n if n else 0.0
            r['frame_b'] = ab / n if n else 0.0
            r['winding_as_stock'] = wind / len(d['tri'])
        else:
            r['frame_t'] = r['frame_b'] = r['winding_as_stock'] = 0.0
        res.append(r)
    return res


def surfaces_text(path):
    lines = []
    for i, r in enumerate(surfaces(path)):
        if 'note' in r:
            lines.append(f'surface {i}: flags 0x{r["flags"]:02x} {r["note"]}')
            continue
        lines.append(f'surface {i}: flags 0x{r["flags"]:02x} stride {r["stride"]} verts {r["verts"]} tris {r["tris"]}, '
                     f'|N| {r["n_len"][0]:.2f}..{r["n_len"][1]:.2f}, |T| {r["t_len"][0]:.2f}..{r["t_len"][1]:.2f}, '
                     f'max |N.T| {r["nt_max"]:.3f}, binormal signs {r["signs"]}, colours {r["colours"]}, '
                     f'T along +dP/du {r["frame_t"]:.1%}, B along +dP/dv {r["frame_b"]:.1%}, '
                     f'winding as stock {r["winding_as_stock"]:.1%}')
    return lines


def surfaces_ok(path):
    for r in surfaces(path):
        if 'note' in r:
            return False
        if not (r['n_len'][0] > 0.98 and r['t_len'][0] > 0.98 and r['nt_max'] < 0.01 and r['frame_t'] > 0.99
                and r['frame_b'] > 0.99 and r['winding_as_stock'] > 0.999):
            return False
    return True


# ------------------------------------------------------------------ glb
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def _glb(path):
    b = open(path, 'rb').read()
    jl = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20 + jl]), b[20 + jl + 8:]


def _acc(g, b, i):
    a = g['accessors'][i]
    bv = g['bufferViews'][a['bufferView']]
    dt, n = CT[a['componentType']], NCOMP[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', 0)
    isz = np.dtype(dt).itemsize * n
    if stride and stride != isz:
        raw = np.frombuffer(b, np.uint8, count=stride * a['count'], offset=off).reshape(a['count'], stride)[:, :isz]
        return np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n).astype(np.float64)
    return np.frombuffer(b, dt, count=a['count'] * n, offset=off).reshape(a['count'], n).astype(np.float64)


def _winding(points, tris):
    """generalised winding number of each point w.r.t. a triangle soup (Jacobson et al.): ~1 inside, ~0 outside"""
    out = np.zeros(len(points))
    for k in range(0, len(points), 256):
        p = points[k:k + 256, None, None, :]
        a, b, c = (tris[None, :, i, :] - p[:, :, 0, :] for i in range(3))
        la, lb, lc = (np.linalg.norm(x, axis=-1) for x in (a, b, c))
        det = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
        den = (la * lb * lc + np.einsum('ijk,ijk->ij', a, b) * lc + np.einsum('ijk,ijk->ij', b, c) * la
               + np.einsum('ijk,ijk->ij', c, a) * lb)
        out[k:k + 256] = (2 * np.arctan2(det, den)).sum(1) / (4 * np.pi)
    return out


def outward(path):
    """every closed part (vertices welded by position) of a glb: each triangle's vertex normals agree with its winding,
    a point just outside the triangle (along the winding normal) has winding number ~0 for its own part and a point
    just inside ~1, so the normals point out of the solid. Returns (parts, good parts, first problem text)."""
    g, b = _glb(path)
    P, N, I = [], [], []
    for m in g['meshes']:
        for p in m['primitives']:
            base = sum(len(x) for x in P)
            P.append(_acc(g, b, p['attributes']['POSITION']))
            N.append(_acc(g, b, p['attributes']['NORMAL']))
            I.append(_acc(g, b, p['indices']).astype(int).reshape(-1, 3) + base)
    P, N, I = np.concatenate(P), np.concatenate(N), np.concatenate(I)
    key = {}
    weld = np.array([key.setdefault(tuple(np.round(v, 4)), len(key)) for v in P])
    parent = list(range(len(key)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for t in I:
        a = find(weld[t[0]])
        for i in t[1:]:
            parent[find(weld[i])] = a
    comp = np.array([find(weld[t[0]]) for t in I])
    good, worst, pairs = 0, '', 0
    parts = np.unique(comp)
    for c in parts:
        tris = I[comp == c]
        T = P[tris]
        fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        area = np.linalg.norm(fn, axis=1)
        keep = area > 1e-8
        fn = fn[keep] / area[keep, None]
        cen = T[keep].mean(1)
        agree = (np.einsum('ijk,ik->ij', N[tris[keep]], fn) > 0).all(1)
        eps = 1e-3
        w_out = _winding(cen + eps * fn, T)
        w_in = _winding(cen - eps * fn, T)
        step = w_in - w_out
        # crossing a proper surface from outside to inside adds 1 (2 where the inside is also inside an overlapping
        # solid welded to it); a coincident pair of opposite faces (two solids touching, both caps hidden) adds 0;
        # a flipped face subtracts 1
        pair = np.abs(step) < 0.25
        ok = agree & ((step > 0.75) | pair)
        pairs += int(pair.sum())
        if ok.all():
            good += 1
        elif not worst:
            k = int(np.nonzero(~ok)[0][0])
            worst = (f'part at {np.round(T.reshape(-1, 3).mean(0), 2)}: {int((~ok).sum())} of {len(ok)} triangles '
                     f'fail (first: centre {np.round(cen[k], 2)}, normals agree {bool(agree[k])}, winding outside '
                     f'{w_out[k]:.2f}, inside {w_in[k]:.2f})')
    return len(parts), good, worst + (f' ({pairs} triangles in hidden coincident cap pairs where two solids touch)'
                                      if pairs else '')


# ------------------------------------------------------------------ dds mips
def mips(path):
    h = open(path, 'rb').read(148)
    hgt, wid = struct.unpack_from('<II', h, 12)
    count = max(1, struct.unpack_from('<I', h, 28)[0])
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run([TEXCONV, '-nologo', '-y', '-f', 'R8G8B8A8_UNORM', '-ft', 'dds', '-dx9', '-o', tmp, path],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        b = open(os.path.join(tmp, os.path.basename(path)), 'rb').read()
        off, w, hh, out = 128, wid, hgt, []
        for _ in range(count):
            n = w * hh * 4
            a = np.frombuffer(b, np.uint8, count=n, offset=off).reshape(hh, w, 4)
            out.append((w, hh, a.reshape(-1, 4).mean(0)))
            off += n
            w, hh = max(1, w // 2), max(1, hh // 2)
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mips_ok(levels, tol=0.25):
    """every level's RGB mean within tol (relative, at least 8 levels of 255) of level 0's"""
    m0 = levels[0][2][:3]
    for _, _, m in levels:
        if np.any(np.abs(m[:3] - m0) > np.maximum(tol * m0, 8)):
            return False
    return True


def mips_text(levels):
    return ', '.join(f'{w}:{"/".join(str(int(round(x))) for x in m)}' for w, _, m in levels)


def mip_level_image(path, level):
    """one mip level as a PIL RGBA image"""
    from PIL import Image
    h = open(path, 'rb').read(148)
    hgt, wid = struct.unpack_from('<II', h, 12)
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run([TEXCONV, '-nologo', '-y', '-f', 'R8G8B8A8_UNORM', '-ft', 'dds', '-dx9', '-o', tmp, path],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        b = open(os.path.join(tmp, os.path.basename(path)), 'rb').read()
        off, w, hh = 128, wid, hgt
        for _ in range(level):
            off += w * hh * 4
            w, hh = max(1, w // 2), max(1, hh // 2)
        a = np.frombuffer(b, np.uint8, count=w * hh * 4, offset=off).reshape(hh, w, 4)
        return Image.fromarray(a.copy(), 'RGBA')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ xmodel surface info
def surface_info(path):
    b = open(path, 'rb').read()
    if b[-4:] != b'\xff\xff\xff\xff':
        return None
    for n in range(1, 17):
        start = len(b) - 4 - 2 * n
        if start - 5 < 0:
            break
        if b[start - 5] == 1 and struct.unpack_from('<I', b, start - 4)[0] == 2 * n:
            return [_half(struct.unpack_from('>H', b, start + 2 * i)[0]) for i in range(n)]
    return None


if __name__ == '__main__':
    what, files = sys.argv[1], sys.argv[2:]
    for f in files:
        print('==', f)
        if what == 'surfs':
            print('\n'.join(surfaces_text(f)), '\nOK' if surfaces_ok(f) else '\nNOT OK')
        elif what == 'outward':
            print(outward(f))
        elif what == 'mips':
            lv = mips(f)
            print(mips_text(lv), 'OK' if mips_ok(lv) else 'NOT OK')
        elif what == 'info':
            print(surface_info(f))
