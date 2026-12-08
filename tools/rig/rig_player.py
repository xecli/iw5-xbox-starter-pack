"""Rigs a character onto the stock MW3 multiplayer body skeleton, so the stock player animations drive it.

Input: a character in a T-pose with a Mixamo skeleton (the bone names Mixamo's auto-rigger gives: Hips, Spine,
Spine1, Spine2, Neck, Head, LeftShoulder, LeftArm, LeftForeArm, LeftHand, LeftUpLeg, LeftLeg, LeftFoot,
LeftToeBase, fingers LeftHandIndex1..3 and so on; a "mixamorig:" prefix is fine), skinned, exported from Blender as
glTF 2.0 (.glb, +Y up). Output: a .glb in the layout of the stock body (the same bones in the same order with the
stock rotations), ready for the Linker, and optionally the xmodel JSON next to it.

How:
  - the character is scaled to --height (72 units, the stock body) and its hips are put where the stock pelvis is;
  - posing, top down over the rig: each limb segment is turned from its T-pose direction to the direction of the
    matching stock bone pair (the stock rest pose has the arms down), the torso, neck and head stay upright, and the
    upper arms get a twist so the palms face as in the stock rest pose;
  - the thigh and shin are stretched so the hips sit between the character's own hip height and the stock one
    (--leg-fit 0.75 = three quarters of the way to stock; the stock crouch animations assume stock leg length, so a
    character with short legs sinks into the floor when crouched without it);
  - the mesh follows by linear blend skinning with the character's own weights; the weights are moved onto the
    matching MW3 bones (bones without a match give their weight to the nearest matched parent), at most 4 per
    vertex;
  - every MW3 bone keeps its stock rotation and gets its position from the character; bones the rig has no joint for
    (twist bones, tags) keep their stock offset, scaled by the length of the parent segment;
  - with --stock-head, the bones of the stock head model that the body lacks (j_head_end, tag_eye, j_helmet) are
    added under the same parent with the head's own offsets. A body-and-head-in-one character needs them: the game
    stops with "Cannot find tag [j_helmet] on entity" when a bot aims at a player without j_helmet.

Usage:
    python rig_player.py --source <character.glb> --stock-body <stock body lod0 glb> --name <model name>
                         --out <out.glb> [--stock-head <stock head lod0 glb>] [--material SOURCE=NEW ...]
                         [--xmodel-template <stock body xmodel json>] [--height 72] [--leg-fit 0.75]
    python rig_player.py --self-test

Example (the stock body and head from an Unlinker dump of a map zone of your own console, with --model-format GLTF):
    python rig_player.py --source my_soldier.glb --stock-body dump/model_export/mp_body_ally_sas_sniper_lod0.glb
        --stock-head dump/model_export/head_ally_sas_sniper_lod0.glb --name mp_body_my_soldier
        --material Body=mq/mtl_my_soldier --xmodel-template dump/xmodel/mp_body_ally_sas_sniper.json
        --out my_soldier/assets/model_export/mp_body_my_soldier_lod0.glb

Materials keep their source names unless --material renames them; make a material JSON for each new name (copy the
stock body's material and change its colour map), see the Player models page of the docs. Needs numpy.
"""
import argparse
import json
import os
import re
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import gltfio  # noqa: E402

C = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])   # game = C @ gltf (x forward, y left, z up)
GLTF_TO_GAME = np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]])  # a +Y-up glTF character facing +Z: game = this @ src

# ---------------------------------------------------------------- posing and weights

# Mixamo joint -> IW5 bone (the bones that get weights)
MAP = {'Hips': 'pelvis', 'Spine': 'j_spinelower', 'Spine1': 'j_spineupper', 'Spine2': 'j_spine4',
       'Neck': 'j_neck', 'Head': 'j_head'}
for _s, _i in (('Left', 'le'), ('Right', 'ri')):
    MAP.update({f'{_s}Shoulder': f'j_clavicle_{_i}', f'{_s}Arm': f'j_shoulder_{_i}', f'{_s}ForeArm': f'j_elbow_{_i}',
                f'{_s}Hand': f'j_wrist_{_i}', f'{_s}UpLeg': f'j_hip_{_i}', f'{_s}Leg': f'j_knee_{_i}',
                f'{_s}Foot': f'j_ankle_{_i}', f'{_s}ToeBase': f'j_ball_{_i}'})
    for _f, _g in (('Thumb', 'thumb'), ('Index', 'index'), ('Middle', 'mid'), ('Ring', 'ring')):
        for _k in (1, 2, 3):
            MAP[f'{_s}Hand{_f}{_k}'] = f'j_{_g}_{_i}_{_k}'

# the child that defines each bone's segment (its axis for the swing and stretch)
MAIN = {'Hips': 'Spine', 'Spine': 'Spine1', 'Spine1': 'Spine2', 'Spine2': 'Neck', 'Neck': 'Head',
        'Head': 'HeadTop_End'}
