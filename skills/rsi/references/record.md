# Record and report

## Record

The record lets the user check the work and lets another session continue it. Follow the user's own note format if they have one. Drop sections that have nothing in them; a small job may fit on half a page.

```markdown
# <what was improved>

> <what limits the conclusion, one line each: the biggest limit first, then every unproven assumption>

**Result:** <baseline → final, same set and same runs> · <goal met or not> · <applied, or patch waiting> · <committed or not>

<Use “unmeasured” with the reason if a comparable baseline or final run is missing.>

## Goal
<goal, reference for "correct", what is out of scope>

## Is it really used?
<entry point → target, what sets each condition, evidence>

## Assumptions in the measure
<table from measuring.md; unproven ones first>

## Solutions
| Solution | Score | Verdict and reason |

## Scenarios
<any scenario or goal changed after the baseline, and why>

| # | Case | Baseline | each solution | Final |

## Rounds
| Round | How it was checked | Found → done |

## Decisions made for the user
<what, why, how to reverse it>

## Open
<needs the user · fixable but not fixed · not checked>

## Resume or verify
<baseline and candidate identity, commands and result paths, last completed check, and next action>
```

In a run that lasts long or goes on without the user, update the record after every round, including what comes next.

When a conclusion turns out to be wrong, put the correction at the top with its date and fix the lines that repeated it. Do not leave the old claim standing further down.

## HTML report

For a person who was not there. One self-contained file: the result, what limits it, what they have to decide, then the comparison and the rounds. A script fills in the numbers from the raw results file. Open it once and look at it before handing it over.

## Chat answer

0. Only if the target is not in use yet, or you could not tell: the first sentence says that and nothing else. The fix and its scores come after it.
1. What changed, with baseline and final numbers, whether that meets the goal, and whether it is already in their files.
2. What limits that: unproven assumptions, values the measure set by hand, checks that were not run.
3. What the user has to decide, with your recommendation.
4. Where the patch and the record are.
