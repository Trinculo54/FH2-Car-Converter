"""Which of FH2's car groups a converted car belongs in.

FH2 sorts its cars into 28 groups (CarBuckets, one Data_Car_Buckets row a car): Hypercars, JDM Icons, Group B
Monsters and so on, under ten headings. A car's group is what the Autoshow files it under and which championships
it may enter. A pack car starts with a copy of its base car's row, which is the base car's group, not its own.

FH5 and FH6 sort their cars the same way, into more groups (49, the same Ids in both), and Forza Motorsport into
divisions. So the car's own game says what kind of car it is, and this module puts that in FH2's terms:

- a car FH2 has itself (the same media name) is in FH2's own group for it;
- a group FH2 has under the same name, or one that Playground's own cars show goes to one FH2 group, is that group
  (SOURCE: one candidate). Of the 239 sorted cars FH2 shares with FH5 or FH6, the groups with one candidate hold
  100 and put 98 of them where FH2 has them;
- a group FH2 splits or hasn't got has several candidates (FH6's Retro Sports Cars are FH2's JDM Icons, Sports
  Cars and Track Toys; its Track Toys are FH2's Modern Supercars, Modern Muscle and Extreme Track Toys), and the
  car goes to the candidate whose own cars are most like it: its two nearest by where and when they were made,
  their drive, where the engine is, the weight and the power to weight, a car of the same make and model nearer
  still (apart()). FH2's groups are eras as much as kinds (Group B Monsters are 1982 to 1986, Retro Supercars
  end in 1997), so a group whose own cars' years the car is well outside counts as further off (nearest());
- a car with no group in its game (a few FH6 cars) is sorted by likeness alone, over all of FH2's groups.

Left out of FH2's cars in turn, the other 139 shared cars go to FH2's own group 110 times and under its heading
123 times: 208 of 239 exactly and 223 by heading, where the first candidate alone gives 185. What is left is mostly
FH2 itself (one MX-5 a Track Toy and the next a JDM Icon, a Camaro SS an American Racer and a Chevelle US Street
Muscle), which no rule on a car's figures tells apart.

Two things the figures alone get wrong are seen to: a car that doesn't drive all four wheels isn't put in an
off-road group when its own game's group gives it somewhere else to go (FH6's Utility Heroes are utes and vans),
and Drift Cars are sorted without their power and as their make's other cars (TUNED).

Year, country, region, drive type, engine placement and curb weight are the same numbers in FH2 and FH6 on the
cars they share (all but a handful of 178), so FH2's rows and the source game's are compared as they are.

    python tools/fh2_bucket.py <FH2's gamedbRC.slt> <the source game's database> [<car media name> ...]
        with no car: how the rule does on the cars both games have, each left out of FH2's in turn
"""
import math
import re
import sqlite3
import sys

# FH2's groups: Id -> (its name, its heading's)
FH2 = {11: ('Modern Supercars', 'Supercars'), 12: ('Retro Supercars', 'Supercars'), 13: ('Hypercars', 'Supercars'),
       14: ('Retro Saloons', 'Sports Cars'), 17: ('JDM Icons', 'Sports Cars'), 18: ('Sports Cars', 'Sports Cars'),
       19: ('Super Saloons', 'Sports Cars'), 20: ('Classic Racers', 'World Classics'),
       21: ('Cult Classics', 'World Classics'), 22: ('Rare Classics', 'World Classics'),
       23: ('Hot Hatch', 'Hot Hatch'), 24: ('Retro Hot Hatch', 'Hot Hatch'), 25: ('Super Hot Hatch', 'Hot Hatch'),
       16: ('Track Toys', 'Track Toys'), 26: ('Extreme Track Toys', 'Track Toys'),
       28: ('American Racers', 'Classic Muscle'), 29: ('US Street Muscle', 'Classic Muscle'),
       30: ('Retro Muscle', 'Modern Muscle'), 31: ('Modern Muscle', 'Modern Muscle'),
       32: ('90s Rally', 'Iconic Rally'), 33: ('Classic Rally', 'Iconic Rally'),
       34: ('Group B Monsters', 'Iconic Rally'), 35: ('Modern Rally', 'Iconic Rally'),
       36: ('GT Cars', 'GT Cars'), 37: ('Super GT', 'GT Cars'), 38: ('Extreme Offroad', 'Offroad'),
       39: ('Sports Utility Heroes', 'Offroad'), 40: ('Offroad', 'Offroad')}

