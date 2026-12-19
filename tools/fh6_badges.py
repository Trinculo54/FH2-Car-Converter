"""fh6_badges.py: FH6's own badges on a converted car (docs/fh2-cars.md, badges): each FH6 badge MatI (labels,
manufacturer and wheel badges, fabric badges, carbon badge plates, and detail patterns that read an emblem picture) made
a copy of a stock FH2 emblem MatI (TEMPLATES, by what the badge shows: lit, printed, clc, colour, metal, flat) whose
textures name FH6's own pictures converted into the pack (shape: BC4; relief: RGBA8, XY as FH6's, Z rebuilt, A the shape;
colour: BC7 sRGB; FH6's size and mips) and whose numbers are FH6's (colour as is, gloss = 1 - roughness, relief height).
FH2 has no badge logic: a badge is a MatI naming its pictures, so FH2 shows FH6's.

  wanted(material_path, mati_data)      whether an FH6 MatI is a badge this converts
  fh6_badge(mati_bytes)                 an FH6 badge MatI read: kind, its pictures by role, its numbers (the MatI's own,
                                        and effective = shader defaults < library material < MatI)
  Pictures(cfg, fh6_car)                reads FH6 pictures by the path a MatI names (FH6 library Textures.zip, or the
                                        car's own: the unpacked work folder, else the car's zip)
  classify(badge, pics)                 which FH2 template class the badge wants (TEMPLATES), with the numbers to set
  convert_normal / convert_alpha / convert_basecolor / alpha_from_basecolor
                                        FH6 swatchbin bytes -> FH2 swatchbin bytes (new texture GUID)
  fh2_badge_mati(template, textures, params)
                                        a copy of a stock FH2 MatI with its texture parameters pointed at new paths and
                                        number parameters set (fh6_model.mati_texture / mati_set), CRC tail right
  badge_texture(base, fh6_media, stem, role)
                                        (zip entry, GUID, game path) for a new picture in the car's pack
  convert_badge(...)                    all of it for one MatI: (FH2 MatI data, {zip entry: picture bytes}, report);
                                        ValueError when a picture it names isn't there (keep the stand-in)

Proved offline on the GTD, NSX-R, Clio Williams and Miata (102 of 103 MatIs; the other names a picture FH6 hasn't
got): MatIs read back with both CRCs right, every picture's GUID in its name and header, normals within 0.01 of FH6's
and 0.7-2.2 levels of FH2's own pictures of the same emblem. Inferred, for the in-game test: the template classes, the
gloss rule, badge_clc's mask polarity, lit labels' light code (FH6 12 -> FH2 13, the headlights).

FH6 MTPR record (MatI, library .materialbin; a shaderbin's DFPR has a u16 count instead of u8):
  03 04, u32 hash (CRC-32 of the parameter's name), u8 flag, [u32 h2 when flag is 1], u8 type (FH2's codes: 0 vec4,
  1 colour, 2 float, 3 bool, 4 int, 6 texture, 7 sampler (16 bytes in FH6), 11 vec2, 12 vec4-sized), 16-byte GUID, then
  the value: +28 from the record's start with the flag, +24 without (FH6's library label_metallic_ch1's Metalness has
  no flag). A texture value is a varint length, the path, the CRC-32 of the lower-case path. Tail: two CRC-32s and zeros.
"""
import functools
import io
import os
import re
import struct
import sys
import threading
import uuid
import zipfile
import zlib

import numpy as np
from PIL import Image

import fh6_car as fc
import fh6_model as fm
import swatchbin as sb

LIB = 'game:/media/cars/_library/materials/'


def crc(s):
    return zlib.crc32(s.encode() if isinstance(s, str) else s) & 0xffffffff


# ------------------------------------------------------------------------------------------------- FH6 MatIs

def _varint(d, p):
    v = s = 0
    while True:
        b = d[p]
        p += 1
        v |= (b & 0x7f) << s
        s += 7
        if b < 0x80:
            return v, p


def _value(d, p, k):
    if k == 6:
        n, p = _varint(d, p)
        return d[p:p + n].decode('latin-1'), p + n + 4
    if k in (0, 1, 12):
        return struct.unpack_from('<4f', d, p), p + 16
    if k == 2:
        return struct.unpack_from('<f', d, p)[0], p + 4
    if k in (3, 4):
        return struct.unpack_from('<i', d, p)[0], p + 4
    if k == 11:
        return struct.unpack_from('<2f', d, p), p + 8
    if k == 7:
        return struct.unpack_from('<4i', d, p), p + 16
    raise ValueError(f'FH6 MTPR: type {k} at {p}')


def fh6_mtpr(d, wide=False):
    """[(hash, type, value)] of FH6 MTPR (or DFPR, wide=True) data. Forza Motorsport's too: its record is 03 00,
    the hash, then the type, the GUID and the value as FH6's, with no flag and no second u32 between."""
    count, p = (struct.unpack_from('<H', d, 0)[0], 2) if wide else (d[0], 1)
    out = []
    for _ in range(count):
        if d[p:p + 2] == b'\x03\x00':
            h, k = struct.unpack_from('<IB', d, p + 2)
            v, p = _value(d, p + 23, k)
            out.append((h, k, v))
            continue
        if d[p:p + 2] != b'\x03\x04':
            raise ValueError(f'FH6 MTPR: a record at {p} not as expected ({d[p:p + 8].hex()})')
        h, flag = struct.unpack_from('<IB', d, p + 2)
        q = p + 7 + (4 if flag else 0)
        v, p = _value(d, q + 17, d[q])
        out.append((h, d[q], v))
    return out


@functools.lru_cache(None)
def _fh6_names(fh6):
    """{hash: name} of every parameter named in FH6's car shaders (their shaderbin.xml)."""
    out = {}
    folder = os.path.join(fh6, 'media', 'cars', '_library', 'shaders')
    for zn in sorted(os.listdir(folder)):
        if zn.endswith('.zip'):
            with zipfile.ZipFile(os.path.join(folder, zn)) as z:
                for n in z.namelist():
                    if n.endswith('.shaderbin.xml'):
                        for m in re.finditer(rb'parametername="([^"]+)"', z.read(n)):
                            out.setdefault(crc(m.group(1)), m.group(1).decode())
    return out


@functools.lru_cache(None)
def _fh6_library(fh6):
    z = zipfile.ZipFile(os.path.join(fh6, 'media', 'cars', '_library', 'Materials.zip'))
    return z, {n.lower().replace('\\', '/'): n for n in z.namelist()}


@functools.lru_cache(None)
def _fh6_material(fh6, rel):
    """(shader name, {hash: (type, value)}) of an FH6 library material (path under _library/materials/)."""
    z, names = _fh6_library(fh6)
    if rel not in names:
        return None, {}
    blobs = {b['tag']: b for b in fm.read_bundle(z.read(names[rel]))[1]}
    m = re.search(rb'shaders\\([A-Za-z0-9_]+)\\', blobs['MATL']['data'])
    return (m.group(1).decode() if m else None), {h: (k, v) for h, k, v in fh6_mtpr(blobs['MTPR']['data'])}


@functools.lru_cache(None)
def _fh6_shader_defaults(fh6, shader):
    path = os.path.join(fh6, 'media', 'cars', '_library', 'shaders', shader + '.zip')
    if not shader or not os.path.isfile(path):
        return {}
    with zipfile.ZipFile(path) as z:
        blobs = {b['tag']: b for b in fm.read_bundle(z.read(shader + '.shaderbin'))[1]}
    return {h: (k, v) for h, k, v in fh6_mtpr(blobs['DFPR']['data'], wide=True)}


@functools.lru_cache(None)
def _fh6_shader_blends(fh6, shader):
    """Whether an FH6 shader blends (its LSCE blob's BLEN metadata, first byte), or None when it isn't found."""
    path = os.path.join(fh6, 'media', 'cars', '_library', 'shaders', (shader or '') + '.zip')
    if not shader or not os.path.isfile(path):
        return None
    try:
        with zipfile.ZipFile(path) as z:
            lsce = next(b for b in fm.read_bundle(z.read(shader + '.shaderbin'))[1] if b['tag'] == 'LSCE')
    except (KeyError, StopIteration, ValueError, struct.error, IndexError):
        return None
    blen = next((bytes(m[2]) for m in lsce.get('meta') or [] if bytes(reversed(m[0])).strip() == b'BLEN'), b'')
    return bool(blen and blen[0])


# what each FH6 badge material is, by its library path (_fmnext/...): the kind names used in TEMPLATES' rules
KINDS = {'label/label_ch1': 'label', 'label/label_metallic_ch1': 'label_metallic', 'badge/mfr_badge_ch1': 'mfr_badge',
         'badge/mfr_fabric_ch1': 'mfr_fabric', 'detail/detail_ch1': 'detail', 'detail/detail_metallic_ch1': 'detail_metallic',
         'carbonfiber/carbonfiber_livery': 'carbon', 'wheel/mfr_wheel_badge_ch1': 'mfr_badge',
         'wheel/mfr_wheel_badge_nonmetal_ch1': 'mfr_badge', 'metal/chrome_ch1': 'chrome',
         'paint/paintedmetal_ch1': 'painted', 'plastic/plastic_ch1': 'plastic', 'leather/leather_ch1': 'plastic'}
ROLES = {'BaseColorAlpha_Texture': 'basecolor', 'Alpha_Texture': 'alpha', 'Normal_Texture': 'normal',
         'RoughMetalAO_Texture': 'rmao'}
