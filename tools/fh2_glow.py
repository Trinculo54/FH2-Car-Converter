"""FH6's lamp glow on FH2's lamps (behind a switch: FH2_FH6_GLOW=1).

Without this a converted lamp glows evenly all over each lit part, every lamp of the car at one brightness (that of
a stock FH2 lamp MatI the lamp is copied from), and only FH6's lamp metals (its emitters) are lit: glass that glows
in FH6 stays dark unless no emitter anywhere in the car follows the same light.

What each game does (read from the compiled shaders, 2026-12-15):

  FH6 car_standard_emissive, car_glass and car_glass_detailed (the last two only with Emissive_Switch on):
      glow = EmissiveMaskCH1.r x Emissive_Intensity x desat(EmissiveCH1) x EmissiveColor_Tint x light x falloff
    both pictures on the first UV set, each with its own tiling. The shape of a lamp's glow is those two pictures:
    soft radial glows, gradients, LED grids. 98 % of emitters name an emissive picture, 59 % a mask.
  FH2 m_ch1normglossalphaemissive (lamp metal), glm_ch1bumpglass, gls_ch1glossopacityemissive and the other glass
  shaders that glow:
      glow = EmissiveType x light x LightMap(first UV set x LightMapTiling).r x IlluminationColo(u)r
    one picture, one tiling.

So the two FH6 pictures are baked into one light map (their product over the UV square, or one of them with its own
tiling where the other is flat), the glow's colour is FH6's tint, and glass that glows in FH6 is lit in place on the
same FH2 glass it had, pattern and tint kept.

How bright: FH6's Emissive_Intensity can't be carried as it is. On the same lamp of the same car (the 178 cars
both games have, 1,167 lamps) FH2's stock brightness doesn't follow FH6's at all (correlation 0.2): FH2's lamps sit
near 2, its brake lamps near 3, whatever FH6 sets (0.3 to 200). So a lamp is as bright as FH2's own cars have that
light, moved by how far FH6's is from its own usual for that light, at half strength (the square root), within
bounds. A glow FH6 sets under a 256th of its usual (a headlamp cover at 0.0005) is not lit at all.

What stays as it was: the lamp's light (which lamp switches it), projector lenses, dial faces, and FH6's falloff of
the glow with the viewing angle, which FH2's shaders have no place for."""
import os
import re
import uuid
import zlib


def enabled():
    return os.environ.get('FH2_FH6_GLOW', '0').strip() == '1'


def _crc(name):
    return zlib.crc32(name.encode()) & 0xffffffff


SWITCH6, TRIGGER6, TINT6, INTENSITY6 = (_crc(n) for n in (
    'Emissive_SwitchBool', 'Emissive_TriggerCarLightParam', 'EmissiveColor_TintColorParam', 'Emissive_Intensity_floatVal'))
PICTURE6, MASK6 = _crc('EmissiveCH1_Texture'), _crc('EmissiveMaskCH1_Texture')
PU6, PV6, MU6, MV6 = (_crc(n) for n in ('EmissiveU1_Tiling_floatVal', 'EmissiveV1_Tiling_floatVal',
                                         'EmissiveMaskU1_Tiling_floatVal', 'EmissiveMaskV1_Tiling_floatVal'))
TURN6 = _crc('Emissive_UV_Orientation_floatVal')
assert SWITCH6 == 0xcfacf156 and TRIGGER6 == 0x10b89985 and TINT6 == 0x1d6aa640
EMITTER6 = 'car_standard_emissive'
GLASS6 = ('car_glass', 'car_glass_detailed')
LUMA = (0.2126729, 0.7151522, 0.072175)  # FH6's shader's own weights
EVEN = 0.04       # a picture whose values lie within this of each other is even: no shape
MOST = 1024       # the widest light map baked
# FH2's and FH6's usual for each light (FH2's code): the medians of the brightest lamp of that light in each lamp
# model, over the cars both games have (lamps\calib.py, 2026-12-15). FH6's is its intensity times the
# brightest part of its pictures' product times its tint, as usual() below has it.
USUAL = {0: (3.06, 35.2), 1: (1.95, 3.83), 13: (1.95, 2.66), 15: (1.95, 3.08), 17: (1.95, 3.87), 18: (1.95, 0.926),
         20: (1.93, 1.0), 21: (1.93, 1.0), 22: (1.93, 1.0), 32: (2.07, 4.22), 37: (1.95, 1.0), 69: (3.39, 24.7)}
USUAL_OTHER = (1.95, 2.0)
LEAST, MOST_BRIGHT = 0.125, 3.0   # how far a lamp's brightness goes from FH2's usual, as a factor
UNSEEN = 1.0 / 256               # a glow under this share of FH6's usual isn't lit
TURN_NAME = re.compile(r'turn|indic|blink|signal', re.I)
_PICS = {}


def _leaf(value):
    """A library picture's file name from a texture setting's value, else None (a picture of the car's own)."""
    if not isinstance(value, str):
        return None
    p = value.replace('\\', '/').lower()
    return p.split('/')[-1] if '/_library/' in p else None


