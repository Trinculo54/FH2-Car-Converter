"""A pack car's stock physics from Forza Horizon 6's database, as SQL for make_car_pack.py (through
carspecs.specs_sql): pack.ini's fh6 = <the car's FH6 media name>, with make_car_pack.py --fh6 <FH6 Content folder>.

The car gets a body (carspecs.own_body_sql), an engine (carspecs.engine_sql, with FH6's torque curve) and a
drivetrain (a copy of its base car's, Id {car}) of its own, and FH6's values go on their stock rows. Its upgrades
stay its base car's, and its name, price, engine sound and engine name are still pack.ini's.

FH2 and FH6 share most of these tables' columns, but not every column means the same in both. 177 cars are in
both games, and their stock rows tell which do; this works it out from them at each build:
- the same for the same car (dimensions, weights, centre of mass, brakes, gear ratios, clutch, redline, ride
  heights, listing figures, the shift system: stick or paddles, which the driver's shifting follows): copied;
- retuned by a steady factor (springs, dampers, anti-roll bars, camber, engine and driveline inertia, the
  simulated grip and braking): FH6's value over the median FH6/FH2 ratio of those cars;
- aero (the body's downforce, a wing's or front bumper's downforce and drag): copied. The three games use one scale
  for it (FH2's, FH6's and Motorsport's generic race wing and front rows are the same numbers), and the few FH2 cars
  with stock aero of their own were tuned by hand; a factor from them pushed the balance back (AERO);
- different things in the two games (the differential's locking, suspension types, constants FH2 has one value
  for, such as anti-roll bar damping and the wing's zero-downforce angle): the base car's stay.
The tyre compound is the one FH2 gives most of the cars that have FH6's in FH6 (a slick no shared car has: FH2's race
tyre). The ratings and PerformanceIndex
(so the class) are FH6's put in FH2's terms by a straight-line fit over the shared cars. A turbocharged or supercharged car keeps
FH6's own forced induction (forced_sql): its turbo, supercharger and intercooler rows, stock and upgrades (FH2 has
the same tables and columns, the same aspirations, and the shared cars the same values; FH6's level 4 is left out,
FH2's go to 3), its aspiration and stock boost, with FH6's torque curve as it is, before boost (FH2's own turbo
engines' stock curves peak at about 0.69 of the listed torque; the stock turbo row gives the rest), and like
FH2's, no intake manifold rows. A naturally aspirated one gets FH6's curve at its listed peak torque, as
carspecs.py does with real specs.
"""
import collections
import itertools
import math
import os
import sqlite3

import numpy as np

import carspecs
from carspecs import FORCED, HP, LBFT, SIM, cols, q

GEARS = [f'GearRatio{i}' for i in range(9)]
# Data_Car: copied, converted
CAR = (['CurbWeight', 'WeightDistribution', 'NumGears', 'FrontTireWidthMM', 'FrontTireAspect', 'FrontWheelDiameterIN',
        'RearTireWidthMM', 'RearTireAspect', 'RearWheelDiameterIN', 'Time:0-60-sec', 'Time:0-100-sec', 'QuarterMileTime-sec',
        'QuarterMileSpeed-mph', 'TopSpeed-mph', 'BodyAeroLongitudinalDrag', 'BodyAeroVerticalDrag', 'BodyAeroLateralDragFront',
        'BodyAeroLateralDragRear', 'BodyAeroAngleZeroDownforce', 'BodyAeroWIForceScale', 'SimPeakPower', 'SimPeakAngVel',
        'SimPeakTorque', 'SimPeakTorqueAngVel', 'SimRedlineAngVel', 'SimTopSpeed', 'SimTimeQuarterMile', 'SimSpeedQuarterMile',
        'GameTorqueScale', 'GameDragScale', 'CaliperRGBFront', 'CaliperRGBRear', 'Displacement', 'FrontStockRideHeight',
        'RearStockRideHeight',
        # what it is: the same in both games for 175-177 of the 177 cars in both (its drive and engine placement are
        # its data template's too: make_car_pack.py data =)
        'DriveTypeID', 'EnginePlacementID', 'CylinderID', 'EngineConfigID',
        # the same value in both games on all 174 drivable cars in both (they stayed the base car's)
        'BaseRarity', 'CaliperAngleFront', 'CaliperAngleRear',
        # the body's downforce: one scale in the three games, so copied, front and rear alike (AERO)
        'BodyAeroForwardDownforceFront', 'BodyAeroForwardDownforceRear'],
       ['SimTimeTo60MPH', 'SimTimeTo100MPH',
        'SimBrakeDistance60MPH', 'SimBrakeDistance100MPH', 'SimLatGees60MPH', 'SimLatGees120MPH'])
SCALES = ['MassDiff', 'DragScale', 'WindInstabilityScale']
SPRING = (['DefRideHeight', 'MinRideHeight', 'MaxRideHeight', 'MaxCompressHeight', 'StaticToe', 'Caster'],
          ['DefSpringRate', 'MinSpringRate', 'MaxSpringRate', 'DefDampenBumpRate', 'MinDampenBumpRate', 'MaxDampenBumpRate',
           'DefDampenReboundRate', 'MinDampenReboundRate', 'MaxDampenReboundRate', 'StaticCamber',
           'MaxStretchDeltaFromRideHeight'])
SWAY = ([], ['DefSwaybarStiffness', 'MinSwaybarStiffness', 'MaxSwaybarStiffness'])
# A wing's or front bumper's aero row: all copied. Its downforce and drag are on one scale in the three games: the
# generic race wing (FH2's row 8: 34.02 to 90.72 kg of downforce, drag 20 to 45) and race front (row 4: 22.68 to
# 45.36) are the same numbers in FH2 and Motorsport, and FH6's generic rows are FH2's too. The median FH6/FH2 ratio
# of the few cars with stock aero of their own (wings 1.89 over 7 cars, fronts 3.96 over 3) measured FH2's hand
# tuning, not a scale: divided by it, a Motorsport LMDh's front aero came out at half its own and its body's rear
# downforce at twice, 15% of the downforce at the front where the car has 26%, and too much of it in all.
AERO_FORCES = ['Drag0', 'Downforce0', 'Drag1', 'Downforce1']
AERO = (['DefaultTuneSlider', 'LateralDrag'] + [f'DFTorqueScale{a}{b}{i}' for a in ('One', 'Two')
                                                for b in ('SliderInput', 'TorqueScaleOutput') for i in range(3)]
        + AERO_FORCES, [])
# stock rows: (FH2 table, where the car's is, FH6's in stock()), copied, converted
ROWS = {
    'body': ('Data_CarBody', 'Id = {car} * 1000',
             ['Height', 'Length', 'Width', 'Wheelbase', 'ModelWheelbase', 'ModelFrontTrackOuter', 'ModelRearTrackOuter',
              'ModelFrontStockRideHeight', 'ModelRearStockRideHeight', 'BottomCenterWheelbasePosx',
              'BottomCenterWheelbasePosy', 'BottomCenterWheelbasePosZ',
              # the same in both games on all 174 cars in both (they stayed the base car's body's box)
              'PristineBoundingBoxMinX', 'PristineBoundingBoxMinY', 'PristineBoundingBoxMinZ',
              'PristineBoundingBoxMaxX', 'PristineBoundingBoxMaxY', 'PristineBoundingBoxMaxZ'], []),
    'chassis': ('List_UpgradeCarBodyChassisStiffness', 'CarbodyId = {car} * 1000 AND IsStock = 1',
                ['MassDiff', 'WeightDistDiff', 'CMHeightDiff', 'FrontLatFrictionScale', 'RearLatFrictionScale',
                 'FrontLongFrictionScale', 'RearLongFrictionScale'], []),
    'front bumper': ('List_UpgradeCarBodyFrontBumper', 'CarBodyID = {car} * 1000 AND IsStock = 1', SCALES, []),
    'rear bumper': ('List_UpgradeCarBodyRearBumper', 'CarBodyID = {car} * 1000 AND IsStock = 1',
                    SCALES + ['BodyAeroForwardDownforceFront', 'BodyAeroForwardDownforceRear'], []),
    'hood': ('List_UpgradeCarBodyHood', 'CarBodyID = {car} * 1000 AND IsStock = 1', SCALES + ['WeightDistDiff'], []),
    'side skirt': ('List_UpgradeCarBodySideSkirt', 'CarBodyID = {car} * 1000 AND IsStock = 1', SCALES, []),
    'wing': ('List_UpgradeRearWing', 'Ordinal = {car} AND IsStock = 1', SCALES, []),
    'brakes': ('List_UpgradeBrakes', 'Ordinal = {car} AND IsStock = 1',
               ['MassDiff', 'FrontBrakeSize', 'FrontBrakeSizeMM', 'FrontBrakeTypeID', 'FrontCaliperPistons', 'RearBrakeSize',
                'RearBrakeSizeMM', 'RearBrakeTypeID', 'RearCaliperPistons', 'GameFrictionScaleBraking', 'BrakeTorqueSlider',
                'BrakeBiasSlider', 'ReleasePointABS'], []),
    'suspension': ('List_UpgradeSpringDamper', 'Ordinal = {car} AND IsStock = 1', SCALES, []),
    'front springs': ('List_SpringDamperPhysics', 'SpringDamperPhysicsID = (SELECT FrontSpringDamperPhysicsID FROM '
                      'List_UpgradeSpringDamper WHERE Ordinal = {car} AND IsStock = 1)') + SPRING,
    'rear springs': ('List_SpringDamperPhysics', 'SpringDamperPhysicsID = (SELECT RearSpringDamperPhysicsID FROM '
                     'List_UpgradeSpringDamper WHERE Ordinal = {car} AND IsStock = 1)') + SPRING,
    'front anti-roll bar': ('List_UpgradeAntiSwayFront', 'Ordinal = {car} AND IsStock = 1', ['MassDiff'], []),
    'rear anti-roll bar': ('List_UpgradeAntiSwayRear', 'Ordinal = {car} AND IsStock = 1', ['MassDiff'], []),
    'front anti-roll bar physics': ('List_AntiSwayPhysics', 'AntiSwayPhysicsID = (SELECT AntiSwayPhysicsID FROM '
                                    'List_UpgradeAntiSwayFront WHERE Ordinal = {car} AND IsStock = 1)') + SWAY,
    'rear anti-roll bar physics': ('List_AntiSwayPhysics', 'AntiSwayPhysicsID = (SELECT AntiSwayPhysicsID FROM '
                                   'List_UpgradeAntiSwayRear WHERE Ordinal = {car} AND IsStock = 1)') + SWAY,
    'drivetrain': ('Data_Drivetrain', 'DrivetrainID = {car}', ['ShiftSystemID'], []),
    'gearbox': ('List_UpgradeDrivetrainTransmission', 'DrivetrainID = {car} AND IsStock = 1',
                ['MassDiff', 'MomentInertia', 'GearShiftTime', 'FinalDriveRatio', 'NumGears'] + GEARS + ['CVTShiftTime'], []),
    'clutch': ('List_UpgradeDrivetrainClutch', 'DrivetrainID = {car} AND IsStock = 1', ['MassDiff', 'ClutchInTime', 'ClutchOutTime'], []),
    'driveline': ('List_UpgradeDrivetrainDriveline', 'DrivetrainId = {car} AND IsStock = 1', ['MassDiff'], ['MomentInertia']),
    # how fast an engine's revs rise and fall: its inertia and its flywheel's (what there is to turn) and its torque
    # curve's zero-throttle torque (what slows it; fh6_sql gives carspecs.engine_sql FH6's). All three are FH6's as
    # they are, so the pack's engine revs as FH6's does. (They were FH6's inertia over the median FH6/FH2 ratio,
    # 0.76, the base car's flywheel and the base engine's zero-throttle torque: the Mustang GTD's revs fell at 0.48
    # of FH6's speed, on the 2015 GT's flywheel, 0.298 for its 0.125; the S15's at 2.0. On the 177 cars both games
    # have, FH6's flywheel is 0.85 of FH2's on every one, its zero-throttle torque 0.72 at the median, its peak
    # torque the same on 98 %.)
    'engine': ('Data_Engine', 'EngineID = {car}',
               ['EngineMass-kg', 'ConfigID', 'CylinderID', 'Compression', 'VariableTimingID', 'GasTankSize',
                'TorqueSteerLeftSpeedScale', 'TorqueSteerRightSpeedScale', 'MomentInertia'], []),
    'flywheel': ('List_UpgradeEngineFlywheel', 'EngineID = {car} AND IsStock = 1', ['MomentInertia'], []),
    'camshaft': ('List_UpgradeEngineCamshaft', 'EngineID = {car} AND IsStock = 1', ['StallRPM', 'StartRPM', 'RedlineWearSpeed'], []),
    'tyre compound': ('List_UpgradeTireCompound', 'Ordinal = {car} AND IsStock = 1', SCALES, []),
}
# the centre of mass and the inertia block: on every one of the body's weight rows, moved by the stock row's change
WEIGHT = ['CMHeight', 'CMBackFront', 'CMLeftRight', 'BlockDimX', 'BlockDimY', 'BlockDimZ']
# the aero a wing or front bumper adds: a List_AeroPhysics row of its own, Id {car} * 1000 + n
AERO_ROWS = {'wing aero': ('wing', 'List_UpgradeRearWing', 'Ordinal = {car} AND IsStock = 1', 901),
             'front aero': ('front bumper', 'List_UpgradeCarBodyFrontBumper', 'CarBodyID = {car} * 1000 AND IsStock = 1', 401)}


def open_db(path, game=False):
    """FH6's database, read-only: the file, or the Content folder it's in; another copy of it when the
    environment's FH6_DB names one (a newly decrypted copy, tried beside the one in use; a mod car's own, fh6_car.py
    --db), unless `game` asks for the game's own. Another copy is opened as a file nothing changes, so no lock or
    journal file is made beside it."""
    p = path if os.path.isfile(path) else os.path.join(path, 'media', 'stripped', 'gamedbRC.sqlite')
    other = None if game else os.environ.get('FH6_DB')
    p = other or p
    if not os.path.isfile(p):
        raise SystemExit(f'--fh6: no {p}')
    return sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro' + ('&immutable=1' if other else ''), uri=True)


def one(db, sql, *args):
    cur = db.execute(sql, args)
    r = cur.fetchone()
    return dict(zip([c[0] for c in cur.description], r)) if r else None


def stock(db, car):
    """{what: row} of a car's stock rows, ROWS' names and Data_Car, weight, torque curve, wing/front aero. An electric
    car (a stock motor, no engine: FH6's 21, FH2's Tesla) has 'motor' (its Data_Motor row) and its curve, no engine or
    camshaft."""
    out = {'car': one(db, 'SELECT * FROM Data_Car WHERE Id = ?', car)}
    ids = [one(db, f'SELECT {k} FROM {t} WHERE Ordinal = ? AND IsStock = 1', car)
           for k, t in (('CarBodyID', 'List_UpgradeCarBody'), ('EngineID', 'List_UpgradeEngine'), ('DrivetrainID', 'List_UpgradeDrivetrain'))]
    motor = None if ids[1] else one(db, 'SELECT MotorID FROM List_UpgradeMotor WHERE Ordinal = ? AND IsStock = 1', car)
    if not (ids[0] and ids[2] and (ids[1] or motor)):
        return None
    body, dt = (list(r.values())[0] for r in (ids[0], ids[2]))
    engine = list(ids[1].values())[0] if ids[1] else None

    def by(t, key, value, extra=' AND IsStock = 1'):
        k = next(c for c in cols(db, t) if c.lower() == key)
        return one(db, f'SELECT * FROM [{t}] WHERE [{k}] = ?{extra}', value)
    out['body'] = by('Data_CarBody', 'id', body, '')
    out['weight'] = by('List_UpgradeCarBodyWeight', 'carbodyid', body)
    for what, (t, where, *_) in ROWS.items():
        if 'CarBodyID' in where or 'CarbodyId' in where:
            out[what] = by(t, 'carbodyid', body)
        elif where.startswith('Ordinal'):
            out[what] = by(t, 'ordinal', car)
        elif 'DrivetrainI' in where:
            out[what] = by(t, 'drivetrainid', dt, ' AND IsStock = 1' if 'IsStock' in where else '')
    out['engine'] = by('Data_Engine', 'engineid', engine, '')
    out['camshaft'] = by('List_UpgradeEngineCamshaft', 'engineid', engine)
    out['flywheel'] = by('List_UpgradeEngineFlywheel', 'engineid', engine)
    sd = out['suspension']
    for end in ('Front', 'Rear'):
        out[f'{end.lower()} springs'] = sd and one(db, 'SELECT * FROM List_SpringDamperPhysics WHERE SpringDamperPhysicsID = ?',
                                                   sd[f'{end}SpringDamperPhysicsID'])
        sw = out[f'{end.lower()} anti-roll bar']
        out[f'{end.lower()} anti-roll bar physics'] = sw and one(db, 'SELECT * FROM List_AntiSwayPhysics WHERE AntiSwayPhysicsID = ?',
                                                                 sw['AntiSwayPhysicsID'])
    for what, (part, *_) in AERO_ROWS.items():
        out[what] = out[part] and one(db, 'SELECT * FROM List_AeroPhysics WHERE AeroPhysicsID = ?', out[part]['AeroPhysicsID'])
    cam = out['camshaft']
    out['torque curve'] = cam and one(db, 'SELECT * FROM List_TorqueCurve WHERE TorqueCurveID = ?', cam['TorqueCurveFullThrottleID'])
    if motor:
        out['motor'] = one(db, 'SELECT * FROM Data_Motor WHERE MotorID = ?', motor['MotorID'])
        out['torque curve'] = out['motor'] and one(db, 'SELECT * FROM List_TorqueCurve WHERE TorqueCurveID = ?',
                                                   out['motor']['TorqueCurveFullThrottleID'])
    return out


