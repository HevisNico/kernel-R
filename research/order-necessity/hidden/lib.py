"""Hidden-memory toolkit on top of closure.py (imported by path, unmodified)."""
import os, importlib.util, itertools, random
from collections import deque
_spec = importlib.util.spec_from_file_location("closure", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "closure.py"))
closure = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(closure)
make_net, step, reachable_finals = closure.make_net, closure.step, closure.reachable_finals

def offs_of(cells):
    o=[];i=0
    for p,_ in cells: o.append(i); i+=len(p)
    return o

def run(cells, g, L, C, dead=frozenset(), deadcells=frozenset(), learn=True):
    """One presentation with damage. dead = global port indices with gain forced 0 and frozen;
    deadcells never fire (and never learn). Returns (g', wrote, fired, pulsed sets)."""
    g=list(g); fired=[]; wrote=False; offs=offs_of(cells); pulsed=[]
    for c,(ports,theta) in enumerate(cells):
        o=offs[c]
        pul=[k for k,(t,i) in enumerate(ports) if ((t=="x" and i in L) or (t=="c" and fired[i])) and (o+k) not in dead]
        pulsed.append(frozenset(pul))
        if c in deadcells or not pul: fired.append(0); continue
        s=sum(g[o+k] for k in pul)
        if s>=theta: fired.append(1)
        else:
            fired.append(0)
            if learn:
                for k in pul:
                    if g[o+k]<C: g[o+k]+=1; wrote=True
    return tuple(g), wrote, tuple(fired), pulsed

def fire(cells,g,L,C=4,dead=frozenset(),deadcells=frozenset()):
    return run(cells,g,L,C,dead,deadcells,learn=False)[2]

def explore(cells, lessons, C=4, start=None, limit=200000):
    n=sum(len(p) for p,_ in cells)
    st=start if start is not None else (0,)*n
    seen={st}; q=deque([st]); finals=set()
    while q:
        s=q.popleft(); fr=True
        for L in lessons:
            t,w,_,_=run(cells,s,L,C)
            if w:
                fr=False
                if t not in seen:
                    seen.add(t); q.append(t)
                    if len(seen)>limit: return None, None
        if fr: finals.add(s)
    return finals, seen

def predicted_behaviour(cells, L, C):
    """Closed form: B_c(L)=1 iff P_c(L)!=0 and |P_c(L)|*C>=theta_c, P_c from upstream B."""
    fired=[]
    for c,(ports,theta) in enumerate(cells):
        P=[k for k,(t,i) in enumerate(ports) if (t=="x" and i in L) or (t=="c" and fired[i])]
        fired.append(1 if P and len(P)*C>=theta else 0)
    return tuple(fired)

def is_frozen(cells,g,lessons,C):
    return all(not run(cells,g,L,C)[1] for L in lessons)

def subsets(n_ext):
    return [frozenset(s) for r in range(1,n_ext+1) for s in itertools.combinations(range(n_ext),r)]

def competition_cells(cells, lessons, seen):
    """Exact competition (over reachable states, transients incl.)."""
    occ=[set() for _ in cells]
    for g in seen:
        for L in lessons:
            for c,S in enumerate(run(cells,g,L,4,learn=False)[3]):
                if S: occ[c].add(S)
    comp=set()
    for c in range(len(cells)):
        if any(A!=B and A&B for A,B in itertools.combinations(occ[c],2)): comp.add(c)
    return comp, occ

def gen(rng, n_ext=None, n_cells=None, max_in=3, thetas=(0.5,1.5,2.5)):
    n_ext=n_ext or rng.choice([2,3]); n_cells=n_cells or rng.choice([1,2,3,4])
    cells=[]
    for c in range(n_cells):
        srcs=[("x",i) for i in range(n_ext)]+[("c",j) for j in range(c)]
        k=rng.randint(1,min(max_in,len(srcs)))
        cells.append((rng.sample(srcs,k),rng.choice(thetas)))
    return n_ext, cells
