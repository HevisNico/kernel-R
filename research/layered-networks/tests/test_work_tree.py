"""Work.tree (tests/test_campaign.py) from any working directory, on a branch and on a detached HEAD. Git only, no
simulation; the kit and noise worktrees are not checked here. Run: python3 -B tests/test_work_tree.py"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tests"))
import test_campaign as TC  # noqa: E402

TOP = Path(subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"], capture_output=True,
                          text=True).stdout.strip())


def clone_from(cwd):
    old = os.getcwd()
    os.chdir(cwd)
    try:
        with tempfile.TemporaryDirectory() as d:
            t = TC.Work(Path(d) / "w").tree("x")["tree"]
            head = subprocess.run(["git", "-C", str(t), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            want = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            assert head == want, (cwd, head, want)
            assert (t / "research" / "layered-networks" / "launch_v5.py").exists()
    finally:
        os.chdir(old)


def test_from_the_repository_root():
    clone_from(TOP)


def test_from_inside_layered_networks():
    clone_from(HERE)


def test_from_an_unrelated_folder():
    with tempfile.TemporaryDirectory() as d:
        clone_from(d)


def test_detached_head():
    """A detached clone of this tree (as a test session checks a commit out by sha) gives a test tree at that sha."""
    with tempfile.TemporaryDirectory() as d:
        sha = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        c = Path(d) / "clone"
        assert subprocess.run(["git", "clone", "-q", "--no-checkout", f"file://{TOP}", str(c)]).returncode == 0
        assert subprocess.run(["git", "-C", str(c), "checkout", "-q", "--detach", sha]).returncode == 0
        r = subprocess.run([sys.executable, "-B", "-c", (
            "import sys; sys.path.insert(0, 'research/layered-networks/tests'); import test_campaign as TC, tempfile, "
            "subprocess, pathlib; d = tempfile.mkdtemp(); t = TC.Work(pathlib.Path(d) / 'w').tree('x')['tree']; "
            "print(subprocess.run(['git', '-C', str(t), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip())")],
            cwd=c, capture_output=True, text=True)
        assert r.returncode == 0 and r.stdout.strip() == sha, (r.returncode, r.stdout[-300:], r.stderr[-600:])


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
