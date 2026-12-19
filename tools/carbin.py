"""A car's carbin: the whole of it (read(), write(), FH6's, FH5's and Forza Motorsport's made FH2's: fh6_to_fh2(),
fh5_to_fh2() and fm_to_fh2(), to_fh2() which picks the one a file needs, and as_fh6(), an FH5 one in FH6's form;
at the end of this file), and
what a pack car's carbin says about its upgradeable parts (below, by scanning).

    python tools/carbin.py check <FH2 media\\cars> [<FH6 media\\cars> [<Forza Motorsport cars> [<FH5 media\\cars>]]]
                                                 every carbin read and written back (and FH6's converted and read back;
                                                 give - for a folder to leave out)
    python tools/carbin.py convert <FH6, FH5 or Forza Motorsport .carbin> <FH2 .carbin>

A carbin names the models of its upgradeable parts (rear wing, bumpers, side skirts, hood, roll
cage) by the database Ids of the part rows they belong to. Each such part has a section:

  u16 3, u32 part type, u32 n, then n entries:
      u16 3, u8 level, u8 flag, u32 part Id, u32 body Id (-1 for a part of the car's own), u8, 8 floats

and the models drawn for it follow, each with a part list just before its path:

  u32 kind, u32 n, n x u32 part Id, u16 15, u32 length, "game:\\..."

Over all 354 of FH2's carbins, every part Id is the car's Id * 1000 + n, every part list names Ids of
the section before it, and only the rear wing (type 9) is the car's own; the others are its body's
(List_UpgradeCarBody*), whose Ids are its body's. A pack car that shares its base car's body needs only
the rear wing's Ids changed with the car's Id; one with a body of its own (numbered as the car, Id
car * 1000) needs them all changed.
"""
import re
import struct

WING = 9


def _u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def _u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def sections(carbin, car_id):
    """(offset, part type, [(part Id offset, part Id, body Id)]) for each part section."""
    lo, hi = car_id * 1000, car_id * 1000 + 999
    out = []
    p = 0
    while p < len(carbin) - 60:
        if _u16(carbin, p) == 3 and _u32(carbin, p + 2) < 200 and 1 <= _u32(carbin, p + 6) <= 64:
            entries = []
            for i in range(_u32(carbin, p + 6)):
                q = p + 10 + 45 * i
                if q + 45 > len(carbin) or _u16(carbin, q) != 3 or not lo <= _u32(carbin, q + 4) <= hi:
                    break
                entries.append((q + 4, _u32(carbin, q + 4), _u32(carbin, q + 8)))
            else:
                out.append((p, _u32(carbin, p + 2), entries))
                p += 10 + 45 * len(entries)
                continue
        p += 1
    return out


def part_lists(carbin):
    """(offset of the first Id, [Ids]) for each model's part list."""
    out = []
    for m in re.finditer(rb'\x0f\x00.{4}game:' + bytes([92, 92]), carbin, re.S):
        s = m.start()
        for k in range(1, 65):
            o = s - 4 * k - 4
            if o >= 0 and _u32(carbin, o) == k:
                out.append((o + 4, [_u32(carbin, o + 4 + 4 * j) for j in range(k)]))
                break
    return out


def model_materials(carbin, part):
    """The carbin's list for a model (its path in the car's zip, e.g. scene/Exterior/Doors/doorLF_a.modelbin):
    [(name, paint zones)], one for each of the model's MatIs, in their order (the zones non-zero for car paint
    the game paints: 1 the body, 4 the hood, 8 the mirrors, 16 the wing on the 2015 Mustang GT; car paint with 0
    stays unpainted). After the model's path: a 4x4 matrix, a u16, its bone's name (u32 length, text), 3 bytes, the
    draw groups (i32), the carbin's own MatIs for the model (u32 count, then u32 length, name, u32 size, the bundle
    each: FH2's M5 has two for its dash pad and three for the dash under it), u32 count, then (u32 length, name, u32
    zones) each. None if the carbin doesn't name the model."""
    tail = bytes([92]) + part.replace('/', '\\').lower().encode()
    p = carbin.lower().find(tail)
    if p < 0:
        return None
    p += len(tail) + 64 + 2
    p += 4 + _u32(carbin, p) + 7
    own = _u32(carbin, p)
    p += 4
    for _ in range(own):
        p += 4 + _u32(carbin, p)  # its name
        p += 4 + _u32(carbin, p)  # its bundle
    count = _u32(carbin, p)
    p += 4
    out = []
    for _ in range(count):
        n = _u32(carbin, p)
        out.append((carbin[p + 4:p + 4 + n].decode('latin-1'), _u32(carbin, p + 4 + n)))
        p += 8 + n
    return out


def model_ao(carbin):
    """{model path in the car's zip (scene/..., lower case): [the AO maps it reads, file names in lower case]}: the
    carbin names a model's AO maps (..._AO.swatchbin) after its path and before the next model's."""
    models = [(m.start(), m.group().decode('latin-1').lower()) for m in re.finditer(rb'(?i)game:[ -~]+?\.modelbin', carbin)]
    aos = [(m.start(), m.group().decode('latin-1').lower()) for m in re.finditer(rb'(?i)game:[ -~]+?_ao\.swatchbin', carbin)]
    out = {}
    for i, (o, path) in enumerate(models):
        end = models[i + 1][0] if i + 1 < len(models) else len(carbin)
        rel = 'scene' + path.replace('\\', '/').split('/scene', 1)[-1]
        out.setdefault(rel, sorted({a.replace('\\', '/').split('/')[-1] for p, a in aos if o < p < end}))
    return out


