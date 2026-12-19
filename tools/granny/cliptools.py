"""cliptools.py: edits on Granny clip trees that keep every curve exact.

translate_track(f, root, bone, delta): add a constant translation to a bone's position curve in every animation of
the tree. Exact for any B-spline (the basis sums to 1), so it is done on the stored controls / offsets:
  D3Constant32f, DaConstant32f, DaK32fC32f: the float controls;  D3K8uC8u, D3K16uC16u, D3I1K8uC8u, D3I1K16uC16u:
  ControlOffsets (control = q * scale + offset);  DaIdentity: replaced by a D3Constant32f (type borrowed from the
  file). Curve objects shared with other tracks are copied first.
"""
import copy

try:
    from . import gr2
except ImportError:
    import gr2


def _tracks(root, bone):
    seen = set()
    for a in root['Animations']:
        for tg in a['TrackGroups']:
            if id(tg) in seen:
                continue
            seen.add(id(tg))
            for tr in tg['TransformTracks']:
                if tr['Name'] == bone:
                    yield tr


def _const3_variant(f, root, value):
    """A D3Constant32f variant with the given controls, its type borrowed from any track in the file."""
    for a in root['Animations']:
        for tg in a['TrackGroups']:
            for tr in tg['TransformTracks']:
                v = tr['PositionCurve']['CurveData']
                if v.type and v.type[0].name == 'CurveDataHeader_D3Constant32f':
                    obj = {'CurveDataHeader_D3Constant32f': {'Format': 4, 'Degree': 0}, 'Padding': 0,
                           'Controls': list(value)}
                    return gr2.Variant(v.type, obj, v.type_ref, v.src)
    # no track of the file has one (the F12's part clips: every position curve an identity or keyed): a type of its own,
    # as fh6_skeleton's new clips have theirs
    try:
        from . import gr2write
    except ImportError:
        import gr2write
    P, M = gr2write.PType, gr2write.PMember
    pt = P([M(gr2.INLINE, 'CurveDataHeader_D3Constant32f', P([M(gr2.UINT8, 'Format'), M(gr2.UINT8, 'Degree')])),
            M(gr2.INT16, 'Padding'), M(gr2.REAL32, 'Controls', width=3)])
    return gr2.Variant(pt.members, {'CurveDataHeader_D3Constant32f': {'Format': 4, 'Degree': 0}, 'Padding': 0,
                                    'Controls': [float(x) for x in value]}, None, None, pt)


def translate_track(f, root, bone, delta):
    users = {}
    for a in root['Animations']:
        for tg in a['TrackGroups']:
            for tr in tg['TransformTracks']:
                for c in ('OrientationCurve', 'PositionCurve', 'ScaleShearCurve'):
                    o = tr[c]['CurveData'].obj
                    if o is not None:
                        users[id(o)] = users.get(id(o), 0) + 1
    done = 0
    for tr in _tracks(root, bone):
        v = tr['PositionCurve']['CurveData']
        name = v.type[0].name.replace('CurveDataHeader_', '') if v.type else 'none'
        if name in ('DaIdentity', 'none'):
            tr['PositionCurve']['CurveData'] = _const3_variant(f, root, delta)
            done += 1
            continue
        if users.get(id(v.obj), 0) > 1:
            v = gr2.Variant(v.type, copy.deepcopy(v.obj), v.type_ref, v.src)
            tr['PositionCurve']['CurveData'] = v
        o = v.obj
        if name in ('D3Constant32f', 'DaConstant32f'):
            o['Controls'] = [c + delta[i % 3] for i, c in enumerate(o['Controls'])]
        elif name == 'DaK32fC32f':
            o['Controls'] = [c + delta[i % 3] for i, c in enumerate(o['Controls'])]
        elif name in ('D3K8uC8u', 'D3K16uC16u', 'D3I1K8uC8u', 'D3I1K16uC16u'):
            o['ControlOffsets'] = [c + delta[i] for i, c in enumerate(o['ControlOffsets'])]
        else:
            raise ValueError('%s: position curve %s not handled' % (bone, name))
        done += 1
    return done
