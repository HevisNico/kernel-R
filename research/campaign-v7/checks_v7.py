"""Campaign v7: what the analysis reads (one machine at a time, from an OUTROOT or from the published branches) and its
global checks (draft C.10, as in v6 §6 and A.12, with v7's two additions). Descriptive of nothing: each check returns
(ok, [problems]); a failed check can only lower a verdict (analysis_v7 applies it).

THE SOURCES. A machine is read either from its OUTROOT (LocalRoot: RECORD.json, record_push.json, PREFLIGHT.json, the
pair folders with status.json, U_STATUS.json) or from a published tree (PublishedMachine: the record commit's folder
research/campaign-v7/records/<K>/ and the results branch's research/campaign-v7/results/<K>/, the pair folders with
status/<stage>.json, the last stage's status read; the record commit's metadata in .published/<K>.json). Both give the
analysis the same facts, so RESULTS.json is the same byte for byte (E.4). fetch_published(REMOTE, MODE, DEST) builds
a published tree from a fresh clone of every evidence branch of the mode: the one command of E.4 is

  python -B research/campaign-v7/analysis_v7.py published REMOTE MODE OUT.json [draw=DRAW.json] [excluded=EXCLUDED.json]

THE GLOBAL CHECKS (C.10):
- one record: one record commit per machine, one commit above its base, listing every seed of the machine's plan
  with both arms (v6 A.12);
- draw: the plan's draw_sha256 is the published draw's sha256, the draw recomputes from its beacon round and the
  exclusion list (draw_v7, signature verified), each machine's seeds and D4 sample are the draw's split, and the seeds
  analysed are the drawn ones (v6 A.12, check_draw; v7's draw);
- pins: the deck's sha256 and its cells by gate type are P-28's on every seed, the nominal table is P-36's file, the preflight recorded in the
  record commit is the one the driver passed (its sha256), with the freeze commit and the tree pins it checked and, in
  campaign mode, the fixed OUTROOT (C.8);
- limits: the plan's time limits are PLACEHOLDERS.json's;
- record modes: every record has a mode and all are the same (mixed or missing modes fail, never read as test);
- code: every machine ran the same code HEAD, and the analysis's PLACEHOLDERS.json is the one at that HEAD;
- exclusion list: the built final list (excluded_v7) is P-21's (exclusion_sha256_P21);
- order: every network run (N0-N3, the D4 audit) of a seed started after its machine's record commit (the barrier);
- seals: every seal verifies (seal.verify) and regenerates to the byte from its stage D record (v6's regeneration:
  stage_d6 predict, with v7's eta_K3 and D4 bound, then stage_d7 augment), with the Lean kernel build pinned by P-39
  (kernel_build_sha); "ok" means regenerated AND the build matched its pin;
- text: the completed text (read at the commit given to the analysis, text_commit=) differs from the frozen text (read
  at PLACEHOLDERS.json frozen_text_commit, on the plan branch) only inside the spans ⟨P-n ...⟩, [OPEN D-n ...] and
  [SET ...]. The frozen text is the six files of TEXT_FILES (not OPEN_ITEMS.md); frozen_text_sha256 pins it as the
  sha256 of their manifest (text_manifest: one line "<sha256>  <file name>" per file, in TEXT_FILES order, the output
  of `sha256sum` run on the six names in that order). Marker names written in backticks in prose (`⟨P-n⟩`) are
  literal text; a [SET ...] span holds no other span; a stray marker in the frozen text fails the check;
- reruns: every rerun matches C.8 (each attempt found "interrupted" at a resume), at most three per step, every
  attempt published (its moved folders and log), and each finished step with reruns audited (C.8's prefix audit).
The seal, order and reruns checks are per arm (a problem fails that arm: C.1 condition 4); the others are global (a
failure leaves the claim "not established").
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path[:0] = [str(HERE), str(LN)]

ARMS = ("selftrim", "sham")
RECORDS_DIR = "research/campaign-v7/records"
RESULTS_DIR = "research/campaign-v7/results"
STAGES = ("result", "N3", "N2", "N1", "N0", "D4", "stage_d")
MAX_RERUNS = 3
FINISHED = ("done", "failed", "timeout", "rerun audit failed")
PLACEHOLDER = re.compile(r"⟨P-\d+[a-z]?(?![0-9a-z])[^⟨⟩]*⟩|\[OPEN D-\d+(?!\d)[^\[\]]*\]|\[SET(?![A-Za-z])[^\[\]⟨⟩]*\]")
CODE = re.compile(r"`[^`\n]*`")                               # an inline code span in prose: literal, never a marker
STRAY = re.compile(r"⟨P-|\[OPEN|\[SET")                       # a marker opening that is not a whole span
TEXT_DIR = "research/campaign-v7/"
TEXT_FILES = tuple(TEXT_DIR + n for n in ("PREDICTION.md", "APPENDIX_A_CALIBRATION.md", "APPENDIX_B_NETWORK.md",
                                          "APPENDIX_C_RULES.md", "APPENDIX_D_BUDGET.md", "APPENDIX_E_DRAW.md"))


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def when(t):
    """A UTC datetime from an ISO string (driver times end in Z; git's %cI has an offset)."""
    return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(timezone.utc)


def read_json(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.is_file() else None


def read_status(pd):
    """A pair's status: the local status.json, or the last published status/<stage>.json."""
    st = read_json(Path(pd) / "status.json")
    if st is not None:
        return st
    for stage in STAGES:
        st = read_json(Path(pd) / "status" / f"{stage}.json")
        if st is not None:
            return st
    return None


# ================================================================================================ the sources

class LocalRoot:
    """One machine's OUTROOT."""

    def __init__(self, path):
        self.path = Path(path)
        rec = read_json(self.path / "RECORD.json")
        plan = read_json(self.path / "PLAN.json") or {}
        self.machine = (rec or {}).get("machine") or plan.get("machine")
        self.top = self.path

    def record(self):
        return read_json(self.path / "RECORD.json")

    def record_commit(self):
        """The record commit as pushed: its commit, git committer time and parents, read back from the remote at push
        time (record_push.json), the same values a fresh clone gives."""
        rp = read_json(self.path / "record_push.json")
        return None if rp is None else dict(commit=rp["commit"], time=rp.get("commit_time"), parents=rp.get("parents"))

    def preflight_bytes(self):
        f = self.path / "PREFLIGHT.json"
        return f.read_bytes() if f.is_file() else None

    def pairs(self):
        out = {}
        for pd in sorted(p for p in self.path.iterdir() if p.is_dir() and (p / "status.json").is_file()):
            out[int(read_json(pd / "status.json")["seed"])] = pd
        return out

    def status(self, pd):
        return read_json(Path(pd) / "status.json")


class PublishedMachine:
    """One machine read from a published tree (fetch_published)."""

    def __init__(self, tree, machine):
        self.tree, self.machine = Path(tree), machine
        self.records = self.tree / RECORDS_DIR / machine
        self.top = self.tree / RESULTS_DIR / machine

    def record(self):
        return read_json(self.records / "RECORD.json")

    def record_commit(self):
        return read_json(self.tree / ".published" / f"{self.machine}.json")

    def preflight_bytes(self):
        f = self.records / "PREFLIGHT.json"
        return f.read_bytes() if f.is_file() else None

    def pairs(self):
        out = {}
        if not self.top.is_dir():
            return out
        for pd in sorted(p for p in self.top.iterdir() if p.is_dir() and (p / "status").is_dir()):
            st = self.status(pd)
            if st is not None:
                out[int(st["seed"])] = pd
        return out

    def status(self, pd):
        return read_status(pd)


def sources(roots):
    """[source] for ROOTS: an OUTROOT is one LocalRoot; a published tree gives one PublishedMachine per machine it
    holds (records or results)."""
    out = []
    for root in roots:
        root = Path(root)
        pub = [root / RECORDS_DIR, root / RESULTS_DIR]
        if any(p.is_dir() for p in pub):
            ms = sorted({p.name for d in pub if d.is_dir() for p in d.iterdir() if p.is_dir()})
            out += [PublishedMachine(root, m) for m in ms]
        else:
            out.append(LocalRoot(root))
    return out


def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def fetch_published(remote, mode, dest):
    """A published tree in DEST from a fresh clone of every evidence branch of MODE on REMOTE (records and results);
    the record commits' metadata in DEST/tree/.published/<K>.json. Returns DEST/tree."""
    mid = "campaign-v7" if mode == "campaign" else "campaign-v7-rehearsal"
    dest = Path(dest)
    tree = dest / "tree"
    (tree / ".published").mkdir(parents=True, exist_ok=True)
    heads = git("ls-remote", "--heads", str(remote), f"refs/heads/evidence/{mid}-*", cwd=dest).splitlines()
    for line in heads:
        ref = line.split()[1][len("refs/heads/"):]
        m = re.fullmatch(rf"evidence/{re.escape(mid)}-(records-)?(K\d\d)", ref)
        if not m:
            continue
        k, is_rec = m.group(2), bool(m.group(1))
        w = dest / "clones" / ref.replace("/", "_")
        git("clone", "-q", "--single-branch", "--branch", ref, str(remote), str(w), cwd=dest)
        sub = f"{RECORDS_DIR if is_rec else RESULTS_DIR}/{k}"
        if (w / sub).is_dir():
            shutil.copytree(w / sub, tree / sub, dirs_exist_ok=True)
        if is_rec:
            (tree / ".published" / f"{k}.json").write_text(json.dumps(dict(
                commit=git("rev-parse", "HEAD", cwd=w), time=git("show", "-s", "--format=%cI", "HEAD", cwd=w),
                parents=git("rev-list", "--parents", "-n", "1", "HEAD", cwd=w).split()[1:]), indent=1) + "\n")
    return tree


# ================================================================================================ per-arm checks

def arm_of(step):
    return next((a for a in ARMS if step.endswith(f"_{a}")), None)


def reruns_problems(pd, status):
    """{arm: [problems]}: C.10's reruns check for one pair (a shared step's problem goes to both arms)."""
    out = {a: [] for a in ARMS}
    pd = Path(pd)
    steps = status.get("steps", {})
    for name, r in sorted((status.get("reruns") or {}).items()):
        bad = []
        atts = r.get("attempts") or []
        if not atts or len(atts) > MAX_RERUNS or [a.get("attempt") for a in atts] != list(range(1, len(atts) + 1)):
            bad.append(f"{name}: {len(atts)} attempts recorded (1 to {MAX_RERUNS}, numbered from 1)")
        for a in atts:
            if a.get("status") != "interrupted" or not a.get("found_at") or not a.get("rerun_at"):
                bad.append(f"{name}: attempt {a.get('attempt')} is not a platform interruption found at a resume")
            for rel in a.get("moved_to") or []:
                if not (pd / rel).exists():
                    bad.append(f"{name}: attempt {a.get('attempt')}'s {rel} is not published")
            if a.get("log") and not (pd / a["log"]).is_file():
                bad.append(f"{name}: attempt {a.get('attempt')}'s log is not published")
        final = (steps.get(name) or {}).get("status")
        if final in FINISHED and not r.get("audited"):
            bad.append(f"{name}: finished ({final}) without its prefix audit")
        if r.get("audited") and r.get("audit_ok") is False and final != "rerun audit failed":
            bad.append(f"{name}: a failed audit not recorded as 'rerun audit failed'")
        for a in ([arm_of(name)] if arm_of(name) else ARMS):
            out[a] += bad
    return out


def order_problems(status, record_time):
    """{arm: [problems]}: every network run of the pair (N0-N3, the D4 audit) started after the record commit."""
    out = {a: [] for a in ARMS}
    if record_time is None:
        for a in ARMS:
            out[a].append("order: no record commit time")
        return out
    t0 = when(record_time)
    for name, st in sorted((status.get("steps") or {}).items()):
        if re.fullmatch(r"(N[0-3]|D4)_(selftrim|sham)", name) and st.get("started") and when(st["started"]) <= t0:
            out[arm_of(name)].append(f"order: {name} started {st['started']}, before the record commit")
    return out


def seal_problems(pd, arm, status, regen=None):
    """[problems] of ARM's seal: seal.verify, then (REGEN given: a callable (pd, arm) -> (ok, why)) the regeneration
    to the byte. An arm without a done seal step has no seal to check."""
    import contextlib
    import io
    import seal as sealmod
    if (status.get("steps", {}).get(f"seal_{arm}") or {}).get("status") != "done":
        return []
    d = Path(pd) / arm / "seal"
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            ok = d.is_dir() and sealmod.verify(d, quiet=True)
        except Exception:                                       # an unreadable seal is a failed check
            ok = False
    if not ok:
        return ["seal: seal.verify fails"]
    if regen is None:
        return []
    ok, why = regen(pd, arm)
    return [] if ok else [f"seal: {why}"]


# ================================================================================================ global checks

def one_record(src):
    rec, rc = src.record(), src.record_commit()
    if rec is None:
        return [f"{src.machine}: no RECORD.json"]
    bad = []
    if rc is None:
        bad.append(f"{src.machine}: no record commit")
    elif rc.get("parents") != [rec.get("base")]:
        bad.append(f"{src.machine}: the record commit is not one commit above its base")
    plan = rec.get("plan") or {}
    want = sorted(plan.get("seeds") or [])
    have = sorted(r["seed"] for r in rec.get("seeds", []))
    if want and have != want:
        bad.append(f"{src.machine}: RECORD.json lists {have}, the plan {want}")
    for r in rec.get("seeds", []):
        if sorted(r.get("arms", {})) != sorted(ARMS):
            bad.append(f"{src.machine}: {r.get('pair')} does not list both arms")
    return bad


def draw_source_problems(draw, mode, ph):
    """The draw's source against the rule: the campaign is drawn from the drand quicknet beacon alone (its pinned
    chain hash); the commit-hash source is valid only for the rehearsal, from the freeze commit, and only when P-12
    names it (rehearsal_P12.source); a rehearsal from the beacon needs P-12 to name the beacon."""
    import beacon_chain
    import draw_v7
    p12 = (ph.get("rehearsal_P12") or {}).get("source")
    if draw.get("seed_commit"):
        if mode == "campaign":
            return ["the campaign draw is not from the drand quicknet beacon (a commit-hash source)"]
        bad = []
        if draw["seed_commit"] != ph.get("freeze_commit"):
            bad.append(f"the rehearsal's seed commit {draw['seed_commit'][:12]} is not the freeze commit")
        if p12 != draw_v7.COMMIT_SOURCE:
            bad.append(f"P-12 names the source {p12!r}, not the commit-hash source")
        return bad
    if (draw.get("beacon") or {}).get("chain_hash") != beacon_chain.CHAIN_HASH:
        return ["the draw is not from the drand quicknet beacon (chain hash)"]
    if mode != "campaign" and p12 != draw_v7.DRAND_SOURCE:
        return [f"P-12 names the source {p12!r}, not the drand quicknet beacon"]
    return []


def draw_check(srcs, draw_bytes, excluded_bytes, mode, verify=None, ph=None):
    """(ok or None when not given, [problems]): the draw recomputed and matched against every record. The label and
    the size are the pinned ones (draw_v7.sizes_labels: P-38 and N = 60, or P-12 for the rehearsal), never the draw
    file's own; the source follows draw_source_problems; a rehearsal drawn from the freeze commit (P-12's second
    source) is recomputed by draw_from_commit."""
    import draw_v7
    if draw_bytes is None:
        return None, ["no draw given"]
    draw = json.loads(draw_bytes)
    bad = draw_source_problems(draw, mode, ph or {})
    size, label = draw_v7.sizes_labels().get("campaign" if mode == "campaign" else "rehearsal", (None, None))
    if (draw.get("size"), draw.get("label")) != (size, label):
        bad.append(f"the draw's size and label {draw.get('size')}, {draw.get('label')} are not the pinned {size}, {label}")
    try:
        if excluded_bytes is None or sha_bytes(excluded_bytes) != draw.get("excluded_sha256"):
            bad.append("the exclusion list is not the draw's (excluded_sha256)")
        elif draw.get("seed_commit"):
            again = draw_v7.draw_from_commit(mode, draw["seed_commit"], excluded_bytes, len(draw.get("machines") or {}) or 1)
            if again["seeds"] != draw["seeds"]:
                bad.append("the drawn seeds do not recompute from the freeze commit")
        else:
            b = draw["beacon"]
            kw = {} if verify is None else dict(verify=verify)
            rnd, rand = draw_v7.checked_round(dict(round=b["round"], randomness=b["randomness"], signature=b["signature"]),
                                              b["announce_push_time"], **kw)
            seeds, _ = draw_v7.draw_core(rand, rnd, label, draw_v7.load_excluded(excluded_bytes), size)
            if seeds != draw["seeds"]:
                bad.append("the drawn seeds do not recompute")
        if draw.get("d4_audit") != draw_v7.d4_audit(draw["seeds"]):
            bad.append("the D4 sample is not every 6th seed in draw order")
    except (SystemExit, KeyError, ValueError) as e:
        bad.append(f"the draw does not verify: {e}")
    dsha = sha_bytes(draw_bytes)
    held = set()
    for src in srcs:
        plan = (src.record() or {}).get("plan") or {}
        k = src.machine
        if plan.get("draw_sha256") != dsha:
            bad.append(f"{k}: the plan's draw_sha256 is not the published draw's")
        mine = (draw.get("machines") or {}).get(k)
        if plan.get("seeds") != mine:
            bad.append(f"{k}: the plan's seeds are not the draw's split")
        if plan.get("d4_audit") != [s for s in draw.get("d4_audit", []) if s in (mine or [])]:
            bad.append(f"{k}: the plan's D4 sample is not the draw's")
        held |= set(plan.get("seeds") or [])
    if mode == "campaign" and held != set(draw.get("seeds", [])):
        bad.append("the records do not cover every drawn seed")
    return not bad, bad


def pins_check(srcs, ph, mode, repo=None):
    bad = []
    deck = ph.get("deck_P28") or {}
    for src in srcs:
        rec = src.record() or {}
        pf = src.preflight_bytes()
        if pf is None:
            bad.append(f"{src.machine}: no preflight record")
        else:
            if sha_bytes(pf) != rec.get("preflight_sha256"):
                bad.append(f"{src.machine}: PREFLIGHT.json is not the one the record commit names")
            doc = json.loads(pf)
            its = doc.get("items", {})
            for k in ("code.freeze", "kit.files", "noise.files"):
                if k in its and not its[k].get("ok"):
                    bad.append(f"{src.machine}: the preflight's {k} did not pass")
            if mode == "campaign":
                if doc.get("outroot_policy") != "fixed":
                    bad.append(f"{src.machine}: OUTROOT was not the fixed path")
                if ph.get("freeze_commit"):
                    import preflight
                    got = (its.get("code.freeze") or {}).get("got")
                    ok, why = preflight.freeze_ok(repo or HERE.parent.parent, ph["freeze_commit"], got)
                    if not ok:
                        bad.append(f"{src.machine}: the code ran at {got}, not the freeze commit or its completion "
                                   f"commit ({why})")
        for seed, pd in src.pairs().items():
            f = Path(pd) / "deck.spice"
            if deck.get("sha256") and f.is_file() and sha_bytes(f.read_bytes()) != deck["sha256"]:
                bad.append(f"{src.machine}: {Path(pd).name}/deck.spice is not P-28's deck")
            cj = read_json(Path(pd) / "calib" / "CELLS.json")
            if deck.get("cells_by_gate") and cj and "cells" in cj:
                got = {}
                for _, gate in cj["cells"]:
                    got[gate] = got.get(gate, 0) + 1
                if got != deck["cells_by_gate"]:
                    bad.append(f"{src.machine}: {Path(pd).name} has cells by gate {got}, not P-28's")
    if mode == "campaign" and not deck.get("sha256"):
        bad.append("P-28 (the deck's sha256) is not set")
    nt = ph.get("nominal_table_P36") or {}
    if nt.get("file"):
        f = (repo or HERE.parent.parent) / nt["file"]
        if not f.is_file() or sha_bytes(f.read_bytes()) != nt.get("sha256"):
            bad.append("the nominal table is not P-36's file")
    return not bad, bad


def exclusion_check(excluded_bytes, ph):
    """P-21: the built exclusion list (excluded_v7 build final) is the pinned one (exclusion_sha256_P21)."""
    pin = ph.get("exclusion_sha256_P21")
    if not pin:
        return None, ["not checked: the exclusion list's sha256 (P-21) is not pinned"]
    if excluded_bytes is None:
        return False, ["no final exclusion list could be built"]
    if sha_bytes(excluded_bytes) != pin:
        return False, [f"the built exclusion list is not P-21's ({sha_bytes(excluded_bytes)[:12]}, pinned {pin[:12]})"]
    return True, []


def code_check(srcs, ph, ph_at):
    """Every machine ran the same code HEAD (its preflight's code.freeze), and the analysis's PLACEHOLDERS.json
    values are those at that HEAD (PH_AT(head): its values, or None when unreadable)."""
    heads = {}
    for src in srcs:
        pf = src.preflight_bytes()
        heads[src.machine] = (json.loads(pf).get("items", {}).get("code.freeze") or {}).get("got") if pf else None
    got = set(heads.values())
    if not heads:
        return None, ["no records"]
    if None in got:
        return False, [f"no recorded code HEAD on {sorted(k for k, v in heads.items() if v is None)}"]
    if len(got) != 1:
        return False, [f"the machines ran different code HEADs: {heads}"]
    head = got.pop()
    there = ph_at(head) if ph_at else None
    if there is None:
        return False, [f"PLACEHOLDERS.json is not readable at the code HEAD {head}"]
    if there != ph:
        return False, [f"the analysis's PLACEHOLDERS.json is not the one at the code HEAD {head}"]
    return True, []


def modes_check(srcs, mode):
    """Every record has a mode, all the same (and the analysis's MODE when one is given): mixed or missing modes
    fail, they are never read as test."""
    modes = {s.machine: (s.record() or {}).get("mode") for s in srcs}
    if not modes:
        return None, ["no records"]
    got = set(modes.values())
    if None in got or len(got) != 1 or (mode and got != {mode}):
        return False, [f"the record modes are mixed or missing: {modes}" + (f" (analysis mode {mode})" if mode else "")]
    return True, []


def limits_check(srcs, ph):
    want = ph.get("time_limits_s_P37")
    import placeholders as PH
    if want is None or PH.nulls(want):
        return None, ["not checked: the time limits are placeholders"]
    bad = []
    for src in srcs:
        got = ((src.record() or {}).get("plan") or {}).get("time_limits_s")
        if not PH.same(got or {}, want):
            bad.append(f"{src.machine}: the plan's time limits are not PLACEHOLDERS.json's")
    return not bad, bad


def text_manifest(frozen):
    """The frozen text's manifest (FROZEN: {path: text}, every file of TEXT_FILES) and its sha256, the value pinned in
    frozen_text_sha256: one line "<sha256>  <file name>" per file, in TEXT_FILES order (what `sha256sum` prints)."""
    m = "".join(f"{sha_bytes(frozen[n].encode())}  {n.rsplit('/', 1)[-1]}\n" for n in TEXT_FILES)
    return m, sha_bytes(m.encode())


def text_pattern(frozen):
    """(regex, problems): the frozen text with every span (outside inline code) a lazy group, the rest literal."""
    rx, bad, pos = [], [], 0
    for m in re.finditer(CODE.pattern + "|" + PLACEHOLDER.pattern, frozen):
        lit = frozen[pos:m.start()]
        if STRAY.search(lit):
            bad.append(f"a malformed marker near: {lit[STRAY.search(lit).start():][:40]!r}")
        rx.append(re.escape(lit))
        rx.append(re.escape(m.group()) if m.group().startswith("`") else "(.*?)")
        pos = m.end()
    lit = frozen[pos:]
    if STRAY.search(lit):
        bad.append(f"a malformed marker near: {lit[STRAY.search(lit).start():][:40]!r}")
    rx.append(re.escape(lit))
    return "".join(rx), bad


def text_check(frozen, completed, pin):
    """FROZEN, COMPLETED: {path: text} over TEXT_FILES; PIN: frozen_text_sha256 (text_manifest). (ok or None,
    [problems])."""
    if not pin:
        return None, ["not checked: the frozen text's sha256 is not pinned"]
    missing = [n for n in TEXT_FILES if frozen.get(n) is None]
    if missing:
        return False, [f"the frozen text is incomplete: {missing}"]
    if text_manifest(frozen)[1] != pin:
        return False, ["the frozen text is not the pinned one (manifest sha256)"]
    bad = []
    for name in TEXT_FILES:
        rx, malformed = text_pattern(frozen[name])
        bad += [f"{name}: {p}" for p in malformed]
        c = completed.get(name)
        if c is None:
            bad.append(f"{name}: no completed text")
        elif not re.fullmatch(rx, c, flags=re.S):
            bad.append(f"{name}: the completed text differs outside the placeholders and the decision switches")
    return not bad, bad


def kernel_build_sha(path):
    """P-39: the sha256 identifying a Lean kernel build: of its manifest, the sorted (relative path, file sha256) list."""
    p = Path(path)
    rows = sorted((str(f.relative_to(p)), sha_bytes(f.read_bytes())) for f in p.rglob("*") if f.is_file())
    return sha_bytes(json.dumps(rows).encode())


def regen_state(kernel_build, pin):
    """(regenerate?, dict(ok, problems)) of the seal-regeneration check: the build given and equal to P-39 (ok), given
    but not P-39's (failed, nothing regenerated), not given (not run), or P-39 unset (regenerated, ok None: a pin
    missing)."""
    if not kernel_build:
        return False, dict(ok=None, problems=["not run: no Lean kernel build given"])
    got = kernel_build_sha(kernel_build)
    if pin is None:
        return True, dict(ok=None, problems=[f"regenerated, but P-39 (the kernel build's sha256) is not pinned: {got}"])
    if got != pin:
        return False, dict(ok=False, problems=[f"the kernel build is not P-39's ({got[:12]}, pinned {pin[:12]}): not run"])
    return True, dict(ok=True, problems=[])


def global_checks(srcs, ph, mode, draw_bytes=None, excluded_bytes=None, text=None, verify=None, regen=None,
                  repo=None, ph_at=None, given_mode=None):
    """[dict(check, ok, problems)]: ok True, False, or None (not checked, said why). TEXT: (frozen, completed, pin);
    PH_AT(head): PLACEHOLDERS.json's values at a commit (code_check); GIVEN_MODE: the mode the analysis was given."""
    rows = [dict(check="one record", ok=None, problems=[])]
    one = [p for s in srcs for p in one_record(s)]
    rows[0].update(ok=not one, problems=one)
    ok, bad = modes_check(srcs, given_mode)
    rows.append(dict(check="record modes", ok=ok, problems=bad))
    ok, bad = code_check(srcs, ph, ph_at)
    rows.append(dict(check="code", ok=ok, problems=bad))
    ok, bad = draw_check(srcs, draw_bytes, excluded_bytes, mode, verify, ph)
    rows.append(dict(check="draw", ok=ok, problems=bad))
    ok, bad = exclusion_check(excluded_bytes, ph)
    rows.append(dict(check="exclusion list", ok=ok, problems=bad))
    ok, bad = pins_check(srcs, ph, mode, repo)
    rows.append(dict(check="pins", ok=ok, problems=bad))
    ok, bad = limits_check(srcs, ph)
    rows.append(dict(check="limits", ok=ok, problems=bad))
    ok, bad = text_check(*(text or ({}, {}, None)))
    rows.append(dict(check="text", ok=ok, problems=bad))
    rows.append(dict(check="seal regeneration", **(regen or dict(ok=None, problems=["not run: no Lean kernel build given"]))))
    return rows


def lowers_claim(rows, mode):
    """The global checks that fail (ok False), and in campaign mode those not run (ok None): each leaves the claim
    'not established'."""
    return [r["check"] for r in rows if r["ok"] is False or (mode == "campaign" and r["ok"] is None)]
