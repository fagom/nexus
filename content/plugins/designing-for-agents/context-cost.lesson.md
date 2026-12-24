---
title: What your plugin costs
level: intermediate
minutes: 11
summary: Everyone who enables your plugin pays for it in every session. See the bill, then make it smaller.
outcomes:
  - Read the token cost of a plugin
  - Tell the cost that is always there from the cost of using it
  - Reduce it without breaking triggering
key_points:
  - The always-on cost is paid by everyone, every turn, used or not.
  - The cost of a skill's body is paid only when it runs.
  - Hooks cost no context, except for what they print.
  - After you shorten a description, check that the skill still triggers.
references:
  - {kind: docs, title: Measure plugin cost and usage, url: "https://code.claude.com/docs/en/plugins/measure", source: Claude Code docs, minutes: 10, why: "The command, how to read its output, and how to see whether anyone uses the plugin."}
  - {kind: docs, title: Explore the context window, url: "https://code.claude.com/docs/en/context-window", source: Claude Code docs, minutes: 6, why: "An interactive picture of what fills a session."}
  - {kind: article, title: Effective context engineering for AI agents, url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic Engineering, minutes: 15, why: "Why a small context gives better answers, and not only cheaper ones."}
interview:
  - q: Two plugins do the same job. One adds 150 tokens to each session and the other 6,000. Does it matter with a million-token window?
    level: intermediate
    a: Yes. It is sent with every turn, for every user, so it adds up in cost, even with caching. More important, it is 6,000 tokens of text about things that are mostly irrelevant to the task, and that makes it harder for the model to pick the right skill. And people have ten plugins, not one. I'd choose the smaller one unless the larger does something measurably better.
  - q: How do you find out whether anyone still uses your internal plugin?
    level: advanced
    a: Claude Code doesn't report usage to authors. In a company I'd look at the telemetry, which has events for plugins loaded and skills activated. Names of non-official plugins are hidden by default, so an administrator has to switch on the details. In a small team I'd ask people to look at Not used recently in /plugin. If nobody has used a part for months, I'd remove it.
---
When you write a program, a function that nobody calls costs nothing. A plugin is different. A skill that nobody uses is still described to Claude **in every session of every person who has it**.

## Two kinds of cost

:::compare
title: When do you pay?
tabs:
  - label: Always on
    text: |
      The **name and description** of each skill, agent and command, and what your servers say about their tools.

      Everybody pays, on every turn, whether they use it or not. **This is the number to keep small.**
  - label: On use
    text: |
      The **body** of a skill when it runs, and the files it opens.

      Only the person who uses it pays, and gets something for it. A few hundred tokens more here are fine if they help.
  - label: Elsewhere
    text: |
      A **subagent's** reading happens in its own context. It costs money but no space in the main session.

      A **hook** costs no context at all, unless it prints something.
:::

You don't have to estimate. Claude Code tells you:

```bash
claude --plugin-dir ./release-kit plugin details release-kit
```

```text
Component inventory
  Skills (2)  notes, announce
  Agents (1)  customer
  Hooks (1)   PreToolUse  (harness-only — no model context cost)

Projected token cost
  Always-on:   ~130 tok   added to every session

  component    always-on  on-invoke
  notes              ~55       ~410
  customer           ~45       ~190
  announce           ~30       ~120
```

The numbers are estimates, and that's enough. You're looking for the part that is ten times larger than the others. Servers aren't counted here, so for those run `/context` in a session and look at the line for MCP tools.

:::bars
title: Where the always-on tokens of an overgrown plugin go (an example)
unit: tokens
caption: "An invented plugin, to show a typical pattern. Two parts cause most of the cost."
items:
  - {label: "14 skill descriptions", value: 1900, note: "Several of them a whole paragraph"}
  - {label: "Tools of two servers", value: 1400, note: "Only one is used often"}
  - {label: "3 agent descriptions", value: 160}
  - {label: "Hooks", value: 0, note: "No context cost"}
:::