# a car made as it's meant to be seen. A mod car is the car it replaces to FH6's database, and its maker's own copy of
# the database changes the rows of the parts it's meant to be looked at with: the M4 GT3 in the M4 CS's place has its
# wheelbase (2.858 -> 2.901) and front track on the CS's widebody, the other car body (the stock body's wheels sit 8 cm
# inside its arches), and a 5 cm lowest ride height on its race springs (0.1321 before). FH2's car is made of the
# stock rows, so it would have neither without buying both and lowering it; mod_look() finds those rows, pack.ini
# names them (fh6_body =, fh6_springs =) and look_rows() makes the car's stock rows of them
LOOK_BODY = ('Width', 'Wheelbase', 'ModelWheelbase', 'ModelFrontTrackOuter', 'ModelRearTrackOuter',
             'ModelFrontStockRideHeight', 'ModelRearStockRideHeight', 'BottomCenterWheelbasePosx',
             'BottomCenterWheelbasePosy', 'BottomCenterWheelbasePosZ')
LOOK_SPRING = ('DefRideHeight', 'MinRideHeight', 'MaxRideHeight', 'MaxCompressHeight')


def mod_look(mod, game, car):
    """How a mod car is meant to be seen, from its own database `mod` against the game's `game`: {'body': an FH6 car
    body Id, 'springs': [front, rear SpringDamperPhysicsID], 'said': [what the mod changed]}, each where found. The
    first of the car's other bodies whose size, wheelbase or track the mod changes, and the first of its suspension
    upgrades whose ride heights it changes. A change to the stock rows needs nothing: the car is made of them."""
    out, said = {}, []

    def changed(t, key, i, columns):
        a = one(game, f'SELECT * FROM [{t}] WHERE [{key}] = ?', i)
        b = one(mod, f'SELECT * FROM [{t}] WHERE [{key}] = ?', i)
        return [f'{c} {a[c]!r} -> {b[c]!r}' for c in columns if a and b and c in a and c in b and a[c] != b[c]]
    for (body,) in mod.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 0 ORDER BY Id',
                               (car,)).fetchall():
        d = changed('Data_CarBody', 'Id', body, LOOK_BODY)
        if d:
            out['body'] = body
            said.append(f'car body {body}: ' + ', '.join(d))
            break
    for f, r in mod.execute('SELECT FrontSpringDamperPhysicsID, RearSpringDamperPhysicsID FROM List_UpgradeSpringDamper '
                            'WHERE Ordinal = ? AND IsStock = 0 ORDER BY Level, Id', (car,)).fetchall():
        d = [changed('List_SpringDamperPhysics', 'SpringDamperPhysicsID', x, LOOK_SPRING) for x in (f, r)]
        if any(d):
            out['springs'] = [f, r]
            said += [f'{end} springs {x}: ' + ', '.join(dd) for end, x, dd in zip(('front', 'rear'), (f, r), d) if dd]
            break
    if out:
        out['said'] = said
    return out


def look_rows(f6, car6, gtd, specs, log):
    """The car's FH6 stock rows `gtd` (stock()) made those it's meant to be seen with, in place. pack.ini fh6_body =
    <FH6 car body Id>: another of the car's bodies, whose body row, stock weight and stock tyre widths are the car's
    own. fh6_springs = <front>, <rear> (SpringDamperPhysicsIDs of one of its suspension upgrades): the stock springs
    are those, their default rates fixed as stock springs' are, at their lowest ride height. Returns (the body's Id or
    None, the springs' Ids): bodies_sql() and upgrades_sql() go by them."""
    body, springs = None, []
    if specs.get('fh6_body'):
        try:
            body = int(specs['fh6_body'])
        except ValueError:
            raise SystemExit(f'fh6_body = "{specs["fh6_body"]}": give an FH6 car body Id (Data_CarBody)')
        row = one(f6, 'SELECT * FROM Data_CarBody WHERE Id = ?', body)
        if not row or not f6.execute('SELECT 1 FROM List_UpgradeCarBody WHERE Ordinal = ? AND CarBodyID = ?',
                                     (car6, body)).fetchone():
            raise SystemExit(f'fh6_body = {body}: not one of the car\'s bodies in FH6\'s database')
        was = gtd['body']
        gtd['body'] = row
        weight = one(f6, 'SELECT * FROM List_UpgradeCarBodyWeight WHERE CarBodyId = ? AND IsStock = 1', body)
        gtd['weight'] = weight or gtd['weight']
        tyres = {}
        for end in ('Front', 'Rear'):
            w = one(f6, f'SELECT {end}TireWidth FROM List_UpgradeCarBodyTireWidth{end} WHERE CarBodyId = ? AND IsStock = 1',
                    body)
            if w and w[f'{end}TireWidth']:
                tyres[f'{end}TireWidthMM'] = w[f'{end}TireWidth']
        gtd['car'] = {**gtd['car'], **tyres}
        log(f'  look: FH6\'s car body {body} as the car\'s own (wheelbase {was["Wheelbase"]:g} -> {row["Wheelbase"]:g} m, '
            f'track to the tyres\' outer faces {was["ModelFrontTrackOuter"]:g} -> {row["ModelFrontTrackOuter"]:g} front, '
            f'{was["ModelRearTrackOuter"]:g} -> {row["ModelRearTrackOuter"]:g} rear' +
            (f', {gtd["weight"]["Mass"]:g} kg' if weight else '') +
            ''.join(f', {k[:-11].lower()} tyres {v} mm' for k, v in tyres.items()) + ')')
    if specs.get('fh6_springs'):
        try:
            springs = [int(x) for x in str(specs['fh6_springs']).replace(',', ' ').split()]
        except ValueError:
            springs = []
        rows = [one(f6, 'SELECT * FROM List_SpringDamperPhysics WHERE SpringDamperPhysicsID = ?', i) for i in springs]
        if len(rows) != 2 or not all(rows) or not f6.execute(
                'SELECT 1 FROM List_UpgradeSpringDamper WHERE Ordinal = ? AND FrontSpringDamperPhysicsID = ? AND '
                'RearSpringDamperPhysicsID = ?', (car6, *springs)).fetchone():
            raise SystemExit(f'fh6_springs = "{specs["fh6_springs"]}": give the front and rear SpringDamperPhysicsID of '
                             'one of the car\'s suspension upgrades in FH6\'s database')
        car = dict(gtd['car'])
        for end, r in zip(('Front', 'Rear'), rows):
            was = (gtd.get(f'{end.lower()} springs') or {}).get('DefRideHeight')
            r['DefRideHeight'] = r['MinRideHeight']
            for d, lo, hi in RANGES:
                if d in r and lo in r and hi in r:
                    r[lo] = r[hi] = r[d]
            gtd[f'{end.lower()} springs'] = r
            car[f'{end}StockRideHeight'] = r['DefRideHeight']
            log(f'  look: FH6\'s {end.lower()} springs {r["SpringDamperPhysicsID"]} as the stock ones, at their lowest: ride '
                f'height {was if was is not None else "?"} -> {r["DefRideHeight"]:g} m (it can compress to '
                f'{r["MaxCompressHeight"]:g})')
        gtd['car'] = car
    return body, springs


# the body upgrade tables a carbin draws as upgradable parts (fh6_car.UPGRADE_TABLE): ROWS' names for them
BODY_UPGRADES = ('chassis', 'front bumper', 'rear bumper', 'hood', 'side skirt', 'wing')


# how an upgrade table's rows are the car's: by its engine, drivetrain, body or the car itself (the first of these
# columns it has), and the pack car's own of each (an engine, drivetrain and body of its own: Ids car, car, car x 1000);
# the swaps (List_UpgradeEngine, ...Drivetrain, ...CarBody) name another engine, drivetrain or body, by the car
UPGRADE_KEYS = (('engineid', '{car}'), ('drivetrainid', '{car}'), ('carbodyid', '{car} * 1000'), ('ordinal', '{car}'))
SWAPS = ('List_UpgradeEngine', 'List_UpgradeDrivetrain', 'List_UpgradeCarBody')


def upgrade_key(columns, table):
    """(the column an upgrade table's rows are the car's by, as it's spelled; the pack car's value of it) or None."""
    low = {c.lower(): c for c in columns}
    for k, mine in UPGRADE_KEYS:
        if k in low and (table not in SWAPS or k == 'ordinal'):
            return low[k], mine
    return None


def stock_only_tables(f6, car):
    """The upgrade tables in which FH6 gives the car only its stock row, nothing to fit: [(table, its key column)].
    A race car's are most of them: the #36 Dream Project S15's engine parts, brakes, anti-roll bars, clutch, driveline
    and body parts are stock at race level (3) in FH6, and the base car's street-to-race ladders fitted over them made
    nonsense (its race cams brought the S15's own launch and redline figures: PI D 305 from X 999). FH2 has such cars
    too: 22 to 31 engines with only a stock camshaft, intake, exhaust or valves, 52 cars with only stock brakes."""
    ids = {'engineid': 'SELECT EngineID FROM List_UpgradeEngine WHERE Ordinal = ? AND IsStock = 1',
           'drivetrainid': 'SELECT DrivetrainID FROM List_UpgradeDrivetrain WHERE Ordinal = ? AND IsStock = 1',
           'carbodyid': 'SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 1'}
    value = {k: (f6.execute(sql, (car,)).fetchone() or [None])[0] for k, sql in ids.items()}
    value['ordinal'] = car
    out = []
    for (t,) in f6.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'List_Upgrade%' ORDER BY name"):
        c = cols(f6, t)
        key = upgrade_key(c, t)
        if not key or 'IsStock' not in c or value.get(key[0].lower()) is None:
            continue
        rows = [r[0] for r in f6.execute(f'SELECT IsStock FROM [{t}] WHERE [{key[0]}] = ?', (value[key[0].lower()],))]
        if rows and all(rows):
            out.append((t, key[0]))
    return out


