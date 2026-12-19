"""The cameras of a pack car's garage shots: the two pictures the game renders of a car for MY CARS.

The game takes the cameras from media\\ThumbnailCamSettings.xml: a line for a car's Id and each picture (big,
816 x 459, and small, 192 x 108), else the line for every other car (ordinal -1), which is placed for a car about
4.5 m long. The game has lines of its own for 394 cars; a pack's car has none, so a truck showed its cab and one
wheel. The platform adds a pack's lines to the game's list (pack.ini's garage_camera_big and garage_camera_small,
the eight numbers of a line: posx posy posz facex facey facez fov roll), and this works them out.

The scene, measured on 31 of the game's own shots (docs/fh6-to-fh2.md, the garage shots): the car's front is to +x,
up is +y, the picture's right is up x view, fov is the picture's vertical angle. The car stands with its centre of
mass over the origin, lifted by its ride height: in the model's own space that is a shift of
    (0, ride height at the centre of mass, BottomCenterWheelbasePosZ - (WeightDistribution - 0.5) x ModelWheelbase)
which is within a centimetre or two of where the game's pictures have 20 cars.

The rule, which gives the game's own cameras' framing on its bus, its trucks and some 90 more of its cars: the
usual camera's direction, angle and roll are kept; it slides sideways until the car is in the middle; and where
the car would still pass WIDE of the half width or TALL of the half height, it moves back along its view, and up or
down so the wheels' foot stays where the picture has it at the usual distance.

    python tools/garage_cam.py <FH2 Mount> <a built pack's folder> [--write]
prints the pack's cars' cameras; with --write it also puts them in the pack's pack.ini (a pack built before the
converter did, without converting the car again).
"""
import glob
import os
import re
import sys
import zipfile

import numpy as np

# the game's usual cameras (ThumbnailCamSettings.xml's ordinal -1), for an install whose file can't be read
USUAL = {'big': (5.691259, 0.714395, -6.314502, -0.649602, 0.028570, 0.759737, 18.681919, 0.0),
         'small': (10.195738, 0.446348, 3.172843, -0.945910, 0.041978, -0.321702, 11.680755, -0.217202)}
KEYS = ('posx', 'posy', 'posz', 'facex', 'facey', 'facez', 'fov', 'roll')
ASPECT = 16 / 9
WIDE = {'big': 0.90, 'small': 0.84}                      # the most of the half width a car may take
TALL = {'big': 0.88, 'small': 0.88}                      # the highest its roof may come
FOOT = {'big': (-0.75, -0.55), 'small': (-0.85, -0.62)}  # where the game's own cameras have the wheels' foot
# the model's space (y up, z to the car's front) into the scene's (y up, the front to +x)
TURN = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])


def usual_cameras(mount):
    """{'big': (eight numbers), 'small': ...}: the game's cameras for a car with none of its own."""
    out = dict(USUAL)
    try:
        text = open(os.path.join(mount, 'media', 'ThumbnailCamSettings.xml'), encoding='utf-8', errors='replace').read()
    except OSError:
        return out
    for m in re.finditer(r'<Thumb ([^>]*?)/>', text):
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        if a.get('ordinal') == '-1' and a.get('size') in out:
            try:
                out[a['size']] = tuple(float(a[k]) for k in KEYS)
            except (KeyError, ValueError):
                pass
    return out


def axes(cam):
    f = np.array(cam[3:6], float)
    f /= np.linalg.norm(f)
    r = -np.cross(f, [0.0, 1.0, 0.0])
    r /= np.linalg.norm(r)
    u = -np.cross(r, f)
    roll = np.radians(cam[7])
    return f, r * np.cos(roll) + u * np.sin(roll), u * np.cos(roll) - r * np.sin(roll)


def frame(cam, scene):
    """The car's outline in the picture: left, right, top, bottom, each -1..+1 across it."""
    f, r, u = axes(cam)
    d = scene - np.array(cam[:3])
    depth = d @ f
    half = np.tan(np.radians(cam[6]) / 2)
    x, y = (d @ r) / depth / (half * ASPECT), (d @ u) / depth / half
    return np.array([x.min(), x.max(), y.max(), y.min()])


