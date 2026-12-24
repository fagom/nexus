---
title: Prompting that works
level: beginner
minutes: 13
summary: Give the model what it can't know, say what done looks like, and drop the tricks that stopped mattering.
outcomes:
  - Turn a vague request into one that succeeds first time
  - Use examples and structure when they earn their place
  - Spot old prompting advice that no longer helps
key_points:
  - A good prompt supplies facts the model cannot see and says how you will judge the result.
  - Say what you want in plain, direct sentences, and give the reason behind an unusual rule.
  - Two or three good examples fix a format better than a page of description.
  - Phrases such as "think step by step" are now ordinary text. Depth is set by the effort level.
references:
  - {kind: docs, title: Prompt engineering overview, url: "https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview", source: Claude docs, why: "Anthropic's current guide, kept up to date for each new model."}
  - {kind: video, title: "Prompting 101 | Code w/ Claude", url: "https://www.youtube.com/watch?v=ysPbXH0LpIE", source: Anthropic, minutes: 25, why: "Two Anthropic engineers improve one real prompt live, step by step."}
  - {kind: video, title: "AI prompt engineering: A deep dive", url: "https://www.youtube.com/watch?v=T9aRN5JkmL8", source: Anthropic, minutes: 77, why: "A round-table on how experienced people think about prompts. Good for a walk."}
  - {kind: docs, title: Best practices for Claude Code, url: "https://code.claude.com/docs/en/best-practices", source: Claude Code docs, why: "The section on telling Claude what it can't see applies far beyond coding."}
interview:
  - q: A prompt gives good answers four times out of five. How do you improve it?
    level: intermediate
    a: Collect the failures first and read them. Usually they share a cause, such as a missing fact, an ambiguous instruction or a case nobody described. Fix that cause, then rerun the whole set, including the cases that passed, so the fix does not break something else. Adding emphasis without knowing the cause mostly moves the failures around.
  - q: When do examples in a prompt hurt?
    level: intermediate
    a: When they are too alike. The model copies patterns you did not intend, such as length, tone or always choosing the same category. Use a few varied examples that include an awkward case, and make sure none of them contradicts the written instructions.
---
Imagine a brilliant new colleague on their first morning. They know the field better than you do. They have never seen your project, they don't know what was decided last week, and they will not say "I was guessing" unless you ask. Writing for Claude is writing a brief for that person.

## Give it what it can't see

Most weak prompts are missing facts. Compare these two requests:

:::compare
tabs:
  - label: Before
    text: |
      ```text
      Fix the login bug.
      ```

      Which bug? Seen by whom? Fixed according to what? The model has to guess all three.
  - label: After
    text: |
      ```text
      Users report that login fails after their session times out.
      Look at the token refresh code in src/auth/. Write a failing
      test that reproduces it, then fix it.
      ```

      It names the **symptom**, the **place** and the **proof**.
:::

The second version is not longer for the sake of length. Every sentence carries something the model could not have known. A useful test for any line in a prompt has two parts:

1. Could Claude find this out by itself?
2. Would it actually go and look?

If both answers are yes, leave the line out. If either is no, it belongs in the prompt.

## Say what done looks like

People often describe the activity ("improve this function") and forget the goal ("it must stay under 50 ms and keep the same public signature"). Say how you will judge the result. That helps twice: Claude aims better, and it can check its own work before it hands it over.

Limits count as well. Current models read a request fairly literally and build the smallest thing that satisfies it. If you want more, say so. "Be ambitious: handle empty and error states, and wire up saving" tells Claude about **scope**, which only you know.

:::note
kind: tip
title: Explain the odd rules
text: |
  "Never use ellipses" is a rule. "Never use ellipses, because this text is read aloud and the voice engine can't pronounce them" is a rule with a reason. With the reason, Claude also handles cases you forgot to list.
:::

:::think
prompt: |
  You ask Claude: *"Write a summary of this incident report."* The result is accurate, but your manager finds it useless. What was missing from the prompt?
answer: |
  Mostly the **reader and the purpose**. Something like: "Summarise this for a director who has two minutes and must decide whether to delay Friday's launch. Lead with the customer impact, then the cause, then what is still at risk. At most 120 words, no internal service names." The original prompt gave a task with no way to tell a good summary from a poor one.
:::

## Show, when telling is slow

Some things are hard to describe and easy to show: a house style, a tricky category, the exact shape of an output. Put two or three examples in the prompt. This is called **few-shot prompting**.

Choose examples that differ from one another and include one awkward case. If every example is short and cheerful, you will get short and cheerful every time.

For longer prompts, separate the parts so instructions and material don't blur together. Headings work, and so do simple tags:

```text
<policy>
Refunds are allowed within 30 days of delivery.
</policy>

<email>
{{the customer's message}}
</email>

Classify the email as refund, exchange or other, using the policy above.
If the policy does not settle it, answer "other" and say why in one sentence.
```

Notice the last line. It gives the model a way out. Without one, an unclear case gets forced into a wrong answer.

:::video
youtube_id: ysPbXH0LpIE
title: "Prompting 101 | Code w/ Claude"
channel: Anthropic
minutes: 25
why: "Watch how each version of the prompt fixes one specific failure of the version before. That loop is the whole craft."
:::

## Advice that has expired

Models change faster than blog posts. Several habits from 2023 and 2024 are now neutral at best.

| Old habit | Today |
|---|---|
| "Think step by step" | Ordinary text. Current models think before answering on their own, and the **effort** setting controls how much. |
| "You are a world-class expert…" | A role can set tone and focus. It does not add knowledge. |
| IMPORTANT, NEVER, ALWAYS in capitals | Rarely needed. If a plain rule is missed, look for a conflict or a prompt that has grown too long. |
| Writing the start of the answer for Claude | Not accepted by current models in the API. Ask for the format or use [structured output](/learn/claude/api/structured-output). |
| Setting temperature to 0 | Current models no longer accept sampling settings. |

:::quiz
title: Old or current?
questions:
  - q: You want deeper reasoning on a hard problem in the API. What do you change?
    options: ["Add 'think very hard' in capitals", "Raise the effort level", "Lower the temperature", "Ask the same question twice in one prompt"]
    answer: 2
    why: Effort is the real control for how much the model thinks. Wording can nudge it a little within that level.
  - q: "Which line adds the most to a prompt for changing your codebase?"
    options: ["You are a senior engineer with 20 years of experience", "Please write clean code", "This is written in TypeScript", "src/legacy is still live, but do not copy its patterns"]
    answer: 4
    why: Claude can see that the code is TypeScript. It cannot see that half the code is a bad example to follow.
:::

## Improve a prompt like an engineer

A prompt you use once needs little care. A prompt that runs a thousand times a day deserves the same treatment as code.

:::order
prompt: Put this improvement loop in order.
items:
  - Collect real inputs, including awkward ones
  - Write down what a good result is for each
  - Run the prompt on all of them
  - Read the failures and find the shared cause
  - Change one thing, then run everything again
why: Changing one thing at a time tells you what helped. Rerunning everything shows what the change broke. Module 7 turns this loop into proper evals.
:::

You now have the two foundations: what the model sees, and how to brief it. Next you put both to work in a real project with Claude Code.
