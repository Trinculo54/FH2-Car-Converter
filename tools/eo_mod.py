"""eo_mod.py: a car pack as an Extra Options mod, for Azimuth folders that load Extra Options.

With Extra Options loaded the platform can't mount its layer, so it doesn't read fh2-cars (platform.log: "car packs:
... aren't read: Extra Options is loaded"). Extra Options has a loader of its own: each folder in
<Azimuth>\\mods\\Forza Horizon 2 is a mod, with
  mod.json        its id, name, version and files
  database.json   rows to insert, update or delete in gamedbRC.slt (format 2: every column of an inserted row; an
                  update's complete key, the fields it sets and the values they had); no SQL. The whole mod is one
                  transaction on a copy in memory: a conflict or a failed check rolls all of it back
  strings.json    string-table entries by key (the low 16 bits of a `_&<n>` reference)
  media\\          files by their path under the game's media; zips (media\\cars\\<car>.zip) are registered as the
                  game's own, with no zipmanifest.xml
So a pack is exported as one: its SQL run on a copy of the stock database as the platform runs it, and the rows that
differ written as database.json; its cars' names, which the pack gives as text, given string keys in Data_Car.str
(as the platform does from 0xFF00) and written to strings.json; each car's zip with its carbin's part Ids set for the
car's Id (what the platform's place_car_ids does on its temp drive); its thumbnails; and, where SynthWrapper is
installed, the car's engine sound renamed to the synth's in the rows (what SynthWrapper's own SQL does on the
platform's database, which Extra Options' rows are added after) with the base car's bank under that name.

  export(pack, out, mount, ids=None, synth=False, log=print) -> [problems]
  check(out, pack, mount, ids=None, synth=False) -> [problems]   Extra Options' rules, applied offline
  python -I eo_mod.py export|check <pack folder> <mod folder> [--mount M] [--ids platform-car-ids.txt] [--synth yes]
"""
import configparser
import glob
import json
import math
import os
import re
import shutil
import sqlite3
import struct
import sys
import tempfile
import zlib

DATA_CAR_STR = 0xCD49        # the high 16 bits of every Data_Car.str reference (_&<n>)
FIRST_KEY = 0xFF00           # the platform's first key for car names; the game's own end at 0xFEC3
LAST_KEY = 0xFFFE            # 0xFFFF is reserved
MOD_FOLDER = os.path.join('mods', 'Forza Horizon 2')


# ---------------------------------------------------------------------------------------------- the pack

def read_pack(pack):
    """(pack name, version, [{media, base, id, name, engine_sound, engine_sound_base}]) from pack.ini."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.read(os.path.join(pack, 'pack.ini'), encoding='utf-8')
    cars = []
    for s in cp.sections():
        if s.lower().startswith('car '):
            c = cp[s]
            v = c.get('id', '').strip()
            cars.append(dict(media=s[4:].strip(), base=c.get('base'), id=int(v) if v.isdigit() else None,
                             name=c.get('name'), engine_sound=c.get('engine_sound'),
                             engine_sound_base=c.get('engine_sound_base')))
    return (cp.get('pack', 'name', fallback=os.path.basename(os.path.normpath(pack))),
            cp.get('pack', 'version', fallback='1.0'), cars)


def platform_ids(path):
    """{media name lower: car Id} from a platform-car-ids.txt (media TAB id a line), {} without one."""
    out = {}
    if path and os.path.isfile(path):
        for line in open(path, encoding='utf-8', errors='replace'):
            w = line.strip().split('\t')
            if len(w) == 2 and w[1].strip().isdigit():
                out[w[0].strip().lower()] = int(w[1])
    return out


def car_ids(cars, ids=None, stock_ids=()):
    """{media: Id}: the Id the platform gave the car on this install (ids: platform_ids()), which a save holding it
    knows it by; else pack.ini's; else the lowest free one from 3000."""
    ids = ids or {}
    taken = set(stock_ids) | set(ids.values())
    out = {}
    for c in cars:
        cid = ids.get(c['media'].lower()) or c['id']
        if cid is None or (cid in taken and c['media'].lower() not in ids):
            cid = next(n for n in range(3000, 9000) if n not in taken)
        out[c['media']] = cid
        taken.add(cid)
    return out


