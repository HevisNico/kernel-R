"""Plan v5, LAUNCHER_DESIGN.md §3.3: campaign.py run vs launch_v5.py run on the same test template, and the diff.
Development only. Needs ngspice, Lean 4.35.0, the PDK and the pinned environment (the environment test session) to run;
the compare mode needs none of them.

  identity_diff.py WORKDIR [PLAN_KEY=K02]           run both drivers, then compare (writes WORKDIR/IDENTITY_DIFF.json)
  identity_diff.py compare ROOT_A ROOT_B OUT.json   compare two existing roots only, no simulation

The run builds, with tests/test_campaign.py's Work helpers, two roots of the same plan (K02 = NOT1_6213 by default): A by
`campaign.py run test`, B by `launch_v5.py run test`, each against its own local bare seal remote.

Two parts, and no tolerance rules.

BLOCKING: the scientific equalities only (BLOCKING_CHECKS). The tool exits 1 unless every one holds:
- S0 the same instances in both roots, at least one;
- S1 byte identity of every deck.spice, N*/input.spice, inverter trace.txt, .olean file and D/kernel/*.lean (the
  prediction's Lean file); a file of these kinds present on one side only fails;
- S2 record_core equal (D/record.json);
- S3 D/prediction.json equal except /env_sha256 and /inverter_gate/source/sha256;
- S4 B's seal = B's V5/prediction.json byte for byte, and V5 = B's D/prediction.json except /v5 and the three /code
  entries of stage_d7 (stage_d7.py, arrival_bound.py, eligibility_v5.py);
- S5 inv/inverter_gate.json equal except /deck, the times (TIME_NAMES) and measure_sha256;
- S6 every inverter MEASURE.json equal except the machine times (TIME_NAMES) and the hashes of its logs;
- S7 every N*/noisy_record.json equal except /seal_log and /cost;
- S8 every N*/trace.digest.json equal except /date_line;
- S9 every N*/comparison.json: verdict, differences and compared equal;
- S10 status.json: the same steps (v5 apart) and the same statuses.
A time here is a pointer with a segment in TIME_NAMES, followed by at most one name segment (a run or an inverter).

NON-BLOCKING: the tool LISTS every other difference, with no rule and no verdict: every file on one side only; every
JSON file that is not byte-identical, pointer by pointer (RFC 6901), with both values; every other file that is not
byte-identical, as a line diff (the logs without their "Reference value" lines; a binary file as "binary, differs",
a raw trace also compared without its single Date line).
This includes N*/extract/*, kernel_build/KERNEL_BUILD.json, the whole status.json, the logs, and A's /controls/U,
printed in full. The list is read once and signed; it does not change the exit code.
"""
import difflib
import fnmatch
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))

PY = sys.executable
MISSING = "<absent>"
REF_VALUE = re.compile(r"^\s*Reference value\s*:")
TIME_NAMES = ["started", "ended", "at", "utc", "time", "date", "computed_utc", "built_at", "pushed_at_machine_utc",
              "wall_s", "cpu_s", "seconds", "seconds_total", "machine_s", "uptime_s", "network_op_s", "wall_minutes",
              "job_wall_s", "chain_s", "longest_round_s", "total_s", "longest_instance_s"]
TIME_PTR = re.compile(rf"(/.*)?/({'|'.join(TIME_NAMES)})(/[^/]+)?")
BYTE_IDENTICAL = ["*/deck.spice", "*/N*/input.spice", "*/inv/n0/runs/*/*/trace.txt", "*.olean", "*/D/kernel/*.lean"]
CODE_V5 = ("stage_d7.py", "arrival_bound.py", "eligibility_v5.py")
BLOCKING_CHECKS = ["S0 instances", "S1 byte identity", "S2 record_core", "S3 D/prediction.json", "S4 seal = V5 = D",
                   "S5 inverter_gate.json", "S6 MEASURE.json", "S7 noisy_record.json", "S8 trace.digest.json",
                   "S9 comparisons", "S10 steps and statuses"]