for _s in ('Left', 'Right'):
    MAIN.update({f'{_s}Shoulder': f'{_s}Arm', f'{_s}Arm': f'{_s}ForeArm', f'{_s}ForeArm': f'{_s}Hand',
                 f'{_s}Hand': f'{_s}HandMiddle1', f'{_s}UpLeg': f'{_s}Leg', f'{_s}Leg': f'{_s}Foot',
                 f'{_s}Foot': f'{_s}ToeBase', f'{_s}ToeBase': f'{_s}Toe_End'})
    for _f in ('Thumb', 'Index', 'Middle', 'Ring'):
        for _k in (1, 2, 3):
            MAIN[f'{_s}Hand{_f}{_k}'] = f'{_s}Hand{_f}{_k + 1}'

UPRIGHT = {'Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'}
LEGS = {'LeftUpLeg', 'LeftLeg', 'RightUpLeg', 'RightLeg'}
TORSO_TAGS = {'tag_stowed_hip_rear', 'tag_bipod', 'tag_inhand', 'tag_shield_back', 'tag_stowed_back',
              'tag_weapon_chest', 'tag_sync', 'j_gun', 'tag_weapon_left', 'tag_weapon_right', 'tag_stowed_hip_le',
              'tag_reflector_arm_le', 'tag_reflector_arm_ri'}


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def swing(a, b):
    """Smallest rotation matrix turning unit vector a onto unit vector b."""
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.999999:
        p = unit(np.cross(a, [1.0, 0, 0] if abs(a[0]) < 0.9 else [0, 1.0, 0]))
        return 2 * np.outer(p, p) - np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)


def axis_angle(axis, ang):
    k = unit(axis)
    kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(ang) * kx + (1 - np.cos(ang)) * kx @ kx


class Rig:
    """names, parent (index or -1), pos (game space, already scaled)."""

    def __init__(self, names, parent, pos):
        self.names, self.parent, self.pos = list(names), list(parent), np.array(pos, np.float64)
        self.index = {n: i for i, n in enumerate(self.names)}
        self.children = {i: [] for i in range(len(self.names))}
        for i, p in enumerate(self.parent):
            if p >= 0:
                self.children[p].append(i)


def pose(rig, sk, leg_scale=1.0, arm_twist=None):
    """Returns (P' positions, R rotations, F stretch matrices) per rig joint, in the IW5 rest pose. leg_scale
    stretches thigh and shin along their axes."""
    n = len(rig.names)
    P, R, F = np.zeros((n, 3)), np.zeros((n, 3, 3)), np.zeros((n, 3, 3))
    S = sk.gpos
    order = []
    stack = [i for i in range(n) if rig.parent[i] < 0]
    while stack:
        i = stack.pop(0)
        order.append(i)
        stack += rig.children[i]
    for i in order:
        name, p = rig.names[i], rig.parent[i]
        if p < 0:
            P[i] = rig.pos[i]
            R[i], F[i] = np.eye(3), np.eye(3)
        else:
            # continuity: the joint goes where its parent's transform takes it
            P[i] = P[p] + R[p] @ F[p] @ (rig.pos[i] - rig.pos[p])
            R[i], F[i] = R[p].copy(), np.eye(3)
        main = MAIN.get(name)
        if name in UPRIGHT or main not in rig.index:
            R[i] = np.eye(3) if name in UPRIGHT else R[i]
            continue
        c = rig.index[main]
        r = rig.pos[c] - rig.pos[i]
        a, b = MAP.get(name), MAP.get(main)
        if a in sk.index and b in sk.index:
            d = unit(S[sk.index[b]] - S[sk.index[a]])
        else:
            d = unit(R[i] @ r)  # no stock pair (toe end): keep the inherited direction
        Rs = swing(R[i] @ unit(r), d) @ R[i]
        if arm_twist and name in arm_twist:
            Rs = axis_angle(d, arm_twist[name]) @ Rs
        R[i] = Rs
        f = leg_scale if name in LEGS else 1.0
        ru = unit(r)
        F[i] = np.eye(3) + (f - 1) * np.outer(ru, ru)
    return P, R, F


def palm_twist(rig, sk, P, R, side, iw):
    """Angle about the hand axis between the posed palm's across vector (index1 -> ring1) and the stock one."""
    h = rig.index[f'{side}Hand']
    ix, rg = rig.index[f'{side}HandIndex1'], rig.index[f'{side}HandRing1']
    axis = unit(R[h] @ (rig.pos[rig.index[f'{side}HandMiddle1']] - rig.pos[h]))
    a = R[h] @ (rig.pos[ix] - rig.pos[rg])
    b = sk.gpos[sk.index[f'j_index_{iw}_1']] - sk.gpos[sk.index[f'j_ring_{iw}_1']]
    a, b = unit(a - axis * (a @ axis)), unit(b - axis * (b @ axis))
    return float(np.arctan2(np.cross(a, b) @ axis, a @ b))


