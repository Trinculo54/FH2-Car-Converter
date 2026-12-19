# The FH2 Car Converter

The converter makes a Forza Horizon 6, Forza Horizon 5 or Forza Motorsport (2023) car into a car pack for FH2. It
reads your own copies of the games and writes into its work folder; nothing in any game's folder changes. Most of a
car comes across by general rules, but a car may still want fixes of its own (see "What it doesn't do yet"). The
Mustang GTD pack (`packs/mustang-gtd`) is the same thing done by hand, with many such fixes.

For how the formats work and why each step is there, see [fh6-to-fh2.md](fh6-to-fh2.md). To set it up from start
to finish with your own copies of the games, see [own-copy.md](own-copy.md).

## What you need

- FH2 in an Azimuth 1.0 folder, with the FH2 Mod Platform 2.9.4 or later. Car packs load from 2.9.0, but later
  versions add what converted cars use: their own engine sounds (2.9.2), new makes and wheel spacers (2.9.3), and a
  key for each car that stays the same on every install (2.9.4).
- FH6 installed (its `Content` folder), even to convert only Forza Horizon 5 or Motorsport cars: their cars borrow
  its car data. For those, also that game's `Content` folder, and for a car FH6 hasn't got, that game's database
  decrypted with a tool of your own (below).
