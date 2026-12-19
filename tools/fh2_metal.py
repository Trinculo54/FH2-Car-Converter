"""FH6's metal look in FH2: a car's own copy of FH2's metal shaders with FH6's occlusion of the reflection added, and
its metal parts on its own copies of their materials, which name that shader.

Why (2026-12-13, from both games' compiled shaders): a bare metal is all reflection, in both. FH6 darkens a metal's
reflection where the car hides the sky from it (its car_standard, "specular occlusion"):

    so      = lerp(ao^2, 1, saturate(|R.N| + 2 ao^2 - 1))       ao: the car's AO map x the material's AO
    specOcc = ao x so                                            (x SSAO, AO volumes, per-vertex GI: FH6 alone)

and caps the sun's shadow by the AO ("micro-shadow"), and fades a reflection that points into the surface. FH2's
metal shaders (m_ch1/m_ch2normglossalphaemissive and their interior twins) multiply the cube reflection by the AO
map's value alone (A = AO map x max(LocalAO, g_AmbientOcclusionMinValue)), a soft sky term that dims a reflection at
most 2 to 4 times and never by angle, and the sun highlight not at all: a converted wheel barrel, exhaust or crease
stays a sharp picture of the sky. So the pixel shaders that draw cars in play (CarLightScenario and
CarLOD15LightScenario, Xbox and PC variants) get three terms put in, every register found by its pattern and checked
not written between where it is set and where it is read:

  1. the sun's shadow capped by A, min(shadow, A), before the sun is added;
  2. the reflection's A becomes A x lerp(1, lerp(A^2, 1, saturate(|N.V| + 2 A^2 - 1)), SO_STRENGTH) (|R.N| = |N.V| for
     a mirror reflection);
  3. x saturate(1 + HORIZON x R.Nv)^2, Nv the vertex normal (an input), R = reflect(-V, N).

The other files of each shader (vertex shaders, shadow, cube map, simple car, wheel blur and debug passes) are FH2's
own, copied. A shader's copy lives in the car's zip as Shaders/<name>/, its .shaderbin's file table pointed there
(as the shader probe of 2026-12-03 proved a pack's own shader loads, through a material of its own). Paths are
written under the base car's name, which make_car_pack renames with the rest (the media name has its length).

Lamp backings (lbk_*: a lamp's reflector) keep FH2's own shader: a lamp's look was settled in game on its own."""
import ctypes
import hashlib
import math
import os
import re
import struct
import zipfile

# On for every car since the M3 GTR was seen right in game with it (2026-12-13: "Looks right"); FH2_METAL_SHADER=0
# leaves a car's metals on FH2's own shaders
def enabled():
    return os.environ.get('FH2_METAL_SHADER', '1').strip() != '0'


# 1.0 is FH6's own. In game on the M3 GTR (2026-12-13) that left polished exhaust tips under the bumper nearly black:
# FH2's baked AO map is already dark in such a recess, and FH6's term darkens by it again. Half was asked for, and
# looked right
SO_STRENGTH = 0.5
HORIZON = 1.0
VERSION = 1  # of the patch: a change makes the cached shaders again
SHADERS = {'m_ch1normglossalphaemissive': 'fh6metal_m1', 'm_ch2normglossalphaemissive': 'fh6metal_m2',
           'int_m_ch1normglossalphaemissive': 'fh6metal_i1', 'int_m_ch2normglossalphaemissive': 'fh6metal_i2'}
# FH2's two outside plastic shaders take the same three terms (the patch finds its places in them as they are:
# matview\work\port\plastic\trypatch.py). FH6's car_standard shades plastic, rubber, paint on trim and
# metal alike, so a car's black plastics, frames and trim lose the sky's reflection and the sun in its recesses as
# its metals do. On since 2026-12-15 (FH2_FH6_PLASTIC=0 turns it off). The inside twins (int_ch1/int_ch2diff...) are
# laid out differently and keep FH2's own.
PLASTIC = {'ch2diffnormglossalphaemissive': 'fh6plast_d2', 'ch1diffnormglossalphaemissive': 'fh6plast_d1'}
# The main inside plastic (dashboards, door cards, consoles) takes them too since 2026-12-15 (its own order of the
# ambient step: patch()); behind FH2_FH6_PLASTIC_INSIDE=1 as well as FH2_FH6_PLASTIC. int_ch1diff... keeps FH2's own.
PLASTIC_INSIDE = {'int_ch2diffnormglossalpha': 'fh6plast_i2'}


