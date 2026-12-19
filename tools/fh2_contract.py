"""FH2's contract for a car: the rules the game holds a car's files and database rows to, read from the game's
code (docs/fh2-cars.md says where each is) and checked against every stock car.

    python fh2_contract.py stock [--fh2 <Mount>] [--limit N]     every rule over FH2's own cars
    python fh2_contract.py pack <built pack folder> [--fh2 <Mount>]   a built pack: its car zips, and its SQL run
                                                                       into a copy of the stock database

Each rule says what the game does when it's broken:
  crash   the game stops
  hang    the car never finishes loading (the preview stays empty; nothing in the game marks a car model failed)
  broken  the car loads, but the game reads made-up numbers (a missing row reads as INT_MAX / FLT_MAX)
  look    the car loads and drives; something draws wrong or is left out
  note    stock cars break it too; reported, not counted
A rule holds on every stock car unless its text names the exceptions."""
import argparse
import collections
import configparser
import glob
import io
import os
import re
import shutil
import sqlite3
import struct
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import carbin  # noqa: E402
import fh6_model as fm  # noqa: E402
import swatchbin  # noqa: E402

BUFFERS = ('IndB', 'VerB', 'ConB', 'MBuf', 'Skin')
# blob versions every stock car model has; the loaders have no upper bound, so another version is read as this one
VERSIONS = {'Modl': (1, 1), 'Mesh': (1, 7), 'VLay': (1, 1), 'Skel': (0, 0), 'IndB': (1, 0), 'VerB': (1, 0),
            'ConB': (1, 0), 'MBuf': (1, 0), 'Skin': (1, 0)}
SEVERITY = ('crash', 'hang', 'broken', 'look', 'note')

# the game's 43 upgrade tables (part enums, game+0x2e797f0), each keyed by the car, its engine, drivetrain, body or motor
ENUMS = ['List_UpgradeEngine', 'List_UpgradeDrivetrain', 'List_UpgradeCarBody', 'List_UpgradeMotor', 'List_UpgradeBrakes',
         'List_UpgradeSpringDamper', 'List_UpgradeAntiSwayFront', 'List_UpgradeAntiSwayRear',
         'List_UpgradeTireCompound', 'List_UpgradeRearWing', 'List_UpgradeRimSizeFront', 'List_UpgradeRimSizeRear',
         'List_UpgradeEngineCamshaft', 'List_UpgradeEngineValves', 'List_UpgradeEngineDisplacement',
         'List_UpgradeEnginePistonsCompression', 'List_UpgradeEngineFuelSystem', 'List_UpgradeEngineIgnition',
         'List_UpgradeEngineExhaust', 'List_UpgradeEngineIntake', 'List_UpgradeEngineFlywheel',
         'List_UpgradeEngineManifold', 'List_UpgradeEngineRestrictorPlate', 'List_UpgradeEngineOilCooling',
         'List_UpgradeEngineTurboSingle', 'List_UpgradeEngineTurboTwin', 'List_UpgradeEngineTurboQuad',
         'List_UpgradeEngineCSC', 'List_UpgradeEngineDSC', 'List_UpgradeEngineIntercooler',
         'List_UpgradeDrivetrainClutch', 'List_UpgradeDrivetrainTransmission', 'List_UpgradeDrivetrainDriveline',
         'List_UpgradeDrivetrainDifferential', 'List_UpgradeCarBodyFrontBumper', 'List_UpgradeCarBodyRearBumper',
         'List_UpgradeCarBodyHood', 'List_UpgradeCarBodySideSkirt', 'List_UpgradeCarBodyTireWidthFront',
         'List_UpgradeCarBodyTireWidthRear', 'List_UpgradeCarBodyWeight', 'List_UpgradeCarBodyChassisStiffness',
         'List_UpgradeMotorParts']
KEY = ['Ordinal'] * 12 + ['EngineID'] * 18 + ['DrivetrainID'] * 4 + ['CarBodyID'] * 8 + ['MotorID']
ASPIRATION = (21, 24, 25, 26, 27, 28)  # manifold, turbos, superchargers: the physics keeps the first of 24..28, 21
UNKNOWN_DEFAULT = 'game:/media/materials/default.materialbin'


def norm(p):
    return p.replace('\\', '/').lower()


# ---------------------------------------------------------------------------------------------- the game's files

class GameFiles:
    """What a game:\\ path finds: a loose file under the Mount's media, or an entry of the zip the game mounts as a
    folder (media\\cars\\_library\\Textures.zip is media\\cars\\_library\\Textures\\); the car's own files from its zip."""

    def __init__(self, mount):
        self.mount = mount
        self.media = os.path.join(mount, 'media')
        self._zips = {}
        self.packs = []  # packs' media folders, read before the game's (a pack's loose files: pack.ini's loose =)

    def _zip_names(self, zp):
        if zp not in self._zips:
            try:
                with zipfile.ZipFile(zp) as z:
                    self._zips[zp] = {norm(n) for n in z.namelist()}
            except (OSError, zipfile.BadZipFile):
                self._zips[zp] = set()
        return self._zips[zp]

    def exists(self, path, car=None, car_names=None):
        """True / False, or None for a path outside game:\\media."""
        p = norm(path)
        if not p.startswith('game:/media/'):
            return None
        rest = p[len('game:/media/'):]
        if car and rest.startswith(f'cars/{car.lower()}/'):
            return rest[len(f'cars/{car.lower()}/'):] in (car_names or set())
        if any(os.path.isfile(os.path.join(m, rest)) for m in self.packs + [self.media]):
            return True
        parts = rest.split('/')
        for i in range(len(parts) - 1, 0, -1):
            zp = os.path.join(self.media, *parts[:i]) + '.zip'
            if os.path.isfile(zp):
                return '/'.join(parts[i:]) in self._zip_names(zp)
        return False


# ------------------------------------------------------------------------------------------------------ findings