FLAT = ('flat_texture_', 'blankwhite_', 'defaultshader', 'defaultch')  # placeholders (FH6's flat ones, FH2-era defaults)
# FH6's number plates: every FH6 car has its Japanese plate as a model of its own (fh6-to-fh2.md 3.14). The plate's
# face and its characters are on FH6's retro_licenseplate_base and retro_licenseplate_atlas shaders, which keep
# FH2-era parameter names: the colour picture (DiffuseATexture), the relief (NormalTexture) and, for the characters,
# their shapes (CH1MaskTexture). FH2's emblem MatIs draw the same three, so the plate is made as a badge is.
# PLATES = False leaves FH6's plates out, as they were.
PLATES = True
PLATE_FOLDER = '_fmnext/plates/platejpn_'
PLATE_ROLES = {0x6dd98cd9: 'basecolor', 0x8c658791: 'normal', 0x3380008b: 'alpha'}
PLATE_PARAMS = {0x6dd98cd9: 'DiffuseATexture', 0x8c658791: 'NormalTexture', 0x3380008b: 'CH1MaskTexture'}
PLATE_GLOSS = 0.65  # FH2's own traffic plate: its gloss map's red is 145 to 189 of 255
# the plate's seal (the small disc over one bolt): a metal (steel_ch1; gold_ch1 on a Forza Edition plate) cut to
# shape by a picture of its own, which the map's stand-in for the metal (a weld seam for steel_ch1) can't draw
PLATE_SEAL = ('_fmnext/metal/', re.compile(rb'plate_jpn_seal_', re.I))


def plate(path):
    """Whether an FH6 material (its library path, with or without what comes before _fmnext/) is one of the
    Japanese plate's own: its face or its characters (not the plate lamp's, plate_light)."""
    return PLATES and path.replace('\\', '/').lower().split('/_library/materials/')[-1].startswith(PLATE_FOLDER)


# FH5's number plates: a UK or a US plate, a model of its own in each car as FH6's is. Their face and characters
# are library materials of FH5's plates/ folder, on the same two shaders (a few on licenseplate_atlas, or with the
# face on a badge shader), naming the same three pictures by FH5's names for them (DiffuseA_Texture, Normal_Texture,
# CH1Mask_Texture), so they are read as FH6's plate is (fh5_plate()) and made the same way. The MatIs set nothing
# themselves. Not the plate's shadow (a soft dark blend FH2's cut-out emblems can't draw: left out) nor its lamp.
PLATE5 = re.compile(r'^plates/plate[a-z0-9]*(?:_[a-z0-9]+)*?_?(atlas|base)(?:_[a-z0-9]+)*\.materialbin$')
PLATE5_ROLES = {'DiffuseA_Texture': 'basecolor', 'Normal_Texture': 'normal', 'CH1Mask_Texture': 'alpha'}
PLATE5_SCREW = 'plates/screw_015_metal.materialbin'  # the plate's two screws: fh5_badges makes them (its shader is FH2's)


def plate5(path):
    """Whether an FH5 material (its library path, with or without what comes before plates/) is a number plate's
    own: 'atlas' for its characters, 'base' for its face, else ''."""
    m = PLATES and PLATE5.match(path.replace('\\', '/').lower().split('/_library/materials/')[-1])
    return m.group(1) if m else ''


@functools.lru_cache(None)
def _fh5_side(fh5):
    import fh5_badges as b5
    return b5.fh5_side(fh5)


def fh5_plate(mati_bytes, fh5):
    """An FH5 number plate MatI (plate5()) read as fh6_badge() reads FH6's: the same dict, its kind 'plate', its
    pictures by FH6's roles. `fh5`: FH5's Content folder. The characters' shapes are CH1Mask_Texture where the
    cut-out is on (CH1OpacitySwitchBool; a face on a badge shader names a metal mask there, which is no shape).
    A relief picture the characters borrow from the face (the US plate's) is left out: it is laid out for the
    face, not for the sheet of characters. Raises ValueError on what isn't one."""
    import fh5_badges as b5
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    material = _mati_material(inner).lower().replace('\\', '/').split('/_library/materials/')[-1]
    what = plate5(material)
    if not what:
        raise ValueError(f'{material}: not a number plate\'s face or characters')
    side = _fh5_side(fh5)
    shader, lib = side.material(material)
    own = b5.records(inner['MTPR']['data'])
    eff = {**side.defaults(shader), **lib, **own}

    def value(k, v):
        if k == 6:
            return v
        if k in b5.FORMATS:
            x = struct.unpack(b5.FORMATS[k], v)
            return x[0] if len(x) == 1 else x
        return None
    named = {b5._NAME.get(h, f'?{h:08x}'): value(k, v) for h, (k, v) in eff.items()}
    # colour_alpha: an FH5 plate picture's alpha is no shape (the UK face's is 0.87 on average, the character
    # sheet's nearly all 0): only the mask cuts
    out = {'material': material, 'kind': 'plate', 'shader': shader, 'pictures': {}, 'solid': False, 'colour_alpha': False,
           'params': {b5._NAME.get(h, f'?{h:08x}'): value(k, v) for h, (k, v) in own.items() if k != 6},
           'effective': {n: v for n, v in named.items() if v is not None}}
    for h, (k, v) in eff.items():
        name = b5._NAME.get(h)
        role = PLATE5_ROLES.get(name)
        file = v.replace('\\', '/').split('/')[-1] if k == 6 and v else ''
        if not role or not file:
            continue
        if role == 'alpha' and not named.get('CH1OpacitySwitchBool'):
            continue
        if role == 'normal' and what == 'atlas' and '_atlas_' not in file.lower():
            continue
        out['pictures'][role] = {'param': name, 'name': file, 'path': v, 'own_param': h in own,
                                 'where': 'lib' if '/_library/' in v.replace('\\', '/').lower() else 'own',
                                 'flat': file.lower().startswith(FLAT)}
    if 'basecolor' not in out['pictures']:
        raise ValueError(f'{material}: it names no colour picture')
    return out


# Forza Motorsport's number plates: an EU or a US plate, a model of its own in about half its cars (plateEU_a,
# plateUS_a), of the same make as FH5's. Their materials are in Motorsport's own library (media/base/cars/_library/
# Materials.zip, packed as its car zips are: fmzip reads it):
#   - the face, plateeu_fm or plateus_fm, on car_standard: a colour picture and a relief, drawn whole;
#   - the characters, plateeu_fm_atlas on both plates, on licenseplate_atlas: a colour picture and a relief by FH5's
#     names (DiffuseA_Texture, Normal_Texture). Each character is dark on an opaque white tile of its own, the face
#     under it white too, and the shader's third picture (CH1Mask_Texture, a file named ..._glos) is not a shape:
#     it has the characters and the sheet's unused cells alike. So a character's shape is what isn't the white tile;
#   - a shadow, plate_shadow, on car_nodraw: Motorsport draws nothing of it;
#   - the EU plate's two screws: FH6's _fmnext/detail/screw_ch1 with pictures of the MatI's own (read as FH6's are),
#     or Motorsport's plates/screw_015_metal.
# A few plates name plate_atlas and plate_base (another sheet and face) and go by the same rule. What a MatI sets
# under a name its shader hasn't got (a face's DiffuseA_Texture) is not read, as the game doesn't read it.
PLATE_FM = re.compile(r'^plates/plate(?:eu|us)?(?:_[a-z0-9]+)*\.materialbin$')
PLATE_FM_SCREWS = ('plates/screw_', '_fmnext/detail/screw_')
PLATE_FM_ROLES = {'licenseplate_atlas': {'DiffuseA_Texture': 'basecolor', 'Normal_Texture': 'normal'}}
PLATE_FM_NAMES = {crc(n): n for n in ('DiffuseA_Texture', 'CH1Mask_Texture', 'CH1OpacitySwitchBool')}
# The older black plate (plates/plate_atlas_he with plateus_base_he or plateeu_base_he: the Camaro SS Forza
# Edition's). Its pictures were drawn for the shaders before Motorsport's, which made gold metal of whatever a
# picture's alpha left clear: the characters on their black tiles, and the frame round the face. FH5's copies of
# these materials still set that gold (F0aVector4), and so does one Motorsport MatI; Motorsport's own shaders have
# no such parameter, so there the plate is black on black. It is made as it was drawn: the gold laid where the
# alpha is clear ('bare' on the picture: Pictures.image(), convert_basecolor()), the characters cut to those
# clear parts (_shape()). FH5's own pictures of this plate have the same gold painted in.
PLATE_FM_BARE = (1.0, 0.7655569911003113, 0.33605700731277466)  # linear
_FM_LOCK = threading.Lock()


def plate_fm(path):
    """What a Forza Motorsport material (its library path, with or without what comes before plates/ or _fmnext/)
    is of a number plate: 'atlas' (its characters), 'base' (its face), 'shadow', 'screw' (a screw material: a
    plate's only when the model is a plate's), else '' (the plate lamp's glass too)."""
    rel = path.replace('\\', '/').lower().split('/_library/materials/')[-1]
    if not PLATES:
        return ''
    if rel.startswith(PLATE_FM_SCREWS):
        return 'screw'
    if not PLATE_FM.match(rel) or 'light' in rel:
        return ''
    words = rel[len('plates/'):-len('.materialbin')].split('_')
    return 'shadow' if 'shadow' in words else 'atlas' if 'atlas' in words else 'base'


@functools.lru_cache(None)
def _fm_library(motorsport):
    import fmzip
    z = fmzip.open_zip(os.path.join(motorsport, 'media', 'base', 'cars', '_library', 'Materials.zip'))
    return z, {i.filename.lower().replace('\\', '/'): i for i in z.infolist()}


