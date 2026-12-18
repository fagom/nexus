## 1
### What a plugin eval is

In the Claude track you built evals by hand: cases, graders, a gate. Claude Code ships a runner for exactly this job on plugins, `claude plugin eval`. It loads your plugin, runs each case as a real Claude Code session with the plugin enabled, grades what happened, and reports scores. The first diagram node is the case directory it reads.

A case is a **directory** under `evals/` in the plugin, holding:

- `prompt.md`: front matter with the case's settings, then the prompt as the body.
- `graders/`: one Markdown file per grader, each with a `type` and the rubric or pattern.
- optionally `case.yaml`, for settings the front matter cannot express (such as a script that prepares files).

The front matter keys are a closed list: `name`, `description`, `tags`, `runs`, `max_turns`, `timeout_seconds`, `allowed_tools`, `disallowed_tools`, `model`, `append_system_prompt`, `env` and a few more. I did not take this from memory. I created three deliberately invalid cases and ran the real command against them, with a cost cap as a precaution. It refused all three **at load time**, before any model call: an unknown key was reported as `unknown frontmatter key "bogus_key"` followed by the list of keys it expected; a case with no graders failed with `graders: Required`; and a grader with `type: nonsense` failed with a message listing the six valid types, which are **`regex`, `tool_order`, `tool_used`, `file_exists`, `llm` and `baseline`**. The run ended by saying it could not load three case files, scored nothing and cost nothing.

That is the first useful property: **a malformed suite fails fast and free**. The first lab task, `check_case`, reproduces those checks and adds range checks from the documentation: `runs` from 1 to 50, `max_turns` up to 200, `timeout_seconds` up to 3600, and environment variable names that must begin with `EVAL_`.

#### Limits you set per case

A run is not interactive: nobody can answer a permission prompt. So `allowed_tools` says what the agent may use, and the read-only tools (`Read`, `Glob`, `Grep`, `Skill`, `Agent` and a few others) are pre-approved only if you list them. Anything that writes or runs commands has to be granted by the person running the suite, with an operator flag, which keeps a suite from silently escalating. `max_turns` (default 10) and `timeout_seconds` (default 300) bound a single run.

#### Cost

Every run is a full Claude Code session and every `llm` grader is another model call. I did **not** run a full suite for this lesson, so the lesson describes the format and the loader behaviour I observed and the behaviour the documentation states, not scores from a live run. Treat cost as real: start with few cases, few runs and a hard ceiling.

**Try it.** Write down a case for one skill of yours: the prompt, the tools it needs, and one grader. Run it through `check_case`.

## 2
### Did the skill fire

The most basic plugin question is whether a skill triggers when it should. In the previous module you wrote descriptions and a toy router. Here is the real test. When Claude uses a skill, it calls a tool named `Skill` with the skill's name as input. That call is in the trace the runner records, so a **`tool_used` grader** can ask whether it happened. The second diagram node is that call in the trace.

A `tool_used` grader names a `tool`, optionally an `input_match` regular expression applied to the JSON of the call's input, and optionally `min` and `max` counts (the default is at least one and no upper bound). The idiom from the documentation for a skill is:

```text
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:[\w-]+:)?review"'
```

Read the pattern as: a `skill` key whose value is the name, optionally preceded by a plugin prefix and a colon. The prefix part matters because the model may call the skill as `review` or as `demo-tools:review`, and both are correct. The closing quote matters too: without it, `review` would also match `review-pr`.

The second lab task, `skill_fired`, implements it on a trace of tool calls. Its checks pin down each behaviour: a bare name and a namespaced one both match; a **longer name that merely starts the same does not**; a tool other than `Skill` carrying a `skill` field does not count; and `min=0, max=0` expresses "never called", which is how a should-not-trigger case is written. The lab uses Python's regular expressions, while the real grader uses **JavaScript** syntax; for patterns like these the difference does not matter, but inline flags such as `(?i)` are not supported there, so use the grader's separate `flags` option.

#### Two kinds of row

- **Should fire**: "review my pull request" must produce a `Skill` call for `review`. Grader: `tool_used`, `min: 1`.
- **Should not fire**: "summarize this pull request" must not call `review`. Grader: `tool_used`, `max: 0`. This catches greedy descriptions.

#### A caution

When a suite runs with and without the plugin (the next lessons cover it), a `tool_used` check on `Skill` is excluded from the score and shown as an indicator instead, because without the plugin there is no skill to fire. It still tells you whether the plugin did its job.

**Try it.** Write the two graders, should-fire and should-not-fire, for a skill of yours.

## 3
### Rates, not single runs

Language models do not behave identically twice. The same prompt can route to a skill on one run and not on the next. A single run proves little: a pass might be luck, and a failure might be noise. The runner's answer is **repeated runs**: each case runs several times (the default is 3, and you can set 1 to 50 in the case or override it with `--runs`), and a case's score is the average of its runs. The third diagram node is the table of rates.

The harder lab task, `trigger_table`, shows the analysis on a routing table. Each row is a request, whether the skill should fire, and a list of booleans, one per run. It computes the fraction of runs that fired and decides pass or fail by a **threshold**: a should-fire row needs a rate of at least the threshold, and a should-not-fire row needs a rate of at most one minus the threshold. At 0.8, a should-fire row has to fire in four of five runs, and a should-not-fire row can fire in at most one. In the sample data, "look over the diff" fires in two of five runs and fails: the description is not catching that phrasing, which is exactly what the table is for. And "tidy the code" fires once in five, which passes at 0.8 but would fail at 0.9, which the check also asserts.

#### Choosing the threshold

The runner's own default threshold is **1.0**: every run must pass. That is a good default for deterministic behaviours (a guard hook that must block) and a harsh one for routing, where a skill that fires four times in five may be acceptable. Lower the threshold deliberately for specific cases and write down why, rather than lowering it globally to get a green build.

#### Writing the table

- **Three phrasings per skill**: plain, casual and domain-word.
- **Near misses**: requests for the neighbouring skill, which should not fire this one.
- **Unrelated requests**: which should fire nothing.
- **A row for every real misroute** you meet in use.

#### Common mistakes

- **One run per case.**
- **A threshold of 1.0 on a probabilistic behaviour**, then retrying until green.
- **Only should-fire rows.**
- **Forgetting `allowed_tools`**, so the skill cannot even be called in the run.
- **A pattern without the closing quote**, matching longer names.
- **Treating the toy router of the earlier lesson as the real test.**

#### A worked scenario

Mira's `review-kit` has two skills, `review` and `pr-summary`. She creates `evals/` with eight cases, four per skill: two should-fire phrasings, one near miss and one unrelated request. Each case has `allowed_tools: [Read, Glob, Grep, Skill]` and a single `tool_used` grader on the `Skill` tool. She runs the suite with `--runs 5`. Six cases pass at the default threshold of 1.0; two near misses fire in one of five runs. She decides a skill that wrongly fires one time in five is not acceptable, so she edits both descriptions to name their boundary, reruns and all eight pass. She commits the cases beside the skills. When a user reports a misroute a month later, she adds a ninth case first, watches it fail, fixes the description and watches it pass.
