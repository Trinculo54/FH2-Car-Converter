# Setting up with your own copies of the games

The FH2 Car Converter ships no game files: no cars, no pictures, no sounds and no keys. It reads your own copies of
the games and writes only into its work folder and, when you install a car, your Azimuth folder's `fh2-cars`.
Nothing in any game's folder is changed.

This guide sets it up from start to finish. Once Settings shows no red text, [converter.md](converter.md) takes over.

## 1. What you need for every car

| What | Why |
|---|---|
| Forza Horizon 2 in an Azimuth 1.0 folder | where the cars are played |
| FH2 Mod Platform 2.9.4 or later in that folder | it loads the car packs from `fh2-cars` |
| FH2's game files | each car is built on a copy of one of FH2's own |
| Forza Horizon 6 | its car data is used for every car, from whichever game |
| Python 3.11 or newer, with numpy, Pillow and scipy | the converter is written in Python |
| About 10 GB of free memory, and a few GB of disk | a build is large; convert one car at a time |

Forza Horizon 5 and Forza Motorsport (2023) are optional: each adds its own cars to the list.

## 2. Python

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/). In the installer, tick **Add
   python.exe to PATH**.
2. Open a new Command Prompt and check it: `python --version`.
3. Install the three libraries the converter uses. **Convert FH6 Cars.cmd** offers to do it the first time it
   runs. To do it yourself once you have the converter (next section), open a Command Prompt in its folder and run:

   ```
   python -m pip install -r requirements.txt
   ```

   (that is `numpy`, `pillow` and `scipy`).

## 3. The converter

