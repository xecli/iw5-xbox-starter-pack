"""Minimal glTF 2.0 reading and writing (numpy), shared by the model tools.

Reads .glb (as the IW5 Xbox Unlinker exports models) and .gltf with an embedded base64 buffer (as upstream OAT
exports models of other games). Coordinates: the exporters put the model's bones under a root node rotated -90 degrees about X,
so mesh positions are in glTF space (x, z, -y of the game); game_to_gltf / gltf_to_game convert.
"""
import base64
import json
import struct

import numpy as np

CTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def load(path):
    b = open(path, 'rb').read()
    if b[:4] == b'glTF':
        o, chunks = 12, []
        while o < len(b):
            n, _t = struct.unpack_from('<I4s', b, o)
            chunks.append(b[o + 8:o + 8 + n])
            o += 8 + n
        return json.loads(chunks[0]), chunks[1]
    j = json.loads(b)
    uri = j['buffers'][0]['uri']
    return j, base64.b64decode(uri.split(',', 1)[1])


def accessor(j, buf, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    dt = np.dtype(CTYPES[a['componentType']])
    n = NCOMP[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', 0) or dt.itemsize * n
    count = a['count']
    raw = np.frombuffer(buf, np.uint8, (count - 1) * stride + dt.itemsize * n, off)
    arr = np.lib.stride_tricks.as_strided(raw, (count, dt.itemsize * n), (stride, 1)).copy().view(dt).reshape(count, n)
    return arr.copy() if n > 1 else arr.reshape(count).copy()


def node_by_name(j, name):
    for i, n in enumerate(j['nodes']):
        if n.get('name') == name:
            return i
    return None


def quat_to_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def local_matrix(n):
    m = np.eye(4)
    m[:3, :3] = quat_to_mat(n.get('rotation', [0, 0, 0, 1]))
    m[:3, 3] = n.get('translation', [0, 0, 0])
    return m


def global_matrices(j):
    parent = {}
    for i, n in enumerate(j['nodes']):
        for c in n.get('children', []):
            parent[c] = i
    out = {}

    def g(i):
        if i not in out:
            m = local_matrix(j['nodes'][i])
            out[i] = (g(parent[i]) @ m) if i in parent else m
        return out[i]

    for i in range(len(j['nodes'])):
        g(i)
    return out, parent


def gltf_to_game(p):
    p = np.asarray(p, dtype=np.float64)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def game_to_gltf(p):
    p = np.asarray(p, dtype=np.float64)
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


class Writer:
    """Collects buffer views and accessors and writes one .glb."""

    def __init__(self):
        self.bin = bytearray()
        self.views, self.accs = [], []

    def add(self, arr, ctype, typ, target=None, minmax=False):
        arr = np.ascontiguousarray(arr, dtype=CTYPES[ctype])
        while len(self.bin) % 4:
            self.bin.append(0)
        view = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': arr.nbytes}
        if target:
            view['target'] = target
        self.bin += arr.tobytes()
        self.views.append(view)
        acc = {'bufferView': len(self.views) - 1, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
        if minmax:
            flat = arr.reshape(arr.shape[0], -1)
            acc['min'] = [float(x) for x in flat.min(0)]
            acc['max'] = [float(x) for x in flat.max(0)]
        self.accs.append(acc)
        return len(self.accs) - 1

    def write(self, path, j):
        while len(self.bin) % 4:
            self.bin.append(0)
        j['buffers'] = [{'byteLength': len(self.bin)}]
        j['bufferViews'] = self.views
        j['accessors'] = self.accs
        js = json.dumps(j, separators=(',', ':')).encode('utf8')
        js += b' ' * (-len(js) % 4)
        out = struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(self.bin), b'BIN\0') + bytes(self.bin)
        with open(path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 12 + len(out)) + out)
