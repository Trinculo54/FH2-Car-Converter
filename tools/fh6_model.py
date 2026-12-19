"""Makes an FH6 car model into an FH2 one, so that it can take the place of a part of a stock FH2 car in a car
pack (make_car_pack.py's model= folder).

usage: fh6_model.py <game Mount folder> <base car> <part> <converted .modelbin or -> <FH6 .modelbin> <out .modelbin>
                    --map <material map .csv> [--material <FH6 material>=<FH2 material>]... [--keep-place]
                    [--lods <flags>=<flags>]... [--ao-at <u>,<v>] [--ao-shift <n>] [--surface <MatI CRC>=<r>,<g>,<b>,<metal>[,<gloss>]]...
       fh6_model.py hide <game Mount folder> <base car> <part> <out .modelbin>
       fh6_model.py merge <game Mount folder> <base car> <part> <out .modelbin> <converted .modelbin>...
       fh6_model.py polar <.modelbin> <FH2 material> <repeats a turn> <v at the inner edge> <v at the outer>
                    (a brake rotor's face of that material unwrapped round the disc, as FH2's rotor textures
                    want it: polar())
       fh6_model.py density <.modelbin> <FH2 material> <TEXCOORD k> <repeats a metre in u> <in v> [max]
                    (that material's TEXCOORD k scaled to repeat so: uv_density(); with max, only where it repeats
                    more finely, by one factor both ways)
       fh6_model.py place <.modelbin> <a00 a01 a02 a10 a11 a12 a20 a21 a22> <b0 b1 b2>
                    (every vertex moved, p @ A + b, for a part the base car's carbin draws elsewhere: place())
       fh6_model.py ao-like <.modelbin> <donor .modelbin> <out .modelbin> [least share of a mesh within 2 cm]
                    (TEXCOORD2, the AO map's UVs, the donor's at the nearest place: for a model FH6 draws with
                    no AO map, from its stock sibling: ao_like())
       fh6_model.py donors <game Mount folder> <out .json> <k> <n>
                    (every n-th of the cars' zips from the k-th: their materials with no settings of their own,
                    for donor_save(): donor_scan())

  <base car>   the stock car the pack car is a copy of, e.g. FOR_MustangGT_15
  <part>       the model's path inside a car zip, e.g. scene\\Exterior\\Hood\\hood_a.modelbin: the part it takes
               the place of (its texture references are kept, and its skeleton used)
  converted    ForzaTech Studio's output (Conversion Tool, Forza Horizon 6 to Forza Horizon 2), or - to do
               what it does here (structural(): the same bytes for the GTD's hood)
  FH6          the model as it is in FH6
  --map        a material map (fh6_material, fh2_material, meshes, ...; most meshes first for each FH6
               material); each FH6 material gets the first FH2 material of the shared library it lists
  --material   picks the stand-in for one FH6 material instead, e.g.
               --material _fmnext/detail/grille.materialbin=basematerials/grilleplasticfilled_016.materialbin
               (paths may be given from media/cars/_library/materials/ on, with / or \\); or for one of the
               model's MatIs, by its name: --material @gls_colored=basematerials/gls_red.materialbin; with -
               for the FH2 material, its meshes aren't drawn (LOD flags 0); with base:<name>, it's a copy of
               the base car's MatI of that name, its same part's or else another model's (with that car's
               own textures, such as its interior LOD's: --material @ID1_interiorLOD1=base:interior_LOD1).
               The last given for one wins.
  --tile       for one of the model's MatIs, by its FH6 name: its meshes' TEXCOORD0 scaled by FH6's own UV
               tiling (its MatI's parameters 0x19a7d8f1 and 0x4a3d8375; FH2's materials have none, its models
               have it in their UVs) times the factors given: --tile ID26_grille=1.414,1.414 (the factors fit a
               stand-in whose pattern repeats differently from FH6's)
  --param      for one of the model's MatIs, by its FH6 name, a number parameter its FH2 MatI already has set to
               other values: --param Plastic_ID70=DiffuseColorGroupColorParam:0.007,0.007,0.007,0 (the parameter's
               name as its shader has it; mati_set())
  --interior   for a model in the cabin: a stand-in that is one of FH2's exterior materials (basematerials/X) is
               its interior twin (interiorengine/X, the same name) where the library has one and a stock model
               uses it: stock interiors are made of those (the cabin's lighting; the exterior ones take the sun and
               sky as a body panel does, so carbon fibre came out as bright metal dots)
  --lamp       for one of the model's lamp MatIs, by its FH6 name: a stock car's lamp MatI as its template instead
               of the usual ones (lamp_templates()), with FH6's light set as ever: --lamp
               lights_smooth_CH1=pon_transamgta_87:taillightL_a:LBK_standardCH1_024_red (car, model, MatI name)
  --livery     for FH6's livery stickers (livery_sticker MatIs; their stand-in a stock carpaint_livery MatI, given
               with --material <livery_sticker>=stock:car:model:MatI): the maps the MatI reading an FH6 picture
               reads instead of the copied one's, colour then opacity, as game paths:
               --livery nis_36_silviawta_00_livery_001_basecoloralpha_5vtbp7r.swatchbin=game:\\media\\cars\\...
               _diff_<guid>.swatchbin|game:\\media\\cars\\..._opac_<guid>.swatchbin (fh6_car.py makes the maps)
  --gauge      for FH6's dial faces (gaugeface MatIs; their stand-in an int_gauges MatI, given with --material): the
               maps the MatI reading an FH6 day picture reads instead of the copied one's, day then night, as game
               paths: --gauge maz_rx7_92_gauges_basecoloralpha_hi8whku.swatchbin=game:\\media\\cars\\..._gauges_diff_
               <guid>.swatchbin|game:\\media\\cars\\..._gauges_lite_<guid>.swatchbin (fh6_car.py makes the maps)
  --lens       for one of the model's lens MatIs, by the CRC-32 of its FH6 MatI: its pattern as FH2's own library
               pictures, its tiling and its turn, set on a stand-in that is one of FH2's patterned glasses
               (carry_lens()): --lens 1a2b3c4d=Game:\\Media\\cars\\_library\\textures\\tiling\\swatches\\lgt_ridges_001_
               nrml_<guid>.swatchbin|Game:\\...\\lgt_ridges_001_opac_<guid>.swatchbin|20,1|0|-; the tiling is - to
               leave the stand-in's, and the last is a reflector's colour (0.305,0.003,0.001) or -. A reflector
               whose stand-in is FH2's own reflector metal takes the normal picture, the tiling and the colour
               (its opacity picture is -, and it has no turn). Or --lens
               1a2b3c4d=flat for a lens with no pattern, which is plain clear glass (fh6_car.lens_options() gives them)
  --keep-place keeps the part where it is on the FH6 car (relative to the car) rather than where it is
               relative to its bone: each mesh is moved by the difference between its bone on the two cars.
               For a part on a different car's body, where the bones aren't in the same place. (A mesh on a bone
               the base car hasn't got goes on the nearest bone above it that it has, moved to stay put.)
  --fixed      every mesh goes on the base car's root bone, staying where it is on the FH6 car (with --keep-place):
               for a model whose bones the base car's skeleton would move some other way. A suspension's arms on
               a base car that draws none: the McLaren F1 has a boneStrutUpperRF too, its door's gas strut.
  --lods       changes meshes' LOD flags (u16: bit 0 the showroom LOD, bits 1-6 LOD0-5), e.g. 0x2=0x3 to draw
               the LOD0 meshes in the showroom too when the model has no showroom meshes of its own
  --ao-at      every mesh reads the AO map at one place (TEXCOORD2's transform made a constant): for a part
               whose AO map is shared with parts that stay the base car's, pick a white place in it
  --ao-shift   n added to u in every mesh's TEXCOORD2 transform: whole turns of the map, which mark the model's
               meshes as reading another map's layout (fh6_car.py's ao_atlas() points them at their share)
  hide         the base car's part, never drawn (every mesh's LOD flags 0): for a part the new car hasn't got
  merge        converted models (on the same base car and part) as one: for a part the FH6 car keeps in more
               files than the base car (see merge())

ForzaTech Studio 0.9.2 converts the bundle, Modl and Mesh blobs and the vertex layouts, and leaves the rest as
FH6 had it (and it left some models unconverted). structural() does the same:
- Mesh 1.12 -> 1.7: FH6's four int16 at 0 become one (the material); 10 bytes as they are; a u32 at 18 becomes
  a u8; 36 bytes as they are; a u32 count and that many u32s FH2 hasn't got are dropped; then the mesh's vertex
  layout Id and its reference count; each reference (Id, slot, stride, offset) loses a fifth u32; then the
  damage buffer's Id and 12 bytes, the five UV transforms, and FH6's last 32 bytes are dropped.
- Modl 1.4 -> 1.1: its first 14 bytes (u16 mesh count, u16 buffer count, u16 vertex layout count, u16 MatI count, ...; the
  counts are set again at the end, as the game goes by them).
- A vertex layout with an attribute slot becomes FH2's POSITION, NORMAL, TEXCOORD0-3, TANGENT0-1 (flags: bits 0-4
  the TEXCOORDs, 5-9 the TANGENTs, 10 COLOR0); a mesh's FH6 stream is rebuilt in its own layout, and
  TEXCOORDs or TANGENTs it lacks are 0 or another of its tangents.
This does the rest:

- Materials: FH6's (_fmnext\\...) aren't in FH2. Each MatI blob's data is replaced by an FH2 model's MatI for the
  stand-in material, taken from the base car or another stock car; the blob's Name and Id stay. The map's
  library materials whose own textures are placeholders (defaultch*, which FH2's cars override in their
  MatI; a stand-in has no overrides) are passed over: they show as green "CH" letters. Materials whose
  colour FH2's cars set in their MatI (metalpainted_001's is a mid grey) want an override with --material.
- Car paint: the carbin lists each model's MatIs (names, in order) with their paint zones, non-zero for car
  paint (1 the body, 4 the hood, 16 the wing on the 2015 Mustang GT), and the game goes by the place in the
  list. A car paint MatI where the base part's list says 0 comes out unpainted, the paint's grey, and the
  model's other car paint with it. So the model gets one car paint MatI, at the place the base part has its
  own, with its name.
- Mesh material: the conversion sets every mesh's to -1. It's taken from the FH6 model (Mesh 1.9 to 1.12 keep
  four int16 and the second is the material). A mesh's material is the MatI blob whose 'Id ' metadata
  has that number, not the blob's place in the bundle.
- Positions: FH6 keeps them as R16G16B16A16_SNORM, each mesh with its own scale: Mesh 1.8 and later end with
  PositionScale and PositionTranslate (two Vector4s), position = value / 32767 * scale + translate. For an older
  mesh, the box of the meshes on its bone stands in (position = centre + value * half size). The w is the
  normal's x (below). FH2's Mesh 1.7 has no scale, so they're written out as
  R32G32B32_FLOAT, the vertex layouts say so (format 6, packed format 3, as FH2's do), and the meshes'
  references to the stream get its new stride (offsets scale with it).
- Normals and tangents: FH6 keeps the normal's y and z as NORMAL (R16G16_SNORM) and its x as POSITION's w, and
  three tangents as R10G10B10A2_UNORM (x, y, z as unorm * 2 - 1; bit 31 the handedness). The conversion copies
  the normal's two values as x and y, which isn't a normal. The FH2 streams are rebuilt from the FH6 ones in
  the converted layout (NORMAL half4 with w 0, TEXCOORD0-3 as they are, TANGENT0-1 half4 with w +-1): the
  normal is (POSITION.w, y, z) made unit; for a vertex no mesh draws, x = +-sqrt(1 - y^2 - z^2) with the sign of
  its triangles, or the one that leaves it most nearly at right angles to the tangents. The tangents are made
  unit and at right angles to it. TEXCOORD4, TANGENT2 and COLOR0 have no place in FH2's layout.
- Vertex buffer Ids: FH2 gives the position stream Id -1 and the others 0, 1, ...; they're renumbered, and the
  meshes' references with them.
- VerB headers: element count and first format of the stream's slot, from the vertex layout, as FH2's have
  (the conversion leaves FH6's).
- Skeleton: the base car's. Bone numbers differ between the two cars' skeletons, so each mesh's bone is
  renumbered by name. Positions are relative to the bone: the part sits on the base car's bone.
- Versions FH2 has: Skel 0.0 (the base car's), VerB 1.0, MBuf 1.0.
- Modl: BBox is relative to the car in FH2 (the meshes' boxes moved by their bones); TRef (texture
  references) is copied from the base car's same part, when it has one.

Skinned meshes (the GTD's exhaust, on tip bones FH2's skeleton hasn't got) are drawn whole in their rest pose on
their own bone: the skinning count and Skin Id go, and so do the Skin buffers.

Lamps: an FH6 lamp material (_fmnext/lamp/) becomes a copy of an FH2 lamp MatI (lbk_custom_001, or a coloured
one when FH6's has a colour) with the light FH6's has, in FH2's code (LIGHT_CODES). Every other lamp-capable
stand-in that is lit as the library has it (lamp glass, projector lenses, chrome ridges: on the brake light)
becomes a copy of one of FH2's that sets a light, set to none (a projector lens to the headlights). All of them
get the second light code none and dual brightness off (see the notes at LIGHT2). An FH6 lens tinted red or amber (its glass MatI's tint) gets FH2's red or amber glass: the map's glass
stand-ins are clear.

Not handled (it stops and says so): meshes on more than one bone stream layout it doesn't know. The MBuf
(damage morph) data is left as FH6 has it.

Format notes (ForzaTech 'Grub' bundle 1.0, as FH2 has it):
- header: 'burG', u8 1, u8 0, u16 blob count, u32 header size, u32 total size; blob entries from 0x10.
- blob entry (24 bytes): tag (reversed), u8 major, u8 minor, u16 metadata count, u32 metadata offset,
  u32 data offset, u32 size, u32 unpacked size.
- metadata, after the entries, each blob's in turn: entries (tag, u16 size << 4 | version, u16 offset from
  the entry), then their values. The header (entries and metadata) is padded to 4; each blob's data starts
  at a multiple of 4.
- Mesh 1.7: i16 material, i16 bone, ..., u8 skinning element count at 11, ..., i32 base vertex at 29, ...,
  u32 vertex buffer reference count at 53, then (i32 Id, u32 slot, u32 stride, u32 byte offset) each.
- VerB / MBuf data: u32 count, u32 byte size, u16 stride, u16 element count, u32 format, then the data.
- VLay data: u16 name count, names (u32 length, text), u16 element count, elements (u16 name, u16 semantic
  index, u32 slot, u32 DXGI format, i32 offset, u32 class), a packed format (u32) per element, u32 flags.
- Skel data: u16 bone count, bones (u32 name length, name, i16 parent, u16, i16, 4x4 floats with the
  translation in the last row); FH6's (Skel 1.0) adds a u32 at the end.
"""
import base64
import csv
import hashlib
import json
import os
import re
import struct
import sys
import tempfile
import zipfile
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carbin  # noqa: E402

LIB ='game:/media/cars/_library/materials/'
FORMAT_SIZE = {2: 16, 6: 12, 10: 8, 13: 8, 24: 4, 28: 4, 31: 4, 35: 4, 37: 4, 41: 4, 49: 2}
POSITION_FLOAT3, PACKED_FLOAT3, POSITION_SNORM16X4, PACKED_SNORM16X4 = 6, 3, 13, 0x31


def align4(n):
    return (n + 3) & ~3


# ---- bundles


def read_bundle(b):
    if b[:4] != b'burG':
        raise ValueError('not a model bundle')
    major, minor = b[4], b[5]
    if (major, minor) == (1, 0):
        count, pos = struct.unpack_from('<H', b, 6)[0], 16
    else:
        count, pos = struct.unpack_from('<I', b, 16)[0], 20
    blobs = []
    for i in range(count):
        tag, vmaj, vmin, mcount, moff, doff, size, usize = struct.unpack_from('<4sBBHIIII', b, pos + i * 24)
        if usize != size:
            raise ValueError(f'blob {i}: compressed blobs aren\'t handled')
        meta = []
        for j in range(mcount):
            e = moff + j * 8
            mtag, flags, off = struct.unpack_from('<4sHH', b, e)
            meta.append([mtag, flags & 15, b[e + off:e + off + (flags >> 4)]])
        blobs.append({'tag': tag[::-1].decode('latin-1'), 'raw_tag': tag, 'ver': (vmaj, vmin), 'meta': meta,
                      'data': b[doff:doff + size]})
    return (major, minor), blobs


def write_bundle(blobs):
    """A bundle 1.0 laid out as FH2's are."""
    pos = 16 + 24 * len(blobs)
    metas, moffs = bytearray(), []
    for bl in blobs:
        moffs.append(pos)
        n = len(bl['meta'])
        entries, values = bytearray(), bytearray()
        for k, (mtag, mver, value) in enumerate(bl['meta']):
            entries += struct.pack('<4sHH', mtag, len(value) << 4 | mver, 8 * n + len(values) - 8 * k)
            values += value
        metas += entries + values
        pos += len(entries) + len(values)
    header_size = align4(pos)
    data, doffs = bytearray(), []
    for bl in blobs:
        data += b'\0' * (align4(header_size + len(data)) - header_size - len(data))
        doffs.append(header_size + len(data))
        data += bl['data']
    total = align4(header_size + len(data))
    out = bytearray(struct.pack('<4sBBHII', b'burG', 1, 0, len(blobs), header_size, total))
    for bl, moff, doff in zip(blobs, moffs, doffs):
        out += struct.pack('<4sBBHIIII', bl['raw_tag'], bl['ver'][0], bl['ver'][1], len(bl['meta']), moff, doff,
                           len(bl['data']), len(bl['data']))
    out += metas
    out += b'\0' * (header_size - len(out))
    out += data
    out += b'\0' * (total - len(out))
    return bytes(out)


def meta(bl, tag):
    t = tag.encode('latin-1')[::-1]
    return next((m[2] for m in bl['meta'] if m[0] == t), None)


def set_meta(bl, tag, value, version=0):
    t = tag.encode('latin-1')[::-1]
    for m in bl['meta']:
        if m[0] == t:
            m[2] = value
            return
    bl['meta'].append([t, version, value])


def blob_id(bl):
    v = meta(bl, 'Id  ')
    return struct.unpack('<i', v)[0] if v is not None else None


def set_blob_id(bl, n):
    set_meta(bl, 'Id  ', struct.pack('<i', n))


def material_path(bl):
    """A MatI blob's material path, lower case with /."""
    d = bl['data']
    i = d.lower().find(b'game:\\')
    if i < 0:
        return None
    j = d.lower().find(b'.materialbin', i)
    return d[i:j + 12].decode('latin-1').lower().replace('\\', '/') if j > 0 else None


CAR_LOCAL = re.compile(r'game:/media/cars/(?!_library/)[^/]+/materials/(.+)')
# Forza Motorsport's older names for its paints: the library folder _fmnext/carpaint, which FH6's library hasn't got
# (Motorsport's has both). 34 of its cars have models on it, tow hooks and whole panels and sticker models. Their
# MatIs are filled as those on _fmnext/carpaint_default are (mostly empty: the car's paint zones colour them; a
# sticker's picture), so they go by the newer names, which the map, the paint zones and the stickers know.
# carpaint_livery is the paint with a livery picture in it, as carpaint_default/carpaint is when it has one.
OLDER6 = {'_fmnext/carpaint/carpaint.materialbin': '_fmnext/carpaint_default/carpaint.materialbin',
          '_fmnext/carpaint/carpaint_secondary.materialbin': '_fmnext/carpaint_default/carpaint_secondary.materialbin',
          '_fmnext/carpaint/carpaint_livery.materialbin': '_fmnext/carpaint_default/carpaint.materialbin',
          '_fmnext/carpaint/livery_sticker.materialbin': '_fmnext/carpaint_default/livery_sticker.materialbin',
          '_fmnext/carpaint/livery_transmissive.materialbin': '_fmnext/carpaint_default/livery_transmissive.materialbin'}


def fh6_material_path(bl):
    """An FH6 MatI's material path as the conversion goes by it: material_path(), but one in a car's own folder
    (game:/media/cars/<car>/materials/<folders>/<name>) as the library's _fmnext/<folders>/<name>. A mod car's models
    name such: the E38 in the M5's place has its tail lamps on game:/media/cars/nis_skylinegtrvspecii_00/materials/
    lamp/emitter_ch1.materialbin, a file no FH6 zip has, where the library's is _fmnext/lamp/emitter_ch1.materialbin.
    The map, the lamp and the glass treatment all go by the library's path; one the map hasn't got gets its folder's
    stand-in (fh6_car.fallback_options()). An FH2 MatI's path is material_path()'s: its cars' own materials are real.
    One of Forza Motorsport's older paint names (OLDER6) is the newer name."""
    p = material_path(bl)
    m = CAR_LOCAL.fullmatch(p or '')
    if m:
        rel = m.group(1)
        p = LIB + (rel if rel.startswith('_fmnext/') else '_fmnext/' + rel)
    if p and p.startswith(LIB) and p[len(LIB):] in OLDER6:
        p = LIB + OLDER6[p[len(LIB):]]
    return p


def mtpr_empty(bl):
    try:
        _, inner = read_bundle(bl['data'])
    except ValueError:
        return False
    return all(x['data'] == b'\0' * len(x['data']) for x in inner if x['tag'] == 'MTPR')


# ---- skeletons, vertex layouts


def read_skel(d):
    n = struct.unpack_from('<H', d, 0)[0]
    p, bones = 2, []
    for _ in range(n):
        ln = struct.unpack_from('<I', d, p)[0]
        name = d[p + 4:p + 4 + ln].decode('latin-1')
        p += 4 + ln
        parent = struct.unpack_from('<h', d, p)[0]
        p += 6
        bones.append((name, parent, np.array(struct.unpack_from('<16f', d, p), dtype=np.float64).reshape(4, 4)))
        p += 64
    return bones


def bone_globals(bones):
    out = []
    for name, parent, m in bones:
        out.append(m @ out[parent] if parent >= 0 else m)
    return out


def wiper_role(name):
    """A wiper bone's (side, part): side 'L', 'R', 'C' (a middle or only wiper: FH2's boneWiperM, FH6's boneWiperC)
    or 'rear'; part 'pivot', 'arm' or 'blade'. None for a bone of no wiper, a root_ bone that holds them (it doesn't
    move) or a locator. FH2's 354 cars spell them 60 ways (boneWiperL_blade, boneWiperBladeL, bone_wiperBladeL,
    boneWiperLblade ...)."""
    low = name.lower()
    if 'wiper' not in low or low.startswith('root') or 'locator' in low or 'lods' in low:
        return None
    part = 'blade' if 'blade' in low else 'arm' if 'arm' in low else 'pivot'
    if 'rear' in low:
        return 'rear', part
    side = {'L': 'L', 'R': 'R', 'C': 'C', 'M': 'C', 'B': 'rear', '': 'C'}.get(
        re.sub(r'(?i)bone|wipers?|blade|arm|inner|outer|base|[_\d]', '', name))
    return (side, part) if side else None


WIPER_REACH = 0.6  # m: a wiper pivot of the base car's farther than this from FH6's isn't its (the RX-7's are 62 cm off)
WIPER_ARM_REACH = 0.15  # m: an FH6 wiper arm on root this near a wiper pivot is that wiper's (a parallel arm's pivot)


def wiper_pairs(bones6, bones2):
    """{FH6 bone, lower case: the base car's bone} for FH6's wiper bones the base car's skeleton hasn't got by name,
    by what they do. Bones are matched by exact name; FH6 names a car's one middle wiper boneWiperC and FH2
    boneWiperM, or the base car has two where FH6 has one, so FH6's wiper fell back to root: drawn where FH6 has it,
    it never moved (the Panda's on the Metro 6R4 and the Escort Cosworth; 125 of the 523 cars built had a middle
    wiper on root, ~60 a left or right one). Each FH6 wiper pivot takes a free one of the base car's of the same end
    (front or rear) within WIPER_REACH, the same side first, then the nearest: one FH6 wiper to one of the base car's,
    since two on one pivot would swing one about the other's; car_bones moves the base bone to FH6's pivot as it
    does a bone of the same name. An arm or blade takes the base car's arm or blade under its pivot's pair, if it has
    one; else it hangs from that pivot (the walk up its parents finds it). Bones are (name, parent, matrix, ...), as
    read_skel() and car_bones.modelbin_bones() give them; the result is the same from either."""
    g6 = [None] * len(bones6)
    for i, (_, parent, m, *_) in enumerate(bones6):
        g6[i] = m @ g6[parent] if parent >= 0 else m
    g2 = [None] * len(bones2)
    for i, (_, parent, m, *_) in enumerate(bones2):
        g2[i] = m @ g2[parent] if parent >= 0 else m
    have2 = {b[0].lower(): i for i, b in enumerate(bones2)}
    have6 = {b[0].lower() for b in bones6}
    out = {}

    def pivot_of(bones, i):  # the wiper pivot a bone hangs from (itself for a pivot), or None
        while i >= 0:
            r = wiper_role(bones[i][0])
            if r and r[1] == 'pivot':
                return i
            i = bones[i][1]
        return None
    free = [i for i, b in enumerate(bones2) if b[0].lower() not in have6 and (wiper_role(b[0]) or ('', ''))[1] == 'pivot']
    want = [i for i, b in enumerate(bones6) if b[0].lower() not in have2 and (wiper_role(b[0]) or ('', ''))[1] == 'pivot']
    cands = []
    for i in want:
        s6 = wiper_role(bones6[i][0])[0]
        for j in free:
            s2 = wiper_role(bones2[j][0])[0]
            if (s6 == 'rear') != (s2 == 'rear'):
                continue
            d = float(np.linalg.norm(g6[i][3, :3] - g2[j][3, :3]))
            if d <= WIPER_REACH:
                cands.append((s6 != s2, round(d, 4), bones6[i][0].lower(), bones2[j][0].lower(), i, j))
    pivots, used = {}, set()
    for _, _, _, _, i, j in sorted(cands):
        if i not in pivots and j not in used:
            pivots[i] = j
            used.add(j)
    for i, j in pivots.items():
        out[bones6[i][0].lower()] = bones2[j][0]
    near = WIPER_ARM_REACH  # an arm with no wiper pivot above it: its wiper's second pivot (a parallel arm's)
    for i, b in enumerate(bones6):
        r = wiper_role(b[0])
        if not r or r[1] == 'pivot' or b[0].lower() in have2:
            continue
        p6 = pivot_of(bones6, i)
        if p6 is None:
            # the T.50's boneWiperArmL hangs from root 4 cm from its boneWiperL: it goes on the base bone its
            # nearest pivot of the same end does, and turns with it (about a point that close to its own)
            at = []
            for k, c in enumerate(bones6):
                rk = wiper_role(c[0])
                if not rk or rk[1] != 'pivot' or (rk[0] == 'rear') != (r[0] == 'rear'):
                    continue
                d = float(np.linalg.norm(g6[k][3, :3] - g6[i][3, :3]))
                if d <= near:
                    at.append((d, k))
            if at:
                k = min(at)[1]
                to = bones2[have2[bones6[k][0].lower()]][0] if bones6[k][0].lower() in have2 else \
                    (bones2[pivots[k]][0] if k in pivots else None)
                if to:
                    out[b[0].lower()] = to
            continue
        j = pivots.get(p6)
        if j is None:
            continue
        twin = [k for k, c in enumerate(bones2) if c[0].lower() not in have6 and (wiper_role(c[0]) or ('', ''))[1] == r[1]
                and pivot_of(bones2, k) == j and bones2[k][0] not in out.values()]
        if twin:
            out[b[0].lower()] = bones2[twin[0]][0]
    return out


def read_vlay(d):
    p = 0
    nn = struct.unpack_from('<H', d, p)[0]
    p += 2
    names = []
    for _ in range(nn):
        ln = struct.unpack_from('<I', d, p)[0]
        names.append(d[p + 4:p + 4 + ln].decode('latin-1'))
        p += 4 + ln
    ne = struct.unpack_from('<H', d, p)[0]
    p += 2
    head = p
    elems = [list(struct.unpack_from('<HHIIiI', d, p + 20 * k)) for k in range(ne)]
    p += 20 * ne
    packed = list(struct.unpack_from(f'<{ne}I', d, p))
    p += 4 * ne
    flags = struct.unpack_from('<I', d, p)[0]
    if p + 4 != len(d):
        sys.exit(f'vertex layout: {len(d) - p - 4} bytes not understood')
    return {'names': names, 'elems': elems, 'packed': packed, 'flags': flags, 'prefix': d[:head]}


def write_vlay(v):
    return (v['prefix'] + b''.join(struct.pack('<HHIIiI', *e) for e in v['elems'])
            + struct.pack(f'<{len(v["packed"])}I', *v['packed']) + struct.pack('<I', v['flags']))


# ---- materials


def norm_material(p):
    p = p.strip().lower().replace('\\', '/')
    if not p.startswith('game:'):
        p = LIB + p.lstrip('/')
    return p


_LIBRARY = {}
TEX_PARAM = re.compile(rb'\x06([\x10-\xff])(game:\\[ -~]+?\.swatchbin)', re.I)


def template_material(mount, path):
    """Whether a library material's own textures are placeholders (defaultch*), which FH2's cars override in
    their MatI (MTPR): with no overrides, as a stand-in has, they show (as green "CH" letters)."""
    for m in TEX_PARAM.finditer(library_mtpr(mount, path) or b''):
        if m.group(1)[0] == len(m.group(2)) and b'\\defaultch' in m.group(2).lower():
            return True
    return False


def library_material(mount, path):
    """A library material's file (a bundle: MATL, its shader's path among it, and MTPR), or None."""
    if mount not in _LIBRARY:
        z = zipfile.ZipFile(os.path.join(mount, 'media', 'cars', '_library', 'Materials.zip'))
        _LIBRARY[mount] = (z, {n.lower().replace('\\', '/'): n for n in z.namelist()})
    z, names = _LIBRARY[mount]
    rel = path.lower().replace('\\', '/').split('/_library/materials/')[-1]
    return z.read(names[rel]) if rel in names else None


GENERAL = 'game:/media/_library/materials/'  # the game's general library (the world's), which a car's MatI can name too


def general_material(mount, path):
    """A material's file in the game's general library (media/_library/Materials.zip), or None."""
    key = (mount, 'general')
    if key not in _LIBRARY:
        try:
            z = zipfile.ZipFile(os.path.join(mount, 'media', '_library', 'Materials.zip'))
            _LIBRARY[key] = (z, {n.lower().replace('\\', '/'): n for n in z.namelist()})
        except (OSError, zipfile.BadZipFile):
            _LIBRARY[key] = (None, {})
    z, names = _LIBRARY[key]
    rel = path.lower().replace('\\', '/')
    rel = rel[len(GENERAL):] if rel.startswith(GENERAL) else None
    return z.read(names[rel]) if rel in names else None


def library_mtpr(mount, path):
    """A library material's own parameters (its MTPR data: the same records as a MatI's), or None."""
    data = library_material(mount, path)
    return next((b['data'] for b in read_bundle(data)[1] if b['tag'] == 'MTPR'), None) if data else None


def library_kind(mount, path, name):
    """The type of a library material's parameter (its MTPR record's), by name, or None."""
    mt = library_mtpr(mount, path)
    if not mt:
        return None
    k = mt.find(b'\x02\x00' + struct.pack('<I', zlib.crc32(name.encode()) & 0xffffffff))
    return mt[k + 6] if k >= 0 else None


def stock_mati(mount, spec):
    """A stock car's MatI, `spec` being car:model:MatI name: (blob data, where), or exits."""
    car, model, name = spec.split(':', 2)
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', car + '.zip')) as z:
        for n in z.namelist():
            if n.replace('\\', '/').split('/')[-1].lower() != model.lower() + '.modelbin':
                continue
            for b in read_bundle(z.read(n))[1]:
                if b['tag'] == 'MatI' and meta(b, 'Name').decode('latin-1').strip('\0') == name:
                    return b, f'{car}:{n}'
    sys.exit(f'stock:{spec}: no such MatI')


def glass_shader(mount, path):
    """Whether a library material is drawn by FH2's car glass shaders (car_windsheild, car_window_interior,
    car_windsheild_interior): they read TEXCOORD4 and TANGENT4 (glass_uv())."""
    data = library_material(mount, path or '') or b''
    return b'\\car_windsheild' in data.lower() or b'\\car_window' in data.lower()