class Report:
    def __init__(self):
        self.found = []  # (severity, rule, where, detail)
        self.checked = collections.Counter()

    def check(self, rule, sev, ok, where, detail=''):
        self.checked[(sev, rule)] += 1
        if not ok:
            self.found.append((sev, rule, where, detail))
        return ok

    def failed(self, sev=None):
        return [f for f in self.found if sev is None or f[0] == sev]

    def summary(self, limit=4):
        out = []
        by = collections.defaultdict(list)
        for f in self.found:
            by[(f[0], f[1])].append(f)
        for (sev, rule), n in sorted(self.checked.items(), key=lambda kv: (SEVERITY.index(kv[0][0]), kv[0][1])):
            bad = by.get((sev, rule), [])
            out.append(f'{"ok  " if not bad else "FAIL"} {sev:6s} {rule}: {n - len(bad)}/{n}')
            for _, _, where, detail in bad[:limit]:
                out.append(f'         {where}: {detail}')
            if len(bad) > limit:
                out.append(f'         ... {len(bad) - limit} more')
        return '\n'.join(out)


# ------------------------------------------------------------------------------------------------------ the models

def check_model(r, where, data, carbin_bones=None):
    """A modelbin against the model loader (game+0x13F1D70) and the rules every stock model holds."""
    if not r.check('model file isn\'t empty', 'crash', len(data) > 0, where):
        return
    if not r.check('model is a Grub 1.0 bundle (the loader reads no other)', 'crash',
                   data[:4] == b'burG' and data[4:6] == b'\x01\x00', where, data[:6].hex()):
        return
    try:
        _, blobs = fm.read_bundle(data)
    except Exception as e:
        r.check('model bundle reads', 'crash', False, where, str(e))
        return
    tags = collections.Counter(b['tag'] for b in blobs)
    modl = [b for b in blobs if b['tag'] == 'Modl']
    r.check('exactly one Modl blob (looked up unchecked)', 'crash', len(modl) == 1, where, len(modl))
    r.check('a Skel blob (looked up unchecked)', 'crash', tags['Skel'] >= 1, where)
    if len(modl) != 1:
        return
    m = modl[0]['data']
    if not r.check('Modl data is 14 bytes or more', 'crash', len(m) >= 14, where, len(m)):
        return
    nmesh, nbuf, nlay, nmat = struct.unpack_from('<4H', m, 0)
    have = (tags['Mesh'], sum(tags[t] for t in BUFFERS), tags['VLay'], tags['MatI'])
    r.check('Modl counts (meshes, buffers, layouts, MatIs) as the bundle has (more: heap overflow; fewer: the model '
            'never loads)', 'crash', (nmesh, nbuf, nlay, nmat) == have, where, f'Modl {(nmesh, nbuf, nlay, nmat)}, '
            f'bundle {have}')
    r.check('no ILay blobs (read unbounded into the layout array)', 'crash', tags['ILay'] == 0, where, tags['ILay'])
    for b in blobs:
        want = VERSIONS.get(b['tag'])
        if want:
            r.check(f'{b["tag"]} version {want[0]}.{want[1]} (read as that whatever it says)', 'crash',
                    b['ver'] == want, where, f'{b["tag"]} {b["ver"]}')
    mat_ids = [fm.blob_id(b) for b in blobs if b['tag'] == 'MatI']
    r.check('MatI Ids 0..n-1', 'hang', sorted(mat_ids) == list(range(len(mat_ids))), where, mat_ids[:8])
    ids = collections.defaultdict(set)
    counts = {}
    for b in blobs:
        if b['tag'] in BUFFERS:
            ids[b['tag']].add(fm.blob_id(b))
            d = b['data']
            if len(d) < 16:
                r.check('buffer has its 16-byte header', 'crash', False, where, b['tag'])
                continue
            cnt, nbytes, stride = struct.unpack_from('<IIH', d, 0)
            r.check('buffer byte size fits its data (the D3D buffer is made from it unchecked)', 'crash',
                    nbytes <= len(d) - 16, where, f'{b["tag"]} {nbytes} > {len(d) - 16}')
            if b['tag'] in ('VerB', 'IndB'):
                r.check('VerB/IndB count x stride = byte size', 'crash', cnt * stride == nbytes, where,
                        f'{b["tag"]} {cnt}x{stride} != {nbytes}')
            if b['tag'] == 'IndB':
                counts[fm.blob_id(b)] = cnt
    for t in BUFFERS:
        r.check(f'{t} Ids unique', 'crash', len(ids[t]) == tags[t], where)
    skel = next((b for b in blobs if b['tag'] == 'Skel'), None)
    bones = fm.read_skel(skel['data']) if skel else []
    morph = 0
    for b in blobs:
        if b['tag'] != 'Mesh' or b['ver'] != (1, 7):
            continue
        d = b['data']
        mat, bone = struct.unpack_from('<hh', d, 0)
        skin_n, morph_n = d[11], d[12]
        morph = max(morph, morph_n)
        r.check('a mesh\'s material is a MatI Id or -1', 'look', mat == -1 or mat in mat_ids, where, mat)
        r.check('a mesh\'s bone is in the skeleton', 'crash', -1 <= bone < len(bones), where, f'{bone}/{len(bones)}')
        ib = struct.unpack_from('<i', d, 17)[0]
        r.check('a mesh\'s IndB Id is a blob\'s', 'crash', ib in ids['IndB'], where, ib)
        start, _, icount = struct.unpack_from('<iiI', d, 25)
        r.check('a mesh\'s indices are in its IndB', 'crash', start + icount <= counts.get(ib, 0), where,
                f'{start}+{icount} > {counts.get(ib, 0)}')
        lay = struct.unpack_from('<I', d, 49)[0]
        r.check('a mesh\'s vertex layout is in the model\'s list', 'hang', lay < nlay, where, f'{lay}/{nlay}')
        nref = struct.unpack_from('<I', d, 53)[0]
        p = 57
        for _ in range(nref):
            rid = struct.unpack_from('<i', d, p)[0]
            r.check('a mesh\'s VerB Ids are blobs\'', 'crash', rid in ids['VerB'], where, rid)
            p += 16
        mb, sk, ncon = struct.unpack_from('<iiI', d, p)
        r.check('a mesh\'s MBuf Id is a blob\'s', 'crash', mb == -1 or mb in ids['MBuf'], where, mb)
        r.check('a mesh\'s Skin Id is a blob\'s', 'crash', sk == -1 or sk in ids['Skin'], where, sk)
        r.check('morph count > 0 exactly when the mesh has damage buffers (MBuf)', 'crash',
                (morph_n > 0) == (mb != -1), where, f'morphs {morph_n}, MBuf {mb}')
        r.check('skin count > 0 exactly when the mesh has a Skin buffer', 'crash', (skin_n > 0) == (sk != -1), where)
        p += 12 + 4 * ncon
        r.check('a Mesh 1.7 blob is as long as its layout says', 'crash', p + 84 == len(d), where, f'{p + 84} vs {len(d)}')
    r.check('morphs on any mesh: a Mrph blob (looked up unchecked: the Panda crash)', 'crash',
            morph == 0 or tags['Mrph'] > 0, where)
    if carbin_bones is not None and bones:
        names = [n for n, _, _ in bones]
        r.check('the model\'s skeleton is the car\'s (same bones, same order)', 'look', names == carbin_bones[:len(names)]
                or names == carbin_bones, where, f'{len(names)} bones')
    return blobs


