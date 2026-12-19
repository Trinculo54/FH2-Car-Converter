"""Pairs FH6 materials with FH2 materials from a car that's in both games.

FH6 carried older cars' geometry forward and gave them new materials: the same model file has the same meshes
(same names, LODs and index counts) in both games. So each FH6 mesh is paired with the FH2 mesh of the same
name and LOD (in order, where a name repeats), and the two materials they use are a pair. Totted up over the
car, that says which FH2 material stands in for each FH6 one. Shadow meshes (no material) are left out.

usage: material_map.py <FH2 car zip> <FH6 car zip> <output .md> [<output .csv>]

Format notes (ForzaTech 'Grub' bundles; field order as read by ForzaTech Studio, MIT):
- bundle 1.0 (FH2): magic, u8 major, u8 minor, u16 blob count, u32 header size, u32 total; blobs from 0x10.
  bundle 1.1 (FH6): magic, u8, u8, u16, u32 header size, u32 total, u32 blob count; blobs from 0x14.
- blob entry (24 bytes): tag, u8 major, u8 minor, u16 metadata count, u32 metadata offset, u32 data offset,
  u32 size, u32 unpacked size. Metadata entries (8 bytes): tag, u16 (size << 4 | version), u16 offset from
  the entry. 'Name' holds a name.
- Mesh data: before 1.9 one int16 material index; 1.9 to 1.12 four int16 and [1] is the material; 1.13+ a
  group count first. The index is a MatI blob's 'Id ' metadata (an int32), not its place in the bundle: two
  thirds of models in both games list them out of order. -1 means none (shadow meshes).
- MatI data: the material's path, 'Game:\\Media\\...materialbin', after a one-byte length.
"""
import collections
import csv
import re
import struct
import sys
import zipfile

BS = chr(92)


def tag4(b):
    return b[::-1].decode('latin1')


def parse_bundle(b):
    if b[:4] != b'burG':
        return []
    if (b[4], b[5]) == (1, 0):
        count, pos = struct.unpack_from('<H', b, 6)[0], 16
    else:
        count, pos = struct.unpack_from('<I', b, 16)[0], 20
    blobs = []
    for i in range(count):
        tag, vmaj, vmin, mcount, moff, doff, size, usize = struct.unpack_from('<4sBBHIIII', b, pos + i * 24)
        meta = {}
        for j in range(mcount):
            e = moff + j * 8
            mtag, flags, off = struct.unpack_from('<4sHH', b, e)
            meta[tag4(mtag)] = b[e + off:e + off + (flags >> 4)]
        blobs.append({'tag': tag4(tag), 'ver': (vmaj, vmin), 'meta': meta, 'data': b[doff:doff + size]})
    return blobs


PATH_RE = re.compile(rb'[Gg]ame:' + re.escape(BS.encode()) + rb'[ -~]+?\.materialbin')


def material_path(data):
    m = PATH_RE.search(data)
    return m.group(0).decode('latin1').lower().replace(BS, '/') if m else '(no path)'


def mesh_fields(data, vmaj, vmin):
    v = vmaj * 100 + vmin
    if v >= 113:
        groups = struct.unpack_from('<i', data, 0)[0]
        mats = struct.unpack_from('<4h', data, 4)
        mat, p = mats[1], 4 + 8 * groups
    elif v >= 109:
        mats = struct.unpack_from('<4h', data, 0)
        mat, p = mats[1], 8
    else:
        mat = struct.unpack_from('<h', data, 0)[0]
        mats, p = (mat,), 2
    rigid, lodflags, lod1, lod2, bucket, order = struct.unpack_from('<hHBBHB', data, p)
    p += 9
    if v >= 102:
        p += 1  # skinning element count
        p += 4 if v >= 110 else 1  # morph target count
    if v >= 103:
        p += 1  # morph damage
    p += 1 + 2  # 32-bit indices, topology
    ib, iboff, drawoff, vtxoff, icount, prims = struct.unpack_from('<6i', data, p)
    return {'mats': mats, 'mat': mat, 'lod': (lod1, lod2), 'lodflags': lodflags, 'bucket': bucket,
            'icount': icount, 'prims': prims}


def material_ids(bundle):
    """The bundle's materials by the Id a mesh's material index names."""
    return {struct.unpack('<i', bl['meta']['Id  '])[0] if 'Id  ' in bl['meta'] else i: material_path(bl['data'])
            for i, bl in enumerate(b for b in bundle if b['tag'] == 'MatI')}


