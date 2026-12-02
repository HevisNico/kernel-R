"""Self-trim against the ideal trim and the untrimmed v6 prediction, per cell and group. Development only.

  compare.py SELF_V5.json IDEAL_V5.json|- V6_SEAL.json WRITES.json OUT.json

The three files are stage D predictions (V5/prediction.json after stage_d7 augment, or a sealed one): the self-trimmed
one, the ideal-trim one (research/margin-trim-sim step 2 or pilot, or '-' when there is none) and the published v6
seal. WRITES.json is the self-trim session's selftrim_writes.json. Per group: stop, phase phi, step and phi/step (from
the K3 lean_cell), the trained word, the K0/K3 verdicts; per instance: eligible_K0, room_K3, the v5 eligibility and the
XOR3 minimum F margins; per write: wanted and achieved move.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import selftrim  # noqa: E402


def load(p):
    return None if p == "-" else json.loads(Path(p).read_text())


def view(pred):
    if pred is None:
        return None
    cells = {}
    words = pred["stage_d_observed_not_a_prediction"]["words"]
    for c in pred["cells"]:
        row = dict(gate=c["gate"], measured=c["measured"])
        if c["measured"]:
            ph = selftrim.phases(selftrim.lean(c["lean_cell"]["K3"]))
            row["groups"] = {g: dict(stop=v["stop"], phi=v["phi"], step=v["step"],
                                     phi_over_step=None if v["phi"] is None else round(v["phi"] / v["step"], 4),
                                     E_K3=c["lean_cell"]["K3"]["trainError"],
                                     word=words.get(f"{c['cell'][1]}/{c['cell'][3]}/{g}")) for g, v in ph.items()}
            row["K0"], row["K3"] = c["K0"], c["K3"]
        else:
            row["why_not_measured"] = c["why_not_measured"]
        cells[c["cell"]] = row
    e = (pred.get("v5") or {}).get("eligibility") or {}
    return dict(eligible_K0=pred["eligible_K0"], room_K3=pred["room_K3"], kernel_agrees=(pred.get("kernel") or {}).get("agrees"),
                v5_eligible=e.get("eligible"), v5_why=e.get("why"),
                min_F_margin_ns={k: v.get("min_ns") for k, v in (e.get("cells") or {}).items()},
                outputs=(pred.get("prediction") or {}).get("outputs"), cells=cells)


def main(self_p, ideal_p, v6_p, writes_p, out):
    w = json.loads(Path(writes_p).read_text())["writes"]
    res = dict(self_trim=view(load(self_p)), ideal_trim=view(load(ideal_p)), v6=view(load(v6_p)),
               writes=[dict(port=x["port"], k=x["k"], want_mV=x["slice_V"] * 1e3, moved_mV=x["moved_V"] * 1e3,
                            error_uV=x["error_V"] * 1e6, others_max_uV=x["others_max_change_V"] * 1e6) if "port" in x
                       else dict(ports=x["ports"], k=x["k"], moved_mV={p: v * 1e3 for p, v in x["moved_V"].items()},
                                 others_max_uV=x["others_max_change_V"] * 1e6) for x in w])
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    for k in ("v6", "ideal_trim", "self_trim"):
        v = res[k]
        if v is None:
            continue
        print(f"{k:10s} eligible_K0 {v['eligible_K0']} room_K3 {v['room_K3']} v5 {v['v5_eligible']} "
              f"F-margin {v['min_F_margin_ns']} kernel {v['kernel_agrees']}")
        for c, r in v["cells"].items():
            if not r["measured"]:
                print(f"   {c} not measured: {r['why_not_measured']}")
                continue
            gs = " ".join(f"g{g}: stop {x['stop']} phi/step {x['phi_over_step']} E/step "
                          f"{round(x['E_K3'] / x['step'], 3)} {x['word']}" for g, x in r["groups"].items())
            print(f"   {c} {r['gate']:6s} {gs} | K0 {r['K0']['ok']} K3 {r['K3']['ok']} {r['K3']['failing']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
