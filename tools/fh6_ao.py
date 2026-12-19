"""fh6_ao.py: an FH6 car's AO maps shaded as FH2's are (docs/fh2-cars.md 4.6).

FH2's AO maps hold how much of the sky each point of the car sees past the ground and the rest of the car: a hood is
near white, a door about half, a bumper's underside dark, and the maps of panels that meet agree where they meet
(the stock S15: fenders 14 | body 13 at their seam). FH6's hold only close-range detail (panel gaps, recesses): its
body panels are 250 of 255 all over, its engine bay 188, and its own renderer shades the rest as it draws. Read as
they are by FH2 a car is flat white; levelled map by map to the base car's maps, each panel came out one flat grey
of its own, with a step at every seam (the S15 pack: door 148 | body 90).

So the large-scale term is made from the car's shape, the way FH2's own maps follow it:
  - the car as it leaves the Autoshow (its exterior models, no wheels) is voxelised: a shell, FINE m (voxel());
  - from each of a mesh's vertices, and from points added until none is further than SPACING m from the next
    (dense()), RAYS cosine-weighted rays (the same set everywhere) start START m out, so only what's further
    than that shades; a ray heading down ends on the ground, the others are marched through the voxels: the share
    that get out is the point's visibility, averaged with its neighbours' over the mesh and then with the vertices
    within NEAR m that face the same way (near_mean()). The rays are cast on the
    graphics card where there is one (fh6_ao_gpu.py), which gives the same counts as numpy's march, sooner;
  - TONE turns visibility into FH2's level. Measured on stock FH2 cars' painted panels (calibrate()): their own
    maps follow the computed visibility almost linearly (20 cars, 527,000 points: correlation 0.82, over 0.9 on
    several; a door, at 0.5, is 144), and never go black;
  - the levels are painted into the map through the models' AO coordinates, FINER times finer than its texels and
    averaged down (shade_image()), and FH6's own map multiplies them: its detail, on FH2's shading.
A part that isn't on the car as it stands (an upgrade's bumper) is shaded on the car with it fitted in place of the
part of its kind.

Not every FH6 map is that kind. Its newest cars' (BC7: the occlusion beside a bent normal) are, and times the car's
shape they land on the stock FH2 car where FH2 has it (the Atom's and the 33 Stradale's panels within 11 of 255,
median). But about 130 cars made between the two (the G65, the '12 Raptor, the Cobra Daytona, the Vulcan AMR Pro)
keep single-channel maps (BC4) that hold the whole shading, as FH2's do, on a linear scale: darker than FH2's
picture of the same panel and seldom white on open paint (the G65's roof 229, a Vulcan's 194). Shaded by the car's
shape as well they were shaded twice: the G65's body drew at 60 of 255 where the stock car's draws at 149, its doors
at 52 for 156. The two kinds tell themselves apart on the car's sides: a map of the detail alone is as light there as
on open paint (0.95 of it and over, 14 cars' BC4 maps), one of the whole shading 0.75 to 0.90 of it (16 cars).
whole_shading() decides that for a car's single-channel maps together, and whole_image() puts such a map on FH2's
scale: its level over the car's open-paint level, to the power WHOLE_POWER. The power is a middle one: FH6's
re-bakes don't all stand to FH2's pictures alike. 0.7 puts the G65's, the Raptor's and the Cobra Daytona's body,
wings, doors and bonnet within 15 of the stock car's (median), but the 22B's bumpers, doors, sills and wing 35 to 51
over; at 1 the 22B is within 24 and the other three up to 35 under. At 0.8 body, wings, bonnet and boot are within
19 on all four (the 22B's bumpers, doors, sills and wing 26 to 42 over, the G65's front bumper 26), where shaded
twice they were 25 to 89 under.

  shell = Shell({stem: [meshes]})               the car as it stands (mesh_geometry() of each model)
  shade_image(shell, readers, (w, h))           the large-scale term for one map, 0..1, 1 where nothing reads it
  map_points(shell, readers, image)             FH6's level and FH2's large-scale level at the map's painted vertices
  whole_shading([points])                       whether a car's single-channel maps hold the whole shading already
  whole_image(raw, open level)                  such a map on FH2's scale
  open_level(points)                            one map's level on open paint
  python -I fh6_ao.py calibrate [N] [Mount]     TONE from N stock cars, and how well the visibility follows their maps
"""
import glob
import os
import re
import struct
import sys
import zipfile

import numpy as np