def check_materials(r, where, blobs, files, car, car_names):
    """Each MatI's material: its .materialbin must load (an instance whose parent never loads is never ready: the car
    never finishes loading). Its textures: a missing one binds black, so a look rule; stock cars have 1,630 missing."""
    for b in blobs:
        if b['tag'] != 'MatI':
            continue
        if not b['data']:  # an empty MatI ("ErrorShader", on stock cars too): no material asked for
            continue
        path = fm.material_path(b)
        label = f'{(fm.meta(b, "Name") or b"").decode("latin-1").strip(chr(0))}: {path}'
        if path == UNKNOWN_DEFAULT:
            r.check('a MatI names game:\\media\\materials\\default.materialbin (not in the game\'s files; the stock '
                    'Veyron SS has one: whether it loads is an open question)', 'note', False, where, label)
            continue
        ok = files.exists(path, car, car_names) if path else False
        r.check('every MatI names a .materialbin that exists', 'hang', ok is not False, where, label)
        for t in set(re.findall(rb'game:\\[ -~]+?\.swatchbin', b['data'], re.I)):
            p = norm(t.decode('latin-1'))
            if not p.startswith('game:/media/cars/') or '/_library/' in p:
                continue
            ok = files.exists(p, car, car_names)
            if p.startswith(f'game:/media/cars/{car.lower()}/'):
                r.check('a MatI\'s texture in the car\'s own folder exists (else drawn black)', 'look', ok is not False,
                        where, p)
            else:
                r.check('a MatI\'s texture in another car\'s folder exists (3 stock ones don\'t)', 'note',
                        ok is not False, where, p)


def check_texture(r, where, data):
    if not r.check('texture file is 16 bytes or more (the game crashed on an empty one)', 'crash', len(data) >= 16, where,
                   len(data)):
        return
    try:
        swatchbin._fh2_checked(data)
        ok, why = True, ''
    except Exception as e:
        ok, why = False, str(e)
        if 'cube or array' in why:  # its layout isn't known here (6 in the game: none a car's own colour map)
            return
    r.check('texture is a Grub 1.0 TXCB 2.0 whose data size is what its header says (the game reads it raw, '
            'unchecked)', 'look', ok, where, why)


# ------------------------------------------------------------------------------------------------------ the car zip

def check_zip(r, zpath, files, base_library=frozenset()):
    """A car zip: its carbin (game+0x11AECB0), the files the car scene asks for (game+0x117DC10), every model and
    texture, and every game:\\ path its files name. base_library: library paths the base car's own files name (a
    copy inherits them; the game loads the stock car with them)."""
    media = os.path.basename(zpath)[:-4]
    loose = loose_files(zpath)
    with zipfile.ZipFile(zpath) as z:
        infos = z.infolist()
        names = {norm(i.filename) for i in infos}
        names |= set(loose)  # the pack's loose files in the car's folder are read where the zip's would be
        for i in infos:
            r.check('no 0-byte file in the car zip', 'crash', i.file_size > 0 or i.is_dir(), f'{media}:{i.filename}')
        cbs = [i.filename for i in infos if i.filename.lower().endswith('.carbin')]
        r.check('one carbin, named <media name>.carbin', 'hang',
                len(cbs) == 1 and norm(cbs[0]) == f'{media.lower()}.carbin', media, cbs)
        for need, sev in (('locators.xml', 'look'), ('lights.bin', 'look'), ('lightpresets.bin', 'look'),
                          (f'animations/{media.lower()}.gsf', 'look')):
            r.check(f'the zip has {need.replace(media.lower(), "<media>")}', sev, need in names, media)
        cb, bones = None, None
        if len(cbs) == 1:
            try:
                cb = carbin.read(z.read(cbs[0]))
            except BaseException as e:
                r.check('carbin reads to its last byte', 'hang', False, media, str(e))
        if cb:
            r.check('carbin\'s media name is the zip\'s', 'hang', cb['media'].lower() == media.lower(), media, cb['media'])
            sk = cb['skeleton']
            r.check('carbin skeleton is a .modelbin that exists', 'hang',
                    sk.lower().endswith('.modelbin') and files.exists(sk, media, names) is True, media, sk)
            r.check('carbin skeleton\'s .gr2 exists', 'hang', files.exists(sk[:-9] + '.gr2', media, names) is True, media)
            rel = norm(sk).split(f'/{media.lower()}/', 1)[-1]
            if rel in names:
                sb = fm.read_bundle(z.read(next(i.filename for i in infos if norm(i.filename) == rel)))[1]
                skel = next((b for b in sb if b['tag'] == 'Skel'), None)
                bones = [n for n, _, _ in fm.read_skel(skel['data'])] if skel else None
            for _, _, m in carbin.all_models(cb):
                ok = files.exists(m['path'], media, names)
                r.check('every model the carbin draws exists (a missing one: never finishes loading)', 'hang',
                        ok is not False, media, m['path'])
                r.check('carbin model path no longer than the longest a stock car has (126; longer is untried)', 'hang',
                        len(m['path']) <= 126, media, f'{len(m["path"])}: {m["path"]}')
                if bones is not None:
                    r.check('carbin model bone is in the skeleton, at its place', 'look',
                            m['bone'] in bones and bones.index(m['bone']) == m['bone_index'], media,
                            f'{m["bone"]} {m["bone_index"]}')
                for a in m.get('ao', []):
                    ok = files.exists(a['path'], media, names)
                    if norm(a['path']).startswith('game:/media/cars/_library/'):
                        r.check('carbin AO maps in the shared library exist (the Panda: never finished loading)',
                                'hang', ok is not False or norm(a['path']) in base_library, media, a['path'])
                    else:
                        r.check('carbin AO maps of the car\'s own exist (40 stock cars miss some)', 'note',
                                ok is not False, media, a['path'])
        check_car_files(r, z, infos, names, media, files, bones)
        for i in infos:
            n = norm(i.filename)
            where = f'{media}:{i.filename}'
            if n.endswith('.modelbin'):
                blobs = check_model(r, where, z.read(i))
                if blobs:
                    check_materials(r, where, blobs, files, media, names)
            elif n.endswith('.swatchbin'):
                check_texture(r, where, z.read(i))
    for n, path in sorted(loose.items()):  # and those, as the zip's
        where = f'{media} (loose):{n}'
        if n.endswith('.modelbin'):
            blobs = check_model(r, where, open(path, 'rb').read())
            if blobs:
                check_materials(r, where, blobs, files, media, names)
        elif n.endswith('.swatchbin'):
            check_texture(r, where, open(path, 'rb').read())
    return cb


