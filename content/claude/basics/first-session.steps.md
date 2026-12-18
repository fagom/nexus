## 1
### Loop: a model in a loop with tools

Most people meet Claude as a chat window: you type, it answers. Claude Code is different in one way that explains almost everything about how to use it. It is not a chat with a model. It is a **program that runs a model in a loop and lets the model use tools**. The tools are what make it a colleague and not a source of advice: it can read your files, edit them, run your tests, and look things up.

Think of a new engineer sitting next to you. You say "the checkout total is wrong when there is a coupon". They do not answer from memory. They open the code, search for where totals are computed, read the test, try something, run the test, see it fail, adjust, and run it again. The interesting thing is that *each next step depends on what the last one showed*. Claude Code works the same way, and the diagram's first node is you, the second is Claude Code, the third the tools, and the fourth your project.

#### The loop, step by step

1. You send a prompt.
2. Claude Code sends the conversation so far, plus a description of the available tools, to the model.
3. The model replies. A reply is a list of **blocks**. A block is either text ("I will look at the pricing code") or a **tool call** ("read the file `src/pricing.py`").
4. If there are tool calls, Claude Code **performs** them (subject to permissions, the next lessons), and appends the **results** to the conversation.
5. It calls the model again with the longer conversation. Back to step 3.
6. When a reply contains **no** tool calls, the text is the answer and the loop stops.

That is the first lab task, in about ten lines of Python. Look at what it keeps: a list of messages. After one tool call the conversation is `user prompt`, `assistant reply with a tool call`, `user message holding the tool result`, `assistant final answer`. Tool results travel in a *user* message, because from the model's point of view, the outside world is what answers its requests. Every result carries the id of the call it answers, so with several calls in one reply the model can match them up.

The lab models the replies with the same block shapes the Claude API uses (a `text` block, a `tool_use` block with an `id`, a `name` and an `input`; and later a `tool_result` block with `tool_use_id` and `content`). You will meet these shapes again in the API module, and they are the reason this lesson is worth doing in code: once you can write the loop, nothing in Claude Code is magic.

#### What the tools are

The tools you will see named throughout the documentation include **Read** (read a file), **Edit** (change a file), **Bash** (run a shell command) and **WebFetch** (fetch a web page); search tools exist too. Their names matter, because permission rules, hooks and subagents all refer to them by name: `Bash(npm run *)` is a rule about the Bash tool. External tools can be added through MCP servers (a later lesson), and appear with names like `mcp__github__create_issue`.

#### The context is finite and everything lands in it

Because every request, reply, tool call and tool result is appended to the conversation, the conversation **grows**, and the model can only see so much at once. This is the context window. A long session full of large file reads fills it. Two practical consequences:

- **Cost and speed follow context size.** Each loop iteration sends the whole conversation again (caching helps; a later lesson covers it).
- **Quality can drift** as the context fills with old, irrelevant material. Starting a fresh session for an unrelated task is often the best habit you can build. `/compact` summarises the conversation to free space, and `/context all` shows what is loaded, including memory files.

The takeaway for your first session: Claude is only as informed as what is in its context. Pointing it at the right files and saying how to check the result (the next lesson) is most of the skill.

#### Your first session, concretely

In a project folder, run `claude`. The first time in a folder you will be asked whether you trust it, because Claude Code can read, and with your permission change, what is there. Then ask something small and read-only: "explain what this project does and how to run its tests". Watch the steps scroll by: the file reads and searches *are* the loop. Then try a small change and notice that it asks before editing: that is the permission system, covered in the third lesson.

`/init` asks Claude to analyse the codebase and write a starting `CLAUDE.md` (the fourth lesson). `/status` shows which settings files were loaded, and `claude doctor` from the shell checks the installation and lists settings entries that were rejected.

**Try it.** Run the first lab cell, then write `run_agent`. Print `messages` from your solution and count the roles; they alternate user, assistant, user, assistant.

## 2
### Errors: failures go back as results

Here is the part of the loop that newcomers often get wrong, and the part that makes agents robust. What happens when a tool call fails? The file does not exist. The command exits with an error. The edit cannot be applied because the text changed. The user denies permission.