# FH6's own upgrades (upgrades_sql()), for the tables FH6 has upgrades in for the car. Each FH6 upgrade goes in at its
# level where FH2 uses that level for the table (FH2 never has two upgrades at one level in these), else it's left out,
# as forced_sql() leaves FH6's level 4 turbos out. How the columns go:
# - 'rows': as the stock row's (ROWS: copied, converted by the shared cars' factors);
# - else the columns both games have, copied (the same level for level on the cars in both: 94-100% equal);
# - 'relative': FH6's difference from its stock row, on the pack's stock row (as the stock rows were made);
# - 'physics': the rows the upgrade points at (column, table, its Id column, the ROWS name its stock row was made as, an
#   Id block of its own: car x 1000 + block + n; FH2's physics rows stop at n = 104), made from the physics of the base
#   car's upgrade at that level (FH2's suspension type: its rally springs' 16), else the stock's.
# New rows are Id stock + 500 + n (FH2's upgrade Ids stop below car x 1000 + 400), copies of the base car's upgrade at
# that level (its part name and maker), else of the stock row; then the base car's upgrades go.
# FH6's gearboxes by gear count (its levels 6-8 and 11), as FH2's shop names them: (name, what it says of it), in the
# words of the game's own ("Race Transmission": "Install a racing transmission, allowing for a higher top speed,
# quicker shifts, ...")
GEARBOX_NAMES = {
    6: ('Race 6-Speed Transmission', 'Install a racing transmission with six forward gears, for quicker shifts and a '
        'gear for every speed. More gears keep the engine nearer its peak power between shifts.'),
    7: ('Race 7-Speed Transmission', 'Install a racing transmission with seven forward gears, for quicker shifts and a '
        'gear for every speed. More gears keep the engine nearer its peak power between shifts.'),
    8: ('Race 8-Speed Transmission', 'Install a racing transmission with eight forward gears, for quicker shifts and a '
        'gear for every speed. More gears keep the engine nearer its peak power between shifts.'),
    11: ('Drag 4-Speed Transmission', 'Install a drag racing transmission with four long forward gears: fewer shifts on '
         'the way down the strip, and a lighter gearbox.'),
}
SPRING_NAMES = {
    5: ('Drift Springs and Dampers', 'Install drift suspension: stiff, adjustable springs and dampers set up for '
        'holding long slides, with the steering and grip balance a drift car needs.'),
}
# FH6's level 4 turbochargers (single and twin; FH2's stop at its race ones, 3): named in FH2's shop as a kind of
# race turbo, with FH6's shop ids for them (312, 313). (Upgrades TypeId, level named as, id, name, description)
TURBO_LEVELS = {
    'List_UpgradeEngineTurboSingle': (8, 3, 312, 'Race Big Turbo', 'Install a larger racing turbocharger: much more '
                                      'boost and power at high revs, with more lag low down.'),
    'List_UpgradeEngineTurboTwin': (51, 3, 313, 'Race Big Twin Turbo', 'Install larger racing twin turbochargers: '
                                    'much more boost and power at high revs, with more lag low down.'),
}
# What tells a platform that makes string table keys of names given as text for the shop's own tables (Upgrades,
# UpgradeTypes), as it does of cars' names: its row in Platform_Features, a table the platform makes before any
# pack's SQL runs. An older platform has no such table, and would leave the text in the row, which the game doesn't
# show: FEATURES makes the table there, empty, so asking is no error and the answer is no.
FEATURES = 'CREATE TABLE IF NOT EXISTS Platform_Features (Name TEXT PRIMARY KEY);'
TEXT_NAMES = "EXISTS (SELECT 1 FROM Platform_Features WHERE Name = 'upgrade names as text')"
UPGRADES = {
    'List_UpgradeCarBodyTireWidthFront': {'relative': ['FrontTireWidth']},
    'List_UpgradeCarBodyTireWidthRear': {'relative': ['RearTireWidth']},
    'List_UpgradeRimSizeFront': {'relative': ['FrontWheelDiameter']},
    'List_UpgradeRimSizeRear': {'relative': ['RearWheelDiameter']},
    'List_UpgradeCarBodyWeight': {'relative': ['Mass', 'InitialMass'] + WEIGHT},
    'List_UpgradeEngineRestrictorPlate': {},
    # FH6's 6-10 are its race gearboxes by gear count (six to ten speeds, less the count its race gearbox at 3 has)
    # and its 11 a four-speed: one set of ratios a gear count for every car, a final drive of the car's own. FH2
    # names a gearbox at levels 1-3 and at 4, its rally gearbox (Upgrades, TypeId 15), which FH6 hasn't and which
    # matches none of FH6's on the cars in both. FH6's six-, seven- and eight-speed and its four-speed go in at
    # FH6's levels, each named for FH2's shop ('named', shop_level_sql()); the nine- and ten-speed stay out, since
    # fitted to FH2's eight ratio columns they would be two more eight-speeds. A stock, street, sport or race
    # gearbox with more forward gears than eight is fitted to them (fit_gears()). Each has a name of its own that
    # says its gear count, as text (GEARBOX_NAMES)
    'List_UpgradeDrivetrainTransmission': {'rows': 'gearbox', 'gears': True,
                                           'named': {6: (15, 3, 293) + GEARBOX_NAMES[6], 7: (15, 3, 294) + GEARBOX_NAMES[7],
                                                     8: (15, 3, 295) + GEARBOX_NAMES[8], 11: (15, 3, 302) + GEARBOX_NAMES[11]}},
    # FH6's 4 is rally springs, as FH2's 4; its 5 is drift springs, which FH2 hasn't: named in FH2's shop as a kind of
    # race springs (FH6's shop id for them, 278), made from the base car's race springs ('template': level 3), so
    # they are adjustable as race springs are (FH2's tuning screen goes by a spring row's range, not its level)
    'List_UpgradeSpringDamper': {'rows': 'suspension', 'named': {5: (13, 3, 278) + SPRING_NAMES[5]}, 'template': {5: 3},
                                 'physics': [
        ('FrontSpringDamperPhysicsID', 'List_SpringDamperPhysics', 'SpringDamperPhysicsID', 'front springs', 500),
        ('RearSpringDamperPhysicsID', 'List_SpringDamperPhysics', 'SpringDamperPhysicsID', 'rear springs', 600)]},
    # the street cars' other parts, level for level as FH2's (170-177 of the 177 cars in both have the same levels):
    # as their stock rows (ROWS), the anti-roll bars' physics rows as the springs' are made
    'List_UpgradeAntiSwayFront': {'rows': 'front anti-roll bar', 'physics': [
        ('AntiSwayPhysicsID', 'List_AntiSwayPhysics', 'AntiSwayPhysicsID', 'front anti-roll bar physics', 500)]},
    'List_UpgradeAntiSwayRear': {'rows': 'rear anti-roll bar', 'physics': [
        ('AntiSwayPhysicsID', 'List_AntiSwayPhysics', 'AntiSwayPhysicsID', 'rear anti-roll bar physics', 600)]},
    'List_UpgradeBrakes': {'rows': 'brakes'},
    'List_UpgradeDrivetrainClutch': {'rows': 'clutch'},
    'List_UpgradeDrivetrainDriveline': {'rows': 'driveline'},
    # the roll cage comes with it: the carbin draws the upgrade's models by the row's Id, so the base car's rows are
    # changed where they are
    'List_UpgradeCarBodyChassisStiffness': {'rows': 'chassis', 'in_place': True},
    # 'ratio': FH6's ratio to its stock row, on the pack's (every stock engine part's torque scale is 1 in both games;
    # FH6 changed the gains, a third of them equal level for level, the median ratio 1.000; the flywheel's inertia is
    # on another scale, median 1.176; the displacement is the pack engine's)
    'List_UpgradeEngineFlywheel': {'ratio': ['MomentInertia']},
    'List_UpgradeEngineDisplacement': {'ratio': ['TorqueScale', 'Disp']},
    'List_UpgradeEngineIntake': {'ratio': ['TorqueScale']},
    'List_UpgradeEngineExhaust': {'ratio': ['TorqueScale']},
    'List_UpgradeEngineValves': {'ratio': ['TorqueScale']},
    'List_UpgradeEngineIgnition': {'ratio': ['TorqueScale']},
    'List_UpgradeEngineFuelSystem': {'ratio': ['TorqueScale']},
    'List_UpgradeEngineOilCooling': {'ratio': ['TorqueScale']},
    'List_UpgradeEnginePistonsCompression': {'ratio': ['TorqueScale']},
    # a camshaft upgrade has a torque curve of its own: FH6's, on the pack's rpm steps, its peak in the same ratio to
    # the stock curve's as in FH6 (cam_curve())
    'List_UpgradeEngineCamshaft': {'curve': True},
}
INTEGER = ('Disp',)
# body kits: the carbin's upgradable parts of these types draw them (fh6_car.py converts FH6's kit models and makes
# the carbin's parts of them). FH6's kits on its stock body each go in at Id car x 1000 + FH6's own n, which is what
# the carbin's part Ids say too; several at one level, as FH2's own (54 cars' front bumpers). FH6's other car bodies
# (its widebody kits: a car body upgrade with bumpers, skirts and hood of its own) FH2 hasn't. The aero a kit adds:
# FH2's and FH6's generic rows (1-7: the same drag and downforce, only AngleZeroDownforce differs) as they are, as
# FH2's own kits have them; a car's own (Id >= 1000), a row of the pack car's own made as the stock one's (AERO),
# Id car x 1000 + block + n. (table: ROWS name, carbin part type, AERO_ROWS name, aero Id block)
KITS = {'List_UpgradeCarBodyFrontBumper': ('front bumper', 34, 'front aero', 410),
        'List_UpgradeCarBodyRearBumper': ('rear bumper', 35, None, None),
        'List_UpgradeCarBodySideSkirt': ('side skirt', 37, None, None),
        'List_UpgradeCarBodyHood': ('hood', 36, None, None),
        'List_UpgradeRearWing': ('wing', 9, 'wing aero', 910)}


def kit_rows(f6, car6, db):
    """{table: FH6's kit rows to convert}: its upgrades on its stock body (the wing's: the car's) at levels FH2 uses
    for the table, by Id. Tables with none are left out."""
    body = one(f6, 'SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 1', car6)
    out = {}
    for t, (what, _, _, _) in KITS.items():
        where = ROWS[what][1]
        if where.startswith('Ordinal'):
            rows = [dict(zip(cols(f6, t), r)) for r in f6.execute(f'SELECT * FROM [{t}] WHERE Ordinal = ? AND IsStock = 0', (car6,))]
        elif body:
            key = next(c for c in cols(f6, t) if c.lower() == 'carbodyid')
            rows = [dict(zip(cols(f6, t), r)) for r in f6.execute(f'SELECT * FROM [{t}] WHERE [{key}] = ? AND IsStock = 0',
                                                                  (body['CarBodyID'],))]
        else:
            rows = []
        used = {r[0] for r in db.execute(f'SELECT DISTINCT Level FROM [{t}] WHERE IsStock = 0')}
        rows = sorted((r for r in rows if r['Level'] in used and 0 < r['Id'] % 1000 < 400), key=lambda r: r['Id'])
        if rows:
            out[t] = rows
    return out


# the maker a kit gets where FH2 hasn't FH6's (Liberty Walk, 660): Forza's own, FH2's race kits' (its logo). The stock
# row's (1) reads "Stock" with another maker's logo
GENERIC_MAKER = 492


def keep_base_kits(t, where, ns):
    """SQL moving the base car's kit rows `ns` (their n's) of table t to car x 1000 + 200 + n, where the deletes of the
    base car's kits (Id % 1000 < 200) leave them."""
    if not ns:
        return []
    return [f'UPDATE [{t}] SET Id = {{car}} * 1000 + 200 + Id % 1000 WHERE {where} AND IsStock = 0 AND '
            f'Id % 1000 IN ({",".join(map(str, ns))});']


def _kit_sets(db, f6, t, r6, pairs, log, where, n):
    """What a kit row takes from FH6's row r6 of table t, but its Id, level and stock flag: ({column: SQL value},
    the SQL to run before it (an aero row of the car's own, Id car x 1000 + the table's block + n), a note).
    `where`: the pack car's rows of the table whose stock row's aero a row of its own is made from."""
    what, _, aero, block = KITS[t]
    c2 = cols(db, t)
    sets, sql = {}, []
    # whether it has a model: FH6's (a part removal has none), not the template row's
    if 'RequiresGraphics' in c2 and r6.get('RequiresGraphics') is not None:
        sets['RequiresGraphics'] = str(int(r6['RequiresGraphics']))
    sets.update({k: value(fh2_value(k, r6[k], log)) for k in ROWS[what][2] + ['Price'] if k in c2 and k in r6})
    # its maker and part name: FH6's where FH2 has them (the makers are the same Ids, logos and all: 56, 206,
    # 492 ...; FH6's 660 FH2 hasn't: GENERIC_MAKER then; a part name of 0, as FH6's kits all have, FH2's own
    # kits have too), else the base car's upgrade at that level's
    low6 = {k.lower(): k for k in r6}
    for c in c2:
        lookup = {'manufacturerid': 'List_PartManufacturer', 'partsstringid': 'List_PartsStrings'}.get(c.lower())
        if (lookup or c.lower() == 'sequence') and c.lower() in low6:
            v = r6[low6[c.lower()]]  # (a part name is text: '0', 'BumperFRace's 27)
            if not lookup or str(v) == '0' or db.execute(f'SELECT 1 FROM {lookup} WHERE Id = ?', (v,)).fetchone():
                sets[c] = value(v)
            elif lookup == 'List_PartManufacturer' and db.execute(f'SELECT 1 FROM {lookup} WHERE Id = ?',
                                                                  (GENERIC_MAKER,)).fetchone():
                sets[c] = value(GENERIC_MAKER)  # not the base car's kit's: that'd name another maker
    note = ''
    if aero and 'AeroPhysicsID' in c2 and r6.get('AeroPhysicsID') is not None:
        aid = r6['AeroPhysicsID']
        if aid < 1000 and db.execute('SELECT 1 FROM List_AeroPhysics WHERE AeroPhysicsID = ?', (aid,)).fetchone():
            sets['AeroPhysicsID'] = str(aid)
            note = f' aero {aid}'
        else:
            a6 = one(f6, 'SELECT * FROM List_AeroPhysics WHERE AeroPhysicsID = ?', aid)
            if a6:
                ac = cols(db, 'List_AeroPhysics')
                new = f'{{car}} * 1000 + {block + n}'
                asets = {'AeroPhysicsID': new, **{k: value(a6[k]) for k in AERO[0] if k in ac and k in a6}}
                asets.update({k: value(a6[k] / factor(pairs, [aero], k)) for k in AERO[1] if k in a6})
                sql.append(f'INSERT INTO List_AeroPhysics ({",".join(map(q, ac))}) SELECT '
                           f'{",".join(asets.get(k, q(k)) for k in ac)} FROM List_AeroPhysics WHERE AeroPhysicsID = '
                           f'(SELECT AeroPhysicsID FROM [{t}] WHERE {where} AND IsStock = 1);')
                sets['AeroPhysicsID'] = new
                note = ' aero of its own'
    return sets, sql, note


# FH6's other car bodies (its widebody kits): a car body upgrade (List_UpgradeCarBody, part enum 2) naming a body
# row of its own (Data_CarBody: its width and track), with bumpers, skirts, a hood, tyre widths, weight and chassis
# rows of its own (the eight tables keyed by CarBodyID). FH2 has all of it, unused: no stock car has a second body,
# but its UpgradeTypes has the type (38, "Body Kit", in the Conversion area, part enum 2) and Upgrades its options
# (143 stock, 144 level 1: the same rows FH6 has), the shop lists a type with more than one row, and the garage
# resets the body's parts (enums 34-41) to the new body's stock ones on a swap (game+0x2cd090, game+0x104db30), as
# it does an engine's. A pack car's other bodies: body k (1, 2, 3, by FH6's Id) is Data_CarBody car x 1000 + k,
# its car body upgrade car x 1000 + FH6's own n; its rows in the body tables go in a block of their own,
# car x 1000 + 700 + 100 x (k - 1) + ..., clear of the car's (its kits under 400, its upgrades from 500):
# - the kit tables (KITS, but the wing: the car's): FH6's rows for that body, in Id order;
# - the others (chassis, tyre widths, weight): the car's own body's rows again (body_twin()), FH6's tyre width and
#   weight differences on them.
BODY_BLOCK = 700
BODY_STOCK = 49   # a body's stock row in a kit table FH6 gives it none in: the car's own body's again, at this


def body_twin(n, k):
    """The n (Id - car x 1000) of body k's copy of the car's own body's row n, in a table that isn't a kit table:
    None for an n it has no place for (the car's rows are under 50, or 500 to 549)."""
    if not (0 <= n < BODY_STOCK or 500 <= n < 550):
        return None
    return BODY_BLOCK + 100 * (k - 1) + (n - 450 if n >= 500 else n)


def body_rows(f6, car6):
    """FH6's other car bodies of a car, by Id (three at most: the blocks): [{n: its car body upgrade's Id - car x
    1000, k, body6: its CarBodyID, stock6: the stock body's, row: its List_UpgradeCarBody row, kit: {kit table:
    {FH6 row Id: (the pack row's n, FH6's row)}}}]. fh6_car.py's carbin and bodies_sql() both go by it."""
    c = cols(f6, 'List_UpgradeCarBody')
    rows = [dict(zip(c, r)) for r in f6.execute('SELECT * FROM List_UpgradeCarBody WHERE Ordinal = ? ORDER BY Id',
                                                (car6,))]
    stock6 = next((r['CarBodyID'] for r in rows if r['IsStock']), None)
    out = []
    for k, r in enumerate([r for r in rows if not r['IsStock']][:3], 1):
        kit = {}
        for t in KITS:
            c6 = cols(f6, t)
            key = next((x for x in c6 if x.lower() == 'carbodyid'), None)
            if key:
                rs = [dict(zip(c6, x)) for x in f6.execute(f'SELECT * FROM [{t}] WHERE [{key}] = ? ORDER BY Id',
                                                           (r['CarBodyID'],))]
                kit[t] = {x['Id']: (BODY_BLOCK + 100 * (k - 1) + i, x) for i, x in enumerate(rs[:BODY_STOCK])}
        out.append({'n': r['Id'] % 1000, 'k': k, 'body6': r['CarBodyID'], 'stock6': stock6, 'row': r, 'kit': kit})
    return out


