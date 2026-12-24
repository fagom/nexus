---
title: Descriptions that trigger at the right time
level: intermediate
minutes: 12
summary: One or two sentences decide if your skill is ever used. How to write them, and how to notice when they fail.
outcomes:
  - Write a description that says when and not only what
  - Fix a skill that never triggers, and one that triggers too often
  - Test triggering with a small set of real phrases
key_points:
  - The description is the only part Claude sees when it decides.
  - Say what it does, then when to use it, in the words people really use.
  - Two skills with overlapping descriptions compete. Say where one ends.
  - Collect phrases that should trigger it and phrases that shouldn't, and try both.
references:
  - {kind: docs, title: "Skill authoring best practices: effective descriptions", url: "https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices", source: Claude docs, minutes: 20, why: "Good and bad descriptions next to each other."}
  - {kind: article, title: "Lessons from building Claude Code: how we use skills", url: "https://claude.com/blog/lessons-from-building-claude-code-how-we-use-skills", source: Claude blog, minutes: 11, why: "Makes the key point in one line: the description is for the model, not for people."}
  - {kind: docs, title: Test plugins with evals, url: "https://code.claude.com/docs/en/plugin-evals", source: Claude Code docs, minutes: 30, why: "How to measure triggering properly, once trying by hand isn't enough."}
interview:
  - q: A skill works perfectly when called by name but is never chosen by the model. How do you debug it?
    level: intermediate
    a: The body is fine, so the description is the suspect. I write down five ways that real users phrase the request and compare the words. Usually the description says what the skill is and not when it applies, or it uses internal names. I rewrite it with the situations and the users' words, then try the same five phrases in fresh sessions, along with a few that shouldn't trigger it.
  - q: What are the risks of making a description very broad?
    level: intermediate
    a: The skill fires on tasks it wasn't made for, fills the context and pushes Claude towards the wrong procedure. It also competes with neighbouring skills, so those trigger less. I'd describe the real scope and add a boundary, such as "not for internal changelogs", when there is a known confusion.
---
Priya's skill is finished, and a colleague asks Claude: "Can you write something for our customers about version 2.4?" Claude writes something. It never touches the skill. Three hours of good instructions sat there unread.

The skill wasn't bad. It was **never opened**.

## The only thing Claude sees

At the start of a session Claude gets a list: every skill with its name and description. Nothing else. When your colleague asks for something, Claude scans that list and decides whether one of them fits.

:::slides
title: How a skill gets chosen
nodes:
  u: user 0,1.5 Colleague
  c: llm 4,1.5 Claude
  a: doc 8,0 notes | description
  b: doc 8,1.8 review | description
  d: doc 8,3.6 deploy | description
frames:
  - title: A request arrives
    text: "“Can you write something for our customers about version 2.4?”"
    links: ["u ~> c: request"]
  - title: Claude compares it with the list
    text: It has three short descriptions. It can't look inside the skills, so a perfect body doesn't help here.
    links: ["a -> c", "b -> c", "d -> c"]
  - title: "With “Release notes generator”: no match"
    text: The colleague never said “release notes”. The description gave Claude no hint that this is the same thing.
    links: ["c ~> u: writes it alone"]
  - title: With a better description it matches
    text: "“…Use when someone wants to tell customers what changed in a version.” Now it fits, and the skill opens."
    links: ["a ~> c: chosen", "c -> u: uses the skill"]
:::

People tend to write descriptions for people, as a label: *Release notes generator*. The model needs something else: **an answer to the question "is this the moment?"**

## A shape that works

Two parts: **what it does**, then **when to use it**.

```yaml
description: >
  Writes release notes for customers from the merged changes. Use when
  someone asks for release notes, a changelog entry, a "what's new" text,
  or wants to tell customers what changed in a version.
```

