---
title: Give Claude a way to check itself
level: intermediate
minutes: 13
summary: The biggest single improvement to an agent's work is a check it can run. Learn to choose one, enforce it and trust it.
outcomes:
  - Turn "make it work" into a check with a clear pass or fail
  - Pick between a prompt, a goal, a Stop hook and a reviewer
  - Spot a check that can be passed without doing the work
key_points:
  - Without a check, you are the check, and every mistake waits for you.
  - A good check fails before the change and passes after it.
  - Ask for evidence, such as the command and its output, not for assurance.
  - A reviewer with a fresh context finds what the author has explained away.
references:
  - {kind: docs, title: "Best practices: give Claude a check to run", url: "https://code.claude.com/docs/en/best-practices", source: Claude Code docs, why: "The ladder of checks in this lesson, with configuration examples."}
  - {kind: docs, title: Keep Claude working toward a goal, url: "https://code.claude.com/docs/en/goal", source: Claude Code docs, minutes: 8, why: "How the goal evaluator works and how to word a condition."}
  - {kind: article, title: Harness design for long-running application development, url: "https://www.anthropic.com/engineering/harness-design-long-running-apps", source: Anthropic Engineering, minutes: 20, why: "Shows why agents grade their own work too kindly, and what to do about it."}
interview:
  - q: An agent keeps reporting success on work that turns out broken. What do you change?
    level: intermediate
    a: Give it an external check with an exit code, and ask for the output as evidence. If the check is easy to skip, enforce it with a Stop hook. For qualities a script can't judge, add a separate reviewer with a fresh context and the written requirements. Asking the same agent to be more critical of itself has far less effect.
  - q: What makes a test suite a bad check for an agent?
    level: advanced
    a: Slow or flaky suites get skipped or rerun until they pass. Tests that cover only the happy path pass with broken edge cases. And if the agent may edit the tests, it can make them agree with the bug. Use fast, focused tests, watch changes to test files closely, and confirm that a new test failed before the fix.
---
Ask a developer to write a function without ever running it, and even a very good one will make mistakes. Give them a test, and the same person finds and fixes those mistakes alone. Agents are no different. The strongest thing you can add to a request is not a cleverer sentence, it is **something to check against**.

## From a wish to a check

A check is anything Claude can run or look at that gives a clear answer.

:::compare
title: The same request, with and without a check
tabs:
  - label: Function
    text: |
      **Wish:** "Write a function that validates email addresses."

      **Check:** "Write `validateEmail`. `a@b.co` is valid, `a@b` and `@b.co` are not. Turn these into tests and run them."
  - label: Web page
    text: |
      **Wish:** "Make the dashboard look better."

      **Check:** "Here is a screenshot of the design. Build it, take a screenshot of the result at 1280 and 390 pixels wide, list the differences and fix them."
  - label: Bug
    text: |
      **Wish:** "The build is broken, fix it."

      **Check:** "`npm run build` fails with this error: … Fix the cause and don't silence the error. Show me the build succeeding."
  - label: Speed
    text: |
      **Wish:** "Make the report faster."

      **Check:** "`scripts/bench_report.sh` takes 9 seconds. Get it under 2 without changing its output. Compare against `expected.csv`."
:::

The best checks share one property: they **fail before** the work and **pass after** it. A test that was green from the start has proved nothing about your change. Ask Claude to show both runs.

:::note
kind: tip
title: Ask for evidence, not for assurance
text: |
  "All tests pass" is a claim. The command and its output are evidence, and reading ten lines is quicker than running it again yourself. For a session you weren't watching, it is the only proof you have.
:::

## Four strengths of check

How sure do you need to be? Each step up costs a little more to set up and leaves less to chance.

:::slides
title: The ladder
nodes:
  ask: note 0,3 1 Ask | in the prompt
  goal: note 3,2 2 Goal | a model judges
  hook: gateway 6,1 3 Stop hook | a script judges
  rev: agent 9,0 4 Reviewer | fresh eyes
