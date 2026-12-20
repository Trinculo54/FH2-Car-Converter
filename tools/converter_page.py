"""The car converter's page: a local web page over tools/fh6_car.py (pick a game's car, its base, convert, install).

    python tools/converter_page.py [--port 8766] [--no-browser]      (or double-click "Convert FH6 Cars.cmd")

It listens on 127.0.0.1 only and works in the folders its settings name (converter.ini). Close the window to stop it.

The page has a tab for each game cars come from: Forza Horizon 6, Forza Horizon 5 (fh6_car.py's --game fh5) and Forza
Motorsport (--game fm). Another game's cars are served by a process of their own (worker(): this file run with
--game), which the page's own process passes that tab's requests to: fh6_car.py reads another game's database through
the environment (FH6_DB) and remembers a game's material map and libraries, so one process serves one game. A worker
starts when its tab is first opened and stops with the page.
"""
import contextlib
import json
import os
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh6_car  # noqa: E402
import fh6_plate  # noqa: E402

JOB = {'running': False, 'lines': [], 'build': None, 'what': None, 'pack': None, 'ok': None}
CACHE = {}
LOCK = threading.Lock()
# the games cars come from: (--game's value, the tab, its short name, its full name)
GAMES = [('', 'Horizon 6', 'FH6', 'Forza Horizon 6'), ('fh5', 'Horizon 5', 'FH5', 'Forza Horizon 5'),
         ('fm', 'Motorsport', 'Motorsport', 'Forza Motorsport')]
GAME = ['']    # this process's game: '' (FH6: the page's own process), or a worker's (--game)
WORKERS = {}   # the page's own process: {game: (its process, its port)}
WORK_LOCK = threading.Lock()
FM_LOCK = threading.Lock()   # a Motorsport car's zip is written again once (fh6_car.use_fm()): one request at a time
STARTS = ('/api/make', '/api/import', '/api/install', '/api/retext')   # what starts a job: one at a time, over all games


def log(line):
    with LOCK:
        JOB['lines'].append(str(line))


def start(what, fn):
    with LOCK:
        if JOB['running']:
            return False
        JOB.update(running=True, lines=[], what=what, ok=None)

    def go():
        ok = False
        try:
            fn()
            ok = True
        except SystemExit as e:
            log(f'Stopped: {e}')
        except Exception:
            log(traceback.format_exc())
        finally:
            with LOCK:
                JOB.update(running=False, ok=ok)  # ok: whether it got to the end (the page says which)
    threading.Thread(target=go, daemon=True).start()
    return True


def builds(cfg, media):
    out = []
    root = os.path.join(cfg['work'], media)
    for b in sorted(os.listdir(root), reverse=True) if os.path.isdir(root) else []:
        d = os.path.join(root, b)
        if b.startswith('build-') and os.path.isfile(os.path.join(d, 'report.txt')):
            res = os.path.join(d, 'result.json')
            r = json.load(open(res, encoding='utf-8')) if os.path.isfile(res) else {}
            out.append({'folder': d, 'name': b[6:], 'failed': r.get('failed'), 'sound': r.get('sound'),
                        'plate': fh6_plate.build_text(d),  # what its plate reads, when that can be changed here
                        'pack': os.path.join(d, 'pack') if os.path.isfile(os.path.join(d, 'pack', 'pack.ini')) else None})
    return out


def game_cfg():
    """The settings as this process's game takes them: converter.ini's, and for a worker (--game) fh6_car.use_game()'s
    of them (it exits with what is missing when that game's folder isn't set)."""
    cfg = fh6_car.load_config()
    return fh6_car.use_game(cfg, GAME[0]) if GAME[0] else cfg


def with_mod(cfg, q):
    """The settings for a request: with the mod car it names in them (source: the mod's zip or folder, as
    fh6_car.py's --source takes it), and the name and year the mod is given (its media name comes from them). For a
    Forza Motorsport car, with that car's own zip made readable (fh6_car.use_fm(), as --game fm does it)."""
    src = str(q.get('source') or '').strip().strip('"')
    if not src:
        if GAME[0] == 'fm' and q.get('car'):
            with FM_LOCK:
                cfg, _ = fh6_car.use_fm(cfg, str(q['car']))
        return cfg
    cfg, _ = fh6_car.use_source(cfg, src, str(q['car']) if q.get('car') else None)
    cfg.update(source_name=str(q.get('name') or '').strip() or None, source_year=str(q.get('year') or '').strip() or None)
    return cfg


def game_cars(cfg):
    """{cars, note} for the car list: fh6_car.fh6_cars() of this process's game. Another game's cars each say whether
    FH6 has the car too (in_fh6: its zip is in FH6's media\\cars), and the note says so when that game's own database
    isn't there decrypted, which leaves only the cars FH6 has too."""
    cars, note = fh6_car.fh6_cars(cfg), ''
    if GAME[0]:
        six = os.path.join(fh6_car.data6(cfg), 'media', 'cars')
        have = {f[:-4].lower() for f in os.listdir(six) if f.lower().endswith('.zip')} if os.path.isdir(six) else set()
        for c in cars:
            c['in_fh6'] = c['media'].lower() in have
        if GAME[0] == 'fh5':
            import fh5_db
            if not fh5_db.own_db(cfg['fh6']):
                note = ("FH5's own database isn't there decrypted (media\\stripped\\gamedbRC.decrypted.sqlite in its "
                        "Content folder), so only the cars FH6 has too are listed.")
        elif not os.path.isfile(os.environ.get('FM_DB') or
                                os.path.join(cfg['fm'], 'media', 'base', 'db', 'gamedb.decrypted.sqlite')):
            note = ("Motorsport's own database isn't there decrypted (media\\base\\db\\gamedb.decrypted.sqlite in its "
                    "Content folder), so only the cars FH6 has too are listed.")
    return {'cars': cars, 'note': note}


def other_sound(cfg, a):
    """A line for the Engine sound box about another game's car that has no sound of FH6's (audio_plan() found none):
    what it gets instead, as make() gives it (fh6_car.fm_sound(), sound_alike())."""
    if not GAME[0] or a.get('xml'):
        return ''
    if GAME[0] == 'fm':
        missing = [what for what, key in (('vgmstream-cli.exe', 'vgmstream'), ('the sound key file', 'fmkey'))
                   if not os.path.isfile(cfg.get(key) or '')]
        return ("\nA Forza Motorsport car gets Motorsport's own engine recordings, in an FH2 engine sound's events" +
                (f": Settings hasn't got {' or '.join(missing)}, so it gets the FH2 engine sound most like it"
                 if missing else ' (an electric car, or one Motorsport lists no engine for, keeps the FH2 sound most '
                                 'like it)') + '. The build\'s log says which.')
    return '\nIt gets the FH2 engine sound most like its engine (or the one named under "Engine sound from").'


