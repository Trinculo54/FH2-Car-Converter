"""FH6 -> FH2 converters for three per-car files: ManufacturerColors.bin (factory paints), LiveryMasks (Masks.xml and
its mask textures) and <MEDIA>.avpins (Forzavista points of interest). The evidence: docs/fh2-cars.md 3.6.

Reads and writes bytes/str only; nothing here touches a game folder. The mask texture code uses swatchbin.py
(in this folder, imported read-only); the paint-material helper uses fh6_model.py's bundle and MTPR code.

  ManufacturerColors : read_colors(), write_fh2_colors(), write_fh6_colors(), fh6_colors_to_fh2(),
                       fh2_paint_material()
  Livery masks       : parse_masks_xml(), write_masks_xml(), fh6_mask_texture_to_fh2(), fh6_masks_to_fh2()
  avpins             : parse_avpins(), write_avpins(), fh6_avpins_to_fh2()
"""
import io
import os
import re
import struct
import sys
import zlib
from collections import OrderedDict
import xml.etree.ElementTree as ET

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

# ======================================================================================================================
# Shared: Grub bundles with one blob
# ======================================================================================================================


def _align4(n):
    return (n + 3) & ~3


def read_grub(b):
    """A one-level Grub bundle: {'ver': (major, minor), 'blobs': [{'tag', 'ver', 'meta', 'data'}]}.
    FH2 writes Grub 1.0 (u16 blob count at 6, 16-byte header); FH6 Grub 1.1 (u32 blob count at 16, 20 bytes)."""
    if b[:4] != b'burG':
        raise ValueError('not a Grub bundle')
    ver = (b[4], b[5])
    if ver == (1, 0):
        n, pos = struct.unpack_from('<H', b, 6)[0], 16
    else:
        n, pos = struct.unpack_from('<I', b, 16)[0], 20
    hsize, total = struct.unpack_from('<II', b, 8)
    blobs = []
    for i in range(n):
        tag, vmaj, vmin, nmeta, moff, doff, dsize, usize = struct.unpack_from('<4sBBHIIII', b, pos + 24 * i)
        if dsize != usize:
            raise ValueError('compressed blob')
        blobs.append({'tag': tag[::-1].decode('latin-1'), 'ver': (vmaj, vmin), 'nmeta': nmeta, 'moff': moff,
                      'data': b[doff:doff + dsize]})
    return {'ver': ver, 'hsize': hsize, 'total': total, 'blobs': blobs}


def _one_blob_bundle(tag, blob_ver, data, grub_ver):
    """A Grub bundle holding one blob with no metadata, laid out as the games' ManufacturerColors.bin are:
    FH2 (1.0): 16 + 24 = 0x28 header; FH6 (1.1): 20 + 24 = 0x2C. Data right after, padded to 4 with zeros."""
    hsize = 0x28 if grub_ver == (1, 0) else 0x2C
    total = _align4(hsize + len(data))
    if grub_ver == (1, 0):
        head = struct.pack('<4sBBHII', b'burG', 1, 0, 1, hsize, total)
    else:
        head = struct.pack('<4sBBHIII', b'burG', grub_ver[0], grub_ver[1], 0, hsize, total, 1)
    head += struct.pack('<4sBBHIIII', tag.encode('latin-1')[::-1], blob_ver[0], blob_ver[1], 0, hsize, hsize,
                        len(data), len(data))
    return head + data + b'\0' * (total - hsize - len(data))


def _read7(b, p):
    """.NET 7-bit encoded length, then that many UTF-8 bytes."""
    n = s = 0
    while True:
        c = b[p]
        p += 1
        n |= (c & 0x7f) << s
        s += 7
        if c < 0x80:
            break
    return b[p:p + n].decode('utf-8'), p + n


def _write7(s):
    v = s.encode('utf-8')
    n, out = len(v), bytearray()
    while True:
        out.append((n & 0x7f) | (0x80 if n > 0x7f else 0))
        n >>= 7
        if not n:
            break
    return bytes(out) + v


# ======================================================================================================================
# 1. ManufacturerColors.bin
# ======================================================================================================================
#
# Grub bundle, one blob 'MNCL' (written reversed, "LCNM"):
#   u8 group count; per group (one factory colour choice):
#     u8 entry count; per entry (one paint applied to some zones):
#       selector  MNCL 1.0 (FH2): u16 zone bit mask
#                 MNCL 2.0 (FH6): u32 n, then n zone-group names (7-bit-length strings)
#       f32 x3    preview colour (sRGB, 0..1: FH2's is the sRGB encoding of its material's linear PaintColorColorParam)
#       string    paint material path (7-bit length)
#     MNCL 2.0 only, after the entries: three swatch lists, each u8 n + n x f32x3 (the UI swatches: list 0 the main
#     colour, list 2 the second colour, list 1 nearly always empty)
#
# FH6 zone-group names -> FH2 zone bits (the same table as carbin.PAINT_ZONES, which converts the models' paint
# zones; Wing_TertiaryColor 32768 is proved by FH2's 61440 = 4096|8192|16384|32768 selector, Trim1 -> 0 by
# DOD_Dart_68, whose FH2 file has a 0 entry where FH6 names Trim1)
PAINT_ZONES = {'Body': 1, 'Stripes': 2, 'Stripes0': 2, 'Stripes1': 2, 'Stripes2': 2, 'Hood': 4, 'Mirror': 8, 'Wing': 16,
               'p_WingEndPlates': 16, 'p_WingPlane': 16, 'p_WingStruts': 16, 'WindowTint': 128,
               'Body_SecondaryColor': 256, 'Hood_SecondaryColor': 512, 'Mirror_SecondaryColor': 1024,
               'Wing_SecondaryColor': 2048, 'Body_TertiaryColor': 4096, 'Hood_TertiaryColor': 8192,
               'Mirror_TertiaryColor': 16384, 'Wing_TertiaryColor': 32768, 'Wheel1': 262144, 'Trim1': 0}
