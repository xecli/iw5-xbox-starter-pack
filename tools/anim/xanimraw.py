"""Reader and writer for the compiled (raw) CoD animation file that OAT loads for IW5 (versions 17 and 18).

The format is the one of OAT src/ObjLoading/XAnim/CompiledXAnimLoader.cpp and src/ObjWriting/XAnim/CompiledXAnimWriter.cpp
(little endian):

  u16 version (17 or 18), u16 numframes (looped: frames without the loop frame; not looped: frame count),
  u16 boneCount, u8 flags (1 looped, 2 delta, 4 delta 3D [v18]), u8 assetType, u16 framerate
  [delta track if flags & (2|4)]: quat track (quat2 = z,w unless delta 3D), trans track
  u8 flipQuat[ceil(bones/8)], u8 halfQuat[ceil(bones/8)], bone names (C strings), per bone: quat track, trans track
  u8 notifyCount, per notify: C string, u16 frame  (the game adds "end" itself)

A track sample count of 0 = no track, 1 = constant, otherwise indices (omitted when the track covers every loop frame;
u8 below 256 frames, else u16), then the samples. Quats store x,y,z (half quats: z) as int16 / 32767; the omitted last
component is the positive square root, negated for the first sample when the flip bit is set, and later samples are
negated when their dot with the previous one is negative. Trans: smallTrans u8, mins[3], raw size[3] (= range), then u8
or u16 per axis: value = mins + q * raw/255 (u8) or raw/65535 (u16).

Decoded form (class Anim): per bone name -> quats float[nTrackFrames,4] (x,y,z,w) or None, trans float[n,3] or None,
expanded to every loop frame (a track with indices is held/lerped as the game does between keys; here linear on the
stored keys, quats normalised lerp).

Key reduction: write(..., tol_rot_deg=, tol_pos_mm=) keeps only the keys that linear interpolation (normalised
lerp for rotations, as the reader and the game do) cannot rebuild within the tolerance from the int16 keys actually
stored; the rest are dropped and the track gets frame indices (u8 when the numframes field is below 256, else u16).
First and last loop frame are always keys. A track that stays within the tolerance of frame 0 is stored constant.
bone_tol_deg gives a bone its own rotation tolerance (skeleton.reach_tolerances: from a world distance and the bone's
reach, so a finger may move further than a hip for the same visible error). Without the tolerances every frame is
stored.

Run on its own, it prints the header and the tracks of a compiled animation:

    python xanimraw.py <animation file>
"""
import struct

import numpy as np

WRITER_VERSION = 2
MM_PER_UNIT = 25.4  # game units are inches

SCALE_U8 = np.float32(0.003921568859368563)
SCALE_U16 = np.float32(0.00001525902189314365)


class Reader:
    def __init__(self, data):
        self.d = data
        self.p = 0

    def u8(self):
        v = self.d[self.p]
        self.p += 1
        return v

    def u16(self):
        v = struct.unpack_from('<H', self.d, self.p)[0]
        self.p += 2
        return v

    def s16s(self, n):
        v = np.frombuffer(self.d, '<i2', n, self.p).astype(np.int32)
        self.p += 2 * n
        return v

    def f32s(self, n):
        v = np.frombuffer(self.d, '<f4', n, self.p).astype(np.float64)
        self.p += 4 * n
        return v

    def bytes_(self, n):
        v = self.d[self.p:self.p + n]
        self.p += n
        return v

    def cstr(self):
        e = self.d.index(b'\0', self.p)
        s = self.d[self.p:e].decode('latin1')
        self.p = e + 1
        return s


def _indices(r, n, loop_frames, byte_idx):
    if n >= loop_frames:
        return np.arange(n)
    if byte_idx:
        return np.frombuffer(r.bytes_(n), np.uint8).astype(np.int64)
    v = np.frombuffer(r.d, '<u2', n, r.p).astype(np.int64)
    r.p += 2 * n
    return v