def stand_ins(map_csv, overrides, mount):
    choice = {}
    with open(map_csv, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            fh6, fh2 = row['fh6_material'].lower(), row['fh2_material'].lower()
            if fh6 not in choice and fh2.startswith(LIB) and not template_material(mount, fh2):
                choice[fh6] = fh2
    for o in overrides:
        a, _, b = o.partition('=')
        b = b.strip()
        choice[norm_material(a)] = b if b.startswith(('base:', 'stock:', 'file:')) else norm_material(b)
    return choice


def calm_stand_in(map_csv, mount, fh6):
    """The map's best stand-in for an FH6 material that doesn't glow as it is (its emissive switch off), or None:
    FH6's plain glass is most often a lamp lens, so the map's first pick for it is gls_lightbulb, which lights white
    (with the brakes; the RX-7's and Silvia's gauge glass covered their dials with it). The stock cars' gauge glass is
    gls_clear, its second."""
    with open(map_csv, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['fh6_material'].lower() != fh6:
                continue
            fh2 = row['fh2_material'].lower()
            if (fh2.startswith(LIB) and not template_material(mount, fh2)
                    and light_defaults(mount, fh2).get(EMISSIVE2) != 1 and library_material(mount, fh2) is not None):
                return fh2
    return None


# Lamps. FH2 lights a lamp MatI by its int parameter 0x493073a0, the light controller it follows: the game's
# Offset_ list (DefaultLightControllers.xml) numbered with a gap of 9 after the first two: 0 brake, 1 reverse,
# 13 headlight, 15 daytime running, 17 high beam (and headlight), 18 fog, 20 and 21 right and left turn, 32
# taillight, 37 separate high beam, 46 sidelight, 47 number plate, 69 tail and brake, 70 none.
# The lamp shaders: lit = the base colour times that controller's value, but with dual brightness
# (DualBrightSwitchBool, 0x08fd49db) the second code's (0x90c4aa7f) instead, plus a little of the first's; all
# times 0x6f45c5f1 when EmissiveOnOffBool (0x0bf3318b) is on. A MatI that doesn't set them has the material's own
# (its MTPR, light_defaults()): most lamp-capable ones (lamp glass, lbk_custom_001, chrome ridges) are lit with
# code 0, the brake light; lbk_standardch1_010 has dual brightness on and second code 0, the brakes again. So
# each lamp here, and each stand-in whose material is lit as it is (glows()), is a copy of an FH2 MatI that sets
# them: its code, the second to none, dual brightness off.
# FH6's lamp MatIs have theirs as 0x10b89985 (none: 0), mostly the same codes: over every lamp MatI the cars in
# both games share, FH6's 17 is FH2's 37, its 71 FH2's 17, its turn signals 70 and 72 FH2's 21 or 20 by side
# (turn_sides(): by where each mesh is on the car, 22 in the middle).
# FH6's lamp colour (0x1d6aa640, float4; none or black: white) goes in FH2's CH1 lamp colour (0xc308c931).
LIGHT2, LIGHT6, SECOND2, BRIGHT2 = 0x493073a0, 0x10b89985, 0x90c4aa7f, 0x6f45c5f1
DUAL2, EMISSIVE2 = 0x08fd49db, 0x0bf3318b
COLOUR2, COLOUR6 = 0xc308c931, 0x1d6aa640
NO_LIGHT = 70
# what a lamp-capable stand-in that isn't one of the lamp's emitters gets: none, but a projector lens lights with
# the headlights as the 2015 car's
LIT_CODE = {'lbk_litprojector': 17, 'gls_projector': 17}
LIGHT_CODES = {0: 0, 1: 1, 13: 13, 15: 15, 17: 37, 18: 18, 32: 32, 39: 15, 47: 32, 48: 18, 69: 69, 71: 17}
TINT6 = 0x1925d9bf  # an FH6 glass MatI's tint (float4)
TURN_AMBER = (0.62396, 0.17789, 0.0, 1.0)  # FH2's lit lenses' amber, FH6's turn signals' when they set one
# FH6 never shows its turn signals, and sets black on turn signal lamps it keeps dark: reflector chrome, screws, trim,
# ones named off, null or unlit, and others beside a turn lamp of their model that isn't black (the T.50's chrome
# rings). Of 354 black turn lamps over FH6's 705 cars, 254 so; the other 100 (the SVJ's markers, BMW's
# lights_smooth_CH1_Turn) are its turn lamps, amber as one that sets no colour (convert()'s lamp_code(), 2026-12-11)
DARK_TURN = re.compile(r'(?:^|[^a-z])(?:chrome|screw|metal|rubber|trim|plastic|paint|null|off|unlit)', re.I)
# a lamp's part or MatI by its name (headlightL_a, bumperFSideMarkers_a, wingMirrorSideMakerL_a, taillightLBulbs_a, a
# merged part's MatI ...|fendersSideMarkers_a), or a MatI named for FH2's lamp materials (lbk_..., chrome_ridges...)
LAMP_PART = re.compile(r'light|lamp|marker|maker|bulb|indicat|turn|chmsl|reflector|drl|beam|^lbk|^chrome_ridge', re.I)


def _black6(mati):
    """Whether an FH6 (or Forza Motorsport) MatI sets its emitter colour black."""
    c = _fh6_float4(mati, COLOUR6)
    return c is not None and max(c[:3]) < 0.05
# FH6's lamp glass that glows by its light (a glass MatI's EmissiveOnOff: 1 on the T.50's tail lamp rings and bulbs,
# 0 on its turn signal inserts); FH2's own lit lens (lit_lens_mati()): clear, lit by a light code in a colour of
# its own, a stock MatI of it on an outside lamp (the Viper's headlamp glass) to copy
GLOW6 = 0xcfacf156
LIT_LENS = LIB + 'basematerials/gls_customlitch1_001.materialbin'
LIT_LENS_GLOW, LIT_LENS_MAP = 0x9bced46e, 0x35c82561  # IlluminationColorColorParam, its light map
LIT_LENS_GLOWS = {'red': (0.57758, 0.00152, 0.0, 1.0), 'amber': TURN_AMBER}  # FH2's lit lenses' own
# its light map and colour as FH2's own lit lenses of it have them: the white light map of the library's masks (16 of
# its stock MatIs set a white one, all this; none the damage folder's whitemask, which lit the T.50's rings not at all
# and its headlamp covers red, 2026-12-11), and the glow's colour from IlluminationColor, not the map (every stock one
# sets UseMapColorSwichBool 0; the material's own is 1)
LIT_LENS_WHITE = 'whitelightmap_mask_40133536-fab0-4162-91dd-7f858941ddd4.swatchbin'
LIT_LENS_MAPCOLOUR = 0xff67ee82  # UseMapColorSwichBool
# RGBMapSwitchBool: a lamp material reading its light map's three colours apart. FH2's own one-channel (BC4) maps
# are read with it off: 310 of 311 stock MatIs of lbk_ch1normal_ch1illumination, and every one with the white map
RGB_MAP = 0x07acb91f
_LAMP_TEMPLATE, _LIT = {}, {}
# FH5 (docs/forza-horizon-5.md): its glass is its library's exterior_glass/ and interior_glass/ folders, where FH6's
# is _fmnext/glass/; its number plates' materials are the plates/ folder (FH6's _fmnext/plates/), the plate lamp's
# glass among them. Its MatIs' records are FH6's with the tag 03 01 for 03 04, and the glass tint is the same
# parameter (GlassColorColorParam).
GLASS5 = (LIB + 'exterior_glass/', LIB + 'interior_glass/')
PLATE_MATERIAL = re.compile(r'/_fmnext/plates/plate(?!_light)|/_library/materials/plates/(?!plate_light)')
# FH5's lamps: the housings (exterior_lights/, on its lighting_ shaders), the lit glass over them (exterior_litglass/),
# and the older lamp materials it keeps. The light one follows is an int its MatI sets: CarLightParameterCarLightParam
# on the lighting_ shaders, LightFunctionCarLightParam (FH2's own name, LIGHT2) on the others. The codes are FH6's
# (LIGHT_CODES: 17 is FH2's 37, 71 its 17, 70 a turn signal of either side), and it has FH2's 20 and 21 as they are
# and 46 where FH2's own cars have 32. 28,373 of FH5's 29,339 lamp MatIs set one; the rest follow their material's
# own (LIGHT5_DEFAULT). Over the lamp MatIs that set one, of the 237
# cars both games have, this gives the light FH2's own MatI of that name follows for 4,798 of 6,287 (scripts
# lamp_codes.py and lamp_rule.py in fh5-probe); the rest are mostly lamps the two games light differently.
LAMP5 = re.compile(r'/_library/materials/(?:exterior_lights/|exterior_litglass/|radiosity/rad_ch1_lightsource|'
                   r'(?:exterior|interior)_donotuse/(?:lbk_|lights?_|gls_light|gls_customlit))')
LIGHT5 = (0x19416cfe, 0x493073a0)
LIGHT_CODES5 = {20: 20, 21: 21, 46: 32}
# the light an FH5 lamp material follows when its MatI sets none: its library file's, else its shader's default. It
# is 0 (the brake lights) for 53 of the 71 lamp materials, and these for the rest (None: it has no light parameter)
LIGHT5_DEFAULT = {
    'exterior_donotuse/lbk_smooth_metal': 13, 'exterior_lights/lights_bump_ch1': 18,
    'exterior_litglass/gls_litch2custch1masktint': 13, 'interior_donotuse/gls_customlitch1_001': 13,
    'interior_donotuse/gls_customlitnormopach1_001': 13, 'interior_donotuse/gls_lightbulb_002': 13,
    'interior_donotuse/lbk_custom_ch3illuminationmap_ch2normal_002': 15, 'interior_donotuse/lbk_projector_001': 13,
    'interior_donotuse/lbk_smoothchrome': 13, 'interior_donotuse/lbk_standardch1_010': 20,
    'exterior_donotuse/lbk_standardch1_018': None, 'exterior_lights/lights_ch1_floatinglightpool': None,
    'exterior_lights/lights_flashinglights': None, 'exterior_lights/rain_light': None,
    'exterior_lights/rain_light_nofade': None, 'exterior_litglass/glm_2ch2_ch1lerpmask': None,
    'exterior_litglass/gls_rainlight': None, 'exterior_litglass/gls_rainlight_nofade': None}
# a part of one side by its name, as it is written: glassLTL_a (a lamp's glass), wingMirrorL_a, fendersSideMarkerLBulbs_a,
# doorLFCustom_a (bumperR is the rear bumper, sideMarkerLights no side: hence the capitals)
SIDE5 = re.compile(r'(?:[Mm]irror|[Ss]ide[Mm]arkers?)([LR])(?![a-z])|glass([LR])(?:HL|TL|FL)|door([LR])[FR]')


def lamp_side(part, name):
    """'l' or 'r' for a lamp MatI by its part's name (headlightL_a, light_code()'s rule; else SIDE5), else by its own
    (..._L, ..._Left, Head+L), else None."""
    leaf = part.replace('\\', '/').split('/')[-1]
    m = re.search(r'(?:head|tail|fog)light([lr])', leaf.lower()) or SIDE5.search(leaf)
    if not m:
        m = re.search(r'(?:^|[_+ ])(l|r|left|right)(?:$|[_+ |])', name.lower())
    return next(g for g in m.groups() if g)[0].lower() if m else None


def light_code5(fh5_mati, part, name, path=None):
    """(FH5's light code, FH2's) for an FH5 lamp MatI: the light it sets (its 03 01 record), else its material's
    own (`path`, LIGHT5_DEFAULT); None where there is neither. light_code()'s rule for FH6's codes, a turn signal by
    lamp_side(), 22 (both: turn_sides() gives each mesh its side) for one whose side can't be told."""
    for h in LIGHT5:
        k = fh5_mati.find(b'\x03\x01' + struct.pack('<I', h))
        if k >= 0:
            code5 = struct.unpack_from('<i', fh5_mati, _fh6_at(fh5_mati, k))[0]
            break
    else:
        rel = (path or '').lower().replace('\\', '/').split('/_library/materials/')[-1]
        code5 = LIGHT5_DEFAULT.get(rel[:-12] if rel.endswith('.materialbin') else rel, 0) if path else None
        if code5 is None:
            return None
    if code5 in (70, 72):
        side = lamp_side(part, name)
        return code5, {'l': 21, 'r': 20}.get(side, 22)
    return code5, LIGHT_CODES5.get(code5, LIGHT_CODES.get(code5, 32))


def glass_material(p):
    """Whether a source material (its path as the conversion goes by it) is glass: FH6's, or FH5's."""
    return '/_fmnext/glass/' in p or p.startswith(GLASS5)


def glass_tint(fh6_mati):
    """The tint a glass MatI sets (four floats), or None: FH6's record, Forza Motorsport's, or FH5's."""
    k = _fh6_find(fh6_mati, TINT6)
    if k < 0:
        k = fh6_mati.find(b'\x03\x01' + struct.pack('<I', TINT6))
    return struct.unpack_from('<4f', fh6_mati, _fh6_at(fh6_mati, k)) if k >= 0 else None


def _fh6_find(fh6_mati, h):
    """Where a MatI's record of the parameter with hash h starts, or -1: FH6's record (03 04) or Forza Motorsport's
    (03 00; the same parameter names, so the same hashes: all 41 its GT3 RS sets are ones FH6's shaders name)."""
    k = fh6_mati.find(b'\x03\x04' + struct.pack('<I', h))
    return k if k >= 0 else fh6_mati.find(b'\x03\x00' + struct.pack('<I', h))


def _fh6_at(fh6_mati, k):
    """Where the value of the FH6 MTPR record at k starts: a record is 03 04, the u32 hash, a u8 flag, a second u32
    only when the flag is 1, the u8 type, a 16-byte GUID, then the value (+28 with the flag, +24 without: 252 of
    131,097 records in 69 cars have none, 46 of them a BaseColor_TintColorParam). Forza Motorsport's record (03 00)
    has no flag and no second u32: the hash, the type, the GUID, the value (+23; all 9,113 records of three of its
    cars read so)."""
    if fh6_mati[k + 1] == 0:
        return k + 23
    return k + (28 if fh6_mati[k + 6] == 1 else 24)


def _fh6_float4(fh6_mati, h):
    k = _fh6_find(fh6_mati, h)
    return struct.unpack_from('<4f', fh6_mati, _fh6_at(fh6_mati, k)) if k >= 0 else None


# Forza Motorsport numbers two lights otherwise than FH6 (its 03 00 MatI records): its 71 is the turn signal (45
# turn-named MatIs and 21 amber ones of 26 cars set it; FH6's 71 is the high beam), its 70 a headlamp part
# (gls_lightbulb_custom_headhigh, lbk_headlight). Read as FH6's, the M3 GTR's turn glass was a high beam.
FM_LIGHT_AS_FH6 = {71: 70, 70: 13}


def source_light_code(mati):
    """The light code an FH6 or Forza Motorsport MatI sets, in FH6's numbering (FM_LIGHT_AS_FH6), or None."""
    k = _fh6_find(mati, LIGHT6)
    if k < 0:
        return None
    code = struct.unpack_from('<i', mati, _fh6_at(mati, k))[0]
    return FM_LIGHT_AS_FH6.get(code, code) if mati[k + 1] == 0 else code


def light_code(fh6_mati, part):
    """(FH6's light code, FH2's, its colour or None) for an FH6 (or Forza Motorsport) lamp MatI of `part`: a turn
    signal 22 (both sides), which turn_sides() makes each mesh's own side."""
    code6 = source_light_code(fh6_mati) or 0
    colour = _fh6_float4(fh6_mati, COLOUR6)
    if code6 in (70, 72) and colour is None:
        # FH6 shows a turn signal that sets no colour amber: the T.50's under its headlamps, white here before
        # (2026-12-11). Of 430 turn signal lamp MatIs on 118 FH6 cars, 168 set none; those that set one most often
        # set FH2's own amber (0.624, 0.178, 0), where they aren't white. One that sets black is no lamp colour (the
        # T.50's chrome rings round its headlamps: amber, they showed red-orange when off)
        colour = TURN_AMBER
    if colour and max(colour[:3]) < 0.05:
        colour = None
    if code6 in (70, 72):
        return code6, 22, colour
    return code6, LIGHT_CODES.get(code6, 32), colour


def tint_name(r, g, b):
    """'red' or 'amber' for a glass colour that is one, else None."""
    if r < 0.15 or max(g, b) > 0.6 * r:
        return None
    return 'amber' if g > 0.08 * r and g > 2 * b else 'red'


def lens_tint(fh6_mati):
    """'red' or 'amber' for an FH6 glass MatI tinted so (its lamp lenses: the stand-ins are clear), else None."""
    c = glass_tint(fh6_mati)
    return tint_name(*c[:3]) if c else None


def _param(h, kind):
    """A FH2 MatI parameter's start: 02 00, its name's CRC-32, its type (1 colour, 2 float, 3 bool, 4 int); the
    value follows (at +7)."""
    return b'\x02\x00' + struct.pack('<I', h) + bytes([kind])


def _int_param(h):
    return _param(h, 4)


def param_count(d):
    """How many parameters a FH2 MatI sets: the byte just before the first, after the material path."""
    p = d.lower().find(b'.materialbin') + 12
    for skip in range(4):
        if d[p + skip + 1:p + skip + 3] == b'\x02\x00':
            return d[p + skip]
    return 0


def _foreign(d, base):
    """Whether a MatI's parameters name another car's files (missing beside the base car's)."""
    tail = d[d.lower().find(b'.materialbin') + 12:].lower()
    return any(c not in (b'_library', base.lower().encode()) for c in re.findall(rb'cars\\([^\\]+)\\', tail))


def lit_scan(mount, base):
    """Every FH2 car's MatIs that set a light code (none naming another car's files), by material path, best first:
    (rank, data, where from). Best: one that sets dual brightness and the second code (both get switched off),
    then fewer other parameters, the base car's, smaller. Kept in the temp folder while the cars' zips are the
    same (a scan takes half a minute, and each model is converted on its own)."""
    if base in _LIT:
        return _LIT[base]
    cars = os.path.join(mount, 'media', 'cars')
    zips = sorted(f for f in os.listdir(cars) if f.lower().endswith('.zip'))
    stamp = [[f, os.path.getsize(os.path.join(cars, f)), int(os.path.getmtime(os.path.join(cars, f)))] for f in zips]
    tag = hashlib.sha1(f'{os.path.abspath(mount).lower()}|{base.lower()}'.encode()).hexdigest()[:12]
    cache = os.path.join(tempfile.gettempdir(), f'fh6_model-lit-{tag}.json')
    try:
        with open(cache, encoding='utf-8') as f:
            saved = json.load(f)
        if saved['stamp'] == stamp:
            _LIT[base] = {p: [(tuple(r), base64.b64decode(d), w) for r, d, w in v] for p, v in saved['found'].items()}
            return _LIT[base]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    found, key = {}, _int_param(LIGHT2)
    for zname in zips:
        with zipfile.ZipFile(os.path.join(cars, zname)) as z:
            for i in z.infolist():
                if not i.filename.lower().endswith('.modelbin'):
                    continue
                data = z.read(i)
                if key not in data:
                    continue
                try:
                    blobs = read_bundle(data)[1]
                except ValueError:
                    continue
                for bl in blobs:
                    d = bl['data']
                    if bl['tag'] != 'MatI' or key not in d or _foreign(d, base):
                        continue
                    rank = (_param(DUAL2, 3) not in d, _int_param(SECOND2) not in d, param_count(d),
                            zname.lower() != base.lower() + '.zip', len(d))
                    model = i.filename.replace('\\', '/').split('/')[-1]
                    found.setdefault(material_path(bl), []).append(
                        (rank, d, f'{zname}:{model} {meta(bl, "Name").decode("latin-1")}'))
    for v in found.values():
        v.sort(key=lambda x: x[0])
    _LIT[base] = found
    try:
        with open(cache, 'w', encoding='utf-8') as f:
            json.dump({'stamp': stamp, 'found': {p: [(r, base64.b64encode(d).decode(), w) for r, d, w in v]
                                                 for p, v in found.items()}}, f)
    except OSError:
        pass
    return _LIT[base]


def light_set(d, code):
    """Lamp MatI data with its light code set, the second to none, dual brightness off and, for a light, the
    emissive on (each as far as the MatI has them)."""
    d = bytearray(d)
    for h, kind, v in ((LIGHT2, 4, code), (SECOND2, 4, NO_LIGHT), (DUAL2, 3, 0),
                       (EMISSIVE2, 3, 1 if code != NO_LIGHT else None)):
        k = d.find(_param(h, kind))
        if k >= 0 and v is not None:
            struct.pack_into('<i', d, k + 7, v)
    return bytes(d)


TURN_MIDDLE = 0.1  # metres: a turn signal's triangle whose middle is nearer the car's middle is neither side's
SIDE_CODE = {'l': 21, 'r': 20, 'c': 22}


def turn_sides(blobs, globals_):
    """Turn signal lamps (light code 22, light_code()) each side's own, by where they are on the car. FH6 and Forza
    Motorsport give a turn signal no side and blink it by where it is, the lamps of both sides often one mesh (the
    F12tdf's and Panda's side markers); FH2 blinks a MatI by its code: 21 left (negative x), 20 right, 22 with the
    hazards (stock FH2's side marker glass of both sides, on 15 cars). Each mesh of such a MatI goes by its
    triangles' middles in car space (globals_: its bones'): all within TURN_MIDDLE of the middle stays 22, one
    side's takes a MatI of that side, one of both sides is split (its triangles reordered left first, a copy of the
    mesh drawing the right ones; not where another mesh draws part of its triangles: 22). The MatI is the first
    side it's given, copies of it (named _L, _R, _C, after the last MatI) the others."""
    def code(d):
        k = d.find(_param(LIGHT2, 4))
        return struct.unpack_from('<i', d, k + 7)[0] if k >= 0 else None
    turn = {blob_id(b): b for b in blobs if b['tag'] == 'MatI' and code(b['data']) == 22}
    ind = next((b for b in blobs if b['tag'] == 'IndB'), None)
    if not turn or ind is None:
        return blobs
    n, _, s = struct.unpack_from('<IIH', ind['data'], 0)
    idx = np.frombuffer(ind['data'], '<u2' if s == 2 else '<u4', count=n, offset=16).copy()
    verbs = {blob_id(b): b['data'] for b in blobs if b['tag'] == 'VerB'}
    meshes = [b for b in blobs if b['tag'] == 'Mesh']
    span = {}
    for m in meshes:
        a, c = struct.unpack_from('<i4xi', m['data'], 25)
        span[id(m)] = (a, a + c)
    made, added, split, sides = {}, [], {}, []
    next_id = max(blob_id(b) for b in blobs if b['tag'] == 'MatI') + 1

    def side_mati(mat, side):
        if (mat, side) not in made:
            b = turn[mat]
            if any(k[0] == mat for k in made):
                b = dict(b, meta=[list(x) for x in b['meta']])
                set_blob_id(b, next_id + len(added))
                set_meta(b, 'Name', (meta(b, 'Name') or b'').rstrip(b'\0') + b'_' + side.upper().encode())
                added.append(b)
            d = bytearray(b['data'])
            struct.pack_into('<i', d, d.find(_param(LIGHT2, 4)) + 7, SIDE_CODE[side])
            b['data'] = bytes(d)
            made[(mat, side)] = blob_id(b)
        return made[(mat, side)]

    for m in meshes:
        d = bytearray(m['data'])
        mat = struct.unpack_from('<h', d, 0)[0]
        if mat not in turn:
            continue
        start, base, count = struct.unpack_from('<iii', d, 25)
        r = next((r for r in mesh_refs(d) if r[1] == 0), None)
        vb = verbs.get(r[0]) if r else None
        if vb is None or r[2] != 12 or count % 3 or not count:
            continue
        p = np.frombuffer(vb, np.uint8, count=struct.unpack_from('<I', vb, 0)[0] * 12, offset=16).reshape(-1, 12)
        rows = idx[start:start + count].astype(np.int64) + base + r[3] // 12
        mid = p[rows].copy().view('<f4').reshape(-1, 3, 3).mean(1).astype(np.float64)
        bone = struct.unpack_from('<h', d, 2)[0]
        if 0 <= bone < len(globals_):
            mid = mid @ globals_[bone][:3, :3] + globals_[bone][3, :3]
        left, far = mid[:, 0] < 0, np.abs(mid[:, 0]) > TURN_MIDDLE
        has_l, has_r = bool((left & far).any()), bool((~left & far).any())
        a, e = span[id(m)]
        # another mesh drawing some of these triangles (not all): reordering them would change what it draws
        part_shared = any(x < e and a < y and not (x <= a and e <= y)
                          for x, y in (span[id(o)] for o in meshes if o is not m))
        if has_l and has_r and not part_shared:
            seg = idx[start:start + count].reshape(-1, 3)
            idx[start:start + count] = seg[np.argsort(~left, kind='stable')].ravel()
            nl = int(left.sum())
            twin = bytearray(d)
            struct.pack_into('<h', d, 0, side_mati(mat, 'l'))
            struct.pack_into('<ii', d, 33, 3 * nl, nl)  # index count, triangle count
            struct.pack_into('<h', twin, 0, side_mati(mat, 'r'))
            struct.pack_into('<i', twin, 25, start + 3 * nl)
            struct.pack_into('<ii', twin, 33, count - 3 * nl, len(left) - nl)
            split[id(m)] = dict(m, meta=[list(x) for x in m['meta']], data=bytes(twin))
            sides.append('split')
        else:
            side = 'l' if has_l and not has_r else 'r' if has_r and not has_l else 'c'
            struct.pack_into('<h', d, 0, side_mati(mat, side))
            sides.append(side)
        m['data'] = bytes(d)
    last = max(i for i, b in enumerate(blobs) if b['tag'] == 'MatI')
    out = []
    for i, b in enumerate(blobs):
        out.append(b)
        if id(b) in split:
            out.append(split[id(b)])
        if i == last:
            out += added
    ind['data'] = ind['data'][:16] + idx.tobytes() + ind['data'][16 + idx.nbytes:]
    print(f'  turn signals: {len(sides)} meshes by side: {sides.count("l")} left, {sides.count("r")} right, '
          f'{sides.count("c")} middle (hazards), {len(split)} of both split; {len(added)} MatI(s) added')
    return out


def light_defaults(mount, path):
    """A library material's own light code, second code, dual brightness and emissive switch ({hash: value}, those
    it has)."""
    d, out = library_mtpr(mount, path) or b'', {}
    for h, kind in ((LIGHT2, 4), (SECOND2, 4), (DUAL2, 3), (EMISSIVE2, 3)):
        k = d.find(_param(h, kind))
        if k >= 0:
            out[h] = struct.unpack_from('<i', d, k + 7)[0]
    return out


def glows(mount, path):
    """Whether a library material, as it is, is lit by a light code (code 0, the brakes, unless a MatI sets one)."""
    own = light_defaults(mount, path)
    return LIGHT2 in own and own.get(EMISSIVE2) == 1


def lit_donor(mount, base, fh2p):
    """For a material that glows(), the FH2 MatI of it to copy (lit_scan's best; for one with dual brightness on,
    one that sets it or the second code first) as (data, where from, whether light_set() can keep it off the
    brakes), else None (or when no car sets a light code on it)."""
    v = lit_scan(mount, base).get(fh2p) if glows(mount, fh2p) else None
    if not v:
        return None
    dual = light_defaults(mount, fh2p).get(DUAL2, 0)
    best = min(v, key=lambda x: (x[0][:2] if dual else ()) + x[0][2:])
    return best[1], best[2], not dual or not (best[0][0] and best[0][1])


def lamp_templates(mount, base):
    """The MatIs to copy for lamps, with a brightness (0x6f45c5f1: one without, the 2015 car's turn-signal emitter
    behind its amber glass, didn't show): {'plain': the library's lbk_custom_001 (lit evenly, no textures),
    'colour': one with a CH1 lamp colour, of the material of the base car's first coloured lamp and with its
    brightness} -> (data, where its colour is or None, where it's from). Each the best lit_scan has that sets dual
    brightness, the base car's first. Either may be missing."""
    if base not in _LAMP_TEMPLATE:
        found = _LAMP_TEMPLATE[base] = {}
        scan = lit_scan(mount, base)
        bright, colour = _param(BRIGHT2, 2), _param(COLOUR2, 1)
        own = None
        with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
            for n in sorted(z.namelist()):
                if 'light' not in n.lower().replace('\\', '/').split('/')[-1] or not n.lower().endswith('.modelbin'):
                    continue
                for bl in read_bundle(z.read(n))[1]:
                    d = bl['data']
                    if bl['tag'] == 'MatI' and own is None and all(x in d for x in (_int_param(LIGHT2), bright, colour)):
                        own = (material_path(bl), struct.unpack_from('<f', d, d.find(bright) + 7)[0])

        def best(path, need):
            c = [x for x in scan.get(path, ()) if not x[0][0] and all(n in x[1] for n in need)]
            c.sort(key=lambda x: (x[0][3], x[0][1], x[0][2], x[0][4]))  # the base car's first
            return c[0] if c else None
        plain = best(LIB + 'basematerials/lbk_custom_001.materialbin', (bright,))
        if plain:
            found['plain'] = (plain[1], None, plain[2])
        coloured = best(own[0], (bright, colour)) if own else None
        if coloured:
            d = bytearray(coloured[1])
            struct.pack_into('<f', d, d.find(bright) + 7, own[1])
            found['colour'] = (bytes(d), d.find(colour) + 7, coloured[2] + f', brightness {own[1]:g}')
        if not found:
            print(f'  note: no lamp MatI to copy for {base}; lamps keep the map\'s stand-ins')
    return _LAMP_TEMPLATE[base]


REAR_LAMP = re.compile(r'tail|brake|chmsl|bumperr|trunk|rear|reverse')


def lamp_mati(templates, code, colour, part=''):
    """A lamp MatI's data: a template's with the light code set (light_set), and FH6's colour when it has one.
    With none, a lamp not at the back is white: the plain template can be a stock tail light's MatI that sets red
    (BMW_E36M3_97's Taillight), and a Motorsport M3-GTR's headlight corner lamp came out red (2026-12-09). A rear
    lamp keeps the template's colour, as before. Such a front lamp whose plain template is a tail light's takes the
    coloured template (in white) instead: the tail light's brightness (BMW_E36M3_97's 8.0, against 0.035 on its
    coloured lamps) made the M3-GTR's corner lamp glare bright white once it was white (2026-12-09)."""
    front = not REAR_LAMP.search(part.replace('\\', '/').lower().split('/')[-1])
    t = templates.get('colour') if colour else None
    plain = templates.get('plain')
    if not t and front and plain and REAR_LAMP.search(plain[2].lower()) and templates.get('colour'):
        t = templates['colour']
    t = t or plain or templates.get('colour')
    d = bytearray(light_set(t[0], code))
    note = ''
    if t[1] is not None:
        struct.pack_into('<4f', d, t[1], *(colour or (1.0, 1.0, 1.0, 1.0)))
        if not colour and front and t is not plain:
            note = ', white, at the coloured template\'s brightness (not a rear lamp; the plain one is a tail light\'s)'
    elif colour:
        # a template that sets no colour (a base car with no coloured lamp to copy: the Veneno, whose SVJ's amber
        # turn signals came out white, 2026-12-11): FH6's colour added, as 336 of 379 stock lbk_custom_001 lamps set it
        d = bytearray(mati_set(bytes(d), COLOUR2, colour[:4], 1))
        note = ' coloured (its colour added)'
    elif not colour and front:
        k = d.find(_param(COLOUR2, 1))
        if k >= 0 and struct.unpack_from('<4f', d, k + 7)[:3] != (1.0, 1.0, 1.0):
            struct.pack_into('<4f', d, k + 7, 1.0, 1.0, 1.0, 1.0)
            note = ', white (not a rear lamp; the template\'s colour is a tail light\'s)'
    return bytes(d), t[2] + (' coloured' if t[1] is not None and colour else '') + note


LAMP_METAL2 = b'm_ch1normglossalphaemissive'  # the shader of lbk_custom_001, FH2's lamp metal
_LAMPFACE = {}              # {an FH6 MatI's key: lamp_face()'s values}: --lampface


def lamp_face(mount, data, face):
    """(FH2 lamp MatI data, what was done) with FH6's daylight look (--lampface: (normal picture, 'flat' or '-',
    (u, v), its strength, gloss, F0): fh2_patterns.lamp_options()) when the MatI's material is on FH2's lamp metal
    shader; its glow is left as it is."""
    if not face or LAMP_METAL2 not in (library_material(mount, material_path({'data': data}) or '') or b'').lower():
        return data, ''
    normal, tile, strength, gloss, f0 = face
    d = mati_set(mati_set(data, 'F0aVector4', (f0[0], f0[1], f0[2], 1.0), 0), 'GlossA_floatVal', (gloss,), 2)
    said = f'; by day FH6\'s metal: F0 {f0[0]:.2f}, {f0[1]:.2f}, {f0[2]:.2f} at gloss {gloss:.2f}'
    if normal == 'flat':
        d = mati_set(d, 'CH1NormalMapSwitchBool', (0,), 3)
        said += ', no pattern'
    elif normal != '-':
        d = mati_texture(d, zlib.crc32(b'NormalTexture') & 0xffffffff, normal)
        d = mati_set(mati_set(d, 'NormalTiling', tuple(tile), 11), 'NormalHeightScale', (strength,), 2)
        d = mati_set(d, 'CH1NormalMapSwitchBool', (1,), 3)
        said += f', pattern {normal.split(chr(92))[-1].split("_nrml_")[0]} x {tile[0]:g}, {tile[1]:g}'
    return d, said


TAIL_RED = (0.57758, 0.00152, 0.00152, 1.0)  # FH6's glass shaders' own tail and brake lamp colour
TAIL_PART = re.compile(r'tail|chmsl|brake', re.I)
_GLOW = {}                  # {an FH6 MatI's key: (kind, light map, (u, v), EmissiveType, FH6's trigger, its tint)}: --glow
_SIDE2 = {}
LIGHT_MAP_TILING, AS_RADIOSITY = 0xb879d9f0, zlib.crc32(b'EmissiveAsRadiosityBool') & 0xffffffff


def glow_settings(mount, path):
    """{hash: type} of the settings of an FH2 library material's shader when it can glow by a light the way the lamp
    metals do (a light code, a light map, a switch and a brightness), else None."""
    import fh5_badges as fb
    if mount not in _SIDE2:
        _SIDE2[mount] = fb.fh2_side(mount)
    m = re.search(rb'shaders\\[^\\]+\\([^\\]+)\.shaderbin', library_material(mount, path or '') or b'', re.I)
    have = _SIDE2[mount].known(m.group(1).decode().lower()) if m else {}
    return have if all(h in have for h in (LIGHT2, LIT_LENS_MAP, EMISSIVE2, BRIGHT2)) else None


def glow_set(mount, data, glow, code2, colour):
    """(FH2 MatI data, what was done) with FH6's glow (--glow, fh2_glow.options()) on a MatI whose shader can glow:
    its light, the second none, FH6's glow shape as its light map with its tiling, the glow's colour (`colour`, else
    FH6's tint) and its brightness. A MatI whose shader can't is left."""
    kind, where, tile, bright, _, tint = glow
    have = glow_settings(mount, material_path({'data': data}))
    if have is None or where == 'off':
        return data, ''
    d = data
    for h, v, k in ((LIGHT2, code2, 4), (SECOND2, NO_LIGHT, 4), (DUAL2, 0, 3), (EMISSIVE2, 0 if code2 == NO_LIGHT else 1, 3),
                    (RGB_MAP, 0, 3), (LIT_LENS_MAPCOLOUR, 0, 3), (AS_RADIOSITY, 0, 3)):
        if h in have:
            d = mati_set(d, h, (v,), k)
    d = mati_set(d, BRIGHT2, (bright,), 2)
    c = tuple(colour[:3]) if colour else tuple(tint)
    h = COLOUR2 if COLOUR2 in have else LIT_LENS_GLOW if LIT_LENS_GLOW in have else None
    if h:
        d = mati_set(d, h, (c[0], c[1], c[2], 1.0), have[h] if have[h] in (0, 1) else 1)
    pic = _SIDE2[mount].pictures.get(LIT_LENS_WHITE) if where == 'white' else where
    said = f'; FH6\'s glow: brightness {bright:.3g}, colour {tuple(round(x, 3) for x in c)}'
    if pic:
        d = mati_texture(d, LIT_LENS_MAP, pic)
        if LIGHT_MAP_TILING in have:
            d = mati_set(d, LIGHT_MAP_TILING, tuple(tile), 11)
        said += ', evenly' if where == 'white' else f', its shape {pic.split(chr(92))[-1].split("_lite_")[0]} x {tile[0]:g}, {tile[1]:g}'
    # mati_set() and mati_texture() keep the tail's sums right; the light is set last all the same
    return d, said


def lit_lens_mati(mount, data, code, templates=None):
    """(FH2 lit lens MatI data, how) from a copied stock one with its light set (light_set()): FH2's plain white
    light map (its material's own is the placeholder "CH_1": the lens lit as those letters, as FH5's Trans Am's was),
    the glow in FH6's colour, FH2's own red or amber for a red or amber one, and as bright as the base car's own
    coloured lamp (lamp_templates(); the copied glass's 2 left the T.50's rings barely lit on the brakes, where the
    F1's brake and tail lamp is 12, 2026-12-11). code: light_code()'s."""
    import fh5_badges as fb
    white = fb.fh2_side(mount).pictures.get(LIT_LENS_WHITE)
    if white:
        data = mati_texture(data, LIT_LENS_MAP, white)
    data = mati_set(data, LIT_LENS_MAPCOLOUR, (0,), 3)
    data = mati_set(data, DUAL2, (0,), 3)
    colour = code[2] or (1.0, 1.0, 1.0, 1.0)
    tint = tint_name(*colour[:3])
    glow = LIT_LENS_GLOWS.get(tint, tuple(colour[:3]) + (1.0,))
    data = mati_set(data, LIT_LENS_GLOW, glow, 1)
    bright = None
    t = (templates or {}).get('colour') or (templates or {}).get('plain')
    if t:
        k = t[0].find(_param(BRIGHT2, 2))
        bright = struct.unpack_from('<f', t[0], k + 7)[0] if k >= 0 else None
    if bright:
        data = mati_set(data, BRIGHT2, (bright,), 2)
    # light_set() writes in place and leaves the tail's CRC stale; setting the code again redoes it
    data = mati_set(data, LIGHT2, (code[1],))
    return data, (f'glowing {tint or tuple(round(c, 3) for c in glow[:3])}' +
                  (f' at the base car\'s lamp brightness {bright:g}' if bright else '') +
                  ('' if white else ', its own light map (FH2\'s white one not found)'))


_MAP_PEAK = {}


def lamp_white_map(mount, data):
    """(lamp MatI data, what it did or '') with FH2's plain white light map in place of a shaped one copied from the
    base car's lamp. A mask such as radial_gradation_002 (bright only in its middle) is laid out for the base car's
    own lamp's UVs; over FH6's it lit the T.50's tail lamp bulbs (its F1 base's lamp MatI) at 2 to 7 per cent
    (2026-12-12), and every lamp copied from that MatI only where its UVs happened to fall on the bright
    middle. The brightness is scaled by the mask's brightest part (0.54 there), so the lamp glows all over as
    the base car's does at its brightest. A white map is left."""
    import fh5_badges as fb
    import swatchbin as sw
    k = data.find(_param(LIT_LENS_MAP, 5)[:6])
    side = fb.fh2_side(mount)
    white = side.pictures.get(LIT_LENS_WHITE)
    m = re.search(rb'[Gg]ame:[\x20-\x7e]+?\.swatchbin', data[k:k + 300]) if k >= 0 else None
    if not white or not m or LIT_LENS_WHITE in m.group(0).decode('latin-1').lower():
        return data, ''
    leaf = m.group(0).decode('latin-1').replace('\\', '/').rsplit('/', 1)[-1].lower()
    if leaf not in _MAP_PEAK:
        _MAP_PEAK[leaf] = None
        path = side.pictures.get(leaf)
        if path and path.lower().startswith('game:\\media\\cars\\_library\\textures\\'):
            try:
                pic = side._tz.read(next(n for n in side._tz.namelist() if n.lower().replace('\\', '/').endswith('/' + leaf)))
                hd = sw._fh2_checked(pic)
                w, h, el = sw.fh2_elements(pic, 0)[0]
                a = np.asarray(sw.decode_elements(el, hd['fmt'], w, h).convert('L'), float) / 255.0
                _MAP_PEAK[leaf] = float(a.max())
            except (StopIteration, KeyError, ValueError, IndexError, OSError):
                pass
    peak = _MAP_PEAK[leaf]
    data = mati_texture(data, LIT_LENS_MAP, white)
    note = f', FH2\'s white light map in place of the base car\'s {leaf.split("_mask_")[0]}'
    # the white map is one channel: read as three colours (the switch on, as the RUF's lamp has it) it lit red alone
    # (the '73 911's headlamps and parking lamps, 2026-12-12)
    path = material_path({'data': data})
    lib = (library_mtpr(mount, path) if path else None) or b''
    if _param(RGB_MAP, 3) in data or _param(RGB_MAP, 3) in lib:
        data = mati_set(data, RGB_MAP, (0,), 3)
        note += ', its colour map switch off'
    b = data.find(_param(BRIGHT2, 2))
    if peak and 0.0 < peak < 0.99 and b >= 0:
        bright = struct.unpack_from('<f', data, b + 7)[0]
        data = mati_set(data, BRIGHT2, (bright * peak,), 2)
        note += f' (brightness {bright:g} x {peak:.2f}, its brightest)'
    return data, note


def base_mati(mount, base, base_part, name):
    """The base car's MatI called `name`: its same part's, else the first of its models' (by path) that has one;
    (blob, the model it's from) or (None, None)."""
    for b in base_part or ():
        if b['tag'] == 'MatI' and meta(b, 'Name').decode('latin-1') == name:
            return b, 'its same part'
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
        for n in sorted(z.namelist()):
            if not n.lower().endswith('.modelbin'):
                continue
            for b in read_bundle(z.read(n))[1]:
                if b['tag'] == 'MatI' and meta(b, 'Name').decode('latin-1') == name:
                    return b, n.replace('\\', '/')
    return None, None


_DONORS = {}


def donor_cache(mount):
    """Where donor_index() is kept (the temp folder), and the cars' zips as they are now: [name, size, date] each,
    in name order."""
    cars = os.path.join(mount, 'media', 'cars')
    zips = sorted(f for f in os.listdir(cars) if f.lower().endswith('.zip'))
    stamp = [[f, os.path.getsize(os.path.join(cars, f)), int(os.path.getmtime(os.path.join(cars, f)))] for f in zips]
    tag = hashlib.sha1(os.path.abspath(mount).lower().encode()).hexdigest()[:12]
    return os.path.join(tempfile.gettempdir(), f'fh6_model-donors-{tag}.json'), stamp


def donor_scan(mount, zips):
    """For each of the cars' zips named: {material path: (which of the zip's files, which of that model's blobs)},
    the first MatI with no overrides (MTPR empty) for each path, in the order find_donors() reads a zip."""
    cars = os.path.join(mount, 'media', 'cars')
    out = {}
    for zname in zips:
        first = out[zname] = {}
        with zipfile.ZipFile(os.path.join(cars, zname)) as z:
            for k, i in enumerate(z.infolist()):
                if not i.filename.lower().endswith('.modelbin'):
                    continue
                try:
                    blobs = read_bundle(z.read(i))[1]
                except ValueError:
                    continue
                for n, bl in enumerate(blobs):
                    if bl['tag'] == 'MatI':
                        p = material_path(bl)
                        if p is not None and p not in first and mtpr_empty(bl):
                            first[p] = (k, n)
    return out


def donor_save(mount, parts):
    """Writes donor_index()'s file from donor_scan()'s results, which must cover every zip between them."""
    cache, stamp = donor_cache(mount)
    where = {s[0]: k for k, s in enumerate(stamp)}
    if {z for part in parts for z in part} != set(where):
        raise ValueError('the scans don\'t cover the cars\' zips')
    found = {}
    for part in parts:
        for zname, first in part.items():
            for p, (k, n) in first.items():
                found.setdefault(p, []).append((where[zname], k, n))
    for v in found.values():
        v.sort()
    tmp = f'{cache}.{os.getpid()}'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'stamp': stamp, 'found': found}, f)
    os.replace(tmp, cache)
    _DONORS.pop(mount, None)


def donor_index(mount):
    """(the cars' zips in name order, {material path: [(which zip, which of its files, which of that model's
    blobs)]}): in each zip that has one, the first MatI with no overrides for the path. None when the list isn't
    made, or the zips aren't the ones it was made from (fh6_car.py makes it once, with every tool process taking a
    share of the zips: Model.donors_ready()). find_donors() read every car's zip for each model it converted until
    it had found every material: 30 of the M5 CS '22's 105 models spent 2 to 13 s on it."""
    if mount not in _DONORS:
        _DONORS[mount] = None
        cache, stamp = donor_cache(mount)
        try:
            with open(cache, encoding='utf-8') as f:
                saved = json.load(f)
            if saved['stamp'] == stamp:
                _DONORS[mount] = ([s[0] for s in stamp], saved['found'])
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return _DONORS[mount]


def find_donors(mount, base, wanted):
    """For each FH2 material path wanted, an FH2 MatI blob for it with no overrides (MTPR empty), looking in
    the base car first: from donor_index()'s list when there is one, else by reading the cars' zips."""
    cars = os.path.join(mount, 'media', 'cars')
    listed = donor_index(mount)
    if listed is not None:
        names, at = listed
        own = next((k for k, f in enumerate(names) if f.lower() == base.lower() + '.zip'), None)
        hits = []
        for p in wanted:
            v = at.get(p) if isinstance(p, str) else None
            if v:
                z, k, n = next((h for h in v if h[0] == own), v[0])
                hits.append((z != own, z, k, n, p))
        found, read = {}, {}
        for _, z, k, n, p in sorted(hits):  # in the order the zips would have been read: the base car's first
            if (z, k) not in read:
                with zipfile.ZipFile(os.path.join(cars, names[z])) as zf:
                    i = zf.infolist()[k]
                    read[(z, k)] = (read_bundle(zf.read(i))[1], f'{names[z]}:{i.filename}')
            blobs, where = read[(z, k)]
            found[p] = (blobs[n]['data'], where)
        return found
    zips = sorted(f for f in os.listdir(cars) if f.lower().endswith('.zip'))
    zips.sort(key=lambda f: f.lower() != base.lower() + '.zip')
    found = {}
    for zname in zips:
        with zipfile.ZipFile(os.path.join(cars, zname)) as z:
            for i in z.infolist():
                if not i.filename.lower().endswith('.modelbin'):
                    continue
                try:
                    blobs = read_bundle(z.read(i))[1]
                except ValueError:
                    continue
                for bl in blobs:
                    if bl['tag'] == 'MatI':
                        p = material_path(bl)
                        if p in wanted and p not in found and mtpr_empty(bl):
                            found[p] = (bl['data'], f'{zname}:{i.filename}')
        if len(found) == len(wanted):
            break
    return found


