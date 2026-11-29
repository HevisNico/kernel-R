"""XOR step 3: D_TIMING.json (format xor-step3-timing/1) from the five published calibration branches. Development only.

  build_timing_step3.py DRAW_STEP3.json CALIB_ROOT D_TIMING.json

CALIB_ROOT/calib_Hn/XOR3_<seed>/COMMANDS.log is read for each drawn seed, on its drawn helper. One attempt per seed:
the stage-D start (the first ISO-8601 UTC time on the line that announces D's start), its wall time (the single
"END D rc=<rc> wall_s=<s>" line), and the end = start + wall. The cause is "done" if rc == 0 and D/record.json and
D/prediction.json both have status "done", else "failed: rc=<rc>, status=<status>". Times are truncated to the second.
H1's aborted launch of 06:42:21Z (calib_H1/aborted_launch_not_used/) is not an attempt (owner's ruling of 06:52:50Z,
LOG_STEP3.md) and is not listed. Nothing else is read.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

draw = json.loads(Path(sys.argv[1]).read_text())
root, out = Path(sys.argv[2]), Path(sys.argv[3])
MON = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def d_start(text):
    for line in text.splitlines():
        if re.search(r"\bD start\b|\bSTART D\b|\bD START\b", line, re.I):
            m = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", line)
            if m:
                return dt.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")
            m = re.search(r"\w{3} (\w{3}) +(\d+) (\d\d):(\d\d):(\d\d) UTC (\d{4})", line)
            if m:
                return dt.datetime(int(m.group(6)), MON[m.group(1)], int(m.group(2)), *map(int, m.group(3, 4, 5)))
    raise SystemExit("no D start line")


att = []
for d in draw["seeds"]:
    sd = root / f"calib_{d['helper']}" / f"XOR3_{d['seed']}"
    C = (sd / "COMMANDS.log").read_text()
    ends = re.findall(r"END D rc=(\d+) wall_s=([\d.]+)", C)
    assert len(ends) == 1, (sd, ends)
    rc, wall = int(ends[0][0]), float(ends[0][1])
    t0 = d_start(C)
    t1 = t0 + dt.timedelta(seconds=wall)
    st = [json.loads((sd / "D" / f).read_text()).get("status") for f in ("record.json", "prediction.json")]
    cause = "done" if rc == 0 and st == ["done", "done"] else f"failed: rc={rc}, status={st}"
    att.append(dict(seed=d["seed"], machine=d["helper"], attempt=1, official=True,
                    d_start_utc=t0.strftime("%Y-%m-%dT%H:%M:%SZ"), d_end_utc=t1.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    d_wall_s=wall, cause=cause, source=f"calib_{d['helper']}/XOR3_{d['seed']}/COMMANDS.log"))
out.write_text(json.dumps(dict(format="xor-step3-timing/1", limit_s=7200, attempts=att), indent=1) + "\n")
for a in att:
    print(a["seed"], a["machine"], a["d_start_utc"], a["d_wall_s"], a["cause"])
