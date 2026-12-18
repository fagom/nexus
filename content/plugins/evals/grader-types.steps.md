## 1
### Deterministic graders first

The runner offers six grader types, and they divide cleanly into those that read the **trace and the output** with code, and those that call a **model**. The first diagram node is the deterministic group. As with any eval, use the cheapest check that can tell right from wrong: it is free, instant, repeatable and explains itself.

- **`regex`**: a pattern applied to some text. By default the target is the **last message** of the session, and options select other targets such as the whole trace. It has `flags` (for example `i` for case-insensitive) and a `match` setting: the default passes when the pattern is found, `not_contains` passes when it is absent, and `count:N` passes on exactly N matches.
- **`tool_used`**: a tool was called, with optional `input_match`, `min` and `max`.
- **`tool_order`**: one call came before another.
- **`file_exists`**: a file matching a glob was created during the run (a file that was already there does not count).

The first lab task, `regex_grader`, implements the regex grader's three modes and returns a verdict **with a reason**: `pattern found`, `pattern not found`, or `found 2 matches, expected 3`. The reason is half the value. When a case fails at 2 a.m. in CI, a reason tells you whether to fix the plugin or the pattern. The check covers the traps: case sensitivity (a pattern that needs `i`), the multiline flag for `^` and `$`, and the unknown-mode error.

One honest note on syntax: the real grader takes a **JavaScript** regular expression, and the lab uses Python's. For simple patterns they agree. They differ in details such as named groups and inline flags, so when you move a pattern between them, test it in the real runner.

#### What regex is good at

Facts that must appear or must not: "all tests pass" present, a secret never echoed, a required disclaimer, a refusal phrase for a request that must be refused. It is poor at meaning. "The function now returns early" and "an early return was added" say the same thing and match different patterns, so for claims about correctness or quality, use the code-level checks on the outcome (does the file exist, did the tests run) or a judge.

**Try it.** For a skill of yours, write one regex grader that must match and one `not_contains` that must not. Which of them could a paraphrase break?

## 2
### Order is a property

Some rules are about **process**, not outcome. Read the file before editing it. Run the tests before saying they pass. Ask before deleting. The result may look right while the process was reckless, and a regex on the final message cannot see it. The second diagram node is the order of calls.

The **`tool_order`** grader checks that one call precedes another. Each side is either a tool name or an object with a tool and an `input_match`, so you can say "a Bash call whose command mentions `pytest`" comes before "an `Edit`". The documentation's rule is that it passes if the **first** matching `before` call precedes the first matching `after` call.

The second lab task, `tool_order_ok`, implements it with the sample trace: `Read`, then a `pytest` run, then an `Edit`, then another `pytest` run. Look at what the check teaches. Read before Edit passes. Edit before Read fails with `after came first`. "A pytest run before the edit" passes because the first pytest is index 1 and the edit is index 2. And the reverse, asking for the edit before a pytest run, **fails**, because the first pytest (index 1) came before the edit (index 2), even though a second pytest follows. First-match semantics are easy to misread, so the check pins them.

There is also a choice the lab makes that I want to flag: what happens when one side was **never called at all**. The lab treats a missing side as a failure and says which one, because "the tests were never run" is exactly the sloppy-process finding you want to catch. If you rely on the real runner's behaviour for a missing call, confirm it with a small case, since the documentation's sentence is about the case where both exist.

#### Using order well

- Pair it with an **outcome** grader. Order alone can pass a run that read a file and then did the wrong thing.
- Be specific with `input_match`, or a stray earlier call satisfies the rule.
- Express "never" with `tool_used` and `max: 0`, not with order.

**Try it.** Write the process rule your plugin most depends on, as a `tool_order` pair.

## 3
### Files, judges and baselines

**`file_exists`** is the check for side effects: the run was supposed to produce a report, a migration, a changelog entry. It takes a glob and an `exists` flag. Only files **created during the run** count, so a file that was already in the working directory cannot make a case pass by accident. The harder lab task, `file_exists_grader`, matches created paths against a glob with `fnmatch` and returns `matched <path>` or `no file matches <pattern>`; with `exists` false it passes only when nothing matches. The check includes an empty list, which must fail an existence check and pass a non-existence one. The third diagram node is the model-graded group.

**`llm`** is a model judge. The grader's body is the rubric, and the judge votes: the documentation says a pass needs **two of three votes**. The judge defaults to a small model and you can change it with `--judge-model`. **`baseline`** compares the output with a stored reference from a `.jsonl` file in the case directory, judged against criteria you write. Both cost model calls on every run, so they multiply the suite's cost.

#### When to use a judge

When the property is meaning or quality and no deterministic check can see it: whether a review comment is actionable, whether a summary is faithful, whether an explanation is correct. Apply what the earlier lesson on judges taught:

- A **specific rubric** with concrete criteria.
- A **binary verdict** with a reason, not a 1 to 10 score.
- **Calibrate** against human labels with a chance-corrected statistic before you let it gate anything.
- Keep **deterministic checks beside it** as anchors.

And remember that a judge and the system it grades often share a model family and its blind spots.

#### Targets

Graders can look at different things: the last message (the default), the **trace**, the **files** created (paths only), a specific file's contents (and a judge can be shown an image), or the calls made to a mocked server. Pick the narrowest target that carries the property. A regex over the whole trace can pass on text the agent merely read, which is rarely what you meant.

#### Weights

Each grader has a weight (default 1) and a run's score is the weighted fraction that passed, which the next lesson computes. Weights let you say that the tests passing matters more than the tone being right. Use them sparingly: five graders with five different weights is a rubric nobody can explain.

#### Common mistakes

- **A judge for something regex could check.**
- **An uncalibrated judge gating a release.**
- **A regex target that includes text the agent only read.**
- **Order graders without outcome graders.**
- **A `file_exists` glob that matches a file that was already there** (it will not count, so the case fails for the wrong reason).
- **Weights nobody can justify.**

#### A worked scenario

Omar's `release-notes` plugin should read the changelog, run the generator, and leave a `RELEASE.md`. His case has four graders: `tool_order` (Read the changelog before running the generator), `file_exists` (`RELEASE.md` created), `regex` on the last message (`not_contains` for "I could not"), and one `llm` grader with a three-line rubric: the notes name each breaking change, in plain language. The first three are free and fast and fail loudly with reasons. The judge is weighted 1 against 2 for the file check, and it is only trusted because he labelled twenty outputs by hand and measured agreement first. When the case fails, the reasons say which grader failed: the order grader once, when the model skipped the changelog and invented the contents, a problem no output check would have caught.
