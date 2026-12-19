"""FH6's body paints as FH2 paints with FH6's own values (on since 2026-12-15; FH2_FH6_PAINT=0 turns it off).

Without this a factory colour gets an FH2 library paint of the same preview colour, or a stock paint of its kind
(solid, metallic, pearl, matte) in that colour: none of the FH6 paint's own flake or clear coat is carried.

What each game's paint shader does (read from the compiled shaders, 2026-12-14: matview\\work\\port\\paint,
fh6-paint-shader.md and fh2-paint-shader.md):

  FH6 car_automotive_paint: two layers. A base under a clear coat.
    diffuse albedo      PaintColor x (1 - FlakeCoverage)
    base highlight      GGX, F0 = FlakeCoverage x FlakeColor, roughness FlakeRoughness (at least the coat's)
    clear coat          GGX, F0 0.04 against the sky, roughness ClearCoatRoughness, weight ClearCoatCoverage^3.5
  So "flake coverage" is the base's metalness, "flake roughness" its roughness and "flake colour" what it reflects.
  A calibrated metallic carries most of its colour in the base highlight over a dark diffuse.

  FH2 carpaint_standard: three layers.
    base coat           Lambert, UniqueBaseColor (with its switch on; else PaintColor x BaseCoatScalar), x (1 - FlakeAmount)
    flake               a Blinn lobe and the blurred cube map, PaintColor x 0.92, gloss FlakeGloss, x FlakeAmount
    clear coat          white, F0 0.04, gloss PaintFinishColorParam.r, weight PaintFinishColorParam.g x PaintType
  43 stock paints use the switch for a dark body colour under a brighter flake tint, and every pass honours it.

The mapping:
  - FH6's base highlight is FH2's flake. A wide GGX lobe is not a Blinn lobe's shape: LOBE gives, for an FH6
    roughness, the FH2 gloss, the share of the reflected light FH2's lobe carries and the share so wide that it is
    better drawn as diffuse (a fit over the hemisphere, paintfit.py; the two shares add up to what FH6's lobe
    reflects of a white sky, which falls from 0.97 at roughness 0.2 to 0.47 at 0.9).
  - flake light      S = FlakeCoverage x FlakeColor x lobe share
  - diffuse light    B = PaintColor x (1 - FlakeCoverage) x (1 - what the base highlight takes) + FlakeCoverage x
                         FlakeColor x diffuse share
  - FH2 draws lerp(base, flake, FlakeAmount), so only the products matter: FlakeAmount is FH6's coverage, moved
    only as far as keeps PaintColor at 1 or less and the base at FH2's 0.75 cap or less; then
    PaintColor = S / (FlakeAmount x 0.92) and UniqueBaseColor = B / (1 - FlakeAmount).
  - A paint with next to no base highlight (S under SOLID_BELOW) is written as FH2's own solids are: PaintColor the
    diffuse colour, no flake, no switch.
  - clear coat: gloss from ClearCoatRoughness by the same table, weight ClearCoatCoverage^3.5. FH6's matt paints
    are a coat of roughness 0.27, which gives gloss 0.34: FH2's own matte paints use 0.305.
  - the sparkle: FH6's flake pictures stretch the base highlight per flake, fading out between base roughness 0.5
    and 0.75; FH2's flake normal map does it by FlakeNormalIntensity (FH2's default 0.65 x GlitterIntensity, faded
    the same way).

Not carried: the colour flop (FH2's shader has no view-dependent colour: the facing colours are used; 6 library
paints), the clear coat's tint (no library paint sets one), the orange peel.
"""
import os
import re
import struct
import zlib

import fh5_colours as f5
import fh6_badges as fb
import fh6_colours as fcol
import fh6_model as fm

SHADER = 'car_automotive_paint'
P6 = dict(fcol.FH6_PAINT_PARAMS)
P6.update({'GlitterIntensity_floatVal': zlib.crc32(b'GlitterIntensity_floatVal') & 0xffffffff,
           'UniqueLiverySwitchBool': zlib.crc32(b'UniqueLiverySwitchBool') & 0xffffffff,
           'UserColorOverrideBool': zlib.crc32(b'UserColorOverrideBool') & 0xffffffff,
           'MaskedLiveryBool': zlib.crc32(b'MaskedLiveryBool') & 0xffffffff,
           'BypassSFX_SurfaceFX_Standard_PG_Value': zlib.crc32(b'BypassSFX_SurfaceFX_Standard_PG_Value') & 0xffffffff})
