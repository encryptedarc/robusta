# Measuring

Pick the section that matches the work. The rules at the end apply to all of them.

## Behaviour (correctness, parity with a spec or an older system)

- Take the expected values from the reference, never from the current output of the code you are changing.
- One scenario is one situation with several checks: the answer returned, what was stored, what was undone after a failure, what was sent out. Checking only the return value misses the half-finished work a failure leaves behind.
- Cover success, each way it can fail, and the paths that must not change.
- When you rewrite something and the old behaviour is the reference, run old and new side by side on many generated inputs and compare everything visible: values, order, types, errors, and changes to the inputs.
- For a failure that comes and goes, first find what forces it. If you cannot, run the original enough times to know how often it fails, and the fix enough times for that rate to have shown. One pass proves nothing.

## Speed and cost

- Check the results first. A fast wrong answer is a regression, so run the behaviour comparison above on every candidate.
- Measure at the sizes and shapes real callers use, and at one much larger size to see how it grows. If you had to guess the real size, that is an assumption to list. If the original takes minutes at that size, time it once there and do the repeats at a smaller one.
- Run the original and the candidates in the same session, alternating, several times. Report the median and the spread.
- Count what you moved, too: memory, start-up cost, queries, complexity of the code.
- Profile before choosing solutions. The slow part is often not the part that looks slow.

## Work without tests (prompts, documents, designs)

- Find out who uses the output and what goes wrong for them when it is bad. Turn that into 4 to 8 criteria that a second person would score the same way: "names the order number when the message has one", not "is clear".
- Write the criteria before you write the new version, or they will describe what you happened to write.
- Use code for what code can check (format, length, allowed values, forbidden content). When available, use a fresh reader who does not know which version is which for the remaining criteria. If you score the versions yourself, report that the assessment was not independent or blind.
- For a document, an example is a task its reader has to do, and running it means giving a fresh reader only the document and that task.
- Keep the held-out part you set aside in step 1 unread while you write, and tune on the rest. At the end, score the original and the final version on the held-out part and report that as the result. If you had already read them all, or made them up, say so in the answer. If you change the work after seeing that score, the held-out part has become tuning data: score a fresh unseen set, or say that the result is no longer blind. The same goes for cases a reviewer suggested and you then fixed.
- Run it for real: a prompt on the model that will run it, with nothing else in its context if you can. Predicting the answers by reading is a guess. If the only way to run it differs from the real one, say how. If you cannot run it at all, the result is unmeasured: say so first, hand over your best version as a candidate with the measure ready to run, and do not claim that it is better.
- Run each example several times, since the same prompt gives different answers.

## Rules for every measure

**Same against same.** A before-and-after pair uses the same scenarios and the same number of runs. "0/42 to 49/49" compares two different tests.

**Noise.** Measure the original against itself first. A difference smaller than that is not an improvement.

**Can it fail?** In the isolated workspace, check that the measure catches a known bad output or a deliberately introduced defect. If the real host cannot run that check safely, report the gap.

**Assumptions list.** Keep it while you build, not afterwards:

| Set by the measure | Value | How it happens in the real system | Evidence |
|---|---|---|---|
| `feature_x` | `true` | ... | `file:line`, a log, a query result, or **not proven** |

"The code reads it" is not evidence that something writes it.

**Raw results.** Have the measure write its results to a file, and build every table and report from that file. Retyped numbers drift.
