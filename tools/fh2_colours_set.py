"""Colour parameters FH2's library materials default to a strong colour of their own, set as FH2's own cars set them.

A converted part's MatI is a stand-in: a stock MatI with no overrides, coloured by fh6_model's carry_colour() /
carry_surface() where the source game says how. Where it doesn't (a part merged into another, a showroom model, a
MatI the source leaves at its own library colour), the stand-in shows its material's own colour, which for some is
a strong one FH2's cars never leave: metalpainted_001's DiffuseColorA is red, aluminum_anodised_001's tint green,
engine_fluid's green, metalpainted_metalic_001's blue (the RX-7's blue rims, 2026-11-09). An F12tdf's dash vents came
out red and a Trans Am's gauge pod green (2026-12-10, mati_colour_audit.py over the installed packs).

fh2_colours_set.json holds, for each library material and each such parameter (own colour saturated: its channels
SATURATED or more apart; set in SHARE or more of FH2's MatIs on that material, at least MIN of them), the value FH2's
cars set there most often, a neutral one (grey or black) first where they set one in a tenth or more. fill() sets it in a MatI that leaves the parameter unset. Glass, lens and lamp
materials (gls_*, lbk_*) are left alone: their colours are the lens, tint and lamp rules'.

  python tools/fh2_colours_set.py build <FH2 cars folder>   writes fh2_colours_set.json from every stock car zip"""
import collections
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, 'fh2_colours_set.json')
SHARE, MIN, SATURATED = 0.9, 10, 0.25
_COLOUR = re.compile(rb'\x02\x00(.{4})([\x00\x01])', re.S)
_table = None


def key(path):
    """A material path as the table has it: lower case, from under materials/."""
    return (path or '').replace('\\', '/').lower().split('/materials/')[-1]


def colours(data):
    """{hash: (kind, (r, g, b, a))} of the colour parameters (type 0/1) in MatI or MTPR bytes."""
    out = {}
    start = max(data.lower().find(b'.materialbin'), 0)
    for m in _COLOUR.finditer(data, start):
        if m.start() + 23 <= len(data):
            v = struct.unpack_from('<4f', data, m.start() + 7)
            if all(-0.01 <= x <= 64 for x in v[:3]):
                out.setdefault(struct.unpack('<I', m.group(1))[0], (m.group(2)[0], v))
    return out


def table():
    global _table
    if _table is None:
        _table = {m: {int(h, 16): v for h, v in s.items()} for m, s in json.load(open(TABLE, encoding='utf-8')).items()}
    return _table


def wants(mat_path, mati_data):
    """[(hash, kind, (r, g, b, a), its own (r, g, b))] to set in a MatI of library material `mat_path`: the strong
    own colours FH2's cars replace that this MatI leaves unset."""
    if '_library/materials/' not in (mat_path or '').replace('\\', '/').lower():
        return []
    params = table().get(key(mat_path))
    if not params:
        return []
    have = colours(mati_data)
    return [(h, v['kind'], tuple(v['value']) + (1.0,), tuple(v['own'])) for h, v in sorted(params.items())
            if h not in have]


def fill(mats, mat_path, set_colour):
    """Each MatI blob of `mats` with wants()'s colours set (set_colour(data, hash, values, kind) -> data, fh6_model's
    mati_set). Returns [(blob, material, own colour, colour set)] for each set."""
    done = []
    for b in mats:
        path = mat_path(b)
        for h, kind, value, own in wants(path, b['data']):
            b['data'] = set_colour(b['data'], h, value, kind)
            done.append((b, key(path), own, value[:3]))
    return done


def build(cars):
    import zipfile
    sys.path.insert(0, HERE)
    import fh6_model as fm
    mz = zipfile.ZipFile(os.path.join(cars, '_library', 'Materials.zip'))
    own = {}
    for n in mz.namelist():
        if not n.lower().endswith('.materialbin') or key(n).split('/')[-1].startswith(('gls_', 'lbk_')):
            continue
        mtpr = next((b['data'] for b in fm.read_bundle(mz.read(n))[1] if b['tag'] == 'MTPR'), b'')
        strong = {h: (k, v[:3]) for h, (k, v) in colours(mtpr).items() if max(v[:3]) - min(v[:3]) >= SATURATED}
        if strong:
            own[key(n)] = strong
    matis = collections.Counter()
    seen = collections.defaultdict(collections.Counter)
    present = collections.Counter()  # MatIs with the parameter at all (some hold it in a form colours() doesn't read)
    for f in sorted(os.listdir(cars)):
        if not f.lower().endswith('.zip') or f.startswith('_'):
            continue
        try:
            zf = zipfile.ZipFile(os.path.join(cars, f))
        except zipfile.BadZipFile:
            continue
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
                k = key(fm.material_path(b))
                if k not in own:
                    continue
                matis[k] += 1
                for h in own[k]:
                    present[(k, h)] += b'\x02\x00' + struct.pack('<I', h) in b['data']
                have = colours(b['data'])
                for h in own[k]:
                    if h in have:
                        seen[(k, h)][tuple(round(x, 4) for x in have[h][1][:3])] += 1
    out = {}
    for (k, h), c in sorted(seen.items()):
        kind, mine = own[k][h]
        # a neutral one (grey or black) FH2's cars use often, before a commonest that is a colour of its own: an
        # anodised part of no known colour is better dark than red
        neutral = [(v, n) for v, n in c.most_common() if max(v) - min(v) < SATURATED and n >= 0.1 * sum(c.values())]
        value, _ = neutral[0] if neutral else c.most_common(1)[0]
        if matis[k] >= MIN and present[(k, h)] >= SHARE * matis[k] and max(abs(a - b) for a, b in zip(value, mine)) >= 0.05:
            out.setdefault(k, {})[f'{h:08x}'] = {'kind': kind, 'value': list(value), 'own': [round(x, 4) for x in mine],
                                                 'matis': matis[k], 'set': sum(c.values()), 'count': c[value]}
    json.dump(out, open(TABLE, 'w', encoding='utf-8', newline='\n'), indent=0, sort_keys=True)
    print(f'{sum(len(v) for v in out.values())} parameters of {len(out)} materials -> {TABLE}')
    for k, s in out.items():
        for h, v in s.items():
            print(f'  {k} {h}: own {v["own"]} -> {v["value"]} ({v["count"]} of {v["set"]} set, {v["matis"]} MatIs)')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'build':
        build(sys.argv[2])
    else:
        sys.exit(__doc__)
