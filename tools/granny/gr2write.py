"""gr2write.py: serialise a Granny object tree (as read by gr2.GR2) into a new, uncompressed Granny 2 file.

    f = gr2.GR2(data); root = f.root()
    ... edit root (dicts/lists; curve objects; Variant(...) for new curve data) ...
    out = write(f, root)            # bytes: little-endian 64-bit, format 7, every section stored

Layout written: section 0 = the objects (root object at offset 0) and every string, section 6 = the type
definitions (root type at offset 0), the other 6 sections empty, like FH2's own files. Pointer fixups for every
pointer; mixed-marshalling entries for every object whose type mixes 8/16-bit and 32-bit members (as Granny's
exporter does; only used to byte-swap). first16bit/first8bit = section size (only used for byte swapping and
Oodle). Objects shared in the tree (same Python object) are written once.

Types: members are taken from the file the object was read from (gr2.Member, refs into that file); a new curve
type can be given as a PType (see ptype()/PType) on a gr2.Variant via its `ptype` attribute.
"""
import struct
import zlib

try:
    from . import gr2
except ImportError:
    import gr2

G = gr2


class PMember:
    __slots__ = ('type', 'name', 'ref', 'width', 'extra')

    def __init__(self, type_, name, ref=None, width=0, extra=(0, 0, 0)):
        self.type, self.name, self.ref, self.width, self.extra = type_, name, ref, width, tuple(extra)


class PType:
    """A portable type: a list of PMember whose refs are PTypes."""
    __slots__ = ('members', '__weakref__')

    def __init__(self, members=None):
        self.members = members or []


_pcache = {}


def ptype(f, ref):
    """The PType of the type at ref in file f (cached; recursive types handled)."""
    key = (id(f), tuple(ref))
    if key in _pcache:
        return _pcache[key][1]
    pt = PType()
    _pcache[key] = (f, pt)          # keep f alive so id(f) stays unique
    for m in f.typedef(ref):
        r = ptype(f, m.ref) if (m.ref is not None and m.type != G.EMPTY_REF) else None
        pt.members.append(PMember(m.type, m.name, r, m.width, m.extra))
    return pt


def member_size(m):
    t = m.type
    if t == G.INLINE:
        n = type_size(m.ref)
    elif t in (G.REFERENCE, G.STRING, G.EMPTY_REF):
        n = 8
    elif t in (G.REF_TO_ARRAY, G.ARRAY_OF_REFS):
        n = 12
    elif t == G.VARIANT_REF:
        n = 16
    elif t == G.REF_TO_VARIANT_ARRAY:
        n = 20
    elif t == G.TRANSFORM:
        n = G.TRANSFORM_SIZE
    else:
        n = G.SCALAR[t][1]
    return n * (m.width if m.width > 0 else 1)


def type_size(pt):
    return sum(member_size(m) for m in pt.members)


def is_mixed(pt, _seen=None):
    """Has members narrower than 4 bytes (directly or inline)."""
    for m in pt.members:
        if m.type in G.SCALAR and G.SCALAR[m.type][1] < 4:
            return True
        if m.type == G.INLINE and is_mixed(m.ref):
            return True
    return False


def flat_scalar(pt):
    """The scalar member type if pt is a single plain scalar (the reader flattens such arrays)."""
    if len(pt.members) == 1 and pt.members[0].type in G.SCALAR and pt.members[0].width <= 0:
        return pt.members[0].type
    return None


