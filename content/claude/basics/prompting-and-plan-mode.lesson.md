---
title: Briefs, specs and plan mode
level: beginner
minutes: 12
summary: Decide how much to settle before any code changes, from a one-line request to an interview that ends in a written spec.
outcomes:
  - Match the amount of planning to the size and risk of a task
  - Use plan mode and review a plan well
  - Have Claude interview you and write a spec
key_points:
  - Planning is worth it when a wrong start would be expensive. A one-file fix needs no plan.
  - In plan mode Claude explores and proposes. File edits wait for your approval, though shell commands can still run.
  - When you don't know what you want yet, ask Claude to interview you and write the answers to a file.
  - Build from a spec in a fresh session, so the work starts with a clean context.
references:
  - {kind: docs, title: Best practices for Claude Code, url: "https://code.claude.com/docs/en/best-practices", source: Claude Code docs, minutes: 25, why: "The source for the interview technique, with many example prompts."}
  - {kind: docs, title: Permission modes, url: "https://code.claude.com/docs/en/permission-modes", source: Claude Code docs, why: "Exactly what plan mode blocks and what it lets through."}
  - {kind: video, title: "Claude Code best practices | Code w/ Claude", url: "https://www.youtube.com/watch?v=gv0WHhKelSE", source: Anthropic, minutes: 26, why: "A tour of working habits from the team, including planning first. Recorded in mid 2025."}
interview:
  - q: When is it a mistake to ask for a plan first?
    level: beginner
    a: When the change is small, easy to check and easy to undo. The plan then costs more to read than the diff would. Planning pays when the work crosses many files, touches data or an interface others use, or has two reasonable designs.
  - q: What do you look for when reviewing an agent's plan?
    level: intermediate
    a: Whether it read the right code, which existing pieces it reuses, what it decided without asking, how it will prove the result, and what it leaves out. The unstated decisions are the most valuable to catch, because they are cheap to change now and costly after the code exists.
---
A clear message is often enough. For bigger work, one question comes first: how much should be settled before code starts to change? Settle too little and you get a polished answer to the wrong question. Settle too much and you have done the work yourself.

## Three sizes of request

| Size | Example | How to start |
|---|---|---|
| Small and clear | Fix a typo, add a field, repair a failing test | Just ask |
| Medium, one right direction | Add pagination that follows an existing pattern | Ask, naming the pattern and the check |
| Large or uncertain | Add rate limiting, change how sessions are stored | Plan first |

The dividing line is not the number of lines. It is the **cost of a wrong start**. A migration of twelve lines can deserve more planning than a page of new styling.

:::sort
prompt: Just ask, or plan first?
buckets: [Just ask, Plan first]
items:
  - {text: "Rename a button label", into: Just ask, why: "Reading a plan would take longer than reading the change."}
  - {text: "Split the user table into two", into: Plan first, why: "It touches data, and a wrong start is hard to undo."}
  - {text: "Make one flaky test reliable", into: Just ask, why: "One place, with a clear check. If it turns out to be deeper, you can plan then."}
  - {text: "Move from REST to GraphQL for the mobile app", into: Plan first, why: "Several designs are reasonable, and other people depend on the result."}
:::

## Plan mode

In **plan mode** Claude researches and writes a proposal before it changes your code. Press `Shift+Tab` until the status bar shows plan mode, start a message with `/plan`, or launch with `claude --permission-mode plan`. In newer terminal versions `/plan` may open the plan in a sidebar instead, where you can comment on single lines.

:::slides
title: From question to approved plan
nodes:
  you: user 0,1 You
  llm: llm 3,1 Claude
  code: search 6,0 Codebase | read only
  plan: doc 3,3.2 The plan
frames:
  - title: You describe the goal
    text: Say what you want and what you care about. You don't need to know which files are involved.
    links: ["you ~> llm: add rate limits"]
  - title: Claude explores
    text: It reads and searches. Edits through its file tools wait until you approve. Shell commands can still run while it explores, so this is not a sealed read-only mode.
    links: ["llm ~> code: read", "code -> llm: findings"]
  - title: It writes a plan
    text: The plan names files, steps and checks. It may ask you to choose between options first.
    links: ["llm ~> plan: propose"]
  - title: You review
    text: Approve and let it work in auto mode, approve and check each edit, or keep planning. `Ctrl+G` opens the plan in your text editor so you can change it directly.
    links: ["plan ~> you: review", "you -> llm: approve or revise"]
    all: true
:::

:::note
kind: warning
title: Plan mode is a way of working, not a safety wall
text: File edits are held back, but a shell command run during planning can still change files. If something must never be touched, use a deny rule, which the [next lesson](/learn/claude/basics/permissions-and-safety) explains.
:::

## Read a plan like a reviewer

It is tempting to skim and press yes. Spend your attention on five questions:

1. **Did it read the right code?** If the plan never mentions the module you had in mind, ask why.
2. **What does it reuse?** A new helper next to an old one is a common flaw.
3. **What did it decide without asking?** Look for quiet choices about names, storage and error handling.
4. **How will it prove the result?** "Run the tests" is weaker than "add a test that sends 101 requests and expects the last to get a 429".
5. **What is left out?** A good plan says what it won't do.

:::think
prompt: |
  A plan for rate limiting says: *"Store counters in memory in the API process, limit 100 requests a minute per IP address, return 429."* Your API runs on four servers behind a load balancer. What do you ask for?
answer: |
  Counters in memory are **per process**, so a client could make up to 400 requests a minute, and every restart resets the count. Ask for a shared store, such as the Redis you may already run. Then ask about the key: many users can share one IP address in an office, so signed-in requests should probably count per user or API key. Both were quiet decisions in a plan that otherwise looks fine.
:::

## Let Claude interview you

Sometimes you can't write a good brief because you haven't thought it through. Turn the task round:

```text
I want to add rate limiting to the public API but haven't thought
it through. Interview me until you could write the spec, then
write it to SPEC.md.
```

Claude asks about the things you skipped: limits per user or per key, what happens over the limit, what is out of scope. The result is a file you can read, correct and share.

Then start a **fresh session** and ask it to build from `SPEC.md`. The new session doesn't carry the back and forth of the interview, only the outcome. The spec also becomes the yardstick for a review at the end.

:::quiz
questions:
  - q: Why build from the spec in a new session?
    options: ["Old sessions can't edit files", "It uses a better model", "The context starts clean, with only the decisions that count", "Specs only load at startup"]
    answer: 3
    why: The interview contains ideas you rejected. They take up room and can pull the work off course.
  - q: In plan mode, which of these can still happen before you approve?
    options: ["A shell command runs while Claude explores", "Claude rewrites a source file with its edit tool", "A pull request is merged", "Nothing at all"]
    answer: 1
    why: Commands used for exploring can run. Edits with the file tools wait for you.
:::

:::video
youtube_id: gv0WHhKelSE
title: "Claude Code best practices | Code w/ Claude"
channel: Anthropic
minutes: 26
why: "Pay attention to how planning, small steps and checks fit together. Some shortcuts shown have changed since."
:::

Planning decides what should happen. Permissions decide what is allowed to happen, and they come next.
