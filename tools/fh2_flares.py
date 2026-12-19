"""
fh2_flares.py -- FH2's lamp glows laid along what a lamp lights.

FH2 draws the glow over a lit lamp (the soft blob and the flare around it) as sprites, one at each glow light of
Lights.bin. Its own cars give a round lamp one and anything else a row of small ones along the lit part: 743 stock
tail and brake lamps have four or more for one light, a median 7 to 10 of them 2.3 to 2.8 cm apart, in presets of
their own (a hundredth the size of a lone glow's). FH6's newer cars light their lamps by the lamp's own material and
bloom and keep one large glow at the lamp's middle (the Temerario: one inside each tail ring, three along its high
brake strip), which FH2 shows as a blob where the lamp doesn't shine (2026-12-15).

Here each tail or brake glow of a converted Lights.bin is compared with what the pack's lamp models light for it:
the meshes whose material turns on with that light (LightFunctionCarLightParam), weighed by the light map where it is
one of FH6's glow shapes (fh2_glow). A glow over a small, filled shape stays. One over a wide or hollow shape becomes
a row of FH2's small glows along it, as FH2's own lamps have them.
"""
import math
import re
import struct

import numpy as np

# a glow light's type (FH2's light controllers): the lamp light codes whose lit surface it stands over
TYPES = {0: (0, 69), 32: (32, 69), 69: (69, 0, 32)}
LIGHT_MAP_TILING = 0xb879d9f0
REACH = 0.30        # m: a lit point further than this from a glow light isn't its lamp's
DIM = 0.25          # of a glow shape's brightest: its darker parts aren't the lamp's shape
GRAIN = 5e-6        # m2 of lit surface for each sampled point (to SAMPLES a triangle)
SAMPLES = 2000
HOLLOW = 0.015      # m: no lit point this near the glow (across the way it faces): a ring, the glow in its hole
FILLED = 0.5        # of its ellipse: a shape with less lit is a ring, an L, a line that bends or scattered parts
LONG, THIN = 0.03, 0.015  # m (RMS): a shape longer than this and thinner than that across is a strip
SMALLEST = 0.025    # m (RMS): a ring smaller than this is under one glow anyway
ROW = 4             # glows of one light on one side of a lamp: FH6 gave it a row already
INNER = 0.5         # of the lit shape's face: an unlit glass part larger than this isn't a part inside the lamp
CELL = 0.004        # m: the squares that count a shape's lit surface
STEP = 0.009        # m: the row's glows: as many as bring the lit points this near one (RMS; 3 cm apart on a line)
GAP = 0.022         # m: and no nearer each other than this (FH2's own rows: a median 2.3 to 2.8 cm)
OUT = 0.008         # m: how far out from what is lit a row's glows stand (FH2's own rows: a median 0.8 cm)
MOST = 24           # glows for one light (FH2's own: 90 in 100 lamps have 24 or fewer)
# FH2's presets for a glow of a row: the commonest on its own lamps with four or more glows of the light
# (lamps/census_small.py, 2026-12-15), as LightPresets.bin entries
SMALL = {
    0: '6801000034000000020c0000803f000000000000000008040000003f09040000003f0c01010d04091b1e3d0e04cdcccc3d0f04dbf97e3f1004a69b443b110c0000803f00000000000000001204000020411304000000001404000020421504cdcccc3d16040000204217040000704218040000004019040000003f1a040000003f1b049a99993e1c04cdcccc3d1d0c0000803f00000000000000001e049a99193f1f049a99993f20040000000021040000000022040000803f230400008043240400000000250417b7d1382604b81e453f270400000000280c0000803f00000000000000002904713dca3e2a049a99193f2b040000803f2c040000803f2d04000010412e04b81e053f2f04cdcc4c3e3004713d4a3f310c0000803f00000000000000003204000000003304cdcccc3f34040000803f35040000c0403604000020413704bc74933c3804000000003904000020423a045c8fc23e3b04000000003c040000003f000000',
    32: '6801000034000000020c0000803f000000000000000008040000003f09040000003f0c01010d047f87a23a0e04cdcccc3d0f046666663f10049a99d93f110c0000803f000000000000000012046666c640130400000000140400008a421504cdcccc3d16040000204217040000704218040000004019040000003f1a040000003f1b04cdcc6c401c04cdcccc3d1d0c0000000000000000000000001e04cdcc4c3e1f043333933f20040000000021040000000022040000803f230417b7d138240400000000250417b7d138260400000000270400000000280c0000000000000000000000002904000000002a041f856b3e2b040000803f2c040000803f2d04000010412e04000000002f04cdcc4c3e3004713d4a3f310c0000803f00000000000000003204000000003304cdcccc3f34040000803f35040000c0403604000020413704bc74933c3804000000003904000020423a045c8fc23e3b04000000003c0400000040000000',
    69: '6801000034000000020c0000803f000000000000000008040000003f09040000003f0c01010d041b4c433b0e04cdcccc3d0f047b146e3f10049a99993f110c0000803f000000000000000012046666c640130400000000140400008a421504cdcccc3d16040000204217040000704218040000004019040000003f1a040000003f1b049a99b9401c04cdcccc3d1d0c0000000000000000000000001e04cdcc4c3e1f043333933f20040000000021040000000022040000803f230417b7d138240400000000250417b7d138260400000000270400000000280c0000000000000000000000002904000000002a041f856b3e2b040000803f2c040000803f2d04000010412e04000000002f04cdcc4c3e3004713d4a3f310c0000803f00000000000000003204000000003304cdcccc3f34040000803f35040000c0403604000020413704bc74933c3804000000003904000020423a045c8fc23e3b04000000003c0400000040000000',
}


