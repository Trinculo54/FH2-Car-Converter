"""oodle1.py: Granny 2's Oodle1 section decompressor (compression type 2), pure Python.

Reimplemented from FH2's statically linked Granny 2.9.20.1 (forza_durango_release_final.exe):
  0x1401edd50  GrannyDecompressData: type 0 memcpy, 1 Oodle0 (0x140205c30), 2 Oodle1 (0x1401f6eb0)
  0x1401f6eb0  Oodle1Decompress(byteReversed, compSize, comp, stop0, stop1, decompSize, out)
  0x14020a600  per-stream model setup from a 12-byte parameter block
  0x14020a910  decode one LZ token (literal or match)
  0x14020bf30  adaptive frequency model: decode one symbol (escape at index 0)
  0x14020bd30  model halving,  0x14020be90 cumulative-frequency rebuild,  0x14020bc30 model init
  0x14020ac00 / 0x14020ab30 / 0x14020ac90  range decoder: culshift(14), uniform(n), bit
The range coder is Schindler's (31-bit low, 7 extra bits, bottom 1<<23).

Compressed section layout: 3 x 12-byte parameter blocks (one per stream: 32-bit data up to stop0,
16-bit data up to stop1, 8-bit data up to the end), then one range-coded bit stream shared by all 3.
Each stream re-initialises its models but the range decoder carries on.
"""
import struct

__all__ = ['decompress', 'Oodle1Error']

LONG_LENGTHS = (0x80, 0xC0, 0x100, 0x200)   # VA 0x142360308: length for length-symbols 61..64
B = 16   # cf[] index bias


class Oodle1Error(Exception):
    pass


class _Model:
    """Adaptive frequency model (layout at 0x14020bc30). Symbol index 0 is the escape."""
    __slots__ = ('total', 'next_rebuild', 'max_interval', 'interval', 'max_total', 'num', 'num_tab',
                 'cap', 'sym', 'cnt', 'cf', 'nsteps', 'start', 'steps')

    def __init__(self, cap, max_total, max_interval):
        n = (cap + 5) & ~3
        self.total = 4            # +0x00
        self.next_rebuild = 8     # +0x02
        self.max_interval = max_interval  # +0x04
        self.interval = 4         # +0x06
        self.max_total = max_total        # +0x08
        self.num = 0              # +0x0a symbols in use
        self.num_tab = 0          # +0x0c symbols covered by cf[]
        self.cap = cap            # +0x0e
        self.sym = [0] * n        # +0x10
        self.cnt = [0] * n        # +0x18
        self.cnt[0] = 4
        # +0x58: 0x8000-based cumulative frequencies (14-bit scale). Stored with B leading zeros:
        # the search can probe cf[-1], cf[-2] (the step dwords below it, always < 0x8000).
        self.cf = [0] * (B + n + 8)
        self.cf[B] = 0x8000
        for i in range(1, 6):
            self.cf[B + i] = 0xC000
        self.nsteps = 0           # +0x20
        self.start = 0            # +0x24
        self.steps = [0] * 14     # dword array at +0x20 (indices 2..13 hold search steps)


def _model_from_escape(esc, cap):
    """0x14020bc30(model, esc, cap): thresholds derived from the escape range."""
    max_total = esc << 5
    if max_total < 0x100:
        max_total = 0x100
    elif max_total > 0x3B38:
        max_total = 0x3B38
    mi = esc * 2
    if mi < 0x80:
        mi = 0x80
    else:
        lim = (max_total >> 1) - 0x20
        if mi >= lim:
            mi = lim
    return _Model(cap, max_total, mi)


def _halve(m):
    """0x14020bd30."""
    cnt, sym = m.cnt, m.sym
    cnt[0] >>= 1
    m.total = cnt[0]
    best, besti = 0, -1
    k = 1
    if k <= m.num:
        while True:
            removed_last = False
            while cnt[k] <= 1:
                if k >= m.num:
                    cnt[k] = 0
                    m.num = (m.num - 1) & 0xFFFF
                    removed_last = True
                    break
                cnt[k] = cnt[m.num]
                cnt[m.num] = 0
                sym[k] = sym[m.num]
                m.num = (m.num - 1) & 0xFFFF
            if removed_last:
                break
            cnt[k] >>= 1
            m.total = (m.total + cnt[k]) & 0xFFFF
            if cnt[k] > best:
                best, besti = cnt[k], k
            k += 1
            if k > m.num:
                break
        if best and m.num and besti != m.num:
            n = m.num
            cnt[n], cnt[besti] = cnt[besti], cnt[n]
            sym[n], sym[besti] = sym[besti], sym[n]
    if m.cap != m.num and cnt[0] == 0:
        cnt[0] = 1
        m.total = (m.total + 1) & 0xFFFF


