"""Reads Forza Motorsport (2023) zips, whose entries are packed with zip method 21: LZX in the chunked form the Xbox
compression library writes (each chunk: "FF, frame size, block size" or just "block size", big-endian 16-bit, then an
LZX frame). As a module: open_zip(path) gives an object with namelist() and read(name), as zipfile's; read() checks
what it unpacked against the zip's CRC and raises LzxError when they differ. As a program:

    fmzip.py <zip>                      lists it
    fmzip.py <zip> <out folder> [text]  unpacks the entries whose name has the text (all without it)
"""
import os
import struct
import sys
import zipfile
import zlib

# What a change here bumps when it changes the bytes read() gives: the importer keeps plain copies of the game's zips
# and writes them again when this is another number (fh6_car.use_fm()).
#   2: stored blocks read right (the 16 bits of padding, no pad byte) and every entry checked against its CRC. As 1,
#      about one entry in 2,500 came out wrong: 8 of 338 cars failed and 25 files of 25 others were wrong in silence.
READER = 2
WINDOW_BITS = 17      # found by trying 15 to 21 on a car's files: only this one unpacks them, and to the zip's CRCs
MIN_MATCH = 2
NUM_CHARS = 256
PRETREE = 20
ALIGNED = 8
SECONDARY = 249

EXTRA = []
BASE = []
_j = 0
for _i in range(0, 52, 2):
    EXTRA += [_j, _j]
    if _i != 0 and _j < 17:
        _j += 1
_j = 0
for _i in range(52):
    BASE.append(_j)
    _j += 1 << EXTRA[_i]


class LzxError(ValueError):
    pass


def _table(lens):
    """A lookup table for a canonical Huffman code: (table, bits). table[next `bits` bits] = symbol."""
    top = max(lens) if lens else 0
    if top == 0:
        return None, 0
    table = [0] * (1 << top)
    code = 0
    for n in range(1, top + 1):
        for sym, ln in enumerate(lens):
            if ln == n:
                lo = code << (top - n)
                hi = (code + 1) << (top - n)
                if hi > len(table):
                    raise LzxError('a Huffman code that overruns')
                table[lo:hi] = [sym] * (hi - lo)
                code += 1
        code <<= 1
    return table, top