# ---- the conversion


def mesh_material_fh6(bl):
    v = bl['ver'][0] * 100 + bl['ver'][1]
    d = bl['data']
    if 109 <= v <= 112:
        return struct.unpack_from('<4h', d, 0)[1]
    if v < 109:
        return struct.unpack_from('<h', d, 0)[0]
    sys.exit(f'Mesh {bl["ver"]}: not handled')


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None]


def perpendicular(v):
    """Unit vectors at right angles to vectors v (n, 3): v x X, or v x Y where v is near X."""
    a = np.where((np.abs(unit(v)[:, 0]) < 0.9)[:, None], np.array([[1.0, 0.0, 0.0]]), np.array([[0.0, 1.0, 0.0]]))
    return unit(np.cross(v, a))


def slot_elements(v, slot, stride):
    """(name, index, format, byte offset) of a layout's elements in a slot, packed in order."""
    out, off = [], 0
    for e in v['elems']:
        if e[2] != slot:
            continue
        if e[4] not in (-1, off):
            sys.exit('vertex layout: explicit offsets aren\'t handled')
        out.append((v['names'][e[0]], e[1], e[3], off))
        off += FORMAT_SIZE[e[3]]
    if off != stride:
        sys.exit(f'vertex layout: slot {slot} is {off} bytes, the stream {stride}')
    return out


def rebuild_stream(fh6_layout, fh6_data, fh2_layout, faces=None, made=None, normal_x=None):
    """An FH2 attribute stream (slot 1) from FH6's: see the module's notes. `normal_x`: each vertex's normal x as
    FH6 stores it (its POSITION.w / 32767; NaN for a vertex no mesh draws). Where that's missing, `faces` (each
    vertex's summed triangle normals) gives the x's sign where a vertex has triangles, the tangents elsewhere. `made`:
    for a TANGENT k FH6 hasn't got, each vertex's summed dP/du and dP/dv of TEXCOORD k (uv_tangents() in convert())."""
    n, _, stride = struct.unpack_from('<IIH', fh6_data, 0)
    raw = np.frombuffer(fh6_data[16:16 + n * stride], np.uint8).reshape(n, stride)
    src = {(name, k): (fmt, raw[:, off:off + FORMAT_SIZE[fmt]]) for name, k, fmt, off in slot_elements(fh6_layout, 1, stride)}
    if src.get(('NORMAL', 0), (0,))[0] != 37:
        sys.exit('FH6 stream: no R16G16_SNORM NORMAL')
    yz = np.maximum(src[('NORMAL', 0)][1].copy().view('<i2').reshape(n, 2) / 32767.0, -1.0)
    tangents = {}
    for (name, k), (fmt, b) in src.items():
        if name == 'TANGENT' and fmt == 24:
            u = b.copy().view('<u4').reshape(n)
            xyz = np.stack([((u >> s) & 1023) / 1023.0 * 2 - 1 for s in (0, 10, 20)], 1)
            tangents[k] = (unit(xyz), np.where(u >> 31, 1.0, -1.0))
    x = np.sqrt(np.clip(1 - yz[:, 0] ** 2 - yz[:, 1] ** 2, 0, 1))
    plus, minus = np.stack([x, yz[:, 0], yz[:, 1]], 1), np.stack([-x, yz[:, 0], yz[:, 1]], 1)
    cost_p = sum(np.abs((plus * t).sum(1)) for t, _ in tangents.values())
    cost_m = sum(np.abs((minus * t).sum(1)) for t, _ in tangents.values())
    choose = cost_p <= cost_m
    if faces is not None:
        has = np.linalg.norm(faces, axis=1) > 1e-12
        by_faces = (plus * faces).sum(1) >= (minus * faces).sum(1)
        print(f'  normals: x sign from the triangles for {has.sum()} of {n} vertices (the tangents would give the '
              f'other sign for {(has & (by_faces != choose)).sum()})')
        choose = np.where(has, by_faces, choose)
    normal = unit(np.where(choose[:, None], plus, minus))
    if normal_x is not None:
        raw_n = np.stack([np.where(np.isnan(normal_x), 0.0, normal_x), yz[:, 0], yz[:, 1]], 1)
        length = np.linalg.norm(raw_n, axis=1)
        known = ~np.isnan(normal_x) & (np.abs(length - 1) < 0.02)  # else POSITION.w isn't this normal's x
        stored = unit(raw_n)
        clear = known & (np.abs(stored[:, 0]) > 0.1)
        agree = np.sign(stored[clear, 0]) == np.sign(normal[clear, 0])
        print(f'  normals: x as FH6 stores it (POSITION.w) for {known.sum()} of {n} vertices'
              + (f' ({(~np.isnan(normal_x) & ~known).sum()} drawn ones not unit with it, left as below)'
                 if (~np.isnan(normal_x) & ~known).any() else '')
              + f'; where |x| > 0.1 the triangles\' or tangents\' sign agreed for '
                f'{agree.mean() if clear.any() else 1:.1%} of {clear.sum()}')
        normal = np.where(known[:, None], stored, normal)
    fh2_stride = sum(FORMAT_SIZE[e[3]] for e in fh2_layout['elems'] if e[2] == 1)
    out = np.zeros((n, fh2_stride), np.uint8)
    for name, k, fmt, off in slot_elements(fh2_layout, 1, fh2_stride):
        if name == 'NORMAL' and fmt == 10:
            vals = np.concatenate([normal, np.zeros((n, 1))], 1)
        elif name == 'TANGENT' and fmt == 10:
            if tangents:
                t, hand = tangents[k] if k in tangents else tangents[min(tangents)]  # one FH6 lacks: another
            else:
                # a layout with no TANGENT at all (FH6's POSITION, NORMAL, TEXCOORD0 one: 201 models, tint planes,
                # bulbs, labels, some SLODs and dash pads, which stopped the whole part): any direction at right angles
                # to the normal, w +1, and from a TEXCOORD below where a vertex has triangles
                t, hand = perpendicular(normal), np.ones(n)
            # or one from its TEXCOORD, where a vertex has triangles (with no TANGENT at all, TEXCOORD k's or the
            # lowest made one's)
            src = k if made and k in made else min(made) if made and not tangents else None
            mine = k not in tangents and src is not None
            if mine:
                du, dv = made[src]
                has = np.linalg.norm(du - (du * normal).sum(1)[:, None] * normal, axis=1) > 1e-12
                t = np.where(has[:, None], du, t)
            t = unit(t - (t * normal).sum(1)[:, None] * normal)
            if mine:
                hand = np.where(has, np.where((np.cross(normal, t) * dv).sum(1) >= 0, 1.0, -1.0), hand)
            vals = np.concatenate([t, hand[:, None]], 1)
        elif name == 'TEXCOORD' and src.get((name, k), (0,))[0] == fmt:
            out[:, off:off + FORMAT_SIZE[fmt]] = src[(name, k)][1]
            continue
        elif name == 'TEXCOORD' and (name, k) not in src:
            continue  # one FH6 lacks: 0
        else:
            sys.exit(f'{name}{k} (format {fmt}): no FH6 source for it')
        out[:, off:off + 8] = vals.astype('<f2').view(np.uint8).reshape(n, 8)
    return struct.pack('<IIHHI', n, n * fh2_stride, fh2_stride, 0, 0) + out.tobytes(), normal


def mesh_refs(d):
    n = struct.unpack_from('<I', d, 53)[0]
    if not 0 < n <= 8:
        sys.exit(f'mesh: {n} vertex buffer references; layout not as expected')
    return [list(struct.unpack_from('<iIII', d, 57 + 16 * k)) for k in range(n)]


def uv_transforms_at(d):
    """Where a Mesh 1.7's UV transforms start: after its references and the 16 bytes that follow them."""
    return 57 + 16 * struct.unpack_from('<I', d, 53)[0] + 16


def top_lod(blobs):
    """The LOD flag of a model's most detailed meshes, for what is fitted to or measured on them: 2 (LOD0) when a
    mesh has it, else 1, the showroom LOD. A __SLOD model has only showroom meshes: 926 of FH2's own models (flags 1
    in the carbin, beside a model with LOD0 and down), and the top level of detail of every Forza Motorsport part."""
    return 2 if any(struct.unpack_from('<H', b['data'], 4)[0] & 2 for b in blobs if b['tag'] == 'Mesh') else 1