def _rebuild(m):
    """0x14020be90 plus the search-step setup in 0x14020bf30."""
    cnt, cf = m.cnt, m.cf
    scale = 0x20000 // m.total
    acc = ((cnt[0] * scale) >> 3) + 0x8000
    cf[B] = 0x8000
    cf[B + 1] = acc & 0xFFFF
    num = m.num
    for k in range(1, num + 1):
        acc += (cnt[k] * scale) >> 3
        cf[B + k + 1] = acc & 0xFFFF
    iv = m.interval * 2
    if iv > m.max_interval:
        m.next_rebuild = (m.max_interval + m.total) & 0xFFFF
    else:
        m.interval = iv
        m.next_rebuild = (m.total + iv) & 0xFFFF
    m.num_tab = num
    for k in range(num + 1, num + 7):
        cf[B + k] = 0xC000
    # binary-search steps
    st = m.steps
    v = num + 1
    cnt_w = 0
    vals = []
    while True:
        v = (v + 1) >> 1
        vals.append(v)
        cnt_w += 1
        if v <= 4:
            break
    for i, x in enumerate(vals):
        st[i] = x
    c = cnt_w - 1
    if c:
        st[14 - c:14] = vals[1:1 + c]
    m.nsteps = c
    m.start = vals[0]


class _Decoder:
    __slots__ = ('buf', 'pos', 'low', 'rng', 'bit', 'help')

    def __init__(self, buf, pos):
        b = buf[pos]
        self.buf = buf
        self.pos = pos + 1
        self.low = b >> 1
        self.rng = 0x80
        self.bit = b & 1
        self.help = 0


def _decode_symbol(m, d):
    """0x14020bf30. Returns (value, is_new); for a new symbol the caller decodes the raw value."""
    if m.total >= m.next_rebuild:
        if m.next_rebuild >= m.max_total:
            _halve(m)
        _rebuild(m)
    # culshift(14)
    buf = d.buf
    low, rng = d.low, d.rng
    if rng <= 0x800000:
        pos, bit = d.pos, d.bit
        while rng <= 0x800000:
            b = buf[pos]
            pos += 1
            low = ((((low << 1) + bit) << 7) | (b >> 1)) & 0xFFFFFFFF
            bit = b & 1
            rng = (rng << 8) & 0xFFFFFFFF
        d.pos, d.bit = pos, bit
    help_ = rng >> 14
    t = low // help_
    if t >= 0x4000:
        t = 0x3FFF
    t += 0x8000
    # step search (jump table at 0x14020c220)
    cf = m.cf
    i = m.start + B
    st = m.steps
    ns = m.nsteps
    if 0 < ns <= 11:
        for k in range(14 - ns, 14):
            if cf[i] > t:
                i -= st[k]
            else:
                i += st[k]
    if cf[i] > t:
        i -= 2
    else:
        i += 2
    if cf[i] > t:
        if cf[i - 1] > t:
            i -= 2
        else:
            i -= 1
    elif cf[i + 1] <= t:
        i += 1
    lt = cf[i] - 0x8000
    sy = cf[i + 1] - cf[i]
    i -= B
    tmp = help_ * lt
    low -= tmp
    if lt + sy < 0x4000:
        rng = help_ * sy
    else:
        rng -= tmp
    d.low, d.rng = low, rng
    m.cnt[i] += 1
    m.total += 1
    if i > 0:
        return m.sym[i], False
    # escape
    n, nt = m.num, m.num_tab
    if n != nt:
        if _bit(d):
            j = _uniform(d, n - nt) + 1 + nt
            m.cnt[j] += 2
            m.total += 2
            return m.sym[j], False
    n += 1
    m.num = n
    m.cnt[n] += 2
    m.total += 2
    if m.cap == n:
        m.total -= m.cnt[0]
        m.cnt[0] = 0
    return n, True