@functools.lru_cache(None)
def _fm_material(motorsport, rel):
    """(shader name, {hash: (type, value)}) of one of Forza Motorsport's own library materials (path under
    _library/materials/); (None, {}) when its library hasn't got it."""
    with _FM_LOCK:
        z, names = _fm_library(motorsport)
        if rel not in names:
            return None, {}
        blobs = {b['tag']: b for b in fm.read_bundle(z.read(names[rel]))[1]}
    m = re.search(rb'shaders\\([A-Za-z0-9_]+)\\', blobs['MATL']['data'])
    return (m.group(1).decode() if m else None), {h: (k, v) for h, k, v in fh6_mtpr(blobs['MTPR']['data'])}


def fm_plate(mati_bytes, cfg):
    """A Forza Motorsport number plate MatI (plate_fm(): its face, its characters, or a screw of Motorsport's own
    library) read as fh6_badge() reads FH6's: the same dict, a face's and the characters' kind 'plate', the
    pictures by FH6's roles. cfg: the settings (fm: Motorsport's Content folder, for its material library; fh6:
    for the parameters' names). The face is drawn whole unless its cut-out switch is on; the characters are cut
    to what isn't their white tile ('tile': _shape()), and keep a relief only of their own sheet. Raises
    ValueError on what isn't one, or when Motorsport's library hasn't got the material."""
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    material = _mati_material(inner).lower().replace('\\', '/').split('/_library/materials/')[-1]
    what = plate_fm(material)
    if what not in ('atlas', 'base', 'screw') or not material.startswith('plates/'):
        raise ValueError(f'{material}: not a number plate\'s face, characters or screw of Forza Motorsport\'s')
    if not cfg.get('fm'):
        raise ValueError('Forza Motorsport\'s Content folder isn\'t in the settings (fm)')
    shader, lib = _fm_material(cfg['fm'], material)
    if shader is None:
        raise ValueError(f'{material}: not in Forza Motorsport\'s material library')
    names = {**PLATE_FM_NAMES, **_fh6_names(cfg['fh6'])}
    own = {h: (k, v) for h, k, v in fh6_mtpr(inner['MTPR']['data'])}
    eff = {**lib, **own}
    named = {names.get(h, f'?{h:08x}'): v for h, (k, v) in eff.items()}
    out = {'material': material, 'kind': None if what == 'screw' else 'plate', 'shader': shader, 'pictures': {},
           'solid': not named.get('AlphaTransparencyBool'), 'colour_alpha': False, 'tile': what == 'atlas',
           'params': {names.get(h, f'?{h:08x}'): v for h, (k, v) in own.items() if k != 6}, 'effective': named}
    if what == 'atlas':
        out['solid'] = False
    roles = PLATE_FM_ROLES.get(shader, ROLES)
    for h, (k, v) in eff.items():
        name = names.get(h)
        role = roles.get(name)
        file = v.replace('\\', '/').split('/')[-1] if k == 6 and v else ''
        if not role or not file:
            continue
        if role == 'normal' and what == 'atlas' and '_atlas_' not in file.lower():
            continue
        out['pictures'][role] = {'param': name, 'name': file, 'path': v, 'own_param': h in own,
                                 'where': 'lib' if '/_library/' in v.replace('\\', '/').lower() else 'own',
                                 'flat': file.lower().startswith(FLAT), 'game': 'fm'}
    if what != 'screw' and 'basecolor' not in out['pictures']:
        raise ValueError(f'{material}: it names no colour picture')
    if what != 'screw' and 'he' in material[len('plates/'):-len('.materialbin')].split('_'):
        out['bare'] = out['pictures']['basecolor']['bare'] = PLATE_FM_BARE  # the black plate: its gold
    return out


def _mati_material(inner):
    d = inner['MATI']['data']
    n, p = _varint(d, 0)
    return d[p:p + n].decode('latin-1')


def fh6_badge(mati_bytes, fh6=None):
    """An FH6 MatI blob's data (a bundle of MATI and MTPR) read as a badge: {material (path under
    _library/materials/, lower case, /), kind (KINDS, or None), shader, pictures {role: {'param', 'name' (file name as
    the path ends), 'path' (as the MatI names it), 'where' ('lib' or 'own'), 'flat' (an FH6 flat_texture_ placeholder)}},
    params {name: value} (the MatI's own numbers), effective {name: value} (shader defaults < material < MatI; names
    for all, textures included as paths), solid (FH6 draws it whole: its shader doesn't blend and its cut-out switch,
    AlphaTransparencyBool, is off, so its alpha pictures cut nothing)}. Raises ValueError on what isn't a MatI."""
    fh6 = fh6 or fc.load_config()['fh6']
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    material = _mati_material(inner).lower().replace('\\', '/').split('/_library/materials/')[-1]
    names = _fh6_names(fh6)
    shader, lib = _fh6_material(fh6, material)
    own = {h: (k, v) for h, k, v in fh6_mtpr(inner['MTPR']['data'])}
    eff = {**_fh6_shader_defaults(fh6, shader), **lib, **own}
    key = re.sub(r'^_fmnext/|\.materialbin$', '', material)
    out = {'material': material, 'kind': KINDS.get(key) or ('plate' if plate(material) else None), 'shader': shader,
           'pictures': {},
           'params': {names.get(h, f'?{h:08x}'): v for h, (k, v) in own.items() if k != 6},
           'effective': {names.get(h, f'?{h:08x}'): v for h, (k, v) in eff.items()},
           'solid': _fh6_shader_blends(fh6, shader) is False and ALPHA_ON in eff and not eff[ALPHA_ON][1]}
    for h, (k, v) in eff.items():
        name = names.get(h)
        role = ROLES.get(name) or (PLATE_ROLES.get(h) if out['kind'] == 'plate' else None)
        if k == 6 and role and v:
            file = v.replace('\\', '/').split('/')[-1]
            out['pictures'][role] = {
                'param': name or PLATE_PARAMS.get(h), 'name': file, 'path': v, 'own_param': h in own,
                'where': 'lib' if '/_library/' in v.replace('\\', '/').lower() else 'own',
                'flat': file.lower().startswith(FLAT)}
    return out


# ------------------------------------------------------------------------------------------------- FH6 pictures

class Pictures:
    """FH6 pictures by the path a MatI names: the library's from FH6's library Textures.zip, a car's own from the
    unpacked car (root, else work/<car>/fh6) or else the car's zip in FH6's media/cars. A mod car's (cfg['source'],
    its zip) are its own: root is its unpacked folder when one is given, and its zip stands for the game's (the
    game's car of the same name has other pictures; an M4 GT3 in the M4 CS's place found none of its symbols)."""

    def __init__(self, cfg, fh6_car, root=None):
        self.cfg, self.car = cfg, fh6_car
        self.root = root or (None if cfg.get('source') else os.path.join(cfg['work'], fh6_car, 'fh6'))
        self.zip = cfg.get('source') or os.path.join(cfg['fh6'], 'media', 'cars', fh6_car + '.zip')
        self._lib = None
        self._own = None
        self._fm = None

    def _read_fm(self, name):
        """A picture FH6's library hasn't, from Forza Motorsport's (media/pcfamily/cars/_library/Textures.zip under
        cfg['fm'], read with fmzip), or None: a Forza Motorsport car's seat mark and wheel badges are only there."""
        if self._fm is None:
            self._fm = (None, {})
            lib = os.path.join(self.cfg.get('fm') or '', 'media', 'pcfamily', 'cars', '_library', 'Textures.zip')
            if self.cfg.get('fm') and os.path.isfile(lib):
                import fmzip
                z = fmzip.open_zip(lib)
                self._fm = (z, {n.lower().replace('\\', '/').split('/')[-1]: n for n in z.namelist()})
        z, idx = self._fm
        return z.read(idx[name]) if name in idx else None

    def _index_lib(self):
        if self._lib is None:
            z = zipfile.ZipFile(os.path.join(self.cfg['fh6'], 'media', 'cars', '_library', 'Textures.zip'))
            self._lib = (z, {n.lower().replace('\\', '/').split('/')[-1]: n for n in z.namelist()})
        return self._lib

    def _index_own(self):
        if self._own is None:
            idx = {}
            root = self.root
            if root and os.path.isdir(root):
                for r, _, files in os.walk(root):
                    for f in files:
                        if f.lower().endswith('.swatchbin'):
                            idx[f.lower()] = ('file', os.path.join(r, f))
            zp = self.zip
            if os.path.isfile(zp):
                z = zipfile.ZipFile(zp)
                for n in z.namelist():
                    idx.setdefault(n.lower().replace('\\', '/').split('/')[-1], ('zip', z, n))
            self._own = idx
        return self._own

    def read(self, pic):
        """Bytes of a picture (a fh6_badge() pictures entry, or a path / file name), or None."""
        path = pic['path'] if isinstance(pic, dict) else pic
        name = path.replace('\\', '/').split('/')[-1].lower()
        if isinstance(pic, dict) and pic.get('game') == 'fm':
            # a Forza Motorsport plate's (fm_plate()): Motorsport's own first. FH6's library has another picture
            # under some of the same file names (plate_us1_base_diff and plate_eu1_atlas_diff are other plates there)
            data = self._read_fm(name)
            if data is not None:
                return data
        if '/_library/' in path.replace('\\', '/').lower():
            z, idx = self._index_lib()
            return z.read(idx[name]) if name in idx else self._read_fm(name)
        hit = self._index_own().get(name)
        if not hit:
            z, idx = self._index_lib()  # some MatIs name a library picture by a car path; try the library too
            return z.read(idx[name]) if name in idx else self._read_fm(name)
        return open(hit[1], 'rb').read() if hit[0] == 'file' else hit[1].read(hit[2])

    def image(self, pic, mode='RGBA'):
        data = self.read(pic)
        if data is None:
            return None
        im = sb.decode_fh6_image(data)
        if isinstance(pic, dict) and pic.get('bare'):  # a colour laid where its alpha is clear (bare_colour())
            im = Image.fromarray(bare_colour(np.asarray(im.convert('RGBA')), pic['bare']), 'RGBA')
        return im.convert(mode)


