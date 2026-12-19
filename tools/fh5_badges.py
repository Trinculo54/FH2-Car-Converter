"""fh5_badges.py: FH5's own badges on a converted car (docs/forza-horizon-5.md, the material rules): each FH5 badge,
emblem, maker's fabric, sticker and brake emblem MatI made a copy of a stock FH2 MatI on the same shader, with the
badge's own parameters and pictures set over it.

FH5's badges are FH2's kind. A badge is a library material (mfr_badges/, mfr_emblems/, mfr_fabric/, mfr_stickers/,
amw_badges/) on one of FH2's own badge shaders (badge_ch1difnormglossao, badge_clc_diffusemetallerpch1masknorm,
badge_metal_ch1normalglossopacitylocalao, badge_ch1difgloss) or one near them (SHADER2), with its pictures named in
the library file; most MatIs on them set nothing. FH2's library has few of those files, so the material map has no
stand-in for them, and a stand-in would show another maker's picture. Here the FH2 MatI is a stock one of another
badge on that shader (TEMPLATES), and every parameter is set over it where it differs:

  - FH2 has the badge too (badges/<the same file name>, the same shader, one of the same pictures): FH2's own
    numbers and pictures, then whatever the FH5 MatI itself sets.
  - FH2 hasn't: FH5's, from its shader's defaults, its library file and the MatI, in that order.

A library file names only some of its shader's parameters; the rest are the shader's defaults, which are in the
DFPR blob of each game's .shaderbin (Defaults). So the copy takes nothing from the badge it was made of.

FH5 names its parameters as FH2 does, with a _ before Texture and Tiling (DiffuseA_Texture for DiffuseATexture), and
F0aVector4 where FH2's shader has F0aF0Value (NAMES, fh2_hash). Its gloss is on another scale and goes in cubed
(GLOSS); the rest of its numbers go in as they are.

A picture FH2's library has under the same file name is FH2's own (the name carries the texture's GUID). One that is
FH5's shader's default is FH2's shader's default. Any other is FH5's file put into the pack in FH2's layout, block
for block (swatchbin.fh2_pack on a stock FH2 texture of that format, size and mip count; one size down, without FH5's
largest mip, where FH2 has none that size): nothing is decoded or made again.

The brake emblem (exterior_misc/brake_emblem, the maker's name on a caliper) goes the same way, as a badge FH2 has
too: FH2's basematerials/brake_emblem is the same shader, and every stock MatI of it names its picture, as FH5's
does.

  wanted(path)              whether an FH5 MatI's material is one this makes
  convert_badge(...)        one MatI: (FH2 MatI data, {zip entry: picture bytes}, report); ValueError when it can't
  model_options(...)        a model's: the fh6_model --material options, the pictures, and a row for each MatI

fh6_model.convert() takes the options as they are ('<material>=file:<MatI data>' and '@<MatI name>=file:...'); the
pictures go into the pack's zip under the entry names given. fh6_car.py calls model_options() from its
badge_args_fh5(), for a model that is FH5's, when converter.ini names FH5's Content folder (fh5 =).

Checked offline only (scripts in fh5-probe, results in docs/forza-horizon-5.md). Not in game.
"""
import functools
import os
import re
import struct
import sys
import zipfile
import zlib

import fh6_model as fm
import swatchbin as sb

LIB = fm.LIB
FAMILY = ('mfr_badges/', 'mfr_emblems/', 'mfr_fabric/', 'mfr_stickers/', 'amw_badges/', 'mfr/')
BRAKE = 'brake_emblem.materialbin'
# A maker's sticker outside those folders: two library materials on a badge shader (badge_ch1difgloss), whose picture
# each MatI names itself (171 and 98 MatIs over all cars). The map gave car paint and another car's symbol sheet
STICKERS = ('exterior_misc/sticker_mfr_cutsom.materialbin', 'interior_misc/sticker_mfr.materialbin')
# FH5 shaders FH2 hasn't got, as the FH2 one they are nearest (the same parameters, by name)
SHADER2 = {'badge_simplemetal': 'badge_metal_ch1normalglossopacitylocalao',
           'badge_ch1difnormglossao_rtint': 'badge_ch1difnormglossao',
           'dnu_badge_ch1difnormglossao': 'badge_ch1difnormglossao'}
