## 1
### A skill is a folder with a SKILL.md

Suppose your team has a ritual for reviewing database migrations: check for locks on big tables, check the rollback, check that the migration is idempotent, and write the summary in a fixed format. You could paste those instructions into every conversation, which is tedious. You could put them in `CLAUDE.md`, but that file is loaded in full at the start of **every** session, so a ritual you use twice a month would cost context every day. A **skill** is the third option: a packaged set of instructions that stays out of the way until it is needed.

A skill is a **directory containing a file called `SKILL.md`**. Claude Code puts only a short description of each skill into context, enough for the model to know what is available. The full body of the file is loaded **only when the skill is invoked**, either because you ask for it or because Claude decides the task matches. That economy is the whole point: you can have dozens of skills without paying for them in every request.

#### Where skills live

From the documentation, the locations that matter:

| Location | Path | Scope |
|---|---|---|
| Personal | `~/.claude/skills/<name>/SKILL.md` | you, in every project |
| Project | `.claude/skills/<name>/SKILL.md` | the repository, so the team |
| Plugin | `<plugin>/skills/<name>/SKILL.md` | whoever installs the plugin; invoked as `/plugin-name:skill-name` |
| Nested | `<subdir>/.claude/skills/<name>/SKILL.md` | sessions started in or below that folder |

There is also the older `.claude/commands/*.md` format: those files still work and take the same front matter except `name` and `paths`. Claude Code watches the skill folders, so a new or edited skill is picked up while a session runs (`/reload-skills` covers the rare miss). The first diagram node is the file itself.

#### The shape of the file

```text
---
name: fix-issue
description: Fix a GitHub issue end to end. Use when asked to fix or resolve an issue.
allowed-tools: Bash(git add *) Bash(git commit *) Read
---
Fix issue $ARGUMENTS and commit the result.
```

Front matter sits between two `---` lines, and **it is read only if the opening `---` is the very first line of the file**. After it comes the body: ordinary Markdown instructions, written to the model as you would write them to a capable colleague. Every front matter field is optional; the page recommends `description`. The fields you will meet:

- `name`: the command name shown in the `/` menu; it defaults to the folder name.
- `description` and `when_to_use`: what the skill does and when to use it. Claude uses this to decide when to apply it. Together they are truncated at 1,536 characters in the listing.
- `argument-hint` and `arguments`: autocomplete hint and named positional arguments.
- `disable-model-invocation` and `user-invocable`: who may start it (next step).
- `allowed-tools` and `disallowed-tools`: tools pre-approved or denied while the skill is active.
- `model`, `effort`: override the model or effort for the turn.
- `context: fork` and `agent`: run the skill in a forked subagent context.
- `paths`: glob patterns for files that activate it.
- `hooks`: hook definitions scoped to the skill.

Unrecognised fields are ignored without an error, which is convenient and a trap: a typo such as `allowed_tool` silently does nothing. Booleans accept `true`/`false` and also `yes`/`no`, `on`/`off`, `1`/`0`.

The first lab task, `parse_skill`, turns a skill file into a record. Notice the three judgement calls it has to make, because these are the places real implementations differ: the name falls back to the folder name; the description falls back to the first non-empty line of the body; and front matter that is not on line one is not front matter at all, so the whole text is body. Its tool parser has a subtlety worth stopping on: `allowed-tools: Bash(git add *) Bash(git commit *) Read` is separated by spaces, but the space **inside the parentheses** belongs to the tool. A naive `split()` would break `Bash(git add *)` into three pieces.

#### Supporting files

A skill folder can hold more than SKILL.md: a `reference.md`, `examples.md`, scripts such as `scripts/helper.py`. The body refers to them and Claude reads them **only when needed**, which keeps the main file short. The documentation's tip is to keep SKILL.md **under 500 lines**. The variable `${CLAUDE_SKILL_DIR}` expands to the skill's directory so that a command in the body can run a bundled script wherever the skill is installed. Think of the structure as progressive disclosure: a one-line description always, the body when invoked, and the references only if the task touches them.

**Try it.** Write `parse_skill`, then run it on a file whose first line is a blank. You should get no front matter at all. That is exactly what Claude Code does.

## 2
### Invocation: who may start a skill, and how Claude chooses

