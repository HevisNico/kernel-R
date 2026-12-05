import sys, random
sys.path.insert(0,'.'); from lib import *; from static import *
from collections import Counter
seed=int(sys.argv[1]); N=int(sys.argv[2]); C=int(sys.argv[3]) if len(sys.argv)>3 else 4
rng=random.Random(seed); cnt=Counter(); bad=[]
for trial in range(N):
    n_ext,cells=gen(rng,n_ext=rng.choice([2,3,4]),n_cells=rng.choice([1,2,3,4]))
    alls=subsets(n_ext); K=rng.sample(alls,rng.randint(1,len(alls)))
    F,seen=explore(cells,K,C)
    if F is None: cnt['skip']+=1; continue
    comp,occ=competition_cells(cells,K,seen)
    scomp=structural_competition(cells,K,C)
    if not comp<=scomp: bad.append(('structcomp unsound',cells,K))
    offs=offs_of(cells); F=sorted(F)
    var={p for p in range(len(F[0])) if len({f[p] for f in F})>1}
    cellof=[c for c,(ps,_) in enumerate(cells) for _ in ps]
    if any(cellof[p] not in comp for p in var): bad.append(('var port outside competition',cells,K))
    # static fixed gains must match finals
    fg=fixed_gains(cells,K,C,scomp)
    for p,v in enumerate(fg):
        if v is not None and any(f[p]!=v for f in F): bad.append(('fixed gain wrong',cells,K,p))
    if len(F)==1: cnt['unique']+=1; continue
    cnt['multi']+=1
    lo=[min(f[p] for f in F) for p in range(len(F[0]))]; hi=[max(f[p] for f in F) for p in range(len(F[0]))]
    tmax=[min(C,math.ceil(cells[cellof[p]][1])) for p in range(len(F[0]))]
    slo=[v if v is not None else 0 for v in fg]; shi=[v if v is not None else tmax[p] for p,v in enumerate(fg)]
    fs=firing_sets(cells,K,C)
    Kset=set(K); nrev=0
    for L in alls:
        if L in Kset: continue
        cnt['probes']+=1
        beh={fire(cells,f,L,C) for f in F}; rev=len(beh)>1
        orev=len({b[-1] for b in beh})>1
        cnt[('probe reveals',rev)]+=1; cnt[('probe reveals at output',orev)]+=1
        for name,(a,b) in (('interval',(lo,hi)),('static',(slo,shi))):
            tv=three_valued(cells,L,a,b,C,fs)
            pred_never=None not in tv
            if pred_never and rev: bad.append((name+' unsound',cells,K,L))
            cnt[(name,'predict never',pred_never,'reveals',rev)]+=1
        nrev+=rev
    cnt[('net has a revealing probe',nrev>0)]+=1
    # untrained-vs-trained: are trained lessons ever revealing? (should not)
print(seed,'C',C); 
for k,v in sorted(cnt.items(),key=str): print(' ',k,v)
print('violations',len(bad)); [print(b) for b in bad[:5]]