def worker(game):
    """The port of the process that serves `game`'s cars (this file run with --game), started when first asked for.
    It holds the worker's stdin open: the worker stops when that closes, so it never outlives the page."""
    with WORK_LOCK:
        w = WORKERS.get(game)
        if w and w[0].poll() is None:
            return w[1]
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--game', game, '--port', '0', '--no-browser'],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        line = p.stdout.readline()
        if not line.startswith('port '):
            p.kill()
            raise SystemExit(f'the page\'s process for {game} cars didn\'t start: {line.strip() or "it said nothing"}')
        threading.Thread(target=lambda: [None for _ in p.stdout], daemon=True).start()  # what it prints goes nowhere
        WORKERS[game] = (p, int(line.split()[1]))
        return WORKERS[game][1]


def ask(game, path, body=None):
    """(status, content type, bytes) of a request passed to `game`'s worker."""
    req = urllib.request.Request(f'http://127.0.0.1:{worker(game)}{path}',
                                 data=None if body is None else json.dumps(body).encode('utf-8'),
                                 headers={} if body is None else {'Content-Type': 'application/json', 'X-Converter': '1'})
    try:
        with urllib.request.urlopen(req, timeout=7200) as r:
            return r.status, r.headers.get('Content-Type') or 'application/json', r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('Content-Type') or 'application/json', e.read()


def busy():
    """Whether a job is running: this process's, or a started worker's (a build takes most of a PC, so one at a time
    over all the games)."""
    with LOCK:
        if JOB['running']:
            return True
    with WORK_LOCK:
        games = [g for g, (p, _) in WORKERS.items() if p.poll() is None]
    for g in games:
        try:
            if json.loads(ask(g, '/api/job?from=999999999')[2]).get('running'):
                return True
        except (OSError, ValueError):
            pass
    return False


def stop_workers():
    """The workers stopped (they start again when asked for): after the settings change. One with a job running is
    left to finish it on the settings it began with."""
    with WORK_LOCK:
        games = list(WORKERS)
    for g in games:
        try:
            if json.loads(ask(g, '/api/job?from=999999999')[2]).get('running'):
                continue
        except (OSError, ValueError):
            pass
        with WORK_LOCK:
            p, _ = WORKERS.pop(g)
        try:
            p.stdin.close()
        except OSError:
            pass


BUILT = {}  # {a car's folder in the work folder (lower case): (its time, whether it has a build)}


def mine(cfg):
    """{built, installed}: the lower-case media names of this game's cars with a build in the work folder (its folder
    there: fh6_car.work_name()), and of those a pack in the Azimuth folder's fh2-cars was made from. A mod car's
    builds and packs are the mod's, not the car's: not counted. A car's folder is listed again only when its time
    has changed (a build made in it since): the work folder can be on a network drive, where each listing is slow."""
    work, end = cfg.get('work') or '', f'--{cfg["game"]}' if cfg.get('game') else ''
    built = []
    with os.scandir(work) if os.path.isdir(work) else contextlib.nullcontext([]) as entries:
        for e in entries:
            car = e.name[:-len(end)] if end and e.name.endswith(end) else None if end else e.name
            if not car or '--' in car or not e.is_dir():
                continue
            key, when = e.path.lower(), e.stat().st_mtime  # scandir's own times on Windows: no call each
            if BUILT.get(key, (None,))[0] != when:
                # shortcut: any build-* folder counts, report or not (a stopped build's too); builds() has the report
                BUILT[key] = (when, any(b.startswith('build-') for b in os.listdir(e.path)))
            if BUILT[key][1]:
                built.append(car.lower())
    installed = sorted({cp[s]['fh6'].lower() for _, cp in fh6_car.installed_inis(cfg) for s in cp.sections()
                        if s.startswith('car ') and cp[s].get('fh6') and fh6_car.same_source(cfg, cp[s])})
    return {'built': sorted(built), 'installed': installed}


def fh2_cars(cfg):
    """[{media, label, sound}] of FH2's cars, for the page's suggestions: label its maker and year, sound whether
    its stock engine has a sound bank (what Engine sound from takes: fh6_car.sound_of())."""
    have = fh6_car.fh2_media(cfg)
    banks = os.path.join(cfg['fh2'], 'media', 'audio', 'fmodanthem', 'durango')
    rows = fh6_car.fh2_db(cfg).execute(
        'SELECT c.MediaName, c.Year, m.IconPathBase, (SELECT e.MediaName FROM List_UpgradeEngine u JOIN Data_Engine e '
        'ON e.EngineID = u.EngineID WHERE u.Ordinal = c.Id AND u.IsStock = 1 LIMIT 1) FROM Data_Car c '
        'LEFT JOIN List_CarMake m ON m.ID = c.MakeID').fetchall()
    return sorted(({'media': have[media.lower()], 'label': ' '.join(str(x) for x in (make, year) if x),
                    'sound': bool(engine) and os.path.isfile(os.path.join(banks, f'PG_{engine}.bank'))}
                   for media, year, make, engine in rows if media and media.lower() in have), key=lambda c: c['media'].lower())


