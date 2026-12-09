"""Campaign v7: the blocking preflight (draft C.8), the driver's first step on each machine, before any pair starts.

  preflight.py PLAN.json OUTROOT [MODE] the checks, as JSON; exit 0 if every item passes (writes nothing); MODE is
                                        the driver's (campaign, the default, or test)

Items (each dict(ok, want, got)):
  env.<name>        envcheck_layered4's checks (numpy, ngspice binary sha256, the main tree's pdk commit, lean, the
                    lean binary, python 3.13.18);
  <tree>.commit     the kit and noise worktrees: HEAD at the plan's pinned commit and clean (no tracked file changed,
                    so every tracked file - the deck templates, the inverter instances, noise4_budget.json - is the
                    pinned one);
  <tree>.pdk        the tree's research/circuit/pdk resolves to a SKY130 model checkout at config.json's pdk_commit,
                    clean (the model files are the pinned ones);
  <tree>.files      the files the steps read from the tree (the kit's inverter instances, the noise budget) exist and
                    equal their pinned sha256 (PLACEHOLDERS.json tree_pins; without a pin, campaign mode refuses and
                    test mode records them);
  code.freeze       the v7 code commit (this tree's HEAD, clean) is the pinned freeze commit (PLACEHOLDERS.json
                    freeze_commit, a placeholder until the freeze; test mode passes without it), or the completion
                    commit, whose diff from it touches only research/campaign-v7/PLACEHOLDERS.json;
  disk              free space at OUTROOT >= the plan's disk_guard_gb;
  outroot           THE NEUTRAL OUTROOT: in campaign mode OUTROOT must be exactly /srv/campaign-v7/out (OUTROOT), the
                    same on every machine, as a real directory or mount point (its resolved path is that path, since
                    the driver resolves OUTROOT): the steps write OUTROOT's path into files whose bytes are hashed and
                    published (the inverter gate's deck, the kernel check's manifest), which then carry only this
                    fixed prefix. Test mode may use another OUTROOT; PREFLIGHT.json then records "outroot_policy":
                    "test-override" (else "fixed").
No item names a local path (PREFLIGHT.json is published): a tree is named by its item and identified by its commit,
the pdk link by `linked` and the commit of the checkout it resolves to.

run(plan_raw, root): if an item fails, nothing is written but a line of OUTROOT/PREFLIGHT_LOG.jsonl, and the driver
stops (Refused) naming the failing items: no step runs and nothing is published; the machine is fixed and relaunched.
The first passing preflight is written once to OUTROOT/PREFLIGHT.json and goes into the record commit (records_v7),
so a resumed driver adds a log line but leaves the recorded preflight, and so the record, unchanged.
After a passed preflight the rules stay as they were: a failed step is a result, the only reruns are D-5's.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))
sys.path.insert(0, str(HERE))

PREFLIGHT = "PREFLIGHT.json"
LOG = "PREFLIGHT_LOG.jsonl"
FORMAT = "campaign-v7-preflight/1"
OUTROOT = "/srv/campaign-v7/out"                                 # the neutral OUTROOT of campaign mode
TREE_FILES = dict(kit_tree=["research/circuit/inverter/instances"],
                  noise_tree=["research/layered-networks/noise4_budget.json"])


class Refused(SystemExit):
    pass


def _git(tree, *a):
    r = subprocess.run(["git", "-C", str(tree), *a], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def head_clean(tree):
    """(HEAD or None, clean): clean = no tracked file modified, staged or deleted (untracked files, such as the pdk
    link, do not count)."""
    if not Path(tree).is_dir():
        return None, False
    head = _git(tree, "rev-parse", "HEAD")
    st = _git(tree, "status", "--porcelain", "--untracked-files=no")
    return head, st == ""


def tree_sha(path):
    """sha256 of a file, or of a folder's sorted (relative path, file sha256) list."""
    p = Path(path)
    if p.is_file():
        return hashlib.sha256(p.read_bytes()).hexdigest()
    rows = sorted((str(f.relative_to(p)), hashlib.sha256(f.read_bytes()).hexdigest()) for f in p.rglob("*") if f.is_file())
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def free_gb(path):
    p = Path(path)
    while not p.exists():
        p = p.parent
    return shutil.disk_usage(p).free / 1e9


def env_checks():
    import envcheck_layered4 as E4
    return E4.checks()


def pdk_commit():
    return json.loads((LN / "config.json").read_text())["circuit"]["pdk_commit"]


def outroot_item(root, mode):
    """The neutral OUTROOT item (module docstring); its POLICY is "fixed" or "test-override"."""
    fixed = Path(root).resolve() == Path(OUTROOT)
    return dict(ok=fixed or mode == "test", want=OUTROOT if mode != "test" else f"{OUTROOT} or a test override",
                got="the fixed path" if fixed else "another path", policy="fixed" if fixed else "test-override")


COMPLETION_PATH = "research/campaign-v7/PLACEHOLDERS.json"    # the post-freeze values
DRAWS_DIR = "research/campaign-v7/draws/"                       # the draw, committed after the announce


def completion_path(name):
    return name == COMPLETION_PATH or (name.startswith(DRAWS_DIR) and "/" not in name[len(DRAWS_DIR):])


