"""Compares the skeleton of an exported glb with the donor's: joint names, order, parents, local TRS, inverse bind
matrices, plus mesh bounds and per-vertex joints. python -I compare_skel.py <donor glb> <new glb>"""
import json
import struct
import sys

import numpy as np

COMP = {5126: ('f', 4), 5123: ('H', 2), 5121: ('B', 1), 5125: ('I', 4)}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def load(p):
    b = open(p, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + n])
    return j, b, 20 + n + 8


def acc(j, b, bo, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    c, s = COMP[a['componentType']]
    k = NC[a['type']]
    stride = bv.get('byteStride', s * k)
    st = bo + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.array([struct.unpack_from('<' + c * k, b, st + r * stride) for r in range(a['count'])], np.float64)


def skel(p):
    j, b, bo = load(p)
    sk = j['skins'][0]
    names = [j['nodes'][i]['name'] for i in sk['joints']]
    parent = {}
    for i, nd in enumerate(j['nodes']):
        for c in nd.get('children', []):
            parent[c] = i
    # a parent that is not a joint (the armature node, named after the model) counts as no parent
    par = [j['nodes'][parent[i]]['name'] if i in parent and parent[i] in sk['joints'] else None for i in sk['joints']]
    trs = [(np.array(j['nodes'][i].get('translation', [0, 0, 0])), np.array(j['nodes'][i].get('rotation', [0, 0, 0, 1])),
            np.array(j['nodes'][i].get('scale', [1, 1, 1]))) for i in sk['joints']]
    ibm = acc(j, b, bo, sk['inverseBindMatrices']) if 'inverseBindMatrices' in sk else None
    return j, b, bo, names, par, trs, ibm


def main():
    d, n = skel(sys.argv[1]), skel(sys.argv[2])
    ok = True
    out = []
    out.append(f'joints donor {len(d[3])}, new {len(n[3])}; same names and order: {d[3] == n[3]}')
    ok &= d[3] == n[3]
    if d[3] == n[3]:
        pmis = [x for x, a, c in zip(d[3], d[4], n[4]) if a != c and not (a is None or c is None)]
        out.append(f'parents differ: {pmis}; root parent donor {d[4][0]} new {n[4][0]}')
        ok &= not pmis
        worst_t = max(float(np.abs(a[0] - c[0]).max()) for a, c in zip(d[5], n[5]))
        worst_r = max(min(float(np.abs(a[1] - c[1]).max()), float(np.abs(a[1] + c[1]).max())) for a, c in zip(d[5], n[5]))
        worst_s = max(float(np.abs(a[2] - c[2]).max()) for a, c in zip(d[5], n[5]))
        out.append(f'local TRS max diff: translation {worst_t:.5f}, rotation (quat) {worst_r:.5f}, scale {worst_s:.5f}')
        ok &= worst_t < 1e-3 and worst_r < 1e-3 and worst_s < 1e-3
        if d[6] is not None and n[6] is not None:
            wi = float(np.abs(d[6] - n[6]).max())
            out.append(f'inverse bind matrices max diff {wi:.5f}')
            ok &= wi < 1e-3
    j, b, bo = n[0], n[1], n[2]
    for me in j['meshes']:
        for pr in me['primitives']:
            P = acc(j, b, bo, pr['attributes']['POSITION'])
            J = acc(j, b, bo, pr['attributes']['JOINTS_0'])
            W = acc(j, b, bo, pr['attributes']['WEIGHTS_0'])
            used = sorted(set(n[3][int(J[r, np.argmax(W[r])])] for r in range(len(J))))
            rigid = bool(np.all(W.max(1) > 0.999))
            out.append(f'mesh {me.get("name")}: {len(P)} vertices, bounds {P.min(0).round(2).tolist()} .. '
                       f'{P.max(0).round(2).tolist()}, joints used {used}, rigid {rigid}, material '
                       f'{j["materials"][pr["material"]]["name"] if "material" in pr else None}')
            ok &= rigid
    extra = [nd.get('name') for nd in j['nodes'] if 'mesh' not in nd and nd.get('name') not in n[3]]
    out.append(f'nodes that are neither joint nor mesh: {extra}')
    out.append('SKELETON ' + ('SAME' if ok else 'DIFFERS'))
    print('\n'.join(out))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