RES = 0.025     # m: the voxels' size
RAYS = 64       # per point
START = 0.06    # m: where a ray starts counting (nearer than this is the map's own detail)
NEAR = 0.04     # m: a vertex's visibility is averaged with the vertices this near facing the same way (near_mean())
# Since 2026-12-15 (FH2_AO_DENSE=0 is the way before, kept until this is seen in game): a car's panels are shaded
# at points no further apart than
# SPACING (dense()), through voxels of FINE. FH6's panels are sparse where they are flat (a BMW M2's door has a
# column of vertices every 8 cm), so the level was worked out there alone and drawn straight between: a mirror's
# shade a smear, and each vertex's own error (the voxels step, and it has no neighbour within NEAR to share it
# with) a patch as wide as its triangles. Against a reference (0.625 cm voxels, 1,024 rays) the M2's painted panels
# were off by 6.1 of 255 on average and 47 at the worst 1 %; 3.6 and 34 at points 2.5 cm apart; 1.7 and 13 with the
# finer voxels as well. More rays (256) and a wider mean (6 cm) added nothing.
SPACING = 0.025  # m
FINE = 0.0125    # m
# TONE through voxels of FINE: a little more gets out between finer voxels, so the same panels read 0 to 4 of 255
# lower at a visibility (calibrate() both ways on the same 19 stock cars, 504,271 points; they follow the cars' own
# maps as well either way, 0.80). TONE less that difference, so a car's level stays where it was.
# A map is also painted FINER times finer than its texels and averaged down (shade_image()):
# raster() fills each piece of a triangle, up to 4 texels across, with one level, and draws its outline over its
# neighbours, which on FH2's small maps (a BMW M2's sill is 128 x 64, its rear bumper 256 x 128) is squares and
# stair-steps a texel's filtering can't hide. No finer than MOST_FINE texels a side.
FINER = 4
MOST_FINE = 4096
TONE_FINE = [62, 62, 62, 62, 70, 81, 93, 105, 111, 124, 143, 153, 168, 177, 193, 203, 218, 231, 242, 252, 255]
# FH2's AO level (0..255) on an open painted surface at computed visibility 0, 0.05, ... 1 (calibrate())
TONE = [62, 62, 62, 62, 72, 84, 95, 107, 114, 127, 144, 155, 170, 178, 196, 207, 220, 233, 244, 253, 255]
# an FH6 single-channel map that holds the whole shading (whole_shading()): on the car's sides (FH2's large-scale
# level SIDES there) its level is under WHOLE_SIDES of its level on open paint (OPEN and over), and that is under
# WHOLE_OPEN; with too few side points to tell, an open-paint level under WHOLE_CAPPED says so alone
OPEN, SIDES = 235, 190
WHOLE_SIDES = 0.925
WHOLE_OPEN = 248
WHOLE_CAPPED = 236
WHOLE_POWER = 0.8  # FH2's level over 253 is such a map's level over its open-paint level, to this power

# A cabin's maps (fh6_car.ao_cabin()). FH2's own cabins are shaded as its panels are, by the sky a point sees, past the
# car with its glass taken as open: over 37 stock cars' cabins (1,420,000 points, visibility through voxels of FINE)
# their maps follow it (correlation 0.59; 0.54 to 0.75 a car). A point that sees no sky is 11 of 255 (median), one
# under the windscreen about 190. TONE_CABIN is their median at each visibility, 0 to 1 in steps of 0.05, over 0.85:
# what FH6's detail-only maps are, over their open level, where a cabin's models read them (the Temerario's: with
# the upper quartile instead its cabin drew 22 where no sky is seen and 213 at 0.9, for FH2's 11 and 187).
TONE_CABIN = [13, 28, 42, 56, 67, 76, 86, 94, 101, 112, 119, 132, 142, 154, 160, 174, 192, 211, 220, 221, 240]
CABIN_DARK = 0.05   # a cabin point that sees less of the sky than this sees none to speak of
CABIN_FEW = 100     # with fewer such points a map's kind is its car's
# FH6's level at such points (median) tells a cabin map's kind. On nine cars both games have, whose FH6 maps are
# FH2's own picture (correlation 0.8 to 0.98), it is 0 to 65 of 255, as FH2's own (8 to 27); on maps of the detail
# alone 108 to 222 (the Temerario's dash and seats; 9 of 25 cars surveyed are over 100). Between the two a map is
# part one, part the other.
CABIN_WHOLE, CABIN_DETAIL = 70.0, 100.0


def cabin_on():
    """Whether a cabin's detail-only maps are shaded by the car's shape (FH2_AO_CABIN=0: levelled, as before)."""
    return os.environ.get('FH2_AO_CABIN', '1') != '0'


def cabin_dark(points):
    """(FH6's level where a cabin point sees no sky (median, 0..255), how many such points) over cabin maps'
    points (each map_points(..., paint=False) on a shell shaded on TONE_CABIN); (None, n) with none."""
    raw = np.concatenate([p[0] for p in points] or [np.zeros(0)])
    lv = np.concatenate([p[1] for p in points] or [np.zeros(0)])
    dark = lv <= np.interp(CABIN_DARK, np.linspace(0, 1, len(TONE_CABIN)), TONE_CABIN) + 0.5
    return (float(np.median(raw[dark])) if dark.any() else None), int(dark.sum())


def cabin_share(there):
    """How far a cabin map is of the detail-only kind, 0 (the whole shading) to 1, by its level where no sky is
    seen (cabin_dark())."""
    return float(np.clip((there - CABIN_WHOLE) / (CABIN_DETAIL - CABIN_WHOLE), 0.0, 1.0))


def cabin_open(points):
    """A detail-only cabin map's level on its open parts (points: its map_points()): the 90th percentile of what
    its models read, 64 at the least."""
    return max(float(np.percentile(points[0], 90)) if len(points[0]) else 255.0, 64.0)


def dense_on():
    return os.environ.get('FH2_AO_DENSE', '1').strip() != '0'


def voxel():
    """The voxels' size a car is shaded through."""
    return FINE if dense_on() else RES


