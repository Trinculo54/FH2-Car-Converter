"""fh6_skeleton.py <FH6 car folder or zip> <FH2 base car's zip> [<folder to write the files into>]

The pack car's skeleton and part clips made from the FH6 car's own, in FH2's formats (docs/fh2-cars.md 3.8), so
that the car has FH6's bones at FH6's places and its parts move as FH6's clips move them, whichever FH2 car the
pack is based on:

- scene/<base>_skeleton.gr2: FH6's whole bone tree (Scene/animations/Mojo/skeleton.skeld; bones are name hashes,
  named by FH6's skeleton.modelbin and FH2's own bone names, fh2_bone_names.txt), GrannyRootBone on top, LODError by
  FH2's rule and the bones in its order;
- scene/<base>_skeleton.modelbin: FH6's skeleton.modelbin's bones as a Skel 0.0, each where skeleton.gr2 has it
  (FH6's two files differ on a few bones on 1 car in 20: one no clip moves stands where the modelbin has it, and
  the bones only the modelbin has, some cars' controlArm, spindle and rotor centres, come from it);
- Animations/<clip>.gr2, for each part clip the base car has: FH6's clip of that name (FH6 keys its clips by FH2's
  names) as float keys at FH6's 30 Hz samples; a clip FH6 hasn't got holds the part still;
- Animations/<base>.gsf: the gauges' full-scale values made FH6's (MojoConfig.xml), in place, and the active aero's
  trigger speeds (aero_rules()).

The steering wheel's bones are the exception: the driver's clips (the base car's) pose them, so they stay the base
car's (STEERING), and FH6's bones below its steering wheel are left out (their meshes go to the spindle).

A part clip plays only in a slot of its name in the state machine (.gsf: its own clip list, the states of each part
and what starts them: the game's speed, brake and gauge values, the garage view's open and close events), and a
stock car's has slots for its own parts only. So the state machine, and with it the clips' names, can be another
stock car's than the base (build()'s donor: the McLaren 650S's has the active wing and air brake the 2015 Mustang
GT's hasn't); nothing in it names its car but the path of the model it was made from.

FH2 plays a part's clips on the bones below one bone of the car only, the part's group bone: the bone below root
that the part's bones hang from (root_boneHeadlightL; so in 685 of 690 stock clips). So an FH6 bone a clip moves
that hangs elsewhere goes below the state machine's car's group bone for that clip, with those above it up to root,
standing where it stood (FH6's 1986 TRMNL RX-7 hangs its pop-up lamps from root: they stayed shut).

The base car's files are used for Granny structure only (header, type definitions, exporter records). With a
folder, writes the files there. Every file made is read back and checked against FH6's data; a failed check raises.
"""
import bisect
import math
import os
import re
import struct
import sys
import zipfile
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # the sibling tools, also under python -I
import car_bones
import fh6_model as fm
import fh6_mojo as mj
from granny import anim, curves, gr2, gr2write, skel

HERE = os.path.dirname(os.path.abspath(__file__))
STEERING = ('root_boneSteeringWheel', 'boneSteeringWheel', 'boneSteeringWheelSpindle')
TIMESTEP = 1.0 / 60            # every stock part clip says 1/60
ROT_OK, POS_OK = 0.25, 5e-4    # a written clip against FH6's samples: degrees, metres
STEP = 0.25                    # and this much of the step between neighbouring samples (check_clip())
P, M = gr2write.PType, gr2write.PMember


def null():
    return gr2.Variant(None, None, None)


# ---------------------------------------------------------------------------------------------- curves

def _hdr(name):
    return M(gr2.INLINE, 'CurveDataHeader_' + name, P([M(gr2.UINT8, 'Format'), M(gr2.UINT8, 'Degree')]))


_F32 = P([M(gr2.REAL32, 'Real32')])
T_DAK = P([_hdr('DaK32fC32f'), M(gr2.INT16, 'Padding'), M(gr2.REF_TO_ARRAY, 'Knots', _F32),
           M(gr2.REF_TO_ARRAY, 'Controls', _F32)])
T_D3C = P([_hdr('D3Constant32f'), M(gr2.INT16, 'Padding'), M(gr2.REAL32, 'Controls', width=3)])
T_D4C = P([_hdr('D4Constant32f'), M(gr2.INT16, 'Padding'), M(gr2.REAL32, 'Controls', width=4)])
T_ID = P([_hdr('DaIdentity'), M(gr2.INT16, 'Dimension')])


def _var(pt, obj):
    return gr2.Variant(pt.members, obj, None, None, pt)


def c_identity(dim):
    return _var(T_ID, {'CurveDataHeader_DaIdentity': {'Format': 2, 'Degree': 0}, 'Dimension': dim})


def c_const3(v):
    return _var(T_D3C, {'CurveDataHeader_D3Constant32f': {'Format': 4, 'Degree': 0}, 'Padding': 0,
                        'Controls': [float(x) for x in v]})


def c_const4(q):
    return _var(T_D4C, {'CurveDataHeader_D4Constant32f': {'Format': 5, 'Degree': 0}, 'Padding': 0,
                        'Controls': [float(x) for x in q]})


