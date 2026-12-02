"""Step 2's aggregate (development only): every count of PLAN.md §4, recomputed from the ten worker branches.

  aggregate.py WORKDIR OUT.json

Each worker branch evidence/margin-trim-sim-Wnn is fetched BY NAME. Checks: its tip equals the C2 sha listed below and
descends from the amended plan commit 547eb5b0; it adds exactly two commits (C1, C2); the procedure files are those of
547eb5b0; C1's trimmed seals equal C2's. Every round is recomputed here from the committed files: XOR3 dates first
(arrival_bound against the trimmed seal's sealed ranges), then the stop by the run's own check, then compare_d2 against
the trimmed seal (official verdict, and the differences from the trimmed sealed word). The workers' own round_N*.json
are compared with the recomputation. The v6 side comes from RECOUNT.json. The trimmed prediction is compared with
the published v6 one: training words (same, one write shorter, longer, other) and predicted outputs. WORKDIR receives the files read (scratch).
"""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LN = ROOT / "research" / "layered-networks"
sys.path.insert(0, str(LN))
import analysis  # noqa: E402
import arrival_bound  # noqa: E402
import compare_d2  # noqa: E402
import report_v5  # noqa: E402
import seal as sealmod  # noqa: E402
import spec as specmod  # noqa: E402

PLAN = "547eb5b0b1261c8765f7ac180e01cfb616f8d408"
C2 = dict(W01="36294482d4028a41b02bb64817c92e7de9619d92", W02="80da86fe6dcf08054b4b2651da0dfc31e44685c1",
          W03="028529a5ca17928b3aeed2889abdca97c870e56d", W04="bfe9e96b22620668ff9c918c5eef6dfbc580b506",
          W05="e2c99d00e084dfc205ec6a3a51c0d5da83375244", W06="39f1e80997d76a6c297951f812aac9d45b10149f",
          W07="81851f25d7f9e6c3d42aece8e5e3c1fc0ffff101", W08="dece3ed04af8c8dba16ad6dd432bb2e42d3e172d",
          W09="b81db6624495e619d46ae7e5520968b42e7e3cb6", W10="e4927f1592c9cc5149aabc4f05cd678e21837328")
PROCEDURE = ["research/margin-trim-sim/" + f for f in ("trimsim.py", "repro.py", "step2/worker.py", "step2/ASSIGN.json",
                                                       "step2/RECOUNT.json", "step2/PLAN.md", "step2/AMENDMENT_1.md")]
SPECS = dict(XOR3="xor3.json", ANDOR3="andor3.json", NOT1="not1.json")
S2 = "research/margin-trim-sim/step2"


def git(*a, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=check).stdout


def show(rev, path):
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{rev}:{path}"], capture_output=True, check=True).stdout