def dense(g, spacing=SPACING, most=1_500_000):
    """(pos, nrm, uv, faces) of a mesh with its triangles cut in two at their longest edge until none is longer
    than `spacing` (or there are `most`): the new points halfway in place and AO coordinates, their normals between
    their ends'; one point for the triangles cut at the same edge. The mesh's own vertices come first, as they
    were."""
    pos, nrm, uv, faces = g['pos'], g['nrm'], g['uv'], g['faces']
    for _ in range(48):
        p = pos[faces]
        e = np.stack([np.linalg.norm(p[:, 1] - p[:, 0], axis=1), np.linalg.norm(p[:, 2] - p[:, 1], axis=1),
                      np.linalg.norm(p[:, 0] - p[:, 2], axis=1)], 1)
        big = e.max(1) > spacing
        if not big.any() or len(faces) + int(big.sum()) > most:
            break
        f, k = faces[big], e[big].argmax(1)
        r = np.arange(len(f))
        i, j, o = f[r, k], f[r, (k + 1) % 3], f[r, (k + 2) % 3]
        ends, inv = np.unique(np.stack([np.minimum(i, j), np.maximum(i, j)], 1), axis=0, return_inverse=True)
        m = len(pos) + inv.reshape(-1)
        a, b = ends[:, 0], ends[:, 1]
        n = nrm[a] + nrm[b]
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        pos, nrm, uv = (np.concatenate([pos, (pos[a] + pos[b]) / 2]), np.concatenate([nrm, n]),
                        np.concatenate([uv, (uv[a] + uv[b]) / 2]))
        faces = np.concatenate([faces[~big], np.stack([i, m, o], 1), np.stack([m, j, o], 1)])
    return pos, nrm, uv, faces


def mesh_geometry(data, lod=2, place=None, coord=2):
    """[{pos (n, 3) car space, nrm (n, 3) unit, uv (n, 2) AO coordinates or None, faces (m, 3), paint}] of an FH2
    model's meshes at an LOD (the flags' bit: 2 is LOD0). `place`: the carbin's 4 x 4 for the model (row vectors),
    applied after its bones. uv is None for a mesh that reads no AO map (no TEXCOORD2, or pinned to one place);
    paint says the mesh's material is car paint; mat is its MatI's Id. `coord`: the TEXCOORD uv is (3: the
    livery layout's). index: the mesh's place among the model's Mesh blobs; span: its TEXCOORD's lowest and
    highest (u, v) before the transform (UNORM, 0..1), None with uv."""
    import car_bones
    import fh6_model as fm
    blobs = fm.read_bundle(data)[1]
    try:
        g = car_bones.row_globals(car_bones.modelbin_bones(data)[2])
    except (StopIteration, struct.error, IndexError):
        g = None
    paint = {fm.blob_id(x) for x in blobs if x['tag'] == 'MatI' and 'carpaint' in (fm.material_path(x) or '').lower()
             and 'livery' not in (fm.material_path(x) or '').lower()}
    verbs = {fm.blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
    layouts = {fm.blob_id(x): fm.read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    ind = next((x for x in blobs if x['tag'] == 'IndB'), None)
    if ind is None:
        return []
    ind = ind['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    out = []
    for i, m in enumerate(x for x in blobs if x['tag'] == 'Mesh'):
        d = m['data']
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        mat = struct.unpack_from('<h', d, 0)[0]
        if mat < 0 or not struct.unpack_from('<H', d, 4)[0] & lod or not v:
            continue

        def elem(name, index):
            k = next((k for k, e in enumerate(v['elems']) if v['names'][e[0]] == name and e[1] == index), None)
            if k is None:
                return None
            e = v['elems'][k]
            off = e[4] if e[4] >= 0 else sum(fm.FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
            ref = next((r for r in fm.mesh_refs(d) if r[1] == e[2]), None)
            return (e, off, ref) if ref else None
        t, p, nr = elem('TEXCOORD', coord), elem('POSITION', 0), elem('NORMAL', 0)
        if not p or not nr or p[0][3] != 6 or nr[0][3] != 10:
            continue
        start, base, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
        tri = idx[start:start + count - count % 3] + base
        rows = np.unique(tri)
        if not len(rows):
            continue

        def col(el, size):
            raw = np.frombuffer(verbs[el[2][0]], np.uint8, offset=16).reshape(-1, el[2][2])[rows + el[2][3] // el[2][2]]
            return raw[:, el[1]:el[1] + size].copy()
        pos = col(p, 12).view('<f4').reshape(-1, 3).astype(np.float64)
        nrm = col(nr, 8).view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
        bone = struct.unpack_from('<h', d, 2)[0]
        if g is not None and 0 <= bone < len(g):
            pos = pos @ g[bone][:3, :3] + g[bone][3, :3]
            nrm = nrm @ g[bone][:3, :3]
        if place is not None:
            pos = pos @ place[:3, :3] + place[3, :3]
            nrm = nrm @ place[:3, :3]
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        uv = span = None
        if t:
            ou, su, ov, sv = struct.unpack_from('<4f', d, fm.uv_transforms_at(d) + 16 * coord)
            if su or sv:
                raw = col(t, 4).view('<u2').reshape(-1, 2) / 65535.0
                uv = np.stack([ou + raw[:, 0] * su, ov + raw[:, 1] * sv], 1)
                span = (raw.min(0), raw.max(0))
        out.append(dict(pos=pos, nrm=nrm, uv=uv, faces=np.searchsorted(rows, tri).reshape(-1, 3), paint=mat in paint,
                        mat=mat, index=i, span=span))
    return out


# an upgrade version's name ending: fh6_car.VARIANT's and race (wing_wide was shaded as on the car, over wing_a)
UPGRADE = r'_(?:[b-z]|race|rally|offroad|drift|wide|widebody|street|sport)\d*(?:_kit)?$'


def on_the_car(stem):
    """A model drawn on the car as it leaves the Autoshow: not an upgrade's (bumperF_b, hood_g_kit, wing_race,
    wing_wide)."""
    return not re.search(UPGRADE + '|_kit$|race$', stem, re.I)


def kind(stem):
    """What a model is a version of: bumperF_a, bumperF_c_kit, bumperF_race and bumperF_wide are all 'bumperf'."""
    return re.sub(r'(_(?:[a-z]|race|rally|offroad|drift|wide|widebody|street|sport)\d*)?(_kit)?$', '', stem,
                  flags=re.I).lower()


def box(meshes, res=RES):
    """(origin, size in voxels (x, y, z)) of the grid that holds the meshes with 3 voxels to spare all round."""
    allp = np.concatenate([m['pos'] for m in meshes])
    lo = allp.min(0) - 3 * res
    return lo, np.ceil((allp.max(0) + 3 * res - lo) / res).astype(int) + 1


def voxelise(meshes, res=RES, lo=None, shape=None):
    """(occupancy grid (bool; x, y, z), its origin) of the meshes' triangles, each sampled no coarser than res / 2.
    A voxel is filled if any mesh fills it, so the grid of some meshes is the grids of any split of them laid over
    each other (Shell keeps a car's that way)."""
    if lo is None:
        lo, shape = box(meshes, res)
    grid = np.zeros(shape, bool)
    for m in meshes:
        a, b, c = (m['pos'][m['faces'][:, k]] for k in range(3))
        edge = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1)),
                          np.linalg.norm(c - b, axis=1))
        n = np.clip(np.ceil(edge / (res / 2)).astype(int), 1, 256)
        for k in np.unique(n):
            s = n == k
            i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij')
            keep = i + j <= k
            u, w = i[keep] / k, j[keep] / k
            pts = (a[s][:, None] * (1 - u - w)[None, :, None] + b[s][:, None] * u[None, :, None] +
                   c[s][:, None] * w[None, :, None]).reshape(-1, 3)
            q = np.floor((pts - lo) / res).astype(int)
            ok = np.all((q >= 0) & (q < shape), axis=1)
            q = q[ok]
            grid[q[:, 0], q[:, 1], q[:, 2]] = True
    return grid, lo


def hemisphere(k):
    """k cosine-weighted directions about +z, a spiral: the same set for every point, so neighbours differ only by
    what they see."""
    i = np.arange(k) + 0.5
    r, phi = np.sqrt(i / k), i * np.pi * (3 - np.sqrt(5))
    return np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - r * r)], 1)


