import sys
from collections import deque
def pair_finals(s,tau,c,t):
    seen={(0,0)}; q=deque([(0,0)]); F=set()
    while q:
        x,y=q.popleft(); fr=True
        if s*x+c*y<t:
            fr=False; n=(x+1,y)
            if n not in seen: seen.add(n); q.append(n)
        if c*x+tau*y<t:
            fr=False; n=(x,y+1)
            if n not in seen: seen.add(n); q.append(n)
        if fr: F.add((x,y))
    return F
if __name__=="__main__":
    for c in range(1,5):
      for s in range(c+1,9):
        for tau in range(s,9):
          us=[t for t in range(1,40) if len(pair_finals(s,tau,c,t))==1]
          print(f"c={c} s={s} tau={tau} unique t: {us}")
