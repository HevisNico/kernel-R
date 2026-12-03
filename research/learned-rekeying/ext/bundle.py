"""Worker side: hand finished jobs to the coordinator, without any git commit. Development only.

  python3 -I bundle.py pack    OUTROOT WORKER PHASE DEST.tar.xz   the finished jobs not packed yet, with a manifest
  python3 -I bundle.py upload  DEST.tar.xz RELEASE_ID             as an asset of the study's draft release
  python3 -I bundle.py summary OUTROOT WORKER PHASE [MAX_BYTES]   compact lines to paste into a message

pack: per run, noisy_record.json, trace.digest.json and its log; per chain, steps.json, D/{record,fit_d,prediction}
.json, V5/prediction.json, seal/*, inv/{inverter_gate,K3_BUDGET}.json, inv/SHA256SUMS, COND_CHECK.json, WRAP_LOG.jsonl
and its log; per group, PREDICTIONS.json and its .sha256; always STATUS.json. MANIFEST.json lists the sha256 of every
file; the archive's own sha256 is printed and also goes into the asset name. OUTROOT/PACKED.json remembers what was
packed, so a job is packed once (a job that ended "failed" or "not completed" is packed too, with its log).
upload: `gh api` POST to uploads.github.com (REST; GraphQL is not available from sessions).
summary: one JSON line per finished job (status, words, each cell's first and last gap in uV, the record's sha256),
for when no upload channel is used; the full records then stay on the worker.
"""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import time

REPO = "HevisNico/kernel-R"
RUN_FILES = ["noisy_record.json", "trace.digest.json"]
CHAIN_FILES = ["steps.json", "D/record.json", "D/fit_d.json", "D/prediction.json", "V5/prediction.json",
               "inv/inverter_gate.json", "inv/K3_BUDGET.json", "inv/SHA256SUMS", "COND_CHECK.json", "WRAP_LOG.jsonl"]


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def finished(out, worker, phase):
    st = json.loads((Path(out) / "STATUS.json").read_text())
    return st, {k: v for k, v in st.items() if not k.startswith("_") and v["status"] in
                ("done", "failed", "not completed")
                and (k.startswith("P1_") if int(phase) == 1 else k.startswith("P2_"))}


def files_of(out, jid):
    out = Path(out)
    fs = [out / "logs" / f"{jid}.log"]
    if jid.startswith("P1_"):
        d = out / jid
        fs += [d / f for f in RUN_FILES]
    else:
        kind = next(k for k in ("chain", "predict", "ref", "mask_or_g1", "mask_out") if jid.endswith("_" + k))
        g = jid[:-len(kind) - 1]
        if kind == "chain":
            d = out / g / "chain"
            fs += [d / f for f in CHAIN_FILES] + sorted((d / "seal").glob("*"))
        elif kind == "predict":
            fs += [out / g / "PREDICTIONS.json", out / g / "PREDICTIONS.json.sha256"]
        else:
            fs += [out / g / kind / f for f in RUN_FILES] + [out / g / f"{kind}.WRAP_LOG.jsonl"]
    return [f for f in fs if f.is_file()]


def cmd_pack(out, worker, phase, dest):
    out = Path(out).resolve()
    st, fin = finished(out, worker, phase)
    packed = json.loads((out / "PACKED.json").read_text()) if (out / "PACKED.json").exists() else {}
    new = sorted(k for k in fin if k not in packed)
    if not new:
        print(json.dumps(dict(packed=0)))
        return 0
    manifest = dict(format="learned-rekeying-ext-bundle/1", worker=worker, phase=int(phase), jobs=new,
                    status={k: fin[k] for k in new}, packed_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    files={})
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:xz") as tar:
        for jid in new:
            for f in files_of(out, jid):
                rel = str(f.relative_to(out))
                b = f.read_bytes()
                manifest["files"][rel] = sha_b(b)
                ti = tarfile.TarInfo(f"{worker}/{rel}")
                ti.size, ti.mtime = len(b), int(f.stat().st_mtime)
                tar.addfile(ti, io.BytesIO(b))
        for name, b in (("STATUS.json", (out / "STATUS.json").read_bytes()),
                        ("MANIFEST.json", (json.dumps(manifest, indent=1) + "\n").encode())):
            ti = tarfile.TarInfo(f"{worker}/{name}")
            ti.size = len(b)
            tar.addfile(ti, io.BytesIO(b))
    data = buf.getvalue()
    Path(dest).write_bytes(data)
    for k in new:
        packed[k] = dict(archive=Path(dest).name, sha256=sha_b(data))
    (out / "PACKED.json").write_text(json.dumps(packed, indent=1) + "\n")
    print(json.dumps(dict(packed=len(new), bytes=len(data), sha256=sha_b(data), dest=str(dest))))
    return 0


def cmd_upload(path, release_id):
    data = Path(path).read_bytes()
    name = f"{Path(path).name.split('.')[0]}_{sha_b(data)[:16]}.tar.xz"
    r = subprocess.run(["gh", "api", "--method", "POST", "-H", "Content-Type: application/x-xz",
                        f"https://uploads.github.com/repos/{REPO}/releases/{release_id}/assets?name={name}",
                        "--input", str(path), "--jq", ".name, .size, .id"], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    return r.returncode


def cmd_summary(out, worker, phase, max_bytes=60000):
    out = Path(out)
    st, fin = finished(out, worker, phase)
    lines = []
    for jid in sorted(fin):
        s = fin[jid]
        row = dict(job=jid, status=s["status"], attempt=s["attempt"])
        rec = next((f for f in files_of(out, jid) if f.name == "noisy_record.json"), None)
        if rec:
            r = json.loads(rec.read_text())
            first, last = r["slots"][0]["u"], r["slots"][-1]["u"]
            row.update(words=r["words"], noise_seed=r.get("noise_seed"), sha256=sha_b(rec.read_bytes()),
                       gap0_uV={c: round((u[0] - u[1]) * 1e6, 1) for c, u in first.items()},
                       gap_end_uV={c: round((u[0] - u[1]) * 1e6, 1) for c, u in last.items()})
        lines.append(json.dumps(row, separators=(",", ":")))
    text, n = "", 0
    for ln in lines:
        if len(text) + len(ln) + 1 > int(max_bytes):
            break
        text += ln + "\n"
        n += 1
    sys.stdout.write(text)
    sys.stderr.write(f"{n} of {len(lines)} lines\n")
    return 0


def main(argv):
    if not argv or argv[0] not in ("pack", "upload", "summary"):
        print(__doc__)
        return 2
    return {"pack": cmd_pack, "upload": cmd_upload, "summary": cmd_summary}[argv[0]](*argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
