"""Campaign v6: the old-paths guard. analysis_v5.py and launch_v5.py are present byte-identical from b68fcccc, and
analysis.py is the freeze's; only the functions named in ALLOWED are called (§7). guard() makes every other function
of those modules, and launch_v5's classes, raise, so that a test passing under it proves they are never reached."""
import contextlib
import inspect
import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

ALLOWED = {
    "analysis_v5": {"regenerate_v5", "regen_d6"},
    "launch_v5": {"blocking_checks", "container_id", "uptime_s", "raw_sha256_without_date", "raw_without_date"},
    # analysis.py: the library parts analysis_v6 and regenerate_v5 use (Root and own_check); its verdict paths raise
    "analysis": {"own_check", "canon", "rt", "sha", "refuse", "strip", "parse_utc", "safe"},
}


def guard(*names):
    import importlib
    stack = contextlib.ExitStack()
    for name in names:
        m = importlib.import_module(name)
        for n, o in list(vars(m).items()):
            own = getattr(o, "__module__", None) == name
            if own and (inspect.isfunction(o) or (inspect.isclass(o) and name == "launch_v5")) and n not in ALLOWED[name]:
                def boom(*a, _n=f"{name}.{n}", **k):
                    raise AssertionError(f"the old path {_n} was reached")
                stack.enter_context(mock.patch.object(m, n, boom))
    return stack
