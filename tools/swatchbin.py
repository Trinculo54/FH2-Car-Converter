"""FH2 car thumbnails (Stripped\\RC<n>.zip's Thumbnail_<id>_Big/_Small.swatchbin) and AO maps: reading and writing.

A swatchbin is a Grub bundle with one TXCB texture block. A thumbnail's is BC7 (16-byte 4x4 blocks),
one mip, 816x459 (_Big) or 192x108 (_Small), its blocks laid out as the Xbox One GPU tiles them
(2D thin macro tiling): padded to whole 64x32-block macro tiles (1024x512 and 256x128 pixels); in a
block's 8x8 micro tile its bits go x0 y0 x1 y1 x2 y2; 4 pipes (P4_16x16), 8 banks of width and
height 1, macro tile aspect 2, a 256-byte pipe interleave. Found by decoding the game's own
thumbnails (they come out whole only so).

Writing keeps the game's header (the Grub and TXCB headers of a stock thumbnail of the same size)
and puts new BC7 data under it. The BC7 encoder uses mode 6 (one line of colours per block, 7-bit
RGBA endpoints with a shared bit, 4-bit indices): plenty for a thumbnail. The game's thumbnails and maker
logos have premultiplied alpha, and encode() writes them so (its docstring has the story).

A car's AO maps (Textures\\AO\\<part>_AO.swatchbin in its zip) are 8-bit, one channel (255 is no occlusion),
with every mip, tiled as _r8_layout says; the TXCH header has the width and height (u16) at 16 and 18, the mip
count at 28 and these maps' format and tiling bytes at 31..34 (6e 02 00 90). A part's model reads its AO map
through TEXCOORD2 and its mesh's UV transform for it (offset + value * scale). FH6's are BC4 in row order
(Grub 1.1; width and height as u32s at 24 and 28 of TXCH), mip 0 first.

As a script:
  swatchbin.py decode <swatchbin> <out.png>                           (a thumbnail, or an AO map's mip 0)
  swatchbin.py ao <FH6 AO swatchbin> <game Mount folder> <base car> <its AO map in its zip> <out swatchbin>
                                                                      (the FH6 map as the base car's, its size)
  swatchbin.py encode <image> <template swatchbin> <out swatchbin>   (the image is fitted to the
                                                                      template's size, kept in
                                                                      proportion, on transparent)
  swatchbin.py fh6 <FH6 Content folder> <FH6 car id> <out.png>       (that car's FH6 thumbnail)

A car's dash display textures (UI\\Textures\\*.swatchbin, which its page, UI\\<car>.xaml, names as .png) are 32-bit
RGBA (R first; premultiplied alpha, as the 2015 car's G marker's edges have it: its colour times alpha), one mip, tiled as the thumbnails are with a pixel for a block (4-byte elements;
padded to 64 x 32 pixels): the 2015 Mustang GT's 590 x 344 MFD comes out whole only so. (Its 32 x 32 G marker,
4096 bytes, isn't padded, so small ones are laid out otherwise.)

Any texture: both games keep a texture's format in its header (FH2: (u16 at TXCH +31 >> 5) & 31, its low two bits
the tiling; FH6: the u32 at +64; the same numbers, FORMATS). fh2_plan() lays out every FH2 texture (36,987 of 36,987
but cubes and arrays come back byte for byte), and decode_fh2(), decode_fh6_image() and encode_fh2() read and write
any of them by it. The functions above (AO maps, maps with mips, dash textures) go through them: each takes any
spelling and size of its kind, and writes signed maps as signed.

FH6's thumbnails (media\\Stripped\\RC<n>HiRes.zip's thumbnail_<id>_Big.swatchbin, 1340 x 752; RC<n>.zip has
a 670 x 376 one) are simpler: a Grub 1.1 bundle with one TXCB block, width and height as u32s at 0x4C
and 0x50, BC7 data at 0x8C in plain row order (it's the PC build). An FH6 car's id is in its
Data_Car.str names (IDS_DisplayName_<id>); the 2025 Mustang GTD is 4270.
"""
import io
import os
import struct
import sys

import numpy as np
from PIL import Image

HEADER = 0x53  # Grub header, one block record, TXCB/TXCH header


def info(sw):
    """(width, height, data offset, data size) of a one-mip texture swatchbin."""
    magic, _, nblk, hsize, total = struct.unpack_from('<4sHHII', sw, 0)
    tag, _, _, hoff, doff, dsize = struct.unpack_from('<4sHHIII', sw, 0x10)
    if magic != b'burG' or nblk != 1 or tag != b'BCXT':
        raise ValueError('not a one-texture swatchbin')
    w, h = struct.unpack_from('<HH', sw, hoff + 24)
    return w, h, doff, dsize