def merged_db(pack, mount, ids, synth, workdir):
    """A copy of the stock database with the pack's SQL run in it as the platform runs it (each file in name order,
    each in a transaction, {car:<media>} given the car's Id), and, with synth, SynthWrapper's renames. (connection,
    [errors])."""
    path = os.path.join(workdir, 'merged.slt')
    shutil.copyfile(os.path.join(mount, 'media', 'Stripped', 'gamedbRC.slt'), path)
    db = sqlite3.connect(path)
    errors = []
    for sql in sorted(glob.glob(os.path.join(pack, '*.sql')), key=lambda p: os.path.basename(p).lower()):
        text = open(sql, encoding='utf-8').read()
        for media, cid in ids.items():
            text = re.sub(re.escape('{car:' + media + '}'), str(cid), text, flags=re.I)
        try:
            db.executescript('BEGIN;' + text + ';COMMIT;')
        except sqlite3.Error as e:
            db.rollback()
            errors.append(f'{os.path.basename(sql)}: {e}')
    for c in synth or ():
        own = c['engine_sound']
        db.execute("UPDATE Data_Engine SET MediaName = ? WHERE EngineID IN (SELECT EngineID FROM List_UpgradeEngine "
                   "WHERE IsStock = 1 AND Ordinal IN (SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE))",
                   (own, c['media']))
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='Data_Motor'").fetchone():
            db.execute("UPDATE Data_Motor SET MediaName = ? WHERE MotorID IN (SELECT MotorID FROM List_UpgradeMotor "
                       "WHERE IsStock = 1 AND Ordinal IN (SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE))",
                       (own, c['media']))
    db.commit()
    return db, errors


# ---------------------------------------------------------------------------------------------- the rows

def _value(v):
    if isinstance(v, bytes):
        return {'blob_hex': v.hex()}
    if isinstance(v, float) and not math.isfinite(v):
        raise ValueError(f'{v}: not a number JSON can hold')
    return v


def table_info(db, schema, table):
    """(columns, the primary key's columns, or every column where it has none)."""
    info = list(db.execute(f'PRAGMA {schema}.table_info([{table}])'))
    cols = [r[1] for r in info]
    pk = [r[1] for r in sorted((r for r in info if r[5]), key=lambda r: r[5])]
    return cols, pk or cols


def diff(db, stock_path):
    """{table: {key, insert, update, delete}} turning the stock database into db's (Extra Options' format 2): rows
    added (every column), rows whose key is in both with other values (where: the key; set: the changed fields;
    expect: their stock values), rows gone (where and expect: every column)."""
    db.execute('ATTACH DATABASE ? AS old', (stock_path,))
    try:
        tables = {}
        for (t,) in db.execute("SELECT name FROM old.sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
                               "ORDER BY name").fetchall():
            cols, key = table_info(db, 'old', t)
            if table_info(db, 'main', t)[0] != cols:
                raise ValueError(f'{t}: the pack changed its columns (Extra Options takes no schema changes)')
            sel = ', '.join(f'[{c}]' for c in cols)
            added = db.execute(f'SELECT {sel} FROM main.[{t}] EXCEPT SELECT {sel} FROM old.[{t}]').fetchall()
            gone = db.execute(f'SELECT {sel} FROM old.[{t}] EXCEPT SELECT {sel} FROM main.[{t}]').fetchall()
            if not added and not gone:
                continue
            ki = [cols.index(k) for k in key]
            gone_by = {tuple(r[i] for i in ki): r for r in gone}
            ins, upd = [], []
            for r in added:
                k = tuple(r[i] for i in ki)
                was = gone_by.pop(k, None) if key != cols else None
                if was is None:
                    ins.append({c: _value(v) for c, v in zip(cols, r)})
                    continue
                changed = [i for i, c in enumerate(cols) if r[i] != was[i] or type(r[i]) is not type(was[i])]
                upd.append({'where': {key[j]: _value(k[j]) for j in range(len(key))},
                            'set': {cols[i]: _value(r[i]) for i in changed},
                            'expect': {cols[i]: _value(was[i]) for i in changed}})
            dele = [{'where': {c: _value(r[cols.index(c)]) for c in key},
                     'expect': {c: _value(v) for c, v in zip(cols, r)}} for r in gone_by.values()]
            entry = {'key': key}
            if dele:
                entry['delete'] = dele
            if upd:
                entry['update'] = upd
            if ins:
                entry['insert'] = ins
            tables[t] = entry
        return tables
    finally:
        db.execute('DETACH DATABASE old')