def car_groups():
    """FH2's car groups for the page's Car group box, heading by heading: [{id, name, heading}]."""
    import fh2_bucket
    heads = []
    for _, head in fh2_bucket.FH2.values():
        if head not in heads:
            heads.append(head)
    return [{'id': g, 'name': n, 'heading': head}
            for g, (n, head) in sorted(fh2_bucket.FH2.items(), key=lambda kv: (heads.index(kv[1][1]), kv[0]))]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, kind='application/json', code=200):
        data = body if isinstance(body, bytes) else (json.dumps(body) if kind == 'application/json' else body).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', kind + ('' if kind.startswith('image/') else '; charset=utf-8'))
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def passed(self, game, body=None):
        """The request passed to `game`'s worker, and its answer sent on as it is."""
        try:
            code, kind, data = ask(game, self.path, body)
        except SystemExit as e:
            return self.send({'error': str(e)}, code=500)
        except OSError as e:
            return self.send({'error': f'the page\'s process for {game} cars doesn\'t answer: {e}'}, code=500)
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        # another game's tab: its worker answers (not for a build's report, which is a file wherever it was made)
        if not GAME[0] and q.get('game') in ('fh5', 'fm') and url.path.startswith('/api/') and url.path not in (
                '/api/settings', '/api/report', '/api/fh2cars'):
            return self.passed(q['game'])
        try:
            if url.path == '/':
                return self.send(PAGE, 'text/html')
            if url.path == '/api/settings':
                cfg = fh6_car.load_config()
                return self.send({'settings': cfg, 'fields': fh6_car.SETTINGS, 'problems': fh6_car.problems(cfg)})
            if url.path == '/api/fh2cars':  # FH2's cars: the same for every game's tab
                cfg = fh6_car.load_config()
                fh6_car.need(cfg, 'fh2')
                if 'fh2' not in CACHE:
                    CACHE['fh2'] = fh2_cars(cfg)
                return self.send(CACHE['fh2'])
            if url.path == '/api/job':
                with LOCK:
                    return self.send(dict(JOB, lines=JOB['lines'][int(q.get('from', 0)):], total=len(JOB['lines'])))
            cfg = game_cfg()
            if url.path == '/api/cars':
                fh6_car.need(cfg, 'fh2', 'fh6')
                if 'cars' not in CACHE:
                    CACHE['cars'] = game_cars(cfg)
                return self.send(CACHE['cars'])
            if url.path == '/api/mine':  # this game's cars with a build, and installed
                return self.send(mine(cfg))
            if url.path == '/api/mod':  # a mod car's zip or folder: the FH6 car it replaces
                fh6_car.need(cfg, 'fh2', 'fh6')
                mod, media = fh6_car.use_source(cfg, q['source'].strip().strip('"'))
                return self.send({'car': fh6_car.find_car(cfg, media)['id'], 'media': media, 'label': mod['source_label']})
            if url.path == '/api/bases':
                return self.send(fh6_car.bases(with_mod(cfg, q), q['car']))
            if url.path == '/api/plan':
                c = with_mod(cfg, q)
                p = fh6_car.plan(c, q['car'], q.get('base') or None, q.get('media') or None)
                # as make() builds it: a mod car by its own carbin, and a car whose base car's carbin can't
                # give it its AO maps
                p = fh6_car.settle_carbin(c, p, q['car'], q.get('media') or None)[0]
                return self.send({'plan': p, 'text': fh6_car.show_plan(p), 'groups': car_groups()})
            if url.path == '/api/plate':  # the car's number plate: whether it has its game's, and what it takes
                c = with_mod(cfg, q)
                on = fh6_car.plates_on(c) and fh6_plate.plate_model(c, fh6_car.find_car(c, q['car'])['media']) is not None
                return self.send({'on': bool(on), 'text': fh6_car.plate_text(cfg), 'places': fh6_plate.PLACES,
                                  'keys': ''.join(ch for ch in fh6_plate.keys(c)
                                                  if not ch.isascii() or ch in '-.:;,()')})
            if url.path == '/api/plate.png':  # that plate drawn with a text, from the game's own files
                c = with_mod(cfg, q)
                text = q.get('text') or fh6_car.plate_text(cfg)
                png = fh6_plate.preview(c, fh6_car.find_car(c, q['car'])['media'], text)
                if png is None:
                    return self.send({'error': 'no number plate'}, code=404)
                return self.send(png, 'image/png')
            if url.path == '/api/audio':
                a = fh6_car.audio_plan(with_mod(cfg, q), q['car'])
                return self.send({'text': fh6_car.show_audio(cfg, a) + other_sound(cfg, a), 'ready': bool(a.get('xml')) and
                                  all(a['sets'].values()) and all(w for _, w in a['oneshots'].values()),
                                  'has': bool(a.get('xml'))})
            if url.path == '/api/builds':
                return self.send(builds(cfg, fh6_car.work_name(with_mod(cfg, q), q['car'])))
            if url.path == '/api/report':
                path = os.path.join(q['build'], 'report.txt')
                if not os.path.abspath(path).startswith(os.path.abspath(cfg['work'])):
                    return self.send({'error': 'not in the work folder'}, code=400)
                return self.send(open(path, encoding='utf-8').read(), 'text/plain')
        except SystemExit as e:
            return self.send({'error': str(e)}, code=400)
        except Exception as e:
            return self.send({'error': f'{type(e).__name__}: {e}'}, code=500)
        self.send({'error': 'no such page'}, code=404)

    def do_POST(self):
        # only the page itself (a cross-site request can't send this header without permission, which isn't given)
        if self.headers.get('X-Converter') != '1':
            return self.send({'error': 'refused'}, code=403)
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        url = urllib.parse.urlparse(self.path)
        if url.path == '/api/settings':
            cfg = fh6_car.load_config()
            for k, _, _ in fh6_car.SETTINGS:
                if k in body:
                    cfg[k] = str(body[k]).strip().strip('"')
            fh6_car.save_config(cfg)
            CACHE.clear()
            stop_workers()
            return self.send({'problems': fh6_car.problems(cfg)})
        if not GAME[0]:
            if url.path in STARTS and busy():
                return self.send({'started': False})
            # another game's car or build: its worker does it (an install is the same for every game: done here)
            if body.get('game') in ('fh5', 'fm') and url.path != '/api/install':
                return self.passed(body['game'], body)
        try:
            cfg = game_cfg()
            cfg = with_mod(cfg, body) if url.path in ('/api/make', '/api/import') else cfg
        except SystemExit as e:
            return self.send({'error': str(e)}, code=400)
        if url.path in ('/api/make', '/api/import') and str(body.get('plate') or '').strip():
            cfg = {**cfg, 'plate': str(body['plate']).strip()}  # this car's number plate (else the setting's)
        if url.path in ('/api/make', '/api/import') and str(body.get('group') or '').strip():
            cfg = {**cfg, 'group': str(body['group']).strip()}  # the car group picked (else worked out: fh2_group())
        if url.path == '/api/retext':  # a build's plate given another text: its pack made again, nothing converted
            build = str(body.get('build') or '')
            if not os.path.abspath(build).startswith(os.path.abspath(cfg['work'])):
                return self.send({'error': 'not a build in the work folder'}, code=400)
            text = str(body.get('text') or '').strip()
            ok = start('plate', lambda: fh6_plate.retext(cfg, build, text, log=log))
            return self.send({'started': ok})
        own = {'year': str(body.get('year') or '').strip() or None,
               'thumbnail': str(body.get('thumbnail') or '').strip().strip('"') or None}
        if url.path == '/api/make':
            ok = start('make', lambda: JOB.update(build=fh6_car.make(
                cfg, body['car'], body.get('base') or None, body.get('media') or None, body.get('name') or None,
                body.get('short') or None, int(body['price']) if str(body.get('price') or '').isdigit() else None, log=log,
                sound_from=body.get('sound') or None, data=body.get('data') or None,
                car_id=str(body.get('car_id') or '').strip() or None, **own)))
            return self.send({'started': ok})
        if url.path == '/api/import':
            ok = start('import', lambda: JOB.update(build=fh6_car.import_car(
                cfg, body['car'], log=log, replace=bool(body.get('replace')), base=body.get('base') or None,
                media=body.get('media') or None, name=body.get('name') or None, short=body.get('short') or None,
                price=int(body['price']) if str(body.get('price') or '').isdigit() else None,
                sound_from=body.get('sound') or None, data=body.get('data') or None,
                car_id=str(body.get('car_id') or '').strip() or None, **own)[0]))
            return self.send({'started': ok})
        if url.path == '/api/install':
            pack = body['pack']
            if not os.path.abspath(pack).startswith(os.path.abspath(cfg['work'])):
                return self.send({'error': 'not a build in the work folder'}, code=400)
            ok = start('install', lambda: JOB.update(pack=fh6_car.install(cfg, pack, log=log,
                                                                          replace=bool(body.get('replace')))))
            return self.send({'started': ok})
        self.send({'error': 'no such page'}, code=404)


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Forza Car Converter</title>
<style>
:root{--bg:#f6f6f4;--panel:#fff;--ink:#1d1d1f;--mute:#6b6b70;--line:#dcdcd8;--accent:#c4311d;--ok:#2f7d32;--warn:#b26a00;--code:#f0f0ec}
@media (prefers-color-scheme: dark){:root{--bg:#161618;--panel:#202024;--ink:#ececee;--mute:#9a9aa2;--line:#34343a;--accent:#ff6a4d;--ok:#6cc070;--warn:#e0a040;--code:#18181b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,Segoe UI,sans-serif}
header{display:flex;align-items:center;gap:12px;padding:12px 16px;border-bottom:1px solid var(--line);background:var(--panel)}
header h1{font-size:16px;margin:0}header .sp{flex:1}button{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);cursor:pointer}
button.main{background:var(--accent);border-color:var(--accent);color:#fff}button:disabled{opacity:.5;cursor:default}
main{display:grid;grid-template-columns:minmax(240px,340px) 1fr;gap:12px;padding:12px;height:calc(100vh - 54px)}
@media (max-width:760px){main{grid-template-columns:1fr;height:auto}}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px;overflow:auto}
input,select{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);width:100%}
#cars{list-style:none;margin:8px 0 0;padding:0}#cars li{padding:6px 8px;border-radius:6px;cursor:pointer;display:flex;gap:6px;align-items:baseline}
#cars li:hover{background:var(--code)}#cars li.on{background:var(--accent);color:#fff}#cars li .yr{color:var(--mute);font-size:12px}#cars li.on .yr{color:#fff}
.tag{font-size:11px;padding:0 5px;border-radius:4px;border:1px solid var(--line);color:var(--mute)}
pre{background:var(--code);border:1px solid var(--line);border-radius:6px;padding:8px;white-space:pre-wrap;word-break:break-word;font:12px/1.4 ui-monospace,Consolas,monospace;max-height:340px;overflow:auto}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px;margin:8px 0}label{font-size:12px;color:var(--mute)}
h2{font-size:15px;margin:4px 0 8px}h3{font-size:13px;margin:14px 0 6px;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--accent)}#settings{display:none}#settings.open{display:block}
.set{display:grid;grid-template-columns:160px 1fr;gap:6px 10px;align-items:center}.set .p{grid-column:2;font-size:12px}
.muted{color:var(--mute)}
.plate{display:grid;grid-template-columns:minmax(180px,260px) minmax(200px,360px);gap:12px;align-items:start}
@media (max-width:760px){.plate{grid-template-columns:1fr}}
#plate{text-transform:uppercase;letter-spacing:.12em;font-weight:600}#plateImg{width:100%;display:block}
#games{display:flex;gap:4px;margin-bottom:8px}#games button{flex:1;padding:5px 4px}#games button.on{background:var(--accent);border-color:var(--accent);color:#fff}
#plateKeys{margin-top:6px}#plateKeys button{padding:1px 7px;margin:0 3px 3px 0;min-width:28px}
input[type=checkbox]{width:auto}.tag.mine{border-color:var(--ok);color:var(--ok)}
#cars li.on .tag{color:#fff;border-color:rgba(255,255,255,.6)}.row .wide{grid-column:span 2}@media (max-width:760px){.row .wide{grid-column:auto}}#cars li:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
details.fold{margin:14px 0 6px}details.fold>summary{cursor:pointer;font-size:13px;font-weight:600;color:var(--mute);
 text-transform:uppercase;letter-spacing:.04em}details.fold>summary .sum{text-transform:none;letter-spacing:0;font-weight:400;margin-left:6px}
