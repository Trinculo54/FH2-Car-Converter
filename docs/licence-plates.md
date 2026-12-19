# Converted cars and the Licence Plates mod

The Licence Plates mod (Philipp55112's, also called "by DURANCE"; 1.0.2 is the version read here) gives the player's
own car a rear plate with their own text, typed in its plate editor in the Garage, and embossed plates, plate lamps
and plate removal. It does that for FH2's own cars. With `FH2_LICENCE_PLATES=1`, a converted car (FH6, FH5 or Forza
Motorsport) gets a rear plate the mod handles the same way. It's an importer option: a pack made with it loads without
the mod, but its rear plate is then black (the plate's pictures are the mod's), so such a pack is for players who
have the mod. The mod works on the car only once it's in the mod's own tables, which only the player can add
(below).

Nothing of the mod's is copied, shipped or changed by the tools. Its README asks that changed copies of it aren't
passed on.

## What the mod needs of a car

Read from its source (`plugin/platelight_eo.cpp`) and its 1.0.2 files.

- **A model loose in the car's folder**, at `cars\<car>\scene\exterior\hzn\<name>.modelbin`, drawn by the car's
  carbin. When the player's car's scene asks for a model under `\scene\exterior\hzn\`, the mod changes `\hzn\` to
  `\hzp\` in the path, and its file hooks answer for `\hzp\` from a copy of the real file in which every
  `\hzn_plate_eu_` and `\hzn_plate_us_` reads `\hzp_plate_`. A material asked for as `\materials\badges\hzp_plate_*`
  is served from its own `hzn_plate_lp3_sp` (EU) or `hzn_plate_us_sp` (US) material, on the pictures its editor
  draws. So the model has to be a file Windows opens. A file inside the car's zip never reaches the mod's hooks.
- **The plate on a MatI whose material is**
  `game:\media\cars\_library\materials\badges\hzn_plate_eu_<car>.materialbin` (or `hzn_plate_us_`), with the face
  read 0 to 1 in TEXCOORD 0, 1 and 2: u along the car's +x, v from the top down. All 417 of the mod's own plate
  models have it so. The edge and the back read the picture's top edge, (0.5, 0.004). The editor's EU picture is a
  whole plate at 4:1 (2048 x 512); the US one is 2:1.
- **That material in the pack.** Every other copy of the car (drivatars, the car before the mod has spotted it as
  the player's) reads it as it is. A MatI whose material never loads leaves the car loading forever.
- **A row in the mod's `plugins\PlateLightIds.csv`**: `<car>;<its Id>`, the media name in lower case and the Id
  the platform gave the car (`fh2-mods\platform-car-ids.txt`). Without one, the mod leaves the car alone. The Id
  has to be the real one: when the player changes car, the mod compares it with the new car's.
- **Optional rows** in `PlateHide.csv` (the editor's remove-plate and the plate falling off: the plate's index and
  position data in the model file, and its meshes' index ranges) and `PlateBones.csv` (the plate's bone in the car,
  where it falls from). `PlateLightCars.csv` (the plate lamp's light) isn't written: a converted car's plate lamp
  isn't lit in FH2 anyway.

The platform bridge in the mod's download (`fh2-mods\LicencePlatesBridge.dll`) only makes the mod's own game hooks
through the platform. It has no way to add cars, so it doesn't change any of this.

## What the importer does

`tools/fh2_licence_plates.py`, run at the end of `fh6_plate.write_plates()` (after the plate's text is written)
when `FH2_LICENCE_PLATES=1`:

1. Finds the car's rear plate: the `*_Plate_base` meshes (FH6's JPN, FH5's and Motorsport's EU, UK and US plates)
   behind the car's middle, at every LOD.
2. Takes them into a model of their own, `pack-src\loose\cars\<car>\scene\exterior\hzn\hzn_plate_r.modelbin`: one
   MatI (`HZN_p1`, as the mod names its own) on `hzn_plate_<eu|us>_<car>`, buffers of its own (the mod's offsets
   count from the start of them; positions in a 12-byte buffer, as FH2's), and the face laid out as above. A face
   wider than 3:1 takes the EU picture, otherwise the US one (FH6's Japanese plate is 2:1).
3. Hides that face and the plate's characters in the model they came from (LOD flags 0). A model without the
   plate's characters is kept as made in `plate-blank\licence-plates-models\`, so the step can run again.
4. Adds the new model to the carbin, beside the model it came from (same part, bone and draw groups; no AO map, as
   the mod's own).
5. Writes the material: the game's traffic plate material (`_library\materials\trafficvehicle\trafficlicenseplate`,
   the licence plate shader) on the mod's HORIZON pictures (`_library\textures\hzn\hzn_plate_atlas2`, `nrml3`,
   `glos3`, or `hzn_us_atlas`, `nrml`, `glos`), as the mod's own are made. The mod's own write `_library\textures`
   in a mixed-case pattern that carries the car's Id, for an older way of finding the plate in memory. 1.0.2 never
   starts that, so the pack's material uses plain case.
6. Sets `loose = loose` in the car's section of pack.ini. make_car_pack.py copies that folder into the pack's
   `media`, where the platform reads it as it reads `mediaoverride` (with and without Extra Options).
7. Writes the rows for the mod's three tables into `licence-plates\` in the build, with the Id from
   `fh2-mods\platform-car-ids.txt` in Settings' Azimuth folder when the car has been installed there (read only),
   else the one pack.ini asks for, else `<its Id>`.

A build made so keeps it: **Change plate** and `fh6_car.py plate` run the step again (a mark in `plate-blank`).
`FH2_LICENCE_PLATES=0` takes it out of a build again. A car with no rear plate of its game's keeps its plate as
made, and so does one the step can't do (the log says why).

The pack checks (`fh6_car.check_zip()` and `fh2_contract.py`) read a pack's loose files where the game would: a
carbin model or material that is loose counts as there, and a loose model is held to the same rules as the zip's.

For a new build, set `FH2_LICENCE_PLATES=1` before converting the car (the page and the command line both
read it). On a build already made (`apply` and `off` set it themselves):

```
python tools/fh2_licence_plates.py apply <build folder> [<text>]   the build's plate made so, its pack made again
python tools/fh2_licence_plates.py off <build folder>              that taken out again
python tools/fh2_licence_plates.py check <build folder> [<the mod's LicencePlates folder>]
                         what the mod will find in the pack, step by step as its code goes, and the rows
```

## For the player

1. The Licence Plates mod installed as an Extra Options mod: its README says `<Azimuth>\mods\Forza Horizon 2\`,
   but an Extra Options that keeps its mods straight under `mods\` with a `loadorder.txt` (as 0.4.4 does) wants
   `<Azimuth>\mods\LicencePlates` and a line in that file. With the platform, its bridge goes in `fh2-mods`.
2. The pack installed and started once, so the platform gives the car its Id.
3. The build's `licence-plates\*.csv` lines added at the end of the mod's files of those names in
   `LicencePlates\plugins`, with the car's Id from `fh2-mods\platform-car-ids.txt` in PlateLightIds.csv.

## What isn't done, or isn't known yet

- **Not yet seen in the game.** Everything above is checked offline only: the files, paths and rows against the
  mod's source, the rows written against the mod's own (its BMW M2's index and position offsets and bone come out the same),
  and the face's layout. Whether the mod's `\hzp\` file trick reaches a pack's folder as it reaches an Extra Options
  mod's (where its own plates are) only the game can show.
- **The front plate** keeps the converter's plate and text: the mod only does rear plates.
- **The rows are the player's to add.** The mod has no other way to learn of a car. If its author adds one (a
  folder of extra tables, say), the importer could write to that.
- **The plate lamp** doesn't light the plate (FH2 has no such light for a converted car), so no PlateLightCars.csv
  row.