def stock_fit(data):
    """(stock, replaces) of a carbin (its bytes): stock, {model path in the car's zip (scene/..., lower case)} of the
    models drawn on the car as it leaves the Autoshow (its parts', and an upgradable part's drawn for an upgrade
    marked stock whose body is the stock one); replaces, {model path: {stock model paths}} for every other model of
    an upgradable part, the stock models of that part not drawn with it (in every upgrade it is drawn for). Names
    don't tell: bumperF_a_kit is the stock bumper of eight packs' cars and hood_raceCI an upgrade, and the F-Type
    '15's race bumper is drawn over its stock one, which stays. Except FH2's race parts among the fixed ones (_race:
    the Huracan's wing_race), which its race upgrades draw: not stock."""
    s = read(data)

    def key(m):
        return 'scene' + m['path'].lower().replace('\\', '/').split('/scene', 1)[-1]
    # FH2 lists its race parts (wing_race, bumperF_race) among the fixed parts, drawn only with its race upgrades
    stock = {key(m) for p in s['parts'] for m in p['models']
             if not re.search(r'_race(__slod)?\.modelbin$', key(m))}
    replaces = {}
    for u in s['upgradable']:
        drawn = {}  # {upgrade Id: {model paths}}
        for g in u['upgrades']:
            drawn.setdefault(g['id'], set()).update(key(m) for m in g['models'])
        for ids, m in u['shared']:
            for i in ids:
                drawn.setdefault(i, set()).add(key(m))
        own = set()
        for g in u['upgrades']:
            if g['stock'] and g['parent_stock']:
                own |= drawn.get(g['id'], set())
        stock |= own
        for i, models in drawn.items():
            for m in models - own:
                gone = own - models
                replaces[m] = replaces[m] & gone if m in replaces else gone
    return stock, replaces


def model_places(carbin):
    """{model path in the car's zip (scene/..., lower case): [where the carbin draws it: 4 x 4 matrices, one for
    each place]}. Each model's path (u32 length, then the text) is followed by its matrix, 16 floats in rows: a
    model point p is drawn at p @ M[:3, :3] + M[3, :3] (car space). Calipers have their own, apart from their rotors
    (FH2's 2015 Mustang GT's rear calipers: 14 cm behind the hub and turned 15 degrees; FH6's GTD's rear ones: at
    the hub, the model having the caliper where it goes), and right-side ones in FH6 are its left-side models'
    matrices mirrored (x -1). FH6's carbins have them laid out the same way."""
    out = {}
    for m in re.finditer(rb'(?i)game:\\media\\cars\\[ -~]+?\.modelbin', carbin):
        s, e = m.span()
        if s < 4 or _u32(carbin, s - 4) != e - s or e + 64 > len(carbin):
            continue
        rows = struct.unpack_from('<16f', carbin, e)
        rel = 'scene' + m.group().decode('latin-1').lower().replace('\\', '/').split('/scene', 1)[-1]
        out.setdefault(rel, []).append([list(rows[4 * k:4 * k + 4]) for k in range(4)])
    return out


def own_part_ids(carbin, car_id, own_body=False):
    """Where the carbin names Ids of the car's own: [(offset, n)], the Id there being car_id * 1000 + n. They're
    its rear wing's part Ids; with `own_body` (a copy that gets a body of its own, numbered as the car), its
    body's part Ids and body Id too: every Id of the car's in its sections and part lists."""
    base = car_id * 1000
    secs = sections(carbin, car_id)
    sites = []
    for i, (p, kind, entries) in enumerate(secs):
        car_level = all(body == 0xFFFFFFFF for _, _, body in entries)
        if not entries or not (car_level or own_body):
            continue
        ids = {pid for _, pid, _ in entries}
        sites += [(o, pid - base) for o, pid, _ in entries]
        sites += [(o + 4, body - base) for o, _, body in entries if body != 0xFFFFFFFF]
        end = secs[i + 1][0] if i + 1 < len(secs) else len(carbin)
        for o, listed in part_lists(carbin):
            if p < o < end and (all(x in ids for x in listed) or own_body and all(base <= x < base + 1000 for x in listed)):
                sites += [(o + 4 * j, x - base) for j, x in enumerate(listed)]
    return sorted(set(sites))