def camera(usual, scene, which):
    """(the camera for one picture, how far it moved back in metres). scene: the car's points as it stands."""
    f, r, u = axes(usual)
    at = np.array(usual[:3])
    half = np.tan(np.radians(usual[6]) / 2)
    far = float(np.mean((scene - at) @ f))

    def moved(a, b, c):
        return tuple(at + a * r + b * u - c * f) + tuple(usual[3:])

    def settle(c, foot):
        """Sideways (and with a foot to keep, up or down) until the car is in the middle at this distance."""
        a = b = 0.0
        for _ in range(40):
            e = frame(moved(a, b, c), scene)
            da = (e[0] + e[1]) / 2 * (far + c) * half * ASPECT
            db = (e[3] - foot) * (far + c) * half if foot is not None else 0.0
            a, b = a + da, b + db
            if abs(da) < 1e-5 and abs(db) < 1e-5:
                break
        return a, b

    def fits(e):
        return max(-e[0], e[1]) <= WIDE[which] and e[2] <= TALL[which]

    a, _ = settle(0.0, None)
    e = frame(moved(a, 0.0, 0.0), scene)
    if fits(e):
        return moved(a, 0.0, 0.0), 0.0
    foot = float(np.clip(e[3], *FOOT[which]))
    lo, hi = 0.0, 1.0
    while hi < 400 and not fits(frame(moved(*settle(hi, foot), hi), scene)):
        lo, hi = hi, hi * 2
    for _ in range(30):
        mid = (lo + hi) / 2
        if fits(frame(moved(*settle(mid, foot), mid), scene)):
            hi = mid
        else:
            lo = mid
    return moved(*settle(hi, foot), hi), hi


def stand(weight, wheelbase, mid_z, ride_front, ride_rear):
    """What stands a model in the scene: the shift that puts its centre of mass over the origin, at its ride height."""
    return np.array([0.0, weight * ride_front + (1 - weight) * ride_rear, mid_z - (weight - 0.5) * wheelbase])


def cameras(usual, points, shift):
    """{'big': (camera, metres back), 'small': ...} for a car: points in the model's own space, shift from stand()."""
    scene = (np.asarray(points, float) + shift) @ TURN.T
    return {w: camera(usual[w], scene, w) for w in ('big', 'small')}, scene


def car_points(zip_path, limit=60000):
    """The points of a built car zip's bodywork and wheels (every part its carbin places on the car, upgrades too; no
    cockpit, no stand-in models), in the model's space."""
    import carbin
    import fh6_ao
    z = zipfile.ZipFile(zip_path)
    names = {n.replace('\\', '/').lower(): n for n in z.namelist()}
    cb = z.read(next(n for n in z.namelist() if n.lower().endswith('.carbin')))
    pts = []
    for model, places in carbin.model_places(cb).items():
        stem = model.split('/')[-1][:-len('.modelbin')]
        if model not in names or '__slod' in model or '/interior/' in model or not fh6_ao.on_the_car(stem):
            continue
        for place in places or [None]:
            for g in fh6_ao.mesh_geometry(z.read(names[model]), place=np.array(place) if place is not None else None):
                pts.append(g['pos'])
    if not pts:
        return np.zeros((0, 3))
    pts = np.concatenate(pts)
    return pts[np.random.default_rng(1).choice(len(pts), min(len(pts), limit), replace=False)]


FIGURES = ('WeightDistribution', 'ModelWheelbase', 'BottomCenterWheelbasePosZ', 'ModelFrontStockRideHeight',
           'ModelRearStockRideHeight')


def sql_figures(sql):
    """The five figures stand() needs as a pack's SQL sets them (the first of each: the stock body's), or None."""
    got = []
    for name in FIGURES:
        m = re.search(r'\[' + name + r'\] = (-?[0-9.]+(?:[eE]-?[0-9]+)?)', sql)
        if not m:
            return None
        got.append(float(m.group(1)))
    return got


def line(cam):
    return ' '.join(f'{v:.6f}' for v in cam)