def c_keys(samples, rate):
    """Uniform samples (at k / rate, straight lines between them in FH6) as a degree-2 float-key B-spline
    (DaK32fC32f; degree 2 is the only degree FH2's clips use). Knot 0 at 0, knot j at (j - 1/2) / rate, a last knot
    at the end; one control per knot. The first and last controls are the first and last sample; the others are the
    least-squares fit to the samples and to the points half way between them (curves.sample_bspline, the game's
    sampler rebuilt, as the model). A time's value hangs on three neighbouring controls only, so the fit's normal
    equations are a band five wide, solved as one (FH6's tachometer clips have a sample per rpm: 8,001 of them)."""
    n = len(samples)
    knots = [0.0] + [(j - 0.5) / rate for j in range(1, n)] + [(n - 1) / rate]
    m = n + 1
    s = np.array(samples, np.float64)
    mod3 = [tuple(float(i % 3 == j) for j in range(3)) for i in range(m)]    # three neighbours: one of each i % 3
    band, rhs = np.zeros((m, 5)), np.zeros((m, s.shape[1]))                  # band[i][2 + j - i]: controls i and j
    for k in range(2 * n - 1):
        t = k / (2.0 * rate)
        y = s[k // 2] if k % 2 == 0 else (s[k // 2] + s[k // 2 + 1]) / 2
        wt = curves.sample_bspline(2, knots, mod3, t)
        at = min(max(bisect.bisect_right(knots, t), 1), m - 1)               # sample_bspline()'s span
        cols = sorted({max(at - 2, 0), at - 1, at})
        for i in cols:
            rhs[i] += wt[i % 3] * y
            for j in cols:
                band[i][2 + j - i] += wt[i % 3] * wt[j % 3]
    band[0] = band[-1] = (0, 0, 1, 0, 0)                                     # the ends: the first and last sample
    rhs[0], rhs[-1] = s[0], s[-1]
    for i in range(m):
        for d in (1, 2):
            if i + d < m:
                f = band[i + d][2 - d] / band[i][2]
                band[i + d][2 - d:5 - d] -= f * band[i][2:5]
                rhs[i + d] -= f * rhs[i]
    ctrl = np.zeros((m + 2, s.shape[1]))                                     # two rows of zeros past the end
    for i in reversed(range(m)):
        ctrl[i] = (rhs[i] - band[i][3] * ctrl[i + 1] - band[i][4] * ctrl[i + 2]) / band[i][2]
    return _var(T_DAK, {'CurveDataHeader_DaK32fC32f': {'Format': 1, 'Degree': 2}, 'Padding': 0,
                        'Knots': [float(k) for k in knots], 'Controls': [float(x) for x in ctrl[:m].reshape(-1)]})


def rot_angle(a, b):
    """Degrees between two orientations (atan2: acos of a float32 quaternion's dot gives 0.07 deg for nothing)."""
    d = mj.qmul(skel.qnorm(tuple(a)), mj.qconj(skel.qnorm(tuple(b))))
    return math.degrees(2 * math.atan2(math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2), abs(d[3])))


def mat2q(r):
    """The quaternion (x, y, z, w) of a rotation matrix (skel.q2mat()'s the other way)."""
    x, y, z, w = (math.sqrt(max(0.0, 1 + a * r[0][0] + b * r[1][1] + c * r[2][2])) / 2
                  for a, b, c in ((1, -1, -1), (-1, 1, -1), (-1, -1, 1), (1, 1, 1)))
    return skel.qnorm((math.copysign(x, r[2][1] - r[1][2]), math.copysign(y, r[0][2] - r[2][0]),
                       math.copysign(z, r[1][0] - r[0][1]), w))


# ---------------------------------------------------------------------------------------------- the skeleton

def lod_errors(parents, positions):
    """FH2's LODError (Granny's estimate), as found on the stock skeletons: E(b) = 10 x the largest |position| of
    b's children; a leaf has its parent's E; a bone with children has max(2 E(b), its children's)."""
    n = len(parents)
    kids = [[] for _ in range(n)]
    for i, p in enumerate(parents):
        if p >= 0:
            kids[p].append(i)
    e = [10.0 * max((float(np.linalg.norm(positions[c])) for c in kids[i]), default=0.0) for i in range(n)]
    lod = [0.0] * n
    for i in reversed(range(n)):   # parents come before children
        lod[i] = max([2.0 * e[i]] + [lod[c] for c in kids[i]]) if kids[i] else (e[parents[i]] if parents[i] >= 0 else 0.0)
    return lod


def bone_names():
    return [n for n in open(os.path.join(HERE, 'fh2_bone_names.txt'), encoding='latin-1').read().split('\n') if n]


def parents_first(bones):
    """The bones with each one's parent before it, otherwise in their order."""
    order, done = [], set()

    def put(i):
        if i not in done:
            if bones[i]['parent'] >= 0:
                put(bones[i]['parent'])
            done.add(i)
            order.append(i)
    for i in range(len(bones)):
        put(i)
    new = {o: k for k, o in enumerate(order)}
    return [dict(bones[o], parent=new[bones[o]['parent']] if bones[o]['parent'] >= 0 else -1) for o in order]


