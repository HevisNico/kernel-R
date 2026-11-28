import json,sys
rec=json.load(open(sys.argv[1]))
lessons=[s for s in rec["slots"] if s["kind"]=="lesson"]
sl=lessons[2]; T=sl["T"]
print("status",rec["status"],"slot2 T",T)
for r in sl["reads"]:
    c=f"c{r['layer']}_{r['index']}"
    if c not in ("c1_0","c1_1"): continue
    arr=r["arrivals"]; two=all(a is not None for a in arr); lat=r["latch"]
    sym="F" if lat is not None else "s"
    if two and lat is not None:
        m=(2400+20000)-(lat-T); print(c,"arrivals",[a-T for a in arr],"latch_ns",lat-T,"symbol F","m_cal_ns",m)
    else:
        print(c,"arrivals",[None if a is None else a-T for a in arr],"latch",lat,"symbol",sym,"m_cal undefined")