DOWN = -1e-6  # a ray whose direction's y is under this heads down: it ends on the ground


def rays(p, n, dirs, start):
    """(where each point's rays start (len(p), 3), the rays' directions (len(p) * len(dirs), 3)), 32-bit floats:
    dirs turned to stand on each point's normal."""
    up = np.where(np.abs(n[:, 1:2]) < 0.99, [[0.0, 1.0, 0.0]], [[1.0, 0.0, 0.0]])
    t1 = np.cross(up, n)
    t1 /= np.maximum(np.linalg.norm(t1, axis=1, keepdims=True), 1e-9)
    t2 = np.cross(n, t1)
    d = (dirs[None, :, 0:1] * t1[:, None] + dirs[None, :, 1:2] * t2[:, None] + dirs[None, :, 2:3] * n[:, None])
    return (p + n * (start / 2)).astype(np.float32), d.reshape(-1, 3).astype(np.float32)


def march(o, d, k, grid, lo, res=RES, start=START):
    """How many of each point's k rays (rays()) end on the ground or on the car's voxels, marched a voxel a step.
    fh6_ao_gpu.py's shader does the same sums on a graphics card: change the two together."""
    shape = np.array(grid.shape)
    flat = grid.reshape(-1)
    hi = lo + shape * res
    o = np.repeat(o, k, axis=0)
    hit = d[:, 1] < DOWN
    alive = np.flatnonzero(~hit)
    t = start
    while len(alive):
        q = o[alive] + d[alive] * t
        inside = np.all((q >= lo) & (q < hi), axis=1)  # outside the box a ray is out: the box is convex
        alive, q = alive[inside], q[inside]
        if not len(alive):
            break
        v = np.floor((q - lo) / res).astype(np.int64)
        v = np.minimum(v, shape - 1)
        occ = flat[(v[:, 0] * shape[1] + v[:, 1]) * shape[2] + v[:, 2]]
        hit[alive[occ]] = True
        alive = alive[~occ]
        t += res
    return hit.reshape(-1, k).sum(1)


def down_float():
    """The 32-bit float a direction's y is under when numpy finds it under DOWN (the smallest that isn't)."""
    c = np.float32(DOWN)
    near = np.array([np.nextafter(c, np.float32(-np.inf)), c, np.nextafter(c, np.float32(np.inf))], np.float32)
    return float(near[~(near < DOWN)][0])