:::compare
title: Four attempts at the same skill
tabs:
  - label: A label
    text: |
      *Release notes generator*

      Says what it is, and not when it applies. It triggers only if someone happens to use exactly these words.
  - label: Internal words
    text: |
      *Runs the RK-2 comms pipeline for GA cuts*

      Perfectly clear to four people. Nobody types this, so nothing matches.
  - label: Too greedy
    text: |
      *Use for any writing task about the product*

      It opens for support emails, documentation and commit messages, and gets in the way of all of them.
  - label: What and when
    text: |
      *Writes release notes for customers from the merged changes. Use when someone asks for release notes, a changelog entry, or wants to tell customers what changed in a version.*

      It names the task, the situations, and the words people really say.
:::

A few habits help:

- **Use the users' words.** Look at how your colleagues ask in chat. If they say "shipping blurb", put "shipping blurb" in.
- **Put the most important part first.** When there are many skills, long descriptions may be shortened.
- **Write about the skill, not to the reader.** "Writes release notes…", not "I can help you with…".
- **Keep it to a sentence or three.** It's paid for in every session, as the next lesson shows.

:::quiz
questions:
  - q: "Which description will trigger most reliably when it should?"
    options: ["“Database helper”", "“Helps with everything about data”", "“Writes and checks SQL migrations. Use when adding or changing a table, column or index.”", "“Version 2 of the migration skill, see README”"]
    answer: 3
    why: "It names the task and three concrete situations. The first two are too thin or too wide, and the last tells Claude nothing it can use."
  - q: "Where should the sentence “Use when…” go?"
    options: ["In the body of the skill", "In the description", "In the README", "In the manifest"]
    answer: 2
    why: "The body is read only after the skill was chosen. By then the information is too late."
:::

## When it triggers too often

The opposite problem is quieter. The `notes` skill opens each time anyone writes a commit message, and suddenly commits sound like advertising.

Draw the border in the description:

```yaml
description: >
  Writes release notes for customers from the merged changes. Use when
  someone asks for release notes or wants to tell customers what changed.
  Not for commit messages or internal changelogs.
```

Add such a "not for" only when you've **seen** the confusion. A list of everything the skill isn't would cost words and help nobody.

Neighbours need the same care. If your plugin has `notes` and `announce`, a request like "tell people about 2.4" fits both. Say in each one what makes it different: one *writes the text*, the other *posts an approved text*. If you can't put the difference in a few words, perhaps it's one skill.

:::sort
prompt: "The description says: “Writes release notes for customers from merged changes. Not for commit messages.” What should happen?"
buckets: [Should trigger, Should not trigger]
items:
  - {text: "“What do we tell customers about 2.4?”", into: Should trigger, why: "Different words for the same task."}
  - {text: "“Write a commit message for this fix”", into: Should not trigger, why: "Named as out of bounds."}
  - {text: "“Draft the what's-new section for the newsletter”", into: Should trigger, why: "It's about telling customers what changed."}
  - {text: "“When did we release 2.3?”", into: Should not trigger, why: "A question about a date. Nothing has to be written."}
:::

## Test it like anything else

You can't judge a description by reading it. You wrote it, so it looks obvious to you. Try it:

1. Write down **five phrases** that should open the skill. Take real ones from chat if you can.
2. Write down **five near misses** that shouldn't.
3. Say each in a **fresh** session, and note whether the skill opened.
4. Change the description, then repeat **all ten**. A fix for one phrase often breaks another.

This takes ten minutes. Later, in the evals module, a command will do it for you and repeat each phrase several times, since the same phrase can succeed twice and fail once.

:::note
kind: insight
title: The same rule applies everywhere
text: "Subagents are chosen by their description. So are the tools on your server. The skill you learn here, writing for the moment of choosing, works for all of them."
:::

:::think
prompt: |
  A colleague improves a skill by making its description twice as long, with every possible phrase in it. In his test it now triggers every time. What would you want to know before accepting the change?
answer: |
  First, whether he tried any near misses. A description that matches everything also passes his test. Second, what it does to the neighbours: with his long list of phrases, requests that belong to other skills may now end up here. Third, the cost, because all those words are in every session for every user. Often a shorter version that names the *situation* catches phrases that no list contains. I'd ask him to run the same ten phrases with both versions and compare.
:::
