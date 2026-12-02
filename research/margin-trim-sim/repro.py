"""The reproduction check of an untrimmed v6 instance (development only).

  repro.py UNTRIMMED_DIR PUBLISHED_DIR OUT.json

UNTRIMMED_DIR holds D/ (stage_d6.py run, with LAYERED_ENV_SHA256 set to the published env_sha256 and the published
inv/inverter_gate.json) and seal/ (stage_d6.py seal of V5/, after stage_d7.py augment). PUBLISHED_DIR holds the
published D/record.json, seal/MANIFEST.json and seal/<TAG>_<SEED>.json of the same instance (evidence branches).
Checks: the seal file's sha256 equals the published MANIFEST sha256 (byte for byte), record_core_sha256 equal, and
the record core (the record without cost and wall times, stage_d.record_core) equal to the published one. On a
difference, the first differing field is reported.
"""
import hashlib
import json
from pathlib import Path
import sys

LN = Path(__file__).resolve().parent.parent / "layered-networks"
sys.path.insert(0, str(LN))
import stage_d  # noqa: E402


def first_diff(a, b, path=""):
    if type(a) is not type(b):
        return path or "/"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}/{k}"
            d = first_diff(a[k], b[k], f"{path}/{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path} (length {len(a)} vs {len(b)})"
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_diff(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if a == b else path or "/"


def main(udir, pdir, out):
    udir, pdir = Path(udir), Path(pdir)
    man = json.loads((pdir / "seal" / "MANIFEST.json").read_text())
    inst = man["instances"][0]
    name = inst["file"]
    mine_b = (udir / "seal" / name).read_bytes()
    pub_b = (pdir / "seal" / name).read_bytes()
    mine, pub = json.loads(mine_b), json.loads(pub_b)
    core_m = stage_d.record_core(json.loads((udir / "D" / "record.json").read_text()))
    core_p = stage_d.record_core(json.loads((pdir / "D" / "record.json").read_text()))
    r = dict(instance=name[:-5],
             seal_sha256=hashlib.sha256(mine_b).hexdigest(), published_manifest_sha256=inst["sha256"],
             seal_byte_for_byte=hashlib.sha256(mine_b).hexdigest() == inst["sha256"] and mine_b == pub_b,
             seal_first_differing_field=first_diff(mine, pub),
             record_core_sha256=mine["record_core_sha256"], published_record_core_sha256=pub["record_core_sha256"],
             record_core_sha256_equal=mine["record_core_sha256"] == pub["record_core_sha256"],
             record_core_equal=stage_d.canon(core_m) == stage_d.canon(core_p),
             record_core_first_differing_field=first_diff(json.loads(stage_d.canon(core_m)),
                                                          json.loads(stage_d.canon(core_p))),
             substitutions=["LAYERED_ENV_SHA256 = the published env_sha256 (it hashes the machine's ENV.json)",
                            "inv/inverter_gate.json = the published file (it embeds the machine's deck path)"])
    r["ok"] = r["seal_byte_for_byte"] and r["record_core_sha256_equal"] and r["record_core_equal"]
    Path(out).write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
    print(json.dumps(r, indent=1, sort_keys=True))
    return r["ok"]


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:]) else 1)