class Skeleton:
    """FH6's Mojo skeleton as FH2 wants it: GrannyRootBone on top; the bones nothing names (no name known for the
    hash, and no clip moves them) folded into their children; the steering wheel's bones the base car's (steering:
    [(name, parent's name, position, quaternion)] of its skeleton.gr2, STEERING), FH6's own and those below them
    left out; LODError by FH2's rule, the bones sorted by it."""

    def __init__(self, files, steering=(), extra=(), groups=None):
        sk = next((k for k in files if k.endswith('animations/mojo/skeleton.skeld')), None)
        mb = next((k for k in files if k.endswith('_skeleton.modelbin')), None)
        if not sk or not mb:
            raise ValueError('FH6\'s car has no ' + ('Mojo skeleton (skeleton.skeld)' if not sk else 'skeleton.modelbin'))
        self.hs, self.par, self.rest = mj.read_skeld(files[sk]())
        self.modelbin = fm.read_skel(next(b for b in fm.read_bundle(files[mb]())[1] if b['tag'] == 'Skel')['data'])
        names = {mj.fnv1a64(n): n for n in bone_names()}
        names.update({mj.fnv1a64(b[0]): b[0] for b in self.modelbin})   # FH6's own spelling wins
        self.clips = []
        moved = set()
        for cn in sorted(k for k in files if '/animations/mojo/clip/' in '/' + k and k.endswith('.clipd')):
            d = files[cn]()
            for c in mj.read_clips(d):
                r = mj.decode_qvv(d, c['acl'][0])
                self.clips.append((c, r))
                for ti, tr in enumerate(r['tracks']):
                    if ti < len(c['bones']) and (tr['rtype'] != 'default' or tr['ttype'] != 'default'):
                        moved.add(c['bones'][ti])
        keep = [h in names or h in moved for h in self.hs]
        self.folded = sum(not k for k in keep)
        out = [dict(name='GrannyRootBone', parent=-1, t=(0.0, 0.0, 0.0), q=(0.0, 0.0, 0.0, 1.0), src=None)]
        index = {}
        for i, h in enumerate(self.hs):   # locals relative to the nearest kept bone above
            if not keep[i]:
                continue
            t, q = tuple(self.rest[i][0]), tuple(self.rest[i][1])
            p = self.par[i]
            while p >= 0 and not keep[p]:
                tp, qp = self.rest[p]
                t = tuple(a + b for a, b in zip(tp, mj.qrot(qp, t)))
                q = mj.qmul(tuple(qp), q)
                p = self.par[p]
            q = skel.qnorm(q)
            if max(abs(x) for x in t) < 1e-6:
                t = (0.0, 0.0, 0.0)
            if max(abs(x) for x in q[:3]) < 1e-6:
                q = (0.0, 0.0, 0.0, 1.0)
            index[i] = len(out)
            out.append(dict(name=names.get(h, 'fh6_%016x' % h), parent=index[p] if p >= 0 else 0, t=t, q=q, src=i))
        at = {b['name'].lower(): k for k, b in enumerate(out)}
        if 'root' not in at:
            raise ValueError('FH6\'s Mojo skeleton has no root bone')
        # FH6's models stand on its skeleton.modelbin. A few bones are elsewhere there than in the Mojo skeleton (the
        # rotors' centres on some cars, anchors) or only there (controlArm, spindle, rotor centres on others: the
        # game's own to move): a bone no clip moves stands where the modelbin has it (those below it go with it)
        self.placed = []
        g, w = fm.bone_globals(self.modelbin), None
        for j, (name, parent, _) in enumerate(self.modelbin):
            if name == '<root>':
                continue
            if w is None:
                w = mj._worlds([(b['t'], b['q']) for b in out], [b['parent'] for b in out])
            wt = tuple(float(x) for x in g[j][3, :3])
            k = at.get(name.lower())
            if k is None:
                p = parent
                while p >= 0 and self.modelbin[p][0].lower() not in at:
                    p = self.modelbin[p][1]
                k = at[name.lower()] = len(out)
                out.append(dict(name=name, parent=at[self.modelbin[p][0].lower()] if p >= 0 else 0, src=None))
            elif out[k]['src'] is None or self.hs[out[k]['src']] in moved or math.dist(w[1][k], wt) < 1e-4:
                continue
            pq, pt = w[0][out[k]['parent']], w[1][out[k]['parent']]
            out[k]['t'] = mj.qrot(mj.qconj(pq), tuple(a - b for a, b in zip(wt, pt)))
            out[k]['q'] = skel.qnorm(mj.qmul(mj.qconj(pq), mat2q(g[j][:3, :3].T)))
            self.placed.append(name)
            w = None
        self.left_out = []   # FH6's bones below its steering wheel
        if steering:
            st = {s[0].lower() for s in steering}
            cut = set()
            for k, b in enumerate(out):
                if b['name'].lower() in st or b['parent'] in cut:
                    cut.add(k)
            self.left_out = [out[k]['name'] for k in sorted(cut) if out[k]['name'].lower() not in st]
            new, kept = {-1: -1}, []
            for k, b in enumerate(out):
                if k not in cut:
                    new[k] = len(kept)
                    kept.append(dict(b, parent=new[b['parent']]))
            at = {b['name'].lower(): k for k, b in enumerate(kept)}
            for name, parent, t, q in steering:
                at[name.lower()] = len(kept)
                kept.append(dict(name=name, parent=at.get((parent or '').lower(), at['root']), t=tuple(t), q=tuple(q), src=None))
            out = kept
        # extra: the base car's bones (as steering's) its state machine and the clips kept from it name; those FH6
        # hasn't got go in as the base car has them (a car with a screen for a dash has no needle bones), so that
        # nothing there names a bone the car hasn't got. Nothing is drawn on them
        self.added = []
        at = {b['name'].lower(): k for k, b in enumerate(out)}
        for name, parent, t, q in extra:
            if name.lower() not in at:
                at[name.lower()] = len(out)
                out.append(dict(name=name, parent=at.get((parent or '').lower(), at['root']), t=tuple(t), q=tuple(q), src=None))
                self.added.append(name)
        # groups: {clip key: the bone its part's clips play below (build())}. An FH6 bone such a clip moves that hangs
        # elsewhere goes below that bone, with those above it up to root, standing where it stood (rel: root seen
        # from the group bone, for a clip that gives the bone's whole pose)
        self.grouped, self.ungrouped = [], []
        of_hash = {self.hs[b['src']]: k for k, b in enumerate(out) if b['src'] is not None}
        w = mj._worlds([(b['t'], b['q']) for b in out], [b['parent'] for b in out]) if groups else None
        for c, r in self.clips if groups else ():
            g = at.get(str(groups.get(c['key'])).lower())
            for ti, tr in enumerate(r['tracks'] if g is not None else ()):
                if ti >= len(c['bones']) or (tr['rtype'] == 'default' and tr['ttype'] == 'default'):
                    continue
                k, top = of_hash.get(c['bones'][ti]), None
                while k is not None and k != g and k != at['root'] and out[k]['parent'] >= 0:
                    k, top = out[k]['parent'], k
                if k != at['root'] or top is None:   # below its group bone already (or not below root)
                    continue
                if out[top]['name'].lower().startswith('root_bone'):
                    self.ungrouped.append('%s (below %s, not %s)' % (out[of_hash[c['bones'][ti]]]['name'],
                                                                     out[top]['name'], out[g]['name']))
                    continue
                inv, gt = mj.qconj(w[0][g]), w[1][g]

                def seen(q, t):
                    return mj.qrot(inv, tuple(a - b for a, b in zip(t, gt))), skel.qnorm(mj.qmul(inv, q))
                t, q = seen(w[0][top], w[1][top])
                out[top].update(parent=g, t=t, q=q, rel=seen(w[0][at['root']], w[1][at['root']]))
                self.grouped.append('%s (%s)' % (out[top]['name'], out[g]['name']))
        if self.grouped:
            out = parents_first(out)
        lod = lod_errors([b['parent'] for b in out], [b['t'] for b in out])
        order = sorted(range(len(out)), key=lambda i: -lod[i])       # stable: a parent stays before its children
        new = {o: k for k, o in enumerate(order)}
        self.bones = [dict(out[o], parent=new[out[o]['parent']] if out[o]['parent'] >= 0 else -1, lod=lod[o]) for o in order]
        self.of_src = {b['src']: k for k, b in enumerate(self.bones) if b['src'] is not None}
        self.by_hash = {self.hs[s]: k for s, k in self.of_src.items()}
        self.apart = set()   # the bones elsewhere than in the Mojo skeleton: the placed ones and those below them
        for k, b in enumerate(self.bones):
            if b['name'] in self.placed or b['parent'] in self.apart:
                self.apart.add(k)

    def worlds(self):
        w = []
        for b in self.bones:
            if b['parent'] < 0:
                w.append((b['t'], b['q']))
            else:
                pt, pq = w[b['parent']]
                w.append((tuple(a + c for a, c in zip(pt, mj.qrot(pq, b['t']))), mj.qmul(pq, b['q'])))
        return w

    def granny_bones(self):
        out = []
        for b, (wt, wq) in zip(self.bones, self.worlds()):
            m = np.eye(4)
            m[:3, :3] = np.array(skel.q2mat(wq))
            m[:3, 3] = wt
            flags = (1 if any(b['t']) else 0) | (2 if b['q'] != (0.0, 0.0, 0.0, 1.0) else 0)
            out.append({'Name': b['name'], 'ParentIndex': b['parent'],
                        'Transform': {'Flags': flags, 'Position': [float(np.float32(x)) for x in b['t']],
                                      'Orientation': [float(np.float32(x)) for x in b['q']],
                                      'ScaleShear': [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]},
                        'InverseWorldTransform': [float(np.float32(x)) for x in np.linalg.inv(m).T.reshape(-1)],
                        'LODError': float(np.float32(b['lod'])), 'ExtendedData': null()})
        return out


