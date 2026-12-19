"""fh5_materials.py: an FH5 car's own pictures and finishes on FH2's materials (docs/forza-horizon-5.md, "FH5's own
rules"): its dials, and the colour, gloss and metal colour of its plastics, paints, leathers and metals.

FH5 keeps a car's own pictures in its MatIs, as FH2 does: the dial face's day and night pictures, a lens's pattern, a
livery's sheet. The material map's stand-in is a stock FH2 MatI of another car and reads none of them, so a converted
FH5 car's dials came out a plain plastic face. Here, for the classes below, an FH2 MatI is made that reads the car's
own, and given to fh6_model as '@<MatI name>=file:<MatI data>', as fh5_badges gives a badge.

Dials. FH5's dial face is interior_misc/int_gauges or specificuse/gauge (its shader int_gauges): the MatI names the
car's day picture (DiffuseA_Texture, <car>_gauges_diff) and its night one (Emissive_Texture, _gauges_lite). FH2's dial
material reads the same two pictures under the same names (DiffuseATexture, EmissiveTexture: fh6_model's GAUGE_DIFF
and GAUGE_LITE), and for the cars both games have they are the same files (25 of 31 MatI pairs). So the FH2 MatI is
the one fh6_car gives FH6's dials, the base car's own int_gauges MatI or else GAUGE_DONOR's, with the two pictures set
to FH5's: FH2's own where its library has that file name, else FH5's file put into the pack block for block
(swatchbin.fh2_pack, as a badge's), in the colour space FH5's own header gives it (fh5_srgb()). A MatI that names no
night picture gets FH2's blank one (no glow); one that names no day picture of its own keeps its stand-in.

Symbols. FH5's switch, stalk and gear lever symbols are interior_misc/int_symbols_emissive (its shader int_symbols):
the MatI names the car's own sheet (DiffuseA_Texture, <car>_symbols_diff) and the meshes' texture coordinates pick
each symbol out of it. FH2 has the shader under the same name with the same parameters, but no library material on
it: each FH2 car brings its own (Materials/InteriorEngine/INt_symbols_emissive in its zip), so the material map has no
row for FH5's and the part fell back to int_strdsymbols_002, FH2's standard sheet, whose symbols are in other places
(seen in game on the M5 '88: an icon sheet spread over the gear lever, heater panel and stalks). So the FH2 MatI is
the base car's own on its own int_symbols material, the one that sets least itself, with the sheet set to FH5's (made
into the pack as a dial's pictures are) and the switches FH5's MatI sets itself (SYMBOL_OWN: whether it glows, whether
it takes the sheet's colour, its colours) set as FH5 has them. A base car with no such material keeps the stand-in.
A sheet FH2 has no stock texture of its kind to carry block for block (most are BC1, which FH2's library hasn't at
their sizes) is decoded and drawn again into the base car's own sheet's format and size.

Finishes. FH5 merged many of FH2's plastics, paints and metals into a few materials and tells them apart in the
MatI (a colour, a gloss, a metal's colour); the map's stand-in is one FH2 material with its own. finish_options()
reads an FH5 MatI's and gives them to fh6_model as --surface, the option an FH6 part's are given by (see "finishes"
below).

  wanted(path)             whether an FH5 MatI's material is one this makes a MatI for (a dial face, symbols)
  convert_dial(...)        one MatI: (FH2 MatI data, {zip entry: picture bytes}, report); ValueError when it can't
  convert_symbols(...)     the same for a symbols MatI, or a door tag's
  convert_lens(...)        the same for a lit lamp lens
  convert_embossed(...)    the same for an embossed or cut-out part (relief symbols, lettering, meshes)
  model_options(...)       a model's: the fh6_model --material options, the pictures, and a row for each MatI
  finish(...)              one MatI's finish: (colour, whether it's a metal, metal colour, gloss as FH2 counts it)
  finish_options(...)      a part's: the fh6_model --surface options
  lens_options(...)        a part's: the fh6_model --lens options (a lamp lens's own colour and pattern)

fh6_car.py calls model_options() from its material_args_fh5(), for a model that is FH5's, when converter.ini names
FH5's Content folder (fh5 =), and finish_options() and lens_options() from its plan (part_opts()) for a Forza
Horizon 5 car.

Checked offline only (scripts in fh5-probe, results in docs/forza-horizon-5.md). Not in game.
"""
import hashlib
import os
import re
import struct
import sys
import zipfile

import fh5_badges as fb
import fh6_model as fm
import swatchbin as sb

LIB = fm.LIB
DIALS = ('interior_misc/int_gauges.materialbin', 'specificuse/gauge.materialbin')
DAY5, NIGHT5 = fb.crc('DiffuseA_Texture'), fb.crc('Emissive_Texture')
# FH2's dial material to copy where the base car has none of its own (fh6_car's GAUGE_DONOR)
GAUGE_DONOR = 'MAZ_RX7_97:gaugeCluster_a:gayge_001'
# FH2's library dial material: the night picture its file names is the one that stands for none
NO_GLOW = 'interiorengine/gauge_001.materialbin'


def rel_of(path):
    return (path or '').lower().replace('\\', '/').split('/_library/materials/')[-1]


# FH5's symbols material, the shader both games have it on, and the parameters of that shader an FH5 MatI sets itself
# (the same hashes in FH2's: its own cars' MatIs set the first two): whether it glows, UseMapColorSwichBool,
# IlluminationColorColorParam and the symbols' colour
SYMBOLS = ('interior_misc/int_symbols_emissive.materialbin',)
SYMBOL_SHADER = 'int_symbols'
SYMBOL_OWN = (0xbc079a2b, 0xff67ee82, 0x9bced46e, 0xe71ed3b2)


# FH5's door tags (the stickers in the door jambs): the symbols' shader, with a sheet of the car's own
TAGS = ('interior_misc/int_doortags.materialbin',)
# the name of the material an FH2 car brings itself for each (in its zip's Materials folder)
OWN_LEAF = {'symbols': 'int_symbols_emissive.materialbin', 'tags': 'int_doortags.materialbin'}
# For a base car with no symbols material of its own: FH2's library material that each car fills in (609 MatIs of
# FH2's own cars are on it, 32 of them where FH5's car has a symbols or door tag MatI of the same model and name,
# 11 with FH5's very sheet). Its shader (int_ch1diffnormglossalpha) reads the same texture coordinates as the cars'
# int_symbols (TEXCOORD0, and TEXCOORD2 for the car's shadow map: the compiled vertex shaders' inputs, scripts
# shader_inputs.py in the FH5 probe's folder), takes the sheet under the same parameter (DiffuseATexture, switched
# on by CH1DiffColTextureSwitchBool), and reads the cut-out from a picture of its own (AlphaTexture, switched on by
# CH1OpacityMaskSwitchBool) where FH5's sheet has it in its alpha (graded on 40 of 45 such sheets). It doesn't
# light at night, as FH2's own cars' symbols on it don't.
SYMBOLS_CUSTOM = 'interiorengine/int_symbolscustom_001.materialbin'
CUSTOM_CUT, CUSTOM_SHEET_ON, CUSTOM_CUT_ON = 0x57d9d49e, 0x04f8f9fa, 0xa6bf15e8


def what(path):
    """'dials', 'symbols', 'tags', 'lenses' or 'embossed' for an FH5 MatI's material (its path, any spelling) this
    makes a MatI for, else None."""
    rel = rel_of(path)
    return ('dials' if rel in DIALS else 'symbols' if rel in SYMBOLS else 'tags' if rel in TAGS else
            'lenses' if rel in LIT5 else 'embossed' if rel in EMB5 else None)


def wanted(path):
    """Whether an FH5 MatI's material (its path, any spelling) is one this makes: a dial face, symbols, door tags, a
    lit lamp lens, or an embossed or cut-out part."""
    return what(path) is not None


class CarPictures:
    """An FH5 car's own pictures by file name: `src` is the car's zip, or the folder it was unpacked into."""

    def __init__(self, src):
        self.src, self._z, self._names = src, None, {}
        if os.path.isdir(src):
            for root, _, files in os.walk(src):
                for f in files:
                    if f.lower().endswith('.swatchbin'):
                        self._names.setdefault(f.lower(), os.path.join(root, f))
        else:
            self._z = zipfile.ZipFile(src)
            for n in self._z.namelist():
                if n.lower().endswith('.swatchbin'):
                    self._names.setdefault(n.lower().replace('\\', '/').rsplit('/', 1)[-1], n)

    def read(self, name):
        hit = self._names.get(name.lower())
        if hit is None:
            return None
        if self._z is not None:
            return self._z.read(hit)
        with open(hit, 'rb') as f:
            return f.read()


def fh5_srgb(data5):
    """Whether an FH5 texture is sRGB, by its own header: the u32s at +44 and +48 of its TXCH value are 1. Of 457
    dial pictures both games' cars hold under one file name, the 208 with them set are all sRGB in FH2 and decode to
    the same picture; of the 249 without, 163 are linear in FH2 and 86 sRGB (FH2's own dial pictures are a mix: 233
    day pictures sRGB, 113 linear)."""
    return data5[sb.fh6_header(data5)['v'] + 48] == 1


def fh2_picture(two, data5, srgb=None):
    """An FH5 texture in FH2's layout, block for block, with FH5's own texture GUID, in the colour space given (its
    own, fh5_srgb(), when none is): (bytes, note). fh5_badges.picture_fh2(), which tells a badge's colour space by
    its format. Raises ValueError where FH2 has no stock texture of its format and colour space at its size or the
    next two down."""
    h5 = sb.fh6_header(data5)
    srgb = fh5_srgb(data5) if srgb is None else srgb
    els = [e for _, _, e in sb.fh6_elements(data5)]
    for k in range(3):
        w, h, mips = h5['w'] >> k, h5['h'] >> k, h5['mips'] - k
        if mips < 1 or min(w, h) < 4:
            break
        # a stock texture of the other colour space serves too: the two headers differ in one byte (+33: 0x12 sRGB,
        # 0 linear; 14 kinds of texture FH2 has in both, scripts header_cmp.py), and FH2's library has no linear BC7
        # at a dial picture's size, though its cars' own zips do
        tpl = two.texture(h5['fmt'], w, h, mips, srgb) or two.texture(h5['fmt'], w, h, mips, not srgb)
        if tpl:
            hd = sb.fh2_header(tpl[0])
            data = bytearray(tpl[0][:hd['v']] + sb.texture_guid(data5) + tpl[0][hd['v'] + 16:])
            data[hd['v'] + 33] = 0x12 if srgb else 0
            return sb.fh2_pack(bytes(data), els[k:]), (
                f'{h5["fmt"]} {"sRGB" if srgb else "linear"} {w}x{h}, {mips} mips, FH5\'s blocks' +
                (f' without its {k} largest mip(s)' if k else '') + f' ({tpl[1]}\'s header)')
    raise ValueError(f'no stock FH2 {h5["fmt"]} {"sRGB" if srgb else "linear"} texture of {h5["w"]}x{h5["h"]} with '
                     f'{h5["mips"]} mips, or the next two sizes down')


def fh2_drawn(two, data5, kind, image=None, guid=None, srgb=False):
    """An FH5 map FH2 has no stock texture of the kind of (fh2_picture() raised), drawn again: decoded and encoded
    into a stock FH2 texture of `kind`'s family (swatchbin.MAP_FAMILIES: 'bc5' a relief, red and green; 'bc4' a
    cut-out or shading, one channel from red; 'bc1' a colour picture) at its size, else twice or four times it, else
    half or a quarter, with as many mips as FH2 has one with; linear unless `srgb` (a colour picture's own colour
    space), with FH5's own texture GUID: (bytes, note). Most are FH5's 32x32
    pictures with all six mips, where FH2's small textures stop at the 4x4 one. `image` (and `guid`, its 16 bytes)
    for a picture made of FH5's and not FH5's itself: a symbols sheet's alpha as an opacity map. Raises ValueError
    where FH2 has none of those either."""
    h5 = sb.fh6_header(data5)
    made = image is not None
    image = image if made else sb.decode_fh6_image(data5).convert('RGBA')
    for k in (0, 1, 2, -1, -2):
        w, h = (h5['w'] << k, h5['h'] << k) if k >= 0 else (h5['w'] >> -k, h5['h'] >> -k)
        if min(w, h) < 4:
            continue
        for mips in range(max(w, h).bit_length(), 0, -1):
            for fmt in sorted(sb.MAP_FAMILIES[kind]):
                tpl = two.texture(fmt, w, h, mips, False) or two.texture(fmt, w, h, mips, True)
                if not tpl:
                    continue
                data = bytearray(sb.encode_map(image, tpl[0], kind))
                hd = sb.fh2_header(bytes(data))
                data[hd['v']:hd['v'] + 16] = bytes(guid) if guid is not None else sb.texture_guid(data5)
                data[hd['v'] + 33] = 0x12 if srgb else 0
                return bytes(data), (('drawn from' if made else 'drawn again from') +
                                     f' FH5\'s {h5["fmt"]} {h5["w"]}x{h5["h"]}, {h5["mips"]} mips, '
                                     f'as {fmt} {w}x{h}, {mips} mips ({tpl[1]}\'s header)')
    raise ValueError(f'no stock FH2 {kind} texture of {h5["w"]}x{h5["h"]}, up to four times it or down to a quarter')