class Writer:
    def __init__(self, src):
        self.src = src
        self.data = [bytearray() for _ in range(8)]
        self.fix = [[] for _ in range(8)]
        self.mm = [[] for _ in range(8)]
        self.objs = {}
        self.strs = {}
        self.types = {}
        self.keep = []
        self.queue = []

    # ------------------------------------------------------------ space
    def alloc(self, sec, size, align=4):
        b = self.data[sec]
        b += bytes((-len(b)) % align)
        off = len(b)
        b += bytes(size)
        return off

    def ptr(self, sec, off, target):
        if target is not None:
            self.fix[sec].append((off, target[0], target[1]))

    # ------------------------------------------------------------ strings and types
    def string(self, s):
        if s is None:
            return None
        if s not in self.strs:
            raw = s.encode('latin-1') + b'\0'
            off = self.alloc(0, len(raw), 1)
            self.data[0][off:off + len(raw)] = raw
            self.strs[s] = (0, off)
        return self.strs[s]

    def type_(self, pt):
        if pt is None:
            return None
        if id(pt) in self.types:
            return self.types[id(pt)]
        n = len(pt.members)
        off = self.alloc(6, 44 * (n + 1))
        self.types[id(pt)] = (6, off)
        self.keep.append(pt)
        for k, m in enumerate(pt.members):
            o = off + 44 * k
            struct.pack_into('<I', self.data[6], o, m.type)
            self.ptr(6, o + 4, self.string(m.name))
            if m.ref is not None:
                self.ptr(6, o + 12, self.type_(m.ref))
            struct.pack_into('<i3i', self.data[6], o + 20, m.width, *m.extra)
        return (6, off)

    # ------------------------------------------------------------ objects
    def obj(self, o, pt):
        if o is None:
            return None
        key = (id(o), id(pt))
        if key in self.objs:
            return self.objs[key]
        off = self.alloc(0, type_size(pt))
        self.objs[key] = (0, off)
        self.keep.append(o)
        if is_mixed(pt):
            self.mm[0].append((1, off) + self.type_(pt))
        self.queue.append((o, pt, 0, off))
        return (0, off)

    def array(self, lst, pt):
        if not lst:
            return None
        key = (id(lst), id(pt))
        if key in self.objs:
            return self.objs[key]
        sc = flat_scalar(pt)
        if sc is not None and not isinstance(lst[0], dict):
            f, sz = G.SCALAR[sc]
            off = self.alloc(0, sz * len(lst), max(sz, 1))
            struct.pack_into('<%d%s' % (len(lst), f), self.data[0], off, *lst)
            self.objs[key] = (0, off)
            self.keep.append(lst)
            return (0, off)
        es = type_size(pt)
        off = self.alloc(0, es * len(lst))
        self.objs[key] = (0, off)
        self.keep.append(lst)
        if is_mixed(pt):
            self.mm[0].append((len(lst), off) + self.type_(pt))
        for k, el in enumerate(lst):
            self.objs.setdefault((id(el), id(pt)), (0, off + k * es))
            self.queue.append((el, pt, 0, off + k * es))
        return (0, off)

    def run(self):
        while self.queue:
            o, pt, sec, off = self.queue.pop(0)
            self.fill(o, pt, sec, off)

    def variant_ptype(self, v):
        pt = getattr(v, 'ptype', None)
        if pt is not None:
            return pt
        if v.type_ref is None:
            return None
        return ptype(getattr(v, 'src', None) or self.src, v.type_ref)

    def fill(self, o, pt, sec, off):
        buf = self.data[sec]
        for m, key in zip(pt.members, G.member_keys(pt.members)):
            n = m.width if m.width > 0 else 1
            vals = o[key] if m.width > 0 else [o[key]]
            if len(vals) != n:
                raise ValueError('%s: %d values for width %d' % (m.name, len(vals), n))
            for v in vals:
                t = m.type
                if t in G.SCALAR:
                    f, sz = G.SCALAR[t]
                    struct.pack_into('<' + f, buf, off, v)
                elif t == G.INLINE:
                    self.fill(v, m.ref, sec, off)
                elif t == G.REFERENCE:
                    self.ptr(sec, off, self.obj(v, m.ref))
                elif t == G.EMPTY_REF:
                    pass
                elif t == G.STRING:
                    self.ptr(sec, off, self.string(v))
                elif t == G.REF_TO_ARRAY:
                    struct.pack_into('<i', buf, off, len(v))
                    self.ptr(sec, off + 4, self.array(v, m.ref))
                elif t == G.ARRAY_OF_REFS:
                    struct.pack_into('<i', buf, off, len(v))
                    if v:
                        ao = self.alloc(0, 8 * len(v))
                        for k, el in enumerate(v):
                            self.ptr(0, ao + 8 * k, self.obj(el, m.ref))
                        self.ptr(sec, off + 4, (0, ao))
                elif t == G.VARIANT_REF:
                    vpt = self.variant_ptype(v) if v is not None else None
                    if vpt is not None and v.obj is not None:
                        self.ptr(sec, off, self.type_(vpt))
                        self.ptr(sec, off + 8, self.obj(v.obj, vpt))
                elif t == G.REF_TO_VARIANT_ARRAY:
                    vpt = self.variant_ptype(v) if v is not None else None
                    if vpt is not None:
                        self.ptr(sec, off, self.type_(vpt))
                        struct.pack_into('<i', buf, off + 8, len(v.obj))
                        self.ptr(sec, off + 12, self.array(v.obj, vpt))
                elif t == G.TRANSFORM:
                    ss = v['ScaleShear']
                    struct.pack_into('<I3f4f9f', buf, off, v['Flags'], *v['Position'], *v['Orientation'],
                                     *ss[0], *ss[1], *ss[2])
                else:
                    raise ValueError('member type %d' % t)
                off += member_size(m) // n


def write(f, root, root_type=None):
    """Serialise `root` (with the type at root_type, default f's root type) into an uncompressed file."""
    w = Writer(f)
    rpt = root_type if isinstance(root_type, PType) else ptype(f, root_type or f.root_type)
    oref = (0, w.alloc(0, type_size(rpt)))   # root object at section 0 offset 0
    w.objs[(id(root), id(rpt))] = oref
    w.keep.append(root)
    tref = w.type_(rpt)                        # root type at section 6 offset 0
    w.queue.append((root, rpt) + oref)
    w.run()
    assert tref == (6, 0) and oref == (0, 0)
    nsec = 8
    secoff = f.secoff
    hdr_end = 0x20 + secoff + 44 * nsec
    pos = hdr_end
    body = bytearray()
    offs = []
    for i in range(nsec):
        pad = (-pos) % 4
        body += bytes(pad)
        pos += pad
        offs.append(pos)
        body += w.data[i]
        pos += len(w.data[i])
    tails = []
    for i in range(nsec):
        fx = b''.join(struct.pack('<3I', *e) for e in sorted(w.fix[i]))
        fo = pos
        body += fx
        pos += len(fx)
        mm = b''.join(struct.pack('<4I', *e) for e in w.mm[i])
        mo = pos
        body += mm
        pos += len(mm)
        tails.append((fo, len(w.fix[i]), mo, len(w.mm[i])))
    out = bytearray(f.magic_block)
    out += struct.pack('<5I', f.version, pos, 0, secoff, nsec)
    out += struct.pack('<2I', 6, 0) + struct.pack('<2I', 0, 0)
    out += struct.pack('<I', f.type_tag) + f.header_rest
    aligns = [s.align for s in f.sections] if len(f.sections) == nsec else [4] * nsec
    for i in range(nsec):
        n = len(w.data[i])
        fo, fc, mo, mc = tails[i]
        out += struct.pack('<11I', 0, offs[i], n, n, aligns[i], n, n, fo, fc, mo, mc)
    assert len(out) == hdr_end
    out += body
    struct.pack_into('<I', out, 0x28, zlib.crc32(bytes(out[0x20 + secoff:])) & 0xFFFFFFFF)
    return bytes(out)
