"""
fh6_lights.py -- read/write Forza Lights.bin and LightPresets.bin (FH2 and FH6) and
convert an FH6 car's pair of files into FH2's.

File layouts (docs/fh2-cars.md 3.5 has the evidence):

Lights.bin (both games, little-endian)
    u32 0xDEADBEEF            (absent in "version 0" files; FH2's reader accepts both)
    u32 version               (1 in both games; >=1 means the LOD-override list is present)
    u32 nAttachments
      nAttachments x { u32 len; char path[len] (no NUL); s16 bone }
    u32 nLights
      nLights x 76 bytes:
        u32 preset            FH2: index into LightPresets.bin entries; FH6: preset name hash (key)
        u16 type              light-controller enum (FH2: BrakeLight=0, Reverse=1, Headlight=13 ...)
        u16 sub               0 = always; 1 = only when the car flag (bit0 of car-instance flags) is 0;
                              2 = only when it is 1; 3 = always (FH2 code)
        u32 attachment        index into the attachment list (the lamp model the light belongs to)
        f32 pos0[4]           x,y,z,0  car space, metres (x>0 = right side, y up, z forward), the lamp at rest
        f32 rot0[4]           quaternion x,y,z,w, in the frame of the attachment's bone at rest (FH6: the '92
                              RX-7's and the Starion's pop-up beams are stored 10 and 5 deg down on bones turned
                              46 and 54 deg, so 56 and 59 deg down with the lamps shut, as their lenses face and
                              as FH2's FD has its own in car space on an unturned bone; convert_car(bone_turn=))
        f32 pos1[4]           second transform; the game lerps/slerps pos0->pos1 by a per-light
        f32 rot1[4]           0..1 weight (damage blend, inferred)
    u32 nLodOverrides         (only when version >= 1)
      nLodOverrides x 72 bytes:
        u32 lod               1..5: replaces the light's transforms from this LOD down
        u32 light             index into the light list
        f32 pos0[4], rot0[4], pos1[4], rot1[4]

LightPresets.bin ("LDFB")
    char magic[4] = "LDFB"; u32 totalSize (= file size); u32 version (FH2 1, FH6 3); u32 n
    version >= 2: u32 key[n]   (FH6: preset name hashes, referenced by Lights.bin)
    n x entry: u32 size (bytes incl. this 8-byte header and zero padding to a multiple of 4);
               u32 nFields; nFields x { u8 tag; u8 len; u8 data[len] }; zero pad
    FH2 tags 0..63 are named in the exe (Light_Enabled=0 ... Glow_DistanceFadeAmount=63);
    FH6 adds tags 64..78 that FH2 does not know.
"""
import json
import math
import os
import struct
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple, Union

LIGHTS_MAGIC = 0xDEADBEEF

# ---------------------------------------------------------------- enums (FH2 exe reflection)
# Light controller enum, read from the FH2 exe's {name,value} table ("Offset_<name>").
FH2_LIGHT_TYPES = {
    0: "BrakeLightAmount", 1: "ReverseLightAmount", 11: "DoorOpen", 12: "EngineStart",
    13: "HeadlightAmount", 14: "ShiftLightAmount", 15: "DayTimeRLAmount", 16: "RemoteUnlock",
    17: "HighBeamAmount", 18: "FogLightAmount", 19: "SequentialBrakeLight",
    20: "RightTurnLightAmount", 21: "LeftTurnLightAmount", 22: "HazardLightAmount",
    23: "OpenHood", 24: "OpenTrunk", 25: "RainDriving", 26: "Position1", 27: "Position2",
    28: "Position3", 29: "Differentiator", 30: "ElectroLuminescentLivery",
    31: "ConvenienceLightAmount", 32: "TaillightAmount", 33: "Brakepulse",
    34: "SequentialBrake1", 35: "SequentialBrake2", 36: "SequentialBrake3",
    37: "HighBeamSepAmount", 38: "DayTimeRLAmountDay", 39: "DayTimeRLDim",
    40: "SequentialIndicatorLeft1", 41: "SequentialIndicatorRight1",
    42: "SequentialIndicatorLeft2", 43: "SequentialIndicatorRight2",
    44: "SequentialIndicatorLeft3", 45: "SequentialIndicatorRight3", 46: "SidelightAmount",
    47: "Numberplatelight", 48: "FogLightRearAmount", 49: "LightsFlashingFrequency1",
    50: "LightsFlashingFrequency2", 51: "LightsFlashingFrequency3",
    52: "LightsFlashingFrequency4", 53: "BrakeIndicatorLeft", 54: "BrakeIndicatorRight",
    55: "BrakeReverse", 56: "BrakeSeqIndicatorLeft", 57: "BrakeSeqIndicatorRight",
    58: "BrakeTailIndicatorLeft", 59: "BrakeTailIndicatorRight", 60: "DRLBrake",
    61: "DRLBrakeIndicatorLeft", 62: "DRLBrakeIndicatorRight", 63: "DRLIndicatorLeft",
    64: "DRLIndicatorRight", 65: "SidelightIndicatorBrakeLeft",
    66: "SidelightIndicatorBrakeRight", 67: "SidelightIndicatorLeft",
    68: "SidelightIndicatorRight", 69: "TailBrakeLight", 70: "Null",
}
FH2_MAX_TYPE = 69

# Preset property ids (tags), from the FH2 exe's {name,value} table.
FH2_PRESET_TAGS = [
    "Light_Enabled", "Light_Type", "Light_Colour", "Light_Range", "Light_Intensity",
    "Light_PenumbraAngle", "Light_ConeAngle", "Light_AttenuationProfile",
    "Light_ActivationThreshold", "Light_ActivationTransition", "Light_ShadowType",
    "Light_ProjectedTexture", "Glow_Enabled", "Glow_Size", "Glow_ZoomCompensation",
    "Glow_PerspectiveCompensation", "Glow_Brightness", "Glow_Colour", "Glow_PrimaryBrightness",
    "Glow_PrimaryFalloffStart", "Glow_PrimaryFalloffEnd", "Glow_SecondaryBrightness",
    "Glow_SecondaryFalloffStart", "Glow_SecondaryFalloffEnd", "Glow_OcclusionFalloffPower",
    "Glow_ActivationThreshold", "Glow_ActivationTransition", "Glow_Element_GlowBrightness",
    "Glow_Element_GlowColourContribution", "Glow_Element_GlowColour",
    "Glow_Element_GlowRelativeSize", "Glow_Element_GlowGamma",
    "Glow_Element_GlowBrightnessFalloffProfile", "Glow_Element_GlowBrightnessFalloffStart",
    "Glow_Element_GlowBrightnessFalloffEnd", "Glow_Element_GlowPeakBrightness",
    "Glow_Element_GlowScreenSizePeakLimit", "Glow_Element_GlowThreshold",
    "Glow_Element_FlareBrightness", "Glow_Element_FlareColourContribution",
    "Glow_Element_FlareColour", "Glow_Element_FlareRelativeSize", "Glow_Element_FlareGamma",
    "Glow_Element_FlareBrightnessFalloffProfile", "Glow_Element_FlareBrightnessFalloffStart",
    "Glow_Element_FlareBrightnessFalloffEnd", "Glow_Element_FlareSizeClip",
    "Glow_Element_StreakBrightness", "Glow_Element_StreakColourContribution",
    "Glow_Element_StreakColour", "Glow_Element_StreakRelativeSize", "Glow_Element_StreakGamma",
    "Glow_Element_StreakBrightnessFalloffProfile", "Glow_Element_StreakBrightnessFalloffStart",
    "Glow_Element_StreakBrightnessFalloffEnd", "Glow_Element_StreakAspectY",
    "Glow_Element_StreakOrientation", "Glow_Occlusion_ConeAngle", "Glow_Occlusion_Radius",
    "Glow_Occlusion_PushOut", "Glow_Occlusion_DistantPushOut", "Glow_DistanceFadeStart",
    "Glow_DistanceFadeEnd", "Glow_DistanceFadeAmount",
]
FH2_MAX_TAG = len(FH2_PRESET_TAGS) - 1          # 63
FH2_LIGHT_SHAPES = {0: "Point", 1: "Spot", 2: "PointAmbient", 3: "SpotSimple"}  # tag 1 values
COLOUR_TAGS = (0x02, 0x11, 0x1D, 0x28, 0x31)

