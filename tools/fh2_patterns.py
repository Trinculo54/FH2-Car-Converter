"""FH6's surface patterns on FH2's own shaders: the grain, the gloss picture, the tiling and the strength each FH6
part has, set on its FH2 stand-in.

Why (2026-12-14, from both games' compiled shaders and 63,036 MatIs of 122 FH6 cars): FH6's car_standard (61 % of
a car's parts: plastic, rubber, leather, painted metal, metals) and car_standard_fabric draw a part from library
pictures and numbers alone, never a picture of the car's own:

    Normal_Texture         a tiling grain (smooth, fine, die cast, brushed metal, a leather's)
    RoughMetalAO_Texture   red: roughness; green: metal; blue: the grain's own fine shading
    U_Tiling, V_Tiling     how often they repeat over the second UV set (TEXCOORD1, 2.0 UV a metre in both games)
    Normal_Intensity       the grain's strength
    Roughness_Shift        s > 0: lerp(red, 1, s); s < 0: red x (1 + s)   (not red + s)

FH2's plastic and metal shaders on the second UV set (ch2diffnormglossalphaemissive, its interior twin and the
m_ch2normgloss ones) take the same: NormalTexture behind CH2NormalMapSwitchBool, uTile and vTile, NormalHeightScale,
and GlossTexture's red blending GlossB (0) to GlossA (1) behind CH2GlossMaskSwitchBool. A stand-in is a stock FH2
material with its own grain or none (FH2's black plastics have the switch off: no grain at all), so a converted
part had FH2's grain at FH2's size. Here each such MatI is given FH6's:

  - its normal picture made FH2's (the lens patterns' way: FH6's BC5 blocks under a stock header), in the car's
    Textures/Patterns; one that is flat (FH6's flat_texture_nrml and the like) switches the grain off;
  - its roughness as a gloss picture: 1 at the picture's smoothest, 0 at its roughest, and GlossA and GlossB FH2's
    gloss for those two roughnesses with the part's shift (fh6_car.fh2_gloss()). One picture serves every shift;
    between the ends the blend is straight in roughness where FH2's gloss isn't quite, which over a grain's narrow
    range (a leather's 0.42 to 0.61) is under 0.01 of gloss. An even roughness picture gives one gloss and no picture;
  - its tiling and strength as they are.

Left: a part on the first UV set (UVChoice), a turn that isn't a quarter turn (UV_Orientation: quarter turns are
made as turned pictures, as the reflectors' are), the fine shading (blue: FH2's AOTexture could take it; on leather
it changed nothing that could be seen), and the base colour picture's own pattern (FH2's shader has no colour
picture; the colour carried is its mean, fh6_car.surface_options()).

On since 2026-12-15 (FH2_FH6_PATTERNS=0 turns it off); no car with it has been seen in game yet."""
import os
import re
import uuid
import zlib


def enabled():
    return os.environ.get('FH2_FH6_PATTERNS', '1').strip() != '0'


def _crc(name):
    return zlib.crc32(name.encode()) & 0xffffffff


NORMAL6, RMAO6 = _crc('Normal_Texture'), _crc('RoughMetalAO_Texture')
U6, V6, STRENGTH6 = _crc('U_Tiling_floatVal'), _crc('V_Tiling_floatVal'), _crc('Normal_Intensity_floatVal')
SHIFT6, TURN6, FIRST_SET6 = _crc('Roughness_Shift_floatVal'), _crc('UV_Orientation_floatVal'), _crc('UVChoice_OnCh1_OffCh2Bool')
OWN_TILE6, OWN_TILE_ON6 = _crc('NormalTilingOverrideVector2'), _crc('OverrideNormalTiling_Value')
assert RMAO6 == 0x8d9c56ef and SHIFT6 == 0x4e282123
FLAT_SLOPE = 0.012   # a normal picture whose vectors all lie this near straight up is flat (3 of 255)
EVEN_ROUGH = 0.03    # a roughness picture whose range is under this is even: one gloss, no picture
EVEN_GLOSS = 0.02    # ... and so is one whose two ends are this near in FH2's gloss
_INFO = {}


def _leaf(path):
    p = path.replace('\\', '/').lower()
    return p.split('/')[-1] if '/_library/' in p else None