_TEMPLATE = {}


def dial_template(mount, base):
    """The FH2 dial MatI a car's dials are made of: (MatI data, where it is from). The base car's own int_gauges MatI,
    the first by model name that names both pictures; else GAUGE_DONOR's."""
    key = (mount, base.lower())
    if key not in _TEMPLATE:
        hit = None
        with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
            for n in sorted(z.namelist()):
                data = z.read(n) if n.lower().endswith('.modelbin') else b''
                if b'int_gauges' not in data.lower():
                    continue
                for b in fm.read_bundle(data)[1]:
                    if b['tag'] != 'MatI' or 'int_gauges' not in (fm.material_path(b) or '').lower():
                        continue
                    try:
                        own = fb.records(next(x['data'] for x in fm.read_bundle(b['data'])[1] if x['tag'] == 'MTPR'))
                    except (ValueError, StopIteration, struct.error, IndexError):
                        continue
                    if all(own.get(h, (0, ''))[0] == 6 and own[h][1] for h in (fm.GAUGE_DIFF, fm.GAUGE_LITE)):
                        hit = (b['data'], f'{base}\'s own dial MatI ({fm.meta(b, "Name").decode("latin-1")})')
                        break
                if hit:
                    break
        if hit is None:
            b, _ = fm.stock_mati(mount, GAUGE_DONOR)
            hit = (b['data'], f'{GAUGE_DONOR}\'s dial MatI')
        _TEMPLATE[key] = hit
    return _TEMPLATE[key]