def on():
    """Whether the build spreads lamp glows: FH2_FLARE_ROWS=1 or 0, else as the lamp glow step is (FH2_FH6_GLOW),
    whose glow shapes say what a lamp lights."""
    import os
    import fh2_glow
    v = os.environ.get('FH2_FLARE_ROWS', '').strip()
    return v == '1' if v in ('0', '1') else fh2_glow.enabled()


def spread_pack(model, lights, presets):
    """spread() for a build (fh6_car's Model): the lit points of the pack's outside models as they stand in its
    output folder, their light maps the build's own glow shapes (the plan's 'glow' pictures). Anything not as
    expected leaves the lights as they were, with a note."""
    import glob
    import os
    import fh2_glow
    made = {i['path'].lower(): i for i in model.p.get('patterns') or [] if isinstance(i, dict) and i.get('kind') == 'glow'}
    cache = {}

    def picture(path):
        item = made.get((path or '').lower())
        if item is None:
            return None
        if item['guid'] not in cache:
            cache[item['guid']] = fh2_glow.shape(model.cfg, item['pic'], item['mask'], tuple(item['ptile']),
                                                 tuple(item['mtile']), item['turn'])[0]
        return cache[item['guid']]
    try:
        surfaces, files, notes = {}, {}, []
        for f in sorted(glob.glob(os.path.join(model.out, '**', '*.modelbin'), recursive=True)):
            if '/exterior/' not in f.replace('\\', '/').lower():
                continue
            stem = os.path.basename(f)[:-len('.modelbin')].lower()
            got = lit_points(open(f, 'rb').read(), picture)
            if got:
                surfaces[stem], files[stem] = got, f
        if not surfaces:
            return lights, presets, []
        parts = {stem: glass_parts(open(f, 'rb').read()) for stem, f in files.items()}
        for stem, mid, name, t in inner_parts(lights, presets, surfaces, parts):
            data, said = light_part(model.mount, open(files[stem], 'rb').read(), mid, t)
            if said:
                open(files[stem], 'wb').write(data)
                surfaces[stem] = lit_points(data, picture)
                notes.append(f'{stem}: {name}, glass FH6 leaves dark with the lamp\'s glow inside it, is lit ({said})')
        lights, presets, rows = spread(lights, presets, surfaces)
        return lights, presets, notes + rows
    except Exception as e:  # noqa: BLE001 - a model or picture not as expected: the lamps keep FH6's glows
        return lights, presets, [f'left as they were ({type(e).__name__}: {e})']


def mati_read(mati):
    """{hash: value} of an FH2 MatI's parameters (fh6_model.mati_set() has the layout): numbers as a number or a
    tuple, a texture as its path."""
    import fh6_model as fm
    d = next(x for x in fm.read_bundle(mati)[1] if x['tag'] == 'MTPR')['data']
    fmts = {0: '<4f', 1: '<4f', 2: '<f', 3: '<i', 4: '<i', 11: '<2f'}
    out, p = {}, 1
    for _ in range(d[0]):
        if d[p:p + 2] != b'\x02\x00':
            break
        h, k = struct.unpack_from('<I', d, p + 2)[0], d[p + 6]
        p += 7
        if k == 6:
            n, p = fm._varint(d, p)
            out[h] = bytes(d[p:p + n]).decode('latin-1')
            p += n + 4
        elif k in fmts:
            v = struct.unpack_from(fmts[k], d, p)
            out[h] = v if len(v) > 1 else v[0]
            p += struct.calcsize(fmts[k])
        else:
            break
    return out