# FH5's and FH6's groups (the same Ids in both): Id -> (FH6's name for it, the FH2 groups such a car may be in).
# One candidate where FH2 has the group itself or its own cars all go one way; several where they split.
SOURCE = {
    11: ('Modern Supercars', (11,)),
    12: ('Retro Supercars', (12, 11, 13)),          # FH2's stop at 1997: an Enzo or Carrera GT is a Hypercar there
    13: ('Hypercars', (13,)),
    14: ('Retro Super Saloons', (14, 19)),
    16: ('Utility Heroes', (21, 31, 29, 30, 40)),   # FH5's Vans & Utility: vans, and utes that are muscle cars
    17: ('Retro Sports Cars', (17, 18, 16)),
    18: ('Modern Sports Cars', (18, 17, 16)),
    19: ('Modern Super Saloons', (19,)),
    20: ('Classic Racers', (20,)),
    21: ('Cult Cars', (21,)),
    22: ('Rare Classics', (22,)),
    23: ('Hot Hatch', (23, 25)),
    24: ('Retro Hot Hatch', (24, 23)),
    25: ('Super Hot Hatch', (25,)),
    26: ('Extreme Track Toys', (26,)),
    28: ('Classic Muscle', (28, 29)),
    29: ('Rods and Customs', (21,)),
    30: ('Retro Muscle', (30,)),
    31: ('Modern Muscle', (31,)),
    32: ('Retro Rally', (32, 34)),
    33: ('Classic Rally', (33,)),
    34: ('Rally Monsters', (34, 35)),               # Group B, and the rallycross cars since
    35: ('Modern Rally', (35,)),
    36: ('GT Cars', (36, 37)),
    37: ('Super GT', (37, 36)),
    38: ('Unlimited Offroad', (38,)),
    39: ('Sports Utility Heroes', (39,)),
    40: ('Offroad', (38, 40)),
    41: ('Unlimited Buggies', (38,)),
    42: ('Classic Sports Cars', (21,)),
    43: ('Track Toys', (26, 11, 31, 18, 19, 16)),
    44: ('Vintage Racers', (20,)),
    45: ('Trucks', (40, 38)),
    46: ('Buggies', (40,)),
    47: ('Drift Cars', (17, 31, 30, 18, 19)),
    48: ("Pickups & 4x4's", (40, 38, 39)),
    49: ("UTV's", (38,)),
    50: ('Eclectic Domestics', (21,)),
    51: ('Retro Racers', (12, 26)),
}

