"""A-priori (wiring+curriculum only) quantities."""
import itertools, math
from lib import *

def pulsable(cells, L, C):
    """Final pulsed sets P_c(L) and behaviour B_c(L) (closed form)."""
    fired=[]; P=[]
    for c,(ports,theta) in enumerate(cells):
        S=frozenset(k for k,(t,i) in enumerate(ports) if (t=="x" and i in L) or (t=="c" and fired[i]))
        P.append(S); fired.append(1 if S and len(S)*C>=theta else 0)
    return P, fired

def structural_competition(cells, K, C):
    """Sound over-approx of competition: transient pulsed sets of c under L lie between
    min = external part and max = P_c(L) (final); every chain member contains the external part.
    Competition possible at c if (a) some lesson has min != max with min nonempty or |max - min|>=2,
    or (b) two lessons have intersecting distinct max sets ... use conservative: any two distinct candidate
    sets from the intervals that intersect."""
    comp=set()
    for c,(ports,theta) in enumerate(cells):
        cands=set()
        for L in K:
            P,_=pulsable(cells,L,C); mx=P[c]
            mn=frozenset(k for k in mx if ports[k][0]=="x")
            up=[k for k in mx if ports[k][0]=="c"]
            for r in range(len(up)+1):
                for extra in itertools.combinations(up,r):
                    S=mn|frozenset(extra)
                    if S: cands.add(S)
        if any(A!=B and A&B for A,B in itertools.combinations(cands,2)): comp.add(c)
    return comp

def fixed_gains(cells, K, C, comp):
    """Gains at non-competition cells: min(C, ceil(theta/|S|)) on final pulsed sets, else 0. None = unknown."""
    offs=offs_of(cells); n=sum(len(p) for p,_ in cells); g=[None]*n
    for c,(ports,theta) in enumerate(cells):
        if c in comp: continue
        for k in range(len(ports)): g[offs[c]+k]=0
        for L in K:
            P,_=pulsable(cells,L,C)
            for k in P[c]: g[offs[c]+k]=min(C, math.ceil(theta/len(P[c])))
    return g

def three_valued(cells, L, lo, hi, C, firingsets, dead=frozenset(), deadcells=frozenset()):
    """Return per-cell 0/1/None (None = maybe). firingsets[c] = curriculum final pulsed sets of c that fire
    (sum >= theta at every final); dead ports excluded."""
    offs=offs_of(cells); out=[]
    for c,(ports,theta) in enumerate(cells):
        o=offs[c]; SP=[];MP=[]
        for k,(t,i) in enumerate(ports):
            if o+k in dead: continue
            if t=="x":
                if i in L: SP.append(k)
            else:
                if out[i]==1: SP.append(k)
                elif out[i] is None: MP.append(k)
        if c in deadcells or (not SP and not MP): out.append(0); continue
        sp=frozenset(SP)
        if SP and (sum(lo[o+k] for k in SP)>=theta or any(S<=sp for S in firingsets[c])):
            out.append(1); continue
        if sum(hi[o+k] for k in SP+MP)<theta or len(SP+MP)==0: out.append(0); continue
        out.append(None)
    return tuple(out)

def firing_sets(cells,K,C,dead=frozenset()):
    """Curriculum final pulsed sets that fire at every final and contain no dead port."""
    offs=offs_of(cells); fs=[set() for _ in cells]
    for L in K:
        P,B=pulsable(cells,L,C)
        for c in range(len(cells)):
            if B[c] and not any(offs[c]+k in dead for k in P[c]): fs[c].add(P[c])
    return fs
