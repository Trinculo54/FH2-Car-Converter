# Forza Horizon 5 as a source

> These notes are the development log, kept as written. Folders such as `fm-probe\`, `fh5-probe\`, `fh6-close\` and
> `matview\` are the author's working folders for one-off checks, and test drops are builds handed over for a run in
> game; neither is part of this repo.


Notes from a first look, 2026-12-04, at one car FH5, FH6 and FH2 all have (the 2014 918 Spyder,
`por_918spyder_14`), then at five more cars and, where a check is cheap, at all 933. The importer reads FH6; this
says what FH5's files share with FH6's and with FH2's, what differs, and what the importer would need to read them.
One car has been in game since (the M5 '88, 2026-12-05). The first look changed none of the importer's files; later the same day the
glass, plate and badge rules, FH5's carbin rule and a source switch went in, and `fh6_car.py make <car> --game fh5`
now builds a pack from an FH5 car ("An FH5 car through `fh6_car.py`", below).

**Status, 2026-12-04 night:** all of it is in `tools\`: the glass, plate and badge rules (`fh6_model.py`,
`fh5_badges.py`), the badge call, the carbin rule (`carbin.py`: `fh5_to_fh2()`, `to_fh2()`, `as_fh6()`), the
source switch (`fh6_car.py`: `--game fh5`, the `fh5` and `map5` settings) and FH5's collision file
(`fh6_physics.py`: version 30). The files as they were before are beside them as
`carbin.py.before-20261204-fh5game`, `fh6_car.py.before-20261204-fh5game` and
`fh6_physics.py.before-20261204-fh5hull`. The paint rule for an FH5 car's factory colours went in after midnight:
a new file, `fh5_colours.py`, and two hooks (`fh6_colours.py` and `fh6_car.py`, the files before kept as
`.before-20261205-fh5colours`). Other work has changed `fh6_car.py` several times since (Forza Motorsport's
lights, then `--game fm`, then its paint kinds) and kept the switch and the paint hook. On 2026-12-05 the lamps'
lights and the dials followed ("FH5's own lamps and dials", below): `fh6_model.py`, `fh6_car.py` and a new
`fh5_materials.py`, the files before kept as `.before-20261205-fh5lamps`. The same evening (17:54) FH5's own
database went in ("FH5's database beside FH6's", below): a new file, `fh5_db.py`, and `fh6_car.py`, the file
before kept as `.before-20261205-fh5db`; with the decrypted database in FH5's folder, all 933 of FH5's cars can
be made, not only the 535 FH6 has too. At 20:14 the finish rule went in ("The finish rule", below):
`fh5_materials.py`, `fh6_model.py` and `fh6_car.py`, the files before kept as `.before-20261205-fh5finish`.
At 20:32 the first FH5 car ran in the game, the M5 '88, and at 21:04 the fixes for the three things that run
found went in ("The first run in game, and what it found", below): the same three files, the files before kept as
`.before-20261205-fh5ingame`. At 22:05 the lens rules followed ("After the first run: every FH5 part that sets its
own pictures", below): `fh5_materials.py` and one line of `fh6_car.py`, the files before kept as
`.before-20261205-fh5lenses` and `.before-20261205-fh5lenses2`. At 23:45 the embossed, cut-out and door tag rules
followed (the same section), the files before kept as `.before-20261205-fh5embossed`. At 01:03 on 2026-12-06 the
trim gaps left after those followed ("The trim gaps", in that section): `fh5_materials.py` alone, the file before
kept as `.before-20261206-fh5trimgaps`. Thirty more cars were then built with those tools and not run: 27
are whole and three are not ("Thirty more cars, built and not run", below). At 07:57 the fixes for what that build
found went in ("The fixes", in that section): `fh6_car.py`, `fh6_model.py`, `fh5_materials.py` and
`fh5_badges.py`, the files before kept as `.before-20261206-fh5sweepfix`. A second thirty were then built with
the fixed tools and not run: 28 have nothing failed ("A second thirty, with the fixes"). At 10:39 the fixes for
what that second build found went in ("The second fixes"): `fh5_db.py`, `fh6_model.py`, `fh6_car.py`,
`fh5_badges.py` and `fh5_materials.py`, the files before kept as `.before-20261206-fh5sweepfix2`; with them every
one of the 58 ordinary cars of the two spreads builds with nothing failed. At 11:34 the first batch of a pass over
every FH5 material went in ("A pass over every material"): `fh5_materials.py` and `fh5_badges.py`, the files
before kept as `.before-20261206-fh5pass3`. At 12:02 its second batch followed ("The pass, second and third
batches"): the same two files, the files before kept as `.before-20261206-fh5pass4`. At 12:23 its third batch
followed (the same section): `fh5_materials.py` alone, the file before kept as `.before-20261206-fh5pass5`. At
16:34 the livery paint rule followed ("Livery paint", after it): `fh5_materials.py` alone, the file before kept as
`.before-20261206-fh5livery`. Nothing is committed.
`converter.ini` has no `fh5` line yet, so `--game fh5` asks for it (the first command in "An FH5 car through
`fh6_car.py`").

In short: FH5's files are plain on disk and the importer's readers already take nearly all of them (zips, carbin,
models, textures, colours file, lights). What they don't cover is the materials: FH5 has a material library of its
own, descended from FH2's, and not one of its names is in the FH6 to FH2 material map. A first FH5 to FH2 map has
since been made from the 237 cars both games have ("The FH5 to FH2 material map", below).

## Where things are

The game is at `D:\Games\Forza Horizon 5\Content` (the Microsoft Store build). Its files are readable as they stand:
nothing on disk is encrypted but the database, the engine sound sets and one zip of entity models (below).

| | FH6 | Forza Motorsport | FH5 |
|---|---|---|---|
| Cars | `Content\media\cars\<car>.zip` (705) | `Content\media\pcfamily\cars\<car>.zip` (682) | `Content\media\cars\<car>.zip` (933, 20.2 GB) |
| Material library | `media\cars\_library\Materials.zip` (1859) | `media\base\cars\_library\Materials.zip` (2874) | `media\cars\_library\Materials.zip` (7950), with `Materials_pri_44.zip` (248) and `Materials_pri_301.zip` (33): 8198 names |
| Texture library | `media\cars\_library\Textures.zip` | `media\pcfamily\cars\_library\Textures.zip` (3.4 GB) | `media\cars\_library\Textures.zip` (1.88 GB, 30,324 textures), with `Textures_pri_44.zip` (2390) and `Textures_pri_301.zip` (555) |
| Shaders | `media\cars\_library\shaders\*.zip` | `media\pcfamily\cars\_library\Shaders.zip` | `media\_library\Shaders.zip` (431 `.shaderbin`), and one zip a car in `media\cars\_library\shaders\` |
| Database | `media\stripped\gamedbRC.slt` (a decrypted copy is beside it) | `media\base\db\gamedb.slt` (encrypted, no copy) | `media\stripped\gamedbRC.slt` (encrypted; a decrypted copy, `gamedbRC.decrypted.sqlite`, is beside it since 2026-12-05) |
| Car names | `media\stripped\stringtables\EN.zip` | not looked at here | `media\stripped\stringtables\EN.zip` (another container than FH6's, below) |
| Thumbnails | `media\stripped\RC<n>.zip` | not looked at here | `media\stripped\RC<n>.zip`, `RC<n>HiRes.zip` |
| Engine sounds | `media\audio\modularcars` | `media\pcfamily\audio\fmod` (FMOD banks) | `media\audio\modularcars\<car>-Engine.xml` (923), `media\audio\enginesynth\G_<set>.zip` (1878), `media\audio\fmodbanks` |

Which cars (by zip name, lower case):

| | Cars |
|---|---|
| FH5 | 933 |
| FH5 and FH6 | 535 |
| FH5 and Forza Motorsport | 449 |
| FH5 and FH2 | 237 |
| In all four games | 123 |
| Only in FH5, of the four | 241 |
| In FH5 but not FH6 | 398 (135 of them are in Forza Motorsport, 65 in FH2) |
| In FH6 but not FH5 | 170 |

Among the cars only FH5 has are the Extreme E cars (`spk_*`), the Hot Wheels cars (`hot_*`), the Hoonigan Fords, the
time-machine DeLoreans (`del_bttf*`), the `_he`, `_traffic` and `_stories` variants, and road cars such as the
2021 Bronco. A car has the same Id in its carbin as in FH6's for 535 of 535, and as in FH2's for 237 of 237 (the
918 is 2290).

## The zips

Python's `zipfile` reads them as they are, so nothing like `tools/fmzip.py` is needed. Of the 183,063 entries in
the 933 car zips, 182,130 are deflate (method 8) and 933 are stored; none has a flag set. The 918's 258 files
(73,226,930 bytes) unpack with every CRC right. The library zips (materials, textures, shaders, string tables,
thumbnails) are deflate too.

Two kinds of zip are not readable: `media\stripped\EntityModel.zip` and the engine sound sets
(`media\audio\enginesynth\G_*.zip`, all 51,343 entries) are method 22, the encrypted kind FH6 uses for the same
sound sets.

## A car's files

| | FH2 | FH6 | Forza Motorsport | FH5 |
|---|---|---|---|---|
| Bundle | 1.0 | 1.1 | 1.1 | 1.1 |
| Mesh | 1.7 | 1.12 | 1.8 | 1.9 (all 1,741,245 meshes) |
| Modl | 1.1 | 1.4 | 1.2 | 1.2 (651 cars) or 1.3 (282 cars) |
| VerB, MBuf, Skin | 1.0 | 1.1 | 1.0 | 1.0 |
| Skeleton and animations | Granny (`.gr2`, `.gsf`) | `.skeld`, `.clipd` | Granny (`.gr2`, `.gsf`) | Granny (`.gr2`, `.gsf`), and the bones in `scene\<car>_skeleton.modelbin` |
| Carbin scene version | 5 | 7 | 10 or 11 | 6 (932 cars; `NUL_Car_00` is 5) |
| Carbin model version | 15 | 21 | 21 | 18 |
| ManufacturerColors (MNCL) | 1.0 | 2.0 | 1.1 | 1.1 |
| Material parameter records (MTPR) | `02 00` | `03 04` | not looked at here | `03 01` |
| physicsdefinition.bin | version 20 | 31 | not looked at here | 30 |
| Materials of the car's own | yes | 18 files | none | 1709 files in 381 cars, hardly used (below) |

Each FH5 car is all Modl 1.2 or all Modl 1.3 (1.3 is two bytes longer). The other blobs are Skel 1.0, VLay 1.1,
IndB 1.0, and in a material file MATL 1.2, MTPR 2.0 and MTUD 1.0. There are no `.skeld` or `.clipd` files in any
car. All 933 cars have `scene\<car>_skeleton.modelbin`, and 932 have `scene\ProxyLOD.modelbin`. No car has a
`Manifest.xml`, which FH6's 918 has; nothing in `tools/` reads one.

The vertex elements are in FH6's formats: POSITION as four signed 16-bit numbers with the normal's x in w, NORMAL
as two, TEXCOORD, TANGENT as 10:10:10:2, COLOR0, and a shadow layout with Id -1. But a layout holds only what its
meshes use, where FH6's holds the full set. The 918's windscreen (`glassF_a`):

| | Layouts |
|---|---|
| FH5 | POSITION, NORMAL, TEXCOORD0, 2, 3, TANGENT2; and one with TEXCOORD1, TANGENT1 and COLOR0 as well |
| FH6 | POSITION, NORMAL, TEXCOORD0 to 4, TANGENT0 to 2, COLOR0 |

## The carbin

`carbin.read()` reads all 933 to the last byte, and `carbin.write()` gives every one back byte for byte, with no
change. It takes the Horizon layout for them (scene version below `MOTORSPORT_SCENE`), with FH6's part, upgradable
and upgrade versions (2, 3, 3) and model version 18.

What they hold:

- 87,485 models (67,767 in parts, 19,718 shared), all under `game:\media\cars\<car>\`, and every one is in its
  car's zip. A car has 95 at the median.
- 5,485 of them are `__SLOD` models, in 856 cars (5 a car at the median, 29 at most): the same question Forza
  Motorsport's raise (`forza-motorsport.md`, "The plan: every `__SLOD` in a place of its own").
- The paint values are FH2's zone bits in 32 bits, not FH6's 64-bit hashes: 29,634 of 469,844 are not zero, and
  588 have a bit FH2 has no zone for.
- 108 cars have an upgradable car body.

### Making FH2's carbin from it

`carbin.py convert` would pick `fh6_to_fh2()` for these files, since the scene version is below 8. That is wrong
for FH5: it looks the paint values up as FH6's hashes, so every one of the 29,634 comes out 0 and the car would
not take paint.

A rule of its own is a few lines, tried in scratch (`scripts\carbin_fh5.py`) without touching `carbin.py`:

```python
def _fh2_model_fh5(m):
    m = dict(m)
    m['ver'] = carbin.FH2_MODEL
    m['paint'] = [(k, val & carbin.FH2_PAINT) for k, val in m.get('paint', [])]
    m['draw_groups'] &= ~0x20
    for k in ('damage', 'h17', 'h18'):
        m.pop(k, None)
    return m

def fh5_to_fh2(s, bodies=False):
    return carbin._to_fh2(s, _fh2_model_fh5, bodies)
