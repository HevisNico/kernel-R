"""T4 analysis (PLAN_T4.md), fixed before any T4 run. python3 t4sum.py [words_file]

Input: either runs/t4s*_r*.csv, or a text file of lines "NAME WORD" (WORD = s/F per pulse) sent by the workers.
A run ENTERS the in-air state if its first fire comes after exactly 4 silent reads (4 writes). Reads after that first
fire are numbered j = 1, 2, ...; the run LANDS at the first silent read; runs that never land are censored at the end.
Hazard h(j) = landed at j / at risk at j. Primary statistic per arm: r = h(1) / h(>=2), h(>=2) pooled over j >= 2,
with a 95 % bootstrap interval over entering runs (10000 resamples, seed 560475).
"""
import glob, os, sys, json
import numpy as np

def words():
    W = {}
    if len(sys.argv) > 1:
        for l in open(sys.argv[1]):
            if l.strip(): n, w = l.split()[:2]; W[n] = w
    for f in glob.glob("runs/t4s*_r*.csv"):
        n = os.path.basename(f)[:-4]
        W[n] = "".join("F" if l.split(",")[2] == "1" else "s" for l in open(f).read().splitlines()[1:])
    return W

def landing(w):
    if w[:4] != "ssss" or len(w) < 5 or w[4] != "F": return None           # not entering
    rest = w[5:]
    for j, c in enumerate(rest, 1):
        if c == "s": return (j, True)
    return (len(rest), False)                                             # censored after len(rest) reads

def stats(L):
    at1 = len(L); l1 = sum(1 for j, ok in L if ok and j == 1)
    at2 = sum((j - 1) for j, ok in L if j >= 2)            # reads at risk with j >= 2
    l2 = sum(1 for j, ok in L if ok and j >= 2)
    h1 = l1 / at1 if at1 else float("nan"); h2 = l2 / at2 if at2 else float("nan")
    return h1, h2, (h1 / h2 if h2 else float("nan")), at1, l1, at2, l2

W = words(); out = {}
rng = np.random.default_rng(560475)
for arm in ("t4s1", "t4s3"):
    names = sorted(n for n in W if n.startswith(arm))
    L = [x for x in (landing(W[n]) for n in names) if x is not None]
    if not L: continue
    h1, h2, r, at1, l1, at2, l2 = stats(L)
    boots = []
    for _ in range(10000):
        s = [L[i] for i in rng.integers(0, len(L), len(L))]; b = stats(s)
        if np.isfinite(b[2]): boots.append(b[2])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    hz = {}
    for j in range(1, 8):
        at = sum(1 for jj, ok in L if jj >= j); ld = sum(1 for jj, ok in L if ok and jj == j)
        if at: hz[j] = [ld, at, round(ld / at, 3)]
    verdict = ("inconclusive (fewer than 40 entering runs)" if len(L) < 40 else
               "constant hazard refuted" if lo > 1 else "open (interval contains 1)" if lo <= 1 <= hi else
               "hazard rises after the first read")
    out[arm] = dict(runs=len(names), entering=len(L), verdict=verdict, h1=h1, h_ge2=h2, ratio=r, ratio95=[float(lo), float(hi)],
                    pooled=(l1 + l2) / (at1 + at2), hazard_by_j=hz, censored=sum(1 for j, ok in L if not ok))
    print(arm, json.dumps(out[arm]))
json.dump(out, open("T4.json", "w"), indent=1)