A skill can be started in two ways. **You** can type its name at the start of a message: `/deploy staging`. Or **Claude** can load it by itself, because its description matches what you asked. The second diagram node is the description sitting in context; the third is the moment of invocation.

#### The description is a trigger, not a title

Claude decides to use a skill by reading its description (plus `when_to_use`) alongside the others. So the description's job is to answer, in a line or two, "**when should I reach for this?**". Compare:

- Weak: `description: Migration helper`. It says nothing about when to use it.
- Better: `description: Review a database migration for locks, rollback and idempotence. Use when asked to review, check or approve a migration, or when a new file appears in db/migrations.`

Put the main use case first, since the listing is truncated at 1,536 characters when description and `when_to_use` are combined. Name the words people actually use ("migration", "schema change"). If two skills have overlapping descriptions, Claude may pick the wrong one, so treat the set of descriptions like an API: distinct names, distinct triggers. The second lab task, `skill_listing`, computes exactly what stays in context: description, a space, `when_to_use`, stripped and cut at the limit, and **only for skills Claude is allowed to invoke**.

#### The two switches

From the documentation's invocation table:

| Front matter | You can invoke | Claude can invoke |
|---|---|---|
| (default) | yes | yes |
| `disable-model-invocation: true` | yes | no, not on its own |
| `user-invocable: false` | no | yes |

`disable-model-invocation: true` is for **actions with side effects that you want to trigger deliberately**: `/deploy`, `/release`, `/send-report`. You do not want the model deciding by itself that now is a good time to deploy. A skill like that is also kept out of the context listing, which is why the lab filters it out. `user-invocable: false` is the reverse: background knowledge Claude should apply when relevant (a skill describing how your legacy billing module behaves) that makes no sense as a command, so it is hidden from the `/` menu.

If Claude tries to call a `disable-model-invocation` skill without you having typed `/name`, Claude Code blocks the call. Typing the name mid-sentence ("go ahead and /deploy to staging") gives permission to run it but does not run it directly, so for a command you want executed, **start the message with the slash**. Skills can also be stacked at the start of a terminal prompt: `/write-tests /fix-issue 123` expands the first skill plus up to five more.

#### After invocation

Once loaded, the body stays in context for later turns. When the conversation is compacted, Claude Code re-attaches the first 5,000 tokens of each invoked skill, within a 25,000-token combined budget, so a skill's most important instructions should come **first**. That has a design consequence: write the body so the essential steps are at the top and the long reference material is in supporting files.

#### Skills versus the other mechanisms

It helps to be able to say which tool fits:

- **CLAUDE.md**: always-on rules everyone needs (commands, conventions). Costs context every session.
- **Skill**: a procedure or body of knowledge needed sometimes. Costs only its description until used.
- **Slash command**: the older name for a skill you invoke yourself; the formats are unified.
- **Subagent** (next lesson): a helper with its own context window, for work whose details you do not want in your main conversation.
- **Hook** (the next lesson): code that runs automatically, enforced.

A rule of thumb: if the instruction must hold **every time**, make it a hook or a permission rule; if it should be **known always and short**, CLAUDE.md; if it is a **procedure used on demand**, a skill.

**Try it.** Write `skill_listing` and check that a skill with `disable-model-invocation` is absent while a skill with `user-invocable: false` is present. Why is that the right way round?

## 3
### Arguments, dynamic context and pre-approved tools

A skill is more useful when you can hand it input. The body can contain **placeholders**, and what you type after the command name flows into them. The third diagram node is the loaded body with its arguments filled.

#### Arguments

From the documentation: `$ARGUMENTS` is everything typed after the name; `$ARGUMENTS[N]` and `$N` select a word by position; and with an `arguments` field in the front matter you can give the positions **names** and use `$name` in the body. If you type arguments but the body uses **no** placeholder, Claude Code appends a line `ARGUMENTS: <value>` so the input is not lost. The third lab task, `substitute_args`, implements all of it. Pay attention to the failure modes its check pins down:

- A `$` that is not a placeholder (`$5`, `$HOME`) is left alone. A naive replace-everything breaks any body that mentions money or shell variables.
- An unused argument still reaches the model through the appended line, so the skill never silently drops what you typed.
- A name with no matching word (fewer arguments than names) is not replaced.