def get(rev, path, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(show(rev, path))
    return dest


def jshow(rev, path):
    return json.loads(show(rev, path))


def round_outcome(sealdir, spec_path, rec_path):
    rec = json.loads(Path(rec_path).read_text())
    pred = sealmod.load(sealdir, rec["tag"], rec["seed"])
    st = rec.get("status")
    status = "finished" if st == "done" else "stopped_by_check" if analysis.own_check(st) else "not completed"
    rg = report_v5.ranges_of(pred)
    oor = arrival_bound.check_record(rec, rg)["premise_violated"] if rg is not None else None
    off = compare_d2.compare(sealdir, spec_path, rec_path, "auto")
    diffs = compare_d2.differences(pred["prediction"], compare_d2.observed(specmod.load(spec_path), rec)) \
        if pred["prediction"] is not None and st == "done" else None
    if oor:
        out = "premise violated (arrival out of its sealed range)"
    elif status == "stopped_by_check":
        out = "stopped by its own check"
    elif status != "finished":
        out = "not completed"
    elif diffs is None:
        out = "no sealed word (not eligible after trim)"
    else:
        out = "agrees" if not diffs else "differs"
    return dict(outcome=out, status=status, out_of_range=oor, official_verdict=off["verdict"],
                n_differences=None if diffs is None else len(diffs), noise_seed=rec.get("noise_seed"),
                wall_s=(rec.get("cost") or {}).get("wall_s"))


def phases(lc):
    sys.path.insert(0, str(HERE.parent))
    import trimsim
    return trimsim.phases(trimsim.lean(lc))


def main(work, out):
    work = Path(work)
    assign = json.loads((HERE / "ASSIGN.json").read_text())
    rc = {x["instance"]: x for x in json.loads((HERE / "RECOUNT.json").read_text())["instances"]}
    sel = json.loads((HERE / "RECOUNT.json").read_text())["summary"]
    workers, inst_rows, checks = {}, {}, []
    for w, c2 in C2.items():
        b = f"evidence/margin-trim-sim-{w}"
        git("fetch", "-q", "origin", b)
        tip = git("rev-parse", f"origin/{b}").strip()
        c1 = git("rev-parse", f"{c2}~1").strip()
        wk = dict(branch=b, c2=c2, c1=c1, tip_equals_c2=tip == c2,
                  descends_from_plan=subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", PLAN, c2]
                                                    ).returncode == 0,
                  commits_after_plan=int(git("rev-list", "--count", f"{PLAN}..{c2}").strip()),
                  procedure_unchanged=subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", PLAN, c2, "--",
                                                      *PROCEDURE]).returncode == 0,
                  prepare=None)
        try:
            p = jshow(c2, f"{S2}/PREPARE_{w}.json")
            wk["prepare"] = dict(ok=p.get("ok"), checks=p.get("checks"),
                                 control_i={i: {n: v["equal"] for n, v in r.items()} for i, r in p["control_i"].items()})
        except subprocess.CalledProcessError:
            pass
        names = assign[w]["instances"]
        for name in names:
            tag, seed = name.split("_")
            base = f"{S2}/{name}"
            d = work / name
            seal_c1 = show(c1, f"{base}/trimmed/seal/{name}.json")
            seal_c2 = show(c2, f"{base}/trimmed/seal/{name}.json")
            for f in (f"{name}.json", "MANIFEST.json", "SHA256SUMS"):
                get(c2, f"{base}/trimmed/seal/{f}", d / "seal" / f)
            pred = json.loads(seal_c2)
            K = rc[name]["machine"]
            v6pred = jshow(f"origin/evidence/campaign-v6-records-{K}",
                           f"research/layered-networks/campaign-v6/records/{K}/{name}/seal/{name}.json")
            repro = jshow(c2, f"{base}/untrimmed/REPRO.json")
            trims = jshow(c2, f"{base}/trimmed/TRIMS.json")
            rounds = {}
            for n in ("N0", "N1", "N2", "N3"):
                rp = get(c2, f"{base}/trimmed/{n}/noisy_record.json", d / n / "noisy_record.json")
                mine = round_outcome(d / "seal", LN / "specs" / SPECS[tag], rp)
                theirs = jshow(c2, f"{base}/trimmed/round_{n}.json")
                mine["worker_round_file_agrees"] = theirs["outcome"] == mine["outcome"] and \
                    theirs["official_verdict"] == mine["official_verdict"]
                v6 = rc[name]["rounds"].get(n) or {}
                mine["v6"] = dict(status=v6.get("status") or v6.get("step_status"), differs=v6.get("differs"),
                                  official_verdict=v6.get("official_verdict"), noise_seed=v6.get("noise_seed"),
                                  difference_kinds=sorted({str(x.get("kind", x.get("what", "?"))) for x in (v6.get("differences") or [])}))
                mine["noise_seed_equals_v6"] = (v6.get("noise_seed") == mine["noise_seed"]) if v6.get("record") else None
                rounds[n] = mine
            elig = pred["v5"]["eligibility"]
            cells = {}
            for c in pred["cells"]:
                tc = trims["cells"].get(c["cell"], {})
                cells[c["cell"]] = dict(
                    gate=c["gate"], K3_ok_after=c["K3"]["ok"] if c["measured"] else None,
                    groups=[dict(group=g["group"], t=g["t"], target=g["target"], split=g.get("split"),
                                 split_rule=g.get("split_rule"), phi_before=g["phi_before"],
                                 phi_after=phases(c["lean_cell"]["K3"])[str(g["group"])]["phi"] if c["measured"] else None,
                                 step_after=phases(c["lean_cell"]["K3"])[str(g["group"])]["step"] if c["measured"] else None)
                            for g in tc.get("groups", [])])
            probe = trims["probe"]
            G = [v for r in probe["rounds"] for v in r["G"].values()]
            rel = [v for v in probe["rounds"][-1]["rel_error"].values()]
            cost_u = jshow(c2, f"{base}/untrimmed/D/cost_d.json")["cost"]
            cost_t = jshow(c2, f"{base}/trimmed/D/cost_d.json")["cost"]
            wall = lambda c: round(sum(c[k] for k in ("wall_setup_s", "wall_train_s", "wall_test_s", "wall_scan_s")), 1)  # noqa: E731
            wv, wt = v6pred["prediction"]["words"], pred["prediction"]["words"]
            kinds = {}
            for k in sorted(set(wv) | set(wt)):
                a, b = wv.get(k), wt.get(k)
                kinds[k] = ("same" if a == b else
                            "one write shorter" if a and b and len(b) == len(a) - 1 and a.startswith("s") and b == a[1:]
                            else "longer" if a and b and len(b) > len(a) else "other change")
            prediction_change = dict(
                words=len(kinds), one_write_shorter=sorted(k for k, v in kinds.items() if v == "one write shorter"),
                other=sorted(f"{k}: {v}" for k, v in kinds.items() if v not in ("same", "one write shorter")),
                outputs_equal=v6pred["prediction"]["outputs"] == pred["prediction"]["outputs"])
            inst_rows[name] = dict(
                worker=w, v6_machine=rc[name]["machine"], prediction_change=prediction_change,
                reproduction=dict(ok=repro["ok"], seal_byte_for_byte=repro["seal_byte_for_byte"],
                                  record_core_sha256_equal=repro["record_core_sha256_equal"]),
                seal_c1_equals_c2=seal_c1 == seal_c2,
                after_trim=dict(eligible_K0_kernel=pred["eligible_K0"], kernel_agrees=pred["kernel"]["agrees"],
                                v5_eligible=elig.get("eligible"), v5_why=elig.get("why"), room_K3=pred["room_K3"],
                                inverter_gate=[pred["inverter_gate"]["K0"], pred["inverter_gate"]["K3"]]),
                before_trim=None if v6pred is None else dict(eligible_K0_kernel=v6pred["eligible_K0"],
                                                            room_K3=v6pred["room_K3"],
                                                            v5_eligible=v6pred["v5"]["eligibility"].get("eligible")),
                xor3_min_F_margin_ns=None if tag != "XOR3" else dict(
                    before={k: v.get("min_ns") for k, v in (v6pred["v5"]["eligibility"].get("cells") or {}).items()} if v6pred else None,
                    after={k: v.get("min_ns") for k, v in (elig.get("cells") or {}).items()}),
                trims=dict(cells=cells, G_min=min(G), G_max=max(G), du0_rel_error_max=max(rel),
                           corrected=probe["corrected"], base_u0_equals_record=probe["base_u0_equals_record"],
                           both_split_rules=sorted({g.get("split_rule") for c in trims["cells"].values()
                                                    for g in c["groups"] if g.get("split_rule")})),
                walls_s=dict(untrimmed_D=wall(cost_u), trimmed_D=wall(cost_t),
                             **{n: rounds[n]["wall_s"] for n in rounds}),
                rounds=rounds)
        workers[w] = wk
        checks.append(all([wk["tip_equals_c2"], wk["descends_from_plan"], wk["commits_after_plan"] == 2,
                           wk["procedure_unchanged"]]))
    # controls (ii)
    c10 = C2["W10"]
    ctl = jshow(c10, f"{S2}/controls/CONTROL_W10.json")
    ctl_digest = {}
    for c in assign["W10"]["controls"]:
        name, n = c["instance"], c["round"]
        mine = show(c10, f"{S2}/controls/{name}_{n}/trace.digest.json").decode()
        K = rc[name]["machine"]
        pub = show(f"origin/evidence/campaign-v6-{K}",
                   f"research/layered-networks/campaign-v6/results/{K}/{name}/{n}/trace.digest.json").decode()
        a, b = json.loads(mine), json.loads(pub)
        ctl_digest[f"{name} {n}"] = dict(equal=a == b, differing_keys=sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)))
    # the counts, PLAN.md §4
    R = {(i, n): r for i, row in inst_rows.items() for n, r in row["rounds"].items()}
    differing = [tuple(x.split(" ")) for x in sel["differing_rounds"]]
    agreeing = [tuple(x.split(" ")) for x in sel["agreeing_rounds"]]
    interrupted = [tuple(x.split(" ")[:2]) for x in sel["not_completed_rounds"]]
    cat = lambda keys: {o: sorted(f"{i} {n}" for i, n in keys if R[(i, n)]["outcome"] == o)  # noqa: E731
                        for o in sorted({R[k]["outcome"] for k in keys})}
    counts = dict(
        a=dict(denominator=len(inst_rows),
               eligible_after_trim=sum(1 for r in inst_rows.values() if r["after_trim"]["eligible_K0_kernel"]
                                       and r["after_trim"]["v5_eligible"]),
               room_K3_after_trim=sum(1 for r in inst_rows.values() if r["after_trim"]["room_K3"]),
               reproduction_ok=sum(1 for r in inst_rows.values() if r["reproduction"]["ok"]),
               failures=sorted(i for i, r in inst_rows.items() if not (r["after_trim"]["room_K3"] and
                                                                      r["after_trim"]["v5_eligible"]))),
        b=dict(denominator=len(differing), agree=sum(1 for k in differing if R[k]["outcome"] == "agrees"),
               by_outcome=cat(differing)),
        c=dict(denominator=len(agreeing), no_longer_agree=sum(1 for k in agreeing if R[k]["outcome"] != "agrees"),
               by_outcome=cat(agreeing)),
        d=dict(denominator=len(inst_rows), agree=sum(1 for i in inst_rows if R[(i, "N0")]["outcome"] == "agrees"),
               with_v6_baseline=sum(1 for i in inst_rows if (rc[i]["rounds"].get("N0") or {}).get("record")),
               by_outcome=cat([(i, "N0") for i in inst_rows])),
        prediction_change=dict(
            training_words=sum(r["prediction_change"]["words"] for r in inst_rows.values()),
            one_write_shorter=sum(len(r["prediction_change"]["one_write_shorter"]) for r in inst_rows.values()),
            instances_with_a_shorter_word=sum(1 for r in inst_rows.values() if r["prediction_change"]["one_write_shorter"]),
            other_changes=sum(len(r["prediction_change"]["other"]) for r in inst_rows.values()),
            outputs_unchanged=sum(1 for r in inst_rows.values() if r["prediction_change"]["outputs_equal"])),
        v6_interrupted_rounds={f"{i} {n}": R[(i, n)]["outcome"] for i, n in interrupted},
        official_verdicts={v: sum(1 for r in R.values() if r["official_verdict"] == v)
                           for v in sorted({r["official_verdict"] for r in R.values()})},
        worker_round_files_agree=all(r["worker_round_file_agrees"] for r in R.values()),
        noise_seeds_equal_v6=all(r["noise_seed_equals_v6"] in (True, None) for r in R.values()),
        wrong_output_v6_rounds={f"{i} {n}": R[(i, n)]["outcome"] for i, n in differing
                                if "output" in R[(i, n)]["v6"]["difference_kinds"]})
    res = dict(format="margin-trim-sim-step2-summary/1", plan_commit=PLAN, workers=workers,
               workers_ok=all(checks), counts=counts,
               controls=dict(i={w: v["prepare"]["control_i"] if v["prepare"] else None for w, v in workers.items()},
                             i_all_equal=all(all(all(x.values()) for x in v["prepare"]["control_i"].values())
                                             for v in workers.values() if v["prepare"]),
                             ii=ctl, ii_trace_digest=ctl_digest),
               instances=inst_rows)
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(dict(workers_ok=res["workers_ok"], counts=counts, controls_i_all_equal=res["controls"]["i_all_equal"],
                          controls_ii=ctl, ii_digest=ctl_digest), indent=1, sort_keys=True, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
