"""A converted wheel's baked shading, from its own shape.

FH2 shades a wheel by an AO map as it does every part, and its own wheels' maps are dark: the spokes' faces 70 to 90
of 255 (their most open places 120 to 135), the inside of the barrel 7 or 8. Its bare wheel metals (159 stock wheels'
aluminum_machined_satin) are all reflection, which that map scales: so a stock rim's barrel is a dark tube and its
spokes stand out of it. A converted wheel has no such map. FH6 has none for a wheel (it shades them as it draws),
and the wheel reads the base car's wheel's, which is in the game's shared library and drawn for another design: where
the two wheels aren't one shape, each mesh read it at one place (fh6_model.ao_like()), one flat level a mesh. Bare
metal on that was a mirror tube and "swirls of the ground" on the spokes (the M3 GTR, in game 2026-12-11), and the
wheels went onto silver paint instead.

So the shading is worked out from the wheel, as fh6_ao.py does the body's from the car:
  - a wheel model is kept at one size whatever the wheel's (its rim's radius 0.14, the barrel's far edge at x = 1,
    which the game puts at the rim's width): the far edge is brought to WIDTH, a rim's usual width at that radius;
  - the wheel (its LOD0 meshes, less the blur disc), a tyre round it and a plate behind it (the brake, the hub and
    the car) are voxelised, RES a voxel;
  - from each vertex RAYS cosine-weighted rays start START out and are marched through the voxels: the share that get
    out is its visibility, averaged with its neighbours'. No ground and no body: a wheel turns, so its shading can't
    say which way is up;
  - TONE turns visibility into FH2's level, measured on stock wheels' own maps (calibrate()).

The level goes to the wheel through a map of the car's own that is nothing but a ramp, black at the left to white at
the right: each vertex's AO coordinate is its level along it, so a triangle's shading runs between its corners'
levels. That needs no unwrapping of the wheel (FH6's has none to give), and holds at every LOD and mip. The carbin
names the map for the wheel's models (fh6_car.Model.wheel_ao())."""
import os
import struct
import sys

import numpy as np

RES = 0.004     # the voxels' size, in the model's units (rim radius 0.14)
RAYS = 64
START = 0.008   # where a ray starts counting
RIM = 0.14      # a wheel model's rim radius
WIDTH = 0.12    # the barrel's depth at that radius (an 8 in rim on 19 in wheels is 0.118, a 9.5 in on 18 in 0.148)
TYRE = 0.19     # the tyre's outer radius there (a 40-profile 225 on 19 in: 0.192)
# FH2's AO level (0..255) on a wheel at computed visibility 0, 0.05, ... 1: calibrate() on 24 stock wheels (125,000
# points; the visibility follows their own maps at 0.70 over all, 0.85 and over on half of them), its flat stretch
# at 0.45 to 0.55 (81, 81, 81) made to rise evenly. A wheel's face at its most open is 136, not white: FH2 bakes
# a wheel in its arch
TONE = [7, 9, 25, 36, 49, 61, 69, 74, 78, 81, 85, 90, 97, 103, 110, 117, 124, 127, 130, 133, 136]
RAMP_W, RAMP_H = 256, 8
LO_U, HI_U = 4.5 / RAMP_W, 1.0 - 4.5 / RAMP_W  # level 0 and level 255 along the ramp (its ends are flat)
SKIP = ('wheel_blur',)  # materials that are no part of the wheel standing still


def real(pos):
    """Positions with the barrel's far edge (x about 1) at WIDTH."""
    p = np.array(pos, np.float64)
    far = p[:, 0] > 0.5
    p[far, 0] += WIDTH - 1.0
    return p


def _solid(lo, shape):
    """The tyre and the plate behind the wheel as voxels."""
    idx = np.indices(shape).reshape(3, -1).T
    c = lo + (idx + 0.5) * RES
    r = np.hypot(c[:, 1], c[:, 2])
    tyre = (r > RIM + RES) & (r < TYRE) & (c[:, 0] > 0.01) & (c[:, 0] < WIDTH)
    plate = (c[:, 0] > WIDTH + 2 * RES) & (c[:, 0] < WIDTH + 5 * RES) & (r < TYRE)
    return (tyre | plate).reshape(shape)


