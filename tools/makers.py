"""Makers FH2 hasn't got: what a pack needs to add one to the game's makers, read from a later Forza game.

FH2 lists its cars under their make (the Autoshow, MY CARS). A car of a maker FH2 has none of (Chevron, Brabham,
Datsun: 43 of Forza Horizon 6's makers and 45 of Forza Motorsport's) used to go under its base car's make. Now
its pack adds the maker to the game's: a row in List_CarMake, the maker's name and its two logos.

The row. Forza keeps a maker's Id from game to game (FH2 has 51 of FH6's under the same Id, and the makers other
people's packs add use the later games' Ids too), so the row takes the source game's Id. One doesn't fit: Datsun's
124 is another maker's in FH2, and it gets a free one below 200 (pick_id). Packs and mods find a maker by its code
(ManufacturerCode, "CHV"), never by its Id, so a second pack of the same maker joins the first's row whatever Id
that has (make_car_pack.maker_sql).

The name. The game shows a maker's name only from its string table (List_CarMake.str), and a pack can't write
that: the platform gives a name written as text a key there, from 2.9.3 (its Platform_Features row "maker names
as text"). On an older platform the pack's SQL adds nothing and the car stays under its base car's make.

The logos. FH2 has two for a maker, 220 x 184 and 440 x 376, see-through round the badge. Forza Motorsport's are
smaller (its widest is 400 x 100, the badge about 200 across) and FH6's 156 x 113, so the badge is cut out by its
alpha and scaled to fill the same share of FH2's picture that FH2's own do (fit()).

Which picture. FH2's menus are dark and its own one-colour logos white (Subaru, Acura, Jeep). The Horizon games'
are drawn the same way, so theirs is taken first. Forza Motorsport draws for a light ground: 15 of its 45 new
makers' badges are plain black (Brabham, Alpine, Infiniti) and others have black lettering or rings with nothing
round them (Auto Union, Saleen, Ligier), which would not be seen. Those have their uncoloured pixels turned over,
black to white (for_dark_ground()); a badge with a light rim of its own (Chaparral, Peugeot) is left as it is.

Used by fh6_car.py (plan(): what the maker is; make(): its logo beside the thumbnail) and read back by
make_car_pack.py from pack.ini (maker_id, maker_name, maker_country, maker_logo)."""
import os
import re
import struct
import sys
import zipfile

FEATURE = 'maker names as text'   # the platform's Platform_Features row
LOGO = 'maker-logo.png'           # in the build's from-game folder
SHARE = 0.86                      # of FH2's logo picture a badge fills at most, each way (the game's own: 0.85)
DARK_EDGE = 0.65                  # of a badge's outline near black: more, and it is turned for a dark ground


def _zip(path):
    """A game's zip: an ordinary one, or Forza Motorsport's kind (fmzip)."""
    try:
        z = zipfile.ZipFile(path)
        if z.namelist():
            z.read(z.namelist()[0])
        return z
    except (zipfile.BadZipFile, NotImplementedError, OSError):
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)   # run with python -I, the script's folder isn't looked in
        import fmzip
        return fmzip.open_zip(path)


def _member(z, name):
    hit = next((n for n in z.namelist() if n.replace('\\', '/').split('/')[-1].lower() == name.lower()), None)
    return z.read(hit) if hit else None


def names_fm(data):
    """{maker Id: name} from Forza Motorsport's List_CarMake.str (fm_db.read_names()'s reading of that format: a
    0x98-byte head with the record count at 0x94, {u32 key, u32 offset} records, the texts in UTF-16, then the
    keys' names, IDS_DisplayName_<Id>)."""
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
    out = {}
    for k, o in keys:
        what, _, maker = text(rel + o).rpartition('_')
        if what == 'IDS_DisplayName' and maker.isdigit() and texts.get(k):
            out[int(maker)] = texts[k]
    return out


