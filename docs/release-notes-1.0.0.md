# FH2 Car Converter 1.0.0

The first release of the FH2 Car Converter: tools that turn cars from Forza Horizon 6, Forza Horizon 5 and Forza
Motorsport (2023) into car packs for Forza Horizon 2. The FH2 Mod Platform loads the packs from your Azimuth folder's
`fh2-cars`, and the cars show up in the Autoshow like FH2's own.

The converter ships no game files and no cars. It reads your own copies of the games and writes into its own work
folder; nothing in any game's folder is changed.

## What you need

- **Forza Horizon 2** in an Azimuth 1.0 folder, with the **FH2 Mod Platform 2.9.4 or later** (2.10.0 is the
  latest). Car packs load from 2.9.0, but later versions add what converted cars use: their own engine sounds
  (2.9.2), new makes and wheel spacers (2.9.3), and a key for each car that stays the same on every install (2.9.4).
- **Your own copy of the game you convert from:** Forza Horizon 6, Forza Horizon 5 or Forza Motorsport (2023). FH6
  is always needed, because Forza Horizon 5 and Motorsport cars borrow its car data.
- **Python 3.11 or newer**, with numpy and Pillow (`pip install numpy pillow`).
- **For engine sounds:** [SynthWrapper](https://github.com/Trinculo54/SynthWrapper) 0.8.0 or later, and the
  game's sound files decrypted and decoded with tools of your own. A Forza Motorsport car's own sound also needs
  vgmstream and a key file of your own.
- **For a Forza Horizon 5 or Motorsport car that FH6 hasn't got:** that game's database, decrypted with a tool of
  your own.
- **Memory:** a build can use about 10 GB, so convert one car at a time.

## Getting started

1. Download the source (Code > Download ZIP) and unpack it anywhere.
2. Double-click **Convert FH6 Cars.cmd**. The converter's page opens in your browser.
3. Open **Settings** and fill in the folders: FH2's game files, the Content folder of each game you have, and your
   Azimuth folder. Leave **Material map** empty: the maps come with the tools.
4. Pick a car, check its base car, then **Convert and install**. A car takes about two minutes on a 16-core PC.

The full guide is [docs/converter.md](docs/converter.md). The same steps work from the command line:
`python tools/fh6_car.py import 2025 Mustang GTD`.

## What comes across

- **Cars from three games.** The **Horizon 6**, **Horizon 5** and **Motorsport** buttons switch between each game's
  cars. FH6 mod cars convert too (`--source` with the mod as you downloaded it).
- **The body and its materials.** FH6's own paint, glass, metal, carbon fibre, plastics, wood, patterns, labels and
  badges are carried over to FH2's shaders. Liveries come across, including carbon fibre bases.
- **Shading.** Panels and cabins are shaded from the car's own shape, so they look right in daylight and at night.
  Wheels are shaded from their own shape too.
- **Lamps.** Each side has its own headlamp beam, and lamps glow as FH2's LED lamps do, with a soft halo for the
  later game's bloom. Tail lamps that the later game lights only by their glow get FH2's tail and brake light.
- **The cabin.** Gauge needles follow the source car's dials (FH6 cars). Wipers, roll cages and inside glass are
  handled as well.
- **Handling.** Engine, drivetrain, brakes, suspension and tyres take the source car's values. Downforce and aero
  drag are copied as the source game has them, so high-downforce cars turn in and hold the road as they should.
  Electric cars get their motor the way FH2's Tesla has it.
- **Upgrades.** The upgrade shop has the car's own conversions and drivetrain swaps, race and rally gearboxes, drift
  springs, turbos and wheel spacers, with their own names. Parts the source car has no upgrades for can't be fitted.
- **In the menus.** Each car is filed under its own car group (Hypercars, JDM Icons and so on) and its own make. A
  make FH2 hasn't got (a Chevron, a Brabham, a Datsun) is added with its name, country and badge. The pictures in MY
  CARS are framed for each car, so a truck or a bus isn't cut off.
- **Number plates.** Type what the plate reads on the car's page, and **Change plate** remakes a finished build in
  about a minute.
- **Engine sounds.** FH6 cars play their own recorded engines through SynthWrapper, and Forza Motorsport cars their
  own sound banks. Without those, a car plays the FH2 engine sound most like its own.
- **Safe installs.** Your saves are backed up before every install. A rebuild won't replace a car in a way that would
  take anything from a save (a car, a car Id or a fitted upgrade) without asking first.
- **Checks.** Each build is checked before it's installed, and the report lists anything that didn't convert.
- **A stable key for other mods.** Each pack records the car's Id in its own game, so mods such as leaderboards can
  tell converted cars apart (platform 2.9.4's car lookup).

## Known limitations

- Each car is converted by general rules. A car may still want fixes of its own, and the build's report says where.
- Moving parts the base car hasn't got (extra doors, convertible tops, active wings) are fixed in place. A brake or
  control arm the base car has no place for is left out.
- Gauge needles follow the dial only on FH6 cars.
- SynthWrapper plays superchargers, but not turbos yet.
- The plate lamp doesn't light the plate, because FH2 has no light of that kind.
- Rear plates for Philipp55112's Licence Plates mod are in, but off (`FH2_LICENCE_PLATES=1` turns them on). They
  wait on a fix in that mod's 1.0.2, which is reported to its author.
- Engine swaps between cars aren't in yet.
- FH2 has eight forward gears at most. A nine- or ten-speed gearbox keeps its first and top gears and the six
  between that leave the steps most even.

## Licence

MIT. [NOTICE](NOTICE) names the third-party code the tools follow. The cars, pictures and sounds the tools read
belong to their games; convert only from your own copies.