# ------------------------------------------------------------------------------------------------- the FH2 side

# FH2 template MatIs (stock car:model:MatI, for fh6_model.stock_mati), by class and place (exterior, cabin): each a
# stock MatI of the target library material whose own texture parameters are exactly the ones replaced here (the
# rest name library files) and with alpha test on (its MATI's ATST 1). find_templates.py lists more.
TEMPLATES = {
    # shape (alpha) + relief (normal), one colour: ch1diffnormglossalphaemissive / int_ch1diffnormglossalpha
    # (not MAZ_RX7_97:bumperREmblem_a:plastic_embossed_alpha: its MTPR has each record 4 times, the copies differing; 16
    # of 136,472 stock MatIs repeat a record, and fh6_model.mati_texture replaces only the first copy)
    ('flat', 'exterior'): 'FOR_EscortRS1800_77:trunkBadge_a:plastic_embossed_alpha_ford',
    ('flat', 'cabin'): 'ACU_RSXTypeS_02:centerConsoleBezels_a:CCB_label',
    # shape + relief, metal (F0 colour, gloss): m_ch1normglossalphaemissive / int_m_ch1normglossalphaemissive
    ('metal', 'exterior'): 'AUD_RS6_15:bumperF_a:chrome_alpha|bumperFEmblem_a',
    ('metal', 'cabin'): 'FOR_MustangBoss302_69:doorCardLF_a:chrome_alpha_badge',
    # shape + relief + a colour picture (DiffuseATexture): int_symbolscustom_001 (ch1diff...)
    ('colour', 'exterior'): 'VW_Corrado_95:bumperFEmblem_a:int_symbolcustom_001',
    ('colour', 'cabin'): 'DON_D8GTO_13:engine_a:INT_symbolsCustom_79',
    # printed label (colour picture + its alpha, no relief): int_strdsymbols_007
    ('printed', 'exterior'): 'BMW_M3E30_91:doorJambLF_a:int_symbol_007',
    ('printed', 'cabin'): 'ACU_RSXTypeS_02:engine_a:Radiator_label|engineBay_a',
    # backlit label (cabin switch icons): symbols_emissive (ch1emissive_difnorm); its light code wants a test
    ('lit', 'cabin'): 'FIA_500AbarthSS_10:centerStackBezels_a:symbol_custom_001',
    # colour picture with metal parts under a clear coat (FH6's mfr_badge_ch1 is car_standard_coated): a library badge
    # of badge_clc_diffusemetallerpch1masknorm (the "clc": clear coat), its maps replaced: DiffuseATexture (colour),
    # CH1MaskTexture (1 - metalness: the lerp mask, polarity inferred from fer_badge_001), NormalTexture (opacity in A)
    ('clc', 'exterior'): 'HON_NSXR_92:bumperFBadge_a:HON_badge_006',
}
# FH2 texture parameters each class reads (the converted pictures go there), by role of the converted picture
SLOTS = {
    'flat': {'normal': 'NormalTexture', 'alpha': 'AlphaTexture'},
    'metal': {'normal': 'NormalTexture', 'alpha': 'AlphaTexture'},
    'colour': {'normal': 'NormalTexture', 'alpha': 'AlphaTexture', 'diffuse': 'DiffuseATexture'},
    'printed': {'alpha': 'AlphaTexture', 'diffuse': 'DiffuseATexture'},
    'lit': {'alpha': 'AlphaTexture', 'diffuse': 'DiffuseATexture'},
    'clc': {'normal': 'NormalTexture', 'diffuse': 'DiffuseATexture', 'mask': 'CH1MaskTexture'},
}
# FH2 tiling parameters (vec2) for FH6's U_Tiling/V_Tiling, by the slots a class uses
TILING = {'NormalTexture': 'NormalTiling', 'AlphaTexture': 'AlphaTiling', 'DiffuseATexture': 'DiffuseATiling'}
# FH2 parameter types (MTPR codes) by name ending, for numbers a template hasn't got yet
TYPE_BY_SUFFIX = (('ColorParam', 1), ('Vector4', 0), ('F0Value', 0), ('Bool', 3), ('CarLightParam', 4),
                  ('Tiling', 11), ('Vector2', 11), ('_floatVal', 2), ('Scale', 2))


def fh2_type(name):
    return next((k for s, k in TYPE_BY_SUFFIX if name.endswith(s)), None)


def srgb_to_linear(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def bare_colour(im, linear):
    """An RGBA picture (a uint8 array) with a colour (linear RGB) laid where its alpha is clear: the colour
    where the alpha is 0, the picture's own where it is 1. The alpha is kept."""
    lin = np.clip(np.asarray(linear[:3], np.float64), 0, 1)
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055) * 255
    out = np.array(im)
    a = im[..., 3:4].astype(np.float64) / 255
    out[..., :3] = np.clip(np.round(im[..., :3] * a + s * (1 - a)), 0, 255)
    return out


def _shape(pics, badge):
    """The badge's opacity as a float array 0..1 (the FH6 Alpha_Texture, else BaseColorAlpha's alpha; both: their
    product, at the alpha's size), or None (no shape: opaque; so is one FH6 draws solid, whatever it names)."""
    if _uncut(badge):
        return None
    p = badge['pictures']
    if badge.get('tile'):
        # a Forza Motorsport plate's characters (fm_plate()): dark on an opaque white tile each, so the shape is
        # what isn't the tile (times the picture's alpha: a sheet's unused cells are clear on some)
        im = pics.image(p['basecolor']) if 'basecolor' in p else None
        if im is None:
            return None
        t = np.asarray(im, np.float64) / 255
        if badge.get('bare'):  # the black plate's: a character is the clear part of its black tile
            return 1 - t[..., 3]
        return t[..., 3] * (1 - t[..., :3].min(-1))
    a = c = None
    if 'alpha' in p and not p['alpha']['flat']:
        im = pics.image(p['alpha'], 'L')
        a = None if im is None else np.asarray(im, np.float64) / 255
    if 'basecolor' in p and not p['basecolor']['flat'] and badge.get('colour_alpha', True):
        im = pics.image(p['basecolor'])
        if im is not None:
            c = np.asarray(im, np.float64)[..., 3] / 255
            if c.min() > 0.99:
                c = None
    if a is None and badge['kind'] == 'plate' and badge['effective'].get('CH1OpacitySwitchBool') and \
            'normal' in p and not p['normal']['flat']:
        # a plate's face with the cut-out on and no picture of the shapes (the Forza Edition plate's top row, drawn
        # over its picture of Mount Fuji): the relief picture's alpha is the shape
        im = pics.image(p['normal'])
        if im is not None:
            n = np.asarray(im, np.float64)[..., 3] / 255
            a = n if n.min() < 0.99 else None
    if a is not None and c is not None:
        if c.shape != a.shape:
            c = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize(a.shape[::-1], Image.BILINEAR)) / 255
        return a * c
    return a if a is not None else c


def labels():
    """Unless FH2_FH6_LABELS=0: labels, badges and needles by what FH6's shaders do with their numbers (read 2026-12-15:
    matview\\work\\port\\label, mapping.md): gloss by the highlight's width, not 1 - roughness; the
    roughness shift scaled, not added; the clear coat kept apart from a metal's own gloss; a lacquered badge's
    metal mask where FH2's shader reads it (the colour picture's alpha); a lit symbol that glows in its picture's
    colours left those colours."""
    return os.environ.get('FH2_FH6_LABELS', '1').strip() != '0'


def gloss2(r):
    """FH2's gloss for an FH6 roughness: the Blinn highlight as wide as FH6's GGX one (fh6_car.fh2_gloss)."""
    r = max(float(r), 0.045)
    return float(np.clip(np.log2(max(2 / r ** 4 - 2, 8) / 8) / 13.684211, 0, 1))


