# Plan and contract

The plan phase is an interview, not a form. Ask one question at a time, give a recommended answer with each, and resolve dependencies between decisions in order — scope before slicing, slicing before Git level, Git level before tracker. Prefer exploring the repository over asking when the code can answer. Stop when every ticket is unambiguous or explicitly parked.

## Questions to cover

Scope
- What does "done" look like for the whole request, in one sentence the user would accept in the morning?
- Which parts are in, and which are deliberately out tonight?
- Is there existing uncommitted work in the tree? It belongs to the user: commit, stash, or branch it before anything else. Never discard it.

Risk
- Which tickets are high-risk: production data, sending anything, money, security controls, schema or data migrations, deletions, large ports with unclear behaviour? These are parked unless the user approves each by name.
- For each ticket, what is the verify command or check that proves it works without a human looking?
- Which existing style checks and targeted smoke checks should run before costly verification? Record which mutations are required, their filters and estimated cost.
- Which combined checks can reuse the independent reviewer's result? Record the required equivalence inputs per command and allow time for fresh checks when they cannot be matched. Keep the whole-run checks independent.
- What is the whole-run review target/base and scope? For an existing branch/PR resolve its comparison base; for L0/plain folders save the run-start manifest. Reserve time for the final reviewer before the deadline and usage within the cap in tracked mode.

Decisions Pillow may make alone
- Which kinds of choices are implementation detail (free) and which need the user (park)? Examples: naming, file placement, library already in use = free; new dependency, API contract change, behaviour the spec leaves open = park.

Git
- Level L0 to L3 (see SKILL.md). Ask every run, recommend L1.
- Branch name, following the format the repository already uses if one is visible in `git branch -a`.
- Tracker, from `git remote get-url origin`. Ask only when the remote does not decide it.

Time and budget
- When is the user back? That is the deadline: no new ticket starts that cannot finish before it, and auto-resume stops there.
- Apply an explicit request to skip usage tracking from the initial prompt or contract interview. Whenever asking the user for remaining usage (including a refresh), offer these choices together, with A recommended. Record the selected mode for this run in `contract.md`. If the user switches modes after initial approval, record their explicit choice and when it took effect.
  - **A. Track usage.** Provide the remaining percentage and reset time. The user's figure wins if they gave one. Choose the window for the per-run cap (weekly when available), apply the default in the [budget gate](routing.md#budget-gate) unless the user specifies a cap, and record the window identity and initial stop line. Carry spent points across resets per [routing.md](routing.md).
  - **B. Skip usage checks and run.** Record `Usage mode: untracked` without asking for a percentage or reset time. The run uses the approved deadline and the other dispatch gates. The provider still enforces its own quota.
- Model tiers: if a per-machine model file exists, confirm it; otherwise the agent's configured default for every tier. Frontier models only if named here.

## Preflight checklist

Run while the user is still present. A failed item is reported now, not discovered at night.

- [ ] The current host passed command-tree and worker supervision probes per [execution.md](execution.md); record role coverage and `Execution preflight: ready` before dispatch
- [ ] Every verify command ran once on the baseline using the approved bounded runner; save its output and elapsed time in the run folder
- [ ] `gh auth status` or `az account show` succeeds when L3 or tracker intake needs it
- [ ] Permission inventory covers each role's actions/commands and all worktree, build, run-folder, Result, snapshot and recovery paths per [permissions.md](permissions.md)
- [ ] Current-host coordinator and worker policies have evidence of no-prompt rejection, planned action/path coverage and bounded checks; record ready, blocked or unknown. Only ready allows dispatch; a build/test dry-run alone is insufficient
- [ ] User confirmed the machine will stay awake and online until the deadline — ask; do not change power or sleep settings yourself
- [ ] Usage mode recorded. In tracked mode, record initial usage and reset time from the user or tool. In untracked mode, the user's explicit choice completes this check
- [ ] Run folder created and, if inside the repo, excluded from Git
- [ ] Whole-run review base/scope and run-start baseline are saved, including existing user changes; approved decisions have affected-path coverage per [tickets.md](tickets.md)

## contract.md template

```markdown
# Pillow contract — <date> <slug>

- Approved by user at: <time>
- Goal: <one sentence>
- Out of scope tonight: <list>
- Repository: <path> · Branch: <name> · Tracker: <github | azure-devops | none> (from origin)
- Git level: L<0-3>
- Permission host: <provider/version, machine/session reference, working/run-folder path scope; no secrets>
- Effective policies: coordinator = <approval/sandbox/access scope + evidence>; maker/reviewer = <effective policy + evidence, not assumed inheritance>
- Required permissions: <role -> action/exact command form -> paths; include runner invocation, worker creation/observation/cancellation, Result/run-folder writes, snapshots, recovery and Git operations at the approved level>
- Permission preflight: <ready | blocked | unknown> · Checked at: <time/current session> · Coverage/check evidence: <sanitized references/results> · Missing setup: <action/path and user control | none>
- Deadline: <time> · No new ticket after: <time>
- Execution preflight: <ready | blocked | unknown> · Worker supervision: <host-managed | coordinator-managed> · Host/runner and per-role probe evidence: <references> · Missing controls: <none or details>
- Time limits: <command estimates and hard timeouts; attempt estimates and hard limits by role, including final review> · Coordinator check interval: <duration> · Cleanup/handoff reserve: <duration>
- Usage mode: <tracked | untracked>
- Usage at bedtime (tracked only): <remaining>% of <window>, resets <time> (source: user-supplied | tool)
- Cap window (tracked only): <identity/duration> · Cap: <n> points · Spent: 0 · Initial stop line: <remaining − n>% (reset accounting: routing.md)
- Models: fast = <id/effort> · strong = <id/effort> · reviewer = <id/effort>
- Pillow may decide alone: <list>
- Must park: <list>
- High-risk tickets approved by name: <ids or none>
- Verify commands: <ordered commands, including style/smoke checks where applicable>
- Combined verification reuse: <eligible command and equivalence inputs | none>
- Baseline results: <command → result>
- Skill loaded: <actual installation path and version/revision or content fingerprint; do not infer from another copy>
- Whole-run review: scope = <approved branch/PR/run paths>; target/base = <resolved SHAs | plain folder>; run-start snapshot = <path/manifest, including user-owned state>
- Final review allowance: <time estimate within the deadline, plus usage estimate within the cap in tracked mode. Reviewer uses the approved strong tier>
- Decisions: <runlog register reference; each answer has affected-path coverage in its tickets>

## Tickets (approved)
| # | Title | Blocked by | Risk |
|---|-------|------------|------|
```