details.fold>pre{margin-top:6px}
.bar{position:sticky;bottom:-12px;margin:12px -12px -12px;padding:10px 12px;background:var(--panel);border-top:1px solid var(--line);
 display:flex;gap:8px;align-items:center;flex-wrap:wrap;z-index:1}
#status{flex:1;min-width:220px;font-size:13px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
#status button{padding:2px 10px;margin-left:4px}
.spin{display:inline-block;width:10px;height:10px;border:2px solid var(--mute);border-top-color:transparent;border-radius:50%;
 animation:spin .8s linear infinite;margin-right:6px;vertical-align:-1px}@keyframes spin{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){.spin{animation:none}}
</style></head><body>
<header><h1>Forza Car Converter</h1><span class="muted">Forza Horizon 6, Horizon 5 and Motorsport cars as FH2 car packs</span><span class="sp"></span>
<button onclick="toggleSettings()">Settings</button></header>
<div class="panel" id="settings" style="margin:12px"></div>
<main>
<div class="panel"><div id="games"></div><input id="q" placeholder="Search FH6's cars (name, make, year)" oninput="drawCars()" onkeydown="listKey(event)">
<label style="display:flex;gap:6px;align-items:center;margin-top:6px;width:auto"><input type="checkbox" id="hideFH2" checked onchange="localStorage['cc.hideFH2']=this.checked?'1':'0';drawCars()" style="width:auto"> hide cars FH2 already has</label>
<label id="hideFH6row" style="display:none;gap:6px;align-items:center;margin-top:4px;width:auto"><input type="checkbox" id="hideFH6" onchange="drawCars()" style="width:auto"> hide cars FH6 has too</label>
<div class="muted" id="gamenote"></div>
<div style="margin-top:8px" id="modrow"><label for="mod">Or a mod car: its zip or folder, as downloaded</label>
<div style="display:flex;gap:6px"><input id="mod" placeholder="C:\Downloads\mediapc.zip" onkeydown="if(event.key=='Enter')openMod()"><button onclick="openMod()">Open</button></div>
<div class="muted" id="modnote"></div></div>
<ul id="cars"><li class="muted">Loading…</li></ul></div>
<div class="panel" id="car"><p class="muted">Pick a car on the left.</p></div>
<datalist id="fh2all"></datalist><datalist id="fh2sound"></datalist>
</main>
<script>
const $=s=>document.querySelector(s);let cars=[],cur=null,jobFrom=0,polling=false,modSrc='',game='',jobGame='';
let newest=null,lastPack='',azimuth='the Azimuth folder',baseList=[],mineSet={built:new Set(),installed:new Set()},fh2=null;
const GAMES=[['','Horizon 6','FH6','Forza Horizon 6'],['fh5','Horizon 5','FH5','Forza Horizon 5'],['fm','Motorsport','Motorsport','Forza Motorsport']];
const G=()=>GAMES.find(g=>g[0]==game);
const src=()=>(modSrc?'&source='+encodeURIComponent(modSrc):'')+(game?'&game='+game:'');
function drawGames(){$('#games').innerHTML=GAMES.map(g=>`<button class="${g[0]==game?'on':''}" title="${g[3]}'s cars" onclick="setGame('${g[0]}')">${g[1]}</button>`).join('');
 $('#q').placeholder=`Search ${G()[2]}'s cars (name, make, year)`;$('#hideFH6row').style.display=game?'flex':'none';$('#modrow').style.display=game=='fm'?'none':''}