def _info(cfg, leaf, kind):
    """What a library picture is, from a small mip: a normal's {'flat'}, a roughness picture's {'lo', 'hi', 'mean'}
    (red's 0.5th and 99.5th hundredths and its mean); None where it can't be read."""
    import numpy as np
    import swatchbin as sb
    import fh6_car as fc
    key = (cfg['fh6'], leaf, kind)
    if key not in _INFO:
        _INFO[key] = None
        try:
            sw = fc.fh6_library_texture(cfg, leaf)
            hd = sb.fh6_header(sw)
            mip = max(0, min(hd['mips'] - 1, max(hd['w'], hd['h']).bit_length() - 8))  # about 128 across
            a = np.asarray(sb.decode_fh6_image(sw, mip).convert('RGBA'), np.float64) / 255
            if kind == 'normal':
                _INFO[key] = {'flat': bool(np.abs(a[..., :2] * 2 - 1).max() < FLAT_SLOPE + 1 / 127)}
            else:
                r = a[..., 0]
                _INFO[key] = {'lo': float(np.percentile(r, 0.5)), 'hi': float(np.percentile(r, 99.5)), 'mean': float(r.mean())}
        except Exception:  # noqa: BLE001 - a picture this can't read: the part keeps its stand-in's
            pass
    return _INFO[key]


def _item(made, media, base, leaf, kind, turn, extra=None):
    """The plan for one picture made into the pack (made: {key: plan}, one for the car)."""
    key = f'{kind}|{leaf}|{turn}'
    if key not in made:
        word = re.sub(r'_(?:nrml|normal|rmao)_(?:[a-z0-9]{7}|[0-9a-f-]{36})\.swatchbin$', '', leaf)
        clean = re.sub(r'[^A-Za-z0-9_]', '_', word.replace('.swatchbin', '')) + (f'_T{turn}' if turn else '')
        g = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-pattern/{media}/{key}'.lower())
        ent = f'Textures/Patterns/Swatches/{base}_{clean}_{kind.upper()}_{g}.swatchbin'
        made[key] = {'pic': leaf, 'kind': kind, 'turn': int(turn), 'entry': ent, 'guid': str(g),
                     'path': 'Game:\\Media\\cars\\' + base.lower() + '\\' + ent.lower().replace('/', '\\'), **(extra or {})}
    return made[key]


def shifted(rough, shift):
    """FH6's roughness with a part's shift, as its shader has it."""
    return rough + (1.0 - rough) * shift if shift > 0 else rough * (1.0 + shift)


