"""Coordinator side: every ingested run of the extension against its prediction. Development only.

  python3 -I compare_ext.py DEST JOBS.json OUT.json

Phase 1 (27 °C, tt), against PREDICTIONS_P1.json (v6 calibration; its sha256 is checked):
- mismatch: a noiseless run's first-slot memories equal v6's N0 bit for bit; a noisy run's differ by < 1 mV;
- without noise: every word and every final sign is judged (held / refuted);
- with noise: judged only on instances with room at K3 in campaign v6 (as v6's claims under noise); a sign is judged
  only where the predicted |final gap| > 0.5 mV (else abstain). On the other instances noisy runs are reported, with
  the words and signs that differ, and the cells whose |final gap| exceeds one dose + 0.5 mV (3.2 mV) are counted
  apart, since one write more or less cannot flip them.
Phase 2 (no noise), against each group's own PREDICTIONS.json (stage D at the condition; sha256 in the group's file):
- the chain's steps, its deck check (COND_CHECK.json), and whether a prediction was made;
- mismatch: each run's first-slot memories equal the condition's stage-D u0 bit for bit;
- every word and every final sign judged;
- stability against 27 °C, tt (v6 calibration): the sign of the gap before writing and of the end gap (ref) at the
  condition, against the same at 27 °C.
A job that did not complete is listed as "not completed" with its status; it is never counted as held or refuted.
"""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MARGIN_MV, DOSE_MV = 0.5, 2.71
ROOM = {"XOR3_63563"}          # of the 17 instances, the only one with room at K3 in campaign v6 (RESULTS.json)


def sgn(x):
    return "+" if x > 0 else "-"


PILOT = "W00"                  # the pilot's test archive (tooling check, not counted) is never read


def find(dest, rel):
    hits = [h for h in sorted(Path(dest).glob(f"W*/{rel}")) if h.relative_to(dest).parts[0] != PILOT]
    return hits[0] if hits else None


def packed_at(status_file):
    m = status_file.parent / "MANIFEST.json"
    return json.loads(m.read_text()).get("packed_at", "") if m.exists() else ""


def status_of(dest):
    """Each job's status as the worker's latest bundle has it. Bundles are read in the order they were packed (the
    manifest's packed_at), not by name: by name, W01_p1_10 sorts before W01_p1_2, and an older bundle's "running"
    would overwrite a newer "done"."""
    st = {}
    files = [f for f in Path(dest).glob("W*/bundles/*/STATUS.json") if f.relative_to(dest).parts[0] != PILOT]
    for f in sorted(files, key=lambda f: (f.relative_to(dest).parts[0], packed_at(f), str(f))):
        for k, v in json.loads(f.read_text()).items():
            if not k.startswith("_"):
                st[k] = v
    return st


