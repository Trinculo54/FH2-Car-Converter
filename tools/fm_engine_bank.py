"""Rebuilds a Forza Motorsport (2023) engine sound as an FH2 engine sound bank.

FH2 plays a car's engine from media\\audio\\fmodanthem\\durango\\PG_<sound>.bank (FMOD Studio 1.x, FMT 0x2E), and
finds its three events by path: event:/Master/PG_Cars/PG_<sound>/PG_<sound>_{Engine,Exhaust,Intake}. Forza
Motorsport's engines are FMOD Studio 2.x banks of the same kind of sound (fixed-RPM loops crossfaded by RPM, and
one-shots), media\\pcfamily\\audio\\fmod\\<engine>.bank and .assets.bank, the samples encrypted with FMOD's bank
encryption. This tool ships no key: it reads one from a key file of your own (converter.ini: fmkey, or --key).

The new bank is an FH2 bank (the template: the FH2 sound the importer found most like the car) with:
- this game's samples in place of the template's: each fixed-RPM loop slot gets the recording of the same microphone
  (engine, exhaust, intake) nearest its RPM, played at the slot's RPM; each one-shot slot (backfire, blow-off,
  shifter...) one of this game's of the same kind; a slot with nothing alike keeps its own sample;
- GUIDs of its own for everything the template's events own, so both banks can be loaded at once;
- a string table of its own with its three event paths under the new name, so FH2 finds them without the master
  strings bank having them.

Samples are written as 16-bit PCM (FSB5 mode 2), which every FMOD runtime plays. Decoding this game's Vorbis
needs vgmstream (vgmstream-cli.exe): your own copy, as for FH6's one-shots.

    fm_engine_bank.py car <FM car media name> [--fm=<FM Content>]       (the engine banks it plays)
    fm_engine_bank.py info <FM engine bank or name> [--fm=<FM Content>]
    fm_engine_bank.py build <FM engine> <FH2 template sound> <new sound name> <out folder>
                      [--fm=<FM Content>] [--fh2=<FH2 Mount>] [--work=<folder>] [--vgmstream=<exe>] [--key=<key file>] [--grit=<0 to 1>]

The new sound name is the Data_Engine.MediaName to give the car (letters, digits and _; PG_ is added). The bank
is written to <out folder>\\PG_<name>.bank, with <name>.bankmap.txt beside it saying what went where.
"""
import os
import re
import struct
import subprocess
import sys
import uuid

import numpy as np

FSB_RATES = {1: 8000, 2: 11000, 3: 11025, 4: 16000, 5: 22050, 6: 24000, 7: 32000, 8: 44100, 9: 48000, 10: 96000}
RATE = 48000                # every sample in both games is 48 kHz
FSB_ALIGN = 32              # FSB5 data offsets, and the FSB inside the bank file (FH2's banks: all 32-aligned)
NS = uuid.UUID('6f1c2a7e-9d0b-4e47-8a63-3c1f0e5b2d94')  # new GUIDs: uuid5(NS, new name + old GUID), stable per build
TOLERANCE = 1.12            # a loop within 12% of a slot's RPM is a good match (map_samples())
STRETCH = 1.35              # the car's own recording is played up to this far off before another's is borrowed
BITREV = bytes(int(f'{x:08b}'[::-1], 2) for x in range(256))

# chunk types whose data starts with the GUID of an object a car bank's events own (remapped in a new bank); group
# buses (GBSB) and their effects are the mixer's, shared with the car's other banks, and keep theirs
OWNED = {'BNKI', 'IBSB', 'MBSB', 'EVNT', 'TLNB', 'TRNB', 'PMLB', 'PRMB', 'CTRL', 'CURV', 'MUIB', 'EVIB', 'WAIB',
         'MODU', 'WAV ', 'BEFB', 'PEFB', 'SEFB'}


# ------------------------------------------------------------------------------------------------ RIFF chunk tree
class Chunk:
    """A RIFF chunk: id and data, or (RIFF/LIST) id, kind and children."""

    def __init__(self, cid, data=b'', kind=None, kids=None):
        self.id, self.data, self.kind, self.kids = cid, data, kind, kids

    def find(self, cid):
        return [c for c in self.walk() if c.id == cid]

    def walk(self):
        yield self
        for k in self.kids or []:
            yield from k.walk()

    def lists(self, kind):
        return [c for c in self.walk() if c.kind == kind]


def parse_riff(d, off=0, end=None):
    out = []
    end = len(d) if end is None else end
    while off + 8 <= end:
        cid = d[off:off + 4].decode('latin1')
        size = struct.unpack_from('<I', d, off + 4)[0]
        if cid in ('RIFF', 'LIST'):
            out.append(Chunk(cid, kind=d[off + 8:off + 12].decode('latin1'),
                             kids=parse_riff(d, off + 12, off + 8 + size)))
        else:
            out.append(Chunk(cid, d[off + 8:off + 8 + size]))
        off += 8 + size + (size & 1)
    return out


def write_riff(chunks, base=0, where=None):
    """Bytes of the chunks; where[id(chunk)] = the file offset of its data, for chunks whose position matters."""
    out = bytearray()
    for c in chunks:
        if c.kids is not None:
            body = c.kind.encode('latin1') + write_riff(c.kids, base + len(out) + 12, where)
        else:
            body = c.data
            if where is not None:
                where[id(c)] = base + len(out) + 8
        out += c.id.encode('latin1') + struct.pack('<I', len(body)) + body
        if len(body) & 1:
            out += b'\0'
    return bytes(out)


