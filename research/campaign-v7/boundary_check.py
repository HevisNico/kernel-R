"""Campaign v7: the controller-boundary check, mechanical, over the sealed action logs alone.

  boundary_check.py CELLS.json CALIB_ACTIONS.json PLAN.json [TRIM_ACTIONS.json ...]     JSON verdict, exit 0 if ok

CELLS.json: {"cells": [[cell, gate], ...], "a_train": {gate: amplitude}} (from the spec and the overlay).
An action log: {"session": "calib" | "trim", "actions": [...]} as controller.Terminal writes it.

The check passes only if, for every log:
1. FORM: every action is one of the declared actions (reset, levels, gates, probe, latch) with exactly its declared
   fields; the slots are whole (levels, gates, probe, latch in this order); a session starts with a reset; every port
   named exists in the network and is used by its cell's gate; every k is in (0, 1]; every amplitude is finite and > 0;
   the latch read names exactly the probed cells. No other field: an internal voltage cannot appear in a log.
2. CODE: controller.py imports only the modules of ALLOWED_IMPORTS (no simulator, no file or process access): the
   controller can read nothing but what its Terminal returns (A.8, first check).
3. REPLAY: controller.calibrate, run on a terminal that answers each slot with the logged latch bits and nothing else,
   produces the calibration log to the bit; controller.plan of that calibration is the sealed plan (same sha256);
   every trim log is controller.trim of the plan's commands, to the bit.
So the controller's every decision is a function of the latch bits alone (and of the frozen constants, the cells and
their gates' training amplitudes).
"""
import ast
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import controller as C  # noqa: E402

FIELDS = {"reset": set(), "levels": {"k"}, "gates": {"open"}, "probe": {"amps"}, "latch": {"read"}}
SLOT = ("levels", "gates", "probe", "latch")
ALLOWED_IMPORTS = {"hashlib", "json", "math"}
PORTS_USED = {"copy": (1,), "either": (1, 2), "both": (1, 2)}


class ReplayTerminal(C.Terminal):
    """Answers each slot with the next logged latch read; refuses a slot whose probed cells differ."""

    def __init__(self, logged):
        super().__init__()
        self.reads = [a["read"] for a in logged if a["op"] == "latch"]
        self.n = 0

    def _reset(self):
        pass

    def _slot(self, k, open_ports, amps):
        if self.n >= len(self.reads):
            raise RuntimeError("the controller asked for more slots than the log holds")
        r = self.reads[self.n]
        self.n += 1
        cells = sorted({c for c, _ in amps})
        if sorted(r) != cells:
            raise RuntimeError(f"slot {self.n}: probed cells {cells} but the log read {sorted(r)}")
        return dict(r)


def form(actions, cells):
    """The form checks of one log: a list of problems."""
    bad = []
    used = {C.port_key(c, p) for c, g in cells for p in PORTS_USED[g]}
    if not actions or actions[0].get("op") != "reset":
        bad.append("the session does not start with a reset")
    j = 0
    probed = None
    for n, a in enumerate(actions):
        op = a.get("op")
        if op not in FIELDS:
            bad.append(f"action {n}: undeclared op {op!r}")
            continue
        extra = set(a) - FIELDS[op] - {"i", "op"}
        missing = FIELDS[op] - set(a)
        if extra or missing:
            bad.append(f"action {n} ({op}): fields {sorted(extra)} not declared, {sorted(missing)} missing")
            continue
        if a.get("i") != n:
            bad.append(f"action {n}: index {a.get('i')}")
        if op == "reset":
            if j != 0:
                bad.append(f"action {n}: reset inside a slot")
            continue
        if op != SLOT[j]:
            bad.append(f"action {n}: {op} where {SLOT[j]} was due")
            j = 0
            continue
        j = (j + 1) % len(SLOT)
        if op == "levels":
            k = a["k"]
            if not (isinstance(k, float) and 0 < k <= 1):
                bad.append(f"action {n}: k {k!r} not in (0, 1]")
        elif op == "gates":
            for x in a["open"]:
                if x not in used:
                    bad.append(f"action {n}: gate {x} is not a used port")
        elif op == "probe":
            probed = set()
            for x, v in a["amps"].items():
                if x not in used:
                    bad.append(f"action {n}: probe on {x}, not a used port")
                if not (isinstance(v, float) and math.isfinite(v) and v > 0):
                    bad.append(f"action {n}: amplitude {v!r}")
                probed.add(x.split("/")[0])
        elif op == "latch":
            if set(a["read"]) != probed or not all(isinstance(b, bool) for b in a["read"].values()):
                bad.append(f"action {n}: latch read {sorted(a['read'])} is not the probed cells {sorted(probed or ())}")
    if j != 0:
        bad.append("the log ends inside a slot")
    return bad


def imports(path=Path(C.__file__)):
    """The top-level module names controller.py imports (anywhere in the file)."""
    out = set()
    for node in ast.walk(ast.parse(Path(path).read_text())):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            out.add((node.module or "").split(".")[0] if node.level == 0 else ".")
        elif isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("__import__", "open", "exec", "eval"):
            out.add(f"<{node.func.id}>")
    return out


def replay_calib(actions, cells, a_train, single_port=False):
    t = ReplayTerminal(actions)
    cal = C.calibrate(t, cells, a_train, single_port=single_port)
    return cal, t.actions


def check(cells, a_train, calib_log, plan, trim_logs=()):
    """(ok, problems, details)."""
    cells = [tuple(x) for x in cells]
    bad = []
    for name, log in [("calib", calib_log)] + [(f"trim[{i}]", x) for i, x in enumerate(trim_logs)]:
        bad += [f"{name}: {b}" for b in form(log["actions"], cells)]
    bad_imp = sorted(imports() - ALLOWED_IMPORTS)
    if bad_imp:
        bad.append(f"controller.py imports {bad_imp}, outside {sorted(ALLOWED_IMPORTS)}")
    ok_p, why = C.check_plan(plan)
    if not ok_p:
        bad.append(f"plan: {why}")
    details = {}
    try:
        cal, acts = replay_calib(calib_log["actions"], cells, a_train, bool(plan.get("single_port", False)))
        if acts != calib_log["actions"]:
            n = next((i for i, (x, y) in enumerate(zip(acts, calib_log["actions"])) if x != y), min(len(acts), len(calib_log["actions"])))
            bad.append(f"calib: the replayed controller differs from the log at action {n}")
        p2 = C.plan(cal, tau_min=plan.get("tau_min_given", plan.get("tau_min", C.TAU_MIN)))
        details["replayed_plan_sha256"] = p2["sha256"]
        if p2["sha256"] != plan.get("sha256"):
            bad.append("plan: the plan of the replayed calibration is not the sealed plan")
    except RuntimeError as e:
        bad.append(f"calib: replay failed: {e}")
    want = C.commands(plan)
    for i, log in enumerate(trim_logs):
        t = ReplayTerminal(log["actions"])
        try:
            C.trim(t, want)
        except RuntimeError as e:
            bad.append(f"trim[{i}]: replay failed: {e}")
            continue
        if t.actions != log["actions"]:
            bad.append(f"trim[{i}]: the log is not the sealed command stream")
    return not bad, bad, details


def main(cells_path, calib_path, plan_path, *trims):
    cj = json.loads(Path(cells_path).read_text())
    ok, bad, det = check(cj["cells"], cj["a_train"], json.loads(Path(calib_path).read_text()),
                         json.loads(Path(plan_path).read_text()), [json.loads(Path(x).read_text()) for x in trims])
    print(json.dumps(dict(ok=ok, problems=bad, **det), indent=1, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) >= 4 else __doc__)
