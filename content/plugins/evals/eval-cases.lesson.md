---
title: Eval cases for a plugin
level: advanced
minutes: 13
summary: Turn “it seemed fine when I tried it” into cases that a command can repeat, with your plugin and without it.
outcomes:
  - Explain what claude plugin eval does in a run
  - Write a case with a realistic prompt and two graders
  - Choose a first set of cases that finds real problems
key_points:
  - A case is a prompt that a user might type, plus checks on the result.
  - Each case runs several times, because one run proves little.
  - Include requests that should not trigger the plugin.
  - Take cases from real failures. Ten good ones beat a hundred invented ones.
references:
  - {kind: docs, title: Test plugins with evals, url: "https://code.claude.com/docs/en/plugin-evals", source: Claude Code docs, minutes: 30, why: "The complete guide, with a reference for every field."}
  - {kind: article, title: Demystifying evals for AI agents, url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic Engineering, minutes: 25, why: "How to think about tasks and graders in general. Read it once and come back to it."}
  - {kind: docs, title: "Skill best practices: evaluation and iteration", url: "https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices", source: Claude docs, minutes: 10, why: "Argues for writing the evals before the skill."}
interview:
  - q: Why run the same case three times?
    level: intermediate
    a: A model doesn't give the same answer each time. One success may be luck and one failure may be bad luck. Several runs turn yes or no into a rate, and the rate is what your users experience. For a close decision I'd use more runs, since three can still mislead.
  - q: Which cases would you write first for a skill that writes release notes?
    level: intermediate
    a: Two or three normal requests in the words that users use, one that reproduces the last real complaint, one with awkward input such as no changes at all, and two that sound similar but shouldn't use the skill. That is about seven. I'd run them on the current version first, because a case that already passes every time tells me little about the next change.
---
Priya improves the wording of the `notes` skill. She tries it once, and it looks better. She ships it. Two days later someone reports that release notes now include internal changes again, a bug that she fixed in March.

She tested the thing she changed, and not the things that already worked. Nobody can keep checking those by hand. That's what **evals** are for.

## What the command does

Claude Code comes with a tool for this:

```bash
claude plugin eval .
```

It takes your **cases**, runs each in a fresh and separate session, and **grades** the result.

:::slides
title: One case, start to finish
nodes:
  k: dataset 0,1.5 Case | prompt and graders
  w: llm 4,0 With plugin | 3 runs
  o: llm 4,3 Without plugin | 3 runs
  g: guardrail 8,1.5 Graders
  r: doc 11,1.5 Report
frames:
  - title: A prompt, as a user would type it
    text: "“What should we tell customers about this week's changes?” The case doesn't mention the skill."
    links: []
    hot: [k]
  - title: Three runs with your plugin
    text: Each one starts in an empty folder with none of your personal settings. Only your plugin is loaded.
    links: ["k ~> w: 3 times"]
  - title: Three runs without it
    text: The same prompt with plain Claude. This tells you whether your plugin made the difference.
    links: ["k ~> o: 3 times"]
  - title: Graders check each run
    text: "Was the skill used? Does the text leave out internal changes? Each grader says pass or fail."
    links: ["w ~> g", "o ~> g"]
  - title: You get two scores
    text: "For example 0.92 with the plugin and 0.40 without. The difference, 0.52, is what your plugin is worth on this case."
    links: ["g ~> r: 0.92 and 0.40"]
:::

Why three times? Because a model can succeed twice and fail once with the very same request. One try tells you what *can* happen. Several tell you **how often**.

These are real model calls and count towards your plan or your bill. One case is six runs, plus a few small calls if a model does the grading. Start small.

## Your first cases

The easiest way is to let Claude interview you:

```bash
claude plugin eval init
```

It reads the plugin, asks what a good result looks like, proposes prompts and graders, and tries them once. You get ordinary files that you can edit:

```text
evals/
├── notes-basic/
│   ├── prompt.md
│   └── graders/
│       ├── no-internal.md
│       └── skill-fired.md
└── not-a-commit-message/
    ├── prompt.md
    └── graders/
        └── skill-quiet.md
```

Do write one by hand too, so that you know what the files say. The prompt comes first:

```markdown
---
max_turns: 10
allowed_tools: Read, Glob, Grep, Skill
---
Here's what was merged this week. What should we tell our customers?

- Export a studio as PDF (#812)
- Upgrade the build server to Node 24 (#815)
- Fix: comments disappeared after a rename (#820)
```

