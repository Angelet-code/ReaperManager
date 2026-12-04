"""activate.py TRACK INDEX "name fragment" [...triples] : switch the active take of an item, then save."""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
from ed import *
import ed
a = sys.argv[1:]
for tr, idx, frag in zip(a[0::3], a[1::3], a[2::3]):
    header, takes = parse(dump(tr, int(idx)))
    hit = [t for t in takes if frag in tname(t)]
    if len(hit) != 1: raise SystemExit(f'{tr}: {len(hit)} tomas con «{frag}»')
    for t in takes: t['sel'] = t is hit[0]
    p = ed.TMP + '/set.txt'; open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='\n').write(build(header, takes))
    send({'type': 'item_chunk_set', 'track': tr, 'index': int(idx), 'file': p})
    print(f"{tr}: activa «{tname(hit[0])}»")
save(); print('guardado')