# ------------------------------------------------------------------------------------------------------ FSB5
class Sample:
    def __init__(self, name, rate, channels, frames, data=None, extra=None):
        self.name, self.rate, self.channels, self.frames = name, rate, channels, frames
        self.data = data            # encoded bytes (as stored)
        self.extra = extra or []    # [(chunk type, bytes)]
        self.pcm = None             # int16 array (frames, channels) when replaced

    def loop(self):
        return next((struct.unpack('<II', b) for t, b in self.extra if t == 3), None)


def read_fsb(f):
    """(header bytes 0x1C..0x3C, mode, [Sample]) of an FSB5."""
    if f[:4] != b'FSB5':
        raise ValueError('not an FSB5')
    ver, n, shs, nms, dsz, mode = struct.unpack_from('<6I', f, 4)
    q, names, data = 0x3c, 0x3c + shs, 0x3c + shs + nms
    heads = []
    for k in range(n):
        v = struct.unpack_from('<Q', f, q)[0]
        q += 8
        more, rate, ch = v & 1, FSB_RATES.get((v >> 1) & 0xf, 0), ((v >> 5) & 3)
        ch = {0: 1, 1: 2, 2: 6, 3: 8}[ch]
        off, frames = ((v >> 7) & 0x7ffffff) * 32, (v >> 34) & 0x3fffffff
        extra = []
        while more:
            x = struct.unpack_from('<I', f, q)[0]
            q += 4
            more, size, kind = x & 1, (x >> 1) & 0xffffff, (x >> 25) & 0x7f
            if kind == 1:
                ch = f[q]
            elif kind == 2:
                rate = struct.unpack_from('<I', f, q)[0]
            extra.append((kind, f[q:q + size]))
            q += size
        name = ''
        if nms:
            no = struct.unpack_from('<I', f, names + 4 * k)[0]
            name = f[names + no:f.index(b'\0', names + no)].decode('latin1')
        heads.append((off, Sample(name, rate, ch, frames, extra=extra)))
    for k, (off, s) in enumerate(heads):
        nxt = heads[k + 1][0] if k + 1 < n else dsz
        s.data = f[data + off:data + nxt]
    return f[0x1c:0x3c], mode, [s for _, s in heads]


