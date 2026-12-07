import itertools, math, sys
from collections import deque, Counter
def cell_finals(fam,n,t,C):
    st=(0,)*n; seen={st}; q=deque([st]); F=set()
    while q:
        g=q.popleft(); fr=True
        for S in fam:
            if sum(g[p] for p in S)<t:
                h=list(g); w=False
                for p in S:
                    if h[p]<C: h[p]+=1; w=True
                if w:
                    fr=False; h=tuple(h)
                    if h not in seen: seen.add(h); q.append(h)
        if fr: F.add(g)
    return F
def nested_formula(a,b,t,C):
    m=math.ceil(t/a); kS=math.ceil(t/(a+b)); mC=min(C,m)
    xlo=min(C,max(0,math.ceil((t-a*mC)/b))); xhi=max(xlo,min(C,kS))
    return mC,xlo,xhi
cnt=Counter(); bad=[]
# nested pair T subset S, plus e extra ports outside (gain 0)
for a in range(1,4):
  for b in range(1,4):
    for t in range(1,13):
      for C in range(1,14):
        n=a+b+1; T=frozenset(range(a)); S=frozenset(range(a+b))
        F=cell_finals([S,T],n,t,C)
        mC,xlo,xhi=nested_formula(a,b,t,C)
        pred={tuple([mC]*a+[x]*b+[0]) for x in range(xlo,xhi+1)}
        cnt['nested cases']+=1
        if F!=pred: bad.append(('nested',a,b,t,C,sorted(F),sorted(pred))); continue
        # probes: every subset of ports not equal to S or T
        for r in range(1,n+1):
          for P in itertools.combinations(range(n),r):
            P=frozenset(P)
            if P in (S,T): continue
            al=len(P&T); be=len(P&(S-T))
            rev_true=len({sum(f[p] for p in P)>=t for f in F})>1
            rev_pred= al*mC+be*xlo < t <= al*mC+be*xhi
            cnt['nested probes']+=1; cnt[('nested probe reveals',rev_true)]+=1
            if rev_true!=rev_pred: bad.append(('nested probe',a,b,t,C,P))
            # savings of P alone, closed form n(x) and check it is a bijection when be>0 and no capping/early firing
            def sav(f):
                g=list(f); k=0
                while sum(g[p] for p in P)<t and any(g[p]<C for p in P):
                    for p in P: g[p]=min(C,g[p]+1)
                    k+=1
                return k
            sv=len({sav(f) for f in F})>1
            cnt[('nested savings reveals',sv,'probe',rev_true)]+=1
print(dict(cnt)); print('violations',len(bad)); [print(x) for x in bad[:5]]
