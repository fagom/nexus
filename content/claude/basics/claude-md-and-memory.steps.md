## 1
### Files: four places, all loaded

Every new session starts with a blank conversation. Claude Code does not remember last Tuesday's chat, and it does not know that your team runs tests with `make check`, that the data layer must never import the web layer, or that `legacy/` is off limits. You could say these things in every prompt. Or you can write them down once, in a file Claude Code **loads at the start of every session**. That file is `CLAUDE.md`.

Think of it as the onboarding note you would give a new colleague on their first day: not the whole architecture, but the things they could not discover by reading the code and would get wrong without being told. The first diagram node is you, writing; the second is the set of files that get loaded.

#### Where CLAUDE.md files live

From the documentation, broadest to most specific:

| Scope | Location | Who it is for |
|---|---|---|
| Managed policy | macOS `/Library/Application Support/ClaudeCode/CLAUDE.md`, Linux and WSL `/etc/claude-code/CLAUDE.md` | everyone in an organisation |
| User | `~/.claude/CLAUDE.md` | you, in every project |
| Project | `./CLAUDE.md` or `./.claude/CLAUDE.md` | the team; commit it |
| Local | `./CLAUDE.local.md` | you, in this project; add it to `.gitignore` |
| Subdirectory | `CLAUDE.md` in a folder below | loaded on demand |

Subdirectory files are loaded **when Claude reads, writes or edits a file in that subdirectory**, so a `payments/CLAUDE.md` only costs context when you are working on payments. (The managed file is delivered through the `claudeMd` key in managed settings.)

#### They are concatenated, not overridden

This surprises people. Claude Code does not pick the most specific file; it **loads all of them and joins them**. The order is from the highest directory down to your working directory, so the files closest to where you launched are read **last**, and within a directory `CLAUDE.local.md` comes after `CLAUDE.md`. Because later text tends to carry more weight when instructions conflict, the nearest file effectively wins, but the model still sees everything. The consequence: **do not write contradictions across levels**. If the company file says "use tabs" and yours says "use spaces", the model sees both and may waver. Keep each level to what is true at that level.

The first lab task, `load_order`, builds the list. Given a map of paths to text, a working directory and a home directory, it returns the files in load order: the user file first, then for every directory from `/` down to the working directory, `CLAUDE.md`, then `.claude/CLAUDE.md`, then `CLAUDE.local.md`. Note what it leaves out: files in sibling directories (`/work/other`) and files **below** the working directory (`/work/app/api`), which are loaded later, on demand. Run it against the check's file map and trace why each of the seven files is in or out.

#### What to put in it

The test is "would Claude get this wrong without being told?" Good content:

- **Commands:** how to build, test, lint, run: `make check`, `pytest -q`, `pnpm test`.
- **Conventions that are not obvious from the code:** naming rules, the error-handling pattern, the test layout.
- **Architecture rules:** which layer may call which; where new code goes.
- **Things to avoid:** generated folders, files not to edit, risky operations.
- **Workflow expectations:** branch naming, commit message format (for example Conventional Commits), what to run before finishing.

What to leave out: anything obvious from the code, long tutorials, a copy of your README, and rapidly changing facts. **Shorter is better.** A long file dilutes the important lines and costs tokens on every single turn. Aim for something a person could read in two minutes, and make each line concrete and checkable: "Run `make check` before finishing; it must pass" beats "write good code".

#### `/init` and keeping it alive

`/init` asks Claude to analyse the codebase and write a starting `CLAUDE.md`. Treat the result as a first draft: delete what is obvious, add what only you know. Edit the file whenever Claude gets something wrong twice, because a repeated mistake is a missing line. And prune: an instruction that is no longer true is worse than none. There is a built-in check for this: `/doctor prompt-audit` reviews instruction files for outdated or conflicting content.

**Try it.** Write `load_order` and add a case with both `./CLAUDE.md` and `./.claude/CLAUDE.md` in one directory. Both load, `CLAUDE.md` first.

## 2
### Imports: pull in other files

A project's `CLAUDE.md` can grow until it is a wall of text, which defeats its purpose. Two mechanisms keep it small while still reaching the details: **imports** and **rules**. The second diagram node is the import.