def own_colour_ids(tables, cids, stock_colour_ids):
    """The pack's SQL numbers a new car's factory colours (Combo_Colors) after the highest Id there is, so on the
    platform, where packs run one after another, each pack's follow the last's; exported one by one, every pack's
    would ask for the same ones. Combo_Colors.ID is only a row Id (Combo_Colors_Exceptions, a car's colours, go by
    Ordinal and Sequence), so each car's are numbered as the game numbers most of its own: Ordinal x 1000 +
    Sequence. How many changed."""
    t = tables.get('Combo_Colors') or {}
    cars = set(cids.values())
    n = 0
    for r in t.get('insert', []):
        if r.get('Ordinal') in cars and isinstance(r.get('Sequence'), int):
            want = r['Ordinal'] * 1000 + r['Sequence']
            n += r['ID'] != want
            r['ID'] = want
    ids = [r['ID'] for r in t.get('insert', [])]
    if len(set(ids)) != len(ids) or set(ids) & set(stock_colour_ids):
        raise ValueError('Combo_Colors: the cars\' colour Ids (Ordinal x 1000 + Sequence) aren\'t free')
    return n


# ---------------------------------------------------------------------------------------------- names

def used_name_keys(mods_dir, skip=None):
    """The Data_Car.str keys other Extra Options mods' strings.json give (a mod's own folder skipped)."""
    used = set()
    for f in glob.glob(os.path.join(mods_dir, '*', 'strings.json')) if mods_dir else ():
        if skip and os.path.normcase(os.path.dirname(f)) == os.path.normcase(skip):
            continue
        try:
            doc = json.load(open(f, encoding='utf-8'))
            for lang in (doc.get('languages') or {}).values():
                used |= {int(k) for k in (lang.get('Data_Car') or {}) if str(k).isdigit()}
        except (OSError, ValueError, AttributeError):
            continue
    return used


def name_keys(tables, ids, used):
    """Gives each new car's DisplayName and ModelShort that the pack wrote as text a key in Data_Car.str (one key
    for both when they're the same, as the game's own often are), from FIRST_KEY + 2 x (Id - 3000), the next free
    one where that's taken; writes the `_&<n>` reference into the rows. {key: text}."""
    strings = {}
    taken = set(used)
    by_id = {cid: m for m, cid in ids.items()}
    for row in (tables.get('Data_Car') or {}).get('insert', []):
        if row.get('Id') not in by_id:
            continue
        start = FIRST_KEY + 2 * max(0, row['Id'] - 3000)
        texts = {}
        for col in ('DisplayName', 'ModelShort'):
            text = row.get(col)
            if not isinstance(text, str) or text.startswith('_&'):
                continue
            if text not in texts:
                k = start if FIRST_KEY <= start <= LAST_KEY else FIRST_KEY
                tried = 0
                while k in taken:
                    k = FIRST_KEY if k >= LAST_KEY else k + 1
                    tried += 1
                    if tried > LAST_KEY - FIRST_KEY:
                        raise ValueError('no free Data_Car.str key from 0xFF00 left for a car name')
                taken.add(k)
                texts[text] = k
                strings[k] = text
            row[col] = '_&%d' % ((DATA_CAR_STR << 16) | texts[text])
    return strings


# ---------------------------------------------------------------------------------------------- media

