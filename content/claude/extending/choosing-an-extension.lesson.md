---
title: Choosing the right extension
level: intermediate
minutes: 11
summary: CLAUDE.md, rules, skills, hooks, subagents, MCP servers and plugins solve different problems. One question at a time leads to the right one.
outcomes:
  - Name what each extension type is for in one sentence
  - Pick the right one from the problem you have
  - Compare what each costs in context
key_points:
  - Start from the problem. Is it missing knowledge, a repeated procedure, a guarantee, isolation or access?
  - Instructions guide, hooks guarantee, and that is the most important difference.
  - Skills cost a line until they are used. CLAUDE.md costs its full length in every session.
  - Add an extension after the second time something goes wrong, not before the first.
references:
  - {kind: docs, title: Extend Claude Code, url: "https://code.claude.com/docs/en/features-overview", source: Claude Code docs, minutes: 15, why: "The official overview, with tables comparing similar features and their context cost."}
  - {kind: docs, title: Explore the .claude directory, url: "https://code.claude.com/docs/en/claude-directory", source: Claude Code docs, why: "Shows where each file lives and when it is read."}
  - {kind: video, title: "Don't Build Agents, Build Skills Instead", url: "https://www.youtube.com/watch?v=CEvIs9y1uog", source: "AI Engineer, Barry Zhang and Mahesh Murag", minutes: 16, why: "Anthropic's argument for adding know-how to a general agent, over building a new agent for each job."}
interview:
  - q: How do you decide between a skill and a subagent?
    level: intermediate
    a: A skill is knowledge or a procedure that joins the current conversation. A subagent is a separate worker with its own context that reports back. Use a skill when the main session should do the work with better instructions, and a subagent when the work would flood the session or needs fewer tools. They combine well, since a skill can run in a subagent.
  - q: A teammate wants an MCP server for every tool the company uses. What is your advice?
    level: intermediate
    a: Start with what is used daily and check whether a command-line tool already does it, since Claude can use those with no setup. Each server adds maintenance, credentials and a path for untrusted text into the session. Add one when there is no good command-line tool or when access needs to be narrower than a shell gives.
---
You can use Claude Code for months without changing anything. Then you notice a pattern. You keep typing the same reminder, or pasting the same log, or walking through the same release steps. That repetition is the signal to extend it. The only hard part is knowing with what.

## Start from the problem

There are seven common building blocks. It is easier to choose if you ignore their names at first and describe what is bothering you.

| What bothers you | What you need | Building block |
|---|---|---|
| "It doesn't know our conventions" | Knowledge in every session | `CLAUDE.md` |
| "It forgets the API rules, but only there" | Knowledge for some files | A path rule |
| "I explain the release steps every time" | A procedure on demand | A **skill** |
| "It must *always* format after an edit" | A guarantee | A **hook** |
| "Research fills up my session" | A separate worker | A **subagent** |
| "It can't see our issue tracker" | Access to a system | An **MCP server**, or a command-line tool |
| "The whole team needs this setup" | A package | A **plugin** |

:::slides
title: Five questions, asked in order
nodes:
  q: user 0,2 Your problem
  hook: gateway 3.4,0 Hook | must always happen
  mcp: service 6.4,0 MCP or CLI | needs access
  sub: agent 3.4,4 Subagent | needs own space
  skill: doc 6.4,4 Skill | needed sometimes
  md: note 9.2,2 CLAUDE.md | needed always
frames:
  - title: Must it happen every time, with no exceptions?
    text: Then don't leave it to a model. A hook runs your command at a fixed moment. For forbidding something, a deny rule is simpler still.
    links: ["q ~> hook: yes"]
  - title: Is something out of reach?
    text: Data in another system needs a connection. If a good command-line tool exists, such as `gh` for GitHub, that may be all you need.
    links: ["q ~> mcp: yes"]
  - title: Would the work flood your session?
    text: A subagent does it in its own context and returns a short report.
    links: ["q ~> sub: yes"]
  - title: Is it knowledge you need now and then?
    text: A skill. Its description is always visible, and its text loads when the task calls for it.
    links: ["q ~> skill: yes"]
  - title: Is it knowledge you need nearly always?
    text: Only now is `CLAUDE.md` the answer. Many people start here and end up with a file nobody reads, including Claude.
    links: ["q ~> md: yes"]
    all: true
