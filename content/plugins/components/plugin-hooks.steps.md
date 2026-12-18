## 1
### Matchers decide which calls trigger

Hooks are the part of a plugin that runs your code at fixed moments: before a tool call, after one, when a session starts or stops. In a plugin they live in `hooks/hooks.json`, with the wrapper key and three levels of nesting you met earlier: event, then groups, then handlers. This lesson is about writing the logic inside them well. The first diagram node is the matcher.

Each **group** has an optional `matcher` that selects which tool calls trigger its handlers. The matcher is a pattern over the **tool name**:

- An empty matcher, or `*`, matches every tool.
- A name such as `Bash` matches that tool.
- An alternation such as `Edit|Write` matches either.
- A pattern such as `mcp__.*` matches every tool from MCP servers, since their names start with `mcp__`.

The patterns are regular expressions that must match the **whole** name, which is why `Edit|Write` does not match `MultiEdit`. The first lab task is `matches(matcher, tool)`, with the empty and star cases handled first and `re.fullmatch` for the rest. Its check includes the case sensitivity trap: `Bash` does not match `bash`.

#### Why matchers matter

A hook without a matcher runs on **every** tool call, which is wasted process spawns at best and a source of surprising blocks at worst. A formatter hook should match only the edit tools. A command guard should match only `Bash`. A server-specific audit should match that server's prefix. The narrower the matcher, the cheaper the hook and the clearer its purpose.

#### Choosing the event

`PreToolUse` runs **before** a call and can block it; it is where guards live. `PostToolUse` runs after and is where formatting, logging and checks on results live; it cannot undo what happened. Session start and stop events suit setup and summaries. Pick the earliest event at which your decision can be made, and remember that only the pre-call events can prevent anything.

**Try it.** For three hooks you would like, write the event and the matcher. Which ones can safely match everything?

## 2
### A guard is a function with an exit code

A command hook is an ordinary program. Claude Code starts it, writes the event as **JSON on its standard input**, and reads its **exit code**. The event for a shell call looks like:

```text
{ "tool_name": "Bash", "tool_input": { "command": "rm -rf /" } }
```

The contract for a pre-call guard:

- **Exit 0**: allow.
- **Exit 2**: **block**, and whatever the script wrote to standard error is shown to Claude, so it can change course.
- **Any other non-zero**: a non-blocking error, reported but not stopping the call.

That last point is why you use 2 and not 1: a script that crashes with a generic failure should not silently become a gatekeeper, and a deliberate block should be unmistakable. The second diagram node is the verdict.

The second lab task, `guard(event)`, is the logic of such a script written as a function returning `(exit_code, stderr)`. Writing it as a function is the testing trick of this lesson: **you can unit-test the decision without running Claude Code at all**, then wrap it in a three-line script that reads standard input, calls it and exits with the code. The guard blocks a recursive forced delete aimed outside the project (the target starts with `/`, `~` or `$HOME`) and a force push that is not `--force-with-lease`, and it allows everything else.

Look at what the check pins down, because each is a real-world bug:

- `rm -fr` and `rm -Rf` are caught as well as `rm -rf`: flags come in any order and case.
- `rm -rf build` is allowed: relative targets inside the project are normal.
- `rm -r /tmp/x` is allowed: without force the rule does not fire.
- `--force-with-lease` is allowed while `--force` and `-f` are not.
- A malformed event, a non-Bash tool or a non-string command **fails open** with `(0, "")`.

#### Fail open or closed

Failing open means a bug in the guard cannot make the session unusable. It is the right default for convenience guards. A guard is also not a security boundary: a creative command can dodge a regular expression, and the permission system is the real control. For a check that must hold, fail closed deliberately, test that path, and back it with the permission rules.

#### Message design

The standard error text is read by Claude, so write it as guidance: what was blocked and what to do instead. `blocked: use --force-with-lease` tells the model the safe alternative; `blocked` alone makes it guess.

**Try it.** Add a third rule to `guard` for something your team has been bitten by. What is the exact message that would let Claude recover?

## 3
### Merging sources, and keeping state

Hooks can come from more than one place in a plugin: `hooks/hooks.json` and the manifest's `hooks` field, which can be a path, an inline object, or a list of either. The third diagram node is the merged result. They **merge**, they do not replace, which is the add rule you saw for skills. For an event present in both, the groups combine. The harder lab task, `merge_hooks(a, b)`, does that: union of events, `a`'s groups before `b`'s for shared events, inputs unchanged, and the result sharing no structure with the inputs. That last point is a real bug class: merging by reference lets a later edit to the merged file change a source.

#### Why split hooks

A big plugin may keep guards in one file and formatters in another, or generate part of its hooks from a build step. Merging lets each concern have its own file. Remember also that a **marketplace entry** can add hook matchers: in the default strict mode, the entry's matchers for an event replace the manifest's matchers for that event, so know which source wins where.

#### State: the data directory

A hook often needs memory: how many times it ran, the last check time, a cache. Do not write beside the script. The plugin's installed directory, `${CLAUDE_PLUGIN_ROOT}`, **changes when the plugin updates**, taking your files with it. Use **`${CLAUDE_PLUGIN_DATA}`**, a directory under `~/.claude/plugins/data/` that is created on first reference and **survives updates**. It is deleted when the plugin is uninstalled from its last location unless the user keeps it, so treat its contents as a cache you can rebuild.

Both variables are available to hook commands. They are **not** in the environment of commands the Bash tool runs, so a skill that tells Claude to run a script must pass the path some other way, usually by naming the script relative to a bundled `bin/` or through the skill's own directory.

#### Common mistakes

- **No matcher**, so the hook runs on every call.
- **Exit 1 when you meant to block.**
- **A message that does not say what to do instead.**
- **Failing closed by accident**, on a malformed event.
- **A regular expression guard presented as security.**
- **State written under the plugin root.**
- **A script that lost its executable bit.**
- **Testing only through a live session**, so regressions arrive late.

#### A worked scenario

Keiko's plugin ships a guard and a formatter. She writes `guard` as a function and its tests first, including `rm -fr ~/x`, which her first regular expression missed. A one-line wrapper script reads standard input and exits with the function's code. The formatter, matched to `Edit|Write`, runs after each edit and keeps a count of files formatted in the data directory so a Stop hook can print a summary. When she releases version 0.3.0, the summary count survives the update because it lives in the data directory, while an earlier design that kept the count beside the script reset every time. Months later someone force-pushes with `-f`; the hook blocks it with `use --force-with-lease`, Claude retries with the lease flag, and the push goes through safely.