#### @path imports

Inside a `CLAUDE.md` you can write `@path/to/file` and the referenced file is brought in. It is handy for pointing at documents that already exist: `@README.md` for the project overview, `@docs/api-conventions.md`, or a personal `@~/.claude/my-preferences.md`. Details from the documentation:

- **Relative paths resolve from the file that contains the import**, not from your working directory.
- **Imports can nest, up to four hops deep.** An imported file can import another, and so on, with a limit that prevents loops and runaways.
- **Imports are not parsed inside code spans or fenced code blocks.** That lets you *write about* `@some/file` in documentation without importing it. Wrap a mention in backticks to keep it literal.
- Paths with spaces need a backslash before each space (`@Design\ Docs/api-conventions.md`).
- **External imports** (paths outside the working directory) trigger an approval dialog in interactive sessions, since they pull in content from elsewhere on your disk.

The second lab task, `expand_imports`, is this feature as a function, and its check shows each rule at work. A line that is exactly `@docs/style.md` is replaced by that file's expanded text; a missing file leaves the line as written; a mention inside a fenced block is untouched; a chain of seven files stops after four hops, leaving the fifth reference literal. The solution walks the file line by line and tracks whether it is inside a fence, which is exactly how you avoid the classic bug of "expanding" example code. It also removes lines that are *only* an HTML comment.

#### Comments are stripped

Block-level HTML comments (`<!-- note to maintainers -->`) are removed before the file is injected into the context. That makes them a free place for notes **to humans** that do not cost the model any attention or tokens: why a rule exists, who to ask, when to review it.

#### Imports are not free

An import is loaded **in full, every session**. It saves you from copy-paste, not from token cost, so importing a 5,000-word style guide is the same as pasting it. For bulky, rarely needed material, prefer a **path-scoped rule** (below), a subdirectory file, or a note saying "see `docs/architecture.md` when changing the database layer" so Claude reads it only when it matters.

#### Other agents' files: AGENTS.md

Some teams already keep an `AGENTS.md` for other coding agents. Claude Code reads `AGENTS.md` **only when no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md`** exists in the working directory or above it. A common approach is to keep a single source of truth in `AGENTS.md` and make `CLAUDE.md` consist of an import line for it plus Claude-specific notes. The `/config` setting called Project instructions chooses how the two are combined.

**Try it.** Add to the check a file that imports itself. What does your function do? It stops after four hops, because the depth limit is the guard against cycles.

## 3
### Rules and memory: scoped, and learned

Not every instruction applies to every task. "In `src/api`, every handler must validate its input with the shared schema" is vital when editing handlers and noise when fixing a README. **Rules** let you scope instructions by path, and **auto memory** lets Claude take notes for itself. The last diagram idea combines both.

#### .claude/rules/

Markdown files in `.claude/rules/` (discovered recursively, so subfolders work) are loaded as instructions with the same priority as `.claude/CLAUDE.md`. By default they load at launch. But a rule can declare **which files it concerns** using front matter:

```text
---
paths:
  - "src/api/**/*.ts"
