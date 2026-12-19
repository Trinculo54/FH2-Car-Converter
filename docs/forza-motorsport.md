# Forza Motorsport (2023) as a source

> These notes are the development log, kept as written. Folders such as `fm-probe\`, `fh5-probe\`, `fh6-close\` and
> `matview\` are the author's working folders for one-off checks, and test drops are builds handed over for a run in
> game; neither is part of this repo.


Notes from a first look, 2026-12-04, at the same car in both games (the 2023 911 GT3 RS, `por_911gt3rs_23`). The
importer reads FH6; this says what Forza Motorsport's files share with FH6's, what differs, and what the importer
would need to read them. Nothing here has been in game.

## Where things are

| | FH6 | Forza Motorsport |
|---|---|---|
| Cars | `Content\media\cars\<car>.zip` (705) | `Content\media\pcfamily\cars\<car>.zip` (682) |
| Material library | `media\cars\_library\Materials.zip` (1859) | `media\base\cars\_library\Materials.zip` (2874) |
| Texture library | `media\cars\_library\Textures.zip` | `media\pcfamily\cars\_library\Textures.zip` (3.4 GB) |
| Shaders | `media\cars\_library\shaders\*.zip` | `media\pcfamily\cars\_library\Shaders.zip` |
| Database | `media\stripped\gamedbRC.slt` (a decrypted copy is beside it) | `media\base\db\gamedb.slt` (encrypted, no copy) |
| Engine sounds | `media\audio\modularcars` | `media\pcfamily\audio\fmod` (FMOD banks) |

344 cars are in both games. 338 are only in Forza Motorsport: its GT3, GT4, LMDh, touring and NASCAR cars, older
race cars, and road cars FH6 hasn't got.

## The zips

Most entries are packed with zip method 21, which Python's `zipfile` hasn't got. It is LZX in the Xbox compression
library's chunked form:

- each chunk starts with `FF`, the unpacked size and the packed size (big-endian 16-bit each), or with the packed
  size alone (then it unpacks to 32,768 bytes);
- the LZX window is 2^17 bytes, and its state carries from chunk to chunk; the bit buffer starts again in each;
- a stored (uncompressed) block isn't quite cabinet LZX's. After its header come 1 to 16 bits of padding up to the
  next 16-bit word (16 of them, not none, when the header ends on a word), then the three offsets and the bytes;
  and **no pad byte follows a block of odd length**. A stored block can run over several chunks.

`tools/fmzip.py` reads them (`open_zip(path)`: `namelist()`, `read(name)`, as
`zipfile`'s; or `fmzip.py <zip> <out folder>` to unpack). `read()` checks what it unpacked against the zip's CRC
and fails when they differ. Every entry of every car's zip unpacks to its CRC ("The zip reader mended", below). It
is plain Python, about 2.5 MB a second.

## A car's files

| | FH2 | FH6 | Forza Motorsport |
|---|---|---|---|
| Bundle | 1.0 | 1.1 | 1.1 |
| Mesh | 1.7 | 1.12 | 1.8 |
| Modl | 1.1 | 1.4 | 1.2 |
| VerB, MBuf, Skin | 1.0 | 1.1 | 1.0 |
| Skeleton and animations | Granny (`.gr2`, `.gsf`) | `.skeld`, `.clipd` | Granny (`.gr2`, `.gsf`) |
| Carbin scene version | 5 | 7 | 10 or 11 (below) |
| ManufacturerColors (MNCL) | 1.0 | 2.0 | 1.1 |
| Materials of the car's own | yes | 18 files | none |

- **Models.** Mesh 1.8 is FH2's Mesh 1.7 with 32 bytes at the end (the mesh's position scale and translate), so
  `fh6_model.mesh_17()` takes it. The GT3 RS's body and hood convert onto the Cayman GTS's parts with nothing else
  changed: 19,936 positions by their meshes' own scale (the body 1.90 m wide), normals within 25 degrees of the
  triangles' for 94 to 100 % of each stream. Modl 1.2 and VerB 1.0 are what FH6's mod cars have, which the converter
  already reads.
- **Materials.** The MatIs name the same `_fmnext/...` library materials as FH6's (plastic, rubber, carpaint,
  blackframe, undercarriage), so the FH6 to FH2 material map serves as it is. 969 of FH6's 1859 library materials
  are in Forza Motorsport's under the same path; most of the rest of its 2874 are factory paints (`carcolors`, 1669).
- **Textures.** All 85 of the car's swatchbins read with the FH6 reader (`swatchbin.fh6_header()`,
  `decode_fh6_image()`): BC4, BC5, BC7, RGBA8 and one RGBA16F.
- **Colours.** `fh6_colours.read_colors()` reads its ManufacturerColors.bin. Its selectors are numbers, as FH2's
  are (29 for the body), where FH6's are zone names.
- **Skeleton and animations.** Granny files, as FH2's. The importer makes FH2's from FH6's `.skeld` and `.clipd`
  today; for this game it would start from files already in FH2's format.

## The carbin

`carbin.read()` reads it now (2026-12-04). All 682 of the game's carbins read to their last byte and
`carbin.write()` gives every one back byte for byte, so nothing in them is unread. FH2's 354 and FH6's 705 read
exactly as before the change (the same `read()` output for every one). To run it again:

```
python tools/carbin.py check <FH2 media\cars> <FH6 media\cars> <Forza Motorsport media\pcfamily\cars>
```

### What versions 8 to 11 add

**Nothing.** The scene, part, upgradable part and upgrade records have no new field between FH6's versions and this
game's. `read()` stopped on these files only because it took the Horizon model layout unless told otherwise; the
Motorsport one was already in it, ported from ForzaTools with the rest. What differs is which of the two model
layouts the file uses, and what some numbers mean:

| | FH2 | FH6 | Forza Motorsport |
|---|---|---|---|
| Scene | 5 | 7 | 10 (366 cars), 11 (316 cars) |
| Part | 2 | 2 | 3 |
| Upgradable part | 3 | 3 | 4 |
| Upgrade | 3 | 3 | 4 |
| Model | 15 | 21 | 21 |
| AO map | 3 | 3 | 3 |
| Model layout | Horizon | Horizon | Motorsport |
| The two bytes that end FH6's scene | no | yes | no |
| Paint value | u32, zone bits | u64, a name's hash | u64, zone bits |
| Wheels' part type | 43 | 43 | 44 |

- **Scene 10 and 11 are laid out the same.** The version follows the build the car was made by: every car whose
  `BuildNumber.txt` is 5344344 or lower is 10, every one from 5352026 up is 11. Versions 8 and 9 are in no file.
- **`read()` picks the layout from the scene version**: Motorsport's from 8 up (`carbin.MOTORSPORT_SCENE`), Horizon's
  below, as before. `read(data, horizon=True)` or `False` still forces one. ForzaTools does the same for 10 and 11;
  taking 8 and 9 as Motorsport's too is a guess, since no file has them.
- **The part, upgradable part and upgrade versions (3, 4, 4) only say the part types are the newer numbering**, which
  has Ballast at 42, so the motor parts are 43 and the wheels 44. Types below 42 are the same in all three games
  (2 the body, 4 brakes, 9 rear wing, 34 and 35 the bumpers, 36 hood, 37 side skirts, 41 roll cage). Of the 30,601
  models paired with FH6's (the 344 cars both have, by path), 1,346 are type 44 here and 43 there, and none goes
  the other way.

### The Motorsport model layout

A model is as FH6's up to its 16-byte drop GUID and the u32 after it (FH2's version 14 fields). After that:

| Field (`read()`'s key) | What it holds |
|---|---|
| no i32 (FH2's and FH6's `h15`) | |
| damage GUIDs (`damage`) | as FH6's: none on 88 % of models, up to 48 |
| u32 (`m16`) | ForzaTools: receives rain. 1 on 61 % (doors, windows, bumpers, wheels), 0 on the dash, seats, engine |
| u8 (`m17`) | ForzaTools: proxy LOD Id. Each car numbers some of its models 1, 2, 3... with no gaps (29,613 models in all), the rest 0. They are the exterior ones (body, doors, glass, lights, bumpers, wheels) and the interior's low-detail model. Each zip has a `scene\ProxyLOD.modelbin` that no carbin names, which is very likely what the Ids point into (not checked) |
| string (`m18`) | a bent-normal map, `textures\bentnormal\swatches\..._bn_....swatchbin`: on 5,334 models, empty on the rest |
| string (`m19`) | the detail map, `textures\detail\swatches\..._detail_....swatchbin`: FH6's `h21_path`. On 72 % of models |
| u8 (`m20[0]`) | ForzaTools: is interior. 1 on 23 % |
| u32, u32 (`m20[1]`, `m20[2]`) | is the left side window, is the right one: `glassLFint` and `glassRFint` only |
| u8 (`m20[3]`) | ForzaTools: is a NASCAR wiper. 0 in every model of every car |
| u8 (`m20[4]`) | is a licence plate: the plate and plate-light models |

The names are ForzaTools' (`CarbinParser.cs`); the counts are from this game's 107,628 models. FH6's per-model Id
(`h17`), its u32 that is 1 everywhere (`h18`) and its v21 flag have no counterpart here: none of the three lines up
with `m16` or `m17` on the paired models.

### What a carbin holds, against FH6's

For the 344 cars both games have, models paired by path (30,601 pairs):

- **Paths, the car's Id, the media name and the skeleton path are as FH6's.** Every model path of every car is under
  `game:\media\cars\<car>\`, the shared brakes, control arms and wheels too (`scene\_library\Scene\...` in the car's
  own zip). The GT3 RS is Id 3781 in both games.
- **Bones:** the same bone name on 30,562 pairs and the same bone index on 29,611. The index is the place in the
  car's own skeleton, and the carbin names `<car>_skeleton.modelbin`, which is in every zip beside the Granny
  `<car>_skeleton.gr2`.
- **Placement:** the same matrix to 1 mm on 30,373 pairs.
- **Draw groups** are FH6's numbers, bit 0x20 included (39, 47, 55): the same on 29,761 pairs.
- **Paint values are FH2's zone bits**, in a u64 where FH2 has a u32. Against FH6's group for the same MatI:

  | Bit | FH6's group | Agree |
  |---|---|---|
  | 1 | Body | 4,170 of 4,231 |
  | 2 | Stripes | 249 of 282 |
  | 4 | Hood | 592 of 602 |
  | 8 | Mirror | 342 of 368 |
  | 16 | Wing | 256 of 269 |
  | 128 | WindowTint | 2,779 of 2,813 |
  | 256, 512, 1024, 2048 | Body, Hood, Mirror, Wing `_SecondaryColor` | 272 of 287 |
  | 4096, 8192, 16384, 32768 | Body, Hood, Mirror, Wing `_TertiaryColor` | 43 of 48 |
  | 262144 | Wheel1 | 8 of 8 |
  | 32 | Brakes | 13 of 42 (FH6 has no group on the rest) |
  | 64 | Rims | 66 of 936 (the same) |
  | 65536, 131072 | Trim1, Trim2 | 12 of 18 |
  | 1048576 | Stripes2 | 17 of 23 |
  | 2097152, 4194304 | Override1, Override2 | 7 of 7 |
  | 2^30, 2^31 | Rims2, Rims3 | 70 of 912 (FH6 has no group on the rest) |
  | 2^32 | RimsInner | 82 of 1,244 (the same) |
  | 2^33 | a group whose name isn't known (hash 0xC3F4EEFF7A11DBCD) | 56 of 781 (the same) |

  The first nine rows are `carbin.PAINT_ZONES` exactly, so a paint list needs no table to become FH2's: keep the
  bits FH2 has (1 to 32768 and 262144) and drop the rest, which FH2 leaves unpainted. It also fits the
  ManufacturerColors file, whose selectors are the same bits (29 for the body).
- **The top level of detail is a model of its own.** 31,426 of the 107,628 models are `<name>__SLOD.modelbin`
  (30,325 files), all but 4 beside a `<name>.modelbin`: on the same bone with the same matrix in 30,001 of the
  30,321 pairs, in the same draw groups in all but 2, but with the same paint list in only 22,233 (the two files'
  MatIs differ). The `__SLOD` one's LOD flags are always 1 (bit 0, the showroom LOD, alone) and the other's are
  without that bit in 29,192 pairs (126: bits 1 to 6, the driving LODs 0 to 5; 62, 30...). It is the far bigger
  file: the GT3 RS's `body_a__SLOD.modelbin` is 3.7 MB and its `body_a.modelbin` 1.4 MB. FH6 has one model with
  every LOD (flags 127) for most parts where this game has the pair (its GT3 RS has five `__SLOD` models, this
  game's 63), which is why the car has 171 models here and 91 in FH6. **So the first look's body and hood, converted
  from `body_a.modelbin` and `hood_a.modelbin`, were the driving LODs without the showroom one, which is the best
  mesh the game has.**
- **AO maps:** one for nearly every model (two or three on 85), in `textures\ao\swatches`, as FH6's; 5,361 have an
  empty path; their LOD value is 15 where FH6's is 31.
- **Upgrades** are numbered as FH6's and FH2's: the car's Id x 1000 + n. The rear wing (480 cars) and the car body
  (83 cars) have -1 for the body Id, the car's own; the bumpers, hood, side skirts and roll cage have the body's Id
  (the car's Id x 1000, or another body's on 669 upgrades). All upgrades keep their models in the shared list. The
  road cars have their wing, bumpers, hood, skirts and cage as upgradable parts; the GT3 and LMDh cars looked at
  have none, their bumpers and wings being plain parts.
- **Other fields:** the LOD flags of the scene are 127 in every car; build strict is 1 in all but one
  (`AST_ValkyrieAMRPro_22`); 355 models have material overrides (bundles inside the carbin, as FH2's M5 has).

### The cars it was checked on

The whole game (682), and these by eye (`read()` as it is called by default; models, bones, paint lists, upgrades):

| Car | Scene | Models | Upgradable parts | In FH6 |
|---|---|---|---|---|
| `por_911gt3rs_23` | 11 | 171 | rear bumper, hood, roll cage | yes |
| `CAD_01_VLMDh_23` (LMDh) | 11 | 154 | none | no |
| `por_5_963_23` (LMDh) | 11 | 142 | none | no |
| `bmw_96_m4gt3_23` (GT3) | 11 | 164 | none | no |
| `MER_71_AMGGT3_18` (GT3) | 10 | 191 | none | no |
| `FOR_MustangGT390_68` | 10 | 141 | wing, both bumpers, hood, skirts, roll cage | yes |
| `CAD_CT5VBlackwing_22` | 10 | 143 | wing, front bumper, roll cage | yes |

The scripts are in `fm-probe\scripts` (`survey.py`, `pair_all.py`, `compare.py`, `slod.py`,
`verify.py`, `baseline.py`), their results in `..\out`.

### Making FH2's carbin from it

`carbin.fm_to_fh2()` does it (2026-12-04), beside `carbin.fh6_to_fh2()`; `carbin.py convert` takes either game's
file and picks by the scene version. All 682 carbins convert, write and read back as FH2's (scene 5, every model
version 15), and `check` now does that too. FH6's conversion gives the same bytes as before for all 705 cars, with
and without `bodies`. Not in game yet.

The rules were set against FH2's own carbins: 184 cars are in both games, 20,684 models paired by path (a `__SLOD`
model against the FH2 model its partner pairs with).

| What | Rule | Against FH2's own |
|---|---|---|
| Scene | version 5; the rest as it is | |
| Part, upgradable part, upgrade | versions 2, 3, 3: the same bytes, only the numbers | FH2 has only those |
| Part types | above 42, one less: wheels 44 become 43 (motor parts 43 would become 42; no carbin has them) | 1,014 wheel models are 44 here and 43 in FH2; after it every type is one FH2 has |
| Model | version 15: damage GUIDs and the Motorsport fields dropped | the fields an FH2 model has, no more |
| Paint values | cut to the bits FH2 has (`carbin.FH2_PAINT`, 0x4FF9F); brakes 32, rims 64 and the bits from 2^30 up go | 66,167 of 66,433 entries as FH2 has them |
| Draw groups | bit 0x20 cleared, as for FH6 | 19,485 of 20,684 |
| FH2's i32 after the drop GUID (`h15`) | Motorsport's receives rain (`m16`) | 18,497 of 20,684 |
| AO maps | LOD value 15 made 31 | 31 on all but 40 of FH2's 31,538 entries; the rest are other kinds, left alone |
| LOD flags | kept | below |
| Upgradable car body (83 cars) | as `fh6_to_fh2()` has FH6's: the stock body's models into the plain car body part, the other bodies (627 models) left out; `bodies=True` keeps the part | FH2 has no upgradable car body |

- **FH2's unknown i32 is very likely "receives rain".** It is the field FH2's model version 15 added, FH2 was the
  first of the games with rain, and it is Motorsport's receives-rain flag for 89 % of the paired models. The
  research notes call it `HorizonUnkV15`. Where the two differ, Motorsport says rain and FH2 doesn't on 2,114 models,
  and the other way on 73.
- **Both models of each `__SLOD` pair are kept**, with the flags the game gave them: the `__SLOD` one 1, the one
  beside it without that bit (126, 62, 30...). 31,148 `__SLOD` models go through. **FH2 does this itself**: 257 of
  its own cars have `__SLOD` models, 926 in all (hood liners, trunk and engine bays, door jambs, a few bodies and
  windows), each with flags 1 in the carbin beside a model of the same name with 62 or 126, the same matrix and the
  same draw groups. Most FH2 parts are one model with every LOD (127); this game splits every part the way FH2
  splits a few. Bit 0 is the showroom LOD (Forzavista and the menus), bits 1 to 6 the driving LODs, so a `__SLOD`
  model is what FH2 draws up close in the showroom and its partner everything else.
- **Left as the game has them:** bones and bone indices (they must match the skeleton the carbin names), matrices,
  receives impact, splatter, damage, dirt, oil and rubber (the same as FH2's on 72 % of pairs; but see below for
  the inside window panes), the break amount,
  droppable parts, the GUIDs, material overrides, and every path. The paths still say the Forza Motorsport car and
  its `__SLOD` files; renaming them for a pack car is the importer's job, as for FH6.
- **Inside window panes take damage only** (`carbin.inside_glass()`, called by `own_carbin()`, 2026-12-09). The
  Chevron B16 kept this game's values on its four inside panes (`glassFint`, `glassLFint`, `glassRFint`,
  `glassRint`: impact, splatter, damage and dirt), and in game its windscreen showed dark drop-shaped blotches from
  outside. With damage only, as the GT40 it is built on has them, they were gone. Over the 355 builds on their
  own carbin, 340 change. The base car's own values are not copied: they differ widely, and some would add
  splatter. A pack on the base car's carbin keeps that car's panes, as FH2 has them.
- **Each mesh is drawn in the render bucket FH2's cars give its material** (`fh2_buckets.py`, called by
  `fh6_model.convert()`, 2026-12-09). Byte 8 of an FH2 Mesh is its bucket: 0x11 opaque, 0x38 alpha-tested, 0x1c
  blended glass, 0x3c lit lamp glass. It was copied from this game's model. The M3-GTR's rear window defrost lines
  kept 0x38, where every FH2 car has 0x1c, and in game they were seen only from inside. Lamp glass came as 0x1c
  (FH2 0x3c) and alpha chrome as 0x11 (FH2 0x38), in FH6 packs too. `fh2_buckets.json` counts the buckets of every
  library material over the 354 stock cars (2,554 materials; 73 have more than one, car paint among them). A mesh
  keeps its bucket where FH2's cars use it with that material too, and otherwise takes their most common one. A
  car's own materials keep theirs. Rebuild the table with `python tools/fh2_buckets.py build <FH2 cars folder>`.
- **A converted file to look at:** `fm-probe\out\POR_911GT3RS_23.fh2.carbin` (81,523 bytes
  from 105,149). `scripts\conv_check.py` there makes the counts above.

## The models, `__SLOD` files and all

`fh6_model.py` converts this game's models, the `__SLOD` ones too (2026-12-04). Not in game yet.

**What already worked.** `convert()` made an FH2 model of a `__SLOD` file as it stood, because FH6 has a few and
the importer already had them in hand. Of the GT3 RS's 165 models, 161 convert with the plain material map: 62 of
its 63 `__SLOD` files and 99 of the 102 others. Each converted model's meshes carry the LOD flags the
carbin gives the model (a `__SLOD` one's all 1; `hood_a`'s 2, 4, 8, 16, 32 and 64 for the carbin's 126). The four
that stop want a stand-in material chosen (`--material`), which the importer does: the gauge cluster, the EU plate,
and the rear side-marker glass with its `__SLOD`.

**What was wrong, and is mended** (the earlier file is `fh6_model.py.before-20261204-slod`):

- **A model with showroom meshes only read as empty.** The converter's measuring code looks at "LOD0's meshes"
  (flag 2), and a `__SLOD` model has none. So `texcoords()` gave no UVs for all 62 converted `__SLOD` models,
  `ao_like()` refused one as its donor, `steering_geometry()` found no wheel in one, and `glass_uv()` found no glass
  to copy the pane's projection from when the base car's part was itself a `__SLOD` (FH2 has those: the Capri's
  `glassR_a__SLOD`), so the glass kept no TEXCOORD4. They now take the model's most detailed meshes: LOD0's, or the
  showroom's when it has no LOD0 (`top_lod()`).
- **`merge` could not join these models.** FH2's own models and this game's keep the position-only vertex layout
  of their shadow meshes last, with Id -1, and the meshes name it by its place; FH6's number every layout, and
  `merge()` went by the number. It now keeps FH2's arrangement: new layouts go in before the Id -1 one, which stays
  last. `merge` is how the importer puts a `__SLOD` into its partner when the base car has no place for it, and a
  grille into its bumper, so any import from this game would have stopped there. The GT3 RS's body, hood and
  windscreen each join with their `__SLOD` into one model with every LOD (flags 1 to 64).

**What was checked.**

| | Result |
|---|---|
| FH6's GT3 RS, 76 models converted before and after | the same bytes |
| FH6's `trunkBay_a` and its `__SLOD` joined, before and after | the same bytes |
| This game's GT3 RS, 161 models converted before and after | the same bytes |
| What the measuring code reads of them | the same, but for the models with showroom meshes only, which now read: FH6's five `__SLOD` and its pedals, this game's 62 `__SLOD` and two seat belts |
| A `__SLOD` window on FH2's `__SLOD` window | TEXCOORD4 and TANGENT4 made, with the same projection as on the main one |
| Two cars FH6 hasn't got, every model the carbin names: `CAD_01_VLMDh_23` (LMDh), `bmw_96_m4gt3_23` (GT3) | 142 of 148 and 153 of 158 convert, 60 of 62 and 63 of 65 of their `__SLOD` files among them; all 11 that stop want a stand-in material (the livery's see-through paint has none in the map) |
| Structure of each converted and joined model (layout Ids, every mesh's layout, buffers, index range, vertex rows) | nothing wrong in 161 + 142 + 153 + 76 + 6, by a check that FH2's own 282 models of three cars pass |

The check is `scripts\model_check.py` in `fm-probe`; `convert_all.py` there puts every model a
carbin names through `convert()`, each onto the base car's part of the same path (the Cayman GTS's, for all three
cars: a test of the converter, not a choice of base car). The LMDh keeps its body under
`scene\_library\Scene\cad_vlmdh_001\`, which its three liveries' cars share, each in its own zip.

**With both models of a pair kept in the carbin** (`fm_to_fh2()`), each file converts to its own FH2 modelbin and
nothing is joined. The importer's plan now says so (below).

## The plan: every `__SLOD` in a place of its own

`fh6_car.py`'s `plan()` gives each `__SLOD` model a place of its own (2026-12-04). Not in game yet.

| Where the `__SLOD` is | Its place in the plan |
|---|---|
| The base car has a `__SLOD` of that name | That one, as before: a part of its own (`trunkBay_a__SLOD <- trunkBay_a__SLOD`) |
| It would have gone into another model's part (its own model's, or the one it was merged into) | A new list, `slod_models`: the model, the base part it is made on (its materials, textures and AO map come from that part), the part's options, and the model it came after there |
| It is a corner part's (a wheel's) | Stays in its model's part: the base car's carbin draws corner parts, whichever carbin the pack has |
| The source car has no driving model for it and the base car has that model | Stays the base model's replacement, drawn at every LOD (`@all-lods`), as before |

What the build does with `slod_models` depends on the pack's carbin, because a place needs a carbin entry:

- **The car's own carbin** (`--carbin fh6`, and every mod car): `Model.slod_parts()` converts each one on its own, at
  its own path, and `own_carbin()` draws it by the entry the source carbin has for it. The build already made these
  files one by one, so the pack is the same as before: FH6's GT3 RS built both ways gives 822 files with the same
  bytes, all but `plan.json` and `report.txt`.
- **The base car's carbin** (the default): that carbin has no entry for a new file, so `plan_parts()` puts each
  `__SLOD` back into the part it is made on, where it is merged as before. `show_plan()` prints the plan that way.

A `__SLOD` also follows its own model now. Before, where the base car had no part of that name, the `__SLOD` looked
for a place by its own name, apart from its model. In FH6 that went wrong for nine models on seven cars: the 961's
front wheel's showroom mesh went into the rear wheel's part while the front wheel itself was left out, and four
door jambs and door cards went into another door's part than their model. Those four now go with their model, and
the five whose model has no place are left out with it.

**Checked.**

| | Result |
|---|---|
| All 705 FH6 cars planned before and after, as the base car's carbin builds them | 698 the same in every field and in the printed plan; the 7 that differ are the cars above |
| Where FH6's `__SLOD` models are in the plans now | 2,800 in places of their own, 1,377 in the base car's own `__SLOD` places, 398 body kit models (already on their own), 105 standing in for the base model at every LOD, 1 alone in another model's part, 32 in a corner part, 207 not converted |
| FH6's GT3 RS built with its own carbin, before and after | the same bytes, as above |
| This game's GT3 RS planned as a mod car (its zip repacked as a plain zip) on FH2's 911 GT3 RS | 58 `__SLOD` in places of their own, 3 in the base car's `__SLOD` places, the wheel's in the wheel's part, 1 not converted (another model has its place); with the base car's carbin the printed plan is the same as before |

That last row is the first time `plan()` has run on a car from this game. It works because a mod car may have
models in the older format; the car is still planned with FH6's database rows for the car of the same name, and
nothing was built from it.

**Not done.** With the base car's carbin a `__SLOD` still has no file of its own: it would need entries added to
that carbin (as `kit_carbin()` adds a kit's), which is not written. The front wheel's `__SLOD` goes into one wheel
part only, where the wheel model itself is used at several corners.

## Measuring `__SLOD` models

Two of the importer's measures looked at LOD0 meshes only, so a model with showroom meshes only gave them nothing.
Both now take a model's most detailed meshes: LOD0's, or the showroom LOD's where it has no LOD0 (2026-12-04).

- **`kit_offset()`** (how far the base car's kept body kits move to sit on the new body). With a showroom-only
  model in the part's place it returned nothing, so the kits were not moved. It now measures it: this game's GT3 RS
  bumpers, bonnet, body and boot lid give the same offset from their `__SLOD` as from their driving model, to
  0.2 mm. On a build's ordinary models its results are unchanged.
- **`bodywork_width()`** (how wide the painted bodywork is at the wheels, for a mod car's track). Three changes:
  - it reads `..._a__SLOD` models as well as `..._a` ones;
  - a showroom mesh counts only when it is on the body's own bone. A bonnet liner, boot liner or door jamb is
    stored in its hinge's frame, not the car's: the '70 Super Bee's `hoodLiner_a__SLOD` reaches 1.1 m below the car
    and, counted, made the car 5 cm narrower;
  - **it could not measure this game's cars at all.** A Mesh 1.8 keeps its material number first, and the function
    read FH6's place for it, so no mesh counted as painted. With that mended, this game's GT3 RS measures 1.8849 m
    front and 1.9011 m rear, the same as FH6's GT3 RS to the tenth of a millimetre.

**Checked on all 705 FH6 cars.** 691 measure as before. 14 change, by 0.1 mm to 2.4 cm for eleven of them, and more
for three: the RS4 '06's rear by 5.6 cm, the F40's rear by 8.1 cm and its front from a wrong 0.14 m to 1.66 m, and
the RZR's rear by 13 cm. The cause each time is painted showroom-only bodywork on the body's bone (boot and engine
bays, a door jamb) that was not counted before. The 35 cars that gave no width before still give none.

**Hinged panels, mended the same day.** `bodywork_width()` counted every mesh as if it were in the car's frame. A
mesh is in its bone's frame: the body's bone is the car's, but a bonnet, a door and a boot lid are stored around
their hinge. So 67 FH6 cars measured over 2.3 m wide (the Golf R '22's bonnet gave 3.03 m), and `track_wider()`
only hid the worst of it by throwing out differences over 60 cm. Each mesh is now placed by its bone, from the
skeleton every model carries, and the rule about the body's bone above is gone: a liner placed by its hinge sits
inside the car.

| Checked on all 705 FH6 cars | Before | After |
|---|---|---|
| Cars measuring over 2.3 m | 67 | 10, all trucks: dually pick-ups, trophy trucks, the Unimog, and the F-150 '83 Forza Edition (2.39 m against FH6's 1.99 m; it is that wide, see below) |
| Widest of front and rear within 3 cm of FH6's own body width (`Data_CarBody.Width`, 670 cars) | 395 | 470 |
| Within 6 cm of it | 494 | 565 |
| More than 20 cm from it | 104 | 35 |
| Cars with no width | 35 | 35 |

420 cars' widths change, half of them by under 1.8 cm: doors now count where they are, and the height the measure
cuts at (0.6 of the painted bodywork's height) is the car's own, where a bonnet in its hinge's frame used to drag
it down. 75 cars came within 6 cm of FH6's width and 4 went out of it (looked into below).

**The F-150 '83 Forza Edition and the four that went out, looked into.** None is a fault of the placing; two are
things the measure should leave out and does not.

| Car | Measures (front, rear) | FH6 says | What it is |
|---|---|---|---|
| F-150 '83 Forza Edition | 2.39, 1.96 m | Width 1.993 m (the plain F-150's, to the millimetre); outer track 2.465, 2.385 m (the plain one's: 1.885, 1.905 m) | The truck is that wide: its stock body has `fenderscustom_a`, wide front arches. FH6's width was never changed from the plain truck's. The rear is the one that is wrong, and too narrow: the wide rear is `bodycustom_b`, and only `..._a` models are measured. |
| Jeep Trailcat | 1.86, 1.88 m (before: 2.17, 1.88) | Width 2.14 m; outer track 2.08, 2.07 m | The old 2.17 m was the tailgate, which is hinged at its side (bone at x 0.54), measured around its hinge: near FH6's number by chance. The paint does stop at 1.88 m; the tyres stand outside it. |
| Honda Acty, and the Jobs one | 1.64, 1.41 m (before: 1.41, 1.41) | Width 1.395 m | `fenders_a` is the wide arches of a body upgrade (the carbin has it in body 3865200 only, level 1, not stock). They hang on the door bones, so unplaced they sat at the middle of the car and did not count. Placed, they are where the game draws them, but the stock car does not have them. |
| Ferrari 488 GTB | 2.04, 1.95 m (before: 1.94, 1.95) | Width 1.953 m | The mirrors' feet. They are meshes of `doorlf_a`, on the door bones, in a material named `carPaint|mirrorbasel_a`; mirrors are left out by the model's name, and these are not in a model of their own. (Not the door handles, as first written here.) |

Two mends were tried on all 705 cars in scratch (`widths_try.py`, results `out/try2-all.json`), and then both were
put into `bodywork_width()` (backup `fh6_car.py.before-20261204-stockwidth`; the carbin reading is the new
`stock_car_models()`, beside the older `stock_models()`, which reads FH2's carbins by `stock` alone):

- **Measure the stock car's parts, by the car's own carbin** in place of "every `..._a` model": its fixed parts and,
  of each upgradable part, the upgrade with `stock` and `parent_stock` both set (every upgradable part of every FH6
  car has exactly one; `stock` alone is also set on the stock bumpers of a wide body). 13 cars change. The Acty
  comes back to 1.41 m, the F-150's rear becomes 2.36 m, the traffic bus gets a width near its own (2.54 m, from
  1.54), the ATS-V loses a wide kit (2.03 to 1.79, 1.83 m). Four move away from FH6's width and are wide on
  purpose or unexplained: the Sprinter Forza Edition and the GT86 of the stories have a wide stock body and FH6's
  outer track agrees (1.75 m and 1.88 m against the plain cars' 1.57 m and 1.74 m); the Hongguang S Forza Edition
  and the Top Gear S2000 come out wider with the same track as the plain cars (looked into below). In the trial one
  car lost its width, the KTM X-Bow GT4: its only car paint is in `...livery_a` models, which its carbin does not
  name at all. So in the importer a model the carbin does not name is still measured by its name (`..._a`), as is
  every model of a zip with no carbin that reads, and the KTM keeps its width.
- **Leave out car paint whose material names a mirror, wing, wheel or spoiler**, as models of those names are. 3
  cars change: the 488 (1.945 m), the XTS limousine (1.89 to 1.85 m, FH6: 1.852) and the 512 S's rear by 4 mm.

With both in the importer 15 of the 705 cars measure differently and the other 690 the same. Against FH6's width
the count hardly moves (within 3 cm: 472 of 670, from 470; within 6 cm: 566, from 565; over 20 cm: 34, from 35),
since the gains are a few cars and FH6's width is not right for cars with a wide stock body. Eleven cars now
measure over 2.3 m: the ten trucks and the traffic bus. Forza Motorsport's GT3 RS still measures 1.8849 m and
1.9016 m. Not tried on a mod car, and nothing in game.

**The Hongguang S Forza Edition and the Top Gear S2000, looked into.**

- **Hongguang S Forza Edition (1.89, 1.89 m; FH6's width 1.68 m): right.** Its carbin has the wide kit
  (`body_wide`, `fenders_wide`, `doorlr_wide`, `bumperf_wide`, `bumperr_wide`) in its fixed parts, so the stock car
  is drawn with it; on the plain Hongguang S the same models are a body upgrade (3548100, not stock). FH6's
  database has one body row for the Forza Edition, with the plain car's width and track; the plain car's own wide
  body has a row with width 1.959 m and outer track 1.935 m, 1.92 m. (A body's row in `Data_CarBody` is the car's
  Id times 1000 plus the body's number; the join used above reads the first one only.)
- **Top Gear S2000 (1.67, 1.81 m; FH6's width 1.75 m; the plain S2000 measures 1.65, 1.74 m): 7 cm too wide at
  the rear.** What is measured is not paint but a sticker layer. A `...livery...` model is a shell over a panel
  that carries the car's fixed livery: its one mesh's material is named `carpaint` but is
  `livery_sticker.materialbin`. This car has one shell for the body, `bodylivery_g`, made on its wide body
  (`body_g`) and named by the carbin for both bodies, so the stock car draws it too; it stands up to 7 cm off the
  stock body at the rear arches and sills (where the sticker is clear, one supposes: not checked in the game). It
  was not measured before the stock rule, being a `_g` model.
- **Leaving every sticker shell out was tried and is worse** (`widths_try3.py`, `out/try3-all.json`): 157 cars
  have such shells among the measured models and 42 widths change. The S2000 comes right (1.65, 1.74 m), but five
  cars lose their width, whose only "car paint" is their stickers (the X-Bow GT4, whose body is carbon fibre; the
  330 P4, the M-Sport Fiesta, the Zonda R, the Penhall Cholla), and others move away from FH6's width (the Formula
  Drift Mustang 2.06 to 1.94 m against 2.10; the Sabre 1.93 to 1.81 m against 1.975; the #269 240Z 1.99 to 1.89 m against 2.007).
  On the body it is made for, a shell stands in for bodywork that has no paint of its own. So the importer is left
  as it is, and the Top Gear S2000 is a known wrong one.

**The 35 cars that give no width, looked into.** Three causes, none of them the car having no paint.

| Cars | Why there is no width |
|---|---|
| 21: Bel Air '57, Corvette '67, Impala SS '64, Monte Carlo '88, Camaro 1LE '18 and ZL1 '17, Charger Daytona '69, Challenger SRT '22, Demon '18, GT40 #2 '66, Mustang GT '24, SVT Cobra R '93, Shelby GT350R '16, M3 GTS '10, M4 GTS '16, Trackhawk '18, MX-5 '16, BRZ '13, WRX STI '15, 787B #55, Exocet | Their bodywork is in the zip's own library, `scene/_library/scene/<name>_Alt_001/scene/exterior/...`, and the measure only reads `scene/exterior/...`. Seven of the zips have no model at all under `scene/exterior`; the others have a number plate, a bumper or a few panels there, so the paint found is all ahead of the middle or all behind it. The carbin names the library models like any other. 79 of the 705 cars keep some measured model there. |
| 12 traffic cars (Acty, Honda e, Wrangler, Mazdaspeed3, G65, Galant VR-4, Pajero, Stagea, Legacy B4, WRX, the box truck and the flatbed) | Their paint is `trafficcarpaint.materialbin`, in materials named `TrafficCarpaint`, `car_paint`, `Body_Paint_Change` or `Car_Paint_Secondary`: none begins `carpaint`. |
| 2: Zonda Cinque, WRX STI '11 | Ordinary `carpaint.materialbin`, named `car_paint` and `car_paint2` on the Zonda and `paint` on the Subaru. |

Two mends were tried on all 705 cars in scratch (`widths_try4.py`, `out/try4-all.json`), and then both were put
into `bodywork_width()` (backup `fh6_car.py.before-20261204-libwidth`). With them every one of the 705 cars has a
width, the same as the trial's for each; 96 cars measure differently from before, 35 of them for the first time.
Thirteen now measure over 2.3 m (the ten trucks, the bus, and the box and flatbed traffic trucks at 2.37 m).
Forza Motorsport's GT3 RS still measures 1.8849 m and 1.9016 m. Not tried on a mod car, and nothing in game.

- **Measure the library's exterior models too** (same rules: the stock car's by the carbin, not mirrors, wings,
  wheels). All 21 get a width, 20 of them within 8 cm of FH6's (16 within 3 cm); the Exocet gets 1.38 m against
  1.867 m, being a tube frame with a few painted panels. 53 cars change in all. Of the 32 that
  had a width already, 12 come nearer FH6's by over 5 mm (the 2CV from 1.02 m to 1.50 m against 1.478; the M-Sport
  Fiesta from 1.76 m to 1.88 m against 1.875) and 4 move away: the Top Gear S2000 (rear 1.81 to 1.89 m, not looked
  into), the 330 P4 (1.78 to 1.88 m against 1.81) and two 911s by under 1 cm.
- **Count a material as car paint by its file too** (`carpaint*.materialbin`, `trafficcarpaint.materialbin`),
  whatever its name. The other 14 get a width and no car is left without one. Of the traffic cars, 5 are within
  5 cm of FH6's width and 7 are not: the G65 (front 2.05 m against 1.855), the Galant (front 1.83 m against 1.694)
  and three others are too wide at the front only, which looks like their mirrors (a traffic car's body is one model;
  not checked), and the two trucks are 13 cm under. 31 other cars change: 13 nearer by over 5 mm (the '70
  Chevelle from 0.68 m to 1.88 m against 1.93; the F40 from 1.87 m to 1.96 m against 1.97; the Atom's rear becomes
  1.78 m but its front stays 0.19 m) and 6 farther (the XJ-S Forza Edition 1.88 to 1.92 m against 1.793, the
  Golf R '10's rear 1.77 to 1.81 m against 1.786, four by 2 cm or less).

**The Top Gear S2000 and the traffic cars' fronts, looked into** (after the library and file mends; trials in
`widths_try5.py`, `out/try5-all.json`, what makes each width in `widest.py`; the importer is not changed).

- **Top Gear S2000 (rear 1.89 m; the plain S2000 1.75 m; FH6's width 1.75 m): the same sticker shell as before,
  `bodylivery_g`**, nothing from the library. More of it counts now: the library's models raised the top of the
  car's paint from 0.74 m to 1.10 m, so the cut rose from 0.43 m to 0.65 m, and the shell is widest (1.89 m) at
  0.54 m, over the rear arch.
  - Tried: leave out a sticker shell `<part>livery_<x>` (material file `livery_sticker.materialbin`) when the
    carbin names its own model `<part>_<x>` and the stock car does not draw it. On all 705 cars that changes this
    one car only (three shells: `bodylivery_g`, `bumperflivery_g`, `fenderslivery_g`), to 1.6556 m and 1.7452 m,
    the plain S2000's own numbers.
  - That rule is now in `bodywork_width()` (backup `fh6_car.py.before-20261204-shellwidth`). Measured again, the
    other 704 cars are as they were and the Top Gear S2000 is 1.6556 m, 1.7452 m. The lower cut is not applied.
- **Traffic cars' fronts: their mirrors.** A traffic car's body is one model, `trafficbody_a`, with all its paint
  in one mesh on the root bone, mirrors and all, so nothing can leave them out by name. Taken in ten bands of
  height, the front's width jumps in the bands under the cut: the G65 is 1.89 m up to 0.81 m and 2.05 m from there
  to 1.13 m (cut 0.97 m), at 0.61 m ahead of the middle, where its indicator repeaters also are; the Galant, the
  Stagea and the WRX show the same step at 0.46 m to 0.59 m ahead of the middle. The Wrangler's step (1.61 m to
  1.95 m, from 0.76 m to 1.15 m up) is at 0.09 m to 0.24 m ahead of the middle, and is its mirrors too (looked
  into below). The cut at 0.6 of the
  paint's height does not clear a mirror when the paint starts at the sills: mirrors sit at 0.5 to 0.7 of it.
  - Tried: a lower cut, on all 705 cars.

    | Cut | Cars that change (by over 1 cm) | Nearer FH6's width, farther | Within 3 cm, 6 cm of it |
    |---|---|---|---|
    | 0.60 (now) | | | 500, 596 |
    | 0.55 | 76 (15) | 9, 6 | 505, 601 |
    | 0.50 | 177 (43) | 24, 29 | 505, 603 |
    | 0.45 | 294 (98) | 47, 59 | 504, 603 |

    At 0.55 the G65 (1.89 m), the Galant (1.71 m), the Stagea (1.75 m) and the WRX (1.80 m) come right, and so do
    the 488 Pista's front (2.04 to 1.94 m against 1.976) and the '96 Impala SS's (2.01 to 1.97 m against 1.969);
    the Wrangler becomes 1.75 m, still a part of its mirrors' arms (its paint is 1.61 m wide, see below), and
    the taxi still wants 0.50. The six that move away are
    open cars and buggies whose paint is low and little (the Manx by 3 cm, the RZR's rear by 6 cm, the 512 S by
    1.5 cm). From 0.50 down more cars move away than come nearer.

**The traffic Wrangler's step and the Ariel Atom's front, looked into** (pictures of the measured paint:
`out/view-wrangler-traffic.png`, `out/view-atom.png`, made by `view2.py`; nothing changed in the importer).

- **Traffic Wrangler (front 1.95 m): its mirrors, like the other four.** They are two lumps a side, the housing
  and its arm, 0.85 m to 1.05 m up and 0.09 m to 0.24 m ahead of the middle: a Wrangler's windscreen and doors sit
  that far back behind its long bonnet, which is why the place looked wrong for a mirror. Under them the paint is
  1.61 m wide, as the plain Wrangler measures (1.6146 m, 1.6609 m): the arches are unpainted plastic, and FH6's
  1.872 m is across those. The traffic car's rear (1.86 m) is its painted bumper ends, which the plain car has in
  black.
- **Ariel Atom (front 0.19 m, rear 1.78 m; FH6's width 1.849 m): true, there is nothing else to measure.** The
  car is a bare tube frame (`paintedmetal.materialbin`, not car paint). Its car paint is the nose cone, 0.19 m wide
  and the only paint ahead of the middle; a cowl at the roll hoop, above the cut; two low side panels behind the
  middle (`body_a`, 1.78 m across, the rear's width); a filler cap; and two labels (`carpaint_livery`, of
  `label_ch1.materialbin`, 7 cm wide).
- **It is one of a kind of car, not a fault.** 21 of the 705 cars have an end measured under 0.85 of FH6's outer
  track there, 11 under 0.7: the Atom (0.11), the #269 Minicab's rear (0.59 m against a track of 1.525 m; two
  dampers, see below), the two Sierra cars (700R, RX3), the BAC Mono, the Nomad, and the buggies and trophy trucks. On these the
  wheels stand outside the paint, so the paint says little about where the wheels are. `track_wider()` only uses
  the difference between a mod car and the game's car it replaces, and drops one over 60 cm, so an ordinary car put
  in the Atom's place gets no track change; a mod much like the Atom would get its nose cones compared. A guard
  (no change at an end where the game's car measures far inside its own outer track) is possible and was not made.

**The #269 Minicab's rear, looked into** (picture of the measured paint: `out/view-minicab.png`; scripts
`all_parts.py`, `mesh_mats.py`, `widths_try6.py`, `widths_try7.py`, `try7_truth.py`; results `out/try6-all.json`,
`out/try8-all.json`). **Both mends are now in `bodywork_width()`** (backup
`fh6_car.py.before-20261204-stickerwidth`): the suspension's models are left out, and a material of
`livery_sticker.materialbin` counts whatever its name, but for one of another name in a bumper's model. All 705
cars measure as the "Both" trial did (`out/widths-f.json`); 16 changed from before, every car still gives a width,
and this game's GT3 RS and FH6's still both measure 1.8849 m and 1.9016 m.

- **Its rear (0.59 m) is two rear dampers, not bodywork.** The car is a time-attack kei truck: only the cab is
  painted (1.40 m wide, all ahead of the middle), and everything wide is bare carbon fibre: the
  arches and sills in `body_a` (1.58 m ahead, 1.61 m behind), the doors' lower halves, the skirts (1.62 m) and the
  load bed (`trunk_a`, 1.53 m). Behind the middle the only material named car paint is `CarPaint_secondary` in
  `suspension/suspension_a`, the anodised bodies of two dampers (`anodizedmetal_ch1.materialbin`), 0.59 m apart.
  FH6 has the car 1.6 m wide, with outer tracks of 1.565 m and 1.525 m, so the front (1.40 m) is 0.2 m short too.
- **Its bodywork does have a measurable skin: the sticker layers.** Each carbon panel has a `...livery_a` shell of
  `livery_sticker.materialbin`, but named `Livery_sticker`, not `carpaint` as on the cars looked at before, so
  `is_paint()` passes them by. 153 of the 705 cars have sticker materials of other names. Counted, the Minicab
  measures 1.6151 m and 1.6075 m.
- **Tried and thrown out: the file decides.** Taking a material named car paint only when its file is a car
  paint's (the dampers' is not) changes 29 cars and loses four their width: 301 cars have materials named car paint
  of another file, and on many that is the bodywork (the Sesto Elemento's and the Exige time-attack car's is
  `carbonfiber.materialbin` named `carPaint`, the RX-3 Forza Edition's wide kit is `plastic.materialbin`).
- **Tried: without the suspension folder.** Four cars change. The Minicab gives no width (no paint behind the
  middle is the truth). The Speedtail's front goes from 1.9535 m to 1.9456 m (1.943 m in FH6): its `suspension_a`
  has a metal of `carpaint_secondary.materialbin`. The #25 Ultra4 Bronco goes from 1.59 m and 1.61 m to 1.42 m and
  1.42 m (parts of its suspension are named `carPaint_secondary`; its wheels are 2.38 m and 2.25 m apart either way).
  The Maverick's front moves 3 mm.
- **Tried: sticker layers of any name.** 20 cars change, six by over a centimetre. Three of those are time-attack
  splitters, in the front bumper's shell: the #19 CRX's front goes from 1.847 m (FH6's width exactly) to 2.47 m, the
  #36 Silvia's from 1.80 m to 2.11 m and the #46 Datsun 1600's to 1.95 m (FH6 counts the last two's splitters in
  its width, but their wheels are 1.82 m and 1.68 m apart). Without the bumpers' stickers 14 cars change and none
  moves away:

    | All 705 cars | Now | Without suspension | Stickers, not bumpers' | Both |
    |---|---|---|---|---|
    | Cars with no width | 0 | 1 | 0 | 0 |
    | Within 3 cm of FH6's width | 501 | 501 | 502 | 502 |
    | More than 20 cm off | 31 | 31 | 29 | 30 |
    | Ends from 5 cm inside to 10 cm outside their outer track (of 1,410; 1,408 without suspension) | 1,177 | 1,177 | 1,180 | 1,180 |
    | Ends over 10 cm inside it | 68 | 66 | 64 | 64 |
    | Ends over 25 cm outside it | 12 | 12 | 12 | 12 |

    With both, 16 cars change, five by over a centimetre: the Minicab (1.6151 m, 1.6075 m), the #46 Datsun 1600
    (1.54 m, 1.57 m to 1.93 m, 1.71 m: its arch flares' shell and its skirts'; its rear track is 1.73 m), the Mini
    JCW GP '13's rear (1.589 m to 1.615 m; track 1.665 m), the Zonda Cinque's rear (2.043 m to 2.054 m; 2.055 m in
    FH6) and the Ultra4 Bronco, the one that moves away from FH6's width (1.755 m).
- **What it matters to.** Little as things stand: a mod put in the Minicab's place gets no track change at either
  end, since the rear's difference is over `track_wider()`'s 60 cm.

| Against FH6's width | Now | Library | Library and file |
|---|---|---|---|
| Cars with no width | 35 | 14 | 0 |
| Within 3 cm | 472 of 670 | 490 of 691 | 500 of 705 |
| Within 6 cm | 566 | 585 | 596 |
| More than 20 cm off | 34 | 34 | 31 |

The Golf R '22 now measures 1.78 m front and 1.79 m rear (the car is 1.79 m wide). This game's GT3 RS and FH6's
both measure 1.8849 m and 1.9016 m.

**The '70 Chevelle's 0.68 m, looked into: an old number, mended since.** It was the car's stripes. Its paint is
named `car_paint` (of `carpaint.materialbin`), so before paint was known by its file the only materials whose name
began with `carpaint` were the bonnet's and boot lid's stripes (`carpaint_secondary` in `hoodcustomlivery_a`,
`carpaint_livery` in `bodylivery_a` and `trunklivery_a`), 0.68 m and 0.73 m wide. Since the file rule it measures
1.8522 m and 1.8837 m, the arches. FH6 says 1.93 m, which nothing in the model reaches: the chrome arch trims are
1.87 m and 1.90 m across and the door mirror 1.91 m.

30 cars are still more than 20 cm from FH6's width (`far_off.py` on `out/widths-f.json`):

- 18 whose wheels stand outside their paint, 24 cm to 104 cm under: the buggies, trophy trucks and open cars (the
  Class 10 and Class 1 buggies, Funco F9, the Sierra 700R, RX3 and Alpha, the #4422 Jeep, Hammerhead, DeBerti
  Wrangler, Cholla, Nomad, Exocet, Ultra4 Bronco, Class 5 Bug, BAC Mono, Maverick, Bronco R, Manx).
- 7 trucks and off-roaders, 21 cm to 28 cm under, each looked at (`all_parts.py`) and none a fault of the measure:
    - **Unpainted arch flares:** the Wrangler (above); the Gladiator (paint 1.67 m and 1.73 m; plastic flares
      1.92 m and 1.94 m; FH6 1.968 m); the G63 6x6 (paint 1.88 m; carbon fibre flares 2.11 m and 2.12 m; FH6
      2.159 m).
    - **Wheels outside the body:** the Trailcat. Its arches are what is measured (1.86 m and 1.88 m, of
      `paintedmetal.materialbin` named `carPaint_secondary`) and only its mirrors (2.00 m) are wider, but its outer
      tracks are 2.083 m and 2.07 m and FH6's 2.14 m is across its tyres.
    - **FH6's width is across the mirrors:** the two F-450s (paint 2.16 m at the front and 2.43 m across the twin
      rear wheels' arches, nothing wider but the towing mirrors at 2.72 m; FH6 2.69 m, outer tracks 2.17 m and
      2.347 m) and the traffic bus (paint 2.54 m and 2.56 m, its body's sides; mirrors 2.81 m; FH6 2.821 m).
- The #36 Silvia, 30 cm under: FH6 counts its splitter (its wheels are 1.82 m apart, its arches measure 1.80 m).
- 4 wider than FH6 says, whose row there is the plain or the road car's: the RX-3 Forza Edition (+21 cm; its
  outer tracks are 1.78 m and 1.81 m, as measured), the Hongguang S Forza Edition (+22 cm) and the F-150 '83
  Forza Edition (+39 cm), both above, and the Tipo 33/2 (+22 cm at the rear: the arches of its engine cover are
  1.92 m to 1.98 m across in the model, `out/view-tipo332.png`; FH6 says 1.76 m with a rear track of 1.81 m).

**The F-450 Forza Edition's paint under the car, looked into** (picture `out/view-f450fe-undercarriage.png`;
scripts `widths_try9.py`, `try9_truth.py`; results `out/try9-all.json`; nothing changed in the importer).

- **What it is.** Not a frame: four small brackets with links, two a side on the chassis rails under the cab
  (1.13 m apart, between 0.8 m ahead of the middle and 0.8 m behind it), pointing down and fore and aft, by the
  look of them the lift kit's link mounts. They are in `chassis/undercarriage_a`, in the truck's second colour
  (`carPaint_Secondary` and `carPaint_Secondary_CH1`, of `carpaint_secondary.materialbin`), and reach 0.41 m
  under the body's lowest paint. The plain F-450's undercarriage has no paint.
- **What it does.** It lowers the cut from 0.96 m to 0.80 m and changes nothing else: the Forza Edition measures
  2.1567 m and 2.4344 m, as the plain truck does. Its mirrors start at 0.96 m, above both cuts.
- **No other car is like it.** 118 of the 705 cars have paint in a `chassis` model and 459 in an `engine` one
  (engine bays). Left out, the chassis' paint moves the cut on 23 cars, by over 2 cm on 11 and by over 10 cm on
  three: this truck, and the two traffic lorries.
- **Tried: without the chassis models, and without the engine's.** Not worth having. Without the chassis the '96
  Impala SS's front moves 1.4 mm, and the traffic box lorry and flatbed lose their width: the 2.37 m at their
  rear is their chassis model's paint, and without it one end has none. Without the engine models one car changes, the RZR Pro XP's
  rear, 1.526 m to 1.542 m. The counts against FH6's width (502 within 3 cm, 30 over 20 cm) stay as they are in
  both.

**Tried on mod cars** (the three on this PC, each against the game's car it replaces; `mod_widths.py`,
`mod_paint.py`, `widths_try10.py`; results `out/mod-widths.json`, `out/try10-all.json`; picture
`out/view-e38-old.png`; nothing changed in the importer).

| Mod | Replaces | Mod measures | Game's car measures | `track_wider()` now | This morning |
|---|---|---|---|---|---|
| M4 GT3 | M4 CS '25 | 2.0511, 2.0558 | 1.8870, 1.8803 | +0.164, +0.175 | +0.163, +0.175 |
| E38 7 Series, the copy imported | M5 '12 | 1.8623, 1.8587 | 1.8872, 1.8558 | -0.025, +0.003 | none |
| E38 7 Series, an older download (0.11) | M5 '12 | 2.0489, 1.8587 | 1.8872, 1.8558 | +0.162, +0.003 | +0.187, +0.016 |
| M3 GTR (both copies) | E46 M3 '05 | no width | 1.7667, 1.7745 | none | none |

- **M4 GT3: as before**, to a millimetre. (Its build takes its track from the mod's own database, not from this.)
- **E38: its next build differs from this morning's.** The game's M5 '12 has its paint named `paint`, so until
  paint was known by its file it was measured at its bumper and sills (1.8624 m, 1.8429 m); it is now measured at
  its arches (1.8872 m; FH6 says 1.89 m). The E38's own arches are 1.8623 m, so its front track now comes in by
  2.5 cm, 12 mm a side, where before it got no change. By the numbers that is right (the M5's front outer track is
  1.877 m, 7 mm outside the E38's arches each side). Not seen in game.
- **The older E38 download: its front is its door mirrors.** That copy has its whole body in `body_a` with the
  mirrors in the same paint mesh, 0.78 m to 0.91 m up and 2.05 m across, just under the cut (0.835 m; its paint
  starts higher, at 0.17 m). It would get its front wheels 8 cm further out a side. The copy imported has no such
  paint. A lower cut does not mend it (the mirrors start at 0.72 m); measuring only near the axles does (tried
  below).
- **M3 GTR: no width, so no track change.** Its body (`trunk/gtr_body_test`) is painted with
  `_fmnext/trafficvehicle/car_paint.materialbin` under the name `car_paint`, which is paint neither by name nor by
  file; only its bumper is of `carpaint.materialbin`, at one end. Counting a file `car_paint....materialbin` as
  paint gives 1.8868 m and 1.9062 m, 12 cm and 13 cm over the game's E46 M3, and changes none of the game's 705
  cars (none uses such a file). **Now in `bodywork_width()`** (backup `fh6_car.py.before-20261204-carpaintfile`):
  `track_wider()` gives the GTR +0.120 m and +0.132 m, the M4 GT3 and the E38 measure as in the table, and all 705
  game cars as before (`out/widths-g.json`). Not seen in game.

**The axle rule, tried** (measure only the paint near each axle; `bones.py`, `axles.py`, `widths_try11.py`,
`try11_truth.py`, `try11_fix.py`, `lib_layouts.py`, `widths_try12.py`; results `out/axles.json`,
`out/try11-all.json`, `out/try11-mods.json`, `out/try12-all.json`; nothing changed in the importer).

- **Where the axles are.** Not in the zip: the hub bones of a car's skeleton (`hubLF`, `hubLR` and so on) are a
  shared template, 1.2719 m ahead and 1.5229 m behind the middle in an M5, an M4 CS and a Honda N600 alike, and
  within 1 cm of FH6's wheelbase in only 156 of 589 cars. The trial takes them from FH6's `Data_CarBody` row of the
  car the zip's carbin is named for: `BottomCenterWheelbasePosZ` plus and minus half of `ModelWheelbase`. For a mod
  that is the row of the car it replaces (or of the mod's own database).
- **The rule.** The importer's paint rule and cut as they are, but only points within a window along the car of
  each axle: 0.25 m, 0.35 m, 0.45 m and 0.6 m either side, and the two middle ones without the cut too.
- **The mods.** The older E38 download's front goes from 2.0489 m (its mirrors) to 1.8623 m at every window, the
  same as the copy imported. The E38's rear goes from 1.8587 m to 1.8478 m (its widest rear paint is mid-car,
  0.24 m behind the middle). The M4 GT3, the M3 GTR and the three game cars they replace measure as now to a
  millimetre.
- **All 705 FH6 cars**, each end against its outer track, and the widest end against FH6's width (with the 13
  library cars below read in full, so "now" here is 3 ends better than the importer's 1180):

| | Ends 5 cm inside to 10 cm outside their track | Over 10 cm inside | Over 15 cm outside | Cars with no width | Cars changed (by over 1 cm) | Widest end within 3 cm of width | Over 20 cm |
|---|---|---|---|---|---|---|---|
| now | 1183 of 1410 | 64 | 62 | 0 | | 503 | 30 |
| 0.25 m | 1171 of 1374 | 69 | 40 | 18 | 461 (225) | 481 | 35 |
| 0.35 m | 1197 of 1398 | 67 | 47 | 6 | 328 (191) | 493 | 34 |
| 0.45 m | 1199 of 1404 | 68 | 49 | 3 | 253 (154) | 501 | 33 |
| 0.6 m | 1196 of 1406 | 69 | 52 | 2 | 214 (127) | 504 | 32 |

  Dropping the cut gains nothing (0.35 m: 1197 of 1402; 0.45 m: 1198 of 1406).
- **Ends that come right and ends that go wrong** (right meaning 5 cm inside to 10 cm outside its track):

| Window | Come right | Go wrong | Right ends that lose their width |
|---|---|---|---|
| 0.35 m | 27 | 11 | 2 (the traffic box lorry and flatbed) |
| 0.45 m | 22 | 4 | 2 (the same) |
| 0.6 m | 17 | 2 | 2 (the same) |

  - Come right at 0.45 m: the traffic G65's front (2.05 m to 1.89 m), the traffic Stagea's (1.82 m to 1.74 m) and
    Galant's (1.83 m to 1.71 m); the time-attack #21 Civic's front (2.06 m to 1.84 m) and #269 240Z's (1.99 m to
    1.84 m); the '96 Impala SS, the Crown Victoria and the 512 TR; and old cars'
    rears by 2 cm to 5 cm (E-type, 250 GT Lusso, 300 SL, D-type, 275 GTS, Thunderbird, Renault 4L).
  - Go wrong at 0.45 m: `NUL_Car_00`'s front (1.82 m to 1.52 m), the #46 Datsun 1600's rear (1.71 m to 1.57 m),
    the Mini JCW Buggy's front (2.11 m to 2.09 m) and the Golf GTI 16V Mk2's front (1.60 m to 1.57 m). At 0.35 m
    also the Zonda R's front (1.87 m to 0.85 m: its body is sticker shells, and only one small piece lies that near
    its axle) and the X-Bow GT4's (1.95 m to 1.31 m).
  - The two traffic lorries have no paint within 0.6 m of either axle (their cab is ahead of the front one), and
    the Manx '23 none within 0.45 m.
  - Buggies and open cars, already far inside their wheels, get narrower still.
- **Found on the way: a second library layout the importer does not read.** 80 cars keep exterior models in
  `scene/_library/scene/<name>/scene/exterior/`, which `bodywork_width()` reads; 13 keep them in
  `scene/_library/scene/<name>/exterior/`, without the inner `scene`, which it does not: the Challenger Hellcat,
  Challenger SRT '22, Charger R/T '69, Demon 170, NSX-R '92, '05 and GT, XKR-S GT, MX-5 '13, McLaren F1 GT, Mini JCW
  GP '13 and WRX STI '04 and '05. The Hellcat's front wings are there, so its front (1.9337 m) is now its doors.
  Read in full, 7 of the 13 measure wider than now, by up to 5 cm (NSX-R '92: 1.7352 m and 1.7775 m to 1.7736 m and
  1.8306 m; NSX-R '05, NSX-R GT's front, XKR-S GT, MX-5 '13, the Mini's rear, the WRX STI '04's rear), and the
  window no longer breaks the Hellcat (its front becomes 1.9095 m, its arches) or takes the width from the NSX-Rs
  and the Mini. The table above has them read in full. The rest of the importer is not caught by it: its
  `LIB_SCENE` pattern only strips the inner `scene` where there is one. **Now mended in `bodywork_width()`** (its
  pattern takes both layouts; backup `fh6_car.py.before-20261204-libflat`; `lib_check.py`, `out/widths-h.json`):
  those 7 cars change and the other 698 measure as before, every car still gives a width, ends 5 cm inside to
  10 cm outside their track go from 1180 to 1183 of 1410, and widest ends within 3 cm of FH6's width from 502 to
  503 (30 still over 20 cm). The four mod zips give `track_wider()` the same answers as in the table above, and
  Forza Motorsport's GT3 RS still measures 1.8849 m and 1.9016 m. Nothing in game.
- **What it comes to.** The window mends what it was meant to (mirrors in the body's paint, splitters, the traffic
  cars' fronts) and costs a little elsewhere; the wider the window, the fewer ends it breaks and the fewer it
  mends. `bodywork_width(car_zip)` has no database to hand, so the axles would have to be passed in from
  `track_wider(cfg, fh6_media)`, and an end with no paint near its axle would need to fall back to the present
  measure. Only mod cars go through `track_wider()`, and of the four mod zips here it changes one that is not the
  copy imported, and the E38's rear by 1 cm.

**The Hellcat's doors, looked into** (`profile.py`, `widths_try13.py`, `try13_truth.py`; results
`out/try13-all.json`, `out/try13-truth.txt`, `out/try13-mods.json`; the mend is at the end of this part).

- **The doors are real bodywork, rightly placed.** The Challenger's sides swell steadily from the front arches to
  the rear haunches: 1.908 m to 1.910 m at the front wings, 1.913 m where the door starts, 1.934 m mid-door, 1.940 m
  to 1.944 m at the haunches, with no step where the wings and the door meet. FH6 says width 1.923 m, outer tracks
  1.9 m.
- **The fault is the measure's "ahead of the middle".** The front is the widest paint anywhere ahead of the middle
  of the car, so on a body that widens toward the back it is the paint just ahead of the middle: the door, 7 cm
  from it, 2.4 cm wider than the arches. The Demon 170 is the same car and reads the same.
- **How common.** 153 of the 705 cars have an end whose widest paint is within 0.3 m of the middle (105 fronts,
  84 rears). For 83 of those 189 ends it is under 1 cm over the paint near the axle, for 59 it is 1 cm to 3 cm, for
  25 it is 3 cm to 6 cm, and for 22 over 6 cm. The largest are buggies and open cars and the traffic Wrangler's
  front; among ordinary cars the Crown Victoria's, 512 TR's, 787B's, Urus's and F-150 Lightning's fronts are 5 cm
  to 7 cm over.
- **Tried: leave the middle of the car out** (measure only paint more than a gap ahead of and behind the middle;
  no database needed). Right meaning 5 cm inside to 10 cm outside the end's outer track:

| Gap either side of the middle | Right ends | Come right | Go wrong | Cars with no width | Cars changed (by over 1 cm) |
|---|---|---|---|---|---|
| none (now) | 1183 of 1410 | | | 0 | |
| 0.3 m | 1189 of 1410 | 6 | 0 | 0 | 153 (63) |
| 0.5 m | 1194 of 1410 | 11 | 0 | 0 | 173 (100) |
| 0.7 m | 1195 of 1408 | 16 | 4 | 1 (the Manx '23) | 206 (129) |

  - At 0.5 m the Hellcat's front is 1.9232 m (1.9131 m at 0.7 m; its arches are 1.9095 m). Come right: the 512
    TR's, Crown Victoria's, Supervan 3's, both 917 LHs' and the traffic Stagea's fronts, the 275 GTS at both ends,
    and the 250 GT Lusso's, D-type's and Renault 4L's rears.
  - At 0.7 m the #46 Datsun 1600's and #269 Minicab's rears and both Peel P50s' fronts go wrong (short cars lose
    their arches).
  - The mods: the M4 GT3, the M3 GTR and the game cars they replace are unchanged at every gap. The E38's rear
    goes from 1.8587 m to 1.8528 m at 0.5 m, so `track_wider()` would give it -0.003 m there where it gives
    +0.003 m now. The older E38 download's mirrors (0.46 m to 0.56 m ahead of the middle) are still caught at 0.5 m
    (2.0112 m) and gone at 0.7 m.
- **Against the axle rule:** the 0.5 m gap mends fewer ends (11 against 17 for the 0.6 m window) but breaks none,
  takes no car's width away and needs nothing from the database. It does not mend mirrors or splitters.
- **Now in `bodywork_width()`, with the gap shorter on short cars** (backup
  `fh6_car.py.before-20261204-midgap`; `widths_try14.py`, `width_slip.py`; results `out/try14-all.json`,
  `out/try14-truth.txt`, `out/widths-i.json` for the plain 0.5 m, `out/widths-j.json` for what is in).
  - The plain 0.5 m gap, measured on all 705 cars, cut into short and open cars: the Isetta's rear lost 12 cm,
    both Peel P50s' rears 10 cm and the Ariel Atom's rear 69 cm (1.776 m to 1.090 m). None of those ends counted
    as right before, so the table above did not show it.
  - So the gap is 0.12 of the paint's length along the car, and 0.5 m at most: 0.5 m for every car over 4.17 m
    long, less for a shorter one. An end with no paint that far out is measured over its whole half, as before.
    Against the track it scores as the plain gap does (1194 of 1410 right ends, 11 come right, none go wrong,
    every car gives a width); it differs from the plain gap on 33 cars. The Atom's rear is 1.763 m, the Isetta's
    1.264 m, the P50s' 1.016 m. (A tenth of the length mends 8 ends, not 11.)
  - All 705 cars with it: 172 change, 97 by over 1 cm, none wider. The Hellcat and the Demon 170 measure
    1.9232 m in front. Widest ends within 3 cm of FH6's width go from 503 to 502 (the Audi S1, Elise GT1 and ID.
    Buzz go just outside it, the traffic Wrangler and Stagea come inside); 30 still over 20 cm.
  - Four ends that were wrong already are further off: the RZR Pro XP's rear (1.526 m to 0.713 m, track 1.70 m),
    the Unimog's front (2.504 m to 1.991 m, track 2.334 m), the traffic Wrangler's front (1.948 m to 1.546 m,
    track 1.81 m) and the G63 6x6's rear (1.879 m to 1.749 m, track 2.042 m). Their paint near the axle is that
    narrow; the wide paint was mid-car.
  - The mods: `track_wider()` gives the M4 GT3 +0.164 m and +0.175 m and the M3 GTR +0.120 m and +0.132 m as
    before, the E38 -0.025 m and -0.003 m (its rear was +0.003 m), and the older E38 download +0.124 m in front
    (was +0.162 m; its mirrors are partly inside the gap). Forza Motorsport's GT3 RS still measures 1.8849 m and
    1.9016 m. Nothing in game.

## A first build: the 911 GT3 RS as a mod car

Built 2026-12-04, not installed and not seen in game. The command, from the repo's folder:

    python -I -u tools/fh6_car.py make POR_911GT3RS_23 --source fm-probe/src-zip/POR_911GT3RS_23.zip

The source is this game's zip repacked as a plain zip. As a mod car it stands in FH6's GT3 RS's place, so its
database rows and its engine sound are FH6's for the same car. The base car is FH2's 911 GT3 RS (`POR_911GT3RS_12`),
the media name `POR_911GT3RS_23`, the pack `p-911-gt3-rs-23-mod`. The build is
`work\POR_911GT3RS_23--POR_911GT3RS_23\build-20261204-202828`; the logs are `out/fm-make-1.log` and
`out/fm-make-2.log` in `fm-probe`.

- **One thing stopped it, and is mended.** Every model converted, then the carbin step failed
  (`KeyError: 'h15'`): the build made the car's own carbin with `carbin.fh6_to_fh2()` whichever game it was from.
  `carbin.to_fh2()` is new and picks `fm_to_fh2()` or `fh6_to_fh2()` by the scene version; the build's three calls
  use it. FH6's cars go the same way as before. Backups: `carbin.py.before-20261204-tofh2`,
  `fh6_car.py.before-20261204-fmcarbin`.
- **The second build finished.** The pack's carbin reads back as FH2's: scene 5, 8 parts, 1 upgradable part, 167
  models, all version 15, 59 of them `__SLOD` models with flags 1 beside their partners. 146 of the car's models
  were converted, the zip has 474 files, and the build's own check of the models and FH2's contract finds no
  problem.
- **What it has of the base car's or of none, by the report:**

| What | Why |
|---|---|
| Badges, scripts and printed labels: none of its own (33 keep a stand-in material; an FH6 build of the car makes 38, with 32 pictures) | This game's material parameter records are not read (`FH6 MTPR: a record at 1 not as expected`) |
| Lights: the base car's lamps, and its lamp models kept for them (fog lights, headlight bulbs, tail lights) | This game's zip has a `Lights.bin` (of another version) but no `LightPresets.bin`: its presets are in one file for all cars |
| Factory colours: the base car's | This game's colour file is another format (`not an FH6 (MNCL 2.0) file`) |
| Collision hull: the base car's | Another header (`bad header (1, 0, 14, 1)`) |
| Paddle-shift locators: the base car's | No stick-shift locator or paddle bones found |
| Left out: the EU plate and the front side-marker glass with its `__SLOD` | They want a stand-in material |

- **Seen in game, 2026-12-04** (installed into a test install as `p-911-gt3-rs-23-mod`; the platform gave
  it car 3034; logs in `work\POR_911GT3RS_23--POR_911GT3RS_23\logs-20261204-2103-first-run`). FH2 takes the carbin
  made by `fm_to_fh2()`: the car loads, drives and sounds, with no crash. Driving, its body, paint, stripe, wheels,
  wing, glass and interior draw as they should. The tester's words: "not bad actually". Two faults seen:
  - **The badges are missing.** The bonnet crest shows as small "CH 1" letters and the rear script as a grey bar:
    the stand-in materials with no parameters of the car's own, as the report said.
  - **The lamp lenses are wrong** (dark, flat head and tail lamp lenses). The build has no lens stage at all: an
    FH6 build of the car makes two lens pattern pictures and sets its reflectors' pattern and colour, this one
    none.
  - **Both come from one thing:** this game's material parameter records are not read. `fh6_model.py` reads a
    record as `03 04`, the hash and so on; this game's start `03 00` (`FH6 MTPR: a record at 1 not as expected
    (03006349...)`). Mended the same evening (below).
  - Not looked at yet: the showroom view (where the `__SLOD` models draw), the doors and bonnet open, the lights
    at night.

### This game's material records

A MatI's parameters (its MTPR data, version 2.0 in both games) are a count byte, the records, and 12 bytes after
the last. The record differs by a field:

| Game | Record |
|---|---|
| FH2 | `02 00`, the name's hash (u32), the type (u8), the value |
| Forza Motorsport | `03 00`, the hash, the type, a 16-byte GUID, the value |
| FH5, FH6 | `03 01` (FH5) or `03 04` (FH6), the hash, a flag (u8), a second u32 when the flag is 1, the type, the GUID, the value |

The types and values are FH6's (0, 1 four floats; 2 a float; 3, 4 an int; 6 a texture's path). Read so, all 9,113
records of the 2,475 MatIs of three cars (the GT3 RS, the M4 GT3, the Cadillac LMDh) parse to the end
(`scripts\mtpr_try.py` in `fm-probe`). The parameters have FH6's names: all 41 the GT3 RS sets
are ones FH6's shaders name, and FH6's material library has 57 of its 61 material files (all but three plate
materials), so FH6's library and shader defaults stand in for this game's (`mtpr_lib.py`).

**Now read** (2026-12-04; backups `fh6_badges.py.before-20261204-fmrecords`,
`fh6_model.py.before-20261204-fmrecords`): `fh6_badges.fh6_mtpr()` takes the `03 00` record, and in `fh6_model.py`
the new `_fh6_find()` finds a parameter's record under either tag, with `_fh6_at()` knowing where its value starts.
`glass_tint()`, `light_code()`, `fh6_tiling()` and the lamp colour go through them.

| Checked | Result |
|---|---|
| 71 FH6 cars (every tenth), 36,134 MatIs, the five readers before and after (`mtpr_same.py`) | the same on every one |
| This game's GT3 RS, 656 MatIs | 655 give their records (187 before); 31 glass tints, 173 tilings, 32 lamp colours (none before) |
| The GT3 RS built again (`build-20261204-210843`) | 30 badges of its own with 23 pictures (none before), the bonnet crest and the rear script among them; the lens stage runs: 2 lens pattern pictures, the lenses' patterns and the reflectors' pattern and colour set |
| What still keeps a stand-in | 3 badges whose pictures FH6's texture library hasn't (the seat's GT3 RS mark, the wheel centre's on two models): they are in this game's own texture library, which the importer does not read |

Not seen in game yet. The base car's lights, factory colours, collision hull and paddle-shift locators are as
before in that build; the colours and the hull are mended below.

### This game's factory colours

`ManufacturerColors.bin` is the same Grub bundle with an MNCL blob in all three games, in three versions:

| Game | MNCL | An entry's zones |
|---|---|---|
| FH2 | 1.0 | a u16 mask of zone bits |
| Forza Motorsport | 1.1 | a u32 mask |
| FH6 | 2.0 | zone-group names, and swatch lists |

`fh6_colours.read_colors()` already read 1.1; only `fh6_colors_to_fh2()` refused it (`not an FH6 (MNCL 2.0)
file`). This game's bits are FH2's own (`scripts\colour_bits.py`, 60 cars):

- the first colour's masks are those of FH2's own file on 30 of the 30 cars both games have;
- they are FH6's zone names made bits on 50 of 51;
- the bits used are 0x1, 0x2, 0x4, 0x8, 0x10 and 0x100 to 0x8000, with 0x10000 and 0x100000 beyond FH2's u16.

**Now read** (2026-12-04; backup `fh6_colours.py.before-20261204-fmcolours`): `fh6_colors_to_fh2()` takes an MNCL
1.1 file and uses each mask as it is, cut to FH2's 16 bits (the two bits past them are reported and dropped, as
FH6's zones without an FH2 bit are). FH2's own 1.0 is still refused.

| Checked | Result |
|---|---|
| All 705 FH6 cars, before and after (`colour_same.py`) | the same bytes on every one |
| This game's GT3 RS | 5 factory colours (the base car has 2): white, Basalt Black, Guards Red, GT Silver and a grey, each with a second entry (mask 0x2, red) on FH2's library livery paint |

The five paints are made as an FH6 car's are when FH2's library has none of that colour: an FH2 paint of the
car's own from the file's preview colour, on the stock FH2 paint of its kind (solid, metallic, pearl or matte). Not
seen in game. What this game's paint materials can and can't add is the next part.

### This game's paints

Looked at on 2026-12-05, over all 682 cars here and all 705 of FH6's (`scripts\paint_scan.py`, `paint_params.py`,
`paint_reach.py`, `paint_tol.py`, `paint_all_params.py`, `paint_pairs.py`; results in `out\paint-*.log`).

**The paints are FH6's.** A colour names a paint under `_FMNext\CarPaint_Calibrated\`, as FH6's do. 757 paints are
in both games' libraries and 725 of them set the same values. So FH6's library answers for a Motorsport paint, and
this game's own `Materials.zip` needn't be read for them. A paint sets five things and no more: its colour, a flake
colour, flake coverage, flake roughness and clear coat roughness.

**The preview colours are sRGB, as FH6's are, but finer numbers.** FH6 kept FH2's own preview values (steps of
1/255), so 35% of its paint entries find an FH2 library paint of exactly that colour. Here 6% do (284 of 4,965), so
nearly every paint of a Motorsport car is one of the pack's own. Loosening the test is no help: even as tight as
it is, the FH2 paint of the same colour is a flake paint for a third of the paints named solid (201 of 580 on FH6's
cars), and it gets worse as it loosens (Porsche's white lands on a pewter metallic at 1/128).

**The kind comes from the name** for 89% of entries (`_solid`, `_met`, `_pearl`, `_matt`). The other 558 have no
such word: 297 are library paints (Porsche's and VW's blacks, whites and reds mostly) and 261 are in the car's own
zip (liveries and one-off paints). Until now all 558 were made metallic.

**The flake values don't say the kind.** Tried against the names (857 of FH6's library paints) and against FH2's
own paint for the same colour of the same car (640 pairs on the 159 cars FH2 shares with either game):

| Test for "solid" | Agrees with the name | Agrees with FH2's own paint |
|---|---|---|
| Everything is a flake paint | 78.2% | 66.9% |
| Flake coverage, best threshold | 80.6% | 74.1% |
| Flake roughness, best threshold | 83.4% | 82.2% |
| The name's kind | | 82.7% (of the 600 with one) |

No other value the materials set does better, and FH2's flake amount follows this game's flake roughness only
loosely (rank correlation -0.59; coverage +0.40). So this game's flake values aren't carried over into FH2's paint:
there is no mapping the files support. A paint's finish stays the stock FH2 paint's of its kind.

**One rule the files do support**, for a library paint with no kind in its name: it is solid when its flake
roughness is 0.76 or more, else metallic. Where FH2 has the same car's colour (40 such paints), FH2's own paint is
solid on 27; "always metallic" agrees on 13 of the 40 and this rule on 33. It is in for `--game fm` and, since
later the same day, for FH6's own cars and FH6 mod cars too (`rough_flake_kind()` in `tools/fh6_car.py`, through
`local_paint_map()`'s `kind_of`; FH5 cars keep their own rule in `fh5_colours.py`). The build's report names each
paint it decides.

| Across the 682 cars | Entries | |
|---|---|---|
| Now solid | 192, on 103 cars (189 are paints of the pack's own, on 100 cars; 3 take an FH2 library paint of the colour) | `black_por` 35, `black_vw` 28, `white_por` 20, `carminered_por` 18, `guardsred_por` 16, `racingyellow_por` 13, `tornadored_vw` 10 and 15 more |
| Metallic by the rule | 60 | `rossoformula12007_special_fer` 12, `anniversarywhite_mcl` 9, the `_crystal_` and `_opaco_` paints |
| Not looked up, metallic as before | 306 | 261 in the car's own zip, 22 `livery_transmissive`, and materials that aren't paints |

Known misses of the rule against FH2: `miamiblue_por` and `purewhite_vw` come out solid where FH2's paint of that
colour has flake, and `anniversarywhite_mcl` and `bianco_opaco_mas` metallic where FH2's is solid.

**On the GT3 RS** (`POR_911GT3RS_23--fm\build-20261205-004055`, not installed) one of its five colours has no
kind in its name, Guards Red. Against the build before it, one file of the car's 514 differs: that paint, whose
flake amount goes from the metallic stock paint's 0.848 to the solid one's 0, in the same red.

**On FH6's own cars** the rule is on as well (the tester's choice, 2026-12-05; `scripts\paint_fh6_rule.py`,
`out\paint-fh6-rule.log`). Of FH6's 6,127 paint entries 625 have no kind in the name, and the rule speaks for 305 of
them (the other 320 are paints in the car's own zip, or set no flake roughness):

| Across FH6's 705 cars | Entries | |
|---|---|---|
| A paint of the pack's own, now solid | 135, on 54 cars | `guardsred_por` 28, `racingyellow_por` 23, `white_por` 16, `black_por` 16, `tornadored_vw` 9, `candywhite_vw` 9, `miamiblue_por` 8, `carminered_por` 8 and 10 more |
| A paint of the pack's own, metallic as before | 74 | `rossofuoco_special_fer` 11, `nero_opaco_special_fer` 10, `rossoformula12007_special_fer` 7, `pantherblack_crystal_aud` 5, `crayon_por` 5 |
| An FH2 library paint of the colour, the same one as before | 78 | |
| An FH2 library paint of the colour, another one | 18, on 16 cars | `tornadored_vw` and `flashred_vw`: FH2's `solidred` in place of `aztecred` (17; both are solid paints of one red); `black_carbon_bug`: `blackmattehen` in place of `neronemesis` (1) |

The last row is the map's "one of the same kind first" at work: an unnamed paint used to prefer an FH2 paint with no
kind in its name, and now prefers one of the kind the rule gives. Every other FH6 colour builds as it did.

Checked on FH6's 718 Cayman GTS (`work\POR_718CaymanGTS_18\build-20261205-103727`, "all made", not installed): of
its eight colours five have no kind in the name. The report names all five as solid by their flake roughness
(Guards Red 0.90, Racing Yellow 0.89, Miami Blue 0.90, black 0.76, white 0.84). Four are paints of the pack's own,
now on the solid stock paint (flake amount 0, where the three `_met_` colours beside them have 0.848), and white
takes an FH2 library paint of its colour. Miami Blue is one of the known misses above.

**Paints in the car's own zip** with no kind in the name were looked at next (2026-12-05; `scripts\paint_own.py`,
`paint_own_old.py`, `paint_cov0.py`; `out\paint-own*.log`, `paint-cov0*.log`). The rule is not extended to them,
because nothing in the files supports it:

| Unnamed paints of the car's own | FH6 | Forza Motorsport |
|---|---|---|
| Entries | 253, on 93 cars | 261, on 147 cars |
| Read a picture of the car's own (livery paints) | 186 | 224 |
| ... made FH2's base livery paint by the importer | 77, on 54 cars | 111, on 99 cars |
| ... made a plain paint in the preview colour | 109, on 25 cars | 113, on 44 cars |
| Plain, no picture | 66 | 37 |
| ... on `car_automotive_paint` | 57 | 5 |

- **There is nothing to test a rule against.** Not one of these paints is the colour of a car FH2 has too (0 pairs,
  where the library paints gave 640).
- **Their flake values are set by hand, outside what the rule was measured on.** The library's flake roughness runs
  from 0.3 to 0.9. Of the 57 plain FH6 paints 25 set 0.0 (most with flake coverage 0 as well), 15 set 1.0, and 8
  set none. On the 14 library pairs at 0.0, FH2's own paint is solid on 5.
- **"No flake coverage means solid" is no rule either.** Of the library paints with coverage 0, 29 are named solid
  and 27 metallic; FH2's own paint is solid on 18 of 32 such pairs, and adding the test to the roughness rule takes
  it from 516 of 640 to 514.
- **Motorsport's old-style paints say nothing.** 44 entries are on FH2's own kind of shader (`carpaint`) and set
  FH2's FlakeAmount, but nearly all are livery paints that read a picture, and the value is the template's 0.333
  on most.
- **It would change little.** Extended as it is, the rule turns 15 entries solid on three FH6 cars (the Warthog,
  the M-Sport Fiesta and the 944 Turbo's livery paints) and none on a Motorsport car.

What the look did find is a gap in the base liveries, which matters more than the kind. The importer made a
paint FH2's base livery paint only when its file was under the car's `CarColors` folder (`paint_pics` in `plan()`).
Body paints that read the car's livery picture from another folder (`carliveries`, `materials`, `livery`, the
car's own folder) were missed and came out as a plain paint in the preview colour: 13 entries on 10 FH6 cars
(the Electric Supervan, the S2000 touring car, the Furai, the X-raid Countryman) and 23 on 23 Motorsport
cars, nearly all race cars (the #17 Audi TT RS, the #24 BMW M6, the #55 Corvette, the AMG GT3, the Oreca 07).

**Base livery paints anywhere in the zip (2026-12-05, afternoon).** `paint_pics` now also takes a paint kept
outside `CarColors` when a factory colour names it for the body (FH6's `Body` zone, this game's bit 1). The other
two tests are as they were: it is on a paint shader and reads a `_basecoloralpha` picture of the car's own. The
tool's block was run as it is, beside the backup's, on every car of both games (`scripts\paint_pics_check.py`,
`out\paint-pics-check.log`):

| | FH6 | Forza Motorsport |
|---|---|---|
| Cars | 705 | 682 |
| Base livery paints before | 66 | 107 |
| Base livery paints now | 76 | 130 |
| Cars that gain one | 10 | 23 |
| Paints lost, or reading another picture than before | 0 | 0 |

- **The FH6 cars that gain one:** FOR_4_ElectricSupervan_22, FOR_Supervan3_94, HON_S2000TG_03, MAZ_Furai_08,
  NIS_GTRTG_12, PEE_P50Trolli_62, POR_911Dakar_23 (one colour of its seven), RJ_37_Pro2Truck_16,
  TOY_Sports800Fanta_65 and min_xraidcountryman_13.
- **Two files of one name:** the Lola T163 (LOL_10_T163_69) keeps the same file name in `carliveries` and in
  `livery`. The one its factory colour names is taken.
- **Not taken: paints the colours put on the stripes only.** Three Motorsport cars have a picture paint outside
  `CarColors` on the stripe zone alone (EW_T1G_67, FER_458Speciale_15 in one colour of 14, and POR_911GT2_12, whose
  picture is its embossed lettering). They stay plain paints, with the stripe options below.
- **FH5 cars go through the same block,** so one with such a paint gains it too. FH5's cars were not counted (no
  FH5 folder is set in this copy's `converter.ini`).

Built to check, neither installed nor seen in game: the Furai from both games (`work\MAZ_Furai_08\build-20261205-162809`
and `work\MAZ_Furai_08--fm\build-20261205-163131`; both "all made", 0 problems). The report now says "base livery:
FH6's paint maz_furai_08_livery_baselivery reads livery_002", and the pack's body colour (zone 29) is a copy of
FH2's base livery paint (LiverySwitchBool and CH1DiffuseTextureSwitchBool on) reading the car's livery picture,
which is in the car's zip under `Textures\Livery`. In the build of 2026-11-14 the same colour was a plain grey
metallic paint, so the car was grey all over. The Furai was the only one of the 23 Motorsport cars that could be
made that afternoon: `--game fm` needed the car in FH6 too, and the other 22 are race cars FH6 hasn't got. They can
be made since the evening ("This game's database: the cars FH6 hasn't got"); the #17 TT RS was the first.

**Base liveries on a carbon fibre or livery shader (2026-12-10).** A tester saw the Mustang GT3
(FOR_00_MustangGT3_24) come out as one shiny paint, though Motorsport's car wears a red, white, blue, green and
yellow livery. Its factory colour names `materials\FOR_00_MustangGT3_24_BaseLivery.materialbin` for the body, which
reads the 4096 x 4096 `livery_002` picture, but on the `car_carbonfiber` shader, not a paint one, so `paint_pics`
passed it over and the body became a plain paint. On that shader the picture is the whole livery: its alpha says
where bare carbon shows, and its colour is already dark there (grey 59, black or 26 on the three Motorsport cars).
So `paint_pics` now also takes a body paint a factory colour names on `car_carbonfiber` or `car_livery`, with its
picture as it is. Paints in `CarColors` still need a paint shader. Every car's colours over the three games
(`fm-probe\scripts\baselivery_survey.py`, results in `livery\survey-*.txt`):

| | FH6 | Forza Motorsport | FH5 |
|---|---|---|---|
| Cars with factory colours | 705 | 346 | 932 |
| Body paints reading a picture of their own, on a paint shader (taken before) | 63 | 105 | 0 |
| On `car_carbonfiber` (now taken) | 3 | 3 | 0 |
| On `car_livery` (now taken) | 2 | 0 | 0 |

- **The cars that gain one:** FOR_00_MustangGT3_24, GIN_6_LMP1_19 and ORC_38_Oreca07_17 (Motorsport);
  CHE_CorvetteZ06_15, MIT_1_EvoTA_05, NIS_64_ZFD_23, POR_3_917LH_70 and RJ_37_Pro4_20 (FH6).
- **FH5's cars have none of this kind:** no body paint of theirs reads a `_basecoloralpha` picture of the car's own.
- Built to check: the Mustang GT3 (`work\FOR_00_MustangGT3_24--fm\build-20261210-095557`, "all made", 0 problems).
  The report says "base livery: FH6's paint for_00_mustanggt3_24_baselivery reads livery_002", and the pack's one
  colour is FH2's base livery paint reading that picture (BC7 4096 x 4096, FH6's blocks as they are). In the build of
  2026-12-09 it was a plain metallic paint.

The other picture paints that come out plain are stripe options on `car_livery` (33 entries on FH6 cars, 77 on
Motorsport's: the Super Bee, the Monte Carlo, the IROC-Z, the Dark Horse) and the two GT3s' stitching colours (45
entries, where a plain paint is right). Whether a stripe as a plain paint looks wrong depends on the stripe's mesh,
which only the game shows.

Left alone:

- **A plain paint in the car's own zip** with no kind in its name is still made metallic (above).
- **Picture paints on the stripes alone, outside `CarColors`,** are still plain paints (above).
- None of it is seen in game.

### This game's collision hull

`physicsdefinition.bin` is version 14 here (FH2 20, FH6 31). All 682 cars read alike (`scripts\phys_scan.py`); the
layout is FH2's, down to the shapes' two offsets, the points' w of 0 and the bounds, but for three things:

| Offset | FH2 | Forza Motorsport |
|---|---|---|
| 20, nine floats (inertia) | 0 | not-a-number, as the inverse inertia after it is in every game |
| 108, three floats (graphics offset) | 0 | not-a-number |
| the tail | 8 zero bytes | 12 zero bytes |

The hulls are what differ:

- **The Horizon games have a pair.** The first (flags 0x605, FH6 0xE05) has its floor at the ground; the second
  (0x305, FH6 0xB05) is the same points with every one under 0.2 m lifted to it. That is exactly so on 295 of
  FH2's 354 cars and 605 of FH6's 705 (`phys_pairs.py`); the height is 0.2 m on 270 of FH2's and 0.1 m on 21.
- **This game has one hull of every layer** (flags 0xF05), 64 points on 615 of the 682 cars, with its floor near
  or under the ground: median -0.014 m, as low as -0.145 m (the M3 GTR).
- **It is the same shape.** On the 184 cars FH2 has too, its box is within 5 cm of FH2's on every side for 131
  and within 2 cm for 42; against FH6's, 214 and 56 of 344. This game's GT3 RS hull is 2.03 m wide where FH6's is
  1.89 m: about the car's width with its mirrors.
- **29 cars have two or three hulls.** On the open-wheelers the second and third are boxes round the front and the
  rear wheels, wider than the first, which is the tub alone (the Lotus 49's is 1.37 m wide, its wheels' 1.83 m).
  Five have two: a copy of the first (the DB5 Vantage, the McLaren M1B), a box at the tail where the wing is (the
  Senna GTR), a second, larger hull (the GR86, the GR Yaris).

FH2 has one hull of every layer (0x705) on three cars only, a promotional Raptor, the bus and its null car. Which
layer meets the road is not known, and a floor at the ground on that layer could rub, so the importer makes the pair
every FH2 car a player drives has.

**Now read** (2026-12-04; backup `fh6_physics.py.before-20261204-fmhull`): `fh6_physics.parse()` takes version 14,
and `fh6_physics_to_fh2()` makes FH2's pair from it with the new `fm_shapes_for_fh2()`: the first hull as 0x605
with its floor put at 0, and as 0x305 with it lifted to 0.2 m. (Later work has since added FH5's version 30
to the same file.)

| Checked | Result |
|---|---|
| FH2's 354 and FH6's 705 files, before and after (`phys_same.py`) | read and written the same; all 705 still made FH2's the same |
| All 682 of this game's cars | each makes a pair that reads as FH2's (version 20, to its last byte) and holds its hull's points |
| Against FH2's own pair, 183 cars | the furthest side of the box within 5 cm on 150 (first hull) and 142 (second) |
| This game's GT3 RS | 2 hulls, 4.58 x 2.03 x 1.20 m (the base car's: 4.47 x 1.87 x 1.19 m) |

Not driven in game.

**An open-wheeler's wheels** (later the same day; backup `fh6_physics.py.before-20261204-fmwheels`). The 24 cars
with three hulls are a tub and a box round the front and the rear wheels, so the first hull alone left the wheels
outside it (the Lotus 49: 1.37 m wide for its 1.83 m). FH2's own Atom has its wheels inside its pair.
`fm_shapes_for_fh2()` now makes one hull round the three with the new `hull_round()`:

- the floors go to the ground first, then the corners of the convex hull round all the points are kept: the points
  furthest out along each of 200,000 directions (the same every run), so never one inside;
- a wheel box is told by its size: its top under 0.75 m (theirs are 0.43 to 0.71 m) and under half the first hull's
  length. The five cars with two hulls keep their first (a copy, the Senna GTR's wing box at 1.10 m, the GR86's and
  GR Yaris's second, larger hull), with a note.

| Checked (`phys_wheels.py`) | Result |
|---|---|
| The 653 one-hull cars | the same bytes as before |
| The 24 three-hull cars | one hull of 36 to 81 points (FH2's largest has 126); along 50,000 other directions it falls short of all the points by 0.2 mm at most |
| The Atom against FH2's own | 3.70 x 1.86 x 1.11 m; FH2's 3.68 x 1.82 x 1.11 m |
| FH2's 354 and FH6's 705 files | as before |

**The GT3 RS built again** (`build-20261204-214044`, not installed): 2 parts fail where 4 did, the two paddle-shift
locators. The lights are still the base car's in that build.

### This game's lights

A car here has a `Lights.bin` and no `LightPresets.bin`. The importer looked for both and kept the base car's.

- **`Lights.bin` is version 3** (FH2 and FH6: 1). The head, the attachments and the LOD overrides are FH2's. A
  light is FH2's 76 bytes with its preset word 0xFFFFFFFF, then the preset's name (a u32 length and the text) and
  a 16-byte id. A position's fourth float is 1 where FH2's is 0. All 682 cars read so, to the last byte
  (`scripts\lights_scan.py`): 7,016 lights, 23 cars with none (old racing cars).
- **The presets are in one file for every car**, `media\base\cars\_library\lightpresets.bin`: FH2's `LDFB`
  version 1 (no keys), 86 entries, with FH6's tags past 63 on some. Their names are in
  `lightpresets.bin_debug` beside it (`LDIB`; its `NAME` chunk is a u32 size, a u32 count, an offset each and the
  texts, in the presets' order). The cars use 19 of the 86, all found: `_G_Head_Xenon`, `_F_Head_XenonL`,
  `_G_TailBrake`, `_F_TailBrake`, `_G_Reverse` and so on (`_G_` a glow, `_F_` a light that shines on the world).
- **The types are FH2's numbers** up to 69, by the presets they carry: 0 brake, 1 reverse, 13 headlight, 15, 17,
  18, 32, 48, and 69 (tail and brake) for 2,521 lights. Two are new: 70 carries headlight presets (799 lights on
  213 cars: the lamp's glow, with its beam on 13 or on 70 too), and 71 a lone rear light's (six lights: this GT3
  RS's light bar, single-seaters' rain lights). FH6's 70 and 71 are other things (its indicator and high beam).
- **A car has few**: 8 on 214 cars, 12 on 285; no indicators, and no cabin or plate lights. This GT3 RS has 6 (FH6's
  has 33).

**Now read** (2026-12-04; backups `fh6_lights.py.before-20261204-fmlights`,
`fh6_car.py.before-20261204-fmlights`). In `fh6_lights.py`:

- `parse_lights_fm()` reads version 3;
- `fm_lights_as_fh6()` makes it the pair `convert_car()` takes: a version 1 `Lights.bin` whose lights name their
  presets by a key, and a `LightPresets.bin` of those presets. Its 70 becomes FH2's headlight 13, its 71 FH2's 69,
  its 17 stays FH2's high beam 17;
- the presets come by name from a new table, `tools\fm_lights_presets.json` (all 86, made from the game's two files
  by `build_fm_presets()`; `scripts\fm_presets_table.py` writes it), so a build needs only the car's zip;
- `source_pair()` gives the build either game's lights; `fh6_car.py`'s `lights()` calls it (three small edits).

From there the lights go the way an FH6 car's do: each preset is an FH2 stock one chosen for its role and colour,
a lamp's one always-on beam becomes FH2's short and long beam (as for a mod car), and a reverse lamp with only a
beam gets a glow.

| Checked | Result |
|---|---|
| All 682 cars through `fm_lights_as_fh6()` and `convert_car()` (`lights_try.py`) | all convert; every light's preset, type and model in range; the 659 with lights keep some |
| What they become | 7,016 lights in, 7,287 out: 1,316 headlight glows and 2,428 beams (1,115 lamps' one beam made two), 1,194 tail glows and 1,323 tail spots, 794 reverse glows; 817 spots of kinds FH2's cars don't have left out, 10 stacked glows merged |
| An FH6 car's lights | untouched: `source_pair()` hands `convert_car()` the two files' bytes as before |

**The GT3 RS built again** (`build-20261204-221412`, not installed; `scripts\lights_built.py` lists them): 8 lights
on its own three lamp models with 7 presets, where the base car's 115 on 12 models stayed before.

| Lamp | Lights |
|---|---|
| Each headlight | a glow (headlight, blue-white), and its one beam made FH2's short and long beam: 18 m and 120 m on the left, 15 m and 50 m on the right, as FH2's own cars have them |
| The rear light bar | a red glow and a red spot behind it, as FH2's tail and brake light (type 69) |

The carbin no longer keeps the base car's eight lamp models for its lights (fog lights, headlight bulbs, tail
lights): `fh6_car.py` kept them wherever the source had no `LightPresets.bin`, and now asks
`fh6_lights.source_has_lights()`. The build's report: 2 parts fail, the paddle-shift locators, and FH2's contract
check finds no problem.

What this leaves out, since this game has none: brake, indicator, reverse and plate glows on this car. Its lamps
still light by their materials. Not seen in game: whether 71 is best as FH2's tail and brake light, and how the
glows sit on the lamps at night.

### The paddle-shift locators

The build adds `paddleShiftUp` and `paddleShiftDown` locators to a base car without them, at the meshes on the
steering wheel's `bonePaddleShifterR` and `bonePaddleShifterL`. It found none on this game's car: `paddle_points()`
read a mesh's bone as its fifth int16, FH6's place, and in this game's Mesh 1.8 it is the second, after the
material.

**Mended** (backup `fh6_car.py.before-20261204-fmpaddles`): the bone is read by the mesh's version. The points
from this game's GT3 RS are FH6's to the millimetre, (-0.240, 0.710, 0.358) and (-0.440, 0.710, 0.358)
(`scripts\paddle_points.py`), and the build logs both locators added.

### Pictures only this game's library has

Three of the GT3 RS's badges kept a stand-in because FH6's texture library has not their pictures (the seat's GT3
RS mark, the wheel centre's on two models). They are in this game's own car texture library,
`media\pcfamily\cars\_library\Textures.zip` (34,287 entries; `fmzip` opens it in a fifth of a second and reads by
entry), and the importer's picture reader takes them as they are (`scripts\fm_lib_pics.py`).

**Now read** (backups `fh6_badges.py.before-20261204-fmlibrary`, `fh6_car.py.before-20261204-fmlibrary`,
`converter.ini.before-20261204-fm`):

- `fh6_badges.Pictures` looks in this game's library for a picture FH6's library and the car have not
  (`_read_fm()`);
- where this game is comes from a new setting, `fm`, the game's Content folder (`SETTINGS` in `fh6_car.py`, so the
  page shows it; in `converter.ini` it is now `D:\Games\Forza Motorsport\Content`). Empty, nothing changes. Set, an
  FH6 car's badge whose picture FH6's library lacks would be looked for there too.

### The GT3 RS with all of it

`build-20261204-225350` (not installed). The report ends "all made": nothing falls back to the base car.

| Part | Now |
|---|---|
| Badges | 33 of its own with 27 pictures (30 and 23 before), none on a stand-in |
| Factory colours | 5 of this game's |
| Collision hull | FH2's pair from this game's hull, 4.58 x 2.03 x 1.20 m |
| Lights | 8 of its own on its three lamp models |
| Paddle-shift locators | both added |
| FH2's contract check | 0 problems |

None of it is seen in game: the build installed in a test install is still `build-20261204-210843` (badges
and lenses only).

## Straight from the game: `--game fm`

A Forza Motorsport car no longer needs its zip repacked by hand. Since 2026-12-07 the converter's page lists this
game's cars too (the **Motorsport** button over the car list, converter.md). With this game's Content
folder in the settings (`converter.ini`: `fm`, or `python tools/fh6_car.py setup --fm <folder>`):

```
python tools/fh6_car.py list --game fm
python tools/fh6_car.py plan POR_911GT3RS_23 --game fm
python tools/fh6_car.py make POR_911GT3RS_23 --game fm
```

`list`, `bases`, `plan`, `audio`, `make` and `import` take it. `make` builds into the work folder and installs
nothing, as for any car.

How it works (`use_game()` and `use_fm()` in `tools/fh6_car.py`):

- **The car's zip** is read from `media\pcfamily\cars\<car>.zip` through `tools/fmzip.py` and written again as a
  plain zip in the work folder, `sources\game-fm\<car>.zip`. That happens once per car (again when the game's zip
  changes) and takes well under a minute: the GT3 RS's 40 MB zip becomes 51 MB. Everything after that reads the plain
  zip.
- **The build** is the mod car's (`--source`), which is the route the builds above went: the car's own carbin,
  factory colours, lights, collision hull and paddle locators, FH6's material and texture libraries, and this game's
  texture library for a picture FH6 hasn't got.
- **The data** is FH6's of the same car where FH6 has it (344 cars): name, year, price, mechanical rows and engine
  sound. For the other 338 it is this game's own, from its decrypted database ("This game's database: the cars FH6
  hasn't got", below). Without that database the tool says "Forza Motorsport has it, but FH6 hasn't" and where the
  database goes. The menu picture is this game's own for every car.
- **The names** keep it apart from FH6's car and from a mod of it: the work folder is `<car>--fm`, the pack
  `<its name>-fm`, and `pack.ini` says `source = fm`. FH5's route (`--game fh5`) does the same with `fh5`.

FH5's route points the importer's FH6 folder at FH5, because FH5 keeps FH6's layout. That doesn't work here: this
game's zips aren't readable by Python's `zipfile`, its folders are other ones, and FH6's libraries are still wanted.
So the FH6 folder stays FH6's and only the car's zip comes from this game.

### Two cars through it

| | 911 GT3 RS '23 | Ariel Atom '13 |
|---|---|---|
| Build | `POR_911GT3RS_23--fm\build-20261204-231419` | `ARI_Atom_13--fm\build-20261204-232823` |
| Pack | `p-911-gt3-rs-23-fm` | `ariel-atom-fm` |
| Base car | FH2's `POR_911GT3RS_12` | FH2's own `ARI_Atom_13` |
| Report | all made | all made |
| Badges | 33, 27 pictures | 25, 17 pictures |
| Factory colours | 5 | 1 |
| Collision hull | FH2's pair, 4.58 x 2.03 x 1.20 m | FH2's pair, 3.70 x 1.86 x 1.11 m (FH2's own Atom: 3.68 x 1.82 x 1.11 m) |
| Lights | 8 on 3 lamp models | 9 on 7 lamp models |
| FH2's contract check | 0 problems | 0 problems |

- **The GT3 RS** is the same car as the hand-repacked build before it (`build-20261204-225350`): all 514 files of
  its car zip have the same bytes once the car's name is taken out (the two packs are different cars to FH2, so the
  names differ), and the rest of the pack differs only in `pack.ini` and the build's own record.
- **The Atom** is the first open-wheeler: this game gives it three hulls (the tub and a wheel box front and rear),
  which become one hull of 60 points as described under "An open-wheeler's wheels". It is also the first car built
  on FH2's copy of itself.

Neither has been in game, and neither is installed.

Still rough:

- The report's lines say "FH6's" where the file is this game's ("collision hull: FH6's, 2 hulls ..."). The wording
  is the mod route's and wasn't changed.
- A Motorsport car with fewer than four factory colours isn't given FH6's colours of the same car as a mod car
  is: the step that does it reads FH6's form of the file only. The Atom has one colour.
- The car's own zip, its database rows, its name and its menu picture are taken from this game. Its material
  library, shaders and engine sounds aren't read.

## This game's database: the cars FH6 hasn't got

Added 2026-12-05 (evening). The importer is for the cars FH6 hasn't got as much as for the others, and those need
their own rows: name, year, price, power, weight, gearing, tyres, springs. They are in this game's database, which
is encrypted in the game's folder. The tester decrypted it on 2026-12-05:

`D:\Games\Forza Motorsport\Content\media\base\db\gamedb.decrypted.sqlite` (16.7 MB, plain SQLite)

The importer looks for it there, or where the `FM_DB` environment variable says.

### What is in it, against FH6's

| | Forza Motorsport | FH6 |
|---|---|---|
| Tables | 237 | 207 (142 in both) |
| `Data_Car` rows | 711 | 705 |
| Cars in both | 344, each with the same Id and the same `MediaName` | |
| Car zips with a row | all 682 | |
| Cars FH6 hasn't got | 367 rows, 338 of them with a zip | |

- **One set of keys.** A car's Id, its engine, body and drivetrain Ids and its upgrade rows' Ids are the same
  numbers in both games, and no Motorsport-only Id is in use in FH6. So the two databases can sit in one.
- **The same layout.** The upgrade tables differ by one column (`CarPoint` here, `releaseOrder` in FH6) and a few
  more; `Data_Car` lacks about 42 columns FH6 has. `fh6specs.stock()`, which reads a car's stock rows, runs on this
  database unchanged for all 344 shared cars.
- **The same facts, another scale.** On the shared cars the weight, sizes, gears, tyres, torque curves, power and
  ride heights are the same. The spring and damper rates, anti-roll bars, aero, ratings, performance index, tyre
  compound Ids and suspension types are on this game's own scale.

### Nearer FH2 than FH6 is

FH2 has 184 of this game's cars (178 of FH6's; 58 that this game has and FH6 hasn't). Measured on those, with each
game's median ratio to FH2's own value and the median error left once divided by it:

| Stock number | FH6 to FH2 | Motorsport to FH2 |
|---|---|---|
| Spring rates | 0.90 to 0.93, 11 to 12% left | 0.69, 7 to 8% left |
| Damper rates | 16 to 21% left | about 0.87 to 0.90, about 10% left |
| Anti-roll bars | 1.58 to 1.71, 25 to 33% left | 1.81 to 1.92, about 10% left |
| Suspension stretch (`MaxStretchDeltaFromRideHeight`) | 0.50, 18.5% left | the same number |
| Body drag (`BodyAeroLongitudinalDrag`) | the same on 59% | the same on 91 to 98% |
| Wing and front bumper drag (`Drag0`, `Drag1`) | 0.6 to 5.2, 15 to 50% left (6 to 9 cars) | the same on 86 to 100% (4 to 8 cars) |
| Wing and front bumper downforce | loose (25 to 69% left) | loose (11 to 65% left) |

So this game's numbers are the better source for FH2 where the two can be told apart.

### `tools/fm_db.py`: Motorsport's rows beside FH6's

The importer reads FH6's database in many places. Rather than teach each of them a second layout, `fm_db.py` writes
one database that is FH6's with the Motorsport-only rows added, in FH6's terms:

```
python tools/fm_db.py <FH6's gamedbRC.sqlite> <Motorsport's decrypted database> <out>
                      [<Motorsport's Content folder>] [<FH2's gamedbRC.slt>]