def classify(badge, pics, place='exterior'):
    """{'class', 'template', 'params' {FH2 name: values}, 'roles' {FH2 slot: FH6 role or 'shape'}, 'notes'} for an
    fh6_badge() result. Classes, tried in this order: lit, printed, clc, colour, metal, flat (TEMPLATES)."""
    e, p, notes = badge['effective'], badge['pictures'], []
    real = {r: v for r, v in p.items() if not v['flat']}
    shape = _shape(pics, badge)
    inside = shape > 0.5 if shape is not None else None
    # colour picture statistics inside the shape
    col = None
    if 'basecolor' in real:
        im = pics.image(real['basecolor'])
        if im is not None:
            a = np.asarray(im, np.float64)[..., :3] / 255
            m = inside if inside is not None and inside.shape == a.shape[:2] else np.ones(a.shape[:2], bool)
            if m.sum() == 0:
                m = np.ones(a.shape[:2], bool)
            lin = srgb_to_linear(a[m])
            col = {'mean': lin.mean(0), 'spread': float(np.percentile(np.abs(lin - lin.mean(0)).max(1), 90))}
    # metalness: the label shader's number, else the RMAO picture's green inside the shape
    metal = float(e.get('Metalness_floatVal', 0.0) or 0.0)
    rough = e.get('Roughness_floatVal')
    metal_part = metal
    if 'rmao' in real:
        im = pics.image(real['rmao'])
        if im is not None:
            a = np.asarray(im, np.float64)[..., :3] / 255
            m = inside if inside is not None and inside.shape == a.shape[:2] else np.ones(a.shape[:2], bool)
            if m.sum():
                metal = float(a[m][:, 1].mean())
                rough = float(a[m][:, 0].mean())
                metal_part = float((a[m][:, 1] > 0.5).mean())
    elif 'rmao' in p:  # a flat RMAO: FH6's named ones
        n = p['rmao']['name'].lower()
        metal = 1.0 if ('plainmetal' in n or 'mirror' in n or 'cyan' in n) else metal
        rough = 0.0 if ('mirror' in n or 'cyan' in n) else 0.5
    if badge['kind'] in ('label_metallic', 'chrome'):
        metal = metal_part = 1.0
    if badge['kind'] == 'mfr_fabric':  # a woven badge (car_standard_fabric): not metal whatever its RMAO says
        metal = metal_part = 0.0
    rough = 0.5 if rough is None else rough
    shift = float(e.get('Roughness_Shift_floatVal', 0.0) or 0.0)
    base_gloss = coat_gloss = cov = None
    if labels():
        rough = float(np.clip(rough + (1 - rough) * shift if shift > 0 else rough * (1 + shift), 0, 1))
        gloss = base_gloss = gloss2(rough)
        if badge['shader'] == 'car_standard_coated':
            # FH6's coat: coverage mask^3.5, its roughness from the mask and ClearCoatRoughness. It adds 4 % over
            # the base: on paint or plastic the coat's sharp highlight is what is seen, on metal next to nothing
            mask = float(np.clip(float(e.get('ClearCoatMask_floatVal', 1.0) or 0.0), 0, 1))
            ccr = float(e.get('ClearCoatRoughness_floatVal', 0.0) or 0.0)
            cov = mask ** 3.5
            coat_gloss = gloss2((np.clip(1 + mask * (ccr - 1), 0, 1) ** 4 + ((1 - mask) * 0.1) ** 4) ** 0.25)
            if cov >= 0.5 and metal < 0.5 and coat_gloss > gloss:
                notes.append(f'clear coat: gloss {coat_gloss:.2f} (the base layer {gloss:.2f})')
                gloss = coat_gloss
    else:
        rough = float(np.clip(rough + shift, 0, 1))
        gloss = 1 - rough
    if not labels() and badge['shader'] == 'car_standard_coated':  # a clear coat over it (mfr_badge_ch1: ClearCoatMask 1 by default)
        coat = float(e.get('ClearCoatMask_floatVal', 1.0) or 0.0) * (1 - float(e.get('ClearCoatRoughness_floatVal', 0.0) or 0.0))
        if coat > gloss:
            notes.append(f'clear coat: gloss {coat:.2f} (the base layer {gloss:.2f})')
            gloss = coat
    gloss = round(gloss, 4)
    if badge['kind'] == 'plate':
        gloss = PLATE_GLOSS
    # the flat colour: label override (when on), else tint (x multiplier) x the picture's mean
    if badge['kind'] in ('label', 'label_metallic') and e.get('BaseColorOverrideSwitchBool', 1) == 1 \
            and 'BaseColor_OverrideColorParam' in e:
        colour = np.array(e['BaseColor_OverrideColorParam'][:3])
        override = True
    else:
        # the tint alone: FH2 copied BaseColor_TintColorParam unchanged into DiffuseColorGroupColorParam (88 of 321 pairs
        # equal); BaseColor_TintMultiplier_floatVal (detail_ch1's material: 2.513) is left out (its use is not known)
        tint = np.array(e.get('BaseColor_TintColorParam', (1, 1, 1, 1))[:3])
        if labels():  # FH6's shaders multiply the tint by it before anything else
            tint = np.clip(tint * float(e.get('BaseColor_TintMultiplier_floatVal', 1.0) or 1.0), 0, 1)
        if badge['kind'] == 'carbon':
            tint = np.array(e.get('WeaveColorTintAColorParam', (0.0097, 0.0097, 0.0097, 1))[:3])
        colour = tint * (col['mean'] if col else 1.0) if col else tint
        override = False
    colour = np.clip(colour, 0, 1)
    if override:
        tint = np.ones(3)
    emissive = badge['kind'] == 'label' and e.get('EmissiveSwitchBool') == 1
    has_relief = 'normal' in real
    multicolour = col is not None and col['spread'] > 0.06 and not override
    if emissive and 'basecolor' in real:
        cls = 'lit'
    elif 'basecolor' in real and not has_relief and not override:
        cls = 'printed'
    elif multicolour and metal_part >= 0.1 and 'rmao' in real and badge['shader'] == 'car_standard_coated' \
            and has_relief and place == 'exterior':
        cls = 'clc'
    elif multicolour or badge['kind'] == 'plate':  # a plate's characters are one colour, its crests aren't
        cls = 'colour'
        if metal_part >= 0.1:
            notes.append(f'colour picture with metal parts ({metal_part:.0%} metal): drawn painted (no metal mask)')
    elif metal >= 0.5:
        cls = 'metal'
    else:
        cls = 'flat'
    if shape is None and cls in ('flat', 'metal', 'colour'):
        notes.append(_uncut(badge) + ': the template\'s opacity map is made fully opaque'
                     if _uncut(badge) and 'alpha' in real else
                     'no shape (alpha) picture: the template\'s opacity map is made fully opaque')
    if place == 'cabin' or cls == 'lit':
        place = 'cabin'
    params = {}
    if cls == 'flat':
        params['DiffuseColorGroupColorParam'] = (*colour, 1.0)
        params['GlossA_floatVal'] = (gloss,)
        params['CH1LocalAOSwitchBool'] = (0,)
        params['CH1OpacityMaskSwitchBool'] = (1,)
    elif cls == 'metal':
        f0 = colour if col or override else np.array([0.5496, 0.5561, 0.5543]) * colour
        params['F0aVector4'] = (*f0, 1.0)
        params['F0bVector4'] = (*f0, 1.0)
        params['GlossA_floatVal'] = (gloss,)
        params['GlossB_floatVal'] = (gloss,)
        params['CH1LocalAOSwitchBool'] = (0,)
        params['CH1OpacityMaskSwitchBool'] = (1,)
    elif cls in ('colour', 'printed'):
        params['CH1DiffColTextureSwitchBool'] = (1,)
        params['CH1OpacityMaskSwitchBool'] = (1,)
        params['GlossA_floatVal'] = (gloss,)
        if cls == 'colour':
            params['CH1NormalMapSwitchBool'] = (1,)
            params['CH1LocalAOSwitchBool'] = (0,)
    elif cls == 'clc':
        params['DiffuseTextureSwitchBool'] = (1,)
        params['CH1MaskSwitchBool'] = (1,)
        params['CH1OpacitySwitchBool'] = (1,)
        params['F0aVector4'] = (*np.clip(col['mean'], 0, 1), 1.0)  # refined in convert_badge from the metal texels
        params['F0bVector4'] = (0.04, 0.04, 0.04, 1.0)
        params['GlossA_floatVal'] = (gloss,)
        params['GlossB_floatVal'] = (gloss,)
        params['ClearCoatGloss_floatVal'] = (gloss,)
        if labels() and coat_gloss is not None:  # the three layers apart: the shader is FH6's coated model
            params['GlossA_floatVal'] = (round(base_gloss, 4),)
            params['GlossB_floatVal'] = (round(base_gloss, 4),)
            params['ClearCoatGloss_floatVal'] = (round(min(coat_gloss, 0.98), 4),)  # FH2's own coats stop at 0.98
            params['ClearCoatF0Vector4'] = (0.04 * cov, 0.04 * cov, 0.04 * cov, 1.0)
        notes.append('clc: mask polarity (1 = the painted layer) inferred from FH2 fer_badge_001; check in game')
    elif cls == 'lit':
        params['CH1DiffColTextureSwitchBool'] = (1,)
        params['CH1OpacityMaskSwitchBool'] = (1,)
        own_colours = labels() and e.get('UseMapColorSwichBool') == 1
        if own_colours:  # FH6 glows it in its picture's colours and doesn't read EmissiveColor (red on most)
            params['CH1EmissiveMapSwitchBool'] = (1,)
        else:
            params['EmissiveColorColorParam'] = tuple(e.get('EmissiveColorColorParam', (1, 1, 1, 1)))
        # FH6's Emissive_TriggerCarLightParam is the lamps' light code (0x10b89985, fh6_model.LIGHT6), car_label's
        # default 12, which fh6_model.LIGHT_CODES hasn't got; FH2's lit symbols follow 13 (the headlights: MCL_650S,
        # LOT_Carlton) or the material's 15
        code6 = int(e.get('Emissive_TriggerCarLightParam', 12))
        params['CarLightParameterCarLightParam'] = (fm.LIGHT_CODES.get(code6, 13),)
        notes.append(f'backlit label: FH6 light code {code6} -> FH2 {fm.LIGHT_CODES.get(code6, 13)} (inferred); '
                     f'UseMapColorSwichBool {e.get("UseMapColorSwichBool")} (FH2 symbols_emissive has no such switch)')
    if has_relief and cls in ('flat', 'metal', 'colour', 'clc'):
        ni = float(e.get('Normal_Intensity_floatVal', 1.0) or 1.0)
        params['NormalHeightScale'] = (abs(ni),)
        if cls != 'clc':
            params['CH1NormalMapSwitchBool'] = (1,)
        if ni < 0:
            notes.append('negative Normal_Intensity: the normal map\'s X and Y are flipped in the picture')
    roles = {}
    for slot_role, slot in SLOTS[cls].items():
        roles[slot] = slot_role
    if cls == 'lit' and params.get('CH1EmissiveMapSwitchBool') == (1,):
        roles['EmissiveTexture'] = 'diffuse'  # the colour picture as its glow: lerp(picture, picture, lamp)
    tu, tv = float(e.get('U_Tiling_floatVal', 1.0) or 1.0), float(e.get('V_Tiling_floatVal', 1.0) or 1.0)
    if (tu, tv) != (1.0, 1.0):  # FH6 tiles the badge's maps; FH2's ch1 shaders have a tiling per map
        for slot in roles:
            if slot in TILING:
                params[TILING[slot]] = (tu, tv)
        notes.append(f'FH6 tiles it {tu} x {tv}: FH2 *Tiling params set (or --tile its UVs)')
    return {'class': cls, 'place': place, 'template': TEMPLATES.get((cls, place)) or TEMPLATES[(cls, 'cabin')],
            'params': params, 'roles': roles, 'notes': notes, 'metal': round(metal, 3), 'rough': round(rough, 3),
            'colour': tuple(round(float(x), 4) for x in colour), 'multicolour': multicolour,
            'flip_normal': has_relief and float(e.get('Normal_Intensity_floatVal', 1.0) or 1.0) < 0,
            # FH6's tint on a colour picture, baked into the converted picture (None when ~white). On the pairs where
            # FH2's MatI sets a colour for an FH6 badge with a picture and a tint below 0.05, FH2's colour is dark in 45
            # and light in 9: the tint darkens the badge [Inferred]
            'tint': (None if override or badge['kind'] in ('label', 'label_metallic') or
                     np.asarray(tint).max() > 0.98 else tuple(float(x) for x in tint))}


