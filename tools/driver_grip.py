"""The driver's fingers closed on FH6's steering wheel rim as near as the base car's hold its own.

FH2 poses its drivers by the base car's own clips (the car zip's scene/Drivers/default/*.gr2), the fingers too: each
of the clips' four joints of each finger turned by keys. fh6_car puts FH6's rim through the driver's fists where the
base car's rim goes (grip_fit()), but the fists are shaped for the base car's rim: on a thinner one they hold air
(the Panda's rim is 2.4 cm thick, the Metro 6R4's 3.7: the fingers didn't grip it, 2026-12-11).

Here each of the four fingers of each hand curls on about its own joints' axes (from the rest pose to the idle clip's,
the way they curl), led from the knuckle, until it is as near FH6's rim's surface as the base car's finger is to its
own rim's, and every clip's finger keys get that turn where the hand is on the wheel (fading out as it leaves it: a gear
change, the handbrake, the cinematics). The thumb is left as it is. The driver skeleton is the game's own
(media/drivers, the same hand in all seven of its drivers)."""
import copy
import math
import os
import zipfile

import numpy as np

FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')
SHARE = (0.55, 0.3, 0.15)      # how a finger's extra turn is shared over its joints 1, 2 and 3: led from the
                               # knuckle, so the finger comes down onto the rim (turned evenly, its tip met the rim first)
MOST = 60.0                    # degrees: the most a finger is turned on
ON, OFF = 0.05, 0.10           # m: a hand's knuckles this near the rim hold it; this far, they've left it
RATE = 30.0                    # keys a second written


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def qnorm(q):
    n = math.sqrt(sum(x * x for x in q)) or 1.0
    return tuple(x / n for x in q)


def qrot(q, v):
    u = np.array(q[:3])
    w = q[3]
    v = np.asarray(v, float)
    return v + 2 * w * np.cross(u, v) + 2 * np.cross(u, np.cross(u, v))


def axis_turn(a, deg):
    h = math.radians(deg) / 2
    return (a[0] * math.sin(h), a[1] * math.sin(h), a[2] * math.sin(h), math.cos(h))


def skeleton(mount):
    """[(name, parent index, rest position, rest orientation)] of FH2's driver."""
    from granny import gr2
    folder = os.path.join(mount, 'media', 'drivers')
    for n in ('default.zip', 'unsuited.zip', 'suited.zip'):
        p = os.path.join(folder, n)
        if os.path.isfile(p):
            with zipfile.ZipFile(p) as z:
                if 'driver.gr2' in z.namelist():
                    bones = gr2.GR2(z.read('driver.gr2')).root()['Skeletons'][0]['Bones']
                    return [(b['Name'], b['ParentIndex'], tuple(b['Transform']['Position']),
                             qnorm(tuple(b['Transform']['Orientation']))) for b in bones]
    return None


class Pose:
    """A clip's local and world transforms of the driver's bones at a time, the local ones changeable."""

    def __init__(self, bones, clip, t):
        self.bones = bones
        self.local = {}
        for name, _, p, q in bones:
            tr = clip.tracks.get(name)
            self.local[name] = (np.array(tr.pos.sample(t) if tr is not None else p, float),
                                qnorm(tuple(tr.rot.sample(t))) if tr is not None else q)
        self.world()

    def world(self):
        self.w = {}
        for name, parent, _, _ in self.bones:
            p, q = self.local[name]
            if parent < 0:
                self.w[name] = (p, q)
            else:
                pp, pq = self.w[self.bones[parent][0]]
                self.w[name] = (pp + qrot(pq, p), qmul(pq, q))

    def at(self, name):
        return self.w[name][0]


def flex_axes(bones, pose):
    """{joint: its curl axis in its parent's frame}: the turn from the rest pose to the idle clip's, which curls the
    fingers; a joint the clip hardly turns takes its finger's second joint's axis."""
    rest = {b[0]: b[3] for b in bones}
    out = {}
    for side in ('Left', 'Right'):
        for f in FINGERS:
            own = {}
            for k in (1, 2, 3):
                n = f'{side}Hand{f}{k}'
                d = qmul(pose.local[n][1], qconj(rest[n]))
                if d[3] < 0:
                    d = tuple(-x for x in d)
                s = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
                own[k] = (np.array(d[:3]) / s, math.degrees(2 * math.atan2(s, d[3]))) if s > 1e-6 else (None, 0.0)
            ref = own[2][0] if own[2][0] is not None and own[2][1] > 5 else next(
                (a for a, ang in own.values() if a is not None and ang > 5), None)
            for k in (1, 2, 3):
                a, ang = own[k]
                out[f'{side}Hand{f}{k}'] = a if a is not None and ang > 5 else ref
    return out


def curl(pose, axes, side, finger, deg):
    for k, share in zip((1, 2, 3), SHARE):
        n = f'{side}Hand{finger}{k}'
        a = axes.get(n)
        if a is None:
            continue
        p, q = pose.local[n]
        pose.local[n] = (p, qnorm(qmul(axis_turn(a, deg * share), q)))
    pose.world()