# ---------------------------------------------------------------- data classes
Vec4 = Tuple[float, float, float, float]


@dataclass
class Attachment:
    path: str
    bone: int = 1            # s16: index into the car instance's bone-matrix palette; <0 = none


@dataclass
class Light:
    preset: int              # FH2: preset index; FH6: preset key hash
    type: int
    sub: int
    attach: int
    pos0: Vec4
    rot0: Vec4
    pos1: Vec4
    rot1: Vec4


@dataclass
class LodOverride:
    lod: int
    light: int
    pos0: Vec4
    rot0: Vec4
    pos1: Vec4
    rot1: Vec4


@dataclass
class LightsFile:
    version: int = 1
    attachments: List[Attachment] = field(default_factory=list)
    lights: List[Light] = field(default_factory=list)
    lod_overrides: List[LodOverride] = field(default_factory=list)
    has_magic: bool = True


@dataclass
class PresetsFile:
    version: int = 1
    keys: Optional[List[int]] = None                         # version >= 2 only
    entries: List[List[Tuple[int, bytes]]] = field(default_factory=list)


# ---------------------------------------------------------------- Lights.bin
def parse_lights(b: bytes) -> LightsFile:
    o = 0
    lf = LightsFile()
    first = struct.unpack_from("<I", b, 0)[0]
    if first == LIGHTS_MAGIC:
        lf.version = struct.unpack_from("<I", b, 4)[0]
        o = 8
    else:                    # FH2 reader: no magic -> version 0, no LOD overrides
        lf.version = 0
        lf.has_magic = False
    na = struct.unpack_from("<I", b, o)[0]; o += 4
    for _ in range(na):
        n = struct.unpack_from("<I", b, o)[0]; o += 4
        path = b[o:o + n].decode("latin1"); o += n
        bone = struct.unpack_from("<h", b, o)[0]; o += 2
        lf.attachments.append(Attachment(path, bone))
    nl = struct.unpack_from("<I", b, o)[0]; o += 4
    for _ in range(nl):
        preset, tw, att = struct.unpack_from("<III", b, o)
        v = struct.unpack_from("<16f", b, o + 12)
        lf.lights.append(Light(preset, tw & 0xFFFF, tw >> 16, att,
                               v[0:4], v[4:8], v[8:12], v[12:16]))
        o += 76
    if lf.version >= 1:
        nr = struct.unpack_from("<I", b, o)[0]; o += 4
        for _ in range(nr):
            lod, li = struct.unpack_from("<II", b, o)
            v = struct.unpack_from("<16f", b, o + 8)
            lf.lod_overrides.append(LodOverride(lod, li, v[0:4], v[4:8], v[8:12], v[12:16]))
            o += 72
    if o != len(b):
        raise ValueError("Lights.bin: %d trailing bytes" % (len(b) - o))
    return lf


def build_lights(lf: LightsFile) -> bytes:
    out = bytearray()
    if lf.has_magic or lf.version >= 1:
        out += struct.pack("<II", LIGHTS_MAGIC, lf.version)
    out += struct.pack("<I", len(lf.attachments))
    for a in lf.attachments:
        p = a.path.encode("latin1")
        out += struct.pack("<I", len(p)) + p + struct.pack("<h", a.bone)
    out += struct.pack("<I", len(lf.lights))
    for l in lf.lights:
        out += struct.pack("<III", l.preset, (l.type & 0xFFFF) | ((l.sub & 0xFFFF) << 16), l.attach)
        out += struct.pack("<16f", *l.pos0, *l.rot0, *l.pos1, *l.rot1)
    if lf.version >= 1:
        out += struct.pack("<I", len(lf.lod_overrides))
        for r in lf.lod_overrides:
            out += struct.pack("<II", r.lod, r.light)
            out += struct.pack("<16f", *r.pos0, *r.rot0, *r.pos1, *r.rot1)
    return bytes(out)


# ---------------------------------------------------------------- LightPresets.bin
def parse_presets(b: bytes) -> PresetsFile:
    if b[:4] != b"LDFB":
        raise ValueError("LightPresets.bin: bad magic %r" % b[:4])
    total, ver, n = struct.unpack_from("<III", b, 4)
    if total != len(b):
        raise ValueError("LightPresets.bin: size field %d != file size %d" % (total, len(b)))
    o = 16
    pf = PresetsFile(version=ver)
    if ver >= 2:
        pf.keys = list(struct.unpack_from("<%dI" % n, b, o)); o += 4 * n
    for _ in range(n):
        size, nf = struct.unpack_from("<II", b, o)
        p = o + 8
        fields = []
        for _ in range(nf):
            tag, ln = b[p], b[p + 1]
            fields.append((tag, bytes(b[p + 2:p + 2 + ln])))
            p += 2 + ln
        if p > o + size:
            raise ValueError("LightPresets.bin: entry overruns its size")
        pf.entries.append(fields)
        o += size
    if o != len(b):
        raise ValueError("LightPresets.bin: %d trailing bytes" % (len(b) - o))
    return pf


def build_entry(fields: List[Tuple[int, bytes]]) -> bytes:
    body = bytearray()
    for tag, val in fields:
        if len(val) > 255:
            raise ValueError("preset field 0x%x too long" % tag)
        body += bytes((tag, len(val))) + val
    size = 8 + len(body)
    pad = (-size) % 4
    return struct.pack("<II", size + pad, len(fields)) + bytes(body) + b"\0" * pad


def build_presets(pf: PresetsFile) -> bytes:
    body = bytearray()
    if pf.version >= 2:
        keys = pf.keys or []
        if len(keys) != len(pf.entries):
            raise ValueError("key count != entry count")
        body += struct.pack("<%dI" % len(keys), *keys)
    for e in pf.entries:
        body += build_entry(e)
    total = 16 + len(body)
    return b"LDFB" + struct.pack("<III", total, pf.version, len(pf.entries)) + bytes(body)


# ---------------------------------------------------------------- helpers
def _f(v: bytes) -> float:
    return struct.unpack("<f", v)[0]


def _u(v: bytes) -> int:
    return struct.unpack("<I", v)[0]


def preset_kind(fields) -> str:
    """'G' = glow/flare preset (has Glow_Enabled), 'S' = light-source-only (spot) preset."""
    return "G" if any(t == 0x0C for t, _ in fields) else "S"


def preset_colour(fields) -> Optional[Tuple[float, float, float]]:
    d = dict(fields)
    for t in (0x11, 0x02):
        if t in d and len(d[t]) == 12:
            return struct.unpack("<3f", d[t])
    return None


def _norm_path(p: str) -> str:
    return p.replace("/", "\\").lower()