function setGame(g){if(g==game)return;game=g;localStorage['cc.game']=g;cur=null;modSrc='';cars=[];$('#modnote').textContent='';$('#mod').value='';$('#q').value='';$('#gamenote').textContent='';
 $('#car').innerHTML='<p class="muted">Pick a car on the left.</p>';$('#cars').innerHTML='<li class="muted">Loading…</li>';drawGames();loadCars()}
async function openMod(){const s=$('#mod').value.trim().replace(/^"|"$/g,'');if(!s)return;$('#modnote').className='muted';$('#modnote').textContent='Opening…';
 try{const m=await api('/api/mod?source='+encodeURIComponent(s)+(game?'&game='+game:''));modSrc=s;$('#modnote').textContent=`${m.label}: in place of ${m.media}`;pick(m.car,true)}
 catch(e){$('#modnote').className='bad';$('#modnote').textContent=e.message}}
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(p,body){const r=await fetch(p,body?{method:'POST',headers:{'Content-Type':'application/json','X-Converter':'1'},body:JSON.stringify(body)}:{});
 const t=r.headers.get('content-type')||'';const d=t.includes('json')?await r.json():await r.text();if(!r.ok)throw new Error(d.error||d);return d}
async function loadSettings(){const s=await api('/api/settings');azimuth=s.settings.azimuth||azimuth;let h='<h2>Settings</h2><div class="set">';
 for(const [k,label,what] of s.fields){h+=`<label for="s_${k}">${esc(label)}</label><input id="s_${k}" value="${esc(s.settings[k])}" title="${esc(what)}">`+
  `<div class="p ${s.problems[k]?'bad':'muted'}">${esc(s.problems[k]||what)}</div>`}
 h+='</div><p><button class="main" onclick="saveSettings()">Save</button></p>';$('#settings').innerHTML=h;
 const must=['fh2','fh6','map'].filter(k=>s.problems[k]);if(must.length)$('#settings').classList.add('open');return !must.length}
async function saveSettings(){const b={};for(const i of document.querySelectorAll('#settings input'))b[i.id.slice(2)]=i.value;await api('/api/settings',b);
 if(await loadSettings()){$('#settings').classList.remove('open');loadCars();loadFh2()}}
function toggleSettings(){$('#settings').classList.toggle('open')}
async function loadCars(){const g=game;try{const r=await api('/api/cars'+(g?'?game='+g:''));if(g!=game)return;cars=r.cars;$('#gamenote').textContent=r.note||'';drawCars();loadMine()}
 catch(e){if(g!=game)return;cars=[];$('#cars').innerHTML=`<li class="bad">${esc(e.message)}${g?' (Settings, top right, has the folder)':''}</li>`}}
function drawCars(){const q=$('#q').value.toLowerCase(),hide=$('#hideFH2').checked,hide6=game&&$('#hideFH6').checked;
 const list=cars.filter(c=>(!hide||!c.in_fh2)&&(!hide6||!c.in_fh6)&&(`${c.make} ${c.name} ${c.year} ${c.media}`.toLowerCase().includes(q)));
 const was=((document.activeElement||{}).dataset||{}).id;
 $('#cars').innerHTML=list.map(c=>`<li data-id="${c.id}" tabindex="0" onkeydown="carKey(event,${c.id})" class="${cur&&cur.id==c.id?'on':''}" onclick="pick(${c.id})"><span>${esc(c.make)} ${esc(c.name)}</span><span class="yr">${c.year||''}</span>${mineTag(c)}${c.in_fh2?'<span class="tag">in FH2</span>':''}${c.in_fh6?'<span class="tag">in FH6</span>':''}</li>`).join('')||'<li class="muted">No cars match.</li>';
 if(was){const n=$(`#cars li[data-id="${was}"]`);if(n)n.focus()}}
function mineTag(c){const m=c.media.toLowerCase();
 return mineSet.installed.has(m)?'<span class="tag mine" title="A pack of it is in your Azimuth folder">installed</span>':
  mineSet.built.has(m)?'<span class="tag" title="It has a build in the work folder">built</span>':''}
async function loadMine(){const g=game;try{const r=await api('/api/mine'+(g?'?game='+g:''));if(g!=game)return;
 mineSet={built:new Set(r.built),installed:new Set(r.installed)};drawCars()}catch(e){}}