- FH2's game files: the folder with `media\cars`.
- The material maps, which come with the tools in `maps\`: `FH6-to-FH2-material-map.csv` says which FH2 material
  stands in for each FH6 one (Motorsport cars use it too), and `FH5-to-FH2-material-map.csv` the same for FH5's.
  Leave **Material map** empty in Settings to use them. They were made by pairing the materials of the cars both
  games have (`tools/material_map_all.py` and `tools/material_map_fh5.py`); run those again after a game update
  changes its cars.
- Python 3.11 or newer, with numpy, Pillow and scipy (`python -m pip install -r requirements.txt`; **Convert FH6
  Cars.cmd** offers to install them when they are missing).
- For engine sounds: SynthWrapper 0.8.0 or later (the engine sound mod; its
  [release zip](https://github.com/Trinculo54/SynthWrapper/releases/latest) has the DLL and the tools the converter
  runs), and FH6's sound files decrypted and decoded with tools of your own (below). For a Forza Motorsport car's own sound: vgmstream and a key file of your own
  (below).
- About 10 GB of free memory for a build. Convert one car at a time.

## Converting a car

1. Double-click **Convert FH6 Cars.cmd**. The page opens in your browser. Keep the window open while you use it.
2. Open **Settings** the first time and fill in the folders. Each field says what it wants, and red text says
   what's wrong. **Save**.
3. Pick a car on the left. "Hide cars FH2 already has" is on by default. A car with a build in the work folder
   has a grey **built** tag, and one with a pack in your Azimuth folder a green **installed** tag.
4. Check the **base car**. A copy of it carries the new car: its parts' places, upgrades, skeleton and sound. The
   best matches come first (see [Choosing the base car](#choosing-the-base-car)). The first one is usually right.
5. Read **What goes where** (folded: its heading shows how many parts; click it to open, and it stays open
   next time): which FH6 model takes each part's place, what's merged, hidden or kept, and the
   notes. Its second line says whose **mechanical rows** the car gets: its engine, drivetrain, brakes, suspension
   and tyres, with FH6's values put on them. That's the base car when it has FH6's drive (front, rear or all
   wheels) and engine placement, else a stock car that has them, nearest in power and weight. So the base car only
   gives the car its files and body; an all-wheel drive FH6 car on a front-drive base still drives all four wheels.
6. Change the name, short name, price or car Id if you like (see below), then **Convert**. **Engine sound
   from** and **Mechanical rows from** suggest FH2's cars as you type (the first only those with an engine sound
   to give); a name that isn't one is outlined in amber, and Convert says so instead of starting. A car takes about
   two minutes on a 16-core PC: its models are converted at once, one per processor core, so a PC with more cores
   is quicker ([How a build is kept quick](#how-a-build-is-kept-quick)). **Convert** and **Convert and install**
   stay at the bottom of the panel, and the line beside them shows what's happening and how it ended (with an
   **Install it** button after a Convert). The log shows each part, and the report (**Report**, in a tab of its
   own) lists anything that failed (the base car's part stays there).
7. **Install** copies the build into the Azimuth folder's `fh2-cars` (quit the game first). Your saves are
   backed up into the work folder before it's copied.

**Convert and install** does steps 6 and 7 in one go, as `import` does on the command line (below).

**Number plate** (a car's page, since 2026-12-07) is what that car's plate will read. Type up to 8
characters, or click the plate's own hiragana and punctuation under the field, and the picture beside it shows the
car's own plate with them, as the build writes them: FH6's Japanese plate, or an FH5 or Forza Motorsport car's UK, EU or US one (which has
no hyphen and no hiragana). A car with no plate model of its own, as about half of Motorsport's are, has no
such field. Left empty, the car gets the text from Settings. A build
made since then has **Change plate** beside Install: it gives that build the text in the field and makes its pack
again in about a minute, without converting the car again. Install it afterwards to see it in the game.
With `FH2_LICENCE_PLATES=1` the rear plate is made for Philipp55112's Licence Plates mod, so your own car's
plate reads the text typed in that mod's plate editor; the mod's tables then need a line for the car
(licence-plates.md).

**Horizon 5 and Motorsport cars** (since 2026-12-07). The three buttons over the car list (**Horizon 6**,
**Horizon 5**, **Motorsport**) switch between Forza Horizon 6's, Forza Horizon 5's and Forza Motorsport (2023)'s
cars. The other two games want their `Content`
folder in Settings, and a line under the buttons says what's missing when a list can't be shown. A car FH6 has
too is marked **in FH6**: it takes FH6's name, price and mechanical rows, and "hide cars FH6 has too" leaves those
out of the list. A car FH6 hasn't got needs that game's own database, decrypted with a tool of your own
([forza-horizon-5.md](forza-horizon-5.md), [forza-motorsport.md](forza-motorsport.md)). The rest of the page
works the same for all three: base car, What goes where, engine sound, Convert, Install, the builds. A Motorsport
car's first pick takes about a minute, while its files are read from the game. One conversion runs at a time,
whichever game it is from. On the command line the same is `--game fh5` and `--game fm`. Checked on 2026-12-07,
offline: one car converted from each of the other two buttons (FH5's McLaren 650S Spider and Motorsport's #73
Civic TCR, each whole with 0 problems from `fh2_contract.py`); installing another game's build from the page, and
the Settings button while another game's list is open, were not tried.

The car shows in the Autoshow under its new name.

## Importing a car in one command

```
python tools/fh6_car.py import 2025 Mustang GTD
```

This finds the car, builds it, checks it and installs it into the Azimuth folder from Settings. Name the car by
its FH6 media name, its FH6 car Id, or words of its name; when several cars match, they're listed. Before the
build it checks the game is closed, and says which engine sound the car will have (see [Engine sounds](#engine-sounds)).

It installs the car only when nothing failed and the check found no problem. Otherwise the build stays in the work
folder, and the message says how to install it as it is. `make`'s options (`--base`, `--name`, `--id` ...) work here
too, and `--install no` builds without installing.

A rebuild of a car you've installed keeps its media name, car Id and pack folder, and replaces the installed copy.
A save holds a car's Id and the Ids of the upgrades fitted to it. So the install stops, and lists what's affected,
when the new copy would take something from a save:

- a car the installed copy adds and the new one doesn't;
- a car Id that changes;
- an upgrade the installed copy has and the new one hasn't.

If the car is in your garage, fit its stock parts in the game first (sell it for a car that goes), then run it
again with `--replace yes` (on the page, the refused install offers **Replace it anyway**, and asks first). It also stops when another pack in
`fh2-cars` adds the same car.

## Converting a mod car

An FH6 mod car takes the place of one of FH6's own cars: its zip has that car's name (`cars\BMW_M5_12.zip` for an
E38 7 Series in the 2012 M5's place), and so has everything in it. `--source` builds the mod's car instead of the
game's:

```
python tools/fh6_car.py import --source C:\Downloads\mediapc.zip --name 750iL --year 1998
```

`--source` takes the mod as you downloaded it (a zip or a folder with `cars\<car>.zip` in it), the car's own zip, or
its unpacked folder. You needn't name the car: it's the one the mod replaces. A mod that replaces several cars wants
one named. `bases`, `plan`, `audio` and `make` take `--source` too.

What's different for a mod:

- **Its name.** FH6's database still has the replaced car's rows, so the mod is that car to FH6: its name, year,
  price and Autoshow picture. Give it its own with `--name`, `--short`, `--year`, `--price` and
  `--thumbnail <picture>` (any picture file; it's fitted to the thumbnail's size). Without `--short`, the short name
  is made from the name and year ("BMW 750iL '98"). The media name is made from the name too (`BMW_750iL`), fitted
  to the base car's name length; `--media` gives another.
- **Its data.** Its engine, weight, gearbox and upgrades are the replaced car's, as they are in FH6. `--data <FH2
  car>` gives it another stock car's mechanical rows to carry FH6's values.
- **Its sound.** A mod with a sound of its own has `audio\modularcars\<car>-Engine.xml` beside its `cars` folder. That
  one is used in place of the game's, so the E38 has the V12 its mod gives it, not the M5's V8. `audio` lists the
  sets to decrypt, as for any car.
- **Its models.** Mods are often made with tools for the earlier games, and FH6 reads those older files. The
  converter reads the older mesh format too (Mesh 1.9, with Modl 1.2 and VerB 1.0). Another old version stops that
  model with a message that says which. A model whose positions are in two vertex buffers (an M4 GT3 mod's windows
  and wheel, with their close-up meshes written in beside the rest) has them joined into one first.
- **Its materials and pictures.** A material path into a car's own folder is read as FH6's library material of the
  same folders and name, so a lamp material borrowed from another car still lights. Its badges, symbols and AO maps
  come from the mod's own files, including a `ported_library` folder (what a car brought over from another game
  keeps of that game's library). A sticker picture that isn't a power of two each way is fitted to the nearest
  size that is.
- **Its colours.** A `ManufacturerColors.bin` that stops a byte short is read as FH6 reads it. A mod with fewer
  than four colours of its own gets FH6's colours of the car it replaces after them, so there's a choice in the
  Autoshow (an M4 GT3 mod had one yellow). `--carbon yes` adds bare carbon fibre as its second colour: FH2 has no
  carbon paint to repaint a car with, as FH6's players do. Each added colour changes only the body's paint; the
  mod's stripes stay.
- **Its track.** FH6's data for a mod is the replaced car's, its track too. Where the mod's painted bodywork is
  2 cm or more wider or narrower than the game's car's, front or rear, its wheels move out or in by the difference
  (`track_wider = <front>, <rear>` in its `pack.ini`, in metres), so they sit in its own arches.
- **Its own database.** Some mods come with their maker's copy of FH6's database, changed so the car sits right
  (an M4 GT3 in the M4 CS's place: a longer wheelbase and wider track on the CS's widebody, and a 5 cm lowest ride
  height on its race springs). Give it with `--db <sqlite file>`. It is read in place of the game's (read-only), and
  the rows it changes for the car say how the car is meant to be seen. In FH6 the player fits that body and those
  springs and lowers the car; FH2's car is made that way from the start:
  - a car body other than the stock one whose size, wheelbase or track the mod changes becomes the car's own body
    (`fh6_body = <FH6 car body Id>` in its `pack.ini`), with that body's stock tyre widths and weight. Its track is
    then the mod's maker's, so no `track_wider` is worked out;
  - a suspension upgrade whose ride heights the mod changes gives the stock springs (`fh6_springs = <front>, <rear>`):
    its default rates, fixed as stock springs are, at its lowest ride height. The same upgrade in FH2 starts at that
    height too and can be raised.
  Not carried: FH6's track spacing upgrades (FH2 has none), so a mod that counts on spacers sits that much narrower.
  The code is `fh6specs.mod_look()` and `look_rows()`.
- **Its headlights.** A mod can give each headlight one light that is always on, where the game's cars have a short
  and a long beam. That one light becomes FH2's two beams, so the headlights light the road and don't just glow.
- **Its number plate.** A plate built into another model (a front bumper with its country's plate on it) isn't
  drawn. A Japanese plate that is a model of its own is converted like any FH6 car's.
- **Its base car.** FH2's copy of the replaced car comes first only when the mod keeps that car's skeleton, as most
  do (new bodywork on the same bones). Otherwise the base is chosen by geometry like any other car's. The base car's
  own body kits don't come with it: they fit the replaced car, not the mod.
- **Its parts.** It's drawn by the mod's own carbin (as `--carbin fh6`), so its extra models, its kits and what shows
  at each upgrade level are the mod's. `--carbin base` draws it by the base car's instead.
- **Its place.** Its builds go in `<work>\<FH6 car>--<the mod's name>`, apart from the game's car. Its `pack.ini` has
  `source = <the mod's name>`, and a rebuild replaces an installed pack only when that and its name are the same, so
  two mods of one car stay two cars. A mod built without `--name` gets the replaced car's pack name with `-mod` on
  the end, so the game's own car can be converted beside it.

