"""Forza Motorsport's database made readable as FH6's, for the cars FH6 hasn't got (fh6_car.py --game fm).

    python tools/fm_db.py <FH6's gamedbRC.sqlite> <Motorsport's decrypted gamedb> <the database to write>
        [<Motorsport's Content folder>, for its cars' names] [<FH2's gamedbRC.slt>, to measure against]

Motorsport's database (media\\base\\db\\gamedb.slt, decrypted) is FH6's in all but details: 142 of its tables have
FH6's names, the 344 cars both games have carry the same Id, and every row of a car hangs on the same keys (its
body Id * 1000, its engine, its drivetrain, its physics rows). So the importer needs no second reader. build()
writes a copy of FH6's database with Motorsport's rows added beside FH6's own:

- every Data_ and List_ table both games have, with the same primary key, gets the rows only Motorsport has (a
  Motorsport-only car's, its body's, engine's, upgrades', physics rows'). A key both have stays FH6's row, and a
  row of a car, body, drivetrain, engine or motor FH6 has is never added (OWNERS), so an FH6 car reads exactly as
  before;
- a column both games have is Motorsport's value, put in FH6's terms where the games differ. That is worked out
  from the rows both have, column by column, as fh6specs.py does between FH6 and FH2: the same on a fifth of them
  or more: copied; an id or a switch that differs: the FH6 value that most often goes with Motorsport's; a number
  that differs: by the median ratio or a straight-line fit, whichever leaves the smaller error on those rows;
- with FH2's database at hand, a number in a car's stock rows is measured against FH2 itself instead, where that
  fits better. 184 cars are in FH2 and Motorsport, and Motorsport's springs, dampers, anti-roll bars and drag are
  nearer FH2's than FH6's are (a steady 0.69 of FH2's spring rates with 7% left, where FH6's leave 11%). The
  importer divides an FH6 value by the median FH6/FH2 ratio of the cars both have; so the value written here is
  Motorsport's times that ratio over Motorsport's own ratio to FH2, and what the importer makes of it is
  Motorsport's value over Motorsport's ratio (fh2_ruler());
- a wing's or front bumper's drag is FH2's own number in Motorsport, on the few cars that have one in both, so it
  is written times the importer's factor for that kind and FH2 gets Motorsport's own;
- a column only FH6 has gets FH6's most common value.

What each column got, and how well it fits the shared rows, is in the new database's FM_Bridge_Columns table; the
Motorsport-only cars are in FM_Bridge_Cars. Nothing is written to either game's file: both are opened read-only.
"""
import collections
import os
import shutil
import sqlite3
import statistics
import sys

VERSION = 7
# columns that say which row this is or where it belongs, never converted
STRUCTURAL = {'id', 'ordinal', 'level', 'isstock', 'sequence', 'carid', 'carbodyid', 'engineid', 'drivetrainid',
              'motorid', 'year', 'makeid', 'manufacturerid', 'partmanufacturerid', 'price', 'mediaName'.lower(),
              'contentid', 'numgears', 'cylinderid', 'enginenconfigid', 'engineconfigid', 'drivetypeid',
              'engineplacementid', 'cartypeid', 'aspirationid', 'aspirationtypeid', 'countryid', 'regionid',
              'powertrainid', 'materialtypeid'}
# a column the same on this share of the rows both games have means the same in both: where it differs a car was
# retuned, which is no rule for another car (FH6's body drag is Motorsport's on 36% of them and 1.43 times less on
# the rest; Motorsport's is FH2's own on 98% of the cars those two share)
SAME_MEANING = 0.2
STEADY = 0.15   # the median error a ratio to FH2 may leave on the cars both have, to be taken as a rule
AERO_ROWS, AERO_SAME = 4, 0.8   # a wing's or front bumper's aero number is FH2's own: on this share of so many cars
# downforce and the aero rows' drag: Motorsport's as they are (one scale in FH2, FH6 and Motorsport: the generic race
# wing and front rows are the same numbers; fh6specs.AERO), which the importer copies. By the rule of the other
# columns they went by a ratio twice (to FH6's terms, then FH6's to FH2's), and a Motorsport LMDh lost half its front
# downforce and doubled its rear.
AERO_AS_IS = {('data_car', 'bodyaeroforwarddownforcefront'), ('data_car', 'bodyaeroforwarddownforcerear'),
              ('list_upgradecarbodyrearbumper', 'bodyaeroforwarddownforcefront'),
              ('list_upgradecarbodyrearbumper', 'bodyaeroforwarddownforcerear'),
              ('list_aerophysics', 'drag0'), ('list_aerophysics', 'downforce0'),
              ('list_aerophysics', 'drag1'), ('list_aerophysics', 'downforce1')}
