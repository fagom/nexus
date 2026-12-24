---
title: CLAUDE.md and memory
level: beginner
minutes: 13
summary: Carry knowledge from one session to the next without filling every session with things nobody needs.
outcomes:
  - Write a short CLAUDE.md that earns its place
  - Put a rule where it loads only when it matters
  - Tell your instructions apart from Claude's own notes
key_points:
  - Write down only what Claude can't find in the code, or would have to rediscover every session.
  - Keep CLAUDE.md under about 200 lines. Everything in it is paid for in every session.
  - Path-scoped rules and skills load when needed. CLAUDE.md always loads.
  - Auto memory is Claude's own notebook. You can read, edit and delete it.
references:
  - {kind: docs, title: How Claude remembers your project, url: "https://code.claude.com/docs/en/memory", source: Claude Code docs, minutes: 20, why: "Load order, imports, rules, AGENTS.md and auto memory in full."}
  - {kind: docs, title: "Best practices: keep CLAUDE.md short", url: "https://code.claude.com/docs/en/best-practices", source: Claude Code docs, why: "The two-question test in this lesson comes from here."}
  - {kind: article, title: Effective context engineering for AI agents, url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic Engineering, minutes: 15, why: "Why every extra line has a cost, explained from how models pay attention."}
interview:
  - q: A team's CLAUDE.md has grown to 900 lines and Claude keeps missing rules. What do you do?
    level: intermediate
    a: Delete what the code already shows. Move procedures into skills and rules for one folder into path-scoped rule files. Turn rules without exceptions into hooks or deny rules. What remains should be commands, traps and decisions. Then check for contradictions, because the model may follow either side of one.
  - q: What is the difference between CLAUDE.md and auto memory?
    level: beginner
    a: You write CLAUDE.md, it is usually shared through git, and it holds instructions. Claude writes auto memory for itself, it stays on your machine per repository, and it holds things learned from your corrections. Both are context that guides the model. Neither enforces anything.
---
Every session starts with an empty context. Without help, Claude rediscovers your test command each morning and repeats the mistake you corrected yesterday. Two mechanisms carry knowledge forward: files **you** write and notes **Claude** writes.

## What belongs in CLAUDE.md

`CLAUDE.md` is a plain markdown file that Claude Code loads at the start of every session. Since it is always there, each line costs a little attention on every task, related or not.

Use the two questions from the prompting lesson. Could Claude find this by reading the code? Would it actually go and look? If both are yes, leave it out.

:::sort
prompt: Does it belong in CLAUDE.md?
buckets: [Write it down, Leave it out]
items:
  - {text: "The command that runs a single test file", into: Write it down, why: "Short, used constantly, and annoying to rediscover."}
  - {text: "The project uses React and TypeScript", into: Leave it out, why: "Obvious from the first file it opens."}
  - {text: "`src/legacy/` is live, but new code must not copy its style", into: Write it down, why: "The code itself gives the opposite impression."}
  - {text: "Write clean, readable code", into: Leave it out, why: "Too vague to act on or to check."}
  - {text: "Integration tests need `DATABASE_URL` set", into: Write it down, why: "A trap that costs several minutes each time."}
:::

A good file is short enough to read in a minute:

```markdown
# Commands
- Run one test file: pnpm vitest run path/to/file.test.ts
- Typecheck: pnpm tsc --noEmit

# Conventions
- Use the error helpers in src/lib/errors.ts, never throw raw strings
- src/legacy/ is live, but don't copy its patterns

# Traps
- Integration tests need DATABASE_URL, see .env.example
```

You don't have to start from nothing. `/init` writes a first version from your code, and then your job is mostly deleting. `/doctor` suggests cuts, and `/doctor prompt-audit` looks for stale lines and contradictions.

:::note
kind: tip
title: Make rules checkable
text: |
  "Format code properly" can't be verified. "Use 2-space indentation" can. If you couldn't tell from a diff whether a rule was followed, rewrite it or drop it.
