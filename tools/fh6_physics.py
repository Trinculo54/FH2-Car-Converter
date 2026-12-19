"""physicsdefinition.bin (car collision hulls) for Forza Horizon 2 (version 20) and Forza Horizon 6 (version 31);
Forza Horizon 5's (version 30) and Forza Motorsport's (version 14) are read too.

Layout (little-endian; offsets in bytes). Read from all 354 FH2 and 691 FH6 car files (each rebuilds byte-exact from
what's parsed); converting FH6's file gives FH2's own byte for byte for 114 of the 177 cars in both games (the rest
are hulls FH6 made again for the same bodies). docs/fh2-cars.md has the findings.
Field names in [brackets] come from ForzaTech Studio's PhysicsDefinitionParser.cs as summarised in
docs/research/forzatech-studio.md 6.3; the values/formulas are from the game data.

  0   u64  [definition count] 1
  8   u32  version            20 = FH2, 31 = FH6 (30 = FH5, FH6's layout)
  12  i32  [type] 1 (vehicle)
  16  f32  [mass] 0
  20  f32[9]  [inertia] 0
  56  f32[9]  [inverse inertia] NaN (0xFFC00000) -- always, in both games
  92  f32[3]  [half extents] AABB half size of all points (FH6: grown by the point radius w = 0.0001)
  104 f32     [radius] max |point| measured from the car origin (w not added)
  108 f32[3]  [graphics offset] 0
  120 i32     [child count] 0
  124 f32[3]  [AABB centre offset] AABB centre
  136 u32  shape count
  shapes, each 56 + 16*n bytes
    +0  u32  5                  [shape type 5 = point cloud], a convex hull's points
    +4  u32  48 + 16*n          [size] of the rest of the shape
    +8  u32  flags              0x05 | collision-layer bits 0x100/0x200/0x400; FH6 adds 0x800 to every shape
    +12 u32  0
    +16 u32  FH2: 48 (start of points, from +8)   FH6: 0
    +20 u32  0
    +24 u32  n                  point count
    +28 u32  0
    +32 u32  FH2: 48 + 16*n (end of points)       FH6: 0
    +36 u32[5] 0
    +56 f32[4*n]  points x, y, z, w   (w: FH2 0.0, FH6 0.0001)
  tail
    FH2: u64 0                                  [MaxGlobalIndex]
    FH6: u32 nmap; nmap * { u32 shape index, u32 k, u8[k] body ids }    (FTS: v >= 24)
         then 16 constant bytes: u32 0, u32 0, u32 1, i32 -1

Forza Horizon 5 is version 30, read from all 933 of its cars (each rebuilds byte-exact): FH6's layout in every
field, hull map and trailer included, so it is parsed, converted and written as FH6's with its own version word.
Converting it gives FH2's own file byte for byte for 154 of the 236 cars in both games.

Forza Motorsport (2023) is version 14, read from all 682 of its cars: FH2's layout (the shapes' 48 and end offsets,
w 0.0, bounds worked out FH2's way) but for
  20  f32[9]  [inertia] NaN, as the inverse is
  108 f32[3]  [graphics offset] NaN
  tail        12 zero bytes
and its hulls: one of every layer (flags 0xF05, 64 points on 615 cars) with its floor near the ground (median
-0.014 m, as low as -0.145), where the Horizon games have a pair, 0x605 with its floor at 0 and 0x305 the same points
with those under 0.2 m lifted to it (295 of FH2's 354 cars exactly so; lifted to 0.2 on 270, 0.1 on 21). 29 cars have
two or three hulls: the open-wheelers' second and third are boxes round the front and the rear wheels, wider than the
first, which is the tub alone.
"""
import struct
import numpy as np

V_FM = 14
V_FH2 = 20
V_FH5 = 30
V_FH6 = 31
FH6_FORM = (V_FH5, V_FH6)   # FH6's layout: no shape offsets, w 0.0001, the hull map and trailer at the end
NAN_WORD = 0xFFC00000
QUIET_NAN = 0x7FC00000    # the bits any quiet NaN has (one Forza Motorsport car has 0xFFFFFFFF for one)
SHAPE_TYPE_HULL = 5
FLAG_FH6_ONLY = 0x800


