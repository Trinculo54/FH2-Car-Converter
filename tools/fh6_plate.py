"""The number plate's text, and what the converter's page needs to edit it (fh6_car.py, converter_page.py).

FH6 picks a plate's characters as it draws, and so do FH5 (an FH5 car's UK or US plate: fh6_badges.fh5_plate(),
its own table of characters) and Forza Motorsport (an EU or US plate: fh6_badges.fm_plate(), FH5's table); the
converter writes them into the model (fh6_model.plate_text()).
A build does that last, with write_plates() here: the models are converted with no text (--plate-later), each
model that holds a plate's characters is copied as it was made into the build's plate-blank folder, and then the
text is written. So a build's plate can be given another text without converting the car again (retext()): the
copies are read back, the new text is written and the pack is made and checked again.

preview() draws a car's plate with a text, straight on, from its game's own files (the car's plate model and the
plate's pictures), laid out as plate_text() lays it out: what the page shows while the text is typed.

    python tools/fh6_plate.py retext <build folder> <text>          a build's plate given another text
    python tools/fh6_plate.py preview <FH6 car> <text> <out.png>    the picture the page shows
"""
import contextlib
import io
import json
import os
import re
import shutil
import struct
import sys
import threading
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh6_model as fm  # noqa: E402

BLANK = 'plate-blank'  # in a build folder: the models that hold a plate's characters, as made, before the text
PLACES = 8             # the characters a plate has room for: FH6's Japanese plate, FH5's and Motorsport's
OTHER = ('fh5', 'fm')  # the games (cfg['game']) whose plates have FH5's sheet of characters and model names


def cells_of(cfg):
    """The characters the game's plate has (fm.PLATE_CELL: FH6's; fm.PLATE_CELL5: FH5's and Forza Motorsport's,
    cfg['game'] 'fh5' or 'fm')."""
    return fm.PLATE_CELL5 if cfg.get('game') in OTHER else fm.PLATE_CELL


def keys(cfg):
    """The characters the page offers for the game's plate, in the order its sheet has them."""
    rows = fm.PLATE_ROWS5 if cfg.get('game') in OTHER else fm.PLATE_ROWS
    return ''.join(ch for row in rows for ch in row if ch != ' ')


def clean(text, cells=None):
    """A text as the plate takes it: (in capitals, cut to the plate's places; the characters of it the plate
    hasn't got, which are left blank). `cells`: the plate's characters (FH6's when not given)."""
    text = (text or '').upper()[:PLACES]
    return text, sorted({c for c in text if c != ' ' and c not in (fm.PLATE_CELL if cells is None else cells)})


# ------------------------------------------------------------------------------------------- the text in a build

def _models(root):
    """The models under a folder that hold a plate's characters: their paths under it, with /."""
    out = []
    for d, _, files in os.walk(root):
        for f in files:
            if f.lower().endswith('.modelbin'):
                p = os.path.join(d, f)
                with open(p, 'rb') as fh:
                    if fm.PLATE_ATLAS.search(fh.read()):
                        out.append(os.path.relpath(p, root).replace('\\', '/'))
    return sorted(out)


def build_text(build):
    """What a build's plate reads (as write_plates() noted it), or None: a build with no plate of FH6's, or one made
    before the text was written last (its plate can't be changed without converting the car again)."""
    f = os.path.join(build, BLANK, 'text.txt')
    if not os.path.isfile(f) or not any(x.lower().endswith('.modelbin') for _, _, fs in os.walk(os.path.dirname(f))
                                        for x in fs):
        return None
    return open(f, encoding='utf-8').read()


def build_cells(build):
    """The characters a build's plate has: its models' own sheet's (fm.plate_cells()), FH6's when it has none."""
    blank = os.path.join(build, BLANK)
    for rel in _models(blank):
        with open(os.path.join(blank, *rel.split('/')), 'rb') as fh:
            cells = fm.plate_cells(fh.read())
        if cells:
            return cells
    return fm.PLATE_CELL


def build_game(build):
    """The game a build's car is from, as fh6_car.use_game() takes it: 'fm' or 'fh5' (its pack.ini's source =),
    '' for an FH6 car's or a mod car's."""
    f = os.path.join(build, 'pack-src', 'pack.ini')
    if not os.path.isfile(f):
        return ''
    m = re.search(r'^source\s*=\s*(\S+)\s*$', open(f, encoding='utf-8').read(), re.M)
    return m.group(1).lower() if m and m.group(1).lower() in OTHER else ''