Download **Source code (zip)** from the [latest release](https://github.com/Trinculo54/FH2-Car-Converter/releases)
and unpack it to a folder of its own, on a disk with room for builds. Double-click **Convert FH6 Cars.cmd**: the
page opens in your browser. Keep the window open while you use it; closing it stops the page.

Open **Settings** on the page. Each field says what it wants, and red text says what's wrong with it. You can do
the same from a Command Prompt in the converter's folder:

```
python tools\fh6_car.py setup
python tools\fh6_car.py setup --fh6 "C:\XboxGames\Forza Horizon 6\Content"
```

The first line lists every setting and what's missing; the second sets one. The settings are kept in
`converter.ini` in the converter's folder.

## 4. The folders

Each game's folder is **the folder that has its `media` folder in it**. In an Xbox app install that is the game's
`Content` folder (for example `C:\XboxGames\Forza Horizon 6\Content`); in a Steam install it is the game's own folder
(in Steam, right-click the game, then Manage > Browse local files).

| Setting | What to give it | The converter checks for |
|---|---|---|
| **FH2 game files** | the FH2 folder with `forza_durango_release_final.exe` and `media` in it | `media\cars\_library\Materials.zip` |
| **FH6 Content folder** | Forza Horizon 6's folder | `media\stripped\gamedbRC.sqlite` |
| **FH5 Content folder** | Forza Horizon 5's folder (optional) | `media\cars\_library\Materials.zip` |
| **Forza Motorsport Content folder** | Forza Motorsport (2023)'s folder (optional) | `media\pcfamily\cars` |
| **Azimuth folder** | the Azimuth folder you play from (only needed to install) | an `fh2-mods` folder |
| **Work folder** | where builds, save backups and decoded sounds go (empty: `work` in the converter's folder) | |
| **Material map** | leave empty: the maps in `maps\` come with the tools | |

**Author** (your name, written into each pack) and **Number plate** (what plates read unless a car says otherwise)
are up to you.

With these filled in you can already convert FH6's cars, and the Forza Horizon 5 and Motorsport cars that FH6 has
too. Those cars take their names, prices and handling from FH6.

## 5. Forza Horizon 5 and Motorsport cars that FH6 hasn't got

About 400 of Forza Horizon 5's cars, and many of Motorsport's, aren't in FH6. For those the converter needs that
game's own database, which the game keeps encrypted. The converter ships no tool to decrypt it: decrypt it with a
tool of your own and put the decrypted copy here:

| Game | Where the decrypted database goes | Or name the file in |
|---|---|---|
| Forza Horizon 5 | `media\stripped\gamedbRC.decrypted.sqlite` in its folder | the `FH5_DB` environment variable |
| Forza Motorsport | `media\base\db\gamedb.decrypted.sqlite` in its folder | the `FM_DB` environment variable |

The converter only reads it. Without it, the list has only the cars FH6 has too, and naming another car says what's
missing.

The first time you pick a Motorsport car, it takes about a minute while its files are read from the game.

## 6. Engine sounds (optional)

Without anything in this section, every car plays the FH2 engine sound most like its own. To give cars their own
engines:

### SynthWrapper

FH6 cars play their recorded engines through SynthWrapper, an engine sound mod for FH2. The converter needs its DLL
(0.8.0 or later) and its `tools` folder, whose `make_manifest.py` and `fh6_grains_to_fh2.py` it runs. Both come in
SynthWrapper's release zip:

1. Download **SynthWrapper-v*x.y.z*.zip** from SynthWrapper's
   [latest release](https://github.com/Trinculo54/SynthWrapper/releases/latest).
2. Unpack it into a folder of its own, not your Azimuth folder: you get `fh2-mods\SynthWrapper.dll`, `tools\` and
   the readme.
3. In Settings, set **SynthWrapper.dll** to `fh2-mods\SynthWrapper.dll` in that folder. The converter finds `tools\`
   beside it, and copies the DLL and its settings file into your Azimuth folder with the first car that needs them.

Building SynthWrapper from its source works too: unpack the source next to the converter's folder as a folder named
`SynthWrapper` (so `..\SynthWrapper\tools` from the converter), and point **SynthWrapper.dll** at the DLL you
built.

### FH6's sound files

FH6 keeps its engine recordings in encrypted zips (`media\audio\enginesynth\*.zip`) and its gear crack, limiter and
backfire sounds in FMOD banks (`media\audio\fmodbanks\*.assets.bank`). The converter ships no tool for either; use
your own.

Pick a car and open the page's **Engine sound** box (or run `python tools\fh6_car.py audio <car>`). It lists, for
that car:

- each zip to decrypt into the **FH6 audio folder**, as a folder named like the zip (`<set>` or `<set>.extracted`);
- each bank to decode there, as WAVs named `<bank>_1.wav`, `<bank>_2.wav` and so on.

The **FH6 audio folder** is `fh6-audio` in the work folder unless you set another; several folders can be listed,
separated by `;`. When every line says "ok", **Convert** the car again and its pack has its own engine.

### A Forza Motorsport car's own sound

A Motorsport car that FH6 hasn't got can have Motorsport's own engine recordings, with no mod needed. In Settings:

- **vgmstream-cli.exe**: your own copy of [vgmstream](https://github.com/vgmstream/vgmstream)'s command-line decoder;
- **Forza Motorsport sound key**: Motorsport encrypts its sound banks with FMOD's bank encryption, and the converter
  ships no key. Put the key in a file of your own, as vgmstream's `.fsbkey` files hold it, and give its path;
- **Forza Motorsport sound grit** (optional): 0 to 1, how much of the recordings is soft-clipped for the edge
  Motorsport's own sound has. Try 0.15 to 0.3.

Building a sound takes about a minute the first time an engine is used.

## 7. Check it and convert a first car

1. Run `python tools\fh6_car.py setup`, or open **Settings** on the page. Nothing should be marked as missing,
   except settings for parts you've chosen to leave out.
2. Quit the game.
3. Pick a car FH2 hasn't got, check its base car, and click **Convert and install**. A car takes about two minutes on
   a 16-core PC.
4. Start the game. The car is in the Autoshow under its own make. If it isn't, check `fh2-mods\platform.log` in your
   Azimuth folder for the pack's line.

Your saves are backed up into the work folder before every install.

**With Extra Options:** when Extra Options is loaded, the platform can't read `fh2-cars`, and the cars are missing.
Install with `--eo yes` (`python tools\fh6_car.py install <pack> --eo yes`) to write each pack as an Extra Options
mod as well ([converter.md](converter.md#with-extra-options)).

## 8. When a game updates

A game update can change its cars. If a converted car looks wrong after an update, or a new car comes out, convert
it again. If many cars lose materials, rebuild the material maps from your own copies (`tools\material_map_all.py`
for FH6, `tools\material_map_fh5.py` for FH5; each says how to run it at its top).
