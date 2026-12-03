import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
SCRATCH = Path(sys.argv[2]).resolve()
WORK, FROM_SNAPSHOT, CLONE = SCRATCH / "wt", SCRATCH / "wt-snapshot", SCRATCH / "wt-clone"
REF = "refs/bench/snapshot"
ROWS = []


def git(*args, cwd=REPO, env=None, check=True):
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=check)


def timed(label, fn, runs, before=None, after=None):
    samples = []
    for _ in range(runs):
        if before:
            before()
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
        if after:
            after()
    ROWS.append((label, runs, statistics.median(samples), min(samples), max(samples)))


def remove_worktree(path):
    git("worktree", "remove", "--force", str(path), check=False)
    shutil.rmtree(path, ignore_errors=True)
    git("worktree", "prune")


def reset():
    for path in (WORK, FROM_SNAPSHOT):
        remove_worktree(path)
    shutil.rmtree(CLONE, ignore_errors=True)
    git("update-ref", "-d", REF, check=False)
    SCRATCH.mkdir(parents=True, exist_ok=True)


def dirty(work):
    tracked = [p for p in git("ls-files", "*.ts", cwd=work).stdout.splitlines()][:2000:100]
    for rel in tracked:
        with open(work / rel, "a") as f:
            f.write("\nexport const benchTouched = true;\n")
    for i in range(5):
        (work / f"bench-new-{i}.ts").write_text("export const benchNew = 1;\n")
    return len(tracked) + 5


def snapshot_env(index_copy):
    return {**os.environ, "GIT_INDEX_FILE": str(index_copy)}


def main():
    reset()
    files = len(git("ls-files").stdout.splitlines())
    timed("spawn /usr/bin/true", lambda: subprocess.run(["/usr/bin/true"]), 40)
    timed("git --version", lambda: git("--version"), 40)
    timed("git rev-parse HEAD", lambda: git("rev-parse", "HEAD"), 40)
    timed("git worktree add (checkout HEAD)", lambda: git("worktree", "add", "--detach", str(WORK), "HEAD"), 3,
          before=lambda: remove_worktree(WORK))
    timed("git status, clean tree", lambda: git("status", "--porcelain", cwd=WORK), 9)
    changed = dirty(WORK)
    timed("git status, dirty tree", lambda: git("status", "--porcelain", cwd=WORK), 9)

    real_index = Path(git("rev-parse", "--git-path", "index", cwd=WORK).stdout.strip())
    if not real_index.is_absolute():
        real_index = WORK / real_index
    tmp = Path(tempfile.mkdtemp(dir=SCRATCH)) / "index"
    env = snapshot_env(tmp)
    fresh = lambda: shutil.copyfile(real_index, tmp)
    timed("snapshot: copy index", fresh, 9)
    timed("snapshot: git add -A (temp index)", lambda: git("add", "-A", cwd=WORK, env=env), 9, before=fresh)
    timed("snapshot: git write-tree", lambda: git("write-tree", cwd=WORK, env=env), 9)
    tree = git("write-tree", cwd=WORK, env=env).stdout.strip()
    commit_env = {**os.environ, "GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.invalid",
                  "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.invalid"}
    timed("snapshot: git commit-tree", lambda: git("commit-tree", tree, "-p", "HEAD", "-m", "bench", env=commit_env), 9)
    commit = git("commit-tree", tree, "-p", "HEAD", "-m", "bench", env=commit_env).stdout.strip()
    timed("snapshot: git update-ref", lambda: git("update-ref", REF, commit), 9)

    def whole_snapshot():
        fresh()
        git("add", "-A", cwd=WORK, env=env)
        t = git("write-tree", cwd=WORK, env=env).stdout.strip()
        c = git("commit-tree", t, "-p", "HEAD", "-m", "bench", env=commit_env).stdout.strip()
        git("update-ref", REF, c)
    timed("snapshot: whole (5 steps, 4 git processes)", whole_snapshot, 9)

    timed("git diff --stat HEAD..snapshot", lambda: git("diff", "--stat", "HEAD", commit), 9)
    timed("git worktree add from snapshot", lambda: git("worktree", "add", "--detach", str(FROM_SNAPSHOT), commit), 3,
          before=lambda: remove_worktree(FROM_SNAPSHOT))
    timed("APFS clone of working tree (cp -cR)", lambda: subprocess.run(["cp", "-cR", str(WORK), str(CLONE)], check=True), 3,
          before=lambda: shutil.rmtree(CLONE, ignore_errors=True))
    timed("restore files in place to HEAD", lambda: git("restore", "--source=HEAD", "--worktree", "--", ".", cwd=WORK), 3,
          before=lambda: git("restore", f"--source={commit}", "--worktree", "--", ".", cwd=WORK))
    timed("git worktree remove", lambda: remove_worktree(FROM_SNAPSHOT), 1)
    reset()
    shutil.rmtree(SCRATCH, ignore_errors=True)

    print(f"# repo files={files} changed_files={changed} git={git('--version').stdout.strip()}")
    print("step\truns\tmedian_ms\tmin_ms\tmax_ms")
    for label, runs, med, lo, hi in ROWS:
        print(f"{label}\t{runs}\t{med:.1f}\t{lo:.1f}\t{hi:.1f}")


main()