def pose_with_palms(rig, sk, leg_scale=1.0):
    twist = {}
    P, R, F = pose(rig, sk, leg_scale)
    need = [f'{s}Hand{f}' for s in ('Left', 'Right') for f in ('', 'Index1', 'Ring1', 'Middle1')]
    if not all(n in rig.index for n in need) or not all(f'j_{f}_{s}_1' in sk.index for f in ('index', 'ring')
                                                        for s in ('le', 'ri')):
        return P, R, F, twist  # no fingers: the palms keep the direction the arm swing gives them
    for _ in range(3):
        for side, iw in (('Left', 'le'), ('Right', 'ri')):
            twist[f'{side}Arm'] = twist.get(f'{side}Arm', 0.0) + palm_twist(rig, sk, P, R, side, iw)
        P, R, F = pose(rig, sk, leg_scale, twist)
    return P, R, F, twist


def deform(pos, nrm, joints, weights, rig, P, R, F):
    """Skins the rest mesh (rig joint indices) into the posed rig. A stretched bone (F != I) stretches only the part
    of its segment between its joint and its child joint: points beyond the child joint move with it rigidly, points
    before its own joint are not stretched (no extrapolation into the foot or the hip)."""
    out, on = np.zeros_like(pos), np.zeros_like(nrm)
    n = len(rig.names)
    axis, length, fac = np.zeros((n, 3)), np.zeros(n), np.ones(n)
    for i, nm in enumerate(rig.names):
        if np.abs(F[i] - np.eye(3)).max() > 1e-9 and MAIN.get(nm) in rig.index:
            r = rig.pos[rig.index[MAIN[nm]]] - rig.pos[i]
            axis[i], length[i] = unit(r), np.linalg.norm(r)
            fac[i] = float(axis[i] @ F[i] @ axis[i])
    for k in range(joints.shape[1]):
        jj, w = joints[:, k], weights[:, k]
        m = w > 0
        if not m.any():
            continue
        jm = jj[m]
        d = pos[m] - rig.pos[jm]
        t = np.einsum('ni,ni->n', d, axis[jm])
        tc = np.clip(t, 0, length[jm])
        d = d + ((fac[jm] - 1) * tc)[:, None] * axis[jm]
        out[m] += w[m, None] * (np.einsum('nij,nj->ni', R[jm], d) + P[jm])
        inside = (t > 0) & (t < length[jm])
        A = np.where(inside[:, None, None], np.einsum('nij,njk->nik', R[jm], F[jm]), R[jm])
        Ait = np.linalg.inv(A).transpose(0, 2, 1)
        on[m] += w[m, None] * np.einsum('nij,nj->ni', Ait, nrm[m])
    on /= np.maximum(np.linalg.norm(on, axis=1, keepdims=True), 1e-12)
    return out, on


def iw5_positions(rig, sk, P):
    """Global positions of every IW5 bone for the character (see the module text)."""
    S = sk.gpos
    T = S.copy()
    have = {MAP[nm]: P[i] for i, nm in enumerate(rig.names) if nm in MAP}
    # segment length ratio per IW5 bone (target / stock) along its mapped main child
    ratio = {}
    for nm, ch in MAIN.items():
        if nm in MAP and ch in MAP and MAP[nm] in have and MAP[ch] in have:
            a, b = sk.index[MAP[nm]], sk.index[MAP[ch]]
            ratio[MAP[nm]] = np.linalg.norm(have[MAP[ch]] - have[MAP[nm]]) / max(np.linalg.norm(S[b] - S[a]), 1e-6)
    for i, nm in enumerate(sk.names):
        p = sk.parent[i]
        if nm in have:
            T[i] = have[nm]
        elif p < 0:
            T[i] = S[i]
        elif nm in ('j_mainroot',):
            T[i] = have['pelvis'] if 'pelvis' in have else S[i]
        else:
            k = 1.0 if nm in TORSO_TAGS else ratio.get(sk.names[p], 1.0)
            T[i] = T[p] + (S[i] - S[p]) * k
    return T


def weights_to_iw5(rig, sk, joints, weights, maxinf=4):
    """Rig joint weights -> IW5 bone indices; unmapped rig joints give their weight to the nearest mapped ancestor."""
    target = []
    for i, nm in enumerate(rig.names):
        j = i
        while j >= 0 and rig.names[j] not in MAP:
            j = rig.parent[j]
        target.append(sk.index[MAP[rig.names[j]]] if j >= 0 else sk.index['pelvis'])
    target = np.array(target)
    nv = len(joints)
    acc = np.zeros((nv, len(sk.names)))
    for k in range(joints.shape[1]):
        np.add.at(acc, (np.arange(nv), target[joints[:, k]]), weights[:, k])
    idx = np.argsort(-acc, 1)[:, :maxinf]
    w = np.take_along_axis(acc, idx, 1)
    w[w < 1e-3] = 0
    w /= w.sum(1, keepdims=True)
    # quantize to 1/65535 steps that still sum to 1
    q = np.round(w * 65535)
    q[:, 0] += 65535 - q.sum(1)
    w = q / 65535
    idx[w == 0] = 0
    return idx.astype(np.int64), w


# ---------------------------------------------------------------- stock skeleton