class PhysicsDef:
    def __init__(self):
        self.version = None
        self.half = None      # (3,) float32 as stored
        self.radius = None
        self.center = None
        self.shapes = []      # list of dict(flags, verts (n,4) float32, raw_hdr tuple of 14 u32)
        self.hull_map = []    # FH6 only: list of (shape_index, [u8 ids])
        self.trailer = None   # FH6 only: the 4 words after the map
        self.raw_tail = b''

    def __repr__(self):
        return '<PhysicsDef v%d shapes=%s map=%s>' % (
            self.version, [('%04x' % s['flags'], len(s['verts'])) for s in self.shapes], self.hull_map)


def parse(data):
    """Parse a v20 or v31 physicsdefinition.bin, FH5's v30 (FH6's layout) or Forza Motorsport's v14. Raises
    ValueError on anything unexpected."""
    b = bytes(data)
    if len(b) < 140:
        raise ValueError('too short')
    w0, w1, ver, w3 = struct.unpack_from('<4I', b, 0)
    if (w0, w1, w3) != (1, 0, 1) or ver not in (V_FM, V_FH2, V_FH5, V_FH6):
        raise ValueError('bad header %r' % ((w0, w1, ver, w3),))
    p = PhysicsDef()
    p.version = ver
    w = struct.unpack_from('<10I', b, 16)
    if ver == V_FM:
        if w[0] or any(x & QUIET_NAN != QUIET_NAN for x in w[1:]):
            raise ValueError('v14: words at 16..55 not 0 and nine NaNs')
    elif any(w):
        raise ValueError('nonzero words at 16..55')
    if any(x != NAN_WORD for x in struct.unpack_from('<9I', b, 56)):
        raise ValueError('expected NaN block at 56..91')
    p.half = np.frombuffer(b, '<f4', 3, 92).copy()
    p.radius = np.frombuffer(b, '<f4', 1, 104)[0]
    w = struct.unpack_from('<4I', b, 108)
    if ver == V_FM:
        if w[3] or any(x & QUIET_NAN != QUIET_NAN for x in w[:3]):
            raise ValueError('v14: words at 108..123 not three NaNs and 0')
    elif any(w):
        raise ValueError('nonzero words at 108..123')
    p.center = np.frombuffer(b, '<f4', 3, 124).copy()
    n = struct.unpack_from('<I', b, 136)[0]
    off = 140
    for i in range(n):
        h = struct.unpack_from('<14I', b, off)
        typ, size, flags, z3, voff, z5, cnt, z7, vend = h[:9]
        if typ != SHAPE_TYPE_HULL:
            raise ValueError('shape %d: unknown type %d' % (i, typ))
        if size != 48 + 16 * cnt:
            raise ValueError('shape %d: size %d != 48+16*%d' % (i, size, cnt))
        if any(h[9:]) or z3 or z5 or z7:
            raise ValueError('shape %d: unexpected nonzero header words %r' % (i, h))
        if ver not in FH6_FORM and (voff, vend) != (48, size):
            raise ValueError('shape %d: v%d offsets %r' % (i, ver, (voff, vend)))
        if ver in FH6_FORM and (voff, vend) != (0, 0):
            raise ValueError('shape %d: v%d offsets %r' % (i, ver, (voff, vend)))
        off += 56
        v = np.frombuffer(b, '<f4', cnt * 4, off).reshape(cnt, 4).copy()
        off += 16 * cnt
        p.shapes.append({'flags': flags, 'verts': v, 'raw_hdr': h})
    tail = b[off:]
    p.raw_tail = tail
    if ver == V_FH2:
        if tail != b'\0' * 8:
            raise ValueError('unexpected v20 tail %s' % tail.hex())
    elif ver == V_FM:
        if tail != b'\0' * 12:
            raise ValueError('unexpected v14 tail %s' % tail.hex())
    else:
        t = 0
        nmap = struct.unpack_from('<I', tail, t)[0]; t += 4
        for _ in range(nmap):
            idx, k = struct.unpack_from('<II', tail, t); t += 8
            ids = list(tail[t:t + k]); t += k
            p.hull_map.append((idx, ids))
        p.trailer = struct.unpack_from('<IIIi', tail, t); t += 16
        if t != len(tail):
            raise ValueError('v%d tail: %d trailing bytes' % (ver, len(tail) - t))
        if p.trailer != (0, 0, 1, -1):
            raise ValueError('v%d trailer %r' % (ver, p.trailer))
    return p


