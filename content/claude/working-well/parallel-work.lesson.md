---
title: Working in parallel
level: intermediate
minutes: 13
summary: Run several agents at once without them stepping on each other, and without losing track yourself.
outcomes:
  - Give each session its own copy of the code with a worktree
  - Choose between subagents, agent view, teams and workflows
  - Recognise work that should stay in one session
key_points:
  - Two agents must never edit the same working folder. Worktrees give each one its own.
  - Ask who coordinates. It can be you, Claude, a lead agent or a script.
  - Your attention is the limit. Run as many sessions as you can review properly.
  - More agents use more tokens, so the gain has to be worth it.
references:
  - {kind: docs, title: Run agents in parallel, url: "https://code.claude.com/docs/en/agents", source: Claude Code docs, minutes: 6, why: "The official comparison of all the approaches."}
  - {kind: docs, title: Worktrees, url: "https://code.claude.com/docs/en/worktrees", source: Claude Code docs, why: "Setup, environment files and clean-up."}
  - {kind: docs, title: Dynamic workflows, url: "https://code.claude.com/docs/en/workflows", source: Claude Code docs, why: "How a script can coordinate many subagents."}
  - {kind: article, title: How we built our multi-agent research system, url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic Engineering, minutes: 20, why: "When many agents help, when they don't, and what they cost."}
interview:
  - q: Why use git worktrees and not several clones of the repository?
    level: intermediate
    a: Worktrees share one repository, so branches and commits are visible everywhere at once, there is one set of history on disk, and nothing needs to be fetched between copies. Each still has its own files and its own branch. Clones also work, with more disk space and more syncing.
  - q: You have a large refactor and want to use ten agents. What do you check first?
    level: advanced
    a: Whether the work splits into pieces that don't depend on each other. Shared interfaces have to be settled first, in one place. If every piece touches the same files or needs the others' decisions, ten agents will produce conflicts and different answers to the same question, and one session is faster.
---
One Claude session makes you faster. While it works, though, you wait. The natural next step is to start a second. Done carelessly, that gives you two agents overwriting each other's files. Done well, it feels like running a small team.

## One folder each

A session edits files in the folder where it runs. Two sessions in the same folder see each other's half-finished changes, and neither can trust its test results.

Git solves this with **worktrees**: extra folders attached to the same repository, each with its own branch. Claude Code creates one for you:

```bash
claude --worktree checkout-fix      # terminal 1
claude --worktree pdf-export        # terminal 2
```

Each command makes a folder under `.claude/worktrees/` with a new branch and starts a session there.

:::slides
title: Two sessions, one repository
nodes:
  repo: dataset 0,1.2 Repository | shared history
  a: doc 3.6,0 Folder A | checkout-fix
  b: doc 3.6,2.4 Folder B | pdf-export
  s1: agent 7,0 Session 1
  s2: agent 7,2.4 Session 2
  pr: service 10.2,1.2 Pull requests
frames:
  - title: One repository, two folders
    text: Each worktree has a full set of files and its own branch. The history is shared, so commits show up in both.
    links: ["repo -> a: branch", "repo -> b: branch"]
  - title: Each session stays in its own folder
    text: Session 1 can break its build while session 2 runs a clean test suite.
    links: ["s1 ~> a: edits", "s2 ~> b: edits"]
  - title: They meet in review
    text: Each branch becomes its own pull request. If both changed the same lines, git tells you at merge time, where you can handle it.
    links: ["s1 ~> pr: branch 1", "s2 ~> pr: branch 2"]
:::

A new worktree is a **fresh checkout**. Files that git ignores aren't there: no `node_modules`, no `.env`. List the ones to copy in a file named `.worktreeinclude`, and let Claude install the dependencies. Also remember that worktrees separate files and nothing else. Two sessions can still fight over port 3000 or the same test database.

## Who coordinates?

There are several ways to run many agents. One question separates them: who hands out the work and collects the results?