def _complete(stored, comps):
    """stored int[n, comps-1] -> int[n, comps] with the positive reconstructed last component."""
    t = 0x3FFF0001 - (stored.astype(np.int64) ** 2).sum(1)
    last = np.where(t <= 0, 0, np.floor(np.sqrt(np.maximum(t, 0).astype(np.float32)) + np.float32(0.5))).astype(np.int64)
    return np.concatenate([stored.astype(np.int64), last[:, None]], 1)


def _continuity(q, flip_first):
    q = q.copy()
    if flip_first:
        q[0] = -q[0]
    for i in range(1, len(q)):
        if (q[i - 1] * q[i]).sum() < 0:
            q[i] = -q[i]
    return q


def read_quat_track(r, loop_frames, byte_idx, flip, half):
    n = r.u16()
    if n == 0:
        return None
    comps = 2 if half else 4
    if n == 1:
        q = _complete(r.s16s(comps - 1).reshape(1, comps - 1), comps)
        if flip:
            q = -q
        return {'idx': np.array([0]), 'q': q, 'half': half, 'const': True}
    idx = _indices(r, n, loop_frames, byte_idx)
    q = _complete(r.s16s(n * (comps - 1)).reshape(n, comps - 1), comps)
    q = _continuity(q, flip)
    return {'idx': idx, 'q': q, 'half': half, 'const': False}


def read_trans_track(r, loop_frames, byte_idx):
    n = r.u16()
    if n == 0:
        return None
    if n == 1:
        return {'idx': np.array([0]), 'v': r.f32s(3).reshape(1, 3), 'const': True}
    idx = _indices(r, n, loop_frames, byte_idx)
    small = r.u8()
    mins = r.f32s(3)
    raw = r.f32s(3)
    if small:
        q = np.frombuffer(r.bytes_(3 * n), np.uint8).reshape(n, 3).astype(np.float64)
        size = raw * float(SCALE_U8)
    else:
        q = np.frombuffer(r.bytes_(6 * n), '<u2').reshape(n, 3).astype(np.float64)
        size = raw * float(SCALE_U16)
    return {'idx': idx, 'v': mins + q * size, 'const': False, 'small': bool(small), 'mins': mins, 'raw': raw}


class Anim:
    def __init__(self):
        self.version = 17
        self.looped = False
        self.delta = False
        self.delta3d = False
        self.asset_type = 2
        self.framerate = 30
        self.numframes_field = 0
        self.bones = []          # names in file order
        self.quat = {}           # name -> track dict or None
        self.trans = {}
        self.delta_quat = None
        self.delta_trans = None
        self.notifies = []       # (name, frame)
        self.flip_bits = b''
        self.half_bits = b''

    @property
    def loop_frames(self):
        return self.numframes_field + 1 if self.looped else self.numframes_field

    def sample_quat(self, name, frame):
        """float x,y,z,w (unit) of a bone at a loop frame, or None when the bone has no rotation track."""
        t = self.quat.get(name)
        if t is None:
            return None
        return _sample_quat(t, frame)

    def sample_trans(self, name, frame):
        t = self.trans.get(name)
        if t is None:
            return None
        return _sample(t['idx'], t['v'], frame)


def quat_xyzw(t, i):
    q = t['q'][i].astype(np.float64) / 32767.0
    if t['half']:
        q = np.array([0.0, 0.0, q[0], q[1]])
    return q / np.linalg.norm(q)


def _sample(idx, vals, frame):
    if len(idx) == 1:
        return vals[0]
    k = np.searchsorted(idx, frame, side='right') - 1
    k = max(0, min(k, len(idx) - 1))
    if k == len(idx) - 1 or idx[k] == frame:
        return vals[k]
    a = (frame - idx[k]) / (idx[k + 1] - idx[k])
    return vals[k] * (1 - a) + vals[k + 1] * a