def write_fsb_pcm16(header_tail, samples):
    """An FSB5 (version 1, mode 2: 16-bit PCM) of the samples, each with .pcm set (int16, frames x channels)."""
    rate_code = {v: k for k, v in FSB_RATES.items()}
    heads, blobs, off = bytearray(), bytearray(), 0
    for s in samples:
        pcm = np.ascontiguousarray(s.pcm, dtype='<i2')
        frames, ch = pcm.shape
        extra = []
        if ch not in (1, 2):
            raise ValueError(f'{s.name}: {ch} channels')
        lp = s.loop()
        if lp is not None:
            extra.append((3, struct.pack('<II', 0, frames - 1)))  # loop the whole recording
        peak = float(np.abs(pcm.astype(np.int32)).max()) / 32768.0 if frames else 0.0
        extra.append((13, struct.pack('<f', min(peak, 1.0))))
        v = (rate_code[RATE] << 1) | ((ch - 1) << 5) | ((off // 32) << 7) | (frames << 34) | (1 if extra else 0)
        heads += struct.pack('<Q', v)
        for i, (kind, b) in enumerate(extra):
            heads += struct.pack('<I', (1 if i + 1 < len(extra) else 0) | (len(b) << 1) | (kind << 25)) + b
        raw = pcm.tobytes()
        blobs += raw + b'\0' * (-len(raw) % FSB_ALIGN)
        off += len(raw) + (-len(raw) % FSB_ALIGN)
    names = bytearray()
    offs = []
    for s in samples:
        offs.append(4 * len(samples) + len(names))
        names += s.name.encode('latin1') + b'\0'
    table = b''.join(struct.pack('<I', o) for o in offs) + names
    pad = -(0x3c + len(heads) + len(table)) % FSB_ALIGN
    table += b'\0' * pad
    head = b'FSB5' + struct.pack('<6I', 1, len(samples), len(heads), len(table), len(blobs), 2) + header_tail
    return head + bytes(heads) + table + bytes(blobs)


# --------------------------------------------------------------------------------------- the string table (STDT)
def _count(n):
    """FMOD's size field: 15 bits a 16-bit word, the top bit saying another word follows."""
    out = b''
    while True:
        if n < 0x8000:
            return out + struct.pack('<H', n)
        out += struct.pack('<H', (n & 0x7fff) | 0x8000)
        n >>= 15


def read_strings(bank):
    """{GUID bytes: path} from a bank's string table (FH2's master strings bank)."""
    d = bank.find(b'STDT')
    size = struct.unpack_from('<I', bank, d + 4)[0]
    s = bank[d + 8:d + 8 + size]

    def count(p):
        v, sh, n = 0, 0, 0
        while True:
            w = struct.unpack_from('<H', s, p + n)[0]
            n += 2
            v |= (w & 0x7fff) << sh
            if not w & 0x8000:
                return v, n
            sh += 15
    p = 4
    nodes, k = count(p)
    p += k + 2
    nodes = (nodes - 1) // 2
    node_at = p
    p += 8 * nodes
    guids, k = count(p)
    p += k + 2
    guids = (guids - 1) // 2
    guid_at = p
    p += 16 * guids
    pool, k = count(p)
    pool_at = p + k
    out = {}

    def walk(i, pre):
        a, b = struct.unpack_from('<II', s, node_at + 8 * i)
        x, first, n = a & 0xffffff, b & 0xffffff, b >> 24
        label = '' if x == 0xffffff else s[pool_at + x:s.index(b'\0', pool_at + x)].decode('latin1')
        if n == 0:
            out[s[guid_at + 16 * first:guid_at + 16 * first + 16]] = pre + label
        for j in range(first, first + n):
            walk(j, pre + label)
    sys.setrecursionlimit(10000)
    walk(0, '')
    return out


def write_strings(paths):
    """A string table (STDT data) of {GUID bytes: path}: FMOD 1.x's radix tree, as FH2's master strings bank has."""
    order = sorted(paths, key=lambda g: struct.unpack('<IHH8s', g))
    gindex = {g: i for i, g in enumerate(order)}
    # a trie of the paths, then merged into a radix tree: [label, children, guid or None]
    root = ['', [], None]
    for g, p in paths.items():
        node = root
        rest = p
        while True:
            hit = next((c for c in node[1] if c[0][:1] == rest[:1] and rest), None)
            if hit is None:
                if rest:
                    leaf = [rest, [], g]
                    node[1].append(leaf)
                else:
                    node[1].append(['', [], g])   # a path that ends where another goes on
                break
            label = hit[0]
            n = 0
            while n < len(label) and n < len(rest) and label[n] == rest[n]:
                n += 1
            if n < len(label):  # split the edge
                tail = [label[n:], hit[1], hit[2]]
                hit[0], hit[1], hit[2] = label[:n], [tail], None
            node, rest = hit, rest[n:]
            if not rest:
                node[1].append(['', [], g])
                break
    def settle(node):  # a node a path ends at, that others go on from: the end is an empty child
        if node[1] and node[2] is not None:
            node[1].append(['', [], node[2]])
            node[2] = None
        for k in node[1]:
            settle(k)
    settle(root)
    # flatten breadth-first so every node's children are contiguous
    flat, queue = [root], [root]
    first = {}
    while queue:
        nxt = []
        for node in queue:
            kids = sorted(node[1], key=lambda c: c[0])
            node[1] = kids
            first[id(node)] = len(flat)
            flat += kids
            nxt += kids
        queue = nxt
    index = {id(n): i for i, n in enumerate(flat)}
    pool, at = bytearray(), {}
    for n in flat:
        if n[0] and n[0] not in at:
            at[n[0]] = len(pool)
            pool += n[0].encode('latin1') + b'\0'
    parent = [0xffffffff] * len(flat)
    rec = bytearray()
    g2n = [0] * len(order)
    for i, n in enumerate(flat):
        label = n[0]
        x = at[label] if label else 0xffffff
        c = label.encode('latin1')[0] if label else 0
        if n[1]:
            fc, cnt = first[id(n)], len(n[1])
            for k in n[1]:
                parent[index[id(k)]] = i
        else:
            fc, cnt = gindex[n[2]], 0
            g2n[gindex[n[2]]] = i
        rec += struct.pack('<II', x | (c << 24), fc | (cnt << 24))
    out = bytearray(struct.pack('<I', 0))
    out += _count(2 * len(flat) + 1) + _count(8) + rec
    out += _count(2 * len(order) + 1) + _count(16) + b''.join(order)
    out += _count(len(pool)) + pool
    out += _count(len(order)) + b''.join(struct.pack('<I', v) for v in g2n)
    out += _count(len(flat)) + b''.join(struct.pack('<I', v) for v in parent)
    return bytes(out)


# --------------------------------------------------------------------------------------- Forza Motorsport's banks
def read_key(path):
    """The FMOD bank key in a key file of the user's own (the key's bytes, as vgmstream's .fsbkey files hold it). This
    tool ships none, as the importer ships nothing to decrypt FH6's files with."""
    if not path or not os.path.isfile(path):
        raise ValueError(f"no key file for Forza Motorsport's sound banks ({path or 'not set'}): its samples are "
                         "encrypted with FMOD's bank encryption; put the key in a file of your own (as for vgmstream, "
                         "a .fsbkey file) and set it (converter.ini: fmkey, or --key=<file>)")
    key = open(path, 'rb').read().rstrip(b'\r\n')
    if not key:
        raise ValueError(f'{path}: an empty key file')
    return key


def fm_fsb(assets_bank, key):
    """The plain FSB5 inside a Forza Motorsport .assets.bank, decrypted with key (read_key()'s)."""
    d = open(assets_bank, 'rb').read()
    root = parse_riff(d)[0]
    snd = root.find('SND ')[0].data
    i = 0
    while i < len(snd) and snd[i] == 0:
        i += 1
    enc = snd[i:].translate(BITREV)
    key = np.frombuffer(key, np.uint8)
    arr = np.frombuffer(enc, np.uint8)
    plain = (arr ^ np.resize(key, arr.size)).tobytes()
    if plain[:4] != b'FSB5':
        raise ValueError(f'{assets_bank}: not a Forza Motorsport bank this key opens')
    return plain


def fm_bank_path(fm, engine):
    if os.path.isfile(engine):
        return engine[:-len('.bank')] if engine.endswith('.bank') else engine
    return os.path.join(fm, 'media', 'pcfamily', 'audio', 'fmod', engine)


def car_engine(fm, media, forced):
    """The engine sound bank Forza Motorsport plays for a car (its media name), or None. The game's own table of it is
    media\\base\\audio\\cms\\Audio_cars.json: per car an engine for it naturally aspirated ("NA") and one with forced
    induction ("Turbo"), the same for most cars; forced says which (the car's stock aspiration). Its recording sets
    for each upgrade level are in Audio_Platforms.json; pick_sets_from_events() finds the stock ones (L0) from the
    events themselves, as that table names them only by their folders."""
    import json
    path = os.path.join(fm, 'media', 'base', 'audio', 'cms', 'Audio_cars.json')
    if not os.path.isfile(path):
        return None
    for c in json.load(open(path, encoding='utf-8-sig')):
        if c.get('Name', '').lower() == media.lower() and c.get('Enabled', True):
            engine = c.get('Turbo' if forced else 'NA') or c.get('NA')
            if engine and os.path.isfile(fm_bank_path(fm, engine) + '.assets.bank'):
                return engine
    return None


LOOP =re.compile(r'(?i)^(?P<set>.*?)_?(?P<mic>engine|eng|exhaust|exh|intake|int|ex|in)?'
                  r'(?:_(?P<load>acc|dec|decel|on|off))?_0*(?P<rpm>\d{3,5})(?:_(?P<tail>lfe|sp))?$')
LOAD_FIRST = re.compile(r'(?i)^(?P<set>.*?)_(?P<load>acc|dec|decel)_(?P<mic>eng|exh|int|engine|exhaust|intake)_0*(?P<rpm>\d{3,5})$')
KINDS = [  # one-shots and turbo loops, by name: (kind, regex)
    ('backfire', r'backfire|back_fire|_pop|pops?_'),
    ('burble', r'burble|overrun'),
    ('bov', r'bov|blowoff|blow_off|dump_?valve|dumpvalve'),
    ('shift', r'shifter|shift_|paddle|stick_'),
    ('clutch', r'clutch'),
    ('damage', r'tns_damage|damage'),
    ('turbo_air', r'turbo_air|airlooping'),
    ('turbo_whistle', r'whistle'),
]


def mic_of(word):
    w = (word or '').lower()
    return 'engine' if w.startswith(('eng',)) else 'exhaust' if w.startswith('ex') else 'intake' if w.startswith(
        ('int', 'in')) else None


def classify(name):
    """('loop', mic or None, load 'acc'/'dec', rpm, tail, set) or ('one', kind) or None."""
    base = name.split(' {')[0].strip()
    m = LOAD_FIRST.match(base)
    if m:
        load = 'dec' if m['load'].lower().startswith('dec') else 'acc'
        return ('loop', mic_of(m['mic']), load, int(m['rpm']), None, m['set'])
    low = base.lower()
    for kind, rx in KINDS:
        if re.search(rx, low):
            return ('one', kind)
    m = LOOP.match(base)
    if m and 500 <= int(m['rpm']) <= 20000:
        load = (m['load'] or '').lower()
        load = 'dec' if load.startswith(('dec', 'off')) else 'acc'
        st = m['set'] or ''
        mic = mic_of(m['mic'])
        if mic is None:  # "..._EXH_dec_0800" and the like: the mic is the set's last word
            w = re.search(r'(?i)_(eng|engine|exh|exhaust|int|intake)$', st)
            mic = mic_of(w.group(1)) if w else None
        return ('loop', mic, load, int(m['rpm']), (m['tail'] or '').lower() or None, st)
    return None


def family(set_name):
    """A recording set's name without the six-digit serial some carry: the recording it belongs to. Motorsport's newer
    sets number every loop of one recording (..._RM_022421_Engine_Acc_1000, ..._RM_022422_Engine_Acc_1500), so by the
    whole name each loop would be a set of its own."""
    return re.sub(r'_\d{6}(?=(?:_ALT\d*)?$)', '', set_name or '')


def fm_engine(fm, engine, key):
    """[(index, name, classification, rate, channels, frames)] of a Forza Motorsport engine bank's samples."""
    stem = fm_bank_path(fm, engine)
    _, mode, samples = read_fsb(fm_fsb(stem + '.assets.bank', key))
    return [(i, s.name, classify(s.name), s.rate, s.channels, s.frames) for i, s in enumerate(samples)]


def pick_sets(items):
    """For each mic and load (on or off throttle), the recording set to use: {(mic, load): (set name, load)}.

    The set with the most loops over the widest RPM range. (Picking the sets the game plays at stock upgrade
    levels, from its events, is better: pick_sets_from_events().)"""
    by = {}
    for i, name, c, *_ in items:
        if c and c[0] == 'loop' and c[1]:
            by.setdefault((c[1], c[2]), {}).setdefault(family(c[5]), []).append(c[3])
    out = {}
    for (mic, load), sets in by.items():
        def score(k):
            rpms = sets[k]
            return (len(set(rpms)) >= 6, max(rpms) - min(rpms), len(rpms))
        out[(mic, load)] = (max(sets, key=score), load)
    return out


# ------------------------------------------------------------------------------------------------------ decoding
def decode_all(fsb_bytes, work, vgmstream):
    """Decodes every sample of a plain FSB5 with vgmstream into work\\<index>.wav (once); {index: wav path}."""
    os.makedirs(work, exist_ok=True)
    src = os.path.join(work, 'samples.fsb')
    done = os.path.join(work, 'decoded.txt')
    _, _, samples = read_fsb(fsb_bytes)
    want = {i: os.path.join(work, f'{i + 1}.wav') for i in range(len(samples))}
    if os.path.isfile(done) and all(os.path.isfile(p) for p in want.values()):
        return want
    with open(src, 'wb') as h:
        h.write(fsb_bytes)
    if not vgmstream or not os.path.isfile(vgmstream):
        raise ValueError(f'vgmstream-cli.exe not found ({vgmstream}): it decodes Forza Motorsport\'s samples. Get '
                         'your own copy (vgmstream.org) and give its path with --vgmstream or converter.ini\'s '
                         'vgmstream =')
    r = subprocess.run([vgmstream, '-S', '0', '-o', os.path.join(work, '?s.wav'), src], capture_output=True, text=True)
    missing = [p for p in want.values() if not os.path.isfile(p)]
    if missing:
        raise ValueError(f'vgmstream decoded {len(want) - len(missing)} of {len(want)} samples of {src}:\n'
                         f'{r.stdout[-2000:]}{r.stderr[-2000:]}')
    os.remove(src)
    open(done, 'w').write('decoded by vgmstream\n')
    return want


def read_wav(path):
    """(int16 array frames x channels, rate) of a PCM16 or float32 WAV."""
    d = open(path, 'rb').read()
    root = parse_riff(d)[0]
    fmt = root.find('fmt ')[0].data
    tag, ch, rate = struct.unpack_from('<HHI', fmt, 0)
    bits = struct.unpack_from('<H', fmt, 14)[0]
    raw = root.find('data')[0].data
    if tag == 0xfffe:
        tag = struct.unpack_from('<H', fmt, 24)[0]
    if tag == 1 and bits == 16:
        a = np.frombuffer(raw, '<i2').reshape(-1, ch)
    elif tag == 3 and bits == 32:
        a = np.clip(np.frombuffer(raw, '<f4').reshape(-1, ch) * 32767.0, -32768, 32767).astype(np.int16)
    else:
        raise ValueError(f'{path}: WAV format {tag}/{bits} bits')
    return a, rate


def repitch_loop(pcm, ratio):
    """A seamless loop played `ratio` times faster (the whole recording, wrapping round at its ends)."""
    if abs(ratio - 1.0) < 1e-4:
        return pcm
    n = pcm.shape[0]
    m = max(2, int(round(n / ratio)))
    pos = np.arange(m) * (n / m)
    i0 = np.floor(pos).astype(np.int64)
    t = (pos - i0)[:, None]
    # cubic (Catmull-Rom) on the circular signal
    x = pcm.astype(np.float64)
    p0, p1, p2, p3 = x[(i0 - 1) % n], x[i0 % n], x[(i0 + 1) % n], x[(i0 + 2) % n]
    y = p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)))
    return np.clip(np.round(y), -32768, 32767).astype(np.int16)