## Choosing the base car

Each FH6 part keeps its place on the car, but it hangs on the base car's bones, so anything that moves turns about
the base car's pivots, unless FH6's skeleton has them (then FH6's). The driver is the base car's animations, moved so
the hands hold FH6's steering wheel where FH6 has it; the body sits as the base car's driver does from its wheel. So
the base is chosen by how close those points are to the FH6 car's:

- FH2's own copy of the car comes first. For nearly all of the 177 cars both games have, FH6's car is FH2's to the
  centimetre.
- Next is another model year of the same body (the same model line and body family, within 3 years). Its own kits
  can come with it.
- Then every other car, by the weighted distance of each point from the FH6 car's, in cm. The steering wheel
  counts most (1.5 per cm), then the seat and the gauge needles (0.5), then the hinges, wipers and body (0.2 to
  0.25), then the lamps. A needle, door or wiper the base car has no bone for can't move, and costs extra.
- A car with its steering wheel on the other side is never picked, nor is a traffic car or an electric one.

Each line in the list says how far off the base car is at each point: "steering wheel 3 cm, seat 8 cm, needles 10
cm ...". Over 63 sample cars this puts the steering wheel 5 cm from FH6's (median), where ranking by part names,
size and make put it 16 cm away; the needles 5 cm (from 21 to 27) and the door hinges 12 cm (from 26).

A car you've installed keeps the base it was built on (another base is another car to the game, and a save that has
it would lose it). The plan says which base the ranking would pick; `--base` builds on that instead.