def bounds(verts_list, radius_pad=0.0):
    """Header bound fields exactly as the games compute them (float32):
    centre = ((min - r) + (max + r)) * 0.5, half = ((max + r) - (min - r)) * 0.5, sphere = max |v| (no r)."""
    F = np.float32
    allv = np.concatenate([np.asarray(v, np.float32)[:, :3] for v in verts_list])
    mn = allv.min(0); mx = allv.max(0)
    r = F(radius_pad)
    lo = mn - r; hi = mx + r
    center = (lo + hi) * F(0.5)
    half = (hi - lo) * F(0.5)
    rad = np.sqrt((allv * allv).sum(1)).max().astype(F)
    return half.astype(F), F(rad), center.astype(F)


def build(shapes, version=V_FH2, hull_map=None):
    """Serialise. shapes: list of (flags, verts (n,3|4)). Vertex w is forced to the version's convex radius."""
    F = np.float32
    wpad = F(0.0) if version == V_FH2 else F(0.0001)
    vlist = []
    for flags, v in shapes:
        v = np.asarray(v, F)
        out = np.empty((len(v), 4), F)
        out[:, :3] = v[:, :3]
        out[:, 3] = wpad
        vlist.append((flags, out))
    half, rad, center = bounds([v for _, v in vlist], wpad)
    out = bytearray()
    out += struct.pack('<4I', 1, 0, version, 1)
    out += b'\0' * 40
    out += struct.pack('<I', NAN_WORD) * 9
    out += half.astype('<f4').tobytes() + struct.pack('<f', rad)
    out += b'\0' * 16
    out += center.astype('<f4').tobytes()
    out += struct.pack('<I', len(vlist))
    for flags, v in vlist:
        n = len(v); size = 48 + 16 * n
        if version == V_FH2:
            out += struct.pack('<14I', SHAPE_TYPE_HULL, size, flags, 0, 48, 0, n, 0, size, 0, 0, 0, 0, 0)
        else:
            out += struct.pack('<14I', SHAPE_TYPE_HULL, size, flags, 0, 0, 0, n, 0, 0, 0, 0, 0, 0, 0)
        out += v.astype('<f4').tobytes()
    if version == V_FH2:
        out += b'\0' * 8
    else:
        hull_map = hull_map or []
        out += struct.pack('<I', len(hull_map))
        for idx, ids in hull_map:
            out += struct.pack('<II', idx, len(ids)) + bytes(ids)
        out += struct.pack('<IIIi', 0, 0, 1, -1)
    return bytes(out)


def _first_per_layer(p, indices):
    seen = set(); keep = []
    for idx in sorted(indices):
        layer = p.shapes[idx]['flags'] & ~FLAG_FH6_ONLY
        if layer in seen:
            continue
        seen.add(layer); keep.append(idx)
    return keep


def stock_shape_indices(p, body_id=0):
    """Indices of the FH6 shapes used by one body upgrade (default the stock body, id 0).

    FH6 files with several bodies store all 0xE05 hulls, then all 0xB05 hulls in the same order, and a
    hull map (shape index -> body ids; an id is List_UpgradeCarBody.Id % 1000, low byte).
    - mapped file: the shapes whose id list contains body_id (one per collision layer);
    - unmapped file with repeated 0xE05/0xB05 layers (4 FH6 cars, e.g. TOY_GT86_13): the first of each layer;
    - otherwise every shape (this includes the 0xF05 traffic-style files with 1 or 3 shapes)."""
    if p.hull_map:
        sel = [idx for idx, ids in p.hull_map if (body_id & 0xFF) in ids]
        if not sel:
            raise ValueError('no hull mapped to body id %d: %r' % (body_id, p.hull_map))
        return _first_per_layer(p, sel)
    layers = [s['flags'] & ~FLAG_FH6_ONLY for s in p.shapes]
    if any(layers.count(l) > 1 for l in (0x605, 0x305)):
        return _first_per_layer(p, range(len(p.shapes)))
    return list(range(len(p.shapes)))


