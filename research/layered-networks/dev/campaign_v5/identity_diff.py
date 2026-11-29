"""Plan v5, LAUNCHER_DESIGN.md §3.3: campaign.py run vs launch_v5.py run on the same test template, and the diff.
Development only. Needs ngspice, Lean 4.35.0, the PDK and the pinned environment (the environment test session) to run;
the compare mode needs none of them.

  identity_diff.py WORKDIR [PLAN_KEY=K02]                 run both drivers, then compare (writes IDENTITY_DIFF.json)
  identity_diff.py compare ROOT_A ROOT_B OUT.json [U=no]  compare two existing roots only, no simulation

The run builds, with tests/test_campaign.py's Work helpers, two roots of the same plan (K02 = NOT1_6213 by default): A by
`campaign.py run test`, B by `launch_v5.py run test`, each against its own local bare seal remote. U=yes|no says
whether the compared machine is assigned the U control (K02 is not).

THE CRITERION, closed and written before any rerun:
- Default: every file present in both roots is byte-identical. A file that differs is explained only by the rules
  below, pointer by pointer (JSON, RFC 6901 pointers) or line by line (text); one pointer or line not covered by a rule
  is UNEXPECTED. No file is accepted whole.
- The closed list of tolerated differences (RULES), each by (file, pointer) with its class:
  time, root path, campaign block (ENV.json's /campaign and the driver fields), per-driver seal remote, seal log (the
  commit and line of each driver's own seal remote), chained hash, v5 field, outside record_core, U placeholder.
- A chained hash (a sha256 value naming a file) is tolerated only if both values are the sha256 of the same relative
  file in each root AND that file is itself fully explained (identical, or every difference covered): computed, to a
  fixed point, never assumed.
- Text: logs whose only allowed difference is ngspice's progress ("Reference value" lines are removed, nothing else);
  the other step logs are compared after replacing times, pids and the root paths only.
- One-side-only files, closed lists: only in B, B_ONLY; only in A, A_ONLY, which names one entry,
  .seal_log_work/.git/objects/*: the git objects of each driver's own seal remote (each driver commits its own seals to
  its own remote, so each working copy holds commit objects the other does not).
- The positive equalities P1-P10 (POSITIVE) are checked whatever the rules say; the tool fails if one does not hold.
- The run or the compare fails (exit 1) unless UNEXPECTED is 0, SEMANTIC is 0 and P1-P10 are all ok.
"""
import fnmatch
import hashlib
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
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?Z?")
REF_VALUE = re.compile(r"^\s*Reference value\s*:")
U_PLACEHOLDER_WHY = "U of this group runs on another machine"      # campaign.untrained, for a group not assigned U

