"""Compare every finished run with PREDICTIONS.json (written and hashed before the runs).

  python3 -I compare.py RUNS_DIR [OUT.json]
Per run: the mismatch check (the run's memories before any write equal the campaign N0's, bit for bit), the words
against the predicted words, the final gap of each cell against its predicted value and sign, and the test outputs.
"""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def main(argv):
    runs = Path(argv[0])
    pred_bytes = (HERE / "PREDICTIONS.json").read_bytes()
    want = (HERE / "PREDICTIONS.sha256").read_text().split()[0]
    assert hashlib.sha256(pred_bytes).hexdigest() == want, "PREDICTIONS.json changed after it was hashed"
    P = {p["instance"]: p for p in json.loads(pred_bytes)["instances"]}
    rows = []
    for d in sorted(runs.iterdir()):
        f = d / "noisy_record.json"
        if not d.is_dir() or not f.exists():
            continue
        rec = json.loads(f.read_text())
        ex = rec.get("experiment", {})
        inst, v, rnd = ex.get("instance"), ex.get("variant"), ex.get("round", 0)
        p = P[inst]
        pv = p["variants"][v]
        row = dict(run=d.name, instance=inst, variant=v, round=rnd, status=rec["status"])
        if rec["status"] != "done":
            rows.append(row)
            continue
        first, last = rec["slots"][0]["u"], rec["slots"][-1]["u"]
        row["same_mismatch_as_campaign"] = first == p["campaign_N0_u0"] if rnd == 0 else \
            max(abs(a - b) for c in first for a, b in zip(first[c], p["campaign_N0_u0"][c])) < 1e-3
        got_words = {}
        for key, w in rec["words"].items():
            k, i, g = key.split("/")
            got_words.setdefault(f"c{k}_{i}", {})[g] = w
        cells = {}
        for c, x in pv.items():
            gap = (last[c][0] - last[c][1]) * 1e3
            sign = "+" if gap > 0 else "-"
            exp = x["noisy_sign"] if rnd else x["sign"]
            cells[c] = dict(words=got_words.get(c, {}), words_predicted=x["words"],
                            words_ok=got_words.get(c, {}) == x["words"],
                            gap_mV=round(gap, 4), gap_predicted_mV=round(x["final_gap_mV"], 4),
                            gap_err_uV=round((gap - x["final_gap_mV"]) * 1e3, 2),
                            sign=sign, sign_predicted=exp,
                            verdict="abstain" if exp == "abstain" else "held" if sign == exp else "REFUTED",
                            differs_from_ref_predicted=x["differs_from_ref"])
        row["cells"] = cells
        row["tests"] = [("FIRE" if s["reads"][-1]["emission"] is not None else "silent")
                        for s in (rec["slots"][t] for t in rec["tests"])]
        row["held"] = all(c["verdict"] != "REFUTED" and c["words_ok"] for c in cells.values())
        rows.append(row)
    if len(argv) > 1:
        Path(argv[1]).write_text(json.dumps(rows, indent=1) + "\n")
    for r in rows:
        if r["status"] != "done":
            print(f"{r['run']:<32} {r['status']}")
            continue
        s = " ".join(f"{c}:{x['sign']}{'' if x['verdict'] == 'held' else '!' if x['verdict'] == 'REFUTED' else '?'}"
                     f"({x['gap_mV']:+.2f}/{x['gap_predicted_mV']:+.2f})" for c, x in r["cells"].items())
        print(f"{r['run']:<32} mismatch={'ok' if r['same_mismatch_as_campaign'] else 'DIFF'} "
              f"words={'ok' if all(x['words_ok'] for x in r['cells'].values()) else 'DIFF'} "
              f"{'HELD' if r['held'] else 'REFUTED'}  {s}  tests={r['tests']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