FH2_MAX_VERTS_SEEN = 126   # largest hull in the 354 FH2 cars (0x605 layer); FH6's 0xE05/0xB05 hulls stay <= 115
FH2_FLOOR_LIFT = 0.2       # where FH2's second hull has its floor (270 of its 354 cars; 21 have 0.1)
WHEEL_BOX_TOP = 0.75       # Forza Motorsport's wheel boxes' tops are 0.43 to 0.71 m up; a wing's box 1.10 m


def hull_round(verts_list, most=FH2_MAX_VERTS_SEEN, directions=200000):
    """The corners of the convex hull round several hulls' points: the points furthest out along each of many
    directions (the same every run), so never one inside or in the middle of a face. A corner so blunt that no
    direction finds it is lost, with next to none of the shape. Over `most`, the corners most directions find are
    kept. Returns (n, 3) float32, in the points' own order."""
    pts = np.concatenate([np.asarray(v, np.float64)[:, :3] for v in verts_list])
    d = np.random.default_rng(14).normal(size=(directions, 3))
    d = np.concatenate([d / np.linalg.norm(d, axis=1, keepdims=True), np.eye(3), -np.eye(3)])
    idx, count = np.unique((d @ pts.T).argmax(1), return_counts=True)
    if len(idx) > most:
        idx = np.sort(idx[np.argsort(-count, kind='stable')[:most]])
    return pts[idx].astype(np.float32)


def fm_shapes_for_fh2(p, note=lambda s: None):
    """Forza Motorsport's hull (version 14: one of every layer, its floor near or under the ground) as FH2's pair,
    made as the Horizon games' own pairs are: 0x605 the hull with its floor at the ground, 0x305 the same points with
    those under 0.2 m lifted to it. FH2 has the pair on 350 of its 354 cars and one hull of every layer on three (a
    promotional Raptor, the bus and its null car); which layer meets the road is not known, so the pair every FH2
    car a player drives has is the one made. An open-wheeler has three hulls, its tub and a box round the front
    and the rear wheels (24 cars): FH2's hull is one round all three (hull_round(); FH2's own Atom has its wheels
    inside its pair). A box is told by its size, under 0.75 m high and half the first hull's length; any other
    later hull is left out with a note (a copy of the first, a wing's box, a second larger body: 5 cars)."""
    F = np.float32
    v = p.shapes[0]['verts'][:, :3].astype(F)
    low = float(v[:, 1].min())
    if len(p.shapes) > 1:
        length = float(v[:, 2].max() - v[:, 2].min())
        boxes = [s['verts'][:, :3] for s in p.shapes[1:] if float(s['verts'][:, 1].max()) < WHEEL_BOX_TOP
                 and float(s['verts'][:, 2].max() - s['verts'][:, 2].min()) < 0.5 * length]
        if boxes:
            n, low = len(v), min([low] + [float(b[:, 1].min()) for b in boxes])
            # (their floors put at the ground first: a point lifted after can be outside the hull of the others)
            v = hull_round([np.maximum(x.astype(F), np.array([-np.inf, 0.0, -np.inf], F)) for x in [v] + boxes])
            note('Forza Motorsport\'s %d hulls: one hull round the first (%d points) and %d wheel boxes, %d points'
                 % (len(p.shapes), n, len(boxes), len(v)))
        if len(boxes) < len(p.shapes) - 1:
            note('Forza Motorsport\'s %d hulls: %d later hull(s) not a wheel box left out'
                 % (len(p.shapes), len(p.shapes) - 1 - len(boxes)))
    out = []
    for flags, floor in ((0x605, F(0.0)), (0x305, F(FH2_FLOOR_LIFT))):
        h = v.copy()
        h[:, 1] = np.maximum(h[:, 1], floor)
        out.append((flags, h))
    note('Forza Motorsport\'s hull (floor %.3f m) made FH2\'s pair, floors 0 and %.1f m' % (low, FH2_FLOOR_LIFT))
    return out