def model_rel(path: str) -> str:
    """'game:\\media\\cars\\<car>\\scene\\exterior\\x.modelbin' -> 'exterior\\x.modelbin'"""
    p = _norm_path(path)
    i = p.find("\\scene\\")
    return p[i + 7:] if i >= 0 else p.split("\\")[-1]


def model_name(path: str) -> str:
    return _norm_path(path).split("\\")[-1]


# ---------------------------------------------------------------- FH6 -> FH2 light records
# FH6 controller values that differ from FH2 (data-proved on the 165 shared cars):
#   FH6 70 -> FH2 20/21 (turn indicator; FH2 has one type per side, x>0 = right = 20), 22 (hazards) within
#   TURN_MIDDLE of the middle: the F12tdf's rain light (12 at x 0) blinked with both turn signals
TURN_MIDDLE = 0.1  # metres, as fh6_model's
#   FH6 71 -> FH2 17 (HighBeam), FH6 17 -> FH2 37 (HighBeamSep)
FH6_TYPE_REMAP = {71: 17, 17: 37}
# (type, sub) pairs that FH2's own cars use with spot ('S') presets
FH2_SPOT_ROLES = {(13, 1), (13, 2), (17, 1), (17, 2), (12, 1), (12, 2), (69, 2)}
HEADLIGHT_BEAM_TYPES = {12, 13, 17}
# a lamp's one always-on spot of these types is its beam (convert_car(): a mod car's headlight and high beam)
LONE_BEAM_TYPES = {13, 17}
# FH6 spot-only lamps of these types get an FH2 glow instead (FH2 reverse lamps are glows)
SPOT_TO_GLOW = {1}


def map_light_type(t6: int, sub6: int, x: float, attach_path: str, kind: str,
                   spot_policy: str = "fh2") -> Optional[Tuple[int, int]]:
    """Return FH2 (type, sub) for an FH6 light, or None to drop it."""
    if t6 == 70:
        t = 20 if x > TURN_MIDDLE else 21 if x < -TURN_MIDDLE else 22
    else:
        t = FH6_TYPE_REMAP.get(t6, t6)
    if t > FH2_MAX_TYPE:
        return None
    sub = sub6
    if kind == "S":
        if sub == 0:
            # FH6 runs some spot lights always (sub 0); FH2 only runs lone spots in the sub-2 set
            # (69 s2 brake spot). Under 'fh2' only brake/tail spots survive (interior SpotSimple,
            # plate, reverse and light-bar spots are FH6-only features).
            if spot_policy == "fh2" and t not in (0, 32, 69):
                return None
            sub = 2
        if spot_policy == "fh2" and (t, sub) not in FH2_SPOT_ROLES and t not in (0, 32):
            return None
    return t, sub


# ---------------------------------------------------------------- preset tables
_TABLES_CACHE = None
TABLES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fh6_lights_tables.json")


def load_tables(path: Optional[str] = None) -> dict:
    global _TABLES_CACHE
    if path is None and _TABLES_CACHE is not None:
        return _TABLES_CACHE
    p = path or TABLES_FILE
    if not os.path.exists(p):  # without it every preset would be FH6's own values, which FH2 can't use
        raise FileNotFoundError(f"{p}: the FH2 light templates (fh6_lights_tables.json) are missing")
    with open(p, "r", encoding="utf-8") as f:
        t = json.load(f)
    t["_templates"] = [[(int(tag), bytes.fromhex(v)) for tag, v in tpl] for tpl in t["templates"]]
    if path is None:
        _TABLES_CACHE = t
    return t


def content_key(fields) -> str:
    import hashlib
    return hashlib.md5(build_entry(fields)).hexdigest()[:12]


# roles FH2 never uses: borrow the template of a similar FH2 role and recolour it
ROLE_BORROW = {47: 13, 12: 13, 25: 48, 49: 20, 50: 20, 51: 20, 52: 20, 11: 13, 16: 15,
               22: 20, 31: 13, 46: 15, 60: 69, 63: 15, 64: 15, 67: 15, 68: 15,
               0: 69, 32: 69, 1: 13}


def _colour_dist(a, b):
    if a is None or b is None:
        return 0.0
    return sum((x - y) ** 2 for x, y in zip(a, b))


def _recolour(fields, rgb):
    if rgb is None:
        return fields
    v = struct.pack("<3f", *rgb)
    return [(t, v if (t in COLOUR_TAGS and len(val) == 12 and t != 0x1D) else val) for t, val in fields]


# A lamp's row of glows FH6 draws as one light, as FH2's own LED lamps have them (since 2026-12-16; FH2_LED_ROWS=0
# leaves the rows as the tables chose). FH6 lays most tail, brake, turn and daytime lamps' glows in a row whose glows
# overlap: their spacing is under a fifth of their Glow_Size on 451 of 494 such lamps over 161 FH6 cars, and FH6's
# large soft glows make the lamp one piece. The presets the tables chose for some of them are FH2's lone bulb glows
# (the M2 Competition's: size 0.045, peak 0.72), each drawn as a bright blob: a lamp of points (seen in game
# 2026-12-16). FH2 can't draw FH6's kind of glow: tried on the Furai the same day, its soft glows showed their cores as
# dots, at FH6's size (a tenth) they flooded the back of the car red (FH2 doesn't share a glow's light over its size),
# and laid closer at FH2's size each still showed as a dot. FH2's own LED lamps (the BMW M235i's light bars, the
# One-77, the V12 Vantage S) do it the other way: small glows whose peak is capped (Glow_Element_GlowPeakBrightness
# 0.0001), so they all but vanish up close and the lit lamp itself gives the look. So such a row gets FH2's commonest
# capped preset of its light type on its own lamps with three or more glows (fh2_led_glows.json), in the lamp's
# colour, where FH6 has its glows.
LED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fh2_led_glows.json")
LED_RATIO = 0.2     # FH6's spacing over its Glow_Size: at or under this its glows overlap
# A faint wide halo over such a lamp, standing in for FH6's bloom (since 2026-12-16; FH2_LAMP_HALO=0 leaves it
# out). FH6 spreads a glow's light over its size and blooms the picture wide, so its lamps sit in a soft
# haze; FH2 adds each glow at full strength, and FH6's halo size (at FH2's scale, a tenth) on every glow flooded the
# back of the car red. So a few halos only, HALO_SPACE of their size apart over the lamp's glows (each FH6 glow
# within that of one), at FH6's size scaled by HALO_SCALE, with HALO_LIGHT the light of that flood for each FH6 glow
# (light: brightness times the square of the size), and their peak capped (Glow_Element_GlowPeakBrightness, the
# setting that hides FH2's LED glows up close) at HALO_CAP of their brightness, so that the middle may stay flat
# rather than show a spot. It does: on the Furai and the M2 Competition in game, 2026-12-16, a soft glow round the
# lamp ("They look much better").
HALO_SCALE = 0.1    # FH2's Glow_Size for FH6's
HALO_SIZES = (0.1, 0.3)   # and within these
HALO_FROM = 1.0     # only over lamps whose FH6 glows are at least this large (its haze: sizes 1 to 2.6; its usual
                    # glow, 0.4, makes no haze)
HALO_SPACE = 0.5    # halos this times their size apart at most
HALO_LIGHT = 0.029 * 0.22 ** 2 / 20  # a twentieth of the flood's light for each FH6 glow (0.029 bright, 22 cm)
HALO_CAP = 0.5      # their peak capped at this times their brightness
HALO_CAR = 256      # no halos past this many lights on the car
_LED = None