class Skeleton:
    def __init__(self, names, parent, ltrans, lrot):
        self.names, self.parent = list(names), list(parent)
        self.ltrans, self.lrot = np.array(ltrans, np.float64), np.array(lrot, np.float64)
        self.index = {n: i for i, n in enumerate(self.names)}
        self.gpos, self.grot = self.fk()

    def fk(self):
        n = len(self.names)
        gp, gr = np.zeros((n, 3)), np.zeros((n, 3, 3))
        for i in range(n):
            lr, lt, p = gltfio.quat_to_mat(self.lrot[i]), self.ltrans[i], self.parent[i]
            if p < 0:
                gr[i], gp[i] = lr, lt
            else:
                gr[i] = gr[p] @ lr
                gp[i] = gp[p] + gr[p] @ lt
        return gp, gr

    def with_globals(self, gpos):
        """Same bones and rotations, new global positions."""
        lt = self.ltrans.copy()
        for i, p in enumerate(self.parent):
            lt[i] = gpos[i] if p < 0 else self.grot[p].T @ (gpos[i] - gpos[p])
        return Skeleton(self.names, self.parent, lt, self.lrot)


def stock_skeleton(path):
    """The stock body skeleton in skin-joint order, game space (the floor at z 0), from an Unlinker body glb."""
    j, _buf = gltfio.load(path)
    joints = j['skins'][0]['joints']
    if joints != list(range(len(joints))):
        raise SystemExit(f'{path}: the skin joints are not the first nodes; use the glb as the Unlinker wrote it')
    parent_node = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}
    names, parent, lt, lr = [], [], [], []
    for k in joints:
        n = j['nodes'][k]
        names.append(n['name'])
        pk = parent_node.get(k)
        parent.append(joints.index(pk) if pk in joints else -1)
        if pk in joints:
            lt.append(n.get('translation', [0, 0, 0]))
            lr.append(n.get('rotation', [0, 0, 0, 1]))
        else:  # tag_origin: identity in game space
            lt.append(C @ np.array(n.get('translation', [0, 0, 0])))
            lr.append([0, 0, 0, 1.0])
    for need in ('pelvis', 'j_hip_le', 'j_hip_ri'):
        if need not in names:
            raise SystemExit(f'{path} has no bone {need}: give a stock MP body model')
    sk = Skeleton(names, parent, lt, lr)
    sk.gltf = j
    return sk


# ---------------------------------------------------------------- source character

MIXAMO_NAMES = set(MAP) | set(MAIN.values())


def clean_name(n):
    n = n.rsplit(':', 1)[-1]
    m = re.fullmatch(r'(.+)_\d+', n)  # some exporters add _01, _02 ...
    return m.group(1) if m and m.group(1) in MIXAMO_NAMES else n


