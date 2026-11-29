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


STUB = """
import sys, subprocess, tempfile, pathlib
sys.path.insert(0, 'research/layered-networks/tests')
import test_campaign as TC
real = TC.sh
def sh(*a, **k):                    # the kit and noise worktrees are stubbed: this test is about the tree's own clone
    a = [str(x) for x in a]
    if 'worktree' in a and 'add' in a:
        (pathlib.Path(a[a.index('--detach') + 1]) / 'research' / 'circuit').mkdir(parents=True, exist_ok=True)
        return subprocess.CompletedProcess(a, 0, '', '')
    if 'fetch' in a and 'origin' in a and a[-1] != 'origin' and len(a[-1]) == 40 and a[-1] in KIT_NOISE:
        return subprocess.CompletedProcess(a, 0, '', '')
    return real(*a, **k)
import json
t_ = json.loads(open('research/layered-networks/campaign_template.json').read())
KIT_NOISE = (t_['kit_commit'], t_['noise_commit'])
TC.sh = sh
d = tempfile.mkdtemp()
t = TC.Work(pathlib.Path(d) / 'w').tree('x')['tree']
print(subprocess.run(['git', '-C', str(t), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip())
"""


def test_detached_head():
    """A detached checkout of this tree (as a test session checks a commit out by sha): the test tree is cloned by sha,
    at that sha."""
    with tempfile.TemporaryDirectory() as d:
        sha = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        c = Path(d) / "clone"
        assert subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(TOP), str(c)]).returncode == 0
        assert subprocess.run(["git", "-C", str(c), "checkout", "-q", "--detach", sha]).returncode == 0
        assert subprocess.run(["git", "-C", str(c), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True,
                              text=True).stdout.strip() == "HEAD"
        r = subprocess.run([sys.executable, "-B", "-c", STUB], cwd=c, capture_output=True, text=True)
        assert r.returncode == 0 and r.stdout.strip() == sha, (r.returncode, r.stdout[-300:], r.stderr[-600:])


def test_worktree_of_a_bare_repository():
    """This tree checked out as a worktree of a BARE repository (its common dir is the bare repository itself): the
    test tree is cloned from that repository, at this commit."""
    with tempfile.TemporaryDirectory() as d:
        sha = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        bare = Path(d) / "repo.git"
        assert subprocess.run(["git", "clone", "-q", "--bare", "--shared", str(TOP), str(bare)]).returncode == 0
        wt = Path(d) / "checkout"
        assert subprocess.run(["git", "-C", str(bare), "worktree", "add", "-q", "--detach", str(wt), sha],
                              capture_output=True).returncode == 0
        common = subprocess.run(["git", "-C", str(wt), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True).stdout.strip()
        assert Path(common).resolve() == bare.resolve(), common
        r = subprocess.run([sys.executable, "-B", "-c", STUB], cwd=wt, capture_output=True, text=True)
        assert r.returncode == 0 and r.stdout.strip() == sha, (r.returncode, r.stdout[-300:], r.stderr[-600:])

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