What comes from FH6, converted, rather than from the base car: the models, the carbin's placements, the locators,
the cameras, the collision hull, the lamps' glows and beams (FH2's own light presets, chosen for FH6's), the factory
colours (FH2's paint where it has the colour, else a paint of the car's own), the livery masks, the Forzavista
pins, the dash displays (FH6's page; a plain one with speed, gear and rpm where FH6's can't be used), and the
pivots its doors, hood, trunk, pop-up lamps, wipers and needles turn about (FH6's, in the base car's clips, turned the
other way where FH6's part opens so). The log says how each came out ("> lights: FH6's, 18 on 4 lamp models ..."); where one can't be converted, the
base car's stays and the report says so. Lamps on kits the pack doesn't convert get no light.

A wiper goes on the base car's wiper by what it does, not by its bone's name: FH6 calls a middle wiper boneWiperC
and FH2 boneWiperM, or the base car has two where FH6 has one, and such a wiper used to be fixed to the body, never
moving (the Panda's). Each of FH6's wiper pivots takes a free one of the base car's at the same end of the car, the
same side first, then the nearest within 60 cm; its arm and blade follow it. The base car's wiper clip then sweeps it
about FH6's pivot ("bone boneWiperC: 44 -> 28 (MG_Metro6R4_86's boneWiperL, a wiper by what it does)"). A wiper the
base car has nothing for (a rear one on a car with none) still stays still.

The roll cage shows at the chassis stiffness levels FH6 shows it at, not where the base car shows its own: 20 of
FH2's cars (the Metro 6R4, the Fast & Furious cars, the rally and off-road ones) draw a cage on the stock car, and a
road car built on one had a cage from new. Where FH6 draws its cage with an upgrade only (its race chassis, for most
cars, the GT-R LM's too), the carbin gets a chassis stiffness part listing every row the car will have, with the cage
at FH6's levels ("> carbin: roll cage ..."). The pack check makes sure each of those rows is in the database.

## The car Id

A bought car is in the save by its Id, so a save shows the same cars on another install only if they have the same
Ids there. The pack's `pack.ini` asks for one (`id = 3013`), and the platform gives the car that Id on every install
where it's free. The **Car Id** box (or `--id`) fills it in, from 3000 to 8999, the first of these that there is:

- the one you type;
- the one this car's `pack.ini` has already, so a rebuild keeps it: its newest build's in the work folder, else its
  pack's in the Azimuth folder's `fh2-cars`;
- the one the Azimuth folder's platform gave it, in `fh2-mods\platform-car-ids.txt`, so your saves show the same
  cars on other installs.

A car is matched by its media name: on another base car it's another car, with an Id of its own. With none of these
(a car the Azimuth folder hasn't loaded yet), the pack asks for none, and the platform gives the car the lowest free
Id from 3000 up, which can differ between installs. Install it and start the game once, and the next build asks for
the one it got. **What goes where** says which Id it is and why, and warns when another car has it in the Azimuth
folder or another installed pack asks for it: the car then gets another Id there.

## Engine sounds

FH6 plays engines from recorded sets, which SynthWrapper can play in FH2. FH6 keeps those sets in encrypted zips
(`media\audio\enginesynth\*.zip`, Method 22) and the gear crack, limiter and backfire sounds in FMOD banks
(`media\audio\fmodbanks\*.assets.bank`). This project ships no tool for either; use your own.

The page's **Engine sound** box (folded; its heading says how many sets are ready) lists, for the picked car:

- each set's zip to decrypt into the FH6 audio folder, as a folder named like the zip (`<set>` or
  `<set>.extracted`);
- each bank to decode, as WAVs named `<bank>_1.wav`, `<bank>_2.wav`, ...

When everything shows "ok", **Convert** again and the pack gets the car's own engine sound. Install puts
SynthWrapper in the Azimuth folder too if it isn't there and its DLL is set in Settings. A car pack's car plays its
own sound with SynthWrapper 0.8.0 or later (a pack built with `--synth 0.7.4`: 0.7.0 or later); with an older one
installed, `--synthwrapper update` on `import` or `install` puts the DLL from Settings in its place, keeping its
settings.

The pack's database rows always name a stock FH2 engine sound, because the game finds sound events only under
stock names. SynthWrapper switches the car to its own sound when the game starts. Without SynthWrapper, or without
FH6's sound files, the car plays that stock sound: its base car's when that engine is like its own, else the
sound of the FH2 engine most like it.

### A Forza Motorsport car's own engine sound

A Forza Motorsport car FH6 hasn't got (`--game fm`) can have Motorsport's own engine recordings, with no mod
needed. Motorsport records engines the way FH2 does, as loops at fixed revs, so `tools/fm_engine_bank.py` builds
the car an FH2 sound bank of its own. It takes the FH2 sound the car would otherwise get and puts Motorsport's
recordings in its place, each loop at the revs it's played at. The pack carries the bank (`engine_bank` in
`pack.ini`), and the car's engine is named after it (`<car>_FM`).

It needs, in **Settings**:

- **vgmstream-cli.exe**: your own copy of vgmstream's decoder;
- **Forza Motorsport sound key**: Motorsport's sound banks are encrypted with FMOD's bank encryption, and this
  project ships no key. Put the key in a file of your own (the kind vgmstream reads, a `.fsbkey` file) and give
  its path.

Without them, or for an electric car, the car gets the FH2 sound most like it, as before. Building the sound takes
about a minute the first time an engine is used; the decoded recordings are kept in the work folder's `fm-audio`.

**The platform has to be new enough.** The game only finds a sound whose name is in its master list of sound names,
so the FH2 Mod Platform adds the names in a pack's own sound bank to that list as the game starts. That is in
FH2 Mod Platform 2.9.2 and later; on an older one the car is silent, and everything else about it works. When the
pack is installed, the converter looks at the platform DLL next to `azimuth.exe` (`DWrite.dll`,
`d3dcompiler_47.dll`) and says so if it is too old to play the bank. Heard in game with it (the BMW M4 GT3).

**Forza Motorsport sound grit** (optional, off when empty or 0): Motorsport runs part of an engine's sound through
a saturator of its own, which FH2 hasn't got, so the recordings play cleaner here than in that game. A number from
0 to 1 swaps that share of each engine recording for a soft-clipped copy at the same loudness. It's a stand-in
tuned by ear, not Motorsport's own effect: try 0.15 to 0.3, and leave it off if you like the clean sound.

## Electric cars

FH6 gives 21 of its cars a motor instead of an engine; FH2 has one such car of its own, the Tesla Model S. An
electric car gets FH6's motor the way the Tesla has its own:

- **The motor:** FH6's `Data_Motor` row (mass, inertia, redline, battery), with FH6's torque curve as it is (both
  games keep the curve in N m) and FH6's motor upgrades at levels 1–3 (torque steps).
- **No engine rows.**
- **The car's type codes:** FH6's electric codes for cylinders, engine layout and aspiration, the same ones the
  Tesla has.
- **The rest:** like any car. The suspension, brakes and drivetrain are its data template's rows with FH6's values on
  them.

FH6's motor swaps (the Ami has four) aren't converted yet: the Tesla has none, so it isn't known how FH2 handles
them. Nor are an electric car's drivetrain swaps: it keeps its own one-speed drivetrain, without the data
template's swaps (a petrol car's, with its gearboxes). A petrol car gets FH6's own swaps to all-wheel or rear-wheel
drive, and a naturally aspirated one FH6's turbo and supercharger conversions.

FH6's wheel spacers come too, a car's own steps front and rear. They are parts in FH2's upgrade shop (Front Track
Width and Rear Track Width, under Tires & Rims) with the FH2 Mod Platform version after 2.9.2; on 2.9.2 or older
the car has none, and nothing else changes. The same platform names FH6's race gearboxes by their gear count
("Race 7-Speed Transmission"); an older one shows each as "Race Transmission".

FH6 gives most of its electric cars a top speed at the motor's redline, as real ones are: the Ami's 6,700 rpm is its
28 mph. FH6 makes them faster with motor swaps. `--motor-redline N` (on `make` or `import`; pack.ini
`motor_redline =`) lets the motor rev to N instead, like FH2's Tesla (16,000): FH6's torque curve up to its redline,
then at constant power to N, then FH6's own fall past it. A rebuild keeps the installed copy's.

Without its own sound the car plays the Tesla's. With FH6's sound files decrypted, SynthWrapper 0.7.3 or later
plays FH6's electric whine (0.7.0 and 0.7.1 rename only an engine's sound, and 0.7.2 refuses FH6's electric sets).
An electric car gets no limiter, throttle body, backfire or gear crack sounds.

## With Extra Options