def joint_gaps(tree, pose, side, finger):
    """How far a finger's joints 2 to 4 are from the rim (tree: points over its surface, fh6_model.steering_surface())."""
    return [float(tree.query(pose.at(f'{side}Hand{finger}{k}'))[0]) for k in (2, 3, 4)]


def base_gaps(bones, idle, surface):
    """{(side, finger): (mean, least) distance of its joints 2 to 4 from the rim}, for the four fingers of each hand in
    an idle clip (its bytes) against a wheel's surface points: what the base car's hands hold its own rim at."""
    from scipy.spatial import cKDTree
    from granny import anim
    tree = cKDTree(surface)
    pose = Pose(bones, anim.Clip(idle), 0.0)
    out = {}
    for side in ('Left', 'Right'):
        for f in FINGERS[1:]:
            d = joint_gaps(tree, pose, side, f)
            out[(side, f)] = (float(np.mean(d)), min(d))
    return out


def fit(bones, idle, rim, want):
    """{(side, finger): extra degrees} closing each of the four fingers of each hand until its joints 2 to 4 are on
    average as near the rim (rim: car-space points over its surface) as `want` (base_gaps(): the base car's on its own
    rim), and no joint nearer it than the nearest of the base car's or its own already is; a finger already as near is
    left. Also {(side, finger): (distance before, after, wanted)} and the joints' curl axes."""
    from scipy.spatial import cKDTree
    from granny import anim
    tree = cKDTree(rim)
    pose = Pose(bones, anim.Clip(idle), 0.0)
    axes = flex_axes(bones, pose)
    turns, gaps = {}, {}
    for (side, f), (target, base_least) in want.items():
        if axes.get(f'{side}Hand{f}2') is None:
            continue
        d0 = joint_gaps(tree, pose, side, f)
        before = float(np.mean(d0))
        if before <= target + 0.001:
            continue
        floor = min(base_least, min(d0)) - 0.001
        best, after = 0.0, before
        for deg in np.arange(1.0, MOST + 1.0):
            trial = copy.copy(pose)
            trial.local = dict(pose.local)
            curl(trial, axes, side, f, float(deg))
            d = joint_gaps(tree, trial, side, f)
            if min(d) < floor:
                break
            best, after = float(deg), float(np.mean(d))
            if after <= target:
                break
        if best:
            turns[(side, f)] = best
            gaps[(side, f)] = (before, after, target)
    return turns, gaps, axes


def regrip(data, bones, turns, axes, rim_new, borrowed):
    """A driver clip's bytes with its finger keys turned by `turns` where the hand is on the rim; (bytes, how many
    tracks written, the most of the time a hand held the wheel)."""
    from scipy.spatial import cKDTree
    from granny import anim, gr2, gr2write
    tree = cKDTree(rim_new)
    clip = anim.Clip(data)
    f = gr2.GR2(data)
    root = f.root()
    a = root['Animations'][0]
    dur = float(a['Duration'])
    times = [min(dur, k / RATE) for k in range(int(math.ceil(dur * RATE)) + 1)]
    weight = {}
    for side in ('Left', 'Right'):
        w = []
        for t in times:
            p = Pose(bones, clip, t)
            d = float(tree.query(p.at(f'{side}HandMiddle1'))[0])
            w.append(min(1.0, max(0.0, (OFF - d) / (OFF - ON))))
        weight[side] = w
    written = 0
    tracks = {tr['Name']: tr for tg in a['TrackGroups'] for tr in tg['TransformTracks']}
    for (side, finger), deg in turns.items():
        if abs(deg) < 0.5 or not any(weight[side]):
            continue
        for k, share in zip((1, 2, 3), SHARE):
            n = f'{side}Hand{finger}{k}'
            tr, ax = tracks.get(n), axes.get(n)
            if tr is None or ax is None or n not in clip.tracks:
                continue
            ctrl = []
            for t, w in zip(times, weight[side]):
                q = qnorm(tuple(clip.tracks[n].rot.sample(t)))
                q = qnorm(qmul(axis_turn(ax, deg * share * w), q))
                if ctrl and sum(x * y for x, y in zip(ctrl[-4:], q)) < 0:
                    q = tuple(-x for x in q)
                ctrl.extend(q)
            obj = copy.deepcopy(borrowed.obj)
            obj['CurveDataHeader_DaK32fC32f']['Degree'] = 1
            obj['Knots'] = [float(t) for t in times]
            obj['Controls'] = [float(x) for x in ctrl]
            tr['OrientationCurve']['CurveData'] = gr2.Variant(borrowed.type, obj, borrowed.type_ref, borrowed.src)
            written += 1
    held = max(sum(1 for x in weight[s] if x > 0.5) / len(times) for s in weight)
    return (gr2write.write(f, root) if written else data), written, held