FH2_SELECTOR_MAX = 0xFFFF  # MNCL 1.0's selector is a u16: Wheel1 (262144) can't be named in FH2's file


def read_colors(b):
    """Either game's ManufacturerColors.bin -> {'grub': (maj, min), 'mncl': (maj, min), 'groups': [{'entries':
    [{'sel': int | [names], 'col': (r, g, b), 'path': str}], 'swatches': None | [[rgb...], [rgb...], [rgb...]]}]}."""
    g = read_grub(b)
    bl = g['blobs'][0]
    if bl['tag'] != 'MNCL':
        raise ValueError(f'blob {bl["tag"]}, not MNCL')
    d, ver = bl['data'], bl['ver']
    p = 0
    groups = []
    ng = d[p]
    p += 1
    for _ in range(ng):
        ne = d[p]
        p += 1
        ents = []
        for _ in range(ne):
            if ver == (1, 0):
                sel = struct.unpack_from('<H', d, p)[0]
                p += 2
            elif ver == (1, 1):
                sel = struct.unpack_from('<I', d, p)[0]
                p += 4
            else:
                n = struct.unpack_from('<I', d, p)[0]
                p += 4
                sel = []
                for _ in range(n):
                    s, p = _read7(d, p)
                    sel.append(s)
            col = struct.unpack_from('<3f', d, p)
            p += 12
            path, p = _read7(d, p)
            ents.append({'sel': sel, 'col': col, 'path': path})
        sw = None
        if ver[0] >= 2:
            sw = []
            for _ in range(3):
                if p >= len(d):  # a mod car's file can stop a byte short (its last list's count; FH6 reads it so)
                    sw.append([])
                    continue
                n = d[p]
                p += 1
                sw.append([struct.unpack_from('<3f', d, p + 12 * k) for k in range(n)])
                p += 12 * n
        groups.append({'entries': ents, 'swatches': sw})
    if p != len(d):
        raise ValueError(f'{len(d) - p} bytes left in MNCL')
    return {'grub': g['ver'], 'mncl': ver, 'groups': groups}


def write_fh2_colors(groups):
    """FH2's ManufacturerColors.bin (Grub 1.0, MNCL 1.0, u16 selectors) from groups as read_colors() gives them
    (selectors as ints)."""
    d = bytearray([len(groups)])
    for g in groups:
        d.append(len(g['entries']))
        for e in g['entries']:
            if not isinstance(e['sel'], int) or not 0 <= e['sel'] <= FH2_SELECTOR_MAX:
                raise ValueError(f'selector {e["sel"]!r} is not an FH2 (u16) zone mask')
            d += struct.pack('<H3f', e['sel'], *e['col'])
            d += _write7(e['path'])
    return _one_blob_bundle('MNCL', (1, 0), bytes(d), (1, 0))


def write_fh6_colors(groups):
    """FH6's layout (Grub 1.1, MNCL 2.0), for round-trip checks."""
    d = bytearray([len(groups)])
    for g in groups:
        d.append(len(g['entries']))
        for e in g['entries']:
            d += struct.pack('<I', len(e['sel']))
            for s in e['sel']:
                d += _write7(s)
            d += struct.pack('<3f', *e['col'])
            d += _write7(e['path'])
        for lst in g['swatches']:
            d.append(len(lst))
            for c in lst:
                d += struct.pack('<3f', *c)
    return _one_blob_bundle('MNCL', (2, 0), bytes(d), (1, 1))


def zone_mask(names, unknown=None, zones=None):
    """FH6 zone-group names -> FH2 bit mask (u16 part only). Names with no FH2 bit, or a bit beyond u16, are
    collected in `unknown` (a list) if given. zones: a car's own table (fh6_car.zone_bits(): a second or third set of
    stripes on spare bits), else PAINT_ZONES."""
    m = 0
    for n in names:
        bit = (zones or PAINT_ZONES).get(n)
        if bit is None or bit > FH2_SELECTOR_MAX:
            if unknown is not None:
                unknown.append(n)
            continue
        m |= bit
    return m


def srgb_to_linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def linear_to_srgb(c):
    return tuple(x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in c)


def paint_kind(path):
    """A paint's kind from its file name: FH6 calibrated paints end _solid, _met, _pearl, _matt, _special,
    _historic, _satin (+ maker); FH2 carcolors names often say metallic / pearl / matte."""
    n = path.replace('\\', '/').split('/')[-1].lower()
    if n.endswith('.materialbin'):
        n = n[:-12]
    for k, words in (('matte', ('_matt', 'matte', '_satin', 'satin', 'flat')), ('pearl', ('pearl', 'tricoat', 'tintcoat')),
                     ('metallic', ('_met', 'metallic', 'met_')), ('solid', ('_solid', 'solid'))):
        if any(w in n for w in words):
            return k
    return None