def fh6_physics_to_fh2(fh6_bytes, fh2_template_bytes=None, body_id=0, fh2_forms_only=True, warnings=None):
    """Convert an FH6 (v31) physicsdefinition.bin to FH2 (v20); FH5's (v30) goes the same way.

    - keeps the hull(s) of the stock body (or `body_id`: List_UpgradeCarBody.Id % 1000 of an FH6 body upgrade),
    - clears the FH6-only flag bit 0x800 (0x0E05 -> 0x0605, 0x0B05 -> 0x0305, 0x0F05 -> 0x0705),
    - sets vertex w (convex radius) 0.0001 -> 0 and recomputes the header bounds the FH2 way,
    - writes the v20 shape header words (48 / end offset) and the 8-byte v20 tail.
    fh2_forms_only: FH2 ships only {0x605, 0x305} pairs (350 cars), one 0x705 hull (3) and once
      {0x605, 0x305, 0x305}. FH6 has 6 files with three 0xF05 hulls (shape 0 = a 64-point whole-car hull,
      the others lie inside/along it); with this flag those keep only shape 0 (the single-0x705 form FH2 uses).
      Pass False to keep every hull.
    Every v20 field is either constant or derived from the vertices, so no template is needed;
    if `fh2_template_bytes` is given it is only parsed as a sanity check (must be v20).
    warnings: optional list; human-readable notes are appended to it."""
    p = parse(fh6_bytes)
    if p.version not in FH6_FORM + (V_FM,):
        raise ValueError('input is not v31, v30 or v14 (got %d)' % p.version)
    if fh2_template_bytes is not None:
        t = parse(fh2_template_bytes)
        if t.version != V_FH2:
            raise ValueError('template is not v20')
    note = warnings.append if warnings is not None else (lambda s: None)
    if p.version == V_FM:
        return build(fm_shapes_for_fh2(p, note), V_FH2)
    idx = stock_shape_indices(p, body_id)
    if not p.hull_map and len(idx) < len(p.shapes):
        note('several bodies but no hull map: used the first hull of each layer (shapes %s)' % idx)
    shapes = []
    for i in idx:
        s = p.shapes[i]
        flags = s['flags'] & ~FLAG_FH6_ONLY
        shapes.append((flags, s['verts'][:, :3]))
    layers = [f for f, _ in shapes]
    if fh2_forms_only and len(shapes) > 1 and all(f == 0x705 for f in layers):
        note('%d all-layer (0xF05) hulls: kept only the first (FH2 uses a single 0x705 hull)' % len(shapes))
        shapes = shapes[:1]
    for f, v in shapes:
        if f not in (0x605, 0x305, 0x705):
            note('flags 0x%04x not seen in FH2' % f)
        if len(v) > FH2_MAX_VERTS_SEEN:
            note('hull with %d points; FH2 hulls have at most %d' % (len(v), FH2_MAX_VERTS_SEEN))
    return build(shapes, V_FH2)


def fh2_physics_to_fh6(fh2_bytes):
    """Reverse direction (for round-trip tests): v20 -> v31 with no hull map."""
    p = parse(fh2_bytes)
    shapes = [(s['flags'] | FLAG_FH6_ONLY, s['verts'][:, :3]) for s in p.shapes]
    return build(shapes, V_FH6)


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 3:
        print('usage: physics_convert.py fh6_physicsdefinition.bin out_fh2.bin [body_id]')
        sys.exit(2)
    src = open(sys.argv[1], 'rb').read()
    bid = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    out = fh6_physics_to_fh2(src, body_id=bid)
    open(sys.argv[2], 'wb').write(out)
    print(parse(out))
