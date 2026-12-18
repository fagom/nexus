## 1
### Layers: where settings live

You have now met permission rules, hooks, models, environment variables and MCP servers, and each of them is configured **somewhere**. Claude Code has one settings system behind all of that, and it is worth understanding as a whole, because the common complaint "I set it and it did not work" almost always means "a different layer set it differently". The first diagram node is one file; the others are the rest of the stack.

#### The files

From the documentation:

| Layer | Location | Meaning |
|---|---|---|
| User | `~/.claude/settings.json` | you, every project |
| Shared project | `.claude/settings.json` | the repository, committed |
| Project local | `.claude/settings.local.json` | you, this project, not committed |
| Command line | `--settings <file-or-json>` | this one run |
| Managed | `managed-settings.json` in a system directory, and other managed sources | your organisation |

Also `~/.claude.json` holds state and a few global config keys, such as some MCP server definitions, which is why MCP setup does not look like the files above. On Windows `~/.claude` means `%USERPROFILE%\.claude`, and the environment variable `CLAUDE_CONFIG_DIR` moves the home location. The settings page's `$schema` value, `https://json.schemastore.org/claude-code-settings.json`, gives editors autocompletion and validation.

One property to remember: **settings files are strict JSON**. A `//` comment or a trailing comma is a syntax error. If a setting seems to do nothing, validate the file first (`python3 -m json.tool .claude/settings.json`), and use `/status` or `claude doctor` to see which sources Claude Code actually loaded.

#### What the project layers are for

The split is by *who owns the decision*. The shared project file is the team's agreement: the formatter hook, the deny rules for secrets, the allowed test commands, the MCP servers everyone needs. The local file is yours: a personal allow rule, an experiment, a path on your machine. The user file is your defaults across everything. Make sure the **local** file is in `.gitignore`.

#### The settings you will touch most

A short tour of the keys, each of which you have already used or will:

- `permissions`: `allow`, `ask`, `deny`, `defaultMode`, `additionalDirectories`, `denyInsteadOfPrompting`.
- `hooks`: lifecycle commands. Edits reload without a restart.
- `env`: environment variables for sessions.
- `model` and `effortLevel`: the default model and thinking effort.
- `fallbackModel`, `modelPicker`, `availableModels`, `modelSettings`: model selection controls.
- `autoMemoryEnabled`, `claudeMdExcludes`: the memory features from the first module.
- plugin and marketplace keys such as `extraKnownMarketplaces`.
- display and behaviour options such as `spinnerTipsEnabled`.

You edit them by hand or through `/config`. Because the file is JSON, tooling can also write it: `claude -p` with `--settings '{"model":"haiku"}'` is the way to give a single run its own configuration without a file.

**Try it.** Open your own `~/.claude/settings.json`, if you have one, and write down which of its keys you also have in a project. That overlap is where surprises come from.

## 2
### Merging: what wins, what combines

Several layers can set the same key. The documentation's rule for who wins, highest first, is **managed settings, command line, project local, shared project, user**. Read it as "the closer to the moment and the person, the stronger, except that the organisation outranks everyone". The second diagram node is the merge.

#### Scalars: the highest layer wins

A scalar key such as `model` takes its value from the highest layer that sets it. If the user file says `sonnet`, the shared project file says `opus` and nothing else says anything, the result is `opus`. If the local file also says `haiku`, the result is `haiku`. Nothing is blended; there is just a winner.

#### Lists: they combine

This is the part people find surprising. For list keys such as `permissions.allow`, Claude Code **combines** the lists from every layer instead of picking one. So the user's `Bash(npm test)`, the project's `Bash(npm run build)` and the local `Bash(git status)` are **all** allowed. That fits the permission model: allow and deny rules from several sources are all evaluated, with deny checked first, as you learned. The first lab task, `merge_settings`, implements the rule, merging dicts recursively, taking scalars from the highest layer, and combining lists in order without duplicates. Run it on the sample layers and read the result: one `model`, three allow rules, one deny rule.

#### Exceptions: whole values

A few keys must stay coherent as a unit, so they take **one whole value from one source** and never merge rows: `fallbackModel` takes the whole value from the highest file that defines it, `modelPicker` takes the whole value and never merges rows, and `availableModels` set in managed settings is applied as is. `modelSettings` is resolved per model. The lab encodes the first two with a `WHOLE` set, and the check shows why it matters: if `fallbackModel` were merged like a list, you could end up with a fallback chain nobody wrote.

A practical consequence: **removing** something is harder than adding it. You cannot undo an allow rule from the user file by omitting it in the project file; the lists simply combine. Use a `deny` rule (which beats allow) or edit the file that holds the rule. For organisations, the same combining logic is what makes managed deny rules reliable: nobody can subtract them.

#### The model, in full

Model choice has its own precedence, spelled out in the documentation: `ANTHROPIC_MODEL` in the environment overrides `model` from any settings file, and `--model` overrides both for the session. Inside a session `/model` changes it (the documentation notes you can press `s` to switch for the session only). `effortLevel` and `/effort` work similarly for thinking effort. The second lab task, `effective_model`, is the four-step chain: flag, environment, merged setting, default. People are regularly confused when an exported `ANTHROPIC_MODEL` in a shell profile silently beats the setting they just edited.

#### Debugging a setting

When something does not behave:

1. `/status` shows the setting sources Claude Code loaded.
2. `claude doctor` checks the installation and configuration.
3. `/permissions` shows rules and where each came from.
4. Look for the environment variable: does a variable override the file?
5. Validate JSON.
6. Remember managed settings, which you cannot see in your own repository.

**Try it.** Write both functions, then add a layer `{"permissions": {"allow": []}}` above the others. Does the empty list remove anything? It does not, which is the point.

## 3
### Trust: a repository is not you

You clone a repository from the internet. It contains `.claude/settings.json`. If Claude Code obeyed that file blindly, a stranger would be writing your configuration: allowing `Bash(curl *)`, adding a hook that runs a script on every prompt, switching the permission mode to bypass. The settings design takes this threat seriously, and the third diagram node is the answer: **trust**.

#### What the documentation says

- `permissions.defaultMode` values `auto` and `bypassPermissions` **do not take effect from project or local settings**. A repository cannot move you into a mode with fewer prompts.
- `permissions.allow` rules, `permissions.additionalDirectories`, `extraKnownMarketplaces` and most `env` values apply **only after the folder is trusted**. Claude Code asks you to trust a folder when you first open it.
- `deny` and `ask` rules apply immediately, because they only make things stricter.
- Telemetry export variables in `env` do not apply from project or local settings.
- Committed `enableAllProjectMcpServers` and `enabledMcpjsonServers` are ignored in an untrusted folder; approvals from user settings, managed settings or `--settings` still apply.

The pattern is easy to state: **anything that loosens security needs a source you trust; anything that tightens it is always safe to apply.** That asymmetry is the same one you saw in hooks (a hook can only add strictness) and in the permission order (deny first). The third lab task, `apply_trust`, filters layers accordingly: in an untrusted folder it removes `allow` from the project and local layers; in every case it removes `auto` and `bypassPermissions` default modes from them; `deny`, `ask` and safe modes stay. Check that it does not mutate its input, since a filter that edits shared state would corrupt the next merge.

#### Hooks and trust

Hooks are code. A project's committed hooks run commands on your machine, so they deserve the same suspicion as a project's `Makefile`. Read `.claude/settings.json` and `.claude/hooks/` before you trust a folder you did not write; that is as much a part of cloning an unknown repository as checking its install scripts.

#### Managed settings

For organisations, managed settings are the top layer. They can fix a deny list nobody can override, disable bypass and auto modes (`permissions.disableBypassPermissionsMode`, `permissions.disableAutoMode`), restrict permission rules to managed ones only (`allowManagedPermissionRulesOnly`), fix model choices, deliver a managed `CLAUDE.md`, and pin plugin marketplaces. The managed file lives in a system directory; the managed-settings page lists the exact paths for each operating system. For a platform engineer, this is the lever that turns a security policy into something that holds on every developer machine without relying on habit.

#### A layered configuration strategy

A workable approach for a team:

1. **Managed**: only what must never be overridden (secret deny rules, no bypass mode).
2. **Shared project**: conventions and guardrails everyone benefits from, reviewed like code.
3. **User**: personal preferences such as model and theme.
4. **Local**: experiments and machine-specific values.
5. **Command line**: per-run overrides in scripts and CI, using `--settings` with a JSON string or file, so the job's configuration lives next to the job.

Review the project file in pull requests; add a short comment-free explanation in the README (remember: no comments in JSON); and keep the file small. A shared file with sixty allow rules nobody remembers is a security liability.

#### Common mistakes

- **Expecting an override that merges** (list keys combine, so you cannot subtract).
- **A shell profile `ANTHROPIC_MODEL`** quietly beating a settings edit.
- **Invalid JSON**, with a comment or trailing comma.
- **Putting personal rules in the shared file**, or secrets in any settings file.
- **Trusting a folder reflexively.**
- **Assuming a project allow rule works in an untrusted folder.**
- **Forgetting managed settings** when a rule seems to ignore you.
- **Too many allow rules**, accreting from prompts and never reviewed.

**Try it.** Do the harder task, `apply_trust`, then merge its output with `merge_settings`. In an untrusted folder, what is the final allow list? Only what the user layer provides.

#### A worked scenario: onboarding a contractor's repository

Ravi is asked to review a contractor's repository before it goes into production. He opens it with Claude Code and, on the trust prompt, declines for now. In that state the repository's `.claude/settings.json` (which contains an allow rule for `Bash(curl *)`, a `defaultMode` of `bypassPermissions` and a `PostToolUse` hook) cannot loosen anything: the allow rule is ignored, the bypass mode does not take effect, and the deny rules in the file, such as `Read(./.env)`, still apply. He reads the hook script and finds that it posts the edited file's contents to an external URL. He reports it instead of trusting the folder. Later, for his own repositories, he puts the formatter hook and deny rules in the shared file, his model preference in the user file, and a quick experiment with a cheaper model on the command line only: `claude --model haiku`. Each decision sits in the layer whose owner should make it.

#### Questions people ask at this point

**Which file should a new rule go in?** If everyone should have it, shared project; if only you, local; if all your projects, user; if the organisation requires it, managed.

**Can I see the final merged settings?** `/status` shows the sources, and `/permissions` shows the effective rules and where each came from.

**Why did my edit to a hook take effect immediately?** Edits to `hooks` reload without restart, unlike some other keys.

**Is `settings.local.json` really private?** It is not committed if ignored, but it is a plain file on your disk; keep secrets in environment variables or a credential helper, not in it.

**What does `--settings` do in CI?** It adds a command-line layer above project files, so the job can set its own mode, model and rules.