def options(cfg, mats, local, made, car, notes=None):
    """--pattern <the MatI's key>=<normal picture|flat|->|<gloss picture|->|<u>,<v>|<strength>|<GlossA|->,<GlossB|->
    for each MatI FH6 draws from a tiling pattern (see above), for fh6_model.py to set on the stand-in. `made`: the
    car's pictures to make (write()), as the parts meet them; `car`: (its media name, its base car's)."""
    if not enabled():
        return []
    import fh6_badges as fb
    import fh6_car as fc
    import fh6_model as fm
    out, seen = [], set()
    for name, path, data in mats:
        key = fm.mati_key(data)
        if key in seen or not path.startswith('_fmnext/') or fc.is_stitch6(path) or any(w in '/' + path for w in fc.SURFACE_OUT):
            continue
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(cfg['fh6'], path)
            if shader not in fc.SURFACE_SHADERS:
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}
        except Exception:  # noqa: BLE001 - a MatI or material not as expected: the part keeps its stand-in's pattern
            continue

        def num(h, default):
            v = eff.get(h, (2, default))[1]
            return float(v[0] if isinstance(v, (tuple, list)) else v)
        if num(FIRST_SET6, 0.0):
            continue  # over the first UV set: FH2's shaders here read the second
        u, v, strength, shift, turn = num(U6, 3.0), num(V6, 3.0), num(STRENGTH6, 1.0), num(SHIFT6, 0.0), num(TURN6, 0.0)
        if num(OWN_TILE_ON6, 0.0) and OWN_TILE6 in eff:
            u, v = (float(x) for x in eff[OWN_TILE6][1][:2])
        quarter = int(round(turn)) % 360 if abs(turn - round(turn)) < 1e-3 and int(round(turn)) % 90 == 0 else 0
        if turn and not quarter and int(round(turn)) % 360 and notes is not None:
            note = f'a pattern FH6 turns {turn:g} degrees ({name}): drawn unturned'
            if note not in notes:
                notes.append(note)
        if quarter in (90, 270):
            u, v = v, u
        nleaf = _leaf(eff[NORMAL6][1]) if NORMAL6 in eff and isinstance(eff[NORMAL6][1], str) else None
        rleaf = _leaf(eff[RMAO6][1]) if RMAO6 in eff and isinstance(eff[RMAO6][1], str) else None
        ninfo = _info(cfg, nleaf, 'normal') if nleaf else None
        rinfo = _info(cfg, rleaf, 'rmao') if rleaf else None
        normal = '-'
        if ninfo:
            normal = 'flat' if ninfo['flat'] or strength <= 0 else _item(made, car[0], car[1], nleaf, 'nrml', quarter)['path']
        gloss, ga, gb = '-', '-', '-'
        if rinfo and not (fc.PLACEHOLDER_RMAO6 in rleaf and not shift):
            lo, hi = fc.fh2_gloss(shifted(rinfo['hi'], shift)), fc.fh2_gloss(shifted(rinfo['lo'], shift))
            if rinfo['hi'] - rinfo['lo'] < EVEN_ROUGH or hi - lo < EVEN_GLOSS:
                ga = f'{fc.fh2_gloss(shifted(rinfo["mean"], shift)):.4f}'
            else:
                ga, gb = f'{hi:.4f}', f'{lo:.4f}'
                gloss = _item(made, car[0], car[1], rleaf, 'glos', quarter, {'lo': rinfo['lo'], 'hi': rinfo['hi']})['path']
        if normal == '-' and ga == '-':
            continue
        out += ['--pattern', f'{key:08x}={normal}|{gloss}|{u:.4g},{v:.4g}|{strength:.4g}|{ga},{gb}']
    return out


def lamps():
    """Unless FH2_FH6_LAMPS=0: a lamp's inner parts look by day as FH6's do. FH6's emitter (car_standard_emissive) is a
    cut-down car_standard: most are a bright satin metal (F0 about 0.78, roughness 0.24), 29 % move the roughness,
    43 % have a pattern (ridges, squares, circles). FH2's lamp stand-in is a mirror chrome (F0 0.91, gloss 0.9) with
    the template's pattern or none, whatever the FH6 part is (2,145 MatIs on 119 cars; read 2026-12-15:
    matview\\work\\port\\emissive, mapping.md section 2)."""
    return os.environ.get('FH2_FH6_LAMPS', '1').strip() != '0'


LAMP_SHADER6 = 'car_standard_emissive'
BASE6, TINT6, TINT_X6 = _crc('BaseColorAlpha_Texture'), _crc('BaseColor_TintColorParam'), _crc('BaseColor_TintMultiplier_floatVal')


def _means(cfg, leaf):
    """A library picture's mean red, green, blue (0 to 1, as stored) from a small mip, or None."""
    import numpy as np
    import swatchbin as sb
    import fh6_car as fc
    key = (cfg['fh6'], leaf, 'means')
    if key not in _INFO:
        _INFO[key] = None
        try:
            sw = fc.fh6_library_texture(cfg, leaf)
            hd = sb.fh6_header(sw)
            mip = max(0, min(hd['mips'] - 1, max(hd['w'], hd['h']).bit_length() - 8))
            a = np.asarray(sb.decode_fh6_image(sw, mip).convert('RGBA'), np.float64)[..., :3] / 255
            _INFO[key] = tuple(float(x) for x in a.reshape(-1, 3).mean(0))
        except Exception:  # noqa: BLE001
            pass
    return _INFO[key]


