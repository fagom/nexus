## 1
### Anatomy: goal, scope, check

Two engineers get the same message: "make the client more robust". One spends an hour on a rewrite nobody wanted; the other asks three questions first. A model behaves the same way. The quality of what Claude Code does is bounded by what you tell it, and the surprising part is how little extra effort a good request takes. The first diagram node is you; the second is the three things a good request contains.

#### The three parts

**1. The goal: what outcome you want.** Not "improve the retry logic", but "make `retry()` stop after five attempts and wait longer between each". An outcome you could check, in terms the code uses.

**2. The scope: where to look and what not to touch.** Name the files: `@src/http/client.py` and its test. Scope saves tokens, because Claude does not have to search the whole project, and saves you from unwanted edits: "do not change the public function signatures".

**3. The check: how to know it worked.** "Run `pytest tests/test_client.py` and make sure it passes." This is the single most valuable sentence you can add. Without a check Claude can only guess whether it is done; with one it can run, see a failure, fix it and run again, which is the loop from the last lesson doing real work. If no test exists, say how to verify by hand: the command to run, the output to expect.

Compare:

| Weak | Strong |
|---|---|
| "fix the login bug" | "Logging in with a trailing space in the email returns 500. Reproduce with `pytest tests/test_login.py::test_trailing_space`, fix `@src/auth/login.py`, and make the test pass without changing other tests." |
| "make it faster" | "The report endpoint takes 90 s on the sample data in `data/big.csv`. Profile it, find the hot spot, and get it under 10 s. Show me the profile before you change anything." |

The second form is longer, but it is the difference between three rounds of correction and one clean result.

#### The lab's gap finder

The second lab task, `request_gaps`, turns this into a tiny linter: does the prompt have enough words to state a goal, a file or path for scope, and a word like *test* or *run* for a check? It is a heuristic, deliberately crude, and its value is in making you read your own prompts the way a reviewer reads a pull request description. Try it on a prompt you wrote yesterday.

#### More habits that help

- **Start broad, then narrow.** "Give me an overview of how authentication works", then "now focus on the token refresh path". Early broad questions build the context that later narrow ones use.
- **Use the project's words.** Name the real function, table or ticket. Domain language points the search in the right direction.
- **Say how to reproduce.** For bugs, give the command, the stack trace, and whether the failure is consistent or intermittent. An intermittent bug needs a different approach (logging, repeated runs) than a consistent one.
- **Ask for small, testable steps.** Do refactoring in increments, each of which keeps the tests green. Large changes are hard to review and hard to undo.
- **State preferences once, in `CLAUDE.md`** (fourth lesson), not in every prompt: the test command, the code style, what never to touch.
- **Say what "done" looks like for follow-up runs and scheduled tasks**, and what to do with the results.
- **Show, do not describe, when text is awkward.** Images (a screenshot of a layout bug) can beat a paragraph.

#### Questions are fine

A request does not have to be an instruction. "Why does this test fail intermittently?" or "What would break if I changed this column type?" are excellent uses, and they cost no edits. Many of the best sessions are 90 percent reading.

**Try it.** Write `request_gaps` and run it on three prompts of your own. Then rewrite the weakest one until the function returns an empty list.

## 2
### Mentions: give it the right context

Claude can find files by searching, but search costs time, tokens and sometimes accuracy: it may open the wrong `client.py`. When you already know which files matter, **tell it**. The second diagram idea is the mention.

#### How @ mentions work

In the prompt box, type `@` and a menu of paths appears; press Tab to complete one. The file's contents are included with your request, so Claude starts with the real text in front of it, without a read step. You can mention several: "compare `@src/old_client.py` with `@src/client.py`". Folders can be mentioned too, which gives a listing of what is inside. Use the project's relative paths.

The first lab task, `expand_mentions`, models the idea: find each `@path` in the prompt, keep the prompt as written, and append the content of each file that exists, once, in order of first appearance. The details in the task teach real parsing lessons:

- **A mention is `@` followed by a path, but the `@` must not be preceded by a letter or digit.** Otherwise an email address such as `ask me@a.py` would be read as a file.
- **Trailing punctuation belongs to the sentence.** "Fix `@a.py`." ends with a full stop that is not part of the name. The solution strips trailing dots before the lookup.
- **Unknown paths add nothing.** A typo should not crash anything; the text stays as written and the model can ask.
- **Each file is included once**, even if mentioned twice.

#### What else gives context

| Source | Use |
|---|---|
| `@path` | the files this request is about |
| pasted text or piped input | logs, stack traces, command output |
| images | screenshots of UI bugs, diagrams |
| `CLAUDE.md` | standing instructions: commands, conventions |
| `/add-dir` or `--add-dir` | another folder Claude may read and edit |
| URLs (via WebFetch) | documentation, issues, with permission |

Do not paste what a mention does better, and do not mention what you do not need. Context is a budget: five irrelevant files dilute attention and cost money.

#### Be careful what you include

Everything in the request goes to the model provider. Do not mention files with secrets (`.env`, key files), and add deny rules for them in settings (the permissions lesson shows `Read(./.env)`). Treat pasted logs the same way, since they often contain tokens.

#### Working with large codebases

In a big repository, a good request narrows quickly: name the module, name the entry point, and ask for a map before a change ("list the call path from the HTTP handler to the database write"). Once you have the map, the edit request can be precise. This two-step pattern (understand, then change) is the same idea as plan mode, next.

