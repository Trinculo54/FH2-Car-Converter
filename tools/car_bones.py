"""car_bones.py: a pack car's moving parts (doors, hood, trunk, pop-up lamps, wipers, windows, gauge needles) turned
about FH6's pivots instead of the base car's (docs/fh2-cars.md 3.8).

A pack keeps the base car's skeleton and part clips (Animations\\*.gr2, stored uncompressed). A clip turns a bone
about the bone's place, and FH6's part, drawn where FH6 has it, turned about the base car's pivot: the RX-7's pop-up
lamps 15 cm off rose down and forward, its needles swung 10 cm off their dials. So each bone a base clip animates
that FH6's skeleton has too is moved to FH6's pivot, keeping the base car's orientation (the clips' rotation keys,
which are the bone's whole orientation, stay right):
  - only across the axis the clip turns it about (a hinge doesn't care where along its axis the pivot is: the
    Huracan's hood bones are 76 cm apart along it); a bone the clip only slides (windows) moves wholly;
  - the clips' position keys, relative to the bone's parent in skeleton.gr2 (exact, granny.cliptools);
  - skeleton.gr2: the bone's rest position and the InverseWorldTransform (inverse(world), transposed: row vectors)
    of every bone whose place changed; written uncompressed;
  - skeleton.modelbin and the Skel copy in each model written: the bone's local matrix;
  - every mesh on a bone whose place changed (the moved bones and those below them) moved back in that bone's frame
    by as much, so the part stays where it is at rest; the base car's own models with such meshes too.
Lights.bin needs nothing: its lights are in car space and follow a bone's movement from rest.

Parts FH6's own clips say how they move (fh6_mojo.part_motions(); pop-up lamps, doors, hoods and trunks: FH6_TURNS)
turn as FH6's do instead: the bone goes to FH6's hinge (the line FH6's motion turns about, not the bone's origin: FH6's parts slide
a little as they turn, the RX-7's lamps about a line 3.2 cm below and 3.9 cm ahead of theirs), and the base clips'
rotation keys are made FH6's turn about FH6's axis, as far through it at each key as the base clip is through its own
(the base car's timing: its clips' length and easing stay; the FD's lamps rose 57.3 deg in 0.4 s, FH6's RX-7's rise
47.4 in 1.0 s, so the pack's rise 47.4 in 0.4 s).

  plan(base_zip, base, fh6_skeleton_modelbin, motions=None) -> ({bone: Move}, notes)
  apply(moves, base_zip, base, out_dir, log) -> what failed
"""
import glob
import math
import os
import struct
import zlib

import numpy as np

import fh6_model as fm
from granny import anim, cliptools, gr2, gr2write, skel

MIN_MOVE = 0.003   # m: closer than this, left as it is
# parts whose base clips are made to turn as FH6's own clips turn them (fh6_mojo): clip names holding these (the
# pop-up lamps seen right in the game first)
FH6_TURNS = ('headlight', 'door', 'hood', 'trunk')
# wiper clips: an arm (not the blade below it, which keeps the base clip's tilt as it rides) turns as far as FH6's own
# wiper clip turns it, so it sweeps what FH6's wiper masks (fh6_car's wiper_masks()) clear: the Panda on the Metro
# swept the Metro's 88 deg, 22 short of FH6's 110 and of the cleared glass (2026-12-11). Along the base clip's own
# path (WiperStretch): FH6's arms wobble off one axis as they ride the glass (3 deg on the Panda, 5 on the T.50), as
# FH2's do (median 1.9 over 657 arms, the Metro's 3.9), so FH6's turn about one axis isn't theirs
FH6_WIPERS = ('wiperfront', 'wiperrear')
WIPER_STRETCH = (0.6, 1.7)  # FH6's sweep over the base clip's: outside this, the base clip's is kept
MAX_RESIDUAL = 0.010   # m: a part whose path strays further than this from turning about one line keeps the base's
MAX_WOBBLE = 2.0       # deg: and one whose turn strays further than this off one axis (struts aimed at a moving point)


NEEDLE_TILT = 1.0       # deg: a needle's base axis this far off its FH6 bone's or more is turned about FH6's
NEEDLE_TILT_MAX = 30.0  # deg: further, the nearest of FH6's bone axes isn't taken for the needle's


class WiperStretch:
    """FH6's sweep for a wiper arm (in place of fh6_mojo.Motion): the base clip's path, its turn about its own axis
    stretched to FH6's angle; base: the base clip's angle."""
    __slots__ = ('angle', 'base', 'hinge', 'origin')

    def __init__(self, angle, base, at):
        self.angle, self.base, self.hinge, self.origin = angle, base, at, at


class NeedleTurn:
    """FH6's motion for a needle (in place of fh6_mojo.Motion): its own axis (car space), the base clip's angle; or,
    with `timing` (times and angles: by_value()'s of fh6_mojo.GaugeTurn), FH6's own clip; `full`: the value the
    clip's end shows when it is laid out evenly in the gauge's value (the pack's state machine is given it,
    gauge_scales()), else None."""
    __slots__ = ('axis', 'angle', 'hinge', 'origin', 'tilt', 'timing', 'full')

    def __init__(self, axis, angle, at, tilt, timing=None, full=None):
        self.axis, self.angle, self.hinge, self.origin, self.tilt = axis, angle, at, at, tilt
        self.timing, self.full = timing, full


class Move:
    __slots__ = ('bone', 'old', 'new', 'axis', 'angle', 'clips', 'whole', 'fh6', 'base_angle', 'base_axis', 'carry')

    def __init__(self, bone, old, new, axis, angle, clips, whole, fh6=None, base_angle=None, base_axis=None,
                 carry=None):
        self.bone, self.old, self.new, self.axis, self.angle, self.clips, self.whole = \
            bone, old, new, axis, angle, clips, whole
        self.fh6 = fh6                  # FH6's motion (fh6_mojo.Motion) the base clips are made to turn by, or None
        self.base_angle = base_angle    # with it: the base clips' own largest turn (degrees)
        self.base_axis = base_axis      # and its axis (car space), which FH6's may turn the other way about
        self.carry = carry              # how far its meshes go with it (car space; a needle to its dial), or None

    @property
    def reversed(self):
        """FH6's part turns the other way about its axis than the base clip turns the base's."""
        return self.fh6 is not None and self.base_axis is not None and float(np.dot(self.base_axis, self.axis)) < 0

    def __repr__(self):
        return f'<Move {self.bone} {np.linalg.norm(self.new - self.old) * 100:.1f} cm>'


# ---------------------------------------------------------------------------------------------- skeletons

def modelbin_bones(data):
    """(blobs, the Skel blob, [[name, parent, local 4x4 (row vectors), offset of its 16 floats in the blob]])."""
    blobs = fm.read_bundle(data)[1]
    sk = next(b for b in blobs if b['tag'] == 'Skel')
    d = sk['data']
    n = struct.unpack_from('<H', d, 0)[0]
    p, out = 2, []
    for _ in range(n):
        ln = struct.unpack_from('<I', d, p)[0]
        name = d[p + 4:p + 4 + ln].decode('latin-1')
        p += 4 + ln
        parent = struct.unpack_from('<h', d, p)[0]
        p += 6
        out.append([name, parent, np.array(struct.unpack_from('<16f', d, p), np.float64).reshape(4, 4), p])
        p += 64
    return blobs, sk, out


def row_globals(bones):
    g = []
    for name, parent, m, *_ in bones:
        g.append(m @ g[parent] if parent >= 0 else m)
    return g


def with_places(bones, places):
    """New locals (row-vector 4x4 per bone) putting each bone in `places` ({name: world position}) there, keeping
    every other bone's local (so those below a moved one move with it) and every orientation."""
    g_new, locals_ = [], []
    for name, parent, m, *_ in bones:
        m = m.copy()
        if name in places:
            pw = g_new[parent] if parent >= 0 else np.eye(4)
            # world translation = t_local @ R_parent + t_parent
            m[3, :3] = (np.asarray(places[name], np.float64) - pw[3, :3]) @ np.linalg.inv(pw[:3, :3])
        locals_.append(m)
        g_new.append(m @ g_new[parent] if parent >= 0 else m)
    return locals_, g_new


# ---------------------------------------------------------------------------------------------- clips