def plastic():
    return os.environ.get('FH2_FH6_PLASTIC', '1').strip() != '0'


def shaders():
    """FH2 shader -> the car's copy's name, for the families that are on."""
    inside = plastic() and os.environ.get('FH2_FH6_PLASTIC_INSIDE', '0').strip() == '1'
    return {**SHADERS, **(PLASTIC if plastic() else {}), **(PLASTIC_INSIDE if inside else {})}


PATCHED = ('CarLightScenario.durango.pso', 'CarLOD15LightScenario.durango.pso', 'CarLightScenario.pc.pso',
           'CarLOD15LightScenario.pc.pso')
KEEP = ('lbk_',)  # material names left on FH2's own shader
LIB = 'game:/media/cars/_library/materials/'
BS = '\\'


# ---------------------------------------------------------------------------------------------------------------
# DXBC: chunks and checksum (MD5's block function with an ending of its own; D3D11 refuses a wrong one)
# ---------------------------------------------------------------------------------------------------------------
_S = [7, 12, 17, 22] * 4 + [5, 9, 14, 20] * 4 + [4, 11, 16, 23] * 4 + [6, 10, 15, 21] * 4
_K = [int(abs(math.sin(i + 1)) * 2 ** 32) & 0xFFFFFFFF for i in range(64)]


def _block(state, block):
    a, b, c, d = state
    m = struct.unpack('<16I', block)
    for i in range(64):
        if i < 16:
            f, g = (b & c) | (~b & d), i
        elif i < 32:
            f, g = (d & b) | (~d & c), (5 * i + 1) % 16
        elif i < 48:
            f, g = b ^ c ^ d, (3 * i + 5) % 16
        else:
            f, g = c ^ (b | ~d), (7 * i) % 16
        f = (f + a + _K[i] + m[g]) & 0xFFFFFFFF
        a, d, c = d, c, b
        b = (b + ((f << _S[i]) | (f >> (32 - _S[i])))) & 0xFFFFFFFF
    return [(x + y) & 0xFFFFFFFF for x, y in zip(state, (a, b, c, d))]


def checksum(data):
    body = data[20:]
    bits = (len(body) * 8) & 0xFFFFFFFF
    state = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476]
    whole = len(body) // 64 * 64
    for k in range(0, whole, 64):
        state = _block(state, body[k:k + 64])
    last = body[whole:]
    tail = struct.pack('<I', (bits >> 2) | 1)
    if len(last) >= 56:
        state = _block(state, last + b'\x80' + bytes(63 - len(last)))
        state = _block(state, struct.pack('<I', bits) + bytes(56) + tail)
    else:
        state = _block(state, struct.pack('<I', bits) + last + b'\x80' + bytes(55 - len(last)) + tail)
    return struct.pack('<4I', *state)


def containers(data):
    if data[:4] != b'DXBC' or struct.unpack_from('<I', data, 24)[0] != len(data):
        raise ValueError('not a DXBC file of this size')
    n = struct.unpack_from('<I', data, 28)[0]
    parts = []
    for o in struct.unpack_from(f'<{n}I', data, 32):
        size = struct.unpack_from('<I', data, o + 4)[0]
        parts.append((data[o:o + 4].decode('latin-1'), data[o + 8:o + 8 + size]))
    if build(parts, data[4:20]) != data:
        raise ValueError('its chunks do not write back as they were read')
    return parts


def build(parts, check=None):
    head = 32 + 4 * len(parts)
    offs, body = [], b''
    for tag, d in parts:
        offs.append(head + len(body))
        body += tag.encode('latin-1') + struct.pack('<I', len(d)) + d
    out = bytearray(b'DXBC' + bytes(16) + struct.pack(f'<3I{len(parts)}I', 1, head + len(body), len(parts), *offs) + body)
    out[4:20] = check if check is not None else checksum(bytes(out))
    return bytes(out)