def lamp_halo_on() -> bool:
    return os.environ.get("FH2_LAMP_HALO", "1").strip() != "0"


def _spread(p, r):
    """Points of p, each of p within r of one (farthest first)."""
    import numpy as np
    chosen = [int(np.argmax(np.linalg.norm(p - p.mean(0), axis=1)))]
    near = np.linalg.norm(p - p[chosen[0]], axis=1)
    while near.max() > r:
        j = int(np.argmax(near))
        chosen.append(j)
        near = np.minimum(near, np.linalg.norm(p - p[j], axis=1))
    return p[chosen]


def led_presets() -> Dict[int, List[Tuple[int, bytes]]]:
    global _LED
    if _LED is None:
        with open(LED_FILE) as f:
            _LED = {int(k): _fields_of(bytes.fromhex(v)) for k, v in json.load(f).items() if not k.startswith("_")}
    return _LED


def led_rows_on() -> bool:
    return os.environ.get("FH2_LED_ROWS", "1").strip() != "0"


def led_rows(out: "LightsFile", presets_out: list, preset_index: dict, size6: Dict[int, float],
             halo: Optional[bool] = None) -> List[str]:
    """Each lamp's row of glows FH6 draws as one light (see LED_RATIO) given FH2's LED glow of its light type.
    out, presets_out, preset_index: convert_car()'s, changed in place; size6: {an index into out.lights: FH6's
    Glow_Size of that glow}. A lamp is the glows of one model, light type and sub-type on one side of the car; its
    glows stay where they are. With halo (None: as FH2_LAMP_HALO says) each such lamp also gets a faint wide halo
    (HALO_SCALE). Presets no light uses any more are dropped. Returns notes."""
    import numpy as np
    led = led_presets()
    groups: Dict[tuple, List[int]] = {}
    for i, l in enumerate(out.lights):
        if i in size6 and l.type in led and size6[i] > 0:
            groups.setdefault((l.attach, l.type, l.sub, _side(l.pos0[0])), []).append(i)
    notes, lamps = [], []
    for (att, t, sub, side), idx in sorted(groups.items()):
        p = np.array([out.lights[i].pos0[:3] for i in idx])
        uniq = np.unique(np.round(p, 4), axis=0)
        if len(uniq) < 2:
            continue
        d = np.linalg.norm(uniq[:, None] - uniq[None], axis=2) + np.eye(len(uniq)) * 9
        gap6 = float(np.median(d.min(1)))
        s6 = float(np.median([size6[i] for i in idx]))
        if gap6 / s6 > LED_RATIO:
            continue  # FH6's glows are apart: points it means as points
        before = dict(presets_out[out.lights[idx[0]].preset])
        fields = _recolour(led[t], preset_colour(presets_out[out.lights[idx[0]].preset]))
        enc = build_entry(fields)
        if enc not in preset_index:
            preset_index[enc] = len(presets_out)
            presets_out.append(fields)
        for i in idx:
            out.lights[i].preset = preset_index[enc]
        notes.append("%s light %d at x %+.2f: %d glows %.1f cm apart (FH6's size %.2g), FH2's LED glow (size %.3g) "
                     "for the preset of size %.3g, peak %.3g"
                     % (out.attachments[att].path.replace("\\", "/").split("/")[-1].rsplit(".", 1)[0], t,
                        float(p[:, 0].mean()), len(idx), gap6 * 100, s6, _f(dict(led[t])[0x0D]),
                        _f(before.get(0x0D, bytes(4))), _f(before.get(0x23, bytes(4)))))
        size_h = min(HALO_SIZES[1], max(HALO_SIZES[0], HALO_SCALE * s6))
        if s6 >= HALO_FROM:
            lamps.append((t, preset_colour(fields), idx, p, size_h, att))
    if halo if halo is not None else lamp_halo_on():
        kinds: Dict[tuple, list] = {}
        for t, colour, idx, p, size_h, att in lamps:
            at = _spread(p, HALO_SPACE * size_h)
            kinds.setdefault((t, colour), []).append((idx, at, size_h, HALO_LIGHT * len(idx) / (len(at) * size_h ** 2), att))
        for (t, colour), group in sorted(kinds.items()):
            if len(out.lights) + sum(len(g[1]) for g in group) > HALO_CAR:
                notes.append("light %d: no halo (the car would pass %d lights)" % (t, HALO_CAR))
                continue
            size_h = float(np.median([g[2] for g in group]))
            bright = float(np.median([g[3] for g in group]))  # bri x prim x element, as the game multiplies them
            base = dict(led[t])
            lit = _f(base[0x10]) * _f(base[0x12])
            swap = {0x0D: size_h, 0x1E: 1.0, 0x1B: bright / lit, 0x23: HALO_CAP * bright, 0x26: 0.0, 0x2F: 0.0}
            fields = [(tag, struct.pack("<f", swap[tag]) if tag in swap else v) for tag, v in _recolour(led[t], colour)]
            enc = build_entry(fields)
            if enc not in preset_index:
                preset_index[enc] = len(presets_out)
                presets_out.append(fields)
            for idx, at, _, _, att in group:
                first = out.lights[idx[0]]
                for q in at:
                    off = tuple(float(x) for x in q) + (first.pos0[3],)
                    out.lights.append(Light(preset_index[enc], first.type, first.sub, first.attach, off, first.rot0,
                                            tuple(float(x) + (b - a) for x, a, b in zip(q, first.pos0[:3], first.pos1[:3])) + (first.pos1[3],),
                                            first.rot1))
                notes.append("%s light %d: %d halo(s) of size %.3g over its %d glows, %.2g bright, peak capped at %.2g"
                             % (out.attachments[att].path.replace("\\", "/").split("/")[-1].rsplit(".", 1)[0], t,
                                len(at), size_h, len(idx), bright, HALO_CAP * bright))
    used = sorted({l.preset for l in out.lights})
    if len(used) < len(presets_out):
        renum = {old: new for new, old in enumerate(used)}
        kept = [presets_out[i] for i in used]
        presets_out[:] = kept
        preset_index.clear()
        preset_index.update({build_entry(f): i for i, f in enumerate(kept)})
        for l in out.lights:
            l.preset = renum[l.preset]
    return notes


def direct_preset(fields6) -> List[Tuple[int, bytes]]:
    """Fallback: keep only tags FH2 knows and clamp enum values FH2 does not have.
    Values stay in FH6 units (FH6 spot intensities are ~1000x FH2's), so prefer templates."""
    out = []
    for tag, v in fields6:
        if tag > FH2_MAX_TAG:
            continue
        if tag == 0x01 and len(v) == 4 and _u(v) not in FH2_LIGHT_SHAPES:
            v = struct.pack("<I", 1)
        if tag == 0x0A and len(v) == 4:
            v = struct.pack("<I", 0)          # FH2 car lights never use shadows
        out.append((tag, v))
    return out


