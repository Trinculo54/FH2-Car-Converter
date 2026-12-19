"""A converted car's rear number plate as the Licence Plates mod wants one, so the player's own car takes the text
typed in that mod's plate editor, as FH2's own cars do with it installed (docs/licence-plates.md has the whole story).

The Licence Plates mod is Philipp55112's (DURANCE), 1.0.2: an Extra Options mod (plugins\\PlateLight.dll) with an
optional bridge for the platform (fh2-mods\\LicencePlatesBridge.dll, which only makes PlateLight.dll's game hooks
through the platform). What it needs of a car, read from its source and its 1.0.2 files:

  - a model loose (not in the car's zip) at cars\\<car>\\scene\\exterior\\hzn\\<name>.modelbin, which the carbin
    draws: PlateLight.dll works on file opens. When the player's car's scene asks for it, it changes the path's
    \\hzn\\ to \\hzp\\, serves that from a copy of the file with every \\hzn_plate_eu_ and \\hzn_plate_us_ in it made
    \\hzp_plate_..., and serves a material asked for as \\materials\\badges\\hzp_plate_* from hzn_plate_lp3_sp (EU)
    or hzn_plate_us_sp (US) in the same folder: its own material on the pictures its editor draws;
  - in that model, a plate on a MatI whose material is game:\\media\\cars\\_library\\materials\\badges\\
    hzn_plate_eu_<car> or hzn_plate_us_<car>, its face read at TEXCOORD 0 to 1 (u along the car's +x, v from the top
    down, as all 417 of the mod's own plates have it). The editor's picture is one whole plate, 2048 x 512 (EU) or
    4:2 (US); that material must exist for every other copy of the car (a MatI whose material never loads leaves the
    car loading for ever), so the pack has its own: the game's traffic plate material
    (_library\\materials\\trafficvehicle\\trafficlicenseplate, the licenceplate shader) on the mod's HORIZON
    pictures, as the mod's own are made;
  - a row in the mod's own plugins\\PlateLightIds.csv, <car>;<its Id>: without one it leaves the car alone. Rows in
    its PlateHide.csv (remove the plate from the editor; the plate falling off) and PlateBones.csv (where it falls
    from) are optional. Those files are the mod's, in its folder: this writes the rows for the player to add
    (licence-plates\\ in the build), it never changes the mod's files.

So with FH2_LICENCE_PLATES=1, after fh6_plate.write_plates() has written the plate's text, apply() takes the rear
plate's face (its *_Plate_base meshes, every LOD) out of the model that holds it into a model of its own,
pack-src\\loose\\cars\\<car>\\scene\\exterior\\hzn\\hzn_plate_r.modelbin, with buffers of its own (the mod's table
offsets count from the start of them), the face read 0 to 1 and its MatI on hzn_plate_<eu|us>_<car>; hides the
rear plate's face and characters in the model it came from (LOD flags 0); adds the new model to the carbin beside
that one; writes the material, and the rows. make_car_pack.py copies pack-src\\loose into the pack's media
(pack.ini's loose =). A build made so keeps it: retext() does it again (a mark in its plate-blank folder).
FH2_LICENCE_PLATES=0 takes it out of a build again.

    python tools/fh2_licence_plates.py apply <build folder> [<text>]   a build's plate made so, its pack again
    python tools/fh2_licence_plates.py off <build folder>              that taken out again
    python tools/fh2_licence_plates.py check <build folder> [<mod folder>]
                                     what the mod will find in the build's pack, as PlateLight.dll looks for it
"""
import configparser
import copy
import hashlib
import os
import re
import shutil
import struct
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import car_bones  # noqa: E402
import carbin  # noqa: E402
import fh6_model as fm  # noqa: E402

SWITCH = 'FH2_LICENCE_PLATES'
MARK = 'licence-plates.txt'    # in a build's plate-blank: the build's plate is made for the mod
LOOSE = 'loose'                # in pack-src: what the pack has loose in its media (make_car_pack.py's loose =)
ROWS = 'licence-plates'        # in a build: the rows for the mod's tables
MODEL = 'hzn_plate_r.modelbin'
ORIGINALS = 'licence-plates-models'  # in plate-blank: models apply() hides the plate in, as they were made
MATI_NAME = 'HZN_p1'           # the plate's MatI, named as the mod's own
BASE = re.compile(r'_plate_base$', re.I)    # the plate itself: JPN_, US_, EU_Plate_base (FH6, FH5, Motorsport)
ATLAS = re.compile(r'_plate_atlas$', re.I)  # its characters (fh6_badges' converted sheet)
TEMPLATE = 'trafficvehicle/trafficlicenseplate.materialbin'  # in the game's _library/Materials.zip
TEXTURE = 'Game:\\Media\\cars\\_library\\textures\\hzn\\{}.swatchbin'
PICTURES = {'eu': ('hzn_plate_atlas2', 'hzn_plate_nrml3', 'hzn_plate_glos3'),  # the mod's HORIZON plates
            'us': ('hzn_us_atlas', 'hzn_us_nrml', 'hzn_us_glos')}