def bodies_sql(db, f6, car6, wanted, pairs, log, own6=None):
    """SQL for FH6's other car bodies `wanted` (their n's: pack.ini bodies =, the ones fh6_car.py's carbin draws),
    run after the car's own body's rows are all made: each a copy of that body with FH6's differences. `own6`: the
    FH6 body the car's own was made of where that isn't FH6's stock one (look_rows()): the differences are from it,
    so that body's own kit is the car's body again."""
    sql, said = [], []
    have_maker = lambda m: db.execute('SELECT 1 FROM List_PartManufacturer WHERE Id = ?', (m,)).fetchone()
    own = '{car} * 1000'
    tables = [t for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall()
              if t != 'List_UpgradeCarBody' and any(c.lower() == 'carbodyid' for c in cols(db, t))]
    for b in body_rows(f6, car6):
        n, k, r6 = b['n'], b['k'], b['row']
        if n not in wanted:
            continue
        body = f'{{car}} * 1000 + {k}'
        block = BODY_BLOCK + 100 * (k - 1)
        sql.append(f'-- body kit {n}: FH6\'s car body {b["body6"]}, as body {{car}} * 1000 + {k}')
        # its body row: the car's own, with FH6's differences between the two bodies (width, track, ride height)
        b0 = one(f6, 'SELECT * FROM Data_CarBody WHERE Id = ?', own6 or b['stock6']) or {}
        bk = one(f6, 'SELECT * FROM Data_CarBody WHERE Id = ?', b['body6']) or {}
        num = lambda x: isinstance(x, (int, float))
        diff = {c: bk[c] - b0[c] for c in cols(db, 'Data_CarBody') if c != 'Id' and num(b0.get(c)) and num(bk.get(c))
                and abs(bk[c] - b0[c]) > 1e-9}
        dc = cols(db, 'Data_CarBody')
        sql.append(f'INSERT INTO Data_CarBody ({",".join(map(q, dc))}) SELECT ' +
                   ','.join(body if c == 'Id' else f'{q(c)} + {value(float(diff[c]))}' if c in diff else q(c)
                            for c in dc) +
                   f' FROM Data_CarBody WHERE Id = {own};')
        # the car body upgrade: level 1 (FH2's Upgrades has the type's options at 0 and 1 only)
        maker = r6.get('ManufacturerID') or 0
        maker = maker if have_maker(maker) else GENERIC_MAKER if have_maker(GENERIC_MAKER) else 0
        uc = cols(db, 'List_UpgradeCarBody')
        sets = {'id': f'{{car}} * 1000 + {n}', 'level': '1', 'carbodyid': body, 'isstock': '0',
                'manufacturerid': value(maker), 'massdiff': value(float(r6.get('MassDiff') or 0)),
                'price': value(int(r6.get('Price') or 0))}
        sql.append(f'INSERT INTO List_UpgradeCarBody ({",".join(map(q, uc))}) SELECT ' +
                   ','.join(sets.get(c.lower(), q(c)) for c in uc) +
                   ' FROM List_UpgradeCarBody WHERE Ordinal = {car} AND IsStock = 1;')
        made = []
        for t in tables:
            c2 = cols(db, t)
            key = next(c for c in c2 if c.lower() == 'carbodyid')
            where = f'[{key}] = {own}'
            stock_id = f'(SELECT Id FROM [{t}] WHERE {where} AND IsStock = 1)'
            if t in KITS:
                levels = {r[0] for r in db.execute(f'SELECT DISTINCT Level FROM [{t}]')}
                rows = [(pn, x) for pn, x in b['kit'].get(t, {}).values() if x['IsStock'] or x['Level'] in levels]
                if sum(1 for _, x in rows if x['IsStock']) != 1:
                    # FH6 gives the body no stock row here (or two): the car's own body's stock row again
                    rows = [(pn, x) for pn, x in rows if not x['IsStock']]
                    sql.append(f'INSERT INTO [{t}] ({",".join(map(q, c2))}) SELECT ' +
                               ','.join(f'{{car}} * 1000 + {block + BODY_STOCK}' if c == 'Id' else body if c == key
                                        else q(c) for c in c2) + f' FROM [{t}] WHERE Id = {stock_id};')
                for pn, x in rows:
                    rs = {'Id': f'{{car}} * 1000 + {pn}', key: body, 'IsStock': str(int(bool(x['IsStock']))),
                          'Level': str(x['Level'] if x['Level'] in levels else 0)}
                    # (an aero row of its own: in the front aero block's upper part, 460 to 489)
                    more, before, _ = _kit_sets(db, f6, t, x, pairs, log, where, 50 + 10 * (k - 1) + (pn - block) % 10)
                    rs.update({c: v for c, v in more.items() if c not in rs})
                    sql += before
                    sql.append(f'INSERT INTO [{t}] ({",".join(map(q, c2))}) SELECT '
                               f'{",".join(rs.get(c, q(c)) for c in c2)} FROM [{t}] WHERE Id = {stock_id};')
                made.append(f'{KITS[t][0]} {len(rows)}')
                continue
            # the car's own body's rows again (body_twin()'s Ids)
            new_id = (f'{{car}} * 1000 + {block} + CASE WHEN Id % 1000 >= 500 THEN Id % 1000 - 450 ELSE Id % 1000 END')
            sql.append(f'INSERT INTO [{t}] ({",".join(map(q, c2))}) SELECT ' +
                       ','.join(new_id if c == 'Id' else body if c == key else q(c) for c in c2) +
                       f' FROM [{t}] WHERE {where};')
            # FH6's differences between the two bodies' stock rows: the tyres' widths, the weight and where it sits
            c6 = cols(f6, t) if f6.execute('SELECT 1 FROM sqlite_master WHERE name = ?', (t,)).fetchone() else []
            k6 = next((c for c in c6 if c.lower() == 'carbodyid'), None)
            moved = []
            if k6 and 'IsStock' in c6:
                s0 = one(f6, f'SELECT * FROM [{t}] WHERE [{k6}] = ? AND IsStock = 1', own6 or b['stock6']) or {}
                sk = one(f6, f'SELECT * FROM [{t}] WHERE [{k6}] = ? AND IsStock = 1', b['body6']) or {}
                for c in BODY_DIFFS.get(t, []):
                    if c in c2 and num(s0.get(c)) and num(sk.get(c)) and abs(sk[c] - s0[c]) > 1e-9:
                        d = sk[c] - s0[c]
                        moved.append(f'{q(c)} = {q(c)} + {value(d if isinstance(d, int) else float(d))}')
            if moved:
                sql.append(f'UPDATE [{t}] SET {", ".join(moved)} WHERE [{key}] = {body};')
            made.append(t[len('List_UpgradeCarBody'):] + (f' ({len(moved)} of FH6\'s differences)' if moved else ''))
        m6 = r6.get('ManufacturerID')
        who = f'maker {maker}' + ('' if maker == m6 else f' (FH2 hasn\'t FH6\'s {m6})')
        wide = ', '.join(f'{c} {d:+.3f}' for c, d in diff.items() if 'Track' in c or c == 'Width')
        said.append(f'{n}: {who}; {wide}; ' + ', '.join(made))
    if said:
        log('  body kits, FH6\'s other car bodies as Body Kit conversions: ' + '; '.join(said))
    return sql


# what a second body's copies of the car's rows take from FH6: the difference between its two bodies' stock rows
BODY_DIFFS = {'List_UpgradeCarBodyTireWidthFront': ['FrontTireWidth'],
              'List_UpgradeCarBodyTireWidthRear': ['RearTireWidth'],
              'List_UpgradeCarBodyWeight': ['Mass', 'InitialMass'] + WEIGHT}


def kits_sql(db, f6, car6, pairs, log, tables, base_kits=None):
    """SQL for FH6's body kits (KITS) of `tables` (pack.ini kits =: the ones fh6_car.py drew in the carbin), the base
    car's of base_kits ({table: [n]}) kept beside them at 200 + n."""
    base_kits = base_kits or {}
    sql, done = [], []
    for t, rows in kit_rows(f6, car6, db).items():
        if t not in tables:
            continue
        what, _, aero, block = KITS[t]
        c2 = cols(db, t)
        key, val = upgrade_key(c2, t)
        where = f'[{key}] = {val}'
        stock_id = f'(SELECT Id FROM [{t}] WHERE {where} AND IsStock = 1)'
        made = []
        for r6 in rows:
            n = r6['Id'] % 1000
            template = (f'coalesce((SELECT Id FROM [{t}] WHERE {where} AND IsStock = 0 AND Level = {r6["Level"]} AND '
                        f'Id % 1000 < 500 ORDER BY Id LIMIT 1), {stock_id})')
            # in at n + 600 first, the base car's then deleted (they have the same n's), then moved down
            sets = {'Id': f'{{car}} * 1000 + {600 + n}', 'Level': str(r6['Level']), 'IsStock': '0'}
            more, before, note = _kit_sets(db, f6, t, r6, pairs, log, where, n)
            sets.update(more)
            sql += before
            sql.append(f'INSERT INTO [{t}] ({",".join(map(q, c2))}) SELECT {",".join(sets.get(k, q(k)) for k in c2)} '
                       f'FROM [{t}] WHERE Id = {template};')
            made.append(f'{n} (level {r6["Level"]}{note})')
        sql += keep_base_kits(t, where, base_kits.get(t, []))
        sql.append(f'DELETE FROM [{t}] WHERE {where} AND IsStock = 0 AND Id % 1000 < ' +
                   ('200;' if base_kits.get(t) else '500;'))
        sql.append(f'UPDATE [{t}] SET Id = Id - 600 WHERE {where} AND IsStock = 0 AND Id % 1000 >= 600;')
        done.append(f'{what}: ' + ', '.join(made))
    if done:
        log('  body kits, FH6\'s: ' + '; '.join(done))
    return sql
# tyres: FH2's are the same four on every car, by level (1 street compound 5, 2 sport 6, 3 race 7, 5 off-road 9);
# FH6's by its level: 1 and 15 street, 2 sport, 3 and 4 semi-slick, 6 slick (race), 5 rally, 7 off-road, 8 snow;
# 9 (drag slicks) FH2 hasn't
TYRE_LEVELS = {0: 0, 1: 1, 15: 1, 2: 2, 3: 3, 4: 3, 6: 3, 5: 5, 7: 5, 8: 5}
TYRES = 'List_UpgradeTireCompound'
# FH6's differentials keep their settings on another scale (fractions, where FH2 has torques): the base car's rows
# at the levels FH6 has, the others gone
LEVELS_ONLY = ('List_UpgradeDrivetrainDifferential',)
NOT_COPIED = {'id', 'level', 'isstock', 'ordinal', 'engineid', 'drivetrainid', 'carbodyid', 'manufacturerid',
              'partsstringid', 'releaseorder'}


def _fh6_rows(f6, t, car):
    """FH6's rows of an upgrade table for the car: (its stock row, its upgrades by level) or None."""
    c = cols(f6, t)
    key = upgrade_key(c, t)
    if not key or 'IsStock' not in c or 'Level' not in c:
        return None
    k = key[0].lower()
    if k == 'ordinal':
        v = car
    else:
        src = {'engineid': ('EngineID', 'List_UpgradeEngine'), 'drivetrainid': ('DrivetrainID', 'List_UpgradeDrivetrain'),
               'carbodyid': ('CarBodyID', 'List_UpgradeCarBody')}[k]
        r = f6.execute(f'SELECT {src[0]} FROM {src[1]} WHERE Ordinal = ? AND IsStock = 1', (car,)).fetchone()
        if not r:
            return None
        v = r[0]
    rows = [dict(zip(c, r)) for r in f6.execute(f'SELECT * FROM [{t}] WHERE [{key[0]}] = ?', (v,))]
    stock = [r for r in rows if r['IsStock']]
    return (stock[0] if stock else None), sorted((r for r in rows if not r['IsStock']), key=lambda r: (r['Level'], r['Id']))


# a physics row's (default, minimum, maximum) triples: the columns are converted by factors of their own (an anti-roll
# bar's 1.702, 1.579, 1.625), which broke a row's shape: FH2's every street and sport (level 0-2) bar and spring is
# fixed, minimum = maximum = default, its race and rally ones (3+) a range around the default, and so are FH6's (but
# 25 stock bars it has at minimum = maximum, another default). The street S15's stock front bar came out 18.8, its
# range 9.06 to 8.8
RANGES = [(f'Def{x}', f'Min{x}', f'Max{x}') for x in ('SpringRate', 'DampenBumpRate', 'DampenReboundRate', 'RideHeight',
                                                       'SwaybarStiffness')]


def ranges(sets, r6):
    """`sets` (column: SQL value) of a physics row made from FH6's `r6`, put back in FH6's shape: where FH6's minimum is
    its maximum, all three the default; else the range widened to hold the default."""
    for d, lo, hi in RANGES:
        if not all(k in sets and k in r6 for k in (d, lo, hi)):
            continue
        try:
            vd, vlo, vhi = float(sets[d]), float(sets[lo]), float(sets[hi])
        except ValueError:
            continue
        if r6[lo] == r6[hi]:
            sets[lo] = sets[hi] = sets[d]
        else:
            sets[lo], sets[hi] = value(min(vlo, vd)), value(max(vhi, vd))
    return sets


def cam_curve(f6, stock6, r6, grid):
    """A camshaft upgrade's torque curve: FH6's (r6's) on the pack's rpm steps (grid: carspecs.engine_sql()'s), carried
    on past its end at constant power as the stock one is; its peak in the same ratio to the stock curve's as in FH6;
    its engine braking in the same ratio too. (values, torque scale, engine braking ratio) or None."""
    s = one(f6, 'SELECT * FROM List_TorqueCurve WHERE TorqueCurveID = ?', stock6['TorqueCurveFullThrottleID'])
    u = one(f6, 'SELECT * FROM List_TorqueCurve WHERE TorqueCurveID = ?', r6['TorqueCurveFullThrottleID'])
    if not s or not u:
        return None
    sv = np.array([s[f'v{i}'] for i in range(s['NumTorqueValues'])], float)
    uv = np.array([u[f'v{i}'] for i in range(u['NumTorqueValues'])], float)
    if not sv.max() or not uv.max():
        return None
    rpm = np.linspace(0, grid['max_rpm'], grid['n'])
    top = float(r6['TorqueCurveMaxRPM'])
    own = np.linspace(0, top, len(uv))
    vals = np.where(rpm <= top, np.interp(rpm, own, uv), uv[-1] * top / np.maximum(rpm, 1)) / uv.max()
    ratio = (u['TorqueScale'] * uv.max()) / (s['TorqueScale'] * sv.max())
    braking = (u['ZeroThrottleTorqueScale'] / s['ZeroThrottleTorqueScale']
               if u.get('ZeroThrottleTorqueScale') and s.get('ZeroThrottleTorqueScale') else 1.0)
    return vals, grid['peak_nm'] * ratio, braking


def fit_gears(r6):
    """An FH6 gearbox row as FH2 can hold it: (the row, what was done to it or None). NumGears counts reverse in both
    games, and FH2 has ratio columns for eight forward gears (GearRatio1-8: its own gearboxes stop at eight) where
    FH6 has ten. 20 FH6 cars have nine or ten (the NSX Type S, Mercedes's and Nissan's nine-speeds, Ford's and Lexus's
    ten-speeds, the Jesko), and their rows went in saying nine or ten gears with eight ratios. One with more keeps its
    first gear and its top gear, so it pulls away and tops out as in FH6 (on their first eight gears, four of the 20
    would run out of revs short of the top speed FH6 lists: both F-450s' kind, the Raptor R's, the Jesko and Gemera),
    and of the gears between the six that leave the steps from gear to gear most even (the least sum of squared log
    steps; the lower gears where two choices are as even)."""
    n = int(r6.get('NumGears') or 0) - 1
    if n <= 8:
        return r6, None
    g = [r6.get(f'GearRatio{i}') for i in range(1, n + 1)]
    if all(isinstance(x, (int, float)) and x > 0 for x in g):
        def unevenness(keep):
            return sum(math.log(g[a] / g[b]) ** 2 for a, b in zip(keep, keep[1:]))
        keep = min(((0,) + mid + (n - 1,) for mid in itertools.combinations(range(1, n - 1), 6)), key=unevenness)
    else:
        keep = tuple(range(8))  # FH6 hasn't a ratio for each: its first eight columns as they are
    out = dict(r6)
    out['NumGears'] = 9
    out.update({f'GearRatio{i + 1}': g[k] for i, k in enumerate(keep)})
    left = [{2: '2nd', 3: '3rd'}.get(k + 1, f'{k + 1}th') for k in range(n) if k not in keep]
    return out, f'{n} forward gears, FH2 holds 8: its {" and ".join(left)} left out'


# FH2's rally gearbox (List_UpgradeDrivetrainTransmission level 4, "Rally Transmission"), which every FH2 car with
# gearbox upgrades has (353 drivetrains) and FH6 hasn't. FH2 makes it by one rule: six forward gears of one shape
# (350 of the 353: first gear x 1, 0.6217, 0.455, 0.3549, 0.2942, 0.2502), a final drive of 4.4, geared so that
# first gear at the stock redline is about 59.4 km/h on the rear tyres (top gear about 237 km/h; 4% spread over 349
# cars), the stock gearbox's reverse (350 of 353), the race gearbox's weight and inertia (all of them), no shift
# time, 2,400 credits.
RALLY_SHAPE = (1.0, 0.6217, 0.455, 0.3549, 0.2942, 0.2502)
RALLY_FINAL = 4.4
RALLY_FIRST_KMH = 59.39


