# FH2 Car Converter 1.0.3

Engine sound setup now uses SynthWrapper's release zip.

## Changed

- **SynthWrapper from its release zip.** SynthWrapper now has a release whose zip carries both what the converter
  needs for engine sounds: the DLL and its `tools` folder. The setup guide ([docs/own-copy.md](docs/own-copy.md),
  section 6) now says to download that zip, unpack it into a folder of its own, and set **SynthWrapper.dll** to
  `fh2-mods\SynthWrapper.dll` in it. The converter finds the tools beside it. Building SynthWrapper from its source
  still works as before.
- **SynthWrapper's settings file from the zip.** When the converter first installs SynthWrapper into an Azimuth
  folder, it also copies SynthWrapper's settings file, with its comments. It now finds that file where the zip keeps
  it (`fh2-mods\SynthWrapper\SynthWrapper.ini`). Before, SynthWrapper set up from the zip ran on its built-in
  defaults without the file.

## Updating

Download **Source code (zip)** below and unpack it over your old folder, or into a new one. Your `converter.ini`
and work folder aren't in the zip, so your settings and builds stay as they are. If SynthWrapper sounds already work
for you, there's nothing to change.