# ------------------------------------------------------------------------------------------------ the closed lists
TIME_KEY = r"(started|ended|at|utc|[a-z_]*_utc|time|date|computed_utc|built_at|wall_s|cpu_s|seconds|[a-z_]*_seconds|machine_s[a-z_]*|uptime_s|pushed_at[a-z_]*)"
RULES = [  # (file glob, pointer regex, class, why)
    ("ENV.json", r"/campaign(/.*)?", "campaign", "the driver block: launch_v5, its sha256 and steps_provider_sha256 (§3.2)"),
    ("TEMPLATE_CHECK.json", r"/(driver|driver_sha256|steps_provider_sha256)", "campaign", "the driver fields (§3.2)"),
    ("TEMPLATE_CHECK.json", r"/(plan_input_sha256|pins_sha256|pins/.*sha256)", "chained", "hashes of explained files"),
    ("PLAN*.json", r"/campaign/(driver|driver_sha256|steps_provider_sha256)", "campaign", "the driver fields (§3.2)"),
    ("PLAN*.json", r"(/.*)?/(remote|seal_push/remote)", "seal_remote", "each driver's own local seal remote"),
    ("PLAN*.json", r"(/.*)?/(template|template_path|outroot|root|path)", "path", "the root and template paths"),
    ("INVENTORY_START", r"/(at|uptime_s)", "time", "the time"), ("INVENTORY_END", r"/(at|uptime_s)", "time", "the time"),
    ("DONE", r"/.*", "time", "the time"), ("INSTANCES_DONE", r"/.*", "time", "the time"),
    ("DISK_AT_LAUNCH.json", r"/(free_gb|[a-z_]*free[a-z_]*|at)", "time", "the free space and time at launch"),
    ("DISK_AT_LAUNCH.json", r"/(estimate|estimate/.*)", "v5", "launch_v5's estimate"),
    ("kernel_build/KERNEL_BUILD.json", rf"(/.*)?/({TIME_KEY}|path|root|out|dir)", "path_or_time", "build paths and times"),
    ("*/D/kernel/LEANCELL.json", rf"(/.*)?/({TIME_KEY}|path|root|dir)", "path_or_time", "path and seconds"),
    ("*/D/kernel/MANIFEST.json", rf"(/.*)?/({TIME_KEY}|path|root|dir)", "path_or_time", "path and seconds"),
    ("*/D/kernel/MANIFEST.json", r"/.*", "chained", "hashes of the kernel files"),
    ("*/D/cost_d.json", r"/.*", "time", "the cost file: cpu and wall times only"),
    ("*/D/record.json", r"/cost(/.*)?|/scans/wall_s|/scans/solo/wall_s", "outside_core", "outside record_core (P2)"),
    ("*/D/prediction.json", r"/env_sha256|/inverter_gate/source/sha256", "run_hash",
     "the environment's and the inverter gate source's hashes: not reproducible from one run to the next (P2)"),
    ("*/inv/inverter_gate.json", r"/deck|(/.*)?/deck", "path", "the deck's path"),
    ("*/inv/inverter_gate.json", rf"(/.*)?/{TIME_KEY}", "time", "the times"),
    ("*/inv/inverter_gate.json", r"(/.*)?/measure_sha256", "chained", "the hash of MEASURE.json"),
    ("*/inv/n0/runs/*/MEASURE.json", rf"(/.*)?/(machine_s[a-z_]*|{TIME_KEY})", "time", "machine seconds"),
    ("*/inv/n0/runs/*/MEASURE.json", r"(/.*)?/(ngspice_log[a-z_]*|log_sha256|[a-z_]*log[a-z_]*sha256)", "chained",
     "the ngspice.log hashes"),
    ("*/inv/SHA256SUMS", r"line", "chained", "lists the gate's files"),
    ("*/status.json", rf"/steps/[^/]+/({TIME_KEY})", "time", "the steps' times"),
    ("*/status.json", r"/steps/[^/]+/argv/\d+", "path", "the steps' argv: absolute paths"),
    ("*/status.json", r"/steps/[^/]+/outputs/.+", "chained", "output hashes (P10)"),
    ("*/status.json", r"/env_sha256", "chained", "the hash of ENV.json"),
    ("*/status.json", r"/steps/v5(/.*)?", "v5", "launch_v5's v5 step (§9.9)"),
    ("*/seal_push.json", r"/(remote|branch)", "seal_remote", "each driver's own seal remote"),
    ("*/seal_push.json", r"/(commit|line|pushed|pushed_line)", "seal_log", "the commit on each driver's own remote"),
    ("*/seal_push.json", rf"/{TIME_KEY}", "time", "the push time"),
    ("*/seal_push.json", r"/seal_sha256", "chained", "the seal's hash"),
    ("*/N*/SEAL_LOG.json", r"/(commit|line|pushed|branch)", "seal_log", "the commit on each driver's own remote"),
    ("*/N*/SEAL_LOG.json", r"/seal_sha256", "chained", "the seal's hash"),
    ("*/N*/noisy_record.json", r"/seal_log(/.*)?", "seal_log", "the seal log recorded by controls4"),
    ("*/N*/noisy_record.json", r"/cost(/.*)?", "time", "the run's cost"),
    ("*/N*/extract/noisy_record.json", r"/seal_log(/.*)?", "seal_log", "the seal log recorded by controls4"),
    ("*/N*/extract/noisy_record.json", r"/cost(/.*)?", "time", "the run's cost"),
    ("*/N*/extract/extract.json", r"(/.*)?/seal_log(/.*)?", "seal_log", "the seal log of the extracted record"),
    ("*/N*/extract/extract.json", rf"(/.*)?/({TIME_KEY}|date_line)", "time", "the extract's times"),
    ("*/N*/extract/extract.json", r"(/.*)?/[a-z_]*sha256[a-z_]*", "chained", "hashes of explained files"),
    ("*/N*/extract/SHA256SUMS", r"line", "chained", "lists the extract's files"),
    ("*/N*/trace.digest.json", r"/date_line", "time", "the raw's Date line"),
    ("*/N*/trace.digest.json", r"/(raw_sha256|sha256)", "chained", "the raw's hash, under the no-Date rule"),
    ("*/N*/comparison.json", r"(/.*)?/(seal_sha256|seal/sha256)", "chained", "the seal's hash"),
    ("*/N*/comparison.json", r"(/.*)?/(seal_commit|commit|seal_log(/.*)?)", "seal_log", "the seal commit"),
    ("*/seal/*.json", r"/v5(/.*)?|/code/(stage_d7\.py|arrival_bound\.py|eligibility_v5\.py)", "v5",
     "the seal of V5: the v5 fields and stage_d7's three code entries"),
    ("*/seal/*.json", r"/env_sha256|/inverter_gate/source/sha256", "run_hash",
     "the sealed prediction's two run hashes (as D/prediction.json, P2)"),
    ("*/seal/MANIFEST.json", r"/.*", "chained", "hashes of the seal's files"),
    ("*/seal/SHA256SUMS", r"line", "chained", "lists the seal's files"),
    ("*/SHA256SUMS", r"line", "chained", "lists the instance's files"),
    ("SHA256SUMS", r"line", "chained", "lists the root's files"),
    ("SHA256SUMS.instances", r"line", "chained", "lists the instances' sums"),
    (".seal_log_work/seals/*/*.json", r"/v5(/.*)?|/code/(stage_d7\.py|arrival_bound\.py|eligibility_v5\.py)", "v5",
     "the seal of V5, in the seal remote's working copy"),
    (".seal_log_work/seals/*/*.json", r"/env_sha256|/inverter_gate/source/sha256", "run_hash",
     "the sealed prediction's two run hashes"),
    (".seal_log_work/seals/*/MANIFEST.json", r"/.*", "chained", "hashes of the seal's files"),
    (".seal_log_work/seals/*/SHA256SUMS", r"line", "chained", "lists the seal's files"),
    (".seal_log_work/SEALS.txt", r"line", "seal_log", "one line per seal: its hash, commit and time"),
    (".seal_log_work/.git/*", r"file", "seal_log", "the git metadata of each driver's own seal remote"),
    ("RESULT.json", rf"(/.*)?/({TIME_KEY})", "time", "times"),
    ("RESULT.json", r"/campaign(/.*)?", "campaign", "the driver block"),
    ("RESULT.json", r"(/.*)?/(designated_noisy|eligible_v5|noisy_not_run|lost|stopped_for_disk|v5)(/.*)?", "v5",
     "launch_v5's v5 fields"),
    ("RESULT.json", r"/controls/U(/.*)?", "u_placeholder", "U runs on another machine"),
    ("RESULT.json", r"(/.*)?/(root|outroot|path|dir)", "path", "root paths"),
    ("RESULT_INSTANCES.json", rf"(/.*)?/({TIME_KEY})", "time", "times"),
    ("RESULT_INSTANCES.json", r"(/.*)?/(designated_noisy|eligible_v5|v5)(/.*)?", "v5", "launch_v5's v5 fields"),
    ("RESULT_INSTANCES.json", r"(/.*)?/inverter_gate(/.*)?/sha256", "run_hash", "the inverter gate source's hash"),
    ("RESULT_INSTANCES.json", r"(/.*)?/[a-z_]*sha256[a-z_]*", "chained", "hashes of explained files"),
]
TEXT_RAW_LOGS = ["*/D/session.log", "*/N*/session.log", "*/inv/n0/runs/*/*/ngspice.log"]   # only "Reference value"
TEXT_STEP_LOGS = ["*/*.log", "driver*.log", "DRIVER_PID", "DRIVER_PIDS.log", "*/D/kernel/*.log"]  # times, pids, paths
BINARY_NO_DATE = ["*/N*/extract/trace.raw"]                                  # equal once the Date line is removed
B_ONLY = ["JOBS.json", "RUNS_TABLE.tsv", "JOURNAL.jsonl", "*/V5/*", "*/v5.log", "CHECKS.json", "OPS_NOTE.txt",
          "CONTAINER_START.json", "DISK_AT_LAUNCH.json", "chaincheck/*", ".seal_log_work/.git/objects/*"]
