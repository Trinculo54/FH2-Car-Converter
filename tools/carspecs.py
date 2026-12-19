"""A pack car's own engine, body and performance figures from its real specs, as SQL for
make_car_pack.py (the car's Id is {car:<media name>} there).

pack.ini keys (in a [car ...] section), all optional:

  power = 815 @ 7400        peak power, hp at rpm      \\  the car gets an engine of its own (a copy of
  torque = 664 @ 4800       peak torque, lb-ft at rpm   >  the base car's, Id {car}), with a stock torque
  redline = 7500            rpm                         /  curve through those points
  engine_sound = FOR_MustangGT500_13   the engine sound to use (an engine's MediaName: its sound bank)
  engine_name = 5.2L V8 - DSC          as the game shows it
  displacement = 5163                  cc
  weight = 1969                        kg: its own body-upgrade rows add the difference from its base car's
                                       body (List_UpgradeCarBody.MassDiff)
  tires = 325/30 ZR20, 345/30 ZR20     front, rear: the stock tyre and rim sizes (upgrades move with them);
                                       the car gets a body of its own (tyre widths are its body's)
  track = 1725, 1734                   mm, front, rear, wheel centre to centre (as published): where its tyres
                                       are drawn (its own body's, as with tires)
  track_wider = 0.16, 0.17             m, front, rear: its tyres' outer faces that much further apart than its
                                       data has them (with fh6 = too: an FH6 mod car wider than the car it replaces)
  top_speed = 202                     mph       \\
  zero_to_60 = 3.2                     s          \\  its performance figures; with handles_like (a stock
  zero_to_100 = 6.6                    s          /  car whose cornering grip and braking it's close to)
  quarter_mile = 10.6 @ 134.9          s @ mph   /   they give its ratings, PerformanceIndex and class
  handles_like = CHE_CorvetteZ06_15
  fh6 = FOR_MustangGTD_25              instead of the specs above: the stock physics of that Forza Horizon 6 car,
                                       from FH6's database (fh6specs.py; make_car_pack.py --fh6)

How FH2 keeps these:
- An engine's torque is its camshaft row's stock curve (List_UpgradeEngineCamshaft.TorqueCurveFullThrottleID):
  List_TorqueCurve.TorqueScale (N m) times NumTorqueValues values from 0 to TorqueCurveMaxRPM, evenly spaced.
  For the 2015 Mustang GT that peaks at 313.9 kW at 6,500 rpm, as Data_Engine.EngineGraphingMaxPower and
  Data_Car.SimPeakPower (in 100 W) say. The other part tables keyed by EngineID scale it (TorqueScale).
- A car's weight is its body's: List_UpgradeCarBodyWeight.Mass (kg) for the body List_UpgradeCarBody points at;
  Data_Car.CurbWeight is that over 100. No stock car has a stock List_UpgradeCarBody row with a MassDiff, but the
  game adds it: 1000 kg there took the 2015 Mustang GT from A 749 to B 654.
- The Autoshow shows a car's stored ratings, PerformanceIndex and class; once it's owned, the game works them out
  itself (and the PI it shows is roughly 906 x PerformanceIndex + 127).
- The carbin names its upgradeable models (bumpers, wing, roll cage) by part Id and body Id: the DB rows' Ids. A body
  of its own changes them, so make_car_pack.py has the platform set the body's in the carbin too (part-ids.txt).
- Tyre sizes: Data_Car (Front/RearTireWidthMM, -TireAspect, -WheelDiameterIN) for the Autoshow; an owned car's come
  from its installed upgrades, the rim diameter's (List_UpgradeRimSize*, the car's) and the tyre width's
  (List_UpgradeCarBodyTireWidth*, its body's).
- Where the wheels are drawn across the car: at the body's Data_CarBody.ModelFront/RearTrackOuter (m), the tyres'
  outer faces (the 2015 Mustang GT: 1.837 front, its published 1,582 mm track and 255 mm tyres). Wider tyres
  with the same values grow inwards.
- The Autoshow's ratings come from Data_Car (SpeedRating, HandlingRating, AccelerationRating, LaunchRating,
  BrakingRating), and so does PerformanceIndex (0..1) with ClassID (0 D .. 5 S2). Over the game's own cars
  they follow the Sim* figures closely (a least-squares fit, done here on the game's database at each build:
  PerformanceIndex to within about 0.025), which is how this sets them.

The real engine's forced induction is in its stock curve, so its copy gets no supercharger or turbo upgrades,
and no swap to another engine. (An FH6 car keeps its own forced induction: fh6specs.py, engine_sql's forced.)
"""
import math
import re

