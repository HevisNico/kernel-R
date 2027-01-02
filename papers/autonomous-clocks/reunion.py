"""Two marker channels in a single fixed pulse network.

One launch seeds both. The channels have separate R cells and identical site
marks. The end contacts are passive. Their outputs have no route back.
Python 3.10+ standard library. Run alongside wires.py.
"""
from pathlib import Path
from runpy import run_path
from random import Random

lib = run_path(str(Path(__file__).with_name("wires.py")))
ROOT, EAST, NORTH, LAUNCH, STEP, run, compile_wires, oracle = (
    lib[x] for x in ("ROOT","EAST","NORTH","LAUNCH","STEP","run","compile_wires","oracle"))


def route(word):
    # This experiment supplies a path. Unused directions are arbitrary.
    n = len(word)
    return {(x,d-x): word[d] if d<n else EAST for d in range(n+1) for x in range(d+1)}


def compile_pair(n, arms, marks):
    together = ("met",)
    result = {ROOT:[], together:[]}
    metadata = []
    for arm, word in enumerate(arms):
        assert len(word) == n and word.count(EAST) == n//2
        turns = route(word)
        wires, markers, ticks, records = compile_wires(n,marks,turns,by_column=False)
        metadata.append((ticks, turns, {src for src in markers if records[src] == (n//2,n//2)}))
        for src, destinations in wires.items():
            origin = ROOT if src == ROOT else (arm,src)
            edges = result.setdefault(origin,[])
            edges.extend(((arm,dst),delay) for dst,delay in destinations)
            if src in markers and records[src] == (n//2,n//2):
                # If this event itself launches another bank, connect its
                # exit to that new bank's contact. The two end detectors
                # register both inputs and bank identity. They cannot change ticks.
                contact = src[0]+int(src in ticks)
                edges.append((together,1.+9*arm))
                # One physical coincidence port per pair of possible exits.
                # A row and a column meet in exactly one such port.
                for other in range(n//2+1):
                    a,b = (contact,other) if arm==0 else (other,contact)
                    channel = ("same" if a==b else "different",a,b)
                    result.setdefault(channel,[])
                    edges.append((channel,1.+9*arm))
    return {s:tuple(v) for s,v in result.items()},metadata


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    n = 20
    # Same departure and reunion. Only the local route choices differ.
    rest = [EAST,NORTH]*10
    fast = [EAST]*4+[NORTH]+[EAST]*5
    fast = fast+[1-x for x in fast]
    print("Both channels use one initial FIRE and one shared map of marks.")
    rng = Random(177)
    marks = {(i,d-i) for d in range(n+1) for i in range(d+1) if rng.random()<.12}
    for words in ((rest,rest),(rest,fast),(fast,rest)):
        network,metadata = compile_pair(n,words,marks)
        fired,_ = run(network)
        assert abs(fired[("met",)]-(LAUNCH+(n+1)*STEP)) < 1e-8
        trace = []
        for arm,(ticks,turns,exits) in enumerate(metadata):
            arrival = [fired[arm,src] for src in exits if (arm,src) in fired]
            assert len(arrival) == 1 and abs(arrival[0]-(LAUNCH+n*STEP)) < 1e-8
            events = sorted(src[1]+src[2] for src in ticks if (arm,src) in fired)
            assert events == oracle(n,marks,turns,True)[0]
            trace.append(events)
        result = [src for src in fired if src[0] in ("same","different")]
        counts = tuple(map(len,trace))
        assert result == [("same" if counts[0]==counts[1] else "different",*counts)]
        print(f"cells={len(network)} tick hops={trace} reunion FIRE=yes comparator FIRE={result[0]}")


if __name__=="__main__":
    main()
