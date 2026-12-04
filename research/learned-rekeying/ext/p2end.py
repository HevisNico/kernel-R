"""Phase 2: has a worker ended? A group whose chain failed leaves its predict and runs pending forever, so runner.py
never prints all_ended true. Ended = no job running and every pending job depends on a failed chain. Development only.

  python3 -I p2end.py JOBS_P2C2.json OUT2/STATUS.json WORKER
"""
import json, sys
J = json.load(open(sys.argv[1])); S = json.load(open(sys.argv[2])); w = sys.argv[3]
gs = set(J['workers'][w]['p2']); jobs = {j['id']: j for g in J['phase2'] if g['id'] in gs for j in g['jobs']}
st = lambda i: S.get(i, {}).get('status', 'pending')
def blocked(i): return any(st(a) in ('failed', 'not completed') or (st(a) == 'pending' and blocked(a)) for a in jobs[i].get('after', []))
pend = [i for i in jobs if st(i) in ('pending', 'interrupted')]
live = [i for i in pend if not blocked(i)]
print(json.dumps(dict(pending=len(pend), blocked=len(pend) - len(live), unblocked=len(live), running=sum(st(i) == 'running' for i in jobs), phase_ended=not live and not any(st(i) == 'running' for i in jobs))))