def load_source(path, axes=GLTF_TO_GAME):
    """Rig joints and skinned primitives of the source in game axes (source units), the mesh in its bind pose."""
    j, buf = gltfio.load(path)
    if not j.get('skins'):
        raise SystemExit(f'{path} has no skin: rig the character first (for example with Mixamo)')
    skin = j['skins'][0]
    gm, parent = gltfio.global_matrices(j)
    joints = skin['joints']
    ibm = gltfio.accessor(j, buf, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    bind = np.array([gm[k] @ ibm[i] for i, k in enumerate(joints)])  # mesh space -> world, per joint
    names = [clean_name(j['nodes'][k].get('name', f'joint{k}')) for k in joints]
    for need in ('Hips', 'LeftUpLeg', 'RightUpLeg', 'Spine'):
        if need not in names:
            raise SystemExit(f'{path}: no joint {need} (Mixamo bone names are needed); joints: {names[:12]} ...')
    pos = np.array([axes @ gm[k][:3, 3] for k in joints])
    par = [joints.index(parent[k]) if parent.get(k) in joints else -1 for k in joints]
    prims = []
    for nd in j['nodes']:
        if 'mesh' not in nd or 'skin' not in nd:
            continue
        for pi, pr in enumerate(j['meshes'][nd['mesh']]['primitives']):
            a = pr['attributes']
            mat = j['materials'][pr['material']]['name'] if 'material' in pr else 'default'
            p = gltfio.accessor(j, buf, a['POSITION']).astype(np.float64)
            if 'NORMAL' in a:
                nr = gltfio.accessor(j, buf, a['NORMAL']).astype(np.float64)
            else:
                nr = np.tile([0, 0, 1.0], (len(p), 1))
            jt = gltfio.accessor(j, buf, a['JOINTS_0']).astype(np.int64)
            wt = gltfio.accessor(j, buf, a['WEIGHTS_0']).astype(np.float64)
            if wt.max() > 1.5:
                wt = wt / (255.0 if wt.max() <= 255 else 65535.0)
            wt = wt / np.maximum(wt.sum(1, keepdims=True), 1e-12)
            # bind pose in world space: the joint bind matrices, weighted
            M = np.einsum('vk,vkij->vij', wt, bind[jt])
            pw = np.einsum('vij,vj->vi', M[:, :3, :3], p) + M[:, :3, 3]
            nw = np.einsum('vij,vj->vi', M[:, :3, :3], nr)
            uv = gltfio.accessor(j, buf, a['TEXCOORD_0']).astype(np.float64) if 'TEXCOORD_0' in a else np.zeros((len(p), 2))
            prims.append({'name': f'{nd.get("name", "mesh")}_{pi}', 'material': mat, 'pos': pw @ axes.T,
                          'nrm': nw @ axes.T, 'uv': uv,
                          'tri': gltfio.accessor(j, buf, pr['indices']).astype(np.int64).reshape(-1, 3),
                          'joints': jt, 'weights': wt})
    if not prims:
        raise SystemExit(f'{path}: no skinned mesh')
    return {'names': names, 'parent': par, 'pos': pos, 'prims': prims}


def make_character(src, sk, scale=None, height=72.0):
    """Copy of the source scaled (default: to height) with its hips at the stock pelvis x, y = 0."""
    prims = [dict(p) for p in src['prims']]
    allz = np.concatenate([p['pos'][:, 2] for p in prims])
    s = height / (allz.max() - allz.min()) if scale is None else scale
    hips = src['pos'][src['names'].index('Hips')]
    off = np.array([sk.gpos[sk.index['pelvis']][0], 0.0, 0.0]) - hips * np.array([s, s, 0.0])
    for p in prims:
        p['pos'] = p['pos'] * s + off
    return {'rig': Rig(src['names'], src['parent'], src['pos'] * s + off), 'prims': prims, 'scale': s}


def heights(ch, sk, leg_scale):
    """(total height, hip joint height) of the posed character, soles at 0."""
    rig = ch['rig']
    P, R, F, _t = pose_with_palms(rig, sk, leg_scale)
    z = np.concatenate([deform(p['pos'], p['nrm'], p['joints'], p['weights'], rig, P, R, F)[0][:, 2]
                        for p in ch['prims']])
    hip = (P[rig.index['LeftUpLeg']][2] + P[rig.index['RightUpLeg']][2]) / 2
    return z.max() - z.min(), hip - z.min()


def fit(src, sk, target_height, leg_fit):
    """Uniform scale and leg stretch so the posed character is target_height tall with its hip joints at
    (1 - leg_fit) x its own hip height + leg_fit x the stock hip height."""
    stock_hip = sk.gpos[sk.index['j_hip_le']][2]
    ch = make_character(src, sk, None, target_height)
    s, lam = ch['scale'], 1.0
    for _ in range(6):
        ch = make_character(src, sk, s)
        _h0, hip0 = heights(ch, sk, 1.0)
        want = (1 - leg_fit) * hip0 + leg_fit * stock_hip
        _h2, hip2 = heights(ch, sk, 2.0)
        lam = 1.0 + (want - hip0) / (hip2 - hip0) if abs(hip2 - hip0) > 1e-9 else 1.0
        h, _hip = heights(ch, sk, lam)
        s *= target_height / h
    return make_character(src, sk, s), lam


def build(ch, sk, leg_scale):
    rig = ch['rig']
    P, R, F, twist = pose_with_palms(rig, sk, leg_scale)
    surfs = []
    for p in ch['prims']:
        pos, nrm = deform(p['pos'], p['nrm'], p['joints'], p['weights'], rig, P, R, F)
        j, w = weights_to_iw5(rig, sk, p['joints'], p['weights'])
        surfs.append({'name': p['name'], 'material': p['material'], 'pos': pos, 'nrm': nrm, 'uv': p['uv'],
                      'tri': p['tri'], 'joints': j, 'weights': w})
    zmin = min(s['pos'][:, 2].min() for s in surfs)  # soles on the ground
    for s in surfs:
        s['pos'] = s['pos'] + np.array([0, 0, -zmin])
    P = P + np.array([0, 0, -zmin])
    return {'surfs': surfs, 'skeleton': sk.with_globals(iw5_positions(rig, sk, P)), 'twist': twist}


# ---------------------------------------------------------------- output

def head_bones(path):
    """[(name, parent name, translation, rotation)] of a stock head glb's skin joints, parents first."""
    j, _buf = gltfio.load(path)
    joints = j['skins'][0]['joints']
    parent = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}
    out = []
    for k in joints:
        n = j['nodes'][k]
        p = parent.get(k)
        out.append((n['name'], j['nodes'][p]['name'] if p in joints else None,
                    [float(x) for x in n.get('translation', [0, 0, 0])],
                    [float(x) for x in n.get('rotation', [0, 0, 0, 1])]))
    return out


