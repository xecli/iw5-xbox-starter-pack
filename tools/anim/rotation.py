"""Rotations as 3x3 matrices (numpy), with the few operations retarget.py needs.

A Rot holds one matrix (3, 3) or a stack (N, 3, 3). a * b applies b first, then a (as matrices: a @ b); stacks and
single rotations combine element by element or by broadcasting. Quaternions are x, y, z, w.
"""
import numpy as np


def _orthonormal(m):
    u, _s, vt = np.linalg.svd(m)
    r = u @ vt
    d = np.linalg.det(r)
    if np.ndim(d) == 0:
        if d < 0:
            u[..., :, -1] *= -1
            r = u @ vt
    elif (d < 0).any():
        u[d < 0, :, -1] *= -1
        r = u @ vt
    return r


def quat_to_matrix(q):
    q = np.asarray(q, np.float64)
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    x, y, z, w = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([
        np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
        np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
        np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def matrix_to_quat(m):
    m = np.asarray(m, np.float64)
    single = m.ndim == 2
    m = m.reshape(-1, 3, 3)
    out = np.zeros((len(m), 4))
    for i, r in enumerate(m):
        t = np.trace(r)
        if t > 0:
            s = np.sqrt(t + 1.0) * 2
            q = [(r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s, 0.25 * s]
        elif r[0, 0] > r[1, 1] and r[0, 0] > r[2, 2]:
            s = np.sqrt(1.0 + r[0, 0] - r[1, 1] - r[2, 2]) * 2
            q = [0.25 * s, (r[0, 1] + r[1, 0]) / s, (r[0, 2] + r[2, 0]) / s, (r[2, 1] - r[1, 2]) / s]
        elif r[1, 1] > r[2, 2]:
            s = np.sqrt(1.0 + r[1, 1] - r[0, 0] - r[2, 2]) * 2
            q = [(r[0, 1] + r[1, 0]) / s, 0.25 * s, (r[1, 2] + r[2, 1]) / s, (r[0, 2] - r[2, 0]) / s]
        else:
            s = np.sqrt(1.0 + r[2, 2] - r[0, 0] - r[1, 1]) * 2
            q = [(r[0, 2] + r[2, 0]) / s, (r[1, 2] + r[2, 1]) / s, 0.25 * s, (r[1, 0] - r[0, 1]) / s]
        q = np.array(q)
        out[i] = q / np.linalg.norm(q)
    return out[0] if single else out


class Rot:
    def __init__(self, m):
        self.m = np.asarray(m, np.float64)

    @classmethod
    def from_matrix(cls, m):
        return cls(_orthonormal(np.asarray(m, np.float64)))

    @classmethod
    def from_quat(cls, q):
        return cls(quat_to_matrix(q))

    @classmethod
    def from_rotvec(cls, v):
        v = np.asarray(v, np.float64)
        ang = np.linalg.norm(v)
        if ang < 1e-15:
            return cls.identity()
        k = v / ang
        kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        return cls(np.eye(3) + np.sin(ang) * kx + (1 - np.cos(ang)) * kx @ kx)

    @classmethod
    def identity(cls):
        return cls(np.eye(3))

    def __mul__(self, other):
        return Rot(np.matmul(self.m, other.m))

    def __getitem__(self, i):
        return Rot(self.m[i])

    def __len__(self):
        return len(self.m) if self.m.ndim == 3 else 1

    def inv(self):
        return Rot(np.swapaxes(self.m, -1, -2))

    def apply(self, v):
        v = np.asarray(v, np.float64)
        if self.m.ndim == 2:
            return v @ self.m.T
        return np.einsum('nij,nj->ni', self.m, v)

    def as_quat(self):
        return matrix_to_quat(self.m)

    def as_matrix(self):
        return self.m.copy()