# ------------------------------------------------------------------------------------------------- pictures

@functools.lru_cache(None)
def _fh2_library(fh2):
    z = zipfile.ZipFile(os.path.join(fh2, 'media', 'cars', '_library', 'Textures.zip'))
    return z, z.infolist()


_TPL = {}


def lib_template(cfg, fmt, w, h, mips, srgb, role_hint=None):
    """A stock FH2 texture to write a new one into: (bytes, where) of that format, size, mip count and colour space,
    from FH2's library Textures.zip (its emblem pictures: mfr/swatches; RGBA8 normal maps are only there), else the
    car zips (fh6_car.texture_template); else the nearest size of the same shape (the picture is fitted to it).
    Raises ValueError if none."""
    full = max(w, h).bit_length()
    sizes = [(w, h, mips)] + [(w >> k, h >> k, full - k) for k in (1, 2) if min(w >> k, h >> k) >= 4] + \
        [(w << k, h << k, full + k) for k in (1, 2)]
    z, infos = _fh2_library(cfg['fh2'])
    for sw_, sh_, sm in sizes:
        key = (fmt, sw_, sh_, sm, srgb)
        if key not in _TPL:
            _TPL[key] = None
            size = sb.fh2_size(sw_, sh_, sm, fmt, 2)
            for hint in ((role_hint, None) if role_hint else (None,)):
                for i in infos:
                    if not (i.filename.lower().endswith('.swatchbin') and size <= i.file_size <= size + 4096):
                        continue
                    if hint and f'_{hint}_' not in i.filename.lower():
                        continue
                    try:
                        data = z.read(i)
                        hd = sb._fh2_checked(data)
                    except (ValueError, struct.error):
                        continue
                    if (hd['fmt'], hd['w'], hd['h'], hd['mips'], hd['tile'], hd['srgb']) == (fmt, sw_, sh_, sm, 2, srgb):
                        _TPL[key] = (data, 'FH2 library ' + i.filename)
                        break
                if _TPL[key]:
                    break
            # (fh6_car.texture_template would also search the car zips, but it caches into the work folder)
        if _TPL[key]:
            return _TPL[key]
    raise ValueError(f'no stock FH2 {fmt} texture of {w}x{h} ({mips} mips, {"sRGB" if srgb else "linear"}) or its shape')


def _guid_bytes(guid):
    return uuid.UUID(str(guid)).bytes_le if not isinstance(guid, (bytes, bytearray)) else bytes(guid)


def _fit(arr, w, h, mips, mode):
    """Every mip of an image array, made the template's size (Lanczos) and box-filtered down. RGBA is filtered as RGB
    and A apart: Pillow premultiplies RGBA when it resizes, which zeroes the colour (and a normal map's XYZ) under clear
    texels and darkens the edges of a badge's mips."""
    arr = np.ascontiguousarray(arr)
    if mode == 'RGBA' and arr.ndim == 3 and arr.shape[2] == 4:
        rgb = sb._levels(Image.fromarray(np.ascontiguousarray(arr[..., :3])), w, h, mips, 'RGB')
        a = sb._levels(Image.fromarray(np.ascontiguousarray(arr[..., 3])), w, h, mips, 'L')
        return [np.dstack([c, x]).astype(np.uint8) for c, x in zip(rgb, a)]
    return [np.array(lv) for lv in sb._levels(Image.fromarray(arr), w, h, mips, mode)]


def convert_normal(cfg, nrml6, guid, opacity=None, flip=False):
    """FH6 normal map (BC5, RG = XY; or RGBA8) -> FH2 badge normal map as FH2's library emblems have theirs: RGBA8,
    linear, R = X and G = Y as FH6's (no flip: 162 of 185 same-stem pairs agree inside the shape, none flipped in X,
    one in Y), B = Z made from them, A = the opacity (FH2's badges/ shaders read it there; the ch1 shaders read
    AlphaTexture). `opacity`: a float array 0..1 (else opaque). `flip`: X and Y negated (FH6's negative
    Normal_Intensity). Returns (bytes, how)."""
    h6 = sb.fh6_header(nrml6)
    im = np.asarray(sb.decode_fh6_image(nrml6).convert('RGBA'), np.float64)
    x, y = im[..., 0] / 255 * 2 - 1, im[..., 1] / 255 * 2 - 1
    if flip:
        x, y = -x, -y
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    out = np.empty(im.shape, np.uint8)
    for c, v in enumerate((x, y, z)):
        out[..., c] = np.clip(np.round((v + 1) * 127.5), 0, 255)
    if opacity is not None:
        a = opacity
        if a.shape != out.shape[:2]:
            a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize(out.shape[1::-1], Image.BILINEAR)) / 255
        out[..., 3] = np.clip(np.round(a * 255), 0, 255)
    else:
        out[..., 3] = 255
    tpl, where = lib_template(cfg, 'rgba8', h6['w'], h6['h'], h6['mips'], False, 'nrml')
    t = sb.fh2_header(tpl)
    levels = _fit(out, t['w'], t['h'], t['mips'], 'RGBA')
    # renormalise each mip's XYZ (box filtering shortens them)
    for lv in levels:
        v = lv[..., :3].astype(np.float64) / 127.5 - 1
        n = np.linalg.norm(v, axis=-1, keepdims=True)
        v = np.where(n > 1e-6, v / np.maximum(n, 1e-6), [0, 0, 1])
        lv[..., :3] = np.clip(np.round((v + 1) * 127.5), 0, 255).astype(np.uint8)
    data = sb.encode_fh2(levels, tpl, _guid_bytes(guid))
    return data, f'RGBA8 {t["w"]}x{t["h"]} {t["mips"]} mips ({where}\'s header)'


def flat_normal(cfg, opacity, guid):
    """A flat FH2 badge normal map (RGBA8 (128,128,255), the opacity in A) at the opacity's size (64 x 64 without)."""
    a = np.ones((64, 64)) if opacity is None else opacity
    hgt, wid = a.shape
    out = np.empty((hgt, wid, 4), np.uint8)
    out[..., 0] = out[..., 1] = 128
    out[..., 2] = 255
    out[..., 3] = np.clip(np.round(a * 255), 0, 255)
    tpl, where = lib_template(cfg, 'rgba8', wid, hgt, max(wid, hgt).bit_length(), False, 'nrml')
    t = sb.fh2_header(tpl)
    data = sb.encode_fh2(_fit(out, t['w'], t['h'], t['mips'], 'RGBA'), tpl, _guid_bytes(guid))
    return data, f'flat RGBA8 {t["w"]}x{t["h"]} ({where}\'s header)'


def convert_metal_mask(cfg, rmao6, guid):
    """FH6 RoughMetalAO (R roughness, G metalness, B AO: FH6's flat_texture_defaultroughmetalao_dielectric is
    (127, 0, 254), _plainmetal (127, 254, 254), mirror_finish (0, 255, 255)) -> FH2 badge_clc CH1MaskTexture (BC4):
    1 - metalness (FH2's fer_badge_001_glos is white on the enamel and black on the horse's chrome edge, where FH6's
    fer_badge_001_rmao is metal). Returns (bytes, how)."""
    a = np.asarray(sb.decode_fh6_image(rmao6).convert('RGBA'), np.float64)[..., 1] / 255
    return encode_opacity(cfg, 1 - a, guid)


def metal_colour(pics, p):
    """The mean linear colour of a badge's metal texels (FH6 RMAO G > 0.5, BaseColorAlpha's colour), or None."""
    if 'rmao' not in p or 'basecolor' not in p:
        return None
    r = pics.image(p['rmao'])
    c = pics.image(p['basecolor'])
    if r is None or c is None:
        return None
    r = np.asarray(r.resize(c.size, Image.BILINEAR), np.float64)[..., 1] / 255
    a = np.asarray(c, np.float64)
    m = (r > 0.5) & (a[..., 3] > 128)
    if m.sum() < 16:
        return None
    return np.clip(srgb_to_linear(a[..., :3][m] / 255).mean(0), 0, 1)