def write_glb(path, name, md, sk, matmap, extra_bones=()):
    """md: build() output. matmap: source material -> new material name. extra_bones: head_bones() entries; those the
    body lacks are appended (no weights)."""
    csk = md['skeleton']
    j0 = sk.gltf
    nodes = []
    for i, nm in enumerate(sk.names):
        src = j0['nodes'][i]
        n = {'name': nm, 'rotation': src.get('rotation', [0, 0, 0, 1])}
        n['translation'] = src.get('translation', [0, 0, 0]) if sk.parent[i] < 0 else [float(x) for x in csk.ltrans[i]]
        kids = [c for c in src.get('children', []) if c < len(sk.names)]
        if kids:
            n['children'] = kids
        nodes.append(n)
    index = {n['name']: i for i, n in enumerate(nodes)}
    added = []
    for bname, parent, trans, rot in extra_bones:
        if bname in index or parent is None:
            continue
        if parent not in index:
            raise SystemExit(f'head bone {bname} needs parent {parent}, which the body does not have')
        nodes.append({'name': bname, 'translation': trans, 'rotation': rot})
        index[bname] = len(nodes) - 1
        nodes[index[parent]].setdefault('children', []).append(index[bname])
        added.append(bname)
    nj = len(nodes)
    gm, _ = gltfio.global_matrices({'nodes': nodes})  # glTF space (the root carries the -90 degree rotation)
    w = gltfio.Writer()
    mats = sorted({matmap.get(s['material'], s['material']) for s in md['surfs']})
    meshes, mesh_nodes = [], []
    for si, s in enumerate(md['surfs']):
        if len(s['pos']) > 65535:
            raise SystemExit(f'surface {s["name"]}: {len(s["pos"])} vertices, more than a surface can hold; split it')
        prim = {'attributes': {'POSITION': w.add(s['pos'] @ C, 5126, 'VEC3', 34962, minmax=True),
                               'NORMAL': w.add(s['nrm'] @ C, 5126, 'VEC3', 34962),
                               'TEXCOORD_0': w.add(s['uv'], 5126, 'VEC2', 34962),
                               'JOINTS_0': w.add(s['joints'], 5121, 'VEC4', 34962),
                               'WEIGHTS_0': w.add(s['weights'], 5126, 'VEC4', 34962)},
                'indices': w.add(s['tri'].reshape(-1), 5123, 'SCALAR', 34963),
                'material': mats.index(matmap.get(s['material'], s['material']))}
        meshes.append({'primitives': [prim]})
        mesh_nodes.append(nj + si)
    ibm = w.add(np.array([np.linalg.inv(gm[i]).T.reshape(-1) for i in range(nj)]), 5126, 'MAT4')
    for si in range(len(md['surfs'])):
        nodes.append({'name': f'surf{si}', 'skin': 0, 'mesh': si})
    nodes.append({'name': f'{name}_lod0_skel', 'children': mesh_nodes + [0]})
    j = {'asset': {'version': '2.0', 'generator': 'rig_player.py'}, 'scene': 0,
         'scenes': [{'nodes': [len(nodes) - 1]}], 'nodes': nodes,
         'materials': [{'name': m, 'pbrMetallicRoughness': {'metallicFactor': 0.0}, 'doubleSided': True} for m in mats],
         'meshes': meshes, 'skins': [{'inverseBindMatrices': ibm, 'skeleton': 0, 'joints': list(range(nj))}]}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    w.write(path, j)
    return added, mats


def rig(source, stock_body, name, out, stock_head=None, matmap=None, height=72.0, leg_fit=0.75):
    sk = stock_skeleton(stock_body)
    src = load_source(source)
    ch, lam = fit(src, sk, height, leg_fit)
    md = build(ch, sk, lam)
    extra = head_bones(stock_head) if stock_head else ()
    added, mats = write_glb(out, name, md, sk, matmap or {}, extra)
    zs = np.concatenate([s['pos'][:, 2] for s in md['surfs']])
    return {'out': out, 'bones': len(sk.names) + len(added), 'head_bones_added': added, 'materials': mats,
            'height': float(zs.max() - zs.min()), 'scale': float(ch['scale']), 'leg_stretch': float(lam),
            'unmatched_rig_joints': [n for n in src['names'] if n not in MAP]}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--source')
    p.add_argument('--stock-body')
    p.add_argument('--stock-head')
    p.add_argument('--name')
    p.add_argument('--out')
    p.add_argument('--material', action='append', default=[], help='SOURCE=NEW material name (repeat)')
    p.add_argument('--xmodel-template', help='stock body xmodel JSON; writes <assets>/xmodel/<name>.json')
    p.add_argument('--height', type=float, default=72.0)
    p.add_argument('--leg-fit', type=float, default=0.75)
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test:
        return self_test()
    if not (a.source and a.stock_body and a.name and a.out):
        p.error('give --source, --stock-body, --name and --out')
    matmap = dict(m.split('=', 1) for m in a.material)
    rep = rig(a.source, a.stock_body, a.name, a.out, a.stock_head, matmap, a.height, a.leg_fit)
    if a.xmodel_template:
        tj = json.load(open(a.xmodel_template, encoding='utf8'))
        xj = {k: v for k, v in tj.items() if k != 'lods'}
        xj['lods'] = [{'distance': 1000000.0, 'file': f'model_export/{os.path.basename(a.out)}'}]
        assets = os.path.dirname(os.path.dirname(os.path.abspath(a.out)))
        os.makedirs(os.path.join(assets, 'xmodel'), exist_ok=True)
        xp = os.path.join(assets, 'xmodel', a.name + '.json')
        json.dump(xj, open(xp, 'w', encoding='utf8', newline='\n'), indent=4)
        rep['xmodel'] = xp
    print(json.dumps(rep, indent=1))