class Lzx:
    def __init__(self, window_bits=WINDOW_BITS):
        self.wsize = 1 << window_bits
        slots = {15: 30, 16: 32, 17: 34, 18: 36, 19: 38, 20: 42, 21: 50}[window_bits]
        self.main_elements = NUM_CHARS + (slots << 3)
        self.win = bytearray(self.wsize)
        self.pos = 0
        self.R = [1, 1, 1]
        self.main_len = [0] * (self.main_elements + 64)
        self.len_len = [0] * (SECONDARY + 64)
        self.header_read = False
        self.block_type = 0
        self.block_left = 0
        self.main = self.length = self.aligned = None
        self.main_bits = self.length_bits = self.aligned_bits = 0

    # -- one frame: `data` is the frame's packed bytes, `want` how many bytes it unpacks to
    def frame(self, data, want):
        d = data
        n = len(d)
        p = 0
        buf = 0
        bits = 0

        def need(k):
            nonlocal buf, bits, p
            while bits < k:
                if p + 1 < n:
                    w = d[p] | d[p + 1] << 8
                elif p < n:
                    w = d[p]
                else:
                    w = 0
                p += 2
                buf = (buf << 16) | w
                bits += 16

        def take(k):
            nonlocal buf, bits
            if k == 0:
                return 0
            need(k)
            bits -= k
            v = buf >> bits
            buf &= (1 << bits) - 1
            return v

        def sym(table, tb):
            nonlocal buf, bits
            need(16)
            s = table[(buf >> (bits - tb)) & ((1 << tb) - 1)]
            return s

        def read_lengths(lens, first, last):
            nonlocal buf, bits
            pre = [take(4) for _ in range(PRETREE)]
            pt, pb = _table(pre)
            if pt is None:
                raise LzxError('an empty pretree')
            x = first
            while x < last:
                need(16)
                z = pt[(buf >> (bits - pb)) & ((1 << pb) - 1)]
                bits -= pre[z]
                buf &= (1 << bits) - 1
                if z == 17:
                    y = take(4) + 4
                    lens[x:x + y] = [0] * y
                    x += y
                elif z == 18:
                    y = take(5) + 20
                    lens[x:x + y] = [0] * y
                    x += y
                elif z == 19:
                    y = take(1) + 4
                    need(16)
                    z = pt[(buf >> (bits - pb)) & ((1 << pb) - 1)]
                    bits -= pre[z]
                    buf &= (1 << bits) - 1
                    z = lens[x] - z
                    if z < 0:
                        z += 17
                    lens[x:x + y] = [z] * y
                    x += y
                else:
                    z = lens[x] - z
                    if z < 0:
                        z += 17
                    lens[x] = z
                    x += 1

        if not self.header_read:
            if take(1):
                take(16)
                take(16)
            self.header_read = True
        win = self.win
        wsize = self.wsize
        wmask = wsize - 1
        pos = self.pos
        start = pos
        R0, R1, R2 = self.R
        togo = want
        while togo > 0:
            if self.block_left == 0:
                self.block_type = take(3)
                hi = take(16)
                lo = take(8)
                self.block_left = (hi << 8) | lo
                if self.block_type == 2:
                    al = [take(3) for _ in range(ALIGNED)]
                    self.aligned, self.aligned_bits = _table(al)
                    self.aligned_len = al
                if self.block_type in (1, 2):
                    read_lengths(self.main_len, 0, 256)
                    read_lengths(self.main_len, 256, self.main_elements)
                    self.main, self.main_bits = _table(self.main_len[:self.main_elements])
                    read_lengths(self.len_len, 0, SECONDARY)
                    self.length, self.length_bits = _table(self.len_len[:SECONDARY])
                elif self.block_type == 3:
                    # A stored block. After its header, 1 to 16 bits of padding up to the next 16-bit word: 16 of
                    # them, not none, when the header ends on a word (bits is under 16 here, after take(8)).
                    if bits == 0:
                        p += 2
                    bits = 0
                    buf = 0
                    if p + 12 > n:
                        raise LzxError('a stored block whose header runs past its chunk')
                    R0, R1, R2 = struct.unpack_from('<III', d, p)
                    p += 12
                else:
                    raise LzxError(f'block type {self.block_type}')
            this = min(self.block_left, togo)
            togo -= this
            self.block_left -= this
            if self.block_type == 3:
                if pos + this > wsize:
                    raise LzxError('a stored block past the window')
                if p + this > n:
                    raise LzxError('a stored block past its chunk')
                win[pos:pos + this] = d[p:p + this]
                p += this
                pos += this
                # No pad byte follows a stored block of odd length here (cabinet LZX has one): the next block's
                # header starts at the very next byte. Checked by CRC on stored blocks of both kinds.
                continue
            main, mb = self.main, self.main_bits
            mlen = self.main_len
            length, lb = self.length, self.length_bits
            llen = self.len_len
            aligned = self.block_type == 2
            at, ab = (self.aligned, self.aligned_bits) if aligned else (None, 0)
            mmask = (1 << mb) - 1
            lmask = (1 << lb) - 1 if lb else 0
            end = pos + this
            while pos < end:
                # need(16), inlined
                while bits < 16:
                    if p + 1 < n:
                        buf = (buf << 16) | d[p] | d[p + 1] << 8
                    elif p < n:
                        buf = (buf << 16) | d[p]
                    else:
                        buf <<= 16
                    p += 2
                    bits += 16
                s = main[(buf >> (bits - mb)) & mmask]
                bits -= mlen[s]
                buf &= (1 << bits) - 1
                if s < 256:
                    win[pos] = s
                    pos += 1
                    continue
                s -= 256
                ml = s & 7
                if ml == 7:
                    if length is None:
                        raise LzxError('a length code without a length tree')
                    need(16)
                    f = length[(buf >> (bits - lb)) & lmask]
                    bits -= llen[f]
                    buf &= (1 << bits) - 1
                    ml += f
                ml += MIN_MATCH
                mo = s >> 3
                if mo > 2:
                    extra = EXTRA[mo]
                    if not aligned:
                        if mo != 3:
                            mo = BASE[mo] - 2 + take(extra)
                        else:
                            mo = 1
                    else:
                        mo = BASE[mo] - 2
                        if extra > 3:
                            mo += take(extra - 3) << 3
                            need(16)
                            a = at[(buf >> (bits - ab)) & ((1 << ab) - 1)]
                            bits -= self.aligned_len[a]
                            buf &= (1 << bits) - 1
                            mo += a
                        elif extra == 3:
                            need(16)
                            a = at[(buf >> (bits - ab)) & ((1 << ab) - 1)]
                            bits -= self.aligned_len[a]
                            buf &= (1 << bits) - 1
                            mo += a
                        elif extra > 0:
                            mo += take(extra)
                        else:
                            mo = 1
                    R2 = R1
                    R1 = R0
                    R0 = mo
                elif mo == 0:
                    mo = R0
                elif mo == 1:
                    mo = R1
                    R1 = R0
                    R0 = mo
                else:
                    mo = R2
                    R2 = R0
                    R0 = mo
                src = pos - mo
                if pos + ml > wsize:
                    raise LzxError('a match past the window')
                if src >= 0 and mo >= ml:
                    win[pos:pos + ml] = win[src:src + ml]
                    pos += ml
                else:
                    for _ in range(ml):
                        win[pos] = win[(pos - mo) & wmask]
                        pos += 1
            if pos != end:
                raise LzxError('a match past its block')
        out = bytes(win[start:pos])
        self.pos = pos & wmask
        self.R = [R0, R1, R2]
        return out


