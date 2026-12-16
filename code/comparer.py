import csv, sys
from collections import defaultdict
def lire(e): return list(csv.DictReader(open(f'resultats_{e}.csv', encoding='utf-8-sig'), delimiter=';'))
def ok(l): return int(l['verdict']) if l['verdict'].strip() in ('0', '1') else int(l['bon_outil']) * int(l['element_ok'])
def taux(L):
    g = defaultdict(list)
    for l in L: g[l['id']].append(ok(l))
    return {k: sum(v) / len(v) for k, v in g.items()}
A = lire(sys.argv[1]); B = lire(sys.argv[2]) if len(sys.argv) > 2 else A
ta, tb = taux(A), taux(B)
for i in sorted(set(ta) & set(tb), key=int):
    print(i, f'{ta[i]:.0%} -> {tb[i]:.0%}', '<- recule' if tb[i] < ta[i] else '')
print('Score avant', f'{sum(ta.values()) / len(ta):.0%}', '| après', f'{sum(tb.values()) / len(tb):.0%}')