:::

:::sort
prompt: Match each wish to a building block.
buckets: [Hook, Skill, Subagent, MCP or CLI, CLAUDE.md]
items:
  - {text: "Run the type checker whenever Claude says it is done", into: Hook, why: "A fixed moment and no exceptions."}
  - {text: "Read the error reports in Sentry", into: MCP or CLI, why: "The data lives in another system."}
  - {text: "Follow our 12 steps for a database migration", into: Skill, why: "A procedure you need now and then."}
  - {text: "Tests need `REDIS_URL`, or they hang", into: CLAUDE.md, why: "One line that matters in almost every session."}
  - {text: "Search 500 files for uses of an old helper", into: Subagent, why: "Much reading, and a short answer."}
:::

## Guide or guarantee?

If you remember one thing from this module, make it this. Text that the model reads is **guidance**. Something the harness runs is a **guarantee**.

| | Guidance | Guarantee |
|---|---|---|
| Lives in | `CLAUDE.md`, rules, skills, prompts | Hooks, permission rules, tool lists |
| Followed by | The model, with judgement | The harness, every time |
| Good for | "Prefer small functions" | "Never write to `prod/`" |
| Weak at | Rules without exceptions | Anything that needs judgement |

Neither is better. "Keep functions small" makes a terrible hook, because it depends. "Never commit secrets" makes a terrible instruction, because it doesn't.

:::quiz
questions:
  - q: "Which of these should NOT be left to an instruction in CLAUDE.md?"
    options: ["Prefer composition over inheritance", "Explain unusual decisions in a comment", "Never write to the production database", "Name tests after the behaviour they check"]
    answer: 3
    why: It has no exceptions and a mistake is expensive. Use a deny rule, and credentials that can't write.
  - q: "A review checklist is needed for about one session in ten. What is the best home?"
    options: ["CLAUDE.md, so it is never missed", "A hook on every edit", "An MCP server", "A skill"]
    answer: 4
    why: It loads when a review happens and costs one line of description in the other nine sessions.
:::

## Each one has a price

Extensions share the context window with your work, so it helps to know what each one costs.

:::compare
title: What it adds to your context
tabs:
  - label: CLAUDE.md
    text: Its **full text, in every session**. Two hundred lines are around 2,000 to 3,000 tokens, before you've asked for anything.
  - label: Skill
    text: "**One description** in every session, and the full text only when used. Twenty skills cost less than one long `CLAUDE.md`."
  - label: MCP server
    text: "**Names of its tools** at the start. The detailed definitions are looked up when needed. Tool results can be large, so prefer servers that return little."
  - label: Subagent
    text: "Its **description** in every session. The work itself happens in another window, and only the report comes back."
  - label: Hook
    text: "**Nothing**, unless it prints something for Claude to read. It runs outside the model."
:::

## Grow it slowly

It is tempting to install thirty skills on day one. Most will never fire, some will contradict each other, and you'll spend your time on the setup and not on the work.

:::order
prompt: A setup that stays useful tends to grow like this. Put it in order.
items:
  - Work without extensions and notice what you repeat
  - Fix a repeated mistake with one line in CLAUDE.md
  - Move a line that keeps growing into a skill
  - Turn a rule that is still broken into a hook
  - Package what works for the team as a plugin
why: Each step answers a problem you have actually had, so every piece has a reason to exist. It also tells you what you can delete later.
:::

:::note
kind: tip
title: Let Claude build it
text: |
  You rarely have to write these files by hand. At the end of a good session, say: "We've done this release by hand twice now. Turn what we did into a skill." It has just seen every step, including the ones that went wrong.
:::

:::video
youtube_id: CEvIs9y1uog
title: "Don't Build Agents, Build Skills Instead"
channel: AI Engineer
minutes: 16
why: "The talk that explains why know-how in simple folders goes further than a new agent for every task."
:::

:::think
prompt: "Think back over your last five sessions. What did you type more than once?"
answer: |
  Whatever comes to mind is your first extension. If it was a **fact**, add a line to `CLAUDE.md`. If it was a **list of steps**, make a skill. If it was a **reminder** ("you forgot to format again"), make a hook. If it was **pasted text** from another tool, connect that tool. The next four lessons show how to build each one.
:::
