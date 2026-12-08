"""The MW3 MP player body skeleton from an OAT model export (glb), and forward kinematics for a compiled animation.

skeleton json: {"model": ..., "bones": [{"name", "parent" (index or -1), "t": [x,y,z], "q": [x,y,z,w]}]}
in game space (Z up, X forward, Y left, inches): the glb root 'tag_origin' carries the Z-up to Y-up rotation of the
glTF export; it is dropped here, so the values are the model's own local bone offsets and rotations.

Usage: python skeleton.py <model glb> <out json>

Example (the body glb from an Unlinker dump of your own common_mp.ff or a map zone):
    python skeleton.py dump/model_export/mp_body_delta_elite_assault_aa_lod0.glb skeleton.json
"""
import json
import struct
import sys

import numpy as np


def qmul(a, b):
    ax, ay, az, aw = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    bx, by, bz, bw = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw,
                     aw * bw - ax * bx - ay * by - az * bz], -1)


def qconj(q):
    return q * np.array([-1, -1, -1, 1.0])


def qrot(q, v):
    qv = np.concatenate([v, np.zeros(v.shape[:-1] + (1,))], -1)
    return qmul(qmul(q, qv), qconj(q))[..., :3]


def from_glb(path):
    d = open(path, 'rb').read()
    n = struct.unpack_from('<I', d, 12)[0]
    j = json.loads(d[20:20 + n])
    nodes = j['nodes']
    joints = set(j['skins'][0]['joints'])
    parent = {}
    for i, nd in enumerate(nodes):
        for c in nd.get('children', []):
            parent[c] = i
    root = next(i for i, nd in enumerate(nodes) if nd.get('name') == 'tag_origin')
    order, stack = [], [root]
    while stack:
        i = stack.pop(0)
        order.append(i)
        stack += nodes[i].get('children', [])
    idx = {}
    bones = []
    for i in order:
        nd = nodes[i]
        if i != root and i not in joints and parent.get(i) not in idx:
            continue
        if 'mesh' in nd:
            continue
        idx[i] = len(bones)
        t = nd.get('translation', [0, 0, 0]) if i != root else [0, 0, 0]
        q = nd.get('rotation', [0, 0, 0, 1]) if i != root else [0, 0, 0, 1]
        bones.append({'name': nd['name'], 'parent': idx.get(parent.get(i), -1) if i != root else -1,
                      't': [float(x) for x in t], 'q': [float(x) for x in q]})
    return bones


class Skeleton:
    def __init__(self, path):
        j = json.load(open(path, encoding='utf8'))
        self.bones = j['bones']
        self.names = [b['name'] for b in self.bones]
        self.index = {n: i for i, n in enumerate(self.names)}
        self.parent = np.array([b['parent'] for b in self.bones])
        self.t = np.array([b['t'] for b in self.bones], np.float64)
        self.q = np.array([b['q'] for b in self.bones], np.float64)

    def world(self, local_q, local_t):
        """local float[B,4], float[B,3] -> world quats, positions (bones are in parent-first order)."""
        n = len(self.bones)
        wq = np.zeros((n, 4))
        wp = np.zeros((n, 3))
        for i in range(n):
            p = self.parent[i]
            if p < 0:
                wq[i], wp[i] = local_q[i], local_t[i]
            else:
                wq[i] = qmul(wq[p], local_q[i])
                wp[i] = wp[p] + qrot(wq[p], local_t[i])
        return wq, wp

    def pose(self, Q, T, frame, delta=None):
        """World positions at a loop frame of an expanded animation (xanimraw.expand). Rotation tracks replace the
        local rotation; translation tracks are added to the model's base local translation; bones without a track
        keep the model's base pose."""
        lq, lt = self.q.copy(), self.t.copy()
        for i, n in enumerate(self.names):
            if Q.get(n) is not None:
                lq[i] = Q[n][frame]
            if T.get(n) is not None:
                lt[i] = self.t[i] + T[n][frame]  # animation translations are offsets from the model's base translation
        return self.world(lq, lt)


WEAPON_REACH = 30.0   # inches: a world weapon on tag_weapon_right / j_gun reaches about this far from the tag
HEAD_REACH = 10.0     # inches: the head model on j_head (not in the body skeleton)
LEAF_REACH = 2.0      # inches: a bone with no children (finger tips, tags without a weapon)


def reach_tolerances(sk, tol_world_mm, min_deg, max_deg):
    """{bone: rotation tolerance in degrees} so that a rotation error at the bone moves the farthest point it carries
    (its descendants in the base pose, a weapon on the weapon tags) by at most tol_world_mm; clamped to
    [min_deg, max_deg]. Used by the key reduction."""
    n = len(sk.names)
    _, wp = sk.world(sk.q, sk.t)
    reach = np.full(n, LEAF_REACH)
    for i, name in enumerate(sk.names):
        if name in ('tag_weapon_right', 'j_gun', 'tag_weapon_left', 'tag_inhand'):
            reach[i] = max(reach[i], WEAPON_REACH)
        if name == 'j_head':
            reach[i] = max(reach[i], HEAD_REACH)
    for i in range(n - 1, -1, -1):   # parent-first order: children come later
        p = sk.parent[i]
        if p >= 0:
            reach[p] = max(reach[p], reach[i] + float(np.linalg.norm(wp[i] - wp[p])))
    out = {}
    for i, name in enumerate(sk.names):
        d = float(np.degrees((tol_world_mm / 25.4) / reach[i]))
        out[name] = min(max_deg, max(min_deg, d))
    return out


if __name__ == '__main__':
    bones = from_glb(sys.argv[1])
    json.dump({'model': sys.argv[1], 'bones': bones}, open(sys.argv[2], 'w', encoding='utf8', newline='\n'), indent=1)
    print(f'{len(bones)} bones -> {sys.argv[2]}')