P2 = dict(fcol.FH2_PAINT_PARAMS)
P2['PaintFinishColorParam'] = 0x3fa9f5c9
# the shader's own values where a paint sets none (its shaderbin's defaults)
DEFAULTS = {'PaintColorColorParam': (0.212, 0.212, 0.212), 'FlakeColorColorParam': (0.738, 0.738, 0.738),
            'FlakeCoverage_floatVal': 0.75, 'FlakeRoughness_floatVal': 0.4, 'ClearCoatRoughness_floatVal': 0.0,
            'ClearCoatCoverage_floatVal': 1.0, 'GlitterIntensity_floatVal': 1.0}
FLAKE_F0 = (0.9132, 0.9215, 0.9245)  # FH2's PaintFlakeF0Vector4, which no library paint changes
BASE_CAP = 0.75                      # FH2's shader caps the diffuse albedo here
SOLID_BELOW = 0.004                  # a base highlight weaker than this is left out: an FH2 solid
SOLID_SCALE = 0.95
FH2_SPARKLE = 0.65                   # FH2's default FlakeNormalIntensity
TEMPLATE = 'carcolors/matadorred.materialbin'

# FH6 roughness: FH2 gloss, share as FH2's lobe, share as diffuse (paintfit.py, lobe-table.txt)
LOBE = ((0.00, 1.0000, 1.0000, 0.0000), (0.05, 1.0000, 1.0000, 0.0000), (0.10, 0.8249, 0.9600, 0.0000),
        (0.14, 0.6029, 0.9379, 0.0408), (0.20, 0.4624, 0.9339, 0.0406), (0.25, 0.3680, 0.9183, 0.0399),
        (0.30, 0.3107, 0.8592, 0.0781), (0.35, 0.2550, 0.8360, 0.0760), (0.40, 0.2075, 0.7723, 0.1103),
        (0.45, 0.1762, 0.7081, 0.1416), (0.50, 0.1393, 0.6442, 0.1695), (0.55, 0.1158, 0.5491, 0.2261),
        (0.60, 0.0846, 0.4895, 0.2447), (0.65, 0.0648, 0.4034, 0.2881), (0.70, 0.0500, 0.3237, 0.3237),
        (0.75, 0.0400, 0.2261, 0.3768), (0.80, 0.0300, 0.1628, 0.3954), (0.85, 0.0200, 0.0857, 0.4286),
        (0.90, 0.0100, 0.0393, 0.4324), (0.95, 0.0000, 0.0000, 0.4309), (1.00, 0.0000, 0.0000, 0.3921))


def enabled():
    return os.environ.get('FH2_FH6_PAINT', '1').strip() != '0'


def lobe(r):
    """(FH2 gloss, lobe share, diffuse share) for an FH6 roughness."""
    r = min(max(float(r), 0.0), 1.0)
    for (r0, *a), (r1, *b) in zip(LOBE, LOBE[1:]):
        if r <= r1:
            t = (r - r0) / (r1 - r0)
            return tuple(x + (y - x) * t for x, y in zip(a, b))
    return LOBE[-1][1:]


def capped(rgb):
    """A diffuse colour with its brightest channel at FH2's cap or less, the hue kept (the shader would clip the one
    channel and turn an orange yellow)."""
    top = max(rgb)
    return [x * BASE_CAP / top for x in rgb] if top > BASE_CAP else list(rgb)


def fh6_values(recs):
    """An FH6 paint's own numbers from its records ({hash: (type, value)}), the shader's where it sets none; None
    for a paint this can't carry (one that reads a picture, or takes the player's colour)."""
    def get(name):
        r = recs.get(P6[name])
        return r[1] if r else None
    for name in ('UniqueLiverySwitchBool', 'UserColorOverrideBool', 'MaskedLiveryBool'):
        if get(name):
            return None
    if any(not isinstance(v, (int, float, tuple, list)) for _, v in recs.values()):
        return None  # a picture of its own
    out = {}
    for name, default in DEFAULTS.items():
        v = get(name)
        if isinstance(default, tuple):
            out[name] = tuple(float(x) for x in v[:3]) if isinstance(v, (tuple, list)) and len(v) >= 3 else default
        else:
            out[name] = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else default
    out['flop'] = bool(get('ColorFlopSwitchBool'))
    out['bypass'] = bool(get('BypassSFX_SurfaceFX_Standard_PG_Value'))
    return out