:::

## Where the files live

Several files can apply at once. They are added together, from the broadest to the most specific.

| Scope | File | Shared with |
|---|---|---|
| You, everywhere | `~/.claude/CLAUDE.md` | Nobody |
| The project | `./CLAUDE.md` or `./.claude/CLAUDE.md` | Your team, through git |
| You, in this project | `./CLAUDE.local.md` (add it to `.gitignore`) | Nobody |
| Your organisation | A managed file set up by IT | Everyone |

A `CLAUDE.md` inside a subfolder loads only when Claude works in that folder, which suits a large repository.

If your project already has an `AGENTS.md` for other tools, Claude reads that when there is no `CLAUDE.md`. To use both, put `@AGENTS.md` in your `CLAUDE.md`. The `@path` form imports any file.

## Load it only when it matters

:::slides
title: Four places for a piece of knowledge
nodes:
  ctx: doc 0,1.5 Session context
  md: note 4,0 CLAUDE.md | always
  rule: note 4,1 Path rule | when files match
  skill: note 4,2 Skill | when the task fits
  hook: gateway 4,3 Hook | never in context
frames:
  - title: CLAUDE.md is always present
    text: Right for facts that matter in most sessions, such as commands, traps and team decisions.
    links: ["md ~> ctx: every session"]
  - title: A path rule waits for matching files
    text: A file in `.claude/rules/` with a `paths` list loads only when Claude works with files that match.
    links: ["rule ~> ctx: on src/api/**"]
  - title: A skill waits for the task
    text: Only its one-line description is always present. The full text loads when the task calls for it. Right for procedures.
    links: ["skill ~> ctx: on demand"]
  - title: A hook doesn't advise, it runs
    text: For a rule without exceptions. The harness runs it, so it needs no space in the context at all.
    hot: [hook]
:::

Here is a path rule, saved as `.claude/rules/api.md`:

```markdown
---
paths:
  - "src/api/**/*.ts"
---
- Validate request bodies with the schemas in src/api/schemas/
- Every new endpoint needs an entry in openapi.yaml
```

## Claude's own notes

**Auto memory** is a folder where Claude saves what it learns from working with you, such as a preference you corrected twice. It belongs to one repository on your machine. At the start of a session Claude loads the first 200 lines, or 25 KB, of its index file, `MEMORY.md`. Longer notes sit beside it and are read when needed.

Type `/memory` to see and edit all of this. It is worth a look now and then, since a wrong note repeats its mistake in every session.

:::quiz
questions:
  - q: "A rule is in CLAUDE.md, written clearly, and Claude still breaks it once a week. It must never be broken. What now?"
    options: ["Write IMPORTANT in front of it", "Repeat it in three places", "Turn it into a hook or a deny rule", "Move it to the top of the file"]
    answer: 3
    why: Instructions are guidance. A rule without exceptions belongs in the harness.
  - q: "Your release procedure has 14 steps. Where should it go?"
    options: ["A skill", "CLAUDE.md", "Auto memory", "A path rule"]
    answer: 1
    why: You release once a week, but CLAUDE.md is loaded in every session. A skill loads only when you release.
  - q: "Who writes auto memory?"
    options: ["You", "Your team, through git", "The IT department", "Claude"]
    answer: 4
    why: It is Claude's notebook, though you can read and correct it.
:::

:::think
prompt: |
  Think of your own project. Which three things do you explain to every new colleague that they could not find in the code?
answer: |
  Those three are the start of your `CLAUDE.md`. Typical answers: how to run the tests that matter, which part of the code is a bad example, and a decision made in a meeting ("we never delete rows, we archive them"). If you find yourself writing a tutorial, it probably belongs in a skill or in the project's docs.
:::

You now have a project that explains itself. Next: what happens when a session goes on for hours, or goes wrong.
