import itertools, random
from collections import deque
def build(nv,cls):
    L=lambda v:('x',abs(v)-1,1 if v>0 else 0)
    cells=[('tgt',[('l','h'),('l','go')],0.5),('rel',[('l','go')],0.5)]
    for j,c in enumerate(cls): cells.append((f'c{j}',[('l',L(v)) for v in c]+[('c','rel')],0.5))
    for i in range(nv):
        cells.append((f'd{i}',[('l',('x',i,1)),('l',('x',i,0))],1.5))
        cells.append((f'k{i}',[('l','h'),('c',f'd{i}')],0.5))
    return cells
def step(cells,g,les,C=1):
    g=dict(g); f={}; w=False
    for nm,ps,th in cells:
        pul=[i for i,(t,s) in enumerate(ps) if (t=='l' and s in les) or (t=='c' and f.get(s))]
        if not pul: f[nm]=0; continue
        if sum(g[(nm,i)] for i in pul)>=th: f[nm]=1
        else:
            f[nm]=0
            for i in pul:
                if g[(nm,i)]<C: g[(nm,i)]+=1; w=True
    return g,w
key=lambda g: tuple(sorted(g.items()))
def finals(cells,K):
    z={(n,i):0 for n,p,_ in cells for i in range(len(p))}
    seen={key(z)}; q=deque([z]); F=[]
    while q:
        g=q.popleft(); fr=True
        for L in K:
            g2,w=step(cells,g,L)
            if w:
                fr=False
                if key(g2) not in seen: seen.add(key(g2)); q.append(g2)
        if fr: F.append(g)
    return F
def sat(nv,cls): return any(all(any((v>0)==a[abs(v)-1] for v in c) for c in cls) for a in itertools.product([0,1],repeat=nv))
r=random.Random(3); st={}; bad=0; badf=0
for t in range(400):
    nv=r.choice([2,3,4]); m=r.randint(1,7); cls=[]
    for _ in range(m):
        vs=r.sample(range(1,nv+1),min(3,nv)); cls.append([v if r.random()<.5 else -v for v in vs])
    cells=build(nv,cls); lits=[('x',i,s) for i in range(nv) for s in (0,1)]
    A=frozenset(['h']+lits); B=A|{'go'}
    F=finals(cells,[A,B])
    z={(n,i):0 for n,p,_ in cells for i in range(len(p))}
    X=z
    for L in [A,B,A,B,A,B]: X,_=step(cells,X,L)
    Y=z
    for L in [B,A,B,A,B,A]: Y,_=step(cells,Y,L)
    d=[q for q in X if X[q]!=Y[q]]
    if len(F)!=2 or d!=[('tgt',1)]: badf+=1; continue
    lines=lits+['h','go']
    reach=False
    for rr in range(1,len(lines)+1):
        for S in itertools.combinations(lines,rr):
            g2,w=step(cells,X,frozenset(S))
            if g2==Y: reach=True; break
        if reach: break
    s=sat(nv,cls); st[(s,reach)]=st.get((s,reach),0)+1; bad+= s!=reach
print(st,"mismatch",bad,"bad-finals",badf)