def turn_of(track, rest):
    """(axis in the bone's parent frame, largest angle in degrees) a clip's track turns its bone by from its rest
    orientation `rest` (skeleton.gr2's; a closing clip starts open, so not its first key); None if it doesn't."""
    c = track.rot
    if c.identity or c.constant:
        return None
    q0 = tuple(rest)
    t0, t1 = (c.knots[0], c.knots[-1]) if c.knots else (0.0, 1.0)
    best, axis = 0.0, None
    for i in range(33):
        q = c.sample(t0 + (t1 - t0) * i / 32)
        d = skel.qmul(skel.qconj(q0), q)
        if d[3] < 0:
            d = tuple(-x for x in d)
        s = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
        ang = math.degrees(2 * math.atan2(s, d[3]))
        if ang > best and s > 1e-9:
            best, axis = ang, skel.qrot(q0, (d[0] / s, d[1] / s, d[2] / s))
    return (np.array(axis), best) if axis is not None and best > 0.5 else None


def base_clips(base_zip):
    """{zip entry: data} of the base car's part clips."""
    return {n: base_zip.read(n) for n in base_zip.namelist()
            if n.replace('\\', '/').lower().startswith('animations/') and n.lower().endswith('.gr2')}


def gr2_skeleton_entry(base_zip, base):
    want = f'{base.lower()}_skeleton.gr2'
    return next(n for n in base_zip.namelist() if n.replace('\\', '/').split('/')[-1].lower() == want)


def modelbin_skeleton_entry(base_zip, base):
    want = f'{base.lower()}_skeleton.modelbin'
    return next(n for n in base_zip.namelist() if n.replace('\\', '/').split('/')[-1].lower() == want)


# ---------------------------------------------------------------------------------------------- the plan

def plan(base_zip, base, fh6_skeleton, motions=None, dials=None, gauges=None):
    """({bone: Move}, notes) for the bones the base car's part clips animate that FH6's skeleton (its .modelbin
    bytes) has: from the base car's pivot (its skeleton.modelbin) to FH6's, across the clip's turning axis. A bone of
    an FH6_TURNS clip FH6's clips turn (motions: fh6_mojo.part_motions()'s, by lower-case bone name) goes to FH6's
    hinge across FH6's axis instead, and apply() makes the base clips turn it by FH6's angle about that axis; only
    where every bone its clips turn that FH6 turns too fits one hinge (a gas strut whose one half rides on the hood
    can't: half on FH6's turn and half on the base's, it would come apart), else its clips keep the base's turns.
    dials: dial_centres() of the pack's models; a needle bone near one goes to its centre (dial_targets()).
    gauges: fh6_mojo.gauge_turns(), by lower-case bone name: a needle FH6's gauge clips turn turns as they do."""
    _, _, b2 = modelbin_bones(base_zip.read(modelbin_skeleton_entry(base_zip, base)))
    g2 = row_globals(b2)
    at2 = {b[0]: g2[i] for i, b in enumerate(b2)}
    _, _, b6 = modelbin_bones(fh6_skeleton)
    g6 = row_globals(b6)
    at6 = {b[0].lower(): g6[i] for i, b in enumerate(b6)}
    # FH6's wiper bones the base car has by another name (its boneWiperC for the base car's boneWiperL): the pack's
    # models hang FH6's wiper on that bone (fh6_model.wiper_pairs()), so it goes to FH6's pivot as one of the same
    # name would
    pairs = fm.wiper_pairs(b6, b2)
    for k6, n2 in pairs.items():
        at6.setdefault(n2.lower(), at6[k6])
    gf = gr2.GR2(base_zip.read(gr2_skeleton_entry(base_zip, base)))
    gb = skel.bones_of(gf.root()['Skeletons'][0])
    gw = skel.world_pose(gb)
    gparent = {name: (gb[parent][0] if parent >= 0 else None) for name, parent, *_ in gb}
    gb_rest = {name: rest.q for name, parent, rest, _ in gb}
    turns, clips, turned_in = {}, {}, {}
    for n, data in base_clips(base_zip).items():
        try:
            c = anim.Clip(data)
        except (ValueError, KeyError, IndexError, struct.error):
            continue
        for name, tr in c.tracks.items():
            if name not in at2:
                continue
            clips.setdefault(name, []).append(n)
            t = turn_of(tr, gb_rest[name]) if name in gb_rest else None
            if t is not None:
                turned_in.setdefault(n, set()).add(name)
            if t is not None and (turns.get(name) is None or t[1] > turns[name][1]):
                par = gparent.get(name)
                rot = np.array(skel.q2mat(gw[par].q)) if par else np.eye(3)
                turns[name] = (rot @ t[0], t[1])
            else:
                turns.setdefault(name, None)
    moves, notes = {}, []
    motions = dict(motions or {})
    for k6, n2 in pairs.items():  # FH6's wiper's motion too, under the base car's name
        if k6 in motions:
            motions.setdefault(n2.lower(), motions[k6])
    rough = {}   # bones FH6 turns other than about one hinge: why
    for key, m in motions.items():
        if m.axis is None:
            continue
        if m.residual > MAX_RESIDUAL:
            rough[key] = f'strays {m.residual * 1000:.0f} mm from turning about one line'
        elif (m.wobble or 0.0) > MAX_WOBBLE:
            rough[key] = f'turns about an axis that moves ({m.wobble:.0f} deg)'

    def clip_name(entry):
        return entry.replace('\\', '/').split('/')[-1]

    def fh6_turns(entry, name):
        """Whether clip `entry` turns bone `name` as FH6's clips turn it: an FH6_TURNS clip."""
        return any(k in clip_name(entry).lower() for k in FH6_TURNS)

    def top_wiper(entry, name):
        """Whether clip `entry` is an FH6_WIPERS clip and nothing above bone `name` turns in it too."""
        if not any(k in clip_name(entry).lower() for k in FH6_WIPERS):
            return False
        p = gparent.get(name)
        while p is not None:
            if p in turned_in.get(entry, ()):
                return False
            p = gparent.get(p)
        return True
    tainted = {}  # FH6_TURNS clips with such a bone in them: they keep the base car's turns
    for entry, names in turned_in.items():
        if any(fh6_turns(entry, n) for n in names):
            bad = sorted(n for n in names if n.lower() in rough and fh6_turns(entry, n))
            if bad:
                tainted[entry] = bad
                notes.append(f'{clip_name(entry)}: FH6\'s ' + '; '.join(f'{n} {rough[n.lower()]}' for n in bad) +
                             ': the clip keeps the base car\'s turns')
    targets = dial_targets({n: at6[n.lower()][3, :3] for n in clips if n.lower() in at6}, dials)
    for name in sorted(clips):
        if name.lower() not in at6:
            continue
        old, six = at2[name][3, :3], at6[name.lower()][3, :3]
        dial = targets.get(name)
        d = six - old
        t = turns.get(name)
        m = motions.get(name.lower())
        if m is not None and t is not None and m.axis is not None and name.lower() not in rough and \
                not any(c in tainted for c in clips[name]) and \
                any(fh6_turns(c, name) for c in clips[name]):
            a = m.axis / np.linalg.norm(m.axis)
            d = m.hinge - old
            d = d - (d @ a) * a
            moves[name] = Move(name, old, old + d, a, m.angle, clips[name], False, m, t[1],
                               t[0] / np.linalg.norm(t[0]))
            continue
        whole = t is None
        carry = None if dial is None else dial - six
        d = d if dial is None else dial - old
        if not whole:
            a = t[0] / np.linalg.norm(t[0])
            d = d - (d @ a) * a
            carry = None if carry is None else carry - (carry @ a) * a
        dialled = not whole and any(w in name.lower() for w in NEEDLES) and \
            (gauges or {}).get(name.lower()) is not None
        if np.linalg.norm(d) < MIN_MOVE and not dialled:
            # (a needle FH6 has a gauge clip for turns as FH6 turns it wherever its pivot is: the M2 Competition's
            # speedo pivot is the 2015 M2's to the millimetre, so it kept that car's clip, 160 mph over its sweep,
            # on FH6's 180 mph dial, and read 135 at 117, 2026-12-15)
            continue
        if carry is not None:
            notes.append(f'{name}: to its dial\'s centre, its needle with it ({np.linalg.norm(carry) * 100:.1f} cm '
                         f'from FH6\'s bone)')
        moves[name] = Move(name, old, old + d, None if whole else t[0], 0.0 if whole else t[1], clips[name], whole,
                           carry=carry)
        if not whole and m is not None and m.angle and all(top_wiper(c, name) for c in clips[name]) and \
                WIPER_STRETCH[0] <= m.angle / t[1] <= WIPER_STRETCH[1] and abs(m.angle - t[1]) >= 2.0:
            moves[name].fh6 = WiperStretch(m.angle, t[1], moves[name].new)
            moves[name].base_angle = t[1]
            notes.append(f'{name}: sweeps FH6\'s {m.angle:.0f} deg along the base clip\'s path (its {t[1]:.0f}), as '
                         'far as FH6\'s wiper clears the glass')
        if not whole and any(w in name.lower() for w in NEEDLES):
            # a needle turns about the base car's axis, square to the base car's dial: on another car's dial, tilted
            # otherwise, its tip left the face as it turned (the Panda over the Metro: 7 deg apart, its speedo
            # needle into the dash at speed). FH6's needle bone has the needle's own axis as one of its three (on
            # 23 needles of 7 cars all within 2 deg of the needle's plane's normal; which one differs, Z on most, X
            # on the E46 M3): the one nearest the base clip's, signed as it, and the base clip's angle and timing
            rows = at6[name.lower()][:3, :3]
            rows = rows / np.linalg.norm(rows, axis=1, keepdims=True)
            a = t[0] / np.linalg.norm(t[0])
            k = int(np.argmax(np.abs(rows @ a)))
            a6 = rows[k] * np.sign(rows[k] @ a)
            off = math.degrees(math.acos(min(1.0, float(a6 @ a))))  # a needle FH6 has no gauge clip for goes by this
            g = (gauges or {}).get(name.lower())
            if g is not None:
                # FH6's own gauge clip, its axis and angles: the base clip is the base car's dial (the F1's tach ends
                # at 8,000 rpm: on the T.50 the needle stopped at 13 on its dial at 8,000, 2026-12-11), and its angle
                # the base car's sweep (the Panda's speedo read a third low on the Metro's 150 mph). Laid out evenly
                # in the gauge's value (by_value()), with the pack's state machine given its full scale
                # (gauge_scales()): neither game plays a gauge clip at a fixed rate
                a6 = np.array(g.axis, float)
                off = math.degrees(math.acos(min(1.0, abs(float(a6 @ a)))))
            if g is not None or NEEDLE_TILT <= off <= NEEDLE_TILT_MAX:
                mv = moves[name]
                # the pivot to the dial's centre across FH6's axis, not the base clip's: across the base axis it kept
                # its place along that one, and turning about one 5.5 deg off it the needle swung about a point off
                # the dial's centre by that place times the tilt's sine (the T.50's tach hub 6 cm high of its dial
                # on the F1's, 2026-12-11). Its needle with it, so it sits on that line too
                target = dial if dial is not None else six
                dd = target - old
                mv.new = old + dd - (dd @ a6) * a6
                if mv.carry is not None:
                    cc = dial - six
                    mv.carry = cc - (cc @ a6) * a6
                times6, angles6, full = (None, None, None) if g is None else by_value(g, name)
                mv.fh6 = NeedleTurn(a6, t[1], mv.new, off, None if g is None else (times6, angles6), full)
                mv.axis, mv.base_angle, mv.base_axis = a6, t[1], a
                if g is not None:
                    mv.fh6.angle = max(abs(x) for x in angles6)
                    notes.append(f'{name}: turns as FH6\'s gauge clip turns it ({min(angles6):.0f} to '
                                 f'{max(angles6):.0f} deg' +
                                 (f', evenly from 0 to {full:g}' +
                                  (' by FH6\'s dial curve' if getattr(g, 'points', None) else ' (its length)')
                                  if full else f' over {times6[-1]:.2f} s') +
                                 f'; the base clip\'s {t[1]:.0f}), about FH6\'s axis, {off:.1f} deg off the base '
                                 'car\'s')
                else:
                    notes.append(f'{name}: turns about its FH6 bone\'s axis, {off:.1f} deg off the base car\'s (its '
                                 'dial tilted otherwise), by the base clip\'s angle')
    return moves, notes