def texcoords(data, index, lod=None, skip_pinned=False, skip_material=None):
    """An FH2 model's TEXCOORD<index> (R16G16 UNORM) of its meshes' vertices at an LOD (the flags' bit, 2 for
    LOD0; None: its most detailed, top_lod()), with each mesh's UV transform for it: (n, 2) floats. `skip_pinned`:
    not the meshes whose transform pins every vertex to one place (scale 0: an AO map read at a white place,
    --ao-at), which read nothing of it. `skip_material`: not the meshes whose MatI's material path ends so (decals
    laid over a panel)."""
    blobs = read_bundle(data)[1]
    if lod is None:
        lod = top_lod(blobs)
    if skip_material:
        skip_ids = {blob_id(x) for x in blobs if x['tag'] == 'MatI'
                    and (material_path(x) or '').endswith(skip_material)}
    else:
        skip_ids = set()
    verbs = {blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
    layouts = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    out = []
    for m in (x for x in blobs if x['tag'] == 'Mesh'):
        d = m['data']
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        if struct.unpack_from('<h', d, 0)[0] < 0 or not struct.unpack_from('<H', d, 4)[0] & lod or not v:
            continue
        if struct.unpack_from('<h', d, 0)[0] in skip_ids:
            continue
        k = next((k for k, e in enumerate(v['elems']) if v['names'][e[0]] == 'TEXCOORD' and e[1] == index), None)
        if k is None:
            continue
        e = v['elems'][k]
        off = e[4] if e[4] >= 0 else sum(FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
        ref = next((r for r in mesh_refs(d) if r[1] == e[2]), None)
        if ref is None:
            continue
        start, base, count = struct.unpack_from('<i', d, 25)[0], struct.unpack_from('<i', d, 29)[0], struct.unpack_from('<i', d, 33)[0]
        verts = np.unique(idx[start:start + count]) + base + ref[3] // ref[2]
        raw = np.frombuffer(verbs[ref[0]], np.uint8, offset=16).reshape(-1, ref[2])
        uv = raw[verts, off:off + 4].copy().view('<u2').reshape(-1, 2) / 65535.0
        ou, su, ov, sv = struct.unpack_from('<4f', d, uv_transforms_at(d) + 16 * index)
        if skip_pinned and su == 0 and sv == 0:
            continue
        out.append(np.stack([ou + uv[:, 0] * su, ov + uv[:, 1] * sv], 1))
    return np.concatenate(out) if out else np.zeros((0, 2))



def uv_triangles(data, sets, lod=None, only=None):
    """An FH2 model's triangles at an LOD (texcoords()'s rule) in each TEXCOORD of `sets`: {set: (n, 3, 2) floats},
    each with its mesh's UV transform, the same triangles in the same order for every set (meshes without all of
    them are left out). `only`: keep the meshes whose MatI's material path it is true of (the T.50's windscreen model
    has a frame beside its glass). For carrying a picture from one UV layout to another through the surface (wiper
    masks)."""
    blobs = read_bundle(data)[1]
    if lod is None:
        lod = top_lod(blobs)
    verbs = {blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
    layouts = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    out = {k: [] for k in sets}
    paths = {blob_id(x): (material_path(x) or '').lower() for x in blobs if x['tag'] == 'MatI'}
    for m in (x for x in blobs if x['tag'] == 'Mesh'):
        d = m['data']
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        if struct.unpack_from('<h', d, 0)[0] < 0 or not struct.unpack_from('<H', d, 4)[0] & lod or not v:
            continue
        if only and not only(paths.get(struct.unpack_from('<h', d, 0)[0], '')):
            continue
        start, base, count = struct.unpack_from('<iii', d, 25)
        tri = idx[start:start + count - count % 3].reshape(-1, 3) + base
        got = {}
        for index in sets:
            k = next((k for k, e in enumerate(v['elems']) if v['names'][e[0]] == 'TEXCOORD' and e[1] == index), None)
            if k is None:
                break
            e = v['elems'][k]
            off = e[4] if e[4] >= 0 else sum(FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
            ref = next((r for r in mesh_refs(d) if r[1] == e[2]), None)
            if ref is None:
                break
            raw = np.frombuffer(verbs[ref[0]], np.uint8, offset=16).reshape(-1, ref[2])
            uv = raw[tri.ravel() + ref[3] // ref[2], off:off + 4].copy().view('<u2').reshape(-1, 2) / 65535.0
            ou, su, ov, sv = struct.unpack_from('<4f', d, uv_transforms_at(d) + 16 * index)
            got[index] = np.stack([ou + uv[:, 0] * su, ov + uv[:, 1] * sv], 1).reshape(-1, 3, 2)
        else:
            for index in sets:
                out[index].append(got[index])
    return {k: (np.concatenate(v) if v else np.zeros((0, 3, 2))) for k, v in out.items()}


# ---- what ForzaTech Studio's conversion does


def mesh_17(d, ver=(1, 12)):
    """FH6 Mesh 1.12 -> FH2 Mesh 1.7 (byte for byte ForzaTech Studio's, material -1).
    Mesh 1.9 too: what the models of FH6 mod cars made with tools for the games before it have (FH6 reads them; half
    of an E38 mod's models, with Modl 1.2 and VerB 1.0, their vertex layouts and streams as FH6's own). It's Mesh
    1.7 with four int16 where 1.7 has its material and PositionScale and PositionTranslate at the end: it hasn't
    1.12's u32 where 1.7 has a u8, its u32 list, or the fifth u32 of each vertex buffer reference.
    Mesh 1.8 too: Forza Motorsport (2023)'s. It's Mesh 1.7 as it is, its material first, with PositionScale and
    PositionTranslate at the end (the same car's body in both games: the fields line up one for one)."""
    if tuple(ver) == (1, 8):
        out = struct.pack('<h', -1) + d[2:len(d) - 32]
        refs = struct.unpack_from('<I', out, 53)[0] if len(out) >= 57 else 0
        if not 0 < refs <= 8 or len(out) != 57 + 16 * refs + 96:
            sys.exit(f'Mesh 1.8: {len(d)} bytes with {refs} vertex buffer references: not laid out as expected')
        return out
    if tuple(ver) == (1, 9):
        out = struct.pack('<h', -1) + d[8:len(d) - 32]
        refs = struct.unpack_from('<I', out, 53)[0] if len(out) >= 57 else 0
        if not 0 < refs <= 8 or len(out) != 57 + 16 * refs + 96:
            sys.exit(f'Mesh 1.9: {len(d)} bytes with {refs} vertex buffer references: not laid out as expected')
        return out
    if tuple(ver) != (1, 12):
        sys.exit(f'Mesh {tuple(ver)}: only FH6\'s 1.12, 1.9 (a mod car\'s) and 1.8 (Forza Motorsport\'s) are handled')
    out = bytearray(struct.pack('<h', -1))
    out += d[8:18]                                   # bone, LOD flags, LODs, bucket, ..., skinning count
    out.append(struct.unpack_from('<I', d, 18)[0])   # u32 -> u8
    out += d[22:58]                                  # ..., start index, base vertex, counts, ...
    p = 62 + 4 * struct.unpack_from('<I', d, 58)[0]  # past a u32 list FH2 doesn't have
    out += d[p:p + 8]                                # the vertex layout's Id, the reference count
    refs = struct.unpack_from('<I', d, p + 4)[0]
    p += 8
    for _ in range(refs):
        out += d[p:p + 16]                           # (Id, slot, stride, offset); FH6 adds a u32
        p += 20
    out += d[p:len(d) - 32]                          # the damage buffer's Id, ...; the UV transforms
    return bytes(out)


def _split_shared(out, fh6, meshes, fh6_meshes, move_of):
    """Vertices two meshes' triangles both use where the meshes need them different: FH6 shares a vertex whose raw
    numbers two meshes have alike though each scales them its own way (Mesh 1.8+'s own PositionScale and Translate:
    the Clio's hood LOD and its shadow, 1.8 m apart; the 2CV's liners), or the meshes' bones move by different
    amounts (pedals on boneBrake and boneClutch; 78 FH6 models stopped on one or the other). The later mesh gets a
    copy of every vertex it uses, a block of its own at the ends of the position stream and of its attribute streams
    (padded to line up), its triangles' indices counted from it (its base vertex the block's start) at the end of the
    index buffer; so its vertices stay one block, as every stock mesh's are, and its vertex count stays. A mesh with
    a damage buffer (MBuf: read by index + base vertex, a window its meshes share) keeps its vertices: those claim
    first, and where two with one disagree it stops. In place on `out` (its meshes, position stream and index
    buffer) and `fh6` (the attribute streams the conversion reads); returns how many vertices were copied."""
    def key(m, f):
        if tuple(f['ver']) >= (1, 8) and len(f['data']) >= 32:
            dec = struct.unpack_from('<6f', f['data'], len(f['data']) - 32)[:3] + \
                struct.unpack_from('<3f', f['data'], len(f['data']) - 16)
        else:
            dec = ('bone', struct.unpack_from('<h', f['data'], 8)[0])
        M = move_of.get(id(m))
        return dec, None if M is None else tuple(np.round(M, 6).ravel())

    refs = {id(m): mesh_refs(m['data']) for m in meshes}
    slot0 = {r[0] for rs in refs.values() for r in rs if r[1] == 0}
    if len(slot0) != 1:
        return 0  # the positions' own check says so
    pos_id = slot0.pop()
    pos_vb = next(b for b in out if b['tag'] == 'VerB' and blob_id(b) == pos_id)
    attr6 = {blob_id(b): b for b in fh6 if b['tag'] == 'VerB' and blob_id(b) != pos_id}
    ind_b = next(b for b in out if b['tag'] == 'IndB')
    icount, _, istride = struct.unpack_from('<IIH', ind_b['data'], 0)
    if istride != 4:
        return 0
    idx = np.frombuffer(ind_b['data'], '<u4', count=icount, offset=16).astype(np.int64)

    def mbuf(m):
        return struct.unpack_from('<i', m['data'], 57 + 16 * len(refs[id(m)]))[0]

    def rows(m):
        d = m['data']
        start, base_v, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
        r0 = next(r for r in refs[id(m)] if r[1] == 0)
        return idx[start:start + count] + base_v + r0[3] // r0[2]
    pairs = list(zip(meshes, fh6_meshes))
    order = sorted(range(len(pairs)), key=lambda i: (mbuf(pairs[i][0]) < 0, i))  # damage-buffered meshes first
    owner = {}  # position row -> (key, has a damage buffer, mesh name)
    split, copied, extra_idx = [], 0, []
    for i in order:
        m, f = pairs[i]
        k, mb = key(m, f), mbuf(m) >= 0
        rs = np.unique(rows(m))
        clash = [r for r in rs.tolist() if r in owner and owner[r][0] != k]
        if not clash:
            for r in rs.tolist():
                owner.setdefault(r, (k, mb, meta(m, 'Name')))
            continue
        split.append((m, rs, len(clash)))
    if not split:
        return 0
    pos = bytearray(pos_vb['data'])
    n_pos, _, pstride, pel, pfmt = struct.unpack_from('<IIHHI', pos, 0)
    streams = {sid: bytearray(b['data']) for sid, b in attr6.items()}
    for m, rs, n_clash in split:
        d = bytearray(m['data'])
        start, base_v, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
        r0 = next(r for r in refs[id(m)] if r[1] == 0)
        o0 = r0[3] // r0[2]
        r1s = [r for r in refs[id(m)] if r[1] != 0]
        # the block's start in index + base-vertex terms, where every stream it's in has room
        t = n_pos - o0
        for r in r1s:
            n_s = struct.unpack_from('<I', streams[r[0]], 0)[0]
            t = max(t, n_s - r[3] // r[2])
        k = len(rs)
        # the position stream: padded to the block, then the copies
        old = np.frombuffer(bytes(pos[16:16 + n_pos * pstride]), np.uint8).reshape(n_pos, pstride)
        new_n = t + o0 + k
        grown = np.zeros((new_n, pstride), np.uint8)
        grown[:n_pos] = old
        grown[t + o0:] = old[rs]
        n_pos = new_n
        pos = bytearray(struct.pack('<IIHHI', n_pos, n_pos * pstride, pstride, pel, pfmt) + grown.tobytes())
        for r in r1s:
            s = streams[r[0]]
            n_s, _, sstride, sel, sfmt = struct.unpack_from('<IIHHI', s, 0)
            o1 = r[3] // r[2]
            old_s = np.frombuffer(bytes(s[16:16 + n_s * sstride]), np.uint8).reshape(n_s, sstride)
            new_s = t + o1 + k
            g = np.zeros((new_s, sstride), np.uint8)
            g[:n_s] = old_s
            g[t + o1:] = old_s[rs - o0 + o1]
            streams[r[0]] = bytearray(struct.pack('<IIHHI', new_s, new_s * sstride, sstride, sel, sfmt) + g.tobytes())
        # its damage buffer, read by index + base vertex: its rows for the copies at the block's place (the buffer's
        # meshes' window is never longer than the position rows after their offset, so it ends before t)
        if mbuf(m) >= 0:
            mbb = next(b for b in out if b['tag'] == 'MBuf' and blob_id(b) == mbuf(m))
            n_m, _, mstride, mel, mfmt = struct.unpack_from('<IIHHI', mbb['data'], 0)
            old_m = np.frombuffer(mbb['data'], np.uint8, count=n_m * mstride, offset=16).reshape(n_m, mstride)
            g = np.zeros((max(t, n_m) + k, mstride), np.uint8)
            g[:n_m] = old_m
            src = rs - o0
            ok = (src >= 0) & (src < n_m)
            g[max(t, n_m) + np.nonzero(ok)[0]] = old_m[src[ok]]
            if t < n_m:
                sys.exit(f'{meta(m, "Name").decode().strip(chr(0))}: its damage buffer runs past the vertices\' end')
            mbb['data'] = struct.pack('<IIHHI', len(g), len(g) * mstride, mstride, mel, mfmt) + g.tobytes() + \
                mbb['data'][16 + n_m * mstride:]
        # its triangles, counted from the block, at the end of the index buffer
        rank = {r: j for j, r in enumerate(rs.tolist())}
        tri = idx[start:start + count] + base_v + o0
        extra_idx.append(np.array([rank[r] for r in tri.tolist()], np.int64))
        struct.pack_into('<i', d, 25, icount + sum(len(e) for e in extra_idx[:-1]))
        struct.pack_into('<i', d, 29, t)
        m['data'] = bytes(d)
        copied += k
        print(f'  shared vertices: {meta(m, "Name").decode().strip(chr(0))} gets its own {k} (it needs {n_clash} of '
              f'them otherwise than the mesh that has them)')
    pos_vb['data'] = bytes(pos)
    for sid, s in streams.items():
        attr6[sid]['data'] = bytes(s)
    allidx = np.concatenate([idx] + extra_idx).astype('<u4')
    h = bytearray(ind_b['data'][:16])
    struct.pack_into('<II', h, 0, len(allidx), len(allidx) * 4)
    ind_b['data'] = bytes(h) + allidx.tobytes()
    return copied


def fh2_layout(v, glass=False):
    """FH2's layout for an FH6 one: POSITION as it is (made float3 later), then NORMAL, TEXCOORD0-3 and
    TANGENT0-1, the set FH2's car parts use most; where FH6's has a TEXCOORD4 (its glass), TEXCOORD4 and
    TANGENT4 too: FH2's glass reads TEXCOORD1, 2 and 4 and TANGENT1 and 4 (the 2015 Mustang GT's panes have just
    those), and the GTD's panes without them weren't drawn; so a layout of glass (`glass`) has them whether FH6's
    has a TEXCOORD4 or not (glass_uv() fills them in). The flags say which there are: TEXCOORD k is bit k,
    TANGENT k bit 5 + k."""
    names = ['POSITION', 'NORMAL', 'TEXCOORD', 'TANGENT']
    pos = next(e for e in v['elems'] if v['names'][e[0]] == 'POSITION')
    uv4 = glass or any(v['names'][e[0]] == 'TEXCOORD' and e[1] == 4 for e in v['elems'])
    uvs, tans = list(range(5 if uv4 else 4)), [0, 1] + ([4] if uv4 else [])
    elems = [[0, 0, 0, pos[3], -1, 0], [1, 0, 1, 10, -1, 0]] + [[2, k, 1, 35, -1, 0] for k in uvs] + \
        [[3, k, 1, 10, -1, 0] for k in tans]
    prefix = struct.pack('<H', len(names)) + b''.join(struct.pack('<I', len(n)) + n.encode() for n in names) + \
        struct.pack('<H', len(elems))
    return {'names': names, 'elems': elems,
            'packed': [v['packed'][v['elems'].index(pos)], 9] + [46] * len(uvs) + [9] * len(tans),
            'flags': sum(1 << k for k in uvs) | sum(1 << (5 + k) for k in tans), 'prefix': prefix}


def one_position_stream(blobs):
    """An FH6 model's positions in one vertex buffer, in place on its blobs (before mesh_17()). FH6's own models have
    one (slot 0 of every mesh, each at its own offset into it) and the conversion reads it so. A mod car's can have
    more: an M4 CS mod's four windows and its wheel keep their SLOD meshes' vertices in a second position buffer, with
    attribute buffers of its own (two models written into one file). The later ones are added to the end of the
    first and their meshes' offsets into them counted from there (indices and base vertices are relative to the
    offsets, so they stay); the buffers' Ids are closed up. Returns how many buffers were joined (0: nothing to do, or
    the buffers aren't alike, and the conversion says so where it stops)."""
    meshes = [b for b in blobs if b['tag'] == 'Mesh']
    verbs = {blob_id(b): b for b in blobs if b['tag'] == 'VerB'}
    at = {}
    for m in meshes:
        d = m['data']
        if tuple(m['ver']) == (1, 12):
            p, size = 66 + 4 * struct.unpack_from('<I', d, 58)[0], 20
        elif tuple(m['ver']) == (1, 9):
            p, size = 59, 16
        elif tuple(m['ver']) == (1, 8):
            p, size = 53, 16
        else:
            return 0
        n = struct.unpack_from('<I', d, p)[0] if len(d) >= p + 4 else 0
        if not 0 < n <= 8 or len(d) < p + 4 + size * n:
            return 0
        at[id(m)] = [p + 4 + size * k for k in range(n)]
    pos = sorted({struct.unpack_from('<i', m['data'], o)[0] for m in meshes for o in at[id(m)]
                  if struct.unpack_from('<I', m['data'], o + 4)[0] == 0})
    if len(pos) < 2 or any(i not in verbs for i in pos):
        return 0
    heads = [struct.unpack_from('<IIHHI', verbs[i]['data'], 0) for i in pos]
    if any(h[2:] != heads[0][2:] or h[1] != h[0] * h[2] or len(verbs[i]['data']) != 16 + h[1] for i, h in zip(pos, heads)):
        return 0
    stride = heads[0][2]
    start, total, data = {}, 0, bytearray()
    for i, h in zip(pos, heads):
        start[i] = total
        total += h[0]
        data += verbs[i]['data'][16:]
    verbs[pos[0]]['data'] = struct.pack('<IIHHI', total, total * stride, *heads[0][2:]) + bytes(data)
    gone = {id(verbs[i]) for i in pos[1:]}
    blobs[:] = [b for b in blobs if id(b) not in gone]
    new = {old: k for k, old in enumerate(sorted(i for i in verbs if i not in pos[1:]))}
    for i in pos[1:]:
        new[i] = new[pos[0]]
    for old, b in verbs.items():
        if id(b) not in gone:
            set_blob_id(b, new[old])
    for m in meshes:
        d = bytearray(m['data'])
        for o in at[id(m)]:
            old, _, _, off = struct.unpack_from('<iIII', d, o)
            if old not in new:
                continue
            struct.pack_into('<i', d, o, new[old])
            if old in start:
                struct.pack_into('<I', d, o + 12, off + start[old] * stride)
        m['data'] = bytes(d)
    return len(pos) - 1


def read_fh6(original):
    """An FH6 model's blobs, its positions in one vertex buffer (one_position_stream())."""
    _, blobs = read_bundle(original)
    one_position_stream(blobs)
    return blobs


def structural(original):
    """What ForzaTech Studio's FH6 -> FH2 conversion makes of a model, as blobs: Mesh 1.12 -> 1.7, Modl
    1.4 -> 1.1 (its first 14 bytes), the vertex layouts FH2's; the rest as FH6 has it."""
    blobs = read_fh6(original)
    glass6 = {blob_id(b) for b in blobs if b['tag'] == 'MatI' and glass_material(fh6_material_path(b) or '')}
    glassy = set()  # the layouts of FH6's glass meshes
    for b in blobs:
        if b['tag'] == 'Mesh':
            glass = mesh_material_fh6(b) in glass6
            b['data'], b['ver'] = mesh_17(b['data'], b['ver']), (1, 7)
            if glass:
                glassy.add(struct.unpack_from('<i', b['data'], 49)[0])
    for b in blobs:
        if b['tag'] == 'Modl':
            b['data'], b['ver'] = b['data'][:14], (1, 1)
        elif b['tag'] == 'VLay':
            v = read_vlay(b['data'])
            if any(e[2] == 1 for e in v['elems']):  # a position-only layout stays as it is
                b['data'] = write_vlay(fh2_layout(v, blob_id(b) in glassy))
    return blobs


FH6_TILE_U, FH6_TILE_V = 0x19a7d8f1, 0x4a3d8375  # an FH6 MatI's UV tiling (floats; 60 on the GTD hood's grille)


def fh6_tiling(fh6_mati):
    """An FH6 MatI's UV tiling (u, v), 1 where it hasn't one."""
    out = []
    for h in (FH6_TILE_U, FH6_TILE_V):
        k = _fh6_find(fh6_mati, h)
        out.append(struct.unpack_from('<f', fh6_mati, _fh6_at(fh6_mati, k))[0] if k >= 0 else 1.0)
    return tuple(out)


def _varint(d, p):
    v = s = 0
    while True:
        b = d[p]
        p += 1
        v |= (b & 0x7f) << s
        s += 7
        if b < 0x80:
            return v, p


# A stand-in material that takes its colour from a parameter renders its library file's own colour unless the MatI
# sets one, and that colour can be anything: metalpainted_metalic_001's is a deep blue (0.011, 0.025, 0.328), which
# every stock car that uses it sets over (the RX-7's rims, FH6's powder-coated metal, came out blue). So FH6's
# colour is carried onto such stand-ins:
#  - FH2's wheel materials (wheelmaterials/*) take theirs from parameter c0cb2820, the same hash FH6's wheel paint
#    sets in its MatIs (the RX-7's inner rim 0.013): FH6's wheel colour, or its painted colour (53a946b6);
#  - metalpainted_metalic_001 from c017a27e and ef5cce09 (stock cars set both, mostly alike): FH6's painted colour,
#    a plain light grey where its MatI sets none (FH6's powder-coat has no colour of its own: a bare light metal).
PAINT6, WHEEL_COLOUR = 0x53a946b6, 0xc0cb2820
METALLIC_BASE, METALLIC_SECOND = 0xc017a27e, 0xef5cce09
NEEDLE_COLOUR = 0x21ec1e4d  # a gauge needle's colour, the same parameter in both games
NEEDLE_DAY2 = zlib.crc32(b'DiffuseColorColorParam') & 0xffffffff          # FH2's needle with its lamp off
NEEDLE_DAY6 = zlib.crc32(b'BaseColor_OverrideColorParam') & 0xffffffff    # FH6's
NEEDLE_DAY_ON6 = zlib.crc32(b'BaseColorOverrideSwitchBool') & 0xffffffff
FLAKE6, COVERAGE6 = 0x38b56360, 0x604ba06b  # FH6 car paint's flake colour and its coverage (fh6_colours.py)


def paint_seen(fh6_mati):
    """The one colour FH2's car paint takes for an FH6 car paint MatI that sets its flake (colour and coverage), or
    None. FH2 keeps a paint's look in PaintColor alone; FH6 splits it into a base and a flake over it (the F12tdf's
    silver rims: a dark blue-grey base under a light flake on 70%, which came out near black as the base alone).
    Fitted on the 473 factory paints both games share (FH6 kept FH2's preview colour): FH2's colour = 1.14 base
    (1 - coverage) + 1.814 flake coverage, median error 0.035 to 0.072 by coverage, the base alone 0.046 to 0.188."""
    base, flake, k = _fh6_float4(fh6_mati, WHEEL_COLOUR), _fh6_float4(fh6_mati, FLAKE6), _fh6_find(fh6_mati, COVERAGE6)
    if not base or not flake or k < 0:
        return None
    cov = struct.unpack_from('<f', fh6_mati, _fh6_at(fh6_mati, k))[0]
    return tuple(min(1.0, 1.14 * b * (1 - cov) + 1.814 * f * cov) for b, f in zip(base[:3], flake[:3]))


def carry_colour(mount, fh6_mati, bl, given=None):
    """Sets FH6's colour on a stand-in MatI blob whose material takes one (see above); what it did, or None.
    `given`: the colour to give it (r, g, b) where the FH6 MatI has none of its own (--param <MatI>=@colour:...)."""
    p2 = material_path(bl) or ''
    lib = library_mtpr(mount, p2)
    if not lib:
        return None

    def kind(h):
        k = lib.find(b'\x02\x00' + struct.pack('<I', h))
        return lib[k + 6] if k >= 0 else None
    if kind(NEEDLE_COLOUR) in (0, 1):  # a lamp or needle in the gauge needle material: FH6's colour for it
        c = _fh6_float4(fh6_mati, NEEDLE_COLOUR)
        k = fh6_mati.find(b'\x02\x00' + struct.pack('<I', NEEDLE_COLOUR))  # a mod car's MatI: the older record
        if not c and k >= 0 and fh6_mati[k + 6] in (0, 1):
            c = struct.unpack_from('<4f', fh6_mati, k + 7)
        day = ''
        if os.environ.get('FH2_FH6_LABELS', '1').strip() != '0' and b'gaugeneedle' in fh6_mati.lower() \
                and kind(NEEDLE_DAY2) in (0, 1):
            # the needle by day: FH6's flat colour (its material has the override on), else its white picture, at
            # FH2's ceiling for a white picture. The stand-in's own is a grey whatever FH6's needle is
            b = _fh6_float4(fh6_mati, NEEDLE_DAY6)
            ks = _fh6_find(fh6_mati, NEEDLE_DAY_ON6)
            if not b or (ks >= 0 and fh6_mati[_fh6_at(fh6_mati, ks)] == 0):
                b = (0.75, 0.75, 0.75)
            bl['data'] = mati_set(bl['data'], NEEDLE_DAY2, (b[0], b[1], b[2], 1.0), kind(NEEDLE_DAY2))
            day = f'its colour by day FH6\'s {tuple(round(x, 3) for x in b[:3])}'
        if not c:
            return day or None
        bl['data'] = mati_set(bl['data'], NEEDLE_COLOUR, (c[0], c[1], c[2], 1.0), kind(NEEDLE_COLOUR))
        return f'its colour FH6\'s {tuple(round(x, 3) for x in c[:3])}' + ('; ' + day if day else '')
    fin = None if given else _FINISH.get(mati_key(fh6_mati))
    if fin and '/wheelmaterials/' in p2 and kind(WHEEL_COLOUR) in (0, 1) and all(
            kind(zlib.crc32(n.encode()) & 0xffffffff) is not None or n == 'PaintFinishColorParam' for n, _ in fin):
        # FH6's whole paint (fh2_paint.wheel_options()): base, flake and clear coat, not its colour alone
        for n, nums in fin:
            h = FINISH_PARAM if n == 'PaintFinishColorParam' else zlib.crc32(n.encode()) & 0xffffffff
            k = kind(h)
            k = (1 if len(nums) == 4 else 3 if n.endswith('Bool') else 2) if k is None else k
            bl['data'] = mati_set(bl['data'], h, tuple(int(x) for x in nums) if k in (3, 4) else nums, k)
        d = dict(fin)
        return ('its paint FH6\'s own: flake ' + ', '.join(f'{x:.3f}' for x in d['PaintColorColorParam'][:3]) +
                f' on {d["FlakeAmount_floatVal"][0]:.2f} at gloss {d["FlakeGloss_floatVal"][0]:.2f}, coat gloss '
                f'{d["PaintFinishColorParam"][0]:.2f} x {d["PaintFinishColorParam"][1]:.2f}')
    if '/wheelmaterials/' in p2 and kind(WHEEL_COLOUR) in (0, 1):
        seen = None if given else paint_seen(fh6_mati)
        c = given or seen or _fh6_float4(fh6_mati, WHEEL_COLOUR) or _fh6_float4(fh6_mati, PAINT6)
        if not c:
            return None
        bl['data'] = mati_set(bl['data'], WHEEL_COLOUR, (c[0], c[1], c[2], 1.0), kind(WHEEL_COLOUR))
        return f'its colour FH6\'s {tuple(round(x, 3) for x in c[:3])}' + (' (base and flake as one)' if seen else '')
    if p2.endswith('/metalpainted_metalic_001.materialbin') and kind(METALLIC_BASE) in (0, 1):
        c6 = given or _fh6_float4(fh6_mati, PAINT6)
        c = c6 or (0.5, 0.5, 0.5, 1.0)
        for h in (METALLIC_BASE, METALLIC_SECOND):
            if kind(h) in (0, 1):
                bl['data'] = mati_set(bl['data'], h, (c[0], c[1], c[2], 1.0), kind(h))
        return (f'its colour FH6\'s {tuple(round(x, 3) for x in c[:3])}' if c6 else
                'a plain light grey (FH6 sets it no colour; the material\'s own is blue)')
    return None


def carry_tint(mount, fh6p, fh6_mati, bl):
    """Sets FH6's glass tint on a stand-in MatI blob whose material takes one, where it differs; what it did, or
    None. The tint (0x1925d9bf) is the same parameter in both games: on the lamp glass of the 166 cars both have,
    every lens both set it on has the same value (0.352, 0.127, 0.07: the smoked ones, FH2's gls_smoked_001's own).
    A stand-in copied from a stock car has that car's, or none: the Camaro ZL1 1LE's smoked inner tail lamp glass
    (0.352) came out clear. Red and amber lenses have a material of their own (lens_tint())."""
    if _GLASS.get(mati_key(fh6_mati)):
        return carry_glass(mount, bl, _GLASS[mati_key(fh6_mati)])  # all of FH6's glass, not its tint alone
    lib = library_mtpr(mount, material_path(bl) or '') or b''
    k = lib.find(_param(TINT6, 1))
    if k < 0:
        k = lib.find(_param(TINT6, 0))
    c = glass_tint(fh6_mati) if glass_material(fh6p) else None
    if k < 0 or not c or lens_tint(fh6_mati):
        return None
    own = next(b['data'] for b in read_bundle(bl['data'])[1] if b['tag'] == 'MTPR')
    j = max(own.find(_param(TINT6, 1)), own.find(_param(TINT6, 0)))
    now = struct.unpack_from('<3f', own if j >= 0 else lib, (j if j >= 0 else k) + 7)
    if max(abs(a - b) for a, b in zip(now, c)) < 0.01:
        return None
    bl['data'] = mati_set(bl['data'], TINT6, (c[0], c[1], c[2], 1.0), lib[k + 6])
    return f'its tint FH6\'s {tuple(round(x, 3) for x in c[:3])} (it was {tuple(round(x, 3) for x in now)})'


# FH6 colours a part in its MatI: car_standard's base colour is saturate(tint x multiplier x its base picture), kept
# off the metal or off the rest by the tint mode (fh6_car.surface_options() works it out, and whether the surface is
# metal, and gives it by the MatI's CRC-32: --surface). A stand-in is a stock FH2 MatI with no overrides, so it was
# its library material's own colour whatever FH6's: a cream plastic came out black (blkplastic_*), a gold anodised
# metal grey (gunmetal_rgh_001), a grey painted metal red (metalpainted_001's own colour). FH2 colours the same way:
#  - its plastics, paints, leathers and fabrics (the ch2diffnormgloss shaders) by DiffuseColorA, which stock cars set
#    in the MatI; the black and the coloured ones differ by that alone (blkplastic_lgl and plastic_smooth_colored,
#    blkpaint and metalpainted_001). On the cars both games have, FH6's tint is FH2's DiffuseColorA unchanged where
#    FH6's base picture is its flat grey (0.521 linear: plastic and painted metal, dozens of parts alike), so
#    DiffuseColorA = FH6's base colour / 0.521. A material that blends two colours (CH2DiffuseLERPSwitchBool: the
#    carpets) gets both;
#  - its metals (the m_ch2normgloss shaders) by F0aVector4 (brass_satin is gunmetal's shader with a brass F0a):
#    FH6's base colour as it is, and only for a metal FH6 tints (anodised: tint mode 1, 0).
# A dielectric stand-in for an FH6 metal, or a metal one for a dielectric, keeps its own look.
DIFFUSE_A, DIFFUSE_B, DIFFUSE_LERP, F0_A = 0xef5cce09, 0x76bea808, 0x6fa53b68, 0x1f9b6488
NEUTRAL6, BLACK2 = 0.521, 0.007  # FH6's flat grey base picture (linear); the black FH2's blk* materials have
# FH2's white: the brightest its own cars make a part. On cars both games have, FH6's whites that reach 1.0 (a tint of
# 0.9 times a multiplier of 3 to 5) are 0.4 to 0.716 in FH2, and an FH6 part left untinted (a mod's white-painted
# cabin) came out 0.988, glaring in the cockpit view
WHITE2 = 0.716
# FH2's stitching (interiorengine/stitch_NNN, the int_ch1diffnormglossalpha shader) is coloured by DiffTintColorParam
# where it has a thread picture (CH1DiffColTextureSwitchBool) and by DiffuseColorGroupColorParam where it hasn't; stock
# cars set one or the other in the MatI, the same few values in both (0.007 black, 0.0513 grey, 0.1683, 0, 0 red,
# 0.7529 white, the brightest). FH6's is its tint, so both are set to it; a stand-in was its material's own (black, or
# stitch_010's red whatever the car's).
STITCH2 = re.compile(r'/stitch_\d+\.materialbin$')
STITCH_TINT, STITCH_GROUP, STITCH_WHITE2 = 0x1f3eb7a9, 0xf51639be, 0.7529
# FH2's gloss: every one of its car shaders takes GlossA_floatVal (or, with a gloss map, GlossB to GlossA by the
# map) and lights with a Blinn-Phong power of 8 x 2^(13.684211 x gloss) (their compiled code: "mad g, 13.684211, 1;
# exp; mul 4"). FH6's roughness r (its RoughMetalAO picture's red plus the MatI's Roughness_Shift) is a GGX one, whose
# highlight is as wide as a power of 2 / r^4 - 2, so gloss = log2((2 / r^4 - 2) / 8) / 13.684211
# (fh6_car.surface_options() works it out). It fits the parts both games have whose FH6 roughness is the library's own:
# rubber 0.50 -> 0.14 (FH2's rubbertrim 0.146), painted metal 0.25 -> 0.44 (metalpainted_001 0.45), leather 0.45 ->
# 0.19 (FH2's 0.10 to 0.41). A stand-in had its material's own gloss whatever the part's: FH6 sets the shift on most
# parts (-0.6 to +1), so one plastic is matt on a dashboard and glossy on a switch.
GLOSS_A, GLOSS_B, GLOSS_STEP = 0x52e99da3, 0xb9de26a0, 0.04
# FH2 never sets a metal's gloss in a MatI (aluminum_satin is 0.45 on all 1,307 of its own): a metal's shine is its
# material's (aluminum_rgh 0.19, satin 0.45, polishedsatin 0.75, polished 0.9, chrome 1.0). The metal stand-ins have
# chromium's reflectance (F0 0.55), as chrome has, and FH2 gives that more than 0.75 only in chrome materials. FH6's
# polished metal (roughness under 0.07: the E46 M3's lips, hub and inner rims, its Roughness_Shift -0.3) came out
# 1.0 on aluminum_satin, FH2's chrome (2026-12-11). So a metal stand-in gets at most 0.75, or its own gloss where
# that is more (a chrome stand-in keeps its 1.0).
METAL_GLOSS2 = 0.75


def mati_key(data):
    """A MatI's data as a --surface key, for the MatIs CRC-32 doesn't tell apart: FH5's and FH6's MatIs that differ
    only in a parameter's value often have one CRC-32 (a fifth of the distinct MatIs of FH5's cars share theirs with
    another of the same car: the 918's green and grey plastic_smooth_colored, one material and two colours). The key
    is the first 16 hex digits of the data's SHA-1 with a 1 before them, so it is never a CRC-32's number;
    --surface takes either (int(key, 16)), and convert() looks a MatI up by this first."""
    return int('1' + hashlib.sha1(data).hexdigest()[:16], 16)


def carry_surface(mount, bl, surface):
    """Sets FH6's surface (its colour (r, g, b) or None, whether it's metal, its gloss as FH2 counts it or None:
    fh6_car.surface_options()) on a stand-in MatI blob whose material takes them (see above and below), where they
    differ; what it did, or None."""
    p2 = material_path(bl) or ''
    lib = library_mtpr(mount, p2) or b''
    shader = (library_material(mount, p2) or b'').lower()
    own = next((b['data'] for b in read_bundle(bl['data'])[1] if b['tag'] == 'MTPR'), b'')

    def now(h):
        """(the parameter's values as the MatI has them or else its material, its type), or (None, None)."""
        for d in (own, lib):
            for kind in (0, 1, 2, 3):
                k = d.find(_param(h, kind))
                if k >= 0:
                    return struct.unpack_from({2: '<f', 3: '<i'}.get(kind, '<4f'), d, k + 7), kind
        return None, None
    colour, metal, gloss = surface
    done = []
    if colour and STITCH2.search(p2) and b'ch1diffnormglossalpha' in shader:
        c = tuple(min(STITCH_WHITE2, max(BLACK2, x)) for x in colour)
        for h in (STITCH_TINT, STITCH_GROUP):
            was, kind = now(h)
            if was is not None and kind in (0, 1) and max(abs(x - y) for x, y in zip(was, c)) >= 0.01:
                bl['data'] = mati_set(bl['data'], h, c + (was[3],), kind)
                if not done:
                    done.append(f'its thread FH6\'s colour {tuple(round(x, 3) for x in c)} '
                                f'(it was {tuple(round(x, 3) for x in was[:3])})')
    elif colour and b'ch2diffnormgloss' in shader and not metal:
        r, g, b = colour
        was, kind = now(DIFFUSE_A)
        c = tuple(min(1.0, max(0.0, x / NEUTRAL6)) for x in (r, g, b))
        if max(c) < BLACK2:  # blacker than any stock material (a mod car's carpet tinted 0, 0, 0): FH2's black
            c = (BLACK2,) * 3
        lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        if lum > WHITE2:  # brighter than any stock one: as bright as FH2's white, its hue kept
            c = tuple(x * WHITE2 / lum for x in c)
        if was is not None and kind in (0, 1) and max(abs(x - y) for x, y in zip(was, c)) >= 0.01:
            bl['data'] = mati_set(bl['data'], DIFFUSE_A, c + (was[3],), kind)
            both, (second, kind_b) = now(DIFFUSE_LERP)[0], now(DIFFUSE_B)
            if both and both[0] and second is not None:
                bl['data'] = mati_set(bl['data'], DIFFUSE_B, c + (second[3],), kind_b)
            done.append(f'its colour FH6\'s {tuple(round(x, 3) for x in c)} (it was {tuple(round(x, 3) for x in was[:3])})' +
                        (', both of its two' if both and both[0] and second is not None else ''))
    elif colour and b'm_ch2normgloss' in shader and metal:
        was, kind = now(F0_A)
        c = tuple(min(1.0, max(0.0, x)) for x in colour)
        if was is not None and kind in (0, 1) and max(abs(x - y) for x, y in zip(was, c)) >= 0.01:
            bl['data'] = mati_set(bl['data'], F0_A, c + (was[3],), kind)
            done.append(f'its metal FH6\'s {tuple(round(x, 3) for x in c)} (it was {tuple(round(x, 3) for x in was[:3])})')
    if gloss is not None and b'normgloss' in shader:
        (a, kind_a), (second, kind_b) = now(GLOSS_A), now(GLOSS_B)
        if a is not None and kind_a == 2 and b'm_ch2normgloss' in shader:
            gloss = min(gloss, max(METAL_GLOSS2, a[0]))  # a metal (see METAL_GLOSS2)
        if a is not None and kind_a == 2 and abs(a[0] - gloss) >= GLOSS_STEP:
            bl['data'] = mati_set(bl['data'], GLOSS_A, (gloss,), 2)
            if second is not None and kind_b == 2 and a[0] > 0.01:  # its other gloss, where a gloss map blends the two
                bl['data'] = mati_set(bl['data'], GLOSS_B, (min(1.0, second[0] * gloss / a[0]),), 2)
            done.append(f'its gloss FH6\'s {gloss:.3f} (it was {a[0]:.3f})')
    return '; '.join(done) or None


# A lamp lens's pattern. FH6's lenses (glass/glass_detailed and glass_detailed_ch1, reflector/reflector*) set their
# pattern in the MatI: a normal picture of FH6's library (BackNormal_Texture: reflector_wave_normal, squares_normal,
# ridges_002_nrml...) and how often it repeats (U_Tiling, V_Tiling: 1 to 100). FH2's patterned glasses have the
# same in their library files, one file a pattern (gls_ridgesch1_003: lgt_ridges_001 five times each way), and a
# stand-in copied plain from a stock car draws that file's pattern on every lens: the 911 GT3 RS's lenses all came
# out ridged five times across. But FH2's shaders take the pattern as parameters too, and FH6's pattern pictures
# are FH2's own remade: on the 1,996 lenses of the cars both games have, each FH6 picture goes with one FH2 library
# picture (reflector_wave_normal with lgt_ridges_001 on 322 of 340, squares_normal with lgt_pattern_002 on 166 of
# 184; fh6_lens_patterns.csv, 124 pictures), which has an opacity picture that goes with it (lgt_ridges_001_opac on
# 444 of 452). So the stand-in's MatI is set FH2's pictures for FH6's (fh6_car.lens_options() looks them up), and:
#  - glm_ch1bumpglass (gls_ridgesch1_NNN, gls_patternch1_NNN; FH6's glass_detailed_ch1, the first UV set in both): its
#    two tilings (0x7495f9ac and 0xdab40cea, two floats each, alike in every library file) FH6's U and V. On the
#    shared cars they are FH6's own numbers on 989 of 1,408 such lenses;
#  - glm_ch2bumpch1mask (gls_patternch2_NNN; FH6's glass_detailed, the second UV set in both): uTile and vTile FH6's
#    U and V, CH2UVRotation FH6's UV_Orientation. The shared cars' numbers differ here (their second UV sets were
#    laid out anew for FH6), but a converted model's UVs are FH6's, so FH6's numbers are the ones that fit them.
# The pattern's depth stays the stand-in's (FH6's BackNormal_Intensity 1.5 and 2.0 both sit with FH2 heights from
# 0.2 to 100: no rule in it). A red or amber lens with a pattern keeps the patterned glass, in FH2's own red or
# amber (gls_red's and gls_amber's colours: FH2's patterned red lenses are 0.578, 0.002, 0.002 where FH6's are
# 0.305 or 0.871), where it was plain coloured glass with no pattern; other tints are FH6's own (carry_tint(); the
# second UV set's shader takes it as DiffuseColorColorParam, red on 57 of its 86 red lenses of the shared cars).
# A reflector (FH6's reflector/reflector*: car_reflector) is opaque, with a colour of its own, BaseColorColorParam
# (red where neither its MatI nor its material sets one), and a pattern its shader tiles over the second UV set
# whichever of its two materials it is (the shader has no UV switch): on the reflectors of the cars both games
# have, FH6's cube picture comes to 9 to 60 repeats a metre over the second set (11 on most) and 26 to 1,634 over
# the first, whose density is anything. FH2's own reflector (basematerials/reflector_001: clc_metalch2normalch1mask)
# is the same thing, a coloured metal whose NormalTexture is tiled over the second UV set by the two floats
# 0x730f2086: its library picture has 2 cubes across and tiles 100 times, 400 cubes a metre, where FH6's has 26
# across and tiles 5 to 8 times, 260 to 416. So a patterned reflector's stand-in is that one (fh6_car.lens_options()
# names it), with FH6's own picture and FH6's own tiling, which fit as they are because a converted model's UVs are
# FH6's; and its colour FH2's red or amber for a red or amber one (its stock MatIs': 0.578, 0.002, 0 and 0.624,
# 0.178, 0), FH6's own colour for another. FH2's reflector has no turn (FH6's UV_Orientation: 0 on 758 of its 812
# reflector MatIs), so fh6_car.py makes the picture itself turned for a quarter turn or more (lens_options()) and
# another angle lies as it is drawn. FH2's carbon fibre is on the same shader (its weave over the second UV set),
# so a stand-in on it is taken for a reflector's only where the option gives a reflector's colour. On a stand-in
# that is a patterned glass (a reflector with no pattern, or one named so by hand) the colour is given as a
# lens's is and the tiling left the stand-in's.
LENS_SHADERS = {b'glm_ch1bumpglass': 'ch1', b'glm_ch2bumpch1mask': 'ch2'}
LENS_NORMAL = {'ch1': 0xc8c811ce, 'ch2': 0x8c658791}  # CH1NormalMapTexture, NormalTexture
LENS_ALPHA = 0x57d9d49e  # AlphaTexture, the pattern's opacity
LENS_TILE_CH1 = (0x7495f9ac, 0xdab40cea)
LENS_U, LENS_V, LENS_TURN, LENS_COLOUR_CH2 = 0xb0b8947e, 0xccd9b1a5, 0x29ab8dd6, 0x63040d89
REFLECTOR = 'basematerials/reflector_001.materialbin'  # FH2's own reflector, from _library/materials/ on
REFLECTOR_SHADER, REFLECTOR_TILE, REFLECTOR_COLOUR = b'clc_metalch2normalch1mask', 0x730f2086, 0x57c321a6  # ColorColorParam
REFLECTOR_TINTS = {'red': (0.57758, 0.00152, 0.0), 'amber': (0.62396, 0.17789, 0.0)}


def lens_shader(mount, path):
    """'ch1' or 'ch2' for an FH2 material on one of the patterned glass shaders, else None."""
    shader = (library_material(mount, path) or b'').lower()
    return next((v for k, v in LENS_SHADERS.items() if k in shader), None)


# FH6's surface pattern on a stand-in (fh2_patterns.py has why): its grain as the normal picture behind
# CH2NormalMapSwitchBool, its tiling and strength, and its roughness picture as the gloss picture blending GlossB to
# GlossA behind CH2GlossMaskSwitchBool. On FH2's plastic and metal shaders of the second UV set alone.
PATTERN_NORMAL, PATTERN_GLOSS = 0x8c658791, 0x7e4a41e1  # NormalTexture, GlossTexture
PATTERN_NORMAL_ON, PATTERN_GLOSS_ON, PATTERN_F0_MASK = (zlib.crc32(n) & 0xffffffff for n in (
    b'CH2NormalMapSwitchBool', b'CH2GlossMaskSwitchBool', b'CH2F0MaskSwitchBool'))
PATTERN_U, PATTERN_V, PATTERN_STRENGTH = (zlib.crc32(n) & 0xffffffff for n in (b'uTile_floatVal', b'vTile_floatVal', b'NormalHeightScale'))
assert zlib.crc32(b'NormalTexture') & 0xffffffff == PATTERN_NORMAL and zlib.crc32(b'GlossTexture') & 0xffffffff == PATTERN_GLOSS


CARBON2 = (b'clc_metalch2normalch1mask', b'car_cf_interior')  # FH2's carbon shaders (and the int_ twin of the first)
CARBON_COAT2, CARBON_COLOUR2, CARBON_TILING2, CARBON_GLOSS2 = 0x0b379e68, 0x57c321a6, 0x730f2086, 0x52e99da3
CARBON_TOKSVIG2 = 0.77  # car_cf_interior lowers GlossA by its normal picture's own roughness: carbonfiber_002_nrml's


def carry_carbon(mount, bl, carbon):
    """Sets FH6's carbon (--carbon: ((coat weight, coat gloss), the base's gloss, (u, v) or None, the tint against
    FH6's default): fh2_carbon.options()) on a stand-in MatI blob whose material is on one of FH2's carbon shaders;
    what it did, or None."""
    p2 = material_path(bl) or ''
    shader = (library_material(mount, p2) or b'').lower()
    if not carbon or not any(s in shader for s in CARBON2):
        return None
    lib = library_mtpr(mount, p2) or b''

    def now(h, n, default):
        own = next((b['data'] for b in read_bundle(bl['data'])[1] if b['tag'] == 'MTPR'), b'')
        for d in (own, lib):
            for kind in (0, 1, 2, 11):
                k = d.find(b'\x02\x00' + struct.pack('<I', h) + bytes([kind]))
                if k >= 0:
                    return struct.unpack_from(f'<{n}f', d, k + 7)
        return default
    coat, base, tiling, rel = carbon
    c = now(CARBON_COAT2, 4, (0.57758, 1.0, 1.0, 0.0))
    d = mati_set(bl['data'], CARBON_COAT2, (coat[0], coat[1], c[2], c[3]), 1)
    if b'car_cf_interior' in shader:
        base = min(1.0, base / CARBON_TOKSVIG2)
    d = mati_set(d, CARBON_GLOSS2, (base,), 2)
    said = f'its carbon FH6\'s: coat {coat[0]:.2f} at gloss {coat[1]:.2f} (it was {c[0]:.2f} at {c[1]:.2f}), base gloss {base:.2f}'
    if tiling:
        t = now(CARBON_TILING2, 2, (50.0, 50.0))
        d = mati_set(d, CARBON_TILING2, tuple(tiling), 11)
        said += f', weave {tiling[0]:.4g} x {tiling[1]:.4g} (it was {t[0]:.4g} x {t[1]:.4g})'
    if max(abs(x - 1.0) for x in rel) > 0.1:
        col = now(CARBON_COLOUR2, 4, (0.35153, 0.35153, 0.35153, 0.0))
        new = tuple(min(1.0, col[i] * rel[i]) for i in range(3))
        d = mati_set(d, CARBON_COLOUR2, new + (col[3],), 1)
        said += ', tint ' + ', '.join(f'{x:.3f}' for x in new)
    bl['data'] = d
    return said


WOOD2 = b'clc_ch2difnormch1normmask'  # FH2's wood shader (wood_001 to wood_006), with or without int_
_WOOD = {}                  # {an FH6 MatI's key: carry_wood()'s values}: --wood


def carry_wood(mount, bl, wood):
    """Sets FH6's wood (--wood: (colour picture, normal picture, 'flat' or '-', (u, v), the relief's strength,
    gloss): fh2_patterns.wood_options()) on a stand-in MatI blob whose material is on FH2's wood shader; what it
    did, or None. The coat is the wood's one highlight (FH6's has no lacquer; FH2's coat can't be turned off)."""
    if not wood or WOOD2 not in (library_material(mount, material_path(bl) or '') or b'').lower():
        return None
    diff, normal, tile, strength, gloss = wood
    d = mati_texture(bl['data'], zlib.crc32(b'CH2DiffuseTexture') & 0xffffffff, diff)
    d = mati_set(mati_set(d, 'CH2DiffuseSwitchBool', (1,), 3), 'CH1MaskSwitchBool', (0,), 3)
    d = mati_set(mati_set(d, 'CH2_uTile_floatVal', (tile[0],), 2), 'CH2_vTile_floatVal', (tile[1],), 2)
    d = mati_set(mati_set(d, 'F0aVector4', (0.0, 0.0, 0.0, 1.0), 0), 'GlossA_floatVal', (0.0,), 2)
    d = mati_set(mati_set(d, 'ClearCoatGloss_floatVal', (gloss,), 2), 'CH2ClearCoatNormalSwitchBool', (0,), 3)
    said = f'its wood FH6\'s: {diff.split(chr(92))[-1].split("_diff_")[0]} x {tile[0]:g}, {tile[1]:g} at gloss {gloss:.2f}'
    if normal == 'flat':
        d = mati_set(d, 'CH2NormalHeightScale', (0.0,), 2)
    elif normal != '-':
        d = mati_texture(d, zlib.crc32(b'CH2NormalTexture') & 0xffffffff, normal)
        d = mati_set(d, 'CH2NormalHeightScale', (strength,), 2)
        said += ', its own relief'
    bl['data'] = d
    return said


def carry_pattern(mount, bl, pattern):
    """Sets FH6's pattern (--pattern: (FH2's normal picture, 'flat' or '-', its gloss picture or '-', (u, v), the
    grain's strength, GlossA or None, GlossB or None): fh2_patterns.options()) on a stand-in MatI blob whose material
    is on one of FH2's plastic or metal shaders of the second UV set; what it did, or None."""
    p2 = material_path(bl) or ''
    shader = (library_material(mount, p2) or b'').lower()
    metal = b'm_ch2normgloss' in shader
    if not pattern or not (metal or b'ch2diffnormgloss' in shader):
        return None
    lib = library_mtpr(mount, p2) or b''

    def now(h, kinds=(2, 3)):
        own = next((b['data'] for b in read_bundle(bl['data'])[1] if b['tag'] == 'MTPR'), b'')
        for d in (own, lib):
            for kind in kinds:
                k = d.find(_param(h, kind))
                if k >= 0:
                    return struct.unpack_from({2: '<f', 3: '<i'}[kind], d, k + 7)[0]
        return None
    normal, gloss_pic, tile, strength, ga, gb = pattern
    done = []
    if normal == 'flat':
        if now(PATTERN_NORMAL_ON):
            bl['data'] = mati_set(bl['data'], PATTERN_NORMAL_ON, (0,), 3)
        done.append('no grain (FH6\'s is flat)')
    elif normal != '-':
        d = mati_set(mati_texture(bl['data'], PATTERN_NORMAL, normal), PATTERN_NORMAL_ON, (1,), 3)
        bl['data'] = mati_set(d, PATTERN_STRENGTH, (strength,), 2)
        done.append(f'FH6\'s grain {normal.split(chr(92))[-1].split("_nrml_")[0]} at strength {strength:g}')
    if metal and now(PATTERN_F0_MASK) and gloss_pic != '-':
        # this metal reads the gloss picture as its two metals' mask too: its own picture stays, with one gloss
        gloss_pic, ga, gb = '-', (ga + gb) / 2, None
    if ga is not None:
        if metal:
            cap = max(METAL_GLOSS2, now(GLOSS_A, (2,)) or 0.0)  # a metal (see METAL_GLOSS2)
            ga, gb = min(ga, cap), (min(gb, cap) if gb is not None else None)
        if gloss_pic != '-' and gb is not None:
            d = mati_set(mati_texture(bl['data'], PATTERN_GLOSS, gloss_pic), PATTERN_GLOSS_ON, (1,), 3)
            bl['data'] = mati_set(mati_set(d, GLOSS_A, (ga,), 2), GLOSS_B, (gb,), 2)
            done.append(f'FH6\'s gloss picture, {gb:.3f} to {ga:.3f}')
        else:
            d = bl['data']
            if now(PATTERN_GLOSS_ON) and not (metal and now(PATTERN_F0_MASK)):
                d = mati_set(d, PATTERN_GLOSS_ON, (0,), 3)
            bl['data'] = mati_set(d, GLOSS_A, (ga,), 2)
            done.append(f'one gloss, FH6\'s {ga:.3f}')
    if normal not in ('-', 'flat') or (gloss_pic != '-' and gb is not None):
        bl['data'] = mati_set(mati_set(bl['data'], PATTERN_U, tile[:1], 2), PATTERN_V, tile[1:], 2)
        done.append(f'{tile[0]:g} by {tile[1]:g} over the second UV set')
    return ('its pattern: ' + ', '.join(done)) if done else None


# FH6's glass on FH2's (fh2_glass.py: --glass). A window (FH2's car_windsheild) takes FH6's colour, scaled by what
# FH6's faces pass against FH2's one; a lamp glass takes that, FH6's opacity as OpacityA, and the brightness of its
# own body colour (OpacityColorMultiply) at FH6's level
# How strongly lamp glass shows its own colour (FH2's OpacityColorMultiply). FH6 lights that share of a lens as a
# matt surface at full strength; FH2's shade is far brighter against its sun than FH6's, so at FH6's strength a
# 20 % lens is grey in shade where FH6's stays dark (two FH6 photographs of the Temerario's tail lamps, sun and
# shade, 2026-12-15). FH2's own lamp glass has 0.25, which gives FH6's look in both: dark in shade, pale in sun.
GLASS_HAZE2 = 0.25
GLASS_LAMP2 = (b'gls_ch2glossopacityemissive', b'gls_ch1glossopacityemissive', b'glm_ch1bumpglass')
_GLASS = {}
_FINISH = {}                # {an FH6 MatI's key: ((FH2 paint parameter, its numbers), ...)}: --finish
_CARBON = {}                # {an FH6 MatI's key: carry_carbon()'s values}: --carbon
FINISH_PARAM = 0x3fa9f5c9   # PaintFinishColorParam: the clear coat's gloss (red) and amount (green)


def carry_glass(mount, bl, glass):
    """Sets FH6's glass (--glass: (its colour, its opacity, what its faces pass head on)) on a stand-in MatI blob
    whose material is FH2's window glass or one of its lamp glasses; what it did, or None."""
    if not glass:
        return None
    colour, opacity, through, facets = glass
    p2 = material_path(bl) or ''
    shader = (library_material(mount, p2) or b'').lower()
    window = b'car_windsheild' in shader and b'car_windsheild_interior' not in shader
    if not window and not any(s in shader for s in GLASS_LAMP2):
        return None
    k = through / 0.96 * ((1.0 - opacity) if window else 1.0)
    c = tuple(round(min(1.0, max(0.0, x) * k), 5) for x in colour)
    d = mati_set(bl['data'], TINT6, (c[0], c[1], c[2], 1.0), library_kind(mount, p2, 'GlassColorColorParam') or 1)
    done = f'its glass FH6\'s: colour {tuple(round(x, 3) for x in c)}'
    if not window:
        d = mati_set(mati_set(d, 'OpacityA_floatVal', (opacity,), 2), 'OpacityColorMultiply_floatVal', (GLASS_HAZE2,), 2)
        done += f', opacity {opacity:g}'
        if b'gls_ch1glossopacityemissive' in shader or b'glm_ch1bumpglass' in shader:
            # the opacity where these shaders' opacity picture is white (a lens's ridges; FH2's own is 0.9)
            d = mati_set(d, 'OpacityB_floatVal', (facets,), 2)
            done += f' ({facets:g} on its pattern\'s facets)' if facets != opacity else ''
    bl['data'] = d
    return done


def carry_reflector(bl, lens):
    """carry_lens() for a reflector (a lens with a colour) whose stand-in is FH2's own reflector metal: its normal
    picture, its tiling over the second UV set and its colour; what it did."""
    normal, _, tile, turn, colour = lens
    d, done = bl['data'], 'its pattern left as it is'
    if normal != '-':
        d = mati_texture(d, LENS_NORMAL['ch2'], normal)
        done = f'its pattern {normal.split(chr(92))[-1].split("_nrml_")[0]} (FH6\'s own)'
    if tile:
        d = mati_set(d, REFLECTOR_TILE, tile, 11)
        done += f', {tile[0]:g} by {tile[1]:g} over the second UV set'
        done += f' (FH6 turns it {turn:g}, which FH2\'s reflector can\'t)' if turn else ''
    tint = tint_name(*colour[:3])
    c = REFLECTOR_TINTS.get(tint, colour)
    bl['data'] = mati_set(d, REFLECTOR_COLOUR, (c[0], c[1], c[2], 1.0), 1)
    return done + f', its colour {tuple(round(x, 3) for x in c[:3])}' + (f' (FH2\'s {tint})' if tint else ' (FH6\'s colour)')


def carry_lens(mount, fh6_mati, bl, lens):
    """Sets FH6's lens pattern (--lens: (FH2's normal picture or - to leave the pattern, its opacity picture, (u, v)
    or None to leave the tiling, turn, a reflector's colour or None)) on a stand-in MatI blob whose material is one of
    FH2's patterned glasses, or for a reflector FH2's own reflector metal (carry_reflector()); what it did, or None."""
    p2 = material_path(bl) or ''
    kind = lens_shader(mount, p2)
    if lens and lens != 'flat' and not kind and lens[4] and REFLECTOR_SHADER in (library_material(mount, p2) or b'').lower():
        return carry_reflector(bl, lens)
    if not lens or lens == 'flat' or not kind:
        return None
    normal, opac, tile, turn, colour = lens
    if opac == '-' and normal != '-':
        # a reflector's own picture and second-set tiling, meant for FH2's reflector: a glass (one named by hand)
        # has no opacity picture of it, so it keeps its own pattern and takes the colour
        normal, tile = '-', None
    d, done = bl['data'], 'its pattern left as it is'
    if normal != '-':
        d = mati_texture(mati_texture(d, LENS_NORMAL[kind], normal), LENS_ALPHA, opac)
        done = f'its pattern {normal.split(chr(92))[-1].split("_nrml_")[0]}'
    if tile and kind == 'ch1':
        for h in LENS_TILE_CH1:
            d = mati_set(d, h, tile, 11)
    elif tile:
        d = mati_set(mati_set(mati_set(d, LENS_U, tile[:1], 2), LENS_V, tile[1:], 2), LENS_TURN, (turn,), 2)
    if tile:
        done += f', {tile[0]:g} by {tile[1]:g}' + (f', turned {turn:g}' if kind == 'ch2' and turn else '')
    done += ' (FH6\'s own)' if normal != '-' else ''
    c = colour or glass_tint(fh6_mati)
    tint = tint_name(*c[:3]) if c else None
    if tint:  # FH2's own red or amber
        own = library_mtpr(mount, LIB + f'basematerials/gls_{tint}.materialbin') or b''
        k = own.find(_param(TINT6, 1))
        c = struct.unpack_from('<4f', own, k + 7) if k >= 0 else None
    elif not colour and (kind == 'ch1' or min(c or (1.0,)) > 0.99):
        c = None  # carry_tint()'s on the first UV set's glass; none to set
    if kind == 'ch1' and _GLASS.get(mati_key(fh6_mati)):
        c = None  # carry_glass() has set FH6's own
    if c:
        d = mati_set(d, TINT6 if kind == 'ch1' else LENS_COLOUR_CH2, (c[0], c[1], c[2], 1.0), 1)
        done += f', its glass {tuple(round(x, 3) for x in c[:3])}' + (f' (FH2\'s {tint})' if tint else ' (FH6\'s colour)')
    bl['data'] = d
    return done


def mati_set(data, name, values, kind=None):
    """FH2 MatI data with one of its number parameters (by name, the shader's: its hash is the name's CRC-32) set to
    `values`; one it hasn't got (its material's default) is added at the end, of type `kind`, if given. A MatI is a
    bundle of MATI (the material's path) and MTPR: a count, the parameters (02 00, the hash, the type: 0 or 1 four
    floats, 2 a float, 3 a bool, 4 an int, 11 two floats, 6 a string with a varint length and then its CRC-32 in
    lower case, the texture's Id), then a tail: the CRC-32 of the other parameters' bytes, a word that goes with the
    strings (the same however the others change; 0 without strings), zeros. So a number's change, or a number added,
    needs only that CRC redone (and the count). Over 10545 stock MatIs: the CRC holds in all; in all 802 sets with the
    same strings and different numbers, the word is the same; about 1000 have their parameters out of their
    material's order, so the order doesn't matter."""
    h = name if isinstance(name, int) else zlib.crc32(name.encode()) & 0xffffffff  # a hash as it is
    _, inner = read_bundle(data)
    mt = next(x for x in inner if x['tag'] == 'MTPR')
    d = bytearray(mt['data'])
    p, strings, others, at = 1, 0, bytearray(), None
    sizes = {0: 16, 1: 16, 2: 4, 3: 4, 4: 4, 11: 8}
    for _ in range(d[0]):
        if d[p:p + 2] != b'\x02\x00':
            sys.exit(f'{name}: an MTPR record not as expected')
        hh, rk = struct.unpack_from('<I', d, p + 2)[0], d[p + 6]
        start, p = p, p + 7
        if rk == 6:
            n, p = _varint(d, p)
            p += n + 4
            strings += 1
            continue
        if rk not in sizes:
            sys.exit(f'{name}: an MTPR parameter of type {rk}')
        if hh == h:
            fmt = {0: '<4f', 1: '<4f', 2: '<f', 3: '<i', 4: '<i', 11: '<2f'}[rk]
            struct.pack_into(fmt, d, p, *values)
            at = True
        p += sizes[rk]
        others += d[start:p]
    if not at:
        if kind is None:
            sys.exit(f'{name}: the MatI has no such parameter to set')
        fmt = {0: '<4f', 1: '<4f', 2: '<f', 3: '<i', 4: '<i', 11: '<2f'}[kind]
        record = b'\x02\x00' + struct.pack('<I', h) + bytes([kind]) + struct.pack(fmt, *values)
        d[p:p] = record
        d[0] += 1
        others += record
        p += len(record)
    struct.pack_into('<I', d, p, zlib.crc32(bytes(others)) & 0xffffffff)
    mt['data'] = bytes(d)
    return write_bundle(inner)


# carpaint_livery's maps (FH2's decal material, the stand-in for FH6's livery_sticker): its colour and its opacity,
# by their hashes in the MTPR. FH2's factory liveries (the TF cars') have both: a BC7 colour map (sRGB) and a BC4
# opacity map that is that map's alpha (to within 0.6 of 255 on all three).
LIVERY_DIFF, LIVERY_OPAC = 0x10350bbc, 0x66e53f62
# int_gauges' maps (FH2's dial material): its day picture and its night backlight, by their hashes in the MTPR. 291 and
# 292 of the 295 stock int_gauges MatIs have them (_gauges_diff, _gauges_lite: BC7, sRGB); FH6's dial faces have the
# same two, BaseColorAlpha and Emissive (359 of its 448 cars with dials)
GAUGE_DIFF, GAUGE_LITE = 0x6dd98cd9, 0x4e0d5e89
FH6_TEXTURE = re.compile(rb'[ -~]{4,}?\.swatchbin', re.I)


def _varint_bytes(n):
    out = bytearray()
    while True:
        out.append((n & 0x7f) | (0x80 if n > 0x7f else 0))
        n >>= 7
        if not n:
            return bytes(out)


def mati_texture(data, h, path):
    """FH2 MatI data with its texture parameter `h` (a hash) reading `path` (game:\\media\\cars\\...); one it
    hasn't got is added after its others. A texture parameter is a string record: 02 00, the hash, 6, the text's
    length (a varint), the text, the CRC-32 of the text in lower case. The MTPR's tail is the CRC-32 of the other
    records' bytes, then the CRC-32 of the string records' bytes in their order (27,854 of 27,854 stock MatIs with
    strings, and the library's 2,230 materialbins), then zeros. The game checks neither (make_car_pack's renaming
    leaves both stale, and those cars load), but both are written right."""
    _, inner = read_bundle(data)
    mt = next(x for x in inner if x['tag'] == 'MTPR')
    d = mt['data']
    text = path.encode('latin-1')
    mine = (b'\x02\x00' + struct.pack('<I', h) + b'\x06' + _varint_bytes(len(text)) + text +
            struct.pack('<I', zlib.crc32(text.lower()) & 0xffffffff))
    sizes = {0: 16, 1: 16, 2: 4, 3: 4, 4: 4, 11: 8}
    p, records = 1, []
    for _ in range(d[0]):
        if d[p:p + 2] != b'\x02\x00':
            sys.exit(f'{h:08x}: an MTPR record not as expected')
        hh, k = struct.unpack_from('<I', d, p + 2)[0], d[p + 6]
        start, p = p, p + 7
        if k == 6:
            n, p = _varint(d, p)
            p += n + 4
        elif k in sizes:
            p += sizes[k]
        else:
            sys.exit(f'{h:08x}: an MTPR parameter of type {k}')
        records.append((hh, k, bytes(d[start:p])))
    tail = bytes(d[p:])
    if len(tail) < 8:
        sys.exit(f'{h:08x}: an MTPR with no tail')
    at = next((i for i, (hh, k, _) in enumerate(records) if hh == h), None)
    if at is not None:
        if records[at][1] != 6:
            sys.exit(f'{h:08x}: that parameter isn\'t a texture')
        records[at] = (h, 6, mine)
    else:
        records.append((h, 6, mine))
    if len(records) > 255:
        sys.exit('MTPR: more than 255 parameters')
    strings = b''.join(r for _, k, r in records if k == 6)
    others = b''.join(r for _, k, r in records if k != 6)
    mt['data'] = (bytes([len(records)]) + b''.join(r for _, _, r in records) +
                  struct.pack('<II', zlib.crc32(others) & 0xffffffff, zlib.crc32(strings) & 0xffffffff) + tail[8:])
    return write_bundle(inner)


def stock_lamp(mount, spec):
    """A lamp template (as lamp_templates() gives) from a stock car's MatI, `spec` being car:model:MatI name."""
    car, model, name = spec.split(':', 2)
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', car + '.zip')) as z:
        for n in z.namelist():
            if n.replace('\\', '/').split('/')[-1].lower() != model.lower() + '.modelbin':
                continue
            for b in read_bundle(z.read(n))[1]:
                if b['tag'] == 'MatI' and meta(b, 'Name').decode('latin-1') == name:
                    d = b['data']
                    if _int_param(LIGHT2) not in d:
                        sys.exit(f'--lamp {spec}: that MatI sets no light')
                    k = d.find(_param(COLOUR2, 1))
                    return d, (k + 7 if k >= 0 else None), f'{car}:{model} {name}'
    sys.exit(f'--lamp {spec}: no such MatI')


def convert(mount, base, part, converted, original, map_csv, overrides, keep_place=False, lods=None, ao_at=None,
            tiles=None, lamp_from=None, params=None, interior=False, liveries=None, gauges=None, keep_apart=None,
            own_skel=None, surfaces=None, lenses=None, fixed=False, lit_glass=None, lit_lens=None, unlit=None,
            patterns=None, glasses=None, finishes=None, carbons=None, lampfaces=None, woods=None, glows=None,
            tail_brake=None):
    _GLASS.clear()
    _GLASS.update(glasses or {})
    _FINISH.clear()
    _FINISH.update(finishes or {})
    _CARBON.clear()
    _CARBON.update(carbons or {})
    _LAMPFACE.clear()
    _LAMPFACE.update(lampfaces or {})
    _GLOW.clear()
    _GLOW.update(glows or {})
    _WOOD.clear()
    _WOOD.update(woods or {})
    if converted is None:
        out = structural(original)
    else:
        ver, out = read_bundle(converted)
        if ver != (1, 0):
            sys.exit(f'converted model: bundle {ver}, expected 1.0 (is it ForzaTech Studio\'s FH2 output?)')
    fh6 = read_fh6(original)
    if sum(b['tag'] == 'VerB' for b in fh6) != sum(b['tag'] == 'VerB' for b in read_bundle(original)[1]):
        print('  positions: in more than one vertex buffer (a mod car\'s model): joined into one')
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
        names = {i.filename.replace('\\', '/').lower(): i for i in z.infolist()}
        want = part.replace('\\', '/').lower()
        if want in names:
            base_part = read_bundle(z.read(names[want]))[1]
        else:
            base_part = None
            print(f'  {part} isn\'t in {base}.zip: its skeleton comes from another of its models')
        skel_from = base_part
        if not skel_from or not any(b['tag'] == 'Skel' for b in skel_from):
            first = next(n for n in sorted(names) if n.endswith('.modelbin') and '/exterior/' in n)
            skel_from = read_bundle(z.read(names[first]))[1]
        car_skel = base_car_skel(z) if own_skel else None
    base_skel = next(b for b in skel_from if b['tag'] == 'Skel')
    if own_skel and base_skel['data'] == car_skel:
        # the pack's own skeleton (FH6's bones, fh6_skeleton.py) for a model made on the base car's whole skeleton;
        # one on a small skeleton of its own (a wheel's, a caliper's) keeps that
        base_skel = next(b for b in read_bundle(open(own_skel, 'rb').read())[1] if b['tag'] == 'Skel')
    base_bones = read_skel(base_skel['data'])
    base_index = {name.lower(): i for i, (name, _, _) in enumerate(base_bones)}
    globals_ = bone_globals(base_bones)

    meshes = [b for b in out if b['tag'] == 'Mesh']
    fh6_meshes = [b for b in fh6 if b['tag'] == 'Mesh']
    if not fh6_meshes:
        # FH5's Manx '71 has one (pedals_a__SLOD: a skeleton and a Modl, its pedals being in floor_a); the positions'
        # bounding box below ended in an IndexError. fh6_car's plan leaves such a model out
        sys.exit('the model has no meshes (a skeleton and nothing to draw): nothing to convert')
    if len(meshes) != len(fh6_meshes) or any(meta(a, 'Name') != meta(b, 'Name') for a, b in zip(meshes, fh6_meshes)):
        sys.exit('the converted model\'s meshes don\'t match the FH6 model\'s')

    # skeleton and bones
    fh6_bones = read_skel(next(b for b in out if b['tag'] == 'Skel')['data'])
    skel_i = next(i for i, b in enumerate(out) if b['tag'] == 'Skel')
    out[skel_i] = dict(base_skel, meta=[list(m) for m in base_skel['meta']])
    bone_of = {}       # FH6 bone -> (its name, the base car's bone, the FH6 bone of that name: an ancestor if it's missing)
    wipers = {} if fixed else wiper_pairs(fh6_bones, base_bones)  # FH6's wiper bones the base car has by another name
    mesh_bone = {}     # a mesh -> its FH6 bone
    skinned = unmorphed = rooted = 0
    root6 = next((i for i, b in enumerate(fh6_bones) if b[0].lower() == 'root'), None)
    for m in meshes:
        d = bytearray(m['data'])
        if d[11]:  # drawn in its rest pose, on its own bone: no skinning count, no Skin Id (after the MBuf's)
            d[11] = 0
            struct.pack_into('<i', d, uv_transforms_at(d) - 12, -1)
            skinned += 1
            # on <root> it stays where the car stands while the body moves on root (FH2 draws on <root> only in
            # corner parts, which the carbin hangs on a hub, spindle or control arm): on root, in a whole-car model
            if struct.unpack_from('<h', d, 2)[0] == 0 and root6 is not None and 'hublf' in base_index:
                struct.pack_into('<h', d, 2, root6)
                rooted += 1
        if d[12] and struct.unpack_from('<i', d, uv_transforms_at(d) - 16)[0] == -1:
            d[12] = 0  # a damage morph counted with no damage buffer (a mod car's meshes): no FH2 mesh has one without
            unmorphed += 1
        b = struct.unpack_from('<h', d, 2)[0]
        if b >= 0:
            if b not in bone_of:
                a = root6 if fixed and root6 is not None else b  # --fixed: on root whatever the base car has
                while a >= 0 and fh6_bones[a][0].lower() not in base_index and fh6_bones[a][0].lower() not in wipers:
                    a = fh6_bones[a][1]
                if a < 0:
                    sys.exit(f'bone {fh6_bones[b][0]}: neither it nor a bone above it is in {base}\'s skeleton')
                an = fh6_bones[a][0].lower()
                bone_of[b] = (fh6_bones[b][0], base_index[an] if an in base_index else base_index[wipers[an].lower()], a)
            struct.pack_into('<h', d, 2, bone_of[b][1])
            mesh_bone[id(m)] = b
        m['data'] = bytes(d)
    if skinned:
        out[:] = [b for b in out if b['tag'] != 'Skin']
        print(f'  {skinned} skinned mesh(es): drawn whole in their rest pose (the Skin buffers are left out)'
              + (f'; {rooted} on root, not <root>' if rooted else ''))
    if unmorphed:
        if not any(b['tag'] == 'MBuf' for b in out):
            out[:] = [b for b in out if b['tag'] != 'Mrph']  # nor has a stock FH2 model a Mrph blob without MBufs
        print(f'  {unmorphed} mesh(es) counted a damage morph with no damage buffer: none now')
    for b, (name, nb, a) in sorted(bone_of.items()):
        an = fh6_bones[a][0]
        alias = f'{base}\'s {wipers[an.lower()]}, a wiper by what it does' if an.lower() in wipers else ''
        print(f'  bone {name}: {b} -> {nb}' + ((f' ({alias})' if alias else '') if a == b else
                                                f' ({an}: --fixed)' if fixed else
                                                f' ({an}' + (f', as {alias}' if alias else '') +
                                                f': {base} hasn\'t got {name})'))

    # materials
    named, paths = {}, {}  # the last given for each wins; '-' is not drawn
    for o in overrides:
        a, _, b = o.partition('=')
        if a.startswith('@'):
            b = b.strip()
            named[a[1:]] = b if b == '-' or b.startswith(('base:', 'stock:', 'file:')) else norm_material(b)
        else:
            paths[norm_material(a)] = b.strip()
    hidden = {p for p, b in paths.items() if b == '-'} | {'@' + n for n, b in named.items() if b == '-'}
    overrides = [f'{p}={b}' for p, b in paths.items() if b != '-']
    choice = stand_ins(map_csv, overrides, mount)
    plain_lens = {}  # red and amber lenses on a patterned glass: the plain coloured glass each falls back to
    chosen = {norm_material(o.partition('=')[0]) for o in overrides}
    mats = [b for b in out if b['tag'] == 'MatI']
    # an FH5 model (its Modl blob is version 1.2 or 1.3, FH6's 1.4): its lamps follow FH5's lights (light_code5()).
    # FH6's library keeps a few files at FH5's lamp paths, so the path alone doesn't tell
    source5 = original is not None and any(b['tag'] == 'Modl' and (1, 2) <= tuple(b['ver']) <= (1, 3)
                                           for b in read_bundle(original)[1])
    wanted, lamps, hidden_ids = {}, {}, set()
    lit_lenses = {}  # id: light_code() of a lens made FH2's lit lens
    glass_glow = {}  # id: (FH6's glow (--glow), lamp_code()) of glass that glows in FH6, lit as the glass it is

    lit_turn6 = any(source_light_code(b['data']) in (70, 72) and '/_fmnext/lamp/' in (fh6_material_path(b) or '')
                    and not _black6(b['data']) for b in mats)

    def lamp_code(bl):
        """light_code(), and FH2's 70 (never lit) for a turn signal FH6 keeps dark: its twin on the other side lights
        otherwise (fh6_car.unlit_turn_lamps()), or it's black (DARK_TURN); FH6's other black ones amber."""
        c, name = light_code(bl['data'], part), meta(bl, 'Name').decode('latin-1')
        if c[1] == 0 and (zlib.crc32(bl['data']) & 0xffffffff) in (tail_brake or ()):
            # a brake lamp of a tail lamp FH6 shows lit only by its glows (fh6_car.tail_glow_lamps()): FH2's tail
            # and brake light, its face lit with the tail lights as FH2's own tail lamps
            print(f'  material Id {blob_id(bl)} ({name}): FH6\'s brake light on a tail lamp FH6 shows lit only by '
                  'its glows: FH2\'s 69, tail and brake')
            return c[0], 69, c[2]
        if c[0] not in (70, 72):
            return c
        if (zlib.crc32(bl['data']) & 0xffffffff) in (unlit or ()):
            print(f'  material Id {blob_id(bl)} ({name}): FH6\'s turn signal code on a lamp its twin on the other side '
                  'lights otherwise, kept dark in FH6: FH2\'s 70, never lit')
            return c[0], 70, c[2]
        if _black6(bl['data']):
            if lit_turn6 or (DARK_TURN.search(name) and not name.lower().startswith('lbk')):
                print(f'  material Id {blob_id(bl)} ({name}): FH6\'s turn signal code, set black (kept dark in FH6'
                      + (', beside a lit turn lamp' if lit_turn6 else '') + '): FH2\'s 70, never lit')
                return c[0], 70, None
            return c[0], c[1], TURN_AMBER
        return c
    for bl in mats:
        p = fh6_material_path(bl)
        if p != material_path(bl) and (material_path(bl) or '').startswith(LIB):
            print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode("latin-1")}): {material_path(bl)} is Forza '
                  f'Motorsport\'s older name: taken as the library\'s {p.replace(LIB, "")}')
        elif p != material_path(bl):
            print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode("latin-1")}): {material_path(bl)} is in a '
                  f'car\'s own folder, which FH2 hasn\'t got: taken as the library\'s {p.replace(LIB, "")}')
        if p is None:  # an FH6 MatI with no material (the Dark Horse's engine bay has one): its meshes aren't drawn
            p = LIB + '(no material)'
            hidden_ids.add(blob_id(bl))
            wanted[id(bl)] = (p, LIB + 'specificuse/backfacinggeo.materialbin')
            continue
        if p and p.startswith(LIB) and '/_fmnext/' not in p and p not in chosen and library_material(mount, p) is not None:
            # an older material FH2 has too: a stock FH2 MatI of it, as any stand-in (this one's bytes are FH6's own
            # format, and a mod car's names library textures FH2 hasn't got: a path that isn't there hangs the loading)
            wanted[id(bl)] = (p, p)
            continue
        # an older library material FH2 hasn't got (33 of FH6's): a stand-in as an _fmnext one, from the map or
        # --material (fh6_car.fallback_options gives one), else the part stops here (a MatI naming a material the
        # game lacks may hang the car's loading)
        # a number plate built into another model (a mod car's front bumper with its own country's plate on it): not
        # drawn, as a plate's own model is left out. FH2 has no plate materials, and the folder's stand-in (clear
        # glass, for the plate lamp's) made a grey pane of it. Its bolts and screws (materials named ...Plate_...) too.
        # Not a plate whose face and characters are made from FH6's own pictures (fh6_badges.PLATES: FH6's Japanese
        # plate, each given by name here): that one is drawn, bolts and all
        mine = meta(bl, 'Name').decode('latin-1')
        if mine not in named and '@' + mine not in hidden and (
                PLATE_MATERIAL.search(p) or (re.search(r'(^|_)plate(_|$)', mine.lower()) and any(
                    PLATE_MATERIAL.search(fh6_material_path(x) or '')
                    and meta(x, 'Name').decode('latin-1') not in named for x in mats))):
            hidden_ids.add(blob_id(bl))
            wanted[id(bl)] = (p, choice.get(p, LIB + 'specificuse/backfacinggeo.materialbin'))
            print(f'  material Id {blob_id(bl)} ({mine}): a number plate\'s, built into this model: not drawn '
                  '(FH2 has no plate like it)')
            continue
        # a MatI given a stand-in by its name has it, though its FH6 material isn't drawn as a rule
        if (p in hidden and meta(bl, 'Name').decode('latin-1') not in named) or '@' + meta(bl, 'Name').decode('latin-1') in hidden:
            hidden_ids.add(blob_id(bl))  # its meshes aren't drawn; the MatI is still a valid one
            wanted[id(bl)] = (p, choice.get(p, LIB + 'specificuse/backfacinggeo.materialbin'))
            continue
        if p.startswith(GENERAL) and p not in choice and mine not in named:
            # a material of the game's general library, not the cars' (debug/boing, what a mesh nobody gave a material
            # is on: FH5's Espada '73 has its side marker bulbs on it, and 62 stock FH2 cars a mesh or two): FH2's own
            # where it has the file and a stock MatI of it to copy, else black plastic. The map has no stand-in for
            # one (its rows are the cars' library's), and the model stopped here
            if general_material(mount, p) is not None and p in find_donors(mount, base, {p}):
                wanted[id(bl)] = (p, p)
            else:
                wanted[id(bl)] = (p, LIB + 'basematerials/blkplastic_mgl.materialbin')
                print(f'  material Id {blob_id(bl)} ({mine}): {p} is the game\'s own, not the cars\' library\'s, and '
                      'FH2 has no MatI of it to copy: black plastic')
            continue
        if p not in choice and mine not in named:  # one given by its MatI's name needs no row in the map
            sys.exit(f'{p}: no stand-in in the map; give one with --material')
        wanted[id(bl)] = (p, choice.get(p))
        lens = (lenses or {}).get(mati_key(bl['data']), (lenses or {}).get(zlib.crc32(bl['data']) & 0xffffffff))
        glow = _GLOW.get(mati_key(bl['data']))
        if (glow and glow[0] == 'glass' and glow[1] != 'off' and glass_material(p) and blob_id(bl) not in hidden_ids
                and meta(bl, 'Name').decode('latin-1') not in named):
            code = lamp_code(bl)
            if code[1] != NO_LIGHT and not interior:
                # a tail or brake lamp's glow that FH6 leaves white: FH6's tail lamp red. FH6 shines it through red
                # glass (the Temerario's ring of clear glass under a red cover); FH2 draws a lamp's cover first
                # and the glass inside after it, so the cover colours a lamp metal behind it but not such glass
                c = code[2] or glow[5]
                if (min(c[:3]) > 0.6 * max(c[:3]) and (glow[4] in (0, 69) or glow[4] == 32 and TAIL_PART.search(part))):
                    code = (code[0], code[1], TAIL_RED)
                glass_glow[id(bl)] = (glow, code)
        if meta(bl, 'Name').decode('latin-1') in named:
            wanted[id(bl)] = (p, named[meta(bl, 'Name').decode('latin-1')])
        elif '/_fmnext/lamp/' in p:
            lamps[id(bl)] = lamp_code(bl)
        elif lit_glass and glass_material(p) and (zlib.crc32(bl['data']) & 0xffffffff) in lit_glass:
            # a lamp's bulb or coloured insert FH6 lights through its glass, with no lamp MatI of its light in the car
            # (fh6_car.lit_glass_options()): a lamp too, or FH2 never lights it
            lamps[id(bl)] = lamp_code(bl)
        elif lit_lens and glass_material(p) and (zlib.crc32(bl['data']) & 0xffffffff) in lit_lens:
            # a lamp's lens FH6 lights itself, with no lamp MatI of its light in the car (the T.50's tail lamp rings,
            # fh6_car.lit_glass_options()): FH2's own lit lens, lit by that light
            wanted[id(bl)] = (p, LIT_LENS)
            lit_lenses[id(bl)] = lamp_code(bl)
        elif glass_material(p) and p not in chosen and lens_tint(bl['data']):
            plain = LIB + f'basematerials/gls_{lens_tint(bl["data"])}.materialbin'
            if isinstance(lens, tuple) and lens[0] != '-' and lens_shader(mount, choice[p]):
                plain_lens[id(bl)] = plain  # a pattern FH2 has: the patterned glass, if a stock MatI of it can be copied
            else:
                wanted[id(bl)] = (p, plain)
        elif (glass_material(p) and p not in chosen and lens_shader(mount, choice[p]) and lens == 'flat' and
              min((glass_tint(bl['data']) or (1.0, 1.0, 1.0))[:3]) > 0.9):
            # a lens with no pattern and no tint: clear glass, not the folder's patterned stand-in
            wanted[id(bl)] = (p, LIB + 'basematerials/gls_clear.materialbin')
    # a stand-in that glows as it is only on a lamp: in the cabin, a part named for a light; outside it, a part or MatI
    # named for one (LAMP_PART), glass (FH6's lamp lenses are in body parts too), or a MatI lit as a lamp. Any other
    # takes the map's best that doesn't (calm_stand_in(); the gauge glass of the RX-7 and Silvia glowed white over the
    # dials; outside, valve caps, wheel badges and the FM Mustang GT3's grille were FH2's lamp reflector chrome, its
    # ridges and all, 2026-12-12: FH2's own cars have chrome_ridgesch1_002 on 87 lamp parts and 3 others)
    leaf = part.replace('\\', '/').split('/')[-1].lower()
    if (interior and 'light' not in leaf) or (not interior and not LAMP_PART.search(leaf)):
        by_id = {id(b): b for b in mats}
        for k, (p6, p2) in list(wanted.items()):
            bl = by_id[k]
            mine = meta(bl, 'Name').decode('latin-1')
            if (p6 in chosen or '/_fmnext/lamp/' in p6 or blob_id(bl) in hidden_ids or p2.startswith(('base:', 'stock:', 'file:'))
                    or mine in named or light_defaults(mount, p2).get(EMISSIVE2) != 1
                    or not interior and (glass_material(p6) or LAMP5.search(p6) or LAMP_PART.search(mine)
                                         or k in lamps or k in lit_lenses)
                    or k in glass_glow):
                continue
            calm = calm_stand_in(map_csv, mount, p6)
            if calm:
                print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {p2.replace(LIB, "")} glows as it is '
                      f'and this isn\'t a lamp: {calm.replace(LIB, "")} instead')
                wanted[k] = (p6, calm)
    # in the cabin, exterior stand-ins as their interior twins (where a stock model has one to copy)
    exterior = {}
    if interior:
        for k, (p6, p2) in wanted.items():
            twin = LIB + 'interiorengine/' + p2[len(LIB + 'basematerials/'):]
            if p2.startswith(LIB + 'basematerials/') and library_material(mount, twin) is not None:
                exterior[k] = p2
                wanted[k] = (p6, twin)
    for k in list(glass_glow):
        # glass that glows in FH6 on a stand-in whose shader can't: FH2's own lit lens, as a lens FH6 alone lights
        p6, p2 = wanted.get(k, (None, ''))
        if p2.startswith(('base:', 'stock:', 'file:')):
            del glass_glow[k]
        elif glow_settings(mount, plain_lens.get(k, p2)) is None or glow_settings(mount, p2) is None:
            wanted[k] = (p6, LIT_LENS)
            plain_lens.pop(k, None)
    donors = find_donors(mount, base, {fh2 for _, fh2 in wanted.values() if not fh2.startswith(('base:', 'stock:', 'file:'))} |
                         set(exterior.values()) | set(plain_lens.values()))
    for k, p2 in exterior.items():
        if wanted[k][1] not in donors:
            wanted[k] = (wanted[k][0], p2)
    if exterior:
        n = sum(wanted[k][1] != p2 for k, p2 in exterior.items())
        print(f'  interior: {n} of {len(exterior)} exterior stand-ins as their interior twins')
    for k, plain in plain_lens.items():
        if wanted[k][1] not in donors:
            wanted[k] = (wanted[k][0], plain)
    templates = lamp_templates(mount, base) if lamps or lit_lenses else None
    for bl in mats:
        if id(bl) not in wanted:
            continue
        fh6p, fh2p = wanted[id(bl)]
        if fh2p.startswith('file:'):
            # a MatI made whole elsewhere (fh6_car: FH6's own badge, fh6_badges.convert_badge(): a stock FH2 emblem
            # MatI naming FH6's pictures, converted into the pack)
            bl['data'] = open(fh2p[5:], 'rb').read()
            print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} -> '
                  f"FH6's own badge ({(material_path(bl) or '?').replace(LIB, '')}, {os.path.basename(fh2p[5:])})")
            continue
        if fh2p.startswith(('base:', 'stock:')):
            if fh2p.startswith('base:'):
                own, where = base_mati(mount, base, base_part, fh2p[5:])
                if own is None:
                    sys.exit(f'{fh2p[5:]}: no model of {base}\'s has a MatI of that name')
                whose = f'{base}\'s {fh2p[5:]}'
            else:
                own, where = stock_mati(mount, fh2p[6:])
                whose = fh2p[6:]
            fh6_data = bl['data']
            bl['data'] = own['data']
            print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} -> {whose} '
                  f'({(material_path(own) or "?").replace(LIB, "")}, its own parameters, from {where})')
            for pname, values in (params or {}).get(meta(bl, 'Name').decode('latin-1'), []):
                if pname == '@colour':
                    continue  # carry_colour()'s, for a plain stand-in
                bl['data'] = mati_set(bl['data'], pname, values, library_kind(mount, material_path(own) or '', pname))
                print(f'    {pname} set to {values}')
            glassed = carry_glass(mount, bl, _GLASS.get(mati_key(fh6_data)))
            if glassed:
                print('    ' + glassed)
            sticker = fh6p.endswith('/carpaint_default/livery_sticker.materialbin')
            pics = [t.decode('latin-1').replace('\\', '/').split('/')[-1].lower() for t in FH6_TEXTURE.findall(fh6_data)]
            if liveries and (sticker or ('/carpaint_default/carpaint' in fh6p and any(t in liveries for t in pics))):
                # a livery sticker: the copied MatI reads the maps made from this one's own picture (--livery). So does
                # car paint cut out by an opacity picture (the 911 GT3 RS's door script: fh6_car.cutout_picture()),
                # whose colour map is a plain white one the MatI is told not to read (its paint colours it)
                # by the MatI's name first ('@name': a sticker on a library's picture, which two MatIs can read in two
                # colours), else by the picture it reads
                by_name = '@' + meta(bl, 'Name').decode('latin-1').lower()
                pic = by_name if sticker and by_name in liveries else next((t for t in pics if t in liveries), None)
                if pic is None:
                    sys.exit(f'{meta(bl, "Name").decode()}: a livery sticker reading {pics or "no picture"}, which no '
                             f'--livery gives maps for')
                diff, opac = liveries[pic]
                bl['data'] = mati_texture(mati_texture(bl['data'], LIVERY_DIFF, diff), LIVERY_OPAC, opac)
                print(f'    its maps: {diff.split(chr(92))[-1]} and {opac.split(chr(92))[-1]} (FH6\'s {pic})')
            if gauges and '/specialcase/gaugeface' in fh6p:
                # a dial face: the copied int_gauges MatI reads the maps made from this one's own pictures (--gauge)
                pics = [t.decode('latin-1').replace('\\', '/').split('/')[-1].lower() for t in FH6_TEXTURE.findall(fh6_data)]
                pic = next((t for t in pics if t in gauges), None)
                if pic:
                    day, night = gauges[pic]
                    bl['data'] = mati_texture(mati_texture(bl['data'], GAUGE_DIFF, day), GAUGE_LITE, night)
                    print(f'    its dials: {day.split(chr(92))[-1]} and {night.split(chr(92))[-1]} (FH6\'s {pic})')
            continue
        if fh2p not in donors:
            if fh2p == fh6p:  # FH2's own material with no stock MatI to copy: FH6's, as it was before
                print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} is FH2\'s too, '
                      f'but no stock model uses it without overrides: FH6\'s MatI left as it is')
                continue
            sys.exit(f'{fh2p}: no stock model uses it without overrides; pick another with --material')
        fh6_own = bl['data']
        bl['data'] = donors[fh2p][0]
        if id(bl) in lamps and templates:
            code6, code2, colour = lamps[id(bl)]
            own = (lamp_from or {}).get(meta(bl, 'Name').decode('latin-1'))
            t = {'plain': stock_lamp(mount, own), 'colour': stock_lamp(mount, own)} if own else templates
            glow = _GLOW.get(mati_key(fh6_own)) if not own else None
            if glow and glow[0] == 'emitter' and templates.get('plain'):
                t = {'plain': templates['plain']}  # FH2's plain lamp metal: its glow is all set below
                if glow[1] == 'off' and code6 not in (70, 72):
                    code2 = NO_LIGHT  # black, or no strength: FH6 never lights it
            bl['data'], where = lamp_mati(t, code2, colour, part)
            bl['data'], mapped = lamp_white_map(mount, bl['data'])
            if glow and glow[0] == 'emitter':
                bl['data'], glowed = glow_set(mount, bl['data'], glow, code2, colour)
                mapped += glowed or ('; never lit in FH6 (black, or no strength)' if code2 == NO_LIGHT else '')
            bl['data'], faced = lamp_face(mount, bl['data'], _LAMPFACE.get(mati_key(fh6_own)))
            mapped += faced
            print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} -> a lamp, FH6\'s '
                  f'light {code6} as FH2\'s {code2}' + (f', colour {tuple(round(c, 3) for c in colour[:3])}' if colour else '') +
                  f'  ({where}\'s, its light set{mapped})')
            continue
        donor = lit_donor(mount, base, fh2p) if blob_id(bl) not in hidden_ids else None
        if donor:  # lamp-capable: its light set, or it lights with the brakes
            stem = fh2p.split('/')[-1]
            code = next((c for k, c in LIT_CODE.items() if stem.startswith(k)), NO_LIGHT)
            if code != NO_LIGHT and _GLOW and source_light_code(fh6_own) in (70, 72):
                code = NO_LIGHT  # a projector lens FH6 gives no light (the Temerario's in its front bumper)
            if id(bl) in lit_lenses:
                code = lit_lenses[id(bl)][1]
            five = (light_code5(fh6_own, part, meta(bl, 'Name').decode('latin-1'), fh6p)
                    if source5 and LAMP5.search(fh6p) else None)
            if five:  # an FH5 lamp: the light its own MatI follows
                code = five[1]
            bl['data'] = light_set(donor[0], code)
            if stem.startswith('lbk_litprojector') and not source5 and os.environ.get('FH2_FH6_LAMPS', '1').strip() != '0':
                # FH6's projector lens by day is a dark, smooth glass ball (F0 about 0.10 under a 4 % coat); FH2's
                # stand-in is a steel mirror (F0 0.55 at gloss 0.9). Its glow is left as it is
                bl['data'] = mati_set(mati_set(bl['data'], 'F0aVector4', (0.14, 0.14, 0.14, 1.0), 0), 'GlossA_floatVal', (0.98,), 2)
            if id(bl) in glass_glow:
                bl['data'], glowed = glow_set(mount, bl['data'], glass_glow[id(bl)][0], glass_glow[id(bl)][1][1],
                                              glass_glow[id(bl)][1][2])
                print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} -> '
                      f'{fh2p.replace(LIB, "")}, glass that glows in FH6: FH6\'s light {glass_glow[id(bl)][1][0]} as '
                      f'FH2\'s {glass_glow[id(bl)][1][1]}{glowed}  (from {donor[1]})')
                tinted = carry_tint(mount, fh6p, fh6_own, bl)
                if tinted:
                    print('    ' + tinted)
                continue
            if id(bl) in lit_lenses:
                bl['data'], how = lit_lens_mati(mount, bl['data'], lit_lenses[id(bl)], templates)
                print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} -> FH2\'s lit '
                      f'lens, FH6\'s light {lit_lenses[id(bl)][0]} as FH2\'s {code}, {how}  (from {donor[1]})')
                tinted = carry_tint(mount, fh6p, fh6_own, bl)
                if tinted:
                    print('    ' + tinted)
                continue
            print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} -> '
                  f'{fh2p.replace(LIB, "")}, light {code}  (from {donor[1]}, its light set' +
                  ('' if donor[2] else '; none sets its dual brightness or second code: it may still follow the brakes') + ')')
            if five:
                print(f'    FH5\'s light {five[0]} as FH2\'s {five[1]}')
            tinted = carry_tint(mount, fh6p, fh6_own, bl)
            if tinted:
                print('    ' + tinted)
            continue
        print(f'  material Id {blob_id(bl)} ({meta(bl, "Name").decode()}): {fh6p.replace(LIB, "")} -> '
              f'{fh2p.replace(LIB, "")}  (from {donors[fh2p][1]})')
        carried = carry_colour(mount, fh6_own, bl, next(
            (v for pn, v in (params or {}).get(meta(bl, 'Name').decode('latin-1'), []) if pn == '@colour'), None))
        surface = (surfaces or {}).get(mati_key(fh6_own), (surfaces or {}).get(zlib.crc32(fh6_own) & 0xffffffff))
        for done in (carried, carry_tint(mount, fh6p, fh6_own, bl),
                     carry_surface(mount, bl, surface) if surface and not carried else None,
                     carry_lens(mount, fh6_own, bl, (lenses or {}).get(
                         mati_key(fh6_own), (lenses or {}).get(zlib.crc32(fh6_own) & 0xffffffff))),
                     carry_pattern(mount, bl, (patterns or {}).get(mati_key(fh6_own))),
                     carry_carbon(mount, bl, _CARBON.get(mati_key(fh6_own))),
                     carry_wood(mount, bl, _WOOD.get(mati_key(fh6_own)))):
            if done:
                print('    ' + done)
        if id(bl) in glass_glow:
            glow, code = glass_glow[id(bl)]
            bl['data'], glowed = glow_set(mount, bl['data'], glow, code[1], code[2])
            if glowed:
                print(f'    glass that glows in FH6: FH6\'s light {code[0]} as FH2\'s {code[1]}{glowed}')
    ids = {blob_id(b) for b in mats}
    for m, f in zip(meshes, fh6_meshes):
        mat = mesh_material_fh6(f)
        if mat >= 0 and mat not in ids:
            sys.exit(f'{meta(f, "Name").decode()}: material {mat} isn\'t among the MatI Ids {sorted(ids)}')
        d = bytearray(m['data'])
        struct.pack_into('<h', d, 0, mat)
        m['data'] = bytes(d)
    # each mesh in the render bucket FH2's own cars draw its material in: the source game's byte can be another
    # (a Motorsport M3's defrost lines were never drawn from outside; fh2_buckets.py, 2026-12-09)
    import fh2_buckets
    mended = fh2_buckets.mend(meshes, {blob_id(b): material_path(b) for b in mats})
    if mended:
        print('  ' + fh2_buckets.said(mended))
    # texture parameters the library material leaves on a placeholder picture (the Forza Motorsport logo, CH_1,
    # MASK), set as FH2's own cars set them: an M3-GTR's lamp lenses showed the logo (fh2_slots.py, 2026-12-09)
    import fh2_slots
    for b_, m_, pic_ in fh2_slots.fill(mats, material_path, mati_texture):
        print(f'  material Id {blob_id(b_)} ({meta(b_, "Name").decode("latin-1")}): {m_.split("/")[-1]} '
              f'leaves a placeholder picture where FH2\'s cars set one; {pic_.split("_")[0]} as theirs')
    # colours the material leaves at a strong one of its own where FH2's cars set theirs (metalpainted_001's red,
    # anodised aluminium's green), for a stand-in no rule above coloured: a merged part's, a showroom model's, a MatI
    # the source leaves at its library's colour (fh2_colours_set.py, 2026-12-10)
    import fh2_colours_set
    for b_, m_, own_, c_ in fh2_colours_set.fill(mats, material_path, mati_set):
        own_, c_ = tuple(round(x, 3) for x in own_), tuple(round(x, 3) for x in c_)
        print(f'  material Id {blob_id(b_)} ({meta(b_, "Name").decode("latin-1")}): {m_.split("/")[-1]} leaves its '
              f'own colour {own_} where FH2\'s cars set one; {c_} as theirs')
    for name, (fu, fv) in (tiles or {}).items():  # --tile: FH6's UV tiling, into the UVs
        src = next((b for b in fh6 if b['tag'] == 'MatI' and meta(b, 'Name').decode('latin-1') == name), None)
        if src is None:
            continue
        tu, tv = fh6_tiling(src['data'])
        done = 0
        for m in meshes:
            if struct.unpack_from('<h', m['data'], 0)[0] == blob_id(src):
                d = bytearray(m['data'])
                ou, su, ov, sv = struct.unpack_from('<4f', d, uv_transforms_at(d))
                struct.pack_into('<4f', d, uv_transforms_at(d), ou * tu * fu, su * tu * fu, ov * tv * fv, sv * tv * fv)
                m['data'] = bytes(d)
                done += 1
        print(f'  {name}: TEXCOORD0 times {tu * fu:g} and {tv * fv:g} (FH6\'s tiling {tu:g} x {tv:g}, then {fu:g} x {fv:g}), '
              f'{done} meshes')

    # the car paint MatI to keep if there are more (finish()): the FH6 model's own car paint's
    prefer = next((b for b in mats if wanted.get(id(b), ('',))[0].endswith('/carpaint.materialbin')), None)

    # vertices two meshes need different: copies for one of them (_split_shared), before anything reads them
    fh6_globals0 = bone_globals(fh6_bones)
    move_of = {}
    for m in meshes:
        b6 = mesh_bone.get(id(m))
        if b6 is None or b6 not in bone_of:
            continue
        name_, b2, a6 = bone_of[b6]
        M = fh6_globals0[b6] @ np.linalg.inv(globals_[b2] if keep_place else fh6_globals0[a6])
        if not np.allclose(M, np.eye(4), atol=1e-6):
            move_of[id(m)] = M
    _split_shared(out, fh6, meshes, fh6_meshes, move_of)

    # positions
    boxes = np.array([np.frombuffer(meta(m, 'BBox'), '<f4').reshape(2, 3) for m in fh6_meshes], dtype=np.float64)
    lo, hi = boxes[:, 0].min(0), boxes[:, 1].max(0)
    centre, half = (lo + hi) / 2, (hi - lo) / 2
    vlays = [b for b in out if b['tag'] == 'VLay']
    layouts = [read_vlay(b['data']) for b in vlays]
    verbs = [b for b in out if b['tag'] == 'VerB']
    refs = {id(m): mesh_refs(m['data']) for m in meshes}
    slot0 = {r[0] for rs in refs.values() for r in rs if r[1] == 0}
    if len(slot0) != 1:
        sys.exit(f'position streams {sorted(slot0)}: expected one')
    pos_id = slot0.pop()
    pos_vb = next(b for b in verbs if blob_id(b) == pos_id)
    n, size, stride, elems, fmt = struct.unpack_from('<IIHHI', pos_vb['data'], 0)
    if (stride, fmt) != (8, POSITION_SNORM16X4):
        sys.exit(f'position stream: stride {stride}, format {fmt}; expected FH6\'s 8, 13')
    raw4 = np.frombuffer(pos_vb['data'][16:16 + n * stride], '<i2').reshape(n, 4)
    raw = raw4[:, :3]  # w is the normal's x (rebuild_stream)
    ind = next(b for b in out if b['tag'] == 'IndB')['data']
    icount, istride = struct.unpack_from('<IIH', ind, 0)[0], struct.unpack_from('<IIH', ind, 0)[2]
    idx = np.frombuffer(ind[16:16 + icount * istride], '<u2' if istride == 2 else '<u4').astype(np.int64)
    # The scale is per bone: the union of the boxes of the meshes on it (a door model's left and right doors
    # have one each).
    used_by = {}
    for m, f, box in zip(meshes, fh6_meshes, boxes):
        d = m['data']
        start, count = struct.unpack_from('<i', d, 25)[0], struct.unpack_from('<i', d, 33)[0]
        r0 = next(r for r in refs[id(m)] if r[1] == 0)
        used_by[id(m)] = np.unique(idx[start:start + count] + struct.unpack_from('<i', d, 29)[0] + r0[3] // 8)
    bone_boxes = {}
    for m, f, box in zip(meshes, fh6_meshes, boxes):
        b = struct.unpack_from('<h', f['data'], 8)[0]
        lo_b, hi_b = bone_boxes.get(b, (box[0], box[1]))
        bone_boxes[b] = (np.minimum(lo_b, box[0]), np.maximum(hi_b, box[1]))
    xyz = (centre + np.maximum(raw / 32767.0, -1.0) * half).astype('<f4')
    if len(bone_boxes) > 1:
        scaled = np.zeros(n, np.int64) - 2
        for m, f in zip(meshes, fh6_meshes):
            if tuple(f['ver']) >= (1, 8) and len(f['data']) >= 32:
                continue  # placed by its own scale below (every FH6 mesh is 1.12): the boxes are for older ones, and
                #           one sharing vertices with a mesh on another bone stopped the whole part (78 models)
            b = struct.unpack_from('<h', f['data'], 8)[0]
            v = used_by[id(m)]
            if ((scaled[v] != -2) & (scaled[v] != b)).any():
                sys.exit(f'{meta(m, "Name").decode().strip(chr(0))}: shares vertices with a mesh on another bone')
            c, h = (bone_boxes[b][0] + bone_boxes[b][1]) / 2, (bone_boxes[b][1] - bone_boxes[b][0]) / 2
            xyz[v] = (c + np.maximum(raw[v] / 32767.0, -1.0) * h).astype('<f4')
            scaled[v] = b
    # each FH6 mesh's own PositionScale and PositionTranslate (Mesh 1.8 and later end with them, two Vector4s:
    # ForzaTools' MeshBlob): position = raw / 32767 x scale + translate; what's above (boxes per bone) is for a mesh
    # without them
    own, clash = np.zeros(n, bool), 0
    for m, f in zip(meshes, fh6_meshes):
        if tuple(f['ver']) < (1, 8) or len(f['data']) < 32:
            continue
        sc = np.array(struct.unpack_from('<3f', f['data'], len(f['data']) - 32), np.float64)
        tr = np.array(struct.unpack_from('<3f', f['data'], len(f['data']) - 16), np.float64)
        v = used_by[id(m)]
        p = (raw[v] / 32767.0 * sc + tr).astype('<f4')
        clash += int((own[v] & (np.abs(xyz[v] - p) > 1e-4).any(1)).sum())
        xyz[v], own[v] = p, True
    if own.any():
        print(f'  positions: {own.sum()} of {n} by their meshes\' own scale' + (f' ({clash} shared by meshes that scale '
                                                                                  f'them differently)' if clash else ''))
    pos_vb['data'] = struct.pack('<IIHHI', n, n * 12, 12, 1, POSITION_FLOAT3) + xyz.tobytes()
    worst, refit = 0.0, 0
    for m, f, box in zip(meshes, fh6_meshes, boxes):
        d = m['data']
        start, count = struct.unpack_from('<i', d, 25)[0], struct.unpack_from('<i', d, 33)[0]
        r0 = next(r for r in refs[id(m)] if r[1] == 0)
        used = idx[start:start + count] + struct.unpack_from('<i', d, 29)[0] + r0[3] // 8
        if used.size:
            p = xyz[used]
            off = max(float(np.abs(p.min(0) - box[0]).max()), float(np.abs(p.max(0) - box[1]).max()))
            if off > 0.01 and tuple(f['ver']) >= (1, 8) and len(f['data']) >= 32:
                # placed by its own scale, so it's the box that's wrong (a mod car's models: boxes in centimetres, a
                # mesh moved without its box): the box its positions have
                set_meta(m, 'BBox', np.concatenate([p.min(0), p.max(0)]).astype('<f4').tobytes())
                refit += 1
                continue
            worst = max(worst, off)
    if refit:
        print(f'  boxes: {refit} mesh(es) placed by their own scale didn\'t fit their boxes: each gets its positions\' box')
    print(f'  positions: {n}, box {np.round(lo, 4)}..{np.round(hi, 4)}; furthest from a mesh\'s box: {worst:.4f}')
    if worst > 0.01:
        sys.exit('positions don\'t fit the meshes\' boxes: the scale isn\'t what this expects')
    for v, b in zip(layouts, vlays):
        for k, e in enumerate(v['elems']):
            if v['names'][e[0]] == 'POSITION' and e[3] == POSITION_SNORM16X4:
                e[3] = POSITION_FLOAT3
                if v['packed'][k] != PACKED_SNORM16X4:
                    print(f'  note: position packed format {v["packed"][k]:#x}, expected {PACKED_SNORM16X4:#x}')
                v['packed'][k] = PACKED_FLOAT3
        b['data'] = write_vlay(v)

    # normals and tangents, from FH6's streams, each in its own layout (a mesh's u32 at 49 is its layout's
    # Id); checked against the triangles of the first LOD
    fh6_layouts = {blob_id(b): read_vlay(b['data']) for b in fh6 if b['tag'] == 'VLay'}
    fh2_layouts = {blob_id(b): v for b, v in zip(vlays, layouts)}
    layout_of = {}
    for m in meshes:
        lay = struct.unpack_from('<i', m['data'], 49)[0]
        for r in refs[id(m)]:
            if r[0] != pos_id and layout_of.setdefault(r[0], lay) != lay:
                sys.exit(f'vertex stream {r[0]}: used with layouts {layout_of[r[0]]} and {lay}')
    fh6_attr = {blob_id(b): b for b in fh6 if b['tag'] == 'VerB' and blob_id(b) != pos_id}
    attr = [b for b in verbs if blob_id(b) != pos_id]
    if sorted(fh6_attr) != sorted(blob_id(b) for b in attr) or set(layout_of) != set(fh6_attr):
        sys.exit('the FH6 model\'s vertex streams don\'t match the converted model\'s, or one isn\'t used')
    def face_normals(stream, n, first_lod_only):
        """Each vertex of a stream: the sum of its triangles' normals (area-weighted)."""
        acc = np.zeros((n, 3))
        for m in meshes:
            d = m['data']
            mrefs = refs[id(m)]
            if struct.unpack_from('<h', d, 0)[0] < 0 or (first_lod_only and d[6] != 0) or \
                    not any(r[0] == stream for r in mrefs):
                continue
            start, base_v, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
            a_off = next(r[3] // r[2] for r in mrefs if r[0] == stream)
            p_off = next(r[3] // 8 for r in mrefs if r[1] == 0)
            t = idx[start:start + count].reshape(-1, 3) + base_v
            p = xyz[t + p_off].astype(np.float64)
            fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            for k in range(3):
                np.add.at(acc, t[:, k] + a_off, fn)
        return acc

    def stored_normal_x(stream, n):
        """Each vertex of a stream: its normal's x as FH6 stores it, in POSITION.w (/ 32767); NaN where no mesh
        draws it."""
        out = np.full(n, np.nan)
        for m in meshes:
            d = m['data']
            mrefs = refs[id(m)]
            if not any(r[0] == stream for r in mrefs):
                continue
            start, base_v, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
            a_off = next(r[3] // r[2] for r in mrefs if r[0] == stream)
            p_off = next(r[3] // 8 for r in mrefs if r[1] == 0)
            v = np.unique(idx[start:start + count] + base_v)
            out[v + a_off] = raw4[v + p_off, 3] / 32767.0
        return out

    def uv_tangents(stream, n, k):
        """Each vertex of a stream: the sums of its triangles' dP/du and dP/dv for TEXCOORD k, as drawn (with the
        meshes' UV transforms)."""
        f = fh6_attr[stream]
        n6, _, st6 = struct.unpack_from('<IIH', f['data'], 0)
        raw6 = np.frombuffer(f['data'][16:16 + n6 * st6], np.uint8).reshape(n6, st6)
        off = next(o for name, kk, fmt, o in slot_elements(fh6_layouts[layout_of[stream]], 1, st6)
                   if (name, kk, fmt) == ('TEXCOORD', k, 35))
        uvraw = raw6[:, off:off + 4].copy().view('<u2').reshape(n6, 2) / 65535.0
        du, dv = np.zeros((n, 3)), np.zeros((n, 3))
        for m in meshes:
            d = m['data']
            mrefs = refs[id(m)]
            if struct.unpack_from('<h', d, 0)[0] < 0 or not any(r[0] == stream for r in mrefs):
                continue
            start, base_v, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
            a_off = next(r[3] // r[2] for r in mrefs if r[0] == stream)
            p_off = next(r[3] // 8 for r in mrefs if r[1] == 0)
            ou, su, ov, sv = struct.unpack_from('<4f', d, uv_transforms_at(d) + 16 * k)
            t = idx[start:start + count].reshape(-1, 3) + base_v
            p = xyz[t + p_off].astype(np.float64)
            uv = uvraw[t + a_off] * [su, sv] + [ou, ov]
            e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
            d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
            det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
            ok = np.abs(det) > 1e-12
            r = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)[:, None]
            tu = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * r
            tv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * r
            for j in range(3):
                np.add.at(du, t[:, j] + a_off, tu)
                np.add.at(dv, t[:, j] + a_off, tv)
        return du, dv

    strides = {}  # stream Id -> (FH6 stride, FH2 stride)
    for b in attr:
        f = fh6_attr[blob_id(b)]
        n_v = struct.unpack_from('<I', f['data'], 0)[0]
        lay6, lay2 = fh6_layouts[layout_of[blob_id(b)]], fh2_layouts[layout_of[blob_id(b)]]
        have = {(lay6['names'][e[0]], e[1]) for e in lay6['elems']}
        made = {e[1]: uv_tangents(blob_id(b), n_v, e[1]) for e in lay2['elems']
                if lay2['names'][e[0]] == 'TANGENT' and ('TANGENT', e[1]) not in have and ('TEXCOORD', e[1]) in have}
        if made:
            print(f'  vertex stream {blob_id(b)}: TANGENT{", ".join(map(str, made))} made from its TEXCOORD '
                  f'(FH6 has none)')
        every_lod = face_normals(blob_id(b), n_v, False)
        b['data'], normal = rebuild_stream(lay6, f['data'], lay2, every_lod, made, stored_normal_x(blob_id(b), n_v))
        strides[blob_id(b)] = (struct.unpack_from('<IIH', f['data'], 0)[2], struct.unpack_from('<IIH', b['data'], 0)[2])
        for what, acc in (('LOD0', face_normals(blob_id(b), n_v, True)), ('every LOD', every_lod)):
            seen = np.linalg.norm(acc, axis=1) > 1e-12
            if seen.any():
                dots = (normal[seen] * unit(acc[seen])).sum(1)
                print(f'  vertex stream {blob_id(b)}: normals against the triangles ({what}, {seen.sum()} vertices): '
                      f'mean {dots.mean():.4f}, {np.mean(dots > 0.9):.1%} within 25 degrees, {np.mean(dots < 0):.2%} '
                      f'facing away')

    # vertex buffer Ids, headers and versions
    new_id = {pos_id: -1}
    for b in verbs:
        if blob_id(b) != pos_id:
            new_id[blob_id(b)] = len(new_id) - 1
    for b in verbs:
        old = blob_id(b)
        set_blob_id(b, new_id[old])
        b['ver'] = (1, 0)
        if old == pos_id:
            continue
        n, size, stride, elems, fmt = struct.unpack_from('<IIHHI', b['data'], 0)
        slot = next(r[1] for rs in refs.values() for r in rs if r[0] == old)
        lay = fh2_layouts[layout_of[old]]  # its own: a stream with a TEXCOORD4 has a wider one than the rest
        es = [e for e in lay['elems'] if e[2] == slot]
        if sum(FORMAT_SIZE.get(e[3], 0) for e in es) != stride:
            sys.exit(f'vertex buffer {old}: stride {stride} doesn\'t match the layout\'s slot {slot}')
        b['data'] = struct.pack('<IIHHI', n, size, stride, len(es), es[0][3]) + b['data'][16:]
        if es[0][3] == 10 and lay['names'][es[0][0]] == 'NORMAL':
            nrm = np.frombuffer(b['data'][16:16 + n * stride], '<f2').reshape(n, stride // 2)[:, :3].astype(np.float32)
            length = np.linalg.norm(nrm, axis=1)
            print(f'  vertex buffer {old} -> {new_id[old]}: {n} vertices, normals {length.min():.3f}..{length.max():.3f} long')
    for b in out:
        if b['tag'] == 'MBuf':
            b['ver'] = (1, 0)
    for m in meshes:
        d = bytearray(m['data'])
        for k, r in enumerate(refs[id(m)]):
            if r[0] == pos_id:
                r[2], r[3] = 12, r[3] // 8 * 12
            elif r[0] in strides:
                old, new = strides[r[0]]
                r[2], r[3] = new, r[3] // old * new
            r[0] = new_id[r[0]]
            struct.pack_into('<iIII', d, 57 + 16 * k, *r)
        if lods and struct.unpack_from('<H', d, 4)[0] in lods:
            struct.pack_into('<H', d, 4, lods[struct.unpack_from('<H', d, 4)[0]])
        if struct.unpack_from('<h', d, 0)[0] in hidden_ids:
            struct.pack_into('<H', d, 4, 0)
        if ao_at and any(r[1] == 1 for r in refs[id(m)]):
            tr = uv_transforms_at(d) + 2 * 16
            if ao_at[0] == 'shift':
                struct.pack_into('<f', d, tr, struct.unpack_from('<f', d, tr)[0] + ao_at[1])
            else:
                struct.pack_into('<4f', d, tr, ao_at[0], 0.0, ao_at[1], 0.0)
        m['data'] = bytes(d)
    if lods:
        print(f'  LOD flags: {", ".join(f"{a:#x} -> {b:#x}" for a, b in lods.items())}')
    if hidden_ids:
        print(f'  not drawn: the meshes of MatI(s) {sorted(hidden_ids)} '
              f'({sum(struct.unpack_from("<h", m["data"], 0)[0] in hidden_ids for m in meshes)} meshes)')
    if ao_at and ao_at[0] == 'shift':
        print(f'  AO map: u {ao_at[1]:+g} in every mesh\'s TEXCOORD2 transform (another map\'s layout)')
    elif ao_at:
        print(f'  AO map: every mesh reads it at ({ao_at[0]}, {ao_at[1]}) (TEXCOORD2\'s transform)')

    # Where each mesh's vertices go. On a bone the base car hasn't got, the nearest one above it that it has:
    # moved by the difference between the two (FH6's). With --keep-place, every part stays where it is on the
    # FH6 car: moved by the difference between its FH6 bone and the base car's. Bones are taken as unrotated.
    # A vertex goes from its FH6 bone's space to the base car bone's: p @ (FH6 bone's global) @ inverse(that one's)
    # (rows are points; the translation is the last row); normals and tangents turn with it.
    fh6_globals = bone_globals(fh6_bones)
    moves = {}
    for b6, (name, b2, a6) in bone_of.items():
        to = globals_[b2] if keep_place else fh6_globals[a6]
        M = fh6_globals[b6] @ np.linalg.inv(to)
        if not np.allclose(M, np.eye(4), atol=1e-6):
            moves[b6] = M
    if moves:
        moved = np.zeros(len(xyz), np.int64) - 1   # the FH6 bone each vertex was moved for
        turned = {}                                # attribute stream Id -> the same, for its vertices
        dented = {}                                # damage buffer Id -> its rows turned already
        attr_blobs = {blob_id(b): b for b in verbs if blob_id(b) != -1}
        for m in meshes:
            b6 = mesh_bone.get(id(m))
            if b6 not in moves:
                continue
            M, d = moves[b6], m['data']
            R = M[:3, :3]
            start, base_v, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
            tri = idx[start:start + count] + base_v
            refs_now = mesh_refs(d)
            r0 = next(r for r in refs_now if r[1] == 0)
            verts = np.unique(tri + r0[3] // 12)
            prev = moved[verts]
            other = (prev >= 0) & (prev != b6)
            # (_split_shared gave a mesh whose bone moves otherwise vertices of its own: another bone moved the
            # same way has moved these already)
            if other.any() and not all(np.allclose(moves[p], M, atol=1e-6) for p in np.unique(prev[other])):
                sys.exit(f'{meta(m, "Name").decode().strip(chr(0))}: shares vertices with a mesh on another bone')
            fresh = verts[moved[verts] < 0]
            xyz[fresh] = (np.c_[xyz[fresh].astype(np.float64), np.ones(len(fresh))] @ M)[:, :3].astype('<f4')
            moved[fresh] = b6
            box = np.frombuffer(meta(m, 'BBox'), '<f4').reshape(2, 3).astype(np.float64)
            corners = np.array([[box[(c >> k) & 1][k] for k in range(3)] + [1.0] for c in range(8)]) @ M
            set_meta(m, 'BBox', np.concatenate([corners[:, :3].min(0), corners[:, :3].max(0)]).astype('<f4').tobytes())
            if np.allclose(R, np.eye(3), atol=1e-6):
                continue
            # its dents turn with it (a damage buffer row is index + base vertex: a dent, then a normal part). A turn
            # under a hundredth of a degree is the two bone matrices' last digits: those dents are left as they are
            deg = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1.0, 1.0)))
            mb_id = struct.unpack_from('<i', d, 57 + 16 * len(refs_now))[0]
            mb_blob = next((b for b in out if b['tag'] == 'MBuf' and blob_id(b) == mb_id), None) \
                if mb_id >= 0 and deg >= 0.01 else None
            if mb_blob is not None:
                n_m, _, mstride, _, mfmt = struct.unpack_from('<IIHHI', mb_blob['data'], 0)
                if mstride == 16 and mfmt == 10:
                    done = dented.setdefault(mb_id, np.zeros(n_m, bool))
                    rows = np.unique(tri)
                    rows = rows[(rows >= 0) & (rows < n_m)]
                    rows = rows[~done[rows]]
                    dent = np.frombuffer(mb_blob['data'], '<f2', count=n_m * 8, offset=16).reshape(n_m, 8).copy()
                    for c in (0, 4):
                        dent[rows, c:c + 3] = (dent[rows, c:c + 3].astype(np.float64) @ R).astype('<f2')
                    done[rows] = True
                    mb_blob['data'] = mb_blob['data'][:16] + dent.tobytes() + mb_blob['data'][16 + n_m * 16:]
                    if len(rows) and dent[rows, :3].any():
                        print(f'  {bone_of[b6][0]}: its dents turned with it, {deg:.2f} degrees ({len(rows)} damage buffer rows)')
            for r in refs_now:
                if r[1] != 1:
                    continue
                blob = attr_blobs[r[0]]
                n_a, _, stride = struct.unpack_from('<IIH', blob['data'], 0)
                half4 = [o for name, _, fmt, o in slot_elements(fh2_layouts[struct.unpack_from('<I', d, 49)[0]], 1, stride)
                         if name in ('NORMAL', 'TANGENT') and fmt == 10]  # NORMAL, TANGENTs (half4 each)
                arr = np.frombuffer(blob['data'], np.uint8, offset=16, count=n_a * stride).reshape(n_a, stride).copy()
                av = np.unique(tri + r[3] // stride)
                seen = turned.setdefault(r[0], np.zeros(n_a, np.int64) - 1)
                av = av[seen[av] < 0]
                for off in half4:
                    h = arr[av, off:off + 8].copy().view('<f2').reshape(-1, 4).astype(np.float64)
                    h[:, :3] = h[:, :3] @ R
                    arr[av, off:off + 8] = h.astype('<f2').view(np.uint8).reshape(-1, 8)
                seen[av] = b6
                blob['data'] = blob['data'][:16] + arr.tobytes()
        pos_vb['data'] = pos_vb['data'][:16] + xyz.astype('<f4').tobytes()
        for b6, M in moves.items():
            turn = '' if np.allclose(M[:3, :3], np.eye(3), atol=1e-6) else ' and turned'
            print(f'  {bone_of[b6][0]}: moved by {np.round(M[3, :3], 4)}{turn}')

    # the model's box (relative to the car) and texture references
    corners = []
    for m in meshes:
        box = np.frombuffer(meta(m, 'BBox'), '<f4').reshape(2, 3).astype(np.float64)
        bone = struct.unpack_from('<h', m['data'], 2)[0]
        g = globals_[bone] if bone >= 0 else np.eye(4)
        for c in range(8):
            p = np.array([box[(c >> k) & 1][k] for k in range(3)] + [1.0])
            corners.append((p @ g)[:3])
    corners = np.array(corners)
    modl = next(b for b in out if b['tag'] == 'Modl')
    set_meta(modl, 'BBox', np.concatenate([corners.min(0), corners.max(0)]).astype('<f4').tobytes())
    base_modl = next((b for b in base_part if b['tag'] == 'Modl'), None) if base_part else None
    tref = next((m for m in base_modl['meta'] if m[0] == b'TRef'[::-1]), None) if base_modl else None
    if tref is not None:
        modl['meta'] = [m for m in modl['meta'] if m[0] != tref[0]] + [list(tref)]
        print(f'  texture references: {struct.unpack_from("<I", tref[2])[0]}, from {base}\'s {part}')
    out = turn_sides(out, globals_)
    import fh2_buckets
    return write_bundle(fh2_buckets.order_glass(plate_text(fill_dent_normals(underbody_uv(glass_uv(
        finish(out, base_part, base, part, prefer, base_zones(mount, base, part), keep_apart), mount, base_part), mount,
        base)))))


# ---- number plates: the text

# FH6 draws a plate's text with one quad a character, each reading a cell of an 8 x 8 picture of characters
# (plate_jpn_atlas_diff and its siblings, all laid out alike). Which cell is the game's to say as it draws: in the
# model every quad reads the first cell, so a plate converted as it is reads 00000000. FH2 has no such thing, so
# the text is written into the quads' own UVs here: each quad's first UV set moved to its character's cell, the
# quads that have no character given no area, and a shorter text centred (the quads moved half a place for an odd
# gap). The characters, row by row as the picture has them (a space: a crest, not offered):
PLATE = {'text': 'HORIZON'}
PLATE_ATLAS = re.compile(rb'_plate_((?:[a-z0-9]+_){0,2})atlas(?:_[a-z0-9]+)?_diff_', re.I)
PLATE_ROWS = ('01234567', '89\u3044\u3048\u304d', 'ABCDEFGH', 'IJKLMNOP', 'QRSTUVWX',
              'YZ\u307e\u306a\u3089\u307f\u3061\u305b', '\u3068\u3086\u3081\u3064,()', '   ;:.\u00b7-')
PLATE_CELL = {c: (x, y) for y, row in enumerate(PLATE_ROWS) for x, c in enumerate(row) if c != ' '}
# FH5's plates (a UK and a US one, fh6_badges.fh5_plate()) are drawn the same way from sheets of their own, every
# one laid out alike (plate_eu1_atlas_diff, plate_mx1_atlas_diff and the rest): no hyphen and no kana, and three
# pairs of small crests in the seventh row, not offered. A converted sheet's name tells which game's it is (jpn:
# FH6's). An FH5 plate's eight places aren't evenly set in the model (the game sets them as it draws), so its
# characters are put at an even pitch over the same span (plate_even()).
PLATE_ROWS5 = ('01234567', '89', 'ABCDEFGH', 'IJKLMNOP', 'QRSTUVWX', 'YZ:;.,()')
PLATE_CELL5 = {c: (x, y) for y, row in enumerate(PLATE_ROWS5) for x, c in enumerate(row) if c != ' '}


def plate_cells(data):
    """The character table of a converted plate (a MatI's data, or a whole model's): PLATE_CELL for FH6's sheet,
    PLATE_CELL5 for one of FH5's, None when the data names no converted character sheet."""
    m = PLATE_ATLAS.search(data)
    return None if not m else PLATE_CELL if m.group(1).lower().startswith(b'jpn') else PLATE_CELL5


def plate_even(centre, order, lead=0.0):
    """Where each character place's centre goes, for a text that starts `lead` places in (half the places it leaves
    empty: centred): (n, 3) offsets to add to the places, by place. Places evenly set (FH6's: within a fiftieth of
    the pitch) all move `lead` pitches, straight. Else (FH5's: the game sets them as it draws) each goes to an even
    pitch from the first to the last along the line the places themselves make: on a curved plate (FH5's EU one)
    a straight line from the first to the last sank the middle characters into the plate."""
    n = len(order)
    first, last = centre[order[0]], centre[order[-1]]
    pitch = (last - first) / (n - 1) if n > 1 else np.zeros(3)
    move = np.repeat((pitch * lead)[None], n, 0)
    if n < 3:
        return move
    even = np.array([first + pitch * j for j in range(n)])
    if np.abs(centre[order] - even).max() <= np.linalg.norm(pitch) / 50:
        return move
    step = np.linalg.norm(pitch)
    along = (centre[order] - first) @ (pitch / step)  # each place's way along, from the first
    want = (np.arange(n) + lead) * step
    if np.any(np.diff(along) <= 0):  # places not one after another along the line: straight, as before
        move[order] = even + pitch * lead - centre[order]
        return move
    # each coordinate as the places have it, between the two places either side
    move[order] = np.stack([np.interp(want, along, centre[order][:, k]) for k in range(3)], 1) - centre[order]
    return move


def _pieces(tri, at=None):
    """The connected pieces of a mesh's triangles, each a sorted list of its vertex numbers. `at`: (vertex numbers,
    their positions): vertices at one place (to a tenth of a millimetre) then count as one."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    if at is not None:
        place = {}
        for v, p in zip(np.asarray(at[0]).tolist(),
                        np.round(np.asarray(at[1], np.float64) * 1e4).astype(np.int64).tolist()):
            parent[find(v)] = find(place.setdefault(tuple(p), v))
    for a, b, c in tri.tolist():
        parent[find(a)] = find(b)
        parent[find(b)] = find(c)
    groups = {}
    for v in np.unique(tri).tolist():
        groups.setdefault(find(v), []).append(v)
    return [sorted(g) for g in groups.values()]


def quad_pieces(tri, verts, pos):
    """A plate's character quads: the pieces of its triangles (_pieces()). Where a piece has fewer than four
    vertices (some Forza Motorsport plates store a quad's triangles with no vertex in common, so each is a piece
    of its own), the pieces with vertices at one place counted as one. verts: the mesh's vertex numbers, pos:
    their positions."""
    pieces = _pieces(tri)
    if any(len(g) < 4 for g in pieces):
        pieces = _pieces(tri, (verts, pos))
    return pieces


def plate_text(blobs, text=None):
    """A converted model's number plate characters made to read `text` (PLATE['text'], --plate-text): the meshes
    whose MatI names a converted character picture (PLATE_ATLAS: fh6_badges made it from FH6's plate_jpn_atlas),
    quad by quad in reading order (along the way u grows over each quad). A mesh whose quads don't all read one
    cell, or one not stored as convert() stores a model, is left as it is."""
    ids = {blob_id(b): plate_cells(b['data']) for b in blobs if b['tag'] == 'MatI' and PLATE_ATLAS.search(b['data'])}
    if not ids or (text is None and PLATE.get('later')):
        return blobs  # no plate; or --plate-later: the build writes the text last (fh6_plate.write_plates())
    text = (PLATE['text'] if text is None else text).upper()
    verbs = {blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    rows, first, seen, unknown, done, wrote, cut = {}, {}, set(), set(), 0, 0, False

    def buf(vb, stride):
        if vb not in rows:
            rows[vb] = np.frombuffer(verbs[vb]['data'], np.uint8, offset=16).reshape(-1, stride).copy()
            first[vb] = rows[vb].copy()  # as the model had them: every mesh is laid out from these
        return rows[vb]

    for m, mat, bone, flags, tri, el in _uv_streams(blobs):
        if mat not in ids or not len(tri):
            continue
        pe, te = el.get(('POSITION', 0)), el.get(('TEXCOORD', 0))
        name = (meta(m, 'Name') or b'?').decode('latin-1').strip('\0')
        if not pe or not te or pe[0] != POSITION_FLOAT3 or te[0] != 35:
            print(f'  number plate: {name}: not stored as a converted model\'s meshes are: its characters stay as they are')
            continue
        P, U = buf(pe[1], pe[2]), buf(te[1], te[2])
        P0, U0 = first[pe[1]], first[te[1]]
        d = m['data']
        at = uv_transforms_at(d)
        ou, su, ov, sv = struct.unpack_from('<4f', d, at)
        quads = []
        used = np.unique(tri)
        for g in quad_pieces(tri, used, P0[used + pe[4], pe[3]:pe[3] + 12].copy().view('<f4').reshape(-1, 3)):
            g = np.array(g)
            pos = P0[g + pe[4], pe[3]:pe[3] + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
            uv = U0[g + te[4], te[3]:te[3] + 4].copy().view('<u2').reshape(-1, 2) / 65535.0 * [su, sv] + [ou, ov]
            quads.append((g, pos, uv))
        mine = {(te[1], int(r)) for g, _, _ in quads for r in g + te[4]}
        # every vertex another of the plate's meshes has: written already. With only some of them shared (the
        # lower LODs of some Forza Motorsport plates), the rest are written here, laid out from the model as it was
        if mine <= seen:
            m['data'] = d[:at] + struct.pack('<4f', 0.0, 1.0, 0.0, 1.0) + d[at + 16:]
            continue
        cells = {tuple(np.floor(uv.mean(0) * 8 + 1e-6).astype(int).tolist()) for _, _, uv in quads}
        wide = max(float(np.ptp(uv, axis=0).max()) for _, _, uv in quads)
        if len(cells) != 1 or wide > 0.126 or any(len(g) < 3 for g, _, _ in quads):
            print(f'  number plate: {name}: its {len(quads)} piece(s) aren\'t character quads reading one cell: left as it is')
            continue
        cell = np.array(next(iter(cells)), np.float64) / 8
        along = np.zeros(3)
        for g, pos, uv in quads:  # the way u grows over a quad: the reading direction
            along += np.linalg.lstsq(uv - uv.mean(0), pos - pos.mean(0), rcond=None)[0][0]
        if np.linalg.norm(along) < 1e-9:
            print(f'  number plate: {name}: no reading direction found: left as it is')
            continue
        centre = np.array([pos.mean(0) for _, pos, _ in quads])
        order = np.argsort(centre @ (along / np.linalg.norm(along)))
        n = len(quads)
        chars = list(text[:n])
        cut = cut or len(text) > n
        move = plate_even(centre, order, (n - len(chars)) / 2)
        cells = ids[mat]
        for j, q in enumerate(order):
            g, pos, uv = quads[q]
            c = chars[j] if j < len(chars) else ' '
            if c in cells:
                pos = pos + move[q]
                uv = uv - cell + np.array(cells[c], np.float64) / 8
                wrote += 1
            else:
                if c != ' ':
                    unknown.add(c)
                pos = np.repeat(pos[:1], len(pos), 0)  # no area: nothing is drawn of it
            new = np.array([(te[1], int(r)) not in seen for r in g + te[4]])  # not one a mesh before this wrote
            P[(g + pe[4])[new], pe[3]:pe[3] + 12] = np.ascontiguousarray(pos[new], '<f4').view(np.uint8).reshape(-1, 12)
            U[(g + te[4])[new], te[3]:te[3] + 4] = np.ascontiguousarray(
                np.clip(np.round(uv[new] * 65535), 0, 65535), '<u2').view(np.uint8).reshape(-1, 4)
        m['data'] = d[:at] + struct.pack('<4f', 0.0, 1.0, 0.0, 1.0) + d[at + 16:]
        seen |= mine
        done += 1
    for vb, arr in rows.items():
        verbs[vb]['data'] = verbs[vb]['data'][:16] + arr.tobytes()
    if done:
        shown = text.encode('ascii', 'backslashreplace').decode()
        print(f'  number plate: reads {shown!r}: written into {wrote} character quads of {done} mesh(es)'
              + ('; cut to the quads there are' if cut else '')
              + (f'; the plate has no {", ".join(sorted(x.encode("ascii", "backslashreplace").decode() for x in unknown))}:'
                 ' left blank' if unknown else ''))
    return blobs


# ---- damage: the normal part of a dent

# A damage buffer (MBuf) row is two half4s: the dent (metres, in the mesh's space; the game adds it to the position by
# the car's damage weight) and the normal's change with it. FH6 stores no normal part (all 0 in every damage buffer
# of 59 cars), where FH2's own cars have it on nearly every dented vertex: a dented panel moved and kept its
# undamaged shading. False leaves the buffers as FH6 has them
DENT_NORMALS = True
DENT_WELD = 1e-4     # vertices this close are one point of the surface (m)
DENT_SMOOTH = 0.94   # ... with one smooth normal, if their own normals are within about 20 degrees (the cosine)


def dent_normals(blobs):
    """{MBuf Id: (rows, 3) float32}: for an FH2-format model, the normal part of each damage buffer row, worked out
    from its dents. Each vertex's own normal is turned as the surface around it turns when the dents are added:
    the area-weighted face normals before and after, summed over the vertices welded to it (the same point and LOD)
    that share its smooth normal. Rows no triangle uses, and vertices whose surface doesn't turn, are 0. On FH2's
    own models it gives what their files hold (seven stock cars: a median 0.2 to 0.9 degrees apart)."""
    def unit(v):
        n = np.linalg.norm(v, axis=1, keepdims=True)
        return np.divide(v, n, out=np.zeros_like(v), where=n > 1e-12)
    ind = next((b for b in blobs if b['tag'] == 'IndB'), None)
    if ind is None:
        return {}
    icount, _, istride = struct.unpack_from('<IIH', ind['data'], 0)
    idx = np.frombuffer(ind['data'], '<u4' if istride == 4 else '<u2', count=icount, offset=16).astype(np.int64)
    verb = {blob_id(b): b for b in blobs if b['tag'] == 'VerB'}
    lays = [read_vlay(b['data']) for b in blobs if b['tag'] == 'VLay']
    made = {}
    for mb in (b for b in blobs if b['tag'] == 'MBuf'):
        n_m, _, mstride, _, mfmt = struct.unpack_from('<IIHHI', mb['data'], 0)
        if mstride != 16 or mfmt != 10 or not n_m:
            continue
        dents = np.frombuffer(mb['data'], '<f2', count=n_m * 8, offset=16).reshape(n_m, 8)[:, :3].astype(np.float64)
        have = np.zeros(n_m, bool)
        p0, ns, lods, tris = np.zeros((n_m, 3)), np.zeros((n_m, 3)), np.zeros(n_m, np.int64), []
        for m in (b for b in blobs if b['tag'] == 'Mesh'):
            d = m['data']
            n_refs = struct.unpack_from('<I', d, 53)[0]
            if not 0 < n_refs <= 8:
                continue
            refs = [struct.unpack_from('<iIII', d, 57 + 16 * k) for k in range(n_refs)]
            if struct.unpack_from('<i', d, 57 + 16 * n_refs)[0] != blob_id(mb):
                continue
            start, base_v, count = (struct.unpack_from('<i', d, o)[0] for o in (25, 29, 33))
            lay = lays[struct.unpack_from('<I', d, 49)[0]]
            at, where = {}, None
            for e in lay['elems']:  # the NORMAL's slot and byte offset in it (elements pack in order)
                off = e[4] if e[4] >= 0 else at.get(e[2], 0)
                if lay['names'][e[0]] == 'NORMAL' and e[1] == 0 and e[3] == 10:
                    where = (e[2], off)
                at[e[2]] = off + FORMAT_SIZE.get(e[3], 0)
            r0 = next((r for r in refs if r[1] == 0), None)
            r1 = next((r for r in refs if where and r[1] == where[0]), None)
            if r0 is None or r1 is None or count < 3 or r0[2] != 12 or r0[0] not in verb or r1[0] not in verb:
                continue
            rows = idx[start:start + count - count % 3] + base_v  # a damage buffer is read by index + base vertex
            pb, nb = verb[r0[0]]['data'], verb[r1[0]]['data']
            n_p, n_n = struct.unpack_from('<I', pb, 0)[0], struct.unpack_from('<I', nb, 0)[0]
            o0, o1 = r0[3] // r0[2], r1[3] // r1[2]
            used = np.unique(rows)
            used = used[(used >= 0) & (used < n_m)]
            used = used[(used + o0 < n_p) & (used + o1 < n_n)]
            pos = np.frombuffer(pb, '<f4', count=n_p * 3, offset=16).reshape(n_p, 3)
            nrm = np.frombuffer(nb, np.uint8, count=n_n * r1[2], offset=16).reshape(n_n, r1[2])
            nrm = np.ascontiguousarray(nrm[:, where[1]:where[1] + 6]).view('<f2')
            new = used[~have[used]]
            p0[new], ns[new] = pos[new + o0], nrm[new + o1]
            lods[new], have[new] = struct.unpack_from('<H', d, 4)[0], True
            t = rows.reshape(-1, 3)
            tris.append(t[np.isin(t, used).all(axis=1)])
        rows = np.nonzero(have)[0]
        if not len(rows) or not tris:
            continue
        at = np.full(n_m, -1, np.int64)
        at[rows] = np.arange(len(rows))
        p0, ns, lods = p0[rows], unit(ns[rows]), lods[rows]
        t = at[np.concatenate(tris)]
        acc = []
        for p in (p0, p0 + dents[rows]):
            f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
            a = np.zeros_like(p)
            for k in range(3):
                np.add.at(a, t[:, k], f)
            acc.append(a)
        cell = np.round(p0 / DENT_WELD).astype(np.int64)
        order = np.lexsort((cell[:, 2], cell[:, 1], cell[:, 0], lods))
        key = np.concatenate([lods[order, None], cell[order]], axis=1)
        sums = [a.copy() for a in acc]
        for s in range(1, 24):  # each vertex with the s-th after it at its point
            same = (key[s:] == key[:-s]).all(axis=1)
            if not same.any():
                break
            i, j = order[:-s][same], order[s:][same]
            smooth = (ns[i] * ns[j]).sum(axis=1) > DENT_SMOOTH
            i, j = i[smooth], j[smooth]
            for a, sm in zip(acc, sums):
                np.add.at(sm, i, a[j])
                np.add.at(sm, j, a[i])
        n0, n1 = unit(sums[0]), unit(sums[1])
        axis = np.cross(n0, n1)
        sin = np.linalg.norm(axis, axis=1, keepdims=True)
        cos = (n0 * n1).sum(axis=1, keepdims=True)
        k = np.divide(axis, sin, out=np.zeros_like(axis), where=sin > 1e-9)
        dn = ns * cos + np.cross(k, ns) * sin + k * (k * ns).sum(axis=1, keepdims=True) * (1 - cos) - ns
        dn[(sin[:, 0] < 1e-4) | ~n0.any(axis=1) | ~n1.any(axis=1)] = 0
        full = np.zeros((n_m, 3), np.float32)
        full[rows] = dn
        made[blob_id(mb)] = full
    return made


def fill_dent_normals(blobs):
    """A model's damage buffers that have dents and no normal part (FH6's) given the one dent_normals() works out,
    in place; a buffer with a normal part already keeps it. Returns the blobs."""
    if not DENT_NORMALS:
        return blobs
    made, n, most = dent_normals(blobs), 0, 0.0
    for b in blobs:
        if b['tag'] != 'MBuf' or blob_id(b) not in made:
            continue
        n_m = struct.unpack_from('<I', b['data'], 0)[0]
        a = np.frombuffer(b['data'], '<f2', count=n_m * 8, offset=16).reshape(n_m, 8).copy()
        if (a[:, 4:7] != 0).any():
            continue
        dn = made[blob_id(b)]
        a[:, 4:7] = dn.astype('<f2')
        b['data'] = b['data'][:16] + a.tobytes() + b['data'][16 + n_m * 16:]
        n += int((dn != 0).any(axis=1).sum())
        most = max(most, float(np.linalg.norm(dn, axis=1).max()))
    if n:
        print(f'  damage: the normal part of {n} dented vertices worked out from the dents (FH6 stores none); '
              f'the most a normal turns, {np.degrees(2 * np.arcsin(min(1.0, most / 2))):.0f} degrees')
    return blobs


def base_zones(mount, base, part):
    """{MatI name: paint zones} from the base car's carbin for the part (carbin.model_materials())."""
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
        name = next((n for n in z.namelist() if n.lower().endswith('.carbin')), None)
        lst = carbin.model_materials(z.read(name), part) if name else None
    return {n: v for n, v in lst} if lst else {}


def finish(out, base_part, base, part, prefer=None, zones=None, keep_apart=None):
    """What FH2 needs of a model's MatIs and Modl, done last (convert(), merge()):
    - one car paint MatI (the meshes of any others use it; `prefer` is kept), where the base part has its own and
      with its name: the carbin lists the base part's MatIs (names, in their order) with each one's paint zones,
      non-zero for its car paint, and the game goes by the place in that list. A car paint MatI where it says 0
      comes out unpainted (the paint's own grey), and so does the model's other car paint;
    - MatI Ids 0..n-1, as every FH2 model's are;
    - the Modl's counts of meshes (u16 at 0), buffers (at 2: IndB, VerB, MBuf, Skin and ConB blobs), vertex layouts
      (at 4) and MatIs (at 6), which the game goes by: a MatI fewer than it said left it loading the car for ever,
      and more buffers than it said crashed it (it keeps them in an array of that size)."""
    meshes = [b for b in out if b['tag'] == 'Mesh']

    def remap(table):
        for m in meshes:
            mat = struct.unpack_from('<h', m['data'], 0)[0]
            if mat in table:
                d = bytearray(m['data'])
                struct.pack_into('<h', d, 0, table[mat])
                m['data'] = bytes(d)

    def is_paint(b):
        return (material_path(b) or '').endswith('/carpaint.materialbin')

    # FH6's car paint in a second or third colour (keep_apart, by MatI name: the Ami's tertiary bumpers, the GTD's
    # secondary mirrors and wing) stays a MatI of its own, under its own name, for the carbin to paint so
    # (Model.paint_lists(), own_carbin()); merged into the main paint, it took the main colour
    apart_names = {n.lower() for n in (keep_apart or ())}
    apart = [b for b in out if b['tag'] == 'MatI' and is_paint(b)
             and (meta(b, 'Name') or b'').decode('latin-1').strip('\0').lower() in apart_names]
    if apart:
        print(f'  car paint: MatI {sorted(blob_id(b) for b in apart)} '
              f'({", ".join(meta(b, "Name").decode("latin-1") for b in apart)}) kept apart: FH6\'s second or third colour')
    paint = [b for b in out if b['tag'] == 'MatI' and is_paint(b) and not any(b is a for a in apart)]
    base_mats = [b for b in base_part if b['tag'] == 'MatI'] if base_part else []
    painted = [k for k, b in enumerate(base_mats) if is_paint(b)]
    # where the base part's car paint is painted (its zones non-zero; a door jamb's inner car paint isn't)
    base_paint = next((k for k in painted if (zones or {}).get(meta(base_mats[k], 'Name').decode('latin-1'), 0)),
                      painted[0] if painted else None)
    if paint:
        keep = next((b for b in paint if b is prefer), paint[0])
        drop = {blob_id(b) for b in paint if b is not keep}
        if drop:
            remap({i: blob_id(keep) for i in drop})
            out = [b for b in out if not (b['tag'] == 'MatI' and blob_id(b) in drop)]
            print(f'  car paint: MatI {sorted(drop)} -> {blob_id(keep)} (one car paint MatI)')
        if base_paint is not None:
            slots = [i for i, b in enumerate(out) if b['tag'] == 'MatI']
            order = [out[i] for i in slots if out[i] is not keep]
            order.insert(min(base_paint, len(order)), keep)
            for i, b in zip(slots, order):
                out[i] = b
            set_meta(keep, 'Name', meta(base_mats[base_paint], 'Name'))
            print(f'  car paint: MatI {blob_id(keep)} is the model\'s MatI number {base_paint}, named '
                  f'"{meta(keep, "Name").decode()}", as in {base}\'s {part}')
    ids = sorted(blob_id(b) for b in out if b['tag'] == 'MatI')
    renum = {old: new for new, old in enumerate(ids)}
    if any(o != n for o, n in renum.items()):
        remap(renum)
        for b in out:
            if b['tag'] == 'MatI':
                set_blob_id(b, renum[blob_id(b)])
        print(f'  MatI Ids renumbered 0..{len(ids) - 1}')
    modl = next(b for b in out if b['tag'] == 'Modl')
    d = bytearray(modl['data'])
    for off, tags in ((0, ('Mesh',)), (2, ('IndB', 'VerB', 'MBuf', 'Skin', 'ConB')), (4, ('VLay',)), (6, ('MatI',))):
        struct.pack_into('<H', d, off, sum(b['tag'] in tags for b in out))
    modl['data'] = bytes(d)
    return out


def base_part_blobs(mount, base, part):
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
        name = next((i for i in z.namelist() if i.replace('\\', '/').lower() == part.replace('\\', '/').lower()), None)
        return read_bundle(z.read(name))[1] if name else None


def merge(mount, base, part, models, keep_apart=None):
    """FH2 models (convert()'s, on the same base car) as one, for a part the FH6 car keeps in more files than the
    base car: the others' meshes, MatIs, vertex layouts, attribute streams and damage buffers numbered after the
    first's; their positions and indices appended to its position stream and index buffer (the meshes'
    references, start indices, layout and damage buffer Ids moved with them); the Modl's box and texture
    references the union; then finish()."""
    _, out = read_bundle(models[0])

    def single(blobs, tag, pick=lambda b: True):
        return next(b for b in blobs if b['tag'] == tag and pick(b))

    for extra in models[1:]:
        _, blobs = read_bundle(extra)
        if single(blobs, 'Skel')['data'] != single(out, 'Skel')['data']:
            sys.exit('merge: the models\' skeletons differ (convert them on the same base car)')
        off = {}
        for tag in ('MatI', 'VLay', 'MBuf'):
            ids = [blob_id(b) for b in out if b['tag'] == tag]
            off[tag] = max(ids) + 1 if ids else 0
        attr = [blob_id(b) for b in out if b['tag'] == 'VerB' and blob_id(b) != -1]
        off['VerB'] = max(attr) + 1 if attr else 0
        # a vertex layout the first model has already is used as it is (the most a stock model has is 10). A model
        # made from FH6's has every layout's Id its place among them. FH2's own models and Forza Motorsport's (and so
        # those made from them) have the position-only layout of their shadow meshes last, with Id -1, and those
        # meshes name it by its place. That is kept: new layouts go in before it, and it stays last.
        lay_a = [b for b in out if b['tag'] == 'VLay']
        last_a = next((b for b in lay_a if blob_id(b) == -1), None)
        was = lay_a.index(last_a) if last_a is not None else None
        layout_id, next_id, added, last_b = {}, off['VLay'], [], None
        for i, b in enumerate(x for x in blobs if x['tag'] == 'VLay'):
            ref = i if blob_id(b) == -1 else blob_id(b)  # what this model's meshes call it
            same = next((x for x in lay_a if x['data'] == b['data']), None)
            if same is not None:
                layout_id[ref] = None if same is last_a else blob_id(same)
            elif blob_id(b) == -1 and last_a is None:
                layout_id[ref], last_a, last_b = None, b, b
            else:
                layout_id[ref], next_id = next_id, next_id + 1
                set_blob_id(b, layout_id[ref])
                added.append(b)
        at = out.index(last_a) if last_a is not None and last_b is None else \
            max((i for i, x in enumerate(out) if x['tag'] == 'VLay'), default=len(out) - 1) + 1
        out[at:at] = added + ([last_b] if last_b is not None else [])
        last_ref = sum(x['tag'] == 'VLay' for x in out) - 1  # the Id -1 layout's place now
        layout_id = {k: last_ref if v is None else v for k, v in layout_id.items()}
        if was is not None and was != last_ref:
            ids_a = {blob_id(b) for b in lay_a}
            for b in out:
                if b['tag'] == 'Mesh' and struct.unpack_from('<i', b['data'], 49)[0] == was and was not in ids_a:
                    b['data'] = b['data'][:49] + struct.pack('<i', last_ref) + b['data'][53:]
        pos_a, pos_b = (single(x, 'VerB', lambda b: blob_id(b) == -1) for x in (out, blobs))
        (na, _, sa, ea, fa), (nb, _, sb, _, _) = (struct.unpack_from('<IIHHI', p['data'], 0) for p in (pos_a, pos_b))
        if sa != 12 or sb != 12:
            sys.exit('merge: a position stream isn\'t float3')
        pos_a['data'] = struct.pack('<IIHHI', na + nb, (na + nb) * 12, 12, ea, fa) + pos_a['data'][16:16 + na * 12] + \
            pos_b['data'][16:16 + nb * 12]
        ind_a, ind_b = single(out, 'IndB'), single(blobs, 'IndB')
        lists = []
        for ib in (ind_a, ind_b):
            n, _, s = struct.unpack_from('<IIH', ib['data'], 0)
            lists.append(np.frombuffer(ib['data'], '<u2' if s == 2 else '<u4', count=n, offset=16).astype('<u4'))
        ia = len(lists[0])
        both = np.concatenate(lists)
        if both.max(initial=0) < 65535 and struct.unpack_from('<H', ind_a['data'], 8)[0] == 2:
            data, s, fmt = both.astype('<u2').tobytes(), 2, 57   # R16_UINT
        else:
            data, s, fmt = both.tobytes(), 4, 42                 # R32_UINT
        ind_a['data'] = struct.pack('<IIHHI', len(both), len(data), s, struct.unpack_from('<H', ind_a['data'], 10)[0], fmt) + data
        for b in blobs:
            tag = b['tag']
            if tag == 'Mesh':
                d = bytearray(b['data'])
                mat = struct.unpack_from('<h', d, 0)[0]
                if mat >= 0:
                    struct.pack_into('<h', d, 0, mat + off['MatI'])
                struct.pack_into('<i', d, 25, struct.unpack_from('<i', d, 25)[0] + ia)
                struct.pack_into('<i', d, 49, layout_id[struct.unpack_from('<i', d, 49)[0]])
                refs = mesh_refs(d)
                for k, r in enumerate(refs):
                    if r[0] == -1:
                        r[3] += na * 12
                    else:
                        r[0] += off['VerB']
                    struct.pack_into('<iIII', d, 57 + 16 * k, *r)
                mb = 57 + 16 * len(refs)
                if struct.unpack_from('<i', d, mb)[0] >= 0:
                    struct.pack_into('<i', d, mb, struct.unpack_from('<i', d, mb)[0] + off['MBuf'])
                b['data'] = bytes(d)
            elif tag == 'VLay':
                continue  # put in above, or the first model's identical layout
            elif tag in ('MatI', 'MBuf') or (tag == 'VerB' and blob_id(b) != -1):
                set_blob_id(b, blob_id(b) + off['VerB' if tag == 'VerB' else tag])
            elif tag == 'Mrph':
                # the damage morph: a model with damage buffers (MBuf) must have one (the game looks it up and crashed
                # without), and every stock model with MBufs has it (one morph, weight[0]); the first's, else this one,
                # after the skeleton as stock models have it
                if not any(x['tag'] == 'Mrph' for x in out):
                    out.insert(next((i + 1 for i, x in enumerate(out) if x['tag'] == 'Skel'), 0), b)
                continue
            else:
                continue  # Skel, IndB, the position stream, Modl: the first model's
            last = max(i for i, x in enumerate(out) if x['tag'] == tag) if any(x['tag'] == tag for x in out) else len(out) - 1
            out.insert(last + 1, b)
        modl_a, modl_b = single(out, 'Modl'), single(blobs, 'Modl')
        box = np.frombuffer(meta(modl_a, 'BBox'), '<f4').reshape(2, 3)
        box_b = np.frombuffer(meta(modl_b, 'BBox'), '<f4').reshape(2, 3)
        set_meta(modl_a, 'BBox', np.concatenate([np.minimum(box[0], box_b[0]), np.maximum(box[1], box_b[1])]).astype('<f4').tobytes())
        ta, tb = meta(modl_a, 'TRef'), meta(modl_b, 'TRef')
        if ta is not None and tb is not None:
            ids = list(struct.unpack_from(f'<{struct.unpack_from("<I", ta)[0]}I', ta, 4))
            ids += [i for i in struct.unpack_from(f'<{struct.unpack_from("<I", tb)[0]}I', tb, 4) if i not in ids]
            set_meta(modl_a, 'TRef', struct.pack(f'<I{len(ids)}I', len(ids), *ids))
        print(f'  merged: {sum(b["tag"] == "Mesh" for b in blobs)} meshes, {nb} positions, {len(lists[1])} indices')
    return write_bundle(finish(out, base_part_blobs(mount, base, part), base, part, zones=base_zones(mount, base, part),
                               keep_apart=keep_apart))


def base_car_skel(z):
    """The Skel data of the base car's skeleton.modelbin (its open zip), which most of its models carry a copy of."""
    n = next((i for i in z.namelist() if i.lower().endswith('_skeleton.modelbin')), None)
    return next(b for b in read_bundle(z.read(n))[1] if b['tag'] == 'Skel')['data'] if n else None


def hide(mount, base, part, own_skel=None):
    """The base car's part with every mesh's LOD flags 0, so it's never drawn. own_skel: the pack's own
    skeleton.modelbin (fh6_skeleton.py): a part on the base car's whole skeleton goes on that one, each mesh on the
    bone of the same name (root where it has none)."""
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
        name = next((i for i in z.namelist() if i.replace('\\', '/').lower() == part.replace('\\', '/').lower()), None)
        if not name:
            sys.exit(f'{base}.zip has no {part}')
        _, blobs = read_bundle(z.read(name))
        car_skel = base_car_skel(z) if own_skel else None
    sk = next((b for b in blobs if b['tag'] == 'Skel'), None)
    to = None
    if own_skel and sk is not None and sk['data'] == car_skel:
        old = read_skel(sk['data'])
        sk['data'] = next(b for b in read_bundle(open(own_skel, 'rb').read())[1] if b['tag'] == 'Skel')['data']
        at = {n.lower(): i for i, (n, _, _) in enumerate(read_skel(sk['data']))}
        to = [at.get(n.lower(), at.get('root', 0)) for n, _, _ in old]
    for b in blobs:
        if b['tag'] == 'Mesh':
            d = bytearray(b['data'])
            struct.pack_into('<H', d, 4, 0)
            bone = struct.unpack_from('<h', d, 2)[0]
            if to is not None and bone >= 0:
                struct.pack_into('<h', d, 2, to[bone])
            b['data'] = bytes(d)
    return write_bundle(blobs)


def polar(data, material, repeats, v_inner, v_outer):
    """A converted model whose meshes of FH2 `material` (a brake rotor's face: a flat ring) have TEXCOORD0 unwrapped
    round the disc as FH2's rotor materials want it: u `repeats` times per turn, v from `v_inner` at the inner edge
    to `v_outer` at the outer, and TANGENT0 along u (its w the handedness), as stock rotors have them. FH6 maps a
    rotor's face flat across the disc instead, so FH2's rotor textures (laid out round it) came out wrong.
    Triangles across the cut (where the angle wraps) get their own copies of the vertices on the far side, added at
    the ends of the vertex buffers (the shorter one padded so that a new vertex's number is the same in both)."""
    blobs = read_bundle(data)[1]
    if any(b['tag'] in ('MBuf', 'Skin') for b in blobs):
        sys.exit('polar: the model has per-vertex morph or skin data, which new vertices would need too')
    mats = {blob_id(b) for b in blobs if b['tag'] == 'MatI' and (material_path(b) or '').endswith('/' + norm_material(material).split('/')[-1])}
    if not mats:
        sys.exit(f'polar: no MatI of {material}')
    verbs = {blob_id(b): b for b in blobs if b['tag'] == 'VerB'}
    layouts = {blob_id(b): read_vlay(b['data']) for b in blobs if b['tag'] == 'VLay'}
    indb = next(b for b in blobs if b['tag'] == 'IndB')
    n_ind, _, istride = struct.unpack_from('<IIH', indb['data'], 0)
    if istride != 4:
        sys.exit('polar: 16-bit indices aren\'t handled')
    ind = np.frombuffer(indb['data'], '<u4', count=n_ind, offset=16).astype(np.int64).copy()
    rows = {k: np.frombuffer(v['data'], np.uint8, offset=16).reshape(-1, struct.unpack_from('<H', v['data'], 8)[0]).copy()
            for k, v in verbs.items()}
    done = 0
    for m in (b for b in blobs if b['tag'] == 'Mesh'):
        d = bytearray(m['data'])
        if struct.unpack_from('<h', d, 0)[0] not in mats or not struct.unpack_from('<H', d, 4)[0]:
            continue
        lay = layouts[struct.unpack_from('<I', d, 49)[0]]
        refs = {r[1]: r for r in mesh_refs(d)}
        offs, fmts = {}, {}
        for e in lay['elems']:
            name = (lay['names'][e[0]], e[1])
            offs[name] = (e[2], e[4] if e[4] >= 0 else sum(FORMAT_SIZE.get(f[3], 4) for f in lay['elems'][:lay['elems'].index(e)] if f[2] == e[2]))
            fmts[name] = e[3]
        if (fmts.get(('POSITION', 0)), fmts.get(('NORMAL', 0)), fmts.get(('TEXCOORD', 0)), fmts.get(('TANGENT', 0))) != (6, 10, 35, 10):
            sys.exit('polar: vertex layout not as a converted model\'s (float3 positions, half4 normals and tangents)')
        pslot, nslot = offs[('POSITION', 0)][0], offs[('NORMAL', 0)][0]
        if offs[('TEXCOORD', 0)][0] != nslot or offs[('TANGENT', 0)][0] != nslot:
            sys.exit('polar: normals, texcoords and tangents not in one stream')
        start, base, count = struct.unpack_from('<iii', d, 25)
        tri = ind[start:start + count].reshape(-1, 3)
        used = np.unique(tri)

        def row(slot, raw):
            r = refs[slot]
            return raw + base + r[3] // r[2]
        pos_rows, attr_rows = rows[refs[pslot][0]], rows[refs[nslot][0]]
        p = pos_rows[row(pslot, used)].copy().view('<f4').reshape(len(used), -1)[:, :3].astype(np.float64)
        axis = int(np.argmin(p.std(0)))
        plane = [k for k in range(3) if k != axis]
        c = (p[:, plane].max(0) + p[:, plane].min(0)) / 2
        q = p[:, plane] - c
        r = np.linalg.norm(q, axis=1)
        turn = np.arctan2(q[:, 1], q[:, 0]) / (2 * np.pi)
        rn = (r - r.min()) / max(r.max() - r.min(), 1e-9)
        at = {v: k for k, v in enumerate(used)}
        # the cut: a triangle spanning more than half a turn has vertices on both sides of it
        dup = {}
        for t in range(len(tri)):
            k = [at[v] for v in tri[t]]
            if np.ptp(turn[k]) > 0.5:
                for j, v in enumerate(tri[t]):
                    if turn[at[v]] < 0:
                        dup.setdefault(v, None)
        # new vertices: the same raw number in both streams, past the end of both
        pr, ar = refs[pslot], refs[nslot]
        first = max(len(pos_rows) - pr[3] // pr[2], len(attr_rows) - ar[3] // ar[2]) - base
        for j, v in enumerate(sorted(dup)):
            dup[v] = first + j
        for slot, key in ((pslot, refs[pslot][0]), (nslot, refs[nslot][0])):
            need = row(slot, first) + len(dup)
            have = rows[key]
            pad = np.zeros((need - len(have), have.shape[1]), np.uint8)
            src = rows[key][row(slot, np.array(sorted(dup), np.int64))] if dup else pad[:0]
            rows[key] = np.concatenate([have, pad[:need - len(have) - len(dup)], src])
        for t in range(len(tri)):
            k = [at[v] for v in tri[t]]
            if np.ptp(turn[k]) > 0.5:
                tri[t] = [dup.get(v, v) if turn[at[v]] < 0 else v for v in tri[t]]
        ind[start:start + count] = tri.ravel()
        # UVs and tangents for every vertex the mesh now uses
        allv = np.concatenate([used, np.array(sorted(dup), np.int64)])
        raws = np.concatenate([used, np.array([dup[v] for v in sorted(dup)], np.int64)])
        k = np.array([at[v] for v in allv], np.int64)
        tt = turn[k] + np.r_[np.zeros(len(used)), np.ones(len(dup))]
        u = repeats * tt
        v = v_inner + (v_outer - v_inner) * rn[k]
        ou, su = u.min(), max(np.ptp(u), 1e-6)
        ov, sv = v.min(), max(np.ptp(v), 1e-6)
        a = rows[refs[nslot][0]]
        arow = row(nslot, raws)
        to, no = offs[('TEXCOORD', 0)][1], offs[('NORMAL', 0)][1]
        tg = offs[('TANGENT', 0)][1]
        uv16 = np.stack([np.round((u - ou) / su * 65535), np.round((v - ov) / sv * 65535)], 1).astype('<u2')
        a[arow, to:to + 4] = uv16.view(np.uint8).reshape(-1, 4)
        normal = a[arow, no:no + 8].copy().view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
        circ = np.zeros((len(k), 3))
        circ[:, plane[0]], circ[:, plane[1]] = -q[k, 1], q[k, 0]
        circ /= np.maximum(np.linalg.norm(circ, axis=1, keepdims=True), 1e-9)
        radial = np.zeros((len(k), 3))
        radial[:, plane] = q[k] / np.maximum(r[k], 1e-9)[:, None]
        tangent = np.sign(repeats) * circ
        w = np.sign(np.einsum('ij,ij->i', np.cross(normal, tangent), np.sign(v_outer - v_inner) * radial))
        w[w == 0] = 1
        a[arow, tg:tg + 8] = np.c_[tangent, w].astype('<f2').view(np.uint8).reshape(-1, 8)
        struct.pack_into('<4f', d, uv_transforms_at(d), ou, su, ov, sv)
        struct.pack_into('<I', d, 45, len(allv))
        m['data'] = bytes(d)
        done += 1
        print(f'  {meta(m, "Name").decode()}: {len(used)} vertices, {len(dup)} more at the cut; u {ou:.2f}..{ou + su:.2f}, '
              f'v {ov:.3f}..{ov + sv:.3f}, radius {r.min():.3f}..{r.max():.3f}')
    if not done:
        sys.exit(f'polar: no drawn mesh of {material}')
    for key, b in verbs.items():
        hdr = bytearray(b['data'][:16])
        stride = struct.unpack_from('<H', hdr, 8)[0]
        struct.pack_into('<II', hdr, 0, len(rows[key]), len(rows[key]) * stride)
        b['data'] = bytes(hdr) + rows[key].tobytes()
    indb['data'] = indb['data'][:16] + ind.astype('<u4').tobytes() + indb['data'][16 + 4 * n_ind:]
    return write_bundle(blobs)


def glass_uv(blobs, mount, base_part):
    """A model's glass (meshes whose material glass_shader()) with TEXCOORD4 and TANGENT4 as the base car's same
    part's glass has them. FH2's glass has TEXCOORD4 as a flat projection of the pane (an affine function of
    position, exact on the 2015 Mustang GT's panes: the windshield's u across the car, v up it, each 0..1), with
    TANGENT4 along it; FH6's either hasn't one or it came out 0. So each pane gets the base part's projection (fitted
    to its glass's LOD0 vertices; the one of the same material first) and tangents made from it, then stretched so
    the model's glass spans 0..1 each way as FH2's own does (all 40 stock windscreens checked: 0..1). The base
    part's projection by itself left another car's glass part off the map or over it many times (the Panda over the
    Metro v -0.12..0.79, the T.50 over the F1 u -13.9..13.9), and the wiper masks are read in it (wiper_masks())."""
    def glass_mats(bl):
        return {blob_id(b): material_path(b) for b in bl if b['tag'] == 'MatI' and glass_shader(mount, material_path(b))}

    def mesh_rows(bl, m):
        """(vertices' raw numbers, position rows, attribute rows, refs, layout) of a mesh."""
        d = m['data']
        refs = {r[1]: r for r in mesh_refs(d)}
        ind = next(x for x in bl if x['tag'] == 'IndB')['data']
        n, _, st = struct.unpack_from('<IIH', ind, 0)
        idx = np.frombuffer(ind, '<u2' if st == 2 else '<u4', count=n, offset=16).astype(np.int64)
        start, base_v, count = struct.unpack_from('<iii', d, 25)
        tri = idx[start:start + count].reshape(-1, 3) + base_v
        return tri, refs, struct.unpack_from('<I', d, 49)[0]

    mats = glass_mats(blobs)
    if not mats:
        return blobs
    fits = {}
    if base_part:
        bmats = glass_mats(base_part)
        verbs = {blob_id(x): x['data'] for x in base_part if x['tag'] == 'VerB'}
        lays = {blob_id(x): read_vlay(x['data']) for x in base_part if x['tag'] == 'VLay'}
        top = top_lod(base_part)  # LOD0's, or the showroom's when the base part is a __SLOD model
        for m in (x for x in base_part if x['tag'] == 'Mesh'):
            mat = struct.unpack_from('<h', m['data'], 0)[0]
            if mat not in bmats or bmats[mat] in fits or not struct.unpack_from('<H', m['data'], 4)[0] & top:
                continue
            tri, refs, lay = mesh_rows(base_part, m)
            v = np.unique(tri)
            pe = {(nm, k): (f, o) for nm, k, f, o in slot_elements(lays[lay], 0, refs[0][2])}
            ae = {(nm, k): (f, o) for nm, k, f, o in slot_elements(lays[lay], 1, refs[1][2])}
            if pe.get(('POSITION', 0), (0,))[0] != 6 or ('TEXCOORD', 4) not in ae:
                continue
            pos = np.frombuffer(verbs[refs[0][0]], '<f4', offset=16).reshape(-1, refs[0][2] // 4)[v + refs[0][3] // refs[0][2], :3]
            o = ae[('TEXCOORD', 4)][1]
            raw = np.frombuffer(verbs[refs[1][0]], np.uint8, offset=16).reshape(-1, refs[1][2])[v + refs[1][3] // refs[1][2], o:o + 4]
            ou, su, ov, sv = struct.unpack_from('<4f', m['data'], uv_transforms_at(m['data']) + 64)
            uv = raw.copy().view('<u2').reshape(-1, 2) / 65535.0 * [su, sv] + [ou, ov]
            A = np.c_[pos.astype(np.float64), np.ones(len(v))]
            fits[bmats[mat]] = np.linalg.lstsq(A, uv, rcond=None)[0]
    if not fits:
        print('  note: the base part has no glass with a TEXCOORD4 to copy; the glass\'s stays as it is')
        return blobs
    verbs = {blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    lays = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    rows = {k: np.frombuffer(v['data'], np.uint8, offset=16).reshape(-1, struct.unpack_from('<H', v['data'], 8)[0]).copy()
            for k, v in verbs.items()}
    glass = [m for m in blobs if m['tag'] == 'Mesh' and struct.unpack_from('<h', m['data'], 0)[0] in mats]
    # every glass mesh's vertices' projection, and one UV transform for all of them
    work = []
    for m in glass:
        tri, refs, lay = mesh_rows(blobs, m)
        ae = {(nm, k): (f, o) for nm, k, f, o in slot_elements(lays[lay], 1, refs[1][2])}
        if ('TEXCOORD', 4) not in ae or ('TANGENT', 4) not in ae:
            sys.exit(f'{meta(m, "Name").decode()}: glass whose layout has no TEXCOORD4 or TANGENT4')
        C = fits.get(mats[struct.unpack_from('<h', m['data'], 0)[0]], next(iter(fits.values())))
        p = rows[refs[0][0]].view('<f4')[:, :3].astype(np.float64)[tri + refs[0][3] // refs[0][2]]  # (t, 3, 3)
        uv = np.c_[p.reshape(-1, 3), np.ones(p.size // 3)] @ C
        work.append((m, tri, refs, ae, p, uv.reshape(-1, 3, 2)))
    allv = np.concatenate([w[5].reshape(-1, 2) for w in work])
    lo, span = allv.min(0), np.maximum(np.ptp(allv, 0), 1e-6)
    for m, tri, refs, ae, p, uv in work:
        a = rows[refs[1][0]]
        r = tri + refs[1][3] // refs[1][2]
        o, t4, nrm = ae[('TEXCOORD', 4)][1], ae[('TANGENT', 4)][1], ae[('NORMAL', 0)][1]
        q = np.round((uv - lo) / span * 65535).astype('<u2')
        a[r.ravel(), o:o + 4] = q.reshape(-1, 2).view(np.uint8).reshape(-1, 4)
        e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)[:, None]
        tu, tv = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * inv, (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * inv
        du, dv = np.zeros((len(a), 3)), np.zeros((len(a), 3))
        for j in range(3):
            np.add.at(du, r[:, j], tu)
            np.add.at(dv, r[:, j], tv)
        v = np.unique(r)
        n = a[v, nrm:nrm + 8].copy().view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        t = du[v] - (du[v] * n).sum(1)[:, None] * n
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        w = np.where((np.cross(n, t) * dv[v]).sum(1) >= 0, 1.0, -1.0)
        a[v, t4:t4 + 8] = np.c_[t, w].astype('<f2').view(np.uint8).reshape(-1, 8)
        d = bytearray(m['data'])
        struct.pack_into('<4f', d, uv_transforms_at(d) + 64, 0.0, 1.0, 0.0, 1.0)
        m['data'] = bytes(d)
    for k, vb in verbs.items():
        vb['data'] = vb['data'][:16] + rows[k].tobytes() + vb['data'][16 + rows[k].size:]
    print(f'  glass: TEXCOORD4 and TANGENT4 of {len(glass)} meshes as the base part\'s glass has them '
          f'(its projection u {lo[0]:.2f}..{lo[0] + span[0]:.2f}, v {lo[1]:.2f}..{lo[1] + span[1]:.2f}, stretched to 0..1)')
    return blobs


UNDERBODY = 'specificuse/undercarriage.materialbin'
_UNDERBODY_FITS = {}


def _uv_streams(blobs):
    """Per mesh with a material: (blob, material Id, bone, LOD flags, triangles (t, 3) as vertex numbers,
    {(element name, index): (format, vertex buffer Id, stride, byte offset, row of vertex 0)})."""
    layouts = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    out = []
    for m in (x for x in blobs if x['tag'] == 'Mesh'):
        d = m['data']
        mat, bone, flags = struct.unpack_from('<hhH', d, 0)
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        if mat < 0 or not v:
            continue
        start, base, count = struct.unpack_from('<iii', d, 25)
        tri = idx[start:start + count].reshape(-1, 3) + base
        elems = {}
        for k, e in enumerate(v['elems']):
            off = e[4] if e[4] >= 0 else sum(FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
            ref = next((r for r in mesh_refs(d) if r[1] == e[2]), None)
            if ref is not None:
                elems[(v['names'][e[0]], e[1])] = (e[3], ref[0], ref[2], off, ref[3] // ref[2])
        out.append((m, mat, bone, flags, tri, elems))
    return out


def _globals(blobs):
    skel = next((b for b in blobs if b['tag'] == 'Skel'), None)
    return bone_globals(read_skel(skel['data'])) if skel else []


def _car_space(p, g, bone):
    return p @ g[bone][:3, :3] + g[bone][3, :3] if 0 <= bone < len(g) else p


def underbody_fit(mount, base):
    """How the base car draws FH2's underside picture (specificuse/undercarriage.materialbin's shared textures, a
    car's underside seen from below): TEXCOORD0 a flat projection from above, an affine function of the car-space
    position (u along the car, v across it). Its body_a's is (error 0 to 2.6% of the span on the S15, Escort RS
    Cosworth, 2015 Mustang GT and Huracan, the picture's length along the car); other parts' aren't always (fenders
    26-31% on the Cosworth and GT, the S15's bumper upgrades a fixed patch), so the fit is to the LOD0 vertices of
    body_a's meshes drawn with it: (C (4, 2), error over the span (2,), vertices), or None where it has none, or
    they're no flat projection."""
    if (mount, base) in _UNDERBODY_FITS:
        return _UNDERBODY_FITS[(mount, base)]
    pos, uvs = [], []
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
        for name in z.namelist():
            if not name.replace('\\', '/').lower().endswith('/body_a.modelbin'):
                continue
            data = z.read(name)
            if b'undercarriage.materialbin' not in data.lower():
                continue
            blobs = read_bundle(data)[1]
            under = {blob_id(b) for b in blobs if b['tag'] == 'MatI' and (material_path(b) or '').lower().endswith(UNDERBODY)}
            verbs = {blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
            g = _globals(blobs)
            for m, mat, bone, flags, tri, el in _uv_streams(blobs):
                pe, te = el.get(('POSITION', 0)), el.get(('TEXCOORD', 0))
                if mat not in under or not flags & 2 or not pe or not te or pe[0] != 6 or te[0] != 35:
                    continue
                v = np.unique(tri)
                p = np.frombuffer(verbs[pe[1]], np.uint8, offset=16).reshape(-1, pe[2])[v + pe[4], pe[3]:pe[3] + 12]
                raw = np.frombuffer(verbs[te[1]], np.uint8, offset=16).reshape(-1, te[2])[v + te[4], te[3]:te[3] + 4]
                ou, su, ov, sv = struct.unpack_from('<4f', m['data'], uv_transforms_at(m['data']))
                pos.append(_car_space(p.copy().view('<f4').reshape(-1, 3).astype(np.float64), g, bone))
                uvs.append(raw.copy().view('<u2').reshape(-1, 2) / 65535.0 * [su, sv] + [ou, ov])
    fit = None
    if pos and sum(len(p) for p in pos) >= 12:
        P, UV = np.concatenate(pos), np.concatenate(uvs)
        A = np.c_[P, np.ones(len(P))]
        C = np.linalg.lstsq(A, UV, rcond=None)[0]
        err = np.sqrt(((A @ C - UV) ** 2).mean(0)) / np.maximum(np.ptp(UV, 0), 1e-9)
        fit = (C, err, len(P)) if err.max() <= 0.05 else None
        if fit is None:
            print(f'  underbody: {base}\'s undercarriage TEXCOORD0 is no flat projection (error {err.round(3)}); FH6\'s stays')
    _UNDERBODY_FITS[(mount, base)] = fit
    return fit


def underbody_uv(blobs, mount, base):
    """A converted model's meshes drawn with FH2's undercarriage material (specificuse/undercarriage.materialbin)
    with TEXCOORD0 (and TANGENT0) as the base car's projection (underbody_fit()), at every LOD: FH6's own UVs are
    for FH6's underside picture, laid out otherwise, so they read FH2's in the wrong places (the S15's sills, where
    FH6's underbody runs 25 cm up the sides, showed scraps of its chassis and heat shields). Meshes whose vertices
    other materials' meshes use too are left as they are."""
    under = {blob_id(b) for b in blobs if b['tag'] == 'MatI' and (material_path(b) or '').lower().endswith(UNDERBODY)}
    if not under:
        return blobs
    fit = underbody_fit(mount, base)
    if fit is None:
        print(f'  underbody: {base} has no undercarriage projection to copy; FH6\'s TEXCOORD0 stays')
        return blobs
    C, err, nfit = fit
    verbs = {blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    rows = {k: np.frombuffer(v['data'], np.uint8, offset=16).reshape(-1, struct.unpack_from('<H', v['data'], 8)[0]).copy()
            for k, v in verbs.items()}
    g = _globals(blobs)
    streams = _uv_streams(blobs)
    # vertices' rows of the TEXCOORD0 buffers used by other materials' meshes
    others = {}
    for m, mat, bone, flags, tri, el in streams:
        te = el.get(('TEXCOORD', 0))
        if mat not in under and te:
            others.setdefault(te[1], set()).update((np.unique(tri) + te[4]).tolist())
    work, shared = [], 0
    for m, mat, bone, flags, tri, el in streams:
        pe, te, ne, ta = el.get(('POSITION', 0)), el.get(('TEXCOORD', 0)), el.get(('NORMAL', 0)), el.get(('TANGENT', 0))
        if mat not in under or not pe or not te or pe[0] != 6 or te[0] != 35:
            continue
        if others.get(te[1]) and others[te[1]] & set((np.unique(tri) + te[4]).tolist()):
            shared += 1
            continue
        local = rows[pe[1]][tri + pe[4], pe[3]:pe[3] + 12].copy().view('<f4').reshape(-1, 3, 3).astype(np.float64)
        car = _car_space(local.reshape(-1, 3), g, bone)
        uv = (np.c_[car, np.ones(len(car))] @ C).reshape(-1, 3, 2)
        work.append((m, tri, te, ne, ta, local, uv))
    if not work:
        print(f'  underbody: no undercarriage meshes of their own vertices ({shared} share them); FH6\'s TEXCOORD0 stays')
        return blobs
    allv = np.concatenate([w[6].reshape(-1, 2) for w in work])
    lo, span = allv.min(0), np.maximum(np.ptp(allv, 0), 1e-6)
    for m, tri, te, ne, ta, p, uv in work:
        a = rows[te[1]]
        r = tri + te[4]
        q = np.round((uv - lo) / span * 65535).astype('<u2')
        a[r.ravel(), te[3]:te[3] + 4] = q.reshape(-1, 2).view(np.uint8).reshape(-1, 4)
        d = bytearray(m['data'])
        struct.pack_into('<4f', d, uv_transforms_at(d), lo[0], span[0], lo[1], span[1])
        m['data'] = bytes(d)
        if not ta or not ne or ta[0] != 10 or ne[0] != 10:
            continue
        # TANGENT0 along the new u, in the model's own space (dP/du of its triangles), as glass_uv() makes TANGENT4
        b, rn = rows[ta[1]], tri + ta[4]
        e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)[:, None]
        tu, tv = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * inv, (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * inv
        du, dv = np.zeros((len(b), 3)), np.zeros((len(b), 3))
        for j in range(3):
            np.add.at(du, rn[:, j], tu)
            np.add.at(dv, rn[:, j], tv)
        v = np.unique(rn)
        # the same vertices' normals (row = vertex number + the buffer's row of vertex 0)
        n = rows[ne[1]][v - ta[4] + ne[4], ne[3]:ne[3] + 8].copy().view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        t = du[v] - (du[v] * n).sum(1)[:, None] * n
        bad = np.linalg.norm(t, axis=1) < 1e-9
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        w = np.where((np.cross(n, t) * dv[v]).sum(1) >= 0, 1.0, -1.0)
        keep = ~bad  # a vertex with no usable triangle keeps its tangent
        b[v[keep], ta[3]:ta[3] + 8] = np.c_[t[keep], w[keep]].astype('<f2').view(np.uint8).reshape(-1, 8)
    for k, vb in verbs.items():
        vb['data'] = vb['data'][:16] + rows[k].tobytes() + vb['data'][16 + rows[k].size:]
    print(f'  underbody: TEXCOORD0 of {len(work)} undercarriage meshes as {base} projects its underside picture '
          f'(fitted to {nfit} of its vertices, error {err[0]:.3f} {err[1]:.3f} of the span)' +
          (f'; {shared} sharing vertices with other materials left as FH6 has them' if shared else ''))
    return blobs


AO_FACING = 0.1  # ao_like(): a donor vertex facing the other way counts as 2 * this many metres further away


def _ao_points(blobs, lod0):
    """Per mesh with POSITION, NORMAL and TEXCOORD2 as converted models have them (float3, half4, R16G16 UNORM):
    (mesh, triangles, vertex numbers, TEXCOORD2's element, car-space positions, normals, AO map UVs). `lod0`: LOD0's
    meshes only (a __SLOD model's showroom ones: top_lod()), and not those pinned to one place (scale 0, --ao-at),
    which read nothing of the map."""
    top = top_lod(blobs)
    g = _globals(blobs)
    rows = {blob_id(x): np.frombuffer(x['data'], np.uint8, offset=16)
            .reshape(-1, struct.unpack_from('<H', x['data'], 8)[0]) for x in blobs if x['tag'] == 'VerB'}
    out = []
    for m, mat, bone, flags, tri, el in _uv_streams(blobs):
        pe, te, ne = el.get(('POSITION', 0)), el.get(('TEXCOORD', 2)), el.get(('NORMAL', 0))
        if not (pe and te and ne) or (pe[0], te[0], ne[0]) != (6, 35, 10) or lod0 and not flags & top:
            continue
        ou, su, ov, sv = struct.unpack_from('<4f', m['data'], uv_transforms_at(m['data']) + 32)
        if lod0 and su == 0 and sv == 0:
            continue
        v = np.unique(tri)
        p = rows[pe[1]][v + pe[4], pe[3]:pe[3] + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
        n = rows[ne[1]][v + ne[4], ne[3]:ne[3] + 8].copy().view('<f2').reshape(-1, 4)[:, :3].astype(np.float64)
        if 0 <= bone < len(g):
            n = n @ g[bone][:3, :3]
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        uv = rows[te[1]][v + te[4], te[3]:te[3] + 4].copy().view('<u2').reshape(-1, 2) / 65535.0 * [su, sv] + [ou, ov]
        out.append((m, tri, v, te, _car_space(p, g, bone), n, uv))
    return out


def _nearest(Q, D, chunk=512):
    """Each row of Q's nearest row of D: (index, distance). Brute force in chunks (numpy only: 20k by 12k rows in
    about a second)."""
    c = D.mean(0)
    Dt = np.ascontiguousarray((D - c).astype(np.float32).T)
    dd = (Dt * Dt).sum(0)
    q32 = (Q - c).astype(np.float32)
    idx = np.empty(len(Q), np.int64)
    for s in range(0, len(Q), chunk):
        idx[s:s + chunk] = (dd[None, :] - 2.0 * (q32[s:s + chunk] @ Dt)).argmin(1)
    return idx, np.linalg.norm(Q - D[idx], axis=1)


def ao_like(data, donor, least=0.0, image=None):
    """TEXCOORD2 (the AO map's UVs) of a converted model FH6 draws with no AO map (a widebody's body_d: FH6's
    TEXCOORD2 for it reads nothing) taken from `donor`, the converted model of its stock sibling (body_a) that reads
    one: each vertex gets the UV of the donor's LOD0 vertex nearest it in car space and facing its way (normals
    weighted by AO_FACING), so it shades as the stock part where they overlap. Read at one white place instead
    (--ao-at), the Silvia '02's widebody body drew 0.24 after FH2-style shading where its stock body draws 0.75: the
    paint's brightness changed as body kits went on. Where they overlap (within 2 cm: 88 % of that body's paint, 47 %
    of its trunk's) it draws its stock part's AO now (mean difference 0.004; the white place's 0.54). One TEXCOORD2
    transform for all its meshes, every LOD. Returns (data, (vertices, meshes, median distance, share within 2 cm)).
    shortcut: each vertex takes its nearest donor vertex's UV: a triangle across a seam of the donor's UV layout reads
    what lies between its islands (on the Silvia's mirrors, 11 % of what overlaps is off by > 0.15); choosing
    among near vertices by their neighbours' islands changed little there. Upgrade if a part shows streaks.
    `least`: a mesh with a smaller share of its vertices within 2 cm of the donor is left as it is (its UVs and its
    transform: read at one place, --ao-at, it still is). That lets the donor be the base car's own model of the part
    (fh6_car.py's ao_from_base()): FH6 has no AO maps for most of its older cars' models, and their converted
    parts, read at a white place, are drawn with no shading where FH2's own are dark. FH6's Integra '01 against
    FH2's: median 0.0 mm and 90 to 100 % within 2 cm on body, bumpers, wings, doors, glass and the interior; the
    parts FH6 made anew (engine bay, boot liner, race kit) are far off and stay as they were. The result then has two
    more numbers: (..., meshes taken, vertices in them).
    `image`: the map itself (the base car's, an array). Those far meshes then read it at one place each (level_spot(),
    TEXCOORD2's transform a constant), the level it has at their nearest points (those within 2 cm, where there are
    some); through FH6's UVs they read the map
    wherever those land. A wheel's map is in the game's shared library, so nothing pinned it to a white place first:
    the F12tdf's spokes read the F12's map's black background (3 of 255, median) with its islands showing through in
    patches, and the M3 GTR's the same (2026-12-11 in game: black splotches on both cars' rims). One more number:
    (..., meshes pinned so)."""
    dpts = _ao_points(read_bundle(donor)[1], True)
    if not dpts:
        raise SystemExit('ao-like: the donor has no LOD0 mesh reading an AO map through TEXCOORD2')
    D = np.concatenate([np.c_[p, AO_FACING * n] for *_, p, n, _ in dpts])
    duv = np.concatenate([uv for *_, uv in dpts])
    blobs = read_bundle(data)[1]
    pts = _ao_points(blobs, False)
    if not pts:
        raise SystemExit('ao-like: no mesh with a TEXCOORD2 to give UVs')
    # each stored vertex once (meshes can share a buffer's rows), then back to pts' vertices
    _, first, one = np.unique(np.concatenate([np.int64(te[1]) << 32 | (v + te[4]) for _, _, v, te, *_ in pts]),
                              return_index=True, return_inverse=True)
    k, dist = _nearest(np.concatenate([np.c_[p, AO_FACING * n] for *_, p, n, _ in pts])[first], D)
    uv, far = duv[k][one], (dist >= 0.02)[one]
    take, at = [], 0
    for _, _, v, *_ in pts:
        take.append(1 - far[at:at + len(v)].mean() >= least)
        at += len(v)
    pins, at = 0, 0
    for t, (m, _, v, *_) in zip(take, pts):
        at += len(v)
        tr = uv_transforms_at(m['data']) + 32
        if image is None or t or not any(struct.unpack_from('<4f', m['data'], tr)[1::2]):
            continue  # no map given, taken, or pinned already (--ao-at)
        h, w = image.shape
        q, near = uv[at - len(v):at], ~far[at - len(v):at]
        # where it overlaps the base part: its nearest points elsewhere are often another shape's sides (the F12tdf's
        # spokes: 36 of 145 over all their points, 96 over the quarter within 2 cm; the F12's own rim 63)
        q = q[near] if near.sum() >= 10 else q
        spot = level_spot(image, np.median(image[np.clip((q[:, 1] * h).astype(int), 0, h - 1),
                                                 np.clip((q[:, 0] * w).astype(int), 0, w - 1)]))
        d = bytearray(m['data'])
        struct.pack_into('<4f', d, tr, spot[0], 0.0, spot[1], 0.0)
        m['data'] = bytes(d)
        pins += 1
    if not any(take):
        return (write_bundle(blobs) if pins else data), (len(first), len(pts), float(np.median(dist)),
                                                         float((dist < 0.02).mean()), 0, 0, pins)
    mine = np.concatenate([np.full(len(v), t) for t, (_, _, v, *_) in zip(take, pts)])
    lo, span = uv[mine].min(0), np.maximum(np.ptp(uv[mine], 0), 1e-6)
    verbs = {blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    rows = {i: np.frombuffer(x['data'], np.uint8, offset=16).reshape(-1, struct.unpack_from('<H', x['data'], 8)[0])
            .copy() for i, x in verbs.items()}
    at = 0
    for t, (m, tri, v, te, *_) in zip(take, pts):
        at += len(v)
        if not t:
            continue
        q = np.round((uv[at - len(v):at] - lo) / span * 65535).astype('<u2')
        rows[te[1]][v + te[4], te[3]:te[3] + 4] = q.view(np.uint8)
        d = bytearray(m['data'])
        struct.pack_into('<4f', d, uv_transforms_at(d) + 32, lo[0], span[0], lo[1], span[1])
        m['data'] = bytes(d)
    for i, x in verbs.items():
        x['data'] = x['data'][:16] + rows[i].tobytes() + x['data'][16 + rows[i].size:]
    out = write_bundle(blobs)
    back = np.concatenate([b for *_, b in _ao_points(read_bundle(out)[1], False)])
    if np.abs(back - uv)[mine].max() > span.max() / 65535 + 1e-6:
        raise SystemExit('ao-like: the UVs read back aren\'t those written')
    return out, (len(first), len(pts), float(np.median(dist)), float((dist < 0.02).mean()), sum(take), int(mine.sum()),
                 pins)


def level_spot(image, level, r=2):
    """(u, v) of the middle of the evenest (2r + 1)-texel square of an AO map's image (an array) whose mean is nearest
    `level`: a mesh pinned there reads that level, its filtered neighbours alike."""
    a = np.asarray(image, np.float64)
    n = 2 * r + 1

    def box(x):
        s = np.pad(x.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        return (s[n:, n:] - s[:-n, n:] - s[n:, :-n] + s[:-n, :-n]) / n ** 2
    mean = box(a)
    spread = np.sqrt(np.maximum(box(a * a) - mean ** 2, 0.0))
    y, x = np.unravel_index(np.argmin(np.abs(mean - level) + spread), mean.shape)
    return round((x + r + 0.5) / a.shape[1], 5), round((y + r + 0.5) / a.shape[0], 5)


def uv_repeats(data, material, k):
    """How often TEXCOORD k of a converted model's meshes of FH2 `material` repeats a metre over the surface ([u, v]:
    the median gradients over their triangles, LOD0's), or None when it has none."""
    try:
        return _uv_gradients(read_bundle(data)[1], material, k)[1]
    except SystemExit:
        return None


def _uv_gradients(blobs, material, k):
    """(the meshes of FH2 `material`, [repeats a metre in u, in v]) of a converted model's blobs (uv_density())."""
    want = '/' + norm_material(material).split('/')[-1]
    mats = {blob_id(b) for b in blobs if b['tag'] == 'MatI' and (material_path(b) or '').endswith(want)}
    meshes = [m for m in blobs if m['tag'] == 'Mesh' and struct.unpack_from('<h', m['data'], 0)[0] in mats]
    if not meshes:
        sys.exit(f'uv density: no mesh of {material}')
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, st = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if st == 2 else '<u4', count=n, offset=16).astype(np.int64)
    verbs = {blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
    lays = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    grads = []
    # LOD0's meshes (flag 0x2); a showroom LOD (__SLOD) has only 0x1 ones
    lod0 = [m for m in meshes if struct.unpack_from('<H', m['data'], 4)[0] & 2] or meshes
    for m in lod0:
        d = m['data']
        refs = {r[1]: r for r in mesh_refs(d)}
        off = {(nm, kk): o for nm, kk, f, o in slot_elements(lays[struct.unpack_from('<I', d, 49)[0]], 1, refs[1][2])}
        start, base_v, count = struct.unpack_from('<iii', d, 25)
        tri = idx[start:start + count].reshape(-1, 3) + base_v
        p = np.frombuffer(verbs[refs[0][0]], '<f4', offset=16).reshape(-1, 3)[tri + refs[0][3] // 12].astype(np.float64)
        o = off[('TEXCOORD', k)]
        raw = np.frombuffer(verbs[refs[1][0]], np.uint8, offset=16).reshape(-1, refs[1][2])[tri + refs[1][3] // refs[1][2]]
        ou, su, ov, sv = struct.unpack_from('<4f', d, uv_transforms_at(d) + 16 * k)
        uv = raw[..., o:o + 4].copy().view('<u2').reshape(tri.shape + (2,)) / 65535.0 * [su, sv] + [ou, ov]
        e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
        det = g11 * g22 - g12 * g12
        ok = det > 1e-12
        for c in range(2):
            d1, d2 = uv[:, 1, c] - uv[:, 0, c], uv[:, 2, c] - uv[:, 0, c]
            a = np.where(ok, (g22 * d1 - g12 * d2) / np.where(ok, det, 1), 0)
            b = np.where(ok, (g11 * d2 - g12 * d1) / np.where(ok, det, 1), 0)
            grads.append((c, np.linalg.norm(a[:, None] * e1 + b[:, None] * e2, axis=1)[ok]))
    now = [float(np.median(np.concatenate([g for c, g in grads if c == axis]))) for axis in (0, 1)]
    if min(now) < 1e-6:
        sys.exit(f'uv density: TEXCOORD{k} doesn\'t change over the surface')
    return meshes, now


def uv_density(data, material, k, per_u, per_v, at_most=False):
    """A converted model whose meshes of FH2 `material` have TEXCOORD k scaled (its UV transform's offset and scale
    times a factor each way) so that it repeats `per_u` and `per_v` times a metre over the surface: the factors from
    the median gradient of u and v over their triangles (LOD0). For a material whose texture tiles a small pattern
    where FH6's maps a whole picture once (the rear window's heater lines: FH2's defrostlines_001 is one line, which
    stock cars repeat about 32 times a metre; spread over the GTD's window as FH6 maps it, it was one wide band).
    `at_most`: only made coarser, where it repeats more finely than that, by one factor both ways (its pattern keeps
    its shape)."""
    blobs = read_bundle(data)[1]
    meshes, now = _uv_gradients(blobs, material, k)
    fu, fv = per_u / now[0], per_v / now[1]
    if at_most:
        fu = fv = min(1.0, fu, fv)
        if fu == 1.0:
            print(f'  {material}: TEXCOORD{k} {now[0]:.0f} and {now[1]:.0f} a metre, no finer than {per_u:g} and '
                  f'{per_v:g}: left as it is')
            return write_bundle(blobs)
    for m in meshes:
        d = bytearray(m['data'])
        ou, su, ov, sv = struct.unpack_from('<4f', d, uv_transforms_at(d) + 16 * k)
        struct.pack_into('<4f', d, uv_transforms_at(d) + 16 * k, ou * fu, su * fu, ov * fv, sv * fv)
        m['data'] = bytes(d)
    print(f'  {material}: TEXCOORD{k} was {now[0]:.2f} and {now[1]:.2f} a metre, times {fu:.1f} and {fv:.1f} '
          f'({len(meshes)} meshes)')
    return write_bundle(blobs)


def see_through(mount, path):
    """Whether a library material is see-through: its own textures include an opacity (or alpha) map. Nets,
    grilles, ridged chrome and weld seams are; FH2 blends or cuts them by that map."""
    data = library_material(mount, path or '') or b''
    names = [t.decode('latin-1').lower().replace('\\', '/').split('/')[-1] for t in re.findall(rb'(?i)[ -~]{3,}?\.swatchbin', data)]
    return any('_opac' in t or '_alpha' in t for t in names)


# ---- the steering wheel

SPINDLE = 'boneSteeringWheelSpindle'


def _mesh_streams(blobs):
    """The vertex buffers ({Id: blob}) and, for each drawn mesh: (blob, bone, LOD flags, [(element name, format,
    vertex buffer Id, stride, byte offset, the rows its triangles use)] for its POSITION, NORMAL and TANGENT
    elements), read as texcoords() reads them."""
    verbs = {blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    layouts = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    out = []
    for m in (x for x in blobs if x['tag'] == 'Mesh'):
        d = m['data']
        mat, bone, flags = struct.unpack_from('<hhH', d, 0)
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        if mat < 0 or not v:
            continue
        start, base, count = struct.unpack_from('<iii', d, 25)
        local = np.unique(idx[start:start + count]) + base
        elems = []
        for k, e in enumerate(v['elems']):
            name = v['names'][e[0]]
            if name not in ('POSITION', 'NORMAL', 'TANGENT'):
                continue
            off = e[4] if e[4] >= 0 else sum(FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
            ref = next((r for r in mesh_refs(d) if r[1] == e[2]), None)
            if ref is not None:
                elems.append((name, e[3], ref[0], ref[2], off, local + ref[3] // ref[2]))
        out.append((m, bone, flags, elems))
    return verbs, out


def steering_geometry(data, bone_name=SPINDLE):
    """A converted (or stock FH2) model's steering wheel: its LOD0 meshes on `bone_name`, in car space (where the
    carbin draws the model in place): (hub, axis, rim radius, the share of the model's LOD0 vertices they are), or
    None. The axis is the direction the vertices vary least in (a wheel is a flat ring), pointing forward; the hub
    the middle of their box in the rim's plane; the radius the 98th percentile of their distance from the axis."""
    blobs = read_bundle(data)[1]
    skel = next((b for b in blobs if b['tag'] == 'Skel'), None)
    if skel is None:
        return None
    bones = read_skel(skel['data'])
    bi = next((i for i, b in enumerate(bones) if b[0] == bone_name), None)
    if bi is None:
        return None
    g = bone_globals(bones)
    verbs, meshes = _mesh_streams(blobs)
    pts, total = [], 0
    top = top_lod(blobs)  # LOD0's meshes, or the showroom's when the model is a __SLOD one
    for m, bone, flags, elems in meshes:
        pe = next((e for e in elems if e[0] == 'POSITION' and e[1] == 6), None)
        if not flags & top or pe is None:
            continue
        rows = np.frombuffer(verbs[pe[2]]['data'], np.uint8, offset=16).reshape(-1, pe[3])
        p = rows[pe[5], pe[4]:pe[4] + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
        total += len(p)
        if bone == bi:
            pts.append(p @ g[bone][:3, :3] + g[bone][3, :3])
    if not pts:
        return None
    p = np.concatenate(pts)
    c0 = p.mean(0)
    vecs = np.linalg.eigh(np.cov((p - c0).T))[1]
    axis = vecs[:, 0] * (1 if vecs[2, 0] >= 0 else -1)
    u, w = vecs[:, 2], vecs[:, 1]
    q = np.c_[(p - c0) @ u, (p - c0) @ w]
    hub = c0 + u * (q[:, 0].min() + q[:, 0].max()) / 2 + w * (q[:, 1].min() + q[:, 1].max()) / 2
    radius = float(np.percentile(np.linalg.norm(np.cross(p - hub, axis), axis=1), 98))
    return hub, axis, radius, len(p) / total


def steering_points(data, bone_name=None):
    """The car-space LOD0 points of a model's steering wheel: its meshes on `bone_name`, or with None on any bone
    named for the steering wheel (the F1's rim is on boneSteeringWheel, its spindle bone has only the hub), or None."""
    blobs = read_bundle(data)[1]
    skel = next((b for b in blobs if b['tag'] == 'Skel'), None)
    if skel is None:
        return None
    bones = read_skel(skel['data'])
    want = {i for i, b in enumerate(bones) if (b[0] == bone_name if bone_name else 'steeringwheel' in b[0].lower())}
    if not want:
        return None
    g = bone_globals(bones)
    verbs, meshes = _mesh_streams(blobs)
    top, pts = top_lod(blobs), []
    for m, bone, flags, elems in meshes:
        pe = next((e for e in elems if e[0] == 'POSITION' and e[1] == 6), None)
        if bone not in want or not flags & top or pe is None:
            continue
        rows = np.frombuffer(verbs[pe[2]]['data'], np.uint8, offset=16).reshape(-1, pe[3])
        p = rows[pe[5], pe[4]:pe[4] + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
        pts.append(p @ g[bone][:3, :3] + g[bone][3, :3])
    return np.concatenate(pts) if pts else None


def steering_surface(data, bone_name=None, step=0.003):
    """Car-space points over the surface of a model's steering wheel (steering_points()' meshes), every `step` metres
    or so across each LOD0 triangle, or None: its corners alone are sparse where a rim is smooth (the Metro 6R4's),
    which made a hand seem further off it than off a finer one."""
    blobs = read_bundle(data)[1]
    skel = next((b for b in blobs if b['tag'] == 'Skel'), None)
    if skel is None:
        return None
    bones = read_skel(skel['data'])
    want = {i for i, b in enumerate(bones) if (b[0] == bone_name if bone_name else 'steeringwheel' in b[0].lower())}
    if not want:
        return None
    g = bone_globals(bones)
    ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
    n, _, stride = struct.unpack_from('<IIH', ind, 0)
    idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
    verbs = {blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    layouts = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    top, out = top_lod(blobs), []
    for m in (x for x in blobs if x['tag'] == 'Mesh'):
        d = m['data']
        mat, bone, flags = struct.unpack_from('<hhH', d, 0)
        v = layouts.get(struct.unpack_from('<I', d, 49)[0])
        if mat < 0 or not v or bone not in want or not flags & top:
            continue
        start, base, count = struct.unpack_from('<iii', d, 25)
        if count % 3:
            continue
        for k, e in enumerate(v['elems']):
            if v['names'][e[0]] != 'POSITION' or e[3] != 6:
                continue
            off = e[4] if e[4] >= 0 else sum(FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
            ref = next((r for r in mesh_refs(d) if r[1] == e[2]), None)
            if ref is None:
                break
            rows = np.frombuffer(verbs[ref[0]]['data'], np.uint8, offset=16).reshape(-1, ref[2])
            tri = idx[start:start + count].reshape(-1, 3) + base + ref[3] // ref[2]
            if tri.max() >= len(rows):
                break
            P = rows[:, off:off + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
            P = P @ g[bone][:3, :3] + g[bone][3, :3]
            A, B, C = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
            L = np.maximum(np.maximum(np.linalg.norm(B - A, axis=1), np.linalg.norm(C - A, axis=1)),
                           np.linalg.norm(C - B, axis=1))
            for kk in np.unique(np.clip(np.ceil(L / step).astype(int), 1, 40)):
                sel = np.ceil(L / step).clip(1, 40).astype(int) == kk
                ij = [(i, j) for i in range(kk + 1) for j in range(kk + 1 - i)]
                w = np.array([(i / kk, j / kk) for i, j in ij])
                a, b, c = A[sel], B[sel], C[sel]
                out.append((a[:, None] + w[None, :, :1] * (b - a)[:, None] + w[None, :, 1:] * (c - a)[:, None]).reshape(-1, 3))
            break
    return np.concatenate(out) if out else None


def rim_at(pts, at, hub, axis):
    """Where a steering wheel's rim meets a hand's fist (`at`, the middle of its fingers' joints): the middle of the
    five points of the wheel nearest it, as (its distance from the axis, along the axis from the hub) and its distance
    from the fist; None for no points. The nearest, so the same part of the rim, whatever its size, as the wheel is
    sized (a ball of points round the fist took in more of the rim the bigger it was, 2026-12-11)."""
    from scipy.spatial import cKDTree
    axis = np.asarray(axis, np.float64) / np.linalg.norm(axis)
    pts, at = np.asarray(pts, np.float64), np.asarray(at, np.float64)
    if len(pts) < 5:
        return None
    d, i = cKDTree(pts).query(at, k=5)
    c = pts[i].mean(0)
    u = (c - hub) - ((c - hub) @ axis) * axis
    return float(np.linalg.norm(u)), float((c - hub) @ axis), float(np.mean(d))


def steer(data, hub2, axis2, radius2, bone_name=SPINDLE):
    """A converted model with its steering wheel (steering_geometry()) moved to have hub2, axis2 and radius2: the
    meshes on that bone, or every mesh where they're most of the model (a steering wheel model, with its paddles and
    buttons); car-space points p become (p - hub) * s @ R + hub2 (R turning the axis to axis2 the shortest way, s the
    rims' ratio), each in its own bone's frame, normals and tangents turned. (data, the move: hub, axis, radius,
    hub2, axis2, R, s, whether all of it moved) or (data, None)."""
    geo = steering_geometry(data, bone_name)
    if geo is None:
        return data, None
    hub6, axis6, r6, share = geo
    a, b = (np.asarray(v, np.float64) / np.linalg.norm(v) for v in (axis6, axis2))
    c = float(a @ b)
    if c < -0.5:
        return data, None
    k = np.cross(a, b)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = (np.eye(3) + K + K @ K / (1 + c)).T  # rows: v @ R turns a to b
    s = float(radius2) / r6
    hub2 = np.asarray(hub2, np.float64)
    blobs = read_bundle(data)[1]
    bones = read_skel(next(x for x in blobs if x['tag'] == 'Skel')['data'])
    bi = next(i for i, x in enumerate(bones) if x[0] == bone_name)
    g = bone_globals(bones)
    verbs, meshes = _mesh_streams(blobs)
    arrs, done = {}, {}
    everything = share >= 0.5
    for m, bone, flags, elems in meshes:
        if not everything and bone != bi:
            continue
        G = g[bone] if 0 <= bone < len(g) else np.eye(4)
        G3, t = G[:3, :3], G[3, :3]
        Gi = np.linalg.inv(G3)
        L = G3 @ R @ Gi
        for name, fmt, vid, stride, off, rows in elems:
            if vid not in arrs:
                vb = verbs[vid]['data']
                n = struct.unpack_from('<I', vb, 0)[0]
                arrs[vid] = np.frombuffer(vb, np.uint8, offset=16, count=n * stride).reshape(n, stride).copy()
            seen = done.setdefault((vid, off), set())
            rows = np.array([r for r in rows if r not in seen], np.int64)
            if not len(rows):
                continue
            seen.update(rows.tolist())
            arr = arrs[vid]
            if name == 'POSITION':
                if fmt != 6:
                    sys.exit('steer: positions aren\'t float3 (is it a converted model?)')
                p = arr[rows, off:off + 12].copy().view('<f4').reshape(-1, 3).astype(np.float64)
                car = ((p @ G3 + t) - hub6) * s @ R + hub2
                arr[rows, off:off + 12] = ((car - t) @ Gi).astype('<f4').view(np.uint8).reshape(-1, 12)
            elif fmt == 10:
                h = arr[rows, off:off + 8].copy().view('<f2').reshape(-1, 4).astype(np.float64)
                h[:, :3] = h[:, :3] @ L
                arr[rows, off:off + 8] = h.astype('<f2').view(np.uint8).reshape(-1, 8)
        if meta(m, 'BBox') is not None:
            lo, hi = np.frombuffer(meta(m, 'BBox'), '<f4').reshape(2, 3).astype(np.float64)
            corners = np.array([[(lo, hi)[(cc >> j) & 1][j] for j in range(3)] for cc in range(8)])
            moved = ((((corners @ G3 + t) - hub6) * s @ R + hub2) - t) @ Gi
            set_meta(m, 'BBox', np.concatenate([moved.min(0), moved.max(0)]).astype('<f4').tobytes())
    for vid, arr in arrs.items():
        vb = verbs[vid]
        n, _, stride = struct.unpack_from('<IIH', vb['data'], 0)
        vb['data'] = vb['data'][:16] + arr.tobytes() + vb['data'][16 + n * stride:]
    for x in blobs:  # the model's box takes in where the wheel went
        if x['tag'] == 'Modl' and meta(x, 'BBox') is not None:
            lo, hi = np.frombuffer(meta(x, 'BBox'), '<f4').reshape(2, 3).astype(np.float64)
            grow = hub2 + np.array([[-1.0, -1, -1], [1, 1, 1]]) * radius2 * 1.2
            set_meta(x, 'BBox', np.concatenate([np.minimum(lo, grow[0]), np.maximum(hi, grow[1])]).astype('<f4').tobytes())
    return write_bundle(blobs), {'hub': hub6, 'axis': a, 'radius': r6, 'hub2': hub2, 'axis2': b, 'R': R, 's': s,
                                 'all': everything}


def place(data, A, b):
    """A converted model with every vertex moved, p @ A + b (rows are points; A a turn, maybe mirrored, maybe
    scaled, by axis even): its normals
    and tangents turned by A, a tangent's handedness and the triangles' winding reversed where A mirrors, its meshes'
    and its own boxes moved with it. For a part the base car's carbin draws elsewhere than the FH6 car's does
    (calipers: carbin.model_places), so that it ends up where it is on the FH6 car. A mesh's vertices are in its
    bone's frame (a caliper's skeleton is the whole car's, headlight bones and all, but its meshes sit on <root>):
    each is moved in its own bone's frame, so the model moves as one. A vertex buffer two meshes on bones that would
    move it differently share is refused."""
    blobs = read_bundle(data)[1]
    A, b = np.asarray(A, np.float64).reshape(3, 3), np.asarray(b, np.float64)
    # a uniform scale is allowed (FH6 draws some rear calipers as the front model scaled up: the Atom's 1.125); FH2's
    # carbin matrices are rigid, so it goes into the vertices. Normals and tangents turn only (A / scale)
    scale = abs(np.linalg.det(A)) ** (1 / 3)
    # Forza Motorsport squashes a few as well (the F-Type's front calipers to 0.976 of their height, the 911 GT3
    # RS '18's rear ones 1.2 x 1.1 x 1.1: 7 calipers on 4 of its 682 cars): `squash`. The vertices take A as it
    # is; a normal goes by A's inverse transpose and a tangent by A, each kept as long as it was
    squash = scale >= 1e-6 and not np.allclose((A / scale) @ (A / scale).T, np.eye(3), atol=1e-4)
    stretch = np.linalg.svd(A, compute_uv=False) if squash else np.ones(3)
    if scale < 1e-6 or stretch.min() < 0.5 or stretch.max() > 2:
        sys.exit('place: A isn\'t a turn (mirrored or not, scaled or not, squashed by less than half)')
    mirror = np.linalg.det(A) < 0
    g = _globals(blobs)

    def frame(bone):
        """(A, b) in a bone's frame: p' = p @ A + b in the model's, with p = q @ R + t"""
        if not 0 <= bone < len(g):
            return A, b
        R, t = g[bone][:3, :3], g[bone][3, :3]
        if not np.allclose(R @ R.T, np.eye(3), atol=1e-4):
            sys.exit(f'place: bone {bone} scales its meshes')
        Ri = R.T
        return R @ A @ Ri, (t @ A + b - t) @ Ri
    layouts = {blob_id(x): read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
    verbs = {blob_id(x): x for x in blobs if x['tag'] == 'VerB'}
    meshes = [x for x in blobs if x['tag'] == 'Mesh']
    use, moves = {}, {}
    for m in meshes:
        mv = frame(struct.unpack_from('<h', m['data'], 2)[0])
        for r in mesh_refs(m['data']):
            use.setdefault(r[0], (struct.unpack_from('<I', m['data'], 49)[0], r[1]))
            had = moves.setdefault(r[0], mv)
            if not (np.allclose(had[0], mv[0], atol=1e-6) and np.allclose(had[1], mv[1], atol=1e-6)):
                sys.exit('place: meshes on bones that move differently share a vertex buffer')
    for vid, (lay, slot) in use.items():
        vb = verbs[vid]
        A_, b_ = moves[vid]
        n, _, stride = struct.unpack_from('<IIH', vb['data'], 0)
        arr = np.frombuffer(vb['data'], np.uint8, offset=16, count=n * stride).reshape(n, stride).copy()
        for name, _, fmt, off in slot_elements(layouts[lay], slot, stride):
            if name == 'POSITION':
                if fmt != 6:
                    sys.exit('place: positions aren\'t float3 (is it a converted model?)')
                p = arr[:, off:off + 12].copy().view('<f4').reshape(n, 3).astype(np.float64)
                arr[:, off:off + 12] = (p @ A_ + b_).astype('<f4').view(np.uint8).reshape(n, 12)
            elif name in ('NORMAL', 'TANGENT'):
                if fmt != 10:
                    sys.exit(f'place: {name} format {fmt}, expected half4')
                h = arr[:, off:off + 8].copy().view('<f2').reshape(n, 4).astype(np.float64)
                if squash:
                    was = np.linalg.norm(h[:, :3], axis=1, keepdims=True)
                    v = h[:, :3] @ (np.linalg.inv(A_).T if name == 'NORMAL' else A_)
                    h[:, :3] = v * was / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
                else:
                    h[:, :3] = h[:, :3] @ (A_ / scale)
                if name == 'TANGENT' and mirror:
                    h[:, 3] = -h[:, 3]
                arr[:, off:off + 8] = h.astype('<f2').view(np.uint8).reshape(n, 8)
        vb['data'] = vb['data'][:16] + arr.tobytes() + vb['data'][16 + n * stride:]
    if mirror:
        indb = next(x for x in blobs if x['tag'] == 'IndB')
        n_i, _, istride = struct.unpack_from('<IIH', indb['data'], 0)
        if n_i % 3 or any(struct.unpack_from('<i', m['data'], 25)[0] % 3 or struct.unpack_from('<i', m['data'], 33)[0] % 3
                          for m in meshes):
            sys.exit('place: the index buffer isn\'t whole triangles')
        ind = np.frombuffer(indb['data'], '<u2' if istride == 2 else '<u4', count=n_i, offset=16).reshape(-1, 3)[:, [0, 2, 1]]
        indb['data'] = indb['data'][:16] + ind.tobytes() + indb['data'][16 + n_i * istride:]

    def moved(box, A_, b_):
        corners = np.array([[box[(c >> k) & 1][k] for k in range(3)] for c in range(8)]) @ A_ + b_
        return np.concatenate([corners.min(0), corners.max(0)]).astype('<f4').tobytes()
    # a mesh's box is in its bone's frame, as its vertices are; the model's in the model's
    for x in meshes + [x for x in blobs if x['tag'] == 'Modl']:
        if meta(x, 'BBox') is not None:
            mv = frame(struct.unpack_from('<h', x['data'], 2)[0]) if x['tag'] == 'Mesh' else (A, b)
            set_meta(x, 'BBox', moved(np.frombuffer(meta(x, 'BBox'), '<f4').reshape(2, 3).astype(np.float64), *mv))
    return write_bundle(blobs)


def main():
    args = sys.argv[1:]
    # --keep-paint <MatI name>: car paint in FH6's second or third colour, kept a MatI of its own (convert and merge)
    # --skel <the pack's own skeleton.modelbin>: models on the base car's whole skeleton go on it (convert and hide)
    # --plate-text <text>: what the number plate reads (convert: plate_text())
    # --plate-later: the plate's characters are left as FH6 has them; the build writes the text when the models are
    #   all made, and keeps them without it too, so it can be changed afterwards (fh6_plate.py)
    keep_apart, rest_args, own_skel = [], [], None
    PLATE['later'] = False
    while args:
        a = args.pop(0)
        if a == '--keep-paint' and args:
            keep_apart.append(args.pop(0))
        elif a == '--skel' and args:
            own_skel = args.pop(0)
        elif a == '--plate-text' and args:
            PLATE['text'] = args.pop(0)
        elif a == '--plate-later':
            PLATE['later'] = True
        else:
            rest_args.append(a)
    args = rest_args
    if args[:1] == ['density'] and (len(args) == 6 or len(args) == 7 and args[6] == 'max'):
        data = uv_density(open(args[1], 'rb').read(), args[2], int(args[3]), float(args[4]), float(args[5]),
                          len(args) == 7)
        read_bundle(data)
        open(args[1], 'wb').write(data)
        return
    if args[:1] == ['place'] and len(args) == 14:
        nums = [float(x) for x in args[2:]]
        data = place(open(args[1], 'rb').read(), nums[:9], nums[9:])
        read_bundle(data)
        open(args[1], 'wb').write(data)
        print(f'{args[1]}: moved' + (' (mirrored)' if np.linalg.det(np.reshape(nums[:9], (3, 3))) < 0 else ''))
        return
    if args[:1] == ['ao-like'] and len(args) in (4, 5, 6):
        image = None
        if len(args) == 6:  # the map itself (ao_like()'s `image`)
            import swatchbin
            image = np.asarray(swatchbin.decode_fh2(open(args[5], 'rb').read()).convert('L')).astype(np.int64)
        data, (nv, nm, med, near, took, tv, pins) = ao_like(open(args[1], 'rb').read(), open(args[2], 'rb').read(),
                                                            float(args[4]) if len(args) >= 5 else 0.0, image)
        read_bundle(data)
        open(args[3], 'wb').write(data)
        print(f'{args[3]}: TEXCOORD2 (the AO map\'s UVs) of {nv} vertices in {nm} meshes from '
              f'{os.path.basename(args[2])}\'s nearest (median {med * 100:.1f} cm away, {near * 100:.0f}% within 2 cm)'
              + (f'; {took} of the {nm} meshes took them ({tv} vertices), the others are too far and stay as they were'
                 if len(args) >= 5 else '')
              + (f'; of those, {pins} now read the map at one place each, its level where they are nearest'
                 if pins else ''))
        if len(args) >= 5 and not took and not pins:
            sys.exit(3)  # nothing taken: the caller keeps what it had
        return
    if args[:1] == ['polar'] and len(args) == 6:
        data = polar(open(args[1], 'rb').read(), args[2], float(args[3]), float(args[4]), float(args[5]))
        read_bundle(data)
        open(args[1], 'wb').write(data)
        print(f'{args[1]}: {args[2]} unwrapped round the disc')
        return
    if args[:1] == ['merge'] and len(args) >= 7:
        mount, base, part, dst = args[1:5]
        data = merge(mount, base, part, [open(p, 'rb').read() for p in args[5:]], keep_apart)
        read_bundle(data)
        os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
        open(dst, 'wb').write(data)
        print(f'{dst}: {len(args) - 5} models in one, {len(data)} bytes')
        return
    if args[:1] == ['donors'] and len(args) == 5:
        zips = [s[0] for s in donor_cache(args[1])[1]]
        with open(args[2], 'w', encoding='utf-8') as f:
            json.dump(donor_scan(args[1], zips[int(args[3])::int(args[4])]), f)
        return
    if args[:1] == ['hide'] and len(args) == 5:
        data = hide(*args[1:4], own_skel)
        os.makedirs(os.path.dirname(os.path.abspath(args[4])), exist_ok=True)
        open(args[4], 'wb').write(data)
        print(f'{args[4]}: {args[3]} with every mesh\'s LOD flags 0')
        return
    overrides, map_csv, rest, keep_place, lods, ao_at, tiles, lamp_from, params = [], None, [], False, {}, None, {}, {}, {}
    interior, liveries, gauges, surfaces, lenses = False, {}, {}, {}, {}
    patterns, glasses, finishes, carbons, lampfaces, woods = {}, {}, {}, {}, {}, {}
    glows = {}
    lit_glass, lit_lens, unlit, tail_brake = set(), set(), set(), set()
    fixed = False
    while args:
        a = args.pop(0)
        if a == '--material':
            overrides.append(args.pop(0))
        elif a == '--map':
            map_csv = args.pop(0)
        elif a == '--keep-place':
            keep_place = True
        elif a == '--fixed':
            fixed = True
        elif a == '--interior':
            interior = True
        elif a == '--lods':
            frm, _, to = args.pop(0).partition('=')
            lods[int(frm, 0)] = int(to, 0)
        elif a == '--ao-at':
            ao_at = tuple(float(x) for x in args.pop(0).split(','))
        elif a == '--ao-shift':
            ao_at = ('shift', float(args.pop(0)))
        elif a == '--param':
            name, _, spec = args.pop(0).partition('=')
            pname, _, vals = spec.partition(':')
            params.setdefault(name, []).append((pname, tuple(float(x) if '.' in x else int(x) for x in vals.split(','))))
        elif a == '--lamp':
            name, _, spec = args.pop(0).partition('=')
            lamp_from[name] = spec
        elif a == '--tile':
            name, _, f = args.pop(0).rpartition('=')
            tiles[name] = tuple(float(x) for x in f.split(','))
        elif a == '--livery':
            pic, _, spec = args.pop(0).partition('=')
            diff, _, opac = spec.partition('|')
            if not diff or not opac:
                sys.exit(f'--livery {pic}: give <FH6 picture>=<colour map>|<opacity map>')
            liveries[pic.lower()] = (diff, opac)
        elif a == '--gauge':
            pic, _, spec = args.pop(0).partition('=')
            day, _, night = spec.partition('|')
            if not day or not night:
                sys.exit(f'--gauge {pic}: give <FH6 day picture>=<day map>|<night map>')
            gauges[pic.lower()] = (day, night)
        elif a == '--lit-glass':
            lit_glass.add(int(args.pop(0), 16))
        elif a == '--lit-lens':
            lit_lens.add(int(args.pop(0), 16))
        elif a == '--unlit':
            unlit.add(int(args.pop(0), 16))
        elif a == '--tail-brake':
            tail_brake.add(int(args.pop(0), 16))
        elif a == '--lens':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split('|')
            if spec != 'flat' and len(v) != 5:
                sys.exit(f'--lens {key}: give flat, or <normal picture>|<opacity picture>|<u>,<v>|<turn>|<r>,<g>,<b>')
            lenses[int(key, 16)] = spec if spec == 'flat' else (
                v[0], v[1], None if v[2] == '-' else tuple(float(x) for x in v[2].split(',')), float(v[3]),
                None if v[4] == '-' else tuple(float(x) for x in v[4].split(',')))
        elif a == '--pattern':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split('|')
            if len(v) != 5:
                sys.exit(f'--pattern {key}: give <normal picture|flat|->|<gloss picture|->|<u>,<v>|<strength>|<GlossA|->,<GlossB|->')
            g = v[4].split(',')
            patterns[int(key, 16)] = (v[0], v[1], tuple(float(x) for x in v[2].split(',')), float(v[3]),
                                      None if g[0] == '-' else float(g[0]), None if g[1] == '-' else float(g[1]))
        elif a == '--glass':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split('|')
            glasses[int(key, 16)] = (tuple(float(x) for x in v[0].split(',')), float(v[1]), float(v[2]), float(v[3]))
        elif a == '--wood':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split('|')
            woods[int(key, 16)] = (v[0], v[1], tuple(float(x) for x in v[2].split(',')), float(v[3]), float(v[4]))
        elif a == '--glow':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split('|')
            glows[int(key, 16)] = (v[0], v[1], tuple(float(x) for x in v[2].split(',')), float(v[3]), int(v[4]),
                                   tuple(float(x) for x in v[5].split(',')))
        elif a == '--lampface':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split('|')
            lampfaces[int(key, 16)] = (v[0], tuple(float(x) for x in v[1].split(',')), float(v[2]), float(v[3]),
                                       tuple(float(x) for x in v[4].split(',')))
        elif a == '--carbon':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split('|')
            carbons[int(key, 16)] = (tuple(float(x) for x in v[0].split(',')), float(v[1]),
                                     None if v[2] == '-' else tuple(float(x) for x in v[2].split(',')),
                                     tuple(float(x) for x in v[3].split(',')))
        elif a == '--finish':
            key, _, spec = args.pop(0).partition('=')
            finishes[int(key, 16)] = tuple((n, tuple(float(x) for x in v.split(','))) for n, _, v in
                                           (s.partition('=') for s in spec.split(';')))
        elif a == '--surface':
            key, _, spec = args.pop(0).partition('=')
            v = spec.split(',')
            surfaces[int(key, 16)] = (None if v[0] == '-' else (float(v[0]), float(v[1]), float(v[2])), v[3] == '1',
                                      float(v[4]) if len(v) > 4 and v[4] != '-' else None)
        else:
            rest.append(a)
    if len(rest) != 6 or not map_csv:
        sys.exit(__doc__.split('\n\n')[1])
    mount, base, part, conv, orig, dst = rest
    data = convert(mount, base, part, None if conv == '-' else open(conv, 'rb').read(), open(orig, 'rb').read(),
                   map_csv, overrides, keep_place, lods, ao_at, tiles, lamp_from, params, interior, liveries, gauges,
                   keep_apart, own_skel, surfaces, lenses, fixed=fixed, lit_glass=lit_glass,
                   lit_lens=lit_lens, unlit=unlit, patterns=patterns, glasses=glasses, finishes=finishes, carbons=carbons, lampfaces=lampfaces, woods=woods,
                   glows=glows, tail_brake=tail_brake)
    read_bundle(data)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    open(dst, 'wb').write(data)
    print(f'{dst}: {len(data)} bytes')


if __name__ == '__main__':
    main()