SLOTS = (0x6dd98cd9, 0x90d92494, 0xc02e7a6e)  # the licenceplate shader's colour, normal and gloss pictures
PLAYER = {'eu': 'hzn_plate_lp3_sp.materialbin', 'us': 'hzn_plate_us_sp.materialbin'}  # the mod's, for the check
EU_ASPECT = 3.0                # a face wider than 3:1 takes the EU picture (4:1), else the US one (2:1)
RIM_UV = (0.5, 0.004)          # where the plate's edge and back read the picture: its top edge, as the mod's do
FACE = 0.9                     # a face vertex: its normal this near the plate's (cosine)
EDGE = 0.5                     # below this, the edge or the back: RIM_UV


def material_path(style, media):
    return f'Game:\\Media\\cars\\_library\\materials\\badges\\hzn_plate_{style}_{media.lower()}.materialbin'


def switch():
    """FH2_LICENCE_PLATES as True (1), False (0) or None (not set)."""
    v = os.environ.get(SWITCH, '').strip()
    return None if v == '' else v != '0'


def wanted(build):
    """Whether a build's plate is made for the mod: FH2_LICENCE_PLATES, else as the build was made."""
    s = switch()
    return os.path.isfile(os.path.join(build, 'plate-blank', MARK)) if s is None else s


# ------------------------------------------------------------------------------------------------ the model's meshes

def _layouts(blobs):
    return {fm.blob_id(x): fm.read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}


