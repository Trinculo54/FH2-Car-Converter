"""curves.py: decode Granny 2.9 curve data (the CurveData variants of transform tracks) and sample them.

decode(variant) -> Curve(format_name, degree, knots[list], controls[list of tuples], dim, identity=False)
Curve.sample(t) -> tuple (quaternions normalised; Granny's order x, y, z, w)

Tables/constants checked against FH2's exe (Granny 2.9.20.1):
  scale/offset pairs for the D4n quaternion formats at VA 0x142360140 (16 x (scale, offset) floats),
  1/32767 at VA 0x142363544.
The quadratic sampler matches SampleBSpline2x1..2x4 (0x1401f1590.., plain non-uniform de Boor on the span
[ti[-1], ti[0]) with controls pi[-2..0]). End handling (ConstructBSplineBuffers) is approximated: the first
control is repeated before the start (exact: the value at t=0 is then P0) and the last knot repeated past
the end.
"""
import bisect
import math
import struct

# (scale, offset) per 4-bit selector; VA 0x142360140 in forza_durango_release_final.exe
QUAT_TABLE = [(1.4142135, -0.70710677), (0.70710677, -0.35355338), (0.35355338, -0.53033006),
              (0.35355338, -0.17677669), (0.35355338, 0.17677669), (0.17677669, -0.17677669),
              (0.17677669, -0.088388346), (0.17677669, 0.0),
              (-1.4142135, 0.70710677), (-0.70710677, 0.35355338), (-0.35355338, 0.53033006),
              (-0.35355338, 0.17677669), (-0.35355338, -0.17677669), (-0.17677669, 0.17677669),
              (-0.17677669, 0.088388346), (-0.17677669, -0.0)]

IDENTITY = {3: (0.0, 0.0, 0.0), 4: (0.0, 0.0, 0.0, 1.0), 9: (1.0, 0, 0, 0, 1.0, 0, 0, 0, 1.0)}


def f32_from_trunc(u16):
    return struct.unpack('<f', struct.pack('<I', u16 << 16))[0]


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


class Curve:
    __slots__ = ('format', 'degree', 'knots', 'controls', 'dim', 'identity', 'quat')

    def __init__(self, fmt, degree, knots, controls, dim, identity=False, quat=False):
        self.format, self.degree, self.knots, self.controls = fmt, degree, knots, controls
        self.dim, self.identity, self.quat = dim, identity, quat

    def __repr__(self):
        return '<%s deg%d %d knots dim%d>' % (self.format, self.degree, len(self.knots), self.dim)

    @property
    def constant(self):
        return len(self.controls) <= 1

    def sample(self, t):
        c = self.controls
        if not c:
            return IDENTITY.get(self.dim, (0.0,) * self.dim)
        if len(c) == 1:
            v = c[0]
        else:
            v = sample_bspline(self.degree, self.knots, c, t)
        if self.quat:
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            v = tuple(x / n for x in v)
        return v


def sample_bspline(degree, T, P, t):
    n = len(T)
    k = bisect.bisect_right(T, t)        # first knot > t
    if k <= 0:
        k = 1
    if k >= n:
        k = n - 1
        t = min(t, T[-1])
    dim = len(P[0])
    if degree == 0:
        return P[k - 1]
    if degree == 1:
        t0, t1 = T[k - 1], T[k]
        b = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
        return tuple(P[k - 1][j] * (1 - b) + P[k][j] * b for j in range(dim))
    if degree == 2:
        tm2 = T[k - 2] if k >= 2 else 2 * T[0] - T[1]
        tm1, t0 = T[k - 1], T[k]
        t1 = T[k + 1] if k + 1 < n else T[n - 1]
        pm2 = P[k - 2] if k >= 2 else P[0]
        pm1, p0 = P[k - 1], P[k]
        a = (t - tm2) / (t0 - tm2) if t0 > tm2 else 0.0
        b = (t - tm1) / (t0 - tm1) if t0 > tm1 else 0.0
        c = (t - tm1) / (t1 - tm1) if t1 > tm1 else 1.0
        w2 = 1 - (a + b - a * b)
        w1 = (a + b - a * b) - b * c
        w0 = b * c
        return tuple(pm2[j] * w2 + pm1[j] * w1 + p0[j] * w0 for j in range(dim))
    if degree == 3:
        # general de Boor on [T[k-1], T[k])
        idx = [min(max(i, 0), n - 1) for i in range(k - 3, k + 1)]
        d = [list(P[i]) for i in idx]
        kn = lambda i: T[min(max(i, 0), n - 1)]  # noqa: E731
        for r in range(1, 4):
            for j in range(3, r - 1, -1):
                i = k - 3 + j
                lo, hi = kn(i - 1), kn(i + 3 - r)
                al = (t - lo) / (hi - lo) if hi > lo else 0.0
                d[j] = [(1 - al) * d[j - 1][m] + al * d[j][m] for m in range(dim)]
        return tuple(d[3])
    raise ValueError('degree %d' % degree)