def write_skeleton(template, sk):
    """skeleton.gr2 with sk's bones; `template` (a stock skeleton.gr2) gives the Granny structure."""
    f = gr2.GR2(template)
    root = f.root()
    root['Skeletons'][0]['Bones'] = sk.granny_bones()
    root['ArtToolInfo']['ExtendedData'] = null()       # the template car's Max file summary
    if root['Models'][0]['Skeleton'] is not root['Skeletons'][0]:
        raise ValueError('the base car\'s skeleton.gr2 has a model on another skeleton')
    return gr2write.write(f, root)


def skel_blob(bones):
    """Skel 0.0 data of [(name, parent, local 4x4)]: per bone its parent, first child (0xFFFF: none) and next
    sibling (-1: none), then the matrix."""
    n = len(bones)
    first, nxt, last = [0xFFFF] * n, [-1] * n, {}
    for i, (_, parent, _) in enumerate(bones):
        if parent >= 0:
            if first[parent] == 0xFFFF:
                first[parent] = i
            if parent in last:
                nxt[last[parent]] = i
            last[parent] = i
    out = [struct.pack('<H', n)]
    for i, (name, parent, m) in enumerate(bones):
        nb = name.encode('latin-1')
        out.append(struct.pack('<I', len(nb)) + nb + struct.pack('<hHh', parent, first[i], nxt[i]) +
                   np.asarray(m, '<f4').tobytes())
    return b''.join(out)


def modelbin_bones(fh6, base, gone=()):
    """([(name, parent, local 4x4)], FH6's bones left out) of the pack's skeleton.modelbin: FH6's (read_skel rows)
    with its steering wheel's bones and those below them left out and the base car's steering bones put in, on the
    bone of their parent's name (root's children after its others, so parents still come first). `gone`: the bones
    the pack's skeleton.gr2 left out (a traffic car's hand anchors hang on root here, on the steering wheel there)."""
    st = {n.lower() for n in STEERING}
    mine = [b for b in base if b[0].lower() in st]
    if not mine:
        return list(fh6), []
    cut = set()
    for i, (name, parent, _) in enumerate(fh6):
        if name.lower() in st or parent in cut or name in gone:
            cut.add(i)
    new, out = {-1: -1}, []
    for i, (name, parent, m) in enumerate(fh6):
        if i not in cut:
            new[i] = len(out)
            out.append((name, new[parent], m))
    at = {b[0].lower(): k for k, b in enumerate(out)}
    g = fm.bone_globals(base)
    for i, (name, parent, m) in enumerate(base):
        if name.lower() not in st:
            continue
        pn = base[parent][0].lower() if parent >= 0 else None
        if pn not in at:   # on a bone FH6 hasn't got: on root, where the base car has it
            pn, m = 'root', g[i]
        at[name.lower()] = len(out)
        out.append((name, at[pn], m))
    return out, [fh6[i][0] for i in sorted(cut) if fh6[i][0].lower() not in st]


def on_skeleton(bones, world):
    """[(name, parent, local 4x4)] with each bone where the pack's skeleton.gr2 has it (world: {name: Xform}), so
    the two files are one skeleton; a bone the gr2 hasn't got (<root>) keeps its matrix."""
    g, out = [], []
    for name, parent, m in bones:
        x = world.get(name)
        if x is None:
            g.append(m @ g[parent] if parent >= 0 else m)
        else:
            c = np.eye(4)
            c[:3, :3] = np.array(skel.q2mat(x.q)).T
            c[3, :3] = x.p
            g.append(c)
        out.append((name, parent, g[-1] @ np.linalg.inv(g[parent]) if parent >= 0 else g[-1]))
    return out


def write_modelbin(template, bones):
    """skeleton.modelbin with `bones`; `template` (the base car's) gives the bundle and its Modl."""
    blobs = fm.read_bundle(template)[1]
    next(b for b in blobs if b['tag'] == 'Skel')['data'] = skel_blob(bones)
    return fm.write_bundle(blobs)


# ---------------------------------------------------------------------------------------------- clips

def clip_poses(sk, c, r):
    """{bone (sk.bones index): ([quaternion per sample] or None, [position per sample] or None)} local poses FH6's
    clip gives the bones it moves, in FH2's terms (a track is the bone's whole local pose): a part clip is additive
    on the rest pose (rotation rest x delta, position rest + rest's rotation of the delta), a gauge's absolute; None
    where the clip leaves the rest pose. Also notes."""
    out, notes = {}, []
    for ti, tr in enumerate(r['tracks']):
        if tr['rtype'] == 'default' and tr['ttype'] == 'default':
            continue
        if tr['stype'] != 'default':
            notes.append('track %d has a scale sub-track (left out)' % ti)
        k = sk.by_hash.get(c['bones'][ti]) if ti < len(c['bones']) else None
        if k is None:
            notes.append('track %d moves a bone the skeleton hasn\'t got (left out)' % ti)
            continue
        b = sk.bones[k]
        qs = ps = None
        rel = None if c['additive'] else b.get('rel')   # (position, rotation) of FH6's parent seen from its group bone
        if tr['r'] is not None:
            qs, last = [], None
            for qd in tr['r']:
                q = mj.qmul(b['q'], tuple(qd)) if c['additive'] else mj.qmul(rel[1], tuple(qd)) if rel else tuple(qd)
                if last is not None and sum(x * y for x, y in zip(q, last)) < 0:
                    q = tuple(-x for x in q)
                qs.append(q)
                last = q
        if tr['t'] is not None:
            ps = [tuple(x + y for x, y in zip(b['t'], mj.qrot(b['q'], td))) if c['additive'] else
                  tuple(x + y for x, y in zip(rel[0], mj.qrot(rel[1], td))) if rel else tuple(td) for td in tr['t']]
        out[k] = (qs, ps)
    return out, notes


