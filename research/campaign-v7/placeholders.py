"""Campaign v7: the placeholder values (PLACEHOLDERS.json), one source for every value the rehearsal or the freeze
fixes, keyed by the text's placeholder ids (P-n), each null until then.

  values()            the values (dict)
  missing()           the dotted paths still null
  get("a.b")          one value (None while null)
  epsilon()           P-1: the total eps in steps (a Fraction), checked against its components when the rule P-1f is
                      "sum"; None while unset
  plan_mismatches(p)  the plan's keys that differ from their placeholder (campaign mode refuses on any)
"""
from fractions import Fraction
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATH = HERE / "PLACEHOLDERS.json"
EPS_PARTS = ("P-1a_probe", "P-1b_interp", "P-1c_write", "P-1d_reset", "P-1e_noise")   # P-1d: 0 by construction
PLAN_KEYS = dict(tau_min="tau_min_P2", single_port="single_port_P25", eta_k3="eta_k3_P26", d4_bound="d4_bound_P11",
                 time_limits_s="time_limits_s_P37",
                 disk_guard_gb="disk_guard_gb", cores="cores", threads="threads_D13")


def values(path=None):
    return json.loads(Path(path or PATH).read_text())["values"]


def nulls(x, path=""):
    if x is None:
        return [path]
    if isinstance(x, dict):
        return [p for k, v in x.items() for p in nulls(v, f"{path}.{k}" if path else k)]
    return []


def missing(path=None):
    return nulls(values(path))


def get(key, path=None):
    x = values(path)
    for k in key.split("."):
        x = x.get(k) if isinstance(x, dict) else None
    return x


def frac(x):
    return Fraction(str(x))


def epsilon(path=None):
    e = get("epsilon_P1", path) or {}
    if e.get("P-1_total") is None:
        return None
    total = frac(e["P-1_total"])
    if e.get("P-1f_rule") == "sum" and all(e.get(k) is not None for k in EPS_PARTS):
        parts = sum(frac(e[k]) for k in EPS_PARTS)
        if parts != total:
            raise ValueError(f"P-1: the total {total} is not the sum {parts} of its components (rule P-1f: sum)")
    return total


def same(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    try:
        return frac(a) == frac(b)
    except (ValueError, ZeroDivisionError, TypeError):
        return a == b


def plan_mismatches(plan_raw, path=None):
    """[(plan key, plan value, placeholder value)] for the plan keys that have a placeholder and differ from it (a null
    placeholder is reported by missing(), not here)."""
    v = values(path)
    out = []
    for pk, hk in PLAN_KEYS.items():
        want = v.get(hk)
        if want is None or nulls(want) or pk not in plan_raw:      # not fully set: missing() reports it
            continue
        if not same(plan_raw[pk], want):
            out.append((pk, plan_raw[pk], want))
    return out