# a stock FH2 MatI on each shader (car:model:MatI name, for fh6_model.stock_mati): one that sets nothing of its own,
# its name once in its model. The brake emblem's is the one stock MatI of basematerials/brake_emblem found that
# names each parameter once; its own two pictures (the Cuda's) are both set over.
TEMPLATES = {
    'badge_ch1difnormglossao': 'ALF_Giulietta_11:fendersEmblem_a:Fenders_emblem',
    'badge_clc_diffusemetallerpch1masknorm': 'ALF_4C_14:bumperFBadge_a:ALF_badge_005',
    'badge_metal_ch1normalglossopacitylocalao': 'ALF_33Stradale_68:trunk_a:ALF_emblem_016|trunkEmblem_a',
    'badge_ch1difgloss': 'ACU_IntegraR_01:bodyEmblem_a:carpaint_livery',
    # the two-metal badge (FH5 has 57 MatIs on it: Porsche's crest, Lamborghini's bull, the AMC Rebel's dash emblem).
    # FH2 has eight library materials on the shader and this stock MatI of badges/lam_badge_004 sets nothing itself
    'badge_clc_2metaldiffuselerpch1': 'LAM_MiuraP400_67:hoodBadge_a:LAM_badge_004',
    'ch1diffnormglossalphaemissive': 'CHR_Cuda426_71:doorjambLF_a__SLOD:badge',
}
SIZES = {0: 16, 1: 16, 2: 4, 3: 4, 4: 4, 11: 8, 12: 16}
FORMATS = {0: '<4f', 1: '<4f', 2: '<f', 3: '<i', 4: '<i', 11: '<2f'}
# FH5 parameters whose name isn't in its shader files, by what FH2 has in that place in the same material
# (exterior_misc/brake_emblem against basematerials/brake_emblem: the record between CH1DiffColTextureSwitchBool
# and the normal map's tiling, 1.0 in both)
ALIAS = {0xeebab966: 'NormalHeightScale'}
# FH5's gloss is on another scale than FH2's. On the library materials both games have under one name and shader,
# FH5's number is FH2's cube root (0.1 -> 0.464, 0.19 -> 0.575, 0.3 -> 0.669, 0.453 -> 0.768, 0.672 -> 0.876), give or
# take the values FH5's artists then set again (FH2's 0.75 is 0.948, its 0.9 is 0.988). So an FH5 gloss goes into an
# FH2 MatI cubed. F0 is left as FH5 has it: its metals are FH2's, its plastics all 0.04 where FH2's are 0.018 to 0.046.
GLOSS = ('GlossA_floatVal', 'GlossB_floatVal', 'GlossC_floatVal', 'ClearCoatGloss_floatVal', 'MetalGloss_floatVal')
# a picture that stands for "none" by its name: the shaders' defaults. (FH5's ch1_mfr_diff, _gloss and
# _reflectiontint, which 1,211 of its badge materials name, are pictures of their own and are carried over.)
PLACEHOLDER = ('defaultshader', 'defaultch', 'blankwhite', 'blank_')
# FH5's parameter names (every word of its shader files whose CRC-32 is a parameter of one of its library materials)
NAMES = """
    AOAmount_floatVal AOTexture AO_Texture AO_Tiling AllowUseColorBool AlphaSwitchBool AlphaTexture
    Alpha_Texture Alpha_Tiling BaseCoatScalar_floatVal BlurredDiffuseTexture_Texture BreakMap_Texture
    BreakOutBool Brightness_floatVal CH1AlphaSwitchBool CH1AlphaTexture_Texture
    CH1ClearCoatNormalMapWithIntensity_Texture CH1CloudinessMap_Texture CH1DiffColTextureSwitchBool
    CH1DiffuseLERPSwitchBool CH1DiffuseTextureSwitch0Bool CH1DiffuseTextureSwitchBool CH1DiffuseTexture_Texture
    CH1DirectAOSwitchBool CH1EmissiveMapSwitchBool CH1F0MaskSwitchBool CH1GlassColor_Texture
    CH1GlassTint_Texture CH1GlossDiffMask_Texture CH1GlossDiffMask_Tiling CH1GlossMaskSwitchBool
    CH1Illumination_Texture CH1LERPMask_Texture CH1LERPMask_Tiling CH1LightMap_Texture CH1LightMask_Texture
    CH1LocalAOSwitch0Bool CH1LocalAOSwitchBool CH1MaskB_Texture CH1MaskB_Tiling CH1MaskSwitchBool
    CH1Mask_Texture CH1Mask_Tiling CH1MultiplyMask_Texture CH1NormalMapSwitchBool CH1NormalMap_Texture
    CH1NormalMap_Tiling CH1NormalMask_Blur_Texture CH1NormalMask_Blur_Tiling CH1NormalMask_Texture
    CH1NormalMask_Tiling CH1NormalSwitchBool CH1Normal_Blur_Texture CH1Normal_Blur_Tiling CH1Normal_Texture
    CH1Normal_Tiling CH1OpacityMaskSwitchBool CH1OpacitySwitchBool CH1OutlineMask_Texture
    CH1PatternMaskSwitchBool CH1PatternMask_Texture CH1PatternMask_Tiling CH1_CLCNormalMap0_Texture
    CH1_CLCNormalMap0_Tiling CH1_OpacityTexture_Texture CH1_uTile_floatVal CH1_vTile_floatVal
    CH2CH1NormalBlendSwitchBool CH2ClearCoatNormalSwitchBool CH2ClearCoatNormal_Texture CH2DiffuseLERPSwitchBool
    CH2DiffuseSwitchBool CH2DiffuseTexture_Texture CH2DiffuseTexture_Tiling CH2Diffuse_Texture
    CH2DirectAOSwitchBool CH2F0MaskSwitchBool CH2FlakeTextureSwitchBool CH2GlossDiffMask_Texture
    CH2GlossMaskSwitchBool CH2GlossMask_Texture CH2GlossMask_Tiling CH2LightMap_Texture CH2LocalAOSwitchBool
    CH2NormalMapA_Texture CH2NormalMapA_Tiling CH2NormalMapB_Texture CH2NormalMapB_Tiling CH2NormalMapSwitchBool
    CH2NormalMap_Texture CH2NormalMap_Tiling CH2NormalSpecPower CH2NormalSwitchABool CH2NormalSwitchBBool
    CH2NormalSwitchBool CH2Normal_Texture CH2Normal_Tiling CH2OpacityMaskSwitchBool CH2OpacityTextureA_Texture
    CH2OpacityTextureA_Tiling CH2OpacityTextureB_Texture CH2OpacityTextureB_Tiling CH2RTintMaskSwitchBool
    CH2RTint_Texture CH2RTint_Tiling CH2RetroPatternMaskTexture CH2UVRotationA_floatVal CH2UVRotationB_floatVal
    CH2UVRotation_floatVal CH2UVmultiplyer_floatVal CH2_uTile_floatVal CH2_vTile_floatVal CH2uTile_floatVal
    CH2vTile_floatVal CH3AOTexture_Texture CH3AO_Texture CH4LiveryDiffuseTextureTexture
    CH4LiveryRetroF0TextureTexture CarLightParameterCarLightParam CarbonClearCoatColorParam ClearCoatF0Vector4
    ClearCoatGloss_floatVal ClearCoatNormalSwitch0Bool Cloudyness_floatVal Color1ColorParam Color2ColorParam
    Color3ColorParam Color4ColorParam ColorAColorParam ColorBColorParam ColorColorParam ColorGroupAColorParam
    ColorGroupBColorParam ColorGroupColorParam ColorGroupSwitchBool ColorMaskSwitchBool ColorMultiplyBColorParam
    DetailNormalA_Texture DetailNormalA_Tiling DiffAndAlphaLiveryTexture_Texture DiffTintColorParam
    DiffuseATexture DiffuseA_Texture DiffuseA_Tiling DiffuseColor0ColorParam DiffuseColorAColorParam
    DiffuseColorBColorParam DiffuseColorColorParam DiffuseColorGroupColorParam DiffuseTexture
    DiffuseTextureSwitchBool DiffuseTexture_Texture DiffuseVarTexture_Texture Diffuse_Texture
    DirectLocalAO_floatVal DualBrightSwitchBool DualColorSwitchBool DualDetailMapSwitchBool
    DualFunctionClampA_floatVal EmissiveAsRadiosityBool EmissiveColorColorParam EmissiveMapTexture
    EmissiveMap_Texture EmissiveOnOffBool EmissiveTexture EmissiveType_floatVal Emissive_Texture Emissive_Tiling
    F0A_floatVal F0CVector4 F0GlossTexture F0MaskSwitchBool F0ValuesVector4 F0Vector4 F0aF0Value F0aVector4
    F0bF0Value F0bVector4 FlakeAmount_floatVal FlakeEffectFalloff_floatVal FlakeGlossB_floatVal
    FlakeGlossMapSwitchBool FlakeGloss_floatVal FlakeMaskSwitchBool FlakeNormalIntensity_floatVal
    FlakeNormalSpecPower FlakeNormal_Texture FlakeNormal_Tiling FlakeTintMap_Texture FlakeTintMultiply_floatVal
    Float2_floatVal Float_floatVal GlassColor0ColorParam GlassColorColorParam GlassGloss_floatVal GlossA0Texture
    GlossATexture GlossA_floatVal GlossB_floatVal GlossC_floatVal GlossGroup_floatVal GlossLevel_floatVal
    GlossMapSwitchBool GlossMaskSwitchBool GlossMask_Texture GlossVarTexture_Texture GlossVariationMap_Texture
    Gloss_Texture Gloss_Tiling Gloss_floatVal Glossiness_Texture IlluminationColoColorParam
    IlluminationColorAColorParam IlluminationColorBColorParam IlluminationColorColorParam
    IlluminationTextureStateSampler L1_BaseColourTexture L1_NormRoughnessMetalnessTexture L2_BaseColourTexture
    L2_NormRoughnessMetalnessTexture L3Mask_HighFrequencyNoiseTextureTexture L4Pri_BaseColourTexture
    L4Pri_NormRoughnessMetalnessTexture LeafLateralAmplitude_floatVal LightFunctionACarLightParam
    LightFunctionBCarLightParam LightFunctionCarLightParam LightMapA_Texture LightMapA_Tiling LightMapB_Texture
    LightMapB_Tiling LightMap_Texture LightMap_Tiling LightMaskOnOffBool LightMask_Texture LiverySwitchBool
    LocalAOSwitchBool LocalAOSwtichBool LocalAO_Texture LocalAO_Tiling MaskAOTextureTexture Mask_Texture
    MetalF0Vector4 MetalGloss_floatVal NormalATexture NormalA_Texture NormalA_Tiling NormalBSpecPower
    NormalB_Texture NormalB_Tiling NormalMapWithIntensity0_Texture NormalMapWithIntensity0_Tiling
    NormalMapWithIntensity_Texture NormalMap_Texture NormalSpecPower NormalTexture Normal_Texture Normal_Tiling
    OpacityA_floatVal OpacityB_floatVal OpacityColorMultiply_floatVal OpacityMapSwitchBool OpacityMap_SwitchBool
    OpacityTextureA_Switch0Bool OpacityTextureA_SwitchBool OpacityValue_floatVal Opacity_floatVal
    PaintColorAColorParam PaintColorBColorParam PaintColorColorParam PaintColorGroupColorParam
    PaintFinishBColorParam PaintFinishColorParam PaintFlakeF0Vector4 PaintType_floatVal
    PartDamageThreshold_floatVal Power1_floatVal Power2_floatVal Power3_floatVal Power_floatVal RGBMapSwitchBool
    RTint0_Texture RTint0_Tiling RTintMaskSwitchBool RTintTextureSwitchBool RTint_Texture RTint_Tiling
    Reflected_RTint_Texture ReflectionOcclusionSwitchBool ReflectionTintColorColorParam ReflectionTintColorParam
    RotorGlowSwitchBool SamplerStatesSampler SingleColorSwitchBool SplatterY_Texture Texture0_Texture
    TextureGradientTexture Texture_Texture TintColorSwitchBool UVMax_floatVal UVMin_floatVal
    UniqueBaseColorColorParam UniqueBaseColorSwitchBool UniqueBaseTextureSwitchBool UseMapColorSwichBool
    g_CarUserColor0 g_CarUserColor1 uTile_floatVal vTile_floatVal
""".split()