def judge_run(rec, pred_cells, u0_ref, noisy, judged):
    first, last = rec["slots"][0]["u"], rec["slots"][-1]["u"]
    if noisy:
        mm = max(abs(a - b) for c in first for a, b in zip(first[c], u0_ref[c])) < 1e-3
    else:
        mm = first == u0_ref
    words = {}
    for key, w in rec["words"].items():
        k, i, g = key.split("/")
        words.setdefault(f"c{k}_{i}", {})[g] = w
    cells, held = {}, mm
    for c, x in pred_cells.items():
        gap = (last[c][0] - last[c][1]) * 1e3
        want = x["sign"]
        if noisy and abs(x["final_gap_mV"]) <= MARGIN_MV:
            want = "abstain"
        words_ok = words.get(c, {}) == x["words"]
        verdict = ("reported" if not judged else "abstain" if want == "abstain" else
                   "held" if sgn(gap) == want and (words_ok or noisy and not judged) else "REFUTED")
        if judged and (not words_ok or verdict == "REFUTED"):
            held = False
        cells[c] = dict(gap_mV=round(gap, 4), predicted_mV=round(x["final_gap_mV"], 4), sign=sgn(gap),
                        sign_predicted=x["sign"], words=words.get(c, {}), words_predicted=x["words"],
                        words_ok=words_ok, verdict=verdict, beyond_one_dose=abs(x["final_gap_mV"]) > DOSE_MV + MARGIN_MV,
                        flip_predicted=x.get("differs_from_ref", False))
    return dict(mismatch_ok=mm, cells=cells, held=held if judged else None,
                tests=[("FIRE" if s["reads"][-1]["emission"] is not None else "silent")
                       for s in (rec["slots"][t] for t in rec["tests"])])


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    dest, plan, outp = Path(argv[0]), json.loads(Path(argv[1]).read_text()), Path(argv[2])
    pb = (HERE / "PREDICTIONS_P1.json").read_bytes()
    assert hashlib.sha256(pb).hexdigest() == (HERE / "PREDICTIONS_P1.sha256").read_text().split()[0], \
        "PREDICTIONS_P1.json changed after it was hashed"
    P1 = {p["instance"]: p for p in json.loads(pb)["instances"]}
    st = status_of(dest)
    out = dict(phase1=[], phase2=[])
    for j in plan["phase1"]:
        row = dict(job=j["id"], instance=j["instance"], variant=j["variant"], round=j["round"],
                   status=st.get(j["id"], {}).get("status", "not received"))
        f = find(dest, f"{j['id']}/noisy_record.json")
        if row["status"] == "done" and f:
            rec = json.loads(f.read_text())
            p = P1[j["instance"]]
            noisy = j["round"] > 0
            judged = not noisy or j["instance"] in ROOM
            row.update(judge_run(rec, p["variants"][j["variant"]], p["campaign_N0_u0"], noisy, judged),
                       noise_seed=rec.get("noise_seed"))
            if noisy and rec.get("noise_seed") != j["ns"]:
                row.update(held=False, why=f"noise seed {rec.get('noise_seed')} is not {j['ns']}")
        out["phase1"].append(row)
    for g in plan["phase2"]:
        row = dict(group=g["id"], instance=g["instance"], temp=g["temp"], corner=g["corner"],
                   jobs={j["id"]: st.get(j["id"], {}).get("status", "not received") for j in g["jobs"]})
        chk = find(dest, f"{g['id']}/chain/COND_CHECK.json")
        row["deck_check_ok"] = json.loads(chk.read_text())["ok"] if chk else None
        pf = find(dest, f"{g['id']}/PREDICTIONS.json")
        if pf:
            pred = json.loads(pf.read_text())
            p27 = P1[g["instance"]]
            row["stability_vs_27tt"] = {c: dict(gap0_sign_27=sgn(p27["u0_mV"][c][0] - p27["u0_mV"][c][1]),
                                                gap0_sign_T=sgn(x["gap0_mV"]),
                                                end_sign_27=p27["variants"]["ref"][c]["sign"], end_sign_T=x["sign"],
                                                gap0_mV_27=round(p27["u0_mV"][c][0] - p27["u0_mV"][c][1], 4),
                                                gap0_mV_T=round(x["gap0_mV"], 4))
                                        for c, x in pred["variants"]["ref"].items()}
            row["runs"] = {}
            for v in ("ref", "mask_or_g1", "mask_out"):
                jid = f"{g['id']}_{v}"
                f = find(dest, f"{g['id']}/{v}/noisy_record.json")
                if row["jobs"].get(jid) == "done" and f:
                    row["runs"][v] = judge_run(json.loads(f.read_text()), pred["variants"][v],
                                               pred["u0_reference"], False, True)
        out["phase2"].append(row)
    outp.write_text(json.dumps(out, indent=1) + "\n")
    p1 = [r for r in out["phase1"] if "cells" in r]
    print(f"phase 1: {len(p1)} of {len(out['phase1'])} runs received; judged held "
          f"{sum(r['held'] is True for r in p1)}, refuted {sum(r['held'] is False for r in p1)}, "
          f"reported only {sum(r['held'] is None for r in p1)}")
    runs2 = [r for g in out["phase2"] for r in g.get("runs", {}).values()]
    print(f"phase 2: {sum(1 for g in out['phase2'] if 'runs' in g)} of {len(out['phase2'])} groups with a prediction;"
          f" runs held {sum(r['held'] is True for r in runs2)}, refuted {sum(r['held'] is False for r in runs2)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