# the tables fh6specs.stock()'s rows are from, beside fh6specs.ROWS' own
STOCK_TABLES = {'car': 'Data_Car', 'weight': 'List_UpgradeCarBodyWeight', 'engine': 'Data_Engine',
                'camshaft': 'List_UpgradeEngineCamshaft', 'flywheel': 'List_UpgradeEngineFlywheel',
                'front springs': 'List_SpringDamperPhysics', 'rear springs': 'List_SpringDamperPhysics',
                'front anti-roll bar physics': 'List_AntiSwayPhysics',
                'rear anti-roll bar physics': 'List_AntiSwayPhysics',
                'wing aero': 'List_AeroPhysics', 'front aero': 'List_AeroPhysics', 'torque curve': 'List_TorqueCurve',
                'motor': 'Data_Motor'}
EXTRA_TABLES = ('cameraoverrides', 'carexceptions')
BY_CAR = {'carpartpositions': 'Ordinal'}   # no key: a Motorsport-only car's rows, by this column
# the column that says whose a row is (the first of these a table has), and the table whose key it is. A row of a
# car, body, drivetrain, engine or motor FH6 has is never added: FH6's own rows are that car's, and a level more
# beside them would change which one is its stock part
OWNERS = {'ordinal': 'data_car', 'carid': 'data_car', 'carbodyid': 'data_carbody', 'drivetrainid': 'data_drivetrain',
          'engineid': 'data_engine', 'motorid': 'data_motor'}


def _ro(path):
    return sqlite3.connect('file:' + os.path.abspath(path).replace('\\', '/') + '?mode=ro&immutable=1', uri=True)