```

`--game fm` does this itself (`use_game()`): the result is `work\sources\game-fm\fm-beside-fh6.sqlite` (22 MB, about
half a minute to make), made again when any of the three databases or the tool's version changes, and read in FH6's
place through `fh6specs.open_db()`'s `FH6_DB`. Neither game's own database is written to.

What it adds: 367 cars, 39,965 rows in 64 tables (every keyed `Data_` and `List_` table both games have, the camera
and exception tables, and the part positions).

- **Only rows of cars FH6 hasn't got.** A key FH6 has keeps FH6's row. A row that belongs to a car, body,
  drivetrain, engine or motor FH6 has is never added either (`OWNERS`): this game has tuning levels FH6 lacks, and
  one more level beside FH6's own changed which row six FH6 cars took for stock.
- **Each column in FH6's terms**, worked out from the rows both games have (`column_rule()`): copied where it is the
  same on a fifth of them or more; an Id or a switch by the most common pairing; a number by the median ratio, or by
  a straight line where that fits better (the ratings and the performance index). A column FH6 has and this game
  hasn't gets FH6's most common value. The class is set from the converted performance index by FH6's class limits.
- **Measured against FH2 where that is better** (`fh2_ruler()`, when FH2's database is given). The importer divides
  an FH6 number by the median FH6-to-FH2 ratio. For a number in a car's stock rows whose Motorsport-to-FH2 ratio is
  steady (15% left or less, and no more than the route by FH6 leaves), the tool writes Motorsport's value times
  FH6's ratio over Motorsport's, so that the importer's own division gives Motorsport's value by Motorsport's ratio.
  33 columns go this way: the springs, dampers, anti-roll bars, stretch and the simulated times among them.
- **Wing and front bumper drag** is written so that FH2 gets Motorsport's own number: it is FH2's own on the cars
  that have one in both games, and the importer has a factor for each kind (`fh6specs.factor()`), which the tool
  multiplies by.
- **Downforce, and the aero rows' drag, are Motorsport's as they are** (`AERO_AS_IS`, since 2026-12-16, version 7):
  the body's front and rear, the rear bumper's, and the wing's and front bumper's `Drag0`, `Downforce0`, `Drag1` and
  `Downforce1`. The importer copies them (`fh6specs.AERO`): Motorsport's generic race wing and front rows are FH2's
  own numbers, so the games share a scale. By the rule of the other columns they went by a ratio twice, and the
  Cadillac V-Series.R came out with half its front downforce and twice its rear (`docs/fh6-to-fh2.md`, "Aero").
- **What it did is in the database**: `FM_Bridge_Cars` (the cars added), `FM_Bridge_Columns` (each column's rule,
  how much of it was the same, the error left, the rows it was measured on), `FM_Bridge_Names` and `FM_Bridge`
  (version and counts). Running the tool by hand prints the rules.

In the importer (`tools/fh6_car.py` and `tools/fh6specs.py`):

- `fm_only()` says whether a car is one of the added ones; `plan`'s notes say so.
- `fm_names()` gives the names, and `fh6_names()` puts them under FH6's own, so `list --game fm` shows all 682 cars
  by name.
- `fm_thumbnail()` reads this game's menu picture, and `make` uses it for any `--game fm` car without `--thumbnail`.
- `fh6specs.shared()` leaves the added cars out of the pairs its FH6-to-FH2 factors come from: those are to stay
  FH6's.

### Names and pictures

Neither needed decrypting.

- **Names**: `media\base\StringTables\EN.zip`, `Data_Car.str`. It is neither FH6's container nor FH2's: a head of
  0x98 bytes with the record count at 0x94, then {key, byte offset} pairs, the texts as UTF-16, and the same again
  for the keys' names (`IDS_DisplayName_<Id>`, `IDS_ModelShort_<Id>`). 1,422 texts for 711 cars; car 2859 is
  "#17 Rotek Racing TT RS" and "Audi #17 TT RS". `fm_db.read_names()` reads it.
- **Pictures**: `media\pcfamily\ui\textures\thumbnails.zip`, `thumbnail_<Id>_big.swatchbin`: 960 x 540 BC7 with a
  see-through background, FH6's swatchbin header, the blocks in plain rows and not in FH6's tiled order.

### How it was checked

| Check | Result |
|---|---|
| FH6's 705 cars, stock rows from the made database against FH6's own | all the same |
| The pairs `fh6specs.shared()` gives (the factors' source) | the same 178 |
| The 367 added cars, stock rows against this game's own database | every row kind there |
| Made twice from the same three databases | the same bytes |
| `plan MAZ_Furai_08` with and without `--game fm` | both run as before |

And how near the added cars' numbers land to FH2's own, on the 58 cars FH2 has too, after the importer's division
(FH6's own cars for comparison; median error, and the share within 10%):

| | FH6's cars (178) | Motorsport-only cars (58) |
|---|---|---|
| Gears, tyres, wheels, power, torque, redline | 0%, 97 to 100% | 0%, 93 to 100% |
| Weight block and centre of mass | 0 to 5%, 56 to 100% | 0 to 2.5%, 95 to 100% |
| Body drag | 0%, 59% | 0%, 98% |
| Spring rates | 11 to 12.5%, 37 to 40% | 7 to 8%, 62 to 66% |
| Damper rates | 13 to 21%, 28 to 42% | 9 to 11%, 44 to 56% |
| Anti-roll bars | 25 to 33%, 14 to 24% | 11 to 20%, 15 to 41% |
| Suspension stretch | 18.5%, 36% | 0%, 97% |
| 0-60 and braking distances | 4 to 6%, 66 to 83% | 5 to 14%, 42 to 81% |
| Body downforce (`BodyAeroForwardDownforce*`) | 78 to 83% | 270 to 375% |

Body downforce is the one that is worse: this game writes it with the other sign on many cars, and no single rule
fits. It was loose from FH6 already. That table was measured against FH2's own stock numbers, which were tuned by
hand on the few cars with real downforce; since 2026-12-16 downforce is copied as Motorsport has it (above).

### The first car: Audi #17 TT RS '16

`python tools/fh6_car.py make AUD_17_TTRS_16 --game fm`, built six times as the tool changed; the last is
`work\AUD_17_TTRS_16--fm\build-20261205-202339`. Not installed, not seen in game.

| | |
|---|---|
| Name | Audi #17 TT RS '16 (this game's own) |
| Pack, media name | `audi-17-tt-rs-fm`, `AUD_176_16` |
| Base car | FH2's `AUD_TTS_15` |
| Mechanical rows' template | `MIT_EclipseFF_95` (front-wheel drive, as this car is and the base car isn't) |
| Car | 380 hp, 390 lb-ft, 1,080 kg, 305 mm tyres on 18 in, class S2 |
| Front springs | 115.1 (Motorsport's 79.5 by its ratio to FH2, 0.69; by FH6's route it was 88.0) |
| Wing drag | 66.1, Motorsport's own (by FH6's route it was 181) |
| Collision hull | 4.44 x 2.00 x 1.21 m |
| Lights | 10 on 4 lamp models |
| Colours | 1, the base livery paint reading the car's livery picture |
| Menu picture | this game's own |
| Engine sound | FH2's `DON_D8GTO_13`'s, the FH2 engine most like it |
| FH2's contract check | 0 problems |
| Failed | none |

Until the stickers on a library's picture were mended (below), the wing failed on a `rubbertrim` material on its
`livery_sticker` mesh, which names no picture at all, and the base car's wing stayed.

Two more were planned and not built: the Cadillac #01 LMDh (`CAD_01_VLMDh_23`, on `FER_Enzo_02`) and the #96 BMW M4
GT3 (`BMW_96_M4GT3_23`, on `FER_F12_13`). Both plan without a stop.

### A batch of eight more

Built one after another the same evening, to find what breaks: one car of each kind this game has and FH6 hasn't.
`python tools/fh6_car.py make <car> --game fm`, nothing else given. None installed, none seen in game. The logs
are in `fm-probe\out\batch`.

| Car | Kind | Base car | Build | Result |
|---|---|---|---|---|
| Ford Fiesta '81 (`FOR_Fiesta_81`) | front-wheel-drive road car | FH2's own Fiesta | 17 min | 2 failed: the fender emblem and its `__SLOD` |
| #96 BMW M4 GT3 '23 (`BMW_96_M4GT3_23`) | GT3 | `FER_F12_13` | 9 min | all made |
| Cadillac #01 LMDh '23 (`CAD_01_VLMDh_23`) | hybrid prototype | `FER_Enzo_02` | 15 min | all made; 4 sticker models left out |
| McLaren #12 MP4/4 '88 (`MCL_12_MP44_88`) | Formula 1 | `MCL_F1_93` | 11 min | all made; its suspension arms aren't drawn |
| Bugatti Type 35 '26 (`BUG_Type35_24`) | pre-war | `FER_500TR_54` | 6 min | all made; its brake rotors left out |
| #43 Porsche 935/78 (`POR_1_935_78`) | rear-engined silhouette racer | `TOY_SupraRZ_98` | 19 min | all made |
| RAESR Tachyon Speed '19 (`RAE_Tachyon_19`) | electric | `MCL_F1_93` | 6 min | all made |
| NASCAR Camry '24 (`TOY_00_Nascar_24`) | stock car | `AST_One77_10`, then `CHE_SS_14` | 3 min | not installable on the first; all made on the second |

Every one got this game's name, menu picture, collision hull, lights, colours and mechanical rows, and FH2's
contract check found no problem in seven of the eight as built. The six with a base livery got the base livery
paint. The electric car went the importer's electric route on this game's motor rows (1,251 hp, the Tesla's sound).

**The Fiesta against FH2's own.** FH2 has this car, so the build's numbers can be put beside FH2's:

| | The build | FH2's own Fiesta |
|---|---|---|
| Weight | 840 kg | 840 kg |
| Performance index, class | 0.273, D | 0.272, D |
| Spring rates | 36.8 front, 24.5 rear | 38.6 and 25.8 (5% under) |
| Front dampers | 2.79 bump, 4.23 rebound | 2.91 and 4.36 (3 to 6% under) |
| Rear dampers | 2.28 and 3.45 | 1.94 and 2.91 (15 to 19% over) |
| Front anti-roll bar | 6.54 | 6.18 (6% over) |
| Rear anti-roll bar | 7.85 | 4.12 (90% over) |
| Suspension stretch | 0.147 and 0.143 | the same |

The rear anti-roll bar is this game's own change to the car, not the conversion's: the front bar and the springs
of the same car land within 6%.

What broke, by cause:

1. **A sticker that reads a library picture** (4 of the 9 cars built so far). **Mended the same night: see
   "Stickers on a library's picture" below.** The livery step made FH2 maps from the pictures in the car's own zip
   only. A sticker material that reads a picture from the shared texture library had none, and the whole model went
   with it, the stickers that read the car's own picture too:
   - the Cadillac's rear bumper, fender and boot sticker models are left out. Each has one material on a flat white
     library picture (a plain-coloured sticker) or on a parts maker's logo (`mfr_partsbrands\dallara_006`), beside
     the ones on the car's own livery picture;
   - the TT RS's windscreen banner is left out, and its rear wing fails (a `rubbertrim` strip painted with the
     sticker material on the default pictures);
   - the Fiesta's fender emblems fail (`for_liverydecalsheet_56`; the car's zip has the grey sheet only).

   Where the sticker model is merged into a body part, the part fails and the base car's stays; where it is a
   model of its own, it is left out quietly.
2. **An open-wheeler's suspension.** **Mended the same night: see "An open-wheel car's suspension arms" below.**
   The importer left a car's `Suspension_a` model out because FH2 draws the base car's own. On the MP4/4, the
   Cadillac, the NASCAR and the Bugatti that is the visible wishbones, and the base car's are a closed road car's
   (which draws none).
3. **A model path too long for FH2.** **Mended the same night: see "Model paths too long for FH2" below.** The
   NASCAR's shared interior is at
   `scene\_library\scene\toy_00_nascar_alt_001\interior\centerconsole\centerconsolestructure_a.modelbin`; with a
   12-character media name that is 129 characters, and the longest a stock car has is 126 (the contract check's
   `[hang]`). The media name has to be as long as the base car's, so a base car with a shorter name is the way
   round: `--base CHE_SS_14` builds it with 0 problems (`build-20261205-190745`). The tool didn't pick one
   itself.
4. **Small ones.** The Bugatti's own brake rotors have no place at the base car's corners. Number plates
   (`plateEU_a`, `plateUS_a`) and the Fiesta's second side skirts are left out of the carbin (the plates are
   converted since 2026-12-07: "The number plate", below).

Not broken but worth knowing:

- **Engine sounds are far off on race cars**: the MP4/4 gets FH2's Audi RS4's, the M4 GT3 the Supra's, the
  Cadillac a Corvette's, the 935 the Yellowbird's.
- **The fastest cars sit at FH2's top**: the Cadillac, the MP4/4 and the Tachyon come out at performance index
  1.000.
- **Race cars have no upgrades**: the base car's are left out (16 to 19 parts), and the wing and front bumper are
  plain parts with their stock aero.
- This game gives the Cadillac and the MP4/4 the same stock spring rates (131 and 142 before conversion). That is
  its data, not the tool's.

### Stickers on a library's picture

Mended in `tools/fh6_car.py` and `tools/fh6_model.py` (copies from before: `.before-20261205-libstickers`). It is
FH6's sticker material too, so FH6's cars gain by it as well.

**What the sticker material does** (`livery_sticker.materialbin`, shader `car_livery`), by its parameters:

| Parameter | Hash | What it is |
|---|---|---|
| BaseColorAlpha | `0x98265a4c` | the picture |
| BaseColorTextureSwitch | `0x9b939c3c` | 1: the picture's colours. 0: one colour, the picture giving the outline |
| BaseColor | `0x1f0bba20` | that colour (linear) |
| Alpha | `0x698ca64f` | a mask picture, usually a plain white one. Read where it is the car's own (below) |

A material can leave any of them out. It then gets the shader's own: the picture
`defaultshaderb_diff_c595a526-f754-40c4-95ae-493d5d4aa351` (128 x 128: wooden planks and a Forza mark on its left
half, clear on its right), the switch on, and a light grey (0.791).

**What the importer now does** with a sticker material none of whose pictures is in the car's zip:

| The material | Made |
|---|---|
| Names a library picture, switch on | the picture as it is (the Fiesta's emblem sheet `for_liverydecalsheet_56`) |
| Names a library picture, switch off | its one colour, the picture's outline (the Cadillac's Dallara mark in dark grey; its black panels on a plain white picture) |
| Names no picture, switch off | its one colour, on the default picture's outline (the Giulia GTAm's green, white and red stripes) |
| Names no picture, switch on | a clear map: nothing is drawn (the TT RS's wing strip, the Viper ACR's stripes) |

The picture is looked for in FH6's library, then in this game's (`library_picture()`). Two materials on one picture
in two colours are two maps, so such a sticker is matched by its material's name (`--livery @<name>=...`), not by
its picture.

**Why the last two rows are as they are.** Measured on the top-detail meshes of every such material:

| | On the planks | On the clear half | Across both |
|---|---|---|---|
| No picture, one colour (FH6 26 meshes, this game 4) | 26 | 1 | 3 |
| No picture, the picture's colours (FH6 50, this game 35) | 16 | 23 | 46 |

One-colour stickers are put on the opaque half, as they would be if the default picture cut them out. The others
lie anywhere, so what the picture shows can't matter to them: the game must fill those in as it runs (a factory
stripe in a paint colour, or the layer the livery editor paints on). The importer can't know with what, and
drawing wooden planks on a bonnet would be worse than drawing nothing. Before the change those models were left
out whole, so nothing that showed is lost.

**Counted over both games** (`sticker_census.py`, `sticker_default_on.py`; a model is left out when one of its
sticker materials has no picture to make maps from):

| | FH6 | This game |
|---|---|---|
| Cars, sticker models | 705, 1,094 | 682, 2,405 |
| Models left out before | 129 | 225 |
| Models left out now | 10 (no library picture found for one of their stickers) | 0 |
| Cars with a model back | 55 | 72 |
| Materials: a library picture as it is | 47 | 188 |
| Materials: a library picture in one colour | 50 | 93 |
| Materials: no picture, one colour | 25 | 17 |
| Materials: no picture, clear | 28 | 68 |

**Checked by building** (not installed, not seen in game; the logs are in
`fm-probe\out\stickers`):

| Car | Before | Now |
|---|---|---|
| TT RS (`build-20261205-202339`) | the wing failed, the windscreen banner left out; 29 sticker materials placed | nothing failed; 36 placed |
| Cadillac (`build-20261205-194318`) | 4 sticker models left out; 16 placed | none left out; 28 placed |
| Fiesta (`build-20261205-204057`) | the fender emblem and its `__SLOD` failed; 18 placed | nothing failed; 20 placed, 8 of them in black (below) |

All three pass FH2's contract check with 0 problems. The made maps were decoded and looked at: the Dallara mark is
dark grey lettering on clear, the plain panels are opaque, the clear map has no opacity anywhere. The plans of a
car without such stickers are the same as before, byte for byte (the Furai from FH6, the M4 GT3 from this game).

**One-colour stickers on the car's own picture** (mended next, the same night; `own_sticker()`; the copy from
before is `fh6_car.py.before-20261205-ownstickers`). A sticker with the switch off on a picture in the car's zip
showed the picture's colours. It now gets a colour map of its one colour, as the library ones do, with one of two
outlines:

| The material | Outline | FH6 | This game |
|---|---|---|---|
| Its picture is the car's own | the picture's alpha | 23 | 71 |
| Its picture is a plain or default one and its mask is the car's own (or both are one file) | the mask's first channel | 12 | 13 |

That is 35 materials on 16 FH6 cars and 84 on 25 of this game's, and 21 and 44 more map pairs. Examples: the
Fiesta's black fading-dot side stripe on its grey decal sheet; the 911 Desert's brown stripes (a flat white picture
cut by `livery_003_alpha`); the Stratos' white lettering; the Silvia WTA's window stickers seen from inside, which
set no colour and so get the light grey (17 of FH6's 35 set none). Before, the mask kind was made from the mask
as if it were the sticker's picture.

Such a sticker is matched by its material's name, like a library one. Where the models that go into one part name
two stickers alike and they look different, both get the first one's maps and the plan says so; no car of either
game has that (`sticker_own_kinds.py`).

Checked on the Fiesta (`build-20261205-204057`, 0 problems): 8 of its 20 sticker materials are on the new map,
which decodes as colour (22, 22, 22) all over with the sheet's own outline. The 911 Desert, the Stratos and the
Silvia WTA were planned, not built. The plans of the Furai, the M4 GT3 and the TT RS are the same as before.

**Left as it was:**

- **A mask of the car's own on a picture of the car's own** (two files): the picture's alpha alone is the outline.
  None was looked for.
- **A mask on a sticker in the picture's colours** isn't read.
- **Four one-colour stickers that name no picture lie partly or wholly on the default picture's clear half** (a
  door sticker of the E-type Lightweight, a fifth of it; a strip on its body; the R88C's inner windscreen banner).
  They are cut there, as the rule says. If the game shows them whole, the rule is wrong for them.
- **A library sticker's shine** (the R32 WTA's chrome ones) is lost: it gets the decal material's.
- **Two source models of one part** with a sticker material of the same name on two library pictures would share
  the first one's maps. None was met.

### An open-wheel car's suspension arms

Mended in `tools/fh6_car.py` and `tools/fh6_model.py` (copies from before: `.before-20261205-suspension`). FH6's
open-wheel cars gain by it too.

**How FH2 draws suspension.** 25 of its 354 stock cars have a suspension model
(`Exterior\Suspension\suspension.modelbin`: the Atom, the Caterham, the X-Bow, the off-roaders, some old
Ferraris). Its meshes sit on
bones of the car's own (`boneControlArmLF`, `bonePushRodLF_001` and so on), which clips in the car's zip move
(`suspensionLF.gr2`, `suspensionTurnLF.gr2`). The other 329 draw none. An imported car keeps the base car's
skeleton and clips, so the importer left the suspension out: on a base car with none, nothing was drawn.

**What the importer now does.** For a car the source game's database marks open-wheel (`Data_Car.IsOpenWheel`), on
a base car that draws no suspension, the car's own suspension model is kept:

- it is converted like any model the base car has no place for (merged into the body on the ordinary route; a
  model of its own where the car is drawn by its own carbin, as `--game fm` cars are);
- every mesh is put on the base car's root bone, staying where it is on the car (`fh6_model.py --fixed`). Without
  that a mesh went on a base car's bone of the same name: the MP4/4's right front pushrod is on
  `boneStrutUpperRF`, which on the McLaren F1 is a door's gas strut;
- so the arms, pushrods, uprights and half-shafts show, at rest, and **don't move** with the wheels: not when the
  suspension travels, not when the front wheels steer.

`--suspension yes` asks for the same on a car the database doesn't mark (the Cadillac LMDh, the NASCAR). On a base
car with a suspension model of its own nothing changes: that one stays, because its clips fit its own arms.

`IsOpenWheel` is set on 71 of the 1,072 cars in the bridge database: 42 of FH6's and 29 this game alone has. It is
wider than single-seaters: buggies, trophy trucks and a few lifted trucks carry it too.

**Checked by building** (not installed, not seen in game; the logs are in
`fm-probe\out\suspension`):

| Car | Build | Result | The arms' outer ends, measured in the built model | The game's numbers |
|---|---|---|---|---|
| MP4/4 (`--game fm`, on `MCL_F1_93`) | `build-20261205-210659` | 0 problems; 304 meshes, all on root | 2.87 m apart front to rear; 0.86 m out at the front, 0.79 m at the rear | wheelbase 2.875 m; outer track 2.08 and 2.05 m |
| Bugatti Type 35 (`--game fm`, on `FER_500TR_54`) | `build-20261205-211010` | 0 problems; 439 meshes, all on root | 2.41 m apart; 0.61 m and 0.53 m out | wheelbase 2.40 m; outer track 1.355 m |
| BAC Mono (FH6, on `MCL_F1_93`) | `build-20261205-211351` | 0 problems; merged into `body_a` | not measured | |

So the arms end where the wheels are, a little inside the tyres' outer faces, and both sides mirror each other.
The plans of the Furai, the M4 GT3 and the Fiesta are the same as before, byte for byte. The Cadillac was planned
with `--suspension yes` (its `suspension_a` goes into `body_a`), not built.

**Left as it is:**

- **Nothing moves.** A wheel that rises or steers leaves its arms and upright where they were. On a stiff
  single-seater that is a few centimetres; on a buggy or a trophy truck with long travel it will show.
- **A base car with its own suspension** (the Furai's `FER_330P4_67`, FH2's own Atom) keeps it, whatever the car.
- **The Cadillac and the NASCAR** aren't marked open-wheel, so they need `--suspension yes`.
- Moving arms would need the car's own bones and FH2 clips made for them (FH6 and this game have no `.gr2`).

### Model paths too long for FH2

Mended in `tools/fh6_car.py` (the copy from before: `.before-20261205-paths`).

**The limit.** The longest model path a stock FH2 car's carbin has is 126 characters; the pack's check fails a
longer one (`[hang]`: untried). A car drawn by its own carbin (every `--game fm` car, a mod car, an FH6 car with
`--carbin fh6`) keeps each model at its own path, so a path is

    game:\media\cars\  +  the media name  +  \  +  the model's path from scene\ on  +  .modelbin

and the media name is as long as the base car's. That leaves the name `126 - 27 - the longest model path` characters
(`name_room()`). FH2's car names are 9 to 27 characters long.

**How many cars.** Measured on every car's carbin (`scripts\path_room2.py`, logs in `out\paths`):

| | FH6 (705 cars) | This game (682 cars) |
|---|---|---|
| Room for fewer than 9 characters (no FH2 car has a name that short) | 9 | 23 |
| Room for less than nothing (the path alone is too long) | 0 | 3 |
| Room for fewer than 14 characters | 24 | 57 |

The long part is always a platform's folder in the car's library:
`scene\_library\scene\for_88_mustangrtrfd_alt_001\exterior\primarylights\
glasslhl_a_for_25_mustangrtrfd_24__slod.modelbin` is 120 characters before any media name. 84 of FH6's cars and
101 of this game's draw from such a folder (nearly all from one, a few from two or three).

**What the importer now does**, for a car drawn by its own carbin:

1. **The library's platform folders are written short** where the base car's name leaves no room: `p1`, `p2`...
   in the folders' order (`lib_short()`, `own_rel()`). In a pack that folder is only one of the car's own, which
   the pack's carbin names, so its name is free. The plan says so: "model paths: the library folder
   toy_00_nascar_alt_001 written as p1 (...)". After that every car has room for 13 characters or more: 16 or
   more on all but the two RTR Mustang drift cars (13).
2. **Where that still isn't enough, a base car with a shorter name is taken**: the best fit of `bases()` whose
   name fits. The plan names the one passed over. Not when `--base` names one, nor when an installed pack of the
   car keeps its base: then the plan says the paths are too long and what length of name would fit.
3. A car whose paths fit as they are is planned and built exactly as before.

**Checked by building** (not installed, not seen in game):

| Car | Build | Base | Library folder | Longest path | Result |
|---|---|---|---|---|---|
| NASCAR Camry (`--game fm`, no `--base`) | `build-20261205-213238` | `AST_One77_10`, the best fit (12 characters) | `toy_00_nascar_alt_001` as `p1` | 110 (it was 129) | 0 problems; the same 102 model paths as before, 56 of them under `_library` |
| #25 Mustang RTR (`--game fm`, no `--base`) | `build-20261205-213649` | `LEX_LFA_10` (10): the best fit `FOR_MustangGT_15` (16) and three more were passed over | `for_88_mustangrtrfd_alt_001` as `p1` | 123 (148 under FH6's folder name on that base) | 0 problems in the check; see below |

The plans of the Furai, the M4 GT3, the Fiesta and the MP4/4 are the same as before, byte for byte.

**Found on the way, and mended after: a model named after its car.** The Mustang's build above ended with "1
failed: carbin (still names for_25_mustangrtrfd_24)". Its platform is shared by three cars, and the models that
differ are named after each (`glasslhl_a_for_25_mustangrtrfd_24`). `own_carbin()` looked for the source car's name
anywhere in the carbin it made, meaning to catch a path left in that car's folder, and a file name with the car's
name in it tripped that. 7 of this game's 682 cars draw such a model (the two RTR Mustangs, the Koenigsegg One:1,
the Huracan EVO, the 911 Turbo S '14, the Mustang Dark Horse and the Z Nismo) and none of FH6's 705, not counting
wheels, which carry the car's name in every one and go another way.

The check now leaves out the paths of the models the build made (their files are in the pack under those names)
and looks for the name in what is left (the copy from before: `fh6_car.py.before-20261205-namecheck`). Anything
else with the name in it is still caught: a path in the source car's folder, or a model named after the car that
wasn't made (`scripts\namecheck_try.py` on the built carbins: clean, caught, caught). Built again:

| Car | Build | Result |
|---|---|---|
| #25 Mustang RTR | `build-20261205-215949` | all made, 0 problems; its carbin is the same file, byte for byte, as in the build that reported the failure (12 model paths with the car's name) |
| Koenigsegg One:1 (on `KOE_Agera_11`, `koe_agera_alt_001` as `p1`) | `build-20261205-220751` | all made, 0 problems; 6 model paths with the car's name; longest path 109 |

### The first car in game: the Cadillac

On 2026-12-05 (22:52) the tester ran the Cadillac #01 V-Series.R in game: `build-20261205-223344` (`--game fm
--suspension yes`, on `FER_Enzo_02`, all made, 0 problems), installed as `cadillac-01-lm-fm` in
a test install. The platform gave it car Id 3037 and changed 206 database rows; no crash file. The tester's
words: "Seems to be looking GOOD", with five screenshots (cockpit, front, front three-quarter, rear, rear
three-quarter). The platform's log of the run is in `fm-probe\out\ingame-cadillac`.

What the screenshots show:

- **It loads and stands right.** Body, glass, wheels, wing and driver are in place, in the game world, by day.
- **Stickers are right.** The numbers, the windscreen banner, Dallara, Motul, Michelin, WeatherTech, Mobil 1, VP,
  the Bosch plate, Forza Motorsport and GTP are all drawn as pictures. No planks, no solid rectangles.
- **The cockpit is right.** The wheel with its display, the driver's hands on it, the dash and the side display.
- **The suspension's rods show** across the rear under the wing.

Seen there and not looked into:

- **One exhaust flame low on the right of the diffuser**, beside the two at the exhausts on the rear deck.
  **Looked into and mended: see "The stray exhaust flame" below.**
- **The rear-view screen is black.** Expected: its material (`backupcamerascreen`) has no FH2 equal.
- **A light grey box at the top right of the cockpit.** Not checked against the real car. **Likely found: the
  windscreen's sun strip, drawn from inside as paint. See "The windscreen banner seen from inside" below.**
  **Gone in game once that was left out ("The Cadillac in game again", below).**

Not answered by this run: the short library folder (`p1`; this car's paths fit as they are), how it drives and
sounds (the tester said nothing of either), the lights at night.

### The stray exhaust flame

Mended in `tools/fh6_car.py` (the copy from before: `.before-20261205-exhaust`). FH6's cars gain by it too.

**The cause.** A backfire flame comes out at each `carLocator_Exhaust_NNN` of the car's `Locators.xml`. The pack
keeps the base car's file and gave each locator *both cars have by name* the source car's place. The Enzo has
four exhaust locators and the Cadillac two:

| | 001 | 002 | 003 | 004 |
|---|---|---|---|---|
| The Enzo (x, y, z in metres) | -0.86, 0.25, -1.99 | -0.79, 0.26, -2.04 | +0.79, 0.25, -2.04 | +0.87, 0.25, -2.00 |
| The Cadillac | -0.36, 0.49, -1.16 | +0.36, 0.50, -1.17 | | |
| The pack as it was in game | the Cadillac's | the Cadillac's | the Enzo's | the Enzo's |

So two flames sat right, on the rear deck, and two stayed at the Enzo's right-hand pipes: low on the right of the
diffuser, two metres back, 8 cm apart, which reads as one flame in the screenshot.

**How common.** Stock cars have 0 to 18 exhaust locators (FH2: 70 cars with one, 194 with two, 72 with four;
FH6: 154, 312 and 150 of 705). Any car on a base with more than it has had stray flames, and any car on a base
with fewer lost some of its own. 13 FH2 cars and 6 of FH6's also spell the name `carLocator_exhaust_001`, which
the pairing by name missed altogether.

**What the importer now does** (`exhaust_locators()`): the pack has the source car's exhaust locators, as many as
it has. They are paired by their order, not their names; the base car's beyond the source's count are taken out;
the source's beyond the base car's are added as copies of the base car's first one with the source's name, GUIDs
and place. Nothing else in the file is touched. Two locators of one car often share a GUID in the stock files and
the count is free, so nothing keys on either.

**Checked** (`scripts\exhaust_try.py`): on every FH2 car's file as the base, against source cars with 0, 1, 2, 4
and 8 exhaust locators, the result has exactly the source's places and the rest of the file is byte for byte as
it was, on all 352 cars that have a locator list (the traffic bus and box truck have an empty file and are never
a base).

The Cadillac built again (`build-20261205-233920`): all made, 0 problems. Of its 297 files only `Locators.xml`
and `pack.ini` differ from the build seen in game (`pack.ini` now carries the car Id the game gave it, 3037).
`Locators.xml` has the two exhaust locators at the Cadillac's own pipes and 50 locators in all, where it had 52.
Not installed then. The next build was, and in game the stray flame is gone ("The Cadillac in game again", below).

**Left as it is:** the base car's `Audio_Exhaust`, `Audio_Engine` and `Audio_Intake` (where the sounds come from)
stay at the base car's places, as do its other locators the source hasn't got (the interior door handles, the
start button, the look-around points). A locator that belongs to one upgrade part in the source (`UpgradeInfo`)
keeps the base car's block, so it shows on every version. None of these has been looked at in game; the mend
itself has ("The Cadillac in game again", below).

### The sweep: every car FH6 hasn't got, planned

On the night of 2026-12-05 every one of the 338 cars FH6 has no zip for was planned (`fh6_car.py plan <car> --game
fm`), a log a car in `fm-probe\out\sweep` (`scripts\sweep_plans.py` runs it,
`scripts\sweep_sum.py` sorts it; `_summary.txt` there). A plan reads the car's zip, carbin, models, materials and
database rows and decides what goes where. It converts nothing, so **a plan that ends well is not a build that
ends well**.

**All 338 plan,** since the zip reader was mended on 2026-12-06 ("The zip reader mended", below). On the night
itself 330 did, and **the 8 that didn't all failed in the zip reader** (`tools/fmzip.py`, the LZX unpacker), on
one entry of the car's zip, before the importer proper starts:

| Car | What the reader says |
|---|---|
| `ACU_6_ARX05_20`, `DOD_StealthTurbo_96` | block type 0 |
| `POR_356A_56`, `ast_97_vantagegte_18` | block type 7 |
| `chv_00_b16_70` | block type 5 |
| `BEN_ContinentalSS_17`, `KTM_Xbow_13` | a Huffman code that overruns |
| `MAZ_RX7_97` | unpacked 533776 bytes, the zip says 574080 |

Block types 0, 5 and 7 are none LZX has: the reader had lost its place in the stream a block earlier, at a stored
block, and the other two kinds are the same thing seen later.

**What the 338 plans say:**

- **Long paths:** 23 cars have their library folders written short (`p1`...), two more take a shorter-named base
  as well (the two RTR Mustang drift cars), and none is left too long.
- **Suspension:** 22 cars get their own suspension model, fixed to the body (open-wheel, on a base that draws
  none). 62 others have a suspension model that is left out as before.
- **Stickers:** no plan has a sticker whose picture couldn't be found.
- **Materials with no FH2 equal in the map:** 4 different ones, on 38 cars, since thirteen were dealt with
  ("Materials the map hasn't got", below; 17 on 95 cars before). Each gets its folder's commonest FH2 material,
  so the car builds, but that part may look wrong.
- **Models left out,** over all the plans: 1,941 upgrade versions, 711 race parts, 676 proxies and skeletons, 353
  number plates, 179 livery models with no stickers in them, 82 suspension models, and a few dozen brake and
  wheel models the base car has no place for at its corners.
- **Bases:** 158 different FH2 cars. The race cars crowd onto a few: `FER_330P4_67` (20 cars), `NOB_M600_10` and
  `MCL_F1_93` (15 each), `FER_Enzo_02` (10).
- A plan takes 53 seconds on average, 133 at the most.

Twice that night an unrelated restart ended every Python process on the PC, and once the PC ran out of
memory; the sweep's driver plans such a car again, and every figure above is from a plan that ran to its end.

### The zip reader mended

Mended in `tools/fmzip.py` on 2026-12-06 (the copy from before: `fmzip.py.before-20261206-stored`), with one line
of `use_fm()` in `tools/fh6_car.py` (`.before-20261206-fmreader`).

**The cause: stored blocks.** LZX stores a stretch that won't compress as it is (block type 3). They are rare in
a car's files, about one entry in 2,500 has one that matters, and the reader had three things wrong about them:

| What the reader did | What the zips do | What went wrong |
|---|---|---|
| Took no padding when the block's header ended on a 16-bit word | 16 bits of padding there | The three offsets and every byte of the block read two bytes early. Where the block ends the entry, as most do, **the entry came out the right length with the wrong bytes, and nothing said so** |
| Skipped a pad byte after a block whose part *in that chunk* was odd | No pad byte, ever | The next block's header read a byte late: "block type 0, 5, 7", "a Huffman code that overruns" |
| Copied a block that ran past its chunk's end without a word | (the same fault, seen later) | "unpacked 533776 bytes, the zip says 574080" |

The first one is the worse find. **The reader never checked the CRC**, so besides the 8 cars that failed, **25
files of 25 other cars had been read wrong in silence** (`out\zipfix\crc-before.txt` names them): 14 texture
swatches and 11 models, the headlight glass of five cars among them. 24 of those cars are in the sweep; their
plans come out the same with the file read right.

**What the reader now does:** the padding and the pad byte as the zips have them; a stored block that runs past
its chunk is an error; and `read()` checks every entry against the zip's CRC and raises when they differ. The
importer's plain copy of a car's zip (`work\sources\game-fm`) carries the reader's version in its mark
(`fmzip.READER`, now 2), so each copy is written again the next time its car is planned or built.

**Checked:**

- the 35 entries that failed or came out wrong, each fix alone and together, by CRC (`scripts\zip_try.py`): the
  two changes together give 35 of 35; cabinet LZX's own rule (a pad byte after an odd block) gives 29;
- every entry of all 682 car zips through the mended reader: 182,001 LZX entries, none fails
  (`scripts\zip_verify.py`, `out\zipfix\v-all`);
- the texture library, the shader library and the thumbnails (37,419 LZX entries): none fails. The old reader had
  six of the texture library's pictures wrong (`out\zipfix\v-lib.log`: two wheel pictures, a brake disc, an
  interior and two badges). They are read from the zip each time, so no wrong copy is kept, and neither installed
  Motorsport car's build names one of them;
- the 8 cars plan, and the 25 cars with a wrong file plan again from copies written afresh; the 342 plain copies
  now in the work folder hold 85,253 entries, every one with the game's CRC (`scripts\zip_crc.py`).

**What was built from a wrong file.** Three of the 25 cars have builds in the work folder, none installed:
`AUD_17_TTRS_16` (the right headlight glass's far model), `MCL_12_MP44_88` (the fenders' shading picture) and
`POR_911GT3RS_23` from Motorsport (the gauges' picture). The two Motorsport cars that are installed, the Cadillac
and the #96 BMW M4 GT3, had every file read right.

**The three built again** with the mended reader (2026-12-06, `make <car> --game fm`): all made, 0 problems each.

| Car | Build | What the file read right changed in the pack |
|---|---|---|
| `AUD_17_TTRS_16` | `build-20261206-025512` | `glassRHL_a__SLOD.modelbin` (the same size, other bytes) |
| `MCL_12_MP44_88` | `build-20261206-030126` | Nothing: `fenders_a_AO.swatchbin` is the same to the byte. The wrong bytes were the picture's last 388, which the conversion doesn't carry over |
| `POR_911GT3RS_23` | `build-20261206-030358` | The gauges' picture (the same size, other bytes) |

Each new build also differs from its old one where the importer has changed since (the exhaust locators, an engine
sound bank, a few models), so the whole difference isn't the reader's (`out\zipfix\diff-*.txt`). Not installed.

### Materials the map hasn't got

The material map was measured on the cars FH2 and FH6 share, so a material only Motorsport's cars use isn't in it.
Such a one got what most of its folder's have, with a note in the plan. The sweep found 17 of them on 95 cars
(`scripts\mat_survey.py` lists where each is used, `out\materials\survey.txt`). Thirteen are dealt with
(2026-12-06; the copies from before: `fh6_model.py.before-20261206-oldpaint`, `fh6_car.py.before-20261206-mapextra`,
`fh6_car.py.before-20261206-banner`).

**Motorsport's older paint folder: the worse fault.** 34 of Motorsport's cars have models whose paint and stickers
name the library folder `_fmnext/carpaint`, which FH6's library hasn't got; its newer models name
`_fmnext/carpaint_default`. Motorsport's own material library (`media\base\cars\_library\Materials.zip`)
has both, and the MatIs on the older folder are filled as those on the newer are (`scripts\mat_paint.py`). The
importer knew only the newer names, so on those cars:

- **paint came out black plastic:** tow hooks on most, and whole panels on a few (a boot lid, bumpers, a bonnet);
- **sticker models were left out as "livery (no stickers in it)"**, so the car lost its livery there: 87 sticker
  models on 11 cars of the sweep, 42 of them the #33 Mercedes A-Class's.

`fh6_model.fh6_material_path()` now reads the five older names as the newer ones (`OLDER6`), so the map, the paint
zones and the stickers all see them:

| Motorsport's older name | Read as |
|---|---|
| `carpaint/carpaint` | `carpaint_default/carpaint` |
| `carpaint/carpaint_secondary` | `carpaint_default/carpaint_secondary` |
| `carpaint/carpaint_livery` | `carpaint_default/carpaint` (paint with a livery picture in it) |
| `carpaint/livery_sticker` | `carpaint_default/livery_sticker` |
| `carpaint/livery_transmissive` | `carpaint_default/livery_transmissive` |

**Seven stand-ins chosen by hand** (`MAP_EXTRA` in `fh6_car.py`, used by `fallback_options()`; no note in the
plan). Each has a stock FH2 MatI to copy:

| Motorsport's material | Cars | FH2 stand-in | Was | Why |
|---|---|---|---|---|
| `metal/bronze_ch1` | 17 | `brass_matte` | chrome | As `metal/bronze` in the map |
| `metal/heat_treated`, `heat_treated_2` | 8 | `titanium_tarnished_001` | chrome | Heat-coloured steel on exhausts and engines. By its name and pictures; **not seen** |
| `metal/magnesium_ch1` | 1 | `magnesium_rgh_001` | chrome | As `metal/magnesium` |
| `wood/wood_ch1` | 2 | `wood_004` | the same | As `wood/wood` |
| `wheel/wheel_paint` | 3 | `aluminum_rgh_dirty` | the same | As `wheel/wheelpaint` |
| `reflector/glass_reflector` | 4 | `gls_patternch1_005` | the same | As `reflector/reflector` |

**Checked.** The 95 cars plan again: none fails, the notes for the twelve are gone, 34 plans are the same and the
rest differ only there and in the sticker models that are now kept (`scripts\plan_diff.py`). Two cars built,
all made and 0 problems each:

| Car | Build | What shows in it |
|---|---|---|
| `MER_33_Aclass_17` | `build-20261206-035242` | 42 sticker models on FH2's livery paint with the car's 2 livery pictures (none before); its two older paint MatIs on `basematerials/carpaint` |
| `che_00_indy_25` | `build-20261206-040418` | 12 sticker models with 2 pictures; `heat_treated` on `titanium_tarnished_001`; `bronze_ch1` on `brass_matte` |

**Not seen in game.** Neither build is installed.

**The windscreen banner seen from inside: not drawn.** `carpaint_default/livery_transmissive` is what Motorsport
puts on the inside face of a windscreen banner or sun strip: 54 MatIs on 30 cars (`scripts\mat_banner_tally.py`,
`out\banner\tally.txt`).

- **42 are in sticker models** (`glassFIntLivery_a`), where the importer already left them out.
- **12 are in window and trim models, on 8 cars.** There the material got its folder's commonest, body paint: an
  opaque panel in the body's colour on the inside of the glass.

Where the twelve are, measured on their vertices (`scripts\mesh_where6.py`, `out\banner\where.txt`):

| Car | Model | What it is |
|---|---|---|
| `CAD_01_VLMDh_23`, `CAD_2_VLMDh_23`, `CAD_31_VLMDh_23` | the library's `pillarTrim_a` | A dark strip, 62 cm wide and 26 cm deep, along the top of the windscreen |
| `lam_63_lmdh_24` | `glassFInt_a` | A dark strip, 68 by 20 cm, along the top of the windscreen |
| `POR_1_919_17` | `glassFInt_a` | A light strip, 71 by 35 cm, along the top of the windscreen |
| `BMW_24_M6_17` | `glassFInt_a` | Two strips along the top of the windscreen: a dark one (134 by 36 cm) and a light one with the livery picture (112 by 19 cm) |
| `BMW_24_M6_17` | `glassLRInt_a`, `glassRRInt_a` | A small sticker on each rear side window (11 by 6 cm) |
| `GIN_6_LMP1_19` | `glassLFInt_a`, `glassRFInt_a` | A dark strip, 50 cm long, along the top of each side window |
| `DOD_ShelbyOmniGLHS_86` | `glassFInt_a` | Named `frame` and as large as the windscreen: likely the glass's border, put on this material by mistake |

**This is likely the light grey box seen at the top right of the Cadillac's cockpit.** The strip is there, centred
on the car, and it was drawn in FH2's cabin paint with no paint zone of its own. Its colour in that build wasn't
checked, so "likely" and not "proven". **Proven since:** with the strip left out the box is gone in game
(2026-12-06, "The Cadillac in game again", below).

`MAP_EXTRA` now gives the material `-` (not drawn), so its meshes are left out of every model, as they were of the
sticker models. Not chosen: drawing the dark strips black, as the glass's black frame is. That would be closer to
Motorsport, which draws them near black and about four-fifths opaque (my reading of the MatI's 0.8, not proven),
but no FH2 car has such a strip and the sticker models' rule was already to leave it out. It is one entry to
change if wanted. The Dodge's windscreen border is left out with the rest.

**Checked.** The eight cars plan again, none fails, and the note is gone from each (the three Cadillacs keep the
camera screen's note): `out\banner\plans`. The other differences from their plans of the night before are
other work on the control arms and drums. One car built, all made and 0 problems:
`CAD_01_VLMDh_23`, `build-20261206-085649`. In its `pillarTrim_a` the strip's mesh is at no level of detail
("not drawn: the meshes of MatI(s) [17]"), and the same in the `__SLOD` model. This build also has the car's own
engine sound bank (`PG_CAD_01_6_23_FM.bank`) and the mended exhaust points, which the pack installed then hadn't.
Installed at 10:00 and run in game that afternoon ("The Cadillac in game again", below).

**The four left,** each still on its folder's commonest, with its note:

- **`specialcase/backupcamerascreen`** (22 cars): a screen that shows a camera, in a navigation screen, a
  rear-view mirror or the gauge cluster. It stays black (`backfacinggeo`), which reads as a screen that is off.
  Where it is the rear-view mirror (5 cars, the Cadillac among them), FH2's working mirror
  (`specificuse/mirrorcenter`) might do better, but whether the mirror picture lands right on a screen's mesh is
  something only the game can show.
- **`wheel/mfr_wheel_badge_nonmetal_ch1`** (15 cars): a wheel's centre badge. The badge converter takes it where
  it has pictures; the stand-in (`aluminum_rgh_dirty`) is for the rest. Not looked into further.
- **`specialcase/position_light_01`** (3 cars): the lit position panel on a side window. Black.
- **The Lola T163's own livery paint** (1 car): its plan also says the car's base livery paint is made from it,
  so the note is idle: a build makes the paint from it ("A sample of thirty built", below).

### The two games' libraries compared

A Motorsport car is made on FH6's libraries: `use_game()` keeps FH6's folder for the materials and the shared
pictures, and only the car's own zip is Motorsport's. So whatever FH6's libraries haven't got was quietly missing
from every such car. On 2026-12-06 both libraries were set side by side to find out what that is. In short: the
materials are near enough the same, and **the pictures are not: FH6 has 14,323 of Motorsport's 34,287 library
pictures**. The importer now looks in Motorsport's library for the rest wherever it reads a library picture.

**Materials** (`scripts\mat_libcmp.py`; `out\libcmp\libcmp.txt` and `detail.txt`). Motorsport's
`media\base\cars\_library\Materials.zip` has 2,874 materials:

| | Materials | What it means for a Motorsport car |
|---|---|---|
| In FH6 with the same shader and the same values | 798 | Nothing |
| In FH6 with other default values | 164 | See below |
| In FH6 on another shader | 7 | `_fmnext/wheel/wheel_paint` differs in no value. The other six (tyre sidewall text, the whitewall tyre, a number plate's light, `multiswatch`, `nodraw`, one Monte Carlo colour) were not looked into |
| Not in FH6 | 1,905 | 1,669 are factory colours (`carcolors`, read from Motorsport already: "This game's factory colours"); 5 are the older `_fmnext/carpaint` folder (handled: `OLDER6`); 4 are makers' paints no model names; the other 227 are in folders older than `_fmnext`, and none came up without a stand-in in the sweep's plans |

Of the 164 with other default values, the ones in `_fmnext` outside the paint folders were read one by one
(`detail.txt`). None of the values that differ is one the importer takes from the library: a tint mode's fourth
number, fabric switches, carbon fibre tiling, a glass tint on the side and rear windows and the reflector, and
label and gauge values. **Not read one by one:** the 38 `usercustomizable`, the 29 `carpaint_calibrated` and the 35
`genericassetmaterials` ones, which were only counted.

**Pictures** (`scripts\tex_libcmp.py` and `tex_survey.py`; `out\libcmp\tex.txt`, `tex-survey.txt`). FH6's
`media\cars\_library\Textures.zip` lacks 19,964 of Motorsport's library pictures by file name: makers' badges
(7,521), brake and wheel detail, wheel makers' badges (1,163), sponsor logos (947), model and trim names, grilles
(301) and more. **320 of the 338 cars name at least one of them**, 7,506 times in all. By the material that names
them:

| Material (`_fmnext/…`) | Cars | What the pictures are | The importer |
|---|---|---|---|
| `badge/mfr_badge_ch1` | 263 | Makers' and trim badges | Read already (the badge converter, 2026-12-04) |
| `label/label_ch1`, `label_metallic_ch1` | 118, 60 | Symbols, parts brands | Read already |
| `detail/screw_ch1` | 82 | Screw heads | Not read: FH2's own screw material stands in |
| `glass/glass_detailed_ch1` | 59 | Lens patterns, light glows | **Now read** |
| `detail/detail_ch1`, `detail_metallic_ch1` | 50, 26 | Honeycomb and other patterns | Read already where the badge converter takes the material |
| `lamp/emitter_ch1` | 47 | Light glows and buckets | **Now found by name** where the lens reader looks |
| `badge/mfr_fabric_ch1` | 45 | Woven badges | Read already |
| `specialcase/interiorlod1` | 45 | The cabin's far-away picture | **Now read**: 32 cars had no other |
| `wheel/mfr_wheel_badge_ch1` and `_nonmetal_ch1` | 36, 7 | Wheel centre badges | Read already |
| `carpaint_default/livery_sticker` | 32 | Sponsor logos | Read already ("Stickers on a library's picture") |
| `wheel/wheelpaint_ch1` | 19 | A badge on painted wheels | Not read: the wheel paint stand-in has no picture |
| `specialcase/gaugeface_ch1` | 14 | Dial faces | **Now read** |
| `detail/grille`, `grillebackground_ch1` | 11, 3 | Grille patterns | **Now read** for a fine grille's see-through pattern (4 pictures on 5 cars) |
| 15 more materials | 6 or fewer each | Gas caps, defrost lines, stitches, brake discs | Not looked at one by one |

Another 544 uses name a picture neither library has. They are placeholders (`defaultshader_…`,
`ch1_normao_diffopac_…`) that Motorsport doesn't ship either.

**What was wrong before, and is mended** (all in `tools/fh6_car.py`; backups
`fh6_car.py.before-20261206-fmpictures` and `fh6_car.py.before-20261206-fmlod`):

- **Dials.** 14 cars' dial faces are library pictures only Motorsport has (`BMW_25_30CSL_75`, `CHE_Camaro1LEFE_18`,
  `CHE_Camaro_16`, `FER_72_512BBLM_82`, `FOR_2_CapriTurbo_81`, `HOL_MonaroGTS_73`, `JAG_2_XJR9_88`, `MAZ_RX7_97`,
  `MER_C63AMGCoupeFE_16`, `POR_17_962C_87`, `POR_1_935_78`, `POR_78_935_78`, `POR_RaymondFE_17`,
  `SUB_WRXSTiS209FE_19`). Their dials came out as FH2's blank stand-in, with the note "gauge faces: FH6's have no
  gauges picture of their own; the stand-in stays". Now they get their own, day and night.
- **Lens patterns.** A headlight's or tail light's pattern picture that only Motorsport has was "none known to be
  it" and the stand-in's pattern stayed. `FOR_Fiesta_81` now has three patterns made where it had one.
- **The cabin from far away.** 45 cars' low-detail cabin material names its colour or light picture in
  Motorsport's library (the `lod` folder). For 13 the importer found another among the car's own files; **32
  kept the base car's cabin picture**, so from a distance the cabin was another car's
  (`out\libcmp\lod-reads.txt` lists them). Now the named picture is read.
- **Fine grilles.** A grille finer than FH2 shows see-through takes the base car's alpha plastic with the car's own
  hole pattern. Four of those patterns are only in Motorsport's library (`che_camarossfe_69`, `JAG_FTypeCoupe_15`,
  `BUG_Chiron_17`, `BUG_Divo_19`, `NIS_Z_23`); without the picture the grille was made solid. Naming the picture
  is not enough, though: the grille must also be fine and the base car must have an alpha plastic, and none of
  the five has both (below).
- **A picture's mean colour,** used to set a stand-in's colour, was not known for these pictures.

How: one new function, `fm_library_pictures()`, opens Motorsport's library (with `fmzip`) only while a Motorsport
car is made (`use_fm()`'s `source_game`), and the readers that knew only FH6's library fall back to it:
`fh6_library_texture()` (dials, lens pictures and every `lib:` picture), `fh6_library_names()`, `picture6_mean()`,
`Model.alpha_mesh()` and `Model.fh6_lod_maps()`. FH6's library still comes first. An FH6 or FH5 car's build never
goes there, so nothing changes for those.

**Checked.**

- Plans, with the changed tools (`out\libcmp\plans`): all 14 dial cars and 10 of the grille cars plan, none fails,
  and each dial car's plan now has "1 dial pictures: lib:…" and "gauge faces: FH6's own dials".
- Builds, all made and 0 problems (`fm-probe\bsweep\out2` and `out3`):
  - `BMW_25_30CSL_75`: its dials are made from Motorsport's `bmw_25_30csl_75_gauges_basecoloralpha`. Built before
    the cabin change, its log said "LOD map DIFF: the FH6 car has none, so BMW_M5E28_88's stays"; built again after
    it, "LOD map bmw_25_30csl_75_interior_basecoloralpha_b8c2uyo.swatchbin as …" and the same for the light
    picture.
  - `POR_1_935_78`: dials from `por_1_935_78_gauges_basecoloralpha`, and the cabin's far-away pictures from
    `por_1_935_78_interiorlod_basecoloralpha` and `…_emissive`, where the check before found none.
  - `NIS_Z_23`: builds, but its base car (`POR_911GT2_12`) has no alpha plastic, so its fine grille is the solid
    one whatever the picture. The four patterns were read and decoded on their own instead
    (`scripts\grille_pics.py`, `out\libcmp\grille-pics.txt`). **No build uses one on a grille, and none of the
    five cars will as they are** ("A car with the later fixes, installed", below): the change is right offline
    and idle.
- **Not seen in game.** None of these builds is installed.

### A sample of thirty built

Until 2026-12-06 only a dozen or so Motorsport cars had been built (the first car, the batch of eight, the
Cadillac and a few for the material work); the rest of the 338 were only planned. Thirty more were picked for
breadth and built, to find what building turns up that planning doesn't. **All thirty are built whole with 0
problems: 26 at the first go, and four on a second build** (three had been caught by the PC running out of
memory, one by an empty model that the live importer already leaves out).

How they were picked (`scripts\sweep_pick_fm.py`): from the 338 plans, greedily, each pick the car whose base car
and kinds of note are on the most cars not covered yet. So the common bases and remarks came first and the rare
ones after. The builds ran two at a time with `scripts\sweep_builds.py` on a copy of the tools taken at 10:37
(`fm-probe\bsweep`; a log, a report and a plan for each car in `bsweep\out`, a tally in
`out\libcmp\bsweep-count.txt`). Nothing was installed.

| Car | Base car | Seconds | Result | Own engine bank |
|---|---|---|---|---|
| `she_gt500_67` | `CHE_CamaroIROCZ_90` | 1279 | all made, 0 problems | yes |
| `hyu_98_elantratcr_21` | `LEX_RCF_15` | 1119 | all made, 0 problems | yes |
| `CAD_CTSVWagon_14` | `LEX_GS350_13` | 1620 | all made, 0 problems | yes |
| `FOR_02_RileyDP_15` | `PAG_ZondaCinque_09` | 1051 | all made, 0 problems | yes |
| `PEU_7_308TCR_18` | `HYU_Veloster_12` | 849 | all made, 0 problems | yes |
| `AUD_TTRS_20` | `AUD_TTS_15` | 496 | all made, 0 problems | yes |
| `FOR_GT40_64` | `FER_330P4_67` | 502 | all made, 0 problems | yes |
| `CHR_GTX_71` | `CHR_GTX_71` | 580 | all made, 0 problems | yes |
| `MRC_CougarEliminator_70` | `FOR_MustangBoss302_69` | 562 | all made, 0 problems (second build; the first ran out of memory) | yes |
| `hyu_elantran_22` | `SUB_WRXSTI_15` | 809 | all made, 0 problems (second build; the first lost one model to the memory shortage) | yes |
| `LOT_ElanSprint_72` | `FER_250TestaRossa_57` | 366 | all made, 0 problems (second build; the first ran out of memory) | yes |
| `ACU_NSX_16` | `AUD_R8Plus_13` | 877 | all made, 0 problems | no |
| `BMW_24_M6_17` | `AST_Vanquish_13` | 582 | all made, 0 problems (second build; the first failed on the empty model) | yes |
| `LOL_10_T163_69` | `FER_330P4_67` | 303 | all made, 0 problems | yes |
| `NIO_EP9_16` | `TOY_SupraFast7_98` | 283 | all made, 0 problems | no |
| `CAD_31_DPiVR_21` | `FER_Enzo_02` | 373 | all made, 0 problems | yes |
| `POR_1_919_17` | `PAG_ZondaCinque_09` | 474 | all made, 0 problems | yes |
| `GIN_6_LMP1_19` | `FER_Enzo_02` | 483 | all made, 0 problems | yes |
| `HOL_22_CommodoreVF_17` | `NIS_GTR_12` | 653 | all made, 0 problems | yes |
| `toy_markii_97` | `MIT_GalantVR4_92` | 609 | all made, 0 problems | yes |
| `CHE_Camaro1LEFE_18` | `FOR_MustangGT_15` | 686 | all made, 0 problems | yes |
| `CHE_Camaro35thAnniversary_02` | `FOR_MustangSVTCobraR_93` | 672 | all made, 0 problems | yes |
| `ast_97_vantagegte_18` | `FER_F12_13` | 645 | all made, 0 problems | yes |
| `MAS_8CTF_39` | `FER_500TR_54` | 507 | all made, 0 problems | yes |
| `hol_commodorevn_91` | `SUB_WRXSTi_05` | 736 | all made, 0 problems | yes |
| `FOR_Fiesta_81` | `FOR_Fiesta_81` | 744 | all made, 0 problems | yes |
| `HOL_10_CommodoreVF_13` | `NIS_GTR_12` | 555 | all made, 0 problems | yes |
| `LOT_5_77_76` | `MCL_F1_93` | 442 | all made, 0 problems | yes |
| `GTA_Spano_16` | `LAM_DiabloSV_97` | 685 | all made, 0 problems | yes |
| `PON_TransAm_02` | `pon_transamgta_87` | 742 | all made, 0 problems | yes |

**What went wrong, and why.**

- **Three builds were hit by the PC running out of memory** at about 11:48 (`MRC_CougarEliminator_70` and
  `LOT_ElanSprint_72` stopped; `hyu_elantran_22` lost one model). Not the cars: a third build of mine was running
  beside the sweep's two and two other sweeps, and each build starts 16 to 20 helper processes.
  All three were built again, two at a time with nothing else of mine running, and came out whole
  (`bsweep\out-retry`).
- **`BMW_24_M6_17`: one model failed**, `glassRFInt_a`, the right front window seen from inside. Motorsport's own
  file is empty there (a skeleton and no mesh; the `__SLOD` twin has the pane), and the model step stopped on it,
  so the base car's pane would have stayed in the cabin. The live importer already leaves an empty model out
  (`model_empty()`, other work for an FH5 car, added after the sweep's copy was taken).
  Built again with the live tools, the plan says "glassRFInt_a: an empty model (a skeleton and no meshes):
  nothing to draw", the `__SLOD` twin takes the pane's place, and all is made. Two more Motorsport cars have an
  empty model, both a `pedals_a__SLOD`:
  `EW_T1G_67` and `FOR_17_FocusST_14` (`scripts\empty_models.py`, `out\libcmp\empty-models.txt`).

**What the builds' notes showed that the plans' hadn't.**

- **Chrome suspension arms on 159 cars, mended.** Motorsport's library control arms have their steel on
  `exterior_metal/metal_rgh_dirty`, a material in one of the older library folders that FH2 hasn't got. Such a
  material gets FH2's of the same name, else its kind's commonest, which for metal is chrome. The note for it
  ("FH2 hasn't got it, so basematerials/chrome") is worded unlike the ones the material sweep counted, so it was
  missed there; it is on 159 of the 338 plans (`out\libcmp\older-notes.txt`). FH2's own cars paint their control
  arms `basematerials/blkpaint_lgl` (black, low gloss; the MatI is named `steel` on them too), so that is now the
  stand-in: one more entry in `MAP_EXTRA`, which the older-folder rule now reads for a Motorsport car (backup
  `fh6_car.py.before-20261206-fmarms`). An FH6 or FH5 car's build is untouched. Built with it, all made and 0
  problems: `FOR_Fiesta_81` (two arms) and `MRC_CougarEliminator_70` (four), whose arms now read
  "exterior_metal/metal_rgh_dirty.materialbin -> basematerials/blkpaint_lgl.materialbin" where the builds before
  had chrome. **Not seen in game.**
- **Left as they are,** each on a handful of cars: other older-folder metals that also fall to chrome
  (`exterior_metal/metal_satin_dark` on 2 cars, five `interior_metal` ones on 1 each) and older plastics that fall
  to black plastic. `exterior_misc/rubber_smooth` (149 cars, the arms' rubber) rightly gets FH2's `rubber_smooth`.
- **Two badges kept their stand-in because the game doesn't ship their picture:** `NIO_EP9_16`'s antenna symbols
  name an `…_embossed_opac_…` picture where its zip has `…_alpha_…`, and `HOL_22_CommodoreVF_17`'s wheel face
  names `hol_symbols_001_…`, which is in neither library nor the car. Nothing to mend.
- **The Lola T163's own livery paint** (one of "the four left" above) is fine: the build makes the car's base
  livery paint from it ("1 of its own (lol_10_t163_69_liveries_002: a base livery paint, FH6's picture on it)").
- **The windscreen banner's inside face** is left out in `BMW_24_M6_17`'s three window models and `POR_1_919_17`'s
  and `GIN_6_LMP1_19`'s, as planned ("not drawn: the meshes of MatI(s) …").

### The Cadillac in game again

On 2026-12-06 (15:44 to 15:48) the tester ran the Cadillac again in a test install: `build-20261206-085649`,
installed at 10:00 as `cadillac-01-lm-fm` over the build of the night before (saves backed up to
a save backup). It differs from the build first seen in three things: the exhaust locators
are at the car's own pipes, the windscreen banner's inside face is left out, and the engine sound is the car's
own bank. The tester's words: "the cadillac test went well! sounded good, looked good and the backfire was
remedied".

- **The stray exhaust flame is gone** ("The stray exhaust flame", above). So pairing the exhaust locators by
  their order and taking out the base car's spare ones is right in game, on a car with fewer than its base.
  Not seen: a car with more exhaust locators than its base, where the importer adds some.
- **The car's own engine sound plays,** and sounds good to the tester: the second Motorsport car heard, after the
  M4 GT3. The platform there is a 2.9.2 test build that adds pack sound paths; its log says
  "cadillac-01-lm-fm: PG_CAD_01_6_23_FM.bank: 4 sound path(s) added".
- **It looks good, and the grey box at the top right of the cockpit is gone** (asked afterwards: "Yes, gone").
  So the box was the banner's inside face, and leaving it out is right in game ("The windscreen banner seen from
  inside", above).
- **The log** (kept in `fm-probe\out\banner\run-20261206-1548`): the pack's 4 files linked afresh, 206
  database rows changed as before, no crash file.

Not in this build, so not answered by the run: the changes made later that day (this game's library dials, lens
and grille patterns, the cabin's far-away picture, the control arms' paint). Still not answered for any car: the
lights at night, how it drives, the rear-view screen (black, as expected).

### A car with the later fixes, installed

The tester asked for a car with that day's later fixes, built and installed. Picked from the 24 plans in
`out\libcmp\plans` as the one that uses the most of them: the #72 N.A.R.T. Ferrari 512 BB/LM
(`FER_72_512BBLM_82`, on `FER_GTO_84`, mechanical rows `RUF_Yellowbird_87`'s). No one car uses them all: the five
cars with a grille pattern only Motorsport has (`JAG_FTypeCoupe_15`, `BUG_Chiron_17`, `BUG_Divo_19`,
`che_camarossfe_69`, `NIS_Z_23`) have their own dials and cabin pictures.

`build-20261206-160411`, with the live tools: all made, 0 problems, about eight minutes. Installed at 16:12 as
`ferrari-72-bblm-fm` in a test install. The logs
are in `fm-probe\out\fixes-car`. What the Ferrari build's log shows of each fix:

| Fix | In this build |
|---|---|
| Dials from Motorsport's library | "1 dial pictures: lib:fer_512bblm_78_gauges_basecoloralpha_3qn3qzn.swatchbin (2048x2048 bc7, with night picture)" |
| The cabin from far away | Both pictures found in Motorsport's library (`interiorlod_diff_4a491a0f…`, `interiorlod_lite_56210cb9…`) and made the base car's two LOD maps; before the fix this car found none |
| Control arms' paint | 4 control arm models on `basematerials/blkpaint_lgl`, none on chrome |
| Lens patterns | Not used: its two patterns are ones FH6 has |
| Fine grille patterns | Not used: the car has no fine grille |

**The fine-grille change can't be shown on any of the five cars.** Three more were built that afternoon to find
one that uses it (live tools; logs in `fm-probe\out\fixes-car`), and none does:

| Car | Base car | Build | Its grille |
|---|---|---|---|
| `JAG_FTypeCoupe_15` | `JAG_FTypeCoupe_15` | `build-20261206-163150`, 0 problems, 2 parts failed | Not fine: no "repeats a metre" line, so FH2's own grille plastic at this game's tiling |
| `BUG_Chiron_17` | `BUG_VeyronSS_11` | `build-20261206-165541`, all made, 0 problems | Fine (229 repeats a metre against 111), but the base car has no alpha plastic: "the solid one" |
| `che_camarossfe_69` | `CHE_CamaroSS_69` | `build-20261206-165549`, all made, 0 problems | Not fine |
| `NIS_Z_23` | `POR_911GT2_12` | the sample's | Fine (313), but the base car has no alpha plastic: the solid one |
| `BUG_Divo_19` | `BUG_VeyronSS_11` | not built | The Chiron's base car, so the solid one if it is fine |

The pattern is only put on a grille that repeats more finely than FH2 shows see-through, and only where the base
car has an alpha plastic to carry it. In the sample of thirty, 12 builds had a fine grille and only the two on
`SUB_WRXSTI_15` took that path (with a pattern FH6 has); every other fine grille was the solid one. So reading
Motorsport's four patterns is right offline (they decode) and changes no car as built. It would show only on a
base car chosen for its alpha plastic (`--base`), which no car here needs. None of these three is installed.

The Jaguar's two failed parts are its front calipers, `JAG_caliperLF_015` and `JAG_caliperRF_015`: after "moved
by [0, -0.0728, -0.0071], scaled x0.9919" the placing step says "place: A isn't a turn (mirrored or not,
uniformly scaled or not)", and FH2's own F-Type calipers stay there. The rear pair place ("already where FH6 has
it").

**Looked into and mended.** Motorsport's own carbin draws the F-Type's front calipers squashed:
the matrix is 1, 0.976, 1 down its diagonal (2.4% less tall), 7.3 cm lower and 0.7 cm further back than FH2 draws
its own, and the right one turned half round as well. `fh6_model.py`'s `place` step took only a turn, mirrored or
scaled alike on every axis, because FH2's carbin matrices are rigid and a scale has to go into the vertices. A
scan of all 682 of Motorsport's carbins (`scripts\caliper_scan.py`, `out\caliper\fm-calipers.txt`): 2,580 caliper
places, 7 of them not such a turn, on 4 cars:

| Car | Calipers | Stretches |
|---|---|---|
| `JAG_FTypeCoupe_15` | both front | 1, 1, 0.976 |
| `AUD_S1_15` | both rear | 1, 1, 0.891 |
| `BMW_323Sport_00` | left rear | 0.963, 0.963, 0.776 |
| `POR_911GT3RS_18` | both rear | 1.2, 1.1, 1.1 |

`place()` now takes such a move (backup `fh6_model.py.before-20261206-placesquash`; `scripts\edit_placesquash.py`):
the vertices take the matrix as it is, a normal goes by its inverse transpose and a tangent by the matrix, each
kept as long as it was. A stretch under a half or over two is still refused. Tried on the Jaguar build's four
caliper models (`scripts\place_try.py`, `out\caliper\place-try.txt`): both front ones place, the model's box
lands where the corners moved say to the last digit shown, and normals and tangents stay 0.999 to 1.001 long. A
plain turn, a scaled one and a mirrored one give the same bytes as before the change, so no other car's build
differs. **Built again with it** (`build-20261206-174145`, log `out\fixes-car\import-JAG_FTypeCoupe_15-2.log`):
all made, 0 problems, both front calipers "moved by [0, -0.0728, -0.0071], scaled x0.9919" with no refusal, the
rear pair "already where FH6 has it". Installed at 18:18 into a test install, as
`jag-f-type-r-15-fm`; not seen in
game yet. The other three cars haven't been built
at all, and FH6's and FH5's carbins weren't scanned.

### A test drop: the BMW M Hybrid V8

The tester asked for a test drop of the #25 BMW Team RLL M Hybrid V8 (`BMW_25_MHybrid_23`, a car FH6 hasn't got; on
`FER_Enzo_02`, as the Cadillac). `build-20261206-170850`, live tools, all 104 models made, 0 problems; the log is
in `fm-probe\out\bmw-mhybrid`. The drop is test drop `CarPack-25-m-hybrid-23-fm-0.1-first`
(the pack, 7 files and 85.7 MB; hashes; the build's report; a README). Not installed: the tester installs a drop.

It has its own engine bank (`PG_BMW_25_6_23_FM.bank`, Motorsport's `V8_BMW_LMDH` in `MCL_650S_15`'s events), two
exhaust locators of its own with the Enzo's third and fourth taken out, its own far-away cabin pictures, and 28
sticker models. Its fine grilles (518 repeats a metre) are the solid plastic, the Enzo having no alpha plastic.

Installed at 17:22 in a test install, and **driven in game by the tester the same
evening**, in a second test install, where they had copied the pack (17:29 to 17:39; that
install's platform is 2.9.2, API 12). Its log: the pack's 4 files linked, "PG_BMW_25_6_23_FM.bank: 4 sound path(s)
added", "BMW_25_6_23 is car 3031 from now on", 206 database rows changed, no crash file. The tester drove it and,
asked how it looked and sounded, said "All good": the second Motorsport car seen and heard in game after the
Cadillac, and the third with its own engine bank heard (with the M4 GT3). Nothing was looked at point by point,
so the README's list (flames, the cabin from far away, the windscreen's top) stands as not picked out
one by one. The log is in the drop's `logs`.
(The two launches of the first test install at 17:22 and 17:24 never reached the game; I first took that for the test.)

It also has an engine bank of its own (`PG_FER_726_82_FM.bank`, Motorsport's `F12_FER_Forghieri` in the GTO's
events). One stand-in to know about when looking: the rear wing's one material is `exterior_metal/metal_brushed`,
which FH2 hasn't got, so the wing is chrome (this one car of the 338; one of the metals left as they are, above).

**Loaded in game, not reported on.** The pack was in a test install for the tester's run of 16:38 to 16:54 (its
log: 4 files linked, "PG_FER_726_82_FM.bank: 4 sound path(s) added", "FER_726_82 is car 3030 from now on", 279
rows changed, no crash file; kept in `fm-probe\out\fixes-car`). Whether the tester looked at this car
in that run, and what they saw, isn't known.

### A test build: the Mustang GT3

Asked for on 6 Dec 2026 and built at 21:40 with the game closed and no other build running:
`fh6_car.py import FOR_00_MustangGT3_24 --game fm --install no`, into
`work\FOR_00_MustangGT3_24--fm\build-20261206-214024`. All made: 112 models and 58 showroom LODs, and the check of
the models and FH2's contract found 0 problems. The log is
`fm-probe\out\mustang-gt3\import-FOR_00_MustangGT3_24.log`.

Installed at 21:46 into a test install, as `ford-mustang-gt3-fm` (the installed files equal the build's, 77,298,991 bytes).
The game ran there from 21:47 to 21:50 with the pack loaded: "PG_FOR_006_24_FM.bank: 4 sound path(s) added",
"FOR_006_24 is car 3038 from now on", 220 rows changed, no crash file (log kept in
`fm-probe\out\mustang-gt3`). The tester's word after the later runs (below, with the AMR1 and the
919): "all three looked good". Not checked point by point.

The pack is `ford-mustang-gt3-fm`, "Mustang GT3" (2024, 310,000 credits), car `FOR_006_24` on FH2's own Ferrari F12
(`FER_F12_13`, picked for the same drive and engine placement). 593 hp, 479 lb-ft, 1,370 kg, class S2.

| | |
|---|---|
| Engine sound | Motorsport's own `V8_FOR_Mustang_GT3` (77 samples, a 7.3 MB bank) played through the Corvette C7.R's events (`CHE_7_SST_13`) |
| Stickers | 15 sticker models, their 3 pictures made FH2 maps |
| Exhaust | 2 exhaust points, the car's own; the F12's third and fourth taken out |
| Calipers | All four made on the F12's caliper places, set by the rotors; none refused |
| Cabin | Its own far-away cabin pictures |

Stand-ins the log names: the upgrade front bumper and wing are the F12's (`bumperF_race`, `wing_race`); the dash
displays are the F12's page; the rear-view camera screen has no material of its own in the map and is drawn with
`specificuse/backfacinggeo`; one anodised metal takes `lbk_litprojector_001` for want of a stock one to copy. The
control arms are hidden (the log: "no caliper or control arm at that corner"), and the grille is merged into the front bumper as
`chrome_ridgesch1_002`: not a fine grille, so the grille fix has nothing to do here either.

### A test build: the Aston Martin AMR1

Asked for on 6 Dec 2026 and built at 21:51 with the game closed and no other build running:
`fh6_car.py import AST_18_AMR1_89 --game fm --install no`, into `work\AST_18_AMR1_89--fm\build-20261206-215149`.
All made: 111 models and 2 showroom LODs, and the check of the models and FH2's contract found 0 problems. The log
is `fm-probe\out\amr1\import-AST_18_AMR1_89.log`.

Installed at 21:57 into a test install, as `am-18-amr1-fm` (the installed files equal the build's, 46,112,125 bytes).

In game: the game ran in the test install four times after the install (22:03 to 22:06, 22:10 to 22:11, 22:12 for 20 seconds,
22:14 to 22:45), each with the Mustang GT3, the AMR1 and the 919 loaded and their banks' sound paths added:
"AST_18_6_89 is car 3039 from now on" (241 rows changed), "POR_1_919666666_17 is car 3040 from now on" (211 rows).
No crash file. The four logs are kept in `fm-probe\out\por-919`. The tester's word: "all three looked
good". Not checked point by point, and nothing was said of the engine bay's chrome stand-ins or of the two short
runs.

The pack is `am-18-amr1-fm`, "#18 Aston Martin AMR1" (1989, 382,000 credits), car `AST_18_6_89` on FH2's own Noble
M600 (`NOB_M600_10`, picked for the same drive and engine placement). 740 hp, 621 lb-ft, 996 kg, class S2 at the
top of FH2's scale (performance index 1.000).

| | |
|---|---|
| Engine sound | Motorsport's own `V8_AST_Race` played through the SLS AMG's events (`MER_SLSAMG_11`) |
| Stickers | 8 sticker models, their 2 pictures made FH2 maps; the base livery paint is the car's own |
| Exhaust | 2 exhaust points, the car's own |
| Dials | The car's own dial faces, on the M600's dial material |
| Cabin | Its own far-away cabin pictures |

Stand-ins the log names: the upgrade front bumper, upgrade wing and undercarriage are the M600's; the dash
displays are the M600's page; in the engine and engine bay three metals FH2 hasn't got (`interior_metal/metal_cast`,
`metal_smoth_black`, `metal_anodized_ch1normrtint`) are drawn as chrome, so the engine may look shinier than it
should where it can be seen; the maker's badge is `chrome_alpha` for want of a stock one to copy. The control arms
are hidden.

### A test build: the Porsche 919 Hybrid

Asked for on 6 Dec 2026 ("before I run again") and built at 21:57 with the game closed:
`fh6_car.py import POR_1_919_17 --game fm --install no`, into `work\POR_1_919_17--fm\build-20261206-215712`. All
made: 113 models and 43 showroom LODs, and the check of the models and FH2's contract found 0 problems. The log is
`fm-probe\out\por-919\import-POR_1_919_17.log`.

Installed at 22:00 into a test install, as `porsche-2-919-fm` (no run in
between; the installed files equal the build's, 71,359,060 bytes). In game that evening as car 3040, with the
AMR1 and the Mustang GT3 (the runs are listed under the AMR1 above): "all three looked good".

The pack is "#2 Porsche Team 919 Hybrid" (2017, 450,000 credits), car `POR_1_919666666_17` on FH2's own Pagani
Zonda Cinque (`PAG_ZondaCinque_09`) for its models. The Zonda is rear-wheel drive, so the engine, drivetrain,
brakes, suspension and tyre rows are the 918 Spyder's (`POR_918Spyder_14`, all-wheel drive, nearest in power and
weight), with Motorsport's values on them. 900 hp, 1,101 lb-ft, 922 kg, class S2 at the top of FH2's scale.

| | |
|---|---|
| Engine sound | Motorsport's own `V4_POR_919` played through the Zonda's events |
| Stickers | 16 sticker models, their 2 pictures made FH2 maps; the base livery paint is the car's own |
| Exhaust | 2 exhaust points, the car's own; the Zonda's third and fourth taken out |
| Cabin | Its own far-away cabin pictures |

Stand-ins the log names: the upgrade front bumper is the Zonda's (`bumperF_race`); the dash displays are the
Zonda's page; one anodised metal takes `lbk_litprojector_001`. Nothing falls to chrome.

### A build that took the PC down, and its mend

On the night of 6 Dec 2026 the 287 cars of the 338 not built yet were set building, three at a time
(`fm-probe\fsweep`, a copy of the tools taken at 23:21). 229 were built whole with 0 problems by 04:18.
Then one build ran away: `POR_924CarreraGTS_80`, shading its `rear_a` AO map, held 89 to 104 GB in its own
process from 04:21 (Windows' event 2004 names it). Two builds beside it failed for want of memory, the PC stopped
answering, and the tester found it restarted in the morning (unclean shutdown, last alive 08:31).

**The cause** is in `tools/fh6_ao.py`, `raster()`: it paints each triangle's shading over the map's texels and
first splits every triangle until no edge is longer than 4 texels, up to nine times, each split making four of
one. A mesh whose UVs run far outside the map is thousands of texels across, so every triangle of it became a
quarter of a million, none of which paints anything.

**The mend** (`scripts\edit_rastercap.py`, live in `tools/fh6_ao.py` since 7 Dec 11:04; backup
`fh6_ao.py.before-20261207-rastercap`): before each split, the triangles wholly off the map (by more than 2
texels, as the drawing rounds a corner to the nearest texel) are dropped, and nothing is split once there would be
more than 6 million triangles. `scripts\raster_try.py` paints made-up meshes with the old and the new: a mesh on
the map, one partly off it and a triangle over an edge come out the same, texel for texel; 2,000 triangles far off
the map take no time and paint nothing. The 924 then builds whole in six minutes, its own process peaking at
3.4 GB (`build-20261207-092124`).

**The sweep's runner** (`scripts\sweep_builds2.py`) had only counted builds. It now also asks each build's own
process every 5 seconds how much it holds and ends one over 24 GB; with under 6 GB of commit left on the PC it
ends its biggest build and queues it again; and it starts a build only with room to spare and few enough builds
running on the PC. After the restart the PC's commit limit was 64 GB (102 GB the evening before, the page
file not yet grown back), which fits two builds in all, so the sweep carried on one at a time beside other
builds.

### The rest built: all 287

The sweep finished on 7 Dec 2026 at 22:37. With the 51 cars built before it, each of the 338 cars FH6 hasn't got
now has a build. None of the 287 is installed and none has been seen in game.

| | |
|---|---|
| Cars | 287 (`fsweep\cars.txt`), each `import <car> --game fm --install no` |
| Tools | The copy of 6 Dec 23:21 (`fsweep\tools`), with the `raster()` mend from 7 Dec |
| All made, 0 problems in the contract check | 278, and 286 after three mends (below) |
| Built, one part failed (the base car's stays) | 9, and 1 after the mends |
| Stopped, or not built | 0 |
| An engine bank of its own, from this game's recording | 277 |
| Time building | 17.6 hours in all; the middle build 209 s, the slowest 847 s (`VAU_CorsaVXR_16`) |
| Memory | No build's own process over 4.0 GB, of those measured (from 7 Dec 09:20) |
| Base cars | 147 different ones; `FER_330P4_67` 18 times, `NOB_M600_10` 14, `MCL_F1_93` 11 |

The table of all 287 (base car, seconds, memory, result, engine bank) is `fm-probe\fsweep\table-final.md`,
made by `scripts\sweep_tally2.py`; each car's log, report and plan are in `fsweep\out`, and the builds in
`work\<car>--fm`.

**The nine with a part failed.** The causes were in the tools the FH6 importer shares; three of the four are
mended (after the table):

| Cars | The part | Cause |
|---|---|---|
| `AST_DBS_09` (on `AST_DBSTF_08`) | carbin: "still names ast_dbs_09" | A false alarm. FH2's own base car names its wheel models `AST_DBS_09_wheelLF`, so the base car's own paths hold the new car's name, and the check (`fh6_car.py`, where the carbin is written) takes them for paths left over. The base car's carbin stays, so the car draws the base car's parts list. |
| `POR_911TurboS_14`, `POR_997GT3_07`, `POR_RaymondFE_17`, `por_911gt3rs_16` (on `POR_911TurboS_14`); `FER_25_488Challenge_17` (on `POR_918Spyder_14`) | The fine grille's map: "not a map of a kind flat_map makes" | The base car's alpha plastic has a normal map that isn't compressed (`turboS_002_NRML`, 512x128, and `POR_badge_008_NRML`, 512x512: 4 bytes a texel), and `flat_map()` makes only BC7, BC5, BC4 and BC1. An FH6 car on either base with a fine grille would stop at the same place. |
| `DOD_SRT4ACR_05` (on `AUD_RS4_06`), `PON_TransAm_73` (on itself) | moving parts: "StopIteration" | `car_bones.move_meshes()` asks every model on the car's skeleton for its index buffer (`fh6_model._mesh_streams()`), and one of them has none: a model with no meshes. Found with `scripts\build_trace.py`, which runs a build with that step's traceback shown (`fsweep\out-trace`). The base car's pivots stay. |
| `BMW_6_M1_79` (on `LAM_Jalpa_88`) | moving parts: `gaugepod_a` | One vertex is used by parts on bones that move differently, which `car_bones` can't split. The base car's pivots stay. |

**The three mends** (`scripts\edit_sweepmends.py`, live in the tools since 7 Dec 23:13; backups
`fh6_car.py.before-20261207-sweepmends` and `car_bones.py.before-20261207-sweepmends`):

- `own_carbin()`'s check first takes out the file names the base car's own carbin had already
  (`ast_dbs_09_wheellf.modelbin` and its `_ao.swatchbin` in `AST_DBSTF_08`'s). A path into the other game's own
  folder still has the folder's name left, so a real leftover is still caught.
- `flat_map()` makes an uncompressed RGBA8 map too. The two normal maps hold x, y, z and, in alpha, a copy of the
  opacity; a compressed normal map has no alpha, so the flat one is 128, 128, 255, 255 like the rest.
- `car_bones.move_meshes()` gives a model with no index buffer back as it is: nothing to move, as `bone_points()`
  already passed such a model over.

`scripts\mends_try.py` runs the three on the tools before and after: the two maps are made, every texel of all
10 mips flat and the rest of the file the template's; flat BC5, BC4, BC7 and BC1 maps and an ordinary model, moved
and not, come out byte for byte as before. Then the eight cars were built again from the mended tools
(`fsweep\out-mends`, 23:13 to 23:36): all eight all made, 0 problems, each Porsche-based car's map "flat" in the
log, the Dodge's 9 bones and the Trans Am's 1 at this game's pivots. Their first results are in
`fsweep\out\before-mends`. That leaves the M1's gauge pod. None of the eight has been in game.

**Engine sounds.** Ten cars have no bank of this game's: seven take FH6's own engine sound for the car, as the
log has it (`<car>_FH6`, from `engine-synth`: `BEN_ContinentalSS_17`, `BMW_M3_21`, `CHE_Camaro_16`, `MCL_Wellington_18`,
`MIT_LancerEvoVIGSR_99`, `VW_GTIVR6_98`, `por_911gt3rs_16`), and three are electric and take an FH2 car's
(`PIN_Battista_20`, `RIM_Concept2_19`, `XPE_P7_20`). An eleventh, `FOR_EscortRS1800_77`, lost its bank the first
night, when two builds at once wrote the same engine's files (`work\fm-audio\I4_FOR_CosworthBD\samples.fsb`:
"being used by another process"); built again alone, it has it. Two cars with one engine shouldn't be built side
by side.

**Built again with the mend's last form**: `POR_924CarreraGTS_80` (351 s, 3.3 GB at most), `POR_CaymanGT4_16`,
`POR_CaymanGTS_15` and `POR_Panamera_17`, which had been built between 09:20 and 11:05 with the first form (no
2 texels to spare). All four whole, 0 problems; their first results are in `fsweep\out\first-form`.

**What the day cost.** The runner ended a build about ten times for want of memory on the PC (under 6 GB of
commit left, with other work beside it) and queued it again; each was built whole later. Seven times
a build ended with nothing said in the log (`POR_CaymanGT4_16`, `REN_Clio_03` twice, `TOY_3_GT1_99`,
`VW_22_GolfWTCR_18`, `XPE_P7_20`, and `hon_00_indy_25` with an empty log; exit code 1 for the last two, the only
ones it was written down for), and each car was built whole on a later try. The cause isn't proven: Windows
logged no crash and no low memory, and the best lead is the log's file on the share failing under the build, as
on 5 Dec. Three times the runner stopped for a game and was started again when the tester said.

### Still rough

- **The Cadillac has been in game twice** (above), by day: standing and in the cockpit, then run and heard. The
  numbers are measured against FH2's database, and the tester has said nothing of how it drives.
- **Engine sounds** are this game's own, in a bank of their own ("Engine sounds: this game's own", below), with
  vgmstream and a key file set. Heard in game on the M4 GT3 and the Cadillac (6 Dec 2026), on a platform build
  that adds pack sound paths. Without them, or for an electric car, an FH2 engine's, picked as the most like it.
- **Downforce** is Motorsport's own since 2026-12-16 (it was converted by loose ratios, and an LMDh's balance came
  out pushed back). A car this game gives lift to (a negative body figure, 141 of the 184 cars FH2 has too) keeps
  it.
- **The ratings, the performance index and the class** go by a straight line from this game's to FH6's and then by
  the importer's own from FH6's to FH2's. The performance index has 3.7% left after the first step.
- **The price** goes by one ratio, with a wide spread.
- **Tyre compounds and suspension types** go by the most common pairing of Ids (a third to a half of the shared rows
  pair otherwise).
- **Upgrades**: the car's own upgrade rows are this game's, in FH6's terms by the same rules. Not looked at one by
  one.
- **A maker FH2 hasn't got** gets its name from the icon's file name, as for an FH6 car.
- **Every car is built, and few are seen.** All 338 have a build ("The rest built: all 287", above): of the last
  287 only `BMW_6_M1_79` has a part failed (its moving parts keep the base car's pivots, for its gauge pod). A build is the
  contract check, the models and the pictures made; whether a car looks and drives right is only known for the
  handful that have been in game.
- **A short library folder name hasn't been in game.** Nothing reads the folder's name but the pack's carbin, as
  far as the files show; no build with `p1` has been installed.

## Engine sounds: this game's own

### How this game plays an engine

The same way FH2 does: loops recorded at fixed revs, crossfaded by RPM, plus one-shots. There is no granular
synthesis (FH6's way) and no synth plugin. Each engine is an FMOD Studio 2.x bank pair in `media\pcfamily\audio\fmod`
(314 engines): `<engine>.bank` holds the events and the mix, and `<engine>.assets.bank` the recordings.

- **The recordings** are 48 kHz mono Vorbis, 1.2 to 1.9 seconds each, named with their revs
  (`VEH_POR_GT3R_WB_NN_030724_Engine_Acc_6000`). There are on-throttle (Acc) and off-throttle (Dec) loops for three
  microphones (engine, exhaust, intake), in several recording sets per engine, plus backfires, overrun, blow-off,
  shifts and gearbox whine.
- **The samples are encrypted** with FMOD's bank encryption. Nothing here ships the key: the tool reads it from a
  file of the user's own (`fmkey`).
- **Which engine a car plays** is in `media\base\audio\cms\Audio_cars.json`. Each car has an engine for it
  naturally aspirated (`NA`) and one with forced induction (`Turbo`). They're the same engine for 2,500 of its
  2,836 rows; where they differ, the car's stock aspiration picks one (the RS6 '03: `V8_AUD_TFSI`, twin turbo).
  `media\base\audio\cars\CarEngineEventMapping.xml` (135 cars) is an older table, and the cars' own
  `media\base\audio\cars\<car>.xml` hold only physics tweaks.
- **Which recording set** each upgrade level plays is in `Audio_Platforms.json`, by folder (L0 is stock). The tool
  finds the stock set from the events themselves instead, walking the parameter sheets with the upgrade levels at 0
  (`pick_sets_from_events()`). On the 911 GT3 RS '23 that gives the same four sets as the table's L0: engine
  `GT3R_WB_NN_030724`, exhaust on-load `997GT3RS_09_121611`, exhaust off-load `GT3R_WB_NN_ALT2`, intake
  `997_GT3Cup_SW`. The race upgrade (L3) plays other sets, so picking matters.

### The bank the pack gets

`tools/fm_engine_bank.py` builds an FH2 bank (FMOD Studio 1.x) from a template: the FH2 sound the importer would
otherwise give the car (`sound_alike()`, else the base car's). The template's events, mix and parameters stay as
they are, and only the samples change:

- **Each loop slot** gets one of this game's loops, resampled to play at the slot's revs, and stays with what the
  game plays for the car with stock parts (`map_samples()`). In order: the stock recording of the slot's microphone
  and load within 12% of its revs; another recording of that microphone the stock events reach, within 12%; the
  stock recording up to 35% off; another microphone's stock recording up to 35% off; any other recording of its
  microphone within 12%. With none of those it's the nearest loop of the stock recordings, however far off: a
  race engine whose lowest loop is at 2,700 rpm fills the template's idle slots with that loop slowed down, which
  the car never drops to.
- **An engine's bank holds several cars' recordings** (the Nissan L16's has a Datsun, a Lancia, a Lotus and a
  Ford), and a recording often has a gap the game itself bridges by pitch (the Datsun's goes from 800 to 2,812
  rpm). Until 6 Dec 2026 a slot took the nearest loop of any recording within 12% first, so about 2,000 of 17,050
  loop slots across the 312 engines held another car's sound; the order above leaves 79, in 22 engines.
- **A recording is its name without the six-digit serial** some carry (`family()`): the newer sets number each
  loop of one recording (`..._RM_022421_Engine_Acc_1000`, `..._RM_022422_Engine_Acc_1500`), and by the whole name
  each loop would be a recording of its own.
- **Each one-shot slot** (backfire, overrun, blow-off, shift, clutch, damage, turbo) gets this game's of the same
  kind, in turn. A slot with nothing alike keeps the template's own sample.
- **Its GUIDs are its own** (made from the new name), so the template car and the pack car can play at once. The
  mixer buses stay shared with FH2's.
- **It has its own string table** with its event paths under the new name
  (`event:/Master/PG_Cars/PG_<car>_FM/PG_<car>_FM_Engine` and the rest). FH2's own car banks have an empty one
  and leave their paths to `MasterBank.strings.bank`. The game doesn't read the bank's own table: FMOD finds an
  event's path only in the master strings bank, so on a platform that does nothing about it the car is silent (the
  M4 GT3, 6 Dec 2026). The table is there for the platform: from 2.9.2 as released it adds the paths in every pack's `PG_*.bank` to a copy of the game's
  `MasterBank.strings.bank`, laid out as FMOD's own tool lays it out, and the game reads that copy first. With it
  the M4 GT3 was heard in game, with its own recordings.
- **Samples are 16-bit PCM**, not FH2's MPEG, which any FMOD plays. A bank is 5 to 10 MB.

`fh6_car.py make` does this for a Motorsport car FH6 hasn't got, when `vgmstream` and `fmkey` are set. The bank
goes into the pack source as `engine-bank\PG_<car>_FM.bank`, with `<car>_FM.bankmap.txt` beside it saying which
recording went into which slot and at what pitch. `pack.ini` gets `engine_sound = <car>_FM` and
`engine_bank = engine-bank/PG_<car>_FM.bank`, and `make_car_pack.py` copies the bank into the pack's media, where
the platform mirrors it like any other file. **The car needs a platform that adds pack sound paths** (above); on
an older one it's silent. `install` checks: `platform_plays_own_banks()` reads each platform DLL next to
`azimuth.exe` for its version and for the log text "sound path(s) added" (which tells a test build from the
release whose number it has), and `own_bank_note()` tells the user when a pack with a bank of its own goes into a
folder whose platform is older. A car FH6 has keeps FH6's sound (SynthWrapper's), and an electric car
keeps the Tesla's: FH2's Tesla bank has motor loops nothing here matches (half its slots stayed the Tesla's, the
rest went up to 3.7 times their pitch).

### Grit: this game's saturator, roughly

Motorsport doesn't play its recordings clean. An engine's bank has side buses with a plugin of the game's own,
`Turn10Saturator`, and part of the engine's mix is sent through them and mixed back in. On the M4 GT3 there are
two: one with a 12 dB drive on a curve of the turbo upgrade level, one whose drive follows the intake upgrade
level, fed by five sends at 0 to -80 dB. The plugin's curve is in the game's code, which can't be read, and FH2's
events have no such effect, so the bank can't carry it.

`fmgrit` (Settings, or `--grit` on `fm_engine_bank.py`; 0 to 1, off by default) is a stand-in for it: that share of
each engine loop is swapped for a soft-clipped copy (a tanh at 12 dB against the loop's own peak) at the same
loudness, when the bank is built. It's tuned by ear and is this game's kind of sound, not its sound. With it off
the bank is the same bytes as before. One-shots and the template's own kept samples are left alone.

### Built so far

A sweep on 2026-12-06 built 25 of this game's engines into 13 FH2 templates of the same layout (I3 to I8,
flat-4, flat-6, flat-12, V2 to V12, two- and four-rotor; stopped before the last five). All 25 built, in 22 to 90
seconds each (the first decode of an engine is most of it), and vgmstream reads every bank back.

- **Pitch:** the worst loop per bank is within 1.12x to 1.33x of its revs on 23 of them. The Revuelto reaches
  1.49x, because the F12's slots go higher than its recordings. The R26B reaches 0.55x at idle, because the 787B's
  lowest recording is 1,500 rpm and FH2's idle slots are about 850.
- **Kept slots:** 0 to 11 of the template's own samples stay, mostly gearbox whine and turbo loops an engine
  hasn't got (a naturally aspirated engine in a turbo car's events keeps that car's turbo).
- **The M4 GT3** (`I6_BMW_M4_GT3` in `TOY_SupraFast7_98`'s events): all 110 samples are this game's, loops at
  0.76x to 1.12x. Its pack passes `fh2_contract.py`, which now accepts a sound name whose bank the pack brings with
  its own event paths. Heard in game on 6 Dec 2026 with the platform build that adds pack sound paths
  (test drop `CarPacks-M4GT3-fm-pack-sounds`); the same bank at three grit levels is in
  test drop `CarPacks-M4GT3-fm-grit`.

## The number plate

Added on 2026-12-07, offline only: no converted plate of this game's has been seen in FH2.

What this game has (the 343 zips read so far, `fmplatetally.py` and `fmplateuse.py` in the sweep's scratch
folder):

- **A plate model of the car's own** in 171 of them, in `scene\Exterior\plate` or `Plates` as in FH5: `plateUS_a`
  in 92 and `plateEU_a` in 73, with kit letters (`_b` to `_h`) on some, a few front plates (`fplateEU_a`,
  `fplateUS_a`), `__SLOD` copies and the lamps (`platelightEU_a`, `platelightUS_a`). The other half, race cars
  mostly, have no plate.
- **Its materials are this game's own**, under `plates/` in `media\base\cars\_library\Materials.zip` (LZX, read
  with `fmzip`), not FH6's `_fmnext/plates/`. Nearly every plate has:
  - the characters on `plates/plateeu_fm_atlas` (211 MatIs, on EU and US plates alike), shader
    `licenseplate_atlas`, which reads three pictures: `DiffuseA_Texture` (`plate_eu_fm_atlas_diff`),
    `Normal_Texture` and `CH1Mask_Texture` (`plate_eu_fm_atlas_glos`);
  - the face on `plates/plateus_fm` (119) or `plates/plateeu_fm` (93), shader `car_standard`, reading
    `plate_us_fm1_base_diff` or `plate_eu_fm1_base_diff`;
  - a shadow on `plates/plate_shadow` (181), whose shader is `car_nodraw`: this game draws nothing there;
  - on an EU plate two screws, on FH6's `_fmnext/detail/screw_ch1` (88 MatIs; `screw_metallic_ch1` 3, this
    game's `plates/screw_015_metal` 2).

  A few have older ones: `plates/plate_atlas` (18) with `plates/plate_base` (16), whose MatIs name the
  `plate_eu1_*` or `plate_us1_*` pictures, and one car (`CHE_CamaroSSFE_69`) has a black plate on
  `plate_atlas_he` and `plateus_base_he`.
- **Its pictures** are in `media\pcfamily\cars\_library\Textures.zip`. The EU face is white with a black strip,
  the Forza logo and `FZA`; the US one is white in a black frame that reads MOTORSPORT. The character sheet is
  1024 x 1024 in 8 x 8 cells laid out as FH5's (forza-horizon-5.md, "The number plate"), with blank cells where
  FH5 has crests. Its characters are black on **opaque white tiles**: the sheet's alpha is 1 all over, and its
  mask picture has the characters and the unused cells alike, so neither is a cut-out shape.
- **Pictures of one name differ between the games.** FH6's library has files named as this game's plate pictures,
  and `plate_eu1_*`, `plate_us1_*`, `plate_eu2_*` and `plate_us2_*` are wholly other pictures there (FH6's
  yellow face came out under a Bentley's characters before this was known).
- **The character mesh** is eight pieces, every one reading the sheet's first cell, set unevenly exactly as FH5's
  are. In 36 of 200 meshes a piece's triangles have no vertex in common (an M5 '18's eight characters are 25
  loose pieces by their vertex numbers); all are eight pieces once vertices at one place count as one.
- **The lower LODs share some vertices** with the LODs before them and have others of their own.

What the converter does (`--game fm`):

- **The plate's models are in the plan** as FH6's and FH5's are (`fh6_car.plates_on()`).
- **The face, the characters and the screws are made as the other games' are.** `fh6_badges.fm_plate()` reads the
  MatI over this game's library material, `convert_badge()` makes it, and `Model.plate_args_fm()` in `fh6_car.py`
  gives each to `fh6_model.py` by name. The pictures are read from this game's library first
  (`Pictures.read()`), FH6's after. A screw on FH6's material is read as FH6's.
- **The characters are cut out of their tiles**: what isn't the white tile is the character (the sheet's alpha
  times how far the darkest of its three colours is from white). They are drawn over the face, which is white
  there, so the tile isn't missed, and a blank place takes no area.
- **The shadow isn't drawn**, as in this game.
- **The text is written the same way** (`fh6_model.plate_text()`, last of all, changeable afterwards), from FH5's
  table of characters and at an even pitch, along the places' own line (a curved plate's middle characters sank
  into it before 2026-12-09: see forza-horizon-5.md). Two things in that shared rule changed for this game:
  `quad_pieces()` counts vertices at one place as one where a mesh's pieces come out smaller than a quad, and
  `plate_text()` lays every LOD out from the buffers as the model had them and writes each vertex once. Before, a
  mesh that shared any vertex with one already written was skipped, which left an NSX's LOD 2 to 4 reading
  `,.?:?,,S`.
- **The page draws it** on a Motorsport car's page, with **Change plate** on its builds, and
  `fh6_car.py plate <build> <text>` takes the build's game from its `pack.ini` (`fh6_plate.build_game()`). It
  took FH6 before and stopped on a car FH6 hasn't got, an FH5 build included.

Checked on 2026-12-07, offline, with a trial copy of the tools before they went into `tools\`:

- The Acura NSX '17 (US plate), the Aston Martin DB4 GT Zagato (EU plate with screws) and the BMW M5 '18 (EU
  plate, loose triangles) built with `--game fm`, each whole with 0 problems. Every LOD of each plate reads its
  text (`platelods.py`), and drawn from the packs' own files (`platerender.py`) the plates read it on this game's
  faces: HORIZON on the NSX's and the M5's, and `ZAGATO 6` on the DB4's.
- The DB4 was given `AB12-CDE` from the command line (the hyphen left blank) and `ZAGATO 6` from the page's
  **Change plate**, each making the pack again with 0 problems.
- The page's picture was also drawn for a Bentley Continental Supersports (an older plate: the white New South
  Wales face) without building it.
- FH6's and FH5's plates are the same bytes as before: an FH6 NSX Type S build and an FH5 Focus RS build were
  given their texts again with the changed tools and every plate model matched its md5.

Not done:

- **The shadow** under the plate, and the lamp lighting it (as for FH6 and FH5).
- **The black plate's gold is painted**, not metal (below).
- **The Elemental RP1's plate** has seven pieces that read cells of their own choosing; it is left as it is.
- **An eight-character text reaches the EU plate's right-hand screw**, as the model's eighth place does.

### The black plate, and the colours some MatIs set

Looked into on 2026-12-07, late, after the rest of this section. Offline only.

- **The dark blue is no tint.** `DiffuseColorColorParam` (0, 0.0015, 0.35) on 11 `plate_atlas` MatIs is the default
  of this game's `licenseplate_atlas` shader, read from the shader's own table of defaults (`fmplateshader5.py`), so
  every plate has it, the 211 common ones with black characters included; 61 faces set it too, on `car_standard`,
  which has no such parameter. The shader's `DiffuseTextureSwitchBool` is on by default and no MatI turns it off, so
  the picture is what is drawn [inferred: were the colour multiplied in, every plate's white tiles would be blue].
  The older US sheet (`plate_us1_atlas_diff`) has its characters painted that same dark blue, and those plates come
  out blue as they are (a 911 GT3 RS '16's, drawn). Nothing was changed for it.
- **The gold on an MG MGB's front plate does nothing.** Its MatIs set `F0aVector4` (1, 0.766, 0.336), which this
  game's shader has no place for, and its sheet is the blue-character one, painted all over.
- **The black plate** (`CHE_CamaroSSFE_69`: `plate_atlas_he` and `plateus_base_he`). This game's pictures for it
  are the ones from before FH5 (its face says New South Wales): black all over, with the alpha clear where the
  characters are and on the frame round the face. The shaders they were drawn for made gold metal of what the alpha
  leaves clear: FH5's copies of the two materials still set that gold (`F0aVector4`), and FH5's own redrawn
  pictures of the plate have it painted in (a gold frame and gold characters on a dark plate; the same car's plate
  drawn by the FH5 rule shows it). This game's shaders have no such parameter (`licenseplate_atlas` here has no F0,
  and the face is on `car_standard`), so in Forza Motorsport the plate is most likely black on black [inferred
  from the shaders' parameters; not seen in the game].
  The converter makes it as it was drawn. `fm_plate()` marks an `_he` material's colour picture `bare`;
  `bare_colour()` lays the gold (`PLATE_FM_BARE`) where the alpha is clear, in the picture the build makes
  (`convert_basecolor()`, its alpha then 1 all over) and in the one the page draws (`Pictures.image()`); and the
  characters are cut to the clear part of their black tiles (`_shape()`). So the plate has gold characters and a
  gold frame that reads HORIZON in black, on the black plate with its white New South Wales line. The gold is
  painted, not metal.
- **The black plate's shadow** is on `debug/boing`, a material this game's library hasn't got. In a plate's own
  model a MatI like that is not drawn (`Model.plate_args_fm()`).

Checked offline: the six cars' plate MatIs and pictures made with the tools before and after (`fmplatehash.py`:
NSX '17, DB4 GT Zagato, M5 '18, Continental Supersports, 911 GT3 RS '16 and the Camaro) differ only in the
Camaro's; the page's picture of the Camaro's plate shows the gold, and the other five cars' pictures are the same bytes as
before; and the Camaro built with `--game fm` whole with 0 problems, its plate reading HORIZON at every LOD and
drawn from the pack's own files with the gold characters and frame, the shadow not drawn. An FH6 or FH5 picture
has no such mark, so the changed lines do nothing for one. Not seen in the game.

## What the importer would need

In order of work:

1. **The carbin.** Done: read, made FH2's, and FH2 takes it (the GT3 RS, in game 2026-12-04). The material records,
   factory colours, collision hull, lights, paddle-shift locators and this game's own library pictures are read
   too (above): the GT3 RS builds with nothing left on the base car. This game's paint materials were looked at
   ("This game's paints"): they settle solid or metallic for a paint whose name doesn't say, and no more. Owed: a
   look in game at all of it.
2. **The database.** Done ("This game's database: the cars FH6 hasn't got"): the tester decrypted it on 2026-12-05,
   and `tools/fm_db.py` puts its rows beside FH6's, so a car FH6 hasn't got builds on its own rows. A car both games
   have keeps FH6's.
3. **Engine sounds.** Done offline ("Engine sounds: this game's own"): this game's recordings in an FH2 bank of
   the car's own. Heard in game on two cars (the M4 GT3 and the Cadillac, 6 Dec 2026).
4. **Reading the zips** through `tools/fmzip.py`, the library zips too (the texture library is 3.4 GB, so by entry,
   as now).
5. **The paths** in `converter.ini` and the code (`media\cars` and the rest of the table above). Done for the car's
   own zip and the texture library: the `fm` setting names this game's Content folder, and `--game fm` builds a
   car straight from it (above). This game's material library and shaders aren't read: FH6's stand in.

The models, materials and textures, which are most of the importer, need almost nothing. For the 344 cars both
games have, FH6's files are the better source: the importer already reads all of them.