def march(o, d, k, grid, lo):
    """How many of each point's k rays end on the voxels (fh6_ao.march() without its ground)."""
    shape = np.array(grid.shape)
    flat = grid.reshape(-1)
    hi = lo + shape * RES
    o = np.repeat(o, k, axis=0)
    hit = np.zeros(len(o), bool)
    alive = np.arange(len(o))
    t = START
    while len(alive):
        q = o[alive] + d[alive] * t
        inside = np.all((q >= lo) & (q < hi), axis=1)
        alive, q = alive[inside], q[inside]
        if not len(alive):
            break
        v = np.minimum(np.floor((q - lo) / RES).astype(np.int64), shape - 1)
        occ = flat[(v[:, 0] * shape[1] + v[:, 1]) * shape[2] + v[:, 2]]
        hit[alive[occ]] = True
        alive = alive[~occ]
        t += RES
    return hit.reshape(-1, k).sum(1)


def grid_of(meshes):
    """(voxels, origin) of a wheel's meshes (fh6_ao.mesh_geometry()'s, positions real()), with tyre and plate."""
    import fh6_ao
    span = TYRE + 4 * RES
    lo = np.array([-0.06, -span, -span])
    shape = np.ceil((np.array([WIDTH + 8 * RES, span, span]) - lo) / RES).astype(int) + 1
    grid = fh6_ao.voxelise(meshes, res=RES, lo=lo, shape=shape)[0]
    return grid | _solid(lo, shape), lo


def visibility(pos, nrm, grid, lo, chunk=8000):
    import fh6_ao
    dirs = fh6_ao.hemisphere(RAYS)
    out = np.zeros(len(pos))
    for c0 in range(0, len(pos), chunk):
        o, d = fh6_ao.rays(pos[c0:c0 + chunk], nrm[c0:c0 + chunk], dirs, START)
        out[c0:c0 + chunk] = 1.0 - march(o, d, RAYS, grid, lo) / RAYS
    return out


def tone(vis):
    """FH2's level (0..255) for a computed visibility."""
    return np.interp(vis, np.linspace(0, 1, len(TONE)), TONE)


def _names(blobs):
    import fh6_model as fm
    return {fm.blob_id(b): (fm.material_path(b) or '').replace('\\', '/').split('/')[-1].lower()
            for b in blobs if b['tag'] == 'MatI'}


def wheel_meshes(data, lod=2):
    """A wheel model's meshes at an LOD (fh6_ao.mesh_geometry()), positions real(), each with 'skip' (SKIP)."""
    import fh6_ao
    import fh6_model as fm
    names = _names(fm.read_bundle(data)[1])
    meshes = fh6_ao.mesh_geometry(data, lod=lod)
    for g in meshes:
        g['pos'] = real(g['pos'])
        g['skip'] = names.get(g.get('mat'), '').startswith(SKIP)
    return meshes


