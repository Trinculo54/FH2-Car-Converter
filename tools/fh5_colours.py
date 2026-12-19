"""The paints of a Forza Horizon 5 car's factory colours, for Forza Horizon 2.

FH5's ManufacturerColors.bin is made FH2's by fh6_colours.fh6_colors_to_fh2() (MNCL 1.1: the zones are FH2's bits
already). This file is the rule for the paint each colour names, a path_map for that function, used by fh6_car.py for
an FH5 car in place of FH6's rule (fh6_colours.local_paint_map: a library paint of the same preview colour, else a
stock paint of the kind the file's name says). FH5 gives more to go on than FH6 does, because its paints are FH2's
descendants:

1. FH2's library has a file at the path FH5 names (2,281 of the 5,111 entries of the 535 cars FH5 and FH6 share):
   that file. FH5 kept FH2's paths for the paints it kept, and "no stripes" (carliveries/nostripe) is one of them.
2. FH5's material is not a paint (its shader isn't a carpaint one: carbon fibre, plastic, a windscreen banner; 268
   entries): FH2's "no stripes" for a nodraw material, else the FH2 material the FH5 material map gives the same
   material on a model (stand_in). With neither, FH6's rule, and a line in the report.
3. A carpaint_standard paint FH2 hasn't got: a paint of the pack's own with FH5's own values. It is FH2's shader with
   FH2's parameter names, in FH5's record form (03 01 for FH2's 02 00). Over the 922 library paints both games have
   at the same path on that shader, FH5's value is FH2's for the colour (909 of 913), FlakeAmount (918 of 922),
   BaseCoatScalar (919 of 922) and FlakeNormalIntensity (453 of 455), and FlakeGloss is FH2's cube root (0.5 for
   0.125, 0.5593 for 0.175, 0.6502 for 0.275, 0.6694 for 0.3, 0.7368 for 0.4: 673 of 673 that differ, to 0.001),
   so it is cubed. Only what FH5's file sets is written, as FH2's own files leave the rest to the shader.
   A paint that reads a colour picture (FH5's livery paints: exterior_misc/carpaint_livery, a car's base livery)
   gets FH2's carpaint_livery, the material FH6's livery sticker gets: FH2's own files name it for 42 of the 47
   such entries on the cars all three games have that name a library file. One that reads another picture only
   (a stripe's alpha, a badge's normal map) is left to FH6's rule.
4. Any other paint (carpaint_pbc, FH5's newer shader, which FH2 hasn't got: 1,540 entries): FH6's rule, with the
   kind from the file's own FlakeAmount where its name has no word for one (solid at 0.1 or less, the line FH2's
   stock paints were sorted by).

docs/forza-horizon-5.md ("Colours") has the measurements; scripts for them are named there.
"""
import struct
import zlib

import fh5_badges as fb
import fh6_colours as fcol
import fh6_model as fm

P = fcol.FH2_PAINT_PARAMS
FLAKE_AMOUNT, FLAKE_GLOSS = P['FlakeAmount_floatVal'], P['FlakeGloss_floatVal']
SOLID_FLAKE = 0.1
# switches that make the paint read a picture of the car's own
PICTURE_SWITCHES = tuple(P[n] for n in ('CH1DiffuseTextureSwitchBool', 'CH1AlphaSwitchBool', 'CH1NormalSwitchBool',
                                        'UniqueBaseTextureSwitchBool', 'FlakeMaskSwitchBool'))
NUMBER_SIZES = {0: 16, 1: 16, 2: 4, 3: 4, 4: 4, 11: 8}


def library_rel(path):
    """A game path's place in the cars' material library (lower case, forward slashes), or None."""
    p = path.replace('\\', '/').lower()
    return p.split('/_library/materials/', 1)[1] if '/_library/materials/' in p else None


def car_rel(path):
    """A game path's place in its car's own folder (media/cars/<car>/...), or None."""
    p = path.replace('\\', '/')
    i = p.lower().find('/media/cars/')
    rest = p[i + len('/media/cars/'):] if i >= 0 else ''
    return rest.split('/', 1)[1] if '/' in rest and not rest.lower().startswith('_library/') else None


def fh2_gloss(g5):
    """FH5's FlakeGloss on FH2's scale."""
    return float(g5) ** 3 if g5 > 0 else 0.0


def paint_records(recs5, known):
    """FH5's carpaint_standard parameters as FH2's records: [(hash, type, value bytes)] of the numbers FH5's file
    sets that FH2's shader has (known: {hash: type}), FlakeGloss on FH2's scale. None for a paint that reads a
    picture."""
    out = []
    for h, (t, v) in recs5.items():
        if h in PICTURE_SWITCHES and t in (3, 4) and struct.unpack_from('<i', v)[0]:
            return None
        if t not in NUMBER_SIZES or known.get(h) != t or len(v) != NUMBER_SIZES[t]:
            continue
        if h == FLAKE_GLOSS and t == 2:
            v = struct.pack('<f', fh2_gloss(struct.unpack('<f', v)[0]))
        out.append((h, t, bytes(v)))
    return out


def build_mtpr(records):
    """FH2's MTPR data from number records: a count, each as 02 00, its hash, its type and its value, then the
    CRC-32 of the records' bytes, the strings' word (0: there are none) and a zero word (fh6_model.mati_set has the
    layout; FH2's own library paints without pictures are built back byte for byte by this)."""
    body = b''.join(b'\x02\x00' + struct.pack('<I', h) + bytes([t]) + v for h, t, v in records)
    return bytes([len(records)]) + body + struct.pack('<I', zlib.crc32(body) & 0xffffffff) + b'\0' * 8