---
Every handler validates input with the shared schema and returns problem+json errors.
```

A rule with `paths` applies when you work with matching files, and a rule without it always loads. `paths` is the only front matter field Claude Code reads. There are also user-level rules in `~/.claude/rules/`, loaded before project rules. This is the right home for "if you touch these files, follow these conventions": it keeps the always-loaded `CLAUDE.md` short and puts specialist knowledge where it applies.

The third lab task, `rules_for`, decides which rules apply. A rule mapped to `None` always applies; one with globs applies if any glob matches any touched file. The glob rules in the task are the ones people trip on: `**` crosses directory separators and `*` does not, so `tests/*.py` matches `tests/test_a.py` but not `tests/unit/test_a.py`. Implement the translation from glob to regular expression carefully: handle `**` first, or the single-star replacement will eat half of it.

#### Auto memory

So far everything has been written *by you*. **Auto memory** is the other direction: Claude keeps notes for itself across sessions. When it learns something durable (a preference you stated, a correction you made, a fact about the project), it can save it, and load it next time. In the documentation's terms:

- Memory is **per repository** and shared across worktrees of it, and is **on by default** in local sessions.
- It is stored under `~/.claude/projects/<project>/memory/`, outside your repo, so it does not pollute version control or reach teammates.
- Each memory is a small file, with a `MEMORY.md` index; the first 200 lines or 25 KB of the index load at session start.
- The types are `user` (who you are), `feedback` (how you want Claude to work), `project` (ongoing work and constraints) and `reference` (pointers to outside resources).
- Toggle it in `/memory`, which saves `autoMemoryEnabled` in your settings; set `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` to turn it off from the environment.

How to choose between them: **CLAUDE.md is for rules the team agrees on and reviews; auto memory is for things Claude learns about you and the work.** If a note should apply to every teammate, it belongs in CLAUDE.md under version control. Review auto memory from time to time with `/memory`: it is plain Markdown, and you can edit or delete anything wrong.

#### Staying healthy

A few commands help you see what is in effect:

- `/memory` browses and edits memory files.
- `/context all` lists loaded files under *Memory files*, a good way to see why Claude behaves as it does.
- `/status` warns when a startup-loaded file is too large.
- `/compact` summarises the conversation; the project-root CLAUDE.md is re-read afterwards, so standing instructions survive it, while a one-off instruction you gave only in chat may not.

That last point is practical: **if an instruction must outlive compaction and new sessions, put it in a file.**

#### Excluding files

In a monorepo you may find ancestors' CLAUDE.md files you do not want. The `claudeMdExcludes` setting skips files by path or glob; managed CLAUDE.md files cannot be excluded.

#### Common mistakes

- **A giant CLAUDE.md** that buries what matters.
- **Contradictions** between user, project and subdirectory files.
- **Instructions that cannot be checked** ("write clean code").
- **Importing bulky documents** that are loaded every session.
- **Putting secrets in CLAUDE.md**, which is committed and sent to the model.
- **Never pruning**: stale rules mislead.
- **Putting team rules in personal memory**, where nobody else gets them.
- **Forgetting that `CLAUDE.local.md` must be ignored by Git.**

**Try it.** After `rules_for`, think about your own project: which three instructions are only relevant to part of the tree? Those are your first path-scoped rules.

#### A worked scenario: from repeated corrections to a rule

Priya keeps correcting Claude on the same two things: it runs the whole test suite (slow) when a single file would do, and it puts new API handlers in the wrong folder. After the third correction in a week she opens `CLAUDE.md` and adds:

```text
## Commands
- Run one test file: `pytest tests/test_x.py -q`. Run the full suite (`make check`) only before finishing.

## Layout
- HTTP handlers live in `src/api/handlers/`; business logic in `src/domain/`. Handlers never import from `src/db`.
```

She keeps it to ten lines. For the handlers, she also creates `.claude/rules/api.md` with `paths: ["src/api/**/*.py"]`, containing the input-validation convention, so that guidance only appears when editing handlers. In her personal `CLAUDE.local.md`, ignored by Git, she notes her local database port. A week later the corrections have stopped. When a teammate joins, they get the first two for free through the repository, and Claude's auto memory slowly records Priya's habits (she prefers small commits) separately.

Total effort: about fifteen minutes. The payoff: every future session starts already knowing how this project works.

#### Questions people ask at this point

**How long should CLAUDE.md be?** Short enough to read in a couple of minutes. If it keeps growing, move detail to imports (if always needed), rules (if path-specific) or docs Claude can read on demand.

**Can I use CLAUDE.md to enforce behaviour?** It is guidance the model usually follows, not a guarantee. For must-never rules use permissions or hooks (next module), which the harness enforces.

**Do subagents see CLAUDE.md?** Instructions loaded for the project are part of how Claude Code works; check the subagents lesson for what each subagent receives.

**What happens when two files conflict?** Both are in context, with the nearer one later. Avoid conflicts rather than relying on the tie-break.

**Is auto memory a privacy risk?** It is stored locally under your home directory, not in the repository. Review it like any notes file, and disable it if you prefer.