def lamp_options(cfg, mats, local, made, car):
    """--lampface <the MatI's key>=<normal picture|flat|->|<u>,<v>|<strength>|<gloss>|<F0 r>,<g>,<b> for each FH6
    lamp emitter MatI that is a metal: what fh6_model.lamp_face() sets on its FH2 lamp MatI."""
    if not lamps() or cfg.get('game'):
        return []
    import fh6_badges as fb
    import fh6_car as fc
    import fh6_model as fm
    out, seen = [], set()
    for name, path, data in mats:
        key = fm.mati_key(data)
        if key in seen or 'gaugeface' in path:
            continue
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(cfg['fh6'], path)
            if shader != LAMP_SHADER6:
                continue
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}

            def num(h, default):
                v = eff.get(h, (2, default))[1]
                return float(v[0] if isinstance(v, (tuple, list)) else v)

            def leaf(h):
                return _leaf(eff[h][1]) if h in eff and isinstance(eff[h][1], str) else None
            rm = _means(cfg, leaf(RMAO6)) if leaf(RMAO6) else None
            if not rm or rm[1] < 0.5:
                continue  # a picture of the car's own, or a plastic: FH2's lamp stand-in is a metal; left as it is
            shift = num(SHIFT6, 0.0)
            rough = rm[0] + (1 - rm[0]) * shift if shift > 0 else rm[0] * (1 + shift)
            gloss = fc.fh2_gloss(min(max(rough, 0.0), 1.0))
            base = _means(cfg, leaf(BASE6)) if leaf(BASE6) else None
            base = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in (base or (0.5, 0.5, 0.5))]
            tint = eff.get(TINT6, (1, (1.0, 1.0, 1.0, 1.0)))[1]
            mult = num(TINT_X6, 1.0)
            f0 = [0.04 + (min(max(base[i] * float(tint[i]) * mult, 0.0), 1.0) - 0.04) * rm[1] for i in range(3)]
            normal, u, v, strength = '-', 1.0, 1.0, num(STRENGTH6, 1.0)
            if num(FIRST_SET6, 0.0):  # its pattern on the first UV set, where FH2's lamp metal reads its own
                u, v = num(U6, 3.0), num(V6, 3.0)
                if num(OWN_TILE_ON6, 0.0) and OWN_TILE6 in eff:
                    u, v = (float(x) for x in eff[OWN_TILE6][1][:2])
                turn = num(TURN6, 0.0)
                quarter = int(round(turn)) % 360 if abs(turn - round(turn)) < 1e-3 and int(round(turn)) % 90 == 0 else 0
                if quarter in (90, 270):
                    u, v = v, u
                nleaf = leaf(NORMAL6)
                ninfo = _info(cfg, nleaf, 'normal') if nleaf else None
                if ninfo:
                    normal = 'flat' if ninfo['flat'] or strength <= 0 else _item(made, car[0], car[1], nleaf, 'nrml', quarter)['path']
        except Exception:  # noqa: BLE001 - a MatI or material not as expected: the lamp keeps its stand-in's look
            continue
        out += ['--lampface', f'{key:08x}={normal}|{u:.4g},{v:.4g}|{abs(strength):.4g}|{gloss:.4f}|{f0[0]:.4f},{f0[1]:.4f},{f0[2]:.4f}']
    return out


def wood():
    """Unless FH2_FH6_WOOD=0: FH6's wood (its grain picture with its tint, its relief, its tiling and its gloss) on FH2's
    wood shader. Without it every FH6 wood is FH2's wood_004 as it stands, whatever the FH6 wood is (48 MatIs on
    22 of 122 cars: dashboards, steering wheels, consoles). FH6's wood has no lacquer (its coat's mask is 0 or
    0.2): a plain 4 % highlight as wide as its roughness. FH2's wood shader has a coat that can't be turned off,
    so the coat is made that one highlight and the layer under it given none (read 2026-12-15:
    matview\\work\\port\\label, mapping.md 2.5). Wood on the second UV set only (wood.materialbin)."""
    return os.environ.get('FH2_FH6_WOOD', '1').strip() != '0'


