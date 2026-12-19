"""gr2.py: Granny 2 (file format 7, little-endian 64-bit) container reader/writer for FH2.

    f = GR2(bytes)            # decompresses Oodle1 sections, reads fixups
    root = f.root()           # the object tree (dicts / lists), via the file's own type tree
    data = f.to_uncompressed()  # the same file with every section stored (compression 0)

Layout (verified against FH2's files):
  0x00 magic (16) | header size u32 (0x1c8) | header format u32 | 8 reserved
  0x20 version 7, total size, CRC (zlib.crc32 of file[0x68:]), section array offset (0x48, from 0x20),
       section count (8), root type ref (sec, off), root object ref (sec, off), type tag,
       extra tags[4], string-database CRC, reserved[3]
  0x68 section headers, 44 bytes each: format, data offset, compressed size, decompressed size,
       alignment, first16bit (stop0), first8bit (stop1), pointer-fixup offset, fixup count,
       mixed-marshalling offset, mixed-marshalling count
  pointer fixup: u32 offset-in-section, u32 target section, u32 target offset (12 bytes, never compressed)
  mixed marshalling: u32 count, u32 offset, type ref (sec, off) (16 bytes)
  type definition entry (44 bytes, packed): u32 member type, name ptr(8), reference-type ptr(8),
       i32 array width, i32 extra[3], u64 ignored
Structures are packed (no alignment padding) with 8-byte pointers.
"""
import struct
import zlib

try:
    from . import oodle1
except ImportError:  # run as a plain module
    import oodle1

MAGIC_LE64 = bytes.fromhex('e59b495e6f631f141e13eba990beedc4')

# granny_member_type
END, INLINE, REFERENCE, REF_TO_ARRAY, ARRAY_OF_REFS, VARIANT_REF, SWITCHABLE, REF_TO_VARIANT_ARRAY, \
    STRING, TRANSFORM, REAL32, INT8, UINT8, BINORMAL_INT8, NORMAL_UINT8, INT16, UINT16, BINORMAL_INT16, \
    NORMAL_UINT16, INT32, UINT32, REAL16, EMPTY_REF = range(23)

MEMBER_NAMES = ['End', 'Inline', 'Reference', 'ReferenceToArray', 'ArrayOfReferences', 'VariantReference',
                'Switchable', 'ReferenceToVariantArray', 'String', 'Transform', 'Real32', 'Int8', 'UInt8',
                'BinormalInt8', 'NormalUInt8', 'Int16', 'UInt16', 'BinormalInt16', 'NormalUInt16', 'Int32',
                'UInt32', 'Real16', 'EmptyReference']

SCALAR = {REAL32: ('f', 4), INT8: ('b', 1), UINT8: ('B', 1), BINORMAL_INT8: ('b', 1), NORMAL_UINT8: ('B', 1),
          INT16: ('h', 2), UINT16: ('H', 2), BINORMAL_INT16: ('h', 2), NORMAL_UINT16: ('H', 2),
          INT32: ('i', 4), UINT32: ('I', 4), REAL16: ('e', 2)}
PTR = 8
TRANSFORM_SIZE = 4 + 12 + 16 + 36


def member_keys(members):
    """The key each member's value has in an object's dict: its name, or for a name used before in the same type
    (3ds Max's extra data has dozens of members named '??') the name + NUL + how many came before it."""
    seen, out = {}, []
    for m in members:
        k = seen.get(m.name, 0)
        seen[m.name] = k + 1
        out.append(m.name if k == 0 else '%s\0%d' % (m.name, k))
    return out


class Member:
    __slots__ = ('type', 'name', 'ref', 'width', 'extra', 'loc')

    def __init__(self, type_, name, ref, width, extra, loc):
        self.type, self.name, self.ref, self.width, self.extra, self.loc = type_, name, ref, width, extra, loc

    def __repr__(self):
        return '<%s %s%s>' % (MEMBER_NAMES[self.type], self.name, '[%d]' % self.width if self.width else '')