# ---------------------------------------------------------------- self-test

def _stick_figure():
    """A made-up stock-style body (game axes, arms down) and a Mixamo-style T-pose character (glTF axes)."""
    body = [('tag_origin', None, (0, 0, 0)), ('j_mainroot', 'tag_origin', (-3, 0, 38)),
            ('pelvis', 'j_mainroot', (0, 0, 0)), ('j_spinelower', 'pelvis', (0, 0, 4)),
            ('j_spineupper', 'j_spinelower', (0, 0, 6)), ('j_spine4', 'j_spineupper', (0, 0, 6)),
            ('j_neck', 'j_spine4', (0, 0, 8)), ('j_head', 'j_neck', (0, 0, 4))]
    for s, y in (('le', 1), ('ri', -1)):
        body += [(f'j_hip_{s}', 'pelvis', (0, 4 * y, -2)), (f'j_knee_{s}', f'j_hip_{s}', (0, 0, -17)),
                 (f'j_ankle_{s}', f'j_knee_{s}', (0, 0, -17)), (f'j_ball_{s}', f'j_ankle_{s}', (4, 0, -2)),
                 (f'j_clavicle_{s}', 'j_spine4', (0, 2 * y, 5)), (f'j_shoulder_{s}', f'j_clavicle_{s}', (0, 5 * y, 0)),
                 (f'j_elbow_{s}', f'j_shoulder_{s}', (0, 0, -11)), (f'j_wrist_{s}', f'j_elbow_{s}', (0, 0, -10)),
                 (f'j_shouldertwist_{s}', f'j_shoulder_{s}', (0, 0, -5))]
    body += [('tag_weapon_right', 'j_wrist_ri', (2, 0, -2))]
    char = [('Hips', None, (0, 1.0, 0)), ('Spine', 'Hips', (0, 1.1, 0)), ('Spine1', 'Spine', (0, 1.25, 0)),
            ('Spine2', 'Spine1', (0, 1.4, 0)), ('Neck', 'Spine2', (0, 1.55, 0)), ('Head', 'Neck', (0, 1.62, 0)),
            ('HeadTop_End', 'Head', (0, 1.8, 0))]
    for side, x in (('Left', 1), ('Right', -1)):  # glTF: y up, the character faces +z, its left is +x
        char += [(f'{side}UpLeg', 'Hips', (0.1 * x, 0.95, 0)), (f'{side}Leg', f'{side}UpLeg', (0.1 * x, 0.5, 0)),
                 (f'{side}Foot', f'{side}Leg', (0.1 * x, 0.08, 0)),
                 (f'{side}ToeBase', f'{side}Foot', (0.1 * x, 0.0, 0.1)),
                 (f'{side}Toe_End', f'{side}ToeBase', (0.1 * x, 0.0, 0.18)),
                 (f'{side}Shoulder', 'Spine2', (0.05 * x, 1.5, 0)),
                 (f'{side}Arm', f'{side}Shoulder', (0.17 * x, 1.5, 0)),
                 (f'{side}ForeArm', f'{side}Arm', (0.44 * x, 1.5, 0)),
                 (f'{side}Hand', f'{side}ForeArm', (0.69 * x, 1.5, 0))]
    return body, char


def _write_skinned(path, nodes, joints, pos, jnt, tri, material=None):
    gm, _ = gltfio.global_matrices({'nodes': nodes})
    w = gltfio.Writer()
    pos = np.asarray(pos, np.float32)
    J = np.zeros((len(pos), 4), np.uint8)
    J[:, 0] = jnt
    W = np.zeros((len(pos), 4), np.float32)
    W[:, 0] = 1
    ibm = np.stack([np.linalg.inv(gm[k]).T.reshape(16) for k in joints]).astype(np.float32)
    prim = {'attributes': {'POSITION': w.add(pos, 5126, 'VEC3', 34962, minmax=True),
                           'JOINTS_0': w.add(J, 5121, 'VEC4', 34962), 'WEIGHTS_0': w.add(W, 5126, 'VEC4', 34962)},
            'indices': w.add(np.asarray(tri, np.uint16).reshape(-1), 5123, 'SCALAR', 34963)}
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'meshes': [{'primitives': [prim]}],
         'skins': [{'inverseBindMatrices': w.add(ibm, 5126, 'MAT4'), 'joints': list(joints)}]}
    if material:
        prim['material'] = 0
        j['materials'] = [{'name': material}]
    root = len(nodes) + 1
    j['nodes'] = nodes + [{'name': 'surf0', 'mesh': 0, 'skin': 0}, {'name': 'root', 'children': [len(nodes), 0]}]
    j['scenes'] = [{'nodes': [root]}]
    w.write(path, j)