def lit_points(model, picture, rng=None):
    """[(light code, points (n, 3) car space, weights (n,))] for the meshes of an FH2 model (LOD0) whose material a
    tail or brake light turns on: points over each triangle, a GRAIN of surface each, weighing that surface times the
    light map there. picture(path) gives a light map's shape as an array (rows down, 0..1) or None for an even one."""
    import fh6_ao
    import fh6_model as fm
    rng = rng or np.random.default_rng(0)
    codes = {c for v in TYPES.values() for c in v}
    lit = {}
    for x in fm.read_bundle(model)[1]:
        if x['tag'] != 'MatI':
            continue
        try:
            v = mati_read(x['data'])
        except (StopIteration, struct.error, IndexError):
            continue
        code = v.get(fm.LIGHT2)
        if code not in codes or v.get(fm.EMISSIVE2, 1) == 0:
            continue
        tile = v.get(LIGHT_MAP_TILING)
        lit[fm.blob_id(x)] = (code, picture(v.get(fm.LIT_LENS_MAP)) if isinstance(v.get(fm.LIT_LENS_MAP), str) else None,
                              tile if isinstance(tile, tuple) and len(tile) == 2 else (1.0, 1.0))
    out = []
    for m in fh6_ao.mesh_geometry(model, coord=0) if lit else ():
        if m['mat'] not in lit:
            continue
        code, arr, tile = lit[m['mat']]
        if arr is not None and m['uv'] is None:
            continue
        f = m['faces']
        a, b, c = (m['pos'][f[:, k]] for k in range(3))
        area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
        n = np.clip(np.ceil(area / GRAIN), 1, SAMPLES).astype(int)
        tri = np.repeat(np.arange(len(f)), n)
        r1, r2 = np.sqrt(rng.random(len(tri))), rng.random(len(tri))
        w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
        pts = a[tri] * w0[:, None] + b[tri] * w1[:, None] + c[tri] * w2[:, None]
        wt = (area / n)[tri]
        if arr is not None:
            ua, ub, uc = (m['uv'][f[:, k]] for k in range(3))
            uv = ua[tri] * w0[:, None] + ub[tri] * w1[:, None] + uc[tri] * w2[:, None]
            h, w = arr.shape[:2]
            col = np.floor((uv[:, 0] * tile[0] % 1.0) * w).astype(int) % w
            row = np.floor((uv[:, 1] * tile[1] % 1.0) * h).astype(int) % h
            level = arr[row, col]
            keep = level >= DIM * max(float(arr.max()), 1e-9)
            pts, wt = pts[keep], (wt * level)[keep]
        if len(pts):
            out.append((code, pts, wt))
    return out


def glass_parts(model):
    """[(the MatI's Id, its name, its meshes' vertices (n, 3) in car space)] for the glass MatIs of an FH2 model
    (LOD0) that no light turns on."""
    import fh6_ao
    import fh6_model as fm
    glass = {}
    for x in fm.read_bundle(model)[1]:
        if x['tag'] != 'MatI':
            continue
        leaf = (fm.material_path(x) or '').replace('\\', '/').split('/')[-1].lower()
        if not (leaf.startswith('gls') or 'glass' in leaf):
            continue
        try:
            v = mati_read(x['data'])
        except (StopIteration, struct.error, IndexError):
            continue
        if v.get(fm.LIGHT2) in (None, fm.NO_LIGHT) or v.get(fm.EMISSIVE2, 1) == 0:
            glass[fm.blob_id(x)] = ((fm.meta(x, 'Name') or b'').rstrip(b'\0').decode('latin-1'), [])
    for m in fh6_ao.mesh_geometry(model, coord=0) if glass else ():
        if m['mat'] in glass:
            glass[m['mat']][1].append(m['pos'])
    return [(i, name, np.concatenate(pos)) for i, (name, pos) in sorted(glass.items()) if pos]