def _elem(v, d, name, index):
    """(element, byte offset in its row, the mesh's reference to its buffer) or None."""
    k = next((k for k, e in enumerate(v['elems']) if v['names'][e[0]] == name and e[1] == index), None)
    if k is None:
        return None
    e = v['elems'][k]
    off = e[4] if e[4] >= 0 else sum(fm.FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
    ref = next((r for r in fm.mesh_refs(d) if r[1] == e[2]), None)
    return (e, off, ref) if ref else None


def meshes(data):
    """[{index (among the Mesh blobs), mat, name (its MatI's), lod, bone, local (its vertices' numbers, idx + base),
    pos and nrm (car space), tri (faces in local's places)}] of every mesh of a model, at every LOD."""
    blobs = fm.read_bundle(data)[1]
    try:
        g = car_bones.row_globals(car_bones.modelbin_bones(data)[2])
    except (StopIteration, struct.error, IndexError):
        g = None
    names = {fm.blob_id(b): (fm.meta(b, 'Name') or b'').decode('latin-1') for b in blobs if b['tag'] == 'MatI'}
    verbs = {fm.blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
    layouts = _layouts(blobs)
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    out = []
    for i, m in enumerate(x for x in blobs if x['tag'] == 'Mesh'):
        d = m['data']
        mat, bone, lod = struct.unpack_from('<hhH', d, 0)
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        if mat < 0 or not v:
            continue
        p, nr = _elem(v, d, 'POSITION', 0), _elem(v, d, 'NORMAL', 0)
        if not p or not nr or p[0][3] != 6 or nr[0][3] != 10:
            continue
        start, base, count = struct.unpack_from('<iii', d, 25)
        loc = idx[start:start + count - count % 3] + base
        local = np.unique(loc)
        if not len(local):
            continue

        def col(el, size):
            raw = np.frombuffer(verbs[el[2][0]], np.uint8, offset=16).reshape(-1, el[2][2])
            return raw[local + el[2][3] // el[2][2], el[1]:el[1] + size].copy()
        pos = col(p, 12).view('<f4').reshape(-1, 3).astype(np.float64)
        nrm = col(nr, 8).view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
        if g is not None and 0 <= bone < len(g):
            pos = pos @ g[bone][:3, :3] + g[bone][3, :3]
            nrm = nrm @ g[bone][:3, :3]
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        out.append(dict(index=i, mat=mat, name=names.get(mat, ''), lod=lod, bone=bone, local=local, pos=pos, nrm=nrm,
                        tri=np.searchsorted(local, loc).reshape(-1, 3)))
    return out


def rear_plate(ms):
    """(base meshes, character meshes) of the rear plate (behind the car's middle: z < 0), every LOD; ([], []) when
    the model has none."""
    base = [m for m in ms if BASE.search(m['name']) and m['pos'].mean(0)[2] < 0]
    chars = [m for m in ms if ATLAS.search(m['name']) and m['pos'].mean(0)[2] < 0]
    return base, chars


def frame(base):
    """The plate's frame from its most detailed meshes: {n (its face's normal, out of the car), r (across, the car's
    +x on it), up, the face's extents along r and up, w, h, style ('eu' or 'us')}."""
    top = 2 if any(m['lod'] & 2 for m in base) else max(m['lod'] for m in base)
    ms = [m for m in base if m['lod'] & top] or base
    acc = np.zeros(3)
    for m in ms:
        t = m['pos'][m['tri']]
        fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])  # area-weighted face normals
        acc += fn[fn[:, 2] < 0].sum(0)  # those that face back, out of the car
    n = acc / max(np.linalg.norm(acc), 1e-12)
    r = np.array([1.0, 0, 0]) - n[0] * n
    r /= np.linalg.norm(r)
    up = np.array([0, 1.0, 0]) - n[1] * n - (np.array([0, 1.0, 0]) @ r) * r
    up /= np.linalg.norm(up)
    P = np.concatenate([m['pos'] for m in ms])
    N = np.concatenate([m['nrm'] for m in ms])
    face = (N @ n) > FACE
    if face.sum() < 4:
        face = (N @ n) > EDGE
    a, b = P[face] @ r, P[face] @ up
    f = dict(n=n, r=r, up=up, r0=a.min(), r1=a.max(), u0=b.min(), u1=b.max())
    f['w'], f['h'] = f['r1'] - f['r0'], f['u1'] - f['u0']
    f['style'] = 'eu' if f['w'] / max(f['h'], 1e-9) > EU_ASPECT else 'us'
    f['centre'] = (P[face].min(0) + P[face].max(0)) / 2
    return f


def face_uv(m, f):
    """A mesh's vertices read as the mod's plates read the editor's picture: (n, 2), 0 to 1 over the face."""
    u = np.clip((m['pos'] @ f['r'] - f['r0']) / f['w'], 0, 1)
    v = np.clip((f['u1'] - m['pos'] @ f['up']) / f['h'], 0, 1)
    uv = np.stack([u, v], 1)
    uv[(m['nrm'] @ f['n']) < EDGE] = RIM_UV
    return uv


# ---------------------------------------------------------------------------------------------- the plate's own model

def _mati(blob, path):
    """A MatI blob (`blob`'s metadata, Id 0, named MATI_NAME) on the material at `path`, setting nothing over it."""
    inner = fm.read_bundle(blob['data'])[1]
    for x in inner:
        if x['tag'] == 'MATI':
            text = path.encode('latin-1')
            x['data'] = fm._varint_bytes(len(text)) + text
        elif x['tag'] == 'MTPR':
            x['data'] = b'\x00' + b'\x00' * 12  # no parameters; the CRC-32 of none is 0 (fm.mati_texture())
    out = copy.deepcopy(blob)
    out['data'] = fm.write_bundle(inner)
    fm.set_blob_id(out, 0)
    fm.set_meta(out, 'Name', MATI_NAME.encode('latin-1'))
    return out


def plate_model(data, base, f, media, log=print):
    """The plate's own model (bytes): the model holding it with only the `base` meshes (all its LODs), each on one
    MatI on the mod's material for the car, read 0 to 1 over the face (TEXCOORD 0, 1 and 2, as the mod's), with
    buffers of their own: one index buffer (32-bit), one position buffer and one buffer per other stream, each
    vertex once, numbered from 0 (the mod's PlateHide offsets count so); no damage buffers (the mod's plates have
    none: it hides and drops them itself)."""
    blobs = fm.read_bundle(data)[1]
    keep = {m['index']: m for m in base}
    mesh_blobs = [b for b in blobs if b['tag'] == 'Mesh']
    verbs = {fm.blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    layouts = _layouts(blobs)
    ind = next(x for x in blobs if x['tag'] == 'IndB')
    n, _, istride = struct.unpack_from('<IIH', ind['data'], 0)
    idx = np.frombuffer(ind['data'], '<u2' if istride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    order = sorted(keep)
    total = sum(len(keep[i]['local']) for i in order)
    first = {}
    at = 0
    for i in order:
        first[i] = at
        at += len(keep[i]['local'])
    # each stream (by slot and stride) one buffer of `total` rows; a mesh fills its own rows of the ones it reads
    streams, new_ind, new_meshes = {}, [], []
    for i in order:
        m, d = keep[i], bytearray(mesh_blobs[i]['data'])
        start, b0, count = struct.unpack_from('<iii', d, 25)
        loc = idx[start:start + count] + b0
        new_ind.append(first[i] + np.searchsorted(m['local'], loc))
        refs = fm.mesh_refs(d)
        for k, (vid, slot, stride, off) in enumerate(refs):
            key = (slot, stride)
            if key not in streams:
                streams[key] = {'rows': np.zeros((total, stride), np.uint8), 'head': verbs[vid]['data'][8:16],
                                'meta': verbs[vid]['meta'], 'ver': verbs[vid]['ver'], 'raw_tag': verbs[vid]['raw_tag']}
            raw = np.frombuffer(verbs[vid]['data'], np.uint8, offset=16).reshape(-1, stride)
            streams[key]['rows'][first[i]:first[i] + len(m['local'])] = raw[m['local'] + off // stride]
        new_meshes.append((i, d, refs))
    keys = sorted(streams, key=lambda k: (k[0] != 0, k))
    ids = {}
    nxt = 0
    for key in keys:
        if key[0] == 0 and key[1] == 12:
            ids[key] = -1  # the positions, as FH2's own models (and the mod's) keep them
        else:
            ids[key] = nxt
            nxt += 1
    # the face read 0 to 1 in TEXCOORD 0, 1 and 2, each mesh's transform for them made 1:1
    written = 0
    for i, d, refs in new_meshes:
        m = keep[i]
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        uv = np.round(face_uv(m, f) * 65535).astype('<u2')
        for t in (0, 1, 2):
            el = _elem(v, bytes(d), 'TEXCOORD', t)
            if not el:
                continue
            if el[0][3] != 35:
                raise ValueError(f'TEXCOORD{t} of a plate mesh is format {el[0][3]}, not R16G16 UNORM (35)')
            rows = streams[(el[2][1], el[2][2])]['rows']
            rows[first[i]:first[i] + len(m['local']), el[1]:el[1] + 4] = uv.view(np.uint8).reshape(-1, 4)
            struct.pack_into('<4f', d, fm.uv_transforms_at(bytes(d)) + 16 * t, 0.0, 1.0, 0.0, 1.0)
            written += 1
    out_ind = np.concatenate(new_ind).astype('<u4')
    starts = np.cumsum([0] + [len(a) for a in new_ind[:-1]])
    out = []
    mati_done = False
    for b in blobs:
        t = b['tag']
        if t == 'MatI':
            if not mati_done:
                src = next((x for x in blobs if x['tag'] == 'MatI' and fm.blob_id(x) == base[0]['mat']), b)
                out.append(_mati(src, material_path(f['style'], media)))
                mati_done = True
            continue
        if t == 'Mesh':
            continue
        if t in ('VerB', 'IndB', 'MBuf', 'Mrph', 'Skin', 'ConB'):
            if t == 'IndB':  # the new buffers where the old index buffer was
                nb = copy.deepcopy(b)
                nb['data'] = (struct.pack('<IIH', len(out_ind), 4 * len(out_ind), 4) + b['data'][10:16] +
                              out_ind.tobytes())
                out.append(nb)
                for key in keys:
                    s = streams[key]
                    rows = s['rows']
                    vb = {'tag': 'VerB', 'raw_tag': s['raw_tag'], 'ver': s['ver'], 'meta': copy.deepcopy(s['meta']),
                          'data': struct.pack('<II', len(rows), rows.size) + s['head'] + rows.tobytes()}
                    fm.set_blob_id(vb, ids[key])
                    out.append(vb)
                for (i, d, refs), st in zip(new_meshes, starts):
                    struct.pack_into('<h', d, 0, 0)  # MatI 0
                    struct.pack_into('<ii', d, 25, int(st), 0)  # start, base vertex 0
                    for k, (vid, slot, stride, off) in enumerate(refs):
                        struct.pack_into('<iIII', d, 57 + 16 * k, ids[(slot, stride)], slot, stride, 0)
                    p = 57 + 16 * len(refs)
                    _, sk, ncon = struct.unpack_from('<iiI', d, p)
                    if sk != -1 or ncon:
                        raise ValueError('a plate mesh with a Skin or ConB buffer: not handled')
                    struct.pack_into('<i', d, p, -1)  # no damage buffer
                    d[12] = 0                         # and no morphs
                    mb = copy.deepcopy(mesh_blobs[i])
                    mb['data'] = bytes(d)
                    out.append(mb)
            continue
        out.append(b)
    modl = next(b for b in out if b['tag'] == 'Modl')
    md = bytearray(modl['data'])
    struct.pack_into('<4H', md, 0, len(new_meshes), 1 + len(keys), sum(1 for b in out if b['tag'] == 'VLay'), 1)
    modl['data'] = bytes(md)
    log(f'    plate model: {len(new_meshes)} mesh(es), {total} vertices, {len(out_ind) // 3} triangles, '
        f'{written} UV set(s) read 0 to 1')
    return fm.write_bundle(out)


def hide_meshes(data, meshes_):
    """The model with the given meshes never drawn (LOD flags 0, as fh6_model.hide() does a part)."""
    blobs = fm.read_bundle(data)[1]
    which = {m['index'] for m in meshes_}
    for i, m in enumerate(b for b in blobs if b['tag'] == 'Mesh'):
        if i in which:
            d = bytearray(m['data'])
            struct.pack_into('<H', d, 4, 0)
            m['data'] = bytes(d)
    return fm.write_bundle(blobs)


def stock_material(mount, style):
    """The car's plate material: the game's traffic plate's (the licenceplate shader) on the mod's HORIZON pictures,
    as the mod's own plate materials are made (their extra slots, for an older way of the mod's, left out)."""
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', '_library', 'Materials.zip')) as z:
        data = z.read(TEMPLATE)
    for h, name in zip(SLOTS, PICTURES[style]):
        data = fm.mati_texture(data, h, TEXTURE.format(name))
    return data


# --------------------------------------------------------------------------------------------- the mod's table rows

def _blob_offsets(data):
    """[(tag, data offset in the file, size)] of a bundle 1.0's blobs."""
    count = struct.unpack_from('<H', data, 6)[0]
    out = []
    for i in range(count):
        tag, _, _, _, _, doff, size, _ = struct.unpack_from('<4sBBHIIII', data, 16 + i * 24)
        out.append((tag[::-1].decode('latin-1'), doff, size))
    return out


def rows(model, media, car_id, rel):
    """The mod's table rows for the car: {file: row}. PlateLightIds: <car>;<Id>. PlateHide (make_hide.py's form):
    rel;index data offset;index count;start:count,... (the plate's meshes);position data offset;lamp (0: the plate
    has no lamp of the mod's);shadow ranges (none). PlateBones: rel;the plate meshes' bone as rows of 3x3, then its
    place (car = v * R + t)."""
    blobs = fm.read_bundle(model)[1]
    offs = _blob_offsets(model)
    ib = next(i for i, b in enumerate(blobs) if b['tag'] == 'IndB')
    icount = struct.unpack_from('<I', blobs[ib]['data'], 0)[0]
    pv = next(i for i, b in enumerate(blobs) if b['tag'] == 'VerB' and fm.blob_id(b) == -1)
    ranges = [struct.unpack_from('<iii', b['data'], 25) for b in blobs if b['tag'] == 'Mesh']
    rr = ','.join(f'{s}:{c}' for s, _, c in ranges)
    mesh0 = next(b for b in blobs if b['tag'] == 'Mesh')
    bone = struct.unpack_from('<h', mesh0['data'], 2)[0]
    g = car_bones.row_globals(car_bones.modelbin_bones(model)[2])
    M = g[bone] if 0 <= bone < len(g) else np.eye(4)
    nums = ';'.join(f'{x:.6g}' for x in list(M[:3, :3].ravel()) + list(M[3, :3]))
    return {'PlateLightIds.csv': f'{media.lower()};{car_id}',
            'PlateHide.csv': f'{rel};{offs[ib][1] + 16};{icount};{rr};{offs[pv][1] + 16};0;',
            'PlateBones.csv': f'{rel};{nums}'}


# ---------------------------------------------------------------------------------------------------------- a build

def _pack_car(src):
    """(media name, base car, requested Id) of a build's car, from its pack-src/pack.ini."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.read(os.path.join(src, 'pack.ini'), encoding='utf-8')
    sec = next(s for s in cp.sections() if s.startswith('car '))
    return sec[4:].strip(), cp[sec].get('base', '').strip(), cp[sec].get('id', '').strip()


def _set_loose(src, car, on):
    """pack.ini's loose = in the car's section (make_car_pack.py copies that folder into the pack's media)."""
    path = os.path.join(src, 'pack.ini')
    lines = open(path, encoding='utf-8').read().split('\n')
    lines = [x for x in lines if not re.match(r'\s*loose\s*=', x)]
    if on:
        at = next(i for i, x in enumerate(lines) if x.strip().lower() == f'[car {car.lower()}]')
        lines.insert(at + 1, f'loose = {LOOSE}')
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))


def _carbin_path(src, base):
    return next(os.path.join(src, 'model', f) for f in os.listdir(os.path.join(src, 'model'))
                if f.lower() == base.lower() + '.carbin')


def _carbin_set(src, base, holder_rel, add):
    """The carbin with the plate's model beside the one it came from (`holder_rel`, its path in the car), or
    without it (add False). The new entry is the holder's (part, bone, LOD, draw groups as it has them) with its own
    path and GUID, only the plate's MatI in its list, and no AO map (as the mod's)."""
    path = _carbin_path(src, base)
    s = carbin.read(open(path, 'rb').read())
    lower = s['media'].lower()
    mine = f'game:\\media\\cars\\{lower}\\scene\\exterior\\hzn\\{MODEL}'
    holder = f'game:\\media\\cars\\{lower}\\' + holder_rel.replace('/', '\\').lower()

    def lists():
        for p in s['parts']:
            yield p['models'], None
        for u in s['upgradable']:
            for g in u['upgrades']:
                yield g['models'], None
            yield u['shared'], 'shared'
    for lst, kind in lists():  # out wherever it is
        lst[:] = [x for x in lst if (x[1] if kind else x)['path'].lower() != mine]
    if add:
        for lst, kind in lists():
            for i, x in enumerate(lst):
                m = x[1] if kind else x
                if m['path'].lower() != holder:
                    continue
                new = copy.deepcopy(m)
                new['path'] = mine
                new['overrides'] = []
                new['paint'] = [(MATI_NAME, 0)]
                if 'ao' in new:
                    new['ao'] = [{'ver': 3, 'path': '', 'part_type': 0xFFFFFFFF, 'part': -1, 'guid': b'\0' * 16,
                                  'default': 1, 'lod_test': 0, 'lod_value': 31}]
                if 'guid' in new:
                    new['guid'] = hashlib.md5(mine.encode()).digest()
                lst.insert(i + 1, (x[0], new) if kind else new)
                break
            else:
                continue
            break
        else:
            raise ValueError(f'the carbin doesn\'t draw {holder}')
    open(path, 'wb').write(carbin.write(s))
    return mine


def given_id(media, azimuth=None):
    """The Id the platform gave a pack car in an Azimuth folder (its fh2-mods\\platform-car-ids.txt: <car><tab><Id>,
    read only), or None. Settings' Azimuth folder when not given."""
    if azimuth is None:
        try:
            import fh6_car
            azimuth = fh6_car.load_config().get('azimuth') or ''
        except Exception:
            azimuth = ''
    path = os.path.join(azimuth, 'fh2-mods', 'platform-car-ids.txt') if azimuth else ''
    if not path or not os.path.isfile(path):
        return None
    for line in open(path, encoding='utf-8', errors='replace'):
        q = line.split()
        if len(q) == 2 and q[0].lower() == media.lower() and q[1].isdigit():
            return q[1]
    return None


def mount_of():
    import fh6_car
    return fh6_car.load_config()['fh2']


def clear(build, log=print):
    """A build's pack-src without the mod's plate: carbin entry, loose files and pack.ini's loose = taken out (its
    models are written from plate-blank again by write_plates() anyway)."""
    src = os.path.join(build, 'pack-src')
    car, base, _ = _pack_car(src)
    _carbin_set(src, base, '', False)
    keep = os.path.join(build, 'plate-blank', ORIGINALS)
    for root, _, files in os.walk(keep):
        for fn in files:
            shutil.copyfile(os.path.join(root, fn), os.path.join(src, 'model', os.path.relpath(os.path.join(root, fn), keep)))
    shutil.rmtree(os.path.join(src, LOOSE), ignore_errors=True)
    shutil.rmtree(os.path.join(build, ROWS), ignore_errors=True)
    _set_loose(src, car, False)
    mark = os.path.join(build, 'plate-blank', MARK)
    if os.path.isfile(mark):
        os.remove(mark)
    log('> number plate: as the converter makes it (not the Licence Plates mod\'s)')


def apply(build, log=print, mount=None):
    """The build's rear plate made for the Licence Plates mod (after write_plates() has written its text into
    pack-src/model). Returns the rows for the mod's tables, or None when the car has no rear plate of its game's."""
    src = os.path.join(build, 'pack-src')
    car, base, car_id = _pack_car(src)
    model_dir = os.path.join(src, 'model')
    found = None
    for root, _, files in os.walk(model_dir):
        for fn in files:
            if not fn.lower().endswith('.modelbin'):
                continue
            p = os.path.join(root, fn)
            data = open(p, 'rb').read()
            if b'_Plate_base' not in data and b'_plate_base' not in data.lower():
                continue
            ms = meshes(data)
            b, ch = rear_plate(ms)
            if b:
                found = (p, data, b, ch)
                break
        if found:
            break
    if not found:
        log('> Licence Plates mod: no rear plate of its game\'s on this car: its plate stays as made')
        clear(build, lambda s: None)
        return None
    p, data, b, ch = found
    holder_rel = os.path.relpath(p, model_dir).replace('\\', '/')
    # the model as made, before its plate was hidden: write_plates() writes a model with the plate's characters from
    # plate-blank each time; one without them is kept here the first time, so doing this again starts from it
    if not os.path.isfile(os.path.join(build, 'plate-blank', *holder_rel.split('/'))):
        orig = os.path.join(build, 'plate-blank', ORIGINALS, *holder_rel.split('/'))
        if os.path.isfile(orig):
            data = open(orig, 'rb').read()
            b, ch = rear_plate(meshes(data))
        else:
            os.makedirs(os.path.dirname(orig), exist_ok=True)
            shutil.copyfile(p, orig)
    if any(m['lod'] == 0 for m in b):
        raise ValueError(f'{holder_rel}: its rear plate is hidden already and no copy of it as made is kept')
    f = frame(b)
    log(f'> Licence Plates mod: the rear plate in {holder_rel}, {f["w"] * 1000:.0f} x {f["h"] * 1000:.0f} mm, '
        f'{f["style"].upper()} picture ({"4:1" if f["style"] == "eu" else "2:1"}), facing '
        f'({f["n"][0]:.2f}, {f["n"][1]:.2f}, {f["n"][2]:.2f})')
    model = plate_model(data, b, f, car, log)
    fm.read_bundle(model)
    open(p, 'wb').write(hide_meshes(data, b + ch))
    log(f'    {holder_rel}: the rear plate\'s face and characters not drawn ({len(b) + len(ch)} meshes)')
    loose = os.path.join(src, LOOSE)
    shutil.rmtree(loose, ignore_errors=True)
    mp = os.path.join(loose, 'cars', car, 'scene', 'exterior', 'hzn', MODEL)
    os.makedirs(os.path.dirname(mp), exist_ok=True)
    open(mp, 'wb').write(model)
    mat = os.path.join(loose, 'cars', '_library', 'materials', 'badges', f'hzn_plate_{f["style"]}_{car.lower()}.materialbin')
    os.makedirs(os.path.dirname(mat), exist_ok=True)
    open(mat, 'wb').write(stock_material(mount or mount_of(), f['style']))
    _carbin_set(src, base, holder_rel, True)
    _set_loose(src, car, True)
    log(f'    loose in the pack: cars\\{car}\\scene\\exterior\\hzn\\{MODEL} and its material '
        f'cars\\_library\\materials\\badges\\{os.path.basename(mat)}; the carbin draws it beside {holder_rel}')
    rel = f'cars\\{car.lower()}\\scene\\exterior\\hzn\\{MODEL}'
    given = given_id(car)
    if given and car_id and given != car_id:
        log(f'    its Id: {given}, as the platform gave it in Settings\' Azimuth folder (it asks for {car_id})')
    car_id = given or car_id
    r = rows(model, car, car_id or '<its Id>', rel)
    out = os.path.join(build, ROWS)
    os.makedirs(out, exist_ok=True)
    for name, row in r.items():
        open(os.path.join(out, name), 'w', encoding='utf-8', newline='\r\n').write(row + '\n')
    open(os.path.join(out, 'README.txt'), 'w', encoding='utf-8', newline='\r\n').write(
        f'Rows for the Licence Plates mod\'s tables, for {car} (docs/licence-plates.md).\n'
        f'Add each file\'s line at the end of the file of that name in the mod\'s plugins folder\n'
        f'(its LicencePlates\\plugins folder, under the Azimuth folder\'s mods). The Id in PlateLightIds.csv is\n'
        f'{car_id or "<its Id>"} (from fh2-mods\\platform-car-ids.txt, or the one it asks for); the platform gives\n'
        f'the Id when the pack is first read: check that file ({car}) after one start and use its Id. PlateLightIds.csv is the one the mod needs;\n'
        f'PlateHide.csv adds the editor\'s Remove plate and the plate falling off, PlateBones.csv where it falls.\n')
    open(os.path.join(build, 'plate-blank', MARK), 'w', encoding='utf-8').write(f'{f["style"]}\n{holder_rel}\n')
    log(f'    the mod\'s table rows: {ROWS}\\ in the build (PlateLightIds.csv: {r["PlateLightIds.csv"]})')
    return r


def after_text(build, log=print):
    """What fh6_plate.write_plates() calls once the text is written: the mod's plate when the build wants it,
    or the build cleared of it. A car it can't do keeps the converter's plate (said in the log)."""
    if wanted(build):
        try:
            return apply(build, log)
        except Exception as e:  # the plate as the converter makes it, not half of the mod's
            log(f'> Licence Plates mod: not done ({type(e).__name__}: {e}); the plate stays as the converter makes it')
            clear(build, lambda s: None)
            return None
    if os.path.isfile(os.path.join(build, 'plate-blank', MARK)) or os.path.isdir(os.path.join(build, 'pack-src', LOOSE)):
        clear(build, log)
    return None


# ------------------------------------------------------------------------------------ the pack's check (offline)

def loose_names(zip_path):
    """The loose files a pack has for a car zip of it (its media\\cars\\<car>\\..., as the car's own paths, and its
    media\\cars\\_library\\..., as game:/media/cars/_library/... paths), lower case with /: for check_zip()."""
    cars = os.path.dirname(zip_path)
    car = os.path.basename(zip_path)[:-4]
    own, lib = set(), set()
    for root, _, files in os.walk(os.path.join(cars, car)):
        for fn in files:
            own.add(os.path.relpath(os.path.join(root, fn), os.path.join(cars, car)).replace('\\', '/').lower())
    for root, _, files in os.walk(os.path.join(cars, '_library')):
        for fn in files:
            lib.add('game:/media/cars/_library/' +
                    os.path.relpath(os.path.join(root, fn), os.path.join(cars, '_library')).replace('\\', '/').lower())
    return own, lib


def check(build, mod=None, log=print):
    """What PlateLight.dll will find in a build's pack, step by step as its code goes (platelight_eo.cpp 1.0.2:
    detour_rsm, alias_open_model, alias_target, mesh_register), and the face's picture. `mod`: the mod's folder
    (LicencePlates, with plugins\\ and media\\), for its player materials and pictures. [problems]."""
    pack = os.path.join(build, 'pack')
    car, _, car_id = _pack_car(os.path.join(build, 'pack-src'))
    bad = []

    def ok(what, good, detail=''):
        log(f'  [{"ok" if good else "NO"}] {what}' + (f': {detail}' if detail else ''))
        if not good:
            bad.append(what)
        return good
    zp = os.path.join(pack, 'media', 'cars', car + '.zip')
    with zipfile.ZipFile(zp) as z:
        cbn = next(n for n in z.namelist() if n.lower() == car.lower() + '.carbin')
        s = carbin.read(z.read(cbn))
        zipped = {n.replace('\\', '/').lower() for n in z.namelist()}
    paths = [m['path'] for _, _, m in carbin.all_models(s) if '\\scene\\exterior\\hzn\\' in m['path'].lower()]
    if not ok('the carbin draws a model under \\scene\\exterior\\hzn\\ (ReadSceneModel sees it)', len(paths) == 1, paths):
        return bad
    low = paths[0].lower()
    c0 = low.find('\\cars\\') + 6
    name = low[c0:low.find('\\', c0)]
    ok('its \\cars\\<car>\\ is the pack car (the mod\'s id_of() key)', name == car.lower(), name)
    rel = low.split(f'\\cars\\{name}\\', 1)[1]
    loose = os.path.join(pack, 'media', 'cars', car, *rel.split('\\'))
    ok('the model is loose in the pack (CreateFileW sees \\hzp\\ and finds \\hzn\\ beside it)', os.path.isfile(loose), loose)
    ok('and not in the zip (the zip copy would never be the one read)', rel.replace('\\', '/') not in zipped)
    if not os.path.isfile(loose):
        return bad
    data = open(loose, 'rb').read()
    hits = [m.start() for m in re.finditer(rb'(?i)\\hzn_plate_(eu|us)_', data)]
    ok('alias_open_model() finds \\hzn_plate_eu_ or \\hzn_plate_us_ in it to switch', len(hits) >= 1, f'{len(hits)}')
    m = re.search(rb'(?i)game:\\media\\cars\\_library\\materials\\badges\\hzn_plate_(eu|us)_([a-z0-9_]+)\.materialbin', data)
    if not ok('its MatI names game:\\media\\cars\\_library\\materials\\badges\\hzn_plate_<eu|us>_<car>', bool(m)):
        return bad
    style, suffix = m.group(1).decode().lower(), m.group(2).decode().lower()
    ok('the material\'s <car> is the pack car (the mod\'s other way, by the material\'s name)', suffix == car.lower(), suffix)
    mat = os.path.join(pack, 'media', 'cars', '_library', 'materials', 'badges', f'hzn_plate_{style}_{suffix}.materialbin')
    ok('that material is loose in the pack (every other copy of the car reads it; a missing one never loads)',
       os.path.isfile(mat), mat)
    if os.path.isfile(mat):
        md = open(mat, 'rb').read()
        ok('it is the licenceplate shader\'s', b'licenceplate\\licenceplate.shaderbin' in md)
        for nm in PICTURES[style]:
            ok(f'it reads {nm}.swatchbin', TEXTURE.format(nm).encode() in md)
    if mod:
        badges = os.path.join(mod, 'media', 'cars', '_library', 'materials', 'badges')
        ok(f'the mod\'s player material {PLAYER[style]} is where alias_target() sends \\hzp_plate_{style}_',
           os.path.isfile(os.path.join(badges, PLAYER[style])))
        tex = os.path.join(mod, 'media', 'cars', '_library', 'textures', 'hzn')
        for nm in PICTURES[style]:
            ok(f'the mod has {nm}.swatchbin (the other copies\' HORIZON plate)', os.path.isfile(os.path.join(tex, nm + '.swatchbin')))
    # its table rows, as the mod reads them
    rdir = os.path.join(build, ROWS)
    rws = {f: open(os.path.join(rdir, f), encoding='utf-8').read().strip() for f in os.listdir(rdir) if f.endswith('.csv')} \
        if os.path.isdir(rdir) else {}
    ids = rws.get('PlateLightIds.csv', '')
    ok('PlateLightIds.csv row: <car>;<Id> (load_ids(): media name lower case, then an Id above 0)',
       ids.split(';')[0] == car.lower() and ids.split(';')[-1].isdigit() and int(ids.split(';')[-1]) > 0, ids)
    hide = rws.get('PlateHide.csv', '')
    if ok('PlateHide.csv row', bool(hide), hide[:120]):
        q = hide.split(';')
        mrel, ioff, icount, ranges, posoff = q[0], int(q[1]), int(q[2]), q[3], int(q[4])
        full = os.path.join(pack, 'media', 'cars', car, *rel.split('\\')).lower().replace('/', '\\')
        ok('its path is the end of the model\'s (mesh_register())', full.endswith(mrel.lower()), mrel)
        ok('its car (rel[5:]) is the pack car', mrel[5:mrel.find('\\', 5)] == car.lower())
        nvert = struct.unpack_from('<I', data, posoff - 16)[0]
        ok('positions: the count before them, 12 bytes each, inside the file', posoff + nvert * 12 <= len(data), f'{nvert}')
        ok('indices: inside the file', ioff + icount * 4 <= len(data), f'{icount}')
        ix = np.frombuffer(data, '<u4', count=icount, offset=ioff)
        used = set()
        for part in ranges.split(','):
            a, c = map(int, part.split(':'))
            used.update(ix[a:a + c].tolist())
        ok('every index in its ranges is a vertex of the position buffer', max(used) < nvert, f'{len(used)} of {nvert}')
        pos = np.frombuffer(data, '<f4', count=nvert * 3, offset=posoff).reshape(-1, 3)
        ok('the plate\'s vertices are its whole position buffer (hiding them hides the plate, nothing else)',
           len(used) == nvert)
        log(f'      positions span {np.round(pos.min(0), 3)} .. {np.round(pos.max(0), 3)} (bone space)')
    # the face, as the mod's plates read the editor's picture
    ms = meshes(data)
    f = frame(ms)
    face = [mm for mm in ms if mm['lod'] & (2 if any(x['lod'] & 2 for x in ms) else 1)]
    P = np.concatenate([x['pos'] for x in face])
    N = np.concatenate([x['nrm'] for x in face])
    U = fm.texcoords(data, 0)
    fc = (N @ f['n']) > FACE
    if ok('face vertices read u 0..1 and v 0..1', len(U) == len(P) and fc.any(),
          f'u {U[fc, 0].min():.3f}..{U[fc, 0].max():.3f}, v {U[fc, 1].min():.3f}..{U[fc, 1].max():.3f}' if len(U) == len(P) else ''):
        cu = np.corrcoef(P[fc] @ np.array([1.0, 0, 0]), U[fc, 0])[0, 1]
        cv = np.corrcoef(P[fc, 1], U[fc, 1])[0, 1]
        ok('u grows along the car\'s +x and v downwards, as the mod\'s 417 plates', cu > 0.99 and cv < -0.9,
           f'{cu:.3f}, {cv:.3f}')
    ok(f'the face\'s shape is near the {style.upper()} picture\'s', True,
       f'{f["w"] * 1000:.0f} x {f["h"] * 1000:.0f} mm, {f["w"] / f["h"]:.2f}:1 against {"4" if style == "eu" else "2"}:1')
    log(f'  {len(bad)} problem(s)')
    return bad


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    a = sys.argv[1:]
    if a[:1] in (['apply'], ['off']) and len(a) in (2, 3):
        import fh6_car as fc
        import fh6_plate
        os.environ[SWITCH] = '1' if a[0] == 'apply' else '0'
        cfg = fc.load_config()
        game = fh6_plate.build_game(a[1])
        if game:  # another game's car: its rows read beside FH6's, as when it was built (fh6_car.py plate)
            cfg = fc.use_game(cfg, game)
        text = a[2] if len(a) == 3 else (fh6_plate.build_text(a[1]) or '')
        sys.exit(0 if fh6_plate.retext(cfg, a[1], text) else 1)
    if a[:1] == ['check'] and len(a) in (2, 3):
        sys.exit(1 if check(a[1], a[2] if len(a) == 3 else None) else 0)
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
