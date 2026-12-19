"""FH6's carbon fibre on FH2's carbon (on since 2026-12-15; FH2_FH6_CARBON=0 turns it off).

Without this every FH6 carbon part is FH2's stock carbonfiber_001 as it stands: one twill at one size under one
gloss coat, whatever the FH6 part set (a satin or matt coat on over half of them, the weave's size on 41 %, a turn
on 26 %, a tint on a fifth: 1,430 MatIs on 95 of 122 cars).

What each game's shader does (read from the compiled shaders, 2026-12-15: matview\\work\\port\\carbon,
fh6-carbon-shader.md, fh2-carbon-shader.md and mapping.md):

  FH6 car_carbonfiber   a near-black base (F0 lerp(0.04, tint, Metalness 0.2), a little diffuse) under a clear coat
                        of roughness ClearCoatRoughness (0 by default: a mirror coat; 0.3 to 0.45 its satins);
                        the weave pictures on TEXCOORD1 x (U_Tiling, V_Tiling), turned by UV_Orientation degrees.
  FH2 clc_metalch2normalch1mask and car_cf_interior
                        a coloured mirror, ColorColorParam x Fresnel(F0Vector4), gloss GlossA, under a coat of
                        weight CarbonClearCoatColorParam.x and gloss .y; the weave on TEXCOORD1 x NormalTiling.

Carried, onto the stand-in FH2's map gives (its own weave picture is kept: FH6's weave is a faint normal that shows
through an anisotropic highlight FH2's shader hasn't got, so FH6's pictures would leave next to no weave):

  - the coat: gloss = FH2's gloss as wide as FH6's roughness (fh6_car.fh2_gloss), weight 1 - (ccR - 0.03)^2, which
    is what FH6's coat returns of the sky face-on (FH2's stock 0.5776 is 58 % of an FH6 mirror coat);
  - the base's gloss: FH2's for max(Roughness, ClearCoatRoughness), FH6's own rule for lights;
  - the weave's size: FH6's tiling x its picture's tows across / the stand-in picture's (3 on carbonfiber_002_nrml),
    so a tow is as wide on the car as FH6's (FH6's default 32 x 4 tows = 128 tows a UV unit; FH2's stock 55 x 3 = 165);
  - a quarter turn (UV_Orientation 90 or 270, 21 % of parts): the twill's diagonal runs the other way. FH2 has no
    turn; a negative U tiling mirrors the picture, which flips the diagonal the same way;
  - the tint: FH6's base returns R = 0.04 (1 - M) + tint of an even sky (F0 plus diffuse). The stand-in's colour is
    scaled by R / R of FH6's default tint, so black carbon stays at FH2's own level and a lighter or coloured weave
    is that much lighter or coloured. Two-colour weaves (8 %) get the mean of their two.

Not carried: FH6's own weave pictures and its anisotropic tow highlight, turns that aren't quarter turns (4 %),
two colours a weave, forged carbon's pattern (FH2 has no such picture: its coat, gloss and tint are still set).
FH6 cars only."""
import os
import zlib


def enabled():
    return os.environ.get('FH2_FH6_CARBON', '1').strip() != '0'


def _crc(name):
    return zlib.crc32(name.encode()) & 0xffffffff


SHADERS6 = ('car_carbonfiber',)
COAT6, ROUGH6 = _crc('ClearCoatRoughness_floatVal'), _crc('Roughness_floatVal')
U6, V6, TURN6 = _crc('U_Tiling_floatVal'), _crc('V_Tiling_floatVal'), _crc('UV_Orientation_floatVal')
TINT_A6, TINT_B6, METAL6 = _crc('WeaveColorTintAColorParam'), _crc('WeaveColorTintBColorParam'), _crc('Metalness_floatVal')
WEAVE6 = _crc('WeaveNormal_Texture')
# tows across each FH6 weave picture (fh6-carbon-shader.md, "The weave pictures"); None: no tows (forged carbon)
TOWS6 = (('twin_twill', 4), ('carbonfiber_001', 2), ('carbonfiber_003', 2), ('froged', None), ('forged', None))
TOWS2 = 3           # across FH2's carbonfiber_002_nrml, the stand-in's picture
DEFAULT_TINT6 = 0.00972


def options(cfg, mats, local):
    """--carbon <the MatI's key>=<coat weight>,<coat gloss>|<base gloss>|<u>,<v> or -|<r>,<g>,<b> for each MatI on
    FH6's carbon shader: what fh6_model.carry_carbon() sets on its stand-in."""
    if not enabled() or cfg.get('game'):
        return []
    import fh6_badges as fb
    import fh6_car as fc
    import fh6_model as fm
    out, seen = [], set()
    for name, path, data in mats:
        key = fm.mati_key(data)
        if key in seen:
            continue
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(cfg['fh6'], path)
            if shader not in SHADERS6:
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}

            def num(h, default):
                v = eff.get(h, (2, default))[1]
                return float(v) if isinstance(v, (int, float)) else default
            ccr, rough = max(num(COAT6, 0.0), 0.0), num(ROUGH6, 0.35)
            coat = (1.0 - max(ccr - 0.03, 0.0) ** 2, fc.fh2_gloss(ccr))
            base = fc.fh2_gloss(max(rough, ccr))
            leaf = str(eff.get(WEAVE6, (6, ''))[1]).replace('\\', '/').split('/')[-1].lower()
            tows = next((t for w, t in TOWS6 if w in leaf), 4)
            turn = num(TURN6, 0.0) % 360.0
            tiling = '-'
            if tows:
                k = tows / TOWS2
                flip = -1.0 if min(abs(turn - 90.0), abs(turn - 270.0)) < 1.0 else 1.0
                tiling = f'{flip * num(U6, 32.0) * k:.5g},{num(V6, 32.0) * k:.5g}'
            m = num(METAL6, 0.2)
            r0 = 0.04 * (1.0 - m) + DEFAULT_TINT6
            tints = [eff.get(h, (1, (DEFAULT_TINT6,) * 3))[1] for h in (TINT_A6, TINT_B6)]
            rel = [(0.04 * (1.0 - m) + (float(tints[0][i]) + float(tints[1][i])) / 2.0) / r0 for i in range(3)]
        except Exception:  # noqa: BLE001 - a MatI or material not as expected: the part keeps FH2's stock carbon
            continue
        out += ['--carbon', f'{key:08x}={coat[0]:.4f},{coat[1]:.4f}|{base:.4f}|{tiling}|{rel[0]:.4f},{rel[1]:.4f},{rel[2]:.4f}']
    return out