def ramp(w=RAMP_W, h=RAMP_H):
    """The ramp as an image: level 0 at LO_U to 255 at HI_U, flat beyond."""
    from PIL import Image
    u = (np.arange(w) + 0.5) / w
    row = np.clip(np.round((u - LO_U) / (HI_U - LO_U) * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(np.repeat(row[None, :], h, 0))


def ramp_map(template, guid):
    """The ramp as an FH2 AO map the size and layout of `template` (one of the base car's own AO maps), with a
    texture GUID of its own (`guid`, a uuid.UUID): the template's is another picture's."""
    import swatchbin as sb
    w, h, mips, _, _ = sb._ao_header(template)
    data = sb.encode_fh2(sb._levels(ramp(w, h), w, h, mips, 'L'), template, guid=guid.bytes_le)
    back = np.asarray(sb.decode_ao(data), np.float64)
    want = np.asarray(ramp(w, h), np.float64)
    if back.shape != want.shape or np.abs(back - want).max() > 1 or sb.texture_guid(data) != guid.bytes_le:
        raise ValueError('the ramp map doesn\'t read back as it was made')
    return data


def shade(data, log=print):
    """A wheel model with every mesh's TEXCOORD2 its level along the ramp, at every LOD: (the model, a line on what
    was done). Its LOD0 is the shape that shades (a lower LOD's vertices are shaded in it too); the blur disc reads
    the middle of what the wheel's face does."""
    import fh6_ao
    import fh6_model as fm
    solid = [g for g in wheel_meshes(data) if not g['skip']]
    if not solid:
        raise ValueError('no LOD0 mesh to shade')
    grid, lo = grid_of(solid)
    blobs = fm.read_bundle(data)[1]
    names = _names(blobs)
    g_ = fm._globals(blobs)
    rows = {fm.blob_id(x): np.frombuffer(x['data'], np.uint8, offset=16)
            .reshape(-1, struct.unpack_from('<H', x['data'], 8)[0]).copy() for x in blobs if x['tag'] == 'VerB'}
    mesh_of = {fm.blob_id(b): b for b in blobs if b['tag'] == 'Mesh'}
    done, levels_all, face = 0, [], []
    work = []
    for m, mat, bone, flags, tri, el in fm._uv_streams(blobs):
        pe, te, ne = el.get(('POSITION', 0)), el.get(('TEXCOORD', 2)), el.get(('NORMAL', 0))
        if not te:
            continue  # it reads no AO map
        if not (pe and ne) or (pe[0], te[0], ne[0]) != (6, 35, 10):
            # left as it is it would read the ramp wherever its old coordinates fall
            raise ValueError('a mesh with vertices not laid out as converted models\' are')
        v = np.unique(tri)
        p = rows[pe[1]][v + pe[4], pe[3]:pe[3] + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
        n = rows[ne[1]][v + ne[4], ne[3]:ne[3] + 8].copy().view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
        if 0 <= bone < len(g_):
            n = n @ g_[bone][:3, :3]
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        p = real(fm._car_space(p, g_, bone))
        work.append((m, mat, tri, v, te, p, n))
    if not work:
        raise ValueError('no mesh with a TEXCOORD2 to write')
    for m, mat, tri, v, te, p, n in work:
        if names.get(mat, '').startswith(SKIP):
            continue
        local = np.searchsorted(v, tri)
        lv = tone(fh6_ao.smooth(visibility(p, n, grid, lo), local.reshape(-1, 3)))
        levels_all.append(lv)
        if p[:, 0].max() < 0.5 * WIDTH:
            face.append(lv)
        work[work.index((m, mat, tri, v, te, p, n))] = (m, mat, tri, v, te, p, lv)
    mid = float(np.median(np.concatenate(face or levels_all)))
    for m, mat, tri, v, te, p, lv in work:
        if names.get(mat, '').startswith(SKIP):
            lv = np.full(len(v), mid)
        u = LO_U + np.asarray(lv, np.float64) / 255.0 * (HI_U - LO_U)
        uv = np.stack([u, np.full(len(u), 0.5)], 1)
        rows[te[1]][v + te[4], te[3]:te[3] + 4] = np.round(uv * 65535.0).astype('<u2').view(np.uint8).reshape(-1, 4)
        at = fm.uv_transforms_at(m['data']) + 32  # TEXCOORD2's transform: offset u, scale u, offset v, scale v
        d = bytearray(m['data'])
        struct.pack_into('<4f', d, at, 0.0, 1.0, 0.0, 1.0)
        m['data'] = bytes(d)
        done += 1
    for x in blobs:
        if x['tag'] == 'VerB':
            x['data'] = x['data'][:16] + rows[fm.blob_id(x)].tobytes()
    out = fm.write_bundle(blobs)
    lv = np.concatenate(levels_all)
    return out, (f'{done} meshes, {sum(len(w[3]) for w in work)} vertices at their own levels: median {np.median(lv):.0f} '
                 f'of 255, the darkest tenth {np.percentile(lv, 10):.0f}, the lightest {np.percentile(lv, 90):.0f}')


MAP = 'Textures/AO/wheel_fh6_AO.swatchbin'


def apply(z, base, model, log):
    """Every wheel model in the model folder `model` (scene/_library/Scene/Wheels) shaded from its own shape
    (shade()), the ramp map written beside the car's other AO maps (MAP, made on one of the base car's own, from its
    zip `z`), and the carbin in the folder naming it for those models. Everything is made before anything is
    written. Returns what failed (the wheels are as they were then)."""
    import uuid
    import carbin
    import swatchbin as sb
    wheels = []
    for root, _, fs in os.walk(model):
        parts = root.replace('\\', '/').lower().split('/')
        if parts[-1] == 'wheels' and '_library' in parts:
            wheels += [os.path.join(root, f) for f in sorted(fs) if f.lower().endswith('.modelbin')]
    if not wheels:
        log('    no wheel of the car\'s own')
        return []
    cb = next((os.path.join(model, f) for f in os.listdir(model) if f.lower() == base.lower() + '.carbin'), None)
    if not cb:
        return ['wheel shading: the pack has no carbin to name the map in']
    data = open(cb, 'rb').read()
    s = carbin.read(data)
    if carbin.write(s) != data:
        return ['wheel shading: the carbin doesn\'t write back as it was read']
    names = {os.path.basename(f).lower() for f in wheels}
    path = 'game:\\media\\cars\\' + s['media'] + '\\' + MAP.lower().replace('/', '\\')
    spare = next((a for _, _, m in carbin.all_models(s) for a in m.get('ao', []) if a['path']), None)
    named = 0
    for _, _, m in carbin.all_models(s):
        low = m['path'].lower().replace('/', '\\')
        if low.split('\\')[-1] in names and '\\_library\\scene\\wheels\\' in low:
            if not m.get('ao') and spare is None:
                continue
            a = dict(m['ao'][0] if m.get('ao') else spare)
            a['path'] = path
            m['ao'] = [a]
            named += 1
    if not named:
        return ['wheel shading: the carbin draws none of the pack\'s wheel models']
    new_cb = carbin.write(s)
    reads = carbin.model_ao(new_cb)
    if not all(v == [MAP.split('/')[-1].lower()] for k, v in reads.items()
               if k.split('/')[-1] in names and '/_library/scene/wheels/' in k):
        return ['wheel shading: the carbin\'s new map didn\'t take']
    # the base car's smallest AO map at least 256 wide to make the ramp on
    best = None
    for n in z.namelist():
        if n.lower().endswith('_ao.swatchbin') and '/ao/' in n.replace('\\', '/').lower():
            try:
                w, h = sb._ao_header(z.read(n))[:2]
            except (ValueError, struct.error, IndexError, KeyError):
                continue
            if w >= 256 and (best is None or w * h < best[0]):
                best = (w * h, n)
    if best is None:
        return ['wheel shading: the base car has no AO map to make the ramp on']
    made, notes = {}, []
    try:
        ramp_data = ramp_map(z.read(best[1]), uuid.uuid5(uuid.NAMESPACE_URL, 'fh2-car-packs/wheel-ramp/' + base.lower()))
        for f in wheels:
            made[f], line = shade(open(f, 'rb').read(), log)
            notes.append(f'{os.path.basename(f)[:-9]}: {line}')
    except (ValueError, KeyError, IndexError, StopIteration, struct.error) as e:
        return [f'wheel shading ({type(e).__name__}: {e}): the wheels read the base car\'s map as before']
    dst = os.path.join(model, *MAP.split('/'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(ramp_data)
    open(cb, 'wb').write(new_cb)
    for f, d in made.items():
        open(f, 'wb').write(d)
    for line in notes:
        log('    ' + line)
    log(f'    the carbin names {MAP.split("/")[-1]} (a ramp, made on {best[1].replace(chr(92), "/").split("/")[-1]}) for '
        f'{named} wheel entr{"y" if named == 1 else "ies"}')
    return []


def calibrate(mount, n_cars=24):
    """Prints TONE: over stock cars' wheels, their own maps' median at each computed visibility, made to rise."""
    import glob
    import zipfile
    import carbin
    import fh6_ao
    import fh6_model as fm
    import swatchbin as sb
    lib = zipfile.ZipFile(os.path.join(mount, 'media', 'cars', '_library', 'Textures.zip'))
    libn = {n.replace('\\', '/').lower().split('/')[-1]: n for n in lib.namelist()}
    zips = sorted(glob.glob(os.path.join(mount, 'media', 'cars', '*.zip')))
    zips = [z for z in zips if not os.path.basename(z).lower().startswith(('pg_', 'nul_', '_'))]
    V, T, X = [], [], []
    for zp in zips[::max(1, len(zips) // n_cars)][:n_cars]:
        media = os.path.basename(zp)[:-4]
        try:
            z = zipfile.ZipFile(zp)
            ent = {n.replace('\\', '/').lower(): n for n in z.namelist()}
            reads = carbin.model_ao(z.read(next(n for n in z.namelist() if n.lower().endswith('.carbin'))))
            m = next(m for m in sorted(reads) if '/wheels/' in m and m in ent and reads[m])
            e = next((ent[k] for k in ent if k.endswith('/' + reads[m][0])), None)
            img = sb.decode_fh2(z.read(e) if e else lib.read(libn[reads[m][0]])).convert('L')
            meshes = [g for g in wheel_meshes(z.read(ent[m])) if not g['skip']]
            grid, lo = grid_of(meshes)
            v, t, x = [], [], []
            for g in meshes:
                if g['uv'] is None:
                    continue
                v.append(fh6_ao.smooth(visibility(g['pos'], g['nrm'], grid, lo), g['faces']))
                t.append(sb.sample(img, g['uv']).astype(float))
                x.append(g['pos'][:, 0])
            v, t, x = np.concatenate(v), np.concatenate(t), np.concatenate(x)
        except Exception as e:  # noqa: BLE001 - calibration: a car that can't be read is left out
            print(f'{media}: {type(e).__name__}: {e}')
            continue
        print(f'{media:28s} {len(v):6d} points, correlation {np.corrcoef(v, t)[0, 1]:.2f}; map median {np.median(t):.0f}, '
              f'face {np.median(t[x < 0.06]):.0f}, barrel {np.median(t[x > 0.08]) if (x > 0.08).any() else -1:.0f}; '
              f'visibility face {np.median(v[x < 0.06]):.2f}, barrel {np.median(v[x > 0.08]) if (x > 0.08).any() else -1:.2f}',
              flush=True)
        V.append(v)
        T.append(t)
        X.append(x)
    v, t = np.concatenate(V), np.concatenate(T)
    edges = np.linspace(0, 1, 21)
    med = []
    for e in edges:
        s = np.abs(v - e) <= 0.035
        med.append(np.median(t[s]) if s.sum() > 200 else np.nan)
    med = np.array(med)
    good = np.isfinite(med)
    med = np.interp(edges, edges[good], med[good])
    curve = np.clip(np.round(np.maximum.accumulate(med)), 0, 255).astype(int)
    print(f'\n{len(V)} wheels, {len(v)} points; correlation {np.corrcoef(v, t)[0, 1]:.3f}; after TONE '
          f'{np.corrcoef(np.interp(v, edges, curve), t)[0, 1]:.3f}')
    print('medians ' + ' '.join(f'{m:.0f}' for m in med))
    print('TONE = ' + repr(curve.tolist()))


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) >= 3 and sys.argv[1] == 'calibrate':
        calibrate(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 24)
    else:
        print(__doc__)
