"""Collect the 44 H1 step-2b runs into OUT (replay_H1/): per run replay.json, run.log, argv.txt, status.json, and the
raw's sha256 (the raw itself is not copied). Writes RUNS_TABLE.json and RUNS_TABLE.txt. No scoring, no comparison.
  collect.py RUNS_DIR RUNS.jsonl OUT"""
import hashlib, json, shutil, sys
from pathlib import Path
R, L, O = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
spec = [json.loads(l) for l in L.read_text().splitlines()]
rows = []
for r in spec:
    d = sorted(R.glob(f"{r['idx']:02d}_*"))
    row = dict(idx=r["idx"], seed=r["seed"], kind=r["kind"], run=r["name"], mean_us=r["mean"], sep_us=r["sep"],
               order_c1_0=r["o10"], order_c1_1=r["o11"], dates_p1_p2_us=r["dates"])
    if len(d) != 1:
        row.update(status="missing"); rows.append(row); continue
    d = d[0]; st = json.loads((d / "status.json").read_text())
    row.update(folder=d.name, argv=(d / "argv.txt").read_text().strip(), start=st.get("start"), end=st.get("end"),
               rc=st.get("rc"), status=st["status"])
    q = O / d.name; q.mkdir(parents=True, exist_ok=True)
    for f in ("argv.txt", "status.json", "run.log"):
        shutil.copy2(d / f, q / f)
    rj = d / "out" / "replay.json"; raw = d / "out" / "replay.raw"
    if rj.exists():
        shutil.copy2(rj, q / "replay.json"); j = json.loads(rj.read_text())
        row.update(replay_status=j.get("status"), deck_identical=j.get("deck_identical"))
    if raw.exists():
        h = hashlib.sha256(raw.read_bytes()).hexdigest(); row.update(raw_sha256=h, raw_bytes=raw.stat().st_size)
    rows.append(row)
(O / "RUNS_TABLE.json").write_text(json.dumps(rows, indent=1) + "\n")
lines = ["idx seed kind run sep_us c1_0/c1_1 | start end | rc replay_status deck_identical | raw_sha256 bytes"]
for x in rows:
    lines.append(f"{x['idx']:02d} {x['seed']} {x['kind']} {x['run']} {x['sep_us']} {x['order_c1_0']}/{x['order_c1_1']} | "
                 f"{x.get('start')} {x.get('end')} | {x.get('rc')} {x.get('replay_status')} {x.get('deck_identical')} | "
                 f"{x.get('raw_sha256')} {x.get('raw_bytes')}")
(O / "RUNS_TABLE.txt").write_text("\n".join(lines) + "\n")
bad = [x["idx"] for x in rows if not (x.get("rc") == 0 and x.get("replay_status") == "done" and x.get("deck_identical") is True and x.get("raw_sha256"))]
print(len(rows), "runs; not clean:", bad)