def choose_fh2_preset(h6: int, fields6, t2: int, sub2: int, tables: dict,
                      mode: str = "template") -> Tuple[List[Tuple[int, bytes]], str]:
    """Pick the FH2 preset for one converted light. Returns (fields, how)."""
    if mode == "direct" or not tables.get("_templates"):
        return direct_preset(fields6), "direct"
    tpls = tables["_templates"]
    kind = preset_kind(fields6)
    k = "%08x|%d|%d" % (h6, t2, sub2)
    if k in tables["by_hash_role"]:
        return tpls[tables["by_hash_role"][k]], "hash+role"
    ck = "%s|%d|%d" % (content_key(fields6), t2, sub2)
    if ck in tables["by_content_role"]:
        return tpls[tables["by_content_role"][ck]], "content+role"
    col = preset_colour(fields6)
    for role_t, how in ((t2, "role"), (ROLE_BORROW.get(t2), "borrowed-role")):
        if role_t is None:
            continue
        cands = tables["by_role"].get("%d|%d|%s" % (role_t, sub2, kind)) or \
            tables["by_role"].get("%d|%d|%s" % (role_t, 0 if kind == "G" else 2, kind))
        if cands:
            best = min(cands[:8], key=lambda i: _colour_dist(preset_colour(tpls[i]), col))
            f = tpls[best]
            if how == "borrowed-role":
                f = _recolour(f, col)
            return f, how
    # last resort: any FH2 template of the same kind, nearest colour, recoloured
    same_kind = [i for i, t in enumerate(tpls) if preset_kind(t) == kind]
    if same_kind:
        best = min(same_kind, key=lambda i: _colour_dist(preset_colour(tpls[i]), col))
        return _recolour(tpls[best], col), "any-template"
    return direct_preset(fields6), "direct"


# ---------------------------------------------------------------- the conversion
ModelMap = Union[Callable[[str], Optional[str]], Dict[str, Optional[str]], None]