def wood_options(cfg, mats, local, made, car):
    """--wood <the MatI's key>=<colour picture>|<normal picture|flat|->|<u>,<v>|<strength>|<gloss> for each FH6
    wood MatI: what fh6_model.carry_wood() sets on its stand-in."""
    if not wood() or cfg.get('game'):
        return []
    import fh6_badges as fb
    import fh6_car as fc
    import fh6_model as fm
    out, seen = [], set()
    for name, path, data in mats:
        key = fm.mati_key(data)
        if key in seen or not path.endswith('_fmnext/wood/wood.materialbin'):
            continue
        seen.add(key)
        try:
            shader, lib = (local[path][0], local[path][1]) if local and path in local else fb._fh6_material(cfg['fh6'], path)
            mtpr = next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')
            eff = {**fb._fh6_shader_defaults(cfg['fh6'], shader), **lib, **{h: (k, v) for h, k, v in fb.fh6_mtpr(mtpr)}}

            def num(h, default):
                v = eff.get(h, (2, default))[1]
                return float(v[0] if isinstance(v, (tuple, list)) else v)

            def leaf(h):
                return _leaf(eff[h][1]) if h in eff and isinstance(eff[h][1], str) else None
            bleaf, rm = leaf(BASE6), (_means(cfg, leaf(RMAO6)) if leaf(RMAO6) else None)
            if not bleaf or _means(cfg, bleaf) is None or num(FIRST_SET6, 0.0) or num(TURN6, 0.0):
                continue  # a picture of the car's own, the first UV set or a turned grain: FH2's wood as it is
            tint = eff.get(TINT6, (1, (1.0, 1.0, 1.0, 1.0)))[1]
            mult = num(TINT_X6, 1.0)
            tint = tuple(round(min(max(float(tint[i]) * mult, 0.0), 1.0), 4) for i in range(3))
            word = re.sub(r'[^A-Za-z0-9_]', '_', re.sub(r'_(?:basecoloralpha|diff)_.*$', '', bleaf.replace('.swatchbin', '')))
            ikey = f'diff|{bleaf}|{tint}'
            if ikey not in made:
                g = uuid.uuid5(uuid.NAMESPACE_URL, f'fh6-pattern/{car[0]}/{ikey}'.lower())
                ent = f'Textures/Patterns/Swatches/{car[1]}_{word}_DIFF_{g}.swatchbin'
                made[ikey] = {'pic': bleaf, 'kind': 'diff', 'turn': 0, 'entry': ent, 'guid': str(g),
                              'tint': None if min(tint) > 0.98 else tint,
                              'path': 'Game:\\Media\\cars\\' + car[1].lower() + '\\' + ent.lower().replace('/', '\\')}
            shift = num(SHIFT6, 0.0)
            r = rm[0] if rm else 0.5
            rough = r + (1 - r) * shift if shift > 0 else r * (1 + shift)
            gloss = fc.fh2_gloss(min(max(rough, 0.0), 1.0))
            strength = num(STRENGTH6, 1.0)
            nleaf = leaf(NORMAL6)
            ninfo = _info(cfg, nleaf, 'normal') if nleaf else None
            normal = '-'
            if ninfo:
                normal = 'flat' if ninfo['flat'] or strength <= 0 else _item(made, car[0], car[1], nleaf, 'nrml', 0)['path']
            u, v = num(U6, 2.0), num(V6, 2.0)
        except Exception:  # noqa: BLE001 - a MatI or material not as expected: the part keeps FH2's wood
            continue
        out += ['--wood', f'{key:08x}={made[ikey]["path"]}|{normal}|{u:.4g},{v:.4g}|{abs(strength):.4g}|{gloss:.4f}']
    return out