def meshes(bundle):
    mats = material_ids(bundle)
    out = []
    for bl in bundle:
        if bl['tag'] != 'Mesh':
            continue
        f = mesh_fields(bl['data'], *bl['ver'])
        if f['mat'] < 0:
            continue  # shadow mesh
        name = bl['meta'].get('Name', b'').decode('latin1').strip(chr(0)).lower()
        mat = mats.get(f['mat'], f'(no material with Id {f["mat"]})')
        out.append((name, f['lod'], mat, f['icount']))
    return out


def models(zpath):
    z = zipfile.ZipFile(zpath)
    res = {}
    for i in z.infolist():
        n = i.filename.replace(BS, '/').lower()
        if n.endswith('.modelbin'):
            res[n] = meshes(parse_bundle(z.read(i)))
    return res


def pair_meshes(a, b):
    """Pairs two mesh lists by (name, LOD). Within a key, meshes with the same index count pair first (same
    geometry: a sure pair); the rest pair in order (likely, not sure). Returns (pairs, unpaired count); each pair
    is (fh2 mesh, fh6 mesh, exact)."""
    groups_a, groups_b = collections.defaultdict(list), collections.defaultdict(list)
    for m in a:
        groups_a[(m[0], m[1])].append(m)
    for m in b:
        groups_b[(m[0], m[1])].append(m)
    pairs, unpaired = [], 0
    for k, mb in groups_b.items():
        left = list(groups_a.get(k, []))
        rest = []
        for m in mb:
            hit = next((x for x in left if x[3] == m[3]), None)
            if hit is not None:
                left.remove(hit)
                pairs.append((hit, m, True))
            else:
                rest.append(m)
        for m in rest:
            if left:
                pairs.append((left.pop(0), m, False))
            else:
                unpaired += 1
    return pairs, unpaired


def main():
    fh2, fh6 = models(sys.argv[1]), models(sys.argv[2])
    sure = collections.defaultdict(collections.Counter)    # fh6 material -> fh2 materials, same geometry
    likely = collections.defaultdict(collections.Counter)  # paired by order only
    examples = collections.defaultdict(set)
    both = sorted(set(fh2) & set(fh6))
    n_sure = n_likely = unmatched = 0
    for part in both:
        ps, un = pair_meshes(fh2[part], fh6[part])
        unmatched += un
        for m2, m6, exact in ps:
            (sure if exact else likely)[m6[2]][m2[2]] += 1
            n_sure += exact
            n_likely += not exact
            examples[m6[2]].add(part.split('/')[-1].replace('.modelbin', ''))

    short = lambda p: p.replace('game:/media/cars/_library/materials/', 'lib:').replace('game:/media/cars/', '')
    fmt = lambda c: '<br>'.join(f'{short(m)} ({n})' for m, n in c.most_common(4)) or '-'
    keys = sorted(set(sure) | set(likely), key=lambda k: -(sum(sure[k].values()) * 1000 + sum(likely[k].values())))
    NL = chr(10)
    rows = ['# FH6 to FH2 material map, from a car that is in both games', '',
            f'FH2: `{sys.argv[1]}`  ', f'FH6: `{sys.argv[2]}`', '',
            f'- Model files: FH2 {len(fh2)}, FH6 {len(fh6)}, in both {len(both)}.',
            f'- Meshes paired by name and LOD, shadow meshes left out. **Sure**: the same index count in both '
            f'games, so the same geometry ({n_sure}). **Likely**: same name and LOD, paired in order ({n_likely}). '
            f'FH6 meshes with no FH2 partner: {unmatched}.',
            '- `lib:` is `media/cars/_library/materials/`. Counts are meshes; every LOD counts.',
            '- One FH6 material often maps to several FH2 ones: FH6 merged materials FH2 kept separate. Use the '
            'top "sure" one as the default stand-in and check the others against the part.', '',
            '| FH6 material | FH2 stand-in, sure (same geometry) | FH2, likely (paired in order) | parts (examples) |',
            '|---|---|---|---|']
    for m6 in keys:
        ex = ', '.join(sorted(examples[m6])[:4])
        rows.append(f'| {short(m6)} | {fmt(sure[m6])} | {fmt(likely[m6])} | {ex} |')
    with open(sys.argv[3], 'w', encoding='utf-8') as f:
        f.write(NL.join(rows) + NL)
    if len(sys.argv) > 4:
        with open(sys.argv[4], 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['fh6_material', 'fh2_material', 'meshes', 'kind'])
            for kind, d in (('sure', sure), ('likely', likely)):
                for m6, c in sorted(d.items()):
                    for m2, n in c.most_common():
                        w.writerow([m6, m2, n, kind])
    print(f'models FH2 {len(fh2)} FH6 {len(fh6)} both {len(both)}; pairs sure {n_sure}, likely {n_likely}, '
          f'FH6 unpaired {unmatched}; FH6 materials {len(keys)}')


if __name__ == '__main__':
    main()