def fh2_local_paint_path(media, name):
    """Where a pack's own paint material goes, as FH2 stock cars do it (421 of FH2's factory-colour paths point into
    the car's own zip): the path string for ManufacturerColors.bin, and the entry name in the car zip."""
    stem = re.sub(r'[^a-z0-9_]', '_', name.lower().replace('.materialbin', ''))
    return (f'Game:\\Media\\cars\\{media.lower()}\\materials\\carcolors\\{stem}.materialbin',
            f'Materials/CarColors/{stem}.materialbin')


def fh6_colors_to_fh2(fh6_bytes, fh2_template=None, path_map=None, keep_zero=False, merge_same_mask=True,
                      report=None, zones=None):
    """FH6 ManufacturerColors.bin -> FH2's.

    Per entry: zone names -> FH2 bits (PAINT_ZONES); preview colour kept as is (same encoding in both games: 3,265
    of FH6's entries on cars in both games repeat FH2's floats exactly); material path -> path_map(fh6_path, entry,
    group index) if given, else the FH2 template's paint for the same group and selector (fh2_template: an FH2
    ManufacturerColors.bin, e.g. the base car's), else FH6's path unchanged (FH2 can't load it: give path_map).
    FH6's swatch lists are dropped (FH2 has none). Entries whose mask comes out 0 (Trim1, Override*, Body0-7,
    Wheel1/2, Stripes3, Trim2) are dropped unless keep_zero; a later entry with the same mask in a group as an
    earlier one (Stripes and Stripes2 both -> 2) is dropped when merge_same_mask. Groups left empty are dropped.
    `report`, a list, gets a line for each thing dropped or kept unmapped."""
    src = read_colors(fh6_bytes)
    # Forza Motorsport's file is MNCL 1.1: a u32 mask where FH6 has names, of FH2's own bits (the first colour's
    # selectors are FH2's own file's for 30 of 30 cars both games have); its bits past FH2's u16 (65536 and 1048576)
    # are dropped as FH6's zones without an FH2 bit are
    if src['mncl'][0] < 2 and src['mncl'] != (1, 1):
        raise ValueError('not an FH6 (MNCL 2.0) file')
    tmpl = read_colors(fh2_template)['groups'] if fh2_template else None
    rep = report if report is not None else []
    out = []
    for gi, g in enumerate(src['groups']):
        ents, seen = [], set()
        for e in g['entries']:
            unknown = []
            if isinstance(e['sel'], int):
                m = e['sel'] & FH2_SELECTOR_MAX
                if e['sel'] > FH2_SELECTOR_MAX:
                    unknown.append(hex(e['sel'] & ~FH2_SELECTOR_MAX))
            else:
                m = zone_mask(e['sel'], unknown, zones)
            if unknown:
                rep.append(f'group {gi}: zones {unknown} have no FH2 bit in MNCL 1.0')
            if m == 0 and not keep_zero:
                rep.append(f'group {gi}: entry {e["sel"]} dropped (mask 0)')
                continue
            if merge_same_mask and m in seen:
                rep.append(f'group {gi}: entry {e["sel"]} dropped (mask {m} already painted in this group)')
                continue
            seen.add(m)
            path = None
            if path_map:
                path = path_map(e['path'], e, gi)
            if path is None and tmpl and gi < len(tmpl):
                same = [t for t in tmpl[gi]['entries'] if t['sel'] == m]
                if same:
                    path = same[0]['path']
            if path is None:
                rep.append(f'group {gi}: {e["path"]} kept (no FH2 paint given for it)')
                path = e['path']
            ents.append({'sel': m, 'col': tuple(e['col']), 'path': path})
        if ents:
            out.append({'entries': ents, 'swatches': None})
        else:
            rep.append(f'group {gi} dropped (no entries left)')
    if len(out) > 255:
        raise ValueError('more than 255 groups')
    return write_fh2_colors(out)


# ---- paint materials (FH2 carpaint_standard): what a pack writes for colours FH2's library hasn't got

# MTPR parameter names of FH2's carpaint_standard (CRC-32 of the name = the hash in the file; names found in the
# shaders' own strings) and of FH6's car_automotive_paint (its shaderbin.xml lists them)
FH2_PAINT_PARAMS = {'PaintColorColorParam': 0xc0cb2820, 'FlakeAmount_floatVal': 0x86ef8fb1,
                    'FlakeGloss_floatVal': 0x99cc69b1, 'FlakeNormalIntensity_floatVal': 0x2a57c2b6,
                    'BaseCoatScalar_floatVal': 0x74226c85, 'PaintType_floatVal': 0x18f91688,
                    'UniqueBaseColorSwitchBool': 0xe1d827fd, 'UniqueBaseColorColorParam': 0xea718fbe,
                    'ColorGroupSwitchBool': 0x78004a9c, 'UniqueBaseTextureSwitchBool': 0x9615caaa,
                    'LiverySwitchBool': 0xff73057f, 'FlakeMaskSwitchBool': 0xf03e432f,
                    'CH1AlphaSwitchBool': 0xe159d67b, 'CH1DiffuseTextureSwitchBool': 0x7169ac81,
                    'CH1NormalSwitchBool': 0x76c4a90e, 'CH1NormalHeightScale': 0x3f770dfc,
                    'UseGenericMudBool_mud': 0x5b953f15}