def loose_files(zpath):
    """A pack car's loose files (media\\cars\\<car>\\... beside its zip, as make_car_pack.py copies pack.ini's
    loose = folder): {its path in the car, as the zip's names: its file}."""
    folder = zpath[:-4]
    out = {}
    for root, _, fs in os.walk(folder):
        for f in fs:
            path = os.path.join(root, f)
            out[norm(os.path.relpath(path, folder))] = path
    return out


def check_car_files(r, z, infos, names, media, files, bones):
    """The car's lights (Lights.bin game+0x1411add20, LightPresets.bin), collision hull (physicsdefinition.bin),
    factory colours (ManufacturerColors.bin), livery masks (LiveryMasks\\Masks.xml) and Forzavista pins
    (<media>.avpins), as FH2's own cars have them: a pack makes them from FH6's (docs/fh2-cars.md 3.4-3.6)."""
    import fh6_colours
    import fh6_lights
    import fh6_physics
    import xml.etree.ElementTree as ET
    real = {norm(i.filename): i.filename for i in infos}

    def read(rel):
        return z.read(real[rel]) if rel in real else None
    lights, presets = read('lights.bin'), read('lightpresets.bin')
    n_presets = None
    if presets is not None:
        try:
            pf = fh6_lights.parse_presets(presets)
            n_presets = len(pf.entries)
            ok = pf.version == 1 and all(t <= fh6_lights.FH2_MAX_TAG for e in pf.entries for t, _ in e)
            r.check('LightPresets.bin is FH2\'s (LDFB version 1, tags 0-63)', 'look', ok, media, pf.version)
        except (ValueError, struct.error, IndexError) as e:
            r.check('LightPresets.bin is FH2\'s (LDFB version 1, tags 0-63)', 'look', False, media, str(e))
    if lights is not None:
        try:
            lf = fh6_lights.parse_lights(lights)
        except (ValueError, struct.error, IndexError) as e:
            lf = None
            r.check('Lights.bin reads to its last byte', 'look', False, media, str(e))
        if lf:
            for a in lf.attachments:
                r.check('each light hangs on a model the zip or game has (FH2 draws none on a model it can\'t find)',
                        'look', files.exists(a.path, media, names) is not False, media, a.path)
                if bones is not None and a.bone >= 0:
                    r.check('a light\'s bone is in the car\'s skeleton (past it, the light follows no bone)', 'note',
                            a.bone < len(bones), media, f'{a.path}: {a.bone}')
            if n_presets is not None:
                r.check('each light\'s preset is one LightPresets.bin has', 'broken',
                        all(l.preset < n_presets for l in lf.lights), media,
                        max((l.preset for l in lf.lights), default=0))
            r.check('each light\'s type is one of FH2\'s (0-70)', 'look', all(l.type <= 70 for l in lf.lights), media,
                    sorted({l.type for l in lf.lights if l.type > 70}))
    hull = read('physicsdefinition.bin')
    if hull is not None:
        try:
            pd = fh6_physics.parse(hull)
            r.check('physicsdefinition.bin is FH2\'s (version 20, read to its last byte)', 'broken', pd.version == 20,
                    media, pd.version)
        except (ValueError, struct.error, IndexError) as e:
            r.check('physicsdefinition.bin is FH2\'s (version 20, read to its last byte)', 'broken', False, media,
                    str(e))
    colours = read('manufacturercolors.bin')
    if colours is not None:
        try:
            c = fh6_colours.read_colors(colours)
            r.check('ManufacturerColors.bin is FH2\'s (Grub 1.0, MNCL 1.0)', 'look',
                    tuple(c['grub']) == (1, 0) and tuple(c['mncl']) == (1, 0), media, f'{c["grub"]} {c["mncl"]}')
            r.check('no more factory colours than an FH2 car has (28)', 'note', len(c['groups']) <= 28, media,
                    len(c['groups']))
            for g in c['groups']:
                for e in g['entries']:
                    r.check('every factory colour\'s paint exists', 'look', files.exists(e['path'], media, names)
                            is not False, media, e['path'])
        except (ValueError, struct.error, IndexError, KeyError) as e:
            r.check('ManufacturerColors.bin is FH2\'s (Grub 1.0, MNCL 1.0)', 'look', False, media, str(e))
    masks = read('liverymasks/masks.xml')
    if masks is not None:
        try:
            m = fh6_colours.parse_masks_xml(masks)
            for name, at in m.items():
                if at.get('valid') == 'true':
                    r.check('each livery mask Masks.xml uses is beside it', 'look',
                            f'liverymasks/{name.lower()}.swatchbin' in names, media, name)
            r.check('Masks.xml has only FH2\'s projections', 'look', set(m) <= set(fh6_colours.FH2_MASKS), media,
                    sorted(set(m) - set(fh6_colours.FH2_MASKS)))
        except (ValueError, ET.ParseError) as e:
            r.check('Masks.xml reads', 'look', False, media, str(e))
    page = read(f'ui/{media.lower()}.xaml')
    if page is not None:
        import fh6_dash
        text = page.decode('utf-8-sig', 'replace')
        problems = fh6_dash.check(text)
        r.check('the dash page parses and has only element types FH2 has', 'broken', not problems, media, problems)
        for path in sorted(set(re.findall(r'(?i)source="(game:[^"]+)"', text))):
            sw = re.sub(r'(?i)\.(png|jpg)$', '.swatchbin', path)
            r.check('every picture the dash page names exists (2 stock pages name a missing one)', 'note',
                    files.exists(sw, media, names) is not False,
                    media, path)
    pins = read(f'{media.lower()}.avpins')
    if pins is not None:
        try:
            root = fh6_colours.parse_avpins(pins)
            t = root.get('Template')
            r.check('the Forzavista pins\' template is in FH2\'s library', 'look',
                    not t or files.exists(f'game:\\media\\cars\\_library\\{t}.avpins') is True, media, t)
        except (ValueError, ET.ParseError) as e:
            r.check('<media>.avpins reads', 'look', False, media, str(e))


