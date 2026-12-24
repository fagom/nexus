---
title: Sessions, checkpoints and starting over
level: beginner
minutes: 10
summary: Come back to old work, try two approaches from the same point, and undo a wrong turn without losing the rest.
outcomes:
  - Resume, name and fork sessions
  - Rewind code, conversation or both
  - Know when a fresh session beats another correction
key_points:
  - Sessions are saved on your machine as you work, so closing the terminal loses nothing.
  - Fork a session to try a second approach from the same starting point.
  - Checkpoints cover edits made with Claude's file tools. They don't cover shell commands or anything outside your machine. Git still matters.
  - After two failed corrections, start again with a better first message.
references:
  - {kind: docs, title: Manage sessions, url: "https://code.claude.com/docs/en/sessions", source: Claude Code docs, why: "Naming, resuming, forking and where transcripts are stored."}
  - {kind: docs, title: Checkpointing, url: "https://code.claude.com/docs/en/checkpointing", source: Claude Code docs, minutes: 6, why: "What a rewind restores, and its limits."}
  - {kind: docs, title: How Claude Code works, url: "https://code.claude.com/docs/en/how-claude-code-works", source: Claude Code docs, why: "The section on sessions explains how they relate to folders and branches."}
interview:
  - q: Claude ran a script that deleted some generated files, and you rewind. Are they back?
    level: intermediate
    a: No. Checkpoints record changes made by Claude's file editing tools, not the effects of shell commands. The same goes for databases and remote systems. That is why you commit before risky work and run migrations against data you can restore.
  - q: Why can a long, corrected session give worse results than a fresh one?
    level: intermediate
    a: The failed attempts and your corrections stay in the context and compete with the current goal. The model sees several versions of the truth. A new session with the lesson learned written into the first message gives it only the version you want.
---
Real work gets interrupted. Lunch happens, an idea turns out to be wrong, two approaches both look good. Claude Code keeps enough history to handle all three, as long as you know what it records and what it doesn't.

## Sessions are saved as you go

A **session** is one conversation, tied to the folder you started it in. Every message and tool result is written to a file under `~/.claude/projects/` while you work, so closing the terminal costs you nothing.

| Command | What it does |
|---|---|
| `claude --continue` | Reopens the latest session in this folder |
| `claude --resume` | Shows a list to choose from |
| `claude --resume <name>` | Opens a session by name |
| `/resume` | Switches session from inside Claude Code |
| `/rename` | Gives the current session a name you'll recognise |
| `/clear` | Starts a new session with an empty context |

Name the sessions you expect to return to. "auth-refactor" is easier to find next Tuesday than a list of first lines.

Resuming brings back the **conversation**, not the state of the world. If a colleague changed the same files this morning, say so, or ask Claude to look again before it continues.

:::note
kind: insight
title: Sessions and branches are separate
text: Switching git branches changes the files Claude sees, but not the conversation. To work on two branches at once, give each session its own folder with a worktree. See [Working in parallel](/learn/claude/working-well/parallel-work).
:::

## Fork to explore

Suppose Claude has spent ten minutes understanding a module, and there are two ways to fix it. You don't have to choose blindly or pay for the reading twice. **Fork** the session: `/branch` inside a session, or `claude --resume <name> --fork-session` from the shell. You get a copy of the conversation that goes its own way, while the original stays as it was.

:::slides
title: One investigation, two attempts
nodes:
  start: doc 0,1.2 Investigation | 10 minutes of reading
  a: agent 4,0 Attempt A | cache the result
  b: agent 4,2.4 Attempt B | fix the query
  you: user 8,1.2 You compare
frames:
  - title: Do the reading once
    text: The first session finds the slow page and its cause.
    hot: [start]
  - title: Fork it
    text: Both copies know everything the first session learned. From here on they are independent.
    links: ["start ~> a: original", "start ~> b: fork"]
  - title: Compare real results
    text: You now choose between two working diffs with numbers, and not between two descriptions.
    links: ["a ~> you: diff", "b ~> you: diff"]
:::

The conversations are separate, but both attempts would edit the same files. Put each in its own worktree if they run at the same time.

## Rewind when it goes wrong

Each message you send creates a **checkpoint** of the files Claude edits. Type `/rewind`, or press `Esc` twice with an empty prompt, pick a point, and choose:

:::compare
tabs:
  - label: Code and conversation
    text: Both go back. Use it when the last request was a mistake and you want to act as if it never happened.
  - label: Conversation only
    text: Files stay as they are, and Claude forgets the later messages. Use it when the change is fine but the talk after it went off track.
  - label: Code only
    text: Files go back, and Claude remembers what it tried. Use it when the attempt failed but taught you both something.
  - label: Summarise
    text: Nothing is undone. The chosen part of the conversation is replaced by a short summary, which frees room in the context.
:::

Checkpoints have clear limits. They don't cover:

- files changed by **shell commands**, such as a script or `rm`
- **databases, servers** and anything else beyond your local files
- most edits made by **subagents**

:::quiz
questions:
  - q: "Claude ran `npm run migrate` against your development database, and it went wrong. What does `/rewind` restore?"
    options: ["The database and the files", "Only files Claude edited with its file tools", "Nothing at all", "Everything since the session began"]
    answer: 2
    why: The migration ran as a shell command and changed something outside your files. Restore the database from a backup or a down migration.
  - q: "Your test change is good, but the discussion after it confused Claude. What do you restore?"
    options: ["Code only", "Code and conversation", "Conversation only", "Start a new project"]
    answer: 3
    why: You keep the good change and drop the confusing messages.
:::

:::note
kind: warning
title: Checkpoints don't replace git
text: Commit before anything risky. A commit survives everything, can be shared, and covers every tracked file no matter what changed it.
:::

## Leave notes for your next session

Resuming works well for a day or two. After a week, a long old conversation is a poor starting point: files have moved on, and most of the talk no longer matters. For work that spans many days, keep the state in the **project** and not in the conversation.

Before you stop, ask for a short handoff:

```text
Write NOTES.md for whoever picks this up next: what is done and
committed, what is left, what we tried that failed, and the exact
command that shows the current state.
```

Tomorrow, start a fresh session with "Read NOTES.md and continue with the next item." The new session begins with a page of facts in place of hours of chat. The same trick lets a colleague take over, and it is how long-running agents survive for days, as you'll see in [Context management](/learn/claude/agents-and-evals/context-management).

:::note
kind: tip
title: The best part is what failed
text: A list of finished work can be rebuilt from git. The approaches you tried and dropped can't. Without that line in the notes, the next session is likely to try them again.
:::

## Know when to start over

A common pattern looks like this. The first answer is off, so you correct it. The second is off in a new way, so you correct again. By the fifth round Claude is juggling five versions of what you want.

:::order
prompt: You have corrected Claude twice and it is still wrong. Put the recovery in order.
items:
  - Stop, and ask yourself what the first message failed to say
  - Rewind the code, or go back to your last commit
  - Run /clear for an empty context
  - Send a new first message that includes what you learned
why: The insight is worth keeping and the failed attempts are not. Two failed corrections is a good point to do this.
:::

A fresh start feels like a loss and is usually the faster route. The reading Claude has to repeat takes a minute or two. The confusion could last all afternoon.

That idea, that what is in the context shapes everything after it, is the subject of the next module.