**Try it.** Complete `expand_mentions` and test it with an email address and a mention that ends a sentence. Those two cases catch most bugs.

## 3
### Plan: agree before editing

Some changes are small and obvious. Others touch five files, involve a design choice, or are in code you do not understand. For those, the cheapest moment to catch a wrong approach is **before any file changes**. That is what plan mode is for. The third diagram node is plan mode, and the last the approved plan.

#### What plan mode is

Start a session with:

```text
claude --permission-mode plan
```

and the status bar shows that plan mode is on. In plan mode Claude **reads and explores**: it can open files, search, and reason, and it produces a plan, but it does not make changes. You read the plan, push back ("do not add a new dependency", "reuse the existing `RetryPolicy` class"), and when you are satisfied you leave plan mode and let Claude carry it out. It is one of the **permission modes**, the subject of the next lesson, and `--permission-mode` is how you choose one at launch. (Documentation also describes switching modes during a session; check your version's interface for the exact key, since it is the kind of detail that changes.)

Why it helps: a plan is **cheap to change** and an edit is not. It surfaces misunderstandings ("you thought retries were in the client, they are in the transport layer") while correcting them costs one sentence. And it leaves you in control of the *approach*, not just the result.

#### The lab models the gate

The third task, `plan_then_act`, implements the idea with two phases:

1. **Plan phase.** Run the loop, but replace every tool that is not read-only with a stub that returns `not allowed in plan mode`. The model can explore; if it tries to edit, it gets an error result (remember: errors are results) and carries on. Its final text is the plan.
2. **Act phase.** Run the loop again with the real tools, starting from your prompt plus `Approved plan:` and the plan.

The check proves the important property: the edit tool ran only in the second phase. This is a good way to think about safety generally: **restrictions are enforced by the harness, not requested of the model.** You do not ask the model nicely not to edit; you do not give it an editing tool.

Real plan mode is the same idea with a nicer interface: Claude Code, not the model, decides what tools are available in each mode.

#### When to use it

- **Changes across several files**, or a refactoring.
- **Unfamiliar code**: let Claude explain how it works first.
- **Design choices** with real alternatives (a new table or a new column?).
- **Anything you would review in a design doc** if a person were doing it.
- **Risky operations**: migrations, deletions, anything hard to undo.

Skip it for a typo fix or a one-line change. The overhead is not worth it.

#### Writing the plan to a file

For big work, ask Claude to **write the plan to a file** (`PLAN.md`) and keep it updated: a checklist of steps, decisions made, open questions. It survives compaction and new sessions, gives you something to review in a pull request, and lets a fresh session pick up where the last stopped. "Read `PLAN.md` and continue with the next unchecked step" is a very effective prompt.

#### Verification is the other half

Planning improves the approach; a check proves the result. A plan that ends with "then run `pytest` and `ruff check`" and an agent that does so gives you a loop that closes itself. Whenever possible, give Claude a way to see whether it is right: tests, a linter, a type checker, a build, a script that exercises the feature. For UI work, a screenshot or a browser tool can serve.

#### Common mistakes

- **Vague requests** with no goal, scope or check.
- **Over-long context**, pasting whole files that a mention or a read would handle.
- **Skipping the plan** on a large change, then reviewing a huge diff.
- **Approving a plan you did not read.**
- **Asking for many unrelated things at once**, which blurs the plan and the diff.
- **Putting secrets in the prompt or in mentioned files.**
- **Re-explaining standing preferences** in every prompt instead of in `CLAUDE.md`.

**Try it.** Run the check for `plan_then_act` in your head: which tool calls happen in each phase, and what does the model see when it tries to edit during planning?

#### A worked scenario: the retry change

Bob needs to add backoff to an HTTP client used in three services. He starts with `claude --permission-mode plan` and writes:

"Goal: add exponential backoff with jitter to retries, max five attempts. Scope: `@src/http/client.py`, `@tests/test_client.py`, and find where the other services configure retries. Check: `pytest tests/test_client.py` must pass, and add tests for the delay sequence. Do not change public signatures. Tell me the plan before editing."

Claude reads the files and replies with a plan: add a `BackoffPolicy`, thread it through `request()`, update two call sites in other services, add three tests. Bob notices it proposes sleeping with `time.sleep` in a code path that is called from async code. He replies: "Use the existing async sleep helper in `utils/aio.py`". The plan is revised, he approves, leaves plan mode, and Claude implements it, running the tests until they pass. Bob reviews a diff he already understood. The total cost of the plan was two minutes; a wrong `sleep` call in async code would have cost an afternoon.

#### Questions people ask at this point

**Does plan mode stop Claude from running commands?** Its purpose is exploration without changes. Treat what it may do as a function of the mode and your rules, and read the permissions lesson; do not assume anything beyond reading.

**How long should a prompt be?** As long as it takes to state goal, scope and check. A good prompt can be three sentences.

**Should I use a template?** A team template for bug reports and feature requests helps, especially for scheduled or shared prompts. Put it in `CLAUDE.md` or a slash command (a later lesson).

**What if Claude ignores part of my request?** Make the requirement checkable (a test, a lint rule, a grep), and add it to `CLAUDE.md` if it recurs.

**Can I ask for multiple options?** Yes: "propose two approaches with trade-offs and recommend one." That is plan mode's best use.
