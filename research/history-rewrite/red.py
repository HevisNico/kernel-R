import itertools, random, sys
from collections import deque
C=1
def build(nv, clauses):
    # lines: ('x',i,s) s=1 pos, 0 neg ; 'h'
    L=lambda i,s: ('x',i,s)
    cells=[]  # (name, ports[(kind,src)], theta)
    cells.append(('r1',[('l','h')],0.5))
    cells.append(('r2',[('c','r1')],0.5))
    for j,cl in enumerate(clauses):
        cells.append((f'or{j}',[('l',L(abs(v)-1,1 if v>0 else 0)) for v in cl],0.5))
    cells.append(('cov',[('c',f'or{j}') for j in range(len(clauses))],len(clauses)-0.5))
    for i in range(nv):
        cells.append((f'ct{i}',[('l',L(i,1)),('l',L(i,0))],1.5))
        cells.append((f'w{i}',[('l','h'),('c',f'ct{i}')],0.5))
    cells.append(('tgt',[('c','r2'),('c','cov')],0.5))
    return cells
def step(cells,g,les):
    g=dict(g); fired={}; wrote=False
    for name,ports,th in cells:
        pul=[k for k,(t,s) in enumerate(ports) if (t=='l' and s in les) or (t=='c' and fired.get(s))]
        if not pul: fired[name]=0; continue
        if sum(g[(name,k)] for k in pul)>=th: fired[name]=1
        else:
            fired[name]=0
            for k in pul:
                if g[(name,k)]<C: g[(name,k)]+=1; wrote=True
    return g,wrote
def key(g): return tuple(sorted(g.items()))
def run(cells,g,seq):
    for les in seq: g,_=step(cells,g,les)
    return g
def freeze(cells,g,K):
    while True:
        ch=False
        for les in K:
            g2,w=step(cells,g,les)
            if w: g=g2; ch=True
        if not ch: return g
def is_final(cells,g,K): return all(not step(cells,g,les)[1] for les in K)
def sat(nv,clauses):
    return any(all(any((v>0)==a[abs(v)-1] for v in cl) for cl in clauses) for a in itertools.product([0,1],repeat=nv))
def check(nv,clauses,adv_h=False):
    cells=build(nv,clauses)
    lits=[('x',i,s) for i in range(nv) for s in (0,1)]
    H=frozenset(['h']); U=frozenset(['h']+lits); K=[H,U]
    z={(n,k):0 for n,p,_ in cells for k in range(len(p))}
    X=freeze(cells,run(cells,z,[H,H,H]),K)
    Y=freeze(cells,run(cells,z,[U,U,U]),K)
    assert is_final(cells,X,K) and is_final(cells,Y,K)
    diff=[k for k in X if X[k]!=Y[k]]
    ctrl=lits+(['h'] if adv_h else [])
    A=[frozenset(s) for r in range(1,len(ctrl)+1) for s in itertools.combinations(ctrl,r)]
    seen={key(X)}; q=deque([X]); reach=False
    while q:
        g=q.popleft()
        if g==Y: reach=True; break
        for les in A:
            g2,w=step(cells,g,les)
            if w and all(g2[k]<=Y[k] for k in g2) and key(g2) not in seen:
                seen.add(key(g2)); q.append(g2)
    return diff, reach, sat(nv,clauses)
r=random.Random(int(sys.argv[1]) if len(sys.argv)>1 else 1)
stats={}; bad=0; diffs=set()
for t in range(300):
    nv=r.choice([2,3]); m=r.randint(1,5)
    clauses=[]
    for _ in range(m):
        vs=r.sample(range(1,nv+1),r.randint(1,min(3,nv)))
        clauses.append([v if r.random()<.5 else -v for v in vs])
    for advh in (False,True):
        d,re,s=check(nv,clauses,advh)
        diffs.add(tuple(d)); stats[(s,re,advh)]=stats.get((s,re,advh),0)+1
        if re!=s: bad+=1
print("diff sets:",diffs)
print(stats,"mismatches:",bad)
