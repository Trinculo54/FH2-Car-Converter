"""anim.py: Granny animations -> per-bone curves -> local poses (uses gr2, curves, skel)."""
try:
    from . import curves, gr2, skel
except ImportError:
    import curves
    import gr2
    import skel


class Track:
    __slots__ = ('name', 'flags', 'rot', 'pos', 'ss')

    def __init__(self, tr):
        self.name = tr['Name']
        self.flags = tr['Flags']
        self.rot = curves.decode(tr['OrientationCurve']['CurveData'], quat=True)
        self.pos = curves.decode(tr['PositionCurve']['CurveData'])
        self.ss = curves.decode(tr['ScaleShearCurve']['CurveData'])

    def local(self, t):
        p = self.pos.sample(t) if not self.pos.identity else (0.0, 0.0, 0.0)
        q = self.rot.sample(t) if not self.rot.identity else (0.0, 0.0, 0.0, 1.0)
        return skel.Xform(p, q)

    def describe(self):
        def d(c):
            if c.identity:
                return 'identity'
            if c.constant:
                return '%s const %s' % (c.format, tuple(round(x, 4) for x in c.controls[0]))
            return '%s deg%d %d knots' % (c.format, c.degree, len(c.knots))
        return 'rot %s | pos %s | ss %s' % (d(self.rot), d(self.pos), d(self.ss))


class Clip:
    def __init__(self, data_or_gr2, index=0):
        f = data_or_gr2 if isinstance(data_or_gr2, gr2.GR2) else gr2.GR2(data_or_gr2)
        self.file = f
        self.root = f.root()
        a = self.root['Animations'][index]
        self.anim = a
        self.name = a['Name']
        self.duration = a['Duration']
        self.timestep = a['TimeStep']
        self.oversampling = a['Oversampling']
        self.groups = a['TrackGroups']
        self.tracks = {}
        for tg in self.groups:
            for tr in tg['TransformTracks']:
                self.tracks[tr['Name']] = Track(tr)

    def pose(self, t):
        return {n: tr.local(t) for n, tr in self.tracks.items()}

    def times(self, n=None):
        if n is None:
            n = max(2, int(round(self.duration / self.timestep)) + 1) if self.timestep else 2
        return [self.duration * i / (n - 1) for i in range(n)]