GRIT_DRIVE = 4.0   # 12 dB: what the game's own saturator is given on the M4 GT3's turbo side bus


def grit(pcm, amount):
    """The recording with `amount` (0 to 1) of it swapped for a soft-clipped copy at the same loudness. Forza
    Motorsport sends part of an engine's sound through a saturator of its own (Turn10Saturator, on side buses of the
    engine's bank) and mixes the result back in; FH2's events have nothing like it, so the recordings alone sound
    cleaner than they do in that game. The saturator's curve is in the game's code, not its banks: this is a plain
    tanh at its 12 dB drive, against the recording's own peak, tuned by ear. Not the game's sound, only its kind."""
    if amount <= 0 or pcm.size == 0:
        return pcm
    x = pcm.astype(np.float64)
    peak = float(np.abs(x).max())
    if peak < 1.0:
        return pcm
    wet = np.tanh(GRIT_DRIVE * x / peak)
    rms, wet_rms = float(np.sqrt((x * x).mean())), float(np.sqrt((wet * wet).mean()))
    if wet_rms <= 0:
        return pcm
    a = min(float(amount), 1.0)
    y = (1.0 - a) * x + a * wet * (rms / wet_rms)
    top = float(np.abs(y).max())
    if top > 32767.0:   # the clipped copy is denser: at the same loudness its peaks can pass full scale
        y *= 32767.0 / top
    return np.round(y).astype(np.int16)