The tempting design is to stop and report an error. Claude Code, and any well-built agent, does something smarter: it **returns the failure to the model as a tool result**, marked as an error, and lets the model decide what to do. The second diagram node is that technique. Reading a missing file produces a result saying so; the model sees it, searches for the right name, and tries again. A failing test produces its output; the model reads the traceback and fixes the code. This is why watching Claude work often looks like trial and error: it is, and the errors are the feedback.

#### The shape of an error result

In the Messages API format the lab uses:

```text
{"type": "tool_result", "tool_use_id": "c", "content": "FileNotFoundError: no such file: nope.txt", "is_error": true}
```

It is the same block as a success, with `is_error` set and a message the model can read. The second lab task, `run_tool`, builds exactly this. Three cases to handle:

| Case | What to return |
|---|---|
| The tool works | the result as a string, no error flag |
| The tool name is unknown | an error result: `unknown tool delete_all` |
| The tool raises | an error result with the exception's message |

Notice that the unknown-tool case matters more than it looks. A model can ask for a tool that does not exist (a hallucinated name, or one removed from the list). Crashing the whole session because of one bad name is poor engineering; telling the model "unknown tool X" lets it recover by using a real one.

#### Good error messages are part of the design

The model can only act on what it can read. "Error" teaches it nothing; `no such file: nope.txt (did you mean notes.txt?)` teaches it a lot. When you later write your own tools (API module) or MCP servers and plugins, **spend effort on the error text**. It is the user interface of a tool for a model. Say what went wrong, what the valid options are, and what to try next.

#### Permission denials are results too

When you answer "no" to a permission prompt, or a rule denies a call, Claude Code does not abandon the task. The denial is returned as a result ("the user denied this action"), and the model can propose a different approach, ask you what you would prefer, or explain what it could not do. That is the right behaviour, and it means **saying no is cheap**: it steers, it does not break.

#### The loop needs a stop

A loop that only ends when the model stops calling tools can run forever, if the model keeps trying a failing approach. Real agents add limits: a maximum number of turns, a budget, a timeout, and a human who can interrupt. The first lab task raises `RuntimeError("turn limit")` for this reason, and the check proves it with a model that never finishes. In Claude Code you can interrupt a running turn at any time, and non-interactive runs can be bounded: `--max-budget-usd <amount>` caps spending in print mode (visible in `claude --help`). Always bound automation.

#### Parallel tool calls

A single reply can contain several tool calls: read three files at once. The loop runs them all, and returns **one** user message with one result per call, each with its matching id. The lab's loop does exactly this with a list comprehension. It matters for speed (three reads in one round trip) and for correctness (every call must get an answer, or the API rejects the next request).

**Try it.** In the lab, make the scripted model call a tool that raises. With your `run_tool` the next model turn can react; without it the whole program dies. Feel the difference.

## 3
### Sessions: conversations you can resume

A session is one conversation with its history, and Claude Code keeps them, so work does not vanish when you close the terminal. The last diagram idea is that a session is a unit you can **continue, name, branch and script**.

#### Resuming

```text
claude --continue        # resume the most recent conversation in this directory
claude --resume          # pick a session from a list
claude -n auth-refactor  # start a session with a display name
```

`--continue` is what the lab's third task models: among the sessions started in this directory, the newest one. (The data in the lab is a toy, but the rule is the one in the documentation: the most recent conversation **in the current directory**.) `--resume` shows a picker, and from inside a running session `/resume` does the same. `-n` or `--name` gives a session a name shown in the prompt box and the picker, which makes "the one where I was refactoring auth" findable. `--fork-session`, used with `--resume` or `--continue`, starts a new session from the old history under a new id, so you can try a different approach without disturbing the original. `--from-pr <number>` finds the session linked to a pull request.

A session remembers the *conversation*, not the world: if files changed on disk while you were away, Claude must re-read them. Tell it what changed, or ask it to check `git status`.

#### Print mode: Claude Code as a command

`claude -p "prompt"` (or `--print`) runs one turn non-interactively, prints the answer and exits. That turns Claude into a Unix tool:

```text
git log --oneline -20 | claude -p "summarize these recent commits"
```

