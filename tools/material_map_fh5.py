"""Pairs FH5 materials with FH2 materials over every car that's in both games, as material_map_all.py does for FH6.

FH5 carried FH2's cars forward with their meshes' names and LODs, and gave them materials from its own library
(exterior_plastic/, interior_metal/ and so on; it has no _fmnext folder). So each FH5 mesh is paired with the FH2
mesh of the same model file, name and LOD, and the two materials they use are a pair.

Nearly nine FH5 meshes in ten have FH2's index count (218,289 of 249,479 over the 237 cars); FH5 thinned some of
the rest a little. Three kinds of pair are counted:
  sure    the same name, LOD and index count (the same geometry: what the FH6 map counts);
  single  the same name and LOD, the only mesh of that name and LOD in the model in both games;
  order   the same name and LOD, one of several, paired in order (not used).
The map is made of the sure and the single pairs. How well the single ones agree with the sure ones is in the report.

usage: material_map_fh5.py <FH2 cars folder> <FH5 cars folder> <output .md> <output .csv>

The CSV has the FH6 map's columns (fh6_material, fh2_material, meshes, cars), FH5's material in the first, so the
converter (tools/fh6_model.py stand_ins()) reads it as it reads that one. It takes the first row of an FH5 material
whose FH2 material is in the shared library and isn't a template, and then needs a stock MatI of it to copy. So the
rows of one FH5 material are in this order, most meshes first within each:
  1. usable: a library material that isn't a template (its own textures aren't the defaultch placeholders) and
     that some stock FH2 model uses with no parameters of its own (a MatI to copy);
  2. the rest: templates, materials with no such MatI, and cars' own materials (after a borrowed row, below).
Three more columns say which is which: sure (the sure pairs alone), usable (1 or 0), and from.

Borrowed rows. An FH5 material that a car names but that has no usable row (the shared cars never use it, or FH2
only ever had templates in its place) gets one row borrowed from the FH5 material of the same folder whose file
name starts most like its own (three letters or more in common; else the folder's most used stand-in). Its meshes
and cars are 0 and `from` names the material it was borrowed from. The makers' badges, emblems, stickers and fabrics
(mfr_*/, amw_badges/, badges/, and any material named for an emblem or badge) and number plates (plates/) get
none: each is a picture of one thing, and another's would be wrong, so those want a rule, not a stand-in. For the
same reason one of FH2's badges/ materials counts as usable only for an FH5 material of those folders.
specificuse/ borrows by name only. Ties go by name, so two runs write the same file. A material FH2's library has at the
same path needs no row: the converter takes FH2's own.
"""
import collections
import csv
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import material_map as mm  # noqa: E402

LIB = 'game:/media/cars/_library/materials/'
BS = chr(92)
# folders whose materials are pictures of one thing (a maker's badge, a number plate): another's would be wrong
NO_BORROW = ('mfr', 'amw_badges', 'badges', 'plates')


def badge_folder(p5):
    """Whether an FH5 material is in one of those folders (the library's, or a car's own)."""
    rel = re.sub(r'^game:/media/cars/(_library|<car>)/materials/', '', p5)
    return rel.split('/')[0].startswith(NO_BORROW)


def picture(p5):
    """Whether an FH5 material is a picture of one thing: in one of those folders, or named for an emblem or badge
    (exterior_misc/brake_emblem: the picture is in its MatI, a different one on each car)."""
    return badge_folder(p5) or bool(re.search(r'emblem|badge', p5.rsplit('/', 1)[-1]))
# folders of special-purpose materials: borrowed by name only, never the folder's most used
NAME_ONLY = {'specificuse'}
TEX_PARAM = re.compile(rb'\x06([\x10-\xff])(game:' + re.escape(BS.encode()) + rb'[ -~]+?\.swatchbin)', re.I)


def top_of(counter):
    """A Counter's most counted key, the first by name where two tie: the same answer every run."""
    return min(counter.items(), key=lambda x: (-x[1], x[0]))[0]


