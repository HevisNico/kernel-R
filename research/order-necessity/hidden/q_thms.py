"""T-inert: from any final of K, old lessons never write again (any added lessons).
   T-readout: damage (kill all other ports of c) + repeated curriculum lesson pulsing p's source: number of
   presentations in which c writes = min(C,t_c)-g_p ... checked as: count of c-writes = (min(C,t_c) - g_p) when c silent.
   Completeness of that readout; single-cell: damage==probe, singleton savings complete."""
import sys, random, itertools, math
sys.path.insert(0,'.'); from lib import *; from static import *
from collections import Counter
seed=int(sys.argv[1]); N=int(sys.argv[2]); C=int(sys.argv[3])
rng=random.Random(seed); cnt=Counter(); bad=[]
def relearn_all(cells,f,lessons,C):
    memo={}
    def go(g):
        if g in memo: return memo[g]
        lens=set(); fins=set(); fr=True
        for L in lessons:
            h,w,_,_=run(cells,g,L,C)
            if w: fr=False; l2,f2=go(h); lens|={x+1 for x in l2}; fins|=f2
        if fr: lens={0}; fins={g}
        memo[g]=(frozenset(lens),frozenset(fins)); return memo[g]
    return go(f)
for trial in range(N):
    n_ext,cells=gen(rng,n_ext=rng.choice([2,3]),n_cells=rng.choice([1,2,3,4]),thetas=(0.5,1.5,2.5,3.5))
    alls=subsets(n_ext); K=rng.sample(alls,rng.randint(1,len(alls)))
    F,seen=explore(cells,K,C,limit=50000)
    if F is None: continue
    F=sorted(F); offs=offs_of(cells); n=len(F[0]); Kset=set(K)
    untrained=[L for L in alls if L not in Kset]
    # T-inert: from each final, explore with K + up to 2 new lessons; old lessons must never write in any reachable state
    for extra in [ [L] for L in untrained ] + [list(p) for p in itertools.combinations(untrained,2)][:3]:
        for f in F[:4]:
            _,st=explore(cells,K+extra,C,start=f,limit=20000)
            if st is None: continue
            for g in st:
                for L in K:
                    if run(cells,g,L,C)[1]: bad.append(('old lesson rewrites',cells,K,extra,f,g,L))
            cnt['inert states checked']+=len(st)
        if len(extra)==1:
            for f in F[:4]:
                lens,fins=relearn_all(cells,f,K+extra,C)
                cnt[('relearn deterministic',len(lens)==1 and len(fins)==1)]+=1
    # T-readout
    cellof=[c for c,(ps,_) in enumerate(cells) for _ in ps]
    sig={}
    ok=True
    for f in F:
        s=[]
        for p in range(n):
            c=cellof[p]; k=p-offs[c]; tp,i=cells[c][0][k]; theta=cells[c][1]; tc=math.ceil(theta)
            # lesson that activates p's source at the finals
            Ls=[L for L in K if (tp=='x' and i in L) or (tp=='c' and predicted_behaviour(cells,L,C)[i])]
            if not Ls:
                if f[p]!=0: bad.append(('unpulsable port nonzero',cells,K,p))
                s.append(None); continue
            L=Ls[0]; dead=frozenset(offs[c]+j for j in range(len(cells[c][0])) if j!=k)
            g=f; m=0
            for _ in range(50):
                h,w,fv,_=run(cells,g,L,C,dead)
                if h[offs[c]:offs[c]+len(cells[c][0])]!=g[offs[c]:offs[c]+len(cells[c][0])]: m+=1
                g=h
            if m!=min(C,tc)-f[p]: bad.append(('readout formula',cells,K,f,p,m)); ok=False
            s.append(m)
        sig[f]=tuple(s)
    cnt[('readout complete',len(set(sig.values()))==len(F))]+=1
    # single-cell: damage == probe of S\D, singleton savings complete
    if len(cells)==1 and len(F)>1:
        cnt['single multi']+=1
print(seed,'C',C,dict(cnt)); print('violations',len(bad)); [print(b) for b in bad[:4]]