def library_paths(zpath):
    """The shared-library paths a car zip's files name (lower case, /)."""
    pat = re.compile(rb'(?i)game:\\media\\cars\\_library\\[ -~]+?\.(?:swatchbin|modelbin|materialbin|gr2)')
    out = set()
    with zipfile.ZipFile(zpath) as z:
        for n in z.namelist():
            out |= {norm(m.decode('latin-1')) for m in pat.findall(z.read(n))}
    return frozenset(out)


# --------------------------------------------------------------------------------------------------- the database

def stock_parts(db, car):
    """What the game's GetStockPartId (game+0x104d5f0) gives the car: per enum, the first IsStock=1 row's Id (-1 for
    none) and how many there are; the engine, drivetrain, body and motor ids its car-level rows name."""
    parts, n = [-1] * 43, [0] * 43

    def first(e, key):
        rows = db.execute(f'SELECT Id FROM [{ENUMS[e]}] WHERE {KEY[e]} = ? AND IsStock = 1', (key,)).fetchall()
        return (rows[0][0] if rows else -1), len(rows)

    for e in range(12):
        parts[e], n[e] = first(e, car)
    sub = {}
    for name, own, lo, hi, col in (('engine', 0, 12, 29, 'EngineID'), ('drivetrain', 1, 30, 33, 'DrivetrainID'),
                                   ('body', 2, 34, 41, 'CarBodyID'), ('motor', 3, 42, 42, 'MotorID')):
        row = db.execute(f'SELECT {col} FROM [{ENUMS[own]}] WHERE Id = ?', (parts[own],)).fetchone()
        sub[name] = row[0] if row else None
        if row:
            for e in range(lo, hi + 1):
                parts[e], n[e] = first(e, row[0])
    return parts, n, sub


def stock_sounds(mount, db):
    """The engine sound names the game can play: stock Data_Engine and Data_Motor names (the master strings bank knows
    only those; the bank query is Data_Engine's UNION Data_Motor's) whose PG_<name>.bank is in the game (lower case)."""
    bank = os.path.join(mount, 'media', 'audio', 'fmodanthem', 'durango')
    names = {n for (n,) in db.execute('SELECT MediaName FROM Data_Engine UNION SELECT MediaName FROM Data_Motor') if n}
    return {n.lower() for n in names if os.path.isfile(os.path.join(bank, f'PG_{n}.bank'))}


def own_sounds(pack):
    """The engine sound names a pack brings banks of its own for (pack.ini engine_bank: fm_engine_bank.py's), whose
    string table holds the name's Engine event path (lower case). The game doesn't read that table itself: the FH2 Mod
    Platform adds its paths to the master strings bank as the game starts (from 2.9.2; on an older one the
    car is silent)."""
    import fm_engine_bank
    out = set()
    for path in glob.glob(os.path.join(pack, 'media', 'audio', 'fmodanthem', 'durango', 'PG_*.bank')):
        name = os.path.basename(path)[3:-5]
        try:
            paths = fm_engine_bank.read_strings(open(path, 'rb').read()).values()
        except (OSError, ValueError, IndexError, struct.error):
            continue
        if f'event:/Master/PG_Cars/PG_{name}/PG_{name}_Engine'.lower() in {p.lower() for p in paths}:
            out.add(name.lower())
    return out


