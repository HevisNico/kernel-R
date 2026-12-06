import sys, random, itertools
sys.path.insert(0,'.'); from lib import *
from collections import Counter
seed=int(sys.argv[1]); N=int(sys.argv[2])
rng=random.Random(seed); cnt=Counter(); bad=[]
for trial in range(N):
    C=rng.choice([1,2,3,4])
    n_ext,cells=gen(rng,n_cells=rng.choice([1,2,3,4]),thetas=(0.5,1.5,2.5,3.5,4.5,6.5))
    alls=subsets(n_ext); K=rng.sample(alls,rng.randint(1,len(alls)))
    F,seen=explore(cells,K,C)
    if F is None: cnt['skip']+=1; continue
    capok=all(predicted_behaviour(cells,L,10**9)==predicted_behaviour(cells,L,C) for L in K)  # |P|C>=theta wherever pulsed
    # stronger: compare with literal condition
    cnt[('capcond',capok)]+=1
    pred={L:predicted_behaviour(cells,L,C) for L in K}
    for f in F:
        for L in K:
            fv=fire(cells,f,L,C)
            if fv!=pred[L]: bad.append(('reach',cells,K,C,f,L)); 
    # pulsed sets identical across finals
    ps={tuple(tuple(run(cells,f,L,C,learn=False)[3]) for L in K) for f in F}
    cnt[('pulsed_sets_equal',len(ps)==1)]+=1
    cnt[('nF>1',len(F)>1, 'capok',capok)]+=1
    # all frozen states (not just reachable) when small
    n=sum(len(p) for p,_ in cells)
    if (C+1)**n<=20000:
        nfro=0
        for g in itertools.product(range(C+1),repeat=n):
            if is_frozen(cells,g,K,C):
                nfro+=1
                for L in K:
                    if fire(cells,g,L,C)!=pred[L]: bad.append(('frozen',cells,K,C,g,L))
        cnt['frozen_states_checked']+=nfro; cnt['nets_allfrozen']+=1
print(seed,dict(cnt)); print('violations',len(bad)); 
for b in bad[:5]: print(b)
