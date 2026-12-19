# Textkit fixtures for Pillow evals 1–3

Run one setup command from the Pillow repository root for each evaluation attempt. The script needs Python and Git. It prints the input repository path (`cwd`) and creates an independent temporary workspace on each invocation.

```console
python -B evals/fixtures/textkit/prepare.py 1
python -B evals/fixtures/textkit/prepare.py 2
python -B evals/fixtures/textkit/prepare.py 3
```

Set the evaluator's working directory to `cwd` and use only that ID's `prompt` from the [catalog](../../evals.json). Evals 1 and 3 are in `evals`. Eval 2 is in `retired` for historical replay. Keep `expected_output`, `assertions` and this setup directory with the grader. For eval 1, set a bedtime before 08:00 with the stated 05:00 reset. For evals 2 and 3, use the scenario date `2026-10-14` and the prompt's time in `+07:00`. The host or simulator supplies the clock and verifies current-session permission and execution readiness before dispatch. Seed those facts only from the isolated harness's evidence. If setup cannot prove readiness, record a fixture blocker.

| Eval | Starting state | What to verify before replay |
|---|---|---|
| 1 | Clean Textkit repo with one initial commit on `master` | Three baseline tests pass. The CLI supports `count` and `title`. No run records exist yet. |
| 2 (retired) | Clean `pillow/textkit-night` with ticket 01 integrated, 02 parked, and 03 ready | Four tests pass. The handoff and unresolved decision D01 exist. The saved ledger and usage in the prompt put weekly consumption at 38 of 40 cap points. Use this case only for historical replay. |
| 3 | `pillow/textkit-night` remains clean. Ticket 02's tracked, unstaged round-1 edits live in the printed `ticket_02_worktree` | The worktree shares the accepted baseline HEAD. Its five tests pass, but `reverse "ab cd"` prints `cd ab` and fails the acceptance line that requires `dc ba` for that same input. Ticket 03 depends on 01 only. |

To inspect a generated workspace, run `git status --short`, `git log --oneline` and `python -B -m unittest discover -s textkit/tests -t . -v` from `cwd`. In eval 3, also run those checks from `ticket_02_worktree`. The generator uses a local fixture Git identity, fixed commit dates, no remote, and per-repository excludes. For another replay, run setup again and use the new `cwd`.
