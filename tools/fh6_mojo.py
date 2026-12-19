"""fh6_mojo.py: FH6's own part animations (its "Mojo" clips) -> how each moving part really moves, in car space
(docs/fh2-cars.md 3.8).

An FH6 car's Scene/animations/Mojo/ holds:
  skeleton.skeld             the animation rig: bones by FNV-1a 64 name hash, parents, rest (translation, quaternion)
                             local to the parent; world poses equal the modelbin skeleton's
  clip/carclips_<n>.clipd    every clip of the car, keyed by FNV-1a 32 of the lower-cased clip name, which is FH2's
                             ("headlightl_open"); each holds an ACL 2.1 compressed_tracks buffer (uniformly sampled
                             at 30 Hz, qvvf) and the FNV-1a 64 hash of each track's bone
Part clips (doors, hood, trunk, lamps, wipers) are additive, each key a local delta D on the rest B (rotation
q_B q_D, translation t_B + q_B (x) t_D); gauge clips are absolute. Checked against FH2's own Granny clips on the 175
cars both games have: 95 % of part tracks within 1 degree, median 0.002; the rest are clips FH6 re-made (wipers
mostly).

A part's motion from rest is a car-space rigid motion p' = R (p - o) + o_k. Its largest turn gives the angle and
axis; the hinge is the line along that axis the motion at that key leaves in place (FH6's parts slide a little as
they turn, so it is not the bone's origin: the RX-7's pop-up lamps turn about a line 3.2 cm below and 3.9 cm ahead
of theirs); `residual` is how far the origin's path strays from turning about that fixed line.

  part_motions(fh6_folder_or_zip, names=()) -> ({bone name lower: Motion}, notes)
  python -I fh6_mojo.py <FH6 car folder or zip>    prints them
"""
import glob
import math
import os
import struct
import sys
import zipfile

import numpy as np


# ---------------------------------------------------------------------------------------------------- hashes

def fnv1a64(s):
    h = 0xcbf29ce484222325
    for c in (s.encode('latin-1') if isinstance(s, str) else s):
        h = ((h ^ c) * 0x100000001b3) & 0xffffffffffffffff
    return h


def fnv1a32(s):
    h = 0x811c9dc5
    for c in (s.encode('latin-1') if isinstance(s, str) else s):
        h = ((h ^ c) * 0x01000193) & 0xffffffff
    return h


# ---------------------------------------------------------------------------------------------------- quaternions (x, y, z, w)

def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    p = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qconj(q))
    return p[:3]


def qangle_axis(q):
    """(degrees in [0, 180], unit axis or None) of a rotation."""
    x, y, z, w = q
    if w < 0:
        x, y, z, w = -x, -y, -z, -w
    s = math.sqrt(x * x + y * y + z * z)
    if s < 1e-12:
        return 0.0, None
    return math.degrees(2 * math.atan2(s, w)), (x / s, y / s, z / s)


def vsub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def vdot(a, b):
    return sum(x * y for x, y in zip(a, b))


def vnorm(a):
    return math.sqrt(vdot(a, a))


# ---------------------------------------------------------------------------------------------------- ACL 2.1

ACL_TAG = 0xac11ac11


def _align(x, a):
    return (x + a - 1) // a * a


def _bits(buf, start, bitpos, nbits):
    """nbits from an MSB-first bit stream starting at byte `start`."""
    b0 = start + (bitpos >> 3)
    b1 = start + ((bitpos + nbits + 7) >> 3)
    v = int.from_bytes(buf[b0:b1], 'big')
    return (v >> ((b1 - b0) * 8 - (bitpos & 7) - nbits)) & ((1 << nbits) - 1)


def _f32(u):
    return struct.unpack('<f', struct.pack('<I', u))[0]


def acl_header(buf, off=0):
    size, hsh = struct.unpack_from('<II', buf, off)
    tag, ver, alg, ttype, ntracks, nsamples, rate, misc = struct.unpack_from('<IHBBIIfI', buf, off + 8)
    return dict(size=size, hash=hsh, tag=tag, version=ver, algorithm=alg, track_type=ttype, num_tracks=ntracks,
                num_samples=nsamples, sample_rate=rate, misc=misc)