def check_db(r, db, car, sounds=None):
    """A car's rows against the car builders (physics game+0x1056210, graphics game+0xf592d0, the stock part list
    game+0x104d5f0) and what every drivable stock car has. sounds: stock_sounds() (taken before a pack's SQL ran)."""
    one = lambda sql, *a: db.execute(sql, a).fetchone()  # noqa: E731
    row = one('SELECT MediaName, ModelId, MakeID, EnginePlacementID, MaterialTypeID, CountryID FROM Data_Car WHERE Id = ?',
              car)
    if not r.check('a Data_Car row', 'hang', row is not None, car):
        return
    where = f'{car} {row[0]}'
    parts, n, sub = stock_parts(db, car)
    ev = sub['motor'] is not None
    for e in (0, 1, 2, 4, 5, 6, 7, 8, 10, 11):
        if e == 0 and ev:
            continue
        r.check(f'exactly one stock {ENUMS[e][12:]} row', 'broken', n[e] == 1, where, n[e])
    r.check('at most one stock RearWing row', 'broken', n[9] <= 1, where, n[9])
    if not ev:
        for e in range(12, 21):
            r.check(f'exactly one stock {ENUMS[e][12:]} row for the engine', 'broken', n[e] == 1, where, n[e])
        r.check('exactly one stock OilCooling row for the engine', 'broken', n[23] == 1, where, n[23])
        asp = [e for e in ASPIRATION if n[e]]
        r.check('exactly one stock aspiration part: a manifold, turbo or supercharger row (none: never finishes '
                'loading, the Panda twice)', 'hang', len(asp) == 1 and n[asp[0]] == 1, where,
                [ENUMS[e][19:] for e in asp] or 'none')
        fi = any(n[e] for e in (24, 25, 26, 27, 28))
        r.check('a stock intercooler row only with a turbo or supercharger (2 stock cars break it)', 'note',
                n[29] <= int(fi), where, f'intercooler {n[29]}, forced {fi}')
        r.check('a Data_Engine row', 'broken', one('SELECT 1 FROM Data_Engine WHERE EngineID = ?', sub['engine']) is not None,
                where, sub['engine'])
        if sounds is not None:
            name = (one('SELECT MediaName FROM Data_Engine WHERE EngineID = ?', sub['engine']) or [''])[0] or ''
            r.check('the engine\'s sound name is a stock one with a bank (the game finds events only under stock '
                    'names: any other is silent without SynthWrapper)', 'broken', name.lower() in sounds, where, name)
        cam = one('SELECT c.TorqueCurveFullThrottleID, (SELECT COUNT(*) FROM List_TorqueCurve t WHERE '
                  't.TorqueCurveID = c.TorqueCurveFullThrottleID) FROM List_UpgradeEngineCamshaft c WHERE c.Id = ?', parts[12])
        r.check('the stock camshaft\'s torque curve exists', 'broken', bool(cam and cam[1]), where, cam)
    else:
        # an electric car, as FH2's Tesla: a stock motor, its one stock motor part, its Data_Motor row and torque curve
        r.check('exactly one stock Motor row', 'broken', n[3] == 1, where, n[3])
        r.check('exactly one stock MotorParts row for the motor', 'broken', n[42] == 1, where, n[42])
        m = one('SELECT MediaName, TorqueCurveFullThrottleID FROM Data_Motor WHERE MotorID = ?', sub['motor'])
        r.check('a Data_Motor row', 'broken', m is not None, where, sub['motor'])
        r.check('the motor\'s torque curve exists', 'broken',
                bool(m and one('SELECT 1 FROM List_TorqueCurve WHERE TorqueCurveID = ?', m[1])), where, m and m[1])
        engines = one('SELECT COUNT(*) FROM List_UpgradeEngine WHERE Ordinal = ?', car)[0]
        r.check('no engine rows beside the motor (FH2\'s Tesla has none; what the game does with both isn\'t known)',
                'note', engines == 0, where, engines)
        if sounds is not None:
            name = (m and m[0]) or ''
            r.check('the motor\'s sound name is a stock one with a bank (the game finds events only under stock names: '
                    'any other is silent without SynthWrapper)', 'broken', name.lower() in sounds, where, name)
    for e in range(30, 34):
        r.check(f'exactly one stock {ENUMS[e][12:]} row for the drivetrain', 'broken', n[e] == 1, where, n[e])
    for e in range(34, 42):
        r.check(f'exactly one stock {ENUMS[e][12:]} row for the body (2 stock cars have 2 weight rows)',
                'broken' if e != 40 else 'note', n[e] == 1, where, n[e])
    r.check('a Data_Drivetrain row', 'broken',
            one('SELECT 1 FROM Data_Drivetrain WHERE DrivetrainID = ?', sub['drivetrain']) is not None, where)
    r.check('a Data_CarBody row', 'broken', one('SELECT 1 FROM Data_CarBody WHERE Id = ?', sub['body']) is not None, where)
    # its other bodies (the Body Kit conversion: car body rows that aren't stock; no stock car has one, a pack's FH6
    # widebodies are): on a swap the garage gives each of the body's eight parts that body's first stock row
    # (game+0x2cd090, game+0x104db30: -1 where it has none), and the shop lists the type's options at levels 0 and 1
    for bid, body, lv in db.execute('SELECT Id, CarBodyID, Level FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 0',
                                    (car,)).fetchall():
        r.check('another body\'s Data_CarBody row', 'broken', one('SELECT 1 FROM Data_CarBody WHERE Id = ?', body) is not None,
                where, f'car body upgrade {bid}: body {body}')
        r.check('another body is a level 1 car body upgrade (Upgrades has the Body Kit type at 0 and 1 only)', 'note',
                lv == 1, where, f'{bid}: level {lv}')
        for e in range(34, 42):
            k = one(f'SELECT COUNT(*) FROM [{ENUMS[e]}] WHERE {KEY[e]} = ? AND IsStock = 1', body)[0]
            r.check(f'exactly one stock {ENUMS[e][12:]} row for another body', 'broken' if e != 40 else 'note', k == 1,
                    where, f'body {body}: {k}')
    r.check('the drivetrain\'s DrivetypeID is in List_DriveType (else read as FWD)', 'broken',
            one('SELECT 1 FROM Data_Drivetrain d JOIN List_DriveType t ON t.ID = d.DrivetypeID WHERE d.DrivetrainID = ?',
                sub['drivetrain']) is not None, where)
    r.check('the stock drivetrain\'s PowertrainId is a Powertrains row', 'broken',
            one('SELECT 1 FROM List_UpgradeDrivetrain u JOIN Powertrains p ON p.Id = u.PowertrainId WHERE u.Id = ?',
                parts[1]) is not None, where)
    g = one('SELECT COUNT(*) FROM Data_Car JOIN List_Wheels w ON w.Id = Data_Car.StockWheelID '
            'JOIN List_UpgradeRimSizeFront a ON a.Id = ? JOIN List_UpgradeRimSizeRear b ON b.Id = ? '
            'JOIN List_UpgradeCarBodyTireWidthFront c ON c.Id = ? JOIN List_UpgradeCarBodyTireWidthRear d ON d.Id = ? '
            'JOIN List_UpgradeBrakes e ON e.Id = ? WHERE Data_Car.Id = ?', parts[10], parts[11], parts[38], parts[39],
            parts[4], car)[0]
    r.check('the graphics query (wheels, rims, tyre widths, brakes) finds exactly one row', 'hang', g == 1, where, g)
    r.check('the stock tyre compound exists', 'broken', one(
        'SELECT 1 FROM List_UpgradeTireCompound u JOIN List_TireCompound t ON t.TireCompoundID = u.TireCompoundID '
        'WHERE u.Id = ?', parts[8]) is not None, where)
    sd = one('SELECT (SELECT COUNT(*) FROM List_SpringDamperPhysics WHERE SpringDamperPhysicsID = u.FrontSpringDamperPhysicsID), '
             '(SELECT COUNT(*) FROM List_SpringDamperPhysics WHERE SpringDamperPhysicsID = u.RearSpringDamperPhysicsID) '
             'FROM List_UpgradeSpringDamper u WHERE u.Id = ?', parts[5])
    r.check('the stock springs\' physics rows exist', 'broken', sd == (1, 1), where, sd)
    for e in (6, 7):
        r.check(f'the stock {ENUMS[e][12:]} physics row exists', 'broken', one(
            f'SELECT 1 FROM [{ENUMS[e]}] u JOIN List_AntiSwayPhysics a ON a.AntiSwayPhysicsID = u.AntiSwayPhysicsID '
            'WHERE u.Id = ?', parts[e]) is not None, where)
    for e in (9, 34):
        if parts[e] >= 0:
            r.check(f'the stock {ENUMS[e][12:]} aero row exists', 'broken', one(
                f'SELECT 1 FROM [{ENUMS[e]}] u JOIN List_AeroPhysics a ON a.AeroPhysicsID = u.AeroPhysicsID '
                'WHERE u.Id = ?', parts[e]) is not None, where)
    # every upgrade row the car has (not only stock ones) points at physics rows that exist
    for e, col, tbl, key in ((5, 'FrontSpringDamperPhysicsID', 'List_SpringDamperPhysics', 'SpringDamperPhysicsID'),
                             (5, 'RearSpringDamperPhysicsID', 'List_SpringDamperPhysics', 'SpringDamperPhysicsID'),
                             (6, 'AntiSwayPhysicsID', 'List_AntiSwayPhysics', 'AntiSwayPhysicsID'),
                             (7, 'AntiSwayPhysicsID', 'List_AntiSwayPhysics', 'AntiSwayPhysicsID'),
                             (9, 'AeroPhysicsID', 'List_AeroPhysics', 'AeroPhysicsID'),
                             (34, 'AeroPhysicsID', 'List_AeroPhysics', 'AeroPhysicsID'),
                             (12, 'TorqueCurveFullThrottleID', 'List_TorqueCurve', 'TorqueCurveID')):
        owner = car if e < 12 else sub['engine'] if e < 30 else sub['body']
        bad = db.execute(f'SELECT u.Id, u.{col} FROM [{ENUMS[e]}] u WHERE u.{KEY[e]} = ? AND u.{col} IS NOT NULL AND '
                         f'NOT EXISTS (SELECT 1 FROM [{tbl}] t WHERE t.{key} = u.{col})', (owner,)).fetchall()
        r.check(f'every {ENUMS[e][12:]} upgrade\'s {col} exists (else the upgrade reads made-up numbers)', 'broken',
                not bad, where, bad[:4])
    # only one upgrade per level and table, as FH2 has (body kits aside)
    for e in range(43):
        if e in (34, 35, 36, 37, 9, 3, 42):
            continue
        owner = car if e < 12 else sub['engine'] if e < 30 else sub['drivetrain'] if e < 34 else sub['body']
        if owner is None:
            continue
        dup = db.execute(f'SELECT Level, COUNT(*) FROM [{ENUMS[e]}] WHERE {KEY[e]} = ? AND IsStock = 0 GROUP BY Level '
                         'HAVING COUNT(*) > 1', (owner,)).fetchall()
        r.check('one upgrade per level in a table (body kits aside)', 'note', not dup, where, f'{ENUMS[e][12:]} {dup}')
    r.check('MakeID is a List_CarMake row whose country is a List_Country row (else left out of the Autoshow\'s '
            'detail queries)', 'look', one('SELECT 1 FROM Data_Car c JOIN List_CarMake m ON m.ID = c.MakeID JOIN '
                                            'List_Country k ON k.CountryId = m.CountryId WHERE c.Id = ?', car) is not None,
            where)
    r.check('ModelId = Id (the Autoshow filters by it)', 'look', row[1] == car, where, row[1])
    r.check('EnginePlacementID is a List_EnginePlacement row', 'broken',
            one('SELECT 1 FROM List_EnginePlacement WHERE ID = ?', row[3]) is not None, where, row[3])
    r.check('MaterialTypeID is 1 or 2 (2 stock cars have 0, read as 1)', 'note', row[4] in (1, 2), where, row[4])
    r.check('a Data_Car_Buckets row (else left out of bucket car pools)', 'look',
            one('SELECT 1 FROM Data_Car_Buckets WHERE CarId = ?', car) is not None, where)
    r.check('a CameraOverrides row (every drivable stock car has one)', 'look',
            one('SELECT 1 FROM CameraOverrides WHERE CarId = ?', car) is not None, where)
    r.check('not a traffic car (the Autoshow lists Drivable_Data_Car)', 'look',
            one('SELECT 1 FROM TrafficCars WHERE CarId = ?', car) is None, where)