The session starts in an **empty folder**, so everything it needs has to be in the prompt or be set up by the case. And the words are a user's words. If the prompt said "use the notes skill", you'd be testing obedience and not your description.

Then a grader. This one asks a small model to judge:

```markdown
---
type: llm
---
PASS if the text mentions the PDF export and the fix for comments, in words a
customer understands, and does not mention the build server.
FAIL if the build server or Node is mentioned, or if one of the other two
changes is missing.
```

And a second one, which checks a plain fact: was the skill used at all?

```markdown
---
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:[\w-]+:)?notes"'
---
```

:::note
kind: insight
title: One on the result, one on the way there
text: "Give each case both kinds. If the result is good but your skill never ran, Claude managed without you. If the skill ran and the result is bad, its instructions need work. With only one of the two, you couldn't tell."
:::

:::quiz
questions:
  - q: "A case's prompt says: “Use the release-kit notes skill to write release notes.” What's wrong with it?"
    options: ["It can't fail to trigger, so it hides a bad description", "It's too short", "Skills can't be named in prompts", "It needs a file"]
    answer: 1
    why: "Your users won't say that. Test the situation that you worry about."
  - q: "Your case works at home and fails in every eval run with “no such file”. Why?"
    options: ["The graders are wrong", "The model is too small", "Each run starts in an empty folder", "The plugin isn't installed"]
    answer: 3
    why: "Put the material in the prompt, or let the case create files with a setup script."
:::

## Which cases?

More isn't better. A useful first set has **six to ten**, of four kinds:

:::cards
title: Four kinds of case
items:
  - {front: "The normal request", back: "What people ask most often, in two or three different wordings."}
  - {front: "The old bug", back: "Every real complaint becomes a case, so it can't come back unnoticed."}
  - {front: "The awkward input", back: "No changes at all. Eighty changes. A change without a description."}
  - {front: "The near miss", back: "Sounds similar and should NOT use your plugin, such as a request for a commit message."}
:::

People forget the last one. Without near misses you'll "improve" the description until the skill opens for everything, and your score will go up while your plugin gets worse. The grader for it is the same check turned round: `min: 0` and `max: 0` mean "must not be used", and `arm: both` makes sure that it counts.

:::sort
prompt: You're testing the `notes` skill. What kind of case is it?
buckets: [Normal request, Awkward input, Near miss]
items:
  - {text: "“Summarise this week's merges for our customers”", into: Normal request, why: "The main job in ordinary words."}
  - {text: "“Write a commit message for this fix”", into: Near miss, why: "It's about a change, but it isn't for customers."}
  - {text: "“Release notes, please”, with an empty list of changes", into: Awkward input, why: "It should say that there's nothing to announce, and not invent something."}
  - {text: "“Explain what semantic versioning is”", into: Near miss, why: "The topic is close and the task is different."}
:::

## When the plugin talks to a server

Your skill creates a ticket in the tracker. You don't want an eval run to do that for real, three times. So give the case a **stand-in**. A small file describes what the tool should answer:

```markdown
---
expect:
  title: string
---
Created ticket #4821: {{input.title}}
```

Save it as `evals/mocks/tracker/create_issue.md`. In the eval, Claude calls the tool and gets this answer, and the real tracker never hears of it. The `expect` part is a check in itself: if Claude calls the tool without a title, the run fails and tells you why.

:::order
prompt: You're about to change the wording of a skill. What's a good order?
items:
  - Add a case for the problem that you want to fix
  - Run the suite on the old version and note the scores
  - Change one thing
  - Run the same suite again
  - Compare all the cases, not only the new one
why: "Without the first run you have nothing to compare with. And the damage usually shows in a case that you weren't thinking about."
:::

:::think
prompt: |
  All seven cases pass with a score of 1.0, before you've changed anything. Is that good news?
answer: |
  It's pleasant and not very informative. If the cases pass without your plugin as well, they show that Claude can do this anyway, and you should ask what the plugin is for. If they pass only with it, you have a safety net that will catch steps backwards, which is valuable. But it can't show you improvements, because there's no room above 1.0. To learn something new you need harder cases. Collect the requests where a colleague was dissatisfied. A good suite has some cases that you're not sure to pass.
:::