import numpy as np

HP = 745.7          # W
LBFT = 1.35582      # N m
MPH = 0.44704       # m/s
RPM = 2 * math.pi / 60

SIM = ['SimTopSpeed', 'SimTimeTo60MPH', 'SimTimeTo100MPH', 'SimTimeQuarterMile', 'SimLatGees60MPH', 'SimLatGees120MPH',
       'SimBrakeDistance60MPH', 'SimBrakeDistance100MPH']
RATED = ['SpeedRating', 'HandlingRating', 'AccelerationRating', 'LaunchRating', 'BrakingRating', 'PerformanceIndex']
# what fh6 = gives (fh6specs.py), so the specs can't give it too
FROM_FH6 = ['power', 'torque', 'redline', 'displacement', 'weight', 'tires', 'track', 'top_speed', 'zero_to_60',
            'zero_to_100', 'quarter_mile', 'handles_like']
FORCED = {'List_UpgradeEngineDSC', 'List_UpgradeEngineCSC', 'List_UpgradeEngineTurboSingle', 'List_UpgradeEngineTurboTwin',
          'List_UpgradeEngineTurboQuad', 'List_UpgradeEngineIntercooler'}


def at(text, unit):
    """'815 @ 7400' -> (815.0, 7400.0)"""
    a, _, b = text.partition('@')
    if not b:
        raise SystemExit(f'"{text}": give it as <{unit}> @ <rpm>')
    return float(a), float(b)


def cols(db, t):
    return [r[1] for r in db.execute(f'PRAGMA table_info([{t}])')]


def q(c):
    return f'[{c}]'


def own_rows(db, t, cs, lo, hi):
    """' AND [Id] BETWEEN lo AND hi' for a table whose Id is unique (its key, or a unique index of its own), else '':
    a copied row that keeps an Id outside the base's block clashes with the row it was copied from, and one failed
    statement leaves a pack's whole SQL out. Stock FH2 has a few such rows (car 1460's rim sizes); a database another
    mod made can have more where stock has none (a tester's: the TRMNL RX-7 pack, on the 575, failed whole with
    UNIQUE constraint failed: List_UpgradeRimSizeFront.Id)."""
    idc = next((c for c in cs if c.lower() == 'id'), None)
    if not idc:
        return ''
    unique = [r[1] for r in db.execute(f'PRAGMA table_info([{t}])') if r[5]] == [idc] or any(
        u and [r[2] for r in db.execute(f'PRAGMA index_info([{name}])')] == [idc]
        for _, name, u, *_ in db.execute(f'PRAGMA index_list([{t}])').fetchall())
    return f' AND [{idc}] BETWEEN {lo} AND {hi}' if unique else ''


