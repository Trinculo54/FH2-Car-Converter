"""Forza Horizon 5's database made readable as FH6's, for the cars FH6 hasn't got (fh6_car.py --game fh5).

    python tools/fh5_db.py <FH6's gamedbRC.sqlite> <FH5's decrypted gamedbRC> <the database to write>
        [<FH5's Content folder>, for its cars' names] [<FH2's gamedbRC.slt>, to measure against]

FH5's database (media\\stripped\\gamedbRC.slt, decrypted: gamedbRC.decrypted.sqlite beside it, or the file the
environment's FH5_DB names) is FH6's layout: 198 of its 234 tables have FH6's names (FH6 has 207), 184 of them FH6's
columns exactly, and the tables a car's rows are in differ by four columns only FH6 has. The 535 cars both games have
carry the same Id, no Id is another car's in the other game, and every one of them hangs on the same body, engine
and drivetrain keys. So it goes the way Forza Motorsport's does (fm_db.py, which says how each column is put in
FH6's terms): build() writes a copy of FH6's database with FH5's rows added beside FH6's own, by fm_db.build().

- A car both games have keeps FH6's rows, so it is made exactly as without FH5's database.
- A car only FH5 has (398 of its 933: 55,263 rows in 63 tables) gets FH5's rows. Nearly every column is copied as
  it is: the two games give the cars they share the same value. Fifteen are not: the performance index and two
  ratings by a straight line, and twelve numbers of the stock rows (the simulated times, grip and braking, the
  dampers' lowest rates, the centre of mass's height) by FH5's own ratio to FH2 over the 237 cars those two share,
  each a factor within 3% of 1.
- The four columns only FH6 has (the engine's two backfire scalars, the gearbox's RequiresClutchWhenShifting, a
  livery material's Compatibility) get FH6's most common value.

The tables it leaves in the new database keep fm_db.py's names, which is what fh6_car.py and fh6specs.py look for:
FM_Bridge_Cars (the cars only FH5 has), FM_Bridge_Names (their English names, from FH5's own string table),
FM_Bridge_Columns (what each column got) and FM_Bridge, whose 'game' row says fh5. Nothing is written to either
game's file: both are opened read-only.
"""
import os
import sqlite3
import sys
import time
import zipfile

HERE =os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)   # run with python -I, the script's folder isn't looked in
import fm_db  # noqa: E402

VERSION = 1


def own_db(content):
    """FH5's decrypted database: the file the environment's FH5_DB names, else gamedbRC.decrypted.sqlite in the
    Content folder's media\\stripped; None when it isn't there."""
    p = os.environ.get('FH5_DB') or os.path.join(content or '', 'media', 'stripped', 'gamedbRC.decrypted.sqlite')
    return p if os.path.isfile(p) else None


def game_names(content):
    """{car Id: (display name, short name)} from FH5's English string table (media\\stripped\\stringtables\\EN.zip's
    Data_Car.str), {} when it isn't there or doesn't read. The file is Motorsport's container, not FH6's (its texts
    are UTF-16, found by their keys' names): fm_db.read_names() reads it, a name for each of FH5's 933 cars."""
    try:
        with zipfile.ZipFile(os.path.join(content, 'media', 'stripped', 'stringtables', 'EN.zip')) as z:
            return fm_db.read_names(z.read(next(n for n in z.namelist() if n.lower().endswith('data_car.str'))))
    except Exception:  # noqa: BLE001 (a table of another build: the cars keep their file names)
        return {}


def build(fh6_db, fh5_db, out, log=print, names=None, fh2_db=None):
    """Writes `out`: FH6's database with FH5's rows beside its own (the top of this file). names: {car Id: (display
    name, short name)} of FH5's cars (game_names()); fh2_db: FH2's database, to measure the stock rows' numbers
    against (fm_db.fh2_ruler()). Returns fm_db.build()'s {'cars', 'rows', 'tables'}."""
    got = fm_db.build(fh6_db, fh5_db, out, log=lambda *a: None, names=names, fh2_db=fh2_db)
    db = sqlite3.connect(out)
    db.executemany('INSERT OR REPLACE INTO FM_Bridge VALUES (?, ?)', [('game', 'fh5'), ('fh5 version', str(VERSION))])
    db.commit()
    db.close()
    log(f'FH5\'s database beside FH6\'s: {len(got["cars"])} cars FH6 hasn\'t got, {got["rows"]} rows in '
        f'{got["tables"]} tables ({out})')
    return got


def ensure(fh6_db, fh5_db, out, log=print, fh5_content=None, fh2_db=None):
    """build() when `out` isn't there or was made from other files; returns out. fh5_content: FH5's Content folder,
    for its cars' names; fh2_db: FH2's database, when it's there. Safe for imports started together (below)."""
    mark = out + '.made-from.txt'
    fh2_db = fh2_db if fh2_db and os.path.isfile(fh2_db) else None
    want = fm_db.stamp(fh6_db, fh5_db, fh2_db) + f' | fh5 v{VERSION}'

    def ready():
        try:
            return os.path.isfile(out) and open(mark, encoding='utf-8').read() == want
        except OSError:
            return False
    if ready():
        return out
    # One import makes it and the others wait. It was written in place: of two imports started together in a new
    # work folder, each read the other's half-written file (29 of 30 builds of a sweep ended "database disk image
    # is malformed" or "database is locked"). Now it is made under another name and moved into place whole, behind
    # a lock file that says one is at it (one left by an import that died is passed over after half an hour).
    lock, said = out + '.making', False
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            if not said:
                log('FH5\'s database beside FH6\'s: another import is making it; waiting for it')
                said = True
            try:
                if time.time() - os.path.getmtime(lock) > 1800:
                    os.remove(lock)
                    continue
            except OSError:
                continue
            time.sleep(2)
            if ready():
                return out
    try:
        if ready():  # made while this one waited
            return out
        tmp = f'{out}.{os.getpid()}.tmp'
        for old in (tmp, mark):  # with no mark, a file left by a move that didn't finish is never taken for whole
            if os.path.isfile(old):
                os.remove(old)
        build(fh6_db, fh5_db, tmp, log, game_names(fh5_content) if fh5_content else None, fh2_db)
        for tries in range(30):  # an import still reading the file before (made from other files) holds it open
            try:
                os.replace(tmp, out)
                break
            except PermissionError:
                if tries == 29:
                    raise SystemExit(f'{out}: another program has it open, so the new one ({tmp}) can\'t take its '
                                     'place; close it and run this again')
                time.sleep(2)
        with open(mark + '.tmp', 'w', encoding='utf-8') as f:
            f.write(want)
        os.replace(mark + '.tmp', mark)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass
    return out


if __name__ == '__main__':
    if len(sys.argv) not in (4, 5, 6):
        sys.exit(__doc__)
    build(*sys.argv[1:4], names=game_names(sys.argv[4]) if len(sys.argv) > 4 else None,
          fh2_db=sys.argv[5] if len(sys.argv) > 5 else None)
    d = sqlite3.connect(sys.argv[3])
    for r in d.execute("SELECT TableName, ColumnName, How, A, B, SameShare, ErrorLeft, Rows FROM FM_Bridge_Columns "
                       "ORDER BY How = 'fh6 most common', TableName, ColumnName"):
        print('  %-38s %-38s %-15s %10s %10s  same %s  error left %s  (%d rows)' % (
            r[0], r[1], r[2], '' if r[3] is None else '%.4g' % r[3], '' if r[4] is None else '%.4g' % r[4],
            '' if r[5] is None else '%.0f%%' % (100 * r[5]), '' if r[6] is None else '%.1f%%' % (100 * r[6]), r[7]))