Is 3,460 tokens a lot? For one session, no. Caching makes repeated text cheap too. But add the other nine plugins, and remember what it's made of: text about things that have **nothing to do with the task at hand**. Models work better when the context holds mostly what matters.

A useful yardstick: in the official marketplace, Claude Code highlights a plugin's cost when it reaches **2,000 tokens** for each turn. Aim for a few hundred.

:::quiz
questions:
  - q: "You move two pages from a skill's body into a separate file that the skill mentions. What gets cheaper?"
    options: ["Every session", "Nothing", "Only the first use", "Each use of the skill that doesn't need the file"]
    answer: 4
    why: "The body wasn't always on. The saving comes when the skill runs and Claude doesn't have to open that file."
  - q: "Which change lowers the cost for people who *never* use the skill?"
    options: ["A shorter body", "A faster script", "A shorter description", "A cheaper model"]
    answer: 3
    why: "The description is all they carry around. That's why its words count more than any others."
:::

## Making it smaller

Start with the largest number, and use the first remedy that works.

1. **Delete parts nobody uses.** The best saving there is.
2. **Shorten descriptions.** Cut the introduction, the adjectives, and phrases that say the same thing twice.
3. **Let people start it.** With `disable-model-invocation: true` a skill needs no place in Claude's list. For actions like `announce` you wanted that anyway.
4. **Split the plugin.** Designers don't need the database half. Two plugins let people choose.
5. **Move a server out**, if only a few people need it.

:::slides
title: Trimming a description
nodes:
  a: doc 0,1.5 Before | 96 tokens
  b: doc 5,1.5 After | 38 tokens
  t: search 9,1.5 Trigger test | 10 phrases
frames:
  - title: Before
    text: "“This powerful skill helps you to easily create beautiful, professional release notes. It can be used whenever you want to create release notes for a new release of the product…”"
    links: ["a ~> b: cut"]
  - title: After
    text: "“Writes release notes for customers from the merged changes. Use for release notes, a changelog entry, or telling customers what changed.” The words that were removed didn't help anyone to choose."
    links: ["a -> b"]
    hot: [b]
  - title: Check that it still triggers
    text: Repeat your ten phrases. Shorter is only better if the right requests still open the skill.
    links: ["b ~> t: try again"]
:::

That last step isn't optional. A description has two jobs that pull in opposite directions: **be short**, and **be found**. Cut too much and you've saved 20 tokens on a skill that no longer runs.

:::order
prompt: Your plugin costs 2,600 tokens per session. Put the work in a good order.
items:
  - Look at the numbers for each part
  - Remove the parts that nobody uses
  - Shorten the longest descriptions
  - Test the triggering again
  - Consider splitting it, if it's still large
why: "Measure first, so that you work on the right part. Deleting is free of risk if nobody uses it. Splitting comes last, because it makes work for your users."
:::

## Is anyone using it?

Here's an uncomfortable fact: **Claude Code doesn't tell you who uses your plugin.** Usage is recorded on each person's machine.

If they're colleagues, ask them. Everyone can look in their own Claude Code: `/plugin` shows what wasn't used recently, and `/skill-doctor` lists skills that were never run. In a company, an administrator can collect the same information through telemetry.

It's worth asking twice a year. Plugins grow because adding is pleasant and removing isn't anybody's task.

:::note
kind: insight
title: A small plugin is a kindness
text: "Your users will never thank you for the tokens you saved. They'll only notice that Claude still feels quick and to the point with your plugin installed, and they'll keep it."
:::

:::think
prompt: |
  A teammate suggests one big company plugin with 45 skills, “so that nobody has to think about what to install”. The descriptions come to about 3,500 tokens. What would you propose?
answer: |
  The wish behind it is good: people shouldn't have to choose. But with one big plugin, everybody carries all 45 descriptions, and Claude has to choose among 45 things, many of which sound alike. You can have the convenience without that. Make several small plugins by topic, and one tiny **bundle** for each role that contains nothing but a list of dependencies. A backend developer installs `backend-standard` and gets the four that they need. New people still run one command, and nobody pays for skills that aren't theirs.
:::
