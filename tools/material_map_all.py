"""Runs material_map's pairing over every car that's in both games and adds up the results.
usage: material_map_all.py <FH2 cars folder> <FH6 cars folder> <output .md> <output .csv> [<GTD extracted folder>]
Only 'sure' pairs (same geometry in both games) count here. With the GTD folder, the report lists the GTD's
materials first."""
import collections
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import material_map as mm  # noqa: E402

BS = chr(92)
fh2dir, fh6dir, out_md, out_csv = sys.argv[1:5]
gtd = sys.argv[5] if len(sys.argv) > 5 else None
names2 = {f.lower(): f for f in os.listdir(fh2dir) if f.lower().endswith('.zip')}
names6 = {f.lower(): f for f in os.listdir(fh6dir) if f.lower().endswith('.zip')}
both = sorted(set(names2) & set(names6))
sure = collections.defaultdict(collections.Counter)
cars_for = collections.defaultdict(set)
total = 0
for i, n in enumerate(both, 1):
    try:
        a = mm.models(os.path.join(fh2dir, names2[n]))
        b = mm.models(os.path.join(fh6dir, names6[n]))
    except Exception as e:  # a car that can't be read is skipped, and said so
        print(f'[{i}/{len(both)}] {n}: skipped ({e})', flush=True)
        continue
    k = 0
    for part in set(a) & set(b):
        ps, _ = mm.pair_meshes(a[part], b[part])
        for m2, m6, exact in ps:
            if exact:
                sure[m6[2]][m2[2]] += 1
                cars_for[m6[2]].add(n[:-4])
                k += 1
    total += k
    print(f'[{i}/{len(both)}] {n}: {k} sure pairs', flush=True)

gtd_mats = set()
if gtd:
    for d, _, fs in os.walk(os.path.join(gtd, 'Scene')):
        for f in fs:
            if f.endswith('.modelbin'):
                for m in re.findall(rb'[Gg]ame:' + re.escape(BS.encode()) + rb'[ -~]+?\.materialbin',
                                    open(os.path.join(d, f), 'rb').read()):
                    gtd_mats.add(m.decode('latin1').lower().replace(BS, '/'))

short = lambda p: p.replace('game:/media/cars/_library/materials/', 'lib:')
NL = chr(10)
rows = ['# FH6 to FH2 material map, from every car in both games', '',
        f'- Cars in both games: {len(both)}. Sure pairs (same mesh, same geometry in both games): {total}.',
        '- `lib:` is `media/cars/_library/materials/`. Counts are meshes (every LOD counts); "cars" is how many cars '
        'the pairing was seen in. FH6 merged materials FH2 kept separate, so one FH6 material has several FH2 '
        'stand-ins: the first is the usual one.', '']


def table(keys, title):
    rows.extend([f'## {title}', '', '| FH6 material | FH2 stand-in(s), most meshes first | meshes | cars |',
                 '|---|---|---|---|'])
    for m6 in keys:
        c = sure.get(m6, collections.Counter())
        top = '<br>'.join(f'{short(m2)} ({n})' for m2, n in c.most_common(4)) or '**none found**'
        rows.append(f'| {short(m6)} | {top} | {sum(c.values())} | {len(cars_for.get(m6, ()))} |')
    rows.append('')


if gtd_mats:
    table(sorted(gtd_mats, key=lambda k: -sum(sure.get(k, {}).values())), "The GTD's materials")
table(sorted((k for k in sure if k not in gtd_mats), key=lambda k: -sum(sure[k].values())), 'All other FH6 materials')
open(out_md, 'w', encoding='utf-8').write(NL.join(rows) + NL)
with open(out_csv, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['fh6_material', 'fh2_material', 'meshes', 'cars'])
    for m6, c in sorted(sure.items()):
        for m2, n in c.most_common():
            w.writerow([m6, m2, n, len(cars_for[m6])])
print(f'done: {len(both)} cars, {total} sure pairs, {len(sure)} FH6 materials; GTD materials found '
      f'{sum(1 for m in gtd_mats if m in sure)} of {len(gtd_mats)}')