def names_fh6(data):
    """{maker Id: name} from FH6's List_CarMake.str (and FH5's): the names as null-ended UTF-8, in the order of its
    IDS_DisplayName_<Id> list, as fh6_car.fh6_names() reads Data_Car.str. Checked against Motorsport's table, read
    by key: the 65 makers both have agree but for Subaru's capitals."""
    ids = [int(m.group(1)) for m in re.finditer(rb'IDS_DisplayName_(\d+)', data)]
    first = data.find(b'IDS_')
    if not ids or first < 0:
        return {}

    def texty(t):
        try:
            s = t.decode('utf-8')
        except UnicodeDecodeError:
            return False
        return bool(s) and s.isprintable()
    toks = data[:first].split(b'\x00')
    best, start = (0, 0), 0
    for i, t in enumerate(toks + [b'\xff']):
        if texty(t):
            continue
        if i - start > best[1] - best[0]:
            best = (start, i)
        start = i + 1
    toks = toks[best[0]:best[1]]
    if len(toks) < len(ids):
        return {}
    return {i: toks[n].decode('utf-8', 'replace') for n, i in enumerate(ids)}


def game_names(content, kind):
    """{maker Id: name} of a game's English table; {} when it isn't there or doesn't read. kind: 'fm' for Forza
    Motorsport's Content folder, anything else for a Horizon game's."""
    try:
        if kind == 'fm':
            data = _member(_zip(os.path.join(content, 'media', 'base', 'StringTables', 'EN.zip')), 'List_CarMake.str')
            return names_fm(data) if data else {}
        data = _member(_zip(os.path.join(content, 'media', 'stripped', 'stringtables', 'EN.zip')), 'List_CarMake.str')
        return names_fh6(data) if data else {}
    except Exception:  # noqa: BLE001 (a table of another build: the maker is looked for in the next game)
        return {}


def game_db(content, kind):
    """A game's own database, read-only, or None: Forza Motorsport's decrypted copy (media\\base\\db\\
    gamedb.decrypted.sqlite, or the file FM_DB names), a Horizon game's gamedbRC.sqlite (FH5's decrypted copy)."""
    import sqlite3
    if kind == 'fm':
        paths = [os.environ.get('FM_DB') or os.path.join(content, 'media', 'base', 'db', 'gamedb.decrypted.sqlite')]
    else:
        paths = [os.path.join(content, 'media', 'stripped', n) for n in ('gamedbRC.sqlite', 'gamedbRC.decrypted.sqlite')]
        if kind == 'fh5' and os.environ.get('FH5_DB'):
            paths.insert(0, os.environ['FH5_DB'])
    for path in paths:
        if path and os.path.isfile(path):
            try:
                db = sqlite3.connect('file:' + path.replace(os.sep, '/') + '?mode=ro', uri=True)
                db.execute('SELECT ID FROM List_CarMake LIMIT 1').fetchone()
                return db
            except sqlite3.Error:
                continue
    return None


def game_code(content, kind, make_id):
    """A game's own code for the maker with an Id, or None when it hasn't the maker (or its database isn't read).
    The games agree on Ids and nearly on codes: Mercedes-AMG, 137, is AMG in Motorsport and MA in FH6, whose AMG
    is AMG Transport Dynamics, 86. So a maker is looked for in another game by its Id, and its files there by
    that game's code."""
    db = game_db(content, kind)
    row = db.execute('SELECT ManufacturerCode FROM List_CarMake WHERE ID = ?', (make_id,)).fetchone() if db else None
    return row[0].strip().upper() if row and row[0] else None