```

With it all 933 convert, write, and read back as FH2's (scene 5, model 15); the 918's goes from 45,834 to 45,032
bytes. Against FH2's own carbins for the 237 cars both games have, 19,017 models paired by path:

| | The same, of 19,017 |
|---|---|
| Bone name | 19,012 |
| Bone index | 16,226 |
| Matrix, to 1 mm | 18,948 |
| Draw groups | 18,021 |
| LOD flags | 18,248 |
| `h15` | 17,088 |
| Receives | 15,824 |
| Number of AO maps | 19,011 |

Of 67,754 paint entries, 67,620 have the same value as FH2's (the body's bit 1 in 2,586 of 2,637; bit 128 in 2,024
of 2,078; 4 in 376 of 390; 8 in 247 of 256; 16 in 305 of 322; 256 in 102 of 123).

This is in `carbin.py` now (added later on 2026-12-04):

- **`fh5_to_fh2()`** is the rule above.
- **`to_fh2()`** picks the rule a file needs: Forza Motorsport's for a scene of version 8 and up, FH5's for a
  Horizon file whose models are all older than version 21 (where a paint value became a hash), else FH6's.
  `carbin.py convert` uses it, so an FH5 carbin now converts with its paint.
- **`as_fh6()`** gives an FH5 carbin in the form `read()` gives FH6's: scene 7, models 21, and each paint value as
  the hash of the FH6 group named for its zone bit (1 is `Body`, 2 `Stripes`, 128 `WindowTint` and so on). That
  is exact, because every one of FH5's 469,844 paint values holds one of FH2's zone bits or none; the 588 with a
  bit FH2 has no zone for become 0. `fh6_car.py` reads the source car's carbin through it, so its code that reads
  FH6's paint groups, parts and kits reads FH5's without a second form of each.
- **`carbin.py check`** takes FH5's cars folder as a fourth folder. For all 933: read and written back byte for
  byte, converted by `to_fh2()` to the bytes `fh5_to_fh2()` gives, read back as FH2's, and `as_fh6()` written,
  read back and converted as FH6's to those same bytes. FH2's 354 and FH6's 705 give what they gave before.

FH5's carbins also mark a part's stock upgrade as FH6's do, by an Id that is a multiple of 1000 (2,863 of 2,946
upgradable parts; FH6's 2,357 of 2,452), which `fh6_car.plan()` goes by (`scripts\stock_ids.py`).

## The models

`tools/fh6_model.py` reads FH5's models as they are: Mesh 1.9, Modl 1.2 and VerB 1.0 are what FH6's mod cars have,
and Modl 1.3 goes the same way (the converter keeps a Modl's first 14 bytes, whatever its version).
It stops at the first material, though, because of the map (the Materials section):

```
game:/media/cars/_library/materials/exterior_misc/carpaint.materialbin: no stand-in in the map; give one with --material
```

To test the geometry apart from the materials, a throwaway map was made in scratch (`scripts\probe_map.py`): the
real map's rows, then each FH5 material to FH2's library material at the same path, else one of the same file name,
else plain black plastic. It is a test of the converter and not a choice of materials. With it, and nothing else
changed, the 918's body and hood convert onto FH2's own 918 and onto the Cayman GTS:

| | Body (`body_a`) | Hood (`hood_a`) |
|---|---|---|
| Positions by their meshes' own scale | 9,750 of 9,750 | 3,764 of 3,764 |
| Box, x | -0.9688 to 0.9688 (1.94 m wide) | -0.957 to 0.957 |
| Positions outside their mesh's box | none | none |
| Normals within 25 degrees of the triangles', by stream | 89 to 100 % | 94 to 100 % |

Against FH2's own models of the same car:

| | Body | Hood |
|---|---|---|
| Meshes, with the same LOD flags and bones | 69 of 69 | 20 of 20 |
| Box | the same to 0.1 mm | the same to 0.1 mm but y (0.0880 against 0.0891) |
| Converted vertices drawn, each to FH2's nearest of the same LOD | 10,750: median 0.015 mm, 97.2 % within 1 mm, 99.0 % within 1 cm | 4,260: median 0.011 mm, 98.0 % within 1 mm |
| Triangles | 26,742 (FH2's 26,928) | 11,754 (FH2's 11,984) |

So FH5's models are FH2's shapes, a little reduced, in FH6's vertex formats, and the converter's geometry path
needs nothing for them.

### Whole cars through the converter

Every model the carbin names, each onto the base car's part of the same path, with the throwaway map
(`scripts\convert_all.py`, results in `out\conv-<car>.tsv`):

| Car | Modl | Onto | Models converted | Stopped: glass | Stopped: no stand-in | Stopped: no stock MatI |
|---|---|---|---|---|---|---|
| `por_918spyder_14` | 1.2 | FH2's own 918 | 66 of 86 | 8 | 6 | 6 |
| `lam_huracan_15` | 1.3 | FH2's own Huracán | 84 of 111 | 18 | 7 | 2 |
| `for_bronco_21` (only FH5) | 1.2 | the Cayman GTS | 84 of 111 | 9 | 18 | 0 |
| `del_bttf1_81` (only FH5) | 1.3 | the Cayman GTS | 77 of 82 | 0 | 4 | 1 |
| `kia_ev6gt_23` (only FH5) | 1.3 | the Cayman GTS | 84 of 97 | 8 | 5 | 0 |
| `spk_44_x44_21` (only FH5) | 1.2 | the Cayman GTS | 49 of 74 | 0 | 20 | 5 |
| All six | | | 444 of 561 | 43 | 60 | 14 |

All 444 converted models pass the structure check (`scripts\model_check.py`: layout Ids, every mesh's layout,
buffers, index range and vertex rows), and 35 of the 43 `__SLOD` models among the 561 converted.

None of the 117 stops is about reading FH5's file. Each is one of three messages:

- **Glass, 43:** "glass whose layout has no TEXCOORD4 or TANGENT4". Where the converter makes FH2's layouts it
  knows a glass mesh by `/_fmnext/glass/` in its FH6 material path, and gives those layouts the two elements
  FH2's glass shaders read. FH5's glass is in `exterior_glass/` and `interior_glass/`, so its layouts are not
  marked. This is one of the material-keyed rules that needs FH5's paths (next section).
- **No stand-in, 60:** the throwaway map's FH2 material is one whose own textures are placeholders, which
  `stand_ins()` leaves out.
- **No stock MatI, 14:** the throwaway map's FH2 material is one no stock model uses without overrides.

The last two are the throwaway map's choices, and a real map would not make them.

## Materials

This is where FH5 differs, and where the work is.

FH5's MatIs name FH5's own library, which has no `_fmnext` folder. Its folders are `exterior_metal`,
`exterior_plastic`, `exterior_glass`, `exterior_lights`, `exterior_misc`, `interior_plastic`, `interior_metal`,
`interior_leather`, `interior_misc`, `specificuse`, `carcolors`, `carcolors_pbc`, `mfr_badges`, `mfr_emblems` and
so on. Over all 933 cars (`scripts\mati.py`): 440,189 MatIs name 3,410 materials, on 1,243,567 meshes.

| Of FH5's 3,410 materials | Materials | Of its MatIs |
|---|---|---|
| A key of the FH6 to FH2 map | 0 | 0 % |
| The file name of one of the map's keys | 22 | 10.9 % |
| In FH2's library at the same path | 161 | 9.1 % |
| The file name of an FH2 library material (mostly several of that name) | 765 more | 34.5 % |
| Neither a map key, nor in FH2's library by path or file name | 2,484 | 56.4 % |
| In FH6's library at the same path | 75 | 20.8 % |
| The car's own (`media\cars\<car>\materials\`) | 84 | 0.1 % (327 MatIs) |

For comparison, FH6's 918 names 53 materials and 51 are in the map (99.5 % of its MatIs); Forza Motorsport's
MatIs name FH6's `_fmnext` materials, so the map served it as it was. For FH5 it serves nothing.

Is FH5's library nearer FH2's than FH6's is? By name, yes, but not near enough to use directly:

| Library materials | In FH2's library at the same path | With the file name of an FH2 material |
|---|---|---|
| FH5 (8,198) | 1,117 | 2,059 of 7,375 different names |
| Forza Motorsport (2,874) | 967 | |
| FH6 (1,859) | 95 | 337 of 1,628 |

898 of those 1,117 are factory paints (`carcolors`), and most of the rest are paint types, liveries, brakes and
wheel materials. The materials the cars' parts use were renamed and, more to the
point, merged: where FH2 has a file for each finish, FH5 has one material and puts the finish in the MatI's
parameters. Pairing the MatIs of the 237 cars both games have (`scripts\pair_fh2.py`: 19,257 models at the same
path, 75,340 MatIs paired by name) shows it:

| FH5 material | What FH2 has in its place (pairs) |
|---|---|
| `exterior_misc/carpaint` | `basematerials/carpaint` 3,111 of 3,130 |
| `exterior_misc/rubbertrim` | `basematerials/rubbertrim` 1,508, `interiorengine/rubbertrim` 11 |
| `exterior_plastic/plastic_mgl` | `basematerials/blkplastic_mgl` 1,248, then 13 others |
| `exterior_plastic/plastic_smooth` | `basematerials/blkplastic_lgl` 572, `blkplastic_sgl` 292, `plastic_smooth_colored` 253, `blkplastic_ngl` 189, and 33 more |
| `interior_plastic/plastic` | `interiorengine/plastic_smooth_colored` 1,392, `blkplastic_lgl` 1,044, `blkplastic_mgl` 737, `blkplastic_hgl` 329, and 30 more |
| `exterior_metal/chrome` | `basematerials/chrome` 1,635, `chrome_satin` 313, `chrome_polished` 216, and more |
| `exterior_glass/gls_colored` | `basematerials/gls_red` 276, `gls_amber` 81, `gls_tint_001` 42, and more |

Over those pairs:

- 1,535 FH5 materials are seen, and they are 96.4 % of all FH5's MatIs; 632 are seen five times or more (92.7 %).
- One FH2 material stands in half or more of an FH5 material's pairs for 1,439 materials (69.1 % of MatIs), in
  80 % or more for 1,249 (46.2 %), in 95 % or more for 1,112 (24.4 %).
- 50.8 % of the pairs have the same file name on both sides.

Use is concentrated: 36 materials are half of all MatIs, 276 are 90 %, 1,134 are 99 %. 1,924 of the 3,410 are
badges, emblems and stickers (`mfr_badges`, `mfr_emblems`), with 5,499 MatIs between them.

The shaders are nearer FH2's than the names are (`scripts\shaders.py`). 157 of FH5's 431 shader names are among
FH2's 276. Of the 188 shaders FH5's car MatIs are drawn by, 70 have a name FH2 has, and they draw 46.5 % of the
MatIs (`ch2diffnormglossalphaemissive`, `carpaint_standard`, `m_ch2normglossalphaemissive`); the ones FH2 hasn't
are FH5's newer ones (`int_ch2_simplenormalao_glossvar`, `simplediffuse`, `int_simplediffuse`, `ext_simplemetal`).
An FH5 material and the FH2 one most often in its place have the same shader for 42.1 % of MatIs. On the 34,687
paired MatIs that are on the same shader, 16,805 set the same parameters, and of the 25,498 numbers both set,
16,220 are the same to 0.002. So where the shader is the same, about half of a MatI's own values could be carried
across, which FH6's cannot.

The parameter record differs from both games':

| | Record |
|---|---|
| FH2 | `02 00`, hash (4 bytes), type (1), value |
| FH5 | `03 01`, hash (4), a flag, an extra 4 bytes when it is set, type (1), a 16-byte GUID, value |
| FH6 | `03 04`, hash (4), a flag, an extra 4 bytes when it is set, type (1), a 16-byte GUID, value |

So FH5's record is FH6's with another tag. (An earlier version of this table had `00` where the flag is. Most
records of a MatI have the flag clear, but 1,595 of the 1,898 badge library files have one with it set, and a reader
that takes it for `00` loses its place there.) A sampler's value is 16 bytes in a material and 12 in a shader's
defaults.

A library file names only some of its shader's parameters. The rest are the shader's defaults, and both games
keep those in the shader's own file: the `DFPR` blob of each `.shaderbin` in `media\_library\Shaders.zip` is a
list of the same records (FH2's `02 00` with a one-byte count, FH5's `03 01` with a two-byte count). The reader
in `tools\fh5_badges.py` reads 273 of FH2's 276 and 441 of FH5's 443 (the others hold a type 8 it does not know;
none is a car's).

Not looked into: the scratch reader did not parse the parameters of 103 FH5 MatIs, and the texture parameters of
paired MatIs were not compared.

What the converter keys on FH6's paths: `_fmnext` is in 15 lines of `fh6_model.py` and 52 of `fh6_car.py` (the
rules that find lamps, glass, number plates, dials, labels and paint by their FH6 material). Each needs its FH5
path beside it; glass and number plates in `fh6_model.py` have theirs now ("The glass, plate, badge and brake
emblem rules", below). The map's CSV itself needs no new shape: `stand_ins()` reads `fh6_material` and `fh2_material`
columns, and no FH5 name collides with an FH6 key.

The cars' own material files are almost unused: 381 cars carry 1,709 `.materialbin` files, but only 327 MatIs (84
materials) name one. The 918's 22 are left from FH2 and no MatI names them.

## The FH5 to FH2 material map

A first map now exists, made the way the FH6 one was: `FH5-to-FH2-material-map.csv`, with
its notes beside it (`.md`) and the builder in `CarBackport\tools\material_map_fh5.py` (it reuses
`material_map.py`'s readers, which take FH5's Mesh 1.9 as they are). It is a one-to-one map: it does not yet pick
FH2's finish from a MatI's parameters.

How it is made. Each FH5 mesh of a car both games have is paired with FH2's mesh of the same model file, name and
LOD, and the two meshes' materials are a pair:

| Over the 237 cars | |
|---|---|
| Model files at the same path | 19,257 |
| FH5 meshes with a material in them | 249,479 |
| Sure pairs (the same index count too, so the same geometry) | 218,289 |
| Single pairs (the only mesh of that name and LOD in both games) | 993 |
| Paired in order only, not used | 10,202 |
| FH5 materials paired | 1,520 |

The single pairs say what the sure ones say: for the 114 materials both kinds saw, 680 of 986 single pairs are on
the sure pairs' first FH2 material, where 112,080 of 152,901 of the sure pairs themselves are.

The CSV has the FH6 map's columns, with FH5's material in `fh6_material`, so `stand_ins()` reads it as it is.
Two things differ from the FH6 map:

- **Usable rows come first.** The converter takes the first row whose FH2 material is not a template (one whose
  own textures are the `defaultch` placeholders), and then needs a stock MatI of it with no parameters of its own to
  copy; it stops if there is none. FH2's library has 3,493 materials, 202 are templates, and a stock model uses
  1,345 with no parameters. So each FH5 material's rows are the usable ones first, most meshes first, then the
  rest. 1,098 of the 1,520 materials have a usable row, and the first usable row is the FH2 material of 149,051 of
  the 219,282 pairs (68.0 %). Columns `sure`, `usable` and `from` are added at the end.
  (`fh6_car.py`'s `donor_options()` does this choosing for FH6, but only for `_fmnext` paths.)
- **Borrowed rows.** An FH5 material that a car names but that has no usable row gets one borrowed from the
  material of the same folder whose name starts most like its own (`exterior_glass/gls_windshield` from
  `gls_windsheild`, `interior_leather/leather_coarse_dirty_001` from `leather_coarse_mgl`), else its folder's
  most used stand-in: 363 by name and 84 by folder. Badges, emblems, stickers, makers' fabrics and number plates
  (`mfr_*`, `amw_badges`, `badges`, `plates`, and anything named for an emblem or badge: 1,662 names) get none,
  since each is a picture of one thing; `specificuse`
  borrows by name only. A borrowed row is written before the material's unusable rows, so the converter takes it.

What it covers, over every MatI of all 933 cars (`scripts\coverage_map.py`, with `stand_ins()` itself, on the
file as it is now):

| | Materials | MatIs |
|---|---|---|
| A stand-in from the map | 1,488 | 392,232 (89.1 %) |
| FH2's library has it at the same path (the converter takes FH2's own, no map needed) | 161 | 40,177 (9.1 %) |
| Not in the map | 1,460 | 6,727 (1.5 %) |
| In the map, but FH2 only has templates or cars' own files in its place | 217 | 726 (0.2 %) |
| A car's own, or no path | 84 | 327 (0.1 %) |

So 98.2 % of FH5's MatIs have a stand-in. What is left is number plates (3,127 MatIs), badges and emblems (2,859),
makers' fabrics (616) and `specificuse` (556: the sat-nav screen, door seams, the windscreen banner).

A stand-in is not always one the converter can write. It copies a stock FH2 MatI that has no parameters of its
own, and some FH2 materials are never used that way (`scripts\nodonor.py`, against the list `fh6_car.py` keeps in
`CarPacks\work\fh2-donors.json`):

| | Materials | MatIs |
|---|---|---|
| A stand-in from the map that no stock model uses without parameters | 27 | 533 |
| The same path in FH2's library, and no stock model uses it without parameters | 63 | 576 |

That is 1,109 MatIs, so 98.0 % have a stand-in the converter can write as it stands. Of the first group 425 are
one material, `exterior_misc/brake_emblem` (the maker's name on a brake caliper): FH2 has `brake_emblem` too, but
every stock caliper gives it its picture as a parameter. The other 26 are badges whose FH2 badge is the same. The
second group is traffic cars' detail materials (272), paints (128) and brake parts (126); the converter was not
tried on a model that names one of those.

How right the first stand-in is: 35.9 % of the pairs are on an FH5 material whose first FH2 material has 95 % or
more of its pairs, 20.9 % on one with 80 to 95 %, 11.6 % on one with 50 to 80 %, and 31.5 % on one with under half.
The last group is the merged materials (`exterior_plastic/plastic_smooth` 36 %, `interior_plastic/plastic` 30 %,
`exterior_lights/lights_ch1bump_ch1lmask` 24 %), where the choice has to come from the MatI's parameters.

### Whole cars with the map

The same six cars, every model the carbin names, through `fh6_model.convert()` with this map and nothing else
(`scripts\convert_map.py`). "As the converter stands" is `fh6_model.py` untouched; the last column is with the one
glass test in `structural()` answering for FH5's `exterior_glass/` and `interior_glass/` folders as it does for
`_fmnext/glass/`, done in scratch around the call:

| Car | As the converter stands | Stopped: glass | Badge, emblem, maker's fabric | Brake emblem | Plate | Other | With glass known |
|---|---|---|---|---|---|---|---|
| `por_918spyder_14` | 72 of 86 | 8 | 5 | 0 | 1 | 0 | 80 |
| `lam_huracan_15` | 84 of 111 | 18 | 3 | 4 | 2 | 0 | 102 |
| `for_bronco_21` | 90 of 111 | 12 | 7 | 0 | 1 | 1 | 102 |
| `del_bttf1_81` | 80 of 82 | 0 | 0 | 0 | 1 | 1 | 80 |
| `kia_ev6gt_23` | 83 of 97 | 11 | 0 | 0 | 2 | 1 | 94 |
| `spk_44_x44_21` | 66 of 74 | 0 | 3 | 4 | 0 | 1 | 66 |
| All six | 475 of 561 | 49 | 18 | 8 | 7 | 4 | 524 |

How this was measured: all 561 models were run with the build of the map before the last one
(`out\map-<car>.tsv`). The last build changed the first stand-in of 33 materials (`out\changed-keys.txt`), so the
64 models that name one of them were run again with the file as it is now (`out\map2-<car>.tsv`). 56 came out as
before, and the eight brake calipers of the Huracán and the X44 changed, as below. The table is the two together.

With the throwaway map it was 444 of 561, and 74 of its stops were the map's own choices; with this map eight
are, the brake emblems. Every stop is now one of the things that want a rule:

- **Glass, 49:** the `_fmnext/glass/` test. All 49 convert once it knows FH5's two folders.
- **Badges, emblems and makers' fabrics, 18:** `mfr_badges`, `mfr_emblems`, `mfr_fabric`, left out of the map on
  purpose.
- **Brake emblems, 8:** `exterior_misc/brake_emblem` on the calipers. The converter picks FH2's
  `basematerials/brake_emblem` and stops, "no stock model uses it without overrides": FH2's calipers always name
  the picture in the MatI. The build before gave these an Audi emblem instead (4 meshes of the shared cars pair
  that way) and the eight models converted, with an Audi emblem on both cars. A stop is the better answer; the right
  one is the converter writing `brake_emblem` with the caliper's own picture.
- **Number plates, 7:** `plates/plateus_atlas` and `plateuk_atlas`. FH6's plates are not drawn, by a rule keyed
  on `_fmnext/plates/`.
- **Other, 4:** `specificuse/nav_screen` (2), `specificuse/windshieldbanner_base` (1), and the DeLorean's own time
  display (`z_del_bttf1_alt_001/gauges_time`, 1).

Are the stand-ins the right ones? For the two cars FH2 has, each converted model's MatIs against the MatIs of the
same name in FH2's own model (`scripts\standin_check.py`):

| | 918 Spyder | Huracán |
|---|---|---|
| MatIs paired | 318 | 335 |
| The material FH2's own car has | 189 (59 %) | 220 (66 %) |
| The same file name in the other folder (`basematerials`, `interiorengine`) | 34 | 14 |
| Another material on the same shader | 29 | 60 |
| Another material on another shader | 66 | 41 |

These are the models as the file now makes them (`out\map3-<car>`: the first run's, with the 64 run again put over
them and the Huracán's four calipers left out, since they stop). The differences are the merged materials again:
`interiorengine/plastic_smooth_colored` where FH2's car has `blkplastic_lgl` or `blkplastic_mgl`, one lamp
reflector or lens pattern for another, a stock symbol material where the car had its own.

Two rules in the builder came from this check. One of FH2's `badges/` materials stands in only for a material of
FH5's badge folders (that is what took the Audi emblem off the brakes), and ties are broken by name so that two
runs write the same file. A caller that walks a material's other rows, as `donor_options()` does for FH6, should
take only rows whose `usable` is 1: the Audi emblem is still in the brake emblem's rows, as what was measured.

State of the file, 2026-12-04: the CSV on disk is the build with those two rules (SHA-256 `B2BF8D5D...`, 5,568
rows for 1,816 FH5 materials, 447 of them borrowed), made with:

```
python -I CarBackport\tools\material_map_fh5.py <FH2 Mount>\media\cars <FH5 Content>\media\cars CarBackport\FH5-to-FH2-material-map.md CarBackport\FH5-to-FH2-material-map.csv
```

Checked on this file:

- A second run of the builder wrote the same CSV and the same notes, byte for byte (`out\map-again.csv` and
  `.md`, the same SHA-256 as the two on disk).
- The coverage table above is measured on it.
- Every converted model passes the structure check the first 444 passed (`scripts\model_check.py`): the 532 of
  the first run and the 57 the second run wrote (eight of those are the calipers, which it only wrote through
  the scratch retry onto the Audi emblem), 589 files, none with anything wrong.

Not checked: nothing here has been in game, the converted models' pictures were not looked at, and what FH5's
textures and parameters should carry across is not in a one-to-one map at all.

### The glass, plate, badge and brake emblem rules

Added on 2026-12-04, after the table above: the four things its stops asked for. Glass and plates are a small
change in `tools\fh6_model.py`; badges and brake emblems are a new file, `tools\fh5_badges.py`, which
`fh6_car.py` now calls (below). `carbin.py` is as it was.

**Glass** (`glass_material()`, `glass_tint()` in `fh6_model.py`):

- The converter knows FH5's glass by its two folders, `exterior_glass/` and `interior_glass/`, as it knows FH6's
  by `_fmnext/glass/`. So an FH5 glass mesh gets FH2's glass vertex layout (TEXCOORD4 and TANGENT4, which FH2's
  glass shaders read), and the 49 stops are gone. 92 models that converted before did so without
  that layout; they have it now.
- The tint is read from FH5's `03 01` record. It is the same parameter as FH6's (`GlassColorColorParam`). A red
  lens gets `basematerials/gls_red` and an amber one `gls_amber`, whatever the map says, as an FH6 lens does
  when its pattern is not known. This matters because FH5 has one material for every coloured lens:
  `exterior_glass/gls_colored` is red in its library file, and the map sends all of it to `gls_red`, amber
  lenses too.
- Any other colour is set on the stand-in, where the stand-in's library file has a tint to set over: in the six
  cars, white over a red stand-in 17 times (a clear lens on `gls_colored` or one of the patterned
  glasses), blue once, and the smoked greys.
- A MatI that sets no tint keeps the map's stand-in.

Not done for glass: FH5's own lens patterns are not carried (a red or amber patterned lens becomes plain
coloured glass, and another keeps the stand-in's pattern), and a tint is not set on a stand-in whose library file
has none (`basematerials/gls_window`: a darkened window comes out FH2's ordinary window glass). Both are as the
converter does for FH6 without the `--lens` option, which `fh6_car.py` works out from FH6's files only.

**Number plates** (`PLATE_MATERIAL`): a MatI on FH5's `plates/` folder is not drawn, as one on FH6's
`_fmnext/plates/` is not; the plate lamp's glass (`plates/plate_light*`) is kept. In the six cars every such MatI
is in a plate's own model (`plateus_a` and the like), which `fh6_car.py` leaves out by its file name anyway.
Since 2026-12-07 the plate is converted, and its own MatIs are given by name ("The number plate", below).

**A stand-in given by a MatI's name** (`--material @<name>=...`) no longer needs its material to have a row in
the map. The badge options below use this.

**Badges, emblems, makers' fabrics and stickers** (`fh5_badges.py`). FH5's badges are FH2's kind: a library
material in `mfr_badges/`, `mfr_emblems/`, `mfr_fabric/`, `mfr_stickers/` or `amw_badges/` (1,898 materials,
5,468 MatIs), on one of FH2's own badge shaders, with its pictures named in the library file and most MatIs
setting nothing. FH2's library has few of those files, so there is no stand-in to map to. The module makes each
one an FH2 MatI instead: a copy of a stock FH2 MatI on the same shader, with every parameter of the badge set
over it.

| FH5 shader | MatIs | FH2 shader used |
|---|---|---|
| `badge_ch1difnormglossao` | 2,423 | the same |
| `badge_clc_diffusemetallerpch1masknorm` | 1,117 | the same |
| `badge_simplemetal` | 894 | `badge_metal_ch1normalglossopacitylocalao`, FH2's nearest: it has no place for a diffuse colour and two parameters whose names were not found, which are left out |
| `badge_metal_ch1normalglossopacitylocalao` | 600 | the same |
| `badge_ch1difgloss` | 269 | the same |
| `badge_ch1difnormglossao_rtint`, `dnu_badge_ch1difnormglossao` | 78 | `badge_ch1difnormglossao` |
| `badge_clc_2metaldiffuselerpch1` | 57 | none: no stock FH2 MatI of it without overrides was found, so these keep their stand-in |

What the parameters are set to:

- **FH2 has the badge too** (a file of the same name in its `badges/` folder, on the same shader, naming at
  least one of the same pictures): FH2's own numbers and pictures, then whatever the FH5 MatI itself sets.
- **FH2 has not:** FH5's values, from its shader's defaults, its library file and the MatI, in that order.
- **Parameter names:** FH5's are FH2's with `_` before `Texture` and `Tiling` (`DiffuseA_Texture` for
  `DiffuseATexture`), and `F0aVector4` where FH2's shader has `F0aF0Value`. The 309 names are a table in the
  file, since a parameter is stored as the CRC-32 of its name.
- **Gloss is cubed.** FH5's gloss is on another scale: on the badge files both games have, FH5's number is the
  cube root of FH2's (0.1 is 0.464, 0.19 is 0.575, 0.3 is 0.669, 0.453 is 0.768, 0.672 is 0.876), and the
  shaders' own defaults agree (0.234 in FH2's file, 0.613 in FH5's). Some popular values were set again by hand
  in FH5 (FH2's 0.75 is 0.948 there, 0.9 is 0.988), so a cubed value can be off by that much. One made badge
  could be set against FH2's own: the Huracán's dashboard badge comes out 0.27768 where FH2's car has 0.27769.
- **Other numbers go in as FH5's.** F0 differs between the games for plastics (FH5 uses 0.04 everywhere, FH2
  0.018 to 0.046) and FH5's black is 0.002 where FH2's is 0.007; these were left alone.
- **Pictures:** FH2's own file where its library has that file name; FH2's shader default where FH5's is its own
  shader default; otherwise FH5's file, written into the pack in FH2's layout block for block
  (`swatchbin.fh2_pack()` on a stock FH2 texture of that format, size and mip count). Nothing is decoded. Of 400
  FH5 pictures FH2 has under the same name, 291 repack into FH2's own file byte for byte.
- Nothing of the badge the copy was made of is left: every parameter of the FH2 shader is set, from the list
  above or from FH2's shader defaults.

**Brake emblems** go the same way, as a badge FH2 has too: FH5's `exterior_misc/brake_emblem` and FH2's
`basematerials/brake_emblem` are one shader. The numbers are FH2's library file's, and the FH5 MatI's own
parameters (the maker's picture, the colour, the switches) go over them.

Measured (`scripts\badge_test.py`, `badge_wide.py`, `rules_check.py`, `run_rules.ps1`):

| Car | Converted before the rules | With them | Still stops |
|---|---|---|---|
| `por_918spyder_14` | 72 of 86 | 86 | |
| `lam_huracan_15` | 84 of 111 | 111 | |
| `for_bronco_21` | 90 of 111 | 110 | `specificuse/windshieldbanner_base` |
| `del_bttf1_81` | 80 of 82 | 81 | its own time display, `z_del_bttf1_alt_001/gauges_time` |
| `kia_ev6gt_23` | 83 of 97 | 96 | `specificuse/nav_screen` |
| `spk_44_x44_21` | 66 of 74 | 73 | `specificuse/nav_screen` |
| All six | 475 of 561 | 557 | 4, none of them glass, a plate or a badge |

- **Nothing is retried now.** Every one of the 557 converts on the first call, with the map, the badge options
  and nothing else; the scratch detour for glass is not used.
- **Models that converted before:** 378 of the 475 come out the same bytes. The 97 others are 92 with glass
  (the layout, and for 35 of them a lens's material or tint as well) and 5 with a badge that had a stand-in in
  the map and is now the car's own.
- **Glass in the logs:** 37 red and 8 amber lenses put on `gls_red` and `gls_amber`; a tint set on the stand-in
  26 times (white over red 17, black over white 4 and over red 1, the smoked greys 3, blue 1).
- **Plates:** 19 MatIs not drawn, all in the plates' own models.
- **Badges and brake emblems in the six cars:** 33 MatIs (the Huracán 12, the 918 5, the Bronco 8, the X44 8;
  the DeLorean and the EV6 have none), all made, 12 of them as badges FH2 has too, with 26 pictures written.
  Each is in its converted model byte for byte as the module made it, and the eight calipers convert.
- **Badges in 60 other cars** (every fifteenth of the 933, nothing written): 272 of 278 different badge MatIs
  made, 41 as badges FH2 has too, 434 pictures made, every one reading back as an FH2 texture
  (`swatchbin._fh2_checked()`). The six not made: three on `badge_clc_2metaldiffuselerpch1`, two makers'
  materials on `m_ch1normglossalphaemissive`, which is not a badge shader, and one whose picture FH5 has not got.
- **Structure:** all 557 converted files pass `model_check.py`.
- **Against FH2's own cars** (`standin_check.py`, as the table above): the 918 has the material FH2's car has on
  202 of 345 paired MatIs (59 %), the Huracán on 242 of 376 (64 %). A made badge counts as another material
  here, since the copy keeps the path of the MatI it was made of.
- **FH6 is unchanged:** FH6's 918, all 87 models through the converter before and after the change, on FH6's
  map: the same bytes and the same log for every one. That car has 41 glass MatIs, 26 with a tint (8 red or
  amber) and 2 plate MatIs, so the changed lines ran. `fh6_model.py` changed during the day for another reason (reflectors), so this was
  done twice, on the morning's file and on the file the rules went into, with the same result; and FH5's
  Huracán, 111 models, comes out the same bytes with the rules on either. The file now in `tools` is byte for
  byte the copy the second check ran on; the file before the change is beside it as
  `fh6_model.py.before-20261204-fh5rules`.

**The call from `fh6_car.py`** (added later on 2026-12-04, `badge_args_fh5()`):

- `badge_args()`, which gives each model's `fh6_model` call FH6's own badges, now ends by asking
  `badge_args_fh5()` for FH5's. That calls `fh5_badges.model_options(<FH5 Content>, <FH2 game files>, <base car>,
  <the model's bytes>, <badge-matis folder>, <the model's name>, <a dict kept for the car>)`, adds the
  `--material` options it returns to the model's, and writes the pictures into the pack's model folder under
  `Textures\Badges\Swatches\`, where FH6's badge pictures go. The MatI data is in the build folder's
  `badge-matis`, beside FH6's.
- **A new setting, `fh5`,** FH5's Content folder: `fh5 =` in `converter.ini`, "FH5 Content folder" on the
  page's Settings, or `python tools\fh6_car.py setup --fh5 <folder>`. It may be empty, and is today: nothing
  checks it, and without it the call gives nothing.
- **It only acts on an FH5 model.** A model is FH5's when its `Modl` blob is version 1.2 or 1.3 (the 918, the
  Bronco and the X44 are 1.2, the Huracán 1.3); FH6's is 1.4. The check is needed because FH6's library has an
  `amw_badges` folder as well. So an FH6 car is made as before whether `fh5` is set or not.
- **The build log** says `badges: N FH5's own` for a model, and the car's summary line counts them apart:
  `> badges: 0 FH6's own (), 12 FH5's own, 4 pictures made`. With none, the line is the one it was. A badge that
  can't be made keeps its stand-in and is listed there with the reason, as FH6's are.

Measured (`scripts\car_badges_test.py`, which calls `Model.badge_args()` for every model of an unpacked car as a
build would, and `car_badges_cmp.py`):

| Car | Models with badge options | Options | Pictures |
|---|---|---|---|
| `lam_huracan_15` | 12 | 12 | 4 |
| `por_918spyder_14` | 5 | 5 | 6 |
| `for_bronco_21` | 7 | 8 | 9 |
| `spk_44_x44_21` | 7 | 8 | 7 |

- The same 33 MatIs and 26 pictures as the module's own test above, with the same contents, file for file.
- The Huracán's 12 badge models, converted with the options the car tool gave, are the same bytes as the six-car
  run's.
- With `fh5` empty: no options, nothing written, and the summary line as before.
- **FH6 is unchanged:** FH6's 918 through `badge_args()` of the file before (with `fh5` empty) and of the new one
  (with `fh5` set): the same 39 options on 21 models, the same 69 files by SHA-256 and the same 22 log lines.
- The file now in `tools` is byte for byte the copy these ran on; the file before is beside it as
  `fh6_car.py.before-20261204-fh5badges`. The change went in as one step (`scripts\apply_car.py`).

Not done, and what it needs:

- When this was measured `fh6_car.py` could not be given an FH5 car, so the call was run on unpacked cars from a
  script. It can now, and a build makes the same badges ("An FH5 car through `fh6_car.py`", below).
- **Nothing has been in game.** The MatIs read back with both CRCs right and the pictures read back as FH2
  textures, but whether a badge looks right is not known: the gloss rule, FH5's F0 and colours, and
  `badge_simplemetal` on FH2's fuller metal shader are the places to look first.
- Packs grow: the pictures made for 60 cars are 150 MB, 2.5 MB a car on average (a 512 by 512 uncompressed
  normal map is 1.4 MB).

## An FH5 car through `fh6_car.py`

Added later on 2026-12-04: the source switch, items 1 and 2 of the list at the end.

```
python tools\fh6_car.py setup --fh5 "D:\Games\Forza Horizon 5\Content"
python tools\fh6_car.py list --game fh5
python tools\fh6_car.py plan POR_918Spyder_14 --game fh5
python tools\fh6_car.py make POR_918Spyder_14 --game fh5
```

`--game fh5` goes with `list`, `bases`, `plan`, `audio`, `make` and `import`. Without it nothing changes: an FH6
car is planned and built as before (the checks are at the end of this section).

**How the switch works** (`use_game()`). FH5 keeps its cars and libraries where FH6 does, so the switch puts
FH5's Content folder in FH6's place for everything that reads the car's zip or a library, and keeps FH6's own
folder for what FH5 cannot give yet:

| | Read from |
|---|---|
| The car's zip: models, carbin, textures, lights, dash, masks, AO maps | FH5 |
| The material and texture libraries its files name | FH5 |
| The material map | the FH5 map: `map5` in `converter.ini`, else `FH5-to-FH2-material-map.csv` beside the FH6 map |
| Badges, emblems and brake emblems | FH5, by `fh5_badges.py` |
| Name, year, price, maker | FH6's database and string table, the row of the same car; FH5's own for a car FH6 hasn't got |
| Mechanical rows (engine, drivetrain, tyres and the rest) | FH6's database; FH5's own rows for a car FH6 hasn't got |
| Thumbnail | FH5's own picture (FH6's of the same car where FH5 has none) |
| Engine sound | FH6's sound of the same car (its XML and the decoded sets); an FH2 engine's for a car FH6 hasn't got |