With Extra Options loaded, the platform can't mount its folders, so it doesn't read `fh2-cars` and the cars are
missing (`platform.log`: "car packs: ... aren't read: Extra Options is loaded"). Extra Options has a mod loader of
its own, `mods\Forza Horizon 2\<mod>` next to `azimuth.exe`, so `install --eo yes` also writes each pack there as an
Extra Options mod when it finds Extra Options in the Azimuth folder (opt-in while the platform's own support for
packs under Extra Options is decided: a car in both would clash on its Id). Extra Options counts when a DLL next to
`azimuth.exe` exports `Fh2TweaksStatus`: `azimuth.exe` imports `winmm.dll` by name, so one in `mods` never loads.
It refuses where the platform's own log says it reads the packs with Extra Options loaded, which would put each
car in the game twice.
`python tools/fh6_car.py eo` does it for packs installed before (all of them, or the folders named). Neither needs
a rebuild.

The mod is made from the installed pack (`tools/eo_mod.py`):

- `database.json`: the pack's SQL run on a copy of the stock database as the platform runs it, and the rows that
  differ, as Extra Options takes them: every column of each new row (Extra Options runs no SQL). Each car keeps the
  Id the platform gave it on that install (`fh2-mods\platform-car-ids.txt`), so a save that has it finds it. Its
  factory colours are numbered `Id x 1000 + Sequence`, as most of the game's own are, so two packs' never collide.
- `strings.json`: the car's name and short name, as keys in `Data_Car.str` from `0xFF00` (the platform's range).
- `media`: its zip, with the carbin's part Ids set for the car's Id (what the platform does on its temp drive), and
  its thumbnails. With SynthWrapper installed, the car's engine sound is the synth's, as SynthWrapper renames it on
  the platform's database (which Extra Options adds its rows after), with the base car's bank under that name.

A conflict with another mod's or the game's rows leaves the whole mod out (`id_conflicts: error`) rather than
giving a car another Id, which a save wouldn't find and its zip's part Ids wouldn't match. Before it's kept, the
export is checked: its rows applied to the stock database by Extra Options' rules (an insert
has every column and a new key, an update or delete finds its one row with the values it expects, no new foreign key
breaks) give, table for table, the database the pack's SQL gives. One that fails is moved to the work folder and the
pack stays without it. The pack stays in `fh2-cars` too: SynthWrapper reads its engine sound there, and a start
without Extra Options reads it from there.

With Extra Options, `platform.log` and the title screen still say the packs' cars aren't in the game database: the
platform checks its own database, and Extra Options adds the cars after it.

## The pictures in MY CARS

The game renders the two pictures of a car in MY CARS itself, with one usual camera for every car it has no camera
of its own for. That camera suits an ordinary car, so a truck or a bus was cut off. The converter now works out two
cameras for every car it builds (centred, and moved back when the car is too long or too tall for the usual
distance) and writes them in the pack's `pack.ini` as `garage_camera_big` and `garage_camera_small`. The build's
report has a `garage shots:` line saying what it did. The platform puts them in the game's list when the car gets
its Id, so they need a platform that reads these two lines; an older one ignores them and the car keeps the usual
camera. A picture the game has already taken of a car you own stays as it is.

## The make