The piped text becomes part of the input. Options exist for scripts: `--output-format` (`text`, `json` for a single result object, or `stream-json` for events as they happen), `--input-format`, `--max-budget-usd`, `--model`, and `--permission-mode`. Print mode is how Claude Code is used in CI and in scheduled jobs; the automation lesson later builds on it. In print mode, nobody is at the keyboard, so anything that would prompt for permission must be pre-decided by rules or modes, or it is denied.

#### Parallel work with worktrees

`claude --worktree <name>` starts a session in a new **git worktree**, an isolated checkout on its own branch. You learned worktrees in the Git track: two folders, one repository. Running one Claude session per worktree lets several tasks proceed at once with no risk of two sessions editing the same files. This is a very practical pattern: one session writes the feature, another fixes a bug, a third reviews.

#### Background sessions

The help output also lists `--bg`, which starts a session in the background and prints an id; `claude agents` lists background sessions, `claude attach <id|name>` opens one in your terminal, and `claude logs` prints its recent output. They exist for long-running tasks you want to leave alone.

#### Slash commands you will use in the first week

| Command | Purpose |
|---|---|
| `/init` | write a starting `CLAUDE.md` from the codebase |
| `/memory` | browse and edit memory files, toggle auto memory |
| `/permissions` | see rules and where each came from |
| `/config` | open settings (`/config verbose=true` sets one) |
| `/status` | show which settings sources are active |
| `/model`, `/effort` | choose the model and how hard it thinks |
| `/context` | show what fills the context, including memory files |
| `/compact` | summarise the conversation to free space |
| `/resume` | switch to an earlier session |
| `/add-dir`, `/cd` | add or move working directories |

Type `/` to see the list in your own version; commands change between releases, and your installed version (`claude --version`) is the authority.

#### Habits that pay off straight away

- **One task per session.** Clear context between unrelated tasks.
- **Read before you approve.** The permission prompt shows exactly what will run.
- **Use version control.** Commit before a big request. If Claude's change is wrong, `git restore` or `git reset` undoes it, which is the main reason the Git track comes first.
- **Name sessions** you intend to come back to.
- **Start small.** Ask for an explanation or a plan before an edit.

#### Common mistakes

- Treating it like chat and expecting it to know files it has not read.
- One endless session that fills the context and slowly degrades.
- Approving prompts without reading them.
- Running automation (`-p`) without a budget, a turn limit or a permission policy.
- Assuming a resumed session knows about changes made while you were away.
- Not committing first.

**Try it.** In the lab's third task, think about `--continue` in a monorepo where you launch Claude from different subfolders on different days. Which sessions would it find? Only those started in the exact directory.

#### A worked scenario: a first real task

Asha opens a small cafe-ordering project and runs `claude`. She asks: "How is the order total calculated? Which file and which tests?" Claude searches, reads `pricing.py` and `test_pricing.py`, and explains. She has learned the code in two minutes and spent no edits.

Next: "Coupons of the form SAVE10 should take ten percent off the subtotal, not the total with tax. Fix `apply_coupon` in `src/pricing.py` and run `pytest tests/test_pricing.py`." Claude reads the function, proposes an edit and **asks permission**; she reads the diff and accepts. It runs the tests, one fails (a rounding case it had missed), the failure comes back as a result, it adjusts the rounding and runs again: green. She reviews `git diff`, commits, and closes the session. Tomorrow, `claude --continue` in the same folder brings the conversation back.

Every part of that story is the loop: reads, an edit with a permission check, a failing result fed back, a retry. Nothing else is happening.

#### Questions people ask at this point

**Is the model running on my machine?** No. Claude Code runs locally and calls the model over the network; the tools run on your machine, which is why permissions matter.

**Can it see my whole disk?** It works in the directory you launched it in (and any you add with `--add-dir` or `/add-dir`), and it asks before reaching beyond or doing risky things.

**Why did it re-read a file it already read?** Files can change, and old reads may have been compacted away. It is cheap compared with acting on stale content.

**What is the difference between Claude Code and the Claude API?** Claude Code is a finished agent for software work. The API is the building block you use to make your own, which the second half of this track covers.

**Does it remember me between sessions?** Not the conversation, unless you resume it. Lasting instructions live in `CLAUDE.md` files and notes in auto memory, covered in the fourth lesson.