def drivable_cars(db):
    """The stock cars the Autoshow can list: not traffic, and not the NUL_Car_00 placeholder."""
    return [r[0] for r in db.execute('SELECT Id FROM Data_Car WHERE Id NOT IN (SELECT CarId FROM TrafficCars) AND '
                                     "MediaName NOT LIKE 'NUL\\_%' ESCAPE '\\' ORDER BY Id")]


# ----------------------------------------------------------------------------------------------- a pack's database

def pack_cars(pack):
    """[(media name, base, id or None)] from pack.ini."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.read(os.path.join(pack, 'pack.ini'), encoding='utf-8')
    out = []
    for s in cp.sections():
        if s.startswith('car '):
            v = cp[s].get('id')
            out.append((s[4:], cp[s].get('base'), int(v) if v and v.strip().isdigit() else None))
    return out


def merged_db(mount, pack, workdir):
    """A copy of the stock database with the pack's SQL run in it, each {car:<media>} given the pack's id (or a free
    one), as the platform does: (connection, {media: id}, [errors])."""
    path = os.path.join(workdir, 'merged.slt')
    shutil.copyfile(os.path.join(mount, 'media', 'Stripped', 'gamedbRC.slt'), path)
    db = sqlite3.connect(path)
    taken = {r[0] for r in db.execute('SELECT Id FROM Data_Car')}
    ids, nxt = {}, max(taken | {2999}) + 1
    for media, _, cid in pack_cars(pack):
        ids[media] = cid if cid and cid not in taken else nxt
        nxt = max(nxt, ids[media]) + 1
    errors = []
    for sql in glob.glob(os.path.join(pack, '*.sql')):
        text = open(sql, encoding='utf-8').read()
        for media, cid in ids.items():
            text = re.sub(re.escape('{car:' + media + '}'), str(cid), text, flags=re.I)
        try:
            db.executescript('BEGIN;' + text + ';COMMIT;')
        except sqlite3.Error as e:
            db.rollback()
            errors.append(f'{os.path.basename(sql)}: {e}')
    return db, ids, errors


# ------------------------------------------------------------------------------------------------------------ main

def default_mount():
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(os.path.join(HERE, 'converter.ini'), encoding='utf-8')
    return cp.get('converter', 'fh2', fallback=r'D:\Games\FORZA\FH2\Mount')


def run_stock(mount, limit=0, log=print):
    files, r = GameFiles(mount), Report()
    db = sqlite3.connect(f'file:{os.path.join(mount, "media", "Stripped", "gamedbRC.slt").replace(chr(92), "/")}?mode=ro',
                         uri=True)
    cars = drivable_cars(db)
    sounds = stock_sounds(mount, db)
    for car in cars[:limit or None]:
        check_db(r, db, car, sounds)
    medias = {m.lower() for (m,) in db.execute('SELECT MediaName FROM Data_Car')}
    zips = sorted(z for z in glob.glob(os.path.join(mount, 'media', 'cars', '*.zip'))
                  if os.path.basename(z)[:-4].lower() in medias)
    for i, z in enumerate(zips[:limit or None]):
        check_zip(r, z, files, library_paths(z))
        if i % 25 == 24:
            log(f'  {i + 1}/{len(zips[:limit or None])} car zips')
    return r


def run_pack(mount, pack, log=print):
    files, r = GameFiles(mount), Report()
    files.packs.append(os.path.join(pack, 'media'))
    cars = pack_cars(pack)
    bases = {m.lower(): b for m, b, _ in cars}
    for z in glob.glob(os.path.join(pack, 'media', 'cars', '*.zip')):
        base = bases.get(os.path.basename(z)[:-4].lower())
        inherited = library_paths(os.path.join(mount, 'media', 'cars', base + '.zip')) if base and \
            os.path.isfile(os.path.join(mount, 'media', 'cars', base + '.zip')) else frozenset()
        check_zip(r, z, files, inherited)
    stock = sqlite3.connect(f'file:{os.path.join(mount, "media", "Stripped", "gamedbRC.slt").replace(chr(92), "/")}'
                            '?mode=ro', uri=True)
    sounds = stock_sounds(mount, stock) | own_sounds(pack)
    stock.close()
    with tempfile.TemporaryDirectory() as tmp:
        db, ids, errors = merged_db(mount, pack, tmp)
        r.check('the pack\'s SQL runs (the platform leaves out a car whose SQL fails)', 'hang', not errors, pack, errors)
        for media, cid in ids.items():
            check_db(r, db, cid, sounds)
        check_cage_rows(r, db, pack, ids)
        db.close()
    return r


def check_cage_rows(r, db, pack, ids):
    """Every chassis stiffness upgrade (carbin part type 41: the roll cage's) that draws a model names a row of the
    car's in List_UpgradeCarBodyChassisStiffness once the pack's SQL has run (fh6_car's chassis_ladder() works out
    those rows' Ids as the SQL makes them): one that doesn't can never be fitted, so its cage never shows."""
    for media, cid in ids.items():
        z = os.path.join(pack, 'media', 'cars', media + '.zip')
        if not os.path.isfile(z):
            continue
        with zipfile.ZipFile(z) as f:
            name = next((n for n in f.namelist() if n.lower() == media.lower() + '.carbin'), None)
            if not name:
                continue
            S = carbin.read(f.read(name))
        rows = {i % 1000 for (i,) in db.execute('SELECT Id FROM List_UpgradeCarBodyChassisStiffness WHERE CarbodyId = ?',
                                                 (cid * 1000,))}
        for u in S['upgradable']:
            if u['type'] != 41:
                continue
            drawn = {i for ids_, _ in u['shared'] for i in ids_}
            missing = sorted(i % 1000 for i in drawn if i % 1000 not in rows)
            r.check('a chassis stiffness upgrade that draws a model (the roll cage) has its row in the database', 'look',
                    not missing, media, f'no row for n = {", ".join(map(str, missing))} (rows: '
                                        f'{", ".join(map(str, sorted(rows)))})')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('stock', 'pack'))
    ap.add_argument('pack', nargs='?')
    ap.add_argument('--fh2', default=None, help='the game\'s Mount folder')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    mount = a.fh2 or default_mount()
    r = run_stock(mount, a.limit) if a.what == 'stock' else run_pack(mount, a.pack)
    print(r.summary())
    bad = [f for f in r.found if f[0] != 'note']
    print(f'\n{len(bad)} problem(s)' + (f': {collections.Counter(f[0] for f in bad)}' if bad else ''))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