def convert_alpha(cfg, alpha6, guid):
    """FH6 alpha map (BC4) -> FH2 opacity map (BC4, linear: FH2's library _opac; the same pictures, 57 of 60 same-stem
    pairs within 3 levels): FH6's blocks as they are when a stock template of its size and mips exists, else made
    again. Returns (bytes, how)."""
    h6 = sb.fh6_header(alpha6)
    tpl, where = lib_template(cfg, 'bc4', h6['w'], h6['h'], h6['mips'], False, 'opac')
    t = sb.fh2_header(tpl)
    g = _guid_bytes(guid)
    if (t['w'], t['h'], t['mips']) == (h6['w'], h6['h'], h6['mips']) and h6['fmt'] == 'bc4':
        data = sb.fh2_pack(tpl[:t['v']] + g + tpl[t['v'] + 16:], [el for _, _, el in sb.fh6_elements(alpha6)])
        return data, f'FH6\'s BC4 blocks, {t["w"]}x{t["h"]} ({where}\'s header)'
    a = np.asarray(sb.decode_fh6_image(alpha6).convert('L'))
    return encode_opacity(cfg, a / 255, guid, tpl)


def encode_opacity(cfg, opacity, guid, tpl=None):
    """A float array 0..1 -> FH2 BC4 opacity map (its own size; a stock BC4 header). Returns (bytes, how)."""
    hgt, wid = opacity.shape
    if tpl is None:
        tpl, where = lib_template(cfg, 'bc4', wid, hgt, max(wid, hgt).bit_length(), False, 'opac')
    else:
        where = 'given'
    t = sb.fh2_header(tpl)
    levels = _fit(np.clip(np.round(opacity * 255), 0, 255).astype(np.uint8), t['w'], t['h'], t['mips'], 'L')
    return sb.encode_fh2(levels, tpl, _guid_bytes(guid)), f'BC4 {t["w"]}x{t["h"]} made again ({where}\'s header)'


def alpha_from_basecolor(cfg, basecolor6, guid):
    """FH6 BaseColorAlpha's alpha -> FH2 BC4 opacity map (labels with no Alpha_Texture of their own)."""
    a = np.asarray(sb.decode_fh6_image(basecolor6).convert('RGBA'))[..., 3]
    return encode_opacity(cfg, a / 255, guid)


def convert_basecolor(cfg, basecolor6, guid, tint=None, bare=None, alpha=None):
    """FH6 BaseColorAlpha (BC7) -> FH2 colour map (BC7, sRGB: FH2's _diff), its alpha kept: FH6's BC7 blocks as they
    are when a stock template of its size exists and no tint is baked, else made again (tint: linear RGB multiplied
    in; bare: a linear RGB laid where the alpha is clear (bare_colour()), the alpha then 1 all over). Returns
    (bytes, how)."""
    h6 = sb.fh6_header(basecolor6)
    tpl, where = lib_template(cfg, 'bc7', h6['w'], h6['h'], h6['mips'], True, 'diff')
    t = sb.fh2_header(tpl)
    g = _guid_bytes(guid)
    same = (t['w'], t['h'], t['mips']) == (h6['w'], h6['h'], h6['mips'])
    if same and h6['fmt'] == 'bc7' and tint is None and bare is None and alpha is None:
        data = sb.fh2_pack(tpl[:t['v']] + g + tpl[t['v'] + 16:], [el for _, _, el in sb.fh6_elements(basecolor6)])
        return data, f'FH6\'s BC7 blocks, {t["w"]}x{t["h"]} ({where}\'s header)'
    im = np.asarray(sb.decode_fh6_image(basecolor6).convert('RGBA')).copy()
    if bare is not None:
        im = bare_colour(im, bare)
        im[..., 3] = 255
    if tint is not None:
        lin = srgb_to_linear(im[..., :3] / 255) * np.asarray(tint[:3])
        s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - 0.055)
        im[..., :3] = np.clip(np.round(s * 255), 0, 255)
    if alpha is not None:  # `alpha`: a picture (0 to 1, any size) for its alpha (a lacquered badge's metal mask)
        a = Image.fromarray(np.clip(np.round(np.asarray(alpha, np.float64) * 255), 0, 255).astype(np.uint8))
        im[..., 3] = np.asarray(a.resize((im.shape[1], im.shape[0]), Image.BILINEAR))
    levels = _fit(im, t['w'], t['h'], t['mips'], 'RGBA')
    return sb.encode_fh2(levels, tpl, g), f'BC7 made again {t["w"]}x{t["h"]} ({where}\'s header)'


# ------------------------------------------------------------------------------------------------- the MatI

def _mtpr_check(mati_data):
    """(records, crc of the others ok, crc of the strings ok) of an FH2 MatI's MTPR."""
    inner = {b['tag']: b for b in fm.read_bundle(mati_data)[1]}
    d = inner['MTPR']['data']
    p, recs, others, strings = 1, [], b'', b''
    for _ in range(d[0]):
        if d[p:p + 2] != b'\x02\x00':
            raise ValueError('FH2 MTPR record not as expected')
        h, k = struct.unpack_from('<I', d, p + 2)[0], d[p + 6]
        start = p
        v, p = _value(d, p + 7, k) if k != 7 else (struct.unpack_from('<3i', d, p + 7), p + 19)
        if k == 6:
            n, q = _varint(d, start + 7)
            text = d[q:q + n]
            if struct.unpack_from('<I', d, q + n)[0] != crc(text.lower()):
                raise ValueError(f'{h:08x}: its text CRC is wrong')
            strings += d[start:p]
        else:
            others += d[start:p]
        recs.append((h, k, v))
    c1, c2 = struct.unpack_from('<II', d, p)
    return recs, c1 == crc(others), c2 == (crc(strings) if strings else c2)


def fh2_badge_mati(template_mati, textures, params, mount=None):
    """A copy of a stock FH2 MatI's data (`template_mati`: the blob's data, a bundle of MATI and MTPR) with its texture
    parameters `textures` ({FH2 parameter name: game path}) and number parameters `params` ({name: values}) set; one
    it hasn't got is added (numbers typed by fh2_type() or the library's own record). Both MTPR tail CRCs come out
    right (fh6_model.mati_texture / mati_set). Raises ValueError."""
    data = template_mati
    recs0, _, _ = _mtpr_check(data)
    hashes = [h for h, _, _ in recs0]
    if len(hashes) != len(set(hashes)):
        raise ValueError('the template MatI names a parameter more than once (mati_texture would change only the first)')
    try:
        for name, path in textures.items():
            data = fm.mati_texture(data, crc(name), path)
        mat = fm.material_path({'data': data}) or ''
        for name, values in params.items():
            kind = (fm.library_kind(mount, mat, name) if mount else None)
            if kind is None:
                kind = fh2_type(name)
            vals = tuple(values)
            if kind in (0, 1) and len(vals) == 3:
                vals = vals + (1.0,)
            data = fm.mati_set(data, name, vals, kind)
    except SystemExit as e:  # the tools' helpers exit on what they don't handle
        raise ValueError(str(e))
    recs, ok1, ok2 = _mtpr_check(data)
    if not (ok1 and ok2):
        raise ValueError('MTPR CRC tail not right')
    return data


def badge_texture(base, fh6_media, source, role):
    """(zip entry, GUID, game path) of a new badge picture in the pack, under the base car's name as the livery maps
    are (make_car_pack renames them with the rest): Textures/Badges/Swatches/<base>_<stem>_<ROLE>_<guid>.swatchbin;
    the GUID (uuid5 of the FH6 car, the FH6 picture file name(s) it is made from, and the role) is in its name and its
    TXCH header. (Not the stem alone: one stem has several pictures, as the GTD's for_emblem_166_alpha_4w7gu64 (the
    pony) and _snsgzwd (the plate).)"""
    g = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-badge/{fh6_media}/{source}/{role}'.lower())
    clean = re.sub(r'[^A-Za-z0-9_]', '_', _stem(source.split('+')[0]))
    entry = f'Textures/Badges/Swatches/{base}_{clean}_{role.upper()}_{g}.swatchbin'
    return entry, g, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\')


def _stem(name):
    s = name.rsplit('.', 1)[0].lower()
    m = re.match(r'^(.*?)_(nrml|alpha|opac|basecoloralpha|rmao|diff)(?:_|$)', s)
    return m.group(1) if m else s