# --------------------------------------------------------------------------------------------------- the whole carbin
#
# A full reader and writer, and FH6's version (scene 7, models 21) made FH2's (scene 5, models 15). The layout is
# ForzaTools.Bundles' CarbinParser.cs (ForzaTech Studio, https://github.com/D3FEKT/ForzaTechStudio; ForzaTools,
# https://github.com/Nenkai/ForzaTools; both MIT, Copyright (c) 2023 Nenkai: see NOTICE), ported field for field;
# the conversion's FH2 rules (paint zones, draw groups, the upgradable car body) are ours, from pairing the models of
# the 177 cars both games have (docs/research/forzatech-studio.md section 3). Strings are a u32 length and the text.
#
#   scene: u16 version (FH2 5, FH6 7, Forza Motorsport 10 or 11); 16-byte build GUID (v3+); u8 build strict (v5+);
#          u32 the car's Id; media name; skeleton path; u16 LOD flags (v2+); u32 n parts; u32 n upgradable parts;
#          u8, u8 (Horizon v6+, v7+)
#   part: u8 type (scene v4+), u16 version (2), u32 type, u32 n models, the models, 8 floats bounds (v2+)
#   upgradable part: u16 version (3), u32 type, u32 n upgrades (u16 version, u8 level, u8 stock, i32 Id, i32 body Id
#          (-1 the car's own), u8 parent is stock, (v < 3) inline models, (v2+) bounds), (v3+) u32 n shared models
#          (u32 n, n x i32 upgrade Ids, the model)
#   model: u16 version (FH2 15, FH6 21), path, 16 floats (rows), u16 LOD flags (v5+; u32 0 before), bone name,
#          i16 bone index, u8 snap to parent, i32 draw groups, (v < 9) AO path, (v2+) material overrides
#          (u32 n: string, u32 length, bytes), (v3+) paint list (u32 n: MatI name, value: u32, u64 at v21+), (v6+) u8
#          droppable (then f32, i32), (v8+) f32 break amount, (v9+) AO maps (u32 n: u16 version, path, u32 part type,
#          i32 part Id, (v2+) 16-byte GUID else i16 + u8, u8 default, (v3+) i8 LOD test, i8 LOD value), (v10+) u8
#          interior windshield, (v11+) u8, u8, u32 x 4 (receives impact, splatter, damage, dirt, oil, rubber), (v12+)
#          assembly name, (v13+) 16-byte GUID, (v14+) 16-byte drop GUID and a u32, Horizon (v15+) i32 (unknown flags),
#          Horizon v16+ / Motorsport v15+ damage GUIDs (u32 n, 16 bytes each), then Horizon: (v17+) u8 Id, (v18+) u32,
#          (v21+) u32 flag and a path; Motorsport: (v16+) u32, (v17+) u8, (v18+) path, (v19+) path, (v20+) u8 u32 u32 u8 u8
#
# Forza Motorsport (2023) is scene 10 or 11, part 3, upgradable part 4, upgrade 4, model 21, AO map 3, and the
# Motorsport model layout. None of those versions adds a field: the scene has no u8, u8 at its end, and the part
# types are the newer numbering (44 the wheels, where FH2 and FH6 have 43; the same below 42). A model's paint values
# are u64, but FH2's zone bits, not FH6's hashes. Its Motorsport fields (ForzaTools' names; docs/forza-motorsport.md
# has what each holds): 'm16' receives rain, 'm17' proxy LOD Id (1..n in a carbin, 0 none), 'm18' the bent-normal
# map's path, 'm19' the detail map's (FH6's 'h21_path'), 'm20' is interior, is the left side window, is the right
# one, is a NASCAR wiper, is a licence plate. All 682 of its carbins read to their last byte and write back the same.

MOTORSPORT_SCENE = 8  # scene versions from here are Forza Motorsport's (10 and 11 seen; FH6's is 7)


class _R:
    def __init__(self, b):
        self.b, self.p = b, 0

    def take(self, fmt):
        v = struct.unpack_from('<' + fmt, self.b, self.p)
        self.p += struct.calcsize('<' + fmt)
        return v[0] if len(v) == 1 else v

    def raw(self, n):
        v = self.b[self.p:self.p + n]
        self.p += n
        return v

    def text(self):
        return self.raw(self.take('I')).decode('latin-1')


class _W:
    def __init__(self):
        self.parts = []

    def put(self, fmt, *v):
        self.parts.append(struct.pack('<' + fmt, *v))

    def raw(self, b):
        self.parts.append(bytes(b))

    def text(self, s):
        e = s.encode('latin-1')
        self.put('I', len(e))
        self.raw(e)

    def bytes(self):
        return b''.join(self.parts)


def _read_model(r, horizon):
    m = {'ver': r.take('H')}
    v = m['ver']
    m['path'] = r.text()
    m['matrix'] = list(r.take('16f'))
    m['lod'] = r.take('H') if v >= 5 else r.take('I')
    m['bone'], m['bone_index'], m['snap'], m['draw_groups'] = r.text(), r.take('h'), r.take('B'), r.take('i')
    if v < 9:
        m['ao_path'] = r.text()
    if v >= 2:
        m['overrides'] = [(r.text(), r.raw(r.take('I'))) for _ in range(r.take('I'))]
    if v >= 3:
        m['paint'] = [(r.text(), r.take('Q' if v >= 21 else 'I')) for _ in range(r.take('I'))]
    if v >= 6:
        m['drop'] = r.take('B')
        if m['drop']:
            m['drop_value'], m['drop_part'] = r.take('f'), r.take('i')
    if v >= 8:
        m['break'] = r.take('f')
    if v >= 9:
        m['ao'] = []
        for _ in range(r.take('I')):
            a = {'ver': r.take('H')}
            a['path'], a['part_type'], a['part'] = r.text(), r.take('I'), r.take('i')
            a['guid'] = r.raw(16) if a['ver'] >= 2 else r.raw(3)
            a['default'] = r.take('B')
            if a['ver'] >= 3:
                a['lod_test'], a['lod_value'] = r.take('b'), r.take('b')
            m['ao'].append(a)
    if v >= 10:
        m['interior_windshield'] = r.take('B')
    if v >= 11:
        m['receives'] = list(r.take('BBIIII'))
    if v >= 12:
        m['assembly'] = r.text()
    if v >= 13:
        m['guid'] = r.raw(16)
    if v >= 14:
        m['drop_guid'], m['u14'] = r.raw(16), r.take('I')
    if horizon and v >= 15:
        m['h15'] = r.take('i')
    if (not horizon and v >= 15) or (horizon and v >= 16):
        m['damage'] = [r.raw(16) for _ in range(r.take('I'))]
    if horizon:
        if v >= 17:
            m['h17'] = r.take('B')
        if v >= 18:
            m['h18'] = r.take('I')
        if v >= 21:
            m['h21_flag'], m['h21_path'] = r.take('I'), r.text()
    else:
        if v >= 16:
            m['m16'] = r.take('I')
        if v >= 17:
            m['m17'] = r.take('B')
        if v >= 18:
            m['m18'] = r.text()
        if v >= 19:
            m['m19'] = r.text()
        if v >= 20:
            m['m20'] = list(r.take('BIIBB'))
    return m


