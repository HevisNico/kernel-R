"""Coordinator side: fetch the workers' bundles and check them. Development only.

  python3 -I ingest.py pull   TRANSFER DEST     every archive on the transfer/* branches of the private transfer
                                                 repository (clone TRANSFER) not yet in DEST/INGESTED.json
  python3 -I ingest.py fetch  RELEASE_ID DEST   the same from a draft release's assets (not permitted from sessions)
  python3 -I ingest.py unpack ARCHIVE DEST      check and unpack one archive (also used by fetch)

An archive is accepted when its sha256 matches the 16 hex digits in its name and every file listed in its
MANIFEST.json is present with that sha256; it is unpacked under DEST/<worker>/, never over a file that differs.
DEST/INGESTED.json records each archive (name, sha256, worker, jobs, time). The coordinator then commits DEST.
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


def unpack(data, name, dest):
    dest = Path(dest)
    digest = hashlib.sha256(data).hexdigest()
    tag = name.rsplit("_", 1)[-1].split(".")[0]
    if not digest.startswith(tag):
        return dict(ok=False, why=f"sha256 {digest[:16]} does not match the name's {tag}")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:xz") as tar:
        members = {m.name: tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}
    mf = [k for k in members if k.count("/") == 1 and k.endswith("/MANIFEST.json")]   # the bundle's own manifest
    if len(mf) != 1:
        return dict(ok=False, why="no single MANIFEST.json")
    worker = mf[0].split("/")[0]
    manifest = json.loads(members[mf[0]])
    bad = [rel for rel, h in manifest["files"].items()
           if hashlib.sha256(members.get(f"{worker}/{rel}", b"")).hexdigest() != h]
    if bad:
        return dict(ok=False, why=f"files differ from the manifest: {bad[:5]}")
    top = {f"{worker}/STATUS.json", f"{worker}/MANIFEST.json"}      # the bundle's own: kept per bundle
    for path, b in members.items():
        if ".." in Path(path).parts or Path(path).is_absolute() or not path.startswith(f"{worker}/"):
            return dict(ok=False, why=f"unsafe path {path}")
        p = dest / path
        if path in top:
            p = dest / worker / "bundles" / name.replace(".tar.xz", "") / Path(path).name
        if p.exists() and p.read_bytes() != b:
            return dict(ok=False, why=f"{p} exists and differs")
    for path, b in members.items():
        p = dest / path
        if path in top:
            p = dest / worker / "bundles" / name.replace(".tar.xz", "") / Path(path).name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    return dict(ok=True, worker=worker, jobs=manifest["jobs"], sha256=digest, files=len(manifest["files"]))


def record(dest, name, res):
    f = Path(dest) / "INGESTED.json"
    done = json.loads(f.read_text()) if f.exists() else {}
    done[name] = dict(res, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(done, indent=1) + "\n")


def cmd_fetch(release_id, dest):
    done_f = Path(dest) / "INGESTED.json"
    done = json.loads(done_f.read_text()) if done_f.exists() else {}
    assets = json.loads(subprocess.run(["gh", "api", "--paginate", f"repos/{REPO}/releases/{release_id}/assets"],
                                       check=True, capture_output=True, text=True).stdout)
    rows = []
    for a in assets:
        if a["name"] in done:
            continue
        data = subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream",
                               f"repos/{REPO}/releases/assets/{a['id']}"], check=True, capture_output=True).stdout
        res = unpack(data, a["name"], dest)
        if res["ok"]:
            record(dest, a["name"], res)
        rows.append(dict(asset=a["name"], **{k: res[k] for k in ("ok", "why", "worker") if k in res},
                         jobs=len(res.get("jobs", []))))
    print(json.dumps(rows, indent=1))
    return 0 if all(r["ok"] for r in rows) else 1


def cmd_pull(transfer, dest):
    def git(*a, binary=False):
        return subprocess.run(["git", "-C", str(transfer), *a], check=True, capture_output=True,
                              text=not binary).stdout
    git("fetch", "-q", "origin", "+refs/heads/transfer/*:refs/remotes/origin/transfer/*")
    done_f = Path(dest) / "INGESTED.json"
    done = json.loads(done_f.read_text()) if done_f.exists() else {}
    rows = []
    for ref in git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/transfer/").split():
        for path in git("ls-tree", "-r", "--name-only", ref).split():
            name = Path(path).name
            if not name.endswith(".tar.xz") or name in done:
                continue
            res = unpack(git("show", f"{ref}:{path}", binary=True), name, dest)
            if res["ok"]:
                record(dest, name, dict(res, branch=ref, path=path))
                done[name] = True
            rows.append(dict(archive=name, branch=ref, **{k: res[k] for k in ("ok", "why", "worker") if k in res},
                             jobs=len(res.get("jobs", []))))
    print(json.dumps(rows, indent=1))
    return 0 if all(r["ok"] for r in rows) else 1


def cmd_unpack(archive, dest):
    res = unpack(Path(archive).read_bytes(), Path(archive).name, dest)
    if res["ok"]:
        record(dest, Path(archive).name, res)
    print(json.dumps({k: v for k, v in res.items() if k != "jobs"} | {"jobs": len(res.get("jobs", []))}))
    return 0 if res["ok"] else 1


def main(argv):
    if not argv or argv[0] not in ("pull", "fetch", "unpack"):
        print(__doc__)
        return 2
    return {"pull": cmd_pull, "fetch": cmd_fetch, "unpack": cmd_unpack}[argv[0]](*argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
