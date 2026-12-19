# ForzaTech Studio's source, read for a full FH6 import

What ForzaTech Studio's code says about the formats a full FH6-to-FH2 import has to write: the carbin (v7 to v5),
the skeleton, the models, and the other per-car files. Read alongside [fh6-to-fh2.md](../fh6-to-fh2.md), which this
only adds to or corrects.

Each claim is tagged:

- **[Source]** read in the code, with its file and lines;
- **[Checked]** tried against installed game files with throwaway, read-only scripts (FH2 `Mount`, FH6 `Content`,
  the GTD's extracted zip, FM5 `Mount`);
- **[Inferred]** a conclusion from the above, not seen in the code or proved.

Nothing here was tried in the game.

## Contents

1. [Where the source is, and licences](#1-where-the-source-is-and-licences)
2. [Feasibility: writing an FH2 carbin from an FH6 one](#2-feasibility-writing-an-fh2-carbin-from-an-fh6-one)
3. [The carbin](#3-the-carbin)
4. [Models](#4-models)
5. [The skeleton and animations](#5-the-skeleton-and-animations)
6. [Other per-car files](#6-other-per-car-files)
7. [Textures, materials, strings, audio, database](#7-textures-materials-strings-audio-database)
8. [The local release zip, and the GR Yaris port](#8-the-local-release-zip-and-the-gr-yaris-port)
9. [Ranked: what to take from their code](#9-ranked-what-to-take-from-their-code)

Links below are to commit `4f373c5` (17 Jun 2026, the newest). `FTS/` stands for
`https://github.com/D3FEKT/ForzaTechStudio/blob/4f373c5fb192551ce5249e320dd79b1399b693ca/`; line numbers are that
commit's.

## 1. Where the source is, and licences

| What | Where | Licence |
|---|---|---|
| ForzaTech Studio (the app, plus its own copies of `ForzaTools.Bundles`, `ForzaTools.Shared`, `DurangoTypes`) | https://github.com/D3FEKT/ForzaTechStudio, 19 commits, 6 May to 17 Jun 2026 | MIT. `LICENSE` is the MIT text with "Copyright (c) 2023 Nenkai" (carried over from ForzaTools); the README says MIT. |
| ForzaTools (the original `ForzaTools.Bundles`, by Nenkai) | https://github.com/Nenkai/ForzaTools, last commit 18 Nov 2024 | MIT, "Copyright (c) 2023 Nenkai" |
| Nenkai's 010 Editor templates, including `Forza/CarScene_carbin.bt` and `Forza/Bundle_grub.bt` | https://github.com/Nenkai/010GameTemplates/tree/main/Forza | MIT, "Copyright (c) 2024 Nenkai" |

- [Source] The repo also commits three native DLLs that are not MIT and not theirs to license:
  `ForzaTechStudio/Native/xg.dll` (Microsoft's Xbox texture tiling library), `xcompress64.dll` (Microsoft) and
  `granny2_x64.dll` (RAD Game Tools' Granny). Its Xbox detiling calls `xg.dll`
  (`FTS/ForzaTechStudio/Views/SwatchbinEditorPage.Detiling.cs` L28-30) and its `.gr2` reading calls Granny. Don't take
  anything from those.
- [Source] The repo's own version is 0.9.2.1 (`ForzaTechStudio/ForzaTechStudio.csproj`, `<Version>`). The local
  release is 0.9.2.2 (its `docs/changelogs.md`, and the DLL's FileVersion), built 27 Jun 2026: one version newer than
  the public code. [Checked] The 0.9.2.2 `ForzaTech Studio.dll` still holds the carbin converter's log strings
  ("truncated from 0x", "Downgraded MaterialIds array"), so the logic below is very likely unchanged.
- Credit: MIT needs the copyright notice kept with copied code. Porting their layouts to Python is the same as copying
  for this purpose, so a port should carry both notices (D3FEKT's repo and Nenkai's) in its header or in a NOTICE
  file.

## 2. Feasibility: writing an FH2 carbin from an FH6 one

**Feasible, and small.** [Checked] A Python reader and writer that follows `ForzaTools.Bundles/CarbinParser.cs`
field for field (about 230 lines, written as a test only) re-writes all 354 stock FH2 carbins and all 691 FH6 carbins
byte for byte. Its v7-to-v5 conversion (about 50 more lines, the rules in 3.3) turns all 691 FH6 carbins into v5 files
that re-read cleanly. The GTD's goes from 72,491 to 57,421 bytes, with 104 models, all at model version 15.

What a port is:

| Piece | Size | Notes |
|---|---|---|
| Reader and writer for scene v5 to v7, model v14 to v21 | ~230 lines | Section 3.1, straight from `CarbinParser.cs` |
| v7/21 to v5/15 conversion | ~50 lines | Section 3.3. ForzaTech Studio does part of it; the rest is new. |
| Paint group hash to FH2 zone table | ~20 lines | Section 3.4. Not in their code. |
| Path renaming (media name), part and body Ids, the AO list | in `fh6_car.py` already, mostly | With our own writer the media name no longer has to keep the base car's length inside the carbin. |

The risks are not in the format, which is fully known for both versions, but in meanings and in what the carbin
points at:

1. [Inferred] **In-game acceptance is untested.** The structure re-reads; whether FH2 takes a carbin whose models,
   skeleton and Ids are all new has to be tried on one car.
2. [Checked] **Paint zones** change meaning: FH6 stores a 64-bit hash of a paint group's name, FH2 a bitmask
   (section 3.4). ForzaTech Studio truncates the hash, which gives garbage zones.
3. [Checked] **FH6 moved car bodies into an upgradable CarBody part** on 115 of 691 cars, and FH2 has no such part.
   Those models have to go back into a plain CarBody part (section 3.3).
4. [Inferred] **Two unknown fields** whose FH6 values may not mean what FH2's mean: `HorizonUnkV15` (an i32 the
   code calls "a bunch of unknown flags") and draw-group bit 0x20.
5. [Inferred] **The skeleton is the hard part, not the carbin**: FH2 also loads a Granny `.gr2` skeleton and `.gr2`
   animations that name bones (section 5). ForzaTech Studio can't write Granny files.

## 3. The carbin

### 3.1 Layout

From `FTS/ForzaTools.Bundles/CarbinParser.cs`. Strings are a u32 length and the text. [Checked] It reads every stock
FH2 (v5/15), FM5 (v5/14) and FH6 (v7/21) carbin to the last byte.

**Scene** (`Scene.Read`, L62-106)

| Field | When | Line |
|---|---|---|
| u16 version: FH2 5, FH6 7 | | L64 |
| 16-byte build GUID | v >= 3 | L76 |
| u8 BuildStrict | v >= 5 | L77 |
| u32 Ordinal (the car's Id: GTD 4270, 2015 GT 2155) | | L79 |
| string MediaName (lower case) | | L80 |
| string SkeletonPath (`game:\media\cars\<car>\scene\<car>_skeleton.modelbin`) | | L81 |
| u16 LOD flags (0x7F in every car sampled, both games) | v >= 2 | L83 |
| u32 n, n part entries | | L85-91 |
| u32 n, n upgradable parts | | L93-99 |
| u8 UnkV6 | Horizon, v >= 6 | L101-102 |
| u8 UnkV7 | Horizon, v >= 7 | L104-105 |

[Checked] The `.carbin_debug` beside it starts with u16 3 and the same 16-byte build GUID, then the build machine's
name and a date, in both games.

**Part entry** (`PartEntry.Read` L164-185, `Part.Read` L212-230): u8 part type (v >= 4), u16 part version (2), u32 part
type again, u32 model count, the models, then bounds (2 x 4 floats, part version >= 2).

**Upgradable part** (`UpgradablePart.Read` L267-294): u16 version (3), u32 part type, u32 upgrade count, the upgrades,
then (version >= 3) u32 n and n shared models.

**Upgrade** (`Upgrade.Read` L358-379), 45 bytes at version 3: u16 version, u8 Level, u8 IsStock, i32 Id, i32 CarBodyId
(-1: the car's own), u8 ParentIsStock, then (version < 3 only) inline models, then (version >= 2) bounds.

**Shared model** (`SharedCarModel.Read` L413-420): u32 n, n x i32 upgrade Ids, then a model.

**Model** (`CarRenderModel.Read` L489-628). "Series" is Horizon for FH2 and FH6.

| Field | When | Line | FH2 v15 | FH6 v21 |
|---|---|---|---|---|
| u16 version | | L491 | 15 | 21 |
| string path | | L506 | yes | yes |
| 16 floats, rows (translation in the last) | | L507 | yes | yes |
| u16 LOD flags (u32 0 before v5) | | L509-510 | yes | yes |
| string bone name, i16 bone index, u8 SnapToParent | | L512-514 | yes | yes |
| i32 draw groups (1 exterior, 2 cockpit, 4 shadow, 8 hood, 16 windshield reflection, 32 driverless cockpit, 64, 128 proxy LOD; `DrawGroups` L877-890) | | L517-518 | yes | yes |
| string AO swatch path | v < 9 | L520 | | |
| u32 n, n x (string key, u32 length, bytes): "MaterialOverrides" | v >= 2 | L522-532 | yes (nearly always 0) | yes |
| u32 n, n x (string MatI name, value): the paint list | v >= 3 | L534-547 | value u32 | value **u64** (L541-544) |
| u8 droppable; if set, f32 DropValue, i32 DropPartId | v >= 6 | L549-557 | yes | yes |
| f32 BreakAmount | v >= 8 | L559 | yes | yes |
| u32 n, n AO map infos | v >= 9 | L561-570 | yes | yes |
| u8 IsInteriorWindshield | v >= 10 | L572 | yes | yes |
| u8 ReceivesImpact, u8 ReceivesSplatter, u32 ReceivesDamage, u32 ReceivesDirt, u32 ReceivesOil, u32 ReceivesRubber | v >= 11 | L574-582 | yes | yes |
| string AssemblyName ("Engine", "Windows", ...) | v >= 12 | L584 | yes | yes |
| 16-byte GUID | v >= 13 | L586 | yes | yes |
| 16-byte drop GUID, u32 | v >= 14 | L588-592 | yes | yes |
| i32 `HorizonUnkV15` | Horizon, v >= 15 | L594 | yes | yes |
| u32 n, n x 16-byte damage GUIDs | Horizon v >= 16 (Motorsport v >= 15) | L596-600 | | yes |
| u8 `HorizonId` (unique per model in the file) | Horizon, v >= 17 | L620 | | yes |
| u32 `HorizonUnkV18` (1 in every FH6 model sampled) | Horizon, v >= 18 | L621 | | yes |
| u32 flag, string path (a `textures\detail\...swatchbin`, or empty) | Horizon, v >= 21 | L622-626 | | yes |

**AO map info** (`AOMapInfo.Read` L814-832): u16 version (3 in both games), string path, u32 part type, i32 part Id,
16-byte GUID (version >= 2), u8 IsDefault, i8 LodTest, i8 LodValue (version >= 3). [Checked] In both games nearly every
entry is (part type -1, IsDefault 1, LodTest 0, LodValue 31). FH2's window models have an entry with an empty path.

**Part types** (`CCarParts` L912-960, `CCarPartsHelper` L962-978): Horizon carbins store the old numbering, with no
Ballast (42), so raw 42 is MotorParts and raw 43 WheelStyle. [Checked] FH2 and FH6 both store raw numbers the same
way, so they need no remapping between the two.

### 3.2 Versions per game

[Source] `FTS/ForzaTechStudio/Services/CarbinConversionService.cs` L433-456 (scene, model, series, part, upgradable
part, upgrade):

| Game | Scene | Model | Series |
|---|---|---|---|
| FM5 | 5 | 14 | Motorsport |
| FM6, FM7 | 5 | 17 | Motorsport |
| **FH2** | **5** | **15** | Horizon |
| FH3, FH4 | 5 | 16 | Horizon |
| FH5 | 6 | 18 | Horizon |
| FH6 | 7 | 21 | Horizon |
| FM2023 | 10 | 21 | Motorsport |

Part 2, upgradable part 3 and upgrade 3 for all but FM2023.

- [Checked] FH2's models are version 15 and FM5's 14: FH2's carbin is not quite FM5's. The only difference is the i32
  `HorizonUnkV15` at the end of each model.
- [Source] ForzaTech Studio doesn't offer FH2 as a carbin target: the carbin list is FH6, FH5, FH4, FH3, FM2023, FM7,
  FM5 (`FTS/ForzaTechStudio/Services/ConversionService.cs` L429-441; the batch-zip list,
  `FTS/ForzaTechStudio/ViewModels/ConversionToolViewModel.cs` L943-953, has no FH2 either). So an "FH6 to FH2" carbin
  from it is really FM5's v5/14. The FH2 profile exists in the table and in the carbin editor's "output game version"
  (`FTS/ForzaTechStudio/ViewModels/CarbinEditorViewModel.cs` L551-558) but isn't wired to the conversion page.

### 3.3 The v7 to v5 conversion

What ForzaTech Studio does [Source], in `CarbinConversionService.ConvertCarbin` (L52-109):

1. Scene (L117-133): version 5, series Horizon; UnkV6 and UnkV7 are not written below v6; build GUID and LOD flags
   kept.
2. Part types (L184-193): only Ballast is remapped (to MotorParts). Irrelevant between FH6 and FH2.
3. Upgradable parts (L154-182, L291-358): versions to 3; inline models are moved to shared models across the
   upgrade-v3 boundary (both games are already at 3).
4. Each model (L462-481):
   - `ClearUnsupportedModelFields` (L493-539): for FH2's profile this drops the damage GUIDs, `HorizonId`,
     `HorizonUnkV18` and the v21 flag and path, and keeps `HorizonUnkV15`;
   - `NormalizeMaterialIndexes` (L541-573): the u64 paint values become their **low 32 bits** (L562-567);
   - `ApplyTargetModelDefaults` (L575-623): LOD flags 0x7E if 0; `HorizonUnkV15` = 1 only if the source didn't
     have one;
   - `NormalizeAoMapInfos` (L625-662): AO infos to version 3.
5. It writes the file, reads it back, and checks versions (L205-282).

The carbin editor writes the same way: an `(int)` cast for paint values below v21
(`FTS/ForzaTechStudio/ViewModels/CarbinEditorViewModel.Writing.cs` L205-217).

What FH2 needs on top [Checked, from pairing the models of the 177 cars both games have by path and bone: 15,759
models]:

| Rule | Evidence |
|---|---|
| Paint values: FH6's hash to FH2's zone bit (section 3.4), not the low 32 bits | Pairs below |
| Draw groups: clear bit 0x20 | FH6 39 is FH2 7 (3,672 models), 47 is 15 (1,063), 55 is 23 (278), 38 is 6 (130). No FH2 model of 5,257 sampled has 0x20. |
| FH6's upgradable CarBody part (type 2) has no FH2 counterpart | 2,009 matched models are in FH6's upgradable CarBody and in FH2's plain CarBody part. On 115 FH6 cars this is the only CarBody part. |
| Placements carry over | 99.4% of matched models have the same matrix to 1 mm |
| AO map lists carry over | 15,752 of 15,759 have the same count; entry layout is the same version |
| Bone index can differ | 2,595 differ: it is the index in the car's own skeleton, so it must match the skeleton the carbin names |

So, for each FH6 model (all [Inferred] beyond the evidence above):

- version 15; drop the v16 to v21 fields; keep `HorizonUnkV15` as FH6 has it (FH6 has 1 where FH2 had 0 on 2,153
  matched models, 606 of them calipers and 259 chassis models, and what it does isn't known);
- paint values through the table in 3.4; unknown hashes get 0;
- draw groups & ~0x20 (the GR Yaris port, section 8, keeps FH6's 39 and 47, so FH2 may not mind; clearing matches
  every stock car);
- the paint list must name the converted model's MatIs in the order fh6-to-fh2.md 4.4 describes;
- bone name and index from the skeleton the carbin points at (FH6's own, for a full import);
- AO paths and the v21 detail path: AO paths renamed to the pack car's; the detail texture is dropped with the field.

For the upgradable CarBody part: take the shared models whose upgrade Ids include the stock upgrade's Id (IsStock 1,
Id car x 1000), add them to the plain CarBody part (create one, with the stock upgrade's bounds, if there is none), and
drop the part. FH6's other body upgrades (Ids car x 1000 + 100, + 200: body kits) have no carbin place in FH2.
[Checked] This is what the test converter does; all 691 FH6 carbins re-read after it.

### 3.4 Paint groups

[Source] FH6's paint values are names, hashed: `CarbinModels.cs` lists the known ones with their 64-bit values
(`FTS/ForzaTechStudio/Models/CarbinModels.cs` L22-64: "Body" 0xF7DBE8A7C839A675, "Hood" 0x6AC1E9D87FE5D953, ...).
[Checked] Every value in that list is the FNV-1a 64-bit hash of the name, case-sensitive (offset basis
0xcbf29ce484222325, prime 0x100000001b3).

[Checked] FH6 group to FH2 zone, from the 15,759 matched models (count: the pairs that agree, of all pairs):

| FH6 group | FH2 zone | Agree |
|---|---|---|
| Body | 1 | 2,022 of 2,070 |
| Stripes | 2 | 101 of 103 |
| Hood | 4 | 304 of 319 |
| Mirror | 8 | 185 of 193 |
| Wing | 16 | 142 of 149 |
| WindowTint | 128 | 1,610 of 1,637 |
| Body_SecondaryColor | 256 | 76 of 91 |
| Hood_SecondaryColor | 512 | 7 of 7 |
| Mirror_SecondaryColor | 1,024 | 8 of 10 |
| Wing_SecondaryColor | 2,048 | 7 of 9 |
| Body_TertiaryColor | 4,096 | 4 of 4 |
| Hood_TertiaryColor | 8,192 | 3 of 3 |
| Mirror_TertiaryColor | 16,384 | 4 of 4 |
| Wheel1 | 262,144 | 4 of 4 |
| Rims, RimsInner, Rims2, Brakes, Trim1 | 0 | all 33 |
| no hash (0) | 0 | 51,114 of 51,142 |

- [Checked] FH2's `ManufacturerColors.bin` uses the same bits: the 2015 GT's factory colours each cover 29
  (1 + 4 + 8 + 16, body, hood, mirrors, wing). FH6's lists the names "Body", "Hood", "Mirror", "Wing",
  "p_WingEndPlates", "p_WingPlane", "p_WingStruts" for the same thing (section 6.4).
- [Inferred] Not in any pair: `Wing_TertiaryColor` (by the pattern, 32,768), `Stripes0` to `Stripes2` (2), the `p_`
  wing groups (16: FH6 colours them with the wing), the `u_` groups `u_WingPlane`, `u_WingStruts`, `u_TowHook` (0:
  "unpainted"), `Override1` to `Override9`, `RimsLip`, `Rims3`, `Wheel2` and one hash with no known name,
  0xF47C15BD3B901CEE (0). Over all 691 FH6 carbins those are the hashes left over, most of them on wing parts.

### 3.5 Corrections to fh6-to-fh2.md section 6.1

- "Each upgradeable model has a part list just before its path: `u32 kind, u32 n, n x u32 part Id, u16 15`": the u32
  before n is the previous model's `HorizonUnkV15` (or, before the first, the shared-model count). The list is a shared
  model's upgrade Ids (3.1).
- "a u16, its bone's name (u32 length, text), 11 bytes, a u32 count": the u16 is the LOD flags; the 11 bytes are the i16
  bone index, u8 SnapToParent, i32 draw groups and the u32 MaterialOverrides count.
- "FH2's carbin is version 5": scene 5, model 15. FM5's models are 14.

## 4. Models

Only what adds to or corrects fh6-to-fh2.md section 3.

### 4.1 FH6 keeps the normal's x, and each mesh has its own position scale

- [Source] FH6 POSITION is R16G16B16A16_SNORM and its **w holds the normal's x**: ForzaTech Studio's reader takes the
  normal as (POSITION.w, NORMAL.x, NORMAL.y) (`FTS/ForzaTechStudio/Services/ModelImporter.cs` L295-297, L310-313,
  L561-567), and its writer puts `norm.X` in the position's fourth short
  (`FTS/ForzaTechStudio/Services/GeometryProcessingService.cs` L80-88).
- [Source] Mesh 1.8 and later end with two Vector4s, **PositionScale and PositionTranslate**
  (`FTS/ForzaTools.Bundles/Blobs/MeshBlob.cs` L195-199). Position = raw / 32767 x PositionScale + PositionTranslate
  (`ModelImporter.cs` L507-535; `FTS/ForzaTechStudio/Services/ObjExportService.cs` L84-99). These are the "last 32
  bytes" fh6-to-fh2.md 3.3 drops.
- [Checked] On all 1,735 GTD meshes that have normals (467,159 vertices): |(POSITION.w, NORMAL.x, NORMAL.y)| / 32767 is
  1.000 for every vertex, and every position decoded with the mesh's own scale and translate is inside its `BBox` to
  1 cm.
- [Inferred] So fh6-to-fh2.md 3.6 and 3.7 can be simplified: take the position box from the mesh, not the union of the
  bone's boxes, and take the normal's sign from POSITION.w, not from the triangles.

### 4.2 Mesh fields

[Source] `MeshBlob.ReadBlobData` (L91-200) names the fields at fh6-to-fh2.md 3.3's offsets. For FH2's 1.7:

| Offset (1.7) | Field |
|---|---|
| 0 | i16 material (1.9+: four i16, the second is used, L98-109) |
| 2 | i16 RigidBoneIndex |
| 4 | u16 LOD flags |
| 6, 7 | u8 MinLOD, MaxLOD |
| 8 | u16 bucket flags: 1 opaque, 2 decal, 4 transparent, 8 shadow, 0x10 not shadow, 0x20 alpha to coverage |
| 10 | u8 BucketOrder |
| 11 | u8 skinning element count |
| 12 | u8 morph target count (u32 from 1.10) |
| 13 | u8 IsMorphDamage |
| 14 | u8 Is32BitIndices |
| 15 | u16 topology (4: triangle list) |
| 17 | i32 index buffer, i32 index offset, i32 start index, i32 base vertex, i32 index count, i32 primitive count |
| 41 | f32 ACMR, u32 referenced vertex count |
| (1.11+) | u32 n, n x u32 referenced vertex indices (dropped for 1.7) |
| 49 | i32 vertex layout, i32 n, n x (i32 buffer, u32 slot, u32 stride, u32 offset, plus a reserved u32 from 1.12) |
| then | i32 morph buffer, i32 skin buffer (1.4+), i32 n constant buffers and their i32s, u32 SourceMeshIndex (1.1+) |
| then | 5 x Vector4 UV transforms (1.5+), then (1.8+) PositionScale, PositionTranslate |

[Source] Mesh 1.13 (not FH6's 1.12) adds a material-group count at the start (L18-20, L93-102).

### 4.3 Why ForzaTech Studio's FH2 models come out wrong

[Source], each explaining something fh6-to-fh2.md observed:

| Observed | Cause |
|---|---|
| Every mesh's material is -1 | `ConvertMeshBlob` sets `MaterialId = MaterialIds[1]` (`FTS/ForzaTechStudio/Services/ModelbinConversionService.cs` L1914-1922), but the writer below 1.9 writes `MaterialGroups[0][0]`, the untouched FH6 array's first entry, which is -1 (`MeshBlob.cs` L218-222). |
| Normals (x, y, 0) | `Snorm16x2_To_Float16x4` writes (NORMAL.x, NORMAL.y, 0, 1) and ignores POSITION.w (`ModelbinConversionService.cs` L1787-1801). FH2's w is 0. |
| Positions wrong | Only the main layout's slot 1 is converted (L106-109, L129-138); POSITION stays SNORM16 and the mesh's scale is dropped with Mesh 1.7. |
| (not noted before) Tangent handedness | `R10G10B10A2_To_Float16x4` writes w = the 2-bit value / 3, 0 to 1 (L1829-1847). FH2 wants -1 or +1. |
| (not noted before) Glass | TEXCOORD4 is dropped for FH2 and FM5 (L1311, L1341-1343). FH2's glass needs it (fh6-to-fh2.md 4.6). |

[Source] Its FH2 layout is NORMAL, TANGENT0, TANGENT1 as R16G16B16A16_FLOAT (packed format 9), TEXCOORD0 to 3 as
R16G16_UNORM (packed 46), stride 40 (L1306-1345); flags are TEXCOORD k at bit k, TANGENT k at 5 + k, COLOR0 0x400
(L1429-1452), as fh6-to-fh2.md 3.5 has them. Target versions for FH2 and FM5: Grub 1.0, Modl 1.1, Mesh 1.7, VLay 1.1
(L1271-1298). MatIs are left as they are (L1963-1966).

### 4.4 Modl and buffers

- [Source] Modl (`FTS/ForzaTools.Bundles/Blobs/ModelBlob.cs` L30-59): u16 meshes, u16 buffers, u16 layouts, u16 MatIs,
  u8 HasLOD, i8 MinLOD, i8 MaxLOD, a pad byte, u16 LOD flags (14 bytes: 1.1); 1.2 adds u8 DecompressFlags and a pad;
  1.3 adds u8 RetainCpuBufferCopy; 1.4 adds u8 visibility flags (18 bytes, FH6). Converting down to 1.1 sets
  DecompressFlags to 0 (`ModelbinConversionService.cs` L1881-1895).
- [Source] VerB, IndB, MBuf and Skin share one header (`FTS/ForzaTools.Bundles/Blobs/BufferHeader.cs` L99-129):
  i32 count, i32 byte size, u16 stride, then from 1.0 u8 sub-element count, a pad byte, u32 DXGI format. 1.0 and 1.1
  are read the same way, so VerB and MBuf 1.1 to 1.0 is a version change only.
- [Source] A MatI blob is a nested Grub bundle (`FTS/ForzaTools.Bundles/Blobs/MaterialBlob.cs` L13-31).

## 5. The skeleton and animations

### 5.1 Skel 1.0 to 0.0

- [Source] `FTS/ForzaTools.Bundles/Blobs/SkeletonBlob.cs` L101-148: u16 bone count; each bone a string name, i16 parent,
  i16 first child, i16 next sibling, 16 floats; from Skel 1.0 a u32 length and that many bytes of "attributes"
  (u32 header, u32 count, count x u64, then any rest: L198-223).
- [Checked] Every FH6 skeleton sampled (40 cars, 19 to 82 bones) is Skel 1.0 with that length 0 and nothing after it.
  FH2's (2015 GT, 43 bones) is Skel 0.0 with nothing after the bones. The skeleton modelbin is Skel plus a Modl
  (FH6 1.4, 18 bytes; FH2 1.1, 14 bytes).
- [Inferred] Skel 1.0 to 0.0 is: drop the 4 zero bytes, version 0.0, Grub 1.0, Modl to its first 14 bytes. Bone order
  stays, so the carbin's bone indices stay valid.
- [Source] ForzaTech Studio doesn't do this: the modelbin converter never touches Skel blobs (the switch in
  `ModelbinConversionService.cs` L115-147 has no Skel case), so a converted skeleton keeps 1.0 and its tail.

### 5.2 What a new skeleton drags in

- [Checked] An FH2 car zip also has `scene/<car>_skeleton.gr2` (Granny) and `Animations/*.gr2` plus `<car>.gsf`.
  The animations name their bones in plain text: `hood_open.gr2` boneHood and root; `doorLF_open.gr2` boneDoorLF,
  root and DoorPivotArmL_constain; `speedometer.gr2` boneSpeed; `wiperFront.gr2` boneWiperL/R and boneBladeL/R.
- [Checked] The GTD's skeleton (61 bones) and the 2015 GT's (43) share 25 names. The GTD has no gauge bones
  (boneSpeed, boneTach, boneFuel), calls its wiper blades boneWiperL_blade, and has no DoorPivotArm or strut
  constraint bones. It adds anchors, paddles, IK pivots and hood-liner pistons.
- [Source] FH6's own animations are `.skeld` and `.clipd`: BSI objects with ACL-compressed tracks, bones as FNV-64
  hashes, clip keys as FNV-1a-32 (`FTS/ForzaTechStudio/Services/ClipdSkeldParserService.cs` L245-249,
  `AclKeyframeDecompressionService.cs`). ForzaTech Studio only reads them, and reads `.gr2` and `.gsf` only through
  RAD's DLL (`GrannyParserService.cs`, `GsfParserService.cs` L11-118). Nothing in it writes Granny.
- [Inferred] So a full import with FH6's skeleton must either keep FH2's animation bone names (rename or add bones in
  the FH6 skeleton: boneBladeL/R, gauge bones, door pivot arms) and keep the base car's `.gr2` files, or go without
  those animations. Whether the Granny skeleton has to match the modelbin skeleton is unknown: test that first.

## 6. Other per-car files

### 6.1 Lights.bin

[Source] `FTS/ForzaTechStudio/Services/LightsBinParser.cs` L178-273 (reader) and L281-330 (writer):

```
u32 0xDEADBEEF, u32 version                 (version 0: no header)
u32 n, n x (string model path, u16 bone index)                      attachments
u32 n, n x (u32 Id, u32 Flags, u32 attachment index,
            Vector4 Pos, Vector4 Rot (quaternion), Vector4 DamagePos, Vector4 DamageRot,
            string preset name (v >= 2), 16-byte GUID (v >= 3))     lights, 76 bytes at v1
u32 n, n x (u32 LodIndex, u32 ArrayId, 4 x Vector4)                 LOD overrides (v >= 1)
```

- [Checked] Both the GTD's and the 2015 GT's are version 1 and read to the last byte.
- [Checked] The names in the code are off. In FH2 the first u32 is an index into the car's `LightPresets.bin` (0 to 10
  on the 2015 GT, which has 11 presets); in FH6 it is a preset Id that is in FH6's `LightPresets.bin` Id table (all 13
  of the GTD's). The second u32's low byte is the light code of fh6-to-fh2.md 4.8 (0, 1, 13, 15, 17, 47, 69 seen), with
  bits 16 and 17 set on some lights. The code calls it draw-group flags (L51-58).
- [Source] ForzaTech Studio's lights converter doesn't target FH2 (L29-38 of `LightsBinConversionService.cs`) and only
  adds or strips the preset name and GUID by version (L76-154).
- [Inferred] FH6 to FH2: keep the container; replace each light's preset Id with that preset's index in FH6's Id table;
  map the light code with fh6-to-fh2.md 4.8; rename attachment paths. Positions are in FH6 car space, which is the
  converted model's, so glows would sit at FH6's lamps.

### 6.2 LightPresets.bin

[Source] `FTS/ForzaTechStudio/Services/LightPresetsBinParser.cs` L496-565: `LDFB`, u32 file size, u32 version, u32 count;
version >= 2 then has count x u32 preset Ids; then each preset: u32 size (from its start), u32 parameter count,
parameters (u8 Id, u8 length, bytes). Parameter Ids 0x00 to 0x48 are named (L17-113: light colour, range, intensity,
cone, glow size, brightness, flare, streak, occlusion, distance fade ...).

- [Checked] FH6's (version 3) and FH2's (version 1) both read to the last byte with this. FH6 uses parameter Ids up to
  78, beyond the named ones; FH2's go up to 60.
- [Inferred] Version 3 to 1 is: drop the Id table. Whether a parameter Id means the same in both is not known, so the
  safe first step is to keep the base car's presets and only re-point the lights' indices (by light code).

### 6.3 physicsdefinition.bin

[Source] `FTS/ForzaTechStudio/Services/PhysicsDefinitionParser.cs` L127-259: u64 definition count; each: u32 version,
i32 type (v >= 8: 0 collidable, 1 vehicle, 2 cloth), f32 mass, inertia and inverse inertia (2 x Vector4 + f32 each),
Vector3 half extents, f32 radius, Vector3 graphics offset, i32 child count, Vector3 AABB centre offset (v >= 12),
i32 shape count and shapes (i32 type; 5 point cloud: i32 size + 16-byte points; 0 sphere: f32; 1 box: Vector3;
2 hull: i32 n + Vector3s), the children; then (v >= 24) u32 n x (i32, i32 length, bytes); then (v >= 11, after all
definitions) u64 MaxGlobalIndex. Its creator writes version 30 by default
(`FTS/ForzaTechStudio/ViewModels/PhysicsDefinitionViewModel.cs` L42) and its docs say a car can't be driven without
the file (`FTS/docs/physics-definition.md` L9).

- [Checked] FH2 car zips do have one (the 2015 GT's: version 20, one vehicle definition, two 75-point clouds, reads to
  the last byte). The GTD's is version 31, two 39-point clouds, and has 8 bytes the layout doesn't account for. FM5's
  is version 13.
- [Inferred] Writing FH2's version 20 from FH6's point clouds and half extents is simple; keeping the base car's file
  is the safe default. fh6-to-fh2.md section 1 lists `physicsdefinition.bin` as a file FH2 doesn't read: true of FH6's
  version 31, perhaps, but FH2 has its own.

### 6.4 ManufacturerColors.bin

[Source] `FTS/ForzaTools.Bundles/Blobs/ManufacturerColorsBlob.cs` L15-39, L72-96, L133-143: a Grub bundle with one
`MNCL` blob; u8 group count; each group u8 entry count and entries; an entry is a paint selector, Vector3 preview
colour and a 7-bit-length paint material path. The selector is a u16 mask (1.0), a u32 mask (1.1), or (2.0, FH6) u32 n
and n group names; 2.0 groups end with 27 bytes of preview colours.

- [Checked] FH2's is 1.0 (the 2015 GT: 10 colours, mask 29); FH6's 2.0 (the GTD: 13 colours, names as in 3.4).
- [Inferred] FH6 to FH2: names to bits by 3.4's table, and the paint material paths mapped to FH2 library paints.

### 6.5 avpins, carbin_debug, Locators.xml

- [Source] `.avpins` is XML (points of interest for the showroom view), read with `System.Xml.Linq`
  (`FTS/ForzaTechStudio/Services/AvPinsParser.cs`). [Checked] FH2's root is `<PointsOfInterest Template="...">` with
  CRLF and no declaration; FH6's has a UTF-8 BOM and declaration and no Template.
- [Source] Nothing in the tree reads `.carbin_debug`. [Checked] Its header is the same in both games (3.1).
- [Source] `Locators.xml` has a parser (`LocatorsXmlParser.cs`); nothing beyond fh6-to-fh2.md 6.3.

## 7. Textures, materials, strings, audio, database

### 7.1 FH6 textures name their format

- [Source] The PC TXCH header (`FTS/ForzaTools.Bundles/Metadata/TextureContentHeaders/PCTextureContentHeader.cs`
  L35-95): two u32 fix-ups, GUID at 8, u32 width, height, depth at 0x18, 0x1C, 0x20, u16 slices (14 bits) and platform
  (2), u8 mips at 0x26, u8 flags (1 cube, 2 premultiplied), i32 transcoding, encoded and target colour profiles,
  domain, then a pointer to the slices. Each slice has an **i32 encoding** and a mip list (size, offset). The encoding
  enum (L276-283): 0 BC1, 3 BC4 unsigned, 5 BC5 unsigned, 9 BC7, 13 RGBA8, 19 R8, 22 BC7 high quality, and others.
- [Checked] On the GTD: AO maps BC4 (24) and one R8 (the plate's); `_NRML` maps and the wiper gradient BC5 (4);
  interior LOD, lamp, symbol and livery maps BC7 (7, six with target profile sRGB); damage mask BC1; proxy LOD RGBA16.
  Over 40 FH6 cars' AO maps: 533 BC4, 411 BC7, 252 R8.
- [Inferred] This replaces fh6-to-fh2.md 5.4's "tell it by the data size". ForzaTech Studio has nothing on what the
  channels of a BC7 AO map hold.

### 7.2 FH2's TXCH flag word

[Source] `FTS/ForzaTools.Bundles/Metadata/TextureContentHeaders/DurangoTextureContentHeader.cs` L37-82: GUID; u16
width, height, depth; u16 tile-relative width, height, depth; u8 mips (+28), tile-relative mip levels, mip offset; then
the u32 at +31 is a bit field: tile mode (5 bits), encoding (6), transcoding (6), encoded colour profile (3), target
colour profile (3), domain (2), cube, 3D, premultiplied, then 4 bits "log pitch or linear size". Encodings are 7.1's
enum (L127-152); tile modes are XG's (`FTS/DurangoTypes/Enums.cs`, 14 = 2D thin, 13 = 1D thin).

[Checked] fh6-to-fh2.md 5.3's bytes decode as: AO `6e 02 00 90` = 2D thin, R8, linear, log 9; BC7 `2e 01 12 b0` =
2D thin, BC7, sRGB in and out, log 11; interior GLOS `6e 00 00 a0` = 2D thin, BC4, log 10. That is enough to write
headers for new textures instead of only overwriting existing files.

[Source] Their Xbox tiling is Microsoft's `xg.dll`, Durango to PC only
(`FTS/ForzaTechStudio/Services/SwatchbinConversionService.cs` L27). Ours (`swatchbin.py`) already goes the other way.

### 7.3 MTPR

- [Source] `FTS/ForzaTools.Bundles/Blobs/MaterialShaderParameterBlob.cs`: count u8 (u16 from 2.1, L21-25); a record is
  u8 major, u8 minor, u32 name hash, (3.1+) u8 flag and, if set, a u32, then u8 type, (3.0+) a 16-byte GUID, then the
  value (L130-194). Types (L343-356): 0 vector, 1 colour, 2 float, 3 bool, 4 int, 5 swizzle, 6 texture (7-bit-length
  path, then from 2.0 a u32 path hash, L196-203), 7 sampler, 8 colour gradient, 9 function range, 11 vector2. After the
  records, three u32s it calls Unk1 to Unk3 and doesn't compute (L14-17, L62-75).
- [Inferred] So FH6's `03 04 <hash> 01 <4 bytes> 04 <GUID>` (fh6-to-fh2.md 4.2) is version 3.4, a flag with its u32,
  then the type (4 there is "int", not a constant).
- [Source] Its path conversion rewrites texture path strings in MTPR (and MATI paths) and leaves the path hash and the
  three tail words as they were (`FTS/ForzaTechStudio/Services/PathConversionService.cs` L69-128); unresolved files
  are copied to `<car>\converted\` and pointed at (L778-781). [Inferred] Whether FH2 then refuses such a MatI hasn't
  been tested here: fh6-to-fh2.md 4.2 says the word isn't known, not that a changed string fails. One stock MatI with
  its texture path changed (same length, then a new length) is a cheap test.

### 7.4 Strings, audio, database

- [Source] String tables: two versions, 0x0400 (fixed 140-byte header, UTF-16 strings) and 0x0800 (FH6: a header
  with the table name and offsets to table blocks, each with hash/offset pairs and UTF-8 strings)
  (`FTS/docs/stringtable.md` L105-120). A database string reference is `_&` + decimal of (table hash << 32 | entry
  hash) (`FTS/ForzaTechStudio/ViewModels/StringTablesViewModel.cs` L45-46).
- [Source] No audio code: no FMOD, bank or engine-synth handling anywhere in the tree.
- [Source] No game database code: its SQLite files are its own indexes of asset paths and vertex layouts
  (`GameAssetDatabaseService.cs`, `VLayAnalysisDatabaseService.cs`).

## 8. The local release zip, and the GR Yaris port

- `ForzaTech.Studio.zip` (a downloaded copy): release 0.9.2.2 (section 1). Its `docs\*.md` are the repo's
  `docs\` (help pages, no format notes beyond 7.4's); `ForzaTools.Shared.xml` is empty. With the source public, its
  DLLs and PDBs weren't needed and weren't decompiled. Nothing in it was run.
- `ForzaPort-GR-Yaris.zip` (a downloaded copy) is a package for another FH2 mod loader ("ForzaPort", by Zennie):
  - `mod.json` (format 1): id, name, author, version, description, `database`, `media`, dependencies;
  - `database.json` (format 2): the target `media/stripped/gamedbRC.slt` with its SHA-256, a conflict policy (error on
    Id, update and foreign-key conflicts), and per table a key and rows to insert (58 tables; Data_Car Id 3629);
  - `strings.json`: per language an `AddOnTable` of string Ids and text;
  - `media\`: the car zip under the placeholder name `ZZ_RegistrationProbe_95`, a wheel zip, RC0 thumbnails.
- [Checked] Its car is built over the 1995 VW Corrado (its files are left in the zip) with a carbin of its own:
  v5/15, 351 MatI entries, paint values 4 and 0 only, FH6 draw groups 39 and 47 kept. Its "own" skeleton
  (`prototype_yaris\scene\toy_yarisgr_21_skeleton.modelbin`) is the Corrado's 34 bones, moved to the Yaris's
  positions, beside a 330 KB `.gr2` skeleton that holds FH6-style names (`root_boneGauges`, `root_boneDoorLF`). It is
  a base-car port with moved bones, not a full skeleton import.

## 9. Ranked: what to take from their code

For a one-click full import, most useful first:

1. **`ForzaTools.Bundles/CarbinParser.cs`**: the complete, versioned carbin layout (3.1). A port reproduces every
   stock carbin of both games. This is the core of writing our own v5 carbin.
2. **POSITION.w = normal x, and Mesh PositionScale / PositionTranslate** (`ModelImporter.cs`, `MeshBlob.cs`; 4.1):
   exact FH6 normals and positions, replacing two heuristics in `fh6_model.py`.
3. **`CarbinConversionService.cs`'s version profiles and field rules** (3.2, 3.3), plus the three things it misses for
   FH2: paint hashes to zones (3.4), draw-group bit 0x20, the upgradable CarBody part.
4. **`SkeletonBlob.cs`**: Skel 1.0 to 0.0 is dropping 4 zero bytes (5.1). With 1, FH6's own skeleton can be named in
   the carbin; the Granny side (5.2) is ours to solve.
5. **`LightsBinParser.cs` and `LightPresetsBinParser.cs`** (6.1, 6.2): FH6 glows at FH6's lamps, with preset Ids
   turned into indices.
6. **`PCTextureContentHeader.cs` and `DurangoTextureContentHeader.cs`** (7.1, 7.2): FH6's exact texture formats, and
   FH2 headers we could write for new textures.
7. **`ManufacturerColorsBlob.cs`** (6.4): FH6 factory colours into FH2, with the same zone bits as the carbin.
8. **`PhysicsDefinitionParser.cs`** (6.3): FH2's version 20 layout, if the base car's collision doesn't fit.
9. **`MaterialShaderParameterBlob.cs` and `PathConversionService.cs`** (7.3): the MTPR record layout, and the texture
   path test to try.
10. `AvPinsParser.cs`, `LocatorsXmlParser.cs`, the string-table notes: minor.

Not to take: its FH2 vertex conversion (4.3: normals, tangent handedness, positions, TEXCOORD4), its material -1, and
the native `xg.dll`, `xcompress64.dll`, `granny2_x64.dll`.