def crc(s):
    return zlib.crc32(s.encode() if isinstance(s, str) else s) & 0xffffffff


_NAME = {crc(n): n for n in NAMES}


def records(d):
    """{hash: (type, value)} of MTPR data, FH2's records (02 00, hash, type, value) or FH5's (03 01, hash, a flag,
    a second u32 when the flag is 1, type, a 16-byte GUID, value: FH6's record but the tag), or a shader's defaults
    (DFPR, the same records; FH5's with a 16-bit count). A number's value is its bytes, a texture's its path.
    Raises ValueError on what isn't one."""
    tags = (b'\x02\x00', b'\x03\x01', b'\x03\x04')
    out, count, p = {}, d[0], 1
    if bytes(d[1:3]) not in tags and bytes(d[2:4]) in tags:  # FH5's shader defaults: the count is 16 bits
        count, p = struct.unpack_from('<H', d)[0], 2
    for _ in range(count):
        tag = bytes(d[p:p + 2])
        h = struct.unpack_from('<I', d, p + 2)[0]
        if tag == b'\x02\x00':
            t, p, sampler = d[p + 6], p + 7, 12
        elif tag in (b'\x03\x01', b'\x03\x04'):
            p += 4 if d[p + 6] == 1 else 0
            t, p, sampler = d[p + 7], p + 24, 16
        else:
            raise ValueError(f'an MTPR record tagged {tag.hex()}')
        if t == 6:
            n, p = fm._varint(d, p)
            v = bytes(d[p:p + n]).decode('latin-1')
            p += n + 4
        elif t == 7:
            # FH5's sampler is 16 bytes in a material and 12 in a shader's defaults: the one a record follows
            if sampler == 16 and bytes(d[p + 16:p + 18]) not in tags and bytes(d[p + 12:p + 14]) in tags:
                sampler = 12
            v = bytes(d[p:p + sampler])
            p += sampler
        elif t in SIZES:
            v = bytes(d[p:p + SIZES[t]])
            p += SIZES[t]
        else:
            raise ValueError(f'an MTPR parameter of type {t}')
        out[h] = (t, v)
    return out