class Variant:
    """A VariantReference: the object plus its type (members, and its ref in the source file `src`).
    For a new object give `ptype` (a gr2write.PType) instead."""
    __slots__ = ('type', 'obj', 'type_ref', 'src', 'ptype')

    def __init__(self, type_, obj, type_ref, src=None, ptype=None):
        self.type, self.obj, self.type_ref, self.src, self.ptype = type_, obj, type_ref, src, ptype

    def __repr__(self):
        return 'Variant(%r)' % (self.obj,)


class Section:
    __slots__ = ('format', 'data_off', 'csize', 'dsize', 'align', 'stop0', 'stop1', 'fix_off', 'fix_cnt',
                 'mm_off', 'mm_cnt', 'data', 'fixups', 'mm', 'ends', 'consumed')


class GR2:
    def __init__(self, data):
        data = bytes(data)
        if data[:16] != MAGIC_LE64:
            raise ValueError('not a little-endian 64-bit Granny file')
        self.raw = data
        self.magic_block = data[:32]
        (self.version, self.total, self.crc, self.secoff, nsec) = struct.unpack_from('<5I', data, 0x20)
        if self.version != 7:
            raise ValueError('Granny file version %d' % self.version)
        self.root_type = struct.unpack_from('<2I', data, 0x34)
        self.root_obj = struct.unpack_from('<2I', data, 0x3c)
        self.type_tag = struct.unpack_from('<I', data, 0x44)[0]
        self.header_rest = data[0x48:0x20 + self.secoff]   # extra tags, string crc, reserved
        self.sections = []
        for i in range(nsec):
            s = Section()
            s.ends, s.consumed = None, None
            (s.format, s.data_off, s.csize, s.dsize, s.align, s.stop0, s.stop1, s.fix_off, s.fix_cnt,
             s.mm_off, s.mm_cnt) = struct.unpack_from('<11I', data, 0x20 + self.secoff + 44 * i)
            comp = data[s.data_off:s.data_off + s.csize]
            if s.format == 0 or s.dsize == 0:
                s.data = comp[:s.dsize] if s.dsize else b''
                if len(s.data) != s.dsize:
                    raise ValueError('section %d truncated' % i)
            elif s.format == 2:
                s.data, s.ends, s.consumed = oodle1.decompress_ex(comp, s.stop0, s.stop1, s.dsize)
            else:
                raise ValueError('section %d: compression %d not supported' % (i, s.format))
            s.fixups = {}
            for k in range(s.fix_cnt):
                src, ts, to = struct.unpack_from('<3I', data, s.fix_off + 12 * k)
                s.fixups[src] = (ts, to)
            s.mm = [struct.unpack_from('<4I', data, s.mm_off + 16 * k) for k in range(s.mm_cnt)]
            self.sections.append(s)
        self._types = {}
        self._objs = {}
        self._where = {}

    # ---------------------------------------------------------------- low level
    def ptr(self, sec, off):
        return self.sections[sec].fixups.get(off)

    def unpack(self, fmt, sec, off):
        return struct.unpack_from('<' + fmt, self.sections[sec].data, off)

    def cstring(self, ref):
        if ref is None:
            return None
        d = self.sections[ref[0]].data
        e = d.index(b'\0', ref[1])
        return d[ref[1]:e].decode('latin-1')

    # ---------------------------------------------------------------- types
    def typedef(self, ref):
        """The member list of the type at ref (sec, off)."""
        ref = tuple(ref)
        if ref in self._types:
            return self._types[ref]
        out = []
        self._types[ref] = out
        sec, off = ref
        while True:
            t = self.unpack('I', sec, off)[0]
            if t == END:
                break
            name = self.cstring(self.ptr(sec, off + 4))
            rt = self.ptr(sec, off + 12)
            width, e0, e1, e2 = self.unpack('i3i', sec, off + 20)
            out.append(Member(t, name, rt, width, (e0, e1, e2), (sec, off)))
            off += 44
        return out

    def member_size(self, m):
        t = m.type
        if t == INLINE:
            n = self.type_size(m.ref)
        elif t in (REFERENCE, STRING, EMPTY_REF):
            n = PTR
        elif t in (REF_TO_ARRAY, ARRAY_OF_REFS):
            n = 4 + PTR
        elif t == VARIANT_REF:
            n = 2 * PTR
        elif t == REF_TO_VARIANT_ARRAY:
            n = PTR + 4 + PTR
        elif t == TRANSFORM:
            n = TRANSFORM_SIZE
        elif t in SCALAR:
            n = SCALAR[t][1]
        else:
            raise ValueError('member type %d' % t)
        return n * (m.width if m.width > 0 else 1)

    def type_size(self, ref):
        return sum(self.member_size(m) for m in self.typedef(ref))

    # ---------------------------------------------------------------- objects
    def root(self):
        return self.read(self.root_obj, self.root_type)

    def read(self, ref, type_ref):
        """Read the object at ref with the type at type_ref (cached, so shared objects stay shared)."""
        if ref is None:
            return None
        key = (tuple(ref), tuple(type_ref))
        if key in self._objs:
            return self._objs[key]
        obj = {}
        self._objs[key] = obj
        self._where[id(obj)] = (tuple(ref), tuple(type_ref))
        self._fill(obj, ref[0], ref[1], type_ref)
        return obj

    def offset_of(self, obj, member):
        """(section, offset in section) of a member of an object read by read()/root()."""
        (sec, off), tref = self._where[id(obj)]
        for m in self.typedef(tref):
            if m.name == member:
                return sec, off
            off += self.member_size(m)
        raise KeyError(member)

    def file_offset(self, sec, off):
        """File offset of a section offset (stored sections only)."""
        s = self.sections[sec]
        if s.format != 0:
            raise ValueError('section %d is compressed' % sec)
        return s.data_off + off

    def _fill(self, obj, sec, off, type_ref):
        td = self.typedef(type_ref)
        for m, key in zip(td, member_keys(td)):
            n = m.width if m.width > 0 else 1
            vals = []
            for _ in range(n):
                v, size = self._member(m, sec, off)
                vals.append(v)
                off += size
            obj[key] = vals if m.width > 0 else vals[0]
        return off

    def _member(self, m, sec, off):
        t = m.type
        if t in SCALAR:
            f, size = SCALAR[t]
            return self.unpack(f, sec, off)[0], size
        if t == INLINE:
            o = {}
            end = self._fill(o, sec, off, m.ref)
            return o, end - off
        if t == REFERENCE:
            return self.read(self.ptr(sec, off), m.ref), PTR
        if t == EMPTY_REF:
            return self.ptr(sec, off), PTR
        if t == STRING:
            return self.cstring(self.ptr(sec, off)), PTR
        if t == REF_TO_ARRAY:
            cnt = self.unpack('i', sec, off)[0]
            p = self.ptr(sec, off + 4)
            out = []
            if cnt and p:
                td = self.typedef(m.ref)
                if len(td) == 1 and td[0].type in SCALAR and td[0].width <= 0:
                    # an array of one plain scalar (e.g. Real32, UInt16): read it flat
                    f, sz = SCALAR[td[0].type]
                    return list(struct.unpack_from('<%d%s' % (cnt, f), self.sections[p[0]].data, p[1])), 4 + PTR
                es = self.type_size(m.ref)
                for k in range(cnt):
                    out.append(self.read((p[0], p[1] + k * es), m.ref))
            return out, 4 + PTR
        if t == ARRAY_OF_REFS:
            cnt = self.unpack('i', sec, off)[0]
            p = self.ptr(sec, off + 4)
            out = []
            if cnt and p:
                for k in range(cnt):
                    out.append(self.read(self.ptr(p[0], p[1] + k * PTR), m.ref))
            return out, 4 + PTR
        if t == VARIANT_REF:
            tr = self.ptr(sec, off)
            orf = self.ptr(sec, off + PTR)
            obj = self.read(orf, tr) if (tr and orf) else None
            return Variant(self.typedef(tr) if tr else None, obj, tr, self), 2 * PTR
        if t == REF_TO_VARIANT_ARRAY:
            tr = self.ptr(sec, off)
            cnt = self.unpack('i', sec, off + PTR)[0]
            p = self.ptr(sec, off + PTR + 4)
            out = []
            if tr and cnt and p:
                es = self.type_size(tr)
                for k in range(cnt):
                    out.append(self.read((p[0], p[1] + k * es), tr))
            return Variant(self.typedef(tr) if tr else None, out, tr, self), PTR + 4 + PTR
        if t == TRANSFORM:
            v = self.unpack('I3f4f9f', sec, off)
            return {'Flags': v[0], 'Position': list(v[1:4]), 'Orientation': list(v[4:8]),
                    'ScaleShear': [list(v[8:11]), list(v[11:14]), list(v[14:17])]}, TRANSFORM_SIZE
        raise ValueError('member type %d (%s)' % (t, m.name))

    # ---------------------------------------------------------------- type tree dump
    def type_tree(self, ref=None, seen=None, depth=0, out=None):
        """Lines describing the type tree from the root type (each named type expanded once)."""
        if ref is None:
            ref = self.root_type
        if out is None:
            out = []
            seen = set()
        for m in self.typedef(ref):
            w = '[%d]' % m.width if m.width else ''
            out.append('%s%s %s%s' % ('  ' * depth, MEMBER_NAMES[m.type], m.name, w))
            if m.ref is not None and m.type != EMPTY_REF:
                k = tuple(m.ref)
                if k in seen:
                    out[-1] += '  (see above)'
                else:
                    seen.add(k)
                    self.type_tree(m.ref, seen, depth + 1, out)
        return out

    # ---------------------------------------------------------------- writer
    def to_uncompressed(self):
        """Re-emit this file with every section stored uncompressed (format 0)."""
        nsec = len(self.sections)
        hdr_end = 0x20 + self.secoff + 44 * nsec
        body = bytearray()
        heads = []
        pos = hdr_end
        # section data first (aligned to 4), then fixups + marshalling per section, like FH2's own files
        offs = []
        for s in self.sections:
            pad = (-pos) % 4
            body += bytes(pad)
            pos += pad
            offs.append(pos)
            body += s.data
            pos += len(s.data)
        tails = []
        for s in self.sections:
            fo = pos
            fx = b''.join(struct.pack('<3I', k, *v) for k, v in sorted(s.fixups.items()))
            body += fx
            pos += len(fx)
            mo = pos
            mm = b''.join(struct.pack('<4I', *e) for e in s.mm)
            body += mm
            pos += len(mm)
            tails.append((fo, len(s.fixups), mo, len(s.mm)))
        for i, s in enumerate(self.sections):
            fo, fc, mo, mc = tails[i]
            heads.append(struct.pack('<11I', 0, offs[i], len(s.data), len(s.data), s.align, s.stop0, s.stop1,
                                     fo, fc, mo, mc))
        total = pos
        out = bytearray(self.magic_block)
        out += struct.pack('<5I', self.version, total, 0, self.secoff, nsec)
        out += struct.pack('<2I', *self.root_type) + struct.pack('<2I', *self.root_obj)
        out += struct.pack('<I', self.type_tag) + self.header_rest
        out += b''.join(heads)
        assert len(out) == hdr_end, (len(out), hdr_end)
        out += body
        struct.pack_into('<I', out, 0x28, zlib.crc32(bytes(out[0x68:])) & 0xFFFFFFFF)
        return bytes(out)


def crc_ok(data):
    return struct.unpack_from('<I', data, 0x28)[0] == zlib.crc32(data[0x68:]) & 0xFFFFFFFF
