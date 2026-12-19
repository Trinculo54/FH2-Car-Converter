"""Builds a car pack for the FH2 Mod Platform from its pack.ini.

usage: make_car_pack.py <game Mount folder> <pack source folder> [<pack folder>] [--fh6 <FH6 Content folder>]

The pack source folder has pack.ini (and the images it names):

  [pack]
  name = Mustang clone
  version = 1.0
  author = Trinculo54

  [car FOR_MustangCL_15]          a car the pack adds, by its media name
  base = FOR_MustangGT_15         the stock car it's a copy of (model and data)
  name = Mustang GT Clone         its name (Autoshow, top bar); default: the base car's
  id = 3000                       the car Id it asks for, 3000 to 8999 (for the platform: see Car Ids)
  short = Mustang Clone           its short name; default: the base car's
  price = 77777                   default: the base car's
  year = 2015                     default: the base car's
  data = LAN_Delta_92             the stock car its mechanical rows are copied from (engine, drivetrain, brakes,
                                  suspension, tyres and their upgrades), when not the base car: a car's
                                  drive (front, rear, all wheels) and engine placement come with them; its
                                  files and body (the upgrades its carbin names) are still the base car's
  make = FIA                      its maker, by its code (List_CarMake's ManufacturerCode): the make, its
                                  name and badge, country and region as FH2's cars of that make have them;
                                  default: the base car's (the Autoshow lists cars under their make)
  maker_id = 192                  for a maker FH2 hasn't got (make = CHV): the Id its row takes in the game's
  maker_name = Chevron            makers (a later Forza game's Id for it), its name, its country (List_Country's
  maker_country = 9               CountryID; default: the base car's) and a picture of its badge, see-through
  maker_logo = from-game/maker-logo.png   round it (default: the base car's maker's logos). The pack's SQL adds
                                  the maker where the platform can name it (2.9.3 on: its Platform_Features row
                                  "maker names as text") and no pack or mod has added it already, and puts the
                                  car under it; on an older platform the car stays under its base car's make
  group = JDM Icons               the car group the Autoshow files it under and whose championships it
                                  enters, by name or Id (fh2_bucket.py has FH2's 28); default: the base car's
  thumbnail = clone_green.png     an image in the source folder, or stock:<media name> for a stock
                                  car's thumbnail; default: the base car's
  model = model                   a folder (or zip) in the source folder with files of the car's
                                  own: they go into its zip over the base car's (see below)
  power, torque, weight, ...      its real specs: an engine of its own, its weight, and its ratings
                                  and class (carspecs.py has the keys)
  fh6 = FOR_MustangGTD_25         or its stock physics from Forza Horizon 6's database, that car's
                                  (fh6specs.py): needs --fh6, your FH6 install's Content folder
  engine_sound = FOR_MustangGTD25_FH6       its engine's sound name (carspecs.py): a stock car's sound's name, or
  engine_sound_base = FOR_MustangGT500_13   with engine_sound_base, one of its own: the SQL names the stock
                                  engine_sound_base (the game finds events only under stock names, so any other
                                  name is silent), the platform serves that bank under engine_sound, and an
                                  engine sound mod (SynthWrapper 0.7) renames the engine to engine_sound when it
                                  can play it; a real base car is untouched
  engine_synth = engine-synth/FOR_MustangGTD_25.synth   an engine sound mod's (SynthWrapper's) file for it: its
                                  folder is copied into the pack, and the platform tells the mod about it
  engine_bank = engine-bank/PG_POR_911GT3RS_23_FM.bank   or a sound bank of its own (fm_engine_bank.py's, which
                                  holds its event paths under engine_sound): copied into the pack's media as
                                  PG_<engine_sound>.bank, and the SQL names engine_sound (no engine_sound_base)

The pack folder (the source folder unless another is given) gets pack.ini and, for each car,
media\\cars\\<car>.zip, media\\Stripped\\RC1\\Thumbnail_<car>_Big/_Small.swatchbin, <car>.sql and, when
its carbin has a rear wing, <car>.part-ids.txt. Put it in the Azimuth folder's fh2-cars. The game
folder is only read.

Car Ids: a car's Id isn't set here. The platform gives each pack car one the first time it sees
it and keeps it after (fh2-mods\\platform-car-ids.txt; a bought car's Id is in the save), and puts it
where the SQL says {car:<car>}: pack.ini's id where that one is free, so every install gives the car
the same one, else the lowest free one from 3000 up. pack.ini is copied into the pack as it is.

Names: the SQL gives them as text; the platform makes them Data_Car.str keys, as the top bar only
shows a name from the string tables.

Thumbnails: an image is fitted to 816x459 and 192x108 on a transparent background and encoded as
the game's are (swatchbin.py). The Autoshow draws the make and model over the large one's top left,
so keep that part empty, as the game's are. The files are loose, at the path the game would read
in RC1.zip; the game reads them there.

The copy (a base car):
  - The zip is the base car's with its name rewritten inside its files (paths such as
    game:\\media\\cars\\<name>\\..., in carbin, model, material and light files) and in its entry
    names, so the new media name must be as long as the base car's: every string and offset stays
    as it was. Compiled shaders (.pso) are left as they are (a debug path in them names the base car;
    their bytes are checked when they're loaded). The zip keeps FH2's layout: local headers without
    extra fields, each entry's data offset in a 0x1123 extra field of its central-directory record,
    entries in upper-case name order. Entries that don't change keep their compressed bytes.
  - The SQL copies the base car's rows when the platform builds the database (INSERT ... SELECT, so
    it works on whatever database it's built on): Data_Car with the new Id, media name, model id and
    the pack's values, ContentId 0 (no licence gate); every table keyed to the car by Ordinal or
    CarId, with the car's own row ids (<id> * 1000 + n) renumbered for the new Id; Combo_Colors (ids
    of their own) get new ones. The engines, drivetrains, body and wheel are shared with the base car, but
    for those its specs give it of its own (carspecs.py, fh6specs.py).
    BucketListChallenges isn't copied (it would put the car in a second Bucket List challenge), nor are
    the races and championships the base car is in or its colour exceptions (NOT_COPIED).
  - The carbin names its upgradeable parts' models by their rows' Ids (carbin.py). The body's are
    shared, but the rear wing's rows are the car's own, renumbered with its Id, which isn't known
    here. So the carbin is stored (deflate in stored blocks, its bytes at fixed places) and
    <car>.part-ids.txt says where its rear wing Ids are: the platform sets them when it gives the car
    its Id, in its copy of the zip on the game's temp drive. A car with a body of its own (its specs
    need one: carspecs.needs_own_body) has its body's part Ids and body Id listed too.

The model: model= names a folder (or zip) laid out as inside a car zip, e.g.
scene\\Exterior\\Hood\\hood_a.modelbin or Textures\\AO\\hood_a_AO.swatchbin. Each file replaces the base
car's file at that path (matched without regard to case), or is added. They're taken as they are,
but for the base car's name, which is rewritten in them as in the base car's files: they should
already be FH2's formats, with paths that name this car. Files whose names start with "." are
left out. Without model=, or with an empty folder, the car is the base car's model under its name.

Files this made before for a car pack.ini no longer has are removed (it keeps a list of what it
made, .made-by-make_car_pack.txt).
"""
import configparser
import os
import re
import shutil
import sqlite3
import struct
import sys
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carbin  # noqa: E402
import carspecs  # noqa: E402
import swatchbin  # noqa: E402