def _material(data):
    """(shader name, records) of a library material file."""
    blobs = fm.read_bundle(data)[1]
    m = next((b['data'] for b in blobs if b['tag'] == 'MATL'), b'')
    s = re.search(rb'shaders\\[^\\]+\\([^\\]+)\.shaderbin', m, re.I)
    mt = next((b['data'] for b in blobs if b['tag'] == 'MTPR'), None)
    return (s.group(1).decode().lower() if s else None), (records(mt) if mt else {})


class Defaults:
    """A game's shaders' default parameters: {hash: (type, value)} by shader name, from the DFPR blob of the
    shader's .shaderbin in media/_library/Shaders.zip (MTPR records, the game's own kind). What a library material
    doesn't name is its shader's default."""

    def __init__(self, media):
        self._path, self._z, self._index, self._read = os.path.join(media, '_library', 'Shaders.zip'), None, {}, {}

    def __call__(self, shader):
        if shader not in self._read:
            if self._z is None:
                self._z = zipfile.ZipFile(self._path)
                self._index = {n.lower().replace('\\', '/').rsplit('/', 1)[-1]: n for n in self._z.namelist()
                               if n.lower().endswith('.shaderbin')}
            n = self._index.get(shader + '.shaderbin')
            df = next((b['data'] for b in fm.read_bundle(self._z.read(n))[1] if b['tag'] == 'DFPR'), None) if n else None
            self._read[shader] = records(df) if df else {}
        return self._read[shader]


def _names(zips):
    out = {}
    for z in zips:
        for n in z.namelist():
            out.setdefault(n.lower().replace('\\', '/').rsplit('/', 1)[-1], (z, n))
    return out


def _entry_names(path):
    """A zip's entry names. One zipfile won't open (FH2's media/_library/Textures.zip here ends before its
    directory) is walked by its entries' own headers, which is enough for their names."""
    try:
        with zipfile.ZipFile(path) as z:
            return z.namelist()
    except zipfile.BadZipFile:
        out, p, size = [], 0, os.path.getsize(path)
        with open(path, 'rb') as f:
            while p + 30 <= size:
                f.seek(p)
                h = f.read(30)
                if h[:4] != b'PK\x03\x04':
                    break
                flag, csize, nl, el = struct.unpack_from('<H', h, 6)[0], struct.unpack_from('<I', h, 18)[0], *struct.unpack_from('<HH', h, 26)
                out.append(f.read(nl).decode('latin-1'))
                if flag & 8:  # sizes after the data: no way to step over it
                    break
                p += 30 + nl + el + csize
        return out