def _u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def _stored(data, method):
    """A zip entry's content stored (method 0) or as deflate's stored blocks (8: make_car_pack.py's carbins)."""
    if method == 0:
        return bytes(data)
    if method != 8:
        return None
    out, p = bytearray(), 0
    while True:
        if p + 5 > len(data) or data[p] & 6:
            return None
        ln, nln = struct.unpack_from('<HH', data, p + 1)
        if ln ^ nln != 0xFFFF or p + 5 + ln > len(data):
            return None
        out += data[p + 5:p + 5 + ln]
        last = data[p] & 1
        p += 5 + ln
        if last:
            return bytes(out) if p == len(data) else None


def zip_with_part_ids(pack, media, cid):
    """(the car's zip bytes with its carbin's part Ids set for car cid, as the platform's place_car_ids sets them on
    its temp drive, its path under media, how many places changed); the zip as it is without a part-ids list."""
    lst = os.path.join(pack, media + '.part-ids.txt')
    rel, entry, at = None, None, []
    if os.path.isfile(lst):
        for line in open(lst, encoding='utf-8'):
            w = line.split()
            if len(w) >= 2 and w[0] == 'zip':
                rel = w[1]
            elif len(w) >= 2 and w[0] == 'entry':
                entry = int(w[1])
            elif len(w) >= 3 and w[0] == 'at':
                at.append((int(w[1]), int(w[2])))
    rel = rel or os.path.join('cars', media + '.zip')
    zb = bytearray(open(os.path.join(pack, 'media', rel), 'rb').read())
    if not at:
        return bytes(zb), rel, 0
    if entry is None or _u32(zb, entry) != 0x04034B50:
        raise ValueError(f'{media}.part-ids.txt: no zip entry at {entry}')
    changed = 0
    for o, n in at:
        want = (cid * 1000 + n) & 0xFFFFFFFF
        if _u32(zb, o) != want:
            struct.pack_into('<I', zb, o, want)
            changed += 1
    method, size = struct.unpack_from('<H', zb, entry + 8)[0], _u32(zb, entry + 18)
    nlen, xlen = struct.unpack_from('<HH', zb, entry + 26)
    data = entry + 30 + nlen + xlen
    content = _stored(zb[data:data + size], method)
    if content is None:
        raise ValueError(f'{media}: its carbin isn\'t stored in its zip as make_car_pack.py stores it')
    crc = zlib.crc32(content) & 0xFFFFFFFF
    struct.pack_into('<I', zb, entry + 14, crc)
    end = zb.rfind(b'PK\x05\x06')
    q = _u32(zb, end + 16)
    listed = False
    while q + 46 <= len(zb) and _u32(zb, q) == 0x02014B50:
        if _u32(zb, q + 42) == entry:
            struct.pack_into('<I', zb, q + 16, crc)
            listed = True
        n2, x2, c2 = struct.unpack_from('<HHH', zb, q + 28)
        q += 46 + n2 + x2 + c2
    if not listed:
        raise ValueError(f'{media}: its zip\'s directory doesn\'t list the carbin')
    return bytes(zb), rel, changed


def find_bank(mount, sound):
    for d in ('mediaoverride', 'mediapc', 'media'):
        for f in glob.glob(os.path.join(mount, d, 'Audio', 'FmodAnthem', 'DURANGO', '*.bank')):
            if os.path.basename(f).lower() == f'pg_{sound}.bank'.lower():
                return f
    return None


# ---------------------------------------------------------------------------------------------- the mod

def mod_id(text):
    s = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    return s or 'car-pack'


