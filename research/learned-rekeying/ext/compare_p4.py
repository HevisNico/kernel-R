"""Coordinator side: the re-keying test (REKEY_TEST.md) against its predictions. Development only.

  python3 -I compare_p4.py DEST JOBS_P3.json OUT.json

For each phase-3 job of variant mask_or_g0 (the `or` cell c2_0 trained only on its port 2, public bit s = 1):
- its run is judged like a phase-1 run without noise, against PREDICTIONS_P4.json (its sha256 is checked): the
  first-slot memories equal campaign v6's N0 bit for bit, and every word and every final sign is judged;
- c2_0's end bit is set beside the phase-1 run without noise of mask_or_g1 (only port 1, s = 0) of the same instance.
Then, over the instances where both runs exist: how often c2_0's bit differs between s = 0 and s = 1 (predicted and
observed), and the share of + under each s. A cell abstains where its end gap is within 0.5 mV.
A job that did not complete is listed with its status; it is never counted as held or refuted.
"""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_ext as ce  # noqa: E402

MARGIN_MV = 0.5


def bit(gap_mv):
    return "abstain" if abs(gap_mv) <= MARGIN_MV else ("+" if gap_mv > 0 else "-")


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    dest, plan, outp = Path(argv[0]), json.loads(Path(argv[1]).read_text()), Path(argv[2])
    pb = (HERE / "PREDICTIONS_P4.json").read_bytes()
    assert hashlib.sha256(pb).hexdigest() == (HERE / "PREDICTIONS_P4.sha256").read_text().split()[0], \
        "PREDICTIONS_P4.json changed after it was hashed"
    P = {p["instance"]: p for p in json.loads(pb)["instances"]}
    st = ce.status_of(dest)
    rows = []
    for j in plan["phase3"]:
        if j["variant"] != "mask_or_g0":
            continue
        inst, p = j["instance"], P[j["instance"]]
        row = dict(job=j["id"], instance=inst, status=st.get(j["id"], {}).get("status", "not received"))
        f = ce.find(dest, f"{j['id']}/noisy_record.json")
        if row["status"] == "done" and f:
            row.update(ce.judge_run(json.loads(f.read_text()), p["variants"]["mask_or_g0"], p["campaign_N0_u0"],
                                    False, True))
            row["c2_0_s1"] = dict(gap_mV=row["cells"]["c2_0"]["gap_mV"], bit=bit(row["cells"]["c2_0"]["gap_mV"]),
                                  predicted_mV=round(p["variants"]["mask_or_g0"]["c2_0"]["final_gap_mV"], 4))
        g1 = ce.find(dest, f"P1_{inst}_mask_or_g1_N0/noisy_record.json")
        if g1 and st.get(f"P1_{inst}_mask_or_g1_N0", {}).get("status") == "done":
            last = json.loads(g1.read_text())["slots"][-1]["u"]["c2_0"]
            gap = round((last[0] - last[1]) * 1e3, 4)
            row["c2_0_s0"] = dict(gap_mV=gap, bit=bit(gap),
                                  predicted_mV=round(p["variants"]["mask_or_g1"]["c2_0"]["final_gap_mV"], 4))
        rows.append(row)
    both = [r for r in rows if "c2_0_s1" in r and "c2_0_s0" in r]
    kept = [r for r in both if "abstain" not in (r["c2_0_s0"]["bit"], r["c2_0_s1"]["bit"])]
    pred = [r for r in both if "abstain" not in (bit(r["c2_0_s0"]["predicted_mV"]), bit(r["c2_0_s1"]["predicted_mV"]))]
    summary = dict(
        runs_received=sum("cells" in r for r in rows), runs=len(rows),
        held=sum(r.get("held") is True for r in rows), refuted=sum(r.get("held") is False for r in rows),
        instances_with_both_runs=len(both),
        c2_0_bit_differs_observed=f"{sum(r['c2_0_s0']['bit'] != r['c2_0_s1']['bit'] for r in kept)} of {len(kept)}",
        c2_0_bit_differs_predicted=f"{sum(bit(r['c2_0_s0']['predicted_mV']) != bit(r['c2_0_s1']['predicted_mV']) for r in pred)} of {len(pred)}",
        plus_share_s0=f"{sum(r['c2_0_s0']['bit'] == '+' for r in kept)} of {len(kept)}",
        plus_share_s1=f"{sum(r['c2_0_s1']['bit'] == '+' for r in kept)} of {len(kept)}")
    outp.write_text(json.dumps(dict(summary=summary, rows=rows), indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
