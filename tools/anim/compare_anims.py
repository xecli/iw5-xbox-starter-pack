"""Decoded comparison of two compiled animations: header fields, bone set, and per bone the largest rotation
difference (degrees) and translation difference (units) over every loop frame.

Usage: python compare_anims.py <a> <b> [--top N]
"""
import sys

import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xanimraw  # noqa: E402


def main():
    a = xanimraw.read(sys.argv[1])
    b = xanimraw.read(sys.argv[2])
    top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 8
    for f in ('version', 'flags', 'looped', 'delta', 'asset_type', 'framerate', 'numframes_field', 'loop_frames'):
        va, vb = getattr(a, f), getattr(b, f)
        print(f'{f:16s} {va!s:8s} {vb!s:8s} {"" if va == vb else "DIFF"}')
    print(f'bones            {len(a.bones):<8d} {len(b.bones):<8d} same set: {set(a.bones) == set(b.bones)}')
    print(f'notifies         {a.notifies} {b.notifies}')
    Qa, Ta = xanimraw.expand(a)
    Qb, Tb = xanimraw.expand(b)
    n = min(a.loop_frames, b.loop_frames)
    if a.loop_frames != b.loop_frames:
        print(f'frame counts differ: the first {n} frames are compared')
    for D in (Qa, Ta, Qb, Tb):
        for k in D:
            if D[k] is not None:
                D[k] = D[k][:n]
    rows = []
    for n in sorted(set(a.bones) & set(b.bones)):
        qa, qb = Qa[n], Qb[n]
        if (qa is None) != (qb is None):
            rows.append((999, 0, n, 'quat track only in one'))
            continue
        ang = 0.0
        if qa is not None:
            d = np.abs((qa * qb).sum(1)).clip(0, 1)
            ang = float(np.degrees(2 * np.arccos(d)).max())
        ta, tb = Ta[n], Tb[n]
        if (ta is None) != (tb is None):
            # a constant track equal to the base pose may be dropped; report it
            rows.append((ang, 999, n, 'trans track only in one'))
            continue
        dt = 0.0 if ta is None else float(np.abs(ta - tb).max())
        rows.append((ang, dt, n, ''))
    rows.sort(key=lambda r: -max(r[0], r[1] * 10))
    print(f'max rotation diff {max(r[0] for r in rows):.4f} deg, max translation diff {max(r[1] for r in rows):.5f}')
    for r in rows[:top]:
        print(f'  {r[2]:28s} rot {r[0]:9.4f} deg  trans {r[1]:9.5f}  {r[3]}')


if __name__ == '__main__':
    main()