class FH5:
    """FH5's side: its library materials, its pictures by file name, and its parameter names. `content` is the
    game's Content folder."""

    def __init__(self, content):
        self.media = os.path.join(content, 'media')
        lib = os.path.join(self.media, 'cars', '_library')
        self._mats = {}
        for zn in ('Materials.zip', 'Materials_pri_44.zip', 'Materials_pri_301.zip'):
            if os.path.isfile(os.path.join(lib, zn)):
                z = zipfile.ZipFile(os.path.join(lib, zn))
                for n in z.namelist():
                    self._mats.setdefault(n.lower().replace('\\', '/'), (z, n))
        self._lib = lib
        self._pics = None
        self._read = {}
        self._cars = {}
        self._zips = None
        self.defaults = Defaults(self.media)

    def material(self, rel):
        """(shader name, records) of a library material by its path from _library/materials/ on, or of one a car
        keeps in its own folder by its whole path (game:/media/cars/<car>/materials/..., OWN5: read from the car's
        zip). Raises ValueError for one that isn't there."""
        if rel not in self._read:
            own = OWN5.fullmatch(rel)
            if own:
                z, names = self._car(own.group(1))
                n = names.get('materials/' + own.group(2))
                if n is None:
                    raise ValueError(f'{rel} isn\'t in the car\'s zip')
                self._read[rel] = _material(z.read(n))
                return self._read[rel]
            if rel not in self._mats:
                raise ValueError(f'{rel} isn\'t in FH5\'s material library')
            z, n = self._mats[rel]
            self._read[rel] = _material(z.read(n))
        return self._read[rel]

    def _car(self, car):
        """A car's zip and its entries from its materials and textures folders on, lower case: (zip, {name: entry})."""
        if car not in self._cars:
            names = {}
            try:
                z = zipfile.ZipFile(os.path.join(self.media, 'cars', car + '.zip'))
            except (OSError, zipfile.BadZipFile):
                raise ValueError(f'no zip of {car}\'s in FH5\'s cars folder')
            for n in z.namelist():
                low = n.lower().replace('\\', '/')
                k = low.rfind('materials/')
                if k >= 0 and low.endswith('.materialbin'):
                    names.setdefault(low[k:], n)
                elif low.endswith('.swatchbin'):
                    names.setdefault(low.rsplit('/', 1)[-1], n)
            self._cars[car] = (z, names)
        return self._cars[car]

    def own_picture(self, rel, name):
        """A picture's bytes by its file name from the zip of the car an own material (OWN5) is in, or None."""
        own = OWN5.fullmatch(rel)
        if not own:
            return None
        try:
            z, names = self._car(own.group(1))
        except ValueError:
            return None
        n = names.get(name.lower())
        return z.read(n) if n else None

    def picture(self, name):
        """A picture's bytes by its file name (the cars' library, then the game's), or None."""
        if self._pics is None:
            zips = [zipfile.ZipFile(os.path.join(self._lib, zn)) for zn in
                    ('Textures.zip', 'Textures_pri_44.zip', 'Textures_pri_301.zip') if os.path.isfile(os.path.join(self._lib, zn))]
            world = os.path.join(self.media, '_library', 'Textures.zip')
            if os.path.isfile(world):
                zips.append(zipfile.ZipFile(world))
            self._pics = _names(zips)
        hit = self._pics.get(name.lower())
        return hit[0].read(hit[1]) if hit else self.sibling_picture(name)

    def sibling_picture(self, name):
        """A picture neither library has, from the zip of the car its file name begins with, or None. A Forza
        Edition's MatIs name its plain car's pictures, which only that car's zip holds: FOR_RacingPuma_HE_99's dial
        face, symbols and door tags are for_racingpuma_99_gauges_diff_..., ..._symbols_diff_... in
        FOR_RacingPuma_99.zip, and thirteen of its MatIs kept their stand-in for want of them."""
        low = name.lower()
        if self._zips is None:
            try:
                self._zips = sorted((f[:-4] for f in os.listdir(os.path.join(self.media, 'cars'))
                                     if f.lower().endswith('.zip')), key=len, reverse=True)
            except OSError:
                self._zips = []
        for car in self._zips:  # the longest name first: for_racingpuma_99 before a shorter car's
            if low.startswith(car.lower() + '_'):
                try:
                    z, names = self._car(car)
                except ValueError:
                    return None
                n = names.get(low)
                return z.read(n) if n else None
        return None


class FH2:
    """FH2's side: its library materials by shader, and its pictures by file name. `mount` is the game's Mount
    folder."""

    def __init__(self, mount):
        self.mount = mount
        z = zipfile.ZipFile(os.path.join(mount, 'media', 'cars', '_library', 'Materials.zip'))
        self.materials, self.params = {}, {}
        for n in z.namelist():
            if n.lower().endswith('.materialbin'):
                try:
                    shader, recs = _material(z.read(n))
                except (ValueError, struct.error, IndexError):
                    continue
                self.materials[n.lower().replace('\\', '/')] = (shader, recs)
                self.params.setdefault(shader, {}).update({h: t for h, (t, _) in recs.items()})
        self.pictures = {}
        for zp, root in ((os.path.join(mount, 'media', 'cars', '_library', 'Textures.zip'), 'Game:\\Media\\cars\\_library\\textures\\'),
                         (os.path.join(mount, 'media', '_library', 'Textures.zip'), 'Game:\\Media\\_library\\textures\\')):
            if os.path.isfile(zp):
                for n in _entry_names(zp):
                    if n.lower().endswith('.swatchbin'):
                        self.pictures.setdefault(n.lower().replace('\\', '/').rsplit('/', 1)[-1], root + n.replace('/', '\\'))
        self._tz = zipfile.ZipFile(os.path.join(mount, 'media', 'cars', '_library', 'Textures.zip'))
        self._infos = [i for i in self._tz.infolist() if i.filename.lower().endswith('.swatchbin')]
        self._tpl = {}
        self._blank = {}
        self.defaults = Defaults(os.path.join(mount, 'media'))
        self.badges = {}  # FH2's own badges by file name
        for rel in self.materials:
            if rel.startswith('badges/'):
                self.badges.setdefault(rel.rsplit('/', 1)[-1], rel)

    def known(self, shader):
        """{hash: type} of a shader's parameters: its defaults', and any its library materials name besides."""
        return {**self.params.get(shader, {}), **{h: t for h, (t, _) in self.defaults(shader).items()}}

    def blank(self, shader, h):
        """The picture that stands for none in parameter `h` of `shader` (its path): the shader's default, or
        failing that the placeholder FH2's materials on it most often name. None if neither."""
        key = (shader, h)
        if key not in self._blank:
            dflt = self.defaults(shader).get(h)
            if dflt and dflt[0] == 6 and dflt[1]:
                self._blank[key] = dflt[1]
                return dflt[1]
            count = {}
            for s, recs in self.materials.values():
                if s == shader and h in recs and recs[h][0] == 6:
                    file = recs[h][1].replace('\\', '/').rsplit('/', 1)[-1].lower()
                    if file.startswith(PLACEHOLDER):
                        count[recs[h][1]] = count.get(recs[h][1], 0) + 1
            self._blank[key] = max(sorted(count), key=count.get) if count else None
        return self._blank[key]

    def texture(self, fmt, w, h, mips, srgb):
        """A stock library texture of exactly that format, size, mip count and colour space (2D tiled), or None."""
        key = (fmt, w, h, mips, srgb)
        if key not in self._tpl:
            self._tpl[key] = None
            size = sb.fh2_size(w, h, mips, fmt, 2)
            for i in self._infos:
                if not size <= i.file_size <= size + 4096:
                    continue
                try:
                    data = self._tz.read(i)
                    hd = sb._fh2_checked(data)
                except (ValueError, struct.error):
                    continue
                if (hd['fmt'], hd['w'], hd['h'], hd['mips'], hd['tile'], hd['srgb']) == (fmt, w, h, mips, 2, srgb):
                    self._tpl[key] = (data, i.filename)
                    break
        return self._tpl[key]


