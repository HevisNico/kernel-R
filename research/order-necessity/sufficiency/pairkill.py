from pair import pair_finals
bad=0; tot=0; nonu=0
for c in range(1,6):
  for s in range(c+1,10):
    for tau in range(c+1,10):
      for t in range(1,50):
        D=[(x,y) for x in range(t+1) for y in range(t+1) if s*x+c*y<t and c*x+tau*y<t]
        kill=any(c*(x+1)+tau*y>=t or s*x+c*(y+1)>=t for x,y in D)
        u=len(pair_finals(s,tau,c,t))==1
        tot+=1; nonu+= not u
        if u==kill: bad+=1
print("pair cases",tot,"nonunique",nonu,"mismatches kill-criterion",bad)
