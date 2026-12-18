## 1
### Five links, in order

"The plugin does nothing" is the most common report, and the most common mistake in answering it is to start in the middle. A plugin reaches a working session through a chain of five steps, and a break at any one produces the same symptom. The first diagram node is the chain. Walk it in order and stop at the first broken link.

1. **The marketplace is added.** `claude plugin marketplace list`. If you installed with a `name@marketplace` reference and the marketplace was never added, the install fails with a message saying no marketplace by that name has been added, and what to do. I saw that exact error in a clean scratch home.
2. **The plugin is installed.** `claude plugin list` shows each installed plugin with its version, where it was read from, its scope and a status.
3. **It is enabled at the scope you expect.** The same listing shows the status. Remember the scope rule: local beats project beats user, so a plugin enabled at user scope can be switched off by a local setting you forgot about. `enable` and `disable` act on the most specific scope that already lists the plugin.
4. **It loaded without errors.** In a running session, the plugin panel (`/plugin`) has an **Errors** tab that shows load failures. A plugin that is installed and enabled but has a broken manifest or hooks file lands here.
5. **The session picked up the current version.** Changes made while a session runs need **`/reload-plugins`**. People test an edit, see no change, and conclude the edit failed, when they were looking at the version loaded before it.

The first lab task, `diagnose`, is this chain as a function over a dictionary of facts. It stops at the first of the first four failing, because later problems are meaningless until earlier ones are fixed (there is no point worrying about a reload when the plugin is not installed). Only when the first four are fine does it report the two softer causes: the session was not reloaded, and the original project configuration is also loaded.

#### The duplicate trap, again

When you convert a project's `.claude` folder into a plugin and test in that same project, the original files are still loaded. Hooks run twice, skills appear under two names, and a fix to the plugin copy seems to do nothing because the original is the one running. This is the most common explanation of "my change had no effect", so it belongs in the chain even though it is not a failure of the plugin.

**Try it.** Run the five checks on a plugin that is not working. Which link broke first?

## 2
### Reading the tools' output

You have three commands that tell you things, and each answers a different question. The second diagram node is the report.

**`claude plugin validate <path>`** answers: *is this source well-formed?* It prints which files it validated, then what the plugin **provides** (namespaced component names, hooks with their events and matchers, servers, executables), then errors and warnings, and ends with a verdict: `Validation passed`, `Validation passed with warnings` or `Validation failed`. Use `--strict` so warnings fail too, `--json` for tooling and `--profile directory` to preview what a public catalogue would refuse.

**`claude plugin list`** answers: *what is installed, and at what scope and status?*

**`claude plugin details <name>`** answers: *what loaded, and what does it cost?* It shows the component inventory (skills, agents, hooks, servers, language servers) and a projected token cost split into always-on and on-invoke. One thing I noticed in its output: the hook line is marked **"harness-only — no model context cost"**. That is a useful correction to a common worry. A hook runs in the harness, outside the model's context, so it adds no standing tokens; the cost of a plugin is in the descriptions of its skills and agents and the tool lists of its servers.

The second lab task, `summarize_report`, parses a validator report into a verdict, a list of errors and a list of warnings. It is a good exercise in reading a report as structure rather than as text: section headers start with a symbol and the word "Found", entries are indented lines beginning with a marker, and the verdict is a last line. The harder part is knowing when a section ends, which the function does by watching for the next non-indented line. In the check, the sample report has two errors and one warning and fails; and a report with only a warning section ends `passed with warnings`. The ordering of the verdict checks matters too: "Validation passed with warnings" contains "Validation passed", so the longer phrase must be tested first, and the check guards it.

#### Reading validator messages

Several are worth recognising on sight. `Invalid string: must start with "./"` is a path without the prefix. A hooks error saying the file must have `hooks` or `modules` is the missing wrapper. `Unknown field 'x'` as a warning means a typo or a field that does not exist, since unknown top-level keys are ignored at load time. `Plugin name ... is reserved` means the name looks official. And the note about hosts not declared is a prompt to fill in `network.hosts`.

**Try it.** Run `validate --json` on a plugin and find the fields for errors and warnings. What would a CI job do with them?

## 3
### Hooks: three different silences

A hook that does not do what you expect can fail in several ways that look the same from outside. The third diagram node is the exit code, which distinguishes them.

- **It never ran.** The matcher did not match the tool name (remember the whole-name rule: `Edit|Write` does not match `MultiEdit`), the hooks file lacks its wrapper key so it failed to load, the plugin is disabled at a more specific scope, or the original project hook is running instead and yours was shadowed.
- **It ran and allowed.** Exit 0. If you expected a block, your logic did not trigger. Test it as a function with the exact event.
- **It ran and blocked.** Exit **2**: the call is stopped and the script's standard error goes to Claude. This is intended behaviour; if the message is unhelpful, fix the message.
- **It ran and failed to start.** The shell conventions apply: **126** means the file was found but could not be executed (almost always a missing executable bit), and **127** means the command was not found (a wrong path, a missing interpreter, a variable that was not expanded). Neither is a decision, both are bugs.
- **It ran and crashed.** Any other non-zero code is reported as a **non-blocking** error. Your guard did not guard, and the call went ahead. A code above 128 usually means a signal killed it (137 is a kill, 143 a termination request).

The third lab task, `explain_exit`, maps code and standard error to a kind and advice, including the first line of standard error for generic failures, and the signal number for the killed range. The check includes whitespace-only output, which must be reported as "no output" and not as an empty message. Use it the same way you used `guard`: as the logic of a small wrapper that makes your own logs readable.

#### A debugging kit

- A **sample event file** per rule, so you can pipe one into the script by hand and read the exit code.
- A **log in the data directory**, written only when an environment variable asks for it, with the event, the decision and the reason.
- **`claude plugin validate`** after every edit, and `--strict` in CI.
- **Start with `--plugin-dir`** on a clean directory to rule out duplicates.
- **`/reload-plugins`** after every change in a running session.

#### Common mistakes

- **Starting in the middle** of the chain.
- **Testing in the project the plugin was converted from.**
- **Forgetting to reload.**
- **Reading a warning as an error, or the reverse.**
- **Blaming the model** for a hook that never matched.
- **Missing executable bits** after copying or packaging.
- **Debug output on success**, which bloats context.

#### A worked scenario

Lena's guard hook "does not block force pushes" in her team's project. She walks the chain. The marketplace is added, the plugin is installed, and the listing says enabled at user scope. In the panel's Errors tab: nothing. `validate` passes. She pipes a sample force-push event into the script by hand and gets exit 0 and no message, so the logic is wrong, not the plumbing: her pattern required the flag after the branch name, and the real command put it before. She fixes the function, adds the real command as a test row, reloads, and the push is blocked with the lease advice. Later a colleague reports the hook "crashing": they get exit 127. The script's first line named an interpreter they do not have installed. She switches it to the portable form, adds the note to the README and the problem is gone.
