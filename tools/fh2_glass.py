"""FH6's glass on FH2's glass shaders (2026-12-14; on since 2026-12-15, FH2_FH6_GLASS=0 turns it off).

Both games draw glass the same way: a colour added over the scene and a multiplier of what is behind it. Read from
both games' shaders (matview/work/port/glass/fh6-glass-shader.md and fh2-glass-shader.md):

  FH6  car_window, car_glass    passes (1 - F)^2 (1 - Opacity) GlassColor, F = 0.06 head on: 0.8836 (1 - Opacity) GlassColor
       car_glass_detailed       passes (1 - Ff)(1 - Fb)(1 - Opacity) GlassColor, F = 0.04 a face: 0.9216 (1 - Opacity) GlassColor
       all three                add Opacity x GlassColor as a matt surface in the light (the lens's own body colour)
  FH2  car_windsheild           passes (1 - F) GlassColor, F = 0.04 head on: 0.96 GlassColor. Nothing else to set
       the lamp glasses         pass (1 - OpacityA)(1 - F) GlassColor, and add OpacityA x GlassColor x
                                OpacityColorMultiply as a matt surface in the light

So FH6's glass colour goes over scaled by what its two faces pass against FH2's one (0.92; 0.96 for the patterned
lenses), FH6's Opacity is FH2's OpacityA, and OpacityColorMultiply is 0.9 (FH6's is 0.94 to 0.96; FH2's own cars go to
0.9). A window has no opacity in FH2, so FH6's (0.005, fixed) is folded into its colour. Before this a window was
FH2's own clear glass whatever FH6's (white: it passes 0.96, where FH6's windscreen passes 0.56, 0.71, 0.70 and its
side windows 0.33, 0.43, 0.43), and a red or amber lens was FH2's gls_red or gls_amber's own colour.

What stays FH2's: how much the glass reflects (4 % head on against FH6's 6 %; no FH2 shader lets a material set it),
the inside copies of the windows (FH2's shaders for them have a fixed tint of their own, near FH6's weakened one), and
the patterned lenses on FH2's second-set glass (another shader, not read yet).

Lamp lenses stay as they were (seen in game, on the Temerario against FH6 itself: the tail lamps' colour was nearer
FH6's before; all the rest nearer with this). FH6's lenses are often white glass with a fifth of it matt (Opacity
0.2), over others; drawn so on FH2's lamp glass the Temerario's tail lamp light guides came out milky white where
FH6 shows them dark. So only windows, and the other glass of a window's model (its dark edge band, a smoked roof
pane), take FH6's glass: options()'s `windows`.
"""
import os
import zlib


def enabled():
    return os.environ.get('FH2_FH6_GLASS', '1').strip() != '0'


def lamps():
    """Lamp lenses and the cabin's glass too. On with the switch above since 2026-12-15, when the lenses' own colour
    went to FH2's strength (fh6_model.GLASS_HAZE2) and the Temerario's tail lamps matched FH6's photographs in sun and
    in shade; FH2_FH6_GLASS_LAMPS=0 leaves lamp glass as FH2 has it."""
    return os.environ.get('FH2_FH6_GLASS_LAMPS', '1').strip() != '0'


def _crc(name):
    return zlib.crc32(name.encode()) & 0xffffffff


COLOUR6, OPACITY6 = _crc('GlassColorColorParam'), _crc('Opacity_floatVal')
# car_glass_detailed's second opacity, on its pattern's facets (the first is on its flats), and its switch
OPACITY_B6, DUAL6 = _crc('OpacityB_floatVal'), _crc('DualOpacityOnOffBool')
assert OPACITY_B6 == 0x2939018e and DUAL6 == 0x43bea46c
assert COLOUR6 == 0x1925d9bf and OPACITY6 == 0x07c3f168
# what FH6's shader passes head on with white glass and no opacity; and the opacity a window has (fixed in its shader)
# car_glass_detailed's pattern (its back face's normal picture) and what turns its slope into the share of OpacityB
PATTERN6, DEPTH6, BENT6 = _crc('BackNormal_Texture'), _crc('BackNormal_Intensity_floatVal'), _crc('BentAngleVector3')
MASK_MIN6, MASK_MAX6 = _crc('DualOpacityMaskMin_floatVal'), _crc('DualOpacityMaskMax_floatVal')
assert PATTERN6 == 0x8811ecc1 and DEPTH6 == 0x84949bfa and BENT6 == 0x7275a495
_FACETS = {}