function listKey(e){const f=$('#cars li[tabindex]');if(!f)return;if(e.key=='ArrowDown'){e.preventDefault();f.focus()}else if(e.key=='Enter')f.click()}
function carKey(e,id){const li=e.currentTarget;if(e.key=='Enter'||e.key==' '){e.preventDefault();pick(id)}
 else if(e.key=='ArrowDown'||e.key=='ArrowUp'){e.preventDefault();const n=e.key=='ArrowDown'?li.nextElementSibling:li.previousElementSibling;
  if(n)n.focus();else if(e.key=='ArrowUp')$('#q').focus()}}
async function pick(id,mod){if(!mod){modSrc='';$('#modnote').textContent=''}cur=cars.find(c=>c.id==id);if(!cur)return;drawCars();
 $('#car').innerHTML=`<h2>${esc(cur.year)} ${esc(cur.make)} ${esc(cur.name)}</h2><p class="muted">${G()[2]} ${esc(cur.media)}, car ${cur.id}${game&&!modSrc?(cur.in_fh6?' &mdash; FH6 has this car too: its name, price and mechanical rows are FH6\'s':` &mdash; a car FH6 hasn\'t got: its name, price and mechanical rows are ${G()[2]}\'s own`):''}${modSrc?' &mdash; <b class="warn">a mod car in its place: give it its own name, short name and year (the media name follows the name when left empty)</b>':cur.in_fh2?' &mdash; <b class="warn">FH2 has this car already</b>':''}</p>
 <h3>Base car</h3><p class="muted">The FH2 car it's a copy of: its parts' places, upgrades and sound. The best matches first.</p><select id="base" onchange="baseWhy();replan()"><option>${game=='fm'?'Reading the car from Motorsport (a car\'s first time takes about a minute), then finding the best bases…':'Finding the best bases…'}</option></select><div class="muted" id="basewhy" style="font-size:12px;margin-top:4px"></div>
 <div class="row"><div><label>Name</label><input id="name"></div><div><label>Short name</label><input id="short"></div><div><label>Year</label><input id="year"></div><div><label>Price (CR)</label><input id="price"></div><div><label>Media name</label><input id="media" title="As long as the base car's"></div>
 <div><label>Car Id</label><input id="carid" title="The Id it asks for, 3000 to 8999: every install where it's free gives the car this one, so a save shows the same cars on each. Filled in with the one its last build or installed pack has, else the one your Azimuth folder gave it. Empty: none yet"></div>
 <div><label>Engine sound from (FH2 car)</label><input id="sound" list="fh2sound" autocomplete="off" oninput="fh2Check()" title="An FH2 car whose engine sound it has, where it gets none of its own"></div>
 <div><label>Autoshow picture (a picture file)</label><input id="thumb" title="A picture of the car for the Autoshow, fitted to the thumbnail's size. Empty: the game's own (for a mod car, that's the car it replaces)"></div>
 <div><label>Mechanical rows from (FH2 car)</label><input id="data" list="fh2all" autocomplete="off" oninput="fh2Check()" title="Its engine, drivetrain, brakes, suspension and tyres rows (the car's own values go on them): a car with its drive and engine placement"></div>
 <div class="wide"><label>Car group</label><select id="group" onchange="groupChosen=cur&&cur.id" title="Where the Autoshow files the car and whose championships it enters. Filled in with the one worked out from its group in its own game and FH2's cars most like it (the plan says why); pick another to have that instead"></select></div></div>
 <div id="plateBox" style="display:none"><h3>Number plate</h3><div class="plate"><div><label for="plate">What it reads (up to 8; a space leaves a gap)</label>
  <input id="plate" maxlength="8" autocomplete="off" spellcheck="false" oninput="plateDraw()"><div id="plateKeys"></div><div class="muted" id="plateNote"></div></div>
  <img id="plateImg" alt="The number plate as it will read"></div></div>
 ${fold('plan','What goes where')}${fold('audio','Engine sound')}
 <h3>Builds</h3><div id="builds"></div><h3>Log</h3><pre id="log" class="muted">Nothing running.</pre>
 <div class="bar"><button class="main" id="go" onclick="make()" title="Make a build in the work folder: look it over, then install it from Builds">Convert</button>
 <button id="imp" onclick="importCar()" title="Convert it, check it and install it into the Azimuth folder from Settings, with its own engine sound where that can be made">Convert and install</button>
 <span id="status" class="muted"></span></div>`;
 try{const b=await api('/api/bases?car='+id+src());if(!cur||cur.id!=id)return;baseList=b;
  $('#base').innerHTML=b.map((x,i)=>`<option value="${esc(x.media)}">${esc(x.media)}${i?'':' (best match)'}</option>`).join('');baseWhy()}
 catch(e){$('#plan').textContent=e.message;foldSum('plan',e.message,'bad')}
 replan();api('/api/audio?car='+id+src()).then(a=>{if(!cur||cur.id!=id)return;$('#audio').textContent=a.text;$('#audio').className=a.ready?'':'warn';
  foldSum('audio',a.text.split('\n')[0].replace(/:$/,''),a.ready?'ok':'warn')}).catch(e=>{$('#audio').textContent=e.message;foldSum('audio',e.message,'bad')});
 drawBuilds();loadPlate(id);if(!polling)idle()}
// a folded section (open or shut as it was last left), and the line its heading shows
const fold=(id,t)=>`<details class="fold" id="${id}Box"${localStorage['cc.open.'+id]?' open':''} ontoggle="localStorage['cc.open.${id}']=this.open?'1':''">`+
 `<summary>${t}<span class="sum muted" id="${id}Sum"></span></summary><pre id="${id}">…</pre></details>`;
function foldSum(id,t,cls){const s=$('#'+id+'Sum');if(s){s.textContent='— '+t;s.className='sum '+(cls||'muted')}}
const planLine=t=>{const m=/(\d+) parts:/.exec(t);return m?m[1]+' parts':t.split('\n')[0]};
function baseWhy(){const x=baseList.find(b=>b.media==$('#base').value),w=$('#basewhy');if(w)w.textContent=x?x.why:''}
// the bar's status line
function status(h,cls){const s=$('#status');if(s){s.className=cls==null?'muted':cls;s.innerHTML=h;s.title=s.textContent}}
function idle(){status(`Convert makes a build to look over first. Convert and install also puts it into ${esc(azimuth)}.`)}
const busyNote=()=>status('Something is running already: wait for it to finish.','warn');
let plateInfo=null,plateTimer=0;
async function loadPlate(id){plateInfo=null;const g=game;try{const p=await api('/api/plate?car='+id+src());if(!cur||cur.id!=id||g!=game||!p.on)return;plateInfo=p;
  $('#plate').placeholder=p.text;$('#plate').maxLength=p.places;$('#plateKeys').innerHTML=[...p.keys].map(k=>`<button type="button" title="Add ${esc(k)}" onclick="plateKey(this.textContent)">${esc(k)}</button>`).join('');
  $('#plateBox').style.display='';plateDraw(true)}catch(e){}}
function plateKey(k){const i=$('#plate');if(i.value.length<i.maxLength){i.value+=k;plateDraw()}i.focus()}
function plateText(){return $('#plate')?$('#plate').value.trim():''}
function plateDraw(now){if(!plateInfo||!cur)return;const id=cur.id,t=plateText()||plateInfo.text;
 const bad=[...new Set([...t.toUpperCase()].filter(c=>c!=' '&&!/[A-Z0-9]/.test(c)&&!plateInfo.keys.includes(c)))];
 $('#plateNote').textContent=(plateText()?'':'Empty: the one from Settings. ')+(bad.length?`The plate has no ${bad.join(' ')}: left blank.`:'');
 clearTimeout(plateTimer);plateTimer=setTimeout(()=>{if(cur&&cur.id==id)$('#plateImg').src='/api/plate.png?car='+id+'&text='+encodeURIComponent(t)+src()},now?0:180)}
async function retext(f,was){const t=plateText()||plateInfo&&plateInfo.text||'';if(!confirm(`Change this build's number plate from ${was||'(blank)'} to ${t.toUpperCase()}? Its pack is made again; the car isn't converted again. Install it afterwards to see it in the game.`))return;
 const r=await api('/api/retext',{build:f,text:t,game});if(!r.started){busyNote();return}watch(game)}
let autoGroup='',groupChosen=null;
function groupOptions(gs,auto){let h=auto?'':`<option value="">The base car's</option>`,head=null;
 for(const g of gs||[]){if(g.heading!=head){h+=(head==null?'':'</optgroup>')+`<optgroup label="${esc(g.heading)}">`;head=g.heading}
  h+=`<option value="${g.id}">${esc(g.name)}${g.id==auto?' (worked out)':''}</option>`}
 return h+(head==null?'':'</optgroup>')}