def _picture(cfg, leaf, most):
    """A library picture as linear floats (h, w, 3), no wider than `most`; None where it can't be read."""
    import numpy as np
    import swatchbin as sb
    import fh6_car as fc
    key = (cfg['fh6'], leaf, most)
    if key not in _PICS:
        _PICS[key] = None
        try:
            sw = fc.fh6_library_texture(cfg, leaf)
            hd = sb.fh6_header(sw)
            mip = 0
            while mip < hd['mips'] - 1 and max(hd['w'], hd['h']) >> mip > most:
                mip += 1
            a = np.asarray(sb.decode_fh6_image(sw, mip).convert('RGB'), np.float64) / 255
            if hd.get('srgb'):
                a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)
            _PICS[key] = a
        except Exception:  # noqa: BLE001 - a picture this can't read: the lamp glows evenly
            pass
    return _PICS[key]


def _even(a):
    return a is None or float(a.max() - a.min()) < EVEN


def _tiled(a, n, tiles):
    """A picture sampled over the unit square tiled `tiles` (u, v) times, as an n by n array (nearest texel)."""
    import numpy as np
    h, w = a.shape
    c = (np.arange(n) + 0.5) / n
    return a[np.floor((c * tiles[1]) % 1.0 * h).astype(int) % h][:, np.floor((c * tiles[0]) % 1.0 * w).astype(int) % w]


def shape(cfg, pic, mask, ptile, mtile, turn=0, most=MOST):
    """FH6's glow shape as one FH2 light map: (array 0..1 with its brightest part 1 or None for an even glow,
    (u, v) tiling, what its brightest part was before, what was done). pic, mask: library pictures' names or None;
    ptile, mtile: their tilings; turn: quarter turns of the UV."""
    import numpy as np
    p = _picture(cfg, pic, most) if pic else None
    m = _picture(cfg, mask, most) if mask else None
    lum = p @ np.array(LUMA) if p is not None else None
    red = m[..., 0] if m is not None else None
    level = (float(lum.mean()) if lum is not None else 1.0) * (float(red.mean()) if red is not None else 1.0)
    if _even(lum) and _even(red):
        return None, (1.0, 1.0), level, 'even'
    if _even(red):
        out, tile, how = lum * (float(red.mean()) if red is not None else 1.0), ptile, 'its picture'
    elif _even(lum):
        out, tile, how = red * (float(lum.mean()) if lum is not None else 1.0), mtile, 'its mask'
    elif tuple(ptile) == tuple(mtile):
        n = min(most, max(lum.shape + red.shape))
        out, tile, how = _tiled(lum, n, (1, 1)) * _tiled(red, n, (1, 1)), ptile, 'its picture times its mask'
    else:
        n = 64
        while n < most and n < max(lum.shape[1] * ptile[0], lum.shape[0] * ptile[1], red.shape[1] * mtile[0], red.shape[0] * mtile[1]):
            n *= 2
        out, tile = _tiled(lum, n, ptile) * _tiled(red, n, mtile), (1.0, 1.0)
        how = f'its picture ({ptile[0]:g} by {ptile[1]:g}) times its mask ({mtile[0]:g} by {mtile[1]:g}) over the UV square'
    if turn % 4:
        out = np.rot90(out, -(turn % 4))
        if turn % 2:
            tile = (tile[1], tile[0])
    peak = float(np.percentile(out, 99.9))
    if peak < 1e-4:
        return None, (1.0, 1.0), 0.0, 'black'
    out = np.clip(out / peak, 0.0, 1.0)
    if float(out.max() - out.min()) < EVEN:
        return None, (1.0, 1.0), peak, 'even'
    return np.ascontiguousarray(out), (float(tile[0]), float(tile[1])), peak, how


def read(cfg, shader, eff):
    """What an FH6 MatI sets for its glow, from its effective settings ({hash: (type, value)}): a dict."""
    def num(h, default):
        v = eff.get(h, (2, default))[1]
        return float(v[0] if isinstance(v, (tuple, list)) else v)
    tint = tuple(float(x) for x in eff.get(TINT6, (1, (1.0, 1.0, 1.0, 1.0)))[1][:3])
    turn = num(TURN6, 0.0)
    return {'switch': num(SWITCH6, 0.0) != 0, 'trigger': int(num(TRIGGER6, 0)), 'tint': tint,
            'intensity': num(INTENSITY6, 1.0), 'pic': _leaf(eff.get(PICTURE6, (6, None))[1]),
            'mask': _leaf(eff.get(MASK6, (6, None))[1]),
            'own': any(isinstance(eff.get(h, (6, None))[1], str) and not _leaf(eff[h][1]) for h in (PICTURE6, MASK6)),
            'ptile': (num(PU6, 1.0), num(PV6, 1.0)), 'mtile': (num(MU6, 1.0), num(MV6, 1.0)),
            'turn': int(round(turn / 90.0)) % 4 if abs(turn / 90.0 - round(turn / 90.0)) < 1e-3 else 0}