def inner_parts(lights, presets, surfaces, parts):
    """[(model, MatI Id, MatI name, light type)]: the unlit glass parts FH6's glow lights. FH6 shows a lamp part that
    its material leaves dark by the glow that stands in it (the Temerario's tail lamps: a ring of glowing glass and,
    across its middle, a glass blade with no glow of its own and the lamp's one glow inside it). Such a part is glass
    no light turns on, with a tail or brake glow inside its box that stands where nothing is lit, and it lies within
    what that glow's lamp does light, at most INNER of its face (a lamp's cover is as large as the lamp). Every
    vertex of the MatI has to be one such glow's, so glass used elsewhere in the model as well is left."""
    import fh6_lights as fl
    lf, pf = fl.parse_lights(lights), fl.parse_presets(presets)
    own, stems = owners(lf, pf, surfaces)
    out = []
    for stem in sorted(parts):
        for mid, name, pos in parts[stem]:
            claimed, types = np.zeros(len(pos), bool), set()
            for i, (pts, wt) in sorted(own.items()):
                l = lf.lights[i]
                if stems[l.attach] != stem:
                    continue
                at, face = np.array(l.pos0[:3]), _facing(l.rot0)
                face = face / max(np.linalg.norm(face), 1e-9)
                m = measure(pts, wt, at, face)
                near = np.linalg.norm(pos - at, axis=1) <= REACH
                if not m['hollow'] or m['s1'] <= SMALLEST or near.sum() < 3:
                    continue
                q = pos[near]
                if not ((at >= q.min(0) - 0.005) & (at <= q.max(0) + 0.005)).all():
                    continue
                u = np.cross(face, [0.0, 1.0, 0.0])
                u = u / max(np.linalg.norm(u), 1e-9)
                flat = lambda p: np.stack([p @ u, p @ np.cross(face, u)], 1)  # noqa: E731
                a, b = flat(q), flat(pts)
                size = lambda f: float(np.prod(f.max(0) - f.min(0)))  # noqa: E731
                if (a.min(0) >= b.min(0) - 0.01).all() and (a.max(0) <= b.max(0) + 0.01).all() and \
                        size(a) <= INNER * size(b):
                    claimed |= near
                    types.add(l.type)
            if claimed.all() and len(types) == 1:
                out.append((stem, mid, name, types.pop()))
    return out


def light_part(mount, data, mid, t):
    """(an FH2 model's bytes with its MatI `mid` lit by the light of glow type `t`, what was done): evenly, FH6's
    tail red, as bright as the model's brightest MatI of that light (else FH2's usual). A MatI whose shader can't
    glow leaves the model as it was."""
    import fh2_glow
    import fh6_model as fm
    blobs = fm.read_bundle(data)[1]
    bright = [v[fm.BRIGHT2] for v in (mati_read(x['data']) for x in blobs if x['tag'] == 'MatI')
              if v.get(fm.LIGHT2) in TYPES[t] and v.get(fm.EMISSIVE2, 1) != 0 and isinstance(v.get(fm.BRIGHT2), float)]
    level = max(bright) if bright else fh2_glow.USUAL.get(t, fh2_glow.USUAL_OTHER)[0]
    x = next(b for b in blobs if b['tag'] == 'MatI' and fm.blob_id(b) == mid)
    new, said = fm.glow_set(mount, x['data'], ('glass', 'white', (1.0, 1.0), level, t, fm.TAIL_RED[:3]), t, fm.TAIL_RED)
    if not said or new == x['data']:
        return data, ''
    x['data'] = new
    return fm.write_bundle(blobs), f'light {t}, brightness {level:.3g}, FH6\'s tail red'


def _family(stem):
    """(a model's part, its variant): taillightchmsl_a_kit -> (taillightchmsl, _a_kit)."""
    m = re.match(r'^(.*?)(_[a-z](?:_.*)?)$', stem)
    return (m.group(1), m.group(2)) if m else (stem, '')


def _facing(q):
    x, y, z, w = q
    return np.array([2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)])