const groupPick=()=>{const g=$('#group');return g&&String(g.value)!=String(autoGroup)?g.value:''};
async function replan(){if(!cur)return;$('#plan').textContent='Working it out…';foldSum('plan','working it out…');const id=cur.id,g=game;
 try{const r=await api(`/api/plan?car=${cur.id}&base=${encodeURIComponent($('#base').value)}`+src());if(!cur||cur.id!=id||g!=game)return;const p=r.plan;$('#plan').textContent=r.text;foldSum('plan',planLine(r.text));
  $('#name').value=p.name;$('#short').value=p.short;$('#year').value=p.year||'';$('#price').value=p.price;$('#media').value=modSrc?'':p.media;$('#carid').value=p.car_id||'';
  $('#sound').value=p.sound_alike?p.sound_alike[0]:'';$('#data').value=p.data||'';fh2Check();
  const gs=$('#group'),keep=groupChosen==id?gs.value:null;autoGroup=p.group||'';gs.innerHTML=groupOptions(r.groups,autoGroup);gs.value=keep!=null?keep:autoGroup}catch(e){$('#plan').textContent=e.message;foldSum('plan',e.message,'bad')}}
const MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const when=n=>{const m=/^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)\d\d(.*)$/.exec(n);return m?`${+m[3]} ${MON[m[2]-1]} ${m[1]}, ${m[4]}:${m[5]}${esc(m[6])}`:esc(n)};
async function drawBuilds(){if(!cur)return;const id=cur.id,g=game;const b=await api('/api/builds?car='+encodeURIComponent(cur.media)+src());if(!cur||cur.id!=id||g!=game)return;
 newest=b[0]||null;
 $('#builds').innerHTML=b.length?b.map((x,i)=>`<p title="${esc(x.folder)}"><b>${when(x.name)}</b>${i?'':' <span class="tag">newest</span>'}: ${x.failed==null?'?':x.failed.length?`<span class="warn">${x.failed.length} part(s) failed</span>`:'<span class="ok">all made</span>'}${x.sound?', engine sound':''}
  ${x.plate!=null?`(plate ${esc(x.plate)||'blank'})`:''}
  ${x.pack?` <button onclick='install(${JSON.stringify(x.pack)})'>Install</button>`:''} <button onclick='report(${JSON.stringify(x.folder)})' title="Opens in a tab of its own">Report</button>${x.plate!=null?` <button onclick='retext(${JSON.stringify(x.folder)},${JSON.stringify(x.plate)})' title="Give this build the number plate typed above, without converting the car again">Change plate</button>`:''}</p>`).join(''):'<p class="muted">None yet.</p>'}
function report(f){window.open('/api/report?build='+encodeURIComponent(f),'_blank')}
// FH2's cars for Engine sound from and Mechanical rows from: suggested as they're typed, and checked
async function loadFh2(){try{const r=await api('/api/fh2cars');const o=x=>`<option value="${esc(x.media)}" label="${esc(x.label)}">`;
 $('#fh2all').innerHTML=r.map(o).join('');$('#fh2sound').innerHTML=r.filter(x=>x.sound).map(o).join('');
 fh2={all:new Set(r.map(x=>x.media.toLowerCase())),sound:new Set(r.filter(x=>x.sound).map(x=>x.media.toLowerCase()))};fh2Check()}catch(e){}}
function fh2Wrong(){if(!fh2||!$('#sound'))return null;const s=$('#sound').value.trim(),d=$('#data').value.trim();
 if(s&&!fh2.sound.has(s.toLowerCase()))return ['#sound',fh2.all.has(s.toLowerCase())?`FH2's ${s} has no engine sound of its own to give`:`No FH2 car is called ${s}`];
 if(d&&!fh2.all.has(d.toLowerCase()))return ['#data',`No FH2 car is called ${d}`];return null}
function fh2Check(){for(const id of ['#sound','#data']){const i=$(id);if(i)i.style.borderColor=''}
 const w=fh2Wrong();if(w){$(w[0]).style.borderColor='var(--warn)';$(w[0]).title=w[1]}return w}