def write_clip(template, sk, c, r):
    """(FH2 clip, notes) of FH6's clip (c: its record, r: its decoded tracks); `template`, the base car's clip of
    that name, gives the Granny structure, the animation's name and, but for a part's open and close clips, the text
    tracks."""
    f = gr2.GR2(template)
    root = f.root()
    tg, a = root['TrackGroups'][0], root['Animations'][0]
    if a['TrackGroups'][0] is not tg:
        raise ValueError('the base car\'s clip has more than one track group')
    name, ns, rate = a['Name'], r['num_samples'], r['rate']
    poses, notes = clip_poses(sk, c, r)
    tracks = []
    for k, (qs, ps) in poses.items():
        b = sk.bones[k]
        if qs is None:
            rot = c_const4(b['q']) if b['q'] != (0.0, 0.0, 0.0, 1.0) else c_identity(4)
        else:
            rot = c_keys(qs, rate) if ns > 1 and max(rot_angle(q, qs[0]) for q in qs) > 1e-4 else c_const4(qs[0])
        if ps is None:
            pos = c_const3(b['t']) if any(b['t']) else c_identity(3)
        else:
            pos = c_keys(ps, rate) if ns > 1 and max(math.dist(p, ps[0]) for p in ps) > 1e-7 else c_const3(ps[0])
        tracks.append({'Name': b['name'], 'Flags': 0, 'OrientationCurve': {'CurveData': rot},
                       'PositionCurve': {'CurveData': pos}, 'ScaleShearCurve': {'CurveData': c_identity(9)}})
    tracks.sort(key=lambda t: t['Name'])            # stock: sorted by strcmp (4,905 of 4,905 track groups)
    dur = (ns - 1) / rate
    part, _, way = name.rpartition('_')
    if way.lower() in ('open', 'close'):
        opening = way.lower() == 'open'
        texts = [{'Name': 'root', 'Entries': (
            [{'TimeStamp': 0.0, 'Text': 'open begin'}, {'TimeStamp': dur, 'Text': 'open end'},
             {'TimeStamp': dur, 'Text': 'close begin'}] if opening else
            [{'TimeStamp': 0.0, 'Text': 'open end'}, {'TimeStamp': 0.0, 'Text': 'close begin'},
             {'TimeStamp': dur, 'Text': 'close end'}])}]
        audio = [s for s in c['strings'] if s.startswith('AudioEvent:')]
        group = next((b['name'] for b in sk.bones if b['name'].lower() == ('root_bone' + part).lower()), None)
        if audio and group:   # FH2 puts the sound on the part's group bone, a frame after an open / before a close ends
            texts.append({'Name': group, 'Entries': [{'TimeStamp': float(np.float32(1 / rate if opening else dur - 1 / rate)),
                                                      'Text': audio[0]}]})
        elif audio:
            notes.append('no root_bone%s bone to put its sound on' % part)
        tg['TextTracks'] = sorted(texts, key=lambda t: t['Name'])
    tg['TransformTracks'] = tracks
    a['Duration'], a['TimeStep'] = float(np.float32(dur)), float(np.float32(TIMESTEP))
    return gr2write.write(f, root), notes


def still_clip(data, sk):
    """(the base car's clip holding still every bone it moves that the skeleton has (its rest pose), how many):
    for a part FH6 has no clip for. Its tracks of bones the skeleton hasn't got stay: Granny binds none."""
    f = gr2.GR2(data)
    root = f.root()
    rest = {b['name']: b for b in sk.bones}
    n = 0
    for tg in root['TrackGroups']:
        for tr in tg['TransformTracks']:
            b = rest.get(tr['Name'])
            if b is not None:
                tr['OrientationCurve']['CurveData'] = c_const4(b['q']) if b['q'] != (0.0, 0.0, 0.0, 1.0) else c_identity(4)
                tr['PositionCurve']['CurveData'] = c_const3(b['t']) if any(b['t']) else c_identity(3)
                tr['ScaleShearCurve']['CurveData'] = c_identity(9)
                n += 1
    return gr2write.write(f, root), n


def check_clip(data, sk, c, r, gbones):
    """(largest rotation error in degrees, largest position error in metres, the same two past what the curve may be
    off) of a written clip, read back, against FH6's own samples (at most 61 of them, evenly). FH6 goes straight
    from sample to sample; a degree-2 curve rounds the corners that has and swings a little around a jump (a wiper
    turning back, a strut that flips over, a panel FH6 hides by moving it 15 or 500 m in one frame: 0.035 of the
    jump at the next sample, half as much at each one further). So at a sample it may be off by STEP of a step
    there, 0.6 of that a sample away, and so on. The ends are exact."""
    clip = anim.Clip(data)
    poses, _ = clip_poses(sk, c, r)
    ns, rate = r['num_samples'], r['rate']
    eq = ep = xq = xp = 0.0
    if set(clip.tracks) != {sk.bones[k]['name'] for k in poses}:
        raise ValueError('a clip\'s tracks came out other than the bones FH6 moves')

    def room(steps, s):
        return max((STEP * st * 0.6 ** (j - s if j >= s else s - j - 1) for j, st in steps), default=0.0)
    steps = {}
    for k, (qs, ps) in poses.items():
        rs = [(j, rot_angle(qs[j], qs[j + 1])) for j in range(ns - 1)] if qs is not None else []
        ts = [(j, math.dist(ps[j], ps[j + 1])) for j in range(ns - 1)] if ps is not None else []
        steps[k] = [x for x in rs if x[1] > 1e-3], [x for x in ts if x[1] > 1e-5]
    for s in sorted({round(i * (ns - 1) / 60) for i in range(61)}):
        mine = clip.pose(s / rate)
        for k, (qs, ps) in poses.items():
            b = sk.bones[k]
            e = rot_angle(mine[b['name']].q, qs[s] if qs is not None else b['q'])
            eq, xq = max(eq, e), max(xq, e - room(steps[k][0], s))
            e = math.dist(mine[b['name']].p, ps[s] if ps is not None else b['t'])
            ep, xp = max(ep, e), max(xp, e - room(steps[k][1], s))
    return eq, ep, xq, xp


# ---------------------------------------------------------------------------------------------- the gauges' ranges