# ---------------------------------------------------------------------------------------------------- building
def map_samples(template, fm_items, sets, played=()):
    """For each template sample: (FM index, play-speed ratio) or None (keeps its own), and a line saying so. played:
    the loops the game's events reach with stock parts (pick_sets_from_events()), when they could be read."""
    every = {}  # (mic, load) -> {recording (family()): [(rpm, index)]}
    for i, name, c, *_ in fm_items:
        if c and c[0] == 'loop' and c[1]:
            every.setdefault((c[1], c[2]), {}).setdefault(family(c[5]), []).append((c[3], i))
    # A slot stays with what the game plays for its mic. In order: the chosen recording (sets: for its load, then on
    # throttle) within TOLERANCE of its RPM; another recording of its mic that the game's events reach with stock
    # parts (played), within TOLERANCE; the chosen recording up to STRETCH off; the chosen recording of another mic
    # (exhaust, engine, intake) within STRETCH; any other recording of its own mic within TOLERANCE. With none of
    # those it is the nearest loop of the chosen recordings, its own mic's or another's, however far off (a race
    # engine's lowest loop for an idle the car never drops to), else the nearest loop of any. An engine's bank
    # holds several cars' recordings, so the nearest loop of any is another car's as often as not.
    mics = {'engine': ['engine', 'exhaust', 'intake'], 'exhaust': ['exhaust', 'engine', 'intake'],
            'intake': ['intake', 'engine', 'exhaust']}

    def chosen(mic, load):
        out = []
        for key in ((mic, load), (mic, 'acc')):
            loops = every.get(key, {}).get(family(sets.get(key, (None,))[0] or ''))
            if loops and loops not in out:
                out.append(loops)
        return out

    def nearest(loops, rpm):
        r, idx = min(loops, key=lambda p: abs(np.log(rpm / p[0])))
        return abs(np.log(rpm / r)), r, idx

    def match(mic, load, rpm):
        own = [nearest(l, rpm) for l in chosen(mic, load)]
        for hit in own:  # its own load first, when both are near enough
            if hit[0] <= np.log(TOLERANCE):
                return hit
        for key in ((mic, load), (mic, 'acc')):
            loops = [p for by in every.get(key, {}).values() for p in by if p[1] in played]
            if loops and nearest(loops, rpm)[0] <= np.log(TOLERANCE):
                return nearest(loops, rpm)
        for hit in own:
            if hit[0] <= np.log(STRETCH):
                return hit
        for other in mics[mic][1:]:
            hits = [h for h in (nearest(l, rpm) for l in chosen(other, load)) if h[0] <= np.log(STRETCH)]
            if hits:
                return min(hits)
        rest = [nearest(l, rpm) for key in ((mic, load), (mic, 'acc')) for l in every.get(key, {}).values()]
        rest = [h for h in rest if h[0] <= np.log(TOLERANCE)]
        if rest:
            return min(rest)
        picked = own + [nearest(l, rpm) for other in mics[mic][1:] for l in chosen(other, load)]
        if picked:
            return min(picked)
        anything = [nearest(l, rpm) for by in every.values() for l in by.values()]
        return min(anything) if anything else None
    shots = {}
    for i, name, c, *_ in fm_items:
        if c and c[0] == 'one':
            shots.setdefault(c[1], []).append(i)
    used = {}
    out = []
    for s in template:
        c = classify(s.name)
        if c and c[0] == 'loop':
            mic = c[1] or 'engine'
            best = match(mic, c[2], c[3])
            if best is None:
                out.append((None, f'{s.name}: kept (this engine has no loops)'))
                continue
            _, rpm, idx = best
            out.append(((idx, c[3] / rpm), f'{s.name}: {fm_items[idx][1]} at {c[3] / rpm:.3f}x'))
        elif c and c[0] == 'one' and shots.get(c[1]):
            lst = shots[c[1]]
            k = used.get(c[1], 0)
            used[c[1]] = k + 1
            idx = lst[k % len(lst)]
            out.append(((idx, 1.0), f'{s.name}: {fm_items[idx][1]}'))
        else:
            out.append((None, f'{s.name}: kept ({"no " + c[1] + " sound in this engine" if c else "not matched"})'))
    return out


