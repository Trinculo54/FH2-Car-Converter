"""Texture slots that FH2's library materials leave on a placeholder picture, filled as FH2's own cars fill them.

Many library materials name one of the game's placeholder pictures for a texture parameter (media/_library/textures:
default_diff_01, defaultshader_glos and the like show the Forza Motorsport logo; defaultch1_*/defaultch2_* the words
CH_1 and CH_2; mask_default_mask the word MASK). FH2's own cars set those parameters in their MatIs. A converted
MatI that doesn't shows the placeholder: a Forza Motorsport M3-GTR's tail light lenses (gls_patternch2_002, whose
mask parameter c7b24549 defaults to defaultshader_glos and is read in the first UV set, spread over the whole lens)
showed the lens pattern cut out in the shape of the logo (2026-12-09). Stock MatIs set that parameter in 34 of 40,
most often to whitelightmap_mask.

fh2_slots.json holds, for each library material and each of its texture parameters that defaults to a placeholder,
the plain picture (one flat colour, decoded and checked) FH2's cars set there most often, when at least half of their
MatIs on that material set a real picture there (never a detailed one: the commonest picture in chrome_alpha's normal
slot is a screw's, which would draw screws on a part that hasn't any). fill() sets that picture in a MatI that leaves the parameter unset. A
parameter FH2's cars mostly leave alone stays as the material has it (lbk_custom_001's are never set: there the
placeholders don't show).

  python tools/fh2_slots.py build <FH2 cars folder>   writes fh2_slots.json from every stock car zip"""
import collections
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, 'fh2_slots.json')
SHARE = 0.5
PLAIN_NAME = re.compile(r'(whitelightmap|blanklightmap|whitemask|blank_|_white_|white_)')  # and decoded flat
_STRING = re.compile(rb'\x02\x00(....)\x06', re.S)
_table = None


def placeholder(path):
    """Whether a picture path is one of the game's placeholders (media/_library/textures/...default...)."""
    p = (path or '').replace('\\', '/').lower()
    leaf = p.split('/')[-1]
    return '/media/_library/textures/' in p and (leaf.startswith('default') or leaf.startswith('mask_default'))


def _varint(d, p):
    n = s = 0
    while True:
        b = d[p]
        n |= (b & 0x7f) << s
        p += 1
        if not b & 0x80:
            return n, p
        s += 7


def textures(data):
    """{parameter hash: picture path} of the string parameters in MatI or materialbin bytes."""
    out = {}
    for m in _STRING.finditer(data):
        n, p = _varint(data, m.end())
        text = data[p:p + n]
        if text.lower().endswith(b'.swatchbin'):
            out[struct.unpack('<I', m.group(1))[0]] = text.decode('latin-1')
    return out


def key(path):
    """A material path as the table has it: lower case, from under materials/."""
    return (path or '').replace('\\', '/').lower().split('/materials/')[-1]


def table():
    global _table
    if _table is None:
        _table = {m: {int(h, 16): v for h, v in s.items()} for m, s in json.load(open(TABLE, encoding='utf-8')).items()}
    return _table


def wants(mat_path, mati_data):
    """[(hash, picture path)] to set in a MatI of library material `mat_path` with bytes `mati_data`: the
    placeholder parameters FH2's cars fill that this MatI leaves unset."""
    if '_library/materials/' not in (mat_path or '').replace('\\', '/').lower():
        return []
    slots = table().get(key(mat_path))
    if not slots:
        return []
    have = textures(mati_data)
    return [(h, v['picture']) for h, v in sorted(slots.items()) if h not in have]


def fill(mats, mat_path, set_texture):
    """Each MatI blob of `mats` with wants()'s pictures set (set_texture(data, hash, path) -> data, fh6_model's
    mati_texture). Returns [(MatI name, material, picture leaf)] for each set."""
    done = []
    for b in mats:
        path = mat_path(b)
        for h, pic in wants(path, b['data']):
            b['data'] = set_texture(b['data'], h, pic)
            done.append((b, key(path), pic.replace('\\', '/').split('/')[-1]))
    return done


def build(cars):
    sys.path.insert(0, HERE)
    import zipfile
    import fh6_model as fm
    lib = os.path.join(cars, '_library', 'Materials.zip')
    mz = zipfile.ZipFile(lib)
    slots = {}
    for n in mz.namelist():
        if n.lower().endswith('.materialbin'):
            ph = {h: p for h, p in textures(mz.read(n)).items() if placeholder(p)}
            if ph:
                slots[n.lower()] = ph
    total = collections.Counter()
    seen = collections.defaultdict(collections.Counter)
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
            for b in blobs:
                if b['tag'] != 'MatI':
                    continue
                m = key(fm.material_path(b))
                if m not in slots:
                    continue
                total[m] += 1
                for h, p in textures(b['data']).items():
                    if h in slots[m]:
                        seen[(m, h)][p] += 1
    tz = zipfile.ZipFile(os.path.join(cars, '_library', 'Textures.zip'))
    tnames = {n.lower(): n for n in tz.namelist()}
    flat_cache = {}

    def flat(pic):
        """Whether a library picture is one plain colour (every channel's spread under 3 of 255): a picture that
        can stand in any slot without drawing anything (whitelightmap_mask, blanklightmap_diffuse, ...)."""
        if pic in flat_cache:
            return flat_cache[pic]
        import numpy as np
        import swatchbin
        rel = pic.replace('\\', '/').lower().split('/media/cars/_library/', 1)[-1]
        name = tnames.get(rel) or tnames.get(rel.split('/', 1)[-1])
        loose = os.path.join(cars, '_library', *rel.split('/'))
        ok = False
        try:
            data = tz.read(name) if name else open(loose, 'rb').read()
            a = np.asarray(swatchbin.decode_fh2(data).convert('RGBA'), dtype=np.float32)
            ok = float(a.reshape(-1, 4).std(axis=0).max()) < 3
        except Exception:
            ok = False
        flat_cache[pic] = ok
        return ok

    out = {}
    for m, ph in sorted(slots.items()):
        for h in sorted(ph):
            real = collections.Counter({p: c for p, c in seen[(m, h)].items() if not placeholder(p)})
            if not total[m] or sum(real.values()) < SHARE * total[m]:
                continue
            plain = [(c, p) for p, c in real.items() if c >= 3 and PLAIN_NAME.search(p.lower()) and flat(p)]
            if not plain:
                continue
            c, pic = max(plain)
            out.setdefault(m, {})[f'{h:08x}'] = {'picture': pic, 'count': c, 'set': sum(real.values()),
                                                 'matis': total[m], 'default': ph[h].split('\\')[-1]}
    json.dump(out, open(TABLE, 'w', encoding='utf-8'), indent=0, sort_keys=True)
    print(f'{TABLE}: {sum(len(v) for v in out.values())} placeholder parameter(s) of {len(out)} material(s) filled, '
          f'from {zips} car zips ({len(slots)} materials have a placeholder)')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'build':
        build(sys.argv[2])
    else:
        sys.exit(__doc__)