def fh2_values(v):
    """FH2's paint numbers for FH6's (fh6_values()): a dict of FH2 parameter names, plus 'kind' and 'said'."""
    paint, flake = v['PaintColorColorParam'], v['FlakeColorColorParam']
    c = min(max(v['FlakeCoverage_floatVal'], 0.0), 1.0)
    cover = min(max(v['ClearCoatCoverage_floatVal'], 0.0), 1.0)
    coat_r = v['ClearCoatRoughness_floatVal']
    if not v['bypass']:  # the shader's own remap on a clean car
        coat_r = ((1 + (coat_r - 1) * cover) ** 4 + (0.1 * (1 - cover)) ** 4) ** 0.25
        cover = cover ** 3.5
    coat_gloss = lobe(coat_r)[0]
    base_r = max(v['FlakeRoughness_floatVal'], coat_r)
    gloss, share, wide = lobe(base_r)
    al = base_r * base_r
    energy = 1 + 1.00191 * al ** 3 - 1.70696 * al ** 2  # the shader's own fit of what the base highlight reflects
    f0 = [c * x for x in flake]
    s = [x * share for x in f0]
    b = [p * (1 - c) * (1 - x * energy) + x * wide for p, x in zip(paint, f0)]
    out = {'PaintFinishColorParam': (coat_gloss, cover, 1.0, 0.0), 'PaintType_floatVal': 1.0}
    if max(s) < SOLID_BELOW:
        b = capped(b)
        scale = SOLID_SCALE  # FH2's own solids sit near 0.95
        colour = [min(x / scale, 1.0) for x in b]
        out.update({'kind': 'solid', 'PaintColorColorParam': tuple(colour) + (1.0,), 'BaseCoatScalar_floatVal': scale,
                    'FlakeAmount_floatVal': 0.0, 'FlakeGloss_floatVal': gloss, 'UniqueBaseColorSwitchBool': 0,
                    'FlakeNormalIntensity_floatVal': 0.2})
    else:
        lo = max(x / f for x, f in zip(s, FLAKE_F0))  # PaintColor stays at 1 or less
        hi = 1 - max(b) / BASE_CAP                    # the base stays at the cap or less
        if lo <= hi:
            amount = min(max(c, lo), hi)
        else:  # more light than FH2's two layers hold: share the loss
            amount = lo / (lo + 1 - hi)
        amount = min(max(amount, 0.01), 0.99)
        fade = min(max((0.75 - base_r) / 0.25, 0.0), 1.0)
        out.update({'kind': 'two-colour',
                    'PaintColorColorParam': tuple(min(x / (amount * f), 1.0) for x, f in zip(s, FLAKE_F0)) + (1.0,),
                    'UniqueBaseColorColorParam': tuple(capped([x / (1 - amount) for x in b])) + (1.0,),
                    'UniqueBaseColorSwitchBool': 1, 'BaseCoatScalar_floatVal': 1.0, 'FlakeAmount_floatVal': amount,
                    'FlakeGloss_floatVal': gloss,
                    'FlakeNormalIntensity_floatVal': FH2_SPARKLE * v['GlitterIntensity_floatVal'] * fade})
    out['said'] = (f'{out["kind"]}: diffuse {b[0]:.3f},{b[1]:.3f},{b[2]:.3f}, flake {s[0]:.3f},{s[1]:.3f},{s[2]:.3f}'
                   f' at gloss {gloss:.2f}, coat gloss {coat_gloss:.2f} x {cover:.2f}'
                   + (' (its colour flop is left out)' if v['flop'] else ''))
    return out


ORDER = ('UniqueBaseColorColorParam', 'UniqueBaseColorSwitchBool', 'FlakeGloss_floatVal', 'FlakeAmount_floatVal',
         'BaseCoatScalar_floatVal', 'PaintColorColorParam', 'PaintType_floatVal', 'FlakeNormalIntensity_floatVal',
         'PaintFinishColorParam')


