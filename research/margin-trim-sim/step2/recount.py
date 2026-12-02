"""The step-2 selection, recounted from the published v6 records (development only).

  recount.py WORKDIR OUT.json

For every instance of the 15 campaign v6 results branches (evidence/campaign-v6-K01 .. K15, fetched by name):
its sealed prediction (the record branch evidence/campaign-v6-records-Knn, seal/), and each published network round N0..N3 (noisy_record.json)
compared with that seal by compare_d2: the official verdict, and the differences from the sealed word whatever
`applies` says (words, cell bits, outputs, skew slots), as REPORT.md counts the rounds that "differ from the word
sealed without noise". Selected: eligible (the frozen v5 eligibility: designated_noisy), no room at K3, and at least
one completed noisy round that differs. WORKDIR receives the files read (scratch).
"""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LN = ROOT / "research" / "layered-networks"
sys.path.insert(0, str(LN))
import compare_d2  # noqa: E402
import seal as sealmod  # noqa: E402
import spec as specmod  # noqa: E402

SPECS = dict(XOR3="xor3.json", ANDOR3="andor3.json", NOT1="not1.json")


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout


def show(ref, path, dest):
    b = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{path}"], capture_output=True).stdout
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b)
    return dest


def main(work, out):
    work = Path(work)
    rows = []
    for k in range(1, 16):
        K = f"K{k:02d}"
        ref = f"origin/evidence/campaign-v6-{K}"
        base = f"research/layered-networks/campaign-v6/results/{K}"
        names = [n for n in git("ls-tree", "--name-only", f"{ref}:{base}").split() if n.split("_")[0] in SPECS and n.count("_") == 1]
        for name in names:
            tag, seed = name.split("_")
            files = set(git("ls-tree", "-r", "--name-only", f"{ref}:{base}/{name}").split())
            rref = f"origin/evidence/campaign-v6-records-{K}"
            rbase = f"research/layered-networks/campaign-v6/records/{K}/{name}/seal"
            sfiles = set(git("ls-tree", "--name-only", f"{rref}:{rbase}").split()) if \
                subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{rref}:{rbase}"]).returncode == 0 else set()
            if f"{name}.json" not in sfiles:
                rows.append(dict(machine=K, instance=name, sealed=False))
                continue
            d = work / K / name
            for sf in (f"{name}.json", "MANIFEST.json", "SHA256SUMS"):
                show(rref, f"{rbase}/{sf}", d / "seal" / sf)
            pred = json.loads((d / "seal" / f"{name}.json").read_text())
            st = json.loads(git("show", f"{ref}:{base}/{name}/status/N0.json")) if "status/N0.json" in files else None
            row = dict(machine=K, instance=name, tag=tag, seed=int(seed), sealed=True, eligible_K0=pred["eligible_K0"],
                       eligible_v5=bool((pred.get("v5") or {}).get("designated_noisy")), room_K3=pred["room_K3"],
                       rounds={})
            s = specmod.load(LN / "specs" / SPECS[tag])
            for n in ("N0", "N1", "N2", "N3"):
                stat = None
                for sf in sorted(f for f in files if f.startswith("status/")):
                    j = json.loads(git("show", f"{ref}:{base}/{name}/{sf}"))
                    if n in j["steps"]:
                        stat = j["steps"][n]["status"]
                if f"{n}/noisy_record.json" not in files:
                    if stat is not None:
                        row["rounds"][n] = dict(step_status=stat, record=False)
                    continue
                f = show(ref, f"{base}/{name}/{n}/noisy_record.json", d / n / "noisy_record.json")
                rec = json.loads(f.read_text())
                off = compare_d2.compare(d / "seal", LN / "specs" / SPECS[tag], f, "auto")
                pl = sealmod.load(d / "seal", rec["tag"], rec["seed"])["prediction"]
                diffs = compare_d2.differences(pl, compare_d2.observed(s, rec)) \
                    if pl is not None and rec.get("status") == "done" else None
                row["rounds"][n] = dict(step_status=stat, record=True, status=rec.get("status"),
                                        noise_seed=rec.get("noise_seed"),
                                        input_spice_sha256=rec.get("input_spice_sha256"),
                                        official_verdict=off["verdict"],
                                        differs=None if diffs is None else bool(diffs),
                                        differences=diffs)
            rows.append(row)
    sel = [r for r in rows if r.get("eligible_v5") and not r.get("room_K3")
           and any(x.get("differs") for n, x in r["rounds"].items() if n != "N0")]
    noisy = [(r["instance"], n, x) for r in sel for n, x in r["rounds"].items() if n != "N0"]
    summary = dict(
        eligible_without_room=sum(1 for r in rows if r.get("eligible_v5") and not r.get("room_K3")),
        selected=sorted(r["instance"] for r in sel),
        selected_by_group={g: sorted(r["instance"] for r in sel if r["tag"] == g) for g in SPECS},
        completed_noisy_rounds=sum(1 for _, _, x in noisy if x.get("status") == "done"),
        differing_rounds=sorted(f"{i} {n}" for i, n, x in noisy if x.get("differs")),
        agreeing_rounds=sorted(f"{i} {n}" for i, n, x in noisy if x.get("differs") is False),
        not_completed_rounds=sorted(f"{i} {n} ({x.get('step_status')})" for i, n, x in noisy
                                    if x.get("status") != "done"),
        missing_rounds=sorted(f"{r['instance']} {n}" for r in sel for n in ("N1", "N2", "N3") if n not in r["rounds"]),
        differing_kinds={f"{i} {n}": sorted({str(d.get('kind', d.get('what', '?'))) if isinstance(d, dict) else str(d)
                                             for d in x["differences"]}) for i, n, x in noisy if x.get("differs")},
        N0_of_selected={r["instance"]: (r["rounds"].get("N0") or {}).get("official_verdict") for r in sel})
    Path(out).write_text(json.dumps(dict(summary=summary, instances=rows), indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(summary, indent=1, sort_keys=True, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
