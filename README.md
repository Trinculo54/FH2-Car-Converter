# Car packs for the FH2 Mod Platform

New cars for Forza Horizon 2 that the FH2 Mod Platform loads from an Azimuth folder's `fh2-cars`
folder: one folder per pack.

## A pack

```
fh2-cars\<pack>\
  pack.ini                                  the pack's name and version, and the cars it adds
  <car>.sql                                 the car's database rows ({car:<car>} where its Id goes)
  media\cars\<car>.zip                      the car's model, as the game's own car zips
  media\Stripped\RC1\Thumbnail_<car>_Big.swatchbin, _Small.swatchbin   its thumbnails
```

The platform gives each car an Id the first time it sees it and keeps it after, since a bought
car's Id is in the save: the one its `pack.ini` asks for (`id =`, 3000 to 8999) where that's free,
so every install gives it the same one, else the lowest free one from 3000 up. It turns car names
given as text into string-table entries, so they show everywhere. Each Azimuth folder gets its own
database and files; nothing is written to the game folder.

## Converting an FH6 car

First set it up with your own copies of the games: [docs/own-copy.md](docs/own-copy.md). Then double-click
**Convert FH6 Cars.cmd**: pick a Forza Horizon 6 car, check its base car, convert, install. See
[docs/converter.md](docs/converter.md); how it all works is in [docs/fh6-to-fh2.md](docs/fh6-to-fh2.md).

## Tools

- `tools/fh6_car.py` converts an FH6 car into a pack (`tools/converter_page.py` is its page).
- `tools/make_car_pack.py` builds a pack from a `pack.ini` (see `packs/clone-mustang`): for now, a
  copy of a stock car as a new car, with its own name, price and thumbnail.
- `tools/swatchbin.py` reads and writes FH2 car thumbnails (BC7, tiled as the game's).
- `tools/make_probe_pack.py` builds the first test pack: a stock car zip with its directory moved.
- `tools/material_map_all.py` and `tools/material_map_fh5.py` make the material maps in `maps\` (which FH2
  material stands in for each FH6 or FH5 one) from the cars both games have; `tools/material_map.py` does one car.

## Packs

- `packs/clone-mustang`: the 2015 Mustang GT as a new car, "Mustang GT Clone", with a green
  thumbnail.

## Licence

MIT: see [LICENSE](LICENSE). [NOTICE](NOTICE) names the third-party code the tools follow and its licence. The
licence covers these tools only: the cars, pictures and sounds they read stay their games' own, and each player
converts from their own copy.
