"""The render bucket of a model's meshes (the byte at offset 8 of an FH2 Mesh blob), as FH2's own cars give it.

Each Mesh says which render bucket it is drawn in: 0x11 (opaque), 0x38 (alpha-tested: badges, symbols, alpha
chrome), 0x1c (blended glass: windows, defrost lines) or 0x3c (lit, blended lamp glass). The converter copies the
byte from the source game's model, but the source game's material becomes an FH2 one, and the two games don't put
the same materials in the same buckets. A Forza Motorsport M3-GTR's rear window defrost lines kept 0x38, where every
FH2 car has 0x1c, and they were never drawn from outside the car (2026-12-09). Over the installed packs, lamp glass
came as 0x1c (FH2 0x3c), alpha chrome as 0x11 (FH2 0x38), lamp reflectors as 0x38 (FH2 0x11), and so on.

fh2_buckets.json holds, for each material FH2's own cars use (by its path under _library/materials/, lower case),
how many of their meshes are in each bucket: 2,530 materials from the 354 car zips, 72 of which have more than one
(car paint, livery paint and a few alpha materials, which FH2 uses both ways). mend() keeps a mesh's bucket where FH2's cars use it with
that material too, and gives it FH2's most common one where they never do. Only the shared library's materials
are looked up: a car's own (a pack's, in its own folder) and one FH2's cars don't use keep their bucket.

The byte at offset 10 (signed) orders meshes within a bucket, lowest first; it is copied from the source game too.
The Motorsport M3-GTR's rear window had 2 on its glass and 0 on its defrost lines, so the dark glass was laid over
the lines and they were seen only from inside (the inside pane had -1 and its lines 0). FH2's own cars give nearly
every material 0 (388,950 of 408,000 meshes); where a model has both, the window glass is lower than or equal to its
defrost lines in 323 of 342 (the rest mostly near-clear inside panes). fh2_priority.json holds, for each library
material, how many stock meshes have each value, and mend() gives each mesh its material's most common one, so
meshes on equal terms are drawn in their blob order (order_glass() puts glass before defrost lines).

mend() does that only in a model with defrost lines. Everywhere else the source's priorities stay: they layer a
lamp's glass, and FH6 layers it as FH2's own cars do (cover glass, then lens, then the glass inside the housing:
-3, -2, -1 on FH6's LFA and on FH2's newer cars; the lens after the cover glass on 36 stock lamps, never before
it; FH6 draws the cover glass before the housing glass on 649 lamps, never after). Flattening them all to 0 left
the order to the game, which changes with the view: the converted LFA's red tail-light lens went missing when
seen from straight behind and came back from an angle (2026-12-09).

  python tools/fh2_buckets.py build <FH2 cars folder>   writes fh2_buckets.json and fh2_priority.json from every
                                                        stock car zip"""
import collections
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, 'fh2_buckets.json')
PRIORITY_TABLE = os.path.join(HERE, 'fh2_priority.json')
BUCKET_AT, PRIORITY_AT = 8, 10
_table = _priority = None


def key(path):
    """A material path as the table has it: lower case, from under materials/ ('gls_window.materialbin',
    'interiorengine/defrostlines_001.materialbin')."""
    return key_path(path).split('/materials/')[-1]


def key_path(path):
    """A material path with forward slashes, in lower case."""
    return (path or '').replace('\\', '/').lower()


def table():
    global _table
    if _table is None:
        _table = {m: {int(b): n for b, n in c.items()} for m, c in json.load(open(TABLE, encoding='utf-8')).items()}
    return _table


def priority(path):
    """The draw priority (Mesh byte 10, signed) FH2's cars most often give material `path`, or None when they don't
    use it."""
    global _priority
    if _priority is None:
        _priority = {m: {int(b): n for b, n in c.items()} for m, c in
                     json.load(open(PRIORITY_TABLE, encoding='utf-8')).items()}
    c = _priority.get(key(path))
    return max(c.items(), key=lambda kv: (kv[1], -abs(kv[0])))[0] if c else None


def want(path, bucket):
    """The bucket a mesh of material `path` should have: `bucket` if FH2's cars use it with that material (or don't
    use the material), else their most common one."""
    c = table().get(key(path))
    if not c or bucket in c:
        return bucket
    return max(c.items(), key=lambda kv: (kv[1], -kv[0]))[0]


def mend(meshes, mat_path):
    """Each Mesh blob of `meshes` (dicts with 'data') given want()'s bucket and priority()'s draw priority;
    `mat_path` maps a MatI Id to its material path. Returns {(material, old, new[, 'order']): count} for the meshes
    changed (the 4-tuples are priorities). Priorities change only in a model with defrost lines (see above)."""
    done = collections.Counter()
    lines = any('defrost' in key(mat_path.get(struct.unpack_from('<h', m['data'], 0)[0]) or '').split('/')[-1]
                for m in meshes if len(m['data']) >= 2)
    for m in meshes:
        d = m['data']
        if len(d) <= BUCKET_AT:
            continue
        mat = struct.unpack_from('<h', d, 0)[0]
        path = mat_path.get(mat)
        if mat < 0 or not path or '_library/materials/' not in key_path(path):
            continue
        new = want(path, d[BUCKET_AT])
        if new != d[BUCKET_AT]:
            done[(key(path), d[BUCKET_AT], new)] += 1
            b = bytearray(d)
            b[BUCKET_AT] = new
            m['data'] = d = bytes(b)
        pr = priority(path) if lines else None
        if len(d) > PRIORITY_AT and pr is not None and struct.unpack_from('<b', d, PRIORITY_AT)[0] != pr:
            done[(key(path), struct.unpack_from('<b', d, PRIORITY_AT)[0], pr, 'order')] += 1
            b = bytearray(d)
            struct.pack_into('<b', b, PRIORITY_AT, pr)
            m['data'] = bytes(b)
    return done