def remap_guids(root, master, name):
    """Gives the objects a car bank's events own GUIDs of their own (uuid5 of the new name and the old GUID), in
    every chunk outside the sample data. Group buses and their effects keep theirs. {old: new}."""
    group_fx = set()
    for gbus in root.lists('GBUS'):
        for c in gbus.walk():
            if c.id == 'BUS ':
                group_fx.update(c.data[k:k + 16] for k in range(len(c.data) - 15))
    old = []
    for c in root.walk():
        if c.id in OWNED and len(c.data) >= 16:
            g = c.data[:16]
            if c.id in ('BEFB', 'PEFB', 'SEFB') and g in group_fx:
                continue
            if g in master:
                continue
            old.append(g)
    table = {g: uuid.uuid5(NS, name.lower() + g.hex()).bytes_le for g in dict.fromkeys(old)}
    for c in root.walk():
        if c.kids is None and c.id not in ('SND ', 'STDT') and c.data:
            d = c.data
            for g, n in table.items():
                if g in d:
                    d = d.replace(g, n)
            c.data = d
    return table


def build(fm, fh2, engine, template, name, out, work, vgmstream, key, log=print, samples=True, own_ids=True,
          grit_amount=0.0):
    """PG_<name>.bank in out. For finding faults in game: samples=False keeps the template's own samples as they
    are (only the GUIDs and paths change); own_ids=False keeps the template's GUIDs and string table (name must be
    the template's: the bank stands in for it). grit_amount (0 to 1): how much of each engine loop is soft-clipped
    (grit(); 0 leaves the recordings as they are)."""
    if not re.fullmatch(r'[A-Za-z0-9_]+', name):
        raise ValueError(f'{name}: a sound name is letters, digits and _ only')
    durango = os.path.join(fh2, 'media', 'audio', 'fmodanthem', 'durango')
    tpl_path = os.path.join(durango, f'PG_{template}.bank')
    if not os.path.isfile(tpl_path):
        raise ValueError(f'{tpl_path}: no such FH2 engine sound')
    master_strings = open(os.path.join(durango, 'MasterBank.strings.bank'), 'rb').read()
    master = open(os.path.join(durango, 'MasterBank.bank'), 'rb').read()
    paths = read_strings(master_strings)

    d = open(tpl_path, 'rb').read()
    root = parse_riff(d)[0]
    snd = root.find('SND ')[0]
    i = snd.data.find(b'FSB5')
    header_tail, mode, template_samples = read_fsb(snd.data[i:])

    if not own_ids and name.lower() != template.lower():
        raise ValueError(f"{name}: with the template's own GUIDs the bank can only stand in for PG_{template}")
    stem = fm_bank_path(fm, engine)
    if not samples:
        stem, sets, lines, kept = None, {}, [f'FH2 sound PG_{name}: PG_{template} with its own samples'], []
    else:
        fsb = fm_fsb(stem + '.assets.bank', key)
        items = [(k, s.name, classify(s.name), s.rate, s.channels, s.frames) for k, s in enumerate(read_fsb(fsb)[2])]
        played = set()
        sets = pick_sets_from_events(stem + '.bank', items, played=played) or pick_sets(items)
        wavs = decode_all(fsb, os.path.join(work, os.path.basename(stem)), vgmstream)

        lines = [f'FH2 sound PG_{name}: {os.path.basename(stem)} (Forza Motorsport) in PG_{template}\'s events',
                 'sets: ' + ', '.join(f'{m} {s[0]} ({s[1]})' for m, s in sorted(sets.items()))]
        if grit_amount > 0:
            lines.append(f'grit: {min(float(grit_amount), 1.0):.2f} of each loop soft-clipped')
        cache = {}
        for s, (src, line) in zip(template_samples, map_samples(template_samples, items, sets, played)):
            lines.append(line)
            if src is None:
                s.pcm = None
                continue
            idx, ratio = src
            if idx not in cache:
                cache[idx] = read_wav(wavs[idx])
            pcm, rate = cache[idx]
            if rate != RATE:
                raise ValueError(f'{wavs[idx]}: {rate} Hz, not {RATE}')
            c = classify(s.name)
            s.pcm = grit(repitch_loop(pcm, ratio), grit_amount) if c and c[0] == 'loop' else pcm
        # a slot kept as it was is decoded from the template (vgmstream reads FH2's MPEG FSBs too)
        kept = [k for k, s in enumerate(template_samples) if s.pcm is None]
        if kept:
            tw = decode_all(snd.data[i:], os.path.join(work, f'FH2_{template}'), vgmstream)
            for k in kept:
                template_samples[k].pcm = read_wav(tw[k])[0]

    # GUIDs of its own, and its event paths under the new name
    events = [c.data[:16] for c in root.find('EVNT')] if own_ids else []
    bank_guid = root.find('BNKI')[0].data[:16]
    table = remap_guids(root, master, name) if own_ids else {}
    own = {}
    for g in events + [bank_guid]:
        p = paths.get(g)
        if p is None:
            continue  # an event the game reaches only through another (no path)
        new = re.sub(re.escape(f'PG_{template}'), f'PG_{name}', p, flags=re.I)
        own[table.get(g, g)] = new
    if own_ids:
        if not any(p.startswith('event:/') for p in own.values()):
            raise ValueError(f'PG_{template}: none of its events has a path in the master strings bank')
        root.find('STDT')[0].data = write_strings(own)
        lines += ['paths: ' + ', '.join(sorted(own.values())), f'{len(table)} GUIDs of its own']
    else:
        lines.append("the template's own GUIDs and string table")

    # the samples, and the SND chunk's place (SNDH) once the file is laid out
    new_fsb = write_fsb_pcm16(header_tail, template_samples) if samples else snd.data[i:]
    sndh = root.find('SNDH')[0]  # (array header, the FSB's file offset, its size)
    where = {}
    snd.data = new_fsb
    write_riff([root], 0, where)  # the SND chunk is the file's last: its data starts where it starts, whatever its size
    pad = -where[id(snd)] % FSB_ALIGN
    snd.data = b'\0' * pad + new_fsb
    start = where[id(snd)] + pad
    sndh.data = sndh.data[:4] + struct.pack('<II', start, len(new_fsb))
    blob = write_riff([root])
    if blob[start:start + 4] != b'FSB5':
        raise ValueError('internal: the FSB isn\'t where SNDH says')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f'PG_{name}.bank')
    with open(path, 'wb') as h:
        h.write(blob)
    with open(os.path.join(out, f'{name}.bankmap.txt'), 'w', encoding='utf-8', newline='\n') as h:
        h.write('\n'.join(lines) + '\n')
    log(f'{path}: {len(template_samples)} samples ({len(template_samples) - len(kept) if samples else 0} from '
        f'{os.path.basename(stem) if stem else "Forza Motorsport"}), {len(blob) // 1024} KB')
    return path


