## Grading the process, not just the product

Agent behaviour has two observable surfaces: what it produced and how it got there. Outcome graders protect users from wrong results; process graders protect them from fragile or unsafe routes to right-looking ones. A plugin that relies on a procedure (validate before release, back up before migrating) should test the procedure, because the outcome check cannot distinguish a run that followed it from a run that was lucky. Keep both kinds in each important case.

## Grader hygiene

A grader is software and needs tests. For each grader write at least one output it must pass and one it must fail, and run them whenever the grader changes. Check that patterns are anchored, that globs match what you intend, that order graders are specific enough, and that a judge's rubric is unambiguous. Read the passes as well as the fails: a lenient grader hides in the passes.

## Cost structure

Deterministic graders add negligible cost; the session itself dominates. Judge and baseline graders add a model call per run per grader, and the documentation warns that every run and every llm grader costs model calls. Put cheap graders first conceptually, keep the number of judged properties small, and turn the judge off in fast smoke runs. When the budget is tight, reduce runs on stable cases and keep them high on volatile ones.

## Judges in this setting

The same failure modes as elsewhere apply: verbosity bias, self-preference, position effects in pairwise comparison, and leakage of the rubric into the system under test. The two-of-three vote reduces random noise but not systematic bias. Calibrate against human labels, report agreement with a chance-corrected statistic, and re-calibrate when the judge model, the rubric or the plugin's style changes.

## Keeping graders honest over time

Graders drift as plugins change. A pattern written against last month's wording starts to fail on correct output; a glob that matched one directory layout misses another. Review the list of failing graders when they fail, and distinguish three outcomes: the plugin regressed, the grader was too narrow, or the expectation changed. Record which it was in the commit that fixes it. Over a year, that history is a map of what your plugin's behaviour really depends on.

## Starting small

Begin with two or three cases per skill and a handful of graders, run them often and read every failure. Grow the suite from real incidents. A small suite you trust beats a large one you have stopped reading.

## Decisions and trade-offs

Regex is cheap and brittle to paraphrase; a judge is robust to paraphrase and costly and fallible. Strict order graders encode a rule precisely and fail on harmless reorderings; looser ones miss real violations. Narrow targets avoid false passes and require knowing where the property lives. Many graders per case give diagnostic detail and a score that is hard to interpret; few give clarity and little diagnosis.

## How it fails

Graders fail by matching text the agent only read, by being satisfied by a stale file, by treating a missing call as a pass, by first-match semantics misread, by JavaScript-versus-Python regex differences, by judges rewarding length, and by weights that hide a critical failure behind several easy passes. Make critical properties their own cases or their own must-pass graders.

## In production

Teams document each grader's purpose in its file, keep golden pass and fail examples for them, review grader changes like code, limit judges to what code cannot check, and watch cost per case as the suite grows.

## Interview angles

- "What grader types does the plugin eval runner have?" Regex, tool_used, tool_order, file_exists, llm and baseline.
- "How would you check that an agent read before it wrote?" A tool_order grader with read before edit, paired with an outcome grader.
- "When use a model judge?" When the property is meaning or quality that code cannot check, after calibrating it.
- "Why only count files created during the run?" So a pre-existing file cannot satisfy the check.
- "What is the risk of weights?" They can hide a critical failure behind easy passes; make critical checks separate.