:::compare
tabs:
  - label: You
    text: |
      **Agent view and separate sessions.** Start independent tasks, check on them, and answer when one has a question. `claude agents` opens one screen with all your background sessions.

      Fits a list of unrelated tasks, such as three bugs and a documentation fix.
  - label: Claude
    text: |
      **Subagents.** Within your session, Claude sends side jobs to helpers and gets short reports back.

      Fits research, reviews and anything that would flood your context.
  - label: A lead agent
    text: |
      **Agent teams.** Several full sessions share a task list and can message each other. This is experimental and off by default.

      Fits work where the helpers need to discuss, such as testing three theories about one bug.
  - label: A script
    text: |
      **Dynamic workflows.** Claude writes a script that starts many subagents in a fixed order and cross-checks the results. Ask for "a workflow", or turn on `ultracode`.

      Fits large, regular work, such as checking 300 files for the same mistake.
:::

:::sort
prompt: Who should coordinate?
buckets: [You, Claude, A lead agent, A script]
items:
  - {text: "Fix three unrelated bugs from the backlog", into: You, why: "They don't depend on each other. Give each a session and a worktree."}
  - {text: "Find out how login works before changing it", into: Claude, why: "One research job with a short answer is a classic subagent task."}
  - {text: "Check all 300 endpoints for a missing permission check", into: A script, why: "The same step many times, and nothing may be skipped."}
  - {text: "An outage with three competing explanations", into: A lead agent, why: "Helpers that argue with each other's findings are useful here."}
:::

## What parallel work costs

More agents use more tokens. Anthropic measured its own research system and found that a multi-agent run used about **15 times** the tokens of a normal chat. That was worth it for wide research and a waste for small jobs.

The other cost is you. Every branch needs a review, and every question from an agent interrupts something else.

:::note
kind: warning
title: The bottleneck moves to you
text: Five agents that finish at the same time give you five diffs to read. If you start approving without reading, you have gained speed and lost the quality you were paying for. Two or three sessions you can follow beat eight you can't.
:::

## When one session is better

Splitting works when the pieces are **independent**. It fails in three situations:

- **Shared decisions.** Two agents each invent an error format. Now you have two.
- **The same files.** The merge costs more than the time you saved.
- **A strict order.** Step two needs step one, so nobody can start early.

Often the best plan is mixed. Do the shared part first in one session: the interface, the types, the example to follow. Commit it. Then send out the pieces that build on it.

:::order
prompt: You want to move 40 components to a new design system. Put the steps in order.
items:
  - Convert one component by hand with Claude, until you are happy with it
  - Write down the rules you discovered and commit them with the example
  - Let several agents convert a small batch, each in its own worktree
  - Review that batch closely and correct the rules
  - Run the rest in parallel
why: The first component settles the shared decisions. The small batch shows what the rules missed while it is still cheap to fix.
:::

`/batch` packages this pattern. You describe one large change, and Claude splits it into 5 to 30 pieces that run in their own worktrees.

:::quiz
questions:
  - q: "Two sessions run in two worktrees, and tests fail randomly in both. What do you suspect first?"
    options: ["Git has mixed up the branches", "They share something outside the files, such as a database or a port", "Worktrees can't run tests", "Claude edited both folders"]
    answer: 2
    why: Worktrees separate files only. Give each session its own database name and port.
  - q: "Ten agents need to agree on one API format. What should you do?"
    options: ["Start all ten and merge later", "Use the largest model", "Give each a different format", "Settle the format in one session first, then start the ten"]
    answer: 4
    why: A shared decision has to be made once. After that, the work is independent.
:::

:::think
prompt: Look at your own backlog. Which three items could run at the same time today, and what would you have to prepare?
answer: |
  Good candidates touch different folders, have a clear check, and need no decision from you halfway. The preparation is usually the same: a sentence that defines done, a way to run tests that doesn't clash, and a slot in your calendar to review. If you can't find three, the backlog probably needs clearer descriptions first. That is useful to know in itself.
:::

You can now run sessions well. The next module makes Claude Code itself better at your work.