def qmul(a, b):
    """Quaternion product (x, y, z, w): turning by it turns by b, then by a."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def quat_of(m) -> Tuple[float, float, float, float]:
    """The quaternion (x, y, z, w) of a 3x3 rotation matrix (nested rows; column vectors: v' = m v)."""
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0:
        r = math.sqrt(t + 1.0) * 2
        return ((m[2][1] - m[1][2]) / r, (m[0][2] - m[2][0]) / r, (m[1][0] - m[0][1]) / r, 0.25 * r)
    if m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        r = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        return (0.25 * r, (m[0][1] + m[1][0]) / r, (m[0][2] + m[2][0]) / r, (m[2][1] - m[1][2]) / r)
    if m[1][1] > m[2][2]:
        r = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        return ((m[0][1] + m[1][0]) / r, 0.25 * r, (m[1][2] + m[2][1]) / r, (m[0][2] - m[2][0]) / r)
    r = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
    return ((m[0][2] + m[2][0]) / r, (m[1][2] + m[2][1]) / r, 0.25 * r, (m[1][0] - m[0][1]) / r)


def _lookup_model(model_path_map: ModelMap, p6: str) -> Optional[str]:
    if model_path_map is None:
        return p6
    if callable(model_path_map):
        return model_path_map(p6)
    for key in (p6, _norm_path(p6), model_rel(p6), model_name(p6)):
        if key in model_path_map:
            return model_path_map[key]
    return None


def _side(x: float) -> int:
    """Which side of the car a light is on: -1 left, 1 right, 0 on its middle (within 10 cm)."""
    return 0 if abs(x) < 0.1 else (1 if x > 0 else -1)


def convert_car(fh6_lights: bytes, fh6_presets: bytes, model_path_map: ModelMap = None, *,
                bone_policy: str = "body", bone_map: Optional[Dict[int, int]] = None,
                spot_policy: str = "fh2", merge_duplicates: bool = True,
                preset_mode: str = "template", tables: Optional[dict] = None,
                bone_turn: Optional[Dict[int, Tuple[float, float, float, float]]] = None,
                led_rows: Optional[bool] = None):
    """Convert one FH6 car's Lights.bin + LightPresets.bin to FH2's.

    model_path_map: FH6 model path -> FH2 pack model path (callable or dict keyed by the full
        path, the lower-cased path, the path after '\\scene\\', or the file name). A result of
        None drops the attachment and every light/LOD override on it. None (the argument) keeps
        the FH6 paths unchanged.
    bone_policy: 'body' (FH6 bone 1 -> 1, anything else -> bone_map or 1), 'keep' (copy FH6
        value), 'none' (-1 everywhere: lights never follow a bone).
    spot_policy: 'fh2' keeps only the spot lights FH2's own cars have (headlight beams 13/17
        sub 1/2, brake spot 69 sub 2); 'keep' keeps every FH6 spot light (sub 0 -> 2).
    merge_duplicates: FH6 often stacks two glow presets (near + far fade) on one light with
        identical type and transforms; FH2 has one record there. Also keeps one sub-2 beam
        per lamp/type (FH6 adds fill spots there).
    preset_mode: 'template' (FH2 stock presets chosen via lights_tables.json) or 'direct'.
    bone_turn: {FH6 bone index: quaternion} turning the rotations of the lights on that bone (and their LOD
        overrides) from FH6's bone frame into the pack bone's: its rest orientation relative to the pack's (a
        light's rotation is in its bone's frame). Positions are car space in both and stay.
    led_rows: give rows FH6 draws as one light FH2's LED glows (led_rows()); None: as FH2_LED_ROWS says.
    Returns (lights_bytes, presets_bytes, report dict).
    """
    tables = tables if tables is not None else load_tables()
    L6 = parse_lights(fh6_lights)
    P6 = parse_presets(fh6_presets)
    if P6.keys is None:
        raise ValueError("expected an FH6 (version >= 2) LightPresets.bin")
    preset_by_key = dict(zip(P6.keys, P6.entries))
    rep = {"dropped_no_model": 0, "dropped_type": 0, "dropped_spot": 0, "merged": 0,
           "dropped_extra_beam": 0,
           "unknown_preset": 0, "preset_how": {}, "lights_in": len(L6.lights)}

    # attachments (two FH6 models mapped to one FH2 path share one attachment)
    amap = {}
    by_path = {}
    out = LightsFile(version=1)
    for i, a in enumerate(L6.attachments):
        p2 = _lookup_model(model_path_map, a.path)
        if p2 is None:
            continue
        if bone_policy == "keep":
            bone = a.bone
        elif bone_policy == "none":
            bone = -1
        else:
            bone = 1 if a.bone == 1 else (bone_map.get(a.bone, 1) if bone_map else 1)
        key = _norm_path(p2)
        if key not in by_path:
            by_path[key] = len(out.attachments)
            out.attachments.append(Attachment(p2, bone))
        amap[i] = by_path[key]

    # lamps (attachments) that already carry an FH6 glow of a given type
    glow_types = set()
    for l in L6.lights:
        f6 = preset_by_key.get(l.preset)
        if f6 is not None and preset_kind(f6) == "G":
            glow_types.add((l.attach, l.type))
    glow_types_car = {t for a, t in glow_types}
    spot_glow_done = set()
    # the types (headlight, high beam) the car has FH6's short and long beam of (sub 1 and 2 spots). A mod car can
    # have one spot per lamp that is always on instead (sub 0: an M4 GT3 mod's two headlights, a 70 degree cone 65 m
    # long), which the 'fh2' policy left out as an FH6-only light: the lamps glowed and lit nothing. On a car with no
    # beams of the type, a sub 0 spot of it that points forward is the lamp's beam: made FH2's short and long beam,
    # both, where it is (LONE_BEAM_TYPES). A car with beams keeps its sub 0 spots out as before: the game's cars
    # have them for the cabin and the number plate, lit with the headlights
    beam_types = set()
    for l in L6.lights:
        f6 = preset_by_key.get(l.preset)
        if f6 is not None and preset_kind(f6) == "S" and l.sub in (1, 2):
            beam_types.add(FH6_TYPE_REMAP.get(l.type, l.type))
    lone_done = set()

    # lights
    presets_out: List[List[Tuple[int, bytes]]] = []
    preset_index: Dict[bytes, int] = {}
    lmap = {}
    seen_glow = {}
    seen_beam = {}
    size6 = {}  # {an index into out.lights: FH6's Glow_Size of that glow} (led_rows())
    for i, l in enumerate(L6.lights):
        if l.attach not in amap:
            rep["dropped_no_model"] += 1
            continue
        f6 = preset_by_key.get(l.preset)
        if f6 is None:
            rep["unknown_preset"] += 1
            continue
        kind = preset_kind(f6)
        if (kind == "S" and l.type in SPOT_TO_GLOW and spot_policy == "fh2"
                and preset_mode == "template" and l.type not in glow_types_car
                and (l.attach, l.type) not in spot_glow_done):
            spot_glow_done.add((l.attach, l.type))
            # FH6 lights some reverse lamps with a spot only; FH2 gives every reverse lamp a glow
            kind = "G"
            f6 = [(0x0C, b"\x01")] + [(t, v) for t, v in f6 if t in (0x02, 0x11)]
            rep["spot_to_glow"] = rep.get("spot_to_glow", 0) + 1
        t6 = FH6_TYPE_REMAP.get(l.type, l.type)
        if (kind == "S" and l.sub == 0 and spot_policy == "fh2" and t6 in LONE_BEAM_TYPES and t6 not in beam_types
                and 1 - 2 * (l.rot0[0] ** 2 + l.rot0[1] ** 2) > 0.5):  # (its +Z, the way it shines: forward)
            if (l.attach, t6, _side(l.pos0[0])) in lone_done:
                rep["dropped_extra_beam"] += 1
                continue
            lone_done.add((l.attach, t6, _side(l.pos0[0])))
            rep["lone_beam"] = rep.get("lone_beam", 0) + 1
            r0, r1 = tuple(l.rot0), tuple(l.rot1)
            turn = (bone_turn or {}).get(L6.attachments[l.attach].bone)
            if turn is not None:
                r0, r1 = qmul(turn, r0), qmul(turn, r1)
                rep["turned"] = rep.get("turned", 0) + 1
            lmap[i] = len(out.lights)
            for sub2 in (1, 2):
                fields, how = choose_fh2_preset(l.preset, f6, t6, sub2, tables, preset_mode)
                # FH2's two headlights differ: the left lamp has the longer, narrower beams (18 m, and 120 m at 88
                # degrees), the right the shorter, wider ones (15 m, and 50 m at 99 degrees). The same here, of the
                # role's templates, in the colour nearest the mod's
                pool = (tables.get("by_role", {}).get("%d|%d|S" % (t6, sub2)) or [])[:8] if preset_mode == "template" else []
                reach = {j: _f(dict(tables["_templates"][j]).get(0x03, bytes(4))) for j in pool}
                if reach:
                    want = (max if l.pos0[0] < 0 else min)(reach.values())
                    col = preset_colour(f6)
                    best = min((j for j in pool if reach[j] == want),
                               key=lambda j: _colour_dist(preset_colour(tables["_templates"][j]), col))
                    fields, how = tables["_templates"][best], "role"
                rep["preset_how"][how] = rep["preset_how"].get(how, 0) + 1
                enc = build_entry(fields)
                if enc not in preset_index:
                    preset_index[enc] = len(presets_out)
                    presets_out.append(fields)
                out.lights.append(Light(preset_index[enc], t6, sub2, amap[l.attach], tuple(l.pos0), r0, tuple(l.pos1), r1))
            continue
        m = map_light_type(l.type, l.sub, l.pos0[0], L6.attachments[l.attach].path, kind, spot_policy)
        if m is None:
            rep["dropped_spot" if kind == "S" else "dropped_type"] += 1
            continue
        t2, sub2 = m
        if merge_duplicates:
            sig = (l.attach, t2, sub2, kind, tuple(round(v, 4) for v in l.pos0 + l.rot0 + l.pos1 + l.rot1))
            if sig in seen_glow:
                rep["merged"] += 1
                lmap[i] = seen_glow[sig]
                continue
            if kind == "S" and sub2 == 2 and spot_policy == "fh2" and t2 in HEADLIGHT_BEAM_TYPES:
                # one main beam for each lamp: FH6 often hangs both sides' beams on one lamp's model (the
                # Temerario's, both on headlightL_a), so the side of the car it is on is part of which lamp it is.
                # Without it the right headlamp lit up and cast nothing on the road (2026-12-15)
                bk = (l.attach, t2, _side(l.pos0[0]))
                d = dict(f6)
                is_main = (len(d.get(0x01, b"")) == 4 and _u(d[0x01]) == 1
                           and len(d.get(0x0B, b"")) > 1)
                if not is_main or bk in seen_beam:
                    rep["dropped_extra_beam"] += 1
                    continue
                seen_beam[bk] = True
        fields, how = choose_fh2_preset(l.preset, f6, t2, sub2, tables, preset_mode)
        rep["preset_how"][how] = rep["preset_how"].get(how, 0) + 1
        enc = build_entry(fields)
        if enc not in preset_index:
            preset_index[enc] = len(presets_out)
            presets_out.append(fields)
        lmap[i] = len(out.lights)
        if kind == "G" and len(dict(f6).get(0x0D, b"")) == 4:
            size6[len(out.lights)] = _f(dict(f6)[0x0D])
        if merge_duplicates:
            seen_glow[sig] = len(out.lights)
        r0, r1 = tuple(l.rot0), tuple(l.rot1)
        turn = (bone_turn or {}).get(L6.attachments[l.attach].bone)
        if turn is not None:
            r0, r1 = qmul(turn, r0), qmul(turn, r1)
            rep["turned"] = rep.get("turned", 0) + 1
        out.lights.append(Light(preset_index[enc], t2, sub2, amap[l.attach],
                                tuple(l.pos0), r0, tuple(l.pos1), r1))

    for r in L6.lod_overrides:
        if r.light in lmap and 1 <= r.lod <= 5:
            r0, r1 = tuple(r.rot0), tuple(r.rot1)
            turn = (bone_turn or {}).get(L6.attachments[L6.lights[r.light].attach].bone) \
                if r.light < len(L6.lights) and L6.lights[r.light].attach < len(L6.attachments) else None
            if turn is not None:
                r0, r1 = qmul(turn, r0), qmul(turn, r1)
            out.lod_overrides.append(LodOverride(r.lod, lmap[r.light], r.pos0, r0, r.pos1, r1))

    if preset_mode == "template" and (led_rows if led_rows is not None else led_rows_on()):
        rep["led_rows"] = globals()["led_rows"](out, presets_out, preset_index, size6)

    # drop attachments no light uses (FH2's files never list unused models)
    used = sorted({l.attach for l in out.lights})
    remap = {old: new for new, old in enumerate(used)}
    out.attachments = [out.attachments[i] for i in used]
    for l in out.lights:
        l.attach = remap[l.attach]
    rep["lights_out"] = len(out.lights)
    rep["presets_out"] = len(presets_out)
    lights_b = build_lights(out)
    presets_b = build_presets(PresetsFile(version=1, entries=presets_out))
    return lights_b, presets_b, rep


def fh6_lights_to_fh2(fh6_bytes: bytes, model_path_map: ModelMap, fh6_presets: bytes, **kw) -> bytes:
    """FH6 Lights.bin -> FH2 Lights.bin. Needs the FH6 LightPresets.bin because FH2 references
    presets by index; the indices match fh6_presets_to_fh2(fh6_presets, fh6_bytes, ...)."""
    return convert_car(fh6_bytes, fh6_presets, model_path_map, **kw)[0]


def fh6_presets_to_fh2(fh6_bytes: bytes, fh6_lights: Optional[bytes] = None,
                       model_path_map: ModelMap = None, **kw) -> bytes:
    """FH6 LightPresets.bin (v3) -> FH2 LightPresets.bin (v1).
    With fh6_lights: the presets the converted Lights.bin uses, in its index order (use this for
    a car). Without: every FH6 entry in key order, each converted on its own (role unknown, so
    tags are filtered/clamped but values stay FH6's -- see direct_preset)."""
    if fh6_lights is not None:
        return convert_car(fh6_lights, fh6_bytes, model_path_map, **kw)[1]
    P6 = parse_presets(fh6_bytes)
    return build_presets(PresetsFile(version=1, entries=[direct_preset(e) for e in P6.entries]))


# ---------------------------------------------------------------- Forza Motorsport (2023)
# Its Lights.bin is version 3: a light is the 76 bytes above with its preset word 0xFFFFFFFF, then the preset's
# name (u32 length and the text) and a 16-byte id, and a position's fourth float is 1 where FH2's is 0. The car has
# no LightPresets.bin: the presets are in one file for every car, media\base\cars\_library\lightpresets.bin (LDFB
# version 1, 86 entries with FH6's tags), named in its order by the NAME chunk of lightpresets.bin_debug beside it
# (u32 size, u32 count, an offset each, the texts). All 682 cars' files read so, and use 19 of the 86 names
# (docs/forza-motorsport.md). The types are FH2's numbers up to 69. Its 70 is a headlight's (the lamp's glow, with
# its beam on 13 or on 70 too; 213 cars) and its 71 a lone rear light's (six lights: the 911 GT3 RS's light bar,
# single-seaters' rain lights).
FM_LIGHTS_VERSION = 3
FM_PRESETS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fm_lights_presets.json")
# Forza Motorsport's type -> the FH6 type convert_car() makes the wanted FH2 one from: its 70 FH2's headlight 13,
# its 71 FH2's tail and brake light 69, its high beam 17 FH2's 17 (which is FH6's 71)
FM_TYPE_AS_FH6 = {70: 13, 71: 69, 17: 71}


def is_fm_lights(b: bytes) -> bool:
    """Whether a Lights.bin is Forza Motorsport's (version 3)."""
    return len(b) >= 8 and struct.unpack_from("<II", b, 0) == (LIGHTS_MAGIC, FM_LIGHTS_VERSION)


def parse_lights_fm(b: bytes) -> Tuple[LightsFile, List[str]]:
    """Forza Motorsport's Lights.bin -> (the file as stored, each light's preset name)."""
    if not is_fm_lights(b):
        raise ValueError("not a Forza Motorsport (version 3) Lights.bin")
    lf, names, o = LightsFile(version=FM_LIGHTS_VERSION), [], 8
    na = struct.unpack_from("<I", b, o)[0]; o += 4
    for _ in range(na):
        n = struct.unpack_from("<I", b, o)[0]; o += 4
        path = b[o:o + n].decode("latin1"); o += n
        lf.attachments.append(Attachment(path, struct.unpack_from("<h", b, o)[0])); o += 2
    nl = struct.unpack_from("<I", b, o)[0]; o += 4
    for _ in range(nl):
        preset, tw, att = struct.unpack_from("<III", b, o)
        v = struct.unpack_from("<16f", b, o + 12)
        o += 76
        n = struct.unpack_from("<I", b, o)[0]
        if n > 255:
            raise ValueError("Lights.bin: a preset name of %d bytes at %d" % (n, o))
        names.append(b[o + 4:o + 4 + n].decode("latin1"))
        o += 4 + n + 16
        lf.lights.append(Light(preset, tw & 0xFFFF, tw >> 16, att, v[0:4], v[4:8], v[8:12], v[12:16]))
    nr = struct.unpack_from("<I", b, o)[0]; o += 4
    for _ in range(nr):
        lod, li = struct.unpack_from("<II", b, o)
        v = struct.unpack_from("<16f", b, o + 8)
        lf.lod_overrides.append(LodOverride(lod, li, v[0:4], v[4:8], v[8:12], v[12:16]))
        o += 72
    if o != len(b):
        raise ValueError("Lights.bin: %d trailing bytes" % (len(b) - o))
    return lf, names


def build_fm_presets(presets: bytes, debug: bytes) -> dict:
    """fm_lights_presets.json's contents from Forza Motorsport's shared lightpresets.bin and its _debug file:
    {name: [[tag, hex value], ...]}."""
    pf = parse_presets(presets)
    o = debug.find(b"NAME")
    if debug[:4] != b"LDIB" or o < 0:
        raise ValueError("lightpresets.bin_debug: no LDIB head or NAME chunk")
    n = struct.unpack_from("<I", debug, o + 8)[0]
    if n != len(pf.entries):
        raise ValueError("lightpresets.bin_debug: %d names for %d presets" % (n, len(pf.entries)))
    base = o + 12 + 4 * n
    names = [debug[base + x:debug.index(b"\0", base + x)].decode("latin1")
             for x in struct.unpack_from("<%dI" % n, debug, o + 12)]
    if len(set(names)) != n:
        raise ValueError("lightpresets.bin_debug: a name twice")
    return {nm: [[t, v.hex()] for t, v in e] for nm, e in zip(names, pf.entries)}


def load_fm_presets(path: Optional[str] = None) -> Dict[str, List[Tuple[int, bytes]]]:
    p = path or FM_PRESETS_FILE
    if not os.path.exists(p):
        raise FileNotFoundError(f"{p}: Forza Motorsport's light presets (fm_lights_presets.json) are missing")
    with open(p, "r", encoding="utf-8") as f:
        return {nm: [(int(t), bytes.fromhex(v)) for t, v in e] for nm, e in json.load(f)["presets"].items()}


def fm_lights_as_fh6(lights: bytes, by_name: Optional[dict] = None) -> Tuple[bytes, bytes]:
    """Forza Motorsport's Lights.bin as the pair convert_car() takes: a version 1 Lights.bin whose lights name their
    presets by a key, and a LightPresets.bin of those presets under the keys (1, 2, ... in the order met: FH6's own
    are hashes, none so small). The types are made FH6's (FM_TYPE_AS_FH6) and a position's fourth float 0."""
    lf, names = parse_lights_fm(lights)
    by_name = by_name if by_name is not None else load_fm_presets()
    keys: Dict[str, int] = {}
    for l, nm in zip(lf.lights, names):
        if nm not in by_name:
            raise ValueError("Forza Motorsport's light preset %r is not in fm_lights_presets.json" % nm)
        l.preset = keys.setdefault(nm, len(keys) + 1)
        l.type = FM_TYPE_AS_FH6.get(l.type, l.type)
        l.pos0, l.pos1 = tuple(l.pos0[:3]) + (0.0,), tuple(l.pos1[:3]) + (0.0,)
    for r in lf.lod_overrides:
        r.pos0, r.pos1 = tuple(r.pos0[:3]) + (0.0,), tuple(r.pos1[:3]) + (0.0,)
    lf.version = 1
    return build_lights(lf), build_presets(PresetsFile(version=3, keys=list(keys.values()),
                                                       entries=[by_name[nm] for nm in keys]))


def source_has_lights(lights_path: str, presets_path: str) -> bool:
    """Whether source_pair() has a pair to give: FH6's two files, or Forza Motorsport's Lights.bin alone."""
    if not os.path.isfile(lights_path):
        return False
    if os.path.isfile(presets_path):
        return True
    with open(lights_path, "rb") as f:
        return is_fm_lights(f.read(8))


def source_pair(lights_path: str, presets_path: str) -> Optional[Tuple[bytes, bytes]]:
    """A source car's lights as convert_car() takes them: FH6's two files, or Forza Motorsport's one (which has its
    presets in the game's own file) made the two. None when the car has neither."""
    if not os.path.isfile(lights_path):
        return None
    lights = open(lights_path, "rb").read()
    if os.path.isfile(presets_path):
        return lights, open(presets_path, "rb").read()
    return fm_lights_as_fh6(lights) if is_fm_lights(lights) else None


def car_folder_map(fh2_car_folder: str, keep_missing: bool = True,
                   fh2_models: Optional[set] = None) -> Callable[[str], Optional[str]]:
    """Model map for a pack that keeps FH6's scene layout under its own FH2 car folder:
    'game:\\media\\cars\\<fh6car>\\scene\\X' -> 'game:\\media\\cars\\<fh2_car_folder>\\scene\\X'.
    fh2_models: optional set of the pack's model paths relative to scene\\ (lower-case); a model
    not in it maps to None (its lights are dropped) unless keep_missing is True."""
    def f(p6: str) -> Optional[str]:
        rel = model_rel(p6)
        if fh2_models is not None and rel not in fh2_models and not keep_missing:
            return None
        return "\\".join(["game:", "media", "cars", fh2_car_folder.lower(), "scene", rel])
    return f


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Convert an FH6 car's Lights.bin + LightPresets.bin to FH2's")
    ap.add_argument("fh6_lights"); ap.add_argument("fh6_presets"); ap.add_argument("out_dir")
    ap.add_argument("--car-folder", help="FH2 car folder name for the model paths (default: keep FH6 paths)")
    ap.add_argument("--bone-policy", default="body", choices=["body", "keep", "none"])
    ap.add_argument("--spot-policy", default="fh2", choices=["fh2", "keep"])
    ap.add_argument("--preset-mode", default="template", choices=["template", "direct"])
    ap.add_argument("--no-merge", action="store_true")
    a = ap.parse_args(argv)
    mm = car_folder_map(a.car_folder) if a.car_folder else None
    lb, pb, rep = convert_car(open(a.fh6_lights, "rb").read(), open(a.fh6_presets, "rb").read(), mm,
                              bone_policy=a.bone_policy, spot_policy=a.spot_policy,
                              preset_mode=a.preset_mode, merge_duplicates=not a.no_merge)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "Lights.bin"), "wb") as f:
        f.write(lb)
    with open(os.path.join(a.out_dir, "LightPresets.bin"), "wb") as f:
        f.write(pb)
    print(json.dumps(rep, indent=1))