def rally_gearbox_sql(log):
    """SQL that gives the pack car FH2's rally gearbox (RALLY_SHAPE's note), where it has a race gearbox (level 3) and
    a stock gearbox of three or more gears that isn't a CVT, and no level 4 gearbox yet. Id: the stock row's + 590."""
    t = 'List_UpgradeDrivetrainTransmission'
    rad = ('(SELECT RearWheelDiameterIN * 0.0254 / 2 + RearTireWidthMM * RearTireAspect / 100000.0 FROM Data_Car '
           'WHERE Id = {car})')
    red = '(SELECT RedlineRPM FROM List_UpgradeEngineCamshaft WHERE EngineID = {car} AND IsStock = 1)'
    first = f'({red} * 2 * 3.141592653589793 / 60 * {rad} * 3.6 / {RALLY_FIRST_KMH} / {RALLY_FINAL})'
    stock = f'(SELECT {{c}} FROM [{t}] WHERE DrivetrainID = {{{{car}}}} AND IsStock = 1)'
    sets = {'Id': stock.format(c='Id') + ' + 590', 'DrivetrainID': '{car}', 'Level': '4', 'IsStock': '0',
            'ManufacturerID': '0', 'Price': '2400', 'GearShiftTime': '0', 'FinalDriveRatio': repr(RALLY_FINAL),
            'NumGears': '7', 'GearRatio0': stock.format(c='GearRatio0'), 'GearRatio7': '-1', 'GearRatio8': '-1',
            'CVTShiftTime': '-1'}
    sets.update({f'GearRatio{i + 1}': f'round({first} * {s!r}, 3)' for i, s in enumerate(RALLY_SHAPE)})
    columns = ['Id', 'DrivetrainID', 'Level', 'IsStock', 'ManufacturerID', 'MassDiff', 'Price', 'MomentInertia',
               'GearShiftTime', 'FinalDriveRatio', 'NumGears'] + [f'GearRatio{i}' for i in range(9)] + ['CVTShiftTime']
    log('  rally gearbox: FH2\'s, by FH2\'s own rule (six gears, geared for about 59 km/h in first at the redline), '
        'where the car has a race gearbox')
    return [f'-- FH2\'s rally gearbox (rally_gearbox_sql())',
            f'INSERT INTO [{t}] ({",".join(map(q, columns))}) SELECT {",".join(sets.get(c, q(c)) for c in columns)} '
            f'FROM [{t}] WHERE DrivetrainID = {{car}} AND IsStock = 0 AND Level = 3 '
            f'AND NOT EXISTS (SELECT 1 FROM [{t}] WHERE DrivetrainID = {{car}} AND Level = 4) '
            f'AND {stock.format(c="NumGears")} >= 4 AND coalesce({stock.format(c="CVTShiftTime")}, -1) <= 0 '
            f'AND {red} > 0 AND {rad} > 0 ORDER BY Id LIMIT 1;']


def shop_level_sql(type_id, level, as_level, uid, name=None, about=None):
    """SQL that names a level of an upgrade type for FH2's shop, with the text and pictures of the level it is a kind
    of. The shop lists a car's parts by joining them to Upgrades on the type's PartEnum and the level (the game's
    query at 0x141F7D870: "Upgrades.Level = PartTable.Level AND Upgrades.IsException = PartTable.IsException"), so a
    part at a level Upgrades hasn't is never offered, and one row there offers that level on every car that has a
    part at it. The table is every car's, so the row is made once, whichever pack comes first: an id of its own (FH6's
    for the same level; FH2's stop at 273, and the game marks 271-273 as new) and no row where the level is named
    already. The game shows database text only by string table keys, and no FH2 text says a gear count, so the name
    is the kind's ("Race Transmission") until the platform can make keys: where it does (TEXT_NAMES), the row made
    here gets `name` and `about` as text, and the platform gives them keys in every language's table."""
    sql = ('INSERT OR IGNORE INTO Upgrades (id, TypeId, IsException, Name, Level, Description, IconPath, ImagePath) '
           f'SELECT {uid}, TypeId, IsException, Name, {level}, Description, IconPath, ImagePath FROM Upgrades '
           f'WHERE CAST(TypeId AS INTEGER) = {type_id} AND IsException = 0 AND Level = {as_level} AND NOT EXISTS '
           f'(SELECT 1 FROM Upgrades WHERE CAST(TypeId AS INTEGER) = {type_id} AND IsException = 0 AND Level = {level});')
    if name:
        text = lambda s: "'" + s.replace("'", "''") + "'"  # noqa: E731
        sql += (f'\n{FEATURES}\nUPDATE Upgrades SET Name = {text(name)}' + (f', Description = {text(about)}' if about else '') +
                f' WHERE id = {uid} AND CAST(TypeId AS INTEGER) = {type_id} AND IsException = 0 AND Level = {level} AND {TEXT_NAMES};')
    return sql


def upgrades_sql(db, f6, car6, pairs, log, source_level, grid=None, kits=(), low=()):
    """SQL for FH6's own upgrades and stock part levels (UPGRADES, TYRES, LEVELS_ONLY), on the pack car's rows.
    `source_level(table, key column)`: the level of the pack car's stock row there, None if it has none (its rows are
    copies of the base car's or its data template's). `grid`: the engine's torque curves' rpm steps and stock peak
    (carspecs.engine_sql()), for FH6's camshafts; without it, the base car's stay. `kits`: the body kit tables made
    FH6's (kits_sql()), whose stock rows take FH6's levels too. `low`: the springs (SpringDamperPhysicsIDs) that
    start at their lowest ride height, not FH6's default (look_rows(): the stock car sits at it)."""
    sql, done, stock_at = [], [], {}  # stock_at: each table's stock level once this SQL has run
    have = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    tables = [r[0] for r in f6.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'List_Upgrade%' "
                                       "ORDER BY name")]
    # the stock parts' levels: FH6's (its race car's race parts are tunable as race parts), where FH2 has stock rows
    # at that level in that table (all of them have level 3 ones: its own race cars'), and the upgrades there are
    # FH6's or none: on the base car's own ladder it would sit at one of its upgrades' levels (the GTD's anti-roll
    # bars: FH6's stock at 2, the base car's sport ones at 2)
    ours = {t for t, _ in stock_only_tables(f6, car6)} | set(UPGRADES) | {TYRES} | set(LEVELS_ONLY) | set(kits)
    levelled = []
    for t in tables:
        if t not in have or t in SWAPS or t not in ours:
            continue
        got = _fh6_rows(f6, t, car6)
        key = upgrade_key(cols(db, t), t)
        if not got or not got[0] or not key or 'Level' not in cols(db, t):
            continue
        lv = TYRE_LEVELS.get(got[0]['Level']) if t == TYRES else got[0]['Level']
        stock_at[t] = source_level(t, key[0])
        if lv is not None and db.execute(f'SELECT 1 FROM [{t}] WHERE IsStock = 1 AND Level = ? LIMIT 1', (lv,)).fetchone():
            sql.append(f'UPDATE [{t}] SET Level = {lv} WHERE [{key[0]}] = {key[1]} AND IsStock = 1;')
            if stock_at[t] is not None:
                stock_at[t] = lv
            if lv:
                levelled.append(f'{t[len("List_Upgrade"):]} {lv}')
    if levelled:
        log('  stock parts at FH6\'s levels: ' + ', '.join(levelled))

    for t in tables:
        if t not in have or (t not in UPGRADES and t != TYRES and t not in LEVELS_ONLY):
            continue
        got = _fh6_rows(f6, t, car6)
        if not got or not got[1]:
            continue
        stock6, ups6 = got
        c2 = cols(db, t)
        key, val = upgrade_key(c2, t)
        where = f'[{key}] = {val}'
        used = {r[0] for r in db.execute(f'SELECT DISTINCT Level FROM [{t}] WHERE IsStock = 0')}
        name = t[len('List_Upgrade'):]
        if t in LEVELS_ONLY:
            levels = sorted({r['Level'] for r in ups6})
            sql.append(f'DELETE FROM [{t}] WHERE {where} AND IsStock = 0 AND Level NOT IN ({",".join(map(str, levels))});')
            fit = sorted(set(levels) & used)
            done.append(f'{name}: the base car\'s at FH6\'s levels only ' +
                        (f'({", ".join(map(str, fit))})' if fit else f'(FH6\'s {", ".join(map(str, levels))}: FH2 has none, so none)'))
            continue
        spec = UPGRADES.get(t, {})
        if spec.get('curve') and (not grid or not stock6):
            done.append(f'{name}: the base car\'s (no torque curve steps to put FH6\'s on)')
            continue
        stock_id = f'(SELECT Id FROM [{t}] WHERE {where} AND IsStock = 1)'
        stock_lv = stock_at[t] if t in stock_at else source_level(t, key)  # its stock row's level: no upgrade goes there
        if stock6 and source_level(t, key) is None:
            # the pack car has none of these (its engine's template had no restrictor plate): FH6's stock row first,
            # every FH2 column from FH6's (Id car x 1000, as the pack's stock rows have)
            if any(k not in stock6 for k in c2):
                done.append(f'{name}: not made (FH6\'s rows lack {", ".join(k for k in c2 if k not in stock6)})')
                continue
            row = {k: value(stock6[k]) for k in c2}
            row.update({'Id': '{car} * 1000', key: val, 'IsStock': '1'})
            row.update({k: '0' for k in c2 if k.lower() in ('manufacturerid', 'partsstringid')})
            sql.append(f'INSERT INTO [{t}] ({",".join(map(q, c2))}) VALUES ({",".join(row[k] for k in c2)});')
            stock_lv = stock6['Level']
        rows_spec = ROWS.get(spec.get('rows')) if spec.get('rows') else None
        named = spec.get('named', {})  # levels FH2 has no part at, given a name in its shop
        kept, left, taken, n = [], [], {stock_lv}, 0
        if t == TYRES:
            std = {lv: db.execute(f'SELECT TireCompoundID, TireModelName, count(*) AS k FROM [{t}] WHERE IsStock = 0 AND '
                                  'Level = ? GROUP BY 1, 2 ORDER BY k DESC LIMIT 1', (lv,)).fetchone() for lv in (1, 2, 3, 5)}
        for r6 in ups6:
            lv = TYRE_LEVELS.get(r6['Level']) if t == TYRES else r6['Level']
            if lv is None or (lv not in used and lv not in named) or lv in taken:
                left.append(str(r6['Level']))
                continue
            fitted = None
            if spec.get('gears'):
                r6, fitted = fit_gears(r6)
            if lv not in used:
                if fitted:  # only a level whose rows FH2 holds whole is worth a place in the shop
                    left.append(str(r6['Level']))
                    continue
                sql.append(shop_level_sql(named[lv][0], lv, *named[lv][1:]))
                fitted = 'named in FH2\'s shop'
            taken.add(lv)
            n += 1
            new_id = f'{stock_id} + {500 + n}'
            tlv = spec.get('template', {}).get(lv, lv)  # the base car's upgrade it is made from: at its own level or another
            template = (f'coalesce((SELECT Id FROM [{t}] WHERE {where} AND IsStock = 0 AND Level = {tlv} AND Id % 1000 < 500 '
                        f'ORDER BY Id LIMIT 1), {stock_id})')
            sets = {'Id': new_id, 'Level': str(lv), 'IsStock': '0'}
            if t == TYRES:
                cid, model, _ = std[lv]
                sets.update({'TireCompoundID': str(cid), 'TireModelName': value(model)})
                sets.update({k: value(r6[k]) for k in SCALES + ['Price'] if k in c2 and k in r6})
            elif rows_spec:
                copy, conv = rows_spec[2], rows_spec[3]
                sets.update({k: value(fh2_value(k, r6[k], log)) for k in copy + ['Price'] if k in c2 and k in r6})
                same = [w for w in ROWS if ROWS[w][0] == t]  # the factors the stock row had (fh6_sql)
                sets.update({k: value(r6[k] / factor(pairs, same, k)) for k in conv if k in c2 and k in r6})
            else:
                rel, ratio = spec.get('relative', []), spec.get('ratio', [])
                for k in c2:
                    if k.lower() in NOT_COPIED or k not in r6:
                        continue
                    num = stock6 and isinstance(r6[k], (int, float)) and isinstance(stock6.get(k), (int, float))
                    if k in rel and num:
                        sets[k] = f'(SELECT [{k}] FROM [{t}] WHERE {where} AND IsStock = 1) + {value(r6[k] - stock6[k])}'
                    elif k in ratio and num and stock6[k]:
                        e = f'(SELECT [{k}] FROM [{t}] WHERE {where} AND IsStock = 1) * {value(r6[k] / stock6[k])}'
                        sets[k] = f'CAST(round({e}) AS INTEGER)' if k in INTEGER else e
                    else:
                        sets[k] = value(r6[k])
            if spec.get('curve'):
                got_curve = cam_curve(f6, stock6, r6, grid)
                if not got_curve:
                    taken.discard(lv)
                    n -= 1
                    left.append(str(r6['Level']))
                    continue
                vals, scale, braking = got_curve
                tc = cols(db, 'List_TorqueCurve')
                cnew = f'{{car}} * 1000 + {500 + n}'
                fixed = {'TorqueCurveID': cnew, 'TorqueScale': value(scale), 'NumTorqueValues': str(grid['n']),
                         'ZeroThrottleTorqueScale': f'[ZeroThrottleTorqueScale] * {value(braking)}'}
                fixed.update({f'v{i}': value(float(vals[i])) for i in range(grid['n'])})
                sql.append(f'INSERT INTO List_TorqueCurve ({",".join(map(q, tc))}) SELECT {",".join(fixed.get(c, q(c)) for c in tc)} '
                           f'FROM List_TorqueCurve WHERE TorqueCurveID = (SELECT TorqueCurveFullThrottleID FROM [{t}] '
                           f'WHERE {where} AND IsStock = 1);')
                sets.update({'TorqueCurveMaxRPM': value(grid['max_rpm']), 'NumRPMEntriesArray': str(grid['n']),
                             'TorqueCurveFullThrottleID': cnew})
            for col, pt, pid, rname, block in spec.get('physics', []):
                p6 = one(f6, f'SELECT * FROM [{pt}] WHERE [{pid}] = ?', r6[col])
                if not p6:
                    continue
                if r6[col] in low and p6.get('MinRideHeight') is not None:
                    p6['DefRideHeight'] = p6['MinRideHeight']
                pc = cols(db, pt)
                pnew = f'{{car}} * 1000 + {block + n}'
                copy, conv = ROWS[rname][2], ROWS[rname][3]
                psets = {pid: pnew}
                psets.update({k: value(fh2_value(k, p6[k], log)) for k in copy if k in pc and k in p6})
                same = [w for w in ROWS if ROWS[w][0] == pt]  # front and rear springs alike, as the stock's
                psets.update({k: value(p6[k] / factor(pairs, same, k)) for k in conv if k in pc and k in p6})
                ranges(psets, p6)
                sql.append(f'INSERT INTO [{pt}] ({",".join(map(q, pc))}) SELECT {",".join(psets.get(k, q(k)) for k in pc)} '
                           f'FROM [{pt}] WHERE [{pid}] = (SELECT [{col}] FROM [{t}] WHERE Id = {template});')
                sets[col] = pnew
            if spec.get('in_place'):
                # the base car's upgrade at that level made FH6's, its Id kept; a new one where it has none
                at = f'{where} AND IsStock = 0 AND Level = {lv} AND Id % 1000 < 500'
                upd = ', '.join(f'{q(k)} = {e}' for k, e in sets.items() if k not in ('Id', 'Level', 'IsStock'))
                sql.append(f'UPDATE [{t}] SET {upd} WHERE {at};')
                sql.append(f'INSERT INTO [{t}] ({",".join(map(q, c2))}) SELECT {",".join(sets.get(k, q(k)) for k in c2)} '
                           f'FROM [{t}] WHERE Id = {stock_id} AND NOT EXISTS (SELECT 1 FROM [{t}] WHERE {at});')
            else:
                sql.append(f'INSERT INTO [{t}] ({",".join(map(q, c2))}) SELECT {",".join(sets.get(k, q(k)) for k in c2)} '
                           f'FROM [{t}] WHERE Id = {template};')
            kept.append(f'{r6["Level"]}' + (f' as {lv}' if lv != r6['Level'] else '') + (f' ({fitted})' if fitted else ''))
        if spec.get('in_place'):
            keep = sorted(taken - {stock_lv, None})
            sql.append(f'DELETE FROM [{t}] WHERE {where} AND IsStock = 0 AND Id % 1000 < 500' +
                       (f' AND Level NOT IN ({",".join(map(str, keep))})' if keep else '') + ';')
        else:
            sql.append(f'DELETE FROM [{t}] WHERE {where} AND IsStock = 0 AND Id % 1000 < 500;')
        done.append(f'{name}: FH6\'s ' + (', '.join(kept) if kept else 'none') +
                    (f' (its {", ".join(left)} left out: FH2 has no such level' +
                     (' or holds fewer gears' if spec.get('gears') else '') + ', or it\'s taken)' if left else ''))
    if done:
        log('  upgrades, FH6\'s own: ' + '; '.join(done))
    return sql


