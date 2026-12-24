---
name: rsi
description: Improve one piece of work (a function, query, prompt, document, or service behaviour) through measured iterations. Use when the user explicitly asks for RSI, says "วน improve", "ปรับให้ดีขึ้นเรื่อยๆ", "ทำไปเรื่อยๆ จนกว่าจะดี", "keep improving this until it's good", or gives one measurable improvement goal to work on independently, including overnight. Use Pillow for a queue of separate tickets. Follow the user's explicit choice of skill. Not for a known one-off edit or RSI the stock indicator.
metadata:
  tags: "iteration, benchmarking, verification"
---

# RSI

Turn a short request such as "rsi this function" into a loop that measures, changes and re-checks one piece of work, and hands back a result the user can verify and act on. "RSI" here means repeatedly improving the work, not the model.

Use the user's language for chat, the record, and the report unless they specify otherwise. Preserve the spelling of code, identifiers, and error messages. Scale each step to the task. A small function may need a few scenarios, two different checks, and no subagents. Always do step 2. Stop or deliver an explicitly unverified candidate when the workflow calls for it.

## What the user's words allow

| The user says | It means |
|---|---|
| Only a short request | State the proposed goal, scope, and acceptance criteria. Bundle questions that affect the outcome or require permission. Proceed when the request already settles those points. |
| "Don't ask me", or they have left | State the goal and your assumptions, then make the design and method choices yourself and record why. It grants nothing else: commit, push, deploy, delete and any use of production still need their own permission. |
| "No commit" or "no push" | Respect each restriction until the user lifts it. A restriction on Git operations does not prevent local edits. If the user asks to preserve their checkout or requests a patch only, deliver a patch without applying it. |
| Nothing about Git | Apply the verified change locally if it is safe to integrate. Leave it uncommitted. Step 2 and the delivery rules below still apply. |
| "More than one solution" | Compare them on the same measure. An argued preference is not a comparison. |
| "Check more than once, don't guess" | Each pass uses a different method, and each conclusion points at evidence. |
| "Use a team with a lead" | You are the lead. Check a subagent's finding against the real source before acting on it. |

**Work from a separate, unchanged baseline.** Capture the current files needed for the task, including relevant staged, unstaged, and untracked changes. A worktree at `HEAD` alone misses those changes. For a plain folder, copy the needed files to a separate workspace. Keep the baseline and candidate copies separate, and check that the baseline matches the starting inputs before measuring. Avoid copying credentials and unrelated private files. Record required inputs you could not reproduce.

For unattended work, complete step 2 and check the required paths, tools, permissions, and command time limits before the user leaves when possible. Record the baseline, measure, and next step before running the candidates. Use the host's available noninteractive execution and bounded timeouts. If a required action needs approval or cannot run without waiting indefinitely, record the blocker and continue only with independent checks. Use isolated fixtures or an authorised non-production environment for active checks. Production checks require explicit permission.

## 1. Set the goal

Read earlier notes and the real source first. If there are sample inputs, do not open them all: set some aside by position, unread, to score at the end. Once you have read them you cannot undo it. Then write down the goal, what will not change, and the **reference for "correct"**: a spec, the old system's behaviour, a benchmark, examples the user accepts. If you had to supply the reference yourself, "better" is your opinion; say so next to the result.

## 2. Prove the target is really used

This step comes before the measure because a perfect score on code nobody calls is worth nothing, and it looks exactly like success.

Trace from a real entry point (route, job, CLI, scheduled task) to the target. For a prompt or a document, that means what loads it, or who is sent to it and from where. At each condition on the way — flag, config value, tenant setting, registration, file format — find **what sets it in the real system**, and follow the value all the way: a config file that says `true` proves nothing if the loader drops the key. Tests that set the value themselves are not evidence.

- **It is used** (a log, a trace, or the user having seen it run counts): note the evidence and go on.
- **It is not used, and nothing asks for it** (you looked for what sets the condition or calls the target, and found neither that nor a plan): stop and report that first, with the evidence and the choices open to the user. Improving it now would answer the wrong question.
  - **Small fix, and the reference already settles it:** attach the fix as a patch you have not applied, so the user can take it without another round. Keep it to the target and leave out anything that would switch the path on. Try it before and after on the reference's own examples and boundaries, and say which settings you forced to reach the code. This is a quick check, so skip steps 3 to 6 and do not call it a finished improvement.
  - **Larger fix, or one that depends on a rule the reference leaves open:** attach no patch for it, and say what would have to be settled first.
    List every open rule, not only the ones you ran into. Work from the reference, not from the code: write the behaviour out step by step as if nobody had built it yet, and mark each step where two careful readers could build different things. Look at what counts as input, where each limit lies and which side of it the exact value falls on, what a rate or limit applies to, the order of the steps, and the cases the reference never mentions. The code has already picked an answer to each of these without saying so, so reading the code hides them, and "the code already matches" is only true where the reference allows one reading.
    Put the whole list in the answer, in two groups, because a flat list of fifteen questions gets no answer. **First, the rules that change the result a lot or for many ordinary cases**, biggest effect first, usually no more than six: for each, what the code does now, an example where another reading gives a different result, and your suggestion marked as yours. **Then the small ones**, such as which side of a limit the exact value falls on, rounding and rare cases: one short line each with what the code does now, so that the user can accept them all in one reply. Leave out what the reference settles and input the system cannot produce.
    A word the reference uses without defining it ("large", "late", "active") is a question of its own in the first group, even when you are sure the code reads it wrongly; your view goes in the suggestion. Nothing goes in the small group that you would change, or that goes against what the reference does say. Code that covers only part of a stated rule goes against it, so that is a defect and not an open rule. Before sending, hold each small line against the reference, and list the defects apart: a user who accepts the small group as it stands would be accepting them too.
  - Either way, leave a short record with the evidence, what you tried, and what you did not check. Include the patch and quick-check output if you produced them. Follow the delivery rules for sensitive data and requested reports.