# what the player's car is at when the sets are picked: stock parts, seen from outside, the focus car. Every upgrade
# level runs 0 (stock) to 3 (race). Parameters not named here count as anything (a condition on them holds).
STOCK = {'Cockpit': 0.0, 'CockpitInterior': 0.0, 'View': 0.0, 'Focus': 1.0, 'CarAuthoring_RaceUpgraded': 0.0}
INSTRUMENT_LISTS = ('WAIT', 'MUIT', 'EVIT', 'SPIT', 'PRIT', 'EFIT')


def pick_sets_from_events(event_bank, items, values=None, played=None):
    """The sets the game plays with stock parts, read from the engine's FMOD Studio 2.x events:
    {(mic, load): (set, load)}, or None when the events say nothing usable.

    Each instrument (waveform, multi, nested event...) can carry conditions: (parameter, kind, lo, hi), kind 0x50
    lo <= v <= hi and 0x52 lo <= v < hi (upgrade-level sheets: 0x52 [0, 1] is stock only, 0x50 [3, 4] race only).
    From the engine's top events every instrument whose conditions hold is followed, through parameter sheets,
    timelines, multi-instrument playlists and nested events, to the waveforms; each mic and load takes the set
    with the most loops reached. played (a set): the index of every loop reached is added to it."""
    values = dict(STOCK if values is None else values)
    root = parse_riff(open(event_bank, 'rb').read())[0]
    assets = parse_riff(open(event_bank[:-len('.bank')] + '.assets.bank', 'rb').read())[0]
    wav_index = {c.data[:16]: struct.unpack_from('<I', c.data, 22)[0] for c in assets.find('WAV ') if len(c.data) >= 26}
    params = {}
    for c in root.find('PRMB'):
        n = struct.unpack_from('<H', c.data, 24)[0]
        params[c.data[:16]] = c.data[26:26 + n].split(b'\0')[0].decode('latin1')
    for name in params.values():
        if name.endswith('UpgradeLevel') and name not in values:
            values[name] = 0.0
    events = {c.data[:16]: c.data for c in root.find('EVTB')}
    sheets = {c.data[:16]: c.data for c in root.find('PMLB')}
    timelines = {c.data[:16]: c.data for c in root.find('TLNB')}
    inst = {}  # instrument GUID -> (kind, head record, INST record, [other records])
    for lst in root.walk():
        if lst.kind in INSTRUMENT_LISTS:
            head = next((c for c in lst.kids if c.id.endswith('IB')), None)
            if head is None:
                continue
            body = next((c.data for c in lst.kids if c.id == 'INST'), b'')
            inst[head.data[:16]] = (lst.kind, head.data, body, [c.data for c in lst.kids if c.id == 'PLST'])

    def refs(data, among):
        return [data[k:k + 16] for k in range(16, len(data) - 15) if data[k:k + 16] in among]

    def holds(body):
        for k in range(0, len(body) - 27):
            g = body[k:k + 16]
            if g in params and body[k + 16] == 0x20 and body[k + 17] in (0x50, 0x52):
                v = values.get(params[g])
                if v is None:
                    continue
                lo, hi = struct.unpack_from('<2f', body, k + 20)
                if not (lo <= v <= hi if body[k + 17] == 0x50 else lo <= v < hi):
                    return False
        return True

    reached = set()
    seen = set()

    def follow_instrument(g, depth):
        if g in seen or depth > 40:
            return
        seen.add(g)
        kind, head, body, plists = inst[g]
        if not holds(body):
            return
        if kind == 'WAIT':
            if head[16:32] in wav_index:
                reached.add(wav_index[head[16:32]])
            return
        if kind == 'EVIT':
            for e in refs(head, events):
                follow_event(e, depth + 1)
            return
        for pl in plists:
            for i in refs(b'\0' * 16 + pl, inst):
                follow_instrument(i, depth + 1)

    def follow_event(e, depth):
        if e in seen or depth > 40:
            return
        seen.add(e)
        data = events[e]
        for s in refs(data, sheets):
            for i in refs(sheets[s], inst):
                follow_instrument(i, depth + 1)
        for t in refs(data, timelines):
            for i in refs(timelines[t], inst):
                follow_instrument(i, depth + 1)

    nested = {e for g, (kind, head, *_) in inst.items() if kind == 'EVIT' for e in refs(head, events)}
    for e in events:
        if e not in nested:
            follow_event(e, 0)
    by = {}
    for i, name, c, *_ in items:
        if i in reached and c and c[0] == 'loop' and c[1]:
            if played is not None:
                played.add(i)
            by.setdefault((c[1], c[2]), {}).setdefault(family(c[5]), set()).add(c[3])
    if not by:
        return None
    return {key: (max(sets, key=lambda s: (len(sets[s]), max(sets[s]) - min(sets[s]))), key[1])
            for key, sets in by.items()}