def _normalize(d):
    rng = d.rng
    if rng <= 0x800000:
        buf, pos, bit, low = d.buf, d.pos, d.bit, d.low
        while rng <= 0x800000:
            b = buf[pos]
            pos += 1
            low = ((((low << 1) + bit) << 7) | (b >> 1)) & 0xFFFFFFFF
            bit = b & 1
            rng = (rng << 8) & 0xFFFFFFFF
        d.pos, d.bit, d.low, d.rng = pos, bit, low, rng


def _uniform(d, n):
    """0x14020ab30: a value in [0, n)."""
    _normalize(d)
    help_ = d.rng // n
    t = d.low // help_
    if t >= n:
        t = n - 1
    x = t * help_
    d.low -= x
    if t + 1 < n:
        d.rng = help_
    else:
        d.rng -= x
    return t


def _bit(d):
    """0x14020ac90."""
    _normalize(d)
    help_ = d.rng >> 1
    t = d.low // help_
    if t >= 2:
        t = 1
    x = t * help_
    d.low -= x
    if t == 0:
        d.rng = help_
    else:
        d.rng -= x
    return t


def _sym(m, d, raw_range):
    v, new = _decode_symbol(m, d)
    if new:
        r = _uniform(d, raw_range)
        m.sym[v] = r
        return r
    return v


def _inline_model(cap):
    """The 65 length models (inline init in 0x14020a600): fixed thresholds."""
    return _Model(cap, 0x800, 0x80)


def _decode_stream(params, d, out, start, stop):
    """0x14020a600 setup + 0x14020a910 loop. Writes out[start:stop]; returns the end position."""
    p0, p1, p2 = params
    lit_range = p0 & 0x1FF
    window = p0 >> 9
    a40 = window + 1 if window < 4 else 4
    q = window >> 2
    a44 = q + 1 if q < 0x100 else 0x100
    a48 = (window >> 10) + 1
    lit_cap = p1 & 0x1FF
    lits = [_model_from_escape(lit_range - 1, lit_cap) for _ in range(4)]
    lens = []
    for g in range(4):
        cap = (p2 >> (24 - 8 * g)) & 0xFF
        for _ in range(16):
            lens.append(_inline_model(cap))
    lens.append(_inline_model(p2 & 0xFF))
    low_models = [_model_from_escape(a44 - 1, a44) for _ in range(a48)]
    m228 = _model_from_escape(a40 - 1, a40)
    m230 = _model_from_escape(a48 - 1, (p1 >> 19) + 1)
    ctx = 0
    spos = 0   # bytes decoded in this stream (+0xa4c)
    o = start
    while o < stop:
        L = _sym(lens[ctx], d, 0x41)
        ctx = L
        if L == 0:
            out[o] = _sym(lits[o & 3], d, lit_range) & 0xFF
            o += 1
            spos += 1
            continue
        maxoff = window if window < spos else spos
        n = LONG_LENGTHS[L - 61] if L >= 61 else L + 1
        a = _sym(m228, d, a40)
        b = _sym(m230, d, (maxoff >> 10) + 1)
        c = _sym(low_models[b], d, 0x100 if maxoff >= 0x400 else (maxoff >> 2) + 1)
        off = (b << 10) + (c << 2) + a + 1
        src = o - off
        if src < 0:
            raise Oodle1Error('match before buffer start at %d (offset %d)' % (o, off))
        if off >= n:
            out[o:o + n] = out[src:src + n]
        else:
            for k in range(n):
                out[o + k] = out[src + k]
        o += n
        spos += n
    return o


def decompress_ex(comp, stop0, stop1, size):
    """decompress() plus checks: (data, [end position of each stream], input bytes consumed)."""
    buf = bytes(comp) + bytes(64)
    params = [struct.unpack_from('<3I', buf, 12 * i) for i in range(3)]
    d = _Decoder(buf, 0x24)
    out = bytearray(size + 0x400)
    o = 0
    ends = []
    for i, stop in enumerate((stop0, stop1, size)):
        if o < stop:
            o = _decode_stream(params[i], d, out, o, stop)
        # (with nothing to decode Granny still re-initialises the models: no effect on output)
        ends.append(o)
    return bytes(out[:size]), ends, d.pos


def decompress(comp, stop0, stop1, size):
    """Decompress one Oodle1 section. comp: the compressed bytes; stop0/stop1: the section's
    first16bit/first8bit; size: its decompressed size. Returns `size` bytes."""
    return decompress_ex(comp, stop0, stop1, size)[0]