function fh2Stop(){const w=fh2Check();if(!w)return false;status(esc(w[1])+': pick one from the list as you type.','warn');$(w[0]).focus();return true}
async function make(){if(fh2Stop())return;const body={car:cur.id,base:$('#base').value,media:$('#media').value,name:$('#name').value,short:$('#short').value,price:$('#price').value,car_id:$('#carid').value,sound:$('#sound').value,data:$('#data').value,year:$('#year').value,thumbnail:$('#thumb').value,source:modSrc,plate:plateText(),group:groupPick(),game};
 const r=await api('/api/make',body);if(!r.started){busyNote();return}watch(game)}
async function install(pack,replace){if(!confirm(replace?`Replace the copy installed in ${azimuth} all the same? A save that has this car loses what the log lists. Your saves are backed up first.`:
  `Install this build into ${azimuth}? Your saves are backed up first; quit the game before.`))return;
 lastPack=pack;const r=await api('/api/install',{pack,replace:!!replace});if(r.started)watch('');else busyNote()}
async function importCar(){if(fh2Stop())return;if(!confirm(`Convert this car and install it into ${azimuth}? Your saves are backed up first; quit the game before.`))return;
 const body={car:cur.id,base:$('#base').value,media:$('#media').value,name:$('#name').value,short:$('#short').value,price:$('#price').value,car_id:$('#carid').value,sound:$('#sound').value,data:$('#data').value,year:$('#year').value,thumbnail:$('#thumb').value,source:modSrc,plate:plateText(),group:groupPick(),game};
 const r=await api('/api/import',body);if(!r.started){busyNote();return}watch(game)}
// the job's lines, from the process that runs it (jobGame: the tab it was started on; an install is the page's own)
const DOING={make:'Converting',import:'Converting and installing',install:'Installing',plate:'Changing the plate'};
const lastLine=t=>String(t||'').trim().split('\n').pop().trim().slice(0,200);
async function watch(g){jobFrom=0;jobGame=g||'';const car=cur&&cur.id;let j={},last='';
 const put=t=>{const l=$('#log');if(l){l.textContent+=t;l.className='';l.scrollTop=1e9}},off=d=>{for(const b of ['#go','#imp'])if($(b))$(b).disabled=d};
 if($('#log'))$('#log').textContent='';off(true);if(polling)return;polling=true;
 while(true){try{j=await api('/api/job?from='+jobFrom+(jobGame?'&game='+jobGame:''))}catch(e){put(e.message+'\n');j={ok:false};break}
  if(j.lines.length){put(j.lines.join('\n')+'\n');jobFrom=j.total;last=j.lines[j.lines.length-1]}off(true);
  status(`<span class="spin"></span>${DOING[j.what]||'Working'}… ${esc(lastLine(last))}`,'');
  if(!j.running)break;await new Promise(r=>setTimeout(r,700))}
 polling=false;off(false);loadMine();await drawBuilds().catch(()=>{});if(cur&&cur.id==car)done(j)}
function done(j){const w=j.what,all=($('#log')||{}).textContent||'';
 if(j.ok){const fails=w=='make'||w=='import'?(newest&&newest.failed||[]).length:0,
   what={make:'Built',import:`Built and installed into ${azimuth}`,install:`Installed into ${azimuth}`,plate:'Plate changed: install the build to see it'}[w]||'Done';
  return status(fails?`&#9888; ${esc(what)}, but ${fails} part(s) failed: its Report says which.`:`&#10003; ${esc(what)}.`+
   (w=='make'&&newest&&newest.pack?` <button onclick='install(${JSON.stringify(newest.pack)})'>Install it</button>`:''),fails?'warn':'ok')}
 const pack=w=='install'?lastPack:newest&&newest.pack;
 if(/would lose by it/.test(all)&&pack)
  return status(`Not installed: a save that has this car would lose by it (the log says what). Fit its stock parts in the game first, or`+
   ` <button onclick='install(${JSON.stringify(pack)},true)'>Replace it anyway</button>`,'bad');
 const i=all.lastIndexOf('Stopped: ');
 status('&#10007; '+esc(i<0?'Something went wrong: the log says what.':all.slice(i+9).split('\n')[0].replace(/^[A-Za-z]:\\[^:]*: /,'').replace(/^./,c=>c.toUpperCase())),'bad')}
game=GAMES.some(g=>g[0]==localStorage['cc.game'])?localStorage['cc.game']:'';$('#hideFH2').checked=localStorage['cc.hideFH2']!='0';
drawGames();loadSettings().then(ok=>{if(ok){loadCars();loadFh2()}});
</script></body></html>"""


def stdin_closed():
    """Waits for this process's stdin to close (a worker's: the page's process closed it or ended); False if it
    isn't a pipe. On Windows the pipe is looked at, not read: a read that waits holds the handle, and a DLL that
    looks at stdin as it loads (SciPy's OpenBLAS: scipy.linalg) waits for it with the loader lock held, after which
    no thread starts: the FH5 and Motorsport tabs' builds stopped there and their pages stopped answering
    (2026-12-13)."""
    if os.name != 'nt':
        sys.stdin.buffer.read()
        return True
    import _winapi
    h = _winapi.GetStdHandle(_winapi.STD_INPUT_HANDLE)
    while True:
        try:
            _winapi.PeekNamedPipe(h, 0)
        except BrokenPipeError:
            return True
        except OSError:
            return False
        time.sleep(0.5)


def open_server(port):
    """The page's server on 127.0.0.1 at `port`, or at a free port Windows picks where that one can't be had: in use
    (the page already open in another window), or reserved (WinError 10013: Hyper-V and WSL reserve ranges of ports,
    which can move at each restart; one with 8766 in it stopped the page on 2026-12-19)."""
    try:
        return ThreadingHTTPServer(('127.0.0.1', port), Handler)
    except OSError as e:
        if not port:
            raise
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        if '--game' not in sys.argv:
            print(f'Port {port} can\'t be used ({e.strerror or e}); using port {server.server_address[1]} instead.')
        return server


def main():
    port = int(sys.argv[sys.argv.index('--port') + 1]) if '--port' in sys.argv else 8766
    if '--game' in sys.argv:
        # a worker: another game's cars, for the page's own process (worker()). It says its port, and stops when
        # that process does (its stdin closes)
        GAME[0] = sys.argv[sys.argv.index('--game') + 1]
        server = open_server(port)
        print(f'port {server.server_address[1]}', flush=True)
        threading.Thread(target=lambda: stdin_closed() and os._exit(0), daemon=True).start()
        return server.serve_forever()
    server = open_server(port)
    url = f'http://127.0.0.1:{server.server_address[1]}/'
    print(f'Car converter: {url}  (close this window to stop it)')
    if '--no-browser' not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
