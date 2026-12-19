# How FH2 builds a car

What Forza Horizon 2 (PC build, `forza_durango_release_final.exe`) does with a car, read from its code and checked
against its 354 stock cars. It's the other half of [fh6-to-fh2.md](fh6-to-fh2.md): that document says what we do to
an FH6 car; this one says what the game needs. `tools/fh2_contract.py` checks a car against it.

Addresses are `game+RVA` (ImageBase 0x140000000). **Proved** means seen in the code, or holding over every stock
file; **inferred** means the cause is clear but not traced to the instruction. Everything was read statically; nothing
here has been run in the game.

## Contents

1. [The short version](#1-the-short-version)
2. [The database](#2-the-database)
3. [The car's files](#3-the-cars-files)
4. [Materials and textures](#4-materials-and-textures)
5. [What each file is for, and where an import can get it](#5-what-each-file-is-for-and-where-an-import-can-get-it)
6. [Engine sound](#6-engine-sound)
7. [What it means for the importer](#7-what-it-means-for-the-importer)
8. [Open questions](#8-open-questions)

## 1. The short version

- **A broken car rarely fails cleanly.** It crashes, loads forever, or loads with made-up numbers:
  - A model blob the reader looks up without checking (Modl, Skel, Mrph) **crashes** the asset thread.
  - A model or material that never finishes **hangs** the car: nothing in the exe ever marks a car model failed
    (the render model's state byte, +0x1C9, is only ever set to 1, 3, 4 or 5), so the scene waits for ever.
  - A database row that isn't there reads as INT_MAX or FLT_MAX, not 0 and not an error: the car **loads with
    garbage physics**.
- **So every rule has to be checked before the car reaches the game.** The game gives no message; a hang and a
  crash look the same from outside however different the causes.
- **Most rules are general.** Of the converter's in-game failures, the hangs and crashes were all one of these rules,
  found the hard way. `fh2_contract.py` now checks them on every build and on all stock cars.

## 2. The database

### 2.1 The 43 upgrade tables

The game knows a car's parts as 43 *part enums* (table at game+0x2e797f0, 32 bytes each: table name, short name, UI
category, flags; game+0x104c760 maps enum to name). Each table is keyed by one owner:

| Enums | Tables | Keyed by |
|---|---|---|
| 0–11 | Engine, Drivetrain, CarBody, Motor, Brakes, SpringDamper, AntiSway F/R, TireCompound, RearWing, RimSize F/R | `Ordinal` = the car's Id |
| 12–29 | Camshaft, Valves, Displacement, PistonsCompression, FuelSystem, Ignition, Exhaust, Intake, Flywheel, **Manifold (21)**, RestrictorPlate, OilCooling, **TurboSingle/Twin/Quad (24–26), CSC, DSC (27, 28)**, Intercooler | `EngineID` of the car's engine row |
| 30–33 | Clutch, Transmission, Driveline, Differential | `DrivetrainID` |
| 34–41 | Front/Rear bumper, Hood, SideSkirt, TireWidth F/R, Weight, ChassisStiffness | `CarBodyID` |
| 42 | MotorParts | `MotorID` |

Flags (proved): bit 8 = a **visual** part (2, 8–11, 34–41: the tables with a `RequiresGraphics` column; the graphics
build fills these from stock, game+0x1067060); bit 16 = the game reads the part's `ManufacturerID` (game+0x371d70).
Bit 0's meaning wasn't found.

### 2.2 Building a car

The `Car` class (vtable game+0x2e6b0a0):

- **Slot 7, game+0xf65ad0** loads the car, often as a background job (game+0xf4c750; the job is only marked done when
  its function returns, game+0xf5ccc0). It runs game+0xf67270: the stock part list, part levels (game+0x104b9c0),
  physics (game+0xf670d0 → game+0x1056210), CarTrackOffsets and WheelNormOffsets.
- **Slot 62, game+0xf67dc0** builds the render description (game+0xf592d0) from one INNER JOIN: Data_Car ⨝
  List_Wheels (StockWheelID) ⨝ RimSize F/R ⨝ TireWidth F/R ⨝ Brakes, by the stock part Ids.
- **Stock part list, game+0x104d5f0** (`GetStockPartId`): for enums 0–11, `SELECT Id … WHERE Ordinal = car AND
  IsStock = 1`, the **first** row, or −1. **Level is ignored.** The engine, drivetrain, body and motor rows then give
  the owners of enums 12–42 (table game+0x2e79720), looked up the same way.
- **Physics, game+0x1056210:** Data_Car (MediaName, ride heights), the 43 part Ids (stock, or the saved
  configuration), then **one aspiration part**: it walks 24, 25, 26, 27, 28, 21 (game+0x1e18b10) and keeps the
  first present. Each part row is fetched by Id (`Create{Car,Engine,Drivetrain,CarBody,Motor}PartUpgradeRecord`,
  game+0x10482f0 …); a row whose owner column isn't the car's gives NULL (logged "doesn't match part's"), which the
  readers then use unchecked (crash, inferred). Sub-builders: engine game+0x105ccf0, tyres game+0x1058a20.
- **Reads never fail.** The record set (`CRecordSet`, vtable game+0x2e7ad68) bounds-checks every read and returns
  INT_MAX (game+0x141090ea9) or FLT_MAX (game+0x141090c0d) for a missing row, column or NULL.

### 2.3 Rules (all hold on every drivable stock car but the Tesla, which has a motor)

| Rule | If broken |
|---|---|
| Exactly one stock row for enums 0–2, 4–8, 10, 11; at most one RearWing | FLT_MAX / INT_MAX physics |
| Exactly one stock engine sub-part for 12–20 and 23; drivetrain 30–33; body 34–41 (2 stock cars have 2 weight rows: the first wins) | as above |
| **Exactly one stock aspiration part among 21, 24–28** (an NA engine's is its manifold) | none: **the car never finishes loading** (the Panda, twice); two: the physics keeps the first |
| Data_Engine, Data_Drivetrain, Data_CarBody rows; the stock camshaft's torque curve; the stock tyre compound, spring/anti-roll/aero physics rows; every upgrade row's physics Ids | made-up numbers |
| The graphics JOIN returns one row | inferred: no wheels, or a stall |
| DrivetypeID in List_DriveType | read as FWD |
| MakeID → List_CarMake → List_Country | left out of the Autoshow's detail queries |
| ModelId = Id; not in TrafficCars; a Data_Car_Buckets row; a CameraOverrides row | not listed / not in car pools / default cameras |

Corrections to what we believed:

- **The exe never reads `Data_Engine.AspirationID_Stock`** (the string isn't in it). The Panda's two hangs were one
  condition: no stock aspiration part at all. `AspirationTypeId` is display, upgrade wizard and event rules only.
- **The stock manifold row is a no-op for the physics** (TorqueScale 1.0 in all 212 stock rows; the reader adds
  TorqueScale − 1). It matters only because a car needs *an* aspiration part. Where the hang itself waits wasn't
  found (not in the physics, the render description, the part levels or the upgrade list; engine audio reads the
  aspiration part levels and is the next suspect).
- The garage keeps the aspiration group {21, 24–28} to one part, drops the intercooler (29) when no forced induction
  is left, and resets the engine's sub-parts on an engine swap (game+0x2cd090).

### 2.3a Electric cars (stock data; not traced in the exe)

FH2's one electric car, the Tesla Model S (car 2101), has rows that no petrol car has, and lacks some that every
petrol car has:

- **A stock `List_UpgradeMotor` row** (enum 3) naming a `Data_Motor` row: MotorID 23, mass, inertia, graph maxima,
  RedlineRPM 16,000, a `List_TorqueCurve` (601 N m, 181 values) and an 85 kWh battery.
- **`List_UpgradeMotorParts`** (enum 42) keyed by the motor: a stock row (TorqueScale 1.0) and three upgrades (1.1,
  1.2, 1.3).
- **No `List_UpgradeEngine` rows** and so none of the engine's sub-parts; the aspiration rule doesn't apply to it.
- **`Data_Car`:** EngineConfigID 6, CylinderID 10, AspirationTypeId 8, Displacement 0. FH6's 21 electric cars have
  the same codes. `PowertrainID` is only drive type and motor placement (the `Powertrains` table holds icons).

FH6 keeps motors in the same three tables, with the same columns (plus `releaseOrder`). Its curves are in N m as
FH2's: TorqueScale times the curve's highest value equals SimPeakTorque x 100 in both games (the Tesla 601, the Ami
40). FH6 also has motor swaps (List_UpgradeMotor rows above level 0 naming other motors), which no FH2 car has. The
sound bank query reads `Data_Motor`'s MediaName beside `Data_Engine`'s (section 6).

### 2.4 Listing and the shop

- The Autoshow reads `Drivable_Data_Car` (Data_Car minus TrafficCars), `IsCarVisible(ModelId)`, LEFT JOIN List_CarMake
  (sorted by its DisplayName), Data_Car_Buckets.
- The upgrade shop builds a per-car view `View_UpgradeParts` (strings near file offset 0x1E13060). It makes up a stock
  row when the aspiration part is missing (game+0x2d4610), so the shop never shows the problem. Upgrade types show
  when there's more than one row or one non-stock row.
- The upgrade wizard (game+0x371f80) prefers `ManufacturerId 492` (Forza's own) for level-3 wings and front bumpers.
- Part removals ("remove the rear wing / bumpers") are kit rows with `RequiresGraphics = 0`: Level 4 in the wing and
  bumper tables, the car's own maker, MassDiff a few kg off, AeroPhysicsID 19 (wing) or 20 (bumper). Stock data
  (2026-11-07): FH2 has 116 such rows; 103 have no upgrade in their car's carbin, 13 have one. FH6 has the same rows,
  none of them in its carbins (all 17 in the 76-car sample). A pack copies them with FH6's RequiresGraphics and no
  carbin entry, as FH2 does. FH2 also has 62 drawn rows (`RequiresGraphics = 1`) with no carbin entry (VW Bora VR6,
  Audi S4, ...): not a crash or a hang, so the checker doesn't flag it. (Inferred from stock data, not traced in the exe.)

### 2.5 The Body Kit conversion (a second car body): shipped whole, used by no stock car

A car's body is a part like its engine: `List_UpgradeCarBody` (part enum 2, keyed by the car) names a `Data_CarBody`
row, and the eight tables of enums 34–41 are keyed by that body. Every stock car has one body. The game has the rest
of what a second one needs (all proved in the exe and the stock database; not yet seen running):

- **The shop lists it from data.** `UpgradeTypes` row 38 is part enum 2, in the Conversion area (8), fourth after
  the engine, drivetrain and aspiration swaps; its name in the English string table is "Body Kit" ("You can
  significantly alter your car's body work and stance..."). `Upgrades` has its options: 143 (level 0, the stock
  icon) and 144 (level 1). FH6 has the same three rows with the same Ids. `View_UpgradeParts` (game+0x2d3620) takes
  enums 0–11 from their tables by `Ordinal`, the car body among them (the loop runs to 12), and `View_UpgradeTypes`
  lists a type `HAVING COUNT(*) > 1 OR (COUNT(*) = 1 AND IsStock = 0)`: a second `List_UpgradeCarBody` row is enough.
  A row's option is `Upgrades.Level = 0` for a stock row, else its own level (or -1), so another body is level 1.
- **The garage swaps it.** Fitting a part (game+0x2cd090; the car's part Ids are an array at +8, 4 bytes an enum) has
  a branch for each owner: an engine (enum 0) resets the engine's parts, a drivetrain (1) the drivetrain's, and
  **the car body (2) reads its `CarBodyID` (game+0x10495a0) and sets enums 34–41 to that body's stock rows**
  (game+0x104db30: `SELECT ... WHERE CarBodyID = %u AND IsStock = 1` for each, 0x22 to 0x29). So each body needs
  exactly one stock row in each of the eight tables. `CreateCarBodyPartUpgradeRecord` refuses a part whose
  `CarBodyID` isn't the fitted body's ("CarBodyId doesn't match part's").
- **The carbin has the fields.** An upgrade record holds the part's Id and its body's Id (-1 for a part of the
  car's: the wing, and the car body itself), and a flag that is 1 on every stock record: whether its body is the
  stock one (FH6 has 0 on its other bodies' parts). FH6's cars with a second body have the car body (2) as an
  upgradable part and no plain one; a part type is never both plain and upgradable, in either game.
- **Track and tyres go with the body**: `Data_CarBody.ModelFront/RearTrackOuter` and the body's tyre width rows
  (section 6.4 of fh6-to-fh2.md).

`fh2_contract.py` checks another body's rows (a `Data_CarBody` row, one stock row in each of the eight tables).

## 3. The car's files

### 3.1 The load, in order (all proved)

1. `CarScene::Scene` (game+0x117DC10) builds `game:\media\cars\<media>\` and queues async reads (game+0x13D3CC0):
   `<media>.carbin`, `Lights.bin`, `LightPresets.bin`, and `animations\<media>.gsf` if it exists.
2. The scene's state machine (game+0x11A1910, state byte +0x80, under a time budget):
   1. wait for the carbin; no carbin: the scene fails;
   2. deserialize it (scene game+0x11AECB0, each model game+0x11ADEE0);
   3. request the carbin's skeleton `.modelbin` and the same path as `.gr2` (Granny);
   4. wait for both (either failing fails the scene) and the `.gsf` (failure = "no gsf");
   5. wait for Lights.bin and LightPresets.bin (failure is accepted);
   6. build the parts (game+0x11B3DD0, game+0x11B67E0); each render model requests its modelbin (game+0x11A0950);
   7. poll every part (`Part::Update`, game+0x1195990) until all reach state 3 (game+0x11A2560).
3. `Locators.xml` is read synchronously (game+0x119DBA0); missing = no locators.
4. The resource worker (game+0x13D6DD0) loads files; a missing file is state 6 "failed". A `ModelResource`
   (`ModelResource::Load` game+0x13F3D60 → `Model::Load` game+0x13F1D70) stays queued until every MatI's material
   instance is ready (game+0x10EF670); **there's no way out of that wait with a failure**.
5. Readiness: the render model creates its instance only when the resource reaches 4 (game+0x1195D20); a material
   instance is ready only when its parent `.materialbin` has loaded (game+0x10CCDE0). Textures (game+0x10BE910) and
   AO maps (game+0x1192590) count "failed" as done.

So: **a missing or failing modelbin or materialbin = the car loads for ever.** A missing texture is drawn with the
default texture (#1, "DebugOpaqueBlack", table game+0x10D82E0). The Panda's hang on a missing *library* AO map isn't
explained by this; the file layer inside the mounted Textures.zip may never fail the request (open question).

### 3.2 The model reader (game+0x13F1D70)

- The bundle reader (game+0x13E6A60) checks no magic or version: it assumes **Grub 1.0** (u16 blob count at 6,
  entries at 0x10).
- **Modl and Skel** are looked up unchecked: missing = crash at game+0x13E7398 / 0x13E7124 (the known crash site).
- Modl: u16 meshes, buffers, layouts, MatIs. Buffers (IndB, VerB, ConB, MBuf, Skin), VLay, MatI and Mesh blobs go
  into arrays sized by those counts, unbounded: **more = heap overflow, fewer = the model never loads**.
- ILay blobs are read unbounded into the layout array (no stock model has one).
- Mesh 1.7 (game+0x13F13C0): 0 MatI Id (found by search; −1 if none), 2 bone, 11 skin count, 12 **morph count**, 17
  IndB Id, 25 start index, 29 base vertex, 33 index count, 45 vertex count, 49 layout index, 53 VerB refs, then MBuf
  Id, Skin Id, ConB list, 5 UV transforms.
- **Mrph** is needed when any mesh's morph count > 0 (Modl ≥ 1.1); looked up unchecked: crash. In every stock mesh
  morph count > 0 exactly when the mesh has an MBuf.
- Buffers (game+0x13F2140): a 16-byte header (count, byte size, stride); the D3D buffer is made from the blob with no
  length check.
- No loader has an upper version bound: a newer blob version is read as the old layout.

### 3.3 The carbin reader (game+0x11AECB0, game+0x11ADEE0)

Fields in order by version (scene 3/5/2, model 2–15); no end-of-data check; a read past the end copies nothing. Draw
groups use bits 0–4 only; LOD flags 0 become 0x7E. Every stock carbin's bone names are in the skeleton, each at its
index. Kit and plain models carry an identity matrix and sit on `<root>` (3,868/3,868 kit models): **their vertices
are in car space**; only corner parts (wheels, brakes) carry real matrices. A mesh is drawn on `<root>` (bone 0)
only in corner parts, which their entry hangs on a hub, spindle or control arm (every 5th stock car); a body
model's meshes are on `root` or a moving part's bone. FH6 draws its skinned meshes on `<root>` (the '86 TRMNL
RX-7's mirrors, wing and exhaust): put there in a pack, they floated off the car in game, so `fh6_model.py` draws
them on `root`.

**Where the corner parts are.** 316 of the 354 stock cars keep brakes, wheels and control arms under
`scene\_library\scene\` (`brakes`, `wheels`, `undercarriage`); 38 keep some of them in folders of their own
(`scene\brakes`, `scene\wheels`, `scene\undercarriage`: the Noble M600, the Alfa 33 Stradale; 12 under
`scene\exterior\`). A platform's shared body is under `scene\_library` too (the BRZ). So a corner part is told by its
folder (`zone()` in `fh6_car.py`), never by `_library` alone: with the Noble as its base, the #55 787B's wheel was
converted to a path of its own, under FH6's car name, and the build failed on it. A brake, wheel or control arm
folder below `exterior` is a corner part's too: every model in one is hung on its corner's bone in both games
(FH6: 64 brakes, 80 wheels, 20 control arms). Made as body parts on the whole-car skeleton, FH6's '86 TRMNL RX-7's
front control arms (`Exterior/ControlArm`) stood outside its front wheels in game; its rear ones, from `_library`,
made on the base car's arms and hung by its entries, stood right.

**Draw groups** (a model entry's i32): 1 exterior, 2 cockpit, 4 shadow, 8 hood, 16 windshield reflection (FH6 adds 32,
which no FH2 model has). The hood and dashboard cameras draw only the hood group: on FH2's S15 that is the hood, its
liner and the fenders. A pack that keeps its base car's carbin kept the base's groups, so the WTAC's vented carbon hood
and its liner were drawn over the road: FH6's hood group also has its engine bay, front bumper and wide fenders.
`Model.draw_groups()` gives each model made of FH6's its FH6 sources' groups (together, bits 0-4); a pack on FH6's own
carbin has them already.

The roll cage is the chassis stiffness part's (type 41): 288 of FH2's cars draw it at level 3 only, 41 have none, 18
draw it in a plain part (every level: the Metro 6R4, the Fast & Furious cars, rally and off-road ones) and 7 at other
levels (two from stock). FH6 draws the cage of most cars at level 3 only, race cars' too (the GT-R LM's, at its stock
level 1, none). The pack's chassis rows are FH6's levels on the base car's (fh6specs: in place, the base car's row at
a level keeping its Id, else stock + 500 + k), so a level can have an Id the base car's carbin never lists, and the
game draws nothing of the part at a level the carbin doesn't list. `Model.chassis_ladder()` works those rows out;
`Model.cage_levels()` (the base car's carbin) and `Model.own_chassis()` (FH6's) give the cage a part that lists them
all, the cage at FH6's levels. Paired in order with the base car's upgrades, as the other upgradable parts are, FH6's
level 1 went on the Escort Cosworth's level 3 (its only one) and FH6's race cage was left out. fh2_contract's pack
check runs the pack's SQL and finds a cage drawn at an Id with no row.

### 3.4 The collision hull and the cameras (both FH6's, converted)

`physicsdefinition.bin` is the car's collision shape: convex hulls as point clouds in car space (`tools/fh6_physics.py`
has the byte layout, read from all 354 FH2 and 691 FH6 files, each rebuilding byte for byte). A pack that keeps its
base car's file collides as the base: the Ami kept a Sport Quattro's 4.16 m for its 2.42, the Panda 4.19 for 3.41, the
WTAC Silvia 1.68 m of width for 2.13.

- FH2 is version 20, FH6 version 31. The header (count, type, NaN inverse inertia, AABB half size, radius, centre) and
  the hull records (type 5, `flags`, point count, points x y z w) are the same. FH6 adds flag 0x800 to every hull,
  writes w = 0.0001 where FH2 has 0, zeroes the two point-offset words FH2 fills (48 and 48 + 16n), grows the half
  size by w, and ends with a map of hulls to body ids plus 16 constant bytes where FH2 has 8 zero bytes.
- 88 of FH6's 691 cars have 3-6 hulls: the map gives each its body id (0 the stock body, 100 and 200 FH6's kit
  bodies, e.g. the Integra's), so a kit body can collide as its own shape. FH2 has only the stock body's, 2 hulls on
  almost every car (1 on a few, such as the bus).
- Converting (`fh6_physics_to_fh2`): the stock body's hulls, 0x800 off, w = 0, FH2's point offsets, the bounds again,
  version 20, FH2's tail. For 114 of the 177 cars in both games that gives FH2's own file byte for byte; the other
  63 are hulls FH6 made again for the same bodies (sizes within a few cm). All 69 unpacked FH6 cars in `work\`
  convert, from the Peel P50 (1.49 m) to the bus (12.1 m).
- `fh6_car.py` writes FH6's converted hull over the base car's (`Model.physics()`) and logs both sizes.

`CameraOverrides` (hood, bumper, chase and cockpit camera offsets, by `CarId`) has the same columns in both games and
**FH6's values are in FH2's terms**: for the 176 cars in both, each column is equal in 31-100 % of them and correlates
0.86-1.0 (FH6 moved some cockpit cameras a few cm). The offsets are from locators (from the data; not traced in the
exe): the hood camera from `carLocator_hood` (FH6's Dark Horse has it 0.37 m higher and 1.00 m further back than FH2's
Mustang GT, and its hood offsets 0.43 lower and 1.23 forward: both cameras land within a few cm), the cockpit camera
from the driver's `carLocator_seatCam` (the Dark Horse's 0.14 m forward, its `CamCockpitOffsetZ` 0.14 back). The pack
takes FH6's locators (`Model.locators()`), so it takes FH6's row too (`fh6specs.py`): the base car's offsets on FH6's
locators put the Ami's cockpit camera 16 cm low. The driver's body stays where the base car's clips put it (section 5).

### 3.5 The lights (FH6's, converted)

`Lights.bin` hangs the lamps' glows and beams on the car's lamp models; `LightPresets.bin` says what each looks like.
`tools/fh6_lights.py` reads and writes both in both games (all 2,090 files byte for byte) and converts FH6's pair.
A pack that keeps its base car's pair has the base's glows where the base's lamps were (the packs' a median 6-77 cm
off its own).

- **Lights.bin** (game+0x1411add20 reads it): 0xDEADBEEF, version 1; the lamp models (u32 length, path, s16 bone);
  the lights, 76 bytes each (preset, u16 type, u16 sub, model index, then two position + quaternion transforms in car
  space: the game blends the first into the second by a per-car weight, inferred to be damage); then LOD overrides
  (72 bytes: LOD 1-5, light index, two transforms). Same container in FH6, but word 0 is a preset hash, not an index.
- **sub**: 0 always; 1 only when a per-car flag is 0, 2 only when it's 1 (game+0x14118f230). Headlights have a short
  sub-1 beam and a long sub-2 beam; the red ground spot under the brake lights is sub 2. What the flag is isn't
  proved (likely player-car quality).
- **The bone** is an index into the car's skeleton (`<media>_skeleton.modelbin`), 1 its root: on the 177 cars in both
  games 911 of 921 lamps name the same bone in each (112 at another index). Pop-up and trunk lamps sit on their
  bones (`boneHeadlightL`, `boneTrunk`), so their glows move with them. The converter maps FH6's by name to the base
  car's skeleton, as the model converter maps the meshes.
- **One beam a side**: FH6 often hangs both sides' lights on one lamp's model (the Temerario: every headlight
  light on `headlightl_a`). The converter keeps one main long beam for each lamp model, light type and side of
  the car; keyed by model and type alone, the right headlamp lost its beam (78 of 705 FH6 cars, 2026-12-15).
- **A row of glows FH6 draws as one light gets FH2's LED glows** (`fh6_lights.led_rows()`, 2026-12-16;
  `FH2_LED_ROWS=0` leaves them as the tables chose). FH6 lays most tail, brake, turn and daytime lamps' glows in a
  row whose glows overlap (their spacing under a fifth of their size on 451 of 494 such lamps), and its large soft
  glows make the lamp one piece. For some the tables chose FH2's lone bulb glow (the M2 Competition's: size 0.045,
  peak 0.72), each drawn as a bright blob. FH2 can't draw FH6's kind of glow; on the Furai, in game the same day:
  - FH2's soft glows (a halo with a bright core) showed each core as a dot;
  - halos at FH6's size scaled by a tenth flooded the back of the car red: FH2 doesn't share a glow's light over its
    size, so a halo ten times as wide gives a hundred times the light;
  - halos at FH2's size laid closer still each showed as a dot.

  FH2's own LED lamps (the BMW M235i's light bars, the One-77, the V12 Vantage S) do it the other way: small glows
  whose peak is capped (`Glow_Element_GlowPeakBrightness` 0.0001), so they all but vanish up close and the lit lamp
  gives the look. Such a row now gets FH2's commonest capped preset of its light type on its own lamps with three or
  more glows (`tools/fh2_led_glows.json`), in the lamp's colour, where FH6 has
  its glows. Over 537 source cars this changes 563 lamps on 115 cars; light counts don't change.

  Over a lamp whose FH6 glows are its big haze glows (size 1 or more) go a few faint, wide halos as well, standing in
  for FH6's bloom (`FH2_LAMP_HALO=0` leaves them out): FH6's size at FH2's scale (a tenth, within 0.1 to 0.3), no
  more than half their size apart, a twentieth of the light that flooded the car per FH6 glow, and their peak
  capped at half their brightness. FH2 draws such a capped wide glow as a soft glow round the lamp, not a spot (the
  Furai and the M2 Competition in game, 2026-12-16: "They look much better"). 67 of 537 source cars get them, 444
  halos in all, every car within FH2's limits.
- **A light's position is in car space with its lamp at rest; its rotation is in its bone's frame** (inferred from
  the data, not traced): FH6's '92 RX-7 and Starion store their pop-up beams 10 and 5 deg down on bones turned 46 and
  54 deg at rest, which makes them 56 and 59 deg down with the lamps shut, as their lenses face (FH2's FD: its lens 60
  deg down, its beams 53 and 63, on an unturned bone); on bones turned a few degrees (850CSi, Trans Am, 944) FH6's
  beams are within 5 deg of FH2's. The pack keeps the base car's bones, unturned, so the RX-7's beams, raised 57 deg
  by the base's clip, pointed 47 deg up and lit the overpasses. `convert_car(bone_turn=)` turns each light on a bone
  by FH6's rest orientation relative to the pack's (`Model.lights()`): the RX-7's beams now rise to 1 deg up.
- **Types** are the light controllers (FH2's exe names all 71, from 0 BrakeLight to 70 Null). FH6's are FH2's but for
  three: its 70 (indicator) is FH2's 20 or 21 by side, its 71 FH2's 17 (high beam), its 17 FH2's 37 (separate high
  beam) (on the cars in both, lights at the same spot on the same lamp: 504/504, 162/162, 106/110).
- **LightPresets.bin** ("LDFB", version 1 in FH2, 3 in FH6 with a table of hashes): entries of {tag, length, data}
  fields, 64 tags named in FH2's exe. FH6's values are in physical units (spot intensity 1000-10000 for FH2's up to
  1, ranges to 350 m, shadows, light shapes and projection textures FH2 hasn't got), so FH6's can't be copied:
  FH2's presets are per-car copies of 71 templates, and the converter picks the template FH2 used for the same FH6
  preset and role (the same as FH2's own for 66.8 % of lights; FH2's authors varied it too).
- FH6 also stacks near and far glows (merged into one), lights interiors, plates and light bars with spot lights FH2's
  cars don't have, and adds two fill beams per headlight (all left out).
- A mod car can have one always-on spot per headlight (type 13, sub 0) and no short and long beam at all: an M4 GT3
  mod's, a 70 degree cone 65 m long. Left out with the other sub 0 spots, its lamps glowed and lit nothing. On a
  car with no sub 1 or 2 beam of the type, a sub 0 headlight or high beam spot that points forward becomes FH2's
  short and long beam, both, where it is (`fh6_lights.convert_car()`, `LONE_BEAM_TYPES`). FH2's two headlights
  differ, and so do these: the left lamp gets the longer, narrower pair (18 m, and 120 m at 88 degrees), the right
  the shorter, wider pair (15 m, and 50 m at 99 degrees). A car with beams keeps its sub 0 headlight spots out as
  before (the game's cars light the cabin and the number plate with them).
- On the 165 cars in both games the converted lights land within 1 mm of FH2's with the same type and sub for 88 % of
  what FH6 kept (FH6 moved, added or removed about a quarter); all 691 FH6 cars convert.
- `fh6_car.py` puts each FH6 lamp model's lights on the pack model it was made into (`Model.lights()`); lights on
  models the pack hasn't got (kits it didn't convert) are left out and logged.

### 3.6 Factory colours, livery masks and Forzavista pins (FH6's, converted)

`tools/fh6_colours.py` reads and writes all three in both games and converts FH6's.

- **ManufacturerColors.bin**: a Grub bundle with one MNCL blob (FH2 Grub 1.0 / MNCL 1.0, FH6 1.1 / 2.0). Per colour,
  entries of zones, a preview colour (sRGB, the same in both games) and a paint material path. FH2's zones are a u16
  bit mask (body, hood, mirrors and wing 29; stripes 2; secondary 3840; tertiary 61440); FH6 names them, with zones
  FH2 hasn't got (Override, Stripes3, Wheel). FH6's paints are a library FH2 doesn't share (9 names in common), so
  each converted colour gets FH2's library paint of the same preview colour where there is one, else a paint of the
  pack's own made from a stock paint of its kind in that colour, under `Materials/CarColors` (421 of FH2's own
  factory paths are in their cars' zips). No game has colour names in it. FH2 cars have at most 28 colours.
- **A base livery paint**: a factory paint that reads a picture, so the body comes painted in a pattern. 14 FH2
  cars have one of their own (the TF and FF cars' `Materials\CarColors\<car>_BaseLivery.materialbin`):
  `carpaint_standard` with `LiverySwitchBool` and `CH1DiffuseTextureSwitchBool` on and the picture in 0x10350bbc
  (the car's `Textures\Livery\..._livery_001_diff`, BC7). It reads the picture through TEXCOORD0: on those cars
  most painted panels have the livery layout in TEXCOORD0 as well as TEXCOORD3 (60 to 87 % of vertices; 0 to 2 %
  on ordinary cars). FH6 has the same thing on 64 cars (`materials\carcolors\<car>_base_livery.materialbin`,
  `car_automotive_paint` reading a `_BaseColorAlpha` picture of the car's own), also through TEXCOORD0: the #55
  787B's blue, yellow and black makes sense on its body in that set alone. A pack kept a plain paint of the preview
  colour for it, so the 787B came out all blue; `colours()` now makes FH2's base livery paint (a copy of the Aston
  DBS TF's) with the map made from FH6's picture.
  <!-- shortcut: the picture's alpha is not used (CH1AlphaSwitchBool stays off); look at it when a car's base
  livery picture has see-through parts -->
- **Livery masks** (`LiveryMasks\Masks.xml` and a BC4 mask per projection): each mask is the body's panels drawn in
  the livery UV layout, the models' TEXCOORD3 (99 % of body vertices land on a lit pixel), which FH6 keeps as FH2's
  and the converted models keep as FH6's. FH6's atlas is 2048 wide, FH2's 1024 in its left half and the windows in
  the right; the converter takes the left half and leaves out the five window projections. Masks.xml's numbers are
  atlas pixels from the centre.
- **Damage masks** (`Textures\Damage\splatterMask` and `impactMask`, BC1, 2048 x 2048): the body in the same livery
  layout. The splatter mask is how soon a place gets dirty: on 19 stock cars its level follows the height above the
  ground alone (236 up to 0.1 m, 143 at 0.3 m, 24 at 0.5 m, 0 from 0.65 m), with speckles and streaks behind the
  wheels. FH6 keeps that picture in the green channel of its own splatter mask (256 or 512 pixels on most cars; on 24
  cars both games have, correlation 1.00 on most), and its impact mask is FH2's as it is. 94 of FH6's 691 cars have no
  splatter mask and 17 no impact mask: the converter writes a plain one (never dirty, never scratched) rather than
  keep the base car's, which is drawn for another body.
- **`<media>.avpins`** (Forzavista): XML deltas on a template in `media\cars\_library`, positions in metres in the
  named locator's frame. FH6's are FH2's plus customise pins and attributes FH2 hasn't got, a byte-order mark, and no
  template on most cars (they then add to and remove from Default); the converter writes FH2's form.
- `fh6_car.py`: `Model.colours()`, `Model.masks()`, `Model.damage_masks()`, `Model.avpins()`.

### 3.7 The dash displays (FH6's page, converted)

A car's digital displays are one XAML page, `UI\<car>.xaml`, which the game renders at 1280 x 720; each screen mesh
(material `interiorengine/digitalgauge`, which FH6's `digitalscreen` becomes) shows the part of it its first UV set
covers. `Data_Car.GaugeID` is -1 on every car in both games: the page is used because it's there. 204 of FH2's 354
cars have one, 493 of FH6's 691.

- FH6's pages are the same system: all 1280 x 720, FH2's bindings (Speed, Tach, Gear, Odometer, TripMeter, Fuel, Time,
  ExternalTemp, GAccelX/Y, lap times...), `DigitalGaugeConfig`, `StoryboardController` (a 1 s storyboard sought to a
  binding's fraction) and the same five dash fonts (`media\ui\Fonts.zip`; they have digits, punctuation and P R N D
  only). What FH2 hasn't got: `FastTextBlock` (490 pages; FH2's `TextBlock` takes its attributes), the `BindingGroup`
  property element and `FillProgress`. Every other element FH6 uses is named in FH2's exe (`ed:Arc` and its
  `ArcThickness`, `StartAngle`, `EndAngle`; gradients; easing functions; boolean and thickness animations); the
  exe has none of the namespace URIs, so types are found by name.
- Pictures: FH6's are BC7 with straight alpha, FH2's 32-bit RGBA, premultiplied, one mip, 2D tiled when they hold a
  64 x 32 macro tile, else 1D (`swatchbin.new_ui()` writes any size; it rewrites all 976 stock ones byte for byte).
  Pages name them `game:/media/cars/<car>/UI/Textures/<name>.png` (20 FH6 pages also `Textures/<name>.png`).
- `tools/fh6_dash.py` ports a page (all 493 of FH6's do, checked offline); `fh6_car.py` puts it in the pack
  (`Model.dash()`), with its pictures, for the FH6 screens it was made for. A car whose page can't be ported, or with
  screens and no page, gets a plain page on its largest screen (speed, gear, an rpm bar with its red zone). How FH2
  draws `ed:Arc` and the other elements no FH2 page uses is still to be seen in game.

### 3.8 Moving parts: the Granny files, and FH6's pivots

`tools/granny/` reads and writes FH2's Granny 2 files (version 7, 64-bit): `oodle1.py` decodes Oodle1 sections
(rebuilt from the exe's decompressor, game+0x1F6EB0; every one of the game's 9,462 compressed sections in driver clips,
car skeletons and driver bodies decodes to its stated size), `gr2.py` reads the object tree and re-emits a file
uncompressed (CRC at 0x28 = crc32 of the file from 0x68), `gr2write.py` writes a tree (103 files round-trip byte for
byte), `curves.py` samples every curve format the clips use. A car's part clips (`Animations\*.gr2`) are stored
uncompressed; its `scene\<car>_skeleton.gr2` and driver clips are Oodle1. The game reads stored sections.
Members of one object can share a name (3ds Max's extra data on a bone has dozens named `??`): the reader keeps
the first under its name and the k-th after it under name + NUL + k, and the writer writes each back under its own
name. Kept under one key, the Diablo SV '97's skeleton couldn't be written.

- A part clip has one track per bone it moves: rotation keys that are the bone's whole local orientation (rest times
  the turn), position keys relative to the bone's parent in `skeleton.gr2` (often a gr2-only bone such as
  `root_boneHeadlightL`). Doors, hoods, trunks, pop-up lamps, wipers and needles turn about one axis; some panels
  slide instead (the Metro 6R4's hood goes 10 m up).
- FH2 plays a part's clips on the bones below its group bone only: the one bone below `root` its moved bones hang
  from, `root_bone<part>` (685 of 690 stock clips, every 6th car; the Cobra's doors and a Scirocco wiper clip are
  the rest). FH6's '86 TRMNL RX-7 hangs its pop-up lamps straight from `root`, with no group bone, and they stayed
  shut in game: `fh6_skeleton.py` puts such bones below the state machine car's group bone for the clip,
  standing where they stood.
- `skeleton.gr2`'s InverseWorldTransform is inverse(world) transposed (row vectors), within 1e-6 on every bone of
  five cars; `skeleton.modelbin` and a copy in every model hold the bones' local matrices (row vectors).
- Mesh vertices are in their bone's frame. Lights.bin's lights are at car-space places and follow their bone's
  movement from rest (the RX-7's pop-up glows sit at car-space places on bone 21); their rotations are in the bone's
  frame (section 3.5).
- **FH6's own clips** (`tools/fh6_mojo.py`): a car's `Scene\animations\Mojo\` holds `skeleton.skeld` (bones by
  FNV-1a 64 name hash, parents, rest translation and quaternion local to the parent; world poses equal the modelbin
  skeleton's) and `clip\carclips_<n>.clipd`, every clip of the car keyed by FNV-1a 32 of its lower-cased name, which
  is FH2's (`headlightl_open`). Each clip holds an ACL 2.1 compressed_tracks buffer (uniformly sampled at 30 Hz,
  rotation, translation and scale per bone) and the FNV-1a 64 hash of each track's bone. Part clips are additive (a
  local delta D on the rest B: rotation q_B q_D, translation t_B + q_B (x) t_D), gauge clips absolute. Checked
  against FH2's own clips on the 175 cars both games have: 95 % of part tracks within 1 deg (median 0.002), the
  944's lamps 64.000 against 64.003; the rest are clips FH6 re-made, wipers mostly.
- **How far a part opens, and about what**: the base car's clip can differ from FH6's (the FD's lamps rise 57.3 deg,
  FH6's RX-7's 47.4), and FH6's parts slide a little as they turn, so they turn about a line off the bone's origin
  (the RX-7's lamps: 3.2 cm below and 3.9 cm ahead of it, the path within 4.2 mm of turning about that line; its
  doors 3.8 cm outboard, its trunk 3.0 cm up). For the parts in `car_bones.FH6_TURNS` (pop-up lamps, doors, hoods,
  trunks) the bone goes to FH6's hinge line instead of FH6's bone origin, and each orientation control of the base
  clips is made FH6's turn about FH6's axis, as far through it as the base clip is through its own (its sampled turn
  about its own axis): the clip ends exactly at FH6's angle and keeps the base car's length and easing (the RX-7
  pack's lamps rise 47.35 and 47.46 deg in the FD's 0.4 s; seen right in the game). FH6's axis gives the direction,
  so a part FH6 opens the other way about its hinge than the base's (30 of 380 tracks over 69 cars: the Ami's
  rear-hinged door, front-hinged hoods on a rear-hinged base) needs no swing test, and what the clip turns below it
  is turned the other way too. A base clip's own slide on such a bone is taken out. A clip keeps the base car's turns
  when a bone in it that FH6 turns doesn't turn about one hinge (its path more than 1 cm off one, or its axis
  moving more than 2 deg): gas struts aimed at a moving point (the Huracan EVO's hood, the McLaren F1's doors and
  trunk), the AMG One's doors, the 962's trunk; half on FH6's turn and half on the base's, a strut would come
  apart.
- **A pack's moving parts turned about the base car's pivots**, since it keeps the base's skeleton and clips while its
  parts are FH6's, drawn where FH6 has them: the RX-7's pop-up lamps (pivot 15 cm off) rose 4 cm and went 8 cm forward,
  its wipers (62 cm off: FH6 lays them out the other way round) swept along the cowl, its needles turned 10 cm off
  their dials. `tools/car_bones.py` (`Model.pivots()`) moves each bone a base clip animates that FH6's skeleton has to
  FH6's pivot, across the clip's axis only (along a hinge's own axis it makes no difference: the Huracan's hood bones
  are 76 cm apart along it), in the clips, both skeletons and every model's copy, and moves the meshes on every bone
  whose place changed back by as much, so nothing moves at rest (checked: 0.000 mm on 9 packs). FH6 keeps parts on
  different bones in one vertex buffer (both doors; needles beside the dash), so vertices move mesh by mesh. A
  vertex that meshes on differently moving bones share can't be moved, and no pivot of the car is moved then; meshes
  that are never drawn (LOD flags 0: the models the importer hides) are passed over, so a hidden model no longer
  stops it (the Portofino's and the 620R's showroom LODs did).
- **Which way a part opens**: on FH2's own cars every door swings away from the car's middle and every hood, trunk,
  pop-up lamp and wiper goes up at the clip's widest turn (84 of 84 tracks follow the turn the test computes; only
  strut, aim and blade helpers don't). Where FH6's part would go the other way about its own pivot (the Ami's left
  door, hinged at the back: the Ami has the same door on both sides; the RX-7's mirrored wipers), the clip is turned
  the other way about the rest: each rotation control q becomes q0 . conj(q0^-1 . q), exact on a B-spline, written as
  float keys (DaK32fC32f, which FH2's own clips use 1,878 times). Needles keep the base car's direction.
- **Gauges by value** (`car_bones.gauge_scales()`, 2026-12-15): neither game plays a gauge clip at a fixed rate.
  FH2's state machine (`Animations\<car>.gsf`, a Granny file) has a parameters node `gauges` (tach in 1,000 rpm,
  speed in mph, fuel 0 to 1, each with a MinValue and MaxValue; the game feeds `gauges:tach`, `gauges:speed` and the
  rest, game+0xf7c0e2) and, for each gauge, a timeselect node whose pose is the clip (`tachometer`, `speedometer`,
  `fuel`, `boost`) and whose time, a share of the clip, comes from the value through a linear equation (A = 1 over
  the full scale: the 2015 M2's tach 1/7, speedo 1/160) or a linear remap (points in 65,535ths: bent dials). Of 354
  stock cars about two in three use the equation. FH6 has the same in `MojoConfig.xml`: a `GaugeNormaliser` for
  each gauge, points from the value to the share of the clip, often bent (the M2 Competition's tach reaches 0.187
  of its clip at 1,000 rpm, then 0.104 a thousand). On 45 cars both games have (107 dials) the two rules put the
  needle a median 0.0 degrees apart. So a converted car gets FH6's clip laid out evenly in the gauge's value
  through FH6's curve, and the pack's `.gsf` the full scale of FH6's dial: the parameter's MaxValue, the equation's
  A, or a remap made a straight line. The file is the base car's byte for byte but for those values and its CRC.
  Before this the needles kept the base car's scale under FH6's dial (the M2 Competition: 117 mph shown 16 degrees
  too far, 5,200 rpm 29 degrees). A graph with no parameter found, one that doesn't start at 0 or a time in
  seconds is left and named in the build's report. FH5's and Forza Motorsport's cars carry FH2's kind of files
  (their own `.gsf` and clips, 32-bit Granny files with compressed sections the tools don't read), so their
  needles still keep the base car's scale.
- The RX-7 after the move: pop-up lamps rise 19 cm (6 cm forward), wipers sweep 23 cm up the glass.
- **Wipers by what they do** (`fh6_model.wiper_pairs()`, used by the model step and car_bones alike): FH2's cars spell
  their wiper bones 60 ways (boneWiperM, boneWiperL_blade, bone_wiperBladeL, boneWiperLblade ...), FH6 calls a middle
  wiper boneWiperC, and matched by name 109 of 512 cars built had a wiper pivot fixed to root or a parent: drawn, never
  moving (the Panda on the Metro 6R4 and the Escort Cosworth). Each FH6 wiper pivot the base car hasn't got by name
  takes a free base pivot of the same end (front or rear), within 60 cm, the same side first, then the nearest; one to
  one, since two wipers on one pivot would swing one about the other's. 70 of the 109 get one (74 of 139 pivots); the
  rest are on base cars with no wiper there (the 330 P4, a rear wiper on a car with none) and stay still.

### 3.9 The driver

Each car has 13 driver clips, `scene\Drivers\default\*.gr2` (Oodle1): idle, leftRightTurn, fingerIdle1-3,
shiftUp/Down, shiftWheelUp/Down, rightHandBrakeON/OFF, 321DriverCin, postRaceDriverCin; 130 tracks, 1/60 s steps,
degree-2 curves. The seven driver bodies (`media\drivers\*.zip`) share 80 core bones (a standing T-pose at rest),
among them the steering wheel chain root_boneSteeringWheel, boneSteeringWheel, boneSteeringWheelSpindle.

- **The clips place the body**: the Hips track carries the car's seat (the Audi's (-0.329, 0.317, -0.234), the
  right-hand-drive RX-7's (+0.371, 0.274, -0.210): no mirroring in code). On every car Hips sits at about (0, -0.53,
  +0.15) from the driver-side seat camera locator (2-8 cm spread over 336 cars), and the clips' wheel hub within 5 cm
  of carLocator_steeringWheel on 278 of them. Idle hands hold the rim at 9:15.
- leftRightTurn turns the spindle linearly from 90 degrees left (t=0) to 90 right (t=4.167 s); the hands follow 1:1.
- FH6 poses its drivers otherwise (IKAnchorBones.xml: anchor_butt, hands, pedals, recline per car): on the cars in
  both games FH6's hub is FH2's clips' to the mm, but its seat anchor sits 7-21 cm below FH2's Hips and its seat
  camera locator elsewhere too (FH6's own offsets make up for it: 11 cm lower on the same RX-7).
- So a pack's driver goes by the wheel: `Model.driver()` moves the Hips and root_boneSteeringWheel tracks of all 13
  clips by FH6's hub less the base car's (exact, uncompressed), and the steering wheel stays where FH6 has it
  (`steer_fix()` only turns it to the base car's tilt and sizes it to its grip). The hands hold FH6's wheel; the body
  sits as the base car's posture puts it from there (the Ami's driver 15 cm higher and 8 cm further right, as it
  looked wrong in game). Where the base car's seat is far from FH6's relative to the wheel (the WTAC Silvia's wheel
  is 19 cm nearer its driver than the Spec-R's), the body can't be right without posing the arms (IK), for which
  neither game gives a seat both agree on.

## 4. Materials and textures

### 4.1 Three layers (all proved)

- **Shader** (`.shaderbin`, game+0x1139A10): `BLEN` meta → +0x200 blend (transparent pass), +0x201 alpha-test default;
  `DFPR` defaults; maps from parameter hash to constant-buffer offset (CBMP), texture register (TXMP), sampler.
- **Library material** (`.materialbin`, game+0x10DB1C0): shader path, `ATST`, `MTPR` records.
- **MatI** (in the car's modelbin, game+0x10E1D50): material path, `ATST`, `MTPR` records.
- Each layer copies the one below and applies its own records (Shader::Build game+0x1150290, Material::Build
  game+0x10F1350, MaterialInstance::Build game+0x10F15B0). **A MatI can set any parameter its shader declares.** An
  unknown hash is skipped; the record's size comes from its type, not checked against the shader (a wrong type
  overwrites the neighbours).
- MTPR records: u8 count; each u8 major, u8 minor, u32 hash, u8 type: 0 Vector, 1 Color, 2 Float, 3 Bool, 4 Int,
  5 Swizzle, 6 Texture2D, 7 Sampler, 8 ColorGradient, 9 FunctionRange, 11 Vector2.
- Texture records give a path (≥ 2.0 also an Id); cars load by path text (the only Id fix-up handler is the track's).
  The MTPR tail words are only a fast equality reject: stale ones are harmless (as we found).
- The parameter names come from the shaders' DXBC reflection (`media\_library\Shaders.zip`); 886 hash → name pairs
  are in the research scratch (`mats\names.json`, `shader_params.txt`).

### 4.2 Passes

- shader BLEN[0] set → transparent pass, **dual-source blend** (src ONE + dest × SRC1_COLOR: glass writes premultiplied
  colour and a transmittance; `GlassColorColorParam` tints the transmittance);
- else `ATST` (MatI's, else the library's, else the shader's, game+0x10DA540) → **alpha-to-coverage**
  (OpaqueAlphaToCoverage, game+0x13A2E3C);
- else opaque.
- **There's no alpha blending for non-glass materials, and no alpha threshold**: coverage follows alpha, so a fine grille
  whose small mips average 29 % metal draws 29 % coverage and fades. (Our docs said "blends"; it's coverage.)
- No two-sided flag (cull mode is per pass, inferred); no per-material sampler or mip bias on the main maps.
- FH6 decides its cut-outs by a parameter a car's MatI can set (`AlphaTransparencyBool`), not by `ATST` alone. How
  the importer's stand-ins keep or change a MatI's pass, measured over 59 cars, is in `fh6-to-fh2.md` 4.15.

### 4.3 Grilles, glass, gauges

- The grille shader `ch1diffnormglossalphaemissive` writes `o0.w = AlphaTexture(UV0 × AlphaTiling).x × g_AlphaScalar`
  when `CH1OpacityMaskSwitchBool` is on, else 1. Our "filled twin" differs from the grille only by ATST 1→0,
  CH1OpacityMaskSwitchBool 1→0 and NormalHeightScale 5→−4: **the same material with three parameters set**.
- CH1 shaders have per-texture tiling (vec2 `AlphaTiling`, `NormalTiling`, …), CH2 shaders `uTile`/`vTile`.
- FH6 and FH2 share the hashes of `GlassColorColorParam` (0x1925d9bf) and `EmissiveColorColorParam` (0x21ec1e4d).
- Gauges: `gauges_diffemissivelerp` with DiffuseATexture, EmissiveTexture, CH1EmissiveMapSwitchBool,
  EmissiveColorColorParam.
- A dial map's alpha is its opacity in FH2 (`int_gauges`; 324 of FH2's 372 stock dial maps opaque); FH6's
  `gaugeface_ch1` doesn't read it so: 130 of FH6's 378 day pictures are partly or wholly see-through, the 2002 Silvia
  Spec-R's alpha 0 everywhere, and its dials showed the road through the dash. `Model.gauge_maps()` makes the day map
  opaque.

### 4.4 Badges (FH6's own, converted)

FH2 has no badge logic: a badge is a MatI naming its pictures, and the game draws what it names. Its own cars' badges
are either library badge materials (`badges/*.materialbin`, shaders `badge_metal_ch1normalglossopacitylocalao` and
`badge_clc_diffusemetallerpch1masknorm`, their pictures in the library) or emblem MatIs on generic materials naming emblem
pictures: `int_strdsymbols_007` (931 stock MatIs: DiffuseATexture, AlphaTexture), `int_symbolscustom_001` (617: also
NormalTexture), `plastic_embossed_alpha` (483: NormalTexture, AlphaTexture, colour `DiffuseColorGroupColorParam`),
`metalpainted_alpha` (315), `chrome_alpha` (483: colour `F0aVector4`/`F0bVector4`), `symbols_emissive` (81, lit). Emblem
maps read TEXCOORD0; opacity is alpha-to-coverage. Their library defaults are `defaultch1_*` placeholders and green, so a
copy must set every map and the colour.

FH6's badges (`label_ch1`, `label_metallic_ch1`, `mfr_badge_ch1`, `mfr_wheel_badge_ch1`, `mfr_fabric_ch1`, carbon badge
plates, detail patterns reading an emblem) read the car's own pictures: a shape (`_alpha`, BC4), a relief (`_nrml`, BC5)
and sometimes a colour picture (`_basecoloralpha`, BC7). The material map's stand-ins read none of them (the GTD's badges
came out bare carbon and aluminium plates). `fh6_badges.py` makes each a copy of a stock emblem MatI of its class
(lit, printed, clc, colour, metal, flat: by what it shows) naming FH6's pictures converted into the pack
(`Textures/Badges/Swatches`): the shape BC4 as it is, the relief RGBA8 linear (FH2's emblem normals are RGBA8: XY as
FH6's, Z rebuilt, A the shape; on 162 of 185 emblems in both libraries XY are identical), the colour BC7 sRGB as it
is. Colours are the same linear values in both games (321 pairs: 172 within 0.05); gloss = 1 − roughness and the relief
height are rules (no relation in the pairs). Every new picture's GUID is in its name and its header.

FH6's MTPR records: `03 04`, u32 hash, u8 flag, a second u32 only when the flag is 1, u8 type, a 16-byte GUID, the value
(+28 with the flag, +24 without: 252 of 131,097 MatI records in 69 cars have none).

### 4.5 Textures (game+0x10DBB90)

TXCB 2.0: data copied raw (alignment = bits 28–31 of the u32 at TXCH+31); width/height/depth u16 at +16/+18/+20; bit 26
3D, bit 25 cube; format bits 5–10: 0 BC1, 1 BC2, 2 BC3, 3 BC4, 4 BC4 SNORM, 5 BC5, 6 BC5 SNORM, 7/8 BC6H UF/SF,
9 BC7, 10 RGBA32F, **11 RGBA16 (UNORM)**, **12 RGBA16F**, 13 RGBA8, 14 B5G6R5, 15 B5G5R5A1, 19 R8, 20 A8. sRGB when
byte +33 is 0x12 (BC1/2/3/7 and RGBA8 only). **No size check**: a header that doesn't match its data is read as
garbage. (swatchbin.py's table has 11 as RGBA16F: wrong, but no car texture uses 11 or 12.)

### 4.6 AO maps: what FH2 bakes and FH6 doesn't

An AO map is one 8-bit channel a model reads through TEXCOORD2 (255 open, 0 shut; the carbin names each model's).
The two games bake different things into it:

- **FH2: how much of the sky a point sees, past the ground and the whole car.** On 40 stock cars (3.1 million
  exterior vertices) an open surface's level follows its tilt almost in a line, about 250 facing up, 150 upright, 70
  facing down, and the same tilt is darker low on the car than high. Rays cast from each vertex against the car's
  voxelised shell and an endless ground plane (`tools/fh6_ao.py`) follow the stock maps closely: on 20 cars' painted
  panels (527,000 points) the share of rays that get out correlates 0.82 with the car's own map (over 0.9 on the
  DB5, M1, D-type, Corvette GS), nearly linearly (TONE: a door, at 0.5, is 144). Maps of panels that meet agree
  where they meet. They never go black on paint (62 at the least).
- **FH6: close-range detail only.** Its body panels are 250 all over whatever their tilt (the S15: body 254, fenders
  253, bumper 249 against FH2's 135, 104, 82), its engine bay 188: each part is baked without the rest of the car
  and without ground, and its renderer shades the rest as it draws. On the S15's body, which both games have, FH6's
  map has no correlation with FH2's at the same points (-0.03); the tilt alone has 0.75.

So an FH6 map read as it is leaves a car flat white in FH2, and one levelled to the base car's map (quantile to
quantile, as the converter did) turns each near-flat panel into one grey of its own, with a step wherever two
panels with different maps meet (the S15 pack: door 148 | body 90), which looks like a gradient across the car.

The converter now makes FH2's term itself (`Model.ao()`, `fh6_ao.shade_image()`): for every AO map a painted model
reads, each vertex's visibility on the car as it leaves the Autoshow (its exterior models at the carbin's places, no
wheels; an upgrade's part on the car with it fitted in place of the part of its kind), turned into FH2's level by
TONE, painted into the map through the models' AO coordinates and spread into the gutter, and multiplied by FH6's
own map. The level is a function of place and tilt on one car, so panels agree at their seams whatever maps they
read. Maps no painted model reads (lamps, undercarriage, wheels) are still levelled to the base car's.

**Cabins.** FH2's cabins are baked the same way, with the glass taken as open: over 37 stock cars' cabins (1.42
million points) the map follows the sky a point sees past the car without its glass (correlation 0.59; 0.54 to 0.75
a car). A point that sees none is 11 of 255 (median), a seat about 30, the dash top under the windscreen about 190.
FH6 keeps two kinds of cabin map, and what tells them apart is their level where a cabin point sees no sky:

- **The whole shading, as FH2's** (0 to 65 there; 28 of 45 cars surveyed). On nine cars both games have these are
  FH2's own picture (correlation 0.8 to 0.98), and levelled to the base car's map they land within 10 to 25 of 255
  of it. They are still levelled.
- **The detail alone, at 256 or 512 texels a side** (over 100 there; 12 of the 45, most of them Motorsport's cars
  and FH6's newest: the Temerario's seats are 234, its dash 135). Levelled, these came out lightest wherever FH6's
  detail map is open, not where the sky is, and in blotches (the map's blocks stretched up to fourfold): the
  Temerario's console, armrest and dash strip drew two to five times lighter than the Huracan's, and at night stood
  out lit beside dark seats (seen in game 2026-12-16). They are now shaded as FH2's own (`Model.ao_cabin()`): each
  point's visibility on the car with its cabin in it and its glass left out, turned into FH2's level by
  `fh6_ao.TONE_CABIN` (stock cabins' median at each visibility), times FH6's map over its open level. The
  Temerario's cabin then follows stock cabins' levels (11 where no sky is seen, 36 at 0.1, 101 at 0.5).
- Between the two (5 of the 45) a map is a blend of both. `FH2_AO_CABIN=0` levels every cabin map, as before.

## 5. What each file is for, and where an import can get it

a = can be built from the FH6 car; b = from FH6 data plus an FH2 template; c = must come from an FH2 car.

| File | What the game does with it | FH6 has | Verdict | If borrowed from another car |
|---|---|---|---|---|
| carbin | model list, placement, bone, LOD, paint zones, AO, upgrades | carbin v7 (`carbin.fh6_to_fh2`) | a | its side markers, lamps, AO and part Ids drawn on FH6's body |
| models | meshes on bones | modelbins | a (materials b) | — |
| corner parts | placed by carbin matrices | `Scene\_library` | a | its calipers off FH6's hubs |
| skeleton.modelbin | bone tree | contains FH2's bones (median 100 %; 145 of 177 shared cars within 1 cm) plus driver anchors | a | parts pivot on its hinges |
| skeleton.gr2, `Animations\*.gsf/*.gr2` | doors, hood, trunk, gauges, wipers (game+0xf7bcc0) | Mojo clips (another system) | c (b by patching the uncompressed part clips) | hinges and needles on its pivots |
| driver clips `scene\Drivers\default\*.gr2` | **the body and hands, baked per car** (13 clips, Oodle1; `$(DriverAnimFolder)` game+0x138fe63; no IK node anywhere) | IK anchors in the skeleton | b (3.9: moved to FH6's wheel) | hands miss FH6's wheel |
| Locators.xml | shift/handbrake switches (game+0xf7c880), driver head (game+0xf7a2e0), exhaust flames, cinematics | same layout | b | cameras and flames at its positions |
| Lights.bin, LightPresets.bin | glows per lamp model (game+0x117e606), beam presets | same container; FH6's presets in other units (3.5) | b (`fh6_lights.py`: FH2's preset templates) | glows at its lamps; FH6 kit lamps dark |
| physicsdefinition.bin | collision hull (with the database ride heights) | version 31 of the same file (3.4) | a (`fh6_physics.py`) | collides as its shape |
| ManufacturerColors.bin, Masks.xml + masks, .avpins | factory colours, livery projection, Autovista | same kinds (3.6) | b (`fh6_colours.py`: FH2 paints) | wrong palette; vinyls misplaced |
| textures | through MatI paths | `Textures\*` | b | its AO/wiper masks |
| `UI\*.xaml` | dash page | the same system (3.7) | a (`fh6_dash.py`) | dash misaligned |
| CameraOverrides row | cockpit/hood/chase offsets (game+0x1036607) | same columns and terms (673 cars; 3.4) | a | camera off |

- **The driver can't be moved by locators.** The locator code only reduces `Handbrake`, `stickShift`,
  `columnShift`, `paddleShiftUp` and `carLocator_steeringWheel` to switches (paddle mode, no-shift mode, left-hand
  shift, handbrake side). The hands are wherever the donor's clips put them. Hence `steer_fix` (moving FH6's wheel to
  the donor's hub) is the only option without rewriting clips, and **the donor should be chosen so the move is
  small**: over 500 FH6-only cars the nearest same-side FH2 steering spindle is within 2 cm for 33 % and 5 cm for
  75 %.
- **Kits fit the body they were modelled on.** FH6's S15 isn't FH2's: same spindles to the millimetre, but bumpers
  2.5–8.3 cm higher, hood +4.5 cm, ~2.4 cm wider a side, pitched. A translation per part fixes the average height only.
- **Donor rule:** FH2's own car of the same name when it has one (145 of 177 within 1 cm: driver, part clips and kits
  fit); otherwise by measured geometry (hands to rim, seat cameras, pedal anchors, hinge pivots, lamp positions), not
  by name or size.

## 6. Engine sound

- The bank: game+0x292840 runs `SELECT MediaName FROM Data_Engine … UNION … Data_Motor` for the car and loads
  `PG_<name>.bank` if it exists.
- The events: `/Master/PG_Cars/PG_<name>/PG_<name>_<group>` (game+0x10103A0), looked up by Studio `System::lookupID`
  (game+0x141A99830), which resolves paths **only from MasterBank.strings.bank** (366 stock `PG_` names; PG banks
  carry no path strings). A failed lookup leaves the group without an event (the `/Master/Boing` fallback is off).
- **So a pack car whose engine sound name isn't a stock one is silent** unless SynthWrapper swaps the name (proved).
  That includes SynthWrapper missing, disabled, `Enabled=0`, failing a byte check, or the car having no manifest.
- A stock name always works: FH2 itself shares 25 engine MediaNames between cars. `sound_alike()` finds an engine of
  the same cylinders, layout and aspiration for 636 of 691 FH6 cars.
- Per car, the PG bank holds loops, backfire/pops, burbles, turbo whine (`TurboRPM`), supercharger whistle, BOV,
  shifter/clutch, damage and transmission whine. Under SynthWrapper (StockMix 0, Exhaust muted) **none of them is
  heard**; FH6 has no burble or anti-lag audio at all.
- `audio\cars\<sound name>.xml` (PhysicsModulation) is looked up by the sound name; 147 of 355 stock names have none.

## 7. What it means for the importer

1. **Check everything before install** (`fh2_contract.py`): the model, carbin, file and database rules above, run
   against the pack's zip and a copy of the stock database with the pack's SQL in it. It must pass all stock cars.
2. **Pick the donor by geometry**, the same car first. Score steering wheel, seat, pedals, hinge pivots, lamps.
   `fh6_car.bases()` does this (GEO_WEIGHTS; pedals aren't scored, as FH2's skeletons have no pedal anchors).
3. **Take as little from the donor as possible**: FH6's carbin, models, locators, lights, collision hull, colours,
   masks and camera row; the donor gives only what FH2 needs that FH6 can't (Granny skeleton, part and driver clips,
   the engine bank as a fallback).
4. **Materials by parameters, not names**: one stand-in per family with ATST, opacity switch, tiling, glass tint,
   emissive colour, diffuse/F0/gloss set from FH6's values. Stand-ins remain only where FH2's shaders lack the feature
   (soft alpha off glass, two-sided, vertex colour, detail layers).
5. **Sound that never goes silent**: the pack's engine is always a stock sound name; SynthWrapper renames it to the
   FH6 sound when it's installed and running.
6. **Kits**: FH6's own; FH2's only on the same car, fitted by a measured transform, else left out.

## 8. Open questions

- Where the no-aspiration-part hang waits (engine audio is the suspect).
- Why a missing library AO map hung the Panda when the code accepts a failed texture.
- MSAA sample count (how coarse alpha-to-coverage is).
- What a failed `.materialbin` that's missing entirely does vs one that fails to parse (both never-ready, inferred).
- The 0x51DC gate on the locator switches.
- Answered: `CameraOverrides.CockpitWheelPositionOffsetX/Y/Z` and `CockpitWheelRotationOffset` (29 stock cars, all
  under 6 cm) do nothing on PC. The row loader (game+0x1036110) puts them in the car's object at +0x50F8 (+0x54 to
  +0x60). game+0x2A7D87 passes them, with the steering angle, to the car presentation's method at vtable +0x1C8.
  `CCarPresentationDeferred` queues that call (game+0x134FB20), and the queued command (game+0x132A670) makes it on
  `CarPresentation@Presentation11`, whose method (game+0x13ADE90) keeps only the steering angle (+0x1318). The pedal
  methods next to it (+0x268, +0x270, +0x278) store a float each, at +0x131C to +0x1324. So no per-car value moves
  the driver's hands: they stay where the base car's clips put them.
- Answered: Oodle1 is decoded (3.8); the driver clips hold the body's place (the Hips track, 3.9).
- Answered: FH6's Lights.bin record head and light-code mapping (3.5). Open there: what the sub flag is, whether the
  second transform is damage, FH6's preset tags 0x42-0x4e.
