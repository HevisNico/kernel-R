"""Counts per vinit offset for T1 (or any prefix): python3 t1sum.py t1"""
import sys, glob, os, collections
import nd
pre = sys.argv[1] if len(sys.argv) > 1 else "t1"
tab = collections.defaultdict(list)
for f in sorted(glob.glob(f"runs/{pre}_d*_r*.csv")):
    n = os.path.basename(f)[:-4]; d = int(n.split("_d")[1].split("_")[0])
    tab[d].append(nd.count(n))
for d in sorted(tab):
    c = tab[d]; print(f"{d:+5d} uV: n={len(c):2d}  k=4: {c.count(4):2d}  k=5: {c.count(5):2d}  other: {[x for x in c if x not in (4,5)]}")