# ---------------------------------------------------------------------------------------------- models

def move_meshes(data, bone_moves):
    """(blobs, whether any vertex moved) of a model with the vertices of each mesh on a bone in bone_moves ({bone
    index: 4x4 row-vector M}) moved p @ M in its bone's frame (M a pure translation here), and its box with it.
    FH6's models keep parts on different bones in one vertex buffer (both doors; the needles beside the dash), so
    each mesh's own vertices move. None if one vertex is used by meshes that would move differently, or positions
    aren't float3. Meshes that are never drawn (LOD flags 0: a model the importer hid) are passed over: the base
    car's folding roof and bonnet struts share vertices across bones, and where they'd go matters to nothing."""
    blobs = fm.read_bundle(data)[1]
    if not any(x['tag'] == 'IndB' for x in blobs):
        # no meshes, so nothing to move (as bone_points() passes such a model over): Forza Motorsport's
        # DOD_SRT4ACR_05 and PON_TransAm_73 have one on the car's skeleton (2026-12-07)
        return blobs, False
    verbs, streams = fm._mesh_streams(blobs)
    meshes = [x for x in blobs if x['tag'] == 'Mesh']
    rows = {}   # (vertex buffer, byte offset, stride) -> {row: move key}
    keys = {}
    for mesh, bone, flags, elems in streams:
        if not flags:
            continue
        mv = bone_moves.get(bone)
        key = None if mv is None else tuple(np.round(mv[3, :3], 7))
        keys[key] = mv
        for name, fmt, vid, stride, off, used in elems:
            if name != 'POSITION':
                continue
            if fmt != 6 and mv is not None:
                return None
            have = rows.setdefault((vid, off, stride), {})
            for r in used.tolist():
                if have.setdefault(r, key) != key:
                    return None
    changed = False
    for (vid, off, stride), have in rows.items():
        moving = {}
        for r, key in have.items():
            if key is not None:
                moving.setdefault(key, []).append(r)
        if not moving:
            continue
        vb = verbs[vid]
        n = struct.unpack_from('<I', vb['data'], 0)[0]
        arr = np.frombuffer(vb['data'], np.uint8, offset=16, count=n * stride).reshape(n, stride).copy()
        for key, rs in moving.items():
            mv, rs = keys[key], np.array(rs)
            p = arr[rs, off:off + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
            arr[rs, off:off + 12] = (p @ mv[:3, :3] + mv[3, :3]).astype('<f4').view(np.uint8).reshape(-1, 12)
            changed = True
        vb['data'] = vb['data'][:16] + arr.tobytes() + vb['data'][16 + n * stride:]
    for m in meshes:
        mv = bone_moves.get(struct.unpack_from('<h', m['data'], 2)[0])
        box = fm.meta(m, 'BBox')
        if mv is not None and box is not None:
            b = np.frombuffer(box, '<f4').reshape(2, 3).astype(np.float64)
            c = np.array([[b[(k >> i) & 1][i] for i in range(3)] for k in range(8)]) @ mv[:3, :3] + mv[3, :3]
            fm.set_meta(m, 'BBox', np.concatenate([c.min(0), c.max(0)]).astype('<f4').tobytes())
    return blobs, changed


def set_skel(blobs, new_locals):
    """The model's Skel blob with each bone's local matrix made new_locals' (where it differs)."""
    sk = next((b for b in blobs if b['tag'] == 'Skel'), None)
    if sk is None:
        return False
    d = bytearray(sk['data'])
    n = struct.unpack_from('<H', d, 0)[0]
    if n != len(new_locals):
        return False
    p = 2
    for i in range(n):
        ln = struct.unpack_from('<I', d, p)[0]
        p += 4 + ln + 6
        old = np.array(struct.unpack_from('<16f', d, p), np.float64)
        new = new_locals[i].reshape(-1)
        if not np.allclose(old, new, atol=1e-7):
            struct.pack_into('<16f', d, p, *new)
        p += 64
    sk['data'] = bytes(d)
    return True


# ---------------------------------------------------------------------------------------------- swing direction

NEEDLES = ('speed', 'tach', 'fuel', 'boost', 'temp', 'oil', 'water', 'volt', 'gauge')
# bones that follow a part (struts, aim and constraint helpers, blades' small trims): on FH2's own cars the test
# calls 12 of these the wrong way and every door, hood, trunk, pop-up lamp and wiper right; they turn with a
# mirrored part below which they sit
HELPERS = ('strut', 'aim', 'constrain', 'piston', 'blade')


DIAL_REACH = 0.02  # m: a needle bone this near a dial face's centre (and no other needle as near) is that dial's
DIAL_SIZE = 0.03   # m: a dial face at least this wide (a needle's own mesh can show a whole small picture)


def dial_centres(models):
    """The car-space centres of the dial faces in these models (bytes): meshes of FH2's gauge face material
    (int_gauges) that show one whole picture laid flat (TEXCOORD0 over 0..1 both ways, affine within 5 mm), whose
    picture's centre is the dial's. FH2's F12 '13's tach face is one, its boneTach 0.5 mm from that centre; most of
    FH2's own faces show part of a shared picture and give none."""
    import fh6_ao
    out = []
    for data in models:
        faces = {fm.blob_id(x) for x in fm.read_bundle(data)[1]
                 if x['tag'] == 'MatI' and 'int_gauges' in (fm.material_path(x) or '').lower()}
        for m in fh6_ao.mesh_geometry(data, coord=0) if faces else ():
            uv = m['uv']
            if m['mat'] not in faces or uv is None or len(uv) < 4 or uv.min() < -0.02 or uv.max() > 1.02 or \
                    (uv.max(0) - uv.min(0)).min() < 0.96:
                continue
            x = np.c_[uv, np.ones(len(uv))]
            a = np.linalg.lstsq(x, m['pos'], rcond=None)[0]
            if np.abs(x @ a - m['pos']).max() <= 0.005 and min(np.linalg.norm(a[0]), np.linalg.norm(a[1])) >= DIAL_SIZE:
                out.append(np.array([0.5, 0.5, 1.0]) @ a)
    return out


def dial_targets(bones, dials):
    """{needle bone: its dial's centre} for the needle bones of `bones` ({name: car-space place}) with a dial
    centre within DIAL_REACH that no other needle bone has as its nearest (a face with two needles has no one
    centre). FH6's F12tdf kept the F12's boneTach while its cluster sits 1.4 cm lower: the needle turned above the
    dial's middle."""
    near = {}
    for name, at in bones.items():
        low = name.lower()
        if not dials or not low.startswith('bone') or not any(w in low for w in NEEDLES):
            continue
        k = int(np.argmin([np.linalg.norm(c - at) for c in dials]))
        if np.linalg.norm(dials[k] - at) < DIAL_REACH:
            near.setdefault(k, []).append(name)
    return {v[0]: dials[k] for k, v in near.items() if len(v) == 1}


def bone_points(models, bone, g):
    """The car-space rest points of every mesh on bone index `bone` in these models (bytes)."""
    pts = []
    for data in models:
        blobs = fm.read_bundle(data)[1]
        if not any(x['tag'] == 'IndB' for x in blobs):
            continue   # no meshes: a skeleton.modelbin (the pack's own is among its models with --skeleton fh6)
        verbs, streams = fm._mesh_streams(blobs)
        for mesh, b, flags, elems in streams:
            if b != bone:
                continue
            for name, fmt, vid, stride, off, rows in elems:
                if name == 'POSITION' and fmt == 6:
                    raw = np.frombuffer(verbs[vid]['data'], np.uint8, offset=16).reshape(-1, stride)
                    p = raw[rows, off:off + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
                    pts.append(p @ g[bone][:3, :3] + g[bone][3, :3])
    return np.concatenate(pts) if pts else None


def turned(points, pivot, axis, degrees):
    a = axis / np.linalg.norm(axis)
    t = math.radians(degrees)
    v = points - pivot
    return pivot + v * math.cos(t) + np.cross(a, v) * math.sin(t) + np.outer(v @ a, a) * (1 - math.cos(t))


def swing_check(mv, points):
    """True if FH6's part opens the other way about its pivot than the base car's clip turns it: a door should swing
    away from the car's middle, anything else (hood, trunk, pop-up lamp, wiper, window) up. Turned by the clip's
    widest angle both ways from rest; the other way wins only by more than 2 cm. Needles keep the base car's."""
    if mv.whole or mv.axis is None or points is None or len(points) < 3 or \
            any(w in mv.bone.lower() for w in NEEDLES + HELPERS):
        return False
    c = points.mean(0)
    door = 'door' in mv.bone.lower()

    def score(sign):
        e = turned(c[None], mv.new, mv.axis, sign * mv.angle)[0]
        return abs(e[0]) - abs(c[0]) if door else e[1] - c[1]
    return score(-1) > score(1) + 0.02 and score(-1) > 0


def borrowed_float_curve(base_zip):
    """A DaK32fC32f orientation curve (a gr2.Variant) from the base car's clips, whose type a mirrored track's keys
    are written in (FH2's own clips have 1,878 such tracks: the game reads them)."""
    for n in sorted(base_zip.namelist(), key=lambda n: ('drivers' not in n.lower(), n)):
        if not n.lower().endswith('.gr2') or '_skeleton' in n.lower():
            continue
        try:
            f = gr2.GR2(base_zip.read(n))
            for a in f.root().get('Animations') or []:
                for tg in a['TrackGroups']:
                    for tr in tg['TransformTracks']:
                        v = tr['OrientationCurve']['CurveData']
                        if v.type and v.type[0].name == 'CurveDataHeader_DaK32fC32f':
                            return v
        except (ValueError, KeyError, IndexError, struct.error):
            continue
    return None


def mirror_tracks(root, bones, borrowed, rest):
    """Each track of these bones in the clip turned the other way about its rest orientation (rest: {bone: q},
    skeleton.gr2's): every orientation control q made q0 . conj(q0^-1 . q) (linear in q, so exact on a B-spline's
    controls), written as float knots and controls (DaK32fC32f, its type the borrowed curve's). How many changed."""
    import copy
    from granny import curves
    done = 0
    for a in root['Animations']:
        for tg in a['TrackGroups']:
            for tr in tg['TransformTracks']:
                if tr['Name'] not in bones:
                    continue
                c = curves.decode(tr['OrientationCurve']['CurveData'], quat=True)
                if c.identity or c.constant:
                    continue
                if tr['Name'] not in rest:
                    continue
                q0 = skel.qnorm(tuple(rest[tr['Name']]))
                q0i = skel.qconj(q0)
                ctrl = []
                for q in c.controls:
                    d = skel.qmul(q0i, tuple(q))
                    ctrl.extend(skel.qmul(q0, skel.qconj(d)))
                obj = copy.deepcopy(borrowed.obj)
                obj['CurveDataHeader_DaK32fC32f']['Degree'] = c.degree
                obj['Knots'] = [float(k) for k in c.knots]
                obj['Controls'] = [float(x) for x in ctrl]
                tr['OrientationCurve']['CurveData'] = gr2.Variant(borrowed.type, obj, borrowed.type_ref, borrowed.src)
                done += 1
    return done


def _delta(q, q0):
    """A turn from rest q0 in the parent frame (q . conj(q0)), w >= 0, as an array."""
    d = skel.qmul(skel.qnorm(tuple(q)), skel.qconj(q0))
    return np.array(d if d[3] >= 0 else tuple(-x for x in d))


def _twist(d, a):
    """The signed angle (radians) of turn d about unit axis a."""
    return 2 * math.atan2(float(d[:3] @ a), float(d[3]))


def _twists(qs, q0, a):
    """The signed turns (radians) of orientations qs from rest q0 about unit axis a, followed continuously: each turn
    taken in the half of the quaternion sphere nearest the last one and unwrapped, so a needle's sweep past 180 deg
    (the Panda's speedo 176, its controls beyond) doesn't jump by a full turn as _twist() of _delta() does."""
    out, last = [], None
    for q in qs:
        d = np.array(skel.qmul(skel.qnorm(tuple(q)), skel.qconj(q0)))
        if last is not None and float(d @ last) < 0:
            d = -d
        elif last is None and d[3] < 0:
            d = -d
        last = d
        out.append(2 * math.atan2(float(d[:3] @ a), float(d[3])))
    return list(np.unwrap(out))


def base_turn(curve, q0):
    """(axis in the parent frame, 65 sample times, the signed turn about it at each, radians) of a base clip's
    orientation curve from rest q0: the axis that of its widest sampled turn; None if it doesn't turn."""
    t0, t1 = (curve.knots[0], curve.knots[-1]) if curve.knots else (0.0, 1.0)
    times = [t0 + (t1 - t0) * i / 64 for i in range(65)]
    ds = [_delta(curve.sample(t), q0) for t in times]
    big = max(ds, key=lambda d: float(d[:3] @ d[:3]))
    if float(np.linalg.norm(big[:3])) < 1e-6:
        return None
    a = big[:3] / np.linalg.norm(big[:3])
    return a, times, _twists([curve.sample(t) for t in times], q0, a)


def drive_tracks(root, moves, rest, parent_q, borrowed):
    """Each track in the clip of a bone with FH6's motion (moves: {bone: Move with .fh6}) turned as FH6 turns the
    part, with the base clip's timing: each orientation control q, the base clip's turn from rest q0 (q . conj(q0),
    in the parent frame) by theta about its own axis, made FH6's turn about FH6's axis (into the parent frame: its
    rest world orientation parent_q) by FH6's angle x theta / the clip's widest sampled theta, then q0. On a
    B-spline the first and last controls are its ends, so a clip whose widest turn is at an end ends exactly at FH6's
    angle. Written as float knots and controls (DaK32fC32f, its type the borrowed curve's), as mirror_tracks().
    {bone: (the base clip's widest turn, how far its controls stray off its own axis), degrees}."""
    import copy
    from granny import curves
    done = {}
    for a in root['Animations']:
        for tg in a['TrackGroups']:
            for tr in tg['TransformTracks']:
                mv = moves.get(tr['Name'])
                if mv is None or tr['Name'] not in rest:
                    continue
                c = curves.decode(tr['OrientationCurve']['CurveData'], quat=True)
                if c.identity or c.constant:
                    continue
                q0 = skel.qnorm(tuple(rest[tr['Name']]))
                if isinstance(mv.fh6, NeedleTurn) and mv.fh6.timing:
                    # FH6's gauge clip as it is: its keys (every NEEDLE_STEP-th, linear) about FH6's axis in the
                    # parent frame, and its length
                    times, angles = mv.fh6.timing
                    a6 = np.array(skel.qrot(skel.qconj(parent_q.get(tr['Name'], (0.0, 0.0, 0.0, 1.0))),
                                            tuple(float(x) for x in mv.fh6.axis)))
                    a6 /= np.linalg.norm(a6)
                    keep = sorted(set(range(0, len(times), NEEDLE_STEP)) | {len(times) - 1})
                    ctrl = []
                    for i in keep:
                        h = math.radians(angles[i]) / 2
                        ctrl.extend(skel.qmul((*(a6 * math.sin(h)), math.cos(h)), q0))
                    obj = copy.deepcopy(borrowed.obj)
                    obj['CurveDataHeader_DaK32fC32f']['Degree'] = 1
                    obj['Knots'] = [float(times[i]) for i in keep]
                    obj['Controls'] = [float(x) for x in ctrl]
                    tr['OrientationCurve']['CurveData'] = gr2.Variant(borrowed.type, obj, borrowed.type_ref, borrowed.src)
                    a['Duration'] = float(times[-1])
                    done[tr['Name']] = (mv.base_angle or 0.0, 0.0)
                    continue
                if isinstance(mv.fh6, WiperStretch):
                    bt = base_turn(c, q0)
                    if bt is None:
                        continue
                    a2, _, sampled = bt
                    top = max(sampled, key=abs)
                    if abs(top) < 1e-4:
                        continue
                    k = math.radians(mv.fh6.angle) / abs(top)
                    thetas = _twists(c.controls, q0, a2)
                    ctrl = []
                    for q, th in zip(c.controls, thetas):
                        # the base turn's swing off its axis kept (signed w >= 0: it's small, and the controls
                        # stay on one side), its turn about it stretched
                        tw = (*(a2 * math.sin(th / 2)), math.cos(th / 2))
                        sw = skel.qmul(skel.qmul(skel.qnorm(tuple(q)), skel.qconj(q0)), skel.qconj(tw))
                        if sw[3] < 0:
                            sw = tuple(-x for x in sw)
                        t2 = (*(a2 * math.sin(k * th / 2)), math.cos(k * th / 2))
                        ctrl.extend(skel.qmul(skel.qmul(sw, t2), q0))
                    obj = copy.deepcopy(borrowed.obj)
                    obj['CurveDataHeader_DaK32fC32f']['Degree'] = c.degree
                    obj['Knots'] = [float(x) for x in c.knots]
                    obj['Controls'] = [float(x) for x in ctrl]
                    tr['OrientationCurve']['CurveData'] = gr2.Variant(borrowed.type, obj, borrowed.type_ref, borrowed.src)
                    done[tr['Name']] = (math.degrees(abs(top)), 0.0)
                    continue
                a6 = np.array(skel.qrot(skel.qconj(parent_q.get(tr['Name'], (0.0, 0.0, 0.0, 1.0))),
                                        tuple(float(x) for x in mv.fh6.axis)))
                a6 /= np.linalg.norm(a6)
                bt = base_turn(c, q0)
                if bt is None:
                    continue
                a2, _, sampled = bt
                top = max(sampled, key=abs)
                if abs(top) < 1e-4:
                    continue
                deltas = [_delta(q, q0) for q in c.controls]
                thetas = _twists(c.controls, q0, a2)
                needle = isinstance(mv.fh6, NeedleTurn)
                if needle:
                    # a needle turns as far as the base clip turns it, not turn_of()'s widest (the shortest way
                    # round, so at most 180: the F1's tach sweeps 270, the Metro's speedo 246; scaled to that, the
                    # T.50's needle read two thirds of the way): its turn about its own axis made one about FH6's,
                    # signed as it
                    if float(a6 @ a2) < 0:
                        a6 = -a6
                    mv.fh6.angle = math.degrees(abs(top))
                off = 0.0
                for d, th in zip(deltas, thetas):
                    tw = (*(a2 * math.sin(th / 2)), math.cos(th / 2))
                    sw = skel.qmul(tuple(d), skel.qconj(tw))
                    off = max(off, math.degrees(2 * math.acos(min(1.0, abs(sw[3])))))
                ctrl = []
                for th in thetas:
                    ang = th if needle else math.radians(mv.fh6.angle) * th / top
                    r = (*(a6 * math.sin(ang / 2)), math.cos(ang / 2))
                    ctrl.extend(skel.qmul(r, q0))
                obj = copy.deepcopy(borrowed.obj)
                obj['CurveDataHeader_DaK32fC32f']['Degree'] = c.degree
                obj['Knots'] = [float(k) for k in c.knots]
                obj['Controls'] = [float(x) for x in ctrl]
                tr['OrientationCurve']['CurveData'] = gr2.Variant(borrowed.type, obj, borrowed.type_ref, borrowed.src)
                done[tr['Name']] = (math.degrees(abs(top)), off)
    return done


NEEDLE_STEP = 3  # FH6's gauge clips (30 a second) kept every third key: a straight sweep, within 0.05 deg

# How a gauge's value becomes its needle's place. FH2: the car's state machine (.gsf) has a parameters node `gauges`
# (fuel 0-1, speed in mph, tach in 1,000 rpm; each with a MinValue and MaxValue), and for each gauge a TimeSelect that
# shows the clip (its Pose input: an animation source, slot `tachometer`...) at the time its Time input gives, as a
# share of the clip (TimeIsUnitRelative 1). That input is a linear equation of the parameter (A x value + B: the 2015
# M2's tachometer 1/7, its speedometer 1/160, always 1 / MaxValue) or a linear remap (points x, y in 65,535ths: the
# value's share of the parameter's range, the share of the clip; a straight line from 0, 0 through them to 1, 1). FH6:
# MojoConfig.xml's GaugeNormaliser, value to share of the clip in as many points as the dial needs. On the cars both
# games have the two put the needle at the same angle (107 dials of 45 cars: median 0.0 deg apart, 89 within 5;
# 2026-12-15). So a clip's length says nothing by itself, and a pack with FH6's clip under the base car's state
# machine read by the base car's dial: the M2 Competition's tachometer (FH6's clip to 9, the 2015 M2's 1/7) showed
# 6.4 at 5,200 rpm.
GAUGE_SLOTS = (('tach', 'tachometer', 0.3), ('speed', 'speedometer', 30.0))   # in a bone's name: its clip, value a second


def gauge_slot(name):
    """(the animation slot of the gauge clip that turns needle bone `name`, the value FH6's clip of it covers a
    second where the car has no GaugeNormaliser for it), or (None, None): a gauge left as it is."""
    low = name.lower()
    return next(((slot, rate) for word, slot, rate in GAUGE_SLOTS if word in low), (None, None))


def by_value(g, name):
    """(times, angles, full scale) of FH6's gauge clip g (fh6_mojo.GaugeTurn) for needle bone `name`, laid out evenly
    in the gauge's value: at share s of the clip, the angle FH6 shows at value s x full scale (through its
    GaugeNormaliser, g.points), full scale the curve's last value. Without a curve the clip as it is, its full scale
    by its length (FH6's clips are that long: 300 rpm, 30 mph a second). (g's times and angles, None) for a gauge
    other than GAUGE_SLOTS'."""
    slot, rate = gauge_slot(name)
    times, angles = list(g.times), list(g.angles)
    if slot is None or len(times) < 2 or times[-1] <= 0:
        return times, angles, None
    pts = getattr(g, 'points', None) or []
    if len(pts) < 2 or pts[-1][0] <= 0:
        return times, angles, float(times[-1] * rate)
    full = float(pts[-1][0])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    n = len(times) - 1
    out = [float(np.interp(float(np.interp(full * k / n, xs, ys)) * times[-1], times, angles)) for k in range(n + 1)]
    return times, out, full


def gauge_rules(gsf):
    """(the .gsf's file, its tree, [(slot, the TimeSelect node, its Time input's node, the parameter it comes from
    or None)]) for every gauge TimeSelect of a state machine: one a clip of GAUGE_SLOTS is shown by."""
    f = gr2.GR2(gsf)
    root = f.root()
    slots = {slot for _, slot, _ in GAUGE_SLOTS}

    def obj(v):
        return v.obj if isinstance(v, gr2.Variant) else v

    def kind(n):
        return next((k[11:] for k in n if k.startswith('ContextUID_')), '')
    sels, seen, stack = [], set(), [root]
    while stack:
        v = obj(stack.pop())
        if isinstance(v, dict):
            if id(v) in seen:
                continue
            seen.add(id(v))
            if 'timeselectToken' in v and 'nodeToken' in v:
                sels.append(v)
            stack.extend(v.values())
        elif isinstance(v, list):
            stack.extend(v)
    out = []
    for s in sels:
        ins = {e['EdgeName']: e for e in s['nodeToken']['InputEdges']}
        pose = obj(ins['Pose']['OtherNode']) if 'Pose' in ins else None
        slot = obj(pose['anim_sourceToken']['AnimationSlot']) if pose and 'anim_sourceToken' in pose else None
        slot = slot['Name'].lower() if slot and isinstance(slot.get('Name'), str) else None
        if slot not in slots or 'Time' not in ins:
            continue
        first = node = obj(ins['Time']['OtherNode'])
        edge, p = ins['Time']['OtherNodeEdge'], None
        for _ in range(16):   # out through the blend graphs and state machines it sits in, to the parameters node
            if node is None:
                break
            if kind(node) == 'parameters':
                ps = node['parametersToken']['Parameters']
                p = ps[edge] if 0 <= edge < len(ps) else None
                break
            inns = node['nodeToken']['InputEdges']
            e = inns[edge] if kind(node) in ('blend_graph', 'state_machine') and 0 <= edge < len(inns) else \
                inns[0] if node is first and inns else None
            if e is None:
                break
            node, edge = obj(e['OtherNode']), e['OtherNodeEdge']
        out.append((slot, s, first, p))
    return f, root, out


def gauge_scales(gsf, full):
    """(the .gsf with each gauge of `full` ({animation slot: the value its clip's end shows}) showing its clip evenly
    from 0 to that value, notes, the slots that couldn't be set). The parameter's MaxValue becomes the value; a linear
    equation 1 / value x the parameter; a linear remap's points a straight line (as many as it had). A gauge wired
    otherwise (no parameter found, one not from 0, a time in seconds, another node) is left and named. The values are
    written where they are in the file, which is otherwise the base car's byte for byte (then its CRC); a file with
    compressed sections is written anew instead (gr2write). Read back either way."""
    f, root, rules = gauge_rules(gsf)
    notes, unset, want, sets, first_max = {}, set(), [], [], {}

    def put(o, member, fmt, value):
        o[member] = value
        sets.append((o, member, fmt, value))
    for slot, s, first, p in rules:
        if slot not in full:
            continue
        v = float(full[slot])
        eq = first.get('linear_equationToken') if first else None
        rm = first.get('linear_remapToken') if first else None
        why = 'no parameter found' if p is None else 'its parameter doesn\'t start at 0' if abs(p['MinValue']) > 1e-6 \
            else 'its time is in seconds' if not s['timeselectToken']['TimeIsUnitRelative'] \
            else 'neither a linear equation nor a remap' if eq is None and rm is None else None
        if why:
            unset.add(slot)
            notes[f'{slot}: full scale NOT set ({why})'] = 1
            continue
        was = first_max.setdefault(id(p), p['MaxValue'])  # a gauge drawn twice shares its parameter
        if eq is not None:
            put(eq, 'AValue', '<f', 1.0 / v)
            put(eq, 'BValue', '<f', 0.0)
        else:
            n = len(rm['RemapPoints'])
            for i, q in enumerate(rm['RemapPoints']):
                put(q, 'x', '<H', int(round(65535 * (i + 1) / (n + 1))))
                put(q, 'y', '<H', q['x'])
        put(p, 'MaxValue', '<f', v)
        put(p, 'DefaultValue', '<f', min(p['DefaultValue'], v))
        want.append((slot, v, eq is not None))
        notes[f'{slot} full scale {v:g}' + (f' (the base car\'s {was:g})' if abs(was - v) > 1e-6 else '') +
              ('' if eq is not None else ', its remap made a straight line')] = 1
    for slot in set(full) - {r[0] for r in rules}:
        unset.add(slot)
        notes[f'{slot}: full scale NOT set (the state machine shows no clip of that name)'] = 1
    unset -= {w[0] for w in want}
    if not want:
        return gsf, list(notes), sorted(unset)
    try:
        out = bytearray(gsf)
        for o, member, fmt, value in sets:
            struct.pack_into(fmt, out, f.file_offset(*f.offset_of(o, member)), value)
        struct.pack_into('<I', out, 0x28, zlib.crc32(bytes(out[0x68:])) & 0xFFFFFFFF)
        data = bytes(out)
        if not gr2.crc_ok(data):
            raise ValueError('the CRC isn\'t where it is in the files seen')
    except (ValueError, KeyError):
        data = gr2write.write(f, root)
    back = [(slot, first, p) for slot, _, first, p in gauge_rules(data)[2] if slot in full and p is not None]
    for slot, v, is_eq in want:
        mine = [(first, p) for s2, first, p in back if s2 == slot]
        ok = bool(mine) and all(
            abs(p['MaxValue'] - v) < 1e-4 * max(1.0, v) and
            (abs(first['linear_equationToken']['AValue'] * v - 1) < 1e-5 if 'linear_equationToken' in first else
             all(q['x'] == q['y'] for q in first['linear_remapToken']['RemapPoints']))
            for first, p in mine)
        if not gr2.crc_ok(data) or not ok:
            raise ValueError(f'the .gsf with {slot}\'s full scale {v:g} came out wrong')
    return data, list(notes), sorted(unset)


def drive_check(data, name, rest_q, parent_q, mv, base_curve):
    """(how far the written clip's turn of bone `name` at any of 65 times strays from FH6's angle x the base clip's
    progress there (its turn about its own axis over its widest), the widest turn it makes, how far its turn strays
    off FH6's axis), degrees; base_curve: the bone's orientation curve in the base clip (granny.curves.Curve)."""
    c = anim.Clip(data).tracks[name].rot
    q0 = skel.qnorm(tuple(rest_q))
    if isinstance(mv.fh6, NeedleTurn) and mv.fh6.timing:
        # against FH6's clip at every one of its keys
        times, angles = mv.fh6.timing
        a6 = np.array(skel.qrot(skel.qconj(parent_q), tuple(float(x) for x in mv.fh6.axis)))
        a6 /= np.linalg.norm(a6)
        written = _twists([c.sample(t) for t in times], q0, a6)
        worst = max(abs(math.degrees(w) - x) for w, x in zip(written, angles))
        most = max(abs(math.degrees(w)) for w in written)
        axis_off = 0.0
        for t, w in zip(times, written):
            d = _delta(c.sample(t), q0)
            tw = (*(a6 * math.sin(w / 2)), math.cos(w / 2))
            sw = skel.qmul(tuple(d), skel.qconj(tw))
            axis_off = max(axis_off, math.degrees(2 * math.acos(min(1.0, abs(sw[3])))))
        return worst, most, axis_off
    if isinstance(mv.fh6, WiperStretch):
        # the written turn about the base clip's axis against FH6's angle x its progress there, the widest, and how
        # far its swing off that axis strays from the base clip's
        a2, times, sampled = base_turn(base_curve, q0)
        top = max(sampled, key=abs)
        k = math.radians(mv.fh6.angle) / abs(top)
        written = _twists([c.sample(t) for t in times], q0, a2)
        worst, most, axis_off = 0.0, 0.0, 0.0
        for t, b, w in zip(times, sampled, written):
            worst = max(worst, abs(math.degrees(w - k * b)))
            most = max(most, abs(math.degrees(w)))
            sws = []
            for q, x in ((base_curve.sample(t), b), (c.sample(t), w)):
                tw = (*(a2 * math.sin(x / 2)), math.cos(x / 2))
                sws.append(np.array(skel.qmul(skel.qmul(skel.qnorm(tuple(q)), skel.qconj(q0)), skel.qconj(tw))))
            axis_off = max(axis_off, math.degrees(2 * math.acos(min(1.0, abs(float(sws[0] @ sws[1]))))))
        return worst, most, axis_off
    a6 = np.array(skel.qrot(skel.qconj(parent_q), tuple(float(x) for x in mv.fh6.axis)))
    a6 /= np.linalg.norm(a6)
    a2, times, sampled = base_turn(base_curve, q0)
    top = max(sampled, key=abs)
    needle = isinstance(mv.fh6, NeedleTurn)
    if needle and float(a6 @ a2) < 0:
        a6 = -a6
    worst, most, axis_off = 0.0, 0.0, 0.0
    written = _twists([c.sample(t) for t in times], q0, a6)
    for t, b, w in zip(times, sampled, written):
        d = _delta(c.sample(t), q0)
        ang = math.degrees(w)
        worst = max(worst, abs(ang - (math.degrees(b) if needle else mv.fh6.angle * b / top)))
        most = max(most, abs(ang))
        tw = (*(a6 * math.sin(math.radians(ang) / 2)), math.cos(math.radians(ang) / 2))
        sw = skel.qmul(tuple(d), skel.qconj(tw))
        axis_off = max(axis_off, math.degrees(2 * math.acos(min(1.0, abs(sw[3])))))
    return worst, most, axis_off


def drive_ok(worst, most, axis_off, angle):
    """A written turn close enough to FH6's: keys within 0.5 deg (1 % of the angle on wide ones: the blend of
    controls far apart isn't linear in angle) of FH6's x the base clip's progress, the widest within 0.1 (0.5 %),
    on FH6's axis within 0.5."""
    return worst <= max(0.5, 0.01 * angle) and abs(most - angle) <= max(0.1, 0.005 * angle) and axis_off <= 0.5


# ---------------------------------------------------------------------------------------------- applying

def apply(moves, base_zip, base, out_dir, log):
    """Writes into out_dir (the pack's model folder, laid out as the zip): the base car's skeleton.gr2 and
    skeleton.modelbin, its part clips that animate a moved bone, every model already there with its Skel and
    meshes moved, and the base car's own models with meshes on a bone whose place changed. Returns what failed."""
    if not moves:
        return []
    failed = []
    places = {name: mv.new for name, mv in moves.items()}

    # skeleton.modelbin (the carbin's): the moved bones' locals, and how far each bone's place changed
    sk_entry = modelbin_skeleton_entry(base_zip, base)
    _, _, b2 = modelbin_bones(base_zip.read(sk_entry))
    g_old = row_globals(b2)
    new_locals, g_new = with_places(b2, places)
    def carried(i):  # a carried bone's meshes (and those below it) go with it, by its carry
        while i >= 0:
            mv = moves.get(b2[i][0])
            if mv is not None and mv.carry is not None:
                return mv.carry
            i = b2[i][1]
        return None
    g_ref = [g if carried(i) is None else np.vstack([g[:3], np.r_[g[3, :3] + carried(i), g[3, 3]]])
             for i, g in enumerate(g_old)]
    changed = {i: g_ref[i] @ np.linalg.inv(g_new[i]) for i in range(len(b2))
               if not np.allclose(g_ref[i], g_new[i], atol=1e-7)}

    staged = []  # (path, bytes): written only when every model could be done, else nothing is

    def write(entry, data):
        staged.append((os.path.join(out_dir, *entry.replace('\\', '/').split('/')), data))

    # skeleton.gr2: rest positions relative to each bone's gr2 parent, and the inverse worlds of every bone moved
    gr_entry = gr2_skeleton_entry(base_zip, base)
    f = gr2.GR2(base_zip.read(gr_entry))
    root = f.root()
    gbones = root['Skeletons'][0]['Bones']
    gb = skel.bones_of(root['Skeletons'][0])
    w_old = skel.world_pose(gb)
    w_new, local_delta = {}, {}
    for bone in gbones:
        name, parent = bone['Name'], bone['ParentIndex']
        pw = w_new[gbones[parent]['Name']] if parent >= 0 else skel.Xform()
        loc = skel.Xform.from_granny(bone['Transform'])
        if name in places:
            rel = tuple(places[name][k] - pw.p[k] for k in range(3))
            newp = skel.qrot(skel.qconj(pw.q), rel)
            local_delta[name] = tuple(newp[k] - loc.p[k] for k in range(3))
            bone['Transform']['Position'] = [float(np.float32(x)) for x in newp]
            loc = skel.Xform(newp, loc.q)
        w = pw * loc if parent >= 0 else loc
        w_new[name] = w
        if max(abs(w.p[k] - w_old[name].p[k]) for k in range(3)) > 1e-7:
            m = np.eye(4)
            m[:3, :3] = np.array(skel.q2mat(w.q))
            m[:3, 3] = w.p
            bone['InverseWorldTransform'] = [float(np.float32(x)) for x in np.linalg.inv(m).T.reshape(-1)]
    missing = sorted(set(places) - set(local_delta))
    if missing:
        log(f'    moving parts: {", ".join(missing)} not in {base}\'s skeleton.gr2: left as they are')
        for name in missing:
            moves.pop(name)
    data = gr2write.write(f, root)
    check = skel.world_pose(skel.bones_of(gr2.GR2(data).root()['Skeletons'][0]))
    off = max((float(np.linalg.norm(np.array(check[n].p) - moves[n].new)) for n in moves), default=0.0)
    if off > 1e-4:
        return [f'moving parts: skeleton.gr2 came out {off * 100:.2f} cm off']
    write(gr_entry, data)

    # which of FH6's parts open the other way about their own pivot (a door hinged at its other end; wipers laid
    # out the other way round), from the pack's models as they are before anything moves
    ours_now = [open(f, 'rb').read() for f in glob.glob(os.path.join(out_dir, '**', '*.modelbin'), recursive=True)]
    at = {b[0]: i for i, b in enumerate(b2)}
    # a wiper swept along the base clip's path (WiperStretch) too: the path turned the other way first, then
    # stretched (the RX-7 '92's on the '97's: mirrored at 13:51, the stretch alone had them sweep off the glass)
    mirrored = {n for n, mv in moves.items()
                if (mv.fh6 is None or isinstance(mv.fh6, WiperStretch)) and n in at
                and swing_check(mv, bone_points(ours_now, at[n], g_old))}
    driven = {n: mv for n, mv in moves.items() if mv.fh6 is not None}
    gparent = {b['Name']: (gbones[b['ParentIndex']]['Name'] if b['ParentIndex'] >= 0 else None) for b in gbones}

    def under_mirrored(name):
        while name is not None:
            if name in mirrored or (name in moves and moves[name].reversed):
                return True
            name = gparent.get(name)
        return False
    borrowed = borrowed_float_curve(base_zip) if mirrored or driven else None
    if (mirrored or driven) and borrowed is None:
        log(f'    moving parts: no float curve in {base}\'s clips to write turned keys in: none turned the other way, '
            f'none turned as FH6\'s')
        mirrored = set()
        for n in driven:
            moves[n].fh6 = None
        driven = {}
    rest_q = {b['Name']: b['Transform']['Orientation'] for b in gbones}
    parent_q = {b['Name']: (w_new[gbones[b['ParentIndex']]['Name']].q if b['ParentIndex'] >= 0 else (0.0, 0.0, 0.0, 1.0))
                for b in gbones}
    drive_report = {}   # bone: [(clip, base deg, off its axis, keys off, largest, axis off)]
    slid = set()        # driven bones whose base clips slid them too: held still now

    # the part clips: each moved bone's position keys by its move in its parent's frame; mirrored bones' (and those
    # below them the same clip turns) rotation keys the other way
    for entry, clip in base_clips(base_zip).items():
        names = [n for n in moves if entry in moves[n].clips]
        if not names:
            continue
        cf = gr2.GR2(clip)
        croot = cf.root()
        for n in names:
            cliptools.translate_track(cf, croot, n, local_delta[n])
        flip = {tr['Name'] for a in croot['Animations'] for tg in a['TrackGroups'] for tr in tg['TransformTracks']
                if under_mirrored(tr['Name']) and (tr['Name'] not in driven or tr['Name'] in mirrored)}
        if flip:
            mirror_tracks(croot, flip, borrowed, rest_q)
        mine = {n: driven[n] for n in names if n in driven}
        # the base path a stretched wiper follows (and is checked against): its keys as turned above
        old_clip = (anim.Clip(gr2write.write(cf, croot)) if flip & set(mine) else anim.Clip(clip)) if mine else None
        for n in list(mine):  # FH6's motion is car-space: a bone whose parent this clip turns too can't take it
            p = gparent.get(n)
            while p is not None:
                tr = old_clip.tracks.get(p)
                if tr is not None and not ((tr.rot.identity or tr.rot.constant) and (tr.pos.identity or tr.pos.constant)):
                    log(f'    {n}: {p} above it moves in {entry} too: its base keys kept there')
                    mine.pop(n)
                    break
                p = gparent.get(p)
        before = {n: old_clip.tracks[n].rot for n in mine}
        for n in mine:  # FH6's turn about its hinge is the whole motion: a base clip's own slide would add to it
            p = old_clip.tracks[n].pos
            if not (p.identity or p.constant) and not isinstance(mine[n].fh6, WiperStretch):
                here = next(b['Transform']['Position'] for b in gbones if b['Name'] == n)
                for tr in cliptools._tracks(croot, n):
                    tr['PositionCurve']['CurveData'] = cliptools._const3_variant(cf, croot, [float(x) for x in here])
                slid.add(n)
        did = drive_tracks(croot, mine, rest_q, parent_q, borrowed) if mine else {}
        data = gr2write.write(cf, croot)
        for n, (base_deg, off) in did.items():
            worst, most, axis_off = drive_check(data, n, rest_q[n], parent_q[n], driven[n], before[n])
            if not drive_ok(worst, most, axis_off, driven[n].fh6.angle):
                return [f'moving parts: {n} in {entry} came out turning {most:.2f} deg ({axis_off:.2f} off FH6\'s '
                        f'axis, keys up to {worst:.2f} off) for FH6\'s {driven[n].fh6.angle:.2f}']
            drive_report.setdefault(n, []).append((entry, base_deg, off, worst, most, axis_off))
        write(entry, data)

    # skeleton.modelbin and every model: Skel locals; meshes on a bone whose place changed moved back in its frame
    blobs, _, _ = modelbin_bones(base_zip.read(sk_entry))
    set_skel(blobs, new_locals)
    write(sk_entry, fm.write_bundle(blobs))
    ours = {os.path.relpath(f, out_dir).replace('\\', '/').lower(): f
            for f in glob.glob(os.path.join(out_dir, '**', '*.modelbin'), recursive=True)}
    kept, moved_models = 0, 0
    names2 = [b[0] for b in b2]

    def on_it(data):
        """Whether a model carries the car's skeleton: only then are its meshes' bone numbers the skeleton's (not
        with a small skeleton of its own; nor the base car's own models once the skeleton is FH6's)."""
        sk = next((b for b in fm.read_bundle(data)[1] if b['tag'] == 'Skel'), None)
        return sk is not None and [b[0] for b in fm.read_skel(sk['data'])] == names2
    for entry in base_zip.namelist():
        rel = entry.replace('\\', '/').lower()
        if not rel.endswith('.modelbin') or rel == sk_entry.replace('\\', '/').lower():
            continue
        mine = rel in ours
        data = open(ours[rel], 'rb').read() if mine else base_zip.read(entry)
        if not on_it(data):
            continue
        r = move_meshes(data, changed)
        if r is None:
            failed.append(f'{rel} (a vertex used by parts on bones that move differently)')
            continue
        mblobs, did = r
        if not mine and not did:
            continue  # a base car's model with nothing on a moved bone: as it is
        set_skel(mblobs, new_locals)
        if mine:
            staged.append((ours[rel], fm.write_bundle(mblobs)))
        else:
            write(entry, fm.write_bundle(mblobs))
        moved_models += did
        kept += not mine
    for rel, path in ours.items():  # models of the pack's own (FH6's carbin's paths)
        if any(e.replace('\\', '/').lower() == rel for e in base_zip.namelist()):
            continue
        data = open(path, 'rb').read()
        if not on_it(data):
            continue
        r = move_meshes(data, changed)
        if r is None:
            failed.append(f'{rel} (a vertex used by parts on bones that move differently)')
            continue
        mblobs, did = r
        set_skel(mblobs, new_locals)
        staged.append((path, fm.write_bundle(mblobs)))
        moved_models += did
    if failed:
        log(f'    moving parts: nothing moved: {len(failed)} models can\'t keep their parts in place')
        return ['moving parts: ' + f for f in failed]
    # the state machine: each needle given FH6's clip evenly in its value reads by that clip's full scale
    full, scale_notes = {}, []
    for name, mv in moves.items():
        if isinstance(mv.fh6, NeedleTurn) and mv.fh6.timing and mv.fh6.full and name in drive_report and \
                gauge_slot(name)[0]:
            full[gauge_slot(name)[0]] = mv.fh6.full
    if full:
        entry = next((n for n in base_zip.namelist() if n.lower().endswith('.gsf')), None)
        try:
            if entry is None:
                raise ValueError('the base car has no state machine (.gsf)')
            mine = os.path.join(out_dir, *entry.replace('\\', '/').split('/'))
            data, scale_notes, unset = gauge_scales(open(mine, 'rb').read() if os.path.exists(mine)
                                                    else base_zip.read(entry), full)
            write(entry, data)
            failed += [f'moving parts: the {s} needle reads by the base car\'s dial (its full scale couldn\'t be set)'
                       for s in unset]
        except (ValueError, KeyError, IndexError, TypeError, struct.error) as e:
            failed.append(f'moving parts: the needles read by the base car\'s dial ({type(e).__name__}: {e})')
    for path, data in staged:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'wb').write(data)
    if scale_notes:
        log('    gauges, the state machine (.gsf): ' + '; '.join(scale_notes))
    for name, mv in sorted(moves.items()):
        if not mv.clips and name.lower().startswith('bonesteeringwheel'):  # Model.wheel_bones_move()'s
            log(f'    {name}: moved {np.round((mv.new - mv.old) * 100, 1)} cm with the driver (the driver clips pose it)')
            continue
        if isinstance(mv.fh6, NeedleTurn) and mv.fh6.timing and name in drive_report:
            rep = drive_report[name]
            times, angles = mv.fh6.timing
            log(f'    {name}: to FH6\'s pivot, {np.linalg.norm(mv.new - mv.old) * 100:.1f} cm across its axis; turns '
                f'{min(angles):.0f} to {max(angles):.0f} deg about FH6\'s axis' +
                (f', evenly from 0 to {mv.fh6.full:g},' if mv.fh6.full else f' over {times[-1]:.2f} s') +
                f' as FH6\'s gauge clip does ({mv.fh6.tilt:.1f} deg off the base clip\'s axis; the base clip '
                f'{mv.base_angle:.0f} deg; keys within {max(r[3] for r in rep):.2f} deg)')
            continue
        if isinstance(mv.fh6, NeedleTurn) and name in drive_report:
            rep = drive_report[name]
            log(f'    {name}: to FH6\'s pivot, {np.linalg.norm(mv.new - mv.old) * 100:.1f} cm across its axis; turns '
                f'{mv.fh6.angle:.0f} deg about its FH6 bone\'s axis, {mv.fh6.tilt:.1f} deg off the base clip\'s, with '
                f'its timing ({len(rep)} clip{"s" if len(rep) != 1 else ""}; keys within '
                f'{max(r[3] for r in rep):.2f} deg)')
            continue
        if isinstance(mv.fh6, WiperStretch) and name in drive_report:
            rep = drive_report[name]
            log(f'    {name}: to FH6\'s pivot, {np.linalg.norm(mv.new - mv.old) * 100:.1f} cm across its axis; sweeps '
                f'FH6\'s {mv.fh6.angle:.0f} deg along the base clip\'s path (its {mv.fh6.base:.0f}), with its timing '
                f'({len(rep)} clip{"s" if len(rep) != 1 else ""}; keys within {max(r[3] for r in rep):.2f} deg, its '
                f'swing off the axis within {max(r[5] for r in rep):.2f} of the base\'s)' +
                ('; the base path turned the other way first (FH6\'s wiper lies so about its pivot)'
                 if name in mirrored else ''))
            continue
        if mv.fh6 is not None and name in drive_report:
            rep = drive_report[name]
            h = (mv.fh6.hinge - mv.fh6.origin) * 1000
            log(f'    {name}: to FH6\'s hinge ({h[0]:+.0f}, {h[1]:+.0f}, {h[2]:+.0f} mm from FH6\'s bone), '
                f'{np.linalg.norm(mv.new - mv.old) * 100:.1f} cm across its axis; turns {mv.fh6.angle:.2f} deg about '
                f'FH6\'s axis as FH6\'s does (the base clip {max(r[1] for r in rep):.2f}), with the base clip\'s timing '
                f'({len(rep)} clip{"s" if len(rep) != 1 else ""}; keys within {max(r[3] for r in rep):.2f} deg of it, '
                f'the base\'s off its own axis by up to {max(r[2] for r in rep):.2f})' +
                ('; the base clip\'s slide taken out' if name in slid else '') +
                ('; FH6\'s opens it the other way about its hinge (what the base clip turns below it turned so too)'
                 if mv.reversed else ''))
            continue
        across = 'wholly' if mv.whole else f'across its {mv.angle:.0f} deg turn'
        log(f'    {name}: to FH6\'s pivot, {np.linalg.norm(mv.new - mv.old) * 100:.1f} cm {across} '
            f'({len(mv.clips)} clip{"s" if len(mv.clips) != 1 else ""})' +
            ('; turned the other way (FH6\'s opens so about it)' if name in mirrored else ''))
    log(f'    meshes kept in place on {moved_models} models ({kept} of them {base}\'s own)')
    return failed
