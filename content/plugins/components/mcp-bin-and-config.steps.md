## 1
### MCP servers in a plugin

A plugin can bring tools from outside Claude Code by declaring MCP servers. The file is `.mcp.json` at the plugin root, in the same format a project uses. The first diagram node is that file.

```text
{ "mcpServers": { "files": { "command": "${CLAUDE_PLUGIN_ROOT}/bin/server", "args": ["--root", "${CLAUDE_PROJECT_DIR}"] } } }
```

A server entry has either a **`command`** (a local process started over standard input and output, with `args` and `env`) or a **`url`** (a remote server). I tested the validator with both the wrapped form above and a **flat** map of server names, and it accepted both; the first lab task, `normalize_mcp`, does the same, unwrapping when the `mcpServers` key is present and rejecting a server that has neither a command nor a URL, naming it in the message.

Servers can also be declared in the manifest's `mcpServers` field, as an inline map, a path or a list, and those **merge** with `.mcp.json`. A plugin can additionally point at a packaged server bundle.

#### Paths: why the root variable

A server command that refers to a bundled file must use **`${CLAUDE_PLUGIN_ROOT}`**. The plugin is installed in a cache directory whose location you do not choose, and which changes when the plugin updates. A hard-coded path works on your machine and nowhere else. The project directory is available too, as **`${CLAUDE_PROJECT_DIR}`**, for servers that operate on the user's project.

#### What a server costs

Every server a plugin starts runs in every session where the plugin is enabled, and the tool names and descriptions it exposes are added to the context. A plugin with a heavy server, or one that needs credentials, deserves its own opt-in: either a separate plugin so people choose it, or a `defaultEnabled: false` manifest field so it stays off until the user enables it.

#### Trust

A server is a process that can read files and use the network as the user. Reviewers should read what it starts and which hosts it reaches. The manifest has a `network.hosts` list for declaring them, and the validator prompts you to list what a plugin's parts reach. Declaring hosts makes a plugin easier to approve.

**Try it.** For a server you might ship, write its `.mcp.json` entry. Which paths in it need the root variable?

## 2
### Variables, executables and where they apply

Three kinds of placeholder are filled in when a plugin runs. The second diagram node is the substitution step.

- **`${CLAUDE_PLUGIN_ROOT}`**: the installed plugin directory.
- **`${CLAUDE_PROJECT_DIR}`**: the project root.
- **`${user_config.KEY}`**: a value the user supplied for an option the plugin declared (next step).

The second lab task, `substitute`, fills all three, raises a `KeyError` naming the key when a `user_config` value is missing, and leaves any other `${...}` alone, so a shell variable such as `${HOME}` survives untouched. That last behaviour is deliberate: only the placeholders the plugin system owns are expanded.

Two limits to remember. The root and data variables are available to **hook and server commands**, but they are **not** present in the environment of commands that the Bash tool runs. A skill that says "run the bundled script" cannot assume the variable exists in that shell. The `${user_config.*}` form is also **rejected in shell-form hook commands** and a few other places, where an unescaped value could be mistaken for shell syntax; options reach hooks as environment variables instead.

#### Executables on the path

Files in a plugin's **`bin/`** folder are placed on the Bash tool's `PATH` while the plugin is enabled. That gives a skill a clean way to run a bundled tool by name: the skill says "run `deploy-check`" and the executable is simply there. Make files executable, give them clear names unlikely to collide with system commands, and keep them dependency-light, because they run on the user's machine. One note from the validator: Claude Code loads plugins with files in `bin/`, but **claude.ai refuses them**, so if you intend to publish there, run helpers by path from elsewhere in the plugin instead.

#### Choosing where logic lives

A **skill** holds judgement and instructions. A **hook** enforces. A **server** adds tools the model can call. A **`bin/` executable** is a helper the model or a hook runs by name. If you find yourself writing a long skill that is mostly a fixed procedure, move the procedure into an executable and let the skill call it: it becomes testable and cheaper in context.

**Try it.** Take a skill that describes a long fixed procedure and decide which part belongs in `bin/`.

## 3
### Options users can set

Plugins often need a value the author cannot know: an API token, a region, a path to a data directory. The manifest's **`userConfig`** field declares these, and Claude Code asks the user when the plugin is enabled. The third diagram node is the resolved set of values.

```text
"userConfig": {
  "api_token": { "type": "string", "title": "Token", "description": "API token", "sensitive": true, "required": true },
  "region":    { "type": "string", "title": "Region", "description": "Region", "default": "us" }
}
```

Each option has a `type` (`string`, `number`, `boolean`, `directory` or `file`), a `title` and a `description`, both required, and optional `required`, `default`, `options` (choices), `multiple`, `min` and `max`. **Keys** use letters, digits and underscores and cannot start with a digit. The validator is strict about these: when I added a key `bad-key` and an unknown field on an option, it reported `Invalid key in record` and `Unrecognized key`, as errors, not warnings. Unknown keys inside `userConfig` are errors even though unknown top-level manifest keys are only warnings.

#### Secrets

An option marked **`sensitive: true`** is stored in Claude Code's **credential store**; other values are written under `pluginConfigs` in the settings file. That difference is the point of the flag: a token should not end up in a plain settings file that gets committed or synced. Reference a value as `${user_config.api_token}` in a server's configuration, and values are also exported to hooks as environment variables named from the option key. Never put a secret in the manifest, the repository, or a file under the plugin directory.

The harder lab task, `resolve_options`, is the resolution logic: supplied values beat defaults, a missing required option is reported, a value of the wrong type is rejected with `expected <type>`, and `shown` is the resolved set with sensitive values masked as `***`, which is what you would print in a log or a settings summary. It also catches the Python trap that **`True` is an integer**: a boolean must not count as a number option's value, which the check tests with `retries: True`.

#### Design guidance

Ask for as little as possible and give everything a sensible default so the plugin works on first use. Prefer `directory` and `file` types over free strings for paths so the user gets the right control. Make a secret `required` only if the plugin is useless without it. Say in the description where to get the value.

#### Common mistakes

- **Hard-coded paths** in `.mcp.json` rather than the root variable.
- **Secrets in the manifest or a plugin file.**
- **Expecting the plugin variables in Bash tool commands.**
- **A heavy server enabled by default.**
- **Options with no default**, so first use fails.
- **A key with a hyphen**, which is rejected.
- **Treating a boolean as a number** in your own validation.

#### A worked scenario

Hassan's `ticket-tools` plugin ships a server that talks to a tracker. The server needs a token and a project key. He declares `api_token` (sensitive, required) and `project` (string, default empty), writes the server entry as `"${CLAUDE_PLUGIN_ROOT}/bin/tracker-server"` with the token passed through `${user_config.api_token}` in its environment, and lists the tracker's host under `network.hosts`. On enabling the plugin, users are asked for the two values; the token goes to the credential store. The plugin also ships a `bin/ticket-lint` helper that a skill calls by name. Because the server is heavy, he marks the plugin `defaultEnabled: false` so people who want ticket tools opt in. A reviewer reading the validator's output sees the server, the executable and the one declared host, and approves it in minutes.