# FH6's wheel spacers (List_UpgradeCarBodyTrackSpacingFront and ...Rear; FH5 has the same): by car body, a stock row
# and up to three options, each a Spacing in metres. It is how much wider that end's track is, each wheel half of it
# further out: FH6's Forza Edition cars' painted bodywork is wider than their plain cars' by about their stock
# Spacing (the Tacoma's 0.25 m for 0.3, the Hongguang's 0.24 for 0.335), where twice it would put the tyres 14 to 21
# cm outside their arches. FH2 has no such part and no such column.
# - The stock row's Spacing is how the car stands: eight Forza Edition cars and a race car have one (-0.045 to
#   0.335 m), on a body row that keeps the plain car's track, so without it their wheels sit up to 17 cm inside
#   their wide arches each side. It goes on the body's track (stock_spacing()).
# - The options go into tables of the same names, with the same meaning, which the FH2 Mod Platform makes parts of
#   FH2's shop from (its docs/car-packs.md, "Wheel spacers": Front and Rear Track Width, under Tires & Rims). The
#   SQL makes the tables where there are none, so on a platform from before them the rows are in nobody's way.
#   The platform leaves a car's front ones out where its engine has restrictor plates (27 of FH6's 485 cars with
#   front options, race cars) and its rear ones where its electric motor has parts (14 of 495): FH2 keeps those
#   in the part slots the spacers borrow.
SPACERS = (('List_UpgradeCarBodyTrackSpacingFront', 'ModelFrontTrackOuter', 'front'),
           ('List_UpgradeCarBodyTrackSpacingRear', 'ModelRearTrackOuter', 'rear'))


def _spacing(f6, t, body6):
    """An FH6 car body's rows in a spacing table: (its stock Spacing, [(Level, Spacing, Price) of its options, by
    Level, each Level once, as a gain on the stock one])."""
    if not f6.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (t,)).fetchone():
        return 0.0, []
    c = cols(f6, t)
    key = next((k for k in c if k.lower() == 'carbodyid'), None)
    if not key or not {'Spacing', 'IsStock', 'Level'} <= set(c):
        return 0.0, []
    rows = [dict(zip(c, r)) for r in f6.execute(f'SELECT * FROM [{t}] WHERE [{key}] = ? ORDER BY Level, Id', (body6,))]
    own = next((r['Spacing'] for r in rows if r['IsStock']), None) or 0.0
    ups, seen = [], set()
    for r in rows:
        if r['IsStock'] or not r['Level'] or r['Level'] < 1 or r['Level'] in seen or r['Spacing'] is None:
            continue
        seen.add(r['Level'])
        ups.append((r['Level'], round(r['Spacing'] - own, 4), max(int(r.get('Price') or 0), 0)))
    return float(own), ups


def stock_spacing(f6, body, log):
    """An FH6 Data_CarBody row with its stock wheel spacing on its track (SPACERS): the row, changed in place."""
    said = []
    for t, column, end in SPACERS:
        own, _ = _spacing(f6, t, body['Id'])
        if own and isinstance(body.get(column), (int, float)):
            said.append(f'{end} {body[column]:g} -> {body[column] + own:g} m ({own * 100:+.1f} cm)')
            body[column] = round(body[column] + own, 6)
    if said:
        log('  track to the tyres\' outer faces, with FH6\'s stock wheel spacing: ' + ', '.join(said))
    return body


def spacers_sql(f6, body6, log):
    """SQL for FH6's wheel spacer options of a car body (SPACERS), on the pack car's own body ({car} x 1000): the
    platform's two tables, made where there are none, a stock row of no spacing and FH6's options, each the gain
    on FH6's stock row (which is on the body's track already: stock_spacing())."""
    sql, said = [], []
    for t, _, end in SPACERS:
        _, ups = _spacing(f6, t, body6)
        ups = [(lv, s, price) for lv, s, price in ups if 0 < s <= 0.5 and lv <= 99]
        if not ups:
            continue
        sql.append(f'CREATE TABLE IF NOT EXISTS [{t}] (Id INTEGER PRIMARY KEY, CarBodyId INT, Spacing REAL, IsStock INT, '
                   'Level INT, Price INT);')
        sql.append(f'DELETE FROM [{t}] WHERE CarBodyId = {{car}} * 1000;')
        rows = ['({car} * 1000, {car} * 1000, 0.0, 1, 0, 0)'] + \
               [f'({{car}} * 1000 + {lv}, {{car}} * 1000, {s!r}, 0, {lv}, {price})' for lv, s, price in ups]
        sql.append(f'INSERT INTO [{t}] (Id, CarBodyId, Spacing, IsStock, Level, Price) VALUES ' + ', '.join(rows) + ';')
        said.append(f'{end} ' + ', '.join(f'{s * 1000:g}' for _, s, _ in ups) + ' mm')
    if said:
        log('  wheel spacers, FH6\'s own (how much wider the track is; parts in the shop with FH2 Mod Platform 2.9.3 or '
            'later): ' + '; '.join(said))
    return sql


def stock_only(f6, car):
    """BODY_UPGRADES' names (and tables) where FH6 gives the car its stock row and no upgrades (stock_only_tables()):
    [(name, table)]. A race car's are all six (the #36 Dream Project S15: its race bumper, wing and roll cage are
    stock, nothing to fit). FH2's own cars with only a stock row in one of these tables never draw that part as an
    upgradable part: a plain part (22 front bumpers, the Aston DBS TF's and BMW M5 TF's among them) or none."""
    tables = {t for t, _ in stock_only_tables(f6, car)}
    return [(name, ROWS[name][0]) for name in BODY_UPGRADES if ROWS[name][0] in tables]


