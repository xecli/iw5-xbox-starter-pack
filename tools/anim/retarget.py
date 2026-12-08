"""Retargets a baked source animation (blender_bake.py .npz) onto the MW3 MP player body skeleton and writes the IW5
compiled animation that OAT links (xanimraw.write).

Usage: python retarget.py <baked.npz> <bone map json> <skeleton json> <out anim> [options]
Normally run by anim_pack.py. Needs numpy.
  --start S --end E   seconds of the source to keep (default all)
  --loop / --no-loop  looped animation (default loop): the last frame is blended over --blend frames into the first
  --blend N           loop blend frames (default 8)
  --root xy0|lock|free  root (j_mainroot) horizontal motion: xy0 = offsets from the first frame (default, stays in
                      place, keeps sway), lock = no horizontal motion, free = as the source (moves away; the game
                      does not use it to move the player)
  --report out.json   facts of the result (bones, frames, scale, facing)
  --floor rest|clip   vertical reference: rest = the source's rest pose stands on the motion's floor (Mixamo:
                      vertical offset = scale x (hips - rest hips)); clip = the floor is the 5th percentile of the
                      lower ankle's height over the clip (BVH, whose rest sits at the origin). Default: the bone map's
                      "floor" (mixamo: rest, cmu_bvh: clip)
  --grip <stock anim> keep the weapon in the hand: tag_weapon_right, j_gun (children of j_wrist_ri) and the other
                      weapon/carry tags get that stock animation's frame-0 local transform on every frame (use the
                      stock animation being replaced: its grip matches the weapon class)
  --lift Z            inches added to the root height on every frame (floor contact: proportions differ, so a floor
                      move may float or sink; the report gives the lowest joint height per frame)
  --rest-frame N      a source frame as the rest pose (CMU BVH: 0, the T-pose; default: the armature rest)

Method (rest-pose delta with direction alignment):
  C       rotation from source world axes to game axes (X forward, Y left, Z up); the source's left is its left hip
          minus its right hip in the rest pose, forward = left x up.
  D_b(f)  world rotation of source bone b at frame f relative to its rest pose, in game axes: C R_b(f) R_b(rest)^T C^T
  A_d     the swing that turns target bone d's rest direction (joint to aim child) onto the source's rest direction
          (both rests differ: Mixamo/CMU T-pose, MW3 arms-down bind pose); bones without an aim child use the
          alignment of their nearest mapped ancestor.
  W_d(f)  = D_b(f) A_d W_d(rest): the target's world rotation; local = parent world^-1 W_d(f), parents computed
          from the frame's own pose (unmapped bones keep the model's base local rotation).
  torso_stabilizer gets the inverse of j_mainroot's local rotation, as in every stock MP player animation (its world
  rotation stays that of tag_origin).
  j_mainroot translation (an offset from the model's base, as the format stores it) = scale x C (hips(f) -
  hips(rest)) horizontally; vertically scale x (hip height above the clip's floor - rest hip height above the
  ankles); scale = target pelvis height above the ankles / source's.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rotation import Rot  # noqa: E402
import skeleton  # noqa: E402
import xanimraw  # noqa: E402

GRIP_BONES = ('tag_weapon_right', 'j_gun', 'tag_weapon_left', 'tag_inhand', 'tag_weapon_chest', 'tag_bipod')

AIM = {'j_spinelower': 'j_spineupper', 'j_spineupper': 'j_spine4', 'j_spine4': 'j_neck', 'j_neck': 'j_head'}
for s in ('le', 'ri'):
    AIM.update({f'j_clavicle_{s}': f'j_shoulder_{s}', f'j_shoulder_{s}': f'j_elbow_{s}', f'j_elbow_{s}': f'j_wrist_{s}',
                f'j_wrist_{s}': f'j_mid_{s}_1', f'j_hip_{s}': f'j_knee_{s}', f'j_knee_{s}': f'j_ankle_{s}',
                f'j_ankle_{s}': f'j_ball_{s}'})
    for f in ('thumb', 'index', 'mid', 'ring', 'pinky'):
        AIM[f'j_{f}_{s}_1'] = f'j_{f}_{s}_2'
        AIM[f'j_{f}_{s}_2'] = f'j_{f}_{s}_3'


def rot_from(m):
    r = np.array(m[..., :3, :3], np.float64)
    r = r / np.linalg.norm(r, axis=-2, keepdims=True)
    return Rot.from_matrix(r)


def swing(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    ax = np.cross(a, b)
    s = np.linalg.norm(ax)
    c = np.dot(a, b)
    if s < 1e-9:
        return Rot.identity() if c > 0 else Rot.from_rotvec(np.pi * np.array([0, 0, 1.0]))
    return Rot.from_rotvec(ax / s * np.arctan2(s, c))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('baked'), p.add_argument('map'), p.add_argument('skeleton'), p.add_argument('out')
    p.add_argument('--start', type=float), p.add_argument('--end', type=float)
    p.add_argument('--loop', dest='loop', action='store_true', default=True)
    p.add_argument('--no-loop', dest='loop', action='store_false')
    p.add_argument('--blend', type=int, default=8)
    p.add_argument('--root', choices=['xy0', 'lock', 'free'], default='xy0')
    p.add_argument('--floor', choices=['rest', 'clip'], help='rest: the source rest pose stands on the floor (Mixamo); '
                   'clip: the floor is the low ankle height of the clip (BVH); default from the bone map')
    p.add_argument('--report')
    p.add_argument('--grip', help='stock compiled animation whose frame-0 weapon/carry tags are kept (the animation '
                   'being replaced, for example <your dump>/xanim/pb_stand_alert)')
    p.add_argument('--lift', type=float, default=0.0, help='inches added to the root height on every frame (floor contact '
                   'fixes for floor moves: negative lowers the body)')
    p.add_argument('--tol-rot', type=float, default=0.1, help='key reduction: smallest rotation tolerance, degrees')
    p.add_argument('--tol-pos', type=float, default=0.5, help='key reduction: translation tolerance, mm')
    p.add_argument('--tol-world', type=float, default=2.0, help='key reduction: per-bone rotation tolerance from this world distance (mm) and the bone reach')
    p.add_argument('--tol-max', type=float, default=2.0, help='key reduction: largest per-bone rotation tolerance, degrees')
    p.add_argument('--no-reduce', action='store_true', help='store every frame (writer v1 output)')
    p.add_argument('--rest-frame', type=int, help='use this source frame (before --start) as the rest pose instead of the armature rest; CMU BVH: 0, its T-pose frame')
    a = p.parse_args()

    z = np.load(a.baked)
    fps = int(z['fps'])
    names = [str(n) for n in z['names']]
    bmap = json.load(open(a.map, encoding='utf8'))
    key = (lambda n: n.rsplit(':', 1)[-1]) if bmap.get('strip_prefix') else (lambda n: n)
    src_index = {key(n): i for i, n in enumerate(names)}
    sk = skeleton.Skeleton(a.skeleton)
    pairs = {}  # target -> source index
    missing = []
    for s, d in bmap['bones'].items():
        if s in src_index and d in sk.index:
            pairs[d] = src_index[s]
        else:
            missing.append(f'{s}->{d}')
    for need in ('j_mainroot', 'j_hip_le', 'j_hip_ri'):
        if need not in pairs:
            raise SystemExit(f'the bone map must give {need}; missing in this source: {missing}')

    frames = z['frames']
    f0 = int(round(a.start * fps)) if a.start is not None else 0
    f1 = int(round(a.end * fps)) if a.end is not None else len(frames) - 1
    frames = frames[f0:f1 + 1]
    F = len(frames)
    rest = z['rest'] if a.rest_frame is None else z['frames'][a.rest_frame]
    Rr = rot_from(rest)                     # per source bone
    Pr = rest[:, :3, 3]
    Rf = [rot_from(frames[:, i]) for i in range(len(names))]
    Pf = frames[:, :, :3, 3]

    # facing: source axes -> game axes
    up = np.array([0, 0, 1.0])
    left = Pr[pairs['j_hip_le']] - Pr[pairs['j_hip_ri']]
    left = left - up * np.dot(left, up)
    left /= np.linalg.norm(left)
    fwd = np.cross(left, up)
    C = Rot.from_matrix(np.array([fwd, left, up]))  # rows: game X, Y, Z in source coordinates

    # target rest world
    twq, twp = sk.world(sk.q, sk.t)
    TR = {d: Rot.from_quat(twq[sk.index[d]]) for d in sk.names}

    def tpos(d):
        return twp[sk.index[d]]

    # scale from the pelvis height above the ankles
    ank_t = 0.5 * (tpos('j_ankle_le') + tpos('j_ankle_ri')) if 'j_ankle_le' in pairs else None
    if ank_t is not None:
        ank_s = 0.5 * (Pr[pairs['j_ankle_le']] + Pr[pairs['j_ankle_ri']])
        scale = (tpos('j_mainroot')[2] - ank_t[2]) / (C.apply(Pr[pairs['j_mainroot']] - ank_s)[2])
    else:
        scale = 1.0

    # alignment per mapped target bone
    A = {}
    for d in sk.names:  # parent-first order
        if d not in pairs:
            continue
        c = AIM.get(d)
        sdir = C.apply(Pr[pairs[c]] - Pr[pairs[d]]) if c in pairs else None
        # an aim shorter than half an inch (in game units, after scaling) has no reliable direction: a BVH gives an
        # exact 0 where joints coincide, the same skeleton through FBX a tiny vector pointing anywhere
        if sdir is not None and np.linalg.norm(sdir) * scale > 0.5 and np.linalg.norm(tpos(c) - tpos(d)) > 0.5:
            A[d] = swing(tpos(c) - tpos(d), sdir)
        else:
            if c in pairs:
                print(f'  {d}: aim to {c} too short, uses its parent alignment')
            anc = sk.parent[sk.index[d]]
            while anc >= 0 and sk.names[anc] not in A:
                anc = sk.parent[anc]
            A[d] = A[sk.names[anc]] if anc >= 0 else Rot.identity()

    # world targets per frame
    Wd = {}
    for d, si in pairs.items():
        D = C * Rf[si] * Rr[si].inv() * C.inv()
        Wd[d] = D * A[d] * TR[d]

    # locals through the hierarchy, frame by frame
    order = sk.names
    LQ = {d: np.zeros((F, 4)) for d in list(pairs) + ['torso_stabilizer']}
    for f in range(F):
        world = {}
        for i, d in enumerate(order):
            pi = sk.parent[i]
            pw = world[order[pi]] if pi >= 0 else Rot.identity()
            if d in pairs:
                w = Rot.from_quat(Wd[d][f].as_quat())
                loc = pw.inv() * w
            elif d == 'torso_stabilizer' and 'j_mainroot' in pairs:
                loc = Rot.from_quat(LQ['j_mainroot'][f]).inv()
            else:
                loc = Rot.from_quat(sk.q[i])
            if d in LQ:
                LQ[d][f] = loc.as_quat()
            world[d] = pw * loc
    # root translation offset
    hips = Pf[:, pairs['j_mainroot']]
    off = C.apply(hips - Pr[pairs['j_mainroot']]) * scale
    floor_mode = a.floor or bmap.get('floor', 'clip')
    if floor_mode == 'clip' and ank_t is not None:
        # height: the rest pose need not stand on the motion's floor (BVH rests sit at the origin), so the vertical
        # offset is the hip height above the clip's floor minus the rest hip height above the rest ankles; the floor
        # is the 5th percentile of the lower ankle's height over the clip.
        lo = np.minimum(C.apply(Pf[:, pairs['j_ankle_le']])[:, 2], C.apply(Pf[:, pairs['j_ankle_ri']])[:, 2])
        floor = np.percentile(lo, 5)
        rest_h = C.apply(Pr[pairs['j_mainroot']] - ank_s)[2]
        off[:, 2] = (C.apply(hips)[:, 2] - floor - rest_h) * scale
    off[:, 2] += a.lift
    if a.root == 'xy0':
        off[:, :2] -= off[0, :2]
    elif a.root == 'lock':
        off[:, :2] = 0

    # loop: blend the tail into the first frame and close the loop
    if a.loop:
        n = min(a.blend, F - 1)
        for d in LQ:
            q = LQ[d]
            for k in range(n):
                f = F - n + k
                w = (k + 1) / (n + 1)
                q0, q1 = q[f], q[0] * (1 if np.dot(q[f], q[0]) >= 0 else -1)
                v = q0 * (1 - w) + q1 * w
                q[f] = v / np.linalg.norm(v)
            LQ[d] = np.concatenate([q, q[:1]])
        for k in range(n):
            f = F - n + k
            w = (k + 1) / (n + 1)
            off[f] = off[f] * (1 - w) + off[0] * w
        off = np.concatenate([off, off[:1]])

    # weapon and carry tags: the world weapon hangs on tag_weapon_right (and j_gun), both children of j_wrist_ri, whose
    # base pose is NOT in the hand; every stock player animation animates them into the grip. Without tracks they
    # keep the base offset and the gun floats beside the body (seen on the console). They get the stock animation's
    # frame-0 local rotation and translation offset, constant, so the grip stays fixed to the wrist (and the other
    # tags, on j_wrist_le and j_spine4, sit where the stock animation puts them).
    grip = {}
    if a.grip:
        g = xanimraw.read(a.grip)
        for n in GRIP_BONES:
            if n in sk.index and g.quat.get(n) is not None:
                grip[n] = (g.sample_quat(n, 0), g.sample_trans(n, 0))
    F2 = len(LQ['j_mainroot'])
    for n, (q, t) in grip.items():
        LQ[n] = np.repeat(np.asarray(q, np.float64)[None], F2, 0)
    bones = [d for d in order if d in LQ]
    trans = {d: None for d in bones}
    for n, (q, t) in grip.items():
        if t is not None:
            trans[n] = np.repeat(np.asarray(t, np.float64)[None], F2, 0)
    trans['j_mainroot'] = off
    red = {} if a.no_reduce else {'tol_rot_deg': a.tol_rot, 'tol_pos_mm': a.tol_pos,
                                  'bone_tol_deg': skeleton.reach_tolerances(sk, a.tol_world, a.tol_rot, a.tol_max)}
    kst = {}
    size = xanimraw.write(a.out, bones, LQ, trans, framerate=fps, looped=a.loop, asset_type=2, version=17,
                          delta_empty=True, stats=kst, **red)
    rep = {'source': str(z['source']), 'map': a.map, 'frames_kept': [f0, f1], 'loop_frames': len(LQ['j_mainroot']),
           'fps': fps, 'looped': a.loop, 'scale': float(scale), 'bones': bones, 'unmapped': missing,
           'facing_source_forward': fwd.tolist(), 'root': a.root, 'floor': floor_mode, 'lift': a.lift, 'grip': a.grip, 'grip_bones': sorted(grip), 'bytes': size,
           'writer_version': xanimraw.WRITER_VERSION, 'key_reduction': None if a.no_reduce else
           {'tol_rot_deg': a.tol_rot, 'tol_pos_mm': a.tol_pos, 'tol_world_mm': a.tol_world, 'tol_max_deg': a.tol_max},
           'keys': kst}
    # checks for the notes: how far the source root travels, and where the body is against the floor (z = 0, the
    # player's feet level) in the result: the lowest joint per frame (below 0 = into the floor, well above = floating)
    g = C.apply(hips) * scale
    rep['source_root_travel_xy'] = float(np.linalg.norm(g[-1, :2] - g[0, :2]))
    rep['source_root_max_from_start_xy'] = float(np.linalg.norm(g[:, :2] - g[0, :2], axis=1).max())
    rep['source_root_height_range'] = [float(g[:, 2].min()), float(g[:, 2].max())]
    back = xanimraw.read(a.out)
    Qb, Tb = xanimraw.expand(back)
    body = [i for i, n in enumerate(sk.names) if n.startswith('j_') and not n.startswith('j_gun')]
    low = []
    for f in range(back.loop_frames):
        _, wp = sk.pose(Qb, Tb, f)
        low.append(float(wp[body, 2].min()))
    low = np.array(low)
    rep['lowest_joint_z'] = {'min': float(low.min()), 'median': float(np.median(low)), 'max': float(low.max())}
    if a.report:
        json.dump(rep, open(a.report, 'w', encoding='utf8', newline='\n'), indent=1)
    print(f'{a.out}: {size} bytes, {len(bones)} bones, {rep["loop_frames"]} loop frames @ {fps} fps, looped {a.loop}, '
          f'scale {scale:.3f}, root {a.root}, floor {floor_mode}; source root travel {rep["source_root_travel_xy"]:.1f} '
          f'(max {rep["source_root_max_from_start_xy"]:.1f}), lowest joint z min/median/max {low.min():.1f}/'
          f'{np.median(low):.1f}/{low.max():.1f}; unmapped {len(missing)}')


if __name__ == '__main__':
    main()