def visibility(pos, nrm, grid, lo, res=RES, k=RAYS, start=START, chunk=20000):
    """The share (0..1) of k cosine-weighted rays from each point that get past the ground (any ray heading down
    ends on it) and the car's voxels. The rays are cast on the graphics card where there is one (fh6_ao_gpu.py: the
    same counts, sooner), else in numpy."""
    import fh6_ao_gpu
    dirs = hemisphere(k)
    out = np.zeros(len(pos))
    for c0 in range(0, len(pos), chunk):
        o, d = rays(pos[c0:c0 + chunk], nrm[c0:c0 + chunk], dirs, start)
        ended = fh6_ao_gpu.hits(o, d, k, down_float(), grid, lo, res, start,
                                check=lambda o_, d_: march(o_, d_, k, grid, lo, res, start))
        if ended is None:
            ended = march(o, d, k, grid, lo, res, start)
        out[c0:c0 + chunk] = 1.0 - ended / k
    return out


def smooth(values, faces, rounds=2):
    """Per-vertex values averaged with their neighbours' over the mesh, `rounds` times: the voxels and the ray set
    make neighbouring vertices differ a little, which a sparse panel would show as a band per row of vertices."""
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    cnt = np.bincount(e[:, 0], minlength=len(values)) + 1.0
    v = np.asarray(values, np.float64)
    for _ in range(rounds):
        v = (v + np.bincount(e[:, 0], weights=v[e[:, 1]], minlength=len(v))) / cnt
    return v


def near_mean(values, pos, nrm, radius=NEAR):
    """Per-vertex values averaged with the mesh's vertices within `radius` that face the same way (weight (n.n')^4,
    0 facing apart). The voxels step a curved panel's visibility from one vertex to the next, and smooth() reaches
    only a vertex's edges: a coarse mesh kept the steps as blotches, 34 to 71 of 255 at the worst 1% of six maps'
    painted vertices (the Unimog's grille surround, seen in game 2026-12-14), 8 to 17 averaged within 4 cm, each
    map's mean level moved under 1.5. More rays changed nothing (64, 256, 1,024: the same blotches)."""
    from scipy.sparse import coo_matrix
    from scipy.spatial import cKDTree
    v = np.asarray(values, np.float64)
    if len(v) < 2:
        return v
    tree = cKDTree(pos)
    if len(v) > MANY and int(tree.query_ball_point(pos, radius, return_length=True, workers=-1).sum()) > MANY_NEAR:
        return near_mean_many(v, pos, nrm, radius)
    pairs = tree.query_pairs(radius, output_type='ndarray')
    if not len(pairs):
        return v
    w = np.clip(np.einsum('ij,ij->i', nrm[pairs[:, 0]], nrm[pairs[:, 1]]), 0, 1) ** 4
    i, j = np.concatenate([pairs[:, 0], pairs[:, 1]]), np.concatenate([pairs[:, 1], pairs[:, 0]])
    m = coo_matrix((np.concatenate([w, w]), (i, j)), shape=(len(v), len(v))).tocsr()
    return (v + m @ v) / (1 + m @ np.ones(len(v)))


MANY = 100_000          # a mesh of more points than this is counted before near_mean() pairs them up
MANY_NEAR = 60_000_000  # and with more points within reach of one another than this, near_mean_many() does it