FH2 lists its cars under their make, in the Autoshow and in MY CARS. A car of a make FH2 has (a Ford, a BMW) goes
under it. A car of a make FH2 has none of (a Chevron, a Brabham, a Datsun: 45 of Forza Motorsport's makes and 43 of
FH6's) used to be listed under its base car's make, so the Chevron B16 sat among the Fords.

The converter now has the car's pack add the make to the game: its name, its country and its badge, all read from
your own copy of the later game. The plan and the build's report say so (`FH2 has no maker CHV: the pack adds
Chevron to the game's makers ...`), and `pack.ini` has it as `make = CHV` with `maker_id`, `maker_name`,
`maker_country` and `maker_logo` lines under it. Two packs of the same make share the one entry.

This needs a platform that can name a new make (2.9.3 on). On an older one nothing breaks: the pack adds nothing and
the car is listed under its base car's make, as before. A make whose name the games' files don't give is left as
before too, and one without a picture of its badge gets its base car's make's badge.

FH2's menus are dark and its one-colour badges white. Forza Motorsport draws many of its badges in plain black
(Brabham, Alpine, Infiniti), so the converter takes FH6's picture of a make where FH6 has it, and otherwise turns a
black Motorsport badge white. The build's report says which (`> maker: Brabham (BRA), new to FH2: its badge is
from-game\maker-logo.png (Motorsport's, drawn in black there and turned over for FH2's dark menus)`). To use a
picture of your own, replace `pack-src\from-game\maker-logo.png` (any size, see-through round the badge) and run
`make_car_pack.py` again.

Not seen in game yet (2026-12-08): the offline run has the make's row, its name in the game's string table and its
two logo files where the game reads them, but how the Autoshow shows a new make is for the game to say.

## The car group

FH2 sorts its cars into 28 groups under ten headings (Supercars > Hypercars, Sports Cars > JDM Icons, Iconic Rally >
Group B Monsters and so on). A car's group is where the Autoshow files it, and which championships you can enter
with it. A converted car used to get its base car's group, whatever it was itself.

The converter now gives each car its own. It reads the car's group in its own game (FH5 and FH6 sort their cars the
same way, into more groups; Forza Motorsport has divisions) and puts it in FH2's terms:

- a car FH2 has itself gets FH2's own group for it;
- a group FH2 has under the same name is that group (Hypercars, Super Hot Hatch, Modern Rally...);
- a group FH2 splits, or hasn't got, goes by FH2's own cars most like the car: by where and when it was made, its
  drive, where its engine is, its weight and its power. So FH6's Retro Sports Cars become JDM Icons or Sports Cars,
  its Track Toys go with the supercars, muscle cars or track cars they are versions of, and its Drift Cars go by
  the make.

The plan and the build's report say which group and why (`its car group in FH2: ...`), and `pack.ini` has it as
`group = <name>`. To choose another, pick it in the page's **Car group** box before converting: the box is filled in
with the group worked out (marked "worked out") and lists FH2's 28 under their headings; a pick stays when you change
the base car and goes back to the worked-out one when you pick another car. From the command line it's
`--group "JDM Icons"` (a name or its number). For a pack that's built already, change the line in
`pack-src\pack.ini` and run `make_car_pack.py` again.

Tried on the 239 cars FH2 shares with FH5 or FH6, each left out of FH2's in turn, the rule puts 208 in exactly
FH2's own group and 223 under the right heading. Most of the rest are FH2's own doing (it has one MX-5 as a Track
Toy and the next as a JDM Icon).

## FH6's own materials

A converted part is an FH2 library material standing in for FH6's. Nine steps carry more of FH6's own material
onto it, each worked out from both games' compiled shaders. All nine are on since 2026-12-15. None has been seen
in the game yet, so each has an environment variable that turns it off when set to `0` before the build; with all
nine at `0` a build is the same as before them.

| Variable | What it carries |
|---|---|
| `FH2_FH6_PATTERNS` | The grain, gloss picture, tiling and strength each FH6 part sets, on its FH2 stand-in (`fh2_patterns.py`). |
| `FH2_FH6_PAINT` | FH6's body paints with their own flake and clear coat, in place of an FH2 library paint of the same colour (`fh2_paint.py`). Wheel paint too; `FH2_FH6_WHEELPAINT=0` leaves the wheels out. |
| `FH2_FH6_GLASS` | FH6's glass colour and opacity on FH2's glass (`fh2_glass.py`). Lamp lenses too; `FH2_FH6_GLASS_LAMPS=0` leaves them out. |
| `FH2_FH6_ROUGHNESS` | A part's roughness shift blended as FH6's shader blends it, not added. |
| `FH2_FH6_PLASTIC` | Outside plastics, rubber and trim on the car's own copies of FH2's plastic shaders with FH6's occlusion of the reflection, as its metals have (`fh2_metal.py`). The main cabin plastic is left out (it drew near black offline); `FH2_FH6_PLASTIC_INSIDE=1` adds it. |
| `FH2_FH6_CARBON` | FH6's carbon fibre: its coat's gloss, the weave's size and turn, its tint (`fh2_carbon.py`). |
| `FH2_FH6_LABELS` | Labels, badges and gauge needles at FH6's colour and gloss (`fh6_badges.py`, `fh6_model.py`). |
| `FH2_FH6_LAMPS` | The parts inside a lamp (reflectors, housings) with FH6's values (`fh2_patterns.py`, `fh6_model.py`). The lamps' glow is not touched. |
| `FH2_FH6_WOOD` | FH6's wood, on the second UV set (`fh2_patterns.py`). |

With all nine, ten cars built with no problems (2026-12-15) and were looked at offline only.

Two are off unless set to `1`. Both were seen in game on four cars on 2026-12-15, and stay off until they are
turned on for every car:

| Switch | What it does |
|---|---|
| `FH2_FH6_GLOW` | FH6's lamp glow (`fh2_glow.py`, `fh6_model.py`). Each lamp part glows in FH6's own shape (its emissive picture times its mask, baked into one light map) and not evenly all over. Glass that glows in FH6 is lit as the glass it is; without the switch it stays dark whenever a lamp metal anywhere in the car follows the same light. A tail or brake glow FH6 leaves white on glass is made red, since FH2 draws a lamp's cover glass before the glass inside it and so the cover can't colour it. Parts FH6 never lights are not lit, and a projector lens FH6 gives no light stays dark. How bright: FH2's usual for that light, moved by how far FH6's value is from its own usual, at half strength; FH6's numbers can't be carried as they are (on the cars both games have, FH2's brightness doesn't follow FH6's). FH6's fall-off of the glow with the viewing angle has no place in FH2's shaders. FH6 cars only. |
| `FH2_FLARE_ROWS` | The glow sprites over tail and brake lamps laid along what the lamp lights (`fh2_flares.py`). FH2 draws a lit lamp's glow as sprites at the glow lights of `Lights.bin`; its own cars give a round lamp one and anything else a row of small ones (743 stock tail and brake lamps have four or more for one light, a median 7 to 10 of them 2.3 to 2.8 cm apart, 0.8 cm out from the lit surface). FH6's newer cars keep one large glow at the lamp's middle, which FH2 shows as a blob where a ring-shaped lamp doesn't shine (the Temerario's tail rings and high brake strip). A glow over a ring, a sparse shape or a long thin strip becomes a row of FH2's own small glows along the pack's lit meshes; a lamp FH6 already gave four or more glows, and a small filled lamp, are left. FH6 also shows some lamp parts only by the glow that stands in them: glass its material leaves dark, inside a lit ring, with the lamp's one glow in it (the blade across the Temerario's tail rings). Such a part is lit by that light, in FH6's tail red, as bright as the lamp's lit glass, and the row of glows covers it too. Without the variable it follows `FH2_FH6_GLOW`, whose glow shapes say what a lamp lights; `=1` or `=0` sets it on its own. The rows were seen in game on the Temerario on 2026-12-15 and judged right. |

These are on unless set to `0` (`0` gives the car as it was before them):

| Switch | What it does |
|---|---|
| `FH2_AO_CABIN` | A cabin's shading maps of FH6's detail-only kind (newer FH6 cars, many of Motorsport's) made from the car's shape, as FH2's own cabins are: how much sky each point sees with the glass left out, times FH6's map as detail (`fh6_ao.py`, `Model.ao_cabin()`; `docs/fh2-cars.md` 4.6). Levelled to the base car's instead, such a cabin's console and dash drew too light and in blotches, most plainly at night. On unless set to `0`; maps that already hold the whole shading are levelled either way. |
| `FH2_AO_DENSE` | A car's panels shaded at points no more than 2.5 cm apart, through voxels of 1.25 cm (2.5 cm before), and each point averaged with its neighbours within 4 cm that face the same way (`fh6_ao.py`). FH6's flat panels have few vertices, so shading painted from them alone came out in blotches. Seen in game on the Unimog (2026-12-15). |
| `FH2_LED_ROWS` | A lamp's row of glows that FH6 draws as one light (its glows overlap) is given FH2's LED glow, as FH2's own LED lamps have (the BMW M235i's): small, capped so it all but vanishes up close, so the lit lamp gives the look rather than a row of blobs (`fh6_lights.py`, `tools/fh2_led_glows.json`; `docs/fh2-cars.md`, the lights section). |
| `FH2_LAMP_HALO` | A few faint, wide halos over each lamp whose FH6 glows make a haze (size 1 or more), standing in for FH6's bloom: FH6's halo size at FH2's scale, a twentieth of the light that flooded the car when every glow was that size, and the peak capped so FH2 draws a soft glow rather than a spot (`fh6_lights.py`, HALO_*; seen in game on the Furai and the M2 Competition, 2026-12-16). |

## What it doesn't do yet

- Badges are FH6's own (`fh6_badges.py`): each badge, label and cabin icon is a stock FH2 emblem material naming FH6's
  pictures, converted into the pack (fh2-cars.md 4.4). A badge whose pictures FH6 hasn't got keeps the map's stand-in;
  the build's report lists them (`> badges`). The template classes and the gloss rule are still to be confirmed in game.
  Since 2026-12-06 FH6's single decals on `detail_ch1` (round and capsule-shaped recesses, vents, cameras) go the
  same way, cut to FH6's own shape where they were dark rectangles (`DECALS` in `fh6_badges.py` turns that off), and
  so do the same kind of decal on plastic and leather (steering-wheel symbols, seat logos, screws) and FH6's metallic
  details, which were all drawn as a lock barrel (`METAL_DETAILS` turns that off); not confirmed in game yet. What
  is drawn solid, cut out or see-through, measured against FH6 over 59 cars, is in
  fh6-to-fh2.md 4.15, with what is still wrong.
- Per-car material fixes like the GTD's: its wheel's backlight, its tail lamps' glow map. The converter uses the
  material map's stand-ins and the general rules. One of those rules does draw grilles from FH6's
  own pattern: a fine mesh FH2's library grille would fade out gets the base car's alpha plastic with FH6's pattern.
  A car has only one such map, so only one pattern a car gets it; others are solid.
- Widebodies come only with `--carbin fh6`: each of FH6's other car bodies is a Body Kit under Conversion in the
  upgrade shop (FH2 has that conversion; no stock car uses it). Still to be confirmed in the game. A kit from a maker
  FH2 hasn't (Liberty Walk, Rocket Bunny) shows as Forza's.
- Turbo sounds: SynthWrapper plays superchargers, not turbos yet.
- Moving parts the base car hasn't got (extra doors, convertible tops, active wings). A part on a bone the base
  car hasn't got is fixed to the nearest one it has. `--carbin fh6 --skeleton fh6` gives the car FH6's own bones
  and part clips instead ([From the command line](#from-the-command-line)); that's still an experiment.
- Brakes and control arms the base car has no place for. Each corner's caliper, disc or drum and control arm is the
  base car's model with FH6's made in it, so FH6's drums go where the base car has discs, and a base caliper or
  control arm FH6 draws none of is hidden. But a corner where the base car draws nothing of a kind stays empty: an
  FH6 car with rear calipers on a base with drums has none at the rear. **What goes where** says so in its notes.
  With `--carbin fh6 --skeleton fh6` those models are the pack's own, drawn where FH6 draws them
  (fh6-to-fh2.md 6.5.1).
- The media name stays as long as the base car's (`FOR_MustangGTD_25` on `FOR_MustangGT_15` is
  `FOR_MustangGTD25`).
- The number plate's light. Since 2026-12-07 an FH6 car has its own rear plate and plate lamp
  (fh6-to-fh2.md 3.14): FH6's Japanese plate, reading **Number plate** in Settings (`setup --plate <text>`), or
  HORIZON when that's empty, or the car's own text (**Number plate** on its page, `--plate <text>`). It takes up to
  8 of A-Z, 0-9, `- . : ; , ( )` and a space. FH6 picks the characters as it draws; the converter writes them into
  the model, last of all, and keeps the models as they were without a text (`plate-blank` in the build), so a
  finished build takes a new text without a rebuild (**Change plate**, or `fh6_car.py plate`). The lamp doesn't light the
  plate (FH2 has no light of that kind), an FH5 car has its own UK or US plate and a Forza Motorsport car its own EU or
  US one since 2026-12-07 (forza-horizon-5.md and forza-motorsport.md, "The number plate"), and no converted plate
  has been seen in the game yet. The other lamps' glows are FH6's, at FH6's lamps, and so are the seat cameras.
- Damage is FH6's dents, with the change of shading in a dent worked out from them since 2026-12-06 (FH6 stores
  none; `DENT_NORMALS` in `fh6_model.py` turns that off). Checked offline against FH2's own cars
  (fh6-to-fh2.md 3.13); no converted car has been seen damaged in the game yet.

## From the command line

```
python tools/fh6_car.py import <FH6 car> [make's options] [--install no] [--replace yes] [--anyway yes]
                                [--synthwrapper update] [--azimuth <folder>]
python tools/fh6_car.py setup [--fh2 <folder> --fh6 <folder> --map <csv> --azimuth <folder> ...]
python tools/fh6_car.py list [<text>]
python tools/fh6_car.py bases <FH6 car>
python tools/fh6_car.py plan <FH6 car> [--base <FH2 car>] [--id <N>]
python tools/fh6_car.py audio <FH6 car>
python tools/fh6_car.py make <FH6 car> [--base <FH2 car>] [--media <name>] [--name <name>] [--price <CR>]
                              [--data <FH2 car>] [--sound <FH2 car>] [--pack <folder>] [--id <N>] [--carbin fh6]
                              [--skeleton fh6] [--source <mod>] [--short <name>] [--year <N>] [--thumbnail <picture>]
                              [--plate <text>]
python tools/fh6_car.py plate <build> <text>
python tools/fh6_car.py install <build>\pack [<Azimuth folder>] [--replace yes] [--anyway yes] [--synthwrapper update]
python tools/fh6_car.py check <pack folder or car zip>
python tools/fh6_car.py eo [<pack folder>...] [--azimuth <folder>]
```

`--anyway yes` installs a build the check found problems in, which may crash the game or hang the car. On `import`,
it also installs a build with parts that failed. `--replace yes` replaces an installed copy that a save would lose
by ([Importing a car in one command](#importing-a-car-in-one-command)).

`--plate <text>` on `make` or `import` is that car's number plate, in place of the one from Settings. `plate` gives
a finished build a new one: it writes the text into the build's plate models from their `plate-blank` copies, makes
the pack again and checks it (about a minute; an empty text is the one from Settings). A build made before
2026-12-07 has no such copies and wants converting again.

`--pack` names the pack's folder in `fh2-cars` (otherwise it comes from the car's name). `--id` is the car Id its
`pack.ini` asks for ([The car Id](#the-car-id)); without it, the one kept or recorded. `--carbin fh6` is an
experiment: the car is drawn by its own FH6 carbin, converted, instead of the base car's. Each FH6 model is
converted on its own, at its own path, with FH6's paint zones, draw groups and LOD flags. The base car keeps the
skeleton, the wheel corners and the upgrade Ids the database rows name. The GTD loads this way. A car is built
this way without being asked where its base car keeps its bodywork's AO maps in the game's shared library, where
a pack can't replace them (the two R8 V10 Plus, the BRZ and GT86, HON_NSXRTF_05, the WRX STI '08): the plan
and the page's preview say "carbin: the car's own, not the base car's" and why. `--carbin base` keeps the base
car's carbin anyway, and those parts then show the base car's shading as dark patches (fh6-to-fh2.md 5.6). Two
rules came from testing it:
- FH2 draws none of an upgradable part at a level its carbin doesn't list. A level the database has between two
  listed ones (the roll cage's Sport) shows the level below's models. FH6's GTD keeps its roof lining in the
  stock pillar trim, which went missing at Sport without this.
- A model whose FH6 AO map isn't the one converted into its base part's map gets its own: FH6's map, written on a
  base map's header as `Textures/AO/<model>_AO.swatchbin`. Reading another model's map with its own UVs shades it
  in bands (the race roll cage on the 2015 car's generic cage map).

`--skeleton fh6` goes with `--carbin fh6` only, and is an experiment too: the car gets FH6's own bones and part
clips, written in FH2's formats (`fh6_skeleton.py`), in place of the base car's. Doors, bonnets, lamps, wipers and
needles then turn on FH6's pivots as FH6's clips move them. The steering wheel's bones stay the base car's, since
the driver's hands follow the base car's clips, and a clip FH6 hasn't got holds its part still. FH6's control arms
and brakes the base car has no place for are drawn too, on FH6's bones (fh6-to-fh2.md 6.5.1). It's left out, with a
line in the log, when the car keeps kits of the base car's: those are made on the base car's skeleton.

Both options were measured on 59 FH6 cars never tried before (2026-12-05 and -06), built without installing. Each
builds whole with no problems found by the check, with or without the two options; 58 took FH6's skeleton (the
BRZ '13 keeps its base car's, for the kits). None of the 59 has been seen in the game.

A car is named by its FH6 media name (`FOR_MustangGTD_25`), its FH6 car Id (`4270`) or words of its name
(`2025 Mustang GTD`). Each build goes in a
new folder, `<work>\<car>\build-<time>\`: `plan.json` (what went where), `report.txt` (the log),
`pack-src\` (what the pack is made from) and `pack\` (the pack). `check` tests a pack's models against the rules
the game holds them to; `make` runs it on every build.

### How a build is kept quick

A build runs about 170 small tools: one for each model, one for each shading map, and so on. Five things keep
that from taking long. None of them changes the pack: builds made with and without them were compared file for
file on four or five cars each and came out the same, byte for byte.

- **The tools stay loaded.** The converter starts one helper Python process per processor core and gives them the
  tools to run, in place of a new process for every run (each spent 0.6 s starting before doing any work). The
  helpers close when the build ends. Setting `FH6_TOOLS_LOADED=0` before a build turns this off: every tool then
  runs as a process of its own, as it used to, which is slower and gives the same pack.
- **FH2's materials are listed once.** The first build reads every FH2 car's zip and keeps a list of their plain
  materials in your temp folder (`fh6_model-donors-<letters>.json`, under 1 MB). Later builds look materials up
  there, where each model used to read the zips for itself. The list is made again when FH2's car zips change, and
  it's safe to delete.
- **The engine sound's parts are converted side by side**, where they used to go one after another.
- **The car's voxels are kept between parts.** The shading works on the car's shape as small cubes (voxels), with
  each upgrade part fitted in turn. The whole car used to be turned into cubes again for every such part (0.6 s
  each on the M5 CS '22, which has 9); now each kind of part's cubes are kept and only the new part is added.
- **The shading's rays are cast on the graphics card.** A car's shading casts millions of rays through its shape
  (7 million on the M5 CS '22), which took 8 to 10 s on one processor core. A graphics card casts them side by
  side in about 1 s. It is asked through Direct3D 11, which Windows has, so there is nothing to install and any
  maker's card will do; a PC with no card that will do uses Windows' own software renderer, which runs the same
  sums on all the processor's cores. The numbers are the same ones, not near ones: each build checks the card's
  arithmetic and its first rays against the processor's, and goes back to the processor if they differ. The log
  says what cast the rays. Setting `FH6_AO_GPU=0` before a build turns the card off, which is slower and gives
  the same pack. (Painting the shading into the maps on the card was tried as well: it can be made to match
  exactly, but saves only 1 to 2 s, so it was left as it is.)

The M5 CS '22 took 195 s before these and 110 s with the first three, on a 16-core PC with the work folder on a
network drive. The last two take about 13 s more off the shading maps: the voxels 6 s down to under 1 s, the rays 8
to 10 s down to about 1 s. What's left is mostly writing the pack (about 20 s, much of it file access), the badges
(10 s) and the rest of the shading maps (about 5 s). Two builds running at the same time slow each other down a great deal: one build measured
528 s beside two others.