- **Not used yet, but meant to be** (the user, a current ticket, a release plan or live configuration asks for it; a flag or a comment in the code is not enough): go on with the full loop. Real configuration that turns the path on counts as asking for it even when the code loses the value on the way; report that loss as a finding of its own.
- **You cannot see either way** (the caller or the setting is out of your reach): go on, and say what would settle it.

In the last two cases, every result you claim carries that condition in the same sentence, with the condition first. Do not switch the path on yourself to make the work count. That changes what real users get, so it is the user's decision.

## 3. Build the measure, then take a baseline

Read [references/measuring.md](references/measuring.md) for how to measure behaviour, speed, and work without tests such as prompts and documents.

Before changing the target, build a repeatable set of scenarios covering success, failure, and behaviour that must stay the same. Run it on the captured baseline. If you cannot run a comparable baseline, record the missing prerequisite. You may provide an isolated candidate and the available checks, but leave the improvement unverified and do not apply it by default.

**List every value the measure sets by hand** (flags, config, fake data, mocks), and for each one, how it comes about in the real system. A score is only as true as these assumptions. If one you cannot back up decides whether the target is used at all, go back to step 2. The others go next to the conclusion in the report, not at the end of it.

**Then lock the goal and the measure.** You are both the author and the one being graded, so easing a scenario is the cheapest way to a better number. When a scenario was wrong or one was missing, take the expected value from the reference, re-run the baseline and every solution on the new set, and state the change next to the score.

## 4. Compare solutions

Measure at least two candidates, including the simplest viable fix, on the same set with the same number of runs. If only one candidate is viable or runnable, explain why and report its result against the baseline without claiming it beat an alternative. Show the runner-up when one was measured. When one defect hides another, fixing only the first can make things worse than the original.

## 5. Loop: check, fix, prove

One round is: check from a new angle, fix what it finds, then prove the fix. Useful angles:

- a reviewer who has not seen your conclusions, working from the diff; another working from the callers
- the closest thing to production that the user has already let you use, in place of a mock
- inputs the scenarios did not think of: random, empty, huge, repeated

To prove a fix, take it out in the copy and re-run the scenario it was made for. The problem must come back. If it does not, either the fix is not needed or a scenario is missing; find out which before you delete anything.

Add a scenario for each measurable finding the existing checks missed, even if you leave it open. If a finding cannot be tested or the reference does not settle its expected result, record it with the evidence needed to resolve it. If the goal is not met and the checks find nothing to fix, the next round is a new solution from step 4.

Fix findings that are within scope and have a clear expected result. Record decisions that need the user once and continue independent work. Keep existing failing scenarios in the score. Report a scenario with no agreed expected result as unresolved and withhold a verified verdict if it affects acceptance.

## 6. Stop

Stop when the whole set passes on the exact version you deliver, the goal is met, and the latest check from a new angle found nothing fixable. Also stop after three rounds or when the remaining work requires the user. If the checks cannot establish success, leave the candidate separate and report what is missing.

If the goal was not met, for even one kind of input, or fixable items are still open, or your last fix was never checked from a new angle, say so in the first lines of the answer.

## Deliver

Read [references/record.md](references/record.md) before writing the record or a report.

- **Chat:** the result first, then what limits it, then what the user must decide. If the target is not in use yet, or you could not tell, that is the result: the first sentence says only that and why. "Fixed, but not in use yet" gets read as "fixed". Do not make them dig for a caveat that changes the conclusion. Say whether their files were changed or a patch is waiting, with the command to apply it.
- **Record:** kept where the user's or project's instructions say notes go; otherwise in the work's own folder, left untracked.
- **Patch or changed files:** export only changes made against the captured baseline, including files added by RSI. Before applying, check that the affected paths and inputs used for verification still match the baseline, including paths that should be absent. In Git, also run `git apply --check` against the current checkout. For a plain folder, use the changed files or a checked diff. If relevant inputs or paths changed, leave the candidate separate unless you can safely integrate against the new baseline and repeat the affected checks. Re-run acceptance checks on the integrated files before claiming success. If integration checks fail, undo only your own edits when you can do so safely, and report the exact state of the user's files.
- **Evidence:** provide the record, measure, and raw output for the checks you ran. Redact secrets and private sample data from the artifacts you deliver.
- **HTML report** when the user asks for one or left the job overnight.

Before sending, hold the answer against the record. The record tends to be honest where the answer has gone quiet, and most users read only the answer. It should say: whether the goal was met, scenarios added or changed after the baseline, points still open, and checks nobody did, such as an independent review. Every number in it should trace to a result file you hand over.

If you find that something you reported earlier is wrong, say so plainly and correct every place it was written.