def near_mean_many(v, pos, nrm, radius):
    """near_mean() for a mesh whose points are too close together to pair up: the Unimog '17's underside is 2,202
    strips metres long and millimetres wide, 1.1 million points at SPACING (dense()) with 1,600 others within 4 cm
    of each (1.8 thousand million pairs, 6.7 GB the build could not get). The points are gathered a quarter of the
    radius a side and by which way they face; each gathering is averaged with the gatherings in reach by
    near_mean()'s rule, every one weighing as its points, and a point takes its gathering's."""
    from scipy.sparse import coo_matrix
    from scipy.spatial import cKDTree
    key = np.concatenate([np.floor(pos / (radius / 4)), np.round(nrm * 2)], 1).astype(np.int64)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    inv, k = inv.reshape(-1), len(cnt)
    c = np.stack([np.bincount(inv, pos[:, a], k) for a in range(3)], 1) / cnt[:, None]
    n = np.stack([np.bincount(inv, nrm[:, a], k) for a in range(3)], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    vc = np.bincount(inv, v, k) / cnt
    pairs = cKDTree(c).query_pairs(radius, output_type='ndarray')
    if not len(pairs):
        return vc[inv]
    w = np.clip(np.einsum('ij,ij->i', n[pairs[:, 0]], n[pairs[:, 1]]), 0, 1) ** 4
    i, j = np.concatenate([pairs[:, 0], pairs[:, 1]]), np.concatenate([pairs[:, 1], pairs[:, 0]])
    m = coo_matrix((np.concatenate([w * cnt[pairs[:, 1]], w * cnt[pairs[:, 0]]]), (i, j)), shape=(k, k)).tocsr()
    return ((cnt * vc + m @ vc) / (cnt + m @ np.ones(k)))[inv]


def tone(vis, res=RES):
    """FH2's level (0..1) for a visibility computed through voxels of `res`."""
    curve = TONE_FINE if res < RES else TONE
    return np.interp(vis, np.linspace(0, 1, len(curve)), curve) / 255.0


class Shell:
    """The car as it stands: {model stem: [meshes]} of its exterior models, voxelised; and with one model fitted in
    place of the part of its kind. The car is voxelised a kind of part at a time and each kind's voxels are kept, so
    the car with another part fitted is the other kinds' voxels and the new part's: the same grid as every triangle
    of the car voxelised again (as it was, 0.6 s a part on the M5 CS '22, which has 9 such parts), without the
    triangles."""

    def __init__(self, models, replaces=None, curve=None):
        """models: {stem: [meshes]} of the car as it stands; replaces: {stem of a model not on it: {stems of the
        models on it that aren't drawn with it}} (the carbin's, carbin.stock_fit()), else a model takes the place of
        the models of its kind (kind(): by name). curve: the levels (0..255) a visibility of 0 to 1 gives, in equal
        steps, in place of TONE (a cabin's: TONE_CABIN)."""
        self.models = {s: m for s, m in models.items() if m}
        self.replaces = replaces
        self.curve = curve
        self.all = [g for m in self.models.values() for g in m]
        self.res = voxel()
        self.lo, self.shape = box(self.all, self.res)
        # {stem: its voxels, as places in the grid laid flat}
        self.filled = {s: np.flatnonzero(voxelise(m, self.res, self.lo, self.shape)[0])
                       for s, m in self.models.items()}
        self.grid = np.zeros(self.shape, bool)
        for at in self.filled.values():
            self.grid.reshape(-1)[at] = True
        self.cache = {}
        self.seen = {}  # levels() asked before: {(stem, its meshes' ids): (the meshes, their levels)}

    def grid_for(self, stem, meshes):
        if stem in self.models:
            return self.grid
        if stem not in self.cache:
            gone = self.replaces.get(stem) if self.replaces is not None else None
            if gone is None:
                gone = {s for s in self.filled if kind(s) == kind(stem)}
            grid = voxelise(list(meshes), self.res, self.lo, self.shape)[0]
            for other, at in self.filled.items():
                if other not in gone:
                    grid.reshape(-1)[at] = True
            self.cache = {stem: grid}
        return self.cache[stem]

    def shaded(self, stem, meshes):
        """(the meshes, FH2's large-scale level (0..1) at each one's vertices, [(AO coordinates, triangles, levels)]
        to paint a map from: its points no further apart than SPACING
        (dense()), where the level is worked out too)."""
        key = (stem, tuple(id(g) for g in meshes))
        if key not in self.seen:  # the meshes are kept with their levels, so their ids stay theirs
            grid = self.grid_for(stem, meshes)
            own, paint = [], []
            for g in meshes:
                pos, nrm, uv, faces = dense(g) if dense_on() and g['uv'] is not None else (g['pos'], g['nrm'], g['uv'],
                                                                                         g['faces'])
                lv = self.tone(near_mean(smooth(visibility(pos, nrm, grid, self.lo, self.res), faces), pos, nrm))
                own.append(lv[:len(g['pos'])])
                paint.append((uv, faces, lv))
            self.seen[key] = (list(meshes), own, paint)
        return self.seen[key]

    def levels(self, stem, meshes):
        """FH2's large-scale level (0..1) at each vertex of each of a model's meshes."""
        return self.shaded(stem, meshes)[1]

    def tone(self, vis):
        """FH2's level (0..1) for a visibility: on the shell's own curve where it has one."""
        if self.curve is None:
            return tone(vis, self.res)
        return np.interp(vis, np.linspace(0, 1, len(self.curve)), self.curve) / 255.0


def raster(uv, faces, values, w, h, max_px=4.0):
    """(image (h, w) float, covered (h, w) bool): per-vertex values painted over the triangles' texels, each triangle
    split until no edge is longer than max_px and filled with its corners' mean."""
    from PIL import Image, ImageDraw
    p = uv[faces] * np.array([w, h], np.float64)
    val = values[faces]
    for _ in range(9):
        # A triangle wholly off the image paints nothing, so it is dropped before it is split: a mesh whose UVs run
        # far outside 0..1 would otherwise be split into billions (POR_924CarreraGTS_80's rear_a, 2026-12-07: over
        # 100 GB held, and the PC stopped answering). And no split past 6 million triangles, whatever the mesh.
        on = ((p[:, :, 0].max(1) >= -2) & (p[:, :, 0].min(1) <= w + 2) & (p[:, :, 1].max(1) >= -2) &
              (p[:, :, 1].min(1) <= h + 2))  # 2 px to spare: the drawing rounds a corner to the nearest texel
        if not on.all():
            p, val = p[on], val[on]
        e = np.maximum(np.maximum(np.linalg.norm(p[:, 1] - p[:, 0], axis=1), np.linalg.norm(p[:, 2] - p[:, 0], axis=1)),
                       np.linalg.norm(p[:, 2] - p[:, 1], axis=1))
        big = e > max_px
        if not big.any() or len(p) + 3 * int(big.sum()) > 6_000_000:
            break
        a, b, c = p[big, 0], p[big, 1], p[big, 2]
        va, vb, vc = val[big, 0], val[big, 1], val[big, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        vab, vbc, vca = (va + vb) / 2, (vb + vc) / 2, (vc + va) / 2
        p = np.concatenate([p[~big], np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c], 1),
                            np.stack([ab, bc, ca], 1)])
        val = np.concatenate([val[~big], np.stack([va, vab, vca], 1), np.stack([vab, vb, vbc], 1),
                              np.stack([vca, vbc, vc], 1), np.stack([vab, vbc, vca], 1)])
    img = Image.new('I', (w, h), 0)
    draw = ImageDraw.Draw(img)
    fills = (np.clip(val.mean(1), 0, 1) * 65534).astype(np.int64) + 1  # 0 stays "not covered"
    for tri, f in zip(p.reshape(-1, 6).tolist(), fills.tolist()):
        draw.polygon(tri, fill=f, outline=f)
    a = np.asarray(img).astype(np.float64)
    return (a - 1) / 65534.0, a > 0


