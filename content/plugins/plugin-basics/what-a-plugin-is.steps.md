## 1
### One name for many parts

Claude Code can already be extended in several ways: a skill teaches it a procedure, a subagent gives it a specialist, a hook runs your code at fixed moments, an MCP server hands it new tools. Each of those lives in its own file in its own folder, usually inside one project's `.claude/` directory. That works until you want the same set in a second project, or want a colleague to have it, or want to fix a bug once and have everyone get the fix. Copying folders around is how configuration drifts.

A **plugin** is the answer to that. It is a directory that holds any mix of those parts and that Claude Code installs, enables, disables, updates and removes **as one unit**, under one name. The first diagram node is the manifest, the small file that gives the unit its identity.

#### What a plugin can contain

- **Skills**: `skills/<name>/SKILL.md`, procedures Claude loads when their description matches the task or when you type the slash command.
- **Commands**: flat Markdown files in `commands/`, the older form of a slash command. For new work, prefer skills.
- **Agents**: subagent definitions in `agents/`.
- **Hooks**: handlers wired to events, in `hooks/hooks.json`.
- **MCP servers**: tools from outside, declared in `.mcp.json`.
- **Language servers, output styles, executables and more**: `.lsp.json`, `output-styles/`, and a `bin/` folder whose files are put on the Bash tool's path while the plugin is enabled.

You do not need all of them. A plugin with one skill is a perfectly good plugin, and many of the best ones are exactly that.

#### The cost side

An enabled plugin is not free. Its skill and agent names and descriptions are added to the context on every turn, and its MCP servers and hooks run alongside every session. That is a reason to keep plugins small and their descriptions short, and a reason to disable ones you do not use. The command `claude plugin details <name>` shows a plugin's component inventory and its projected token cost, so you can see the price before you pay it.

#### Why a name matters

Everything a plugin provides is **namespaced** by its name. A skill `review` in a plugin called `deploy-tools` is invoked as `/deploy-tools:review`, and an agent `reviewer` becomes `deploy-tools:reviewer`. Two plugins can each ship a `review` skill and neither shadows the other, and neither shadows the one in your own `.claude/skills`. The prefix is also how you tell, in the slash menu, where a command came from.

**Try it.** List what is in your own `.claude/` directory. Which parts would you want a teammate to have too? Those are your first plugin's contents.

## 2
### The manifest and its rules

The manifest is `.claude-plugin/plugin.json`. It is **optional**: with no manifest, the name comes from the marketplace entry that lists the plugin, or from the directory name when you load it directly. But a plugin you intend to share should have one, because it is where the name, version, description and author live. The second diagram node is the manifest's fields.

Only one field is required:

- `name`: a string in kebab-case, which means lowercase words joined by hyphens. No spaces, no `@`, no colon, no slashes (they would break `name@marketplace` references and the `/name:skill` form). It is the prefix on every component.

The fields you will use most:

- `version`: a string. It is not checked as semantic versioning, but setting it **pins the plugin to that version until you change it**, which has consequences for updates that a later lesson covers.
- `description`: one line shown wherever the plugin is listed.
- `author`: an **object** with a required `name` and optional `email` and `url`. A bare string here is an error.
- `license`: an SPDX identifier such as `MIT`.
- `homepage` and `repository`: URLs, for people.
- `keywords`: an array of strings for search.

There are also fields for components that live somewhere other than the defaults (`skills`, `commands`, `agents`, `hooks`, `mcpServers`, `lspServers`, `outputStyles`), for options a user fills in (`userConfig`), for dependencies on other plugins, for the minimum Claude Code version (`engines`), and for declaring the network hosts the plugin reaches (`network`). Those come up in later lessons. A top-level key Claude Code does not recognise is stripped with a warning rather than failing the load, which is kind to typos and unkind to anyone who relies on a field that does not exist.

#### Reserved names

Names that look official are refused for third parties: anything starting `claude-`, `anthropic-`, `anthropics-` or `cc-plugin-`, the exact names `claude`, `anthropic`, `anthropics`, `claude-code` and `claude-mods`, and `official` used alongside `claude` or `anthropic`. I ran the validator on a plugin named `claude-helper` to check: it fails with an error saying the name passes as one of Anthropic's own, and tells you to name the plugin for what it does. That is good advice anyway.

#### Paths must be explicit