def facet_share(cfg, eff):
    """How much of a patterned lens takes its second opacity, as FH6's shader has it: at each point of the pattern
    mask = saturate(max(|x|, |y|) of its normal x (the bent angle's three numbers added) x the pattern's depth),
    and the share is saturate((mask - min) / (max - min)); the mean of that over the picture. 0.5 where the picture
    can't be read (a car's own, not the library's)."""
    pic = eff.get(PATTERN6, (6, ''))[1]
    leaf = pic.replace('\\', '/').split('/')[-1].lower() if isinstance(pic, str) else ''
    bent = eff.get(BENT6, (12, (1.0, 1.0, 0.0)))[1]
    gain = float(sum(bent[:3])) * float(eff.get(DEPTH6, (2, 1.0))[1])
    lo, hi = float(eff.get(MASK_MIN6, (2, 0.0))[1]), float(eff.get(MASK_MAX6, (2, 1.0))[1])
    key = (leaf, round(gain, 4), round(lo, 4), round(hi, 4))
    if key not in _FACETS:
        try:
            import numpy as np
            import swatchbin as sb
            import fh6_car as fc
            im = np.asarray(sb.decode_fh6_image(fc.fh6_library_texture(cfg, leaf)).convert('RGBA'), np.float64)
            x, y = im[..., 0] / 127.5 - 1, im[..., 1] / 127.5 - 1
            mask = np.clip(np.maximum(np.abs(x), np.abs(y)) * gain, 0, 1)
            _FACETS[key] = float(np.clip((mask - lo) / max(hi - lo, 1e-6), 0, 1).mean())
        except Exception:  # noqa: BLE001 - a picture the library hasn't got, or one that can't be read
            _FACETS[key] = 0.5
    return _FACETS[key]


THROUGH6 = {'car_glass': 0.8836, 'car_window': 0.8836, 'car_window_limotint': 0.8836, 'car_glass_detailed': 0.9216}
WINDOW_OPACITY6 = 0.005


def options(cfg, mats, local, windows=()):
    """--glass <the MatI's key>=<r>,<g>,<b>|<opacity>|<what its faces pass> for each MatI on one of FH6's glass
    shaders: its colour and opacity as FH6 has them (the MatI's, else its material's, else the shader's default), for
    fh6_model.carry_glass() to set on the stand-in. `windows`: the keys of the MatIs of FH6's window models; a MatI
    on car_glass or car_glass_detailed that isn't one of them is a lamp's or the cabin's, and is left."""
    if not enabled() or cfg.get('game'):
        return []
    import fh6_badges as fb
    import fh6_model as fm
    out, seen = [], set()
    for name, path, data in mats:
        key = fm.mati_key(data)
        if key in seen:
            continue
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(cfg['fh6'], path)
            if shader not in THROUGH6 or not (shader.startswith('car_window') or key in windows or lamps()):
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}
            c = [float(x) for x in eff[COLOUR6][1][:3]]
            op = WINDOW_OPACITY6 if shader.startswith('car_window') else float(eff.get(OPACITY6, (2, 0.005))[1])
            dual = shader == 'car_glass_detailed' and eff.get(DUAL6, (3, 0))[1]
            if dual:
                # FH2's lens takes its two opacities by a picture of its own; FH6's by its pattern's slope, far finer
                # than a pixel on most lenses (tiled 100 to 200 times): the lens gets their mean as FH6 weighs them
                share = facet_share(cfg, eff)
                op = op + (float(eff.get(OPACITY_B6, (2, 0.05))[1]) - op) * share
            op_b = op
        except Exception:  # noqa: BLE001 - a MatI or material not as expected: the part keeps its stand-in's glass
            continue
        out += ['--glass', f'{key:08x}={c[0]:.5g},{c[1]:.5g},{c[2]:.5g}|{min(max(op, 0.0), 1.0):.4g}|{THROUGH6[shader]}|{min(max(op_b, 0.0), 1.0):.4g}']
    return out
