"""fh6_ao_gpu.py: the rays of a car's shading (fh6_ao.visibility()) cast on the graphics card.

A car's shading casts 64 rays from each vertex of its outer models through the voxels of its shape: 7 million rays
of up to 240 steps on the M5 CS '22, 8 to 10 s of a build in numpy, a chunk of rays at a time on one core. They
don't depend on each other, so a graphics card casts them side by side: under half a second. This is a Direct3D 11
compute shader run through ctypes. Windows has all of it (d3d11.dll, d3dcompiler_47.dll), so there is nothing to
install, and any maker's card will do. A PC with no card that will do gets Windows' own software renderer, which
runs the same shader on all the processor's cores (as quick as a card here, on 16).

The counts that come back are the ones numpy gives, not near them, so a pack is the same bytes with or without a
card:
- the rays' starts and directions are made in numpy, as before, and handed over as the 32-bit floats they are;
- a ray's place at a step is start + direction * distance in 32-bit floats: one multiply and one add, each rounded
  as numpy rounds them (the shader is compiled IEEE-strict and the two are marked `precise`, so they aren't fused);
- the rest is comparing. Numpy finds the place's voxel in 64-bit floats, floor((q - lo) / res); the shader looks q
  up in a table of the 32-bit floats where that floor goes up by one (bounds()), which gives the same voxel without
  64-bit arithmetic. The box's sides are tested the same way.
Two things are checked on the PC it runs on, once a process: the card's multiply and add against numpy's on 65,536
values, and the first rays against the same rays marched in numpy. If either differs, or anything of Direct3D
fails, None comes back and the caller marches the rays in numpy, as before.

    hits(o, d, k, down, grid, lo, res, start)   how many of each point's k rays end on the ground or the car
                                                (None: not cast here, to be marched in numpy)
    note()                                      a line for the log: what cast the rays
FH6_AO_GPU=0 in the environment turns the card off; FH6_AO_GPU=warp uses Windows' software renderer in its place.

(Tried and left out: painting the levels into the maps on the card as well. It can be made to give PIL's texels
exactly, but most of that step is splitting the triangles, not drawing them: 1 to 2 s saved of 6.)"""
import ctypes
import os
import struct
import threading

import numpy as np

SOURCE = r'''
cbuffer C : register(b0) {
    uint count, rays, steps, pad0;
    float4 lo_in;   // a place is in the box from these (the smallest floats not under its low corner)
    float4 hi_in;   // ... to under these
    float4 lo0;     // the low corner, rounded: for a first guess at the voxel
    float4 inv;     // voxels per metre
    uint4 shape;    // the grid's size in voxels
    uint4 boff;     // where each axis's bounds start in B
    float down;     // a ray heading down further than this ends on the ground
    float edge;     // how near a voxel's side the first guess is looked up in B
    uint pad1, pad2;
};
StructuredBuffer<float> O : register(t0);   // 3 a point: where its rays start
StructuredBuffer<float> D : register(t1);   // 3 a ray: its direction
StructuredBuffer<float> T : register(t2);   // the distance at each step
StructuredBuffer<float> B : register(t3);   // B[off + k]: the smallest float in voxel k or beyond, an axis
StructuredBuffer<uint> G : register(t4);    // the voxels, a bit each
RWStructuredBuffer<uint> H : register(u0);  // a point's rays that end on something (and, << 16, that ran out of steps)

uint cell(float q, float l, float iv, uint off, uint n) {
    float f = (q - l) * iv;
    int e = clamp((int)floor(f), 0, (int)n - 1);
    float r = f - floor(f);
    if (r < edge || r > 1.0f - edge) {
        [loop] while (e < (int)n - 1 && q >= B[off + e + 1]) e++;
        [loop] while (e > 0 && q < B[off + e]) e--;
    }
    return (uint)e;
}

[numthreads(64, 1, 1)]
void cast(uint3 id : SV_DispatchThreadID) {
    uint i = id.x;
    if (i >= count) return;
    float3 o = float3(O[i * 3], O[i * 3 + 1], O[i * 3 + 2]);
    uint hit = 0, late = 0;
    [loop] for (uint r = 0; r < rays; r++) {
        uint j = (i * rays + r) * 3;
        float3 d = float3(D[j], D[j + 1], D[j + 2]);
        if (d.y < down) { hit++; continue; }
        bool ended = false;
        [loop] for (uint s = 0; s < steps; s++) {
            precise float3 m = d * T[s];
            precise float3 q = o + m;
            bool inside = q.x >= lo_in.x && q.y >= lo_in.y && q.z >= lo_in.z &&
                          q.x < hi_in.x && q.y < hi_in.y && q.z < hi_in.z;
            if (!inside) { ended = true; break; }
            uint x = cell(q.x, lo0.x, inv.x, boff.x, shape.x);
            uint y = cell(q.y, lo0.y, inv.y, boff.y, shape.y);
            uint z = cell(q.z, lo0.z, inv.z, boff.z, shape.z);
            uint v = (x * shape.y + y) * shape.z + z;
            if ((G[v >> 5] >> (v & 31)) & 1) { hit++; ended = true; break; }
        }
        if (!ended) late++;
    }
    H[i] = hit | (late << 16);
}

// the card's arithmetic, to compare with numpy's: O + D * T as the casting does it, a value each
[numthreads(64, 1, 1)]
void probe(uint3 id : SV_DispatchThreadID) {
    uint i = id.x;
    if (i >= count) return;
    precise float m = D[i] * T[i];
    precise float q = O[i] + m;
    H[i] = asuint(q);
}
'''