def spread(img, covered, rounds=16):
    """The image with each texel nothing covers given its covered neighbours' mean, `rounds` texels out (the gutter a
    map's coarser mips and filtering read), and 1 beyond."""
    img, covered = img.copy(), covered.copy()
    for _ in range(rounds):
        if covered.all():
            break
        acc, cnt = np.zeros_like(img), np.zeros(img.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(covered, (dy, dx), (0, 1))
            acc += np.where(m, np.roll(img, (dy, dx), (0, 1)), 0)
            cnt += m
        new = ~covered & (cnt > 0)
        img[new] = acc[new] / cnt[new]
        covered |= new
    img[~covered] = 1.0
    return img


def shade_image(shell, readers, size):
    """The large-scale term of one AO map, (h, w) floats 0..1: FH2's level at every texel the models that read the
    map (readers: [(stem, [meshes])]) cover, spread into the gutter, 1 where nothing reads it. Models drawn twice
    (a left part mirrored as the right) are painted once: later ones over earlier."""
    w, h = size
    img, covered = np.ones((h, w)), np.zeros((h, w), bool)
    # where islands overlap, the last painted wins: upgrades first, the car as it stands (the shell's models) last,
    # and of each its paint last. FH2's race parts read their stock part's map through UVs of their own; the
    # F-Type '15's race wing, painted after its spoiler, left its own shading over the spoiler in patches. Paint
    # last across models too: the 911 Speedster's roof_a has an unpainted mesh on the rear map's texels where the
    # engine lid's paint is, and wrote its 0.24 over the lid's 0.99 (the lid drew at 60 of 255)
    meshes_lv = []
    for stem, meshes in readers:
        meshes = [g for g in meshes if g['uv'] is not None]
        if meshes:
            meshes_lv += [(stem in shell.models, bool(g['paint']), at)
                          for g, at in zip(meshes, shell.shaded(stem, meshes)[2])]
    k = max(1, min(FINER, MOST_FINE // max(w, h))) if dense_on() else 1
    if k > 1:
        img, covered = np.ones((h * k, w * k)), np.zeros((h * k, w * k), bool)
    for _, _, (uv, faces, lv) in sorted(meshes_lv, key=lambda t: t[:2]):  # stable: the readers' order within each kind
        if k == 1:
            a, c = raster(uv, faces, lv, w, h)
            img[c], covered[c] = a[c], True
            continue
        # painted in the part of the finer image the mesh lies in (a whole image a mesh is slow at 4,096 a side)
        px = uv[np.unique(faces)] * np.array([w * k, h * k], np.float64)
        x0, y0 = (int(v) for v in np.clip(np.floor(px.min(0)) - 2, 0, [w * k, h * k]))
        x1, y1 = (int(v) for v in np.clip(np.ceil(px.max(0)) + 3, 0, [w * k, h * k]))
        if x1 <= x0 or y1 <= y0:
            continue
        size = np.array([x1 - x0, y1 - y0], np.float64)
        a, c = raster((uv * np.array([w * k, h * k], np.float64) - np.array([x0, y0], np.float64)) / size, faces, lv,
                      x1 - x0, y1 - y0)
        img[y0:y1, x0:x1][c], covered[y0:y1, x0:x1][c] = a[c], True
    if k > 1:  # a texel is the mean of what is painted of it
        n = covered.reshape(h, k, w, k).sum((1, 3))
        img = np.where(covered, img, 0).reshape(h, k, w, k).sum((1, 3)) / np.maximum(n, 1)
        covered = n > 0
    return spread(img, covered)


def map_points(shell, readers, image, paint=True):
    """(FH6's level, FH2's large-scale level), both 0..255, at the painted vertices of the models that read a map
    (readers: [(stem, [meshes])]; image: the map); at all their vertices with paint False (a cabin's)."""
    import swatchbin
    raw, lv = [np.zeros(0)], [np.zeros(0)]
    for stem, meshes in readers:
        meshes = [g for g in meshes if g['uv'] is not None]
        if not meshes:
            continue
        for g, level in zip(meshes, shell.levels(stem, meshes)):
            if g['paint'] or not paint:
                raw.append(swatchbin.sample(image, g['uv']).astype(np.float64))
                lv.append(level * 255.0)
    return np.concatenate(raw), np.concatenate(lv)


def whole_shading(points):
    """(whether they hold the whole shading, their level on open paint, the sides' share of it) for a car's
    single-channel body maps together (points: map_points() of each). (False, None, None) with too few points on
    open paint to tell."""
    raw = np.concatenate([p[0] for p in points] or [np.zeros(0)])
    lv = np.concatenate([p[1] for p in points] or [np.zeros(0)])
    op, side = lv >= OPEN, (lv >= SIDES) & (lv < OPEN)
    if op.sum() < 100:
        return False, None, None
    level = float(np.median(raw[op]))
    if side.sum() < 100:
        return level < WHOLE_CAPPED, level, None
    share = float(np.median(raw[side])) / max(level, 1.0)
    return (share < WHOLE_SIDES and level < WHOLE_OPEN), level, share


def open_level(points):
    """A map's level on open paint (points: its map_points()), or None with under 100 points there."""
    op = points[1] >= OPEN
    return float(np.median(points[0][op])) if op.sum() >= 100 else None


def whole_image(raw, level):
    """A map that holds the whole shading (raw: (h, w) floats 0..255; level: its car's open-paint level) on FH2's
    scale. Under 16 (the background, and black on purpose) it stays."""
    raw = np.asarray(raw, np.float64)
    out = 253.0 * np.clip(raw / max(level, 1.0), 0.0, 1.0) ** WHOLE_POWER
    return np.clip(np.round(np.where(raw < 16, raw, out)), 0, 255)


# ------------------------------------------------------------------------------------------------- calibration

def stock_car(mount, media):
    """({stem: [meshes, each with 'map': the image of the AO map its model reads, or None]}) of a stock car's exterior
    models as it leaves the Autoshow."""
    import carbin
    import swatchbin as sb
    z = zipfile.ZipFile(os.path.join(mount, 'media', 'cars', media + '.zip'))
    entries = {n.replace('\\', '/').lower(): n for n in z.namelist()}
    cbin = z.read(next(n for n in z.namelist() if n.lower().endswith('.carbin')))
    reads, places = carbin.model_ao(cbin), carbin.model_places(cbin)
    maps, models = {}, {}
    for m in sorted(entries):
        if '/exterior/' not in m or not m.endswith('.modelbin') or '_skeleton' in m or '/wheels/' in m or '__slod' in m:
            continue
        stem = m.split('/')[-1][:-9]
        if not on_the_car(stem):
            continue
        n = (reads.get(m) or [None])[0]
        if n and n not in maps:
            e = next((entries[k] for k in entries if k.endswith('/' + n)), None)
            try:
                maps[n] = sb.decode_ao(z.read(e)) if e else None
            except Exception:  # noqa: BLE001 - a map swatchbin can't read: its models aren't compared
                maps[n] = None
        pl = places.get(m)
        meshes = mesh_geometry(z.read(entries[m]), place=np.array(pl[0]) if pl else None)
        for g in meshes:
            g['map'] = maps.get(n) if n else None
        models[stem] = meshes
    return models


def calibrate(mount, n_cars=12):
    """Prints TONE: over stock cars' painted exterior meshes, their own AO maps' median at each computed visibility
    (over 0.98: FH6's maps, which multiply it, are 250 of 255 on open paint), made to rise; and how well the
    visibility follows the maps."""
    import swatchbin as sb
    zips = sorted(glob.glob(os.path.join(mount, 'media', 'cars', '*.zip')))
    zips = [z for z in zips if not os.path.basename(z).lower().startswith(('pg_', 'nul_'))]
    V, T = [], []
    for zp in zips[::max(1, len(zips) // n_cars)][:n_cars]:
        media = os.path.basename(zp)[:-4]
        try:
            shell = Shell(stock_car(mount, media))
        except Exception as e:  # noqa: BLE001 - calibration: a car that can't be read is left out
            print(f'{media}: {type(e).__name__}: {e}')
            continue
        v, t = [], []
        for stem, meshes in shell.models.items():
            for g in meshes:
                if g['uv'] is not None and g['map'] is not None and g['paint']:
                    v.append(visibility(g['pos'], g['nrm'], shell.grid, shell.lo, shell.res))
                    t.append(sb.sample(g['map'], g['uv']))
        if not v:
            continue
        v, t = np.concatenate(v), np.concatenate(t).astype(float)
        ok = t > 16
        print(f'{media:28s} {len(v):7d} painted points, correlation {np.corrcoef(v[ok], t[ok])[0, 1]:.2f}', flush=True)
        V.append(v[ok])
        T.append(t[ok])
    v, t = np.concatenate(V), np.concatenate(T)
    edges = np.linspace(0, 1, 21)
    med = []
    for x in edges:
        s = np.abs(v - x) <= 0.035
        med.append(np.median(t[s]) / 0.98 if s.sum() > 200 else np.nan)
    med = np.array(med)
    good = np.isfinite(med)
    med = np.interp(edges, edges[good], med[good])
    curve = np.clip(np.round(np.maximum.accumulate(med)), 0, 255).astype(int)
    print(f'\n{len(V)} cars, {len(v)} points; correlation {np.corrcoef(v, t)[0, 1]:.3f}; after TONE '
          f'{np.corrcoef(np.interp(v, edges, curve), t)[0, 1]:.3f}')
    print('TONE = ' + repr(curve.tolist()))


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) >= 2 and sys.argv[1] == 'calibrate':
        calibrate(sys.argv[3] if len(sys.argv) > 3 else r'D:\Games\FORZA\FH2\Mount',
                  int(sys.argv[2]) if len(sys.argv) > 2 else 12)
    else:
        print(__doc__)