def export(pack, out, mount, ids=None, synth=False, log=print):
    """Writes the pack as an Extra Options mod into `out`, a folder not there yet (its folder in <Azimuth>\\mods\\
    Forza Horizon 2, whose name is the mod's id; the caller moves an older one away first). ids: platform_ids() of
    the Azimuth folder it's for, so each car keeps the Id a save knows it by. synth: SynthWrapper is installed there.
    Returns what failed (nothing is written then)."""
    if os.path.exists(out) and os.listdir(out):
        return [f'{out} is there already: move it away first']
    name, version, cars = read_pack(pack)
    stock = os.path.join(mount, 'media', 'Stripped', 'gamedbRC.slt')
    with sqlite3.connect(f'file:{stock.replace(chr(92), "/")}?mode=ro', uri=True) as s:
        stock_ids = [r[0] for r in s.execute('SELECT Id FROM Data_Car')]
        stock_colours = [r[0] for r in s.execute('SELECT ID FROM Combo_Colors')]
    cids = car_ids(cars, ids, stock_ids)
    voiced = [c for c in cars if synth and c['engine_sound'] and c['engine_sound_base']]
    banks = {}
    for c in list(voiced):
        b = find_bank(mount, c['engine_sound_base'])
        if b is None:
            log(f'  {c["media"]}: no PG_{c["engine_sound_base"]}.bank in the game: it keeps its stock engine sound')
            voiced.remove(c)
        else:
            banks[c['engine_sound']] = b
    with tempfile.TemporaryDirectory() as work:
        db, errors = merged_db(pack, mount, cids, voiced, work)
        if errors:
            db.close()
            return [f'its SQL failed: {e}' for e in errors]
        try:
            tables = diff(db, stock)
        finally:
            db.close()
    own_colour_ids(tables, cids, stock_colours)
    strings = name_keys(tables, cids, used_name_keys(os.path.dirname(os.path.normpath(out)), out))
    # no base_sha256: the stock database read here is the converter's (its Mount), not necessarily the Azimuth
    # folder's game's, and a mismatch only makes Extra Options log a warning
    doc = {'format_version': 2,
           'target': {'database': 'media/stripped/gamedbRC.slt'},
           # a conflict leaves the whole mod out (Extra Options logs it): with "nearest" a car whose Id another mod,
           # or the platform, has would get another one, its zip's part Ids then no longer its rows' (the game stops
           # at 0x105BEEC loading its upgrades), and a save would lose it. Colour Ids can't meet another pack's
           # (own_colour_ids)
           'policy': {'id_conflicts': 'error', 'update_conflicts': 'error'},
           'tables': tables}
    zips = {}
    for c in cars:
        zips[c['media']] = zip_with_part_ids(pack, c['media'], cids[c['media']])
    os.makedirs(out, exist_ok=True)
    json.dump({'format_version': 1, 'id': mod_id(os.path.basename(os.path.normpath(out))), 'name': name,
               'version': version, 'description': 'A car pack, made by tools/fh6_car.py: its cars as Extra Options '
                                                  'loads them.',
               'database': 'database.json', 'media': 'media', 'strings': 'strings.json' if strings else None,
               'dependencies': []},
              open(os.path.join(out, 'mod.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    json.dump(doc, open(os.path.join(out, 'database.json'), 'w', encoding='utf-8'), ensure_ascii=False,
              allow_nan=False)
    if strings:
        json.dump({'format_version': 1, 'fallback_language': 'EN',
                   'languages': {'EN': {'Data_Car': {str(k): v for k, v in sorted(strings.items())}}}},
                  open(os.path.join(out, 'strings.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    for c in cars:
        data, rel, changed = zips[c['media']]
        dst = os.path.join(out, 'media', rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        log(f'  {c["media"]}: car {cids[c["media"]]}, its zip' +
            (f' with its carbin\'s part Ids for it ({changed} places)' if changed else ''))
    for f in glob.glob(os.path.join(pack, 'media', 'Stripped', '**', '*.swatchbin'), recursive=True):
        dst = os.path.join(out, 'media', os.path.relpath(f, os.path.join(pack, 'media')))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(f, dst)
    for sound, bank in banks.items():
        dst = os.path.join(out, 'media', 'Audio', 'FmodAnthem', 'DURANGO', f'PG_{sound}.bank')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(bank, dst)
        log(f'  engine sound {sound} (SynthWrapper), on {os.path.basename(bank)}')
    rows = sum(len(t.get('insert', [])) for t in tables.values())
    upd = sum(len(t.get('update', [])) for t in tables.values())
    dele = sum(len(t.get('delete', [])) for t in tables.values())
    log(f'  database.json: {rows} rows added in {len(tables)} tables' +
        (f', {upd} changed' if upd else '') + (f', {dele} removed' if dele else '') +
        (f'; strings.json: {len(strings)} name(s) (keys {", ".join("0x%04X" % k for k in sorted(strings))})'
         if strings else ''))
    return []


# ---------------------------------------------------------------------------------------------- the check

def apply_like_extra_options(db, doc):
    """database.json applied as Extra Options' loader applies it (addon_database.c): per table its deletes, updates,
    then inserts; an insert has every column and a key not there yet; an update or delete matches one row by its
    key and the expected values; then the foreign keys the database declares and an integrity check. [problems]."""
    bad = []
    if doc.get('format_version') != 2:
        return ['format_version isn\'t 2']
    before = {tuple(r) for r in db.execute('PRAGMA foreign_key_check')}
    for t, ops in doc['tables'].items():
        cols = [r[1] for r in db.execute(f'PRAGMA table_info([{t}])')]
        key = ops.get('key')
        if not cols or not key:
            bad.append(f'{t}: unknown table or no key')
            continue

        def where(row, exp=None):
            parts, args = [], []
            for c, v in list(row.items()) + list((exp or {}).items()):
                parts.append(f'[{c}] IS ?')
                args.append(bytes.fromhex(v['blob_hex']) if isinstance(v, dict) else v)
            return ' AND '.join(parts), args
        for op in ('delete', 'update', 'insert'):
            for r in ops.get(op, []):
                if op == 'insert':
                    if set(r) != set(cols):
                        bad.append(f'{t}: an insert without every column')
                        continue
                    w, a = where({k: r[k] for k in key})
                    if db.execute(f'SELECT count(*) FROM [{t}] WHERE {w}', a).fetchone()[0]:
                        bad.append(f'{t}: insert {dict((k, r[k]) for k in key)} is there already')
                        continue
                    db.execute(f'INSERT INTO [{t}] ({", ".join(f"[{c}]" for c in r)}) VALUES '
                               f'({", ".join("?" * len(r))})',
                               [bytes.fromhex(v['blob_hex']) if isinstance(v, dict) else v for v in r.values()])
                    continue
                w, a = where(r['where'], r.get('expect'))
                if db.execute(f'SELECT count(*) FROM [{t}] WHERE {w}', a).fetchone()[0] != 1:
                    bad.append(f'{t}: {op} {r["where"]} matches no single row with the expected values')
                    continue
                w, a = where(r['where'])
                if op == 'delete':
                    db.execute(f'DELETE FROM [{t}] WHERE {w}', a)
                else:
                    sets = ', '.join(f'[{c}] = ?' for c in r['set'])
                    db.execute(f'UPDATE [{t}] SET {sets} WHERE {w}',
                               [bytes.fromhex(v['blob_hex']) if isinstance(v, dict) else v for v in r['set'].values()]
                               + a)
    after = {tuple(r) for r in db.execute('PRAGMA foreign_key_check')}
    if after - before:
        bad.append(f'{len(after - before)} new foreign-key violation(s), e.g. {sorted(after - before)[0]}')
    if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
        bad.append('the integrity check failed')
    return bad


def check(out, pack, mount, ids=None, synth=False):
    """The export in `out` against the pack: database.json applied to the stock database by Extra Options' rules
    gives, table for table, what the pack's SQL gives (names apart: references to strings.json's keys, whose text
    is the pack's); every file the rows name is in the mod or the game. [problems]."""
    name, version, cars = read_pack(pack)
    stock = os.path.join(mount, 'media', 'Stripped', 'gamedbRC.slt')
    doc = json.load(open(os.path.join(out, 'database.json'), encoding='utf-8'))
    sp = os.path.join(out, 'strings.json')
    strings = json.load(open(sp, encoding='utf-8'))['languages']['EN']['Data_Car'] if os.path.isfile(sp) else {}
    bad = []
    with tempfile.TemporaryDirectory() as work:
        eo = os.path.join(work, 'eo.slt')
        shutil.copyfile(stock, eo)
        a = sqlite3.connect(eo)
        bad += apply_like_extra_options(a, doc)
        a.commit()
        with sqlite3.connect(f'file:{stock.replace(chr(92), "/")}?mode=ro', uri=True) as s:
            stock_ids = [r[0] for r in s.execute('SELECT Id FROM Data_Car')]
        cids = car_ids(cars, ids, stock_ids)
        voiced = [c for c in cars if synth and c['engine_sound'] and c['engine_sound_base']
                  and find_bank(mount, c['engine_sound_base'])]
        b, errors = merged_db(pack, mount, cids, voiced, work)
        bad += errors
        for cid in cids.values():  # the names: the export's references, the pack's text
            for col in ('DisplayName', 'ModelShort'):
                ref = a.execute(f'SELECT [{col}] FROM Data_Car WHERE Id = ?', (cid,)).fetchone()
                txt = b.execute(f'SELECT [{col}] FROM Data_Car WHERE Id = ?', (cid,)).fetchone()
                if not ref or not txt:
                    bad.append(f'car {cid}: not in the database')
                    continue
                if isinstance(ref[0], str) and ref[0].startswith('_&') and not str(txt[0]).startswith('_&'):
                    k = int(ref[0][2:]) & 0xFFFF
                    if strings.get(str(k)) != txt[0]:
                        bad.append(f'car {cid} {col}: key 0x{k:04X} says {strings.get(str(k))!r}, the pack {txt[0]!r}')
                    a.execute(f'UPDATE Data_Car SET [{col}] = ? WHERE Id = ?', (txt[0], cid))
        cars_in = ','.join(str(c) for c in cids.values())  # the colours' row Ids: see own_colour_ids()
        b.execute(f'UPDATE Combo_Colors SET ID = Ordinal * 1000 + Sequence WHERE Ordinal IN ({cars_in})')
        for (t,) in a.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            q = f'SELECT * FROM [{t}]'
            ra, rb = set(a.execute(q).fetchall()), set(b.execute(q).fetchall())
            if ra != rb:
                bad.append(f'{t}: {len(ra - rb)} row(s) only in the export\'s, {len(rb - ra)} only in the pack\'s')
        for cid in cids.values():
            media, thumb = a.execute('SELECT MediaName, Thumbnail FROM Data_Car WHERE Id = ?', (cid,)).fetchone()
            if not os.path.isfile(os.path.join(out, 'media', 'cars', media + '.zip')):
                bad.append(f'{media}: no media\\cars\\{media}.zip in the mod')
            if thumb:
                rel = re.sub(r'^game:\\+media\\+', '', thumb, flags=re.I)
                stem = os.path.splitext(rel)[0]
                for size in ('_Big', '_Small'):
                    want = (stem + size + '.swatchbin').lower().replace('\\', '/')
                    have = {os.path.relpath(f, os.path.join(out, 'media')).lower().replace('\\', '/')
                            for f in glob.glob(os.path.join(out, 'media', '**', '*.swatchbin'), recursive=True)}
                    if want not in have:
                        bad.append(f'{media}: its thumbnail {want} isn\'t in the mod')
        for (sound,) in a.execute('SELECT DISTINCT e.MediaName FROM Data_Engine e JOIN List_UpgradeEngine u ON '
                                  'u.EngineID = e.EngineID AND u.IsStock = 1 WHERE u.Ordinal IN (%s)'
                                  % ','.join(str(c) for c in cids.values())):
            if not find_bank(mount, sound) and not os.path.isfile(
                    os.path.join(out, 'media', 'Audio', 'FmodAnthem', 'DURANGO', f'PG_{sound}.bank')):
                bad.append(f'engine sound {sound}: no PG_{sound}.bank in the game or the mod')
        a.close()
        b.close()
    return bad


def main(argv):
    if len(argv) < 3 or argv[0] not in ('export', 'check'):
        print(__doc__)
        return 2
    opts = dict(zip(argv[3::2], argv[4::2]))
    mount = opts.get('--mount', r'D:\Games\FORZA\FH2\Mount')
    ids = platform_ids(opts.get('--ids'))
    synth = opts.get('--synth', 'no') == 'yes'
    if argv[0] == 'export':
        bad = export(argv[1], argv[2], mount, ids, synth)
    else:
        bad = check(argv[2], argv[1], mount, ids, synth)
    for b in bad:
        print('  ' + b)
    print(f'{len(bad)} problem(s)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