def _body_nodes(body):
    nodes = []
    for n, p, t in body:
        nd = {'name': n}
        if p is None:
            nd['rotation'] = [-0.70710678, 0, 0, 0.70710678]
        else:
            nd['translation'] = [float(v) for v in t]
        kids = [i for i, b in enumerate(body) if b[1] == n]
        if kids:
            nd['children'] = kids
        nodes.append(nd)
    return nodes


def _write_character(path, char):
    """Joints as nested nodes and a thin box around every bone segment, weighted to that bone."""
    gpos = {n: np.array(t, np.float64) for n, _p, t in char}
    nodes = []
    for n, p, _t in char:
        nd = {'name': 'mixamorig:' + n, 'translation': (gpos[n] - (gpos[p] if p else 0)).tolist()}
        kids = [i for i, c in enumerate(char) if c[1] == n]
        if kids:
            nd['children'] = kids
        nodes.append(nd)
    P, J, T = [], [], []
    for i, (n, _p, _t) in enumerate(char):
        kids = [c for c in char if c[1] == n]
        a = gpos[n]
        b = gpos[kids[0][0]] if kids else a + np.array([0, 0.05, 0])
        base = len(P)
        for f in (0.1, 0.9):
            c = a + (b - a) * f
            for dx, dz in ((-0.02, -0.02), (0.02, -0.02), (0.02, 0.02), (-0.02, 0.02)):
                P.append(c + np.array([dx, 0, dz]))
                J.append(i)
        T += [[base + k, base + 4 + k, base + 4 + (k + 1) % 4] for k in range(4)]
    _write_skinned(path, nodes, range(len(char)), P, J, T, material='Body')


def self_test():
    body, char = _stick_figure()
    head = [('j_head', None, (0, 0, 0)), ('j_head_end', 'j_head', (0, 0, 6)), ('j_helmet', 'j_head', (0, 0, 7)),
            ('tag_eye', 'j_head', (3, 0, 2))]
    tri = [[0, 1, 2]]
    with tempfile.TemporaryDirectory() as d:
        bn = _body_nodes(body)
        _write_skinned(os.path.join(d, 'body.glb'), bn, range(len(bn)), [[0, 0, 0], [1, 0, 0], [0, 1, 0]],
                       [2, 2, 2], tri)
        hn = _body_nodes(head)
        _write_skinned(os.path.join(d, 'head.glb'), hn, range(len(hn)), [[0, 0, 0], [1, 0, 0], [0, 1, 0]],
                       [0, 0, 0], tri)
        _write_character(os.path.join(d, 'char.glb'), char)
        out = os.path.join(d, 'assets', 'model_export', 'mp_body_test_lod0.glb')
        rep = rig(os.path.join(d, 'char.glb'), os.path.join(d, 'body.glb'), 'mp_body_test', out,
                  os.path.join(d, 'head.glb'), {'Body': 'mq/mtl_test_body'})
        j, buf = gltfio.load(out)
        names = [j['nodes'][k]['name'] for k in j['skins'][0]['joints']]
        stock = [b[0] for b in body]
        assert names[:len(stock)] == stock, 'stock bones must keep their order'
        assert sorted(names[len(stock):]) == ['j_head_end', 'j_helmet', 'tag_eye'], names[len(stock):]
        for i in range(len(stock)):
            assert j['nodes'][i].get('rotation', [0, 0, 0, 1]) == bn[i].get('rotation', [0, 0, 0, 1])
        assert abs(rep['height'] - 72.0) < 0.5, rep['height']
        pr = j['meshes'][0]['primitives'][0]
        wt = gltfio.accessor(j, buf, pr['attributes']['WEIGHTS_0'])
        jt = gltfio.accessor(j, buf, pr['attributes']['JOINTS_0'])
        assert np.allclose(wt.sum(1), 1, atol=1e-4)
        used = {names[k] for k in np.unique(jt[wt > 0])}
        assert {'j_elbow_le', 'j_knee_ri', 'j_head', 'pelvis'} <= used, used
        pos = gltfio.gltf_to_game(gltfio.accessor(j, buf, pr['attributes']['POSITION']))
        gm, _ = gltfio.global_matrices(j)
        shoulder_z = gltfio.gltf_to_game(gm[names.index('j_shoulder_le')][:3, 3])[2]
        hand = pos[jt[:, 0] == names.index('j_wrist_le')]
        assert hand[:, 2].max() < shoulder_z - 10, 'the arm was not posed down'
        ibm = gltfio.accessor(j, buf, j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        assert max(np.abs(gm[k] @ ibm[k] - np.eye(4)).max() for k in range(len(names))) < 1e-3
        assert rep['materials'] == ['mq/mtl_test_body']
    print(f'rig_player self-test passed: {rep["bones"]} bones (3 head bones added), height {rep["height"]:.1f}, '
          f'leg stretch {rep["leg_stretch"]:.2f}, arms posed down, weights sum to 1')


if __name__ == '__main__':
    sys.exit(main())