def pair_meshes(a, b):
    """[(fh2 mesh, fh5 mesh, kind)] of two models' mesh lists (material_map.meshes())."""
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for m in a:
        ga[(m[0], m[1])].append(m)
    for m in b:
        gb[(m[0], m[1])].append(m)
    pairs = []
    for k, mb in gb.items():
        ma = ga.get(k, [])
        if len(ma) == 1 and len(mb) == 1:
            pairs.append((ma[0], mb[0], 'sure' if ma[0][3] == mb[0][3] else 'single'))
            continue
        left, rest = list(ma), []
        for m in mb:
            hit = next((x for x in left if x[3] == m[3]), None)
            if hit is not None:
                left.remove(hit)
                pairs.append((hit, m, 'sure'))
            else:
                rest.append(m)
        for m in rest:
            if left:
                pairs.append((left.pop(0), m, 'order'))
    return pairs


def fh2_library(fh2dir):
    """(every name in FH2's material library, those that are templates): a template's own textures are the
    defaultch placeholders, which FH2's cars override in their MatIs; as a stand-in with none they show."""
    z = zipfile.ZipFile(os.path.join(fh2dir, '_library', 'Materials.zip'))
    names, templates = set(), set()
    for n in z.namelist():
        rel = n.lower().replace(BS, '/')
        if not rel.endswith('.materialbin'):
            continue
        names.add(rel)
        for bl in mm.parse_bundle(z.read(n)):
            if bl['tag'] == 'MTPR' and any(m.group(1)[0] == len(m.group(2)) and BS.encode() + b'defaultch' in m.group(2).lower()
                                           for m in TEX_PARAM.finditer(bl['data'])):
                templates.add(rel)
    return names, templates


def fh2_donors(fh2dir, zips):
    """The library materials some stock FH2 model uses with no parameters of its own: a MatI the converter can copy."""
    found = set()
    for i, f in enumerate(zips, 1):
        try:
            z = zipfile.ZipFile(os.path.join(fh2dir, f))
        except zipfile.BadZipFile:
            continue
        for info in z.infolist():
            if not info.filename.lower().endswith('.modelbin'):
                continue
            for bl in mm.parse_bundle(z.read(info)):
                if bl['tag'] != 'MatI':
                    continue
                p = mm.material_path(bl['data'])
                if not p.startswith(LIB) or p[len(LIB):] in found or bl['data'][:4] != b'burG':
                    continue
                if all(x['data'] == bytes(len(x['data'])) for x in mm.parse_bundle(bl['data']) if x['tag'] == 'MTPR'):
                    found.add(p[len(LIB):])
        if i % 50 == 0:
            print(f'  FH2 MatIs to copy: {i}/{len(zips)} cars, {len(found)} materials', flush=True)
    return found


def fh5_named(fh5dir, zips):
    """{library material: how many model files name it} over every FH5 car."""
    named = collections.Counter()
    for i, f in enumerate(zips, 1):
        try:
            z = zipfile.ZipFile(os.path.join(fh5dir, f))
        except zipfile.BadZipFile:
            continue
        for info in z.infolist():
            if info.filename.lower().endswith('.modelbin'):
                for p in {m.decode('latin1').lower().replace(BS, '/') for m in mm.PATH_RE.findall(z.read(info))}:
                    named[p] += 1
        if i % 100 == 0:
            print(f'  FH5 materials named: {i}/{len(zips)} cars, {len(named)} materials', flush=True)
    return named