EDGE = 0.02          # of a voxel: far more than the first guess can be out (about 0.0001 on a car)
MOST = 32768         # points a run: 25 MB of directions at 64 rays
STRUCTURED = 0x40    # D3D11_RESOURCE_MISC_BUFFER_STRUCTURED
SRV, UAV, CONSTANT = 0x8, 0x80, 0x4
HRESULT = ctypes.c_long


class Refused(Exception):
    """Direct3D can't do it here: the rays are marched in numpy."""


def _call(ptr, index, restype, *types):
    table = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *types)(table[index])


def _ok(hr, what):
    if hr < 0:
        raise Refused(f'{what} failed ({hr & 0xFFFFFFFF:#010x})')


class _BufferDesc(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint) for n in ('size', 'usage', 'bind', 'cpu', 'misc', 'stride')]


class _Data(ctypes.Structure):
    _fields_ = [('mem', ctypes.c_void_p), ('pitch', ctypes.c_uint), ('slice', ctypes.c_uint)]


class _Mapped(ctypes.Structure):
    _fields_ = [('data', ctypes.c_void_p), ('row', ctypes.c_uint), ('depth', ctypes.c_uint)]


class _AdapterDesc(ctypes.Structure):
    _fields_ = [('name', ctypes.c_wchar * 128), ('ids', ctypes.c_uint * 4), ('memory', ctypes.c_size_t * 3),
                ('luid', ctypes.c_uint * 2)]