def _d4n(kc, n, entries, bits):
    """Quaternion controls of D4nK16uC15u (bits=15) / D4nK8uC7u (bits=7)."""
    q = (1.0 / 32767.0) if bits == 15 else (1.0 / 127.0)
    top = 1 << bits
    mask = top - 1
    sc, of = [], []
    for i in range(4):
        s, o = QUAT_TABLE[(entries >> (4 * i)) & 15]
        sc.append(f32(s * f32(q)))
        of.append(o)
    out = []
    for i in range(n):
        a, b, c = kc[n + 3 * i], kc[n + 3 * i + 1], kc[n + 3 * i + 2]
        s1 = (2 if b & top else 0) | (1 if c & top else 0)
        s2 = (s1 + 1) & 3
        s3 = (s2 + 1) & 3
        s4 = (s3 + 1) & 3
        da = (a & mask) * sc[s2] + of[s2]
        db = (b & mask) * sc[s3] + of[s3]
        dc = (c & mask) * sc[s4] + of[s4]
        r = 1.0 - (da * da + db * db + dc * dc)
        dd = math.sqrt(r) if r > 0 else 0.0
        if a & top:
            dd = -dd
        f = [0.0] * 4
        f[s2], f[s3], f[s4], f[s1] = da, db, dc, dd
        out.append(tuple(f))
    return out


def decode(variant, quat=False):
    """variant: gr2.Variant of a CurveData. quat: the curve is an orientation (normalise samples)."""
    if variant is None or variant.type is None or variant.obj is None:
        return Curve('none', 0, [], [], 0, identity=True)
    name = variant.type[0].name.replace('CurveDataHeader_', '')
    o = variant.obj
    hdr = o[variant.type[0].name]
    deg = hdr['Degree']
    if name == 'DaIdentity':
        return Curve(name, deg, [], [], o['Dimension'], identity=True, quat=quat)
    if name in ('D3Constant32f', 'D4Constant32f'):
        c = tuple(o['Controls'])
        return Curve(name, deg, [0.0], [c], len(c), quat=quat)
    if name == 'DaConstant32f':
        c = tuple(o['Controls'])
        return Curve(name, deg, [0.0], [c], len(c), quat=quat)
    if name == 'DaK32fC32f':
        k, c = o['Knots'], o['Controls']
        dim = len(c) // len(k) if k else 0
        return Curve(name, deg, list(k), [tuple(c[i * dim:(i + 1) * dim]) for i in range(len(k))], dim, quat=quat)
    if name == 'DaKeyframes32f':
        dim = o['Dimension']
        c = o['Controls']
        n = len(c) // dim
        return Curve(name, deg, [float(i) for i in range(n)], [tuple(c[i * dim:(i + 1) * dim]) for i in range(n)],
                     dim, quat=quat)
    if name in ('D4nK16uC15u', 'D4nK8uC7u'):
        kc = o['KnotsControls']
        n = len(kc) // 4
        s = o['OneOverKnotScale']
        knots = [kc[i] / s for i in range(n)]
        return Curve(name, deg, knots, _d4n(kc, n, o['ScaleOffsetTableEntries'], 15 if '16u' in name else 7), 4,
                     quat=True)
    if name in ('D3K16uC16u', 'D3K8uC8u'):
        kc = o['KnotsControls']
        n = len(kc) // 4
        s = f32_from_trunc(o['OneOverKnotScaleTrunc'])
        sc, of = o['ControlScales'], o['ControlOffsets']
        knots = [kc[i] / s for i in range(n)]
        ctr = [tuple(kc[n + 3 * i + j] * sc[j] + of[j] for j in range(3)) for i in range(n)]
        return Curve(name, deg, knots, ctr, 3, quat=quat)
    if name in ('D3I1K16uC16u', 'D3I1K8uC8u'):
        kc = o['KnotsControls']
        n = len(kc) // 2
        s = f32_from_trunc(o['OneOverKnotScaleTrunc'])
        sc, of = o['ControlScales'], o['ControlOffsets']
        knots = [kc[i] / s for i in range(n)]
        ctr = [tuple(kc[n + i] * sc[j] + of[j] for j in range(3)) for i in range(n)]
        return Curve(name, deg, knots, ctr, 3, quat=quat)
    if name in ('D3I1K32fC32f',):
        kc = o['KnotsControls']
        n = len(kc) // 2
        sc, of = o['ControlScales'], o['ControlOffsets']
        ctr = [tuple(kc[n + i] * sc[j] + of[j] for j in range(3)) for i in range(n)]
        return Curve(name, deg, list(kc[:n]), ctr, 3, quat=quat)
    if name in ('D9I1K16uC16u', 'D9I1K8uC8u'):
        kc = o['KnotsControls']
        n = len(kc) // 2
        s = f32_from_trunc(o['OneOverKnotScaleTrunc'])
        sc, of = o['ControlScale'], o['ControlOffset']
        knots = [kc[i] / s for i in range(n)]
        ctr = []
        for i in range(n):
            v = kc[n + i] * sc + of
            ctr.append((v, 0, 0, 0, v, 0, 0, 0, v))
        return Curve(name, deg, knots, ctr, 9, quat=quat)
    if name in ('D9I3K16uC16u', 'D9I3K8uC8u'):
        kc = o['KnotsControls']
        n = len(kc) // 4
        s = f32_from_trunc(o['OneOverKnotScaleTrunc'])
        sc, of = o['ControlScales'], o['ControlOffsets']
        knots = [kc[i] / s for i in range(n)]
        ctr = []
        for i in range(n):
            x, y, z = (kc[n + 3 * i + j] * sc[j] + of[j] for j in range(3))
            ctr.append((x, 0, 0, 0, y, 0, 0, 0, z))
        return Curve(name, deg, knots, ctr, 9, quat=quat)
    raise ValueError('curve format %s not handled' % name)