BASE_LIVERY_PICTURE = 0x10350bbc  # a base livery paint's picture (a carpaint_livery sticker's too)
FH6_PAINT_PARAMS = {'PaintColorColorParam': 0xc0cb2820, 'FlakeColorColorParam': 0x38b56360,
                    'FlakeCoverage_floatVal': 0x604ba06b, 'FlakeRoughness_floatVal': 0x4e547d2c,
                    'ClearCoatRoughness_floatVal': 0x18a539dd, 'ClearCoatCoverage_floatVal': 0x22cb725e,
                    'GlancingFlopColorColorParam': 0x682db27e, 'ColorFlopSwitchBool': 0xb10fd456}
FH2_LIB = 'Game:\\Media\\cars\\_library\\materials\\'
# stock FH2 carcolors paints to build a pack's own paints from, by kind: each the stock paint nearest its kind's
# median flake parameters (FlakeAmount, FlakeGloss, FlakeNormalIntensity, BaseCoatScalar): solid = the 72 with
# FlakeAmount <= 0.1 (median 0, 0.125, 0.2, 0.946), pearl = the 38 named *pearl, matte = the 7 named matte/satin.
# Metallic: FH2's 102 library metallics set different values; the 37 that set all four sit at BaseCoat 0.75 (the
# first template, steelgreymetallic), but 65 use less (28 set only FlakeAmount and BaseCoat: median 0.85, 0.25). The
# GTD came out flat, like plastic, in photo mode on steelgreymetallic, so the metallic template is that group's
# middle (crystalredmetallic, 0.848 and 0.25; colour replaced). [Inferred: BaseCoat is how much plain colour shows
# under the flake and clear coat; the in-game comparison decides.]
PAINT_TEMPLATES = {'solid': 'carcolors\\matadorred.materialbin',
                   'metallic': 'carcolors\\crystalredmetallic.materialbin',
                   'pearl': 'carcolors\\shadowbluepearl.materialbin',
                   'matte': 'carcolors\\satinsilvermetacura.materialbin'}
# FH6 non-paint materials in factory colours -> FH2's, from the cars in both games (entries aligned by position):
# livery_sticker 31 of 77 carpaint_livery (the rest colour variants), nodraw 6 of 6, carbonfiber 5 of 5,
# carbonfiberpolished 1 of 1, chrome 1 of 1. plastic: 8 of 9 are the Wrangler's own blkplastic_lgl_nocloud (in its
# zip, not the library), so the library plastic FH2's factory colours use most (blkplastic_rgh_lmgl, 6 entries)
NONPAINT_MAP = {'livery_sticker': 'basematerials\\carpaint_livery.materialbin',
                'plastic': 'basematerials\\blkplastic_rgh_lmgl.materialbin',
                'nodraw': 'carliveries\\nostripe.materialbin',
                'carbonfiber': 'basematerials\\carbonfiber_001.materialbin',
                'carbonfiberpolished': 'basematerials\\carbonfiber_005.materialbin',
                'chrome': 'basematerials\\chrome.materialbin'}


def fh2_library_paints(entries):
    """{FH2 path: (preview sRGB, kind)} of FH2's library carcolors paints (carpaint_standard), from (zip entry name,
    bytes) pairs of media\\cars\\_library\\Materials.zip. The preview is linear_to_srgb(PaintColorColorParam)."""
    import fh6_model as fm
    out = {}
    for name, b in entries:
        n = name.replace('\\', '/')
        if not n.lower().startswith('carcolors/') or not n.lower().endswith('.materialbin'):
            continue
        _, blobs = fm.read_bundle(b)
        matl = next((x for x in blobs if x['tag'] == 'MATL'), None)
        if matl is None or fm.meta(matl, 'Name') != b'carpaint_standard':
            continue
        pc = fh2_material_params(b).get('PaintColorColorParam')
        if pc:
            out[FH2_LIB + n.replace('/', '\\')] = (linear_to_srgb(pc[:3]), paint_kind(n))
    return out


