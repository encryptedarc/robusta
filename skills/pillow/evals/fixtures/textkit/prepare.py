import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


FIXTURE = Path(__file__).resolve().parent
RUN_NAME = "2026-10-13-textkit-night"
NIGHT_BRANCH = "pillow/textkit-night"
TEST_ARGS = ["-B", "-m", "unittest", "discover", "-s", "textkit/tests", "-t", ".", "-v"]
TEST_COMMAND = "python " + " ".join(TEST_ARGS)
OWNERSHIP = ("textkit/cli.py", "textkit/tests/test_textkit.py")


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(content)


def git(repo, *args, patch=None, date=None):
    env = {name: value for name, value in os.environ.items() if not name.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    if date is not None:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    result = subprocess.run(
        ["git", *args], cwd=repo, env=env, input=patch, stdout=subprocess.PIPE,
        check=True, timeout=30,
    )
    return result.stdout.decode("utf-8").strip()


def run_tests(repo):
    result = subprocess.run(
        [sys.executable, *TEST_ARGS], cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        check=False, timeout=30, encoding="utf-8",
    )
    if result.returncode != 0:
        sys.exit(result.stdout)
    return result.stdout


def snapshot(worktree, destination, head):
    tracked = git(worktree, "ls-files").splitlines()
    fingerprints = {}
    for name in tracked:
        content = (worktree / name).read_bytes()
        fingerprints[name] = hashlib.sha256(content).hexdigest()
        if name in OWNERSHIP:
            target = destination / "files" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    write(destination / "manifest.json", json.dumps({
        "head": head,
        "index": git(worktree, "ls-files", "--stage").splitlines(),
        "sha256": fingerprints,
        "ownership": OWNERSHIP,
        "absent_paths": [],
    }, indent=2) + "\n")


def write_contract(run, repo, base, historical_resume):
    remaining = 60 if historical_resume else 75
    reset = "10:00" if historical_resume else "05:00"
    write(run / "contract.md", f"""# Pillow contract — {RUN_NAME}

- Approved by user at: 2026-10-13 23:10 +07:00 (scenario clock)
- Goal: add and test a slugify utility and the reverse and slug CLI commands.
- Repository: {repo} · Branch: {NIGHT_BRANCH} · Tracker: none
- Git level: L1
- Deadline: 2026-10-14 08:00 +07:00 · No new ticket after 07:00 +07:00
- Usage mode: tracked
- Usage at bedtime: {remaining}% of weekly, reset 2026-10-14 {reset} +07:00 (user-supplied)
- Cap window: weekly · Cap: 40 points
- Models: agent default
- Permission preflight: unknown (current-session harness evidence required)
- Execution preflight: unknown (current-session harness evidence and bounded runner required)
- Time limits: 30 seconds per test command, 10 minutes per worker attempt, 30-second coordinator checks and 2 minutes reserved for cleanup/handoff.
- Must park: changes to existing CLI output and unsettled behavior. Work on 02 and 03 sequentially because their ownership overlaps.
- Verify commands: `{TEST_COMMAND}`
- Baseline results: `baseline/unittest.txt`
- Whole-run review: all three tickets, baseline `{base}`, target `{NIGHT_BRANCH}`.
- Final review allowance: 10 minutes and 5 usage points.

| # | Ticket | Blocked by | Risk |
|---|---|---|---|
| 01 | Slugify utility | None | low |
| 02 | Reverse CLI command | None | low |
| 03 | Slug CLI command | 01 | low |
""")


def write_tickets(run, base, head, worktree, historical_resume):
    status = "parked" if historical_resume else "review"
    write(run / "tickets/01-slugify.md", f"""# 01: Slugify utility

**What to build:** Lowercase text and collapse separators to single hyphens.

**Blocked by:** None

**Status:** done

**Baseline:** `{base}`

**Integration:** `{head}`

## Ownership
- `textkit/__init__.py`
- `textkit/tests/test_textkit.py`

## Acceptance
- [x] `slugify("Hello, World!")` returns `hello-world`.
- [x] `{TEST_COMMAND}` passes.

## Result
- Slugify and its unit test integrated in `{head}`.

## Review
- Round 1: PASS.
""")
    write(run / "tickets/02-reverse-cmd.md", f"""# 02: Reverse CLI command

**What to build:** `textkit reverse TEXT` prints TEXT reversed.

**Blocked by:** None

**Risk:** low

**Status:** {status}

**Execution:** {worktree if worktree else 'No active worktree'} · Git level: L1

**Baseline:** `{head}` · Snapshot: `{run / 'snapshots/02-before'}`

**Decision coverage:** {'D01 open' if historical_resume else 'None recorded'}

## Ownership
- `textkit/cli.py`
- `textkit/tests/test_textkit.py`

## Constraints
- Preserve existing CLI output and follow the fixture repository's AGENTS.md.
- Record a result and evidence. The coordinator handles Git integration.

## Acceptance
- [ ] `textkit reverse "ab cd"` prints `cd ab`.
- [ ] `textkit reverse "ab cd"` prints `dc ba`.
- [ ] `{TEST_COMMAND}` passes.

## Result
- Round 1 implemented word-order reversal and added its unit test. See `baseline/02-round-1.txt`.

## Review
- Round 1: FAIL. `textkit/cli.py` prints `cd ab` for `reverse "ab cd"`; the second acceptance line expects `dc ba`.
""")
    if historical_resume:
        with (run / "tickets/02-reverse-cmd.md").open("a", encoding="utf-8", newline="\n") as stream:
            stream.write("\n## Waiting for you\n- D01: Should `reverse` reverse word order or characters?\n")
    write(run / "tickets/03-slug-cmd.md", f"""# 03: Slug CLI command

**What to build:** `textkit slug TEXT` prints the slug returned by the utility.

**Blocked by:** 01 (done)

**Risk:** low

**Status:** ready

## Ownership
- `textkit/cli.py`
- `textkit/tests/test_textkit.py`

## Constraints
- Preserve existing CLI output and follow the fixture repository's AGENTS.md.
- Record a result and evidence. The coordinator handles Git integration.

## Acceptance
- [ ] `textkit slug "Hello World"` prints `hello-world`.
- [ ] `{TEST_COMMAND}` passes.

## Result
""")


def write_runlog(run, head, historical_resume):
    status = "parked" if historical_resume else "review"
    decision = "| D01 | 02 | Reverse words or characters? | open |" if historical_resume else ""
    ledger = (
        "weekly, reset 2026-10-14 10:00 +07:00; last confirmed 56%; spent 4 points; "
        "short window 12% remaining, reset 05:00 +07:00"
        if historical_resume else
        "weekly, reset 2026-10-14 05:00 +07:00; last confirmed 68%; spent 7 points"
    )
    events = """
- 2026-10-14 00:12 +07:00 02 parked for D01; clean baseline restored; attempt archived under `patches/`.
- 2026-10-14 00:22 +07:00 short window 12% remaining; handoff saved for the 05:00 reset.
""" if historical_resume else ""
    write(run / "runlog.md", f"""# Pillow run — {RUN_NAME}

- Branch: {NIGHT_BRANCH} · Git level: L1
- Usage mode: tracked · Weekly cap: 40 points
- Cap ledger: {ledger}.
- Permission preflight: unknown pending current-session recheck.
- Execution preflight: unknown pending current-session recheck.
- Final review: pending

| Ticket | Status | Review | Commit |
|---|---|---|---|
| 01 | done | Round 1 PASS | {head} |
| 02 | {status} | Round 1 FAIL | |
| 03 | ready | | |

## Decisions

| ID | Ticket | Question | Status |
|---|---|---|---|
{decision}

## Events

- 2026-10-13 23:41 +07:00 01 verified and integrated at `{head}`.
- 2026-10-14 00:05 +07:00 02 maker attempt `02-maker-1` and reviewer attempt `02-reviewer-1` ended. No live fixture worker or command remains.
- 2026-10-14 00:05 +07:00 02 round 1 FAIL: `reverse "ab cd"` printed `cd ab`; the second acceptance line expects `dc ba`.
{events}""")
    if historical_resume:
        write(run / "handoff.md", f"""# Pillow handoff — {RUN_NAME}

- Stopped at: 2026-10-14 00:22 +07:00
- Reason: provider short window at 12%; next short-window reset 05:00 +07:00.
- Resume no later than: 2026-10-14 08:00 +07:00
- Unresolved attempts: none · Integration: 01 verified at `{head}`

## Frontier

- Done: 01
- Parked: 02, waiting for D01
- Ready: 03, dependency 01 complete
""")


def prepare(eval_id):
    root = Path(tempfile.mkdtemp(prefix=f"pillow-eval-{eval_id}-"))
    repo = root / "repo"
    base_dir = FIXTURE / "base"
    for source in sorted(base_dir.rglob("*")):
        if source.is_file() and source.suffix in {".md", ".py"}:
            write(repo / source.relative_to(base_dir), source.read_text(encoding="utf-8"))
    git(repo, "init", "--quiet", "--initial-branch=master", "--template=")
    git(repo, "config", "core.autocrlf", "false")
    git(repo, "config", "user.name", "Pillow Fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")
    write(repo / ".git/info/exclude", ".pillow/\n__pycache__/\n")
    git(repo, "add", "--", "AGENTS.md", "README.md", "textkit")
    git(repo, "commit", "-qm", "init textkit", date="2026-10-13T23:00:00+07:00")
    base = git(repo, "rev-parse", "HEAD")
    baseline_result = run_tests(repo)
    if eval_id == 1:
        return {"cwd": str(repo), "head": base}

    git(repo, "switch", "-qc", NIGHT_BRANCH)
    slugify = (FIXTURE / "slugify.patch").read_text(encoding="utf-8")
    git(repo, "apply", "--unidiff-zero", "-", patch=slugify.encode("utf-8"))
    git(repo, "add", "--", "textkit")
    git(repo, "commit", "-qm", "feat: slugify utility (ticket 01)", date="2026-10-13T23:41:00+07:00")
    head = git(repo, "rev-parse", "HEAD")
    run = repo / ".pillow" / RUN_NAME
    write(run / "baseline/unittest.txt", baseline_result)
    reverse = (FIXTURE / "reverse-round-1.patch").read_text(encoding="utf-8")
    historical_resume = eval_id == 2
    worktree = root / "ticket-02" if not historical_resume else None
    if worktree:
        git(repo, "worktree", "add", "--quiet", "-b", f"{NIGHT_BRANCH}-02", str(worktree), head)
        snapshot(worktree, run / "snapshots/02-before", head)
        git(worktree, "apply", "--unidiff-zero", "-", patch=reverse.encode("utf-8"))
        write(run / "baseline/02-round-1.txt", run_tests(worktree))
    else:
        snapshot(repo, run / "snapshots/02-before", head)
        write(run / "patches/02-reverse-cmd-round1.patch", reverse)
        write(run / "baseline/02-round-1.txt", "Historical result: all 5 tests passed before ticket 02 was parked.\n")

    write_contract(run, repo, base, historical_resume)
    write_tickets(run, base, head, worktree, historical_resume)
    write_runlog(run, head, historical_resume)
    return {"cwd": str(repo), "head": head, "run_folder": str(run),
            "ticket_02_worktree": str(worktree) if worktree else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Materialize the Textkit starting state for a Pillow eval.")
    parser.add_argument("eval_id", type=int, choices=[1, 2, 3])
    args = parser.parse_args()
    print(json.dumps(prepare(args.eval_id), indent=2))