def _write_model(w, m, horizon):
    v = m['ver']
    w.put('H', v)
    w.text(m['path'])
    w.put('16f', *m['matrix'])
    w.put('H' if v >= 5 else 'I', m['lod'])
    w.text(m['bone'])
    w.put('hBi', m['bone_index'], m['snap'], m['draw_groups'])
    if v < 9:
        w.text(m['ao_path'])
    if v >= 2:
        w.put('I', len(m['overrides']))
        for k, d in m['overrides']:
            w.text(k)
            w.put('I', len(d))
            w.raw(d)
    if v >= 3:
        w.put('I', len(m['paint']))
        for k, val in m['paint']:
            w.text(k)
            w.put('Q' if v >= 21 else 'I', val)
    if v >= 6:
        w.put('B', m['drop'])
        if m['drop']:
            w.put('fi', m['drop_value'], m['drop_part'])
    if v >= 8:
        w.put('f', m['break'])
    if v >= 9:
        w.put('I', len(m['ao']))
        for a in m['ao']:
            w.put('H', a['ver'])
            w.text(a['path'])
            w.put('Ii', a['part_type'], a['part'])
            w.raw(a['guid'])
            w.put('B', a['default'])
            if a['ver'] >= 3:
                w.put('bb', a['lod_test'], a['lod_value'])
    if v >= 10:
        w.put('B', m['interior_windshield'])
    if v >= 11:
        w.put('BBIIII', *m['receives'])
    if v >= 12:
        w.text(m['assembly'])
    if v >= 13:
        w.raw(m['guid'])
    if v >= 14:
        w.raw(m['drop_guid'])
        w.put('I', m['u14'])
    if horizon and v >= 15:
        w.put('i', m['h15'])
    if (not horizon and v >= 15) or (horizon and v >= 16):
        w.put('I', len(m['damage']))
        for g in m['damage']:
            w.raw(g)
    if horizon:
        if v >= 17:
            w.put('B', m['h17'])
        if v >= 18:
            w.put('I', m['h18'])
        if v >= 21:
            w.put('I', m['h21_flag'])
            w.text(m['h21_path'])
    else:
        if v >= 16:
            w.put('I', m['m16'])
        if v >= 17:
            w.put('B', m['m17'])
        if v >= 18:
            w.text(m['m18'])
        if v >= 19:
            w.text(m['m19'])
        if v >= 20:
            w.put('BIIBB', *m['m20'])


def read(data, horizon=None):
    """A carbin as a dict (scene, parts, upgradable parts, models); `horizon`: FH2's and FH6's model layout (False:
    Motorsport's; None: by the scene version, Motorsport's from MOTORSPORT_SCENE up). Raises ValueError if it doesn't
    read to its last byte."""
    r = _R(data)
    s = {'ver': r.take('H')}
    v = s['ver']
    if horizon is None:
        horizon = v < MOTORSPORT_SCENE
    if v >= 3:
        s['guid'] = r.raw(16)
    if v >= 5:
        s['strict'] = r.take('B')
    s['car'], s['media'], s['skeleton'] = r.take('I'), r.text(), r.text()
    if v >= 2:
        s['lod'] = r.take('H')
    s['parts'] = []
    for _ in range(r.take('I')):
        p = {'type8': r.take('B') if v >= 4 else None, 'ver': r.take('H'), 'type': r.take('I')}
        p['models'] = [_read_model(r, horizon) for _ in range(r.take('I'))]
        p['bounds'] = list(r.take('8f')) if p['ver'] >= 2 else None
        s['parts'].append(p)
    s['upgradable'] = []
    for _ in range(r.take('I')):
        u = {'ver': r.take('H'), 'type': r.take('I'), 'upgrades': [], 'shared': []}
        for _ in range(r.take('I')):
            g = {'ver': r.take('H'), 'level': r.take('B'), 'stock': r.take('B'), 'id': r.take('i'), 'body': r.take('i'),
                 'parent_stock': r.take('B')}
            g['models'] = [_read_model(r, horizon) for _ in range(r.take('I'))] if g['ver'] < 3 else []
            g['bounds'] = list(r.take('8f')) if g['ver'] >= 2 else None
            u['upgrades'].append(g)
        if u['ver'] >= 3:
            for _ in range(r.take('I')):
                ids = [r.take('i') for _ in range(r.take('I'))]
                u['shared'].append((ids, _read_model(r, horizon)))
        s['upgradable'].append(u)
    if horizon and v >= 6:
        s['u6'] = r.take('B')
    if horizon and v >= 7:
        s['u7'] = r.take('B')
    if r.p != len(data):
        raise ValueError(f'carbin read to {r.p} of {len(data)} bytes')
    return s