- **Every FH5 car can be made** since 2026-12-05, with FH5's decrypted database in place ("FH5's database beside
  FH6's", below): the 535 both games have on FH6's rows, as before, and the 398 FH6 hasn't got on FH5's own.
  Without the decrypted database only the 535 can be made, and a car FH6 hasn't got is refused with a line that
  says where to put it. (Until then this section's builds were all of shared cars.)
- **The carbin** is read through `carbin.as_fh6()` ("Making FH2's carbin from it", above), so the plan sees
  FH5's parts, kits and paint groups as it sees FH6's.
- **Kept apart from the FH6 car of the same name.** The work folder is `<car>--fh5`, the pack is
  `<its name>-fh5`, and `pack.ini` says `source = fh5` and "from Forza Horizon 5". An installed pack of the FH6
  car is another car to the tool, so neither build takes the other's name, base or car Id.
- **Two new settings:** `fh5` (FH5's Content folder, needed) and `map5` (the FH5 map, may be empty).

**What was measured.** Everything ran from scratch copies of the tools with a work folder in scratch; nothing
was installed and nothing has been in game. Other work changed `fh6_car.py` twice during the day, so the change
was put again on each newer file: the builds below ran on the second copy (`tools9`), and the copy that went
into `tools\` (`tools10`, one step newer) had the quick checks again and one more build (the last bullet).

- **FH5's 918 on FH2's own 918** (`make POR_918Spyder_14 --game fh5 --base POR_918Spyder_14`): the build runs to
  the end in about four minutes. 74 parts, every model made, 0 problems in the pack check, and a pack of 79 MB.
  Badges: 5 FH5's own, 6 pictures. Lights (126 on 6 lamp models, 10 presets), livery masks, the dash (9
  pictures), the Forzavista pins, the ground shadow and the AO maps are made from FH5's files; the engine sound
  from FH6's. Three materials FH2 hasn't got take a stand-in.
- **The same car drawn by its own carbin** (`--carbin fh6`): 0 problems again. The pack's carbin has 5 parts, 2
  upgradable parts and 88 models, with 23 of the base car's 23 part Ids. Its paint zones are exactly those of
  FH2's stock 918 (11 on zone 1, 1 on 4, 4 on 8, 4 on 16, 9 on 128), and all 337 paint entries that pair by name
  with the stock car's have the same zone (`scripts\pack_carbin.py`).
- **A car FH2 hasn't got** (`HON_CivicTypeR_18`; the tool chose `REN_MeganeRS250_10` as its base): 67 parts, 13
  of them hidden, every model made, 0 problems, a pack of 128 MB. Badges: 10 FH5's own, 8 pictures. Lights: 155
  on 6 lamp models. Four stand-in materials.
- **Two steps left the base car's in place** in those three builds: the collision hull (`physicsdefinition.bin`
  is version 30, which `fh6_physics.py` refuses) and the factory colours (MNCL 1.1, which `fh6_colours.py`
  refused then). The build says so and goes on.
- **The last build, with the files that went into `tools\`** (FH5's 918 on FH2's 918 again, at 21:54): one step
  fails now, the collision hull. The factory colours are made from FH5's file, because `fh6_colours.py` learnt
  MNCL 1.1 that evening for Forza Motorsport and FH5's file is the same kind: 12 colours (the base car's has
  12), each with a paint of the pack's own in FH5's preview colour. Whether those 12 paints are the right kind
  (solid, metallic, pearl, matte) was not checked. Everything else is as in the first build: 0 problems, 5
  badges FH5's own and 6 pictures, 126 lights, a pack of 78 MB.
- **And once more with FH5's collision file read** (the same car, at 22:06, with every tool as it is in `tools\`
  now, Forza Motorsport's lights change included): the build ends "all made", with nothing left as the base
  car's. The collision hull is FH5's own, 2 hulls, 4.68 x 1.95 x 1.06 m, which is the size of FH2's own 918's.
  The colours, badges and lights lines are the same as in the build before, and the pack check finds 0 problems.
- **A car FH6 hasn't got** (`FOR_Bronco_21`) is refused with a line that says why. `list --game fh5` gives 535
  cars. (So it was then. With FH5's database it is made, and the list has 933: "FH5's database beside FH6's".)
- **`carbin.py check`:** FH2's 354 carbins are written back byte for byte; FH6's 705 convert and read back with
  the paint zone counts they had before; FH5's 933 are written back, converted by `to_fh2()` to the bytes
  `fh5_to_fh2()` gives and read back as FH2's, and `to_fh2(as_fh6(s))` gives those bytes too.
- **FH6 is unchanged:** `plan()` of three FH6 cars (the 918, the Mustang GTD, the Huracán) gives the same plan,
  byte for byte as JSON, with the tools as they were and with the change; so do `pack.ini`'s text, the work
  folder's name and the installed-pack test for those cars, and what the car tool reads and converts of all 705
  FH6 carbins (`scripts\plan_cmp.py`, `fh6_same.py`; run again on the copy that went in). FH6's 918 was also
  built whole before and after: all 667 files of the build are the same, and `report.txt` is the same once the
  folder names are taken out (`scripts\build_cmp.py`).

**Limits to keep in mind.** For a car both games have, the name, the data and the engine sound are FH6's of the
same car, which is right only as far as the two games' cars are the same car (their stock rows are: 97.9 % of
the values the importer takes are the same in both databases). The materials go through the one-to-one map,
so a merged FH5 material gets one FH2 material whatever its parameters say; since "The finish rule" (below) its
colour, gloss and metal colour are the part's own. And an
FH5 car and the FH6 car of the same name are two cars to the tool: installing both gives the game two.

## FH5's own lamps and dials

Added 2026-12-05: the first two of the rules `fh6_car.py` and `fh6_model.py` keep for a material they know by its
FH6 path (item 5 of the list at the end). The rest are listed at the end of this section.

**Why FH6's rules can't just be given FH5's paths.** FH5 keeps a car's own pictures and numbers in its MatIs, as
FH2 does, and the map's stand-in is a stock FH2 MatI of another car that has none of them. Over the 535 cars FH5
shares with FH6 (48,341 models, 224,130 MatIs; `scripts\rules_survey.py`) and the 237 it shares with FH2
(68,289 MatIs that pair by model and name; `scripts\rule_pairs.py`, `class_pairs.py`):

| Class | FH5's material | MatIs | What the stand-in loses |
|---|---|---|---|
| Lamp housings | `exterior_lights/` (shaders FH2 hasn't got) | 9,144 | which light it follows |
| Lit glass over a lamp | `exterior_litglass/gls_lightbulb` | 3,987 | which light it follows |
| Dials | `interior_misc/int_gauges` | 412 on 356 cars | the day and night pictures (367 name the car's own) |
| Lens patterns | `exterior_glass/gls_ch1_custom` and others | 2,289 | the pattern picture and its tiling |
| Switch labels | `interior_misc/int_symbols_emissive`, `int_doortags` | 4,564 on 504 cars | the car's symbol sheet (3,348) |
| Livery paint | `exterior_misc/carpaint_livery`, `sticker_cutsom` | 1,364 | the car's own sheet (723) |

So each class needs FH5's own rule: read what the FH5 MatI sets and put it on FH2's material. FH6's rules read
FH6's parameters, which FH5 hasn't got.

### The lamp rule

**What was wrong.** An FH5 car built before this had every lamp set to light 70, which is FH2's "none": the
converter read a light only from FH6's lamp materials, and gave a lamp-capable stand-in none otherwise. The M5's
build had 27 such lines.

**What FH5 has.** A lamp MatI names the light it follows as an integer: `CarLightParameterCarLightParam` on
FH5's `lighting_` shaders, `LightFunctionCarLightParam` (FH2's own name) on the older ones and on lit glass.
28,373 of the 29,339 lamp MatIs of all 933 cars set it themselves; 881 more follow their library file's value,
which is 0 (the brake lights) for 53 of the 71 lamp materials. The numbers are FH6's scheme, measured against
FH2's own MatIs of the same model and name (`scripts\lamp_codes.py`):

| FH5 | FH2 | |
|---|---|---|
| 0, 1, 13, 15, 18, 20, 21, 32, 69 | the same number | |
| 17 | 37 | |
| 71 | 17 | 165 of 218 pairs; 13 for 41 |
| 46 | 32 | |
| 70, 72 | 21 on the left, 20 on the right | a turn signal of either side |

**The rule** (`fh6_model.py`: `LAMP5`, `light_code5()`, `lamp_side()`, and three lines in the lamp-capable
stand-in's branch of `convert()`). For a model that is FH5's (its Modl blob is version 1.2 or 1.3), a
lamp-capable stand-in for one of FH5's lamp materials follows the light FH5's MatI names, by the table; one
that names none follows its material's own. A turn signal's side is told by the part's name as FH6's rule tells
it (`headlightL_a`), else by a wider list (`glassLTL_a`, `wingMirrorR_a`, `fendersSideMarkerLBulbs_a`,
`doorLFCustom_a`), else by the MatI's own name (`gls_lightbulb_custom_L`, `lbk_outer_Left`,
`LBK_smoothChrome_custom_Head+L`). One whose side can't be told gets 32, the running lights, as FH6's rule gives.

**Measured** (`scripts\lamp_rule.py`, `..\out\lamp_rule3.txt`): over the 6,495 lamp MatIs that pair with an FH2
MatI that has a light, the rule gives FH2's own light for 4,993 (77 in 100; FH6's rule alone, by the part's name
only, gave 4,257 of 5,811). By how a turn signal's side was told: 973 of 1,350 by the part's name, 166 of 191
by the MatI's name, 6 of 313 where no side is told. Of the lamps that name no light, 195 of 208 come out FH2's.
The misses are mostly lamps the two games light differently (FH5's 69 where FH2 has 0, 53 times; 71 where FH2
has 13, 91 times) and the turn signals in parts that hold both sides under one name (`bumperFSideMarkers_a`):
those need the mesh's side, which is not read here.

**Built: FH5's 1988 M5** (`make BMW_M5E28_88 --game fh5`, on FH2's own M5; `..\out\make16-fh5-m5e28.txt`): all
made, 0 problems. No lamp is left at "none" (27 were). Read back from the pack against FH2's own M5
(`scripts\pack_lamps_dials.py`, `..\out\pack_lamps_dials-m5e28.txt`): 27 MatIs set a light, 26 have FH2's own
MatI of the same model and name beside them, and 24 follow the same light (light 0 four times, 1 four, 13 four,
32 four, 37 four, 21 three, 20 once). The two that differ are a fog bulb (the pack 32, FH2's 18) and one side
marker housing (21, FH2's 26).

### The dial rule

**What FH5 has.** A dial face is `interior_misc/int_gauges` or `specificuse/gauge` (FH5's shader `int_gauges`),
and its MatI names the car's day picture (`DiffuseA_Texture`, `<car>_gauges_diff`) and night picture
(`Emissive_Texture`, `<car>_gauges_lite`). FH2's dial material reads the same two pictures under the same names
(`DiffuseATexture`, `EmissiveTexture`), and they are the same drawings: of the pictures both games' cars hold
under one file name, the ones decoded side by side differ by under 2 in 255 on average for 47 of 60, none texel
for texel (FH5's are encoded again).

**The rule** (a new file, `tools\fh5_materials.py`, and a call in `fh6_car.py`: `material_args_fh5()`, beside
the badges'). The dial MatI becomes the FH2 dial MatI the car tool already gives FH6's dials (the base car's own
`int_gauges` MatI, else the '97 RX-7's), with its two pictures set to FH5's: FH2's own file where its library
has that name, else FH5's file put into the pack block for block under `Textures\Gauges\Swatches`. It goes to
`fh6_model.py` as `<material>=file:<MatI data>`, as a badge does. A MatI that names no night picture gets FH2's
blank one; one that names no day picture of its own keeps its stand-in, and the build log says so.

**The colour space of a picture made.** FH2's own dial pictures are a mix (233 day pictures sRGB, 113 linear;
`scripts\gauge_pictures.py`), so it can't be a constant. FH5's texture header says: two words at +44 and +48 of
its TXCH value are 1 for sRGB (`fh5_srgb()`). Of 457 dial pictures both games hold under one name, the 208 with
them set are all sRGB in FH2; of the 249 without, 163 are linear in FH2 and 86 sRGB (`scripts\srgb_flag.py`).
So a picture goes in as FH5 marks it. FH2's library has no linear BC7 texture at a dial's size to take a header
from, though its cars' zips do; the two headers differ in one byte (+33: 0x12 for sRGB, 0 for linear, in all 14
kinds of texture FH2 has both ways; `scripts\header_cmp.py`), so an sRGB header with that byte cleared serves.

**Measured over every FH5 car** (`scripts\dial_rule.py`, `..\out\dial_rule3.txt`, nothing written): 694 of 735
dial MatIs on 632 cars are made. Of their pictures, 1,334 are FH5's file put into the pack and 48 are FH2's own
library file; 6 dials have no night picture. Of the 41 that keep their stand-in, 3 name a picture FH5 hasn't
got, 3 name no day picture, and at least 34 of the rest have pictures FH2's library has no header for (BC1 and
BC3 at a dial's size, and two tiny ones). Against FH2's own car,
where it has a file of the same name (366 pictures): 355 come out the same format, size and mip count, and 288
the same colour space as well.

**Built: the same M5.** The build log says "dials: 1 FH5's own (int_gauges), on BMW_M5E28_88's own dial MatI".
FH2's own M5 has that MatI on a material of the car's own whose shader is called `int_gauges` too, with the
same two parameters and the same two file names as FH5's MatI (`scripts\pair_dump.py`). Read back from the
pack: the MatI names the two pictures made, both are in the pack, and both are BC7, 1024 by 1024, 11 mips,
linear, exactly as FH2's own two files are. Decoded beside FH2's (`scripts\picture_cmp.py`): the day picture
is the same drawing (91.5 % of texels the same; FH5 redrew some). The night picture is not: FH5's glows red
(mean 11.8, 1.5, 1.5) where FH2's is grey (12.5, 11.6, 11.4), so this car's dials light red as FH5's do, not
white as FH2's. Before the rule the stand-in was a plain plastic face.

**FH6 is unchanged.** FH6's library keeps four files at FH5's lamp and dial paths (`exterior_lights/
lights_smooth_ch1`, `exterior_litglass/gls_lightbulb` and `gls_ch1_custom`, `specificuse/gauge`), so both
rules ask first whether the model is FH5's (its Modl blob's version). FH6's 918 converted with the tools before
and after (`scripts\run_fh6_16.ps1`): all 174 files are the same by SHA-256.

**What went into `tools\`** (2026-12-05, 17:15): `fh6_model.py` (67 lines added, none changed), `fh6_car.py`
(one line changed, a method added) and the new `fh5_materials.py`. The files before are beside them as
`.before-20261205-fh5lamps`. Other work changed `fh6_car.py` at 17:04, while the last build ran, so its two
pieces were put again on the newer file; that copy (`..\tools17`) plans the M5 as before and is what went in.
`fh6_model.py` and `fh5_materials.py` are byte for byte the copies the checks and the build ran.

### What is left of item 5

- **Lens patterns** (the glass over a lamp with ridges or cells): FH5's and FH2's are the same shader for 4,443
  of 4,963 pairs, with the same tiling and the gloss cubed. FH5 has one material (`exterior_glass/gls_ch1_custom`,
  3,964 MatIs on 632 cars) where FH2 has a library file for each pattern, so the pattern is in FH5's MatI: its
  normal picture, opacity picture, both tilings and the glass colour (`scripts\class_pairs.py`,
  `..\out\class_pairs.txt`). The rule is the dial's with more parameters: carry those onto FH2's patterned glass.
- **Livery paint and stickers:** `exterior_misc/carpaint_livery` is 1,991 MatIs on 341 cars, and 1,541 name a
  sheet of the car's own. FH2's own is `basematerials/carpaint_livery` on the same shader, and its MatIs set the
  same parameters: where both games' MatIs set one, the switches are the same (130 of 131, 123 of 123, 62 of 62,
  56 of 57) and the sheet is the same file for 91 of 139. To carry the same way.
- **Switch labels:** FH2's label material wants an opacity picture of its own beside the sheet, which FH5 hasn't
  got; it has to be made from the sheet's alpha.
- **A lamp's own light map and colour:** the lamp rule sets which light a housing follows, not the housing's own
  light map (`CH1LightMap_Texture`) or glow colour; the stand-in keeps another car's.
- **Turn signals in a part that holds both sides,** by the mesh's side.
- **Dial pictures in BC1 and BC3** (35 MatIs): a header made for them.

Not in game: none of this. What can be said offline is that the lights are FH2's own numbers on FH2's own lamp
MatIs, and the dial MatI is one FH2's shader already draws with these two pictures in FH2's own format.

## The finish rule

Added 2026-12-05 evening: the second half of item 3 of the list at the end. An FH5 part now gets its own colour,
gloss and metal colour on its FH2 stand-in. Checked offline only.

**What was wrong.** FH5 merged FH2's plastics, paints and metals into fewer materials and tells them apart in the
MatI ("Materials", above). The map gives an FH5 material one FH2 stand-in, a stock MatI with no settings of its own,
so every part on it had that stand-in's finish whatever its own. The worst case was in every car:
`interior_plastic/plastic` stands in as `plastic_smooth_colored`, whose own colour is a bright red (0.716, 0, 0).
The M5 '88 had 24 such parts and the 918 had 30, all red in the files of the earlier builds, where FH5's are
mostly black. Every smooth exterior plastic came out `blkplastic_lgl`'s dull black, glossy trim included.

**The rule** (`fh5_materials.finish_options()`, called from `fh6_car.py`'s plan for a Forza Horizon 5 car). The
converter already sets a colour, a metal colour and a gloss on a plain stand-in for an FH6 car (`--surface`,
`fh6_model.carry_surface()`), and only where the stand-in's shader takes them and they differ. So for an FH5 MatI
on one of 16 shaders (the plastics, paints, leathers, fabrics and metals) the rule reads:

- **its colour:** the shader's colour parameter in effect, which is the MatI's own, else its library file's, else
  the shader's default (`DiffuseColorAColorParam`, `ColorColorParam` or `ColorGroupColorParam`, by shader);
- **a metal's colour:** `F0aVector4` (`F0Vector4` on `ext_simplemetal`), the same way;
- **its gloss:** only one the MatI sets itself, put in FH2's terms (below).

It leaves alone: lamps, glass, badges, dials and car paint (other shaders, with rules of their own); stitching;
`fabric_colorlookup`'s colour (it isn't FH2's colour: carpets got worse); a metal's gloss on a stand-in that isn't
a metal, or the other way; a colour that only FH5's library file gives where the stand-in is FH2's material of the
same name; and any part another rule of the plan gave a stand-in.

**What FH5's numbers are in FH2's terms** was measured on the cars both games have (237 cars, 75,250 MatIs that pair
by model file and MatI name; `scripts\finish_pairs.py`, `finish_params.py`, `finish_gloss2.py`):

- **Colour** is FH2's `DiffuseColorA` as it stands: within 0.02 for 96 % of `ch2diffnormglossalphaemissive`'s
  pairs, 95 % and 99 % of the interior shaders' `ColorColorParam`, 91 % of `ColorGroupColorParam`. FH5's black is
  0.0015 where FH2's is 0.007; the converter makes it FH2's.
- **Gloss** is FH2's cube root where a value was carried over by machine (0.4677 is FH2's 0.102, 0.5748 its
  0.190, 0.7663 its 0.450, each on hundreds of parts). But nine values FH5 uses most are levels set anew by hand,
  each a round number cubed, and FH2's own parts have another level there:

  | FH5 | cubed | FH2's own |
  |---|---|---|
  | 0.35 | 0.043 | 0.0 |
  | 0.5848 | 0.200 | 0.146 |
  | 0.6839 | 0.320 | 0.234 |
  | 0.7937 | 0.500 | 0.409 |
  | 0.85 | 0.614 | 0.55 |
  | 0.8879 | 0.700 | 0.558 |
  | 0.948 | 0.852 | 0.75 |
  | 0.983 | 0.950 | 0.98 |
  | 0.9875 | 0.963 | 0.90 |

  Cubing alone puts 47.6 % of the 11,602 glosses FH5's MatIs set within 0.05 of FH2's own part; with the table
  87.3 %. The table was also learnt on half the cars and tried on the other half, both ways: the same nine levels
  each time, 87.4 % and 87.6 % (`scripts\finish_gloss3.py`). A gloss that only FH5's library file gives is not
  carried: where the stand-in is that material it has FH2's already, and carrying it made seat belts, leathers and
  satin metals worse (their FH2 files blend two glosses by a map).

**Over the shared cars, with the rule as the tools give it** (`scripts\finish_check.py`: 18,716 models, 79,684
MatIs, 24,490 given a finish; what `--surface` does to a stand-in is worked out as `carry_surface()` does it):

| Parts within 0.05 of FH2's own part | Compared | Before | With the rule | Mean distance |
|---|---|---|---|---|
| Colour, parts given a finish | 15,691 | 56 % | 93 % | 0.294 to 0.017 |
| Gloss, parts given a finish | 22,916 | 59 % | 79 % | 0.117 to 0.051 |
| Metal colour, parts given a finish | 5,664 | 69 % | 81 % | 0.067 to 0.041 |
| Colour, every paired part | 20,789 | 65 % | 93 % | 0.229 to 0.020 |
| Gloss, every paired part | 58,814 | 74 % | 81 % | 0.079 to 0.054 |
| Metal colour, every paired part | 17,081 | 80 % | 84 % | 0.044 to 0.035 |

By material, the largest gains (`scripts\finish_score.py`, the same measure worked out from the dump):
`interior_plastic/plastic`'s colour 9 % to 94 % (3,872 parts); `interior_misc/paint`'s 6 % to 84 % and
`exterior_metal/painted_metal_smooth`'s 26 % to 86 % (their stand-in, `metalpainted_001`, is red too: 0.578, 0,
0); `exterior_plastic/plastic_smooth`'s gloss 38 % to 89 % (its five gloss levels were all one);
`exterior_metal/metal_smooth`'s metal colour 48 % to 90 %. FH2's own car is the measure here because it is the
same part drawn by FH2's own artists; where FH5's artists changed a part since, the rule follows FH5.

**MatIs that differ can share a CRC-32.** `--surface` was keyed by the CRC-32 of the source MatI's data. In FH5's
files (and FH6's) two MatIs of one material that differ only in a value often have the same CRC-32: the 918's
green and grey `plastic_smooth_colored` in one model, both `a7cdac4c`. Inside single models that is 1,136 of 14,903
MatIs over 32 FH5 cars and 602 of 12,120 over 24 FH6 cars (`scripts\crc_clash.py`, `crc_clash2.py`). With the
CRC-32 as the key the grey part got the green one's colour, and over every paired part the rule scored 86 % for
colour where the same rule with the new key scored 92 %. So
`fh6_model.py` has a second key, `mati_key()` (the start of the data's SHA-1), which `convert()` looks up first
and the finish rule gives. FH6's own `--surface` and `--lens` options are still made by CRC-32 in `fh6_car.py`;
that is other work's code and is left as it is (see "What is left", below).

**Two cars built** with the rule (`..\out\make20c-fh5-m5e28.txt`, `make20c-fh5-918.txt`; both "all made", 0
problems in the pack check), and each MatI of the built models read back beside FH2's own car and the build
before (`scripts\finish_built.py`):

| | M5 '88 (155 `--surface` options) | 918 (117) |
|---|---|---|
| Set in the build | 54 colours, 42 glosses, 5 metal colours | 46, 23, 9 |
| Red `plastic_smooth_colored` parts put right | 24 | 30 |
| Colour within 0.05 of FH2's own | 57 % to 80 % of 128 | 65 % to 99 % of 71 |
| Gloss | 70 % to 79 % of 335 | 79 % to 81 % of 244 |
| Metal colour | 85 % to 93 % of 68 | 93 % to 86 % of 73 |

The 918's metal colour moves away from FH2's on seven parts (the brake discs' hats and the wing): FH5 has them on
`exterior_metal/metal_smooth`, whose own colour is a bright 0.913 where FH2's `aluminum_satin` is 0.55. That is
FH5's value, carried as the rule says. The 918's build before is the one of 2026-12-04, made before the lamp and
dial rules, so a few of its differences are theirs.

**FH6 cars are made as before:** the call is only for `--game fh5`, an FH6 option's key is never a `mati_key()`,
and three FH6 cars plan byte for byte the same with the tools before and after (`scripts\plan_cmp.py`).

**What is left.**

- **`interior_plastic/plastic`'s gloss:** FH5's MatI gives none (13 of 3,898 do), and FH2's own parts are low,
  medium and high gloss there. They all get the stand-in's medium gloss (0.409): half are within 0.05.
- **Metals on the one-UV shaders** (`m_ch1normglossalphaemissive`): the converter sets a metal's colour only on
  the two-UV metal shader, so these keep the stand-in's (69 % within 0.05, as before).
- **Stitching, carpets and fabrics' colours,** which FH5 keeps in other parameters.
- **The stand-in itself** is still the map's one material: its grain and pattern pictures are that material's,
  whatever FH2's own part has.
- **FH6's own options by CRC-32** (`fh6_car.surface_options()`, `lens_options()`): the same clash can give an FH6
  part another part's colour, gloss or lens pattern. Not looked into for FH6 beyond the count above.
- **In game once** (below): the plastics, trim and painted metal read right on the M5 '88; nothing red.

## The first run in game, and what it found

On 2026-12-05 at 20:32 FH5's M5 '88, built on FH2's own (`make BMW_M5E28_88 --game fh5 --base BMW_M5E28_88`, pack
`bmw-m5-88-fh5`), ran in a test install: the first FH5 car in the game. The drop, the logs and the four
screenshots are in test drop `CarPack-bmw-m5-88-fh5-0.1-first-fh5-car`.

It loaded as car 3036 with no crash, drove, took its paint, and played its own engine sound. The body, glass,
wheels, badges, dials, headlamps and the cabin's plastics and leather looked right. Three things did not, and all
three are one fault: **an FH5 MatI names a picture or a pattern of the car's own, and the FH2 stand-in was used
without it.** Each is fixed in the tools since (below) and checked against the files; none of the fixes has been in
game yet.

| Seen in game | Why | The fix |
|---|---|---|
| Tail lamps clear, with rings, not red and amber | FH5's patterned lamp lenses are one material, `exterior_litglass/gls_ml_ch1_custom` (shader `glm_ch1_illuminatingglass`), and the MatI gives the glass its colour, its pattern's two pictures and how often it repeats. The map's one stand-in for it is `gls_sealedbeam_014`, a clear headlamp lens with rings, taken as it is. | `fh5_materials.lens_options()`: the MatI's colour, pattern and tiling as `--lens`, the option `fh6_model.carry_lens()` already sets an FH6 lens's by. |
| The cabin seen from outside (free roam) in a grey mottled picture, and blobby | That is the low-detail interior (`InteriorLOD/Interior_a`, and the seats' and shelf's far LODs), drawn with one baked picture of the cabin. FH5's MatI is on `specificuse/interior_lod1`; the importer knew the LOD's MatI by FH6's folder name (`interiorlod`), so FH5's was left a plain stand-in that names no picture, and the game drew its placeholder. The shapes are right: they are meant to be seen with the baked picture on them. | `fh6_car.lod_material()`: FH5's material counts too, so the MatI is the base car's own LOD MatI and FH5's baked picture is made the base car's, as FH6's is. |
| Cockpit: a sheet of icons spread over the gear lever, heater panel and stalks | FH5's symbols are `interior_misc/int_symbols_emissive` (shader `int_symbols`); the MatI names the car's own sheet and the meshes pick each symbol out of it. FH2 has the shader, but no library material on it: each FH2 car brings its own in its zip, so the map had no row and the part fell back to `int_strdsymbols_002`, FH2's standard sheet, whose symbols are elsewhere. | `fh5_materials.convert_symbols()`: the base car's own symbols MatI, reading FH5's sheet, with what FH5's MatI sets itself. |

**The lens rule.** For each MatI on FH5's patterned lamp glass: its colour (`GlassColorColorParam`), its pattern
(`CH1NormalMap_Texture`, `Alpha_Texture`) and its tiling (`CH1NormalMap_Tiling`), each the MatI's own, else its
library file's, else its shader's. FH5's pattern pictures are FH2's renamed and keep the file's GUID
(`geometricpatterns/rectangles_007_nrml_fb0ee04b-...` is FH2's `tiling/lgt_pattern_007_nrml_fb0ee04b-...`), so FH2's
library picture with the same GUID is used; where FH2 has none, the pattern stays the stand-in's and only the
colour is given. `carry_lens()` turns a red or amber into FH2's own red or amber glass colour. The option is keyed
by `fh6_model.mati_key()` (the CRC-32 clash, above), and `fh6_model.convert()` now looks a `--lens` up by that
first, then by the CRC-32 as before. On the M5 all ten tail lamp lens MatIs get an FH2 pattern and their colour:
six red, two white (reversing), two amber. This first form of the rule left the lens on a glass that never lights,
with only the bulbs behind it lit; the lit lens rule (the next section) has since put these ten on FH2's own lit
lens material, and this rule now serves the patterned glasses that don't light.

**The low-detail interior.** With the fix the build log has `LOD maps: BMW_M5E28_88's interior_lod1 reads DIFF,
GLOS, LITE` and the three `LOD map ... as ...` lines, and three MatIs (the LOD model's, and one each in the dash
pad's and the seats' models) are the base car's own. The picture made is FH2's own M5's to within 0.12 of 255 (correlation
0.9995): the two games ship the same baked picture for this car. FH5's night picture (`_interlod_lite`) is nearly
black where FH2's has the dash lights, so the far cabin may not glow at night.

**The symbols.** 17 MatIs in 10 of the M5's models. The FH2 MatI is the base car's own on its own `int_symbols` material (the
one that sets least itself), the sheet set to FH5's and FH5's own switches carried (whether it glows,
`UseMapColorSwichBool`, `IlluminationColorColorParam`; the types are read from the car's own shader file, since
FH2's shader library has no `int_symbols`). The M5's sheet is BC1, 1024 by 512 with 11 mips, a kind FH2's library
has no texture of to carry it block for block, so it is decoded and drawn again into the base car's own sheet's
format and size (against FH2's own M5 sheet: correlation 0.9935). A base car with no symbols material of its own
keeps the stand-in, and the log says so: a donor car's material file put into the pack would cover that, and is
not done.

The FH6 route is unchanged: three FH6 cars (`FOR_MustangGTD_25`, `LAM_Huracan_15`, `POR_918Spyder_14`) plan byte
for byte the same before and after.

**Also seen in the files:** `exterior_donotuse/int_strdsymbols_007` (a door jamb sticker) has a wrong row in the
map: its stand-in is `basematerials/interior_lod1`, which names no picture. Since 2026-12-06 the embossed rule
makes it instead ("The trim gaps", below); the map's row is still wrong and no longer used for it.

## After the first run: every FH5 part that sets its own pictures

The three faults were one kind, so the question after them was how many more of that kind there are. Offline work
only, 2026-12-05 evening; nothing here has been in game.

**The survey.** `mati_index.py` reads every MatI of the 237 cars both games have and writes what each sets itself
(`out\fh5-mati-index.jsonl`; the same for FH2's own cars, `out\fh2-mati-index.jsonl`). `own_pictures.py` lists the
FH5 materials whose MatIs name pictures: 212 materials on three cars or more. Most are FH5's "custom" materials,
which stand where FH2 has a template material that each car fills in. The map can't use a template (a stock MatI of
one carries another car's pictures, so the map's `usable` column is 0 for them) and gives a plain material that fits
unset. The part then loses its pattern, its relief or its lettering. `pair_mats.py` shows FH2's own car on the
template nearly every time:

| FH5 material | Cars | FH2's own car has it on | The map's stand-in |
|---|---|---|---|
| `exterior_litglass/gls_ml_ch1_custom` | 113 | `gls_customlitnormopach1_002` (205 of 316 pairs) | `gls_sealedbeam_014`, never lit |
| `exterior_litglass/gls_ch1_custom` | 108 | `gls_customlitnormopach1_001` (124 of 235) | `gls_sealedbeam_014`, never lit |
| `exterior_litglass/gls_ch1_flat` | 96 | `gls_customlitch1_001` (121 of 152) | `gls_clear`, never lit |
| `exterior_glass/gls_ch1_custom` | 143 | `gls_ch1custom_001` | `gls_patternch1_008` |
| `exterior_glass/gls_ml_ch1_circular_001` | 84 | `gls_sealedbeam_014` and others | `gls_sealedbeam_014` |
| `interior_plastic/plastic_embossed_alpha` | 189 | `interiorengine/plastic_embossed_alpha` (585 of 803) | `int_strdsymbolsembossed_001` |
| `interior_metal/metal_embossed_alpha` | 175 | `interiorengine/chrome_alpha` (319 of 529) | `chrome_embossed` |
| `interior_misc/paint_embossed_alpha` | 155 | `interiorengine/metalpainted_alpha` (344 of 397) | `int_strdsymbolsembossed_001` |
| `interior_leather/leather_embossed_alpha` | 142 | `interiorengine/leather_embossedch1_001` (297 of 335) | `int_strdsymbolsembossed_001` |
| `interior_plastic/plastic_embossed` | 115 | `interiorengine/plastic_embossed` (262 of 309) | `speaker_plastic_005` |
| `exterior_metal/metal_ch1_custom` | 191 | `basematerials/chrome_alpha` (251 of 476) | `aluminum_embossed` |
| `exterior_metal/painted_metal_ch1` | 120 | `basematerials/metalpainted_alpha` (289 of 310) | `weldseampaintedalpha` |
| `exterior_plastic/plastic_ch1_custom` | 110 | `basematerials/plastic_embossed_alpha` (105 of 187) | `blkplastic_ridges_003` |
| `interior_misc/int_doortags` | 104 | the car's own `int_doortags` | `blkleather_bump_lgl` |

A pair is an FH5 MatI and FH2's MatI of the same car, model file and MatI name. All fourteen rows are done (below):
the five glasses first, then the eight embossed and cut-out materials and the door tags.

**FH5's parameters are FH2's.** `param_match.py` finds, for each parameter an FH5 MatI sets, the FH2 parameter whose
value agrees most often over those pairs (pictures by the GUID in the file name). The numbers kept their names and
hashes; the pictures and tilings were renamed, and each has one clear FH2 parameter:

| FH5 | FH2 | Agrees |
|---|---|---|
| `CH1NormalMap_Texture` / `Normal_Texture` | `c8c811ce` / `8c658791` | 89 to 98% |
| `Alpha_Texture` | `57d9d49e` | 84 to 98% |
| `LightMap_Texture` | `35c82561` | 75 to 85% |
| `LocalAO_Texture` | `7fda2f1b` | 100% |
| `CH1NormalMap_Tiling` (the two glass shaders) | `dab40cea` | 93 to 96% |
| `Normal_Tiling` | `730f2086` | 88 to 100% |
| `Alpha_Tiling` | `7495f9ac` | 85 to 100% |
| `LightMap_Tiling` | `b879d9f0` | 93 to 95% |
| `eebab966` | `bb022974` | 94 to 100% |

So an FH5 MatI on a custom material can be written out as an FH2 MatI on the template, parameter for parameter.

**A picture's GUID is not always one picture.** FH2's library has 11,221 pictures under 9,492 GUIDs: 9,207 GUIDs
name one picture, 285 name several (the default `_lite` and a car's own brake light map share one). So a picture is
looked up by its file name first, then by its GUID only where FH2 has just one of that GUID, or one of the right
kind (`_nrml_`, `_opac_`); `guid_shared.py` has the counts.

**The lens rule, for every patterned glass.** `fh5_materials.lens_options()` now reads four shaders by their own
parameter names (`LENS5`): the lit lens `glm_ch1_illuminatingglass`, the plain `glm_ch1bumpglass` (`gls_ch1_custom`,
`gls_ml_ch1_circular_001`, and the named patterns `gls_ml_ch1_ridges_002`, `_squares_002`, `_honeycomb_00N`, whose
file gives the pattern and whose MatI the colour), `gls_ch1glossopacityemissive` where the MatI names a pattern, and
the second UV set's `glm_ch2bumpch1mask` (`uTile`, `vTile` and a turn). A bulb or a flat lens (the game's default
pictures) gets no option, a library file's tiling of 0 one way is not set, and a colour is given only where the
MatI or its file names one (the shader's default white would replace the stand-in's own). `lens_ref.py` sets the result beside
FH2's own cars: of 2,756 such MatIs on the 237 cars, 2,527 get a pattern, and it is a pattern FH2's own car has on
a patterned glass for 1,931 of them (1,777 with the same tiling too); the stand-in as it is managed 1,249 and
1,170. The custom glasses gain most (`exterior_glass/gls_ch1_custom`: 299 of 380 against 72 of 455;
`gls_ml_ch1_circular_001`: 311 of 332 against 69 of 350) and the named patterns stay as they were (ridges 383 and
383).

**The lit lens rule.** FH5's three lit glasses are FH2's own lit lens materials on the same shaders, so
`fh5_materials.convert_lens()` makes the FH2 MatI and `model_options()` gives it as it does a dial's
(`--material @<name>=file:`). It copies a stock MatI of FH2's material (`fh6_model.lit_donor()`, the base car's
first), then:

- every picture, tiling and number FH5's MatI sets itself, FH2's own picture where it has one, else FH5's made into
  the pack (`Textures/Lenses/Swatches`), block for block;
- the glass's colour and the light's colour FH2's own red or amber for a red or amber one (0.578, 0.002, 0.002 and
  FH2's lit lenses' 0.578, 0.002, 0 and 0.624, 0.178, 0), FH5's own for any other. FH5's reds are 0.871;
- the light it follows, as FH2's code (`fh6_model.light_code5()`), with one case of its own: FH5's 70 on a red glass
  follows FH2's 26 and not a turn signal. FH5's 70 is a turn signal in FH2's own car on 860 of 1,184 pairs, but on
  a red glass only 2 of 20, where FH2 has 26 on 7 (the M5's red reflector) and the running lights on 5;
- everything else the copied MatI set put back to its material's own, since it was another car's.

Not carried: the damage map, the gloss, FH5's second light and its multiply mask (FH2's shaders have neither).
`lit_all.py` runs it over the 237 cars, each on FH2's own car: 1,251 lit lens MatIs, all made, 11 with a picture
that could not be found or made (its material's own is used). The pattern is FH2's own picture for 849 and FH5's
made into the pack for 85; the light map FH2's own for 946 and made for 256. Beside FH2's own MatI (851 pairs):
FH2's is on the material the rule chose for 553, and of the 527 of those that set a light, the rule's light is
FH2's for 395. The commonest differences are FH5's 71 as 17 where FH2 has 13 (17 MatIs), and FH5's 70 on a part
whose side can't be told, set to the running lights where FH2 has a turn signal (18).

On the M5's tail lamps the five lenses come out as FH2's own car has them: brake (light 0, red), reversing (1,
clear, warm white glow), tail (32, red), indicator (21 on the left, 20 on the right, amber) and the red reflector
(26). Their patterns and tilings are FH5's (11 by 5, 18 by 8, 22 by 11, 33 by 7), which fit FH5's UVs; FH2's own
M5 has 35 by 25 on its own UVs. Their brightness is FH5's own (0.16 and 0.035, 2 on the reflector) where FH2's own
M5 has 2: that is the number to look at in game, since the two cars are on different lit glass (FH5's M5 on the
`_002` shader, FH2's on `_001`).

**Built: the same M5**, at 22:06 with the tools as they were then (`..\out\make29-fh5-m5e28.txt`; `fh6_car.py` has
had a 12-line change from other work since, with the lens line still in it): all made, 0
problems. 17 lit lens MatIs in five models: 10 in the two tail lamps, 4 in the headlamp glass (FH5's 13 as FH2's 13,
17 as 37; their three pictures made into the pack) and 3 in the front side markers (FH5's 70 as 21, 20 and, for
the one whose side can't be told, 32). Three more glasses that don't light keep their colour, two of them their
pattern. The pack is in test drop `CarPack-bmw-m5-88-fh5-0.1-fixes-2` (417 files, 231,998,127 bytes),
with the checks the install command would make already run on it; the `fixes-1` drop beside it has the unlit
lenses and was never installed. Neither has been in the game.

**The embossed and cut-out rule.** The eight rows from `plastic_embossed_alpha` to `plastic_ch1_custom` above are
relief symbols on switches, embossed leather, chrome and painted lettering, and meshes and grilles cut out by an
opacity picture. `fh5_materials.convert_embossed()` makes each as FH2's own template material (`EMB5`) and
`model_options()` gives it as it does a dial's. Four of FH5's eight are on a shader FH2 hasn't got
(`int_ch1_normdiffuseopacity`), so the parameters go over by the table that the pairs give, not by the shader's
name. It copies a stock MatI of FH2's material that sets nothing itself (`fh6_model.find_donors()`: each of the
eight has one in 1 to 13 cars), then sets:

- the relief and cut-out pictures FH5's MatI names (`Normal_Texture` as `8c658791`, `Alpha_Texture` as `57d9d49e`,
  and `LocalAO_Texture` as `7fda2f1b` on the one FH5 material that has it), FH2's own picture where its library
  has one of that file name or GUID, else FH5's made into the pack block for block (`Textures/Embossed/Swatches`);
- the tilings, the relief's height (`eebab966` as `bb022974`), the three switches under their own names, the
  colour (`DiffuseColorGroupColorParam`, a black below FH2's 0.007 made FH2's), the gloss as the finish rule
  counts it, a metal's colour and the reflection's tint, each only where FH5's MatI sets it itself;
- the shading picture FH5's embossed shader hasn't got, where FH2's library has it. Beside a relief picture of its
  own FH2 keeps the shading under the same name (`screw_036_nrml_...` and `screw_036_lcao_...`): of FH2's own 1,479
  MatIs on these materials whose relief picture has one such sibling, 1,061 name it (`ao_sibling.py`);
- a switch off where it would show the template's placeholder. FH2's templates name `defaultch` pictures (green
  "CH" letters) for every picture a car is to give, so the relief, the cut-out or the shading is on only where the
  made MatI has a picture for it.

What FH5's MatI leaves unset is left to FH2's material, not taken from FH5's library file. `emb_policy.py` measured
both readings against FH2's own cars: the two games' files differ (a relief height of 1 against 2, the cut-out
switch off against on, the shading switch off against on), and FH2's own car has its own material's value (the
height on `plastic_embossed`: 256 of 262 that way, 145 the other; the cut-out switch on interior chrome: 318 of
319 against 283). A MatI that names no picture of its own comes out the template with its three switches off,
which is a plain material of FH5's colour and gloss.

`emb_all.py` runs it over the 237 cars, each on FH2's own car: 5,026 such MatIs, all made (103 of them plain), and
none that would show a placeholder. The relief picture is FH2's own for 3,551 and FH5's made into the pack for
1,134; the cut-out FH2's own for 3,167 and made for 1,114; the shading FH2's own by the relief's name for 1,900,
FH2's own by FH5's naming it for 283 and made for 125. 78 pictures could not be made (FH2 has no stock texture of
their format and size: 60 relief, 11 cut-out, 7 shading; that relief or cut-out is then off), and for 202 MatIs
FH5 has the shading on with no picture FH2 can use, so it is off. Beside FH2's own MatI where that is on the
material the rule chose (2,486 pairs), by material:

| | The rule's value is FH2's own | A stock MatI unset |
|---|---|---|
| Relief picture | 91 to 97% | 1 to 16% |
| Cut-out picture | 91 to 97% | 0 to 8% |
| Shading picture | 48 to 90% | 20 to 40% |
| Tilings | 98 to 100% (the shading's 77 to 100%) | 64 to 100% |
| Relief height | 95 to 100% | 51 to 83% |
| Relief and cut-out switches | 87 to 100% | 83 to 100% |
| Shading switch | 55 to 95% | 57 to 81% |
| Gloss (within 0.05) | 96 to 100% | 34 to 81% |
| Colour (within 0.05) | 66 to 87% | 0 to 4% |

The colour is the lowest because FH5's colours were set anew, most often brighter (1.4 times FH2's is the commonest
difference); it is FH5's own look, and is carried as it is. The shading is the weakest picture: a relief picture
of the car's own has no sibling in FH2's library, and FH2's own car has a shading picture of its own there (leather
48%, `plastic_embossed` 52%). One model of the 237 cars' was not read in that run (a MemoryError while unpacking
it, most likely the PC's memory, with other runs going); it was not run again. The pictures made come to 1,367
files and 780 MB over the 237 cars, 3.3 MB a car.

**Door tags.** FH5's `interior_misc/int_doortags` (door jamb stickers, and stickers under the bonnet and on glass)
is on the symbols' shader with the car's own sheet. 276 of FH2's 354 cars bring a material `int_doortags` of their
own on that shader, as 325 bring `int_symbols_emissive` (`tag_facts.py`). So `convert_symbols()` takes a kind:
`symbols_template()` now picks the base car's own MatI on the material of that kind first (it took whichever of
the two set least before, so a symbol could have landed on the door tag material), and for a door tag on a car
with only a symbols material it sets what that material's file has otherwise (the glow off). Over the 237 cars:
267 door tag MatIs, 229 made (228 sheets made into the pack, 1 FH2's own), 38 kept on their stand-in: 34 whose base
car has no material on that shader, 4 that name no sheet.

**Built: the same M5** at 23:26 with those rules (`..\out\make30b-fh5-m5e28.txt`): all made, 0 problems, nothing
kept on a stand-in. 38 embossed MatIs in 21 models, on five of FH2's materials, one of them plain; the M5 has no
door tags. Read back from the pack beside FH2's own M5: the grille's `metalPainted_alpha` reads the same three
library pictures (`screw_036`'s relief, cut-out and shading) with the same height, 5.174, and the door speaker
cover's `leather_embossedch1_001` reads FH5's two pictures made into the pack, whose GUIDs are those of FH2's own
car's `speaker` pictures, with the same height and tilings; its shading is off where FH2's has a blank one. Three
FH6 cars plan byte for byte as before (`..\out\plancmp30-*.json`). The pack is in
test drop `CarPack-bmw-m5-88-fh5-0.1-fixes-3` (417 files, 232,080,560 bytes). Not in the game.

**The trim gaps** (2026-12-06, offline; in `tools\fh5_materials.py` since 01:03). Five things were left after
the rules above. Four are now in the rules and one turned out not to be a fault.

*Shading from FH5's own files.* The guess made first was wrong: FH5 does not keep an embossed part's shading in
its relief picture. `ao_where.py` read `screw_036_nrml` in both games: BC5, two channels, the same size, nothing
else in it. FH5's embossed MatIs name no shading picture, but its files still have them under the relief's name
(`<stem>_lcao_...` beside `<stem>_nrml_...`: 1,249 such stems in FH5's library against FH2's 735). So where FH2's
library has no sibling for the relief, `fh5_shading_sibling()` looks for the one in the FH5 car's own zip, then the
one in FH5's library, and the rule uses FH2's picture of that name or GUID, else makes FH5's into the pack. Beside
FH2's own cars (`ao_sibling5.py`): where FH5's library has such a sibling, FH2's own MatI names that very picture
on 338 of 553, none or a stand-in on 126 and another on 87. Over the 237 cars it gives 313 more MatIs their
shading (100 FH2's own picture, 213 made). It is fewer than the count of FH5's siblings suggests, because most
reliefs that have one are FH2's own pictures and had FH2's sibling already. Of the index's 4,140 embossed MatIs
that name a relief, 1,793 have no one sibling in either game's files (`ao_why.py`) and stay without shading; FH2's
own car names none or a stand-in for 541 of 969 such, and a picture of another name for 420.

*Pictures FH2 has no texture kind for.* `fh2_drawn()` decodes the picture and encodes it into a stock FH2 texture
of its family (a relief as BC5, a cut-out or shading as BC4) at its size, else up to four times it or down to a
quarter, with FH5's texture GUID. They were 18 distinct pictures (52 uses): 12 of FH5's 32x32 library pictures with
all six mips, where FH2's small textures stop at the 4x4 one (they come out 64x64), two RGBA8 reliefs, a 256x128
cut-out with 8 mips where FH2's have 9, and three cars' symbols sheets (BC1) used as a cut-out, which goes over
as its red channel. Read back from the FH2 file and set beside FH5's (`emb_draw.py`), they differ by 0 to 2.6 of
255 on average and by 18 at the most.

*A base car with no symbols material.* 35 of the 237 cars have no material on the `int_symbols` shader in FH2
(old cars mostly: the Alfa 33 Stradale, the 250 GTO, the Miura), so the symbols and door tags of an FH5 car made
on one kept their stand-in. `convert_symbols()` now makes them on FH2's library `interiorengine/
int_symbolscustom_001`, the material each of FH2's own cars fills in (609 MatIs of FH2's cars are on it; of the 32
where FH5's car has a symbols or door tag MatI of the same model and name, 11 name FH5's very sheet). Three
things were checked first:

- its shader reads the same texture coordinates as the cars' own symbols shader. The compiled vertex shaders'
  inputs (`shader_inputs.py`): `int_symbols` reads TEXCOORD0 and TEXCOORD2, `int_ch1diffnormglossalpha` TEXCOORD0,
  2 and 3; neither reads TEXCOORD1, so "CH1" is the first set in both;
- it takes the sheet under the same parameter (`DiffuseATexture`, switched on by `CH1DiffColTextureSwitchBool`);
- it reads the cut-out from a picture of its own (`AlphaTexture`, `CH1OpacityMaskSwitchBool`), where FH5's sheet
  has it in its alpha. `sheet_stats.py`: of the 45 sheets of those cars, the alpha is graded on 40, two levels on
  1 and all 255 on 4. So the sheet's alpha is drawn as a BC4 opacity picture beside the sheet (`fh2_drawn()`), and
  the cut-out is switched off for a sheet that is opaque all over.

These symbols do not light at night, as FH2's own cars' symbols on that material don't. Over the 237 cars: 1,711
symbols MatIs, 1,688 made (1,498 on the base car's own material, 190 on the library one), 23 kept that name no
sheet; 267 door tags, 262 made (224 and 38), 5 kept (4 name no sheet; one car's sheet is a BC1 of 1024x1024 with
11 mips, which FH2 has no texture kind for and which has no base sheet to be drawn into).

*The two old symbols materials.* `exterior_donotuse/int_strdsymbols_007` and `exterior_donotuse/
int_symbolscustom_001` are FH2's own materials under their old names, on FH2's own shader
(`ch1diffnormglossalphaemissive`); a few FH5 cars still use them (6 and 8 MatIs over the 237 cars' models: the
M5 '88's door jamb sticker is one). The map's rows for them are wrong: the voted row is not usable as a stock
MatI, and the fallback row is `interior_lod1`. They are now two more rows of the embossed rule (`EMB5`), to
`basematerials/int_strdsymbols_007` and `basematerials/int_symbolscustom_001`, which is where FH2's own car has
them on 4 of 5 and 6 of 7 pairs, and for these two the rule carries the colour picture too (`DiffuseA_Texture`
as FH2's `DiffuseATexture`, with its switch). All 14 are made; beside FH2's own MatI on the same material (10
pairs) every parameter is FH2's own on all the pairs or all but one (a cut-out picture on each material, one
shading picture, one cut-out switch). The M5's sticker comes
out as FH2's own M5 has it: the same material and the same two pictures by GUID.

*The far cabin at night is not a fault.* `lod_lite2.py` read the night picture each game's interior LOD MatI
names, on the cars both games have: of 201 read, 195 are one picture by GUID in both games, FH2's is 1.2 times as
bright as FH5's at the median (quartiles 1.0 to 1.4), and both are nearly black with a few lit pixels on most cars
(mean under 1 of 255 on 121 of FH2's and 148 of FH5's; the brightest pixel is 255 in both). The M5 '88 is an
exception: FH5's models read four `interlod_LITE` pictures at a mean of 0.23, and its zip still has the
`interlod_Illumination` one FH2's own M5 reads, at 3.23. Only 2 of FH5's 933 cars have both kinds (`lod_illum.py`),
so there is no rule to make of it.

`emb_all.py` again over the 237 cars with these in (`..\out\emb_all-33.txt`; no model failed this time): 5,044
embossed MatIs, all made, 81 of them plain (103 before), none that would show a placeholder. The relief is FH2's
own for 3,557 and made for 1,195; the cut-out FH2's own for 3,178 and made for 1,131; the shading FH2's own by the
relief's name for 1,903, FH2's own by FH5's naming it for 283, made for 130, and by the relief's name in FH5 for
313. Two shading pictures still can't be made (78 pictures before), and 160 MatIs have the shading switched off for
want of a picture (202 before). Beside FH2's own MatI, by material, the shading picture is FH2's own on 51 to 88%
(48 to 90% before; leather 51%, `plastic_embossed` 54%) and its switch on 62 to 97% (55 to 95%); the other rows of
the table above are much as they were (relief 90 to 99%, cut-out 91 to 100%, height 96 to 100%, gloss 96 to 100%,
colour 66 to 87%). The pictures made come to 1,719 files and 931 MB over the
237 cars, 3.9 MB a car; that count now has the symbols' sheets in it, which the 1,367 above had not. Three FH6
cars plan byte for byte as before (`..\out\plancmp32-base.json`, `plancmp33-new.json`).

**Built: the same M5** at 00:34 on 2026-12-06 (`..\out\make33-fh5-m5e28.txt`): all made, 0 problems. 40 embossed
MatIs in 21 models (the two stickers are the new ones), embossed parts in three models with FH5's shading by the
relief's name (one picture made, `circles_001_lcao`), symbols and lenses as before. The pack is in
test drop `CarPack-bmw-m5-88-fh5-0.1-fixes-4` (417 files, 232,128,398 bytes), which takes the place of
`fixes-3`. It was built with `fh6_car.py` as it was at about 00:10; other work changed that file again before
01:00. At 01:30 it was installed into a test install (the installed copy is the drop's file for
file; the first pack is in `work\replaced\20261206-013008-bmw-m5-88-fh5`).

**Run in the game**, 2026-12-06, 01:52 to about 01:55, in a test install. The log has the pack's line (`car
packs: bmw-m5-88-fh5: M5 0.1, adds BMW_M5E26_88`), the car kept Id 3036, and there was no crash
(test drop `CarPack-bmw-m5-88-fh5-0.1-fixes-4\logs`). The tester's report: "Looks good, I don't think I'd be able to
tell if this wasn't part of the game". So the three faults of the first run (tail lamps, far cabin, the sheet of
icons) are gone and nothing new was seen. The report is of the car as a whole: it does not say separately how
bright the lit lenses are next to FH2's own M5, or how the far cabin looks at night, and the run was short (about
a minute in free roam), so those two stay open as numbers, with nothing looking wrong.

**Still to do, in order of how much they show.**

1. More cars. One car, the M5 '88, has been seen in the game with these rules and looks right; it is made on its
   own FH2 car and has a symbols material, so the library symbols material, the redrawn pictures and an FH5-only
   car have not been seen there at all.
2. Embossed parts whose relief has no shading picture in either game's files (1,793 of 4,140 in the index). FH2's
   own car has a picture of another name for about four in ten of those; nothing in FH5's files says which.
3. Symbols on the library material don't light at night. A base car with no symbols material could be given
   another FH2 car's `int_symbols` shader and material in the pack (a pack can bring shaders), which would light.
4. The one door tag sheet FH2 has no texture kind for on a base with no symbols material (a BC1 of 1024x1024).
5. FH5's symbols MatIs set a parameter the rule doesn't carry (`2527cc2e`, on 145 of 1,688); what it is has not
   been looked up.
6. The map's two wrong rows themselves (`exterior_donotuse/int_strdsymbols_007` and `int_symbolscustom_001` to
   `interior_lod1`), which the rule now steps over.
7. What is left of the thirty-car build's findings after its fixes and the pass over every material (the next
   section): a car's own materials whose look is a picture (a livery's decal, a dial) or whose file has no shader
   the reader knows, and a prop truck's steering wheel. (The two-metal badges and the coloured lamp housings are
   done: "A pass over every material".)
8. What the second thirty found is fixed ("The second fixes"). Still open from it: `fm_db.ensure()`, which makes
   Forza Motorsport's database copy, has the fault `fh5_db.ensure()` had (two imports started together in a new
   work folder).
9. Materials the pass over every material counted and left, most MatIs first (all 933 cars):
   - Livery paint (`exterior_misc/carpaint_livery`, 2,084, and the cabin's 193) is made since "Livery paint".
     Left of it: livery paint in a car's own folder, and `carcolors/…_baselivery`.
   - `interior_misc/sticker_colorlookup` (54) is on `interiorengine/int_strdsymbols_002`, FH2's standard symbols
     sheet, so a piece of that sheet shows in the sticker's place. Three pairs, too few to say what FH2's own is.
   - `interior_misc/carpaint` (3,210) on the exterior car paint where FH2's own has the interior one (557 of 733).
     Both are folded into the car's paint, so the colour is the body's either way; what else differs between the
     two has not been looked at.
   - A material copied into a car's own folder is not followed by the rules (the Turbo R's embossed leather). Rare.
   - Further down the list (`..\pass3\passed-over.txt`), not looked at: `exterior_glass/gls_ml_2ch2patterns_ch1mask`
     (142), where FH2's own has `basematerials/gls_2patternch2_001` on 42 of 64 pairs, one shader in both games,
     and no stock MatI to copy; `wheelmaterials/gold_clearcoat_flake` (74), a gold rim that comes out machined
     aluminium where FH2's own has `wheelmaterials/brass_clearcoat_flake` on 23 of 23 pairs, which is a row of the
     map.

   The other stickers, the black chrome, the metal with a printed part, the embossed leather and the printed
   plastic that were in this list are made since "The pass, second and third batches".

## Thirty more cars, built and not run

On 2026-12-06, between 02:40 and 04:38, thirty FH5 cars that had never been tried were built to see what else
fails. None was installed and none was run in the game, so this section is about what the builds and their own
checks say, not about how the cars look.

**The cars.** Thirty picked at random from FH5's list of 933 (`sweep5_pick.py`, seed 20261206), ten from each of
three groups, with at most two of a maker in a group:

- FH2 has the car too: `CHE_Corvette_53`, `FIA_595SS_68`, `HEN_VenomGT_12`, `JEE_Wrangler_12`, `MAZ_MX5_16`,
  `MIN_JCWGP_13`, `MIT_GalantVR4_92`, `NIS_FairladyZvSTwinTurbo_94`, `NIS_Skyline2000GTR_71`, `REN_ClioRS_13`.
- FH6 has it and FH2 hasn't: `AUD_Etron_18`, `FOR_14_FiestaGRC_17`, `FOR_F150_83`, `JEE_Wrangler_Traffic_12`,
  `LAM_DiabloGTR_99`, `LAM_Espada400GT_73`, `MAZ_99_RX8FD_19`, `MIN_JCWGP_21`, `REL_SupervanIII_72`,
  `VW_34_BeetleGRC_17`.
- Only FH5 has it: `AST_DBS_09`, `BEN_Blower_31`, `BEN_TurboR_92`, `CHE_HooniganNova_72`, `LOT_EspritTurbo_80`,
  `MG_MG7_23`, `PAG_ZondaCinqueOreo_09`, `POR_911_RSR_17`, `VIP_ViperFE_13`, `pg_flatbedtruck_stories_19`.

Each was built with `fh6_car.py import <car> --install no --game fh5`, two at a time, with a copy of `tools\` as it
was at about 02:10 (`fh5_materials.py` f927ab14, `fh6_car.py` 3d1dd19f, `fh6_model.py` 891e816c). The thirty took
187 minutes of build time: about eight minutes a car where FH6 has the car and its engine sound is made, about four
where only FH5 has it.

**The result.** All thirty ended with a pack, no build stopped with an error, and every pack passes its own check
(`fh2_contract.py`, 0 problems). 27 are whole. Three are not, each for a cause of its own:

1. *A debug material stops a model* (`LAM_Espada400GT_73`). The bulbs of its side markers are on
   `game:/media/_library/materials/debug/boing.materialbin`, a debug material left in the car. The model step
   refuses it ("no stand-in in the map; give one with --material"), and the bulbs are merged into the front bumper
   and the wing side markers, so both of those stay the base car's: an Espada with the AMC Javelin's front bumper.
   The build says so (3 failed). FH2 has the very same material at the same path in its shared library
   (`media\_library\Materials.zip`), and FH2's own cars name it too, so it can go through as it is; the map has the
   row but marks it not usable. Eleven MatIs in all of FH5 are on it. The plan's note for the same material says
   black plastic, so the plan and the model step disagree as well.
2. *A traffic car has no body* (`JEE_Wrangler_Traffic_12`). A traffic car's body, lamps and cabin are single models
   with names of their own (`trafficBody_a`, `trafficHeadlights_a`, `trafficTaillights_a`, `trafficInterior_a`),
   which have no place on the base car. Only the wheels and brakes were made, and 77 of the base car's parts are
   hidden: the pack is a Wrangler with no body. The build reports one failure, the livery masks, and nothing about
   the body.
3. *A prop truck has no lamps or mirrors* (`pg_flatbedtruck_stories_19`). Its lamp and mirror models end in `_l`
   and `_r` for left and right (`headlights_l`, `taillights_l`, `mirror_r`), which are read as upgrade versions and
   left out; its steering wheel has no place either. It is made on a Ford Focus RS. The build reports nothing
   failed.

The second and third are traffic and story models, not ordinary cars. FH5's list has 23 of the kind (18 with `Traffic` in the
name and 5 with `Stories`); the other 910 are ordinary cars. Of the 28 ordinary cars in the thirty, 27 are whole.

**Parts left on a stand-in.** The thirty builds wrote 12,640 material lines. 62 of them end on the black plastic
stand-in though FH5's material is something else (`sweep5_standins.py`):

| Parts | Cars | FH5's material | What it is |
|---|---|---|---|
| 42 | 12 | `radiosity/rad_ch1_nonmetal`, `rad_ch2_nonmetal` | The inside of headlamp and tail lamp housings. Most are black plastic by their own name, a few are coloured plastic or rubber |
| 7 | 2 | `plates/…` | Number plates, on the F-150 and the truck |
| 6 | 3 | `exterior_plastic/plastic_ch2_custom_livery`, `plastic_ch2texture_ch1emboss` | Mirrors, wipers and engine parts that take a livery or an embossed pattern |
| 4 | 4 | a material in the car's own folder (`media/cars/<car>/materials/…`) | The Skyline's boot emblem, the e-tron's boot badge, the Turbo R's steering wheel leather, the truck's tarp straps |
| 2 | 2 | `specificuse/doorseam`, `specificuse/navscreenbackupcam` | A door sill frame and a reversing camera screen |
| 1 | 1 | `mfr_badges/por_badge_001` | The 911 RSR's bonnet badge |

FH2 has no folder of a car's own, so a material there is taken as the library's `_fmnext/<name>`, which the map
hasn't got. FH5 has 84 such materials on 327 MatIs in all its cars (`..\out\mati-fh5-all.json`). The 911's badge
and one on the Espada's bonnet kept their stand-in because FH2 has no template for FH5's shader
`badge_clc_2metaldiffuselerpch1`, which the badge survey had found already.

**The rules of this document over the thirty** (`sweep5_rules.py`): none failed and none left a placeholder.

- Embossed and cut-out trim: 719 MatIs on 29 cars, every one on FH2's own material of its kind. Shading came from
  FH5's own files by the relief's name on 47 model lines in 16 cars.
- Lamp lenses: 151 MatIs on 22 cars.
- Symbols: 188 MatIs on 26 cars; four of those cars are on a base with no symbols material and use the library
  one, with the cut-out drawn from the sheet's alpha. Door tags: 63 MatIs on 14 cars.
- Badges: 156 MatIs on 28 cars, the two above kept on their stand-in.

**Also seen.**

- Paint: seven cars had one or more factory colours dropped because their zones have no FH2 bit, and two (the
  Galant and the Beetle GRC) show a livery material that is not a paint in its preview colour.
- Engine sound: 18 cars have one made from FH6's; the ten only FH5 has and the Clio, which FH6 hasn't got, have an
  FH2 engine's, as "Database, names and sounds" says; the traffic car has none of its own.
- Base cars: ten are made on the same car in FH2 and twenty on another. On five cars a brake drum or a rear
  caliper has no place at the base car's corner, so the base car's stays there.

**What to fix first.** In order of how much it gains: let `debug/boing` through as FH2's own (it makes the Espada
whole); refuse a traffic car, and any build whose body was not made, with a plain line instead of a pack; read a
material in the car's own folder by its shader, as the rules here already do for the library's; give the lamp
housings a stand-in that keeps their colour. The first three are done ("The fixes", next).

The scripts and results are in `fh5-probe\sweep5`: `cars.txt`, `results\count.txt`,
`results\more.txt`, `results\rules.txt`, `results\standins.txt`, a log, report and plan for each car in
`results\`, and each pack in `work\<car>--fh5\build-…\pack`.

### The fixes

Made on 2026-12-06 after the thirty-car build, in `fh6_car.py`, `fh6_model.py`, `fh5_materials.py` and
`fh5_badges.py`. Checked by building ten cars again and not in the game.

**A material of the game's general library** (`fh6_model.py`, `GENERAL`; `fh6_car.matis()`). `debug/boing` is not
in the cars' library but in the game's own (`media\_library\Materials.zip`), and it is what a mesh that nobody gave
a material is on: FH2's file is a terrain shader with nothing set, FH5's a plain diffuse one, and 62 of FH2's own
cars have a mesh or two on it (a pedal, a wiper, an engine bay) with nothing set in the MatI. The tools knew only
the cars' library: the plan cut the path down to `debug/boing.materialbin` and looked for it there, and the model
step found no stand-in and stopped. Now a MatI on a general-library material is given FH2's own where FH2 has the
file and a stock MatI of it to copy, else black plastic, and the plan keeps the whole path and says so in a note.
The Espada builds with nothing failed: its side marker bulbs are on FH2's `debug/boing` (a stock MatI copied from
the RSX's pedals) and its front bumper and wing side markers are its own.

**A car with no body is refused** (`fh6_car.plan()`). When none of the car's body models finds a place on the base
car, the plan stops with one line and no pack is made:
`JEE_Wrangler_Traffic_12: none of its body models has a place on JEE_Wrangler_12 (traffic_FPlateUS_a, …,
trafficBody_a, trafficHeadlights_a, trafficTaillights_a, trafficInterior_a), so there would be no body: not
converted (a traffic car's model is one body, not the parts FH2's cars are built of)`. The import ends with exit
code 1. Making a traffic car (its one body in the base car's body part) is not tried: every traffic car in the list
is a low-detail copy of a car the list has in full.

**Models named for their side** (`fh6_car.py`, `SIDE_NAME`). A model whose name ends in `_l` or `_r` was read as an
upgrade version, as `_b` and `_c` are. One the car's carbin draws as a plain part (always there, no upgrade) is now
taken as stock. The truck's `headlights_l`, `headlightsglass_l`, `taillights_l`, `taillights_glass_l`, `mirror_l`
and `mirror_r` go into its body. Its steering wheel still has no place on the Focus RS: the truck's cabin is one
model, so there is no dashboard part to put it in. Over every carbin (`side_names.py`): 61 such models on 15 FH5
cars, 13 of them traffic and prop models and two ordinary cars (`MIT_1_EvoTA_05`'s `headlight_l` and `headlight_r`,
`BMW_X5M_HE_11`'s `wing_l`); in FH6, 17 models on 4 cars (the same Evo and three traffic trucks), so an FH6 build
of that Evo now has its headlights too. Left alone: the 147 models on 46 FH5 cars (68 on 31 of FH6's) that are
plain parts under another upgrade letter (`roof_b`, `headlightl_b`); some are a second state of the car, an open
roof, and the name does not tell which.

**A material in the car's own folder** (`fh5_materials.own_materials()`, `fh5_badges.own_badge()`). FH5 keeps 84
materials in a car's folder, on 327 MatIs (`own_mats.py`, results in `..\fix5\own-mats.txt`): 132 MatIs are a
paint or livery of the car's, 31 a badge, 23 stitching, 19 carbon fibre, 73 on files with no shader the reader
knows (the carnival floats, FH5's newer `pbr` materials). `fh6_model` takes such a MatI as the library's
`_fmnext/<path>`, FH6's rule; FH5's library has no `_fmnext` folder, so the map has no row and the part fell to
black plastic. The car's own file is now read from its zip:

- A badge (its shader one the badge rule has an FH2 template for) is made by the badge rule from the car's own
  file and the car's own pictures, as a library badge is. A badge the rule can't make keeps black plastic.
- Anything else gets a stand-in by what the file is: the map's stand-in for FH5's library material at the same
  path when that is on the same shader, else for one of the same file name on the same shader, else the stand-in
  most meshes have among the library's materials on its shader (a `carpaint_standard_glossmask` or `carpaint_pbc`
  paint as `carpaint_standard`), the first of them a stock FH2 MatI can be copied for. The finish rule then carries
  the file's colour, gloss and metal colour as it does a library file's.
- Left as they were: a shader whose look is a picture of the car's own (a livery's decal on
  `ch1diffnormglossalphaemissive` or `carpaint_liverynormal`, a dial, a number plate), where another material's
  stand-in would show another picture, and a file with no shader the reader knows.

Also in the badge rule: a library badge whose MatI names a picture kept in the car's zip now finds it (the
Belvedere '64's bonnet badge reads the car's own symbols sheet; the rule looked in the libraries only, the badge
kept a stand-in no stock MatI can be copied for, and the bonnet failed).

| Car | Before | Now |
|---|---|---|
| `AUD_Etron_18` | boot badge black plastic | the badge made from `etrongt.materialbin` and its pictures (5 badges, 7 pictures) |
| `PLY_Belvedere_64` | not in the thirty | 6 MatIs on four own badge materials made (wing and body scripts, bonnet and boot emblems, a dash needle, the wheel badge); 11 badges and 14 pictures in all, nothing failed |
| `BEN_TurboR_92` | steering wheel leather black plastic | `interiorengine/blkleather_perforated_009`, the map's for the library's `interior_leather/leather_textured_embossed` |
| `MAZ_Twerkstallion_92` | not in the thirty | its 31 MatIs on `carcolors/…_baselivery` on FH2's car paint |
| `POR_911GT3RS_23` | not in the thirty | its red stitching on `interiorengine/stitch_010` |
| `NIS_Skyline2000GTR_71` | boot emblem black plastic | the same: its shader is `badge_clc_2metaldiffuselerpch1`, which FH2 has no template for |
| `pg_flatbedtruck_stories_19` | tarp straps black plastic | the same: `pbr_noalpha.materialbin` has no shader the reader knows |

**Not changed: the lamp housings.** The 42 parts on `radiosity/rad_ch1_nonmetal` and `rad_ch2_nonmetal` are black
plastic by their MatI's own name on all but a few, and the file's own colour is black (0.0015), so the stand-in is
right as it is. Their shaders (`rad_ch1_diffnorm`, `rad_ch2_diffnorm`) have a colour and a gloss the finish rule
could carry for the few coloured ones; that needs the pairs check the finish rule's other shaders had, and is not
done.

**Checked.** Each fix was built (`..\fix5\results`, `..\fix5\results2`): the Espada, the truck, the e-tron, the
Turbo R, the Skyline, the Belvedere, the Twerkstallion and the 911 GT3 RS end with a pack, 0 problems and nothing
failed, and the traffic Wrangler ends with its line and no pack. The plans of the thirty cars, made with the tools
before and after (`plan5.py`, `plan_diff.py`, `..\fix5\out\fh5-30-diff.txt`): 25 are the same to the byte and five
differ, each only where its fix is (the Espada, the Wrangler, the truck, the e-tron, the Turbo R). Three FH6 plans
(`FOR_MustangGTD_25`, `LAM_Huracan_15`, `POR_918Spyder_14`) are byte for byte what the tools before gave
(`plan_cmp.py`, sha256 15b0508c…). Of six FH6 cars whose FH2 car has a mesh on `debug/boing`, five plan the same
and one differs: FH6's own `AUD_RS5_11` has its wipers on `debug/boing`, so an FH6 build of it stopped at that
model as the Espada's did and now takes FH2's own. None of the ten cars was installed or run in the game.

### A second thirty, with the fixes

On 2026-12-06, between 08:53 and 09:45, thirty more untried FH5 cars were built with the tools as they were after
the fixes (a copy taken at 08:45: `fh6_car.py` 97c7cd7c, `fh6_model.py` d13eedca, `fh5_materials.py` ba60d299,
`fh5_badges.py` 61c1e915). None was installed or run in the game.

**The cars.** Picked as the first thirty were, with another seed and without traffic cars, which the plan now
refuses (`sweep5_pick2.py`, seed 20261207):

- FH2 has the car too: `AMC_Rebel_70`, `AUD_RS3_11`, `BMW_M5E28_88`, `CHE_CamaroZ28_15`,
  `CHE_CorvetteStingray_67`, `FIA_131AbarthStradale_80`, `LEX_RCF_15`, `MAS_GranTurismoS_10`, `MER_G65AMG_13`,
  `TOY_SupraRZ_98`.
- FH6 has it and FH2 hasn't: `DOD_ViperSRT10ACR_08`, `JAG_EtypeLightweight_64`, `LR_RangeRoverSVR_15`,
  `MAZ_RX7_90`, `MEY_Manx_71`, `NIS_GTR_17`, `POR_911GT2_95`, `REN_MeganeR26R_08`, `TOY_411_CorollaFD_19`,
  `TVR_Griffith_18`.
- Only FH5 has it: `AUD_RS5_18`, `CAD_3_ATSGT3_15`, `DOD_ChargerFastX_70`, `FOR_EconolineDeberti_61`,
  `FOR_RacingPuma_HE_99`, `GTA_Spano_16`, `KIA_EV6GT_23`, `MER_AMGHammerW_87`, `REN_Clio200Cup_10`,
  `SPE_Classic_00`.

**The first run failed for a reason of the tools, not of the cars.** Started two at a time in a new work folder,
29 of the 30 builds stopped within twenty seconds with `sqlite3.DatabaseError: database disk image is malformed`
(26) or `database is locked` (3). With `--game fh5` each import makes FH5's database beside FH6's
(`fh5_db.ensure()`, `work\sources\game-fh5\fh5-beside-fh6.sqlite`) when it isn't there, and writes it in place: two
imports that start together both write it, and each reads the other's half-written file. The last car ran alone,
made the file whole and built. The 29 were then built again and all ran (the spoilt results are in
`..\sweep5b\results-race`). `fh5_db.py` was not changed for this build; it is now ("The second fixes", below).

**The result.** All thirty ended with a pack and every pack passes its own check (0 problems). 28 have nothing
failed. Two have:

1. *A model that is only a showroom model stops the model step* (`MEY_Manx_71`). The Manx's pedals are one model,
   `pedals_a__SLOD`, with no driving model beside it. `fh6_model.convert()` ends with `IndexError: too many indices
   for array` at its bounding boxes: no mesh is left to measure. The base car's pedals stay (the Beetle-based
   buggy's own are not drawn). The build says so (1 failed).
2. *Paddle locators with no place* (`NIS_GTR_17`). The GT-R shifts with paddles and is made on the Camaro Z/28
   '15, a manual: the plan adds the two paddle locators and the build can't place them ("no stickShift locator or
   no bonePaddleShifterR"), so 2 are counted failed. Every model of the car is made; what is missing is where the
   driver's hands go for a gear change.

**Seen in the logs and not counted as failed.**

- *Carbon-ceramic brake discs on black plastic*: `brakes/rotor_solidcarbonceramic_001` on the Spano's four discs
  and `ambrake/rotor_solidcarbonceramic_001` on the Clio 200 Cup's four. The map has no usable row for either.
- *A Forza Edition names its plain car's pictures*: `FOR_RacingPuma_HE_99`'s MatIs name
  `for_racingpuma_99_symbols_diff…`, `…_symbols_embossed_diff…` and `…_gauges_diff…`, which are in the plain
  Puma's zip and not its own. Thirteen lines keep their stand-in for it: ten symbols, two door tags and the dial
  face, so neither its dials nor its dashboard symbols are its own.
- *Two MatIs left as FH5's own bytes*: the Rebel's `aluminum_rgh` on `carcolors/orangef1` and the GT-R's
  `Carpaint_ALC_Badge_001` on `carcolors/nostripe`. FH2 has both materials but no stock MatI of them without
  overrides, and the model step then leaves the source game's MatI as it is. For an FH5 car that is a MatI in
  FH5's record format inside an FH2 model. The pack check passes it; whether the game reads it is not known. The
  first thirty had none.
- *Two badges on the shader with no FH2 template* (`badge_clc_2metaldiffuselerpch1`): the Rebel's dash emblem and
  the 911 GT2's gear lever badge. Four cars in the sixty now.

**The fixes, seen here.** The Rebel's livery paint in its own folder (`livery/amc_rebel_livery`, 12 MatIs) is on
FH2's car paint; the Supra's own badge (`krc_holes_001`, on a wing kit) is made by the badge rule; the Manx's
`plastic_normalhack` stays black plastic, as a file with no shader the reader knows.

**Parts left on a stand-in.** 13,315 material lines, 66 on black plastic though FH5's material is something else:
44 lamp housings (`radiosity/…`, 13 cars), the 8 discs above, 7 on `specificuse/doorseam` and
`navscreenbackupcam` (the Spano's wheels have two MatIs each on `doorseam`, which is black), 4 on
`exterior_plastic/plastic_ch2_custom_livery` and `plastic_ch2texture_ch1emboss`, the two badges and the Manx's
plastic.

**The rules over this thirty**: embossed and cut-out trim 948 MatIs on 30 cars, lamp lenses 95 on 19, symbols 197
on 27, door tags 64 on 22, badges 190 on 27. 24 lines say a symbol, door tag or dial kept its stand-in: the
Puma's thirteen above; nine whose MatI names no sheet of its own (the Camaro Z/28, the Charger, the EV6); one on
the RX-7 whose name is twice in a model on differing MatIs; and the Clio 200 Cup's dial face, 1024 by 512 with 11
mips, a size no stock FH2 texture of that format has.

**Also.** 106 minutes of build time. 18 cars have an engine sound made from FH6's and 12 an FH2 engine's (the
ten only FH5 has, and two FH6 has no granular sound for). Ten are made on the same car in FH2, twenty on another.

**Both spreads together.** Sixty cars, 58 of them ordinary cars. 56 of the 58 have a build with nothing failed
(the Espada's is the one made again after its fix; the other 27 of the first thirty were not built again, and 25
of that thirty's plans are the same with the tools before and after), and the two that don't are the Manx and
the GT-R above. The two traffic and prop models of the first thirty are one refused and one built.

Scripts and results: `fh5-probe\sweep5b` (`cars.txt`, `results\count.txt`, `more.txt`,
`rules.txt`, `standins.txt`, a log, report and plan for each car, the packs in `work\`).

### The second fixes

Made on 2026-12-06 after the second thirty, in `fh5_db.py`, `fh6_model.py`, `fh6_car.py`, `fh5_badges.py` and
`fh5_materials.py`, and put into `tools\` at 10:39. Checked by building six cars again and not in the game.

**FH5's database copy is made once** (`fh5_db.ensure()`). The copy is now built under a name of its own
(`fh5-beside-fh6.sqlite.<process>.tmp`) and moved into place when it is whole, and a lock file beside it
(`….sqlite.making`) says an import is making it: another import that starts meanwhile waits, two seconds at a
time, and reads the finished file. Its log says `FH5's database beside FH6's: another import is making it; waiting
for it`. A lock older than half an hour is taken to be a dead import's and removed. So two FH5 cars can be started
together in a new work folder. `fm_db.ensure()`, which makes Forza Motorsport's copy, still writes in place and has
the same fault; it is other work's file and is not changed here.

**A model with nothing to draw is skipped** (`fh6_car.model_empty()`, `fh6_model.convert()`). A model whose file
has a skeleton and no mesh, as the Manx's `pedals_a__SLOD` is, is left out by the plan with a line (`pedals_a__SLOD:
an empty model (a skeleton and no meshes): nothing to draw`), and the base car's part it would have replaced is
hidden as any part the new car has no model for is. Should one reach the model step all the same, it now stops
with a sentence (`the model has no meshes …`) and not an `IndexError`. The Manx builds with nothing failed and its
log has `scene/Interior/Floor/pedals_a hidden`: the buggy has no pedals drawn, as in FH5 when it is driven.

**Paddle locators on a base car with no paddles** (`fh6_car.locators()`). When the base car has no paddle bone, the
two locators are now placed against the steering wheel, where FH2's own cars have them: the median place of
`paddleShiftUp` and `paddleShiftDown` in the steering wheel's own frame over the 89 stock cars that have both
(`paddle_stock.py`: (-0.136, 0.005, -0.104) and (0.136, 0.007, -0.104) from the wheel's centre), put through the
new car's steering wheel locator. The GT-R's are at (-0.247, 0.723, 0.299) and (-0.519, 0.725, 0.299) with its wheel
at (-0.383, 0.718, 0.195), and the log says where they came from. A car with paddle bones is placed as before.

**Brake discs FH2 has no stock MatI of** (`fh6_car.disc_materials()`, in `fallback_options()`). An FH5 disc
material (`brakes/rotor…`, `ambrake/rotor…`) with no usable map row now takes the nearest of FH2's discs that a
stock MatI can be copied for: carbon ceramic before steel, drilled or solid as its name says, an edge for an edge.
The Spano's and the Clio's eight discs are on `brakes/rotor_drilledcarbonceramic_001` (FH2 has no solid carbon
ceramic disc with a stock MatI; the one copied is the Venom GT's).

**No MatI is left in FH5's own format** (`fallback_options()`, `fh5_materials.nearest_colour()`). Where FH5 names
a library material FH2 has too but no stock MatI of it can be copied, the part now gets a stand-in by a
`--material` line and the plan says so: the map's other picks for it first; for a `carcolors/` paint, the FH2
paint with a stock MatI whose colour is nearest FH5's; else by name, kind and last black plastic. The Rebel's
`carcolors/orangef1` is `carcolors/valenciaorange`, and the GT-R's `carcolors/nostripe` is
`basematerials/carpaint_secondary`. This branch is for `--game fh5` only: an FH6 car's plan is what it was.

**A Forza Edition finds its plain car's pictures** (`fh5_badges.FH5.picture()`, `sibling_picture()`). A picture a
MatI names that is in neither the car's zip nor a library is now looked for in the zip of the car its file name
begins with (the longest car name that fits). The Racing Puma Forza Edition's symbols, door tags and dial face are
made from the plain Puma's sheets: none of its thirteen lines keeps a stand-in.

**A dial face of a size FH2 has no texture of** (`fh5_materials.convert_dial()`). When no stock FH2 texture of the
picture's format and size can carry FH5's blocks, the picture is drawn again as a BC1 texture, as the embossed
rule's pictures are, with the colour-space byte of its header set from FH5's. The Clio 200 Cup's dial face is in
its pack.

**Checked.** Six cars were built again with the changed tools (`..\fix5b\results`): the Manx, the GT-R, the Spano,
the Clio 200 Cup, the Racing Puma and the Rebel all end with a pack, 0 problems and nothing failed, the first two
started together in a new work folder (the Manx waited for the GT-R's import to make the database). The plans of
all sixty cars, with the tools before and after (`..\fix5b\out\fh5-60-diff2.txt`): 55 are the same to the byte and
five differ, each only at its fix (the Rebel, the Spano, the Manx, the GT-R, the Clio). Three FH6 plans are byte
for byte what the tools before gave (sha256 b93913d6…). Other work changed `fh6_car.py` while the six built (a
brake caliper rule, which changes three of the sixty plans), so the changes were merged onto the newer file, the
plans compared again and the Manx and the GT-R built once more with the merged copy (`..\fix5b\results2`); that
copy, `..\fix5b\tools2`, is what went into `tools\`. The files before are kept as `.before-20261206-fh5sweepfix2`.
One badge on the Rebel still kept its stand-in here (the two-metal shader; see the next section).

**With these, both spreads together:** every one of the 58 ordinary cars has a build with nothing failed.

### A pass over every material

Made on the morning of 2026-12-06, in `fh5_materials.py` and `fh5_badges.py`, and put into `tools\` at 11:34 (the
files before are `.before-20261206-fh5pass3`). Sixty cars only show what sixty cars have, so this pass starts from
all 933. None of it has been in game.

**What the tools make of every material** (`pass_population.py`, `..\pass3\population.txt`). FH5's cars have
440,189 MatIs on 3,410 materials. Before this pass:

| What the tools make of it | MatIs | Share | Materials |
|---|---|---|---|
| The map's stand-in, with FH5's colour, gloss or metal colour carried (the finish rule) | 194,383 | 44.2% | 468 |
| The map's stand-in as it is (paint, glass, lamps and frames among them, which other rules of the converter then treat) | 155,278 | 35.3% | 697 |
| A rule of its own (badges, dials, symbols, door tags, lit lenses, embossed trim) | 52,440 | 11.9% | 1,917 |
| FH2's own file of the same path | 30,179 | 6.9% | 69 |
| No map row (number plates, some wheel paints, windscreen banners) | 5,830 | 1.3% | 163 |
| Black plastic for something that isn't (the lamp housings, a livery plastic, an embossed plastic) | 1,727 | 0.4% | 5 |
| A material in the car's own folder | 338 | 0.1% | 85 |
| FH2 has the file but no stock MatI of it | 14 | 0.0% | 6 |

**Where the stand-in is not what FH2's own cars have** (`pass_passed_over.py`, `..\pass3\passed-over.txt`). For
each FH5 material, the FH2 material FH2's own car has in that place most often (the pairs of `finish_pairs.py`: the
same model file and MatI name, on the 237 cars both games have) against the stand-in the tools pick. The map
passes over a template material (one whose pictures each car is to give) and a material no stock MatI has with
nothing set, because a copy of either as it is would be wrong; so the commonest such FH5 materials had a stand-in
that is something else altogether. The embossed rule exists for exactly these (it makes the MatI from FH5's own
settings), so they were added to it:

| FH5 material | MatIs, all cars | FH2's own (pairs) | The stand-in before |
|---|---|---|---|
| `interior_metal/metal_anodized_alloptions` | 5,847 | `interiorengine/aluminum_anodisedalpha_001` (80 of 89) | a coloured plastic |
| `interior_metal/metal_anodized_ch1normrtint` | 68 | the same (4 of 8) | a coloured plastic |
| `interior_plastic/plastic_textured_embossed` | 334 | `interiorengine/plastic_embossed_002` (104 of 106) | a screw's material |
| `exterior_plastic/plastic_ch2texture_ch1emboss` | 68 | `basematerials/plastic_embossed_002` (4 of 5) | black plastic |
| `interior_donotuse/fabric_embossedch1_001` | 294 | `interiorengine/fabric_embossedch1_001` (146 of 147) | a symbols material |
| `donotuse/fabric_embossedch1_001` | 41 | `basematerials/fabric_embossedch1_001` (24 of 24) | a satin chrome |
| `interior_donotuse/aluminum_alpha_gloss` | 249 | `interiorengine/aluminum_alpha_gloss` (106 of 112) | a red glass |
| `interior_donotuse/chrome_alpha_gloss` | 87 | `interiorengine/chrome_alpha_gloss` (42 of 43) | a rivet |
| `screws/screwpainted_001`, `_002`, `_003` | 347 | `basematerials/screwpainted_00x` (85 of 85) | a symbols sheet, a painted metal |
| `interior_donotuse/screwpainted_001` | 79 | `interiorengine/screwpainted_001` (48 of 55) | a rivet |
| `exterior_donotuse/leather_embossedch1_001` | 40 | `basematerials/leather_embossedch1_001` (21 of 21) | another leather |
| `exterior_donotuse/chrome_alpha_diffusecolor` | 21 | `basematerials/chrome_alpha_diffusecolor` (10 of 10) | a chrome trim |

That is 7,475 MatIs. Three things were added to the rule for them (`fh5_materials.convert_embossed()`):

- *By name* (`EMB_BYNAME`, `EMB_ALIAS`). For the anodised metal and the two alpha-gloss metals, whatever else FH5's
  MatI sets itself is carried under FH2's name for it: the gloss picture, the tint picture and their switches, the
  second gloss. Measured on the anodised metal's 80 pairs (`pass_param.py`): the tint FH5's MatI sets is FH2's own
  on 74 of 74, the relief's height on 36 of 36, each switch on all but one or two.
- *One shader in both games* (`EMB_SAME`). `plastic_embossed_002` is on `ch1ch2normlerpch1glossdiff` in both, so
  every parameter FH5's MatI sets goes over under FH2's name and nothing else is done; two of FH5's parameters have
  no name in its shader files and are FH2's `d5f1d09e` and `3f770dfc` by their values (62 of 62 and 45 of 45
  pairs).
- *A stock MatI with its settings taken off* (`EMB_STOCK`, `_emb_donor()`). For a material no stock MatI has with
  nothing set, a stock MatI of it is taken and its settings removed: a MatI is its material's path and its
  settings, and one with none has thirteen zero bytes for them, as every stock MatI that sets nothing has. The
  eight materials of the last six rows are made of such a copy.

Left as it was: the gloss of the anodised metal. FH5's MatIs set none; FH2's own set one on 50 of 80 pairs (0.19,
0 or 0.3). A default of FH5's shader (`d2afdca3`, cubed) is FH2's on 23 of the 80, and the template's own gloss on
30, so the template's stays.

**The lamp housings' colour** (`FINISH5_MATERIAL`, `finish_names()`). The finish rule now carries the colour of
`radiosity/rad_ch1_nonmetal` and `rad_ch2_nonmetal` (926 and 565 MatIs over all cars, the insides of lamps) onto
their black plastic stand-in, by the material and not by the shader, since their shaders have metals on them too.
Over the shared cars' 153 parts whose FH2 part is a plain plastic (`rad_check.py`), FH5's colour is FH2's within
0.05 on 149, where black as it stands is on 145: the four are amber and grey reflector housings. The gloss their
MatIs set is not carried: it is FH2's on 66 where the stand-in's own is on 68.

**The two-metal badge** (`fh5_badges.TEMPLATES`). FH5 has 57 MatIs on the shader `badge_clc_2metaldiffuselerpch1`
(Porsche's crest, Lamborghini's bull, the Rebel's dash emblem), and four of the sixty cars kept black plastic for
one. An earlier note here said FH2 had no stock MatI to make a template of; it has: eight library materials are on
the shader and the Miura's bonnet badge (`LAM_MiuraP400_67:hoodBadge_a:LAM_badge_004`) sets nothing itself
(`shader_matis.py`). With it as the template the badge rule makes them as it makes the others.

**Looked at and left.** `exterior_plastic/plastic_ch2_custom_livery` (163 MatIs) is FH2's black plastic on 3 of 3
pairs: its stand-in is right, and the finish rule carries its colour and gloss. `specificuse/doorseam` (123) and
`navscreenbackupcam` (24) have no pairs and stay black.

**Checked.**

- *The rule over every car both games have* (`pass_emb_new.py`, `..\pass3\emb-new-all.txt`): the 237 cars have
  890 MatIs on the fourteen materials, and all 890 are made; none keeps its stand-in. Each made MatI was then set
  beside FH2's own MatI of the same model and name, where FH2's is on the material the rule chose, parameter by
  parameter, with a copy of the material that sets nothing as the yardstick:

  | Material | Made | Beside FH2's | What comes out FH2's own |
  |---|---|---|---|
  | Anodised metal | 140 | 78 | tint, relief, cut-out, tilings and height on all 76 of the commoner one; each switch on 75 or 76, but the shading's on 62; the shading picture on 48 |
  | Plastic with a relief over a grain | 142 | 106 | the reliefs, the mask, tilings, heights and the gloss on all 99 of the commoner one; the colour on 73; the shading picture on 79, as a copy with nothing set |
  | Embossed fabric | 204 | 158 | pictures on 136 to 138 of 139, the colour on 126, the shading on 118 |
  | Aluminium with a gloss picture | 150 | 100 | every parameter on 95 to 100; the shading on 86 |
  | Chrome with a gloss picture | 50 | 36 | every parameter on 34 to 36 |
  | Painted screws | 171 | 110 | the gloss on 109, the colour on 76 |
  | Embossed leather (exterior) | 22 | 20 | pictures, height and gloss on all 20; the colour on 12 |
  | Coloured chrome | 11 | 11 | the relief on 11 and the cut-out on 10; its two glosses on 5 |

  The colours come out lower because FH5's cars have other colours than FH2's in places, and the rule carries
  FH5's. The glosses that stay where a copy with nothing set has them (the anodised metal's two and the coloured
  chrome's two) are ones FH2's MatIs set and FH5's do not, so there is nothing to carry.
- *A stock MatI with its settings taken off is a real blank one* (`pass_emptied.py`): for six materials that have
  both kinds of stock MatI, one with its settings removed is byte for byte one that never had any (the material's
  path, the version, the other meta and the settings blob), but for its own name.
- *Six cars built again* (`..\pass3\results`, `build_check.py`): the '70 Rebel, the E-type Lightweight, the Clio
  200 Cup, the Range Rover SVR, the Racing Puma Forza Edition and the '95 911 GT2. All six: made, 0 problems,
  nothing failed. The Rebel's dash emblem and the GT2's gear lever crest, the two-metal badges that kept black
  plastic before, are made (5 badges where there were 4, 7 where there were 6).
- *The sixty cars planned before and after* (`plan5.py`, `plan_args_diff.py`, `..\pass3\out\fh5-60-args.txt`): 22
  plan the same. In the other 38 only colour options differ: 71 are gone (MatIs the embossed rule now makes
  whole) and 85 are new (the lamp housings' colours). One note changes: the Skyline 2000 GT-R's own emblem, on
  the two-metal shader, is now made as a badge.
- *FH6 is unchanged:* the plans of three FH6 cars (the Mustang GTD, the Huracán, the 918) are byte for byte the
  same file as before (SHA-256 `b93913d620157023…`).

### The pass, second and third batches

The same list (`..\pass3\passed-over.txt`), further down: eight more materials, 2,488 MatIs over all cars. The
second batch is the first six rows of the table; it was put into `tools\` at 12:02 on 2026-12-06
(`fh5_materials.py` and `fh5_badges.py`, the files before kept as `.before-20261206-fh5pass4`). The third batch
is the last two rows; it was put in at 12:23 (`fh5_materials.py`, the file before kept as
`.before-20261206-fh5pass5`). None of it has been in game.

| FH5 material | MatIs, all cars | FH2's own (pairs) | The stand-in before | Made by |
|---|---|---|---|---|
| `interior_leather/leather_textured_embossed` | 256 | `interiorengine/leather_embossedch1_002` (85 of 87) | a perforated leather | the embossed rule, by name |
| `exterior_metal/blackchrome_ch1_custom` | 411 | `basematerials/blackchrome_embossedalpha` (9 of 14) | FH2's flat black `frame` | the embossed rule |
| `interior_metal/metal_nonmetalmix` | 337 | `interiorengine/chrome_alpha_diffusecolor` (29 of 49, the rest one badge each) | a rough black plastic | the embossed rule, by name |
| `exterior_misc/sticker_cutsom` | 523 | `basematerials/int_symbolscustom_001` (30 of 47) and its twin `int_strdsymbols_007` (10) | car paint: a patch of the body's colour | the embossed rule |
| `exterior_misc/sticker_mfr_cutsom` | 171 | symbols materials (11 of 19) | car paint | the badge rule |
| `interior_misc/sticker_mfr` | 98 | symbols materials (14 of 18) | FH2's standard symbols sheet | the badge rule |
| `interior_misc/sticker` | 301 | `interiorengine/int_strdsymbols_007` (17 of 25) and `int_symbolscustom_001` (4) | FH2's standard symbols sheet: a piece of it showed | the embossed rule |
| `interior_plastic/plastic_embossed_diffusemap` | 391 | `interiorengine/int_symbolscustom_001` (14 of 45), the embossed fabric or `int_strdsymbols_007` (13) | a stock symbols sheet | the embossed rule |

What was added for them:

- **Leather with a relief over a grain** is on another shader in FH5 (`int_ch1_dualsurface_simple`) than FH2's
  material, but its MatI sets FH2's parameters under FH2's names: the two reliefs and the mask, their tilings,
  the colour, and the two heights by the same pairing as the plastic's (42 of 43 and 42 of 42 pairs). So it joins
  `EMB_SAME`.
- **Three more stock MatIs with their settings taken off** (`EMB_STOCK`): for the leather, the black chrome and
  the metal with a printed part.
- **A maker's sticker** (`fh5_badges.STICKERS`) is on one of FH5's badge shaders, `badge_ch1difgloss`, which FH2
  has, and names its own print and cut-out. The badge rule makes it as it makes the 269 badges already on that
  shader; only the two paths were added to what the rule takes.
- **A sticker's cut-out from its print** (`convert_embossed()`, `fh2_cut_sibling()`). FH5's sticker shaders keep
  the cut-out in the print's own alpha, where FH2's material reads a second picture. Of the stickers on the cars
  both games have that name a print and no cut-out (`sticker_alpha.py`): outside the cabin 7 of 8 prints hold a
  shape in their alpha, in the cabin 29 of 33, and FH2's own car has a cut-out picture beside the print on all 6
  it pairs with outside the cabin and 19 of 21 in it. So: where FH2's library has the print, FH2's own cut-out
  picture of its name (`_opac_` for `_diff_`, where there is just one; FH2's own car reads that very picture on 7
  of 7); else the print's alpha drawn as a cut-out into the pack, as the symbols rule draws a sheet's; a print
  opaque all over gets none.
- **The print under FH5's other names** (`EMB_SHEET`): `Diffuse_Texture` on the cabin sticker's shader and
  `CH1DiffuseTexture_Texture` on the printed plastic's, beside `DiffuseA_Texture`.

**Measured over every car both games have** (`..\pass4\emb-new-all.txt`, `emb-new-stk.txt`, `sticker-test.txt`,
`..\pass5\emb-new-all.txt`): every MatI on the eight materials is made, 469 in all, and none keeps its stand-in.

| Material | Made | Beside FH2's | What comes out FH2's own |
|---|---|---|---|
| Embossed leather | 111 | 85 | the reliefs, the mask, tilings and heights on 82 to 84; the gloss and the switches on all 85; the colour on 65 |
| Black chrome | 21 | 10 | the relief's and the cut-out's switches, gloss and height on all 10; relief and cut-out on 9; the shading and its switch on 8 |
| Metal with a printed part | 75 | 33 | height on 33; cut-out on 30, relief on 29, switches on 31 or 32; its two glosses as a copy with nothing set (20 and 16) |
| Sticker outside the cabin | 59 | 25 | the cut-out's switch on 24 (19 before the print's alpha was read), the gloss on 23, the print on 19, the cut-out picture on 16 |
| Makers' stickers | 35 | (another material) | all 35 on FH2's `badge_ch1difgloss`; 32 prints and 29 cut-outs made into the pack, and each reads back as an FH2 texture |
| Sticker in the cabin | 44 | 15 | the print on 10; 33 cut-outs drawn from the print's alpha and 7 FH2's own by the print's name |
| Printed plastic | 124 | 14 | relief and each switch on 13, the print on 12, the cut-out on 9 |

Where a cut-out is drawn from the print it has a new file name, so it cannot count as FH2's own by name; that is
why the cabin sticker's cut-out picture is not in its row. The embossed fabric, which shares the rule's print
branch, comes out number for number as before (`..\pass5\emb-new-fabric.txt`).

**Checked besides.**

- *Six cars built again with the second batch* (`..\pass4\results` and `results2`, `build-check.txt` and
  `build-check2.txt`): the Diablo GTR, the MINI John Cooper Works GP, the Hoonigan Nova, the GTA Spano, the
  Bentley Turbo R and the Zonda Cinque Roadster. All six: made, 0 problems, nothing failed. Against the builds of
  the two spreads, before the pass: the Diablo has 17 badges where it had 11 (its six makers' stickers, on
  the callipers too) and 41 embossed parts where it had 8; the MINI 9 badges where 6; the Zonda 61 embossed parts where
  36 (twelve stickers on the wing, the body and the glass among them); the Nova 87 where 75; the Spano 70 where 61
  (six black chrome parts); the Turbo R 11 where 9.
- *Four cars built again with the third batch* (`..\pass5\results2`, `build-check2.txt`): the Mégane R26.R, the
  Deberti Econoline, the GranTurismo S and the M5 '88. All four: made, 0 problems, nothing failed. Embossed parts
  against the builds of the second spread: the Mégane 30 where it had 18 (twelve cabin stickers), the Econoline
  33 where 9 (eight cabin stickers), the GranTurismo S 38 where 34 (three printed plastic parts), the M5 47 where
  40 (one cabin sticker, in the engine bay); the rest of each difference is the first two batches'. The Econoline's
  one `sticker_colorlookup` keeps its stand-in, as said below.
- *The sixty cars planned before and after* (`..\pass4\out\fh5-60-args.txt`, `..\pass5\out\fh5-60-args.txt`):
  against the first batch ten cars differ, by 25 colour options gone (MatIs now made whole); the third batch
  changes no plan.
- *FH6 is unchanged:* the three FH6 plans are the same file after each batch (SHA-256 `b93913d620157023…`).

Two things the builds showed that are not the rules':

- The Turbo R's one leather part on this material keeps its stand-in: its material is a copy in the car's own
  folder (`interiorengine/leather_textured_embossed`), which gets the map's stand-in for the library's and is not
  followed by the rules. That is rare: of the 52,375 MatIs of the cars both games have, 22 are on a material of a
  car's own folder, and none of those is a copy of a material a rule makes (`own_twin_count.py`,
  `..\pass5\own-twins.txt`).
- Two of the six were built twice, and the third batch's four as well. The first time, the two batches' builds
  (two at a time each) ran beside two other sweeps, and a build holds about 10 GB of committed memory (its sixteen
  tool processes, half a gigabyte each): the PC's 101 GB ran out, and numpy and `zipfile` failed to allocate in
  six of the ten builds, from 11:48 on. Built again one at a time, they are clean. So about six builds is what
  fits on this PC at once, counting everything else running.

**Left, and why.**

- `exterior_misc/carpaint_livery` (2,084 MatIs) was left by these batches, for fear of the paint code. It is done
  since: "Livery paint", next.
- `interior_misc/sticker_colorlookup` (54): three pairs, too few to say.
- `interior_misc/carpaint` (3,210): on the exterior car paint where FH2's own has the interior one (557 of 733);
  the converter already gives an exterior stand-in its interior twin in the cabin where a stock model has one.

### Livery paint

Put into `tools\` at 16:34 on 2026-12-06 (`fh5_materials.py`, the file before kept as
`.before-20261206-fh5livery`; a figure in a comment was put right at 16:36, the file before that kept as
`.before-20261206-fh5livery2`). It has not been in game.

Livery paint is car paint with a decal in it: a stripe, a script on a door, a maker's emblem on a thin shell over
the body. FH5's is `exterior_misc/carpaint_livery` (2,084 MatIs over all cars) and, in the cabin,
`interior_misc/carpaint_livery` (193). The map gave both plain car paint, so a decal was not shown, or was a patch
in the stripes' colour.

**What the two games have** (`..\pass3\param-livery.txt`, `livery_zones.py`, `..\pass6\livery-zones.txt`):

- One shader in both, `carpaint_standard`, and FH2's own car has `basematerials/carpaint_livery` on 193 of 216
  pairs. FH5's MatI sets FH2's parameters under FH2's names: the decal's colour picture and its cut-out
  (`CH1DiffuseTexture`, `CH1AlphaTexture`), their two switches, the stripe's colour (`PaintColorGroupColorParam`
  and its switch), whether the player's own livery shows on it (`LiverySwitchBool`) and the paint's kind. Where
  both games' MatIs set one, the value is the same on 122 of 128, 115 of 115, 72 of 72, 54 of 54 and 48 of 49.
- The two games' material files name the same placeholder pictures, so a MatI that leaves a picture to its file
  reads the same thing in both.
- The paint zone. Of the 176 livery MatIs on the cars both games have, FH5's carbin puts 133 in the stripes' zone
  (FH2's bit 2), 32 in none, 6 in the body's and 5 in others. FH2's own carbin gives its own MatI of that model
  and name the same zone on 132 of 134 pairs.

**Why the paint code needed no change.** The fear was that a livery MatI made whole would step outside what
`fh6_model.finish()` and `fh6_car.py` do for paint. It does not:

- `finish()` folds into the car's one paint MatI only those on `carpaint.materialbin`. A MatI on
  `carpaint_livery.materialbin` is left alone, as FH6's livery stickers on that material already are.
- The pack's carbin lists a model's MatIs by place with FH5's zone for each by its name, and the made MatI keeps
  its name. So it gets the zone FH5 gave it.

**The rule.** Two rows in `EMB5`, both materials in `EMB_SAME` (each parameter FH5's MatI sets, under FH2's name
for it), and a stock MatI with its settings taken off for the cabin's (`EMB_STOCK`; the exterior one has stock
MatIs that set nothing). A picture is FH2's own where its library has one of that name or GUID, else FH5's put
into the pack block for block. Two things are livery's alone:

- A colour picture of a size FH2 has no texture of is drawn again as an FH2 colour map in its own colour space
  (`fh2_drawn()` with `'bc1'`): 4 of the 34 colour pictures FH2 hasn't got (`livery_pics.py`,
  `..\pass6\livery-pics.txt`).
- A MatI one of whose pictures can be neither found nor made keeps its stand-in, plain paint as before, and the
  log says so. A decal without its cut-out would be a patch.

**Checked.**

- *Over every car both games have* (`pass_emb_new.py`, `..\pass6\emb-new-livery2.txt`): 281 of 282 MatIs are made
  (269 of 269 outside the cabin, 12 of 13 in it; the one kept names as its cut-out a picture that can't be put
  into a pack). Beside FH2's own MatI, where FH2's is on the same material (122 pairs):

  | Parameter | FH2's own on | A copy with nothing set |
  |---|---|---|
  | The decal's colour picture | 113 | 38 |
  | Its cut-out picture | 107 | 43 |
  | The colour picture's switch | 121 | 62 |
  | The cut-out's switch | 119 | 84 |
  | The stripe's colour, and its switch | 122, 122 | 100, 102 |
  | The player's livery switch | 119 | 111 |
  | The paint's kind | 120 | 119 |

  Every parameter is FH2's own on 95 of the 122. The pictures that differ are FH5's other decals. In the cabin all
  seven pairs have both pictures, both switches and the stripe's colour FH2's own.
- *Six cars built* (`..\pass6\results`, `build-check.txt`): the '77 Firebird Trans Am, the 2013 Shelby GT500, the
  2012 911 GT3 RS 4.0, the Baja Bug, the Agera and the '70 Rebel. All six: made, 0 problems, nothing failed.
- *The built packs beside FH2's own cars* (`livery_built.py`, `..\pass6\livery-built.txt`): 63 livery MatIs in the
  six packs, and every picture they name is there (26 in the packs, 56 in FH2's library, none missing). On the
  five cars FH2 has, 53 stand beside FH2's own MatI of that model and name: the same paint zone at the MatI's
  place in the pack's carbin on 50, and the same pictures on 52. The Firebird's 19, the bonnet's emblem among
  them, are FH2's own material and pictures on all 19 and FH2's zone on 17 (the other two are in the stripes' zone
  in FH5's carbin and in none in FH2's).
- *The plans before and after:* sixty FH5 cars plan the same (the rule works at the model step), and three FH6
  plans are the same file (`..\pass6\out`). These ran with `fh6_car.py` as it was at 12:44; other work has changed
  it since, and `fh2_contract.py` and `fh6_badges.py`, none of which the rule touches.

**What only the game can show:** a decal in the stripes' zone on a colour that paints that zone. FH2's own cars
are built the same way (the same material, pictures and zone), so it should look as theirs do.

**In game, 2026-12-06:** the '77 Trans Am built for this check (19 livery paint MatIs, the bird on the bonnet among
them) was installed in a test install at 18:09 and loaded in every one of the eleven sessions from
18:18 to 22:45, as car 3035, with no fault in the log and no crash. Asked how its decals looked, the tester said
"Looked right". Nothing was said about the two emblem layers the pack has in the stripes' zone and FH2's own car in
none, or about which factory colours were tried, and the log does not show the car being driven. The drop, with the
logs, is test drop `CarPack-pontiac-t-a-77-fh5-0.1-livery`.

**Left:** livery paint in a car's own folder (the Rebel's `livery/amc_rebel_livery`, the GT3 RS's in FH2), which
the rules don't follow; `carcolors/…_baselivery`; and a wheel's livery MatI, which now reads its decal but sits in
no zone, as the wheel's list has it.

### Green "CH_1" parts on the Trans Am: paint lists by place, and a lens with no light picture

**What the tester saw, 2026-12-08:** on the '77 Trans Am pack in game, the game's green stand-in picture with the
magenta letters "CH_1" on the wing's side marker, on the chrome round the nose emblem and on the frames of the two
lower bumper lamps. "Looked right" above was about the decals; this was noticed later.

**No picture was missing.** Every picture each of the pack's 310 MatIs names is in FH2's library or in the pack
(`scripts\pack_pics.py`), and the front parts' MatIs equal FH2's own car's parameter for parameter
(`scripts\mati_eff.py`, which reads a MatI as the game does: the shader's own values, then the material file's,
then the MatI's). The green sheet is `defaultch1_diff`, the picture FH2's stripe and livery paints have until a car
fills them in.

**The cause is the carbin's paint lists.** The game paints a model's MatIs by their place in the model's list in
the carbin, and the place is the MatI's place in the file, not its Id: FH2's own Trans Am has its MatI Ids out of
file order in 27 of its 35 painted models, and nine car paints there would have no zone if the list went by Id
(`scripts\place_vs_id.py`). A zone's paint replaces the material of the MatI at that place.

A pack built on the base car's carbin kept the base car's lists. `paint_lists()` rewrote a list only for a model with
a stripe or a second colour, and then it kept, for every other MatI, *the zone the base list had at that place*. A
made model has FH5's MatIs, which are not the base car's and are in another order, so a zone landed on whatever sat
there:

| Model | Place | FH2's own list there | The pack's MatI there | Seen as |
|---|---|---|---|---|
| `fendersEmblem_a` | 4 | `carpaint_texture`, zone 2 | `gls_patternch1_004\|fendersidemarkers_a`, the side marker's lens | the green lens |
| `bumperFBadge_a` | 6 | `carpaint_livery\|bumperFEmblem_a`, zone 2 | `chrome` (the mesh shared by the badge's surround and both lower lamps' frames) | the green chrome |

Zone 2 is the stripes' zone, so the lens and the chrome were drawn with the chosen colour's stripe paint, whose own
pictures are the stand-in. FH5's own carbin gives both MatIs no zone.

**How wide.** `scripts\zone_check.py` sets every zone in a built pack's carbin beside the MatI at its place. Of the
23 FH5 cars in `fix5b\work`, 19 had a body or stripe zone on a material that is not a paint, 79 places in all, and 39
more zones lay past a model's last MatI. Many of those are on small parts in the body colour's zone (a door handle's
chrome, a mirror's glass, a lamp's backing), where the body paint replaced the part's own material. In both games'
own cars a zone on something that is not a paint is nearly always the glass's (zone 128) or a second colour that is
carbon fibre (`scripts\zone_survey.py`, `zone_odd.py`): FH5's own Trans Am has two such places, both a tail lamp's
radiosity paint.

**The fix** is in `paint_lists()` in `fh6_car.py`: every model made of the other game's gets its list from its own
MatIs in file order, each with the zone the other game's carbin gives a MatI *of that name* in the models it is made
of, as `own_carbin()` and `kit_carbin()` already do; stripes and second colours by the car's table as before. The
one car paint MatI, which `fh6_model` puts at the base part's car paint's place under its name, keeps the base
list's zone at its place when its name has none, or else takes the model's most used body zone. A model the other
game's carbin has no list for keeps the base list's zones by name. The build's log names every place that changed.

**The headlamp glass is a second fault, the lamp rule's.** FH5's `gls_sealedbeam_048` is a lit glass
(`exterior_litglass/gls_ml_ch1_custom`) whose light map is `light_025_mask`, a 32 by 32 mask. FH2 has no picture of
that name or GUID, and `fh2_picture()` can't make one (it needs a stock FH2 picture of that kind and size to make it
on, and FH2 has none that small), so the made lens kept FH2's material's own light map, and that is
`defaultch1_lite`: the letters "CH_1" as the lens's light. Over the cars both games have, 14 of FH5's 837 lit lens
light maps can't be brought over (`scripts\lens_left.py`: seven are small pictures, 32 by 32 or 32 by 64, of a kind
and size FH2 has none of, and seven are not in FH5's own library), and 26 lit lens MatIs name no light map at all, as FH2's own of the same name mostly
don't either (`scripts\lens_lightmap.py`; those are left alone). `convert_lens()` in `fh5_materials.py` now gives a
lens FH2's plain white mask (`whitemask_mask`) where FH5's light map can't be made: the whole lens lights, as a
sealed beam does.

**Where it stands, 2026-12-08 19:42.** Both fixes were made and tried in a copy of the tools (`..\pass7\tools`,
with `..\pass7\base` the tools as they were when it was made) and are in the real `tools` folder since 19:42:
`fh6_car.py` and `fh5_materials.py`, put in with `put_tools.py` (the real files were still the base copy's; the
files before are `fh6_car.py.before-20261208-paint-lists-by-name` and
`fh5_materials.py.before-20261208-paint-lists-by-name`). `paint_lists()` is the only function of `fh6_car.py` that
changed. It runs for every car built on a base car's carbin, FH6's and Forza Motorsport's included, and none of
those has been built with it: only the three FH5 cars below.

- *The paint lists, proven on the Trans Am.* Built again with the paint fix alone
  (`..\pass7\work\PON_FirebirdTransAm_77--fh5\build-20261208-184957`, no failures), its carbin set beside the old
  build's (`scripts\list_diff.py`, `..\pass7\firebird-list-diff.txt`): of 85 made models two lists changed, at
  exactly the two places above (the lens and the chrome, zone 2 to none), every other zone is where it was (14 body,
  18 stripe, one second colour, three bonnet, two mirror, nine glass, all on a paint or on glass), and each list now
  names its model's own MatIs (nine did not before).
- *Both fixes, on the Trans Am* (`build-20261208-185937`, no failures): the same two places and no others; no zone
  is on a material that is not a paint or glass (`zone_check.py`: 38 on a paint, nine on glass); and the report has
  the headlamp lens as "light map FH2's plain white, the whole lens lit (FH5's can't be made)", with no lit glass
  left reading the stand-in (`mati_eff.py`, `..\pass7\firebird-eff-new.txt`).
- *The Rebel '70, on FH2's own Rebel* (`..\pass7\rebel-list-diff.txt`, no failures): three places changed, each now
  as FH5's own list has it: a wing's gunmetal out of the second colour's zone, the bonnet's chrome out of the
  stripes' zone, and the door part's car paint, which had no zone, in the body's. Its livery MatIs keep the zones
  FH5 gives them by name.
- *The Racing Puma, on the Civic Type R* (`..\pass7\puma-list-diff.txt`, no failures): 16 of 80 made models changed,
  and 56 of the old lists did not name their model's MatIs. Body and mirror zones came off a key hole, a lamp bulb,
  the back-facing shells and a black plastic; four car paints that had no zone have the body's or the bonnet's; the
  glass's tint zone moved from the black surround to the glass itself in four models. Two things are FH5's own
  choice and were checked against its lists: the Puma's windscreen has no tint zone, and its door sill has a MatI
  named `carPaint` on rubber trim in the body's zone.
- *Not built:* the Range Rover SVR; its build was stopped when a game was started at 19:38.
- *Put in* ("Yes, put it in", for the paint fix in `fh6_car.py`).
- *The other packs built before this have the fault still:* 19 of the 23 in `..\fix5b\work`, and any FH5, FH6 or
  Motorsport car built on a base car's carbin before 19:42 may. A pack needs building again to lose it.
- *Installed, 2026-12-08 19:49:* the Trans Am with both fixes is in `fh2-cars\pontiac-t-a-77-fh5` of a test install,
  all 425 files as in test drop `CarPack-pontiac-t-a-77-fh5-0.1-paint-lists`
  (its `INSTALLED.txt` has the saves backups and where the pack before it went).
- *Not seen in game yet.* Whether the lens, the chrome and the lit headlamp now look right is the game's to show.
- A note in passing: the model's body now carries three number plate MatIs (`US_Plate_...`) that the build of
  2026-12-06 did not have, from other work on the tools since; they sit after FH5's own and have no zone.

## The number plate

Added on 2026-12-07, offline only: no converted FH5 plate has been seen in the game.

What FH5 has (all 933 car zips read, `fh5platetally.py` in the sweep's scratch folder):

- **A plate model of the car's own**, as in FH6 (fh6-to-fh2.md 3.14), in `scene\Exterior\plate` or `Plates`:
  `plateUS_a` in 463 zips and `plateEU_a` in 355, each with kit letters (`_b` to `_k`) on some; a few have a front
  plate (`fplateEU_a`, `fplateUS_a`), a third kind (`plateUSHW_a`), a bracket or a maker's own plate
  (`platemanu_a`, on ordinary materials). 859 of the zips have one.
- **Its materials** are in the library's `plates/` folder, and no MatI sets anything of its own. The face is
  `plateuk_base` or `plateus_base` (shader `retro_licenseplate_base`), the characters `plateuk_atlas` or
  `plateus_atlas` (`retro_licenseplate_atlas`): FH6's two plate shaders, with FH5's parameter names
  (`DiffuseA_Texture`, `Normal_Texture`, `CH1Mask_Texture`). A few plates name others (`plate_atlas`,
  `plate_atlas_he`, `plateeu_base_he`, `plateus_base_he`, `plate_base`, the `_front` ones), some on
  `licenseplate_atlas` or with the face on `badge_clc_diffusemetallerpch1masknorm`, which names a metal mask where
  the others name the characters' shapes. There is also a shadow (`plateuk_shadow`, `plateus_shadow`: a soft dark
  blend under the plate) and two screws (`screw_015_metal`, on `ch1diffnormglossalphaemissive`).
- **Its pictures:** the UK plate's face is the yellow plate with a blue HZN strip (`plate_eu1_base_diff`,
  1024 x 256), the US plate's the white HZN MEX plate (`plate_mx1_base_diff`, 512 x 256). Every character sheet
  (`plate_eu1_atlas_diff`, `plate_mx1_atlas_diff`, `eu2`, `us1`, the `_front` ones) is 8 x 8 cells laid out alike:
  `01234567`, `89`, `ABCDEFGH`, `IJKLMNOP`, `QRSTUVWX`, `YZ:;.,()`, then three pairs of small crests. No hyphen
  and no kana. A picture's alpha is not a shape here (the UK face's is 0.87 on average, the character sheet's
  nearly all 0): only the mask cuts.
- **The text isn't in the model**, as in FH6: eight character pieces all read the first cell. They aren't plain
  quads (four or six vertices each) nor evenly set (the UK plate's first five are 50 mm apart, then 42 and 48), so
  the game places them as it draws.

What the converter does, for an FH5 car (`--game fh5`):

- **The plate's models are in the plan** like FH6's (`fh6_car.plates_on()`), merged or on their own as the carbin
  mode has it.
- **The face and the characters are made as FH6's plate's are** (`fh6_badges.fh5_plate()` reads the MatI,
  `convert_badge()` makes it): a copy of a stock emblem MatI naming FH5's own pictures, converted into the pack,
  the characters cut out by their mask. The US plate's characters name the face's relief picture, which is laid
  out for the face and is left out. The gloss is the same flat 0.65.
- **The screws are FH5's own** (`fh5_badges.convert_badge()`, as a brake emblem is: their shader is FH2's too).
- **The shadow is not drawn.** FH2's emblem MatIs cut a shape out; they can't draw a soft dark blend.
- **The text is written the same way** (`fh6_model.plate_text()`, last of all, changeable afterwards:
  `fh6_plate.py`), from FH5's own table of characters (`PLATE_ROWS5`; a converted sheet's name tells which game's
  it is), and the characters are set at an even pitch over the span the model's places take (`plate_even()`),
  along the line the places themselves make. The EU plate is curved (its middle places 4 mm nearer than its ends):
  set on a straight line from the first place to the last, as they were before 2026-12-09, the middle characters
  sank into the plate, and only the end ones showed (89 of FH5's 838 plated cars; a Jaguar F-Type '15 build of
  Motorsport's too). Flat plates are set as before (all 650 of FH6's laid out exactly the same).
  A hyphen or a kana in the text is left blank on an FH5 plate, with a line in the log.
- **The page draws it** from FH5's files, as it draws FH6's (`fh6_plate.preview()`), from the side the
  characters are of the face under each one (`_view()`): by the meshes' mean places, the curved plates of the Audi
  RS2 '95 and RS3 '11 were drawn from behind.

Checked on 2026-12-07, offline: the Focus RS '17 (UK plate) and the Mustang GT500 '20 (US plate) with
`--carbin fh6 --skeleton fh6`, and the McLaren 650S Spider (UK plate, the base car's carbin, converted from the
page's Horizon 5 tab), each whole with 0 problems from `fh2_contract.py`. Drawn from the packs' own files
(`platerender.py`), the UK plates read HORIZON and MCL 650S on the yellow face with the blue HZN strip, and the US
plate HORIZON on the white HZN MEX face; the 650S's plate is part of `body_a`. The Focus was given `AB12-CD;`
afterwards (`fh6_car.py plate`; the hyphen left blank) and the 650S `FH5 UK` from the page's **Change plate**, each
pack made again and checked with 0 problems. They were built with a trial copy of the tools before the rules went
into `tools\`.

Not done:

- **The shadow** under the plate, and the lamp lighting the plate (as for FH6).
- **The less common plates** (`plateUSHW_a`, the `_he` and `_front` materials, a face on a badge shader) go by the
  same rule, and all their character sheets were looked at, but no car with one was built.
- **An eight-character text reaches the UK plate's right-hand screw**, as the model's eighth place does.

Forza Motorsport cars' plates followed later the same day (forza-motorsport.md, "The number plate"). Two
things in the shared rule changed with them: `plate_text()` writes each vertex once and lays every LOD out from
the model's buffers as they were, and `fh6_car.py plate` takes the build's game from its `pack.ini` (it took FH6
and stopped on an FH5 car FH6 hasn't got). The Focus RS build's plate models are the same bytes with them.

## Textures

`swatchbin.fh6_header()` and `fh6_elements()` read every texture, with no change (`scripts\textures_all.py`):

| | Textures | Read | Data exactly their mips |
|---|---|---|---|
| The 933 car zips | 64,642 | 64,642 | 64,642 |
| `Textures.zip` | 30,324 | 30,324 | 30,315 |
| `Textures_pri_44.zip` | 2,390 | 2,390 | 2,388 |
| `Textures_pri_301.zip` | 555 | 555 | 555 |

In the cars: BC7 25,471, BC4 16,321, R8 11,839, RGBA8 4,423, BC5 3,313, BC1 2,133, RGBA16F 932, and a few BC3,
signed BC4 and BC5, and BC2. The library also has 11 BC6H.

`decode_fh6_image()` was run on all the textures of six cars (117 for the 918, then 141, 85, 45, 60 and 24), and a
badge and the 918's thumbnail were looked at as pictures. `swatchbin.fh6_thumbnail(<FH5 Content>, 2290)` finds the
918's thumbnail (1340 x 752).

## Colours

`fh6_colours.read_colors()` reads the ManufacturerColors.bin of 932 cars of 932 (`PG_CarnivalFloatPlayer_20` has
none): 5,291 colours with 8,949 entries. It is MNCL 1.1, as Forza Motorsport's, and its selectors are numbers as
FH2's are (29 on 5,279 colours; 665 are above 0xFFFF, which FH2's 16-bit selector cannot hold).

Where the paints are: `carcolors` 4,461 entries, `carcolors_pbc` 2,677, `exterior_misc` 624, the car's own files in
its zip 385. They name 2,098 different library paints, of which 802 are in FH2's library at the same path.

Against FH2's own file for the 237 cars in both games: 227 have the same number of colours; of 1,695 colours paired
by place, 1,666 have the same selectors, 866 the same preview colours and 722 the same paint file names.

What does not work yet:

- `fh6_colors_to_fh2()` refused anything below MNCL 2.0 at the first look ("not an FH6 (MNCL 2.0) file"). Later
  on 2026-12-04 it was given an MNCL 1.1 rule for Forza Motorsport (the selectors are FH2's bits already; those
  past FH2's 16 are dropped), and that rule takes FH5's file too: a build of FH5's 918 now makes its 12 factory
  colours ("An FH5 car through `fh6_car.py`", above).
- FH5's paint materials are drawn by FH2's shader (`carpaint_standard`) with FH2's parameter hashes, but in the
  `03 01` record, so none of the 802 is byte for byte FH2's, and `fh2_material_params()` fails on them (KeyError).
  Re-encoding the record is what is needed, not a conversion of the paint as FH6's needs.

### The colours of every car FH5 and FH6 share, through the tool's rule

Checked on 2026-12-04 night (`scripts\colours_all.py`, results in `out\colours_all.txt` and one line for each
entry that stands out in `out\colours_all.csv`). The script does what `fh6_car.py`'s `colours()` does
(`fh6_colors_to_fh2()` with `local_paint_map()` and FH2's 1,028 library paints) for each of the 535 cars, without
building them, and then reads FH5's own material for every paint it was asked about.

**The file converts everywhere.** All 535 files convert and all 3,225 colours come out (one car has more than
28, which the tool cuts to 28). Of 5,450 paint entries, 339 are dropped, every one because it paints a zone FH2
has no bit for (0x100000 on 91, 0x200000 on 51, 0x40000 on 49, and six others). 5,111 are kept.

**Which paint each entry gets is the weak part.** The rule was made for FH6: a library paint of the same preview
colour, else a paint of the pack's own from a stock paint of the kind its file name says, and metallic when the
name says nothing. For FH5's 5,111 entries that gives 2,113 library paints by colour, 1,185 metallics for want of
a word, 947 metallics, 499 solids, 254 pearls and 65 mattes by name, and 48 non-paints by name. Set against what
FH5's own files say:

- **Solid and flaked mixed up on 733 entries of 247 cars.** 3,209 entries name a `carpaint_standard` paint, whose
  values are FH2's own kind. Taking a paint as solid when its FlakeAmount is 0.1 or less (the line the tool's own
  stock paints were sorted by), 2,475 get a paint of the same class and 733 do not: 625 solids get a flaked paint
  (452 of them the metallic given for want of a word, 170 a library paint of the same colour) and 108 flaked
  paints get a solid one (a library paint of the same colour). 222 of the 733 are on the body, 408 on stripes
  and 103 on a second or third colour.
- **268 entries on 66 cars are not paints at all and get a paint.** Carbon fibre is most of them (about 125:
  `exterior_misc/carbonfiber_005` and its kin), then plastic (about 28), windscreen banners (12) and stickers. 19
  entries on 4 cars are `carliveries/nostripe`, FH5's "no stripes", which comes out as a painted stripe. The tool
  knows these materials by FH6's file names (`nodraw`, `carbonfiber`, `plastic`), and FH5's are named otherwise.
- **FH2 often has the very file FH5 names, and it is not used.** For 2,281 entries FH2's library has a file at
  FH5's path. The tool gives that file for 1,307 (the colour match happens to find it) and something else for
  974: another library paint of the same colour for 500, a paint of the pack's own for 447.
- **1,540 entries name a `carpaint_pbc` paint,** FH5's newer paint shader, which FH2 hasn't got. It sets a colour,
  a flake colour, FlakeAmount and FlakeGloss. These go by colour and name like the rest; they were not compared.
- **The preview colour is not always the paint's colour:** it is FH5's PaintColor (to 0.01) for 1,982 of the
  3,209 and off by more than 0.1 for 884. FH2's own files are the same way (1,867 of 2,926), so a paint made
  from the preview colour alone is a guess for about a third.

**Against FH2's own file,** for the 172 cars all three games have: 166 have FH2's number of colours and 1,222 of
1,234 colours have its selectors. Of 1,751 entries paired by selector, the tool gives FH2's own paint file for
581. FH5 names FH2's own file for 804 of them, so taking FH2's file wherever FH5 names one FH2 has would give
FH2's own for 965 (the 804, and 161 more the colour match finds). Where the preview colour is FH2's (1,093), the
paint given is solid where FH2's is flaked, or the other way, for 192.

### The paint rule for an FH5 car

Written the same night: `tools\fh5_colours.py` (`paint_map()`), which `fh6_car.py` uses for an FH5 car in place
of FH6's rule (`paint_map()` in its `Build`). An FH6 car's colours are made exactly as before.

1. **FH2's library has the path FH5 names:** that file.
2. **A material that is not a paint** (by its shader, read from FH5's file): FH2's "no stripes" for a `nodraw`
   one, else the FH2 material the FH5 material map gives the same material on a model
   (`exterior_misc/carbonfiber_005` to `basematerials/carbonfiber_005`, as FH2's own files have it).
3. **A `carpaint_standard` paint FH2 hasn't got:** a paint of the pack's own with FH5's own values, re-encoded
   from the `03 01` record. No kind is guessed. A paint that reads a colour picture (FH5's livery paints,
   `exterior_misc/carpaint_livery` first) gets FH2's `basematerials/carpaint_livery`, which FH2's own files name
   for 42 of the 47 such entries that name a library file.
4. **Any other paint** (`carpaint_pbc`): FH6's rule, with the kind from the file's own FlakeAmount where its name
   has no word for one.

**FH5's values are FH2's, but for the flake gloss.** `scripts\paint_pairs.py` set the 922 library paints both
games have at the same path on `carpaint_standard` side by side. The colour is the same in 909 of 913,
FlakeAmount in 918 of 922, BaseCoatScalar in 919 of 922 and FlakeNormalIntensity in 453 of 455. FlakeGloss
differs in 673 of 739, and always the same way: FH5's is the cube root of FH2's (0.5 for 0.125, 0.5593 for 0.175,
0.6502 for 0.275, 0.6694 for 0.3, 0.7368 for 0.4). So the rule cubes FlakeGloss and copies the rest. It writes
only what FH5's file sets, as FH2's own files leave the rest to the shader. PaintType is copied as it is; it
differs in 31 of 140 (0.431 where FH2 has 0.3654 in 27) and what it does was not found out.

**The same check with the new rule** (`out\colours_new.txt`):

| | FH6's rule | FH5's rule |
|---|---|---|
| FH2's own file given, of the 2,281 entries that name a path FH2 has | 1,307 | 2,281 |
| `carpaint_standard` entries given a paint of the other class (solid or flaked) | 733 | 9 |
| Entries that are not paints, given a paint | 268 | 105 |
| Of 1,751 entries paired with FH2's own file (172 cars): FH2's own paint file given | 581 | 938 |
| Of those with FH2's preview colour: solid where FH2's is flaked, or the other way | 192 | 33 |

What each of the 5,111 entries gets now: FH2's file at FH5's path 2,281; a paint with FH5's own values 574;
FH2's livery material 352; FH2's material for a non-paint 141, and 48 more by name; and by FH6's rule 1,715
(`carpaint_pbc` paints for the most part: 91 a library paint of the same colour, 1,440 a stock paint of the kind
their name says, 143 of the kind their FlakeAmount says, 27 metallic for want of either, 14 that read a picture
that is not a livery's).

- **The paints made read back right:** every one of the 574 is read by FH2's own reader with FH5's values in it,
  and the same holds for all 723 library paints of the kind (`scripts\paint_back.py`). The writer builds FH2's
  own 1,033 library paints back byte for byte from their records.
- **Of the 105 non-paints still given a paint,** 56 are files that name no shader (paints by their names, such
  as `porsche/agategrey_met_por`), so about 49 are left: windscreen banners (12), stickers and liveries on other
  shaders, and a few carbon kinds the map hasn't got (`carcolors/blackcarbonfiber`). The build's report names
  each one.
- **FH6 is unchanged:** all 705 FH6 cars' colours come out the same file, the same paints of the pack's own and
  the same report with `fh6_colours.py` before and after (`scripts\colours_fh6_same.py`).
- **In the car tool:** FH5's 918 built with the hook has the same 12 colours, and two of its paints change:
  Racing Yellow and White, `carpaint_pbc` paints whose names have no word for a kind and whose FlakeAmount is 0,
  are made from the solid stock paint, where they were metallic before (`scripts\pack_colours.py`). FH6's 918
  built with the same tools has its 13 colour files byte for byte as in the build before the change.
- **FH5's 2013 Viper, built with the files now in `tools\`:** all made, 0 problems, 16 colours with 32 entries,
  every one FH2's library paint at the path FH5's file names (26 paints and 6 `carliveries\nostripe`), and no
  paint of the pack's own, where FH6's rule gave its "no stripes" entries a paint. Beside FH2's own Viper
  (`scripts\pack_vs_fh2.py`): all 32 preview colours the same and 29 of 32 paths the same. The other three are
  the white stripe and body, where FH5's file names `carcolors\white` and FH2's names
  `carcolors\brightwhiteviper` (`scripts\car_colour_paths.py`); the pack follows FH5's file.
- **A car with paints made from FH5's own values, built: FH5's 1988 BMW M5** (`BMW_M5E28_88`, 5 December, with
  a copy of `tools\` as it was that morning, `..\tools14`). Neither the 918 (all `carpaint_pbc`) nor the Viper
  (all by path) has such a paint; 347 FH5 cars have at least one (`scripts\own_value_cars.py`,
  `..\out\own_value_cars.txt`), 52 of them cars FH2 has too. The M5: all made, 0 problems, 13 colours; 2 are
  FH2 library paints by path, 2 are `carpaint_pbc` and go by FH6's rule, and 9 are paints the pack made with
  FH5's own values. Read back from the pack (`scripts\pack_own_values.py`, `..\out\pack_own_values-m5e28.txt`):
  all 9 are FH2's `carpaint_standard`, FH2's reader takes them, and each has exactly the numbers FH5's file
  sets, FlakeGloss cubed.
- **And they are FH2's own paints.** FH2 keeps these nine in its own M5's zip, under the same names. Number for
  number the pack's paints equal them: the colour, FlakeAmount, BaseCoatScalar, FlakeNormalIntensity and the
  base colour are the same, FlakeGloss is the same to 0.0001 (0.5593 cubed is 0.175, 0.6036 cubed 0.2199 beside
  FH2's 0.22, 0.6694 cubed 0.3), and FH2's own sets no number the pack's has not. So the cube holds for a car's
  own paints as it does for the library's. The pack's colour file names the same path as FH2's own for 10 of 13
  entries (`scripts\pack_vs_fh2.py`); the other three are FH5's choices (Rosso Corsa for FH2's Alfa Red, and the
  two `carpaint_pbc` paints, a black and a white FH2 has under other names and other preview colours).
- **Not known:** how `carpaint_pbc` values should be carried (FH2 has no such shader; those paints still go by
  preview colour and kind). Whether 0.1 is the right line for a pbc paint's FlakeAmount could not be measured:
  only 5 pbc entries have an FH2 paint of the same colour beside them (`scripts\colour_pbc.py`), because pbc is
  on the cars FH2 hasn't got. Guards Red on the 918 stays metallic by it. And nothing here has been in game.

## Skeleton, animations, lights and collision

- **Skeleton.** All 933 skeleton `.gr2` files are packed with Granny's compression 4 (BitKnit), which
  `tools/granny` refuses ("section 0: compression 4 not supported"; it reads stored and Oodle1). The bones are also
  in `scene\<car>_skeleton.modelbin`, which `fh6_model.read_skel()` reads: 52 for the 918 (FH2's own has 54).
  Over the 237 cars in both games, FH5's skeletons have 11,707 bones and FH2's 8,244, and 8,165 are in both: FH5
  has nearly all of FH2's bones and adds `anchor_lefthand`, `anchor_righthand`, `anchor_butt`, the pedals
  (`boneBrake`, `boneGas`, `boneClutch`) and the mirrors. Against FH6 (535 cars) only 7 have the same bones: FH6
  adds `steering_ik_*` bones on 528.
- **Animations.** All 11,916 `.gr2` files are Granny file format 7, 64-bit little-endian. The 10,983 animation
  files are stored, not packed, and open with `tools/granny` (the 918: 14 of 14, CRC right). 12 of the 918's 14
  have FH2's names; none is byte for byte FH2's. Whether FH2 plays them as they are was not tried.
- **State machine (`.gsf`).** 262 cars' files start with the 64-bit Granny magic and open with `tools/granny`, as
  all 354 of FH2's do. 671 start with another (`29 de 6c c0 ba a4 53 2b`) and do not; not looked into.
- **Lights.** `fh6_lights.parse_lights()` and `parse_presets()` read `Lights.bin` and `LightPresets.bin` of all
  933 cars, and `build_lights()` and `build_presets()` give each back byte for byte. Converting them was not
  tried: the tables it uses pair FH6's presets with FH2's.
- **Collision.** `physicsdefinition.bin` is version 30 in all 933, which `fh6_physics.parse()` refused at the
  first look (it took 20 and 31). The layout is FH6's: with the version word alone changed to 31 in a copy, 932
  of 933 parsed, and `fh6_physics_to_fh2()` then gave FH2's own file byte for byte for 154 of 236 cars the games
  share (for FH6 it is 114 of 177). So that tool needed only to accept 30.

  **It does now** (2026-12-04 night, `V_FH5 = 30`): version 30 is parsed, converted and written back as FH6's
  layout with its own version word. Over all 933 files (`scripts\physics30.py`): 932 parse as they are and are
  built back byte for byte from what was parsed, every point has FH6's 0.0001 for w and every shape FH6's 0x800
  flag, and 79 have a hull map. All 932 convert, each result reads back as FH2's version 20 and is the bytes the
  tool gave before for the same file with its version word changed. For the 236 cars FH2 has too, 154 results
  are FH2's own file byte for byte; 79 of the other 82 have the same number of hulls with the same flags (hulls
  made again for the same body, as FH6's are). The one file that does not parse is `nul_car_00`, the game's
  empty car (a word in its shape header is not 0). FH6's 705 files and FH2's 354 parse and convert exactly as
  before the change. Forza Motorsport's files were not run again; the lines that read them are untouched.
- **The rest.** `Locators.xml` is byte for byte FH6's for 271 of 535 cars and FH2's for 131 of 237. The `.avpins`
  file is FH6's for 438 of 528. `aovolumetexture.bin` is the same kind as FH6's (`AOVT` 3, in all 933).

## Database, names and sounds

- **Database.** `media\stripped\gamedbRC.slt` is 20,187,588 bytes and encrypted (8.000 bits a byte, no SQLite
  header), and there is no `.sqlite` or other copy anywhere under `Content`. So the tables `tools/fh6specs.py`
  reads (Data_Car, Data_CarBody, Data_Motor, the List_Upgrade tables, List_TorqueCurve, CarPartPositions and the
  rest) could not be checked. FH6's file is the same kind, and its decrypted copy was made outside this repo; the
  same would have to be done for FH5's. Until then FH6's rows serve the 535 cars both have (same Ids) and FH2's
  own the 237 it has; 333 of FH5's cars are in neither.

  **A decrypted copy is there now** (2026-12-05): `media\stripped\gamedbRC.decrypted.sqlite` in FH5's Content
  folder, 20,148,224 bytes. It opens read-only, its integrity check passes, and it has 234 tables: `Data_Car`
  933 rows (933 media names, 151 columns), `Data_CarBody` 1,047, `Data_Engine` 899, `List_UpgradeEngine` 3,241,
  `List_TorqueCurve` 2,361, `CarPartPositions` 3,396, `Data_Motor` 46. It is read now: "FH5's database beside
  FH6's", below.
- **Names.** `fh6_car.fh6_names()` gets no names from FH5's `Data_Car.str`: it is version 4 of the container
  (FH6's is 8), in UTF-16, and has no UTF-8 `IDS_` key names in it. It is Forza Motorsport's container: a
  0x98-byte head with the record count at 0x94 (1,866, two for each car), key and offset records, the texts in
  UTF-16, then the keys' names (`IDS_DisplayName_<Id>`, `IDS_ModelShort_<Id>`) in UTF-16 too. The reader written
  for Motorsport (`fm_db.read_names()`) reads it as it is: a display name and a short name for each of the 933
  cars.
- **Engine sounds.** The same modular system as FH6's, with the same XML elements. 555 cars have an Engine.xml in
  both games (none byte for byte the same); 910 of FH5's 933 cars have one (the rest are traffic cars and
  `nul_car_00`). FH5 has 1,878 sound sets and FH6 1,110; 680 share a name, one is the same size. FH5's cars name
  1,489 sets, 1,386 of them present. The sets are encrypted zips, as FH6's are, and the FMOD banks are an older
  format version (135; FH6's 146).

### FH5's database beside FH6's

Added on 2026-12-05 (item 10 of the list at the end), once the decrypted copy was there. With it `--game fh5`
makes any of FH5's 933 cars; before, only the 535 FH6 has too.

**FH5's database is FH6's layout** (`scripts\db_compare.py`, `..\out\db_compare.txt`):

- 198 of its 234 tables have FH6's names (FH6 has 207), and 184 of those have exactly FH6's columns. In the
  tables a car's rows are in, FH6 has four columns FH5 hasn't: `Data_Engine`'s two backfire scalars,
  `List_UpgradeDrivetrainTransmission.RequiresClutchWhenShifting` and `List_LiveryMaterials.Compatibility`.
- The 535 cars both games have carry the same Id, and no Id is another car's in the other game. Each of them
  hangs on the same keys in both: its body (535 of 535), its stock engine (520 of 520; the other 15 are
  electric) and its drivetrain (535 of 535).
- All 398 cars only FH5 has have a row and a zip. 65 of them are in FH2 already.
- For the cars both have, FH5's stock rows are nearly FH6's: 97.9 % of the 122,855 values the importer takes are
  the same within 1 %, and 142 cars have every one the same (`scripts\shared_rows.py`). What differs is mostly
  the simulated figures (lateral g, braking distances, times) and the downforce numbers.

**How it is read.** That is what Forza Motorsport's database is to FH6's, only nearer, and Motorsport's was wired
in the same week by a database made in the work folder: a copy of FH6's with the other game's rows added beside
FH6's own, read in FH6's place (`fm_db.py`). FH5 goes the same way, by the same code. A new file,
`tools\fh5_db.py`, finds the decrypted database (`media\stripped\gamedbRC.decrypted.sqlite` in FH5's Content
folder, or the file the environment's `FH5_DB` names), reads FH5's names, and has `fm_db.build()` write
`<work>\sources\game-fh5\fh5-beside-fh6.sqlite`. `use_game()` in `fh6_car.py` points every reader at it. It is
made again only when one of the three databases it is made from changes, and takes about 15 seconds. Neither
game's file is written to.

- **A car both games have keeps FH6's rows**, so it is made exactly as before. All 207 of FH6's tables are in
  the new database with no row changed or gone.
- **A car only FH5 has gets FH5's rows:** 55,263 rows in 63 tables for the 398 cars. Nearly every column is
  copied as it is, because the two games give the cars they share the same value. Fifteen are not: the
  performance index and two ratings go by a straight line fitted over the shared cars, and twelve numbers of
  the stock rows (the simulated times, grip and braking, the dampers' lowest rates, the centre of mass's height)
  by FH5's own ratio to FH2 over the 237 cars those two share, each a factor within 3 % of 1. The four columns
  only FH6 has get FH6's most common value.
- **Its name** is FH5's own, from FH5's string table. **Its picture** is FH5's own too: FH5 keeps thumbnails
  where FH6 does and in the same form (`RC<n>HiRes.zip`, 1340 x 752), and 397 of the 398 cars have one (the one
  without is a traffic flatbed truck). An FH5 car FH6 has too now takes FH5's picture as well, since it is a
  picture of that very car.
- **Its engine sound is an FH2 engine's,** the one most like it, as for a Motorsport car FH6 hasn't got. FH5 has
  an Engine.xml for these cars, and 680 of FH5's sound sets share a name with one of FH6's, so some of them
  could perhaps have a granular sound made from sets already decoded; that was not looked into.

**How right the rows come out** (`scripts\db_bridge_check.py`, `..\out\db_bridge_check.txt`). The 65 cars only
FH5 has that FH2 has too give an answer to measure against: FH2's own stock rows. Beside them, the 178 cars FH6
and FH2 both have, which is what the importer was tuned on.

| | The cars FH6 has (178) | The cars only FH5 has (65) |
|---|---|---|
| Copied columns (171): values that are FH2's own | 93.4 % of 32,930 | 94.3 % of 12,025 |
| Front spring rate: median error left | 12.7 % | 12.7 % |
| Rear spring rate | 9.2 % | 12.7 % |
| Front damper bump and rebound (default) | 18.5 % and 17.9 % | 19.3 % and 21.4 % |
| Front and rear anti-roll bar (default) | 23.5 % and 26.7 % | 27.3 % and 31.0 % |
| Simulated 0-60 time and lateral g at 60 mph | 5.0 % and 3.1 % | 3.6 % and 3.0 % |
| Driveline inertia | 0.2 % | 0.2 % |

So a car only FH5 has comes as near FH2's own numbers as a car FH6 has. Two copied columns are more than ten
points behind (the gear shift time, 33.8 % against 46.1 %, and the clutch-out time, 67.7 % against 78.7 %); none
of the others is.

**What was run** (scratch copies of the tools; nothing installed, nothing in game). Other work changed
`fh6_car.py` and `fm_db.py` while this was being checked, so the checks were run twice: on the first copy
(`..\tools18`) and again on a copy of the newest files with the change put on them (`..\tools19`), which is what
went into `tools\`. The numbers above came out the same both times.

- `list --game fh5` gives 933 cars with their names (535 before).
- The M5 both games have (`plan BMW_M5E28_88 --game fh5`) plans as before; the one line that differs is the
  note that says where its name, rows and picture are from.
- **A car FH6 hasn't got, built whole:** the 2018 Bugatti Chiron (`make BUG_Chiron_17 --game fh5 --base
  BUG_VeyronSS_11`). The build ends "all made" and the pack check finds 0 problems; the pack is 31 MB. Its name
  ("Bugatti Chiron '18"), year and price (2,400,000) are FH5's, its picture is FH5's, and its rows are FH5's on
  the Veyron's: 1,479 hp, 1,181 lb-ft, 1,995 kg, 0-60 in 2.4 s, class S2, a twin-turbo engine with FH5's own
  torque curve and boost, tyres 285 and 355 mm, FH5's body kits (a front bumper and a wing), FH5's cameras. Those
  are the real car's figures. 10 badges are FH5's own, the dials are FH5's, 334 lights on 4 lamp models, and the
  collision hull is FH5's (4.54 x 2.00 x 1.10 m). It has no engine sound of its own: the pack names the Veyron's.
- **The first try of that build stopped, for a reason that has nothing to do with FH5.** Left to choose, the tool
  took FH2's `LAM_DiabloSV_97` as the base, and the step that moves the base car's bones failed in the Granny
  writer (`granny\gr2write.py`: "object of type 'int' has no len()"). That one FH2 car's `skeleton.gr2` cannot
  be written back even unchanged; the other 353 FH2 cars' can. So any car, from any game, built on the Diablo SV
  stops there today. Not fixed here: it is the Granny writer's, and the way round is another base.

**What is not done.** A car only FH5 has gets no engine sound of its own (above). The upgrades of such a car go
through the importer's rules as an FH6 car's do, on FH5's rows; they were not measured apart from the stock rows.
And the 333 of these cars FH2 hasn't got have nothing of FH2's to measure against: the table above is the
evidence for them.

## How much work, against Forza Motorsport

About the same amount, but it sits in a different place.

Forza Motorsport's files needed readers (a zip method, a new carbin layout, the `__SLOD` models' places), and then
its materials came free, because its MatIs name FH6's `_fmnext` library and the map already covers that. FH5 is the
other way round: there is no reader to write (zips, carbin, models, textures, colours file, lights and the
collision file all read today, or with a one-line allowance), but its materials need their own map and their own
forms of every rule that knows a material by its FH6 path.

| | Forza Motorsport | FH5 |
|---|---|---|
| Zips | a reader (`fmzip.py`, done) | none needed |
| Carbin | a new layout to read (scene 10 and 11) | reads today; a small `fh5_to_fh2()` (done) |
| Models | read today | read today |
| `__SLOD` models | yes | yes (5,485 in 856 cars) |
| Materials | the FH6 map serves | a map of its own (0 of 3,410 names are in FH6's); a first one is made, above |
| Material-keyed rules (lamps, glass, plates, dials, paint) | FH6's serve | a rule of FH5's own for each (glass, plates, badges, lamps and dials done) |
| Colours | MNCL 1.1, numbers | MNCL 1.1, numbers: the same rule serves both (in `fh6_colours.py` now) |
| Skeleton and animations | Granny | Granny (the skeleton's `.gr2` packed; bones in a modelbin) |
| Database | encrypted, no copy | encrypted; a decrypted copy is read beside FH6's (`fh5_db.py`) |
| Cars FH6 hasn't got | 338 | 398, made on FH5's own rows |

Two things make FH5's material job smaller than it looks. A first map can be measured and not hand-made: the 237
cars FH5 shares with FH2 are the same meshes under both sets of names, and pairing them covers materials that are
96.4 % of FH5's use. And FH5's materials are FH2's descendants: nearly half of the MatIs are on shaders FH2 has,
with FH2's parameter hashes, so more of each material's own values can be kept than from FH6.

One thing makes it larger: a one-to-one map is not enough. FH5 merged FH2's finishes into single materials, so for
the materials that matter most (`exterior_plastic/plastic_smooth`, `interior_plastic/plastic`,
`exterior_metal/chrome`) the right FH2 material depends on the MatI's parameters, not only its name. Only 46.2 %
of MatIs are on a material that goes to one FH2 material four times in five. ("The finish rule", above, answers
this another way: the map's one stand-in is kept, and the part's own colour, gloss and metal colour are set on it.)

Work on either game pays for part of the other: the MNCL 1.1 colours rule, the route from Granny files, the
`__SLOD` plan and the database question are shared.

## What the importer would need

In order:

1. **A source switch for FH5's places.** Done: `--game fh5` ("An FH5 car through `fh6_car.py`", above), for the
   535 cars FH6 has too.
2. **`carbin.fh5_to_fh2()`**, and `convert` choosing it for model version 18. Done ("Making FH2's carbin from
   it", above), with `as_fh6()` for the car tool.
3. **An FH5 to FH2 material map.** The one-to-one map is made (above) and the converter reads it as it is; the
   importer needs a way to be given it for an FH5 car (`converter.ini` has one `map`). For the merged materials,
   a rule that takes the finish from the MatI's parameters: done for colour, gloss and a metal's colour ("The
   finish rule", above), which are set on the map's stand-in. Still to do: the parts that section lists as left.
4. **The `03 01` parameter record** read beside FH6's `03 04`, and written as FH2's `02 00` where the shader is
   FH2's.
5. **FH5 paths in the material-keyed rules** of `fh6_model.py` (15 lines) and `fh6_car.py` (52): lamps, glass,
   plates, dials, labels, paint. Done in `fh6_model.py` for glass and plates, and badges, emblems and brake
   emblems are made by `tools\fh5_badges.py`, which `fh6_car.py` calls for an FH5 model (above). Done since:
   the lamps' lights and the dials ("FH5's own lamps and dials", above). Still to do: lens patterns, switch
   labels, and a lamp's own light map (livery paint is done: "Livery paint").
6. **Colours from MNCL 1.1:** selectors kept (those above 0xFFFF dropped or mapped), paints by path where FH2 has
   them (802 of 2,098), the rest re-encoded from FH5's paint files. Shared with Forza Motorsport. The first half
   came with Forza Motorsport's rule: the file converts, and each colour gets a paint by its preview colour, as
   an FH6 car's does. Checked over all 535 cars ("Colours", above): every file converts, but with FH6's rule the
   paint was of the wrong class for 733 entries and 268 non-paints got a paint. Done since: FH5's own rule
   (`fh5_colours.py`: paints by path, non-paints by shader, FH5's own values), which brings those to 9 and 105.
   Still to do: `carpaint_pbc` paints' own values, and the non-paints the map hasn't got.
7. **Skeleton and clips from Granny files:** bones from `_skeleton.modelbin`, clips from the stored `.gr2` files;
   find out whether FH2 plays FH5's clips as they are, and what the 671 other `.gsf` files are.
8. **Collision:** let `fh6_physics.parse()` accept version 30. Done ("Skeleton, animations, lights and
   collision", above).
9. **Lights:** try `fh6_lights.convert_car()` on FH5's files; its preset tables are FH6's.
10. **Specs and names:** a decrypted copy of FH5's database, made as FH6's was, for the 333 cars neither FH6 nor
    FH2 has; a reader for version 4 of the string table. Before that, FH6's rows and names for the 535 shared cars.
    Done ("FH5's database beside FH6's", above): the 398 cars FH6 hasn't got are made on FH5's rows and names.
11. **`__SLOD` models,** by the plan made for Forza Motorsport.
12. **Engine sounds:** as FH6's, with the same encrypted sets.

Item 3's first half is done: the measured map. So is the part of item 5 that stopped models: with the glass,
plate, badge and brake emblem rules, 557 of 561 models of six cars convert (475 before), and the four left want a
stand-in each (two nav screens, a windscreen banner and one car's own dial). The badge call is in `fh6_car.py`
as well. Items 1 and 2 are done too, so a whole FH5 car builds into a pack that passes the pack check.

The collision hull (item 8) followed the same night, so the 918's build leaves no step as the base car's.

The paint rule for an FH5 car's factory colours (item 6) followed too.

The lamps' lights and the dials (the first two rules of item 5) followed on 2026-12-05.

The rule for the merged materials (the second half of item 3) followed that evening: "The finish rule", above.

What is next, smallest first: the rest of item 5 (lens patterns, then switch labels), and
what the finish rule leaves. The 398 cars FH6 hasn't got can be made since FH5's database went in (item 10);
what they still lack is an engine sound of their own (item 12).

None of this has been in game. What only the game can answer, when it is worth a test: whether the finishes
look right on the car, and whether FH2 plays FH5's animation clips.

### Changes to the shared tools on 2026-12-08, none of them tried with an FH5 car

Other work on FH6 cars changed tools an FH5 build runs through. Nothing below has been built or checked with
`--game fh5`; the first FH5 build after that date should be read with these in mind. The whole story of each is in
`docs\fh6-to-fh2.md` (6.4 and 7.3 for the upgrades, 5.6 for the shading maps).

- **Upgrades (`fh6specs.py`):** aspiration conversions, drivetrain swaps, gearboxes of nine or ten gears fitted to
  FH2's eight, the source game's race gearboxes by gear count, wheel spacers carried from the source game's
  `List_UpgradeCarBodyTrackSpacingFront` and `Rear`, and names for upgrades as text. Seen working in game on an FH6
  car. FH5's database has the same tables and columns (2,738 front rows, 2,774 rear; `List_UpgradeCarBody` 1,047
  rows for 933 cars), but that is all that was looked at. The check used for FH6 is
  `fh6-close\scripts\upgsql.py` (and `upgsql_all.sh`); it has never been run with `--game fh5`.
  Spacers and text names need a platform newer than 2.9.2; on 2.9.2 the pack still loads, without them.
- **Base cars whose bodywork's shading (AO) maps are in the game's shared library** (the R8, BRZ and GT86, NSX-R and
  WRX STI families): `fh6_car.settle_carbin()` now builds such a car by its own carbin and says so in the plan. An
  FH5 car builds on the base car's carbin by default too, so this changes FH5 builds on those bases.
- **Cars drawn by their own carbin that have other bodies** (108 of FH5's 933 carbins have one): `fh6_aos()` now
  reads the carbin with its bodies, so a widebody no longer borrows its stock sibling's map. Proven on one FH6 car,
  offline.
- **The converter page (`converter_page.py`):** the car list is no longer cut at 400 rows, which had cut FH5's list
  too. The FH5 tab was not opened in that test.

Scripts that show the shading faults without the game are in `fh6-close\scripts` (`aopaths.py`,
`aolibreaders.py`, `aolibcheck.py`, `aouvspan.py`, `aodump.py`). Each changed tool has a `.before-20261208-*` copy
beside it.

## Where the checks are

Scripts are in `fh5-probe\scripts` and their results in `..\out`; all read the game's files in
place and write only there. The main ones: `zips.py` (cars and zip methods), `survey.py` (every car's carbin,
colours and blob versions), `carbin_fh5.py`, `textures_all.py`, `mati.py`, `pair_fh2.py`, `shaders.py`,
`colours.py`, `against_fh2.py` (a converted model against FH2's own), `convert_all.py`, `coverage_map.py`,
`convert_map.py`, `standin_check.py` and `nodonor.py` (the map), `model_check.py` (a converted model's structure),
`badge_test.py`, `badge_wide.py`, `badge_gaps.py`, `dfpr.py` and `gloss_pairs.py` (badges, shader defaults and the
gloss scale), `run_rules.ps1`, `rules_check.py` and `changed_why.py` (the six cars with the rules), `run_fh6.ps1`
(FH6's 918 before and after), `apply_rules.py` (the change to `fh6_model.py`, as one step), `apply_car.py`,
`car_badges_test.py` and `car_badges_cmp.py` (the badge call in `fh6_car.py`), `granny.py`, `skel.py`,
`rest.py` (lights and the other top-level files), `physics.py` and `other.py` (libraries, sounds, database).

For the source switch and the carbin rule: `edit_carbin.py` and `edit_car.py` (the change to `carbin.py` and
`fh6_car.py`, each as pieces that must match exactly once, so it can be put again on a newer copy of the file),
`put_tools.py` (puts tested copies into `tools\` only if the real files are still the ones the copies were made
from, and keeps the files before), `paint_bits.py` (FH5's paint values against FH2's zone bits), `stock_ids.py`
(the stock part Ids), `plan_cmp.py` and `fh6_same.py` (FH6 cars planned and read by the tools before and after),
`run_builds9.ps1` and `run_watch.ps1` (the test builds; they stop if a game starts), `build_cmp.py` (two builds
file by file) and `pack_carbin.py` (a built pack's carbin against FH2's stock car). The copies of the tools the
builds ran are `..\tools9` and `..\tools10`, and the builds are under `..\work9`, `..\work9base` and `..\work10`.

For the collision hull: `edit_physics.py` (the change to `fh6_physics.py`, in the same exactly-once pieces),
`physics30.py` (every FH5, FH6 and FH2 file with the tool before and after; result in `..\out\physics30.txt`),
and the copy of the tools is `..\tools11`.

For the factory colours: `colours_all.py` (every shared car's colours through the tool's rule, against FH5's own
materials and FH2's own files; `..\out\colours_all.txt` and `colours_all.csv` with FH6's rule, `colours_new.txt`
and `colours_new.csv` with FH5's, which it runs when given the FH5 material map), `paint_pairs.py` (the paints
both libraries have, value by value), `paint_back.py` and `paint_left.py` (FH5's paints made FH2's and read back;
the ones left to FH6's rule), `colour_twins.py` (what FH2's own files name where FH5 names a non-paint or a
livery paint), `colour_pbc.py` (FH5's `carpaint_pbc` paints beside FH2's own), `colours_fh6_same.py` (FH6's
cars before and after), `pack_colours.py` (a built pack's colours and its own paints, entry by entry),
`pack_vs_fh2.py` (a built pack's colours beside FH2's own file for the car), `car_colour_paths.py` (the paths
a game's own file names) and
`edit_colours.py` (the two hooks in `fh6_colours.py` and `fh6_car.py`, in exactly-once pieces). The 918 builds
ran the copy of the tools in `..\tools12`. `fh6_car.py` was changed by other work before the hooks went in, so
the pieces were put again on the newer file: that copy is `..\tools13`, it is what went into `tools\`, and the
Viper build ran it. `fh6_car.py` has been changed by other work once more since (00:06, Forza Motorsport's paint
kinds) and again at 01:07; the paint hook is still in it, and the M5 build ran a copy of `tools\` taken after
that (`..\tools14`). Other work changed the file by 32 bytes in the minute after that copy was taken; the hook is
on the same lines.

For the lamps and dials: `rules_survey.py` (every MatI of the 535 shared cars by class), `rule_pairs.py` and
`class_pairs.py` (FH5's MatIs beside FH2's own of the same model and name: shaders, pictures, numbers, and what
each MatI sets itself), `pair_dump.py` (one MatI as each game has it), `lamp_codes.py` (FH5's light numbers
against FH2's), `lamp_defaults.py` (the light of each lamp material's own file), `lamp_rule.py` (the rule over
every lamp MatI, against FH2's own), `dial_look.py`, `gauge_pictures.py`, `srgb_flag.py` and `header_cmp.py`
(the dial materials, FH2's dial pictures, and the colour space in each game's texture header), `dial_rule.py`
(the dial rule over every FH5 car), `picture_cmp.py` (a picture made against FH2's own, decoded),
`pack_lamps_dials.py` (a built pack's lamps and dials against FH2's own car), `edit_lamps.py` and
`edit_dials.py` (the changes to `fh6_model.py` and `fh6_car.py`, in exactly-once pieces) and `run_fh6_16.ps1`
(FH6's 918 before and after, then the M5's build). The checks and the build ran the copy of the tools in
`..\tools16`.

For FH5's database: `db_compare.py` (its tables, columns, cars and keys against FH6's), `db_bridge_try.py`
(`fm_db.build()` given FH5's database as it is, and what it made of each column), `db_bridge_check.py` (the cars
only FH5 has against FH2's own rows, beside the cars FH6 has), `shared_rows.py` (FH5's rows against FH6's for the
cars both have) and `edit_fh5db.py` (the change to `fh6_car.py`, in exactly-once pieces). The checks ran the
copy of the tools in `..\tools18` and again the one in `..\tools19`, which is what went into `tools\` and what
the Chiron's build ran (`..\out\make19-fh5-chiron.txt`; the build is under `..\work10\BUG_Chiron_17--fh5`).

For the finish rule: `finish_pairs.py` (every MatI of the shared cars beside FH2's own, with what each sets and
each library file's and shader's values; the dump is `..\out\finish_pairs.jsonl` and four `.json` files),
`finish_look.py` and `finish_params.py` (the merged materials, and which FH5 parameter is FH2's colour, gloss and
metal colour), `finish_gloss.py`, `finish_gloss2.py` and `finish_gloss3.py` (the gloss scale, value by value, and
the levels table tried on cars it wasn't learnt from), `finish_score.py` (the rule worked out from the dump, by
shader and by material), `finish_check.py` (the rule as the tools give it, over every model of the shared cars;
`..\out\finish_check20c.txt`), `crc_clash.py` and `crc_clash2.py` (MatIs that share a CRC-32), `finish_built.py`
(a built car's MatIs beside FH2's own car and the build before; `..\out\finish_built-m5c.txt` and
`finish_built-918c.txt`), `edit_finish.py`, `edit_finish2.py` and `edit_finish3.py` (the change, in exactly-once
pieces, to be run in that order) and `run_builds20.ps1`. The checks and the two builds ran the copy of the tools
in `..\tools20`. Other work changed `fh6_car.py` and `fh6_model.py` while they ran (stickers on a library's
picture), so the pieces were put again on the newer files: that copy is `..\tools21`, it plans three FH6 cars as
the tools before do, its build of the M5 is file for file the tested one (809 of 810 files; the report names
its own folder), and it is what went into `tools\`.

For what the first run in game found: `matis_of.py` (a car's MatIs in any of the three, with what each sets:
FH5's, FH2's own and the built car's), `mat_look.py` and `lib_look.py` (a material file's shader, values and
defaults), `symbols_try.py` and `lens_try.py` (the two new rules on a car straight from its zip), `pic_cmp.py`
(two FH2 pictures side by side), `drop_check.py` (what the install command would say of a pack, without
installing), and the change in exactly-once pieces, to be run in this order: `edit_lod5.py`, `edit_symbols5.py`,
`edit_symbols5b.py`, `edit_symbols5c.py`, `edit_lens5.py`, `edit_lens5b.py`. They were tried in `..\tools22`;
other work changed `fh6_car.py` and `fh6_model.py` twice more while the builds ran (the engine sound's default,
among others), so the pieces went onto fresh copies each time, with the same changed lines: `..\tools24` is what
went into `tools\`.

For the lens rules after it: `mati_index.py` (what every MatI of the shared cars sets, FH5's and FH2's own, as two
index files in `..\out`), `own_pictures.py` (the FH5 materials whose MatIs name pictures, with the map's stand-in),
`lens_kin.py` (FH5's glass materials and their shaders), `pair_mats.py` (which FH2 material FH2's own car has a
part on), `lens_pairs.py` and `param_match.py` (FH5's parameters beside FH2's, pair by pair), `light70.py` (FH5's
light 70 in FH2's own cars), `guid_shared.py` (how far a GUID names one picture), `lens_ref.py` (the pattern rule
against FH2's own cars) and `lit_all.py` (the lit lens rule over the 237 cars). The change is `edit_lens5c.py`,
`edit_lens5d.py` and `edit_lens5e.py`, in that order after the six above; `..\tools29` is what went into `tools\`.
`lit_all.py` uses one scan of FH2's lit MatIs for every car: `fh6_model.lit_scan()` makes one for each base car,
half a minute each.

For the embossed and door tag rules after those: `emb_facts.py` (the two games' shaders and files for each of the
eight materials, and the stock MatIs to copy), `emb_policy.py` (which reading of FH5's numbers is FH2's own),
`tag_facts.py` (FH2's symbol and door tag materials, in the library and in each car), `ao_sibling.py` (the shading
picture beside a relief picture) and `emb_all.py` (both rules over the 237 cars, about a quarter of an hour;
`..\out\emb_all-30.txt`). `fh5_materials.py` went in whole (`..\tools31` is what went into `tools\`), and
`edit_emb5a.py` is the one line of `fh6_car.py`.

For the trim gaps after those: `ao_where.py` and `ao_sibling5.py` (where FH5 keeps a relief's shading, and how
often FH2's own car names that picture), `ao_why.py` (where each part's shading comes from, step by step),
`emb_fail.py` and `emb_draw.py` (the pictures FH2 has no texture kind for, and how close they come back when drawn
again), `sym_none.py`, `symcustom.py`, `symcustom_pairs.py`, `sheet_alpha.py` and `sheet_stats.py` (the cars with
no symbols material, FH2's library custom symbols material and how FH2's own cars fill it in, and the sheets'
alpha), `shader_inputs.py` (a compiled vertex shader's inputs), `donotuse.py` (FH5's MatIs on the two old symbols
materials), `emb_one.py` (the rule on the models of one car that use a material), and `lod_lite2.py`,
`lod_lite_car.py` and `lod_illum.py` (the far cabin's night pictures). `emb_all.py` now counts the symbols too,
keeps its counts after each car and carries on from there when it is run again with the same `fh5_materials.py`,
since a game starting stops it (`..\out\emb_all-33.txt`; a clean run is about ten minutes). `..\tools33` is the
copy the checks and the M5 build ran with; its `fh5_materials.py` is what went into `tools\`.

For the thirty-car build: everything is in `..\sweep5` beside `scripts\`. `sweep5_pick.py` picks the cars,
`..\..\fh6-close\scripts\sweep_run.py` builds them (it stops for a game and carries on where it was when run
again; since 03:07 on 2026-12-06 it counts an `azimuth.exe` or a Forza process as a game only when its file is
outside the development folder, because the platform's tests run a stand-in of that name), `sweep_count.py` and
`sweep_more.py` from the same folder count what the logs say, and `sweep5_rules.py` and `sweep5_standins.py`
count this document's rules and the parts left on the black plastic stand-in.

For the fixes after it: everything is in `..\fix5` (`base\` the tools before, `tools\` the tools after, `cars-a.txt`
and `cars-b.txt` the cars built again, `results\` and `results2\` their logs, `out\` the plans and counts).
`boing_look.py` shows a general-library material in both games and the stock FH2 MatIs on it, `boing_cars.py` the
FH2 cars with one that another game has too, `own_mats.py` FH5's materials in a car's own folder by shader,
`mat5_look.py` an FH5 library material's shader, parameters and map rows, `side_names.py` the models named as
upgrade versions that a carbin draws as plain parts, `plan5.py` a plan for cars of either game with a given
`converter.ini`, and `plan_diff.py` two plan files side by side.

For the second thirty: `..\sweep5b` (`tools\` the tools they were built with, `cars.txt`, `results\`,
`results-race\` the first run's spoilt results, `work\` the packs). `sweep5_pick2.py` picked the cars: the first
pick's rule with another seed, leaving out traffic cars and every car built before. The counting scripts are the
first thirty's.

For the second fixes: `..\fix5b` (`base2\` the tools before, `tools2\` the tools after, which went into `tools\`;
`base\` and `tools\` the same before other work changed `fh6_car.py`; `cars-a.txt` and `cars-b.txt`, `results\`
and `results2\`, `out\` the plans and their differences). `model_look.py` shows a model file's blobs and meshes,
`paddle_look.py` a car's paddle bones and locators, and `paddle_stock.py` where FH2's own cars have the two paddle
locators against the steering wheel.

For the pass over every material: `..\pass3` (`tools\` what went into `tools\`, `population.txt`,
`passed-over.txt`, `logs-standins.txt`, the `param-*.txt` and `pairs-*.txt` files, `emb-new-all.txt`, `results\`
the cars built again). `pass_population.py` counts every FH5 material by what the tools make of it,
`pass_passed_over.py` lists the ones whose stand-in is not what FH2's own cars have, `pass_logs.py` tallies what a
folder of build logs gave each material, `pass_pairs.py` and `pass_param.py` show the pairs of one material
(what FH2's own car has, and which FH5 parameter has each FH2 value), `pass_stock.py` finds stock MatIs of a
material, `rad_check.py` is the lamp housings' colour and gloss check, `shader_matis.py` lists the stock MatIs on
a shader, and `pass_emb_new.py` runs the embossed rule's new materials over the shared cars against FH2's own
MatIs, parameter by parameter. `pass_emptied.py` sets a stock MatI with its settings taken off beside one that
never had any, `build_check.py` gives each build of a results folder in a line or two (how it ended, the contract
check, what each rule made, and what a material named on the command line became), and `plan_args_diff.py` and
`plan_other.py` set two plan files side by side, option by option.

For its second and third batches: `..\pass4` and `..\pass5`, laid out as `..\pass3` is (`tools\`, `cars-b.txt` and
`cars-c.txt` the cars built again, `results\` and, for the ones built a second time after the memory ran out,
`results2\`, `out\` the plans, `emb-new-*.txt`, `sticker-test.txt`,
`sticker-alpha.txt` and `sticker-alpha-int.txt`, `pairs-batch3.txt`). `pairs_of.py` shows the pairs of the
materials given from the index files, `sticker_test.py` runs the badge rule over the makers' stickers of the
shared cars and reads each made picture back, and `sticker_alpha.py` shows where FH5 keeps a sticker's cut-out:
the print's alpha, FH2's `_opac_` picture of the print's name, and how far apart the two are.
`own_twin_count.py` counts the MatIs on a copy, in a car's own folder, of a material a rule makes.

For livery paint: `..\pass6` (`base\` the tools before, `tools\` the tools after, `cars-d.txt`, `results\`, `out\`
the plans). `livery_zones.py` gives each livery MatI's paint zone in both games' carbins and its kind,
`livery_pics.py` the pictures livery MatIs name and how each gets to FH2, and `livery_built.py` a built pack's
livery MatIs beside FH2's own car: the zone at each MatI's place in the pack's carbin, and whether every picture
it names is there. A copy of the tools for builds needs the folder's data files and its `granny` folder as well
as the `.py` files.