# Forza Motorsport's divisions (CarDivisions.TestName) -> the FH2 groups such a car may be in. A racing car goes
# with the fastest road cars of its kind and time, as FH2 has no racing groups; a division not here is sorted by
# likeness alone.
DIVISIONS = {
    'Modern Hypercars': (13,), 'Modern Exotic GT': (11, 37), 'Exotic GT Classics': (12, 11),
    'Vintage Exotic GT': (22, 12), 'Modern Sport GT': (11, 37, 36, 18, 31), 'Sport GT Icons': (12, 18, 36, 17),
    'Sport Luxury': (36, 19), 'Modern Sport Touring': (19, 31), 'Sport Touring Classics': (14, 19, 30),
    'Modern Sport Coupe': (18, 17, 31), 'Sport Coupe Icons': (17, 18, 30, 21, 22), 'Modern Hot Hatch': (23, 25),
    'Hot Hatch Icons': (24, 23), 'Modern Sport Compact': (23, 25, 17, 18),
    'Early Sport Compact': (17, 24, 23, 18, 14),
    'Vintage Sport Compact': (21, 24), 'Vintage Muscle': (28, 29), 'Vintage Trans Am': (28,),
    'Street Drag Racers': (29, 28, 31), 'Track Toys': (26, 11, 16), 'Formula Drift': (17, 31, 30, 18, 19),
    # racing cars: FH6 has its own in Extreme Track Toys, the older ones in Retro Racers and Classic Racers
    'Forza GT2': (26,), 'Forza GT3': (26,), 'Forza GT4': (26,), 'Forza Touring Cars': (26,), 'Forza T/A': (26,),
    'Forza AUS': (26,), 'Forza Specials': (26,), 'Super Trofeo': (26,), '488 Challenge Spec': (26,),
    'G40 Junior Spec': (26,), 'Mission R Spec': (26,), 'Forza P1': (26,), 'Forza P2': (26,), 'Forza P3': (26,),
    'Forza Proto-H': (26,), 'IndyCar': (26,), 'Formula Mazda Spec': (26,), 'NASCAR': (26,),
    'Modern Factory Racecars': (26,), 'Early Factory Racecars': (12, 26), 'GTX Sportscars': (12, 26),
    'GTP/C': (12, 26), 'Prototype Group Racing': (12, 26), 'Early LMP': (12, 26),
    'Vintage Le Mans Sportscars': (20,), 'Vintage Le Mans Prototypes': (20,), 'Formula 60s': (20,),
    'Formula 70s': (20,), 'Grand Prix Rivals': (20,), 'The Birth of Grand Prix': (20,),
}

FIELDS = ('Year', 'CountryID', 'RegionID', 'DriveTypeID', 'EnginePlacementID', 'CurbWeight', 'SimPeakPower')
# what a difference costs: ten years, another country, another region on top, another drive, the engine
# elsewhere, weight and power to weight a factor e apart
W_YEAR, W_COUNTRY, W_REGION, W_DRIVE, W_PLACE, W_WEIGHT, W_POWER = 1.0, 1.0, 1.0, 1.5, 1.0, 3.0, 2.0
W_MODEL = 1.5                   # what the same make and model take off (the same make alone says nothing more
                                # than its country does: tried, it put 6 of the 139 wrong)
NEAR = 2                        # a group is as near as its nearest cars, this many
W_ERA, ERA_SLACK = 2.0, 2       # five years outside a group's own cars' years (and this many more) cost this
ERA_OPEN = 4                    # a group with cars this near FH2's newest has no last year: it's the modern one
OFFROAD = (38, 39, 40)          # a car that doesn't drive all four wheels isn't put in these when its own game's
AWD = 3                         # group gives it somewhere else to go (DriveTypeID 3)
TUNED = {47, 'Formula Drift'}   # groups of cars built to a power their kind hasn't: sorted without it, and as
                                # their make's other cars (a drift team's Supra is listed as from the team's country)


def model_of(media):
    """A media name's make and model words: 'FOR_MustangBoss302_69' -> ('for', 'mustangboss302'); a race number
    between them ('FOR_13_MustangFD_15') is left out."""
    parts = [p for p in media.lower().split('_') if p]
    make = parts[0] if parts else ''
    rest = [p for p in parts[1:] if not p.isdigit()]
    return make, (rest[0] if rest else '')


def car_of(row):
    """A Data_Car row (a dict with FIELDS and MediaName) as what nearest() compares."""
    make, model = model_of(row.get('MediaName') or '')
    weight = float(row.get('CurbWeight') or 0)
    power = float(row.get('SimPeakPower') or 0)
    return {'media': row.get('MediaName') or '', 'make': make, 'model': model, 'year': int(row.get('Year') or 0),
            'country': row.get('CountryID'), 'region': row.get('RegionID'), 'drive': row.get('DriveTypeID'),
            'place': row.get('EnginePlacementID'), 'weight': weight,
            'ptw': power / weight if power > 0 and weight > 0 else 0.0}


def rows_of(db, where='', args=()):
    have = {r[1] for r in db.execute('PRAGMA table_info(Data_Car)')}
    cols = ['Id', 'MediaName', 'MakeID'] + [c for c in FIELDS if c in have]
    cur = db.execute('SELECT ' + ', '.join(f'[{c}]' for c in cols) + ' FROM Data_Car ' + where, args)
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def fh2_cars(fh2_db):
    """FH2's own cars with their groups: [car_of() with 'bucket'], the cars it sorts (336 of 354)."""
    bucket = dict(fh2_db.execute('SELECT CarId, CarBucket FROM Data_Car_Buckets'))
    out = []
    for row in rows_of(fh2_db):
        if bucket.get(row['Id']) in FH2:
            out.append({**car_of(row), 'bucket': bucket[row['Id']]})
    return out


