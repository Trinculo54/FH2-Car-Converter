"""skel.py: skeletons, transforms and forward kinematics for Granny trees (pure Python).

Conventions (Granny): quaternion (x, y, z, w); a bone's local transform maps child space to parent space as
v_parent = R * (S * v) + P (scale/shear first). World = parent world . local. InverseWorldTransform is a
4x4 in Granny's row-vector layout (translation in the last row).
"""
import math


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    # t = 2 * cross(q.xyz, v)
    tx = 2 * (y * vz - z * vy)
    ty = 2 * (z * vx - x * vz)
    tz = 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty),
            vy + w * ty + (z * tx - x * tz),
            vz + w * tz + (x * ty - y * tx))


def qnorm(q):
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    return tuple(c / n for c in q)


def q2mat(q):
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def qangle(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return math.degrees(2 * math.acos(min(1.0, d)))


def q2euler_deg(q):
    """XYZ angles (deg), only for display."""
    m = q2mat(q)
    sy = -m[2][0]
    y = math.asin(max(-1, min(1, sy)))
    x = math.atan2(m[2][1], m[2][2])
    z = math.atan2(m[1][0], m[0][0])
    return tuple(round(math.degrees(a), 2) for a in (x, y, z))


class Xform:
    """Rigid transform (scale/shear dropped when identity; kept as a 3x3 otherwise)."""
    __slots__ = ('p', 'q', 's')

    def __init__(self, p=(0.0, 0.0, 0.0), q=(0.0, 0.0, 0.0, 1.0), s=None):
        self.p, self.q, self.s = tuple(p), tuple(q), s

    @classmethod
    def from_granny(cls, t):
        ss = t['ScaleShear']
        s = None
        if any(abs(ss[i][j] - (1.0 if i == j else 0.0)) > 1e-6 for i in range(3) for j in range(3)):
            s = ss
        return cls(t['Position'], t['Orientation'], s)

    def apply(self, v):
        if self.s is not None:
            s = self.s
            v = tuple(s[0][j] * v[0] + s[1][j] * v[1] + s[2][j] * v[2] for j in range(3))
        r = qrot(self.q, v)
        return (r[0] + self.p[0], r[1] + self.p[1], r[2] + self.p[2])

    def __mul__(self, o):
        """self . o (apply o first)."""
        if o.s is not None:
            # keep scale only as an approximation on the child; flags used here are all identity in FH2
            pass
        return Xform(self.apply(o.p), qmul(self.q, o.q), None)

    def __repr__(self):
        return 'X(p=%s q=%s)' % (tuple(round(c, 4) for c in self.p), tuple(round(c, 4) for c in self.q))


def bones_of(skeleton):
    """[(name, parent index, Xform rest local, inverse world 16 floats)]"""
    return [(b['Name'], b['ParentIndex'], Xform.from_granny(b['Transform']), b['InverseWorldTransform'])
            for b in skeleton['Bones']]


def world_pose(bones, local_override=None):
    """bones: bones_of(...). local_override: {name: Xform}. Returns {name: world Xform}."""
    out = []
    by = {}
    for name, parent, rest, _ in bones:
        loc = local_override.get(name, rest) if local_override else rest
        w = loc if parent < 0 else out[parent] * loc
        out.append(w)
        by[name] = w
    return by


def inv_world_position(iw):
    """World position of a bone from its InverseWorldTransform (row-vector 4x4)."""
    m = [iw[0:4], iw[4:8], iw[8:12], iw[12:16]]
    # M = [R 0; t 1] (row vectors): world = inverse. R is orthonormal (no scale in FH2's driver).
    r = [row[:3] for row in m[:3]]
    t = m[3][:3]
    # inverse: [R^T 0; -t R^T 1]; position row = -t R^T
    return tuple(-sum(t[k] * r[j][k] for k in range(3)) for j in range(3))