def _straight(image):
    """A premultiplied picture with straight alpha: each colour divided by its alpha. The Horizon games' logos are
    premultiplied, as FH2's are (their white ones' edges have colour = alpha); Motorsport's are straight. Here a
    badge is straight throughout, as a PNG is taken to be, and swatchbin.encode() premultiplies it for FH2."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA')).astype(np.float32)
    alpha = np.maximum(a[..., 3:], 1)
    a[..., :3] = np.where(a[..., 3:] > 0, (a[..., :3] * 255 / alpha).clip(0, 255), 0)
    return Image.fromarray((a + 0.5).clip(0, 255).astype(np.uint8), 'RGBA')


def game_logo(content, kind, code):
    """A game's largest picture of maker `code`'s badge (PIL, RGBA with straight alpha), or None. Forza Motorsport: the wide logo
    (media\\pcfamily\\ui\\textures\\data_bound\\manufacturer_logos_wide.zip, 400 x 100 BC7 in plain rows, as its
    thumbnails are), else the large one (140 x 140). A Horizon game: media\\stripped\\RC0.zip's L_Manu_Logo_<code>
    or Manu_Logo_<code> (220 x 184, FH2's own small size), whichever has the badge wider."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import io
    import swatchbin
    from PIL import Image
    try:
        if kind == 'fm':
            for name in ('manufacturer_logos_wide.zip', 'manufacturer_logos_large.zip'):
                path = os.path.join(content, 'media', 'pcfamily', 'ui', 'textures', 'data_bound', name)
                sw = _member(_zip(path), f'manu_logo_{code}.swatchbin') if os.path.isfile(path) else None
                if not sw:
                    continue
                hd = swatchbin.fh6_header(sw)
                size = -(-hd['w'] // 4) * -(-hd['h'] // 4) * 16
                if hd['fmt'] != 'bc7' or len(sw) < hd['doff'] + size:
                    continue
                image = Image.open(io.BytesIO(swatchbin._dds_bc7(hd['w'], hd['h'], sw[hd['doff']:hd['doff'] + size])))
                image.load()
                return image.convert('RGBA')
            return None
        path = os.path.join(content, 'media', 'stripped', 'RC0.zip')
        if not os.path.isfile(path):
            return None
        z, best = _zip(path), None
        for name in (f'L_Manu_Logo_{code}.swatchbin', f'Manu_Logo_{code}.swatchbin'):  # the badge is larger in either
            sw = _member(z, name)
            image = _straight(swatchbin.decode_fh6(sw)) if sw else None
            box = image.getchannel('A').getbbox() if image else None
            if box and (best is None or box[2] - box[0] > best[0]):
                best = (box[2] - box[0], image)
        return best[1] if best else None
    except Exception:  # noqa: BLE001 (a picture of another build: the maker goes without, see describe())
        return None


def for_dark_ground(image):
    """A badge drawn for a light ground, made to show on FH2's dark menus: (image, whether it was changed). When
    most of the badge's outline (DARK_EDGE of its solid pixels within three of a see-through one) is near black and
    without colour, every uncoloured pixel is turned over, black to white and white to black; coloured ones stay.
    So a plain black badge comes out white, as FH2's own one-colour logos are, and black lettering beside a red
    mark white beside the same red. A badge with a light rim of its own (Chaparral, Eagle, Chevron) is left: its
    outline is light but for one dark pixel outside the rim, which is why the outline is taken three deep. Of
    Motorsport's 45 new makers the share is 0.74 or more on those that need it and 0.54 or less on the rest."""
    from PIL import Image, ImageChops, ImageFilter, ImageStat
    im = image.convert('RGBA')
    r, g, b, a = im.split()
    shown = a.point(lambda v: 255 if v > 200 else 0)
    edge = ImageChops.subtract(shown, shown.filter(ImageFilter.MinFilter(7)))
    if not edge.getbbox():
        return im, False
    most, least = ImageChops.lighter(ImageChops.lighter(r, g), b), ImageChops.darker(ImageChops.darker(r, g), b)
    plain = ImageChops.subtract(most, least).point(lambda v: 255 if v <= 40 else 0)   # without colour
    dark = ImageChops.multiply(most.point(lambda v: 255 if v < 64 else 0), plain)
    if ImageStat.Stat(dark, edge).mean[0] / 255 <= DARK_EDGE:
        return im, False
    rgb = im.convert('RGB')
    out = Image.composite(ImageChops.invert(rgb), rgb, plain).convert('RGBA')
    out.putalpha(a)
    return out, True


def best_logo(games, make_id):
    """The picture of a maker's badge to make FH2's two logos from, out of `games` ((Content folder, kind) pairs),
    the maker by its Id in them (game_code()): (image or None, which game's kind, whether it was turned for a
    dark ground). A Horizon game's first, drawn for dark menus as FH2's are; else Forza Motorsport's, through
    for_dark_ground()."""
    for content, kind in sorted(games, key=lambda g: g[1] == 'fm'):
        code = game_code(content, kind, make_id)
        image = game_logo(content, kind, code) if code else None
        if image is not None:
            turned = False
            if kind == 'fm':
                image, turned = for_dark_ground(image)
            return image, kind, turned
    return None, None, False


def fit(image, w, h, share=SHARE):
    """`image`'s badge (what its alpha shows) on a see-through picture of w x h, as large as fits in `share` of it
    each way, in the middle: how FH2's own logos sit in theirs."""
    from PIL import Image
    im = image.convert('RGBA')
    box = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    if box:
        im = im.crop(box)
    scale = min(w * share / im.width, h * share / im.height)
    im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    canvas = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return canvas


def fh2_has(db2, code):
    """FH2's maker row Id for a code, or None."""
    r = db2.execute('SELECT ID FROM List_CarMake WHERE upper(ManufacturerCode) = ?', (code.strip().upper(),)).fetchone()
    return r[0] if r else None


def pick_id(db2, source_ids, want):
    """The Id a new maker's row takes in FH2: the source game's (`want`) when FH2 has no maker there, else the
    highest below 200 that neither FH2 nor the source game (`source_ids`) uses. Below 200 because that is where
    FH2's own are, and other people's packs' go a little over."""
    used = {r[0] for r in db2.execute('SELECT ID FROM List_CarMake')}
    if want not in used:
        return want
    taken = used | set(source_ids)
    return next(i for i in range(199, 0, -1) if i not in taken)


def describe(db2, source_db, source_make_id, names, games=()):
    """What a pack needs of a maker FH2 hasn't got, from the source game's database (`source_db`, its List_CarMake)
    and the games' names (`names`: {maker Id: name} dicts, the first that has it wins): {'code', 'id', 'name',
    'country', 'from_id'}, or None when the maker has no row or no name there. 'country' is the maker's CountryID
    when FH2 has that country (the first 24 are the same in every game), else None: the car keeps its base car's.
    'from_id' is the maker's Id in the later games. 'code' is what packs find the maker's row by, so it has to be
    the same whichever game a car of the maker comes from: a Horizon game's code for the Id (`games`: (Content
    folder, kind) pairs) before the source game's own, unless FH2 uses that code for another maker."""
    row = source_db.execute('SELECT ID, ManufacturerCode, CountryID FROM List_CarMake WHERE ID = ?',
                            (source_make_id,)).fetchone()
    if not row or not row[1]:
        return None
    name = next((n[row[0]].strip() for n in names if n.get(row[0]) and n[row[0]].strip()), None)
    if not name:
        return None
    country = row[2] if db2.execute('SELECT 1 FROM List_Country WHERE CountryID = ?', (row[2],)).fetchone() else None
    source_ids = [r[0] for r in source_db.execute('SELECT ID FROM List_CarMake')]
    code = row[1].strip().upper()
    for content, kind in sorted(games, key=lambda g: g[1] == 'fm'):
        theirs = game_code(content, kind, row[0])
        if theirs:
            code = theirs if fh2_has(db2, theirs) is None else code
            break
    return {'code': code, 'id': pick_id(db2, source_ids, row[0]), 'name': name, 'country': country, 'from_id': row[0]}


def main():
    """makers.py list <FH2 gamedbRC.slt> <a later game's database> [fm|fh6 <its Content folder>]: the makers FH2
    hasn't got, as a pack would add them."""
    import sqlite3
    if len(sys.argv) < 4 or sys.argv[1] != 'list':
        sys.exit(main.__doc__)

    def ro(path):
        return sqlite3.connect('file:' + path.replace('\\', '/') + '?mode=ro', uri=True)
    db2, src = ro(sys.argv[2]), ro(sys.argv[3])
    names = [game_names(sys.argv[5], sys.argv[4])] if len(sys.argv) > 5 else []
    n = 0
    for make_id, code in src.execute('SELECT ID, ManufacturerCode FROM List_CarMake ORDER BY ID').fetchall():
        if not code or fh2_has(db2, code) is not None:
            continue
        games = [(sys.argv[5], sys.argv[4])] if len(sys.argv) > 5 else []
        m = describe(db2, src, make_id, names, games)
        logo = best_logo(games, make_id)[0] if games else None
        print(f'{make_id:>4} {code:<5}', m or 'no name', 'logo ' + ('x'.join(map(str, logo.size)) if logo else 'none'))
        n += 1
    print(n, 'maker(s) FH2 hasn\'t got')


if __name__ == '__main__':
    main()