@functools.lru_cache(None)
def fh5_side(content):
    return FH5(content)


@functools.lru_cache(None)
def fh2_side(mount):
    return FH2(mount)


def wanted(path):
    """Whether an FH5 MatI's material (its path, any spelling) is a badge this makes: one of the makers' folders,
    or a brake emblem."""
    rel = (path or '').lower().replace('\\', '/').split('/_library/materials/')[-1]
    return rel.startswith(FAMILY) or rel == 'exterior_misc/' + BRAKE or rel in STICKERS


# A material a car keeps in its own folder, not the library's (84 of FH5's, on 327 MatIs; 31 of those MatIs are
# badges: the e-tron's boot badge, the Belvedere's scripts, the Supra's wheel badge): its car and its path from the
# car's materials folder on. fh6_model takes such a MatI as the library's _fmnext/<path> (FH6's rule, for a mod car's
# lamps), which FH5's library hasn't got, so it fell to the black plastic stand-in
OWN5 = re.compile(r'game:/media/cars/(?!_library/)([^/]+)/materials/(.+)')


def own_badge(content, path):
    """Whether an FH5 MatI's material is one its car keeps in its own folder on a badge shader this has an FH2
    template for (so convert_badge() makes it, reading the car's own file and pictures)."""
    rel = (path or '').lower().replace('\\', '/')
    if not OWN5.fullmatch(rel):
        return False
    try:
        shader = fh5_side(content).material(rel)[0] or ''
    except (ValueError, KeyError, IndexError, struct.error):
        return False
    return shader.startswith(('badge_', 'dnu_badge_')) and SHADER2.get(shader, shader) in TEMPLATES


def fh2_hash(h5, name, known):
    """The FH2 parameter (its hash) an FH5 one is, among the FH2 shader's (`known`), or None: the same name, the
    name without FH5's _ before Texture and Tiling, an F0 colour by FH2's name for it (F0aF0Value for F0aVector4,
    where the shader has that one), or ALIAS."""
    if h5 in known:
        return h5
    for n in ([name] if name else []) + ([ALIAS[h5]] if h5 in ALIAS else []):
        for cand in (re.sub(r'_(Texture|Tiling)$', r'\1', n), re.sub(r'^(F0[ab])Vector4$', r'\1F0Value', n)):
            if crc(cand) in known:
                return crc(cand)
    return None


def picture_fh2(two, data5):
    """An FH5 texture in FH2's layout, block for block, with FH5's own texture GUID: (bytes, note). Raises
    ValueError where FH2 has no stock texture of its format at its size or the next two down."""
    h5 = sb.fh6_header(data5)
    els = [e for _, _, e in sb.fh6_elements(data5)]
    srgb = h5['fmt'] == 'bc7'  # FH2's badge pictures: every BC7 one is sRGB, every other linear (1,899 of them)
    for k in range(3):
        w, h, mips = h5['w'] >> k, h5['h'] >> k, h5['mips'] - k
        if mips < 1 or min(w, h) < 4:
            break
        tpl = two.texture(h5['fmt'], w, h, mips, srgb)
        if tpl:
            hd = sb.fh2_header(tpl[0])
            data = tpl[0][:hd['v']] + sb.texture_guid(data5) + tpl[0][hd['v'] + 16:]
            return sb.fh2_pack(data, els[k:]), (f'{h5["fmt"]} {w}x{h}, {mips} mips, FH5\'s blocks' +
                                               (f' without its {k} largest mip(s)' if k else '') + f' ({tpl[1]}\'s header)')
    raise ValueError(f'no stock FH2 {h5["fmt"]} texture of {h5["w"]}x{h5["h"]} with {h5["mips"]} mips, or the next two sizes down')


def _file(path):
    return path.replace('\\', '/').rsplit('/', 1)[-1].lower()


def _blank(path):
    return _file(path).startswith(PLACEHOLDER)


def twin_of(two, rel, shader2, lib5):
    """FH2's own material for an FH5 one, or None: its brake emblem, or its badge of the same file name on the same
    shader that names one of the same pictures (so it is the same badge, not a number used again)."""
    if rel == 'exterior_misc/' + BRAKE:
        t = 'basematerials/' + BRAKE
        return t if t in two.materials and two.materials[t][0] == shader2 else None
    t = two.badges.get(rel.rsplit('/', 1)[-1])
    if t is None or two.materials[t][0] != shader2:
        return None
    mine = {_file(v) for k, v in lib5.values() if k == 6 and not _blank(v)}
    theirs = {_file(v) for k, v in two.materials[t][1].values() if k == 6 and not _blank(v)}
    return t if mine & theirs else None