def write(s, horizon=None):
    """The carbin bytes of read()'s dict (`horizon` as read()'s)."""
    w = _W()
    v = s['ver']
    if horizon is None:
        horizon = v < MOTORSPORT_SCENE
    w.put('H', v)
    if v >= 3:
        w.raw(s['guid'])
    if v >= 5:
        w.put('B', s['strict'])
    w.put('I', s['car'])
    w.text(s['media'])
    w.text(s['skeleton'])
    if v >= 2:
        w.put('H', s['lod'])
    w.put('I', len(s['parts']))
    for p in s['parts']:
        if v >= 4:
            w.put('B', p['type8'])
        w.put('HII', p['ver'], p['type'], len(p['models']))
        for m in p['models']:
            _write_model(w, m, horizon)
        if p['ver'] >= 2:
            w.put('8f', *p['bounds'])
    w.put('I', len(s['upgradable']))
    for u in s['upgradable']:
        w.put('HII', u['ver'], u['type'], len(u['upgrades']))
        for g in u['upgrades']:
            w.put('HBBiiB', g['ver'], g['level'], g['stock'], g['id'], g['body'], g['parent_stock'])
            if g['ver'] < 3:
                w.put('I', len(g['models']))
                for m in g['models']:
                    _write_model(w, m, horizon)
            if g['ver'] >= 2:
                w.put('8f', *g['bounds'])
        if u['ver'] >= 3:
            w.put('I', len(u['shared']))
            for ids, m in u['shared']:
                w.put('I', len(ids))
                for i in ids:
                    w.put('i', i)
                _write_model(w, m, horizon)
    if horizon and v >= 6:
        w.put('B', s['u6'])
    if horizon and v >= 7:
        w.put('B', s['u7'])
    return w.bytes()


def all_models(s):
    """(where: 'part' or 'shared', part type, model) for each model of read()'s dict."""
    for p in s['parts']:
        for m in p['models']:
            yield 'part', p['type'], m
    for u in s['upgradable']:
        for g in u['upgrades']:
            for m in g['models']:
                yield 'inline', u['type'], m
        for _, m in u['shared']:
            yield 'shared', u['type'], m


INSIDE_GLASS_RECEIVES = [0, 0, 1, 0, 0, 0]  # damage only: the stock GT40's inside panes


def _inside_glass(m):
    """An inside window pane: glass under the interior folder, named glass...int (glassFint, glassLFint, glassRint)."""
    p = m['path'].replace('\\', '/').lower()
    leaf = p.split('/')[-1].removesuffix('.modelbin').replace('__slod', '').removesuffix('_a')
    return '/interior/' in p and leaf.startswith('glass') and leaf.endswith('int')


def inside_glass(s):
    """Each inside window pane of `s` given INSIDE_GLASS_RECEIVES (of impact, splatter, damage, dirt, oil, rubber:
    damage only). A pack built on the FH6 or Forza Motorsport car's own carbin had that game's values: the Chevron
    B16's four panes took splatter and dirt ([1, 1, 1, 1, 0, 0]) and in game its windscreen showed dark drop-shaped
    blotches from outside; with damage only, as the GT40 it is built on has them, they were gone (2026-12-09). The
    base car's own values were not taken: over 120 builds they differ widely, and some (the Volvo 850's
    Mercedes 190E, [1, 1, 1, 0, 0, 0]) would have added splatter. Changes `s` in place and returns (name, old, new)
    for each pane changed."""
    done = []
    for _, _, m in all_models(s):
        if _inside_glass(m) and list(m['receives']) != INSIDE_GLASS_RECEIVES:
            name = m['path'].replace('\\', '/').lower().split('/')[-1].removesuffix('.modelbin')
            done.append((name, list(m['receives']), list(INSIDE_GLASS_RECEIVES)))
            m['receives'] = list(INSIDE_GLASS_RECEIVES)
    return done


WINDOW_ASSEMBLIES = ('windows', 'interiorwindows')
SHADOW_GROUP = 4


def window_shadow(s):
    """Each window model of `s` (its assembly Windows or InteriorWindows) in the shadow draw group (4), as FH2's own
    are: over the stock cars the outside windows are 5 (exterior, shadow) and the inside panes 7 (exterior,
    cockpit, shadow), every one with 4. Forza Motorsport's and FH6's glass hasn't it, and a Motorsport M3-GTR's rear
    window defrost lines were seen only from inside (2026-12-09). Changes `s` in place and returns (name, old, new)
    for each model changed."""
    done = []
    for _, _, m in all_models(s):
        if str(m.get('assembly', '')).lower() in WINDOW_ASSEMBLIES and not m['draw_groups'] & SHADOW_GROUP:
            name = m['path'].replace('\\', '/').lower().split('/')[-1].removesuffix('.modelbin')
            done.append((name, m['draw_groups'], m['draw_groups'] | SHADOW_GROUP))
            m['draw_groups'] |= SHADOW_GROUP
    return done