def convert_badge(cfg, fh6_media, base, mati_bytes, place='exterior', pics=None, made=None, badge=None):
    """One FH6 badge MatI -> (FH2 MatI data, {zip entry: swatchbin bytes}, report dict). `made`: a dict shared over a
    car's MatIs ({(picture name, role, extra): (entry, path)}) so a picture read by many MatIs is made once.
    `badge`: the MatI as read already (an FH5 number plate's, fh5_plate()), else it is read as FH6's."""
    pics = pics or Pictures(cfg, fh6_media)
    made = {} if made is None else made
    badge = badge or fh6_badge(mati_bytes, cfg['fh6'])
    missing = [v['name'] for v in badge['pictures'].values() if not v['flat'] and pics.read(v) is None]
    if missing:
        raise ValueError(f'FH6 pictures not found: {missing}')
    c = classify(badge, pics, place)
    files, textures, how = {}, {}, {}
    p = {r: v for r, v in badge['pictures'].items() if not v['flat']}
    shape = _shape(pics, badge)

    def make(role, key, fn):
        if key in made:
            return made[key][1]
        entry, g, path = badge_texture(base, fh6_media, key[0] + ('|' + key[2] if key[2] else ''), role)
        data, note = fn(g)
        files[entry] = data
        how[entry.split('/')[-1]] = note
        made[key] = (entry, path)
        return path

    for slot, role in c['roles'].items():
        if role == 'normal':
            if 'normal' in p:
                src = p['normal']
                shape_name = '+'.join(p[r]['name'] for r in ('alpha', 'basecolor') if r in p)
                textures[slot] = make('nrml', (src['name'], 'nrml', shape_name + ('|flip' if c['flip_normal'] else '')),
                                      lambda g, s=src: convert_normal(cfg, pics.read(s), g, shape, c['flip_normal']))
            else:  # no relief: one small flat normal for the car (these templates read AlphaTexture for the shape;
                # the template's own normal names another car's emblem); the normal switch off
                textures[slot] = make('nrml', ('flat_normal', 'nrml', 'flat'), lambda g: flat_normal(cfg, None, g))
                c['params']['CH1NormalMapSwitchBool'] = (0,)
        elif role == 'alpha':
            if 'alpha' in p and not _uncut(badge) and ('basecolor' not in p or c['class'] in ('flat', 'metal')):
                src = p['alpha']
                textures[slot] = make('opac', (src['name'], 'opac', ''), lambda g, s=src: convert_alpha(cfg, pics.read(s), g))
            elif shape is not None:
                keyname = (p.get('alpha') or p.get('basecolor'))['name'] + ('+' + p['basecolor']['name'] if 'alpha' in p and 'basecolor' in p else '')
                textures[slot] = make('opac', (keyname, 'opac', 'shape'), lambda g: encode_opacity(cfg, shape, g))
            else:
                textures[slot] = make('opac', ('opaque_' + fh6_media, 'opac', ''),
                                      lambda g: encode_opacity(cfg, np.ones((64, 64)), g))
        elif role == 'diffuse':
            src = p['basecolor']
            tint = c['tint']
            mask = None
            if labels() and c['class'] == 'clc' and 'rmao' in p:
                # FH2's badge shader reads its metal mask from the colour picture's alpha when that picture is on
                # (stock fer_badge_001_diff's alpha is its mask), not from CH1MaskTexture: 1 - FH6's metalness
                mask = 1 - np.asarray(sb.decode_fh6_image(pics.read(p['rmao'])).convert('RGBA'), np.float64)[..., 1] / 255
            textures[slot] = make('diff', (src['name'], 'diff', ('' if tint is None else 'tint' + ','.join(f'{x:.4f}' for x in tint))
                                           + ('bare' if src.get('bare') else '')
                                           + ('' if mask is None else 'mask' + p['rmao']['name'])),
                                  lambda g, s=src: convert_basecolor(cfg, pics.read(s), g, tint, s.get('bare'), mask))
        elif role == 'mask':
            src = p['rmao']
            textures[slot] = make('mask', (src['name'], 'mask', ''), lambda g, s=src: convert_metal_mask(cfg, pics.read(s), g))
    if c['class'] == 'clc':
        f0 = metal_colour(pics, p)
        if f0 is not None:
            c['params']['F0aVector4'] = (*f0, 1.0)
    template, where = fm.stock_mati(cfg['fh2'], c['template'])
    data = fh2_badge_mati(template['data'], textures, c['params'], cfg['fh2'])
    report = {'fh6_material': badge['material'], 'kind': badge['kind'], 'class': c['class'], 'template': c['template'],
              'pictures': {r: v['name'] for r, v in badge['pictures'].items()}, 'textures': textures,
              'params': c['params'], 'metal': c['metal'], 'rough': c['rough'], 'colour': c['colour'],
              'notes': c['notes'], 'made': how}
    return data, files, report


# which FH6 MatIs are badges (the materials' folders); carbon and detail patterns only when they read an emblem picture
# (detail_ch1 is mostly patterns: 1,174 on the cars in both games)
FAMILY = ('_fmnext/label/', '_fmnext/badge/', '_fmnext/carbonfiber/carbonfiber_livery', '_fmnext/wheel/mfr_wheel_badge',
          '_fmnext/detail/detail_ch1', '_fmnext/detail/detail_metallic_ch1', '_fmnext/metal/chrome_ch1',
          '_fmnext/paint/paintedmetal_ch1')
EMBLEM = re.compile(r'_(emblem|badge|symbols|doortags)_|^(mustang|gtd|forza|williams|clio|nsx-r|for_emblem)', re.I)


# FH6's single decals on detail_ch1 (a round or capsule-shaped recess, a vent, a camera): cut out by a picture of
# their own shape (AlphaTransparencyBool on, which the material has on), on the first UV set, tiled no more than
# DECAL_TILING times. Their stand-ins are solid, so each came out a dark rectangle (314 MatIs on 54 of 59 cars;
# FH6 cuts 29% of their surface away). A tiled pattern isn't one: FH2 fades a fine pattern out, and those keep
# their stand-ins. DECALS = False leaves them all as they were.
DECALS = True
DECAL_TILING = 1.5
DECAL_MATERIAL = '_fmnext/detail/detail_ch1.materialbin'
# plastic_ch1 and leather_ch1 leave the cut-out switch off. A MatI of theirs that turns it on with a picture is a
# decal of the same kind (steering-wheel symbols, a seat's logo, screws and rivets, a row of holes): 58 MatIs on the
# 59 cars, each a dark patch on its solid stand-in. Taken by the same test
DECAL_MATERIALS_OFF = ('_fmnext/plastic/plastic_ch1.materialbin', '_fmnext/leather/leather_ch1.materialbin')
ALPHA_ON, ALPHA_PICTURE, U_TILING, V_TILING, UV_FIRST = 0x5d3e6f2d, 0x698ca64f, 0x19a7d8f1, 0x4a3d8375, 0x402b8ed0


def decal(path, d):
    """Whether an FH6 MatI (its material path, its data) is a single decal cut to its shape (see above)."""
    if not DECALS or (path != DECAL_MATERIAL and path not in DECAL_MATERIALS_OFF):
        return False
    try:
        own = {h: v for h, _, v in fh6_mtpr(next(b['data'] for b in fm.read_bundle(d)[1] if b['tag'] == 'MTPR'))}
    except (ValueError, StopIteration, struct.error, IndexError):
        return False
    shape = own.get(ALPHA_PICTURE)
    return bool(own.get(ALPHA_ON, 1 if path == DECAL_MATERIAL else 0)) and isinstance(shape, str) and \
        not shape.replace('\\', '/').split('/')[-1].lower().startswith(FLAT) and bool(own.get(UV_FIRST, 1)) and \
        max(abs(own.get(U_TILING, 1.0)), abs(own.get(V_TILING, 1.0))) <= DECAL_TILING


# FH6's metallic details (detail_metallic_ch1: lock barrels, rings and capsule-shaped recesses, and plain metal trim
# with a relief). The map's stand-in for them all is FH2's lock barrel (keyhole_005), which is cut out by the
# library's lock picture whatever the MatI says: 130 of 361 on 59 cars are whole in FH6 (the switch off, or the
# alpha plain white) and came out cut to a lock's shape, and the other 231 took FH2's lock for their own picture.
# Each is made from its own pictures instead, as chrome_ch1 is. Not one that names a speaker_ or grillbackground_
# picture: the plan gives those FH2's own materials (fh6_car.speaker_options, background_options).
# METAL_DETAILS = False leaves them all as they were.
METAL_DETAILS = True
METAL_DETAIL_MATERIAL = '_fmnext/detail/detail_metallic_ch1.materialbin'


def metal_detail(path, pics):
    """Whether an FH6 MatI (its material path, its pictures' file names) is a metallic detail made from its own
    pictures (see above)."""
    return METAL_DETAILS and path == METAL_DETAIL_MATERIAL and \
        not any('speaker' in p.lower() or 'grillbackground' in p.lower() for p in pics)


def _uncut(badge):
    """Why a badge gets the all-opaque map whatever alpha picture it names, or '': FH6 draws it solid; or it is a
    metallic detail's cut-out pattern tiled more than DECAL_TILING times (FH2 fades a fine cut-out pattern out, so
    it is kept whole with its relief, as the fine grilles are)."""
    if badge.get('solid'):
        return 'FH6 draws it solid (AlphaTransparencyBool off)'
    e = badge['effective']
    if badge['kind'] == 'detail_metallic' and max(abs(float(e.get('U_Tiling_floatVal', 1.0) or 1.0)),
                                                   abs(float(e.get('V_Tiling_floatVal', 1.0) or 1.0))) > DECAL_TILING:
        return f'a cut-out pattern tiled more than {DECAL_TILING} times is kept whole'
    return ''


def wanted(path, d):
    """Whether an FH6 MatI (its material path as fh6_car.matis() gives it, its data) is a badge convert_badge()
    makes: a bundle, of a badge family; a detail or carbon pattern only if it reads an emblem picture (a carbon
    plate with an alpha map is a badge plate: the GTD's), is one decal cut to its shape (decal()), or is a metallic
    detail (metal_detail()). A plastic_ch1 or leather_ch1 MatI only if it is such a decal. A number plate's face
    and characters too (plate())."""
    if d[:4] == b'burG' and (plate(path) or (PLATES and path.startswith(PLATE_SEAL[0]) and PLATE_SEAL[1].search(d))):
        return True
    if d[:4] == b'burG' and path in DECAL_MATERIALS_OFF:
        return decal(path, d)
    if d[:4] != b'burG' or not any(w in path for w in FAMILY):
        return False
    if '/detail/' in path or '/carbonfiber/' in path:
        pics = [t.decode('latin-1').replace('\\', '/').split('/')[-1] for t in re.findall(rb'[ -~]{6,}?\.swatchbin', d)]
        if path == METAL_DETAIL_MATERIAL:
            return metal_detail(path, pics)
        return any(EMBLEM.search(p) for p in pics) or (b'_alpha_' in d.lower() and '/carbonfiber/' in path) or \
            decal(path, d)
    return True