def convert_badge(content, mount, base, mati_bytes, made=None, car=None):
    """One FH5 badge MatI (the blob's data) -> (FH2 MatI data, {zip entry: swatchbin bytes}, report). `base`: the
    FH2 car the pack is made on (the pictures go under its name, as fh6_badges' do). `made`: a dict shared over a
    car's MatIs, {FH5 picture file name: (zip entry, game path)}, so a picture is made once. `car`: the car's own
    pictures (an object with read(file name), fh5_materials.CarPictures), for a library badge whose MatI names one
    of them (the Belvedere '64's bonnet badge reads its own symbols sheet). Raises ValueError.

    What the MatI is to be, parameter by parameter (a library file names only some of its shader's parameters; the
    rest are the shader's defaults, which each game's shader file gives):
      FH2 has the badge too (twin_of)   FH2's shader's defaults, FH2's own library file over them, then what the
                                        FH5 MatI itself sets that its library file doesn't
      FH2 hasn't                        FH5's shader's defaults, FH5's library file, then the FH5 MatI's own; and
                                        FH2's shader's default for a parameter FH5's shader hasn't got
    An FH5 gloss is cubed (GLOSS). A picture is FH2's where FH2 has that file name; FH2's default for that parameter
    where FH5's is its own default or another blank; else FH5's file in the pack. Then the stock MatI the copy is
    made of is set over wherever it differs, so nothing of the badge it was is left."""
    five, two = fh5_side(content), fh2_side(mount)
    made = {} if made is None else made
    inner = {b['tag']: b for b in fm.read_bundle(mati_bytes)[1]}
    if 'MATI' not in inner or 'MTPR' not in inner:
        raise ValueError('not a MatI (no MATI and MTPR)')
    rel = (fm.material_path({'data': mati_bytes}) or '').split('/_library/materials/')[-1]
    shader5, lib5 = five.material(rel)
    own5 = records(inner['MTPR']['data'])
    shader2 = SHADER2.get(shader5, shader5)
    if shader2 not in TEMPLATES or shader2 not in two.params:
        raise ValueError(f'{rel}: no FH2 template for FH5\'s shader {shader5}')
    template, _ = fm.stock_mati(mount, TEMPLATES[shader2])
    data = template['data']
    tpl_rel = (fm.material_path(template) or '').split('/_library/materials/')[-1]
    # what the template MatI is as it stands: its shader's defaults, its material's file, then its own
    now = {**two.defaults(shader2), **two.materials[tpl_rel][1]}
    now.update(records(next(b['data'] for b in fm.read_bundle(data)[1] if b['tag'] == 'MTPR')))
    known, dflt5 = two.known(shader2), five.defaults(shader5)
    twin = twin_of(two, rel, shader2, lib5)
    files, report = {}, {'fh5_material': rel, 'shader': shader5, 'fh2_shader': shader2, 'template': TEMPLATES[shader2],
                         'twin': twin, 'set': [], 'pictures': {}, 'made': {}, 'dropped': [], 'kept': [], 'blanked': [], 'blanks': [],
                         'own': len(own5)}
    target = {}  # FH2 hash: (name, 'n', kind, bytes) | (name, 'fh2', path) | (name, 'fh5', path)

    def take(recs, say=True):
        for h5, (t, v) in recs.items():
            name = _NAME.get(h5) or ALIAS.get(h5) or f'{h5:08x}'
            h2 = fh2_hash(h5, _NAME.get(h5), known)
            if h2 is None or t in (7, 12):
                if say and t not in (7, 12):
                    report['dropped'].append(name)
            elif t == 6:
                if known[h2] != 6:
                    raise ValueError(f'{rel}: {name} is a picture in FH5 and a number in FH2')
                default = h5 in dflt5 and dflt5[h5][0] == 6 and _file(dflt5[h5][1]) == _file(v)
                if (default or not _file(v)) and two.blank(shader2, h2):
                    target[h2] = (name, 'blank', two.blank(shader2, h2))
                elif _file(v):
                    target[h2] = (name, 'fh5', v)
            elif known[h2] not in FORMATS or SIZES[known[h2]] != SIZES[t]:
                if say:
                    report['dropped'].append(name + ' (another type in FH2)')
            else:
                if name in GLOSS and t == 2:
                    v = struct.pack('<f', struct.unpack('<f', v)[0] ** 3)
                target[h2] = (name, 'n', known[h2], v)

    def fh2s(recs):
        for h2, (t, v) in recs.items():
            if t == 6 and v:
                target[h2] = (f'{h2:08x}', 'fh2', v)
            elif t in FORMATS:
                target[h2] = (f'{h2:08x}', 'n', t, v)

    fh2s(two.defaults(shader2))
    if twin:
        fh2s(two.materials[twin][1])
        take({h: r for h, r in own5.items() if lib5.get(h, dflt5.get(h)) != r})
    else:
        take(dflt5, say=False)
        take({**lib5, **own5})
    for h2, item in target.items():
        name = item[0]
        if item[1] == 'n':
            kind, v = item[2], item[3]
            if h2 in now and now[h2][1] == v:
                continue
            try:
                data = fm.mati_set(data, h2, struct.unpack(FORMATS[kind], v), kind)
            except SystemExit as e:
                raise ValueError(str(e))
            report['set'].append(name)
            continue
        file = _file(item[2])
        if item[1] == 'fh2':
            path, how = item[2], 'FH2\'s own badge\'s or its shader\'s'
        elif item[1] == 'blank':
            path, how = item[2], 'FH2\'s default'
        elif file in two.pictures:
            path, how = two.pictures[file], 'FH2\'s own'
        elif _blank(file) and two.blank(shader2, h2):
            path, how = two.blank(shader2, h2), 'FH2\'s default'
            report['blanks'].append((name, file))
        else:
            if file not in made:
                # a car's own badge: its own pictures first; a library badge: the library's, then the car's own
                src = five.own_picture(rel, file) or five.picture(file) or (car.read(file) if car else None)
                if src is None:
                    raise ValueError(f'{rel}: FH5 picture {file} not found')
                entry = f'Textures/Badges/Swatches/{base}_{file}'
                files[entry], note = picture_fh2(two, src)
                made[file] = (entry, 'Game:\\Media\\cars\\' + base.lower() + '\\' + entry.lower().replace('/', '\\'))
                report['made'][file] = note
            path, how = made[file][1], 'FH5\'s, in the pack'
        report['pictures'][name] = (file, how)
        if h2 in now and now[h2][0] == 6 and now[h2][1].lower() == path.lower():
            continue
        try:
            data = fm.mati_texture(data, h2, path)
        except SystemExit as e:
            raise ValueError(str(e))
    for h, (t, v) in now.items():
        if h in target or t in (7, 12):
            continue
        if t != 6:
            report['kept'].append(f'{h:08x}')
        elif not _blank(v):
            blank = two.blank(shader2, h)
            if not blank:
                raise ValueError(f'{rel}: the stock MatI\'s picture {h:08x} ({_file(v)}) isn\'t the badge\'s, and FH2 has no blank for it')
            data = fm.mati_texture(data, h, blank)
            report['blanked'].append(f'{h:08x}')
    check(data)
    return data, files, report