def convert_dial(content, mount, base, mati_bytes, car, made=None):
    """One FH5 dial MatI (the blob's data) -> (FH2 MatI data, {zip entry: swatchbin bytes}, report). `base`: the FH2
    car the pack is made on (the pictures go under its name, as the badges' do). `car`: the FH5 car's CarPictures.
    `made`: a dict shared over a car's MatIs, {FH5 picture file name: (zip entry, game path)}, so a picture is made
    once. Raises ValueError."""
    five, two = fb.fh5_side(content), fb.fh2_side(mount)
    made = {} if made is None else made
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    own5 = fb.records(inner['MTPR']['data'])

    def named(h):
        t, v = own5.get(h, (None, None))
        return v if t == 6 and fb._file(v) and not fb._blank(v) else None

    day, night = named(DAY5), named(NIGHT5)
    if not day:
        raise ValueError('its MatI names no day picture of its own')
    data, where = dial_template(mount, base)
    files, report = {}, {'class': 'dial', 'template': where, 'pictures': {}, 'made': {},
                         'left': sorted(fb._NAME.get(h, f'{h:08x}') for h in own5 if h not in (DAY5, NIGHT5))}
    for role, h2, src in (('day', fm.GAUGE_DIFF, day), ('night', fm.GAUGE_LITE, night)):
        if src is None:
            path, file, how = two.materials[NO_GLOW][1][fm.GAUGE_LITE][1], None, 'none named: FH2\'s blank one'
        else:
            file = fb._file(src)
            if file in two.pictures:
                path, how = two.pictures[file], 'FH2\'s own'
            else:
                if file not in made:
                    bits = car.read(file) if car is not None else None
                    if bits is None:
                        bits = five.picture(file)
                    if bits is None:
                        raise ValueError(f'FH5 picture {file} not found')
                    entry = f'Textures/Gauges/Swatches/{base}_{file}'
                    try:
                        try:
                            files[entry], note = fh2_picture(two, bits)
                        except ValueError:
                            # FH2 has no stock texture of its format at its size (the Clio 200 Cup's dial face: BC1,
                            # 1024x512 with 11 mips): drawn again into one of a colour format FH2 has at that size,
                            # in its own colour space; the dial kept its stand-in
                            drawn, note = fh2_drawn(two, bits, 'bc1')
                            drawn = bytearray(drawn)
                            drawn[sb.fh2_header(bytes(drawn))['v'] + 33] = 0x12 if fh5_srgb(bits) else 0
                            files[entry] = bytes(drawn)
                            note += ', sRGB' if fh5_srgb(bits) else ', linear'
                    except (struct.error, IndexError, KeyError) as e:
                        raise ValueError(f'FH5 picture {file} not read ({type(e).__name__}: {e})')
                    made[file] = (entry, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\'))
                    report['made'][file] = note
                path, how = made[file][1], 'FH5\'s, in the pack'
        report['pictures'][role] = (file, how)
        try:
            data = fm.mati_texture(data, h2, path)
        except SystemExit as e:
            raise ValueError(str(e))
    fb.check(data)
    return data, files, report


def symbols_template(mount, base, kind='symbols'):
    """The FH2 symbols MatI a car's symbols are made of: (MatI data, what it sets itself, where it is from, {hash:
    type} of the parameters its material takes, what its material's file sets, whether the material is the one of
    this kind), or None where the base car has none. It is the base car's own MatI on a material of its own (in its
    zip's Materials folder) whose shader is int_symbols and that names a sheet: of those, one on the material of
    this kind first (OWN_LEAF: int_symbols_emissive for symbols, int_doortags for `kind` 'tags'; 325 and 276 of
    FH2's 354 cars have them, both on int_symbols), then the one that sets least itself. The parameters are the
    shader's (the car's zip has the shader too: FH2's library has no int_symbols) and its material file's."""
    key = (kind, mount, base.lower())
    if key not in _TEMPLATE:
        best = None
        with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
            local, known = {}, {}
            for n in z.namelist():
                low = n.lower().replace('\\', '/')
                try:
                    if low.startswith('materials/') and low.endswith('.materialbin'):
                        shader, recs = fb._material(z.read(n))
                        if shader == SYMBOL_SHADER:
                            local[low[len('materials/'):]] = recs
                    elif low.endswith('/' + SYMBOL_SHADER + '.shaderbin'):
                        df = next((b['data'] for b in fm.read_bundle(z.read(n))[1] if b['tag'] == 'DFPR'), None)
                        known.update({h: t for h, (t, _) in (fb.records(df) if df else {}).items()})
                except (ValueError, struct.error, IndexError):
                    pass
            leaves = [m.rsplit('/', 1)[-1].encode() for m in local]
            for n in sorted(z.namelist()) if local else ():
                data = z.read(n) if n.lower().endswith('.modelbin') else b''
                if not any(leaf in data.lower() for leaf in leaves):
                    continue
                for b in fm.read_bundle(data)[1]:
                    m = fm.CAR_LOCAL.fullmatch(fm.material_path(b) or '') if b['tag'] == 'MatI' else None
                    if not m or m.group(1) not in local:
                        continue
                    try:
                        own = fb.records(next(x['data'] for x in fm.read_bundle(b['data'])[1] if x['tag'] == 'MTPR'))
                    except (ValueError, StopIteration, struct.error, IndexError):
                        continue
                    mine = m.group(1).rsplit('/', 1)[-1] == OWN_LEAF[kind]
                    rank = (not mine, len(own))
                    if own.get(fm.GAUGE_DIFF, (0, ''))[0] == 6 and (best is None or rank < best[0]):
                        leaf = m.group(1).rsplit('/', 1)[-1][:-12]
                        best = (rank, b['data'], own,
                                f'{base}\'s own {"door tag" if leaf == "int_doortags" else "symbols"} MatI '
                                f'({fm.meta(b, "Name").decode("latin-1")})',
                                {**known, **{h: t for h, (t, _) in local[m.group(1)].items()}},
                                local[m.group(1)], mine)
        _TEMPLATE[key] = best[1:] if best else None
    return _TEMPLATE[key]


def convert_symbols(content, mount, base, mati_bytes, car, made=None, kind='symbols'):
    """One FH5 symbols MatI (the blob's data) -> (FH2 MatI data, {zip entry: swatchbin bytes}, report), as
    convert_dial(): the base car's own symbols MatI reading FH5's sheet, with the switches FH5's MatI sets itself.
    `kind` 'tags' for a door tag (FH5's interior_misc/int_doortags, the same shader with the car's sticker sheet:
    FH2's own cars have it on a material of their own too, int_doortags, on 27 of the 63 pairs of the cars both
    games have, and on library symbol materials for most of the rest): the base car's own door tag MatI, else its
    symbols one. Raises ValueError (no sheet of its own named, no symbols material in the base car, a picture that
    can't be made)."""
    five, two = fb.fh5_side(content), fb.fh2_side(mount)
    made = {} if made is None else made
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    own5 = fb.records(inner['MTPR']['data'])
    t, src = own5.get(DAY5, (None, None))
    if t != 6 or not fb._file(src) or fb._blank(src):
        raise ValueError('its MatI names no sheet of its own')
    tpl = symbols_template(mount, base, kind)
    custom = tpl is None
    if custom:
        # a base car with no symbols material of its own (35 of the 237 cars both games have, old cars mostly):
        # FH2's library one that each car fills in, as FH2's own cars without one do (SYMBOLS_CUSTOM)
        donor = _emb_donor(mount, base, SYMBOLS_CUSTOM)
        if not donor or SYMBOLS_CUSTOM not in two.materials:
            raise ValueError(f'{base} has no symbols material of its own to copy, and FH2 no stock MatI of its '
                             f'{SYMBOLS_CUSTOM[:-12]}')
        known2 = two.known(two.materials[SYMBOLS_CUSTOM][0])
        tpl = (donor[0], {}, f'FH2\'s {SYMBOLS_CUSTOM[:-12]} ({base} has no symbols material of its own)', known2,
               {}, False)
    data, own2, where, known2, file2, mine = tpl
    file = fb._file(src)
    files, report = {}, {'class': 'tag' if kind == 'tags' else 'symbols', 'template': where, 'pictures': {},
                         'made': {}, 'left': []}
    if file in two.pictures:
        path, how = two.pictures[file], 'FH2\'s own'
    else:
        if file not in made:
            bits = car.read(file) if car is not None else None
            if bits is None:
                bits = five.picture(file)
            if bits is None:
                raise ValueError(f'FH5 picture {file} not found')
            entry = f'Textures/Symbols/Swatches/{base}_{file}'
            try:
                try:
                    files[entry], note = fh2_picture(two, bits)
                except ValueError as none:
                    # no stock texture of its kind: drawn again into the base car's own sheet (the copied MatI's)
                    if custom:
                        raise none
                    theirs = fb._file(own2[fm.GAUGE_DIFF][1])
                    key = ('pictures', mount, base.lower())
                    if key not in _TEMPLATE:
                        _TEMPLATE[key] = CarPictures(os.path.join(mount, 'media', 'cars', base + '.zip'))
                    sheet = _TEMPLATE[key].read(theirs)
                    if sheet is None:
                        raise none
                    drawn = bytearray(sb.encode_bc7_map(sb.decode_fh6_image(bits).convert('RGBA'), sheet,
                                                        guid=sb.texture_guid(bits)))
                    hd = sb.fh2_header(bytes(drawn))
                    drawn[hd['v'] + 33] = 0x12 if fh5_srgb(bits) else 0
                    files[entry] = bytes(drawn)
                    note = (f'drawn again as {hd["fmt"]} {hd["w"]}x{hd["h"]}, {hd["mips"]} mips ({base}\'s own '
                            f'{theirs}\'s header): {none}')
            except (struct.error, IndexError, KeyError) as e:
                raise ValueError(f'FH5 picture {file} not read ({type(e).__name__}: {e})')
            made[file] = (entry, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\'))
            report['made'][file] = note
        path, how = made[file][1], 'FH5\'s, in the pack'
    report['pictures']['sheet'] = (file, how)
    if custom:
        # the library material reads the cut-out from a picture of its own, where FH5's sheet has it in its alpha:
        # that channel drawn as an opacity map, or the cut-out switched off for a sheet that is opaque all over
        okey = file + '|opacity'
        if okey not in made:
            bits = (car.read(file) if car is not None else None) or five.picture(file)
            try:
                alpha = sb.decode_fh6_image(bits).convert('RGBA').getchannel('A') if bits is not None else None
            except (ValueError, struct.error, IndexError, KeyError, OSError):
                alpha = None
            if alpha is None:
                raise ValueError(f'FH5 picture {file} not read for its cut-out')
            if alpha.getextrema()[0] >= 250:
                made[okey] = None
            else:
                entry = f'Textures/Symbols/Swatches/{base}_' + (
                    file.replace('_diff_', '_opac_') if '_diff_' in file else 'opac_' + file)
                try:
                    files[entry], note = fh2_drawn(
                        two, bits, 'bc4', alpha.convert('RGBA'),
                        hashlib.md5(bytes(sb.texture_guid(bits)) + b'opacity').digest())
                except (struct.error, IndexError, KeyError, OSError) as e:
                    raise ValueError(f'the cut-out of {file} not made ({type(e).__name__}: {e})')
                made[okey] = (entry, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\'))
                report['made'][fb._file(entry)] = note + ', the sheet\'s alpha'
    try:
        data = fm.mati_texture(data, fm.GAUGE_DIFF, path)
        shader5, lib5 = five.material(rel_of(fm.material_path({'data': mati_bytes})))
        eff5 = {**five.defaults(shader5), **lib5, **own5}
        if custom:
            cut = made[file + '|opacity']
            if cut:
                data = fm.mati_texture(data, CUSTOM_CUT, cut[1])
            report['pictures']['cut-out'] = (fb._file(cut[0]), 'the sheet\'s alpha, in the pack') if cut else (
                '', 'none: the sheet is opaque all over')
            for h, on in ((CUSTOM_SHEET_ON, 1), (CUSTOM_CUT_ON, int(bool(cut)))):
                if known2.get(h) in (3, 4):
                    data = fm.mati_set(data, h, (on,), known2[h])
        for h in () if custom else SYMBOL_OWN:
            # what FH5's MatI sets itself, and what the copied MatI sets that FH5's leaves to its material; on a
            # material of the other kind (a door tag on the car's symbols material) what its file has otherwise too
            n = struct.calcsize(fb.FORMATS.get(known2.get(h), '<i'))
            other = not mine and h in eff5 and h in file2 and file2[h][1][:n] != eff5[h][1][:n]
            if (h in own5 or h in own2 or other) and h in eff5 and known2.get(h) in fb.FORMATS:
                fmt = fb.FORMATS[known2[h]]
                data = fm.mati_set(data, h, struct.unpack(fmt, eff5[h][1][:struct.calcsize(fmt)]), known2[h])
        report['left'] = sorted(fb._NAME.get(h, f'{h:08x}') for h in own5 if h != DAY5 and h not in SYMBOL_OWN)
    except SystemExit as e:
        raise ValueError(str(e))
    fb.check(data)
    return data, files, report


# -------------------------------------------------------------------------------------------------------- lit lenses
# FH5's lit lamp glasses are FH2's own under new names, on the same shaders (LIT5). Over the 237 cars both games have,
# MatIs paired by model file and MatI name (scripts lens_pairs.py, param_match.py in the FH5 probe's folder):
#   exterior_litglass/gls_ml_ch1_custom  is basematerials/gls_customlitnormopach1_002 on 205 of 316 pairs
#   exterior_litglass/gls_ch1_custom     is basematerials/gls_customlitnormopach1_001 on 124 of 235
#   exterior_litglass/gls_ch1_flat       is basematerials/gls_customlitch1_001        on 121 of 152
# and on those pairs what FH5's MatI sets itself is what FH2's has: the pattern's relief picture on 95% and 89%, its
# opacity picture 93% and 84%, the light map 85%, 75% and 81% (pictures by the GUID in the file name), the tilings
# 85 to 96%, the two opacities 75 to 90%, the brightness 39 to 63% (FH5 set some lower), the glass colour the same
# kind (red, amber, neither) on 95 to 98% and within 0.03 on 71 to 83% (FH5's reds are 0.871 where FH2's are 0.578).
# The numbers have the same names in both games; the pictures and tilings have FH5's new names (LIT_PARAMS, each the
# FH2 parameter that agrees most often).
# The material map can't give these: its stand-in is a stock MatI as it is, and a stock MatI of a custom glass has
# another car's pattern. So it gives a glass that fits unset (gls_sealedbeam_014, gls_clear), which never lights: a
# converted car's lenses were dark, only the bulbs behind them lit. convert_lens() makes the FH2 MatI instead: a stock
# MatI of FH2's own material (fh6_model.lit_donor(): the base car's first), with
#  - every picture, tiling and number FH5's MatI sets itself (LIT_PARAMS, LIT_SAME), FH2's own picture where it has
#    one of that file name or GUID, else FH5's made into the pack;
#  - the glass's and the light's colour FH2's own red or amber for a red or amber one (FH2's gls_red and gls_amber,
#    and its lit lenses' 0.578, 0.002, 0 and 0.624, 0.178, 0), FH5's own for another;
#  - the light it follows FH5's, as FH2's code (fh6_model.light_code5(): a turn signal by the part's side);
#  - whatever else the copied MatI set put back to its material's own (it was another car's).
# Not carried: the damage map, the gloss, and FH5's second light and multiply mask, which FH2's shaders don't have.
LIT5 = {'exterior_litglass/gls_ml_ch1_custom.materialbin': 'basematerials/gls_customlitnormopach1_002.materialbin',
        'exterior_litglass/gls_ch1_custom.materialbin': 'basematerials/gls_customlitnormopach1_001.materialbin',
        'exterior_litglass/gls_ch1_flat.materialbin': 'basematerials/gls_customlitch1_001.materialbin'}
# by shader (the same name in both games): {FH5's parameter: FH2's}, and what each picture is called in the log
LIT_PARAMS = {
    'glm_ch1_illuminatingglass': {
        fb.crc('CH1NormalMap_Texture'): 0xc8c811ce, fb.crc('Alpha_Texture'): 0x57d9d49e, fb.crc('LightMap_Texture'): 0x35c82561,
        fb.crc('CH1NormalMap_Tiling'): 0xdab40cea, fb.crc('Alpha_Tiling'): 0x7495f9ac, fb.crc('LightMap_Tiling'): 0xb879d9f0},
    'gls_ch1glossopacityemissive': {
        fb.crc('Normal_Texture'): 0x8c658791, fb.crc('Alpha_Texture'): 0x57d9d49e, fb.crc('LightMap_Texture'): 0x35c82561,
        fb.crc('Normal_Tiling'): 0x730f2086, fb.crc('Alpha_Tiling'): 0x7495f9ac, fb.crc('LightMap_Tiling'): 0xb879d9f0,
        0xeebab966: 0xbb022974},
}
LIT_ROLES = {0xc8c811ce: 'pattern', 0x8c658791: 'pattern', 0x57d9d49e: 'opacity', 0x35c82561: 'light map'}
LIT_GLASS, LIT_GLOW = 0x1925d9bf, 0x9bced46e  # GlassColorColorParam, IlluminationColorColorParam: the same in both
# the numbers with one name in both games: the two colours, the brightness, the two opacities, UseMapColorSwichBool
LIT_SAME = (LIT_GLASS, LIT_GLOW, 0x6f45c5f1, 0xc20eba8d, 0x2939018e, 0xff67ee82)
LIT_GLOWS = {'red': (0.57758, 0.00152, 0.0, 1.0), 'amber': (0.62396, 0.17789, 0.0, 1.0)}  # FH2's lit lenses' own
# FH5's light 70 is a turn signal in FH2's own car on 860 of 1,184 pairs, but not on a red glass: of 20 such, FH2 has
# 2 on a turn signal, 7 on its light 26 (the M5 '88's red reflector) and 5 on the running lights. So a red glass on
# FH5's 70 follows FH2's 26 and doesn't flash with the indicators.
LIT_RED_70 = 26
# The light map FH5's MatI names can be one FH2 hasn't got and that can't be made an FH2 picture (14 of 837 over
# the cars both games have: seven small ones FH2 has no picture of that kind and size to make them on, and seven
# that FH5's own library hasn't got). FH2's material's own light map is the stand-in with the letters "CH_1",
# so the lens lit as those letters (the Trans Am '77's headlamp glass, light_025_mask). FH2's plain white mask
# in its place: the whole lens lights.
# The white one is the library masks' whitelightmap, the one FH2's own lit lenses set (16 of its stock MatIs of
# gls_customlitch1_001; none the damage folder's whitemask, which lit an FH6 lens not at all, 2026-12-11).
LIT_LIGHT_MAP, LIT_WHITE = 0x35c82561, 'whitelightmap_mask_40133536-fab0-4162-91dd-7f858941ddd4.swatchbin'


def fh2_own_picture(two, picture):
    """FH2's library picture (its game path) for an FH5 picture: the one of that file name, else the one with its
    GUID where FH2 has just one; None where FH2 has neither."""
    file = fb._file(picture or '')
    if file in two.pictures:
        return two.pictures[file]
    return fh2_by_guid(two, picture, '')


def convert_lens(content, mount, base, mati_bytes, car, made=None, part='', name=''):
    """One FH5 lit lens MatI (the blob's data) -> (FH2 MatI data, {zip entry: swatchbin bytes}, report), as
    convert_dial(): a stock MatI of FH2's own lit glass with what FH5's MatI sets. `part`: the model's name (a turn
    signal's side is told by it) and `name` the MatI's. Raises ValueError (FH2's material on another shader, no stock
    MatI of it to copy)."""
    five, two = fb.fh5_side(content), fb.fh2_side(mount)
    made = {} if made is None else made
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    own5 = fb.records(inner['MTPR']['data'])
    path5 = fm.material_path({'data': mati_bytes}) or ''
    target = LIT5[rel_of(path5)]
    shader5 = five.material(rel_of(path5))[0]
    if target not in two.materials:
        raise ValueError(f'FH2 has no {target}')
    shader2, lib2 = two.materials[target]
    if shader2 != shader5 or shader2 not in LIT_PARAMS:
        raise ValueError(f'FH2\'s {target} is on {shader2}, FH5\'s material on {shader5}')
    donor = fm.lit_donor(mount, base, fm.LIB + target)
    if not donor:
        raise ValueError(f'no stock FH2 MatI of {target} to copy')
    data = donor[0]
    try:
        own2 = fb.records(next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR'))
    except (StopIteration, ValueError, struct.error, IndexError):
        raise ValueError(f'the stock MatI of {target} ({donor[1]}) not read')
    def2, known2 = {**two.defaults(shader2), **lib2}, two.known(shader2)
    back = {h2: h5 for h5, h2 in LIT_PARAMS[shader2].items()}
    back.update({h: h for h in LIT_SAME})
    files = {}
    report = {'class': 'lens', 'template': f'{target[:-12]} ({donor[1]})', 'pictures': {}, 'made': {}, 'left': []}

    def picture(src):
        """(FH2 game path, how) for an FH5 picture, made into the pack where FH2 has none; None where it can't be."""
        file = fb._file(src)
        hit = fh2_own_picture(two, src)
        if hit:
            return hit, 'FH2\'s own'
        if file not in made:
            bits = car.read(file) if car is not None else None
            if bits is None:
                bits = five.picture(file)
            if bits is None:
                return None
            entry = f'Textures/Lenses/Swatches/{base}_{file}'
            try:
                files[entry], note = fh2_picture(two, bits)
            except (ValueError, struct.error, IndexError, KeyError):
                return None
            made[file] = (entry, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\'))
            report['made'][file] = note
        return made[file][1], 'FH5\'s, in the pack'

    def numbers(rec, fmt):
        return struct.unpack(fmt, rec[1][:struct.calcsize(fmt)]) if rec and fb.FORMATS.get(rec[0]) == fmt else None

    lights = (fm.LIGHT2, fm.SECOND2, fm.DUAL2, fm.EMISSIVE2)
    try:
        for h2 in dict.fromkeys(list(back) + list(own2)):
            if h2 in lights:
                continue
            t2 = known2.get(h2, own2.get(h2, (None, None))[0])
            rec5 = own5.get(back[h2]) if h2 in back else None
            if t2 == 6:
                got = picture(rec5[1]) if rec5 and rec5[0] == 6 and fb._file(rec5[1]) else None
                if got is None and rec5 and rec5[0] == 6 and fb._file(rec5[1]):
                    report['left'].append(f'{LIT_ROLES.get(h2, f"{h2:08x}")} {fb._file(rec5[1])} (FH2 has none and it can\'t be made)')
                if (got is None and h2 == LIT_LIGHT_MAP and rec5 and rec5[0] == 6 and fb._file(rec5[1])
                        and LIT_WHITE in two.pictures):
                    got = (two.pictures[LIT_WHITE], 'FH2\'s plain white, the whole lens lit (FH5\'s can\'t be made)')
                if got is None:  # none of FH5's: its material's own, where the copied MatI named another car's
                    if h2 not in own2 or def2.get(h2, (None,))[0] != 6:
                        continue
                    got = (def2[h2][1], 'its material\'s own')
                data = fm.mati_texture(data, h2, got[0])
                if h2 in LIT_ROLES:
                    report['pictures'][LIT_ROLES[h2]] = (fb._file(got[0]), got[1])
            elif t2 in fb.FORMATS and t2 != 6:
                fmt = fb.FORMATS[t2]
                values = numbers(rec5, fmt)
                if values is not None and h2 in (LIT_GLASS, LIT_GLOW):
                    tint = fm.tint_name(*values[:3])
                    if tint and h2 == LIT_GLOW:
                        values = LIT_GLOWS[tint]
                    elif tint:
                        own = numbers(two.materials.get(f'basematerials/gls_{tint}.materialbin', ('', {}))[1].get(LIT_GLASS), fmt)
                        values = own or values
                if values is None:  # not FH5's to say: its material's own, where the copied MatI set another car's
                    values = numbers(def2.get(h2), fmt) if h2 in own2 else None
                if values is None:
                    continue
                data = fm.mati_set(data, h2, values, t2)
        code = fm.light_code5(mati_bytes, part, name, path5)
        glass5 = numbers(own5.get(LIT_GLASS), '<4f')
        if code and code[0] in (70, 72) and glass5 and fm.tint_name(*glass5[:3]) == 'red':
            code = (code[0], LIT_RED_70)
        if code:
            # light_set() writes in place and leaves the tail's CRC stale; setting the code again redoes it
            data = fm.mati_set(fm.light_set(data, code[1]), fm.LIGHT2, (code[1],))
            report['pictures']['light'] = (str(code[1]), f'FH5\'s {code[0]} as FH2\'s {code[1]}')
    except SystemExit as e:
        raise ValueError(str(e))
    fb.check(data)
    return data, files, report


# ---------------------------------------------------------------------------------------------- embossed and cut-out
# FH5's embossed and cut-out materials stand where FH2 has template materials each car fills in: relief symbols on
# switches, embossed leather, chrome and painted lettering, meshes and grilles cut out by an opacity picture. Over
# the 237 cars both games have, MatIs paired by model file and MatI name (scripts pair_mats.py, param_match.py,
# emb_policy.py in the FH5 probe's folder), FH2's own car has each FH5 material on one FH2 material most often
# (EMB5: 585 of 803 pairs, 319 of 529, 344 of 397, 297 of 335, 262 of 309, 251 of 476, 289 of 310, 105 of 187), and
# on those pairs what FH5's MatI sets itself is what FH2's has:
#  - the relief picture (Normal_Texture, FH2's 0x8c658791) on 92 to 98% and the opacity picture (Alpha_Texture,
#    0x57d9d49e) on 91 to 98%, by file name or GUID; the shading picture (LocalAO_Texture, 0x7fda2f1b) on 99% where
#    FH5 has one (interior_misc/paint_embossed_alpha: FH5's other embossed materials have none, FH2's own cars have
#    one of their own on about two thirds);
#  - their tilings (Normal_Tiling 0x730f2086, Alpha_Tiling 0x7495f9ac, LocalAO_Tiling 0x75d6e294) and the relief's
#    height (0xeebab966, FH2's 0xbb022974) on 97 to 100%;
#  - the three switches under their own names (CH1NormalMapSwitchBool, CH1OpacityMaskSwitchBool,
#    CH1LocalAOSwitchBool) on 97 to 100%;
#  - the gloss as the finish rule counts it (fh2_gloss()) on 97 to 99%, the colour (DiffuseColorGroupColorParam,
#    the same name) within 0.02 on 62 to 82% (FH5's were set anew, most often brighter);
# and what FH5's MatI leaves unset is FH2's material's own value, not FH5's library file's (the two files differ:
# a relief height of 1 against 2, the opacity switch off against on; FH2's own car has its material's).
# The material map can't give a template (a stock MatI as it is shows the template's placeholder letters), so it
# gave a plain material: the part lost its symbol, its lettering or its holes. convert_embossed() makes the FH2 MatI
# instead: a stock MatI of FH2's material with no settings of its own (fh6_model.find_donors(): every one of the
# eight has some), with
#  - every picture FH5's MatI names, FH2's own where its library has one of that file name or GUID, else FH5's made
#    into the pack block for block (Textures/Embossed/Swatches);
#  - the tilings, the height, the switches, the colour, the gloss, a metal's colour and the reflection's tint FH5's
#    MatI sets itself; a black darker than any FH2 material's is FH2's black;
#  - a switch turned off where it would show the template's placeholder: FH2's templates name defaultch pictures
#    (green "CH" letters) for each picture a car is to give, so the relief, the cut-out or the shading is on only
#    where the MatI gives a picture of its own;
#  - the shading picture FH5's embossed shader hasn't got, where FH2's library has it: beside a relief picture of
#    its own FH2 keeps the shading under the same name (screw_036_nrml_... and screw_036_lcao_...), and of FH2's own
#    1,479 MatIs on these materials whose relief picture has one such sibling, 1,061 name it (scripts
#    ao_sibling.py). A relief picture of the car's own has none, so there the shading is off: the baked shadow
#    round a symbol that FH2's own car has is not there.
# Not carried: FH5's 0xc8956f55 (a switch FH2's shaders don't take), and the gloss, colour or metal colour that only
# FH5's library file gives (the FH2 material's own stands).
EMB5 = {
    'interior_plastic/plastic_embossed_alpha.materialbin': 'interiorengine/plastic_embossed_alpha.materialbin',
    'interior_metal/metal_embossed_alpha.materialbin': 'interiorengine/chrome_alpha.materialbin',
    'interior_misc/paint_embossed_alpha.materialbin': 'interiorengine/metalpainted_alpha.materialbin',
    'interior_leather/leather_embossed_alpha.materialbin': 'interiorengine/leather_embossedch1_001.materialbin',
    'interior_plastic/plastic_embossed.materialbin': 'interiorengine/plastic_embossed.materialbin',
    'exterior_metal/metal_ch1_custom.materialbin': 'basematerials/chrome_alpha.materialbin',
    'exterior_metal/painted_metal_ch1.materialbin': 'basematerials/metalpainted_alpha.materialbin',
    'exterior_plastic/plastic_ch1_custom.materialbin': 'basematerials/plastic_embossed_alpha.materialbin',
    # FH2's own two under their old names, which a few FH5 cars still use (5 and 7 MatIs on 4 cars each of the 237
    # both games have: the M5 '88's door jamb sticker); on FH2's own shader, and FH2's own car has them on these 4
    # times of 5 and 6 of 7. The map's rows for them are wrong (interior_lod1, which names no picture)
    'exterior_donotuse/int_strdsymbols_007.materialbin': 'basematerials/int_strdsymbols_007.materialbin',
    'exterior_donotuse/int_symbolscustom_001.materialbin': 'basematerials/int_symbolscustom_001.materialbin',
    # Found by counting every FH5 material over all 933 cars against what FH2's own cars have in that place (scratch
    # pass_population.py, pass_passed_over.py, pass_param.py): templates the map passed over for a plain stand-in.
    # Anodised metal trim with a relief, a cut-out and a tint of its own (5,847 MatIs over all cars, 68 on the second;
    # FH2's own car has aluminum_anodisedalpha_001 on 80 of 89 pairs and 4 of 8). The map gave a coloured plastic.
    # What FH5's MatI sets is FH2's under the same names: the tint on 74 of 74, the relief's height on 36 of 36, each
    # switch on all but one or two, the pictures by name or GUID
    'interior_metal/metal_anodized_alloptions.materialbin': 'interiorengine/aluminum_anodisedalpha_001.materialbin',
    'interior_metal/metal_anodized_ch1normrtint.materialbin': 'interiorengine/aluminum_anodisedalpha_001.materialbin',
    # FH2's embossed fabric under its old name (294 and 41 MatIs; FH2's own car has it on 146 of 147 pairs and 24 of
    # 24), on FH2's own shader. The map gave a symbols material and a satin chrome
    'interior_donotuse/fabric_embossedch1_001.materialbin': 'interiorengine/fabric_embossedch1_001.materialbin',
    'donotuse/fabric_embossedch1_001.materialbin': 'basematerials/fabric_embossedch1_001.materialbin',
    # Plastic with a relief over a grain (334 and 68 MatIs; FH2's own car has plastic_embossed_002 on 104 of 106 pairs
    # and 4 of 5), on the same shader in both games. The map gave a screw's material and black plastic
    'interior_plastic/plastic_textured_embossed.materialbin': 'interiorengine/plastic_embossed_002.materialbin',
    'exterior_plastic/plastic_ch2texture_ch1emboss.materialbin': 'basematerials/plastic_embossed_002.materialbin',
    # FH2's own materials under their old names, each on FH2's shader, that no stock MatI has with nothing set (so
    # the map could give none of them, and gave a red glass for the aluminium and a symbols sheet for the screws):
    # 249, 87, 168, 127, 52, 79, 40 and 21 MatIs; FH2's own car has the material of the same name on 106 of 112
    # pairs, 42 of 43, 13 of 13, 62 of 62, 10 of 10, 48 of 55, 21 of 21 and 10 of 10. The MatI is made of a stock
    # one with its settings taken off (EMB_STOCK, _emb_donor())
    'interior_donotuse/aluminum_alpha_gloss.materialbin': 'interiorengine/aluminum_alpha_gloss.materialbin',
    'interior_donotuse/chrome_alpha_gloss.materialbin': 'interiorengine/chrome_alpha_gloss.materialbin',
    'screws/screwpainted_003.materialbin': 'basematerials/screwpainted_003.materialbin',
    'screws/screwpainted_001.materialbin': 'basematerials/screwpainted_001.materialbin',
    'screws/screwpainted_002.materialbin': 'basematerials/screwpainted_002.materialbin',
    'interior_donotuse/screwpainted_001.materialbin': 'interiorengine/screwpainted_001.materialbin',
    'exterior_donotuse/leather_embossedch1_001.materialbin': 'basematerials/leather_embossedch1_001.materialbin',
    'exterior_donotuse/chrome_alpha_diffusecolor.materialbin': 'basematerials/chrome_alpha_diffusecolor.materialbin',
    # A second batch of the same kind, from the same counts.
    # Leather with a relief over a grain (256 MatIs; FH2's own car has leather_embossedch1_002 on 85 of 87 pairs). FH5's
    # shader is another, but its MatI sets FH2's parameters under FH2's names: the two reliefs and the mask, their
    # tilings, the colour and the two heights (EMB_ALIAS: 42 of 43 and 42 of 42 pairs). The map gave a perforated leather
    'interior_leather/leather_textured_embossed.materialbin': 'interiorengine/leather_embossedch1_002.materialbin',
    # Black chrome with a relief and a cut-out (411 MatIs; FH2's own car has blackchrome_embossedalpha on 9 of 14 pairs
    # and an anodised metal of the same shader on 4), one shader in both games. The map gave a frame's material
    'exterior_metal/blackchrome_ch1_custom.materialbin': 'basematerials/blackchrome_embossedalpha.materialbin',
    # A sticker of the car's own on the body or a wheel (523 MatIs; FH2's own car has int_symbolscustom_001 on 30 of 47
    # pairs and int_strdsymbols_007, its twin with a stock sheet, on 10). The map gave car paint, so the sticker was
    # a patch of the body's colour
    'exterior_misc/sticker_cutsom.materialbin': 'basematerials/int_symbolscustom_001.materialbin',
    # Metal with a printed or painted part (pedals, plaques, vents: 337 MatIs; FH2's own car has
    # chrome_alpha_diffusecolor on 29 of 49 pairs, the rest one badge each). The map gave a rough black plastic
    'interior_metal/metal_nonmetalmix.materialbin': 'interiorengine/chrome_alpha_diffusecolor.materialbin',
    # A sticker in the cabin or the engine bay (301 MatIs; FH2's own car has int_strdsymbols_007 on 17 of 25 pairs and
    # int_symbolscustom_001, the same shader, on 4). FH5's shader has one picture, the print with its cut-out in its
    # alpha (Diffuse_Texture). The map gave FH2's standard symbols sheet, so a piece of that sheet showed instead
    'interior_misc/sticker.materialbin': 'interiorengine/int_strdsymbols_007.materialbin',
    # Plastic with a print and a relief (391 MatIs: plaques, shift patterns, speaker grilles; FH2's own car has
    # int_symbolscustom_001 on 14 of 45 pairs, and the embossed fabric or int_strdsymbols_007, both the same kind on
    # the same shader, on 13 more). FH5 calls the print CH1DiffuseTexture_Texture. The map gave a stock symbols sheet
    'interior_plastic/plastic_embossed_diffusemap.materialbin': 'interiorengine/int_symbolscustom_001.materialbin',
    # Livery paint: car paint with a decal in it (a stripe, a script, a maker's emblem on a shell over the body: 2,084
    # MatIs, and 193 in the cabin). One shader in both games (carpaint_standard), and the MatI sets FH2's parameters
    # under FH2's names: the decal's colour picture and its cut-out, their two switches, the stripe's colour and
    # whether the player's own livery shows on it. FH2's own car has carpaint_livery on 193 of 216 pairs, with the
    # same value where both set one (122 of 128, 115 of 115, 72 of 72, 54 of 54, 48 of 49). It is not folded into the
    # car's one paint MatI (fh6_model.finish() takes only carpaint.materialbin), and the carbin made from FH5's gives
    # it FH5's paint zone by its name: the stripes' zone on 133 of 176 MatIs of the cars both games have, as FH2's
    # own carbin gives its own (the same zone on 132 of 134 pairs; scratch livery_zones.py). The map gave plain car
    # paint, so the decal was not shown, or was a patch in the stripes' colour
    'exterior_misc/carpaint_livery.materialbin': 'basematerials/carpaint_livery.materialbin',
    'interior_misc/carpaint_livery.materialbin': 'interiorengine/carpaint_livery.materialbin',
}
# a stock MatI of each of those last (car:model:MatI name, its name once in its model), to take the settings off
EMB_STOCK = {
    'interiorengine/aluminum_alpha_gloss.materialbin': 'AUD_RS6_15:dashPad_a:aluminum_alpha_gloss',
    'interiorengine/chrome_alpha_gloss.materialbin': 'CHE_Chevelle_70:doorCardLF_a:chrome_alpha_gloss',
    'basematerials/screwpainted_001.materialbin': 'ALF_33Stradale_68:doorJambLF_a:screwpainted_001',
    'basematerials/screwpainted_002.materialbin': 'FER_250GTO_64:doorJambLF_a:screwpainted_002',
    'basematerials/screwpainted_003.materialbin': 'BMW_X5M_11:doorJambLF_a:screwpainted_003',
    'interiorengine/screwpainted_001.materialbin': 'CHE_CamaroZ28_70:dashPad_a:screwpainted_001',
    'basematerials/leather_embossedch1_001.materialbin': 'JAG_XKRS_12:JAG_caliperRF_002:leather_embossedch1_001',
    'basematerials/chrome_alpha_diffusecolor.materialbin': 'DOD_ChallengerHemi_70:bodyGascap_a:chrome_alpha',
    'interiorengine/leather_embossedch1_002.materialbin': 'NIS_GTR_12:doorCardLF_a:Leather_embossedCH1_002',
    'basematerials/blackchrome_embossedalpha.materialbin': 'JAG_XKRS_12:fendersCustom_a:blkplastic_sgl',
    'interiorengine/chrome_alpha_diffusecolor.materialbin': 'FER_250GTLusso_63:CenterConsoleStructure_a:chrome_alpha_diffuseColor',
    'interiorengine/carpaint_livery.materialbin': 'ARI_Atom_13:CenterConsoleBezels_a:carpaint_livery',
}
# those take a colour picture as well (a sticker's print, a fabric's pattern), under FH2's DiffuseATexture and its
# own switch
EMB_SHEETED = ('basematerials/int_strdsymbols_007.materialbin', 'basematerials/int_symbolscustom_001.materialbin',
               'interiorengine/fabric_embossedch1_001.materialbin', 'basematerials/fabric_embossedch1_001.materialbin',
               'interiorengine/int_strdsymbols_007.materialbin', 'interiorengine/int_symbolscustom_001.materialbin')
# FH2 materials whose MatI also takes whatever else FH5's sets itself that FH2's shader has under the same name
# (fh5_badges.fh2_hash(), EMB_ALIAS): the anodised metal's gloss picture, its tint picture and their switches
EMB_BYNAME = ('interiorengine/aluminum_anodisedalpha_001.materialbin', 'interiorengine/aluminum_alpha_gloss.materialbin',
              'interiorengine/chrome_alpha_gloss.materialbin', 'interiorengine/chrome_alpha_diffusecolor.materialbin')
# ... and those on one shader in both games, where that is all there is to do: each parameter FH5's MatI sets, under
# FH2's name for it. Both games' files name the same pictures to be replaced, so nothing is switched off here
EMB_SAME = ('interiorengine/plastic_embossed_002.materialbin', 'basematerials/plastic_embossed_002.materialbin',
            'interiorengine/leather_embossedch1_002.materialbin', 'basematerials/carpaint_livery.materialbin',
            'interiorengine/carpaint_livery.materialbin')
# FH5 parameters with no name in its shader files, by the FH2 one that has their value on the shared cars (62 of 62
# and 45 of 45 pairs of plastic_embossed_002; the relief's height)
EMB_ALIAS = {0xae0b41f9: 0xd5f1d09e, 0x0d5dc750: 0x3f770dfc, 0xeebab966: 0xbb022974}
# the print, under each name FH5's shaders have for it (a sticker's Diffuse_Texture, an embossed plastic's
# CH1DiffuseTexture_Texture)
EMB_SHEET = {fb.crc(n): (0x6dd98cd9, 'colour picture', 0x04f8f9fa)
             for n in ('DiffuseA_Texture', 'Diffuse_Texture', 'CH1DiffuseTexture_Texture')}
# FH5's picture parameter: (FH2's, what it is called in the log, the switch that turns it on: the same in both)
EMB_PICTURES = {fb.crc('Normal_Texture'): (0x8c658791, 'relief', 0x553d641d),
                fb.crc('Alpha_Texture'): (0x57d9d49e, 'cut-out', 0xa6bf15e8),
                fb.crc('LocalAO_Texture'): (0x7fda2f1b, 'shading', 0xe876ddcc)}
# FH5's number parameter: FH2's (tilings, the relief's height, the reflection's tint, a metal's colour)
EMB_NUMBERS = {fb.crc('Normal_Tiling'): 0x730f2086, fb.crc('Alpha_Tiling'): 0x7495f9ac,
               fb.crc('LocalAO_Tiling'): 0x75d6e294, 0xeebab966: 0xbb022974, 0x0e29312a: 0x0e29312a,
               0x1f9b6488: 0x1f9b6488}
EMB_COLOUR = 0xf51639be  # DiffuseColorGroupColorParam in both
EMB_UNSET = (0.0, 1.0, 0.0)  # the colour a template's file has for "the car is to set this": green
EMB_SHADING = 0x7fda2f1b  # FH2's shading (local AO) picture
_SIBLING = {}


def fh2_shading_sibling(two, relief):
    """FH2's library shading picture (its game path) that goes with a library relief picture (its path or file
    name): the one named as it is with _lcao_ for _nrml_, where the library has just one; else None."""
    if id(two) not in _SIBLING:
        index = {}
        for name, path in two.pictures.items():
            if '_lcao_' in name:
                index.setdefault(name.split('_lcao_')[0], []).append(path)
        _SIBLING[id(two)] = index
    file = fb._file(relief or '')
    hits = _SIBLING[id(two)].get(file.split('_nrml_')[0], ()) if '_nrml_' in file else ()
    return hits[0] if len(hits) == 1 else None


def fh2_cut_sibling(two, sheet):
    """FH2's library cut-out picture (its game path) that goes with a library print (its path or file name): the one
    named as it is with _opac_ for _diff_, where the library has just one; else None."""
    key = (id(two), 'opac')
    if key not in _SIBLING:
        index = {}
        for name, path in two.pictures.items():
            if '_opac_' in name:
                index.setdefault(name.split('_opac_')[0], []).append(path)
        _SIBLING[key] = index
    file = fb._file(sheet or '')
    hits = _SIBLING[key].get(file.split('_diff_')[0], ()) if '_diff_' in file else ()
    return hits[0] if len(hits) == 1 else None


def fh5_shading_sibling(five, car, relief):
    """The file name of FH5's shading picture that goes with one of its relief pictures (a path or file name), named
    as it is with _lcao_ for _nrml_: the one in the car's own zip, else the one in FH5's library, where there is
    just one; else None. FH5's embossed MatIs name no shading picture, but its files still have them: of 553 MatIs
    with such a library picture that FH2's own car has too, FH2's names that very picture on 338, none or a
    stand-in on 126 and another on 87 (scripts ao_sibling5.py in the FH5 probe's folder)."""
    file = fb._file(relief or '')
    if '_nrml_' not in file:
        return None
    stem = file.split('_nrml_')[0] + '_lcao_'
    own = [n for n in car._names if n.startswith(stem)] if car is not None else []
    if own:
        return own[0] if len(own) == 1 else None
    if id(five) not in _SIBLING:
        five.picture('')  # reads the names of its library's pictures
        index = {}
        for name in five._pics:
            if '_lcao_' in name:
                index.setdefault(name.split('_lcao_')[0] + '_lcao_', []).append(name)
        _SIBLING[id(five)] = index
    hits = _SIBLING[id(five)].get(stem, ())
    return hits[0] if len(hits) == 1 else None


def _emb_donor(mount, base, target):
    """A stock FH2 MatI of the library material `target` with no settings of its own: (data, where from), or None."""
    key = ('embossed', mount, base.lower(), target)
    if key not in _TEMPLATE:
        _TEMPLATE[key] = fm.find_donors(mount, base, [fm.LIB + target]).get(fm.LIB + target)
        if not _TEMPLATE[key] and target in EMB_STOCK:
            # no stock MatI of it sets nothing: one that does, with its settings taken off. A MatI is its material's
            # path (MATI) and its settings (MTPR); one with none has an MTPR of thirteen zero bytes (a count, two
            # check sums, padding), as every stock MatI that sets nothing has
            blob, where = fm.stock_mati(mount, EMB_STOCK[target])
            if (fm.material_path(blob) or '').endswith('/' + target):
                inner = fm.read_bundle(blob['data'])[1]
                for b in inner:
                    if b['tag'] == 'MTPR':
                        b['data'] = bytes(13)
                _TEMPLATE[key] = (fm.write_bundle(inner), where + ', its settings taken off')
    return _TEMPLATE[key]


def convert_embossed(content, mount, base, mati_bytes, car, made=None):
    """One FH5 embossed or cut-out MatI (the blob's data) -> (FH2 MatI data, {zip entry: swatchbin bytes}, report),
    as convert_dial(): a stock MatI of FH2's own template material (EMB5) with what FH5's MatI sets itself (see
    above). A MatI that names no picture of its own comes out the template with its switches off: a plain material
    of FH5's colour and gloss. Raises ValueError (FH2 has no stock MatI of the material to copy)."""
    five, two = fb.fh5_side(content), fb.fh2_side(mount)
    made = {} if made is None else made
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    own5 = fb.records(inner['MTPR']['data'])
    rel5 = rel_of(fm.material_path({'data': mati_bytes}) or '')
    target = EMB5[rel5]
    if target not in two.materials:
        raise ValueError(f'FH2 has no {target}')
    shader2, lib2 = two.materials[target]
    def2, known2 = {**two.defaults(shader2), **lib2}, two.known(shader2)
    lib5 = five.material(rel5)[1]
    donor = _emb_donor(mount, base, target)
    if not donor:
        raise ValueError(f'no stock FH2 MatI of {target} to copy')
    data = donor[0]
    files = {}
    report = {'class': 'embossed', 'template': 'FH2\'s own materials of their kind',
              'pictures': {'material': (target[:-12], target[:-12])}, 'made': {}, 'left': []}

    def picture(src, role):
        """(FH2 game path, how) for an FH5 picture, made into the pack where FH2 has none (block for block, or drawn
        again where FH2 has no texture of its kind); None where it can't be."""
        file = fb._file(src)
        hit = fh2_own_picture(two, src)
        if hit:
            return hit, 'FH2\'s own'
        if fb._blank(src):
            return None  # one of FH5's stand-in pictures, and FH2 has none of that name
        if file not in made:
            bits = car.read(file) if car is not None else None
            if bits is None:
                bits = five.picture(file)
            if bits is None:
                return None
            entry = f'Textures/Embossed/Swatches/{base}_{file}'
            try:
                try:
                    files[entry], note = fh2_picture(two, bits)
                except ValueError:
                    if role == 'colour picture' and not livery:
                        raise  # a colour picture isn't drawn again here
                    if role == 'colour picture':
                        # a livery's decal is: 4 of the 34 colour pictures FH2 hasn't got on the cars both games
                        # have are of a size FH2 has no texture of (scratch livery_pics.py)
                        files[entry], note = fh2_drawn(two, bits, 'bc1', srgb=fh5_srgb(bits))
                    else:
                        files[entry], note = fh2_drawn(two, bits, 'bc5' if role == 'relief' else 'bc4')
            except (ValueError, struct.error, IndexError, KeyError, OSError):
                return None
            made[file] = (entry, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\'))
            report['made'][file] = note
        return made[file][1], 'FH5\'s, in the pack'

    def numbers(rec, t2):
        """An FH5 record's values as FH2's type `t2` takes them, or None."""
        fmt = fb.FORMATS.get(t2)
        if not rec or not fmt or rec[0] == 6 or t2 == 6 or struct.calcsize(fb.FORMATS.get(rec[0], '')) != struct.calcsize(fmt):
            return None
        return struct.unpack(fmt, rec[1][:struct.calcsize(fmt)])

    def named(h2):
        """The file name of the picture FH2's parameter reads as things stand: the made MatI's, else its material's."""
        rec = shown.get(h2) or def2.get(h2)
        return fb._file(rec[1]) if rec and rec[0] == 6 else ''

    shown = {}
    same = target in EMB_SAME
    livery = target.endswith('/carpaint_livery.materialbin')
    roles = {} if same else {**EMB_PICTURES, **(EMB_SHEET if target in EMB_SHEETED else {})}
    try:
        for h5, (h2, role, _) in roles.items():
            rec5 = own5.get(h5)
            if not rec5 or rec5[0] != 6 or not fb._file(rec5[1]) or known2.get(h2) != 6:
                continue
            got = picture(rec5[1], role)
            if got is None:
                if not fb._blank(rec5[1]):
                    report['left'].append(f'{role} {fb._file(rec5[1])} (FH2 has none and it can\'t be made)')
                continue
            data = fm.mati_texture(data, h2, got[0])
            shown[h2] = (6, got[0])
            report['pictures'][role] = (fb._file(got[0]), got[1])
        relief = report['pictures'].get('relief', ('', ''))
        if EMB_SHADING not in shown and known2.get(EMB_SHADING) == 6 and relief[1] == 'FH2\'s own':
            sibling = fh2_shading_sibling(two, relief[0])
            if sibling:
                data = fm.mati_texture(data, EMB_SHADING, sibling)
                shown[EMB_SHADING] = (6, sibling)
                report['pictures']['shading'] = (fb._file(sibling), 'FH2\'s own, by the relief\'s name')
        if EMB_SHADING not in shown and known2.get(EMB_SHADING) == 6 and relief[0]:
            # FH5's own shading picture of the relief's name: FH2's of that name or GUID, else made into the pack
            rec5 = own5.get(fb.crc('Normal_Texture'))
            sibling = fh5_shading_sibling(five, car, rec5[1]) if rec5 and rec5[0] == 6 else None
            got = picture(sibling, 'shading') if sibling else None
            if got:
                data = fm.mati_texture(data, EMB_SHADING, got[0])
                shown[EMB_SHADING] = (6, got[0])
                report['pictures']['shading'] = (fb._file(got[0]), got[1] + ', by the relief\'s name in FH5')
        sheet5 = next((own5[h] for h in EMB_SHEET if h in own5), None)
        cut2 = EMB_PICTURES[fb.crc('Alpha_Texture')][0]
        alpha_cut = False
        print2 = report['pictures'].get('colour picture', ('', ''))
        if (target in EMB_SHEETED and print2[1] == 'FH2\'s own' and cut2 not in shown and known2.get(cut2) == 6
                and not own5.get(fb.crc('Alpha_Texture'))):
            # a print FH2's library has, and FH5's MatI names no cut-out: FH2's own cut-out picture of the print's name
            # (bmw_shifter_002_diff_... and bmw_shifter_002_opac_...), where the library has just one. FH2's own car
            # reads that very picture on 7 of the 7 such stickers it pairs with (scratch sticker_alpha.py)
            sibling = fh2_cut_sibling(two, print2[0])
            if sibling:
                data = fm.mati_texture(data, cut2, sibling)
                shown[cut2] = (6, sibling)
                report['pictures']['cut-out'] = (fb._file(sibling), 'FH2\'s own, by the print\'s name')
                alpha_cut = True
        if (target in EMB_SHEETED and 'colour picture' in report['pictures'] and cut2 not in shown
                and known2.get(cut2) == 6 and sheet5 and sheet5[0] == 6):
            # a sticker that names its print and no cut-out picture: FH5 keeps the cut-out in the print's own alpha (7
            # of 8 such prints on the cars both games have hold a shape there, and FH2's own car has a cut-out picture
            # beside the print on all 6 it pairs with; scratch sticker_alpha.py). That channel drawn as FH2's cut-out,
            # as the symbols rule draws a sheet's (convert_symbols()); a print opaque all over gets none
            file = fb._file(sheet5[1])
            okey = file + '|opacity'
            if okey not in made:
                made[okey] = None
                bits = (car.read(file) if car is not None else None) or five.picture(file)
                try:
                    alpha = sb.decode_fh6_image(bits).convert('RGBA').getchannel('A') if bits is not None else None
                    if alpha is not None and alpha.getextrema()[0] < 250:
                        entry = f'Textures/Embossed/Swatches/{base}_' + (
                            file.replace('_diff_', '_opac_') if '_diff_' in file else 'opac_' + file)
                        files[entry], note = fh2_drawn(two, bits, 'bc4', alpha.convert('RGBA'),
                                                       hashlib.md5(bytes(sb.texture_guid(bits)) + b'opacity').digest())
                        made[okey] = (entry, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\'))
                        report['made'][fb._file(entry)] = note + ', the print\'s alpha'
                except (ValueError, struct.error, IndexError, KeyError, OSError):
                    made[okey] = None
            if made[okey]:
                data = fm.mati_texture(data, cut2, made[okey][1])
                shown[cut2] = (6, made[okey][1])
                report['pictures']['cut-out'] = (fb._file(made[okey][0]), 'the print\'s alpha, in the pack')
                alpha_cut = True
        if not same and not any(not named(h2).startswith('defaultch') for h2 in shown):
            # no picture of its own that FH2 can read: the template with its three switches off is a plain
            # material of FH5's colour and gloss, which is what such a part is
            report['pictures']['plain'] = ('', 'no picture of its own')
        for h5, h2 in ({} if same else EMB_NUMBERS).items():
            values = numbers(own5.get(h5), known2.get(h2))
            if values is not None:
                data = fm.mati_set(data, h2, values, known2[h2])
        # the switches: FH5's MatI's own, else FH2's material's; off where the picture would be the template's letters
        for h5, (h2, role, switch) in roles.items():
            if known2.get(switch) not in (3, 4):
                continue
            now = numbers(def2.get(switch), known2[switch])
            want = numbers(own5.get(switch), known2[switch]) or now
            if h2 == cut2 and alpha_cut:
                want = (1,)  # a cut-out made of the print's alpha is there to cut
            if want is None:
                continue
            on = bool(want[0])
            if on and (not named(h2) or named(h2).startswith('defaultch')):
                on = False
                if own5.get(switch) and numbers(own5.get(switch), known2[switch])[0]:
                    report['left'].append(f'{role} switched off (FH5 has it on and gives FH2 no picture for it)')
            if now is None or bool(now[0]) != on:
                data = fm.mati_set(data, switch, (int(on),), known2[switch])
        # the colour: FH5's MatI's, or its file's where FH2's template has the green that stands for "to be set"
        rec = own5.get(EMB_COLOUR)
        mine2 = numbers(def2.get(EMB_COLOUR), known2.get(EMB_COLOUR))
        if rec is None and mine2 and all(abs(a - b) < 0.01 for a, b in zip(mine2[:3], EMB_UNSET)):
            rec = lib5.get(EMB_COLOUR)
        colour = numbers(rec, known2.get(EMB_COLOUR))
        if colour is not None and len(colour) == 4:
            if all(abs(a - b) < 0.01 for a, b in zip(colour[:3], EMB_UNSET)) and mine2:
                colour = None  # FH5's own "to be set": nothing to carry
            elif max(colour[:3]) < fm.BLACK2:
                colour = (fm.BLACK2,) * 3 + colour[3:]
            if colour is not None:
                data = fm.mati_set(data, EMB_COLOUR, colour, known2[EMB_COLOUR])
        gloss = _floats(own5.get(fm.GLOSS_A), 1)
        if gloss and known2.get(fm.GLOSS_A) == 2:
            data = fm.mati_set(data, fm.GLOSS_A, (fh2_gloss(gloss[0]),), 2)
        if same or target in EMB_BYNAME:
            # whatever else FH5's MatI sets itself, under FH2's name for it: a picture as the ones above (FH2's own
            # by name or GUID, else FH5's made into the pack), a gloss as FH2 counts it, a black as FH2's black
            done = {fm.GLOSS_A} if same else ({fm.GLOSS_A, EMB_COLOUR} | set(roles) | set(EMB_NUMBERS) |
                                              {switch for _, _, switch in roles.values()})
            for h5, rec in own5.items():
                if h5 in done or rec[0] in (7, 12):
                    continue
                name = fb._NAME.get(h5) or ''
                h2 = EMB_ALIAS[h5] if EMB_ALIAS.get(h5) in known2 else fb.fh2_hash(h5, name or None, known2)
                if h2 is None or h2 in shown:
                    continue
                if rec[0] == 6:
                    if known2[h2] != 6 or not fb._file(rec[1]):
                        continue
                    role = ('relief' if 'Normal' in name and 'Mask' not in name else
                            'colour picture' if 'Diffuse' in name or 'RTint' in name else 'mask')
                    got = picture(rec[1], role)
                    if got is None:
                        if livery and not fb._blank(rec[1]):
                            # a decal without its picture or its cut-out would be the material's placeholder, or a
                            # patch: the part keeps its stand-in, plain paint, as it was before this rule
                            for done_file in [k for k, v in made.items() if v and v[0] in files]:
                                del made[done_file]  # its other picture, made just now, goes nowhere
                            raise ValueError(f'{name or format(h5, "08x")} {fb._file(rec[1])}: FH2 has none and it '
                                             'can\'t be made')
                        if not fb._blank(rec[1]):
                            report['left'].append(f'{name or format(h5, "08x")} {fb._file(rec[1])} '
                                                  '(FH2 has none and it can\'t be made)')
                        continue
                    data = fm.mati_texture(data, h2, got[0])
                    shown[h2] = (6, got[0])
                    report['pictures'][name or format(h5, '08x')] = (fb._file(got[0]), got[1])
                    continue
                values = numbers(rec, known2[h2])
                if values is None:
                    continue
                if name in fb.GLOSS and len(values) == 1:
                    values = (fh2_gloss(values[0]),)
                elif len(values) == 4 and 'DiffuseColor' in name and max(values[:3]) < fm.BLACK2:
                    values = (fm.BLACK2,) * 3 + tuple(values[3:])
                data = fm.mati_set(data, h2, values, known2[h2])
    except SystemExit as e:
        raise ValueError(str(e))
    fb.check(data)
    return data, files, report


def model_options(content, mount, base, model, mati_dir, key, car, made=None):
    """The fh6_model --material options that give an FH5 model (its bytes) its car's own dials: (options, {zip entry:
    picture bytes}, rows). `car`: the FH5 car's CarPictures. A material whose MatIs in the model all come out the same
    is given by its path ('<material>=file:<MatI data>'), so a name the model uses twice is no matter; one whose
    MatIs differ by MatI name ('@<MatI>=file:...'), where the name is used once. `mati_dir`: where the MatI data
    files are written, named for `key` (the model's name). `rows`: (MatI name, FH5 material, report or the reason it
    keeps its stand-in)."""
    mats = [(fm.meta(b, 'Name').decode('latin-1').strip('\0'), fm.material_path(b) or '', b['data'])
            for b in fm.read_bundle(model)[1] if b['tag'] == 'MatI']
    count = {}
    for name, _, _ in mats:
        count[name.lower()] = count.get(name.lower(), 0) + 1
    by_path, files, rows = {}, {}, []
    for name, path, d in mats:
        if not wanted(path):
            continue
        try:
            if what(path) == 'lenses':
                data, pics, rep = convert_lens(content, mount, base, d, car, made, key, name)
            elif what(path) == 'embossed':
                data, pics, rep = convert_embossed(content, mount, base, d, car, made)
            elif what(path) == 'tags':
                data, pics, rep = convert_symbols(content, mount, base, d, car, made, 'tags')
            else:
                data, pics, rep = (convert_dial if what(path) == 'dials' else convert_symbols)(content, mount, base, d, car, made)
        except (ValueError, KeyError, OSError, IndexError, struct.error, SystemExit) as e:
            rows.append((name, path.replace(LIB, ''), f'{type(e).__name__}: {e}' if not isinstance(e, ValueError) else str(e)))
            by_path.setdefault(path, []).append((name, None))
            continue
        files.update(pics)
        rows.append((name, path.replace(LIB, ''), rep))
        by_path.setdefault(path, []).append((name, data))
    options = []

    def write(label, data):
        os.makedirs(mati_dir, exist_ok=True)
        f = os.path.join(mati_dir, re.sub(r'[^A-Za-z0-9_.-]', '_', f'{key}__{label}') + '.mati')
        with open(f, 'wb') as fh:
            fh.write(data)
        return f
    for path, group in by_path.items():
        datas = {d for _, d in group}
        if len(datas) == 1 and None not in datas:
            options += ['--material', f'{path}=file:{write(path.rsplit("/", 1)[-1][:-12], group[0][1])}']
            continue
        for name, d in group:
            if d is None:
                continue
            if count[name.lower()] > 1:
                rows.append((name, path.replace(LIB, ''), 'its name twice in the model, and the MatIs of its material differ'))
                continue
            options += ['--material', f'@{name}=file:{write(name, d)}']
    return options, files, rows


# ------------------------------------------------------------------------------------------------------------ finishes
# FH5 merged FH2's plastics, paints and metals into fewer materials: interior_plastic/plastic stands where FH2 has
# eight black plastics and a coloured one, exterior_plastic/plastic_smooth where it has blkplastic_ngl, _lgl, _mgl,
# _hgl and _sgl. The part's MatI says which it is: a colour, a gloss, a metal's colour. The material map gives an FH5
# material one FH2 stand-in, a stock MatI with no settings of its own, so every part on it had that stand-in's finish
# whatever its own: interior_plastic/plastic came out plastic_smooth_colored's own colour, a bright red (0.716, 0, 0),
# and every smooth exterior plastic blkplastic_lgl's dull black. fh6_model.py already sets a colour, a metal colour
# and a gloss on a plain stand-in (--surface, carry_surface(): made for FH6's cars), and only where the stand-in's
# shader takes them and they differ, so FH5's are read here and given the same way, each by its MatI's
# fh6_model.mati_key() and not its CRC-32: two MatIs of one material that differ only in their colour often have one
# CRC-32, and the second then got the first one's colour.
#
# What FH5's numbers are in FH2's terms was measured on the cars both games have (237 cars, 75,250 MatIs of the same
# model file and MatI name; 43,171 of them on the shaders below):
#  - colour: the shader's colour parameter in effect (the MatI's, else its library file's, else the shader's default)
#    is FH2's DiffuseColorA as it stands: within 0.02 on 96% of ch2diffnormglossalphaemissive's pairs, 95% and 99% of
#    the interior shaders' ColorColorParam, 91% of int_ch2_simple_glossvar_001's ColorGroupColorParam. FH5's black is
#    0.0015 where FH2's is 0.007; carry_surface() makes it FH2's;
#  - a metal's colour: F0aVector4 (F0Vector4 on ext_simplemetal), FH2's F0aVector4 as it stands;
#  - gloss: FH5 counts it as FH2's cube root (0.4677 is FH2's 0.102, 0.5748 its 0.190, 0.7663 its 0.450: exact where
#    a value was carried over by machine), but nine values its library and MatIs use most are levels set anew by hand
#    (GLOSS_LEVELS: 0.5848 is 0.2 cubed and sits where FH2 has 0.146, its low gloss; 0.7937 where FH2 has 0.409),
#    each FH2 level its most common one over the shared cars. Cubing alone puts 47% of the glosses FH5's MatIs set
#    within 0.05 of FH2's own part, with the levels 87% (learnt on half the cars and tried on the other half, both
#    ways: the same nine levels, 87%). Only a gloss the MatI sets itself is carried: a library file's is its FH2
#    material's own already where the stand-in is that material, and carrying it made seat belts, leathers and satin
#    metals worse (their FH2 files blend two glosses by a map). And only between like kinds: FH5's metal_rgh_dirty is a
#    metal where FH2's own part is a black paint.
# A colour or a metal's colour that only FH5's library file gives is left too where the stand-in is FH2's material of
# the same name (FH5's carpet_004 on FH2's carpet_004): that one's own colour stands.
# With them the parts within 0.05 of FH2's own go from 64% to 93% for colour (20,283 parts), 72% to 84% for gloss
# (38,819) and 86% to 91% for a metal's colour (12,024). Left as they are: lamps, glass, badges, dials and car paint
# (shaders not listed; rules of their own), stitching (its thread colour is another parameter), fabric_colorlookup's
# colour (it isn't FH2's: carpets got worse), and any part another rule of the plan gave a stand-in by name.
#
# FH5 shader: (its colour parameter or None, its gloss parameter, its metal colour parameter or None for a dielectric)
FINISH5 = {
    'ch2diffnormglossalphaemissive': ('DiffuseColorAColorParam', 'GlossA_floatVal', None),
    'int_ch2diffnormglossalpha': ('DiffuseColorAColorParam', 'GlossA_floatVal', None),
    'int_ch2_simplenormalao_glossvar': ('ColorColorParam', 'Gloss_floatVal', None),
    'int_ch2_simplenormalao_glossvar_001': ('ColorColorParam', 'Gloss_floatVal', None),
    'int_ch2_simplenormalao_glossvar_002': ('ColorColorParam', 'Gloss_floatVal', None),
    'int_ch2_simple_glossvar_001': ('ColorGroupColorParam', 'GlossGroup_floatVal', None),
    'int_simplediffuse': ('ColorColorParam', 'Gloss_floatVal', None),
    'int_ch1_normopacity': (None, 'Gloss_floatVal', None),
    'fabric_colorlookup': (None, 'GlossA_floatVal', None),
    'ch1diffnormglossalphaemissive': (None, 'GlossA_floatVal', None),
    'int_ch1diffnormglossalpha': (None, 'GlossA_floatVal', None),
    'm_ch2normglossalphaemissive': (None, 'GlossA_floatVal', 'F0aVector4'),
    'int_m_ch2normglossalphaemissive': (None, 'GlossA_floatVal', 'F0aVector4'),
    'm_ch1normglossalphaemissive': (None, 'GlossA_floatVal', 'F0aVector4'),
    'int_m_ch1normglossalphaemissive': (None, 'GlossA_floatVal', 'F0aVector4'),
    'ext_simplemetal': (None, 'Gloss_floatVal', 'F0Vector4'),
}
# FH5's gloss levels set anew by hand, each with FH2's gloss in its place (the rest are FH2's cube root)
GLOSS_LEVELS = ((0.35, 0.0), (0.5848, 0.146), (0.6839, 0.234), (0.7937, 0.409), (0.85, 0.55), (0.8879, 0.558),
                (0.948, 0.75), (0.983, 0.98), (0.9875, 0.9))
# The same for two materials whose shader other materials are metals on: the insides of lamp housings
# (radiosity/rad_ch1_nonmetal and rad_ch2_nonmetal, 44 and 42 parts of the two thirty-car builds on the map's black
# plastic). Their colour only: over the shared cars' 153 parts whose FH2 part is a plain plastic, FH5's colour is
# FH2's within 0.05 on 149 where black plastic as it stands is on 145, but the gloss their MatIs set is not FH2's
# (right on 66 where the stand-in's own is on 68; scratch rad_check.py), so the stand-in's gloss stays.
FINISH5_MATERIAL = {
    'radiosity/rad_ch1_nonmetal.materialbin': ('DiffuseColorGroupColorParam', None, None),
    'radiosity/rad_ch2_nonmetal.materialbin': ('DiffuseColorGroupColorParam', None, None),
}
METAL2 = ('m_', 'int_m_')  # FH2's metal shaders


def fh2_gloss(g):
    """An FH5 gloss as FH2 counts it."""
    return next((b for a, b in GLOSS_LEVELS if abs(a - g) <= 0.0006), min(1.0, max(0.0, g)) ** 3)


def _floats(rec, n):
    """A parameter record (type, value bytes) as n floats, or None when it isn't that."""
    if not rec or fb.FORMATS.get(rec[0]) != {1: '<f', 2: '<2f', 4: '<4f'}[n] or len(rec[1]) != 4 * n:
        return None
    v = struct.unpack({1: '<f', 2: '<2f', 4: '<4f'}[n], rec[1])
    return v if all(x == x and abs(x) < 1e6 for x in v) else None


def finish_names(shader, rel=None):
    """(colour, gloss, metal colour) parameter names for an FH5 material: its own (FINISH5_MATERIAL, by its path from
    _library/materials/ on) or its shader's (FINISH5); None for one the finish rule leaves."""
    return FINISH5_MATERIAL.get(rel) or FINISH5.get(shader)


def finish(five, shader, lib, own, rel=None):
    """An FH5 MatI's finish: (its colour (r, g, b) or None, whether its shader is a metal's, its metal colour or None,
    its gloss as FH2 counts it or None where the MatI sets none itself); None for a shader that isn't one of
    FINISH5's. `five`: fh5_badges.fh5_side(); `shader`, `lib`: the MatI's library material's (five.material());
    `own`: the MatI's own parameters (fh5_badges.records() of its MTPR); `rel`: the material's path from
    _library/materials/ on, for one with names of its own (FINISH5_MATERIAL)."""
    names = finish_names(shader, rel)
    if not names:
        return None
    eff = {**five.defaults(shader), **lib, **own}
    colour = _floats(eff.get(fb.crc(names[0])), 4) if names[0] else None
    metal = _floats(eff.get(fb.crc(names[2])), 4) if names[2] else None
    gloss = _floats(own.get(fb.crc(names[1])), 1) if names[1] else None
    return (colour[:3] if colour else None, names[2] is not None, metal[:3] if metal else None,
            fh2_gloss(gloss[0]) if gloss else None)


def finish_options(content, mount, choice, mats, opts=(), own_mats=None):
    """The fh6_model --surface options that give a part's FH5 MatIs FH5's own colour, metal colour and gloss on their
    stand-ins (see above). `choice`: the map's stand-ins, {FH5 material: FH2 material} as full paths in lower case
    (fh6_car.map_choices()); `mats`: the part's MatIs, (name, material from _library/materials/ on, MatI data);
    `opts`: the options the part has so far. A MatI one of those names (--material @<name>=...), or whose material one
    of them gives a stand-in, keeps what that rule gave it; so does a dial or a badge, which get MatIs of their own.
    A dielectric's colour is given times fh6_model.NEUTRAL6, which carry_surface() divides it by (FH6's colours come
    over a grey picture). `own_mats`: own_materials()'s, for the MatIs on a material of the car's own folder: its
    file's shader and parameters, and the stand-in it was given."""
    five, two = fb.fh5_side(content), fb.fh2_side(mount)
    given = [o for prev, o in zip(opts, opts[1:]) if prev == '--material']
    named = {o[1:].split('=')[0].lower() for o in given if o.startswith('@')}
    ruled = {o.split('=')[0].lower() for o in given if not o.startswith('@')}
    found, skip = {}, set()
    for name, path, data in mats:
        key, rel = fm.mati_key(data), rel_of(path)
        mine = (own_mats or {}).get((path or '').lower())  # a material of the car's own folder (own_materials())
        if name.lower() in named or (path or '').lower() in ruled or wanted(path) or fb.wanted(path):
            skip.add(key)  # MatIs alike to the last byte share a --surface: none for either
            continue
        if key in found:
            continue
        try:
            shader, lib = (mine['shader'], mine['lib']) if mine else five.material(rel)
            own = fb.records(next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR'))
            got = finish(five, shader, lib, own, None if mine else rel)
        except (ValueError, KeyError, StopIteration, IndexError, struct.error):
            continue  # a car's own material, or a MatI not as expected: the part keeps its stand-in's finish
        if not got:
            continue
        colour, is_metal, metal, gloss = got
        stand = mine['stand'] if mine else (choice.get(LIB + rel) or '')[len(LIB):]
        if not stand and rel in FINISH5_MATERIAL:
            stand = 'basematerials/blkplastic_mgl.materialbin'  # the map has no row for it: fallback_options()'s
        if stand.rsplit('/', 1)[-1] == rel.rsplit('/', 1)[-1]:  # FH2's material of the same name: its own colour
            names = finish_names(shader, None if mine else rel)
            colour = colour if names[0] and fb.crc(names[0]) in own else None
            metal = metal if names[2] and fb.crc(names[2]) in own else None
        shader2 = (two.materials.get(stand) or ('',))[0] or ''
        if not shader2 or is_metal != shader2.startswith(METAL2):
            gloss = None  # a metal's gloss on a stand-in that isn't one (or the other way), or a stand-in not known
        if fm.STITCH2.search('/' + stand):
            colour = None  # stitching: carry_surface() would take the colour for its thread's
        c = [f'{x:.4f}' for x in metal] if is_metal and metal else \
            [f'{x * fm.NEUTRAL6:.5f}' for x in colour] if colour and not is_metal else None
        if c is None and gloss is None:
            continue
        found[key] = (f'{key:x}=' + ','.join(c or ['-', '-', '-']) + f',{int(is_metal)},' +
                      ('-' if gloss is None else f'{gloss:.4f}'))
    return [x for k, v in found.items() if k not in skip for x in ('--surface', v)]


# ------------------------------------------------------------------------------------------- a car's own materials
# 84 of FH5's materials are kept in a car's own folder (media/cars/<car>/materials/...), not the library, on 327 MatIs
# of 70-odd cars: a paint or livery of the car's (carcolors/..., 132 MatIs), a badge (31), stitching in a colour of
# its own (the 911 GT3 RS's, 23), the Speedtail's carbon fibre (19), a grille, a leather, a brake disc. fh6_model takes
# such a MatI as the library's _fmnext/<path> (FH6's rule, made for a mod car's lamps), a path FH5's library hasn't
# got (it has no _fmnext folder), so the map has no row for it and the part fell to its folder's stand-in: black
# plastic (the thirty-car build: the Turbo R's steering wheel leather, the e-tron's and Skyline's boot badges).
# The car's own file says what it is: its shader, and the parameters a library file would give. So its stand-in is
#   the map's for FH5's library material at the same path (interior_leather/leather_smooth_lgl_001 in a car's folder
#     is the library's with a change), when that one is on the same shader;
#   else the map's for a library material of the same file name on the same shader;
#   else the stand-in most meshes have among FH5's library materials on its shader (OWN_AS: a shader no library
#     material is on, as the one it is a variant of), the first of them a stock FH2 MatI can be copied for.
# and finish_options() then carries its colour, gloss and metal colour from the car's file as it does a library
# file's. Left as they were: a badge (fh5_badges makes it, own_badge()), and a shader whose look is a picture of the
# car's own, where another material's stand-in would show another picture's shape (OWN_LEFT: a livery's decal, a
# dial, a number plate) or no library material is on it (FH5's newer pbr materials, the carnival floats').
OWN_AS = {'carpaint_standard_glossmask': 'carpaint_standard', 'carpaint_pbc': 'carpaint_standard'}
OWN_LEFT = ('ch1diffnormglossalphaemissive', 'ch1diffnormglossalpha', 'ch1diffnormglossalphaemissive_alphablend',
            'carpaint_liverynormal', 'int_gauges', 'retro_licenseplate_base', 'licenseplate_shadow')
_BY_SHADER = {}


def nearest_colour(mount, rel, candidates):
    """Of `candidates` (FH2 library materials, from _library/materials/ on), the one on `rel`'s shader whose colours
    are nearest FH2's own `rel`: over every four-float parameter rel's file sets, the summed squared difference (a
    candidate that doesn't set one has its shader's default). None when rel sets no such parameter or no candidate is
    on its shader. For a car colour FH2 has no stock MatI to copy for (fh6_car.fallback_options())."""
    two = fb.fh2_side(mount)
    if rel not in two.materials:
        return None
    shader, mine = two.materials[rel]
    cols = {h: struct.unpack('<4f', v) for h, (t, v) in mine.items() if t in (0, 1) and len(v) == 16}
    dflt = two.defaults(shader)
    best = None
    for c in candidates:
        if c == rel or c not in two.materials or two.materials[c][0] != shader:
            continue
        d = 0.0
        for h, mv in cols.items():
            t, v = two.materials[c][1].get(h, dflt.get(h, (None, None)))
            if t not in (0, 1) or len(v) != 16:
                d = None
                break
            d += sum((a - b) ** 2 for a, b in zip(mv[:3], struct.unpack('<4f', v)[:3]))
        if d is not None and cols and (best is None or d < best[0]):
            best = (d, c)
    return best[1] if best else None


def shader_stand_ins(content, mount, map_csv):
    """{FH5 shader: FH2 stand-ins (from _library/materials/ on), most meshes first}: what the map gives FH5's library
    materials on each shader, a material's meshes counted for the stand-in fh6_model picks for it."""
    key = (content, mount, map_csv)
    if key not in _BY_SHADER:
        import collections
        import csv
        five, choice = fb.fh5_side(content), fm.stand_ins(map_csv, [], mount)
        count = collections.defaultdict(collections.Counter)
        with open(map_csv, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                p5, p2 = row['fh6_material'].lower(), row['fh2_material'].lower()
                if choice.get(p5) != p2 or not p5.startswith(LIB):
                    continue
                try:
                    shader = five.material(p5[len(LIB):])[0]
                except (ValueError, KeyError, IndexError, struct.error):
                    continue
                if shader:
                    count[shader][p2[len(LIB):]] += int(row.get('meshes') or 0) + 1
        _BY_SHADER[key] = {s: [m for m, _ in c.most_common()] for s, c in count.items()}
    return _BY_SHADER[key]


def own_materials(content, mount, car, map_csv, choice, mats, opts=(), donor=None):
    """The stand-ins for a part's MatIs on materials of the car's own folder (see above): {the MatI's material as the
    plan has it (_fmnext/<path>): {'stand': FH2 material from _library/materials/ on, 'shader', 'lib': the own
    file's shader and parameters, 'how': why that stand-in}}. `car`: FH5's media name; `choice`: the map's stand-ins
    (fh6_car.map_choices()); `opts`: the part's options so far (a material one of them rules is left to it);
    `donor`: gives the first of a list of FH2 materials a stock MatI can be copied for (fh6_car.first_donor())."""
    five = fb.fh5_side(content)
    ruled = {o.split('=')[0].lower() for prev, o in zip(opts, opts[1:]) if prev == '--material' and not o.startswith('@')}
    out = {}
    for _, path, _ in mats:
        path = (path or '').lower()
        if not path.startswith('_fmnext/') or path in out or path in ruled:
            continue
        inside = path[len('_fmnext/'):]
        try:
            shader, lib = five.material(f'game:/media/cars/{car.lower()}/materials/{inside}')
        except (ValueError, KeyError, IndexError, struct.error):
            continue  # not in the car's zip (another car's, a mod's), or not read
        if not shader or shader.startswith(('badge_', 'dnu_badge_')) or shader in OWN_LEFT:
            continue

        def same(rel):
            try:
                return five.material(rel)[0] == shader and LIB + rel in choice
            except (ValueError, KeyError, IndexError, struct.error):
                return False
        twin = inside if same(inside) else next(
            (r for r in sorted(five._mats) if r.rsplit('/', 1)[-1] == inside.rsplit('/', 1)[-1] and same(r)), None)
        if twin:
            cands, how = [choice[LIB + twin][len(LIB):]], f'the map\'s for the library\'s {twin[:-12]}, which it is a copy of'
        else:
            cands = shader_stand_ins(content, mount, map_csv).get(OWN_AS.get(shader, shader), [])
            how = f'what most of FH5\'s library materials on its shader ({shader}) have'
        stand = donor(cands) if donor else (cands[0] if cands else None)
        if not stand and twin:  # no stock MatI of the twin's stand-in to copy: its shader's, as above
            stand = donor(shader_stand_ins(content, mount, map_csv).get(OWN_AS.get(shader, shader), []))
            how = f'what most of FH5\'s library materials on its shader ({shader}) have'
        if stand:
            out[path] = {'stand': stand, 'shader': shader, 'lib': lib, 'how': how}
    return out


# -------------------------------------------------------------------------------------------------------------- lenses
# FH5's patterned glasses take their pattern as parameters, four shaders of them (LENS5): on the 237 cars both games
# have, the lit lens glm_ch1_illuminatingglass (gls_ml_ch1_custom, 113 cars), the plain one glm_ch1bumpglass
# (gls_ch1_custom 143 cars, gls_ml_ch1_circular_001 84, and the named patterns gls_ml_ch1_ridges_002, _squares_002,
# _honeycomb_00N, whose file gives the pattern and whose MatI gives the colour), gls_ch1glossopacityemissive where
# its material has a pattern (exterior_litglass/gls_ch1_custom, 108 cars: Normal_Texture and Normal_Tiling there) and
# the second UV set's glm_ch2bumpch1mask (gls_ch2_custom, 56 cars: uTile, vTile and a turn). What follows was found
# on the first of them and holds for all four.
# FH5's patterned lamp lenses are one material, exterior_litglass/gls_ml_ch1_custom (and exterior_glass/'s of that
# name), on the shader glm_ch1_illuminatingglass: the MatI gives the glass its colour (GlassColorColorParam: a tail
# lamp's red 0.871, 0.003, 0.003, an indicator's amber, a reversing lamp's white), its pattern (CH1NormalMap_Texture
# and Alpha_Texture, the pattern's relief and opacity) and how often the pattern repeats (CH1NormalMap_Tiling). The
# material map can give that material only one FH2 stand-in, gls_sealedbeam_014, a clear headlamp lens with rings,
# and a stand-in is a stock MatI: so every such lens came out clear and ringed, a red tail lamp too (the M5 '88 in
# game, 2026-12-05). fh6_model already sets a lens's pattern, tiling and colour on a patterned FH2 glass (--lens,
# carry_lens(): made for FH6's lenses), so FH5's are read here and given the same way, by the MatI's
# fh6_model.mati_key().
# The pictures are FH2's own: FH5's pattern pictures are FH2's renamed and keep the file's GUID
# (geometricpatterns/rectangles_007_nrml_fb0ee04b-... is FH2's tiling/lgt_pattern_007_nrml_fb0ee04b-...), so FH2's
# library picture with the same GUID is the one. Where FH2 has none for either picture the pattern is left the
# stand-in's and only the colour given. carry_lens() makes a red or amber colour FH2's own red or amber glass colour.
# Left alone: a MatI another rule of the plan named, and what the lens does lit (its light map and glow: the bulbs
# behind it are lit by the lamp rule).
LENS_SHADER5 = 'glm_ch1_illuminatingglass'
LENS_NORMAL5, LENS_ALPHA5 = fb.crc('CH1NormalMap_Texture'), fb.crc('Alpha_Texture')
LENS_TILE5, LENS_COLOUR5 = fb.crc('CH1NormalMap_Tiling'), fb.crc('GlassColorColorParam')
# FH5's patterned glass shaders: (the pattern's relief picture, its opacity picture, its tiling: one parameter of two
# floats, or three of one float each (u, v, the turn), the glass's colour), by their parameters' hashes
LENS5 = {
    'glm_ch1_illuminatingglass': (LENS_NORMAL5, LENS_ALPHA5, LENS_TILE5, LENS_COLOUR5),
    'glm_ch1bumpglass': (LENS_NORMAL5, LENS_ALPHA5, LENS_TILE5, LENS_COLOUR5),
    'gls_ch1glossopacityemissive': (fb.crc('Normal_Texture'), LENS_ALPHA5, fb.crc('Normal_Tiling'), LENS_COLOUR5),
    'glm_ch2bumpch1mask': (fb.crc('Normal_Texture'), LENS_ALPHA5,
                           (fb.crc('uTile_floatVal'), fb.crc('vTile_floatVal'), fb.crc('CH2UVRotation_floatVal')),
                           fb.crc('DiffuseColorColorParam')),
}
GUID_END = re.compile(r'_([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.swatchbin$')
_BY_GUID = {}


def fh2_by_guid(two, picture, role):
    """FH2's library picture (its game path) for an FH5 picture: the one of that file name, else the one with the
    GUID of its file name (where several have it, the one with `role` in its name: '_nrml_', '_opac_'), or None."""
    if id(two) not in _BY_GUID:
        index = {}
        for name, path in two.pictures.items():
            m = GUID_END.search(name)
            if m:
                index.setdefault(m.group(1), []).append((name, path))
        _BY_GUID[id(two)] = index
    file = fb._file(picture or '')
    if file in two.pictures:  # the very file
        return two.pictures[file]
    m = GUID_END.search(file)
    hits = [path for name, path in _BY_GUID[id(two)].get(m.group(1), ())] if m else []
    named = [p for p in hits if role in fb._file(p)]
    # a GUID names one picture in all but 285 of FH2's 9,492: where it names several, the one of the role, if one
    return named[0] if len(named) == 1 else hits[0] if len(hits) == 1 else None


def lens_options(content, mount, mats, opts=()):
    """The fh6_model --lens options for one part's MatIs (`mats`: (MatI name, material path, MatI data), as
    fh6_car's matis()): for each on one of FH5's patterned glasses (LENS5) that has a pattern, its pattern as FH2's
    own pictures, its tiling and its colour ('<key>=<normal>|<opacity>|<u>,<v>|<turn>|<r>,<g>,<b>', the key
    fh6_model.mati_key()'s in hex; the pattern and tiling '-' where FH2 has no picture of that GUID). A glass with no
    pattern picture at all (a bulb, a flat lens) gets no option. `opts`: the plan's options so far; a MatI one of
    them names (--material @<name>=...) is left alone."""
    five, two = fb.fh5_side(content), fb.fh2_side(mount)
    given = [o for prev, o in zip(opts, opts[1:]) if prev == '--material']
    named = {o[1:].split('=')[0].lower() for o in given if o.startswith('@')}
    found = {}
    for name, path, data in mats:
        key, rel = fm.mati_key(data), rel_of(path)
        if key in found or name.lower() in named:
            continue
        try:
            shader, lib = five.material(rel)
            if shader not in LENS5:
                continue
            own = fb.records(next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR'))
        except (ValueError, KeyError, StopIteration, IndexError, struct.error):
            continue
        h_normal, h_opac, h_tile, h_colour = LENS5[shader]
        # the material's own, without its shader's defaults: a glass whose file and MatI name no pattern has none
        named5 = {**lib, **own}
        pics = [named5.get(h, (None, ''))[1] if named5.get(h, (None, ''))[0] == 6 else '' for h in (h_normal, h_opac)]
        if any(fb._file(x or '').startswith('default') for x in pics):
            pics = ['', '']  # the game's stand-in pictures: no pattern
        if not (pics[0] and pics[1]) and shader == 'gls_ch1glossopacityemissive':
            continue  # a bulb or a flat lens: the lamp rule's
        eff = {**five.defaults(shader), **lib, **own}
        normal = fh2_by_guid(two, pics[0], '_nrml_') if pics[0] and pics[1] else None
        opac = fh2_by_guid(two, pics[1], '_opac_') if normal else None
        turn = 0.0
        if isinstance(h_tile, tuple):
            uvt = [_floats(eff.get(h), 1) for h in h_tile]
            tile = (uvt[0][0], uvt[1][0]) if uvt[0] and uvt[1] else None
            turn = uvt[2][0] if uvt[2] else 0.0
        else:
            tile = _floats(eff.get(h_tile), 2)
        colour = _floats(named5.get(h_colour), 4)  # not the shader's default: the stand-in keeps its own then
        if tile and min(tile) <= 0:
            tile = None  # a library file's (10, 0): not a tiling to set
        if not (normal and opac and tile):
            normal, opac, tile = '-', '-', None
        if normal == '-' and not colour:
            continue
        found[key] = (f'{key:x}={normal}|{opac}|' + (f'{tile[0]:g},{tile[1]:g}' if tile else '-') + f'|{turn:g}|' +
                      (','.join(f'{x:.4f}' for x in colour[:3]) if colour else '-'))
    return [x for v in found.values() for x in ('--lens', v)]


def main():
    if len(sys.argv) < 7:
        sys.exit('usage: fh5_materials.py <FH5 Content> <FH2 Mount> <base car> <out folder> <FH5 car zip or folder> '
                 '<FH5 model.modelbin>...')
    content, mount, base, out, src = sys.argv[1:6]
    car, made = CarPictures(src), {}
    for f in sys.argv[6:]:
        key = os.path.basename(f).rsplit('.', 1)[0]
        with open(f, 'rb') as fh:
            model = fh.read()
        options, files, rows = model_options(content, mount, base, model, os.path.join(out, 'material-matis'), key, car, made)
        for entry, data in files.items():
            dst = os.path.join(out, *entry.split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as fh:
                fh.write(data)
        for name, rel, rep in rows:
            if isinstance(rep, dict):
                print(f'{key}: {name}: {rel} on {rep["template"]}: pictures {rep["pictures"]}')
            else:
                print(f'{key}: {name}: {rel}: keeps its stand-in ({rep})')
        print(f'{key}: options {options}')


if __name__ == '__main__':
    main()