# ---------------------------------------------------------------- table builder
def build_tables(fh2_cars: Dict[str, Tuple[bytes, bytes]], fh6_cars: Dict[str, Tuple[bytes, bytes]],
                 out_path: Optional[str] = None) -> dict:
    """Learn FH6 preset (hash, FH2 role) -> FH2 stock preset from cars present in both games.
    fh2_cars / fh6_cars: {media_name: (lights_bytes, presets_bytes)}."""
    from collections import Counter, defaultdict
    templates: List[bytes] = []
    tindex: Dict[bytes, int] = {}

    def tid(fields):
        enc = build_entry(fields)
        if enc not in tindex:
            tindex[enc] = len(templates)
            templates.append(enc)
        return tindex[enc]

    by_hash_role = defaultdict(Counter)
    by_content_role = defaultdict(Counter)
    by_role = defaultdict(Counter)
    # role templates from every FH2 car
    for car, (lb, pb) in fh2_cars.items():
        L2, P2 = parse_lights(lb), parse_presets(pb)
        for l in L2.lights:
            f = P2.entries[l.preset]
            by_role["%d|%d|%s" % (l.type, l.sub, preset_kind(f))][tid(f)] += 1
    # hash -> template via matched records on shared cars
    for car in sorted(set(fh2_cars) & set(fh6_cars)):
        L2, P2 = parse_lights(fh2_cars[car][0]), parse_presets(fh2_cars[car][1])
        L6, P6 = parse_lights(fh6_cars[car][0]), parse_presets(fh6_cars[car][1])
        pk = dict(zip(P6.keys, P6.entries))
        for m in match_records(L6, pk, L2, P2):
            l6, l2 = m["fh6"], m["fh2"]
            f2 = P2.entries[l2.preset]
            k = "%08x|%d|%d" % (l6.preset, l2.type, l2.sub)
            by_hash_role[k][tid(f2)] += 1
            by_content_role["%s|%d|%d" % (content_key(pk[l6.preset]), l2.type, l2.sub)][tid(f2)] += 1
    t = {
        "templates": [[(tag, v.hex()) for tag, v in _fields_of(enc)] for enc in templates],
        "by_hash_role": {k: c.most_common(1)[0][0] for k, c in by_hash_role.items()},
        "by_hash_role_support": {k: [c.most_common(1)[0][1], sum(c.values())] for k, c in by_hash_role.items()},
        "by_content_role": {k: c.most_common(1)[0][0] for k, c in by_content_role.items()},
        "by_role": {k: [i for i, _ in c.most_common()] for k, c in by_role.items()},
    }
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(t, f, indent=0)
    return t