# ---------------------------------------------------------------------------------------------------------------
# Shader Model 5 tokens: instructions, a small assembler, the system's disassembler
# ---------------------------------------------------------------------------------------------------------------
CUSTOM, DCL_TEMPS = 53, 104
OPS = {'add': 0, 'dp3': 16, 'mad': 50, 'min': 51, 'max': 52, 'mov': 54, 'mul': 56, 'rsq': 68}
NSRC = {'add': 2, 'dp3': 2, 'mad': 3, 'min': 2, 'max': 2, 'mov': 1, 'mul': 2, 'rsq': 1}
TYPES = {'r': 0, 'v': 1, 'cb': 8}
COMP = {'x': 0, 'y': 1, 'z': 2, 'w': 3}


def instructions(t):
    p = 2
    while p < len(t):
        op = t[p] & 0x7FF
        n = t[p + 1] if op == CUSTOM else (t[p] >> 24) & 0x7F
        if n == 0 or p + n > len(t):
            raise ValueError(f'an instruction of {n} tokens at token {p}')
        yield p, n, op
        p += n


def disassemble(data):
    dll = ctypes.WinDLL(os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'd3dcompiler_47.dll'))
    blob = ctypes.c_void_p()
    hr = dll.D3DDisassemble(ctypes.c_char_p(data), ctypes.c_size_t(len(data)), 0, None, ctypes.byref(blob))
    if hr & 0xFFFFFFFF:
        raise ValueError(f'D3DDisassemble failed: {hr & 0xFFFFFFFF:#x}')
    vt = ctypes.cast(blob, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    ptr = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(vt[3])(blob)
    size = ctypes.WINFUNCTYPE(ctypes.c_size_t, ctypes.c_void_p)(vt[4])(blob)
    text = ctypes.string_at(ptr, size).decode('latin-1')
    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(blob)
    return text


def asm_lines(text):
    out, started = [], False
    for ln in text.splitlines():
        s = ln.replace('\x00', '').strip()
        if not started:
            started = bool(re.match(r'^(ps|vs)_\d_\d$', s))
            continue
        if not s or s.startswith('//'):
            continue
        if s.startswith('{') and out and out[-1].startswith('dcl_immediateConstantBuffer'):
            out[-1] += ' ' + s
            continue
        out.append(s)
    return out


def _f32(x):
    return struct.unpack('<I', struct.pack('<f', float(x)))[0]


def _operand(text, dest=False):
    s = text.strip()
    mod = 0
    if s.startswith('-'):
        mod |= 1
        s = s[1:]
    if s.startswith('|') and s.endswith('|'):
        mod |= 2
        s = s[1:-1]
    m = re.fullmatch(r'l\(([^)]*)\)', s)
    if m:
        vals = [v.strip() for v in m.group(1).split(',')]
        if mod or len(vals) not in (1, 4):
            raise ValueError(f'an immediate not understood: {text}')
        return ([0x00004001] if len(vals) == 1 else [0x00004002]) + [_f32(v) for v in vals]
    m = re.fullmatch(r'(r|v|cb)(\d+)(?:\[(\d+)\])?\.([xyzw]{1,4})', s)
    if not m or (m.group(1) == 'cb') != (m.group(3) is not None):
        raise ValueError(f'an operand not understood: {text}')
    kind, reg, idx, sel = m.group(1), int(m.group(2)), m.group(3), m.group(4)
    tok = 2 | (TYPES[kind] << 12) | ((2 if kind == 'cb' else 1) << 20)
    if dest:
        if mod:
            raise ValueError('a modifier on a destination')
        tok |= sum(1 << (4 + COMP[c]) for c in sel)
    elif len(sel) == 1:
        tok |= (2 << 2) | (COMP[sel] << 4)
    else:
        sw = (sel + sel[-1] * 4)[:4]
        tok |= (1 << 2) | sum(COMP[c] << (4 + 2 * k) for k, c in enumerate(sw))
    words = [tok | (0x80000000 if mod else 0)] + ([1 | (mod << 6)] if mod else []) + [reg]
    return words + ([int(idx)] if idx is not None else [])


def _split(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        depth += (ch == '(') - (ch == ')')
        if ch == ',' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    return [o.strip() for o in out + [cur]]


def assemble(line):
    m = re.fullmatch(r'(\w+?)(_sat)?\s+(.*)', line.strip())
    if not m or m.group(1) not in OPS:
        raise ValueError(f'an instruction not understood: {line}')
    ops = _split(m.group(3))
    if len(ops) != NSRC[m.group(1)] + 1:
        raise ValueError(f'the wrong number of operands: {line}')
    words = _operand(ops[0], True) + sum((_operand(o) for o in ops[1:]), [])
    return [OPS[m.group(1)] | (int(bool(m.group(2))) << 13) | ((1 + len(words)) << 24)] + words


def _canon(s):
    s = re.sub(r'\s+', ' ', s.strip())
    return re.sub(r'-?\d+\.\d+(?:e[-+]?\d+)?', lambda m: f'{float(m.group(0)):.6g}', s)


class Shader:
    def __init__(self, data):
        self.parts = containers(data)
        self.k = next(k for k, (tag, _) in enumerate(self.parts) if tag in ('SHEX', 'SHDR'))
        code = self.parts[self.k][1]
        self.t = list(struct.unpack(f'<{len(code) // 4}I', code))
        self._refresh(disassemble(data))

    def _refresh(self, text):
        self.ins = list(instructions(self.t))
        self.lines = asm_lines(text)
        if len(self.lines) != len(self.ins):
            raise ValueError(f'{len(self.ins)} instructions but {len(self.lines)} disassembly lines')

    def find(self, pattern, start=0):
        for i in range(start, len(self.lines)):
            if re.search(pattern, self.lines[i]):
                return i
        raise ValueError(f'no instruction matches {pattern!r}')

    def temps(self, n):
        p = next(p for p, c, op in self.ins if op == DCL_TEMPS)
        first = self.t[p + 1]
        self.t[p + 1] = first + n
        return list(range(first, first + n))

    def tokens_of(self, index):
        p, n, _ = self.ins[index]
        return self.t[p:p + n]

    def insert(self, index, lines):
        """The lines (text, or (tokens, its disassembly)) put before instruction `index`, each read back to check."""
        words, want = [], []
        for ln in lines:
            toks, text = ln if isinstance(ln, tuple) else (assemble(ln), ln)
            words += toks
            want.append(text)
        p = self.ins[index][0]
        self.t = self.t[:p] + words + self.t[p:]
        self.t[1] = len(self.t)
        self._refresh(disassemble(self.bytes()))
        for w, g in zip(want, self.lines[index:index + len(want)]):
            if _canon(w) != _canon(g):
                raise ValueError(f'assembled {w!r} but it reads back as {g!r}')

    def bytes(self):
        parts = list(self.parts)
        parts[self.k] = (parts[self.k][0], struct.pack(f'<{len(self.t)}I', *self.t))
        return build(parts)


# ---------------------------------------------------------------------------------------------------------------
# The patch
# ---------------------------------------------------------------------------------------------------------------
def _dest(line):
    m = re.match(r'^[a-z_0-9]+(?:\([^)]*\))*\s+r(\d+)\.([xyzw]+)', line)
    return (int(m.group(1)), set(m.group(2))) if m else None


def _untouched(s, reg, comps, a, b, why):
    for i in range(a, b):
        d = _dest(s.lines[i])
        if d and d[0] == reg and d[1] & set(comps):
            raise ValueError(f'{why}: r{reg}.{comps} is written at {i} ({s.lines[i]}) before it is read at {b}')


def _retarget_sample(toks, t):
    """The AO sample's tokens writing r{t}.x from the resource's first channel."""
    toks = list(toks)
    q, ext = 1, toks[0] >> 31
    while ext:
        ext = toks[q] >> 31
        q += 1
    d = toks[q]
    if (d >> 12) & 0xFF != 0 or (d >> 2) & 3 != 0:
        raise ValueError('the AO sample does not write a temp with a mask')
    toks[q], toks[q + 1] = (d & ~(0xF << 4)) | (1 << 4), t
    r = q + 4  # after the destination (2 tokens) and the coordinate (2 tokens)
    if (toks[r] >> 12) & 0xFF != 7:
        raise ValueError('the resource operand is not where expected')
    toks[r] &= ~(0xFF << 4)  # swizzle xxxx
    return toks


def patch(data):
    """(the patched pixel shader, what was found). Two layouts: the exterior one (an ambient cube step before the
    reflection) and the interior one (the reflection straight after the AO product, a bonnet camera branch or not)."""
    s = Shader(data)
    L = s.lines
    it3 = s.find(r'^sample_indexable\(texture2d\)\(float,float,float,float\) r\d+\.[xyzw], v\d\.(xyxx|zwzz), t3\.[xyzw]{4}, s0$')
    m = re.match(r'^sample_indexable\(texture2d\)\(float,float,float,float\) r(\d+)\.([xyzw]), (v\d\.(?:xyxx|zwzz)), ', L[it3])
    a_reg, a_c, uv = int(m.group(1)), m.group(2), m.group(3)
    interior = not re.match(r'^sample_indexable\(texturecube\)\(float,float,float,float\) r\d+\.[xyzw]{3}, r\d+\.[xyzw]{4}, t0\.', L[it3 + 3])
    iv = s.find(r'^mul r\d+\.xyz, r\d+\.wwww, -v\d\.xyzx$')
    m = re.match(r'^mul r(\d+)\.xyz, r\d+\.wwww, -(v\d)\.xyzx$', L[iv])
    v, vin = int(m.group(1)), m.group(2)
    inn = s.find(r'^mul r\d+\.[xyzw]{3}, r\d+\.xxxx, v\d\.[xyzw]{4}$')
    nin = re.match(r'^mul r\d+\.[xyzw]{3}, r\d+\.xxxx, (v\d)\.', L[inn]).group(1)
    if inn > iv + 8 or nin == vin:
        raise ValueError(f'the vertex normal input is not as expected: {L[inn]}')
    mmax = re.match(r'^max r(\d+)\.([xyzw]), r(\d+)\.([xyzw]), cb2\[43\]\.x$', L[it3 + 1])
    mmul = re.match(rf'^mul r{a_reg}\.{a_c}, r{a_reg}\.{a_c}, r{mmax.group(1)}\.{mmax.group(2)}$', L[it3 + 2]) if mmax else None
    if not mmax or not mmul:
        raise ValueError(f'the AO product is not as expected: {L[it3:it3 + 3]}')
    lao = f'r{mmax.group(3)}.{mmax.group(4)}'
    msun = re.match(r'^mad r(\d+)\.[xyzw]{3}, r(\d+)\.([xyzw])\3{3}, r\1\.[xyzw]{4}, r\d+\.[xyzw]{4}$', L[it3 - 1])
    if not msun:
        raise ValueError(f'the sun line is not as expected: {L[it3 - 1]}')
    sh = f'r{msun.group(2)}.{msun.group(3)}'
    if interior:
        ib = it3 + 3
        ie = next(i for i in range(ib, len(L)) if L[i] == 'else') + 1 if L[ib] == 'if_nz cb3[1138].y' else ib
        m = re.match(r'^dp3 r\d+\.[xyzw], r(\d+)\.xyzx, r\1\.xyzx$', L[ie])
        if not m:
            raise ValueError(f'the reflection normal is not as expected: {L[ie]}')
        n_reg, n_sw = int(m.group(1)), 'xyzx'
    else:
        m = re.match(r'^sample_indexable\(texturecube\)\(float,float,float,float\) r\d+\.[xyzw]{3}, r(\d+)\.([xyzw]{4}), t0\.[xyzw]{4}, s3$', L[it3 + 3])
        n_reg, n_sw = int(m.group(1)), m.group(2)
        if re.match(rf'^mad r\d+\.[xyzw]{{3}}, r{a_reg}\.{a_c}{{4}}, r\d+\.[xyzw]{{4}}, r\d+\.[xyzw]{{4}}$', L[it3 + 6]) \
                and L[it3 + 9] == 'if_nz cb3[1138].y' and n_sw[:3] == 'xyz':
            # the inside plastic's order (int_ch2diffnormglossalpha): the ambient light times A in one step, a
            # second A-scaled light, then the reflection behind its bonnet-camera branch
            ib = it3 + 9
        else:
            iamb = s.find(rf'^mul r\d+\.xyz, r\d+\.xyzx, r{a_reg}\.{a_c}{{4}}$', it3 + 3)
            if not re.match(r'^mad r\d+\.[xyzw]{3}, r\d+\.[xyzw]{4}, r\d+\.[xyzw]{4}, r\d+\.[xyzw]{4}$', L[iamb + 1]) or iamb != it3 + 7:
                raise ValueError(f'the ambient light is not as expected: {L[it3:iamb + 2]}')
            ib = iamb + 2
        _untouched(s, n_reg, n_sw[:3], it3 + 3, ib, 'N')
    _untouched(s, v, 'xyz', iv + 1, ib, 'V')
    used = [i for i in range(ib, len(L)) if re.search(rf'\br{a_reg}\.{a_c}{{4}}\b|\br{a_reg}\.{a_c}\b', L[i])]
    for i in used:
        if not re.match(rf'^(mad|mul) r\d+\.[xyzw]+, r{a_reg}\.{a_c}{{4}}, |^mul r\d+\.[xyzw], r\d+\.[xyzw], r{a_reg}\.{a_c}$', L[i]):
            raise ValueError(f'A is read in the reflection other than to scale it: {L[i]}')
    found = (f'{"interior" if interior else "exterior"}: V r{v}, vertex normal {nin}, AO r{a_reg}.{a_c} through {uv}, '
             f'sun shadow {sh}, N r{n_reg}.{n_sw[:3]}, reflection scaled at {len(used)} place(s)')
    t, u, w = s.temps(3)
    A, N0, V = f'r{a_reg}.{a_c}', f'r{n_reg}.{n_sw}', f'r{v}.xyzx'
    s.insert(it3 - 1, [(_retarget_sample(s.tokens_of(it3), t),
                        f'sample_indexable(texture2d)(float,float,float,float) r{t}.x, {uv}, t3.xxxx, s0'),
                       f'max r{t}.y, {lao}, cb2[43].x',
                       f'mul r{t}.x, r{t}.x, r{t}.y',
                       f'min {sh}, {sh}, r{t}.x'])
    s.insert(ib + 4, [
        f'dp3 r{w}.w, {N0}, {N0}',
        f'rsq r{w}.w, r{w}.w',
        f'mul r{w}.xyz, r{w}.wwww, {N0}',
        f'dp3 r{t}.x, r{w}.xyzx, {V}',
        f'mul r{t}.y, {A}, {A}',
        f'add r{t}.z, |r{t}.x|, l(-1.000000)',
        f'mad_sat r{t}.z, r{t}.y, l(2.000000), r{t}.z',
        f'add r{t}.w, -r{t}.y, l(1.000000)',
        f'mad r{t}.z, r{t}.z, r{t}.w, r{t}.y',
        f'add r{t}.z, r{t}.z, l(-1.000000)',
        f'mad r{t}.z, r{t}.z, l({SO_STRENGTH:.6f}), l(1.000000)',
        f'add r{t}.x, r{t}.x, r{t}.x',
        f'mad r{u}.xyz, r{t}.xxxx, r{w}.xyzx, -{V}',
        f'dp3 r{u}.w, {nin}.xyzx, {nin}.xyzx',
        f'rsq r{u}.w, r{u}.w',
        f'dp3 r{u}.x, r{u}.xyzx, {nin}.xyzx',
        f'mul r{u}.x, r{u}.x, r{u}.w',
        f'mad_sat r{u}.x, r{u}.x, l({HORIZON:.6f}), l(1.000000)',
        f'mul r{u}.x, r{u}.x, r{u}.x',
        f'mul r{t}.z, r{t}.z, r{u}.x',
        f'mul {A}, {A}, r{t}.z',
    ])
    return s.bytes(), found


# ---------------------------------------------------------------------------------------------------------------
# The car's own shaders and materials
# ---------------------------------------------------------------------------------------------------------------
def _reroute(d, old, new):
    """Every one-byte-length-prefixed string of `d` starting with `old` (any case) starting with `new`."""
    out, p, n, low = bytearray(), 0, 0, d.lower()
    old = old.lower()
    while True:
        k = low.find(old, p)
        if k < 0:
            return bytes(out + d[p:]), n
        size = d[k - 1]
        rest = d[k + len(old):k + size]
        s = new + rest
        if size < len(old) or size > 127 or len(s) > 127:
            raise ValueError(f'a string of {size} bytes at {k}: not a one-byte length as expected')
        out += d[p:k - 1] + bytes([len(s)]) + s
        p, n = k + size, n + 1


def shader_files(mount, base, names, cache, log):
    """{path in the car's zip: bytes} of the car's copies of FH2's shaders `names` (SHADERS' keys), and what failed.
    The patched pixel shaders are kept in `cache` (they don't depend on the car)."""
    import fh6_model as fm
    out, failed = {}, []
    with zipfile.ZipFile(os.path.join(mount, 'media', '_library', 'Shaders.zip')) as z:
        for lib in names:
            new = shaders()[lib]
            old_prefix = f'Game:{BS}Media{BS}_library{BS}shaders{BS}{lib}{BS}{lib}'.encode()
            new_prefix = f'Game:{BS}Media{BS}cars{BS}{base.lower()}{BS}shaders{BS}{new}{BS}{new}'.encode()
            files = [n for n in z.namelist() if n.replace(BS, '/').split('/')[0].lower() == lib and n[-1] not in '/\\']
            patched = 0
            for n in files:
                leaf = n.replace(BS, '/').split('/')[-1]
                if not leaf.lower().startswith(lib):
                    raise ValueError(f'{n}: not named for its shader')
                rest = leaf[len(lib):]
                data = z.read(n)
                if leaf.lower().endswith('.shaderbin'):
                    ver, blobs = fm.read_bundle(data)
                    if fm.write_bundle(blobs) != data:
                        raise ValueError(f'{n}: doesn\'t write back as it was read')
                    moved = 0
                    for b in blobs:
                        b['data'], k = _reroute(b['data'], old_prefix, new_prefix)
                        moved += k
                    if not moved:
                        raise ValueError(f'{n}: no file path of its own to move')
                    data = fm.write_bundle(blobs)
                elif rest in PATCHED:
                    key = hashlib.sha1(data + struct.pack('<3f', VERSION, SO_STRENGTH, HORIZON)).hexdigest()[:16]
                    at = os.path.join(cache, f'{lib}{rest}.{key}')
                    if os.path.isfile(at):
                        data = open(at, 'rb').read()
                    else:
                        data, found = patch(data)
                        os.makedirs(cache, exist_ok=True)
                        open(at, 'wb').write(data)
                        log(f'    {lib}{rest}: {found}')
                    patched += 1
                out[f'Shaders/{new}/{new}{rest}'] = data
            if patched != len(PATCHED):
                failed.append(f'{lib}: {patched} of its {len(PATCHED)} car pixel shaders found to patch')
            log(f'    shader {new}: FH2\'s {lib} ({len(files)} files), {patched} pixel shaders with FH6\'s occlusion')
    return out, failed


def _shader_of(blobs):
    m = next(b for b in blobs if b['tag'] == 'MATL')['data']
    return m[1:1 + m[0]].decode('latin-1')


def apply(mount, base, model, cache, log):
    """Every MatI in the converted models under `model` on a library material drawn by one of SHADERS goes onto the
    car's own copy of that material, which names the car's copy of the shader; both written under `model`. Returns
    what failed (nothing is changed then)."""
    import fh6_model as fm
    failed, uses, mats = [], {}, {}
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', '_library', 'Materials.zip')) as lz:
        lib_names = {n.replace(BS, '/').lower(): n for n in lz.namelist()}
        models = []
        for root, _, fs in os.walk(model):
            for f in fs:
                if f.lower().endswith('.modelbin'):
                    models.append(os.path.join(root, f))
        for path in sorted(models):
            for bl in fm.read_bundle(open(path, 'rb').read())[1]:
                if bl['tag'] != 'MatI':
                    continue
                p = fm.material_path(bl) or ''
                if not p.startswith(LIB):
                    continue
                rel = p[len(LIB):]
                if rel not in mats:
                    mats[rel] = None
                    name = rel.split('/')[-1]
                    if rel in lib_names and not name.startswith(KEEP):
                        data = lz.read(lib_names[rel])
                        ver, blobs = fm.read_bundle(data)
                        shader = _shader_of(blobs).replace(BS, '/').split('/')[-1].lower()
                        shader = re.sub(r'\.shaderbin$', '', shader)
                        if shader in shaders():
                            mats[rel] = (blobs, shader)
                if mats[rel]:
                    uses[rel] = uses.get(rel, 0) + 1
    if not uses:
        log('    no metal on FH2\'s metal shaders')
        return failed
    names = sorted({mats[r][1] for r in uses})
    try:
        files, failed = shader_files(mount, base, names, cache, log)
    except (OSError, ValueError, KeyError, struct.error) as e:
        return [f'the car\'s metal shaders ({type(e).__name__}: {e}): its metals keep FH2\'s own']
    if failed:
        return failed + ['so its metals keep FH2\'s own shaders']
    local, long = {}, []
    for rel in uses:
        blobs, shader = mats[rel]
        new = shaders()[shader]
        matl = next(b for b in blobs if b['tag'] == 'MATL')
        sp = f'Game:{BS}Media{BS}cars{BS}{base.lower()}{BS}shaders{BS}{new}{BS}{new}.shaderbin'.encode()
        at = f'Game:{BS}Media{BS}cars{BS}{base.lower()}{BS}materials{BS}fh6metal{BS}{rel.replace("/", BS)}'
        if len(sp) > 127 or len(at) > 127:  # a path's length is one byte: such a material keeps FH2's shader
            long.append(rel)
            continue
        matl['data'] = bytes([len(sp)]) + sp
        files['Materials/FH6Metal/' + rel] = fm.write_bundle(blobs)
        local[rel] = at
    if long:
        failed.append(f'{len(long)} metal material(s) keep FH2\'s own shader (the car\'s own path would be too long): ' +
                      ', '.join(sorted(long)))
    # the models as they will be, all made before any is written: a fault leaves every model as it was (a MatI that
    # names a material the car hasn't got hangs its loading)
    changed, made = 0, {}
    for path in sorted(models):
        ver, blobs = fm.read_bundle(open(path, 'rb').read())
        n = 0
        for bl in blobs:
            if bl['tag'] != 'MatI':
                continue
            p = fm.material_path(bl) or ''
            rel = p[len(LIB):] if p.startswith(LIB) else None
            if rel not in local:
                continue
            iv, inner = fm.read_bundle(bl['data'])
            mati = next(x for x in inner if x['tag'] == 'MATI')
            np_ = local[rel].encode('latin-1')
            mati['data'] = bytes([len(np_)]) + np_
            bl['data'] = fm.write_bundle(inner)
            if (fm.material_path(bl) or '') != local[rel].lower().replace(BS, '/'):
                raise ValueError(f'{path}: a MatI\'s new path didn\'t take')
            n += 1
        if n:
            made[path] = fm.write_bundle(blobs)
            changed += n
    for entry, data in files.items():  # the files first: a model never names one that isn't there
        dst = os.path.join(model, *entry.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
    for path, data in made.items():
        open(path, 'wb').write(data)
    log(f'    {changed} metal MatIs on the car\'s own materials ({len(local)}: ' +
        ', '.join(f'{r.split("/")[-1][:-12]} x{uses[r]}' for r in sorted(local)) + ')')
    return failed