A_ONLY = [".seal_log_work/.git/objects/*"]          # the seal remote's git objects: each driver's own commits
STRICT = ["*/deck.spice", "*/N*/input.spice", "*/inv/n0/runs/*/*/trace.txt", "kernel_build/*.olean",
          "*/inv/lean_build/*.olean"]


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


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Compare:
    def __init__(self, A, B, u_assigned=False):
        self.A, self.B, self.u_assigned = Path(A), Path(B), u_assigned
        self.fa = {str(p.relative_to(A)) for p in self.A.rglob("*") if p.is_file()}
        self.fb = {str(p.relative_to(B)) for p in self.B.rglob("*") if p.is_file()}
        self.ia = {}
        self.ib = {}
        for idx, root, fs in ((self.ia, self.A, self.fa), (self.ib, self.B, self.fb)):
            for f in fs:
                idx.setdefault(sha(root / f), set()).add(f)
        la, lb = self.A.name.replace("root_", ""), self.B.name.replace("root_", "")
        self.subs = [(str(self.A), str(self.B)), (la, lb)]

    def norm_b(self, s):
        for x, y in self.subs:
            s = s.replace(y, x)
        return s

    def explained_hash(self, va, vb, rel_of, done):
        """A chained hash: both values hash the same relative file (or the same name relative to rel_of's folder),
        and that file is explained."""
        if not (isinstance(va, str) and isinstance(vb, str) and HEX64.match(va) and HEX64.match(vb)):
            return False, "not a sha256 pair"
        common = (self.ia.get(va) or set()) & (self.ib.get(vb) or set())
        if not common:
            return False, "the two hashes do not name the same file"
        f = sorted(common)[0]
        if done.get(f) is not True:
            return False, f"{f} is not (yet) explained"
        return True, f

    def check_class(self, cls, rel, ptr, va, vb, done):
        if cls == "time":                                        # a number or a string on both sides, of one type
            return (va is not MISSING and vb is not MISSING and type(va) is type(vb)
                    and isinstance(va, (int, float, str)) and not isinstance(va, bool)), None
        if cls == "path":
            return isinstance(va, str) and isinstance(vb, str) and va == self.norm_b(vb), None
        if cls == "path_or_time":
            return (self.check_class("path", rel, ptr, va, vb, done)[0] or
                    self.check_class("time", rel, ptr, va, vb, done)[0]), None
        if cls == "seal_remote":
            return isinstance(va, str) and isinstance(vb, str) and va == self.norm_b(vb), None
        if cls in ("seal_log", "campaign", "outside_core", "run_hash"):
            return va is not MISSING and vb is not MISSING, None
        if cls == "v5":
            return va is MISSING or vb is not MISSING, None          # present in B (v5), or changed v5 content
        if cls == "chained":
            return self.explained_hash(va, vb, rel, done)
        if cls == "u_placeholder":
            return (not self.u_assigned and self.is_placeholder(va) and (vb is MISSING or self.is_placeholder(vb))), None
        return False, None

    @staticmethod
    def is_placeholder(v):
        items = v if isinstance(v, list) else [v]
        return bool(items) and all(isinstance(x, dict) and x.get("ok") is None and x.get("why") == U_PLACEHOLDER_WHY
                                   and set(x) <= {"instance", "ok", "why"} for x in items)

    def rule_for(self, rel, ptr):
        return [(c, why) for g, rx, c, why in RULES if fnmatch.fnmatch(rel, g) and re.fullmatch(rx, ptr)]

    def explain_file(self, rel, done):
        """(explained, [details]) for one file present in both roots and not byte-identical."""
        a, b = self.A / rel, self.B / rel
        if any(fnmatch.fnmatch(rel, g) for g in STRICT):
            return False, [dict(what="must be byte-identical")]
        if any(fnmatch.fnmatch(rel, g) for g in BINARY_NO_DATE):
            import launch_v5
            try:
                same = launch_v5.raw_without_date(a.read_bytes()) == launch_v5.raw_without_date(b.read_bytes())
            except SystemExit as e:
                return False, [dict(what=f"no-Date rule: {e}")]
            return same, [dict(what="compared without its single Date line", equal=same)]
        if any(fnmatch.fnmatch(rel, g) for g in TEXT_RAW_LOGS):
            la = [x for x in a.read_text(errors="replace").splitlines() if not REF_VALUE.match(x)]
            lb = [x for x in b.read_text(errors="replace").splitlines() if not REF_VALUE.match(x)]
            return la == lb, [dict(what="after removing the 'Reference value' lines only", diff=self.text_diff(la, lb))]
        if any(fnmatch.fnmatch(rel, g) for g in TEXT_STEP_LOGS):
            n = lambda s: re.sub(r"\b(pid|PID)[ =:]*\d+", r"\1 <pid>", ISO.sub("<time>", s))
            la = [n(x) for x in a.read_text(errors="replace").splitlines()]
            lb = [n(self.norm_b(x)) for x in b.read_text(errors="replace").splitlines()]
            return la == lb, [dict(what="after replacing times, pids and root paths", diff=self.text_diff(la, lb))]
        if rel.endswith("SHA256SUMS") or rel.endswith("SHA256SUMS.instances") or rel.endswith("SEALS.txt"):
            return self.explain_lines(rel, done)
        if fnmatch.fnmatch(rel, ".seal_log_work/.git/*"):
            r = self.rule_for(rel, "file")
            return bool(r), [dict(what="git metadata of the per-driver seal remote", rule=r[0][1] if r else None)]
        try:
            ja, jb = json.loads(a.read_text()), json.loads(b.read_text())
        except (ValueError, UnicodeDecodeError):
            return False, [dict(what="neither JSON nor a listed text or binary rule")]
        det, ok = [], True
        for ptr, va, vb in leaves(ja, jb):
            rules = self.rule_for(rel, ptr)
            hit = None
            for cls, why in rules:
                good, note = self.check_class(cls, rel, ptr, va, vb, done)
                if good:
                    hit = (cls, why, note)
                    break
            det.append(dict(pointer=ptr, A=va, B=vb, cls=hit[0] if hit else None, why=hit[1] if hit else None,
                            hashes=hit[2] if hit else None))
            ok &= hit is not None
        return ok, det

    def explain_lines(self, rel, done):
        la = (self.A / rel).read_text().splitlines()
        lb = (self.B / rel).read_text().splitlines()
        det, ok = [], len(la) == len(lb)
        for x, y in zip(la, lb):
            if x == y:
                continue
            ha, hb = x.split()[0], y.split()[0]
            if rel.endswith("SEALS.txt"):
                good = bool(self.rule_for(rel, "line"))
            else:
                good = x.split()[1:] == y.split()[1:] and self.explained_hash(ha, hb, rel, done)[0]
            det.append(dict(A=x[:160], B=y[:160], explained=good))
            ok &= good
        return ok, det

    @staticmethod
    def text_diff(la, lb):
        import difflib
        return [ln for ln in difflib.unified_diff(la, lb, "A", "B", lineterm="", n=0)][:200]

    def run(self):
        both = sorted(self.fa & self.fb)
        res = dict(identical=[], explained={}, unexpected={}, only_A=[], only_B=[], positive={})
        for rel in sorted(self.fa - self.fb):
            if any(fnmatch.fnmatch(rel, g) for g in A_ONLY):
                res["only_A"].append(rel)
            else:
                res["unexpected"][rel] = [dict(what="only in A, not in the closed A_ONLY list")]
        for rel in sorted(self.fb - self.fa):
            if any(fnmatch.fnmatch(rel, g) for g in B_ONLY):
                res["only_B"].append(rel)
            else:
                res["unexpected"][rel] = [dict(what="only in B, not in the closed B_ONLY list")]
        done = {}
        for rel in both:
            if (self.A / rel).read_bytes() == (self.B / rel).read_bytes():
                done[rel] = True
                res["identical"].append(rel)
        pending = [r for r in both if r not in done]
        for _ in range(len(pending) + 1):                     # chained hashes: to a fixed point
            changed = False
            for rel in pending:
                if done.get(rel) is True:
                    continue
                ok, det = self.explain_file(rel, done)
                res["explained" if ok else "unexpected"][rel] = det
                if ok:
                    res["unexpected"].pop(rel, None)
                    done[rel] = True
                    changed = True
            if not changed:
                break
        for rel in pending:
            if done.get(rel) is True:
                res["unexpected"].pop(rel, None)
        res["positive"] = self.positive()
        sem = self.semantic()
        res["semantic"] = sem
        res["summary"] = dict(identical=len(res["identical"]), explained=len(res["explained"]),
                              unexpected=len(res["unexpected"]), semantic=len(sem), only_A=len(res["only_A"]),
                              only_B=len(res["only_B"]),
                              positive={k: v["ok"] for k, v in res["positive"].items()})
        return res

    # -------------------------------------------------------------------------------------------- P1-P10
    def j(self, root, rel):
        p = root / rel
        return json.loads(p.read_text()) if p.is_file() else None

    def insts(self):
        return sorted({r.split("/")[0] for r in self.fa & self.fb if r.endswith("/status.json")})

    def positive(self):
        import stage_d
        P = {}
        out = lambda k, ok, **d: P.__setitem__(k, dict(ok=bool(ok), **d))
        for i in self.insts():
            ok = (self.A / i / "deck.spice").read_bytes() == (self.B / i / "deck.spice").read_bytes()
            out("P1 deck.spice", ok, instance=i)
            pa, pb = self.j(self.A, f"{i}/D/prediction.json"), self.j(self.B, f"{i}/D/prediction.json")
            ra, rb = self.j(self.A, f"{i}/D/record.json"), self.j(self.B, f"{i}/D/record.json")
            diffs = [p for p, _, _ in leaves(pa, pb) if p not in ("/env_sha256", "/inverter_gate/source/sha256")]
            core = stage_d.canon(stage_d.record_core(ra)) == stage_d.canon(stage_d.record_core(rb))
            out("P2 D/prediction.json and record_core", not diffs and core and
                pa.get("record_core_sha256") == pb.get("record_core_sha256"), instance=i, other_pointers=diffs,
                record_core_equal=core)
            ga, gb = self.j(self.A, f"{i}/inv/inverter_gate.json"), self.j(self.B, f"{i}/inv/inverter_gate.json")
            gd = [p for p, _, _ in leaves(ga, gb) if not re.fullmatch(rf"(/.*)?/(deck|{TIME_KEY}|measure_sha256)", p)]
            out("P3 inverter_gate.json", not gd, instance=i, other_pointers=gd)
            md = []
            for rel in sorted(r for r in self.fa & self.fb if fnmatch.fnmatch(r, f"{i}/inv/n0/runs/*/MEASURE.json")):
                md += [p for p, _, _ in leaves(self.j(self.A, rel), self.j(self.B, rel))
                       if not re.fullmatch(rf"(/.*)?/(machine_s[a-z_]*|{TIME_KEY}|ngspice_log[a-z_]*|log_sha256|"
                                           r"[a-z_]*log[a-z_]*sha256)", p)]
            traces = [r for r in self.fa | self.fb if fnmatch.fnmatch(r, f"{i}/inv/n0/runs/*/*/trace.txt")]
            tr_ok = all(r in self.fa and r in self.fb and (self.A / r).read_bytes() == (self.B / r).read_bytes()
                        for r in traces)
            out("P4 MEASURE.json and every trace.txt", not md and tr_ok and bool(traces), instance=i,
                other_pointers=md, traces=len(traces))
            kd = []
            for rel in sorted(r for r in self.fa & self.fb if fnmatch.fnmatch(r, f"{i}/D/kernel/*.json")
                              or r == "kernel_build/KERNEL_BUILD.json"):
                kd += [f"{rel}{p}" for p, _, _ in leaves(self.j(self.A, rel), self.j(self.B, rel))
                       if not re.fullmatch(rf"(/.*)?/({TIME_KEY}|path|root|out|dir|[a-z_]*sha256[a-z_]*)", p)]
            olean = all((self.A / r).read_bytes() == (self.B / r).read_bytes()
                        for r in self.fa & self.fb if r.endswith(".olean"))
            out("P5 kernel files", not kd and olean, instance=i, other_pointers=kd)
            nd = []
            for n in range(4):
                rel = f"{i}/N{n}/noisy_record.json"
                if rel in self.fa and rel in self.fb:
                    nd += [f"N{n}{p}" for p, _, _ in leaves(self.j(self.A, rel), self.j(self.B, rel))
                           if not re.fullmatch(r"/(seal_log|cost)(/.*)?", p)]
                rel = f"{i}/N{n}/trace.digest.json"
                if rel in self.fa and rel in self.fb:
                    nd += [f"N{n} digest{p}" for p, _, _ in leaves(self.j(self.A, rel), self.j(self.B, rel))
                           if p not in ("/date_line",)]
            out("P6 noisy records (but seal_log, cost) and digests (but /date_line)", not nd, instance=i,
                other_pointers=nd)
            cd = []
            for n in range(4):
                ca, cb = self.j(self.A, f"{i}/N{n}/comparison.json"), self.j(self.B, f"{i}/N{n}/comparison.json")
                if ca is not None or cb is not None:
                    k = lambda c: ((c or {}).get("verdict"), (c or {}).get("differences"), (c or {}).get("compared"))
                    if k(ca) != k(cb):
                        cd.append(f"N{n}")
            out("P7 comparisons: verdict, differences, compared", not cd, instance=i, differing=cd)
            ins = [r for r in self.fa | self.fb if fnmatch.fnmatch(r, f"{i}/N*/input.spice")]
            ins_ok = all(r in self.fa and r in self.fb and (self.A / r).read_bytes() == (self.B / r).read_bytes()
                         for r in ins)
            ex = []
            for r in sorted(x for x in self.fa & self.fb if fnmatch.fnmatch(x, f"{i}/N*/extract/*")):
                if r.endswith(".json"):
                    ex += [f"{r}{p}" for p, _, _ in leaves(self.j(self.A, r), self.j(self.B, r))
                           if not re.fullmatch(rf"(/.*)?/(seal_log(/.*)?|{TIME_KEY}|date_line|[a-z_]*sha256[a-z_]*)", p)]
            out("P8 N*/input.spice byte-identical, extract/* but seal_log and the Date", ins_ok and not ex, instance=i,
                inputs=len(ins), other_pointers=ex)
            seal_b = self.j(self.B, f"{i}/seal/{i}.json")
            v5 = self.j(self.B, f"{i}/V5/prediction.json")
            strip = None
            if v5 is not None:
                strip = {k: v for k, v in v5.items() if k != "v5"}
                strip["code"] = {k: v for k, v in (strip.get("code") or {}).items()
                                 if k not in ("stage_d7.py", "arrival_bound.py", "eligibility_v5.py")}
            out("P9 B's seal = B's V5, and V5 without /v5 and stage_d7's code entries = B's D/prediction.json",
                seal_b is not None and seal_b == v5 and strip == pb, instance=i)
        ra, rb = self.j(self.A, "RESULT_INSTANCES.json"), self.j(self.B, "RESULT_INSTANCES.json")
        key = lambda r: [{k: x.get(k) for k in ("instance", "eligible_K0", "room_K3", "verdicts", "C0", "C1", "C2", "C3",
                                                "steps", "status")} for x in (r if isinstance(r, list) else
                                                                              (r or {}).get("instances") or [])]
        out("P10 RESULT_INSTANCES: eligible_K0, room_K3, C0-C3 verdicts, step statuses", key(ra) == key(rb),
            A=key(ra), B=key(rb))
        ua = (self.j(self.A, "RESULT.json") or {}).get("controls", {}).get("U")
        P["controls/U of A"] = dict(ok=self.u_assigned is False and (ua is None or self.is_placeholder(ua))
                                    or self.u_assigned and bool(ua) and not self.is_placeholder(ua), A=ua,
                                    assigned_U=self.u_assigned)
        return P

    def semantic(self):
        """status.json: the same steps (v5 apart), the same statuses, and output hashes equal where the output is not
        explained (deck.spice: always)."""
        out = []
        for i in self.insts():
            sa = (self.j(self.A, f"{i}/status.json") or {}).get("steps", {})
            sb = (self.j(self.B, f"{i}/status.json") or {}).get("steps", {})
            ka, kb = set(sa), set(sb) - {"v5"}
            st = lambda s, k: {n: s[n].get("status") for n in k}
            if ka != kb or st(sa, ka) != st(sb, ka):
                out.append(dict(file=f"{i}/status.json", what="steps or statuses differ", A=st(sa, ka), B=st(sb, kb)))
            for n in ka & kb:
                for f, h in (sa[n].get("outputs") or {}).items():
                    hb = (sb[n].get("outputs") or {}).get(f)
                    if f.endswith("deck.spice") and h != hb:
                        out.append(dict(file=f"{i}/status.json", what=f"output {f} of {n} differs", A=h, B=hb))
        return out