MADE = '.made-by-make_car_pack.txt'


def stock_db(mount):
    path = os.path.join(mount, 'media', 'Stripped', 'gamedbRC.slt').replace('\\', '/')
    return sqlite3.connect(f'file:{path}?mode=ro', uri=True)


def read_model(path):
    """model=: (path in the zip with /, bytes) for each file of a folder or zip, but those named ".*"."""
    out = []
    if os.path.isdir(path):
        for d, _, files in os.walk(path):
            for f in files:
                full = os.path.join(d, f)
                rel = os.path.relpath(full, path).replace('\\', '/')
                if not any(part.startswith('.') for part in rel.split('/')):
                    out.append((rel, open(full, 'rb').read()))
    elif os.path.isfile(path) and path.lower().endswith('.zip'):
        with zipfile.ZipFile(path) as z:
            for i in z.infolist():
                rel = i.filename.replace('\\', '/')
                if not i.is_dir() and not any(part.startswith('.') for part in rel.split('/')):
                    out.append((rel, z.read(i)))
    else:
        sys.exit(f'model= {path}: no such folder or zip')
    return sorted(out)


def stored(data):
    """Raw deflate of `data` in stored blocks, so its bytes can be changed in place: byte u of `data` is
    at u + 5 * (u // 65535 + 1)."""
    out = bytearray()
    for i in range(0, max(len(data), 1), 65535):
        chunk = data[i:i + 65535]
        out += bytes([i + 65535 >= len(data)]) + struct.pack('<HH', len(chunk), len(chunk) ^ 0xFFFF) + chunk
    return bytes(out)


def _shared_library(encoding):
    """A pattern of paths into the game's shared library (game:\\media\\cars\\_library\\...), in that encoding."""
    def lit(text):
        return b''.join(re.escape(ch.encode(encoding)) for ch in text)
    sep = b'(?:' + lit('\\') + b'|' + lit('/') + b')+'
    char = b'(?:[\x21-\x7e]' + (b'\x00' if encoding == 'utf-16-le' else b'') + b')'
    return re.compile(b'(?i)' + lit('game:') + sep + lit('media') + sep + lit('cars') + sep + lit('_library') + sep +
                      char + b'*')


SHARED = {'latin-1': _shared_library('latin-1'), 'utf-16-le': _shared_library('utf-16-le')}


def rename(body, table, encoding):
    """body with each old spelling (table's keys) made the new one, but inside paths into the game's shared library:
    files there keep the base car's name (its wheel's AO map, on some cars), so a path to one has to stay as it is."""
    keep = [m.span() for m in SHARED[encoding].finditer(body)]
    if not keep:
        for a, b in table.items():
            body = body.replace(a, b)
        return body
    out, pos = [], 0
    for start, end in keep + [(len(body), len(body))]:
        part = body[pos:start]
        for a, b in table.items():
            part = part.replace(a, b)
        out += [part, body[start:end]]
        pos = end
    return b''.join(out)