def paint_material(template, recs5, known):
    """An FH2 carpaint_standard materialbin with FH5's own values: `template` (any stock FH2 paint on that shader,
    for its shader's name) with its parameters replaced by paint_records(). None when the paint reads a picture or
    sets nothing FH2 knows."""
    records = paint_records(recs5, known)
    if not records:
        return None
    _, blobs = fm.read_bundle(template)
    next(b for b in blobs if b['tag'] == 'MTPR')['data'] = build_mtpr(records)
    return fm.write_bundle(blobs)


def reads_livery(recs):
    """A carpaint_standard paint that reads a colour picture (CH1DiffuseTextureSwitchBool on): FH5's livery paints
    (exterior_misc/carpaint_livery, a car's base livery, its stickers)."""
    r = recs.get(P['CH1DiffuseTextureSwitchBool'])
    return bool(r and r[0] in (3, 4) and len(r[1]) == 4 and struct.unpack('<i', r[1])[0])


def flake_kind(recs):
    """solid or metallic from a paint's own FlakeAmount, or None when it sets none."""
    r = recs.get(FLAKE_AMOUNT)
    if not r or r[0] != 2 or len(r[1]) != 4:
        return None
    return 'solid' if struct.unpack('<f', r[1])[0] <= SOLID_FLAKE else 'metallic'


def paint_map(media, content, mount, read_car, read_fh2_library, fh2_names, materials_out, library=None,
              stand_in=None, pictures=None, livery_template=None, report=None):
    """A path_map for fh6_colours.fh6_colors_to_fh2(), for an FH5 car (the rule at the top of this file).
    media: the pack's car folder name (the base car's); content: FH5's Content folder; mount: FH2's Mount folder;
    read_car(rel) -> bytes of a file of the FH5 car's own (its place in the car's folder, as car_rel() gives it), or
    None: for the paints a car keeps in its zip.
    read_fh2_library(rel) -> bytes of FH2's library material; fh2_names: {its entries' names in lower case with
    forward slashes: the names as they are}. materials_out: {zip entry name: materialbin bytes}, filled with the
    paints the pack must add. stand_in(FH5 path) -> the FH2 library path the material map gives it, or None.
    library, pictures, livery_template: as fh6_colours.local_paint_map takes them. report: a list for lines about
    what could not be done FH5's way."""
    five = fb.fh5_side(content)
    known = fb.fh2_side(mount).known('carpaint_standard')
    rep = report if report is not None else []
    read, mine, made = {}, set(), {}

    def source(path5):
        """(shader, records) of the material FH5's path names, or (None, {}) when it isn't found or doesn't read."""
        key = path5.replace('\\', '/').lower()
        if key not in read:
            got = (None, {})
            try:
                rel = library_rel(path5)
                if rel is not None:
                    got = five.material(rel)
                elif read_car and car_rel(path5):
                    data = read_car(car_rel(path5))
                    if data:
                        got = fb._material(data)
            except (ValueError, struct.error, IndexError, KeyError, StopIteration, OSError):
                got = (None, {})
            read[key] = got
        return read[key]

    def kind_of(path5):
        shader, recs = source(path5)
        return flake_kind(recs) if shader and shader.startswith('carpaint') else None

    fh6_rule = fcol.local_paint_map(media, read_fh2_library, materials_out, library=library, pictures=pictures,
                                    livery_template=livery_template, kind_of=kind_of, taken=mine)

    def pm(path5, entry, gi):
        rel = library_rel(path5)
        stem = path5.replace('\\', '/').split('/')[-1].lower()
        stem = stem[:-len('.materialbin')] if stem.endswith('.materialbin') else stem
        if rel in fh2_names:
            return fcol.FH2_LIB + fh2_names[rel].replace('/', '\\')
        shader, recs = source(path5)
        if shader and not shader.startswith('carpaint'):
            if stem in fcol.NONPAINT_MAP:
                return fh6_rule(path5, entry, gi)
            if shader == 'nodraw':
                return fcol.FH2_LIB + fcol.NONPAINT_MAP['nodraw']
            hit = stand_in(path5) if stand_in else None
            if hit:
                return hit
            rep.append(f'group {gi}: {stem} is not a paint in FH5 ({shader}) and the map has no FH2 material for '
                       f'it: a paint in its preview colour')
            return fh6_rule(path5, entry, gi)
        if shader == 'carpaint_standard' and not (pictures and livery_template and pictures(path5)):
            if reads_livery(recs):
                return fcol.FH2_LIB + fcol.NONPAINT_MAP['livery_sticker']
            if path5.lower() not in made:
                data = paint_material(read_fh2_library(fcol.PAINT_TEMPLATES['solid'].replace('\\', '/')), recs, known)
                if data:
                    name = stem
                    while fcol.fh2_local_paint_path(media, name)[1] in materials_out:
                        name += '_5'  # another paint of that file name is in the pack already
                    path, zentry = fcol.fh2_local_paint_path(media, name)
                    materials_out[zentry] = data
                    mine.add(name)
                    made[path5.lower()] = path
                else:
                    made[path5.lower()] = None
            if made[path5.lower()]:
                return made[path5.lower()]
        return fh6_rule(path5, entry, gi)
    return pm