def check(mati_data):
    """An FH2 MatI's MTPR read back: every record FH2's, each named once, both tail CRCs right. Raises ValueError."""
    d = next(b['data'] for b in fm.read_bundle(mati_data)[1] if b['tag'] == 'MTPR')
    p, others, strings, seen = 1, b'', b'', set()
    for _ in range(d[0]):
        if d[p:p + 2] != b'\x02\x00':
            raise ValueError('the MatI made has a record that isn\'t FH2\'s')
        h, t = struct.unpack_from('<I', d, p + 2)[0], d[p + 6]
        start, p = p, p + 7
        if h in seen:
            raise ValueError(f'the MatI made names {h:08x} twice')
        seen.add(h)
        if t == 6:
            n, p = fm._varint(d, p)
            if struct.unpack_from('<I', d, p + n)[0] != crc(bytes(d[p:p + n]).lower()):
                raise ValueError(f'{h:08x}: its text CRC is wrong')
            p += n + 4
            strings += d[start:p]
        else:
            p += SIZES[t]
            others += d[start:p]
    c1, c2 = struct.unpack_from('<II', d, p)
    if c1 != crc(others) or (strings and c2 != crc(strings)):
        raise ValueError('the MatI made has a wrong CRC in its tail')


def model_options(content, mount, base, model, mati_dir, key, made=None, car=None):
    """The fh6_model --material options that give an FH5 model (its bytes) its own badges: (options, {zip entry:
    picture bytes}, rows). A material whose MatIs in the model all come out the same is given by its path
    ('<material>=file:<MatI data>'), so a name the model uses twice is no matter; one whose MatIs differ by MatI
    name ('@<MatI>=file:...'), where the name is used once. `mati_dir`: where the MatI data files are written, named
    for `key` (the model's name). `rows`: (MatI name, FH5 material, report or the reason it keeps its stand-in)."""
    mats = [(fm.meta(b, 'Name').decode('latin-1').strip('\0'), fm.material_path(b) or '', b['data'])
            for b in fm.read_bundle(model)[1] if b['tag'] == 'MatI']
    count = {}
    for name, _, _ in mats:
        count[name.lower()] = count.get(name.lower(), 0) + 1
    by_path, files, rows = {}, {}, []
    for name, path, d in mats:
        if not wanted(path) and not own_badge(content, path):
            continue
        if OWN5.fullmatch(path):
            # a badge in the car's own folder: fh6_model knows its MatI by the library path it takes it as
            # (fh6_material_path(): _fmnext/<path>), so the option names that
            as6 = fm.fh6_material_path({'tag': 'MatI', 'data': d}) or path
        else:
            as6 = path
        try:
            data, pics, rep = convert_badge(content, mount, base, d, made, car)
        except (ValueError, KeyError, OSError, IndexError, struct.error, SystemExit) as e:
            rows.append((name, path.replace(LIB, ''), f'{type(e).__name__}: {e}'))
            by_path.setdefault(as6, []).append((name, None))
            continue
        files.update(pics)
        rows.append((name, path.replace(LIB, ''), rep))
        by_path.setdefault(as6, []).append((name, data))
    options = []
    os.makedirs(mati_dir, exist_ok=True)

    def write(label, data):
        f = os.path.join(mati_dir, re.sub(r'[^A-Za-z0-9_.-]', '_', f'{key}__{label}') + '.mati')
        with open(f, 'wb') as fh:
            fh.write(data)
        return f
    for path, group in by_path.items():
        datas = {d for _, d in group}
        if len(datas) == 1 and None not in datas:
            options += ['--material', f'{path}=file:{write(path.rsplit("/", 1)[-1][:-12], group[0][1])}']
            continue
        for name, d in group:
            if d is None:
                continue
            if count[name.lower()] > 1:
                rows.append((name, path.replace(LIB, ''), 'its name twice in the model, and the MatIs of its material differ'))
                continue
            options += ['--material', f'@{name}=file:{write(name, d)}']
    return options, files, rows


def main():
    if len(sys.argv) < 6:
        sys.exit('usage: fh5_badges.py <FH5 Content> <FH2 Mount> <base car> <out folder> <FH5 model.modelbin>...')
    content, mount, base, out = sys.argv[1:5]
    made = {}
    for f in sys.argv[5:]:
        key = os.path.basename(f).rsplit('.', 1)[0]
        options, files, rows = model_options(content, mount, base, open(f, 'rb').read(), os.path.join(out, 'badge-matis'), key, made)
        for entry, data in files.items():
            dst = os.path.join(out, *entry.split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as fh:
                fh.write(data)
        for name, rel, rep in rows:
            if isinstance(rep, dict):
                print(f'{key}: {name}: {rel} [{rep["shader"]}] on {rep["template"]}: {len(rep["set"])} numbers set, pictures '
                      f'{ {k: v[1] for k, v in rep["pictures"].items()} }' + (f'; left out {rep["dropped"]}' if rep['dropped'] else ''))
            else:
                print(f'{key}: {name}: {rel}: keeps its stand-in ({rep})')
        print(f'{key}: options {options}')


if __name__ == '__main__':
    main()