def shared(f2, f6):
    """[(FH2 stock rows, FH6 stock rows)] for the cars in both games. A Forza Motorsport car FH6 hasn't got (its
    rows put beside FH6's by fm_db.py, for fh6_car.py --game fm) is not one of them: its rows are FH6's terms as
    worked out, not FH6's own, and the factors are to be FH6's."""
    pairs = []
    try:
        added = {r[0] for r in f6.execute('SELECT Id FROM FM_Bridge_Cars')}
    except sqlite3.Error:
        added = set()
    for media, a in f2.execute('SELECT MediaName, Id FROM Data_Car').fetchall():
        b = f6.execute('SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (media,)).fetchone()
        if b and b[0] not in added:
            s2, s6 = stock(f2, a), stock(f6, b[0])
            if s2 and s6 and s2.get('engine') and s6.get('engine'):  # the factors read engine rows
                pairs.append((s2, s6))
    return pairs


def factor(pairs, whats, c):
    """The median FH6/FH2 ratio of column c over the shared cars' rows (of any of `whats`) where both are non-zero."""
    r = [s6[w][c] / s2[w][c] for s2, s6 in pairs for w in whats
         if s2.get(w) and s6.get(w) and isinstance(s2[w].get(c), (int, float)) and isinstance(s6[w].get(c), (int, float))
         and s2[w][c] and s6[w][c]]
    return float(np.median(r)) if r else 1.0


def value(v):
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return str(int(v)) if isinstance(v, (int, np.integer)) else repr(float(v))


# FH6's List_Cylinders has 13 (2 cylinders) and 14 (1 cylinder), which FH2's lacks (it stops at 12; Data_Car and
# Data_Engine would point at nothing): FH2's own two-cylinder 595SS has 11 (3 cylinders), so 11 for both
CYLINDERS = {13: 11, 14: 11}


def fh2_value(column, v, log):
    """An FH6 value copied as is, as FH2 has it: a cylinder Id FH2 lacks as the nearest it has (CYLINDERS)."""
    if column == 'CylinderID' and v in CYLINDERS:
        log(f'  {column} {v}: FH2 has no such cylinder row, {CYLINDERS[v]} (3 cylinders, as FH2\'s own 595SS)')
        return CYLINDERS[v]
    return v


def drivetrain_sql(db, old_id, log):
    """A drivetrain of its own, Id {car}: a copy of its base car's stock one (Data_Drivetrain and the tables keyed
    by DrivetrainID, their rows' Ids renumbered as the car's are), on its stock List_UpgradeDrivetrain row."""
    base = db.execute('SELECT DrivetrainID FROM List_UpgradeDrivetrain WHERE Ordinal = ? AND IsStock = 1', (old_id,)).fetchone()[0]
    new, lo, hi = '{car}', base * 1000, base * 1000 + 999
    sql = [f'-- its own drivetrain, Id {{car}}: a copy of drivetrain {base}']
    for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
        cs = cols(db, t)
        key = next((c for c in cs if c.lower() == 'drivetrainid'), None)
        # Powertrains' DrivetrainId is a drive type (1-3, its 8 icon rows), not a drivetrain: a copy duplicated Id 0
        # (drivetrains 1-3: TOY_2000GT_69's, FER_250GTO_64's)
        if not key or t in ('List_UpgradeDrivetrain', 'Powertrains') or not db.execute(f'SELECT 1 FROM [{t}] WHERE [{key}] = ? LIMIT 1', (base,)).fetchone():
            continue
        exprs = [new if c == key else
                 f'CASE WHEN {q(c)} BETWEEN {lo} AND {hi} THEN {q(c)} - {lo} + {new} * 1000 ELSE {q(c)} END' if c.lower().endswith('id')
                 else q(c) for c in cs]
        sql.append(f'INSERT INTO [{t}] ({",".join(map(q, cs))}) SELECT {",".join(exprs)} FROM [{t}] '
                   f'WHERE [{key}] = {base}{carspecs.own_rows(db, t, cs, lo, hi)};')
    sql.append(f'UPDATE List_UpgradeDrivetrain SET DrivetrainID = {new} WHERE Ordinal = {new} AND IsStock = 1;')
    log(f'  drivetrain: its own, a copy of drivetrain {base}')
    return sql


def swaps_sql(db, f6, car6, data_id, log):
    """FH6's drivetrain swaps as the car's, in place of its data template's (make_car_pack.py copies the template's
    List_UpgradeDrivetrain rows with its other mechanical rows, so a car had the swaps of the stock car its drivetrain
    was copied from). Both games keep a swap as a row that names one of a few drivetrains every car shares, each
    with a gearbox, clutch, differential and driveline of its own: 2102 (all-wheel drive) and 2170 (rear-wheel
    drive) are in both games under those Ids, with the same drive type and shift system (FH2: 395 of its 396 swap
    rows, FH6: 738 of 743), and on the 178 cars in both every swap FH2 has is the same drivetrain and PowertrainId
    in FH6. A swap is carried where FH2 has FH6's drivetrain so and swaps to it itself; FH6's electric one (3774,
    five cars) it hasn't. Its PowertrainId (the drive and where the engine sits: rows 0-7 in both), weight and weight
    distribution are FH6's; its price FH2's for that swap (5,000 on every one: FH6's 10,000 is its own economy's); its
    level 1 or 2 in FH6's order (FH2's lone all-wheel-drive swaps are at 1, FH6's always at 2); its manufacturer the
    stock row's, as FH2's swaps have it (FH6's is a row FH2 hasn't). SQL lines."""
    c2, c6 = cols(db, 'List_UpgradeDrivetrain'), cols(f6, 'List_UpgradeDrivetrain')
    rows6 = [{k.lower(): v for k, v in zip(c6, r)} for r in f6.execute(
        'SELECT * FROM List_UpgradeDrivetrain WHERE Ordinal = ? AND IsStock = 0 ORDER BY Level, Id', (car6,))]
    mine = db.execute('SELECT d.DrivetypeID FROM List_UpgradeDrivetrain u JOIN Data_Drivetrain d ON d.DrivetrainID = '
                      'u.DrivetrainID WHERE u.Ordinal = ? AND u.IsStock = 1', (data_id,)).fetchone()
    sql = ['-- its drivetrain swaps: FH6\'s, for its data template\'s',
           'DELETE FROM List_UpgradeDrivetrain WHERE Ordinal = {car} AND IsStock = 0;']
    kept, left = [], []
    for r in rows6:
        dt = r['drivetrainid']
        d6 = one(f6, 'SELECT * FROM Data_Drivetrain WHERE DrivetrainID = ?', dt)
        d2 = one(db, 'SELECT * FROM Data_Drivetrain WHERE DrivetrainID = ?', dt)
        price = db.execute('SELECT Price, count(*) AS n FROM List_UpgradeDrivetrain WHERE DrivetrainID = ? AND IsStock = 0 '
                           'GROUP BY 1 ORDER BY n DESC LIMIT 1', (dt,)).fetchone()
        if not (d6 and d2 and price and all(d6.get(k) == d2.get(k) for k in ('DrivetypeID', 'ShiftSystemID'))):
            left.append(f'drivetrain {dt} (FH2 has no such swap)')
            continue
        kind = (db.execute('SELECT DriveType FROM List_DriveType WHERE ID = ?', (d2['DrivetypeID'],)).fetchone() or
                [f'drive type {d2["DrivetypeID"]}'])[0]
        if mine and mine[0] == d2['DrivetypeID']:
            left.append(f'{kind} (the drive its data template\'s drivetrain has already)')
            continue
        if not db.execute('SELECT 1 FROM Powertrains WHERE Id = ?', (r['powertrainid'],)).fetchone():
            left.append(f'{kind} (FH2 has no powertrain {r["powertrainid"]})')
            continue
        lv = len(kept) + 1
        sets = {'id': f'[Id] + {lv}', 'drivetrainid': str(int(dt)), 'powertrainid': str(int(r['powertrainid'])),
                'massdiff': value(float(r['massdiff'] or 0)), 'weightdistdiff': value(float(r['weightdistdiff'] or 0)),
                'level': str(lv), 'price': str(int(price[0])), 'isstock': '0'}
        sql.append(f'INSERT INTO List_UpgradeDrivetrain ({",".join(map(q, c2))}) SELECT '
                   f'{",".join(sets.get(c.lower(), q(c)) for c in c2)} FROM List_UpgradeDrivetrain '
                   'WHERE Ordinal = {car} AND IsStock = 1;')
        kept.append(f'{kind} (drivetrain {dt}, level {lv}, {float(r["massdiff"] or 0):+.1f} kg)')
    log('  drivetrain swaps: ' + ('FH6\'s own: ' + ', '.join(kept) if kept else 'none') +
        (f'; left out: {", ".join(left)}' if left else '') + ('' if rows6 else ' (FH6 has none for it)'))
    return sql


# the table of the stock forced induction row each aspiration has, in both games (List_Aspiration: 2 Turbo, 3 Twin
# Turbo, 4 Quad Turbo, 5 DSC, 6 CSC); every one also has a stock intercooler row (FH2: 142 of 142, FH6: 342 of 342).
# A naturally aspirated engine's rows in these tables are its aspiration conversions: the turbos and superchargers
# that can be fitted to it, none of them stock, with the intercoolers that go with them. Both games keep them so
# (FH2: 204 of its 212 naturally aspirated engines have some, FH6: 300 of 344), at levels 1-3, and on the cars in
# both most rows are the same level for level (a single turbo's 123 of 132, a twin's 129 of 168, a supercharger's
# 97 of 144 and 123 of 136; the weight distribution change apart, which FH6 rounds), FH6's own where it retuned one
STOCK_FORCED = {2: 'List_UpgradeEngineTurboSingle', 3: 'List_UpgradeEngineTurboTwin', 4: 'List_UpgradeEngineTurboQuad',
                5: 'List_UpgradeEngineDSC', 6: 'List_UpgradeEngineCSC'}


def forced_sql(db, f6, engine6, aspiration, log):
    """An FH6 engine's forced induction rows (carspecs.FORCED tables, stock and upgrades) as the car's engine's,
    Id {car} * 1000 + the row's own number: SQL lines and what they are, or None (and why, logged) where FH6 hasn't
    the stock rows its aspiration needs. FH2's columns (FH6's own few left out) and FH2's levels. A naturally
    aspirated engine's (aspiration 1) are its aspiration conversions (STOCK_FORCED's note): None where it has none,
    or where FH6 gives it a stock turbo or supercharger all the same."""
    need = STOCK_FORCED.get(aspiration)
    have = {t for t in sorted(FORCED) if f6.execute(f'SELECT 1 FROM [{t}] WHERE EngineID = ? AND IsStock = 1', (engine6,)).fetchone()}
    if aspiration == 1:
        if have & set(STOCK_FORCED.values()):
            log(f'  engine: FH6 calls it naturally aspirated but has stock rows in {sorted(t[18:] for t in have)}: '
                f'its aspiration conversions left out')
            return None
    elif not need or need not in have or 'List_UpgradeEngineIntercooler' not in have:
        log(f'  engine: FH6 says aspiration {aspiration} but has stock rows in {sorted(t[18:] for t in have)}: '
            f'naturally aspirated here, the boost in its curve')
        return None
    sql, what = [f'-- its {"aspiration conversions" if aspiration == 1 else "forced induction"}, from FH6 engine {engine6}'], []
    for t in sorted(FORCED):
        c2, c6 = cols(db, t), set(cols(f6, t))
        use = [c for c in c2 if c in c6]
        top = db.execute(f'SELECT max(Level) FROM [{t}]').fetchone()[0] or 3
        if t in TURBO_LEVELS and f6.execute(f'SELECT 1 FROM [{t}] WHERE EngineID = ? AND Level = ?', (engine6, top + 1)).fetchone():
            sql.append(shop_level_sql(TURBO_LEVELS[t][0], top + 1, *TURBO_LEVELS[t][1:]))
            top += 1  # FH6's level 4 turbo, named in FH2's shop
        rows = [dict(zip(use, r)) for r in f6.execute(f'SELECT {",".join(map(q, use))} FROM [{t}] WHERE EngineID = ? '
                                                     f'AND Level <= ? ORDER BY Level, Id', (engine6, top))]
        if not rows:
            continue
        left = f6.execute(f'SELECT count(*) FROM [{t}] WHERE EngineID = ? AND Level > ?', (engine6, top)).fetchone()[0]
        for r in rows:
            n = r['Id'] - engine6 * 1000
            n = n if 0 <= n < 1000 else 0 if r['IsStock'] else r['Level']
            vals = [f'{{car}} * 1000 + {n}' if c == 'Id' else '{car}' if c == 'EngineID' else
                    'NULL' if r[c] is None else value(r[c]) for c in use]
            sql.append(f'INSERT INTO [{t}] ({",".join(map(q, use))}) VALUES ({",".join(vals)});')
        what.append(f'{t[18:]} levels {",".join(str(r["Level"]) for r in rows)}' +
                    (f' (FH6\'s {left} above level {top} left out)' if left else ''))
    return (sql, what) if what else None


MOTOR_SOUND = 'TES_ModelS_14'  # FH2's only electric car's sound (its Data_Motor MediaName): an electric car's stock one


def motor_sql(db, f6, car6, gtd, specs, log):
    """An electric car's motor, as FH2's own electric car (the Tesla) has one: a stock List_UpgradeMotor row naming a
    Data_Motor row, whose TorqueCurveFullThrottleID is a List_TorqueCurve row, and List_UpgradeMotorParts rows keyed by
    the motor (levels 0-3, their TorqueScale); no List_UpgradeEngine rows. FH6 keeps them the same way, in the same
    columns, its curves in N m as FH2's (TorqueScale x the curve's highest value = SimPeakTorque x 100 in both: the
    Tesla's 601 N m, the Ami's 40). So the car's motor is FH6's: MotorID {car}, its curve {car} * 1000 + 100, its parts
    {car} * 1000 + n; the engine rows the pack copied from the data template go. Its sound name is a stock electric
    car's (engine_sound_base, else MOTOR_SOUND), which SynthWrapper renames to the car's own. FH6's motor swaps (upgrade
    levels naming other motors; FH2's one electric car has none) are left out. (SQL lines, Data_Car values)."""
    val = lambda v: 'NULL' if v is None else value(v)  # noqa: E731
    m6, t6, c6 = gtd['motor'], gtd['torque curve'], gtd['car']
    if not m6 or not t6:
        raise SystemExit(f'FH6\'s car {car6}: its stock motor or its torque curve is missing')
    sql = [f'-- its own motor, Id {{car}}: FH6\'s motor {m6["MotorID"]} (an electric car: no engine rows)',
           'DELETE FROM List_UpgradeEngine WHERE Ordinal = {car};']
    curve = '{car} * 1000 + 100'
    tc = cols(db, 'List_TorqueCurve')
    t6, m6 = dict(t6), dict(m6)
    red6, n6 = m6['RedlineRPM'], t6['NumTorqueValues']
    want = float(specs.get('motor_redline') or 0)
    if want > red6:
        # a higher redline (pack.ini motor_redline =): FH6's curve to its redline, then constant power to the new one
        # (an electric motor's torque past its base speed), then FH6's own fall past its redline. Motor curves run
        # from 0 in 100 rpm steps, a few hundred rpm past the redline (the Ami's 0-7000 for 6700)
        old = [t6[f'v{i}'] for i in range(n6)]
        r6 = int(red6 // 100)
        r = int(want // 100)
        tail = [x * red6 / (r * 100) for x in old[r6 + 1:]]  # FH6's fall, from where the carried-on curve ends
        vals = old[:r6 + 1] + [old[r6] * red6 / (i * 100) for i in range(r6 + 1, r + 1)] + tail
        if len(vals) > 246:
            raise SystemExit(f'motor_redline {want:g}: past what a torque curve holds (246 values, 100 rpm apart)')
        t6.update({f'v{i}': v for i, v in enumerate(vals)}, NumTorqueValues=len(vals))
        m6.update(RedlineRPM=float(r * 100), NumRPMEntriesArray=len(vals))
        log(f'  motor redline {red6:.0f} -> {r * 100} rpm (motor_redline): FH6\'s curve to {red6:.0f}, then at constant '
            f'power, then FH6\'s fall past it; {len(vals)} values')
    sql.append(f'INSERT INTO List_TorqueCurve ({",".join(map(q, tc))}) VALUES (' +
               ','.join(curve if c == 'TorqueCurveID' else val(t6.get(c)) for c in tc) + ');')
    sound = specs.get('engine_sound_base') or specs.get('engine_sound') or MOTOR_SOUND
    fixed = {'MotorID': '{car}', 'TorqueCurveFullThrottleID': curve, 'MediaName': value(sound)}
    mc = cols(db, 'Data_Motor')
    sql.append(f'INSERT INTO Data_Motor ({",".join(map(q, mc))}) VALUES (' +
               ','.join(fixed.get(c) or val(m6.get(c)) for c in mc) + ');')
    u6 = one(f6, 'SELECT * FROM List_UpgradeMotor WHERE Ordinal = ? AND IsStock = 1', car6)
    fixed = {'Id': '{car} * 1000', 'Ordinal': '{car}', 'MotorID': '{car}', 'Level': '0', 'IsStock': '1', 'ManufacturerID': '0',
             'Price': '0', 'MassDiff': '0.0', 'WeightDistDiff': '0.0'}
    uc = cols(db, 'List_UpgradeMotor')
    sql.append(f'INSERT INTO List_UpgradeMotor ({",".join(map(q, uc))}) VALUES (' +
               ','.join(fixed.get(c) or val(u6.get(c)) for c in uc) + ');')
    pc = cols(db, 'List_UpgradeMotorParts')
    cur = f6.execute('SELECT * FROM List_UpgradeMotorParts WHERE MotorID = ? AND Level <= 3 ORDER BY IsStock DESC, Level, Id',
                     (m6['MotorID'],))
    names = [c[0] for c in cur.description]
    parts = [dict(zip(names, r)) for r in cur.fetchall()]
    if not any(r['IsStock'] for r in parts):  # every motor has its stock part (FH2's Tesla's: TorqueScale 1.0)
        parts.insert(0, {'Level': 0, 'IsStock': 1, 'MassDiff': 0.0, 'WeightDistDiff': 0.0, 'Price': 0, 'TorqueScale': 1.0})
    for i, r in enumerate(parts):
        fixed = {'Id': f'{{car}} * 1000 + {i}', 'MotorID': '{car}', 'ManufacturerID': '0'}
        sql.append(f'INSERT INTO List_UpgradeMotorParts ({",".join(map(q, pc))}) VALUES (' +
                   ','.join(fixed.get(c) or val(r.get(c)) for c in pc) + ');')
    swaps = f6.execute('SELECT count(*) FROM List_UpgradeMotor WHERE Ordinal = ? AND IsStock = 0', (car6,)).fetchone()[0]
    peak = t6['TorqueScale'] * max(t6[f'v{i}'] for i in range(t6['NumTorqueValues']))
    levels = ', '.join(str(r['Level']) for r in parts)
    scales = ', '.join(format(r['TorqueScale'], 'g') for r in parts)
    log(f'  motor: FH6\'s ({c6["SimPeakPower"] * 100 / HP:.0f} hp, {peak:.0f} N m, redline {m6["RedlineRPM"]:.0f}, '
        f'battery {m6["BatteryCapacity"]:.1f} kWh), its torque curve as it is; motor parts at levels {levels} '
        f'(torque x {scales}); sound name {sound}' + (f'; FH6\'s {swaps} motor swaps left out' if swaps else ''))
    return sql, {'AspirationTypeId': c6['AspirationTypeId']}


def fh6_sql(db, fh6_path, old_id, specs, log, data_id=None):
    """SQL lines for the car's stock physics from FH6 (its own body is made already), and the Data_Car values.
    `data_id`: the data template whose engine and drivetrain (and rim rows) the car's are copies of; the body, its
    weight rows and the aero parts are the base car's (`old_id`)."""
    data_id = data_id or old_id
    f6 = open_db(fh6_path)
    media = specs['fh6']
    row = f6.execute('SELECT Id FROM Data_Car WHERE MediaName = ? COLLATE NOCASE', (media,)).fetchone()
    if not row:
        raise SystemExit(f'fh6 = {media}: FH6 has no such car')
    gtd = stock(f6, row[0])
    if gtd is None:
        raise SystemExit(f'fh6 = {media}: FH6 has no stock body, drivetrain, or engine or motor row for it, which these '
                         'specs need')
    own_body6, low_springs = look_rows(f6, row[0], gtd, specs, log)  # as it's meant to be seen (a mod car's)
    if gtd.get('body'):
        stock_spacing(f6, gtd['body'], log)  # FH6's stock wheel spacing is part of its track
    base = stock(db, old_id)
    if base is None:
        raise SystemExit(f'car {old_id} (the data template): no stock engine row (the Tesla?): give a car with an engine')
    pairs = shared(db, f6)
    log(f'  FH6: {media} (car {row[0]}); {len(pairs)} cars in both games say what carries over')
    sql, car = [], {}

    cam_top, grid = None, {}
    if gtd.get('motor'):  # an electric car: FH6's motor (motor_sql())
        s, c = motor_sql(db, f6, row[0], gtd, specs, log)
        sql += s
        car.update(c)
        c6 = gtd['car']
    else:
        # engine: FH6's torque curve; a forced induction engine's as it is with FH6's own turbo or supercharger rows,
        # a naturally aspirated one's at its listed peak torque
        tc, cam, c6, e6 = gtd['torque curve'], gtd['camshaft'], gtd['car'], gtd['engine']
        curve = [tc[f'v{i}'] for i in range(tc['NumTorqueValues'])]
        peak_nm, own_nm = c6['SimPeakTorque'] * 100, tc['TorqueScale'] * max(curve)
        espec = {'displacement': c6['Displacement'],
                 **{k: specs[k] for k in ('engine_sound', 'engine_sound_base', 'engine_name') if specs.get(k)}}
        # FH6's own camshaft upgrades (upgrades_sql()) where it has some at FH2's levels (1-3): the torque curves run past
        # the highest of their redlines, not the base engine's upgrades' (a car with none keeps the steps it had)
        cams6 = f6.execute('SELECT Level, IsStock, RedlineRPM FROM List_UpgradeEngineCamshaft WHERE EngineID = ?',
                           (e6['EngineID'],)).fetchall()
        cam_top = max((r for _, _, r in cams6), default=None) if any(not st and lv <= 3 for lv, st, _ in cams6) else None
        grid = {}
        aspiration = (e6 or {}).get('AspirationID_Stock') or 1
        fi = forced_sql(db, f6, e6['EngineID'], aspiration, log) if aspiration != 1 else None
        if fi:
            kind = (f6.execute('SELECT * FROM List_Aspiration WHERE ' + cols(f6, 'List_Aspiration')[0] + ' = ?', (aspiration,))
                    .fetchone() or [None, aspiration])[1]
            log(f'  engine: FH6\'s torque curve as it is, {own_nm / LBFT:.0f} lb-ft before boost; FH6\'s own forced induction '
                f'({kind}, {e6["StockBoost-bar"]:g} bar: {"; ".join(fi[1])}) for its listed {peak_nm / LBFT:.0f} lb-ft; '
                f'redline {cam["RedlineRPM"]:.0f}')
            forced = {'aspiration': aspiration, 'boost': e6['StockBoost-bar'],
                      'graph': (e6.get('EngineGraphingMaxPower'), e6.get('EngineGraphingMaxTorque'))}
            s, c = carspecs.engine_sql(db, data_id, espec, log, curve=(curve, cam['TorqueCurveMaxRPM'], own_nm, cam['RedlineRPM']),
                                       forced=forced, top_redline=cam_top, grid=grid, zero=tc.get('ZeroThrottleTorqueScale'))
            sql += s + fi[0]
        else:
            log(f'  engine: FH6\'s torque curve, {own_nm / LBFT:.0f} lb-ft without boost, at its listed '
                f'{peak_nm / LBFT:.0f} lb-ft (x{peak_nm / own_nm:.3f}); redline {cam["RedlineRPM"]:.0f}')
            s, c = carspecs.engine_sql(db, data_id, espec, log, curve=(curve, cam['TorqueCurveMaxRPM'], peak_nm, cam['RedlineRPM']),
                                       top_redline=cam_top, grid=grid, zero=tc.get('ZeroThrottleTorqueScale'))
            sql += s
            # FH6's aspiration conversions (forced_sql()): for an engine FH6 calls naturally aspirated, not one made
            # so here for want of its stock rows, whose boost is in its curve already
            if aspiration == 1:
                conv = forced_sql(db, f6, e6['EngineID'], 1, log)
                if conv:
                    sql += conv[0]
                log('  aspiration conversions: ' + ('FH6\'s own: ' + '; '.join(conv[1]) if conv else 'none'))
        fw6 = gtd.get('flywheel') or {}
        log(f'  revs: FH6\'s engine inertia {e6.get("MomentInertia") or 0:g}, flywheel {fw6.get("MomentInertia") or 0:g} '
            f'and zero-throttle torque {tc.get("ZeroThrottleTorqueScale") or 0:g}, as they are (how fast its revs rise '
            f'and fall)')
        car.update(c)
    sql += drivetrain_sql(db, data_id, log)
    if gtd.get('gearbox'):  # more forward gears than FH2 has ratio columns for: fitted to them (fit_gears())
        gtd['gearbox'], fitted = fit_gears(gtd['gearbox'])
        if fitted:
            log(f'  gearbox: FH6\'s has {fitted}')

    # Data_Car
    copy, conv = CAR
    car.update({k: fh2_value(k, c6[k], log) for k in copy})
    if isinstance(car.get('NumGears'), (int, float)) and car['NumGears'] > 8:
        car['NumGears'] = 8  # its forward gears, as its gearbox is made (fit_gears())
    f = {k: factor(pairs, ['car'], k) for k in conv}
    car.update({k: c6[k] / f[k] for k in conv})
    log('  car: ' + ', '.join(f'{k} {c6[k]:g} -> {car[k]:.4g}' for k in conv))

    # weight (its own body rows add the difference, as carspecs.body_sql does), centre of mass
    s, c = carspecs.body_sql(db, old_id, gtd['weight']['Mass'], log)
    sql += s
    car.update(c)
    shift = {k: gtd['weight'][k] - base['weight'][k] for k in WEIGHT}
    sql.append('UPDATE List_UpgradeCarBodyWeight SET ' + ', '.join(f'{q(k)} = {q(k)} + {v!r}' for k, v in shift.items()) +
               ' WHERE CarBodyId = {car} * 1000;')

    # tyre and rim sizes (with their upgrades), as carspecs.tires_sql does
    body = db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 1', (old_id,)).fetchone()[0]
    text = '{FrontTireWidthMM}/{FrontTireAspect} R{FrontWheelDiameterIN}, {RearTireWidthMM}/{RearTireAspect} R{RearWheelDiameterIN}'.format(**c6)
    sql += carspecs.tires_sql(db, data_id, text, body, log)[0]

    # the stock rows
    for what, (t, where, copy, conv) in ROWS.items():
        r6 = gtd.get(what)
        if not r6:
            if not (gtd.get('motor') and what in ('engine', 'camshaft', 'flywheel')):  # an electric car has none
                log(f'  {what}: FH6 has no stock row; the base car\'s stays')
            continue
        have = set(cols(db, t))
        sets = {k: value(fh2_value(k, r6[k], log)) for k in copy if k in have and k in r6}
        fs = {k: factor(pairs, [w for w in ROWS if ROWS[w][0] == t], k) for k in conv if k in have}
        sets.update({k: value(r6[k] / fk) for k, fk in fs.items()})
        ranges(sets, r6)  # a fixed bar or spring stays fixed (RANGES)
        if sets:
            sql.append(f'UPDATE [{t}] SET ' + ', '.join(f'{q(k)} = {v}' for k, v in sets.items()) + f' WHERE {where};')
        if fs:
            log(f'  {what}: ' + ', '.join(f'{k} {r6[k]:g} -> {r6[k] / fk:.4g} (/{fk:.3f})' for k, fk in fs.items()))

    # parts FH6 has no upgrades for (stock_only_tables()): the base car's upgrades of them left out (and fh6_car makes
    # the carbin's body parts of them plain, FH6's models drawn as they are). The pack's rows are copies of the base
    # car's (body, wing) or the data template's (the rest), keyed as FH6's are
    have = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    eng = db.execute('SELECT EngineID FROM List_UpgradeEngine WHERE Ordinal = ? AND IsStock = 1', (data_id,)).fetchone()
    dtr = db.execute('SELECT DrivetrainID FROM List_UpgradeDrivetrain WHERE Ordinal = ? AND IsStock = 1', (data_id,)).fetchone()
    source = {'engineid': eng and eng[0], 'drivetrainid': dtr and dtr[0], 'carbodyid': old_id * 1000}
    def src_of(t, keycol):  # the car (engine, drivetrain, body) whose rows the pack's are copies of
        k = keycol.lower()
        return source.get(k) if k != 'ordinal' else (old_id if t in [ROWS[w][0] for w in BODY_UPGRADES] else data_id)

    # the base car's own kits kept beside FH6's (pack.ini base_kits = type: n ...; fh6_car.py draws them): at
    # car x 1000 + 200 + n, clear of FH6's kits' n's
    base_kits = {}
    for part in str(specs.get('base_kits') or '').split(';'):
        typ, _, ns = part.partition(':')
        if typ.strip().isdigit():
            base_kits.update({t: [int(x) for x in ns.split() if x.isdigit()] for t, v in KITS.items() if v[1] == int(typ)})
    gone = []
    for t, _ in stock_only_tables(f6, row[0]):
        if t not in have or 'IsStock' not in cols(db, t):
            continue
        key = upgrade_key(cols(db, t), t)
        if not key:
            continue
        src = src_of(t, key[0])
        n = db.execute(f'SELECT count(*) FROM [{t}] WHERE [{key[0]}] = ? AND IsStock = 0', (src,)).fetchone()[0] if src else 0
        if n:
            sql += keep_base_kits(t, f'[{key[0]}] = {key[1]}', base_kits.get(t, []))
            sql.append(f'DELETE FROM [{t}] WHERE [{key[0]}] = {key[1]} AND IsStock = 0' +
                       (' AND Id % 1000 < 200;' if base_kits.get(t) else ';'))
            gone.append(f'{t[len("List_Upgrade"):]} ({n - len(base_kits.get(t, []))})')
    if gone:
        log(f'  upgrades FH6 has none of, the base car\'s left out ({len(gone)} parts): ' + ', '.join(gone))

    # the parts FH6 has upgrades for: FH6's own, and the stock parts at FH6's levels
    def source_level(t, keycol):
        r = src_of(t, keycol) and db.execute(f'SELECT Level FROM [{t}] WHERE [{keycol}] = ? AND IsStock = 1',
                                             (src_of(t, keycol),)).fetchone()
        return r[0] if r else None
    # body kits: the types fh6_car.py drew FH6's kit models for in the carbin (pack.ini kits = carbin part types)
    kit_types = {int(x) for x in str(specs.get('kits') or '').replace(',', ' ').split() if x.isdigit()}
    kit_tables = [t for t, v in KITS.items() if v[1] in kit_types]
    sql += upgrades_sql(db, f6, row[0], pairs, log, source_level, grid if cam_top else None, kit_tables, low_springs)
    sql += kits_sql(db, f6, row[0], pairs, log, kit_tables, base_kits)
    if gtd.get('body'):
        sql += spacers_sql(f6, gtd['body']['Id'], log)
    # a table of kept kits neither did (FH6 has upgrades there, none at FH2's levels): kept the same way
    done_kits = {t for t, _ in stock_only_tables(f6, row[0])} | (set(kit_rows(f6, row[0], db)) & set(kit_tables))
    for t, ns in base_kits.items():
        if t not in done_kits:
            key = upgrade_key(cols(db, t), t)
            sql += keep_base_kits(t, f'[{key[0]}] = {key[1]}', ns)
            sql.append(f'DELETE FROM [{t}] WHERE [{key[0]}] = {key[1]} AND IsStock = 0 AND Id % 1000 < 200;')
    if base_kits:
        log('  body kits, the base car\'s kept: ' + '; '.join(f'{KITS[t][0]} {", ".join(map(str, ns))} (as {", ".join(str(200 + n) for n in ns)})'
                                                           for t, ns in base_kits.items()))

    # aero of its own
    ac = cols(db, 'List_AeroPhysics')
    for what, (part, t, where, n) in AERO_ROWS.items():
        r6, template = gtd.get(what), base.get(what)
        if not r6 or not template or not any(r6[k] for k in AERO_FORCES):
            continue
        new = f'{{car}} * 1000 + {n}'
        sets = {'AeroPhysicsID': new, **{k: value(r6[k]) for k in AERO[0] if k in ac}}
        if db.execute('SELECT 1 FROM List_AeroPhysics WHERE AeroPhysicsID = ?', (old_id * 1000 + n,)).fetchone():
            # the base car's own aero row of that number, which make_car_pack copies as the car's (pointed_sql)
            sql.append(f'DELETE FROM List_AeroPhysics WHERE AeroPhysicsID = {new};')
        sql.append(f'INSERT INTO List_AeroPhysics ({",".join(map(q, ac))}) SELECT {",".join(sets.get(c, q(c)) for c in ac)} '
                   f'FROM List_AeroPhysics WHERE AeroPhysicsID = {template["AeroPhysicsID"]};')
        sql.append(f'UPDATE [{t}] SET AeroPhysicsID = {new} WHERE {where};')
        log(f'  {what}: FH6\'s as it is, ' + ', '.join(f'{k} {r6[k]:g}' for k in AERO_FORCES))

    # tyre compound: the one FH2 gives most of the cars with FH6's
    mine = (gtd['tyre compound']['TireCompoundID'], gtd['tyre compound']['TireModelName'])
    seen = collections.Counter((s2['tyre compound']['TireCompoundID'], s2['tyre compound']['TireModelName'])
                               for s2, s6 in pairs if s2['tyre compound'] and s6['tyre compound'] and
                               (s6['tyre compound']['TireCompoundID'], s6['tyre compound']['TireModelName']) == mine)
    why = None
    if seen:
        (cid, model), k = seen.most_common(1)[0]
        why = f'as for {k} of {sum(seen.values())} cars'
    else:
        # no car in both games has it with that tyre model: the cars with FH6's compound with any; else, for a slick
        # (FH6's racing, hard and upgrade slicks, drag slicks), FH2's race tyre: the commonest row of its grippiest
        # road compound any car has (7 DOTCompetition with tyre model b, 325 rows, the race tyre of most cars; FH2
        # lists an 8 RacingSlick no car has). The #36 Dream Project S15 (1051 hp, FH6's 13 Slick) was left on its
        # base car's road compound
        any_model = collections.Counter((s2['tyre compound']['TireCompoundID'], s2['tyre compound']['TireModelName'])
                                        for s2, s6 in pairs if s2['tyre compound'] and s6['tyre compound'] and
                                        s6['tyre compound']['TireCompoundID'] == mine[0])
        name6 = (f6.execute('SELECT DisplayName FROM List_TireCompound WHERE TireCompoundID = ?', (mine[0],)).fetchone()
                 or [''])[0] or ''
        race = None
        if any(w in f'{name6} {mine[1]}'.lower() for w in ('slick', 'racing', 'drag')):
            race = db.execute("SELECT u.TireCompoundID, u.TireModelName, count(*) AS n FROM List_UpgradeTireCompound u "
                              "JOIN List_TireCompound c ON c.TireCompoundID = u.TireCompoundID WHERE u.IsStock = 0 AND "
                              "lower(c.DisplayName) NOT LIKE '%offroad%' AND lower(c.DisplayName) NOT LIKE '%truck%' "
                              "GROUP BY 1, 2 ORDER BY 1 DESC, n DESC LIMIT 1").fetchone()
        if race:  # a slick as FH2's race tyre (its look too: the one car in both games with FH6's 13 has a street one)
            cid, model, k = race
            why = f'FH2\'s race tyre for FH6\'s {name6} (no car in both games has it so; {k} FH2 upgrade rows)'
        elif any_model:
            (cid, model), k = any_model.most_common(1)[0]
            why = f'as for {k} of {sum(any_model.values())} cars with FH6\'s {mine[0]} (other tyre models)'
    if why:
        sql.append(f'UPDATE List_UpgradeTireCompound SET TireCompoundID = {cid}, TireModelName = {value(model)} '
                   'WHERE Ordinal = {car} AND IsStock = 1;')
        log(f'  tyre compound: FH6\'s {mine[0]} ({mine[1]}) -> {cid} ({model}), {why}')
    else:
        log(f'  tyre compound: no car in both games has FH6\'s {mine[0]} ({mine[1]}); the base car\'s stays')

    # what the copies of the base car's rows left the base car's although FH6 has it or FH2 has a rule of its own
    # (audit of a pack against its base car, FH6 and the 336 drivable stock cars):
    # - the part positions (CarPartPositions): FH6's, the same for 99.9 % of the rows of the cars in both games
    for pid, x, y, z in f6.execute('SELECT PartId, PartPosX, PartPosY, PartPosZ FROM CarPartPositions WHERE Ordinal = ?',
                                   (row[0],)):
        sql.append(f'UPDATE CarPartPositions SET PartPosX = {x!r}, PartPosY = {y!r}, PartPosZ = {z!r} '
                   f'WHERE Ordinal = {{car}} AND PartId = {int(pid)};')
    # - a spring's TirePivotX: the stock tyre's width in metres, on every stock car, front and rear, stock row and
    #   upgrades (the M3 GTR pack kept the E36's 0.245 behind a 255 tyre)
    if 'TirePivotX' in cols(db, 'List_SpringDamperPhysics'):
        for axle in ('Front', 'Rear'):
            sql.append(f'UPDATE List_SpringDamperPhysics SET TirePivotX = {c6[axle + "TireWidthMM"] / 1000!r} WHERE '
                       f'SpringDamperPhysicsID IN (SELECT {axle}SpringDamperPhysicsID FROM List_UpgradeSpringDamper '
                       'WHERE Ordinal = {car});')
    # - the grip scalars: the body's mass / 2000 (two thirds of stock cars; the rest split it by the weight
    #   distribution) and five times that (98 %); they stayed the base car's mass's
    scal = [c for c in cols(db, 'Data_Car') if c.endswith('ScalarMax') and c[:-3] + 'Clamp' in cols(db, 'Data_Car')]
    if scal:
        m2 = gtd['weight']['Mass'] / 2000
        sql.append('UPDATE Data_Car SET ' + ', '.join(f'{q(c)} = {m2!r}, {q(c[:-3] + "Clamp")} = {5 * m2!r}' for c in scal) +
                   ' WHERE Id = {car};')
        log(f'  grip scalars: {m2:.4f} and {5 * m2:.4f} (the body\'s {gtd["weight"]["Mass"]:g} kg); tyre pivots '
            f'{c6["FrontTireWidthMM"] / 1000:g} and {c6["RearTireWidthMM"] / 1000:g} m (the tyres\' widths)')

    # ratings and class: FH6's in FH2's terms, by a straight-line fit over the shared cars (FH2's own fit for the
    # simulated figures would run past every car it knows: FH6's grip and braking beat all of FH2's)
    rated = {}
    for c in carspecs.RATED:
        x = np.array([s6['car'][c] for s2, s6 in pairs])
        coef, *_ = np.linalg.lstsq(np.c_[np.ones_like(x), x], np.array([s2['car'][c] for s2, s6 in pairs]), rcond=None)
        rated[c] = coef[0] + coef[1] * c6[c]
    # the cameras: FH6's own row (CameraOverrides: hood, bumper, chase and cockpit offsets) for the base car's, which
    # placed them for its own body (the Ami's cockpit camera 16 cm low, its hood camera 0.22 m up for FH6's 0.6). FH6's
    # are in FH2's terms: for the 176 cars in both, each column is the same in 31-100% of them and correlates
    # 0.86-1.0 (FH6 moved some cockpit cameras a few cm)
    cam6 = one(f6, 'SELECT * FROM CameraOverrides WHERE CarId = ?', row[0])
    cam2 = one(db, 'SELECT * FROM CameraOverrides WHERE CarId = ?', old_id)
    if cam6 and cam2:
        ccols = [c for c in cols(db, 'CameraOverrides') if c != 'CarId' and cam6.get(c) is not None]
        moved = [c for c in ccols if abs(float(cam6[c]) - float(cam2.get(c) or 0)) > 1e-6]
        if moved:
            sql.append('UPDATE CameraOverrides SET ' + ', '.join(f'{q(c)} = {value(cam6[c])}' for c in ccols) +
                       ' WHERE CarId = {car};')
            log('  cameras: FH6\'s own: ' + ', '.join(f'{c} {float(cam2.get(c) or 0):g} -> {float(cam6[c]):g}' for c in moved))
    elif not cam6:
        log('  cameras: FH6 has no row for it; the base car\'s stay')
    if gtd.get('motor'):
        # an electric car: its drivetrain swaps are the data template's, a petrol car's with its gearboxes (the Ami's
        # Ka's: 6 speeds, so it shifted); FH2's Tesla's one swap is an electric drivetrain of its own (one speed), as
        # FH6's are. They go; FH6's own (a drivetrain of the car's own) aren't made yet
        n6 = f6.execute('SELECT count(*) FROM List_UpgradeDrivetrain WHERE Ordinal = ? AND IsStock = 0', (row[0],)).fetchone()[0]
        sql.append('DELETE FROM List_UpgradeDrivetrain WHERE Ordinal = {car} AND IsStock = 0;')
        log('  drivetrain swaps: none (an electric car keeps its one-speed drivetrain; the data template\'s swaps have '
            'its gearboxes' + (f'; FH6\'s {n6} swap(s) aren\'t made yet' if n6 else '') + ')')
    else:
        sql += swaps_sql(db, f6, row[0], data_id, log)
    sql += rally_gearbox_sql(log)
    # FH6's other car bodies the carbin draws (pack.ini bodies = their n's): last, as they copy the car's own body
    wanted = {int(x) for x in str(specs.get('bodies') or '').replace(',', ' ').split() if x.isdigit()}
    if wanted:
        sql += bodies_sql(db, f6, row[0], wanted, pairs, log, own_body6)
    car.update(carspecs.rate(db, {k: car[k] for k in SIM}, log, 'FH6\'s ratings in FH2\'s terms', rated))
    log(f'  {c6["SimPeakPower"] * 100 / HP:.0f} hp, {c6["SimPeakTorque"] * 100 / LBFT:.0f} lb-ft, {c6["CurbWeight"] * 100:.0f} kg, '
        f'{c6["TopSpeed-mph"]:g} mph, 0-60 {c6["Time:0-60-sec"]:g} s')
    return sql, car