def decode_qvv(buf, off=0):
    """An ACL compressed_tracks buffer of qvvf tracks at buf[off:] (raw_buffer_header first) ->
    dict(num_samples, rate, tracks=[{rtype, ttype, stype: 'default'|'constant'|'animated', r: [quat per sample] or
    None, t: [xyz per sample] or None, s: ...}], checks={...})."""
    h = acl_header(buf, off)
    if h['tag'] != ACL_TAG or h['track_type'] != 12 or h['algorithm'] != 0:
        raise ValueError('not a uniformly sampled qvvf ACL buffer: %r' % h)
    if h['version'] != 10:
        raise ValueError('ACL version %d (decoder written for 10)' % h['version'])
    nt, ns = h['num_tracks'], h['num_samples']
    th = off + 32                                           # raw_buffer_header (8) + tracks_header (24)
    (nseg, nvar, nrot, ntr, nsc, ncr, nct, ncs, dbo, sego, typo, consto, rangeo) = struct.unpack_from('<13I', buf, th)
    if dbo != 0xffffffff:
        raise ValueError('clip uses an ACL database (streamed keyframes): not supported')
    words = (nt + 15) // 16
    nkinds = (consto - typo) // (4 * words) if nt else 2

    def types(k):
        if k >= nkinds:
            return [0] * nt
        return [(struct.unpack_from('<I', buf, th + typo + 4 * (k * words + i // 16))[0] >> (30 - 2 * (i % 16))) & 3
                for i in range(nt)]
    rtypes, ttypes, stypes = types(0), types(1), types(2)
    p = th + consto
    const = {}
    # constant rotations (w dropped): SoA in groups of up to 4 (x[m] y[m] z[m]); then translations, scales (xyz each)
    crot = [i for i, ty in enumerate(rtypes) if ty == 1]
    for g in range(0, len(crot), 4):
        m = min(4, len(crot) - g)
        f = struct.unpack_from('<%df' % (3 * m), buf, p)
        p += 12 * m
        for j in range(m):
            const[('r', crot[g + j])] = (f[j], f[m + j], f[2 * m + j])
    for kind, tl in (('t', ttypes), ('s', stypes)):
        for i, ty in enumerate(tl):
            if ty == 1:
                const[(kind, i)] = struct.unpack_from('<3f', buf, p)
                p += 12
    if p != th + rangeo:
        raise ValueError('constant data size %d != %d' % (p - th - consto, rangeo - consto))
    anim = {k: [i for i, ty in enumerate(tl) if ty == 2] for k, tl in (('r', rtypes), ('t', ttypes), ('s', stypes))}
    if (len(anim['r']), len(anim['t']), len(anim['s'])) != (nrot, ntr, nsc):
        raise ValueError('animated counts disagree with the sub-track types')
    # clip range: rotations SoA in groups of up to 4 (min.x[m] min.y[m] min.z[m] ext.x[m] ext.y[m] ext.z[m]),
    # then translations and scales (min.xyz, ext.xyz) each
    p = th + rangeo
    crange = {}
    for g in range(0, nrot, 4):
        m = min(4, nrot - g)
        f = struct.unpack_from('<%df' % (6 * m), buf, p)
        p += 24 * m
        for j in range(m):
            crange[('r', anim['r'][g + j])] = ((f[j], f[m + j], f[2 * m + j]), (f[3 * m + j], f[4 * m + j], f[5 * m + j]))
    for kind in ('t', 's'):
        for i in anim[kind]:
            f = struct.unpack_from('<6f', buf, p)
            p += 24
            crange[(kind, i)] = (f[:3], f[3:])
    nrot_pad = _align(nrot, 4)
    if nvar != nrot_pad + ntr + nsc:
        raise ValueError('num_animated_variable_sub_tracks %d != %d' % (nvar, nrot_pad + ntr + nsc))
    lanes = [('r', anim['r'][k]) if k < nrot else None for k in range(nrot_pad)] + \
        [('t', i) for i in anim['t']] + [('s', i) for i in anim['s']]
    starts = list(struct.unpack_from('<%dI' % nseg, buf, th + 52)) if nseg > 1 else [0]
    segs = [struct.unpack_from('<4I', buf, th + sego + 16 * s) for s in range(nseg)]
    vals = {lane: [None] * ns for lane in lanes if lane}
    checks = dict(raw_lanes=0, const_lanes=0, segments=nseg)
    for s, (pose_bits, rot_bits, tr_bits, sdo) in enumerate(segs):
        s0, s1 = starts[s], (starts[s + 1] if s + 1 < nseg else ns)
        fmt = th + sdo
        bits = [32 if b == 31 else b for b in buf[fmt:fmt + nvar]]       # 31 codes a raw float32 lane
        if 3 * sum(bits[:nrot_pad]) != rot_bits or 3 * sum(bits) != pose_bits:
            raise ValueError('segment %d bit sizes disagree with its header' % s)
        q = fmt + nvar
        srange = {}
        if nseg > 1:
            q = off + _align(q - off, 2)
            for g in range(0, nrot_pad, 4):
                b = buf[q:q + 24]
                q += 24
                for j in range(4):
                    lane = lanes[g + j]
                    if lane:
                        srange[lane] = ('soa', bytes(b[j::4]))      # min.x min.y min.z ext.x ext.y ext.z
            for lane in lanes[nrot_pad:]:
                srange[lane] = ('aos', bytes(buf[q:q + 6]))
                q += 6
        q = off + _align(q - off, 4)
        for k in range(s1 - s0):
            bp = k * pose_bits
            for li, lane in enumerate(lanes):
                nb = bits[li]
                if lane is None:
                    bp += 3 * nb
                    continue
                if nb == 0:
                    # constant within the segment: the 48-bit sample is in the segment range bytes (unverified)
                    kind, b = srange[lane]
                    if kind == 'soa':
                        u = ((b[0] << 8) | b[1], (b[2] << 8) | b[3], (b[4] << 8) | b[5])
                    else:
                        u = struct.unpack('<3H', b)
                    comps = [x / 65535.0 for x in u]
                    if k == 0:
                        checks['const_lanes'] += 1
                elif nb == 32:
                    comps = [_f32(_bits(buf, q, bp + 32 * c, 32)) for c in range(3)]
                    if k == 0:
                        checks['raw_lanes'] += 1
                else:
                    comps = [_bits(buf, q, bp + nb * c, nb) / ((1 << nb) - 1) for c in range(3)]
                    if lane in srange:
                        b = srange[lane][1]
                        comps = [comps[c] * (b[3 + c] / 255.0) + b[c] / 255.0 for c in range(3)]
                bp += 3 * nb
                if nb != 32:
                    mn, ex = crange[lane]
                    comps = [comps[c] * ex[c] + mn[c] for c in range(3)]
                vals[lane][s0 + k] = tuple(comps)
    tracks, worst_w = [], 0.0
    for i in range(nt):
        tr = {}
        for kind, tl in (('r', rtypes), ('t', ttypes), ('s', stypes)):
            ty = tl[i]
            tr[kind + 'type'] = ('default', 'constant', 'animated', '?')[ty]
            tr[kind] = None if ty == 0 else ([const[(kind, i)]] * ns if ty == 1 else vals[(kind, i)])
        if tr['r'] is not None:
            qs = []
            for x, y, z in tr['r']:
                d = x * x + y * y + z * z
                worst_w = max(worst_w, d - 1.0)
                w = math.sqrt(max(0.0, 1.0 - d))
                n = math.sqrt(d + w * w)
                qs.append((x / n, y / n, z / n, w / n))
            tr['r'] = qs
        tracks.append(tr)
    checks['xyz_over_unit'] = worst_w
    # continuity across segment boundaries: the jump there against the largest jump inside segments (rotations
    # compared as quaternions up to sign: ACL keeps w >= 0, so xyz flips where a turn passes 180 degrees)
    if nseg > 1:
        worst = 0.0
        for lane, v in vals.items():
            if lane[0] == 'r':
                qq = tracks[lane[1]]['r']
                steps = [min(vnorm(vsub(qq[k + 1], qq[k])), vnorm(tuple(a + b for a, b in zip(qq[k + 1], qq[k]))))
                         for k in range(ns - 1)]
            else:
                steps = [vnorm(vsub(v[k + 1], v[k])) for k in range(ns - 1)]
            inner = max([steps[k] for k in range(ns - 1) if (k + 1) not in starts] or [0.0])
            edge = max([steps[st - 1] for st in starts[1:]] or [0.0])
            if edge > 1e-4:
                worst = max(worst, edge / max(inner, 1e-6))
        checks['boundary_jump_ratio'] = worst
    return dict(num_samples=ns, rate=h['sample_rate'], tracks=tracks, segments=segs, checks=checks, header=h)


def decode_scalar(buf, off=0):
    """An ACL float1f buffer -> dict(num_samples, rate, tracks=[[value per sample]]) (layout inferred, see FINDINGS)."""
    h = acl_header(buf, off)
    if h['tag'] != ACL_TAG or h['track_type'] != 0:
        raise ValueError('not a float1f ACL buffer')
    nt, ns = h['num_tracks'], h['num_samples']
    th = off + 32
    frame_bits, meta_o, const_o, range_o, anim_o = struct.unpack_from('<5I', buf, th)
    bits = list(buf[th + meta_o:th + meta_o + nt])
    out, cp, rp, bo = [], th + const_o, th + range_o, 0
    for i in range(nt):
        nb = 32 if bits[i] == 31 else bits[i]
        if nb == 0:
            v = struct.unpack_from('<f', buf, cp)[0]
            cp += 4
            out.append([v] * ns)
            continue
        mn, ex = struct.unpack_from('<2f', buf, rp)
        rp += 8
        col = []
        for k in range(ns):
            u = _bits(buf, th + anim_o, k * frame_bits + bo, nb)
            col.append(_f32(u) if nb == 32 else mn + ex * u / ((1 << nb) - 1))
        bo += nb
        out.append(col)
    return dict(num_samples=ns, rate=h['sample_rate'], tracks=out, header=h)


# ---------------------------------------------------------------------------------------------------- Mojo containers

H_CLIP = fnv1a64('Clip')            # 0x3e092e9d1ee2c5bb, the type hash of each clip object
H_KEY = 0xeaf3a43416fd47de          # type hash in front of each u32 clip-name key (name not known)


def _fields(d, p, end):
    out = []
    while p < end:
        n = struct.unpack_from('<I', d, p)[0]
        if p + 4 + n > end:
            raise ValueError('field at %x overruns' % p)
        out.append((p + 4, n))
        p += 4 + n
    return out


def _obj(d, p, n):
    sz, ty = struct.unpack_from('<IQ', d, p)
    if 12 + sz != n:
        raise ValueError('object at %x: size %x in a field of %x' % (p, sz, n))
    return ty, p + 12, p + 12 + sz


def read_clips(d):
    """carclips_*.clipd bytes -> [dict(key, acl=(offset, len), scalar_acl=(offset, len), bones=[u64], scalar_names=[u64],
    num_samples, duration, additive, flag_b, strings=[...])]."""
    clips, i = [], 0
    pat = struct.pack('<Q', H_CLIP)
    while True:
        i = d.find(pat, i)
        if i < 0:
            return clips
        if i < 20 or struct.unpack_from('<IQ', d, i - 20) != (4, H_KEY):
            i += 8                                  # a type reference in the clip-set header, not a clip
            continue
        key, size = struct.unpack_from('<II', d, i - 8)
        end = i + 8 + size
        top = _fields(d, i + 8, end)
        _, p, e = _obj(d, *top[0])
        inner = _fields(d, p, e)
        _, p2, e2 = _obj(d, *inner[0])
        f = _fields(d, p2, e2)

        def blob(k):
            q, n = f[k]
            ln = struct.unpack_from('<I', d, q)[0]
            if ln + 4 != n:
                raise ValueError('byte array size')
            return q + 4, ln

        def hashes(k):
            q, n = f[k]
            cnt = struct.unpack_from('<I', d, q)[0]
            if 4 + 8 * cnt != n:
                raise ValueError('hash array size')
            return list(struct.unpack_from('<%dQ' % cnt, d, q + 4))
        c = dict(key=key, at=i, acl=blob(0), scalar_acl=blob(2), bones=hashes(6), scalar_names=hashes(7),
                 xform=struct.unpack_from('<8f', d, f[8][0]), num_samples=struct.unpack_from('<I', d, f[9][0])[0],
                 duration=struct.unpack_from('<f', d, f[10][0])[0], additive=d[f[11][0]] == 1, flag_b=d[f[12][0]],
                 other=[d[q:q + n].hex() for q, n in (f[1], f[3], f[4], f[5])], strings=[])
        for q, n in top[1:]:
            seg, j = d[q:q + n], 0
            while j < len(seg) - 4:
                ln = struct.unpack_from('<I', seg, j)[0]
                if 8 <= ln < 300 and j + 4 + ln <= len(seg) and all(32 <= b < 127 for b in seg[j + 4:j + 4 + ln]):
                    c['strings'].append(seg[j + 4:j + 4 + ln].decode())
                    j += 4 + ln
                else:
                    j += 1
        clips.append(c)
        i = end


def read_skeld(d):
    """skeleton.skeld bytes -> (hashes [u64], parents [int], rest [((tx, ty, tz), (qx, qy, qz, qw))])."""
    for p in range(0, len(d) - 16):
        sz, n = struct.unpack_from('<II', d, p)
        if n < 1 or n > 4096 or sz != 4 + 8 * n:
            continue
        p2 = p + 4 + sz
        if p2 + 8 > len(d) or struct.unpack_from('<II', d, p2) != (4 + 2 * n, n):
            continue
        p3 = p2 + 8 + 2 * n
        if p3 + 8 > len(d) or struct.unpack_from('<II', d, p3) != (4 + 32 * n, n):
            continue
        hashes = list(struct.unpack_from('<%dQ' % n, d, p + 8))
        parents = list(struct.unpack_from('<%dh' % n, d, p2 + 8))
        rest = []
        for i in range(n):
            f = struct.unpack_from('<8f', d, p3 + 8 + 32 * i)
            rest.append((f[0:3], f[4:8]))
        return hashes, parents, rest
    raise ValueError('skeleton arrays not found')


# ---------------------------------------------------------------------------------------------------- part motions

class Motion:
    """One bone's motion in one FH6 part clip at its largest turn, in car space (metres, degrees): `angle` about the
    unit `axis` (right-handed), the bone's rest `origin`, the `hinge` (the point on the turning line nearest the
    origin; the origin itself where the bone doesn't move), how far the origin moves along the axis (`slide`) and
    off turning about that fixed line on any key (`residual`), how far its turn strays off that axis on any key
    (`wobble`, degrees: gas struts aimed at a moving point turn about a changing axis), the clip's `duration` (s) and
    `samples`."""
    __slots__ = ('bone', 'clip', 'angle', 'axis', 'origin', 'hinge', 'slide', 'residual', 'wobble', 'duration',
                 'samples')

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    def __repr__(self):
        return f'<Motion {self.bone} {self.clip} {self.angle:.2f} deg>'


CLIP_WORDS = ('doorLF', 'doorRF', 'doorLR', 'doorRR', 'doorL', 'doorR', 'hood', 'trunk', 'headlightL', 'headlightR',
              'headlight', 'headlights', 'wiperFront', 'wiperRear', 'spoiler', 'wing', 'roof', 'storage', 'airbrake',
              'windowLF', 'windowRF', 'windowL', 'windowR')
CLIP_SUFFIXES = ('', '_open', '_close', '_up', '_down')


def _files(src):
    """{lower-case path in the car: reader} of an FH6 car's extracted folder or its zip."""
    if os.path.isdir(src):
        return {os.path.relpath(f, src).replace('\\', '/').lower(): (lambda f=f: open(f, 'rb').read())
                for f in glob.glob(os.path.join(src, '**', '*'), recursive=True) if os.path.isfile(f)}
    z = zipfile.ZipFile(src)
    return {n.replace('\\', '/').lower(): (lambda n=n: z.read(n)) for n in z.namelist()}


def _worlds(local, par):
    wq, wt = [], []
    for i, (t, q) in enumerate(local):
        if par[i] < 0:
            wq.append(tuple(q))
            wt.append(tuple(t))
        else:
            wq.append(qmul(wq[par[i]], q))
            wt.append(tuple(a + b for a, b in zip(wt[par[i]], qrot(wq[par[i]], t))))
    return wq, wt


def _qmat(q):
    return np.array([qrot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]).T


def part_motions(src, names=(), clip_names=()):
    """({bone name lower: Motion}, notes) of an FH6 car (its extracted folder or zip): every bone FH6's part clips
    (the additive ones: not gauges) turn or move, at its largest turn over all of them. Bone names come from `names`
    and FH6's skeleton.modelbin; clip names from `clip_names` and a table of FH2's."""
    files = _files(src)
    notes = []
    sk = next((k for k in files if k.endswith('animations/mojo/skeleton.skeld')), None)
    clipds = sorted(k for k in files if '/animations/mojo/clip/' in '/' + k and k.endswith('.clipd'))
    if not sk or not clipds:
        return {}, ['FH6\'s car has no Mojo skeleton or clips']
    bone = {fnv1a64(n): n for n in names}
    mb = next((k for k in files if k.endswith('_skeleton.modelbin')), None)
    if mb:
        try:
            import car_bones
            bone.update({fnv1a64(b[0]): b[0] for b in car_bones.modelbin_bones(files[mb]())[2]})
        except (ValueError, KeyError, IndexError, StopIteration, struct.error) as e:
            notes.append(f'FH6\'s skeleton.modelbin unread ({type(e).__name__}): bone names from the base car only')
    table = {fnv1a32((w + s).lower()): w + s for w in CLIP_WORDS for s in CLIP_SUFFIXES}
    table.update({fnv1a32(n.lower()): n for n in clip_names})
    hs, par, rest = read_skeld(files[sk]())
    idx = {h: i for i, h in enumerate(hs)}
    rq, rt = _worlds(rest, par)
    best = {}
    for cn in clipds:
        d = files[cn]()
        for c in read_clips(d):
            if not c['additive']:
                continue
            name = table.get(c['key'], '%08x' % c['key'])
            try:
                r = decode_qvv(d, c['acl'][0])
            except (ValueError, NotImplementedError, struct.error, IndexError, KeyError) as e:
                notes.append(f'clip {name}: not decoded ({e})')
                continue
            ns = r['num_samples']
            tracked = []
            for ti, tr in enumerate(r['tracks']):
                h = c['bones'][ti] if ti < len(c['bones']) else None
                if h in idx:
                    tracked.append((idx[h], tr))
            poses = []
            for k in range(ns):
                local = list(rest)
                for bi, tr in tracked:
                    tb, qb = rest[bi]
                    q = qmul(qb, tr['r'][k]) if tr['r'] is not None else qb
                    t = tuple(a + b for a, b in zip(tb, qrot(qb, tr['t'][k]))) if tr['t'] is not None else tb
                    local[bi] = (t, q)
                poses.append(_worlds(local, par))
            for bi, tr in tracked:
                if tr['r'] is None and tr['t'] is None:
                    continue
                bn = bone.get(hs[bi])
                if bn is None:
                    continue
                o0 = np.array(rt[bi])
                turns = [qmul(poses[k][0][bi], qconj(rq[bi])) for k in range(ns)]
                moved = [np.array(poses[k][1][bi]) - o0 for k in range(ns)]
                angs = [qangle_axis(q) for q in turns]
                k = max(range(ns), key=lambda i: angs[i][0])
                ang, ax = angs[k]
                far = max(float(np.linalg.norm(m)) for m in moved)
                if ang < 0.5 and far < 1e-3:
                    continue
                m = Motion(bone=bn, clip=name, angle=ang, origin=o0, duration=(ns - 1) / r['rate'], samples=ns)
                if ax is None or ang < 0.5:
                    m.axis, m.hinge, m.slide, m.residual, m.wobble = None, None, None, far, None
                else:
                    a = np.array(ax)
                    v = np.zeros(3)
                    if np.linalg.norm(moved[k]) > 1e-4:
                        v = np.linalg.lstsq(np.eye(3) - _qmat(turns[k]), moved[k], rcond=1e-6)[0]
                        v = v - (v @ a) * a
                    m.axis, m.hinge, m.slide = a, o0 + v, float(moved[k] @ a)
                    m.residual = max(float(np.linalg.norm(moved[i] - (v - _qmat(turns[i]) @ v))) for i in range(ns))
                    m.wobble = 0.0
                    for q in turns:  # the turn left once its part about the axis is taken off
                        th = 2 * math.atan2(float(np.dot(q[:3], a)), q[3])
                        sw = qmul(q, (*(a * -math.sin(th / 2)), math.cos(th / 2)))
                        m.wobble = max(m.wobble, math.degrees(2 * math.acos(min(1.0, abs(sw[3])))))
                key = bn.lower()
                if key not in best or m.angle > best[key].angle:
                    best[key] = m
    return best, notes


class GaugeTurn:
    """How one of FH6's gauge clips (its whole-pose ones, not additive) turns a needle: the unit `axis` in car space,
    and at each of its `times` (seconds) the needle's turn about it from its rest pose, degrees (`angles`, followed
    continuously past 180); `rest_off`: how far the clip's first pose is from that rest, about any axis, degrees.
    `points`: the car's GaugeNormaliser for it (MojoConfig.xml), [(the gauge's value, the share of the clip FH6
    shows it at)] by value, or None. FH6 doesn't play the clip at a fixed rate: it looks the value up in that curve
    (the M2 Competition's tachometer: 1 at 0.187 of the clip, then about 0.104 for each 1,000 rpm, to 9 at its end),
    and the clip's length is only its last value at 300 rpm or 30 mph a second (the T.50's 43.3 s to 13,000)."""
    __slots__ = ('bone', 'clip', 'axis', 'times', 'angles', 'rest_off', 'points')

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))


def gauge_turns(src, names=()):
    """{lower-case bone name: GaugeTurn} of an FH6 car's needles (bones whose name holds one of `needles`), from its
    whole-pose Mojo clips. A clip's keys are the bone's local orientation; the turn is taken in car space (the Mojo
    skeleton's frame, which part_motions()'s hinges already share with the car's models)."""
    files = _files(src)
    sk = next((k for k in files if k.endswith('animations/mojo/skeleton.skeld')), None)
    clipds = sorted(k for k in files if '/animations/mojo/clip/' in '/' + k and k.endswith('.clipd'))
    if not sk or not clipds:
        return {}
    bone = {fnv1a64(n): n for n in names}
    mb = next((k for k in files if k.endswith('_skeleton.modelbin')), None)
    if mb:
        import car_bones
        bone.update({fnv1a64(b[0]): b[0] for b in car_bones.modelbin_bones(files[mb]())[2]})
    hs, par, rest = read_skeld(files[sk]())
    idx = {h: i for i, h in enumerate(hs)}
    rq, _ = _worlds(rest, par)
    out = {}
    needles = ('tach', 'speed', 'fuel', 'temp', 'oil', 'boost', 'needle', 'gauge')
    for cn in clipds:
        d = files[cn]()
        for c in read_clips(d):
            if c['additive']:
                continue
            want = [(ti, h) for ti, h in enumerate(c['bones'])
                    if h in idx and any(w in bone.get(h, '').lower() for w in needles)]
            if not want:
                continue
            try:
                r = decode_qvv(d, c['acl'][0])
            except (ValueError, NotImplementedError, struct.error, IndexError, KeyError):
                continue
            ns = r['num_samples']
            for ti, h in want:
                tr = r['tracks'][ti] if ti < len(r['tracks']) else None
                if tr is None or tr['r'] is None:
                    continue
                bi = idx[h]
                q0 = rest[bi][1]
                pq = rq[par[bi]] if par[bi] >= 0 else (0.0, 0.0, 0.0, 1.0)
                rel = [np.array(qmul(qmul(pq, qmul(tuple(q), qconj(q0))), qconj(pq))) for q in tr['r']]
                big = max(rel, key=lambda x: float(np.linalg.norm(x[:3])))
                if float(np.linalg.norm(big[:3])) < 1e-4:
                    continue
                a = big[:3] / np.linalg.norm(big[:3])
                angs, last = [], None
                for x in rel:
                    if last is not None and float(x @ last) < 0:
                        x = -x
                    elif last is None and x[3] < 0:
                        x = -x
                    last = x
                    angs.append(2 * math.atan2(float(x[:3] @ a), float(x[3])))
                angs = [math.degrees(v) for v in np.unwrap(angs)]
                if max(angs) < -min(angs):  # turning the negative way about a: about -a instead
                    a, angs = -a, [-v for v in angs]
                x0 = rel[0]
                g = GaugeTurn(bone=bone.get(h, f'{h:016x}'), clip=f'{c["key"]:08x}', axis=a,
                              times=[k / r['rate'] for k in range(ns)], angles=angs,
                              rest_off=math.degrees(2 * math.acos(min(1.0, abs(float(x0[3]))))))
                key = g.bone.lower()
                if key not in out or max(g.angles) > max(out[key].angles):
                    out[key] = g
    cfg = next((k for k in files if k.endswith('mojoconfig.xml')), None)
    pts = gauge_points(files[cfg]().decode('utf-8', 'replace')) if cfg and out else {}
    for key, g in out.items():
        g.points = next((p for n, p in sorted(pts.items()) for w in GAUGE_WORDS if w in key and n.startswith(w)),
                        None)
    return out


GAUGE_WORDS = ('tach', 'speed', 'fuel', 'boost', 'temp', 'oil')   # in a needle bone's name: its gauge's name starts so


def gauge_points(config):
    """{lower-case gauge name: [(value, share of its clip)] by value} of an FH6 car's MojoConfig.xml text: its
    GaugeNormalisers (tachometer in 1,000 rpm, speedometer in mph, fuel 0 to 1). The file lists the points in any
    order (the M2 Competition's speedometer has 140 second)."""
    import re
    out = {}
    for m in re.finditer(r'<GaugeNormaliser Name="([^"]+)">(.*?)</GaugeNormaliser>', config, re.S):
        pts = {}
        for a, b in re.findall(r'<Point\s+In="([^"]+)"\s+Out="([^"]+)"', m.group(2)):
            try:
                pts[float(a)] = float(b)
            except ValueError:
                continue
        if len(pts) >= 2:
            out[m.group(1).lower()] = sorted(pts.items())
    return out


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    motions, notes = part_motions(argv[0])
    for n in notes:
        print('  ' + n)
    for key in sorted(motions):
        m = motions[key]
        line = f'  {m.bone:28s} {m.clip:18s} {m.angle:7.2f} deg in {m.duration:.3f} s'
        if m.axis is not None:
            off = (m.hinge - m.origin) * 1000
            line += (f'  axis ({m.axis[0]:+.3f}, {m.axis[1]:+.3f}, {m.axis[2]:+.3f})  hinge {off.round(1)} mm from '
                     f'its origin  slide {m.slide * 1000:+.1f} mm  path off the hinge <= {m.residual * 1000:.1f} mm  '
                     f'turn off the axis <= {m.wobble:.1f} deg')
        else:
            line += f'  moves {m.residual * 1000:.1f} mm'
        print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