def _rows(pts, wt, face, rng):
    """The places of the fewest glows (to MOST) that bring the weighed points within STEP of one (RMS) and stand no
    nearer each other than GAP: k-means from the points furthest apart, across the way the glow faces (a lamp lit at
    two depths is one shape), each glow then as far out as the outer of its points."""
    if len(pts) > 3000:
        pick = rng.choice(len(pts), 3000, replace=False, p=wt / wt.sum())
        pts, wt = pts[pick], np.full(3000, wt.sum() / 3000)
    along = pts @ face
    flat = pts - np.outer(along, face)
    best = None
    for k in range(1, MOST + 1):
        mid = (flat * wt[:, None]).sum(0) / wt.sum()
        cen = [flat[int(np.argmin(np.linalg.norm(flat - mid, axis=1)))]]
        d = np.linalg.norm(flat - cen[0], axis=1)
        for _ in range(k - 1):
            cen.append(flat[int(np.argmax(d))])
            d = np.minimum(d, np.linalg.norm(flat - cen[-1], axis=1))
        cen = np.array(cen)
        for _ in range(30):
            own = np.stack([np.linalg.norm(flat - c, axis=1) for c in cen], 1).argmin(1)
            new = np.array([(flat[own == j] * wt[own == j, None]).sum(0) / wt[own == j].sum() if (own == j).any()
                            else cen[j] for j in range(k)])
            if np.allclose(new, cen, atol=1e-5):
                break
            cen = new
        own = np.stack([np.linalg.norm(flat - c, axis=1) for c in cen], 1).argmin(1)
        rms = math.sqrt(float((wt * ((flat - cen[own]) ** 2).sum(1)).sum() / wt.sum()))
        used = np.unique(own)
        cen = np.array([cen[j] + face * float(np.quantile(along[own == j], 0.9)) for j in used])
        if best is not None and len(cen) > 1:
            d = np.linalg.norm(cen[:, None] - cen[None], axis=2) + np.eye(len(cen)) * 9
            if float(np.median(d.min(1))) < GAP:
                break
        best = cen
        if rms <= STEP:
            break
    return best


def measure(pts, wt, at, face):
    """What a glow at `at`, facing `face`, stands over: dict of s1, s2 (m: the lit points' RMS spread along their
    longest way and across it), fill (the lit surface as a share of an ellipse of that spread: 1 a filled round or
    square shape, less a ring, an L or scattered parts), hollow (no lit point within HOLLOW of the glow, across its
    facing), depth (m the glow stands out from the lit points beside it, None if none are)."""
    mid = (pts * wt[:, None]).sum(0) / wt.sum()
    c = pts - mid
    val, vec = np.linalg.eigh((c * wt[:, None]).T @ c / wt.sum())
    s1, s2 = math.sqrt(max(val[2], 0.0)), math.sqrt(max(val[1], 0.0))
    flat = np.floor(c @ vec[:, [2, 1]] / CELL).astype(np.int64)
    area = len(np.unique(flat, axis=0)) * CELL * CELL
    off = pts - at
    along = off @ face
    across = np.linalg.norm(off - np.outer(along, face), axis=1)
    beside = across <= 0.01
    return dict(s1=s1, s2=s2, fill=area / max(4 * math.pi * s1 * s2, area, 1e-12), hollow=float(across.min()) > HOLLOW,
                depth=float(-np.median(along[beside])) if beside.any() else None, mid=mid)


def owners(lf, pf, surfaces):
    """({light index: (points, weights)}, the models' names): for each tail or brake glow of a Lights.bin the lit
    points it stands over. A glow takes the lit points of its own model and of the other lamps' (FH6 hangs both
    sides' glows on the left lamp's model), not of another variant of its own part (its glows are at the same
    places); among those glows of its type each point is its nearest's, none further than REACH."""
    import fh6_lights as fl
    stems = [a.path.replace('\\', '/').split('/')[-1].lower().rsplit('.modelbin', 1)[0] for a in lf.attachments]
    fams = {}
    for s in sorted(surfaces):
        fams.setdefault(_family(s)[0], []).append(s)
    glows = [i for i, l in enumerate(lf.lights) if l.type in TYPES and l.preset < len(pf.entries)
             and fl.preset_kind(pf.entries[l.preset]) == 'G']
    out = {}
    for t in sorted({lf.lights[i].type for i in glows}):
        mine = [i for i in glows if lf.lights[i].type == t]
        for stem in sorted({stems[lf.lights[i].attach] for i in mine}):
            fam, var = _family(stem)
            use = ([stem] if stem in surfaces else []) + [o + var if o + var in ms else ms[0]
                                                         for o, ms in fams.items() if o != fam]
            got = [(p, w) for m in use for code, p, w in surfaces.get(m, ()) if code in TYPES[t]]
            if not got:
                continue
            pts, wt = np.concatenate([g[0] for g in got]), np.concatenate([g[1] for g in got])
            rivals = [i for i in mine if stems[lf.lights[i].attach] == stem or
                      _family(stems[lf.lights[i].attach])[0] != fam]
            at = np.array([lf.lights[i].pos0[:3] for i in rivals])
            d = np.stack([np.linalg.norm(pts - q, axis=1) for q in at], 1)
            near, ok = d.argmin(1), d.min(1) <= REACH
            for j, i in enumerate(rivals):
                if stems[lf.lights[i].attach] == stem:
                    sel = ok & (near == j)
                    if sel.sum() >= 8 and wt[sel].sum() > 0:
                        out[i] = (pts[sel], wt[sel])
    return out, stems