def usual(cfg, g):
    """FH6's glow as one number: its intensity times the brightest part of its pictures' product times its tint."""
    _, _, peak, _ = shape(cfg, g['pic'], g['mask'], g['ptile'], g['mtile'], g['turn'], most=128)
    return g['intensity'] * peak * max(g['tint'])


def brightness(code2, glow6):
    """(FH2's EmissiveType for a lamp of this light whose FH6 glow is glow6 (usual()), its share of FH6's usual)."""
    b2, b6 = USUAL.get(code2, USUAL_OTHER)
    share = glow6 / b6
    return b2 * min(max(share ** 0.5, LEAST), MOST_BRIGHT), share


def code2_of(trigger):
    """FH2's light code for FH6's trigger, as fh6_model.light_code() has it (a turn signal: 22)."""
    import fh6_model as fm
    return 22 if trigger in (70, 72) else fm.LIGHT_CODES.get(trigger, 32)


def options(cfg, mats, local, made, car):
    """--glow <the MatI's key>=<emitter|glass>|<light map: a pack picture, or white>|<u>,<v>|<EmissiveType>|<FH6's
    trigger>|<r>,<g>,<b> for each FH6 MatI that glows: what fh6_model.glow_set() puts on its FH2 MatI. `made`: the
    car's pictures to make (fh2_patterns.write() makes these too: kind 'glow')."""
    if not enabled() or cfg.get('game'):
        return []
    import fh6_badges as fb
    import fh6_model as fm
    out, seen = [], set()
    for name, path, data in mats:
        key = fm.mati_key(data)
        if key in seen or 'gaugeface' in path or not path.startswith(('_fmnext/lamp/', '_fmnext/glass/')):
            continue
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(cfg['fh6'], path)
            if shader != EMITTER6 and shader not in GLASS6:
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}
            g = read(cfg, shader, eff)
            kind = 'emitter' if shader == EMITTER6 else 'glass'
            if kind == 'glass' and not g['switch']:
                continue
            if max(g['tint']) < 0.05 or g['intensity'] <= 0:
                out += ['--glow', f'{key:08x}={kind}|off|1,1|0|{g["trigger"]}|0,0,0']  # FH6 never lights it
                continue
            if kind == 'glass' and g['trigger'] in (70, 72) and not (
                    TURN_NAME.search(name) or fm.tint_name(*g['tint']) == 'amber'):
                continue  # FH6's "none" on glass that isn't a turn signal's: left as it is
            arr, tile, peak, how = shape(cfg, g['pic'], g['mask'], g['ptile'], g['mtile'], g['turn'], most=128)
            if how == 'black':
                out += ['--glow', f'{key:08x}={kind}|off|1,1|0|{g["trigger"]}|0,0,0']
                continue
            bright, share = brightness(code2_of(g['trigger']), g['intensity'] * peak * max(g['tint']))
            if kind == 'glass' and share < UNSEEN:
                continue  # too faint in FH6 to see (a cover glass at a thousandth of its lamp)
            where = 'white'
            if arr is not None:
                ikey = f'glow|{g["pic"]}|{g["mask"]}|{g["ptile"]}|{g["mtile"]}|{g["turn"]}'
                if ikey not in made:
                    word = re.sub(r'[^A-Za-z0-9_]', '_', re.sub(r'_(?:[a-z0-9]{7}|[0-9a-f-]{36})\.swatchbin$', '',
                                                                 (g['pic'] if how != 'its mask' else g['mask']) or 'glow'))
                    gid = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-glow/{car[0]}/{ikey}'.lower())
                    ent = f'Textures/Patterns/Swatches/{car[1]}_{word}_LITE_{gid}.swatchbin'
                    made[ikey] = {'kind': 'glow', 'pic': g['pic'], 'mask': g['mask'], 'ptile': list(g['ptile']),
                                  'mtile': list(g['mtile']), 'turn': g['turn'], 'entry': ent, 'guid': str(gid),
                                  'path': 'Game:\\Media\\cars\\' + car[1].lower() + '\\' + ent.lower().replace('/', '\\')}
                where = made[ikey]['path']
            t = g['tint']
            out += ['--glow', f'{key:08x}={kind}|{where}|{tile[0]:.5g},{tile[1]:.5g}|{bright:.4g}|{g["trigger"]}|'
                              f'{t[0]:.5g},{t[1]:.5g},{t[2]:.5g}']
        except Exception:  # noqa: BLE001 - a MatI or material not as expected: the lamp keeps what it had
            continue
    return out


def bake(model, item):
    """(FH2 light map bytes, what was done) for a plan item of kind 'glow'."""
    import numpy as np
    import fh6_badges as fb
    arr, _, peak, how = shape(model.cfg, item['pic'], item['mask'], tuple(item['ptile']), tuple(item['mtile']), item['turn'])
    if arr is None:
        arr, how = np.ones((16, 16)), 'even: plain white'
    data, made = fb.encode_opacity(model.cfg, arr, uuid.UUID(item['guid']))
    return data, f'FH6\'s glow: {how}, its brightest part ({peak:.3g}) made 1; {made}'