def grit_setting(text):
    """converter.ini's fmgrit (or --grit) as a number from 0 to 1; empty is 0 (off)."""
    try:
        v = float(text) if str(text).strip() else 0.0
    except ValueError:
        raise ValueError(f'fmgrit = {text}: a number from 0 (off) to 1')
    if not 0.0 <= v <= 1.0:
        raise ValueError(f'fmgrit = {text}: a number from 0 (off) to 1')
    return v


# --------------------------------------------------------------------------------------------------------- main
def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--') and '=' in a)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = {}
    ini = os.path.join(here, 'converter.ini')
    if os.path.isfile(ini):
        import configparser
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(ini, encoding='utf-8')
        if cp.has_section('converter'):
            cfg = dict(cp['converter'])
    fm = opt.get('fm') or cfg.get('fm', '')
    fh2 = opt.get('fh2') or cfg.get('fh2', '')
    vgm = opt.get('vgmstream') or cfg.get('vgmstream') or 'vgmstream-cli.exe'
    key = opt.get('key') or cfg.get('fmkey') or ''
    work = opt.get('work') or os.path.join(cfg.get('work') or os.path.join(here, 'work'), 'fm-audio')
    if not args or args[0] not in ('info', 'build', 'car'):
        print(__doc__)
        return
    if args[0] == 'car':
        for forced in (False, True):
            print(('forced induction: ' if forced else 'naturally aspirated: ') + str(car_engine(fm, args[1], forced)))
        return
    if len(args) != (2 if args[0] == 'info' else 5):
        raise SystemExit(__doc__)
    try:
        if args[0] == 'info':
            items = fm_engine(fm, args[1], read_key(key))
            sets = pick_sets(items)
            for i, name, c, rate, ch, frames in items:
                print(f'{i:4d} {name:60s} {ch}ch {frames / rate:5.2f}s {c}')
            print('sets:', sets)
            return
        build(fm, fh2, args[1], args[2], args[3], args[4], work, vgm, read_key(key),
              grit_amount=grit_setting(opt.get('grit') or cfg.get('fmgrit') or ''))
    except ValueError as e:
        raise SystemExit(str(e))


if __name__ == '__main__':
    main()
