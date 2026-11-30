"""Campaign v6: FREEZE_PINS.json for the freeze commit, in the format of the freeze 5d02acce (layered-freeze-pins/1).

  python -B pins_v6.py build OUT.json       writes the pins of this tree (the closure is computed, not listed by hand)
  python -B pins_v6.py closure              prints the closure and why each file is in it, as JSON

The groups:
(a) MUST_BE_PINNED (campaign.py);
(b) the code the campaign runs, imports or reads: the closure of the v6 entry points (ENTRIES), plus
    noise4_gate/sitecustomize.py, which indeck_noise4 puts on the path;
(c) the configuration and specs that closure reads;
(d) the kernel at stage D (stage_d6.py, leancell.py), its Lean sources (campaign.KERNEL_SOURCES), and the Lean gate
    group of 5d02acce;
(e) the inverter kit group of 5d02acce, unchanged.
The closure follows, from each entry: import statements anywhere (module level or in a function) of modules in this
folder, tests/ or noise4_gate/; and string literals naming a .py, .json, .txt, .spice, .lean, .toml or .sh file that
exists relative to the file's folder, this folder or the repository top; with the corrections EXTRA_READ and
NOT_READ. What it no longer reaches of 5d02acce's pins is dropped and listed in against_5d02acce.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TOP = HERE.parent.parent
LN = "research/layered-networks/"
OLD = "5d02acce"
ENTRIES = ("campaign.py", "analysis_v6.py", "draw_v6.py", "records_v6.py", "rules_v6.py", "from_v5.py")
EXTRA_CODE = (LN + "noise4_gate/sitecustomize.py",)
# read through a folder variable or a configuration value, which the literal rule cannot resolve
EXTRA_READ = {"research/circuit/requirements.txt": "read by envcheck_layered.py (CIRCUIT / \"requirements.txt\")",
              "research/circuit/spiceinit.txt": "read by session.py (config.json \"spiceinit\")"}
# a literal the rule resolves to the wrong file: envcheck_layered.py names CIRCUIT / "requirements.txt"
NOT_READ = ("requirements.txt",)
CODE_SUFFIXES = (".py", ".sh")
LITERAL = re.compile(r"""["']([\w./-]+\.(?:py|json|txt|spice|lean|toml|sh))["']""")
G_MUST = "campaign: the driver, the analysis and the template (MUST_BE_PINNED)"
G_CODE = ("code the campaign runs, imports or reads (closure of " + ", ".join(ENTRIES) +
          "; noise4_gate/sitecustomize.py, which indeck_noise4 puts on the path)")
G_CONFIG = "configuration and specs read by that code"
G_KERNEL = ("the kernel at stage D (stage_d6, leancell), its Lean sources (campaign.KERNEL_SOURCES) and the Lean gate "
            "(per-instance gate and its proof)")
G_KIT = "inverter kit (research/inverter-instances d599300d)"


def closure():
    """({file: why}) of what the entries import or name, as paths relative to the repository top."""
    mods = {}
    for d in (HERE, HERE / "tests", HERE / "noise4_gate"):
        for p in sorted(d.glob("*.py")):
            mods.setdefault(p.stem, p)
    why = {LN + e: "entry" for e in ENTRIES}
    todo, seen = [HERE / e for e in ENTRIES], set()
    while todo:
        p = todo.pop()
        if p in seen or not p.is_file():
            continue
        seen.add(p)
        if p.suffix != ".py":
            continue
        t = p.read_text()
        src = str(p.relative_to(TOP))
        names = set()
        for n in re.findall(r"^\s*import\s+([\w, ]+?)(?:\s+as\s+\w+)?\s*(?:#.*)?$", t, re.M):
            names |= {x.strip().split(" ")[0] for x in n.split(",")}
        names |= set(re.findall(r"^\s*from\s+(\w+)\s+import", t, re.M))
        for m in sorted(names):
            q = mods.get(m)
            if q and q not in seen:
                why.setdefault(str(q.relative_to(TOP)), f"imported by {src}")
                todo.append(q)
        for s in LITERAL.findall(t):
            for base in (p.parent, HERE, TOP):
                q = base / s
                if q.is_file():
                    q = q.resolve()
                    if TOP.resolve() in q.parents:
                        r = str(q.relative_to(TOP.resolve()))
                        why.setdefault(r, f"named in {src}")
                        todo.append(TOP / r)
                    break
    out = {str(p.relative_to(TOP)): why[str(p.relative_to(TOP))] for p in sorted(seen)}
    for f in NOT_READ:
        out.pop(f, None)
    for f, w in EXTRA_READ.items():
        out.setdefault(f, w)
    return dict(sorted(out.items()))


def old_pins():
    r = subprocess.run(["git", "-C", str(TOP), "show", f"{OLD}:{LN}FREEZE_PINS.json"], capture_output=True, check=True)
    return json.loads(r.stdout)


def sha(p):
    return hashlib.sha256((TOP / p).read_bytes()).hexdigest()


def build():
    sys.path.insert(0, str(HERE))
    import campaign as CP
    old = old_pins()
    og = old["groups"]
    pick = lambda prefix: [k for k in og if k.startswith(prefix)][0]   # noqa: E731
    clo = closure()
    must = sorted(CP.MUST_BE_PINNED)
    kit = sorted(og[pick("inverter kit")])
    kernel = sorted(set(og[pick("Lean gate")]) | {LN + "stage_d6.py", LN + "leancell.py"} |
                    {f"research/learned-coincidence/{f}" for f in CP.KERNEL_SOURCES})
    taken = set(must) | set(kit) | set(kernel) | {LN + "FREEZE_PINS.json"}
    rest = [f for f in clo if f not in taken]
    code = sorted({f for f in rest if f.endswith(CODE_SUFFIXES)} | set(EXTRA_CODE))
    config = sorted(f for f in rest if not f.endswith(CODE_SUFFIXES))
    groups = {G_MUST: must, G_CODE: code, G_CONFIG: config, G_KERNEL: kernel, G_KIT: kit}
    out = {k: {p: sha(p) for p in v} for k, v in groups.items()}
    files = [p for v in out.values() for p in v]
    if len(files) != len(set(files)):
        raise SystemExit("a file in two groups")
    missing = sorted(p for p in files if not (TOP / p).is_file())
    if missing:
        raise SystemExit(f"pinned files missing: {missing}")
    oldsha = {p: h for v in og.values() for p, h in v.items()}
    new = {p: h for v in out.values() for p, h in v.items()}
    tools = {k: v for k, v in old["tools"].items() if not k.startswith("beacon")}
    tools["kernel_library"] = ("LayeredMonotoneCheckerProofs and its 11 imports, built per machine by campaign.py "
                               "(build_kernel) from the sources pinned here (campaign.KERNEL_SOURCES)")
    head = subprocess.run(["git", "-C", str(TOP), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    return dict(format=old["format"], base=f"research/campaign-v6-freeze, the tree above {head}", count=len(new),
                groups=out, tools=tools,
                against_5d02acce=dict(added=sorted(set(new) - set(oldsha)), removed=sorted(set(oldsha) - set(new)),
                                      changed=sorted(p for p in set(new) & set(oldsha) if new[p] != oldsha[p]),
                                      tools_removed=sorted(set(old["tools"]) - set(tools)),
                                      tools_changed=sorted(k for k in tools if tools[k] != old["tools"].get(k))))


def main(argv):
    if argv == ["closure"]:
        print(json.dumps(closure(), indent=1, sort_keys=True))
        return True
    if argv[:1] == ["build"] and len(argv) == 2:
        d = build()
        Path(argv[1]).write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
        print(json.dumps(dict(count=d["count"], groups={k: len(v) for k, v in d["groups"].items()},
                              against_5d02acce={k: len(v) for k, v in d["against_5d02acce"].items()}), indent=1))
        return True
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