def stem(a, b):
    """How many letters two model words start alike."""
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def apart(a, b, power=True):
    """How unlike two cars are: 0 the same kind of car, 1 about one plain difference. power: whether their power
    to weight counts."""
    d = W_YEAR * abs(a['year'] - b['year']) / 10.0
    if a['country'] != b['country']:
        d += W_COUNTRY + (W_REGION if a['region'] != b['region'] else 0.0)
    if a['drive'] != b['drive']:
        d += W_DRIVE
    if a['place'] != b['place']:
        d += W_PLACE
    if a['weight'] > 0 and b['weight'] > 0:
        d += W_WEIGHT * abs(math.log(a['weight'] / b['weight']))
    if power and a['ptw'] > 0 and b['ptw'] > 0:
        d += W_POWER * abs(math.log(a['ptw'] / b['ptw']))
    if a['make'] and a['make'] == b['make'] and stem(a['model'], b['model']) >= 4:
        d -= W_MODEL
    return d


def nearest(cars, car, among=None, power=True):
    """FH2's groups by how like their own cars this one is: [(how far, group, its nearest cars)], nearest first.
    among: the groups to look in, in the order they're preferred when two are as near (all of them without). A car
    newer than any of FH2's is compared as one of its newest: to FH2 it is simply a modern car."""
    newest = max(c['year'] for c in cars)
    car = {**car, 'year': min(car['year'], newest)}
    road = among and any(g not in OFFROAD for g in among) and car['drive'] != AWD
    out = []
    for rank, g in enumerate(among if among else sorted(FH2)):
        if road and g in OFFROAD:
            continue
        pool = sorted(((apart(car, c, power), c['media']) for c in cars
                       if c['bucket'] == g and c['media'].lower() != car['media'].lower()))[:NEAR]
        if not pool:
            continue
        years = [c['year'] for c in cars if c['bucket'] == g]
        last = max(years) if max(years) < newest - ERA_OPEN else newest
        outside = max(min(years) - ERA_SLACK - car['year'], car['year'] - last - ERA_SLACK, 0)
        out.append((sum(d for d, _ in pool) / len(pool) + W_ERA * outside / 5.0, rank, g, [m for _, m in pool]))
    return [(d, g, near) for d, _, g, near in sorted(out)]


def pick(cars, car, source=None, division=None, own=True):
    """(FH2 group Id, why) for a car_of() car. source: its group in FH5 or FH6; division: its Motorsport division's
    name; own: whether FH2's own group for a car of this media name is taken (False to try the rule on one)."""
    if own:
        mine = next((c for c in cars if c['media'].lower() == car['media'].lower()), None)
        if mine:
            return mine['bucket'], "FH2's own group for this car"
    among, said = None, 'no group in its own game'
    if source in SOURCE:
        name, among = SOURCE[source]
        said = f"{name} in its own game"
    elif division in DIVISIONS:
        among = DIVISIONS[division]
        said = f"{division} in Forza Motorsport"
    elif division:
        said = f"{division} in Forza Motorsport, a division with no FH2 group"
    if among and len(among) == 1:
        return among[0], said
    order = nearest(cars, car, among, power=source not in TUNED and division not in TUNED)
    if not order:
        return (among[0] if among else 18), said + ', and no FH2 car to go by'
    return order[0][1], f"{said}; most like FH2's {' and '.join(order[0][2])}"