def pack_cameras(mount, pack):
    """[(car, {'big': (camera, back), 'small': ...}, (length, height, width), outline under the usual cameras)] for a
    built pack's cars, and [notes] for the cars left with the game's usual camera."""
    import configparser
    ini = configparser.ConfigParser(interpolation=None, strict=False)
    ini.read(os.path.join(pack, 'pack.ini'), encoding='utf-8-sig')
    usual = usual_cameras(mount)
    out, notes = [], []
    for section in ini.sections():
        if not section.lower().startswith('car '):
            continue
        car = section[4:].strip()
        zips = [z for z in glob.glob(os.path.join(pack, 'media', 'cars', '*.zip'))
                if os.path.basename(z).lower() == car.lower() + '.zip']
        sqls = [s for s in glob.glob(os.path.join(pack, '*.sql')) if os.path.basename(s).lower() == car.lower() + '.sql']
        figures = sql_figures(open(sqls[0], encoding='utf-8', errors='replace').read()) if sqls else None
        if not zips or not figures:
            notes.append(f'{car}: ' + ('no car zip in the pack' if not zips else 'its SQL sets no weight distribution, '
                                                                                 'wheelbase and ride height to place it by'))
            continue
        points = car_points(zips[0])
        if len(points) < 100:
            notes.append(f'{car}: its models could not be read')
            continue
        shift = stand(*figures)
        cams, scene = cameras(usual, points, shift)
        size = scene.max(0) - scene.min(0)
        out.append((car, cams, (float(size[0]), float(scene[:, 1].max()), float(size[2])),
                    {w: frame(usual[w], scene) for w in ('big', 'small')}))
    return out, notes


def write_ini(path, car, cams):
    """Puts the two lines in pack.ini's [car <car>] section (in place of any it had), keeping the rest as it is."""
    raw = open(path, 'rb').read()
    eol = '\r\n' if b'\r\n' in raw else '\n'
    lines = raw.decode('utf-8-sig').replace('\r\n', '\n').split('\n')
    start = next((i for i, l in enumerate(lines) if re.fullmatch(r'\[car\s+' + re.escape(car) + r'\]', l.strip(), re.I)), None)
    if start is None:
        return False
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith('[')), len(lines))
    body = [l for l in lines[start + 1:end] if not re.match(r'\s*garage_camera_(big|small)\s*=', l, re.I)
            and not l.startswith('; garage shots:')]
    while body and not body[-1].strip():
        body.pop()
    body += ['; garage shots: the cameras of its two pictures in MY CARS, for a platform that reads them (posx posy posz '
             'facex facey facez fov roll)',
             'garage_camera_big = ' + line(cams['big'][0]), 'garage_camera_small = ' + line(cams['small'][0])]
    tail = lines[end:]
    new = lines[:start + 1] + body + ([''] if tail else []) + tail
    if lines[-1] == '' and new[-1] != '':   # the file's last line ended: it still does
        new.append('')
    bom = b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
    open(path, 'wb').write(bom + eol.join(new).encode('utf-8'))
    return True


def said(car, cams, size, before):
    """One line for the build's report."""
    back = {w: cams[w][1] for w in cams}
    if not back['big'] and not back['small']:
        how = 'centred in both pictures at the game\'s usual distance'
    else:
        how = ', '.join(f'the {w} picture\'s moved back {back[w]:.1f} m' if back[w] else f'the {w} picture\'s centred'
                        for w in ('big', 'small'))
        cut = [w for w in ('big', 'small') if max(-before[w][0], before[w][1], before[w][2]) > 1.0]
        if cut:
            how += f' (the usual camera cut it off in the {" and the ".join(cut)} picture)'
    return f'{car}: {size[0]:.2f} m long, {size[1]:.2f} m high, {size[2]:.2f} m wide: {how}'


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    found, left = pack_cameras(sys.argv[1], sys.argv[2])
    for car, cams, size, before in found:
        print(said(car, cams, size, before))
        for w in ('big', 'small'):
            print(f'  garage_camera_{w} = {line(cams[w][0])}')
        if '--write' in sys.argv[3:]:
            done = write_ini(os.path.join(sys.argv[2], 'pack.ini'), car, cams)
            print('  written in pack.ini' if done else '  pack.ini has no section for it: not written')
    for n in left:
        print('left with the usual camera:', n)