def esc(k):
    return str(k).replace("~", "~0").replace("/", "~1")


def leaves(a, b, ptr=""):
    """Every pointer at which A and B differ (a missing side is MISSING)."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            yield from leaves(a.get(k, MISSING), b.get(k, MISSING), f"{ptr}/{esc(k)}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from leaves(x, y, f"{ptr}/{i}")
    elif a != b:
        yield ptr, a, b


def short(v, n=300):
    s = MISSING if v is MISSING else json.dumps(v, default=str)
    return s if len(s) <= n else s[:n] + "…"


class Compare:
    def __init__(self, A, B):
        self.A, self.B = Path(A), Path(B)
        self.fa = {str(p.relative_to(A)) for p in self.A.rglob("*") if p.is_file()}
        self.fb = {str(p.relative_to(B)) for p in self.B.rglob("*") if p.is_file()}

    def j(self, root, rel):
        p = root / rel
        try:
            return json.loads(p.read_text()) if p.is_file() else None
        except (ValueError, UnicodeDecodeError):
            return None

    def same_bytes(self, rel):
        return rel in self.fa and rel in self.fb and (self.A / rel).read_bytes() == (self.B / rel).read_bytes()

    @staticmethod
    def insts(files):
        return sorted(r.split("/")[0] for r in files if r.count("/") == 1 and r.endswith("/status.json"))

    def json_diffs(self, rel, allowed):
        """The pointers at which rel differs between A and B, minus the allowed ones. A file missing or not JSON on
        either side is one departure."""
        a, b = self.j(self.A, rel), self.j(self.B, rel)
        if a is None or b is None:
            return [f" (missing or not JSON: A {a is not None}, B {b is not None})"]
        return [p for p, _, _ in leaves(a, b) if not allowed(p)]

    # -------------------------------------------------------------------------------------------- BLOCKING
    def blocking(self):
        import stage_d
        S = {}
        put = lambda k, ok, **d: S.__setitem__(k, dict(ok=bool(ok), **d))
        ia, ib = self.insts(self.fa), self.insts(self.fb)
        put("S0 instances", ia == ib and bool(ia), A=ia, B=ib)
        strict = sorted(r for r in self.fa | self.fb if any(fnmatch.fnmatch(r, g) for g in BYTE_IDENTICAL))
        bad = [r for r in strict if not self.same_bytes(r)]
        decks = [r for r in strict if r.endswith("/deck.spice")]
        put("S1 byte identity", not bad and bool(decks), files=len(strict), differing=bad)
        per = {k: [] for k in BLOCKING_CHECKS[2:]}
        for i in sorted(set(ia) & set(ib)):
            ra, rb = self.j(self.A, f"{i}/D/record.json"), self.j(self.B, f"{i}/D/record.json")
            if not (ra is not None and rb is not None and
                    stage_d.canon(stage_d.record_core(ra)) == stage_d.canon(stage_d.record_core(rb))):
                per["S2 record_core"].append(i)
            per["S3 D/prediction.json"] += [f"{i}{p}" for p in self.json_diffs(
                f"{i}/D/prediction.json", lambda p: p in ("/env_sha256", "/inverter_gate/source/sha256"))]
            sb, vb = self.B / i / "seal" / f"{i}.json", self.B / i / "V5" / "prediction.json"
            if not (sb.is_file() and vb.is_file() and sb.read_bytes() == vb.read_bytes()):
                per["S4 seal = V5 = D"].append(f"{i}: B's seal is not V5/prediction.json byte for byte")
            pb, v5 = self.j(self.B, f"{i}/D/prediction.json"), self.j(self.B, f"{i}/V5/prediction.json")
            if pb is None or v5 is None:
                per["S4 seal = V5 = D"].append(f"{i}: D or V5 missing")
            else:
                strip = {k: v for k, v in v5.items() if k != "v5"}
                strip["code"] = {k: v for k, v in (strip.get("code") or {}).items() if k not in CODE_V5}
                per["S4 seal = V5 = D"] += [f"{i}: V5 vs D{p}" for p, _, _ in leaves(pb, strip)]
            per["S5 inverter_gate.json"] += [f"{i}{p}" for p in self.json_diffs(
                f"{i}/inv/inverter_gate.json",
                lambda p: p == "/deck" or bool(TIME_PTR.fullmatch(p)) or bool(re.fullmatch(r"(/.*)?/measure_sha256", p)))]
            for rel in sorted(r for r in self.fa | self.fb if fnmatch.fnmatch(r, f"{i}/inv/n0/runs/*/MEASURE.json")):
                per["S6 MEASURE.json"] += [f"{rel}{p}" for p in self.json_diffs(
                    rel, lambda p: bool(TIME_PTR.fullmatch(p)) or bool(re.fullmatch(r"(/.*)?/[^/]*\.log", p))
                    or bool(re.fullmatch(r"(/.*)?/[a-z_]*log[a-z_]*sha256", p)))]
            for pat, key, allowed in ((f"{i}/N*/noisy_record.json", "S7 noisy_record.json",
                                       lambda p: bool(re.fullmatch(r"/(seal_log|cost)(/.*)?", p))),
                                      (f"{i}/N*/trace.digest.json", "S8 trace.digest.json",
                                       lambda p: p == "/date_line")):
                for rel in sorted(r for r in self.fa | self.fb if fnmatch.fnmatch(r, pat) and r.count("/") == 2):
                    per[key] += [f"{rel}{p}" for p in self.json_diffs(rel, allowed)]
            for rel in sorted(r for r in self.fa | self.fb
                              if fnmatch.fnmatch(r, f"{i}/N*/comparison.json") and r.count("/") == 2):
                ca, cb = self.j(self.A, rel), self.j(self.B, rel)
                k = lambda c: None if c is None else [c.get("verdict"), c.get("differences"), c.get("compared")]
                if ca is None or cb is None or k(ca) != k(cb):
                    per["S9 comparisons"].append(dict(file=rel, A=k(ca), B=k(cb)))
            sa = (self.j(self.A, f"{i}/status.json") or {}).get("steps", {})
            sbs = (self.j(self.B, f"{i}/status.json") or {}).get("steps", {})
            st = lambda s: {n: (v or {}).get("status") for n, v in s.items() if n != "v5"}
            if not st(sa) or st(sa) != st(sbs):
                per["S10 steps and statuses"].append(dict(instance=i, A=st(sa), B=st(sbs)))
        for k, v in per.items():
            put(k, not v and bool(ia), departures=v)
        return S

    # -------------------------------------------------------------------------------------------- NON-BLOCKING
    def listed(self):
        L = {}
        for rel in sorted(self.fa ^ self.fb):
            L[rel] = [dict(what=f"only in {'A' if rel in self.fa else 'B'}")]
        for rel in sorted(self.fa & self.fb):
            a, b = (self.A / rel).read_bytes(), (self.B / rel).read_bytes()
            if a == b:
                continue
            ja, jb = self.j(self.A, rel), self.j(self.B, rel)
            if ja is not None and jb is not None:
                L[rel] = [dict(pointer=p, A=short(x), B=short(y)) for p, x, y in leaves(ja, jb)]
                continue
            try:
                ta, tb = a.decode().splitlines(), b.decode().splitlines()
            except UnicodeDecodeError:
                L[rel] = [dict(what="binary, differs", **self.no_date(rel, a, b))]
                continue
            if rel.endswith(".log"):
                ta, tb = [x for x in ta if not REF_VALUE.match(x)], [x for x in tb if not REF_VALUE.match(x)]
            d = list(difflib.unified_diff(ta, tb, "A", "B", lineterm="", n=0))
            L[rel] = [dict(diff=d[:400], lines=len(d))] if d else [dict(what="differs only in its Reference value lines")]
        return L

    @staticmethod
    def no_date(rel, a, b):
        """A raw trace (N*/extract/trace.raw) is also compared without its single Date line, for the list."""
        if not rel.endswith("trace.raw"):
            return {}
        import launch_v5
        try:
            return dict(equal_without_its_Date_line=launch_v5.raw_without_date(a) == launch_v5.raw_without_date(b))
        except (SystemExit, Exception) as e:            # launch_v5.Refused: not exactly one Date line
            return dict(equal_without_its_Date_line=None, why=str(e))

    def run(self):
        S, L = self.blocking(), self.listed()
        ua = (self.j(self.A, "RESULT.json") or {}).get("controls", {}).get("U", MISSING)
        return dict(blocking=S, listed=L, controls_U_of_A=ua,
                    summary=dict(blocking_ok=all(v["ok"] for v in S.values()),
                                 blocking={k: v["ok"] for k, v in S.items()},
                                 identical=sum(1 for r in self.fa & self.fb if r not in L), listed=len(L),
                                 only_A=len(self.fa - self.fb), only_B=len(self.fb - self.fa)))


def report(res, out):
    Path(out).write_text(json.dumps(res, indent=1, default=str) + "\n")
    for rel, det in res["listed"].items():
        print("LISTED", rel)
        for d in det[:60]:
            print("   ", json.dumps(d, default=str)[:400])
    print("A's /controls/U:", json.dumps(res["controls_U_of_A"], default=str))
    for k, v in res["blocking"].items():
        rest = json.dumps({x: y for x, y in v.items() if x != "ok"}, default=str)[:600]
        print(f"{k}: {'ok' if v['ok'] else 'FAILED ' + rest}")
    s = res["summary"]
    print(f"BLOCKING {'ok' if s['blocking_ok'] else 'FAILED'}  listed {s['listed']} (non-blocking)  identical "
          f"{s['identical']}  only in A {s['only_A']}  only in B {s['only_B']}")
    return s["blocking_ok"]


def run_both(wd, key="K02"):
    import test_campaign as TC
    w = TC.Work(wd)
    tr = w.tree("v5")["tree"]
    lv = Path(tr) / "research" / "layered-networks"
    rows, rc = {}, {}
    for drv, script in (("A_campaign", "campaign.py"), ("B_launch_v5", "launch_v5.py")):
        rem = w.remote(f"identity_{drv}")
        tt = w.template(f"identity_{drv}", rem)
        pl = w.plans(f"identity_{drv}", tr, tt)
        out = Path(wd) / f"root_{drv}"
        p = subprocess.run([PY, "-B", lv / script, "run", "test", tt, pl[key], out], capture_output=True, text=True,
                           cwd=lv)
        rc[drv] = dict(rc=p.returncode, tail=(p.stdout + p.stderr)[-2000:])
        rows[drv] = out
    return rows["A_campaign"], rows["B_launch_v5"], rc


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["compare"] and len(a) == 4:
        res = Compare(a[1], a[2]).run()
        sys.exit(0 if report(res, a[3]) else 1)
    if not a or len(a) > 2 or a[0] == "compare" or (len(a) == 2 and not re.fullmatch(r"(PLAN_KEY=)?K\d+", a[1])):
        sys.exit(__doc__)
    A, B, rc = run_both(a[0], *([a[1].split("=")[-1]] if len(a) == 2 else []))
    res = Compare(A, B).run()
    res["runs"] = rc
    for k, v in rc.items():
        if v["rc"] != 0:
            print(f"RUN {k} exit {v['rc']}:", v["tail"][-600:])
    ok = report(res, Path(a[0]) / "IDENTITY_DIFF.json") and all(v["rc"] == 0 for v in rc.values())
    sys.exit(0 if ok else 1)