def fh2_material(template, values):
    """An FH2 carpaint_standard materialbin with `values` (fh2_values()), on a stock paint's file (`template`)."""
    records = []
    for name in ORDER:
        if name not in values:
            continue
        x = values[name]
        if isinstance(x, tuple):
            records.append((P2[name], 1, struct.pack('<4f', *x)))
        elif name.endswith('Bool'):
            records.append((P2[name], 3, struct.pack('<i', int(x))))
        else:
            records.append((P2[name], 2, struct.pack('<f', float(x))))
    _, blobs = fm.read_bundle(template)
    next(b for b in blobs if b['tag'] == 'MTPR')['data'] = f5.build_mtpr(records)
    return fm.write_bundle(blobs)


def wheel_options(cfg, mats, local, over=None):
    """--finish <the MatI's key>=<FH2 parameter>=<numbers>;... for each MatI on FH6's wheel paint
    (_fmnext/wheel/..., car_automotive_paint): FH6's own base, flake and clear coat as FH2's wheel paint takes them
    (it is carpaint_standard, the body paint's shader), for fh6_model.carry_colour(). Before, a wheel paint had FH6's
    colour as one colour on FH2's mid-grey wheel paint: a gloss black rim, a satin gunmetal and a matt bronze all had
    that paint's flake and coat. 42 of 57 rebuilt FH6 cars have such a rim (2026-12-15). A MatI a factory colour
    repaints (its zone, `over`) keeps the old rule: only the colour is known there."""
    if not enabled() or cfg.get('game') or os.environ.get('FH2_FH6_WHEELPAINT', '1').strip() == '0':
        return []  # FH2_FH6_WHEELPAINT=0: the body's paints only (for a before and after)
    out, seen = [], set()
    for name, path, data in mats:
        if not path.startswith('_fmnext/wheel/') or (over or {}).get(name):
            continue
        key = fm.mati_key(data)
        if key in seen:
            continue
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(fh6_of(cfg), path)
            if shader != SHADER:
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            recs = {**lib, **{h: (k, x) for h, k, x in fb.fh6_mtpr(mtpr)}}
            v = fh6_values({h: r for h, r in recs.items() if isinstance(r[1], (int, float, tuple, list))})
            if not v:
                continue
            values = fh2_values(v)
        except Exception:  # noqa: BLE001 - a MatI or material not as expected: the wheel keeps the old rule
            continue
        parts = []
        for n in ORDER:
            if n in values:
                x = values[n]
                parts.append(n + '=' + (','.join(f'{float(y):.5g}' for y in x) if isinstance(x, tuple) else f'{float(x):.5g}'))
        out += ['--finish', f'{key:08x}=' + ';'.join(parts)]
    return out


def fh6_of(cfg):
    return cfg['fh6']


def maker(fh6, car_folder, read_fh2_library, report):
    """own(fh6_path) -> an FH2 paint's bytes with the FH6 paint's own values, or None (fh6_colours.local_paint_map
    then goes on by its own rule). fh6: the game's Content folder; car_folder: the unpacked FH6 car, for a paint
    the car keeps in its own zip."""
    seen = {}

    def records(path):
        p = path.replace('\\', '/')
        low = p.lower()
        if '/_library/materials/' in low:
            return fb._fh6_material(fh6, low.split('/_library/materials/', 1)[1])
        i = low.find('/media/cars/')
        rest = p[i + len('/media/cars/'):] if i >= 0 else ''
        if '/' not in rest:
            return None, {}
        f = os.path.join(car_folder, *rest.split('/', 1)[1].split('/'))
        if not os.path.isfile(f):
            return None, {}
        blobs = {b['tag']: b for b in fm.read_bundle(open(f, 'rb').read())[1]}
        m = re.search(rb'shaders\\([A-Za-z0-9_]+)\\', blobs['MATL']['data'])
        return (m.group(1).decode() if m else None), {h: (k, x) for h, k, x in fb.fh6_mtpr(blobs['MTPR']['data'])}

    def own(path):
        key = path.replace('\\', '/').lower()
        if key not in seen:
            seen[key] = None
            stem = key.split('/')[-1].replace('.materialbin', '')
            try:
                shader, recs = records(path)
                v = fh6_values(recs) if shader == SHADER else None
                if v:
                    values = fh2_values(v)
                    seen[key] = fh2_material(read_fh2_library(TEMPLATE), values)
                    report.append(f'{stem}: FH6\'s own paint, {values["said"]}')
            except (OSError, KeyError, ValueError, IndexError, struct.error, StopIteration) as e:
                report.append(f'{stem}: FH6\'s own values could not be read ({type(e).__name__}: {e}); the old rule')
        return seen[key]
    return own