Other substitutions exist for bundled scripts and context: `${CLAUDE_SESSION_ID}`, `${CLAUDE_SKILL_DIR}`, `${CLAUDE_PROJECT_DIR}`, `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}`.

#### Dynamic context

A body can include shell output computed **before the model sees it**, using the `!` command syntax: a line such as ``!`git diff HEAD` `` is replaced by the output. That is a cheap way to give a review skill the actual diff without the model spending a tool call. It is also something to treat with care: a skill that runs commands is code, and the setting `disableSkillShellExecution` exists to turn the feature off in environments where you do not trust the skills.

#### allowed-tools

A skill that commits code needs `git add` and `git commit`. Without help, Claude would ask permission each time. `allowed-tools: Bash(git add *) Bash(git commit *) Bash(git status *)` pre-approves exactly those **while the skill is active**. Details that matter for safety:

- It uses the same rule syntax as permission rules (previous lesson of the basics module), so the space-before-star detail applies here too.
- In the main conversation the grant **clears** once you send a message after the invoking turn ends. It is a loan for the duration of the skill's work, not a permanent allow.
- Tools not listed still need normal permission. In auto mode the classifier can still block a listed Bash command.
- With `allowManagedPermissionRulesOnly` in managed settings, `allowed-tools` in project and personal skills is ignored, so an organisation can keep control.
- A project skill's `allowed-tools` applies even in a non-interactive run in an untrusted folder. Read third-party skills as you would read a script before running it.

`disallowed-tools` is the opposite: calls to those tools are denied while the skill is active. A research skill might deny `Edit` and `Write` so it cannot change files by accident.

#### Forking: context: fork

With `context: fork` the skill runs in a **forked subagent context** instead of the main conversation, optionally naming an `agent` type. The work happens off to the side and only a result returns, which suits noisy tasks such as "survey all usages of this API". By default the forked run is in the background (`background: true`); set it to `false` to wait.

#### Common mistakes

- **A vague description**, so the skill never triggers (or triggers constantly).
- **Two skills with overlapping triggers.**
- **A huge SKILL.md** instead of a short body plus reference files.
- **Forgetting `disable-model-invocation`** on a deploy or delete skill.
- **Front matter not on line one**, so every field is ignored.
- **A misspelled field**, silently ignored.
- **Broad `allowed-tools`** such as `Bash` where a few narrow patterns would do.
- **Pasting secrets** into a skill that is committed.

#### A worked scenario: a release skill

Marta's team releases through a checklist: bump the version, update the changelog, run the checks, tag, and push. She creates `.claude/skills/release/SKILL.md`:

```text
---
name: release
description: Cut a release. Use only when explicitly asked to release.
disable-model-invocation: true
argument-hint: [version]
allowed-tools: Bash(git tag *) Bash(npm version *) Bash(npm run check)
---
Release version $ARGUMENTS:
1. Run `npm run check` and stop if it fails.
2. Bump the version with `npm version $ARGUMENTS --no-git-tag-version`.
3. Add a changelog entry from `git log --oneline` since the last tag.
4. Tag it. Do NOT push; tell me the push command instead.
```

Because it has `disable-model-invocation`, it only runs when someone types `/release 2.4.0`. The pre-approved tools remove prompts for the three commands it needs, and only for that turn. `git push` is deliberately not listed, so a human always performs the final, outward-facing step. The skill is committed, so every teammate gets the same ritual; and its body is under twenty lines, so reviewing it in a pull request is easy.

#### Questions people ask at this point

**How is a skill different from a custom slash command?** The formats were merged: a file in `.claude/commands/` still works and behaves like a skill, but a skill folder can carry supporting files and supports the full front matter.

**Can a skill call another skill?** The body can tell Claude to use another by name, and Claude can invoke skills that allow model invocation; keep the chain short, since each load adds to the context.

**Can I start a skill in a one-shot `claude -p` run?** The documentation notes that a project skill's `allowed-tools` applies even in a `-p` run in an untrusted folder, which tells you skills are part of that mode; the automation lesson covers headless runs.

**How do I share a skill across repositories?** Put it in a plugin. That is what the plugins track covers in depth.

**What happens to my skill when I compact?** The first 5,000 tokens of each invoked skill are re-attached, so put the essentials first.