def wants_row(m):
    """Whether a glow over a shape of these measures (measure()) should be a row of small glows."""
    return (m['hollow'] and m['s1'] > SMALLEST) or (m['s1'] > LONG and (m['fill'] < FILLED or m['s2'] < THIN))


def spread(lights, presets, surfaces):
    """(Lights.bin, LightPresets.bin, notes) with each tail or brake glow that stands over a hollow, sparse or long
    thin lit shape made a row of FH2's small glows along it, and with it the other glows of its type on its model
    (a lamp's glows are of one kind). A lamp that has ROW or more glows of the type on the side has its
    row from FH6 and is left. surfaces: {a pack model's file name without .modelbin, lower case:
    lit_points() of it}. The first of a row keeps the glow's place in the list, the rest follow at its end; LOD
    overrides of a glow made a row are dropped (they'd put one of the row back in the middle)."""
    import fh6_lights as fl
    lf, pf = fl.parse_lights(lights), fl.parse_presets(presets)
    rng = np.random.default_rng(0)
    own, stems = owners(lf, pf, surfaces)
    seen = {i: measure(p, w, np.array(lf.lights[i].pos0[:3]), _facing(lf.lights[i].rot0)) for i, (p, w) in own.items()}
    lamp = lambda l: (l.attach, l.type, fl._side(l.pos0[0]))  # noqa: E731
    count = {}
    for l in lf.lights:
        if l.type in TYPES and l.preset < len(pf.entries) and fl.preset_kind(pf.entries[l.preset]) == 'G':
            count[lamp(l)] = count.get(lamp(l), 0) + 1
    lamps = {lamp(lf.lights[i])[:2] for i, m in seen.items() if wants_row(m) and count[lamp(lf.lights[i])] < ROW}
    index = {fl.build_entry(e): i for i, e in enumerate(pf.entries)}
    notes, rowed = [], set()
    for i in sorted(own):
        l = lf.lights[i]
        if lamp(l)[:2] not in lamps or count[lamp(l)] >= ROW:
            continue
        pts, wt = own[i]
        m, at, face = seen[i], np.array(l.pos0[:3]), _facing(l.rot0)
        row = _rows(pts, wt, face / max(np.linalg.norm(face), 1e-9), rng)
        if row is None or len(row) < 2:
            continue
        # as far out from what is lit as FH2's own rows stand
        row = row + face * OUT
        row = row[np.lexsort((row[:, 1], row[:, 0]))]
        fields = fl._recolour(fl._fields_of(bytes.fromhex(SMALL[l.type])), fl.preset_colour(pf.entries[l.preset]))
        enc = fl.build_entry(fields)
        if enc not in index:
            index[enc] = len(pf.entries)
            pf.entries.append(fields)
        shift = np.array(l.pos1[:3]) - at
        for k, p in enumerate(row):
            new = fl.Light(index[enc], l.type, l.sub, l.attach, (*map(float, p), l.pos0[3]), l.rot0,
                           (*map(float, p + shift), l.pos1[3]), l.rot1)
            if k == 0:
                lf.lights[i] = new
            else:
                lf.lights.append(new)
        rowed.add(i)
        why = ('as the lamp\'s others' if not wants_row(m) else 'a ring or hollow shape' if m['hollow'] else
               'a sparse shape' if m['fill'] < FILLED else 'a long thin shape')
        notes.append(f'{stems[l.attach]} light {l.type} at x {at[0]:+.2f}: {len(row)} small glows over '
                     f'{float(np.linalg.norm(row.max(0) - row.min(0))) * 100:.0f} cm ({why}: lit {m["s1"] * 100:.1f} by '
                     f'{m["s2"] * 100:.1f} cm from its middle, {m["fill"] * 100:.0f} in 100 filled)')
    if not rowed:
        return lights, presets, []
    lf.lod_overrides = [o for o in lf.lod_overrides if o.light not in rowed]
    return fl.build_lights(lf), fl.build_presets(pf), notes