def source_car(db, car_id, fm_db=None):
    """(car_of() car, its group in FH5 or FH6, its Motorsport division) for a car of a source database, as pick()
    takes them. fm_db: Motorsport's own database, where a car FH6 hasn't got has its division. None without the car."""
    rows = rows_of(db, 'WHERE Id = ?', (car_id,))
    if not rows:
        return None
    car = car_of(rows[0])
    source = source_of(db, car_id)
    division = division_of(fm_db, car['media']) if fm_db is not None and source is None else None
    if source in TUNED or division in TUNED:
        # where most cars with its media name's make letters are from (TOY_...): the game lists these under a
        # make of their own (Formula Drift), so its MakeID doesn't say
        homes = {}
        for media, country, region in db.execute('SELECT MediaName, CountryID, RegionID FROM Data_Car'):
            if model_of(media or '')[0] == car['make']:
                homes[(country, region)] = homes.get((country, region), 0) + 1
        if homes:
            car['country'], car['region'] = max(homes.items(), key=lambda h: (h[1], h[0]))[0]
    return car, source, division


def source_of(db, car_id):
    """A car's group in an FH5 or FH6 database (or one with their rows), None without."""
    try:
        r = db.execute('SELECT CarBucket FROM Data_Car_Buckets WHERE CarId = ?', (car_id,)).fetchone()
    except sqlite3.Error:
        return None
    return r[0] if r else None


def division_of(fm_db, media):
    """A car's division in Forza Motorsport's own database (CarDivisions.TestName), None without."""
    try:
        r = fm_db.execute('SELECT d.TestName FROM Data_Car c JOIN DataCarExtended e ON e.Data_CarId = c.Id '
                          'JOIN CarDivisions d ON d.Id = e.CarDivisionId WHERE c.MediaName = ? COLLATE NOCASE',
                          (media,)).fetchone()
    except sqlite3.Error:
        return None
    return r[0] if r and r[0] and r[0] != 'Open' else None


def name(bucket):
    n, head = FH2[bucket]
    return n if n == head else f'{n} ({head})'


def group_id(text):
    """An FH2 group as pack.ini's group = and --group name it: its name (Group B Monsters, any case, spaces or
    none) or its Id (34). None when it's neither."""
    t = str(text).strip()
    if t.isdigit():
        return int(t) if int(t) in FH2 else None

    def fold(x):
        return re.sub(r'[^a-z0-9]', '', x.lower())
    return next((g for g, (n, _) in FH2.items() if fold(n) == fold(t)), None)


def sql(car, bucket):
    """The statements that put a pack car in an FH2 group. car: its Id as the pack's SQL writes it ({car:NAME}).
    Its row is made anew: the copy of its base car's is the base car's group, and 18 stock cars have none."""
    return [f'DELETE FROM [Data_Car_Buckets] WHERE [CarId] = {car};',
            f'INSERT INTO [Data_Car_Buckets] ([CarId],[CarBucket],[BucketHero]) VALUES ({car}, {int(bucket)}, 0);']


def _ro(path):
    return sqlite3.connect('file:' + path.replace('\\', '/') + '?mode=ro&immutable=1', uri=True)


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    fh2, src = _ro(argv[1]), _ro(argv[2])
    cars = fh2_cars(fh2)
    theirs = {c['media'].lower(): c for c in cars}
    wanted = [a.lower() for a in argv[3:]]
    right = total = one = one_right = 0
    for row in rows_of(src):
        media = (row['MediaName'] or '').lower()
        if wanted and media not in wanted:
            continue
        car, source, division = source_car(src, row['Id'], src)
        if wanted:
            bucket, why = pick(cars, car, source, division)
            print(f"{row['MediaName']}: {name(bucket)}: {why}")
            continue
        if media not in theirs or source is None:
            continue
        bucket, why = pick(cars, car, source, division, own=False)
        total += 1
        single = len(SOURCE.get(source, ('', ()))[1]) == 1
        one += single
        if bucket == theirs[media]['bucket']:
            right += 1
            one_right += single
        else:
            print(f"  {row['MediaName']:30} FH2 has it in {name(theirs[media]['bucket'])}; the rule says "
                  f"{name(bucket)} ({why})")
    if not wanted:
        print(f'{right} of {total} cars both games have go where FH2 has them '
              f'({one_right} of {one} by a group with one candidate, {right - one_right} of {total - one} by likeness)')


if __name__ == '__main__':
    main(sys.argv)
