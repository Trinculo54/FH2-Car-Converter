"""Converts a Forza Horizon 6 car into a car pack for FH2 (the FH2 Mod Platform's fh2-cars), from your own copies of
both games. The page (tools/converter_page.py, "Convert FH6 Cars.cmd") drives this; so can the command line:

    python tools/fh6_car.py import <FH6 car> [make's options] [--install no] [--replace yes] [--anyway yes]
                                    [--synthwrapper update]   (the DLL setting's newer SynthWrapper over the installed)
                                                      all in one: make, check and install it, with FH6's engine sound
                                                      when its files are decrypted (see "Import" below)
    python tools/fh6_car.py setup                     the folders it works with (converter.ini), and what's missing
    python tools/fh6_car.py list [<text>]             FH6's cars, and whether FH2 has each already
    python tools/fh6_car.py bases <FH6 car>           the FH2 cars that would make the best base for it, best first
    python tools/fh6_car.py plan <FH6 car> [--base <FH2 car>] [--id N]   what goes where, what's left as the base car's
    python tools/fh6_car.py audio <FH6 car> [--synth 0.7.4]   its engine sound: which FH6 files to decrypt or decode first
    python tools/fh6_car.py make <FH6 car> [--base <FH2 car>] [--media <name>] [--name ..] [--short ..] [--price N]
                                    [--sound <FH2 car>]   (whose engine sound it has until FH6's own is made)
                                    [--data <FH2 car>]    (whose engine, drivetrain, suspension rows it gets)
                                    [--pack <folder>]     (its folder in fh2-cars; else from its name)
                                    [--id N]              (the car Id its pack.ini asks for, 3000 to 8999; see below)
                                    [--carbin fh6]        (an experiment: drawn by the FH6 car's own carbin)
                                    [--skeleton fh6]      (with --carbin fh6, an experiment: FH6's own bones and
                                                           part clips, not the base car's moved to FH6's pivots)
                                    [--carbon yes]        (a mod car: bare carbon fibre as its second colour)
                                    [--suspension yes]    (its own suspension model, fixed to the body, where
                                                           the base car draws none; an open-wheel car gets it
                                                           without asking)
                                    [--game fh5]          (a Forza Horizon 5 car: FH5's files, from FH5's Content
                                                           folder (setup --fh5), on the FH5 material map; a car
                                                           FH6 hasn't got too, with FH5's decrypted database
                                                           there; list, bases, plan, audio and import take it too.
                                                           See "FH5 cars" below)
                                    [--game fm]           (a Forza Motorsport (2023) car, from Motorsport's
                                                           Content folder (setup --fm); a car FH6 hasn't got too,
                                                           with Motorsport's decrypted database there; list,
                                                           bases, plan, audio and import take it too. See "Forza
                                                           Motorsport cars" below)
                                    [--source <zip or folder>]   (an FH6 mod car: its files in place of the game's
                                                           zip of the car it replaces. The mod as downloaded (a zip
                                                           or folder with cars\\<car>.zip in it, and its sound's
                                                           audio\\modularcars XMLs), the car's zip, or its unpacked
                                                           folder. The car needn't be named: it's the one the mod
                                                           replaces. It's drawn as the mod's own carbin says
                                                           (--carbin base: as the base car's); bases, plan, audio
                                                           and import take it too. See "Mod cars" below)
                                    [--db <sqlite file>]  (a mod car's own copy of FH6's database, where it comes
                                                           with one: read in place of the game's, and the car made
                                                           as the rows it changes say it's meant to be seen, on
                                                           that car body and at that ride height: mod_look())
                                    [--year N] [--thumbnail <picture>]   (with --name and --short: a mod car's own
                                                           year and Autoshow picture; FH6 has the replaced car's)
                                    [--group "<FH2 car group>"]   (the group the Autoshow files it under and whose
                                                           championships it enters, by name: "JDM Icons". Without
                                                           it, worked out from its group in its own game and
                                                           FH2's cars most like it: fh2_bucket.py)
                                    [--motor-redline N]   (an electric car: its motor revs to N, past FH6's at
                                                           constant power; the Tesla's is 16000)
                                    [--synth 0.7.4]       (its engine sound as SynthWrapper 0.7.4 plays it, without
                                                           FH6's turbo, blow-off valve, gearbox, cabin and gear
                                                           lever sounds: those need SynthWrapper 0.8.0 or later
                                                           and are made when this isn't given)
                                                      builds the pack (in the work folder; nothing else is written)
    python tools/fh6_car.py plate <build folder> <text>   a build's number plate given another text, and its pack
                                                      made and checked again: nothing is converted again
                                                      (make and import take --plate <text> for one car's plate)
    python tools/fh6_car.py install <built pack folder> [<Azimuth folder>] [--anyway yes] [--replace yes]
                                    [--synthwrapper update]   copies it into <Azimuth>\\fh2-cars
                                                (refused when the check finds a problem, unless --anyway yes; and
                                                when it takes from a save what the copy it replaces gave, unless
                                                --replace yes); with Extra Options there and --eo yes, as its
                                                mod too (see eo)
    python tools/fh6_car.py eo [<pack folder>...] [--azimuth <Azimuth folder>]
                                    the installed packs (all, or those named) as Extra Options mods, in
                                    <Azimuth>\\mods\\Forza Horizon 2 (see Extra Options below)

A car is named by its FH6 media name (FOR_MustangGTD_25), its FH6 car Id (4270), or words of its name (2025 Mustang
GTD): when several cars match, they're listed.

Import (import_car()): make, then install, in one command. Before the build: the game must be closed (the install
needs it), and it says which engine sound the car will have: FH6's through SynthWrapper when FH6's files for it are
decrypted and SynthWrapper (0.7.0 or later) is installed or its DLL is set, else a stock FH2 one. After the build it
installs only a car with nothing failed and no problem the check finds (--anyway yes installs it all the same), and
install() refuses to replace an installed copy when a save would lose by it: a car the new copy hasn't, a car Id that
changes, or an upgrade the installed copy has and the new one hasn't (a save holds a car's Id and the Ids of the
upgrades fitted to it). Fit the car's stock parts in the game first, then import again with --replace yes. A rebuild
of an installed car keeps its media name, car Id and pack folder.

Extra Options: with it loaded (its winmm.dll, in mods or next to azimuth.exe) the platform can't mount its layer, so it doesn't read
fh2-cars, and the cars are missing. Extra Options loads mods of its own (mods\\Forza Horizon 2\\<mod>: database
rows as JSON, string entries, media files), so install() also writes each pack as one there (eo_mod.py): its SQL run
on a copy of the stock database as the platform runs it and the rows that differ written as JSON, its cars' names
given Data_Car.str keys, its zip with its carbin's part Ids set for the car's Id, its thumbnails, and with
SynthWrapper the engine sound's name and bank (install() with --eo yes, for now: the platform may load packs
under Extra Options itself). Each car keeps the Id the platform gave it on that install. The
export is checked before it's kept: its rows applied by Extra Options' rules give the pack's database. fh2-cars keeps
the pack, for SynthWrapper and for starts without Extra Options. `eo` writes them for packs installed before.

How a car is made (the Mustang GTD pack, packs/mustang-gtd, is the same thing done by hand, with more fixes of its own):
- The base: a stock FH2 car the new one is a copy of (make_car_pack.py). Its carbin, skeleton, upgrades and sound
  stay; its models are replaced by the FH6 car's. bases() ranks FH2's cars by geometry: FH2's own copy of the car
  first, then by how far the points the base car still decides are from the FH6 car's (the steering wheel its
  driver's hands hold, the seat, the gauge needles', hinges' and wipers' pivots, the lamps, the collision hull).
- Parts (plan()): each FH6 model takes the place of the base car's model of the same name (FH6 and FH2 name them
  alike: scene/Exterior/Hood/hood_a), the brakes, control arms and wheel by their corner. A showroom LOD (__SLOD)
  has a place of its own: the base car's when it has one, else one made for it on the part its model is made on
  (slod_models), which the FH6 car's own carbin draws; with the base car's carbin, which has no entry for it, it
  goes into its model (plan_parts()). An FH6 model the base has no place for is merged into
  the one most like it in the same folder (a grille into its bumper, the mirror heads into the mirror bases, the
  steering wheel into the dash, the pedals into the floor). The base car's models the FH6 car has nothing for are
  hidden (fog lamps it hasn't got, badges); the undercarriage, the race parts (upgrades), the wheels, brakes and the
  skeleton are kept. Skipped: liveries, plates, suspension, proxy and race models. An open-wheel car's suspension
  model (Data_Car.IsOpenWheel; any car's with --suspension yes) is not skipped where the base car draws none: it is
  merged into the body, every mesh fixed to it (fh6_model.py --fixed), so its arms show but don't move.
- Each model is converted by fh6_model.py (formats, materials through the material map, lamps, glass, skinning).
  The rules here are the GTD's that hold for any car: painted metal FH6 has black is black paint; labels on the body
  are aluminium letters, in the cabin not drawn; the cabin's plastic, leather and gunmetal are FH2's interior ones;
  each window keeps the base car's own glass; the interior LOD keeps the base car's material, its maps made the FH6
  car's; grilles are FH2's see-through ones at FH6's tiling; rotors are FH2's (carbon ceramic or steel) unwrapped
  round the disc; calipers are moved to where FH6 has them by their rotors; the wheel has FH2's wheel paint.
- AO maps: a base AO map read only by converted parts becomes the FH6 car's map of the same name, else the one map
  FH6's models for those parts read, levelled to FH2's (an older car's map, FH2's own kind, as it is); a converted part whose map isn't replaced takes the base car's
  own AO layout where it is the base part's shape (the same car in both games), else reads its map at a white place
  (no wrong shading, but none at all either).
- Locators: the exhaust ones (backfire flames) are FH6's; paddle shifters are added when FH6's drivetrain shifts
  with paddles.
- Data (make_car_pack.py --fh6): FH6's stock physics (fh6specs.py), its name, year, price and thumbnail.
- Engine sound (audio_plan()): FH6's granular sets for the car (media\\audio\\modularcars\\<car>-Engine.xml, per
  upgrade level), converted for SynthWrapper (an engine sound mod) with its one-shots (gear crack, limiter,
  backfire, throttle body). FH6 keeps the sets in encrypted (Method 22) zips and the one-shots in FMOD banks, so
  they have to be decrypted and decoded first, with tools of your own; audio() lists them. Without them the car
  keeps its base car's sound. The sound has what SynthWrapper plays from 0.8.0 as well: the turbo's set and blow-off
  valve (at the levels FH6 has a turbo for), the superchargers' sets by level too (one fitted as an upgrade as
  well as the car's own; a centrifugal one as a channel of its own with its blow-off valve), the gearbox's sets per
  level, the cabin's sets and reverse tone of an electric car, and the gear lever. An older
  SynthWrapper refuses that manifest and the car plays its stock sound: --synth 0.7.4 makes the sound without those
  parts, and a car whose files for them aren't decrypted yet is made without them too (the log says so).

Mod cars (--source, use_source()): an FH6 mod car takes the place of one of FH6's cars: a zip under that car's name,
its carbin too, and often a sound of its own (audio\\modularcars\\<car>-Engine.xml naming other sets of FH6's). FH6's
database still has the replaced car's rows, so the mod has that car's name, year, price, picture and mechanical data
there, and here unless it's given its own (--name, --short, --year, --price, --thumbnail, --data).
- Its models can be in the format of the games before FH6 (Mesh 1.9, Modl 1.2, VerB 1.0: fh6_model.mesh_17()), which
  FH6 reads; an E38 mod had half of its models so, the rest FH6's own.
- The base car is chosen by geometry alone: FH2's copy of the replaced car comes first only when the mod keeps that
  car's skeleton and locators (many are new meshes on them), and the base car's own kits don't come with it.
- It's drawn by its own carbin (as --carbin fh6): its parts, extra models and kits are the mod's, not the base car's.
- Its media name is from the name it's given (mod_media()); its work folder is <FH6 car>--<the mod's name>; pack.ini
  gets source = <the mod's name>, and an installed pack is the same car only when its source and name are the same.

FH5 cars (--game fh5, use_game()): FH5's car files are FH6's formats or older ones the converter reads (a mod car's),
in the same places, so an FH5 car is made as an FH6 one with FH5's Content folder in FH6's place and the FH5 material
map. A car both games have takes FH6's name, year, price, mechanical rows and engine sound; its picture is FH5's.
A car FH6 hasn't got (398 of FH5's 933) needs FH5's own database, which the game keeps encrypted: with a decrypted
copy at media\\stripped\\gamedbRC.decrypted.sqlite in FH5's Content folder (or the file FH5_DB names), its rows are
put beside FH6's (fh5_db.py) and the car has FH5's name, year, price and mechanical rows, and an FH2 engine's sound.
Its carbin's paint values are FH2's zone bits, read as FH6's groups
(carbin.as_fh6()). Its badges are made by fh5_badges.py. docs/forza-horizon-5.md lists what isn't converted yet.

Forza Motorsport cars (--game fm, use_game() and use_fm()): Motorsport (2023) keeps its cars in other places than FH6
and packs its zips a way Python's zipfile doesn't read, so the car's zip is written again as a plain one in the work
folder and the car is built from that as a mod car is (its own carbin, colours, lights and collision hull), with FH6's
material and texture libraries (Motorsport's texture library for a picture FH6 hasn't got) and FH6's name, year,
price, picture, mechanical rows and engine sound of the same car: only the cars both games have. Its work folder is
<car>--fm, its pack <its name>-fm with source = fm. docs/forza-motorsport.md says what is and isn't converted.

What it doesn't do yet (the report says so for each car): a dash display page of the car's own (the base car's is
used); skinned or animated parts other than the exhaust; FH6 cars whose layout the base car doesn't have (doors,
convertible tops, wings that move); per-car material fixes like the GTD's honeycomb grilles and badge.

The media name: a copy keeps its base car's name length (make_car_pack.py rewrites names in place), so the new
car's name is FH6's fitted to that length (FOR_MustangGTD_25 on a FOR_MustangGT_15 base is FOR_MustangGTD25).

The car Id (car_id()): pack.ini's id = N, which the platform gives the car on any install where N is free, so a save
shows the same cars on each. It's --id's; else the one a pack.ini of this car (by media name) has already, so a
rebuild keeps it: its newest build's, else its pack's in the Azimuth folder; else the Id the Azimuth folder's platform
gave it (fh2-mods\\platform-car-ids.txt), so that folder's saves keep matching. Else none: the platform gives it the
lowest free one, which can differ between installs. plan says which, and warns of an Id another car has there.
"""
import collections
import configparser
import datetime
import difflib
import glob
import json
import os
import re
import shutil
import sqlite3
import struct
import subprocess
import threading
import sys
import unicodedata
import uuid
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = os.path.join(ROOT, 'converter.ini')
MAPS_FH6 = os.path.join(ROOT, 'maps', 'FH6-to-FH2-material-map.csv')  # FH5-to-FH2-material-map.csv beside it
sys.path.insert(0, HERE)

LEVELS = ['Stock', 'Street', 'Sport', 'Race']
SETTINGS = [
    ('fh2', 'FH2 game files', "the folder with FH2's media\\cars (the game folder, or a copy of its files)"),
    ('fh6', 'FH6 Content folder', "FH6's install, its Content folder (with media\\cars)"),
    ('fh5', 'FH5 Content folder', "FH5's install, its Content folder: to convert FH5's cars (may be empty)"),
    ('fm', 'Forza Motorsport Content folder', "Forza Motorsport (2023)'s install, its Content folder: to convert its "
                                              "cars (may be empty)"),
    ('map', 'Material map', 'FH6-to-FH2-material-map.csv (which FH2 material stands in for each FH6 one; may be '
                            'empty: the one in maps\\)'),
    ('map5', 'FH5 material map', "FH5-to-FH2-material-map.csv, for an FH5 car (may be empty: the one beside the FH6 map)"),
    ('work', 'Work folder', 'where the converter puts what it makes (the FH6 car unpacked, builds, backups)'),
    ('azimuth', 'Azimuth folder', 'the Azimuth install to put packs in (its fh2-cars folder)'),
    ('audio', 'FH6 audio folder', "FH6's engine sound files once decrypted and decoded (audio() says which)"),
    ('synthwrapper', 'SynthWrapper.dll', 'the engine sound mod, to install with a pack that has an engine sound'),
    ('vgmstream', 'vgmstream-cli.exe', "vgmstream's command-line decoder, your own copy: for a Forza Motorsport car's own "
                                       "engine sound (may be empty: the FH2 engine sound most like it)"),
    ('fmkey', 'Forza Motorsport sound key', "a file of your own holding the FMOD key Forza Motorsport's sound banks are "
                                            "encrypted with (as vgmstream's .fsbkey files): for a Motorsport car's own "
                                            "engine sound (may be empty)"),
    ('fmgrit', 'Forza Motorsport sound grit', "0 (off, or empty) to 1: how much of a Motorsport car's engine recordings is "
                                              "soft-clipped, for the edge that game's own saturator gives them. By ear: "
                                              "try 0.15 to 0.3"),
    ('author', 'Author', 'your name, for pack.ini'),
    ('plate', 'Number plate', "what a car's number plate reads: up to 8 of A-Z, 0-9, . : ; , ( ), and on "
                              "an FH6 plate - and its few hiragana; a space leaves a gap (empty: HORIZON)"),
]


# ---------------------------------------------------------------------------------------------------------- settings

def load_config():
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(CONFIG, encoding='utf-8')
    cfg = dict(cp['converter']) if cp.has_section('converter') else {}
    cfg.setdefault('work', os.path.join(ROOT, 'work'))
    cfg.setdefault('audio', os.path.join(cfg['work'], 'fh6-audio'))
    cfg.setdefault('author', '')
    for k, _, _ in SETTINGS:
        cfg.setdefault(k, '')
    if not cfg['map']:  # the maps that come with the tools (maps\), made by tools/material_map_all.py and _fh5.py
        cfg['map'] = MAPS_FH6
    return cfg


def save_config(cfg):
    cp = configparser.ConfigParser(interpolation=None)
    cp['converter'] = {k: cfg.get(k, '') for k, _, _ in SETTINGS}
    if os.path.normcase(os.path.abspath(cp['converter']['map'] or MAPS_FH6)) == os.path.normcase(MAPS_FH6):
        cp['converter']['map'] = ''  # the tools' own map stays unnamed, so it follows the folder
    with open(CONFIG, 'w', encoding='utf-8', newline='\n') as f:
        f.write('; The FH6 car converter\'s folders (tools/fh6_car.py, the page). Yours only: not committed.\n')
        cp.write(f)


def problems(cfg):
    """What's missing in the settings, as {key: text}."""
    out = {}
    if not os.path.isfile(os.path.join(cfg['fh2'], 'media', 'cars', '_library', 'Materials.zip')):
        out['fh2'] = 'no media\\cars\\_library\\Materials.zip there'
    if not os.path.isfile(os.path.join(data6(cfg), 'media', 'stripped', 'gamedbRC.sqlite')):
        out['fh6'] = 'no media\\stripped\\gamedbRC.sqlite there'
    if not os.path.isfile(cfg['map']):
        out['map'] = 'not found'
    if not cfg['azimuth'] or not os.path.isdir(os.path.join(cfg['azimuth'], 'fh2-mods')):
        out['azimuth'] = 'no fh2-mods folder there (only needed to install)'
    if cfg['synthwrapper'] and not os.path.isfile(cfg['synthwrapper']):
        out['synthwrapper'] = 'not found (only needed for engine sounds)'
    if cfg['vgmstream'] and not os.path.isfile(cfg['vgmstream']):
        out['vgmstream'] = 'not found (only needed for a Forza Motorsport car\'s own engine sound)'
    if cfg['fmkey'] and not os.path.isfile(cfg['fmkey']):
        out['fmkey'] = 'not found (only needed for a Forza Motorsport car\'s own engine sound)'
    try:
        if cfg['fmgrit'].strip() and not 0.0 <= float(cfg['fmgrit']) <= 1.0:
            raise ValueError
    except ValueError:
        out['fmgrit'] = 'a number from 0 (off) to 1'
    for module, pip in (('numpy', 'numpy'), ('PIL', 'pillow'), ('scipy', 'scipy')):
        try:
            __import__(module)
        except ImportError:
            out['work'] = f'Python has no {module}: pip install {pip}'
    return out


def need(cfg, *keys):
    bad = {k: v for k, v in problems(cfg).items() if k in keys}
    if bad:
        raise SystemExit('Settings (converter.ini, or the page\'s Settings): ' +
                         '; '.join(f'{k} = {cfg[k] or "(not set)"}: {v}' for k, v in bad.items()))


def norm(p):
    return p.replace('\\', '/')


def own_key(path):
    """A carbin's model path (game:\\media\\cars\\<car>\\scene\\...modelbin) as the model's path in the car's
    zip: scene/..., lower case, without .modelbin."""
    rel = 'scene' + norm(path).lower().split('/scene', 1)[1]
    return rel[:-9] if rel.endswith('.modelbin') else rel


def zip_path(z, name):
    """The zip's entry whose file name is `name` (any folder, any case)."""
    return next((n for n in z.namelist() if norm(n).split('/')[-1].lower() == name.lower()), None)


# ------------------------------------------------------------------------------------------------------- the games

def data6(cfg):
    """FH6's Content folder. For an FH5 car (--game fh5, use_game()) cfg['fh6'] is FH5's, where the car's zip and
    the libraries its files name are read; what such a car still has from FH6 is read here: the database, the
    names, the thumbnail and the engine sound."""
    return cfg.get('fh6_data') or cfg['fh6']


def fh6_db(cfg):
    import fh6specs
    return fh6specs.open_db(data6(cfg))


def read_carbin6(data):
    """The source car's carbin as carbin.read() reads FH6's. An FH5 car's is put in FH6's form first
    (carbin.as_fh6(): its paint values, FH2's zone bits, as the hashes of FH6's group names), so what reads FH6's
    paint lists, parts and kits reads FH5's; carbin.to_fh2() of it is carbin.fh5_to_fh2() of the file."""
    import carbin
    return carbin.as_fh6(carbin.read(data))


def fh2_db(cfg):
    import make_car_pack
    return make_car_pack.stock_db(cfg['fh2'])


def fh6_names(cfg):
    """{FH6 car Id: (display name, short name)} from FH6's English string table: its Data_Car.str holds the
    display names, then the short names, as null-ended UTF-8, in the order of its IDS_DisplayName_<Id> list."""
    with zipfile.ZipFile(os.path.join(data6(cfg), 'media', 'stripped', 'stringtables', 'EN.zip')) as z:
        d = z.read('Data_Car.str')
    ids = [(m.group(1), int(m.group(2))) for m in re.finditer(rb'IDS_(DisplayName|ModelShort)_(\d+)', d)]
    disp = [i for k, i in ids if k == b'DisplayName']
    first = d.find(b'IDS_DisplayName_')

    def texty(t):
        try:
            s = t.decode('utf-8')
        except UnicodeDecodeError:
            return False
        return bool(s) and s.isprintable()
    # the names: the longest run of null-ended text before the IDS list (records of binary sit round it)
    toks = d[:first].split(b'\x00')
    best = cur = (0, 0)
    start = 0
    for i, t in enumerate(toks + [b'\xff']):
        if texty(t):
            continue
        if i - start > best[1] - best[0]:
            best = (start, i)
        start = i + 1
    toks = toks[best[0]:best[1]]
    if len(toks) < 2 * len(disp):
        return fm_names(cfg)
    return {**fm_names(cfg), **{cid: (toks[i].decode('utf-8', 'replace'),
                                      toks[len(disp) + i].decode('utf-8', 'replace')) for i, cid in enumerate(disp)}}


def fm_names(cfg):
    """{car Id: (display name, short name)} of the Forza Motorsport cars FH6 has no name for, from the database
    fm_db.py makes for --game fm (its FM_Bridge_Names table, Motorsport's own English names); {} with any other
    database."""
    try:
        rows = fh6_db(cfg).execute('SELECT Id, DisplayName, ModelShort FROM FM_Bridge_Names')
        return {r[0]: (r[1], r[2]) for r in rows if r[1] and r[2]}
    except sqlite3.Error:
        return {}


def fm_only(cfg, car_id):
    """Whether car `car_id` is one Forza Motorsport has and FH6 hasn't: its rows are Motorsport's, put in FH6's terms
    by fm_db.py (its FM_Bridge_Cars table)."""
    try:
        return bool(fh6_db(cfg).execute('SELECT 1 FROM FM_Bridge_Cars WHERE Id = ?', (car_id,)).fetchone())
    except sqlite3.Error:
        return False


def fm_thumbnail(cfg, car_id, out):
    """Forza Motorsport's own picture of car `car_id`, written as a PNG at `out`: the path, or None when the game has
    none or it doesn't read. It is media\\pcfamily\\ui\\textures\\thumbnails.zip's thumbnail_<Id>_big.swatchbin, 960 x
    540 BC7 with a see-through background, its blocks in plain rows (not FH6's tiled order, so not
    swatchbin.fh6_thumbnail()'s way)."""
    import io
    import fmzip
    import swatchbin
    from PIL import Image
    try:
        z = fmzip.open_zip(os.path.join(cfg['fm'], 'media', 'pcfamily', 'ui', 'textures', 'thumbnails.zip'))
        want = f'thumbnail_{car_id}_big.swatchbin'
        sw = z.read(next(n for n in z.namelist() if norm(n).split('/')[-1].lower() == want))
        hd = swatchbin.fh6_header(sw)
        size = -(-hd['w'] // 4) * -(-hd['h'] // 4) * 16
        if hd['fmt'] != 'bc7' or len(sw) < hd['doff'] + size:
            return None
        image = Image.open(io.BytesIO(swatchbin._dds_bc7(hd['w'], hd['h'], sw[hd['doff']:hd['doff'] + size])))
        image.load()
        os.makedirs(os.path.dirname(out), exist_ok=True)
        image.convert('RGBA').save(out)
        return out
    except (OSError, ValueError, KeyError, StopIteration, struct.error):
        return None


def fh5_thumbnail(cfg, car_id, out):
    """FH5's own picture of car `car_id` (--game fh5: cfg['fh6'] is FH5's Content folder), written as a PNG at `out`:
    the path, or None when the game has none or it doesn't read. FH5 keeps it where FH6 keeps its own and in the
    same form (media\\Stripped\\RC<n>HiRes.zip's thumbnail_<Id>_big.swatchbin, 1340 x 752), so it is
    swatchbin.fh6_thumbnail()'s to read; 397 of the 398 cars FH6 hasn't got have one."""
    import swatchbin
    try:
        image = swatchbin.fh6_thumbnail(cfg['fh6'], car_id)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        image.save(out)
        return out
    except (OSError, ValueError, KeyError, StopIteration, struct.error):
        return None


def body_of(db, car):
    r = db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 1', (car,)).fetchone()
    if not r:
        return {}
    cur = db.execute('SELECT * FROM Data_CarBody WHERE Id = ?', (r[0],))
    row = cur.fetchone()
    return dict(zip([c[0] for c in cur.description], row)) if row else {}


def car_rows(db):
    cur = db.execute('SELECT Id, MediaName, Year, MakeID, EnginePlacementID, DriveTypeID, CarTypeID, BaseCost, '
                     'CurbWeight FROM Data_Car')
    names = [c[0] for c in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def fh2_media(cfg):
    """{lower-case media name: media name} of FH2's car zips."""
    return {os.path.basename(p)[:-4].lower(): os.path.basename(p)[:-4]
            for p in glob.glob(os.path.join(cfg['fh2'], 'media', 'cars', '*.zip'))}


def game_zips(cfg):
    """The folder the source game's car zips are in: FH6's (FH5's for --game fh5, use_game()), or Forza Motorsport's
    (--game fm), which keeps them in media\\pcfamily\\cars."""
    if cfg.get('game') == 'fm':
        return os.path.join(cfg['fm'], 'media', 'pcfamily', 'cars')
    return os.path.join(cfg['fh6'], 'media', 'cars')


def is_mod(cfg):
    """Whether the build's source is a mod car (--source). A Forza Motorsport car (--game fm, use_fm()) is built from a
    zip of its own too (cfg['source']: the game's, written again as a plain zip), but it's the game's car: its pack
    and pack.ini say fm, not mod."""
    return bool(cfg.get('source')) and not cfg.get('source_game')


def fh6_cars(cfg):
    """FH6's cars: [{id, media, year, make, name, short, price, in_fh2}], by make and name. For another game's cars
    (--game fh5, --game fm): FH6's cars that game has a zip of."""
    db = fh6_db(cfg)
    names = fh6_names(cfg)
    makes = {r[0]: r[1] for r in db.execute('SELECT ID, IconPathBase FROM List_CarMake')}
    have = fh2_media(cfg)
    zips = {os.path.basename(p)[:-4].lower() for p in glob.glob(os.path.join(glob.escape(game_zips(cfg)), '*.zip'))}
    out = []
    for r in car_rows(db):
        if not r['MediaName'] or r['MediaName'].lower() not in zips:
            continue
        name, short = names.get(r['Id'], (r['MediaName'], r['MediaName']))
        # the make as its short name has it (Alfa Romeo Giulia), else the icon's name split (AlfaRomeo)
        make = short[:-len(name)].strip() if short.endswith(' ' + name) else \
            re.sub(r'(?<=[a-z])(?=[A-Z][a-z])', ' ', makes.get(r['MakeID'], '') or '')
        out.append({'id': r['Id'], 'media': r['MediaName'], 'year': r['Year'], 'make': make,
                    'name': name, 'short': short, 'price': r['BaseCost'], 'in_fh2': r['MediaName'].lower() in have})
    return sorted(out, key=lambda c: (c['make'].lower(), c['name'].lower(), c['year'] or 0))


def fold(text):
    """Lower case without accents (Huracán: huracan), for matching names."""
    return unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode().lower()


def find_car(cfg, which):
    """An FH6 car by its media name or Id, else by words of its name (2025 Mustang GTD): each word in its year, make,
    name or media name. A name given whole picks its car over longer ones it's part of (Mustang GT, not Mustang GTD).
    Exits when none or several match, listing them."""
    cars = fh6_cars(cfg)
    for c in cars:
        if str(c['id']) == str(which) or c['media'].lower() == str(which).lower():
            return c
    words = fold(which).split()
    hits = [c for c in cars if words and all(w in fold(f"{c['year']} {c['make']} {c['name']} {c['short']} {c['media']}")
                                             for w in words)]
    whole = [c for c in hits if ' '.join(words) in
             {' '.join(fold(x).split()) for x in (c['name'], c['short'], short_with_year(c['short'], c['year']),
                                                    f"{c['year']} {c['short']}", f"{c['year']} {c['name']}")}]
    hits = whole if len(whole) == 1 else hits
    if len(hits) == 1:
        return hits[0]
    if hits:
        raise SystemExit(f'{which}: {len(hits)} FH6 cars match; name one by its media name or Id:\n' +
                         '\n'.join(f"  {c['id']:>5} {c['media']:28} {c['year']} {c['make']} {c['name']}" for c in hits[:30]) +
                         (f'\n  and {len(hits) - 30} more' if len(hits) > 30 else ''))
    if cfg.get('game') == 'fh5':
        zp = os.path.join(cfg['fh6'], 'media', 'cars', str(which) + '.zip')
        raise SystemExit(f'{which}: ' + ('FH5 has it, but FH6 hasn\'t, and FH5\'s own database isn\'t there to make '
                                         'it from: put the decrypted database at '
                                         'media\\stripped\\gamedbRC.decrypted.sqlite in FH5\'s Content folder (or '
                                         'name the file in FH5_DB). Without it only the cars both games have can be '
                                         'made' if os.path.isfile(zp) else 'no such Forza Horizon 5 car') +
                         ' (python tools/fh6_car.py list --game fh5 shows them)')
    if cfg.get('game') == 'fm':
        zp = os.path.join(game_zips(cfg), str(which) + '.zip')
        raise SystemExit(f'{which}: ' + ('Forza Motorsport has it, but FH6 hasn\'t, and Motorsport\'s own database '
                                         'isn\'t there to make it from: put the decrypted database at '
                                         'media\\base\\db\\gamedb.decrypted.sqlite in Motorsport\'s Content folder (or '
                                         'name the file in FM_DB). Without it only the cars both games have can be '
                                         'made' if os.path.isfile(zp)
                                         else 'no such Forza Motorsport car') +
                         ' (python tools/fh6_car.py list --game fm shows them)')
    raise SystemExit(f'{which}: no such FH6 car (python tools/fh6_car.py list shows them)')


# ----------------------------------------------------------------------------------------------- part names, keys

SIDE = re.compile(r'(lf|lr|rf|rr)$')


# shortcut: by folder only; FH6's '65 Cooper S hangs its control arms from exterior/chassis (still made as body
# parts there), go by the carbin's corner bone if a car built from it shows them out of place
CORNER_FOLDERS = ('brakes', 'wheels', 'controlarm', 'undercarriage')


def zone(path):
    """exterior, interior, library (brakes, wheels, control arms) or other. FH6 keeps a platform's shared parts
    under _library/Scene/<platform>/Scene/exterior/..., so the last exterior or interior folder decides; FH2 cars
    keep their brakes in _library/Scene/Brakes or in Brakes. A brake, wheel or control arm folder below exterior is
    library too: the carbin hangs those on their corner's bone as it does _library's (every one in both games: 64
    FH6 brakes, 80 wheels, 20 control arms; 12 stock FH2 cars'). Made as body parts, the '86 TRMNL RX-7's front
    control arms stood outside its wheels (its rear ones, made on the base car's, stood right)."""
    low = '/' + norm(path).lower()
    i = max(low.rfind('/exterior/'), low.rfind('/interior/'))
    if i >= 0:
        if low.startswith('/interior/', i):
            return 'interior'
        return 'library' if low[i + 10:].split('/', 1)[0] in CORNER_FOLDERS else 'exterior'
    if '/_library/' in low or any(f'/{w}/' in low for w in ('brakes', 'wheels', 'undercarriage')):
        return 'library'
    return 'other'


# FH6's and FH2's other versions of a part: body kits (bumperF_b ...) and upgrade kits (bumperF_rally, ...)
VARIANT = re.compile(r'_(?:[b-z]|rally|offroad|drift|wide|widebody|street|sport)\d*(__slod)?$')
SIDE_NAME = re.compile(r'_[lr](__slod)?$')  # VARIANT's _l and _r, which a prop's models have for left and right


# FH6's Scene/_library/Scene/<platform>/Scene/... is written without the inner Scene (as FH2's '69 Chargers have
# theirs): the Camaro ZL1 1LE's longest carbin path came to 128 characters with it, FH2's longest is 126
LIB_SCENE = re.compile(r'(?i)^(scene/_library/scene/[^/]+)/scene/')
# The longest model path a stock FH2 car's carbin has (fh2_contract.py: longer is untried), and what a path has
# beside the media name and the model's path from scene/ on: game:\media\cars\, the \ after the name, .modelbin
PATH_MAX, PATH_FIXED = 126, 27
LIB_PLATFORM = re.compile(r'(?i)^(scene/_library/scene/)([^/]+)/scene/')


def lib_short(s6):
    """Short names for the library platform folders an FH6 car's carbin (read_carbin6()) draws models from: {folder,
    lower case: p1, p2... in the folders' order}. A platform's name is the long part of a long path
    (Scene/_library/Scene/for_88_mustangrtrfd_alt_001/...: 27 characters, where FH2's shortest media name is 9), and
    in a pack it is only a folder of the car's own, which the pack's carbin names."""
    import carbin
    keys = ('scene' + norm(m['path']).lower().split('/scene', 1)[-1] for _, _, m in carbin.all_models(s6))
    names = sorted({m.group(2) for m in map(LIB_PLATFORM.match, keys) if m})
    return {n: f'p{i + 1}' for i, n in enumerate(names)}


def own_rel(src, short=None):
    """An FH6 model's path (scene/...) as a car drawn by its own carbin has it in its pack: FH6's inner Scene of a
    library platform left out (LIB_SCENE), and the platform's folder by its short name where `short` (lib_short())
    has one."""
    m = LIB_PLATFORM.match(norm(src))
    if m and short and m.group(2).lower() in short:
        return m.group(1) + short[m.group(2).lower()] + '/' + norm(src)[m.end():]
    return LIB_SCENE.sub(r'\1/', norm(src))


def name_room(s6, short=None):
    """How long a media name the models an FH6 car's carbin draws leave room for, each at its own path (own_rel()),
    before the longest goes past FH2's longest (PATH_MAX). As FH6 names their folders that is below 9 (FH2's
    shortest name) on 9 of FH6's 705 cars and 23 of Forza Motorsport's 682, and below 0 on three of those; with
    the folders written short (lib_short()) it is 13 at the least (the two RTR Mustang drift cars), 16 or more
    on every other car."""
    import carbin
    keys = ('scene' + norm(m['path']).lower().split('/scene', 1)[-1] for _, _, m in carbin.all_models(s6))
    return PATH_MAX - PATH_FIXED - max((len(own_rel(k[:-9] if k.endswith('.modelbin') else k, short)) for k in keys),
                                       default=0)


def folder(path):
    parts = norm(path).lower().split('/')
    return parts[-2] if len(parts) > 1 else ''


def stem(path):
    return norm(path).split('/')[-1].rsplit('.', 1)[0]


def part_key(path):
    """(zone, name) a model is matched by in the other game, and whether it's a showroom LOD (__SLOD): its file name
    in lower case without _a or _LODS0 (FH2's interior names have it), brakes, wheels and control arms by corner."""
    z, s = zone(path), stem(path).lower()
    slod = s.endswith('__slod')
    if slod:
        s = s[:-6]
    s = re.sub(r'_lods0$', '', s)
    if z == 'library':
        m = re.search(r'(caliper|rotor)(?:_\d+_pistons)?(lf|lr|rf|rr)', s)  # caliper_4_pistonsLF: the Vivio RX-R FE
        if m:
            return (z, m.group(1) + m.group(2)), slod
        # <car>_wheelLF; FH6 has _wheel_LF (14 cars), _wheelLF_a, _whellLF, _wheelFL and _wheelF too
        m = re.search(r'_whe+l+_?(lf|lr|rf|rr|fl|fr|rl|f)(?:_a)?$', s)
        if m:
            return (z, 'wheel' + {'fl': 'lf', 'fr': 'rf', 'rl': 'lr', 'f': 'lf'}.get(m.group(1), m.group(1))), slod
    s = re.sub(r'_a$', '', s)
    if s.startswith('glass') and 'sidemarker' in s:  # glassBumperFSideMarkers_a, FH2's glassBFSideMarkers_a ...
        s = 'glasssidemarkers' + ('r' if 'bumperr' in folder(path) else 'f')
    if s == 'rollcage_race':
        s = 'rollcage'  # FH2's roll cage (an upgrade) is rollCage_a
    return (z, s), slod


# Whether the car being planned has its own number plate converted (plates_on(); plan() sets it): an FH6, FH5 or
# Forza Motorsport car's.
PLATES_ON = [False]
PLATE_TEXT = 'HORIZON'


def plates_on(cfg):
    """Whether the car's own number plate and plate lamp are converted: an FH6 car's, whose Japanese plate
    fh6_badges makes from FH6's pictures (fh6_badges.PLATES), and an FH5 car's UK or US plate, made the same way
    from FH5's (fh6_badges.fh5_plate()). A Forza Motorsport car's EU or US plate too (fh6_badges.fm_plate()),
    where it has one: about half its cars do."""
    import fh6_badges as fb
    return bool(fb.PLATES) and cfg.get('game') in (None, '', 'fh5', 'fm')


def plate_text(cfg):
    """What the number plate reads: converter.ini's plate, else PLATE_TEXT."""
    return (cfg.get('plate') or '').strip() or PLATE_TEXT


def skip_fh6(path, plates=None):
    """FH6 models that aren't converted, and why (None to convert it). plates: whether the number plate's models
    are converted (None: as PLATES_ON says)."""
    s, f = stem(path).lower(), folder(path)
    if 'livery' in s:
        return 'livery'
    if (f == 'plate' or (s.startswith('plate') and not s.startswith('platelight'))) and not (
            PLATES_ON[0] if plates is None else plates):
        return 'number plate'
    if VARIANT.search(s):
        return 'upgrade version (the base car\'s upgrades stay)'
    if f == 'suspension':
        return 'suspension (FH2 draws its own)'
    if s in ('proxylod',) or s.endswith('_skeleton'):
        return 'proxy or skeleton'
    if s.endswith('_race') and s != 'rollcage_race':
        return 'race part (the base car\'s upgrades stay)'
    if zone(path) == 'other':
        return 'not a car part'
    return None


def open_wheel(cfg, car_id):
    """Whether the source game's database says the car's wheels stand clear of its bodywork (Data_Car.IsOpenWheel:
    71 of the 1,072 cars of FH6 and Forza Motorsport together; the MP4/4, the Bugatti Type 35, the Atom, and
    buggies and trophy trucks too). False when the database doesn't say."""
    try:
        row = fh6_db(cfg).execute('SELECT IsOpenWheel FROM Data_Car WHERE Id = ?', (car_id,)).fetchone()
        return bool(row and row[0])
    except Exception:  # a database without the column
        return False


def model_empty(data):
    """Whether a model file draws nothing: a bundle with no Mesh blob (by its blob table alone)."""
    if data[:4] != b'burG' or len(data) < 20:
        return False
    count, pos = (struct.unpack_from('<H', data, 6)[0], 16) if (data[4], data[5]) == (1, 0) else \
        (struct.unpack_from('<I', data, 16)[0], 20)
    return not any(data[pos + i * 24:pos + i * 24 + 4] == b'hseM' for i in range(count))


def keep_base(path):
    """Base car models kept as they are when the FH6 car has nothing for them."""
    s, f, z = stem(path).lower(), folder(path), zone(path)
    return (s.endswith('_skeleton') or z == 'library' or (f == 'chassis' and s.startswith('undercarriage'))
            or s.endswith('_race') or VARIANT.search(s) is not None or (z == 'interior' and f == 'interiorlod'))


def stock_models(cb):
    """The models a carbin draws on the stock car of its upgradable parts (in a stock upgrade, or shared at a stock
    upgrade's Id), as paths in the car's zip (scene/..., lower case). Names don't tell: 7 of 354 stock cars draw a
    model named as an upgrade version (VARIANT) on the stock car, the Escort RS Cosworth its bumperFSideMarkers_b."""
    import carbin
    s = carbin.read(cb, horizon=True)
    out = set()
    for u in s['upgradable']:
        stock = {g['id'] for g in u['upgrades'] if g.get('stock')}
        models = [m for g in u['upgrades'] if g.get('stock') for m in g['models']] + \
                 [m for ids, m in u['shared'] if stock & set(ids)]
        out |= {'scene' + norm(m['path']).lower().split('/scene', 1)[-1] for m in models}
    return out


def common(a, b):
    m = difflib.SequenceMatcher(None, a, b).find_longest_match(0, len(a), 0, len(b))
    return m.size


LAMP_GLASS = {'chmsl': 'taillightchmsl', 'ctl': 'taillightc', 'lhl': 'headlightl', 'rhl': 'headlightr',
              'ltl': 'taillightl', 'rtl': 'taillightr'}


# --------------------------------------------------------------------------------------------------------- materials

def matis(data, fh6=False):
    """[(name, material path, data)] of a model's MatIs. fh6: the model is FH6's own, so a material in a car's folder
    is the library's _fmnext one (fm.fh6_material_path(): a mod car's tail lamps name another car's lamp material);
    an FH2 model's (a stock one, a converted one) is what it says."""
    import fh6_model as fm
    out = []
    for b in fm.read_bundle(data)[1]:
        if b['tag'] == 'MatI':
            p = norm((fm.fh6_material_path(b) if fh6 else fm.material_path(b)) or '').lower()
            # one of the game's general library (debug/boing) keeps its whole path: from materials/ on it would read
            # as the cars' library's, which hasn't got it
            out.append(((fm.meta(b, 'Name') or b'').decode('latin-1').strip('\0'),
                        p if p.startswith(fm.GENERAL) else p.split('/materials/')[-1], b['data']))
    return out


TEX = re.compile(rb'([ -~]{4,}?\.swatchbin)', re.I)
DIFFUSE6 = 0x53a946b6  # an FH6 MatI's colour (float4): painted metal's, plastic's


def textures6(data):
    return [norm(t.decode()).split('/')[-1].lower() for t in TEX.findall(data)]


# FH6's paint groups that are sets of stripes (its stripe models' car paint, which each factory colour paints or
# hides: the GTD's red, blue and third sets); FH2 has one stripe zone (2), so a car's second and third sets take
# spare zone bits (zone_bits()), as FH2's own cars give a second livery the second colour's (the AMC Rebel's, the
# Caterham's: 2 and 3840)
STRIPE_GROUPS = ('Stripes', 'Stripes0', 'Stripes1', 'Stripes2', 'Stripes3')
SPARE_BITS = (256, 512, 4096, 8192, 16384, 32768, 1024, 2048)
MAIN_ZONES = (0, 1, 4, 8, 16, 128)  # unpainted, the main colour's (body, hood, mirrors, wing), the window tint


def zone_bits(carbin_names, colour_names=()):
    """{FH6 paint group name: FH2 zone bit} for a car whose carbin MatIs use carbin_names (and factory colours
    colour_names): carbin.PAINT_ZONES, with the stripe sets its models use beyond the first on spare bits (bits no
    other group of the car's has; the first set keeps 2). A paint zone works by material in both games: the chosen
    factory colour's entry for it replaces the MatI's material (a paint, carbon fibre, nostripe: not drawn)."""
    import carbin
    zones = dict(carbin.PAINT_ZONES)
    taken = {carbin.PAINT_ZONES[n] for n in set(carbin_names) | set(colour_names)
             if n in carbin.PAINT_ZONES and n not in STRIPE_GROUPS}
    spare = [b for b in SPARE_BITS if b not in taken]
    for i, n in enumerate(x for x in STRIPE_GROUPS if x in set(carbin_names)):
        zones[n] = 2 if i == 0 or not spare else spare.pop(0)
    return zones


def painted_livery(data):
    """Whether an FH6 livery model (no stickers) is painted stripes: car paint MatIs the factory colours paint or
    hide (the GTD's bodyLivery_a: Stripe_Red, Stripe_Blue, a third set)."""
    return any(path.startswith('_fmnext/carpaint_default/carpaint') and path != STICKER6 for _, path, _ in matis(data, fh6=True))


# FH6's factory colours do more than paint the body: each colour (a group of ManufacturerColors.bin) names a material
# for zones FH2's colour file has no bit for (Override0 to 8, Wheel1 and 2, Trim1 and 2), and the car's carbin says
# which MatIs are in which (its models' paint lists: a MatI's name and the zone name's FNV-1a 64). The 911 GT3 RS's
# white is: Override3 Guards Red (its door script and tail lettering; "nodraw" on the white without them), Wheel1 a
# metallic red (its rims), Override1 and 2 its red stitching (a stitch material of the car's own, on the seat belts
# too), Override4 a red. FH2 can't change these with the colour, and they were dropped: every colour had the MatI's
# own material (grey rims, the body's colour on the lettering). So they are fixed as the car's first colour has them:
# a MatI on "nodraw" isn't drawn, one on a paint gets that paint's colour (the library material's own
# PaintColorColorParam, else the colour file's preview colour made linear), one on a material of the car's own with
# a tint gets that tint. A zone is a model's own: the GT3 RS's wing has a metal_satin in Override4 (a red), and seven
# other models a metal_satin in no zone, so each entry keeps the models it is for (overrides_for()); the carbin lists
# one wheel's, which hold for every wheel.
# A paint here is a paint of one colour: a factory paint of the library's (carpaint_calibrated), or one of the car's own without
# a picture. A zone on a livery paint (the Warthog's Trim1 and 2: its camouflage, which base liveries carry), a
# sticker material or anything else is left alone, and so is a MatI that is a sticker, label, badge, lamp or glass
# (a sweep of every FH6 car's plan found the first form of this rule painting those over, on ten cars).
OVERRIDE_ZONES6 = tuple(f'Override{i}' for i in range(9)) + ('Wheel1', 'Wheel2', 'Trim1', 'Trim2')


def model_stem(path):
    """A model's file name in lower case, without .modelbin or a showroom LOD's __SLOD."""
    return re.sub(r'__slod$', '', stem(path or '').lower())


def overrides_for(over, srcs):
    """default_overrides()'s entries that hold for the FH6 models srcs (their paths): those the carbin lists for one
    of them, and a wheel zone's for any wheel."""
    at = {model_stem(x) for x in srcs}
    wheel = any('wheel' in a for a in at)
    return {n: o for n, o in (over or {}).items() if (wheel if o['zone'].startswith('Wheel') else o['models'] & at)}


def default_overrides(cfg, z6, local):
    """{MatI name: {'zone', 'hide' (drawn with nothing), 'paint' (r, g, b linear, or None), 'tint' (r, g, b, or
    None), 'what' (the material's name), 'models' (model_stem() of the models it is in that zone in)}} for the FH6
    car's MatIs in zones FH2 hasn't got, as its first factory colour has them (see above). {} for a car without
    such. overrides_for() gives a model's."""
    import carbin
    import fh6_colours as fcol
    import fh6_model as fm
    try:
        cb = read_carbin6(z6.read(next(n for n in z6.namelist() if n.lower().endswith('.carbin'))))
        groups = fcol.read_colors(z6.read(zip_path(z6, 'ManufacturerColors.bin')))['groups']
    except Exception:  # no colours, or a carbin not as expected: nothing to fix
        return {}
    first = {}
    for e in (groups[0]['entries'] if groups else []):
        for zname in (e['sel'] if isinstance(e['sel'], list) else []):
            first.setdefault(zname, e)
    zones = {carbin.fnv1a64(n): n for n in OVERRIDE_ZONES6}
    out = {}
    for _, _, m in carbin.all_models(cb):
        for name, h in m.get('paint') or []:
            e = first.get(zones.get(h))
            if not e:
                continue
            if name in out:
                if out[name]['zone'] == zones[h]:
                    out[name]['models'].add(model_stem(m.get('path')))
                continue
            full = norm(e['path']).lower()
            rel = full.split('/materials/')[-1]
            own = (local or {}).get(rel if rel.startswith('_fmnext/') else '_fmnext/' + rel) if '/_library/' not in full else None
            item = {'zone': zones[h], 'what': rel.split('/')[-1][:-12], 'hide': rel.endswith('/nodraw.materialbin'),
                    'paint': None, 'tint': None, 'models': {model_stem(m.get('path'))}}
            if own and own[0] in LOCAL_PAINTS and fm.WHEEL_COLOUR in own[1]:
                if not any('_basecoloralpha' in t for t in textures6(z6.read(own[2]))):
                    item['paint'] = tuple(own[1][fm.WHEEL_COLOUR][1][:3])
            elif own and DIFFUSE6 in own[1]:
                item['tint'] = tuple(own[1][DIFFUSE6][1][:3])
            elif not own and not item['hide'] and any(f in '/' + rel for f in ('/carpaint_calibrated/', '/carcolors/')):
                item['paint'] = fh6_library_colour(cfg, full) or fcol.srgb_to_linear(e['col'])
            out[name] = item
    return out


# FH6's car paint cut out by an opacity picture: a car paint MatI (carpaint, carpaint_secondary) with
# AlphaTransparencyBool on and an Alpha_Texture of the car's own (the 911 GT3 RS's "GT3 RS" door script and its tail's
# lettering: bodyLivery_a, doorLFLivery_a, a mesh in bumperR_a). It is a decal in a paint colour, which the car's
# factory colours repaint. As plain car paint (the map's stand-in) its whole mesh was painted, a solid patch over the
# body. FH2's decal material (carpaint_livery: car paint with CH1AlphaSwitchBool and an opacity map, and a colour map
# it reads when CH1DiffuseTextureSwitchBool is on) is the same thing, so it goes the stickers' way: the picture made an
# opacity map, the sticker donor's MatI reading it. Its colour map is one plain colour: the paint the car's first
# factory colour gives its zone (default_overrides(): the GT3 RS's Guards Red). One with no such paint (lettering in
# the body's own colour: the M2's embossed symbols) stays plain car paint, as before: FH2's decal paint takes its
# colour from a map, and whether the game would paint it with the body's instead hasn't been tried.
ALPHA_ON6, ALPHA_PICTURE6 = 0x5d3e6f2d, 0x698ca64f
PAINT6_PREFIX = '_fmnext/carpaint_default/carpaint'


def cutout_picture(path, data, entries):
    """The opacity picture (its file name, lower case) an FH6 car paint MatI is cut out by, when it's one of the
    car's own (`entries`: {file name: its entry in the car's zip}); else None."""
    import fh6_badges as fb
    import fh6_model as fm
    if not path.startswith(PAINT6_PREFIX) or path == STICKER6:
        return None
    try:
        mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
        own = {h: v for h, _, v in fb.fh6_mtpr(mtpr)}
    except Exception:
        return None
    if not own.get(ALPHA_ON6) or not isinstance(own.get(ALPHA_PICTURE6), str):
        return None
    leaf = norm(own[ALPHA_PICTURE6]).split('/')[-1].lower()
    return leaf if leaf in entries else None


def sticker_pictures(z6, data, cfg=None):
    """The pictures an FH6 livery model's sticker MatIs read: {file name (lower case): its entry in the car's zip}
    ({} with no sticker MatI), or None if one reads a picture the zip hasn't got. Car paint cut out by an opacity
    picture (cutout_picture()) counts, with that picture. With cfg, a sticker none of whose pictures is the car's
    own counts by its library picture (library_sticker(): its key, and 'library:' + the picture's file name for
    the entry), and None is only for one whose picture no library has either. A sticker in one colour on a picture
    of the car's own counts by own_sticker()'s key, with that picture's entry."""
    entries = {norm(n).split('/')[-1].lower(): n for n in z6.namelist() if n.lower().endswith('.swatchbin')}
    out = {}
    for _, path, d in matis(data, fh6=True):
        if path != STICKER6:
            cut = cutout_picture(path, d, entries)
            if cut:
                out[cut] = entries[cut]
            continue
        pics = [t for t in textures6(d) if t in entries]
        if not pics:
            lib = library_sticker(cfg, d) if cfg else None
            if not lib:
                return None
            out[lib[0]] = 'library:' + lib[1]
            continue
        mine = own_sticker(d, entries)
        if mine:
            out[mine[0]] = mine[1]
            continue
        out[pics[0]] = entries[pics[0]]
    return out


# FH6's sticker material (car_livery.shaderbin, as its shaderbin names them): BaseColorAlpha, the picture;
# BaseColorTextureSwitch, whether the colour is the picture's (1) or BaseColor's (0: a logo or a plain strip in one
# colour, the picture giving its outline alone); BaseColor, that colour (linear). Its opacity is the picture's alpha
# either way: a mesh in one colour is mapped where its picture is opaque (the Cadillac LMDh's black panels on a flat
# white one), a strip nobody is to see where it is clear (the #17 TT RS's wing trim, on the shader's own default).
# Alpha, a mask picture, is nearly always a plain white library one; where it is the car's own and the picture is
# plain, the mask's first channel is the sticker's outline (the 911 Desert's brown stripes: a flat white picture,
# livery_003_alpha for its mask).
STICKER_PICTURE6, STICKER_SWITCH6, STICKER_COLOUR6, STICKER_MASK6 = 0x98265a4c, 0x9b939c3c, 0x1f0bba20, 0x698ca64f
# what a MatI that leaves them out gets: the shader's own default picture (wooden planks and a Forza mark on its left
# half, clear on its right), the picture's colours (the 599XX Evolution's windscreen banner names a picture and no
# switch), and the grey every MatI that sets no colour of its own carries. A sticker on the default picture in the
# picture's colours is one the game fills in as it runs (a livery's layer: FH6's 50 such meshes are mapped anywhere on
# it, 10 on its planks, 14 on its clear half, 26 across both), so it is made clear here; one in a single colour is
# mapped on the planks (23 of FH6's 26), which give it its outline as any picture would.
STICKER_DEFAULT6 = 'defaultshaderb_diff_c595a526-f754-40c4-95ae-493d5d4aa351.swatchbin'
STICKER_GREY6 = (0.791, 0.791, 0.791)
STICKER_CLEAR6 = [0, 0, 0, 0]
_PICTURE_FM = {}


def library_picture(cfg, leaf):
    """A library picture's bytes by its file name: FH6's library's (fh6_library_texture()), else Forza Motorsport's
    (media/pcfamily/cars/_library/Textures.zip under cfg['fm'], read with fmzip), or None."""
    leaf = leaf.lower()
    data = fh6_library_texture(cfg, leaf)
    if data is None and cfg.get('fm'):
        if 'zip' not in _PICTURE_FM:
            _PICTURE_FM['zip'] = (None, {})
            lib = os.path.join(cfg['fm'], 'media', 'pcfamily', 'cars', '_library', 'Textures.zip')
            if os.path.isfile(lib):
                import fmzip
                z = fmzip.open_zip(lib)
                _PICTURE_FM['zip'] = (z, {norm(n).lower().split('/')[-1]: n for n in z.namelist()})
        z, names = _PICTURE_FM['zip']
        data = z.read(names[leaf]) if leaf in names else None
    return data


def library_sticker(cfg, data):
    """For a sticker MatI (its data) whose picture is a library's and not the car's: (key, the picture's file name,
    its one colour as sRGB bytes or None), or None when no library has the picture. The key is the file name, with
    '@rrggbb' after it for a sticker in one colour (STICKER_SWITCH6 off): two stickers on one picture in two colours
    are two maps. One the game fills in as it runs (the default picture in the picture's colours) has STICKER_CLEAR6
    for its colour and '@00000000' in its key: a map that is clear all over."""
    import fh6_badges as fb
    import fh6_model as fm
    try:
        mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
        own = {h: v for h, _, v in fb.fh6_mtpr(mtpr)}
    except Exception:
        return None
    pic = own.get(STICKER_PICTURE6)
    leaf = norm(pic).split('/')[-1].lower() if isinstance(pic, str) else STICKER_DEFAULT6
    if library_picture(cfg, leaf) is None:
        return None
    if own.get(STICKER_SWITCH6, 1) != 0:
        return (leaf, leaf, None) if leaf != STICKER_DEFAULT6 else (leaf + '@00000000', leaf, STICKER_CLEAR6)
    rgb = sticker_colour(own)
    return leaf + '@' + bytes(rgb).hex(), leaf, rgb


def sticker_colour(own):
    """A sticker MatI's one colour as sRGB bytes, from its parameters {hash: value}: BaseColor, or the grey a MatI
    that sets none carries (the inside of a window sticker: 17 of FH6's 35 one-colour stickers on a picture of the
    car's own set none)."""
    colour = own.get(STICKER_COLOUR6)
    if not isinstance(colour, (tuple, list)) or len(colour) < 3:
        colour = STICKER_GREY6
    return [int(round(255 * min(1.0, max(0.0, x)) ** (1 / 2.2))) for x in colour[:3]]


def own_sticker(data, entries):
    """For a sticker MatI (its data) in one colour (STICKER_SWITCH6 off) whose outline is a picture of the car's own
    (entries: {file name: its entry in the car's zip}): (key, that entry, the colour as sRGB bytes, whether the
    picture is a mask), or None for any other sticker. The outline is the picture's alpha where the MatI's picture
    is the car's own, and the mask picture's first channel where the mask is the car's own and the picture isn't
    (or is the same file: the Stratos' lettering). The key is the picture's file name with '@rrggbb' after it, and
    'm' after that for a mask: one picture in two colours is two maps."""
    import fh6_badges as fb
    import fh6_model as fm
    try:
        mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
        own = {h: v for h, _, v in fb.fh6_mtpr(mtpr)}
    except Exception:
        return None
    if own.get(STICKER_SWITCH6, 1) != 0:
        return None
    pic, mask = (norm(v).split('/')[-1].lower() if isinstance(v, str) else None
                 for v in (own.get(STICKER_PICTURE6), own.get(STICKER_MASK6)))
    rgb = sticker_colour(own)
    if mask in entries and (pic not in entries or pic == mask):
        return mask + '@' + bytes(rgb).hex() + 'm', entries[mask], rgb, True
    if pic in entries:
        return pic + '@' + bytes(rgb).hex(), entries[pic], rgb, False
    return None


def picture_label(fh6_media, name):
    """A short name for an FH6 car's picture: NIS_36_SilviaWTA_00_Livery_001_BaseColorAlpha_5VTBP7R -> Livery_001."""
    s = name.rsplit('.', 1)[0]
    if s.lower().startswith(fh6_media.lower() + '_'):
        s = s[len(fh6_media) + 1:]
    s = re.sub(r'(?i)_basecoloralpha(?:_[a-z0-9]+)?$', '', s)
    return re.sub(r'[^A-Za-z0-9_]', '_', s) or 'Livery'


_TEMPLATES = {}


def texture_template(cfg, fmt, w, h, mips, srgb, base=None):
    """A stock FH2 map (2D-spelled, as the cars' maps are) to write a new one into: (its bytes, car:entry) of that
    format, colour space, size and mip count; else the nearest of the same shape with a full mip chain, smaller
    first (the picture is fitted to it). Found by their sizes, the base car's first; cached in the work folder.
    Raises ValueError if there's none."""
    import swatchbin as sb
    zips = sorted(glob.glob(os.path.join(cfg['fh2'], 'media', 'cars', '*.zip')))
    stamp = [len(zips), max((os.path.getmtime(z) for z in zips), default=0)]
    path = os.path.join(cfg['work'], 'fh2-texture-templates.json')
    if 'found' not in _TEMPLATES:
        cached = json.load(open(path, encoding='utf-8')) if os.path.isfile(path) else {}
        _TEMPLATES['found'] = cached.get('found', {}) if cached.get('stamp') == stamp else {}
    found = _TEMPLATES['found']
    full = max(w, h).bit_length()
    sizes = [(w, h, mips)] + [(w >> k, h >> k, full - k) for k in (1, 2, 3) if min(w >> k, h >> k) >= 4] + \
        [(w << k, h << k, full + k) for k in (1, 2)]
    if w & (w - 1) or h & (h - 1):
        # a picture that isn't a power of two each way (a mod car's 537x85 sticker; no stock map is one): the shapes
        # nearest it that are, the one of its proportions first (the picture is fitted; its UVs go by 0..1)
        import math
        pw, ph = 1 << round(math.log2(w)), 1 << round(math.log2(h))
        near = {(a, b) for a in (pw // 2, pw, pw * 2) for b in (ph // 2, ph, ph * 2, ph * 4) if a >= 4 and b >= 4}
        sizes += [(a, b, max(a, b).bit_length()) for a, b in sorted(near, key=lambda s: (
            round(abs(math.log2(s[0] / s[1]) - math.log2(w / h))), abs(math.log2(s[0] * s[1] / (w * h)))))]
    if base:
        zips.sort(key=lambda z: os.path.basename(z).lower() != base.lower() + '.zip')
    for sw_, sh_, sm in sizes:
        key = f'{fmt} {sw_}x{sh_} m{sm} {"srgb" if srgb else "linear"}'
        if key not in found:
            size, hit = sb.fh2_size(sw_, sh_, sm, fmt, 2), None
            for zp in zips:
                try:
                    with zipfile.ZipFile(zp) as z:
                        for i in z.infolist():
                            if not (i.filename.lower().endswith('.swatchbin') and size <= i.file_size <= size + 4096):
                                continue
                            try:
                                hd = sb._fh2_checked(z.read(i))
                            except (ValueError, struct.error):
                                continue
                            if (hd['fmt'], hd['w'], hd['h'], hd['mips'], hd['tile'], hd['srgb']) == (fmt, sw_, sh_, sm, 2, srgb):
                                hit = f'{os.path.basename(zp)[:-4]}:{i.filename}'
                                break
                except zipfile.BadZipFile:
                    continue
                if hit:
                    break
            found[key] = hit
            os.makedirs(cfg['work'], exist_ok=True)
            json.dump({'stamp': stamp, 'found': found}, open(path, 'w', encoding='utf-8'), indent=1)
        if found[key]:
            car, entry = found[key].split(':', 1)
            with zipfile.ZipFile(os.path.join(cfg['fh2'], 'media', 'cars', car + '.zip')) as z:
                return z.read(entry), found[key]
    raise ValueError(f'no stock {fmt} map of {w}x{h} ({mips} mips) or of its shape to write it in')


def colour6(data):
    import fh6_model as fm
    c = fm._fh6_float4(data, DIFFUSE6)
    return c[:3] if c else None


EVERY = ['--material', '_fmnext/fabric/alcantara_ch1.materialbin=interiorengine/suede_001.materialbin',
         '--material', '_fmnext/carbonfiber/carbonfiber_livery.materialbin=basematerials/carbonfiber_001.materialbin',
         '--material', '_fmnext/carpaint_default/carpaint_secondary.materialbin=basematerials/carpaint.materialbin',
         '--material', '_fmnext/metal/gunmetal_ch1.materialbin=basematerials/gunmetal_rgh_001.materialbin',
         '--material', '_fmnext/metal/gunmetal.materialbin=basematerials/gunmetal_rgh_001.materialbin']
# body labels are badges' letters (aluminium); the cabin's are switch icons, whose stand-ins read other cars' sheets
LABELS_OUT = ['--material', '_fmnext/label/label_ch1.materialbin=basematerials/aluminum_satin.materialbin',
              '--material', '_fmnext/label/label_metallic_ch1.materialbin=basematerials/aluminum_satin.materialbin',
              '--material', '_fmnext/detail/detail_ch1.materialbin=basematerials/grilleplasticfilled_005.materialbin']
CABIN = ['--interior',
         '--material', '_fmnext/label/label_ch1.materialbin=-', '--material', '_fmnext/label/label_metallic_ch1.materialbin=-',
         '--material', '_fmnext/plastic/plastic.materialbin=interiorengine/blkplastic_lgl.materialbin',
         '--material', '_fmnext/leather/leather.materialbin=interiorengine/blkleather_lgl.materialbin',
         '--material', '_fmnext/detail/detail_ch1.materialbin=interiorengine/speaker_plastic_001.materialbin']
# FH6's powder-coated metal on a wheel is its rim: FH2's wheel paint (the stock FD's rim's, a light silver), which
# takes FH6's colour where its MatI sets one (fh6_model.carry_colour); the map's stand-in for it is blue unless set
WHEEL = ['--material', '_fmnext/wheel/wheelpaint.materialbin=wheelmaterials/metalicpaint_midgrey.materialbin',
         '--material', '_fmnext/paint/metalpowder.materialbin=wheelmaterials/aluminum_clearcoat_flake.materialbin',
         '--material', '_fmnext/paint/paintedmetal.materialbin=wheelmaterials/aluminum_machined_semigloss.materialbin',
         '--material', '_fmnext/specialcase/wheelblur_lip.materialbin=specificuse/wheel_blur.materialbin',
         # FH6's aluminium on a wheel: FH2's plain satin aluminium (aluminum_satin: no pictures of its own, so
         # nothing rides on the wheel's UVs; its gloss FH6's, fh6_model.carry_surface(). No stock wheel has the
         # wheel folder's file, so the stand-in is a stock part's basematerials one: the same metal). FH2's bare
         # metals are all reflection, scaled by the wheel's AO map: on the base car's map, read a flat level a mesh,
         # the M3 GTR's barrel was a mirror and its spoke faces swirls of the ground (2026-12-11), and the wheels
         # went onto silver wheel paint. With the wheel shaded from its own shape (fh2_wheel_ao.py: the barrel 8
         # of 255, the spokes' faces 127) and FH6's occlusion in the metal shaders (fh2_metal.py) it is metal again
         '--material', '_fmnext/metal/aluminum.materialbin=wheelmaterials/aluminum_satin.materialbin']
# a wheel's metal no glossier than FH2's commonest wheel aluminium (aluminum_machined_satin, 159 stock wheels): FH6's
# polished lips (roughness 0) at FH2's metal cap, 0.75, drew as chrome on the M3 GTR (failed twice in game, 2026-12-11)
WHEEL_METAL_GLOSS2 = 0.55


def wheel_gloss(o):
    """A --surface option's gloss, for a metal (surface_options()), at most WHEEL_METAL_GLOSS2."""
    m = re.fullmatch(r'([0-9a-f]+=[^,]+,[^,]+,[^,]+,1,)([0-9.]+)', o)  # the key: fh6_model.mati_key()
    return m.group(1) + f'{min(float(m.group(2)), WHEEL_METAL_GLOSS2):.4f}' if m else o


POLAR = (11, -0.107, 0.901)  # LaFerrari's front rotor face: repeats a turn, v at the inner and outer edges
DEFROST = ('basematerials/defrostlines_001.materialbin', 0, 33, 32)
# the finest FH2's own cars tile its see-through grilles (repeats a metre of TEXCOORD0, the finer way; the stock
# cars' meshes of each, outside and in the cabin): FH6 tiles some more finely (the GTD's rear panel 93, its hood
# liner 107), and in FH2 those vanish a few metres off (it cuts the alpha off where FH6 blends it)
# each see-through grille's filled twin: the same pattern with blending off (solid), for a grille FH6 tiles more
# finely than that: FH2 blends a grille's alpha and a pattern's small mips are mostly holes, so a fine one fades to
# nothing a few metres off (the GTD's rear mesh, even at 22 a metre); FH6 shows those as dark mesh, as the twin does
GRILLE_FILLED = {'basematerials/grillplastic_012.materialbin': 'basematerials/grillplasticfilled_007.materialbin',
                 'basematerials/grilleplastic_001.materialbin': 'basematerials/grilleplasticfilled_001.materialbin'}
GRILLE_FINEST = {'basematerials/grillplastic_012.materialbin': {'exterior': 22, 'interior': 38},
                 'basematerials/grilleplastic_001.materialbin': {'exterior': 111, 'interior': 22}}
# rather than the twin, where the base car has one: its own alpha plastic (a MatI of one of these, whose own maps are
# an opacity map, normal and AO maps that no MatI of another name reads; 93 of 354 stock cars), its opacity map made
# FH6's own pattern (FH6's round holes are 52% metal, FH2's round grille 29%: that's why it faded), its mips more
# solid from where a pattern repeat is ALPHA_SHARP texels across, to ALPHA_FAR opaque on average three levels on:
# see-through mesh up close, a dark mesh further off (Model.alpha_mesh(), alpha_maps())
ALPHA_PLASTIC = ('basematerials/plastic_embossed_alpha.materialbin', 'interiorengine/plastic_embossed_alpha.materialbin')
ALPHA_SHARP, ALPHA_FAR = 64, 0.8
GRILLE_COLOUR = '0.007,0.007,0.007,0.0'  # DiffuseColorGroupColorParam: FH2's library grilles' near black
# FH2's paint zones for a panel's second and third colours, and the panel's own zone (carbin.PAINT_ZONES)
SECOND_COLOUR = {256: 1, 512: 4, 1024: 8, 2048: 16, 4096: 1, 8192: 4, 16384: 8, 32768: 16}
# the database table a carbin upgradable part type's upgrade Ids are rows of (all but one of 300 stock cars' each)
UPGRADE_TABLE = {9: 'List_UpgradeRearWing', 34: 'List_UpgradeCarBodyFrontBumper', 35: 'List_UpgradeCarBodyRearBumper',
                 36: 'List_UpgradeCarBodyHood', 37: 'List_UpgradeCarBodySideSkirt',
                 41: 'List_UpgradeCarBodyChassisStiffness'}
UPGRADE_NAME = {9: 'rear wing', 34: 'front bumper', 35: 'rear bumper', 36: 'hood', 37: 'side skirts',
                41: 'chassis stiffness (roll cage)'}
GLASS6 = ('_fmnext/glass/glass_windshield.materialbin', '_fmnext/glass/glass_window_side.materialbin')
GLASS2 = ('gls_windsheild', 'gls_window')
# FH6's livery stickers (models named *Livery*: a race car's decals): livery_sticker MatIs reading a picture of the
# car's own (BaseColorAlpha: colour, and the sticker's shape in its alpha), on TEXCOORD0, as FH2's decals read
# theirs. FH2 draws them with carpaint_livery, the material its factory liveries and badges are (the map: 622 meshes
# of the cars in both games); the stand-in is the Aston DBS TF's body livery MatI, which reads a colour map and an
# opacity map and sets none of the material's other parameters but 0xff73057f (off, as most of FH2's livery MatIs
# set it). Its maps are made from FH6's picture (Model.livery_maps()). FH6's other livery materials (the windscreen
# banner's livery_transmissive, from inside) read no picture: not drawn.
STICKER6 = '_fmnext/carpaint_default/livery_sticker.materialbin'
STICKER_DONOR = 'AST_DBSTF_08:bodyLivery_a:carPaint_livery'
# an FH2 base livery paint to copy: carpaint_standard reading a livery picture (14 stock cars have one)
BASE_LIVERY = ('AST_DBSTF_08', 'AST_DBSTF_08_BaseLivery.materialbin')
# FH2's dial material (int_gauges, its day and night maps) to copy for FH6's dials where the base car has none
GAUGE_DONOR = 'MAZ_RX7_97:gaugeCluster_a:gayge_001'


def rotor_materials(mats):  # candidates, best first (rotor_choice() picks one a stock MatI is there for)
    """(face, edge) FH2 rotor materials for an FH6 rotor model's MatIs: carbon ceramic or steel, drilled or not, by
    FH6's MatI name and textures."""
    words = ' '.join(n.lower() + ' ' + ' '.join(textures6(d)) for n, p, d in mats if 'brake' in p or 'rotor' in p)
    ceramic, drilled = 'ceramic' in words or 'carbon' in words, 'drill' in words
    faces = (['rotor_drilledcarbonceramic_001', 'rotor_solidcarbonceramic_001', 'rotor_drilledcarbonceramic_matte_001']
             if ceramic else []) + (['rotor_drilled_001', 'rotor_drilled_002'] if drilled else []) + \
        ['rotor_solid_001', 'rotor_solid_dull_001', 'rotor_drilled_001']
    if ceramic and not drilled:
        faces[0], faces[1] = faces[1], faces[0]
    edges = (['rotor_edgecarbonceramic_001'] if ceramic else []) + ['rotor_edge_001', 'rotor_edge_002']
    return [f'brakes/{f}.materialbin' for f in faces], [f'brakes/{e}.materialbin' for e in edges]


NAMED_OPTIONS = ('--material', '--param', '--tile', '--lamp', '--livery')


def option_name(flag, value):
    """The MatI name an option is keyed by (--material @name=, --livery @name=, --param, --lamp and --tile name=),
    as fh6_model.py reads it; None for one keyed by a material's path or a picture."""
    if flag in ('--material', '--livery'):
        return value.partition('=')[0][1:] if value.startswith('@') else None
    if flag == '--tile':
        return value.rpartition('=')[0]
    return value.partition('=')[0] if flag in ('--param', '--lamp') else None


def split_named(opts, names):
    """A part's options (part_opts()'s list) in two: those keyed by one of the MatI `names`, with the @grille
    ones (lists of names), and the rest, each in its order."""
    named, rest, i = [], [], 0
    while i < len(opts):
        o = opts[i]
        if o in NAMED_OPTIONS and i + 1 < len(opts):
            (named if option_name(o, opts[i + 1]) in names else rest).extend(opts[i:i + 2])
            i += 2
            continue
        (named if o.startswith('@grille:') else rest).append(o)
        i += 1
    return named, rest


def grille_solid6(path, data):
    """Whether an FH6 grille MatI is a solid one: FH6's grille material (detail/grille) is cut out by its opacity
    picture only where the MatI turns AlphaTransparencyBool on (the material hasn't got it, and car_standard's
    default is off); 170 of 279 grille MatIs on 59 cars leave it off, a pattern on a closed panel. False for a MatI
    that isn't read as FH6's."""
    if path != '_fmnext/detail/grille.materialbin':
        return False
    import fh6_badges as fb
    import fh6_model as fm
    try:
        mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
        own = {h: v for h, _, v in fb.fh6_mtpr(mtpr)}
    except (ValueError, StopIteration, struct.error, IndexError):
        return False
    return bool(own) and not own.get(ALPHA_ON6)


def grille_options(mats, z=None, fh6=False):
    """FH2's see-through grilles for FH6's grille MatIs, by their pattern: round holes FH2's round grille (its
    pattern has half the holes to a tile, so x 1.414), hexagons FH2's honeycomb, at FH6's tiling; where that's finer
    than FH2's own cars tile them in the part's zone (GRILLE_FINEST), the base car's alpha plastic with FH6's pattern
    or else the solid twin (GRILLE_FILLED: @grille, which Model.grille_fine() reads after the part is converted).
    `fh6`: the MatIs are FH6's own, and one that isn't cut out there (grille_solid6()) gets the solid twin at once."""
    out, used = [], {}
    for name, path, data in mats:
        if '/grille' not in '/' + path.split('/')[-1] and 'grilles/' not in path:
            continue
        tex = ' '.join(textures6(data))
        alpha = next((t for t in textures6(data) if '_alpha' in t and 'basecoloralpha' not in t), '')
        if 'circle' in tex or 'round' in tex:
            mat, tile = 'basematerials/grillplastic_012.materialbin', '1.414,1.414'
        elif 'hex' in tex:
            mat, tile = 'basematerials/grilleplastic_001.materialbin', '1,1'
        else:
            out += ['--tile', f'{name}=1,1']
            continue
        if fh6 and grille_solid6(path, data):
            out += ['--material', f'@{name}={GRILLE_FILLED[mat]}', '--tile', f'{name}={tile}']
            continue
        out += ['--material', f'@{name}={mat}', '--tile', f'{name}={tile}']
        used.setdefault(mat, []).append((name, alpha))
    for mat, names in used.items():  # each MatI name with FH6's opacity map (for alpha_mesh())
        finest = GRILLE_FINEST[mat]['interior' if z == 'interior' else 'exterior']
        out.append(f'@grille:{mat}|{GRILLE_FILLED[mat]}|{finest}|' + ','.join(f'{n}={a}' for n, a in names))
    return out


def background_options(mats):
    """FH6's grille backgrounds (a label or detail material whose map is a grillbackground_ picture: what's seen
    through a grille) as FH2's own of the kind. The label stand-in outside, the badges' aluminium, drew the GTD's
    radiator backdrop bright silver behind its rear mesh."""
    out = []
    for name, path, data in mats:
        tex = ' '.join(textures6(data)).lower()
        if 'grillbackground' not in tex:
            continue
        kind = 'innercooler_001' if 'cooler' in tex else \
            'acradiator_001' if 'acradiator' in tex or 'condenser' in tex else 'radiator_003'
        out += ['--material', f'@{name}=basematerials/grillbackground_{kind}.materialbin']
    return out


def speaker_options(mats, z=None):
    """In the cabin: FH6's speaker grilles (a detail material with a speaker_ perforation map) as FH2's speaker
    material. detail_metallic's stand-in is bright keyhole metal: the GTD's door speakers were pale discs (its hand-made
    pack has the same fix)."""
    if z != 'interior':
        return []
    return [x for name, path, data in mats if '/detail/' in path and any('speaker' in t for t in textures6(data))
            for x in ('--material', f'@{name}=interiorengine/speaker_plastic_001.materialbin')]


_TEX8 = re.compile(rb'[ -~]{6,}?\.swatchbin', re.I)
_TEX16 = re.compile(rb'(?:[ -~]\x00){6,}?\.\x00s\x00w\x00a\x00t\x00c\x00h\x00b\x00i\x00n\x00', re.I)
# an interior LOD map's kind by its file name (FH2: _DIFF, _LITE, _GLOS; FH6 also _BaseColorAlpha, _Diffuse,
# _Emissive, _Illumination)
LOD_KINDS = (('LITE', ('_lite', '_emissive', '_illumination')), ('GLOS', ('_glos',)), ('DIFF', ('_diff', '_basecolor')))


def texture_paths(data):
    """A MatI's texture paths (FH2's or FH6's, 8-bit or UTF-16), lower case, from game: on, with '/'."""
    out = []
    for m in list(_TEX8.finditer(data)) + list(_TEX16.finditer(data)):
        t = m.group().decode('utf-16-le' if m.re is _TEX16 else 'latin-1', 'replace')
        i = t.lower().find('game:')
        if i >= 0 and (p := t[i:].replace('\\', '/').lower()) not in out:
            out.append(p)
    return out


def lod_material(path):
    """Whether a source game's material is its interior LOD's (the low-detail cabin seen from outside): FH6's is in
    .../interiorlod..., FH5's is specificuse/interior_lod1 (and exterior_donotuse/interior_lod1)."""
    p = (path or '').replace('\\', '/').lower()
    return 'interiorlod' in p or '/interior_lod' in p


def lod_kind(name):
    """'DIFF', 'LITE', 'GLOS' or None for an interior LOD map's file name."""
    n = name.lower().split('/')[-1]
    return next((k for k, keys in LOD_KINDS if any(x in n for x in keys)), None)


def ao_stem(name):
    """An FH6 AO map file's map name, or None: bumperF_a of Textures/AO/Swatches/bumperF_a_AO_AO_<GUID>.swatchbin
    (FH6's own kind: light, the detail alone) and of Textures/AO/bumperF_a_AO.swatchbin (an older car's: FH2's own
    kind, the whole shading; where FH2 has the car, FH2's own picture, texel for texel: the Integra '01's 23 of 25,
    the DB5's 18 of 18). FH6's carbin names the second kind for 9,514 of the 35,079 models that read a map of the
    car's own, on 522 of its 705 cars; looked for under Swatches alone, those models had no map at all."""
    b = norm(name).split('/')[-1]
    low = b.lower()
    if '_ao_ao_' in low:
        return b[:low.index('_ao_ao_')]
    return b[:-len('_ao.swatchbin')] if low.endswith('_ao.swatchbin') else None


# a mesh takes the base car's own AO layout (Model.ao_from_base()) when this share of its vertices is within 2 cm of
# the base part's: FH6's Integra '01 on FH2's has its body panels' meshes at 0.9 to 1.0, what FH6 made anew under 0.5
AO_BASE_LEAST = 0.8

# whole turns of u added to a model's AO UVs to mark them as laid out for another of FH6's maps than the one its
# part's map is made from (Model.ao_mismatch(), Model.ao_atlas()): far above the u offsets models carry of their own
# (the T.50's engine bay and rear glass 28 and 70), and a float's step at 1024 is an eighth of a texel of 1024
AO_TURN = 1024

# the folders of the game's shared library whose AO maps every car's brakes, wheels and arms read: a converted part
# reads those as the base car's model does where it is that model's shape (ao_from_base()). Any other folder there
# is one car family's own (libraryao/r8, 86_frs_brz, hon_nsxr, sub_gr)
LIBRARY_AO_COMMON = ('brakes', 'wheels', 'undercarriage')


def library_family(path):
    """Whether an AO map's path (a carbin's) is in the game's shared library, in a folder of one car family's own
    (libraryao/r8/rear_a_ao.swatchbin; not libraryao/brakes, wheels or undercarriage, which are every car's)."""
    rest = norm(path).lower().split('/_library/textures/libraryao/', 1)[1:]
    return bool(rest) and '/' in rest[0] and rest[0].split('/')[0] not in LIBRARY_AO_COMMON


def library_ao_parts(cfg, p):
    """plan()'s parts whose AO map the base car keeps in the game's shared library, in a folder of its own family
    (media\\cars\\_library\\textures\\libraryao\\r8\\hood_a_ao.swatchbin), as their models' names. A pack can't
    replace a file there (it is the stock cars' too), so with the base car's carbin FH6's map can't go into it, and
    the converted part reads the base car's map through FH6's UVs. On the R8 V10 Plus, which keeps its body's,
    doors', wings', bonnet's, sills' and interior's maps there, the NSX Type S's bonnet read the map's empty
    background at 46 % of its painted points and its body at 66 %: dark patches the shape of the R8's parts, seen in
    game on 2026-12-08. Of FH2's 351 cars six keep such maps: the two R8 V10 Plus (bodywork and interior), the BRZ
    and the GT86 (door jambs and sills, kits), the NSX-R Top Gear car and the '08 WRX STI (interior)."""
    import carbin
    try:
        with zipfile.ZipFile(os.path.join(cfg['fh2'], 'media', 'cars', p['base'] + '.zip')) as z:
            cb = z.read(next(n for n in z.namelist() if n.lower().endswith('.carbin')))
    except (OSError, StopIteration, zipfile.BadZipFile):
        return []
    where = {}
    for m in re.finditer(rb'(?i)game:[ -~]+?_ao\.swatchbin', cb):
        path = norm(m.group().decode('latin-1')).lower()
        where.setdefault(path.split('/')[-1], path)
    reads, out = carbin.model_ao(cb), []
    for row in p['parts']:
        aos = reads.get((norm(row[0]) + '.modelbin').lower(), [])
        rest = where.get(aos[0], '').split('/_library/textures/libraryao/', 1)[1:] if aos else []
        if rest and '/' in rest[0] and rest[0].split('/')[0] not in LIBRARY_AO_COMMON:
            out.append(norm(row[0]).split('/')[-1])
    return out


def settle_carbin(cfg, p, which, media=None, car_id=None, carbin_from=None):
    """(p, carbin_from) as make() builds the car: drawn by the FH6 car's own carbin when that is asked for
    (--carbin fh6), for a mod car, and where the base car's carbin can't give the car its AO maps
    (library_ao_parts()): planned again for its own carbin on the same base car, with a note. With --carbin base
    the base car's stays, and the note says what that costs."""
    if carbin_from == 'fh6' or (cfg.get('source') and carbin_from != 'base'):
        p['carbin'] = 'fh6'
        return p, carbin_from
    lib = library_ao_parts(cfg, p)
    if not lib:
        return p, carbin_from
    what = (f"{p['base']} keeps the AO maps of {len(lib)} of the parts made here in the game's shared library "
            f"({', '.join(lib[:6])}{' ...' if len(lib) > 6 else ''}), where a pack can't replace them")
    if carbin_from == 'base':
        p['notes'].append(f'AO: {what}. With its carbin (--carbin base) those parts read its maps through FH6\'s '
                          'layout, as dark patches')
        return p, carbin_from
    try:
        q = plan(cfg, which, p['base'], media, car_id, 'fh6')
    except SystemExit as e:
        p['notes'].append(f'AO: {what}, and the car can\'t be drawn by its own carbin on this base car ({e}): '
                          'those parts read its maps through FH6\'s layout, as dark patches')
        return p, carbin_from
    q['carbin'] = 'fh6'
    q['notes'].append(f'carbin: the car\'s own, not the base car\'s: {what}')
    return q, 'fh6'


def white_spot(a):
    """The middle of the whitest square of an AO map's image (an int array), as (u, v): the largest of 25, 17, 11,
    7, 5 texels across whose mean is at least 230, else the whitest 3 x 3."""
    import numpy as np
    h, w = a.shape
    for r in (12, 8, 5, 3, 2, 1):
        if h <= 2 * r or w <= 2 * r:
            continue
        integ = np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        y, x = np.mgrid[r:h - r, r:w - r]
        s = integ[y + r + 1, x + r + 1] - integ[y - r, x + r + 1] - integ[y + r + 1, x - r] + integ[y - r, x - r]
        k = np.unravel_index(np.argmax(s), s.shape)
        if s[k] / (2 * r + 1) ** 2 >= 230 or r == 1:
            return round((k[1] + r + 0.5) / w, 4), round((k[0] + r + 0.5) / h, 4)
    return 0.5, 0.5


_GAUGES = {}


def base_gauges(cfg, base):
    """The base car's own gauge MatI (an int_gauges material on a gauges DIFF picture in its zip), first by model
    path: (its name, the DIFF picture as an image) or (None, None)."""
    import fh6_model as fm
    import swatchbin
    with zipfile.ZipFile(os.path.join(cfg['fh2'], 'media', 'cars', base + '.zip')) as z:
        entries = {norm(n).split('/')[-1].lower(): n for n in z.namelist()}
        for n in sorted(z.namelist()):
            if not n.lower().endswith('.modelbin'):
                continue
            data = z.read(n)
            if b'int_gauges' not in data.lower():
                continue
            for b in fm.read_bundle(data)[1]:
                if b['tag'] != 'MatI' or 'int_gauges' not in (fm.material_path(b) or '').lower():
                    continue
                diff = next((t for t in textures6(b['data']) + [t.decode('utf-16-le', 'replace') for t in
                             re.findall(rb'(?:[ -~]\x00){6,}?\.\x00s\x00w\x00a\x00t\x00c\x00h\x00b\x00i\x00n\x00', b['data'])]
                             if '_gauges_diff' in norm(t).split('/')[-1].lower()), None)
                entry = entries.get(norm(diff).split('/')[-1].lower()) if diff else None
                if not entry:
                    continue
                sw = z.read(entry)
                for kind in ('bc7', 'bc1'):
                    try:
                        return (fm.meta(b, 'Name') or b'').decode('latin-1'), swatchbin.decode_map(sw, kind)
                    except Exception:  # noqa: BLE001 - not that kind of map
                        continue
    return None, None


def gauges_alike(fh6_marks, base_diff, size=256):
    """(the share of an FH6 car's gauge markings, its Emissive picture's lit texels, on the base car's ink: dark texels
    inside its gauge DIFF's light faces, 2 texels around; what share chance gives: the faces' ink). FH2's own 2000
    Silvia Spec-R for FH6's 2002 one: 0.98 (chance 0.24); the Silvia K's, Escort RS Cosworth, 2015 Mustang GT and
    Skyline 2000GT-R for it: 0.00 to 0.21, no better than chance."""
    from PIL import Image, ImageFilter
    import numpy as np
    l6 = np.asarray(fh6_marks.convert('L').resize((size, size), Image.BOX), np.float64) / 255
    l2 = np.asarray(base_diff.convert('L').resize((size, size), Image.BOX), np.float64) / 255
    marks = l6 > 0.25
    face = np.asarray(Image.fromarray((l2 * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(4)), np.float64) / 255 > 0.4
    ink = np.asarray(Image.fromarray(((face & (l2 < 0.35)) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    return float((marks & ink).sum() / max(marks.sum(), 1)), float(ink[face].mean()) if face.any() else 0.0


def base_gauge_mati(cfg, base):
    """The base car's own int_gauges MatI's name, or None (base_gauges() without reading its picture)."""
    import fh6_model as fm
    key = ('mati', base)
    if key not in _GAUGES:
        _GAUGES[key] = None
        with zipfile.ZipFile(os.path.join(cfg['fh2'], 'media', 'cars', base + '.zip')) as z:
            for n in sorted(z.namelist()):
                data = z.read(n) if n.lower().endswith('.modelbin') else b''
                if b'int_gauges' not in data.lower():
                    continue
                b = next((b for b in fm.read_bundle(data)[1] if b['tag'] == 'MatI' and
                          'int_gauges' in (fm.material_path(b) or '').lower()), None)
                if b is not None:
                    _GAUGES[key] = (fm.meta(b, 'Name') or b'').decode('latin-1')
                    break
    return _GAUGES[key]


# A dial face's pictures. Most FH6 cars name theirs <car>_gauges_BaseColorAlpha and _Emissive, in the car's zip. A
# sweep of every car's plan (2026-12-04) found 113 cars whose dials came out FH2's blank stand-in for want of such
# names: 73 have their own under other names (alf_33stradale_68_gauge_basecoloralpha, aud_gauge_012_basecoloralpha,
# aud_rs4_01_proxy_gauge_basecoloralpha), and 36 name FH6's library pictures, the older games' under their old names
# (acu_gauges_001_diff_<guid> and _lite_<guid>, in the library's Textures.zip). So a dial face's day picture is the
# one its MatI names in the base colour's role, its night picture the one in the emissive's, from the car's zip or the
# library ("lib:<file name>" in the plan). A few end in a GUID where most have seven letters and digits
# (fer_f12tdf_15_gauge_basecoloralpha_<guid>: the F12tdf's tach came out FH2's generic face, 2026-12-11).
DIAL_DAY6 = re.compile(r'_(?:basecolor(?:alpha)?_(?:[a-z0-9]{7}|[0-9a-f-]{36})|diff_[0-9a-f-]{36})\.swatchbin$')
DIAL_NIGHT6 = re.compile(r'_(?:emissive_(?:[a-z0-9]{7}|[0-9a-f-]{36})|lite_[0-9a-f-]{36})\.swatchbin$')


def fh6_library_texture(cfg, leaf):
    """An FH6 library picture's bytes (media/cars/_library/Textures.zip) by its file name, or None."""
    if 'zip' not in _PICTURE6:
        z = zipfile.ZipFile(os.path.join(cfg['fh6'], 'media', 'cars', '_library', 'Textures.zip'))
        _PICTURE6['zip'] = (z, {norm(n).lower().split('/')[-1]: n for n in z.namelist()})
    z, names = _PICTURE6['zip']
    if leaf.lower() in names:
        return z.read(names[leaf.lower()])
    zm, more = fm_library_pictures(cfg)
    return zm.read(more[leaf.lower()]) if leaf.lower() in more else None


def fm_library_pictures(cfg):
    """(Forza Motorsport's library pictures' zip, {file name in lower case: its entry}) while a car of Motorsport's
    own is made (use_fm()), else (None, {}). A Motorsport car is made on FH6's libraries, and FH6's has 14,000 of
    Motorsport's 34,000 library pictures: the rest are the badges, dials, lens patterns and grilles of the cars FH6
    hasn't got (320 of 338 such cars name one; docs/forza-motorsport.md, "Pictures only this game's library has").
    The zip is media/pcfamily/cars/_library/Textures.zip under cfg['fm'], read with fmzip (library_picture()'s)."""
    if not cfg.get('source_game') or not cfg.get('fm'):
        return None, {}
    if 'zip' not in _PICTURE_FM:
        _PICTURE_FM['zip'] = (None, {})
        lib = os.path.join(cfg['fm'], 'media', 'pcfamily', 'cars', '_library', 'Textures.zip')
        if os.path.isfile(lib):
            import fmzip
            zm = fmzip.open_zip(lib)
            _PICTURE_FM['zip'] = (zm, {norm(n).lower().split('/')[-1]: n for n in zm.namelist()})
    return _PICTURE_FM['zip']


_AO_ELSEWHERE = {}  # sibling_ao(): {the game's car zips' folder: {AO file name, lower case: (zip, entry)}}


def sibling_ao(cfg, name):
    """An AO map's file by its exact name, one with its bake's id in it (..._ao_ao_<id>.swatchbin), from any car zip
    of the source game (game_zips()): its bytes, or None. A Forza Edition car names its sibling's maps under its own
    path and they are in the sibling's zip: the Camaro 1LE FE's 22 (CHE_Camaro1LE_18's), the Mustang RTR FD #130's
    14. Plain names (wing_race_AO) are each car's own picture, so they aren't looked for elsewhere."""
    import fmzip
    d = game_zips(cfg)
    if d not in _AO_ELSEWHERE:
        idx = {}
        for f in sorted(glob.glob(os.path.join(d, '*.zip'))):  # about a second for Motorsport's 683
            try:
                for n in fmzip.open_zip(f).namelist():
                    if '_ao_ao_' in n.lower():
                        idx.setdefault(norm(n).split('/')[-1].lower(), (f, n))
            except Exception:  # noqa: BLE001 - a zip fmzip can't list: left out
                pass
        _AO_ELSEWHERE[d] = idx
    hit = _AO_ELSEWHERE[d].get(name.lower())
    return fmzip.open_zip(hit[0]).read(hit[1]) if hit else None


_GENERIC_AO = {}  # generic_ao(): {zip path: (the zip, {its entries' paths, lower case: entry})}


def generic_ao(cfg, tail):
    """A generic AO map of the source game's library, by its path under _library/textures (genericassetao/...): a
    Forza Motorsport car's from Motorsport's library (fm_library_pictures()), else from cfg['fh6']'s (FH6's, or
    FH5's for an FH5 car); its bytes, or None. Both games have maps of these names; a car reads its own game's."""
    tail = norm(tail).lower()
    zm = fm_library_pictures(cfg)[0]
    for key in (['fm'] if zm is not None else []) + ['own']:
        if key not in _GENERIC_AO:
            z = zm if key == 'fm' else None
            if z is None:
                f = os.path.join(cfg['fh6'], 'media', 'cars', '_library', 'Textures.zip')
                z = zipfile.ZipFile(f) if os.path.isfile(f) else None
            _GENERIC_AO[key] = (z, {norm(n).lower(): n for n in z.namelist()} if z is not None else {})
        z, names = _GENERIC_AO[key]
        if tail in names:
            return z.read(names[tail])
    return None


def dial_pictures(cfg, names, entries):
    """(day picture, night picture or None) of a dial face MatI naming the pictures `names` (file names, lower
    case); (None, None) when it names no day picture the car's zip (`entries`) or the library has."""
    def one(word, role):
        hit = next((x for x in names if word in x and x in entries), None)
        if hit:
            return hit
        for x in names:
            if role.search(x) and (x in entries or fh6_library_texture(cfg, x) is not None):
                return x
        return None
    day = one('_gauges_basecolor', DIAL_DAY6)
    return (day, one('_gauges_emissive', DIAL_NIGHT6)) if day else (None, None)


def dial_source(z6, entries, cfg, pic):
    """A dial picture's bytes: the car's own, else the library's."""
    return z6.read(entries[pic]) if pic in entries else fh6_library_texture(cfg, pic)


def gauge_options(cfg, z6, base, mats, notes, gauges=None):
    """FH6's dial faces (gaugeface materials). One on pictures of the car's own (plan()'s gauges: a day picture,
    BaseColorAlpha, and a night one, Emissive; 368 of FH6's 448 cars with dials) is drawn with FH2's dial material,
    the base car's own int_gauges MatI (else GAUGE_DONOR's), reading the maps made from them (--gauge; Model.gauge_maps()):
    FH6's own dials, their faces, markings and night glow. The rest: the base car's own gauge MatI, where its picture is
    laid out as FH6's (gauges_alike(): at least 0.8 of FH6's markings on its ink, 0.4 over chance); else FH2's generic
    stand-in (gauge_001), a blank face (the 2002 Silvia Spec-R's boost gauge on the A-pillar was a white disc; the '92
    RX-7's dials were all white on FH2's FD's material, its picture laid out otherwise)."""
    import swatchbin
    gauges = gauges or {}
    own, opts = [], []
    for name, path, data in mats:
        if '/specialcase/gaugeface' in path:
            pic = next((t.lower() for t in textures6(data) if t.lower() in gauges), None)
            if pic:
                own.append((name, pic))
    if own:
        mati = base_gauge_mati(cfg, base)
        spec = f'base:{mati}' if mati else f'stock:{GAUGE_DONOR}'
        opts += [x for name, _ in own for x in ('--material', f'@{name}={spec}')]
        opts += [x for pic in sorted({pic for _, pic in own})
                 for x in ('--gauge', f'{pic}={gauges[pic]["diff"]["path"]}|{gauges[pic]["lite"]["path"]}')]
        where = f'{base}\'s own dial material ({mati})' if mati else f'{GAUGE_DONOR}\'s dial material'
        why = f'gauge faces: FH6\'s own dials (their day and night pictures made FH2 maps), on {where}'
        if why not in notes:
            notes.append(why)
    done = {name for name, _ in own}
    faces = [(name, data) for name, path, data in mats if '/specialcase/gaugeface' in path and name not in done]
    if not faces:
        return opts
    entries = {norm(n).split('/')[-1].lower(): n for n in z6.namelist()}
    key = (z6.filename, base)
    if key not in _GAUGES:
        em = next((t for _, data in faces for t in textures6(data) if '_gauges_emissive' in t and t in entries), None)
        name, diff = base_gauges(cfg, base)
        if not em:
            _GAUGES[key] = (None, 'gauge faces: FH6\'s have no gauges picture of their own; the stand-in stays')
        elif not name:
            _GAUGES[key] = (None, f'gauge faces: {base} has no gauge picture of its own; the stand-in stays (a blank face)')
        else:
            hit, chance = gauges_alike(swatchbin.decode_fh6_texture(z6.read(entries[em])), diff)
            if hit >= 0.8 and hit >= chance + 0.4:
                _GAUGES[key] = (name, f'gauge faces: {base}\'s own ({name}): its picture is laid out as FH6\'s '
                                      f'({hit:.0%} of FH6\'s markings on its ink, chance {chance:.0%})')
            else:
                _GAUGES[key] = (None, f'gauge faces: {base}\'s picture isn\'t laid out as FH6\'s ({hit:.0%} of FH6\'s '
                                      f'markings on its ink, chance {chance:.0%}); the stand-in stays (a blank face)')
    found, why = _GAUGES[key]
    if why not in notes:
        notes.append(why)
    return opts + ([x for name, _ in faces for x in ('--material', f'@{name}=base:{found}')] if found else [])


def fh6_library_image(content, name):
    """An FH6 library texture (media/cars/_library/Textures.zip, its entry named `name`) as an image, or None."""
    import swatchbin
    try:
        with zipfile.ZipFile(os.path.join(content, 'media', 'cars', '_library', 'Textures.zip')) as lib:
            entry = next((n for n in lib.namelist() if norm(n).split('/')[-1].lower() == name.lower()), None)
            return swatchbin.decode_fh6_texture(lib.read(entry)) if entry else None
    except (OSError, ValueError, zipfile.BadZipFile):
        return None


def flat_map(template, rgba):
    """`template` (an FH2 map with mips) with every texel `rgba`: a BC7 map (swatchbin.BC7_FORMAT) as BC7, else as
    whichever of BC5, BC4 and BC1 its data's size fits, else an uncompressed RGBA8 map as that."""
    import swatchbin
    from PIL import Image
    v = swatchbin._texture(template)[0]
    w, h = struct.unpack_from('<HH', template, v + 16)
    image = Image.new('RGBA', (w, h), rgba)
    if template[v + 31:v + 35] == swatchbin.BC7_FORMAT:
        return swatchbin.encode_bc7_map(image, template)
    for kind in ('bc5', 'bc4', 'bc1'):
        try:
            return swatchbin.encode_map(image, template, kind)
        except ValueError:
            continue
    # POR_911TurboS_14's and POR_918Spyder_14's alpha plastic has an uncompressed normal map (RGBA8: x, y, z and
    # a copy of the opacity, which a compressed normal map hasn't got), found by five Forza Motorsport cars
    # on them (2026-12-07)
    hd = swatchbin._fh2_checked(template)
    if hd['fmt'] == 'rgba8':
        return swatchbin.encode_fh2(swatchbin._levels(image, hd['w'], hd['h'], hd['mips'], 'RGBA'), template)
    raise ValueError('not a map of a kind flat_map makes')


# FH6's material kinds that are never see-through, and the map's stand-ins (fh6_model.stand_ins), read once
OPAQUE6 = ('/fabric/', '/leather/', '/plastic/', '/paint/', '/metal/', '/rubber/', '/carbonfiber/')
# FH6's weld seam picture (see-through beads) on a metal: FH2's weld seam (steel_ch1's stand-in is one; in the cabin
# its interior twin). Through aluminum_ch1's stand-in they drew as lamp reflector chrome, its ridges and all, in the
# engine bays and trunks of 126 cars (2026-12-12; 193 of FH6's MatIs)
WELD6, WELD2 = 'weldseam_alpha', 'basematerials/weldseamalpha.materialbin'
_STAND_INS = {}


def twin_options(mats, cfg):
    """FH6's _chN materials of opaque kinds (a colour or pattern channel of the plain one) have odd stand-ins in
    the map, see-through decals: a cargo net for cloth_ch1, chrome ridges for aluminum_ch1, a weld seam for
    steel_ch1. A MatI of one with no opacity map of its own is solid in FH6, and through its stand-in the outside
    showed (the Panda's headliner, a beige cloth_ch1, came out a net with the sky behind it). It gets its plain
    twin's stand-in (cloth's: fabric_008) where its own is see-through. One of FH6's metals that is a weld seam
    (WELD6) gets FH2's."""
    import fh6_model as fm
    key = (cfg['map'], cfg['fh2'])
    if key not in _STAND_INS:
        _STAND_INS[key] = fm.stand_ins(cfg['map'], [], cfg['fh2'])
    choice, out = _STAND_INS[key], []
    welds = {n for n, p, d in mats if '/metal/' in p and 'weld' not in (choice.get(fm.LIB + p) or '')
             and any(t.startswith(WELD6) for t in textures6(d))}
    welds -= {n for n, p, d in mats if not any(t.startswith(WELD6) for t in textures6(d))}  # a name shared: left
    out += [x for n in sorted(welds) for x in ('--material', f'@{n}=' + WELD2)]
    for name, path, data in mats:
        twin = re.sub(r'_ch\d(\.materialbin)$', r'\1', path)
        if twin == path or not any(k in '/' + path for k in OPAQUE6) or name in welds:
            continue
        if any('_alpha' in t or '_opac' in t for t in textures6(data)):
            continue  # see-through in FH6 too (a pattern with holes)
        own, plain = choice.get(fm.LIB + path), choice.get(fm.LIB + twin)
        if own and plain and fm.see_through(cfg['fh2'], own) and not fm.see_through(cfg['fh2'], plain):
            out += ['--material', f'@{name}=' + plain[len(fm.LIB):]]
    return out


# FH5's one (interior_misc/paint_staticcolor: car paint in its library file's colour, the M5 '88's red hazard switch)
# had only a borrowed stand-in in FH5's map, a see-through symbols decal, so the switch was a hole (2026-12-11)
FIXED_PAINT = ('/_fmnext/carpaint_calibrated/', '/painttypes/spe_', '/interior_misc/paint_staticcolor.')
_FH6_COLOUR = {}


def fh6_library_colour(cfg, full):
    """An FH6 library material's own colour (parameter 0xc0cb2820: r, g, b), or None."""
    import fh6_model as fm
    if 'zip' not in _FH6_COLOUR:
        z = zipfile.ZipFile(os.path.join(cfg['fh6'], 'media', 'cars', '_library', 'Materials.zip'))
        _FH6_COLOUR['zip'] = (z, {norm(n).lower(): n for n in z.namelist()})
    z, names = _FH6_COLOUR['zip']
    rel = full.lower().split('/_library/materials/')[-1]
    if rel not in _FH6_COLOUR and cfg.get('game') == 'fh5':  # FH5 lays its records out otherwise: its reader's
        import fh5_badges as fb5
        five = _FH6_COLOUR.get('fh5') or _FH6_COLOUR.setdefault('fh5', fb5.fh5_side(cfg['fh6']))
        try:
            rec = five.material(rel)[1].get(fm.WHEEL_COLOUR)
        except ValueError:
            rec = None
        ok = rec and rec[0] in (0, 1) and len(rec[1]) == 16
        _FH6_COLOUR[rel] = tuple(struct.unpack('<4f', rec[1])[:3]) if ok else None
    if rel not in _FH6_COLOUR:
        c = fm._fh6_float4(z.read(names[rel]), fm.WHEEL_COLOUR) if rel in names else None
        _FH6_COLOUR[rel] = tuple(c[:3]) if c else None
    return _FH6_COLOUR[rel]


def fixed_paint_options(cfg, mats):
    """FH6's paints of one fixed colour on a part (its calibrated factory paints, the older special paints: a mod
    car's steering wheel buttons and plate): FH2's metallic painted metal in that colour, which is the FH6 library
    material's own (no MatI sets it). They came out satin chrome or black plastic."""
    import fh6_model as fm
    out = []
    for name, path, _ in mats:
        full = fm.norm_material(path)
        c = fh6_library_colour(cfg, full) if any(w in full for w in FIXED_PAINT) else None
        if c and f'{path}=' not in ' '.join(out):
            out += ['--material', f'{path}=basematerials/metalpainted_metalic_001.materialbin']
        if c:
            out += ['--param', f'{name}=@colour:{c[0]:.6f},{c[1]:.6f},{c[2]:.6f}']
    return out


def painted_options(mats):
    """FH6's painted metal is coloured in its MatI; where it's black (most of a car's), FH2's black paint (the map's
    stand-in renders a fixed colour whatever the car's)."""
    out = []
    for name, path, data in mats:
        if path.endswith('paint/paintedmetal.materialbin'):
            c = colour6(data)
            if c is not None and max(c) < 0.12:
                out += ['--material', f'@{name}=basematerials/blkpaint.materialbin']
    return out


# FH6 colours a part in its MatI, and a stand-in is a stock FH2 MatI with its material's own colour: a cream plastic
# came out black, a gold anodised metal grey, a grey painted metal red (fh6_model.carry_surface()'s notes). FH6's
# car_standard, from its compiled shader: base colour = saturate(tint x multiplier x base picture), then
# lerp(that, the base picture, x * (1 - w)) with w = (1 - 2 metal) * y + metal, (x, y) its tint mode and metal its
# RoughMetalAO picture's green: mode (1, 1), the default, tints what isn't metal; (1, 0), anodised metal's, tints the
# metal; (0, .) tints all. car_standard_fabric has no tint mode (taken as tinting all). The pictures are the
# library's tiling ones (flat grey for plastic and paint, a grain's or a weave's), so their mean stands for them; a
# MatI reading a picture of the car's own is a painted texture, and is left alone.
SURFACE_SHADERS = ('car_standard', 'car_standard_fabric')
SURFACE_OUT = ('/glass/', '/lamp/', '/badge/', '/label/', '/detail/', '/carpaint', '/plates/', '/specialcase/', '/wheel/',
               '/brake/', '/tire', '/carbonfiber/', '/trafficvehicle/')
TINT_MULTIPLIER6, TINT_MODE6, BASE_PICTURE6, RMAO_PICTURE6 = 0x6b242133, 0x5ea395a8, 0x85e937a9, 0x8d9c56ef
_PICTURE6 = {}


def picture6_mean(cfg, path, srgb):
    """The mean (r, g, b), 0 to 1, of an FH6 library picture a MatI names, from a small mip; made linear when `srgb`
    (a base colour picture). None for a picture that isn't the library's, isn't there or can't be read."""
    import numpy as np
    import swatchbin
    p = norm(path).lower()
    if '/_library/textures/' not in p:
        return None
    if 'zip' not in _PICTURE6:
        z = zipfile.ZipFile(os.path.join(cfg['fh6'], 'media', 'cars', '_library', 'Textures.zip'))
        _PICTURE6['zip'] = (z, {norm(n).lower().split('/')[-1]: n for n in z.namelist()})
    z, names = _PICTURE6['zip']
    leaf = p.split('/')[-1]
    if (leaf, srgb) not in _PICTURE6:
        mean = None
        sw = z.read(names[leaf]) if leaf in names else fh6_library_texture(cfg, leaf)  # else Motorsport's own
        if sw is not None:
            try:
                hd = swatchbin.fh6_header(sw)
                mip = max([m for m in range(hd['mips']) if max(hd['w'], hd['h']) >> m >= 8] or [0])
                px = np.asarray(swatchbin.decode_fh6_image(sw, mip).convert('RGB')).astype(np.float64) / 255.0
                if srgb:
                    px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
                mean = tuple(float(x) for x in px.reshape(-1, 3).mean(0))
            except Exception:  # a format the reader hasn't got: the part keeps its stand-in's colour
                mean = None
        _PICTURE6[(leaf, srgb)] = mean
    return _PICTURE6[(leaf, srgb)]


ROUGH_SHIFT6 = 0x4e282123  # Roughness_Shift_floatVal: added to the RoughMetalAO picture's red
# FH6's placeholder RoughMetalAO pictures (pg_rmao_default, red 0 or 1): its older ports set each part's roughness as
# the shift over one (64 MatIs on about 35 cars: the Cayman WTAC's plastic 0 + 0.5). One with no shift is no reading:
# the Cayman's roll cage cloth (the only one in FH6) came out gloss 1.0, a mirror (2026-12-12)
PLACEHOLDER_RMAO6 = 'pg_rmao_default'
GLOSS_POWER2 = 13.684211  # FH2's car shaders light with a power of 8 x 2^(this x gloss)


def shifted6(rough, shift):
    """FH6's roughness with a part's Roughness_Shift. Its shader (car_standard, 767-787 of the listing in
    metal\\fh6-metal-shader.md) blends: s > 0 gives lerp(R, 1, s), s < 0 gives R x (1 + s). The first form of
    this carry added the two, which overshoots both ways (R 0.5 with +0.3 is 0.65, not 0.8; with -0.3 it is 0.35,
    not 0.2): 52 % of FH6's car_standard MatIs set a shift. On since 2026-12-15; with FH2_FH6_ROUGHNESS=0,
    the sum, as before."""
    if os.environ.get('FH2_FH6_ROUGHNESS', '1').strip() == '0':
        return rough + shift
    return rough + (1.0 - rough) * shift if shift > 0 else rough * (1.0 + shift)


def fh2_gloss(rough):
    """FH2's gloss for an FH6 roughness: the one whose highlight is as wide (fh6_model.carry_surface()'s notes)."""
    import math
    r = min(1.0, max(0.05, rough))
    return min(1.0, max(0.0, math.log2(max(2.0 / r ** 4 - 2.0, 8.0) / 8.0) / GLOSS_POWER2))


def is_stitch6(path):
    """Whether an FH6 material is stitching: the library's detail/stitch_ch1, or a car's own (stiches/por_stitch_...)."""
    return bool(re.search(r'stit?ch', path.split('_fmnext/')[-1]))


# A lamp lens's pattern (fh6_model.carry_lens() has the whole story): an FH6 lens MatI names a pattern picture of
# FH6's library and how often it repeats; FH2's library has the picture each was remade from (fh6_lens_patterns.csv,
# beside this file: the FH6 picture, FH2's normal and opacity pictures, and on how many of the lenses both games
# have they go together; made by comparing the two games' own cars, 124 pictures). A picture the table hasn't got
# that FH2's library has under its own name (gls_ridges_018_nrml_<suffix>: one gls_ridges_018_nrml_<guid> and one
# gls_ridges_018_opac_<guid>) is that one: the same-named ones in the table go with themselves on all but a few.
LENS_NORMAL6, LENS_NORMAL6B, LENS_DEPTH6, LENS_DEPTH6B = 0x8811ecc1, 0xf9e8078d, 0x84949bfa, 0xcd6b029b
LENS_U6, LENS_V6, LENS_TURN6 = 0x19a7d8f1, 0x4a3d8375, 0x8b7343ab
LENS_COLOUR6 = 0x1f0bba20  # BaseColorColorParam: a reflector's colour
LENS_LIT6 = 0xcfacf156  # Emissive_SwitchBool: the lens glows (a light guide), so its stand-in stays as it is
LENS_SHADERS6 = ('car_glass_detailed', 'car_reflector')
LENS_FLAT6 = ('defaultch1_nrml', 'defaultch2_nrml', 'flat_texture_nrml', 'defaultshader')
_LENS = {}


def lens_table(cfg):
    """({FH6 pattern picture: (FH2 normal picture, FH2 opacity picture)}, {FH2 library picture: its path in
    Textures.zip}), the pictures' file names in lower case without .swatchbin."""
    import csv
    if 'table' not in _LENS:
        with zipfile.ZipFile(os.path.join(cfg['fh2'], 'media', 'cars', '_library', 'Textures.zip')) as z:
            have = {norm(n).lower().split('/')[-1][:-len('.swatchbin')]: norm(n) for n in z.namelist()
                    if n.lower().endswith('.swatchbin')}
        table = {}
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fh6_lens_patterns.csv'), encoding='utf-8') as f:
            for row in csv.DictReader(f):
                if row['fh2_normal'] in have and row['fh2_opacity'] in have:
                    table[row['fh6_picture']] = (row['fh2_normal'], row['fh2_opacity'])
        _LENS['table'] = (table, have)
    return _LENS['table']


def lens_pattern(cfg, picture):
    """FH2's (normal, opacity) library pictures, as game paths, for an FH6 lens pattern picture (a file name), or
    None where FH2's library has none that is known to be it."""
    table, have = lens_table(cfg)
    leaf = norm(picture).lower().split('/')[-1]
    leaf = leaf[:-len('.swatchbin')] if leaf.endswith('.swatchbin') else leaf
    pair = table.get(leaf)
    if not pair and '_nrml_' in leaf:
        word = leaf.split('_nrml_')[0]
        same = [[n for n in have if n.startswith(word + kind)] for kind in ('_nrml_', '_opac_')]
        pair = (same[0][0], same[1][0]) if len(same[0]) == 1 and len(same[1]) == 1 else None
    if not pair:
        return None
    return tuple('Game:\\Media\\cars\\_library\\textures\\' + have[n].replace('/', '\\') for n in pair)


# A pattern the table and FH2's library haven't got (257 of FH6's lens pattern pictures, on 467 of its 705 cars) is
# made into the pack from FH6's own picture. Its normal picture is FH2's kind as it is: on the 26 patterns both games
# have under the old names, FH6's X and Y are FH2's (correlation 1.00, no flip), both BC5. FH2's glass wants an
# opacity picture with it, which FH6's shader doesn't read, but FH6's library still has one for about half of them,
# under the pattern's name (ridges_089_alpha_*, rectangles_040_opac_*): on the patterns both games have that picture
# is FH2's opacity picture (correlation 1.00 on 20 of 24). Where FH6 has none (its newer patterns: reflector_cube,
# squares_001_updated), the opacity is made from the normal: its slope, steepest facets opaque and flats clear. That
# one is a guess at how FH6's glass looks (it bends the light where the pattern is steep; FH2's glass can only be
# more or less see-through), and FH2's own opacity pictures follow the slope on most patterns but not all.
LENS_ROLE6 = re.compile(r'_(?:nrml|normal)_(?:[a-z0-9]{7}|[0-9a-f-]{36})\.swatchbin$')


def fh6_library_names(cfg):
    """{file name in lower case: zip entry} of FH6's library pictures (media/cars/_library/Textures.zip); with
    Forza Motorsport's own beside them while a car of its own is made (fm_library_pictures(): read them by name
    with fh6_library_texture(), which knows both)."""
    fh6_library_texture(cfg, '')
    more = fm_library_pictures(cfg)[1]
    if not more:
        return _PICTURE6['zip'][1]
    if 'both' not in _PICTURE_FM:
        _PICTURE_FM['both'] = {**more, **_PICTURE6['zip'][1]}
    return _PICTURE_FM['both']


def lens_picture(cfg, z6, leaf, media, base, made, glass=True, turn=0):
    """The plan for one FH6 lens pattern picture made into the pack (made: {picture: plan}, one for the car), or None
    where the picture isn't the car's or the library's or can't be read. The plan: where its normal picture is (a path
    in the car's zip, or lib:<file>), its opacity picture likewise (None: made from the slope), and the two FH2 maps'
    places in the pack, in the car's Textures/Lenses under the base car's name (make_car_pack renames them with the
    rest), each with a GUID of its own. `glass`: a glass reads it, so its opacity map is wanted (a reflector reads
    the normal map alone: a picture only reflectors use gets none). `turn`: 90, 180 or 270 for a copy turned so (a
    reflector's, which FH2 can't turn: lens_options(); a square picture only), a picture of its own in the plan."""
    import swatchbin
    name = leaf if leaf.endswith('.swatchbin') else leaf + '.swatchbin'
    key = f'{name}@{turn}' if turn else name
    if key in made:
        if made[key] and glass:
            made[key]['glass'] = True
        return made[key]
    if ('entries', z6.filename) not in _LENS:
        _LENS[('entries', z6.filename)] = {norm(n).split('/')[-1].lower(): n for n in z6.namelist()}
    entries, lib = _LENS[('entries', z6.filename)], fh6_library_names(cfg)

    def find(n):
        return norm(entries[n]) if n in entries else 'lib:' + n if n in lib else None
    src = find(name)
    try:
        hd = swatchbin.fh6_header(z6.read(entries[name]) if name in entries else fh6_library_texture(cfg, name))
    except (ValueError, struct.error, KeyError, TypeError):
        src = None
    if not src or (turn and hd['w'] != hd['h']):
        made[key] = None
        return None
    m = LENS_ROLE6.search(name)
    word = name[:m.start()] if m else None
    mates = sorted((n for n in list(entries) + list(lib) if word and re.match(re.escape(word) + r'_(alpha|opac)_', n)),
                   key=lambda n: (n not in entries, '_alpha_' not in n, n))
    item = {'pic': name, 'normal': src, 'opacity': find(mates[0]) if mates else None,
            'w': hd['w'], 'h': hd['h'], 'fmt': hd['fmt'], 'glass': bool(glass), 'turn': int(turn)}
    clean = re.sub(r'[^A-Za-z0-9_]', '_', word or name[:-len('.swatchbin')]) + (f'_T{turn}' if turn else '')
    for kind in ('nrml', 'opac'):
        g = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-lens/{media}/{key}/{kind}'.lower())
        ent = f'Textures/Lenses/Swatches/{base}_{clean}_{kind.upper()}_{g}.swatchbin'
        item[kind] = {'entry': ent, 'guid': str(g),
                      'path': 'Game:\\Media\\cars\\' + base.lower() + '\\' + ent.lower().replace('/', '\\')}
    made[key] = item
    return item


# FH6's lens glass reads no opacity picture: its pattern only bends the light (the T.50's honeycomb tail lamp
# centres are a faint pattern on a pale disc). FH2's patterned glass draws its opacity picture's light parts as
# frosted glass, so at full strength the T.50's honeycomb lines were drawn solid (2026-12-12). A clear lens (no tint,
# or white) takes its pattern's opacity at this strength instead, a picture of its own in the pack; a tinted lens
# keeps it whole, as the glass's colour may go with it.
LENS_SOFT = 0.35


def soft_lens(cfg, made, car, opac, src=None):
    """The game path of a softened copy (LENS_SOFT) of a lens's opacity picture, made into the pack: `opac` a library
    picture's game path, or `src` the made picture (lens_picture()) whose opacity it softens. None where it can't
    be (no `made`, or a library picture the table hasn't got)."""
    if made is None or car is None:
        return None
    if src is not None:
        key = f'soft:{src["pic"]}@{src.get("turn", 0)}'
        base = {k: src[k] for k in ('normal', 'opacity', 'w', 'h', 'fmt')}
        word = src['pic']
    else:
        _, have = lens_table(cfg)
        leaf = opac.replace('\\', '/').split('/')[-1].lower()
        leaf = leaf[:-len('.swatchbin')] if leaf.endswith('.swatchbin') else leaf
        if leaf not in have:
            return None
        key, base, word = f'soft:{leaf}', {'fh2_opacity': have[leaf]}, leaf
    if key not in made:
        clean = re.sub(r'[^A-Za-z0-9_]', '_', word.split('_opac_')[0].split('_nrml_')[0])[:48] + '_SOFT'
        g = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-lens/{car[0]}/{key}/opac'.lower())
        ent = f'Textures/Lenses/Swatches/{car[1]}_{clean}_OPAC_{g}.swatchbin'
        made[key] = {**base, 'pic': word, 'soft': LENS_SOFT, 'glass': True, 'turn': 0,
                     'opac': {'entry': ent, 'guid': str(g),
                              'path': 'Game:\\Media\\cars\\' + car[1].lower() + '\\' + ent.lower().replace('/', '\\')}}
    return made[key]['opac']['path']


# the inner parts of a lamp FH6 lights through its glass: its bulbs and coloured inserts, not the clear cover over them
LIT_GLASS_NAME = re.compile(r'bulb|incandescent|colou?red', re.I)


def _light6(d):
    """The light code an FH6 (or Forza Motorsport) MatI sets, or None."""
    import fh6_model as fm
    return fm.source_light_code(d)


def _glass_glows(d):
    """Whether an FH6 glass MatI glows by its light: a glow colour, and its EmissiveOnOff (fh6_model.GLOW6) not off
    (0 on the T.50's turn signal inserts, which set a colour all the same)."""
    import fh6_model as fm
    k = fm._fh6_find(d, fm.GLOW6)
    if k >= 0 and struct.unpack_from('<i', d, fm._fh6_at(d, k))[0] == 0:
        return False
    return max((fm._fh6_float4(d, fm.COLOUR6) or (0, 0, 0))[:3]) >= 0.05


def dark_lamp_codes(mats6):
    """FH6's light codes the car lights only through lamp glass: a glass MatI (_fmnext/glass/, glass_detailed_ch1 and
    the like) that sets the code and a glow colour, and no lamp MatI (_fmnext/lamp/) anywhere in the car that sets it.
    FH6's glass glows by its light; FH2's doesn't, and the converter made lamps of lamp MatIs alone, so those lights
    never lit (the T.50's tail lamps, code 32: only its centre brake lamp has a lamp MatI). Of 705 FH6 cars, a
    function so in 133: turn signals 63, reverse 21, tail 14, brake 11 (lamp-glass, 2026-12-11)."""
    import fh6_model as fm
    lit, glass = set(), set()
    for ms in mats6.values():
        for _, path, d in ms:
            code = _light6(d)
            if code is None:
                continue
            if path.startswith('_fmnext/lamp/'):
                lit.add(code)
            elif path.startswith('_fmnext/glass/') and _glass_glows(d):
                glass.add(code)
    return glass - lit


SIDE_SWAP = {'l': 'r', 'L': 'R', 'r': 'l', 'R': 'L'}


def unlit_turn_lamps(mats6):
    """The CRC-32s of the turn signal MatIs (FH6's 70 or 72) FH6 never lights: in a left and right pair of models (one
    named with the other's side letter), a MatI whose twin of the same name is another light, on the side with more
    turn signals. FH6 shows no turn signals, and puts their code on lamps it keeps dark: the Panda's right rear fog
    lamp (its left twin is the reverse), the MC12's left reverse, the Megane R26.R's left rear fog, the ATS-V's
    tl_Unlit. Over FH6's 705 cars, 43 MatIs on 34 (2026-12-11). A pair whose names are only swapped (the
    Beat's bulbs) has as many each side, and is left. FH2 blinks them (EO): fh6_model makes them its 70, never lit."""
    import zlib
    key = {p.replace('\\', '/').lower(): p for p in mats6}
    out = set()
    for p, ms in mats6.items():
        d, _, b = p.replace('\\', '/').lower().rpartition('/')
        twins = {key[t] for i, ch in enumerate(b) if ch in SIDE_SWAP
                 for t in [f'{d}/{b[:i]}{SIDE_SWAP[ch]}{b[i + 1:]}'] if t in key}
        if len(twins) != 1:
            continue
        mine = {n: _light6(x) for n, _, x in ms}
        theirs = {n: _light6(x) for n, _, x in mats6[twins.pop()]}
        if sum(c in (70, 72) for c in mine.values()) <= sum(c in (70, 72) for c in theirs.values()):
            continue
        out |= {zlib.crc32(x) & 0xffffffff for n, _, x in ms
                if mine[n] in (70, 72) and theirs.get(n) is not None and theirs[n] not in (70, 72)}
    return out


def tail_glow_lamps(z6, mats6):
    """The CRC-32s of the brake lamp MatIs (FH6's 0) of each lamp model FH6 shows its tail lights on only by their
    glows: Lights.bin hangs tail glows (32 or 69) on the model, and none of its lamps, nor any glass of it that glows,
    follows 32 or 69. FH6's large soft glows cover such a lamp, so with the tail lights on it looks lit; FH2's glows
    are small (fh6_lights.led_rows()), and the lamp showed as a few red dots on a dark face (the M2 Competition's, seen
    in game 2026-12-16). FH2's own tail lamps light their face with the tail lights at 0.3 and the brakes at full:
    light 69 (Offset_TailBrakeLight in DefaultLightControllers.xml, max(0.3 headlights, brake)), on 295 of the tail
    lamp MatIs of a third of FH2's cars. fh6_model makes these its 69. Over FH6's 705 cars, 20 tail lamp models on 11
    (the M2 Competition, Z4 M Coupe, i8, Shelby GT500, XJ220 S, 911 GT3 and others; 2026-12-16)."""
    import zlib
    import fh6_lights as fl
    try:
        b = z6.read(zip_path(z6, 'Lights.bin'))
        if fl.is_fm_lights(b):
            b = fl.fm_lights_as_fh6(b)[0]
        L = fl.parse_lights(b)
    except Exception:  # noqa: BLE001 - no Lights.bin, or not one these tools read: lamps as they are
        return set()
    tail = {fl.model_name(L.attachments[x.attach].path) for x in L.lights
            if x.type in (32, 69) and 0 <= x.attach < len(L.attachments)}
    out = set()
    for p, ms in mats6.items():
        if p.replace('\\', '/').split('/')[-1].lower() not in tail:
            continue
        lamps = [(d, _light6(d) or 0) for _, path, d in ms if '_fmnext/lamp/' in (path or '').lower()]
        glass = {_light6(d) for _, path, d in ms if '_fmnext/glass/' in (path or '').lower() and _glass_glows(d)}
        codes = {c for _, c in lamps}
        if 0 in codes and not codes & {32, 69} and not glass & {32, 69}:
            out |= {zlib.crc32(d) & 0xffffffff for d, c in lamps if c == 0}
    return out


def tail_brake_options(mats, tb):
    """--tail-brake for each of these MatIs tail_glow_lamps() found."""
    import zlib
    return [x for _, _, d in mats if zlib.crc32(d) & 0xffffffff in tb
            for x in ('--tail-brake', f'{zlib.crc32(d) & 0xffffffff:08x}')]


def unlit_options(mats, unlit):
    """--unlit for each of these MatIs unlit_turn_lamps() found."""
    import zlib
    return [x for _, _, d in mats if zlib.crc32(d) & 0xffffffff in unlit
            for x in ('--unlit', f'{zlib.crc32(d) & 0xffffffff:08x}')]


def lit_glass_options(mats, dark):
    """For each of these MatIs that glows as part of a lamp whose light FH6 shows only through glass (dark:
    dark_lamp_codes(); _glass_glows()), with its CRC-32:
     --lit-glass: one named as a bulb or a coloured insert (LIT_GLASS_NAME; 395 bulbs and 245 coloured inserts in
       FH6's lamps): fh6_model makes it a lamp of the base car's (lamp_mati(), FH6's code and colour);
     --lit-lens: any other, a lens FH6 lights itself (the T.50's tail lamp rings, its light 69; only its bulbs behind
       them lit, the lamps were dim, 2026-12-11): fh6_model makes it FH2's own lit lens (lit_lens_mati()), clear
       and glowing in FH6's colour by that light. Over a third of FH6's cars: 119 lenses on 56 of 235."""
    import zlib
    out = []
    import fh6_model as fm
    for name, path, d in mats:
        if path.startswith('_fmnext/glass/') and _light6(d) in dark and _glass_glows(d):
            if LIT_GLASS_NAME.search(name):
                out += ['--lit-glass', f'{zlib.crc32(d) & 0xffffffff:08x}']
            elif fm.tint_name(*(fm._fh6_float4(d, fm.COLOUR6) or (1.0, 1.0, 1.0))[:3]):
                # a red or amber lens (tail, brake, turn) only: a white one is a headlamp's cover, and lit (the
                # T.50's, its light 15) the covers showed red round its projectors (2026-12-11); they stay glass
                out += ['--lit-lens', f'{zlib.crc32(d) & 0xffffffff:08x}']
    return out


def lens_options(cfg, mats, notes=None, made=None, z6=None, car=None):
    """FH6's own pattern for each lens MatI, for fh6_model.py to set on a patterned stand-in: --lens <the MatI's
    CRC-32>=<FH2's normal picture>|<its opacity picture>|<u>,<v>|<turn>|<a reflector's colour, else ->, or =flat for a
    lens with no pattern (the library's flat default, or a depth of 0) that doesn't glow. A pattern FH2's library has
    no known match for is made into the pack from FH6's own picture (lens_picture(); `made`: the car's such
    pictures, `z6` its zip, `car` its (media name, base car)), and without those left to the stand-in (and noted).
    A reflector with a pattern (fh6_model.carry_lens() has why) is given FH2's own reflector for its stand-in
    (--material @<its name>=..., which a stand-in named for it later in the options wins over), FH6's own normal
    picture (FH2's of the same name, else made into the pack: the table's pictures are other drawings of a pattern,
    with other numbers of cells across), FH6's tiling and its colour; one with no pattern, or whose picture can't
    be had, keeps the map's stand-in and is given its colour alone, as before. FH2's reflector can't turn its
    pattern as FH6's does (UV_Orientation): for a quarter turn or two or three the picture is made turned, and for
    one or three the tiling's U and V change places (FH6 tiles the turned picture: its ridged reflectors keep the
    big number in the same place turned or not); another angle is left, with a note."""
    import zlib
    import fh6_badges as fb
    import fh6_model as fm
    out, seen, lost = [], set(), set()
    metal = {}  # the reflector MatIs (by CRC-32) to stand on FH2's own reflector: (that --lens, the old one)
    can_metal = bool(first_donor(cfg, [fm.REFLECTOR]))
    for name, path, data in mats:
        key = zlib.crc32(data) & 0xffffffff
        if key in seen or not path.startswith(('_fmnext/glass/glass_detailed', '_fmnext/reflector/')):
            continue
        seen.add(key)
        try:
            shader, lib = fb._fh6_material(cfg['fh6'], path)
            if shader not in LENS_SHADERS6:
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}
            pic = (eff.get(LENS_NORMAL6) or eff.get(LENS_NORMAL6B) or (0, ''))[1]
            leaf = norm(pic).lower().split('/')[-1] if isinstance(pic, str) else ''
            depth = (eff.get(LENS_DEPTH6) or eff.get(LENS_DEPTH6B) or (2, 1.0))[1]
            u, v, turn = (float((eff.get(h) or (2, d))[1]) for h, d in ((LENS_U6, 1.0), (LENS_V6, 1.0), (LENS_TURN6, 0.0)))
        except Exception:  # a MatI or material not as expected: the lens keeps its stand-in's pattern
            continue
        flat = not leaf or leaf.startswith(LENS_FLAT6) or depth == 0
        reflector = shader == 'car_reflector'
        own = None  # a reflector's own normal picture, as a game path
        if reflector and not flat and can_metal:
            table, have = lens_table(cfg)
            word = leaf[:-len('.swatchbin')] if leaf.endswith('.swatchbin') else leaf
            same = [x for x in have if '_nrml_' in word and x.startswith(word.split('_nrml_')[0] + '_nrml_')]
            quarter = int(round(turn)) % 360 if abs(turn - round(turn)) < 1e-3 and int(round(turn)) % 90 == 0 else 0
            item = lens_picture(cfg, z6, leaf, car[0], car[1], made, False, quarter) if quarter and made is not None else None
            if item:
                own, turn = item['nrml']['path'], 0.0
                u, v = (v, u) if quarter in (90, 270) else (u, v)
            elif len(same) == 1:
                own = 'Game:\\Media\\cars\\_library\\textures\\' + have[same[0]].replace('/', '\\')
            elif made is not None:
                item = lens_picture(cfg, z6, leaf, car[0], car[1], made, glass=False)
                own = item['nrml']['path'] if item else None
        pair = None if flat or own else lens_pattern(cfg, leaf)
        made_item = None
        if not flat and not pair and not own and made is not None and not reflector:
            item = lens_picture(cfg, z6, leaf, car[0], car[1], made)
            pair = (item['nrml']['path'], item['opac']['path']) if item else None
            made_item = item
        if not flat and not pair and not own:
            lost.add(leaf[:-len('.swatchbin')] if leaf.endswith('.swatchbin') else leaf)
        if reflector and own:
            c = (eff.get(LENS_COLOUR6) or (1, (1.0, 1.0, 1.0, 1.0)))[1]
            old = lens_pattern(cfg, leaf) or ('-', '-')
            metal[key] = (f'{key:08x}={own}|-|{u:g},{v:g}|{turn:g}|{c[0]:.4f},{c[1]:.4f},{c[2]:.4f}',
                          f'{key:08x}={old[0]}|{old[1]}|-|0|{c[0]:.4f},{c[1]:.4f},{c[2]:.4f}', turn)
        elif reflector:
            # its colour whatever its pattern, and its tiling left the stand-in's (fh6_model.carry_lens())
            c = (eff.get(LENS_COLOUR6) or (1, (1.0, 1.0, 1.0, 1.0)))[1]
            pair = pair or ('-', '-')
            out += ['--lens', f'{key:08x}={pair[0]}|{pair[1]}|-|0|{c[0]:.4f},{c[1]:.4f},{c[2]:.4f}']
        elif flat and not (eff.get(LENS_LIT6) or (3, 0))[1]:
            out += ['--lens', f'{key:08x}=flat']
        elif pair:
            tint = (eff.get(fm.TINT6) or (1, (1.0, 1.0, 1.0, 1.0)))[1]
            if pair[1] != '-' and isinstance(tint, (tuple, list)) and min(tint[:3]) > 0.9:
                pair = (pair[0], soft_lens(cfg, made, car, pair[1], made_item) or pair[1])
            out += ['--lens', f'{key:08x}={pair[0]}|{pair[1]}|{u:g},{v:g}|{turn:g}|-']
    for leaf in sorted(lost):
        note = f'lens pattern {leaf}: FH2\'s library has none known to be it, so the stand-in\'s own pattern'
        if notes is not None and note not in notes:
            notes.append(note)
    # The stand-in is named by the FH6 material where every MatI of it here is such a reflector, else by the MatI's
    # name where every MatI of that name is (an old car's MatIs keep FH2's names: gls_patternch1_005 is a reflector
    # in one model and can be a lamp's glass in the next); a reflector neither covers goes the old way.
    paths, names = {}, {}
    for name, path, data in mats:
        k = zlib.crc32(data) & 0xffffffff
        paths.setdefault(path, set()).add(k)
        names.setdefault(name, set()).add(k)
    by_path = {q for q, ks in paths.items() if ks <= set(metal)}
    by_name = {q for q, ks in names.items() if ks <= set(metal)}
    told = set()
    for name, path, data in mats:
        k = zlib.crc32(data) & 0xffffffff
        if k not in metal:
            continue
        if path in by_path or name in by_name:
            what = path if path in by_path else '@' + name
            out += ['--material', f'{what}={fm.REFLECTOR}'] if what not in told else []
            out += ['--lens', metal[k][0]] if k not in told else []
            if metal[k][2] % 360 and notes is not None and k not in told:
                note = (f'reflector {name}: FH6 turns its pattern {metal[k][2]:g} degrees, which FH2\'s reflector '
                        'can\'t: it lies as it is drawn')
                notes += [note] if note not in notes else []
            told |= {what, k}
        elif k not in told:
            out += ['--lens', metal[k][1]]
            told.add(k)
            note = (f'reflector {name}: another MatI has its name and its material, so its stand-in can\'t be named: '
                    'the map\'s, with its own pattern')
            if notes is not None and note not in notes:
                notes.append(note)
    return out


def surface_options(cfg, mats, local=None, over=None):
    """FH6's own colour and gloss for each MatI its shader colours by a tint (see above), for fh6_model.py to set on
    the stand-in: --surface <the MatI's key>=<r>,<g>,<b>,<1 for a metal>,<gloss>. The colour is "-,-,-" for a metal
    FH6 leaves untinted, the gloss "-" where FH6's roughness can't be told (a picture of the car's own). `local`: the
    car's own materials (local_materials()), whose parameters stand in the library material's place. Stitching
    (is_stitch6()) gets its colour alone: its tint, over a white thread where the picture is the car's own. `over`:
    default_overrides(), whose tint for a MatI is its tint."""
    import zlib
    import fh6_badges as fb
    import fh6_model as fm
    out, seen = [], set()
    for name, path, data in mats:
        # not CRC-32: the E46 M3's rough rim face (shift +0.3) has its polished lip's CRC, and took its gloss
        key = fm.mati_key(data)
        stitch = is_stitch6(path)
        if key in seen or not path.startswith('_fmnext/') or (not stitch and any(w in '/' + path for w in SURFACE_OUT)):
            continue
        if (over or {}).get(name, {}).get('paint') and not any(w in '/' + path for w in SURFACE_OUT):
            continue  # repainted by its zone (override_options()): not FH6's own tint
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(cfg['fh6'], path)
            if shader not in SURFACE_SHADERS:
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}
        except Exception:  # a MatI or material not as expected: the part keeps its stand-in's colour
            continue
        if (over or {}).get(name, {}).get('tint'):
            eff[DIFFUSE6] = (1, tuple(over[name]['tint']) + (1.0,))
        if DIFFUSE6 not in eff:
            continue
        tint, mult = eff[DIFFUSE6][1][:3], eff.get(TINT_MULTIPLIER6, (2, 1.0))[1]
        pic = picture6_mean(cfg, eff[BASE_PICTURE6][1], True) if BASE_PICTURE6 in eff else None
        rmao = picture6_mean(cfg, eff[RMAO_PICTURE6][1], False) if RMAO_PICTURE6 in eff else None
        if stitch:
            c = [min(1.0, max(0.0, t * mult * p)) for t, p in zip(tint, pic or (1.0, 1.0, 1.0))]
            out += ['--surface', f'{key:08x}={c[0]:.4f},{c[1]:.4f},{c[2]:.4f},0,-']
            continue
        if rmao is None:
            continue
        metal = rmao[1]
        gloss = f'{fh2_gloss(shifted6(rmao[0], eff.get(ROUGH_SHIFT6, (2, 0.0))[1])):.4f}'
        if PLACEHOLDER_RMAO6 in eff[RMAO_PICTURE6][1].lower() and not eff.get(ROUGH_SHIFT6, (2, 0.0))[1]:
            gloss = '-'  # a placeholder with no shift (see PLACEHOLDER_RMAO6): the stand-in's own gloss
        x, y = eff.get(TINT_MODE6, (0, (0.0, 0.0, 0.0, 0.0)))[1][:2]
        untinted = min(1.0, max(0.0, x * (1.0 - ((1.0 - 2.0 * metal) * y + metal))))
        if pic is None or (metal > 0.5 and untinted > 0.5):
            out += ['--surface', f'{key:08x}=-,-,-,{int(metal > 0.5)},{gloss}']
            continue
        c = [min(1.0, max(0.0, t * mult * p)) for t, p in zip(tint, pic)]
        c = [a + (p - a) * untinted for a, p in zip(c, pic)]
        out += ['--surface', f'{key:08x}={c[0]:.4f},{c[1]:.4f},{c[2]:.4f},{int(metal > 0.5)},{gloss}']
    return out


# An FH6 car's own materials: the .materialbin files in its zip (258 of FH6's 705 cars have some, 1068 files), which
# its MatIs name as game:\media\cars\<car>\materials\<folders>\<name>. Three sorts:
#  - a newer car's on FH6's own shaders: the 911 GT3 RS's stitching (Materials\Stiches\POR_Stitch_01_Red: car_standard
#    with a red tint and the car's own thread pictures), which is the library's stitch_ch1 with its parameters set in
#    the material, where other cars set them in the MatI. So it gets that one's stand-in, and its parameters go where
#    the library material's would (surface_options()). Such a material is on other things too (the same red one on
#    the GT3 RS's seat belts; its POR_Stitch_02_Red is the red of its perforated seat centres and door fabric), and
#    FH6's MatI names still say what each is, in FH2's library names (BeltR_ID01_seat_belt_002, DoorLF_ID03_stitch_010,
#    seatR_ID01_leather_perforated_001): a MatI named for an FH2 material gets that one (fh2_by_name());
#  - a paint of one colour (car_automotive_paint, carpaint_standard: PaintColorColorParam) on a part: FH2's metallic
#    painted metal in that colour, as the library's fixed paints get (fixed_paint_options());
#  - an older car's, carried from the earlier games under FH2's own library names (basematerials\tailpipe_chrome_002,
#    interiorengine\stitch_009, on the older shaders): FH2's library material of that name.
# fh6_model.py takes such a path as the library's _fmnext/<folders>/<name> (made for a mod car's, whose zips haven't
# got the files); the map has none of them, so each came out its folder's stand-in or black plastic (the GT3 RS's red
# stitching: black plastic strips).
LOCAL_SHADER = re.compile(rb'shaders\\([A-Za-z0-9_]+)\\')
LOCAL_PAINTS = ('car_automotive_paint', 'carpaint_standard')
STITCH6 = '_fmnext/detail/stitch_ch1.materialbin'
FH2_FOLDERS = ('basematerials', 'interiorengine', 'badges', 'wheelmaterials', 'brakes', 'exterior_misc')


def override_options(over, mats, entries, notes):
    """The options for the MatIs in zones FH2 hasn't got (`over`: overrides_for() of the models): one on "nodraw"
    isn't drawn; one on a paint that isn't a cut-out decal (cutout_picture(): the plan gives that its colour) gets
    the paint's colour, a wheel's on its own stand-in, anything else as FH2's metallic painted metal in it (the
    zone's material takes the MatI's place in FH6: the GT3 RS's anodised wing part is red paint; as car paint it
    would be the body's)."""
    out = []
    for name, path, data in mats:
        o = (over or {}).get(name)
        if not o:
            continue
        if o['hide']:
            out += ['--material', f'@{name}=-']
            note = f'{name}: not drawn (its zone, {o["zone"]}, is "nodraw" on the car\'s first colour)'
        elif o['paint'] and not cutout_picture(path, data, entries) and (
                path.startswith(('_fmnext/wheel/', PAINT6_PREFIX)) or
                (path.startswith('_fmnext/') and not any(w in '/' + path for w in SURFACE_OUT))):
            c = o['paint']
            if not path.startswith('_fmnext/wheel/'):
                out += ['--material', f'@{name}=basematerials/metalpainted_metalic_001.materialbin']
            out += ['--param', f'{name}=@colour:{c[0]:.6f},{c[1]:.6f},{c[2]:.6f}']
            note = (f'{name}: the colour of {o["what"]} ({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f}), which the car\'s first '
                    f'colour gives its zone ({o["zone"]})')
        else:
            continue
        if note not in notes:
            notes.append(note)
    return out


def local_materials(z6):
    """{the path matis() gives a MatI on it (_fmnext/<folders>/<name>.materialbin, lower case): (its shader, {hash:
    (type, value)} of its parameters, its file in the zip)} of the FH6 car's own materials."""
    import fh6_badges as fb
    import fh6_model as fm
    out = {}
    for n in z6.namelist():
        p = norm(n).lower()
        if not p.endswith('.materialbin') or 'materials/' not in p:
            continue
        rel = p.split('materials/', 1)[1]
        try:
            blobs = {b['tag']: b for b in fm.read_bundle(z6.read(n))[1]}
            m = LOCAL_SHADER.search(blobs['MATL']['data'])
            params = {h: (k, v) for h, k, v in fb.fh6_mtpr(blobs['MTPR']['data'])}
        except Exception:  # one not as the library's are: as before, its folder's stand-in
            continue
        out[rel if rel.startswith('_fmnext/') else '_fmnext/' + rel] = (m.group(1).decode().lower() if m else None, params, n)
    return out


def fh2_by_name(cfg, name):
    """FH2's library material an FH6 MatI's name names (DoorLF_ID03_stitch_010: interiorengine/stitch_010), when a
    stock MatI of it can be copied: that one, else the one of its name without the number (leather_perforated_001:
    leather_perforated), else its lowest-numbered sibling (stitch_014: stitch_001). None for a name that is no FH2
    material's."""
    stem6 = re.sub(r'^(?:[a-z0-9]+_)?id\d+_', '', name.split('|')[0].strip().lower())
    plain = re.sub(r'_\d+$', '', stem6)
    if not re.fullmatch(r'[a-z][a-z0-9_]{3,}', stem6):
        return None
    exact = [f'{f}/{n}.materialbin' for n in dict.fromkeys((stem6, plain)) for f in ('interiorengine', 'basematerials')]
    pick = first_donor(cfg, exact)
    if not pick and plain != stem6:
        sibling = re.compile(r'(?:interiorengine|basematerials)/' + re.escape(plain) + r'_\d+\.materialbin')
        pick = next(iter(sorted((d for d in donors(cfg) if sibling.fullmatch(d)),
                                key=lambda d: (d.split('/')[-1], d.split('/')[0] != 'interiorengine'))), None)
    return pick


def local_options(cfg, local, mats, notes):
    """A stand-in for each MatI on one of the car's own materials (see above) that the map hasn't got."""
    import fh6_model as fm
    choice, by_folder = map_choices(cfg)
    out, seen = [], set()

    def stand_in(path, pick, why):
        if path not in seen:
            seen.add(path)
            out.extend(['--material', f'{path}={pick}'])
            note = f'{path[len("_fmnext/"):]} (the car\'s own material): {why}, so {pick}'
            if note not in notes:
                notes.append(note)

    for name, path, _ in mats:
        if path not in local or fm.LIB + path in choice:
            continue
        shader, params, _ = local[path]
        rel = path[len('_fmnext/'):]
        folder6, leaf = rel.rpartition('/')[0], rel.split('/')[-1]
        if shader in LOCAL_PAINTS and fm.WHEEL_COLOUR in params:
            c = params[fm.WHEEL_COLOUR][1]
            stand_in(path, 'basematerials/metalpainted_metalic_001.materialbin',
                     f'a paint of one colour ({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f})')
            out.extend(['--param', f'{name}=@colour:{c[0]:.6f},{c[1]:.6f},{c[2]:.6f}'])
            continue
        named = fh2_by_name(cfg, name) if shader in SURFACE_SHADERS else None
        if named:
            out.extend(['--material', f'@{name}={named}'])
            note = f'{name} (on the car\'s own {leaf[:-12]}): FH2\'s {named[:-12]}, by its name'
            if note not in notes:
                notes.append(note)
        if path in seen:
            continue
        if shader in SURFACE_SHADERS:
            if is_stitch6(path) and fm.LIB + STITCH6 in choice:
                stand_in(path, choice[fm.LIB + STITCH6][len(fm.LIB):], 'stitching, as the library\'s stitch_ch1')
                continue
            kind = next((k for w, k in LIBRARY_KINDS if w in rel), None)
            rmao = picture6_mean(cfg, params[RMAO_PICTURE6][1], False) if RMAO_PICTURE6 in params else None
            like = by_folder.get(kind) or choice.get(fm.LIB + ('_fmnext/metal/aluminum.materialbin' if rmao and rmao[1] > 0.5
                                                               else '_fmnext/plastic/plastic.materialbin'))
            if like:
                stand_in(path, like[len(fm.LIB):], f'on FH6\'s {shader}, ' + (f'a {kind} by its name' if kind in by_folder else
                                                   'a metal by its pictures' if rmao and rmao[1] > 0.5 else 'taken as a plastic'))
            continue
        # an older car's, under FH2's own library name: that material, or the one of that name in FH2's other folder
        same = [f'{f}/{leaf}' for f in ((folder6,) if folder6 in FH2_FOLDERS else ()) + ('basematerials', 'interiorengine')]
        pick = first_donor(cfg, same)
        if pick:
            stand_in(path, pick, 'FH2\'s library has it by that name')
    return out


_MAP = {}
_DONORS = {}


def donors(cfg):
    """The FH2 materials (library paths from _library/materials/ on, lower case) some stock model has a MatI of with
    no overrides: what fh6_model.py can copy for a stand-in (cached in the work folder: it reads every stock model)."""
    if 'set' in _DONORS:
        return _DONORS['set']
    import fh6_model as fm
    path = os.path.join(cfg['work'], 'fh2-donors.json')
    zips = sorted(glob.glob(os.path.join(cfg['fh2'], 'media', 'cars', '*.zip')))
    stamp = [len(zips), max((os.path.getmtime(z) for z in zips), default=0)]
    if os.path.isfile(path):
        cached = json.load(open(path, encoding='utf-8'))
        if cached.get('stamp') == stamp:
            _DONORS['set'] = set(cached['materials'])
            return _DONORS['set']
    found = set()
    for zp in zips:
        try:
            z = zipfile.ZipFile(zp)
        except zipfile.BadZipFile:
            continue
        with z:
            for i in z.infolist():
                if not i.filename.lower().endswith('.modelbin'):
                    continue
                try:
                    blobs = fm.read_bundle(z.read(i))[1]
                except Exception:
                    continue
                for b in blobs:
                    if b['tag'] == 'MatI':
                        mp = fm.material_path(b)
                        if mp and mp.startswith(fm.LIB) and mp[len(fm.LIB):] not in found and fm.mtpr_empty(b):
                            found.add(mp[len(fm.LIB):])
    os.makedirs(cfg['work'], exist_ok=True)
    json.dump({'stamp': stamp, 'materials': sorted(found)}, open(path, 'w', encoding='utf-8'))
    _DONORS['set'] = found
    return found


def first_donor(cfg, candidates):
    """The first of the FH2 materials (from _library/materials/ on) a stock MatI can be copied for, or None."""
    have = donors(cfg)
    return next((c for c in candidates if c.lower() in have), None)


def donor_options(cfg, mats, opts, notes):
    """Stand-ins the options and the map give these FH6 MatIs that no stock MatI can be copied for (fh6_model.py
    stops at one), each made the next choice that can: the map's other picks for that FH6 material (most meshes
    first), then its folder's, then FH2's black plastic."""
    import fh6_model as fm
    import zlib
    choice, by_folder = map_choices(cfg)
    have = donors(cfg)
    paths, named, lenses = {}, {}, {}
    for i, o in enumerate(opts[:-1]):
        if o == '--material':
            a, _, b = opts[i + 1].partition('=')
            (named if a.startswith('@') else paths)[a.lstrip('@').lower() if a.startswith('@') else a.lower()] = b
        elif o == '--lens':
            a, _, b = opts[i + 1].partition('=')
            lenses[int(a, 16)] = b
    out = []
    for name, path, data in mats:
        full = fm.norm_material(path)
        if '/_fmnext/' not in full or '/_fmnext/lamp/' in full:
            continue  # FH2's own, or a lamp (a lamp template of its own)
        lens = lenses.get(zlib.crc32(data) & 0xffffffff, '')
        patterned = lens not in ('', 'flat') and not lens.startswith('-')
        mine = '/_fmnext/glass/' in full and name.lower() not in named and path not in paths
        if mine and fm.lens_tint(data) and not patterned:
            continue  # a tinted lamp lens: fh6_model gives it gls_red or gls_amber (a stand-in named here would win
            #           over that: the S15's left tail lamp lens and both indicator lenses came out clear)
        if mine and lens == 'flat' and min((fm._fh6_float4(data, fm.TINT6) or (1.0, 1.0, 1.0))[:3]) > 0.9:
            continue  # a lens with no pattern and no tint: fh6_model gives it gls_clear
        b = named.get(name.lower(), paths.get(path, choice.get(full, '')[len(fm.LIB):] if full in choice else None))
        if b is None or b == '-' or b.startswith(('base:', 'stock:')) or b.lower() in have:
            continue
        alts = [c[len(fm.LIB):] for c in map_alternatives(cfg, full)]
        if mine and fm.lens_tint(data):
            # a red or amber lens with a pattern FH2 has: the map's next patterned glass that can be copied, which
            # fh6_model colours (carry_lens()); with none, its plain gls_red or gls_amber as ever
            pick = first_donor(cfg, [c for c in alts if fm.lens_shader(cfg['fh2'], fm.LIB + c)])
            if pick:
                out += ['--material', f'@{name}={pick}']
            continue
        sub = full.split('/_fmnext/')[1].split('/')[0]
        alts += [by_folder[sub][len(fm.LIB):]] if sub in by_folder else []
        if '/_fmnext/glass/' not in full:
            # not a lamp's: none that glows as it is (anodizedmetal_ch1's next, lbk_litprojector_001, lit roll cages,
            # engine bays and exhausts with the high beams on 45 cars, 2026-12-12)
            alts = [c for c in alts if not fm.glows(cfg['fh2'], fm.LIB + c)]
        pick = first_donor(cfg, alts + ['basematerials/blkplastic_mgl.materialbin'])
        out += ['--material', f'@{name}={pick}']
        note = f'{path}: {b} has no stock MatI to copy, so {pick}'
        if note not in notes:
            notes.append(note)
    return out


_ALTS = {}


def map_alternatives(cfg, full):
    """Every FH2 material the map pairs with an FH6 one, most meshes first."""
    if not _ALTS:
        import csv
        rows = {}
        with open(cfg['map'], newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                rows.setdefault(row['fh6_material'].lower(), []).append((int(row.get('meshes') or 0), row['fh2_material'].lower()))
        for k, v in rows.items():
            _ALTS[k] = [m for _, m in sorted(v, key=lambda x: -x[0]) if m.startswith('game:')]
    return _ALTS.get(full, [])


def map_choices(cfg):
    """({FH6 material: its FH2 stand-in}, {FH6 material folder: the stand-in most of its meshes have}) from the map,
    as fh6_model.py picks them (templates passed over)."""
    if cfg['map'] not in _MAP:
        import collections
        import fh6_model as fm
        choice = fm.stand_ins(cfg['map'], [], cfg['fh2'])
        counts = collections.defaultdict(collections.Counter)
        import csv
        with open(cfg['map'], newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                p6 = row['fh6_material'].lower()
                if '/_fmnext/' in p6 and choice.get(p6) == row['fh2_material'].lower():
                    counts[p6.split('/_fmnext/')[1].split('/')[0]][choice[p6]] += int(row.get('meshes') or 1)
        _MAP[cfg['map']] = (choice, {k: c.most_common(1)[0][0] for k, c in counts.items()})
    return _MAP[cfg['map']]


# words in an FH6 library path outside _fmnext, first match wins, as the map's _fmnext folders (map_choices)
LIBRARY_KINDS = (('litglass', 'glass'), ('plate', 'plates'), ('glass', 'glass'), ('light', 'glass'), ('plastic', 'plastic'),
                 ('screw', 'detail'), ('bolt', 'detail'), ('painted', 'paint'), ('metal', 'metal'), ('fabric', 'fabric'),
                 ('leather', 'leather'), ('rubber', 'rubber'), ('wheel', 'wheel'), ('carbon', 'carbonfiber'), ('wood', 'wood'),
                 ('alumin', 'metal'), ('steel', 'metal'), ('chrome', 'metal'))


# Stand-ins chosen by hand for library materials the map hasn't got. The map was measured on the cars FH2 and FH6
# share, and these are on Forza Motorsport's cars only (docs/forza-motorsport.md, "Materials the map hasn't got").
# Each has a stock FH2 MatI to copy ('-': not drawn). Without an entry a material gets what most of its folder's
# have, which for metal is chrome.
MAP_EXTRA = {
    # a windscreen banner or sun strip seen from inside, where it's in a window or trim model and not a sticker
    # model (12 MatIs of 8 cars): not drawn, as the sticker models' aren't (STICKER6's comment). As its folder's
    # paint it was a panel in the body's colour across the top of the glass, in the cabin
    '_fmnext/carpaint_default/livery_transmissive.materialbin': '-',
    # the steel of Forza Motorsport's library control arms (159 of its cars), in an older library folder FH2 hasn't
    # got: the black paint FH2's own control arms have (their MatI is named steel too). As its kind's commonest it
    # was chrome
    'exterior_metal/metal_rgh_dirty.materialbin': 'basematerials/blkpaint_lgl.materialbin',
    '_fmnext/metal/bronze_ch1.materialbin': 'basematerials/brass_matte.materialbin',          # as metal/bronze
    '_fmnext/metal/magnesium_ch1.materialbin': 'basematerials/magnesium_rgh_001.materialbin',  # as metal/magnesium
    # heat-coloured steel (exhausts, engine parts): FH2's tarnished titanium. By its name and pictures, not seen
    '_fmnext/metal/heat_treated.materialbin': 'basematerials/titanium_tarnished_001.materialbin',
    '_fmnext/metal/heat_treated_2.materialbin': 'basematerials/titanium_tarnished_001.materialbin',
    '_fmnext/wood/wood_ch1.materialbin': 'interiorengine/wood_004.materialbin',                # as wood/wood
    '_fmnext/wheel/wheel_paint.materialbin': 'basematerials/aluminum_rgh_dirty.materialbin',   # as wheel/wheelpaint
    '_fmnext/reflector/glass_reflector.materialbin': 'basematerials/gls_patternch1_005.materialbin',  # as reflector
    # a traffic car's clear glass on a player's car (the Jesko's rear bumper, 4 triangles over a lamp): as
    # glass/glass. As its folder's black plastic it was a solid chip
    '_fmnext/trafficvehicle/clear_glass.materialbin': 'basematerials/gls_clear.materialbin',
}


def disc_materials(name):
    """FH2's disc materials for an FH5 disc material (its file's name) FH2 has no MatI to copy for, nearest first
    (from _library/materials/ on), in rotor_materials()'s order: carbon ceramic before steel, drilled or solid as
    it is, a disc's edge an edge."""
    ceramic, drilled = 'ceramic' in name or 'carbon' in name, 'drill' in name
    if 'edge' in name:
        picks = (['rotor_edgecarbonceramic_001'] if ceramic else []) + ['rotor_edge_001', 'rotor_edge_002']
    else:
        cc = ['rotor_drilledcarbonceramic_001', 'rotor_solidcarbonceramic_001', 'rotor_drilledcarbonceramic_matte_001']
        if not drilled:
            cc[0], cc[1] = cc[1], cc[0]
        picks = (cc if ceramic else []) + (['rotor_drilled_001', 'rotor_drilled_002'] if drilled else []) + \
            ['rotor_solid_001', 'rotor_solid_dull_001', 'rotor_drilled_001']
    return [f'{folder_}/{p}.materialbin' for p in picks for folder_ in ('brakes', 'ambrake')]


def fallback_options(cfg, mats, notes):
    """A stand-in for each FH6 material the map hasn't got (fh6_model.py stops at one): the one most of the map's
    materials in its FH6 folder have (_fmnext/plastic/..., metal/...), else FH2's black plastic."""
    import fh6_model as fm
    choice, by_folder = map_choices(cfg)
    out = []
    for mati_name, path, _ in mats:
        full = fm.norm_material(path)
        if (cfg.get('game') == 'fh5' and full.startswith(fm.LIB) and '/_fmnext/' not in full and full in choice
                and fm.library_material(cfg['fh2'], full) is not None and not first_donor(cfg, [full[len(fm.LIB):]])):
            # FH5's material that FH2 has under the same path, with no stock MatI to copy for it: fh6_model then left
            # FH5's own MatI in the model, bytes in FH5's format that FH2 was never seen to read (the AMC Rebel's
            # carcolors/orangef1 in its boot, the GT-R '17's carcolors/nostripe on a door jamb). A stand-in that has
            # one instead: the map's other picks for it, for a car colour the nearest in colour, else as below
            import fh5_materials
            rel = full[len(fm.LIB):]
            pick = first_donor(cfg, [c[len(fm.LIB):] for c in map_alternatives(cfg, full) if c != full])
            how = 'the map\'s next pick for it'
            if not pick and rel.startswith('carcolors/'):
                pick = fh5_materials.nearest_colour(cfg['fh2'], rel, sorted(d for d in donors(cfg) if d.startswith('carcolors/')))
                how = 'the nearest in colour of FH2\'s car colours that have one'
            if not pick:
                name = rel.split('/')[-1]
                kind = next((k for w, k in LIBRARY_KINDS if w in rel), None)
                pick = first_donor(cfg, [f'basematerials/{name}', f'interiorengine/{name}'] +
                                   ([by_folder[kind][len(fm.LIB):]] if kind in by_folder else []) +
                                   ['basematerials/blkplastic_mgl.materialbin'])
                how = 'FH2\'s of that name or kind, else black plastic'
            out += ['--material', f'{path}={pick}']
            note = f'{path}: FH2 has it, but no stock MatI of it to copy, so {pick} ({how})'
            if note not in notes:
                notes.append(note)
            continue
        if full.startswith(fm.LIB) and '/_fmnext/' not in full and full not in choice:
            # FH6's older library folders (51 MatIs): FH2's own when it has it, else a stand-in. FH2 lacks 33 of them
            # (exterior_plastic/plastic_smooth, screws/screw_028, ...), and a MatI naming a material the game hasn't
            # got may hang the car's loading (the Panda's test 4)
            rel = full[len(fm.LIB):]
            mine = fm.library_material(cfg['fh2'], full) is not None
            if mine and first_donor(cfg, [rel]):
                continue  # a stock FH2 MatI of it is copied (fh6_model)
            if cfg.get('source_game') and rel in MAP_EXTRA and first_donor(cfg, [MAP_EXTRA[rel]]):
                out += ['--material', f'{path}={MAP_EXTRA[rel]}']  # a Motorsport car's, chosen by hand: no note
                continue
            name = rel.split('/')[-1]
            disc = (first_donor(cfg, disc_materials(name)) if cfg.get('game') == 'fh5' and name.startswith('rotor')
                    and rel.split('/')[0] in ('brakes', 'ambrake') else None)
            if disc:
                # FH5's disc FH2 has no MatI to copy for (the solid carbon-ceramic one: the GTA Spano's and the Clio
                # 200 Cup's four discs were black plastic): the nearest of FH2's discs that has one
                out += ['--material', f'{path}={disc}']
                note = (f'{path}: ' + ('no stock FH2 model uses it plain' if mine else 'FH2 hasn\'t got it') +
                        f', so {disc}, the nearest of FH2\'s discs a stock MatI can be copied for')
                if note not in notes:
                    notes.append(note)
                continue
            kind = next((k for w, k in LIBRARY_KINDS if w in rel), None)
            alike = sorted(d for d in donors(cfg) if d.startswith(('basematerials/', 'interiorengine/'))
                           and d.split('/')[-1].replace('_', '') == name.replace('_', ''))  # aluminum_brushed
            pick = first_donor(cfg, [f'basematerials/{name}', f'interiorengine/{name}'] + alike +
                               ([by_folder[kind][len(fm.LIB):]] if kind in by_folder else []) +
                               ['basematerials/blkplastic_mgl.materialbin'])
            out += ['--material', f'{path}={pick}']
            note = f'{path}: ' + ('no stock FH2 model uses it plain' if mine else 'FH2 hasn\'t got it') + f', so {pick}'
            if PLATES_ON[0] and cfg.get('game') == 'fh5' and rel.startswith('plates/'):
                # an FH5 plate's: fh6_model draws none of that folder but those given by name (Model.plate_args_fh5())
                import fh6_badges as fb
                if fb.plate5(rel) or rel == fb.PLATE5_SCREW:
                    note = f'{path}: the number plate\'s, made of FH5\'s own pictures'
                elif 'light' not in name:
                    note = f'{path}: the number plate\'s (its shadow): not drawn'
            if PLATES_ON[0] and cfg.get('game') == 'fm' and rel.startswith('plates/'):
                # a Motorsport plate's: fh6_model draws none of that folder but those given by name
                # (Model.plate_args_fm())
                import fh6_badges as fb
                what = fb.plate_fm(rel)
                if what in ('atlas', 'base', 'screw'):
                    note = f'{path}: the number plate\'s, made of Forza Motorsport\'s own pictures'
                elif what == 'shadow':
                    note = f'{path}: the number plate\'s shadow: not drawn (Forza Motorsport draws none either)'
            if not path:  # FH6's own leftovers: a MatI with a name and nothing else (ErrorShader, shader, pocket2)
                note = f'{mati_name}: an empty MatI (FH6 gives it no material), so {pick}'
            if note not in notes:
                notes.append(note)
            continue
        if full.startswith(fm.GENERAL):  # the game's general library's (debug/boing): fh6_model sees to it
            note = (f'{full[len(fm.GENERAL):]}: a material of the game\'s general library, not the cars\': FH2\'s own '
                    'where it has it, else black plastic')
            if note not in notes:
                notes.append(note)
            continue
        if '/_fmnext/' not in full or full in choice:
            continue
        if full.endswith('/_fmnext/trafficvehicle/car_paint.materialbin'):  # a traffic car's paint (a mod car's body)
            out += ['--material', f'{path}=basematerials/carpaint.materialbin']
            continue
        if full[len(fm.LIB):] in MAP_EXTRA:  # chosen by hand: no note
            out += ['--material', f'{path}={MAP_EXTRA[full[len(fm.LIB):]]}']
            continue
        sub = full.split('/_fmnext/')[1].split('/')[0]
        fh2 = by_folder.get(sub, fm.LIB + 'basematerials/blkplastic_mgl.materialbin')
        out += ['--material', f'{path}={fh2[len(fm.LIB):]}']
        note = f'{path} isn\'t in the material map: {fh2[len(fm.LIB):]} (most of its folder\'s have it)'
        if PLATES_ON[0] and '/_fmnext/plates/platejpn_' in full.lower():  # made of FH6's own pictures (fh6_badges.py)
            note = f'{path}: the number plate\'s, made of FH6\'s own pictures'
        if note not in notes:
            notes.append(note)
    return out


def badge_material(cfg, fh6_media, base, base_mats):
    """FH2's maker's badge for the FH6 car: the base car's own when it's the same make, else the library's first for
    the make, else none (not drawn)."""
    if fh6_media.split('_')[0].lower() == base.split('_')[0].lower():
        for m in sorted(base_mats, key=lambda m: m[3] != 'wheel'):
            if m[1].startswith('badges/') and '_badge_' in m[1]:
                return m[1]
    with zipfile.ZipFile(os.path.join(cfg['fh2'], 'media', 'cars', '_library', 'Materials.zip')) as lib:
        names = sorted(norm(n).lower() for n in lib.namelist()
                       if norm(n).lower().startswith('badges/' + fh6_media.split('_')[0].lower() + '_badge_'))
    return names[0] if names else '-'


# ------------------------------------------------------------------------------------------------------------- bases

def corner_of(t):
    """A carbin place's corner ('lf', 'rr' ...: left is -x, the front +z), or None on the car's middle lines."""
    return ('l' if t[0] < 0 else 'r') + ('f' if t[2] > 0 else 'r') if t[0] and t[2] else None


def wheel_shift(src, base):
    """{corner: (dx, 0, dz)}: the source car's carbin wheel (type 43) at each corner less the base car's (both
    carbin.read()'s, FH2's numbering). FH2 draws the discs, calipers and arms at their carbin entries, and the tyres
    and rims at the corner's spindle bone, which the game puts at a wheel place it works out itself (game+0xf6d0d0),
    but on a corner the car's .gsf animates, where the skeleton and clips pose it (Model.suspension_moves()). The
    wheel locators go with the entries too (locators()). Across and up the game draws them by
    the body's track and the ride height (the Panda's base entries are 19 cm wider, the SVJ's 13 cm off in height,
    both drawn right), so the height is left: the corner models stay level with each other as the base car has them."""
    import carbin
    # shortcut: a 6x6 (FH6's Velociraptor and G63, FH5's Mammoth...) has two wheels at each rear corner and the
    # carbin's last is taken; take the one nearest the base car's wheel if one is ever imported
    w6, w2 = ({corner_of(e['matrix'][12:15]): e['matrix'][12:15] for _, t, e in carbin.all_models(S)
               if t == 43 and corner_of(e['matrix'][12:15])} for S in (src, base))
    return {c: (w6[c][0] - w[0], 0.0, w6[c][2] - w[2]) for c, w in w2.items() if c in w6}


def wheel_side(z):
    """Which side a car's steering wheel is on (+1 right, -1 left, 0 not known): its Locators.xml's
    carLocator_steeringWheel x (FH2 has 71 right-hand drive cars; FH6's Panda '87 is one)."""
    n = zip_path(z, 'Locators.xml')
    if not n:
        return 0
    m = re.search(r'<Name value="carLocator_steeringWheel"\s*/>\s*<SceneTransform [^>]*value\._41="([-\d.e]+)"',
                  z.read(n).decode('utf-8', 'replace'))
    x = float(m.group(1)) if m else 0.0
    return 1 if x > 0.05 else -1 if x < -0.05 else 0


def model_keys(names):
    keys = set()
    for n in names:
        if n.lower().endswith('.modelbin') and not skip_fh6(n, plates=False):  # no base car has a plate to match
            k, slod = part_key(n)
            if k[0] in ('exterior', 'interior') and not slod:
                keys.add(k)
    return keys


# What the base car still decides once FH6's parts are on it: each part stays where FH6 has it (--keep-place) but hangs
# on the base car's bone, so it moves about the base car's pivot; the driver is the base car's clips; the glows are its
# Lights.bin's; the collision hull is its. Weights: cm of error counted per cm, by how much each shows.
GEO_WEIGHTS = {
    'boneSteeringWheelSpindle': 1.5,  # the hands hold the base car's wheel: FH6's is moved to its hub (steer_fix)
    'boneTach': 0.5, 'boneSpeed': 0.5, 'boneFuel': 0.5,  # gauge needles turn about the base car's bones
    'boneDoorLF': 0.25, 'boneDoorRF': 0.25, 'boneHood': 0.2, 'boneTrunk': 0.2,  # hinges
    'boneWiperL': 0.25, 'boneWiperR': 0.25,
    'headlightL': 0.15, 'taillightL': 0.15,  # the base car's Lights.bin hangs the glows
    'bumperF': 0.25, 'bumperR': 0.25, 'skirtL': 0.25, 'skirtR': 0.25,  # the base car's collision hull
    # not the wheel spindles: a skeleton's are its body family's template (FH2's FD RX-7, FH6's and FH2's Integra Type R
    # have the same four to the 0.1 mm), and the physics places the wheels from the database
}
GEO_SEAT = 0.5  # the seat camera on the steering wheel's side: the driver sits where the base car's clips put them
# FH6 has the bone and the base car hasn't: the part goes on the root and can't move. Any other point the base car
# hasn't got counts as 40 cm off. A point the base car has counts no more than that (one far off is as wrong as none)
GEO_MISSING = {'boneTach': 10, 'boneSpeed': 10, 'boneFuel': 10, 'boneDoorLF': 5, 'boneDoorRF': 5, 'boneHood': 3,
               'boneTrunk': 3, 'boneWiperL': 3, 'boneWiperR': 3}
GEO_GROUPS = (('steering wheel', ('boneSteeringWheelSpindle',)), ('seat', ('seatCamLF', 'seatCamRF')),
              ('needles', ('boneTach', 'boneSpeed', 'boneFuel')),
              ('hinges', ('boneDoorLF', 'boneDoorRF', 'boneHood', 'boneTrunk')), ('wipers', ('boneWiperL', 'boneWiperR')),
              ('lamps', ('headlightL', 'taillightL')), ('body', ('bumperF', 'bumperR', 'skirtL', 'skirtR')))


def car_geometry(z, media):
    """{point: [x, y, z]} of a car's zip, in car space (m): the bones GEO_WEIGHTS names, where its skeleton puts them,
    and the locators on its root it names, with the seat cameras (Locators.xml)."""
    import fh6_model as fm
    out = {}
    sk = zip_path(z, media + '_skeleton.modelbin') or next(
        (n for n in sorted(z.namelist()) if norm(n).lower().endswith('_skeleton.modelbin')), None)
    if sk:
        try:
            bones = fm.read_skel(next(b for b in fm.read_bundle(z.read(sk))[1] if b['tag'] == 'Skel')['data'])
            want = {k.lower(): k for k in GEO_WEIGHTS if k.startswith(('bone', 'spindle'))}
            for (name, *_), g in zip(bones, fm.bone_globals(bones)):
                k = want.get(name.lower())
                if k and k not in out:
                    out[k] = [round(float(x), 4) for x in g[3, :3]]
        except (StopIteration, ValueError, KeyError, IndexError, struct.error, SystemExit):
            pass
    n = zip_path(z, 'Locators.xml')
    if n:
        want = {('carLocator_' + k).lower(): k for k in list(GEO_WEIGHTS) + ['seatCamLF', 'seatCamRF']
                if not k.startswith(('bone', 'spindle'))}
        for name, tr, bone in re.findall(r'<Name value="([^"]+)"\s*/>\s*<SceneTransform ([^>]*)/>\s*'
                                         r'(?:<AttachToBone BoneName="([^"]*)")?', z.read(n).decode('utf-8', 'replace')):
            k = want.get(name.lower())
            v = dict(re.findall(r'value\._(4[123])="([-0-9.eE+]+)"', tr))
            if k and k not in out and bone in ('', '<root>') and len(v) == 3:
                out[k] = [round(float(v[c]), 4) for c in ('41', '42', '43')]
    return out


def same_body(d6, fh6_id, d2, fh2_media):
    """Whether an FH2 car is the FH6 car's own body, so that its kits fit it: the same media name, or a model year of
    it (the same model line, the media name but its year, and body family, FamilyBodyID not 0, within 5 years: the
    S15 '00 and '02, the R32 '92 and '93, the R34 '00 and '02, the FD RX-7 '92 and '97). Neither alone: FH2's family
    17 is nine cars (Integra, MR2, both Silvias, Sprinter, Miata ...), and a model line spans generations (911 GT2 '95
    and '12, Civic Type R '97 and '07, 911 GT3 RS '12 and '18: the nearest, 6 years)."""
    r6 = d6.execute('SELECT MediaName, FamilyBodyID, Year FROM Data_Car WHERE Id = ?', (fh6_id,)).fetchone()
    r2 = d2.execute('SELECT MediaName, FamilyBodyID, Year FROM Data_Car WHERE MediaName = ? COLLATE NOCASE',
                    (fh2_media,)).fetchone()
    if not r6 or not r2 or not r6[0] or not r2[0]:
        return False
    if r6[0].lower() == r2[0].lower():
        return True
    line = lambda m: re.sub(r'_\d+$', '', m).lower()
    return bool(r6[1]) and r6[1] == r2[1] and line(r6[0]) == line(r2[0]) and abs((r6[2] or 0) - (r2[2] or 0)) <= 5


def steer_side(g, fallback=0):
    """+1 right-hand drive, -1 left, 0 centre or not known: the steering spindle's x, else fallback (wheel_side())."""
    s = g.get('boneSteeringWheelSpindle')
    return (1 if s[0] > 0.05 else -1 if s[0] < -0.05 else 0) if s else fallback


def geo_off(g6, g2, side, skip=()):
    """How far a base car's points are from the FH6 car's (GEO_WEIGHTS but those in skip): (weighted cm, {point: cm,
    or None where the base car hasn't got it})."""
    total, each = 0.0, {}
    for k, w in list(GEO_WEIGHTS.items()) + [('seatCamRF' if side > 0 else 'seatCamLF', GEO_SEAT)]:
        if k not in g6 or k in skip:
            continue
        if k in g2:
            each[k] = 100 * sum((a - b) ** 2 for a, b in zip(g6[k], g2[k])) ** 0.5
            total += min(w * each[k], GEO_MISSING.get(k, w * 40))
        else:
            each[k] = None
            total += GEO_MISSING.get(k, w * 40)
    return total, each


def geo_why(each):
    """The distances by group, the worst of each: steering wheel 2 cm, seat 4 cm, needles 1 cm (1 can't move), ..."""
    out = []
    for label, keys in GEO_GROUPS:
        v = [each[k] for k in keys if k in each]
        got = [x for x in v if x is not None]
        if v:
            out.append((f'{label} {max(got):.0f} cm' if got else f'{label}: none') +
                       (f' ({len(v) - len(got)} ' + ('can\'t move' if keys[0].startswith('bone') else 'not there') + ')'
                        if got and len(got) < len(v) else ''))
    return ', '.join(out)


def fh2_index(cfg):
    """{media: {keys: [model keys], side, geo: car_geometry(), clips: [its part clips' names, lower case]}} of FH2's
    cars (cached in the work folder: reading 350 zips takes a moment)."""
    path = os.path.join(cfg['work'], 'fh2-models-4.json')
    zips = sorted(glob.glob(os.path.join(cfg['fh2'], 'media', 'cars', '*.zip')))
    stamp = [len(zips), max((os.path.getmtime(z) for z in zips), default=0)]
    if os.path.isfile(path):
        cached = json.load(open(path, encoding='utf-8'))
        if cached.get('stamp') == stamp:
            return cached['cars']
    cars = {}
    for zp in zips:
        try:
            with zipfile.ZipFile(zp) as z:
                names = z.namelist()
                side = wheel_side(z)
                geo = car_geometry(z, os.path.basename(zp)[:-4])
        except zipfile.BadZipFile:
            continue
        if any(n.lower().endswith('.carbin') for n in names):
            cars[os.path.basename(zp)[:-4]] = {'keys': sorted('|'.join(k) for k in model_keys(names)), 'side': side,
                                               'geo': geo, 'clips': sorted(
                                                   norm(n).lower().split('/')[-1][:-4] for n in names
                                                   if norm(n).lower().startswith('animations/') and n.lower().endswith('.gr2'))}
    os.makedirs(cfg['work'], exist_ok=True)
    json.dump({'stamp': stamp, 'cars': cars}, open(path, 'w', encoding='utf-8'))
    return cars


def bases(cfg, which, n=8):
    """The FH2 cars that would make the best base for an FH6 car, best first: [{media, year, off, score, same, why}].
    FH2's own copy of the car first: FH6's is FH2's to the centimetre on nearly every point (89-99 % of the 177 cars
    both games have; the driver's hands, part animations and kits fit). Then by geometry: off, the weighted distance
    (cm, GEO_WEIGHTS) of the points the base car still decides from the FH6 car's, and 10 x the share of the FH6
    car's part names the base hasn't (where a part finds its place by name). Over 63 sample cars that put the base
    car's steering wheel 5 cm from FH6's (median; 16 cm by name, size and make), the needles 5 cm (21-27), the doors'
    hinges 12 cm (26). Never a car with its steering wheel on the other side (the hands would be), a traffic car, the
    placeholder, or one without an engine (the Tesla: no engine to put FH6's on). score = -off.
    With FH6's own skeleton and clips (--skeleton fh6) the needles, hinges and wipers are FH6's and don't count,
    and the state machine is the stock car's with a slot for the most of FH6's part clips, whatever the base
    (Model.gsf_donor())."""
    import fh2_contract
    car = find_car(cfg, which)
    d6, d2 = fh6_db(cfg), fh2_db(cfg)
    with zipfile.ZipFile(fh6_zip(cfg, car['media'])) as z:
        keys6 = {'|'.join(k) for k in model_keys(z.namelist())}
        g6 = car_geometry(z, car['media'])
        side6 = steer_side(g6, wheel_side(z))
    index = fh2_index(cfg)
    rows2 = {r['MediaName'].lower(): r for r in car_rows(d2) if r['MediaName']}
    usable = stock_engines(d2) & set(fh2_contract.drivable_cars(d2))
    mod = bool(cfg.get('source'))
    out = []
    for media, entry in index.items():
        r2 = rows2.get(media.lower())
        if not r2 or r2['Id'] not in usable:
            continue
        g2 = entry.get('geo') or {}
        side2 = steer_side(g2, entry.get('side', 0))
        if side6 and side2 and side6 != side2:
            continue
        keys2 = set(entry['keys'])
        # with FH6's own skeleton the needles, hinges and wipers are FH6's: only the steering wheel's bone is the base's
        off, each = geo_off(g6, g2, side6, [k for k in GEO_WEIGHTS if k.startswith('bone') and k != 'boneSteeringWheelSpindle']
                            if cfg.get('skeleton') == 'fh6' else ())
        off += 10 * (1 - len(keys6 & keys2) / max(1, len(keys6)))
        same = media.lower() == car['media'].lower()
        body = not same and same_body(d6, car['id'], d2, media)
        if mod:
            # a mod car is the car it replaces only in name: FH2's copy of that car comes first only when the mod keeps
            # that car's skeleton and locators (every point within 2 cm: most mods are new meshes on them), and no
            # other year's kits fit its body
            same = same and all(v is not None and v <= 2 for v in each.values())
            body = False
        if body:
            off -= 10  # its own kits come with it (plan(): base_kits)
        out.append({'media': media, 'year': r2['Year'], 'off': round(off, 1), 'score': round(-off, 1), 'same': same,
                    'why': ('the car the mod replaces, whose skeleton it keeps; ' if same and mod else
                            'the same car; ' if same else 'its own body, another year: its kits come too; ' if body
                            else '') + f'{off:.0f} off: ' + geo_why(each) +
                           f'; {len(keys6 & keys2)} of {len(keys6)} parts by name'})
    return sorted(out, key=lambda b: (not b['same'], b['off']))[:n]


def stock_engines(db):
    """The Ids of the cars with a stock engine row. An EV has none (FH6's 20, FH2's TES_ModelS_14: motor rows instead)."""
    return {r[0] for r in db.execute('SELECT Ordinal FROM List_UpgradeEngine WHERE IsStock = 1')}


def data_template(cfg, fh6_id, base):
    """(FH2 car, why) whose mechanical rows the car gets (make_car_pack.py data =): its engine, drivetrain, brakes,
    suspension, tyres and their upgrades, with FH6's values on them. The base car when it has FH6's drive (front,
    rear, all wheels) and engine placement, as most do (so a car's data is as it was before there were templates);
    else the stock car with them nearest in power, weight and year (the upgrades' steps suit it)."""
    d6, d2 = fh6_db(cfg), fh2_db(cfg)
    want = d6.execute('SELECT DriveTypeID, EnginePlacementID, SimPeakPower, CurbWeight, Year FROM Data_Car WHERE Id = ?',
                      (fh6_id,)).fetchone()
    if not want:
        return base, 'FH6 has no row for it'
    engined = stock_engines(d2)
    b = d2.execute('SELECT DriveTypeID, EnginePlacementID, Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (base,)).fetchone()
    if b and tuple(b[:2]) == tuple(want[:2]) and b[2] in engined:
        return base, 'the base car (the same drive and engine placement)'
    import math
    have = fh2_media(cfg)
    rows = d2.execute('SELECT MediaName, SimPeakPower, CurbWeight, Year, Id FROM Data_Car WHERE DriveTypeID = ? AND '
                      'EnginePlacementID = ? AND IsDrivable = 1', want[:2]).fetchall()
    rows = [r for r in rows if r[0] and r[0].lower() in have and r[4] in engined]
    if not rows:
        return base, 'no stock car has its drive and engine placement'

    def score(r):
        return (abs(math.log(max(r[1] or 1, 1) / max(want[2] or 1, 1))) + abs(math.log(max(r[2] or 1, 1) / max(want[3] or 1, 1)))
                + 0.01 * abs((r[3] or 0) - (want[4] or 0)))
    best = min(rows, key=score)
    drive = {1: 'front', 2: 'rear', 3: 'all'}.get(want[0], f'drive {want[0]}')
    return have[best[0].lower()], f'{drive}-wheel drive like it ({base} isn\'t), nearest in power and weight'


def pack_media(fh6_media, base, taken):
    """FH6's media name fitted to the base car's name length (make_car_pack.py rewrites names in place)."""
    n = len(base)
    taken = {t.lower() for t in taken} | {base.lower()}
    m = re.match(r'^([A-Za-z0-9]+)_(.+?)_(\d+)$', fh6_media)
    pre, model, year = m.groups() if m else (fh6_media[:3], fh6_media[4:], '')
    cands = [fh6_media, f'{pre}_{model}{year}']
    room = n - len(pre) - len(year) - 2
    if room > 0:
        if len(model) < room:
            cands += [f'{pre}_{model}{c * (room - len(model))}_{year}' for c in '6X']
        cands += [f'{pre}_{model[:room - k]}{c * k}_{year}' for k in (1, 2) for c in '6X' if room - k > 0]
        cands.append(f'{pre}_{model[:room]}_{year}')
    cands.append(f'{pre}{model}_{year}')
    for c in cands:
        if len(c) == n and c.lower() not in taken:
            return c
    raise SystemExit(f'no media name of {n} characters for {fh6_media} on {base}: give one with --media')


def mod_media(fh6_media, name, year, base, taken):
    """A mod car's media name: the make's letters of the FH6 car it replaces with the name it's given (--name), fitted
    to the base car's name length: BMW_M5_12's mod named 750iL on BMW_M5_12 is BMW_750iL. None when nothing fits
    (pack_media() then names it after the FH6 car)."""
    pre = re.match(r'^[A-Za-z0-9]+', fh6_media).group()
    model = re.sub(r'[^A-Za-z0-9]+', '', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode())
    yy = str(year or '')[-2:]
    taken = {t.lower() for t in taken} | {base.lower(), fh6_media.lower()}
    cands = [f'{pre}_{model}_{yy}', f'{pre}_{model}{yy}', f'{pre}_{model}', f'{pre}{model}_{yy}', f'{pre}{model}{yy}']
    room = len(base) - len(pre) - len(yy) - 2
    if 2 < room < len(model):
        cands.append(f'{pre}_{model[:room]}_{yy}')
    return next((c for c in cands if model and len(c) == len(base) and c.lower() not in taken), None)


def slug(text):
    """A name as a folder's: lower case letters and digits with - between."""
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()).strip('-')


def rename(p, name=None, short=None, year=None):
    """A plan under a name, short name and year of its own (--name, --short, --year): a mod car's, which FH6 knows as
    the car it replaces. The short name, where it isn't given, is FH6's with the new name and year in it (BMW M5 '12
    named 750iL of 1998: BMW 750iL '98). The pack's folder follows it, unless it's an installed pack's or was given."""
    old_name, old_short = p['name'], p['short']
    if year:
        if not re.fullmatch(r'(19|20)\d\d', str(year).strip()):
            raise SystemExit(f'--year {year}: a year is wanted (1998)')
        p['year'] = int(year)
    if name:
        p['name'] = name
    if short:
        p['short'] = short
    elif name or year:
        s = re.sub(r"\s*'?\d\d$", '', old_short) if re.search(r"'?\d\d$", old_short) else old_short
        if name:
            s = s[:-len(old_name)] + name if old_name and s.lower().endswith(old_name.lower()) else name
        p['short'] = short_with_year(s, p['year'])
    if p['short'] != old_short and p['pack'] in (slug(old_short), slug(old_short) + '-mod'):
        p['pack'] = slug(p['short'])
    return p


# --------------------------------------------------------------------------------------------------------------- car Id

FIRST_ID, LAST_ID = 3000, 8999  # the Ids a pack.ini can ask for (the platform's: above the game's 2501 and FM5's 2169)


def pack_id(text):
    """text as an Id a pack.ini can ask for (id = 3000 to 8999), or None."""
    text = str(text if text is not None else '').strip()
    return int(text) if re.fullmatch(r'[0-9]{1,9}', text) and FIRST_ID <= int(text) <= LAST_ID else None


def read_ini(path):
    """A pack.ini as a ConfigParser, or None when it can't be read."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        cp.read(path, encoding='utf-8-sig')
    except (configparser.Error, UnicodeDecodeError):
        return None
    return cp


def ini_car(cp, media):
    """pack.ini's [car <media>] section (the platform matches it without regard to case), or None."""
    return next((cp[s] for s in cp.sections() if s.lower().startswith('car ') and s[4:].strip().lower() == media.lower()),
                None) if cp else None


def installed_inis(cfg):
    """[(pack.ini, ConfigParser)] for the packs in the Azimuth folder's fh2-cars."""
    paths = sorted(glob.glob(os.path.join(cfg['azimuth'], 'fh2-cars', '*', 'pack.ini'))) if cfg['azimuth'] else []
    return [(p, cp) for p in paths for cp in [read_ini(p)] if cp]


def recorded_ids(azimuth):
    """{lower-case media name: (media name, Id)} from <Azimuth>\\fh2-mods\\platform-car-ids.txt: the Ids the platform gave
    pack cars there, for good (a bought car's Id is in that folder's saves). Lines are <media name><TAB><Id>."""
    path = os.path.join(azimuth, 'fh2-mods', 'platform-car-ids.txt') if azimuth else ''
    out = {}
    if os.path.isfile(path):
        for line in open(path, encoding='utf-8', errors='replace'):
            name, tab, n = line.rstrip('\r\n').partition('\t')
            if tab and re.fullmatch(r'[0-9]{1,18}', n.strip()):
                out[name.lower()] = (name, int(n))
    return out


def car_id(cfg, fh6_media, media, chosen=None):
    """(the Id the car asks for in pack.ini, or None; why; notes). The platform gives a car new to an install the Id it
    asks for when that one is free there, so every install with the pack gives it the same Id and a save shows the
    same cars on each. It's chosen's (--id), else the one a pack.ini of this car (by media name) asks for already, so a
    rebuild keeps it: its newest build in the work folder, else its pack in the Azimuth folder; else the one the
    Azimuth folder's platform gave it (platform-car-ids.txt), so that folder's saves show the same car on others."""
    azimuth = cfg['azimuth']
    record, installed = recorded_ids(azimuth), installed_inis(cfg)
    notes, found, why = [], None, None
    builds = sorted(glob.glob(os.path.join(cfg['work'], glob.escape(work_name(cfg, fh6_media)), 'build-*', 'pack-src',
                                           'pack.ini')), reverse=True)
    for path, cp, where in [(b, None, 'build ' + os.path.basename(os.path.dirname(os.path.dirname(b)))[6:]) for b in builds] + \
            [(p, cp, f'the pack in {azimuth} ({os.path.basename(os.path.dirname(p))})') for p, cp in installed]:
        sec = ini_car(cp or read_ini(path), media)
        text = sec.get('id', '').strip() if sec is not None else ''
        if text and pack_id(text):
            found, why = pack_id(text), f'kept from {where}\'s pack.ini'
            break
        if text:
            notes.append(f'{where}\'s pack.ini has id = {text} for it, not an Id from {FIRST_ID} to {LAST_ID}: not used')
    mine = record.get(media.lower())
    if found is None and mine:
        if pack_id(mine[1]):
            found, why = mine[1], f'the one it has in {azimuth} (fh2-mods\\platform-car-ids.txt)'
        else:
            notes.append(f'it\'s car {mine[1]} in {azimuth}, not an Id from {FIRST_ID} to {LAST_ID} a pack.ini can ask for')
    if chosen is not None and str(chosen).strip() != '':
        n = pack_id(chosen)
        if n is None:
            raise SystemExit(f'--id {chosen}: give an Id from {FIRST_ID} to {LAST_ID}')
        if n != found:
            found, why = n, 'chosen'
    if found is None:
        return None, ('the platform gives it the lowest free one from 3000 up, which can differ between installs; once '
                      'the Azimuth folder has given it one, the next build asks for that (or give one: --id)'), notes
    if mine and mine[1] != found:
        notes.append(f'it\'s car {mine[1]} in {azimuth}, and stays so there: that folder\'s saves show it only where it\'s '
                     f'car {mine[1]} too (--id {mine[1]} asks for that one)')
    others = {k for k, (_, n) in record.items() if n == found and k != media.lower()}
    for k in sorted(others):
        notes.append(f'car Id {found} is {record[k][0]}\'s in {azimuth}, so the car gets another one there')
    for path, cp in installed:
        for s in cp.sections():
            other = s[4:].strip()
            if s.lower().startswith('car ') and other.lower() != media.lower() and other.lower() not in others and \
                    pack_id(cp[s].get('id')) == found:
                notes.append(f'car Id {found}: {other} ({os.path.basename(os.path.dirname(path))}) asks for it too')
    return found, why, notes


# -------------------------------------------------------------------------------------------------------------- plan

def short_with_year(short, year):
    """FH6's short name with the year as FH2 writes it (Silvia '02): FH6 writes most so, a few as Nissan Silvia 02
    (9 of 691), and one has a double space (AR Giulietta  11)."""
    short = ' '.join(short.split())
    yy = str(year or '')[-2:]
    if not yy or re.search(r"'\d\d$", short):
        return short
    if short.endswith(' ' + yy):
        return f"{short[:-2]}'{yy}"
    return f"{short} '{yy}"


def plan(cfg, which, base=None, media=None, chosen_id=None, carbin_from=None):
    """What goes where for an FH6 car on a base car, as a dict (plan.json in a build): parts [base part, [FH6 models],
    options], slod_models (showroom LODs in places of their own: [FH6 model, the base part it's made on, options,
    the model before it there]; plan_parts() has them as the pack's carbin builds them), hidden, AO [FH6 AO stem,
    base AO map], notes; its car Id (car_id()). carbin_from: --carbin, as make() takes it; for a car drawn by its own
    carbin the plan sees to it that its model paths fit FH2 (lib_short: its library folders' short names)."""
    import carbin
    car = find_car(cfg, which)
    PLATES_ON[0] = plates_on(cfg)
    # an electric car (FH6 gives it a motor, no engine: 21 of its cars) gets FH6's motor as FH2's Tesla has its own
    # (fh6specs.motor_sql()); its other mechanical rows are its data template's as for any car
    electric = car['id'] not in stock_engines(fh6_db(cfg))
    base_notes = []
    # A car drawn by its own carbin (a mod car, a Forza Motorsport car, --carbin fh6) keeps its models' own paths,
    # after game:\media\cars\<media name>\, and its media name is as long as its base car's. A long FH6 path on a
    # long-named base goes past the longest a stock FH2 car has (PATH_MAX: the NASCAR Camry on the One-77 came to
    # 129). Where the base car's name leaves no room, the library's platform folders are written short
    # (lib_short()); where that isn't enough, the best base with a name that fits is taken instead, unless one was
    # asked for or an installed pack keeps one.
    room = None
    if carbin_from == 'fh6' or (cfg.get('source') and carbin_from != 'base'):
        with zipfile.ZipFile(fh6_zip(cfg, car['media'])) as z:
            c6 = read_carbin6(z.read(next(n for n in z.namelist() if n.lower().endswith('.carbin'))))
        room = (name_room(c6), name_room(c6, lib_short(c6)))
    if not base:
        best = bases(cfg, car['media'], 1)[0]['media']
        # a pack of it installed already keeps its base: on another one it's another car to the game (its media name
        # is as long as its base's), and a save that has it would lose it
        kept = next(((cp[s]['base'], os.path.basename(os.path.dirname(ini))) for ini, cp in installed_inis(cfg)
                     for s in cp.sections() if s.lower().startswith('car ') and cp[s].get('base') and
                     cp[s].get('fh6', '').lower() == car['media'].lower() and same_source(cfg, cp[s])), None)
        base = kept[0] if kept else best
        if kept and kept[0].lower() != best.lower():
            base_notes.append(f'base {base}, as the installed pack {kept[1]} has it; bases() picks {best} (--base {best} '
                              'builds on it: another car to the game, so a save that has this one would lose it)')
        if room and not kept and len(base) > room[1]:
            fits = next((b['media'] for b in bases(cfg, car['media'], 10 ** 6) if len(b['media']) <= room[1]), None)
            if fits:
                base_notes.append(f'base {fits}, not {best} (the best fit): on a name of {len(best)} characters the '
                                  f'car\'s longest model path would be {PATH_MAX + len(best) - room[1]} even with its '
                                  f'library folders written short, and FH2\'s longest is {PATH_MAX}; {fits} is the '
                                  f'best fit with a name of {room[1]} or fewer')
                base = fits
    have = fh2_media(cfg)
    if base.lower() not in have:
        raise SystemExit(f'{base}: no such FH2 car')
    base = have[base.lower()]
    lib_names = {}
    if room and len(base) > room[0]:
        lib_names = lib_short(c6)
        if lib_names:
            base_notes.append('model paths: the library folder' + 's' * (len(lib_names) != 1) + ' ' +
                              ', '.join(f'{k} written as {v}' for k, v in sorted(lib_names.items())) +
                              f' (under FH6\'s name the longest path would be {PATH_MAX + len(base) - room[0]} '
                              f'characters on {base}; FH2\'s longest is {PATH_MAX})')
        if len(base) > room[1]:
            least = min(len(v) for v in have.values())
            base_notes.append(f'model paths: the longest is {PATH_MAX + len(base) - room[1]} characters on {base}, '
                              f'past FH2\'s longest ({PATH_MAX}; longer is untried, and the pack\'s check fails): ' +
                              (f'a base car with a name of {room[1]} characters or fewer fits' if room[1] >= least
                               else f'no FH2 car\'s name is short enough ({room[1]}; the shortest is {least})'))
    z6 = zipfile.ZipFile(fh6_zip(cfg, car['media']))
    z2 = zipfile.ZipFile(os.path.join(cfg['fh2'], 'media', 'cars', base + '.zip'))
    cb = z2.read(zip_path(z2, base + '.carbin'))
    upgrade = set()
    for o, ids in carbin.part_lists(cb):
        m = re.match(rb'\x0f\x00.{4}(game:[ -~]+?\.modelbin)', cb[o + 4 * len(ids):], re.S)
        if m:
            upgrade.add('scene' + norm(m.group(1).decode('latin-1')).lower().split('/scene', 1)[-1])
    real6 = {norm(n): n for n in z6.namelist() if n.lower().endswith('.modelbin')}
    real2 = {norm(n): n for n in z2.namelist() if n.lower().endswith('.modelbin')}
    m6, m2 = sorted(real6), sorted(real2)
    at_stock = stock_models(cb)
    # the base car's plain parts: drawn on every car, whatever its upgrades (none with FH6's own carbin, which draws
    # none of the base car's, and each FH6 model as FH6 does)
    own_cb = carbin_from == 'fh6' or bool(cfg.get('source') and carbin_from != 'base')
    plain2 = set() if own_cb else {'scene' + norm(m['path']).lower().split('/scene', 1)[-1]
                                   for part in carbin.read(cb, horizon=True)['parts'] for m in part['models']}
    # what FH6's carbin draws: at all, and at the car's own stock Id of its upgradable parts (FH6 marks every body
    # kit's first upgrade stock, so the Id says it)
    s6 = read_carbin6(z6.read(next(n for n in z6.namelist() if n.lower().endswith('.carbin'))))
    in_zip = lambda m: 'scene' + norm(m['path']).lower().split('/scene', 1)[-1]
    drawn6 = {in_zip(m) for _, _, m in carbin.all_models(s6)}
    at_stock6 = set()
    for u in s6['upgradable']:
        # (not always the first: the Sprinter Trueno FE's stock wing upgrade is its second, with trunk_b and wing_b)
        own = {g['id'] for g in u['upgrades'] if g.get('stock') and g.get('parent_stock')}
        at_stock6 |= {in_zip(m) for g in u['upgrades'] if g['id'] in own for m in g['models']} | \
            {in_zip(m) for ids, m in u['shared'] if own & set(ids)}
    plain6 = {in_zip(m) for part in s6['parts'] for m in part['models']}
    notes, skipped = list(base_notes), []
    b_main, b_slod = {}, {}
    for p in m2:
        k, slod = part_key(p)
        (b_slod if slod else b_main).setdefault(k, p)
    f_main, f_slod = {}, {}
    stickers = {}  # FH6 livery models of stickers: {model: sticker_pictures()}, placed after the rest
    # other FH6 models with stickers of their own among their meshes (the Transit SSV's doorLR_a holds its
    # doorlrlivery_a): {model: sticker_pictures()}; they go where the model goes, with the maps as above
    inline = {}
    # The suspension's model is left out as a rule: FH2 moves a car's arms by clips of its own (suspensionLF.gr2) on
    # its own bones, which only 25 stock cars have, and a road car's arms are behind its wheels. An open-wheel car's
    # show (the MP4/4's wishbones and pushrods): on a base car that draws none, its model is kept, merged into the
    # body like any model the base has no place for, and fixed to it (part(): --fixed). On a base car with a
    # suspension model of its own, that one stays: its clips fit its own arms.
    base_arms = any(folder(b) == 'suspension' for b in m2)
    own_arms = (cfg.get('suspension') or open_wheel(cfg, car['id'])) and not base_arms
    if own_arms and any(folder(p) == 'suspension' for p in m6):
        notes.append('suspension: the car\'s own model, fixed to the body (' +
                     ('--suspension yes' if cfg.get('suspension') else 'an open-wheel car') +
                     f'; {base} draws none): its arms show but don\'t move with the wheels')
    elif cfg.get('suspension') and base_arms:
        notes.append(f'suspension: {base} draws its own, which stays (--suspension yes changes nothing here)')
    for p in m6:
        why = skip_fh6(p)
        if why and why.startswith('upgrade version') and p.lower() in at_stock6 and zone(p) != 'library':
            why = None  # drawn on the stock car: named as an upgrade version, but it isn't one
        if (why and why.startswith('upgrade version') and SIDE_NAME.search(stem(p).lower()) and p.lower() in plain6
                and zone(p) != 'library'):
            # named for its side, not for an upgrade (FH5's story truck pg_flatbedtruck_stories_19: headlights_l,
            # taillights_glass_l, mirror_l, mirror_r), and the carbin draws it as a plain part, which is always there
            why = None
        if why and why.startswith('suspension') and own_arms:
            why = None
        # one named as an upgrade version that FH6 draws on the stock car is its stickers all the same (the 787B's
        # bodylivery_b, hoodlivery_b: its sponsors; 7 of FH6's cars)
        if why == 'livery' and (not VARIANT.search(stem(p).lower()) or p.lower() in at_stock6 | plain6):
            pics = sticker_pictures(z6, z6.read(real6[p]), cfg)
            if pics or (pics is not None and painted_livery(z6.read(real6[p]))):
                stickers[p] = pics  # stickers, or painted stripes (no pictures: the factory colours paint them)
                continue
            why = ('livery (no stickers in it)' if pics is not None else
                   'livery (a sticker reads a picture neither the car\'s zip nor a library has)')
        if why:
            skipped.append(f'{p[:-9]}: {why}')
            continue
        if model_empty(z6.read(real6[p])):
            # FH5's Manx '71: pedals_a__SLOD is a skeleton and nothing else (its pedals are in floor_a). As a part it
            # stopped the model step; left out, the base car's model of that name is hidden like any FH6 has none for
            skipped.append(f'{p[:-9]}: an empty model (a skeleton and no meshes): nothing to draw')
            continue
        pics = sticker_pictures(z6, z6.read(real6[p]), cfg)
        if pics:
            inline[p] = pics
        k, slod = part_key(p)
        d = f_slod if slod else f_main
        if k in d:  # two FH6 models for one key (rollCage_a and rollCage_race): the plain one
            if p.lower() not in drawn6 and d[k].lower() in drawn6:
                skipped.append(f'{p[:-9]}: FH6\'s carbin draws {stem(d[k])} there, not this')
                continue
            if stem(p).lower().endswith('_race'):
                skipped.append(f'{p[:-9]}: another model takes its place')
                continue
            skipped.append(f'{d[k][:-9]}: another model takes its place')
        d[k] = p
    parts, lods_all = {}, set()
    for k, p in f_main.items():
        if k in b_main:
            parts[b_main[k]] = [p]
    for side in ('lr', 'rr', 'rf'):  # the front wheel in a rear wheel's place FH6 hasn't got a model for
        k = ('library', 'wheel' + side)
        if k in b_main and k not in f_main and ('library', 'wheellf') in f_main:
            parts[b_main[k]] = [f_main[('library', 'wheellf')]]
            notes.append(f'{stem(b_main[k])}: the front wheel ({base} has a model for this one too)')
    # FH6's one brake model at several corners, by its carbin (the E46 M3: its LF caliper and disc at all four; the
    # 911 Desert: its LF disc at both fronts, its LR's at both rears): the base car's model of each corner FH6 has
    # none of its own for made of the one FH6 draws there (a drum-braked rear, which FH6 draws nothing at, stays)
    places6 = carbin.model_places(z6.read(next(n for n in z6.namelist() if n.lower().endswith('.carbin'))))

    def drawn_at(p, side):  # left is -x, the front +z
        sx, sz = (-1 if side[0] == 'l' else 1), (1 if side[1] == 'f' else -1)
        ms = places6.get(norm(p).lower(), [])
        return len(ms) > 1 and any(m[3][0] * sx > 0 and m[3][2] * sz > 0 for m in ms)

    def at6(p, side):  # as drawn_at(), for a model FH6's carbin draws once too
        sx, sz = (-1 if side[0] == 'l' else 1), (1 if side[1] == 'f' else -1)
        return any(m[3][0] * sx > 0 and m[3][2] * sz > 0 for m in places6.get(norm(p).lower(), []))
    # a brake or control arm model's kind and corner by its name (min_caliperLF_002, FOR_drumLR_130, controlArmLF_d,
    # the Vivio RX-R FE's caliper_4_pistonsLF); no corner for one named for none (its rotor_steel), and a rotorCap is
    # none of them
    corner6 = re.compile(r'(caliper|rotor|drum|controlarm)(?:_\d+_pistons)?_?(lf|lr|rf|rr)?(?![a-z])')
    for what in ('caliper', 'rotor'):
        for side in ('lr', 'rr', 'rf'):
            k = ('library', what + side)
            if k not in b_main or k in f_main:
                continue
            for other in ('lf', 'lr', 'rf', 'rr'):
                o = ('library', what + other)
                if o in f_main and parts.get(b_main.get(o)) == [f_main[o]] and drawn_at(f_main[o], side):
                    parts[b_main[k]] = [f_main[o]]
                    notes.append(f'{stem(b_main[k])}: FH6\'s {stem(f_main[o])}, which it draws at that corner too')
                    break
    # by the carbins where a name misleads: the Sprinter Trueno FE's caliper_4_pistonsRF is its rear caliper, drawn
    # at both rear corners and not at the right front one, where FH6 draws its caliper_4_pistonsLF. The base car's
    # model counts by the corner its own carbin draws it at: the Diablo SV '97's LAM_caliperLR_002 is drawn at the
    # right rear in both games, so FH6's of that name is the one for it
    places2 = carbin.model_places(cb)

    def corner_of2(b, side):  # the one corner the base car's carbin draws its model at, else the corner of its name
        at = {('l' if m[3][0] < 0 else 'r') + ('f' if m[3][2] > 0 else 'r')
              for m in places2.get(norm(b).lower(), []) if m[3][0] and m[3][2]}
        return at.pop() if len(at) == 1 else side
    for what in ('caliper', 'rotor'):
        named = [f_main[('library', what + o)] for o in ('lf', 'lr', 'rf', 'rr') if ('library', what + o) in f_main]
        for side in ('lf', 'lr', 'rf', 'rr'):
            b = b_main.get(('library', what + side))
            p = parts[b][0] if b in parts else None
            if p not in named or not any(at6(p, s) for s in ('lf', 'lr', 'rf', 'rr')):
                continue
            real = corner_of2(b, side)
            q = None if at6(p, real) else next((x for x in named if at6(x, real)), None)
            if q:
                parts[b] = [q]
                notes[:] = [n for n in notes if not n.startswith(f'{stem(b)}: FH6\'s {stem(p)}')]
                notes.append(f'{stem(b)}: FH6\'s {stem(q)}, which its carbin draws at that corner ({stem(p)}, named '
                             'for it, is drawn elsewhere)')
    # a drum where the base car has a disc (the '83 F-150's rears, the Sports 800's all four; FH6 names them
    # FOR_drumLR_130): FH6's drum in the base car's disc model of that corner
    drum6, used6 = {}, set()
    for k, p in f_main.items():
        m = re.search(r'drum_?(lf|lr|rf|rr)(?![a-z])', stem(p).lower()) if k[0] == 'library' else None
        if m:
            drum6.setdefault(m.group(1), p)
    for side in ('lf', 'lr', 'rf', 'rr'):
        k = ('library', 'rotor' + side)
        if k not in b_main or k in f_main or b_main[k] in parts:
            continue
        p = drum6.get(side) or next((d for _, d in sorted(drum6.items()) if drawn_at(d, side)), None)
        if p:
            parts[b_main[k]] = [p]
            used6.add(p)
            notes.append(f'{stem(b_main[k])}: FH6\'s {stem(p)}, the drum it has at that corner')
    # FH6's disc or caliper named for no corner, drawn at each by its carbin (the Vivio RX-R FE's rotor_steel at all
    # four): the base car's model of each corner it's drawn at
    bare6 = {}
    for k, p in f_main.items():
        m = corner6.search(stem(p).lower()) if k[0] == 'library' and k not in b_main else None
        if m and not m.group(2) and m.group(1) != 'controlarm':
            bare6[p] = 'caliper' if m.group(1) == 'caliper' else 'rotor'
    for p, what in bare6.items():
        for side in ('lf', 'lr', 'rf', 'rr'):
            k = ('library', what + side)
            if k in b_main and k not in f_main and b_main[k] not in parts and at6(p, side):
                parts[b_main[k]] = [p]
                used6.add(p)
                notes.append(f'{stem(b_main[k])}: FH6\'s {stem(p)}, which it draws at that corner')

    # the base car's drum of a corner: FH6's drum there, or its disc where the base car has no disc model for one
    # (the Pro 2 truck's rear discs on the LM002's drums); their names never match (LAM_drumLR_012, TOY_drumLR_001)
    for b in m2:
        m = re.search(r'drum_?(lf|lr|rf|rr)(?![a-z])', stem(b).lower()) \
            if zone(b) == 'library' and b not in parts and not part_key(b)[1] else None
        if not m:
            continue
        k = ('library', 'rotor' + m.group(1))
        p = drum6.get(m.group(1))
        if not p or p in used6:
            p = f_main[k] if k in f_main and k not in b_main else next(
                (q for q, w in bare6.items() if w == 'rotor' and at6(q, m.group(1))), None)
        if p:
            parts[b] = [p]
            used6.add(p)
            notes.append(f'{stem(b)}: FH6\'s {stem(p)}, the brake it has at that corner')
    # FH6's control arm in the base car's of that corner under another letter (the P1's fronts are controlArmLF_d)
    for b in m2:
        m = re.fullmatch(r'controlarm_?(lf|lr|rf|rr)(?:_[a-z])?', stem(b).lower()) \
            if zone(b) == 'library' and b not in parts else None
        k = ('library', 'controlarm' + m.group(1)) if m else None
        if k and k in f_main and k not in b_main and f_main[k] not in used6:
            parts[b] = [f_main[k]]
            used6.add(f_main[k])
            notes.append(f'{stem(b)}: FH6\'s {stem(f_main[k])}, its control arm of that corner')

    def fh6_draws(what, side):  # by FH6's carbin: a model of that kind named for the corner, or drawn there too
        for p in drawn6:
            m = corner6.search(stem(p).lower())
            if m and m.group(1) in what and (m.group(2) == side or (drawn_at if m.group(2) else at6)(p, side)):
                return True
        return False
    # the base car's caliper at a corner where FH6 draws a brake without one (a drum), and its control arms where
    # FH6 draws none: nothing is drawn there in FH6, so they are hidden (they were left as the base car's; with
    # FH6's own skeleton, which has no bone for them, they stood fixed to the body)
    gone = []
    for b in m2:  # by name: the 1981 Fiesta's rear control arms are controlArmLR_b and controlArmRR_b
        m = re.search(r'(caliper|controlarm)(?:_\d+_pistons)?_?(lf|lr|rf|rr)(?![a-z])', stem(b).lower()) \
            if zone(b) == 'library' and b not in parts else None
        if not m:
            continue
        what, side = m.groups()
        if not fh6_draws((what,), side) and (what == 'controlarm' or fh6_draws(('rotor', 'drum'), side)):
            gone.append(b)
    if gone:
        notes.append('hidden, as FH6 draws no caliper or control arm at that corner: ' +
                     ', '.join(stem(b) for b in gone))
    # With FH6's own carbin and skeleton (--carbin fh6 --skeleton fh6) an FH6 control arm, caliper, disc or drum that
    # the base car draws nothing for at its corner is the pack's own model: made on its own (own_part(), on the body's
    # part for its materials and AO) and drawn by the pack's carbin on FH6's bone for it, where FH6 draws it. On the
    # base car's skeleton there may be no such bone, so not there.
    own_sk = cfg.get('skeleton') == 'fh6' and (carbin_from == 'fh6' or bool(cfg.get('source') and carbin_from != 'base'))
    m2_low = {norm(b).lower(): b for b in m2}

    def base_draws(what, side):  # as fh6_draws(), by the base car's carbin; only its models that stay drawn
        sx, sz = (-1 if side[0] == 'l' else 1), (1 if side[1] == 'f' else -1)
        for p2, ms in places2.items():
            b = m2_low.get(p2)
            if b and (b in gone or b not in parts and not keep_base(b)):
                continue  # hidden (the 1965 Mini's control arms, under scene/exterior)
            m = corner6.search(stem(p2).lower())
            if m and m.group(1) in what and (m.group(2) == side or (len(ms) > 1 or not m.group(2)) and any(
                    x[3][0] * sx > 0 and x[3][2] * sz > 0 for x in ms)):
                return True
        return False

    def own_corner(p):  # one named for no corner: at the corners FH6's carbin draws it
        m = corner6.search(stem(p).lower())
        if not m:
            return False
        what = ('rotor', 'drum') if m.group(1) in ('rotor', 'drum') else (m.group(1),)
        sides = [m.group(2)] if m.group(2) else [s for s in ('lf', 'lr', 'rf', 'rr') if at6(p, s)]
        return bool(sides) and not any(base_draws(what, s) for s in sides)
    own_corners, replaced = [], []
    if own_sk:
        # a base control arm model on no bone (the 1981 Scirocco's one, fixed to the body): FH6's arm isn't made in
        # it, but as the pack's own on FH6's bone; the pack's own stands at the base model's path, so that one isn't
        # hidden (the hiding would be written over the pack's own) and own_carbin() leaves its entry out by its name
        bone2 = {own_key(m['path']): m['bone'] for _, _, m in carbin.all_models(carbin.read(cb))}
        for side in ('lf', 'lr', 'rf', 'rr'):
            k = ('library', 'controlarm' + side)
            b = b_main.get(k)
            if b and k in f_main and parts.get(b) == [f_main[k]] and bone2.get(norm(b).lower()[:-9]) == '<root>':
                del parts[b]
                replaced.append(b)
                own_corners.append(f_main[k])
                notes.append(f'{stem(b)}: it hangs on no bone, so FH6\'s {stem(f_main[k])} is the pack\'s own in its '
                             'place')
    # FH6's caliper or disc in a base model's place that FH6's carbin draws at a corner too where the base car draws
    # nothing of the kind (the Vivio RX-R FE's front calipers at the rear of their side as well; the 1965 Mini has no
    # caliper there). The base car's carbin has no entry to draw it by there. The pack's own carbin, with FH6's
    # skeleton, draws it at every corner as the pack's own, by FH6's entries on FH6's bones, and the base car's
    # models it would have been made in are hidden (own_carbin() leaves their entries out)
    more = []
    for p in sorted({s for b, srcs in parts.items() if zone(b) == 'library' for s in srcs}):
        m = corner6.search(stem(p).lower())
        if not m or m.group(1) == 'controlarm':
            continue
        what = ('rotor', 'drum') if m.group(1) in ('rotor', 'drum') else ('caliper',)
        bare = [s for s in ('lf', 'lr', 'rf', 'rr') if at6(p, s) and not base_draws(what, s)]
        if bare:
            more.append((p, ' and '.join(s.upper() for s in bare)))
    for p, where in more:
        if not (own_sk and b_main.get(('exterior', 'body')) in parts):
            notes.append(f'{stem(p)}: FH6 draws it at {where} too, where {base} draws nothing of the kind, so nothing '
                         'is drawn there (with --carbin fh6 --skeleton fh6 it\'s the pack\'s own at every corner)')
            continue
        was = [b for b, srcs in parts.items() if srcs == [p] and zone(b) == 'library']
        for b in was:
            del parts[b]
            (replaced if norm(b).lower() == norm(p).lower() else gone).append(b)
            notes[:] = [n for n in notes if not n.startswith(f'{stem(b)}: FH6\'s {stem(p)}')]
        used6.discard(p)
        own_corners.append(p)
        notes.append(f'{stem(p)}: FH6 draws it at {where} too, where {base} draws nothing of the kind, so it\'s the '
                     f'pack\'s own at every corner ({", ".join(stem(b) for b in was)} hidden)')
    extras = []
    for k, p in f_main.items():
        if k in b_main or p in used6 or p in own_corners:
            continue
        if k[0] == 'library' and k[1].startswith('wheel'):
            skipped.append(f'{p[:-9]}: {base} draws its front wheel model at every corner')
            continue
        if k[0] == 'library':  # a corner's brake or control arm (rear discs where the base has drums): its own corner only
            if own_sk and own_corner(p):
                own_corners.append(p)
                continue
            skipped.append(f'{p[:-9]}: {base} has no place for it at its corner')
            continue
        extras.append(p)
    host = b_main.get(('exterior', 'body'))
    for p in list(own_corners):
        if host not in parts:
            own_corners.remove(p)
            skipped.append(f'{p[:-9]}: {base} has no place for it at its corner')
            continue
        parts[host].append(p)
        notes.append(f'{stem(p)}: the pack\'s own, on FH6\'s bone for it ({base} draws nothing of the kind at that '
                     f'corner; made on {stem(host)})')
    for k, p in f_slod.items():
        if k in b_slod:
            parts[b_slod[k]] = [p]
        elif k in f_main and b_main.get(k) in parts:
            parts[b_main[k]].append(p)
        elif k in b_main and k not in f_main:
            parts[b_main[k]] = [p]
            lods_all.add(p)
        else:
            extras.append(p)
    # one FH6 draws only with an upgrade fitted (another upgrade of a part, another car body) but named as a stock
    # model, that the base car has no place of its own for: merged, it was on the stock car (the Unimog's caravan body
    # and its two light bars, all at once). Left out; the kits and bodies make it where FH2 has a place for it. (With
    # FH6's own carbin it's drawn as FH6 draws it.)
    for p in list(extras):
        if not own_cb and p.lower() in drawn6 and p.lower() not in at_stock6 | plain6:
            extras.remove(p)
            skipped.append(f'{p[:-9]}: FH6 draws it only with an upgrade fitted, and {base} has no place for it')
    # a showroom LOD's model (the driving LODs): where the base car has no place of their name, it goes where its
    # model goes, not by its own name (the 961's front wheel's went into the rear wheel's part, its model into none)
    mate = {p: f_main[k] for k, p in f_slod.items() if k in f_main}
    # names alike in the same folder (FH6 and FH2 spell a few differently)
    for p in list(extras):
        k, _ = part_key(p)
        if k[1].startswith('glass') or k[0] == 'library' or p in mate:
            continue
        free = {part_key(b)[0][1]: b for b in m2 if b not in parts and folder(b) == folder(p) and zone(b) == zone(p)
                and not part_key(b)[1] and b.lower() not in upgrade}
        close = difflib.get_close_matches(k[1], list(free), 1, 0.85)
        if close:
            parts[free[close[0]]] = [p]
            extras.remove(p)
            notes.append(f'{stem(p)} takes the place of {stem(free[close[0]])} (names alike)')
    # the rest into the model most like it in its folder
    def home(p):
        (z, s), _ = part_key(p)
        host = None
        if s.startswith('glass') and s[5:] in LAMP_GLASS:
            host = b_main.get((z, LAMP_GLASS[s[5:]]))
        if not host and 'mirror' in s:
            host = next((b for b in parts if folder(b) == folder(p) and 'mirrorbase' in stem(b).lower()), None)
        if not host or host not in parts:
            cands = [b for b in parts if zone(b) == z and folder(b) == folder(p) and not stem(b).lower().startswith('glass')
                     and not part_key(b)[1]]
            if not cands:
                fall = {'exterior': 'body', 'interior': 'floor'}.get(z)
                cands = [b for b in parts if part_key(b)[0] == (z, fall)]
            if not cands:
                return None
            host = max(cands, key=lambda b: (common(s, part_key(b)[0][1]), b.lower() not in upgrade,
                                             'structure' in b.lower(), z2.getinfo(real2[b]).file_size))
        return host
    for p in extras:
        host = next((b for b in parts if mate[p] in parts[b]), None) if p in mate else home(p)
        if not host:
            skipped.append(f'{p[:-9]}: no place for it on {base}')
            continue
        parts[host].append(p)
        notes.append(f'{stem(p)} merged into {stem(host)}')
    # a car none of whose body models found a place: not converted. A traffic car is one body with its lamps and cabin
    # (FH5's JEE_Wrangler_Traffic_12: trafficBody_a, trafficHeadlights_a, trafficInterior_a) where the base car has
    # bumpers, doors and wings, so each had "no place" and the pack was FH5's wheels and brakes with every body part
    # of the base car hidden: nothing to see but the wheels, and the build said only that all its parts were made
    if not any(zone(b) == 'exterior' for b in parts):
        lost = [s.split(':')[0].split('/')[-1] for s in skipped if s.endswith(f': no place for it on {base}')]
        raise SystemExit(f'{car["media"]}: none of its body models has a place on {base}' +
                         (f' ({", ".join(lost[:8])})' if lost else '') + ', so there would be no body: not converted'
                         + (' (a traffic car\'s model is one body, not the parts FH2\'s cars are built of)'
                            if any(x.lower().startswith('traffic') for x in lost) else ''))
    # livery stickers into the part their own model went into (bodyLivery_a with body_a, glassFIntLivery_a with
    # glassFInt_a, so a door's stickers go with the door), else as the rest (the WTA's headlight cover stickers,
    # whose lamps it hasn't got: the body)
    for p in sorted(stickers):
        own = re.sub(r'(?i)livery(?=_|$)', '', stem(p), count=1).lower()
        own = {own, re.sub(r'_[b-z]\d*$', '_a', own)}  # bodylivery_b with body_a
        host = next((b for b in sorted(parts) if any(stem(s).lower() in own and zone(s) == zone(p) for s in parts[b])),
                    None) or home(p)
        if not host:
            skipped.append(f'{p[:-9]}: livery stickers with no place for them on {base}')
            del stickers[p]
            continue
        parts[host].append(p)
        notes.append(f'{stem(p)} (livery stickers) merged into {stem(host)}')
    # the maps made from their pictures: a colour map and an opacity map each, in the car's Textures/Livery, under
    # the base car's name (make_car_pack renames them with the rest)
    import swatchbin
    placed = {s for v in parts.values() for s in v}
    inline = {p: v for p, v in inline.items() if p in placed}
    # FH6's paints of the car's own that read a picture of its own (a base livery: the #55 787B's blue, yellow and
    # black; 64 cars): {paint: picture}. The picture is made an FH2 map with the stickers', for FH2's base livery
    # paint (colours()). Such a paint is one under CarColors, or, kept anywhere else in the zip (materials,
    # carLiveries, livery, a folder of the car's name), one a factory colour names for the body: 10 of FH6's cars and
    # 23 of Forza Motorsport's, nearly all race cars (the Furai, the #17 TT RS), whose body was a plain paint in the
    # preview colour while only CarColors was looked in
    sw6 = {norm(n6).split('/')[-1].lower(): n6 for n6 in z6.namelist() if n6.lower().endswith('.swatchbin')}
    body_paint6 = set()  # the factory colours' body paints of the car's own, by their place in the zip
    try:
        import fh6_colours as fcol
        for g6 in fcol.read_colors(z6.read(zip_path(z6, 'ManufacturerColors.bin')))['groups']:
            for e6 in g6['entries']:
                sel6, at6 = e6['sel'], norm(e6['path']).lower()
                if (sel6 & 1 if isinstance(sel6, int) else 'Body' in sel6) and '/_library/' not in at6:
                    body_paint6.add(at6.split('/cars/', 1)[-1].split('/', 1)[-1])
    except Exception:  # no colours, or a file that doesn't read: CarColors' paints alone
        body_paint6 = set()
    paint_pics, sure6 = {}, set()  # sure6: those a factory colour names (first among two files of one name)
    for n6 in z6.namelist():
        at6 = norm(n6).lower()
        named6 = any(at6 == b6 or at6.endswith('/' + b6) for b6 in body_paint6)
        if at6.endswith('.materialbin') and ('/carcolors/' in '/' + at6 or named6):
            mat6 = z6.read(n6)
            pic6 = next((t for t in textures6(mat6) if '_basecoloralpha' in t and t in sw6), None)
            # a paint's shader, or, for a body colour a factory colour names, Motorsport's and FH6's carbon fibre and livery
            # shaders: their picture is the whole livery, carbon where its alpha is clear (dark there in its colour), as on
            # the Mustang GT3, Oreca 07, Corvette Z06 race car and 917 LH: 8 cars, whose bodies came out plain paint
            # (2026-12-10)
            shaders6 = {s.lower() for s in re.findall(rb'(?i)shaders\\([^\\]*)', mat6)}
            if pic6 and (any(b'paint' in s for s in shaders6) or named6 and shaders6 & {b'car_carbonfiber', b'car_livery'}) and (
                    named6 or at6.split('/')[-1] not in sure6):
                paint_pics[at6.split('/')[-1]] = pic6
                if named6:
                    sure6.add(at6.split('/')[-1])
    over_now = default_overrides(cfg, z6, local_materials(z6))
    cut_pics, cut_all = {}, set()  # {a cut-out decal's opacity picture: its paint's colour (linear)}; every such picture
    for p in (*stickers, *inline):
        ov = overrides_for(over_now, [p])
        for n, pth, d in matis(z6.read(real6[p]), fh6=True):
            c = cutout_picture(pth, d, sw6)
            if c:
                cut_all.add(c)
            if c and not ov.get(n, {}).get('hide') and ov.get(n, {}).get('paint'):
                cut_pics.setdefault(c, ov[n]['paint'])
    # one with no paint of its own (in the body's colour: the M2's embossed lettering), or not drawn on the first
    # colour, stays as it was: plain car paint, or hidden
    for v in (*stickers.values(), *inline.values()):
        for c in [c for c in v if c in cut_all and c not in cut_pics]:
            del v[c]
    inline = {p: v for p, v in inline.items() if v}
    livery, labels = {}, set()
    for pic, entry in sorted({x: e for v in (*stickers.values(), *inline.values(),
                                             {x: sw6[x] for x in paint_pics.values()}) for x, e in v.items()}.items()):
        # a library's picture (sticker_pictures() with cfg): read from the library, and in one colour for a key with
        # '@rrggbb' (library_sticker())
        # one of the car's own in one colour (own_sticker()): '@rrggbb' too, with 'm' after it for a mask picture
        lib6 = entry[8:] if entry.startswith('library:') else None
        look6 = pic.split('@')[1] if '@' in pic else None
        tint6 = list(bytes.fromhex(look6.rstrip('m'))) if look6 else None
        hd = swatchbin.fh6_header(library_picture(cfg, lib6) if lib6 else z6.read(entry))
        label = picture_label(car['media'], lib6 or pic.split('@')[0]) + (
            '' if not tint6 else '_clear' if tint6 == STICKER_CLEAR6 else '_' + look6)
        while label.lower() in labels:
            label += '_b'
        labels.add(label.lower())
        item = {'fh6': norm(entry), 'pic': pic, 'label': label, 'w': hd['w'], 'h': hd['h'], 'mips': hd['mips'],
                'fmt': hd['fmt'], 'cut': pic in cut_pics, 'flat': list(cut_pics[pic]) if cut_pics.get(pic) else None}
        if lib6:
            item.update({'library': lib6, 'tint': tint6})
        elif tint6:
            item.update({'tint': tint6, 'mask': look6.endswith('m')})
        for kind in ('diff', 'opac'):
            g = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-livery/{car["media"]}/{pic}/{kind}'.lower())
            ent = f'Textures/Livery/Swatches/{base}_{label}_{kind.upper()}_{g}.swatchbin'
            item[kind] = {'entry': ent, 'guid': str(g),
                          'path': 'Game:\\Media\\cars\\' + base.lower() + '\\' + ent.lower().replace('/', '\\')}
        livery[pic] = item
    if cut_pics:
        notes.append(f'livery: car paint cut out by {len(cut_pics)} opacity picture(s) of the car\'s own '
                     f'({", ".join(livery[c]["label"] for c in sorted(cut_pics) if c in livery)}): FH2\'s decal paint '
                     'with them, in the colour the car\'s first factory colour gives them')
    if livery:
        notes.append(f'livery: {len(stickers)} models of stickers' +
                     (f' and {len(inline)} with stickers among their meshes' if inline else '') +
                     f', their {len(livery)} pictures made FH2 maps '
                     f'(carpaint_livery, {STICKER_DONOR}\'s MatI)')
    for a6, b6 in sorted(paint_pics.items()):
        notes.append(f'base livery: FH6\'s paint {a6[:-12]} reads {livery[b6]["label"]}: FH2\'s base livery paint '
                     f'({BASE_LIVERY[0]}\'s) with it')
    def kept_base(b):  # keep_base(), but a model named as an upgrade version that the stock car draws is stock
        return keep_base(b) and not (zone(b) != 'library' and VARIANT.search(stem(b).lower()) and
                                     norm(b).lower() in at_stock)
    hidden = [b for b in m2 if b not in parts and (not kept_base(b) or b in gone)]
    # a right-side model the FH6 car keeps in its left one (door cards with both sides): hidden as above; one it
    # keeps apart from it isn't in FH6 at all, so is left as the base car's
    kept = [b for b in m2 if b not in parts and kept_base(b) and b not in gone and b not in replaced and
            not stem(b).lower().endswith('_skeleton')]
    if kept:
        notes.append('left as ' + base + '\'s: ' + ', '.join(stem(b) for b in kept))

    # materials
    mats6 = {p: matis(z6.read(real6[p]), fh6=True) for p in m6 if not skip_fh6(p) or p in stickers or p.lower() in at_stock6}
    dark = dark_lamp_codes(mats6)
    unlit = unlit_turn_lamps(mats6)
    tail_brake = tail_glow_lamps(z6, mats6)
    if tail_brake:
        notes.append(f'{len(tail_brake)} brake lamp(s) on tail lamps FH6 shows lit only by their glows '
                     '(tail_glow_lamps()): FH2\'s tail and brake light, as its own tail lamps')
    if unlit:
        notes.append(f'{len(unlit)} lamp(s) with FH6\'s turn signal code that FH6 keeps dark (unlit_turn_lamps()): '
                     'never lit')
    if dark:
        notes.append('lamps FH6 lights only through their glass (light ' + ', '.join(map(str, sorted(dark))) +
                     '): their bulbs and coloured inserts made lamps, their glowing lenses FH2\'s lit lens')
    # the dial faces' pictures, day (BaseColorAlpha) and night (Emissive), and the two FH2 maps made from them (an
    # int_gauges MatI's _gauges_diff and _gauges_lite), in the car's Textures/Gauges under the base car's name
    # (make_car_pack renames them with the rest)
    entries6 = {norm(n).split('/')[-1].lower(): n for n in z6.namelist()}
    lens_made = {}  # the lens pattern pictures made into the pack (lens_picture()), as part_opts() meets them
    pattern_made = {}  # FH6's grain and gloss pictures made into the pack (fh2_patterns.options()), likewise
    gauges = {}
    for _, path, data in (m for v in mats6.values() for m in v):
        t = [x.lower() for x in textures6(data)] if '/specialcase/gaugeface' in path else []
        day, night = dial_pictures(cfg, t, entries6) if t else (None, None)
        if not day or day in gauges:
            continue
        try:
            hd = swatchbin.fh6_header(dial_source(z6, entries6, cfg, day))
        except (ValueError, struct.error, KeyError):  # a picture not as expected: the dial keeps its stand-in
            continue
        item = {'day': norm(entries6[day]) if day in entries6 else 'lib:' + day,
                'night': (norm(entries6[night]) if night in entries6 else 'lib:' + night) if night else None,
                'pic': day, 'w': hd['w'], 'h': hd['h'], 'mips': hd['mips'], 'fmt': hd['fmt']}
        for kind in ('diff', 'lite'):
            g = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-gauges/{car["media"]}/{day}/{kind}'.lower())
            ent = f'Textures/Gauges/Swatches/{base}_gauges_{kind.upper()}_{g}.swatchbin'
            item[kind] = {'entry': ent, 'guid': str(g),
                          'path': 'Game:\\Media\\cars\\' + base.lower() + '\\' + ent.lower().replace('/', '\\')}
        gauges[day] = item
    base_mats = {b: matis(z2.read(real2[b])) for b in m2}
    badge = badge_material(cfg, car['media'], base, [m + ('wheel' if '_wheel' in b.lower() else '',)
                                                      for b, v in base_mats.items() for m in v])
    rotors2 = {part_key(b)[0][1][-2:]: b for b in parts if part_key(b)[0][1].startswith('rotor')}
    lod2 = next((n for b, v in base_mats.items() if folder(b) == 'interiorlod' for n, p, _ in v if 'interior_lod' in p), None)
    local6 = local_materials(z6)
    over6 = default_overrides(cfg, z6, local6)
    if over6:
        notes.append('the first factory colour\'s materials for zones FH2 has none of: ' + ', '.join(sorted(
            {f'{o["zone"]} {o["what"]}' for o in over6.values()})) + f' ({len(over6)} MatIs)')

    def part_opts(b, srcs, mats):
        """The options a base part's conversion gets for the FH6 models made on it (srcs, with their MatIs: mats)."""
        z, (_, key) = zone(b), part_key(b)[0]
        ov6 = overrides_for(over6, srcs)
        opts = list(EVERY) + ['--material', f'_fmnext/badge/mfr_badge_ch1.materialbin={badge}']
        opts += CABIN if z == 'interior' else LABELS_OUT if z == 'exterior' else []
        opts += (twin_options(mats, cfg) + painted_options(mats) + fixed_paint_options(cfg, mats) +
                 grille_options(mats, z, not cfg.get('game')) + background_options(mats) +
                 speaker_options(mats, z) + gauge_options(cfg, z6, base, mats, notes, gauges) +
                 surface_options(cfg, mats, local6, ov6) +
                 __import__('fh2_patterns').options(cfg, mats, local6, pattern_made, (car['media'], base), notes) +
                 __import__('fh2_glass').options(cfg, mats, local6, {
                     __import__('fh6_model').mati_key(m[2]) for s in srcs if 'windows/' in s.lower().replace('\\', '/')
                     for m in mats6.get(s, [])}) +
                 __import__('fh2_paint').wheel_options(cfg, mats, local6, ov6) +
                 __import__('fh2_carbon').options(cfg, mats, local6) +
                 __import__('fh2_patterns').lamp_options(cfg, mats, local6, pattern_made, (car['media'], base)) +
                 __import__('fh2_patterns').wood_options(cfg, mats, local6, pattern_made, (car['media'], base)) +
                 lens_options(cfg, mats, notes, lens_made, z6, (car['media'], base)) +
                 __import__('fh2_glow').options(cfg, mats, local6, pattern_made, (car['media'], base)) +
                 # with FH6's glow carried, glass that glows is lit as the glass it is (fh2_glow), not made a lamp
                 ([] if __import__('fh2_glow').enabled() and not cfg.get('game') else lit_glass_options(mats, dark)) +
                 unlit_options(mats, unlit) +
                 tail_brake_options(mats, tail_brake) +
                 local_options(cfg, local6, mats, notes) +
                 override_options(ov6, mats, sw6, notes))
        if lod2:
            opts += [x for n, p, _ in mats if lod_material(p) for x in ('--material', f'@{n}=base:{lod2}')]
        if key.startswith('glass'):
            g2 = next((n for n, p, _ in base_mats[b] if any(g in p for g in GLASS2)), None)
            if g2:
                opts += [x for n, p, _ in mats if p in GLASS6 for x in ('--material', f'@{n}=base:{g2}')]
            if key in ('glassr', 'glassrint'):
                opts.append('@density:' + '|'.join(str(x) for x in DEFROST))
        opts += ['@all-lods:' + s[:-9] for s in srcs if s in lods_all]
        if key.startswith('wheel'):
            opts += WHEEL
            opts = [wheel_gloss(o) for o in opts]
        if key.startswith('rotor'):
            faces, edges = rotor_materials(mats)
            face, edge = first_donor(cfg, faces) or faces[0], first_donor(cfg, edges) or edges[0]
            opts += ['--material', '_fmnext/brake/brakerotor_ch1.materialbin=' + face,
                     '--material', '_fmnext/brake/rotoredge_ch1.materialbin=' + edge]
            if any(pth.endswith('brake/brakerotor_ch1.materialbin') for _, pth, _ in mats):
                opts.append('@polar:' + face)  # a disc's face (FH6's rear "rotors" are drums on some cars: none)
        if key.startswith('caliper') and key[-2:] in rotors2:
            r2 = rotors2[key[-2:]]
            opts.append(f'@place-by:{r2[:-9]}|{parts[r2][0][:-9]}')
        elif z == 'library' and re.search(r'(rotor|drum).*(lf|lr|rf|rr)(?:_\d+)?$', stem(b).lower()):
            opts.append('@place-by:')  # a disc or drum of one corner: against its wheel (caliper_move())
        st = [s for s in srcs if s in stickers or s in inline]
        if st:
            opts += ['--material', f'{STICKER6}=stock:{STICKER_DONOR}']
            for pic in sorted({x for s in st for x in {**stickers, **inline}[s] if x in livery and '@' not in x}):
                opts += ['--livery', f'{pic}={livery[pic]["diff"]["path"]}|{livery[pic]["opac"]["path"]}']
            # a sticker on a library's picture, or in one colour on the car's own, by its MatI's name: its key says
            # which colour too (library_sticker(), own_sticker())
            by_name6, looks6 = {}, {}
            for s in st:
                for n, pth, d in mats6[s]:
                    if pth != STICKER6:
                        continue
                    own6 = [t for t in textures6(d) if t in sw6]
                    key6 = ((own_sticker(d, sw6) if own6 else library_sticker(cfg, d)) or [None])[0]
                    looks6.setdefault(n, set()).add(key6 or (own6[0] if own6 else None))
                    if key6 in livery:
                        by_name6.setdefault(n, key6)
            for n, key6 in sorted(by_name6.items()):
                opts += ['--livery', f'@{n}={livery[key6]["diff"]["path"]}|{livery[key6]["opac"]["path"]}']
                if len(looks6[n]) > 1:  # the models of one part name two stickers alike: by name, one look for both
                    notes.append(f'livery: {", ".join(stem(s) for s in st)}: two stickers named {n} that look '
                                 f'different go in one part: both get {livery[key6]["label"]}')
            for n in sorted({n for s in st for n, pth, d in mats6[s] if not overrides_for(over6, [s]).get(n, {}).get('hide')
                             and (livery.get(cutout_picture(pth, d, sw6)) or {}).get('flat')}):
                opts += ['--material', f'@{n}=stock:{STICKER_DONOR}']
            for path in sorted({pth for s in st for _, pth, _ in mats6[s]
                                if pth.startswith('_fmnext/carpaint_default/livery_') and pth != STICKER6}):
                opts += ['--material', f'{path}=-']
        ruled ={opts[i + 1].split('=')[0] for i, o in enumerate(opts[:-1]) if o == '--material' and not opts[i + 1].startswith('@')}
        if cfg.get('game') == 'fh5':
            # an FH5 part's own colour, gloss and metal colour on its stand-in (fh5_materials.py, "finishes"): FH5
            # merged FH2's plastics, paints and metals into a few materials and tells them apart in the MatI
            import fh5_materials
            # a material the car keeps in its own folder (FH5's library has no _fmnext, so that is what such a path
            # is here): a stand-in by what its own file says it is (fh5_materials.own_materials()), not its
            # folder's black plastic
            own5 = fh5_materials.own_materials(cfg['fh6'], cfg['fh2'], car['media'], cfg['map'], map_choices(cfg)[0],
                                               mats, opts, lambda c: first_donor(cfg, c))
            opts = fh5_materials.finish_options(cfg['fh6'], cfg['fh2'], map_choices(cfg)[0], mats, opts, own5) + opts
            # and a lamp lens's own colour and pattern (its "lenses"): FH5's patterned lenses are one material
            opts = fh5_materials.lens_options(cfg['fh6'], cfg['fh2'], mats, opts) + opts
            for pth5, o5 in sorted(own5.items()):
                opts = ['--material', f'{pth5}={o5["stand"]}'] + opts
                note = (f'{pth5[len("_fmnext/"):]}: a material of the car\'s own folder (shader {o5["shader"]}): '
                        f'{o5["stand"]}, {o5["how"]}')
                if note not in notes:
                    notes.append(note)
            ruled |= set(own5)
            # a badge among them is made at the model step, from the car's own file and pictures (badge_args_fh5())
            import fh5_badges
            for pth5 in sorted({m[1] for m in mats if m[1].startswith('_fmnext/') and m[1] not in ruled}):
                if fh5_badges.own_badge(cfg['fh6'], f'game:/media/cars/{car["media"].lower()}/materials/{pth5[8:]}'):
                    opts = ['--material', f'{pth5}=basematerials/blkplastic_mgl.materialbin'] + opts
                    ruled.add(pth5)
                    note = (f'{pth5[8:]}: a badge of the car\'s own folder: made from its own file and pictures '
                            '(black plastic if it can\'t be)')
                    if note not in notes:
                        notes.append(note)
        opts = fallback_options(cfg, [m for m in mats if m[1] not in ruled], notes) + opts
        opts += donor_options(cfg, mats, opts, notes)
        return opts

    out_parts, piece_opts = [], {}
    for b in sorted(parts, key=lambda b: (zone(b), b.lower())):
        srcs = parts[b]
        opts = part_opts(b, srcs, [m for s in srcs for m in mats6.get(s, [])])
        out_parts.append([b[:-9], [s[:-9] for s in srcs], opts])
        # a MatI name two of the part's FH6 models give to different MatIs (the R8's carbonfiber_005: carbon fibre
        # in its bumper, a grille in its grille model): an option made for one by its name was the other's too, and
        # the bumper's carbon came out see-through mesh. Each model of such a part is converted with the options
        # by those names that its own MatIs make (Model.part()), and the part's other options as they are.
        by_name = {}
        for s in srcs:
            for n, pth, d in mats6.get(s, []):
                by_name.setdefault(n, set()).add((pth, d))
        clash = {n for n, v in by_name.items() if len(v) > 1}
        if len(srcs) > 1 and clash and any(option_name(o, v) in clash for o, v in zip(opts, opts[1:])
                                           if o in NAMED_OPTIONS):
            rest, n0 = split_named(opts, clash)[1], len(notes)
            piece_opts[b[:-9]] = {s[:-9]: rest + split_named(part_opts(b, [s], mats6.get(s, [])), clash)[0]
                                  for s in srcs}
            del notes[n0:]  # the notes are the part's, made above
            notes.append(f'{stem(b)}: its models name different materials alike ({", ".join(sorted(clash)[:6])}'
                         f'{" ..." if len(clash) > 6 else ""}): each model converted with its own choices for them')

    # AO maps
    reads = carbin.model_ao(cb)
    ao6 = {}
    for n in z6.namelist():
        # FH6's own maps (Swatches) and an older car's (Textures/AO itself: ao_stem())
        if re.match(r'(?i)(?:.*/)?textures/ao/(?:swatches/)?[^/]+\.swatchbin$', norm(n)) and ao_stem(n):
            ao6[ao_stem(n)] = n
    # an older car's map the carbin doesn't name, where it names that map by a bake's id the zip hasn't got: a
    # leftover of an older model. The 205 T16's bumperf_a_AO (its carbin: bumperf_a_ao_ao_vqr6ini, in no zip) was
    # under 30 of 255 on 56% of the bumper's paint, nothing like its shape; left out, fh6_aos() makes the map blank
    named6 = {norm(a.get('path', '')).split('/')[-1].lower()
              for _, _, m in carbin.all_models(carbin.to_fh2(carbin.read(z6.read(next(
                  x for x in z6.namelist() if x.lower().endswith('.carbin')))))) for a in m.get('ao', [])}
    baked = {ao_stem(x).lower() for x in z6.namelist() if '_ao_ao_' in x.lower() and ao_stem(x)}
    for s in [s for s, n in ao6.items() if '_ao_ao_' not in n.lower() and s.lower() not in baked
              and norm(n).split('/')[-1].lower() not in named6
              and any('_ao_ao_' in x and (ao_stem(x) or '').lower() == s.lower() for x in named6)]:
        notes.append(f'AO: {norm(ao6.pop(s)).split("/")[-1]} left out (the carbin names {s} by a bake the game hasn\'t '
                     'got: an older model\'s map)')

    def ao_key(s, media):
        s = s.lower().replace(media.lower(), '<car>')
        return re.sub(r'_a$', '', s)
    # by name only the maps some model of the car reads: FH5's Tachyon has a leftover rear_a and draws its body, boot
    # and rear doors with rear_PART; rear_a went into rear_a_AO by name and those panels were pinned flat
    # (up to the first _ao: the 300 SLR's dash reads dashpad_a_ao_001_ao_<id>, which ao_stem() hasn't a name for)
    read6 = {re.split(r'_ao[_.]', x)[0] for x in named6}
    by6 = {ao_key(s, car['media']): s for s in ao6 if not read6 or s.lower() in read6}
    converted = {b.lower() for b in parts} | {b.lower() for b in hidden}
    ao_pairs, replaced = [], set()
    for a in sorted({a for v in reads.values() for a in v}):
        readers = [m for m, v in reads.items() if a in v]
        if not readers or not all(r in converted for r in readers):
            continue
        k = ao_key(a[:-len('_ao.swatchbin')], base)
        s6 = by6.get(k) or (by6.get(k[:-1]) if k[-1:] in 'lr' else None) or by6.get(k + 'l')
        if s6:
            entry = zip_path(z2, a)
            if entry:
                ao_pairs.append([s6, entry])
                replaced.add(a)
    # a base map no FH6 map is named like: FH6's map that the FH6 models going into its readers read, where they read
    # one between them. FH2's M5 keeps seatL_a_AO, headlights_a_AO, taillights_a_AO and skirts_a_AO; FH6's M5 CS
    # seatF_a, headlightL_a, taillightL_a and skirtL_a. Read at a white place instead, such a part is drawn with no
    # shading at all: the M5 CS's seats at 255 where FH2's own M5's are at 65, so four times as bright wherever the
    # light is all ambient (a tunnel, a quarry at night), which reads as a glow
    reads6 = {}
    for _, _, m in carbin.all_models(carbin.to_fh2(carbin.read(z6.read(next(n for n in z6.namelist()
                                                                            if n.lower().endswith('.carbin')))))):
        # the car's own maps, not the library's; those it names and hasn't got too: Motorsport's A45 '13 names rear_a
        # for its body and has none, its plate's plateeu_a was the one map left, went into rear_a_AO, and the body
        # read the plate's picture (fh6_aos() makes such a map blank, for the car's shape to shade)
        paths = [norm(x.get('path', '')).lower() for x in m.get('ao', [])]
        reads6.setdefault(own_key(m['path']), set()).update(
            ao_stem(p.split('/')[-1]) for p in paths if ao_stem(p.split('/')[-1]) and '/_library/' not in p)
    low6 = {s.lower(): s for s in ao6}
    srcs_of = {b.lower(): srcs for b, srcs in parts.items()}
    for a in sorted({a for v in reads.values() for a in v} - replaced):
        readers = [m for m, v in reads.items() if a in v]
        if not readers or not all(r in converted for r in readers):
            continue
        got = {s for r in readers for src in srcs_of.get(r, []) for s in reads6.get(norm(src)[:-9].lower(), ())}
        if len(got) > 1:  # parts merged in read maps of their own (the Tachyon's plates in its body): the readers' own
            got = {s for r in readers for s in reads6.get(norm((srcs_of.get(r) or [''])[0])[:-9].lower(), ())} or got
        entry = zip_path(z2, a)
        if entry and len(got) == 1 and next(iter(got)) in low6:
            ao_pairs.append([low6[next(iter(got))], entry])
            replaced.add(a)
    for row in out_parts:
        aos = reads.get((row[0] + '.modelbin').lower(), [])
        if aos and not any(a in replaced for a in aos):
            row[2].append('@ao-flat:' + aos[0][:-len('.swatchbin')])

    d6 = fh6_db(cfg)
    import fh6specs
    rows = fh6specs.stock(d6, car['id']) or {}
    # body parts FH6 has no upgrades for (a race car's): plain parts of FH6's models (Model.plain_parts()); the base
    # car's kits of them out of the database too (fh6specs)
    by_table = {t: k for k, t in UPGRADE_TABLE.items()}
    base_upg = {u['type']: u for u in carbin.read(cb)['upgradable']}
    # the base car's own kits too, where it's the FH6 car's own body (same_body(): the same car or a model year of it;
    # the WTAC race car's family is 0, so it gets none): those of the makers FH6 hasn't for that part (the S15's INGS,
    # Top Secret, Trial and C-West), moved to sit on FH6's body (kit_carbin())
    d2 = fh2_db(cfg)
    base_row = d2.execute('SELECT Id, FamilyBodyID FROM Data_Car WHERE MediaName = ?', (base,)).fetchone()
    base_kits = []  # [carbin part type, [the base car's kit n's kept]]
    # (not a mod car's, --source: its body is its own, whatever car it replaces, and the base car's kits are that car's)
    if base_row and same_body(d6, car['id'], d2, base) and not cfg.get('source'):
        rows6 = fh6specs.kit_rows(d6, car['id'], d2)
        for t, (what, typ, _, _) in fh6specs.KITS.items():
            u = base_upg.get(typ)
            if not u:
                continue
            mk = next(c for c in fh6specs.cols(d2, t) if c.lower() == 'manufacturerid')
            low6 = {k.lower(): k for r in rows6.get(t, []) for k in r}
            makers6 = {r[low6['manufacturerid']] for r in rows6.get(t, [])} if 'manufacturerid' in low6 else set()
            key = 'Ordinal' if fh6specs.ROWS[what][1].startswith('Ordinal') else \
                next(c for c in fh6specs.cols(d2, t) if c.lower() == 'carbodyid')
            v = base_row[0] if key == 'Ordinal' else base_row[0] * 1000
            drawn = {i for ids, m in u['shared'] for i in ids}
            keep = [i % 1000 for i, m in d2.execute(f'SELECT Id, [{mk}] FROM [{t}] WHERE [{key}] = ? AND IsStock = 0 '
                                                     'ORDER BY Id', (v,))
                    if m not in makers6 and i in drawn and 0 < i % 1000 < 200]
            if keep:
                base_kits.append([typ, keep])
                notes.append(f'{UPGRADE_NAME[typ]}: {base}\'s own kits {", ".join(map(str, keep))} too (makers FH6 hasn\'t '
                             f'for it; the same car body), moved to sit on FH6\'s')
    kept_types = {typ for typ, _ in base_kits}
    stock_only = sorted(by_table[t] for _, t in fh6specs.stock_only(d6, car['id'])
                        if by_table.get(t) in base_upg and by_table[t] not in kept_types)
    if stock_only:
        notes.append('FH6 has no upgrades for its ' + ', '.join(f'{UPGRADE_NAME[k]} ({len(base_upg[k]["upgrades"]) - 1} of '
                                                                  f'{base}\'s left out)' for k in stock_only) +
                     ': drawn as plain parts, FH6\'s models at every level')
    # body kits: FH6's on its stock body (fh6specs.kit_rows(): the levels FH2 uses), of the types the base car has an
    # upgradable part for; their models converted on their own (Model.kit_parts()) on the base part their stock
    # model's made on, the carbin's part made FH6's (Model.kit_carbin()), the rows FH6's (fh6specs.kits_sql(), pack.ini
    # kits =). FH6's other car bodies (its widebody kits) FH2 hasn't
    kits, kit_models = [], []
    cb6 = carbin.to_fh2(read_carbin6(z6.read(next(n for n in z6.namelist() if n.lower().endswith('.carbin')))))
    u6_by = {u['type']: u for u in cb6['upgradable']}
    made_of = {}  # FH6 model (scene/..., lower) -> the plan part it's in
    for b, srcs in parts.items():
        for s in srcs:
            made_of[norm(s)[:-9].lower()] = b[:-9]
    files6 = {norm(n)[:-9].lower(): norm(n)[:-9] for n in real6}
    for t, rows6 in fh6specs.kit_rows(d6, car['id'], fh2_db(cfg)).items():
        typ = fh6specs.KITS[t][1]
        u6 = u6_by.get(typ)
        if typ not in base_upg or not u6:
            notes.append(f'{UPGRADE_NAME[typ]} kits: {"FH6" if not u6 else base} has no upgradable part for them, so none')
            continue
        stock6 = {g['id'] for g in u6['upgrades'] if g['stock'] and g['parent_stock']}  # the own body's, any n
        stock_keys = {own_key(m['path']) for ids, m in u6['shared'] if stock6 & set(ids)}
        by_n, keys = [], []
        # a part removal ("remove the rear wing", Level 4, RequiresGraphics 0, the car's own maker, a few kg off) has
        # nothing to draw: FH6's carbin has no upgrade for it, as FH2's has none for 103 of its own 116 such rows
        removals = [r['Id'] % 1000 for r in rows6 if r.get('RequiresGraphics') == 0]
        for r in rows6:
            n = r['Id'] % 1000
            drawn = sorted({own_key(m['path']) for ids, m in u6['shared'] if r['Id'] in ids})  # its carbin Id is its row's
            by_n.append([n, drawn])
            keys += [k for k in drawn if k not in stock_keys and k not in keys]
        ok_keys = []
        for k in keys:
            why = None if k in files6 else 'not in its zip'
            if not why and stem(k).lower().startswith('plate') and not PLATES_ON[0]:
                why = 'a number plate'
            if why:
                notes.append(f'{UPGRADE_NAME[typ]} kits: {stem(k)} left out ({why})')
                continue
            # the base part its stock model is in: bumperF_b on bumperF_a's, wing_race__SLOD on wing_a's, else the
            # one the type's first stock model is in
            sib = re.sub(r'_(?:[b-z]|rally|offroad|drift|wide|widebody|street|sport|race)\d*(?:__slod)?$', '_a', k)
            part = made_of.get(sib) or next((made_of[s] for s in sorted(stock_keys) if s in made_of), None)
            if not part:  # FH6 draws nothing there at stock (the S15's wing): the base car's stock model of the type
                ub = base_upg[typ]
                sid = {g['id'] for g in ub['upgrades'] if g['stock']}
                mine = [own_key(m['path']) for ids, m in ub['shared'] if sid & set(ids)]
                part = next((b[:-9] for b in m2 for x in mine if norm(b)[:-9].lower() == x), None)
            if not part:
                notes.append(f'{UPGRADE_NAME[typ]} kits: {stem(k)} left out (no part of {base}\'s to make it on)')
                continue
            src = files6[k] + '.modelbin'
            kit_models.append([files6[k], part, part_opts(part + '.modelbin', [src], matis(z6.read(real6[src]), fh6=True))])
            ok_keys.append(k)
        # FH6's stock models of the type the plan put in another part (the S15's skirtL_a in body_a, as the base car's
        # stock skirt is hidden): their own models, drawn by the type's stock upgrade, so a kit takes their place
        ub = base_upg[typ]
        sid = {g['id'] for g in ub['upgrades'] if g['stock']}
        base_stock = {own_key(m['path']) for ids, m in ub['shared'] if sid & set(ids)}
        stock_own = []
        for sk in sorted(stock_keys):
            b = made_of.get(sk)
            if not b or b.lower() in base_stock or sk not in files6:
                continue
            src = files6[sk] + '.modelbin'
            parts[b + '.modelbin'].remove(src)
            if not parts[b + '.modelbin'] and (b + '.modelbin').lower() in plain2:
                # the base car's own model left with nothing of FH6's in it, a plain part (drawn on every car): hidden,
                # or it's drawn beside the kit's (the '73 911's RUF headlight glass under FH6's, the Unimog's LM002
                # headlights)
                hidden.append(b + '.modelbin')
            kit_models.append([files6[sk], b, part_opts(b + '.modelbin', [src], matis(z6.read(real6[src]), fh6=True))])
            stock_own.append(sk)
            notes.append(f'{stem(sk)}: out of {stem(b)}, a model of its own drawn by the {UPGRADE_NAME[typ]} stock upgrade, '
                         'as FH6\'s kits take its place')
        kits.append({'type': typ, 'table': t, 'by_n': by_n, 'kit_keys': ok_keys, 'stock_own': stock_own,
                     'removals': removals})
        notes.append(f'{UPGRADE_NAME[typ]} kits: FH6\'s {len(by_n)} ({", ".join(str(n) for n, _ in by_n)}), '
                     f'{len(ok_keys)} models of their own, on {base}\'s {UPGRADE_NAME[typ]} part')
    # FH6's other car bodies (its widebody kits: a car body upgrade with a body row, bumpers, skirts and a hood of its
    # own; fh6specs.body_rows()): FH2's Body Kit conversion, which FH2 has whole and no stock car uses (fh6specs'
    # BODY_BLOCK note). With the FH6 car's own carbin (--carbin fh6) each is drawn as FH6's carbin draws it
    # (Model.body_carbin()): the models only another body draws are converted on their own, as they are
    # (Model.body_parts()), each on the base part its _a model is made on, else the body's
    bodies, body_models = [], []
    raw6 = read_carbin6(z6.read(next(n for n in z6.namelist() if n.lower().endswith('.carbin'))))
    u2 = next((u for u in raw6['upgradable'] if u['type'] == 2), None)
    if u2:
        drawn2 = {g['id'] for g in u2['upgrades']}
        rows_b = [b for b in fh6specs.body_rows(d6, car['id']) if b['row']['Id'] in drawn2]
        made_now = {norm(s)[:-9].lower() for v in parts.values() for s in v} | {norm(k[0]).lower() for k in kit_models}
        body_part = next((made_of[k] for k in sorted(made_of) if k.endswith('/body_a')), None)
        seen = {}
        for b in rows_b:
            mine = []
            for u in raw6['upgradable']:
                ids_b = {b['row']['Id']} if u['type'] == 2 else \
                    {g['id'] for g in u['upgrades'] if g['body'] == b['body6']}
                mine += [own_key(m['path']) for ids, m in u['shared'] if ids_b & set(ids)]
            models = []
            for k in dict.fromkeys(mine):
                if k in made_now:
                    continue
                if k not in seen:
                    why = None if k in files6 else 'not in its zip'
                    if not why and stem(k).lower().startswith('plate') and not PLATES_ON[0]:
                        why = 'a number plate'
                    sib = re.sub(r'_(?:[b-z]|rally|offroad|drift|wide|widebody|street|sport|race)\d*(?:__slod)?$',
                                 '_a', k)
                    part = made_of.get(sib) or body_part
                    if not why and not part:
                        why = f'no part of {base}\'s to make it on'
                    if why:
                        notes.append(f'body kits: {stem(k)} left out ({why})')
                        seen[k] = False
                    else:
                        src = files6[k] + '.modelbin'
                        body_models.append([files6[k], part,
                                            part_opts(part + '.modelbin', [src], matis(z6.read(real6[src]), fh6=True))])
                        seen[k] = True
                if seen[k]:
                    models.append(k)
            bodies.append({'n': b['n'], 'k': b['k'], 'id6': b['row']['Id'], 'body6': b['body6'],
                           'maker': b['row'].get('ManufacturerID'), 'models': models})
        if bodies:
            notes.append(f'body kits: FH6\'s {len(bodies)} other car bod{"y" if len(bodies) == 1 else "ies"} '
                         f'({", ".join(str(b["n"]) for b in bodies)}) as FH2\'s Body Kit conversion, '
                         f'{len(body_models)} models of their own, as FH6 has them (with --carbin fh6; without it '
                         'they\'re left out)')
    if kits:
        # kit models the plan put in a part of their own (wing_race__SLOD, a showroom LOD of the base car's race wing:
        # its name isn't an upgrade version's) are the kits' now; the plan's parts as they're left
        kit_keys = {x for k in kits for x in k['kit_keys']}
        for b in list(parts):
            gone = [s for s in parts[b] if norm(s)[:-9].lower() in kit_keys]
            for s in gone:
                parts[b].remove(s)
                notes.append(f'{stem(s)}: a body kit\'s model, not {stem(b)}\'s')
            if not parts[b]:
                del parts[b]
        out_parts = [[b, [s for s in srcs if s + '.modelbin' in parts.get(b + '.modelbin', [])], opts]
                     for b, srcs, opts in out_parts if parts.get(b + '.modelbin')]
    # every showroom LOD has a place of its own: the base car's (above), or, where it's in another model's part (its
    # own model's, or the one it was merged into), one made for it (slod_models, as kit_models: made on that part,
    # with its options), which the pack's own carbin draws by an entry of its own (Model.slod_parts(), own_carbin()).
    # The base car's carbin has no entry for it, so with that carbin it's merged into that part again (plan_parts()).
    # A corner part's stays in its model's: the base car's carbin draws those, whichever carbin the pack has. One
    # that's a part's first model is the part's (no model of its own in FH6: the base car's place, at every LOD)
    slod_models = []  # [FH6 model, the base part it's made on, options, the model it comes after in that part]
    for b, srcs, opts in out_parts:
        if zone(b) != 'library' and not part_key(b)[1]:
            slod_models += [[s, b, list(opts), srcs[i]] for i, s in enumerate(srcs[1:]) if part_key(s)[1]]
            srcs[:] = [s for i, s in enumerate(srcs) if not (i and part_key(s)[1])]
    shift = (rows.get('drivetrain') or {}).get('ShiftSystemID')
    redline = (rows.get('camshaft') or rows.get('motor') or {}).get('RedlineRPM')
    # every FH2 car's name is taken, the base's too: 177 FH6 cars are in FH2 under the same name, and a pack named as
    # its base is refused (make_car_pack: the game already has a car called that)
    taken = set(have) | {os.path.basename(p) for p in glob.glob(os.path.join(cfg['azimuth'], 'fh2-cars', '*', 'media', 'cars', '*.zip'))}
    # a pack of this FH6 car installed already: its name and folder again (a re-install replaces it, and keeps its
    # car Id)
    home = None
    for ini in glob.glob(os.path.join(cfg['azimuth'], 'fh2-cars', '*', 'pack.ini')) if cfg['azimuth'] else []:
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        try:
            cp.read(ini, encoding='utf-8')
        except configparser.Error:
            continue
        for sec in cp.sections():
            # (a mod car's, --source: the same mod's pack, and under the name it's given now when it's given one)
            if sec.startswith('car ') and cp[sec].get('fh6', '').lower() == car['media'].lower() and \
                    cp[sec].get('base', '').lower() == base.lower() and not media and same_source(cfg, cp[sec]) and \
                    (not cfg.get('source_name') or cp[sec].get('name', '').strip().lower() == cfg['source_name'].lower()):
                media = sec[4:]
                home = os.path.basename(os.path.dirname(ini))
                notes.append(f'{media}: the name of the pack of it installed already, and its folder ({home}): '
                             'installing it replaces that pack')
    taken_names = {t[:-4] if t.endswith('.zip') else t for t in taken}
    if not media and cfg.get('source') and cfg.get('source_name'):
        media = mod_media(car['media'], cfg['source_name'], cfg.get('source_year') or car['year'], base, taken_names)
    media = media or pack_media(car['media'], base, taken_names)
    if len(media) != len(base):
        raise SystemExit(f'--media {media}: it must be {len(base)} characters, as {base} is')
    if media.lower() in have:
        raise SystemExit(f'--media {media}: FH2 has a car called that already; give another name')
    the_id, id_why, id_notes = car_id(cfg, car['media'], media, chosen_id)
    notes += id_notes
    notes.append(f'the dash displays are {base}\'s page (FH6\'s screens may show part of it in the wrong place)')
    alike = sound_alike(cfg, car['id'], car['media'], base)
    if electric:
        # FH2's one electric car's sound (its Data_Motor's name): the stock sound of an electric car
        alike = (fh6specs.MOTOR_SOUND, fh6specs.MOTOR_SOUND) if os.path.isfile(os.path.join(
            cfg['fh2'], 'media', 'audio', 'fmodanthem', 'durango', f'PG_{fh6specs.MOTOR_SOUND}.bank')) else None
        notes.append('an electric car: FH6\'s motor, its torque curve and motor parts (as FH2\'s Tesla has its own), no '
                     'engine rows' + (f'; its sound, unless FH6\'s own is ready (audio), the Tesla\'s' if alike else ''))
    elif alike:
        notes.append(f'engine sound, unless FH6\'s own is ready (audio): {alike[0]}\'s, the FH2 engine most like it')
    if shift == 2:
        notes.append('it shifts with paddles: paddle locators added')
    code = (d6.execute('SELECT m.ManufacturerCode FROM Data_Car c JOIN List_CarMake m ON m.ID = c.MakeID WHERE c.Id = ?',
                       (car['id'],)).fetchone() or [None])[0]
    # FH6's engine name, where it's text (1.0L I4), not a string key
    engine_name = ((rows.get('engine') or {}).get('EngineName') or (rows.get('motor') or {}).get('MotorName') or '').strip()
    engine_name = engine_name if engine_name and not engine_name.startswith('_&') else None
    maker = None
    if code and not fh2_db(cfg).execute('SELECT 1 FROM List_CarMake WHERE upper(ManufacturerCode) = ?', (code.upper(),)).fetchone():
        # a maker FH2 hasn't got: the pack adds it to the game's makers (makers.py), found in game on the Chevron
        # B16 and Brabham BT8 (2026-12-08), which sat under Ford and Ferrari, their base cars' makes
        maker = new_maker(cfg, d6, car['id'])
        if maker:
            code = maker['code']  # the one code for the maker whichever game the car is from (makers.describe())
            notes.append(f'FH2 has no maker {code}: the pack adds {maker["name"]} to the game\'s makers (row {maker["id"]}, '
                         + ('with its badge' if maker.get('logo') else f'under {base}\'s maker\'s badge: the games\' files '
                            'have none for it') + '), where the platform can name it (2.9.3 on); on an older platform '
                         f'it\'s listed under {base}\'s make')
        else:
            notes.append(f'FH2 has no maker {code}, and the games\' files give no name for it: it\'s listed under '
                         f'{base}\'s make')
            code = None
    group, group_why = fh2_group(cfg, car)
    if group:
        import fh2_bucket
        notes.append(f'its car group in FH2: {fh2_bucket.name(group)} ({group_why})')
    data, data_why = data_template(cfg, car['id'], base)
    if data.lower() != base.lower():
        notes.append(f'its engine, drivetrain, brakes, suspension and tyres: {data}\'s rows ({data_why}), FH6\'s values on them')
    if cfg.get('game') == 'fh5':
        notes.insert(0, f'a Forza Horizon 5 car: its models, carbin and other files are FH5\'s {car["media"]}, on the FH5 '
                        'material map; ' +
                        ('FH6 hasn\'t got this car: its name, year, price and mechanical rows are FH5\'s own, the '
                         'rows put in FH6\'s terms by what the cars both games have show (fh5_db.py); its picture '
                         'is FH5\'s; its engine sound is an FH2 engine\'s' if fm_only(cfg, car['id']) else
                         'its name, year, price, mechanical rows and engine sound are FH6\'s of the same car; its '
                         'picture is FH5\'s'))
    if cfg.get('game') == 'fm' and not is_mod(cfg):
        notes.insert(0, f'a Forza Motorsport car: its models, carbin, colours, lights and collision hull are Motorsport\'s '
                        f'{car["media"]}; its materials and pictures are found in FH6\'s libraries (a picture FH6 hasn\'t '
                        'got in Motorsport\'s); ' +
                        ('FH6 hasn\'t got this car: its name, year, price and mechanical rows are Motorsport\'s own, '
                         'the rows put in FH6\'s terms by what the cars both games have show (fm_db.py); its picture '
                         'is Motorsport\'s; its engine sound is an FH2 engine\'s' if fm_only(cfg, car['id']) else
                         'its name, year, price, mechanical rows and engine sound are FH6\'s of the same car; its '
                         'picture is Motorsport\'s'))
    if is_mod(cfg):
        notes.insert(0, f'a mod car ({cfg.get("source_label")}): made as {car["media"]}, the FH6 car it replaces. FH6 knows it '
                        'by that car\'s name, year, price, picture and mechanical rows, so it has them here too unless '
                        'it\'s given its own: --name, --short, --year, --price, --thumbnail <picture>, --data <FH2 car>')
    look = mod_look(cfg, car['id'])
    if look:
        notes.append(f'made as its own database ({os.path.basename(cfg["fh6_db"])}) says it\'s meant to be seen: ' +
                     '; '.join(look['said']) + '. ' +
                     ('That car body\'s wheelbase, track, tyre widths and weight are the car\'s own. '
                      if look.get('body') else '') +
                     ('Those springs are its stock ones, at their lowest ride height.' if look.get('springs') else ''))
    # (its track is that body's then: the mod's maker's own, not a measure of its bodywork)
    wider = None if look.get('body') else track_wider(cfg, car['media'])
    if wider:
        notes.append(f'its track: {wider[0] * 100:+.1f} cm front, {wider[1] * 100:+.1f} cm rear on FH6\'s (the mod\'s painted '
                     'bodywork against the replaced car\'s, at the wheels), so its wheels sit in its own arches')
    return {'fh6': car['media'], 'fh6_id': car['id'], 'base': base, 'media': media, 'name': car['name'], 'make': code,
            'maker': maker,
            'track_wider': wider, 'look': {k: v for k, v in look.items() if k != 'said'},
            'source': ' '.join(x for x in (cfg.get('game'), (cfg.get('source_label') or 'mod') if is_mod(cfg)
                                           else None) if x) or None,
            **({'game': cfg['game']} if cfg.get('game') else {}),
            'engine_name': engine_name, 'data': data, 'data_why': data_why, 'car_id': the_id, 'car_id_why': id_why,
            'group': group, 'group_why': group_why,
            'short': short_with_year(car['short'], car['year']), 'year': car['year'],
            'price': int(car['price'] or 0) or 100000, 'shift': shift, 'redline': redline, 'parts': out_parts,
            'piece_opts': piece_opts,
            'hidden': [h[:-9] for h in hidden], 'ao': ao_pairs, 'livery': list(livery.values()), 'notes': notes,
            'paint_pics': {a6: livery[b6]['diff']['path'] for a6, b6 in paint_pics.items()},
            'gauges': list(gauges.values()), 'lenses': [x for x in lens_made.values() if x],
            'patterns': list(pattern_made.values()),
            'own_corners': [s[:-9] for s in own_corners],
            'skipped': skipped, 'stock_only': stock_only, 'kits': kits, 'kit_models': kit_models, 'base_kits': base_kits,
            'bodies': bodies, 'body_models': body_models, 'slod_models': slod_models, 'lib_short': lib_names,
            'sound_alike': list(alike) if alike else None, 'electric': electric,
            # a mod car under the FH6 car's own name (no --name) is <that car's pack>-mod: the game's car, converted too,
            # is another pack (rename() gives a named one its name's)
            'pack': home or re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', car['short']).encode('ascii', 'ignore')
                           .decode().lower()).strip('-') + ('-' + cfg['game'] if cfg.get('game') else '')
            + ('-mod' if is_mod(cfg) else '')}


def plan_parts(p):
    """plan()'s parts as the pack is built: with the FH6 car's own carbin (p['carbin']) as they are, its showroom
    LODs' own places (slod_models) beside them; with the base car's carbin, which has no entry to draw those by, each
    back in the part it's made on, after the model it came after (merged into the part). (parts, slod_models)."""
    parts, slods = [[b, list(srcs), opts] for b, srcs, opts in p['parts']], list(p.get('slod_models') or [])
    if p.get('carbin') != 'fh6':
        for src, part, _, before in slods:
            srcs = next(srcs for b, srcs, _ in parts if b == part)
            srcs.insert(srcs.index(before) + 1, src)
        slods = []
    return parts, slods


def show_plan(p):
    parts, slods = plan_parts(p)
    lines = [f"{p['short']} ({p['fh6']}) on {p['base']} as {p['media']}, pack {p['pack']}",
             f"mechanical rows: {p.get('data') or p['base']}'s ({p.get('data_why') or 'the base car'})",
             f"car Id: {p.get('car_id') or 'none'}" + (f" ({p['car_id_why']})" if p.get('car_id_why') else ''), '',
             f"{len(parts)} parts:"]
    for b, srcs, opts in parts:
        extra = [o for o in opts if o.startswith('@')]
        lines.append(f'  {b.split("/")[-1]:32} <- ' + ' + '.join(s.split('/')[-1] for s in srcs) +
                     (f'   [{", ".join(extra)}]' if extra else ''))
    if slods:
        lines.append(f'{len(slods)} showroom LODs in places of their own (made on the part shown):')
        lines += [f'  {s.split("/")[-1]:32} on {b.split("/")[-1]}' for s, b, _, _ in slods]
    lines += [f"{len(p['hidden'])} hidden: " + ', '.join(h.split('/')[-1] for h in p['hidden']),
              f"{len(p['ao'])} AO maps: " + ', '.join(f'{a} -> {b.split("/")[-1]}' for a, b in p['ao'])]
    if p.get('livery'):
        lines.append(f"{len(p['livery'])} livery pictures: " +
                     ', '.join(f"{x['label']} ({x['w']}x{x['h']} {x['fmt']})" for x in p['livery']))
    if p.get('gauges'):
        lines.append(f"{len(p['gauges'])} dial pictures: " +
                     ', '.join(f"{x['day'].split('/')[-1]} ({x['w']}x{x['h']} {x['fmt']}, "
                               f"{'with' if x['night'] else 'no'} night picture)" for x in p['gauges']))
    if p.get('lenses'):
        lines.append(f"{len(p['lenses'])} lens pattern picture{'s' * (len(p['lenses']) != 1)} made from FH6's: " +
                     ', '.join(x['pic'].rsplit('_', 2)[0] + (f" turned {x['turn']}" if x.get('turn') else '') +
                               (' (a reflector\'s: no opacity)' if not x.get('glass', True) else
                                f' (its opacity at {x["soft"]:g}, a clear lens)' if x.get('soft') else
                                '' if x.get('opacity') else ' (opacity from its slope)')
                               for x in p['lenses']))
    lines += ['', 'Notes:']
    lines += ['  ' + n for n in p['notes']] + ['', 'Not converted:'] + ['  ' + s for s in p['skipped']]
    if p.get('carbin') == 'fh6':
        lines += ['', 'Carbin: the FH6 car\'s own (an experiment): each model above converted on its own, at its own '
                  'path, against the base part shown; the base car\'s corner parts, lamps\' models and upgrade Ids']
    return '\n'.join(lines)


# ------------------------------------------------------------------------------------------------------------- sound

SYNTH_DEFAULT = '0.8.0'  # the SynthWrapper a sound is made for when --synth doesn't say (audio_plan())


def plan_missing(a):
    """The sets and one-shots of a sound plan (audio_plan()) that aren't decrypted or decoded yet."""
    return ([s for s, d in (a.get('sets') or {}).items() if not d] +
            [k for k, (_, w) in (a.get('oneshots') or {}).items() if not w])


def synth_parts(synth):
    """--synth <SynthWrapper version>: whether the engine sound is to be made for 0.8.0 or later, which also plays
    FH6's turbo, gearbox and cabin sets, blow-off valves, gear lever and reverse tone. An older version (0.7.4):
    False, the sound 0.7.4 plays. An older SynthWrapper refuses a manifest with the new lines and the car then
    plays its stock FH2 sound. Not said at all: audio_plan() takes SYNTH_DEFAULT."""
    if not synth:
        return False
    if not re.fullmatch(r'\d+(\.\d+){1,2}', synth):
        raise SystemExit(f'--synth {synth}: a SynthWrapper version is wanted (0.8.0)')
    return version_tuple(synth)[:2] >= (0, 8)


def audio_plan(cfg, which, synth=None):
    """The car's engine sound in FH6 and what it needs: {sets: {set: found folder or None}, oneshots: {kind: (bank,
    [WAVs])}, specs (make_manifest.py), groups (fh6_grains_to_fh2.py), scalar, notes}. synth: see synth_parts(); with
    it the plan has FH6's other parts too, and says so ('synth': the version, make_manifest.py's --for=). Not said
    (None): SYNTH_DEFAULT's, unless only FH6's files for those other parts are missing: then the plan without them,
    which names what's missing ('without') so the car still gets FH6's sound."""
    if synth is None:
        full = audio_plan(cfg, which, SYNTH_DEFAULT)
        lacks = plan_missing(full)
        if not lacks or not full.get('synth'):
            return full
        basic = audio_plan(cfg, which, '0.7.4')
        if not basic.get('groups') or plan_missing(basic):
            return full
        return dict(basic, without=lacks, notes=basic['notes'] + [
            f'{len(lacks)} of FH6\'s files for its turbo, gearbox, cabin or gear lever sounds aren\'t decrypted or '
            f'decoded (audio {which} --synth {SYNTH_DEFAULT} lists them): the sound is planned without those parts'])
    v8 = synth_parts(synth)
    car = find_car(cfg, which)
    audio6 = os.path.join(data6(cfg), 'media', 'audio')
    xml = os.path.join(audio6, 'modularcars', car['media'] + '-Engine.xml')
    # a mod car's own sound (--source: the mod's audio\modularcars\<car>-Engine.xml, which names FH6's sets as the
    # game's own does: an E38 in the M5's place has a V12's) in place of the sound of the car it replaces
    own = os.path.join(cfg.get('source_audio') or '', car['media'] + '-Engine.xml')
    mod_xml = bool(cfg.get('source_audio')) and os.path.isfile(own)
    if mod_xml:
        xml = own
    if not os.path.isfile(xml):
        return {'xml': None, 'notes': ['FH6 has no granular engine sound for it'], 'sets': {}, 'oneshots': {}}
    root = ET.parse(xml).getroot()
    chans, profiles = {}, {}
    for ch in root.iter('Channel'):
        if ch.get('Stock'):
            chans[ch.get('Name')] = [ch.get(lv) for lv in LEVELS]
        elif ch.get('Profile'):
            profiles[ch.get('Name')] = ch.get('Profile')
    props = {p.get('Name'): p.get('Value') for p in root.iter('Property')}
    notes = [f'its engine sound is the mod\'s own ({xml})'] if mod_xml else []
    sets = set()
    E, X, I = chans.get('Engine', [None] * 4), chans.get('Exhaust', [None] * 4), chans.get('Intake', [None] * 4)
    # a set FH6 names but doesn't ship (28 such names, about 70 cars; two misspelt): the one meant when only its
    # _Eng/_Exh/_Int suffix is wrong, else none at that level (the group is silent there, as it is in FH6)
    unshipped = {}
    for name, chan, suffix in (('Engine', E, 'Eng'), ('Exhaust', X, 'Exh'), ('Intake', I, 'Int')):
        for lv in range(4):
            s = chan[lv]
            if not s or os.path.isfile(os.path.join(audio6, 'enginesynth', s + '.zip')):
                continue
            meant = re.sub(r'(_[A-Za-z]+)?$', '_' + suffix, s, count=1)
            if os.path.isfile(os.path.join(audio6, 'enginesynth', meant + '.zip')):
                chan[lv] = meant
                unshipped.setdefault((name, s, meant), []).append(LEVELS[lv])
            else:
                chan[lv] = None
                unshipped.setdefault((name, s, None), []).append(LEVELS[lv])
    for (name, s, meant), lvs in unshipped.items():
        notes.append(f'FH6 names {name} set {s} ({", ".join(lvs)}) but doesn\'t ship it: ' +
                     (f'{meant} instead' if meant else 'that group is silent there'))

    def take(s):
        return re.sub(r'_(Eng|Exh|Int)$', '', s or '')

    def runs(levels):
        out, cur = [], []
        for lv in sorted(levels):
            if cur and lv != cur[-1] + 1:
                out.append(cur)
                cur = []
            cur.append(lv)
        return out + ([cur] if cur else [])
    groups, specs = [], []
    if not any(E):
        return {'xml': xml, 'notes': ['its engine sound has no Engine channel'], 'sets': {}, 'oneshots': {}}
    for e in dict.fromkeys(s for s in E if s):
        elv = [lv for lv in range(4) if E[lv] == e]
        same = [lv for lv in range(4) if X[lv] and take(X[lv]) == take(e)]
        other = [lv for lv in range(4) if lv not in same]
        for r in runs(elv):
            lv = '' if r == [0, 1, 2, 3] else f':levels={r[0]}-{r[-1]}'
            if same:
                x = X[same[0]]
                sets |= {e, x}
                if f'Engine={e}+{x}' not in groups:
                    groups.append(f'Engine={e}+{x}')
                for w in runs(same):
                    when = '' if not other else f':when=Exhaust/{w[0]}-{w[-1]}'
                    specs.append(f'Engine={e}__{x}:{e}.xml:baked{lv}{when}')
            if other:
                sets.add(e)
                if f'Engine={e}' not in groups:
                    groups.append(f'Engine={e}')
                for w in runs(other):
                    when = '' if not same else f':when=Exhaust/{w[0]}-{w[-1]}'
                    specs.append(f'Engine={e}:{e}.xml{lv}{when}')
    for x in dict.fromkeys(X[lv] for lv in range(4) if X[lv] and take(X[lv]) != take(E[lv])):
        sets.add(x)
        groups.append(f'Exhaust={x}')
        for r in runs([lv for lv in range(4) if X[lv] == x]):
            specs.append(f'Exhaust={x}:{x}.xml:levels={r[0]}-{r[-1]}')
    for i in dict.fromkeys(s for s in I if s):
        sets.add(i)
        groups.append(f'Intake={i}')
        for r in runs([lv for lv in range(4) if I[lv] == i]):
            specs.append(f'Intake={i}:{i}.xml' + ('' if r == [0, 1, 2, 3] else f':levels={r[0]}-{r[-1]}'))
    # a supercharger the car has as it comes (FH6: a stock List_UpgradeEngineDSC / CSC row), its profile's stock set
    # (--synth 0.8.0: every supercharger FH6 has for the car, by level, further down)
    d6 = fh6_db(cfg)
    eng = d6.execute('SELECT EngineID FROM List_UpgradeEngine WHERE Ordinal = ? AND IsStock = 1', (car['id'],)).fetchone()
    cfgx = ET.parse(os.path.join(audio6, 'cars', 'ModularCarConfig.xml')).getroot()
    tables = {t.get('Name'): {p.get('Name'): p.attrib for p in t.iter('PartLevelProfile')} for t in cfgx.iter('PartLevelTable')}
    for kind, table, chan in (('DSC', 'List_UpgradeEngineDSC', 'SuperDSC'), ('CSC', 'List_UpgradeEngineCSC', 'SuperCSC')):
        if v8 or not eng or not d6.execute(f'SELECT 1 FROM {table} WHERE EngineID = ? AND IsStock = 1',
                                           (eng[0],)).fetchone():
            continue
        prof = profiles.get(chan)
        tab = next((t for t in cfgx.iter('PartLevelTable') if t.get('Name') == 'EngineSynth' + chan), None)
        row = tab is not None and next((p for p in tab.iter('PartLevelProfile') if p.get('Name') == prof), None)
        if row is not None and row.get('Stock'):
            sets.add(row.get('Stock'))
            groups.append(f'Super={row.get("Stock")}')
            specs.append(f'Super={row.get("Stock")}:{row.get("Stock")}.xml')
        else:
            notes.append(f'its stock {kind} supercharger has no sound set in FH6 ({prof})')
    extra = []  # (--synth 0.8.0) one-shots beside the four kinds below: (kind, bank)
    if v8:
        # What SynthWrapper plays from 0.8.0. FH6 names a profile per part (<Channel Profile=>, or a property) and
        # ModularCarConfig's tables give the profile's set or bank per level: Stock, Street, Sport, Race, and Extreme
        # for turbos. A turbo's or supercharger's level is its row's Level in FH6's database, which the car pack
        # keeps and FH2 reports (a car's own turbo at Level 1 reads 1 in game). Turbos have Levels 1 to 4 and no 0,
        # a car's own being 1, 2 or 3: the Level is taken as the column (1: Street). FH2 has no level 4.
        def by_level(channel, names):
            """names: {level: set}. A group per set FH6 ships and a spec per run of its levels; whether any is in."""
            before = len(groups)
            for s in dict.fromkeys(x for x in names.values() if x):
                lvs = [lv for lv in sorted(names) if names[lv] == s]
                if not os.path.isfile(os.path.join(audio6, 'enginesynth', s + '.zip')):
                    notes.append(f'FH6 names {channel} set {s} ({", ".join(LEVELS[lv] for lv in lvs)}) but doesn\'t '
                                 'ship it: left out')
                    continue
                sets.add(s)
                groups.append(f'{channel}={s}')
                for r in runs(lvs):
                    specs.append(f'{channel}={s}:{s}.xml' + ('' if r == [0, 1, 2, 3] else f':levels={r[0]}-{r[-1]}'))
            return len(groups) > before

        def part_levels(*upgrades):
            """{level 0-3: table column} of a turbo or supercharger, from its rows in FH6's upgrade tables: the levels
            it's fitted at, and for one the car comes with the levels below its own too (nothing less is fitted)."""
            rows = [r for u in upgrades for r in d6.execute(f'SELECT Level, IsStock FROM {u} WHERE EngineID = ?',
                                                            (eng[0],))] if eng else []
            out = {int(lv): int(lv) for lv, _ in rows if lv in range(4)}
            own = min((int(lv) for lv, stock in rows if stock and lv in range(4)), default=0)
            for lv in range(own):
                out[lv] = own
            return out

        def blow_off(kind, prop, levels):
            """A blow-off valve's banks, FH6's three sizes of each: its profile's bank at each level."""
            v = props.get(prop)
            for size in ('Small', 'Medium', 'Large') if v and v != 'None' else ():
                row = tables.get(f'{prop}_{size}', {}).get(v)
                if row is None:
                    notes.append(f'its {prop} profile {v} isn\'t in FH6\'s {prop}_{size} table: none of that size')
                    continue
                banks = {lv: row.get(LEVELS[col]) for lv, col in levels.items()}
                for b in dict.fromkeys(x for x in banks.values() if x and x != 'None'):
                    for r in runs([lv for lv in banks if banks[lv] == b]):
                        extra.append((f'{kind} {r[0]}-{r[-1]} {size.lower()}', b))

        # superchargers, as the turbo: the profile's set at each level one is fitted at (their Levels are 1 to 3). A
        # positive-displacement one is Super; a centrifugal one is a channel of its own, with its own blow-off valve
        for kind, table, chan, name in (('DSC', 'List_UpgradeEngineDSC', 'SuperDSC', 'Super'),
                                        ('CSC', 'List_UpgradeEngineCSC', 'SuperCSC', 'CSC')):
            lvs = part_levels(table)
            row = tables.get('EngineSynth' + chan, {}).get(profiles.get(chan))
            if lvs and row is None:
                notes.append(f'its {kind} supercharger has no sound set in FH6 ({profiles.get(chan)})')
            elif lvs and by_level(name, {lv: row.get(LEVELS[col]) for lv, col in lvs.items()}) and kind == 'CSC':
                blow_off('cbov', 'CentrifugalBOV', lvs)
        turbo = part_levels('List_UpgradeEngineTurboSingle', 'List_UpgradeEngineTurboTwin', 'List_UpgradeEngineTurboQuad')
        row = tables.get('EngineSynthTurbo', {}).get(profiles.get('Turbo'))
        if turbo and row is None:
            notes.append(f'its Turbo profile {profiles.get("Turbo")} isn\'t in FH6\'s table: no turbo sound')
        elif turbo and by_level('Turbo', {lv: row.get(LEVELS[col]) for lv, col in turbo.items()}):
            blow_off('bov', 'TurboBOV', turbo)
        # the gearbox's whine: FH6's sets by level (most profiles have none as the car comes)
        row = tables.get('EngineSynthTransmission', {}).get(profiles.get('Transmission'))
        if row is not None:
            by_level('Transmission', {lv: row.get(LEVELS[lv]) for lv in range(4)})
        for name in ('InternalL', 'InternalR'):  # the cabin's sets (electric cars)
            if name in chans:
                by_level(name, dict(enumerate(chans[name])))
        # the gear lever, inside and outside the car (<car>-Model.xml names the profiles): the stock level's bank
        mxml = xml[:-len('-Engine.xml')] + '-Model.xml'
        if not os.path.isfile(mxml):  # a mod with an Engine.xml of its own and no Model.xml: the game's
            mxml = os.path.join(audio6, 'modularcars', car['media'] + '-Model.xml')
        mprops = {p.get('Name'): p.get('Value') for p in ET.parse(mxml).getroot().iter('Property')} \
            if os.path.isfile(mxml) else {}
        for kind, prop in (('gears-in', 'GearsInternal'), ('gears-out', 'GearsExternal')):
            v = mprops.get(prop)
            row = tables.get(prop, {}).get(v) if v and v != 'None' else {}
            if row is None:
                notes.append(f'its {prop} profile {v} isn\'t in FH6\'s table: no gear lever sound there')
            elif row.get('Stock') and row.get('Stock') != 'None':
                extra.append((kind, row.get('Stock')))
        if props.get('AVAS_ReverseTone') not in (None, '', 'None'):  # the tone FH6's electric cars make in reverse
            extra.append(('avas', props['AVAS_ReverseTone']))
    elif eng and any(d6.execute(f'SELECT 1 FROM {t} WHERE EngineID = ? AND IsStock = 1', (eng[0],)).fetchone()
                     for t in ('List_UpgradeEngineTurboSingle', 'List_UpgradeEngineTurboTwin', 'List_UpgradeEngineTurboQuad')):
        notes.append('it\'s turbocharged: this sound is without its turbo whistle and blow-off valve (one made for '
                     'SynthWrapper 0.8.0 has them)')
    found = {}
    for s in sorted(sets):
        found[s] = next((d for a in audio_dirs(cfg) for d in (os.path.join(a, s + '.extracted'), os.path.join(a, s))
                         if os.path.isdir(d) and glob.glob(os.path.join(d, '*.txt'))), None)
    # one-shots: GearCrack and Backfire name profiles in ModularCarConfig's PartLevelTables (GearCrack Manual: Stock '',
    # Race GearCrack_Sequential; Backfire F4: Backfire_I4), Limiter and ThrottleBody name banks. The synth plays one
    # bank per kind, so the stock level's. '', 'None' or a bare prefix (Limiter_): none
    oneshots = {}
    for kind, prop in (('crack', 'GearCrack'), ('limiter', 'Limiter'), ('backfire', 'Backfire'), ('throttlebody', 'ThrottleBody')):
        v = props.get(prop)
        if not v or v == 'None':
            continue
        if prop in tables:
            row = tables[prop].get(v)
            if row is None and os.path.isfile(os.path.join(audio6, 'fmodbanks', v + '.assets.bank')):
                row = {'Stock': v}  # a bank named as it is (FER_355Berlinetta_94: GearCrack_Sequential)
            if row is None:
                notes.append(f'its {prop} profile {v} isn\'t in FH6\'s table: no {kind} one-shot')
                continue
            bank = row.get('Stock')
            if row.get('Race') and row.get('Race') != bank:
                notes.append(f'its {kind} one-shot is {bank or "none"} as it comes, {row.get("Race")} at Race in FH6: '
                             f'the synth plays {bank or "none"} at every level')
        else:
            bank = v
        if not bank or bank.endswith('_'):
            continue
        if not os.path.isfile(os.path.join(audio6, 'fmodbanks', bank + '.assets.bank')):
            notes.append(f'its {kind} one-shot {bank} isn\'t a bank FH6 has: left out')
            continue
        oneshots[kind] = (bank, next((w for a in audio_dirs(cfg) for w in [sorted(glob.glob(os.path.join(a, bank + '_*.wav')))]
                                      if w), []))
    for kind, bank in extra:  # (--synth 0.8.0)
        if not os.path.isfile(os.path.join(audio6, 'fmodbanks', bank + '.assets.bank')):
            notes.append(f'its {kind} sound {bank} isn\'t a bank FH6 has: left out')
            continue
        oneshots[kind] = (bank, next((w for a in audio_dirs(cfg) for w in [sorted(glob.glob(os.path.join(a, bank + '_*.wav')))]
                                      if w), []))
    scalar = next((p.get('Stock') for p in root.iter('Parameter') if p.get('Name') == 'RPMScalar'), None)
    plan = {'xml': xml, 'sets': found, 'oneshots': oneshots, 'groups': groups, 'specs': specs, 'scalar': scalar,
            'notes': notes, 'zips': {s: os.path.join(audio6, 'enginesynth', s + '.zip') for s in sets},
            'banks': {k: os.path.join(audio6, 'fmodbanks', b + '.assets.bank') for k, (b, _) in oneshots.items()}}
    return dict(plan, synth=synth) if v8 else plan


def show_audio(cfg, a):
    lines = []
    if not a.get('xml'):
        return '\n'.join(a['notes'])
    missing = [s for s, d in a['sets'].items() if not d]
    lines.append(f"{len(a['sets'])} sound sets, {len(a['sets']) - len(missing)} ready:")
    for s, d in a['sets'].items():
        lines.append(f'  {"ok     " if d else "MISSING"} {s}' + ('' if d else f'   decrypt {a["zips"][s]}'))
    for k, (bank, wavs) in a['oneshots'].items():
        lines.append(f'  {"ok     " if wavs else "MISSING"} {k}: {bank}' +
                     (f' ({len(wavs)} WAVs)' if wavs else f'   decode {a["banks"][k]} to {bank}_<n>.wav'))
    if missing or not all(w for _, w in a['oneshots'].values()):
        lines += ['', f'Put them in {audio_dirs(cfg)[0]}: each set\'s zip decrypted into a folder named as the zip '
                  '(<set> or <set>.extracted), each bank\'s sounds decoded to WAVs named <bank>_1.wav, <bank>_2.wav, ...',
                  'This project has no tool for either: use your own.']
    lines += a['notes']
    return '\n'.join(lines)


def audio_dirs(cfg):
    """The FH6 audio folders (the setting may list several, separated by ;)."""
    return [a.strip() for a in cfg['audio'].split(';') if a.strip()]


def make_audio(cfg, a, car, redline, out, log):
    """Converts the car's sets and one-shots into out (the pack's engine-synth folder) for SynthWrapper: True when
    done, else what's missing (a list)."""
    missing = [s for s, d in a['sets'].items() if not d] + [k for k, (_, w) in a['oneshots'].items() if not w]
    if missing:
        return missing
    sw = os.path.join(os.path.dirname(cfg['synthwrapper']) if cfg['synthwrapper'] else '', '..', 'tools')
    tools = next((t for t in (os.path.normpath(sw), os.path.join(ROOT, '..', 'SynthWrapper', 'tools'))
                  if os.path.isfile(os.path.join(t, 'make_manifest.py'))), None)
    if not tools:
        return ['SynthWrapper\'s tools (fh6_grains_to_fh2.py, make_manifest.py) not found']
    grains = os.path.join(os.path.dirname(out), 'fh6-grains')
    os.makedirs(grains, exist_ok=True)
    for s, d in a['sets'].items():  # each set's folder with its .xml beside it, as the converter wants them
        shutil.copyfile(os.path.join(data6(cfg), 'media', 'audio', 'enginesynth', s + '.xml'), os.path.join(grains, s + '.xml'))
    shutil.copyfile(a['xml'], os.path.join(grains, os.path.basename(a['xml'])))
    rl = f'--redline={float(redline or 7500):g}'
    todo = []
    for g in a['groups']:
        ch, sets_ = g.split('=', 1)
        # the set folders are found beside their .xml: link the decrypted folders' names into grains
        for s in sets_.split('+'):
            dst = os.path.join(grains, s)
            if not os.path.isdir(dst):
                shutil.copytree(a['sets'][s], dst)
        dirs = '+'.join(os.path.join(grains, s) for s in sets_.split('+'))
        todo.append((g, [os.path.join(tools, 'fh6_grains_to_fh2.py'), out, car, rl, f'{ch}={dirs}']))
    # each group is a run of its own (4 to 6 s apiece, six of them on the M5 CS '22: 23 s one after another) that
    # writes a folder named by its sets: all but the last are made at once, where no two have the same sets. The
    # last is made after them, as before: each run writes the car's .eng with its own channel alone, and the last
    # one's is the one left (SynthWrapper reads the manifest, not the .eng)
    ran = {}
    if len(todo) > 2 and len({g.split('=', 1)[1] for g, _ in todo}) == len(todo):
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 4) as ex:
            ran = dict(zip([g for g, _ in todo[:-1]], ex.map(lambda t: tool_run(t[1]), todo[:-1])))
    for g, args in todo:
        if not run(log, f'sound: {g}', args, ran.get(g)):
            return [f'converting {g}']
    # a one-shot's kind is make_manifest.py's option; a blow-off valve's (--synth 0.8.0) has its levels and size too:
    # 'bov 2-3 small' is --bov=2-3:small:<glob>
    shots = [f'--{k.split()[0]}=' + ''.join(x + ':' for x in k.split()[1:]) +
             os.path.join(os.path.dirname(wavs[0]), bank + '_*.wav') for k, (bank, wavs) in a['oneshots'].items()]
    if a.get('synth'):
        shots.append('--for=' + a['synth'])
    if not run(log, 'sound: manifest', [os.path.join(tools, 'make_manifest.py'), rl, '--car-xml=' + a['xml']] + shots +
               [out, grains, car] + a['specs']):
        return ['the manifest']
    return True


# -------------------------------------------------------------------------------------------------------------- make

_TOOLS = [None, threading.Lock()]


def tool_run(args):
    """A tool's run (args: its file, then its arguments), as subprocess.run() gives it: in one of the Python
    processes kept loaded for the build (tool_runs.py: a process of its own for each run spent 0.6 s starting
    Python and importing numpy and the tool, 35 s of the M5 CS '22's build), else in a process of its own."""
    import tool_runs
    with _TOOLS[1]:
        if _TOOLS[0] is None and tool_runs.enabled():
            _TOOLS[0] = tool_runs.Tools()
        tools = _TOOLS[0]
    p = tools.run(args) if tools else None
    return p or subprocess.run([sys.executable] + args, capture_output=True, text=True, encoding='utf-8',
                               errors='replace')


def tools_end():
    """Ends the tool processes (a build's last step: the page stays up between builds)."""
    with _TOOLS[1]:
        tools, _TOOLS[0] = _TOOLS[0], None
    if tools:
        tools.close()


def run(log, label, args, p=None):
    """A tool's run, logged; `p`: its run done already (Model.prefetch()), logged as if run now."""
    log('> ' + label)
    p = p or tool_run(args)
    for line in (p.stdout + p.stderr).splitlines():
        if line.strip():
            log('    ' + line)
    return p.returncode == 0


# FH2's AO level under a car, of 255. Its cars' undercarriage maps are near black all over: where the undercarriage
# model reads its map the median is 13 on the middle car of 272 (6 to 27 on half of them, under 64 on 96 in 100,
# the lightest tenth of a car's points at 32), whatever the part faces. FH6's map of the same part holds close-range
# detail alone, as its other maps do (the M3 GTR's: 104 where its parts read it, 232 at their lightest tenth), and
# its underside is real metal parts (a differential, a subframe, pipes) where FH2's is a flat picture. Levelling to
# the base car's map did nothing there: swatchbin.level_ao() leaves out what's under 16 as black on purpose, which
# is all of such a map, and returns FH6's picture as it was. Read as it was, the M3 GTR's rear subframe mirrored
# the sunlit road at full strength under its bumper (seen in game, 2026-12-13)
UNDER_AO = 13


class Model:
    """The model folder of a pack car: the generic version of packs/mustang-gtd/make_model.py's steps."""

    def __init__(self, cfg, p, fh6, out, log):
        self.cfg, self.p, self.fh6, self.out, self.log = cfg, p, fh6, out, log
        self.mount, self.base = cfg['fh2'], p['base']
        self.zip = zipfile.ZipFile(os.path.join(self.mount, 'media', 'cars', self.base + '.zip'))
        self.own_cb = p.get('carbin') == 'fh6'  # the FH6 car's own carbin (own_carbin())
        p['parts'], p['slod_models'] = plan_parts(p)  # with the base car's carbin: showroom LODs in their models' parts
        self.conv = {}    # with it: FH6 model (scene/..., lower case) -> (its path in the zip, the base part it's made on)
        self.own = None   # with it: the carbin made (bytes)
        self.own_ao = {}  # with it: FH6 model -> (its own AO map's path in the zip, the base map it's made on, FH6's,
        #                                          whether it's levelled to that one's)
        self.own_ao_dst = {}  # FH6 model -> the model file made of it, which reads that map
        self.ao_pinned = set()  # FH6 models made to read their part's AO map at one place (--ao-at)
        self.ao_like = {}  # FH6 models with no AO map, given their stock sibling's AO UVs (ao-like): -> the sibling
        self.ao_extra = {}  # AO map (file name, lower case) -> {FH6 map stem: (share, its file)} (ao_mismatch())
        self.ao_extra_at = {}  # and its white place, where those models are pinned if it can't be shared
        self.alpha = None          # the base car's alpha plastic for fine grilles (alpha_mesh()), {} where it has none
        self.base_wheel = None     # the base car's steering wheel (hub, axis, rim radius), False where it has none
        self.wheel_move = None     # how FH6's steering wheel was moved to it (fh6_model.steer())
        self.alpha_pattern = None  # (FH6's opacity map, its image, copies across, copies down) once one took it
        self.own_sk = None         # with FH6's own skeleton (own_skeleton()): the pack's skeleton.modelbin, a file
        self.dry = None            # prefetch()'s first look at a step: the tool runs it would make
        self.ran = {}              # prefetch()'s runs, done at once: {args: the run}

    def tool(self, label, args):
        if self.own_sk:  # models on the base car's whole skeleton go on the pack's own
            args = ['--skel', self.own_sk] + args
        if self.dry is not None:
            self.dry.append(args)
            return False
        return run(self.log, label, [os.path.join(HERE, 'fh6_model.py')] + args, self.ran.pop(tuple(args), None))

    def prefetch(self, step):
        """step() (parts()), its tool runs done at once first, one process a core: each model is converted by
        a Python process of its own (~1.6 s apiece, 103 of them on the 787B, one after another: 57 % of its
        build). The step is run once with tool() noting its runs and running none (each fails, so nothing
        after a conversion is done), the state it touched put back; those runs are made at once; then the step
        runs as ever, one thing after another, and finds each done (tool(), run()). So the pack is the same,
        byte for byte (what's after a conversion keeps its order: the driver's move is measured on the first
        steering wheel, the alpha plastic goes to the first fine grille). A run two of them make, or two
        writing one file, waits for its turn."""
        import concurrent.futures
        import copy
        say, kept = self.log, copy.deepcopy((self.conv, self.own_ao, self.own_ao_dst,
                                             getattr(self, '_badges', {}).get('count'),
                                             getattr(self, '_badges', {}).get('kept'),
                                             getattr(self, '_badges', {}).get('done')))
        self.log, self.dry = lambda line: None, []
        try:
            step()
        except Exception:  # noqa: the step itself says it, when it runs
            self.dry = []
        runs, self.dry, self.log = self.dry, None, say
        self.conv, self.own_ao, self.own_ao_dst = kept[:3]
        if hasattr(self, '_badges'):  # the pictures it made stay made
            self._badges.update(count=kept[3] or collections.Counter(), kept=kept[4] or [], done=kept[5] or set())
        writes = lambda a: [x for i, x in enumerate(a) if x.startswith(self.out) and a[i - 1] != '--skel']
        n_run, n_out = collections.Counter(map(tuple, runs)), collections.Counter(x for a in runs for x in writes(a))
        todo = [a for a in runs if n_run[tuple(a)] == 1 and all(n_out[x] == 1 for x in writes(a))]
        at = os.cpu_count() or 4
        with concurrent.futures.ThreadPoolExecutor(at) as ex:
            done = ex.map(lambda a: tool_run([os.path.join(HERE, 'fh6_model.py')] + a), todo)
            self.ran = {tuple(a): p for a, p in zip(todo, done)}
        self.log(f'> {len(todo)} of {len(runs)} model runs made at once, {at} at a time')
        try:
            return step()
        finally:
            self.ran = {}

    def donors_ready(self):
        """FH2's materials with no settings of their own, listed for every car's zip (fh6_model.donor_index()),
        before the models are made: each model's conversion takes one for every FH2 material it's given, and read
        the cars' zips one after another until it had them all (find_donors(): 30 of the M5 CS '22's 105 models
        spent 2 to 13 s on it, most of what the models' runs cost). The list is made once, each tool process
        reading a share of the zips, and kept in the temp folder while the zips are the same; without it the
        models are converted as before."""
        import concurrent.futures
        import fh6_model as fm
        if fm.donor_index(self.mount) is not None:
            return
        cache, stamp = fm.donor_cache(self.mount)
        n = os.cpu_count() or 4
        parts = [f'{cache}.{os.getpid()}.{k}' for k in range(n)]
        try:
            with concurrent.futures.ThreadPoolExecutor(n) as ex:
                runs = list(ex.map(lambda k: tool_run([os.path.join(HERE, 'fh6_model.py'), 'donors', self.mount,
                                                       parts[k], str(k), str(n)]), range(n)))
            if any(r.returncode for r in runs):
                raise ValueError(next((r.stderr.strip().splitlines() or ['a scan failed'])[-1]
                                      for r in runs if r.returncode))
            fm.donor_save(self.mount, [json.load(open(p, encoding='utf-8')) for p in parts])
            self.log(f'> FH2\'s materials listed from its {len(stamp)} cars\' zips, for the models\' conversions '
                     f'(kept in {cache} while the zips are the same)')
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.log(f'> FH2\'s materials not listed ({type(e).__name__}: {e}): each model reads the cars\' zips '
                     'for its own, as before')
        for p in parts:
            try:
                os.remove(p)
            except OSError:
                pass

    def own_skeleton(self):
        """FH6's own bones and part clips in the base car's formats (fh6_skeleton.py: skeleton.gr2,
        skeleton.modelbin, the part clips, the gauges' ranges) in place of the base car's: written into the model
        folder at the base car's paths, and self.zip made a copy of the base car's zip with them in it, so whatever
        reads the base car's skeleton or clips reads these; the models are then made on that skeleton (tool()). The
        steering wheel's bones stay the base car's (its driver's clips pose them). The state machine (.gsf) and its
        clips' slots are gsf_donor()'s, under the base car's name. Run before any model is made.
        Returns what failed (the base car's skeleton stays then)."""
        import fh6_skeleton
        self.log('> skeleton and part clips: FH6\'s own')
        dz = None
        try:
            donor, why = self.gsf_donor()
            if donor != self.base:
                self.log(f'    state machine (.gsf): {donor}\'s, {why}')
                dz = zipfile.ZipFile(os.path.join(self.mount, 'media', 'cars', donor + '.zip'))
            files = fh6_skeleton.build(self.fh6, self.zip, self.base, self.log, (dz, donor) if dz else None)
        except (ValueError, KeyError, IndexError, StopIteration, struct.error, OSError, NotImplementedError,
                AssertionError) as e:
            self.log(f'    {type(e).__name__}: {e}; the base car\'s skeleton and clips stay')
            return [f'FH6\'s skeleton ({e})']
        finally:
            if dz:
                dz.close()
        for n, data in files.items():
            dst = os.path.join(self.out, *norm(n).split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
        path = os.path.join(os.path.dirname(os.path.dirname(self.out)), 'base', self.base + '.zip')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for i in self.zip.infolist():
                z.writestr(i.filename, files[i.filename] if i.filename in files else self.zip.read(i))
            for n in sorted(set(files) - set(self.zip.namelist())):   # the state machine's clips the base car hasn't
                z.writestr(n, files[n])
        self.zip.close()
        self.zip = zipfile.ZipFile(path)
        self.own_sk = os.path.join(self.out, *norm(zip_path(self.zip, self.base + '_skeleton.modelbin')).split('/'))
        return []

    def gsf_donor(self):
        """(the stock car whose state machine (.gsf) the pack takes with FH6's own skeleton, why). A part clip plays
        only in a slot of its name there, and a stock car's has slots for its own parts only (the 2015 Mustang GT's
        none for the GTD's wing and air brake; the McLaren 650S's has both). The base car's, unless another's leaves
        fewer of FH6's clips without a slot: then the one that leaves the fewest, of those the one with the fewest
        slots FH6 has no clip for (their clips hold still), then by name. Of the cars a player drives."""
        import fh2_contract
        import fh6_mojo
        files = fh6_mojo._files(self.fh6)
        clips6 = {c['key'] for k in files if '/animations/mojo/clip/' in '/' + k and k.endswith('.clipd')
                  for c in fh6_mojo.read_clips(files[k]())}
        d2, index = fh2_db(self.cfg), fh2_index(self.cfg)
        ok = set(fh2_contract.drivable_cars(d2))
        mine = {r['MediaName'].lower() for r in car_rows(d2) if r['MediaName'] and r['Id'] in ok}

        def gaps(media):
            have = {fh6_mojo.fnv1a32(c) for c in index[media].get('clips', [])}
            return len(clips6 - have), len(have - clips6), media
        best = min((m for m in index if m.lower() in mine), key=gaps)
        base = gaps(self.base) if self.base in index else None
        if base and base[0] <= gaps(best)[0]:
            return self.base, ''
        return best, (f'with a slot for {len(clips6) - gaps(best)[0]} of FH6\'s {len(clips6)} part clips' +
                      (f' ({self.base}\'s has {len(clips6) - base[0]})' if base else ''))

    def convert(self, label, args, out, opts):
        """fh6_model's conversion of one FH6 model into `out`; again, when it has see-through grilles that repeat
        more finely than FH2 can show (grille_fine())."""
        if not self.tool(label, args):
            return False
        extra = self.grille_fine(out, opts)
        if extra and not self.tool(label + ', its fine grilles redone', args + extra):
            return False
        self.steer_fix(out)
        return True

    def steer_fix(self, path):
        """FH6's steering wheel at FH6's place, with the base car's tilt and rim size: the driver's hands are the
        base car's driver clips' (its scene/Drivers .gr2s, made for its own wheel), which driver() moves with the body
        to FH6's hub (driver_shift(), measured here), so a converted model with a steering wheel on the spindle bone
        has it turned to the base car's axis and sized to its rim (fh6_model.steer), with what's on it; the paddle
        locators move with it (paddle_points()). The car's wheel bones move to it in pivots() (wheel_bones_move()).
        The Panda's (FH6) sat 6.8 cm inboard, 4 cm lower and 11 degrees flatter than the Escort RS Cosworth's, and the
        hands held the air beside it."""
        import math
        import fh6_model as fm
        data = open(path, 'rb').read()
        if fm.steering_geometry(data) is None:
            return
        if self.base_wheel is None:
            self.base_wheel = self.find_base_wheel() or False
        if not self.base_wheel:
            self.log('    steering wheel: the base car has none on its spindle bone, so it stays where FH6 has it')
            return
        if getattr(self, '_driver_d', None) is None:  # the driver moves to FH6's wheel (driver_shift())
            import numpy as np
            geo6 = fm.steering_geometry(data)
            d = geo6[0] - self.base_wheel[0]
            self._driver_d = d if np.linalg.norm(d) >= 0.01 else np.zeros(3)
            self.log(f'    the driver moves to FH6\'s wheel: {(self._driver_d * 100).round(1)} cm')
        hub, axis, radius = self.base_wheel
        new, move = fm.steer(data, hub + self._driver_d, axis, radius * (getattr(self, '_grip_k', None) or 1.0))
        if move is None:
            self.log('    steering wheel: the base car\'s faces the other way, so it stays where FH6 has it')
            return
        if getattr(self, '_grip_k', None) is None:
            new, move = self.grip_fit(data, new, move, hub, axis, radius)
        open(path, 'wb').write(new)
        self.wheel_move = move
        d = (move['hub2'] - move['hub']) * 100
        turn = math.degrees(math.acos(max(-1.0, min(1.0, float(move['axis'] @ move['axis2'])))))
        self.log(f'    steering wheel at FH6\'s place (the driver moves to it), to {self.base}\'s tilt and grip: moved {d[0]:+.1f} {d[1]:+.1f} '
                 f'{d[2]:+.1f} cm, turned {turn:.1f} degrees, rim x {move["s"]:.3f}' +
                 (' (the whole model)' if move['all'] else ' (its meshes on the spindle)'))

    def grip_fit(self, data, new, move, hub, axis, radius):
        """FH6's wheel sized and the driver moved along its axis so that FH6's rim passes through the driver's fists
        where the base car's does (fm.rim_at(): the hands are the base car's clips', their grip made for its rim),
        not sized by its outer edge: the T.50's yoke has its grips well inside its edge, and on the F1's grip its
        rim lay 1 cm deeper in the hands than the F1's; the fingers held the air, 2026-12-11. The fingers then close
        on FH6's rim as near as the base car's are to its own (driver_grip, in driver(): the Panda's rim is 2.4 cm
        thick, the Metro 6R4's 3.7). The fists: the base car's idle driver clip's. Sets self._grip_k (the extra
        size), self._grip_depth (car space, m), self._grip_close (base_finger_gaps()) and self._grip_rim (points
        over FH6's wheel's surface, car space). Returns (data, move) as fm.steer()."""
        import numpy as np
        import fh6_model as fm
        self._grip_k, self._grip_depth, self._grip_close, self._grip_rim = 1.0, np.zeros(3), {}, None
        fists = self.grip_fists()
        base_pts = fm.steering_points(self.zip.read(self.base_wheel_model)) if getattr(self, 'base_wheel_model', None) else None
        if not fists or base_pts is None:
            self.log('    grip: the base car\'s hands or rim not found; the wheel sized by its edge')
            return new, move
        a = axis / np.linalg.norm(axis)
        hub2 = hub + self._driver_d
        base = {s: fm.rim_at(base_pts, f, hub, a) for s, f in fists.items()}

        def six(model):
            pts = fm.steering_points(model)
            return pts, {s: fm.rim_at(pts, f + self._driver_d, hub2, a) for s, f in fists.items()}
        pts, got = six(new)
        sides = [s for s in fists if base[s] and got[s]]
        if not sides:
            self.log('    grip: FH6\'s rim isn\'t near the hands; the wheel sized by its edge')
            return new, move
        k = 1.0
        for _ in range(2):  # the rim near the fists is found again at its new size
            step = float(np.mean([base[s][0] for s in sides]) / np.mean([got[s][0] for s in sides]))
            if abs(step - 1) < 0.005 or not 0.8 <= k * step <= 1.25:
                break
            k *= step
            new2, move2 = fm.steer(data, hub2, a, radius * k)
            if move2 is None:
                break
            new, move = new2, move2
            pts, got = six(new)
            sides = [s for s in sides if got[s]]
            if not sides:
                return fm.steer(data, hub2, a, radius)
        self._grip_k = k
        dd = float(np.mean([got[s][1] for s in sides]) - np.mean([base[s][1] for s in sides]))
        if 0.003 <= abs(dd) <= 0.04:
            self._grip_depth = a * dd
        self._grip_rim = fm.steering_surface(new)
        if self._grip_rim is None:
            self._grip_rim = pts
        self._grip_close = self.base_finger_gaps()
        self.log(f'    grip: FH6\'s rim through the fists where {self.base}\'s is: sized x {k:.3f} more (the rim '
                 f'{np.mean([base[s][0] for s in sides]) * 100:.1f} cm out there), {dd * 100:+.1f} cm along the axis ' +
                 ('(the driver moved with it)' if self._grip_depth.any() else '(under 3 mm, the driver stays)'))
        return new, move

    def base_finger_gaps(self):
        """{(side, finger): (mean, least) distance of its joints from the base car's own rim's surface} (driver_grip.
        base_gaps(), its idle clip), what driver() closes the fingers to on FH6's; {} where it can't be measured.
        Surface, not mesh corners: the Metro 6R4's smooth rim has few, which read its hands as further off it."""
        import driver_grip
        import fh6_model as fm
        n = next((x for x in self.zip.namelist() if norm(x).lower().endswith('drivers/default/idle.gr2')), None)
        bones = driver_grip.skeleton(self.mount)
        model = getattr(self, 'base_wheel_model', None)
        if n is None or bones is None or model is None:
            return {}
        surface = fm.steering_surface(self.zip.read(model))
        if surface is None:
            return {}
        try:
            return driver_grip.base_gaps(bones, self.zip.read(n), surface)
        except (ValueError, KeyError, IndexError, struct.error):
            return {}

    def grip_fists(self):
        """The middle of each hand's fingers' joints (1 to 3 of the index to little finger) in the base car's idle
        driver clip, car space (FH2's driver skeleton, media/drivers): {side: point}, or {}."""
        import numpy as np
        import driver_grip
        from granny import anim
        n = next((x for x in self.zip.namelist() if norm(x).lower().endswith('drivers/default/idle.gr2')), None)
        bones = driver_grip.skeleton(self.mount)
        if n is None or bones is None:
            return {}
        try:
            pose = driver_grip.Pose(bones, anim.Clip(self.zip.read(n)), 0.0)
        except (ValueError, KeyError, IndexError, struct.error):
            return {}
        return {side: np.mean([pose.at(f'{side}Hand{f}{k}') for f in ('Index', 'Middle', 'Ring', 'Pinky')
                               for k in (1, 2, 3)], axis=0) for side in ('Left', 'Right')}

    def find_base_wheel(self):
        """The base car's steering wheel (hub, axis, rim radius): the first of its cabin models (by path; not the
        interior LOD's or a low LOD's) with LOD0 meshes on the spindle bone."""
        import fh6_model as fm
        for n in sorted(self.zip.namelist()):
            s = norm(n).lower()
            if not s.endswith('.modelbin') or '/interior' not in s or any(k in s for k in ('interiorlod', '__slod', '_lods')):
                continue
            try:
                geo = fm.steering_geometry(self.zip.read(n))
            except (ValueError, SystemExit, StopIteration):
                continue
            if geo:
                self.log(f'    the base car\'s steering wheel: {stem(n)}, hub {geo[0].round(3)}, rim {geo[2]:.3f} m')
                self.base_wheel_model = n
                return geo[:3]
        return None

    def driver_shift(self):
        """How far the driver moves (car space, m): FH6's steering wheel hub less the base car's, measured by
        steer_fix() on the first converted model with FH6's wheel. FH2 poses its drivers by the wheel (on the cars in
        both games FH6's hub is FH2's clips' to the mm), so the body moved by as much puts the hands on FH6's wheel
        where FH6 has it. Not the seat cameras (FH6's sit 11 cm lower than FH2's on the same RX-7, with offsets
        making up for it) nor FH6's seat anchor (7-21 cm below FH2's Hips on the same cars: FH6 seats its drivers
        otherwise). Zero under 1 cm, or with no FH6 wheel converted."""
        import numpy as np
        d = getattr(self, '_driver_d', None)
        return d if d is not None else np.zeros(3)

    def grille_fine(self, path, opts):
        """The options for a converted model's see-through grilles that repeat more finely than FH2's own cars tile
        them (an @grille option from grille_options(): FH2 blends a grille's alpha, and its library patterns are mostly
        holes, so a fine one fades to nothing a few metres off): the base car's alpha plastic with FH6's own pattern
        (alpha_mesh()), else the solid twin; [] for none."""
        import fh6_model as fm
        data, extra = open(path, 'rb').read(), []
        for o in opts:
            if not o.startswith('@grille:'):
                continue
            mat, filled, finest, names = o[len('@grille:'):].split('|', 3)
            now = fm.uv_repeats(data, mat, 0)
            if not now or max(now) <= float(finest):
                continue
            why = (f'    {mat.split("/")[-1][:-12]}: {max(now):.0f} repeats a metre, finer than FH2 shows it '
                   f'see-through ({finest}): ')
            for pair in names.split(','):
                n, _, alpha = pair.rpartition('=')
                mesh = self.alpha_mesh(alpha)
                if mesh:
                    extra += ['--material', f'@{n}=base:{mesh["name"]}', '--tile', f'{n}={mesh["fu"]},{mesh["fv"]}']
                    extra += ['--param', f'{n}=DiffuseColorGroupColorParam:{GRILLE_COLOUR}'] if mesh['colour'] else []
                    self.log(why + f'{n} as {self.base}\'s alpha plastic ({mesh["name"]}) with FH6\'s own pattern '
                             f'({alpha[:-10]}), more solid from further off')
                else:
                    extra += ['--material', f'@{n}={filled}']
                    self.log(why + f'{n} as {filled.split("/")[-1][:-12]}, the solid one' +
                             (' (the base car\'s alpha plastic has another pattern)' if self.alpha else ''))
        return extra

    def alpha_mesh(self, alpha):
        """The base car's alpha plastic (find_alpha()) for a fine grille whose FH6 opacity map is `alpha`, with its
        tiling factors (fu, fv: the map holds the pattern copies across x down, to keep its shape); None where the base
        has none, FH6's map can't be read, or another pattern took it first (one a car: it has one opacity map)."""
        import struct as st
        import swatchbin
        if not alpha:
            return None
        if self.alpha is None:
            self.alpha = self.find_alpha()
        if not self.alpha:
            return None
        if self.alpha_pattern is None:
            image = fh6_library_image(self.cfg['fh6'], alpha)
            if image is None:  # a Forza Motorsport car's may be in that game's own library (fm_library_pictures())
                try:
                    image = swatchbin.decode_fh6_texture(fh6_library_texture(self.cfg, alpha))
                except Exception:  # in neither library (None), or a format the reader hasn't got
                    image = None
            if image is None:
                return None
            v = swatchbin._texture(self.zip.read(self.alpha['opac']))[0]
            w, h = st.unpack_from('<HH', self.zip.read(self.alpha['opac']), v + 16)
            r = (w / h) / (image.size[0] / image.size[1])
            cu, cv = (max(1, round(r)), 1) if r >= 1 else (1, max(1, round(1 / r)))
            self.alpha_pattern = (alpha, image, cu, cv)
            self.alpha.update(fu=round(1 / cu, 6), fv=round(1 / cv, 6), size=(w, h))
        return self.alpha if self.alpha_pattern[0] == alpha else None

    def find_alpha(self):
        """The base car's alpha plastic: the first MatI (by model path, as fh6_model's base: finds it) of an
        ALPHA_PLASTIC material whose own maps are one opacity map and normal or AO maps, none read by a MatI of
        another name, the opacity map's blocks BC4. {name, opac, others: [(entry, 'nrml' | 'ao')], colour: whether
        it has DiffuseColorGroupColorParam to set} or {}."""
        import fh6_model as fm
        import swatchbin
        from PIL import Image
        entries = {norm(n).split('/')[-1].lower(): n for n in self.zip.namelist() if n.lower().endswith('.swatchbin')}
        readers, found = collections.defaultdict(set), []
        for n in sorted(self.zip.namelist()):
            if not n.lower().endswith('.modelbin'):
                continue
            try:
                blobs = fm.read_bundle(self.zip.read(n))[1]
            except ValueError:
                continue
            for b in blobs:
                if b['tag'] != 'MatI':
                    continue
                name = (fm.meta(b, 'Name') or b'').decode('latin-1')
                own = sorted({entries[t] for t in textures6(b['data']) if t in entries})
                for e in own:
                    readers[e].add(name)
                rank = next((i for i, m in enumerate(ALPHA_PLASTIC) if (fm.material_path(b) or '').endswith(m)), None)
                if rank is not None and name not in [f[1] for f in found]:
                    found.append((rank, name, own, b['data']))
        for rank, name, own, data in sorted(found, key=lambda f: f[0]):
            kinds = {e: ('opac' if '_opac' in e.lower() or '_alpha' in e.lower() else
                         'nrml' if '_nrml' in e.lower() else 'ao' if '_lcao' in e.lower() or '_ao_' in e.lower()
                         else None) for e in own}
            opac = [e for e, k in kinds.items() if k == 'opac']
            if len(opac) != 1 or None in kinds.values() or any(readers[e] != {name} for e in own):
                continue
            try:
                swatchbin.encode_map(Image.new('RGBA', (4, 4)), self.zip.read(opac[0]), 'bc4')
            except (ValueError, KeyError):
                continue
            try:
                fm.mati_set(data, 'DiffuseColorGroupColorParam', (0.007, 0.007, 0.007, 0.0))
                colour = True
            except SystemExit:
                colour = False
            return {'name': name, 'opac': opac[0], 'colour': colour,
                    'others': [(e, k) for e, k in kinds.items() if k != 'opac']}
        return {}

    def alpha_maps(self):
        """The base car's alpha plastic's maps, where fine grilles took it (alpha_mesh()): FH6's pattern as its
        opacity map (the copies fitting its shape), each mip from where a repeat is ALPHA_SHARP texels across more
        solid, to ALPHA_FAR on average three levels on (the holes made less clear, not the metal more); its normal
        maps flat and AO maps white. What failed, as a list."""
        if not self.alpha_pattern or not self.alpha:
            return []
        import numpy as np
        import swatchbin
        from PIL import Image
        alpha, pattern, cu, cv = self.alpha_pattern
        (w, h), failed = self.alpha['size'], []
        cw, ch = w // cu, h // cv
        tile = pattern.convert('L').resize((cw, ch), Image.LANCZOS)
        grey = Image.new('L', (w, h))
        for i in range(cu):
            for j in range(cv):
                grey.paste(tile, (i * cw, j * ch))
        top = Image.merge('RGBA', (grey, grey, grey, Image.new('L', (w, h), 255)))

        def far(level, im):
            a = np.asarray(im, np.float64)[..., 0] / 255
            steps = max(0.0, float(np.log2(ALPHA_SHARP * (1 << level) / max(min(cw, ch), 1))))
            mean = float(a.mean())
            target = mean + (ALPHA_FAR - mean) * min(1.0, steps / 3)
            if target > mean and mean < 1:
                a = 1 - (1 - a) * (1 - target) / (1 - mean)
            g = Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))
            return Image.merge('RGBA', (g, g, g, Image.new('L', g.size, 255)))
        jobs = [(self.alpha['opac'], lambda t: swatchbin.encode_map(top, t, 'bc4', far),
                 f'FH6\'s {alpha[:-10]} ({cu} x {cv} to the map), more solid from further off')]
        for entry, kind in self.alpha['others']:
            value = (128, 128, 255, 255) if kind == 'nrml' else (255, 255, 255, 255)
            jobs.append((entry, lambda t, value=value: flat_map(t, value), 'flat' if kind == 'nrml' else 'white'))
        for entry, make_it, what in jobs:
            try:
                data = make_it(self.zip.read(entry))
            except ValueError as e:
                failed.append(f'alpha plastic map {entry} ({e})')
                continue
            path = os.path.join(self.out, entry)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'wb').write(data)
            self.log(f'> {self.alpha["name"]}\'s map {norm(entry).split("/")[-1]}: {what}')
        return failed

    def white_place(self, ao_name):
        import numpy as np
        import swatchbin
        entry = zip_path(self.zip, ao_name + '.swatchbin')
        if not entry:
            return None  # the carbin names a map the zip hasn't got: nothing to read
        return white_spot(np.asarray(swatchbin.decode_ao(self.zip.read(entry))).astype(np.int64))

    def fh6_textures(self):
        """os.walk() over the unpacked FH6 car's pictures: its Textures folder, and a mod car's ported_library (a car
        brought over from another game keeps the pictures that game had in its library there: the M4 GT3 mod's
        caliper, rotor and wheel AO maps)."""
        for top in ('Textures', 'ported_library', 'library_ao'):  # library_ao: fh6_aos()'s generic maps
            yield from os.walk(os.path.join(self.fh6, top))

    def fh6_white_place(self, stem6):
        """A white place (white_spot()) in FH6's AO map `stem6` (the unpacked FH6 car's), which goes into a base map
        as it is but resized and levelled (255 kept 255): where a part's map is FH6's, a place white in it."""
        import numpy as np
        import swatchbin
        found = [os.path.join(root, n) for root, _, names in self.fh6_textures() for n in names
                 if (ao_stem(n) or '').lower() == stem6.lower()]
        if not found:
            return None
        img = swatchbin.decode_fh6_ao(open(self.fh6_ao_pick(found), 'rb').read())
        return white_spot(np.asarray(img.convert('L')).astype(np.int64))

    def fh6_ao_pick(self, files):
        """Of the files of one FH6 AO map (the unpacked FH6 car's), the one FH6 draws with. A newer car keeps two for
        a map: the one its carbin names (BC7 as a rule, the occlusion in blue) and a second, half the size, that
        holds another of its channels (the bent normal's: about 127 all over). Read as occlusion, that one draws the
        whole panel at half its light: the M5 CS's rear bumper, beside a body shaded rightly. 313 maps on 116 of
        FH6's 705 cars have it first by name. So: the file the carbin names; where it names none of them or more
        than one, a BC7 file before a BC4, and of two alike the one that isn't about 127 all over."""
        if len(files) < 2:
            return files[0]
        import numpy as np
        import swatchbin
        named = {os.path.basename(f).lower() for fs in self.fh6_aos().values() for f in fs}
        mine = [f for f in files if os.path.basename(f).lower() in named]
        if len(mine) == 1:
            return mine[0]

        def last(f):
            name = os.path.basename(f).lower()
            try:
                d = open(f, 'rb').read()
                im = np.asarray(swatchbin.decode_fh6_ao(d).convert('L'))
                flat = 105 <= np.median(im) <= 145 and (im > 240).mean() < 0.02
                return (not str(swatchbin.fh6_header(d)['fmt']).startswith('bc7'), bool(flat), name)
            except (OSError, ValueError, KeyError, IndexError, struct.error):
                return (True, True, name)
        return min(mine or files, key=last)

    def ao_reads(self):
        """{base model (scene/..., lower case, .modelbin): [the AO maps it reads]}, as the base carbin says."""
        import carbin
        if not hasattr(self, '_reads'):
            self._reads = carbin.model_ao(self.zip.read(zip_path(self.zip, self.base + '.carbin')))
        return self._reads

    def ao_mismatch(self, part, src, opts):
        """For an FH6 model converted into `part` that FH6 draws with another AO map than the one going into the
        part's: --ao-shift, it reads FH6's map in a share of the part's map (ao_atlas()); drawn with none, --ao-at,
        it reads the part's map at a white place there. Merged in as it is, it reads the part's map
        with UVs made for its own: the S15's side skirt (FH6's skirt_a map) in body_a (FH6's rear_a) put scraps of
        the rear map's shading along the sills; its wipers (FH6's engine bay map) the same."""
        if any(o.startswith('@ao-flat:') for o in opts):
            return []  # the whole part reads its map at a white place already
        into = {norm(t).split('/')[-1].lower(): s6.lower() for s6, t in self.p['ao']}
        goes = sorted({into[a] for a in self.ao_reads().get(norm(part).lower() + '.modelbin', []) if a in into})
        if not goes:
            return []
        stems = {ao_stem(f).lower() for f in self.fh6_aos().get(norm(src).lower(), []) if ao_stem(f)}
        if stems & set(goes):
            return []
        at = self.fh6_white_place(goes[0])
        if not at:
            return []
        files = {ao_stem(f).lower(): f for f in self.fh6_aos().get(norm(src).lower(), []) if ao_stem(f)}
        if stems:
            # a share of the part's map of its own, holding FH6's map for it (ao_atlas()): read at one place, it
            # was one flat level, the 787B's doors darker than its body and the Unimog's lighter
            name = next(a for a in sorted(self.ao_reads().get(norm(part).lower() + '.modelbin', []))
                        if into.get(a) == goes[0])
            shares, s6 = self.ao_extra.setdefault(name, {}), sorted(stems)[0]
            k = shares.setdefault(s6, (len(shares) + 1, files.get(s6)))[0]
            self.ao_extra_at[name] = at
            self.log(f'    AO: {stem(src)} is drawn with {", ".join(sorted(stems))} in FH6, not {goes[0]} (what '
                     f'{stem(part)} reads): it reads FH6\'s {s6} in a share of {name} of its own')
            return ['--ao-shift', str(AO_TURN * k)]
        self.log(f'    AO: {stem(src)} is drawn with no AO map in FH6, not {goes[0]} '
                 f'(what {stem(part)} reads): it reads that at a white place ({at[0]}, {at[1]})')
        return ['--ao-at', f'{at[0]},{at[1]}']

    def caliper_move(self, part, src, rotor='', rotor6=''):
        """(A, b): src's vertices moved, p @ A + b, so that on `part`'s carbin entry they sit against the wheel at
        that corner as on the source car (the base car's carbin draws a corner model at its own spacing to its wheel:
        the Unimog's discs on the LM002's entries were 18 cm out from where FH6 has them, 2026-12-13); with no wheel
        at that corner in both carbins, a caliper against its disc (rotor: the base car's, rotor6: the model made on
        it). (None, None) for a disc or drum with no wheel to go by."""
        import numpy as np
        import carbin
        here = carbin.model_places(self.zip.read(zip_path(self.zip, self.base + '.carbin')))
        there = carbin.model_places(open(glob.glob(os.path.join(self.fh6, '*.carbin'))[0], 'rb').read())

        corner = re.search(r'(lf|lr|rf|rr)(?:_\d+)?$', stem(part).lower())  # the corner being made

        def one(places, path):
            ms = places.get(norm(path).lower() + '.modelbin')
            side = corner or re.search(r'(lf|lr|rf|rr)(?:_\d+)?$', stem(path).lower())
            if ms and len(ms) > 1 and side:
                # one model at every corner (FH6's E46 M3: its LF caliper and disc at all four): its place at the
                # corner being made (left is -x, the front +z)
                sx, sz = (-1 if side.group(1)[0] == 'l' else 1), (1 if side.group(1)[1] == 'f' else -1)
                ms = [m for m in ms if np.array(m, np.float64).reshape(4, 4)[3, 0] * sx > 0
                      and np.array(m, np.float64).reshape(4, 4)[3, 2] * sz > 0]
            if not ms or len(ms) != 1:
                raise ValueError(f'{path}: {"not in the carbin" if not ms else "in the carbin more than once"}')
            return np.array(ms[0], np.float64)
        M2, M6 = one(here, part), one(there, src)
        if not hasattr(self, '_wheels'):
            self._wheels = [{corner_of(m['matrix'][12:15]): np.array(m['matrix'], np.float64).reshape(4, 4)
                             for _, t, m in carbin.all_models(S) if t == 43}
                            for S in (carbin.read(self.zip.read(zip_path(self.zip, self.base + '.carbin'))),
                                      self.fh6_carbin())]
        c = corner.group(1) if corner else None
        if c in self._wheels[0] and c in self._wheels[1]:
            R2, R6 = self._wheels[0][c], self._wheels[1][c]
        elif rotor:
            R2, R6 = one(here, rotor), one(there, rotor6)
        else:
            return None, None
        inv = np.linalg.inv(M2[:3, :3])
        return M6[:3, :3] @ inv, (M6[3, :3] - R6[3, :3] - (M2[3, :3] - R2[3, :3])) @ inv

    def parts(self):
        failed = []
        for part, srcs, opts in self.p['parts']:
            try:
                # a corner part by zone(), not by scene/_library/: 38 FH2 cars keep brakes or wheels in scene/brakes,
                # scene/wheels (the Noble M600: the 787B's wheel went to its own path, under FH6's car name)
                # shortcut: 12 cars keep some under scene/exterior/ (brakes, undercarriage), which zone() calls
                # exterior; teach zone() those folders when one of them is wanted as a base
                if self.own_cb and zone(part) != 'library':
                    self.own_part(part, srcs, opts, failed)
                else:
                    self.part(part, srcs, opts, failed)
            except Exception as e:  # one part's fault is that part's: the base car's stays
                failed.append(f'{part} ({type(e).__name__}: {e})')
                self.log(f'    {part}: {type(e).__name__}: {e}')
        if self.own_cb:
            self.race_versions(failed)
        return self.hidden_parts(failed)

    # ---- the FH6 car's own carbin (make --carbin fh6, an experiment)

    def fh6_carbin(self):
        import carbin
        return carbin.to_fh2(read_carbin6(open(glob.glob(os.path.join(self.fh6, '*.carbin'))[0], 'rb').read()))

    def unpainted_zones(self):
        """FH6's second and third colour zones that neither the base car nor the pack's factory colours paint."""
        if not hasattr(self, '_unpainted'):
            import carbin
            B = carbin.read(self.zip.read(zip_path(self.zip, self.base + '.carbin')))
            base_zones = {v for _, _, m in carbin.all_models(B) for _, v in m.get('paint', []) if v}
            self._unpainted = {z for z in SECOND_COLOUR if z not in base_zones and not (z & self.colour_zones())}
        return self._unpainted

    def unpainted_args(self, src):
        """--material for an FH6 model's car paint MatIs in a zone no factory colour paints (unpainted_zones()): FH6
        draws those in its car paint's own colour, a near black (0.013), whatever the body's colour and with no
        livery on them (a mod car's cockpit shell and door jambs: Body_SecondaryColor). FH2's black paint: as car
        paint in the body's zone they took the body colour and the livery's decals."""
        import carbin
        if not hasattr(self, '_fh6_paint'):
            self._fh6_paint = {own_key(m['path']): m.get('paint', []) for _, _, m in carbin.all_models(self.fh6_carbin())}
        names = sorted({n for n, v in self._fh6_paint.get(norm(src).lower(), []) if v in self.unpainted_zones()})
        return [x for n in names for x in ('--material', f'@{n}=basematerials/blkpaint.materialbin')]

    def base_case(self, src):
        """An FH6 model's path (Scene/Exterior/BumperF/grille_a) as a path in the base car's zip: its folders spelt
        as the zip spells them, as far as it has them."""
        if not hasattr(self, '_dirs'):
            self._dirs = {}
            for n in self.zip.namelist():
                bits = norm(n).split('/')[:-1]
                for k in range(1, len(bits) + 1):
                    self._dirs.setdefault('/'.join(bits[:k]).lower(), '/'.join(bits[:k]))
        bits = norm(src).split('/')
        for k in range(len(bits) - 1, 0, -1):
            have = self._dirs.get('/'.join(bits[:k]).lower())
            if have:
                return have + '/' + '/'.join(bits[k:])
        return '/'.join(bits)

    def own_part(self, part, srcs, opts, failed, at=None):
        """Each of srcs converted on its own, at its own path (or the one `at` gives it), on `part` (the base part
        the plan gives them: their materials, textures and AO map come from it), with the part's options; none merged,
        no showroom LOD drawn at every LOD (the carbin's LOD flags say where each is drawn)."""
        args, flat = ['--map', self.cfg['map'], '--keep-place'], []
        for o in opts:
            if o.startswith('@ao-flat:'):
                white = self.white_place(o[len('@ao-flat:'):])
                if white:
                    flat = ['--ao-at', f'{white[0]},{white[1]}']
            elif not o.startswith(('@polar:', '@place-by:', '@density:', '@density-max:', '@grille:', '@all-lods:')):
                args.append(o)
        # AO: the part's map when FH6's map for this model is what goes into it; else the model's own FH6 map (made
        # for it); else the part's map at a white place, as the plan says
        import carbin
        if not hasattr(self, '_reads'):
            self._reads = carbin.model_ao(self.zip.read(zip_path(self.zip, self.base + '.carbin')))
        part_maps = self._reads.get(norm(part).lower() + '.modelbin', [])
        into = {norm(t).split('/')[-1].lower(): s6.lower() for s6, t in self.p['ao']}
        # a model's own options, where the part's models name different materials alike (plan(): piece_opts)
        src_opts = (self.p.get('piece_opts') or {}).get(part) or {}
        steps = ('@ao-flat:', '@polar:', '@place-by:', '@density:', '@density-max:', '@grille:', '@all-lods:')
        part_args, part_opts_ = args, opts
        for src in srcs:
            args = (['--map', self.cfg['map'], '--keep-place'] + [o for o in src_opts[src] if not o.startswith(steps)]
                    if src in src_opts else part_args)
            opts = src_opts.get(src, part_opts_)
            rel = (at or {}).get(src) or self.base_case(own_rel(src, self.p.get('lib_short')))
            dst = os.path.join(self.out, *(rel + '.modelbin').split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            mine = self.fh6_aos().get(norm(src).lower(), [])
            mine = [f for f in mine if ao_stem(f)]
            stems = [ao_stem(f) for f in mine]
            ao_args, borrow = flat, None
            if any(into.get(a) in {x.lower() for x in stems} for a in part_maps):
                ao_args = []
            elif stems:
                # a map named after FH6's car (the 787B's caliper's) gets the base car's name, as its wheel's has:
                # the pack maker renames that, and FH6's name left in the carbin fails the build
                own = re.sub('(?i)' + re.escape(self.p['fh6']), lambda _: self.base, stems[0])
                target = self.base_case(f'Textures/AO/{own}_AO') + '.swatchbin'
                template = self.ao_template(part_maps)
                if template and norm(target).split('/')[-1].lower() not in into:
                    # levelled to the base car's only when it's made on the part's own map (its readers are alike)
                    self.own_ao[norm(src).lower()] = (target, template, mine[0],
                                                      norm(template).split('/')[-1].lower() in part_maps)
                    self.own_ao_dst[norm(src).lower()] = dst
                    ao_args = []
            elif not flat and part_maps:
                # FH6 draws it with no AO map (a mod car's models: its carbin names none, and they have one UV set):
                # the part's map at a white place, not through UVs that weren't made for it
                s6 = into.get(part_maps[0])
                if not s6 and part_maps[0] in self.family_maps():
                    # the part's map is the base car's family's, in the game's shared library: own_carbin() names
                    # the pack's own map of that name in its place, which is FH6's map of that name
                    s6 = part_maps[0][:-len('_ao.swatchbin')]
                white = self.fh6_white_place(s6) if s6 else self.white_place(part_maps[0][:-len('.swatchbin')])
                if white:
                    ao_args = ['--ao-at', f'{white[0]},{white[1]}']
                    self.log(f'    AO: {stem(src)} has no AO map in FH6: it reads {part_maps[0]} at a white place '
                             f'({white[0]}, {white[1]})')
                borrow = VARIANT.sub('_a', norm(src).lower())
            # a model made twice is its last making's (one file: the F-Type '15's wing_race, pinned as a rear wing
            # kit, made again as its race part reading its own map, kept the pin in the carbin: it read the stock
            # wing's map, and the shading painted it over the stock wing in patches)
            (self.ao_pinned.add if ao_args else self.ao_pinned.discard)(norm(src).lower())
            if not self.convert(f'{src} as {rel} (on {stem(part)})', [self.cfg['fh2'], self.base, part + '.modelbin',
                                                                    '-', os.path.join(self.fh6, src + '.modelbin'), dst]
                                + args + ao_args + self.keep_paint_args([src]) + self.badge_args(src, part)
                                + self.unpainted_args(src)
                                + (['--fixed'] if folder(src + '.modelbin') == 'suspension' else []), dst, opts):
                failed.append(rel)
                continue
            # one place of a map read the Silvia '02's widebody 0.24 where its stock body reads 0.75: the stock
            # sibling's map at its nearest places (fh6_model.ao_like()); own_carbin() gives it the sibling's map.
            # shortcut: with the FH6 car's carbin only (kit_carbin() gives kits their part's map), upgrade if needed
            if (self.own_cb and borrow and borrow != norm(src).lower() and borrow in self.conv
                    and borrow not in self.ao_pinned):
                donor = os.path.join(self.out, *(self.conv[borrow][0] + '.modelbin').split('/'))
                if self.tool(f'{rel}: its AO map\'s UVs from {stem(borrow)}\'s', ['ao-like', dst, donor, dst]):
                    self.ao_pinned.discard(norm(src).lower())
                    self.ao_like[norm(src).lower()] = borrow
            for o in opts:
                if o.startswith('@density:') and not self.tool(f'{rel}: heater lines\' UV density',
                                                               ['density', dst] + o[len('@density:'):].split('|')):
                    self.log('    (no heater lines there: left as it is)')
                if o.startswith('@density-max:') and not self.tool(f'{rel}: grille no finer than FH2\'s own',
                                                                   ['density', dst] + o[len('@density-max:'):].split('|')
                                                                   + ['max']):
                    self.log('    (none of that grille there: left as it is)')
            self.conv[norm(src).lower()] = (rel, part)

    def family_maps(self):
        """The file names (lower case) of the AO maps the base car's carbin keeps in its family's folder of the
        game's shared library (library_family())."""
        if not hasattr(self, '_family_maps'):
            cb = self.zip.read(zip_path(self.zip, self.base + '.carbin'))
            self._family_maps = {norm(m.group().decode('latin-1')).lower().split('/')[-1]
                                 for m in re.finditer(rb'(?i)game:[ -~]+?_ao\.swatchbin', cb)
                                 if library_family(m.group().decode('latin-1'))}
        return self._family_maps

    def base_ao(self, m):
        """A base car's carbin entry the pack keeps (its kits, corner parts, lamp models) reads the base car's AO maps
        through its own UVs: where the pack's map of that name is FH6's now (plan()'s ao, own_part()'s own maps), it
        reads a copy of the base car's (<name>_FH2 beside it). FH2's own kits kept on the Silvia '02 read FH6's maps
        through FH2's UVs: its bumper 0.09 and skirts 0.03 after FH2-style shading, where FH2 draws them 0.42 and 0.30.
        Changes m in place; returns it."""
        fh6_maps = {norm(t).split('/')[-1].lower() for _, t in self.p.get('ao') or []} | \
            {norm(v[0]).split('/')[-1].lower() for v in self.own_ao.values()}
        path = norm(m.get('path', '')).lower()
        if '/media/cars/' in path and os.path.isfile(os.path.join(self.out, *path.split('/media/cars/', 1)[1]
                                                                  .split('/', 1)[-1].split('/'))):
            return m  # the pack's own model at its path (made of FH6's): FH6's map is its
        for a in m.get('ao', []):
            low = norm(a.get('path', '')).lower()
            if low.split('/')[-1] not in fh6_maps or '/media/cars/' not in low or not low.endswith('.swatchbin'):
                continue
            rel = low.split('/media/cars/', 1)[1].split('/', 1)[-1]  # after the car's folder
            src = next((n for n in self.zip.namelist() if norm(n).lower() == rel), None)
            if not src:
                continue
            dst = os.path.join(self.out, *(norm(src)[:-len('.swatchbin')] + '_FH2.swatchbin').split('/'))
            if not os.path.isfile(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as f:
                    f.write(self.zip.read(src))
            a['path'] = a['path'][:-len('.swatchbin')] + '_fh2.swatchbin'
        return m

    def fh6_aos(self):
        """{FH6 model (scene/..., lower case): [its AO maps' files in the unpacked FH6 car]}, as its carbin names them."""
        if not hasattr(self, '_fh6_aos'):
            import carbin
            files = {}
            for root, _, names in self.fh6_textures():
                for n in names:
                    files.setdefault(n.lower(), os.path.join(root, n))
            # made whole, then kept: a half-made table, kept by a failure that prefetch()'s dry run swallows, would
            # give every model after it no map
            aos, self._ao_missing = {}, set()
            # FH6's other car bodies' models too (plan()'s body_models), which fh6_carbin() leaves out: the NSX Type
            # S's widebody body_b reads rear_b_AO and its fenders_b fenders_b_AO. Taken as models FH6 draws with no
            # map, each read its stock sibling's through UVs taken from it (own_part())
            seen = [self.fh6_carbin()]
            if self.p.get('body_models') and self.fh6_carbin_raw():
                seen.append(carbin.to_fh2(self.fh6_carbin_raw(), bodies=True))
            for m in (m for s in seen for _, _, m in carbin.all_models(s)):
                got = []
                for a in m.get('ao', []):
                    path = norm(a['path']).lower()
                    n = path.split('/')[-1]
                    if n not in files and '/_library/textures/genericassetao/' in path and not n.startswith('plate'):
                        # a generic map of the game's library (the SRT-4's race wing: its genericassetao wing_race):
                        # taken as one of the car's own. Not found, the wing read its part's map, FH2's default_ao,
                        # 51 of 255 all over: dark. Plates are fh6_plate's
                        data = generic_ao(self.cfg, path.split('/_library/textures/')[-1])
                        if data is not None:
                            f = os.path.join(self.fh6, 'library_ao', n)
                            os.makedirs(os.path.dirname(f), exist_ok=True)
                            if not os.path.isfile(f):
                                open(f, 'wb').write(data)
                            files[n] = f
                    if n not in files and '_ao_ao_' in n and '/_library/' not in path:
                        # the car names it under its own path, another car of the game has it: the Camaro 1LE FE's
                        # doors, wings, rear and bonnet, not found, read their part's map at one white place, flat
                        data = sibling_ao(self.cfg, n)
                        if data is not None:
                            f = os.path.join(self.fh6, 'library_ao', n)
                            os.makedirs(os.path.dirname(f), exist_ok=True)
                            if not os.path.isfile(f):
                                open(f, 'wb').write(data)
                            files[n] = f
                    if n not in files and '_ao_ao_' in n and '/_library/' not in path:
                        # named, and in no car zip of the game by that bake's id: the car's own map of that name by
                        # another id (the RS 7 '21's bumperf_a_ao_ao_9u7o1py: its zip's lg8lv8o; 69 maps of 26 of
                        # Motorsport's cars), the largest where there are two (the other holds half the size, a bent
                        # normal: fh6_ao_pick()). With none (Motorsport's A45 '13 names maps for its wings, bonnet,
                        # rear and bumpers that it hasn't got), a blank map, which ao() shades by the car's shape:
                        # pinned at a white place, those panels drew with no shading at all (11 m2 of paint)
                        same = [f for k, f in files.items() if '_ao_ao_' in k and ao_stem(k) == ao_stem(n)]
                        real = [f for f in same if f not in self._ao_missing]
                        if real:
                            files[n] = max(real, key=os.path.getsize)
                        elif same:  # another id of a map it hasn't got either (the A45's two rear_a): the same blank
                            files[n] = same[0]
                        else:
                            files[n] = os.path.join(self.fh6, 'library_ao', 'missing', n)
                            self._ao_missing.add(files[n])
                    if n in files:
                        got.append(files[n])
                key = own_key(m['path'])
                if not aos.get(key):  # a model listed twice: the entry that names a map
                    aos[key] = got
            self._fh6_aos = aos
        return self._fh6_aos

    def ao_template(self, part_maps):
        """The base car's AO map a new one is made on (its header, size and mips): the part's own, else the largest
        of the car's own maps that swatchbin can write."""
        import swatchbin
        best = None
        for i, n in enumerate(list(part_maps) + sorted(norm(x).split('/')[-1] for x in self.zip.namelist()
                                                         if norm(x).lower().startswith('textures/ao/')
                                                         and x.lower().endswith('_ao.swatchbin'))):
            e = zip_path(self.zip, n)
            if not e:
                continue
            try:
                w, h = swatchbin._ao_header(self.zip.read(e))[:2]
            except Exception:
                continue
            if i < len(part_maps):
                return e
            if best is None or w * h > best[0]:
                best = (w * h, e)
        return best[1] if best else None

    def race_versions(self, failed):
        """FH6's race versions its carbin draws at an upgrade level (pillarTrim_race with the roll cage), each made
        on the base part its stock model (pillarTrim_a) was."""
        by_stem, piece = {}, self.p.get('piece_opts') or {}
        for part, srcs, opts in self.p['parts']:
            for src in srcs:
                # the stock sibling's own options, where its part's models name different materials alike (plan())
                by_stem.setdefault(stem(src).lower(), (part, (piece.get(part) or {}).get(src, opts)))
        files = {}
        for root, _, names in os.walk(os.path.join(self.fh6, 'Scene')):
            for n in names:
                if n.lower().endswith('.modelbin'):
                    rel = norm(os.path.relpath(os.path.join(root, n), self.fh6))[:-9]
                    files[rel.lower()] = rel
        for u in self.fh6_carbin()['upgradable']:
            for ids, m in u['shared']:
                key = own_key(m['path'])
                sib = re.sub(r'_race$', '_a', key.split('/')[-1])
                if key in self.conv or not key.endswith('_race') or sib not in by_stem or key not in files:
                    continue
                part, opts = by_stem[sib]
                self.own_part(part, [files[key]], opts, failed)

    def own_carbin(self):
        """The pack's carbin made from the FH6 car's (carbin.fh6_to_fh2) for the models own_part() made, in the
        base car's terms (its Id, name, skeleton, header: make_car_pack renames it and finds the part Ids the platform
        sets, as in the base car's):
        - each FH6 model at its converted path; its paint list its converted MatIs (in their order) with FH6's
          zones for them (by name; the one car paint MatI: FH6's zone for it, or the model's most used one); its
          AO maps the base part's it was made on (the pack has those, FH6's own maps go into them); the rest
          (placement, LOD flags, draw groups, damage, receives) FH6's; on the bone of that name in the base
          skeleton (all but the corner parts are on the root);
        - FH6's corner parts (its _library's brakes, wheels, control arms) left out, the base car's in their place
          (parts() made them FH6's); a platform's shared models, in its _library too, are the car's own;
        - the base car's models its Lights.bin hangs lamps on that FH6's carbin hasn't got (hidden, as parts() left
          them), in their parts;
        - upgradable parts as the base car's (the database's upgrade rows name their Ids): FH6's of a type the base
          has as an upgradable part get the base's upgrades, stock for stock and the rest by level; FH6's plain
          part of such a type becomes it, its models shown at every level; an upgradable part FH6 hasn't got at all
          shows nothing; FH6's upgradable parts the base hasn't got: their stock models in a plain part.
        Written over the base car's carbin in the model folder; returns what failed."""
        import copy
        import carbin
        import fh6_model as fm
        failed = []
        bname = zip_path(self.zip, self.base + '.carbin')
        b_bytes = self.zip.read(bname)
        B, F = carbin.read(b_bytes), self.fh6_carbin()
        prefix = 'game:\\media\\cars\\' + B['media'] + '\\'
        base_entry, fh6_entry = {}, {}
        for _, _, m in carbin.all_models(B):
            base_entry.setdefault(own_key(m['path']), m)
        for _, _, m in carbin.all_models(F):
            fh6_entry.setdefault(own_key(m['path']), m)
        sk = zip_path(self.zip, self.base + '_skeleton.modelbin')
        skel = fm.read_skel(next(b for b in fm.read_bundle(self.zip.read(sk))[1] if b['tag'] == 'Skel')['data'])
        bone_at = {name.lower(): (name, i) for i, (name, _, _) in enumerate(skel)}
        notes = {'bone': [], 'ao': [], 'left out': [], 'override not in FH6\'s model': []}
        any_ao = next(a for _, _, m in carbin.all_models(B) for a in m.get('ao', []) if a['path'])

        # the pack's map each FH6 AO map goes into (the plan's ao: FH6's map name -> the base car's map)
        into6 = {s6.lower(): t for s6, t in self.p.get('ao') or []}

        def ao6(path):
            return (ao_stem(path) or '').lower() or None

        def rebone(m):
            # a base car's entry kept: the bone of its name where the pack's skeleton has it (with FH6's own skeleton
            # the base car's index is another bone; every stock carbin's index is its bone's, 4,182 of 4,182)
            if m['bone'] != '<root>':
                hit = bone_at.get(m['bone'].lower())
                if not hit:
                    notes['bone'].append(f"{own_key(m['path']).split('/')[-1]} ({m['bone']})")
                m['bone'], m['bone_index'] = hit or ('<root>', 0)
            return self.base_ao(m)
        # FH6's second and third colours (its mirrors, wing ...) where neither the base car nor the pack's factory
        # colours (FH6's, colour_zones()) paint them: the panel's own zone, which FH2 paints the body colour (with the
        # base car's colours the 2015 GT's came out a default silver)
        base_zones = {v for _, _, m in carbin.all_models(B) for _, v in m.get('paint', []) if v}
        as_main = {z: m for z, m in SECOND_COLOUR.items() if z not in base_zones and not (z & self.colour_zones())}
        moved = collections.Counter()

        def paint(rel, fh6_list, extra=None):
            data = open(os.path.join(self.out, *(rel + '.modelbin').split('/')), 'rb').read()
            zones = {k.lower(): v for k, v in fh6_list}
            zones.update(extra or {})  # stripes and second colours by the car's table (extra_paints())
            used = [v for _, v in fh6_list if v and v != 128]
            most = max(sorted(set(used)), key=used.count) if used else 0
            out = []
            for name, mat, _ in matis(data):
                v = zones.get(name.lower(), 0)
                if v in as_main and not (mat or '').endswith('/carpaint.materialbin'):
                    v = 0  # not car paint any more (unpainted_args())
                if (mat or '').endswith('/carpaint.materialbin') and not v:
                    v = most
                if v in as_main:
                    moved[v] += 1
                    v = as_main[v]
                out.append((name, v))
            return out

        own_corners = {norm(s).lower() for s in self.p.get('own_corners') or []}
        hid_now = {norm(h).lower() for h in self.p.get('hidden') or []}

        # base discs and drums converted with '@place-by:' (plan()): drawn against their wheel as the source car's
        placed = {norm(part).lower() for part, _, opts in self.p['parts'] if '@place-by:' in opts}
        wheels = [{corner_of(e['matrix'][12:15]): list(e['matrix'])[12:15] for _, t, e in carbin.all_models(S)
                   if t == 43} for S in (F, B)]

        def disc_at(S, side):
            """Where a carbin places the disc or drum it draws at a corner (left is -x, the front +z); for the base
            car's, only one the plan doesn't hide, and its wheel's place where the disc is drawn against the wheel
            (caliper_move())."""
            sx, sz = (-1 if side[0] == 'l' else 1), (1 if side[1] == 'f' else -1)
            for _, _, e in carbin.all_models(S):
                k = own_key(e['path'])
                t = list(e['matrix'])[12:15]
                if re.search(r'(rotor|drum)', k.split('/')[-1]) and t[0] * sx > 0 and t[2] * sz > 0 \
                        and not (S is B and k in hid_now):
                    if S is B and k in placed and side in wheels[0] and side in wheels[1]:
                        return 'wheel'
                    return t
            return None

        # the base car's corner models (wheels, discs, drums, calipers, arms) at the source car's wheels (wheel_shift())
        corner_shift = wheel_shift(F, B)
        if any(abs(v) >= 0.005 for d in corner_shift.values() for v in d):
            notes.setdefault("the base car's corner models moved to the source car's wheels (across, along; cm)",
                             []).extend(f"{c.upper()} {d[0] * 100:+.1f} {d[2] * 100:+.1f}"
                                        for c, d in sorted(corner_shift.items()))

        def to_wheel(m):
            d = corner_shift.get(corner_of(m['matrix'][12:15]))
            if d:
                m['matrix'] = list(m['matrix'])
                m['matrix'][12] += d[0]
                m['matrix'][14] += d[2]
            return m

        def entry(m):
            key = own_key(m['path'])
            got = self.conv.get(key)
            if not got:
                notes['left out'].append(key.split('/')[-1])
                return None
            rel, part = got
            n = copy.deepcopy(m)
            if n.get('overrides'):
                # FH6's model has them in its own MatIs (the ZL1 1LE's dash: carbon fibre, no stitching), so the
                # converted one has FH2's for them; the carbin's blobs name FH6's library (never finishes loading)
                f6 = os.path.join(self.fh6, *(key + '.modelbin').split('/'))
                has = {a.lower(): b for a, b, _ in matis(open(f6, 'rb').read(), fh6=True)}
                for name, blob in n['overrides']:
                    mat = re.search(rb'(?i)game:[ -~]+?\.materialbin', blob)
                    mat = norm(mat.group().decode('latin-1')).lower().split('/materials/')[-1] if mat else ''
                    if has.get(name.lower()) != mat:
                        notes['override not in FH6\'s model'].append(f"{key.split('/')[-1]} ({name}: {mat})")
                n['overrides'] = []
            n['path'] = prefix + rel.lower().replace('/', '\\') + '.modelbin'
            if n['bone'] != '<root>':
                hit = bone_at.get(n['bone'].lower())
                if not hit:
                    notes['bone'].append(f"{key.split('/')[-1]} ({n['bone']})")
                n['bone'], n['bone_index'] = hit or ('<root>', 0)
            side = None
            if key in own_corners and 'caliper' in key.split('/')[-1]:
                # its corner by where the entry stands (left is -x, the front +z), not by its name: FH6 draws the
                # Vivio RX-R FE's caliper_4_pistonsLF at the left rear too
                t = list(n['matrix'])[12:15]
                side = ('l' if t[0] < 0 else 'r') + ('f' if t[2] > 0 else 'r') if t[0] and t[2] else None
            if side:
                # FH6's own caliper (plan()'s own_corners) by the disc the pack draws at its corner: the base car's
                # entry for it, in the base car's frame, where FH6's caliper entry is in FH6's (as caliper_move())
                r6, r2 = disc_at(F, side), disc_at(B, side)
                if r2 == 'wheel':  # that disc sits against its wheel as FH6's does: the caliper by the wheels
                    r6, r2 = wheels[0][side], wheels[1][side]
                if r2:  # the base car's disc where to_wheel() puts it
                    r2 = [r2[i] + corner_shift.get(side, (0.0, 0.0, 0.0))[i] for i in range(3)]
                if r6 and r2:
                    n['matrix'] = list(n['matrix'])
                    for i in range(3):
                        n['matrix'][12 + i] += r2[i] - r6[i]
                    notes.setdefault('FH6\'s own caliper placed by the base car\'s disc of its corner', []).append(
                        f"{key.split('/')[-1]} ({', '.join('%+.1f' % ((r2[i] - r6[i]) * 100) for i in range(3))} cm)")
            n['paint'] = paint(rel, m.get('paint', []), self.extra_paints().get(key))
            # a model given its stock sibling's AO UVs (own_part()) reads the map that one reads, as it does
            ak, am, apart = key, m, part
            if key in self.ao_like:
                ak = self.ao_like[key]
                am, apart = fh6_entry.get(ak, m), self.conv[ak][1]
            ref = base_entry.get(norm(apart).lower())
            if ref is None:
                notes['ao'].append(key.split('/')[-1])
            n['ao'] = copy.deepcopy(ref['ao']) if ref else []
            # its own AO map (own_part()), else the map FH6's map for it went into where the part's is another:
            # FH6's fenders_a, made on the 911's body_a (rear_a_AO), reads its FH6 map in fenders_a_AO (as FH6's
            # doors do there); through its own UVs rear_a_AO drew the '86's fenders black in streaks
            mine = self.own_ao[ak][0] if ak in self.own_ao else None if ak in self.ao_pinned else next(
                (into6[s] for s in (ao6(a.get('path', '')) for a in am.get('ao', [])) if s in into6), None)
            if mine and ak not in self.own_ao and norm(mine).split('/')[-1].lower() in {
                    norm(a.get('path', '')).split('/')[-1].lower() for a in n['ao']}:
                mine = None  # the part's own map is that one
            if mine:
                if ak not in self.own_ao:
                    notes.setdefault("AO: the map its FH6 one went into, not its part's", []).append(key.split('/')[-1])
                a = copy.deepcopy(n['ao'][0] if n['ao'] else any_ao)
                a['path'] = prefix + norm(mine).lower().replace('/', '\\')
                n['ao'] = [a]
            # a map the base car keeps in its family's folder of the game's shared library (library_family()), where
            # the pack has made a map of that name: the pack's. The R8 V10 Plus's seats name libraryao\r8\seatF_a_AO
            # though its zip has that map too: the NSX Type S's left seat read the Audi's map through its own UVs
            made = {norm(t).split('/')[-1].lower(): t for t in list(into6.values()) + [v[0] for v in self.own_ao.values()]}
            for a in n['ao']:
                leaf = norm(a.get('path', '')).split('/')[-1].lower()
                if leaf in made and library_family(a.get('path', '')):
                    a['path'] = prefix + norm(made[leaf]).lower().replace('/', '\\')
                    notes.setdefault("AO: the pack's own map, not the base car's in the game's shared library",
                                     []).append(key.split('/')[-1])
            if key in self.ao_like:
                notes.setdefault('AO: its stock sibling\'s map, through UVs taken from it', []).append(
                    f"{key.split('/')[-1]} ({ak.split('/')[-1]})")
            return n

        def library(path):
            return zone(own_key(path)) == 'library'  # not a platform's folder, under _library in both games

        upg_b = {u['type']: u for u in B['upgradable']}
        upg_f = {u['type']: u for u in F['upgradable']}
        # FH6's other car bodies' upgrades (a widebody's own bumpers: their parent isn't the stock body) aren't the
        # car's own body's: body_carbin() adds them
        for t6, u in list(upg_f.items()):
            gone = {g['id'] for g in u['upgrades'] if not g['parent_stock']}
            if gone:
                upg_f[t6] = dict(u, upgrades=[g for g in u['upgrades'] if g['id'] not in gone],
                                 shared=[(sorted(set(ids) - gone), m) for ids, m in u['shared'] if set(ids) - gone])
                if not upg_f[t6]['upgrades']:
                    del upg_f[t6]
        kits_by = {k['type']: k for k in self.p.get('kits') or []}
        plain = set(self.p.get('stock_only') or []) - set(upg_f)  # FH6 has no upgrades for them: plain parts
        parts, made_upg = [], {}
        for p in F['parts']:
            # corner parts aren't in conv; a platform's shared models are (the ZL1 1LE's body, doors, glass, interior)
            models = [n for n in (entry(m) for m in p['models']
                                  if not library(m['path']) or own_key(m['path']) in self.conv) if n]
            if p['type'] in upg_b and p['type'] not in upg_f and p['type'] not in plain:
                made_upg[p['type']] = (p, models)
            else:
                parts.append(dict(p, models=models))
        by_type = {p['type']: p for p in parts}
        # not one FH6's car draws itself outside its _library (the '86 TRMNL RX-7's front control arms, under
        # Exterior/ControlArm: the 911 Turbo's were drawn too)
        own_names = {part_key(own_key(m['path']))[0][1] for p in parts for m in p['models']}
        # not those the plan hides (a caliper where FH6 has a drum, control arms FH6 hasn't got): nothing is drawn
        # there, and FH6's own skeleton has no bone for them
        hid = {norm(h).lower() for h in self.p.get('hidden') or []}
        for p in B['parts']:  # the base car's corner parts
            lib = [to_wheel(rebone(copy.deepcopy(m))) for m in p['models']
                   if library(m['path']) and part_key(own_key(m['path']))[0][1] not in own_names
                   and own_key(m['path']) not in hid]
            notes.setdefault('the base car\'s, hidden by the plan, left out', []).extend(
                own_key(m['path']).split('/')[-1] for m in p['models']
                if library(m['path']) and own_key(m['path']) in hid)
            if not lib:
                continue
            q = by_type.get(p['type'])
            if q is None or not q['models']:  # a part of corner parts only: the base car's, bounds and all
                q2 = dict(copy.deepcopy(p), models=lib)
                parts = [x for x in parts if x is not q] + [q2]
                by_type[p['type']] = q2
            else:
                q['models'] += lib
        drawn = {own_key(m['path']) for p in parts for m in p['models']}
        # only where the pack keeps the base car's lights (lights(): FH6's car has none): FH6's Lights.bin hangs its
        # lamps on FH6's models, and a base model kept beside them is drawn (the E36's tail lamp bulbs on the GTR)
        import fh6_lights
        lights = zip_path(self.zip, 'Lights.bin') if not fh6_lights.source_has_lights(
            *(os.path.join(self.fh6, n) for n in ('Lights.bin', 'LightPresets.bin'))) else None
        hung = sorted({own_key(x.decode('latin-1')) for x in re.findall(rb'(?i)game:[ -~]+?\.modelbin',
                                                                         self.zip.read(lights))}) if lights else []
        for key in hung:  # the base car's models its lamps hang on
            if key in drawn or key not in base_entry:
                continue
            t = next((p['type'] for p in B['parts'] if any(own_key(m['path']) == key for m in p['models'])), None)
            if t is None:
                continue  # in one of the base car's upgradable parts: kept there, below
            q = by_type.get(t)
            if q is None:
                q = dict(next(copy.deepcopy(p) for p in B['parts'] if p['type'] == t), models=[])
                parts.append(q)
                by_type[t] = q
            q['models'].append(rebone(copy.deepcopy(base_entry[key])))
            self.log(f'    carbin: the base car\'s {key.split("/")[-1]} kept (its Lights.bin hangs a lamp on it)')
        empty = [p['type'] for p in parts if not p['models']]
        parts = [p for p in parts if p['models']]
        upgradable = []
        laddered = set()  # own_chassis()'s parts: they list every row the car will have
        for t, ub in upg_b.items():
            if t == 41 and t in upg_f and t not in plain and t not in kits_by:
                got = self.own_chassis(upg_f[t], entry, B['car'], ub)
                if got:
                    upgradable.append(got)
                    laddered.add(t)
                    continue
            if t in plain:
                self.log(f'    carbin: {UPGRADE_NAME.get(t, t)}: FH6 has no upgrades for it, its own plain part '
                         f'(the base car\'s {len(ub["upgrades"]) - 1} left out)')
                continue
            if t in kits_by and t in upg_f:
                # FH6's kits as the car's own upgrades (plan()'s kits): the stock upgrade the base car's, each kit one
                # of FH6's level at the base car's Id x 1000 + FH6's n (the database's rows are FH6's there)
                uf = upg_f[t]
                stock_b = next(g for g in ub['upgrades'] if g['stock'])
                g6_by = {g['id'] % 1000: g for g in uf['upgrades'] if g['id'] // 1000 == F['car']}
                to = {g['id']: stock_b['id'] for g in uf['upgrades']
                      if g['stock'] and g['parent_stock']}  # FH6's stock upgrade on its own body, whatever its n
                ups = [stock_b]
                for n_, _ in kits_by[t]['by_n']:
                    g6 = g6_by.get(n_)
                    if not g6 or g6['id'] in to:
                        continue
                    to[g6['id']] = B['car'] * 1000 + n_
                    ups.append(dict(copy.deepcopy(stock_b), id=to[g6['id']], level=g6['level'], stock=0,
                                    parent_stock=g6['parent_stock'],
                                    bounds=list(g6['bounds'] or stock_b['bounds'] or [0.0] * 8), models=[]))
                shared = []
                for ids, m in uf['shared']:
                    new_ids = sorted({to[i] for i in ids if i in to})
                    n = entry(m) if new_ids else None
                    if n:
                        shared.append((new_ids, n))
                upgradable.append(dict(ub, upgrades=ups, shared=shared))
                self.log(f'    carbin: {UPGRADE_NAME.get(t, t)}: FH6\'s kits as its own upgrades, '
                         f'{", ".join(f"{a}->{b}" for a, b in sorted(to.items()))}')
                continue
            if t in upg_f:
                uf = upg_f[t]
                order = lambda g: (not g['stock'], g['level'])
                fs, bs = sorted(uf['upgrades'], key=order), sorted(ub['upgrades'], key=order)
                pairs = list(zip([g for g in fs if g['stock']], [g for g in bs if g['stock']])) + \
                    list(zip([g for g in fs if not g['stock']], [g for g in bs if not g['stock']]))
                to = {f['id']: b['id'] for f, b in pairs}
                bounds = {b['id']: f['bounds'] for f, b in pairs if f['bounds']}
                shared = []
                for ids, m in uf['shared']:
                    new_ids = sorted({to[i] for i in ids if i in to})
                    n = entry(m) if new_ids else None
                    if n:
                        shared.append((new_ids, n))
                ups = [dict(g, bounds=bounds.get(g['id'], g['bounds'])) for g in ub['upgrades']]
                upgradable.append(dict(ub, upgrades=ups, shared=shared))
                self.log(f'    carbin: upgradable part {t}: FH6\'s upgrades {", ".join(f"{a}->{b}" for a, b in to.items())}'
                         f'{"; " + ", ".join(str(g["id"]) for g in fs if g["id"] not in to) + " left out" if len(to) < len(fs) else ""}')
            elif t in made_upg:
                p, models = made_upg[t]
                ids = [g['id'] for g in ub['upgrades']]
                upgradable.append(dict(ub, upgrades=[dict(g, bounds=p['bounds'] or g['bounds']) for g in ub['upgrades']],
                                       shared=[(ids, m) for m in models]))
                self.log(f'    carbin: part {t}: FH6\'s plain part as the base car\'s upgradable one, shown at every level '
                         f'({", ".join(map(str, ids))})')
            else:
                upgradable.append(dict(ub, shared=[]))
                self.log(f'    carbin: upgradable part {t}: FH6 has none (nothing drawn at any of its levels)')
        for t, uf in upg_f.items():
            if t in upg_b:
                continue
            if t == 41 and t not in kits_by:
                got = self.own_chassis(uf, entry, B['car'])
                if got:
                    upgradable.append(got)
                    laddered.add(t)
                    continue
            stock = {g['id'] for g in uf['upgrades'] if g['stock']}
            models = [n for n in (entry(m) for ids, m in uf['shared'] if stock & set(ids)) if n]
            q = by_type.get(t)
            if q is None:
                q = {'type8': t, 'ver': 2, 'type': t, 'models': [],
                     'bounds': next((g['bounds'] for g in uf['upgrades'] if g['stock'] and g['bounds']), [0.0] * 8)}
                parts.append(q)
            q['models'] += models
            self.log(f'    carbin: FH6\'s upgradable part {t} (the base car hasn\'t got it): its stock models in a plain part')
        for u in upgradable:  # the base car's lamp models in its upgradable parts (the E36 M3's wing: a brake light)
            have = {own_key(m['path']) for _, m in u['shared']}
            # FH6's own chassis part (own_chassis()) is one the base car hasn't got: none of its models to keep (the
            # Forza Motorsport Giulia stopped here, 2026-12-12)
            for ids, m in (upg_b[u['type']]['shared'] if u['type'] in upg_b else []):
                if own_key(m['path']) in hung and own_key(m['path']) not in have:
                    u['shared'].append((ids, rebone(copy.deepcopy(m))))
                    self.log(f'    carbin: the base car\'s {own_key(m["path"]).split("/")[-1]} kept in upgradable part '
                             f'{u["type"]} (its Lights.bin hangs a lamp on it)')
        # levels the base car's database rows have between the listed ones (the roll cage part's Sport): FH2 draws
        # none of the part at a level its carbin doesn't list, so each shows the level below's models
        db = fh2_db(self.cfg)
        lo = B['car'] * 1000
        for u in upgradable:
            table = UPGRADE_TABLE.get(u['type'])
            if not table or not u['upgrades'] or u['type'] in kits_by or u['type'] in laddered:
                # a kit type's rows are FH6's, as its upgrades; own_chassis() lists every row already
                continue
            listed = sorted(g['level'] for g in u['upgrades'])
            have = {g['id'] for g in u['upgrades']}
            for i, lv in sorted(db.execute(f'SELECT Id, Level FROM "{table}" WHERE Id BETWEEN ? AND ?', (lo, lo + 999)),
                                key=lambda r: r[1]):
                if i in have or not listed[0] < lv < listed[-1]:
                    continue
                below = max((g for g in u['upgrades'] if g['level'] < lv), key=lambda g: g['level'])
                u['upgrades'].append(dict(below, id=i, level=lv, stock=0))
                u['shared'] = [(sorted(set(ids) | {i}) if below['id'] in ids else ids, m) for ids, m in u['shared']]
                have.add(i)
                self.log(f'    carbin: upgradable part {u["type"]}: level {lv} ({i}, in {table}) as level '
                         f'{below["level"]} ({below["id"]}): its models')
            u['upgrades'].sort(key=lambda g: g['level'])
        # the base car's own kits it keeps (plan()'s base_kits: makers FH6 hasn't, on the same car body), at 200 + n
        # where the database has them (fh6specs.keep_base_kits()), as kit_carbin() draws them on the base car's carbin:
        # their own models moved to sit on FH6's body, FH6's stock models under them where the base car draws its stock
        # ones under them. A type FH6 has no kits of keeps only its stock upgrade besides (the database has no other).
        # Left out, a save with one fitted would lose it (the Silvia '02 on --carbin fh6: 15 upgrade rows gone)
        part_of = {norm(rel).lower(): norm(part).lower() for rel, part in self.conv.values()}
        for typ, ns in self.p.get('base_kits') or []:
            u, ub = next((x for x in upgradable if x['type'] == typ), None), upg_b.get(typ)
            if not u or not ub:
                failed.append(f'carbin: {UPGRADE_NAME.get(typ, typ)}: the base car\'s kits (no upgradable part '
                              'for them)')
                continue
            sid = next(g['id'] for g in ub['upgrades'] if g['stock'])
            kept = {B['car'] * 1000 + n_: B['car'] * 1000 + 200 + n_ for n_ in ns}
            if not (typ in kits_by and typ in upg_f):
                u['upgrades'] = [g for g in u['upgrades'] if g['stock']]
                u['shared'] = [([sid], m) for ids, m in u['shared'] if sid in ids]
            u['upgrades'] = u['upgrades'] + [dict(copy.deepcopy(g), id=kept[g['id']]) for g in ub['upgrades']
                                             if g['id'] in kept]
            under = {own_key(m['path']): {kept[i] for i in ids if i in kept} for ids, m in ub['shared'] if sid in ids}
            u['shared'] = [(sorted(set(ids) | under.get(part_of.get(own_key(m['path'])), set())) if sid in ids
                            else ids, m) for ids, m in u['shared']]
            off = self.kit_offset(typ)
            for ids, m in ub['shared']:
                if sid in ids or not kept.keys() & set(ids):
                    continue
                e = rebone(copy.deepcopy(m))
                if off:
                    e['matrix'] = list(e['matrix'])
                    for i in range(3):
                        e['matrix'][12 + i] += off[i]
                u['shared'].append((sorted(kept[i] for i in ids if i in kept), e))
            self.log(f'    carbin: {UPGRADE_NAME.get(typ, typ)}: the base car\'s kits {", ".join(map(str, ns))} '
                     f'kept (as {", ".join(str(200 + n_) for n_ in ns)}), moved by ' +
                     (f'{off[1] * 100:+.1f} cm up, {off[2] * 100:+.1f} cm forward' if off else
                      'nothing (no stock model to measure by)'))
        if self.p.get('bodies'):
            self.body_carbin(parts, upgradable, entry, B, F['car'])
        S = dict(B, parts=parts, upgradable=upgradable)
        # inside window panes take damage only: Motorsport's took splatter and dirt, and the Chevron's windscreen
        # showed dark blotches in game (carbin.inside_glass(), 2026-12-09)
        panes = carbin.inside_glass(S)
        if panes:
            self.log(f'    carbin: {len(panes)} inside window pane(s) now take damage only: ' +
                     ', '.join(f'{n_} {a} -> {b_}' for n_, a, b_ in panes))
        # windows in the shadow draw group, as FH2's own: Motorsport's and FH6's haven't it (carbin.window_shadow(),
        # 2026-12-09)
        shady = carbin.window_shadow(S)
        if shady:
            self.log(f'    carbin: {len(shady)} window model(s) now in the shadow draw group (4), as FH2\'s: ' +
                     ', '.join(f'{n_} {a} -> {b_}' for n_, a, b_ in shady))
        data = carbin.write(S)
        if carbin.write(carbin.read(data)) != data:
            failed.append('carbin (doesn\'t read back)')
            return failed
        # none of FH6's paths is left: each is the base car's now (make_car_pack renames those). Not when the two have
        # the same name (FH2's M5 as the base of a mod in FH6's M5's place): every path has it then. A model named
        # after its car keeps that name, and its file is in the pack under it (self.conv), so the paths of the models
        # made here don't count: Forza Motorsport's #25 Mustang RTR draws glasslhl_a_for_25_mustangrtrfd_24 from the
        # library three cars share (7 of that game's 682 cars have such models, none of FH6's 705)
        left = data.lower()
        for rel, _ in self.conv.values():
            left = left.replace((prefix + rel.replace('/', '\\') + '.modelbin').lower().encode(), b'')
        # nor do the names of materials in the paint lists, which are the converted models' own and stay as they are
        # (the Viper ACR '08's DOD_ViperSRT10ACR_08_symbols and _gauges)
        for name in sorted({nm.lower() for _, _, m in carbin.all_models(S) for nm, _ in m.get('paint') or []
                            if F['media'].lower() in nm.lower()}, key=len, reverse=True):
            left = left.replace(name.encode('latin-1', 'replace'), b'')
        # nor the file names the base car's own carbin had already: FH2's AST_DBSTF_08 draws wheels named after
        # the DBS '09 (ast_dbs_09_wheellf.modelbin and its _ao.swatchbin), which Forza Motorsport's AST_DBS_09 on
        # it tripped over (2026-12-07). A path into FH6's own folder still has the folder's name left
        theirs = F['media'].lower().encode()
        for own in sorted(set(re.findall(rb'[a-z0-9_.-]*' + re.escape(theirs) + rb'[a-z0-9_.-]*', b_bytes.lower())),
                          key=len, reverse=True):
            if own != theirs:
                left = left.replace(own, b'')
        if F['media'].lower() != B['media'].lower() and F['media'].lower().encode() in left:
            failed.append(f'carbin (still names {F["media"]})')
        # every Id of the car's in its upgradable parts (upgrades, their body Ids, the shared models' lists) is one
        # make_car_pack finds for the platform to set
        lo, hi = B['car'] * 1000, B['car'] * 1000 + 999
        ids_in = sum(lo <= x <= hi for u in upgradable for g in u['upgrades'] for x in (g['id'], g['body'])) + \
            sum(lo <= x <= hi for u in upgradable for ids, _ in u['shared'] for x in ids)
        sites = carbin.own_part_ids(data, B['car'], True)
        if len(sites) != ids_in:
            failed.append(f'carbin (the platform would set {len(sites)} of its {ids_in} part Ids)')
        # every stock FH6 model that was converted is drawn (the ZL1 1LE's body wasn't, with 0 contract problems)
        drawn_s = {own_key(m['path']) for _, _, m in carbin.all_models(S)}
        stock_f = [m for p in F['parts'] for m in p['models']] + \
            [m for u in F['upgradable'] for ids, m in u['shared']
             if {g['id'] for g in u['upgrades'] if g['stock'] and g['parent_stock']} & set(ids)]
        undrawn = sorted({own_key(m['path']).split('/')[-1] for m in stock_f if own_key(m['path']) in self.conv
                          and norm(self.conv[own_key(m['path'])][0]).lower() not in drawn_s})
        if undrawn:
            failed.append(f'carbin ({len(undrawn)} of FH6\'s stock models not drawn: {", ".join(undrawn[:8])})')
        n_models = sum(1 for _ in carbin.all_models(S))
        self.log(f'    carbin: {len(parts)} parts, {len(upgradable)} upgradable parts, {n_models} models '
                 f'({len(self.conv)} FH6 models converted); {len(sites)} of its {ids_in} part Ids for the platform to set')
        if empty:
            self.log(f'    carbin: part(s) {empty} left out (nothing in them is converted)')
        if moved:
            self.log('    carbin: FH6\'s second colours the base car hasn\'t got, as the panel\'s own (the body colour): '
                     + ', '.join(f'{z} -> {as_main[z]} ({n} MatIs)' for z, n in sorted(moved.items())))
        for k, v in notes.items():
            if v:
                self.log(f'    carbin: {k}: ' + ', '.join(sorted(set(v))))
        out = os.path.join(self.out, *norm(bname).split('/'))
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        open(out, 'wb').write(data)
        self.own = data
        return failed

    def body_parts(self):
        """FH6's other car bodies' models (plan()'s body_models), each converted on its own, at its own path, on the
        base part the plan gives it (own_part()): as FH6 has them, nothing cut or merged. At its FH6 path, but where the
        base car still draws a model of that path (base_drawn()): _kit after it, as kit_parts() does (FH6's widebody
        skirtL_f took the place of the Silvia '02's own kit skirt of that name, kept as kit 204). Returns what
        failed."""
        failed, drawn = [], self.base_drawn()
        for src, part, opts in self.p.get('body_models') or []:
            rel = self.base_case(own_rel(src, self.p.get('lib_short')))
            if rel.lower() in drawn:
                rel += '_kit'
            drawn.add(rel.lower())
            try:
                self.own_part(part, [src], opts, failed, at={src: rel})
            except Exception as e:  # one model's fault is that model's: its body is left out (body_carbin())
                failed.append(f'{src} ({type(e).__name__}: {e})')
                self.log(f'    {src}: {type(e).__name__}: {e}')
        return failed

    def body_carbin(self, parts, upgradable, entry, B, car6):
        """FH6's other car bodies (plan()'s bodies) drawn as FH6's carbin draws them, for FH2's Body Kit conversion
        (fh6specs.bodies_sql() makes their rows; its body_rows() and body_twin() give both the same Ids):
        - the car body part (2) is an upgradable part, as FH6 has it, with no plain one beside it (as on all 120 of
          FH6's such carbins): an upgrade for each body, each model listed by the bodies that draw it; what the plain
          part had beyond FH6's models (the base car's corner parts and lamp models) is drawn on every body;
        - the kit parts (bumpers, skirts, hood): the other bodies' upgrades beside the car's own, each naming its
          body (FH6's rows for it); a plain part becomes an upgradable one for it, its models its stock upgrade's.
          A part FH6 has plain is drawn on every body, so each body's stock row gets the stock upgrade's models;
        - the other parts keyed by the body that the carbin draws (chassis stiffness: the roll cage): each upgrade
          again for each body, drawing the same.
        A body with a model of its own that wasn't converted is left out whole (and out of plan()'s bodies, so of
        the pack's rows). Changes parts and upgradable in place."""
        import copy
        import carbin
        import fh6specs
        keep = [b for b in self.p['bodies'] if all(k in self.conv for k in b['models'])]
        for b in self.p['bodies']:
            if b not in keep:
                self.log(f'    carbin: body kit {b["n"]} left out (a model of its own wasn\'t made)')
        self.p['bodies'][:] = keep
        raw = carbin.to_fh2(self.fh6_carbin_raw(), bodies=True)
        u2 = next((u for u in raw['upgradable'] if u['type'] == 2), None)
        if not keep or not u2:
            self.p['bodies'][:] = []
            return
        lo, d2 = B['car'] * 1000, fh2_db(self.cfg)
        rows = {b['n']: b for b in fh6specs.body_rows(fh6_db(self.cfg), car6)}
        body2 = d2.execute('SELECT Id, CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 1',
                           (B['car'],)).fetchone()
        own_up, own_body = body2 if body2 else (lo, lo)  # the car's own body: its upgrade's Id, its body's
        ks = {b['n']: rows[b['n']]['k'] for b in keep}

        def twin(u, g, new_id, k):
            """u's upgrade g again for body k, as new_id: it draws what g draws."""
            u['upgrades'].append(dict(copy.deepcopy(g), id=new_id, body=lo + k, parent_stock=0))
            u['shared'] = [(sorted(set(ids) | {new_id}) if g['id'] in ids else ids, m) for ids, m in u['shared']]

        # the car body
        stock6 = next(g['id'] for g in u2['upgrades'] if g['stock'])
        map2 = {stock6: own_up, **{b['id6']: lo + b['n'] for b in keep}}
        plain = next((p for p in parts if p['type'] == 2), None)
        mine = collections.defaultdict(list)  # the plain part's entries by model, in FH6's order (a model twice: two)
        for m in (plain['models'] if plain else []):
            mine[own_key(m['path'])].append(m)
        shared = []
        for ids, m6 in u2['shared']:
            new = sorted({map2[i] for i in ids if i in map2})
            got = self.conv.get(own_key(m6['path']))
            if not new or not got:
                continue
            rel = norm(got[0]).lower()
            n = mine[rel].pop(0) if mine.get(rel) else entry(m6)
            if n:
                shared.append((new, n))
        every, left = sorted(map2.values()), {id(m) for v in mine.values() for m in v}
        shared += [(every, m) for m in (plain['models'] if plain else []) if id(m) in left]
        box = (plain or {}).get('bounds') or [0.0] * 8
        ups = [{'ver': 3, 'level': 0 if g['stock'] else 1, 'stock': int(bool(g['stock'])), 'id': map2[g['id']],
                'body': -1, 'parent_stock': 1, 'models': [], 'bounds': list(g['bounds'] or box)}
               for g in u2['upgrades'] if g['id'] in map2]
        if plain:
            parts.remove(plain)
        upgradable.insert(0, {'ver': 3, 'type': 2, 'upgrades': ups, 'shared': shared})

        # the kit parts
        said = []
        for t, tab in sorted((v[1], tab) for tab, v in fh6specs.KITS.items() if v[1] != 9):
            u6 = next((u for u in raw['upgradable'] if u['type'] == t), None)
            pack_n, stock_n = {}, {}  # FH6 upgrade Id -> (the pack row's n, k); k -> its stock row's n
            for b in keep:
                k, kit = ks[b['n']], rows[b['n']]['kit'].get(tab, {})
                one_stock = sum(1 for _, x in kit.values() if x['IsStock']) == 1
                for i6, (pn, x) in kit.items():
                    if x['IsStock'] and not one_stock:
                        continue  # (bodies_sql(): the car's own body's stock row again, at BODY_STOCK)
                    pack_n[i6] = (pn, k)
                    if x['IsStock']:
                        stock_n[k] = pn
                stock_n.setdefault(k, fh6specs.BODY_BLOCK + 100 * (k - 1) + fh6specs.BODY_STOCK)
            extra = [g for g in (u6['upgrades'] if u6 else []) if g['id'] in pack_n]
            mine_u = next((u for u in upgradable if u['type'] == t), None)
            plain_t = next((p for p in parts if p['type'] == t), None)
            if mine_u is None and (extra or (plain_t and u6)):
                # a plain part becomes an upgradable one: its models its stock upgrade's (the car's own body's stock
                # row)
                r = d2.execute(f'SELECT Id FROM [{tab}] WHERE CarBodyID = ? AND IsStock = 1 ORDER BY Id',
                               (own_body,)).fetchone()
                sid = r[0] if r else lo
                box_t = list((plain_t or {}).get('bounds') or [0.0] * 8)
                mine_u = {'ver': 3, 'type': t, 'shared': [([sid], m) for m in (plain_t['models'] if plain_t else [])],
                          'upgrades': [{'ver': 3, 'level': 0, 'stock': 1, 'id': sid, 'body': own_body,
                                        'parent_stock': 1, 'models': [], 'bounds': box_t}]}
                if plain_t:
                    parts.remove(plain_t)
                upgradable.append(mine_u)
            if mine_u is None:
                continue  # plain in the pack and in FH6: drawn on every body
            for g in extra:
                pn, k = pack_n[g['id']]
                mine_u['upgrades'].append({'ver': 3, 'level': g['level'], 'stock': int(bool(g['stock'])), 'id': lo + pn,
                                           'body': lo + k, 'parent_stock': 0, 'models': [],
                                           'bounds': list(g['bounds'] or [0.0] * 8)})
            at = {own_key(m['path']): i for i, (_, m) in enumerate(mine_u['shared'])}
            ids6 = {g['id'] for g in extra}
            for ids, m6 in (u6['shared'] if u6 else []):
                new = {lo + pack_n[i][0] for i in ids if i in ids6}
                got = self.conv.get(own_key(m6['path']))
                if not new or not got:
                    continue
                rel = norm(got[0]).lower()
                if rel in at:
                    old_ids, m = mine_u['shared'][at[rel]]
                    mine_u['shared'][at[rel]] = (sorted(set(old_ids) | new), m)
                else:
                    n = entry(m6)
                    if n:
                        at[rel] = len(mine_u['shared'])
                        mine_u['shared'].append((sorted(new), n))
            if not u6:
                # plain in FH6: on every body there, so each body's stock row draws what the car's own stock row does
                stock_g = next((g for g in mine_u['upgrades'] if g['stock'] and g['parent_stock']), None)
                for k in sorted(set(ks.values())):
                    if stock_g and lo + stock_n[k] not in {g['id'] for g in mine_u['upgrades']}:
                        twin(mine_u, stock_g, lo + stock_n[k], k)
            said.append(f'{UPGRADE_NAME.get(t, t)} {len(extra)}' + ('' if u6 else ' (plain in FH6: on every body)'))

        # the other parts keyed by the body (the roll cage): each upgrade again for each body
        for u in upgradable:
            if u['type'] not in (38, 39, 40, 41):
                continue
            for g in [g for g in u['upgrades'] if g['parent_stock'] and g['body'] != -1]:
                for k in sorted(set(ks.values())):
                    tn = fh6specs.body_twin(g['id'] - lo, k)
                    if tn is None:
                        self.log(f'    carbin: part {u["type"]}: upgrade {g["id"]} has no place in body {k}\'s rows')
                        continue
                    twin(u, g, lo + tn, k)
            said.append(f'{UPGRADE_NAME.get(u["type"], u["type"])}: the car\'s own again')
        self.log(f'    carbin: body kits: {len(keep)} other car bod{"y" if len(keep) == 1 else "ies"} '
                 f'({", ".join(str(b["n"]) for b in keep)}), the car body an upgradable part of {len(shared)} models; '
                 + '; '.join(said))

    def badge_args(self, src, part):
        """fh6_model options that give the badge MatIs of FH6 model src (made on base part `part`) FH6's own badges
        (fh6_badges.convert_badge(): a stock FH2 emblem MatI naming FH6's pictures): '@<MatI>=file:<its MatI data>',
        the data in the build folder's badge-matis, the pictures written into the pack's model folder (each once per
        car). The stand-ins of the material map read none of FH6's pictures: the GTD's badges came out bare carbon and
        aluminium plates, its trunk lettering a radiator grille. A badge whose pictures aren't all there, or whose
        name the model uses twice (the option goes by name), keeps its stand-in (badge_summary() lists them)."""
        import fh6_badges as fb
        if not hasattr(self, '_badges'):
            self._badges = {'pics': fb.Pictures(self.cfg, self.p['fh6'], self.fh6), 'made': {}, 'count': collections.Counter(),
                            'kept': [], 'done': set()}
        st = self._badges
        f = os.path.join(self.fh6, *(src + '.modelbin').split('/'))
        if not os.path.isfile(f):
            return []
        mats = matis(open(f, 'rb').read(), fh6=True)
        names = collections.Counter(n.lower() for n, _, _ in mats)
        place = 'cabin' if '/interior/' in '/' + norm(part).lower() else 'exterior'
        out_dir = os.path.join(os.path.dirname(os.path.dirname(self.out)), 'badge-matis')
        args, classes = [], collections.Counter()
        for name, path, d in mats:
            if not fb.wanted(path, d):
                continue
            key = f'{stem(src)}:{name}'
            if names[name.lower()] > 1:
                if key not in st['done']:
                    st['kept'].append(f'{key} (its name twice in the model)')
                    st['done'].add(key)
                continue
            try:
                data, files, rep = fb.convert_badge(self.cfg, self.p['fh6'], self.base, d, place, st['pics'], st['made'])
            except (ValueError, KeyError, OSError, IndexError, struct.error, SystemExit) as e:
                if key not in st['done']:
                    st['kept'].append(f'{key} ({type(e).__name__}: {e})')
                    st['done'].add(key)
                continue
            for entry, pic in files.items():
                dst = os.path.join(self.out, *entry.split('/'))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as fh:
                    fh.write(pic)
            os.makedirs(out_dir, exist_ok=True)
            mf = os.path.join(out_dir, re.sub(r'[^A-Za-z0-9_.-]', '_', f'{stem(src)}__{name}') + '.mati')
            with open(mf, 'wb') as fh:
                fh.write(data)
            args += ['--material', f'@{name}=file:{mf}']
            classes[rep['class']] += 1
            if key not in st['done']:
                st['count'][rep['class']] += 1
                st['done'].add(key)
        if classes:
            self.log(f'    badges: {sum(classes.values())} FH6\'s own ({", ".join(f"{k} {v}" for k, v in sorted(classes.items()))})')
        if any(fb.plate(path) and 'atlas' in path for _, path, _ in mats):
            args += ['--plate-later']  # the number plate's characters: written last (make(), fh6_plate.write_plates())
        return (args + self.plate_args_fh5(src, mats, place) + self.plate_args_fm(src, mats, place) +
                self.badge_args_fh5(src, f, mats) +
                self.material_args_fh5(src, f, mats))

    def plate_args_fh5(self, src, mats, place):
        """badge_args() for an FH5 car's number plate (fh6_badges.plate5()): its face and its characters made as
        FH6's plate's are, from FH5's own pictures (fh6_badges.fh5_plate()), and its screws FH5's own (fh5_badges,
        as a brake emblem is: their shader is FH2's too). Each is given by its MatI's name: fh6_model draws no plate
        material that isn't. The plate's shadow is left out. Nothing for another game's car, or with plates off."""
        import fh6_badges as fb
        if self.cfg.get('game') != 'fh5' or not PLATES_ON[0] or not any(fb.plate5(p) for _, p, _ in mats):
            return []
        import fh5_badges as b5
        st = self._badges
        names = collections.Counter(n.lower() for n, _, _ in mats)
        out_dir = os.path.join(os.path.dirname(os.path.dirname(self.out)), 'badge-matis')
        args, made = [], []
        for name, path, d in mats:
            what = fb.plate5(path) or ('screw' if path.endswith(fb.PLATE5_SCREW) else '')
            if not what:
                continue
            key = f'{stem(src)}:{name}'
            try:
                if names[name.lower()] > 1:
                    raise ValueError('its name twice in the model')
                if what == 'screw':
                    data, files, _ = b5.convert_badge(self.cfg['fh6'], self.mount, self.base, d, st.setdefault('made5', {}))
                else:
                    data, files, _ = fb.convert_badge(self.cfg, self.p['fh6'], self.base, d, place, st['pics'], st['made'],
                                                      badge=fb.fh5_plate(d, self.cfg['fh6']))
            except (ValueError, KeyError, OSError, IndexError, struct.error, SystemExit) as e:
                if key not in st['done']:
                    st['kept'].append(f'{key} ({type(e).__name__}: {e})')
                    st['done'].add(key)
                continue
            for entry, pic in files.items():
                dst = os.path.join(self.out, *entry.split('/'))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as fh:
                    fh.write(pic)
            os.makedirs(out_dir, exist_ok=True)
            mf = os.path.join(out_dir, re.sub(r'[^A-Za-z0-9_.-]', '_', f'{stem(src)}__{name}') + '.mati')
            with open(mf, 'wb') as fh:
                fh.write(data)
            args += ['--material', f'@{name}=file:{mf}']
            made.append({'atlas': 'characters', 'base': 'face'}.get(what, what))
            if key not in st['done']:
                st['count']['FH5'] += 1
                st['done'].add(key)
        if made:
            self.log(f"    number plate: {len(made)} of FH5's own ({', '.join(made)})")
        if 'characters' in made:
            args += ['--plate-later']  # written last, as an FH6 plate's (make(), fh6_plate.write_plates())
        return args

    def plate_args_fm(self, src, mats, place):
        """badge_args() for a Forza Motorsport car's number plate (fh6_badges.plate_fm()): its face and its
        characters made as FH6's plate's are, from the pictures Motorsport's own material library names
        (fh6_badges.fm_plate()), and in a plate's own model its screws, cut to their shape by their own picture
        (FH6's screw_ch1 read as FH6's badges are, Motorsport's plates/screw_ by fm_plate()). Each is given by its
        MatI's name: fh6_model draws no plate material that isn't. The plate's shadow is left out, as Motorsport
        draws none; so is a MatI of the plate's own model on a material Motorsport's library hasn't got (the
        black plate's shadow, on debug/boing). Nothing for another game's car, or with plates off."""
        import fh6_badges as fb
        if self.cfg.get('game') != 'fm' or not PLATES_ON[0] or not any(
                fb.plate_fm(p) in ('atlas', 'base') for _, p, _ in mats):
            return []
        st = self._badges
        names = collections.Counter(n.lower() for n, _, _ in mats)
        out_dir = os.path.join(os.path.dirname(os.path.dirname(self.out)), 'badge-matis')
        own_model = stem(src).lower().lstrip('f').startswith('plate')
        args, made = [], []
        for name, path, d in mats:
            what = fb.plate_fm(path)
            rel = path.replace('\\', '/').lower().split('/_library/materials/')[-1]
            if own_model and not what and not rel.startswith('_fmnext/') and names[name.lower()] == 1 and \
                    self.cfg.get('fm') and fb._fm_material(self.cfg['fm'], rel)[0] is None:
                args += ['--material', f'@{name}=-']
                self.log(f"    number plate: {name} is on a material Forza Motorsport hasn't got ({rel}): not drawn")
                continue
            if what not in ('atlas', 'base', 'screw') or (what == 'screw' and not own_model):
                continue
            key = f'{stem(src)}:{name}'
            try:
                if names[name.lower()] > 1:
                    raise ValueError('its name twice in the model')
                badge = fb.fm_plate(d, self.cfg) if path.split('/_library/materials/')[-1].startswith('plates/') else None
                data, files, _ = fb.convert_badge(self.cfg, self.p['fh6'], self.base, d, place, st['pics'], st['made'],
                                                  badge=badge)
            except (ValueError, KeyError, OSError, IndexError, struct.error, SystemExit) as e:
                if key not in st['done']:
                    st['kept'].append(f'{key} ({type(e).__name__}: {e})')
                    st['done'].add(key)
                continue
            for entry, pic in files.items():
                dst = os.path.join(self.out, *entry.split('/'))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as fh:
                    fh.write(pic)
            os.makedirs(out_dir, exist_ok=True)
            mf = os.path.join(out_dir, re.sub(r'[^A-Za-z0-9_.-]', '_', f'{stem(src)}__{name}') + '.mati')
            with open(mf, 'wb') as fh:
                fh.write(data)
            args += ['--material', f'@{name}=file:{mf}']
            made.append({'atlas': 'characters', 'base': 'face'}.get(what, what))
            if key not in st['done']:
                st['count']['Motorsport'] += 1
                st['done'].add(key)
        if made:
            self.log(f"    number plate: {len(made)} of Forza Motorsport's own ({', '.join(made)})")
        if 'characters' in made:
            args += ['--plate-later']  # written last, as an FH6 plate's (make(), fh6_plate.write_plates())
        return args

    def badge_args_fh5(self, src, f, mats):
        """badge_args() for an FH5 model (file f, its MatIs mats): the fh6_model options that give its badge, emblem,
        maker's fabric, sticker and brake emblem MatIs FH5's own (fh5_badges.model_options(): a stock FH2 badge MatI
        with the badge's parameters and pictures, docs/forza-horizon-5.md), the MatI data in the build folder's
        badge-matis and the pictures written into the pack's model folder (each once per car). FH5's badges are its
        library's mfr_ folders and exterior_misc/brake_emblem. It needs FH5's Content folder (converter.ini: fh5)
        and gives nothing without it, nor for a model that isn't FH5's (its Modl blob is version 1.2 or 1.3, FH6's 1.4),
        so an FH6 car is made as it was. One that can't be made keeps its stand-in (badge_summary())."""
        import fh5_badges as b5
        import fh6_model as fm
        # (a material of the car's own folder, _fmnext/... here, may be a badge too: fh5_badges.own_badge() says)
        own5 = self.cfg.get('game') == 'fh5'
        if not self.cfg.get('fh5') or not any(b5.wanted(path) or (own5 and path.startswith('_fmnext/')) for _, path, _ in mats):
            return []
        with open(f, 'rb') as fh:
            model = fh.read()
        if not any(b['tag'] == 'Modl' and (1, 2) <= tuple(b['ver']) <= (1, 3) for b in fm.read_bundle(model)[1]):
            return []
        st = self._badges
        out_dir = os.path.join(os.path.dirname(os.path.dirname(self.out)), 'badge-matis')
        if 'car5' not in st:  # the car's own pictures: a badge's MatI may name one (fh5_badges.convert_badge())
            import fh5_materials as m5
            st['car5'] = m5.CarPictures(self.fh6)
        args, files, rows = b5.model_options(self.cfg['fh5'], self.mount, self.base, model, out_dir, stem(src),
                                             st.setdefault('made5', {}), st['car5'])
        for entry, pic in files.items():
            dst = os.path.join(self.out, *entry.split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as fh:
                fh.write(pic)
        kept = {name: rep for name, _, rep in rows if not isinstance(rep, dict)}
        made = 0
        for name in dict.fromkeys(name for name, _, _ in rows):
            key = f'{stem(src)}:{name}'
            made += name not in kept
            if key in st['done']:
                continue
            st['done'].add(key)
            if name in kept:
                st['kept'].append(f'{key} ({kept[name]})')
            else:
                st['count']['FH5'] += 1
        if made:
            self.log(f'    badges: {made} FH5\'s own')
        return args

    def material_args_fh5(self, src, f, mats):
        """The fh6_model options that give an FH5 model (file f, its MatIs mats) its car's own dials
        (fh5_materials.model_options(): FH2's dial MatI reading FH5's day and night pictures,
        docs/forza-horizon-5.md), the MatI data in the build folder's material-matis and the pictures written into
        the pack's model folder (each once per car). It needs FH5's Content folder (converter.ini: fh5) and gives
        nothing without it, nor for a model that isn't FH5's (badge_args_fh5()'s test), so an FH6 car is made as it
        was. One that can't be made keeps its stand-in, and the log says why."""
        import fh5_materials as m5
        import fh6_model as fm
        if not self.cfg.get('fh5') or not any(m5.wanted(path) for _, path, _ in mats):
            return []
        with open(f, 'rb') as fh:
            model = fh.read()
        if not any(b['tag'] == 'Modl' and (1, 2) <= tuple(b['ver']) <= (1, 3) for b in fm.read_bundle(model)[1]):
            return []
        if not hasattr(self, '_materials5'):
            self._materials5 = {'car': m5.CarPictures(self.fh6), 'made': {}}
        st = self._materials5
        out_dir = os.path.join(os.path.dirname(os.path.dirname(self.out)), 'material-matis')
        args, files, rows = m5.model_options(self.cfg['fh5'], self.mount, self.base, model, out_dir, stem(src),
                                             st['car'], st['made'])
        for entry, pic in files.items():
            dst = os.path.join(self.out, *entry.split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as fh:
                fh.write(pic)
        # the report's class is 'dial', 'symbols', 'tag', 'lens' or 'embossed'
        for kind in ('dials', 'symbols', 'tags', 'lenses', 'embossed'):
            made = [(name, rep) for name, _, rep in rows if isinstance(rep, dict) and kind.startswith(rep['class'])]
            if made:
                self.log(f'    {kind}: {len(made)} FH5\'s own ({", ".join(name for name, _ in made)}), on {made[0][1]["template"]}: '
                         + '; '.join(sorted({f'{role} {how}' for _, rep in made for role, (_, how) in rep['pictures'].items()})))
        for name, path, rep in rows:
            if not isinstance(rep, dict):
                self.log(f'    {m5.what(path) or "dials"}: {name} keeps its stand-in ({rep})')
        return args

    def badge_summary(self):
        """The car's badges (badge_args()): how many are FH6's own, by class, and those that kept their stand-in."""
        st = getattr(self, '_badges', None)
        if not st:
            return
        pics = sum(1 for _ in st['made']) + len(st.get('made5', {}))
        fh6s = {k: v for k, v in st['count'].items() if k != 'FH5'}  # by class; FH5's are counted apart
        self.log(f'> badges: {sum(fh6s.values())} FH6\'s own ({", ".join(f"{k} {v}" for k, v in sorted(fh6s.items()))}), '
                 + (f'{st["count"]["FH5"]} FH5\'s own, ' if st['count'].get('FH5') else '') +
                 f'{pics} pictures made' + (f'; {len(st["kept"])} kept their stand-in: {"; ".join(st["kept"][:8])}'
                                           + (' ...' if len(st['kept']) > 8 else '') if st['kept'] else ''))

    def part(self, part, srcs, opts, failed):
        import numpy as np
        def args_of(these):
            a = ['--map', self.cfg['map'], '--keep-place']
            for o in these:
                if o.startswith('@ao-flat:'):
                    at = self.white_place(o[len('@ao-flat:'):])
                    if at:
                        a += ['--ao-at', f'{at[0]},{at[1]}']
                elif not o.startswith(('@polar:', '@place-by:', '@density:', '@density-max:', '@grille:', '@all-lods:')):
                    a.append(o)
            return a
        args = args_of(opts)
        # a model's own options, where the part's models name different materials alike (plan(): piece_opts)
        mine = (self.p.get('piece_opts') or {}).get(part) or {}
        mine_args = {src: args_of(o) for src, o in mine.items()}
        dst = os.path.join(self.out, part + '.modelbin')
        all_lods = {o[len('@all-lods:'):] for o in opts if o.startswith('@all-lods:')}
        # a showroom LOD with no model of its own: drawn at every LOD (its meshes' flags 0x1 -> 0x7f)
        # the car's own suspension model (plan(): an open-wheel car's): every mesh fixed to the body
        piece_args = lambda src: mine_args.get(src, args) + (['--lods', '0x1=0x7f'] if src in all_lods else []) + \
            (['--fixed'] if folder(src + '.modelbin') == 'suspension' else []) + \
            self.ao_mismatch(part, src, opts) + self.keep_paint_args([src]) + self.badge_args(src, part)
        convert = [self.cfg['fh2'], self.base, part + '.modelbin', '-']
        if len(srcs) == 1:
            if not self.convert(f'{srcs[0]} as {part}', convert + [os.path.join(self.fh6, srcs[0] + '.modelbin'), dst] +
                                piece_args(srcs[0]), dst, opts):
                failed.append(part)
                return
        else:
            pieces = []
            for src in srcs:
                piece = os.path.join(self.out, '.pieces', stem(src) + '.modelbin')
                if self.convert(f'{src} (for {part})', convert + [os.path.join(self.fh6, src + '.modelbin'), piece] +
                                piece_args(src), piece, mine.get(src, opts)):
                    pieces.append(piece)
                else:
                    failed.append(f'{part} ({src})')
            if not pieces or not self.tool(f'{part}: {len(pieces)} merged', ['merge', self.cfg['fh2'], self.base,
                                                                          part + '.modelbin', dst] + pieces +
                                                                         self.keep_paint_args(srcs)):
                failed.append(part + ' (merge)')
                return
        if any(o.startswith('@ao-flat:') for o in opts):
            self.ao_from_base(part, dst, next(o[len('@ao-flat:'):] for o in opts if o.startswith('@ao-flat:')))
        for o in opts:
            if o.startswith('@polar:') and not self.tool(f'{part}: rotor face unwrapped', ['polar', dst, o[7:]] +
                                                         [str(x) for x in POLAR]):
                failed.append(part + ' (polar)')
            if o.startswith('@density:') and not self.tool(f'{part}: heater lines\' UV density', ['density', dst] +
                                                           o[len('@density:'):].split('|')):
                self.log('    (no heater lines there: left as it is)')
            if o.startswith('@density-max:') and not self.tool(f'{part}: grille no finer than FH2\'s own',
                                                               ['density', dst] + o[len('@density-max:'):].split('|')
                                                               + ['max']):
                self.log('    (none of that grille there: left as it is)')
            if o.startswith('@place-by:'):
                try:
                    A, b = self.caliper_move(part, srcs[0], *o[len('@place-by:'):].split('|'))
                except (ValueError, IndexError) as e:
                    failed.append(f'{part} (place: {e})')
                    return
                if A is None:
                    self.log(f'    {part}: no wheel at its corner in both cars: where the base car has it')
                elif np.allclose(A, np.eye(3), atol=1e-6) and np.abs(b).max() < 0.0005:
                    self.log(f'    {part}: already where FH6 has it')
                elif not self.tool(f'{part}: moved by {np.round(b, 4)}' + (', mirrored' if np.linalg.det(A) < 0 else '') +
                                   (f', scaled x{abs(np.linalg.det(A)) ** (1 / 3):.4f}'
                                    if abs(abs(np.linalg.det(A)) ** (1 / 3) - 1) > 1e-4 else ''),
                                 ['place', dst] + [f'{x:.9g}' for x in list(A.ravel()) + list(b)]):
                    failed.append(part + ' (place)')

    def ao_from_base(self, part, dst, ao_name=None):
        """A converted part no FH6 AO map went into (@ao-flat: it reads the base map at a white place, or through
        FH6's UVs where the map is in the game's library) given the base car's own AO layout: each of its meshes that
        is the base part's shape (AO_BASE_LEAST of its vertices within 2 cm of the base car's own model of that part)
        takes that model's TEXCOORD2 at the nearest place (fh6_model.py ao-like), so it reads the base car's own map
        as the base car does. At a white place it is drawn with no shading where FH2's own parts are dark: flat by
        day and glowing where the light is all ambient. (An older car's own maps are in Textures/AO itself, ao_stem():
        with them read, what is left for this is the shared library's maps, calipers and rotors and the like.) A mesh
        that isn't the base part's shape (another car's, or what FH6 made anew) stays as it was; given the map's name
        (ao_name: the base car's, or the game's shared library's, as the wheels' are) it reads that map at one place,
        the level the map has where the mesh is nearest the base part (fh6_model.ao_like()'s `image`)."""
        entry = next((n for n in self.zip.namelist() if norm(n).lower() == norm(part).lower() + '.modelbin'), None)
        if not entry or not os.path.isfile(dst):
            return False
        donor = os.path.join(os.path.dirname(self.out), 'base-models', *(norm(part) + '.modelbin').split('/'))
        os.makedirs(os.path.dirname(donor), exist_ok=True)
        with open(donor, 'wb') as fh:
            fh.write(self.zip.read(entry))
        pic = self.base_ao_file(ao_name, os.path.dirname(donor)) if ao_name else None
        if self.tool(f'{part}: its AO layout from {self.base}\'s own {stem(part)}, where they are one shape',
                     ['ao-like', dst, donor, dst, str(AO_BASE_LEAST)] + ([pic] if pic else [])):
            return True
        self.log('    (not that shape, or it has no AO layout to give: left as it is)')
        return False

    def base_ao_file(self, ao_name, folder):
        """The base car's AO map `ao_name` (its file name less .swatchbin) written into `folder`, from the car's zip or
        else the game's shared library (media/cars/_library/Textures.zip): its path, or None."""
        want = ao_name.lower() + '.swatchbin'
        lib = os.path.join(self.cfg['fh2'], 'media', 'cars', '_library', 'Textures.zip')
        for z in [self.zip] + ([zipfile.ZipFile(lib)] if os.path.isfile(lib) else []):
            entry = next((n for n in z.namelist() if norm(n).lower().split('/')[-1] == want), None)
            if entry:
                path = os.path.join(folder, want)
                with open(path, 'wb') as fh:
                    fh.write(z.read(entry))
                return path
        return None

    def hidden_parts(self, failed):
        made = {norm(rel).lower() for rel, _ in self.conv.values()}
        for part in self.p['hidden']:
            if norm(part).lower() in made:
                # the pack's own model stands at that path (own_part()): hiding the base car's would write over it
                self.log(f'    {part}: not hidden, the pack\'s own model is at its path')
                continue
            if not self.tool(f'{part} hidden', ['hide', self.cfg['fh2'], self.base, part + '.modelbin',
                                                os.path.join(self.out, part + '.modelbin')]):
                failed.append(part + ' (hide)')
        pieces = os.path.join(self.out, '.pieces')
        if os.path.isdir(pieces):  # the merge's inputs, made above: not part of the car
            shutil.move(pieces, os.path.join(os.path.dirname(self.out), 'merged-pieces'))
        return failed

    def ao(self):
        import numpy as np
        import carbin
        import fh6_model as fm
        import swatchbin
        failed = []
        reads = carbin.model_ao(self.zip.read(zip_path(self.zip, self.base + '.carbin')))
        own_reads = carbin.model_ao(self.own) if self.own else None  # the FH6 car's own carbin: who reads what
        # who reads a map and stands on the car by the carbin the pack draws by: by the base car's alone, a kit's
        # bodyCustom_a out of body_a (a path the base car hasn't got) was left out, and the Unimog's bed, unshaded,
        # took the shading of the islands beside it in sawteeth (2026-12-13)
        drawn = carbin.model_ao(self.drawn_carbin())
        entries = {norm(n).lower(): n for n in self.zip.namelist()}
        jobs = []  # (FH6 map, the base map it's made on and levelled to, where it goes)
        for s6, target in self.p['ao']:
            found = glob.glob(os.path.join(self.fh6, 'Textures', 'AO', 'Swatches', s6 + '_AO_AO_*.swatchbin')) + \
                glob.glob(os.path.join(self.fh6, 'Textures', 'AO', s6 + '_AO.swatchbin'))  # an older car's
            if not found:
                failed.append(f'AO {s6} (not found)')
                continue
            jobs.append((self.fh6_ao_pick(found), target, target, True))
        for target, template, f6, level in dict(((t, (t, b, f, lv)) for t, b, f, lv in self.own_ao.values())).values():
            jobs.append((f6, template, target, level))  # a model's own map (the FH6 car's own carbin)
        shell, shaded = None, 0
        held = []  # the maps the painted shell reads, written once the car's kind of map is known (below)
        cabin = []  # the cabin's maps, likewise (ao_cabin())
        missing = getattr(self, '_ao_missing', set())
        atlas = self.ao_atlas(jobs, entries)
        failed += self.ao_shift_left()
        def level_map(dst, template, name, tname, ours_img, theirs_img, level, tag=''):
            # one map levelled to the base car's own: its values where the pack's models read it spread as the
            # base car's are where its models read theirs
            ours, theirs = [np.zeros(0)], [np.zeros(0)]
            # not the livery stickers (carpaint_livery: no stand-in of the map's is, its own maps are placeholders):
            # laid over a panel, they read its map again where they sit (the WTAC's hood map came out 6 darker)
            decal = '/basematerials/carpaint_livery.materialbin'
            for model, aos in reads.items():
                if tname not in aos or model not in entries:
                    continue
                theirs.append(swatchbin.sample(theirs_img, fm.texcoords(self.zip.read(entries[model]), 2)))
                conv = os.path.join(self.out, entries[model])
                if own_reads is None and os.path.isfile(conv):
                    ours.append(swatchbin.sample(ours_img, fm.texcoords(open(conv, 'rb').read(), 2, skip_pinned=True,
                                                                        skip_material=decal)))
            for model, aos in (own_reads or {}).items():
                conv = os.path.join(self.out, *model.split('/'))
                if name in aos and os.path.isfile(conv):
                    ours.append(swatchbin.sample(ours_img, fm.texcoords(open(conv, 'rb').read(), 2, skip_pinned=True,
                                                                        skip_material=decal)))
            ours, theirs = np.concatenate(ours), np.concatenate(theirs)
            if name.startswith('undercarriage') and len(ours) >= 50 and np.median(ours) > UNDER_AO:
                # the underside's own map (see UNDER_AO): FH6's picture, brought down to FH2's level under a car
                from PIL import Image
                k = UNDER_AO / float(np.median(ours))
                dark = np.clip(np.round(np.asarray(ours_img.convert('L'), np.float64) * k), 0, 255).astype(np.uint8)
                open(dst, 'wb').write(swatchbin.encode_ao(Image.fromarray(dark), self.zip.read(template)))
                self.log(f'    {tag}the underside: FH6\'s picture at FH2\'s level under a car (its parts read '
                         f'{np.median(ours):.0f} of 255, now {UNDER_AO}; FH2\'s own cars\' read {UNDER_AO})')
                return
            if not level:
                self.log(f'    {tag}not levelled (no part of the base car reads a map like it)')
            elif len(ours) and len(theirs):
                # no steeper than 4 (a near-flat FH6 map's noise would come out as speckles on the paint)
                data = swatchbin.encode_ao(swatchbin.level_ao(ours_img, ours, theirs, max_slope=4), self.zip.read(template))
                open(dst, 'wb').write(data)
                self.log(f'    {tag}levelled to ' + self.base + '\'s')
        for f6, template, target, level in jobs:
            s6 = ao_stem(f6) or os.path.basename(f6)
            dst = os.path.join(self.out, *norm(target).split('/'))
            if f6 in missing:
                from PIL import Image
                self.log(f'> AO {s6} as {target} (on {norm(template).split("/")[-1]})')
                self.log('    the game names it and hasn\'t got it: a blank one')
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                open(dst, 'wb').write(swatchbin.encode_ao(Image.new('L', (8, 8), 255), self.zip.read(template)))
            elif not run(self.log, f'AO {s6} as {target}' + (f' (on {norm(template).split("/")[-1]})' if template != target
                                                           else ''),
                       [os.path.join(HERE, 'swatchbin.py'), 'ao', f6, self.mount, self.base, template, dst]):
                failed.append(f'AO {s6}')
                continue
            if norm(target).split('/')[-1].lower() in atlas:
                self.ao_atlas_picture(dst, *atlas[norm(target).split('/')[-1].lower()])
            if '_ao_ao_' not in os.path.basename(f6).lower():
                # an older car's map (ao_stem()): FH2's own kind, the whole shading in it already. Shaded by the car's
                # shape as well it would be shaded twice; levelled, it is the same picture where FH2 has the car
                self.log('    an older car\'s map, FH2\'s own kind: as it is')
                continue
            twin = self.fh2_own_ao(s6, f6)
            if twin:
                # FH6 keeps some of an FH2 car's maps as they were, under its own names (the Cobra Daytona's wing,
                # door jambs and headlamps): shaded or levelled they would no longer be the picture FH2 draws
                self.log(f'    FH2\'s own picture ({twin}\'s {s6}_AO): as it is')
                continue
            name, tname = norm(target).split('/')[-1].lower(), norm(template).split('/')[-1].lower()
            ours_img, theirs_img = swatchbin.decode_ao(open(dst, 'rb').read()), swatchbin.decode_ao(self.zip.read(template))
            # a map the painted shell reads: FH2's large-scale shading from the car's own shape (fh6_ao.py), times
            # FH6's map (its detail). Levelled to the base car's map instead, each panel came out a flat grey of
            # its own, with a step at every seam
            try:
                mine = [self.own_ao_dst[k] for k, v in self.own_ao.items() if v[0] == target and k in self.own_ao_dst]
                if own_reads is None and mine:  # a model's own map: read by the models made with it, by their own UVs
                    readers = self.ao_readers_of(mine)
                else:
                    readers = self.ao_readers(name if own_reads is not None else tname, drawn, own_reads, entries)
                if any((g['paint'] or stem_shell) and g['uv'] is not None
                       for stem_shell, meshes in ((self.ao_on_shell(f), m) for _, m, f in readers) for g in meshes):
                    readers = [(st, m) for st, m, _ in readers]
                    from PIL import Image
                    import fh6_ao
                    if shell is None:
                        shell = self.ao_shell(drawn if own_reads is None else own_reads, entries)
                    term = fh6_ao.shade_image(shell, readers, ours_img.size)
                    try:
                        single = swatchbin.fh6_header(open(f6, 'rb').read())['fmt'].lower().startswith('bc4')
                    except Exception:  # noqa: BLE001 - a header swatchbin can't read: taken as the newer kind
                        single = False
                    # written below, once all of them are read: whether FH6's single-channel maps hold the whole
                    # shading shows on the car as a whole, not on one bumper
                    held.append((dst, template, name, np.asarray(ours_img.convert('L'), np.float64), term, len(readers),
                                 fh6_ao.map_points(shell, readers, ours_img) if single else None))
                    continue
                import fh6_ao
                if fh6_ao.cabin_on() and readers and f6 not in missing and 'light' not in name and \
                        all('interior' in f.split('/') for _, _, f in readers):
                    # a cabin's map: written below, once all of them are read (ao_cabin(): FH6 has two kinds)
                    self.log('    a cabin\'s map: made below, with the cabin\'s others')
                    cabin.append((dst, template, name, tname, ours_img, theirs_img, level,
                                  [(st, m) for st, m, _ in readers]))
                    continue
            except (ValueError, KeyError, IndexError, StopIteration, struct.error) as e:
                self.log(f'    not shaded by the car\'s shape ({type(e).__name__}: {e}): levelled instead')
            if 'light' in name and f6 not in missing:
                # a lamp's map: the base car's lamp is another design, so quantile to quantile matches nothing in
                # it. Levelled to the F1's small, deep-set tail lamp, the T.50's chrome bowl went from 170 to 118
                # on average and its pale honeycomb centre drew black (2026-12-12): FH6's own picture, as it is
                self.log('    a lamp\'s map: FH6\'s own picture, not levelled to the base car\'s lamp')
                continue
            if f6 in missing:
                # levelled, a flat map goes to the base map's darkest: white, as a part pinned at a white place reads
                self.log('    not on the painted shell: left white')
                continue
            level_map(dst, template, name, tname, ours_img, theirs_img, level)
        if cabin:
            self.ao_cabin(cabin, drawn if own_reads is None else own_reads, entries, level_map)
        if held:
            from PIL import Image
            import fh6_ao
            whole, level, share = fh6_ao.whole_shading([h[6] for h in held if h[6] is not None])
            if whole:
                # FH6's single-channel body maps (BC4: the G65's, the '12 Raptor's) hold the whole shading, as FH2's
                # do, on a linear scale: shaded by the car's shape as well they were shaded twice (the G65's doors
                # drew at 52 of 255 for the stock car's 156). Put on FH2's scale instead (fh6_ao.whole_image())
                self.log(f'> AO: FH6\'s single-channel body maps hold the whole shading already (open paint is {level:.0f} of '
                         f'255 in them' + (f', the car\'s sides {share:.2f} of that' if share is not None else '') +
                         '): put on FH2\'s scale, not shaded by the car\'s shape as well')
            for dst, template, name, raw, term, n, pts in held:
                if whole and pts is not None:
                    img = fh6_ao.whole_image(raw, level)
                    self.log(f'    {name}: FH6\'s own shading, on FH2\'s scale ({n} models read it)')
                else:
                    # a single-channel map of the detail kind can stop short of white too (FH6's files show two
                    # ceilings, about 207 and 231): the Integra '01's re-baked bonnet is 230 on open paint where
                    # FH2's own is 252, and drew a shade greyer than the wings beside it. Raised to FH2's 253 first
                    own = fh6_ao.open_level(pts) if pts is not None else None
                    top = own if own is not None else level if pts is not None else None
                    if top is not None and top < fh6_ao.WHOLE_CAPPED:
                        raw = np.clip(raw * 253.0 / max(top, 1.0), 0, 255)
                        self.log(f'    {name}: open paint is {top:.0f} of 255 in FH6\'s map: raised to FH2\'s 253')
                    img = np.clip(np.round(raw * term), 0, 255)
                    lit = term < 0.999
                    self.log(f'    {name}: shaded by the car\'s shape ({n} models read it; its level '
                             f'{term[lit].mean() * 255:.0f} of 255 where they do)' if lit.any() else
                             f'    {name}: shaded by the car\'s shape (nothing to shade)')
                    shaded += 1
                open(dst, 'wb').write(swatchbin.encode_ao(Image.fromarray(img.astype(np.uint8)), self.zip.read(template)))
        if shaded:
            self.log(f'> AO: {shaded} of {len(jobs)} maps shaded by the car\'s shape (FH2\'s sky and ground shading, '
                     'which FH6\'s maps leave out), the rest levelled to the base car\'s')
        if shell is not None:
            import fh6_ao_gpu
            if fh6_ao_gpu.note():  # the same numbers either way (fh6_ao_gpu.py): only how long they took
                self.log('    ' + fh6_ao_gpu.note())
        return failed

    def ao_marked(self, name, table, entries):
        """The model files the pack made that the carbin (table: carbin.model_ao()) has read an AO map (its file name,
        lower case), at the base car's paths or new ones (a kit's bodyCustom_a out of body_a), and the base car's own
        models that read it (their paths in the zip)."""
        made, base = [], []
        for model, aos in table.items():
            path = os.path.join(self.out, *(entries.get(model) or model).split('/'))
            if name in aos and os.path.isfile(path):
                made.append(path)
            elif name in aos and model in entries:
                base.append(model)
        return made, base

    def ao_atlas(self, jobs, entries):
        """{AO map file name (lower case): (its template, the left share's width in texels, [(the FH6 map made for a
        share or None, (u0, v0, u1, v1) of it, (x0, y0, x1, y1) of the map)])} for the maps some of whose models
        ao_mismatch() marked as reading another of FH6's maps (merged into a part FH6 draws with another map than
        the part's). Such a map is laid out as two: the part's own FH6 map squeezed into the left, and in a strip on
        the right, one above the other, the piece of each other FH6 map its marked models read (ao_atlas_picture()
        puts the picture together). Every model the carbin has read the map gets its TEXCOORD2 transforms rewritten to
        match, the marked ones told apart by the whole turns of u ao_mismatch() added (AO_TURN each). Pinned at one
        white place instead, as before, a panel read one flat level of a map made for others: the 787B's doors (FH6's
        fenders_a, in doorJambLF_a) 62 of 255 by a body at 137, the Unimog's (in doorHandleLF_a) 131, lighter than
        the cab beside them (2026-12-13). Where a map can't be laid out so (one of its models reads another map too,
        or is the base car's own, or the pack has the FH6 car's carbin), the marked models are pinned at its white
        place as before.
        shortcut: a marked model's UVs outside 0..1 of its FH6 map are cut off at its share's edge (they read the
        share beside it); a map split in more shares is left as two columns, if one ever needs a third, upgrade; a
        reader's UVs that tile the map (a transform with a scale past 1) squeeze wrongly, none seen on a shared map."""
        import numpy as np
        import carbin
        import fh6_ao
        import fh6_model as fm
        import swatchbin
        if not self.ao_extra:
            return {}

        def turns(d, span):
            # a mesh's TEXCOORD2 transform as (share, u, su, v, sv, lowest (u, v), highest, fits): the share
            # ao_mismatch() marked it with (0 none), its offsets moved by whole turns to where its UVs (span: UNORM,
            # before the transform) start in 0..1, the same place under wrap (two of the 787B's door jamb meshes
            # read FH6's fenders_a from u 15.5), and whether they stay in one turn: the plates of FH6's library read
            # 1.6 turns of their map, a Furai body mesh 10, which no share of a map holds (the part's own map keeps
            # its height, so a mesh of it may wrap in v: the T.50's trunk liner reads 1.15 turns)
            ou, su, ov, sv = struct.unpack_from('<4f', d, fm.uv_transforms_at(d) + 32)
            k = max(0, int(ou // AO_TURN)) if su or sv else 0
            ou -= AO_TURN * k
            r0, r1 = span if span is not None else ((0.0, 0.0), (1.0, 1.0))
            u, v = sorted((ou + su * r0[0], ou + su * r1[0])), sorted((ov + sv * r0[1], ov + sv * r1[1]))
            du, dv = np.floor(u[0]), np.floor(v[0])
            lo, hi = np.array([u[0] - du, v[0] - dv]), np.array([u[1] - du, v[1] - dv])
            return k, ou - du, su, ov - dv, sv, lo, hi, bool((hi if k else hi[:1]).max() <= 1 + 1 / 64)
        table = carbin.model_ao(self.drawn_carbin())
        templates = {norm(t).split('/')[-1].lower(): tpl for _, tpl, t, _ in jobs}
        missing = getattr(self, '_ao_missing', set())
        out = {}
        for name, shares in sorted(self.ao_extra.items()):
            made, base = self.ao_marked(name, table, entries)
            try:
                if self.own:
                    raise ValueError('the pack has the FH6 car\'s carbin')
                if name not in templates:
                    raise ValueError('no map of FH6\'s is made into it')
                if base:
                    raise ValueError(f'{", ".join(stem(b) for b in base[:3])} the base car\'s own')
                both = sorted({stem(m) for m, aos in table.items() if name in aos and any(a != name for a in aos)})
                if both:
                    raise ValueError(f'{", ".join(both[:3])} reading another map too')
                spans = {p: {g['index']: g['span'] for g in fh6_ao.mesh_geometry(open(p, 'rb').read(), lod=0xffff)}
                         for p in made}
                box = {}  # share: (lowest u, v, highest u, v) its models read in FH6's map
                for path in made:
                    meshes = [x for x in fm.read_bundle(open(path, 'rb').read())[1] if x['tag'] == 'Mesh']
                    for i, m in enumerate(meshes):
                        k, ou, su, ov, sv, lo, hi, fits = turns(m['data'], spans[path].get(i))
                        if k >= 1 and fits and i in spans[path]:
                            b = box.get(k)
                            box[k] = (np.minimum(b[0], lo), np.maximum(b[1], hi)) if b else (lo, hi)
                if not box:
                    continue  # its marked models aren't drawn
                tpl = templates[name]
                w, h = swatchbin._ao_header(self.zip.read(tpl))[:2]
                pad = 1 / 64
                rects = {k: (max(0.0, lo[0] - pad), max(0.0, lo[1] - pad), min(1.0, hi[0] + pad), min(1.0, hi[1] + pad))
                         for k, (lo, hi) in box.items()}
                area = sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects.values())
                xs = int(round((1 - min(0.5, max(0.15, 2 * area / (1 + area)))) * w))
                total, y, cells = sum(r[3] - r[1] for r in rects.values()), 0, {}
                for i, k in enumerate(sorted(rects)):
                    y1 = h if i == len(rects) - 1 else y + int(round((rects[k][3] - rects[k][1]) / total * h))
                    if y1 - y < 4 or w - xs < 4:
                        raise ValueError(f'a share of {w - xs} x {y1 - y} texels')
                    cells[k] = (xs / w, y / h, 1.0, y1 / h)
                    y = y1
                s0, writes, at, pinned = xs / w, [], self.ao_extra_at[name], 0
                for path in made:
                    blobs = fm.read_bundle(open(path, 'rb').read())[1]
                    for i, m in enumerate(x for x in blobs if x['tag'] == 'Mesh'):
                        d = bytearray(m['data'])
                        tr = fm.uv_transforms_at(d) + 32
                        k, ou, su, ov, sv, _, _, fits = turns(d, spans[path].get(i))
                        if not fits or (k >= 1 and k not in cells):  # a white place of the part's own map
                            struct.pack_into('<4f', d, tr, at[0] * s0, 0.0, at[1], 0.0)
                            pinned += 1
                        elif k == 0:  # the part's own map, squeezed into the left (a mesh pinned too: the same texel)
                            struct.pack_into('<4f', d, tr, ou * s0, su * s0, ov, sv)
                        elif k in cells:
                            (u0, v0, u1, v1), (x0, y0, x1, y1) = rects[k], cells[k]
                            a, b = (x1 - x0) / (u1 - u0), (y1 - y0) / (v1 - v0)
                            struct.pack_into('<4f', d, tr, x0 + (ou - u0) * a, su * a, y0 + (ov - v0) * b, sv * b)
                        m['data'] = bytes(d)
                    writes.append((path, fm.write_bundle(blobs)))
                by_k = {k: (s, f) for s, (k, f) in shares.items()}
                pictures = []
                for k in sorted(cells):
                    s, f6 = by_k.get(k, (None, None))
                    made_ = None
                    if f6 and f6 not in missing and os.path.isfile(f6):
                        made_ = os.path.join(os.path.dirname(self.out), 'ao-shares', f'{name[:-10]}-{s}.swatchbin')
                        os.makedirs(os.path.dirname(made_), exist_ok=True)
                        if not run(self.log, f'AO {s} for its share of {name}', [os.path.join(HERE, 'swatchbin.py'),
                                                                                 'ao', f6, self.mount, self.base, tpl,
                                                                                 made_]):
                            made_ = None  # white there: the car's shape still shades it
                    pictures.append((made_, rects[k], cells[k]))
                for path, data in writes:
                    open(path, 'wb').write(data)
                out[name] = (tpl, xs, pictures)
                self.log(f'> AO {name}: FH6\'s {", ".join(by_k[k][0] for k in sorted(cells) if k in by_k)} beside the '
                         f'part\'s own map, in {w - xs} of its {w} texels across, for the models FH6 draws with it '
                         f'({len(made)} models\' UVs pointed at their share'
                         + (f'; {pinned} meshes that read more than one turn of their map at a white place'
                            if pinned else '') + ')')
            except (ValueError, KeyError, IndexError, OSError, struct.error) as e:
                at = self.ao_extra_at.get(name)
                self.log(f'> AO {name}: not laid out as two ({type(e).__name__}: {e}): the models FH6 draws with '
                         f'another map read it at a white place ({at[0]}, {at[1]})')
                for path in made:
                    blobs = fm.read_bundle(open(path, 'rb').read())[1]
                    for m in (x for x in blobs if x['tag'] == 'Mesh'):
                        tr = fm.uv_transforms_at(m['data']) + 32
                        ou, su, ov, sv = struct.unpack_from('<4f', m['data'], tr)
                        if (su or sv) and ou >= AO_TURN:
                            d = bytearray(m['data'])
                            struct.pack_into('<4f', d, tr, at[0], 0.0, at[1], 0.0)
                            m['data'] = bytes(d)
                    open(path, 'wb').write(fm.write_bundle(blobs))
        return out

    def ao_shift_left(self):
        """The models still marked by ao_mismatch() once ao_atlas() is done (one it didn't find among the map's
        readers), as failures: drawn so, their AO UVs would be whole turns off."""
        import carbin
        import fh6_model as fm
        left, table = [], carbin.model_ao(self.drawn_carbin())
        entries = {norm(n).lower(): n for n in self.zip.namelist()}
        for f in sorted({p for name in self.ao_extra for p in self.ao_marked(name, table, entries)[0]}):
            for m in fm.read_bundle(open(f, 'rb').read())[1]:
                if m['tag'] == 'Mesh' and struct.unpack_from('<f', m['data'],
                                                             fm.uv_transforms_at(m['data']) + 32)[0] >= AO_TURN:
                    left.append(f'AO share of {os.path.basename(f)}')
                    break
        return left

    def ao_atlas_picture(self, dst, template, xs, pictures):
        """An AO map laid out as two (ao_atlas()): the part's own picture (dst, made from FH6's map) squeezed into
        the left xs texels, each share's piece of its FH6 map (made on the same template) in its place on the right,
        white where there's none; written to dst."""
        from PIL import Image
        import swatchbin
        w, h = swatchbin._ao_header(self.zip.read(template))[:2]
        pic = Image.new('L', (w, h), 255)
        pic.paste(swatchbin.decode_ao(open(dst, 'rb').read()).convert('L').resize((xs, h), Image.BILINEAR), (0, 0))
        for made, (u0, v0, u1, v1), (x0, y0, x1, y1) in pictures:
            if not made:
                continue
            m = swatchbin.decode_ao(open(made, 'rb').read()).convert('L')
            mw, mh = m.size
            box = (int(round(x0 * w)), int(round(y0 * h)), int(round(x1 * w)), int(round(y1 * h)))
            piece = m.crop((int(round(u0 * mw)), int(round(v0 * mh)), max(int(round(u1 * mw)), int(round(u0 * mw)) + 1),
                            max(int(round(v1 * mh)), int(round(v0 * mh)) + 1)))
            pic.paste(piece.resize((box[2] - box[0], box[3] - box[1]), Image.BILINEAR), box[:2])
        pic.save(os.path.join(os.path.dirname(self.out), 'ao-shares', os.path.basename(dst)[:-10] + '.png'))  # unshaded
        open(dst, 'wb').write(swatchbin.encode_ao(pic, self.zip.read(template)))

    def fh2_own_ao(self, s6, f6):
        """The FH2 car of the FH6 car's own name, where its AO map of this name (s6) is the picture FH6's file (f6)
        holds: the same size or half or double it, and no more than 3 of 255 from it a texel (mean). Else None."""
        import numpy as np
        import swatchbin
        if not hasattr(self, '_fh2_twin'):
            name = next((os.path.basename(f)[:-7] for f in glob.glob(os.path.join(self.fh6, '*.carbin'))), None)
            path = os.path.join(self.mount, 'media', 'cars', (name or '') + '.zip')
            self._fh2_twin = (name, zipfile.ZipFile(path)) if name and os.path.isfile(path) else None
        if not self._fh2_twin:
            return None
        name, z = self._fh2_twin
        entry = next((n for n in z.namelist() if norm(n).lower().split('/')[-1] == s6.lower() + '_ao.swatchbin'), None)
        if not entry:
            return None
        try:
            a = swatchbin.decode_fh6_ao(open(f6, 'rb').read()).convert('L')
            b = swatchbin.decode_ao(z.read(entry)).convert('L')
        except Exception:  # noqa: BLE001 - a picture swatchbin can't read isn't taken for FH2's own
            return None
        if a.size != b.size:
            if a.size[0] * b.size[1] != a.size[1] * b.size[0] or max(a.size[0], b.size[0]) > 2 * min(a.size[0], b.size[0]):
                return None
            a = a.resize(b.size)
        a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
        drawn = (a > 8) | (b > 8)
        return name if drawn.any() and np.abs(a - b)[drawn].mean() <= 3 else None

    def drawn_carbin(self):
        """The carbin the pack draws by: the FH6 car's own (--carbin fh6), else the one made in the model folder
        (kits, plain parts), else the base car's."""
        mine = os.path.join(self.out, zip_path(self.zip, self.base + '.carbin'))
        return self.own or (open(mine, 'rb').read() if os.path.isfile(mine) else
                            self.zip.read(zip_path(self.zip, self.base + '.carbin')))

    def ao_places(self):
        """{model (scene/..., lower case): [the carbin's 4 x 4s for it]} of the carbin the pack draws by."""
        if not hasattr(self, '_ao_places'):
            import carbin
            self._ao_places = carbin.model_places(self.drawn_carbin())
        return self._ao_places

    def ao_model(self, model, entries, own):
        """A carbin model's file as the pack has it: the one made (in the model folder), else the base car's own;
        None where there's neither."""
        conv = os.path.join(self.out, *model.split('/')) if own or model not in entries else \
            os.path.join(self.out, entries[model])  # made at the base car's path, or at a new one (a kit's)
        if conv and os.path.isfile(conv):
            return open(conv, 'rb').read(), True
        return (self.zip.read(entries[model]), False) if model in entries else (None, False)

    def ao_readers(self, map_name, reads, own_reads, entries):
        """[(stem, meshes, path)] of the models the pack made that read an AO map (its file name, lower case), each at
        the first place the carbin draws it (fh6_ao.mesh_geometry())."""
        import numpy as np
        import fh6_ao
        out = []
        own = {os.path.normcase(os.path.abspath(f)) for f in self.own_ao_dst.values()} if own_reads is None else set()
        # a model that reads its stock sibling's map through UVs taken from it (own_part(): ao-like) isn't one of the
        # map's readers here: a triangle of it across a seam of the sibling's layout lies over other islands, and
        # painted there the NSX Type S's widebody hashed its stock body's roof and rear wings (seen in game)
        taken = {(self.conv[k][0] + '.modelbin').lower() for k in self.ao_like if k in self.conv}
        for model, aos in (own_reads if own_reads is not None else reads).items():
            if map_name not in aos or model in taken:
                continue
            if model in entries and os.path.normcase(os.path.abspath(os.path.join(self.out, entries[model]))) in own:
                continue  # made with a map of its own: it no longer reads this one
            data, made = self.ao_model(model, entries, own_reads is not None)
            if data is None or not made:
                continue
            pl = self.ao_places().get(model)
            out.append((model.split('/')[-1][:-9], fh6_ao.mesh_geometry(data, place=np.array(pl[0]) if pl else None),
                        model))
        return out

    # the folders of a car's outer shell (scene/Exterior/<folder>/): what stands in the open, painted or not (the
    # Ami's doors are bare plastic). Not lamps (their insides are behind glass), the chassis, windows or wheels
    SHELL = ('bumperf', 'bumperr', 'doors', 'fenders', 'hood', 'platform', 'sideskirts', 'trunk', 'roof', 'body')

    def ao_on_shell(self, model):
        """Whether a model (its path in the car, lower case) is part of the outer shell."""
        parts = norm(model).lower().split('/')
        return 'exterior' in parts and len(parts) >= 2 and parts[-2] in self.SHELL

    def ao_readers_of(self, files):
        """[(stem, meshes, path)] of model files in the model folder, each at the first place the carbin draws it."""
        import numpy as np
        import fh6_ao
        out = []
        for f in sorted(set(files)):
            if not os.path.isfile(f):
                continue
            rel = norm(os.path.relpath(f, self.out)).lower()
            pl = self.ao_places().get(rel)
            out.append((os.path.basename(f)[:-9], fh6_ao.mesh_geometry(open(f, 'rb').read(),
                                                                         place=np.array(pl[0]) if pl else None), rel))
        return out

    def ao_shell(self, reads, entries):
        """The car as it stands, for its shading (fh6_ao.Shell): the exterior models its carbin draws that are on it as
        it leaves the Autoshow (no upgrade's, no wheels, none the plan hides), the pack's own where it made one, at
        every place the carbin draws them."""
        import numpy as np
        import fh6_ao
        import carbin
        hidden = {norm(h).split('/')[-1].lower() for h in self.p.get('hidden') or []}
        # on the car as it leaves the Autoshow by the carbin, not by name (carbin.stock_fit()): eight packs'
        # stock bumpers are bumperF_a_kit, and the '53 Corvette's race bonnets hood_raceCI and hood_racePS were
        # shaded as on the car, over each other and in its shape
        try:
            stock, replaces = carbin.stock_fit(self.drawn_carbin())
            replaces = {k.split('/')[-1][:-9]: {v.split('/')[-1][:-9] for v in vs} for k, vs in replaces.items()}
        except (ValueError, struct.error, IndexError, KeyError) as e:
            stock = replaces = None
            self.log(f'    the carbin\'s stock models unread ({type(e).__name__}: {e}): taken by their names')
        models = {}
        for model in reads:
            stem_ = model.split('/')[-1][:-9]
            if '/exterior/' not in model or '/wheels/' in model or '__slod' in model or stem_ in hidden or \
                    not (model in stock if stock is not None else fh6_ao.on_the_car(stem_)):
                continue
            data, _ = self.ao_model(model, entries, self.own is not None)
            if data is None:
                continue
            meshes = []
            for pl in self.ao_places().get(model) or [None]:
                meshes += fh6_ao.mesh_geometry(data, place=np.array(pl) if pl is not None else None)
            models[stem_] = meshes
        shell = fh6_ao.Shell(models, replaces)
        self.log(f'    the car\'s shape for its shading: {len(shell.models)} exterior models, '
                 f'{int(shell.grid.sum())} voxels of {getattr(shell, 'res', fh6_ao.RES) * 100:.2f} cm')
        return shell

    def ao_cabin_shell(self, reads, entries):
        """The car as it stands with its cabin in it, for the cabin's shading (fh6_ao.Shell on fh6_ao.TONE_CABIN):
        ao_shell()'s models and the cabin's own, at every place the carbin draws them, without the glass (a cabin
        point sees the sky through it) and without the cabin's stand-in for outside views (InteriorLOD)."""
        import numpy as np
        import fh6_ao
        import carbin
        hidden = {norm(h).split('/')[-1].lower() for h in self.p.get('hidden') or []}
        try:
            stock = carbin.stock_fit(self.drawn_carbin())[0]
        except (ValueError, struct.error, IndexError, KeyError):
            stock = None
        models = {}
        for model in reads:
            parts = model.split('/')
            stem_ = parts[-1][:-9]
            if not {'exterior', 'interior'} & set(parts) or {'wheels', 'interiorlod'} & set(parts) or \
                    '__slod' in model or 'glass' in stem_ or 'window' in model or stem_ in hidden or \
                    not (model in stock if stock is not None else fh6_ao.on_the_car(stem_)):
                continue
            data, _ = self.ao_model(model, entries, self.own is not None)
            if data is None:
                continue
            for pl in self.ao_places().get(model) or [None]:
                models.setdefault(stem_, []).extend(
                    fh6_ao.mesh_geometry(data, place=np.array(pl) if pl is not None else None))
        return fh6_ao.Shell(models, None, curve=fh6_ao.TONE_CABIN)

    def ao_cabin(self, cabin, reads, entries, level_map):
        """The cabin's AO maps (cabin: [(where it goes, the base car's map, its name, the base map's name, FH6's
        picture, the base car's, whether to level it, [(stem, meshes)] of the models that read it)]).

        FH6 keeps two kinds. An older car's hold the whole shading, as FH2's do (where a cabin point sees no sky
        they are as dark as FH2's own: 5 to 65 of 255 on the cars both games have), and levelled to the base car's
        map they land on FH2's own picture (10 to 25 of 255 out on those cars). A newer car's hold the detail alone,
        at 256 texels a side: the Temerario's seats are 222 where they see no sky, its dash 108. Levelled, those came
        out lightest wherever FH6's detail map is open, not where the sky is: the Temerario's console and dash strip
        drew two to five times lighter than the Huracan's and in blotches, the map's blocks stretched up to
        fourfold, and at night they stood out lit while the seats stayed dark (seen in game 2026-12-16). So that
        kind is shaded as FH2's own cabins are: by the sky each point sees past the car with its glass taken as
        open (fh6_ao.TONE_CABIN, from stock cars' cabins), times FH6's map as the detail it is."""
        import numpy as np
        import fh6_ao
        import swatchbin
        from PIL import Image
        try:
            shell = self.ao_cabin_shell(reads, entries)
            points = [fh6_ao.map_points(shell, c[7], c[4], paint=False) for c in cabin]
            car_there, car_n = fh6_ao.cabin_dark(points)
        except (ValueError, KeyError, IndexError, StopIteration, struct.error) as e:
            self.log(f'> AO: the cabin\'s maps not shaded by the car\'s shape ({type(e).__name__}: {e}): levelled instead')
            for c in cabin:
                level_map(*c[:7], tag=c[2] + ': ')
            return
        self.log(f'> AO: the cabin\'s {len(cabin)} maps, by the car\'s shape with its glass open ({len(shell.models)} models, '
                 f'{int(shell.grid.sum())} voxels): FH6\'s are ' +
                 (f'{car_there:.0f} of 255 where a cabin point sees no sky ({car_n} points; FH2\'s own cabins about 11)'
                  if car_there is not None else 'nowhere out of the sky\'s sight'))
        for (dst, template, name, tname, ours_img, theirs_img, level, readers), pts in zip(cabin, points):
            there, n = fh6_ao.cabin_dark([pts])
            if n < fh6_ao.CABIN_FEW:
                there, n = car_there, car_n
            share = fh6_ao.cabin_share(there) if there is not None and n >= fh6_ao.CABIN_FEW else 0.0
            if share < 1:  # the whole shading, or part of it: levelled to the base car's, as before
                level_map(dst, template, name, tname, ours_img, theirs_img, level, tag=name + ': ')
            if share <= 0:
                continue
            term = fh6_ao.shade_image(shell, readers, ours_img.size)
            top = fh6_ao.cabin_open(pts)
            img = 255.0 * term * np.clip(np.asarray(ours_img.convert('L'), np.float64) / top, 0.0, 1.0)
            if share < 1:
                levelled = np.asarray(swatchbin.decode_ao(open(dst, 'rb').read()).convert('L'), np.float64)
                if levelled.shape == img.shape:
                    img = share * img + (1 - share) * levelled
            img = np.clip(np.round(img), 0, 255).astype(np.uint8)
            open(dst, 'wb').write(swatchbin.encode_ao(Image.fromarray(img), self.zip.read(template)))
            lit = term < 0.999
            self.log(f'    {name}: FH6\'s map holds ' + ('the detail alone' if share >= 1 else f'part of the shading ({share:.0%} taken as detail)') +
                     f' ({there:.0f} of 255 where no sky is seen, {top:.0f} on its open parts): shaded by the car\'s shape, '
                     f'{len(readers)} models, the sky\'s share {term[lit].mean() * 255 if lit.any() else 255:.0f} of 255 where they read it')

    def physics(self):
        """The car's collision hull: FH6's physicsdefinition.bin made FH2's (fh6_physics.py: version 31 to 20, the stock
        body's hulls, FH6's flag 0x800 off, the bounds again), not the base car's, which collided as its own shape (the
        Ami as an Audi Sport Quattro: 4.16 m long for its 2.42). For 114 of the 177 cars in both games FH6's comes out
        as FH2's own file byte for byte; the rest are hulls FH6 made again for the same bodies. Returns what failed."""
        import numpy as np
        import fh6_physics
        src = next((f for f in glob.glob(os.path.join(self.fh6, '*')) if os.path.basename(f).lower() == 'physicsdefinition.bin'),
                   None)
        target = zip_path(self.zip, 'physicsdefinition.bin')
        if not src or not target:
            self.log('> collision hull: ' + ('FH6\'s car has none' if not src else f'{self.base} has none') +
                     f'; {self.base}\'s stays' * bool(target))
            return []
        notes = []
        try:
            data = fh6_physics.fh6_physics_to_fh2(open(src, 'rb').read(), self.zip.read(target), warnings=notes)
            new, old = fh6_physics.parse(data), fh6_physics.parse(self.zip.read(target))
        except (ValueError, struct.error) as e:
            self.log(f'> collision hull: FH6\'s can\'t be made FH2\'s ({e}); {self.base}\'s stays')
            return [f'collision hull ({e})']
        dst = os.path.join(self.out, *norm(target).split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)

        def size(pd):
            pts = np.concatenate([sh['verts'][:, :3] for sh in pd.shapes])
            e = pts.max(0) - pts.min(0)
            return f'{e[2]:.2f} x {e[0]:.2f} x {e[1]:.2f} m'
        self.log(f'> collision hull: FH6\'s, {len(new.shapes)} hulls, {size(new)} long x wide x high ({self.base}\'s: '
                 f'{size(old)})' + ''.join(f'; {n}' for n in notes))
        return []

    def lights(self):
        """The lamps' light: FH6's Lights.bin and LightPresets.bin made FH2's (fh6_lights.py), not the base car's,
        which hung its glows where its own lamps were (the packs' a median 6-77 cm off). Each FH6 lamp model's lights
        go on the pack model it was made into (the plan's parts; with FH6's own carbin, its own path). A light's bone is
        an index into the car's skeleton (1 its root; on the cars in both games 911 of 921 lamps name the same bone in
        each, 112 at another index), so FH6's goes to the base car's bone of that name, or the nearest above it the
        base has, as the converted models' meshes do: a pop-up lamp's glow rises with it. A light's rotation is in its bone's
        frame (its position in car space, the lamp at rest), so a light on an FH6 bone turned otherwise than the pack's is
        turned by the difference (the '92 RX-7's pop-up beams, 10 deg down on FH6's bone turned 46 deg, pointed 47 deg up
        once the base car's clip raised the lamps). FH6's types become FH2's (its indicator 70
        20 or 21 by side, its high beam 71 17, its 17 37), each preset is an FH2 stock one chosen for FH6's (FH6's are
        in physical units FH2 can't show), and FH6's extra spot lights and stacked near/far glows are left out. The
        two are written together: Lights.bin indexes that LightPresets.bin. Returns what failed."""
        import math
        import numpy as np
        import fh2_flares
        import fh6_lights as fl
        src = {n: os.path.join(self.fh6, n) for n in ('Lights.bin', 'LightPresets.bin')}
        target = {n: zip_path(self.zip, n) for n in src}
        # Forza Motorsport's car has a Lights.bin alone (version 3; its presets are in that game's one file for every
        # car, which fl.source_pair() has by name)
        have = fl.source_has_lights(src['Lights.bin'], src['LightPresets.bin'])
        if not have or not all(target.values()):
            self.log('> lights: ' + ('FH6\'s car has no Lights.bin and LightPresets.bin'
                                     if not have else f'{self.base} has none')
                     + f'; {self.base}\'s stay')
            return []
        where = {}
        for part, srcs, _ in self.p['parts']:
            for one in srcs:
                where.setdefault(norm(one).lower(), norm(part))
        where.update({k: rel for k, (rel, _) in self.conv.items()})
        car = 'game:\\media\\cars\\' + self.base.lower() + '\\'
        lost = set()

        def place(p6):
            k = norm(p6).lower()
            k = k[k.find('/scene/') + 1:] if '/scene/' in k else k
            k = k[:-len('.modelbin')] if k.endswith('.modelbin') else k
            if k not in where:
                lost.add(k.split('/')[-1])
                return None
            return car + where[k].replace('/', '\\').lower() + '.modelbin'
        try:
            import fh6_model as fm

            def skeleton(data):
                return fm.read_skel(next(b for b in fm.read_bundle(data)[1] if b['tag'] == 'Skel')['data'])
            base = fl.parse_lights(self.zip.read(target['Lights.bin']))
            sk6 = next(f for f in glob.glob(os.path.join(self.fh6, '**', '*_skeleton.modelbin'), recursive=True))
            b6 = skeleton(open(sk6, 'rb').read())
            sk2 = skeleton(self.zip.read(zip_path(self.zip, self.base + '_skeleton.modelbin')))
            b2 = [b[0] for b in sk2]
            at2 = {n.lower(): i for i, n in reversed(list(enumerate(b2)))}
            bone_map = {}
            for i in range(len(b6)):
                a = i
                while a >= 0 and b6[a][0].lower() not in at2:
                    a = b6[a][1]
                bone_map[i] = at2[b6[a][0].lower()] if a >= 0 else 1
            # each FH6 bone's rest orientation relative to the pack's (rows are a bone's axes: column form R2 R6^T)
            g6, g2 = fm.bone_globals(b6), fm.bone_globals(sk2)
            bone_turn, turned = {}, {}
            for i, j in bone_map.items():
                r6, r2 = g6[i][:3, :3], g2[j][:3, :3]
                r6 = r6 / np.linalg.norm(r6, axis=1, keepdims=True)
                r2 = r2 / np.linalg.norm(r2, axis=1, keepdims=True)
                m = r2 @ r6.T
                deg = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(m) - 1) / 2))))
                if deg > 1.0:
                    bone_turn[i] = fl.quat_of(m.tolist())
                    turned[i] = deg
            lights, presets, rep = fl.convert_car(*fl.source_pair(src['Lights.bin'], src['LightPresets.bin']), place,
                                                  bone_map=bone_map, bone_turn=bone_turn)
            rows = []
            if fh2_flares.on():
                lights, presets, rows = fh2_flares.spread_pack(self, lights, presets)
            out = fl.parse_lights(lights)
            n_presets = len(fl.parse_presets(presets).entries)
            bad = [l for l in out.lights if l.preset >= n_presets or l.type > 69 or l.attach >= len(out.attachments)]
            if bad:
                raise ValueError(f'{len(bad)} lights with a preset, type or model out of range')
        except (ValueError, struct.error, KeyError, FileNotFoundError, StopIteration, IndexError) as e:
            self.log(f'> lights: FH6\'s can\'t be made FH2\'s ({type(e).__name__}: {e}); {self.base}\'s stay')
            return [f'lights ({e})']
        for n, data in (('Lights.bin', lights), ('LightPresets.bin', presets)):
            dst = os.path.join(self.out, *norm(target[n]).split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
        left = [f'{rep[k]} {what}' for k, what in (('merged', 'stacked glows merged'),
                                                    ('dropped_spot', 'FH6-only spot lights'),
                                                    ('dropped_extra_beam', 'extra beams'),
                                                    ('dropped_type', 'of types FH2 hasn\'t got'),
                                                    ('unknown_preset', 'with no preset')) if rep.get(k)]
        if rep.get('dropped_no_model'):
            left.append(f'{rep["dropped_no_model"]} on models the pack hasn\'t got ({", ".join(sorted(lost))})')
        popup = sorted({f'{a.path.split(chr(92))[-1][:-len(".modelbin")]} on {b2[a.bone]}' for a in out.attachments
                        if a.bone != 1 and 0 <= a.bone < len(b2)})
        L6 = fl.parse_lights(fl.source_pair(src['Lights.bin'], src['LightPresets.bin'])[0])
        on = sorted({a.bone for a in L6.attachments if a.bone in turned})
        if rep.get('turned'):
            popup.append(f'{rep["turned"]} turned from FH6\'s bone frame (' +
                         ', '.join(f'{b6[b][0]} {turned[b]:.0f} deg' for b in on) + ')')
        self.log(f'> lights: FH6\'s, {len(out.lights)} on {len(out.attachments)} lamp models with {n_presets} presets '
                 f'({self.base}\'s: {len(base.lights)} on {len(base.attachments)}); from FH6\'s {rep["lights_in"]}' +
                 (f', less {", ".join(left)}' if left else '') +
                 (f'; {rep["lone_beam"]} lamp(s) with one always-on beam given FH2\'s short and long beam'
                  if rep.get('lone_beam') else '') +
                 (f'; following {", ".join(popup)}' if popup else '') +
                 ('; more presets than any FH2 car has (16)' if n_presets > 16 else ''))
        for r in rep.get('led_rows') or []:
            self.log(f'    lamp glows FH6 draws as one light, as FH2\'s LED lamps have them: {r}')
        for r in rows:
            self.log(f'    lamp glows, as FH2 lays them along a lamp: {r}')
        return []

    def rough_flake_kind(self, rep):
        """local_paint_map()'s kind_of for an FH6 or a Forza Motorsport car: solid or metallic for a library paint
        whose file name has no word for a kind (black_por, guardsred_por, tornadored_vw: about one entry in ten),
        from the paint's own FlakeRoughness in FH6's library (Motorsport's calibrated paints are FH6's: 725 of the
        757 in both have the same values). Solid at SOLID_FLAKE_ROUGHNESS or more: where FH2 has the same car's colour, its
        own paint is solid or not as this says on 33 of 40 such paints (as metallic, the default: 13 of 40). The
        flake values say less than the name where the name has a kind, so the name still comes first
        (docs/forza-motorsport.md, "This game's paints")."""
        import fh6_badges as fb
        import fh6_colours as fcol
        said = set()

        def kind_of(path):
            rel = norm(path).lower().split('/_library/materials/', 1)
            if len(rel) < 2:
                return None
            try:
                rough = fb._fh6_material(self.cfg['fh6'], rel[1])[1].get(fcol.FH6_PAINT_PARAMS['FlakeRoughness_floatVal'])
            except (OSError, KeyError, ValueError, IndexError, struct.error):
                return None
            if not rough or not isinstance(rough[1], float):
                return None
            kind = 'solid' if rough[1] >= SOLID_FLAKE_ROUGHNESS else 'metallic'
            if rel[1] not in said:
                said.add(rel[1])
                rep.append(f'{rel[1].split("/")[-1]}: no kind in its name, {kind} by its flake roughness {rough[1]:.2f}')
            return kind
        return kind_of

    def paint_map(self, read_lib, idx, mats, library, pictures, tpl, rep):
        """The paint each factory colour gets, a path_map for fh6_colours.fh6_colors_to_fh2(): FH6's rule
        (local_paint_map: a library paint of the same preview colour, else a stock paint of its kind in that colour),
        or for an FH5 car FH5's (fh5_colours.paint_map: FH2's own file where FH5 names one FH2 has, a paint with
        FH5's own values where it hasn't, and for what isn't a paint the FH2 material the FH5 map gives it).
        read_lib(rel) -> FH2's library material; idx: {its entries in lower case: as they are}."""
        import fh6_colours as fcol
        if self.cfg.get('game') != 'fh5':
            import fh2_paint
            own = fh2_paint.maker(self.cfg['fh6'], self.fh6, read_lib, rep) if fh2_paint.enabled() else None
            return fcol.local_paint_map(self.base, read_lib, mats, library=library, pictures=pictures,
                                        livery_template=tpl,
                                        kind_of=self.rough_flake_kind(rep), own=own)
        import fh5_colours as f5
        choice = map_choices(self.cfg)[0]

        def stand_in(path5):
            rel = f5.library_rel(path5)
            rel2 = f5.library_rel(choice.get('game:/media/cars/_library/materials/' + rel, '')) if rel else None
            return fcol.FH2_LIB + idx[rel2].replace('/', '\\') if rel2 in idx else None

        def read_car(rel):  # a paint the FH5 car keeps in its own zip (unpacked in self.fh6)
            f = os.path.join(self.fh6, *rel.split('/'))
            return open(f, 'rb').read() if os.path.isfile(f) else None
        return f5.paint_map(self.base, self.cfg['fh6'], self.mount, read_car, read_lib, idx, mats, library=library,
                            stand_in=stand_in, pictures=pictures, livery_template=tpl, report=rep)

    def colours(self):
        """The factory colours: FH6's ManufacturerColors.bin made FH2's (fh6_colours.py), not the base car's palette.
        FH6's zone names become FH2's bits. Each paint is FH2's library paint of the same preview colour where there is
        one (FH6 kept FH2's colours on many cars, under other makers' paint names), else a paint of the pack's own
        (FH2's stock cars keep 421 such in their zips): a stock paint of its kind (solid, metallic, pearl, matte) in
        that colour, under Materials/CarColors. FH2 cars have at most 28 colours, so FH6's after the 28th are left
        out. Returns what failed."""
        import fh6_colours as fcol
        src, target = os.path.join(self.fh6, 'ManufacturerColors.bin'), zip_path(self.zip, 'ManufacturerColors.bin')
        if not os.path.isfile(src) or not target:
            self.log('> factory colours: ' + ('FH6\'s car has none' if not os.path.isfile(src) else
                                              f'{self.base} has none') + f'; {self.base}\'s stay')
            return []
        mats, rep = {}, []
        # FH6's paints that read a picture (plan()'s paint_pics) as FH2's base livery paint, a stock one's copy
        pics, tpl = self.p.get('paint_pics') or {}, None
        if pics:
            try:
                with zipfile.ZipFile(os.path.join(self.mount, 'media', 'cars', BASE_LIVERY[0] + '.zip')) as tz:
                    tpl = tz.read(zip_path(tz, BASE_LIVERY[1]) or '')
            except (OSError, KeyError) as e:
                self.log(f'    factory colours: no base livery paint to copy ({BASE_LIVERY[0]}: {e}): plain paints')
        try:
            with zipfile.ZipFile(os.path.join(self.mount, 'media', 'cars', '_library', 'Materials.zip')) as lib:
                idx = {norm(n).lower(): n for n in lib.namelist()}
                library = fcol.fh2_library_paints((n, lib.read(n)) for n in lib.namelist()
                                                   if norm(n).lower().startswith('carcolors/'))
                data = fcol.fh6_colors_to_fh2(
                    self.more_colours(open(src, 'rb').read(), rep), self.zip.read(target),
                    self.paint_map(lambda r: lib.read(idx[norm(r).lower()]), idx, mats, library,
                                   lambda p6: pics.get(norm(p6).split('/')[-1].lower()), tpl, rep),
                    report=rep, zones=self.zone_bits())
            groups = fcol.read_colors(data)['groups']
            if len(groups) > 28:
                rep.append(f'{len(groups) - 28} colours after the 28th left out')
                groups = groups[:28]
                data = fcol.write_fh2_colors(groups)
            if not groups:
                raise ValueError('no colour FH2 can show')
            n_base = len(fcol.read_colors(self.zip.read(target))['groups'])
        except (ValueError, struct.error, KeyError, StopIteration) as e:
            self.log(f'> factory colours: FH6\'s can\'t be made FH2\'s ({type(e).__name__}: {e}); {self.base}\'s stay')
            return [f'factory colours ({e})']
        dst = os.path.join(self.out, *norm(target).split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        used = {e['path'].lower() for g in groups for e in g['entries']}
        own = 0
        for entry, paint in mats.items():
            rel = self.base_case(entry[:-len('.materialbin')]) + '.materialbin'
            if not any(u.endswith(norm(entry).lower().split('/')[-1]) for u in used):
                continue  # only in a colour left out
            own += 1
            path = os.path.join(self.out, *rel.split('/'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'wb').write(paint)
        mine = 'game:\\media\\cars\\' + self.base.lower() + '\\'
        said = collections.Counter(re.sub(r'^group \d+: ', '', r) for r in rep)  # each colour says the same
        self.log(f'> factory colours: FH6\'s, {len(groups)} ({self.base}\'s: {n_base}); '
                 f'{sum(1 for u in used if not u.startswith(mine))} FH2 library paints, {own} of its own' +
                 (f' ({", ".join(sorted(a[:-12] for a in pics if any(u.endswith(a) for u in used)))}: a base livery '
                  f'paint, FH6\'s picture on it)' if tpl and any(u.endswith(a) for a in pics for u in used) else '') +
                 ''.join(f'; {r}' + (f' (in {n} colours)' if n > 1 else '') for r, n in said.items()))
        return []

    MASK_TEMPLATE = ('AUD_SportQuattro_83', 'liverymasks/front.swatchbin')  # an FH2 BC4 mask (all 1,874 share a header)

    def masks(self):
        """The livery masks: FH6's LiveryMasks made FH2's (fh6_colours.py), not the base car's, whose masks were
        drawn for its own body's livery UVs. A mask is an image of the body's panels in the livery UV layout (the
        models' TEXCOORD3, which the converted models keep as FH6 has them); FH6's atlas is FH2's 1024 pixels with the
        windows beside it, so its body half is taken as it is and the window projections left out. Returns what
        failed."""
        import fh6_colours as fcol
        folder = next((os.path.join(self.fh6, d) for d in os.listdir(self.fh6) if d.lower() == 'liverymasks'), None)
        target = zip_path(self.zip, 'Masks.xml')
        xml6 = os.path.join(folder, 'Masks.xml') if folder else None
        if not xml6 or not os.path.isfile(xml6) or not target:
            self.log('> livery masks: ' + ('FH6\'s car has none' if not xml6 or not os.path.isfile(xml6)
                                           else f'{self.base} has none') + f'; {self.base}\'s stay')
            return []
        rep = []
        try:
            car, name = self.MASK_TEMPLATE
            with zipfile.ZipFile(os.path.join(self.mount, 'media', 'cars', car + '.zip')) as z:
                template = z.read(next(n for n in z.namelist() if norm(n).lower() == name))
            files = {n: open(os.path.join(folder, n), 'rb').read() for n in os.listdir(folder)
                     if n.lower().endswith('.swatchbin')}
            xml, textures = fcol.fh6_masks_to_fh2(open(xml6, 'rb').read(), files, template, rep)
            kept = [k for k, v in fcol.parse_masks_xml(xml).items() if v.get('valid') == 'true']
            if not kept:
                raise ValueError('no projection FH2 has')
        except (ValueError, struct.error, KeyError, StopIteration) as e:
            self.log(f'> livery masks: FH6\'s can\'t be made FH2\'s ({type(e).__name__}: {e}); {self.base}\'s stay')
            return [f'livery masks ({e})']
        here = norm(target).rsplit('/', 1)[0]
        have = {norm(n).rsplit('/', 1)[-1].lower(): norm(n) for n in self.zip.namelist()
                if norm(n).lower().startswith(here.lower() + '/')}  # the base car's spelling of each
        for n, data in [('Masks.xml', xml)] + sorted(textures.items()):
            dst = os.path.join(self.out, *have.get(n.lower(), f'{here}/{n}').split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
        self.log(f'> livery masks: FH6\'s, {", ".join(kept)}' + ''.join(f'; {r}' for r in rep))
        return []

    def damage_masks(self):
        """The dirt and scratch masks (Textures/Damage: splatterMask, impactMask): FH6's made FH2's, not the base
        car's, which are drawn for its own body (the Camaro ZL1 1LE got dirty in the Jaguar's pattern). Both are the
        body in the livery UV layout (TEXCOORD3, as the livery masks). FH2's splatter mask is how soon a place gets
        dirty; on 19 stock cars its level follows the height above the ground alone (236 up to 0.1 m, 143 at 0.3, 24
        at 0.5, 0 from 0.65). FH6 keeps that picture in the green channel of its own, smaller mask (on 24 cars both
        games have: correlation 1.00 on most), and its impact mask is FH2's as it is. Each is fitted to the base
        car's own file (its size, BC1, its mips). One FH6 hasn't got is written plain: no dirt, or no scratches,
        rather than another car's. Returns what failed."""
        import numpy as np
        import swatchbin as sb
        from PIL import Image
        failed = []
        for name, plain in (('splatterMask.swatchbin', 0), ('impactMask.swatchbin', 255)):
            target = zip_path(self.zip, name)
            if not target:
                self.log(f'> {name}: {self.base} has none')
                continue
            try:
                tpl = self.zip.read(target)
                t = sb.fh2_header(tpl)
                src = next((os.path.join(r, f) for r, _, fs in os.walk(self.fh6) for f in fs
                            if f.lower() == name.lower() and os.path.basename(r).lower() == 'damage'), None)
                if src:
                    im = sb.decode_fh6_image(open(src, 'rb').read())
                    how = f'FH6\'s, {im.width}x{im.height}'
                    if not plain and 'G' in im.getbands():
                        im, how = im.getchannel('G'), how + ', its green channel'
                else:
                    # shortcut: a plain mask where FH6 has none (94 of 691 cars: never dirty), make it from the
                    # body's height by the stock rule above when one of those cars is wanted
                    im, how = Image.new('L', (4, 4), plain), 'FH6 has none: plain ' + ('black' if not plain else 'white')
                levels = sb._levels(im, t['w'], t['h'], t['mips'], 'RGB')
                data = sb.encode_fh2(levels, tpl)
                off = np.abs(np.asarray(sb.decode_fh2(data).convert('RGB'), float) - levels[0]).mean()
                if off > 6:
                    raise ValueError(f'it reads back {off:.1f} levels off')
                dst = os.path.join(self.out, *norm(target).split('/'))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                open(dst, 'wb').write(data)
                self.log(f'> {name}: {how}; as {self.base}\'s {t["fmt"]} {t["w"]}x{t["h"]}, {t["mips"]} mips '
                         f'(reads back {off:.1f} levels off)')
            except (OSError, ValueError, KeyError, struct.error) as e:
                failed.append(f'{name} ({type(e).__name__}: {e})')
                self.log(f'> {name}: {type(e).__name__}: {e}; {self.base}\'s stays')
        return failed

    def wiper_masks(self):
        """The windscreen's wiper masks (Textures/Wiper/Swatches/<car>_wipers_MaskWiper, MaskEdgeSmear, MaskSmear,
        NormalEdgeSmear, and the Rear ones): made from the source car's own wiper_motion_gradient, not the base car's,
        which are drawn in the base car's windscreen UVs. On the converted glass they put the base car's wiped areas
        at random places: two wiped patches on the Panda over the Metro, its one wiper sweeping neither (testers,
        2026-12-11). FH2's MaskWiper (RGBA8) is per wiper an area and a sweep: R wiper one's area round G its sweep,
        A wiper two's round B (on 15 stock cars sampled, 96-100% of each sweep inside its area). FH6's gradient is
        those sweeps by themselves: its red FH2's green, its green FH2's blue (FH6's Escort has both: correlations
        0.9994 and 0.999, its 1024x1024 laid on FH2's 1024x512 as it is). FH5's and Forza Motorsport's cars have the
        same file. The two are drawn in different UVs of the glass: FH2's in TEXCOORD4 (the pane's flat projection;
        on 40 of 40 stock cars where it differs from TEXCOORD2, 96-100% of the wiped area lies on the windscreen in
        it, often under half in TEXCOORD2), FH6's in its TEXCOORD2 (on 8 converted cars the gradient lies wholly on
        the glass in it), and the pack's TEXCOORD4 is the base car's projection fitted to it (glass_uv(); the Panda's
        over the Metro's v 0.11..0.71, the T.50's far off). So the gradient is carried through the converted
        glass (glassF_a, glassR_a), triangle by triangle, from its TEXCOORD2 to its TEXCOORD4, as the game will
        read it; pixels just off the glass take the nearest one's. The areas are the sweeps' ground grown 3 pixels (the rest line reads 0);
        the edge masks are a band 2-8 pixels inside each area (FH2's peak 3 in) and a flat normal (125, FH2's
        away from the edge); the smear mask is the source's own wiper_smear split by area, else none. A base car
        mask with no source gradient is written empty (nothing wiped there) rather than left as the base car's.
        Returns what failed."""
        import numpy as np
        import fh6_model as fm
        import swatchbin as sb
        from PIL import Image
        from scipy import ndimage as nd
        failed = []
        names = self.zip.namelist()

        def source(fname):
            return next((os.path.join(r, f) for r, _, fs in os.walk(self.fh6) for f in fs
                         if f.lower() == fname and os.path.basename(r).lower() == 'wiper'), None)

        def carry(glass, W, H):
            """For the converted glass model `glass`, (where each pixel of a WxH map in its TEXCOORD4 reads FH6's
            TEXCOORD2 as (n, 2) in 0..1, which pixels those are, the TEXCOORD4 range) or None."""
            path = next((os.path.join(r, f) for r, _, fs in os.walk(self.out) for f in fs if f.lower() == glass), None)
            if not path:
                return None
            # the glass the masks are read on (gls_windsheild, a rear window's gls_window), not a frame beside it
            t = fm.uv_triangles(open(path, 'rb').read(), (2, 4), only=lambda p: 'gls_wind' in p)
            src, dst = t[2], t[4]
            if not len(dst):
                return None
            got = np.full((H, W, 2), np.nan, np.float32)
            px = dst * (W, H)
            for a, b in zip(px, src):
                x0, y0 = np.floor(a.min(0)).astype(int)
                x1, y1 = np.ceil(a.max(0)).astype(int)
                x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
                if x1 < x0 or y1 < y0:
                    continue
                yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
                q = np.stack([xx + 0.5, yy + 0.5], -1).reshape(-1, 2)
                m = np.array([a[1] - a[0], a[2] - a[0]]).T
                if abs(np.linalg.det(m)) < 1e-9:
                    continue
                l12 = np.linalg.solve(m, (q - a[0]).T).T
                w = np.column_stack([1 - l12.sum(1), l12])
                ok = (w >= -1e-4).all(1)
                if ok.any():
                    got[yy.ravel()[ok], xx.ravel()[ok]] = w[ok] @ b
            on = ~np.isnan(got[..., 0])
            if not on.any():
                return None
            dist, (iy, ix) = nd.distance_transform_edt(~on, return_indices=True)
            near = dist <= 8
            got = got[iy, ix]
            uv = dst.reshape(-1, 2)
            return got[near], near, (uv.min(0), uv.max(0)), on.mean()

        def sampled(img, where, W, H):
            """`img` (h, w, c) read at FH6 UVs `where` (n, 2), bilinear, into a WxH map's pixels `near`."""
            uvs, near = where
            h, w = img.shape[:2]
            out = np.zeros((H, W, img.shape[2]), np.float32)
            cy = np.clip(uvs[:, 1] * h - 0.5, 0, h - 1)
            cx = np.clip(uvs[:, 0] * w - 0.5, 0, w - 1)
            for c in range(img.shape[2]):
                out[..., c][near] = nd.map_coordinates(img[..., c], [cy, cx], order=1, mode='nearest')
            return out

        def read6(path):
            d = open(path, 'rb').read()
            try:
                return np.asarray(sb.decode_fh6_image(d).convert('RGBA')).astype(np.float32)
            except ValueError:
                return np.asarray(sb.decode_fh2(d).convert('RGBA')).astype(np.float32)

        for end, pre in (('front', ''), ('rear', 'rear')):
            base = {}
            for n in names:
                m = re.search(r'_wipers_' + pre + r'(maskwiper|maskedgesmear|masksmear|normaledgesmear)_[0-9a-f-]+'
                              r'\.swatchbin$', n.lower())
                if m and (pre or '_wipers_rear' not in n.lower()):
                    base[m.group(1)] = n
            if 'maskwiper' not in base:
                continue
            src = source(f'{pre + "_" if pre else ""}wiper_motion_gradient.swatchbin')
            smear = source(f'{pre + "_" if pre else ""}wiper_smear.swatchbin')
            try:
                tpl = self.zip.read(base['maskwiper'])
                t = sb.fh2_header(tpl)
                W, H = t['w'], t['h']
                sweep = np.zeros((H, W, 2), np.float32)
                way = carry('glassf_a.modelbin' if end == 'front' else 'glassr_a.modelbin', W, H) if src else None
                if src and way:
                    sweep = sampled(read6(src)[..., :2], way[:2], W, H)
                elif src:
                    g = read6(src)  # no converted glass to carry it through: FH6's layout as it is
                    for c in range(2):
                        sweep[..., c] = np.asarray(Image.fromarray(g[..., c]).resize((W, H), Image.BILINEAR))
                ground = [nd.binary_dilation(sweep[..., c] > 4, iterations=3) for c in range(2)]
                rgba = np.stack([ground[0] * 255.0, sweep[..., 0], sweep[..., 1], ground[1] * 255.0], -1)
                pics = {'maskwiper': rgba}
                inside = [nd.distance_transform_edt(a) for a in ground]
                band = [np.where(a, 255 * np.exp(-((d - 3.5) / 2.0) ** 2), 0) for a, d in zip(ground, inside)]
                pics['maskedgesmear'] = np.stack(band + [np.zeros((H, W)), np.full((H, W), 255.0)], -1)
                pics['normaledgesmear'] = np.stack([np.full((H, W), 125.0)] * 2 + [np.zeros((H, W)),
                                                                                   np.full((H, W), 255.0)], -1)
                sm = np.zeros((H, W), np.float32)
                if smear and way:
                    sm = sampled(read6(smear)[..., :1], way[:2], W, H)[..., 0]
                elif smear:
                    sm = np.asarray(Image.fromarray(read6(smear)[..., 0]).resize((W, H), Image.BILINEAR))
                pics['masksmear'] = np.stack([sm * ground[0], sm * ground[1], np.zeros((H, W)),
                                              np.full((H, W), 255.0)], -1)
                wrote = []
                for kind, entry in sorted(base.items()):
                    tp = self.zip.read(entry)
                    th = sb.fh2_header(tp)
                    # each channel by itself: PIL resizes RGBA premultiplied, which would blank wiper one's
                    # channels wherever wiper two's area (alpha) is 0, a one-wiper car's whole map
                    px = pics[kind].clip(0, 255).astype(np.float32)
                    levels = []
                    for lv in range(th['mips']):
                        mw, mh = max(th['w'] >> lv, 1), max(th['h'] >> lv, 1)
                        levels.append(np.stack([np.asarray(Image.fromarray(px[..., c]).resize(
                            (mw, mh), Image.BOX if lv else Image.LANCZOS)) for c in range(4)], -1)
                            .clip(0, 255).round().astype(np.uint8))
                    data = sb.encode_fh2(levels, tp)
                    back = np.asarray(sb.decode_fh2(data).convert('RGBA'), float)
                    used = [0, 1, 2, 3] if th['fmt'] == 'rgba8' else [0, 1]
                    off = np.abs(back[..., used] - np.asarray(levels[0], float)[..., used]).mean()
                    if off > 6:
                        raise ValueError(f'{kind} reads back {off:.1f} levels off')
                    dst = os.path.join(self.out, *norm(entry).split('/'))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    open(dst, 'wb').write(data)
                    wrote.append(f'{kind} {th["fmt"]} {th["w"]}x{th["h"]} ({off:.1f} off)')
                n1, n2 = (int((sweep[..., c] > 4).sum()) for c in range(2))
                lo, hi = way[2] if way else ((0, 0), (1, 1))
                how = (f'from {os.path.basename(src)}: wiper one {100 * n1 / (W * H):.1f}% of the map, wiper two '
                       f'{100 * n2 / (W * H):.1f}%, ' +
                       (f'carried through the glass from FH6\'s TEXCOORD2 to TEXCOORD4 (u {lo[0]:.2f}..{hi[0]:.2f}, '
                        f'v {lo[1]:.2f}..{hi[1]:.2f}; the glass covers {100 * way[3]:.0f}% of the map)' +
                        ('; TEXCOORD4 runs well past 0..1, so the glass repeats over the map: the wipe may not '
                         'follow the blade' if min(lo) < -0.1 or max(hi) > 1.1 else '')
                        if way else 'no converted glass to carry it through: laid as it is') if src else
                       'the source car has no ' + (pre + ' ' if pre else '') + 'wiper gradient: written empty')
                self.log(f'> wiper masks ({end}): {how}; smear ' + ('its own' if smear else 'none') +
                         f'; as {self.base}\'s ' + ', '.join(wrote))
            except (OSError, ValueError, KeyError, struct.error) as e:
                failed.append(f'wiper masks, {end} ({type(e).__name__}: {e})')
                self.log(f'> wiper masks ({end}): {type(e).__name__}: {e}; {self.base}\'s stay')
        return failed

    def avpins(self):
        """The Forzavista pins: FH6's <media>.avpins made FH2's (fh6_colours.py), placed on FH6's body (they're in its
        locators' frames, and the pack has FH6's locators), not the base car's. A template FH2 has is kept (none:
        Default, which FH6's then target); FH6's customise pins and attributes go; tours get FH2's paths. Run after
        locators(). Returns what failed."""
        import fh6_colours as fcol
        src = next((f for f in glob.glob(os.path.join(self.fh6, '*.avpins'))), None)
        target = zip_path(self.zip, self.base + '.avpins')
        if not src or not target:
            self.log('> Forzavista pins: ' + ('FH6\'s car has none' if not src else f'{self.base} has none') +
                     f'; {self.base}\'s stay')
            return []

        def templates(root):
            lib = os.path.join(root, 'media', 'cars', '_library')
            return {os.path.basename(f)[:-len('.avpins')]: open(f, encoding='utf-8-sig').read()
                    for f in glob.glob(os.path.join(lib, '*.avpins'))}
        rep = []
        try:
            with zipfile.ZipFile(os.path.join(self.mount, 'media', 'Cinematics.zip')) as z:
                cinematics = [n[:-4] for n in z.namelist() if n.lower().endswith('.xml')]
            loc = os.path.join(self.out, *norm(zip_path(self.zip, 'Locators.xml')).split('/'))
            text = open(loc, encoding='utf-8').read() if os.path.isfile(loc) else \
                self.zip.read(zip_path(self.zip, 'Locators.xml')).decode('utf-8')
            names = set(re.findall(r'<Name value="([^"]+)"\s*/>', text))
            data = fcol.fh6_avpins_to_fh2(open(src, 'rb').read(), templates(self.mount), templates(self.cfg['fh6']),
                                          cinematics, names, rep)
            fcol.parse_avpins(data)
        except (ValueError, KeyError, StopIteration, ET.ParseError) as e:
            self.log(f'> Forzavista pins: FH6\'s can\'t be made FH2\'s ({type(e).__name__}: {e}); {self.base}\'s stay')
            return [f'Forzavista pins ({e})']
        dst = os.path.join(self.out, *norm(target).split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        self.log(f'> Forzavista pins: FH6\'s, {data.count(b"<PointOfInterest ")} pins' + ''.join(f'; {r}' for r in rep))
        return []

    def dash(self):
        """The dash displays' page: FH6's UI\\<car>.xaml and its pictures made FH2's (fh6_dash.py), for the screens it
        was laid out for (the converted models keep FH6's screen meshes and their UVs), not the base car's page, which
        showed in pieces on them. FH6's pages are FH2's system (all 493 port); a car whose page can't be made FH2's,
        or that has screens and no page, gets a plain page of its own on them (speed, gear, an rpm bar to its
        redline); one with neither keeps the base car's. Run after the models are made. Returns what failed."""
        import math
        from PIL import Image
        import fh6_dash as fd
        import swatchbin as sb
        ui = next((os.path.join(self.fh6, d) for d in os.listdir(self.fh6) if d.lower() == 'ui'), None)
        page6 = next((os.path.join(ui, f) for f in sorted(os.listdir(ui)) if f.lower().endswith('.xaml')), None) \
            if ui else None
        target = zip_path(self.zip, self.base + '.xaml') or f'UI/{self.base}.xaml'
        folder = self.base_case(norm(target).rsplit('/', 1)[0] + '/Textures/x')[:-2]
        models = [open(f, 'rb').read() for f in glob.glob(os.path.join(self.out, '**', '*.modelbin'), recursive=True)]
        try:
            rects = fd.screen_rects(models)
        except (ValueError, struct.error, KeyError, IndexError, StopIteration) as e:
            self.log(f'    dash: the screens couldn\'t be read ({type(e).__name__}: {e})')
            rects = []
        where = ', '.join(f'{x0:g}-{x1:g} x {y0:g}-{y1:g}' for x0, y0, x1, y1 in rects) or 'none found'
        text, wanted, how = None, [], ''
        if page6:
            text, wanted, notes, problems = fd.port_page(open(page6, encoding='utf-8-sig').read(), self.base)
            if problems:
                self.log(f'    dash: FH6\'s page can\'t be made FH2\'s ({"; ".join(problems)})')
                text, wanted = None, []
            else:
                how = f'FH6\'s, {len(wanted)} pictures' + ''.join(f'; {n}' for n in notes)
        if text is None:
            if not rects:
                self.log(f'> dash: ' + ('FH6\'s car has no page and' if not page6 else 'FH6\'s page can\'t be used and') +
                         f' the models have no screens: {self.base}\'s page stays')
                return []
            redline = float(self.p.get('redline') or 7000)
            text = fd.plain_page(self.base, rects, int(math.ceil((redline + 500) / 1000) * 1000), int(redline),
                                 max_gear=1 if self.p.get('electric') else 10,
                                 min_gear=-1)
            how = f'a plain page of its own (speed, gear, rpm bar to {redline:g}) on its largest screen'
        dst = os.path.join(self.out, *norm(target).split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'w', encoding='utf-8', newline='').write(text)
        have = {}
        if ui:
            for root, _, files in os.walk(ui):
                for f in files:
                    if f.lower().endswith('.swatchbin'):
                        have.setdefault(f[:-len('.swatchbin')].lower(), os.path.join(root, f))
        missing = []
        for car, name in wanted:
            src = have.get(name.lower())
            data = None
            if src:
                data = open(src, 'rb').read()
            elif car and car.lower() != self.p['fh6'].lower():  # another FH6 car's picture
                zp = os.path.join(self.cfg['fh6'], 'media', 'cars', car + '.zip')
                if os.path.isfile(zp):
                    with zipfile.ZipFile(zp) as z:
                        n = next((n for n in z.namelist() if norm(n).lower() == f'ui/textures/{name.lower()}.swatchbin'),
                                 None)
                        data = z.read(n) if n else None
            try:
                out = fd.texture(data) if data else None
            except (ValueError, struct.error, KeyError) as e:
                self.log(f'    dash: {name}: {type(e).__name__}: {e}')
                out = None
            if out is None:  # FH6 hasn't got it either (3 of its pages name such): a clear one, so the page loads
                missing.append(name)
                out = sb.new_ui(Image.new('RGBA', (8, 8), (0, 0, 0, 0)))
            path = os.path.join(self.out, *f'{folder}/{name}.swatchbin'.split('/'))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'wb').write(out)
        self.log(f'> dash: {how}; screens at page pixels {where}' +
                 (f'; pictures FH6 hasn\'t got, left clear: {", ".join(missing)}' if missing else ''))
        return []

    def pivots(self):
        """FH6's moving parts turned about FH6's pivots (car_bones.py), not the base car's: the pack keeps the base
        car's skeleton and part clips, and FH6's parts, drawn where FH6 has them, turned about its pivots (the RX-7's
        pop-up lamps 15 cm off rose down and forward; its needles swung 10 cm off their dials). Each bone a base clip
        animates that FH6's skeleton has is moved to FH6's place across the axis the clip turns it about, in the clips,
        both skeletons and every model's copy, and the meshes on it are moved back so nothing moves at rest. The
        parts FH6's own clips say how they move (fh6_motions(); the pop-up lamps for now, car_bones.FH6_TURNS) go to
        FH6's hinge instead and turn by FH6's angle about FH6's axis, with the base clips' timing. Run after every
        model is made. Returns what failed."""
        import numpy as np
        import car_bones
        sk6 = next(iter(glob.glob(os.path.join(self.fh6, '**', '*_skeleton.modelbin'), recursive=True)), None)
        try:
            # with FH6's own skeleton and clips (own_skeleton()) no bone goes to FH6's hinge: it's there
            ours = glob.glob(os.path.join(self.out, '**', '*.modelbin'), recursive=True)
            dials = car_bones.dial_centres(open(f, 'rb').read() for f in ours
                                           if '/interior/' in f.replace('\\', '/').lower())
            moves, notes = car_bones.plan(self.zip, self.base, open(sk6, 'rb').read(),
                                          {} if self.own_sk else self.fh6_motions(), dials,
                                          {} if self.own_sk else self.fh6_gauges()) if sk6 else ({}, [])
            for n in notes:
                self.log(f'    moving parts: {n}')
            wheel = self.wheel_bones_move()
            if wheel:
                moves[wheel.bone] = wheel
            corners = self.suspension_moves(moves)
            moves.update(corners)
            if not moves:
                self.log('> moving parts: ' + ('FH6\'s own bones and clips' if self.own_sk else
                                               'every pivot the base car\'s clips turn is FH6\'s already' if sk6 else
                                               'FH6\'s car has no skeleton: the base car\'s pivots stay'))
                return []
            own = sorted(n for n, mv in moves.items() if mv.fh6 is not None and
                         not isinstance(mv.fh6, (car_bones.NeedleTurn, car_bones.WiperStretch)))
            dial = sorted(n for n, mv in moves.items() if isinstance(mv.fh6, car_bones.NeedleTurn))
            sweep = sorted(n for n, mv in moves.items() if isinstance(mv.fh6, car_bones.WiperStretch))
            self.log(f'> moving parts: {len(moves) - bool(wheel) - len(corners)} bones to FH6\'s pivots' +
                     (f' ({", ".join(own)} to FH6\'s hinges, turning as FH6\'s clips turn them)' if own else '') +
                     (f' ({", ".join(dial)} turning about their FH6 bones\' axes, square to FH6\'s dials)' if dial else '') +
                     (f' ({", ".join(sweep)} sweeping as far as FH6\'s wipers)' if sweep else '') +
                     (', and the steering wheel\'s with the driver' if wheel else ''))
            return car_bones.apply(moves, self.zip, self.base, self.out, self.log)
        except (ValueError, KeyError, IndexError, StopIteration, struct.error, np.linalg.LinAlgError) as e:
            self.log(f'> moving parts: {type(e).__name__}: {e}; the base car\'s pivots stay')
            return [f'moving parts ({e})']

    def suspension_moves(self, moves):
        """{bone: car_bones.Move} putting the spindle bone of each corner the pack's state machine (.gsf) animates at
        the source car's wheel, along and across the car. The game puts a corner's spindle and hub bones at the wheel
        itself (game+0xf6d0d0), but not where the .gsf has suspension<corner>:distancefromrest: there the skeleton and
        the suspension clips pose them, and the 16 stock cars with one (the LM002, Bronco, H1, Ram Runner ...) keep
        those spindles on the wheel (within 4 cm along, 6 across). The Unimog's rear tyres were drawn at the LM002's
        axle, 43 cm ahead of FH6's, the spindle's place (2026-12-13). The highest bone above the spindle that nothing
        in `moves` (pivots()'s plan) is at or below moves wholly, with what's below it and the clips that animate it:
        the rear's whole LM002 suspension, the front's hub below the knuckle pivots() put at FH6's."""
        import car_bones
        import carbin
        import numpy as np
        from granny import anim
        gsf = next((n for n in self.zip.namelist() if n.lower().endswith('.gsf')), None)
        S6 = self.fh6_carbin_raw()
        if not gsf or S6 is None:
            return {}
        corners = sorted({c.decode().lower() for c in re.findall(rb'(LF|RF|LR|RR)_distancefromrest',
                                                                  self.zip.read(gsf))})
        if not corners:
            return {}
        src = {corner_of(e['matrix'][12:15]): e['matrix'][12:15] for _, t, e in carbin.all_models(carbin.to_fh2(S6))
               if t == 43 and corner_of(e['matrix'][12:15])}
        _, _, bones = car_bones.modelbin_bones(self.zip.read(car_bones.modelbin_skeleton_entry(self.zip, self.base)))
        names = [b[0] for b in bones]
        _, g_now = car_bones.with_places(bones, {n: mv.new for n, mv in moves.items()})  # as pivots() leaves them
        tracks = {}
        for entry, data in car_bones.base_clips(self.zip).items():
            try:
                tracks[entry] = set(anim.Clip(data).tracks)
            except (ValueError, KeyError, IndexError, struct.error) as e:
                self.log(f'    suspension: {entry} unread ({type(e).__name__}: {e})')
        out, said = {}, []
        for c in corners:
            sp = next((i for i, n in enumerate(names) if n.lower() == 'spindle' + c), None)
            if sp is None or c not in src:
                said.append(f'{c.upper()}: no spindle bone or no source wheel, left')
                continue
            d = np.array([src[c][0] - g_now[sp][3, 0], 0.0, src[c][2] - g_now[sp][3, 2]])
            if abs(d).max() < 0.01:
                continue
            chain, i = [], sp
            while 0 <= i < len(names) and names[i].lower() not in ('root', '<root>') and names[i] not in chain:
                if names[i] in moves:
                    break
                chain.append(names[i])
                i = bones[i][1]
            if not chain:
                said.append(f'{c.upper()}: its spindle is moved already, left')
                continue
            top = chain[-1]
            old = g_now[names.index(top)][3, :3].copy()
            clips = sorted(e for e, t in tracks.items() if top in t)
            out[top] = car_bones.Move(top, old, old + d, None, 0.0, clips, True)
            said.append(f'{c.upper()} {d[0] * 100:+.1f} across, {d[2] * 100:+.1f} along ({top}, {len(clips)} '
                        f'clip{"s" if len(clips) != 1 else ""})')
        if said:
            self.log('> suspension the state machine animates, spindles to the source car\'s wheels (cm): ' +
                     '; '.join(said))
        return out

    def fh6_gauges(self):
        """How FH6's own gauge clips turn its needles (fh6_mojo.gauge_turns()): {lower-case bone name:
        fh6_mojo.GaugeTurn}; {} where they can't be read (the needles keep the base car's clips' timing)."""
        import car_bones
        import fh6_mojo
        try:
            _, _, bones = car_bones.modelbin_bones(self.zip.read(car_bones.modelbin_skeleton_entry(self.zip, self.base)))
            return fh6_mojo.gauge_turns(self.fh6, [b[0] for b in bones])
        except (ValueError, KeyError, IndexError, StopIteration, struct.error, OSError, NotImplementedError) as e:
            self.log(f'    moving parts: FH6\'s gauge clips unread ({type(e).__name__}: {e}): the needles keep the base '
                     'car\'s timing')
            return {}

    def fh6_motions(self):
        """How FH6's own clips (its Mojo clips, fh6_mojo.part_motions()) move its parts: {lower-case bone name:
        fh6_mojo.Motion}, bone names from both skeletons, clip names the base car's (FH6 keys its clips by FH2's
        names). {} where they can't be read: the base car's turns stay."""
        import car_bones
        import fh6_mojo
        try:
            _, _, bones = car_bones.modelbin_bones(self.zip.read(car_bones.modelbin_skeleton_entry(self.zip, self.base)))
            clips = [n.replace('\\', '/').split('/')[-1][:-4] for n in self.zip.namelist()
                     if n.replace('\\', '/').lower().startswith('animations/') and n.lower().endswith('.gr2')]
            motions, notes = fh6_mojo.part_motions(self.fh6, [b[0] for b in bones], clips)
        except (ValueError, KeyError, IndexError, StopIteration, struct.error, OSError, NotImplementedError) as e:
            self.log(f'    moving parts: FH6\'s clips unread ({type(e).__name__}: {e}): the base car\'s turns stay')
            return {}
        for n in notes:
            self.log(f'    moving parts: {n}')
        return motions

    def wheel_bones_move(self):
        """The car's steering wheel bones moved by driver_shift() (a car_bones.Move of boneSteeringWheel, the ones
        below it with it; of boneSteeringWheelSpindle where skeleton.modelbin has only that, on root, as the RX-7's,
        Sport Quattro's, S15's and 2015 GT's have: their skeleton.gr2 has the chain, the spindle where the modelbin
        has it), or None. The driver clips pose them: the game binds the clips to the car's skeleton by bone
        name, and every stock car's clips put boneSteeringWheel exactly where its skeleton has it. driver() moves the
        clips' wheel with the body, so FH6's wheel, made at FH6's place on the base car's bones, was drawn that far
        off it, the hands where the wheel should have been (the Ami's 17 cm up, right and back). With the bones'
        rest place moved as far and the meshes on them moved back (car_bones.apply()), the wheel is drawn where FH6
        has it with a driver and without one, and turns about its own hub."""
        import car_bones
        d = self.driver_shift()
        if not d.any():
            return None
        _, _, bones = car_bones.modelbin_bones(self.zip.read(car_bones.modelbin_skeleton_entry(self.zip, self.base)))
        names = [b[0] for b in bones]
        bone = next((n for n in ('boneSteeringWheel', 'boneSteeringWheelSpindle') if n in names), None)
        if bone is None:
            self.log(f'    {self.base}\'s skeleton has no steering wheel bone: its steering wheel stays where the clips put it')
            return None
        old = car_bones.row_globals(bones)[names.index(bone)][3, :3].copy()
        return car_bones.Move(bone, old, old + d, None, 0.0, [], True)

    def driver(self):
        """The driver where FH6 seats one: the base car's driver clips (scene\\Drivers\\default\\*.gr2, Oodle1), whose
        Hips track places the body in the car, with it and the steering wheel (root_boneSteeringWheel) moved by
        driver_shift() (exact: a constant added to their position curves), written uncompressed (granny). The hands
        move with the body to FH6's wheel; the clips' wheel moves the car's steering wheel bones, which
        wheel_bones_move() moves as far (in pivots()). Returns what failed."""
        from granny import cliptools, gr2, gr2write
        import numpy as np
        d = self.driver_shift()
        grip = getattr(self, '_grip_depth', None)
        grip = np.zeros(3) if grip is None else grip
        if not d.any() and not grip.any() and not getattr(self, '_grip_close', None):
            self.log('> driver: FH6\'s steering wheel is where the base car\'s is (within 1 cm), or wasn\'t converted: '
                     'the base car\'s driver clips stay')
            return []
        clips = [n for n in self.zip.namelist() if '/drivers/' in norm(n).lower() and n.lower().endswith('.gr2')]
        failed, done, moved = [], 0, {}
        for n in clips:
            try:
                f = gr2.GR2(self.zip.read(n))
                root = f.root()
                k = cliptools.translate_track(f, root, 'Hips', tuple(float(x) for x in d + grip))
                cliptools.translate_track(f, root, 'root_boneSteeringWheel', tuple(float(x) for x in d))
                data = gr2write.write(f, root)
            except (ValueError, KeyError, IndexError, struct.error) as e:
                failed.append(f'driver clip {stem(n)} ({type(e).__name__}: {e})')
                continue
            if not k:
                failed.append(f'driver clip {stem(n)} (no Hips track)')
                continue
            moved[n] = data
        grip_note = self.grip_fingers(moved)
        for n, data in moved.items():
            dst = os.path.join(self.out, *norm(n).split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
            done += 1
        self.log(f'> driver: moved to FH6\'s steering wheel, {(d * 100).round(1)} cm' +
                 (f', and {(grip * 100).round(1)} cm more to its rim where the hands hold it' if grip.any() else '') +
                 f', in {done} of {len(clips)} clips (the hands hold FH6\'s wheel where FH6 has it)')
        if grip_note:
            self.log(grip_note)
        return failed

    def grip_fingers(self, clips):
        """Each finger closed on FH6's rim until it is as near it as the base car's is to its own (grip_fit()'s
        self._grip_close; FH6's rims are often thinner: the Panda's 2.4 cm, the Metro 6R4's 3.7, its hands shaped for
        that held the air, 2026-12-11), in every driver clip ({entry: bytes}, changed in place) where the hand is on
        the wheel (driver_grip). A line for the log, or ''."""
        import car_bones
        import driver_grip
        close = dict(getattr(self, '_grip_close', None) or {})
        rim = getattr(self, '_grip_rim', None)
        idle = next((n for n in clips if norm(n).lower().endswith('drivers/default/idle.gr2')), None)
        bones = driver_grip.skeleton(self.mount)
        if not close or rim is None or idle is None or bones is None:
            return ''
        borrowed = car_bones.borrowed_float_curve(self.zip)
        if borrowed is None:
            return '    grip: no float curve in the base car\'s clips to write finger keys in; the fingers stay'
        try:
            turns, gaps, axes = driver_grip.fit(bones, clips[idle], rim, close)
            if not turns:
                return '    grip: the fingers already as near FH6\'s rim as the base car\'s are to its own: left as they are'
            for n in list(clips):
                clips[n] = driver_grip.regrip(clips[n], bones, turns, axes, rim, borrowed)[0]
        except (ValueError, KeyError, IndexError, struct.error) as e:
            return f'    grip: the fingers stay ({type(e).__name__}: {e})'
        return ('    grip: fingers closed on FH6\'s rim to the base car\'s grip (distance off it, cm, before -> after, '
                'the base car\'s): ' + '; '.join(f'{side[0]}{f[0]} +{turns[(side, f)]:.0f} deg {b * 100:.1f} -> '
                                                 f'{a * 100:.1f} ({t * 100:.1f})' for (side, f), (b, a, t) in gaps.items()))

    def ground_ao(self):
        """The car's ground shadow: FH6's Textures/AO/ground_AO.swatchbin, made on the base car's (its format, size and
        header) and scaled so its background is FH2's (255; FH6's are 252-253, the shadows' cores 0-8 in both). The game
        reads it by that path for the car (game+0x138E3E0, CarPresentation11) and lays it over a fixed patch of ground
        about 7 m long, the shadow drawn to scale in it (a Mini's fills 45% of it, a Raptor's 84%; FH6's the same way),
        so the base car's own is its size and wheelbase. Returns what failed."""
        import numpy as np
        from PIL import Image
        import swatchbin
        src = next((f for f in glob.glob(os.path.join(self.fh6, '**', '*.swatchbin'), recursive=True)
                    if os.path.basename(f).lower() == 'ground_ao.swatchbin'), None)
        target = zip_path(self.zip, 'ground_AO.swatchbin')
        if not src or not target:
            self.log('> ground shadow: ' + ('FH6\'s car has none' if not src else f'{self.base} has none') +
                     f'; {self.base}\'s stays' * bool(target))
            return []
        dst = os.path.join(self.out, *norm(target).split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not run(self.log, 'ground shadow: FH6\'s', [os.path.join(HERE, 'swatchbin.py'), 'ao', src, self.mount, self.base,
                                                     target, dst]):
            return ['ground shadow']
        a = np.asarray(swatchbin.decode_ao(open(dst, 'rb').read()).convert('L'), np.float64)
        edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
        bg = float(np.median(edge))
        if 128 < bg < 255:
            a = np.clip(a * 255.0 / bg, 0, 255)
            open(dst, 'wb').write(swatchbin.encode_ao(Image.fromarray(a.round().astype(np.uint8), 'L'), self.zip.read(target)))
            self.log(f'    background {bg:.0f} -> 255 (FH2\'s), scaled')
        return []

    def base_lod_targets(self):
        """{kind: zip entry} of the base car's interior LOD maps (lod_kind()): the files its interior LOD MatI reads,
        the one the plan's base: names (the first MatI of an interior_lod material in its interiorlod models, by
        path). Those in the game's shared library (AUD_R8Plus_13's, HON_NSXR_92's) can't be written: left out. With
        no such MatI, the files named {base}_interior_DIFF_... as before (7 bases have two or three of a kind, so the
        MatI's own are the ones that count). Also a note for the log, or None."""
        import fh6_model as fm
        entries = {norm(n).split('/')[-1].lower(): n for n in self.zip.namelist()}
        for n in sorted((x for x in self.zip.namelist() if folder(x) == 'interiorlod' and x.lower().endswith('.modelbin')),
                        key=norm):  # the plan's order (its lod2)
            for b in fm.read_bundle(self.zip.read(n))[1]:
                if b['tag'] != 'MatI' or 'interior_lod' not in (fm.material_path(b) or '').lower():
                    continue
                out, shared = {}, []
                for t in texture_paths(b['data']):
                    k = lod_kind(t)
                    if not k or k in out:
                        continue
                    if '/media/cars/_library/' in t or t.split('/')[-1] not in entries:
                        shared.append(k)
                        continue
                    out[k] = entries[t.split('/')[-1]]
                name = (fm.meta(b, 'Name') or b'').decode('latin-1')
                note = f'    LOD maps: {self.base}\'s {name} reads {", ".join(sorted(out)) or "none of its own"}' + \
                    (f'; its {", ".join(sorted(shared))} in the game\'s shared library, left as they are' if shared else '')
                return out, note
        out = {}
        for k, dst in (('DIFF', 'interior_DIFF'), ('LITE', 'interior_LITE'), ('GLOS', 'interior_GLOS')):
            prefix = f'{self.base}_{dst}_'.lower()
            hit = next((n for n in self.zip.namelist() if norm(n).split('/')[-1].lower().startswith(prefix)), None)
            if hit:
                out[k] = hit
        return out, f'    LOD maps: {self.base} has no interior LOD MatI; its maps by name: {", ".join(sorted(out)) or "none"}'

    def fh6_lod_maps(self):
        """{kind: (file name, its bytes)} of the FH6 car's interior LOD maps: the textures its converted models'
        interior LOD MatIs read, the most read of each kind, from its own files, another car's zip or FH6's library
        (the path says which: 601 of 691 cars read their own, 3 another car's, 55 the library's z_<car>_alt_001
        folders); where the file isn't shipped (ALF_4C_14's and AST_DB5Vantage_64's BaseColorAlpha and Emissive), its
        own Textures folder's interior LOD maps by name. The old rule, files named *_interiorLOD_DIFF_*, found them on
        167 cars."""
        import collections
        import fh6_model as fm
        own = {}
        for root, _, names in self.fh6_textures():
            for n in names:
                own.setdefault(n.lower(), os.path.join(root, n))
        reads = collections.Counter()
        for _, srcs, _ in self.p['parts']:
            for s in srcs:
                p = os.path.join(self.fh6, *(s + '.modelbin').split('/'))
                if not os.path.isfile(p):
                    continue
                data = open(p, 'rb').read()
                if b'interiorlod' not in data.lower() and b'interior_lod' not in data.lower():
                    continue
                for b in fm.read_bundle(data)[1]:
                    if b['tag'] == 'MatI' and lod_material(fm.material_path(b)):
                        for t in texture_paths(b['data']):
                            if lod_kind(t) in ('DIFF', 'LITE'):
                                reads[t] += 1
        if not reads:
            return {}  # no converted model has an interior LOD MatI: none reads the base's maps (base:), so they stay
        content = os.path.join(self.cfg['fh6'], 'media', 'cars')
        me = self.p['fh6'].lower()

        def fetch(t):
            name = t.split('/')[-1]
            car = t.split('/media/cars/')[1].split('/')[0] if '/media/cars/' in t else me
            if car == me:
                return open(own[name], 'rb').read() if name in own else None
            zp = os.path.join(content, '_library', 'Textures.zip') if car == '_library' else \
                next(iter(glob.glob(os.path.join(content, car + '.zip'))), None)
            if not zp or not os.path.isfile(zp):
                return None
            with zipfile.ZipFile(zp) as z:
                e = next((x for x in z.namelist() if norm(x).split('/')[-1].lower() == name), None)
                if e:
                    return z.read(e)
            # a Forza Motorsport car's is in that game's own library (fm_library_pictures(): 32 cars have no other)
            return fh6_library_texture(self.cfg, name) if car == '_library' else None
        out = {}
        for t, _ in reads.most_common():
            k = lod_kind(t)
            if k not in out and (data := fetch(t)) is not None:
                out[k] = (t.split('/')[-1], data)
        for k in ('DIFF', 'LITE'):
            if k in out:
                continue
            # by name in its own files: interiorLOD (or interLOD) first, then interior
            names = [n for n in own if lod_kind(n) == k and n.endswith('.swatchbin') and '/lod/' in norm(own[n]).lower()]
            pick = sorted(names, key=lambda n: (not any(x in n for x in ('interiorlod', 'interlod')), 'interior' not in n, n))
            if pick:
                out[k] = (pick[0], open(own[pick[0]], 'rb').read())
        return out

    def lod_maps(self):
        """The base car's interior LOD maps (base_lod_targets()) made the FH6 car's (fh6_lod_maps()): DIFF and LITE
        scaled to the base's maps, alpha 255, in their own formats; GLOS all 0 (the 2015 GT's is 97% 0)."""
        import swatchbin
        failed = []
        targets, note = self.base_lod_targets()
        found = self.fh6_lod_maps()
        self.log(note + (f'; FH6\'s: {", ".join(f"{k} {n}" for k, (n, _) in sorted(found.items()))}' if found else
                         '; FH6\'s: none'))
        for k in ('DIFF', 'LITE', 'GLOS'):
            target = targets.get(k)
            if not target:
                continue
            if k != 'GLOS' and k not in found:
                self.log(f'> LOD map {k}: the FH6 car has none, so {self.base}\'s stays')
                continue
            self.log(f'> LOD map {found[k][0] if k != "GLOS" else "(all 0)"} as {target}')
            path = os.path.join(self.out, target)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            try:
                if k != 'GLOS':
                    image = swatchbin.decode_fh6_bc7(found[k][1])
                    image.putalpha(255)
                    data = swatchbin.encode_bc7_map(image, self.zip.read(target))
                else:
                    data = swatchbin.flat_bc4_map(self.zip.read(target), 0)
            except ValueError as e:
                failed.append(f'LOD map {k} -> {target} ({e})')
                continue
            open(path, 'wb').write(data)
        return failed

    def fh6_carbin_raw(self):
        """FH6's carbin as carbin.read() reads it (its paint values FH6's group name hashes), or None."""
        import carbin
        f = glob.glob(os.path.join(self.fh6, '*.carbin'))
        try:
            return read_carbin6(open(f[0], 'rb').read()) if f else None
        except (OSError, ValueError, KeyError, IndexError, struct.error):
            return None

    def more_colours(self, data, rep):
        """A mod car's factory colours (its ManufacturerColors.bin's bytes) with more to choose from. A mod often has
        one colour of its own (an M4 GT3's was a yellow, and FH2 has no paint shop carbon to repaint it as FH6's
        players do): with fewer than four, FH6's colours of the car it replaces follow its own, and with --carbon yes
        a bare carbon fibre one comes second. Each is the mod's first colour with another paint on its body's zones,
        so its stripes and the rest stay the mod's and the zones are the same ones. A game car's, or a file that
        doesn't read: as it is."""
        import copy
        import fh6_colours as fcol
        if not self.cfg.get('source'):
            return data
        try:
            own = fcol.read_colors(data)['groups']
            body = next(e for e in own[0]['entries'] if 'Body' in e['sel'])
        except (ValueError, KeyError, IndexError, TypeError, StopIteration, struct.error):
            return data

        def like(path, col, swatches):
            g = copy.deepcopy(own[0])
            for e in g['entries']:
                if 'Body' in e['sel'] or (not e['sel'] and tuple(e['col']) == tuple(body['col'])):
                    e['col'] = tuple(col)
                    if 'Body' in e['sel']:
                        e['path'] = path
            g['swatches'] = [list(x) for x in swatches]
            return g
        more = []
        if self.cfg.get('carbon'):
            more.append(like(CARBON_PAINT6, (0.03, 0.03, 0.03), [[(0.03, 0.03, 0.03)], [], []]))
            rep.append('bare carbon fibre added as a colour (--carbon)')
        game = os.path.join(self.cfg['fh6'], 'media', 'cars', self.p['fh6'] + '.zip')
        if len(own) < 4 and os.path.isfile(game):
            try:
                with zipfile.ZipFile(game) as z:
                    theirs = fcol.read_colors(z.read(zip_path(z, 'ManufacturerColors.bin')))['groups']
            except (OSError, ValueError, KeyError, TypeError, struct.error, zipfile.BadZipFile):
                theirs = []
            have = {norm(e['path']).lower() for g in own for e in g['entries']}
            added = 0
            for g in theirs:
                e = next((e for e in g['entries'] if isinstance(e['sel'], list) and 'Body' in e['sel']), None)
                if e and norm(e['path']).lower() not in have:
                    more.append(like(e['path'], e['col'], g['swatches'] or [[tuple(e['col'])], [], []]))
                    added += 1
            if added:
                rep.append(f"{added} of FH6's {self.p['fh6']}'s colours added after the mod's own {len(own)}")
        if not more:
            return data
        return fcol.write_fh6_colors(own[:1] + more[:1 if self.cfg.get('carbon') else 0] + own[1:]
                                     + more[1 if self.cfg.get('carbon') else 0:])

    def colour_names(self):
        """FH6's factory colours' paint group names, or () (no ManufacturerColors.bin, or not FH6's)."""
        import fh6_colours as col
        src = os.path.join(self.fh6, 'ManufacturerColors.bin')
        try:
            groups = col.read_colors(open(src, 'rb').read())['groups'] if os.path.isfile(src) else []
        except (OSError, ValueError, KeyError, struct.error):
            groups = []
        return {n for g in groups for e in g['entries'] if isinstance(e['sel'], list) for n in e['sel']}

    def zone_bits(self):
        """This car's FH6 paint group -> FH2 zone bit table (zone_bits()), cached."""
        if not hasattr(self, '_zone_bits'):
            import carbin
            names = {carbin.fnv1a64(k): k for k in set(carbin.PAINT_ZONES) | set(STRIPE_GROUPS)}
            R = self.fh6_carbin_raw()
            used = {names[v] for _, _, m in (carbin.all_models(R) if R else ()) for _, v in m.get('paint', [])
                    if v in names}
            self._zone_bits = zone_bits(used, self.colour_names())
        return self._zone_bits

    def colour_zones(self):
        """The paint zone bits the pack's factory colours paint, OR'd together: FH6's ManufacturerColors.bin's with
        the car's table (colours() makes the pack's from it), else the base car's."""
        if not hasattr(self, '_colour_zones'):
            import fh6_colours as col
            z = 0
            try:
                src = next(iter(glob.glob(os.path.join(self.fh6, '**', 'ManufacturerColors.bin'), recursive=True)), None)
                data = open(src, 'rb').read() if src else self.zip.read(zip_path(self.zip, 'ManufacturerColors.bin'))
                for g in col.read_colors(data)['groups']:
                    for e in g['entries']:
                        z |= (col.zone_mask(e['sel'], zones=self.zone_bits()) if isinstance(e['sel'], list)
                              else int(e['sel']))
            except (OSError, ValueError, KeyError, TypeError, struct.error):
                pass
            self._colour_zones = z
        return self._colour_zones

    def extra_paints(self):
        """{FH6 model (scene/..., lower case): {MatI name (lower case): FH2 zone}}: FH6's MatIs in a zone beyond the
        main colour's (stripes, a second or third colour: the GTD's stripes, mirrors and wing, the Ami's bumpers, the
        WTAC's carbon panels), by the car's table (zone_bits()), that the pack's factory colours paint
        (colour_zones()). Any material: the colour's entry replaces it (FH2's BMW M6's second colour is carbon
        fibre)."""
        if not hasattr(self, '_extra_paints'):
            import carbin
            names = {carbin.fnv1a64(k): k for k in self.zone_bits()}
            out, covered, bits = {}, self.colour_zones(), self.zone_bits()
            R = self.fh6_carbin_raw()
            for _, _, m in (carbin.all_models(R) if R else ()):
                for name, v in m.get('paint', []):
                    z = bits.get(names.get(v), 0)
                    if z not in MAIN_ZONES and z & covered:
                        out.setdefault(own_key(m['path']), {})[name.lower()] = z
            self._extra_paints = out
        return self._extra_paints

    def keep_paint_args(self, srcs):
        """fh6_model's --keep-paint options for FH6 models srcs: their car paint in a second or third colour, kept a
        MatI of its own (merged into the main car paint, it took the main colour)."""
        names = sorted({n for s in srcs for n in self.extra_paints().get(norm(s).lower(), {})})
        return [x for n in names for x in ('--keep-paint', n)]

    def paint_lists(self):
        """The carbin's lists (a model's MatI names and paint zones, by place: the game paints a model's MatIs by their
        place in its list) for every model made of FH6's: the model's own MatIs in order, each with the zone FH6's
        carbin gives a MatI of that name in the models it is made of (as own_carbin() and kit_carbin() give theirs),
        and for car paint in a second or third colour or a stripe set (extra_paints(), kept apart by fh6_model) that
        zone by the car's table. The one car paint MatI (fh6_model puts it at the base part's car paint's place, under
        its name) without a zone of its name keeps the base list's zone at its place, or else takes the model's most
        used body zone.
        The base car's list is for the base car's MatIs. A made model has others, in another order, so a zone kept by
        place painted whatever sat there: the Trans Am '77's wing side marker lens and its bumper chrome sat where the
        base car's lists have stripe paint, and the game drew them with the stripe zone's paint, whose pictures are the
        green stand-in sheet. Second and third colours no factory colour paints are as own_carbin() has them. A model
        FH6's carbin has no list for keeps the base list's zones, by name.
        Over the carbin in the model folder (plain_parts()'s, kit_carbin()'s) or the base car's. Returns what
        failed."""
        import carbin
        body = (1, 4, 8, 16)  # the main colour's zones: body, hood, mirrors, wing
        extra = self.extra_paints()
        if not hasattr(self, '_fh6_paint'):
            self._fh6_paint = {own_key(m['path']): m.get('paint', []) for _, _, m in carbin.all_models(self.fh6_carbin())}
        want = {}
        for part, srcs, _ in self.p['parts']:
            w = want.setdefault(norm(part).lower(), {'zones': {}, 'extra': {}, 'used': [], 'known': False})
            for s in srcs:
                lst = self._fh6_paint.get(norm(s).lower())
                w['known'] = w['known'] or lst is not None
                for n, v in lst or []:
                    if not w['zones'].get(n.lower()):
                        w['zones'][n.lower()] = v
                    if v in body:
                        w['used'].append(v)
                w['extra'].update(extra.get(norm(s).lower(), {}))
        as_main = {z: SECOND_COLOUR[z] for z in self.unpainted_zones()}
        bname = zip_path(self.zip, self.base + '.carbin')
        out = os.path.join(self.out, *norm(bname).split('/'))
        S = carbin.read(open(out, 'rb').read() if os.path.isfile(out) else self.zip.read(bname))
        done, mended, seen = {}, {}, {}
        for _, _, m in carbin.all_models(S):
            key = own_key(m['path'])
            w = want.get(key)
            f = os.path.join(self.out, *(key + '.modelbin').split('/'))
            if not w or not os.path.isfile(f):
                continue
            if key in seen:  # the same model at another upgrade: the same list
                m['paint'] = list(seen[key])
                continue
            old, new = list(m.get('paint', [])), []
            zones = dict(w['zones'])
            if not w['known']:
                for n, v in old:
                    if not zones.get(n.lower()):
                        zones[n.lower()] = v
            zones.update(w['extra'])  # stripes and second colours by the car's table
            used = w['used'] if w['known'] else [v for _, v in old if v in body]
            most = max(sorted(set(used)), key=used.count) if used else 0
            for i, (name, mat, _) in enumerate(x for x in matis(open(f, 'rb').read()) if x[0] != 'ErrorShader'):
                paint = (mat or '').endswith('/carpaint.materialbin')
                was = old[i][1] if i < len(old) else 0
                z = zones.get(name.lower(), 0)
                if z in as_main and not paint:
                    z = 0  # FH6 draws it unpainted: not a zone FH2's colours have
                if paint and not z:
                    z = was if was in body else most
                z = as_main.get(z, z)
                new.append((name, z))
                if z != was and name.lower() not in w['extra']:
                    mended.setdefault(key, []).append(f'{name} {was} -> {z}')
            for i in range(len(new), len(old)):
                if old[i][1]:
                    mended.setdefault(key, []).append(f'place {i} past its last MatI {old[i][1]} -> none')
            m['paint'] = seen[key] = new
            if w['extra']:
                done[key] = sorted({(n, z) for n, z in new if z not in MAIN_ZONES})
        if not seen:
            return []
        data = carbin.write(S)
        if carbin.write(carbin.read(data)) != data:
            return ['carbin (paint lists: doesn\'t read back)']
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        open(out, 'wb').write(data)
        self.log(f'> paint lists: each made model\'s MatIs by name ({len(seen)} models)')
        for key, got in sorted(done.items()):
            self.log(f'    {key.split("/")[-1]}: ' + (', '.join(f'{n} zone {z}' for n, z in got) or
                                                   'none kept apart (not car paint here)'))
        for key, got in sorted(mended.items()):
            self.log(f'    {key.split("/")[-1]}: no longer the zone at its place in the base car\'s list: ' + ', '.join(got))
        return []

    def wheel_places(self):
        """The base car's corner models (its library's wheels, discs, drums, calipers, arms, made of FH6's where the
        plan says) moved along and across the car to the source car's wheels (wheel_shift()), over the carbin in the
        model folder (paint_lists()', draw_groups()') or the base car's. Returns what failed. (FH6's own carbin:
        own_carbin() does this.)"""
        import carbin
        S6 = self.fh6_carbin_raw()
        if S6 is None:
            return []
        bname = zip_path(self.zip, self.base + '.carbin')
        out = os.path.join(self.out, *norm(bname).split('/'))
        S = carbin.read(open(out, 'rb').read() if os.path.isfile(out) else self.zip.read(bname))
        shift = wheel_shift(carbin.to_fh2(S6), carbin.read(self.zip.read(bname)))
        if not any(abs(v) >= 0.005 for d in shift.values() for v in d):
            return []
        moved = collections.Counter()
        for _, t, m in carbin.all_models(S):
            d = shift.get(corner_of(m['matrix'][12:15]))
            if d and (t == 43 or zone(own_key(m['path'])) == 'library'):
                m['matrix'] = list(m['matrix'])
                m['matrix'][12] += d[0]
                m['matrix'][14] += d[2]
                moved[corner_of(m['matrix'][12:15])] += 1
        data = carbin.write(S)
        if carbin.write(carbin.read(data)) != data:
            return ['carbin (wheel places: doesn\'t read back)']
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        open(out, 'wb').write(data)
        self.log('> wheel places: the base car\'s corner models moved to the source car\'s wheels (across, along): ' +
                 ', '.join(f'{c.upper()} {d[0] * 100:+.1f} {d[2] * 100:+.1f} cm ({moved[c]} models)'
                           for c, d in sorted(shift.items())))
        return []

    def draw_groups(self):
        """The carbin's draw groups (1 exterior, 2 cockpit, 4 shadow, 8 hood, 16 windshield reflection; FH6 adds 32,
        which no FH2 model has) for the base car's models made of FH6's: their FH6 sources' (together), not the base
        car's. The hood and dashboard cameras draw only the hood group, and the base car's is its own parts': the
        WTAC kept the S15's (hood, liner, fenders) and its vented carbon hood was drawn over the road, FH6's
        (engine bay, front bumper, wide fenders) not drawn. Over the carbin in the model folder (plain_parts()'s,
        kit_carbin()'s, paint_lists()') or the base car's. Returns what failed. (FH6's own carbin keeps its own.)"""
        import carbin
        S6 = self.fh6_carbin_raw()
        if S6 is None:
            return []
        g6 = {}
        for _, _, m in carbin.all_models(S6):
            k = own_key(m['path'])
            g6[k] = g6.get(k, 0) | m['draw_groups']
        want = {}
        for part, srcs, _ in self.p['parts']:
            got = [g6[norm(x).lower()] for x in srcs if norm(x).lower() in g6]
            if got:
                v = 0
                for x in got:
                    v |= x
                want[norm(part).lower()] = v & 0x1F
        if not want:
            return []
        bname = zip_path(self.zip, self.base + '.carbin')
        out = os.path.join(self.out, *norm(bname).split('/'))
        S = carbin.read(open(out, 'rb').read() if os.path.isfile(out) else self.zip.read(bname))
        done = {}
        for _, _, m in carbin.all_models(S):
            key = own_key(m['path'])
            if key not in want or not os.path.isfile(os.path.join(self.out, *(key + '.modelbin').split('/'))):
                continue
            new = (m['draw_groups'] & ~0x1F) | want[key]
            if new != m['draw_groups']:
                done[key] = (m['draw_groups'], new)
                m['draw_groups'] = new
        if not done:
            return []
        data = carbin.write(S)
        if carbin.write(carbin.read(data)) != data:
            return ['carbin (draw groups: doesn\'t read back)']
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        open(out, 'wb').write(data)

        def named(v):
            return '+'.join(n for b, n in ((1, 'exterior'), (2, 'cockpit'), (4, 'shadow'), (8, 'hood'),
                                           (16, 'windshield')) if v & b) or 'none'
        hood_in = sorted(k.split('/')[-1] for k, (a, b) in done.items() if b & 8 and not a & 8)
        hood_out = sorted(k.split('/')[-1] for k, (a, b) in done.items() if a & 8 and not b & 8)
        self.log(f'> draw groups: FH6\'s on {len(done)} models' +
                 (f'; the hood and dashboard cameras now draw {", ".join(hood_in)}' if hood_in else '') +
                 (f'; no longer {", ".join(hood_out)}' if hood_out else ''))
        for key, (a, b) in sorted(done.items()):
            self.log(f'    {key.split("/")[-1]}: {named(a)} -> {named(b)}')
        return []

    def plain_parts(self):
        """The base car's carbin with its upgradable parts FH6 has no upgrades for (plan()'s stock_only) made plain
        parts, as FH2's own cars with only a stock row have them (fh6specs.stock_only()): each holds the models FH6
        draws, the stock upgrade's and those of other levels the plan made FH6's (the WTAC's roll cage, the base
        car's level 3 one); the base car's own kits are left out (the database has no rows for them now). Written
        over the base car's carbin in the model folder. Returns what failed. (With the FH6 car's own carbin,
        own_carbin() does this.)"""
        import carbin
        types = set(self.p.get('stock_only') or [])
        if not types or self.own_cb:
            return []
        bname = zip_path(self.zip, self.base + '.carbin')
        S = carbin.read(self.zip.read(bname))
        made = {norm(b).lower() for b, _, _ in self.p['parts']}
        parts, upgradable = list(S['parts']), []
        for u in S['upgradable']:
            stock = [g for g in u['upgrades'] if g['stock']]
            if u['type'] not in types or len(stock) != 1:
                upgradable.append(u)
                continue
            sid, models, keys, from_ids = stock[0]['id'], [], set(), {stock[0]['id']}
            for ids, m in u['shared']:
                k = own_key(m['path'])
                if sid in ids or k in made:
                    from_ids.update(ids)
                    if k not in keys:
                        models.append(m)
                        keys.add(k)
            left = sorted({own_key(m['path']).split('/')[-1] for _, m in u['shared'] if own_key(m['path']) not in keys})
            # its box: those of the upgrades its models are drawn at, an empty one (min above max: the S15's stock
            # chassis stiffness, which draws nothing) left out; FH2's own plain roll cage parts have the cage's
            boxes = [g['bounds'] for g in u['upgrades'] if g['id'] in from_ids and g['bounds']
                     and all(g['bounds'][i] <= g['bounds'][i + 4] for i in range(3))]
            box = ([min(b[i] for b in boxes) for i in range(3)] + [0.0] + [max(b[i + 4] for b in boxes) for i in range(3)]
                   + [0.0]) if boxes else list(stock[0]['bounds'] or [0.0] * 8)
            part = next((p for p in parts if p['type'] == u['type']), None)
            if part is None:
                part = {'type8': u['type'], 'ver': 2, 'type': u['type'], 'models': [], 'bounds': box}
                at = next((i for i, p in enumerate(parts) if p['type'] > u['type']), len(parts))
                parts.insert(at, part)
            part['models'] += [m for m in models if own_key(m['path']) not in {own_key(x['path']) for x in part['models']}]
            self.log(f'    carbin: {UPGRADE_NAME.get(u["type"], u["type"])}: a plain part of '
                     f'{", ".join(k.split("/")[-1] for k in sorted(keys))}; the base car\'s '
                     f'{len(u["upgrades"]) - 1} upgrade(s) left out' + (f' ({", ".join(left)})' if left else ''))
        S = dict(S, parts=parts, upgradable=upgradable)
        data = carbin.write(S)
        if carbin.write(carbin.read(data)) != data:
            return ['carbin (plain parts: doesn\'t read back)']
        out = os.path.join(self.out, *norm(bname).split('/'))
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        open(out, 'wb').write(data)
        return []

    def chassis_ladder(self):
        """The pack car's chassis stiffness rows once its SQL has run, as fh6specs.upgrades_sql() makes them:
        [(level, n, stock)], each row's Id the car's Id x 1000 + n. The base car's rows are the pack's, their n kept;
        FH6's upgrades go in at their levels (the table is 'in_place': the base car's row at that level keeps its Id,
        else a new one, stock + 500 + k for the k-th of FH6's levels kept), and the base car's other upgrades go.
        fh2_contract's pack check finds a carbin Id with no row, should the two ever differ."""
        import fh6specs
        t = 'List_UpgradeCarBodyChassisStiffness'
        db = fh2_db(self.cfg)
        bid = db.execute('SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (self.base,)).fetchone()[0]
        rows = db.execute(f'SELECT Id, Level, IsStock FROM [{t}] WHERE CarbodyId = ? ORDER BY Id', (bid * 1000,)).fetchall()
        stock = next((r for r in rows if r[2]), None)
        if stock is None:
            return []
        got = fh6specs._fh6_rows(fh6_db(self.cfg), t, self.p['fh6_id'])
        if not got or not got[1]:
            return [(lv, i % 1000, bool(s)) for i, lv, s in rows]
        stock6, ups6 = got
        stock_lv = stock[1]
        if stock6 is not None and db.execute(f'SELECT 1 FROM [{t}] WHERE IsStock = 1 AND Level = ? LIMIT 1',
                                             (stock6['Level'],)).fetchone():
            stock_lv = stock6['Level']  # the stock part at FH6's level, as upgrades_sql() puts it
        used = {r[0] for r in db.execute(f'SELECT DISTINCT Level FROM [{t}] WHERE IsStock = 0')}
        at = {}
        for i, lv, s in rows:
            if not s and i % 1000 < 500:
                at.setdefault(lv, i % 1000)
        out, taken, k = [(stock_lv, stock[0] % 1000, True)], {stock_lv}, 0
        for r6 in ups6:
            lv = r6['Level']
            if lv not in used or lv in taken:
                continue
            taken.add(lv)
            k += 1
            out.append((lv, at.get(lv, stock[0] % 1000 + 500 + k), False))
        return out

    @staticmethod
    def ladder_upgrades(ladder, car, body, bounds_at):
        """A chassis stiffness upgradable part's upgrades for chassis_ladder()'s rows, in level order: `bounds_at(level,
        stock)` gives each one's box (None: an empty one, as FH2's stock chassis upgrades draw nothing)."""
        empty = [3.4028234663852886e+38] * 3 + [0.0] + [-3.4028234663852886e+38] * 3 + [0.0]
        return [{'ver': 3, 'level': lv, 'stock': int(st), 'id': car * 1000 + n, 'body': body, 'parent_stock': 1,
                 'models': [], 'bounds': list(bounds_at(lv, st) or empty)} for lv, n, st in sorted(ladder)]

    def own_chassis(self, uf, entry, car, ub=None):
        """own_carbin()'s chassis stiffness part (the roll cage's), or None where the car has no chassis rows: FH6's
        models at FH6's levels, on the rows the pack car will have (chassis_ladder()), FH6's stock upgrade on the
        stock row and the rest level by level, each row listed. Paired in order with the base car's upgrades, FH6's
        level 1 went on the Escort Cosworth's level 3 (its only one) and FH6's race cage, at its level 3, was left
        out; a base car with no chassis stiffness part (the Metro 6R4) drew FH6's stock models only."""
        ladder = self.chassis_ladder()
        if not ladder:
            return None
        sid = next(car * 1000 + n for lv, n, st in ladder if st)
        by_lv = {lv: car * 1000 + n for lv, n, st in ladder if not st}
        to = {}
        for g in uf['upgrades']:
            if g['stock'] and g.get('parent_stock'):
                to[g['id']] = sid
            elif not g['stock'] and g['level'] in by_lv:
                to[g['id']] = by_lv[g['level']]
        shared = []
        for ids, m in uf['shared']:
            new = sorted({to[i] for i in ids if i in to})
            n = entry(m) if new else None
            if n:
                shared.append((new, n))
        boxes = {to[g['id']]: g['bounds'] for g in uf['upgrades'] if g['id'] in to and g['bounds']}
        body = next((g['body'] for g in (ub['upgrades'] if ub else []) if g['body'] not in (-1, 0xFFFFFFFF)), car * 1000)
        ups = self.ladder_upgrades(ladder, car, body, lambda lv, st: boxes.get(sid if st else by_lv.get(lv)))
        left = sorted(str(g['level']) for g in uf['upgrades'] if g['id'] not in to and g.get('parent_stock'))
        self.log(f'    carbin: chassis stiffness (roll cage): FH6\'s upgrades by level, '
                 f'{", ".join(f"{a}->{b}" for a, b in sorted(to.items()))}; the part lists levels '
                 f'{", ".join(f"{lv} ({car * 1000 + n})" for lv, n, _ in sorted(ladder))}'
                 + (f'; FH6\'s level(s) {", ".join(left)} left out (the car won\'t have them)' if left else ''))
        return {'ver': ub['ver'] if ub else 3, 'type': 41, 'upgrades': ups, 'shared': shared}

    def cage_levels(self):
        """The roll cage at the chassis stiffness levels FH6 draws it at, not where the base car draws its own. 20 of
        FH2's cars draw their cage at every level (in a plain part: the Metro 6R4, the Fast & Furious cars, the rally
        and off-road ones) or at their stock upgrade, so an FH6 cage made in its place showed on the stock car (the
        testers' Panda, on the Metro). Where FH6 draws its cage at upgrades only (its race chassis: the Panda's, the
        Acty's, and the GT-R LM's too), the cage is taken out of where the base car draws it and drawn by a chassis
        stiffness upgradable part listing every row the pack car will have (chassis_ladder()), at FH6's levels; with
        no such level, it's left out. Over the carbin in the model folder or the base car's. Returns what failed.
        (With FH6's own carbin, own_carbin() does this.)"""
        import carbin
        if self.own_cb or 41 in set(self.p.get('stock_only') or []):
            return []
        cages = {norm(b).lower(): {norm(s).lower() for s in srcs} for b, srcs, _ in self.p['parts']
                 if part_key(b)[0][1] == 'rollcage' and not part_key(b)[1]}
        if not cages:
            return []
        src6 = set().union(*cages.values())
        F = self.fh6_carbin()
        if any(own_key(m['path']) in src6 for p in F['parts'] for m in p['models']):
            return []  # FH6 draws it at every level
        levels6 = set()
        for u in F['upgradable']:
            for g in u['upgrades']:
                drawn = {own_key(m['path']) for m in g['models']} | \
                    {own_key(m['path']) for ids, m in u['shared'] if g['id'] in ids}
                if drawn & src6:
                    if u['type'] != 41 or (g['stock'] and g.get('parent_stock')):
                        return []  # on FH6's stock car, or drawn by another part: where the base car draws its own
                    levels6.add(g['level'])
        if not levels6:
            return []
        bname = zip_path(self.zip, self.base + '.carbin')
        out = os.path.join(self.out, *norm(bname).split('/'))
        old = open(out, 'rb').read() if os.path.isfile(out) else self.zip.read(bname)
        S = carbin.read(old)
        found, where, plain_box = [], [], None
        for p in S['parts']:
            keep = []
            for m in p['models']:
                (found if own_key(m['path']) in cages else keep).append(m)
            if len(keep) != len(p['models']):
                where.append('every level (a plain part)')
                plain_box = plain_box or p['bounds']
            p['models'] = keep
        u41 = next((u for u in S['upgradable'] if u['type'] == 41), None)
        if any(own_key(m['path']) in cages for u in S['upgradable'] if u is not u41 for _, m in u['shared']):
            return []  # another upgradable part draws it: left as it is
        ladder = self.chassis_ladder()
        if not ladder:
            self.log('    carbin: roll cage: the base car has no chassis stiffness rows, so its cage stays where it is')
            return []
        car = S['car']
        level_of = {g['id']: g['level'] for g in (u41['upgrades'] if u41 else [])}
        want = {lv for lv, _, st in ladder if not st and lv in levels6} or \
            {lv for lv, _, st in ladder if not st and lv >= min(levels6)}
        shared = []
        for ids, m in (u41['shared'] if u41 else []):
            if own_key(m['path']) in cages:
                found.append(m)
                where.append('levels ' + ', '.join(str(level_of.get(i, '?')) for i in sorted(ids)))
                continue
            lvs = {level_of.get(i) for i in ids}  # the base car's other models stay at their levels
            new = sorted(car * 1000 + n for lv, n, _ in ladder if lv in lvs)
            if new:
                shared.append((new, m))
        if not found:
            return []
        ids = sorted(car * 1000 + n for lv, n, st in ladder if lv in want and not st)
        if 'every level (a plain part)' not in where and \
                {i for ids_, m in u41['shared'] if own_key(m['path']) in cages for i in ids_} == set(ids):
            return []  # drawn at those rows already (FH2's road cars: at level 3)
        boxes = {g['level']: g['bounds'] for g in (u41['upgrades'] if u41 else []) if g['bounds']
                 and all(g['bounds'][i] <= g['bounds'][i + 4] for i in range(3))}
        cage_box = next((b for lv, b in sorted(boxes.items(), reverse=True)), None) or plain_box
        body = next((g['body'] for g in (u41['upgrades'] if u41 else []) if g['body'] not in (-1, 0xFFFFFFFF)), car * 1000)
        ups = self.ladder_upgrades(ladder, car, body,
                                   lambda lv, st: boxes.get(lv) or (cage_box if lv in want and not st else None))
        names = sorted({own_key(m['path']).split('/')[-1] for m in found})
        if ids:
            seen = set()
            for m in found:
                if own_key(m['path']) not in seen:
                    seen.add(own_key(m['path']))
                    shared.append((ids, m))
        new = {'ver': u41['ver'] if u41 else 3, 'type': 41, 'upgrades': ups, 'shared': shared}
        if u41:
            S['upgradable'] = [new if u is u41 else u for u in S['upgradable']]
        else:
            at = next((i for i, u in enumerate(S['upgradable']) if u['type'] > 41), len(S['upgradable']))
            S['upgradable'].insert(at, new)
        data = carbin.write(S)
        if data == old:
            return []
        if carbin.write(carbin.read(data)) != data:
            return ['carbin (roll cage levels: doesn\'t read back)']
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        open(out, 'wb').write(data)
        self.log(f'> carbin: roll cage ({", ".join(names)}): {self.base} draws it at {"; ".join(sorted(set(where)))}; '
                 + (f'now at chassis stiffness level {", ".join(map(str, sorted(want)))} ({", ".join(map(str, ids))}), '
                    f'as FH6 draws it (levels {", ".join(map(str, sorted(levels6)))})' if ids else
                    f'left out: FH6 draws it at levels {", ".join(map(str, sorted(levels6)))}, which the car won\'t have')
                 + f'; the part lists levels {", ".join(f"{lv} ({car * 1000 + n})" for lv, n, _ in sorted(ladder))}')
        return []

    def base_drawn(self):
        """The paths (scene/..., lower case) of the base car's models the pack still draws: a plain part's, another
        part type's, a kit type's stock model, the base car's kits it keeps, the plan's parts and hidden ones. An FH6
        model converted at one of them would take that model's place."""
        import carbin
        B = carbin.read(self.zip.read(zip_path(self.zip, self.base + '.carbin')))
        types = {k['type'] for k in self.p.get('kits') or []}
        kept = {B['car'] * 1000 + n for _, ns in self.p.get('base_kits') or [] for n in ns}
        drawn = {own_key(m['path']) for p in B['parts'] for m in p['models']}
        for u in B['upgradable']:
            stock = {g['id'] for g in u['upgrades'] if g['stock']}
            drawn |= {own_key(m['path']) for ids, m in u['shared']
                      if u['type'] not in types or stock & set(ids) or kept & set(ids)}
        return drawn | {norm(b).lower() for b, _, _ in self.p['parts']} | {norm(h).lower() for h in self.p['hidden']}

    def slod_parts(self):
        """FH6's showroom LODs with a place of their own (plan()'s slod_models; the FH6 car's own carbin draws each by
        its own entry), each converted on its own, at its own path, on the base part its model was made on
        (own_part()). Returns what failed."""
        failed = []
        for src, part, opts, _ in self.p.get('slod_models') or []:
            try:
                self.own_part(part, [src], opts, failed)
            except Exception as e:  # one model's fault is that model's
                failed.append(f'{src} ({type(e).__name__}: {e})')
                self.log(f'    {src}: {type(e).__name__}: {e}')
        return failed

    def kit_parts(self):
        """FH6's body kit models (plan()'s kit_models), each converted on its own on the base part the plan gives it
        (own_part(): its own AO map). At its FH6 path, but where the base car still draws a model of that path
        (base_drawn()): _kit after it. Returns what failed."""
        failed, drawn = [], self.base_drawn()
        kits = self.p.get('kit_models') or []
        room = PATH_MAX - PATH_FIXED - len(self.base)  # the pack's media name is as long as its base car's
        folders = sorted({m.group(2).lower() for m in (LIB_PLATFORM.match(norm(s)) for s, _, _ in kits) if m})
        short = {n: f'k{i + 1}' for i, n in enumerate(folders)}
        for src, part, opts in kits:
            rel = self.base_case(src)
            if len(rel) > room:
                # past the longest model path a stock FH2 car's carbin has (the S2000 '03's kit lamp, under FH6's
                # Scene/_library/Scene/HON_S2000CR_Alt_001/Scene/, came to 129; longer is untried and the check
                # refuses the pack): written as a car's own models are (own_rel())
                was = rel
                rel = self.base_case(own_rel(src))
                if len(rel) > room:
                    rel = self.base_case(own_rel(src, short))
                self.log(f'    {stem(src)}: at {rel} (FH6\'s path {was} would make the carbin\'s longer than FH2\'s '
                         f'longest, {PATH_MAX} characters)')
            if rel.lower() in drawn:
                rel += '_kit'
            drawn.add(rel.lower())
            self.own_part(part, [src], opts, failed, at={src: rel})
        return failed

    # the base car's kept kits sit where FH6's body is: the shift between the base car's stock model of the part and
    # the pack's (FH6's, made on it), by what the kit fits to: a front bumper its front, a rear one its back, the hood
    # its middle, skirts the body's bottom, a wing the boot lid's top and back. The S15: FH6's front bumper sits 2.5 to
    # 5 cm higher than FH2's, its rear bumper and boot lid 8 cm higher and 3 cm further back
    KIT_REF = {34: ('scene/exterior/bumperf/bumperf_a', 'front'), 35: ('scene/exterior/bumperr/bumperr_a', 'rear'),
               36: ('scene/exterior/hood/hood_a', 'middle'), 37: ('scene/exterior/platform/body_a', 'bottom'),
               9: ('scene/exterior/trunk/trunk_a', 'top')}

    def kit_offset(self, typ):
        """(dx, dy, dz) the base car's kits of a part type move by to sit on FH6's body (KIT_REF), or None."""
        import numpy as np
        import fh6_model as fm

        def pts(data):
            blobs = fm.read_bundle(data)[1]
            verbs, meshes = fm._mesh_streams(blobs)
            out, top = [], fm.top_lod(blobs)  # LOD0, or the showroom LOD where the model has none (a __SLOD's)
            for _, _, flags, elems in meshes:
                if not flags & top:
                    continue
                for name, fmt, vb, stride, off, rows in elems:
                    if name != 'POSITION':
                        continue
                    raw = np.frombuffer(verbs[vb]['data'], np.uint8, offset=16).reshape(-1, stride)[rows]
                    if fmt == 6:
                        out.append(raw[:, off:off + 12].copy().view('<f4').reshape(-1, 3).astype(float))
                    elif fmt == 13:
                        out.append(raw[:, off:off + 6].copy().view('<i2').reshape(-1, 3) / 32767.0)
            return np.concatenate(out) if out else None
        ref, how = self.KIT_REF.get(typ, (None, None))
        part = next((b for b, _, _ in self.p['parts'] if norm(b).lower() == ref), None)
        e = next((n for n in self.zip.namelist() if norm(n).lower() == f'{ref}.modelbin'), None) if ref else None
        mine = os.path.join(self.out, *(part + '.modelbin').split('/')) if part else None
        if mine and not os.path.isfile(mine):  # with --carbin fh6 FH6's models are made at their own paths, on it
            mine = next((os.path.join(self.out, *(rel + '.modelbin').split('/')) for rel, p in self.conv.values()
                         if norm(p).lower() == ref), mine)
        if not e or not mine or not os.path.isfile(mine):
            return None
        a, b = pts(self.zip.read(e)), pts(open(mine, 'rb').read())
        if a is None or b is None:
            return None
        lo, hi = b.min(0) - a.min(0), b.max(0) - a.max(0)
        dy = {'bottom': lo[1], 'top': hi[1]}.get(how, (lo[1] + hi[1]) / 2)
        dz = {'front': hi[2], 'rear': lo[2], 'middle': (lo[2] + hi[2]) / 2, 'bottom': 0.0, 'top': lo[2]}[how]
        return 0.0, float(dy), float(dz)

    def kit_carbin(self):
        """The carbin's upgradable parts of the kit types made FH6's (plan()'s kits): the stock upgrade the base car's
        (its stock models, which the plan made FH6's, at it and at each kit that draws FH6's model they're made of);
        each kit an upgrade of FH6's level, part Id the base car's Id x 1000 + FH6's n (the database's rows are FH6's
        at the car's own: fh6specs.kits_sql(); the platform sets the car's Id in both), drawing its own models (FH6's
        entries in its carbin: placement, LOD flags, paint zones by MatI name, the AO map of its own or its part's,
        as own_carbin() makes them). Over the carbin in the model folder (plain_parts()'s) or the base car's."""
        import copy
        import carbin
        import fh6_model as fm
        kits = self.p.get('kits') or []
        if not (kits or self.p.get('base_kits')) or self.own_cb:
            return []
        failed = []
        bname = zip_path(self.zip, self.base + '.carbin')
        out = os.path.join(self.out, *norm(bname).split('/'))
        S = carbin.read(open(out, 'rb').read() if os.path.isfile(out) else self.zip.read(bname))
        F = self.fh6_carbin()
        car_id, prefix = S['car'], 'game:\\media\\cars\\' + S['media'] + '\\'
        sk = zip_path(self.zip, self.base + '_skeleton.modelbin')
        skel = fm.read_skel(next(b for b in fm.read_bundle(self.zip.read(sk))[1] if b['tag'] == 'Skel')['data'])
        bone_at = {name.lower(): (name, i) for i, (name, _, _) in enumerate(skel)}
        base_entry = {}
        for _, _, m in carbin.all_models(S):
            base_entry.setdefault(own_key(m['path']), m)
        any_ao = next(a for _, _, m in carbin.all_models(S) for a in m.get('ao', []) if a['path'])
        base_zones = {v for _, _, m in carbin.all_models(S) for _, v in m.get('paint', []) if v}
        as_main = {z: m for z, m in SECOND_COLOUR.items() if z not in base_zones and not (z & self.colour_zones())}
        made_of = {}  # base part (scene/..., lower) -> the FH6 models (lower) it's made of
        for b, srcs, _ in self.p['parts']:
            made_of[norm(b).lower()] = {norm(s).lower() for s in srcs}
        u6_by = {u['type']: u for u in F['upgradable']}

        def entry(m):
            key = own_key(m['path'])
            rel, part = self.conv[key]
            n = copy.deepcopy(m)
            if n.get('overrides'):
                # as own_carbin()'s entry: the carbin's own MatIs for the model name FH6's library, which FH2 hasn't
                # got (the Huayra '16's kit wing: carbon fibre); the converted model has FH2's material for each
                f6 = os.path.join(self.fh6, *(key + '.modelbin').split('/'))
                has = {a.lower(): b for a, b, _ in matis(open(f6, 'rb').read(), fh6=True)} if os.path.isfile(f6) else None
                for name, blob in n['overrides']:
                    mat = re.search(rb'(?i)game:[ -~]+?\.materialbin', blob)
                    mat = norm(mat.group().decode('latin-1')).lower().split('/materials/')[-1] if mat else ''
                    if has is not None and has.get(name.lower()) != mat:
                        self.log(f"    carbin: {key.split('/')[-1]}'s {name} is {mat} in FH6's carbin, not what the "
                                 "model itself has: the model's own stays")
                n['overrides'] = []
            n['path'] = prefix + rel.lower().replace('/', '\\') + '.modelbin'
            if n['bone'] != '<root>':
                n['bone'], n['bone_index'] = bone_at.get(n['bone'].lower()) or ('<root>', 0)
            data = open(os.path.join(self.out, *(rel + '.modelbin').split('/')), 'rb').read()
            zones = {k.lower(): v for k, v in m.get('paint', [])}
            zones.update(self.extra_paints().get(key) or {})  # stripes and second colours by the car's table
            used = [v for _, v in m.get('paint', []) if v and v != 128]
            most = max(sorted(set(used)), key=used.count) if used else 0
            paint = []
            for name, mat, _ in matis(data):
                v = zones.get(name.lower(), 0)
                if (mat or '').endswith('/carpaint.materialbin') and not v:
                    v = most
                paint.append((name, as_main.get(v, v)))
            n['paint'] = paint
            ref = base_entry.get(norm(part).lower())
            n['ao'] = copy.deepcopy(ref['ao']) if ref else []
            if key in self.own_ao:
                a = copy.deepcopy(n['ao'][0] if n['ao'] else any_ao)
                a['path'] = prefix + norm(self.own_ao[key][0]).lower().replace('/', '\\')
                n['ao'] = [a]
            return n

        upgradable = list(S['upgradable'])
        kits_by = {k['type']: k for k in kits}
        base_by = {t: ns for t, ns in self.p.get('base_kits') or []}
        for typ in sorted(set(kits_by) | set(base_by)):
            k = kits_by.get(typ, {'by_n': [], 'kit_keys': [], 'stock_own': []})
            ub = next((u for u in upgradable if u['type'] == typ), None)
            u6 = u6_by.get(typ)
            if not ub or (typ in kits_by and not u6):
                failed.append(f'carbin: {UPGRADE_NAME[typ]} kits (no upgradable part for them)')
                continue
            stock_b = next(g for g in ub['upgrades'] if g['stock'])
            sid = stock_b['id']
            g6_by = {g['id'] % 1000: g for g in u6['upgrades'] if g['id'] // 1000 == F['car']} if u6 else {}
            ids, ups = {}, [stock_b]
            for n_, drawn in k['by_n']:
                g6 = g6_by.get(n_)
                if not g6 and n_ in k.get('removals', []):
                    self.log(f'    carbin: {UPGRADE_NAME[typ]} kit {n_}: a part removal, nothing to draw (no upgrade in '
                             'the carbin, as FH6 and FH2 have it)')
                    continue
                if not g6:
                    failed.append(f'carbin: {UPGRADE_NAME[typ]} kit {n_} (not in FH6\'s carbin)')
                    continue
                ids[n_] = car_id * 1000 + n_
                ups.append(dict(copy.deepcopy(stock_b), id=ids[n_], level=g6['level'], stock=0,
                                parent_stock=g6['parent_stock'], bounds=list(g6['bounds'] or stock_b['bounds'] or [0.0] * 8),
                                models=[]))
            # the base car's own kits it keeps (plan()'s base_kits: makers FH6 hasn't), at 200 + n as the database has them
            kept = {car_id * 1000 + n_: car_id * 1000 + 200 + n_ for n_ in base_by.get(typ, [])}
            ups += [dict(copy.deepcopy(g), id=kept[g['id']]) for g in ub['upgrades'] if g['id'] in kept]
            shared = []
            for at_ids, m in ub['shared']:  # the stock models, at each kit that draws what they're made of too
                if sid not in at_ids:
                    continue
                mine = made_of.get(own_key(m['path']), set())
                shared.append((sorted({sid} | {ids[n_] for n_, drawn in k['by_n'] if n_ in ids and mine & set(drawn)} |
                                      {kept[i] for i in at_ids if i in kept}), m))
            off = self.kit_offset(typ) if kept else None
            for at_ids, m in ub['shared']:  # the kept kits' own models, moved to sit on FH6's body
                if sid in at_ids or not kept.keys() & set(at_ids):
                    continue
                e = self.base_ao(copy.deepcopy(m))
                if off:
                    e['matrix'] = list(e['matrix'])
                    for i in range(3):
                        e['matrix'][12 + i] += off[i]
                shared.append((sorted(kept[i] for i in at_ids if i in kept), e))
            if kept:
                self.log(f'    carbin: {UPGRADE_NAME[typ]}: the base car\'s kits {", ".join(str(i % 1000) for i in sorted(kept))} kept '
                         f'(as {", ".join(str(v % 1000) for v in sorted(kept.values()))}), moved by '
                         + (f'{off[1] * 100:+.1f} cm up, {off[2] * 100:+.1f} cm forward' if off else 'nothing (no stock model to measure by)'))
            m6 ={own_key(m['path']): m for _, m in u6['shared']} if u6 else {}
            for key in k['kit_keys'] + k.get('stock_own', []):
                if key not in self.conv or key not in m6:
                    failed.append(f'carbin: {UPGRADE_NAME[typ]} kit model {key.split("/")[-1]} (not made)')
                    continue
                at = sorted(ids[n_] for n_, drawn in k['by_n'] if n_ in ids and key in drawn)
                if key in k.get('stock_own', []):
                    at = sorted({sid} | set(at))  # a stock model of its own (skirtL_a)
                if at:
                    shared.append((at, entry(m6[key])))
            upgradable = [dict(ub, upgrades=ups, shared=shared) if u is ub else u for u in upgradable]
            # apart: Python 3.11 can't nest a quote in an f-string inside another of the same quote
            levels = ', '.join(f'{n_} (level {g6_by[n_]["level"]})' for n_ in ids) or 'none'
            self.log(f'    carbin: {UPGRADE_NAME[typ]}: FH6\'s kits {levels}'
                     f'; {len(shared)} models; {len(ub["upgrades"]) - 1 - len(kept)} of the base car\'s left out')
        S = dict(S, upgradable=upgradable)
        data = carbin.write(S)
        if carbin.write(carbin.read(data)) != data:
            return failed + ['carbin (kits: doesn\'t read back)']
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        open(out, 'wb').write(data)
        return failed

    def livery_maps(self):
        """The livery stickers' maps (plan()'s livery), as FH2's factory liveries have theirs: the colour map FH6's
        picture (its BC7 blocks as they are, in a stock BC7 map of its size, sRGB; made again where FH6's isn't BC7
        or the template is another size), the opacity map its alpha (a BC4 one). Each with its own texture GUID (the
        TXCH's, in its file name too). A sticker's picture from a library (plan()'s 'library') is read there, and
        one in a single colour ('tint', sRGB bytes) has a colour map of that colour: its opacity is the picture's
        alpha all the same, or the picture's first channel where it is a mask ('mask'). Returns what failed."""
        import numpy as np
        import swatchbin as sb
        failed = []
        for item in self.p.get('livery', []):
            try:
                if item.get('library'):
                    sw6 = library_picture(self.cfg, item['library'])
                    if sw6 is None:
                        raise ValueError(f'no library has {item["library"]}')
                else:
                    sw6 = open(os.path.join(self.fh6, *item['fh6'].split('/')), 'rb').read()
                hd6 = sb.fh6_header(sw6)
                images = None
                for kind, fmt, srgb in (('diff', 'bc7', True), ('opac', 'bc4', False)):
                    tpl, where = texture_template(self.cfg, fmt, hd6['w'], hd6['h'], hd6['mips'], srgb, self.base)
                    t = sb.fh2_header(tpl)
                    guid = uuid.UUID(item[kind]['guid']).bytes_le
                    same = (t['w'], t['h'], t['mips']) == (hd6['w'], hd6['h'], hd6['mips'])
                    if kind == 'diff' and same and hd6['fmt'] == 'bc7' and not item.get('cut') and not item.get('tint'):
                        data = sb.fh2_pack(tpl[:t['v']] + guid + tpl[t['v'] + 16:], [el for _, _, el in sb.fh6_elements(sw6)])
                        how = 'FH6\'s BC7 blocks'
                    else:
                        if images is None or len(images) != t['mips'] or images[0].shape[:2] != (t['h'], t['w']):
                            images = ([np.asarray(sb.decode_fh6_image(sw6, m).convert('RGBA')) for m in range(hd6['mips'])]
                                      if same else sb._levels(sb.decode_fh6_image(sw6, 0), t['w'], t['h'], t['mips'], 'RGBA'))
                            if item.get('cut'):  # an opacity picture: one plain colour, its alpha the picture's value
                                rgb = [int(round(255 * min(1.0, max(0.0, x)) ** (1 / 2.2))) for x in item.get('flat') or (1, 1, 1)]
                                images = [np.dstack([np.full(im.shape[:2] + (3,), rgb, np.uint8), im[..., 0]]) for im in images]
                            elif item.get('tint'):  # a sticker in one colour: that colour, the picture's alpha
                                clear = len(item['tint']) > 3  # one the game fills in as it runs: clear all over
                                images = [np.dstack([np.full(im.shape[:2] + (3,), item['tint'][:3], np.uint8),
                                                     im[..., 0 if item.get('mask') else 3] * (not clear)])
                                          for im in images]
                        levels = [np.ascontiguousarray(im[..., 3]) for im in images] if kind == 'opac' else images
                        data = sb.encode_fh2(levels, tpl, guid)
                        how = ('its alpha' if kind == 'opac' else f'FH6\'s {hd6["fmt"]} made BC7') if not item.get('cut') else (
                            'FH6\'s opacity picture' if kind == 'opac' else
                            f'plain, the paint\'s colour {tuple(round(x, 3) for x in item["flat"])}' if item.get('flat') else
                            'plain white, not read')
                        if item.get('tint') and kind == 'diff':
                            how = f'plain, the sticker\'s colour {tuple(item["tint"])}'
                        if len(item.get('tint') or ()) > 3:
                            how = 'clear: a sticker the game fills in as it runs'
                        elif item.get('mask') and kind == 'opac':
                            how = 'the mask picture'
                        if not same:
                            how += f', fitted to {t["w"]}x{t["h"]}'
                    if item.get('library'):
                        how += '; a library\'s picture'
                    hd = sb._fh2_checked(data)
                    if sb.texture_guid(data) != guid:
                        raise ValueError('its texture GUID didn\'t take')
                    dst = os.path.join(self.out, *item[kind]['entry'].split('/'))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    open(dst, 'wb').write(data)
                    self.log(f'    livery: {item[kind]["entry"].split("/")[-1]}: {hd["fmt"]} '
                             f'{hd["w"]}x{hd["h"]}, {hd["mips"]} mips ({how}; {where}\'s header)')
            except (OSError, ValueError, KeyError, struct.error) as e:
                failed.append(f'livery map {item.get("label")} ({type(e).__name__}: {e})')
                self.log(f'    livery: {item.get("label")}: {type(e).__name__}: {e}')
        return failed

    def gauge_maps(self):
        """The dial faces' maps (plan()'s gauges), as FH2's own dials have theirs (BC7, sRGB): FH6's day picture as the
        int_gauges MatI's _gauges_diff, its night picture as its _gauges_lite: FH6's BC7 blocks as they are, in a stock
        BC7 map of their size, else made again. A dial with no night picture (7 FH6 cars) lights its day picture's
        markings (its light texels; the rest black, as FH2's lite maps are). The day map is made opaque: FH2's int_gauges
        reads its alpha as opacity, FH6's gaugeface_ch1 doesn't (130 of FH6's 378 day pictures are partly or wholly
        see-through there, the 2002 Silvia Spec-R's alpha 0 everywhere: its dials showed the road through the dash).
        Each with its own texture GUID. Returns what failed."""
        import numpy as np
        import swatchbin as sb
        failed = []
        if self.p.get('gauges'):
            self.log('> dial maps')
        for item in self.p.get('gauges', []):
            try:
                for kind, src in (('diff', item['day']), ('lite', item['night'])):
                    at = src or item['day']
                    sw6 = (fh6_library_texture(self.cfg, at[4:]) if at.startswith('lib:') else
                           open(os.path.join(self.fh6, *at.split('/')), 'rb').read())
                    hd6 = sb.fh6_header(sw6)
                    tpl, where = texture_template(self.cfg, 'bc7', hd6['w'], hd6['h'], hd6['mips'], True, self.base)
                    t = sb.fh2_header(tpl)
                    guid = uuid.UUID(item[kind]['guid']).bytes_le
                    same = (t['w'], t['h'], t['mips']) == (hd6['w'], hd6['h'], hd6['mips'])
                    # the day map's alpha is FH2's opacity: FH6's see-through texels made solid
                    solid = kind != 'diff' or bool(
                        np.asarray(sb.decode_fh6_image(sw6, 0).convert('RGBA'))[..., 3].min() >= 250)
                    if src and same and hd6['fmt'] == 'bc7' and solid:
                        data = sb.fh2_pack(tpl[:t['v']] + guid + tpl[t['v'] + 16:], [el for _, _, el in sb.fh6_elements(sw6)])
                        how = 'FH6\'s BC7 blocks'
                    else:
                        images = ([np.asarray(sb.decode_fh6_image(sw6, m).convert('RGBA')) for m in range(hd6['mips'])]
                                  if same else sb._levels(sb.decode_fh6_image(sw6, 0), t['w'], t['h'], t['mips'], 'RGBA'))
                        if not src:  # no night picture: the day picture's markings lit, the rest black
                            images = [np.where(im[..., :3].mean(-1, keepdims=True) > 128, im, 0).astype(np.uint8)
                                      for im in images]
                        if not solid:
                            images = [np.concatenate([im[..., :3], np.full(im.shape[:2] + (1,), 255, np.uint8)], -1)
                                      for im in images]
                        data = sb.encode_fh2(images, tpl, guid)
                        how = ('the day picture\'s markings' if not src else f'FH6\'s {hd6["fmt"]} made BC7') + \
                            ('' if same else f', fitted to {t["w"]}x{t["h"]}') + \
                            ('' if solid else ', its see-through texels made solid (FH2 reads the alpha as opacity)')
                    hd = sb._fh2_checked(data)
                    if sb.texture_guid(data) != guid:
                        raise ValueError('its texture GUID didn\'t take')
                    dst = os.path.join(self.out, *item[kind]['entry'].split('/'))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    open(dst, 'wb').write(data)
                    self.log(f'    dials: {item[kind]["entry"].split("/")[-1]}: {hd["fmt"]} {hd["w"]}x{hd["h"]}, '
                             f'{hd["mips"]} mips ({how}; {where}\'s header)')
            except (OSError, ValueError, KeyError, struct.error) as e:
                failed.append(f'dial map {item.get("pic")} ({type(e).__name__}: {e})')
                self.log(f'    dials: {item.get("pic")}: {type(e).__name__}: {e}')
        return failed

    def lens_maps(self):
        """The lens patterns' maps (plan()'s lenses; lens_picture() has why): FH6's normal picture as FH2's (its BC5
        blocks as they are in a stock BC5 map of its size, else made again as RGBA8, as the badges' are), and its
        opacity map (FH6's own opacity picture as BC4, else the normal's slope: 0 where it is flat, 1 at its steepest
        hundredth and beyond). A MatI names both whether or not they could be made (a path that isn't there hangs the
        car's loading), so where one can't be, a flat one is written in its place and the picture counted as failed.
        Returns what failed."""
        import numpy as np
        import swatchbin as sb
        import fh6_badges as fb
        failed = []
        if self.p.get('lenses'):
            self.log('> lens pattern maps')

        def read(at):
            return (fh6_library_texture(self.cfg, at[4:]) if at.startswith('lib:') else
                    open(os.path.join(self.fh6, *at.split('/')), 'rb').read())
        for item in self.p.get('lenses', []):
            guid = {k: uuid.UUID(item[k]['guid']) for k in ('nrml', 'opac') if k in item}
            maps, sw6 = {}, None
            soft = item.get('soft')
            try:
                if soft:
                    # a softened copy of an opacity picture (soft_lens()): no normal picture of its own
                    sw6 = read(item['normal']) if item.get('normal') else None
                    raise StopIteration
                sw6 = read(item['normal'])
                hd6 = sb.fh6_header(sw6)
                if item.get('turn'):
                    # a quarter turn at a time: the texels a quarter round, and their vectors with them (FH6's
                    # pictures have green pointing up the picture: x = -dh/du, y = +dh/dv, so a height turned so
                    # has x = the old y and y = minus the old x)
                    from PIL import Image
                    im = np.asarray(sb.decode_fh6_image(sw6).convert('RGBA'), np.float64)
                    x, y = im[..., 0] / 127.5 - 1, im[..., 1] / 127.5 - 1
                    for _ in range(item['turn'] // 90 % 4):
                        x, y = np.rot90(y, -1), np.rot90(-x, -1)
                    out = np.full(x.shape + (4,), 255, np.uint8)
                    for c, val in enumerate((x, y, np.sqrt(np.clip(1 - x * x - y * y, 0, 1)))):
                        out[..., c] = np.clip(np.round((val + 1) * 127.5), 0, 255)
                    tpl, where = fb.lib_template(self.cfg, 'bc5', hd6['w'], hd6['h'], hd6['mips'], False, 'nrml')
                    t = sb.fh2_header(tpl)
                    maps['nrml'] = (sb.encode_map(Image.fromarray(out, 'RGBA'),
                                                  tpl[:t['v']] + guid['nrml'].bytes_le + tpl[t['v'] + 16:], 'bc5'),
                                    f'FH6\'s picture turned {item["turn"]} and made BC5 again ({where}\'s header)')
                elif hd6['fmt'] == 'bc5':
                    try:
                        tpl, where = fb.lib_template(self.cfg, 'bc5', hd6['w'], hd6['h'], hd6['mips'], False, 'nrml')
                        t = sb.fh2_header(tpl)
                        if (t['w'], t['h'], t['mips']) == (hd6['w'], hd6['h'], hd6['mips']):
                            maps['nrml'] = (sb.fh2_pack(tpl[:t['v']] + guid['nrml'].bytes_le + tpl[t['v'] + 16:],
                                                        [el for _, _, el in sb.fh6_elements(sw6)]),
                                            f'FH6\'s BC5 blocks ({where}\'s header)')
                    except ValueError:
                        pass
                if 'nrml' not in maps:
                    maps['nrml'] = fb.convert_normal(self.cfg, sw6, guid['nrml'])
            except StopIteration:
                pass
            except (OSError, ValueError, KeyError, TypeError, struct.error) as e:
                failed.append(f'lens pattern {item.get("pic")} ({type(e).__name__}: {e}): a flat one in its place')
                maps['nrml'] = fb.flat_normal(self.cfg, None, guid['nrml'])
                sw6 = None
            try:
                if not item.get('glass', True):
                    pass  # a reflector's picture: nothing reads an opacity map of it
                elif soft and item.get('fh2_opacity'):
                    with zipfile.ZipFile(os.path.join(self.cfg['fh2'], 'media', 'cars', '_library', 'Textures.zip')) as z:
                        pic = z.read(item['fh2_opacity'])
                    w_, h_, el = sb.fh2_elements(pic, 0)[0]
                    a = np.asarray(sb.decode_elements(el, sb._fh2_checked(pic)['fmt'], w_, h_).convert('L'), np.float64) / 255
                    data, how = fb.encode_opacity(self.cfg, a * soft, guid['opac'])
                    maps['opac'] = (data, how + f', FH2\'s {item["pic"]} at {soft:g} of its strength')
                elif soft and item.get('opacity'):
                    a = np.asarray(sb.decode_fh6_image(read(item['opacity'])).convert('L'), np.float64) / 255
                    data, how = fb.encode_opacity(self.cfg, a * soft, guid['opac'])
                    maps['opac'] = (data, how + f', FH6\'s {item["opacity"].split("/")[-1].replace("lib:", "")} at {soft:g} of its strength')
                elif item.get('opacity'):
                    data, how = fb.convert_alpha(self.cfg, read(item['opacity']), guid['opac'])
                    maps['opac'] = (data, how + f', FH6\'s {item["opacity"].split("/")[-1].replace("lib:", "")}')
                else:
                    im = np.asarray(sb.decode_fh6_image(sw6).convert('RGBA'), np.float64)
                    x, y = im[..., 0] / 127.5 - 1, im[..., 1] / 127.5 - 1
                    slope = np.sqrt(np.clip(x * x + y * y, 0, 1))
                    data, how = fb.encode_opacity(self.cfg, np.clip(slope / max(float(np.percentile(slope, 99)), 0.02), 0, 1)
                                                  * (soft or 1.0), guid['opac'])
                    maps['opac'] = (data, how + ', from the normal\'s slope' + (f' at {soft:g} of its strength' if soft else ''))
            except (OSError, ValueError, KeyError, TypeError, AttributeError, struct.error) as e:
                failed.append(f'lens pattern {item.get("pic")}\'s opacity ({type(e).__name__}: {e}): an even one in its place')
                maps['opac'] = fb.encode_opacity(self.cfg, np.full((64, 64), 0.5), guid['opac'])
            for kind, (data, how) in maps.items():
                try:
                    hd = sb._fh2_checked(data)
                    if sb.texture_guid(data) != guid[kind].bytes_le:
                        raise ValueError('its texture GUID didn\'t take')
                    dst = os.path.join(self.out, *item[kind]['entry'].split('/'))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    open(dst, 'wb').write(data)
                    self.log(f'    lenses: {item[kind]["entry"].split("/")[-1]}: {hd["fmt"]} {hd["w"]}x{hd["h"]}, '
                             f'{hd["mips"]} mips ({how})')
                except (OSError, ValueError, struct.error) as e:
                    failed.append(f'lens pattern {item.get("pic")}\'s {kind} map ({type(e).__name__}: {e})')
        return failed

    def pattern_maps(self):
        """FH6's grain and gloss pictures the plan's parts name (fh2_patterns.py), made into the pack. Returns what
        failed."""
        import fh2_patterns
        return fh2_patterns.write(self, self.p.get('patterns') or [])

    def wheel_ao(self):
        """The car's own wheels shaded from their own shape (fh2_wheel_ao.py): each vertex's AO coordinate its level
        along a ramp map of the car's own, which the carbin names for them. Returns what failed; the wheels read the
        base car's wheel's map as before then."""
        import fh2_wheel_ao
        self.log('> wheels: shaded from their own shape')
        try:
            return fh2_wheel_ao.apply(self.zip, self.base, self.out, self.log)
        except (OSError, ValueError, KeyError, IndexError, struct.error) as e:
            return [f'wheel shading ({type(e).__name__}: {e}): the wheels read the base car\'s map as before']

    def metals(self):
        """The car's metals on its own copies of FH2's metal shaders with FH6's occlusion of the reflection added
        (fh2_metal.py: the car's shaders in Shaders/fh6metal_*, its metal materials in Materials/FH6Metal). Returns what
        failed; the metals keep FH2's own shaders then."""
        import fh2_metal
        if not fh2_metal.enabled():
            return []
        self.log('> metals: FH6\'s occlusion of the reflection')
        cache = os.path.join(self.cfg.get('work') or os.path.dirname(os.path.dirname(self.out)), '_cache', 'fh6metal')
        try:
            return fh2_metal.apply(self.mount, self.base, self.out, cache, self.log)
        except (OSError, ValueError, KeyError, struct.error) as e:
            return [f'metals ({type(e).__name__}: {e}): FH2\'s own shaders']

    def paddle_points(self):
        import numpy as np
        import fh6_model as fm
        out = {}
        for path in glob.glob(os.path.join(self.fh6, 'Scene', 'Interior', '*', '*.modelbin')):
            blobs = fm.read_bundle(open(path, 'rb').read())[1]
            skel = next((b for b in blobs if b['tag'] == 'Skel'), None)
            if not skel:
                continue
            bones = fm.read_skel(skel['data'])
            g = fm.bone_globals(bones)
            for bone in ('bonePaddleShifterR', 'bonePaddleShifterL'):
                i = next((k for k, b in enumerate(bones) if b[0] == bone), None)
                # (a mesh's bone is its fifth int16; of a Mesh 1.8, Forza Motorsport's, the second, after its material)
                boxes = [np.frombuffer(fm.meta(m, 'BBox'), '<f4').reshape(2, 3).astype(np.float64) for m in blobs
                         if i is not None and m['tag'] == 'Mesh' and
                         struct.unpack_from('<h', m['data'], 2 if tuple(m['ver']) == (1, 8) else 8)[0] == i]
                if boxes and bone not in out:
                    lo, hi = np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)
                    p = np.array([(lo[0] + hi[0]) / 2, lo[1] + 0.875 * (hi[1] - lo[1]), hi[2], 1.0])
                    out[bone] = (p @ g[i])[:3]
        mv = self.wheel_move
        if mv:  # where the steering wheel went (steer_fix())
            out = {k: (v - mv['hub']) * mv['s'] @ mv['R'] + mv['hub2'] for k, v in out.items()}
        return out

    def locators(self):
        path = zip_path(self.zip, 'Locators.xml')
        theirs = os.path.join(self.fh6, 'Locators.xml')
        if not path or not os.path.isfile(theirs):
            return ['Locators.xml (not found)']
        ours, theirs = self.zip.read(path).decode('utf-8'), open(theirs, encoding='utf-8', newline='').read()

        def transform(text, name):
            m = re.search(r'<Name value="' + re.escape(name) + r'"\s*/>\s*(<SceneTransform [^>]*/>)', text)
            return re.sub(r'\s*/>$', '/>', m.group(1)) if m else None  # a mod tool's " />", as FH2 spells it
        # FH6's locators are in the converted models' space, so every one both cars have is FH6's (cameras, seats,
        # steering wheel, doors, lamps, exhaust: the backfire), but the wheels' (moved with the corner models, below)
        moved = []
        for name in sorted(set(re.findall(r'<Name value="([^"]+)"\s*/>', ours))):
            if name == 'root' or name.lower().startswith('carlocator_wheel'):
                continue
            if self.wheel_move and name.lower() == 'carlocator_steeringwheel':
                continue  # the steering wheel is where the base car's is (steer_fix())
            a, b = transform(ours, name), transform(theirs, name)
            if a and b and a != b:
                # at the locator's own place: two of a car's locators can have the same transform (the Corvette
                # ZR1 '09's root and engine smoke are both the identity, and the first found was root's)
                own = re.search(r'<Name value="' + re.escape(name) + r'"\s*/>\s*(<SceneTransform [^>]*/>)', ours)
                ours = ours[:own.start(1)] + b + ours[own.end(1):]
                moved.append(name)
        self.log(f'> locators FH6\'s: {", ".join(moved) or "none"}')
        # the wheels' along and across the car as the corner models are (wheel_shift()), as every stock car has them
        # (within 2 cm along at 94 % of 352 cars' corners). Not FH6's own: the S15's and the 911 GT3 RS '23's are 33
        # and 36 cm along from their wheels
        S6 = self.fh6_carbin_raw()
        if S6 is not None:
            import carbin
            base = carbin.read(self.zip.read(zip_path(self.zip, self.base + '.carbin')))
            shift = wheel_shift(carbin.to_fh2(S6), base)
            if any(abs(v) >= 0.005 for d in shift.values() for v in d):
                said = []

                def wheel(m):
                    d = shift.get(m.group(1).lower())
                    if not d:
                        return m.group()
                    said.append(f'{m.group(1).upper()} {d[0] * 100:+.1f} {d[2] * 100:+.1f}')
                    return re.sub(r'(value\._4([13])=")([-\d.eE+]+)',
                                  lambda v: f'{v.group(1)}{float(v.group(3)) + d[0 if v.group(2) == "1" else 2]:.6f}',
                                  m.group())
                ours = re.sub(r'<Name value="carLocator_wheel(LF|RF|LR|RR)"\s*/>\s*<SceneTransform [^>]*/>',
                              wheel, ours, flags=re.I)
                self.log('> locators, wheels moved with the corner models (across, along; cm): ' +
                         (', '.join(said) or 'the base car has none'))
        ours, said = exhaust_locators(ours, theirs)  # as many as FH6 has, whatever the base car has
        self.log(f'> locators, exhaust: {said}')
        failed = []
        if self.p.get('shift') == 2 and '"paddleShiftUp"' not in ours:
            stick = re.search(r'  <Locator Version="3">\s*<GUID [^>]*/>\s*<SrcGUID [^>]*/>\s*<Name value="stickShift"/>.*?</Locator>\r?\n',
                              ours, re.S)
            points = self.paddle_points()
            # A car with no paddle bones (FH5's GT-R '17: its paddles are part of the column's mesh) has them where
            # FH2's own cars have theirs against the steering wheel: the median of the 89 stock cars with both
            # locators, in the wheel locator's own frame (10th to 90th percentile within 4 cm each way; scratch
            # paddle_stock.py). It was counted as two failures and the car had no paddle locators.
            wheel = re.search(r'<Name value="carLocator_steeringWheel"\s*/>\s*<SceneTransform ([^>]*)/>', ours)
            if wheel:
                import numpy as np
                v = dict(re.findall(r'value\._(\d\d)="([-\d.eE+]+)"', wheel.group(1)))
                wheel = np.array([[float(v.get(f'{r}{c}', float(r == c))) for c in '1234'] for r in '1234'])
            for name, bone, guid, off in (
                    ('paddleShiftUp', 'bonePaddleShifterR', '9b600968-dcc8-4288-9aa6-7c7c2d5a3b0b', (-0.136, 0.005, -0.104)),
                    ('paddleShiftDown', 'bonePaddleShifterL', 'e46baad6-ad1d-441e-9846-cbed53df91ad', (0.136, 0.007, -0.104))):
                if not stick or (bone not in points and wheel is None):
                    failed.append(f'locator {name} (no stickShift locator or no {bone})')
                    continue
                how = f'on {bone}'
                if bone in points:
                    x, y, zz = points[bone]
                else:
                    x, y, zz = (np.array([*off, 1.0]) @ wheel)[:3]
                    how = (f'the car has no {bone}: where FH2\'s own cars have it against the steering wheel '
                           f'({x:.3f}, {y:.3f}, {zz:.3f})')
                cells = {f'{r}{c}': float(r == c) for r in '1234' for c in '1234'}
                cells.update({'41': x, '42': y, '43': zz})
                block = re.sub(r'<SceneTransform [^>]*/>', '<SceneTransform ' + ' '.join(f'value._{k}="{v:.6f}"' for k, v in cells.items())
                               + '/>', stick.group())
                block = re.sub(r'(<(?:Src)?GUID value=")[^"]+', lambda m: m.group(1) + guid, block)
                ours = ours.replace('</CarLocators>', block.replace('"stickShift"', f'"{name}"') + '</CarLocators>', 1)
                self.log(f'> locator {name}: added {how}')
        dst = os.path.join(self.out, path)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(ours.encode('utf-8'))
        return failed


EXHAUST_LOCATOR = re.compile(r'[ \t]*<Locator [^>]*>(?:(?!</Locator>).)*?<Name value="(carLocator_exhaust[^"]*)"\s*/>'
                             r'(?:(?!</Locator>).)*?</Locator>[ \t]*\r?\n?', re.S | re.I)


def exhaust_locators(ours, theirs):
    """The base car's Locators.xml text with FH6's exhaust locators (where the backfire flames come out), as many as
    FH6's file has, and what was done, in words. Paired by their order, not their names (13 FH2 cars and 6 of FH6's
    spell theirs carLocator_exhaust_001; one has exhaustL and exhaustR): a base car's locator gets FH6's place, the
    base car's beyond FH6's count are taken out, and FH6's beyond the base car's are added as copies of the base
    car's first with FH6's name, GUIDs and place (FH6's own block where the base car has none). Stock cars have 0 to
    18 of them, and two of one car often share a GUID, so neither the count nor the GUID is fixed. Left as they
    were, the Enzo's third and fourth stayed at the Enzo's right-hand pipes under the Cadillac V-Series.R, which
    has two on its rear deck: a flame low on the right of the diffuser (seen in game, 2026-12-05)."""
    order = lambda m: ([int(x) for x in re.findall(r'\d+', m.group(1))], m.group(1).lower())
    mine = sorted(EXHAUST_LOCATOR.finditer(ours), key=order)
    yours = sorted(EXHAUST_LOCATOR.finditer(theirs), key=order)
    spell = lambda text: re.sub(r'\s*/>', '/>', text)  # a mod tool's " />", as FH2 spells it
    place = lambda block: re.search(r'<SceneTransform [^>]*/>', block).group()
    new, kept = {}, []
    for i, m in enumerate(mine):
        if i < len(yours):
            new[m.start()] = (m.end(), m.group().replace(place(m.group()), spell(place(yours[i].group())), 1))
            kept.append(m.group(1).lower())
        else:
            new[m.start()] = (m.end(), '')
    out, at = [], 0
    for start in sorted(new):
        out += [ours[at:start], new[start][1]]
        at = new[start][0]
    text = ''.join(out) + ours[at:]
    eol = '\r\n' if '\r\n' in ours else '\n'
    added = []
    if '</CarLocators>' not in text:  # a file with no list (FH2's traffic bus and box truck): nowhere to add one
        yours = yours[:len(mine)]
    for y in yours[len(mine):]:
        name, n = y.group(1), len(kept)
        while name.lower() in kept:  # a name the base car's kept ones have already (they were paired by order)
            n += 1
            name = f'carLocator_Exhaust_{n:03d}'
        kept.append(name.lower())
        if mine:
            block = mine[0].group().replace(place(mine[0].group()), spell(place(y.group())), 1)
            block = block.replace(f'"{mine[0].group(1)}"', f'"{name}"', 1)
            for tag in ('GUID', 'SrcGUID'):
                g = re.search(rf'<{tag} value="([^"]+)"', y.group())
                if g:
                    block = re.sub(rf'(<{tag} value=")[^"]+', lambda q: q.group(1) + g.group(1), block, count=1)
        else:
            block = spell(y.group()).replace(f'"{y.group(1)}"', f'"{name}"', 1)
        block = re.sub(r'\r?\n', lambda _: eol, block.rstrip('\r\n \t')) + eol
        text = text.replace('</CarLocators>', block + '</CarLocators>', 1)
        added.append(name)
    gone = [m.group(1) for m in mine[len(yours):]]
    return text, (f'{len(yours)} of FH6\'s' + (f'; the base car\'s {", ".join(gone)} taken out' if gone else '') +
                  (f'; {", ".join(added)} added' if added else ''))


def fh6_zip(cfg, media):
    """The FH6 car's zip: the game's, or the mod car's that --source names (source_zip())."""
    src = cfg.get('source')
    if not src:
        return os.path.join(cfg['fh6'], 'media', 'cars', media + '.zip')
    with zipfile.ZipFile(src) as z:
        if not any(norm(n).lower() == media.lower() + '.carbin' for n in z.namelist()):
            raise SystemExit(f'--source {src}: no {media}.carbin in it (a mod car is made as the FH6 car it replaces)')
    return src


MOD_CAR = re.compile(r'(?i)(?:^|/)cars/([^/]+)\.zip$')  # a mod's car zip, as the game has its own: media\cars\<car>.zip
MOD_AUDIO = re.compile(r'(?i)(?:^|/)audio/modularcars/([^/]+-(?:Engine|Model)\.xml)$')  # ... and its engine sound


def zip_car(path):
    """The media name of the car a car zip holds (its carbin's, at the zip's top), or None when it isn't one."""
    try:
        with zipfile.ZipFile(path) as z:
            return next((norm(n)[:-7] for n in z.namelist() if '/' not in norm(n) and n.lower().endswith('.carbin')), None)
    except (zipfile.BadZipFile, OSError):
        return None


def source_zip(cfg, path):
    """--source: an FH6 mod car in place of the game's zip of the car it replaces. It's given as any of:
    - the mod as it's downloaded: a zip or a folder with the game's own layout in it (mediapc\\cars\\<car>.zip, and
      mediapc\\audio\\modularcars\\<car>-Engine.xml when it has a sound of its own). From a zip, the car's zip and the
      sound's XMLs are taken out into the work folder's sources (again when the download is newer);
    - the car's zip (its sound's XMLs are found beside it when it's in such a layout: ..\\audio\\modularcars);
    - the car's unpacked folder (the one its carbin is in), zipped into the work folder (again when a file is newer).
    {car media name: {'zip': its zip, 'audio': the folder with its sound's XMLs or None, 'label': the mod's name}}:
    one car, but for a mod that replaces several."""
    path = os.path.abspath(path)
    label = os.path.splitext(os.path.basename(path.rstrip('\\/')))[0]

    def beside(car_zip):  # ...\cars\<car>.zip: ...\audio\modularcars, when it's there
        up = os.path.dirname(os.path.abspath(car_zip))
        a = os.path.join(os.path.dirname(up), 'audio', 'modularcars')
        return a if os.path.basename(up).lower() == 'cars' and os.path.isdir(a) else None

    if os.path.isfile(path):
        car = zip_car(path)
        if car:
            return {car: {'zip': path, 'audio': beside(path), 'label': label}}
        try:
            z = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            raise SystemExit(f'--source {path}: not a zip')
        with z:
            cars = [i for i in z.infolist() if MOD_CAR.search(norm(i.filename)) and '/_library/' not in norm(i.filename).lower()]
            xmls = [i for i in z.infolist() if MOD_AUDIO.search(norm(i.filename))]
            if not cars:
                raise SystemExit(f'--source {path}: no car in it (a car\'s zip has its carbin at the top; a mod has '
                                 'cars\\<car>.zip in it)')
            dst = os.path.join(cfg['work'], 'sources', label)
            mark = os.path.join(dst, '.taken-from.txt')
            stamp = f'{path} {os.path.getsize(path)} {os.path.getmtime(path)}'
            if not os.path.isfile(mark) or open(mark, encoding='utf-8').read() != stamp:
                for i, sub in [(i, 'cars') for i in cars] + [(i, os.path.join('audio', 'modularcars')) for i in xmls]:
                    out = os.path.join(dst, sub, os.path.basename(norm(i.filename)))
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    with z.open(i) as f, open(out, 'wb') as g:
                        shutil.copyfileobj(f, g)
                open(mark, 'w', encoding='utf-8').write(stamp)
        zips = [os.path.join(dst, 'cars', os.path.basename(norm(i.filename))) for i in cars]
    elif os.path.isdir(path) and glob.glob(os.path.join(glob.escape(path), '*.carbin')):
        files = [os.path.join(d, f) for d, _, fs in os.walk(path) for f in fs]
        dst = os.path.join(cfg['work'], 'sources', os.path.basename(path) + '.zip')
        if not os.path.isfile(dst) or os.path.getmtime(dst) < max(map(os.path.getmtime, files)):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with zipfile.ZipFile(dst + '.new', 'w') as z:
                for f in files:
                    z.write(f, os.path.relpath(f, path))
            os.replace(dst + '.new', dst)
        zips = [dst]
    elif os.path.isdir(path):
        zips = sorted(os.path.join(d, f) for d, _, fs in os.walk(path) for f in fs
                      if os.path.basename(d).lower() == 'cars' and f.lower().endswith('.zip'))
    else:
        raise SystemExit(f'--source {path}: no such file or folder')
    out = {}
    for zp in zips:
        car = zip_car(zp)
        if car:
            out[car] = {'zip': zp, 'audio': beside(zp), 'label': label}
    if not out:
        raise SystemExit(f'--source {path}: no car in it: not a car\'s zip or its unpacked folder (with its carbin), nor '
                         'a mod with cars\\<car>.zip in it')
    return out


def use_game(cfg, game):
    """cfg for a car of another game than FH6 (--game fh5): a Forza Horizon 5 car, from FH5's Content folder
    (converter.ini: fh5). FH5 keeps its cars where FH6 does (media\\cars\\<car>.zip, and the material and texture
    libraries in media\\cars\\_library), so cfg['fh6'] becomes FH5's folder and everything that reads the car's zip or
    a library reads FH5's; FH6's own folder is kept as cfg['fh6_data'] (data6()) for what is still FH6's: a car both
    games have (535 of FH5's 933) has FH6's name, year, price, mechanical rows and engine sound of the same car.
    FH5's own database is encrypted; with a decrypted copy of it there, its rows are put beside FH6's (fh5_db.py)
    and the 398 cars FH6 hasn't got can be made too, on FH5's name, year, price and mechanical rows (their engine
    sound an FH2 engine's). The material map is FH5's (converter.ini: map5, else FH5-to-FH2-material-map.csv beside
    the FH6 map). The car's work folder is <car>--fh5, its pack <its name>-fh5 with source = fh5 in pack.ini: another
    car than FH6's of that name made into a pack. docs/forza-horizon-5.md says what of an FH5 car is and isn't
    converted."""
    game = (game or '').strip().lower()
    if game in ('', 'fh6'):
        return cfg
    if game == 'fm':
        # a Forza Motorsport car: cfg['fh6'] stays FH6's (its libraries and data are used); the car's own zip is
        # found and made readable by use_fm(), once the car is known
        fm = cfg.get('fm') or ''
        if not os.path.isdir(os.path.join(fm, 'media', 'pcfamily', 'cars')):
            raise SystemExit(f'--game fm: Settings (converter.ini): fm = {fm or "(not set)"}: no media\\pcfamily\\cars '
                             'there (Forza Motorsport\'s Content folder: python tools/fh6_car.py setup --fm <folder>)')
        need(cfg, 'fh6')
        # Motorsport's own database, decrypted (media\base\db\gamedb.decrypted.sqlite, or the file FM_DB names): its
        # rows are put beside FH6's in a database in the work folder (fm_db.py), and everything reads that in FH6's
        # place (fh6specs.open_db()'s FH6_DB). With it the cars FH6 hasn't got can be made, on Motorsport's rows in
        # FH6's terms; a car both games have keeps FH6's rows. Without it only those can be made
        own_db = os.environ.get('FM_DB') or os.path.join(fm, 'media', 'base', 'db', 'gamedb.decrypted.sqlite')
        if os.path.isfile(own_db) and not os.environ.get('FH6_DB'):
            import fm_db
            os.environ['FH6_DB'] = fm_db.ensure(
                os.path.join(cfg['fh6'], 'media', 'stripped', 'gamedbRC.sqlite'), own_db,
                os.path.join(cfg['work'], 'sources', 'game-fm', 'fm-beside-fh6.sqlite'), fm_content=fm,
                fh2_db=os.path.join(cfg['fh2'], 'media', 'Stripped', 'gamedbRC.slt'))
        return {**cfg, 'game': 'fm'}
    if game != 'fh5':
        raise SystemExit(f'--game {game}: fh5 (a Forza Horizon 5 car), fm (a Forza Motorsport car) or fh6')
    fh5 = cfg.get('fh5') or ''
    if not os.path.isfile(os.path.join(fh5, 'media', 'cars', '_library', 'Materials.zip')):
        raise SystemExit(f'--game fh5: Settings (converter.ini): fh5 = {fh5 or "(not set)"}: no '
                         'media\\cars\\_library\\Materials.zip there (FH5\'s Content folder: python tools/fh6_car.py '
                         'setup --fh5 <folder>)')
    need(cfg, 'fh6')
    map5 = cfg.get('map5') or os.path.join(os.path.dirname(cfg['map']), 'FH5-to-FH2-material-map.csv')
    if not os.path.isfile(map5):
        raise SystemExit(f'--game fh5: no FH5 material map at {map5} (converter.ini: map5)')
    # FH5's own database, decrypted (media\stripped\gamedbRC.decrypted.sqlite, or the file FH5_DB names): its rows
    # are put beside FH6's in a database in the work folder (fh5_db.py, by fm_db.py's rules), and everything reads
    # that in FH6's place (fh6specs.open_db()'s FH6_DB). With it the cars FH6 hasn't got can be made, on FH5's rows
    # in FH6's terms; a car both games have keeps FH6's rows. Without it only those can be made
    import fh5_db
    own_db = fh5_db.own_db(fh5)
    if own_db and not os.environ.get('FH6_DB'):
        os.environ['FH6_DB'] = fh5_db.ensure(
            os.path.join(cfg['fh6'], 'media', 'stripped', 'gamedbRC.sqlite'), own_db,
            os.path.join(cfg['work'], 'sources', 'game-fh5', 'fh5-beside-fh6.sqlite'), fh5_content=fh5,
            fh2_db=os.path.join(cfg['fh2'], 'media', 'Stripped', 'gamedbRC.slt'))
    return {**cfg, 'game': 'fh5', 'fh6_data': cfg['fh6'], 'fh6': fh5, 'map': map5}


def use_fm(cfg, which):
    """cfg for one Forza Motorsport car (--game fm, after use_game()), and its media name. Motorsport's car zips are
    packed with LZX (zip method 21), which Python's zipfile doesn't read (fmzip.py does), so the car's zip is written
    again as a plain one in the work folder (sources\\game-fm\\<car>.zip: once, and again when the game's zip is
    another) and the car is built from that as a mod car's zip is (cfg['source']): by its own carbin, with its own
    colours, lights and collision hull. cfg['source_game'] says it's the game's car, not a mod (is_mod())."""
    import fmzip
    car = find_car(cfg, which)['media']
    src = os.path.join(game_zips(cfg), car + '.zip')
    dst = os.path.join(cfg['work'], 'sources', 'game-fm', car + '.zip')
    mark = dst + '.taken-from.txt'
    # the reader's version too: a plain zip written by a reader since mended is written again
    stamp = f'{src} {os.path.getsize(src)} {os.path.getmtime(src)} reader {fmzip.READER}'
    if not os.path.isfile(dst) or not os.path.isfile(mark) or open(mark, encoding='utf-8').read() != stamp:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        z = fmzip.open_zip(src)
        with zipfile.ZipFile(dst + '.new', 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as out:
            for i in z.infolist():
                name = norm(i.filename)
                if i.is_dir() or name.startswith('/') or '..' in name.split('/'):
                    continue
                out.writestr(name, z.read(i))
        os.replace(dst + '.new', dst)
        open(mark, 'w', encoding='utf-8').write(stamp)
    return {**cfg, 'source': dst, 'source_audio': None, 'source_label': '', 'source_game': True}, car


def use_source(cfg, path, which=None):
    """cfg with --source's mod car in it, and the FH6 car it's made as (the one it replaces): the car named, else the
    mod's own when it has one car. cfg['source']: the car's zip (fh6_zip()); source_audio: the folder with its sound's
    XMLs or None (audio_plan()); source_label: the mod's name (pack.ini's source =, and its work folder's)."""
    found = source_zip(cfg, path)
    by = {k.lower(): k for k in found}
    if which:
        car = find_car(cfg, which)['media']
        if car.lower() not in by:
            raise SystemExit(f'--source {path}: it replaces {", ".join(found)}, not {car} (a mod car is made as the FH6 '
                             'car it replaces; leave the car out and it\'s the mod\'s)')
        car = by[car.lower()]
    elif len(found) == 1:
        car = next(iter(found))
    else:
        raise SystemExit(f'--source {path}: it replaces {len(found)} cars; name one: ' + ', '.join(sorted(found)))
    s = found[car]
    return {**cfg, 'source': s['zip'], 'source_audio': s['audio'], 'source_label': s['label']}, car


# a calibrated paint with no kind in its name is solid when its flake is this rough or rougher (rough_flake_kind())
SOLID_FLAKE_ROUGHNESS = 0.76

# FH6's bare carbon fibre, as a factory colour's material (fh6_colours.NONPAINT_MAP knows it by its file's name)
CARBON_PAINT6 = r'Game:\Media\cars\_library\materials\_fmnext\carbonfiber\carbonfiber.materialbin'


def stock_car_models(z):
    """(the models an FH6 car's zip draws on the stock car, every model its carbin names), each as the lower-case
    path from scene/ on; two empty sets without a carbin that reads. The stock car: the fixed parts, and of each
    upgradable part the upgrade with `stock` and `parent_stock` both (one in every part of every FH6 car; `stock`
    alone, as stock_models() takes it for FH2's, is also on the stock bumpers of a wide body, the Supra RZ's
    bumperf_k)."""
    import carbin
    stock, named = set(), set()
    try:
        s = read_carbin6(z.read(next(n for n in z.namelist() if n.lower().endswith('.carbin'))))
    except Exception:
        return stock, named

    def add(m, is_stock):
        p = norm(m['path']).lower()
        if '/scene/' in p:
            named.add('scene/' + p.split('/scene/', 1)[1])
            if is_stock:
                stock.add('scene/' + p.split('/scene/', 1)[1])
    for p in s['parts']:
        for m in p['models']:
            add(m, True)
    for u in s['upgradable']:
        ids = {g['id'] for g in u['upgrades'] if g['stock'] and g['parent_stock']}
        for g in u['upgrades']:
            for m in g['models']:
                add(m, g['id'] in ids)
        for of, m in u['shared']:
            add(m, bool(ids & set(of)))
    return stock, named


def bodywork_width(car_zip):
    """How wide an FH6 car's painted bodywork is where its wheels are, in metres: [front, rear], or None. The widest
    its car paint goes (the meshes whose material is named CarPaint... or is a carpaint, car_paint or traffic car
    paint file, or a sticker layer's but for a bumper's) over half a metre ahead of and behind the middle, less on
    a short car (nearer it a body that widens toward the back has its doors: the Challenger Hellcat's front was its
    door, 2.4 cm over its arches), at LOD0, below 0.6 of its height (the arches, not the mirrors: a mod can have its whole body in
    one model, an E38's is all in fenders_a, so models' names and their boxes say little, and a mod's boxes can be
    wrong). The exterior models, its zip's own library's too, that its own carbin draws on the stock car
    (stock_car_models(); the first variants, ..._a, of those it doesn't name, and of all without one), without the
    mirrors, wings and wheels, by model's name or material's, and the suspension's models; their showroom LODs
    (..._a__SLOD) too, by their showroom meshes, as any model whose car paint has no LOD0 (Forza Motorsport's cars
    keep most panels' showroom mesh in a __SLOD model). Each mesh where its bone puts it (a hood, a door and a
    trunk lid are in their hinge's frame)."""
    import numpy as np
    import fh6_model as fm
    pts, skip = [], ('mirror', 'wing', 'wheel', 'spoiler')

    def is_paint(b, stickers, bumper):
        # by its name, or by its file whatever its name: the Zonda Cinque's are car_paint and car_paint2, the WRX STI
        # '11's is paint, a traffic car's TrafficCarpaint or car_paint of trafficcarpaint.materialbin
        # (not a mirror's foot painted as a mesh of the door: the 488 GTB's is carPaint|mirrorbasel_a)
        # A sticker layer (livery_sticker.materialbin) whatever its name too: the #269 Minicab's wide bodywork is
        # bare carbon fibre under layers named Livery_sticker. But not a bumper's of another name: on a time-attack
        # car that is its splitter (the #19 CRX's is 2.47 m wide, its arches 1.85 m)
        name = (fm.meta(b, 'Name') or b'').lower()
        file = norm(fm.fh6_material_path(b) or fm.material_path(b) or '').lower().split('/')[-1]
        sticker = file == 'livery_sticker.materialbin'
        # (car_paint.materialbin is a paint's file too: an M3 GTR mod's whole body is of FH6's
        # _fmnext\trafficvehicle\car_paint.materialbin, named car_paint, and gave no width)
        return (name.startswith(b'carpaint') or file.replace('_', '').startswith('carpaint')
                or file == 'trafficcarpaint.materialbin' or sticker and not bumper) \
            and not any(w.encode() in name for w in skip) and (stickers or not sticker)
    with zipfile.ZipFile(car_zip) as z:
        stock, named = stock_car_models(z)
        stock_names, named_names = ({s.split('/')[-1] for s in group} for group in (stock, named))
        for n in z.namelist():
            low = norm(n).lower()
            # (79 of FH6's 705 cars keep exterior models in their zip's own library, 7 all of them: the Impala SS '64's
            # body is scene/_library/scene/CHE_ImpalaSS_Alt_001/scene/exterior/platform/body_a; 13 more have theirs
            # without the inner scene: the Challenger Hellcat's front wings are
            # scene/_library/scene/DOD_Challenger/exterior/fenders/fenders_a, and unread its front was its doors)
            at = re.match(r'scene/(?:_library/scene/[^/]+/(?:scene/)?)?exterior/', low)
            # (nor the suspension's: the Minicab's rear dampers are named CarPaint_secondary, its only such material
            # behind the middle, and made its rear 0.59 m wide)
            if not at or any(w in low[at.end():] for w in skip + ('suspension',)):
                continue
            # the stock car's models by its carbin (the Acty's fenders_a is a body upgrade's wide arches, the F-150
            # '83 Forza Edition's wide rear is bodycustom_b); a model no carbin names by its letter (the X-Bow GT4's
            # only car paint is in ...livery_a models, which its carbin doesn't have)
            key = low if low in named else low.replace('__slod.modelbin', '.modelbin')
            if key not in stock if key in named else not low.endswith(('_a.modelbin', '_a__slod.modelbin')):
                continue
            # a sticker shell (<part>livery_<x>, a layer of livery_sticker.materialbin named carpaint) counts as the
            # bodywork it lies on, but not one made on a model the stock car doesn't draw: the Top Gear S2000's
            # bodylivery_g is made on body_g, its wide body, and drawn on the stock one too, 7 cm off its rear arches
            shell = re.match(r'(.+)livery_([a-z0-9]+?)(?:__slod)?\.modelbin$', low.split('/')[-1])
            own = shell and f'{shell.group(1)}_{shell.group(2)}.modelbin'
            blobs = fm.read_fh6(z.read(n))
            paint = {fm.blob_id(b) for b in blobs if b['tag'] == 'MatI'
                     and is_paint(b, not (own in named_names and own not in stock_names),
                                  low[at.end():].startswith('bumper'))}
            verbs = {fm.blob_id(b): b['data'] for b in blobs if b['tag'] == 'VerB'}
            layouts = {fm.blob_id(b): fm.read_vlay(b['data']) for b in blobs if b['tag'] == 'VLay'}
            ind = next((b['data'] for b in blobs if b['tag'] == 'IndB'), None)
            if not paint or ind is None:
                continue
            count, _, stride = struct.unpack_from('<IIH', ind, 0)
            idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=count, offset=16).astype(np.int64)
            # (the material of a Mesh 1.8, Forza Motorsport's, is its first int16; of FH6's, the second of four)
            painted = [(m, fm.mesh_17(m['data'], m['ver'])) for m in blobs
                       if m['tag'] == 'Mesh' and tuple(m['ver']) >= (1, 8) and
                       struct.unpack_from('<4h', m['data'], 0)[0 if tuple(m['ver']) == (1, 8) else 1] in paint]
            top = 2 if any(d[4] & 2 for _, d in painted) else 1  # LOD0, or the showroom LOD where there's none (__SLOD)
            # a mesh is in its bone's frame: the body's is the car's, a hood's, a door's or a trunk lid's its hinge's,
            # so each is placed by its bone, of the model's own skeleton (unplaced, the Golf R '22's hood made the
            # car 3.03 m wide, and the '70 Super Bee's hoodLiner_a__SLOD reached 1.1 m below it)
            bones = fm._globals(blobs)
            for m, d in painted:
                v = layouts.get(struct.unpack_from('<I', d, 49)[0])
                if not d[4] & top or not v:
                    continue
                k = next((k for k, e in enumerate(v['elems']) if v['names'][e[0]] == 'POSITION' and e[1] == 0), None)
                ref = k is not None and next((r for r in fm.mesh_refs(d) if r[1] == v['elems'][k][2]), None)
                if not ref:
                    continue
                e = v['elems'][k]
                off = e[4] if e[4] >= 0 else sum(fm.FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
                start, base, used = struct.unpack_from('<3i', d, 25)
                verts = np.unique(idx[start:start + used]) + base + ref[3] // ref[2]
                raw = np.frombuffer(verbs[ref[0]], np.uint8, offset=16).reshape(-1, ref[2])
                xyz = raw[verts, off:off + 6].copy().view('<i2').reshape(-1, 3) / 32767.0
                scale, move = np.frombuffer(m['data'][-32:], '<f4').reshape(2, 4)
                xyz, bone = xyz * scale[:3] + move[:3], struct.unpack_from('<h', d, 2)[0]
                pts.append(xyz @ bones[bone][:3, :3] + bones[bone][3, :3] if 0 <= bone < len(bones) else xyz)
    if not pts:
        return None
    p = np.concatenate(pts)
    low = p[p[:, 1] < p[:, 1].min() + 0.6 * (p[:, 1].max() - p[:, 1].min())]
    # FH6's cars point along +z. An end is the paint over half a metre from the middle (153 of FH6's 705 cars have
    # an end widest within 0.3 m of it, 47 ends by over 3 cm more than at their axle; at 0.7 m the Peel P50 and
    # other short cars lose their arches), or over 0.12 of the paint's length on a car under 4.17 m long (at half a
    # metre the Isetta's and the P50's rears lost 10 cm and more, and the Ariel Atom's 69); all of its half where
    # there is none that far out
    gap, ends = min(0.5, 0.12 * float(p[:, 2].max() - p[:, 2].min())), []
    for half in (low[low[:, 2] > 0], low[low[:, 2] < 0]):
        out = half[np.abs(half[:, 2]) > gap]
        ends.append(out if len(out) else half)
    if not all(len(h) for h in ends):
        return None
    return [round(2 * float(np.abs(h[:, 0]).max()), 4) for h in ends]


def mod_look(cfg, car_id):
    """How a mod car with its own copy of FH6's database (--db) is meant to be seen: fh6specs.mod_look()'s, from the
    rows of the car that copy changes against the game's own; {} without one, or when it changes none of them."""
    if not cfg.get('fh6_db'):
        return {}
    import fh6specs
    return fh6specs.mod_look(fh6_db(cfg), fh6specs.open_db(data6(cfg), game=True), car_id)


def track_wider(cfg, fh6_media):
    """[front, rear] in metres by which a mod car's wheels go out (or in) from the replaced car's, or None. A mod is the
    replaced car to FH6's database, its track too: an M4 GT3 in the M4 CS's place is 16 cm wider across the wings, so
    its wheels sat 8 cm inside the arches each side. Its track follows its bodywork: the replaced car's, plus how much
    wider the mod's painted bodywork is than the game's car's, front and rear (so the wheels sit in its arches as the
    game's car's sit in its own). Nothing under 2 cm, or over 60 (not the same kind of model)."""
    game = os.path.join(cfg['fh6'], 'media', 'cars', fh6_media + '.zip')
    if not cfg.get('source') or not os.path.isfile(game):
        return None
    try:
        mine, theirs = bodywork_width(cfg['source']), bodywork_width(game)
    except (ValueError, KeyError, IndexError, struct.error, zipfile.BadZipFile, SystemExit):
        return None
    if not mine or not theirs:
        return None
    d = [round(a - b, 3) for a, b in zip(mine, theirs)]
    return d if 0.02 <= max(abs(x) for x in d) <= 0.6 else None


def work_name(cfg, fh6_media):
    """A car's folder in the work folder: FH6's media name, and with it the mod's name for a mod car (--source), whose
    files and builds aren't the game's car's. The two are joined by --, not +: the engine sound's tool takes its sound
    sets' folders joined by +, so a + in the work folder's path cut it in two (the E38's sound wasn't made)."""
    label = re.sub(r'[^A-Za-z0-9._-]+', '-', cfg.get('source_label') or '').strip('-.')
    if cfg.get('game'):  # another game's car of the same name (--game fh5): <car>--fh5, a mod of it <car>--fh5-<mod>
        return f'{fh6_media}--{cfg["game"]}' + (f'-{label}' if cfg.get('source') and label else '')
    return f'{fh6_media}--{label}' if cfg.get('source') and label else fh6_media


def same_source(cfg, sec):
    """Whether an installed pack's [car] section is of this build's source: the game's car, or the same mod (pack.ini's
    source =). Another mod of the same FH6 car is another car."""
    mine = cfg.get('source_label') or '' if is_mod(cfg) else ''
    if cfg.get('game'):  # another game's car (--game fh5): pack.ini's source = fh5, or fh5 <the mod's name>
        mine = ' '.join(x for x in (cfg['game'], (cfg.get('source_label') or 'mod') if is_mod(cfg) else None) if x)
    return (sec.get('source') or '').strip().lower() == mine.lower()


def unpack_fh6(cfg, media, dst, log):
    """The FH6 car's zip unpacked into dst (once). Another source's unpack there (the game's car, a mod of it) is
    moved to the work folder's replaced first: its files don't mix with this one's."""
    src = fh6_zip(cfg, media)
    mark = os.path.join(dst, '.unpacked-from.txt')
    stamp = f'{src} {os.path.getsize(src)} {os.path.getmtime(src)}'
    was = open(mark, encoding='utf-8').read() if os.path.isfile(mark) else None
    if was == stamp:
        return
    if was and was.rsplit(' ', 2)[0] != src:
        old = os.path.join(cfg['work'], 'replaced', f'{datetime.datetime.now():%Y%m%d-%H%M%S}-{media}-fh6')
        os.makedirs(os.path.dirname(old), exist_ok=True)
        shutil.move(dst, old)
    log(f'> unpacking {src}')
    with zipfile.ZipFile(src) as z:
        for info in z.infolist():
            name = norm(info.filename)
            if name.startswith('/') or '..' in name.split('/'):
                continue
            path = os.path.join(dst, *name.split('/'))
            if info.is_dir():
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with z.open(info) as f, open(path, 'wb') as g:
                shutil.copyfileobj(f, g)
    open(mark, 'w', encoding='utf-8').write(stamp)


def group_name(group):
    """An FH2 car group's name as pack.ini's group = has it."""
    import fh2_bucket
    return fh2_bucket.FH2[group][0]


MAKER_LOGO = 'maker-logo.png'  # a new maker's badge, in the build's from-game folder (makers.LOGO)


def maker_games(cfg):
    """The games a maker's name and badge are looked for in, the car's own first: (Content folder, kind for
    makers.py). A Forza Motorsport car's are Motorsport's, then FH6's; an FH5 car's FH6's, then FH5's."""
    out = [(cfg['fm'], 'fm')] if cfg.get('game') == 'fm' and cfg.get('fm') else []
    out.append((data6(cfg), 'fh6'))
    if cfg.get('game') == 'fh5':
        out.append((cfg['fh6'], 'fh5'))
    return out


def new_maker(cfg, d6, car_id):
    """What the pack of a car whose maker FH2 hasn't got adds to the game's makers (makers.describe(): its code, the
    Id its row takes, its name, its country), with 'logo': whether a game has a picture of its badge. None when the
    games' files give it no name: the car then stays under its base car's make."""
    import makers
    row = d6.execute('SELECT MakeID FROM Data_Car WHERE Id = ?', (car_id,)).fetchone()
    if not row:
        return None
    games = maker_games(cfg)
    m = makers.describe(fh2_db(cfg), d6, row[0], [makers.game_names(c, k) for c, k in games], games)
    if m:
        m['logo'] = makers.best_logo(games, m['from_id'])[0] is not None
    return m


def maker_logo(cfg, maker, out):
    """The games' picture of a maker's badge (makers.best_logo(): a Horizon game's first, Motorsport's turned for
    FH2's dark menus where it is drawn in black), written as a PNG at `out`: what to say of it, or None when
    there is none. make_car_pack.py fits it to FH2's two logo sizes."""
    import makers
    image, kind, turned = makers.best_logo(maker_games(cfg), maker['from_id'])
    if image is None:
        return None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    image.save(out)
    return {'fm': 'Motorsport', 'fh5': 'FH5'}.get(kind, 'FH6') + '\'s' + (
        ', drawn in black there and turned over for FH2\'s dark menus' if turned else '')


def pack_ini(cfg, p, sound):
    game = {'fm': 'Motorsport', 'fh5': 'Horizon 5'}.get(p.get('game'), 'Horizon 6')
    lines = [f"; {p['short']}, from Forza {game} ({p['fh6']}), on {p['base']}: "
             'made by tools/fh6_car.py.',
             '; The model and data are converted from your own copies of the games.', '',
             '[pack]', f"name = {p['name']}", 'version = 0.1', f"author = {cfg.get('author') or 'FH6 car converter'}", '',
             f"[car {p['media']}]", f"base = {p['base']}", f"name = {p['name']}"] + \
        ([f"id = {p['car_id']}"] if p.get('car_id') else []) + [f"short = {p['short']}",
             f"year = {p['year']}", f"price = {p['price']}"] + ([f"make = {p['make']}"] if p.get('make') else []) + \
        ([f"; a maker FH2 hasn't got: the pack adds it to the game's makers where the platform can name it (2.9.3 "
          "on), else the car is listed under its base car's make",
          f"maker_id = {p['maker']['id']}", f"maker_name = {p['maker']['name']}"] +
         ([f"maker_country = {p['maker']['country']}"] if p['maker'].get('country') is not None else []) +
         ([f"maker_logo = from-game/{MAKER_LOGO}"] if p['maker'].get('logo') else [])
         if p.get('maker') and p.get('make') else []) + [
             'thumbnail = from-game/thumbnail.png', 'model = model',
             f"fh6 = {p['fh6']}"] + ([f"source = {p['source']}"] if p.get('source') else []) + \
        ([f"; the car's Id in the game it came from (platform 2.9.4's car_info: a key the same on every install)",
          f"source_id = {p['fh6_id']}"] if p.get('fh6_id') else []) + \
        ([f"track_wider = {p['track_wider'][0]:g}, {p['track_wider'][1]:g}"] if p.get('track_wider') else []) + \
        ([f"fh6_body = {p['look']['body']}"] if (p.get('look') or {}).get('body') else []) + \
        ([f"fh6_springs = {p['look']['springs'][0]}, {p['look']['springs'][1]}"]
         if (p.get('look') or {}).get('springs') else []) + \
        ([f"engine_name = {p['engine_name']}"] if p.get('engine_name') else []) + \
        ([f"motor_redline = {p['motor_redline']}"] if p.get('motor_redline') else []) + \
        ([f"data = {p['data']}"] if p.get('data') and p['data'].lower() != p['base'].lower() else []) + \
        ([f"group = {group_name(p['group'])}"] if p.get('group') else []) + \
        ([f"kits = {', '.join(str(k['type']) for k in p['kits'])}"] if p.get('kits') else []) + \
        ([f"bodies = {', '.join(str(b['n']) for b in p['bodies'])}"]
         if p.get('bodies') and p.get('carbin') == 'fh6' else []) + \
        ([f"base_kits = {'; '.join(f'{t}: ' + ' '.join(map(str, ns)) for t, ns in p['base_kits'])}"]
         if p.get('base_kits') else [])
    if sound:
        lines += ['; FH6\'s engine sound through SynthWrapper; without it, the stock engine_sound_base',
                  f"engine_sound = {p['media']}_FH6", f"engine_sound_base = {sound}",
                  f"engine_synth = engine-synth/{p['fh6']}.synth"]
    elif p.get('engine_bank'):
        lines += [f"; Forza Motorsport's own engine sound ({p['engine_bank'][2]}) in {p['engine_bank'][3]}'s events: a "
                  'bank of its own (fm_engine_bank.py)',
                  f"engine_sound = {p['engine_bank'][0]}", f"engine_bank = {p['engine_bank'][1]}"]
    elif p.get('sound_alike'):
        lines += [f"; the engine sound of the FH2 car with the engine most like it ({p['sound_alike'][0]})",
                  f"engine_sound = {p['sound_alike'][1]}"]
    return '\n'.join(lines) + '\n'


def fm_sound(cfg, p, src, log):
    """A Forza Motorsport car's own engine sound, as a bank of its own in src\\engine-bank (fm_engine_bank.py):
    (sound name, the bank's path in src, Motorsport's engine, the FH2 sound whose events it's in), or None. The engine
    is the one Motorsport plays for the car with its stock aspiration; the events are those of the FH2 sound the car
    would otherwise get (sound_alike(), else the base car's), with Motorsport's recordings in place of that sound's.
    An electric car keeps FH2's (the Tesla's motor sound has no loops this matches). Needs vgmstream and a key file
    of the user's own (converter.ini: vgmstream, fmkey) to decode the recordings."""
    import fm_engine_bank
    if p.get('electric'):
        return None
    r = fh6_db(cfg).execute('SELECT AspirationTypeId FROM Data_Car WHERE Id = ?', (p['fh6_id'],)).fetchone()
    forced = bool(r and r[0] not in (None, 1, 8))  # 1 natural, 8 none
    engine = fm_engine_bank.car_engine(cfg['fm'], p['fh6'], forced)
    template = (p.get('sound_alike') or [None, None])[1] or base_sound(cfg, p['base'])
    vgm = cfg.get('vgmstream') or ''
    if not engine or not template:
        log('engine sound: ' + (f"no engine of Forza Motorsport's for {p['fh6']} (Audio_cars.json)" if not engine else
                                f"{p['base']} has no sound bank to carry it") + ': the FH2 one most like it')
        return None
    if not os.path.isfile(vgm) or not os.path.isfile(cfg.get('fmkey') or ''):
        log(f"engine sound: Forza Motorsport's ({engine}) needs " +
            ' and '.join(x for x, ok in (('vgmstream to decode it (setup --vgmstream <vgmstream-cli.exe>)', os.path.isfile(vgm)),
                                         ('the key its banks are encrypted with, in a file of your own (setup --fmkey '
                                          '<file>)', os.path.isfile(cfg.get('fmkey') or ''))) if not ok) +
            ': the FH2 one most like it')
        return None
    name = p['media'] + '_FM'
    log(f"> engine sound: Forza Motorsport's {engine} in {template}'s events, as {name} (heard with FH2 Mod "
        f"Platform {'.'.join(map(str, OWN_BANKS_FROM))} or later)")
    try:
        fm_engine_bank.build(cfg['fm'], cfg['fh2'], engine, template, name, os.path.join(src, 'engine-bank'),
                             os.path.join(cfg['work'], 'fm-audio'), vgm, fm_engine_bank.read_key(cfg['fmkey']),
                             log=lambda m: log('    ' + m),
                             grit_amount=fm_engine_bank.grit_setting(cfg.get('fmgrit') or ''))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        log(f"engine sound: Forza Motorsport's {engine} not made ({e}): the FH2 one most like it")
        return None
    return name, f'engine-bank/PG_{name}.bank', engine, template


def sound_alike(cfg, fh6_id, fh6_media, base):
    """(FH2 car, its engine sound's name) for a car without FH6's own sound (SynthWrapper's): None when the base car's
    engine is alike (the same cylinders, layout and aspiration: Data_Car's CylinderID, EngineConfigID,
    AspirationTypeId; displacement within a quarter), as it keeps its own; else the FH2 car whose engine is alike and
    nearest in displacement, class (the kind of car: a 1.0 city car's isn't a 1.1 racer's; FH6's prices say nothing of
    it, its Panda costs 250,000) and year, the same make
    first, whose sound bank FH2 has."""
    d6, d2 = fh6_db(cfg), fh2_db(cfg)
    r = d6.execute('SELECT CylinderID, EngineConfigID, AspirationTypeId, Displacement, ClassID, Year FROM Data_Car '
                   'WHERE Id = ?', (fh6_id,)).fetchone()
    if not r:
        return None
    rows = d2.execute('SELECT c.MediaName, c.Displacement, e.MediaName, c.ClassID, c.Year FROM Data_Car c JOIN '
                      'List_UpgradeEngine u ON u.Ordinal = c.Id AND u.IsStock = 1 JOIN Data_Engine e ON e.EngineID = u.EngineID '
                      'WHERE c.CylinderID = ? AND c.EngineConfigID = ? AND c.AspirationTypeId = ?', r[:3]).fetchall()
    disp6, class6, year6 = r[3] or 0, r[4] or 0, r[5] or 0
    if any(m.lower() == base.lower() and abs((d or 0) - disp6) <= 0.25 * max(disp6, 1) for m, d, *_ in rows):
        return None
    bank = lambda n: os.path.isfile(os.path.join(cfg['fh2'], 'media', 'audio', 'fmodanthem', 'durango', f'PG_{n}.bank'))
    make = fh6_media.split('_')[0].lower()

    def score(m, d, cls, year):
        x = abs((d or 0) - disp6) / 100 + 1.5 * abs((cls or 0) - class6) + 0.02 * abs((year or 0) - year6)
        return x * (0.8 if m.split('_')[0].lower() == make else 1)
    rows = sorted((score(m, d, cls, year), m, e) for m, d, e, cls, year in rows if e and bank(e))
    return (rows[0][1], rows[0][2]) if rows else None


def base_sound(cfg, base):
    """The base car's engine sound bank name (its stock engine's MediaName), when FH2 has its bank."""
    db = fh2_db(cfg)
    r = db.execute('SELECT e.MediaName FROM List_UpgradeEngine u JOIN Data_Engine e ON e.EngineID = u.EngineID '
                   'JOIN Data_Car c ON c.Id = u.Ordinal WHERE c.MediaName = ? COLLATE NOCASE AND u.IsStock = 1', (base,)).fetchone()
    if r and os.path.isfile(os.path.join(cfg['fh2'], 'media', 'audio', 'fmodanthem', 'durango', f'PG_{r[0]}.bank')):
        return r[0]
    return None


BUFFERS = ('IndB', 'VerB', 'MBuf', 'Skin', 'ConB')


_LIBRARY = {}


def library_names(mount):
    """{library archive (textures, materials, ...): its entries, lower case with /} of the game's shared library."""
    if mount not in _LIBRARY:
        out = {}
        for lz in glob.glob(os.path.join(mount, 'media', 'cars', '_library', '*.zip')):
            with zipfile.ZipFile(lz) as z:
                out[os.path.basename(lz)[:-4].lower()] = {norm(n).lower() for n in z.namelist()}
        _LIBRARY[mount] = out
    return _LIBRARY[mount]


LIBRARY_PATH = re.compile(rb'(?i)game:[\\/]+media[\\/]+cars[\\/]+_library[\\/]+[ -~]+?\.(?:swatchbin|modelbin|materialbin|shaderbin|gr2)')


_STOCK_LIB = {}


def stock_library_paths(mount, car):
    """The shared-library paths a stock car's own files name (lower case, /). The stock car loads with them, even
    those the library hasn't got (SUB_Impreza22b_98's carbin names two rotor AO maps under originals\\ that it
    keeps elsewhere), so a pack on it naming them is as the stock car."""
    key = (mount, car.lower())
    if key not in _STOCK_LIB:
        found = set()
        zp = os.path.join(mount, 'media', 'cars', car + '.zip')
        if os.path.isfile(zp):
            with zipfile.ZipFile(zp) as z:
                for n in z.namelist():
                    found |= {norm(m.decode('latin-1')).lower() for m in LIBRARY_PATH.findall(z.read(n))}
        _STOCK_LIB[key] = found
    return _STOCK_LIB[key]


def check_zip(path, mount=None, base=None):
    """What in a car zip's models breaks the rules the game holds them to (each one hung or crashed it once):
    MatI Ids 0..n-1; Modl's mesh, buffer, vertex layout and MatI counts (u16 at 0, 2, 4, 6) as the bundle has;
    every mesh's MatI and vertex layout there; a Mrph blob with damage buffers (MBuf), as every stock model has one; and
    every texture a readable one. [(file, problem)]. With the base car, a library path its stock files name too
    isn't one."""
    import fh6_model as fm
    import swatchbin
    out = []
    lib = library_names(mount) if mount else None
    inherited = stock_library_paths(mount, base) if mount and base else set()
    with zipfile.ZipFile(path) as z:
        have = {norm(x).lower() for x in z.namelist()}
        have |= {norm(os.path.relpath(os.path.join(r, f), path[:-4])).lower()  # the pack's loose files in the car's
                 for r, _, fs in os.walk(path[:-4]) for f in fs}               # folder, read where the zip's are
        for n in z.namelist():
            if n.lower().endswith('.carbin'):  # a model it draws from the car's own folder that the zip hasn't got
                import carbin
                try:
                    s = carbin.read(z.read(n))
                except Exception as e:
                    out.append((n, f'not readable ({e})'))
                    continue
                for _, _, m in carbin.all_models(s):
                    if m['path'].lower().startswith(f"game:\\media\\cars\\{s['media'].lower()}\\") and \
                            own_key(m['path']) + '.modelbin' not in have:
                        out.append((n, f"draws {m['path']}, which the zip hasn't got"))
            if lib is not None:  # a path into the game's shared library that isn't there: the car never finishes loading
                for m in set(LIBRARY_PATH.findall(z.read(n))):
                    sub, _, inner = norm(m.decode('latin-1')).lower().split('/_library/', 1)[1].partition('/')
                    if inner not in lib.get(sub, set()) and norm(m.decode('latin-1')).lower() not in inherited:
                        out.append((n, f'names {m.decode("latin-1")}, which the game\'s library hasn\'t got'))
            if n.lower().endswith('.swatchbin'):  # a texture the game can't read stops it (an empty one crashed it)
                sw = z.read(n)
                try:
                    _, doff, dsize = swatchbin._texture(sw)
                    if doff + dsize > len(sw):
                        out.append((n, f'texture data runs past the file ({doff} + {dsize} > {len(sw)})'))
                except Exception as e:
                    out.append((n, f'not a texture the game can read ({len(sw)} bytes: {e})'))
                continue
            if not n.lower().endswith('.modelbin'):
                continue
            try:
                blobs = fm.read_bundle(z.read(n))[1]
            except Exception as e:
                out.append((n, f'not readable ({e})'))
                continue
            tags = [b['tag'] for b in blobs]
            modl = next((b for b in blobs if b['tag'] == 'Modl'), None)
            if not modl:
                continue
            counts = struct.unpack_from('<4H', modl['data'], 0)
            want = (tags.count('Mesh'), sum(tags.count(t) for t in BUFFERS), tags.count('VLay'), tags.count('MatI'))
            if counts != want:
                out.append((n, f'Modl counts {counts} (mesh, buffer, layout, MatI), the bundle has {want}'))
            # damage buffers want the morph blob: the loader crashed without (the Panda). A Mrph blob without MBufs is
            # fine: 14 stock models have one (AUD_RS5_11 doorSill_a)
            if 'MBuf' in tags and 'Mrph' not in tags:
                out.append((n, 'damage buffers (MBuf) without a Mrph blob'))
            ids = sorted(fm.blob_id(b) for b in blobs if b['tag'] == 'MatI')
            if ids != list(range(len(ids))):
                out.append((n, f'MatI Ids {ids[:6]}..., not 0..{len(ids) - 1}'))
            lays = tags.count('VLay')
            for m in (b for b in blobs if b['tag'] == 'Mesh'):
                mat = struct.unpack_from('<h', m['data'], 0)[0]
                if not -1 <= mat < len(ids):
                    out.append((n, f'a mesh\'s MatI {mat} isn\'t there'))
                    break
                # the mesh's vertex layout: a place in the model's list of them
                if len(m['data']) > 52 and struct.unpack_from('<I', m['data'], 49)[0] >= lays:
                    out.append((n, f'a mesh\'s vertex layout {struct.unpack_from("<I", m["data"], 49)[0]} isn\'t there'))
                    break
    return out


def check_pack(pack, mount=None):
    """check_zip() for each car zip of a built pack, each with its base car from pack.ini: [(model, problem)]."""
    bases = {}
    ini = os.path.join(pack, 'pack.ini')
    if os.path.isfile(ini):
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        try:
            cp.read(ini, encoding='utf-8')
            bases = {sec[4:].lower(): cp[sec].get('base') for sec in cp.sections() if sec.startswith('car ')}
        except configparser.Error:
            pass
    out = []
    for zp in glob.glob(os.path.join(pack, 'media', 'cars', '*.zip')):
        base = bases.get(os.path.basename(zp)[:-4].lower())
        out += [(f'{os.path.basename(zp)}:{m}', why) for m, why in check_zip(zp, mount, base)]
    if mount and os.path.isfile(os.path.join(mount, 'media', 'Stripped', 'gamedbRC.slt')):
        out += contract_problems(pack, mount)
    return out


def contract_problems(pack, mount):
    """FH2's contract for the pack's cars (fh2_contract.py: its files, and its SQL run into a copy of the stock
    database): [(where, problem)] for each rule broken that crashes the game, hangs the car or gives it made-up
    numbers. The look rules are left to the report."""
    import fh2_contract
    r = fh2_contract.run_pack(mount, pack)
    return [(str(where), f'[{sev}] {rule}' + (f': {detail}' if detail not in ('', None) else ''))
            for sev, rule, where, detail in r.found if sev in ('crash', 'hang', 'broken')]


def sound_of(cfg, media):
    """(FH2 car, its stock engine's sound name) for an FH2 car, or exits when FH2 has no such car or sound bank."""
    r = fh2_db(cfg).execute('SELECT c.MediaName, e.MediaName FROM Data_Car c JOIN List_UpgradeEngine u ON u.Ordinal = c.Id '
                            'AND u.IsStock = 1 JOIN Data_Engine e ON e.EngineID = u.EngineID WHERE lower(c.MediaName) = ?',
                            (media.lower(),)).fetchone()
    if not r or not os.path.isfile(os.path.join(cfg['fh2'], 'media', 'audio', 'fmodanthem', 'durango', f'PG_{r[1]}.bank')):
        raise SystemExit(f'--sound {media}: no such FH2 car, or no sound bank for it')
    return list(r)


def make(cfg, which, base=None, media=None, name=None, short=None, price=None, log=print, sound_from=None, data=None,
         pack=None, carbin_from=None, car_id=None, hint=True, motor_redline=None, synth=None, year=None, thumbnail=None):
    """Builds the pack in a new build folder of the work folder: <work>/<FH6 car>/build-<time>/ (pack-src: what it's
    made from; pack: the pack to install; report.txt). car_id: the Id its pack.ini asks for (else car_id()'s). hint:
    end with the command that installs it (import_car() installs it itself). The build folder, or exits.
    A mod car (cfg['source'], use_source()): its folder is <work>/<FH6 car>--<the mod's name>; it's drawn by its own
    carbin unless carbin_from is 'base' (its parts and kits are its own, not the base car's upgrades); name, short and
    year name it (rename()), thumbnail is a picture of it (FH6's is of the car it replaces)."""
    need(cfg, 'fh2', 'fh6', 'map')
    if cfg.get('source'):
        cfg = {**cfg, 'source_name': name or cfg.get('source_name'), 'source_year': year or cfg.get('source_year')}
    if thumbnail and not os.path.isfile(thumbnail):
        raise SystemExit(f'--thumbnail {thumbnail}: no such picture')
    p = plan(cfg, which, base, media, car_id, carbin_from)
    if carbin_from in (None, '', 'fh6', 'base'):
        # its own carbin too where the base car's can't give it its AO maps (settle_carbin())
        p, carbin_from = settle_carbin(cfg, p, which, media, car_id, carbin_from or None)
    rename(p, name, short, year)
    p.update({k: v for k, v in (('price', price), ('pack', pack)) if v})
    if carbin_from not in (None, '', 'fh6', 'base'):
        raise SystemExit(f'--carbin {carbin_from}: fh6 (the FH6 car\'s own) or base (the base car\'s)')
    if carbin_from == 'fh6' or (cfg.get('source') and carbin_from != 'base'):
        p['carbin'] = 'fh6'
    if cfg.get('skeleton'):
        if cfg['skeleton'] != 'fh6' or p.get('carbin') != 'fh6':
            raise SystemExit('--skeleton: only fh6, and only with --carbin fh6 (every model drawn is the converter\'s then)')
        if p.get('base_kits'):
            # the base car's kits it keeps are its own models, made on its skeleton (their meshes on its bones, in
            # their frames: on FH6's, the Silvia '02's kit hood measured 64 cm low): its skeleton stays
            print('skeleton: the base car\'s, as the base car\'s kits it keeps are made on it '
                  '(--skeleton fh6 left out)')
            if p.get('own_corners'):
                # FH6's corner models were planned as the pack's own on FH6's bones, some in place of the base car's
                # model of a corner: the base car's skeleton may have no bone for them, so the car is planned again
                # for that skeleton, on the same base car
                p = plan({**cfg, 'skeleton': None}, which, p['base'], media, car_id, carbin_from)
                rename(p, name, short, year)
                p.update({k: v for k, v in (('price', price), ('pack', pack)) if v})
                p['carbin'] = 'fh6'
        else:
            p['skeleton'] = 'fh6'
    # an electric car's motor redline: --motor-redline, else the installed copy's (a rebuild keeps it)
    if p.get('electric'):
        kept = next((cp[s].get('motor_redline') for _, cp in installed_inis(cfg) for s in cp.sections()
                     if s.lower().startswith('car ') and s[4:].strip().lower() == p['media'].lower()
                     and cp[s].get('motor_redline')), None)
        if motor_redline or kept:
            p['motor_redline'] = int(float(motor_redline or kept))
    elif motor_redline:
        raise SystemExit('--motor-redline: only for an electric car')
    if sound_from:  # the engine sound of an FH2 car chosen for it (when FH6's own isn't made)
        p['sound_alike'] = sound_of(cfg, sound_from)
    if data:  # the mechanical rows' car chosen for it
        have = fh2_media(cfg)
        if data.lower() not in have:
            raise SystemExit(f'--data {data}: no such FH2 car')
        p['data'], p['data_why'] = have[data.lower()], 'chosen'
    car_dir = os.path.join(cfg['work'], work_name(cfg, p['fh6']))
    build = os.path.join(car_dir, 'build-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    src, model = os.path.join(build, 'pack-src'), os.path.join(build, 'pack-src', 'model')
    os.makedirs(model, exist_ok=True)
    lines = []

    def both(s):
        lines.append(s)
        log(s)
    both(show_plan(p))
    json.dump(p, open(os.path.join(build, 'plan.json'), 'w', encoding='utf-8'), indent=1)
    fh6 = os.path.join(car_dir, 'fh6')
    unpack_fh6(cfg, p['fh6'], fh6, both)
    m = Model(cfg, p, fh6, model, both)
    m.donors_ready()
    failed = (m.own_skeleton() if p.get('skeleton') == 'fh6' else []) + m.prefetch(m.parts)
    m.badge_summary()
    if m.own_cb:
        if p.get('slod_models'):  # FH6's showroom LODs in places of their own: for its carbin to draw
            both('> showroom LODs')
            failed += m.prefetch(m.slod_parts)
        if p.get('kit_models'):  # FH6's kit models, and its stock ones the kits replace: for its carbin to draw
            both('> body kit models')
            failed += m.kit_parts()
        if p.get('body_models'):  # FH6's other car bodies' own models (its widebody kits): for its carbin to draw
            both('> body kit models: FH6\'s other car bodies\'')
            failed += m.prefetch(m.body_parts)
        both('> carbin: the FH6 car\'s own')
        failed += m.own_carbin()
    else:
        if p.get('kit_models'):
            both('> body kit models')
            failed += m.kit_parts()
        if p.get('stock_only'):
            both('> carbin: plain parts')
            failed += m.plain_parts()
        failed += m.cage_levels()
        if p.get('kits') or p.get('base_kits'):
            both('> carbin: body kits')
            failed += m.kit_carbin()
        failed += m.paint_lists()
        failed += m.draw_groups()
        failed += m.wheel_places()
    with m.zip:
        if p.get('livery'):
            both('> livery maps')
        failed += (m.ao() + m.ground_ao() + m.physics() + m.lights() + m.colours() + m.masks() + m.damage_masks() + m.wiper_masks() +
                   m.lod_maps() + m.alpha_maps() + m.livery_maps() + m.gauge_maps() + m.lens_maps() + m.pattern_maps() + m.dash() +
                   m.locators() +
                   m.avpins() + m.driver() + m.pivots() + m.wheel_ao() + m.metals())
    os.makedirs(os.path.join(src, 'from-game'), exist_ok=True)
    if p.get('maker'):
        # a maker FH2 hasn't got: its badge for the pack's two logos; without one the maker's row has the base car's
        # maker's, which pack.ini says by leaving maker_logo out
        p['maker']['logo'] = maker_logo(cfg, p['maker'], os.path.join(src, 'from-game', MAKER_LOGO))
        both(f'> maker: {p["maker"]["name"]} ({p["maker"]["code"]}), new to FH2: ' +
             (f'its badge is from-game\\{MAKER_LOGO} ({p["maker"]["logo"]})' if p['maker']['logo'] else
              'the games have no picture of its badge, so its row has the base car\'s maker\'s'))
    if not thumbnail and cfg.get('game') == 'fm' and not is_mod(cfg):
        # a Forza Motorsport car: the game's own picture of it (FH6 has none of a car it hasn't got)
        thumbnail = fm_thumbnail(cfg, p['fh6_id'], os.path.join(src, 'from-game', 'thumbnail-fm.png'))
    if not thumbnail and cfg.get('game') == 'fh5' and not is_mod(cfg):
        # an FH5 car: FH5's own picture of it (FH6's of the same car where FH5 has none)
        thumbnail = fh5_thumbnail(cfg, p['fh6_id'], os.path.join(src, 'from-game', 'thumbnail-fh5.png'))
    if thumbnail:  # a picture of the car's own (a mod car's: FH6's is of the car it replaces)
        from PIL import Image
        try:
            Image.open(thumbnail).convert('RGBA').save(os.path.join(src, 'from-game', 'thumbnail.png'))
            both(f'> thumbnail: {thumbnail}')
        except (OSError, ValueError) as e:
            both(f'> thumbnail: {thumbnail} can\'t be read ({e})')
            failed.append('thumbnail')
    elif not run(both, 'thumbnail', [os.path.join(HERE, 'swatchbin.py'), 'fh6', data6(cfg), str(p['fh6_id']),
                                     os.path.join(src, 'from-game', 'thumbnail.png')]):
        failed.append('thumbnail')
    elif p.get('source') == 'fh5':
        both(f'    an FH5 car: this is FH6\'s picture of {p["fh6"]} (--thumbnail <picture> gives it another)')
    elif p.get('source') == 'fm':
        both(f'    a Forza Motorsport car: this is FH6\'s picture of {p["fh6"]} (--thumbnail <picture> gives it another)')
    elif p.get('source'):
        both(f'    a mod car: this is FH6\'s picture of {p["fh6"]}, the car it replaces (--thumbnail <picture> gives it its own)')
    sound = None
    a = audio_plan(cfg, p['fh6'], synth)
    drop = sorted(k for k in a.get('oneshots') or {} if k != 'avas')  # (--synth 0.8.0: its reverse tone stays)
    if p.get('electric') and drop:
        # an electric motor has no fuel-cut limiter, throttle body, backfire or gear change: FH6 names a limiter and a
        # throttle body for the Ami (they played on its redline and on every lift), none for its Taycan or Nevera
        both('engine sound: an electric car: no ' + ', '.join(drop) + ' one-shots')
        a = dict(a, oneshots={k: v for k, v in a['oneshots'].items() if k == 'avas'})
    if a.get('xml') and not a.get('groups'):  # a sound with no Engine channel (FH6's traffic trucks): none to make
        both('engine sound: none of FH6\'s to make (' + '; '.join(a.get('notes') or []) + ')')
    elif a.get('xml'):
        if a.get('synth'):
            both(f'engine sound: made for SynthWrapper {a["synth"]} or later: an older one plays the car\'s stock sound '
                 '(--synth 0.7.4 makes it for an older one)')
        elif a.get('without'):
            both(f'engine sound: made without FH6\'s turbo, gearbox, cabin and gear lever sounds: {len(a["without"])} of '
                 f'FH6\'s files for them aren\'t decrypted (python tools/fh6_car.py audio {p["fh6"]} --synth '
                 f'{SYNTH_DEFAULT} lists them)')
        done = make_audio(cfg, a, p['fh6'], p.get('redline'), os.path.join(src, 'engine-synth'), both)
        if done is True:
            # the stock sound the pack's SQL names (heard without SynthWrapper; its bank carries the synth): the
            # FH2 engine most like FH6's when the base's isn't alike, else the base car's
            sound = (p.get('sound_alike') or [None, None])[1] or base_sound(cfg, p['base'])
            if not sound:
                failed.append(f'engine sound ({p["base"]} has no sound bank to carry it)')
        else:
            both('engine sound: not made, missing ' + ', '.join(done) + ' (python tools/fh6_car.py audio ' + p['fh6'] +
                 (' --synth ' + a['synth'] if a.get('synth') else '') + ')')
    p.pop('engine_bank', None)
    if not sound and cfg.get('game') == 'fm' and not is_mod(cfg):
        # a Forza Motorsport car: Motorsport's own recordings, in a bank of its own (FH6's way, SynthWrapper's, is
        # for FH6's granular sounds)
        p['engine_bank'] = fm_sound(cfg, p, src, both)
    open(os.path.join(src, 'pack.ini'), 'w', encoding='utf-8', newline='\n').write(pack_ini(cfg, p, sound))
    if plates_on(cfg):
        # the number plate's text, written last: the models that hold a plate's characters are kept without it too
        # (the build's plate-blank), so the text can be changed without converting the car again (fh6_plate.py)
        import fh6_plate
        fh6_plate.write_plates(build, plate_text(cfg), both)
    pack = os.path.join(build, 'pack')
    bad = []
    if not run(both, 'pack', [os.path.join(HERE, 'make_car_pack.py'), cfg['fh2'], src, pack, '--fh6', data6(cfg)]):
        failed.append('the pack (make_car_pack.py)')
    else:
        garage_shots(cfg, src, pack, both)
        bad = check_pack(pack, cfg['fh2'])
        both(f'> checked the models and FH2\'s contract (fh2_contract.py): {len(bad)} problem(s)')
        for m, why in bad:
            both(f'    {m}: {why}')
            failed.append(f'{m}: {why}')
    both('')
    both(f'{len(failed)} failed (the base car\'s stays where a part failed):' if failed else 'all made')
    for f in failed:
        both('  ' + f)
    both(f'Built in {build}' + ('' if 'the pack (make_car_pack.py)' in failed else
                                 f'\nNot installable: the check found {len(bad)} problem(s) above, each of a kind that crashes '
                                 'the game, hangs the car or gives it made-up numbers' if bad else
                                 f'\nInstall: python tools/fh6_car.py install "{pack}"' if hint else ''))
    open(os.path.join(build, 'report.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    json.dump({'failed': failed, 'sound': bool(sound), 'checks': [f'{m}: {why}' for m, why in bad]},
              open(os.path.join(build, 'result.json'), 'w', encoding='utf-8'))
    tools_end()
    return build


def fh2_group(cfg, car):
    """(FH2 car group Id, why): which of FH2's 28 groups (Hypercars, JDM Icons, Group B Monsters...) the car is sorted
    into, by its group in its own game and FH2's own cars most like it (fh2_bucket.py); --group names one instead.
    The group is where the Autoshow files the car and which championships it may enter. A Forza Motorsport car FH6
    hasn't got goes by its Motorsport division; a mod car by the group of the car it replaces and its own year."""
    import fh2_bucket
    if cfg.get('group'):
        group = fh2_bucket.group_id(cfg['group'])
        if group is None:
            raise SystemExit(f"--group {cfg['group']}: not one of FH2's car groups: " +
                             ', '.join(n for n, _ in fh2_bucket.FH2.values()))
        return group, "as picked (the page's Car group box, or --group)"
    fm = None
    if cfg.get('game') == 'fm':
        own = os.environ.get('FM_DB') or os.path.join(cfg.get('fm') or '', 'media', 'base', 'db',
                                                      'gamedb.decrypted.sqlite')
        if os.path.isfile(own):
            fm = sqlite3.connect('file:' + own.replace('\\', '/') + '?mode=ro&immutable=1', uri=True)
    found = fh2_bucket.source_car(fh6_db(cfg), car['id'], fm)
    if not found:
        return None, ''
    kind, source, division = found
    if cfg.get('source_year'):
        kind['year'] = int(cfg['source_year'])
    return fh2_bucket.pick(fh2_bucket.fh2_cars(fh2_db(cfg)), kind, source, division, own=not is_mod(cfg))


def garage_shots(cfg, src, pack, say):
    """The cameras of the car's two pictures in MY CARS (its garage shots), worked out from the built pack and put in
    its pack.ini and the source's (garage_camera_big, garage_camera_small: garage_cam.py). The game has one usual
    camera for every car it has no line for, placed for a car about 4.5 m long, so a pack's truck or bus showed its
    cab and a wheel; the platform adds a pack's lines to the game's list. A car that can't be placed keeps the usual
    camera, which is said: never a failure of the build."""
    try:
        import garage_cam
        found, left = garage_cam.pack_cameras(cfg['fh2'], pack)
        for car, cams, size, before in found:
            for ini in (os.path.join(pack, 'pack.ini'), os.path.join(src, 'pack.ini')):
                garage_cam.write_ini(ini, car, cams)
            say('> garage shots: ' + garage_cam.said(car, cams, size, before))
        for note in left:
            say(f"> garage shots: {note}; it keeps the game's usual camera")
    except Exception as e:  # noqa: BLE001 - the pack is whole without them
        say(f"> garage shots: not worked out ({type(e).__name__}: {e}); the car keeps the game's usual camera")


# ----------------------------------------------------------------------------------------------------------- install

# the game's processes for game_running(): FH2 itself or Azimuth (its launcher), not a copy of azimuth.exe a test
# harness runs from a _scratch folder (the platform's db tests relaunch theirs every few seconds); one that has only
# just started can report no path yet, so it's looked at again 2 s later
GAME_PS = ("$f = { @(Get-Process -ErrorAction SilentlyContinue | Where-Object { ($_.ProcessName -match '^forza_durango' "
           "-or $_.ProcessName -eq 'azimuth') -and ($_.Path -notlike '*\\_scratch\\*') }) }; $g = & $f; "
           "if ($g | Where-Object { -not $_.Path }) { Start-Sleep -Seconds 2; $g = & $f }; @($g).Count")


def game_running():
    try:
        out = subprocess.run(['powershell.exe', '-NoProfile', '-Command', GAME_PS], capture_output=True, text=True,
                             errors='replace', timeout=60).stdout.strip()
        return int(out.splitlines()[-1]) > 0
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        pass
    try:
        out = subprocess.run(['tasklist'], capture_output=True, text=True, errors='replace').stdout.lower()
    except OSError:
        return False
    # FH2 itself, or Azimuth (its launcher): not every program with "forza" in its name (ForzaCryptoTool)
    return 'forza_durango' in out or 'azimuth.exe' in out


SW_RENAMES = (0, 7, 0)  # the first SynthWrapper that gives a car pack's car its own engine sound (it renames it)
SW_RENAMES_MOTOR = (0, 7, 2)  # ... and an electric one's (it renames the motor's sound name too)
SW_PARTS = (0, 8, 0)  # ... and a sound made with --synth 0.8.0 (an older one refuses its manifest)


def pack_electric(pack):
    """Whether a built pack's car is electric (its SQL gives it a motor: fh6specs.motor_sql())."""
    return any('INSERT INTO Data_Motor' in open(f, encoding='utf-8', errors='replace').read()
               for f in glob.glob(os.path.join(pack, '*.sql')))


def pack_synth_parts(pack):
    """Whether a built pack's sound was made with --synth 0.8.0: its manifest has a line an older SynthWrapper refuses."""
    new = re.compile(r'(control|shiftcurve|bov|cbov|gearin|gearout|avas)\s|'
                     r'channel\s+(CSC|Turbo|Transmission|InternalL|InternalR)\s*$')
    return any(new.match(line) for f in glob.glob(os.path.join(pack, 'engine-synth', '*.synth'))
               for line in open(f, encoding='utf-8', errors='replace'))


def version_tuple(v):
    return tuple(int(x) for x in v.split('.')) if v else (0,)


def synthwrapper_version(path):
    """The version a SynthWrapper.dll gives itself (its 0.x.y string), or None."""
    try:
        data = open(path, 'rb').read()
    except OSError:
        return None
    found = {m.group(1).decode() for m in re.finditer(rb'(?<![\w.])(0\.\d{1,3}\.\d{1,3})\x00', data)}
    return max(found, key=version_tuple) if found else None


OWN_BANKS_FROM = (2, 9, 2)  # the FH2 Mod Platform release that plays a pack's own engine sound bank


def platform_plays_own_banks(azimuth):
    """[(DLL name, its version or None, whether it plays a pack's own engine sound bank)] for each FH2 Mod Platform DLL
    next to azimuth.exe (DWrite.dll, d3dcompiler_47.dll: which of the two Azimuth loads depends on its version). The
    platform adds a pack bank's event paths to the game's list of them from 2.9.2; a build says so by its own log
    text ("sound path(s) added"), which tells a test build from the release whose number it has, and a later release
    by its number. Empty when neither file is the platform."""
    out = []
    for name in ('DWrite.dll', 'd3dcompiler_47.dll'):
        try:
            data = open(os.path.join(azimuth or '', name), 'rb').read()
        except OSError:
            continue
        m = re.search(rb'FH2 Mod Platform (\d{1,3}\.\d{1,3}\.\d{1,3}) \(', data)
        if not m and b'fh2mod_init' not in data:
            continue  # Windows' own, or another proxy
        version = m.group(1).decode() if m else None
        out.append((name, version, b'sound path(s) added' in data or version_tuple(version) > OWN_BANKS_FROM))
    return out


def own_bank_note(pack, azimuth):
    """What to tell the user when a pack has an engine sound bank of its own and the platform in the Azimuth folder
    is too old to play it (or can't be told), else None."""
    import fh2_contract
    sounds = sorted(fh2_contract.own_sounds(pack))
    if not sounds:
        return None
    found = platform_plays_own_banks(azimuth)
    old = [(n, v) for n, v, ok in found if not ok]
    if found and not old:
        return None
    need_it = '.'.join(map(str, OWN_BANKS_FROM))
    what = f"The pack has an engine sound bank of its own (PG_{sounds[0]}.bank" + (f' and {len(sounds) - 1} more' if len(sounds) > 1 else '') + ')'
    if not found:
        return (f'{what}: it is heard with FH2 Mod Platform {need_it} or later. No platform DLL was found next to '
                f'azimuth.exe in {azimuth} to check.')
    return (f'{what}, and the FH2 Mod Platform there is too old to play it (' +
            ', '.join(f'{n} is {"an earlier build of " + v if v == need_it else v or "a build without a version"}'
                      for n, v in old) +
            f'): the car is silent until the platform is {need_it} or later. The car and everything else about it work.')


def pack_folder(pack):
    """The folder a built pack goes in, in <Azimuth>\\fh2-cars: the name its plan gave it (a build's pack), else its
    own folder's."""
    plan_json = os.path.join(os.path.dirname(os.path.abspath(pack)), 'plan.json')
    return json.load(open(plan_json, encoding='utf-8'))['pack'] if os.path.isfile(plan_json) else \
        os.path.basename(os.path.abspath(pack))


def pack_upgrades(mount, pack):
    """{car media name (lower case): {(upgrade table, Id % 1000)}}: the upgrades a pack gives each of its cars, from
    its SQL run into a copy of the stock database as the platform runs it (fh2_contract.merged_db). Every upgrade row
    of a car is car Id x 1000 + n, its engine's and drivetrain's parts too (a pack's engine and drivetrain take the
    car's Id), as in all of FH2's own tables."""
    import tempfile
    import fh2_contract
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        db, ids, _ = fh2_contract.merged_db(mount, pack, tmp)
        try:
            tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND "
                                               "name LIKE 'List_Upgrade%'")]
            for media, cid in ids.items():
                out[media.lower()] = {(t, i % 1000) for t in tables
                                      for (i,) in db.execute(f'SELECT Id FROM [{t}] WHERE Id / 1000 = ?', (cid,))}
        finally:
            db.close()
    return out


def replace_changes(cfg, pack, azimuth):
    """What installing a built pack would break, against what <Azimuth>\\fh2-cars has: ([another pack that adds one of
    its cars], [what a save loses from the copy it replaces: a car, a car's Id, upgrades]). A save holds a car's Id
    and the Ids of the upgrades fitted to it."""
    folder = pack_folder(pack)
    new = read_ini(os.path.join(pack, 'pack.ini'))
    new_cars = {s[4:].strip().lower(): s[4:].strip() for s in new.sections() if s.lower().startswith('car ')} if new else {}
    clash, losses = [], []
    for ini in sorted(glob.glob(os.path.join(azimuth, 'fh2-cars', '*', 'pack.ini'))):
        there = os.path.basename(os.path.dirname(ini))
        cp = read_ini(ini)
        if there.lower() == folder.lower() or not cp:
            continue
        for s in cp.sections():
            if s.lower().startswith('car ') and s[4:].strip().lower() in new_cars:
                clash.append(f'{there} adds {s[4:].strip()} too (two packs can\'t add one car): build it into that '
                             f'folder (--pack {there}), or take that pack out first')
    old_dir = os.path.join(azimuth, 'fh2-cars', folder)
    old = read_ini(os.path.join(old_dir, 'pack.ini')) if os.path.isfile(os.path.join(old_dir, 'pack.ini')) else None
    if not old:
        return clash, losses
    both = []
    for s in old.sections():
        if not s.lower().startswith('car '):
            continue
        m = s[4:].strip()
        if m.lower() not in new_cars:
            losses.append(f'{m}: the installed copy adds it, the new one doesn\'t (a save that has it loses the car: '
                          'sell it first)')
            continue
        both.append(m.lower())
        a, b = (old[s].get('id') or '').strip(), (ini_car(new, m).get('id') or '').strip()
        if a and a != b:
            losses.append(f'{m}: its car Id changes from {a} to {b or "one the platform picks"} (a save knows it as {a}: '
                          f'build it with --id {a})')
    if both:
        up_old, up_new = pack_upgrades(cfg['fh2'], old_dir), pack_upgrades(cfg['fh2'], pack)
        for m in both:
            gone = sorted(up_old.get(m, set()) - up_new.get(m, set()))
            if gone:
                by = collections.defaultdict(list)
                for t, n in gone:
                    by[t[len('List_Upgrade'):]].append(n)
                losses.append(f'{new_cars[m]}: {len(gone)} upgrade(s) of the installed copy aren\'t in the new one: ' +
                              '; '.join(f'{t} {", ".join(map(str, ns))}' for t, ns in sorted(by.items())) +
                              ' (where any of them is fitted, fit its stock part in the game first)')
    return clash, losses


def dll_exports(path):
    """The names a DLL exports (its PE export table), or () when it can't be read as one."""
    try:
        d = open(path, 'rb').read()
        pe = struct.unpack_from('<I', d, 0x3C)[0]
        if d[:2] != b'MZ' or d[pe:pe + 4] != b'PE\0\0':
            return ()
        nsec, optsize = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
        opt = pe + 24
        dirs = opt + (112 if struct.unpack_from('<H', d, opt)[0] == 0x20B else 96)
        rva = struct.unpack_from('<I', d, dirs)[0]
        secs = [struct.unpack_from('<IIII', d, opt + optsize + 40 * i + 8) for i in range(nsec)]

        def at(r):  # file offset of an RVA
            for vsize, va, rsize, raw in secs:
                if va <= r < va + max(vsize, rsize):
                    return raw + r - va
            raise ValueError(r)
        if not rva:
            return ()
        e = at(rva)
        n, names = struct.unpack_from('<I', d, e + 24)[0], at(struct.unpack_from('<I', d, e + 32)[0])
        out = []
        for i in range(n):
            p = at(struct.unpack_from('<I', d, names + 4 * i)[0])
            out.append(d[p:d.index(b'\0', p)].decode('latin-1'))
        return out
    except (OSError, struct.error, ValueError, IndexError):
        return ()


def extra_options_here(azimuth):
    """Whether Extra Options loads in this Azimuth folder: a DLL next to azimuth.exe exporting Fh2TweaksStatus (as
    the platform recognises it). azimuth.exe imports WINMM.dll (and DWrite.dll, the platform) by name, so only the
    copy next to it loads: a winmm.dll in its mods folder is never loaded. By the export table, not the name's bytes:
    the platform's own DLL has those, as it looks the export up."""
    for f in glob.glob(os.path.join(azimuth or '', '*.dll')):
        if 'Fh2TweaksStatus' in dll_exports(f):
            return True
    return False


def platform_reads_packs_with_eo(azimuth):
    """Whether the platform there read fh2-cars with Extra Options loaded, by its last session's platform.log ("Extra
    Options is here" and car packs read, not "aren't read: Extra Options is loaded"): then an Extra Options copy of a
    pack would put each car in the game twice. None when the log can't tell (no log, or a start without Extra
    Options)."""
    try:
        text = open(os.path.join(azimuth, 'fh2-mods', 'platform.log'), encoding='utf-8', errors='replace').read()
    except OSError:
        return None
    if 'Extra Options is here' not in text:
        return None
    if "aren't read: Extra Options is loaded" in text:
        return False
    return bool(re.search(r'car packs: \d+ pack\(s\) in ', text))


def eo_export(cfg, installed, azimuth, log=print):
    """An installed pack (<Azimuth>\\fh2-cars\\<folder>) as an Extra Options mod, <Azimuth>\\mods\\Forza Horizon
    2\\<folder> (eo_mod.py): an older one moved to the work folder first; checked by Extra Options' rules, and moved
    away again when the check fails. Each car keeps the Id the platform gave it there (platform-car-ids.txt);
    SynthWrapper's engine sound when it's installed. [problems]."""
    import eo_mod
    folder = os.path.basename(os.path.normpath(installed))
    out = os.path.join(azimuth, eo_mod.MOD_FOLDER, folder)
    if platform_reads_packs_with_eo(azimuth):
        log(f'Extra Options: {folder} not written: the platform there reads fh2-cars with Extra Options loaded '
            '(platform.log), so a copy would put its cars in the game twice')
        return ['the platform reads the packs with Extra Options loaded']
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    if os.path.exists(out):
        old = os.path.join(cfg['work'], 'replaced', f'{stamp}-eo-{folder}')
        os.makedirs(os.path.dirname(old), exist_ok=True)
        shutil.move(out, old)
        log(f'Extra Options: the mod already there moved to {old}')
    ids = eo_mod.platform_ids(os.path.join(azimuth, 'fh2-mods', 'platform-car-ids.txt'))
    synth = os.path.isfile(os.path.join(azimuth, 'fh2-mods', 'SynthWrapper.dll'))
    try:
        bad = eo_mod.export(installed, out, cfg['fh2'], ids, synth, log=log) or \
            eo_mod.check(out, installed, cfg['fh2'], ids, synth)
    except (OSError, ValueError, KeyError, sqlite3.Error) as e:
        bad = [f'{type(e).__name__}: {e}']
    if bad:
        if os.path.exists(out):
            failed = os.path.join(cfg['work'], 'replaced', f'{stamp}-eo-failed-{folder}')
            shutil.move(out, failed)
            log(f'Extra Options: {folder} not written (the attempt is in {failed}):')
        else:
            log(f'Extra Options: {folder} not written:')
        for b in bad:
            log('  ' + b)
        return bad
    log(f'Extra Options: {folder} is its mod too: {out} (checked: its rows give the pack\'s database)')
    return []


def install(cfg, pack, azimuth=None, log=print, anyway=False, replace=False, update_synthwrapper=False, eo=False):
    """Copies a built pack into <Azimuth>\\fh2-cars (an older copy of it is moved to the work folder first), after a
    backup of the saves; and SynthWrapper when the pack has an engine sound and the folder hasn't got it (or, with
    update_synthwrapper, has an older one than the DLL setting's). Refuses a pack whose models break a rule the game
    holds them to (check_pack), unless anyway; one another installed pack adds a car of; and one that takes from a
    save what the copy it replaces gave it (replace_changes()), unless replace. With eo, where Extra Options is
    installed, also as its mod (eo_export()); without it, a note that the car won't show there. The folder it's
    installed as."""
    azimuth = azimuth or cfg['azimuth']
    if not os.path.isfile(os.path.join(pack, 'pack.ini')):
        raise SystemExit(f'{pack}: not a built pack (no pack.ini)')
    bad = check_pack(pack, cfg['fh2'])
    if bad and not anyway:
        raise SystemExit(f'{pack}: not installed: the check found {len(bad)} problem(s), each of a kind that crashes '
                         'the game, hangs the car or gives it made-up numbers:\n' + '\n'.join(f'  {m}: {why}' for m, why in bad) +
                         '\n(install it all the same with --anyway yes)')
    if not os.path.isdir(os.path.join(azimuth, 'fh2-mods')):
        raise SystemExit(f'{azimuth}: no fh2-mods folder (is the FH2 Mod Platform installed there?)')
    clash, losses = replace_changes(cfg, pack, azimuth)
    if clash:
        raise SystemExit(f'{pack}: not installed:\n' + '\n'.join('  ' + c for c in clash))
    if losses and not replace:
        raise SystemExit(f'{pack}: not installed: it replaces {os.path.join(azimuth, "fh2-cars", pack_folder(pack))}, and a '
                         'save that has its car would lose by it:\n' + '\n'.join('  ' + x for x in losses) +
                         '\nOnce the save is ready for it, install it with --replace yes.')
    if losses:
        log('Replacing the installed copy all the same (--replace yes):\n' + '\n'.join('  ' + x for x in losses))
    if game_running():
        raise SystemExit('The game is running: quit it first.')
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    saves = os.path.join(azimuth, 'data', 'titles', '1A96545B', 'saves')
    if os.path.isdir(saves):
        backup = os.path.join(cfg['work'], 'save-backups', stamp)
        shutil.copytree(saves, backup)
        log(f'saves backed up to {backup}')
    folder_name = pack_folder(pack)
    dst = os.path.join(azimuth, 'fh2-cars', folder_name)
    if os.path.exists(dst):
        old = os.path.join(cfg['work'], 'replaced', f'{stamp}-{folder_name}')
        os.makedirs(os.path.dirname(old), exist_ok=True)
        shutil.move(dst, old)
        log(f'the copy already there moved to {old}')
    shutil.copytree(pack, dst)
    log(f'installed as {dst}')
    note = own_bank_note(dst, azimuth)
    if note:
        log(note)
    if os.path.isdir(os.path.join(pack, 'engine-synth')):
        mods = os.path.join(azimuth, 'fh2-mods')
        dll = os.path.join(mods, 'SynthWrapper.dll')
        if os.path.isfile(dll):
            have = synthwrapper_version(dll)
            avail = synthwrapper_version(cfg['synthwrapper']) if cfg['synthwrapper'] else None
            newer = bool(avail) and version_tuple(avail) > version_tuple(have)
            if update_synthwrapper and newer:
                old = os.path.join(cfg['work'], 'replaced', f'{stamp}-SynthWrapper-{have or "unknown"}.dll')
                os.makedirs(os.path.dirname(old), exist_ok=True)
                shutil.move(dll, old)
                shutil.copyfile(cfg['synthwrapper'], dll)
                log(f'SynthWrapper {have or "(its version unknown)"} updated to {avail} (the old DLL moved to {old}; its '
                    'settings kept)')
            else:
                log(f'SynthWrapper {have or "(its version unknown)"} is installed already' +
                    (f'; {avail} is built (--synthwrapper update installs it)' if newer else ''))
                wanted = SW_PARTS if pack_synth_parts(pack) else SW_RENAMES_MOTOR if pack_electric(pack) else SW_RENAMES
                if version_tuple(have) < wanted:
                    log(f'  it plays this car pack\'s own sound only from {".".join(map(str, wanted))}: until then the car '
                        'plays its stock sound' + (' (--synthwrapper update installs the newer one)' if newer else ''))
        elif cfg['synthwrapper'] and os.path.isfile(cfg['synthwrapper']):
            shutil.copyfile(cfg['synthwrapper'], os.path.join(mods, 'SynthWrapper.dll'))
            ini = next((p for p in (os.path.join(os.path.dirname(cfg['synthwrapper']), 'SynthWrapper.ini'),
                                    os.path.join(os.path.dirname(cfg['synthwrapper']), 'SynthWrapper', 'SynthWrapper.ini'),
                                    os.path.join(os.path.dirname(cfg['synthwrapper']), '..', 'ini', 'SynthWrapper.ini'))
                        if os.path.isfile(p)), None)
            if ini:
                os.makedirs(os.path.join(mods, 'SynthWrapper'), exist_ok=True)
                if not os.path.isfile(os.path.join(mods, 'SynthWrapper', 'SynthWrapper.ini')):
                    shutil.copyfile(ini, os.path.join(mods, 'SynthWrapper', 'SynthWrapper.ini'))
            log('SynthWrapper installed (the engine sound mod)')
        else:
            log('The pack has an engine sound, but SynthWrapper isn\'t installed and its DLL isn\'t set: '
                'the car keeps its base car\'s sound until it is.')
    if extra_options_here(azimuth):
        if eo:
            eo_export(cfg, dst, azimuth, log)
        elif platform_reads_packs_with_eo(azimuth):
            log('Extra Options is installed here, and the platform there reads fh2-cars with it loaded (platform.log)')
        else:
            # opt-in for now: the platform may load packs under Extra Options itself (2.9.0), and a car in both
            # would clash on its Id
            log('Extra Options is installed here: the platform doesn\'t read fh2-cars with it loaded, so the car shows '
                'only without it (--eo yes also writes it as an Extra Options mod)')
    return dst


# ------------------------------------------------------------------------------------------------------------ import

def import_car(cfg, which, azimuth=None, log=print, install_it=True, replace=False, anyway=False,
               update_synthwrapper=False, **make_opts):
    """An FH6 car into the game in one command: make() it (with FH6's engine sound when its files are decrypted), check
    it and install() it. Not installed: a build with a failed part or a problem the check finds (unless anyway), or one
    that takes from a save what the installed copy gave it (install() refuses it unless replace). make_opts: make()'s.
    (the build folder, the folder it's installed as or None)."""
    need(cfg, 'fh2', 'fh6', 'map', 'work')
    car = find_car(cfg, which)
    azimuth = azimuth or cfg['azimuth']
    cfg = {**cfg, 'azimuth': azimuth}  # where plan() looks for an installed copy (its name, folder and car Id)
    log(f"{short_with_year(car['short'], car['year'])}: FH6's {car['media']} (car {car['id']})" +
        (' as Forza Motorsport has it: the pack adds Motorsport\'s car' if cfg.get('game') == 'fm' and not is_mod(cfg) else
         f' with a mod car in its place ({cfg.get("source_label")}): the pack adds the mod\'s car' if cfg.get('source')
         else ' (FH2 has it too: the pack adds a second one)' if car['in_fh2'] else ''))
    if install_it:
        if not azimuth or not os.path.isdir(os.path.join(azimuth, 'fh2-mods')):
            raise SystemExit(f'{azimuth or "The Azimuth folder (setup --azimuth)"}: no fh2-mods folder (is the FH2 Mod '
                             'Platform installed there?). To build it only: --install no')
        if game_running():
            raise SystemExit('The game is running: quit it first (the install needs it closed). To build it only: '
                             '--install no')
    # the engine sound it will have: FH6's through SynthWrapper, else a stock FH2 one (make() picks it)
    a = audio_plan(cfg, car['media'], make_opts.get('synth'))
    missing = [s for s, d in a['sets'].items() if not d] + [k for k, (_, w) in a['oneshots'].items() if not w]
    if not a.get('groups'):
        log('engine sound: FH6 has none of its own to convert (' + '; '.join(a.get('notes') or []) + '): an FH2 car\'s')
    elif missing:
        log(f'engine sound: {len(missing)} of FH6\'s files for it aren\'t decrypted (python tools/fh6_car.py audio '
            f'{car["media"]}' + (' --synth ' + a['synth'] if a.get('synth') else '') +
            ' lists them): it gets an FH2 car\'s until they are')
    else:
        dll = os.path.join(azimuth, 'fh2-mods', 'SynthWrapper.dll') if azimuth else ''
        have = synthwrapper_version(dll) if dll and os.path.isfile(dll) else None
        avail = synthwrapper_version(cfg['synthwrapper']) if cfg['synthwrapper'] and os.path.isfile(cfg['synthwrapper']) \
            else None
        sw = avail if avail and (not have or update_synthwrapper and version_tuple(avail) > version_tuple(have)) else have
        wanted = SW_RENAMES_MOTOR if car['id'] not in stock_engines(fh6_db(cfg)) else SW_RENAMES  # an electric car's: 0.7.2
        if a.get('synth'):  # --synth 0.8.0: an older SynthWrapper refuses its manifest
            wanted = SW_PARTS
        if sw and version_tuple(sw) >= wanted:
            log(f'engine sound: FH6\'s, through SynthWrapper {sw}' + ('' if sw == have else ' (installed with the car)'))
        elif sw:
            log(f'engine sound: FH6\'s is made, but SynthWrapper {sw} plays this car\'s own sound only from '
                f'{".".join(map(str, wanted))}: the car plays its stock sound until it\'s updated' +
                (f' (--synthwrapper update installs {avail})' if avail and version_tuple(avail) >= wanted else ''))
        else:
            log('engine sound: FH6\'s is made, but SynthWrapper isn\'t installed and its DLL isn\'t set (setup '
                '--synthwrapper <SynthWrapper.dll>): the car plays its stock sound until it is')
    build = make(cfg, car['media'], log=log, hint=False, **make_opts)
    pack = os.path.join(build, 'pack')
    res = json.load(open(os.path.join(build, 'result.json'), encoding='utf-8'))
    checks = res.get('checks') or []
    failed = [f for f in res.get('failed') or [] if f not in checks]
    if not os.path.isfile(os.path.join(pack, 'pack.ini')):
        raise SystemExit(f'Not built: the pack step failed ({os.path.join(build, "report.txt")})')
    if not install_it:
        log(f'Not installed (--install no). To install it: python tools/fh6_car.py install "{pack}"')
        return build, None
    if (checks or failed) and not anyway:
        why = ([f'{len(checks)} problem(s) of a kind that crashes the game, hangs the car or gives it made-up numbers']
               if checks else []) + ([f'{len(failed)} part(s) not made (the base car\'s stays there)'] if failed else [])
        raise SystemExit('Not installed: ' + ' and '.join(why) + ', listed above. To install it as it is: python '
                         f'tools/fh6_car.py install "{pack}"' + (' --anyway yes' if checks else ''))
    dst = install(cfg, pack, azimuth, log, anyway=anyway, replace=replace, update_synthwrapper=update_synthwrapper)
    cp = read_ini(os.path.join(dst, 'pack.ini'))
    log('')
    for s in cp.sections() if cp else []:
        if s.lower().startswith('car '):
            c = cp[s]
            log(f"Imported {c.get('name') or s[4:].strip()} as {s[4:].strip()} on {c.get('base')}, " +
                (f"car Id {c['id']}" if c.get('id') else 'its car Id the platform\'s'))
            log('  engine sound: ' + (f"FH6's through SynthWrapper; without it, {c.get('engine_sound_base')}'s"
                                      if c.get('engine_synth') else f"{c['engine_sound']}'s" if c.get('engine_sound')
                                      else f"{c.get('base')}'s"))
    log(f'In {dst}: the platform adds it when the game starts.')
    return build, dst


# ------------------------------------------------------------------------------------------------------------- main

def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    cfg = load_config()
    opts, rest = {}, []
    it = iter(args[1:])
    for a in it:
        if a.startswith('--'):
            opts[a[2:]] = next(it, '')
        else:
            rest.append(a)
    verb = args[0]
    if opts.get('db'):
        # a mod car's own copy of FH6's database: every read of FH6's goes to it, this tool's and the ones it runs
        # (fh6specs.open_db()'s FH6_DB), and plan() makes the car as its changed rows say (mod_look())
        if not os.path.isfile(opts['db']):
            sys.exit(f'--db: no {opts["db"]}')
        cfg['fh6_db'] = os.environ['FH6_DB'] = os.path.abspath(opts['db'])
    if opts.get('game') and verb in ('list', 'bases', 'plan', 'audio', 'make', 'import'):
        cfg = use_game(cfg, opts['game'])  # an FH5 car: FH5's files, FH6's data of the same car
    if opts.get('source') and verb in ('bases', 'plan', 'audio', 'make', 'import'):
        # a mod car: its files in place of the game's, made as the FH6 car it replaces (named, or the mod's own)
        need(cfg, 'fh6')
        cfg, car = use_source(cfg, opts['source'], ' '.join(rest) if verb == 'import' else rest[0] if rest else None)
        cfg.update(source_name=opts.get('name'), source_year=opts.get('year'))
        rest = [car]
    elif cfg.get('game') == 'fm' and rest and verb in ('bases', 'plan', 'audio', 'make', 'import'):
        # a Forza Motorsport car: the game's own zip, written again as one the tools read
        cfg, car = use_fm(cfg, ' '.join(rest) if verb == 'import' else rest[0])
        rest = [car]
    if verb in ('bases', 'plan', 'audio', 'make') and not rest:
        sys.exit(__doc__)
    if opts.get('skeleton'):
        cfg['skeleton'] = opts['skeleton']
    if opts.get('group') and verb in ('plan', 'make', 'import'):
        cfg['group'] = opts['group']  # this car's FH2 car group, in place of the one worked out (fh2_group())
    if opts.get('plate') and verb in ('make', 'import'):
        cfg['plate'] = opts['plate']  # this car's number plate (else the setting's, converter.ini's plate)
    if (opts.get('carbon') or '').strip().lower() in ('yes', 'y', 'true', '1'):
        cfg['carbon'] = True
    if (opts.get('suspension') or '').strip().lower() in ('yes', 'y', 'true', '1'):
        cfg['suspension'] = True

    def yes(k):
        return (opts.get(k) or '').strip().lower() in ('yes', 'y', 'true', '1')

    def no(k):
        return (opts.get(k) or '').strip().lower() in ('no', 'n', 'false', '0')
    if verb == 'setup':
        for k, label, what in SETTINGS:
            if k in opts:
                cfg[k] = opts[k]
        if opts:
            save_config(cfg)
        bad = problems(cfg)
        for k, label, what in SETTINGS:
            print(f'{label:20} {cfg[k] or "(not set)"}' + (f'   <- {bad[k]}' if k in bad else ''))
        print(f'\n(set one with: python tools/fh6_car.py setup --<{"|".join(k for k, _, _ in SETTINGS)}> <value>)')
    elif verb == 'list':
        need(cfg, 'fh2', 'fh6')
        text = ' '.join(rest).lower()
        for c in fh6_cars(cfg):
            line = f"{c['id']:>5} {c['media']:28} {c['year']} {c['make']} {c['name']}"
            if text in line.lower():
                print(line + ('   (in FH2)' if c['in_fh2'] else ''))
    elif verb == 'bases':
        need(cfg, 'fh2', 'fh6')
        for b in bases(cfg, rest[0]):
            print(f"{b['media']:28} {b['why']}")
    elif verb == 'plan':
        need(cfg, 'fh2', 'fh6')
        p = rename(settle_carbin(cfg, plan(cfg, rest[0], opts.get('base'), opts.get('media'), opts.get('id'),
                                           opts.get('carbin')), rest[0], opts.get('media'), opts.get('id'),
                                 opts.get('carbin'))[0], opts.get('name'), opts.get('short'), opts.get('year'))
        if opts.get('carbin') == 'fh6' or (cfg.get('source') and opts.get('carbin') != 'base'):
            p['carbin'] = 'fh6'  # as make() builds it
        print(show_plan(p))
    elif verb == 'audio':
        need(cfg, 'fh6')
        print(show_audio(cfg, audio_plan(cfg, rest[0], opts.get('synth'))))
    elif verb == 'make':
        make(cfg, rest[0], opts.get('base'), opts.get('media'), opts.get('name'), opts.get('short'),
             int(opts['price']) if opts.get('price') else None, sound_from=opts.get('sound'), data=opts.get('data'),
             pack=opts.get('pack'), carbin_from=opts.get('carbin'), car_id=opts.get('id'),
             motor_redline=opts.get('motor-redline'), synth=opts.get('synth'), year=opts.get('year'),
             thumbnail=opts.get('thumbnail'))
    elif verb == 'import':
        if not rest:
            sys.exit(__doc__)
        import_car(cfg, ' '.join(rest), opts.get('azimuth'), install_it=not no('install'), replace=yes('replace'),
                   anyway=yes('anyway'), update_synthwrapper=(opts.get('synthwrapper') or '').lower() == 'update',
                   base=opts.get('base'), media=opts.get('media'), name=opts.get('name'), short=opts.get('short'),
                   price=int(opts['price']) if opts.get('price') else None, sound_from=opts.get('sound'),
                   data=opts.get('data'), pack=opts.get('pack'), carbin_from=opts.get('carbin'), car_id=opts.get('id'),
                   motor_redline=opts.get('motor-redline'), synth=opts.get('synth'), year=opts.get('year'),
                   thumbnail=opts.get('thumbnail'))
    elif verb == 'plate':
        if len(rest) < 2:
            sys.exit(__doc__)
        import fh6_plate
        game = opts.get('game') or fh6_plate.build_game(rest[0])
        if game:  # another game's car: its rows are read beside FH6's, as when it was built
            cfg = use_game(cfg, game)
        sys.exit(0 if fh6_plate.retext(cfg, rest[0], ' '.join(rest[1:]), log=print) else 1)
    elif verb == 'install':
        install(cfg, rest[0], rest[1] if len(rest) > 1 else None, anyway=yes('anyway'), replace=yes('replace'),
                update_synthwrapper=(opts.get('synthwrapper') or '').lower() == 'update', eo=yes('eo'))
    elif verb == 'eo':
        azimuth = opts.get('azimuth') or cfg['azimuth']
        root = os.path.join(azimuth or '', 'fh2-cars')
        if not os.path.isdir(root):
            sys.exit(f'{root}: no installed packs there')
        if game_running():
            sys.exit('The game is running: quit it first.')
        if not extra_options_here(azimuth):
            print(f'{azimuth}: Extra Options isn\'t installed there; writing its mods all the same')
        folders = rest or sorted(d for d in os.listdir(root) if os.path.isfile(os.path.join(root, d, 'pack.ini')))
        failed = 0
        for f in folders:
            print(f'== {f}')
            failed += bool(eo_export(cfg, os.path.join(root, f), azimuth))
        print(f'{len(folders) - failed} of {len(folders)} written')
    elif verb == 'check':
        mount = cfg['fh2'] if os.path.isdir(os.path.join(cfg['fh2'], 'media', 'cars', '_library')) else None
        bad = check_zip(rest[0], mount) if rest[0].lower().endswith('.zip') else check_pack(rest[0], mount)
        for m, why in bad:
            print(f'{m}: {why}')
        print(f'{len(bad)} problem(s)')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