def local_paint_map(media, read_fh2_library, materials_out, default_kind='metallic', library=None, tol=1 / 512,
                    pictures=None, livery_template=None, kind_of=None, taken=None, own=None):
    """A path_map for fh6_colors_to_fh2. FH6's non-paint materials go by NONPAINT_MAP. A paint whose preview colour
    an FH2 library paint has (within `tol`, from fh2_library_paints(); one of the same kind first) gets that paint:
    FH6 kept FH2's preview floats on many cars while swapping the material; on the cars in both games (1,671
    entries) this gives FH2's own paint for 469 and another of the same colour for 105. Any other paint gets a car-local FH2
    paint (fh2_local_paint_path), built by fh2_paint_material from PAINT_TEMPLATES[its kind] with the preview colour
    made linear. read_fh2_library(rel) -> bytes of media\\cars\\_library\\Materials.zip's entry `rel` (e.g.
    'carcolors/matadorred.materialbin'). materials_out: {zip entry name: materialbin bytes}, filled with the paints
    the pack must add to the car zip. One FH6 paint used with two preview colours gets two FH2 paints (the second
    named <stem>_<rrggbb>).
    A paint that reads a picture (FH6's base livery paints: car_automotive_paint with a _BaseColorAlpha picture of
    the car's own, on 64 cars; the #55 787B's blue, yellow and black) becomes FH2's base livery paint: 14 stock
    cars have one (the TF and FF cars' <car>_BaseLivery: carpaint_standard, LiverySwitchBool and
    CH1DiffuseTextureSwitchBool on, its picture 0x10350bbc), read through TEXCOORD0 as FH6's is (the 787B's body
    makes sense in that set alone; the TF cars' bodies have the livery layout in it). pictures(fh6_path) -> the
    FH2 map's game path, or None; livery_template: a stock base livery paint's bytes.
    kind_of(fh6_path) -> a paint's kind where its file name has no word for one, or None (fh5_colours.py reads it
    from the paint's own values); taken: names of paints someone else has put in materials_out, which a paint of
    this map's own must not take (it gets its <stem>_<rrggbb> name).
    own(fh6_path) -> an FH2 paint's bytes made from the FH6 paint's own values (fh2_paint.maker), or None: such a
    paint is used before any library paint of the same colour."""
    made = {}
    lib = list((library or {}).items())

    def pm(fh6_path, entry, gi):
        stem = fh6_path.replace('\\', '/').split('/')[-1].lower()
        stem = stem[:-12] if stem.endswith('.materialbin') else stem
        if stem in NONPAINT_MAP:
            return FH2_LIB + NONPAINT_MAP[stem]
        pic = pictures(fh6_path) if pictures and livery_template else None
        if pic:
            # shortcut: the picture's alpha isn't used (CH1AlphaSwitchBool stays off), look at it when a car's base
            # livery picture has see-through parts
            import fh6_model as fm
            path, zentry = fh2_local_paint_path(media, stem)
            if zentry not in materials_out:
                materials_out[zentry] = fm.mati_texture(livery_template, BASE_LIVERY_PICTURE, pic)
            return path
        data = own(fh6_path) if own else None
        if data:
            path, zentry = fh2_local_paint_path(media, stem + '_fh6' if taken and stem in taken else stem)
            materials_out.setdefault(zentry, data)
            return path
        rgb = tuple(entry['col'])
        if lib:
            kind = paint_kind(fh6_path) or (kind_of(fh6_path) if kind_of else None)
            near = [(p, k) for p, (c, k) in lib if max(abs(x - y) for x, y in zip(c, rgb)) <= tol]
            if near:
                same = [p for p, k in near if k == kind]
                return (same or [p for p, k in near])[0]
        name = stem
        if (name in made and made[name] != rgb) or (taken and name in taken):
            name = '%s_%02x%02x%02x' % ((stem,) + tuple(int(round(255 * min(max(c, 0), 1))) for c in rgb))
        path, zentry = fh2_local_paint_path(media, name)
        if zentry not in materials_out:
            kind = paint_kind(fh6_path) or (kind_of(fh6_path) if kind_of else None) or default_kind
            tmpl = read_fh2_library(PAINT_TEMPLATES[kind].replace('\\', '/'))
            materials_out[zentry] = fh2_paint_material(tmpl, srgb_to_linear(rgb))
            made[name] = rgb
        return path
    return pm


def fh2_material_params(b):
    """{name or hash: value} of an FH2 materialbin's MTPR (FH2 MTPR 2.0: u8 count; records 02 00, u32 name CRC-32,
    u8 type (0/1 four floats, 2 float, 3 bool, 4 int, 11 two floats, 6 string), value; then CRC-32 of the records'
    bytes, a word, zeros)."""
    import fh6_model as fm
    names = {v: k for k, v in FH2_PAINT_PARAMS.items()}
    _, blobs = fm.read_bundle(b)
    mt = next(x for x in blobs if x['tag'] == 'MTPR')
    d, p, out = mt['data'], 1, {}
    sizes = {0: 16, 1: 16, 2: 4, 3: 4, 4: 4, 11: 8}
    for _ in range(d[0]):
        h, k = struct.unpack_from('<I', d, p + 2)[0], d[p + 6]
        p += 7
        if k == 6:
            n, p = fm._varint(d, p)
            v = d[p:p + n].decode('latin-1')
            p += n + 4
        else:
            fmt = {0: '<4f', 1: '<4f', 2: '<f', 3: '<i', 4: '<i', 11: '<2f'}[k]
            v = struct.unpack_from(fmt, d, p)
            v = v if len(v) > 1 else v[0]
            p += sizes[k]
        out[names.get(h, '%08x' % h)] = v
    return out


def fh2_paint_material(template, linear_rgb):
    """An FH2 carpaint_standard materialbin: `template` (a stock FH2 one of the kind wanted: solid, metallic, pearl,
    matte...) with PaintColorColorParam's RGB made `linear_rgb` (the template's alpha kept: 1.0 on most, 0.914 on
    20) and its MTPR CRC redone (fh6_model.mati_set). FH2's stock previews are linear_to_srgb(PaintColorColorParam)
    (1,867 of 2,926 entries to 1e-3), so a pack makes linear_rgb = srgb_to_linear(the preview colour)."""
    import fh6_model as fm
    alpha = fh2_material_params(template).get('PaintColorColorParam', (0, 0, 0, 1.0))[3]
    return fm.mati_set(template, 'PaintColorColorParam', tuple(linear_rgb[:3]) + (alpha,))


# ======================================================================================================================
# 2. Livery masks
# ======================================================================================================================
#
# Masks.xml (same schema in both games): <LiveryMasks > with one element per projection: Front, Back, Top, Left,
# Right, Wing (FH2); FH6 adds Glass_Front, Glass_Back, Glass_Top, Glass_Left, Glass_Right. A valid one has
# xorigin yorigin top bottom left right (pixels of the livery atlas, from its centre, y up: column = x + W/2,
# row = H/2 - y; left/right/top/bottom are the min/max of the content, xorigin/yorigin the rectangle's centre),
# xAxis yAxis (which car-space axis runs along the atlas's x and y), xScale yScale (always 1) and rotation (degrees).
# Each projection's texture (<name>.swatchbin, lower case in FH2) is that atlas region's mask: 8-bit coverage of the
# body panels in the livery UV (the models' TEXCOORD3), BC4, one mip. FH2's atlas is 1024 x 1024; FH6's 2048 x 1024,
# its left half the body (the same pixels as FH2's) and its right half the windows (TEXCOORD3 u 1..2).