def fnv1a64(text):
    h = 0xcbf29ce484222325
    for c in text.encode():
        h = ((h ^ c) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h


# FH6's paint groups (its paint values are their names' FNV-1a 64 hashes) as FH2's paint zone bits, from the models
# of the cars both games have (2,022 of 2,070 Body pairs agree, and so on; the research notes have the counts); the
# p_ wing groups FH6 paints with the wing, the u_ ones it calls unpainted; anything else (rims, brakes, trims, the
# overrides) is 0, as FH2 has them
PAINT_ZONES = {'Body': 1, 'Stripes': 2, 'Stripes0': 2, 'Stripes1': 2, 'Stripes2': 2, 'Hood': 4, 'Mirror': 8, 'Wing': 16,
               'p_WingEndPlates': 16, 'p_WingPlane': 16, 'p_WingStruts': 16, 'WindowTint': 128, 'Body_SecondaryColor': 256,
               'Hood_SecondaryColor': 512, 'Mirror_SecondaryColor': 1024, 'Wing_SecondaryColor': 2048,
               'Body_TertiaryColor': 4096, 'Hood_TertiaryColor': 8192, 'Mirror_TertiaryColor': 16384,
               'Wing_TertiaryColor': 32768, 'Wheel1': 262144}
ZONE_OF_HASH = {fnv1a64(k): v for k, v in PAINT_ZONES.items()}
CAR_BODY = 2  # the car body part's type: FH6 also has it as an upgradable part, FH2 never
FH2_SCENE, FH2_MODEL = 5, 15
FH6_SCENE, FH6_MODEL = 7, 21  # from this model version a paint value is the hash of its group's name (64 bits);
#                               below it, zone bits (FH5's models are 18, in scene 6)


def _fh2_model(m):
    """An FH6 (v21) model as FH2's v15: its v16-v21 fields dropped (damage GUIDs, the per-model Id, the u32 that's 1
    everywhere, the detail texture), paint values as FH2's zone bits, draw group 0x20 cleared (FH6 39 is FH2 7, 47 is
    15...: no FH2 model has it), the unknown v15 flags as FH6 has them."""
    m = dict(m)
    m['ver'] = FH2_MODEL
    m['paint'] = [(k, ZONE_OF_HASH.get(val, 0)) for k, val in m.get('paint', [])]
    m['draw_groups'] &= ~0x20
    for k in ('damage', 'h17', 'h18', 'h21_flag', 'h21_path'):
        m.pop(k, None)
    return m


def fh6_to_fh2(s, bodies=False):
    """An FH6 carbin (read()'s dict, scene 7) as an FH2 one (scene 5, models 15). FH6's upgradable car body (120 of
    its carbins have their body only there): its stock models go into the plain car body part (made, with the stock
    upgrade's bounds, when there's none), its other bodies left out; with `bodies`, it stays an upgradable part, as
    FH6 has it (the two games' part and upgrade records are the same versions: 2, 3 and 3)."""
    return _to_fh2(s, _fh2_model, bodies)


FH2_PAINT = sum(set(PAINT_ZONES.values()))  # every paint zone bit FH2 has (0x4FF9F)


def _fh2_model_fh5(m):
    """An FH5 (v18, Horizon layout) model as FH2's v15: its damage GUIDs, the per-model Id (h17) and the u32 that is 1
    everywhere (h18) dropped; its paint values cut to the zone bits FH2 has (they are FH2's bits already, in 32 bits:
    against FH2's own carbins of the 237 cars both games have, 67,620 of 67,754 paint entries come out as FH2 has
    them; 588 of FH5's 469,844 have a bit FH2 has no zone for); draw group 0x20 cleared, as FH6's (18,021 of 19,017
    models then as FH2's)."""
    m = dict(m)
    m['ver'] = FH2_MODEL
    m['paint'] = [(k, val & FH2_PAINT) for k, val in m.get('paint', [])]
    m['draw_groups'] &= ~0x20
    for k in ('damage', 'h17', 'h18'):
        m.pop(k, None)
    return m


def fh5_to_fh2(s, bodies=False):
    """An FH5 carbin (read()'s dict, scene 6, models 18) as an FH2 one (scene 5, models 15), each model by
    _fh2_model_fh5(). fh6_to_fh2() is wrong for one: it looks the paint values up as FH6's hashes, so every one comes
    out 0 and the car takes no paint. Its part, upgradable part and upgrade records are FH2's versions (2, 3, 3); its
    upgradable car body (108 of its 933 carbins have one) as fh6_to_fh2() has FH6's, `bodies` too. All 933 of FH5's
    convert, write and read back as FH2's (docs/forza-horizon-5.md has the counts against FH2's own)."""
    return _to_fh2(s, _fh2_model_fh5, bodies)


GROUP_OF_ZONE = {}  # an FH2 paint zone bit's FH6 paint group: the first name PAINT_ZONES has for it (2: Stripes)
for _name, _bit in PAINT_ZONES.items():
    GROUP_OF_ZONE.setdefault(_bit, _name)


def as_fh6(s):
    """read()'s dict of an FH5 carbin in the form read() gives FH6's, for code written for FH6's (fh6_car.py reads a
    car's paint lists, parts and kits from it): scene 7, models 21, each paint value the hash of the FH6 group named
    for its zone bit, no detail texture. Every one of FH5's 469,844 paint values holds one of FH2's zone bits or none,
    so the group is exact; a bit FH2 has no zone for (588 of them) becomes 0, as fh5_to_fh2() has it. fh6_to_fh2() of
    the result is fh5_to_fh2() of the file, byte for byte, for all 933 (check). Any other carbin (FH6's, Forza
    Motorsport's, one with no model) is returned as it is."""
    vers = {m['ver'] for _, _, m in all_models(s)}
    if s['ver'] >= MOTORSPORT_SCENE or not vers or max(vers) >= FH6_MODEL:
        return s

    def model(m):
        m = dict(m)
        m['ver'] = FH6_MODEL
        m['paint'] = [(k, fnv1a64(GROUP_OF_ZONE[val & FH2_PAINT]) if val & FH2_PAINT in GROUP_OF_ZONE else 0)
                      for k, val in m.get('paint', [])]
        m.setdefault('damage', [])
        m.setdefault('h17', 0)
        m.setdefault('h18', 1)
        m.update(h21_flag=0, h21_path='')
        return m
    s = dict(s, ver=FH6_SCENE, u7=1)
    s.setdefault('u6', 1)
    s['parts'] = [dict(p, models=[model(m) for m in p['models']]) for p in s['parts']]
    s['upgradable'] = [dict(u, upgrades=[dict(g, models=[model(m) for m in g['models']]) for g in u['upgrades']],
                            shared=[(ids, model(m)) for ids, m in u['shared']]) for u in s['upgradable']]
    return s


def _fh2_type(t):
    """A Forza Motorsport part type as FH2's and FH6's: the older numbering has no Ballast (42), so the motor parts
    (43) are 42 and the wheels (44) 43; below 42, and -1 (none), the same. No carbin of the game has 42, 43 or 45."""
    return t - 1 if 42 < t < 0xFFFFFFFF else t


def _fh2_model_fm(m):
    """A Forza Motorsport (v21, Motorsport layout) model as FH2's v15: its damage GUIDs and Motorsport fields dropped
    (the proxy LOD Id, the bent-normal and detail maps, the interior, side window and plate flags); its paint values
    cut to the zone bits FH2 has (they are FH2's bits already: against FH2's own carbins of the 184 cars both games
    have, 66,167 of 66,433 paint entries come out as FH2 has them; brakes 32, rims 64 and the bits from 2^30 up are 0
    in FH2); draw group 0x20 cleared, as FH6's (19,485 of 20,684 models then as FH2's); FH2's i32 after the drop GUID
    ('h15') from 'm16', receives rain (FH2's is that for 18,497 of the 20,684); its AO maps' LOD value 15 made the 31
    every FH2 carbin has. LOD flags stay: a __SLOD model keeps 1 (the showroom LOD alone) and the model beside it its
    LODs from there down, as FH2's own __SLOD pairs have them (926 models in 257 of its cars: 1 beside 126 or 62)."""
    m = dict(m)
    m['ver'] = FH2_MODEL
    m['paint'] = [(k, val & FH2_PAINT) for k, val in m.get('paint', [])]
    m['draw_groups'] &= ~0x20
    m['h15'] = m.get('m16', 0)
    ao = []
    for a in m.get('ao', []):
        a = dict(a, part_type=_fh2_type(a['part_type']))
        if (a.get('lod_test'), a.get('lod_value')) == (0, 15):
            a['lod_value'] = 31
        ao.append(a)
    m['ao'] = ao
    for k in ('damage', 'm16', 'm17', 'm18', 'm19', 'm20'):
        m.pop(k, None)
    return m


def fm_to_fh2(s, bodies=False):
    """A Forza Motorsport carbin (read()'s dict, scene 10 or 11) as an FH2 one (scene 5, models 15): its part,
    upgradable part and upgrade records as FH2's versions (2, 3, 3; they are laid out the same), its part types as
    FH2 numbers them, its models by _fh2_model_fm(). Both models of each __SLOD pair are kept. Its upgradable car
    body (83 of its carbins have one) as fh6_to_fh2() has FH6's, `bodies` too."""
    s = dict(s)
    s['parts'] = [dict(p, ver=2, type8=_fh2_type(p['type8']), type=_fh2_type(p['type'])) for p in s['parts']]
    s['upgradable'] = [dict(u, ver=3, type=_fh2_type(u['type']), upgrades=[dict(g, ver=3) for g in u['upgrades']])
                       for u in s['upgradable']]
    return _to_fh2(s, _fh2_model_fm, bodies)


def to_fh2(s, bodies=False):
    """Any of the games' carbins as FH2's, by the rule its file needs: fm_to_fh2() for a Forza Motorsport scene,
    fh5_to_fh2() for a Horizon one whose models are all older than FH6_MODEL (FH5's are 18: their paint values are
    zone bits), else fh6_to_fh2() for FH6's (a mod car's zip can be either of those games' car; and one as_fh6() made
    FH6's form is FH6's here)."""
    if s['ver'] >= MOTORSPORT_SCENE:
        return fm_to_fh2(s, bodies)
    vers = {m['ver'] for _, _, m in all_models(s)}
    if vers and max(vers) < FH6_MODEL:
        return fh5_to_fh2(s, bodies)
    return fh6_to_fh2(s, bodies)


def _to_fh2(s, _fh2_model, bodies):
    """fh6_to_fh2() and fm_to_fh2(): the scene as FH2's, each model by `_fh2_model`."""
    s = dict(s)
    s['ver'] = FH2_SCENE
    s.pop('u6', None)
    s.pop('u7', None)
    s['parts'] = [dict(p, models=[_fh2_model(m) for m in p['models']]) for p in s['parts']]
    upgradable = []
    for u in s['upgradable']:
        if u['type'] == CAR_BODY and not bodies:
            stock = {g['id'] for g in u['upgrades'] if g['stock']}
            body = next((p for p in s['parts'] if p['type'] == CAR_BODY), None)
            if body is None:
                bounds = next((g['bounds'] for g in u['upgrades'] if g['stock'] and g['bounds']), [0.0] * 8)
                body = {'type8': CAR_BODY, 'ver': 2, 'type': CAR_BODY, 'models': [], 'bounds': bounds}
                s['parts'].append(body)
            body['models'] += [_fh2_model(m) for ids, m in u['shared'] if stock & set(ids)]
            continue
        upgradable.append(dict(u, upgrades=[dict(g, models=[_fh2_model(m) for m in g['models']]) for g in u['upgrades']],
                               shared=[(ids, _fh2_model(m)) for ids, m in u['shared']]))
    s['upgradable'] = upgradable
    return s


def _check(fh2_cars, fh6_cars=None, fm_cars=None, fh5_cars=None):
    """Every FH2 carbin read and written back byte for byte; every FH6 one converted, written and read back; every
    Forza Motorsport one (the zips of its pcfamily cars folder, by fmzip) read and written back; every FH5 one written
    back, converted by the rule to_fh2() picks (which must be fh5_to_fh2()) and read back, and as_fh6() of it written,
    read back and converted as FH6's to the same bytes. '-' leaves a folder out."""
    fh6_cars, fm_cars, fh5_cars = (None if f == '-' else f for f in (fh6_cars, fm_cars, fh5_cars))
    import glob
    import os
    import zipfile

    def carbins(folder):
        for zp in sorted(glob.glob(os.path.join(folder, '*.zip'))):
            try:
                with zipfile.ZipFile(zp) as z:
                    n = next((x for x in z.namelist() if x.lower().endswith('.carbin')), None)
                    if n:
                        yield os.path.basename(zp)[:-4], z.read(n)
            except zipfile.BadZipFile:
                continue
    same = bad = 0
    for car, data in carbins(fh2_cars):
        try:
            ok = write(read(data)) == data
        except Exception as e:
            print(f'  FH2 {car}: {e}')
            ok = False
        same += ok
        bad += not ok
    print(f'FH2: {same} carbins written back byte for byte, {bad} not')
    if fh6_cars:
        same = bad = 0
        zones = {}
        for car, data in carbins(fh6_cars):
            try:
                s = read(data)
                assert write(s) == data, 'not written back byte for byte'
                out = write(fh6_to_fh2(s))
                back = read(out)
                assert back['ver'] == FH2_SCENE and all(m['ver'] == FH2_MODEL for _, _, m in all_models(back))
                for _, _, m in all_models(back):
                    for _, z in m['paint']:
                        zones[z] = zones.get(z, 0) + 1
                same += 1
            except Exception as e:
                print(f'  FH6 {car}: {e}')
                bad += 1
        print(f'FH6: {same} carbins converted to FH2\'s and read back, {bad} not; paint zones used {dict(sorted(zones.items()))}')
    if fm_cars:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # for python -I, which leaves it out
        import fmzip
        same = bad = 0
        zones = {}
        for zp in sorted(glob.glob(os.path.join(fm_cars, '*.zip'))):
            try:
                z = fmzip.open_zip(zp)
                data = z.read(next(x for x in z.namelist() if x.lower().endswith('.carbin')))
                s = read(data)
                assert write(s) == data, 'not written back byte for byte'
                back = read(write(fm_to_fh2(s)))
                assert back['ver'] == FH2_SCENE and all(m['ver'] == FH2_MODEL for _, _, m in all_models(back))
                for _, _, m in all_models(back):
                    for _, zone in m['paint']:
                        zones[zone] = zones.get(zone, 0) + 1
                same += 1
            except Exception as e:
                print(f'  Forza Motorsport {os.path.basename(zp)[:-4]}: {e}')
                bad += 1
        print(f'Forza Motorsport: {same} carbins written back byte for byte, converted to FH2\'s and read back, {bad} not; '
              f'paint zones used {dict(sorted(zones.items()))}')
    if fh5_cars:
        same = bad = 0
        zones = {}
        for car, data in carbins(fh5_cars):
            try:
                s = read(data)
                assert write(s) == data, 'not written back byte for byte'
                out = write(to_fh2(s))
                assert out == write(fh5_to_fh2(s)), 'to_fh2() took another rule than FH5\'s'
                as6 = as_fh6(s)
                assert read(write(as6)) == as6, 'as_fh6() isn\'t read back as it was written'
                assert write(to_fh2(as6)) == out, 'to_fh2(as_fh6()) isn\'t fh5_to_fh2()'
                back = read(out)
                assert back['ver'] == FH2_SCENE and all(m['ver'] == FH2_MODEL for _, _, m in all_models(back))
                for _, _, m in all_models(back):
                    for _, z in m['paint']:
                        zones[z] = zones.get(z, 0) + 1
                same += 1
            except Exception as e:
                print(f'  FH5 {car}: {e}')
                bad += 1
        print(f'FH5: {same} carbins written back byte for byte, converted to FH2\'s and read back, {bad} not; '
              f'paint zones used {dict(sorted(zones.items()))}')


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == 'check':
        _check(sys.argv[2], *sys.argv[3:6])
    elif len(sys.argv) == 4 and sys.argv[1] == 'convert':
        src = read(open(sys.argv[2], 'rb').read())
        open(sys.argv[3], 'wb').write(write(to_fh2(src)))
        print(f'{sys.argv[3]}: FH2\'s version of {sys.argv[2]}')
    else:
        sys.exit('usage: carbin.py check <FH2 media\\cars> [<FH6 media\\cars> [<Forza Motorsport cars> [<FH5 media\\cars>]]] | '
                 'convert <FH6, FH5 or Forza Motorsport .carbin> <FH2 .carbin>')