def _sample_quat(t, frame):
    idx = t['idx']
    if len(idx) == 1:
        return quat_xyzw(t, 0)
    k = np.searchsorted(idx, frame, side='right') - 1
    k = max(0, min(k, len(idx) - 1))
    q0 = quat_xyzw(t, k)
    if k == len(idx) - 1 or idx[k] == frame:
        return q0 / np.linalg.norm(q0)
    q1 = quat_xyzw(t, k + 1)
    a = (frame - idx[k]) / (idx[k + 1] - idx[k])
    q = q0 * (1 - a) + q1 * a
    return q / np.linalg.norm(q)


def read(path):
    d = open(path, 'rb').read()
    r = Reader(d)
    a = Anim()
    a.version = r.u16()
    if a.version not in (17, 18):
        raise ValueError(f'{path}: version {a.version} not handled')
    a.numframes_field = r.u16()
    nb = r.u16()
    flags = r.u8()
    a.asset_type = r.u8()
    a.framerate = r.u16()
    a.looped = bool(flags & 1)
    a.delta = bool(flags & 2)
    a.delta3d = a.version == 18 and bool(flags & 4)
    a.flags = flags
    lf = a.loop_frames
    byte_idx = a.numframes_field < 256  # OAT: parts->m_num_frames < 256
    if a.delta or a.delta3d:
        a.delta_quat = read_quat_track(r, lf, byte_idx, False, not a.delta3d)
        a.delta_trans = read_trans_track(r, lf, byte_idx)
    if nb:
        m = (nb + 7) // 8
        a.flip_bits = r.bytes_(m)
        a.half_bits = r.bytes_(m)
        a.bones = [r.cstr() for _ in range(nb)]
        for i, b in enumerate(a.bones):
            flip = bool(a.flip_bits[i // 8] & (1 << (i % 8)))
            half = bool(a.half_bits[i // 8] & (1 << (i % 8)))
            a.quat[b] = read_quat_track(r, lf, byte_idx, flip, half)
            a.trans[b] = read_trans_track(r, lf, byte_idx)
    nn = r.u8()
    for _ in range(nn):
        a.notifies.append((r.cstr(), r.u16()))
    if r.p != len(d):
        raise ValueError(f'{path}: {len(d) - r.p} bytes left over')
    return a


# ---------------------------------------------------------------- writer

def _q16(q):
    """unit quats float[n,4] -> int16-range int[n,4] (x,y,z,w), continuity kept, w of the first >= 0 not required."""
    q = np.asarray(q, np.float64)
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    for i in range(1, len(q)):
        if (q[i - 1] * q[i]).sum() < 0:
            q[i] = -q[i]
    return np.clip(np.rint(q * 32767.0), -32767, 32767).astype(np.int64)


def _encode_quats(qi):
    """int[n,4] -> (flip bit, stored int16[n,3]) so that the loader rebuilds exactly these signs (OAT EncodeQuatFrames)."""
    flip = qi[0, 3] < 0
    out = []
    for i in range(len(qi)):
        neg_omitted = qi[i, 3] < 0
        cont = False
        if i > 0 and neg_omitted != flip:
            cont = (qi[i - 1] * qi[i]).sum() > 0
        raw_neg = flip != cont
        out.append(qi[i, :3] * (-1 if raw_neg else 1))
    return flip, np.array(out, np.int64)


def _unit(qi):
    """int16 quats [..,4] -> the unit quats the loader rebuilds: x,y,z as stored, w from them (_complete), sign of w
    kept (the loader restores signs by continuity)"""
    qi = np.atleast_2d(np.asarray(qi, np.int64))
    w = _complete(qi[:, :3], 4)[:, 3] * np.where(qi[:, 3] < 0, -1, 1)
    q = np.concatenate([qi[:, :3], w[:, None]], 1).astype(np.float64) / 32767.0
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def _greedy(n, ok):
    """key frames of 0 .. n-1: from each key, the farthest next key j for which ok(i, j) holds for every step up to j
    (stops at the first failure); first and last frame always kept."""
    keys = [0]
    i = 0
    while i < n - 1:
        j = i + 1
        while j + 1 < n and ok(i, j + 1):
            j += 1
        keys.append(j)
        i = j
    return np.array(keys, np.int64)


def reduce_quat(qi, target, tol_deg):
    """qi int[F,4] (continuous signs), target float[F,4]: key frames whose normalised lerp rebuilds every frame
    within tol_deg (rotation angle) of target. Returns the key frame indices."""
    u = _unit(qi)
    tgt = np.asarray(target, np.float64)
    tgt = tgt / np.linalg.norm(tgt, axis=1, keepdims=True)
    cos_tol = np.cos(np.radians(tol_deg) / 2)

    def ok(i, j):
        q0, q1 = u[i], u[j]
        if (q0 * q1).sum() < 0:  # the reader keeps the stored keys continuous
            q1 = -q1
        f = np.arange(i + 1, j)
        a = ((f - i) / (j - i))[:, None]
        q = q0 * (1 - a) + q1 * a
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        return bool(np.all(np.abs((q * tgt[f]).sum(1)) >= cos_tol))
    return _greedy(len(u), ok)


def reduce_trans(t, tol_units):
    """t float[F,3]: key frames whose linear interpolation rebuilds every frame within tol_units (distance)."""
    t = np.asarray(t, np.float64)

    def ok(i, j):
        f = np.arange(i + 1, j)
        a = ((f - i) / (j - i))[:, None]
        v = t[i] * (1 - a) + t[j] * a
        return bool(np.all(np.linalg.norm(v - t[f], axis=1) <= tol_units))
    return _greedy(len(t), ok)


def _index_bytes(idx, n_loop, byte_idx):
    """frame indices of a track, omitted when the track covers every loop frame"""
    if len(idx) >= n_loop:
        return b''
    return np.asarray(idx).astype(np.uint8 if byte_idx else '<u2').tobytes()


def write(path, bones, quats, trans, framerate=30, looped=True, asset_type=2, notifies=(), version=17,
          delta_empty=True, quant_tol=1e-4, tol_rot_deg=None, tol_pos_mm=None, bone_tol_deg=None, stats=None):
    """Write a compiled animation.

    bones: names; quats[name]: float[F,4] x,y,z,w local rotations per loop frame (or None = no rotation track is not
    allowed for full quats, so every bone gets one); trans[name]: float[F,3] local translations or None (the model's
    base translation is used). F = loop frames (looped: the last frame must equal the first; it is part of the data).
    Constant tracks are stored as one sample. delta_empty writes the delta flag with no delta data (as the stock
    player anims carry it).
    tol_rot_deg / tol_pos_mm: key reduction, see the module notes; None = every frame stored. bone_tol_deg: {bone: rotation tolerance} overriding tol_rot_deg per bone (skeleton.py
    reach_tolerances: larger for bones with short reach, e.g. fingers). stats: optional dict, filled with {'quat_keys', 'trans_keys', 'frames', 'bones'}.
    """
    F = None
    for b in bones:
        F = len(quats[b]) if F is None else F
        assert len(quats[b]) == F, b
    numframes_field = F - 1 if looped else F
    byte_idx = numframes_field < 256  # OAT: parts->m_num_frames < 256
    flags = (1 if looped else 0) | (2 if delta_empty else 0)
    nq = nt = 0
    out = bytearray()
    out += struct.pack('<HHHBBH', version, numframes_field, len(bones), flags, asset_type, int(round(framerate)))
    if delta_empty:
        out += struct.pack('<HH', 0, 0)
    m = (len(bones) + 7) // 8
    flip_bits = bytearray(m)
    half_bits = bytearray(m)
    body = bytearray()
    for i, b in enumerate(bones):
        qi = _q16(quats[b])
        idx = np.arange(len(qi))
        const = np.all(qi == qi[0])
        tol_b = tol_rot_deg if bone_tol_deg is None or tol_rot_deg is None else bone_tol_deg.get(b, tol_rot_deg)
        if not const and tol_b is not None:
            tgt = np.asarray(quats[b], np.float64)
            tgt = tgt / np.linalg.norm(tgt, axis=1, keepdims=True)
            if np.all(np.abs(tgt @ _unit(qi[0])[0]) >= np.cos(np.radians(tol_b) / 2)):
                const = True
            else:
                idx = reduce_quat(qi, tgt, tol_b)
        if const:
            qi, idx = qi[:1], idx[:1]
        else:
            qi = qi[idx]
        flip, stored = _encode_quats(qi)
        if flip:
            flip_bits[i // 8] |= 1 << (i % 8)
        body += struct.pack('<H', len(qi))
        if len(qi) > 1:
            body += _index_bytes(idx, F, byte_idx)
        body += stored.astype('<i2').tobytes()
        nq += len(qi)
        t = trans.get(b)
        if t is None:
            body += struct.pack('<H', 0)
            continue
        t = np.asarray(t, np.float64)
        if tol_pos_mm is None:
            const_t = np.all(np.abs(t - t[0]) < quant_tol)
        else:
            const_t = np.all(np.linalg.norm(t - t[0], axis=1) <= max(quant_tol, tol_pos_mm / MM_PER_UNIT))
        if const_t:
            body += struct.pack('<H', 1) + t[0].astype('<f4').tobytes()
            nt += 1
            continue
        tidx = np.arange(len(t)) if tol_pos_mm is None else reduce_trans(t, tol_pos_mm / MM_PER_UNIT)
        tk = t[tidx]
        mins = tk.min(0).astype(np.float32)
        rng = (tk.max(0) - mins).astype(np.float32)
        raw = rng  # the stored raw size is the range; the loader multiplies by 1/65535
        size = raw.astype(np.float64) * float(SCALE_U16)
        q = np.where(size > 0, np.rint((tk - mins) / np.where(size > 0, size, 1)), 0)
        q = np.clip(q, 0, 65535).astype('<u2')
        # order as the loader reads it: count, frame indices, smallTrans, mins, size, samples
        body += struct.pack('<H', len(tk)) + _index_bytes(tidx, F, byte_idx) + struct.pack('<B', 0)
        body += mins.astype('<f4').tobytes() + raw.astype('<f4').tobytes() + q.tobytes()
        nt += len(tk)
    out += flip_bits + half_bits
    for b in bones:
        out += b.encode('latin1') + b'\0'
    out += body
    out += struct.pack('<B', len(notifies))
    for name, frame in notifies:
        out += name.encode('latin1') + b'\0' + struct.pack('<H', frame)
    open(path, 'wb').write(bytes(out))
    if stats is not None:
        stats.update(quat_keys=nq, trans_keys=nt, frames=F, bones=len(bones))
    return len(out)


def expand(a):
    """Every bone's local quats float[F,4] and trans float[F,3] (or None) at every loop frame."""
    F = a.loop_frames
    Q, T = {}, {}
    for b in a.bones:
        t = a.quat[b]
        Q[b] = None if t is None else np.array([_sample_quat(t, f) for f in range(F)])
        t = a.trans[b]
        T[b] = None if t is None else np.array([_sample(t['idx'], t['v'], f) for f in range(F)])
    return Q, T


if __name__ == '__main__':
    import sys
    a = read(sys.argv[1])
    print(f'version {a.version} flags {a.flags:#x} looped {a.looped} delta {a.delta} delta3d {a.delta3d} '
          f'assetType {a.asset_type} framerate {a.framerate} numframes field {a.numframes_field} '
          f'loop frames {a.loop_frames} bones {len(a.bones)} notifies {a.notifies}')
    print('delta quat', None if a.delta_quat is None else len(a.delta_quat['idx']),
          'delta trans', None if a.delta_trans is None else len(a.delta_trans['idx']))
    for b in a.bones[:200]:
        q, t = a.quat[b], a.trans[b]
        print(f'  {b:28s} quat {"-" if q is None else (("half " if q["half"] else "full ") + str(len(q["idx"])))}'
              f'  trans {"-" if t is None else len(t["idx"])}')