def pchip(x, y, xs):
    """Monotone cubic interpolation (Fritsch-Carlson): no overshoot between the points."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros_like(y)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    out = []
    for v in xs:
        i = min(max(np.searchsorted(x, v) - 1, 0), len(x) - 2)
        t = (v - x[i]) / h[i]
        h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
        out.append(h00 * y[i] + h10 * h[i] * m[i] + h01 * y[i + 1] + h11 * h[i] * m[i + 1])
    return np.array(out)


def torque_curve(peak_nm, peak_rpm, power_w, power_rpm, redline, max_rpm, n):
    """n values (of peak_nm) from 0 to max_rpm: rising to 1 at peak_rpm, falling to the torque that makes
    power_w at power_rpm, and past it so that power peaks there."""
    tp = power_w / (power_rpm * RPM) / peak_nm
    if not (peak_rpm < power_rpm <= redline < max_rpm) or not 0 < tp < 1:
        raise SystemExit('power and torque don\'t make an engine: the torque peak has to come before the power '
                         'peak, both under the redline, and the power has to need less than the peak torque there')
    mid = (peak_rpm + power_rpm) / 2
    t_mid = max(tp, min(1.0, tp * power_rpm / mid * 0.999, (1 + tp) / 2 + 0.03))
    falling = tp * power_rpm / redline * 0.99
    pts = [(0, 0.55), (0.3 * peak_rpm, 0.66), (0.6 * peak_rpm, 0.84), (0.85 * peak_rpm, 0.97), (peak_rpm, 1.0),
           (mid, t_mid), (power_rpm, tp), (redline, min(falling, tp)), (max_rpm, min(falling, tp) * 0.85)]
    pts = sorted(dict(pts).items())
    rpm = np.linspace(0, max_rpm, n)
    vals = np.clip(pchip([p[0] for p in pts], [p[1] for p in pts], rpm), 0.05, 1.0)
    vals /= vals.max()
    power = vals * peak_nm * rpm * RPM
    upto = rpm <= redline
    i = int(np.argmax(np.where(upto, power, -1)))
    return vals, float(rpm[i]), float(power[i]), float(peak_nm * vals.max()), float(rpm[int(np.argmax(vals))])


def engine_sql(db, old_id, specs, log, curve=None, forced=None, top_redline=None, grid=None, zero=None):
    """The car's own engine: SQL lines, and the Data_Car values it sets. `curve` (fh6specs.py): a stock torque
    curve to use, (values from 0 rpm, the rpm of the last, peak torque in N m, redline), instead of one made for
    the specs' power and torque. `forced` (fh6specs.py): the engine is turbocharged or supercharged as
    {'aspiration': AspirationID_Stock, 'boost': StockBoost-bar, 'graph': (EngineGraphingMaxPower, ..Torque)}; its
    forced induction rows are the caller's, the curve is before boost, and it gets no intake manifold rows.
    `top_redline`: the highest redline its camshaft upgrades will have (FH6's own, fh6specs.upgrades_sql()), which
    its torque curves must run 500 rpm past, instead of the base engine's upgrades' moved with the redline. `grid`:
    a dict given back the curves' rpm steps and stock peak, {'max_rpm', 'n', 'peak_nm'}. `zero`: the stock curve's
    zero-throttle torque (ZeroThrottleTorqueScale: what slows the engine off the throttle; fh6specs gives FH6's own),
    instead of the base engine's grown with displacement."""
    base = db.execute('SELECT EngineID FROM List_UpgradeEngine WHERE Ordinal = ? AND IsStock = 1', (old_id,)).fetchone()[0]
    cam = db.execute('SELECT Id, RedlineRPM, TorqueCurveMaxRPM, NumRPMEntriesArray, TorqueCurveFullThrottleID '
                     'FROM List_UpgradeEngineCamshaft WHERE EngineID = ? AND IsStock = 1', (base,)).fetchone()
    _, base_redline, max_rpm, n, base_curve = cam
    tc = cols(db, 'List_TorqueCurve')
    base_scale, base_zero = db.execute('SELECT TorqueScale, ZeroThrottleTorqueScale FROM List_TorqueCurve WHERE TorqueCurveID = ?',
                                       (base_curve,)).fetchone()
    # the curve runs 500 rpm past the highest redline a camshaft upgrade gives, in the base engine's steps (a given
    # curve's own steps, carried on past its end as at constant power if it's short)
    top = db.execute('SELECT max(RedlineRPM) FROM List_UpgradeEngineCamshaft WHERE EngineID = ?', (base,)).fetchone()[0]
    if curve:
        given, given_max, peak_nm, redline = curve
        given = np.asarray(given, float) / max(given)
        max_rpm, n = given_max, len(given)
    else:
        hp, power_rpm = at(specs['power'], 'hp')
        lbft, torque_rpm = at(specs['torque'], 'lb-ft')
        redline = float(specs.get('redline', power_rpm + 100))
        peak_nm = lbft * LBFT
    step = max_rpm / (n - 1)
    highest = top_redline if top_redline else top - base_redline + redline
    max_rpm = max(max_rpm, math.ceil((highest + 500) / step) * step)
    n = int(round(max_rpm / step)) + 1
    if grid is not None:
        grid.update({'max_rpm': max_rpm, 'n': n, 'peak_nm': peak_nm})
    if n > 246:
        raise SystemExit('the redline is too high for a torque curve of the base engine\'s steps')
    if curve:
        rpm = np.linspace(0, max_rpm, n)
        vals = np.concatenate([given, given[-1] * given_max / rpm[len(given):]])
        power = vals * peak_nm * rpm * RPM
        i = int(np.argmax(np.where(rpm <= redline, power, -1)))
        got_rpm, got_w, got_nm, got_trpm = float(rpm[i]), float(power[i]), peak_nm, float(rpm[int(np.argmax(vals))])
        what = f'a given stock torque curve ({got_w / HP:.0f} hp, {got_nm / LBFT:.0f} lb-ft)'
    else:
        vals, got_rpm, got_w, got_nm, got_trpm = torque_curve(peak_nm, torque_rpm, hp * HP, power_rpm, redline, max_rpm, n)
        what = f'a stock torque curve for {hp:.0f} hp at {power_rpm:.0f} rpm and {lbft:.0f} lb-ft at {torque_rpm:.0f} rpm'
    log(f'  engine: {got_w / HP:.0f} hp at {got_rpm:.0f} rpm, {got_nm / LBFT:.0f} lb-ft at {got_trpm:.0f} rpm'
        f'{" before boost" if forced else ""}, redline {redline:.0f} (a copy of engine {base})')
    new = '{car}'
    lo, hi = base * 1000, base * 1000 + 999
    remap = lambda c: f'CASE WHEN {q(c)} BETWEEN {lo} AND {hi} THEN {q(c)} - {lo} + {new} * 1000 ELSE {q(c)} END'
    sql = [f'-- its own engine, Id {{car}}: engine {base} with {what}']
    # torque curves: the stock one new, the camshaft upgrades' in proportion to the base engine's
    # engine braking: the one given, else the base engine's, grown with displacement
    if not zero:
        zero = base_zero
        if specs.get('displacement'):
            zero *= float(specs['displacement']) / db.execute('SELECT Displacement FROM Data_Car WHERE Id = ?', (old_id,)).fetchone()[0]
    curves = [r[0] for r in db.execute('SELECT DISTINCT TorqueCurveFullThrottleID FROM List_UpgradeEngineCamshaft WHERE EngineID = ?', (base,))]
    for cid in curves:
        scale = db.execute('SELECT TorqueScale FROM List_TorqueCurve WHERE TorqueCurveID = ?', (cid,)).fetchone()[0]
        fixed = {'TorqueCurveID': f'{cid - lo} + {new} * 1000', 'TorqueScale': repr(peak_nm * scale / base_scale),
                 'NumTorqueValues': str(n), 'ZeroThrottleTorqueScale': repr(zero)}
        fixed.update({f'v{i}': repr(float(vals[i])) for i in range(n)})
        sql.append(f'INSERT INTO List_TorqueCurve ({",".join(map(q, tc))}) SELECT {",".join(fixed.get(c, q(c)) for c in tc)} '
                   f'FROM List_TorqueCurve WHERE TorqueCurveID = {cid};')
    tables = [t for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
              if 'EngineID' in cols(db, t) and t not in ('Data_Engine', 'List_UpgradeEngine') and t not in FORCED
              and not (forced and t == 'List_UpgradeEngineManifold')]
    for t in tables:
        cs = cols(db, t)
        if not db.execute(f'SELECT 1 FROM [{t}] WHERE EngineID = ? LIMIT 1', (base,)).fetchone():
            continue
        exprs = []
        for c in cs:
            if c == 'EngineID':
                exprs.append(new)
            elif c == 'RedlineRPM':
                exprs.append(f'{q(c)} - {base_redline} + {redline}')
            elif c == 'TorqueCurveMaxRPM':
                exprs.append(str(max_rpm))
            elif c == 'NumRPMEntriesArray':
                exprs.append(str(n))
            elif c == 'Disp' and specs.get('displacement'):
                stock_disp = db.execute(f'SELECT Disp FROM [{t}] WHERE EngineID = ? AND IsStock = 1', (base,)).fetchone()[0]
                exprs.append(f'CAST(round({q(c)} * {float(specs["displacement"]) / stock_disp}) AS INTEGER)')
            elif c.lower().endswith('id'):
                exprs.append(remap(c))
            else:
                exprs.append(q(c))
        sql.append(f'INSERT INTO [{t}] ({",".join(map(q, cs))}) SELECT {",".join(exprs)} FROM [{t}] '
                   f'WHERE EngineID = {base}{own_rows(db, t, cs, lo, hi)};')
    # FH2's every naturally aspirated engine (211 of 211) has a stock intake manifold row, and none with forced
    # induction (0 of 142) has one: a copy of one of those, naturally aspirated as it is here (the Escort RS
    # Cosworth's, without one) left the car loading for ever. It gets the manifold rows of the stock NA engine nearest
    # it in displacement (the stock one is the same in all: level 1, TorqueScale 1, no price or mass)
    # (a forced induction engine, as FH2's are, has none)
    if not forced and not db.execute('SELECT 1 FROM List_UpgradeEngineManifold WHERE EngineID = ? LIMIT 1', (base,)).fetchone():
        disp = float(specs.get('displacement') or
                     db.execute('SELECT Displacement FROM Data_Car WHERE Id = ?', (old_id,)).fetchone()[0])
        donor = manifold_donor(db, disp)
        if donor:
            mc = cols(db, 'List_UpgradeEngineManifold')
            exprs = [f'[Id] - {donor * 1000} + {new} * 1000' if c == 'Id' else new if c == 'EngineID' else q(c) for c in mc]
            sql.append(f'INSERT INTO List_UpgradeEngineManifold ({",".join(map(q, mc))}) SELECT {",".join(exprs)} '
                       f'FROM List_UpgradeEngineManifold WHERE EngineID = {donor};')
            log(f'  engine: engine {base} has forced induction, so no manifold rows; engine {donor}\'s (the stock NA '
                f'engine nearest {disp:.0f} cc)')
    de = cols(db, 'Data_Engine')
    graph_t = db.execute('SELECT EngineGraphingMaxTorque FROM Data_Engine WHERE EngineID = ?', (base,)).fetchone()[0]
    fixed = {'EngineID': new, 'EngineGraphingMaxPower': repr(got_w / 1000), 'EngineGraphingMaxTorque': repr(got_nm * graph_t / base_scale)}
    # its forced induction parts aren't copied (FORCED: the boost is in its torque curve), so it's naturally
    # aspirated: FH2's every engine that says turbo (AspirationID_Stock 2) has a stock turbo, and a copy of a turbo
    # engine (the Escort RS Cosworth's) that still said so left the car loading for ever. A forced one's (FH6's)
    # rows come with it: its aspiration, boost and graph scale (the curve here is before boost) are its own
    if 'AspirationID_Stock' in de:
        fixed['AspirationID_Stock'] = str(int(forced['aspiration'])) if forced else '1'
    if 'StockBoost-bar' in de:
        fixed['StockBoost-bar'] = repr(float(forced['boost'] or 0)) if forced else '0'
    if forced and forced.get('graph') and all(forced['graph']):
        fixed['EngineGraphingMaxPower'], fixed['EngineGraphingMaxTorque'] = (repr(float(v)) for v in forced['graph'])
    # the engine's sound name: always a stock one the game has events for (FMOD finds event paths only under the stock
    # PG_ names, so any other name is silent). With a sound of its own (engine_sound + engine_sound_base), the stock
    # engine_sound_base; an engine sound mod (SynthWrapper 0.7) renames it to engine_sound when it can play that. With a
    # bank of its own (engine_bank: fm_engine_bank.py's carries its own event paths), engine_sound itself
    sound = specs.get('engine_sound_base') or specs.get('engine_sound')
    if sound:
        fixed['MediaName'] = "'" + sound.replace("'", "''") + "'"
    if specs.get('engine_name'):
        fixed['EngineName'] = "'" + specs['engine_name'].replace("'", "''") + "'"
    sql.append(f'INSERT INTO Data_Engine ({",".join(map(q, de))}) SELECT {",".join(fixed.get(c, q(c)) for c in de)} '
               f'FROM Data_Engine WHERE EngineID = {base};')
    sql.append(f'UPDATE List_UpgradeEngine SET EngineID = {new} WHERE Ordinal = {new} AND IsStock = 1;')
    sql.append(f'DELETE FROM List_UpgradeEngine WHERE Ordinal = {new} AND IsStock = 0;   -- no swap to another engine')
    car = {'SimPeakPower': got_w / 100, 'SimPeakTorque': got_nm / 100, 'SimPeakTorqueAngVel': got_trpm * RPM,
           'SimPeakAngVel': got_rpm * RPM, 'SimRedlineAngVel': redline * RPM,
           'AspirationTypeId': int(forced['aspiration']) if forced else 1}
    if specs.get('displacement'):
        car['Displacement'] = int(specs['displacement'])
    return sql, car


def manifold_donor(db, displacement):
    """The stock naturally aspirated engine with FH2's usual manifold rows (the stock one at level 1, upgrades at 2
    and 3: 170 of 211) whose car's displacement is nearest `displacement` (the lowest EngineID of those as near), or
    None."""
    r = db.execute('SELECT EngineID, (SELECT min(c.Displacement) FROM List_UpgradeEngine u JOIN Data_Car c ON c.Id = '
                   'u.Ordinal WHERE u.EngineID = m.EngineID AND u.IsStock = 1) AS d FROM List_UpgradeEngineManifold m '
                   'GROUP BY EngineID HAVING count(*) = 3 AND sum(IsStock) = 1 AND min(Level) = 1 AND d IS NOT NULL '
                   'ORDER BY abs(d - ?), EngineID LIMIT 1', (displacement,)).fetchone()
    return r[0] if r else None


def needs_own_body(specs):
    """Whether the car gets a body of its own (Id {car} * 1000), for what is its body's: its tyres' widths, its
    track, FH6's body. Its carbin's body Ids are then the car's too (make_car_pack.py:
    carbin.own_part_ids(own_body=True))."""
    return bool(specs.get('tires') or specs.get('track') or specs.get('fh6'))


def own_body_sql(db, old_id, log):
    """A body of its own, Id {car} * 1000: a copy of its base car's (Data_CarBody and every table keyed by CarBodyID,
    their rows' Ids renumbered as the car's are), with the car's List_UpgradeCarBody rows on it. SQL lines, and the
    base car's body Id."""
    base = db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 1', (old_id,)).fetchone()[0]
    new, lo, hi = '{car} * 1000', base, base + 999
    sql = [f'-- its own body, Id {{car}} * 1000: a copy of body {base}']
    dc = cols(db, 'Data_CarBody')
    sql.append(f'INSERT INTO Data_CarBody ({",".join(map(q, dc))}) SELECT {",".join(new if c == "Id" else q(c) for c in dc)} '
               f'FROM Data_CarBody WHERE Id = {base};')
    copied = []
    for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall():
        cs = cols(db, t)
        key = next((c for c in cs if c.lower() == 'carbodyid'), None)
        if not key or t == 'List_UpgradeCarBody' or not db.execute(f'SELECT 1 FROM [{t}] WHERE [{key}] = ? LIMIT 1', (base,)).fetchone():
            continue
        exprs = [new if c == key else
                 f'CASE WHEN {q(c)} BETWEEN {lo} AND {hi} THEN {q(c)} - {lo} + {new} ELSE {q(c)} END' if c.lower().endswith('id')
                 else q(c) for c in cs]
        sql.append(f'INSERT INTO [{t}] ({",".join(map(q, cs))}) SELECT {",".join(exprs)} FROM [{t}] '
                   f'WHERE [{key}] = {base}{own_rows(db, t, cs, lo, hi)};')
        copied.append(t.replace('List_UpgradeCarBody', ''))
    sql.append(f'UPDATE List_UpgradeCarBody SET CarBodyID = {new} WHERE Ordinal = {{car}};')
    log(f'  body: its own, a copy of body {base} (Data_CarBody, {", ".join(copied)})')
    return sql, base


TIRE = re.compile(r'(\d+)\s*/\s*(\d+)\s*Z?R\s*(\d+)', re.I)


def tires_sql(db, old_id, text, body, log):
    """`tires = 325/30 ZR20, 345/30 ZR20` (front, rear): the stock sizes, the upgrades moved with them. Rim diameters
    are the car's (List_UpgradeRimSize*), tyre widths its body's (List_UpgradeCarBodyTireWidth*: its own body, Id
    {car} * 1000), and Data_Car has them all (the Autoshow's). SQL lines, and the Data_Car values."""
    sizes = [TIRE.search(p) for p in text.split(',')]
    if len(sizes) != 2 or not all(sizes):
        raise SystemExit(f'tires = "{text}": give the front and rear sizes, e.g. 325/30 ZR20, 345/30 ZR20')
    (fw, fa, fd), (rw, ra, rd) = (tuple(int(x) for x in m.groups()) for m in sizes)
    sql = [f'-- its tyres: {fw}/{fa} R{fd} front, {rw}/{ra} R{rd} rear']
    for end, width, dia in (('Front', fw, fd), ('Rear', rw, rd)):
        d0 = db.execute(f'SELECT {end}WheelDiameter FROM List_UpgradeRimSize{end} WHERE Ordinal = ? AND IsStock = 1', (old_id,)).fetchone()[0]
        w0 = db.execute(f'SELECT {end}TireWidth FROM List_UpgradeCarBodyTireWidth{end} WHERE CarBodyId = ? AND IsStock = 1', (body,)).fetchone()[0]
        sql.append(f'UPDATE List_UpgradeRimSize{end} SET {end}WheelDiameter = {end}WheelDiameter + {dia - d0} WHERE Ordinal = {{car}};')
        sql.append(f'UPDATE List_UpgradeCarBodyTireWidth{end} SET {end}TireWidth = {end}TireWidth + {width - w0} '
                   f'WHERE CarBodyId = {{car}} * 1000;')
        log(f'  tyres, {end.lower()}: {width} mm on {dia} in (the base car\'s {w0} mm on {d0} in; upgrades moved with them)')
    return sql, {'FrontTireWidthMM': fw, 'FrontTireAspect': fa, 'FrontWheelDiameterIN': fd,
                 'RearTireWidthMM': rw, 'RearTireAspect': ra, 'RearWheelDiameterIN': rd}


def track_sql(db, text, body, car, log):
    """`track = 1725, 1734` (mm, front and rear, wheel centre to centre): the tyres' outer faces (Data_CarBody's
    ModelFront/RearTrackOuter, m) at the track plus the tyre's width, on its own body (Id {car} * 1000). Tyre
    widths are `car`'s (tires_sql's) or else the body's stock ones. SQL lines."""
    try:
        front, rear = (float(x) for x in text.split(','))
    except ValueError:
        raise SystemExit(f'track = "{text}": give the front and rear track in mm, e.g. 1725, 1734')
    sql = []
    for end, track in (('Front', front), ('Rear', rear)):
        width = car.get(f'{end}TireWidthMM') or db.execute(
            f'SELECT {end}TireWidth FROM List_UpgradeCarBodyTireWidth{end} WHERE CarBodyId = ? AND IsStock = 1', (body,)).fetchone()[0]
        outer = round((track + width) / 1000, 4)
        old = db.execute(f'SELECT Model{end}TrackOuter FROM Data_CarBody WHERE Id = ?', (body,)).fetchone()[0]
        sql.append(f'UPDATE Data_CarBody SET Model{end}TrackOuter = {outer!r} WHERE Id = {{car}} * 1000;')
        log(f'  track, {end.lower()}: {track:g} mm, the tyres\' outer faces {outer} m apart (the base car\'s {old})')
    return sql


def track_wider_sql(text, log):
    """`track_wider = 0.158, 0.17` (m, front and rear): the tyres' outer faces that much further apart than the body
    has them (Data_CarBody's ModelFront/RearTrackOuter on its own body, Id {car} * 1000), and the body that much wider.
    For a car whose bodywork isn't the width its data is for: an FH6 mod car, whose data is the replaced car's
    (fh6_car.track_wider()). After fh6 = has set the body's FH6 values; its body kit conversions, made from them
    before this, keep FH6's own. SQL lines."""
    try:
        front, rear = (float(x) for x in text.split(','))
    except ValueError:
        raise SystemExit(f'track_wider = "{text}": give the front and rear in metres, e.g. 0.158, 0.17')
    log(f'  track: {front * 100:+.1f} cm front, {rear * 100:+.1f} cm rear on the body\'s (the bodywork is that much wider)')
    return ['-- its track, with its bodywork',
            f'UPDATE Data_CarBody SET ModelFrontTrackOuter = ModelFrontTrackOuter + {front!r}, '
            f'ModelRearTrackOuter = ModelRearTrackOuter + {rear!r}, Width = Width + {max(front, rear)!r} '
            'WHERE Id = {car} * 1000;']


def body_sql(db, old_id, kg, log):
    """The car's weight, `kg`: SQL lines, and the Data_Car values it sets. The car keeps its base's body, and its
    own List_UpgradeCarBody rows carry the difference as MassDiff. (A body of its own would lose the bumpers and
    roll cage: the carbin names their models by part Id and body Id, and those are the base's.)"""
    base = db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal = ? AND IsStock = 1', (old_id,)).fetchone()[0]
    stock = db.execute('SELECT Mass FROM List_UpgradeCarBodyWeight WHERE CarBodyId = ? AND IsStock = 1', (base,)).fetchone()[0]
    diff = kg - stock
    log(f'  body: {kg:.0f} kg (body {base} is {stock:.0f} kg, so {diff:+.0f} kg on the car\'s body rows)')
    return ([f'-- its weight: body {base} ({stock:.0f} kg) {diff:+.0f} kg',
             f'UPDATE List_UpgradeCarBody SET MassDiff = MassDiff + {diff!r} WHERE Ordinal = {{car}};'],
            {'CurbWeight': kg / 100})


def performance(db, specs, log):
    """The Data_Car figures from its performance specs: the Sim* ones, then the ratings, PerformanceIndex and
    ClassID as the game's own cars have them for such figures."""
    like = specs['handles_like']
    row = db.execute(f'SELECT {",".join(SIM)} FROM Data_Car WHERE MediaName = ?', (like,)).fetchone()
    if not row:
        raise SystemExit(f'handles_like: the game has no car {like}')
    sim = dict(zip(SIM, row))
    car = {}
    if specs.get('top_speed'):
        sim['SimTopSpeed'] = float(specs['top_speed']) * MPH
        car['TopSpeed-mph'] = float(specs['top_speed'])
    if specs.get('zero_to_60'):
        sim['SimTimeTo60MPH'] = float(specs['zero_to_60'])
        car['Time:0-60-sec'] = float(specs['zero_to_60'])
    if specs.get('zero_to_100'):
        sim['SimTimeTo100MPH'] = float(specs['zero_to_100'])
        car['Time:0-100-sec'] = float(specs['zero_to_100'])
    if specs.get('quarter_mile'):
        t, mph = at(specs['quarter_mile'], 's')
        sim['SimTimeQuarterMile'], sim['SimSpeedQuarterMile'] = t, mph * MPH
        car['QuarterMileTime-sec'], car['QuarterMileSpeed-mph'] = t, mph
    car.update(rate(db, sim, log, f'handling and braking as {like}'))
    return car


def rate(db, sim, log, how, ratings=None):
    """The Sim* figures, with the ratings, PerformanceIndex and ClassID that the game's own cars have for them (or
    the given `ratings`, {RATED column: value}, and the ClassID for its PerformanceIndex)."""
    car = {}
    if ratings:
        car.update({c: float(np.clip(ratings[c], 0.0, 10.0 if c != 'PerformanceIndex' else 1.0)) for c in RATED})
    else:
        rows = db.execute(f'SELECT {",".join(SIM + RATED)} FROM Data_Car WHERE SimTopSpeed > 0').fetchall()
        X = np.array([[1.0] + list(r[:len(SIM)]) for r in rows])
        x = np.array([1.0] + [sim[c] for c in SIM])
        for k, c in enumerate(RATED):
            coef, *_ = np.linalg.lstsq(X, np.array([r[len(SIM) + k] for r in rows]), rcond=None)
            car[c] = float(np.clip(x @ coef, 0.0, 10.0 if c != 'PerformanceIndex' else 1.0))
    bands = db.execute('SELECT ClassID, min(PerformanceIndex) FROM Data_Car GROUP BY ClassID ORDER BY ClassID').fetchall()
    car['ClassID'] = max(cid for cid, lo in bands if car['PerformanceIndex'] >= lo or cid == bands[0][0])
    car.update(sim)
    names = ['D', 'C', 'B', 'A', 'S1', 'S2', 'X']
    log(f'  performance ({how}): speed {car["SpeedRating"]:.1f}, handling {car["HandlingRating"]:.1f}, '
        f'acceleration {car["AccelerationRating"]:.1f}, launch {car["LaunchRating"]:.1f}, braking {car["BrakingRating"]:.1f}; '
        f'PerformanceIndex {car["PerformanceIndex"]:.3f}, class {names[car["ClassID"]] if car["ClassID"] < len(names) else car["ClassID"]}')
    return car


def specs_sql(db, old_id, specs, log, fh6=None, data_id=None):
    """All of it for one car: SQL lines to run after its rows are copied. `fh6`: FH6's database, for fh6 =.
    `data_id`: the data template (make_car_pack.py's data =), whose engine and drivetrain the car's own are copies
    of; its body is still the base car's (`old_id`)."""
    data_id = data_id or old_id
    sql, car = [], {}
    body = None
    if needs_own_body(specs):
        s, body = own_body_sql(db, old_id, log)
        sql += s
    if specs.get('fh6'):
        import fh6specs
        given = [k for k in FROM_FH6 if specs.get(k)]
        if given:
            raise SystemExit(f'fh6 = gives the car its {", ".join(given)}: leave them out')
        if fh6 is None:
            raise SystemExit('fh6 = needs FH6\'s database: give make_car_pack.py --fh6 <FH6 Content folder>')
        s, c = fh6specs.fh6_sql(db, fh6, old_id, specs, log, data_id)
        sql += s
        car.update(c)
    if specs.get('power') or specs.get('torque'):
        if not (specs.get('power') and specs.get('torque')):
            raise SystemExit('give both power and torque')
        s, c = engine_sql(db, data_id, specs, log)
        sql += s
        car.update(c)
    if specs.get('weight'):
        s, c = body_sql(db, old_id, float(specs['weight']), log)
        sql += s
        car.update(c)
    if specs.get('tires'):
        s, c = tires_sql(db, data_id, specs['tires'], body, log)
        sql += s
        car.update(c)
    if specs.get('track'):
        sql += track_sql(db, specs['track'], body, car, log)
    if specs.get('handles_like'):
        car.update(performance(db, specs, log))
    if specs.get('track_wider'):
        sql += track_wider_sql(specs['track_wider'], log)
    if car:
        value = lambda v: str(int(v)) if isinstance(v, (int, np.integer)) else repr(float(v))
        sql.append('UPDATE Data_Car SET ' + ', '.join(f'{q(k)} = {value(v)}' for k, v in car.items()) + ' WHERE Id = {car};')
    return sql