def gauge_ranges(gsf, config):
    """(the .gsf with its gauge parameters' full-scale values made FH6's, notes). FH6's MojoConfig.xml gives each
    gauge clip the value its last frame shows (a GaugeNormaliser's last point: the E46's tachometer 9, its
    speedometer 187); FH2's state machine has them as a parameter's MaxValue (the E36's 8 and 174), the parameter
    named by the start of the clip's name (tach, speed, fuel). Written in place (the three floats of each parameter,
    then the file's CRC), so the file is otherwise the base car's byte for byte."""
    full = {m.group(1).lower(): float(re.findall(r'In="([^"]+)"', m.group(2))[-1])
            for m in re.finditer(r'<GaugeNormaliser Name="([^"]+)">(.*?)</GaugeNormaliser>', config, re.S)
            if re.search(r'In="', m.group(2))}
    found = []

    def walk(v, seen):
        if isinstance(v, gr2.Variant):
            v = v.obj
        if isinstance(v, dict):
            if id(v) in seen:
                return
            seen.add(id(v))
            if 'parametersToken' in v and 'nodeToken' in v:
                found.append(([e['EdgeName'] for e in v['nodeToken']['OutputEdges']], v['parametersToken']['Parameters']))
            for x in v.values():
                walk(x, seen)
        elif isinstance(v, list):
            for x in v:
                walk(x, seen)
    walk(gr2.GR2(gsf).root(), set())
    out, notes = bytearray(gsf), []
    for edges, params in found:
        new = [dict(p) for p in params]
        for e, p in zip(edges, new):
            g = max((g for g in full if g.startswith(e.lower())), key=len, default=None)
            if g is not None and e and abs(full[g] - p['MaxValue']) > 1e-6:
                notes.append('%s full scale %g (the base car\'s %g)' % (g, full[g], p['MaxValue']))
                p['MaxValue'] = full[g]
        if new == [dict(p) for p in params]:
            continue

        def raw(ps):
            return struct.pack('<%df' % (3 * len(ps)), *[x for p in ps for x in (p['MinValue'], p['MaxValue'], p['DefaultValue'])])
        at = bytes(out).find(raw(params))
        if at < 0 or bytes(out).find(raw(params), at + 1) >= 0:
            notes = [n + ': NOT set (the parameters aren\'t found once in the file)' for n in notes]
            return gsf, notes
        out[at:at + 12 * len(new)] = raw(new)
    if bytes(out) != gsf:
        struct.pack_into('<I', out, 0x28, zlib.crc32(bytes(out[0x68:])) & 0xFFFFFFFF)
        if not gr2.crc_ok(bytes(out)):
            raise ValueError('the .gsf\'s CRC came out wrong')
    return bytes(out), notes


# ---------------------------------------------------------------------------------------------- the active aero

OPS = ('<', '>', '<=', '>=')       # a scalar_compare's Operation
NEVER = 1e5                        # a speed no car reaches: what FH6 has no rule for never starts
AERO = {'wingup': 'ActiveAeroEngage', 'engageactiveaero': 'ActiveAeroEngage',     # a conditional's name: FH6's rule
        'wingdown': 'ActiveAeroDisengage', 'disengageactiveaero': 'ActiveAeroDisengage',
        'highspeed': 'HighSpeedModeEngage',
        'airbrake': 'AirbrakeEngage', 'air brake': 'AirbrakeEngage', 'engageairbrake': 'AirbrakeEngage'}


def _aero_set(gsf, config):
    """(the .gsf's file, its tree with FH6's values in, notes): aero_rules()'s work on the tree."""
    rules = {m.group(1): dict(re.findall(r'(\w+)="([^"]*)"', m.group(2)))
             for m in re.finditer(r'<TriggeredDynamicsDef\s+Type="(\w+)"([^>]*)>', config)}
    f = gr2.GR2(gsf)
    root = f.root()
    notes = {}

    def obj(v):
        return v.obj if isinstance(v, gr2.Variant) else v

    def compare(name, role, c):
        node = obj(c['OutputNodeToken'])
        edges = node['nodeToken']['OutputEdges'] if node else []
        edge = edges[c['OutputIdx']]['EdgeName'].lower() if 0 <= c['OutputIdx'] < len(edges) else ''
        op, old, mine, new = c['Operation'], c['ReferenceValue'], rules.get(role, {}), None
        if edge == 'speed':
            if op in (1, 3):                              # from this speed up
                new = float(mine.get('TriggerVal', NEVER))
            elif role == 'ActiveAeroDisengage':
                new = float(mine['TriggerVal']) if 'TriggerVal' in mine else None
            elif role == 'ActiveAeroEngage':              # up to the high-speed mode's speed
                new = float(rules.get('HighSpeedModeEngage', {}).get('TriggerVal', NEVER))
            if new not in (None, NEVER) and op in (0, 1):
                new += 1                                  # FH6's value is FH2's less one where FH2 compares strictly
        elif edge == 'brake':
            new = float(mine['TriggerBrakeVal']) if 'TriggerBrakeVal' in mine else NEVER if op in (1, 3) and not mine else None
        if new is not None and abs(new - old) > 1e-6:
            c['ReferenceValue'] = new
            notes['%s %s %s %s (was %g)' % (name, edge, OPS[op], 'never' if new == NEVER else '%g' % new, old)] = 1

    def walk(v, seen):
        v = obj(v)
        if isinstance(v, dict):
            if id(v) in seen:
                return
            seen.add(id(v))
            mine = 'state_machineToken' in v and re.sub('[ _]', '', v['nodeToken']['Name'].lower()) == 'activeaero'
            for c in v['state_machineToken']['Conditionals'] if mine else ():   # not the Aventador's vents' highSpeed
                c = obj(c['Variant'])
                role = AERO.get(c['conditionalToken']['Name'].lower()) if c and 'scalar_compareToken' in c else None
                for x in c['scalar_compareToken']['Compares'] if role else ():
                    compare(c['conditionalToken']['Name'], role, x)
            for x in v.values():
                walk(x, seen)
        elif isinstance(v, list):
            for x in v:
                walk(x, seen)
    walk(root, set())
    return f, root, list(notes)


def aero_rules(gsf, config):
    """(the .gsf with its active aero's trigger values made FH6's, notes). A stock state machine starts the wing's
    states by comparing the game's speed (mph) and brake (0-1) with values of its own (the 650S's: wingUp above 60,
    wingDown below 55, highSpeed above 150, airBrake past half brake). FH6's MojoConfig.xml has the car's own as
    TriggeredDynamicsDef lines (ActiveAeroEngage, ActiveAeroDisengage, HighSpeedModeEngage, AirbrakeEngage:
    TriggerVal, TriggerBrakeVal), in FH2's units: for the cars both games have they are FH2's values, less one
    where FH2 compares strictly (> 60 is 59, < 55 is 54, >= 60 is 60). Each conditional of a known name (AERO) in
    a state machine named active aero takes its rule's values; a rule FH6 hasn't got never starts (the GTD has no
    high-speed mode: its wing stays up). Only values change: a conditional without a speed compare gets none. The
    file is written anew (the same tree: gr2write), only when a value changes."""
    f, root, notes = _aero_set(gsf, config)
    if not notes:
        return gsf, []
    data = gr2write.write(f, root)
    if not gr2.crc_ok(data) or _aero_set(data, config)[2]:
        raise ValueError('the .gsf with FH6\'s active aero values came out wrong')
    return data, notes