def _fields_of(enc: bytes):
    size, nf = struct.unpack_from("<II", enc, 0)
    p = 8
    out = []
    for _ in range(nf):
        tag, ln = enc[p], enc[p + 1]
        out.append((tag, enc[p + 2:p + 2 + ln]))
        p += 2 + ln
    return out


def match_records(L6: LightsFile, pk6: dict, L2: LightsFile, P2: PresetsFile,
                  max_dist: float = 0.05, spot_policy: str = "keep", one_to_one: bool = False):
    """Pair FH6 lights with FH2 lights of the same car: same lamp model (path after \\scene\\),
    same FH2 (type, sub) after mapping, nearest pos0 (greedy, < max_dist metres). With
    one_to_one=False several FH6 lights (stacked duplicates) may pair with one FH2 light."""
    from collections import defaultdict
    b6 = defaultdict(list)
    for l in L6.lights:
        f6 = pk6.get(l.preset)
        if f6 is None:
            continue
        m = map_light_type(l.type, l.sub, l.pos0[0], L6.attachments[l.attach].path,
                           preset_kind(f6), spot_policy)
        if m is None:
            continue
        b6[(model_rel(L6.attachments[l.attach].path),) + m].append(l)
    b2 = defaultdict(list)
    for l in L2.lights:
        b2[(model_rel(L2.attachments[l.attach].path), l.type, l.sub)].append(l)
    res = []
    for key, l2s in b2.items():
        l6s = b6.get(key, [])
        pairs = []
        for i, a in enumerate(l2s):
            for j, c in enumerate(l6s):
                d = math.dist(a.pos0[:3], c.pos0[:3])
                if d < max_dist:
                    pairs.append((d, i, j))
        pairs.sort()
        ui, uj = set(), set()
        for d, i, j in pairs:
            if j in uj or (one_to_one and i in ui):
                continue
            ui.add(i); uj.add(j)
            res.append({"fh2": l2s[i], "fh6": l6s[j], "dist": d, "key": key})
    return res


if __name__ == "__main__":
    main()