def write_plates(build, text, log=print):
    """The plate's text written into a build's models (pack-src/model). The first time, each model that holds a
    plate's characters is copied as it was made into the build's plate-blank folder; after that the copies are what
    the text is written into, so this can be done again with another text. The number of models written."""
    model, blank = os.path.join(build, 'pack-src', 'model'), os.path.join(build, BLANK)
    first = not os.path.isdir(blank)
    done = 0
    for rel in _models(model if first else blank):
        path, keep = os.path.join(model, *rel.split('/')), os.path.join(blank, *rel.split('/'))
        if first:
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            shutil.copyfile(path, keep)
        said = io.StringIO()
        with open(keep, 'rb') as fh:
            data = fh.read()
        with contextlib.redirect_stdout(said):
            out = fm.write_bundle(fm.plate_text(fm.read_bundle(data)[1], text))
        fm.read_bundle(out)
        with open(path, 'wb') as fh:
            fh.write(out)
        log(f'> number plate: {rel}')
        for line in said.getvalue().splitlines():
            if line.strip():
                log('    ' + line.strip())
        done += 1
    os.makedirs(blank, exist_ok=True)
    with open(os.path.join(blank, 'text.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text)
    # the rear plate made for the Licence Plates mod, when FH2_LICENCE_PLATES=1 or the build was made so
    import fh2_licence_plates
    fh2_licence_plates.after_text(build, log)
    return done


def retext(cfg, build, text, log=print):
    """A build's plate given another text: written into its models from their copies without one, and the pack
    made and checked again (nothing is converted again). True when the pack is whole and the check found nothing."""
    import fh6_car as fc
    build = os.path.abspath(build)
    src, pack = os.path.join(build, 'pack-src'), os.path.join(build, 'pack')
    if not os.path.isfile(os.path.join(src, 'pack.ini')):
        raise SystemExit(f'{build}: not a build (no pack-src\\pack.ini in it)')
    if not os.path.isdir(os.path.join(build, BLANK)):
        raise SystemExit('This build was made before a plate could be changed afterwards: convert the car again.')
    if build_text(build) is None:
        raise SystemExit('This build\'s car has no number plate of its game\'s.')
    text, missing = clean(text.strip() or fc.plate_text(cfg), build_cells(build))
    lines = []

    def both(s):
        lines.append(s)
        log(s)
    both(f'Number plate: {text}' + (f' (the plate has no {" ".join(missing)}: left blank)' if missing else ''))
    write_plates(build, text, both)
    try:
        made = fc.run(both, 'pack', [os.path.join(HERE, 'make_car_pack.py'), cfg['fh2'], src, pack, '--fh6', fc.data6(cfg)])
    finally:
        fc.tools_end()
    bad = fc.check_pack(pack, cfg['fh2']) if made else []
    if made:
        both(f'> checked the models and FH2\'s contract (fh2_contract.py): {len(bad)} problem(s)')
        for m, why in bad:
            both(f'    {m}: {why}')
    res = os.path.join(build, 'result.json')
    was = json.load(open(res, encoding='utf-8')) if os.path.isfile(res) else {}
    checks = [f'{m}: {why}' for m, why in bad]
    failed = [f for f in was.get('failed') or [] if f not in (was.get('checks') or []) and
              f != 'the pack (make_car_pack.py)'] + checks + ([] if made else ['the pack (make_car_pack.py)'])
    both('The pack is made again with it.' if made and not bad else 'The pack wasn\'t made again whole: see above.')
    json.dump({**was, 'failed': failed, 'checks': checks}, open(res, 'w', encoding='utf-8'))
    with open(os.path.join(build, 'report.txt'), 'a', encoding='utf-8') as fh:
        fh.write('\n' + '\n'.join(lines) + '\n')
    return made and not bad


# ------------------------------------------------------------------------------------------------- the preview

_SEEN, _LOCK = {}, threading.Lock()  # preview(): plates read and drawn without their text, by file and its time
FLAT = {'gold': (0.80, 0.63, 0.22), 'metal': (0.62, 0.63, 0.65), 'dark': (0.07, 0.07, 0.075)}
LAYER = {'frame': 0, 'face': 1, 'row': 2, 'char': 3, 'bolt': 4}  # nearer the eye when two are at one depth


PLATE_MODEL = re.compile(r'platejpn')
PLATE_MODEL5 = re.compile(r'f?plate(eu|us)')  # not its lamp, bracket or maker's plate (platelight, platebracket, platemanu)


def plate_model(cfg, media):
    """The car's stock plate model: (where it is, for a cache; its bytes), or None when it has none. Read from
    the car's zip (the game's, or a mod car's). FH6's is platejpn_a; FH5's plateeu_a or plateus_a (plateushw_a on
    a few; the stock rear plate before a front one or a kit's); Forza Motorsport's are named as FH5's."""
    import fh6_car as fc
    zp = fc.fh6_zip(cfg, media)
    want = PLATE_MODEL5 if cfg.get('game') in OTHER else PLATE_MODEL
    with zipfile.ZipFile(zp) as z:
        names = [n for n in z.namelist() if want.match(fc.stem(n).lower())
                 and n.lower().endswith('.modelbin') and '__slod' not in n.lower()]
        if not names:
            return None
        names.sort(key=lambda n: (not fc.stem(n).lower().endswith('_a'), fc.stem(n).lower().startswith('f'), n.lower()))
        return (zp, os.path.getmtime(zp), names[0], cfg.get('game') or ''), z.read(names[0])


def _meshes(data):
    """A model's meshes at its top LOD: [(MatI Id, positions (n, 3) in the car's space, first UVs (n, 2), triangles
    (t, 3) into those)]. An FH6 model (Mesh 1.12, positions packed) or a converted one (Mesh 1.7)."""
    blobs = fm.read_bundle(data)[1]
    layouts = {fm.blob_id(x): fm.read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    verbs = {fm.blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    try:
        g = fm._globals(blobs)
    except (ValueError, IndexError, struct.error):
        g = []
    found = []
    for m in (x for x in blobs if x['tag'] == 'Mesh'):
        d6, ver = m['data'], tuple(m['ver'])
        d = d6 if ver == (1, 7) else fm.mesh_17(d6, ver)
        mat = struct.unpack_from('<h', d6, 0)[0] if ver == (1, 7) else fm.mesh_material_fh6(m)
        bone, flags = struct.unpack_from('<hH', d, 2)
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        start, base, count = struct.unpack_from('<iii', d, 25)
        if mat < 0 or not v or count < 3:
            continue
        tri = idx[start:start + count].reshape(-1, 3) + base
        used = np.unique(tri)
        pos = uv = None
        for k, e in enumerate(v['elems']):
            name = v['names'][e[0]]
            ref = next((r for r in fm.mesh_refs(d) if r[1] == e[2]), None)
            if ref is None or e[1] != 0 or name not in ('POSITION', 'TEXCOORD'):
                continue
            off = e[4] if e[4] >= 0 else sum(fm.FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
            raw = np.frombuffer(verbs[ref[0]], np.uint8, offset=16).reshape(-1, ref[2])
            rows = used + ref[3] // ref[2]
            if name == 'POSITION' and fm.FORMAT_SIZE.get(e[3], 4) == 8:  # FH6's: packed, with the mesh's scale
                sc, tr = (np.array(struct.unpack_from('<3f', d6, len(d6) - o)) for o in (32, 16))
                pos = raw[rows, off:off + 8].copy().view('<i2').reshape(-1, 4)[:, :3] / 32767.0 * sc + tr
            elif name == 'POSITION':
                pos = raw[rows, off:off + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
            else:
                ou, su, ov, sv = struct.unpack_from('<4f', d, fm.uv_transforms_at(d))
                uv = raw[rows, off:off + 4].copy().view('<u2').reshape(-1, 2) / 65535.0 * [su, sv] + [ou, ov]
        if pos is None:
            continue
        found.append((flags, mat, fm._car_space(pos, g, bone), uv if uv is not None else np.zeros((len(used), 2)),
                      np.searchsorted(used, tri)))
    top = min((f & -f for f, *_ in found if f), default=0)
    return [x[1:] for x in found if x[0] & top or not top]


def _read(cfg, media, data):
    """A plate model's meshes ready to draw: [{'kind' (LAYER's), 'pos', 'uv', 'tri', 'colour' (a picture as floats
    (h, w, 3), or a flat colour), 'alpha' (a picture (h, w) or None)}]."""
    import fh6_badges as fb
    blobs = fm.read_bundle(data)[1]
    pics = fb.Pictures(cfg, media)
    five, motor = cfg.get('game') == 'fh5', cfg.get('game') == 'fm'
    mats = {}
    for b in blobs:
        if b['tag'] != 'MatI':
            continue
        try:
            badge = _badge5(cfg, b) if five else _badge_fm(cfg, b) if motor else fb.fh6_badge(b['data'], cfg['fh6'])
        except (ValueError, KeyError, IndexError, struct.error):
            continue
        if badge is None:
            continue
        path, p = badge['material'], badge['pictures']
        seal = path.startswith(fb.PLATE_SEAL[0]) and fb.PLATE_SEAL[1].search(b['data'])
        metal = 'gold' if 'gold' in path else 'metal' if '/metal/' in path or 'screw' in path or 'chrome' in path else 'dark'
        colour, alpha, kind = np.array(FLAT[metal]), None, 'bolt' if metal != 'dark' else 'frame'
        # a screw head drawn on a quad: cut to its shape, in a metal's colour
        decal = '/detail/' in path or (five and not fb.plate5(path)) or (motor and fb.plate_fm(path) == 'screw')
        tint = badge['effective'].get('BaseColor_TintColorParam') if motor and decal else None
        if tint:  # a Motorsport screw's own colour (linear), as the eye sees it
            colour = np.clip(np.array(tint[:3], np.float64), 0, 1) ** (1 / 2.2)
        if fb.plate(path) or seal or decal or five or motor:
            try:
                alpha = fb._shape(pics, badge)
                im = None if seal or decal or 'basecolor' not in p else pics.image(p['basecolor'], 'RGB')
            except (ValueError, KeyError, OSError, struct.error):
                im = None
            if im is not None:
                colour = np.asarray(im, np.float64) / 255
            kind = 'bolt' if seal or decal else 'char' if 'atlas' in path else 'row' if alpha is not None else 'face'
        mats[fm.blob_id(b)] = (kind, colour, alpha)
    return [{'kind': mats[mat][0], 'pos': pos, 'uv': uv, 'tri': tri, 'colour': mats[mat][1], 'alpha': mats[mat][2],
             'cells': cells_of(cfg)} for mat, pos, uv, tri in _meshes(data) if mat in mats]


def _badge5(cfg, mati):
    """An FH5 plate model's MatI as _read() takes one: its face or characters (fb.fh5_plate()), a screw as a
    shape to cut a metal's colour to, None for the rest (the plate's shadow, which isn't converted either)."""
    import fh5_badges as b5
    import fh6_badges as fb
    path = (fm.material_path(mati) or '').lower().split('/_library/materials/')[-1]
    if fb.plate5(path):
        return fb.fh5_plate(mati['data'], cfg['fh6'])
    if path != fb.PLATE5_SCREW:
        return None
    lib = fb._fh5_side(cfg['fh6']).material(path)[1]
    k, v = lib.get(b5.crc('Alpha_Texture'), (None, ''))
    if k != 6 or not v:
        return None
    return {'material': path, 'kind': None, 'solid': False, 'effective': {},
            'pictures': {'alpha': {'path': v, 'name': v.replace('\\', '/').split('/')[-1], 'flat': False}}}


def _badge_fm(cfg, mati):
    """A Forza Motorsport plate model's MatI as _read() takes one: its face or characters (fb.fm_plate()), a screw
    (FH6's screw_ch1 read as FH6's badges are, Motorsport's own by fm_plate()), None for the rest (the plate's
    shadow, which Motorsport doesn't draw)."""
    import fh6_badges as fb
    path = (fm.material_path(mati) or '').lower().split('/_library/materials/')[-1]
    what = fb.plate_fm(path)
    if what not in ('atlas', 'base', 'screw'):
        return None
    return fb.fm_plate(mati['data'], cfg) if path.startswith('plates/') else fb.fh6_badge(mati['data'], cfg['fh6'])


def _quads(mesh):
    """A character mesh's quads: [(its triangles, as rows of mesh['tri']), ...], and each one's positions and UVs
    as plate_text() reads them (all its vertices)."""
    tri = mesh['tri']
    out = []
    for g in fm.quad_pieces(tri, np.arange(len(mesh['pos'])), mesh['pos']):
        g = np.array(g)
        out.append((np.nonzero(np.isin(tri[:, 0], g))[0], g))
    return out


def lay(mesh, text):
    """The characters of a text on a character mesh, as fm.plate_text() writes them: [(the quad's triangles (t, 3, 3),
    their UVs (t, 3, 2))] for the quads that are drawn, the text centred over the quads there are. A mesh whose
    quads don't all read one cell is given back as it is."""
    quads = _quads(mesh)
    pos, uv, tri = mesh['pos'], mesh['uv'], mesh['tri']
    cells = {tuple(np.floor(uv[g].mean(0) * 8 + 1e-6).astype(int).tolist()) for _, g in quads}
    if len(cells) != 1 or not quads:
        return [(pos[tri[t]], uv[tri[t]]) for t, _ in quads]
    cell = np.array(next(iter(cells)), np.float64) / 8
    along = sum(np.linalg.lstsq(uv[g] - uv[g].mean(0), pos[g] - pos[g].mean(0), rcond=None)[0][0] for _, g in quads)
    centre = np.array([pos[g].mean(0) for _, g in quads])
    order = np.argsort(centre @ (along / np.linalg.norm(along)))
    n = len(quads)
    chars = list(text[:n])
    move = fm.plate_even(centre, order, (n - len(chars)) / 2)
    cells = mesh.get('cells') or fm.PLATE_CELL
    out = []
    for j, q in enumerate(order):
        c = chars[j] if j < len(chars) else ' '
        if c in cells:
            t = quads[q][0]
            out.append((pos[tri[t]] + move[q], uv[tri[t]] - cell + np.array(cells[c], np.float64) / 8))
    return out


def _view(meshes):
    """How the plate is looked at: (right, up, toward the eye), from the way u and v grow over its characters (its
    face where it has none), the eye on the side the characters are of the face."""
    ref = next((m for m in meshes if m['kind'] == 'char'), None) or next((m for m in meshes if m['kind'] == 'face'), None)
    if ref is None:
        raise ValueError('no plate face or characters in the model')
    G = np.zeros((2, 3))
    for _, g in _quads(ref):
        A, B = ref['uv'][g], ref['pos'][g]
        if np.ptp(B, axis=0).max() > 1e-6 and np.ptp(A, axis=0).min() > 1e-9:
            G += np.linalg.lstsq(A - A.mean(0), B - B.mean(0), rcond=None)[0]
    right = G[0] / np.linalg.norm(G[0])
    down = G[1] - right * (G[1] @ right)
    up = -down / np.linalg.norm(down)
    toward = np.cross(right, up)
    face = [m['pos'][m['tri']] for m in meshes if m['kind'] == 'face']
    for kind in ('char', 'row', 'bolt'):
        front = [m['pos'] for m in meshes if m['kind'] == kind]
        if face and front:
            pts = np.concatenate(front)
            d = np.nanmean(_off_face(np.concatenate(face), pts[::max(1, len(pts) // 64)], right, up, toward))
            if abs(d) > 1e-5:  # NaN (no point over the face) isn't
                return right, up, toward * np.sign(d)
    return right, up, toward


def _off_face(tris, pts, right, up, toward):
    """How far in front of the face (toward) each point is, from the middle of the face's depths under it (the
    middle of a plate's front and back): (n,), NaN for a point the face isn't under."""
    X, Y, D = tris @ right, tris @ up, tris @ toward
    a = (Y[:, 1] - Y[:, 2]) * (X[:, 0] - X[:, 2]) + (X[:, 2] - X[:, 1]) * (Y[:, 0] - Y[:, 2])
    ok = np.abs(a) > 1e-12
    a = np.where(ok, a, 1.0)
    out = np.full(len(pts), np.nan)
    for i, p in enumerate(pts):
        x, y = p @ right, p @ up
        w0 = ((Y[:, 1] - Y[:, 2]) * (x - X[:, 2]) + (X[:, 2] - X[:, 1]) * (y - Y[:, 2])) / a
        w1 = ((Y[:, 2] - Y[:, 0]) * (x - X[:, 2]) + (X[:, 0] - X[:, 2]) * (y - Y[:, 2])) / a
        under = ok & (w0 >= 0) & (w1 >= 0) & (w0 + w1 <= 1)
        if under.any():
            d = (w0 * D[:, 0] + w1 * D[:, 1] + (1 - w0 - w1) * D[:, 2])[under]
            out[i] = p @ toward - (d.min() + d.max()) / 2
    return out


def _sample(img, uv):
    h, w = img.shape[:2]
    x = np.clip((uv[:, 0] % 1.0) * w, 0, w - 1).astype(int)
    y = np.clip((uv[:, 1] % 1.0) * h, 0, h - 1).astype(int)
    return img[y, x]


def _draw(img, depth, tris, uvs, colour, alpha, view, box, layer):
    """Triangles (t, 3, 3) with UVs (t, 3, 2) drawn into img (h, w, 4) and its depths, nearest the eye kept."""
    right, up, toward = view
    x0, y1, scale = box
    H, W = depth.shape
    for P, UV in zip(tris, uvs):
        sx, sy, sz = (P @ right - x0) * scale, (y1 - P @ up) * scale, P @ toward + layer * 2e-4
        xa, xb = int(max(np.floor(sx.min()), 0)), int(min(np.ceil(sx.max()) + 1, W))
        ya, yb = int(max(np.floor(sy.min()), 0)), int(min(np.ceil(sy.max()) + 1, H))
        den = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
        if xa >= xb or ya >= yb or abs(den) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
        w0 = ((sy[1] - sy[2]) * (gx - sx[2]) + (sx[2] - sx[1]) * (gy - sy[2])) / den
        w1 = ((sy[2] - sy[0]) * (gx - sx[2]) + (sx[0] - sx[2]) * (gy - sy[2])) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any():
            continue
        ys, xs = np.nonzero(inside)
        a, b, c = w0[inside], w1[inside], w2[inside]
        uu = np.stack([a * UV[0, 0] + b * UV[1, 0] + c * UV[2, 0], a * UV[0, 1] + b * UV[1, 1] + c * UV[2, 1]], 1)
        zs = a * sz[0] + b * sz[1] + c * sz[2]
        ys, xs = ys + ya, xs + xa
        ok = zs > depth[ys, xs]
        if alpha is not None:
            ok &= _sample(alpha, uu) > 0.5
        col = _sample(colour, uu)[:, :3] if colour.ndim == 3 else np.repeat(colour[None, :3], len(uu), 0)
        img[ys[ok], xs[ok], :3] = col[ok]
        img[ys[ok], xs[ok], 3] = 1.0
        depth[ys[ok], xs[ok]] = zs[ok]


def preview(cfg, media, text, width=640):
    """A PNG (bytes) of the car's stock plate reading `text`, straight on, on a clear ground; None when the car
    has no plate of its game's. Drawn at twice the width and made smaller, for smooth edges."""
    from PIL import Image
    hit = plate_model(cfg, media)
    if hit is None:
        return None
    key, data = hit
    text = clean(text, cells_of(cfg))[0]
    with _LOCK:
        if key not in _SEEN:
            meshes = _read(cfg, media, data)
            view = _view(meshes)
            pts = np.concatenate([m['pos'] for m in meshes])
            x, y = pts @ view[0], pts @ view[1]
            pad = 0.004
            W = int(width) * 2
            scale = W / (x.max() - x.min() + 2 * pad)
            H = int(np.ceil((y.max() - y.min() + 2 * pad) * scale))
            box = (x.min() - pad, y.max() + pad, scale)
            img, depth = np.zeros((H, W, 4)), np.full((H, W), -1e9)
            for m in meshes:
                if m['kind'] != 'char':
                    _draw(img, depth, m['pos'][m['tri']], m['uv'][m['tri']], m['colour'], m['alpha'], view, box,
                          LAYER[m['kind']])
            _SEEN.clear()  # one plate kept: the page shows one car at a time
            _SEEN[key] = (meshes, view, box, img, depth)
        meshes, view, box, img, depth = _SEEN[key]
        img, depth = img.copy(), depth.copy()
    for m in meshes:
        if m['kind'] == 'char':
            for P, UV in lay(m, text):
                _draw(img, depth, P, UV, m['colour'], m['alpha'], view, box, LAYER['char'])
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), 'RGBA')
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, 'PNG')
    return out.getvalue()


def main():
    import fh6_car as fc
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    a = sys.argv[1:]
    cfg = fc.load_config()
    if a[:1] == ['retext'] and len(a) == 3:
        sys.exit(0 if retext(cfg, a[1], a[2]) else 1)
    if a[:1] == ['preview'] and len(a) == 4:
        png = preview(cfg, fc.find_car(cfg, a[1])['media'], a[2])
        if png is None:
            sys.exit(f'{a[1]}: no number plate of FH6\'s')
        with open(a[3], 'wb') as fh:
            fh.write(png)
        print(f'{a[3]}: {len(png)} bytes')
        return
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