# ---------------------------------------------------------------------------------------------- all of it

def _strings(v, out, seen):
    """Every string in a Granny tree (a .gsf's), into the set out."""
    if isinstance(v, gr2.Variant):
        v = v.obj
    if isinstance(v, str):
        out.add(v)
    elif isinstance(v, dict):
        if id(v) not in seen:
            seen.add(id(v))
            for x in v.values():
                _strings(x, out, seen)
    elif isinstance(v, list):
        for x in v:
            _strings(x, out, seen)


def build(src, base_zip, base, log=print, donor=None):
    """{entry of the base car's zip: its new bytes} for the pack (the module's doc), from the FH6 car `src` (its
    extracted folder or zip). `donor`: (zip, name) of the stock car whose state machine and part clips' slots the
    pack takes, where that isn't the base car (its clips' entries the base car hasn't got are new ones). Logs what
    it made. Raises ValueError (and what reading the files raises) when FH6's car has no skeleton of its own or a
    file made doesn't check out."""
    files = mj._files(src)
    dz, dname = donor or (base_zip, base)
    gr_entry = car_bones.gr2_skeleton_entry(base_zip, base)
    sk_entry = car_bones.modelbin_skeleton_entry(base_zip, base)
    gbase = skel.bones_of(gr2.GR2(base_zip.read(gr_entry)).root()['Skeletons'][0])
    steering = [(name, gbase[parent][0] if parent >= 0 else None, rest.p, rest.q)
                for name, parent, rest, _ in gbase if name in STEERING]
    # the bones the state machine names, and those its car's clips FH6 has none for move (with those above them)
    gdon = gbase if dz is base_zip else skel.bones_of(
        gr2.GR2(dz.read(car_bones.gr2_skeleton_entry(dz, dname))).root()['Skeletons'][0])
    gsf = next((n for n in dz.namelist() if n.lower().endswith('.gsf')), None)
    want, moves = set(), {}   # moves: {clip key: the bones the state machine's car's clip moves}
    if gsf:
        _strings(gr2.GR2(dz.read(gsf)).root(), want, set())
    keys6 = {c['key'] for k in files if '/animations/mojo/clip/' in '/' + k and k.endswith('.clipd')
             for c in mj.read_clips(files[k]())}
    for n in dz.namelist():
        low = n.replace('\\', '/').lower()
        if low.startswith('animations/') and low.endswith('.gr2'):
            moves[mj.fnv1a32(low.split('/')[-1][:-4])] = list(anim.Clip(dz.read(n)).tracks)
    # each clip's group bone (the module's doc): the one bone below root its bones hang from, named root_bone...
    by, need, groups = {b[0].lower(): i for i, b in enumerate(gdon)}, set(), {}
    for key, ts in moves.items():
        if key not in keys6:
            want.update(ts)
        tops = set()
        for t in ts:
            i = by.get(t.lower(), -1)
            while i >= 0 and gdon[i][1] >= 0 and gdon[gdon[i][1]][0] != 'root':
                i = gdon[i][1]
            tops.add(gdon[i][0] if i >= 0 else '')
        if len(tops) == 1 and min(tops).lower().startswith('root_bone'):
            groups[key] = min(tops)
    want.update(groups.values())
    for s in want:
        i = by.get(s.lower(), -1)
        while i >= 0 and i not in need:
            need.add(i)
            i = gdon[i][1]
    extra = [(gdon[i][0], gdon[gdon[i][1]][0], gdon[i][2].p, gdon[i][2].q) for i in sorted(need)
             if gdon[i][1] >= 0 and gdon[i][0] not in STEERING]
    sk = Skeleton(files, steering, extra, groups)
    out = {}

    # skeleton.gr2
    data = write_skeleton(base_zip.read(gr_entry), sk)
    gb = skel.bones_of(gr2.GR2(data).root()['Skeletons'][0])
    names = [b[0] for b in gb]
    w = skel.world_pose(gb)
    rq, rt = mj._worlds(sk.rest, sk.par)
    mojo = [(s, k) for s, k in sk.of_src.items() if k not in sk.apart]
    off = max((math.dist(w[sk.bones[k]['name']].p, rt[s]) for s, k in mojo), default=0.0)
    turn = max((rot_angle(w[sk.bones[k]['name']].q, rq[s]) for s, k in mojo), default=0.0)
    if not (gr2.crc_ok(data) and names[:2] == ['GrannyRootBone', 'root'] and len(set(names)) == len(names) and
            all(b[1] < i for i, b in enumerate(gb)) and off < 1e-4 and turn < 0.05):
        raise ValueError('skeleton.gr2 came out wrong (%.2g m, %.2g deg off FH6\'s bones)' % (off, turn))
    out[gr_entry] = data

    # skeleton.modelbin
    base_sk = base_zip.read(sk_entry)
    bones, left = modelbin_bones(sk.modelbin, fm.read_skel(next(b for b in fm.read_bundle(base_sk)[1] if b['tag'] == 'Skel')['data']),
                                 sk.left_out)
    data = write_modelbin(base_sk, on_skeleton(bones, w))
    back = fm.read_skel(next(b for b in fm.read_bundle(data)[1] if b['tag'] == 'Skel')['data'])
    g = fm.bone_globals(back)
    lost = [b[0] for b in back if b[0] not in w and b[0] != '<root>']
    off = max((math.dist(g[i][3, :3], w[b[0]].p) for i, b in enumerate(back) if b[0] in w), default=0.0)
    g6 = dict(zip((b[0] for b in sk.modelbin), fm.bone_globals(sk.modelbin)))   # the placed bones: where FH6's has them
    off = max([off] + [math.dist(g[i][3, :3], g6[b[0]][3, :3]) for i, b in enumerate(back) if b[0] in sk.placed])
    if lost or off > 1e-4 or [b[0] for b in back[:2]] != ['<root>', 'root']:
        raise ValueError('skeleton.modelbin came out wrong (%s; %.2g m off skeleton.gr2)' % (', '.join(lost) or 'no bone lost', off))
    out[sk_entry] = data
    log('    skeleton: FH6\'s %d bones (%d in skeleton.modelbin, the base car\'s had %d); %d of FH6\'s helper bones without a '
        'name folded into those below them' % (len(sk.bones), len(back), len(fm.read_skel(next(
            b for b in fm.read_bundle(base_sk)[1] if b['tag'] == 'Skel')['data'])), sk.folded) +
        ('; where FH6\'s skeleton.modelbin has them, not its Mojo skeleton: %s' % ', '.join(sk.placed) if sk.placed else '') +
        ('; the steering wheel\'s (%s) the base car\'s, as its driver holds it' % ', '.join(s[0] for s in steering) if steering else '') +
        ('; the base car\'s that FH6 hasn\'t got, for its state machine names them (nothing drawn on them): %s' % ', '.join(sk.added)
         if sk.added else '') +
        ('; FH6\'s below its steering wheel left out: %s' % ', '.join(sorted(set(left) | set(sk.left_out))) if left or sk.left_out else ''))

    if sk.grouped:
        log('    put below their part\'s group bone, where FH2 plays its clips, standing where they stood: ' +
            ', '.join(sk.grouped))
    if sk.ungrouped:
        log('    moved by a clip but below another part\'s group bone, left there: ' +
            ', '.join(sorted(set(sk.ungrouped))))
    # the part clips the state machine's car has: FH6's of the same name, else held still
    mine = {c['key']: (c, r) for c, r in sk.clips}
    made, still = [], []
    spelled = {n.replace('\\', '/').lower(): n for n in base_zip.namelist()}   # an entry the base car has: as it has it
    for n in dz.namelist():
        low = n.replace('\\', '/').lower()
        if not (low.startswith('animations/') and low.endswith('.gr2')):
            continue
        name, entry = low.split('/')[-1][:-4], spelled.get(low, n)
        hit = mine.pop(mj.fnv1a32(name), None)
        if hit is None:
            out[entry], k = still_clip(dz.read(n), sk)
            still.append('%s (%d bones)' % (name, k))
            continue
        data, notes = write_clip(dz.read(n), sk, *hit)
        eq, ep, xq, xp = check_clip(data, sk, *hit, gb)
        if not gr2.crc_ok(data) or xq > ROT_OK or xp > POS_OK:
            raise ValueError('%s came out %.2f deg, %.1f mm off FH6\'s' % (name, eq, ep * 1000))
        out[entry] = data
        tracks = sorted(anim.Clip(data).tracks)
        made.append('%s (%s; %.3f s; within %.2f deg)' % (name, ' '.join(tracks) or 'no bone', (hit[1]['num_samples'] - 1) / hit[1]['rate'], eq))
        for note in notes:
            log('    %s: %s' % (name, note))
    log('    clips FH6\'s own: ' + ('; '.join(made) or 'none'))
    if still:
        log('    clips FH6 has none for, held still: ' + ', '.join(still))
    if mine:
        log('    %d more clips of FH6\'s have no place in %s\'s state machine (.gsf): not played' % (len(mine), dname))

    # the state machine, under the base car's name, with FH6's active aero values and gauges' full scale
    cfg = next((k for k in files if k.endswith('mojoconfig.xml')), None)
    if gsf:
        data = stock = dz.read(gsf)
        if cfg:
            text = files[cfg]().decode('utf-8', 'replace')
            data, notes = aero_rules(data, text)
            if notes:
                log('    active aero, FH6\'s values: ' + '; '.join(notes))
            data, notes = gauge_ranges(data, text)
            if notes:
                log('    gauges: ' + '; '.join(notes))
        if data != stock or dz is not base_zip:
            out[next((n for n in base_zip.namelist() if n.lower().endswith('.gsf')), gsf.replace(dname, base))] = data
    return out