def _tables(db):
    return {r[0].lower(): r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def _info(db, t):
    return list(db.execute(f'PRAGMA table_info("{t}")'))


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _same(a, b):
    return a == b or (_num(a) and _num(b) and abs(a - b) <= 1e-4 * max(1e-9, abs(a)))


def _err(pairs, f):
    """The median relative error of f(Motorsport's) against FH6's, over the pairs."""
    e = [abs(f(b) - a) / max(abs(a), 1e-9) for a, b in pairs if a]
    return statistics.median(e) if e else 0.0


def column_rule(name, pairs):
    """How a Motorsport column becomes FH6's, from (FH6 value, Motorsport value) of the rows both games have:
    ('copy',), ('map', {Motorsport value: FH6 value}), ('ratio', m) for FH6 = Motorsport / m, or ('line', s, c) for
    FH6 = s * Motorsport + c; with the share of rows the same, the median relative error left, and the rows."""
    if name.lower() in STRUCTURAL:
        return ('copy',), None, None, len(pairs)
    num = [(a, b) for a, b in pairs if _num(a) and _num(b)]
    if len(num) < 20 or len(num) < 0.5 * len(pairs):
        return ('copy',), None, None, len(pairs)
    same = sum(1 for a, b in num if _same(a, b)) / len(num)
    if same >= SAME_MEANING:
        return ('copy',), same, None, len(num)
    whole = all(float(b).is_integer() and float(a).is_integer() for a, b in num)
    if whole and (name.lower().endswith('id') or len({b for _, b in num}) <= 12):
        by = collections.defaultdict(collections.Counter)
        for a, b in num:
            by[b][a] += 1
        m = {b: c.most_common(1)[0][0] for b, c in by.items()}
        hit = sum(1 for a, b in num if m[b] == a) / len(num)
        return ('map', m), same, 1 - hit, len(num)
    best = (('copy',), _err(num, lambda b: b))
    rat = [b / a for a, b in num if a and b and (a > 0) == (b > 0)]
    if len(rat) >= 20 and len(rat) >= 0.5 * len(num):
        m = statistics.median(rat)
        e = _err(num, lambda b: b / m)
        if e < best[1]:
            best = (('ratio', m), e)
    xs, ys = [b for _, b in num], [a for a, _ in num]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx > 0 and syy > 0:
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        s, r = sxy / sxx, sxy / (sxx * syy) ** 0.5
        c = my - s * mx
        e = _err(num, lambda b: s * b + c)
        if r >= 0.8 and e < 0.8 * best[1]:
            best = (('line', s, c), e)
    return best[0], same, best[1], len(num)


def _apply(rule, v, whole):
    if not _num(v) or rule[0] == 'copy':
        return v
    if rule[0] == 'map':
        return rule[1].get(v, v)
    out = v / rule[1] if rule[0] == 'ratio' else rule[1] * v + rule[2]
    return int(round(out)) if whole else out


def read_names(data):
    """{car Id: (display name, short name)} from Motorsport's Data_Car.str (media\\base\\StringTables\\EN.zip). The
    file is not FH6's container: a 0x98-byte head (the table's name; the record count, a u32, at 0x94), then that
    many {u32 key, u32 byte offset} records, the texts (UTF-16, null-ended, at the offsets from the records' end),
    and after them the same count of {u32 key, u32 offset} with the keys' names (IDS_DisplayName_<Id>,
    IDS_ModelShort_<Id>; UTF-16 too), which is how a text is found by the car's Id."""
    import struct
    n = struct.unpack_from('<I', data, 0x94)[0]
    base = 0x98 + 8 * n
    first = data.find('IDS_'.encode('utf-16-le'), base)
    if first < 0 or first - 8 * n < base:
        return {}

    def text(at):
        end = at
        while end + 1 < len(data) and data[end:end + 2] != b'\0\0':
            end += 2
        return data[at:end].decode('utf-16-le', 'replace')
    texts = {k: text(base + o) for k, o in (struct.unpack_from('<II', data, 0x98 + 8 * i) for i in range(n))}
    keys = [struct.unpack_from('<II', data, first - 8 * n + 8 * i) for i in range(n)]
    rel = first - keys[0][1]
    out = collections.defaultdict(dict)
    for k, o in keys:
        what, _, car = text(rel + o).rpartition('_')
        if car.isdigit() and what in ('IDS_DisplayName', 'IDS_ModelShort') and k in texts:
            out[int(car)][what] = texts[k]
    return {c: (v.get('IDS_DisplayName') or v.get('IDS_ModelShort'), v.get('IDS_ModelShort') or v.get('IDS_DisplayName'))
            for c, v in out.items()}


def game_names(fm_content):
    """read_names() of the game's English table, {} when it isn't there or doesn't read. fm_content: Motorsport's
    Content folder."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)   # run with python -I, the script's folder isn't looked in
    import fmzip
    try:
        z = fmzip.open_zip(os.path.join(fm_content, 'media', 'base', 'StringTables', 'EN.zip'))
        return read_names(z.read(next(n for n in z.namelist() if n.lower().endswith('data_car.str'))))
    except Exception:  # noqa: BLE001 (a table of another build: the cars keep their file names)
        return {}


def fh2_ruler(fh2_db, fm, f6):
    """{(table, column), lower case: (Motorsport/FH2, the error it leaves, FH6/FH2, the error it leaves, rows)} for
    the numbers in a car's stock rows (fh6specs.stock()): each game's median ratio to FH2's own value over the cars
    FH2 has too, and the median relative error left when that game's values are divided by it. Only columns with 20
    rows or more for both games. fm, f6: the two games' databases, open."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import fh6specs
    tables = {w: t[0].lower() for w, t in fh6specs.ROWS.items()}
    tables.update({w: t.lower() for w, t in STOCK_TABLES.items()})
    ratios = (collections.defaultdict(list), collections.defaultdict(list))
    kinds = (collections.defaultdict(list), collections.defaultdict(list))   # the same, wing and front aero apart
    f2 = _ro(fh2_db)
    try:
        for media, a in f2.execute('SELECT MediaName, Id FROM Data_Car').fetchall():
            for which, db in enumerate((fm, f6)):
                b = db.execute('SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (media,)).fetchone()
                if not b:
                    continue
                try:
                    s2, s = fh6specs.stock(f2, a), fh6specs.stock(db, b[0])
                except (sqlite3.Error, KeyError, StopIteration, TypeError):
                    continue
                for what, r2 in (s2 or {}).items():
                    r, t = (s or {}).get(what), tables.get(what)
                    if not r2 or not r or not t:
                        continue
                    low = {k.lower(): v for k, v in r.items()}
                    for k, v2 in r2.items():
                        v = low.get(k.lower())
                        if _num(v2) and _num(v) and v2 and v and (v2 > 0) == (v > 0):
                            ratios[which][(t, k.lower())].append(v / v2)
                        if _num(v2) and _num(v) and v2 and v and what in fh6specs.AERO_ROWS and k in fh6specs.AERO[1]:
                            kinds[which][(what, k.lower())].append(v / v2)
    finally:
        f2.close()
    out = {}
    for key, rm in ratios[0].items():
        r6 = ratios[1].get(key) or []
        if len(rm) >= 20 and len(r6) >= 20:
            mm, m6 = statistics.median(rm), statistics.median(r6)
            out[key] = (mm, statistics.median(abs(x / mm - 1) for x in rm), m6,
                        statistics.median(abs(x / m6 - 1) for x in r6), len(rm))
    # a wing's or a front bumper's aero: few cars have one as stock in two games (4 to 9), too few for the rule
    # above, and the importer has a factor for each of the two (fh6specs.factor(), the median FH6/FH2 of that kind).
    # Where Motorsport's value is FH2's own on most of them (AERO_SAME; so the drags are, and the downforces aren't),
    # ('wing aero' or 'front aero', column): (the importer's factor, rows, the share the same)
    for key, rm in kinds[0].items():
        share = sum(1 for x in rm if abs(x - 1) < 1e-3) / len(rm)
        if len(rm) >= AERO_ROWS and share >= AERO_SAME:
            r6 = kinds[1].get(key) or []
            out[key] = (statistics.median(r6) if r6 else 1.0, len(rm), share)
    return out


def build(fh6_db, fm_db, out, log=print, names=None, fh2_db=None):
    """Writes `out`: FH6's database with Motorsport's rows beside its own (the top of this file). names: {car Id:
    (display name, short name)} of Motorsport's cars (game_names()), kept in the table FM_Bridge_Names for the cars
    FH6 has no name for. fh2_db: FH2's database, to measure the stock rows' numbers against (fh2_ruler()). Returns
    {'cars': the Motorsport-only cars added, 'rows': rows added, 'tables': tables added to}."""
    tmp = out + '.new'
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    shutil.copyfile(fh6_db, tmp)
    fm, db = _ro(fm_db), sqlite3.connect(tmp)
    tm, t6 = _tables(fm), _tables(db)
    db.execute('CREATE TABLE FM_Bridge_Columns (TableName TEXT, ColumnName TEXT, How TEXT, A REAL, B REAL, '
               'SameShare REAL, ErrorLeft REAL, Rows INT)')
    db.execute('CREATE TABLE FM_Bridge_Cars (Id INTEGER PRIMARY KEY, MediaName TEXT)')
    db.execute('CREATE TABLE FM_Bridge (Name TEXT PRIMARY KEY, Value TEXT)')
    cars6 = {r[0] for r in db.execute('SELECT Id FROM Data_Car')}
    only = {r[0]: r[1] for r in fm.execute('SELECT Id, MediaName FROM Data_Car') if r[0] not in cars6}
    db.executemany('INSERT INTO FM_Bridge_Cars VALUES (?, ?)', sorted(only.items()))
    db.execute('CREATE TABLE FM_Bridge_Names (Id INTEGER PRIMARY KEY, DisplayName TEXT, ModelShort TEXT)')
    db.executemany('INSERT INTO FM_Bridge_Names VALUES (?, ?, ?)',
                   [(c, n[0], n[1]) for c, n in sorted((names or {}).items()) if c in only])
    ruler = fh2_ruler(fh2_db, fm, db) if fh2_db else {}   # before any row is added: db is still FH6's alone
    aero6 = {r[0] for r in db.execute('SELECT AeroPhysicsID FROM List_AeroPhysics')}
    owned = {}
    for t in set(OWNERS.values()):
        key = next(r[1] for r in _info(db, t6[t]) if r[5])
        owned[t] = {r[0] for r in db.execute(f'SELECT "{key}" FROM "{t6[t]}"')}
    added, into = 0, 0
    for low in sorted(set(tm) & set(t6)):
        im, i6 = _info(fm, tm[low]), _info(db, t6[low])
        pk6 = [r[1] for r in sorted(i6, key=lambda r: r[5]) if r[5]]
        pkm = [r[1] for r in sorted(im, key=lambda r: r[5]) if r[5]]
        keyed = bool(pk6) and [c.lower() for c in pk6] == [c.lower() for c in pkm] and \
            (low.startswith(('data_', 'list_')) or low in EXTRA_TABLES)
        if not keyed and low not in BY_CAR:
            continue
        cm = {r[1].lower(): r[1] for r in im}
        cols6 = [r[1] for r in i6]
        common = [c for c in cols6 if c.lower() in cm]
        rows_m = list(fm.execute('SELECT ' + ', '.join(f'"{cm[c.lower()]}"' for c in common) + f' FROM "{tm[low]}"'))
        if not keyed:
            k = common.index(next(c for c in common if c.lower() == BY_CAR[low].lower()))
            new = [r for r in rows_m if r[k] in only]
            db.executemany(f'INSERT INTO "{t6[low]}" (' + ', '.join(f'"{c}"' for c in common) + ') VALUES (' +
                           ', '.join('?' * len(common)) + ')', new)
            added, into = added + len(new), into + bool(new)
            continue
        rows_6 = list(db.execute('SELECT ' + ', '.join(f'"{c}"' for c in cols6) + f' FROM "{t6[low]}"'))
        kc = [common.index(next(c for c in common if c.lower() == p.lower())) for p in pk6]
        k6 = [cols6.index(p) for p in pk6]
        by6 = {tuple(r[i] for i in k6): r for r in rows_6}
        new = [r for r in rows_m if tuple(r[i] for i in kc) not in by6]
        ko = next((j for o in OWNERS for j, c in enumerate(common) if c.lower() == o), None)
        if ko is not None:
            new = [r for r in new if r[ko] not in owned[OWNERS[common[ko].lower()]]]
        if not new:
            continue
        both = [(by6[tuple(r[i] for i in kc)], r) for r in rows_m if tuple(r[i] for i in kc) in by6]
        rules = []
        for j, c in enumerate(common):
            i6c = cols6.index(c)
            if j in kc:
                rules.append((('copy',), False))
                continue
            rule, same, err, n = column_rule(c, [(a[i6c], b[j]) for a, b in both])
            if (low, c.lower()) in AERO_AS_IS:
                # one scale in the three games (fh6specs.AERO): Motorsport's own, which the importer copies
                rules.append((('copy',), False))
                db.execute('INSERT INTO FM_Bridge_Columns VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                           (t6[low], c, 'copy (aero, one scale)', None, None, same, None, n))
                continue
            how = rule[0]
            via = ruler.get((low, c.lower()))
            # against FH2 itself, where Motorsport's ratio to FH2 is a steady one (STEADY) and leaves no more than
            # going by FH6 does (this rule's error, then the importer's own from FH6 to FH2). Not where a straight
            # line fits FH6 (the ratings and the performance index, which the importer fits by a line too)
            steady = via and via[1] <= min(STEADY, (err or 0.0) + via[3])
            if steady and rule[0] not in ('map', 'line') and c.lower() not in STRUCTURAL:
                r = via[0] / via[2]
                by_fh6 = rule[0]
                rule, same, err, n = (('copy',) if abs(r - 1) < 1e-3 else ('ratio', r)), None, via[1], via[4]
                how = rule[0] + ' by fh2' if (rule[0], by_fh6) != ('copy', 'copy') else 'copy'
            whole = all(float(r[j]).is_integer() for r in rows_m if _num(r[j]))
            rules.append((rule, whole))
            if how != 'copy':
                db.execute('INSERT INTO FM_Bridge_Columns VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                           (t6[low], c, how, (rule[1] if rule[0] != 'map' else len(rule[1])) if len(rule) > 1 else None,
                            rule[2] if rule[0] == 'line' else None, same, err, n))
        fill = {}
        for i, c in enumerate(cols6):
            if c.lower() not in cm:
                top = collections.Counter(r[i] for r in rows_6).most_common(1)
                fill[c] = top[0][0] if top else None
                db.execute('INSERT INTO FM_Bridge_Columns VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                           (t6[low], c, 'fh6 most common', fill[c] if _num(fill[c]) else None, None, None, None,
                            len(rows_6)))
        put = [[_apply(rules[j][0], r[j], rules[j][1]) for j in range(len(common))] + list(fill.values()) for r in new]
        into_cols = common + list(fill)
        db.executemany(f'INSERT INTO "{t6[low]}" (' + ', '.join(f'"{c}"' for c in into_cols) + ') VALUES (' +
                       ', '.join('?' * len(into_cols)) + ')', put)
        added, into = added + len(new), into + 1
    # the aero rows of wings and front bumpers that were added: a number that is FH2's own in Motorsport (fh2_ruler())
    # is written as the importer will divide it, by its factor for that kind, so that FH2 gets Motorsport's own
    if any(k[0] in ('wing aero', 'front aero') for k in ruler) and 'list_aerophysics' in tm:
        import fh6specs
        acols = [r[1].lower() for r in _info(fm, tm['list_aerophysics'])]
        key = acols.index('aerophysicsid')
        raw = {r[key]: r for r in fm.execute('SELECT * FROM "' + tm['list_aerophysics'] + '"')}
        used = {}
        for what, (_, t, _, _) in fh6specs.AERO_ROWS.items():
            if t.lower() in tm:
                used[what] = {r[0] for r in fm.execute(f'SELECT AeroPhysicsID FROM "{tm[t.lower()]}"')}
        both_kinds = set.intersection(*used.values()) if len(used) > 1 else set()
        for key, (f, n, share) in sorted(k for k in ruler.items() if k[0][0] in used):
            what, c = key
            ids = [i for i in used[what] if i in raw and i not in aero6 and i not in both_kinds]
            j = acols.index(c)
            db.executemany(f'UPDATE "{t6["list_aerophysics"]}" SET "{c}" = ? WHERE AeroPhysicsID = ?',
                           [(raw[i][j] * f, i) for i in ids if _num(raw[i][j])])
            db.execute('INSERT INTO FM_Bridge_Columns VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                       ('List_AeroPhysics', f'{c} ({what})', 'ratio by fh2', f, None, share, 0.0, n))
    # the class a converted PerformanceIndex is in, by FH6's own class limits
    limits = list(db.execute('SELECT Id, MaxPerformanceIndex FROM CarClasses ORDER BY MaxPerformanceIndex'))
    for car in only:
        pi = db.execute('SELECT PerformanceIndex FROM Data_Car WHERE Id = ?', (car,)).fetchone()[0]
        if _num(pi) and limits:
            cls = next((i for i, top in limits if pi <= top), limits[-1][0])
            db.execute('UPDATE Data_Car SET ClassID = ? WHERE Id = ?', (cls, car))
    db.executemany('INSERT INTO FM_Bridge VALUES (?, ?)',
                   [('version', str(VERSION)), ('cars', str(len(only))), ('rows', str(added)), ('tables', str(into))])
    db.commit()
    db.close()
    fm.close()
    os.replace(tmp, out)
    log(f'Motorsport\'s database beside FH6\'s: {len(only)} cars FH6 hasn\'t got, {added} rows in {into} tables ({out})')
    return {'cars': only, 'rows': added, 'tables': into}


def stamp(*files):
    """What a built database was made from: the files' size and time, and this file's version."""
    return ' | '.join(f'{p} {os.path.getsize(p)} {os.path.getmtime(p)}' for p in files if p) + f' | v{VERSION}'


def ensure(fh6_db, fm_db, out, log=print, fm_content=None, fh2_db=None):
    """build() when `out` isn't there or was made from other files; returns out. fm_content: Motorsport's Content
    folder, for its cars' names; fh2_db: FH2's database, when it's there."""
    mark = out + '.made-from.txt'
    fh2_db = fh2_db if fh2_db and os.path.isfile(fh2_db) else None
    want = stamp(fh6_db, fm_db, fh2_db)
    if not os.path.isfile(out) or not os.path.isfile(mark) or open(mark, encoding='utf-8').read() != want:
        build(fh6_db, fm_db, out, log, game_names(fm_content) if fm_content else None, fh2_db)
        open(mark, 'w', encoding='utf-8').write(want)
    return out


if __name__ == '__main__':
    if len(sys.argv) not in (4, 5, 6):
        sys.exit(__doc__)
    build(*sys.argv[1:4], names=game_names(sys.argv[4]) if len(sys.argv) > 4 else None,
          fh2_db=sys.argv[5] if len(sys.argv) > 5 else None)
    d = sqlite3.connect(sys.argv[3])
    for r in d.execute("SELECT TableName, ColumnName, How, A, B, SameShare, ErrorLeft, Rows FROM FM_Bridge_Columns "
                       "WHERE How NOT IN ('fh6 most common') ORDER BY TableName, ColumnName"):
        print('  %-38s %-38s %-13s %10s %10s  same %s  error left %s  (%d rows)' % (
            r[0], r[1], r[2], '' if r[3] is None else '%.4g' % r[3], '' if r[4] is None else '%.4g' % r[4],
            '' if r[5] is None else '%.0f%%' % (100 * r[5]), '' if r[6] is None else '%.1f%%' % (100 * r[6]), r[7]))