def main():
    fh2dir, fh5dir, out_md, out_csv = sys.argv[1:5]
    names2 = {f.lower(): f for f in os.listdir(fh2dir) if f.lower().endswith('.zip')}
    names5 = {f.lower(): f for f in os.listdir(fh5dir) if f.lower().endswith('.zip')}
    both = sorted(set(names2) & set(names5))
    C = collections.Counter
    by_kind = {k: collections.defaultdict(C) for k in ('sure', 'single', 'order')}
    cars_for = collections.defaultdict(set)
    n = C()
    for i, name in enumerate(both, 1):
        try:
            a = mm.models(os.path.join(fh2dir, names2[name]))
            b = mm.models(os.path.join(fh5dir, names5[name]))
        except Exception as e:  # a car that can't be read is skipped, and said so
            print(f'[{i}/{len(both)}] {name}: skipped ({e})', flush=True)
            n['cars skipped'] += 1
            continue
        car = name[:-4]
        k = C()
        n['FH2 models'] += len(a)
        n['FH5 models'] += len(b)
        n['models in both'] += len(set(a) & set(b))
        for part in set(a) & set(b):
            n['FH5 meshes in those models'] += len(b[part])
            for m2, m5, kind in pair_meshes(a[part], b[part]):
                # a car's own material is the same file for every car that has one of that name
                p5 = m5[2].replace(f'game:/media/cars/{car}/', 'game:/media/cars/<car>/')
                by_kind[kind][p5][m2[2]] += 1
                k[kind] += 1
                if kind != 'order':
                    cars_for[p5].add(car)
        n.update(k)
        print(f'[{i}/{len(both)}] {name}: {k["sure"]} sure, {k["single"]} single, {k["order"]} in order', flush=True)

    used = collections.defaultdict(C)
    for kind in ('sure', 'single'):
        for p5, c in by_kind[kind].items():
            used[p5].update(c)

    # do the single pairs say what the sure ones say?
    agree = C()
    for p5, c in by_kind['single'].items():
        s = by_kind['sure'].get(p5)
        tot = sum(c.values())
        if not s:
            agree['materials only single pairs saw'] += 1
            agree['their pairs'] += tot
            continue
        agree['materials both saw'] += 1
        agree['their single pairs'] += tot
        top = top_of(s)
        agree['materials with the same first FH2 material'] += top_of(c) == top
        agree['single pairs on that material'] += c[top]
        agree['sure pairs on it'] += s[top]
        agree['sure pairs of those materials'] += sum(s.values())

    # which FH2 materials the converter can use as a stand-in
    lib2, templates = fh2_library(fh2dir)
    donors = fh2_donors(fh2dir, sorted(names2.values()))

    def usable(m2):
        return m2.startswith(LIB) and m2[len(LIB):] in lib2 and m2[len(LIB):] not in templates and m2[len(LIB):] in donors

    ordered = {}  # FH5 material -> [(FH2 material, meshes, usable)], the usable first
    for p5, c in used.items():
        # one of FH2's badges stands in only for an FH5 badge of a maker's folder: on any other material it would put
        # one maker's badge on every car (exterior_misc/brake_emblem came out an Audi emblem, from 4 meshes)
        r = [(m2, k, usable(m2) and (badge_folder(p5) or not m2.startswith(LIB + 'badges/')))
             for m2, k in sorted(c.items(), key=lambda x: (-x[1], x[0]))]
        ordered[p5] = [x for x in r if x[2]] + [x for x in r if not x[2]]
    first = {p5: r[0][0] for p5, r in ordered.items() if r[0][2]}

    # borrowed rows, for the materials FH5's cars name that have no usable row
    named = fh5_named(fh5dir, sorted(names5.values()))
    folder_keys = collections.defaultdict(list)
    folder_top = collections.defaultdict(C)
    for p5, m2 in first.items():
        if p5.startswith(LIB):
            folder = p5[len(LIB):].split('/')[0]
            folder_keys[folder].append(p5)
            folder_top[folder][m2] += sum(used[p5].values())
    borrowed, b = {}, C()
    for p5 in sorted(named):
        if not p5.startswith(LIB):
            b['a car\'s own, or outside the cars\' library'] += 1
            continue
        rel = p5[len(LIB):]
        if p5 in first:
            b['a usable row from the pairs'] += 1
        elif rel in lib2:
            b['in FH2\'s library at the same path (no row needed)'] += 1
        elif picture(p5):
            b['no row: a badge, emblem, sticker or plate (wants a rule)'] += 1
        else:
            folder, stem = rel.split('/')[0], rel.rsplit('/', 1)[-1][:-len('.materialbin')]
            # the longest name in common, then the most meshes, then the name: the same answer every run
            like = lambda q: len(os.path.commonprefix([stem, q.rsplit('/', 1)[-1][:-len('.materialbin')]]))
            best = max(folder_keys.get(folder, []), key=lambda q: (like(q), sum(used[q].values()), q), default=None)
            if best and like(best) >= 3:
                borrowed[p5] = (first[best], best)
                b['borrowed from a material of the same folder, by name'] += 1
            elif folder_top.get(folder) and folder not in NAME_ONLY:
                borrowed[p5] = (top_of(folder_top[folder]), f'({folder}/)')
                b['borrowed: the folder\'s most used stand-in'] += 1
            else:
                b['no row: nothing usable in its folder, or none of a like name'] += 1
                b[f'  {folder}/'] += 1

    short = lambda p: p.replace(LIB, 'lib:')
    NL = chr(10)
    total = n['sure'] + n['single']
    on_first = sum(used[p5][m2] for p5, m2 in first.items())
    rows = ['# FH5 to FH2 material map, from every car in both games', '',
            f'- Cars in both games: {len(both)} ({n["cars skipped"]} skipped). Model files: FH2 {n["FH2 models"]}, FH5 '
            f'{n["FH5 models"]}, at the same path {n["models in both"]}, with {n["FH5 meshes in those models"]} FH5 '
            'meshes that have a material.',
            f'- Pairs: {n["sure"]} sure (the same name, LOD and index count), {n["single"]} single (the same name and '
            f'LOD, the only one of that name and LOD in both games), {n["order"]} paired in order only. The map is the '
            f'sure and single ones: {total} pairs, {len(used)} FH5 materials.',
            f'- Single against sure, for the {agree["materials both saw"]} FH5 materials both saw: the same first FH2 '
            f'material for {agree["materials with the same first FH2 material"]}; '
            f'{agree["single pairs on that material"]} of {agree["their single pairs"]} single '
            f'pairs are on the sure pairs\' first FH2 material (of the sure pairs themselves, {agree["sure pairs on it"]} '
            f'of {agree["sure pairs of those materials"]}). {agree["materials only single pairs saw"]} materials '
            f'({agree["their pairs"]} pairs) were seen by single pairs alone.',
            f'- Usable stand-ins: FH2\'s library has {len(lib2)} materials, {len(templates)} of them templates; a stock '
            f'model uses {len(donors)} with no parameters of its own. {len(first)} of the {len(used)} FH5 materials '
            f'have a usable row, and the first usable row is the FH2 material of {on_first} of the {total} pairs '
            f'({100 * on_first / total:.1f} %).',
            f'- Borrowed rows: {len(borrowed)}, for materials FH5\'s {len(names5)} cars name that have no usable row.',
            '- `lib:` is `media/cars/_library/materials/`; `<car>` is the car\'s own folder. Counts are meshes (every '
            'LOD counts); "cars" is how many cars the pairing was seen in. FH5 merged materials FH2 kept separate '
            '(one plastic where FH2 has a file a gloss), so one FH5 material has several FH2 stand-ins. They are '
            'listed usable first, most meshes first; one that isn\'t usable is in brackets. "first" is the first '
            'one\'s share of the material\'s pairs.', '',
            '| FH5 material | FH2 stand-in(s) | meshes | first | cars |', '|---|---|---|---|---|']
    for p5 in sorted(used, key=lambda k: (-sum(used[k].values()), k)):
        r = ordered[p5]
        tot = sum(k for _, k, _ in r)
        top = '<br>'.join((f'{short(m2)} ({k})' if ok else f'[{short(m2)} ({k})]') for m2, k, ok in r[:4])
        rows.append(f'| {short(p5)} | {top} | {tot} | {100 * r[0][1] // tot} % | {len(cars_for[p5])} |')
    rows += ['', '## Borrowed rows', '', '| FH5 material | FH2 stand-in | borrowed from | model files that name it |',
             '|---|---|---|---|']
    for p5 in sorted(borrowed, key=lambda k: (-named[k], k)):
        rows.append(f'| {short(p5)} | {short(borrowed[p5][0])} | {short(borrowed[p5][1])} | {named[p5]} |')
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write(NL.join(rows) + NL)
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['fh6_material', 'fh2_material', 'meshes', 'cars', 'sure', 'usable', 'from'])
        for p5 in sorted(set(ordered) | set(borrowed)):
            # a borrowed row goes first: its material has no usable row, and the converter would take the first
            # of the others that isn't a template, which no stock MatI can be copied for
            if p5 in borrowed:
                w.writerow([p5, borrowed[p5][0], 0, 0, 0, 1, borrowed[p5][1]])
            for m2, k, ok in ordered.get(p5, []):
                w.writerow([p5, m2, k, len(cars_for[p5]), by_kind['sure'].get(p5, {}).get(m2, 0), int(ok), ''])
    print(f'done: {len(both)} cars; {dict(n)}')
    print(f'single against sure: {dict(agree)}')
    print(f'FH2 library {len(lib2)}, templates {len(templates)}, with a MatI to copy {len(donors)}')
    print(f'{len(used)} FH5 materials paired, {len(first)} with a usable row; first usable row is the pair\'s FH2 material '
          f'for {on_first} of {total} pairs')
    print(f'FH5 materials named by its cars: {len(named)}; {dict(b)}')


if __name__ == '__main__':
    main()
