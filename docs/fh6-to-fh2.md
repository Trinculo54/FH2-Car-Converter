# Porting a Forza Horizon 6 car to Forza Horizon 2

> These notes are the development log, kept as written. Folders such as `fm-probe\`, `fh5-probe\`, `fh6-close\` and
> `matview\` are the author's working folders for one-off checks, and test drops are builds handed over for a run in
> game; neither is part of this repo.


This is a reference for turning a Forza Horizon 6 car into a car pack for the FH2 Mod Platform, engine sound
included. It covers both games' formats, what has to change and why, and the rules the game enforces.

The worked example is FH6's 2025 Ford Mustang GTD (`FOR_MustangGTD_25`, FH6 car 4270). It is built over FH2's 2015
Ford Mustang GT (`FOR_MustangGT_15`, car 2155) as the pack car `FOR_MustangGTD25`.

| Tool | What it does |
|---|---|
| `tools\fh6_car.py` | The converter: does all of this for any FH6 car, by general rules ([converter.md](converter.md)). Its page is `tools\converter_page.py`. |
| `tools\make_car_pack.py` | Builds a pack from its `pack.ini`: the car zip, thumbnails, SQL, part-Id list, engine sound folder. |
| `tools\fh6_model.py` | Converts an FH6 `.modelbin` into an FH2 one over a base car's part. Also `hide`, `merge`, `polar`, `density` and `place`. |
| `tools\fh6_plate.py` | The number plate's text: writes it into a build's models last, changes it on a finished build, and draws the plate for the page (section 3.14). |
| `tools\swatchbin.py` | Reads and writes FH2 textures (thumbnails, AO maps, BC maps with mips, dash textures). Reads FH6 textures. |
| `tools\carbin.py` | Reads a carbin: part Ids, each model's MatIs and paint zones, AO maps, placements. |
| `tools\carspecs.py` | SQL for an engine, weight, tyres, track and ratings of the car's own, from published specs. |
| `tools\fh6specs.py` | SQL for the car's stock physics, from FH6's database. |
| `packs\mustang-gtd\make_model.py` | The GTD's part table: which FH6 model goes where, with which fixes. A template for other cars. |
| SynthWrapper `tools\fh6_grains_to_fh2.py` | Converts decrypted FH6 grain sets into float32 audio. |
| SynthWrapper `tools\make_manifest.py` | Writes the `.synth` manifest and converts the one-shots. |
| `SynthWrapper.dll` | A platform mod that plays FH6 engine sounds in FH2 with a synth of its own. |

The Python tools need Python 3 with numpy and Pillow.

The tools read both games' installed files. What they write is converted game files, so pack sources keep it out
of git (`packs/*/model/`, `packs/*/from-game/`, `packs/*/engine-synth/`). Each modder builds those from their own
installs.

Exe addresses in this document are for the FH2 PC build the platform supports (`forza_durango_release_final.exe`,
24 Nov 2015, image base 0x140000000). They are given only where they help someone reverse-engineering the game,
mostly for engine audio.

## Contents

1. [Overview](#1-overview)
2. [Where things are](#2-where-things-are)
3. [Models](#3-models)
4. [Materials](#4-materials)
5. [Textures](#5-textures)
6. [Car data](#6-car-data)
7. [Database and physics](#7-database-and-physics)
8. [Engine sound](#8-engine-sound)
9. [Rules the game enforces](#9-rules-the-game-enforces)
10. [Known gaps and open questions](#10-known-gaps-and-open-questions)

## 1. Overview

### What a car pack is

A car pack is a folder in `<Azimuth>\fh2-cars\`. The FH2 Mod Platform (2.9.0 or later, on Azimuth 1.0 or later,
without Extra Options) reads it at each start.

```
fh2-cars\<pack>\
  pack.ini                                    the pack, and the cars it adds
  <car>.sql                                   the car's database rows ({car:<car>} where its Id goes)
  <car>.part-ids.txt                          where its carbin names part rows of its own
  media\cars\<car>.zip                        the car, laid out as FH2's own car zips
  media\Stripped\RC1\Thumbnail_<car>_Big.swatchbin
  media\Stripped\RC1\Thumbnail_<car>_Small.swatchbin
  engine-synth\<car>.synth and its audio      optional: the FH6 engine sound, for SynthWrapper
```

At each start the platform:

- gives each new car an Id (the lowest free one from 3000) and keeps it for good in `fh2-mods\platform-car-ids.txt`;
- runs the pack's SQL on its own copy of the game database, each pack in a transaction of its own;
- turns car names given as text into string-table keys;
- hard-links the pack's `media` into Azimuth's temporary drive (`T:\fh2-platform\packs\<pack>\`; copies when the
  pack is on another drive) and adds its zips to a merged `zipmanifest.xml`;
- sets the car's own part Ids in its copy of the carbin (`<car>.part-ids.txt`);
- serves an engine sound bank under the car's own sound name, and lists the car for SynthWrapper.

Nothing is written to the game folder. The platform's `docs\car-packs.md` has the details.

The GTD's `pack.ini`:

```ini
[pack]
name = Mustang GTD
version = 0.1
author = <you>

[car FOR_MustangGTD25]
base = FOR_MustangGT_15
name = Mustang GTD
short = Ford Mustang GTD '25
year = 2025
price = 325000
thumbnail = from-game/gtd.png
model = model
fh6 = FOR_MustangGTD_25
engine_sound = FOR_MustangGTD25_FH6
engine_sound_base = FOR_MustangGT500_13
engine_synth = engine-synth/FOR_MustangGTD_25.synth
engine_name = 5.2L V8 - DSC
```

The platform reads `[pack]`'s `name` and `version`, the `[car <media name>]` sections, each car's `name`, and the
three engine sound keys. The other keys are for `make_car_pack.py`.

Building it, from the repo's root:

```
python packs\mustang-gtd\make_model.py <FH6 car folder> <FH2 Mount> <material map .csv> <FH6 Content>
python tools\swatchbin.py fh6 "<FH6 Content>" 4270 packs\mustang-gtd\from-game\gtd.png
python tools\make_car_pack.py <FH2 Mount> packs\mustang-gtd <Azimuth>\fh2-cars\mustang-gtd --fh6 "<FH6 Content>"
```

The FH6 car folder is the FH6 car zip, extracted. `make_model.py` reports any model that doesn't convert and leaves
the base car's in its place.

### The route

```
FH6 car zip (models) ──────► fh6_model.py, per part ───┐
FH6 textures ──────────────► swatchbin.py ─────────────┼─► model\  (FH2 files, base car's paths)
FH6 Locators.xml ──────────► make_model.py ────────────┘        │
stock FH2 base car (zip, carbin, skeleton, animations, rows) ───┼─► make_car_pack.py ─► the pack
FH6 database ──────────────► fh6specs.py (stock physics) ───────┘
FH6 grain sets, one-shots ─► fh6_grains_to_fh2.py, make_manifest.py ─► engine-synth\ ─► SynthWrapper
```

1. The pack car is a copy of a stock FH2 base car under a new media name. It keeps the base car's carbin,
   skeleton, animations, shaders, upgrades and database rows.
2. Each FH6 model is converted and takes the place of the base car's model for the same part. Base parts the FH6
   car hasn't got are hidden. Parts the FH6 car keeps in more files are merged into one. With the base car's
   carbin, a model FH6 draws only with an upgrade fitted (another upgrade of a part, another car body), though named
   as a stock one, isn't merged into a part the base car has: it would be on the stock car (the Unimog's caravan
   body and two light bars, all at once). The kits and bodies make it where FH2 has a place for it.
3. FH6's materials don't exist in FH2. Each one gets an FH2 stand-in from a material map, with overrides per part.
4. Textures a stand-in can't supply (AO maps, the interior LOD, grilles, lamps, symbol sheets) go into the base
   car's own texture files, which keep their paths and GUIDs.
5. FH6's stock physics go into the database on the car's own body, engine and drivetrain. Upgrades stay the
   base car's.
6. FH6's granular engine sound is converted and played by SynthWrapper. Without SynthWrapper the car sounds like
   the car whose sound bank it borrows.

Pick a base car of the same body style. The new car uses its skeleton and its door, hood, trunk, wiper and gauge
animations.

ForzaTech Studio isn't needed. Its FH6-to-FH2 model conversion (0.9.2) only does the structural step (section
3.3). It leaves materials, positions, normals and bone numbers wrong, and it left some models unconverted.
`fh6_model.py` does the structural step itself when given `-` for the converted file. On the GTD's hood its
output is byte for byte the same as ForzaTech Studio's.

### Formats and versions

| | FH2 | FH6 |
|---|---|---|
| Grub bundle (`burG`) | 1.0 | 1.1 |
| carbin | 5 | 7 |
| Modl | 1.1 | 1.4 |
| Mesh | 1.7 | 1.12 |
| VLay | 1.1 | 1.1 (other contents) |
| VerB | 1.0 | 1.1 |
| IndB | 1.0 | 1.0 |
| MBuf (damage) | 1.0 | 1.1 |
| MatI | 1.0, small MTPR | 1.0, large MTPR |
| Skel | 0.0 | 1.0 |
| Mrph | 0.0 | 0.0 |
| Skin | none | 1.1 |
| TXCB (textures) | 2.0, Xbox One tiled | 0.0, row order |
| Materials | MATL 1.0 + MTPR 2.0, FM5-era library (3,493) | `_fmnext` PBR library |
| Animations | Granny `.gr2`, `.gsf` | `.skeld`, `.clipd` |
| Lights.bin, LightPresets.bin | `DEADBEEF` (9 groups), `LDFB` 1 | 8 groups, `LDFB` 3 |
| Engine audio | FMOD Studio 1.x banks (0x2E), FSB5 MPEG loops | granular grain sets; FMOD 2.x banks (0x92) |
| Database | SQLite `gamedbRC.slt` | SQLite `gamedbRC.sqlite` (`gamedbRC.slt` is encrypted) |

FH2 and FM5 car files are the same format, every block at the same version. FM5's 3,258 library materials are all
in FH2's library.

FH6 car files FH2 doesn't read: `physicsdefinition.bin`, `aovolumetexture.bin`, `IKAnchorBones.xml`,
`ManufacturerColors.bin` and `Manifest.xml`. `Manifest.xml` is still useful: it lists every part's models and
textures. FH2 does read `Locators.xml` from the car zip (section 6.3).

## 2. Where things are

### FH6 (`<FH6>\Content\`)

| What | Where | Notes |
|---|---|---|
| Car | `media\cars\<car>.zip` | Plain zip (stored and deflate). Reads directly. |
| Shared library | `media\cars\_library\Materials.zip`, `Textures.zip` | `_fmnext\...` materials, library textures. |
| Database | `media\Stripped\gamedbRC.sqlite` | Plain SQLite. Open it read-only. |
| Car names | `media\Stripped\StringTables\<language>.zip`, `Data_Car.str` | Not LSB2: all display names, then all short names, in the order of `IDS_DisplayName_<id>`. Gives a car's Id. |
| Thumbnails | `media\Stripped\RC<n>HiRes.zip`, `thumbnail_<id>_Big.swatchbin` | 1340 x 752. `RC<n>.zip` has a 670 x 376 one. |
| Car engine sound | `media\audio\modularcars\<car>-Engine.xml` | Grain sets per channel and upgrade level, one-shot choices. |
| Part sound tables | `media\audio\cars\ModularCarConfig.xml` | PartLevelTables by profile and upgrade level. |
| Grain sets | `media\audio\enginesynth\G_<set>.zip` + `G_<set>.xml` | Zips use compression method 22 (encrypted). The XML is plain. |
| One-shot banks | `media\audio\fmodbanks\<name>.bank`, `<name>.assets.bank` | FMOD 2.x. The `.assets.bank` holds plain FSB5 Vorbis. |

### FH2 (`<FH2>\Mount\`)

| What | Where | Notes |
|---|---|---|
| Car | `media\cars\<MediaName>.zip` | Needs a line in `media\zipmanifest.xml`. |
| Shared library | `media\cars\_library\Materials.zip`, `Textures.zip`, `DefaultLightControllers.xml` | 3,493 materials. |
| Shaders | `media\_library\Shaders.zip` | Car and interior (`int_*`) shaders. |
| Database | `media\Stripped\gamedbRC.slt` | Plain SQLite, about 290 tables. |
| Car names | `media\Stripped\StringTables\<language>.zip`, `Data_Car.str` | LSB2 string table. Read as `Stripped\StringTables\EN\Data_Car.str`. |
| Thumbnails | `media\Stripped\RC<n>.zip`, `Thumbnail_<id>_Big.swatchbin`, `_Small.swatchbin` | |
| Engine sound | `media\audio\fmodanthem\durango\PG_<Data_Engine.MediaName>.bank` | 351 banks. |
| Car audio settings | `media\audio\cars\<car>.xml` | Only PhysicsModulation (CamshaftRPMScalar, turbo clamp). |

### The platform and SynthWrapper (`<Azimuth>\`)

| What | Where |
|---|---|
| Packs | `fh2-cars\<pack>\` |
| Log | `fh2-mods\platform.log` (SynthWrapper's lines start `[SynthWrapper]`) |
| Car Ids, kept for good | `fh2-mods\platform-car-ids.txt` |
| Pack engine sounds, for SynthWrapper | `fh2-mods\platform-engine-synths.txt` |
| The platform's layer (the game's `T:\`) | `data\titles\1A96545B\tmp\fh2-platform\media\` and `...\packs\<pack>\` |
| SynthWrapper settings | `fh2-mods\SynthWrapper\SynthWrapper.ini` |
| SynthWrapper sounds for cars that aren't in packs | `fh2-mods\SynthWrapper\EngineSynth\` |

The game reads files only through Azimuth's drives: `game:\` (the `Mount` folder) and `T:\`. A host path such as
`D:\...` isn't found. A `game:\` path with `..` in it stops the game.

## 3. Models

### 3.1 The Grub bundle

A `.modelbin` (and a `.swatchbin`, `.materialbin` and MatI) is a Grub bundle.

- Header, 1.0 (FH2): `burG`, u8 1, u8 0, u16 blob count, u32 header size, u32 total size. Blob entries start at
  0x10.
- Header, 1.1 (FH6): 4 bytes longer. The blob count is a u32 at 0x10 and the entries start at 0x14.
- Blob entry, 24 bytes: tag (4 characters, reversed), u8 major, u8 minor, u16 metadata count, u32 metadata offset,
  u32 data offset, u32 size, u32 unpacked size. Car blobs aren't compressed (size = unpacked size).
- Metadata follows the entries, each blob's in turn: entries of (tag, u16 size << 4 | version, u16 offset from
  the entry), then their values. The header is padded to 4 bytes, and each blob's data starts at a multiple of 4.
- Metadata tags used here: `Id  ` (i32), `Name`, `BBox` (min and max, 2 x 3 f32), `TRef`.

`fh6_model.py`'s writer reproduces all 343 stock models of 4 cars byte for byte.

### 3.2 A car's models

- Models live under `scene\Exterior\<group>\`, `scene\interior\<group>\` and `scene\_library\Scene\` (brakes,
  undercarriage, wheels). FH6 uses the same layout with `Scene\Interior\`.
- `<part>__SLOD.modelbin` is a part's showroom LOD.
- The 2015 Mustang GT has 89 models. The GTD has 103, plus a proxy LOD and a skeleton model, which FH2 doesn't use.
- FH6 carried older cars' meshes forward unchanged: the same names, LODs and index counts. Only the materials are
  new. This is what the material map is built on (section 4.1).

### 3.3 Mesh 1.12 to 1.7

FH2's Mesh 1.7:

| Offset | Type | Field |
|---|---|---|
| 0 | i16 | material: a MatI's `Id ` (-1 for shadow meshes) |
| 2 | i16 | bone |
| 11 | u8 | skinning element count (0: not skinned) |
| 25 | i32 | start index |
| 29 | i32 | base vertex |
| 33 | i32 | index count |
| 45 | u32 | vertex count |
| 49 | u32 | vertex layout (VLay) Id |
| 53 | u32 | vertex buffer reference count |
| 57 | 16 each | references: i32 VerB Id, u32 slot, u32 stride, u32 byte offset |
| then | 16 | i32 damage buffer (MBuf) Id, i32 Skin Id, 8 bytes |
| then | 5 x 16 | UV transforms for TEXCOORD0-4: f32 offset_u, scale_u, offset_v, scale_v |

Each mesh also has u16 LOD flags: bit 0 the showroom LOD, bits 1-6 LOD0-5.

FH6's Mesh 1.12 to 1.7 (what ForzaTech Studio does, and `structural()`):

- FH6's four int16 at 0 become one, the material. FH6's material is the second of the four.
- The next 10 bytes stay (FH6's bone is the int16 at 8).
- A u32 at 18, the morph target count (at most 2 in any FH6 mesh), becomes a u8. FH6's skinning count is byte 17.
- 36 bytes stay.
- A u32 count and that many u32s, which FH2 hasn't got, are dropped.
- The layout Id and reference count stay. Each reference loses a fifth u32.
- The damage buffer Id, 12 bytes and the five UV transforms stay. FH6's last 32 bytes are dropped.

ForzaTech Studio's output sets every mesh's material to -1. Take it from the FH6 mesh.

Forza Motorsport (2023)'s Mesh 1.8 is FH2's 1.7 as it is, its material first, with 32 bytes at the end
(PositionScale and PositionTranslate, as 1.9 and 1.12 have). `mesh_17()` takes it: the 911 GT3 RS's body and hood
from that game convert as FH6's do (`docs/forza-motorsport.md` has the rest of that game's differences).

### 3.4 Modl and its counts

Modl 1.1 starts with four counts, and the game goes by them:

| Offset | Count |
|---|---|
| 0 | meshes |
| 2 | buffers: IndB, VerB, MBuf, Skin and ConB blobs |
| 4 | vertex layouts |
| 6 | MatIs |

- A MatI count that doesn't match leaves the car loading for ever.
- A buffer count lower than the real one crashes the game: it keeps the buffers in an array of that size.
- FH6's Modl 1.4 becomes its first 14 bytes, and `finish()` writes all four counts from the blobs.
- `BBox` is relative to the car in FH2: the meshes' boxes, moved by their bones.
- `TRef` is a u32 count and that many texture Ids. A texture Id is the CRC-32 of its lower-case full path
  (`game:\media\cars\_library\textures\...`). It lists material and shader-global textures (rain, damage, dirt,
  paint flake). Textures load without being listed, so the base part's `TRef` is kept.

The most any stock model has: 10 VLay, 16 VerB, 8 MBuf, 1 IndB, 25 buffers in all (MCL_F1_93's body_a), 74 MatIs.

### 3.5 Vertex layouts and streams

VLay data: u16 name count, names (u32 length, text), u16 element count, elements (u16 name, u16 semantic index,
u32 slot, u32 DXGI format, i32 offset, u32 class), a u32 packed format per element, u32 flags.

Flags: TEXCOORD k is bit k (0-4), TANGENT k is bit 5 + k (5-9), COLOR0 is bit 10.

| | FH2 car part | FH6 |
|---|---|---|
| POSITION | slot 0, R32G32B32_FLOAT (format 6, packed 3), 12 bytes | R16G16B16A16_SNORM (format 13, packed 0x31), 8 bytes |
| NORMAL | R16G16B16A16_FLOAT, w 0 | R16G16_SNORM: (y, z) |
| TEXCOORD | 0-3, R16G16_UNORM | 0-4 |
| TANGENT | 0-1, R16G16B16A16_FLOAT, w the handedness (+-1) | three, R10G10B10A2_UNORM |
| COLOR0 | rare: 45 stock layouts (lamps, markers) | yes |
| Attribute stride | 40 | |
| Flags | 111 | |

FH2's glass adds TEXCOORD4 and TANGENT4. The 2015 GT's panes have TEXCOORD1, 2, 4 and TANGENT1, 4 (flags 598).

- Each mesh's FH6 stream is rebuilt in its own layout (the mesh's u32 at 49).
- A TEXCOORD the FH6 stream lacks is 0. A TANGENT it lacks is another of its tangents, or is made from the UVs
  (each vertex's summed dP/du and dP/dv).
- A layout with no TANGENT at all (FH6's POSITION, NORMAL, TEXCOORD0 one: 201 models, tint planes, bulbs, labels,
  some SLODs and dash pads) gets them from TEXCOORD0, else any direction at right angles to the normal, w +1.
  It used to stop the whole part, so the base car's showed.
- TEXCOORD4, TANGENT2 and COLOR0 are dropped, except TEXCOORD4 on glass (section 4.6).
- The meshes' reference strides are corrected (36 to 40).
- VerB and MBuf data: u32 count, u32 byte size, u16 stride, u16 element count, u32 format, then the data. The
  element count and first format come from the layout's slot, as FH2's have them.
- Buffer Ids: FH2 gives the position stream -1 and the others 0, 1, 2, and so on. Renumber the meshes' references
  with them.
- Write the versions FH2 has: Skel 0.0 (the base car's), VerB 1.0, MBuf 1.0.
- MBuf damage data: the dents are FH6's as they are, and the normal part FH6 hasn't got is worked out (section
  3.13).

### 3.6 Positions

- FH6 stores positions as R16G16B16A16_SNORM, each mesh with its own scale. Mesh 1.8 and later end with two
  Vector4s, PositionScale and PositionTranslate: position = value / 32767 x scale + translate. On the GTD's meshes
  this puts every mesh exactly in its `BBox`.
- POSITION's w isn't position: it's the normal's x (3.7).
- Only for a mesh older than 1.8: use the box of its bone, the union of the `BBox` of every mesh on that bone
  (position = centre + value / 32767 x half size). (A door model holds the left and right doors on two bones.)
- FH2's Mesh 1.7 has no scale, so positions become R32G32B32_FLOAT. Each mesh's references to the stream get the
  new stride, and their offsets scale with it.
- Check: every mesh's vertices fit its `BBox` to within 1 cm. If not, the scale is wrong.
- FH6 shares a vertex between meshes whose raw numbers match, though each mesh scales them its own way (the Clio's
  hood LOD and its shadow: 1.8 m apart), and between meshes on bones that move by different amounts (pedals on
  boneBrake and boneClutch). A float vertex holds one position, so `_split_shared()` gives the later mesh a copy
  of every vertex it uses: one block of its own at the ends of the position and attribute streams (padded to line
  up), its indices counted from it (its base vertex the block's start) at the end of the index buffer, and, if it
  has a damage buffer, that buffer's rows for them at the same place (an MBuf is read by index + base vertex,
  in a window its meshes share). Its vertices stay one block, as in every stock mesh, and its vertex count (the
  u32 at 45) stays. Damage-buffered meshes keep their vertices first. 78 FH6 models used to stop on it.
- FH6's car space is the converted model's space. The GTD body sits right on the 2015 GT as FH6 places it: its
  wheel arches' middles are within 1 cm of the 2015 car's hubs, and its sills are at the same height.
- FH6's hub bones aren't at the wheel centres (on the GTD, 9 and 16 cm off in z). Don't place the body by them.

### 3.7 Normals and tangents

- FH6's NORMAL is R16G16_SNORM holding the normal's y and z; its x is POSITION's w (R16 SNORM). Over the GTD's
  meshes, |(POSITION.w, NORMAL.x, NORMAL.y)| / 32767 is 1.0000.
- Only for a vertex no mesh draws (so its POSITION.w isn't known to be a normal): x = +-sqrt(1 - y^2 - z^2), with
  the sign of its triangles (the sum of their area-weighted face normals), or, without triangles, the one that
  leaves the normal most nearly at right angles to the tangents. On the GTD's hood the triangles' sign agrees with
  POSITION.w for 98% of vertices (the rest have x near 0); the tangents alone flip hundreds of vertices wrongly.
- FH6's tangents are R10G10B10A2_UNORM: x, y, z = unorm x 2 - 1, and bit 31 is the handedness.
- Written as half4: the normal with w 0, the tangents made unit and at right angles to it, with w +-1.
- ForzaTech Studio copies the normal's two stored values as (x, y, 0), which isn't a normal.

### 3.8 Skeleton and bones

- Skel data: u16 bone count, then bones: u32 name length, name, i16 parent, u16, i16, 4 x 4 floats with the
  translation in the last row. FH6's Skel 1.0 adds a u32 at the end.
- Use the base car's Skel. Bone numbers differ between the two cars (the GTD's boneHood is 21, the 2015 GT's 24),
  so renumber each mesh's bone by name.
- A mesh's positions are relative to its bone. By default the part sits on the base car's bone.
- `--keep-place` keeps it where it is on the FH6 car: each vertex goes p @ G6 @ inverse(G2), where G6 and G2 are
  the bone's global matrices on the two cars (rows are points). Normals and tangents turn with it (NORMAL, TANGENT0
  and TANGENT1 at bytes 0, 24 and 32 of the 40-byte stream), and so do the `BBox` corners. Use full 4 x 4 matrices:
  16 of the GTD's bones are rotated (hood-liner struts, wipers, wing strut, steering spindle, paddles).
- A bone the base skeleton hasn't got: the mesh goes on the nearest ancestor it has, moved to stay put. The GTD's
  mirror heads go on the door bones, its jamb struts on the root. Such a part moves with that bone's animation.
- Bone positions can look wrong and still be right: the GTD's `root_bonePedals` sits at y 2.52, and the pedals,
  stored relative to it, land at floor height.

### 3.9 Skinned parts

- A Skin blob holds, per vertex, two pairs of (half weight, half bone index).
- The skinning count is FH2's mesh byte 11 (FH6's byte 17). The Skin Id is the second i32 after the references.
- The GTD's exhaust is skinned: two halves on tip bones (`boneExhaustL/R_001/002`) that the 2015 skeleton hasn't
  got. Its vertices are in car space at rest.
- `fh6_model.py` draws such a mesh whole in its rest pose on its own bone: count 0, Skin Id -1, Skin blobs removed.

### 3.10 Mesh materials and MatI Ids

- A mesh's material number is the `Id ` metadata of a MatI blob, not the blob's place in the bundle. They are out
  of order in about two thirds of models in both games.
- Every one of FH2's 12,517 stock models has MatI Ids exactly 0 to n-1. Anything else (for example 0, 2, 3 ... 22)
  leaves the car loading for ever. `finish()` renumbers the MatIs and the meshes, and stops if it can't.
- Shadow meshes have material -1.
- Conversion keeps each MatI blob's `Name` and `Id ` and replaces its data (section 4).

### 3.11 Merging, hiding and LOD flags

- `hide`: the base car's part with every mesh's LOD flags 0. The file stays, because the carbin names it.
- What's hidden: every base model the FH6 car has nothing for, except the corner parts (`_library`), the interior
  LOD, skeletons, `_race` parts and upgrade versions (`_b`, `_c` ..., `_rally` and so on, `VARIANT`), which stay
  the base car's. The name isn't proof, though. A model the base carbin draws on the stock car (in a stock upgrade,
  or shared at a stock upgrade's Id: `stock_models()`) is stock, whatever it's called, and is hidden too. 7 of 354
  stock cars draw such a model. The Escort RS Cosworth draws `bumperFSideMarkers_b` with its stock front bumper,
  and left as it was, its turn lamps hung 20 cm ahead of the Panda's bumper.
- Not every corner part stays. The base car's caliper at a corner where FH6 draws a brake without one (a drum), and
  its control arms where FH6 draws none, are hidden (section 6.5.1).
- The hiding step never writes over a model the pack made at that path (`hidden_parts()`). With `--carbin fh6` each
  FH6 model is made at its own path, and a hidden base model can have the same one (the Giulia GTA's side marker
  glass, the Camaro Z28 '79's wing and boot liveries, a control arm). The hidden copy used to be written last, so
  the pack's model came out invisible: 9 models on 6 of 59 cars.
- A hidden model doesn't stop the car's pivots from moving (fh2-cars.md 3.8). `car_bones.move_meshes()` refuses a
  vertex buffer that meshes on differently moving bones share, and on two of 59 cars the only such model was one
  the importer had hidden. Meshes that are never drawn (LOD flags 0) are passed over.
- `--lods FROM=TO` changes LOD flags. `0x2=0x3` draws LOD0 meshes in the showroom too, for a model with no
  showroom meshes. The GTD's badge comes from its `__SLOD` model, so it gets `0x1=0x7f`.
- `merge` combines converted models into one base part. The others' meshes, MatIs, layouts, streams and damage
  buffers are numbered after the first's. Their positions and indices are appended to its position stream and index
  buffer. Identical layouts are shared. The box and `TRef` become the union. Then `finish()` runs.
- On the GTD, merges put: each `__SLOD` into its model; the grille into the front side-marker housings; the mirror
  heads into the mirror bases; lamp lenses into their lamps; the steering wheel into the dash; the pedals into the
  floor; the rear seats into the parcel shelf; the seat belt into the seat.
- Keep a merged model within the stock maxima (section 3.4).

### 3.12 UV transforms and the UV tools

- TEXCOORDs are R16G16_UNORM. The value drawn is u = offset_u + raw / 65535 x scale_u, the same for v, with the
  mesh's transform for that TEXCOORD.
- AO maps are read through TEXCOORD2. `--ao-at u,v` makes TEXCOORD2 a constant, for a part whose AO map is shared
  with parts that stay the base car's: pick a white place in it (`make_model.py`'s `@ao-flat` finds one).
- `--tile <FH6 MatI>=<fu>,<fv>`: FH6 tiles patterns in the MatI (u: 0x19a7d8f1, v: 0x4a3d8375). FH2 has no tiling
  parameter on those materials; its models have the tiling in their UVs. This multiplies TEXCOORD0's transform by
  FH6's tiling times the factors.
- `density <model> <material> <k> <u per metre> <v per metre>` scales TEXCOORD k's transform so the texture repeats
  that often, from the median per-triangle gradient (LOD0). Running it twice changes nothing.
- `polar` unwraps a brake rotor's face (section 4.10).
- `place <model> <A, 9 values> <b, 3 values>` moves every vertex to p @ A + b. Normals and tangents turn with A. Where
  A mirrors, the triangle winding and the tangents' handedness are reversed. Boxes move too.

### 3.13 Damage (dents)

Looked into on 2026-12-06, offline only: no pack car has been seen damaged in the game.

- A damage buffer (MBuf) row is two half4s in both games (stride 16, format 10): the dent, in metres in the mesh's
  space, which the game adds to the position by the car's damage weight (the model's one Mrph target,
  `weight[0]`), and the normal's change with it. A mesh reads its rows by index + base vertex.
- **FH6's dents are right for FH2 as they are.** Where two of a pack's models meet, the dents on either side agree:
  on the NSX Type S, 16,480 pairs of vertices of different models lie within 1 mm of each other, 6,404 of them
  dented over 2 mm, and the two dents of a pair are 0.00 mm apart (`scripts\mbufcheck.py seam` in the sweep's
  scratch folder). They are smaller than FH2's own: a median 0.29 cm and at most 6.6 cm on the NSX, 0.60 and 12.8
  on FH2's R8.
- **FH6 stores no normal part.** On the 59 sweep cars: 4,211 damage buffers in 2,679 models, 9.5 million rows,
  9.27 million of them with a dent, none with a normal part (`mbufcheck.py survey`). FH2's own cars have it on
  nearly every dented vertex, turning the normal a median 2 to 7 degrees from car to car. Left at 0, a dent moved
  the panel and kept its undamaged shading.
- `fh6_model.dent_normals()` works the normal part out from the dent: each vertex's own normal, turned as the
  surface around it turns when the dents are added (area-weighted face normals before and after, summed over the
  vertices welded within 0.1 mm that share its smooth normal, LOD by LOD). Run on FH2's own models it gives what
  their files hold: on seven stock cars the two are a median 0.2 to 0.9 degrees apart, and 0.4 to 1.6 where the
  stored part turns the normal over 6 degrees (`scripts\dentnormals.py compare`). `fill_dent_normals()` writes it
  into each converted model's buffers that have none (at the end of `convert()`); `DENT_NORMALS = False` leaves them
  as FH6 has them. On four rebuilt cars (NSX Type S, Camaro Z28 '79, Viper ACR '08, Lancer Evo VIII MR), 98 to 99 %
  of the vertices dented over 2 mm have a normal part, it turns the normal a median 2.8 to 4.2 degrees, the dents
  themselves are bit for bit as they were, and no other blob of any model changed.
- A mesh `convert()` turns to the base car's bone has its dents turned with it, as its normals are; they were left
  in FH6's bone frame. The build's log gives the angle (`its dents turned with it`). The Nevera's active wing and
  its hinges are turned 23.22 degrees (29 meshes), so its dents pointed 23 degrees off. Most turns are the two
  bone matrices' last digits (the Lancer Evo VIII's right door, 0.00 degrees): under a hundredth of a degree the
  dents are left as they are. Rebuilt whole with it: the Nevera and the Lancer, 0 problems.
- **Three of FH6's own files have scrambled rows.** On 3 of the 2,679 models (the Camaro Z28 '79's left door
  jamb, the F430 Scuderia's sill labels, the CRX's plate lamp), some rows hold a "dent" that lands the vertex
  exactly on another vertex of the model, up to 1.9 m away: 462 of the jamb's 2,428 vertices, where its right
  twin is sound. The pack's rows, indices and base vertices there are FH6's own, byte for byte, so they are left
  alone. If FH2 reads them as it reads the rest, those pieces tear when the car is damaged.
- FH6's wheel models have damage buffers of four half4s (two targets; 122 buffers, two a car). Not looked into.

### 3.14 The number plate

Added on 2026-12-07, offline only: no converted plate has been seen in the game.

What FH6 has:

- **The plate is models of the car's own**, in `Scene\Exterior\plate` (or `Plates`). The 59 sweep cars have 77
  plate models, all of them rear plates (none of these cars has a front one): `PlateJPN_White301_a` on 48 cars,
  `PlateJPN_White501_a` or `White101_a` on the others (the number is the plate's top row), and
  `platejpn_forzaedition301_a` or `501_a` on Forza Edition cars. A letter after `_a` goes with a kit's rear bumper
  or another car body. Beside the plate is its lamp (`PlatelightUS_a`, `PlatelightEU_a`, `Plate_Lights_a`) and, on
  one car, a `plateBracket_a`.
- **A plate model's meshes:** the bracket's bolts, the face, eight character quads (at every LOD), a screw and a
  seal (the small disc over one bolt).
- **Its materials:** the face is `_fmnext/plates/platejpn_base` (shader `retro_licenseplate_base`) and the
  characters `platejpn_atlas` (`retro_licenseplate_atlas`). Forza Edition plates and colour variants have their own
  (`platejpn_forzaedition`, `platejpn_fe_background`, `platejpn_atlas_forzaedition`,
  `platejpn_blackonyellow_atlas` ...). Both shaders keep FH2-era parameter names: `DiffuseATexture` (the colour),
  `NormalTexture` (the relief) and, for the characters, `CH1MaskTexture` (their shapes). The seal is `steel_ch1`
  naming a picture of its own (`plate_jpn_seal_`).
- **The Forza Edition plate** has a picture of Mount Fuji as its face (`platejpn_fe_background`), its top row on
  quads of their own over it (`platejpn_forzaedition`, with `CH1OpacitySwitchBool` on and no picture of the
  shapes: the relief picture's alpha cuts the characters out), gold bolts and a gold seal (`gold_ch1`), and its
  top row and characters glow with the plate light (`Emissive_LicensePlateEmissive` on, light 47).
- **Its pictures:** `plate_jpn_base_diff` (512 x 256) is four colourway strips, each reading 日本 012345; the
  face's UVs take 日本 and the digits of the model's name for the top row. `plate_jpn_atlas_diff` (1024 x 1024)
  is 8 x 8 cells of characters, row by row: `01234567`, `89いえき` and three crests, `ABCDEFGH`, `IJKLMNOP`,
  `QRSTUVWX`, `YZまならみちせ`, `とゆめつ,()` and a crest, then three crests and `;:.·-`. The variants' atlases
  have the same layout.
- **The text isn't in the model.** Every character quad reads the atlas's first cell: the game picks each quad's
  cell as it draws, from the player's plate. Converted as it is, a plate reads 00000000.

For comparison, FH2: no stock player car has a plate, but 17 of its 355 car zips (the road cars traffic uses) have
`scene/exterior/LicensePlates/france_back.modelbin`, front and back plate in one mesh on
`trafficvehicle/trafficlicenseplate`, a picture of 32 ready-made EU plates.

What the converter does, for an FH6 car:

- **The plate and its lamp are in the plan like any other model.** With the base car's carbin the stock plate and
  lamp are merged into `body_a`; where FH6's kits swap the plate for another letter, the stock one is a model of its
  own drawn by the rear bumper's stock upgrade, and each kit's comes with its kit. With `--carbin fh6` each is a
  model of its own, as FH6 lists it. The base car is still chosen without them (no base car has a plate to match).
- **The face, the characters and the seal are made as badges are** (section 4.9, `fh6_badges.py`): each a copy of
  a stock emblem MatI (`basematerials/int_symbolscustom_001`, class `colour`) naming FH6's own pictures, converted
  into the pack: the colour as FH6 has it, the relief, and for the characters and the seal their shapes as the
  cut-out. A face with FH6's cut-out on and no picture of the shapes (the Forza Edition plate's top row) is cut
  out by its relief picture's alpha, as FH6 does it. The gloss is a flat 0.65, from FH2's own traffic plate (its
  gloss map's red is 145 to 189 of 255). The seal is any `_fmnext/metal/` MatI naming a `plate_jpn_seal_` picture
  (the gold one comes out a metal badge, `chrome_alpha` in its colour). The bolts, the screw and a bracket take
  the material map's stand-ins (`steel`, `screw_002`, `frame`). The plan's notes say `the number plate's, made of
  FH6's own pictures` for the plate's materials.
- **The text is written into the model** (`fh6_model.plate_text()`): each character
  quad's UVs are moved to its character's cell, the text is centred over the eight quads, and a quad that isn't
  used is given no area. Every LOD gets the same. It first checks that all the quads read one cell, and leaves the
  model as it is otherwise (with a line in the log). The log says `number plate: reads 'HORIZON': written into 7
  character quads of 1 mesh(es)`.
- **It is written last, and can be written again** (`fh6_plate.py`, since the afternoon of 2026-12-07). A used
  quad is moved and an unused one loses its shape, so a model with a text can't be given another. The models are
  therefore converted without one (`fh6_model.py --plate-later`), and when every model is made
  `fh6_plate.write_plates()` copies each one that holds plate characters to `<build>\plate-blank\` (with the text
  in `text.txt`) and writes the text into the pack's copy. That is after merging, so it works the same where the
  plate is part of `body_a`. `fh6_car.py plate <build> <text>` (**Change plate** on the page) writes another text
  from those copies, makes the pack again and checks it, in about a minute; nothing is converted again. The AO
  map shaded by the car's shape is worked out before the text is there, so it doesn't change with the text.
- **The text is the `plate` setting** (converter.ini, `setup --plate <text>`, "Number plate" in Settings), or the
  car's own (`make --plate <text>`, **Number plate** on the car's page):
  `HORIZON` when it's empty (`PLATE_TEXT` in `fh6_car.py`). It takes up to 8 of A-Z, 0-9, `- . : ; , ( )` and the
  atlas's hiragana; a space leaves a gap, longer text is cut to eight, and a character the plate hasn't got is left
  blank with a line in the log. Lower case is read as capitals.
- **The page draws the plate before anything is built** (`fh6_plate.preview()`, `/api/plate.png`): the car's stock
  plate model read from its FH6 zip, with FH6's own pictures, straight on, and the text laid out as `plate_text()`
  lays it out. A car's first drawing takes about a second, a change of text a tenth.
- `PLATES = False` in `fh6_badges.py` leaves the plate and its lamp out, as before.

Checked on 2026-12-07 on nine cars (NSX Type S, CRX, F-150 '83, Trophy Truck, Astra VXR, Lancer Evo VIII MR and
LFA Forza Edition with `--carbin fh6 --skeleton fh6`; Sports 800 and DBX with the base car's carbin): every build
whole with 0 problems from `fh2_contract.py`. They were built with trial copies of the tools as the rules were
added; the last rules (the gold seal, the Forza Edition top row) change only that plate, the white plate's MatIs
and pictures come out byte for byte the same with them, and the LFA was rebuilt with the final tools. On the NSX
the 115 models there were before are byte for byte the same, with four plate and lamp models added; on the LFA
the seal rule changed the plate's model and added its two pictures, and nothing else. The plates were drawn
offline from the packs' own files (`scripts\platerender.py` in the sweep's scratch folder): the 301, 501 and 101
plates, kit plates, the Forza Edition plate and the ones merged into `body_a` all read 日本 and their number over
HORIZON. Texts were tried in memory (`platetexts.py`): centred, with a gap, cut to eight, with a character the
plate hasn't got, and empty.

Writing the text last was checked the same afternoon, offline, on the NSX (`--carbin fh6 --skeleton fh6`) and the
Sports 800 (the base car's carbin), both whole with 0 problems. Against the builds made the old way, the NSX's 924
files are the same but one kit plate (`PlateJPN_White301_b`: the AO UVs of 39 vertices, which it takes from the
stock plate's nearest vertices, now found before the text moves them), and the Sports 800's `body_a` is byte for
byte the same, with 547 bytes of `rear_a_AO` different (shaded with the characters where FH6 has them). On the
NSX a build given `FH2 4EVR` afterwards is byte for byte the build made with `--plate "FH2 4EVR"` (924 source
files, 367 pack files), only the two plate models and the car's zip change, and changing it back gives the first
build's files again. The Sports 800 was changed to `SPORT 65` in `body_a` and drawn from its files.

Not done:

- **The lamp doesn't light the plate.** FH6 lights it with a spot light on the lamp. FH2's light tables have no
  number plate light to stand in, so it is left out with FH6's other spot lights (section 6.6). The lamp's model is
  there.
- **The Forza Edition plate doesn't glow.** Its characters' glow with the lights on isn't converted.
- **Another country's plate built into a mod car's own model** is left out as before. An FH5 car's UK or US
  plate and a Forza Motorsport car's EU or US one are converted the same way as FH6's since 2026-12-07
  ("The number plate" in forza-horizon-5.md and in forza-motorsport.md).
- **The CRX's plate lamp** is one of the three FH6 models with scrambled dent rows (section 3.13), and it is in the
  pack now.

## 4. Materials

### 4.1 The material map

- FH6 reused older cars' meshes. Pairing each FH6 mesh with its FH2 twin (same name, same geometry) gives the FH2
  material FH6 replaced. Over the 177 cars in both games that is 137,996 pairs.
- The map is a CSV (`fh6_material`, `fh2_material`, `meshes`, ...), most meshes first for each FH6 material. It's
  built once from both games' car zips.
- Pair meshes to MatIs by the MatI's `Id `, not by its order (section 3.10).
- `fh6_model.py` takes, for each FH6 material, the first FH2 library material listed that isn't a template (section
  4.3).
- A few stand-ins are another car's own material (for example `bmw_m4_14`'s gold). Prefer library ones, so the pack
  doesn't depend on other cars' files.
- The GTD had four materials the map doesn't cover: `carbonfiber_livery` (use `carbonfiber_001`), `alcantara_ch1`
  (use `interiorengine/suede_001`; all its stand-ins are templates), and two Japanese plate materials (made from FH6's own pictures since 2026-12-07: section 3.14).
- The first pick is often wrong for a particular part. Sections 4.4 to 4.12 give the fixes.

### 4.2 MatI and MTPR

- A MatI blob is itself a Grub bundle: MATI (the material's path, with a varint length), MTPR (the parameters this
  instance overrides), and a tail.
- A library `.materialbin` is a bundle of MATL (with its shader's path) and MTPR (the material's defaults), with the
  same records. A car's own materials are `.materialbin` files in its zip (33 in the 2015 GT) and can be edited the
  same way.
- In FH2, a MatI with no overrides has an MTPR of zeros. FH6's MTPRs are large.

FH2 MTPR records: a count, then `02 00 <u32 hash> <u8 type> <value>`. The hash is the CRC-32 of the shader
parameter's name.

| Type | Value |
|---|---|
| 0, 1 | four floats (a colour or vector) |
| 2 | float |
| 3 | bool (i32) |
| 4 | int (i32) |
| 11 (0x0b) | two floats (a tiling) |
| 6 | string: varint length, the text, then the u32 CRC-32 of the lower-case text (the texture's Id) |

The tail: the u32 CRC-32 of the bytes of all non-string records; the u32 CRC-32 of the bytes of all string records,
in order (`02 00`, hash, type, length, text and text CRC; 0 without strings); zeros. Both hold in all 27,854 stock
MatIs with strings and in all 2,230 library `.materialbin` files with strings.

- A number parameter can be changed, or added at the end (count + 1). Only the CRC needs redoing. Over 10,545 stock
  MatIs the CRC always holds; in all 802 groups with the same strings and different numbers, the word is the same.
  About 1,000 MatIs have their parameters out of the material's order, so the order doesn't matter.
  `fh6_model.py`'s `mati_set()` does this, on MatIs and on `.materialbin` files.
- A string (a texture path) can be changed: the game loads a texture by its path text and doesn't check the CRCs.
  make_car_pack's renaming of the base car's name in paths leaves every renamed record's text CRC and the tail's
  string word stale, and those textures load (all 9 such MatIs in the converted S15: its gauges, interior LOD,
  wiper masks). So a MatI can name a new file in the car's zip; write the right CRCs anyway. A new texture file
  carries the same GUID in its name and its TXCH header (17 of 17 on the 2000 Silvia Spec-R). Before this was known,
  the way to give a part a texture of its own was to copy a base car MatI that reads a car texture of its own and
  overwrite that file (section 5.5).
- Decals over the paint, as FH6's livery stickers (`livery_sticker` reading a `_BaseColorAlpha` map): FH2's
  `basematerials/carpaint_livery` reads a `_diff` map (parameter 0x10350bbc) and an `_opac` map (0x66e53f62). See
  section 4.14. `fh6_model.py`'s `mati_texture()` sets or adds a string record and writes both tail words.
- A MatI that doesn't set a parameter gets its material's default.
- FH6's records are `03 04 <u32 hash> 01 <4 bytes> 04 <16-byte GUID> <value>`: the value is 28 bytes from the start.
  Its hashes are also CRC-32s of names (GlassColorColorParam 0x1925d9bf, EmissiveColorColorParam 0x21ec1e4d).

### 4.3 Stand-ins

- A converted MatI's data is a copy of a stock FH2 MatI of the stand-in material with no overrides, found on the base
  car first, then on other stock cars.
- **Templates:** some library materials' own textures are placeholders (`defaultch*`) that cars override in their
  MatIs. As a stand-in (no overrides) they show green "CH" letters. Never use one.
- **Per-car colours:** some library materials get their colour from the car's MatI (`metalpainted_001` is a mid grey
  as it is). Override them (section 4.5).
- `--material <FH6 material>=<FH2 material>` picks the stand-in for one FH6 material (paths from
  `media/cars/_library/materials/` on).
- `--material @<MatI name>=<value>` picks it for one MatI. The value is one of:
  - an FH2 material;
  - `-`: not drawn (LOD flags 0). A MatI that has a stand-in by its name isn't hidden by a path's `-`;
  - `base:<name>`: a copy of the base car's MatI of that name (its same part's first), with that car's own textures
    and parameters;
  - `stock:<car>:<model>:<MatI>`: a copy of any stock MatI.
  The last option given for a MatI wins.
- `--param <FH6 MatI>=<parameter name>:<values>` sets or adds a number parameter, by the shader's name for it. It
  applies to MatIs copied with `base:` or `stock:`.
- `--interior` is for cabin models. A stand-in that is an exterior material (`basematerials/X`) becomes its interior
  twin (`interiorengine/X`) where the library has one and a stock model uses it. Stock interiors use interior
  materials (BMW M4: 178 interior against 2 exterior). Exterior ones take the sun and sky like a body panel: carbon
  fibre came out as bright metal dots.

### 4.4 Car paint and paint zones

The carbin lists each model's MatIs by name, in the base part's order, each with its paint zones. The game paints by
the place in that list, not by the MatI's name.

| Zones | Painted as (2015 Mustang GT) |
|---|---|
| 0 | not painted: car paint shows its own grey |
| 1 | the body |
| 4 | the hood |
| 8 | the mirrors |
| 16 | the wing |

- A car paint MatI at a place marked 0 stays unpainted, and so does the model's other car paint.
- So each model gets one car paint MatI (the meshes of any other use it), moved to the place where the base part has
  its painted car paint, and renamed to that MatI's name (the 2015 bumper's is "gls"). A door jamb's first car paint
  is 0: use the one the carbin marks painted.
- The carbin's list leaves out MatIs named "ErrorShader" (4,216 of 4,238 stock models then match exactly).
- Secondary paint has no zone on parts where the base carbin gives none. The 2015 wing has none (it came out navy),
  so the GTD's wing secondary paint is `blkpaint`. On the mirror caps it's `carpaint`, which lands on the mirrors'
  zone 8.

### 4.5 Painted metal

- FH6's `paintedmetal` MatIs carry their colour (four floats). On the GTD every exterior and engine one is black
  (0.04 or less), the calipers red (0.98) and the wheel lugs grey (0.3).
- The map's stand-in, `metalpainted_001`, shows its own colour: neither FH6's nor the car's.
- Map `paintedmetal` to `basematerials/blkpaint` on body parts. Keep a red painted metal on the calipers. The GTD's
  rear calipers' second painted metal (round the hub) is black.

### 4.6 Glass

- FH2's glass shaders (`car_windsheild`, `car_window_interior`, `car_windsheild_interior`) read TEXCOORD1, 2 and 4
  and TANGENT1 and 4. A pane without TEXCOORD4 and TANGENT4 isn't drawn.
- FH2's TEXCOORD4 is a flat projection of the pane: an exact affine function of position. (The 2015 windshield's u
  is 0.657x + 0.5, across the car; v runs up it; both 0 to 1.) `glass_uv()` fits the base part's projection to each
  converted pane and makes TANGENT4 from it. FH6's windshield has no TEXCOORD4.
- Use the base car's own window MatIs (`base:`), one for each pane: `windowfront` for the front and rear screens and
  their interior twins, `window` for the rest. Stock window MatIs set bool 0xf2fdfe8e to 0, which isn't a material
  default. Panes seen from inside use `interiorengine/gls_*_interior` materials.
- FH6 tints lamp lenses in the MatI (GlassColorColorParam, 0x1925d9bf, four floats). A red or amber tint gets
  `basematerials/gls_red` or `gls_amber`, unless the lens has a pattern FH2's library has: then it keeps its
  patterned glass in FH2's red or amber (section 4.8.1). The map's glass stand-ins are clear.
- Any other tint is carried onto the stand-in's own MatI where its material takes one (`carry_tint()`): FH2 has the
  same parameter, and on the lamp glass of the 166 cars both games have, every lens both set it on has the same value
  (0.352, 0.127, 0.07: smoked glass; `gls_smoked_001`'s own is 0.07). The Camaro ZL1 1LE's smoked inner tail lamp
  glass (0.352) came out clear without it. `gls_clear` takes none.
- Clear lamp-glass stand-ins light up with the brakes: section 4.8.

### 4.6.1 Part colours (plastic, paint, fabric, anodised metal)

FH6 colours a part in its MatI, and a stand-in is a stock FH2 MatI with its material's own colour. Without more, a
cream plastic comes out black (`blkplastic_*`), a gold anodised metal grey (`gunmetal_rgh_001`), and a painted metal
FH6 leaves at its default comes out red (`metalpainted_001`'s own colour).

- **FH6's colour** (`car_standard`, read from its compiled shader with `dxc -dumpbin`): base colour =
  saturate(tint x multiplier x base picture), then lerp(that, the base picture, x * (1 - w)), where
  w = (1 - 2 metal) * y + metal, (x, y) is `BaseColor_TintModeVector4` and metal is the RoughMetalAO picture's green.
  Mode (1, 1), the default, tints what isn't metal; (1, 0), anodised metal's, tints the metal; (0, .) tints all.
  The tint is `BaseColor_TintColorParam` (0x53a946b6), the multiplier `BaseColor_TintMultiplier_floatVal`
  (0x6b242133). `car_standard_fabric` has no tint mode. The base pictures are the library's tiling ones: plastic's
  and painted metal's are a flat grey (0.75 stored, 0.521 linear), a leather grain's or alcantara's is dark (0.017),
  so a light tint over one of those is still a dark part.
- **FH2's colour**: its plastics, paints, leathers and fabrics (the `ch2diffnormgloss` shaders) take
  `DiffuseColorAColorParam` (0xef5cce09), which stock cars set in the MatI. The black materials and the coloured ones
  differ by that alone (`blkplastic_lgl` and `plastic_smooth_colored`; `blkpaint` and `metalpainted_001`). Its metals
  (the `m_ch2normgloss` shaders) take `F0aVector4` (0x1f9b6488): `brass_satin` is `gunmetal_rgh_001`'s shader with a
  brass F0a.
- **The rule**: on the cars both games have, FH6's tint is FH2's DiffuseColorA unchanged wherever FH6's base picture
  is the flat grey (plastic on `plastic_smooth_colored`, painted metal on `metalpainted_001`: dozens of parts with the
  same three numbers). So DiffuseColorA = FH6's base colour / 0.521, and both colours of a material that blends two
  (`CH2DiffuseLERPSwitchBool`: the carpets). A metal FH6 tints gets its base colour as F0a. Textured parts (leather,
  cloth) agree with the stock cars' values to within about a factor of two.
- **White.** The result is no brighter than FH2's white, 0.716 (its luminance; the hue is kept). On the cars both
  games have, FH6's whites that reach 1.0 (a tint of 0.9 with a multiplier of 3 to 5) are 0.4 to 0.716 in FH2, and
  no stock FH2 grey is brighter than 0.753. A mod's part left at FH6's default tint (the M4 GT3's white-painted cabin
  and roll cage) came out 0.988 without the limit, glaring in the cockpit view.
- **Where**: `fh6_car.surface_options()` works out each MatI's colour and whether it is metal, and gives it to
  `fh6_model.py` by the MatI's CRC-32 (`--surface`; MatI names repeat within a mod car's model, so not by name);
  `carry_surface()` sets it on the stand-in where it differs by 0.01 or more. Left alone: a MatI reading a picture of
  the car's own (a painted texture), a metal FH6 doesn't tint, a dielectric stand-in for a metal or the other way
  round, and glass, lamps, badges, labels, car paint, wheels, brakes, tyres and carbon fibre.
- Not carried yet: FH6's pattern pictures (grain, weave, brushed metal), tiling and normal strength. Seen in game
  once, on the M4 GT3, before the white limit.

### 4.6.2 Gloss

FH6 sets how shiny a part is in its MatI too: `Roughness_Shift_floatVal` (0x4e282123, -0.6 to +1), added to the red
of its RoughMetalAO picture. One plastic is matt on a dashboard and glossy on a switch. A stand-in had its
material's own gloss whatever the part's.

- **FH2's gloss**: every car shader takes `GlossA_floatVal` (0x52e99da3), or with a gloss map blends
  `GlossB_floatVal` to GlossA by the map. Their compiled code lights with a Blinn-Phong power of
  8 x 2^(13.684211 x gloss) (`mad g, 13.684211, 1; exp; mul 4`, the same in the plastic, metal, interior and clear
  coat shaders).
- **The rule**: FH6's roughness r is a GGX one, whose highlight is as wide as a power of 2 / r^4 - 2. So
  gloss = log2((2 / r^4 - 2) / 8) / 13.684211, kept between 0 and 1. A roughness of 0.67 or more is gloss 0.
- **The check**: on the parts both games have (57,414 matched MatIs over 180 cars), where FH6's roughness is the
  library's own it lands on FH2's: rubber 0.50 gives 0.14 (FH2's `rubbertrim` is 0.146), painted metal 0.25 gives 0.44
  (`metalpainted_001` is 0.45), leather 0.45 gives 0.19 (FH2's are 0.10 to 0.41), chrome 0 gives 1 (1.0). FH6's
  older cars are no use for this: their ports gave every plastic the same shift.
- **Where**: `surface_options()` works it out with the colour (`--surface`'s fifth number; `-` where the roughness
  picture is the car's own, or FH6's placeholder `pg_rmao_default` with no shift: FH6's older ports give each part
  its roughness as the shift over that picture, and the one MatI that leaves it 0, the Cayman WTAC's roll-cage cloth,
  read as a mirror, 2026-12-12), and `carry_surface()` sets GlossA where it differs by 0.04 or more, and GlossB in
  proportion. Not for stitching, glass, lamps, badges, labels, car paint, wheels, brakes, tyres or carbon fibre.
- Not seen in game yet.

### 4.6.3 A car's own materials

258 of FH6's 705 cars have material files of their own in the zip (`Materials\...`, 1068 files), which their MatIs
name as `game:\media\cars\<car>\materials\<folders>\<name>`. `fh6_model.py` takes such a path as the library's
`_fmnext/<folders>/<name>`, which the map hasn't got, so each came out its folder's stand-in or black plastic.
`fh6_car.local_materials()` reads them from the zip, and `local_options()` gives each MatI a stand-in:

- **On FH6's own shaders** (`car_standard`): the material carries what other cars set in the MatI. The 911 GT3 RS's
  `Stiches\POR_Stitch_01_Red` is a red tint with the car's thread pictures, on its stitching and its seat belts;
  `POR_Stitch_02_Red` is the red of its perforated seat centres and door fabric. FH6's MatI names still say what
  each part is, in FH2's library names (`DoorLF_ID03_stitch_010`, `BeltR_ID01_seat_belt_002`,
  `seatR_ID01_leather_perforated_001`), so a MatI named for an FH2 material gets that one (`fh2_by_name()`: the
  name, else the name without its number, else its lowest-numbered sibling). Others get the stitch stand-in when
  the material is stitching, else their kind's by a word in the name, else metal or plastic by their pictures. The
  material's parameters then go where a library material's would: its tint and gloss are carried.
- **A paint of one colour** (`car_automotive_paint`, `carpaint_standard`: `PaintColorColorParam`) on a part: FH2's
  metallic painted metal in that colour.
- **An older car's**, under FH2's own library names (`basematerials\tailpipe_chrome_002`): FH2's material of that
  name, when a stock MatI of it can be copied.

**Stitching** (`_fmnext/detail/stitch_ch1` too): FH2's `interiorengine/stitch_NNN` is coloured by
`DiffTintColorParam` (0x1f3eb7a9) where it has a thread picture and by `DiffuseColorGroupColorParam` (0xf51639be)
where it hasn't. Both are set to FH6's tint, no brighter than FH2's white thread (0.7529).

### 4.6.4 The first factory colour's materials

FH6's factory colours do more than paint the body. Each colour names a material for zones FH2's colour file has no
bit for (`Override0` to `8`, `Wheel1`, `Wheel2`, `Trim1`, `Trim2`), and the carbin's paint lists say which MatIs are
in which. The GT3 RS's white has Guards Red lettering (`Override3`; `nodraw` on the white without it), metallic red
rims (`Wheel1`), red stitching and belts (`Override1`, `2`). FH2 can't change these with the colour, so they are
fixed as the car's first colour has them (`fh6_car.default_overrides()`):

- a MatI whose zone is `nodraw` isn't drawn;
- a MatI whose zone names a paint gets the paint's colour (the library material's own `PaintColorColorParam`, else
  the colour file's preview colour made linear): a wheel's on its own stand-in, anything else as FH2's metallic
  painted metal in it (the zone's material takes the MatI's place in FH6: the GT3 RS's anodised wing part,
  `Override4`, is red paint);
- a MatI whose zone names one of the car's own tinted materials gets that tint.

A zone is a model's own. The GT3 RS's wing has a `metal_satin` in `Override4`, and seven other models have a
`metal_satin` in no zone, so each is applied only to the models the carbin lists it for (`overrides_for()`). The
carbin lists one wheel's, which hold for every wheel.

A paint here means a paint of one colour: one of the library's factory paints (`carpaint_calibrated`), or one of the
car's own without a picture. A zone on a livery paint (the Warthog's `Trim1` and `2`, its camouflage, which base
liveries carry), on a sticker material or on anything else is left alone. So is a MatI that is itself a sticker,
label, badge, lamp or glass. A sweep of every FH6 car's plan (2026-12-04) found the first form of this rule painting
those over on ten cars; 28 cars have such zones in all.

Every other factory colour then shows the same rims, lettering and stitching.

### 4.7 Grilles and vents

- The map gives FH2's "filled" grilles, which are solid. FH6's are see-through.
- FH2's grille shader (`ch1diffnormglossalphaemissive`) writes alpha = AlphaTexture(UV0 x AlphaTiling).x times a
  global value. It is alpha-blended, with no clip. A library pattern's small mips average to mostly holes, so it
  fades from any way off. That suits vents FH6 shows nearly open, not black mesh.
- See-through library grilles at FH6's sizes:
  - FH6 `circles_020` = FH2 `grillplastic_012` (`ptn_grillround_002`) with `--tile` x 1.414 (half as many, larger
    holes to a tile). The GTD's hood vents (about 12 mm holes).
  - FH6 `ptn_grillhexagonmip_001` = FH2 `grilleplastic_001` (`ptn_grillhexagon_001`) at x 1.
- Fine mesh. FH6 tiles some grilles far more finely than FH2's cars do: the GTD's rear panel mesh at 93 repeats a
  metre, its hood liner at 107. In FH2 those fade out completely, and the panel looks empty. Coarser tiling doesn't
  help: at 22 a metre the GTD's rear mesh still vanished. The library's round-hole pattern is only 29% metal at every
  mip (`ptn_grillround_002_opac`), where FH6's `circles_020_alpha` is 52%. So a grille finer than FH2's own cars tile
  it (`GRILLE_FINEST` in `fh6_car.py`; `Model.grille_fine()` measures each converted part and converts it again)
  becomes one of these:
  - **The base car's alpha plastic, with FH6's own pattern** (`Model.alpha_mesh()`, `alpha_maps()`). That's the
    first MatI of `plastic_embossed_alpha` (`ALPHA_PLASTIC`) whose own maps are one opacity map plus normal or AO
    maps, none of them read by a MatI of another name (93 of 354 stock cars have the material, 27 such a MatI;
    on the 2015 GT it's
    `engine_a`'s, reading `doorTags_002_OPAC`, `_NRML` and `_LCAO`). Its opacity map is rewritten as FH6's pattern,
    as many copies across or down as keep the pattern's shape (4 x 1 in the 2015 GT's 512 x 128 map), with the
    tiling divided to match. Mips are made more solid from where a pattern repeat is 64 texels across
    (`ALPHA_SHARP`), up to 80% on average (`ALPHA_FAR`) three levels on, by making the holes less clear rather than
    the metal wider. The normal maps are flat, the AO white, and `DiffuseColorGroupColorParam` is 0.007. Up close
    it's see-through mesh; further off it's a dark mesh. A car has one such map, so only the first pattern to need
    it gets it.
  - **The library's filled twin**, at FH6's tiling (`GRILLE_FILLED`), where the base has no alpha plastic or another
    pattern took it. It's solid, and the radiator behind doesn't show:
    - `grillplastic_012` → `grillplasticfilled_007`: the same `ptn_grillround_002` maps; 8 bytes differ, among them
      a flag after the shader name, 1 against 0 (blending off);
    - `grilleplastic_001` → `grilleplasticfilled_001`: `ptn_grillhexagon_001`'s maps without its opacity map.

  The limits:

  | Grille | Outside the car | In the cabin |
  |---|---|---|
  | `grillplastic_012` (round holes) | 22 | 38 (speaker covers) |
  | `grilleplastic_001` (honeycomb) | 111 (the 99th percentile; three stock parts go up to 181) | 22 |

  The figures are repeats a metre of TEXCOORD0, the finer way, over all stock meshes of each.
- **A grille FH6 draws closed.** FH6's grille material (`detail/grille`, on `car_standard`) is cut out by its
  opacity picture only where the car's MatI turns `AlphaTransparencyBool` on: the material hasn't got the switch and
  the shader's default is off (section 4.15). 170 of 279 grille MatIs on 59 cars leave it off: a pattern on a closed
  panel (the NSX Type S's front bumper, the Huayra's door jambs, the R8's front grille). They got FH2's see-through
  grilles all the same; most were then made solid for being too fine, but 21 on 12 cars stayed see-through, and the
  road showed through them. `grille_solid6()` reads the switch and
  `grille_options()` gives such a MatI the filled twin (`GRILLE_FILLED`) at once, at FH6's tiling. FH6's cars only:
  the other games' libraries haven't been read for it.
- What's seen through a grille: FH6 draws it as a label or detail material with a `grillbackground_` picture (the
  GTD's trunk bay, `grillbackground_radiator_004`, behind its rear mesh). The label stand-in outside is the badges'
  aluminium, which drew it as two bright silver discs. The converter gives FH2's background of the kind instead:
  `basematerials/grillbackground_radiator_003`, `_innercooler_001` or `_acradiator_001`.
- Black mesh, as FH6 shows it:
  - copy the base car's alpha plastic MatI (`base:plastic_embossed_alpha`, on the 2015 GT's `engine_a`, the only
    model that reads its `doorTags_002_OPAC`, `_NRML` and `_LCAO` maps);
  - overwrite those maps: the opacity from FH6's `ptn_grillhexagonmip_001` with its mips from level 3 on made more
    solid (x 1.35 a level), the normal map flat, the AO white;
  - keep FH6's tiling (the front grille's picture: hexagons 9.69 x 11.41 finer than a tile);
  - set DiffuseColorGroupColorParam to 0.007, the library grilles' value. The 2015 engine plastic's 0.067 looks tan
    in the sun.

### 4.8 Lamps

FH2 lights a lamp MatI by its int parameter 0x493073a0: the light controller it follows. The codes are the game's
`Offset_` list (`DefaultLightControllers.xml`), numbered with a gap of 9 after the first two.

| FH2 code | Light | FH6 codes that map to it |
|---|---|---|
| 0 | brake (also the high brake light) | 0, or none set |
| 1 | reverse | 1 |
| 13 | headlight | 13 |
| 15 | daytime running | 15, 39 |
| 17 | high beam (and headlight) | 71 |
| 18 | fog | 18, 48 |
| 20 | right turn | 70 or 72 on the right of the car (by its triangles, `turn_sides()`) |
| 21 | left turn | 70 or 72 on the left of the car |
| 22 | hazard (both) | 70 or 72 within 0.1 m of the car's middle |
| 32 | taillight | 32, 47, any other |
| 37 | separate high beam | 17 |
| 46 | sidelight | |
| 47 | number plate | |
| 69 | tail and brake | 69 |
| 70 | none | 70 or 72 on a lamp FH6 keeps dark (`fh6_car.unlit_turn_lamps()`) |

Turn signals (lit in FH2 by Extra Options' blinkers): a mesh with both sides' triangles is split in two, its MatI
copied for the other side. FH6 never shows its turn signals and puts their code on some lamps it keeps dark (the
Panda's right rear fog lamp, whose left twin is the reverse): in a left and right pair of models, a turn MatI whose
twin is another light, on the side with more turn signals, is made 70. So is a turn lamp FH6 sets black beside a
turn lamp of its model that isn't black (the T.50's chrome rings), or named as housing or off (`DARK_TURN`: chrome,
metal, screw, trim, off, null, unlit): 254 of FH6's 354 black turn lamps. The other black ones (the SVJ's markers)
are amber, as one that sets no colour. A lamp template with no colour of its own (a base car with no coloured lamp)
has FH6's colour added. Forza Motorsport's 71 is its turn signal (`FM_LIGHT_AS_FH6`).

FH6 keeps its code in 0x10b89985 and its emitter colour in 0x1d6aa640 (four floats). The mapping comes from every
lamp MatI on the cars both games share.

How the lamp shader lights:

- lit = the base colour times the controller's value;
- with DualBrightSwitchBool (0x08fd49db) on: the second code's value (0x90c4aa7f) instead, plus a little of the
  first's;
- all of it times EmissiveType_floatVal (0x6f45c5f1, the brightness) when EmissiveOnOffBool (0x0bf3318b) is on.
- where it shows: the light map (LightMapTexture). A base lamp's shaped map (radial_gradation_002, light_43) is laid
  out for its own UVs, so a copied lamp gets FH2's plain white map, its brightness scaled by the old map's brightest
  part. That map is one channel (BC4): with RGBMapSwitchBool (0x07acb91f) on, which reads the map's three colours
  apart (the RUF Yellowbird's lamp), it lit red alone (the '73 911's headlamps). It's turned off with it, as on
  FH2's own lamps with one-channel maps (310 of 311 stock MatIs of `lbk_ch1normal_ch1illumination`).

Material defaults decide a MatI that sets none of these:

| Library material | Default |
|---|---|
| `gls_lightbulb`, `lbk_custom_001`, `chrome_ridgescapsulech1_001`, `chrome_ridgesch1_002` | code 0, dual off, emissive on: lit with the brakes |
| `lbk_standardch1_010` | dual on, second code 0: lit with the brakes |
| `aluminum_satin` | emissive off: never lit |

Lamp-capable materials (`lbk_*`, `gls_lightbulb`, `gls_lit*`, projectors, chrome ridges) with no code set therefore
light with the brakes, wherever they are: clear lenses, dash vents, exhaust-tip trim.

The rules `fh6_model.py` follows:

- Each FH6 emitter (`_fmnext/lamp/`) becomes a copy of an FH2 lamp MatI that has a brightness: a plain one
  (`lbk_custom_001`; the 2015 GT's `LBKheadlightL`), or, when FH6's has a colour, a coloured one with a CH1 lamp
  colour (0xc308c931, four floats; `FER_California_09`'s `LBK_standardch1_010`, given the base car's coloured lamp's
  brightness, 14 on the 2015 GT). FH6's colour goes in 0xc308c931 (none or black: white). The light code is set,
  the second code is 70, dual brightness off, emissive on.
- Every other lamp-capable stand-in that is drawn becomes a copy of a stock MatI of that material that sets a code,
  set to 70 (none). Projector lenses get 17 so they light with the headlights. A scan of every stock car finds them.
- A lamp MatI without a brightness (the 2015 GT's turn-signal emitter `lbkR`) is too dim to see. Don't use one as a
  template.
- `--lamp <FH6 MatI>=<car>:<model>:<MatI>` uses a stock car's lamp MatI as the template.
- Tail lamps: FH6 lights the GTD's bars through two masks on UV1, a gradient turned 90 degrees (parameters 0x8b7343ab
  and 0xe0b0dac0 = 90) times a soft square. `lbk_custom_001` has one mask and no turn, so the bars came out as flat
  blocks. The GTD uses `base:LBKTAIL` (the 2015 GT's tail and brake lamp, code 69). Its glow map
  `lbk_MUSGT_001_LITE` (read through UV0: FH2's "CH1" is the first UV set) is overwritten with FH6's
  `gradient_002_mask`, turned 90 degrees, times `illumination_101_mask`. Its EmissiveType_floatVal is 8 (the 2015
  GT's is 4).
- FH6's high brake light is a smoked lens over a red emitter. FH2's plain lamp material is white, so the lens is red
  glass.
- FH2's library masks are FH6's renamed, with the same GUIDs: FH6 `gradient_002_mask` is FH2 `gradient_001_mask`,
  FH6 `illumination_101_mask` is FH2 `illumination_001_mask`.

### 4.8.1 Lens patterns

A lamp lens's ridges, squares or honeycomb are FH6's own, and so are a reflector's cubes (`fh6_car.lens_options()`,
`fh6_model.carry_lens()`, `--lens`).

- **What FH6 has.** A lens is `glass/glass_detailed_ch1` (first UV set) or `glass/glass_detailed` (second UV set),
  shader `car_glass_detailed`; a reflector is `reflector/reflector` or `reflector_ch1`, shader `car_reflector`. The
  MatI names a pattern picture of FH6's library (`BackNormal_Texture`, a reflector's `Normal_Texture`:
  `reflector_wave_normal`, `squares_normal`, `ridges_002_nrml`...) and how often it repeats (`U_Tiling_floatVal`,
  `V_Tiling_floatVal`, 1 to 100).
- **What FH2 has.** Its patterned glasses keep the same in the library file, one file a pattern
  (`gls_ridgesch1_003`: `lgt_ridges_001` five times each way). A stand-in copied plain from a stock car drew that
  file's pattern on every lens, so every lens of the 911 GT3 RS was ridged five times across. The shaders take the
  pattern as MatI parameters too: `glm_ch1bumpglass` (`CH1NormalMapTexture`, `AlphaTexture`, tilings 0x7495f9ac and
  0xdab40cea of two floats each) and `glm_ch2bumpch1mask` (`NormalTexture`, `AlphaTexture`, `uTile_floatVal`,
  `vTile_floatVal`, `CH2UVRotation_floatVal`).
- **The table.** FH6's pattern pictures are FH2's remade. On the 1,996 lenses of the cars both games have, each FH6
  picture goes with one FH2 library picture (`reflector_wave_normal` with `lgt_ridges_001` on 322 of 340,
  `squares_normal` with `lgt_pattern_002` on 166 of 184), and each FH2 pattern has an opacity picture that goes with
  it. `tools/fh6_lens_patterns.csv` lists them: 124 FH6 pictures, each kept when at least two lenses and half of
  that picture's lenses agree. A picture the table hasn't got that FH2's library has under its own name
  (`gls_ridges_018_nrml_*`, with one `_nrml_` and one `_opac_` file) is that one. For these the pack names FH2's
  own library files and no picture is converted.
- **A pattern FH2 hasn't got** is made into the pack from FH6's own picture (`fh6_car.lens_picture()`, the build's
  `lens_maps()`), on glass lenses: 257 of FH6's pattern pictures, on 467 of its 705 cars. Two maps go into the car's
  `Textures/Lenses/Swatches`, named for the pattern (`<car>_ridges_089_NRML_<guid>`, `..._OPAC_<guid>`), and the
  lens's MatI names them in place of library files.
  - *The normal map* is FH6's as it is. On the 26 patterns both games keep under the old names, FH6's X and Y are
    FH2's (correlation 1.00, no flip). A BC5 picture keeps its blocks, put into a stock FH2 BC5 map of the same size;
    a size FH2's library has no BC5 map of (64 by 64) is made again as RGBA8, as the badges' normals are.
  - *The opacity map* FH2's glass wants beside it is FH6's own where it has one. FH6's shader doesn't read one, but
    its library still keeps `ridges_089_alpha_*` or `rectangles_040_opac_*` for about half the patterns, and on the
    patterns both games have that picture is FH2's opacity picture (correlation 1.00 on 20 of 24). 80 pictures (200
    cars) have one.
  - *With no opacity picture in FH6* (its newer patterns: `squares_001_updated` on 27 cars, `ridges_003` on 20, the
    reflector cube used on glass on 50; 129 pictures, 281 cars) the opacity is made from the normal's slope: clear
    where the pattern is flat, opaque at its steepest hundredth. That is a guess. FH6's glass bends the light where
    the pattern is steep and FH2's can only be more or less see-through; FH2's own opacity pictures follow their
    normal's slope on most patterns but not all (correlations from -0.88 to +0.88). The plan says which pictures
    are made this way (`(opacity from its slope)`), so they can be judged in game.
  - *A map that can't be made* is written flat (an even opacity) and counted as failed: the MatI names it either
    way, and a path that isn't there hangs the car's loading.
  - *A reflector's picture* is made the same way, the normal map alone (its stand-in reads no opacity map; the
    plan says `(a reflector's: no opacity)`). A picture a glass lens of the car reads too gets both maps.
  - `make_car_pack` renames the paths with the car, which leaves the MatI's string checksums those of the base
    car's name, as on every renamed car path; the game checks neither.
- **What is set.** On a stand-in that is one of the two patterned glasses, the MatI gets FH2's normal and opacity
  pictures for FH6's, and FH6's tiling. On the first UV set's glass the shared cars have FH6's own numbers on 989
  of 1,408 lenses. On the second UV set's the numbers differ (the UVs were laid out anew), but a converted model's
  UVs are FH6's, so FH6's numbers fit them; FH6's `UV_Orientation_floatVal` goes into `CH2UVRotation_floatVal`.
- **Depth** stays the stand-in's. FH6's `BackNormal_Intensity_floatVal` 1.5 and 2.0 both sit with FH2 heights from
  0.2 to 100 on the shared cars; no rule was found.
- **Red and amber lenses** with a pattern keep the patterned glass, in FH2's own red or amber (`gls_red`'s and
  `gls_amber`'s colours; FH2's patterned red lenses are 0.578, 0.002, 0.002 where FH6's are 0.305 or 0.871). They
  were plain `gls_red` or `gls_amber` before, with no pattern. The second UV set's glass takes its colour as
  `DiffuseColorColorParam`.
- **A lens with no pattern** (FH6's flat default picture, or a depth of 0) that doesn't glow and has no tint is
  `gls_clear`, not the patterned stand-in. One that glows (a light guide) keeps its stand-in.
- **Reflectors** stand on FH2's own reflector, with FH6's picture, tiling and colour.
  - *What FH6's shader reads.* `car_reflector` is opaque, and it has no UV switch (the glass shader has
    `UVChoice_OnCh1_OffCh2Bool`); `reflector` and `reflector_ch1` differ only in their numbers. Both tile the pattern
    over the second UV set, which every car lays out at about two repeats a metre. Measured on the reflectors of the
    cars both games have (63 on 33 cars, FH2's own meshes, which FH6 kept): FH6's cube picture comes to 9 to 60
    repeats a metre over the second set, 11 on most, and 26 to 1,634 over the first; the hexagon picture 4 to 18
    against 12 to 3,201. FH6's tilings stay 5 to 10 whatever the first set's density is.
  - *What FH2 has.* `basematerials/reflector_001` (shader `clc_metalch2normalch1mask`) is the same thing: an opaque
    coloured metal whose `NormalTexture` is tiled over the second UV set by the two floats 0x730f2086, with its
    colour in `ColorColorParam`. Its library picture is the same cube pattern, 2 cubes across and tiled 100 times
    (400 cubes a metre), where FH6's has 26 across and tiles 5 to 8 times (260 to 416). FH2's own cars use it, or
    the like `reflector_002`, on a third of the shared reflectors, and a patterned glass on the rest.
  - *What is set.* A patterned reflector is given `reflector_001` for its stand-in (`lens_options()` names it, by the
    FH6 material where every MatI of it in the part is such a reflector, else by the MatI's name), FH6's own normal
    picture (FH2's of the same name, else made into the pack), FH6's U and V tiling as they are (a converted model's
    UVs are FH6's) and its colour: FH2's red or amber for a red or amber one (its stock reflectors' 0.578, 0.002, 0
    and 0.624, 0.178, 0), FH6's own for another (white, grey). The table's pictures aren't used here: they are
    other drawings of a pattern, with other numbers of cells across, so FH6's tiling wouldn't fit them.
  - *A turned pattern.* FH6 turns the pattern on 54 of its 812 reflector MatIs (`UV_Orientation_floatVal`: 90 on 23,
    45 on 21, 135 on 5, 180 on 4, 270 on 1), and FH2's reflector has no turn. For 90, 180 or 270 the picture itself
    is made turned (`<car>_reflector_stripes_T90_NRML_<guid>`, BC5 made again): the texels a quarter round at a time
    and their vectors with them (FH6's pictures have green pointing up the picture, found from which sign makes the
    vectors a slope's, on 11 of 12 pictures tried; the twelfth, the old `squares_005_nrml`, has it the other way and
    no reflector turns it), and for 90 or 270 U and V change places. FH6 tiles the
    picture after turning it: its ridged reflectors keep the big number in the same place turned or not (stripes 5
    by 45 to 200 unturned, 5 by 146 turned 90). Which way FH6 turns isn't known, and the two ways differ by a half
    turn, which these patterns don't show. 45 and 135 are left as drawn, with a note in the plan.
  - *Not carried.* The depth (FH6's `Normal_Intensity_floatVal`, 1 on half and 2 on a third) stays
    `reflector_001`'s 1.0, as a lens's stays its stand-in's. The gloss is `reflector_001`'s.
  - *The same shader draws FH2's carbon fibre* (`carbonfiber_001`, its weave tiled over the second UV set), so
    `carry_lens()` takes a stand-in on it for a reflector's only where the option gives a reflector's colour.
  - *The old way stays* for a reflector with no pattern (the flat picture, or a depth of 0), one whose picture can't
    be read, and one whose stand-in can't be named because another MatI of the part has both its name and its
    material: the map's stand-in (a red patterned glass, or `reflector_001` with its own pattern), with FH6's
    colour. On an FH2 install with no stock MatI of `reflector_001` to copy, every reflector goes this way.
- **Across FH6's 705 cars** (counted 2026-12-04): 7,309 of 9,498 `glass_detailed_ch1` MatIs and 916 of 1,264
  `glass_detailed` MatIs get FH6's pattern from FH2's library, and 219 are flat. Of the 812 reflector MatIs (310
  cars), 788 have a pattern (302 cars, 42 pictures: the cube on 184 cars, the hexagon on 73, `squares_normal` on 40)
  and stand on FH2's reflector with FH6's picture and tiling; 24 are flat and get their colour alone. No reflector's
  stand-in was left unnamed. The plans make 271 pictures into packs, on 552 cars (1,314 pictures in all, at most 9
  on one car): `reflector_cube` (213 cars), `reflector_hexagon` (72), `ridges_089` (51), `squares` (39) and
  `horiz_ridges_002` (36) lead. 47 of the names are made for reflectors alone, with no opacity map, on 290 cars; 119
  names have their opacity made from the slope, on 285 cars. 18 pictures are made turned (16 by 90, one by 180, one
  by 270), on 17 cars; 16 reflectors on 14 cars keep a turn that can't be made (45 or 135, and one 90), with a note.
  2 pictures still keep the stand-in's pattern, on 7 cars, with a line in the plan; neither is a reflector's.
- **A patterned glass needs a stock MatI to copy** like any stand-in. `gls_patternch2_001`, the map's first choice
  for `glass_detailed`, has none, so `donor_options()` gives the next patterned glass that has (`gls_patternch2_002`)
  to a red or amber lens with a pattern, as it does to a clear one; with none, the lens is plain `gls_red` or
  `gls_amber` as before. (Without this the GT3 RS's red rear side marker lens stopped its part, and a part that
  stops leaves the whole rear bumper the base car's.)
- **Checked offline, not seen in game yet.** Built 2026-12-04: the Integra Type R (18 MatIs on patterned glass, ten
  different: `lgt_pattern_001` 35 by 10 on the front side markers, `lgt_pattern_002` 88 by 22 in red on the tail
  lamp glass, `lgt_ridges_004` 40 by 1 on the pillar trim) and the 911 GT3 RS (its high brake light and centre tail
  lamp glass `lgt_ridges_001` 28 by 1 and 50 by 1, its rear side markers `lgt_pattern_005` 20 by 20 in red). Every
  such MTPR reads back whole with both checksums right, and every picture named is in FH2's `Textures.zip`. Against
  the GT3 RS build before, 4 models differ, in 6 MatIs and nothing else. All 705 FH6 cars still planned (exit 0);
  169 cars' part lines changed, each for a red or amber lens now on `gls_patternch2_002`.
- **The converted pictures, checked offline and looked at once in game.** Built 2026-12-04 with every part made and
  no problems: the 911 GT3 RS (`ridges_089` on its headlights, six by six: FH6's BC5 blocks, FH6's own opacity
  picture), the Integra Type R (`ridges_068`, 64 by 64, so made again as RGBA8) and the '94 MX-5
  (`squares_001_updated`, its opacity from the slope, on the tail lamp lenses). In each pack the MatI's two paths
  are files of the pack. The GT3 RS was looked at in game the same day and its lenses passed; the other two were
  installed for the same look. All 705 cars planned again (exit 0) with the conversion; against the sweep before,
  42 cars' part lines changed beyond their lens lines, the ones read being lenses that now keep a patterned glass.
- **Reflectors, checked offline; one car installed for a look.** Built 2026-12-04 with every part made and no
  problems: the '94 MX-5 (front side markers the cube 8 by 8 in FH2's amber, rear ones 7 by 7 in red, the tail
  lamps' reflectors `squares_001_updated` 50 by 50 in red), the 911 GT3 RS (door reflectors, the cube 5 by 5) and
  the M5 CS (the hexagon 10 by 10 and 7 by 7, the cube 6 by 6 and 6.5 by 6.5, and two turned 90: the stripes, 146 by
  5 after the swap, and the cube). In each pack every reflector MTPR reads back whole, its picture is a file of the
  pack, and its meshes' second UV set repeats 2.0 to 2.5 times a metre, so the cube comes to 10 to 17 pictures a
  metre. The two turned pictures match FH6's texels turned so, and their vectors with them (correlation 1.00). The
  MX-5 was installed for a look in game the same day. All 705 cars planned again (exit 0); against the sweep before,
  23 cars' part lines changed beyond their lens lines, the ones read being turn notes and reflectors named by their
  MatI's name (7 cars). (`bodywork_width()` changed part-way through that sweep, for another reason.)

### 4.9 Labels, badges and symbols

- FH6 label decals (`label_ch1`, `label_metallic_ch1`: switch icons, stickers, engine labels) have stand-ins that
  read other cars' symbol sheets or a Nissan badge. Don't draw them. The GTD's bumper badges (letters) are
  `basematerials/aluminum_satin`.
- FH6 `mfr_badge_ch1`'s first stand-in is BMW's badge. The GTD uses `badges/for_badge_005` (the 2015 GT wheel's Ford
  badge).
- Steering wheel buttons: copy the base car's own symbol MatIs and overwrite their sheets with FH6's.
  - Backlit icons: `int_symbols_emissive` (the `int_symbols` shader: the sheet's red channel is the icon, read
    through UV0 with DiffuseATiling 1). Sheet `symbols_001_DIFF`: BC1, colour times alpha, clear below 128. Source:
    FH6's `symbols_BaseColorAlpha` (BC7).
  - Embossed marks (the paddles' - and +): `ch1_leather`. Sheets `symbols_002_OPAC` (BC4) and `symbols_002_NRML`
    (BC5). Sources: FH6's `Symbols_Embossed_Alpha` (BC4) and `Symbols_Embossed_NRML` (BC5).
  - The backlight colour is IlluminationColorColorParam (0x9bced46e). Its default is red and the wheel's MatI doesn't
    set it, so it's set in the car's own `INT_symbols_emissive.materialbin` to FH6's colour (EmissiveColorColorParam
    0x21ec1e4d: blue, 0.144 / 0.445 / 1.0).
- **Single decals on `detail_ch1`.** FH6 draws small details as decals on `detail_ch1`, each cut out by an opacity
  picture of its own shape: a round or capsule-shaped recess, a vent, a camera, a parking sensor. The badge converter
  (`fh6_badges.py`) took a `detail_ch1` MatI only when it read an emblem's picture, and the others kept the map's
  stand-ins, which are solid (`grilleplasticfilled_005` outside, `speaker_plastic_001` in the cabin): each came out
  a dark rectangle. Measured on 59 cars: 314 MatIs on 54 cars, 4.1 m2 of surface of which FH6 cuts 1.2 m2 away.
  `decal()` takes them now, and they go the badges' way (a copy of a stock FH2 emblem MatI that reads FH6's own
  pictures, converted into the pack; mostly the "flat" class on `plastic_embossed_alpha`). The test: the MatI is cut
  out (`AlphaTransparencyBool`), by a picture that isn't one of FH6's flat ones, on its first UV set, tiled no more
  than 1.5 times (`DECAL_TILING`; 311 of the 314 are tiled exactly once). A tiled pattern stays as it was, since FH2
  fades a fine one out. `DECALS = False` in `fh6_badges.py` turns the rule off. Proved offline only (the builds
  pass, the pass audit shows them cut out by the pack's own pictures); not seen in the game.

  The same test takes decals on `plastic_ch1` and `leather_ch1` (`DECAL_MATERIALS_OFF`): those two materials leave
  the cut-out switch off, and a MatI that turns it on with a picture of its own is a decal of the same kind
  (steering-wheel symbols, a seat's logo, screws and rivets, a row of holes in the F-150's wing). Their stand-ins are
  solid (`blkplastic_divets_001`, `blkleather_perforated_009`), so each was a dark patch. On the 59 cars 65 MatIs
  turn the switch on; 58 pass the test and all convert (57 the "flat" class); the 4 tiled ones (ridges, grille
  patterns) and 3 with a flat picture stay as they were. Only those exact two materials are taken, and only as
  decals. Four cars rebuilt whole with it (F-150, R8, CTS-V, Lancer Evo VIII): cut out → opaque went from 47 MatIs
  to 23 on them and nothing else in the audit moved.
- **Metallic details on `detail_metallic_ch1`.** Lock barrels, rings and capsule-shaped recesses, and plain metal
  trim with a relief (a bumper strip, lamp bezels, engine covers). The map's stand-in for them all is FH2's lock
  barrel, `keyhole_005`: bright metal cut out by the library's lock picture (`lock_003`) whatever the MatI says.
  Measured on 59 cars: 361 MatIs. 27 have the cut-out switch off and 103 are cut by FH6's plain white, so FH6 draws
  those 130 whole, and each came out cut to a lock's shape (the F-150's rear bumper trim, 280 triangles). The other
  231 are cut by a picture of their own and all got FH2's one lock in its place. `metal_detail()` takes them now and
  they go the badges' way, as `chrome_ch1` does: each MatI's own pictures, colour and gloss, mostly the "metal" class
  on `chrome_alpha`, with the all-opaque map where FH6 cuts nothing. Two kinds are left out or changed:
  - a MatI that names a `speaker_` or `grillbackground_` picture keeps the plan's own rule (`speaker_options()`,
    `background_options()`);
  - a cut-out pattern tiled more than 1.5 times (11 MatIs) is kept whole with its relief, as the fine grilles are
    (`_uncut()`).

  `METAL_DETAILS = False` in `fh6_badges.py` turns the rule off. Proved offline: all 357 convert without a failure,
  and eight cars rebuilt whole (F-150, M5 E39, LFA, E63, S-Cargo, GT40, Skyline Autech, R1T): on them no metallic
  detail FH6 draws whole is cut any more and nothing else in the pass audit moved. A ninth, the Cayman WTAC, was
  built with the default options and run in the game on 2026-12-06 (it loaded and drove; no verdict on the trim
  yet). Odd pairs can come of FH6's own data: the M5 E39's left tail light names a pattern's
  roughness picture that is 48 % metal and its right one a plain metal's, so the left is the "flat" class and the
  right "metal".
- Steering wheel badge: FH6's `mustang_014` is FH2's library `for_badge_014`, but no FH2 library material uses it.
  The 1969 Boss 302's `doorCardLF_a` MatI `chrome_alpha_badge` (`interiorengine/chrome_alpha` with that badge's
  opacity, normal and AO) does. Copy it with `stock:` and add F0aVector4 and F0bVector4 = 0.04 (black chrome; the
  material's defaults are 0.55 and 0.91).

### 4.10 Brake rotors

- FH2's rotor materials have polar-laid normal and gloss textures. They want TEXCOORD0 unwrapped round the disc: u
  repeats a whole number of times per turn, v runs from the inner edge to the outer, and TANGENT0 is dP/du with w
  the handedness. FH6 maps the face flat (0 to 1 across the disc), which came out as a bright mirror.
- `polar <model> <material> <repeats a turn> <v inner> <v outer>` rewrites the UVs and tangents. Triangles across the
  cut get their own copies of the vertices on the far side, appended to both streams (the shorter one padded so the
  raw numbers match). The vertex count (Mesh u32 at 45) is updated.
- The GTD: face `brakes/rotor_drilledcarbonceramic_001`, 11 repeats a turn (LaFerrari's front rotor has 10.5; a
  whole number hides the cut), v -0.107 to 0.901. Edge `brakes/rotor_edgecarbonceramic_001`. Bell
  `basematerials/gunmetal_rgh_001`.

### 4.11 Rear window heater lines

- FH6 maps a picture of all the lines over the whole window (UV0 0 to 1). FH2's `defrostlines_001`
  (`ch1_alphablend`, a 64 x 32 one-line opacity map) is one line to repeat.
- Stock cars repeat it about 33 times a metre in u and 32 in v (the R8's rear window: lines about 3 cm apart).
  `density <model> basematerials/defrostlines_001.materialbin 0 33 32` (on the GTD: x 22.6 and x 24.3). Without it
  the line is one wide band across the window.

### 4.12 Cabin materials

- Interior shaders (`INT_ch2diffnormglossalpha` and its kin) have DiffuseColorAColorParam (0xef5cce09),
  DiffuseColorBColorParam (0x76bea808, used only with CH2DiffuseLERPSwitchBool 0x6fa53b68), a reflectance pair
  (0x7b6bb8a5, 0xf5e4bf46, about 0.018) and GlossA_floatVal / GlossB_floatVal (0x52e99da3, 0xb9de26a0). They have no
  dirt or mud layer; the exterior shader has both.
- The map's black plastic and leather are medium gloss (`blkplastic_mgl`, gloss 0.41). At the glancing angles the
  A-pillars, dash top and door tops are seen from, they reflect the sunlit scene and look tan. Use low gloss:
  plastic `interiorengine/blkplastic_lgl` (0.146; the most common stock pillar trim, 67 against 36) and leather
  `interiorengine/blkleather_lgl` (0.10).
- FH6 `gunmetal`'s first stand-in is embossed bumper-frame steel. Use `basematerials/gunmetal_rgh_001` (its interior
  twin in the cabin).
- Speaker grilles (FH6 `detail_metallic` with `speaker_151`, and `circles` details) get the map's bright keyhole metal
  and chrome ridges, a pale disc. Use `interiorengine/speaker_plastic_001`, at about 1.6 to 2 repeats a metre on
  TEXCOORD1 as stock cars have it. The converter does this for any detail material in the cabin with a `speaker_`
  map (`speaker_options()`).
- FH6 covers the dash vents with clear glass. Its stand-in is lamp glass, so the slats behind glowed. Don't draw it.
- Carbon fibre's colour (ColorColorParam 0x57c321a6, 0.352) is a material default, not a MatI parameter.

**Dial faces.** A dial face (`gaugeface` MatI) is drawn with FH2's dial material reading maps made from FH6's own
day and night pictures. Most cars name theirs `<car>_gauges_BaseColorAlpha` and `_Emissive`, in the car's zip. A
sweep of every FH6 car's plan (2026-12-04) found 113 cars whose dials came out FH2's blank stand-in for want of
those names:

- 73 have their own pictures under other names (`alf_33stradale_68_gauge_basecoloralpha`,
  `aud_gauge_012_basecoloralpha`, `aud_rs4_01_proxy_gauge_basecoloralpha`);
- 36 name FH6's library pictures, the older games' under their old names (`acu_gauges_001_diff_<guid>` and
  `_lite_<guid>`, in the library's `Textures.zip`).

So the day picture is the one the MatI names in the base colour's role, and the night picture the one in the
emissive's, from the car's zip or the library (`fh6_car.dial_pictures()`). 103 of the 113 plan with FH6's own dials
now. The rest name a night picture alone, or none.

### 4.13 The GTD's material choices

`packs\mustang-gtd\make_model.py` names each fix and says why it exists. In short:

| Option set | FH6 | FH2 |
|---|---|---|
| every model | `alcantara_ch1` | `interiorengine/suede_001` |
| every model | `mfr_badge_ch1` | `badges/for_badge_005` |
| every model | `label_ch1`, `label_metallic_ch1` | not drawn |
| body parts | `paintedmetal` | `basematerials/blkpaint` |
| bumpers | `label_ch1`, `carbonfiber_livery` | `aluminum_satin`, `carbonfiber_001` |
| grille | `detail_ch1` | `grilleplasticfilled_005`, then the black mesh |
| mirrors | `carpaint_secondary` | `carpaint` (mirror zone) |
| wing | `carpaint_secondary` | `blkpaint` |
| exhaust | `gunmetal`, `gunmetal_ch1` | `gunmetal_rgh_001` |
| wheel | `wheelpaint`, `paintedmetal`, `wheelblur_lip` | `wheelmaterials/metalicpaint_midgrey` (the rim colours work on it), `aluminum_machined_semigloss`, `specificuse/wheel_blur` |
| cabin | `plastic`, `leather`, `gunmetal` | `blkplastic_lgl`, `blkleather_lgl`, `gunmetal_rgh_001` |
| interior LOD | `interiorLOD1` | `base:interior_LOD1` |
| glass | each pane | `base:windowfront` or `base:window` |

### 4.14 Livery stickers

A race car's livery in FH6 is a set of sticker models (`bodyLivery_a`, `doorLFLivery_a`, `glassFLivery_a`,
`glassFIntLivery_a`, ...; 21 on the #36 Silvia WTAC). Their MatIs are `livery_sticker`, each reading one picture of
the car's own (`Textures\Livery\swatches\<car>_Livery_00N_BaseColorAlpha_*`, or `Textures\symbols\..._DoorTags_*`):
the colour in RGB, the sticker's shape in alpha. The stickers keep their place on the picture in TEXCOORD0 (0 to
1), as FH2's decals do.

FH2 has the same thing on its factory liveries (the Aston DBS, Audi R8 and BMW M5 TF cars, the Buick GSX's stripes):
livery models drawn with `basematerials/carpaint_livery`, paint zone 2 in the carbin. Their maps:

- a `_diff` map: BC7, sRGB (1024x1024 or 2048x2048 there);
- an `_opac` map: BC4, the `_diff` map's alpha (to within 0.6 of 255 on all three cars). 89 stock MatIs read the
  `_diff` map as their opacity map too. A separate BC4 map is what the factory liveries have, and BC4 works whichever
  channel the shader reads.

The colour parameter 0x0014a502 (0.007 grey; 0.716 on the "White" MatIs) is the material's default too, and the
Buick's coloured stripes keep it: it doesn't tint the decal. 0x0014a502 and 0xff73057f (off on most livery MatIs)
are what the TF MatIs set.

What the converter does (`fh6_car.py`):

- **Placement.** A sticker model goes into the part its own model went into (`bodyLivery_a` with `body_a`,
  `doorLFLivery_a` with the door, `glassFIntLivery_a` with `glassFInt_a`). Otherwise it goes where any extra model
  goes (the WTAC's headlight cover stickers, as it has no headlights: the body).
- **Named as an upgrade version.** Seven FH6 cars keep their stickers in models named `..livery_b` (or `_c`, `_g`,
  ...) that the carbin draws on the stock car, in a plain part or at the stock upgrade: the #55 787B's sponsors
  (`bodylivery_b`, `hoodlivery_b`, `doorlflivery_b`, `trunklivery_b`, `winglivery_b`, with no `_a` at all), the
  Warthog, the S2000 and GT-R TG cars. They are sticker models all the same, and go with the `_a` model of their
  name. One the carbin draws only at an upgrade stays out.
- **Material.** The stand-in is a copy of the Aston DBS TF's `bodyLivery_a` MatI `carPaint_livery`, by FH6 material
  (`--material livery_sticker=stock:...`; MatI names repeat across stickers that read different pictures). Each
  copy's two maps are set to the ones made from its own picture (`--livery`, `mati_texture()`). The merged MatIs get
  paint zone 0 from the base carbin; 100 stock `carpaint_livery` MatIs (emblems, engine symbols) are zone 0 too.
- **Maps.** In the car's `Textures\Livery\Swatches\`, under the base car's name:
  - the `_diff` map is FH6's BC7 blocks as they are, in a stock BC7 sRGB map of the same size and mip count;
  - the `_opac` map is FH6's alpha, mip by mip, in a stock BC4 map.

  Templates are found by size (`texture_template()`, cached in the work folder). Where there's none of that size,
  the picture is fitted to one of the same shape. The GUIDs are fixed for each car and picture (uuid5), in the file
  name and the TXCH alike.
- **Not drawn.** FH6's other livery material, `livery_transmissive` (the windscreen banner from inside), has no
  picture. A livery model of an upgrade version (`_b`, `_rally`, ...) is left out, as upgrade versions are.
- **AO.** The levelling (section 5.6) leaves the stickers' meshes out of the converted side's samples
  (`texcoords(skip_material=...)`). They sit over a panel and read its map again where they are, which made the
  WTAC's hood map 6 darker on average (out of 255). The base car's side is as before.
- **Paint cut out by an opacity picture.** A road car's lettering can be car paint with `AlphaTransparencyBool` on
  and an `Alpha_Texture` of the car's own: the 911 GT3 RS's "GT3 RS" door script and tail lettering
  (`carpaint_secondary` on `bodyLivery_a`, `doorLFLivery_a`, and a mesh in `bumperR_a`). As plain car paint its whole
  mesh was painted in the body's colour, so the lettering was lost. It goes the stickers' way
  (`fh6_car.cutout_picture()`): the picture is made the opacity map, and the colour map is one plain colour, the
  paint the car's first factory colour gives its zone (section 4.6.4: Guards Red). One with no such paint (lettering
  in the body's own colour: the M2's embossed symbols) stays plain car paint, as before; whether the game would paint
  FH2's decal material with the body's colour (`CH1DiffuseTextureSwitchBool` 0) hasn't been tried. Not seen in game
  yet.

### 4.15 Draw passes (opaque, cut out, blended)

Whether a surface is drawn solid, with holes, or see-through is decided differently in the two games, and a stand-in
can land a MatI in another pass than FH6 draws it in.

- **FH2** (`fh2-cars.md` 4.2): blended if the shader's `BLEN[0]`; else cut out by its alpha (alpha-to-coverage) if
  `ATST` (the MatI's, else the library material's, else the shader's `BLEN[1]`); else opaque. Nothing but glass
  blends.
- **FH6:** blended if the shader's `BLEN[0]`. What cuts a surface out is the parameter `AlphaTransparencyBool`
  (0x5d3e6f2d): the MatI's value, else the library material's, else the shader's default (off for the `car_standard`
  family, on for `car_label` and `car_rotatingfan`). A library material's `ATST` meta agrees with its own switch
  wherever it has both, but a car's MatI has no metas: it can turn the switch on over an opaque material (weld seams
  on `steel_ch1`), or leave it off where the material hasn't got it (`detail/grille`). The picture is
  `Alpha_Texture` (0x698ca64f); `flat_texture_white` or `maskonechnwhite` there cuts nothing.
  Other parameters that matter: `UVChoice_OnCh1_OffCh2Bool` 0x402b8ed0 (on = the first UV set), `U_Tiling_floatVal`
  0x19a7d8f1, `V_Tiling_floatVal` 0x4a3d8375.
- **The audit** (2026-12-06): every MatI of the 59 sweep cars built with FH6's own carbin, paired by name with FH6's
  (25,182 MatIs; 1,938 more couldn't be paired: base-car models, names FH6 hasn't got).

  | FH6 → FH2 | MatIs | What they are |
  |---|---|---|
  | opaque → opaque | 17,673 | |
  | blended → blended | 2,863 | glass |
  | cut out → cut out | 2,335 | screws, stitches, locks, badges |
  | label → cut out | 1,016 | |
  | cut out by a white picture → cut out | 399 | no visible change |
  | **cut out → opaque** | 566 | 52,611 triangles; see below |
  | cut out by a white picture → opaque | 185 | no visible change |
  | **opaque → cut out** | 83 | 12,435 triangles; see below |
  | label → opaque | 52 | gauge needles with a white alpha: no visible change |
  | other | 10 | |

  So 96.4% kept their pass before the rules below.
- **Cut out in FH6, solid here** (566 MatIs, 21.8 m2 of surface, of which FH6 cuts 13.1 m2 away; measured by sampling
  FH6's opacity picture over the converted triangles, `alphashare.py`):
  - fine grilles made solid on purpose (61 MatIs, about 5.7 m2 cut away: section 4.7, FH2 fades fine mesh out);
  - single decals on `detail_ch1` (314 MatIs on 54 cars, 1.2 m2 cut away): converted now (section 4.9);
  - what is left: tiled `detail_ch1` patterns (44); car paint cut by a library picture of a capsule, rivet or screw
    (8 MatIs on 3 cars, 3.2 m2: the Range Rover SVR's door handle recesses; `cutout_picture()` takes the car's own
    pictures only); rotating fans (8, 0.64 m2); decals on `plastic_ch1` (39, 0.4 m2: steering-wheel symbols) and
    `leather_ch1` (13), converted since (section 4.9, single decals); weld seams on aluminium, gunmetal, anodised metal, titanium and car paint (about 45; only
    `steel_ch1` welds had a cut-out stand-in; the metals' are FH2's own weld seam since 2026-12-12, `twin_options`'
    `WELD6`: through `aluminum_ch1`'s stand-in they were lamp reflector chrome; the painted ones not yet); a window
    net on `fabric/cloth` (0.59 m2).
- **Solid in FH6, cut out here** (83 MatIs):
  - a grille MatI that leaves the switch off, given a see-through grille (21 MatIs on 12 cars): solid now
    (section 4.7);
  - `detail_metallic_ch1` with the switch off, on `keyhole_005`, which reads the library's lock picture (24 MatIs on
    16 cars): fixed since, with the 103 more that FH6 cuts by plain white and the audit counted as "the same pass"
    (section 4.9, metallic details);
  - `chrome_ch1` and `paintedmetal_ch1` on `chrome_alpha` and `plastic_embossed_alpha` with the pack's own all-solid
    opacity map (29 MatIs): on purpose, no visible change. `passreport.py` shows them as "cut-out (whole)";
  - `chrome_ch1` with the switch off that still names a picture in `Alpha_Texture` (7 MatIs on 2 cars: the Jesko's
    speaker covers name their AO picture there, the MX-5 Cup's headlight chrome a ridge pattern). The badge converter
    cut each by that picture. Fixed: `fh6_badge()` marks a MatI `solid` when its shader doesn't blend and
    `AlphaTransparencyBool` is off, and such a badge gets the all-solid map whatever it names. Shaders that blend
    (`car_label`) are left alone. Both cars rebuilt whole; nothing else in their audits moved.
- **Cut out in both, by another picture.** Screws and stitches read FH2's library pictures (a screw is a screw).
  `detail_metallic_ch1` on `keyhole_005` read FH2's `lock_003` whatever FH6's picture is (203 MatIs on 44 cars:
  locks, circles, capsules); they read FH6's own now (section 4.9). Badges read FH6's own pictures.
- **A MatI name two of a part's models share.** A part made of several FH6 models has one list of options, and those
  keyed by a MatI's name (`--material @name=`, `--param`, `--tile`, `--lamp`, `--livery @name=`) reached every
  model's MatI of that name. Where two models give one name to different MatIs, one took the other's stand-in: the
  R8's front bumper has a carbon fibre MatI named `carbonfiber_005` and its grille model a grille MatI of that name,
  so 2,006 triangles of carbon bumper were drawn as see-through mesh. 52 such names on 29 of the 59 cars (black
  paint on plastic parts, a lamp's glass pattern on clear glass, the Huayra's rear grille as aluminium). `plan()` now
  finds them (`clash`), and gives each model of such a part the name-keyed options its own MatIs make
  (`piece_opts` in the plan; `Model.part()` and `own_part()` read it); the part's other options are as before. The
  plan says so: "its models name different materials alike (...)".
  Two things it showed up: an FH6 material the map has no row for takes its folder's fallback (the Jesko's
  4-triangle `trafficvehicle/clear_glass` MatI came out black plastic once its neighbour's lamp glass stopped
  reaching it; that material is in `MAP_EXTRA` now, as clear glass); and the R8's race bumper has a titanium MatI
  named `chrome` that is drawn as grille though its own options don't say so (it was before, too; not looked into).
- **After the three rules** (solid grilles, single decals, name clashes) and the traffic glass row, all 59 cars were
  rebuilt with FH6's carbin and skeleton (59 made whole, 0 problems) and audited again (`passes\after59-report.txt`
  against `all59-report.txt`): 97.8 % of the 25,182 MatIs keep their pass, up from 96.4 %.

  | FH6 → FH2 | Before | After |
  |---|---|---|
  | cut out → opaque | 566 MatIs, 52,611 triangles | 247 MatIs, 42,274 triangles |
  | opaque → cut out | 83 MatIs, 12,435 triangles | 61 MatIs, 7,698 triangles |
  | blended → opaque | 2 | 0 |
  | opaque → blended | 4 | 3 |
  | cut out by plain white → blended | 4 | 0 |

  The 185 cut out by plain white → opaque and the 52 gauge needles (label → opaque) are unchanged and look the same
  either way. The largest groups left: fine grilles kept solid on purpose (61 MatIs), `plastic_ch1` and `leather_ch1`
  decals (56), tiled `detail_ch1` patterns (44), and the solid `detail_metallic_ch1` details (24). Of the 61 opaque →
  cut out, 29 have the all-solid map and look the same, 7 were the badge converter's fault and are fixed since (see
  above), which leaves 25 that really are cut (the 24 `detail_metallic_ch1`, fixed since too, and one carbon MatI on
  a screw). The `plastic_ch1` and `leather_ch1` decals are converted since as well. The 59 cars were not all
  rebuilt after those three later fixes (each was proven on four to eight rebuilt cars). All offline but one car:
  the Cayman WTAC, built after the metallic details rule, was run in the game on 2026-12-06.
- The scripts and results are in `fh6-close\scripts` (`passaudit2.py`, `passaudit_all.sh`, `passreport.py`,
  `alphashare.py`, `sharereport.py`, `nameclash.py`, `decaltry.py`) and `fh6-close\passes`. Run them again
  after a change to the material rules; don't estimate.

## 5. Textures

### 5.1 The swatchbin

- A `.swatchbin` is a Grub 1.0 bundle with one TXCB 2.0 block. Its TXCH metadata holds the texture's GUID (its first
  16 bytes), the width and height (u16 at +16 and +18), the mip count (+28) and format and tiling bytes (+31 to
  +34).
- In a thumbnail the TXCH entry is at 0x28 (so width and height at 0x40) and the data at 0x53.
- A car texture's file name ends in its GUID (`<car>_<name>_<guid>.swatchbin`). A file put in another's place keeps
  that one's GUID.

### 5.2 Xbox One tiling

FH2 is the Xbox One build, and its textures are tiled as the Xbox One GPU tiles them. Every layout here was found by
decoding stock textures until they came out whole.

Common to all: an 8 x 8 micro tile, with its elements in the bit order x0 y0 x1 y1 x2 y2. 2D thin macro tiling uses 4
pipes (P4_16x16), 8 banks and a 256-byte pipe interleave.

| Texture | Element | Macro tile | Banks (width x height), aspect | Smaller mips |
|---|---|---|---|---|
| Thumbnail (BC7, 1 mip) | 16-byte block | 64 x 32 blocks | 1 x 1, 2 | |
| BC7 or BC5 map with mips | 16-byte block | 64 x 32 blocks | 1 x 1, 2 | under 64 x 32 blocks: 1D thin |
| BC1 or BC4 map with mips | 8-byte block | 64 x 32 blocks | 1 x 1, 2 | under 64 x 32 blocks: 1D thin |
| AO map (8-bit, every mip) | 1-byte pixel | 128 x 64 pixels | 1 x 4, 4 | under 128 x 64: 1D thin; each mip at least 256 bytes |
| Dash display texture (RGBA8, 1 mip) | 4-byte pixel | 64 x 32 pixels | 1 x 1, 2 | |

1D thin: 8 x 8 micro tiles in row order. A 2D thin texture is padded to whole macro tiles (thumbnails: 1024 x 512
and 256 x 128 pixels).

AO maps come in two spellings (TXCH bytes 31 to 34): `6e020090` (9,530 of FH2's 9,890) and `6d020040` (357: only
16 x 16, 64 x 64 and 128 x 32, mostly engine bays and exhausts). The second is the same pixels with every mip 1D thin,
which is what the first gives at those sizes anyway: every mip read so matches the one above it shrunk (correlation
0.98 or more on all 355 of a power-of-two size). `swatchbin.py` writes both (`AO_FORMAT_SMALL`). The two odd-sized
ones (54 x 54, 50 x 50 exhausts) take more bytes than that, and are refused.

For the block-tiled kinds (x and y in elements, e the element size in bytes):

```
t      = e * (x0 | y0<<1 | x1<<2 | y1<<3 | x2<<4 | y2<<5) + 64 * e * (macro tiles before it, in row order)
pipe   = (x3 ^ y3 ^ x4) | (x4 ^ y4) << 1
bank   = (tx0 ^ ty2) | (tx1 ^ ty1 ^ ty2) << 1 | (tx2 ^ ty0) << 2        tx = x / 32, ty = y / 8
offset = (t & 255) | pipe << 8 | bank << 10 | (t >> 8) << 13
```

AO maps are the same with t = (micro tile place) + 64 x ((y / 8) mod 4) + 256 x (macro tiles before it), and
ty = y / 32. `swatchbin.py` has all of them (`tiled_index`, `_bc7_layout`, `_r8_layout`).

Dash textures smaller than a macro tile (the 2015 GT's 32 x 32 G marker, 4,096 bytes, unpadded) are laid out some
other way.

### 5.3 Formats

Both games keep the format in the TXCH header, with the same numbers: FH2 as (u16 at +31 >> 5) & 31, FH6 as the
u32 at +64. 0 BC1, 1 BC2, 2 BC3, 3 BC4, 4 BC4 signed, 5 BC5, 6 BC5 signed, 7 BC6H, 9 BC7, 11 RGBA16F, 13 RGBA8,
19 R8. FH2's +31 low two bits are the tiling (2 = 2D thin, 1 = 1D thin), and +33 is 0x12 for sRGB. FH2 has 25
spellings of bytes +31 to +34 (e.g. AO maps `6e 02 00 90` and `6d 02 00 40`, BC7 `2e 01 12 b0` and `2e 01 00 b0`,
BC4 `6e 00 00 a0`, BC5 `ae 00 00 b0`, dash textures `ae 01 00 98` 2D and `ad 01 00 48` 1D).

`swatchbin.fh2_plan()` lays every FH2 texture out (36,987 of 36,987, all but 6 cubes and arrays, which no car
has, come back byte for byte, their mips agreeing):

- A non-power-of-two texture with mips is kept at the next powers of two, every level, its picture top left
  (the 54 x 54 and 50 x 50 exhaust AO maps are 64 x 64 in the file).
- 2D-spelled: mip 0 is 2D thin, padded to whole macro tiles even when smaller than one; a later mip is 2D while it
  holds a whole macro tile (R8 128 x 64 pixels, else 64 x 32 elements), else 1D thin.
- 1D thin: 8 x 8-element micro tiles in row order, the pitch at least the padded mip 0's >> level; an R8 mip under
  256 bytes has its pitch widened to make 256 (the 8 x 16 mips of tall AO maps); every mip at least 256 bytes.

`decode_fh2()`, `decode_fh6_image()` and `encode_fh2()` read and write any texture by its header, and the older
functions go through them: `encode_map` and `encode_bc7_map` write the template's own format (signed BC4 and BC5
as signed: 128 is 0, a flat normal's; a BC1 or RGBA8 interior LOD map as BC1 or RGBA8), `encode_ao` any AO map's
size, `decode_ui` the 1D dash textures. Encoders: BC1, BC3, BC4, BC4 signed, BC5, BC5 signed, BC7 (mode 6), RGBA8,
R8; BC2, BC6H and RGBA16F are read only.

| Kind | Format | Mips |
|---|---|---|
| AO map | R8: 255 no occlusion, 0x05 the empty background | all |
| Interior LOD DIFF, LITE | BC7 (BC1 on 4 bases) | all (512 x 512: 10) |
| Interior LOD GLOS | BC4 | all |
| Symbol sheets | BC1, BC4, BC5 | all |
| Thumbnail | BC7 | 1 |
| Dash texture | RGBA8, R first, premultiplied alpha | 1 |

DXGI formats: BC1 71, BC4 80, BC5 83, BC7 98.

UI textures are premultiplied: straight alpha draws text with bright, hollow edges. `encode_ui` premultiplies.

### 5.4 FH6 textures

- Grub 1.1 with one TXCB 0.0 block. TXCH: width and height as u32 at +24 and +28, mip count at +38. Mips in row
  order (it's the PC build), mip 0 first.
- The format is the u32 at TXCH +64 (section 5.3). Every car texture's data is exactly its mips' size in that
  format. (Telling it by the data size, as the converter used to, misread 9,679 of 71,017: BC5 normal maps as BC7,
  BC1 as BC4, signed maps as unsigned, the 30 tiny 4 x 4 AO maps not at all.) AO maps are BC4 (7,934), BC7 packed
  (9,205: red and green a bent normal, blue the occlusion) or signed BC4 (15). On 2 of 1,807 BC7 maps (46 cars)
  the blue is one flat grey and the alpha holds the occlusion: `decode_fh6_ao()` reads the alpha there. Read as
  blue, the Unimog's `rear_a` drew its cab flat at 129 beside doors shaded from FH6's `fenders_a`.
- Thumbnails: width and height as u32 at 0x4C and 0x50, BC7 at 0x8C in row order.
- A car's textures: `Textures\AO\Swatches\<name>_AO_AO_<id>.swatchbin`, `Textures\LOD\Swatches\`,
  `Textures\symbols\Swatches\`, and `Grilles`, `Damage`, `LP`, `Wiper`, `livery`. The rest are in
  `media\cars\_library\Textures.zip`.

### 5.5 Putting a new texture in

- A MatI can't be given a new texture path (section 4.2). So pick a MatI of the base car that reads a texture file of
  the car's own, copy it with `base:`, and write the new picture into that file.
- Keep its path, TXCH header (size, format, mip count) and GUID. Resize the picture to the file's size and make every
  mip (`encode_bc7_map`, `encode_map`, `encode_ao`, `encode_ui`). The data size must match.
- Check that no part that stays the base car's reads the file. (`doorTags_002_*` is read only by the 2015 GT's
  `engine_a`, which the GTD's replaces; the symbol sheets only by converted parts.)
- New entries in the car zip are read: the GTD's `UI\Textures\<car>_Cluster.swatchbin` is an added file.

### 5.6 AO maps and levelling

- A part reads its AO maps through TEXCOORD2. The carbin lists the AO maps each model reads (section 6.1). Models
  share them: the 2015 fenders' map also serves its doors, door handles and mirror bases.
- Use an FH6 map only when every model that reads it is converted. Until then, point the converted part at a white
  place in the base map (`--ao-at`). The base map's empty 0x05 areas otherwise draw black patches.
- **Which FH6 map goes into a base map.** First the one of the same name (`seatL_a` for `seatL_a_AO`, the car's
  name and a trailing `_a`, `l` or `r` aside). Where there is none, the one map that FH6's models for the base map's
  readers read between them, as FH6's carbin says: FH2's M5 keeps `seatL_a_AO`, `headlights_a_AO`,
  `taillights_a_AO` and `skirts_a_AO`, FH6's M5 CS `seatF_a`, `headlightL_a`, `taillightL_a` and `skirtL_a`, so by
  name alone none of the four paired.
- **A white place is no shading at all.** FH2's own maps are dark where a part sits in the car: through their own
  UVs the stock M5's seats draw at 31 of 255 (median; 0 to 93), its headlamps at 12, its tail lamps at 22, its skirts
  at 78. A converted part read at a white place draws at 255. In daylight the sun hides most of that. Where the
  light is all ambient (a tunnel, a quarry at night) such a part is several times as bright as the parts round it and
  looks lit from inside: the M5 CS's red seat trim, seen through the glass. Paired by their readers the M5 CS's
  seats draw at 44, its tail lamps at 30, its skirts at 69.
- **An FH6 AO map can have two files.** A newer car keeps, for one map name, the file its carbin names (BC7 as a
  rule: the occlusion in blue, a bent normal in red and green) and a second with a 7-character name instead of a
  GUID, half the size, BC4 as a rule, that holds another channel of the first (the bent normal's: about 127 all
  over). Read as occlusion, that one draws the whole panel at half its light: the M5 CS's rear bumper at 79 to 86 on
  its sides beside a body at 159 to 171 (156 to 166 with the right file), and FH6's 911 GT3 RS '23's bonnet at 127
  facing up beside wings at 241 (249 with the right file): a greyer panel in plain daylight on white paint. Neither the name nor the format tells
  them apart on every car (some 7-character files are BC7, some GUID files are BC4, some lone BC4 files are real
  occlusion), but the carbin does: of FH6's 1,310 maps with two or more files it names one file for 1,195 (the
  first by name for 882, another for 313, on 116 cars), none for 108 (maps nothing reads) and two for 7. So take the
  file the carbin names (`fh6_ao_pick()`); where it names none or two, a BC7 file before a BC4, and of two alike the
  one that isn't about 127 all over.
- **An older car's maps are in `Textures\AO` itself.** FH6 keeps two styles of AO map. Its newer cars' are
  `Textures\AO\Swatches\<name>_AO_AO_<GUID>.swatchbin`. Its older cars' are `Textures\AO\<name>_AO.swatchbin`, FH2's
  own name for them, in FH2's own format (r8) and of FH2's own kind (dark, the whole shading): where FH2 has the
  car they are FH2's pictures texel for texel (the Integra '01's 23 of 25, the DB5's 18 of 18). FH6's carbins name
  such a map for 9,514 models (a new-style one for 25,565) on 522 of its 705 cars. Looked for under `Swatches`
  alone, those models had no map: the Integra's plan paired 4 maps (17 with them read), the DB5's none (18), and
  every other converted part read a white place. `ao_stem()` gives either style's map name, and an old-style map
  goes in as it is: not shaded by the car's shape (it would be shaded twice) and not levelled. Built so, the
  Integra's wings and bumpers and the DB5's body, bonnet, bumpers and boot draw at the stock car's levels point for
  point (difference 0 at every quartile). 128 cars have one map name in both styles (the Integra's `bumperF_a`: an
  r8 file its carbin names, and a `Swatches` file nothing reads): the carbin decides, as for two files of one style.
  Over the 705 cars the plans now pair 12,686 maps (9,985 before) and leave 8,552 parts at a white place (14,736).
  Most of what is left is the shared library's maps (control arms on 468 cars, the roll cage on 352, wheels). Body
  panel maps left unpaired: 91 on 74 cars (1,239 on 209 before), half of them because a base model that reads the
  map is kept.
- **A new-style map can be FH2's own picture too.** The Cobra Daytona's `wing_a`, `doorJambs_a` and headlamp maps
  are FH2's, under FH6's `Swatches` names (same levels at every point of the models that read them). Where FH2 has
  a car of the FH6 car's name and its map of that name is the same picture (no more than 3 of 255 apart a texel),
  the map goes in as it is (`fh2_own_ao()`).
- **FH6's new-style body maps are of two kinds.** The newest cars' (BC7) hold the close-range detail alone, and
  times FH2's large-scale shading from the car's shape (`fh6_ao.py`) they land on the stock FH2 car where FH2 has
  it: the Atom's and the 33 Stradale's panels within 11 of 255 (median). About 130 cars made in between (the G65,
  the '12 Raptor, the Cobra Daytona's body, the Vulcan AMR Pro) keep single-channel maps (BC4) that hold the whole
  shading, as FH2's do, but on a linear scale: darker than FH2's picture of the same panel, and seldom white on open
  paint (the G65's roof 229, a Vulcan's 194; two ceilings stand out in the files, about 207 and 231). Shaded by the
  car's shape as well, they were shaded twice: the G65's body drew at 60 where the stock car's draws at 149, its
  doors at 52 for 156, the Raptor's body 68 under its stock truck's. Neither format nor ceiling tells the kinds
  apart on every car (the M4 CS '25's and the Mustang GTD's maps are BC4 and hold the detail alone), but the car's
  sides do. Over the painted points where FH2's large-scale level is 190 to 235, against those where it is 235 and
  over (open paint), a detail map is as light as on open paint (0.95 of it and over on 14 cars with BC4 maps), a
  whole one 0.75 to 0.90 of it (16 cars). So for a car's BC4 body maps together (`fh6_ao.whole_shading()`): under
  0.925 on the sides, with open paint under 248, they hold the whole shading; with too few side points to tell (a
  bonnet alone), open paint under 236 says so. Such a map isn't shaded by the car's shape: its level over the
  car's open-paint level, to the power 0.8, times 253 (`whole_image()`). The power is a middle one, because FH6's
  re-bakes don't all stand to FH2's pictures alike: 0.7 puts the G65's, the Raptor's and the Cobra Daytona's body,
  wings, doors and bonnet within 15 of the stock car's (median) but the 22B's bumpers, doors, sills and wing 35 to
  51 over; at 1 the 22B is within 24 and the other three up to 35 under. At 0.8 body, wings, bonnet and boot are
  within 19 on all four; the 22B's bumpers, doors, sills and wing are 26 to 42 over and the G65's front bumper 26.
  Built so, the G65's body draws at 158 (stock 158; 63 before), its wings at 166 (172; 75), its doors at 147 (160;
  58), its boot at 148 (160; 42). BC7 maps are always the detail kind.
- **A single-channel map of the detail kind can stop short of white too.** The Integra '01's bonnet is the one
  body panel FH6 baked again for it: 230 of 255 on open paint where FH2's own bonnet map is 252, beside wings that
  are FH2's own pictures. Where such a map's level on open paint is under 236 (`fh6_ao.open_level()`; the car's
  other BC4 maps' level where the map has too little open paint of its own), it is raised to FH2's 253 before the
  car's shape shades it.
- A base map kept in the game's shared library (`_library\textures\libraryao`: calipers, rotors, wheels, control
  arms; `genericassetao`: the roll cage) isn't in the car's zip, so it can't be replaced and has no white place to
  find: the converted part reads it through FH6's own UVs. The levels are a brake's or a wheel's, the pattern isn't
  the part's own. Not yet done: FH6's own maps for them as files of the pack's own.
- **A base car that keeps its bodywork's maps in the shared library is not used for its carbin**
  (`settle_carbin()`, `library_ao_parts()`). The library's `brakes`, `wheels` and `undercarriage` folders are every
  car's. Any other folder under `libraryao` is one car family's own: `r8` (AUD_R8Plus_13 and AUD_R8PlusTF_13: body,
  doors, wings, bonnet, sills, wing, interior), `86_frs_brz` (SUB_BRZ_13 and TOY_GT86_13: door jambs, sills, kits),
  `hon_nsxr` (HON_NSXRTF_05: interior) and `sub_gr` (SUB_WRXSTi_08: interior, engine bay). Read through FH6's UVs
  those maps are another car's panels: the NSX Type S built on the R8 V10 Plus had 46 % of its bonnet's paint, 66 %
  of its body's and 89 % of its number plate's on the R8 map's empty background (level 5), which showed in game
  as dark patches on the paint, the shape of a bonnet's inner frame on the bonnet, and a plate that went black in
  shade. AO only counts in ambient light, so it looked right in the sun. Where a part made for the pack reads such
  a map, the car is built by its own carbin (as `--carbin fh6`) on the same base car, where each model reads FH6's
  own map as a file of the pack's own, and the plan says so. The same NSX then reads 3 % background on the bonnet
  and a flat 213 on the plate. `--carbin base` keeps the base car's carbin, with a note in the plan that those
  parts will show dark patches. A base car with no such maps builds exactly as before (the 190E on its own base:
  every file of the pack the same).
- **A part whose map still isn't replaced takes the base car's AO layout where it is the base part's shape**
  (`ao_from_base()`, `fh6_model.py ao-like <part> <the base car's model> <out> 0.8`): each of its meshes with 0.8 of
  its vertices within 2 cm of the base car's own model of that part takes that model's TEXCOORD2 at the nearest
  place, and so reads the base car's map (the library's too) as the base car does. That is a port of the same car:
  on the DB5, 7 of the 14 such parts took it (its rotors, a wheel, the roll cage, one caliper); three calipers and
  the control arms did not (not that shape, or the base model has no AO layout to give) and stay as they were.
- `swatchbin.py ao <FH6 AO> <Mount> <base car> <its AO map in the zip> <out>` converts one (BC4 to 8-bit, resized to
  the base map's size, every mip).
- FH2's maps carry far more occlusion than FH6's (the 2015 front seats read 48 at the middle of theirs; the GTD's 202
  of FH6's). Level them: sample the new map at the converted parts' TEXCOORD2 and the base map at the base parts',
  and match the first to the second quantile for quantile. Values under 16 (the background, and black on purpose)
  don't count. 0 and 255 stay.
- The GTD's brakes have no AO of their own. They read the base car's at a white place.
- With FH6's carbin (`--carbin fh6`) a model reads the map its own FH6 map went into, not its base part's when
  that is another: FH6's '86 TRMNL RX-7's fenders, made on the 911 Turbo's body (which reads `rear_a_AO`), read
  `fenders_a_AO`, where FH6's fender map went (FH6's doors read it too). Reading `rear_a_AO` through their own
  UVs, they drew black streaks in game.
- FH6 draws some models with no AO map (a widebody's `body_d`, `fenders_f`, `trunk_f`, mirrors): their TEXCOORD2
  reads nothing. At a white place the Silvia '02's widebody drew 0.24 after FH2-style shading where its stock body
  draws 0.75, so the paint got darker as body kits went on. With `--carbin fh6` such a model takes its TEXCOORD2 from
  its converted stock sibling (`_a`, `fh6_model.py ao-like`: each vertex the UV of the sibling's nearest LOD0
  vertex facing its way) and reads the sibling's map. Where they overlap (within 2 cm) it draws the sibling's AO
  (mean difference 0.004 on the Silvia's body).
- **Many of those models do have a map of their own in FH6: its other car bodies' models** (2026-12-08). The
  importer reads FH6's carbin with the other bodies left out (`fh6_carbin()`), and looked there for each model's
  map (`fh6_aos()`), so every model of a widebody counted as one FH6 draws with no map. The NSX Type S's `body_b`
  reads `rear_b_AO` and its `fenders_b` `fenders_b_AO`. `fh6_aos()` now reads the carbin with its bodies as well
  (`carbin.to_fh2(..., bodies=True)`), and such a model gets its own map as any other does. The Silvia's models
  named above were not looked at again: some may have been this.
- **A model that reads its sibling's map through taken UVs is not one of that map's readers when the map is shaded
  by the car's shape** (`ao_readers()`). A triangle of it across a seam of the sibling's layout lies over other
  islands of the map (the NSX's `body_b`: 1,170 of 11,521 triangles of its paint, covering 3.8 times the map), and
  its shading was painted there over the stock body's: the stock car's roof, rear wings, doors and mirrors came
  out hashed in game. The triangles themselves still read what lies between islands when that model is drawn
  (`ao_like()`'s shortcut); with the rule above that is now only a model FH6 really has no map for.
- **A model FH6 has no map for, on a part whose map is the base car's family's in the shared library**, reads the
  pack's own map of that name at a white place of FH6's map of that name (`family_maps()`), and the carbin names
  the pack's map, not the library's (`own_carbin()`, noted in the report as "the pack's own map, not the base
  car's in the game's shared library"). The R8 V10 Plus's carbin names `libraryao\r8\seatF_a_AO` for its seats
  though its zip holds that map too, so the NSX's left seat read the Audi's map through its own UVs, and its plate
  lights the Audi's body map.
- A base car's model the pack keeps (its kits, corner parts, lamp models) reads a copy of the base car's map
  (`<name>_FH2`) where the pack's map of that name is FH6's now. FH6's kits' own maps take FH2's kit map names
  (`bumperF_e_AO`): the Silvia's own kit bumper drew 0.10 through FH6's map, 0.28 through its own.
- An FH6 model at a path the base car still draws a model at (a kit it keeps) is written with `_kit` after it, kit
  and body models alike. FH6's widebody `skirtL_f`, `bumperF_f` and `bumperR_f` had replaced the Silvia's own kit
  models of those names.

### 5.7 The interior LOD

- The interior LOD is what's seen through the windows from further off. The 2015 GT's `Interior_a` uses the MatI
  `interior_LOD1` with its own `interior_DIFF`, `interior_GLOS` and `interior_LITE` maps (512 x 512, 10 mips). The
  map's donor MatI has no textures, so the cabin came out flat beige.
- The GTD has `interiorLOD_DIFF` and `_LITE` (256 x 256 BC7, 9 mips) and no gloss map.
- Use `base:interior_LOD1` on the LOD meshes (the GTD's steering wheel and seats have far LODs that read it too).
  Write DIFF and LITE scaled to 512 x 512 with alpha 255 (the GTD's DIFF alpha is near 0). Write GLOS all 0 (the 2015
  GT's is 97% 0).
- Which maps (`Model.lod_maps`, `fh6_lod_maps`, `base_lod_targets`): FH6's are the files its interior LOD MatIs read
  (the most read of each kind), not files of a given name. FH6 names them `<car>_interior_DIFF` on 454 cars,
  `_interiorLOD_DIFF` on 167, `_BaseColorAlpha`/`_Emissive`, `_Diffuse`/`_Illumination`, or another car's (the Dark
  Horse reads the 2024 GT's). The files are in the car's own zip on 608 cars, in FH6's library (`_library\Textures.zip`,
  `z_<car>_alt_001` folders) on 43, and in another car's zip on 3. Where the files a MatI names aren't shipped (the 4C,
  the DB5), the car's own `Textures\LOD` maps by name are used. A look for `*_interiorLOD_DIFF_*` found 167 cars' maps;
  this finds 685 of 691. The base's are the files its own interior LOD MatI reads (7 bases have two or three of a
  kind). On AUD_R8Plus_13, AUD_R8PlusTF_13 and HON_NSXR_92 they're in the game's shared library, so they stay.
  A car with no interior LOD MatI in its converted models leaves the base's maps as they are.
- FH6 shades about three quarters of the LOD shell by vertex COLOR, which FH2's layout hasn't got, so that part reads
  one dark patch of the map.

### 5.8 Thumbnails

- `swatchbin.py fh6 <FH6 Content> <FH6 car id> <out.png>` extracts the FH6 thumbnail.
- `make_car_pack.py` fits an image to 816 x 459 (`_Big`) and 192 x 108 (`_Small`) on a transparent background and
  encodes BC7 mode 6. A stock thumbnail round trip gives 40 dB (Big) and 34 dB (Small).
- **Premultiplied alpha.** FH2's own thumbnails and maker logos are stored with each colour multiplied by its
  alpha (on its white logos' edges the colour is the alpha; no thumbnail has an edge pixel brighter than its alpha),
  and the game draws them so: colour plus the ground times one less alpha. FH5's and FH6's are premultiplied too;
  Forza Motorsport's thumbnails and logos are straight. `swatchbin.encode()` writes premultiplied colours and tells
  which kind it was given (`straight_alpha()`: a straight picture has many half-see-through pixels brighter than
  their alpha, 26% to 57% on Motorsport's, none on the Horizon games'), and shrinks in premultiplied colours,
  channel by channel. Until 2026-12-08 it did neither: a Motorsport picture was written straight, and a Horizon one
  came out of PIL's RGBA resize (which takes its input for straight) with straight colours on every edge the
  shrinking made. The game added those edge colours in full: a bright ragged line round every converted car's
  picture, and round the first new makers' badges. Drawn as the game draws them, the edge pixels more than 32 off
  the source went from 47.5% to 0.4% on a Motorsport car (the Brabham BT8) and from 3.9% to 0.3% on an FH6 one (the
  Furai). What is left is BC7 mode 6's one line of colours a block (a chrome mirror against nothing).
- A picture of your own for a pack (`thumbnail =`, `maker_logo =`) is a PNG with straight alpha, as PNGs are.
- The Autoshow draws the make and model over the `_Big` image's top left. Keep that area empty.
- The files are loose in the pack, at the path the game would read in `RC1.zip`. `Data_Car.Thumbnail` is
  `game:\Media\Stripped\RC1\Thumbnail_<car>.png`.

### 5.9 The garage shots

The two pictures of a car in MY CARS are not the thumbnail. The game renders them itself when the car joins the
garage (`bigThumb.png`, 816 x 459, and `smallThumb.png`, 192 x 108, in the save's `GarageThumbnail_<car Id>_...`
folders), with cameras from `media\ThumbnailCamSettings.xml`:

```xml
<Thumb ordinal="<car Id>" size="big|small" posx= posy= posz= facex= facey= facez= fov= roll=/>
```

- `ordinal="-1"` is the camera of every car with no line of its own. It is placed for a car about 4.5 m long. The
  game has its own lines for 394 cars: most only slide the camera sideways, and the bus (414), the box truck (1674),
  the Gurkha (2393) and the Shelby Raptor (2106) are moved well back. A pack's car has no line, so a tall or long one
  (a Unimog) showed its cab and one wheel.
- The scene, measured on 31 of the game's own shots (`fh6-close\scripts\thumbcal3.py`, `thumbcal4.py`,
  `thumbpred.py`): the car's front is to +x, up is +y, the picture's right is up x view, `fov` is the picture's vertical
  angle, the picture is 16:9. The car stands with its centre of mass over the origin, lifted by its ride height. In the
  model's own space that is a shift of (0, ride height at the centre of mass, `BottomCenterWheelbasePosZ` -
  (`WeightDistribution` - 0.5) x `ModelWheelbase`), which is within a centimetre or two of where the pictures have
  20 cars.
- `garage_cam.py` works out a car's two cameras from the built pack: the points of every part the carbin places on the
  car (upgrades too, no cockpit), stood by the figures the pack's SQL sets. The usual camera's direction, angle and roll
  are kept; it slides sideways until the car is in the middle; and where the car would still pass 0.90 (big) or 0.84
  (small) of the half width, or 0.88 of the half height, it moves back along its view, and up or down so the wheels'
  foot stays where the picture has it at the usual distance. On the game's own bus, trucks and some 90 more of its cars
  this gives the framing of the game's own lines (`thumbframe.py`, `thumbcam.py`), and it keeps the roof in the small
  picture where the game's own lines cut it (the Transit, the Raptor).
- `fh6_car.py` (`garage_shots()`) runs it after the pack is built and puts the result in the pack's `pack.ini` and
  the source's: `garage_camera_big` and `garage_camera_small`, the eight numbers in the line's order. The build's
  report says what moved. A car that can't be placed keeps the usual camera; that is never a failure of the build.
- The platform adds the lines to the game's list under the car's Id (its `docs/car-packs.md`, The garage shots). A
  pack can't bring the file itself: there is one for all cars, and the Id is the install's. A platform that doesn't
  know the keys ignores them.
- `python tools/garage_cam.py <FH2 Mount> <a built pack's folder>` prints a pack's cars' cameras.
- A picture the game has already rendered for a car in the garage stays as it is in the save.

## 6. Car data

### 6.1 The carbin

- FH2's carbin is version 5, FH6's 7 (larger, with another schema Id). Keep the base car's. Strings in it are a u32
  length and the text.
- Part sections: `u16 3, u32 part type, u32 n`, then n entries of 45 bytes: `u16 3, u8 level, u8 flag, u32 part Id,
  u32 body Id (-1: the car's own), u8, 8 floats`.
- Part types: 9 the rear wing (the only car-level one); 34, 35, 36, 37, 40 and 41 body-level (bumpers, side skirts,
  hood, roll cage).
- Each upgradeable model has a part list just before its path: `u32 kind, u32 n, n x u32 part Id, u16 15, u32
  length, "game:\..."`. It names Ids of the section before it.
- Over all 354 stock carbins, every part Id is the car's Id x 1000 + n.
- Each model entry: its path (u32 length, text), a 16-float placement matrix in rows (a model point p is drawn at
  p @ M[:3,:3] + M[3,:3], car space), a u16, its bone's name (u32 length, text), 11 bytes, a u32 count, then
  (u32 length, MatI name, u32 paint zones) per MatI. The AO maps it reads (`..._AO.swatchbin`) follow, before the
  next model's path.
- On the 2015 GT: `bumperf_a` is (part 2155000, body 2155000); `wing_a` (2155000, -1); the roll cage
  (2155001 or 2155003, body 2155000).
- FH6's carbins lay out model placements the same way.
- A part with no upgrades is a plain part: its models are always drawn. A plain part has `u8 type, u16 2, u32 type`,
  a u32 count and the models, then 8 floats (its box: minimum x y z, 0, maximum x y z, 0). Where an FH2 car has only a stock row in
  a body upgrade table, its carbin never has an upgradable part of that type. It has a plain part (22 front bumpers,
  e.g. the Aston DBS TF's and BMW M5 TF's), or nothing. 33 stock carbins have no upgradable parts at all; the 1968
  Charger FF's front and rear bumpers, hood and roll cage are plain parts.
- An empty upgrade (one that draws nothing, as the S15's stock chassis stiffness) has an inverted box: each minimum
  is +3.4e38 and each maximum -3.4e38.
- **Body parts FH6 has no upgrades for** (`fh6specs.stock_only()`, section 7.3): where FH6 gives the car only its stock row in a
  body upgrade table (`chassis`, `front bumper`, `rear bumper`, `hood`, `side skirt`, `wing`), the pack has none of
  the base car's upgrades of it:
  - `fh6specs` deletes the non-stock rows;
  - `Model.plain_parts()` makes the carbin's upgradable part of that type a plain part (`own_carbin()` keeps FH6's
    plain part). The plain part holds the models FH6 draws: the stock upgrade's, plus those of other levels the plan
    made FH6's (the base car's level 3 roll cage, FH6's cage in it). The base car's own kits are left out. Its box is
    the union of the boxes of the upgrades it takes models from.

  The #36 Dream Project S15 has all six: its race bumper, wing and roll cage are stock in FH6. Before this, it
  offered the S15's street kits, drew them on the race car, and had its roll cage only after the level 3 upgrade.
  With every upgradable part gone, a carbin has no part Ids of the car's own, so there's no `part-ids.txt`.
- **Body kits** (`fh6_car.py`: plan's `kits`, `Model.kit_parts()`, `Model.kit_carbin()`; `fh6specs.kits_sql()`).
  FH6's kits come in two layers:
  - kits on the stock body: bumpers, skirts and wings, each an upgrade drawing models of its own (`bumperF_b`,
    `wing_race`, ...), some with the stock model as well (the S15's level 2 front bumper is `bumperF_a` with side
    markers and a grille of its own);
  - other car bodies: a car body upgrade (type 2) with its own body, fenders, bumpers, skirts and hood (the
    S15's two widebodies). FH2 never has the car body as an upgradable part, so these are left out.

  For each kit type the base car has an upgradable part for:
  - **Models.** Each kit model is converted on its own (`own_part()`, as the FH6-carbin path does), on the base part
    its stock model was made on (`bumperF_b` on `bumperF_a`), else on the base car's stock model of the type (the
    S15's wing, which FH6 hasn't at stock). It gets its own AO map from FH6's, and the options that part gets. A kit
    model goes at its FH6 path, with `_kit` after it where the base car still draws a model of that path. A path
    that would be longer than FH2's longest (126 characters, `PATH_MAX`) is shortened the way a car's own models'
    are (`own_rel()`): FH6's inner `Scene` of a library platform is left out and, only if that isn't enough, the
    platform's folder gets a short name. Paths that fit stay as they are. Two of 59 cars had kit models past it.
  - **Stock models moved.** FH6's stock model of the type, where the plan merged it into another part (the S15's
    `skirtL_a` was in `body_a`, as the base car's own stock skirt is hidden), becomes a model of its own, drawn by
    the type's stock upgrade, so a kit takes its place. Where that leaves the base part it was made on with nothing
    of FH6's, and the base car's carbin draws that part as a plain one (on every car), the base car's model there is
    hidden. Left, it was drawn beside the kit's: the '73 911's RUF headlight glass under FH6's, the Unimog's LM002
    headlights, the T.50's front bumper, the Dark Horse's side marker glass.
  - **Carbin.** The upgradable part keeps the base car's stock upgrade and stock models. Each FH6 kit becomes an
    upgrade at FH6's level, part Id = base car x 1000 + FH6's n. The stock models are also drawn at each kit that
    draws what they're made of. The kit models get FH6's carbin entries: placement, LOD flags, paint zones by
    MatI name, and their own AO map or their part's. FH6's carbin can give a model MatIs of its own (materials
    that replace the model's); those are dropped, as `own_carbin()` drops them, since they name FH6's material
    library and the check refuses a pack whose carbin does (the Huayra '16's kit named FH6's `carbonfiber`). FH6's
    model has the same materials in its own MatIs, so the converted model has FH2's for them already.
  - **Database.** FH6's kit rows go in at car x 1000 + the same n (pack.ini `kits =` names the types, so the SQL
    and the carbin agree), several at one level as FH2's own kits are. Each keeps FH6's maker where FH2 has it (the
    makers are the same Ids, logos and all), else Forza's (492, `GENERIC_MAKER`; FH2's stock maker row reads "Stock"
    with HPD's logo, and the base car's kit's maker would name another tuner), and FH6's part name `'0'`. FH6's generic aero rows (1-7) are used as
    they are (FH2's are the same, but for AngleZeroDownforce); a kit's own aero row becomes one of the pack car's
    own, made as the stock aero is.

  On the street S15: four front bumpers, two rear bumpers, two skirts and five wings, 22 models of their own. Every
  carbin part Id matches a database row, and every kit model sits where its type does. The chassis still has no
  carbin entries for levels 1 and 2 (no visual change), as FH2's own S15 has it.
- **The base car's own kits too** (plan's `base_kits`, pack.ini `base_kits =`), where the base is the FH6 car's own
  body (`same_body()`): the same car, or a model year of it. That means the same model line (the media name without
  its year) and the same `FamilyBodyID` (not 0), within 3 model years: the S15 '00 and '02, the R32, the R34. The
  family alone isn't one body: FH2's family 17 is nine cars, the Integra, MR2 and both Silvias among them. The model
  line alone isn't either: the 911 GT2 '95 and '12 share it. The WTAC race car's family is 0, so it gets none. The base car's kits from makers FH6 hasn't for
  that part are kept beside FH6's. The S15 keeps FH2's INGS, Top Secret, Trial and C-West bumpers and skirts, its
  C-West hood (the hood is upgradable again) and its C-West and Trial wings. Where both games have a maker (NISMO,
  the race parts), FH6's kit stays, as it fits FH6's body.
  - They keep their rows and models, at car x 1000 + 200 + n (`keep_base_kits()`; FH6's kits have the low n's).
    An FH6 kit model whose path is a kept kit's goes at `_kit`.
  - They're moved to sit on FH6's body (`Model.kit_offset()`): the shift between the base car's stock model of the
    part and the pack's, by what the kit fits to (`KIT_REF`). The S15's FH6 body sits higher than FH2's: front bumper
    3.8 cm up and 1.3 cm back, rear bumper 8.3 cm up and 2.9 cm back, hood 2.7 cm up, skirts 2.5 cm up, wing 5.1 cm up.
    The carbin's placement for each kept kit model carries the move (its translation row).
  - They're still shaped for the base car's body: FH6's S15 is about 2.5 cm wider each side at the bumpers. In the
    game the bumpers still sit a little low, but close enough to the body to keep.
- **Widebodies: FH6's other car bodies as FH2's Body Kit conversion** (with `--carbin fh6`; `plan()`'s `bodies`,
  `Model.body_parts()`, `Model.body_carbin()`, `fh6specs.bodies_sql()`; pack.ini `bodies =`). Awaiting its first
  test in the game.
  - **FH2 has the feature whole, and no stock car uses it** (fh2-cars.md 2.5). The car body is a part like the
    engine (`List_UpgradeCarBody`, part enum 2); its `UpgradeTypes` has the type (38, "Body Kit", in the Conversion
    area) and `Upgrades` its options (143 stock, 144 level 1), the very rows FH6 has; the shop lists a type with
    more than one row; and the garage resets the body's eight parts to the new body's on a swap. In FH6 every
    bumper, skirt and hood row belongs to one body (its `CarBodyID`); only the wings belong to the car. 111 of
    FH6's cars have a second body, 11 of them a third or fourth.
  - **Nothing is cut or merged.** Each model only another body draws (`body_d`, `fenders_f`, `bumperF_d` ...) is
    converted on its own, as it is, on the base part its `_a` model is made on, else the body's. A number plate
    too, since 2026-12-07 (section 3.14).
  - **Carbin.** The car body part (2) is an upgradable part, as FH6 has it, with no plain one beside it (so on all
    120 of FH6's such carbins): an upgrade for each body, each model listed by the bodies that draw it (the S15's
    Liberty Walk body draws `body_a` too, with `body_f` over it). What the plain part had beyond FH6's models (the
    base car's corner parts) is drawn on every body. The kit parts get the other bodies' upgrades beside the car's
    own, each naming its body; a plain part becomes an upgradable one for it. A part FH6 has plain is drawn on every
    body. The roll cage's upgrades are there again for each body. The two games' part and upgrade records are the
    same versions (2, 3 and 3).
  - **Database.** Body k (1 to 3, by FH6's Id) is `Data_CarBody` car x 1000 + k: the car's own with FH6's
    differences between the two (track, width, ride height: the tyres are drawn at the body's track, so they move
    out with it). Its car body upgrade is car x 1000 + FH6's own n, level 1 (FH6 has a few at 10 to 12; FH2's shop
    has no option for those), FH6's maker where FH2 has it, else Forza's (FH2 hasn't Liberty Walk's 660 or Rocket
    Bunny's 661). Its rows in the eight body tables go in a block of their own, car x 1000 + 700 + 100 x (k - 1):
    FH6's own rows for that body in the kit tables (each body has one stock row there, most at level 3), the car's
    own body's rows again in the others, with FH6's tyre width and weight differences.
  - The earlier way (each widebody laid across FH2's kit slots, then its body cut at the middle of the wheelbase)
    didn't work in the game and was taken out; this replaces it.
  <!-- shortcut: a second body's chassis rows and roll cage are the car's own body's, and its maker's name and logo
  are Forza's where FH2 hasn't the maker; FH6's own for both when a car shows the difference -->


### 6.2 Part Ids

- The carbin draws an upgradeable part's model by (part Id, body Id). Those are database row Ids, which are primary
  keys, so a pack car's own rows can't keep the base car's. A model whose Ids match no row isn't drawn (a GTD with an
  unpatched body of its own had no front bumper).
- A car sharing its base car's body needs only its rear wing Ids changed. A car with a body of its own (Id car x 1000)
  needs every part Id and body Id of the car changed (16 places on the 2015 GT).
- The Id is only known when the platform gives it. So `make_car_pack.py` stores the carbin as deflate in stored
  blocks (byte u of the carbin is at u + 5 x (u // 65535 + 1)) and writes `<car>.part-ids.txt`:

```
zip cars\<car>.zip        the zip, under media
entry <offset>            where the carbin's local header is in it
at <offset> <n>           a 4-byte Id there is set to <car Id> * 1000 + n (a line for each)
```

- The platform sets them in its copy of the zip on the temporary drive and fixes the local and central CRCs.

### 6.3 Locators.xml

- FH2 reads `Locators.xml` from the car zip. No other car file (carbin, `.avpins`, `Lights.bin`) holds a copy of its
  values.
- The pack has FH6's exhaust locators, as many as FH6 has: the base car's beyond that are taken out and FH6's
  beyond the base car's are added (`exhaust_locators()`; `docs/forza-motorsport.md`, "The stray exhaust flame").
- `carLocator_Exhaust_001` and `_002` are where the backfire flames come out. Copy FH6's `SceneTransform` for them
  (FH6's car space is the converted model's). The GTD's are (-0.386, 0.154, -2.459) and (0.391, 0.156, -2.459); the
  2015 GT's (-0.605, 0.152, -2.330) and (0.612, 0.152, -2.335).
- `paddleShiftUp` (on the right paddle) and `paddleShiftDown` (left) are where the driver's hand goes for a paddle
  shift. Every stock paddle-shift car has them, with GUIDs `9b600968-dcc8-4288-9aa6-7c7c2d5a3b0b` and
  `e46baad6-ad1d-441e-9846-cbed53df91ad`. Add them as copies of the file's `stickShift` block, renamed, unrotated.
  The GTD's are made from FH6's paddle bones (`bonePaddleShifterR`/`L` in its steering wheel model): the middle
  across, seven eighths of the way up, on the face away from the driver.
- The position is `value._41`, `_42`, `_43` of the `SceneTransform`. Keep the file's CRLF line ends.
- Every other locator both cars have is FH6's as well (`Model.locators()`): the seat cameras, the look-at point,
  doors and door handles, lamps, bumpers, the engine and its smoke. Two kinds stay the base car's: the wheels' (the
  wheels go where the physics put them) and, where the steering wheel was fitted to the base car's driver
  (`steer_fix()`), the steering wheel's. Measured on 58 builds of the 59-car sweep (2026-12-06,
  `scripts\lightloc.py` in the sweep's scratch folder): of the locators both cars have, every one but those two
  kinds is at FH6's place on every car but one (next bullet); the driver's seat camera is FH6's on 57 and the
  passenger's on 56 (FH6 has none on the rest).
- FH6's transform goes in at the locator's own place in the file (fixed 2026-12-06). It used to replace the first
  text in the file that matched the base car's transform, which is another locator's when two are alike: the
  Corvette ZR1 '09's `root` and `carLocator_engineSmoke` are both the identity, so under the Viper ACR '08 FH6's
  engine smoke place (1.16 m back, turned 120 degrees) went into `root` and the smoke stayed at the origin.
- A locator only the base car has stays where the base car has it. On 30 of the 58, FH6's file has no `audio_engine`,
  `audio_exhaust`, `audio_intake`, inner door handles, `lookLeft`, `lookRight`, `lookCloseRight`,
  `lookCloseCenter`, `engineStartStop`, quarter panel or boot locators (it has `lookCloseLeft` on all 58), so those
  are still at the base car's places. What FH2 does with each isn't known, and they look like template values more
  than placed points: on the 27 cars where both files have them, the base car's and FH6's are at the very same
  place on more than half (a median 0.0 cm apart for every one of them, `scripts\locrule.py`), though the two are
  different cars. So nothing is worked out for them. A locator only FH6 has isn't added (`carLocator_passenger` on
  28, `carLocator_fuel` on 15).

### 6.4 Wheels and track

- FH2 wheel models have no tyre; tyres are drawn separately. A wheel model's frame is x 0 to 1, y and z +-0.14, the
  same in FH6. The GTD's wheel replaces the base car's `scene\_library\Scene\Wheels\<base>_wheelLF`.
- The game draws the tyres' outer faces at the body's `Data_CarBody.ModelFrontTrackOuter` and `ModelRearTrackOuter`
  (m). Wider tyres with the same value grow inwards. On the 2015 GT it's 1.837 = its 1,582 mm track + 255 mm tyre.
- It draws each tyre and rim at its corner's spindle bone. On most cars the game puts that bone itself, at a wheel
  place of its own (game+0xf6d0d0 sets the spindle and hub bones per corner). It doesn't where the car's state
  machine (`.gsf`) has `suspension<corner>:distancefromrest`: 16 stock cars, among them the LM002, Bronco, H1, Ram
  Runner, Raptor, Atom and X-Bow. There the skeleton and the suspension clips pose the spindle, and the tyre is drawn
  wherever the skeleton has it, across and along. Those 16 keep their spindles on their wheels (within 4 cm along
  and 6 across). The Unimog, on the LM002, drew its rear tyres at the LM002's axle, 43 cm ahead of FH6's, and all
  four 14 to 21 cm in. `suspension_moves()` moves the skeleton so each such spindle is on the source car's wheel: the
  highest bone above it that nothing else moves, wholly, with its clips (the Unimog's whole rear suspension; its
  front hubs, under the knuckles `pivots()` puts at FH6's pivots). Passed in game, 2026-12-13.
- The base car's corner models (wheels, discs, drums, calipers, arms) and its `carLocator_wheel*` locators go to the
  source car's wheel places across and along (`wheel_shift()`); on 352 stock cars the locators are within 2 cm of
  the carbin's wheel entries along the car at 94 % of the corners. The height is left: the game draws it from the
  ride height (the Panda's base entries are 19 cm wider and the SVJ's 13 cm off in height, both drawn right).
- Rim diameter is the car's (`List_UpgradeRimSize*`). Tyre widths and track are its body's, so changing them needs a
  body of its own.
- `track = <front>, <rear>` (mm, wheel centre to centre) sets them as track + tyre width. The GTD: 1725 and 1734 with
  325 and 345 mm tyres give 2.05 and 2.079.
- FH6 adds a body's stock wheel spacing to its track (`List_UpgradeCarBodyTrackSpacingFront` and `...Rear`, the row
  with `IsStock` 1). Eight Forza Edition cars and one race car have one, from -0.045 to 0.335 m, on a body row that
  keeps the plain car's track: without it their wheels sit up to 17 cm inside their wide arches each side. With
  `fh6 =` it goes on the pack body's track (`fh6specs.stock_spacing()`; section 7.3, "Wheel spacers").

### 6.5 Calipers

- The carbin places calipers apart from their rotors. The 2015 GT's rear calipers are 0.137 m behind and 0.033 m above
  the hub, turned 15 degrees; the fronts 0.172 m behind. FH6's GTD has its rear calipers placed at the hub (the model
  holds the offset).
- FH6 draws right-side models as the left ones' matrices mirrored (x -1). FH2 doesn't.
- So each caliper is moved to sit where it does on the FH6 car, relative to its rotor. With M2 and M6 the caliper's
  matrices on the two cars and R2 and R6 the rotor's: A = M6[:3,:3] @ inverse(M2[:3,:3]) and
  b = (M6[3] - R6[3] - (M2[3] - R2[3])) @ inverse(M2[:3,:3]), then `place`. The boxes match FH6's to 1 mm.
- A caliper model's skeleton is the whole car's (headlight bones and all), but its meshes sit on `<root>`. `place`
  used to refuse any model with a bone away from its origin, which was 513 of FH2's 1,239 caliper models (41 %): the
  base car's calipers stayed, up to 37 cm from FH6's. It now moves each mesh in its own bone's frame (A' = R A Rᵀ,
  b' = (t A + b − t) Rᵀ for the bone's R and t), so only bones the meshes use matter; it refuses only a vertex buffer
  that meshes on differently moving bones share. All 1,239 stock calipers are accepted, and every one's meshes are on
  an unmoved bone. A move under half a millimetre with no turn is left out (it used to count as a failure).
- FH6 sometimes draws a caliper scaled: 18 of its 691 cars, from 0.81 to 1.32 (the Atom's rear calipers are its
  front model at 1.125). FH2's carbin matrices are rigid, so `place` takes a uniformly scaled A and puts the scale
  into the vertices; normals and tangents turn only.
- A converted disc or drum is moved so it sits against its wheel as the source car has it, and its caliper with it,
  keeping the source car's spacing between them. The base car's entries hold its own spacing: the Unimog's discs on
  the LM002's entries sat 10 cm in from the wheel face, where FH6 has them at 29 cm.

### 6.5.1 Brakes and control arms, corner by corner

The corner parts (calipers, discs, drums, control arms) are the base car's models with FH6's made in them, drawn
by the base car's carbin entries, whichever carbin the pack has. So what a corner can show depends on what the
base car draws there. These rules decide which FH6 model goes into which base model (`plan()` in `fh6_car.py`); the
plan's notes name each one that applies. They were found on 59 FH6 cars built both ways (2026-12-05 and -06).

**How the two games keep them**
- Calipers hang on `hubLF` ..., discs and drums on `spindleLF` ..., control arms on `controlArm_LF` .... A brake's
  carbin entry carries the corner's place and its model is drawn about its own origin. A control arm's entry has no
  place: its meshes are laid out about its bone. Both games do it this way.
- FH6's `skeleton.modelbin` stands the hub, spindle and control arm bones at one stock place on many cars (the
  Giulia GTA's and the Golf Rallye's are the P1's, to the centimetre); the game moves them. So a brake can't be
  checked against its wheel's bone offline. A caliper is checked against the disc at its corner instead.
- A model's name isn't proof of its corner. FH6's carbin draws one model at several corners on some cars (the E46
  M3: its LF caliper and disc at all four; the 911 Desert: its LF disc at both fronts and its LR's at both rears).
  The Sprinter Trueno FE's `caliper_4_pistonsLF` is its front caliper, drawn at both fronts, and its
  `caliper_4_pistonsRF` its rear one, drawn at both rears. Where a name and the carbin disagree, the carbin
  decides: left is -x, the front +z. That holds for the base car's models too: the Diablo SV '97's
  `LAM_caliperLR_002` is drawn at the right rear and `LAM_caliperRR_002` at the left rear, in both games' carbins.
- Names the corner pattern reads: `<car>_caliperLF_001`, `<car>_rotorLF_001`, `<car>_drumLR_130` (52 of FH6's 705
  cars and 27 of FH2's 354 have drum models; some FH6 rear "rotors" are drums too), `controlArmLF_a` with any
  letter, and `caliper_4_pistonsLF` (two FH6 cars: the Vivio RX-R FE and the Sprinter Trueno FE, with one disc,
  `rotor_steel`, named for no corner). A `rotorCap` isn't a disc. Not read yet: the middle axle's `caliperLM` and
  `rotorLM` on two six-wheelers.

**With either carbin**
- A base model of a corner is made of FH6's model of that kind and corner.
- A corner FH6 has no model of its own for gets the FH6 model its carbin draws there (the E46 M3's rear calipers
  are its LF one). A caliper placed by its disc (section 6.5) is placed by the entries at the corner being made.
- A base model is matched by the corner its own carbin draws it at. Where FH6's model of that name is drawn at
  corners, but not at that one, the base model is made of the one FH6 draws there (the Sprinter's right front
  caliper is `caliper_4_pistonsLF`; the Diablo's two rear calipers keep their names, as both carbins swap them).
- A disc or caliper named for no corner goes into the base model of each corner the carbin draws it at (the
  Vivio's `rotor_steel` into all four of the 1965 Mini's).
- Drums and discs stand in for each other, as the names never match: FH6's drum goes into the base car's disc of
  that corner (the '83 F-150's rears, the Sports 800's all four), and FH6's drum or disc into the base car's drum.
- A base control arm under another letter takes FH6's arm of its corner (the P1's fronts are `controlArmLF_d`).
- The base car's caliper at a corner where FH6 draws a brake without one, and its control arms where FH6 draws
  none, are hidden (16 of the 59 cars). Left as they were, the base car's calipers sat on FH6's drums.
- What's left has "no place for it at its corner": an FH6 model of a kind the base car draws nothing of there.
  Where FH6 draws a model that has a place at another corner too (the Vivio's front calipers at the rear, on a
  base with no rear calipers), the plan says nothing is drawn there.

**With FH6's carbin and skeleton** (`--carbin fh6 --skeleton fh6`) FH6's skeleton has FH6's corner bones, so the
pack can draw corner models the base car has no entry for:
- An FH6 control arm, caliper, disc or drum the base car draws nothing of the kind for at its corner is the pack's
  own model: made on its own at its own path (on the body's part, for its materials and AO), and drawn by FH6's
  carbin entry on FH6's bone (control arms or rear brakes on 7 of the 59 cars). Base models that won't stay drawn
  don't count as drawn (the 1965 Mini's control arms are under `scene\exterior` and hidden).
- A base control arm that hangs on no bone (the 1981 Scirocco's, fixed to the body) gives way to FH6's own.
- A caliper or disc FH6 draws at a corner too where the base car draws nothing of the kind is the pack's own at
  every corner, and the base models it would have been made in are hidden (the Vivio's two calipers, each drawn
  front and rear on its side).
- An own caliper's entry is in FH6's frame, and the disc beside it is the base car's entry. So its place is moved
  by the difference between the two discs at its corner, which keeps FH6's caliper-from-disc offset, as the
  `place` rule above does. Its corner is taken from where the entry stands, not from its name.
- The pack's carbin leaves out the base car's corner entries the plan hides, and those of a part name the pack
  draws itself.
- Where the base car's kits keep its skeleton (`--skeleton fh6` is left out then: converter.md, "From the command
  line"), the car is planned again without these rules: the base car's skeleton may have no bone for the models.

None of this has been seen in the game. Every build passed the check, and the builds were measured offline: each
own model's bone is in the pack's skeleton where FH6's skeleton has it, each own control arm lies inboard of its
bone as a stock one does, and each own caliper is as far from the disc at its corner as FH6's is (to 0.0 cm on
every car that has one). How the arms and the own rear brakes follow the wheels is the game's to show.

### 6.6 Lights.bin

- `Lights.bin` holds the light sources (glows): 76-byte records with a preset index into `LightPresets.bin`'s per-car
  list, the light code, a model index, a position and a direction. `LightPresets.bin` holds the `PG_Function_*`
  presets.
- Mesh headers hold no light data.
- The pack has FH6's lights, not the base car's (`Model.lights()`, `fh6_lights.py`; the formats are in
  fh2-cars.md): FH6's `Lights.bin` and `LightPresets.bin` made FH2's, each lamp model's lights on the pack model
  it was made into, so a glow sits where FH6's lamp is. A light's bone goes to the base car's bone of that name, its
  type to FH2's, and its preset to the nearest FH2 stock one; FH6's extra spot lights and stacked near and far
  glows are left out. The base car's pair stays only where FH6's car has none.
- Measured on 58 builds of the 59-car sweep (2026-12-06, `scripts\lightloc.py`): all 58 have FH6's lights, 3,501
  of FH6's 4,206. Of the 705 left out, 116 are on models the pack hasn't got, on 32 cars: the number plate's lamp
  on 31 (the plate isn't converted, so a pack car has no plate lamp), lamps of upgrade parts on three (the 620R's
  kit bumper, the Golf Rallye's light pod, the Sierra 700R's second headlights; FH6 hangs no light on its first),
  and the Corvette ZR1 '70's wing side marker glass, whose place another FH6 model takes in the plan. Since
  2026-12-07 the plate and its lamp are converted (section 3.14); the lamp's light is one of FH6's spot lights, so
  it is still left out, and counted with those.

### 6.7 Dash displays

- FH2 draws a car's displays from a XAML page of its own, `UI\<car>.xaml`, rendered at 1280 x 720 and drawn by
  `interiorengine/digitalgauge` through the screen mesh's UVs.
- A different screen mesh shows different parts of the page, so the new car needs a page laid out to it. The GTD's
  screen mesh shows the page's pixels 249-1027 x 18-395 (cluster) and 358-922 x 393-692 (centre screen).
- Bindings: `Tach`, `Gear`, `Speed`, `Odometer`, `TripMeter`, `GAccelX`, `GAccelY`, `GAccelText`. Animations use a
  StoryboardController with `SeekPct`.
- Fonts: `DG1_Arial`, `Moire`, `DG2_LCD`, `DG4_PF_Ronda_Seven`, `DG5_QuartzMS`. They hold digits, punctuation and the
  gear letters (P R N D) only; other letters show as boxes. No stock page puts words in a TextBlock: words are
  pictures.
- Textures: `UI\Textures\*.swatchbin`, named in the page as `.png`. RGBA8, premultiplied alpha, tiled (section 5.2).
- The GTD's page is `packs\mustang-gtd\dash.xaml`, copied as `UI\<base>.xaml` (the pack tool renames it with the rest):
  a bar tachometer to 8,000 (red from 7,700), gear, speed in MPH, odometer and trip on the cluster; the 2015 GT's
  accelerometer on the centre screen. Its words are a texture made by `make_model.py`.

### 6.8 Driver shift animation

- The driver's shifting follows `Data_Drivetrain.ShiftSystemID`. A car's drivetrain is its stock
  `List_UpgradeDrivetrain` row's (`Ordinal` = the car, `IsStock` = 1), not `Data_Car.PowertrainID`.

| ShiftSystemID | Driver shifts with | Stock FH2 cars |
|---|---|---|
| 1 | H-pattern stick | 241 |
| 2 | paddles | 62, all with paddle locators |
| 3, 4 | automatic, with paddles | |
| 5 | automatic | |
| 6 | sequential stick | |

- FH6's values mean the same (176 of 181 shared cars agree). `fh6specs.py` copies it to the car's own drivetrain (the
  GTD's is 2; the 2015 GT's 1).
- Every car zip has `scene\Drivers\default\shiftUp`/`shiftDown` (stick) and `shiftWheelUp`/`shiftWheelDown` (paddle)
  `.gr2` animations.
- ShiftSystemID 2 needs the paddle locators (section 6.3).

## 7. Database and physics

### 7.1 What the pack SQL does

`make_car_pack.py` writes `<car>.sql` with `{car:<media name>}` wherever the car's Id goes. It uses INSERT ... SELECT,
so it works on whatever database the platform builds on.

- `Data_Car`: a copy of the base car's with the new Id, `MediaName`, `ModelId` = the Id, `ContentId` 0 (no licence
  check), and the pack's name, short name, price, year and thumbnail.
- Every table keyed to the car by `Ordinal` or `CarId` is copied: upgrades (`List_Upgrade*`), suspension and
  anti-roll bar physics, `Combo_Colors`, `CameraOverrides`, `CarPartPositions`, `Data_Car_Buckets`. The car's own
  row Ids (base Id x 1000 + n) become `{car} * 1000 + n`. `Combo_Colors` rows get new Ids after the highest.
- Rows those copies point at by an Id in the car's range, in a table with no car column, are copied too and
  renumbered the same way (`pointed_sql()`). In practice that's the wings' own aero: 109 of 354 stock cars' wing
  rows name `List_AeroPhysics` rows numbered as the car's (the Escort RS Cosworth's 1272901 to 903). Without
  them, the renumbered wing rows pointed at nothing.
- `BucketListChallenges` isn't copied: it would put the car in a second Bucket List challenge.
- Engines, drivetrains, the body and the wheel are shared with the base car, unless the specs give it its own.
- `DisplayName` and `ModelShort` are text. The top bar shows names only from the string tables, so the platform gives
  each a key in `Data_Car.str` (from 0xFF00).

### 7.2 The media name and the zip

- The copy keeps every string and offset as it was, so the new media name must be as long as the base car's
  (`FOR_MustangGTD25` and `FOR_MustangGT_15` are both 16 characters). The name is rewritten in entry names and in
  file contents (ASCII and UTF-16): paths such as `game:\media\cars\<name>\...` in the carbin, models, materials and
  light files.
- Compiled shaders (`.pso`) are left as they are. They name the base car only in a debug path, and their bytes are
  checked when they load.
- The zip keeps FH2's layout: entries in upper-case name order, local headers without extra fields, each entry's data
  offset in a 0x1123 extra field of its central-directory record. Unchanged entries keep their compressed bytes.
- `model =` names a folder (or zip) laid out as inside a car zip. Each file replaces the base car's file at that path
  (matched without case) or is added. The base car's name is rewritten in them too.

### 7.3 FH6's stock physics (`fh6 =`)

With `fh6 = <FH6 media name>` and `make_car_pack.py --fh6 <FH6 Content>`, the car gets FH6's stock physics:

- a body (Id car x 1000), an engine (Id car) and a drivetrain (Id car) of its own, copies of the base car's with
  FH6's values on their stock rows. The upgrades stay the base car's, except for the parts FH6 has no upgrades for,
  which have none (below).

**Parts FH6 has no upgrades for** (`fh6specs.stock_only_tables()`). Where FH6 gives the car only its stock row in an
upgrade table, the pack deletes the base car's other rows there, so there's nothing to fit. Each table is keyed as
FH6's is: by the engine (`EngineID`, the pack's own is the car's Id), the drivetrain (`DrivetrainID`, the same), the
body (`CarBodyID`, the car's Id x 1000) or the car (`Ordinal`). The swaps (`List_UpgradeEngine`, `...Drivetrain`,
`...CarBody`) are keyed by the car. Body parts also become plain parts in the carbin (section 6.1).

- Why: the stock rows carry FH6's values, so the base car's street-to-race ladder was fitted over parts that may
  already be race ones. The #36 Dream Project S15 has 28 such tables in FH6: its engine parts, brakes, anti-roll
  bars, clutch, driveline and body are stock at race level (3). Its race cam upgrade swapped in the S15's own cam
  (redline 9750, the S15's StartRPM 4437 for FH6's 5967): the game's PI for it fell from X 999 to D 305, with 105 hp
  more.
- FH2 has such cars: 22 to 31 engines with only a stock camshaft, intake, exhaust or valves; 52 cars with only stock
  brakes.
- Where FH6 has upgrades, they're FH6's own (below; the body kits in section 6.1), its drivetrain swaps and
  aspiration conversions among them ("Swaps, conversions and long gearboxes" below), but for FH6's widebody car
  bodies (FH2 hasn't any). There are no engine swaps (`engine_sql()` drops them: FH6's are other FH6 engines).
- A save whose car has one of the deleted upgrades fitted names a row that's gone: refit stock parts before
  installing such a rebuild.

**FH6's own upgrades** (`fh6specs.upgrades_sql()`, `UPGRADES`). Each FH6 upgrade goes in at its own level where FH2
uses that level for the table; otherwise it's left out. FH2 never has two upgrades at one level in these tables.
New rows get Ids stock + 500 + n (FH2's own upgrade Ids stay below car x 1000 + 400). Each copies the base car's
upgrade at that level (for its part name and maker), or else the stock row. Then the base car's upgrades are deleted.

| Table | How FH6's rows go | Levels |
|---|---|---|
| tyre widths, rim sizes | FH6's step from its stock size, on the pack's stock row (the same as FH6's on the 177 shared cars, level for level, 94-100%) | FH6's |
| weight | FH6's step in mass, centre of mass and inertia block, on the pack's stock row | FH6's |
| restrictor plate | as FH6's: the same columns and values as FH2's own (torque scale 1.04-2.05 at levels 1 and 2); FH6's stock row too, where the pack has none | 1, 2 |
| gearbox | as the stock gearbox (`ROWS['gearbox']`); one with more than 8 forward gears is fitted to FH2's 8 ratio columns (`fit_gears()`, below) | 1-3, and FH6's 6, 7, 8 and 11: its six-, seven- and eight-speed race gearboxes and its four-speed, each named for FH2's shop ("Race gearboxes by gear count" below). FH6's 9 and 10 (nine- and ten-speed) stay out: FH2 holds eight gears. FH2's 4 is its rally gearbox, which FH6 hasn't (it matches none of FH6's on the shared cars): FH2's own is made by FH2's rule ("FH2's rally gearbox" below) |
| springs | the row as the stock's; its physics rows made from the base car's at that level (FH2's suspension type: rally 16 and 17), FH6's values by the stock springs' factors, Ids car x 1000 + 500 / 600 + n | 1-4 (4 rally, as FH2's), and FH6's 5, drift springs, named in FH2's shop (below) |
| tyre compound | FH2's own tyre for each level: 1 street (compound 5), 2 sport (6), 3 race (7), 5 off-road (9), the same on every FH2 car. FH6's 1 and 15 are street, 2 sport, 3, 4 and 6 race, 5, 7 and 8 rally/off-road/snow; 9 (drag) is left out | as mapped |
| differential | FH6 keeps its settings as fractions where FH2 has torques, so the base car's rows stay, but only at the levels FH6 has | FH6's |
| anti-roll bars | as the stock rows (`ROWS`); physics rows as the springs' (Ids car x 1000 + 500 / 600 + n), the stock bars' factors | FH6's (1-3) |
| brakes, clutch, driveline | as the stock rows (`ROWS`; the clutch's and the brakes' FH2-only columns from the base car's row at that level) | FH6's (1-3) |
| chassis stiffness | as the stock row; the base car's row at that level changed where it is, its Id kept (the carbin draws the roll cage by it), a new one where it has none | FH6's (1-3) |
| engine parts (intake, exhaust, valves, ignition, fuel, oil cooling, pistons) | FH6's torque scale as a ratio to its stock row, on the pack's (every stock engine part's is 1 in both games; FH6 changed the gains: a third equal level for level, the median ratio 1.000) | FH6's (1-3) |
| displacement, flywheel | the same, for the torque scale and displacement, and the flywheel's inertia (another scale: median 1.176) | FH6's (1-3) |
| camshaft | FH6's own torque curve (`cam_curve()`): resampled on the pack's rpm steps, carried on past its end at constant power; its peak and engine braking in the same ratio to the stock curve's as in FH6; FH6's redlines. The engine's curves then run 500 rpm past FH6's highest cam redline (`engine_sql(top_redline=)`) | FH6's (1-3) |

**Swaps, conversions and long gearboxes** (2026-12-08). Three things the tables above left the base car's, or left
out, are FH6's now:

- **Drivetrain swaps** (`fh6specs.swaps_sql()`). Both games keep a swap as a `List_UpgradeDrivetrain` row that
  names one of a few drivetrains every car shares, each with a gearbox, clutch, differential and driveline of its
  own. 2102 (all-wheel drive) and 2170 (rear-wheel drive) are in both games under those Ids, with the same drive
  type and shift system: 395 of FH2's 396 swap rows and 738 of FH6's 743. The car had its data template's swaps
  (`make_car_pack.py` copies them with the other mechanical rows); it gets FH6's instead.
  - FH6's: the drivetrain, `PowertrainId` (the drive and where the engine sits: rows 0-7 in both games), weight and
    weight distribution change.
  - FH2's: the price FH2 asks for that swap (5,000 on every one; FH6's 10,000 is its own economy's), the levels 1
    and 2 in FH6's order (FH2's lone all-wheel-drive swaps are at 1, FH6's always at 2), and the stock row's
    manufacturer (FH6's is a row FH2 hasn't).
  - Left out: a swap to a drivetrain FH2 hasn't (FH6's electric one, 3774, on five cars), or to the drive the data
    template's drivetrain has already. An electric car still has none (section 7.3's motor notes).
  - Check: on the 14 sweep cars that FH2 has too, the swaps made are FH2's own, drivetrain, level and powertrain.
- **Aspiration conversions** (`fh6specs.forced_sql()`, for an engine FH6 calls naturally aspirated). A turbo or
  supercharger that can be fitted to a naturally aspirated engine is a row in the forced-induction tables that
  isn't stock, at levels 1-3, with intercooler rows beside it. Both games keep them so (FH2: 204 of its 212
  naturally aspirated engines, FH6: 300 of 344), and on the shared cars most rows are the same level for level, so
  FH6's rows go in as they are, as a forced-induction engine's do. The engine stays naturally aspirated and keeps
  its manifold rows. FH6's level 4 turbos (single and twin; FH2's go to 3) go in at 4, named in FH2's shop (below). An engine made naturally aspirated here for
  want of FH6's stock rows gets none: its boost is in its curve.
- **Gearboxes with more than eight forward gears** (`fh6specs.fit_gears()`). `NumGears` counts reverse in both
  games. FH2 has ratio columns for eight forward gears and its own gearboxes stop there; FH6 has ten, and 20 of its
  cars have nine or ten (the NSX Type S, the nine-speed Mercedes and Nissan, the ten-speed Fords and Lexus, the
  Jesko and Gemera). Their rows went in saying nine or ten gears with eight ratios. Such a gearbox now keeps its
  first and its top gear, so the car pulls away and tops out as in FH6, and of the gears between the six that leave
  the steps most even; `Data_Car.NumGears` says 8. The NSX Type S loses its 6th. Their sport and race gearboxes
  (FH6's levels 2 and 3, left out before) go in the same way.

Proved offline with `fh6-close\scripts\upgsql.py`, which makes a build's pack SQL again from its
`pack-src\pack.ini`, runs it in a copy of FH2's database and checks the rows: the 59 sweep cars, five Motorsport
and three FH5 builds, 0 problems (the tools before: 5, the nine-speed cars). Conversions on 23 of the 59, swaps on
all 55 petrol cars. Two packs made again whole pass `fh2_contract.py`. None of it has been driven.

**Race gearboxes by gear count** (2026-12-08). Beside its race gearbox (level 3), FH6 sells a race gearbox for
each other gear count from six to ten (levels 6 to 10) and a four-speed (level 11): one set of ratios a gear count
for every car, a final drive of the car's own, 3,000 credits each. 683 of FH6's 705 cars have some. FH2 has no
part at those levels, and its shop had no name for them.

- **How the shop lists a part.** The game joins a car's parts to the `Upgrades` table on the part type and the
  level (its query at `0x141F7D870`: `Upgrades.Level = PartTable.Level AND Upgrades.IsException =
  PartTable.IsException`). A part at a level `Upgrades` hasn't is never offered; one row there offers that level on
  every car with a part at it. So the pack's SQL adds the row (`fh6specs.shop_level_sql()`), once, whichever pack
  comes first: `INSERT OR IGNORE`, and only where the level has no name yet. The ids are FH6's for the same levels
  (293, 294, 295, 302; FH2's own stop at 273). Another mod's wheel options use the same way of adding levels, on
  other part types and from id 1000.
- **Tuning.** The game lets a gearbox's final drive be tuned above level 1 and its gears above level 2 (the tests
  at `0x141059310` and `0x141059340`, used at `0x140F67856`), so these are as adjustable as the race gearbox. The
  tuning screen holds eight gears.
- **Which go in.** The six-, seven- and eight-speed and the four-speed, at FH6's levels, with FH6's ratios, final
  drive, weight, shift time and price (as the stock gearbox's row is made). The nine- and ten-speed stay out:
  fitted to FH2's eight ratio columns they would be two more eight-speeds.
- **The name.** The game shows database text only by string table keys, and no FH2 text says a gear count, so
  each starts with the race gearbox's name and description: the shop shows "Race Transmission" once a gearbox, in
  level order (race, then six-, seven-, eight-speed, then the four-speed). Where the platform makes string keys of
  names given as text in `Upgrades` (FH2 Mod Platform from the version after 2.9.2; its `Platform_Features` table
  has the row `upgrade names as text`), the same SQL then names them "Race 6-Speed Transmission", "Race 7-Speed
  Transmission", "Race 8-Speed Transmission" and "Drag 4-Speed Transmission", each with a line of its own
  (`fh6specs.GEARBOX_NAMES`). The SQL makes an empty `Platform_Features` where there is none, so on an older
  platform the question is no error and the game's own name stays.

Proved offline as the swaps above (`upgsql.py`, which now also asks the game's own join whether the shop lists each
gearbox once, and compares the rows with FH6's): the 59 sweep cars, 0 problems, all 55 petrol cars with two to four
of them; three FH5 builds the same; five Motorsport builds have none to give (Motorsport sells none). Two packs made
again whole pass `fh2_contract.py`. Not seen in the game's shop yet.

**FH2's rally gearbox, drift springs and level 4 turbos** (2026-12-09).

- **FH2's rally gearbox** (`fh6specs.rally_gearbox_sql()`). Every FH2 car with gearbox upgrades has a rally gearbox
  at level 4 (353 drivetrains), and FH6 has none, so imported cars had none. FH2 makes all of them by one rule
  (`RALLY_SHAPE`): six forward gears of one shape (350 of 353: first gear x 1, 0.6217, 0.455, 0.3549, 0.2942,
  0.2502), a 4.4 final drive, geared so that first gear at the stock redline is about 59.4 km/h on the rear tyres
  (top gear about 237 km/h; a 4% spread over 349 cars, 2% on first gear), the stock gearbox's reverse, the race
  gearbox's weight and inertia, no shift time, 2,400 credits. The pack makes the same, from its own redline and
  tyres, where the car has a race gearbox (as FH2's cars do) and isn't electric or a CVT. Id: the stock row's + 590.
- **Drift springs** (FH6's springs at level 5, 590 cars). Named in FH2's shop as a kind of race springs, with FH6's
  shop id for them (278), and made from the base car's race springs (`UPGRADES`, `'template'`), with FH6's values,
  so they are adjustable as race springs are: FH2's tuning screen goes by a spring row's range, not its level.
- **Level 4 turbos** (FH6's single and twin turbos at level 4: 273 and 345 engines, conversions included). Named in
  FH2's shop as a kind of race turbo, with FH6's shop ids (312, 313); FH6's rows as they are (`forced_sql()`,
  `TURBO_LEVELS`).
- **Names.** Where the platform makes keys of text names, the new levels read "Drift Springs and Dampers", "Race
  Big Turbo" and "Race Big Twin Turbo"; elsewhere, the race part's name. The rally gearbox is FH2's own part and
  keeps FH2's name.

Proved offline with `upgsql.py` (a copy that also checks these: `upg3\upgsql3.py`) over the 71 sweep
builds, as an older platform and as a new one: 53 cars get the rally gearbox, 57 drift springs, 55 level 4 turbo
rows; the shop lists each once; no problems beyond the 5 builds the tools before stop on too. Not seen in game yet.

**Wheel spacers** (2026-12-08). FH6 sells spacers by car body: `List_UpgradeCarBodyTrackSpacingFront` and
`...Rear`, a stock row and up to three options (levels 1 to 3; 100, 200 and 300 credits), each a `Spacing` in
metres. 485 of FH6's 705 cars have front options and 495 rear ones; FH5 has the same tables. FH2 has no such part.

- **What `Spacing` measures.** How much wider that end's track is, each wheel half of it further out. FH6's
  Forza Edition cars say so: their body rows keep the plain car's track and their stock row has a `Spacing`, and
  their painted bodywork is wider than the plain car's by about that much (`scripts\spc_unit.py`, with
  `fh6_car.bodywork_width()`: the Tacoma's 0.25 m for 0.3, the Hongguang's 0.24 for 0.335, the Evija's 0.09 for
  0.11). Twice it would put their tyres 14 to 21 cm outside their arches.
- **The stock row** is part of how the car stands, so it goes on the body's track (section 6.4).
- **The options** go into tables of the same names and meaning, which the FH2 Mod Platform (from the version after
  2.9.2) makes parts of FH2's shop from: Front Track Width and Rear Track Width under Tires & Rims, with the car's
  own steps (its `docs/car-packs.md`, "Wheel spacers"). `fh6specs.spacers_sql()` writes a stock row of no spacing
  and FH6's options as the gain on FH6's stock row, on the pack's own body, with Ids `{car} * 1000 + level`. The
  SQL makes the two tables where there are none, so on an older platform the rows are in nobody's way and the
  car has no spacers.
- **Where the platform leaves them out.** FH2 has no part slot for spacers, so the platform borrows the
  restrictor plate's at the front and the electric motor parts' at the rear. A car whose engine has restrictor
  plates gets no front spacers (27 of FH6's 485: race cars), an electric car whose motor has parts no rear ones
  (14 of 495). The platform's log names them.
- **Not carried.** A car's other bodies' own steps (the platform has one set a car), and FH6's tyre profile
  options (`List_UpgradeCarBodyTireAspectRatioFront` and `...Rear`), which FH2 has no part for either.

Proved offline: `upgsql.py` over the 59 sweep cars, once as an older platform has the database and once with the
platform's tables in it first: 0 problems both ways (the rows equal FH6's less its stock row, the track is FH6's
plus its stock spacing, the gearboxes' names are text only where the platform says it makes keys); the platform's
own rules then make shop rows for the 43 of the 59 with options (`spacers_test.exe --rows`: 40 at the front, 39
at the rear, every option with a name). Two cars built whole (the NSX Type S, and the 190 E Forza Edition for its
stock spacing: 10.5 and 8 cm on its track) pass `fh2_contract.py`, and the first's pack run through the platform
itself in a scratch folder gets its spacers and the gearboxes' names as shop rows and string keys. Not seen in the
game's shop or driven yet.

**Fixed and adjustable physics.** A physics row's columns are converted by factors of their own (an anti-roll bar's
default, minimum and maximum by 1.702, 1.579 and 1.625), which broke a row's shape: the street S15's stock front bar
came out at 18.8 with a range of 9.06 to 8.8. FH2's every street and sport bar and spring (levels 0-2) is fixed,
minimum = maximum = default, and its race and rally ones (3 and up) are a range around the default; FH6's are too.
`ranges()` puts each converted row back in FH6's shape (where FH6's minimum is its maximum, all three are the default;
else the range is widened to hold it), stock rows and upgrades alike: over the seven regression cars, 83 fixed rows at
levels 0-2 and 126 ranges at 3 and up.

**The stock parts' levels** become FH6's (`UPDATE ... SET Level`). This applies where FH2 has stock rows at that level
in that table (every table has level 3 ones, on FH2's own race cars) and the table's upgrades are FH6's or there are
none. On the base car's ladder, a stock part at FH6's level would sit at one of the base car's upgrades: the GTD's
anti-roll bars are stock at FH6's 2, and the base car has sport ones at 2. A race car's stock parts are then race
parts, as in FH6. On the #36 Dream Project S15, 24 stock parts are at level 3, the weight at 2, and the tyres at 3.

On the WTAC this gives FH6's tyre width (295 to 310 mm), rims (18 to 19 and 20 in), its 74 kg weight reduction,
restrictor plates, rally springs, and street and rally tyres. It has no gearbox or diff upgrades: FH6's are race
gearboxes by gear count and rally or drift diffs, none of which FH2 has. The eight regression packs build, pass the
sandbox test with 0 dangling references, and have no upgrade at a stock part's level and no two at one level
(body kits aside).
- FH6's database is `media\Stripped\gamedbRC.sqlite`. The GTD is car 4270, engine 4415, drivetrain 4348.

177 cars are in both games. Their stock rows tell, column by column, what carries over. `fh6specs.py` works this out at
each build:

| Kind | Columns | What's done |
|---|---|---|
| The same in both games | dimensions, weights, centre of mass, brakes, gear ratios, clutch, redline, ride heights, listing figures, ShiftSystemID | copied |
| Retuned by a steady factor | springs (about 0.90-0.97), dampers, anti-roll bars (about 1.6), camber (2.0), MaxStretchDelta (0.5), engine inertia (0.76), driveline inertia (3.75), simulated lateral grip (1.086) | FH6's value over the median FH6/FH2 ratio |
| One scale in both games, by what the games share rather than by the cars | the body's downforce, front and rear; a wing's and a front bumper's downforce and drag | copied ("Aero" below) |
| Different meaning | differential columns, SuspensionPhysicsTypeID, UseProgressiveSpring, SwaybarDamping, AngleZeroDownforce, TireAeroHack*, BiasHandbrake | the base car's kept |

The factors in brackets are the medians over the shared cars.

- Torque and forced induction: both games keep a turbo or supercharged engine's curve before boost, and a stock
  turbo or supercharger row adds the boost (FH2's own forced-induction engines' stock curves peak at about 0.69 of
  the listed torque). FH2 has FH6's tables, columns (but for FH6's `releaseOrder` and `OffThrottleMomentInertia`) and
  aspirations (`List_Aspiration`: 2 Turbo, 3 Twin Turbo, 5 DSC, 6 CSC), and the shared cars have the same values in
  them (median FH6/FH2 1.000 on every column). So the copy gets FH6's own rows (`fh6specs.forced_sql()`): the stock
  turbo, supercharger and intercooler rows and their upgrades, Ids car x 1000 + the row's own number, FH6's level 4
  left out (FH2's go to 3). Its engine takes FH6's `AspirationID_Stock`, `StockBoost-bar` and graph scale
  (`EngineGraphingMaxPower`, `EngineGraphingMaxTorque`), with FH6's curve as it is. The 2002 Silvia Spec-R: 158 lb-ft
  before boost, a single turbo at 0.72 bar and an intercooler for its listed 205 lb-ft. The GTD: FH6's DSC.
- A naturally aspirated FH6 engine (or one whose forced induction FH6 hasn't the stock rows for) gets FH6's curve
  shape scaled to its listed peak torque, and is naturally aspirated (`AspirationID_Stock` 1, no boost). One FH6
  calls naturally aspirated gets FH6's aspiration conversions too ("Swaps, conversions and long gearboxes" above).
  Engine swap upgrades are dropped either way.
- FH2 holds its engines to this: every one of its 211 NA engines has a stock `List_UpgradeEngineManifold` row and none
  of its 142 forced-induction engines has one; every forced-induction engine has the stock row its aspiration names
  (TurboSingle, TurboTwin, DSC or CSC) and a stock intercooler row (FH6 the same). A forced-induction copy gets no
  manifold rows, not even its base engine's. A naturally aspirated copy of a forced-induction engine (the Escort RS
  Cosworth's) gets those of the stock NA engine nearest it in displacement (`carspecs.manifold_donor()`). The stock
  row is the same in every engine: level 1, TorqueScale 1, no price or mass. Without it, the Panda on the Cosworth
  never finished loading.
- The centre of mass and inertia block move by the stock row's change, on every weight row of the body.
- Aero of its own: `List_AeroPhysics` rows car x 1000 + 901 (the wing) and + 401 (the front bumper).
- **Aero** (since 2026-12-16) is FH6's as it is: the body's downforce front and rear, and the wing's and front
  bumper's downforce and drag. The three games use one scale for it: FH2's generic race wing (row 8: 34.02 to 90.72
  kg of downforce, drag 20 to 45) and race front (row 4: 22.68 to 45.36) are the same numbers in Motorsport, and
  FH6's and FH5's generic rows are FH2's too (only AngleZeroDownforce differs, which stays the base car's). The
  totals agree where FH2 kept a car's own numbers (the Enzo: 514 in FH2, 497 in FH6, 505 in Motorsport).
  Before, each column went by its own median FH6/FH2 ratio: the body's front by 0.57, its rear by 0.51, a wing's
  downforce by 1.89 (from 7 cars) and a front bumper's by 3.96 (from 3). Those few cars are FH2's hand-tuned ones
  (the P1 and Veneno share one body figure, 310/575, and with the LaFerrari and Zonda Cinque run 1.4 to 1.7 times
  FH6's and Motorsport's),
  so the factors measured tuning, not a scale, and they disagreed with each other: the front lost downforce and
  the rear gained it. A high-downforce car came out with its balance pushed back and more downforce than its
  springs could carry: the 787B (FH6) had 1,265 at the figures' speed with 31 % at the front where FH6 has about
  40 %, and its rear springs used 89 % of their travel under it; the Cadillac V-Series.R (Motorsport) had 1,723 with
  14 % at the front (Motorsport's own: 1,228 with 26 %), past its rear travel (117 %), riding the bump stops. FH2's
  own most loaded car, the P1, uses 76 %. In game both felt as if they had grip and lost it at once (the tester,
  2026-12-16). Their springs, dampers and anti-roll bars were checked too and are FH6's car within its game: FH6's
  787B is damped at 0.056 of critical, in the top 2 % of FH6's cars, and so is the pack.
- Tyre compound: the FH2 compound that most shared cars with FH6's compound have (the GTD: FH6 11 `Semi_Slick` is
  FH2 7 `b`). Where no shared car has FH6's compound and tyre model, an FH6 slick, racing or drag tyre gets FH2's
  race tyre: the commonest upgrade row of its grippiest road compound any car has, 7 `b` (FH2 lists an
  `8_RacingSlick` no car uses). The #36 Dream Project S15's 13 `Slick` had kept its base car's road compound. Else
  the compound shared cars with FH6's have under any tyre model, else the base car's.
- Ratings and PI: FH6's, put in FH2's terms by a straight-line fit over the shared cars (PI R^2 0.955). FH2's own fit
  from the simulated figures runs past every car it knows: FH6's grip and braking beat all of FH2's. The GTD comes out
  at PerformanceIndex 0.887, S2.
- The hand-entered spec keys (section 7.4) are refused alongside `fh6 =`.

### 7.4 Specs instead (`carspecs.py`)

| `pack.ini` key | Example | What it does |
|---|---|---|
| `power`, `torque`, `redline` | `815 @ 7400`, `664 @ 4800`, `7500` | an engine of its own (Id car) with a stock torque curve through those points |
| `engine_sound` | `FOR_MustangGT500_13` | its engine's `MediaName`: the sound bank |
| `engine_name` | `5.2L V8 - DSC` | as the game shows it |
| `displacement` | `5163` | cc |
| `weight` | `1969` | kg: added as MassDiff on its own body-upgrade rows |
| `tires` | `325/30 ZR20, 345/30 ZR20` | stock tyre and rim sizes, upgrades moved with them; a body of its own |
| `track` | `1725, 1734` | mm, wheel centre to centre; a body of its own |
| `top_speed`, `zero_to_60`, `zero_to_100`, `quarter_mile`, `handles_like` | `202`, `3.2`, `6.6`, `10.6 @ 134.9`, `CHE_CorvetteZ06_15` | the Sim* figures, then ratings, PI and class |

- `engine_sound` and `engine_name` change the car's own engine, so they need `fh6 =` or `power` and `torque`.
- Torque curve: the camshaft row's `TorqueCurveFullThrottleID` names a `List_TorqueCurve` row: `TorqueScale` (N m)
  times `NumTorqueValues` values, evenly spaced from 0 to `TorqueCurveMaxRPM`. The new curve is monotone cubic
  (PCHIP), in the base engine's steps, running 500 rpm past the highest camshaft redline.
- `SimPeakPower` is in units of 100 W. `CurbWeight` is kg / 100. `ClassID` runs 0 (D) to 5 (S2).
- Weight: a car weighs what its body's `List_UpgradeCarBodyWeight.Mass` says. `List_UpgradeCarBody.MassDiff` counts:
  1,000 kg there took the 2015 GT from A 749 to B 654.
- The forced induction is in the real engine's figures, so the copy gets no supercharger or turbo upgrades and no
  engine swap. (An `fh6 =` car keeps FH6's own: section 7.3.)

### 7.5 PI, ratings and class

- An unowned car in the Autoshow shows its stored `Data_Car` ratings (`SpeedRating`, `HandlingRating`,
  `AccelerationRating`, `LaunchRating`, `BrakingRating`), `PerformanceIndex` and `ClassID`. The PI number shown is
  roughly 906 x PerformanceIndex + 127.
- Once the car is owned, the game works them out itself and writes them back.
- Over the game's own cars the ratings follow the Sim* figures closely. `carspecs.py` fits that on the stock database
  at each build (PI to within about 0.025).

### 7.6 The car group (`fh2_bucket.py`)

FH2's `CarBuckets` has ten headings (`ParentBucketId` 0) and 28 groups under them; `Data_Car_Buckets` has one row a
car (336 of its 354 cars), `CarId, CarBucket, BucketHero`. The exe reads `CarBucket` for the Autoshow's and the
garage's grouping, for the championships a car may enter (`Campaigns.CarBucket`, by the group or its heading), and
for the opponents' pool (`SELECT Id, CarBucket, MediaName, PerformanceIndex FROM Drivable_Data_Car JOIN
Data_Car_Buckets ...`). It never reads `BucketHero`. `make_car_pack.py` copies the base car's row, so a pack car had
its base car's group.

FH5 and FH6 have the same two tables with the same Ids for the groups FH2 has, and 21 more (49 in all); Forza
Motorsport has `CarDivisions` and `DataCarExtended.CarDivisionId` instead. Year, `CountryID`, `RegionID`,
`DriveTypeID`, `EnginePlacementID` and `CurbWeight` are the same numbers in FH2 and FH6 on all but a handful of the
178 cars they share, so the two games' rows compare as they are.

`fh2_bucket.pick()`:

1. a car FH2 has (same media name): FH2's own group;
2. a source group with one FH2 candidate (`SOURCE`, `DIVISIONS`): that group. 98 of 100 shared cars right;
3. several candidates: the one whose two nearest cars are nearest (`apart()`: ten years 1, another country 1 and
   another region 1 more, another drive 1.5, the engine elsewhere 1, weight 3 and power to weight 2 a factor e, the
   same make and model 1.5 off), with 2 added for every five years the car is outside the group's own cars' years
   (two years' slack; a group that reaches FH2's newest cars has no last year, and a car newer than any of FH2's
   counts as its newest). 110 of 139 shared cars right, 123 under the right heading;
4. no group in its own game: all 28, by likeness.

Two exceptions to the figures: a car that doesn't drive all four wheels isn't put in an off-road group when its
candidates include another kind (FH6's Utility Heroes: a ute is a muscle car, a van a cult car); and Drift Cars are
sorted without their power and as their make's other cars (FH6 lists a drift team's Supra as American, under the
make Formula Drift).

The pack's SQL deletes the copied row and inserts the car's own (`fh2_bucket.sql()`), written by `make_car_pack.py`
from `pack.ini`'s `group = <name or Id>`; `fh6_car.py` writes that line (`fh2_group()`), or `--group` does.
Not changed: `CarTypeID` (Production, Pre-Tuned, Race: the same in both games on every shared car, but FH2 has one
Race car and what it does with the type isn't known) and `FamilyModelID`/`FamilyBodyID`, which stay the base car's.

### 7.7 A maker FH2 hasn't got (`makers.py`)

A car's make is a row of `List_CarMake` (`ID, DisplayName, ManufacturerCode, CountryID, IconPath, IconPathLarge,
IconPathBase, Profile`; FH2 has 66, Ids 1 to 200), and `Data_Car.MakeID` points at it. `MakeName` is the maker's
`DisplayName` on every one of FH2's cars, `MakeIcon` is 'BOING' on all of them, and a car's `CountryID` and
`RegionID` are its maker's (`List_Country`). A car whose `MakeID` has no row stops the game in its car lists, so the
importer never wrote a make FH2 hadn't got: the car stayed under its base car's.

Forza keeps a maker's Id from game to game: of FH6's 96 makers FH2 has 51 under the same Id and none under another,
and the same goes for Forza Motorsport's 97. So a new maker's row takes the source game's Id. One doesn't fit,
Datsun's 124, which is another maker's in FH2; it gets the highest Id below 200 that neither game uses
(`makers.pick_id()`). Countries 1 to 24 are the same in all three games; a maker from one FH2 hasn't got (25 on:
Rimac's Croatia, NIO's China) leaves the car its base car's country.

What the pack carries, from `pack.ini`'s `make = CHV`, `maker_id = 192`, `maker_name = Chevron`, `maker_country = 9`
and `maker_logo = from-game/maker-logo.png` (`make_car_pack.new_maker()`, `maker_sql()`):

- **the row**, inserted only where the platform's `Platform_Features` has `maker names as text` and no row has the
  code yet, and **the car's move** to it (`MakeID`, `MakeName`, `CountryID`, `RegionID`), only where a row with the
  code is. Both look the maker up by `ManufacturerCode`, so a second pack of the same maker, or another mod's row
  under another Id, is joined rather than doubled;
- **the name**, as text in `DisplayName` and `Profile`. The game shows a maker's name only from `List_CarMake.str`;
  the platform gives the text a key there from `0xFF00` (the game's own end at `0xF60D`) and makes the car's
  `MakeName` the same reference. FH2's own profiles are placeholders and shown nowhere, so the name stands in;
- **two logos**, `Stripped\RC1\Manu_Logo_<code>.swatchbin` (220 x 184) and `L_Manu_Logo_<code>.swatchbin`
  (440 x 376), BC7 with one mip and premultiplied alpha as FH2's own in `Stripped\RC0.zip` (5.8), encoded over the
  base car's maker's as the template. `makers.py` keeps a badge straight from the game to the PNG (the Horizon
  games' logos, premultiplied, are divided back) and the encoder premultiplies it. The badge is cut out by its alpha and scaled to 86% of the picture each way (`makers.fit()`; FH2's own
  fill about 85% of the width). Without `maker_logo` the row has the base car's maker's two paths.

Where the importer reads it (`fh6_car.new_maker()`, `maker_logo()`; names from the car's own game first, the badge
as "Which picture" below says):

| | names | badge |
|---|---|---|
| Forza Motorsport | `media\base\StringTables\EN.zip`, `List_CarMake.str`, by key name `IDS_DisplayName_<Id>` | `media\pcfamily\ui\textures\data_bound\manufacturer_logos_wide.zip`, `manu_logo_<code>.swatchbin`, 400 x 100 BC7 in plain rows (the badge about 200 across), else `manufacturer_logos_large.zip` (140 x 140) |
| FH6 (and FH5) | `media\stripped\stringtables\EN.zip`, `List_CarMake.str`, the texts in the order of its `IDS_DisplayName_<Id>` list | `media\stripped\RC0.zip`, `L_Manu_Logo_<code>.swatchbin` (156 x 113 for Datsun) or `Manu_Logo_<code>.swatchbin` (220 x 184, FH2's own small size), whichever has the badge wider |

FH6's names read by position agree with Motorsport's read by key on all 65 makers both have but for Subaru's
capitals. All 45 of Motorsport's makers FH2 hasn't got have a name and a wide logo
(`python -I tools\makers.py list <FH2 gamedbRC.slt> <the game's database> fm <its Content folder>`).

**One maker by its Id, not its code.** The games agree on Ids and nearly on codes. Mercedes-AMG, 137, is `AMG` in
Motorsport and `MA` in FH6, whose `AMG` is AMG Transport Dynamics, 86. (Porsche and SRT have other Ids in the later
games than in FH2, which doesn't matter: FH2 has both by code.) So a maker is looked for in another game by its Id
and its files there by that game's own code (`makers.game_code()`), and the code a pack carries is a Horizon game's
for the Id before Motorsport's, so that a Mercedes-AMG from either game finds the same row.

**Which picture** (`makers.best_logo()`). FH2's menus are dark and its own one-colour logos white (Subaru, Acura,
Jeep). The Horizon games draw theirs the same way, so a Horizon game's picture is taken first (15 of the 45).
Motorsport draws for a light ground: 15 badges are plain black and others have black lettering or rings with
nothing round them (Auto Union, Saleen's wide one, Ligier, Forsberg). `makers.for_dark_ground()` takes the badge's
outline three solid pixels deep; where more than 0.65 of it is near black and without colour, every uncoloured pixel
is turned over (black to white, white to black) and coloured ones stay. The share is 0.74 or more on the badges
that need it and 0.54 or less on the rest: Chaparral, Eagle and Chevron have a light rim inside one dark pixel and
are left as drawn. 19 of the 45 are turned. Two keep dark small print under a mark that shows (HDT's "Special
Vehicles", BRM's scroll).

Proof so far is offline (2026-12-08). The Chevron B16's and Brabham BT8's packs, run through the platform's test
build in a stand-in folder, give the game's database rows 192 (`CHV`) and 110 (`BRA`) with name references from
`_&857997056` and each car under its own with no car left pointing at a missing maker, `List_CarMake.str` with both
names, and the two logos of each beside the thumbnails; through a platform without the feature the same packs leave
the cars under Ford and Ferrari. A check of the statements alone (`makers_join_check.py` in the scratch scripts) has a row another mod added under another Id joined, and the
statements run twice make one row. Not seen in
game: how the Autoshow's maker list shows a new maker and its badge, and whether an Id above FH2's 200 (Gordon
Murray's 218, FH6's up to 262) is taken as readily as one below.

## 8. Engine sound

### 8.1 FH2's engine sound

- One FMOD Studio bank per car: `media\audio\fmodanthem\durango\PG_<name>.bank`. The bank's FMT version is 0x2E
  (early FMOD Studio 1.x); its FSB5 uses mode 10 (MPEG). The game loads `PG_<Data_Engine.MediaName>.bank`, and only if
  the file exists.
- Samples are fixed-RPM loops named for their RPM (`Engine_05357`, `Exhaust_...`, `Intake_...`), plus backfire,
  burble, blow-off and shifter one-shots. Events are under `/Master/PG_Cars/`. (The GT500 '13's bank has 34 Exhaust
  and 18 Intake loops and no Engine loops, plus supercharger whine layers.)
- Each car has three engine sound groups, `AudioObjectEngineGroup{Engine,Exhaust,Intake}Fmod`. Each plays an FMOD
  Studio event and copies the car's values into its parameters every update (section 8.7).
- Each group's channel group is the event's own "Master Bus" with 8 DSPs, index 0 at the output end: `[0] Pan, [1]
  Pan, [2] Fader, [3] Send, [4] Pan, [5] Send, [6] Send, [7] Lowpass Simple`. The sends go to return 20 (at level
  0), 19 (`/ANTHEM/19_REVERB_TUNNEL`: 0, rising to 1 in tunnels and under bridges) and 18 (a small level). A Send
  DSP's parameter 0 is its return Id, 1 its level.
- Above the event, in FH2's `MasterBank.bank` (same folder): a car's engine bank names the group `ead1b420`, and
  that group's parent `a8942b15` holds an "FMOD Highpass Simple" at 80 Hz (then an effect of six parameters, a send,
  an "FMOD Lowpass Simple" at 22 kHz and a pan) on the way to `883fd938` and the master bus `b5b52ad3`. The
  high-pass is named only on its bus and in its own definition, so no snapshot or controller moves it. By FMOD's
  description it is one 6 dB an octave section: 10 dB down at 26.5 Hz, 5 at 53, 3 at 80, 1 at 160. Read from the
  bank (2026-12-07), not measured: a capture of a known sound idling in FH2 would measure it. Everything a car's
  engine groups play goes through it, SynthWrapper's sound included.
- The effect of six parameters after that high-pass is a compressor (the bank's built-in effect type 0x12): -27 dB,
  4:1, 20 ms, 200 ms, 7.5 dB of make-up. So FH2 itself squeezes every car's engine sound hard, SynthWrapper's
  included: what a group makes above about 0.045 of full scale comes out four times flatter in dB. FH6's own mixer
  squeezes its cars another way (8.2). There is no equaliser on FH2's path.
- FH2's exe holds the effects FH6's mixer names, so their workings can be read there: FMOD's distortion is
  `out = (1 + k) x / (1 + k |x|)` with `k = 2 level / (1 - level)` (game+0x19F55F0), and the `Turn10Saturator`
  (parameters "Input Gain" in dB and "Saturation") is a soft clip, `a = |x| x gain; if a > s: a = a / (a + 1 - s)`
  with the sign put back (game+0x20FE30).
- FH2's `Reverb_Templates.xml` and `Reverb_Snapshots.xml` are identical to FH6's (tunnels: `12_PGTunnel`).

### 8.2 FH6's engine sound

FH6's engine sound is granular. `media\audio\modularcars\<car>-Engine.xml` says what each car plays:

```xml
<ModularCar>
  <GranularEngine>
    <Parameter Name="RPMScalar" Stock="0.95" Street="0.95" Sport="0.95" Race="0.95" />
    <Channel Name="Engine" Stock="G_V8SCM_American_Muscle_12_Eng" ... Race="G_V8SCM_American_Muscle_12_Eng" />
    <Channel Name="Exhaust" Stock="G_V8SCM_American_Muscle_12_Exh" ... Race="G_V8NM_American_Race_12_Exh" />
    <Channel Name="Intake" Stock="G_V8NM_American_Muscle_1_Int" ... Sport="G_V8NM_American_Muscle_11_Int" Race="G_V8NM_American_Race_13_Int" />
    <Channel Name="InternalL" />
    <Channel Name="InternalR" />
    <Channel Name="Turbo" Profile="Muscle" />
    <Channel Name="SuperCSC" Profile="Muscle" />
    <Channel Name="SuperDSC" Profile="Muscle" />
    <Channel Name="Transmission" Profile="Muscle" />
  </GranularEngine>
  <Properties>
    <Property Name="EngineBank" Value="GS_ModularCar" />
    <Property Name="Burbles" Value="ModernV8Muscle" />
    <Property Name="Backfire" Value="V8" />
    <Property Name="AntiLag" Value="V8" />
    <Property Name="TurboBOV" Value="Muscle" />
    <Property Name="CentrifugalBOV" Value="Muscle" />
    <Property Name="ThrottleBody" Value="ThrottleBody_Modern" />
    <Property Name="Limiter" Value="Limiter_Modern" />
    <Property Name="GearCrack" Value="Race" />
    <Property Name="IdleRPM" Value="700" />
  </Properties>
</ModularCar>
```

- Engine, Exhaust and Intake name a grain set for each upgrade level (Stock, Street, Sport, Race). InternalL and
  InternalR are the cabin channels (empty on the GTD).
- Turbo, SuperCSC, SuperDSC and Transmission name a profile. `media\audio\cars\ModularCarConfig.xml` turns a profile
  and level into a set through its PartLevelTables. The GTD's supercharger: `EngineSynthSuperDSC`, profile Muscle,
  Stock = `Supercharger_V8SCM_American_Muscle_5_DSC`. That set runs at 3 x engine RPM (ControlValueFactor 3), has
  loops only, and follows boost (a NormInductionPressure curve).
- Properties pick the one-shots and their banks. The GTD: Backfire V8 (12 sounds), ThrottleBody_Modern (1),
  Limiter_Modern, GearCrack Race, IdleRPM 700. Its supercharger is a displacement type, so it has no blow-off. It has
  no transmission whine at stock, and the install has no burble audio for it.
- Each grain set is `media\audio\enginesynth\G_<set>.zip` with `G_<set>.xml` beside it. The zip holds about 12 Acc
  and 12 Dec loops at fixed RPMs (`Acc_01_Acc_812_ADPCM.wav` ...), an Idle loop, an Acc and a Dec sweep
  (`..._Acc_Sweep_GS.dat_ADPCM.wav`) with grain markers (`..._GS.dat`, one sample position per line), and an Acc and
  a Dec `.txt`.
- The `.txt` lines: `ThrottleLevel,Acc`, `Granular,<markers>,<sweep>`, `Loop,<rpm>,<wav>,<cycles>`. The loop RPM is
  rounded; the fourth field is the loop's exact number of engine cycles.
- The WAVs are MS ADPCM (format 2), mono, 48 kHz.
- Loops are cut on engine-cycle starts, in phase with the sweep. A few aren't (on the GTD: the engine's 703 rpm idle,
  and the intake's 1340 and 1934 Acc loops).
- `G_<set>.xml` holds the settings, `<Channel ...>`: MasterVolume, ControlParameter (EngineRPM in 1,045 of 1,094
  sets), LoopRPMRate and GranularRPMRate (medians 797 and 1121), MaxXFadeRPMRange, RPMBufferZone, RPMSmoothing,
  GranuleXFade, ControlValueMin, ControlValueFactor, MinRPM, MaxRPM, LimiterBlendDuration, and GranularHoldPercent,
  GranularHoldWalkHalfLength, GranularHoldExitThreshold. Then the curves: VolumeCurve by input (Throttle,
  NormEngineRPM, NormTransmissionRPM, NormInductionPressure), GearShiftCompleteVolumeCurve, GranularBalanceMinCurve
  and GranularBalanceMaxCurve over RPM. And GearCrack: MinRPM, Volume, OnGearDownToo, attack, hold, decay, sustain and
  release.
- The car's other sounds are in FMOD 2.x banks (0x92), which FH2's runtime can't load. The one-shots this uses
  (`media\audio\fmodbanks\GearCrack_Race`, `Limiter_Modern` and the like, `.assets.bank`) hold plain FSB5 Vorbis.
- **FH6's mix is in `media\audio\fmodbanks\GS_ModularCar.bank`**, the event every modular car plays: a plain FMOD
  Studio 2.x event bank (a RIFF `FEV`), not encrypted. It holds the mixer around the synth's instruments (`PG Engine
  Synth Instrument "Engine"`, `"Exhaust"`, `"Intake"`, `"Turbo"`, `"DSC"`, `"CSC"`, `"Transmission"`, the two cabin
  ones) and the programmer sounds (`Backfire`, `Limiter`, `GearCrack`, `ThrottleBody`, the blow-off and gear lever
  banks): each track's volume and what moves it. The player's car and other drivers' cars have events of their own.
  For the player's car, in dB:
  - the turbo set: -18, -15, -12 by turbo level 1 to 3, and -42 with the throttle closed to 0 open;
  - a positive-displacement supercharger: -1, then -3 to 0 by level, then -6 (other cameras, bonnet), -12 (cockpit,
    chase); a centrifugal one: -3 to 0 by level, -6 (-12 in the cockpit), and 0 to -15 as boost goes from 0.7 to 1;
  - blow-off valves: -12, then -9, -9, 0, +3 by level; the turbo's -10 in the cockpit;
  - the gearbox's whine: -14, -14, -10, -3 by gearbox level; +2, +6 (bonnet), +8 (cockpit), +2 (chase) by camera;
  - the exhaust set: +3 on full engine braking, +6 at idle (gone by a tenth of NormEngineRPM), and a compressor
    (-15.5 dB, 4:1, 0.1 ms, 10 ms) keyed by the limiter's sounds and by backfires;
  - the engine's side (engine, intake, turbo, superchargers): -2 with the throttle closed to +1 open;
  - the whole car: +3 up to 1,500 rpm, 0 at 8,000;
  - the limiter's sounds are not heard on the player's car (their track is at -80 dB and only feeds that compressor);
    other drivers' cars play them;
  - the gear lever and the cabin sets play at `View` 2 only (the cockpit).
  For a car that isn't the player's (events `04506297`, engine `9cbab2ad`, exhaust `13a529b4`), in dB:
  - the engine, intake and exhaust sets at 0: no throttle or camera curve, no lift at idle or on engine braking,
    no cam lope, no compressor;
  - the turbo set: -3, -1, +1, +3 by level 0 to 3, -42 with the throttle closed to 0 open, and 0 to -15 as boost
    goes from 0.7 to 1; its blow-off -12, then -3, -1, +1, +3 by level;
  - a positive-displacement supercharger: -1, -3 to 0 by level, -12; a centrifugal one: -3 to 0 by level, -6 (its
    blow-off the same, on -12);
  - the gearbox's whine: -6, whatever the gearbox;
  - backfires: +7, then -1 to +2 by exhaust level; the overrun's pops as on the player's car;
  - an upshift: the gear crack alone, -27 at its loudest (-42 at 3,000 rpm, -27 from 5,000), no backfire with it;
  - the gear lever's outside sound, at -9; the limiter's recordings are heard;
  - around all of it a master bus that places the car: quieter by how fast it passes (-14 to -10), by distance
    (+3 at 10 m, -2 from 15 m), and an equaliser by distance and direction.
  The layout of the bank, as far as it was worked out, and the whole table are in SynthWrapper's `docs/CHANGES.md`
  (0.9.0 in detail).
- FH6 has no burble or anti-lag banks and no table for them: a car's `Burbles` property is unused, and its `AntiLag`
  value names a Backfire profile. (FH5 has `Burble_*` and `AntiLag_*` banks.)
- After the car event comes FH6's master mixer (`media\audio\fmodbanks\MasterBank.bank`). The car bank names the
  group `ff20c7a3` for the player's car (-1 dB) and `7ce1a368` for other cars (an equaliser: 80 Hz +2, 374 -4,
  620 +9, 2 kHz +4, 5 kHz +5). The player's car goes on through `2b6c2f13`, `6fbff1ab` (distortion 0.25),
  `32d81cc1` (a Turn10Saturator; an equaliser with a 12 dB high-pass at 20 Hz, 120 Hz -0.5, a high shelf at 8 kHz
  +1), `4ba25127` (a Turn10Saturator; 120 Hz -1, 8 kHz +1; a compressor at -21 dB, 2.3:1, 46 and 90 ms) and
  `cb988ff4`, the master group (its volume is the game's master volume; an equaliser with a 48 dB high-pass at
  20 Hz), to the master bus `ac1fce6b`. In a multiband equaliser's band, types 1 to 3 are low-passes of 12, 24 and
  48 dB, 4 to 6 high-passes, 7 and 8 shelves, 9 a peak.
- What that does to the low end, measured: in a recording of FH6 (an Integra idling at 795 rpm, 2026-12-06) the
  firing rate, 26.5 Hz, is 30 dB under what the loop FH6 plays there holds (-30, -34 and -27 over three
  stretches), 53 Hz 3 dB under and 80 Hz 1 dB. The filters as written (20 Hz) would take 12 dB at 53 Hz and 6 at
  80, so the recording is what is followed, not the written corner. Of the rest (saturators, compressor, the small
  equaliser steps) nothing is taken over.
- Why the rest is left (looked at on 2026-12-07). With the workings read from FH2's exe (8.1), FH6's chain on the
  player's car is: distortion at 0.25 (quiet sound 4.4 dB up, full-scale peaks as they are), two saturators
  (`[1, 0.505, -1]`, taken as 1 dB in, a soft clip from 0.505, 1 dB out: nothing under 0.45 of full scale, a peak
  of 0.72 down to about 0.5 after both) and the compressor on the bus all gameplay sound shares. That is a
  squeeze of loud against quiet, and FH2 has its own, harder one on the cars' bus (8.1): both would be one too
  many. The saturators' third number is a guess (FH2's has two parameters), and how loud the car reaches that bus
  in FH6 isn't known. The equaliser steps are small (120 Hz -1.5 dB, 8 kHz +2 in all) and the same band list has a
  12 dB low-pass at 22 kHz with Q 0.1, which by the usual formula would take 2 dB at 8 kHz back: not certain
  enough to copy.
- Measured from the FH6 recording, not explained: at idle FH6's sound is about 5 dB stronger from 500 Hz up than
  SynthWrapper's render of the same idle, set against 100 to 250 Hz (three idle stretches, within 1 dB of each
  other above 800 Hz). It is the car: the recording's left and right are fully coherent in every band. At idle
  level the distortion and saturators change nothing in the spectrum (tried at inputs from -12 to +12 dB), and
  the equaliser steps account for 1 to 3 dB. What is left (about 3.7 dB) fits the engine-bay recording playing
  some 8 dB louder against the exhaust than the event's levels as read give it (it sits 30 dB under the exhaust
  at idle); the event has no curve on the Engine instrument's track, and the +6 dB at idle is on the Exhaust
  instrument's alone. Open. The recording only reaches 1,425 rpm, so it can't show how FH6's level runs with revs
  either: a recording of FH6 holding a few steady speeds and one full-throttle pull would show both.
- A second recording (2026-12-08: the Integra standing, revs held at about 2,100, 3,900, 5,900 and 7,700, the
  limiter, back down; revs from the firing frequency, checked against the rev counter on every video frame) set
  against SynthWrapper's render of the same revs. Off the throttle (the falls) the level against idle follows FH6
  within 1.6 dB from 1,300 to 7,600 rpm; just above idle (800 to 1,300) FH6 is 2 to 3 dB further down, which a
  steeper fade of the idle's +6 dB would give (the shape's formula is a guess, 8.6). On the throttle it can't be
  judged: the throttle held isn't known and moves the level as much as the differences. The brightness is there
  at every speed (2 to 4 dB from 500 Hz up), and most of it is two equalisers SynthWrapper doesn't copy: the
  exhaust group's in the player's car event (`061717bd`: 1 kHz +0.5 dB, Q 0.6; high shelf 4.5 kHz +1.5 dB; its
  low-passes at about 22 kHz unless the exhaust is occluded or under water) and the master bank's steps above.
  Both on the render: the gap over eight stretches goes from +2.4 to +1.4 dB (500 Hz to 4 kHz) and from +2.8 to
  +0.5 dB (5 kHz up). Both are in SynthWrapper's twenty-sixth build (`Fh6Eq=1`, 2026-12-08), the master's Q 0.1
  low-pass left out as the recordings fit better without it; FH6's backfires, pops and bang, which share the
  exhaust's equaliser in FH6, go without it there (they are the engine voice's). Details: SynthWrapper's CHANGES.md.
- A third recording (2026-12-08 19:47: full throttle from idle through 1st to 5th, shifts at about 8,010 rpm) against
  the twenty-sixth build on the same revs and gears. Full throttle against idle: FH6 +9.5 dB, SynthWrapper +10.0.
  But FH6's level is flat with revs at full throttle (+8.8 to +9.5 from 5,000 to 8,000 rpm) and SynthWrapper's isn't
  (3 to 5 dB under at 5,000 to 6,000, 1 to 2 over from 6,400), and it wavers twice as much at a steady full throttle
  (0.2 s levels 0.6 to 0.8 dB against 0.3 to 0.4). FH6 dips 4 to 6 dB for about 0.3 s at each upshift. FH2's own
  compressor on the cars' bus (8.1) is left out of these renders, so how much remains in game needs a recording of
  FH2. Here FH6 is 6 to 8 dB brighter from 500 Hz up (its idle 3 dB brighter than in the second clip, same car and
  build: something in FH6 differed between the clips, not settled).
- The same run recorded in FH2 (2026-12-08 20:24, twenty-sixth build): the level is flat with revs, as in FH6 (+7.2
  to +8.2 dB over idle; FH6 +9.1 to +9.5), and as steady (0.27 dB around the trend against 0.33): FH2's compressor
  takes out the swing the renders have. The rise from idle is about 1.5 dB short (7.7 against 9.2): the same
  compressor (-27 dB, 4:1), harder than FH6's, squeezes it. Fitted to the recording, idle reaches it under its
  threshold and full throttle over it, so a brighter tone wouldn't widen the rise but a quieter feed does: from the
  thirty-second build the engine's sound goes into FH2's mixer 2.5 dB lower (`RiseFromIdle`), which in the model
  gives a rise of 9.0 to 9.7, idle 2.5 dB quieter and full throttle half a dB; heard in game 2026-12-11: "Rise
  from idle sounds better"; upshifts dip 2.6 to 2.9 dB for
  about 0.2 s against FH6's 5.3 to 5.7 for 0.5 s (the throttle was held through the shift; from the thirty-first
  build FH2's 150 ms lift reaches the sound, `ShiftLift`, which adds about 5.7 dB offline: FH6's depth, about
  0.1 s later; heard in game 2026-12-10: "Upshifts sound much better now"); the tone is 4 to 6 dB duller than that FH6 clip from 500 Hz up
  (1 to 3 against the second clip). Both cars were stock and the same tune: FH2's level record (intake 0, camshaft
  1, exhaust 1) is FH6's own stock Integra's (a stock part above level 0 is common in both games), and a render at
  those levels matches the stock render within 0.1 dB, so the tone gap is real. Details: SynthWrapper's CHANGES.md.
- What that gap is: not road or wind (FH6's extra stays the same from 53 to 134 mph and at any revs), and a balance,
  not a lack of treble. In absolute terms the two FH6 clips have the same treble at idle (within 1 dB from 500 Hz
  up), but the third has 2 to 5 dB less from 80 to 200 Hz. FH2 against FH6 is about 3.5 dB lower from 500 Hz to 8 kHz
  with the bass about level, at idle and at full throttle alike. So against the rest, FH2's sound below about 300 Hz
  is about 5 dB stronger than in the third clip and 2.5 dB stronger than in the second. FH6's bass moving between its
  clips may be the camera: View 3 turns the exhaust and engine groups down 9 dB, not the intake. (Not that: all
  three clips used the same chase camera.) Most of FH2's extra bass was SynthWrapper's own low cut lifting 63 to
  125 Hz on top of FH2's mixer, which already cuts as FH6's does (8.6, "The low end"): with it off the bass over the
  rest is 0.5 dB too much against the second FH6 clip, 2.0 against the third.

### 8.3 Getting FH6's audio out

- The grain zips use compression method 22: they're encrypted. They must be decrypted with a tool of your own
  choosing; this project doesn't ship one. Ordinary zip tools and Python's `zipfile` can't read them.
- The grain set XMLs, `<car>-Engine.xml` and `ModularCarConfig.xml` are plain text.
- The `.assets.bank` one-shot banks hold plain FSB5 Vorbis, which a general FSB decoder (vgmstream, for one) turns
  into WAVs.

### 8.4 Converting the grains (`fh6_grains_to_fh2.py`)

```
python -I fh6_grains_to_fh2.py <out EngineSynth folder> <car> [--redline=7500]
       Engine=<set folder>[+<set folder>] [Exhaust=<set folder>] [Intake=<set folder>]
```

Each set folder is a decrypted grain set with its `<set>.xml` beside it. The converter:

- decodes the ADPCM WAVs to raw little-endian float32, mono, 48 kHz, no header, at 16-bit scale (+-32768, not +-1.0);
- gives each loop its exact RPM, rpm = cycles x 5,760,000 / samples (from FH6's cycle count), so it holds a whole
  number of engine cycles;
- turns a loop that isn't in phase with the sweep round to the sweep's cycle start (the grain within 150 rpm). Loops
  are whole cycles, so this keeps them seamless. FH2-style players read every loop from one shared engine-cycle phase,
  and loops out of step interfere when crossfaded;
- rewrites the `.txt` files with the settings and the new paths, and copies the markers;
- with `Engine=<eng>+<exh>`, mixes two sets recorded together (same lengths, loops and markers) sample for sample into
  one channel. The Engine and Exhaust sets are two microphones on the same takes. Played by two synths they drift
  apart in time and comb-filter into a wobble. Each set's MasterVolume and its NormEngineRPM curve (RPM over the
  redline) are baked into the mix.

Paths in the output are relative to the `EngineSynth` folder.

### 8.5 The `.synth` manifest (`make_manifest.py`)

```
python -I make_manifest.py [--redline=7500] [--car-xml=<FH6 modularcars xml>] [--crack=<glob>] [--limiter=<glob>]
       [--backfire=<glob>] [--throttlebody=<glob>]
       <EngineSynth folder> <grains folder> <car> <channel>=<set folder>:<FH6 xml name>[:baked][:levels=0-3][:when=<Channel>/<lo>-<hi>] ...
```

It writes `<car>.synth`, plain text beside the audio:

```
car <name>
redline <rpm>                        NormEngineRPM curves take rpm / redline
rpmscalar <x>                        FH6's RPMScalar (the synth plays game rpm x this); from --car-xml
crack | limiter | backfire | throttlebody <audio>       one-shots, a line each
channel <Engine|Exhaust|Intake|Super>                   Super plays in the Intake group
levels <lo> <hi>                     the upgrade levels this set plays at (FH2 Level 0-3 = FH6 Stock, Street, Sport, Race)
when <channel> <lo> <hi>             and only while another of the car's groups is at these levels
set <folder>
s <setting> <number>                 every number of FH6's <Channel>
curve <Throttle|NormEngineRPM|...> <n> <key value> x n
balmin | balmax <n> <key value> x n  GranularBalanceMinCurve, GranularBalanceMaxCurve
gearcrack <MinRPM> <Volume> <OnGearDownToo> <Attack ms> <AttackAmp> <Hold ms> <Decay ms> <SustainAmp> <Release ms>
emitter <acc|dec>
sweep <audio> <markers>
loop <rpm> <cycles> <audio>
```

- Write numbers at full precision. A MinRPM rounded to a few digits made the engine-cycle clock drift.
- Emitters whose audio is all silence are left out (FH6's intake has no off-throttle sound). So are emitters with
  fewer than 2 loops: the synth needs a pair to crossfade (FH6's supercharger Dec emitter is a sweep only).
- A NormEngineRPM curve already baked into a merged set is left out.
- One-shot WAVs (`--crack=` and the rest) are converted to float32 at 16-bit scale into
  `<EngineSynth>\OneShots\<bank name>\`.
- Use `levels` and `when` for sets that depend on parts. On the GTD, the Engine group plays the merged engine and
  exhaust set, unless the race exhaust is fitted: then it plays the engine alone plus the race exhaust set.

### 8.6 SynthWrapper

SynthWrapper is a platform mod (a DLL). For each car with a converted sound it puts a synth of its own (its own FMOD
DSP, SDK version 105) at the input end of the car's engine groups' channel groups. There it replaces the stock loops
and keeps the event's distance lowpass, reverb sends, fader and panning. It runs about 0.1 ms per 512-sample block.

- **Which cars:** groups whose audio name has a sound, from the platform's `platform-engine-synths.txt` (pack cars) or
  the ini's `[Cars]` (`<audio name> = <manifest>`, which wins). Traffic groups are skipped. Every non-traffic car with
  that name plays it, Drivatars included.
- **Channels:** the Engine group plays the Engine sets, and also a separately recorded Exhaust set as a second voice,
  the gearbox's whine (a Transmission set, driven by the gearbox's output shaft) and an electric car's two cabin sets
  (cockpit only, one a side). The Intake group plays the Intake set, the supercharger's (positive-displacement or
  centrifugal), the turbo's (driven by the game's turbo speed, or a spool model) and the blow-off valve (FH6's
  small, medium and large sounds, by the boost that had built up). The Exhaust group is always muted (a DSP with no
  data, wet and dry 0): FH2's Exhaust event doesn't pass the synth's sound through. The turbo, gearbox, cabin,
  blow-off, gear lever and reverse tone parts are in every pack the importer builds from 2026-12-05
  (`make_manifest.py --for=0.8.0`; before that only with `--synth 0.8.0`). `--synth 0.7.4` builds the sound
  without them, for a SynthWrapper older than 0.8.0, and a car whose files for those parts aren't decrypted yet
  is built without them too (the log says so).
- **FH6's mix (0.9.0, not released; 0.8.2 is the release):** every part is played at the level FH6's car event
  gives it (8.2), every audio block: `Fh6Mix=1`, and a row on the Mods page. Before, each part played as its set
  has it and the mix was left to the sliders, which still work on top. The curves' bends, FH6's NormEngineRPM as
  revs above idle, and which view the chase cameras are, are taken as read (SynthWrapper's `docs/CHANGES.md`).
- **The camera:** the group's View (+0x70) is 0 to 3, and 2 is the cockpit: FH2's own car events send their inside
  sounds at View 2, their View parameter runs 0 to 2, and the group's update sets view 3 as 0. Up to 0.8.2
  SynthWrapper took 1 (the bonnet and bumper cameras), so the cabin sets and the gear lever's inside sound played
  there; 0.9.0 has `CockpitView=2`. Not yet seen in a drive: its log says the view each time the camera changes.
- **Upgrade levels:** each group plays the set for its part level (group +0x34, FH2 `List_Upgrade*.Level` 0-3) and
  its car's other groups' levels. Which parts those are was read from the game (2026-12-06): the record the groups
  take their levels from is filled at game+0xF77FB0 from the car's own table of part levels (car + 0x4B28 + 4 x
  (part - 12), the part numbers being `UpgradeTypes.PartEnum`). The Engine group's level is the **camshaft's** (part
  12; a rotary's porting has the same number), the Exhaust group's the exhaust's (18), the Intake group's the
  intake's (19), the supercharger's the higher of parts 27 and 28, the turbo's the highest of 24 to 26. The gearbox
  (part 31) is in the car's table at car + 0x4B74 but not in that record. From 0.9.0's nineteenth build
  SynthWrapper reads it there itself, with a hook where the record has just been filled (game+0xF782E0: r13 the
  car, rbp the record), and finds it again when a group is given its levels: by the car's audio object's copy of
  the record (kept at +0x1F0) or by what the record says (the sound name and its ten numbers). The gearbox whine's
  set, its level in FH6's mix and the upshift bang then go by the gearbox fitted (levels 3 and 4 both race) and not
  by the camshaft's level (`TransmissionLevel=-1`, the default; -2 is the earlier way). Byte-checked against the
  exe. In game (2026-12-06, three pack cars): found every time, always by what the record says; that the number is
  the gearbox fitted is still to confirm.
  **From a group to its car** (read from the game 2026-12-06, used from the twenty-second build): what a car keeps
  at +0x4DE0 is not the audio object its sound groups belong to but a go-between that queues every call for the
  audio thread (vtable game+0x2E732F8); the audio object itself (vtable game+0x2E73278) is at the go-between's
  +0x18. It copies the level record to itself at +0x1F0, makes its three groups when its bank is in
  (game+0x141012670), keeps them at +0x50, +0x60 and +0x70 and hands each that copy: a group never gets the record
  that was filled. Each car drives its audio every frame in game+0xF7CC00(car, dt). SynthWrapper hooks that
  (game+0xF7CC30, rcx the car), keeps the cars it sees, and when an Engine group's synth is made takes the car
  whose audio object keeps that group and reads the gearbox from it then. That needs no hook to be in when the
  record is filled, which the first car after a slow start missed. Proven offline (byte checks, the platform's
  hook rules on the exe, the wrapper's code on made-up cars), and seen in game on 2026-12-06: eleven pack cars
  over five sessions, 117 Engine synths made, 115 answered from the car and 2 by the audio object's copy of the
  record (the older way, now that it compares against the real audio object), none missed.
  **A guarded read that isn't:** with llvm-mingw's clang, `__try` and `__except` around a plain read of memory
  guards nothing (the compiler takes the read for one that can't fail and leaves the handler out; a test built the
  same way dies on an unreadable address). SynthWrapper's `read()` is like that and has only ever read memory that
  was there; where memory may be gone it now uses `ReadProcessMemory` on the game itself, which fails cleanly.
- **The cam lope** (SynthWrapper 0.9.0, `CamLope`, a Mods page row): FH6's event has a tremolo on the Exhaust set
  that only works with a race camshaft and under 1,500 rpm: the exhaust drops to 0.7 of itself for a moment about
  twice a second at idle (30% wet, no depth from 1,500; the bank's rate curve is 1.93 Hz up to 1,200 rpm rising to
  4 at 1,500, played at 2.195 / 1.9333 times that, the rate FH6 was recorded at, below). Played on
  the voice that plays an Exhaust set when the Engine group's level is 3; a car whose exhaust is recorded into its
  Engine set has none, as in FH6 (it plays no Exhaust set there). The cycle's exact shape is a reading of FMOD's
  tremolo settings, whose formulas aren't published.
  - FH6's tremolo goes by the revs alone, so on a slow rise from idle on a light throttle it carries on to 1,500
    rpm, quickening. Heard from offline renders (2026-12-06) that was a wobble, only with the lope and only in the
    slow rise. So `CamLope=1` (the default) plays the lope off the throttle only: all of it up to throttle 0.03,
    none from 0.10. That is SynthWrapper's own rule, not FH6's; `CamLope=2` plays FH6's.
  - Measured from a recording of FH6 itself (2026-12-06, an Integra Type R with a race camshaft, the tester's): the
    lope beats 2.19 to 2.20 times a second at idle and down every fall from about 1,130 rpm, not 1.93 (most likely
    the random modulator on the tremolo's rate, which rolls once when the event starts; the recording's roll is
    used for every start). The dip is as modelled: 2.7 to 3.9 dB down in the whole sound in FH6, 2.9 in the render
    of the same car, and as wide (more than 1 dB down for 17 to 19% of the cycle, 17% rendered). The recording has
    no slow rise on a light throttle, so the throttle rule above stays SynthWrapper's own.
  - Proven offline (the slow rise has no dip and is the render without the lope sample for sample; a stock camshaft
    renders bit for bit as before) and judged good by ear from offline renders at the recorded rate
    (2026-12-06). Not heard in game yet.
- **Inputs:** RPM and throttle, eased per block (`RpmSmoothingMs` 150, `ThrottleSmoothingMs` 60). The game's RPM
  shuffles about 24 cents rms at about 2.4 Hz (drivetrain oscillation). Stock events hide that with their parameters'
  seek speed; played straight it's an audible wobble. The shuffle is the driveline's: a captured drive has 24 to
  25 cents of it in gear and none coasting with the clutch in. So with the clutch in or in neutral the revs are
  followed in 30 ms instead (`FreeRevs=1`, `FreeRevMs`, from 0.9.0's sixteenth build): a blip at a standstill
  turned 250 to 480 rpm short of the rev counter and 140 to 260 ms late, now 80 to 96 rpm and about 45 ms; the
  dips of the captured drive's rev-matched downshifts were up to 600 rpm short, now up to 240. In gear the
  easing stays, but only while the note is within a semitone of the rev counter: beyond `RevCatchUpCents` (100)
  it quickens by the fourth power of how far, no quicker than 30 ms (`RevCatchUp=1`, from 0.9.0's seventeenth
  build; SynthWrapper's own rule, not FH6's or FH3's). The shuffle is mostly inside a semitone and big moves
  (wheelspin, a hard lift, the revs dropping after a gear change) aren't, so size tells them apart: over the
  captured drive's 53.5 s in gear the note is over a semitone off for 2.7 s instead of 5.4 and over two for 0.2 s
  instead of 1.8, for a little more of the shuffle in the steady pulls (12.7 and 10.7 cents left in 5th and 4th
  instead of 11.2 and 10.0, of the game's 24 and 25). With the clutch in it does nothing, and the limiter's
  bounce and the part-throttle level are as they were.
- **The synth, per channel (one mono voice):**
  - RPM x RPMScalar x ControlValueFactor, no higher than MaxRPM. Under MinRPM (the bottom of the set's sweeps) the
    set follows the revs down by its loops, the lowest one slowed (`IdleRevs=1`, from 0.9.0's thirteenth build),
    as FH6 does: the recording above has the stock Integra's exhaust set (MinRPM 1,011, idle loop recorded at
    about 1,000 rpm) playing at the 791 to 808 rpm the car idles at, and the render of the same car then matches
    the recording's idle harmonic for harmonic (within 2 dB from the 2nd to the 14th, bar the 8th). FH3's synth
    reads MinRPM only for the fade of the granular share. Until then every set was held at its MinRPM, so a car
    idling under one played it too high (that exhaust four semitones) and a loop recorded under MinRPM never
    played alone (the Silvia's engine: MinRPM 1,300, idle loop 1,055, the revs stopped falling at 1,300).
    `IdleRevs=0` gives that back. SynthWrapper's own guard: no lower than a quarter of MinRPM;
  - one engine-cycle clock (RPM / 120 cycles a second) shared by every source, so loops and grains stay in phase;
  - loops: the two around the RPM, read at (cycle + phase) x cycle length with Catmull-Rom interpolation, crossfaded
    with gain g = 1 / sqrt((1 - t)^2 + t^2 + 2 rho t (1 - t)) for partly alike recordings (`LoopRho` 0.3);
  - granular: whole-cycle grains from the sweep's markers (grain RPM = 5,760,000 / marker gap), overlapped by
    GranuleXFade;
  - the loop/granular balance from the RPM rate between LoopRPMRate and GranularRPMRate, eased (`BalanceMs` 250,
    `RateMs` 100) and limited by the balance curves (on the GTD, granular only above about 1,220-1,455 rpm).
    Because every source is read from the one cycle clock, two of a set's own sources playing together (two
    neighbouring loops, the loops and the granular) are mostly in step, and an equal-power mix of them, FH3's
    way, comes out too loud: at steady revs over the test packs' 85 sets the loops and the granular at half
    share play 1.5 dB (engine and intake sets) to 2.3 dB (exhaust sets) over their powers added, and exhaust
    loops between their recorded revs about 1 dB over the granular there, though as recorded a loop and the
    sweep at its revs are the same level (1,429 loops: median 0.15 dB apart). On the road the share crosses
    half about 80 times a minute (the driveline's shuffle counts as a rate), so the level stepped each time.
    From 0.9.0's eighteenth build (`CrossfadeLevel=1`, SynthWrapper's own, not FH6's) each emitter's sum is
    brought to the level of its sources apart, engine cycle by engine cycle, within 6 dB either way, standing
    off on the rev limiter: both measures come out at 0.0 dB, the captured drive is 0.4 to 1.1 dB quieter and
    its steady pulls flutter less (exhaust sets in 5th: 0.38 to 0.56 dB, now 0.25 to 0.35). A second rule,
    `RateTrend=1`, takes the rate from the revs' trend in gear (each block's change eased with its sign over
    `RpmSmoothingMs`) so the shuffle doesn't flick the share; it is off by default, because with the level
    held the renders show little for it and the granular comes in later (about 50 ms on the captured drive,
    0.12 s after a foot-down from steady revs);
  - Acc and Dec both run, blended equal-power by throttle (`AccDecMs` 80, over throttle 0.05-0.35). The two are
    recordings of the same engine, partly alike, and drift in and out of step from one engine cycle to the next, so
    their plain sum sags and swells on a steady light throttle (over 49 engine and exhaust sets: 1 to 5.6 dB of
    swing within four seconds, 12 at worst; some sets low throughout). From 0.9.0's fourteenth build
    (`ChangeoverLevel=1`, SynthWrapper's own, not FH6's) each voice measures the engine cycle it is about to play
    and brings the sum to the level of the two parts' powers added, within 6 dB either way. It stands off on
    the rev limiter, where each fuel cut swaps the two inside one cycle (the first build with it made the bounce
    2 dB shallower on two cars; from the fifteenth the limiter is bit for bit as before). Rendered on a
    part-throttle drive of five cars, a set on its own: the swing while the revs are held falls from a median of
    3.7 dB to 1.7 on the exhaust sets and from 3.6 to 2.9 on the engine sets; engine and exhaust mixed 3.7 to 3.2
    (the two sets also beat against each other). What is left is in the loops themselves (0.2 to 3 dB) and in the
    equal-power crossfade of a set's two neighbouring loops (0.8 to 6.8 dB), FH3's own way, which
    `CrossfadeLevel` (above, the eighteenth build) now holds as well (the same part-throttle holds: the
    Integra's swing at 1,500 rpm 2.9 dB, now 1.5; three other holds within 0.7 dB of what they were);
  - gains: MasterVolume x the Throttle, NormEngineRPM, NormTransmissionRPM and NormInductionPressure curves (those the
    set has) x `Gain`.
- **Shifts and the limiter:** read from the group's gear, clutch and torque. An upshift shows as throttle 0 and clutch
  1 for about 0.1 s. The limiter's fuel cut shows as throttle exactly 0.5, positive torque 0 and negative torque -1,
  for about 47 ms every 138 ms, the revs falling about 320 rpm (at 7,500) in each cut. The pitch follows the RPM drop fast just after a shift (`ShiftRpmMs` 30 for
  `ShiftWindowMs` 300). FH6's gear crack plays on upshifts above its MinRPM (4,000 on the GTD), with its envelope.
- **The rev limiter:** up to 0.8 the throttle was held through each fuel cut and FH6's recordings of limiter bounces
  played over the steady engine. FH6 doesn't play those on the player's car (8.2), and its sets have no limiter loop
  for the synth. FH3's synth, which is the same kind and can be read (below), only has a limiter sound of its own
  when a set ships one. So from 0.9.0 the limiter is the engine's own sound (`LimiterMode` 0): each cut reaches the
  synth as the throttle shut, and throttle, revs and the acc/dec blend follow the bounce quickly (12, 30 and 15 ms),
  so the on-throttle and off-throttle sound alternate about seven times a second and the pitch dips with the revs.
  The recordings only key FH6's compressor on the exhaust, with the backfires (alone a roughness of about half a
  dB). The Rev limiter slider is how far a cut shuts the throttle. `LimiterMode` 1 is 0.8's way, 2 a held engine
  with the compressor only, 3 the recordings and the compressor. Proven offline, and judged right by ear from offline renders (2026-12-05);
  not heard in game yet.
- **What FH3's synth shows** (its Xbox build's exe isn't protected; FH3 has the same per-set settings as FH6, in a
  txt per emitter inside `media\audio\enginesynth`). A pointer to how FH6 works, not proof:
  - an emitter's `ThrottleLevel` is Acc, Mid, Dec, Lim or Idle. With a `Lim` emitter in the set (a recorded limiter
    loop; one FH3 engine has one, none of FH6's 1,110 sets does) the limiter flag fades it in over
    `LimiterBlendDuration` and the others out. Without one the flag does nothing;
  - the acc/dec changeover is by the throttle around 0.15: the Dec emitters fade out from 0.03 to 0.10, the Acc ones
    in from 0.20 to 0.27 (straight gains, nothing eased), and only a Mid emitter plays between. No FH3 set has a Mid
    emitter, nor any FH6 set in the test packs, so by this code the synth is silent between throttle 0.10 and 0.20;
    a pedal that jumps swaps the two sounds within an audio block or two, with no gap. Where the game takes the
    throttle it hands the synth from wasn't found, so whether either game really falls silent at a light pedal
    isn't known. SynthWrapper's is one crossfade from 0.05 to 0.35, eased. Both were rendered offline over a
    drive of pedal work and SynthWrapper's was judged the better by ear (2026-12-05), so it stays; FH3's is still
    there as `ThrottleChangeover=1` in the ini (0.9.0, off by default);
  - the granular part plays one grain (recorded engine cycle) per cycle, the one whose revs in whole rpm are
    nearest. When that is the grain just played it isn't repeated: the synth "holds", stepping one grain at a time
    forwards or backwards through the recording, turning round when it gets more than the walk half length from the
    wanted grain and leaving the hold when the wanted grain is more than the exit threshold away. Nothing is random.
    FH3 reads `GranularHoldWalkHalfLength` and `GranularHoldExitThreshold` and then uses 3 and 6 whatever they say;
    FH6's sets vary them (2 and 4 mostly, 20 and 40 on the Ami). `GranularHoldPercent` isn't used;
  - a new grain fades in linearly over the first `GranuleXFade` of the cycle from the grain recorded after the last
    one, so a cycle that follows the one before in the recording plays exactly as recorded;
  - the loop/granular share follows how fast the revs change, eased once by `RPMSmoothing` (a time constant of
    1/RPMSmoothing s) between `LoopRPMRate` and `GranularRPMRate`; the two are mixed at equal power, as are two
    neighbouring loops; an on-throttle emitter's granular part fades out over the last `RPMBufferZone` rpm below its
    sweep's fastest grain.
  SynthWrapper has these as `GrainRules=1` (0.9.0, the default; a Mods page row), with the set's own hold numbers.
  Its earlier rules (a random step each cycle, an equal-power fade between grains, the share eased twice, a straight
  loop/granular mix) are `GrainRules=0`. Offline, a recording played back at its own revs comes back almost exactly
  with the new rules and not with the earlier ones, and the new ones were judged the better by ear from offline
  renders of five cars (2026-12-05); not heard in game yet.
  - gear changes (read again and sure of now): the gear crack's envelope (`GearCrackAHDSR`; FH6's `<GearCrack>`
    attack, hold, decay, sustain and release) isn't the crack's own shape. The crack sample plays whole, on an
    upshift from a gear that isn't neutral at or above `MinRPMForGearSample`, and while it plays every emitter of
    the set is multiplied by the envelope, which starts at 1, goes to the attack and then the sustain amplitude and
    is back at 1 at the crack's end. So it is the engine's dip or cut under the crack (an M4 CS exhaust set: down to
    0.13 for about 0.45 s). `GearShiftCompleteVolume` is armed by an upshift only and its clock starts when the
    throttle is back on. FH3 also multiplies its granular path by `ThrottleVolume` twice, which looks like a slip
    and isn't copied.
  SynthWrapper has the gear changes as `GearRules=1` (0.9.0, the default; a Mods page row, "Engine dips on gear
  change"). Off, the envelope shapes the crack itself and the lift in volume runs after any gear change, as
  before. Most FH6 sets' envelope is all ones, so most cars sound the same either way; of the test packs the M4 CS
  (exhaust and intake down 17 dB for each upshift), the M5 CS (engine set down 3 to 4 dB), the Silvia and the Ami (no
  lift after a downshift) differ. A car with no gear crack samples has no dip. Proven offline, and judged the
  closer to FH6 by ear from offline renders of three cars (2026-12-06); not heard in game yet.
- **One-shots:** a backfire on a throttle lift above `BackfireMinRpm` (4,000), clutch out, not on the limiter, with up
  to two follow-up pops (`BackfireFollowUpChance` 0.6). The throttle body sound on a quick throttle stab, not after a
  shift. The supercharger whine follows RPM and boost (group +0x64, 0 to 1) and is silent off throttle. The gear
  lever's sound on a gear change (0.9.0: in the cockpit only, as in FH6) and an electric car's reverse tone.
- **A car that isn't the player's (0.9.0's twenty-third build, with FH6's mix only; `OtherCarsMix`, on):** the game
  marks it itself. Where a car's sound record is filled (game+0xF7CF90) the car is looked up among the players'
  cameras; record +0x16B is 1 if it was found, and each group's update copies that to group +0x74 and sends it to
  its event as `Focus` (8.7). SynthWrapper reads it with the group's other fields (three byte checks; no hook) and
  gives a car with Focus 0 the levels FH6's events for other drivers' cars have (8.2): the turbo 15 dB up (17 at
  street level) and fading at full boost, its blow-off up to 10 up below race level, backfires 7 up, the gearbox whine at -6 whatever
  the gearbox (6 up on a street one, 5 down on a race one), the upshift's gear crack 18 down with no bang, the
  exhaust 9 down at idle and 2 to 3 on the overrun (no lift there), the engine 6 up off the throttle, no cam lope,
  no compressor, the gear lever's outside sound. The change of hands is eased over a fifth of a second. FH6's
  master bus for such a car (distance, passing speed, direction) is not copied: FH2's own event places the car.
  The limiter's recordings stay unheard on every car. Proven offline (the unit checks; six cars in seven set-ups
  over twenty drives rendered as the player's car are the build before's to the last bit, 121 files, and as
  another driver's each part moves by what the table says). Seen in game (2026-12-07, a 787B for ten minutes in
  the two chase cameras): Focus read 1 for the player's car throughout. Not seen yet: the cockpit and bonnet
  cameras, that it reads 0 for a Drivatar (no other car with an FH6 sound came by in that run),
  and how it sounds in a race. The log says each time a car changes hands.
- **The upshift's bang and the overrun's pops (0.9.0, with FH6's mix only; `ShiftBang`, `OverrunPops`):** both are
  the car's backfire sounds, as FH6's car event plays them. The gear change event is a timeline with a stretch per
  gear arrived in by an upshift; each plays the gear crack and a backfire together (downshifts play nothing on the
  player's car), 9 dB down, fading with the revs (-42 dB at 3,000 rpm, 0 from 5,000) and the throttle, the backfire
  6 dB up and four semitones down (10 dB up at its own pitch with a race gearbox). The overrun event (from
  2,000 rpm, throttle 0.15 or less, no backfire going) lines six pops up every fifth of a second and plays each by
  chance: one in ten, 55 in 100 with a sport turbo, all with a race turbo; louder and higher with the revs, and by
  the exhaust louder (-11 to 0 dB) and less muffled (everything above 400 Hz down by 27 to 6 dB). The bank's
  timelines count in samples at 48 kHz, and their short stretches start sounds that play to their end.
  `SynthWrapper\docs\CHANGES.md` has the numbers and what is taken as read.
- **Tunnels:** the synth car's own reverb (early reflections, an 8-line feedback delay network, a low shelf), driven by
  the event's send level to return 19, polled every 100 ms (`TunnelReverb`, `TunnelReverbGain`, `TunnelDecayMs` 2800,
  `TunnelBassDb` 6). The return's number is the install's, not the game's (FMOD numbers returns as they are made):
  in one install no event had a send to 19 and no car had a tunnel (2026-12-06). From 0.9.0's twenty-first build,
  where 19 isn't there the middle one of the event's three sends is taken (their returns follow each other, the
  tunnel's in the middle), the log says what was taken or lists the event's DSPs, and it says when a car goes into
  and out of a tunnel. Seen in game the same day: that install's sends go to returns 15, 16 and 17, and the middle
  one read 1.00 through a tunnel and 0 after it.
- **FH6's low cut (0.9.0's twenty-fourth build; `LowCut`, 1 by default but 0 in the twenty-seventh and twenty-eighth builds; "FH6's
  low cut" on the Mods page):** measured in game on 2026-12-08 (below, "The low end"), FH2's mixer already gives
  about FH6's low end, so the default is now off. What follows is how it was built. What
  FH6's master mixer does to the bottom of everything it plays (8.2), put on each group's sound after the tunnel
  and before cinematic mode, and on the gear lever by itself (the FH2 sound underneath isn't touched). It was last
  of all in the twenty-fourth build; in game that let cinematic mode's held peaks out at up to 1.41 of full scale
  (a filter after a ceiling turns the peaks loose), so from the twenty-fifth build the ceiling is last again
  (offline, five cars: 0.80 at most, against 1.45 to 2.02 the other way round). The cut is four
  equal 12 dB sections at 38.75 Hz, Q 0.74, fitted to a recording of FH6: 28.6 dB down at 26.5 Hz, 3.1 at 53, 0.2 at
  80, nothing above. FH2's mixer has its own 6 dB an octave high-pass at 80 Hz where a car's engine plays (8.1), and
  the wrapper's sound goes through it too, so `LowCut=1` is the cut with FH2's section taken back out of it (one
  section's second zero moved to 80 Hz): as the wrapper makes it 18.5 dB down at 26.5 Hz, 2.1 up at 53, 2.8 up at
  80, 1.1 up at 160, and FH6's cut once FH2's filter has had it. `LowCut=2` is the cut alone (through FH2 the bass
  from 50 to 110 Hz is then 2 to 5 dB under FH6's), `LowCut=0` neither (the rumble at 26 Hz then some 20 dB over
  FH6's). It fades in and out over 80 ms. Offline, the recorded car idling and then through a filter like FH2's:
  the 26 Hz harmonic against the 80 Hz one is -37 dB with `LowCut=1` (FH6's recording: -35 to -40; with the cut
  off -15), the 53 Hz one -8 (FH6: -6 to -8). Over a drive the engine group is 0.4 to 0.75 dB up for the fuller
  bass and its peaks about 1 dB higher.
- **Cinematic mode (0.9.0, off by default; `Cinematic`, `CinematicAmount`):** not FH6's sound but SynthWrapper's own
  switch: every car boomy and loud, as a film would mix it. On each group's finished sound, after the tunnel's
  echo: a 9 dB low shelf under 130 Hz, a compressor that brings the quiet parts up, 9 dB of make-up and a limiter
  at 0.4 of full scale (12 dB and a tanh at 0.8 until the twenty-eighth build, 2026-12-09: the ceiling is each
  group's, so the Engine and Intake groups together reached 1.5 in game and the tester heard the sound "blown out";
  the twenty-eighth build's tanh at 0.45 still left grit on loud cars, heard as clipping, so from the twenty-ninth
  the wave goes through straight and only its level is turned down at the ceiling; the pair can't pass 0.8, peaks at
  0.72 to 0.80 on a full throttle pull, and is 2 to 7 dB up rather than 7.5 to 9; heard in game the same night:
  "Clipping is gone, sounds clean now"); the tunnel's echo louder and half as long again, with a little of it everywhere;
  backfires, the upshift's bang and the overrun's pops 4 to 5 dB up. Off, the sound is not touched (the renders are
  the same to the last bit). Measured offline and judged right by ear from offline renders (2026-12-06). In game the
  same day: the two Mods rows work and a group's peaks stay under the ceiling (0.78 to 0.79); no word yet on how it
  sounded there. In that run no car's event had a send to return 19 (the Tunnels bullet above), so the echo did not
  follow tunnels. Its tunnel was then set against a recording of FH2 in a tunnel (the echo 8 to 11 dB over the
  car, a tail of 4 to 5 s, wide stereo): the echo is 2.5 times the plain one. The width it can't have: a group's
  sound is one channel where the synth plays. Heard in game in a tunnel the same day and judged right.
- **Name swap:** a pack car's engine has a sound name of its own (8.8): from 0.8.1 its base car's sound name in
  another letter case, which is the same file and so the same bank for every car on it (a name linked to the base's
  bank made two files with the same FMOD events, and the second such car driven in a session was silent). At the
  event path builder SynthWrapper swaps it for the base sound's name, so the stock events play under the synth.
- **Files:** `fh2-mods\SynthWrapper\SynthWrapper.ini`; its `EngineSynth\` for ini cars; a pack's own folder for pack
  cars. It logs to `fh2-mods\platform.log`. `CaptureSeconds` (0 by default) records each synth's output, starting at
  the first full-throttle pull.

### 8.7 Engine group fields and addresses

For the FH2 PC build the platform supports. Offsets are from the engine group object.

| Offset | Field |
|---|---|
| +0x30 | channel (0 Intake, 1 Engine, 2 Exhaust) |
| +0x34 | part level (FH2 `List_Upgrade*.Level` 0-3 = FH6 Stock, Street, Sport, Race) |
| +0x3C | (Intake) supercharger level, -1 for none |
| +0x40 | (Intake) DSC or CSC |
| +0x50 | EngineRPM |
| +0x54 | Throttle |
| +0x58 | ThrottleDelta |
| +0x5C, +0x60 | PosTorque, NegTorque |
| +0x64 | Boost (0 to 1) |
| +0x68 | Doppler |
| +0x6C | ClutchPosition (1 during a shift) |
| +0x70, +0x74 | View (int, 0 to 3: 2 the cockpit, 1 the bonnet and bumper; the update sets 3 as 0), Focus (int: 1 the player's car, 0 any other, whose View is always 0) |
| +0x78 | MaxAudibleOverride |
| +0x84 | gear (int) |
| +0x88 | gear ratio |
| +0xC8 | the FMOD Studio EventInstance handle |
| +0x148 to +0x198 | the event parameter handles |

- The group update is 0x141016A50 (rcx = group + 0x1A8; the groups' interfaces are at +0x1C8 Engine, +0x1B8 Intake,
  +0x1B0 Exhaust, but the update always gets +0x1A8). It copies +0x50 to +0x78 into the event's parameters.
- Group vtables: 0x142E75328 Engine, 0x142E75280 Intake, 0x142E753D0 Exhaust.
- The event path builder is 0x1410103A0 (the group, a traffic flag, the car's audio name as a std::string, one more
  argument). After its prolog, at 0x1410103D0: r15 = the group, rbx = the name, dl = the traffic flag. rdi there is the
  same object for a car's three groups. The group holds no pointer to its car.
- The game loads `PG_<Data_Engine.MediaName>.bank` at 0x140292840, only if the file exists.
- `EventInstance::getChannelGroup` was dropped by the linker. Rebuild it from FMOD's surviving replay command (vtable
  0x142346990): get the Studio system (0x141AE90D0; fail if its byte +0xFD is 0), take the API lock (0x141AE9240), get
  a command buffer (inline if 0x141AEAF90 says so, else 0x141AE9A70), fill it (vtable, size 0x20, the handle at +0x10),
  execute it (0x141AEA6E0), read the channel group at +0x18, release the lock (0x141AE9290). It returns 0x66 until the
  event plays; retry on the next update. Call it from the group update's thread.
- `System::getMasterChannelGroup` is at 0x141998C90. The exe exports the FMOD low-level API by name (`createDSP`,
  `addDSP`, `getNumDSPs`, `setWetDryMix`, ...). FMOD Studio isn't exported.
- Don't rely on SEH in a mod to catch reads near null: check pointers first. Don't keep polling a channel group: the
  upgrade screen frees them.

### 8.8 The platform's engine sound keys

| `pack.ini` key | Example | What it does |
|---|---|---|
| `engine_sound` | `FOR_MustangGTD25_FH6` | the car's own engine's `MediaName`: its sound name (needs an engine of its own, section 7.4) |
| `engine_sound_base` | `FOR_MustangGT500_13` | the stock sound whose bank and events it uses |
| `engine_synth` | `engine-synth/FOR_MustangGTD_25.synth` | SynthWrapper's manifest, relative to the pack; `make_car_pack.py` copies its folder into the pack |

- Both names must be plain (letters, digits, `_`, up to 64 characters) and different.
- The platform links `PG_<engine_sound_base>.bank` (from `mediaoverride`, `mediapc` or `media`) into the pack's
  temp-drive folder as `audio\fmodanthem\durango\PG_<engine_sound>.bank`.
- It writes `fh2-mods\platform-engine-synths.txt`, a line per car, rewritten at every start and removed when no pack
  has one:

```
PG_<engine_sound> TAB PG_<engine_sound_base> TAB <folder of the .synth> TAB <.synth name without extension> TAB <pack>
```

- Without SynthWrapper the car sounds like its base sound. A real car with that base sound keeps its own either way.

### 8.9 FH2's dormant synth (for reverse engineering)

FH2's exe contains the 2014 ancestor of FH6's synth, the "PG Engine Synth" FMOD DSP. No shipped bank uses it, and the
game never creates one in normal play. SynthWrapper doesn't use it: FH2's synth has a linear loop crossfade, a jumpy
loop/granular blend, no granular hold, and no volume curves, limiter or gear crack, and its loaders have traps.

- `FMOD_PGEngineSynth_GetDSPDescription` is exported at 0x14102D000; the description is at 0x142E711E0 (SDK 105, 1 in,
  1 out). Parameters: 0 Channel Type (0 Engine, 1 Exhaust, 2 Intake, 3 Internal), 1 rpm (0-10000), 2 throttle (0-1),
  3 Info File (sets the base folder `GAME:\Media\Audio\EngineSynth\`), 4 Eng File (the `.eng` text, parsed at once).
- The read callback (0x140FE6FD0, then 0x141019260) calls the renderer 0x1410062B0, ignores its input and writes mono
  to channel 0. It passes {rpm, throttle, 1/32768 x 3, ...}, so the audio must be at 16-bit scale or it's silent.
- `.eng`: lines `<Engine|Exhaust|Intake|Internal>,<channel .txt>`. Its parser (0x141019480) drops the character
  before each `\n`, so the file needs CRLF.
- Channel `.txt` (parser 0x141012E70, keys compared with `_stricmp`): one emitter per file (0x141012DC0 starts one,
  0x141012BF0 sorts its loops); LoopRPMRate, GranularRPMRate, RPMBufferZone, RPMSmoothing, GranuleXFade, MinRPM and
  MaxRPM; `throttlelevel,acc|mid|dec`; `loop,<rpm>,<file>`; `granular,<markers .dat>,<file>` (0x141012A00, at most
  65,536 markers).
- Audio files: raw float32 (size / 4 samples, 0x140FF5920). The loop loader (0x14100F9D0) asserts that samples x rpm /
  60 x 0.5 / 48000 is within 0.05 of a whole number, and crashes otherwise. The loaders don't check that a file opened:
  a missing file crashes.
- Granular share (0x1410259C0) = clamp((smoothed rate - LoopRPMRate) / (GranularRPMRate - LoopRPMRate)), smoothed by
  RPMSmoothing, faded within RPMBufferZone of MaxRPM (acc) or MinRPM (dec). Grain RPM (0x141003B20) = 5,760,000 /
  marker gap. Loop weights (0x140FFFF40) are linear. All loops play from the shared cycle phase at data + 0x0C.
- `AudioEngineFmod::CreateEngineSynth` (vtable slot 68, 0x1410019F0) builds `AudioObjectEngineSynthFmod` when byte
  this + 0x4DE is 0 (probably the `noenginesynthaudio` cvar), else `AudioObjectEngineSynthCommon`, a null object.
  The Fmod one's Start (0x141015410) makes channel group `EngineSynthGroup(%d)`, plays `EngineSynth\drumloop.wav` as
  a carrier and adds DSP `EngineSynth(%d)`.

## 9. Rules the game enforces

| Rule | What breaks | Fix |
|---|---|---|
| MatI Ids are 0 to n-1 | the car loads for ever | renumber MatIs and meshes (`finish()`) |
| Modl's MatI count matches | the car loads for ever | write the counts from the blobs |
| Modl's buffer count matches | crash (an array of that size overflows) | write the counts from the blobs |
| A mesh's material is a MatI's `Id `, not its order | wrong materials | pair by `Id ` |
| Car paint sits at the base part's painted place in the carbin's list | the model's paint stays grey | one car paint MatI, at that place, with that name |
| No template stand-ins | green "CH" letters | skip `defaultch*` materials |
| Glass has TEXCOORD4 and TANGENT4 | panes invisible | add them (`glass_uv()`) |
| Lamp-capable materials set a light code | they light with the brakes | set the code, second code 70, dual off |
| Carbin part and body Ids match database rows | upgradeable parts (bumper, wing) not drawn | the platform patches them (`part-ids.txt`) |
| The media name keeps the base car's length | strings and offsets break | pick a name of the same length |
| Skinned meshes need their bones in the skeleton | FH6's tip bones aren't in FH2's | drop the skinning, draw them whole |
| UI textures are premultiplied | text with bright, hollow edges | premultiply |
| Dash fonts have digits and gear letters only | other letters show as boxes | draw words into a texture |
| `DisplayName` from the string tables | blank name in the top bar | the platform makes keys |
| No `..` in a `game:\` path | the game stops | use `T:\`, as the platform does |
| The game reads only `game:\` and `T:\` | host paths aren't found | serve files through the platform's layer |
| Audio at 16-bit scale (+-32768) | silence | scale on conversion |
| FH2's synth: loops hold whole engine cycles | crash | exact RPM from the cycle count |
| FH2's synth: `.eng` has CRLF | crash (a path with its last character cut) | write CRLF |
| FH2's synth: every named file exists | crash | check before loading |
| Mods check pointers themselves | SEH doesn't catch a read near null | test for null and low addresses |
| Channel groups can be freed (upgrade screen) | crash when polled | don't poll them |
| The `_Big` thumbnail's top left stays empty | the Autoshow writes the make and model over the picture | leave it empty |
| A MatI's texture paths can't be changed | the checksum word that goes with its strings isn't known | write new pictures into the base car's own files |
| An engine that says turbo (or supercharged) has that stock row and a stock intercooler row, and no manifold rows | the car loads for ever (the Cosworth's turbo engine copied as it said) | FH6's own forced induction rows (`fh6specs.forced_sql`); where FH6 hasn't them, the copy says naturally aspirated |
| A naturally aspirated engine has a stock manifold row | the car loads for ever (the Panda on the Cosworth) | a donor NA engine's manifold rows |
| The driver's hands are the base car's animations (`scene\Drivers\default\*.gr2`) | FH6's wheel elsewhere: hands grip the air beside it | move FH6's wheel to the base car's hub, axis and rim size (`fh6_model.steer`, `Model.steer_fix`); paddle locators with it; the steering wheel locator stays the base car's |
| A stand-in that glows as it is (its emissive switch on) belongs on a lamp | off lamps it is FH2's lamp reflector chrome or lens: `chrome_ridgesch1_002` (87 stock lamp parts, 3 others) on FH6's weld seams, valve caps, wheel badges and the FM Mustang GT3's grille, its ridges and all | off lamp parts (`LAMP_PART`; not glass, not a MatI lit as a lamp), the map's best that doesn't glow (`calm_stand_in`, in the cabin and since 2026-12-12 outside); FH6's weld seams FH2's own (`twin_options`); where the map's pick has no stock MatI to copy, the next pick is never one that glows, except for glass (`donor_options`: `anodizedmetal_ch1`'s was `lbk_litprojector_001`, lit with the high beams in roll cages, engine bays and exhausts on 45 cars) |
| A stand-in for a solid material must be solid | FH6's plain `cloth_ch1` headliner as the map's cargo net: the sky through the roof | an opaque-kind `_chN` MatI without an opacity map of its own gets its plain twin's stand-in where its own is see-through (`twin_options`) |
| FH2's underbody draws a shared picture of a car's underside (`specificuse/undercarriage.materialbin`) by a flat projection from above: TEXCOORD0 an affine function of position (the base's `body_a`: error 0 to 2.6%) | FH6's own TEXCOORD0 (for FH6's picture, laid out otherwise: 16-19% off any flat projection on the S15) reads FH2's in the wrong places, under the car and where FH6's underbody runs up the sides (25 cm on the S15) | those meshes' TEXCOORD0 and TANGENT0 as the base's `body_a` projects it (`fh6_model.underbody_uv`) |
| A model reads one AO map (TEXCOORD2), the one its base part reads; FH6 draws some of the models merged into it with another (the S15's side skirt: `skirt_a`, merged into `body_a`, which reads FH6's `rear_a`; its wipers: the engine bay's) or none | the skirt read the rear map with UVs made for its own: scraps of the rear map's shading along both sills (white with dark blocks) | such a model reads FH6's map in a share of its part's map of its own: `Model.ao_mismatch()` marks it (`--ao-shift`, whole turns of u), `Model.ao_atlas()` lays the map out as two (the part's own FH6 map squeezed into the left, the other maps' pieces in a strip on the right) and points every reader's UVs at its share. Its readers come from the pack's own carbin (`Model.drawn_carbin()`): a kit's model at a path of its own (the Unimog bed's `bodyCustom_a`) reads the map too, else the squeeze shows the shading of its neighbours as sawteeth. A mesh's offsets are moved by whole turns to where its UVs start (the 787B's door jamb reads from u 15.5); one that reads more than one turn of u (FH6's library plates 1.6, a Furai body mesh 10), or of v in a share, reads a white place. Read at one white place instead, a panel was one flat level: the 787B's doors 62 of 255 by a body at 137, the Unimog's lighter than its cab. A model FH6 draws with no map still reads a white place (`fh6_white_place`), as a part whose map isn't replaced does (`@ao-flat`) |
| A tinted FH6 lamp lens keeps its tint | a stand-in named for a material with no stock donor wins over the tint: the S15's left tail lamp and both indicator lenses clear, the right red | `donor_options` leaves tinted glass to `lens_tint` (`gls_red`, `gls_amber`) |
| FH2's layouts have TANGENT0 and 1 | FH6's layout with none (201 models) stopped the whole part: the base car's showed | tangents from TEXCOORD0, else at right angles to the normal (`rebuild_stream`, `perpendicular`) |
| An FH2 vertex has one position | a vertex FH6 shares between meshes that scale or move it differently stopped the whole part (78 models), or, without the check, put it in the wrong place (up to 1.8 m) | the later mesh gets its own copy of its vertices, damage rows too (`_split_shared`) |
| A texture's format and tiling are in its header | read by the data size, 9,679 FH6 and about 6,000 FH2 textures were misread or refused (normal maps as BC7, signed as unsigned, small and odd-size maps) | read and write by the header (`swatchbin.fh2_header`, `fh6_header`, `fh2_plan`) |
| An interior LOD shell is drawn with the maps its MatI reads | a name rule found FH6's maps on 167 of 691 cars; the rest kept the base's picture, laid out otherwise (the S15, Panda, Huracán EVO, Dark Horse) | the files FH6's interior LOD MatIs read, into the files the base's reads (`Model.lod_maps`) |
| FH6's gauge faces draw a picture of the car's own (white base colour, the markings in Emissive) | FH2's generic `gauge_001` is a blank face (the S15's A-pillar boost gauge: a white disc) | the base car's own gauge MatI where its picture is laid out as FH6's (`gauge_options`: FH6's markings on its ink, 0.98 for the S15 on FH2's S15, at most 0.21 on other bases); else the blank stand-in |
| A plain part (the carbin's part list) is drawn on every car | FH6's stock model moved out of a base part into a kit model of its own left the base car's model there, drawn beside it (the '73 911's RUF headlight glass a little below FH6's, the Unimog's LM002 headlights, the T.50's front bumper) | the base part is hidden when nothing of FH6's is left in it (`plan()`, `plain2`; with the base car's carbin) |
| A model merged into a part is drawn whenever the part is | FH6 models drawn only with an upgrade fitted but named as stock ones (`bodyCaravan_a`, `Lightbar_amber_modern_a`, the SVJ's `rollcage_a`) were merged into the body or floor: the Unimog had every option at once | left out where the base car has no place of their own (`plan()`, with the base car's carbin); the kits and bodies make them |

## 10. Known gaps and open questions

- **Not converted on the GTD:** the undercarriage, the race bumper and race wing (upgrade parts), the plate, the
  suspension, the race pillar trim and the proxy model. The base car's stay. (Livery stickers are converted: section
  4.14. An open-wheel car's suspension model is converted too, fixed to the body, where the base car draws none, and
  any car's with `--suspension yes`: `docs/forza-motorsport.md`, "An open-wheel car's suspension arms".)
- **Liveries:** a sticker's paint zone is 0 (the base carbin has no place for it). FH2's factory liveries are zone
  2. What zone 2 changes in game (hiding with a new paint job, or a livery colour) hasn't been tested.
- **Upgrades** are FH6's own (sections 6.1 and 7.3), drivetrain swaps and aspiration conversions among them, but
  for those FH2 has no level for (FH6's nine- and ten-speed race gearboxes, rally and drift diffs, drift springs,
  drag tyres), FH6's widebody car bodies, an electric car's drivetrain swaps and engine swaps (none). No car has FH2's
  rally gearbox (FH6 has none to give it). A kit's lamps (side markers in bumpers and wings) don't light: `Lights.bin`
  hangs the base car's lamps on its own models. A kit's number plate comes with its kit (section 3.14).
- **The skeleton and animations** are the base car's. Parts on FH6 bones the base car hasn't got follow the nearest
  bone above them. `--carbin fh6 --skeleton fh6` gives the pack FH6's own bones and part clips instead
  (`fh6_skeleton.py`, converter.md); 58 of 59 cars built that way took them, and none has been seen in the game.
- **Corner parts** (6.5.1): with the base car's carbin, an FH6 brake or control arm at a corner where the base car
  draws nothing of the kind can't be drawn; the plan says so. A six-wheeler's middle axle brakes aren't read. How
  the pack's own control arms and rear brakes follow the wheels with FH6's skeleton hasn't been seen in the game.
- **A stock upgrade that isn't FH6's first** (fixed 2026-12-06): in FH6's carbin the stock upgrade on the car's own
  body is the one with `stock` and `parent_stock` both, and it isn't always the first. 93 of 705 cars have such a
  part: the chassis on 91, the rear wing on 4 (the Sprinter Trueno FE, whose stock wing upgrade draws `trunk_b` and
  `wing_b` and whose first draws `trunk_a`; the Shelby GT350R; the 620R; the S7 LM). The converter took the first.
  It reads both flags now, so those cars get their stock boot and wing. What is left: FH6's first, non-stock upgrade
  on those four cars (the Sprinter FE without its wing, the GT350R's `wing_a`) isn't offered as a kit, because
  `fh6specs.kit_rows()` takes FH6's non-stock rows only.
- **Draw passes** (section 4.15): cut-outs FH6 draws that are still solid here, and solid details still cut by FH2's
  lock picture, are listed there with their counts.
- **Light glows** are FH6's, at FH6's lamps (section 6.6). Left out: the number plate's light (a spot light FH2
  has no like of) on 31 of 58 cars, and the lamps of upgrade parts (a kit's bumper, a light pod).
- **Locators** both cars have are FH6's (section 6.3), the seat cameras among them, but for the wheels' and, on
  cars whose steering wheel was fitted to the base car's driver, the steering wheel's. Locators only the base car
  has stay where it has them.
- **The number plate** (section 3.14) is FH6's own, reading the `plate` setting, since 2026-12-07; not seen in the
  game yet. Its lamp doesn't light it. FH5 and Forza Motorsport cars have their own plates the same way (their docs).
- **Damage** (section 3.13): the dents are FH6's and the normal part is worked out, both checked offline; no pack
  car has been seen damaged in the game. Three FH6 models have scrambled dent rows of FH6's own. (A model may have
  a Mrph without MBufs: 14 stock models do, e.g. AUD_RS5_11's doorSill_a; only MBufs without a Mrph crash.)
- **Vertex colour:** FH2's layout has none, so FH6's vertex-colour shading (the interior LOD shell) is lost.
- **Texture paths** can be written into MatIs now (`mati_texture()`: the MTPR word that goes with strings is the
  CRC-32 of the string records). Livery stickers, dial faces and lens patterns use it; other new pictures still go
  into the base car's own files.
- **Library defaults:** a value that is only a material default (carbon fibre's ColorColorParam) can be added to a
  copied MatI with `--param`, but that is untested.
- **Some cabin details** still use the map's stand-ins (keyhole metal, chrome ridges): the shifter, steering column and
  dash bezel labels.
- **Media name length:** a copy keeps the base car's name length. A longer name needs a Grub-aware rewriter.
- **A pack car and its real base sound car together:** fixed in SynthWrapper 0.8.1 (one bank, under the base car's
  name in another letter case), and heard in game on 2026-11-14: two pack cars on one base sound both had theirs.
- **Other drivers' cars:** every non-traffic car with the sound plays it. From 0.9.0's twenty-third build
  SynthWrapper tells the player's car from the others by the game's own Focus flag and gives the others FH6's
  levels for such a car (8.6; before that every car had the player's mix). Proven offline; in game (2026-12-07)
  Focus read 1 for the player's car in the chase cameras, and no other driver's car with the sound has been met
  yet (whether Focus reads 0 there, and how a race sounds). Not taken from FH6's event for other cars: its
  master bus (distance, passing speed, direction: left to FH2's event), the limiter's recordings being heard, the
  anti-lag sound and the cooling ticks.
- **Sounds not done:** from FH6's car event (8.2), the cooling ticks at idle, and the event FH6 starts with each
  upshift that isn't in the car's bank (most likely a mix snapshot). The bang on an upshift, the overrun's pops
  and the cam lope with a race camshaft are done (8.6), not heard in game yet. Burbles aren't FH6 sounds at all, and its
  anti-lag is a second backfire for turbo levels FH2 doesn't have. The turbo, blow-off, gearbox whine and the
  cabin channels are done (SynthWrapper 0.8), and the importer builds them by default from 2026-12-05 (packs
  built before that have them only if built with `--synth 0.8.0`: rebuild to get them).
- **The gearbox's upgrade level** is read from 0.9.0's nineteenth build (8.6, upgrade levels): the whine's set,
  its volume and the upshift bang follow the gearbox fitted, where they followed the Engine group's level, which
  is the camshaft's. Proven offline only as far as it can be: the four places in the game's code are byte-checked
  against the exe, and part 31 is the transmission in the database. In game (2026-12-06, three pack cars) each
  group's record was found, always by its contents (the third of the three ways the log names); in a later run
  the first car after the game's start was not found (the game had run 86 seconds before hooks could go in, so
  its record was most likely filled before then), and its whine went by the engine's level. The twenty-second
  build reads the level from the group's own car instead, whenever that car was made (8.6, upgrade levels):
  proven offline, and seen in game the same evening (20:51 to 22:45, five sessions with pack cars): every car's
  level was found, the first car of each session included, 115 of 117 times from the car itself and twice by the
  older way; none "wasn't found". No start was as slow as 86 seconds again (12 to 37), so the old miss itself was
  not seen a second time. Not confirmed by the tester:
  that the number at car + 0x4B74 runs 0 stock to 3 or 4 race like the other parts' (earlier cars read 2, 3 and 2
  with the engine at 3; in this run one car in the garage read 0, then 2, then 3 as its sound was rebuilt while
  parts were changed, which is what a part being fitted would look like). Where it isn't found the whine goes by the engine's level as before, and the log says
  so.
- **The cam lope** now measures as FH6's recorded one (rate, depth and width, 8.6) and was judged good by ear
  from offline renders at that rate (2026-12-06); not heard in game. FH6 gives each start of the event a rate of its own; here every start has the recorded
  one.
- **The idle at the car's own revs** (`IdleRevs`, 8.6) is proven against the FH6 recording for one car and one set
  (the stock Integra's exhaust) and was judged right by ear from offline renders of five cars (2026-12-06); not
  heard in game. How far under a set's MinRPM FH6 itself goes isn't known beyond
  that case (0.79 of it); the cars' idles used offline are the test drives', not read from the game.
- **The low end** (`LowCut`, 8.6): FH6's side is measured (its recording against the loop it plays, three idle
  stretches; the same capture tool keeps a 40 Hz tone in FH2, so it isn't the capture) and found in its master
  bank. FH2's side was read from FH2's master bank as one 6 dB section at 80 Hz. Measured on 2026-12-08 (a recording
  of FH2, the Integra stock, against SynthWrapper's own render of the same run, at idle): FH2's mixer cuts 1 dB at
  80 Hz, 4 at 50, 8 at 40, 17 at 31.5 and 32 at 25, flat within 1 dB from 100 Hz to 8 kHz. That is within about 2 dB
  of FH6's own cut from 25 Hz up, so `LowCut=1` took the bottom off twice and lifted the bass 1 to 2 dB over FH6's from
  80 to 125 Hz, so `LowCut=0` was the default in the twenty-seventh and twenty-eighth builds. Heard in game both ways
  (2026-12-09), the tester preferred it on: 1 is the default again from the thirtieth build. A
  capture of a pack car with a known sound idling in FH2 (the Integra with its stock exhaust, as in the FH6
  recording) would settle it. Run in game once (2026-12-07, the twenty-fourth build, a 787B for ten minutes): it
  starts clean and costs nothing, but cinematic mode was on throughout and no switch was changed, so the cut has
  not been heard on its own and nothing was captured. That run's one finding, cinematic mode's peaks let out by
  the cut after it, is fixed in the twenty-fifth build (8.6), which has not been run.
- **The rest of FH6's mixer** (8.2): its squeeze of loud against quiet is not copied, as it would sit on top of
  FH2's own compressor on the cars' bus (8.1). FH6's sound was 2 to 4 dB stronger from 500 Hz up than
  SynthWrapper's at every speed (two recordings, 8.2); the exhaust group's equaliser in the car event and the master
  bank's steps account for most of it and are in SynthWrapper's twenty-sixth build (`Fh6Eq`, 2026-12-08), proven
  offline, not heard yet. About 1 to 2 dB from 500 Hz to 4 kHz is still unexplained. Off the
  throttle FH6's level against revs is followed. At full throttle (a third recording) the rise from idle is matched
  (+9.5 against +10.0 dB), but FH6's level stays flat with revs where SynthWrapper's swings 5 dB and wavers more
  (8.2). In FH2 itself (the same run recorded, 8.2) the swing and the wavering are gone; left are a rise from idle
  about 1.5 dB short (FH2's compressor on the cars' bus; from the thirty-second build the sound goes into it 2.5 dB
  lower, `RiseFromIdle`, which gives FH6's rise in a model fitted to the recording, heard in game as better), half FH6's dip at an upshift (from the thirty-first build the lift for the shift reaches
  the sound, offline about FH6's depth, and heard in game as much better), and a duller tone (the same tune in both games) whose size
  depends on which FH6 clip it is held against: in absolute terms 3.3 to 3.5 dB from 500 Hz to 4 kHz, a step from
  about 350 Hz up that the parts' balance doesn't explain. From the thirty-third build a shelf of +3.5 dB from
  350 Hz (`Fh6Tone`) makes it up on every car: offline the gap to FH6's third clip from 400 Hz up goes from about 5
  to 2.5 dB (about level with the second clip), the rise from idle unchanged; heard in game 2026-12-13: "Sounds
  right, keep it". The matching against FH6 ends there (2026-12-13): what is left is smaller than FH6's own
  recordings differ from each other, and measured on one car.
- **The level on a light, steady throttle** (`ChangeoverLevel`, 8.6) is steadier, not steady: the hold takes away
  the on-throttle and off-throttle recordings' share of the wavering, measured offline, and was judged the better
  one by ear from offline renders of five cars (2026-12-06); not heard in game. The rest came from each set's two neighbouring loops crossfaded at equal power, as FH3's
  synth does it, which `CrossfadeLevel` (next item) now holds too, and from the loops themselves. Whether FH6
  wavers like that at steady revs isn't known: a recording of FH6 holding its revs for a few seconds (stock
  camshaft) would say.
- **The level step between recordings.** `CrossfadeLevel` (8.6, the eighteenth build) holds each emitter's sum
  at the level of its own sources where two play together: measured offline (0.0 dB where it was 1 to 2.3 over;
  the limiter untouched), rendered both ways on the captured drive (clips 15 in the test drop) and judged the
  better by ear from those renders on 2026-12-06; not heard in game. Whether FH6's player keeps its loops and sweeps in step, and so has the rise
  itself, isn't known: the hold is the neutral choice. `RateTrend` (8.6), the choice between loops and granular
  by the revs' trend, is off by default: fewer changes of recording by formula (a steady pull in 5th: 9 in ten
  seconds, 2 with it), little to show in the renders once the level is held, and a later accelerating sound;
  heard both ways from clips 16 and 16g (2026-12-06), the sound without it was judged good, so it stays off.
  Left open: the shuffle itself still reaches the rate. Whether
  the gearbox's shaft speed carries less of it, and could give the rate in gear, isn't known (the captured
  drive has no shaft speed).
- **The revs trailing quick moves.** `FreeRevs` (8.6) fixed the blip with the clutch in (measured
  offline and judged the better by ear from offline renders on 2026-12-06; not heard in game; that a standing
  car reads as clutch in rests on one capture). In gear, `RevCatchUp` (8.6, the seventeenth build) lets the
  easing quicken once the note is over a semitone behind: measured offline on the one captured drive (over a
  semitone off for 2.7 s of its 53.5 s in gear instead of 5.4, at 12.7 and 10.7 cents of wobble left in 5th and
  4th instead of 11.2 and 10.0), rendered both ways for listening (clips 14 and 14x in the test drop) and
  judged the better by ear from those renders on 2026-12-06; not heard in game. Open with it: the knee and the power were picked on that one drive
  of one car; what is left over a semitone (2.7 s) is the rule's own allowance (it lets the note sit some 105
  to 150 cents behind through a fast move); and `RpmSmoothingMs` still moves the trade inside a semitone by
  hand.
- **FH5-only and Motorsport-only cars** keep an FH2 engine's sound: their own grain sets aren't decrypted (FH5 has
  the same layout, 1,878 sets, 560 of them not among FH6's decoded ones, and a set with the same name differs
  between the two games).
- **FH6's granular hold** and the balance curves are designed from their names and tuned by ear, not copied: FH6's
  synth is in its exe, which can't be read. FH3's synth can be (8.6): it is a pointer for both. From it come the
  rev limiter as the engine's own sound (SynthWrapper 0.9.0, not heard in game yet) and a second set of rules for
  the granular hold, the grain choice and the blends (`GrainRules=1`, the default from 0.9.0, judged the better by
  ear offline and not heard in game yet). FH3 has no balance curves, so those stay designed from their names.
- **Removing a pack** whose car is in a save: what the game does with the missing car is untested. Keep a copy of the
  saves.
- **PI after purchase:** the game recomputes it for owned cars, but an owned car's saved PI may stay as it was until an
  upgrade is fitted or removed.
