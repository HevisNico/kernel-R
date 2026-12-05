import sys, random, itertools
sys.path.insert(0,'.'); from lib import *; from static import *
from collections import Counter
from functools import lru_cache
seed=int(sys.argv[1]); N=int(sys.argv[2]); C=int(sys.argv[3]) if len(sys.argv)>3 else 4
rng=random.Random(seed); cnt=Counter(); bad=[]; ex={}

def savings(cells,f,L,C,dead=frozenset(),deadcells=frozenset()):
    g=f; n=0
    while True:
        h,w,_,_=run(cells,g,L,C,dead,deadcells)
        if not w: return n,g
        g=h; n+=1

def relearn(cells,f,lessons,C):
    """set of write-counts over all orders to freeze, and set of finals. writes increase sum(g): DAG."""
    memo={}
    def go(g):
        if g in memo: return memo[g]
        lens=set(); fins=set(); fr=True
        for L in lessons:
            h,w,_,_=run(cells,g,L,C)
            if w:
                fr=False; l2,f2=go(h); lens|={x+1 for x in l2}; fins|=f2
        if fr: lens={0}; fins={g}
        memo[g]=(frozenset(lens),frozenset(fins)); return memo[g]
    return go(f)

def classes(F,sig):
    d={}
    for f in F: d.setdefault(sig[f],[]).append(f)
    return len(d)

for trial in range(N):
    n_ext,cells=gen(rng,n_ext=rng.choice([2,3]),n_cells=rng.choice([1,2,3,4]))
    alls=subsets(n_ext); K=rng.sample(alls,rng.randint(1,len(alls)))
    F,seen=explore(cells,K,C,limit=50000)
    if F is None: cnt['skip']+=1; continue
    if len(F)==1: cnt['unique']+=1; continue
    cnt['multi']+=1; F=sorted(F); n=len(F[0]); Kset=set(K)
    cellof=[c for c,(ps,_) in enumerate(cells) for _ in ps]
    untrained=[L for L in alls if L not in Kset]
    # --- probes
    psig={f:tuple(fire(cells,f,L,C) for L in untrained) for f in F}
    # --- damage: single ports, port pairs, single cells; test on curriculum K (habit) and on all lessons
    damages=[('p',frozenset([p])) for p in range(n)]+[('p',frozenset(pq)) for pq in itertools.combinations(range(n),2)]+[('c',frozenset([c])) for c in range(len(cells))]
    def dfire(f,D,L):
        kind,s=D
        return fire(cells,f,L,C,dead=s if kind=='p' else frozenset(),deadcells=s if kind=='c' else frozenset())
    for D in damages:
        beh={tuple(dfire(f,D,L) for L in K) for f in F}
        r=len(beh)>1; cnt[('damage',D[0],len(D[1]),'reveals on curriculum',r)]+=1
        if D[0]=='c':
            # cell kill == killing all its out-ports (for other cells' behaviour)
            outp=frozenset(o for o,cl in enumerate(cellof) if cells[cl][0][o-offs_of(cells)[cl]]==("c",next(iter(D[1]))))
            for f in F:
                for L in alls:
                    a=list(dfire(f,D,L)); b=list(dfire(f,('p',outp),L)); c0=next(iter(D[1])); a[c0]=b[c0]=0
                    if a!=b: bad.append(('cellkill!=portkill',cells,K))
        # single-port damage at a cell = probe? record whether damage reveals while no untrained probe reveals
    dsig={f:tuple(dfire(f,D,L) for D in damages for L in K) for f in F}
    # static prediction of damage revelation (three-valued with dead ports)
    lo=[min(f[p] for f in F) for p in range(n)]; hi=[max(f[p] for f in F) for p in range(n)]
    for D in damages:
        if D[0]!='p': continue
        fs=firing_sets(cells,K,C,dead=D[1])
        rev=len({tuple(dfire(f,D,L) for L in K) for f in F})>1
        pn=all(None not in three_valued(cells,L,lo,hi,C,fs,dead=D[1]) for L in K)
        if pn and rev: bad.append(('damage interval unsound',cells,K,D))
        cnt[('damage interval predict never',pn,'reveals',rev)]+=1
    # --- savings (new lesson alone, deterministic)
    ssig={}; 
    for f in F:
        ssig[f]=tuple(savings(cells,f,L,C)[0] for L in untrained)
    for j,L in enumerate(untrained):
        vals={ssig[f][j] for f in F}; prev={psig[f][j] for f in F}
        cnt[('savings reveals',len(vals)>1,'probe reveals',len(prev)>1)]+=1
    # --- full relearning K+{L'}
    for L in untrained:
        res={f:relearn(cells,f,K+[L],C) for f in F}
        lens={res[f][0] for f in F}; fins={res[f][1] for f in F}
        disjoint=any(not (res[a][0]&res[b][0]) for a,b in itertools.combinations(F,2))
        cnt[('relearn count-sets differ',len(lens)>1)]+=1
        cnt[('relearn some pair disjoint counts',disjoint)]+=1
        cnt[('relearn new-final sets differ',len(fins)>1)]+=1
        # memory erased? all f lead to the same unique new final
        allf=set().union(*fins); cnt[('relearn erases (single common new final)',len(allf)==1)]+=1
        # behaviour of new finals on K+{L} constant
        bset={tuple(fire(cells,g,M,C) for M in K+[L]) for g in allf}
        if len(bset)>1: bad.append(('post-relearn behaviour differs',cells,K,L))
        # does L' alone write at some final? if never, relearning = identity
        if all(not run(cells,f,L,C)[1] for f in F) and len(lens)>1: bad.append(('nonwriting L reveals?',cells,K,L))
    # --- completeness
    nF=len(F)
    cnt['finals total']+=nF
    cnt['classes probe']+=classes(F,psig)
    cnt['classes damage(curriculum)']+=classes(F,dsig)
    cnt['classes probe+damage']+=classes(F,{f:(psig[f],dsig[f]) for f in F})
    cnt['classes savings']+=classes(F,ssig)
    allsig={f:(psig[f],dsig[f],ssig[f]) for f in F}
    cnt['classes all']+=classes(F,allsig)
    cnt[('savings complete',classes(F,ssig)==nF)]+=1
    cnt[('probe complete',classes(F,psig)==nF)]+=1
    cnt[('probe+damage complete',classes(F,{f:(psig[f],dsig[f]) for f in F})==nF)]+=1
    cnt[('all complete',classes(F,allsig)==nF)]+=1
    if classes(F,allsig)<nF and 'incomplete' not in ex: ex['incomplete']=(cells,K,F)
    if classes(F,ssig)<nF and 'sav_incomplete' not in ex: ex['sav_incomplete']=(cells,K,F)
print(seed,'C',C)
for k,v in sorted(cnt.items(),key=str): print(' ',k,v)
print('violations',len(bad)); [print(b) for b in bad[:5]]
for k,v in ex.items(): print(k,v)