class Card:
    """A Direct3D 11 device and the two compute shaders."""

    def __init__(self, software=False):
        if os.name != 'nt':
            raise Refused('not Windows')
        system = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32')
        try:  # by their full paths: not a file of the same name beside the tools
            d3d11 = ctypes.WinDLL(os.path.join(system, 'd3d11.dll'))
            compiler = ctypes.WinDLL(os.path.join(system, 'd3dcompiler_47.dll'))
        except OSError as e:
            raise Refused(f'Direct3D 11 is not on this PC ({e})')
        self.device, self.context = ctypes.c_void_p(), ctypes.c_void_p()
        levels = (ctypes.c_uint * 1)(0xB000)  # 11_0: compute shaders
        create = d3d11.D3D11CreateDevice
        create.restype = HRESULT
        create.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint,
                           ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        _ok(create(None, 5 if software else 1, None, 0, levels, 1, 7, ctypes.byref(self.device), None,
                   ctypes.byref(self.context)), 'starting Direct3D 11')
        self.software = software
        self.name = 'Windows\' software renderer' if software else self._name()
        d3dcompile = compiler.D3DCompile
        d3dcompile.restype = HRESULT
        d3dcompile.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p,
                               ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p,
                               ctypes.c_void_p]
        src = SOURCE.encode('ascii')
        self.shaders = {}
        for entry in ('cast', 'probe'):
            code, errors = ctypes.c_void_p(), ctypes.c_void_p()
            # IEEE strictness (1 << 13): nothing rearranged or fused; optimisation level 3 (1 << 15)
            hr = d3dcompile(src, len(src), b'fh6_ao_gpu', None, None, entry.encode(), b'cs_5_0', 1 << 13 | 1 << 15, 0,
                            ctypes.byref(code), ctypes.byref(errors))
            if hr < 0:
                text = ''
                if errors:
                    text = ctypes.string_at(_call(errors, 3, ctypes.c_void_p)(errors),
                                            _call(errors, 4, ctypes.c_size_t)(errors)).decode('latin-1').strip()
                    self.release(errors)
                raise Refused(f'the shader didn\'t compile ({hr & 0xFFFFFFFF:#010x}): {text}')
            if errors:
                self.release(errors)
            shader = ctypes.c_void_p()
            hr = _call(self.device, 18, HRESULT, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p)(
                self.device, _call(code, 3, ctypes.c_void_p)(code), _call(code, 4, ctypes.c_size_t)(code), None,
                ctypes.byref(shader))
            self.release(code)
            _ok(hr, 'making the compute shader')
            self.shaders[entry] = shader

    def _name(self):
        try:
            dxgi, adapter, desc = ctypes.c_void_p(), ctypes.c_void_p(), _AdapterDesc()
            iid = (ctypes.c_ubyte * 16)(*struct.pack('<IHH8B', 0x54EC77FA, 0x1377, 0x44E6, 0x8C, 0x32, 0x88, 0xFD, 0x5F,
                                                     0x44, 0xC8, 0x4C))  # IDXGIDevice
            if _call(self.device, 0, HRESULT, ctypes.c_void_p, ctypes.c_void_p)(self.device, iid, ctypes.byref(dxgi)) < 0:
                return 'the graphics card'
            hr = _call(dxgi, 7, HRESULT, ctypes.c_void_p)(dxgi, ctypes.byref(adapter))
            self.release(dxgi)
            if hr < 0:
                return 'the graphics card'
            hr = _call(adapter, 8, HRESULT, ctypes.c_void_p)(adapter, ctypes.byref(desc))
            self.release(adapter)
            return desc.name.strip() if hr >= 0 and desc.name.strip() else 'the graphics card'
        except (OSError, ValueError):
            return 'the graphics card'

    @staticmethod
    def release(ptr):
        if ptr:
            _call(ptr, 2, ctypes.c_ulong)(ptr)

    def buffer(self, data, bind=SRV, structured=True):
        """A buffer holding a numpy array's bytes (4-byte elements), and its view for a shader."""
        data = np.ascontiguousarray(data)
        desc = _BufferDesc(data.nbytes, 0, bind, 0, STRUCTURED if structured else 0, 4 if structured else 0)
        init = _Data(data.ctypes.data, 0, 0)
        buf, view = ctypes.c_void_p(), ctypes.c_void_p()
        _ok(_call(self.device, 3, HRESULT, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
            self.device, ctypes.byref(desc), ctypes.byref(init), ctypes.byref(buf)), 'making a buffer')
        if bind in (SRV, UAV):
            hr = _call(self.device, 7 if bind == SRV else 8, HRESULT, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
                self.device, buf, None, ctypes.byref(view))
            if hr < 0:
                self.release(buf)
                _ok(hr, 'making a buffer\'s view')
        return buf, view

    def run(self, entry, constants, inputs, n):
        """The shader run over n items: inputs are (buffer, view) pairs for t0, t1, ...; returns its n uint32."""
        made = []
        try:
            cb = self.buffer(np.frombuffer(constants, np.uint8), CONSTANT, structured=False)
            made.append(cb)
            out = self.buffer(np.zeros(n, np.uint32), UAV)
            made.append(out)
            desc = _BufferDesc(n * 4, 3, 0, 0x20000, 0, 0)  # staging, read by the CPU
            staging = ctypes.c_void_p()
            _ok(_call(self.device, 3, HRESULT, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
                self.device, ctypes.byref(desc), None, ctypes.byref(staging)), 'making the buffer to read back')
            made.append((staging, None))
            c = self.context
            views = (ctypes.c_void_p * len(inputs))(*[v for _, v in inputs])
            _call(c, 69, None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint)(c, self.shaders[entry], None, 0)
            _call(c, 71, None, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p)(c, 0, 1, (ctypes.c_void_p * 1)(cb[0]))
            _call(c, 67, None, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p)(c, 0, len(inputs), views)
            _call(c, 68, None, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p)(
                c, 0, 1, (ctypes.c_void_p * 1)(out[1]), None)
            _call(c, 41, None, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint)(c, (n + 63) // 64, 1, 1)
            _call(c, 68, None, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p)(
                c, 0, 1, (ctypes.c_void_p * 1)(None), None)
            _call(c, 47, None, ctypes.c_void_p, ctypes.c_void_p)(c, staging, out[0])
            mapped = _Mapped()
            _ok(_call(c, 14, HRESULT, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p)(
                c, staging, 0, 1, 0, ctypes.byref(mapped)), 'reading the result back')
            got = np.frombuffer(ctypes.string_at(mapped.data, n * 4), np.uint32).copy()
            _call(c, 15, None, ctypes.c_void_p, ctypes.c_uint)(c, staging, 0)
            return got
        finally:
            self.free(made)

    def free(self, pairs):
        for buf, view in pairs:
            self.release(view)
            self.release(buf)

    def arithmetic_matches(self):
        """Whether the card's 32-bit multiply-then-add gives numpy's bits, on 65,536 values of the sizes a car's are."""
        rng = np.random.default_rng(2015)
        n = 65536
        o = rng.uniform(-3, 3, n).astype(np.float32)
        d = rng.uniform(-1, 1, n).astype(np.float32)
        t = rng.uniform(0.05, 8, n).astype(np.float32)
        o[:8], d[:8], t[:8] = 1.0, [1, -1, 3, -3, 1, -1, 3, -3], np.float32(1 / 3)  # where fusing the two shows
        inputs = [self.buffer(x) for x in (o, d, t, np.zeros(1, np.float32), np.zeros(1, np.uint32))]
        try:
            got = self.run('probe', struct.pack('<4I16f8I2f2I', n, 0, 0, 0, *[0.0] * 16, *[0] * 8, 0.0, 0.0, 0, 0),
                           inputs, n)
        finally:
            self.free(inputs)
        return np.array_equal(got, (o + d * t).view(np.uint32))


def up(x):
    """The smallest 32-bit float not under each 64-bit float."""
    x = np.asarray(x, np.float64)
    f = x.astype(np.float32)
    return np.where(f.astype(np.float64) < x, np.nextafter(f, np.float32(np.inf)), f).astype(np.float32)


def bounds(lo, res, n):
    """b (n,) 32-bit floats for one axis: b[k] is the smallest float q with floor((q - lo) / res) >= k, the 64-bit
    sum numpy finds a voxel by (b[0] is -inf). The floor never goes down as q goes up, so the voxel of q is the
    number of b[1:] not over it."""
    k = np.arange(n, dtype=np.float64)
    b = (lo + k * res).astype(np.float32)

    def cell(q):
        return np.floor((q.astype(np.float64) - lo) / res)
    for _ in range(64):  # down while the float below is in voxel k or beyond, then up while this one isn't yet
        below = np.nextafter(b, np.float32(-np.inf))
        move = cell(below) >= k
        if not move.any():
            break
        b = np.where(move, below, b)
    for _ in range(64):
        move = cell(b) < k
        if not move.any():
            break
        b = np.where(move, np.nextafter(b, np.float32(np.inf)), b)
    if (cell(b) < k).any() or (cell(np.nextafter(b, np.float32(-np.inf))) >= k)[1:].any():
        raise Refused('the voxels\' bounds weren\'t found')
    b[0] = -np.inf
    return b


_LOCK = threading.Lock()
_STATE = dict(card=None, off=None, checked=False, grid=None, used=0)


def _card():
    """The card, started and checked the first time; None when the rays are to be marched in numpy (why: _STATE).
    With no card that will do, Windows' software renderer: the same shader on the processor's cores."""
    s = _STATE
    if s['off'] or s['card']:
        return s['card']
    want = os.environ.get('FH6_AO_GPU', '1').strip().lower()
    if want in ('0', 'no', 'off', 'false'):
        s['off'] = 'turned off (FH6_AO_GPU)'
        return None
    why = []
    for software in ((True,) if want == 'warp' else (False, True)):
        try:
            card = Card(software)
            if not card.arithmetic_matches():
                raise Refused(f'{card.name} doesn\'t round a multiply and an add as numpy does')
            s['card'] = card
            break
        except Refused as e:
            why.append(str(e))
        except OSError as e:
            why.append(f'Direct3D 11 failed ({e})')
    if not s['card']:
        s['off'] = '; '.join(why)
    return s['card']


def _grid(card, grid, lo, res):
    """The buffers of a grid (kept for the next rays through the same one) and the constants that go with them."""
    s = _STATE
    if s['grid'] is not None and s['grid'][0] is grid and s['grid'][1] == (lo.tobytes(), res):
        return s['grid'][2:]
    if s['grid'] is not None:
        card.free(s['grid'][2])
        s['grid'] = None
    shape = np.array(grid.shape)
    hi = lo + shape * res  # as fh6_ao.march() has it
    bits = np.packbits(grid.reshape(-1), bitorder='little')
    bits = np.concatenate([bits, np.zeros(-len(bits) % 4, np.uint8)]).view('<u4')
    b = [bounds(float(lo[a]), res, int(shape[a])) for a in range(3)]
    off = [0, len(b[0]), len(b[0]) + len(b[1])]
    buffers = [card.buffer(np.concatenate(b)), card.buffer(bits)]
    consts = (tuple(float(x) for x in up(lo)) + (0.0,) + tuple(float(x) for x in up(hi)) + (0.0,) +
              tuple(float(x) for x in lo.astype(np.float32)) + (0.0,) + (float(np.float32(1.0 / res)),) * 3 + (0.0,),
              tuple(int(x) for x in shape) + (0,) + tuple(off) + (0,))
    s['grid'] = (grid, (lo.tobytes(), res), buffers, consts, float(np.linalg.norm(shape * res)))
    return s['grid'][2:]


def hits(o, d, k, down, grid, lo, res, start, check=None):
    """How many of each point's k rays end on the ground or on the car's voxels, cast on the graphics card: (n,)
    ints, the counts fh6_ao.march() gives. o: (n, 3) float32, where each point's rays start; d: (n * k, 3) float32,
    their directions; down: a ray whose direction's y is under this ends on the ground; grid, lo, res: the voxels;
    start: the first step's distance. check(o, d): the same counts by numpy, asked once a process for the first rays.
    None when they aren't cast here (the caller marches them in numpy)."""
    n = len(o)
    lo = np.asarray(lo, np.float64)
    with _LOCK:
        card = _card()
        if card is None or n == 0 or n > MOST or grid.size >= 1 << 31:
            return None
        s = _STATE
        try:
            buffers, consts, reach = _grid(card, grid, lo, res)
            # the distances, added up as march() adds them; as many as take a ray of length 1 through the box
            steps, t = int(reach / res) + 16, start
            ts = np.empty(steps, np.float64)
            for i in range(steps):
                ts[i] = t
                t += res
            inputs = [card.buffer(np.ascontiguousarray(o, np.float32).reshape(-1)),
                      card.buffer(np.ascontiguousarray(d, np.float32).reshape(-1)), card.buffer(ts.astype(np.float32))]
            try:
                got = card.run('cast', struct.pack('<4I16f8I2f2I', n, k, steps, 0, *consts[0], *consts[1], float(down),
                                                   EDGE, 0, 0), inputs + buffers, n)
            finally:
                card.free(inputs)
            if (got >> 16).any():  # a ray that never left (a direction of no length): numpy's to do
                return None
            got = got.astype(np.int64)
            if not s['checked'] and check is not None:
                m = min(n, 512)
                if not np.array_equal(got[:m], check(o[:m], d[:m * k])):
                    raise Refused(f'{card.name} cast the first rays differently from numpy')
                s['checked'] = True
            s['used'] += n
            return got
        except (Refused, OSError, ValueError, struct.error) as e:
            s['card'], s['off'], s['grid'] = None, str(e), None
            return None


def note():
    """What cast the shading's rays so far, for the log; None when none were asked of a card."""
    s = _STATE
    if s['card'] and s['used']:
        return 'the shading\'s rays cast ' + ('by Windows\' software renderer (no graphics card that will do)'
                                              if s['card'].software else f'on the graphics card ({s["card"].name})')
    if s['off'] and not s['off'].startswith('turned off'):
        return f'the shading\'s rays cast by the processor alone: {s["off"]}'
    return None