def padded(w, h):
    """Size in blocks, padded to whole 64x32-block macro tiles."""
    bw, bh = (w + 3) // 4, (h + 3) // 4
    return -(-bw // 64) * 64, -(-bh // 32) * 32


def tiled_index(bw, bh, size=16):
    """For each block (row, column) of a padded bw x bh texture, its index in the tiled data: BC blocks (16 bytes),
    or the pixels of a 32-bit texture (size 4)."""
    def bit(v, n):
        return (v >> n) & 1
    by, bx = np.mgrid[0:bh, 0:bw]
    lx, ly = bx & 7, by & 7
    elem = (bit(lx, 0) | bit(ly, 0) << 1 | bit(lx, 1) << 2 | bit(ly, 1) << 3 | bit(lx, 2) << 4 | bit(ly, 2) << 5) * size
    pipes, banks, pipe_interleave = 4, 8, 256
    mt_w, mt_h = 64, 32  # 8 * bank width * pipes * aspect, 8 * bank height * banks / aspect
    macro = ((by // mt_h) * (bw // mt_w) + bx // mt_w) * (mt_w * mt_h * size) // (pipes * banks)
    total = elem + macro
    pipe = (bit(bx, 3) ^ bit(by, 3) ^ bit(bx, 4)) | (bit(bx, 4) ^ bit(by, 4)) << 1  # P4_16x16
    tx, ty = bx // 8 // pipes, by // 8
    bank = (bit(tx, 0) ^ bit(ty, 2)) | (bit(tx, 1) ^ bit(ty, 1) ^ bit(ty, 2)) << 1 | (bit(tx, 2) ^ bit(ty, 0)) << 2
    addr = (total & 255) | pipe << 8 | bank << 10 | (total >> 8) << 13
    return addr // size


def _ui_size(sw):
    w, h, doff, dsize = info(sw)
    pw, ph = -(-w // 64) * 64, -(-h // 32) * 32
    if pw * ph * 4 != dsize:
        raise ValueError(f'{w}x{h}: {dsize} bytes, not a padded 32-bit texture')
    return w, h, pw, ph, doff, dsize


def decode_ui(sw):
    """A dash display texture (32-bit RGBA, one mip; 2D tiled, or 1D for the small ones) as an RGBA image (its
    colours as stored: premultiplied)."""
    hd = _fh2_checked(sw)
    if hd['fmt'] != 'rgba8':
        raise ValueError(f'{hd["w"]}x{hd["h"]} {hd["fmt"]}: not a 32-bit texture')
    return decode_fh2(sw)


def encode_ui(image, template):
    """A dash display texture of `image` (straight alpha; made the template's size) under the template's headers,
    its colours premultiplied as the game wants them (straight ones drew text with bright, hollow edges)."""
    hd = _fh2_checked(template)
    if hd['fmt'] != 'rgba8' or hd['mips'] != 1:
        raise ValueError(f'{hd["w"]}x{hd["h"]} {hd["fmt"]}, {hd["mips"]} mips: not a dash display texture')
    w, h = hd['w'], hd['h']
    f = np.asarray(image.convert('RGBA')).astype(np.float32) / 255
    f[..., :3] *= f[..., 3:]
    if f.shape[:2] != (h, w):
        f = np.stack([np.asarray(Image.fromarray(f[..., c]).resize((w, h), Image.LANCZOS)) for c in range(4)], -1).clip(0, 1)
        f[..., :3] = np.minimum(f[..., :3], f[..., 3:])
    return encode_fh2([(f * 255 + 0.5).astype(np.uint8)], template)


def new_ui(image, premultiplied=False):
    """An FH2 dash display texture of `image` (RGBA) at its own size: 32-bit, one mip, 2D tiled when it holds a whole
    64 x 32 macro tile, else 1D. Its header is what every one of the 434 kinds of stock dash texture has: Grub 1.0
    with one BCXT blob (header 0x53 bytes), its TXCH value at 0x30: GUID 0...01, width, height, 1, width, height, 1,
    one mip, then 0xae 0x01 0x00 0x98 for 2D or 0xad 0x01 0x00 0x48 for 1D (format 13, rgba8). Its colours are
    premultiplied as the game wants them, unless `premultiplied` says they are already."""
    im = image.convert('RGBA')
    w, h = im.size
    tile = 2 if w >= 64 and h >= 32 else 1
    size = fh2_size(w, h, 1, 'rgba8', tile)
    head = (b'burG' + struct.pack('<HHII', 1, 1, 0x53, 0x53 + size) +
            b'BCXT' + struct.pack('<HHIIII', 2, 1, 0x28, 0x53, size, size) +
            b'HCXT' + struct.pack('<HH', 0x230, 8) +
            bytes(15) + b'\x01' + struct.pack('<6H', w, h, 1, w, h, 1) +
            (bytes([1, 1, 0, 0xae, 1, 0, 0x98]) if tile == 2 else bytes([1, 1, 0, 0xad, 1, 0, 0x48])))
    f = np.asarray(im).astype(np.float32)
    if not premultiplied:
        f[..., :3] *= f[..., 3:] / 255
    return encode_fh2([(f + 0.5).clip(0, 255).astype(np.uint8)], head + bytes(size))


def _dds(w, h, dxgi, payload):
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DX10', 0, 0, 0, 0, 0)
    hdr = struct.pack('<IIIIIII', 124, 0x81007, h, w, len(payload), 0, 1) + b'\0' * 44 + pf + \
        struct.pack('<IIIII', 0x1000, 0, 0, 0, 0)
    return b'DDS ' + hdr + struct.pack('<IIIII', dxgi, 3, 0, 1, 0) + payload


def _dds_bc7(w, h, payload):
    return _dds(w, h, 98, payload)


def decode(sw):
    """The thumbnail as an RGBA image."""
    w, h, doff, dsize = info(sw)
    bw, bh = padded(w, h)
    tiled = np.frombuffer(sw[doff:doff + bw * bh * 16], np.uint8).reshape(-1, 16)
    linear = tiled[tiled_index(bw, bh).ravel()].tobytes()
    im = Image.open(io.BytesIO(_dds_bc7(bw * 4, bh * 4, linear))).convert('RGBA')
    return im.crop((0, 0, w, h))


# --- BC7 mode 6 ---
_W4 = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64], np.int32)


def _quantize(e):
    """8-bit endpoints (n, 4) -> (7-bit values, shared bit), the closer of the two shared bits."""
    best = None
    for p in (0, 1):
        q = np.clip(np.round((e - p) / 2), 0, 127).astype(np.int32)
        err = (((q * 2 + p) - e) ** 2).sum(1)
        if best is None:
            best = (q, np.full(len(e), p), err)
        else:
            take = err < best[2]
            best = (np.where(take[:, None], q, best[0]), np.where(take, p, best[1]), np.where(take, err, best[2]))
    return best[0], best[1]


def encode_bc7(rgba):
    """RGBA pixels (H, W, 4), H and W multiples of 4 -> BC7 blocks in row order (bytes)."""
    h, w = rgba.shape[:2]
    px = rgba.reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4).astype(np.float64)
    n = len(px)
    # endpoints: the block's colours along their main direction
    mean = px.mean(1)
    d = px - mean[:, None]
    cov = np.einsum('nki,nkj->nij', d, d)
    v = np.ones((n, 4)) / 2
    for _ in range(8):
        v = np.einsum('nij,nj->ni', cov, v)
        v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    t = np.einsum('nki,ni->nk', d, v)
    e0 = np.clip(mean + t.min(1)[:, None] * v, 0, 255)
    e1 = np.clip(mean + t.max(1)[:, None] * v, 0, 255)
    q0, p0 = _quantize(e0)
    q1, p1 = _quantize(e1)
    c0, c1 = q0 * 2 + p0[:, None], q1 * 2 + p1[:, None]
    pal = ((64 - _W4)[None, :, None] * c0[:, None] + _W4[None, :, None] * c1[:, None] + 32) >> 6  # (n, 16, 4)
    err = ((px[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(3)  # (n, 16 pixels, 16 entries)
    idx = err.argmin(2)
    # pixel 0's index has no top bit: swap the ends where it would need one
    swap = idx[:, 0] >= 8
    q0, q1 = np.where(swap[:, None], q1, q0), np.where(swap[:, None], q0, q1)
    p0, p1 = np.where(swap, p1, p0), np.where(swap, p0, p1)
    idx = np.where(swap[:, None], 15 - idx, idx)

    lo = np.zeros(n, np.uint64)
    hi = np.zeros(n, np.uint64)

    def put(val, pos, bits):
        nonlocal lo, hi
        val = val.astype(np.uint64) & np.uint64((1 << bits) - 1)
        for b in range(bits):
            p = pos + b
            bitv = (val >> np.uint64(b)) & np.uint64(1)
            if p < 64:
                lo |= bitv << np.uint64(p)
            else:
                hi |= bitv << np.uint64(p - 64)

    put(np.full(n, 1 << 6), 0, 7)  # mode 6
    pos = 7
    for ch in range(4):
        put(q0[:, ch], pos, 7)
        put(q1[:, ch], pos + 7, 7)
        pos += 14
    put(p0, 63, 1)
    put(p1, 64, 1)
    put(idx[:, 0], 65, 3)
    for i in range(1, 16):
        put(idx[:, i], 68 + 4 * (i - 1), 4)
    out = np.empty((n, 2), '<u8')
    out[:, 0], out[:, 1] = lo, hi
    return out.tobytes()


def straight_alpha(rgba):
    """Whether a picture's colours (an (H, W, 4) array) are straight, not premultiplied by its alpha: more than a
    twentieth of its half-see-through pixels have a colour well above their alpha, which a premultiplied picture
    cannot have. Forza Motorsport's thumbnails and logos are straight (26% to 57% of such pixels on eleven cars'
    thumbnails); FH2's, FH5's and FH6's are premultiplied (none). A straight picture dark all along its edges reads
    as premultiplied, and loses nothing by it: treated so, a pixel is too bright by its colour at most."""
    a = np.asarray(rgba).astype(np.float32)
    part = (a[..., 3] > 16) & (a[..., 3] < 240)
    if not part.any():
        return False
    return float((a[..., :3][part].max(1) > a[..., 3][part] * 1.25 + 8).mean()) > 0.05


def encode(image, template, premultiplied=None):
    """A thumbnail swatchbin for `image` (PIL), with `template`'s header and size: shrunk to fit if it is larger,
    in the middle, see-through round it.

    FH2's own thumbnails and maker logos have premultiplied alpha (on its white logos' edges the colour is the
    alpha; no thumbnail has an edge pixel brighter than its alpha), and the game draws them so: colour plus the
    ground times one less alpha. So this writes premultiplied colours. `premultiplied` says what `image` has:
    False for straight (a PNG's usual), True for premultiplied, None to tell by looking (straight_alpha()), since
    the pictures the converter is given are both: Motorsport's straight, the Horizon games' premultiplied.

    The shrinking is done on premultiplied colours, channel by channel. (It used to go through PIL's RGBA resize,
    which takes its input for straight: a premultiplied picture came out with straight colours on every edge the
    shrinking made, and a straight one was written straight. Either way the game added edge pixels' colours in
    full: a bright ragged line round every converted car's picture, seen in game on 2026-12-08.)"""
    w, h, doff, dsize = info(template)
    bw, bh = padded(w, h)
    if doff != HEADER or dsize != bw * bh * 16:
        raise ValueError('template is not a thumbnail laid out as expected')
    px = np.asarray(image.convert('RGBA')).astype(np.float32)
    if premultiplied is None:
        premultiplied = not straight_alpha(px)
    if not premultiplied:
        px[..., :3] *= px[..., 3:] / 255
    ih, iw = px.shape[:2]
    scale = min(w / iw, h / ih, 1.0)
    sw_, sh_ = max(1, round(iw * scale)), max(1, round(ih * scale))
    if (sw_, sh_) != (iw, ih):
        px = np.stack([np.asarray(Image.fromarray(px[..., c]).resize((sw_, sh_), Image.LANCZOS)) for c in range(4)], -1)
        px = px.clip(0, 255)
    px[..., :3] = np.minimum(px[..., :3], px[..., 3:])  # nothing brighter than its alpha: what premultiplied means
    canvas = np.zeros((bh * 4, bw * 4, 4), np.uint8)
    x, y = (w - sw_) // 2, (h - sh_) // 2
    canvas[y:y + sh_, x:x + sw_] = (px + 0.5).astype(np.uint8)
    linear = np.frombuffer(encode_bc7(canvas), np.uint8).reshape(-1, 16)
    tiled = np.empty_like(linear)
    tiled[tiled_index(bw, bh).ravel()] = linear
    return template[:doff] + tiled.tobytes()


def decode_fh6(sw):
    """An FH6 thumbnail swatchbin as an RGBA image."""
    if sw[:6] != b'burG\x01\x01' or sw[0x14:0x18] != b'BCXT':
        raise ValueError('not an FH6 thumbnail swatchbin')
    w, h = struct.unpack_from('<II', sw, 0x4C)
    bw, bh = (w + 3) // 4, (h + 3) // 4
    data = sw[0x8C:0x8C + bw * bh * 16]
    if len(data) != bw * bh * 16:
        raise ValueError('the thumbnail is shorter than its size says')
    return Image.open(io.BytesIO(_dds_bc7(bw * 4, bh * 4, data))).convert('RGBA').crop((0, 0, w, h))


# --- AO maps ---

AO_FORMAT = b'\x6e\x02\x00\x90'  # TXCH bytes 31..34 of FH2's AO maps: 8-bit, one channel, tiled as _r8_layout
# The small ones' other spelling (357 of 9890 stock maps: 16 x 16, 64 x 64, 128 x 32; engine bays, exhausts): the same
# pixels, every mip in _r8_layout's 1D thin tiles (checked mip against mip on all of them, r 0.98 at the least).
AO_FORMAT_SMALL = b'\x6d\x02\x00\x40'


def _texture(sw):
    """(offset of the TXCH value, data offset, data size) of a one-texture swatchbin, Grub 1.0 (FH2) or 1.1 (FH6)."""
    if sw[:4] != b'burG':
        raise ValueError('not a swatchbin')
    if sw[4:6] == b'\x01\x00':
        count, pos = struct.unpack_from('<H', sw, 6)[0], 16
    else:
        count, pos = struct.unpack_from('<I', sw, 16)[0], 20
    tag, _, _, mcount, moff, doff, size, _ = struct.unpack_from('<4sBBHIIII', sw, pos)
    if count != 1 or tag != b'BCXT':
        raise ValueError('not a one-texture swatchbin')
    for j in range(mcount):
        mtag, _, off = struct.unpack_from('<4sHH', sw, moff + 8 * j)
        if mtag == b'HCXT':
            return moff + 8 * j + off, doff, size
    raise ValueError('the texture has no TXCH header')


def _r8_layout(w, h):
    """Where an 8-bit mip's pixels go in its data (byte offsets, h x w), and its size. A mip holding a whole
    128 x 64 macro tile is 2D thin tiled (P4_16x16 pipes, 8 banks of width 1 and height 4, macro tile aspect 4,
    256-byte pipe interleave), a smaller one 1D thin (8 x 8 micro tiles in row order); in a micro tile the bits
    go x0 y0 x1 y1 x2 y2. A mip takes at least 256 bytes. Found by decoding the game's own AO maps, every mip."""
    def bit(v, n):
        return (v >> n) & 1
    macro_tiled = w >= 128 and h >= 64
    pw, ph = (-(-w // 128) * 128, -(-h // 64) * 64) if macro_tiled else (-(-w // 8) * 8, -(-h // 8) * 8)
    y, x = np.mgrid[0:ph, 0:pw]
    micro = bit(x, 0) | bit(y, 0) << 1 | bit(x, 1) << 2 | bit(y, 1) << 3 | bit(x, 2) << 4 | bit(y, 2) << 5
    if macro_tiled:
        pipes, banks, bank_h = 4, 8, 4
        macro = ((y // 64) * (pw // 128) + x // 128) * (128 * 64)
        total = micro + ((y // 8) % bank_h) * 64 + macro // (pipes * banks)
        pipe = (bit(x, 3) ^ bit(y, 3) ^ bit(x, 4)) | (bit(x, 4) ^ bit(y, 4)) << 1
        tx, ty = x // 8 // pipes, y // 8 // bank_h
        bank = (bit(tx, 0) ^ bit(ty, 2)) | (bit(tx, 1) ^ bit(ty, 1) ^ bit(ty, 2)) << 1 | (bit(tx, 2) ^ bit(ty, 0)) << 2
        addr = (total & 255) | pipe << 8 | bank << 10 | (total >> 8) << 13
    else:
        addr = ((y // 8) * (pw // 8) + x // 8) * 64 + micro
    return addr[:h, :w], max(pw * ph, 256)


# --- any texture, by its header's format ---
#
# Both games keep a texture's format in its TXCH header: FH2 as (u16 at +31 >> 5) & 31, FH6 as the u32 at +64, the
# same numbers. FH2's +31 low two bits are its tiling (2 2D thin, 1 1D thin); +33 is 0x12 for sRGB. Every FH2 texture
# but its 6 cubes and arrays (36,987 of 36,993, in all 25 spellings) adds up and comes back byte for byte by
# fh2_plan()'s layout, its mips agreeing with each other (each against the one above shrunk); every FH6 car texture's
# data is its mips in row order, mip 0 first, exactly as long as its format says.

FORMATS = {0: 'bc1', 1: 'bc2', 2: 'bc3', 3: 'bc4', 4: 'bc4s', 5: 'bc5', 6: 'bc5s', 7: 'bc6h', 9: 'bc7', 11: 'rgba16f',
           13: 'rgba8', 19: 'r8'}
ELEMENT = {'bc1': 8, 'bc2': 16, 'bc3': 16, 'bc4': 8, 'bc4s': 8, 'bc5': 16, 'bc5s': 16, 'bc6h': 16, 'bc7': 16,
           'rgba16f': 8, 'rgba8': 4, 'r8': 1}
BLOCK_FORMATS = {'bc1', 'bc2', 'bc3', 'bc4', 'bc4s', 'bc5', 'bc5s', 'bc6h', 'bc7'}
ONE_CHANNEL = {'bc4', 'bc4s', 'r8'}
COLOUR_FORMATS = {'bc7', 'bc1', 'bc3', 'rgba8'}  # what encode_bc7_map writes (interior LOD maps, gauges)
# encode_map's kinds: the formats a map of that kind is in (a normal map's RGBA8 isn't a bc5's: what its blue means
# isn't known here)
MAP_FAMILIES = {'bc4': {'bc4', 'bc4s'}, 'bc5': {'bc5', 'bc5s'}, 'bc1': {'bc1', 'bc3', 'bc7'}, 'bc7': {'bc1', 'bc3', 'bc7'}}
# what Pillow's DDS reader takes for each block format (BC4 signed it doesn't: _bc4_decode)
_DXGI = {'bc1': 71, 'bc2': 74, 'bc3': 77, 'bc4': 80, 'bc5': 83, 'bc5s': 84, 'bc6h': 95, 'bc7': 98}


def fh2_header(sw):
    """An FH2 (Grub 1.0) texture's header: {v (the TXCH value's offset), doff, dsize, w, h, mips, fmt (FORMATS),
    tile (2 2D thin, 1 1D thin), srgb}. Refuses cubes and arrays (6 files in the game, none a car's)."""
    v, doff, dsize = _texture(sw)
    if sw[4:6] != b'\x01\x00':
        raise ValueError('not an FH2 (Grub 1.0) texture')
    w, h, depth, _, _, array = struct.unpack_from('<6H', sw, v + 16)
    fid = (struct.unpack_from('<H', sw, v + 31)[0] >> 5) & 31
    if fid not in FORMATS:
        raise ValueError(f'format {fid} isn\'t one known')
    if depth > 1 or array > 1:
        raise ValueError('a cube or array texture')
    return {'v': v, 'doff': doff, 'dsize': dsize, 'w': w, 'h': h, 'mips': max(sw[v + 28], 1), 'fmt': FORMATS[fid],
            'tile': sw[v + 31] & 3, 'srgb': sw[v + 33] == 0x12}


def fh6_header(sw):
    """An FH6 (Grub 1.1) texture's header: {v, doff, dsize, w, h, mips, fmt}. Width and height are u32s at TXCH +24
    and +28, the mip count at +38, the format at +64."""
    v, doff, dsize = _texture(sw)
    if sw[4:6] != b'\x01\x01':
        raise ValueError('not an FH6 (Grub 1.1) texture')
    w, h = struct.unpack_from('<II', sw, v + 24)
    code = struct.unpack_from('<I', sw, v + 64)[0]
    if code not in FORMATS:
        raise ValueError(f'format {code} isn\'t one known')
    return {'v': v, 'doff': doff, 'dsize': dsize, 'w': w, 'h': h, 'mips': max(sw[v + 38], 1), 'fmt': FORMATS[code]}


def _pow2(n):
    return 1 << max(n - 1, 0).bit_length()


def _addr_2d(ew, eh, e):
    """2D thin element addresses of an ew x eh grid of e-byte elements, padded to whole macro tiles (R8: 128 x 64
    pixels, _r8_layout; else 64 x 32 elements, tiled_index): (addresses (eh, ew), elements)."""
    if e == 1:
        pw, ph = -(-ew // 128) * 128, -(-eh // 64) * 64
        a, _ = _r8_layout(pw, ph)
        return a[:eh, :ew], pw * ph
    pw, ph = -(-ew // 64) * 64, -(-eh // 32) * 32
    return tiled_index(pw, ph, e)[:eh, :ew], pw * ph


def _addr_1d(ew, eh, e, pitch_min):
    """1D thin: 8 x 8-element micro tiles in row order (bits x0 y0 x1 y1 x2 y2), the pitch at least pitch_min; an
    R8 mip under 256 bytes has its pitch widened to make 256; every mip takes at least 256 bytes."""
    pw, ph = max(-(-ew // 8) * 8, pitch_min), -(-eh // 8) * 8
    if e == 1 and pw * ph < 256 and 256 % ph == 0:
        pw = max(pw, 256 // ph)
    y, x = np.mgrid[0:ph, 0:pw]
    micro = (x & 1) | (y & 1) << 1 | (x >> 1 & 1) << 2 | (y >> 1 & 1) << 3 | (x >> 2 & 1) << 4 | (y >> 2 & 1) << 5
    a = ((y // 8) * (pw // 8) + x // 8) * 64 + micro
    return a[:eh, :ew], max(pw * ph, -(-256 // e))


_PLANS = {}


def fh2_plan(w, h, mips, fmt, tile):
    """Where each mip of an FH2 texture is: [(width, height, element columns, element rows, addresses (rows,
    columns) of its elements in its part of the data, its part's size in elements)], mip 0 first. The rules (found
    by fitting every texture in the game):
    - a non-power-of-two texture with mips is kept at the next powers of two, every level, its picture top left;
    - 2D-spelled (tile 2): mip 0 is 2D thin, padded to whole macro tiles even when smaller than one; a later mip is
      2D while it holds a whole macro tile (R8 128 x 64 pixels, else 64 x 32 elements), else 1D thin;
    - 1D thin (and 1D-spelled, tile 1): _addr_1d, its pitch at least the padded mip 0's >> level."""
    key = (w, h, mips, fmt, tile)
    if key in _PLANS:
        return _PLANS[key]
    e, blocky = ELEMENT[fmt], fmt in BLOCK_FORMATS
    sw_, sh_ = (_pow2(w), _pow2(h)) if mips > 1 and (w & (w - 1) or h & (h - 1)) else (w, h)
    mw_, mh_ = (128, 64) if e == 1 else (64, 32)
    out, p0 = [], None
    for m in range(mips):
        rw, rh = max(w >> m, 1), max(h >> m, 1)
        lw, lh = max(sw_ >> m, 1), max(sh_ >> m, 1)
        ew, eh = ((lw + 3) // 4, (lh + 3) // 4) if blocky else (lw, lh)
        rew, reh = ((rw + 3) // 4, (rh + 3) // 4) if blocky else (rw, rh)
        if tile == 2 and (m == 0 or (ew >= mw_ and eh >= mh_)):
            a, n = _addr_2d(ew, eh, e)
            if m == 0:
                p0 = -(-ew // mw_) * mw_
        else:
            if p0 is None:
                p0 = -(-ew // 8) * 8
            a, n = _addr_1d(ew, eh, e, max(p0 >> m, 8))
        a = np.ascontiguousarray(a[:reh, :rew])
        a.setflags(write=False)
        out.append((rw, rh, rew, reh, a, n))
    _PLANS[key] = out
    return out


def fh2_size(w, h, mips, fmt, tile):
    """The data size fh2_plan() gives, in bytes."""
    return sum(n for *_, n in fh2_plan(w, h, mips, fmt, tile)) * ELEMENT[fmt]


def _fh2_checked(sw):
    hd = fh2_header(sw)
    if hd['tile'] not in (1, 2):
        raise ValueError(f'tiling {hd["tile"]} isn\'t one known')
    size = fh2_size(hd['w'], hd['h'], hd['mips'], hd['fmt'], hd['tile'])
    if size != hd['dsize']:
        raise ValueError(f'{hd["w"]}x{hd["h"]} {hd["fmt"]}, {hd["mips"]} mips: {hd["dsize"]} bytes, the layout makes {size}')
    return hd


def fh2_elements(sw, upto=None):
    """[(width, height, elements (rows, columns, element bytes))] of an FH2 texture's mips, mip 0 first (all, or
    those up to mip `upto`): blocks for the block formats, else pixels."""
    hd = _fh2_checked(sw)
    e, p, out = ELEMENT[hd['fmt']], hd['doff'], []
    for m, (rw, rh, ew, eh, a, n) in enumerate(fh2_plan(hd['w'], hd['h'], hd['mips'], hd['fmt'], hd['tile'])):
        if upto is not None and m > upto:
            break
        seg = np.frombuffer(sw, np.uint8, count=n * e, offset=p).reshape(-1, e)
        out.append((rw, rh, seg[a.ravel()].reshape(eh, ew, e)))
        p += n * e
    return out


def fh2_pack(template, levels):
    """`template` with its data made `levels` (every mip's elements, mip 0 first, as fh2_elements() gives them),
    tiled as its header says; the rest of the file kept."""
    hd = _fh2_checked(template)
    plan = fh2_plan(hd['w'], hd['h'], hd['mips'], hd['fmt'], hd['tile'])
    e = ELEMENT[hd['fmt']]
    if len(levels) != len(plan):
        raise ValueError(f'{len(levels)} mips where the template has {len(plan)}')
    data = bytearray()
    for (rw, rh, ew, eh, a, n), el in zip(plan, levels):
        el = np.asarray(el, np.uint8).reshape(-1, e)
        if len(el) != ew * eh:
            raise ValueError(f'a {rw}x{rh} mip of {ew * eh} elements given {len(el)}')
        buf = np.zeros((n, e), np.uint8)
        buf[a.ravel()] = el
        data += buf.tobytes()
    if len(data) != hd['dsize']:
        raise ValueError(f'{len(data)} bytes of mips where the template has {hd["dsize"]}')
    return template[:hd['doff']] + bytes(data) + template[hd['doff'] + hd['dsize']:]


def fh6_elements(sw, upto=None):
    """[(width, height, elements (rows, columns, element bytes))] of an FH6 texture's mips (row order, mip 0
    first)."""
    hd = fh6_header(sw)
    fmt, e = hd['fmt'], ELEMENT[hd['fmt']]
    p, out = hd['doff'], []
    for m in range(hd['mips']):
        if upto is not None and m > upto:
            break
        mw, mh = max(hd['w'] >> m, 1), max(hd['h'] >> m, 1)
        ew, eh = ((mw + 3) // 4, (mh + 3) // 4) if fmt in BLOCK_FORMATS else (mw, mh)
        if p + ew * eh * e > hd['doff'] + hd['dsize']:
            raise ValueError(f'{hd["w"]}x{hd["h"]} {fmt}: its data is shorter than its mips')
        out.append((mw, mh, np.frombuffer(sw, np.uint8, count=ew * eh * e, offset=p).reshape(eh, ew, e)))
        p += ew * eh * e
    return out


def _bc4_decode(blocks, signed):
    """BC4 blocks (n, 8) -> their texels (n, 16), 0..255 (signed ones' -1..1 made 0..255)."""
    b = np.asarray(blocks, np.uint8).reshape(-1, 8)
    if signed:
        a0 = np.clip(b[:, 0].view(np.int8).astype(np.float64), -127, 127) / 127
        a1 = np.clip(b[:, 1].view(np.int8).astype(np.float64), -127, 127) / 127
        lo, hi = -1.0, 1.0
    else:
        a0, a1 = b[:, 0].astype(np.float64) / 255, b[:, 1].astype(np.float64) / 255
        lo, hi = 0.0, 1.0
    eight = a0 > a1
    pal = np.zeros((len(b), 8))
    pal[:, 0], pal[:, 1] = a0, a1
    for i in range(1, 7):
        pal[:, i + 1] = np.where(eight, ((7 - i) * a0 + i * a1) / 7, 0)
    for i in range(1, 5):
        pal[:, i + 1] = np.where(eight, pal[:, i + 1], ((5 - i) * a0 + i * a1) / 5)
    pal[:, 6] = np.where(eight, pal[:, 6], lo)
    pal[:, 7] = np.where(eight, pal[:, 7], hi)
    bits = np.zeros(len(b), np.uint64)
    for k in range(6):
        bits |= b[:, 2 + k].astype(np.uint64) << np.uint64(8 * k)
    idx = np.stack([(bits >> np.uint64(3 * t)) & np.uint64(7) for t in range(16)], 1).astype(np.int64)
    v = np.take_along_axis(pal, idx, 1)
    if signed:
        v = (v + 1) / 2
    return np.clip(np.round(v * 255), 0, 255).astype(np.uint8)


def _blocks_to_image(texels, bw, bh, c):
    """Texels (n, 16[, c]) of bw x bh blocks in row order -> an array (bh*4, bw*4[, c])."""
    t = texels.reshape(bh, bw, 4, 4, c).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, c)
    return t[..., 0] if c == 1 else t


def decode_elements(el, fmt, w, h):
    """One mip's elements (rows, columns, bytes; fh2_elements() or fh6_elements()) as an image: greyscale ('L') for
    the one-channel formats (BC4 signed made 0..255), else RGBA (BC5: red and green, blue 0; BC6H and RGBA16F
    clipped to 0..1)."""
    rows, cols, e = el.shape
    if fmt == 'bc4':  # Pillow's, as swatchbin always read them
        im = Image.open(io.BytesIO(_dds(cols * 4, rows * 4, 80, el.tobytes())))
        return im.convert('L').crop((0, 0, w, h))
    if fmt == 'bc4s':
        a = _blocks_to_image(_bc4_decode(el.reshape(-1, 8), True), cols, rows, 1)
        return Image.fromarray(np.ascontiguousarray(a)).crop((0, 0, w, h))
    if fmt == 'bc5s':
        b = el.reshape(-1, 16)
        r, g = _bc4_decode(b[:, :8], True), _bc4_decode(b[:, 8:], True)
        a = _blocks_to_image(np.stack([r, g, np.zeros_like(r), np.full_like(r, 255)], -1), cols, rows, 4)
        return Image.fromarray(np.ascontiguousarray(a)).crop((0, 0, w, h))
    if fmt in BLOCK_FORMATS:
        im = Image.open(io.BytesIO(_dds(cols * 4, rows * 4, _DXGI[fmt], el.tobytes())))
        return im.convert('RGBA').crop((0, 0, w, h))
    if fmt == 'r8':
        return Image.fromarray(np.ascontiguousarray(el[..., 0])).crop((0, 0, w, h))
    if fmt == 'rgba8':
        return Image.fromarray(np.ascontiguousarray(el)).crop((0, 0, w, h))
    if fmt == 'rgba16f':
        f = np.nan_to_num(el.copy().view(np.float16).reshape(rows, cols, 4).astype(np.float32), nan=0.0, posinf=1.0,
                          neginf=0.0)  # FH6's proxy LODs have some
        return Image.fromarray(np.clip(np.round(f * 255), 0, 255).astype(np.uint8)).crop((0, 0, w, h))
    raise ValueError(f'{fmt}: no decoder')


def _bc4s_blocks(v):
    """Signed BC4 blocks (n, 8) of 4 x 4 blocks of values (n, 16) 0..255, made -1..1 (-127..127): its largest
    and smallest as the ends (the eight-value kind), each texel the nearest of the eight."""
    s = np.clip(np.round(v.astype(np.float64) / 255 * 254 - 127), -127, 127).astype(np.int32)
    a0, a1 = s.max(1), s.min(1)
    w0 = np.array([7, 0, 6, 5, 4, 3, 2, 1]), np.array([0, 7, 1, 2, 3, 4, 5, 6])
    pal = np.round((a0[:, None] * w0[0] + a1[:, None] * w0[1]) / 7).astype(np.int32)
    pal[a0 == a1] = a0[a0 == a1, None]
    i = np.abs(s[:, :, None] - pal[:, None, :]).argmin(2).astype(np.uint64)
    bits = (i << (3 * np.arange(16, dtype=np.uint64))).sum(1)
    out = np.zeros((len(v), 8), np.uint8)
    out[:, 0], out[:, 1] = a0 & 255, a1 & 255
    for b in range(6):
        out[:, 2 + b] = (bits >> np.uint64(8 * b)) & np.uint64(255)
    return out


def encode_elements(px, fmt):
    """An image (an array: (h, w) or (h, w, channels), uint8) as `fmt`'s elements (rows, columns, bytes). One-
    channel formats take its first channel, BC5 its first two, the rest RGBA. Writes BC1, BC3, BC4 (signed too), BC5
    (signed too), BC7, RGBA8 and R8."""
    px = np.asarray(px, np.uint8)
    if px.ndim == 2:
        px = px[..., None]
    c = px.shape[2]
    one, full = px[..., :1], np.full(px.shape[:2] + (1,), 255, np.uint8)
    if fmt in ONE_CHANNEL:
        px = one
    elif fmt in ('bc5', 'bc5s'):
        px = px[..., :2] if c >= 2 else np.concatenate([one, one], 2)
    elif c == 1:
        px = np.concatenate([one, one, one, full], 2)
    elif c == 2:
        px = np.concatenate([px, np.zeros_like(one), full], 2)
    elif c == 3:
        px = np.concatenate([px, full], 2)
    h, w = px.shape[:2]
    if fmt == 'r8':
        return px.reshape(h, w, 1)
    if fmt == 'rgba8':
        return px[..., :4].reshape(h, w, 4)
    if fmt not in BLOCK_FORMATS:
        raise ValueError(f'{fmt}: no encoder')
    bw, bh = (w + 3) // 4, (h + 3) // 4
    px = np.pad(px, ((0, bh * 4 - h), (0, bw * 4 - w), (0, 0)), mode='edge')
    tex = px.reshape(bh, 4, bw, 4, px.shape[2]).transpose(0, 2, 1, 3, 4).reshape(-1, 16, px.shape[2])
    if fmt == 'bc4':
        blocks = _bc4_blocks(tex[..., 0])
    elif fmt == 'bc4s':
        blocks = _bc4s_blocks(tex[..., 0])
    elif fmt == 'bc5':
        blocks = np.concatenate([_bc4_blocks(tex[..., 0]), _bc4_blocks(tex[..., 1])], 1)
    elif fmt == 'bc5s':
        blocks = np.concatenate([_bc4s_blocks(tex[..., 0]), _bc4s_blocks(tex[..., 1])], 1)
    elif fmt == 'bc1':
        blocks = _bc1_blocks(tex)
    elif fmt == 'bc3':
        opaque = tex.copy()
        opaque[..., 3] = 255  # BC3's colour block is always the four-colour kind
        blocks = np.concatenate([_bc4_blocks(tex[..., 3]), _bc1_blocks(opaque)], 1)
    elif fmt == 'bc7':
        blocks = np.frombuffer(encode_bc7(px), np.uint8).reshape(-1, 16)
    else:
        raise ValueError(f'{fmt}: no encoder')
    return blocks.reshape(bh, bw, ELEMENT[fmt])


def decode_fh2(sw, mip=0):
    """One mip of any FH2 texture (but cubes and arrays) as an image, by its header (decode_elements())."""
    rw, rh, el = fh2_elements(sw, mip)[mip]
    return decode_elements(el, fh2_header(sw)['fmt'], rw, rh)


def decode_fh6_image(sw, mip=0):
    """One mip of any FH6 texture as an image, by its header (decode_elements())."""
    rw, rh, el = fh6_elements(sw, mip)[mip]
    return decode_elements(el, fh6_header(sw)['fmt'], rw, rh)


def encode_fh2(levels, template, guid=None):
    """`template` (an FH2 texture) with every mip from `levels` (each mip's image as an array, mip 0 first, at that
    mip's size) in the template's own format and tiling; its texture GUID (the TXCH's first 16 bytes) made `guid`
    if given."""
    hd = _fh2_checked(template)
    fmt = hd['fmt']
    plan = fh2_plan(hd['w'], hd['h'], hd['mips'], fmt, hd['tile'])
    els = []
    for (rw, rh, ew, eh, a, n), px in zip(plan, levels):
        px = np.asarray(px)
        if px.shape[:2] != (rh, rw):
            raise ValueError(f'a {px.shape[1]}x{px.shape[0]} picture for a {rw}x{rh} mip')
        els.append(encode_elements(px, fmt)[:eh, :ew])
    if guid is not None:
        template = template[:hd['v']] + bytes(guid) + template[hd['v'] + 16:]
    return fh2_pack(template, els)


def _levels(image, w, h, mips, mode, make_mip=None):
    """The picture of each mip: `image` made `mode` and the template's size (Lanczos), each later mip box-filtered
    from it (then made by make_mip(level, image) if given), as arrays."""
    top = image.convert(mode).resize((w, h), Image.LANCZOS)
    out = []
    for m in range(mips):
        mw, mh = max(w >> m, 1), max(h >> m, 1)
        level = top.resize((mw, mh), Image.BOX) if m else top
        if make_mip:
            level = make_mip(m, level).convert(mode)
        out.append(np.asarray(level))
    return out


def _ao_header(sw):
    """(width, height, mips, data offset, data size) of an FH2 AO map: 8-bit, one channel (R8), in any of its
    spellings and sizes (fh2_plan())."""
    hd = _fh2_checked(sw)
    if hd['fmt'] != 'r8':
        raise ValueError('not an AO map laid out as FH2\'s are')
    return hd['w'], hd['h'], hd['mips'], hd['doff'], hd['dsize']


def decode_ao(sw):
    """An FH2 AO map's first mip as a greyscale image."""
    _ao_header(sw)
    return decode_fh2(sw)


def encode_ao(image, template):
    """An FH2 AO map of `image` (fitted to the template's size; its mips made from it), with `template`'s header."""
    w, h, mips, _, _ = _ao_header(template)
    return encode_fh2(_levels(image, w, h, mips, 'L'), template)


def sample(image, uv):
    """The values of a greyscale image at points (n, 2) in 0..1 (nearest pixel)."""
    a = np.asarray(image)
    h, w = a.shape
    return a[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]


def level_ao(image, ours, theirs, floor=16, max_slope=None):
    """An AO map's image with its values moved so that `ours` (its values where a model's points read it) are spread
    as `theirs` are (the same parts' on the base car's own map): quantile to quantile, 0 and 255 kept. Values under
    `floor` (the maps' black background, and what's black on purpose, such as liners) don't count.

    With `max_slope`, no step of the mapping is steeper than that (a level in, at most that many out): where FH6's
    map is nearly flat white over the panels (252-255) and the base car's spreads its panels widely, quantile to
    quantile is up to 48 times steep there, and turns the texture's compression noise into speckles on the paint."""
    ours, theirs = np.asarray(ours, float), np.asarray(theirs, float)
    ours, theirs = ours[ours >= floor], theirs[theirs >= floor]
    if len(ours) < 50 or len(theirs) < 50:
        return image
    q = np.linspace(1, 99, 99)
    x = np.concatenate([[0.0], np.percentile(ours, q), [255.0]])
    y = np.concatenate([[0.0], np.percentile(theirs, q), [255.0]])
    x = np.maximum.accumulate(x + np.arange(len(x)) * 1e-6)
    curve = np.interp(np.arange(256), x, y)
    if max_slope:
        curve = np.concatenate([[curve[0]], curve[0] + np.cumsum(np.minimum(np.diff(curve), max_slope))])
    lut = np.clip(np.round(curve), 0, 255).astype(np.uint8)
    return Image.fromarray(lut[np.asarray(image.convert('L'))])


def decode_fh6_ao(sw):
    """An FH6 AO map as a greyscale image, by its header's format: BC4, the occlusion alone (signed on a few: -1..1
    made 0..255; R8 likewise); or BC7 (550 of 666 cars have some), packed: red and green a bent normal, blue the
    occlusion (white on open panels, dark in recesses, as the BC4 maps), alpha a softer term. So a BC7 one gives
    its blue; its alpha where the blue is one flat grey and the alpha isn't (2 of 1,807 maps of 46 cars: the
    Unimog's rear_a, blue 128..131 all over, drew its cab flat at 129 beside doors shaded 0..255, 2026-12-13)."""
    hd = fh6_header(sw)
    if hd['fmt'] in ONE_CHANNEL:
        return decode_fh6_image(sw)
    if hd['fmt'] == 'bc7':
        img = decode_fh6_image(sw)
        b, a = img.getchannel('B'), img.getchannel('A')
        spread = lambda c: c.getextrema()[1] - c.getextrema()[0]  # noqa: E731
        return a if spread(b) <= 6 and spread(a) > 32 else b
    raise ValueError(f'an FH6 AO map in {hd["fmt"]}: not one known')


# --- BC7 maps with mips (a car's interior LOD) ---

BC7_FORMAT = b'\x2e\x01\x12\xb0'  # TXCH bytes 31..34 of the 2015 Mustang GT's interior LOD DIFF and LITE: BC7, tiled as _bc7_layout


def _bc7_layout(bw, bh, size=16):
    """Where a BC7 mip's blocks (bh x bw) go in its data (block indices), and its size in blocks. A mip holding a
    whole 64 x 32-block macro tile is tiled as a thumbnail (tiled_index), a smaller one 1D thin: 8 x 8-block micro
    tiles in row order, in each the bits x0 y0 x1 y1 x2 y2. Found by decoding the 2015 Mustang GT's interior LOD
    maps (512 x 512, 10 mips: the sizes add up only so). Maps of 8-byte blocks (BC1, BC4: size 8) are the same with
    8-byte elements (the 2015 car's symbol sheets come out whole only so)."""
    if bw >= 64 and bh >= 32:
        pw, ph = -(-bw // 64) * 64, -(-bh // 32) * 32
        return tiled_index(pw, ph, size)[:bh, :bw], pw * ph
    pw, ph = -(-bw // 8) * 8, -(-bh // 8) * 8
    y, x = np.mgrid[0:ph, 0:pw]
    micro = (x & 1) | (y & 1) << 1 | (x >> 1 & 1) << 2 | (y >> 1 & 1) << 3 | (x >> 2 & 1) << 4 | (y >> 2 & 1) << 5
    return (((y // 8) * (pw // 8) + x // 8) * 64 + micro)[:bh, :bw], pw * ph


def _map_header(sw, fmt):
    """(width, height, mips, data offset, data size) of an FH2 map with mips: BC7_FORMAT means any colour map
    (BC7 in any spelling, BC1, BC3, RGBA8), another spelling that one exactly."""
    hd = _fh2_checked(sw)
    if fmt == BC7_FORMAT:
        if hd['fmt'] not in COLOUR_FORMATS:
            raise ValueError(f'not a colour map ({hd["fmt"]})')
    elif sw[hd['v'] + 31:hd['v'] + 35] != fmt:
        raise ValueError(f'not a map laid out as expected (format bytes {sw[hd["v"] + 31:hd["v"] + 35].hex(" ")})')
    return hd['w'], hd['h'], hd['mips'], hd['doff'], hd['dsize']


def decode_bc7_map(sw, mip=0):
    """One mip of an FH2 colour map with mips (BC7, BC1, BC3 or RGBA8) as an RGBA image."""
    _map_header(sw, BC7_FORMAT)
    return decode_fh2(sw, mip).convert('RGBA')


def encode_bc7_map(image, template, make_mip=None, guid=None):
    """An FH2 colour map with mips of `image`, in the template's own format (BC7 in any spelling, as the 2015
    Mustang GT's interior LOD DIFF and LITE; BC1, BC3 or RGBA8 on some bases): resized to the template's size, its
    mips made from it, or by make_mip from the image box-filtered to that level's size; with `template`'s header,
    its texture GUID (the TXCH's first 16 bytes) made `guid` if given: a file in the place of another of a different
    size or format keeps that one's GUID (its path names it). `make_mip`: (level, image) -> that level's image."""
    w, h, mips, _, _ = _map_header(template, BC7_FORMAT)
    return encode_fh2(_levels(image, w, h, mips, 'RGBA', make_mip), template, guid)


# block formats of FH2 maps with mips: (bytes a block, DXGI format)
MAP_FORMATS = {'bc1': (8, 71), 'bc4': (8, 80), 'bc5': (16, 83), 'bc7': (16, 98)}


def decode_map(sw, kind, mip=0):
    """One mip of an FH2 map with mips as an image, in the format its header says (`kind` no longer needed):
    greyscale for BC4 (signed too) and R8, else RGBA (BC5: its two channels as red and green)."""
    return decode_fh2(sw, mip)


def _bc4_blocks(v):
    """BC4 blocks (n, 8) of 4 x 4 blocks of values (n, 16): its largest and smallest value as the ends (the
    eight-value kind), each texel the nearest of the eight."""
    v = v.astype(np.int32)
    a0, a1 = v.max(1), v.min(1)
    k = np.arange(8)
    w0 = np.array([7, 0, 6, 5, 4, 3, 2, 1]), np.array([0, 7, 1, 2, 3, 4, 5, 6])
    pal = (a0[:, None] * w0[0] + a1[:, None] * w0[1] + 3) // 7
    pal[a0 == a1] = a0[a0 == a1, None]
    i = np.abs(v[:, :, None] - pal[:, None, :]).argmin(2).astype(np.uint64)
    bits = (i << (3 * np.arange(16, dtype=np.uint64))).sum(1)
    out = np.zeros((len(v), 8), np.uint8)
    out[:, 0], out[:, 1] = a0, a1
    for b in range(6):
        out[:, 2 + b] = (bits >> np.uint64(8 * b)) & np.uint64(255)
    return out


def _bc1_blocks(rgba):
    """BC1 blocks (n, 8) of 4 x 4 blocks of RGBA texels (n, 16, 4): ends the lightest and darkest opaque texels;
    a block with clear texels (alpha < 128) is of the three-colour kind, those texels index 3 (clear)."""
    rgb, clear = rgba[..., :3].astype(np.int32), rgba[..., 3] < 128
    lum = rgb @ np.array([2, 4, 1]) + np.where(clear, -10 ** 6, 0)
    hi = np.take_along_axis(rgb, lum.argmax(1)[:, None, None], 1)[:, 0]
    lum = rgb @ np.array([2, 4, 1]) + np.where(clear, 10 ** 6, 0)
    lo = np.take_along_axis(rgb, lum.argmin(1)[:, None, None], 1)[:, 0]

    def q(c):
        return (c[:, 0] * 31 + 127) // 255 << 11 | (c[:, 1] * 63 + 127) // 255 << 5 | (c[:, 2] * 31 + 127) // 255

    def back(c):
        r, g, b = c >> 11 & 31, c >> 5 & 63, c & 31
        return np.stack([r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2], 1)
    qh, ql = q(hi), q(lo)
    any_clear = clear.any(1)
    c0 = np.where(any_clear, np.minimum(qh, ql), np.maximum(qh, ql))
    c1 = np.where(any_clear, np.maximum(qh, ql), np.minimum(qh, ql))
    p0, p1 = back(c0), back(c1)
    four = c0 > c1
    p2 = np.where(four[:, None], (2 * p0 + p1) // 3, (p0 + p1) // 2)
    p3 = np.where(four[:, None], (p0 + 2 * p1) // 3, 0)
    pal = np.stack([p0, p1, p2, p3], 1)
    d = ((rgb[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(3)
    d[:, :, 3] = np.where(four[:, None], d[:, :, 3], 10 ** 9)
    i = d.argmin(2)
    i = np.where(clear, 3, i).astype(np.uint64)
    bits = (i << (2 * np.arange(16, dtype=np.uint64))).sum(1)
    out = np.zeros((len(rgba), 8), np.uint8)
    out[:, 0], out[:, 1], out[:, 2], out[:, 3] = c0 & 255, c0 >> 8, c1 & 255, c1 >> 8
    for b in range(4):
        out[:, 4 + b] = (bits >> np.uint64(8 * b)) & np.uint64(255)
    return out


def encode_map(image, template, kind, make_mip=None):
    """An FH2 map with mips of `image` (made the template's size; each mip box-filtered from it, then made by
    make_mip if given: (level, RGBA image) -> that level's image) under `template`'s headers (its GUID kept), in the
    template's own format, which has to be of `kind`'s family (MAP_FAMILIES: bc4 one channel from red, BC4 or
    signed BC4; bc5 red and green, BC5 or signed BC5; bc1 or bc7 a colour map, BC1, BC3 or BC7). A signed map's
    0..255 is -1..1: 128 is 0, a flat normal's."""
    hd = _fh2_checked(template)
    if hd['fmt'] not in MAP_FAMILIES.get(kind, ()):
        raise ValueError(f'{kind}: the template is {hd["fmt"]}')
    return encode_fh2(_levels(image, hd['w'], hd['h'], hd['mips'], 'RGBA', make_mip), template)


def bc4_values(sw):
    """The texel values of an FH2 map of 8-byte blocks (BC4, as an interior LOD's GLOS), every mip, in no order."""
    _, doff, dsize = _texture(sw)
    n = dsize // 8
    side = 4 * int(np.ceil(np.sqrt(n)))
    blocks = sw[doff:doff + n * 8] + bytes(8) * ((side // 4) ** 2 - n)
    return np.asarray(Image.open(io.BytesIO(_dds(side, side, 80, blocks))).convert('L')).ravel()[:n * 16]


def flat_bc4_map(template, value):
    """`template` (an FH2 map with mips) with every texel of every mip `value` (0..255; for a colour map, grey):
    BC4 as its two ends `value` (signed BC4's -1..1 too), other formats encoded so."""
    hd = _fh2_checked(template)
    if hd['fmt'] == 'bc4':
        end = bytes([value, value])
    elif hd['fmt'] == 'bc4s':
        end = bytes([int(np.clip(round(value / 255 * 254 - 127), -127, 127)) & 255] * 2)
    else:
        levels = [np.full((rh, rw, 4), (value, value, value, 255), np.uint8)
                  for rw, rh, *_ in fh2_plan(hd['w'], hd['h'], hd['mips'], hd['fmt'], hd['tile'])]
        return encode_fh2(levels, template)
    doff, dsize = hd['doff'], hd['dsize']
    return template[:doff] + (end + bytes(6)) * (dsize // 8) + template[doff + dsize:]


def texture_guid(sw):
    """A swatchbin's texture GUID: its TXCH's first 16 bytes."""
    v = _texture(sw)[0]
    return sw[v:v + 16]


def decode_fh6_texture(sw, bc5=False):
    """An FH6 texture's first mip as an image, in the format its header says (TXCH +64; `bc5` no longer needed):
    greyscale for BC4 (signed too) and R8, else RGBA (BC5: red and green)."""
    return decode_fh6_image(sw)


def decode_fh6_bc7(sw):
    """An FH6 colour texture's first mip (BC7, or whatever its header says: an interior LOD map is BC1, BC3 or
    RGBA8 on a few cars) as an RGBA image."""
    return decode_fh6_image(sw).convert('RGBA')


def fh6_thumbnail(content, car_id):
    """FH6 car `car_id`'s thumbnail from an FH6 install (its Content folder), the high-resolution one when
    there is one."""
    import glob
    import zipfile
    stripped = os.path.join(content, 'media', 'Stripped')
    want = f'thumbnail_{car_id}_big.swatchbin'
    for pattern in ('RC*HiRes.zip', 'RC*.zip'):
        for zp in sorted(glob.glob(os.path.join(stripped, pattern))):
            with zipfile.ZipFile(zp) as z:
                for n in z.namelist():
                    if n.lower() == want:
                        return decode_fh6(z.read(n))
    raise FileNotFoundError(f'no {want} in {stripped}')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'decode':
        sw = open(sys.argv[2], 'rb').read()
        try:
            decode_ao(sw).save(sys.argv[3])
        except ValueError:
            decode(sw).save(sys.argv[3])
    elif cmd == 'ao' and len(sys.argv) == 7:
        import zipfile
        fh6_ao, mount, base, path, out = sys.argv[2:]
        with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', base + '.zip')) as z:
            name = next((n for n in z.namelist() if n.replace('\\', '/').lower() == path.replace('\\', '/').lower()), None)
            if not name:
                sys.exit(f'{base}.zip has no {path}')
            template = z.read(name)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        data = encode_ao(decode_fh6_ao(open(fh6_ao, 'rb').read()), template)  # before the file is opened: a failure
        open(out, 'wb').write(data)                                            # leaves no empty file to be packed
        print(f'{out}: {fh6_ao} as {base}\'s {path}')
    elif cmd == 'fh6':
        os.makedirs(os.path.dirname(os.path.abspath(sys.argv[4])), exist_ok=True)
        fh6_thumbnail(sys.argv[2], int(sys.argv[3])).save(sys.argv[4])
    elif cmd == 'encode':
        out = encode(Image.open(sys.argv[2]), open(sys.argv[3], 'rb').read())
        open(sys.argv[4], 'wb').write(out)
    else:
        sys.exit(__doc__)