def clone_zip(mount, old, new, dst, model=(), old_id=None, own_body=False):
    """The base car's zip with its name rewritten, and the model= files over it (see the module's
    notes). Returns where its carbin names part Ids of the car's own, for <car>.part-ids.txt:
    (the carbin's local header offset, [(offset in the zip, n)]), or None."""
    forms = {f(old).encode(): f(new).encode() for f in (str.__str__, str.lower, str.upper)}
    data = open(os.path.join(mount, 'media', 'cars', old + '.zip'), 'rb').read()
    eocd = data.rfind(b'PK\x05\x06')
    _, _, _, count, cd_size, cd_off, clen = struct.unpack_from('<HHHHIIH', data, eocd + 4)
    if cd_off + cd_size != eocd or clen:
        sys.exit(f'{old}.zip: unexpected zip layout')
    entries = []
    p = cd_off
    for _ in range(count):
        (sig, made, need, flag, method, t, d, crc, csize, usize, nlen, xlen, cmlen, disk, iattr, eattr,
         lho) = struct.unpack_from('<IHHHHHHIIIHHHHHII', data, p)
        name = data[p + 46:p + 46 + nlen]
        extra = data[p + 46 + nlen:p + 46 + nlen + xlen]
        p += 46 + nlen + xlen + cmlen
        lnlen, lxlen = struct.unpack_from('<HH', data, lho + 26)
        start = lho + 30 + lnlen + lxlen
        if sig != 0x02014B50 or lxlen or extra != struct.pack('<HHI', 0x1123, 4, start):
            sys.exit(f'{old}.zip: {name}: unexpected entry layout')
        entries.append(dict(made=made, need=need, flag=flag, method=method, t=t, d=d, crc=crc, usize=usize,
                            name=name, iattr=iattr, eattr=eattr, raw=data[start:start + csize]))
    names = [e['name'].decode('latin-1') for e in entries]
    in_order = names == sorted(names, key=str.upper)
    # every other spelling of the name the zip has (the 2000 Silvia Spec-R's NIS_silviaspecr_00_gauges_DIFF and
    # NIS_silviaSpecR_00_interior_* files, which its models name in lower case: the game's paths aren't case-sensitive),
    # as the new name in that spelling's case. Else such a file kept the old name and its renamed paths found nothing.
    def spelled(s):
        return ''.join(n.upper() if c.isupper() else n.lower() if c.islower() else n for c, n in zip(s, new))
    any8, any16 = re.compile(re.escape(old.encode()), re.I), re.compile(re.escape(old.encode('utf-16-le')), re.I)
    seen = set()
    for e in entries:
        seen.update(m.group().decode('latin-1') for m in any8.finditer(e['name']))
        if e['method'] in (0, 8) and not e['name'].lower().endswith(b'.pso'):
            body = e['raw'] if e['method'] == 0 else zlib.decompress(e['raw'], -15)
            seen.update(m.group().decode('latin-1') for m in any8.finditer(body))
            seen.update(m.group().decode('utf-16-le') for m in any16.finditer(body))
    for rel, content in model:
        seen.update(m.group().decode('latin-1') for m in any8.finditer(rel.encode('latin-1')))
        if not rel.lower().endswith('.pso'):
            seen.update(m.group().decode('latin-1') for m in any8.finditer(content))
            seen.update(m.group().decode('utf-16-le') for m in any16.finditer(content))
    for s in sorted(seen):
        forms.setdefault(s.encode(), spelled(s).encode())
    utf16 = {k.decode().encode('utf-16-le'): v.decode().encode('utf-16-le') for k, v in forms.items()}
    changed = renamed = shaders = 0
    for e in entries:
        for a, b in forms.items():
            if a in e['name']:
                e['name'] = e['name'].replace(a, b)
                renamed += 1
        if e['method'] not in (0, 8):
            print(f'  {e["name"].decode()}: compression {e["method"]}, left as it is')
            continue
        body = e['raw'] if e['method'] == 0 else zlib.decompress(e['raw'], -15)
        if e['name'].lower().endswith(b'.pso'):
            shaders += any(a in body for a in forms)
            continue
        out = rename(rename(body, forms, 'latin-1'), utf16, 'utf-16-le')
        shared = sum(m.group().lower().count(old.lower().encode()) for m in SHARED['latin-1'].finditer(out))
        if (rest := out.lower().count(old.lower().encode()) - shared):
            print(f'  {e["name"].decode()}: {rest} other spelling(s) of {old} left')
        if shared:
            print(f'  {e["name"].decode()}: {shared} path(s) into the game\'s library kept as they are (its files there '
                  f'have {old}\'s name)')
        if out != body:
            changed += 1
            e['crc'] = zlib.crc32(out) & 0xFFFFFFFF
            if e['method'] == 8:
                c = zlib.compressobj(9, zlib.DEFLATED, -15)
                e['raw'] = c.compress(out) + c.flush()
            else:
                e['raw'] = out
    # the car's own files, over the base car's (renamed the same way, as they may name the base car)
    replaced = added = 0
    by_name = {e['name'].decode('latin-1').lower(): e for e in entries}
    for rel, content in model:
        name = rel.encode('latin-1')
        for a, b in forms.items():
            name = name.replace(a, b)
        if not rel.lower().endswith('.pso'):
            content = rename(rename(content, forms, 'latin-1'), utf16, 'utf-16-le')
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        fields = dict(method=8, need=20, crc=zlib.crc32(content) & 0xFFFFFFFF, usize=len(content),
                      raw=c.compress(content) + c.flush())
        if (e := by_name.get(name.decode('latin-1').lower())):
            e.update(fields)
            replaced += 1
        else:
            first = entries[0]
            e = dict(made=first['made'], flag=0, t=first['t'], d=first['d'], name=name, iattr=0, eattr=0, **fields)
            entries.append(e)
            by_name[name.decode('latin-1').lower()] = e
            added += 1
    # the carbin's part Ids of the car's own (its rear wing's), which the platform sets for the car's Id:
    # its bytes are stored, so they're at fixed places
    own = None
    for e in entries:
        if e['name'].lower().endswith(b'.carbin') and e['method'] in (0, 8) and old_id is not None:
            content = e['raw'] if e['method'] == 0 else zlib.decompress(e['raw'], -15)
            if (sites := carbin.own_part_ids(content, old_id, own_body)):
                e.update(method=8, raw=stored(content), sites=sites)
    if in_order:
        entries.sort(key=lambda e: e['name'].decode('latin-1').upper())
    body, central = bytearray(), bytearray()
    for e in entries:
        lho = len(body)
        name = e['name']
        body += struct.pack('<IHHHHHIIIHH', 0x04034B50, e['need'], e['flag'], e['method'], e['t'], e['d'], e['crc'],
                            len(e['raw']), e['usize'], len(name), 0) + name
        start = len(body)
        if e.get('sites'):
            own = (lho, [(start + o + 5 * (o // 65535 + 1), n) for o, n in e['sites']])
        body += e['raw']
        central += struct.pack('<IHHHHHHIIIHHHHHII', 0x02014B50, e['made'], e['need'], e['flag'], e['method'], e['t'],
                               e['d'], e['crc'], len(e['raw']), e['usize'], len(name), 8, 0, 0, e['iattr'],
                               e['eattr'], lho) + name + struct.pack('<HHI', 0x1123, 4, start)
    out = bytes(body + central + struct.pack('<IHHHHIIH', 0x06054B50, 0, 0, len(entries), len(entries),
                                             len(central), len(body), 0))
    write(dst, out)
    print(f'  {os.path.basename(dst)}: {len(out)} bytes, {renamed} entries renamed, {changed} rewritten'
          f'{f", {shaders} compiled shaders still name {old}" if shaders else ""}'
          f'{f"; model: {replaced} file(s) replaced, {added} added" if model else ""}')
    return own


def stock_thumbnails(mount, db, media):
    """A stock car's thumbnail swatchbins: game:\\Media\\Stripped\\RC<n>\\Thumbnail_<id>.png is
    RC<n>.zip's Thumbnail_<id>_Big/_Small.swatchbin."""
    row = db.execute('SELECT Thumbnail FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (media,)).fetchone()
    if not row:
        sys.exit(f'the game has no car {media}')
    parts = row[0].split('\\')
    rc, stem = parts[-2], parts[-1][:-len('.png')]
    with zipfile.ZipFile(os.path.join(mount, 'media', 'Stripped', rc + '.zip')) as z:
        return {size: z.read(stem + size + '.swatchbin') for size in ('_Big', '_Small')}


def text(s):
    return "'" + s.replace("'", "''") + "'"


# the base car's rows that aren't copied: its Bucket List challenge, the races and championships it's in (their Ids
# aren't the car's; a copy clashed, and would enter the new car in them), its colour exceptions (the same Ids), the
# events it's the given car of (EventCars is keyed by AnthemEventId: a copy fails UNIQUE, and the platform then drops
# the pack's whole SQL; 11 stock cars, 19 FH6 cars on them)
NOT_COPIED = {'Data_Car', 'BucketListChallenges', 'RaceParticipants', 'AnthemEventParticipants', 'MiniCareerCars',
              'Combo_Colors_Exceptions', 'EventCars', 'Rewards_EventCars'}


# the mechanical rows: copied from the data template (data =) when there is one, not the base car
MECHANICAL = ('List_UpgradeEngine', 'List_UpgradeDrivetrain', 'List_UpgradeBrakes', 'List_UpgradeSpringDamper',
              'List_SpringDamperPhysics', 'List_UpgradeAntiSwayFront', 'List_UpgradeAntiSwayRear', 'List_AntiSwayPhysics',
              'List_UpgradeTireCompound', 'List_UpgradeRimSizeFront', 'List_UpgradeRimSizeRear')


def mechanical(table):
    return table.startswith(('List_UpgradeEngine', 'List_UpgradeDrivetrain')) or table in MECHANICAL


def car_sql(db, car, base, values, data_id=None):
    """SQL that copies the base car's rows for `car` (see the module's notes); the mechanical ones (MECHANICAL) the
    data template's (`data_id`) when there is one."""
    old_id = db.execute('SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (base,)).fetchone()[0]
    data_id = data_id or old_id
    new_id = '{car:' + car + '}'

    def cols(t):
        return [r[1] for r in db.execute(f'PRAGMA table_info([{t}])')]

    def q(c):
        return f'[{c}]'

    sql = [f'-- {car}: a copy of {base} (car {old_id}). Made by make_car_pack.py; the platform puts the car\'s Id '
           f'where it says {new_id}.']
    fixed = {'Id': new_id, 'MediaName': text(car), 'ModelId': new_id, 'ContentId': '0', **values}
    if data_id != old_id:  # the drivetrain is the data template's
        fixed.setdefault('PowertrainID', f'(SELECT PowertrainID FROM Data_Car WHERE Id = {data_id})')
        fixed.setdefault('DriveTypeID', f'(SELECT DriveTypeID FROM Data_Car WHERE Id = {data_id})')
    dc = cols('Data_Car')
    sql.append(f'INSERT INTO Data_Car ({",".join(map(q, dc))}) SELECT ' + ','.join(fixed.get(c, q(c)) for c in dc) +
               f' FROM Data_Car WHERE Id = {old_id};')
    copied, pointers = [], []
    for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
        if t in NOT_COPIED:
            continue
        src = data_id if mechanical(t) else old_id  # the car these rows are copied from
        lo, hi, shift = src * 1000, src * 1000 + 999, f'({new_id} - {src}) * 1000'
        cs = cols(t)
        key = next((c for c in cs if c.lower() in ('ordinal', 'carid')), None)
        # a row numbered as another car's (a few rim sizes) would clash: only the car's own range, where it has such
        # rows here or its Id is unique (then such a row clashes in any database, carspecs.own_rows())
        idc = next((c for c in cs if c.lower() == 'id'), None) if key and t != 'Combo_Colors' else None
        stray = idc and db.execute(f'SELECT 1 FROM [{t}] WHERE [{key}] = ? AND NOT [{idc}] BETWEEN {lo} AND {hi}',
                                   (src,)).fetchone()
        own = f' AND [{idc}] BETWEEN {lo} AND {hi}' if idc and (stray or carspecs.own_rows(db, t, cs, lo, hi)) else ''
        n = key and db.execute(f'SELECT count(*) FROM [{t}] WHERE [{key}] = ?{own}', (src,)).fetchone()[0]
        if not n:
            continue
        exprs = []
        for c in cs:
            if c == key:
                exprs.append(new_id)
            elif t == 'Combo_Colors' and c == 'ID':
                exprs.append('(SELECT max(ID) FROM Combo_Colors) + [Sequence]')  # colour ids aren't the car's own
            elif c.lower().endswith('id') and c.lower() != 'carbodyid':  # the base car's body is shared
                exprs.append(f'CASE WHEN {q(c)} BETWEEN {lo} AND {hi} THEN {q(c)} + {shift} ELSE {q(c)} END')
            else:
                exprs.append(q(c))
        sql.append(f'INSERT INTO [{t}] ({",".join(map(q, cs))}) SELECT {",".join(exprs)} FROM [{t}] '
                   f'WHERE [{key}] = {src}{own};')
        copied.append(f'{t} ({n})' + (' from the data template' if src != old_id else ''))
        pointers += [(t, c, f'[{key}] = {src}{own}', src) for c in cs
                     if c.lower().endswith('id') and c.lower() not in ('id', 'carbodyid') and c != key]
    sql += pointed_sql(db, pointers, new_id, copied)
    print(f'  {car}.sql: Data_Car and {", ".join(copied)}')
    return '\r\n'.join(sql) + '\r\n'


def pointed_sql(db, pointers, new_id, copied):
    """SQL copying the rows the copied rows point at by an Id in their car's range, in tables without a car column
    (which car_sql's loop doesn't copy): a table whose first column has the pointing column's name. These are the
    wings' own aero rows (List_AeroPhysics: 109 of 354 stock cars' wings have aero rows numbered as the car's, the
    Escort RS Cosworth's among them), which the renumbered copies left pointing at nothing. Copied with the same
    renumbering, only those the copies point at. `pointers`: (table, column, its rows' WHERE, the car copied)."""
    out = []
    for (u,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
        cs = [r[1] for r in db.execute(f'PRAGMA table_info([{u}])')]
        if u in NOT_COPIED or any(c.lower() in ('ordinal', 'carid') for c in cs):
            continue
        by_src = {}
        for t, c, where, src in pointers:
            if c.lower() == cs[0].lower():
                by_src.setdefault(src, []).append(f'SELECT [{c}] FROM [{t}] WHERE {where}')
        for src, subs in by_src.items():
            lo, hi = src * 1000, src * 1000 + 999
            rows = f'[{cs[0]}] BETWEEN {lo} AND {hi} AND [{cs[0]}] IN ({" UNION ".join(subs)})'
            n = db.execute(f'SELECT count(*) FROM [{u}] WHERE {rows}').fetchone()[0]
            if not n:
                continue
            shift = f'({new_id} - {src}) * 1000'
            exprs = [f'CASE WHEN [{c}] BETWEEN {lo} AND {hi} THEN [{c}] + {shift} ELSE [{c}] END' if c.lower().endswith('id')
                     else f'[{c}]' for c in cs]
            out.append(f'INSERT INTO [{u}] ({",".join(f"[{c}]" for c in cs)}) SELECT {",".join(exprs)} FROM [{u}] '
                       f'WHERE {rows};')
            copied.append(f'{u} ({n}, the rows they point at)')
    return out


def make_values(db, code):
    """Data_Car's make columns for a maker code (FIA): MakeID from List_CarMake, and MakeName, MakeIcon, CountryID
    and RegionID as FH2's own cars of that make have them (the first by Id)."""
    r = db.execute('SELECT ID FROM List_CarMake WHERE upper(ManufacturerCode) = ?', (code.strip().upper(),)).fetchone()
    if not r:
        sys.exit(f'make = {code}: FH2 has no maker with that code')
    car = db.execute('SELECT MakeName, MakeIcon, CountryID, RegionID FROM Data_Car WHERE MakeID = ? ORDER BY Id LIMIT 1',
                     (r[0],)).fetchone()
    out = {'MakeID': str(r[0])}
    if car:
        out.update({'MakeName': text(car[0]) if car[0] is not None else 'NULL',
                    'MakeIcon': text(car[1]) if car[1] is not None else 'NULL',
                    'CountryID': str(car[2]) if car[2] is not None else 'NULL',
                    'RegionID': str(car[3]) if car[3] is not None else 'NULL'})
    return out


def new_maker(mount, db, src, pack, base, c):
    """A maker FH2 hasn't got, from a car's pack.ini keys (makers.py has the story): {'code', 'id', 'name',
    'country', 'icons', 'files'}. 'icons' are the two logo paths its row gets: the pack's own, made here from
    maker_logo in the two sizes FH2's are (Stripped\\RC1\\Manu_Logo_<code> and L_Manu_Logo_<code>, beside the
    thumbnails, encoded as the base car's maker's are), else the base car's maker's. 'files' are those written."""
    import makers
    code = c['make'].strip().upper()
    if not re.fullmatch(r'[A-Z0-9]{1,8}', code):
        sys.exit(f'make = {c["make"]}: a maker\'s code is up to 8 letters and digits')
    try:
        make_id = int(c['maker_id'])
        country = int(c['maker_country']) if c.get('maker_country') else None
    except ValueError:
        sys.exit(f'make = {code}: maker_id and maker_country are numbers')
    other = db.execute('SELECT ManufacturerCode FROM List_CarMake WHERE ID = ?', (make_id,)).fetchone()
    if other or not 0 < make_id < 1000:
        sys.exit(f'make = {code}: maker_id {make_id} is ' + (f'FH2\'s {other[0]}' if other else 'out of range (1 to 999)'))
    if country is not None and not db.execute('SELECT 1 FROM List_Country WHERE CountryID = ?', (country,)).fetchone():
        sys.exit(f'make = {code}: FH2 has no country {country} (leave maker_country out for the base car\'s)')
    own = db.execute('SELECT m.IconPath, m.IconPathLarge FROM Data_Car c JOIN List_CarMake m ON m.ID = c.MakeID '
                     'WHERE c.MediaName = ? COLLATE NOCASE', (base,)).fetchone()
    m = {'code': code, 'id': make_id, 'name': c['maker_name'].strip(), 'country': country, 'icons': list(own), 'files': []}
    if c.get('maker_logo'):
        from PIL import Image
        image = Image.open(os.path.join(src, c['maker_logo']))
        icons = []
        for stem, stock in zip((f'Manu_Logo_{code}', f'L_Manu_Logo_{code}'), own):
            parts = stock.split('\\')
            with zipfile.ZipFile(os.path.join(mount, 'media', 'Stripped', parts[-2] + '.zip')) as z:
                template = z.read(parts[-1])
            w, h = swatchbin.info(template)[:2]
            path = os.path.join(pack, 'media', 'Stripped', 'RC1', stem + '.swatchbin')
            write(path, swatchbin.encode(makers.fit(image, w, h), template, False))  # a PNG's alpha is straight
            m['files'].append(path)
            icons.append(f'game:\\Media\\Stripped\\RC1\\{stem}.swatchbin')
        m['icons'] = icons
    return m


def maker_sql(car, m):
    """The statements that add maker `m` (new_maker()) to the game's makers and put `car` under it. The maker is
    found by its code, so the row another pack or mod added is joined whatever its Id; the row is only made where
    the platform gives its name a string-table key, and the car only moved where the row is. A car's MakeName is
    its maker's DisplayName in the game's own rows: as text here, which the platform makes the same reference."""
    import makers
    code = text(m['code'])
    row = f'FROM List_CarMake WHERE upper(ManufacturerCode) = {code}'
    its = '{car:' + car + '}'
    country = str(m['country']) if m['country'] is not None else f'(SELECT CountryID FROM Data_Car WHERE Id = {its})'
    return [
        f'-- FH2 has no maker {m["code"]}: {m["name"]} joins the game\'s makers where the platform can name it (its '
        f'Platform_Features row "{makers.FEATURE}") and nothing has added it yet, and {car} goes under it; on an older '
        'platform the car stays under its base car\'s make.',
        'CREATE TABLE IF NOT EXISTS Platform_Features (Name TEXT PRIMARY KEY);',
        'INSERT OR IGNORE INTO List_CarMake (ID, DisplayName, ManufacturerCode, CountryID, IconPath, IconPathLarge, '
        f'IconPathBase, Profile) SELECT {m["id"]}, {text(m["name"])}, {code}, {country}, {text(m["icons"][0])}, '
        f'{text(m["icons"][1])}, {code}, {text(m["name"])} '
        f"WHERE EXISTS (SELECT 1 FROM Platform_Features WHERE Name = '{makers.FEATURE}') AND NOT EXISTS (SELECT 1 {row});",
        f'UPDATE Data_Car SET MakeID = (SELECT ID {row}), MakeName = (SELECT DisplayName {row}), '
        f'CountryID = (SELECT CountryID {row}), RegionID = coalesce((SELECT r.RegionID FROM List_Country r WHERE '
        f'r.CountryID = (SELECT CountryID {row})), RegionID) WHERE Id = {its} AND EXISTS (SELECT 1 {row});']


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path + '.tmp', 'wb').write(data)
    os.replace(path + '.tmp', path)


def main():
    args = sys.argv[1:]
    fh6 = None
    if '--fh6' in args:
        i = args.index('--fh6')
        fh6 = args[i + 1] if i + 1 < len(args) else sys.exit(__doc__)
        del args[i:i + 2]
    if len(args) not in (2, 3):
        sys.exit(__doc__)
    mount, src = args[0], args[1]
    pack = args[2] if len(args) == 3 else src
    ini = configparser.ConfigParser(interpolation=None)
    ini.optionxform = str
    if not ini.read(os.path.join(src, 'pack.ini'), encoding='utf-8-sig'):
        sys.exit(f'no pack.ini in {src}')
    db = stock_db(mount)
    made = []
    cars = [s[4:].strip() for s in ini.sections() if s.lower().startswith('car ')]
    if not cars:
        sys.exit('pack.ini has no [car <media name>] section')
    for car in cars:
        c = ini['car ' + car]
        base = c.get('base')
        if not base:
            sys.exit(f'[car {car}] has no base=')
        if len(base) != len(car):
            sys.exit(f'{car} must be as long as {base} ({len(base)} characters): its name is rewritten in place')
        if db.execute('SELECT 1 FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (car,)).fetchone():
            sys.exit(f'the game already has a car called {car}')
        print(f'{car}: a copy of {base}')
        values = {}
        if c.get('name'):
            values['DisplayName'] = text(c['name'])
        if c.get('short'):
            values['ModelShort'] = text(c['short'])
        if c.get('price'):
            values['BaseCost'] = str(int(c['price']))
        if c.get('year'):
            values['Year'] = str(int(c['year']))
        maker = None
        if c.get('make'):
            import makers
            if makers.fh2_has(db, c['make']) is None and c.get('maker_id') and c.get('maker_name'):
                maker = new_maker(mount, db, src, pack, base, c)  # a maker FH2 hasn't got
                made += maker['files']
                print(f'  maker: {maker["name"]} ({maker["code"]}), a maker FH2 hasn\'t got: row {maker["id"]} where the '
                      'platform can name it, ' + (f'{len(maker["files"])} logo(s) of its own' if maker['files'] else
                                                  'the base car\'s maker\'s logos'))
            else:
                values.update(make_values(db, c['make']))
        model = read_model(os.path.join(src, c['model'])) if c.get('model') else []
        zip_path = os.path.join(pack, 'media', 'cars', car + '.zip')
        old_id = db.execute('SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (base,)).fetchone()[0]
        data_id = None
        if c.get('data') and c['data'].lower() != base.lower():
            r = db.execute('SELECT Id FROM Data_Car WHERE lower(MediaName) = ?', (c['data'].lower(),)).fetchone()
            if not r:
                sys.exit(f'{car}: data = {c["data"]}: no such stock car')
            data_id = r[0]
            print(f'  its mechanical rows: {c["data"]}\'s (car {data_id})')
        own_body = carspecs.needs_own_body(c)
        own = clone_zip(mount, base, car, zip_path, model, old_id, own_body)
        made.append(zip_path)
        what = 'rear wing and body' if own_body else 'rear wing'
        if own:
            ids_path = os.path.join(pack, car + '.part-ids.txt')
            write(ids_path, ('; Made by make_car_pack.py. When the platform gives this car its Id, it sets the u32 at each\r\n'
                             f'; offset of the zip to that Id * 1000 + n: its carbin\'s {what} Ids, as the car\'s own\r\n'
                             '; database rows are numbered.\r\n'
                             f'zip cars\\{car}.zip\r\nentry {own[0]}\r\n' +
                             ''.join(f'at {o} {n}\r\n' for o, n in own[1])).encode())
            made.append(ids_path)
            print(f'  {car}.part-ids.txt: {len(own[1])} {what} Id(s) in its carbin, for the platform to set')
        thumb = c.get('thumbnail')
        if thumb:
            if thumb.lower().startswith('stock:'):
                files = stock_thumbnails(mount, db, thumb[6:].strip())
            else:
                from PIL import Image
                image = Image.open(os.path.join(src, thumb))
                files = {size: swatchbin.encode(image, t) for size, t in stock_thumbnails(mount, db, base).items()}
            for size, data in files.items():
                path = os.path.join(pack, 'media', 'Stripped', 'RC1', f'Thumbnail_{car}{size}.swatchbin')
                write(path, data)
                made.append(path)
            values['Thumbnail'] = text(f'game:\\Media\\Stripped\\RC1\\Thumbnail_{car}.png')
            print(f'  thumbnail: {thumb} as Stripped\\RC1\\Thumbnail_{car}')
        sql_path = os.path.join(pack, car + '.sql')
        sql = car_sql(db, car, base, values, data_id)
        # its own engine, weight and performance figures, from its specs (carspecs.py) or FH6 (fh6specs.py)
        extra = carspecs.specs_sql(db, old_id, c, print, fh6, data_id)
        if extra:
            sql += '\r\n'.join(line.replace('{car}', '{car:' + car + '}') for line in extra) + '\r\n'
        # its own car group (Hypercars, JDM Icons...): the copy of the base car's row is the base car's
        if c.get('group'):
            import fh2_bucket
            group = fh2_bucket.group_id(c['group'])
            if group is None:
                sys.exit(f'{car}: group = {c["group"]}: not one of FH2\'s car groups (' +
                         ', '.join(n for n, _ in fh2_bucket.FH2.values()) + ')')
            sql += '\r\n'.join(fh2_bucket.sql('{car:' + car + '}', group)) + '\r\n'
            print(f'  its car group: {fh2_bucket.name(group)}')
        if maker:
            sql += '\r\n'.join(maker_sql(car, maker)) + '\r\n'
        write(sql_path, sql.encode())
        made.append(sql_path)
        # its own engine sound for an engine sound mod (SynthWrapper): the folder of its engine_synth file, copied
        # into the pack (the platform lists it in fh2-mods\platform-engine-synths.txt)
        if c.get('engine_synth') and os.path.abspath(pack) != os.path.abspath(src):
            folder = os.path.dirname(c['engine_synth'].replace('/', os.sep))
            if not os.path.isfile(os.path.join(src, c['engine_synth'])):
                sys.exit(f'{car}: engine_synth {c["engine_synth"]} is not in {src}')
            n = 0
            for root, _, files in os.walk(os.path.join(src, folder)):
                for f in files:
                    s_path = os.path.join(root, f)
                    d_path = os.path.join(pack, os.path.relpath(s_path, src))
                    if not (os.path.exists(d_path) and os.path.getsize(d_path) == os.path.getsize(s_path)
                            and os.path.getmtime(d_path) >= os.path.getmtime(s_path)):
                        os.makedirs(os.path.dirname(d_path), exist_ok=True)
                        shutil.copy2(s_path, d_path)
                    made.append(d_path)
                    n += 1
            print(f'  engine sound: {c.get("engine_sound")} (events from {c.get("engine_sound_base")}), '
                  f'{c["engine_synth"]} and {n} file(s) beside it')
        # an engine sound bank of its own (fm_engine_bank.py's): into the pack's media as PG_<engine_sound>.bank, where
        # the game loads that engine's sound from; the bank carries its event paths under that name
        if c.get('engine_bank'):
            s_path = os.path.join(src, c['engine_bank'].replace('/', os.sep))
            if not os.path.isfile(s_path):
                sys.exit(f'{car}: engine_bank {c["engine_bank"]} is not in {src}')
            if not c.get('engine_sound') or c.get('engine_sound_base'):
                sys.exit(f'{car}: engine_bank needs engine_sound (its name) and no engine_sound_base')
            d_path = os.path.join(pack, 'media', 'audio', 'fmodanthem', 'durango', f'PG_{c["engine_sound"]}.bank')
            if os.path.abspath(s_path) != os.path.abspath(d_path) and not (
                    os.path.exists(d_path) and os.path.getsize(d_path) == os.path.getsize(s_path)
                    and os.path.getmtime(d_path) >= os.path.getmtime(s_path)):
                os.makedirs(os.path.dirname(d_path), exist_ok=True)
                shutil.copy2(s_path, d_path)
            made.append(d_path)
            print(f'  engine sound: {c["engine_sound"]}, its own bank ({c["engine_bank"]})')
        # files of its own loose in the pack's media, not in its zip (pack.ini's loose =: a folder of pack-src laid
        # out as media is; the platform reads them where the game would read those paths, as mediaoverride's).
        # fh2_licence_plates.py's plate model is one: the Licence Plates mod works on the files the game opens
        if c.get('loose'):
            folder = os.path.join(src, c['loose'].replace('/', os.sep))
            if not os.path.isdir(folder):
                sys.exit(f'{car}: loose = {c["loose"]}: no such folder in {src}')
            n = 0
            for root, _, files in os.walk(folder):
                for f in files:
                    s_path = os.path.join(root, f)
                    d_path = os.path.join(pack, 'media', os.path.relpath(s_path, folder))
                    if os.path.abspath(s_path) != os.path.abspath(d_path):
                        os.makedirs(os.path.dirname(d_path), exist_ok=True)
                        shutil.copyfile(s_path, d_path)
                    made.append(d_path)
                    n += 1
            print(f'  {n} file(s) of its own loose in the pack\'s media ({c["loose"]})')
    if os.path.abspath(pack) != os.path.abspath(src):
        shutil.copyfile(os.path.join(src, 'pack.ini'), os.path.join(pack, 'pack.ini'))
    # what an earlier build made that this one didn't
    record = os.path.join(pack, MADE)
    rel = sorted(os.path.relpath(p, pack) for p in made)
    if os.path.exists(record):
        for old in open(record, encoding='utf-8').read().splitlines():
            if old and old not in rel and os.path.isfile(os.path.join(pack, old)):
                os.remove(os.path.join(pack, old))
                print(f'removed {old} (made for a car pack.ini no longer has)')
                d = os.path.dirname(os.path.join(pack, old))  # and the folders it leaves empty (loose =)
                while os.path.abspath(d) != os.path.abspath(pack) and os.path.isdir(d) and not os.listdir(d):
                    os.rmdir(d)
                    d = os.path.dirname(d)
    open(record, 'w', encoding='utf-8', newline='\n').write('\n'.join(rel) + '\n')
    print(f'{pack}: {len(cars)} car(s)')


if __name__ == '__main__':
    main()