FH2_MASKS = ('Front', 'Back', 'Top', 'Left', 'Right', 'Wing')
_MASK_ATTRS = ('valid', 'xorigin', 'yorigin', 'top', 'bottom', 'left', 'right', 'xAxis', 'yAxis', 'xScale', 'yScale',
               'rotation')


def parse_masks_xml(text):
    """Masks.xml -> OrderedDict(element name -> OrderedDict(attributes as strings))."""
    if isinstance(text, bytes):
        text = text.decode('utf-8-sig')
    root = ET.fromstring(text)
    return OrderedDict((el.tag, OrderedDict(el.attrib)) for el in root)


def write_masks_xml(masks):
    """Masks.xml as both games write it: declaration, '<LiveryMasks >', a tab-indented element per projection with
    ' />', CRLF line ends and a final CRLF."""
    lines = ['<?xml version="1.0" ?>', '<LiveryMasks >']
    for name, at in masks.items():
        lines.append('\t<%s %s />' % (name, ' '.join('%s="%s"' % (k, v) for k, v in at.items())))
    lines.append('</LiveryMasks>')
    return ('\r\n'.join(lines) + '\r\n').encode('utf-8')


def _fmt(v):
    return '%f' % v


def fh6_mask_texture_to_fh2(fh6_sw, fh2_template, report=None):
    """One FH6 mask texture -> FH2's, under `fh2_template` (any FH2 mask: they share one header, BC4 1024 x 1024 one
    mip, 2D tiled, GUID 0...01). Returns (FH2 swatchbin, x shift to add to the mask's x attributes).

    BC4 FH6 masks are moved block for block (no re-encoding): FH6's row-order blocks, the left 1024 columns of a
    2048-wide atlas, retiled as FH2's. Others (R8 with mips: FER_F50_95) are decoded, cropped and re-encoded in the
    template's own format (swatchbin.encode_fh2)."""
    import numpy as np
    import swatchbin as sb
    h6 = sb.fh6_header(fh6_sw)
    h2 = sb.fh2_header(fh2_template)
    W2, H2 = h2['w'], h2['h']
    if h6['h'] != H2 or h6['w'] < W2:
        raise ValueError(f'FH6 mask {h6["w"]}x{h6["h"]} can\'t go in an FH2 {W2}x{H2} one')
    shift = (h6['w'] - W2) / 2
    if h6['w'] > W2 and report is not None:
        a = np.asarray(sb.decode_fh6_image(fh6_sw))
        a = a[..., 0] if a.ndim == 3 else a
        if a[:, W2:].any():
            report.append(f'mask content beyond column {W2} dropped ({int((a[:, W2:] > 0).sum())} pixels)')
    if h6['fmt'] == h2['fmt'] == 'bc4' and h2['mips'] == 1:
        el = sb.fh6_elements(fh6_sw, 0)[0][2]                      # (rows, cols, 8) BC4 blocks in row order
        return sb.fh2_pack(fh2_template, [el[:, :W2 // 4]]), shift
    # fallback: decode, crop, re-encode in the template's format and mips
    img = sb.decode_fh6_image(fh6_sw)
    a = np.asarray(img)
    a = a[..., 0] if a.ndim == 3 else a
    a = a[:, :W2]
    plan = sb.fh2_plan(W2, H2, h2['mips'], h2['fmt'], h2['tile'])
    from PIL import Image
    base = Image.fromarray(a)
    levels = []
    for rw, rh, *_ in plan:
        lv = base if (rw, rh) == (W2, H2) else base.resize((rw, rh), Image.BOX)
        lv = np.asarray(lv)
        if h2['fmt'] not in ('r8', 'bc4', 'bc4s'):
            lv = np.stack([lv, lv, lv, np.full_like(lv, 255)], -1)
        levels.append(lv)
    return sb.encode_fh2(levels, fh2_template), shift


def fh6_masks_to_fh2(fh6_xml, fh6_textures, fh2_template, report=None):
    """FH6 LiveryMasks -> FH2's: (Masks.xml bytes, {file name: swatchbin bytes}).

    fh6_textures: {file name or stem (any case): FH6 swatchbin}. Glass_* projections are dropped (FH2 has no slot:
    its parser's strings know only the six, and FH2 windows have no livery UV). Each kept valid projection's x
    attributes (xorigin, left, right) move by the texture's shift (+512 for FH6's 2048-wide atlas); y and the rest
    are kept as FH6 wrote them. A valid projection with no texture, or an invalid one, is written valid="false"."""
    rep = report if report is not None else []
    m6 = parse_masks_xml(fh6_xml)
    tex = {re.sub(r'\.swatchbin$', '', k.replace('\\', '/').split('/')[-1].lower()): v for k, v in fh6_textures.items()}
    out_xml, out_tex = OrderedDict(), {}
    for name in FH2_MASKS:
        at = m6.get(name)
        if at is None or at.get('valid') != 'true' or name.lower() not in tex:
            if at is not None and at.get('valid') == 'true':
                rep.append(f'{name}: valid but no texture: written invalid')
            out_xml[name] = OrderedDict([('valid', 'false')])
            continue
        sw, shift = fh6_mask_texture_to_fh2(tex[name.lower()], fh2_template, rep)
        new = OrderedDict(at)
        for k in ('xorigin', 'left', 'right'):
            new[k] = _fmt(float(at[k]) + shift)
        out_xml[name] = new
        out_tex[name.lower() + '.swatchbin'] = sw
    dropped = [n for n in m6 if n not in FH2_MASKS]
    if dropped:
        rep.append(f'dropped (no FH2 slot): {dropped}')
    return write_masks_xml(out_xml), out_tex


# ======================================================================================================================
# 3. avpins
# ======================================================================================================================
#
# XML. <PointsOfInterest Template="<_library template>"> with InitialStates (Set/UnSet State= OverrideMode="Add"),
# Views (View Name Locator: Pos X Y Z, Size Width, Limits, Direction) and PointOfInterest elements (Name, IconPath,
# IconType, Tutorial*, flags; PreConditions, Visibility Enabled Locator [IconScale InstantSelect]: Pos, Axis, Apex,
# ActiveApex, MidApex, Distance, LookAt/Pos, Camera, Cursor, PartVisibilityAffects; Action Cinematic ShouldHideUI
# RestoreAnimationState FadeOutUITransition SceneName: Requires/POI, SetView; PostConditions). A car's file is a
# delta on its template: a POI with a template POI's Name replaces it, Name + OverrideMode="Remove" deletes it.
# Positions are metres in the named locator's frame (Locators.xml; "root" = car space, x right, y up, z forward).
#
# FH6 adds: attributes Guid, Icon, PGPin (and IconType "None"/""), a UTF-8 BOM, often an <?xml?> declaration, no
# Template (315 files: a delta on Default, which their Remove entries target), one template FH2 lacks
# (MidEngine_StorageFR_Butterfly), nine template POIs (the customise pins below), cinematics FH2 names by path, a
# few cinematics FH2 lacks, locators (carLocator_bumperR, skirtR, AVPinsFront, AVPinsRear, Trunk) that come with
# FH6's Locators.xml.

FH6_ONLY_ATTRS = ('Guid', 'Icon', 'PGPin')
FH6_ONLY_POIS = {'CustomizeBack', 'CustomizeFront', 'CustomizeHorn', 'CustomizeLicensePlate', 'CustomizeSide',
                 'CustomizeWheels', 'PaintOptions', 'Rollout', 'UpgradePreset'}
FH2_ICON_TYPES = ('CarInteraction', 'Tour', 'Customize', 'Community')


def parse_avpins(text):
    if isinstance(text, bytes):
        text = text.decode('utf-8-sig')
    return ET.fromstring(text.lstrip('\ufeff'))


def write_avpins(root):
    """FH2's layout: a leading CRLF, no declaration or BOM, two-space indent, '<Tag a="b"/>' for empty elements,
    CRLF line ends, no final newline."""
    out = io.StringIO()

    def esc(v):
        return (v.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;'))

    def w(el, depth):
        ind = '  ' * depth
        at = ''.join(' %s="%s"' % (k, esc(v)) for k, v in el.attrib.items())
        kids = list(el)
        if not kids:
            out.write('\r\n%s<%s%s/>' % (ind, el.tag, at))
            return
        out.write('\r\n%s<%s%s>' % (ind, el.tag, at))
        for c in kids:
            w(c, depth + 1)
        out.write('\r\n%s</%s>' % (ind, el.tag))
    w(root, 0)
    return out.getvalue().encode('utf-8')


def _poi_names(root):
    return [p.get('Name') for p in root.findall('PointOfInterest')]


def _flatten(template_root, car_root):
    """A template and a car delta as one full list (POIs and Views by Name, the car's replacing or removing)."""
    full = ET.Element('PointsOfInterest')
    ini = ET.SubElement(full, 'InitialStates')
    for src in (template_root, car_root):
        if src is not None and src.find('InitialStates') is not None:
            for c in src.find('InitialStates'):
                ini.append(c)
    views = OrderedDict()
    pois = OrderedDict()
    for src in (template_root, car_root):
        if src is None:
            continue
        for v in (src.find('Views') if src.find('Views') is not None else []):
            if v.get('OverrideMode') == 'Remove':
                views.pop(v.get('Name'), None)
            else:
                views[v.get('Name')] = v
        for p in src.findall('PointOfInterest'):
            if (p.get('OverrideMode') or p.get('Overridemode')) == 'Remove':
                pois.pop(p.get('Name'), None)
            else:
                pois[p.get('Name')] = p
    vv = ET.SubElement(full, 'Views')
    for v in views.values():
        vv.append(v)
    for p in pois.values():
        full.append(p)
    return full


def fh6_avpins_to_fh2(fh6_text, fh2_templates, fh6_templates=None, fh2_cinematics=None, locators=None, report=None):
    """FH6 <MEDIA>.avpins -> FH2's (bytes).

    fh2_templates / fh6_templates: {template name: its text} from each game's media\\cars\\_library\\*.avpins.
    fh2_cinematics: the entry names of FH2's media\\Cinematics.zip (without .xml); a cinematic FH6 names bare that FH2
    has under a folder (Medium_Tour_55x173 -> Tours\\Autovista\\Generic_Tours\\Medium_Tour_55x173) gets FH2's path.
    locators: the names in the Locators.xml the pack ships (FH6's), to report pins on locators it hasn't got.

    - A Template FH2 has is kept; no Template is made "Default" (what FH6's Remove entries in those files target);
      a template FH2 lacks (MidEngine_StorageFR_Butterfly) is flattened with FH6's copy and written against
      Default, with Remove entries for Default's POIs and Views it doesn't keep.
    - FH6's nine customise POIs and their Remove entries go; Guid, Icon, PGPin go; IconType "None"/"" becomes the
      template's value for that POI, else CarInteraction; '' for SceneName and Tutorial IDs becomes ' ' as FH2
      writes them; 'Overridemode' is spelled OverrideMode; a View Locator '' becomes root.
    - Positions, angles, distances, conditions and locator names are kept (FH6's Locators.xml goes with the car)."""
    rep = report if report is not None else []
    t2 = {k.lower(): (k, v) for k, v in fh2_templates.items()}
    t6 = {k.lower(): v for k, v in (fh6_templates or {}).items()}
    root = parse_avpins(fh6_text)
    tname = root.get('Template')
    if tname and tname.lower() in t2:
        out_t = t2[tname.lower()][0]
        body = root
    elif not tname:
        out_t = t2['default'][0]
        body = root
        rep.append('no Template: written as Template="Default"')
    else:
        base = parse_avpins(t6[tname.lower()]) if tname.lower() in t6 else None
        rep.append(f'template {tname} not in FH2: flattened ({"FH6 copy" if base is not None else "not found"})'
                   ' and written against Default')
        flat = _flatten(base, root)
        dflt = parse_avpins(t2['default'][1])
        keep_p = set(_poi_names(flat))
        keep_v = {v.get('Name') for v in flat.find('Views')}
        for v in dflt.find('Views'):
            if v.get('Name') not in keep_v:
                ET.SubElement(flat.find('Views'), 'View', OrderedDict([('Name', v.get('Name')), ('Locator', 'root'),
                                                                        ('OverrideMode', 'Remove')]))
        for n in _poi_names(dflt):
            if n not in keep_p:
                ET.SubElement(flat, 'PointOfInterest', OrderedDict([('Name', n), ('OverrideMode', 'Remove')]))
        out_t, body = t2['default'][0], flat
    tmpl_root = parse_avpins(t2[out_t.lower()][1])
    tmpl_pois = {p.get('Name'): p for p in tmpl_root.findall('PointOfInterest')}

    new = ET.Element('PointsOfInterest', OrderedDict([('Template', out_t)]))
    ini = ET.SubElement(new, 'InitialStates')
    for c in (body.find('InitialStates') if body.find('InitialStates') is not None else []):
        ini.append(c)
    vs = ET.SubElement(new, 'Views')
    for v in (body.find('Views') if body.find('Views') is not None else []):
        v = _clean(v)
        if v.get('OverrideMode') != 'Remove' and v.get('Locator', None) == '':
            v.set('Locator', 'root')
        vs.append(v)
    dropped = 0
    for p in body.findall('PointOfInterest'):
        name = p.get('Name')
        if name in FH6_ONLY_POIS or p.get('Icon') in FH6_ONLY_POIS:
            dropped += 1
            continue
        p = _clean(p)
        if p.get('OverrideMode') == 'Remove' and name not in tmpl_pois:
            continue                                   # removes something the FH2 template hasn't got
        if p.get('IconType') is not None and p.get('IconType') not in FH2_ICON_TYPES:
            tp = tmpl_pois.get(name)
            p.set('IconType', tp.get('IconType') if tp is not None and tp.get('IconType') in FH2_ICON_TYPES
                  else 'CarInteraction')
        for k in ('TutorialAudioID', 'TutorialTextID'):
            if p.get(k) == '':
                p.set(k, ' ')
        for a in p.iter('Action'):
            if a.get('SceneName') == '':
                a.set('SceneName', ' ')
            c = a.get('Cinematic')
            if c and c.strip() and fh2_cinematics is not None:
                a.set('Cinematic', _cinematic(c, fh2_cinematics, rep))
        if locators is not None:
            for v in p.iter('Visibility'):
                if v.get('Locator') not in locators and v.get('Locator') not in ('root', None):
                    rep.append(f'{name}: locator {v.get("Locator")} not in the car\'s Locators.xml')
        new.append(p)
    if dropped:
        rep.append(f'{dropped} FH6-only customise POIs dropped')
    return write_avpins(new)


def _clean(el):
    """A deep copy without FH6-only attributes, 'Overridemode' spelled as FH2 spells it."""
    el = ET.fromstring(ET.tostring(el))
    for e in el.iter():
        for k in FH6_ONLY_ATTRS:
            e.attrib.pop(k, None)
        if 'Overridemode' in e.attrib:
            v = e.attrib.pop('Overridemode')
            e.set('OverrideMode', v)
    return el


def _cinematic(name, fh2_cinematics, rep):
    key = name.replace('/', '\\').strip('\\').lower()
    by_path = {c.replace('/', '\\').lower(): c for c in fh2_cinematics}
    if key in by_path:
        return name
    by_base = {}
    for c in fh2_cinematics:
        by_base.setdefault(c.replace('/', '\\').split('\\')[-1].lower(), c)
    if key in by_base:
        return by_base[key].replace('/', '\\')
    rep.append(f'cinematic {name} not in FH2\'s Cinematics.zip (kept; stock FH2 avpins name 8 such)')
    return name