Where a field names a path (a custom skills folder, an agents folder), the path must **start with `./`**, resolve inside the plugin root and exist. I tried `"skills": "skills"` and the validator reported `Invalid string: must start with "./"`. The one exception is `"skills": "."`, which names the plugin root itself, so a plugin with a single `SKILL.md` at its root works. Paths that climb out of the plugin with `..` are not allowed, because a plugin is installed by copying it into a cache and anything outside it would not be there.

The first lab task writes `parse_manifest`, which applies these rules in the validator's spirit: errors for what breaks loading, warnings for what is merely incomplete or unknown. Its checks include the traps: a name like `claudette` is *not* reserved (only the listed prefixes and names are), a `.` is allowed for skills, and a missing version, description or author is a warning, not an error.

**Try it.** Write the manifest for a plugin you would build. What is its name, and could anyone mistake it for an official one?

## 3
### Layout, defaults and the classic mistake

Claude Code finds components by **convention**. If a folder has the default name and sits at the plugin root, it is picked up with no manifest entry at all:

| Component | Default location |
|---|---|
| Skills | `skills/<name>/SKILL.md` |
| Commands | `commands/<name>.md` |
| Agents | `agents/<name>.md` |
| Hooks | `hooks/hooks.json` |
| MCP servers | `.mcp.json` |
| LSP servers | `.lsp.json` |
| Output styles | `output-styles/<name>.md` |
| Executables | `bin/` |

The third diagram node is the tree itself. Two rules cause most real-world breakage.

**Only the manifest goes in `.claude-plugin/`.** This is the classic mistake. People see a folder named `.claude-plugin` and put `skills/` in it. Nothing there is found. Components sit at the plugin root, beside `.claude-plugin/`, never inside it. The second lab task, `inventory`, makes you detect exactly this: it reports `misplaced: <path>` for anything under `.claude-plugin/` other than the manifest, an optional `marketplace.json` and image files such as an icon.

**A `CLAUDE.md` at the plugin root is not loaded as context.** People expect it to be, because a project's CLAUDE.md is. It is not. If a plugin needs to give Claude standing instructions, the place is a skill, whose description makes it load at the right moment. The inventory warns about this too.

#### Replacing versus adding

Defaults and manifest paths combine differently depending on the field. For `skills` and `hooks` and `mcpServers`, what you declare in the manifest is **added to** the default location. For `commands`, `agents` and `outputStyles`, a manifest path **replaces** the default scan. If you set `agents` to one folder and also have an `agents/` folder, the default is no longer scanned. When in doubt, use the defaults and leave the manifest field out.

#### Seeing what you built

Run `claude plugin validate ./my-plugin`. I built a small plugin with one skill, one agent and one hook, and the output lists what it provides, in the form `skills: demo-tools:review` and `agents: demo-tools:reviewer`, plus the hook with its event and matcher. It exits 0. Add `--strict` to turn warnings into failures for CI, and `--json` for a machine-readable report. After installing, `claude plugin details <name>` shows the same inventory with the projected token cost.

The last lab task, `qualified_names`, produces the names a user will actually type, and its check makes the namespacing point concrete: two plugins with a `review` skill produce different names.

#### Common mistakes

- **Components inside `.claude-plugin/`.**
- **A bare string for `author`.**
- **Paths without `./`.**
- **A reserved or non-kebab-case name.**
- **Expecting a root CLAUDE.md to load.**
- **Declaring `agents` and expecting the default folder to still be scanned.**
- **Putting state in the plugin directory.** The installed copy changes when the plugin updates, so anything you write there is lost. Later lessons cover the data directory made for this.

#### A worked scenario

Priya keeps a `.claude/` folder with two skills, a reviewer subagent and a hook that blocks `rm -rf`, copied by hand into five repositories, now slightly different in each. She creates `team-kit/` with `.claude-plugin/plugin.json` naming it `team-kit`, version `0.1.0`, her name as author, and moves the pieces to `skills/`, `agents/` and `hooks/hooks.json`. `claude plugin validate` passes with a warning that no network hosts are declared. She notices the slash menu now shows `/team-kit:review`, which is clearer than the bare `/review` it replaces. One review skill in an old repo still shadows nothing, because the names differ. The next lesson does exactly this conversion, and the lesson after it shows how the five repositories get the same version.