def freeze_ok(repo, freeze, head):
    """(ok, why): HEAD is the freeze commit, or a commit whose diff from it is empty or touches only
    PLACEHOLDERS.json and draws/* (the completion commit, which fills the post-freeze values, freeze_commit itself
    included, and the draw committed after the announce, before the machines run; C.8)."""
    if head == freeze:
        return True, None
    names = _git(repo, "diff", "--name-only", freeze, head) if head else None
    if names is None:
        return False, f"the freeze commit {freeze} or {head} is not in this repository"
    other = [n for n in names.splitlines() if not completion_path(n)]
    if not other:
        return True, None
    return False, f"{head} differs from the freeze commit in {other[:5]}, not only {COMPLETION_PATH} and {DRAWS_DIR}*"


def code_item(mode, freeze=None, code=None):
    """The v7 code commit (this tree's HEAD, clean) against the pinned freeze commit (PLACEHOLDERS.json freeze_commit,
    null until the freeze): campaign mode needs a clean tree at the freeze commit or at its completion commit
    (freeze_ok); test mode passes without a pin."""
    head, clean = head_clean(code or HERE)
    if freeze is None:
        return dict(ok=mode == "test", want="the pinned freeze commit (not pinned yet)", got=head, clean=clean)
    ok, why = freeze_ok(code or HERE, freeze, head)
    return dict(ok=bool(ok and clean), want=f"{freeze} or its completion commit", got=head, clean=clean,
                **({"why": why} if why else {}))


def items(plan_raw, root, env=None, want_pdk=None, mode="campaign", pins=None, freeze=None, code=None):
    """{item: dict(ok, want, got, ...)}. MODE: the driver's mode (campaign or test). PINS: {kit, noise: {file:
    sha256}} and FREEZE: the freeze commit, both read from PLACEHOLDERS.json when not given."""
    import placeholders
    pins = placeholders.get("tree_pins") if pins is None else pins
    freeze = placeholders.get("freeze_commit") if freeze is None else freeze
    out = {f"env.{k}": dict(ok=bool(v.get("ok")), want=v.get("want"), got=v.get("got")) for k, v in (env or env_checks)().items()}
    out["outroot"] = outroot_item(root, mode)
    out["code.freeze"] = code_item(mode, freeze, code)
    want_pdk = want_pdk or pdk_commit()
    for key, ck in (("kit_tree", "kit_commit"), ("noise_tree", "noise_commit")):
        name = key.split("_")[0]
        tree = Path(plan_raw[key])
        head, clean = head_clean(tree)
        out[f"{name}.commit"] = dict(ok=head is not None and head == plan_raw[ck] and clean, want=plan_raw[ck],
                                     got=head, clean=clean)
        link = tree / "research" / "circuit" / "pdk"
        real = link.resolve() if link.exists() else None
        ph, pclean = head_clean(real) if real else (None, False)
        if real is not None and ph == head:                          # a plain folder inside the tree, not a checkout
            ph = None
        out[f"{name}.pdk"] = dict(ok=ph == want_pdk and pclean, want=want_pdk, got=ph, clean=pclean,
                                  linked=real is not None)
        files = {}
        for rel in TREE_FILES[key]:
            p = tree / rel
            files[rel] = tree_sha(p) if p.exists() else None
        pin = (pins or {}).get(name)
        present = all(v is not None for v in files.values())
        if pin is None:                                              # no pin yet: campaign mode refuses, test notes it
            out[f"{name}.files"] = dict(ok=present and mode == "test", want="present, at the pinned sha256 (no pin)",
                                        got=files)
        else:
            out[f"{name}.files"] = dict(ok=present and files == pin, want=pin, got=files)
    have = free_gb(root)
    out["disk"] = dict(ok=have >= float(plan_raw["disk_guard_gb"]), want=f">= {plan_raw['disk_guard_gb']} GB",
                       got=f"{have:.1f} GB")
    return out


def failing(its):
    return sorted(k for k, v in its.items() if not v["ok"])


def run(plan_raw, root, env=None, want_pdk=None, mode="campaign", pins=None, freeze=None, code=None):
    """The blocking preflight of one driver start (MODE: the driver's). Returns the recorded (first passing)
    preflight; raises Refused."""
    root = Path(root)
    its = items(plan_raw, root, env, want_pdk, mode, pins, freeze, code)
    bad = failing(its)
    doc = dict(format=FORMAT, machine=plan_raw["machine"], at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               ok=not bad, failing=bad, mode=mode, outroot_policy=its["outroot"]["policy"], items=its)
    root.mkdir(parents=True, exist_ok=True)
    with (root / LOG).open("a") as fh:
        fh.write(json.dumps(doc, sort_keys=True) + "\n")
    if bad:
        why = "; ".join(f"{k} (want {its[k]['want']}, got {its[k]['got']})" for k in bad)
        if "outroot" in bad:
            why += (f". OUTROOT {root} resolves to {root.resolve()}: campaign mode requires exactly {OUTROOT}, a real"
                    f" directory or mount point (not a symlink), the same on every machine, so that no published file"
                    f" names a machine's own path")
        raise Refused("refused: the preflight fails: " + why + ": nothing was run or published")
    f = root / PREFLIGHT
    if not f.exists():
        f.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return json.loads(f.read_text())


def main(plan_path, root, mode="campaign"):
    its = items(json.loads(Path(plan_path).read_text()), root, mode=mode)
    print(json.dumps(dict(ok=not failing(its), failing=failing(its), items=its), indent=1, sort_keys=True))
    return 0 if not failing(its) else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) in (3, 4) else __doc__)