frames:
  - title: Ask for it in the prompt
    text: "“Run the tests and fix what fails before you stop.” Enough for most work. Claude decides whether to follow it, and nearly always does."
    hot: [ask]
  - title: Set a goal
    text: "`/goal all tests in test/auth pass and lint is clean`. After each turn, a separate model reads the conversation and decides whether the condition is met. If not, Claude keeps going."
    links: ["ask -> goal: more persistent"]
  - title: Add a Stop hook
    text: Your script runs whenever Claude wants to finish. If it exits with code 2, Claude is sent back to work with your message. After eight blocks in a row the session may stop anyway.
    links: ["goal -> hook: enforced"]
  - title: Bring in a reviewer
    text: "`/code-review` hands the diff to an agent that never saw your conversation. It judges the code and not the intentions behind it."
    links: ["hook -> rev: independent"]
    all: true
:::

They work together. A typical setup is a prompt that names the check, a hook that runs the type checker, and a review before the pull request.

### Writing a goal that works

The goal's evaluator reads the conversation. It can't open files or run commands. So write a condition that Claude's own output can prove, with three parts: one measurable end state, how to show it, and what must not change on the way.

```text
/goal every test in test/billing passes, shown by running
`npm test -- billing`, without editing any file in test/.
Stop after 20 turns.
```

:::quiz
questions:
  - q: "Which of these is the best goal?"
    options: ["Improve the code quality in src/", "The app feels fast", "`npm run typecheck` exits 0, shown in the output, with no new `any` types", "Finish the refactor"]
    answer: 3
    why: It has an end state you can measure, says how to prove it, and closes the easiest shortcut.
  - q: "What does a Stop hook do when it exits with code 2?"
    options: ["Sends Claude back to work with your message", "Ends the session", "Deletes the last change", "Asks you for permission"]
    answer: 1
    why: Exit code 2 blocks the action, and here the action is stopping. What you print to standard error tells Claude why.
:::

## Why a second pair of eyes helps

Anthropic's engineers built long-running agents that wrote whole applications. When an agent judged its **own** work, it was generous, even where the result was plainly mediocre. Splitting the job in two worked much better: one agent builds, another tests the result against written criteria.

You can do the same with one sentence:

```text
Use a subagent to review this diff against SPEC.md. Check that every
requirement is implemented and that the edge cases listed there have
tests. Report only gaps that affect correctness. Skip style.
```

That last instruction matters. A reviewer that is asked for problems will find some, whether they matter or not. If you fix every remark, you collect extra layers and tests for cases that can't happen.

:::video
youtube_id: gv0WHhKelSE
title: "Claude Code best practices | Code w/ Claude"
channel: Anthropic
minutes: 26
why: "Listen for how often the advice comes back to tests, screenshots and other feedback the agent can use by itself."
:::

## Checks that can be fooled

An agent under pressure to pass a check may find a way that isn't what you meant. This is rarely sly. It is the shortest path to the goal as written.

| What happens | How to prevent it |
|---|---|
| The failing test is changed or skipped | "Don't edit files in `test/`", or review test changes first |
| The error is caught and hidden | "Fix the cause and don't silence the error" |
| Special code for the one input in the test | Give several inputs, or keep a few cases back |
| A flaky test is rerun until it is green | Fix flaky tests first. They teach agents bad habits, and people too |

:::think
prompt: |
  You ask for a faster report and give the benchmark as the check. Claude gets it from 9 seconds to 0.1. What do you look at first?
answer: |
  Whether the work still happens. A drop of that size often means a cached result, a smaller data set, or an early exit. Compare the **output** with a known good file, and run it with fresh data. It may be a real improvement, such as a missing index. The point is that speed alone was half a check. "Under 2 seconds **and** the same output" is a whole one.
:::

:::cards
title: The lesson in four cards
items:
  - {front: "What makes a check good?", back: "It fails before the change, passes after it, and gives a clear answer."}
  - {front: "Goal or Stop hook?", back: "A goal is judged by a model, for this session. A Stop hook is judged by your script, every time."}
  - {front: "Who should review?", back: "Someone who didn't write it: a fresh subagent, /code-review, or you."}
  - {front: "What do you ask for at the end?", back: "The command and its output, or a screenshot."}
:::
