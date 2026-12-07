import itertools, sys
from collections import deque
def build(n,edges,k):
    cells=[('tgt',[('l',v) for v in range(n)]+[('l','go')],k+0.5),('rel',[('l','go')],0.5)]
    for (u,v) in edges: cells.append((f'w{u}{v}',[('l',u),('l',v),('c','rel')],0.5))
    return cells
def step(cells,g,les,C):
    g=dict(g); f={}; w=False
    for name,ports,th in cells:
        pul=[i for i,(t,s) in enumerate(ports) if (t=='l' and s in les) or (t=='c' and f.get(s))]
        if not pul: f[name]=0; continue
        if sum(g[(name,i)] for i in pul)>=th: f[name]=1
        else:
            f[name]=0
            for i in pul:
                if g[(name,i)]<C: g[(name,i)]+=1; w=True
    return g,w
def finals(cells,K,C):
    z={(nm,i):0 for nm,p,_ in cells for i in range(len(p))}
    key=lambda g: tuple(sorted(g.items()))
    seen={key(z)}; q=deque([z]); F=[]
    while q:
        g=q.popleft(); fr=True
        for L in K:
            g2,w=step(cells,g,L,C)
            if w:
                fr=False
                if key(g2) not in seen: seen.add(key(g2)); q.append(g2)
        if fr: F.append(g)
    return F
def vc(n,edges,k): return any(len(S)<=k and all(u in S or v in S for u,v in edges) for r in range(n+1) for S in map(set,itertools.combinations(range(n),r)))
def test(C):
    stats={}; bad=0; badfin=0
    for n in range(2,6):
        allE=list(itertools.combinations(range(n),2))
        for m in range(len(allE)+1):
          for edges in itertools.combinations(allE,m):
            if len(edges)==0: continue
            for k in range(n):
                cells=build(n,edges,k)
                A=frozenset(range(n)); B=A|{'go'}
                F=finals(cells,[A,B],C)
                # identify X (A first) and Y (B first)
                X=Y=None
                g={(nm,i):0 for nm,p,_ in cells for i in range(len(p))}
                gx=g
                for L in [A,B,A,B,A,B]: gx,_=step(cells,gx,L,C)
                gy=g
                for L in [B,A,B,A,B,A]: gy,_=step(cells,gy,L,C)
                X,Y=gx,gy
                diff=[q for q in X if X[q]!=Y[q]]
                if len(F)!=2 or len(diff)!=1: badfin+=1; continue
                lines=list(range(n))+['go']
                reads=[frozenset(s) for r in range(1,len(lines)+1) for s in itertools.combinations(lines,r)]
                key=lambda g: tuple(sorted(g.items()))
                seen={key(X)}; q=deque([X]); ok=False
                while q:
                    g=q.popleft()
                    if g==Y: ok=True; break
                    for L in reads:
                        g2,w=step(cells,g,L,C)
                        if w and all(g2[p]<=Y[p] for p in g2) and key(g2) not in seen: seen.add(key(g2)); q.append(g2)
                t=vc(n,edges,k); stats[(t,ok)]=stats.get((t,ok),0)+1
                if t!=ok: bad+=1
    print("cap",C,stats,"mismatch",bad,"not-two-finals-one-bit",badfin)
test(1)