def said(done):
    """mend()'s result as one line, or ''."""
    if not done:
        return ''
    def one(k, n):
        m, a, b = k[:3]
        m = m.split('/')[-1].removesuffix('.materialbin')
        return (f'{m} {a:+d} -> {b:+d}' if len(k) > 3 else f'{m} {a:#04x} -> {b:#04x}') + (f' x{n}' if n > 1 else '')
    buckets = [one(k, n) for k, n in sorted(done.items(), key=str) if len(k) == 3]
    orders = [one(k, n) for k, n in sorted(done.items(), key=str) if len(k) > 3]
    out = []
    if buckets:
        out.append(f'render buckets as FH2\'s cars have them: {", ".join(buckets)}')
    if orders:
        out.append(f'draw priorities as FH2\'s cars have them: {", ".join(orders)}')
    return '; '.join(out)


def build(cars):
    sys.path.insert(0, HERE)
    import zipfile
    import fh6_model as fm
    c = collections.defaultdict(collections.Counter)
    pc = collections.defaultdict(collections.Counter)
    zips = 0
    for f in sorted(os.listdir(cars)):
        if not f.lower().endswith('.zip') or f.startswith('_'):
            continue
        try:
            zf = zipfile.ZipFile(os.path.join(cars, f))
        except zipfile.BadZipFile:
            continue
        zips += 1
        for n in zf.namelist():
            if not n.lower().endswith('.modelbin'):
                continue
            try:
                blobs = fm.read_bundle(zf.read(n))[1]
            except Exception:
                continue
            mats = {fm.blob_id(b): key(fm.material_path(b)) for b in blobs if b['tag'] == 'MatI'}
            for b in blobs:
                if b['tag'] == 'Mesh' and len(b['data']) > BUCKET_AT:
                    mat = struct.unpack_from('<h', b['data'], 0)[0]
                    if mats.get(mat):
                        c[mats[mat]][b['data'][BUCKET_AT]] += 1
                        if len(b['data']) > PRIORITY_AT:
                            pc[mats[mat]][struct.unpack_from('<b', b['data'], PRIORITY_AT)[0]] += 1
    json.dump({m: {str(k): v for k, v in sorted(x.items())} for m, x in sorted(c.items())},
              open(TABLE, 'w', encoding='utf-8'), indent=0)
    print(f'{TABLE}: {len(c)} materials from {zips} car zips; {sum(len(x) > 1 for x in c.values())} with more than one '
          f'bucket')
    json.dump({m: {str(k): v for k, v in sorted(x.items())} for m, x in sorted(pc.items())},
              open(PRIORITY_TABLE, 'w', encoding='utf-8'), indent=0)
    print(f'{PRIORITY_TABLE}: {len(pc)} materials; {sum(len(x) > 1 for x in pc.values())} with more than one priority')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'build':
        build(sys.argv[2])
    else:
        sys.exit(__doc__)


def order_glass(blobs):
    """A model's blobs with its Mesh blobs in FH2's draw order where it has defrost lines: within each run of meshes
    of the same LOD flags, the window glass (gls_*) first, the defrost lines next, everything else after, each kind
    in its own order (every stock rear window measured: BMW_M3E30_91, ACU_IntegraR_01, AST_V12Vantages_14, BMW_M5_12;
    the Motorsport M3-GTR drew its defrost lines first and they weren't seen from outside, 2026-12-09). Only places
    change. A model without defrost lines is returned as it is."""
    sys.path.insert(0, HERE)
    import fh6_model as fm
    mats = {fm.blob_id(x): key(fm.material_path(x)).split('/')[-1] for x in blobs if x['tag'] == 'MatI'}
    if not any(m.startswith('defrost') for m in mats.values()):
        return blobs

    def info(x):
        return struct.unpack_from('<h', x['data'], 0)[0], struct.unpack_from('<H', x['data'], 4)[0]

    def rank(x):
        m = mats.get(info(x)[0], '')
        return 0 if m.startswith('gls_') else 1 if m.startswith('defrost') else 2

    slots = [i for i, x in enumerate(blobs) if x['tag'] == 'Mesh' and info(x)[0] >= 0]
    new = list(blobs)
    i = 0
    while i < len(slots):
        j = i
        while (j + 1 < len(slots) and slots[j + 1] == slots[j] + 1 and
               info(blobs[slots[j + 1]])[1] == info(blobs[slots[i]])[1]):
            j += 1
        for k, x in zip(slots[i:j + 1], sorted((blobs[k] for k in slots[i:j + 1]), key=rank)):
            new[k] = x
        i = j + 1
    moved = sum(new[k] is not blobs[k] for k in slots)
    if moved:
        print(f'  draw order: window glass, then defrost lines, as FH2\'s cars draw them ({moved} mesh(es) moved)')
    return new