def report(res, out):
    Path(out).write_text(json.dumps(res, indent=1, default=str) + "\n")
    s = res["summary"]
    for k, v in res["positive"].items():
        print(f"{k}: {'ok' if v['ok'] else 'FAILED'}")
    print(f"controls/U of A: {json.dumps(res['positive']['controls/U of A']['A'])}")
    for rel, det in res["unexpected"].items():
        print("UNEXPECTED", rel)
        for d in det[:20]:
            print("   ", json.dumps(d, default=str)[:300])
    for x in res["semantic"]:
        print("SEMANTIC", x["file"], x["what"])
    for rel in [r for r in res["explained"] if any(fnmatch.fnmatch(r, g) for g in TEXT_RAW_LOGS + TEXT_STEP_LOGS)]:
        for d in res["explained"][rel]:
            if d.get("diff"):
                print("LOG", rel, *d["diff"][:40], sep="\n    ")
    for rel in ("kernel_build/KERNEL_BUILD.json",) + tuple(r for r in res["explained"] if "/extract/" in r or
                                                           r.endswith("/status.json")):
        if rel in res["explained"]:
            print("EXPLAINED", rel, json.dumps(res["explained"][rel], default=str)[:2000])
    print(f"UNEXPECTED {s['unexpected']}  SEMANTIC {s['semantic']}  identical {s['identical']}  explained "
          f"{s['explained']}  only in A {s['only_A']}  only in B {s['only_B']}")
    return s["unexpected"] == 0 and s["semantic"] == 0 and all(v["ok"] for v in res["positive"].values())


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
    if a[:1] == ["compare"] and len(a) in (4, 5):
        u = len(a) == 5 and a[4] == "U=yes"
        res = Compare(a[1], a[2], u_assigned=u).run()
        sys.exit(0 if report(res, a[3]) else 1)
    if len(a) not in (1, 2) or a[0] == "compare":
        sys.exit(__doc__)
    A, B, rc = run_both(*a)
    res = Compare(A, B, u_assigned=False).run()
    res["runs"] = rc
    ok = report(res, Path(a[0]) / "IDENTITY_DIFF.json") and all(v["rc"] == 0 for v in rc.values())
    sys.exit(0 if ok else 1)