def write(model, items):
    """Makes the plan's pattern pictures into the pack (model: fh6_car.Model). A MatI names them whether or not they
    could be made, so one that can't be is written flat (a normal) or even (a gloss picture). Returns what failed."""
    import struct
    import numpy as np
    from PIL import Image
    import swatchbin as sb
    import fh6_badges as fb
    import fh6_car as fc
    failed, size = [], 0
    if items:
        model.log('> pattern maps: FH6\'s grain and gloss pictures')
    for item in items:
        guid = uuid.UUID(item['guid'])
        if item['kind'] == 'glow':  # a lamp's glow shape (fh2_glow.options()): its light map
            try:
                import fh2_glow
                data, how = fh2_glow.bake(model, item)
            except Exception as e:  # noqa: BLE001 - the MatI names it all the same: a plain white one
                failed.append(f'glow shape {item["pic"]} ({type(e).__name__}: {e}): an even glow in its place')
                data, how = fb.encode_opacity(model.cfg, np.ones((16, 16)), guid)
            sw6 = None
        try:
            if item['kind'] == 'glow':
                raise LookupError
            sw6 = fc.fh6_library_texture(model.cfg, item['pic'])
            hd6 = sb.fh6_header(sw6)
            if item['kind'] == 'diff':  # a wood's grain (wood_options()), FH6's tint baked in
                data, how = fb.convert_basecolor(model.cfg, sw6, guid, item.get('tint'))
            elif item['kind'] == 'nrml':
                data = None
                if item['turn']:
                    # a quarter turn at a time, the vectors turned with the texels (fh6_car.Model.lens_maps() has why)
                    im = np.asarray(sb.decode_fh6_image(sw6).convert('RGBA'), np.float64)
                    x, y = im[..., 0] / 127.5 - 1, im[..., 1] / 127.5 - 1
                    for _ in range(item['turn'] // 90 % 4):
                        x, y = np.rot90(y, -1), np.rot90(-x, -1)
                    px = np.full(x.shape + (4,), 255, np.uint8)
                    for c, val in enumerate((x, y, np.sqrt(np.clip(1 - x * x - y * y, 0, 1)))):
                        px[..., c] = np.clip(np.round((val + 1) * 127.5), 0, 255)
                    tpl, where = fb.lib_template(model.cfg, 'bc5', px.shape[1], px.shape[0], hd6['mips'], False, 'nrml')
                    t = sb.fh2_header(tpl)
                    data, how = (sb.encode_map(Image.fromarray(px, 'RGBA'), tpl[:t['v']] + guid.bytes_le + tpl[t['v'] + 16:], 'bc5'),
                                 f'FH6\'s picture turned {item["turn"]} and made BC5 again ({where}\'s header)')
                elif hd6['fmt'] == 'bc5':
                    try:
                        tpl, where = fb.lib_template(model.cfg, 'bc5', hd6['w'], hd6['h'], hd6['mips'], False, 'nrml')
                        t = sb.fh2_header(tpl)
                        if (t['w'], t['h'], t['mips']) == (hd6['w'], hd6['h'], hd6['mips']):
                            data, how = (sb.fh2_pack(tpl[:t['v']] + guid.bytes_le + tpl[t['v'] + 16:],
                                                     [el for _, _, el in sb.fh6_elements(sw6)]), f'FH6\'s BC5 blocks ({where}\'s header)')
                    except ValueError:
                        pass
                if data is None:
                    data, how = fb.convert_normal(model.cfg, sw6, guid)
            else:
                r = np.asarray(sb.decode_fh6_image(sw6).convert('RGBA'), np.float64)[..., 0] / 255
                mask = np.clip((item['hi'] - r) / max(item['hi'] - item['lo'], 1e-6), 0, 1)
                mask = np.rot90(mask, -(item['turn'] // 90 % 4)) if item['turn'] else mask
                data, how = fb.encode_opacity(model.cfg, np.ascontiguousarray(mask), guid)
                how += f', 1 at roughness {item["lo"]:.3f}, 0 at {item["hi"]:.3f}'
        except LookupError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError, struct.error) as e:
            failed.append(f'pattern {item["pic"]} ({type(e).__name__}: {e}): a flat one in its place')
            data, how = (fb.flat_normal(model.cfg, None, guid) if item['kind'] == 'nrml' else
                         fb.encode_opacity(model.cfg, np.full((64, 64), 0.5), guid))
        try:
            hd = sb._fh2_checked(data)
            if sb.texture_guid(data) != guid.bytes_le:
                raise ValueError('its texture GUID didn\'t take')
            dst = os.path.join(model.out, *item['entry'].split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
            size += len(data)
            model.log(f'    patterns: {item["entry"].split("/")[-1]}: {hd["fmt"]} {hd["w"]}x{hd["h"]}, {hd["mips"]} mips ({how})')
        except (OSError, ValueError, struct.error) as e:
            failed.append(f'pattern {item["pic"]}\'s {item["kind"]} map ({type(e).__name__}: {e})')
    if items:
        model.log(f'    patterns: {len(items)} pictures, {size / 1048576:.1f} MB')
    return failed