def unpack(data, size, window_bits=WINDOW_BITS):
    """The whole of an entry's packed bytes to its `size` bytes."""
    lz = Lzx(window_bits)
    out = bytearray()
    p = 0
    n = len(data)
    while len(out) < size and p < n:
        if data[p] == 0xFF:
            frame, block = struct.unpack_from('>HH', data, p + 1)
            p += 5
        else:
            block = struct.unpack_from('>H', data, p)[0]
            frame = 0x8000
            p += 2
        if block == 0 or frame == 0:
            break
        out += lz.frame(data[p:p + block], frame)
        p += block
    if len(out) != size:
        raise LzxError(f'unpacked {len(out)} bytes, the zip says {size}')
    return bytes(out)


class FmZip:
    def __init__(self, path):
        self.path = path
        self.z = zipfile.ZipFile(path)
        self.f = open(path, 'rb')

    def namelist(self):
        return self.z.namelist()

    def infolist(self):
        return self.z.infolist()

    def read(self, name):
        i = name if isinstance(name, zipfile.ZipInfo) else self.z.getinfo(name)
        if i.compress_type != 21:
            return self.z.read(i)
        self.f.seek(i.header_offset)
        h = self.f.read(30)
        nl, el = struct.unpack_from('<HH', h, 26)
        self.f.seek(i.header_offset + 30 + nl + el)
        got = unpack(self.f.read(i.compress_size), i.file_size)
        if zlib.crc32(got) != i.CRC:
            raise LzxError(f'{i.filename} unpacked to another CRC than the zip records')
        return got


def open_zip(path):
    return FmZip(path)


if __name__ == '__main__':
    z = open_zip(sys.argv[1])
    if len(sys.argv) < 3:
        for i in z.infolist():
            print(f'{i.file_size:10} {i.compress_type:3} {i.filename}')
        sys.exit(0)
    out, want = sys.argv[2], (sys.argv[3].lower() if len(sys.argv) > 3 else '')
    done = 0
    for i in z.infolist():
        if i.is_dir() or want not in i.filename.lower():
            continue
        target = os.path.join(out, *i.filename.replace(chr(92), '/').split('/'))
        if not os.path.abspath(target).startswith(os.path.abspath(out)):
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as f:
            f.write(z.read(i))
        done += 1
    print(done, 'file(s) unpacked')
