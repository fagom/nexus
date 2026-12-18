## 1
### What an eval is, and where cases come from

Sooner or later you change something: a prompt, a model, a tool description, an effort level, a schema. Did it get better? "It seemed fine on the three examples I tried" is how teams ship regressions. An **eval** replaces that feeling with a number, and the number is only as trustworthy as the eval. The first diagram node is the set of cases you start from.

An eval is three things:

1. **A set of input cases**, each carrying everything the application needs.
2. **A way to run** the application on each input.
3. **A way to grade** each output.

The runner is usually a plain script. The set and the grader are where the effort and the judgement go.

#### Choosing what to measure

Start narrow. One eval for one flow: "classify the ticket", "extract the invoice fields", "fix the failing test", "answer from the policy document". A grand benchmark of everything measures nothing in particular, and you cannot act on its number. Pin down the entry point (the function that takes an input and returns the output that matters), and what the application consumes besides the text: attachments, user metadata, prior conversation, a repository checkout. Each case must carry all of it, so that a run is reproducible.

If the flow depends on live external state (a database, a search index, someone's documents), you need fixtures or a test instance, or the score will move for reasons unrelated to your change. Where it is safe to do so, measure real outcomes through the real entry point (the agent actually fixes the bug and the tests actually pass) rather than a stand-in.

#### Sources of cases, best first

1. **Production inputs and logs.** The highest fidelity. Check retention rules and personal data before you copy anything into a repository.
2. **Reported failures**: bug reports, support complaints, the transcript that made someone say "that was wrong". These are the most valuable cases you will ever have, and each fixed bug should leave one behind.
3. **Hand-written by people who know the domain**. Ask for five to ten off the top of their head; treat them as a seed, since people write what is salient rather than what is frequent.
4. **Synthesised variations** of real cases (rephrasings, harder versions, adversarial twists). Lowest fidelity: never start here cold, and label synthetic cases so you can analyse them separately.

#### How many

Roughly **fifteen to a hundred** for a first eval. With fewer than fifteen, a single flaky case swings the score by several points. Past a hundred, nobody actually reads them, and an eval nobody has reviewed is an eval nobody should trust. You can grow the set later, especially from failures.

#### What a case contains

An `id`, the `input`, an `expected` result or a rubric, `tags` (so you can score by category), and notes on why the case exists. Include the **hard** cases (ambiguous, multi-step, long), the **negative** cases (the right behaviour is to decline, ask a question or call no tool), and the **boundary** cases around your tools' triggers. A set made only of easy examples scores 98% and tells you nothing.

The first lab task, `build_cases`, is a small hygiene pass, and its check shows the checks to automate: an input that differs from an earlier one only in case or spacing is a **duplicate** (duplicates inflate the score of whatever the model does well and distort per-tag results); a repeated id is an error; a blank input and a missing field are errors, reported with the id or, if the id itself is missing, the position. Run it whenever the set changes. Reading every case once, with the program's problem list beside you, is the review that earns the right to trust the score.

**Try it.** Write down the five cases you would put in the eval for a feature you own. Which one is a negative case?

## 2
### Graders: match the check to the answer

A case needs an expected result and a **grader** that says whether an output satisfies it. The choice of grader is the heart of an eval, and the rule is simple: **use the cheapest, most deterministic check that can actually tell right from wrong**. The second diagram node is the grader.

#### Deterministic graders

- **Exact match** on a normalised string: classification labels, yes/no answers, a single extracted value. Strip whitespace; decide about case on purpose.
- **Contains**: the answer must mention required facts ("30 days", "receipt"). Cheap and robust for free-form text with must-have content. Pair with a negative check for must-not-say content.
- **Regular expression**: formats such as dates, ids and codes.
- **Structured equality**: parse the JSON, compare to the expected object, ignoring key order. A schema check first; field-level checks next.
- **Execution-based**: run the generated code against tests, run the patch and the test suite, query the database with the generated SQL and compare results. For coding agents this is the gold standard, because it measures the outcome.
- **Programmatic checks of side effects**: the file exists, the email draft was created, the refund amount is right.

The second lab task, `grade`, implements four of these and returns `(passed, reason)`. The *reason* matters as much as the verdict: "missing: receipt" tells you what to fix and lets you scan failures in bulk. Its checks include the traps: exact match is case-sensitive on purpose; the contains grader ignores case; `json_equals` accepts any key order but reports `not json` separately from `different` (a model that wrote prose instead of JSON has a different problem from one with the wrong field); and an unknown grader type raises instead of quietly passing.

#### Model-based graders

Some qualities have no mechanical check: tone, helpfulness, faithfulness of a summary, whether an explanation is clear. For those you can use a **model as judge**: a separate call that receives the input, the output and a rubric, and returns a structured verdict. Good practice, consistent with the structured-output lesson:

- A **clear rubric** with concrete criteria, not "is this good?".
- A **structured verdict**: a short reason first, then `pass` or `fail`, or a score on a small scale, as JSON with a schema.
- **Binary or small-scale judgements** are more reliable than 1-to-10 scores.
- **Judge a different model's output with a different call**, and ideally not the same model that produced it, to reduce self-preference.
- **Randomise or fix the order** when comparing two outputs, since position bias is real.
- **Provide reference answers** where possible, so the judge compares rather than invents.
- Keep the judge's temperature-like variation low by design (clear rubric, short task), and run it more than once on borderline cases.

Where both exist, prefer a deterministic grader. Use the judge for what code cannot see, and keep it from becoming a way to approve anything.

#### Test the grader

A grader is software, and software has bugs. A contains-check with a lenient string passes everything; a regular expression is too strict and fails correct answers; a judge rewards length. Test every grader on a few **known good** and **known bad** outputs, written by hand, before you use it to judge the application. The lab's checks are exactly such tests. Also read a sample of the grader's passes, not only its failures: lenient graders hide in the passes.

**Try it.** Write `grade`, then write a known-bad output that fools your `contains` check. How would you tighten it?

## 3
### Judges you can trust, and a number for trust

A model judge is convenient and dangerous in equal measure. It scales to thousands of cases, and it can be systematically wrong in ways that match the system it grades. Before a judge gates a release, **measure whether it agrees with people**. The third diagram node is that measurement.

#### The calibration procedure

1. Choose a sample of cases and outputs (fifty is a good start), including clear passes, clear failures and borderline ones.
2. Have **people label** them with the same rubric, ideally two people on a subset to see how much humans agree with each other.
3. Run the judge on the same items.
4. Compare, and **read every disagreement**. Some are judge errors; some reveal an ambiguous rubric; a few reveal that the human label was wrong.
5. Revise the rubric or the judge prompt, and repeat until agreement is acceptable for the stakes.
6. Re-calibrate when the judge model, the rubric or the application's output style changes.

#### Why not just count matches

Simple agreement ("the judge matched the human 90% of the time") is misleading when classes are unbalanced. Suppose 90% of outputs are good. A useless judge that says "pass" to everything agrees with humans 90% of the time. A chance-corrected measure fixes that, and the standard one for two raters is **Cohen's kappa**: observed agreement `po`, minus the agreement you would expect by chance `pe` (computed from how often each rater uses each label), divided by `1 - pe`. A kappa of 1 is perfect agreement; 0 is no better than chance; negative is worse than chance. Rough readings often used in practice are that values above about 0.6 are substantial and above 0.8 are strong, but what you need depends on the decision the judge supports.

The harder lab task, `cohens_kappa`, computes it, and its checks teach the lesson by example. Four items, perfectly matched: 1.0. A judge that says "pass" for ten outputs when nine are truly good and one is bad agrees with the humans 90% of the time, and the check shows its kappa is **0.0**. That is exactly the failure that plain accuracy hides. Run it in your head on the case where two raters each label half the items positive but on different items: also 0.

#### Other judge pitfalls

- **Verbosity and style bias**: judges prefer longer, more confident answers. Counter with a rubric that penalises padding, and length-controlled comparisons.
- **Self-preference**: a model tends to favour its own style.
- **Position bias** in pairwise comparisons.
- **Rubric leakage**: telling the application the rubric the judge uses, and so training it to the test.
- **Hidden shared blind spots**: a judge and an application built on the same model can miss the same errors. Include deterministic checks and a human-reviewed sample as anchors.
- **Judging the reasoning instead of the result**: grade the outcome the user gets, not the polish of the explanation.

#### Eval health, briefly

The platform's own guidance for evals reads like a checklist, and it is worth keeping beside you:

- **Task design**: realistic cases, a clear definition of success, no leakage of the answer into the input.
- **Harness design**: reproducible runs (pinned versions, fixed inputs, isolated state), results saved per case with traces so you can inspect any failure.
- **Metrics hygiene**: report counts as well as rates ("41 of 50"), by tag, with variation over repeated runs.
- **Grader design**: tested, not gameable, with reasons.
- **Sensitivity**: can the eval detect the change you care about? If you improve the prompt and the score does not move, either the change did not help or the eval cannot see it. Test by deliberately making things worse, for example by removing the instruction you want to evaluate, and confirming the score drops.

That last check is underrated: an eval that cannot tell a broken prompt from a good one is decoration.

#### Common mistakes

- **Starting with synthetic cases** nobody reviewed.
- **Duplicates** and near-duplicates inflating scores.
- **Only easy cases.**
- **A judge for everything**, including what a regular expression could check.
- **An untested grader.**
- **Trusting raw agreement** on unbalanced data.
- **Grading explanations** instead of outcomes.
- **No reasons stored**, so failures are anonymous.
- **Training on the eval**: tuning the prompt until the cases pass, then reporting the score as if it generalised. Keep a held-out set.

**Try it.** Do `cohens_kappa`, then invent a judge that is right 80% of the time on a set where 85% of cases are good. Is it better than chance?

#### A worked scenario: grading a support-reply drafter

Tomas's team uses Claude to draft replies to refund requests. They want to switch to a cheaper model and need to know whether quality holds. They assemble sixty cases: thirty from last month's real tickets (with personal data removed), fifteen from tickets agents flagged as "AI got it wrong", ten hand-written edge cases (partial refunds, expired windows, angry customers) and five negative cases where the right reply is to escalate. `build_cases` finds four near-duplicates, which they merge. For each case, two graders run. A deterministic one checks hard facts: the refund window, the amount, the policy phrase, the absence of any promise the policy forbids. A model judge with a four-line rubric scores tone and clarity as pass or fail with a reason. To trust the judge, two support leads label forty outputs; the judge's kappa against the leads is 0.71, and the two leads' kappa with each other is 0.78, so the judge is nearly as consistent with the humans as they are with each other. Reading the disagreements, the team finds that the judge over-rewards long, apologetic replies; they add "penalise padding" to the rubric and the kappa rises to 0.76. They also check sensitivity: a deliberately sabotaged prompt scores 40 points lower, so the eval can see big problems. Only then do they run the cheaper model, and compare. The number is no longer a feeling.