def main(argv):
    if len(argv) not in (2, 3):
        sys.exit(__doc__.split('\n\n')[0])
    z = zipfile.ZipFile(argv[1])
    base = os.path.basename(argv[1])[:-4]
    # self-check on stock data: a stock Skel blob comes back byte for byte from its own bones
    d = next(b for b in fm.read_bundle(z.read(car_bones.modelbin_skeleton_entry(z, base)))[1] if b['tag'] == 'Skel')['data']
    assert skel_blob(fm.read_skel(d)) == d, 'skel_blob() doesn\'t rebuild the base car\'s Skel'
    # and its skeleton.modelbin is its skeleton.gr2's bones: on_skeleton() gives each bone its own matrix back
    stock = fm.read_skel(d)
    world = skel.world_pose(skel.bones_of(gr2.GR2(z.read(car_bones.gr2_skeleton_entry(z, base))).root()['Skeletons'][0]))
    assert all(np.allclose(a[2], b[2], atol=1e-4) for a, b in zip(on_skeleton(stock, world), stock)), 'on_skeleton()'
    assert all(rot_angle(mat2q(skel.q2mat(q)), q) < 1e-3 for q in ((0.5, 0.5, 0.5, 0.5), (0.6, 0.0, 0.8, 0.0), (0.0, 0.0, 0.0, 1.0))), 'mat2q()'
    # a state machine written anew (aero_rules()) comes back with its CRC right and every string it had
    g = next((n for n in z.namelist() if n.lower().endswith('.gsf')), None)
    if g:
        f, a, b = gr2.GR2(z.read(g)), set(), set()
        root = f.root()
        _strings(root, a, set())
        back = gr2write.write(f, root)
        _strings(gr2.GR2(back).root(), b, set())
        assert gr2.crc_ok(back) and a == b, 'a .gsf written anew'
    # c_keys(): its band gives the controls of the plain least-squares fit (every control against every time)
    for n in (2, 3, 12, 9001):
        s = np.array([(math.sin(0.37 * j) * j, math.cos(1.1 * j)) for j in range(n)])
        c = c_keys(s, 30.0).obj
        ctrl = np.array(c['Controls']).reshape(-1, 2)
        assert np.array_equal(ctrl[0], s[0]) and np.array_equal(ctrl[-1], s[-1]), 'c_keys(): the ends'
        if n < 100:
            a = np.array([curves.sample_bspline(2, c['Knots'], [tuple(map(float, r)) for r in np.eye(n + 1)], k / 60.0)
                          for k in range(2 * n - 1)])
            y = np.array([s[k // 2] if k % 2 == 0 else (s[k // 2] + s[k // 2 + 1]) / 2 for k in range(2 * n - 1)])
            fit = np.linalg.lstsq(a[:, 1:-1], y - np.outer(a[:, 0], s[0]) - np.outer(a[:, -1], s[-1]), rcond=None)[0]
            assert np.allclose(ctrl[1:-1], fit, atol=1e-9), 'c_keys(): the fit'
    out = build(argv[0], z, base)
    for n, data in sorted(out.items()):
        print('%8d bytes  %s' % (len(data), n))
        if len(argv) == 3:
            p = os.path.join(argv[2], *n.replace('\\', '/').split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(data)


if __name__ == '__main__':
    main(sys.argv[1:])
