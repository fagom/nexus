## 1
### Same pieces, new home

Most people write a plugin the second time they need something, not the first. They have a `.claude/` folder in a project that works, and they want it elsewhere. So the best first plugin is a **conversion**: take what you already have and move it. The first diagram node is the standalone configuration you start from.

Everything keeps its format. A skill is still a folder with a `SKILL.md`, an agent is still a Markdown file with front matter, a command is still a flat Markdown prompt. What changes is where the files sit and what they are called:

| In a project | In a plugin |
|---|---|
| `.claude/skills/<n>/SKILL.md` | `skills/<n>/SKILL.md` |
| `.claude/commands/<n>.md` | `commands/<n>.md` |
| `.claude/agents/<n>.md` | `agents/<n>.md` |
| `hooks` in `.claude/settings.json` | `hooks/hooks.json` |
| `.claude/hooks/guard.sh` | any folder you choose, commonly `scripts/guard.sh` |

The first lab task, `to_plugin_path`, is that mapping as a function. Note what it refuses to move: `settings.json` (a plugin does not own your permissions) and `CLAUDE.md` (a plugin root's `CLAUDE.md` is not loaded, so project memory stays in the project).

#### The steps

1. Make the directory and a manifest: `my-plugin/.claude-plugin/plugin.json` with at least a name. Add a description, a version and an author while you are there.
2. Copy the folders you have: `skills`, `commands`, `agents`.
3. Put your hooks into `hooks/hooks.json` (the next step covers the one trap).
4. Run `claude plugin validate ./my-plugin`.
5. Start Claude Code with the plugin loaded from the directory, so you do not have to install anything: `claude --plugin-dir ./my-plugin`.
6. Try the namespaced names: a command `/deploy` is now `/my-plugin:deploy`, and an agent `reviewer` is `my-plugin:reviewer`.

#### The duplicate trap

When you load a plugin copied from a project, the **original is still there**. The project's own `.claude/` is also loaded, so hooks run twice and skills appear under both names until you delete the originals from the project or test in a different directory. Test in a scratch directory, or remove the duplicates, before concluding that something is broken.

One more caveat on agents: plugin agents ignore a few front-matter fields that a project agent may use for safety reasons (permission mode, hooks, MCP servers, an initial prompt). If an agent depends on those, keep it in the project rather than the plugin, or restructure so the plugin itself provides the hook or server.

**Try it.** List your project's `.claude` files and run each through `to_plugin_path`. Which ones stay behind, and why?

## 2
### Hooks: the wrapper and the root variable

Hooks are where conversions go wrong, for two reasons. The second diagram node is the hooks file.

#### The wrapper

In `settings.json`, hooks sit under a `hooks` key beside other settings:

```text
{ "permissions": {...}, "hooks": { "PreToolUse": [ ... ] } }
```

In a plugin, the file `hooks/hooks.json` has its **own** top-level `hooks` key and the event map goes inside it:

```text
{ "hooks": { "PreToolUse": [ { "matcher": "Bash", "hooks": [ { "type": "command", "command": "..." } ] } ] } }
```

It is easy to copy only the event map, leaving out the wrapper, because you were looking at the inside of the settings object. A file with only the event map **fails to load**. I confirmed it with the validator: a `hooks.json` containing `{ "PreToolUse": [] }` is rejected with `hooks.json must have hooks ... or modules`, and the plugin-directory checks name it `HOOKS_MISSING_WRAPPER`. The harder lab task, `check_hooks_json`, is a small validator for this file. It reports the missing wrapper, groups that are not lists, groups without a `hooks` list and handlers with a bad type, each with the event and index so you can find it.

Note the nesting, which has three levels: the **event** (such as `PreToolUse`), a list of **groups** each with an optional `matcher`, and inside each group a list of **handlers**. A handler's `type` is `command`, `http`, `mcp_tool`, `prompt` or `agent`, and a command handler needs a `command`.

#### The root variable

A hook script in a project is found with the project directory variable. In a plugin, the script is somewhere Claude Code installed, under a path you do not control, so you reach it through **`${CLAUDE_PLUGIN_ROOT}`**, the absolute path of the installed plugin version. Quote it in case the path has spaces:

```text
"command": "\"${CLAUDE_PLUGIN_ROOT}\"/scripts/guard.sh"
```

Two companion variables: **`${CLAUDE_PLUGIN_DATA}`** is a directory (under `~/.claude/plugins/data/`) that **survives updates**, which is where a plugin keeps state; and `${CLAUDE_PROJECT_DIR}` is still the project root, for scripts that need to touch the project. The root variable changes whenever the plugin updates, so never write state there.

The second lab task, `hooks_file`, performs the conversion: wrap the settings' hooks under the key, rewrite `${CLAUDE_PROJECT_DIR}/.claude/hooks/` to `${CLAUDE_PLUGIN_ROOT}/scripts/` and leave the input untouched. It is a plain string rewrite, and the check shows its limit: a script that reads other project files still needs the project variable, which this rewrite deliberately does not touch.

#### Make the script executable

The hook command runs your file. If it is a shell script, it needs the executable bit set, and `chmod +x` before you commit; a script that lost it fails at run time with a permission error, and since a failing hook can look like a hook that did not run, this is worth checking first when a hook seems dead.

**Try it.** Take a hook from your settings and write its `hooks.json` by hand, then run it through `check_hooks_json`.

## 3
### Validate, read the output, fix

`claude plugin validate <path>` is the tool you will use most. It accepts a plugin directory, a marketplace manifest, or a folder of skills, agents and commands. The third diagram node is its verdict.

It prints which file it is validating, then a **Provides** section (the hooks, skills and agents it found, with the namespaced names), then errors and warnings, and ends with one of three results: `Validation passed`, `Validation passed with warnings`, or `Validation failed`. The exit code is 0 for the first two and non-zero for the last. Options:

- `--strict` treats warnings as errors. Use it in CI, so unknown fields and missing metadata fail the build.
- `--json` prints a report as JSON with the same exit codes, for tooling.
- `--profile directory` additionally exits non-zero where the plugin directory (the catalogue plugins are submitted to) would refuse the plugin: a missing README, a missing license, a hooks file without its wrapper, among others.

#### What the severity levels mean

**Errors** are things that stop a plugin loading or break a component: invalid JSON, a missing or reserved name, a path without `./`, a hooks file with the wrong shape. **Warnings** are things the runtime tolerates: an unknown manifest field (it is ignored, which is exactly why you want to hear about it), and a missing version, description or author. I tested a deliberately broken plugin and got a mix: the unknown field `bogus` was a warning, the `skills` path without `./` and the unwrapped hooks file were errors, and the directory profile added a README and a license as further problems. That is the pattern to expect: fix the errors, then decide about the warnings.

#### The loop while you build

Keep two terminals' worth of habit: edit, run `claude plugin validate .`, then test in a session started with `claude --plugin-dir .` and run `/reload-plugins` after each change rather than restarting. The next lesson covers that loop, plus installing from a marketplace.

#### Common mistakes

- **Not validating until after you share it.**
- **Ignoring warnings in CI.** Unknown fields are usually typos.
- **Forgetting the wrapper** around hooks.
- **Hard-coding paths** instead of `${CLAUDE_PLUGIN_ROOT}`.
- **Testing in the source project** and seeing doubled hooks.
- **Scripts without the executable bit.**
- **Keeping state in the plugin directory.**

#### A worked scenario

Marcus converts his team's `.claude` folder. He copies the skills and agents, writes `hooks.json` from his settings, and runs validate: it fails with a missing wrapper, because he pasted only the event map. He adds the key, reruns, and gets `Validation passed with warnings`: no version and no description. He adds both. In a scratch directory he starts `claude --plugin-dir ./team-kit`, types `/` and sees `/team-kit:review` and `/team-kit:ship`. He tries a command that the hook should block and watches it block. Then he realises the hook never ran in his real project the first time, because the original `settings.json` hook was still configured there and ran instead; the plugin's copy was not the one he had been testing. After removing the old entry, only one hook runs, and the plugin is ready to be shared.
