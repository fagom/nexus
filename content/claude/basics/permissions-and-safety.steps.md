## 1
### Modes: how much to ask

An agent that can run shell commands and edit files is powerful, and exactly as dangerous as that sounds. The safety question is not "can I trust the model?" (it is usually sensible and sometimes wrong, like any colleague) but "**what happens when it is wrong or when it has been misled**?" Claude Code answers with a permission system: before it does something that matters, it checks whether you have said it may. This lesson is about how that check works, so you can tune it to be safe without being annoying.

The default is to **ask**. Reading files is allowed, but edits, shell commands and network requests prompt you with exactly what Claude wants to do. You answer yes or no, and a no goes back to the model as a result so it can try something else (the loop lesson). That is safe and, after the fiftieth prompt of the day, tiring, which is when people start clicking yes without reading. The goal of the rest of the system is to let you **pre-decide the boring cases** so that the prompts that remain are the ones worth reading. The first diagram node is you; the second is your rules.

#### Permission modes

A mode is a standing policy for the session. The ones documented, with the names you use in settings and, for the flag, as listed by `claude --help`:

| Mode | What it does |
|---|---|
| `default` (shown as **Manual** in the CLI) | prompts before most edits, shell commands and network requests |
| `acceptEdits` | accepts file edits and common filesystem commands (`mkdir`, `touch`, `mv`, `cp`) in the working directory or added directories |
| `plan` | Claude reads and explores, for agreeing an approach before changes |
| `auto` | a background classifier checks actions instead of prompting you |
| `dontAsk` | anything that would prompt is **denied automatically** |
| `bypassPermissions` | skips permission prompts |

Choose one at launch with `claude --permission-mode <mode>` (the flag accepts `acceptEdits`, `auto`, `bypassPermissions`, `manual`, `dontAsk` and `plan`), or set a default in settings with `permissions.defaultMode`. Some details worth knowing:

- `acceptEdits` is a good fit when you are watching a task and the working directory is under version control. Edits are easy to review in `git diff` and to undo, so approving each one adds little safety. Shell commands and network calls still prompt.
- `dontAsk` is for **unattended runs**: where nobody can answer a prompt, the safe behaviour is to refuse, and Claude can only do what your allow rules permit. It is the natural mode for CI.
- `bypassPermissions` removes the safety net. The CLI itself says it is recommended only for sandboxes with no internet access, and there is a separate flag, `--allow-dangerously-skip-permissions`, that merely makes the option *available*. Settings can disable it altogether (`permissions.disableBypassPermissionsMode`). Do not use it on a machine with credentials and a network.
- A setting such as `permissions.defaultMode` set to `auto` or `bypassPermissions` does not take effect when it comes from a *project* or *local* settings file. A repository you cloned cannot quietly turn off your protections.

The third lab task, `mode_decision`, encodes the table for four of the modes: reads are always allowed; `default` asks for everything else; `acceptEdits` allows edits and filesystem commands **inside the working directory** and asks otherwise; `dontAsk` turns every would-be prompt into a denial; `bypassPermissions` allows all. Write it and check that an edit *outside* the working directory still asks under `acceptEdits`.

#### What a prompt really protects

Think about what can go wrong: **destructive commands** (`rm -rf`, `git reset --hard`, dropping a table), **leaks** (sending `.env` or a key to a URL), **unwanted side effects** (pushing, deploying, sending messages), and **prompt injection** (a web page telling the model to do any of the above). A permission prompt puts a human at the point of effect. A rule or a mode pre-decides it. A sandbox limits the damage if both fail. Good setups use all three.

**Try it.** In the lab, list for each mode which of the five action kinds (read, edit, filesystem command, shell, network) is allowed. Notice that no mode except bypass allows network access without a rule.

## 2
### Rules: Tool and Tool(specifier)

Modes are blunt. You want finer control: allow `npm run test` but not `npm publish`; allow reading code but never `.env`; allow fetching one documentation site. **Rules** do that. They live in settings under `permissions`, in three lists: `allow`, `ask` and `deny`.

```text
{
  "permissions": {
    "allow": ["Bash(npm run *)", "Bash(git commit *)"],
    "deny":  ["Bash(git push *)"]
  }
}
```

The second diagram node is the rule syntax.

#### The syntax

A rule is a **tool name** or a **tool name with a specifier** in parentheses:

- `Bash` (or `Bash(*)`) matches every use of the Bash tool. Likewise `Read`, `WebFetch`, `Edit`.
- `Bash(npm run build)` matches exactly that command.
- `Bash(npm run *)` and `Bash(git commit *)` use a **wildcard**: a star matches any characters, and it can appear anywhere.
- `Read(./.env)` matches reading `.env` in the current directory.
- `WebFetch(domain:example.com)` matches fetches to that domain.
- `mcp__puppeteer__*` matches every tool from the MCP server named `puppeteer`. (MCP tools are named `mcp__<server>__<tool>`.)

The most instructive detail in the documentation is about the space before the star:

- `Bash(ls *)` matches `ls` and `ls -la`, **but not `lsof`**.
- `Bash(ls*)` matches `ls`, `ls -la` and also `lsof`.

A space before the star means "this word, then anything", so the star starts at a word boundary. Without the space, the star can extend the word itself. That tiny difference is how an allow rule meant for one command accidentally covers another, so **put the star after a space** when you mean "this command with any arguments". The first lab task, `rule_matches`, implements all of this. The solution turns the specifier into a regular expression, escaping everything except the star, and treats a trailing ` *` as an optional ` .*` so that the bare command still matches. The check includes `ls` against `lsof` and `./.env` against `./.env.local`, so you cannot pass by being too generous.

#### Shell commands are tricky

Matching shell commands is a hard problem: a command can chain others with `&&`, `;` or pipes, be wrapped in `sh -c`, use variables, or hide arguments. Claude Code does understand compound commands to some degree, but you should treat command patterns as **convenience, not a security boundary**. A rule like `Bash(git commit *)` is fine for reducing prompts. It is not the way to stop a hostile prompt from exfiltrating data; for that, use deny rules on sensitive files, restrict the network, and run untrusted work in a sandbox or container.

#### Where rules live

Rules can be written in any settings file, and **lists merge** across files, so rules from your user settings, the project and local files all apply together:

- `~/.claude/settings.json` for you, everywhere.
- `.claude/settings.json` for the team, committed.
- `.claude/settings.local.json` for you in this project, not committed.
- managed settings for an organisation.

`/permissions` shows the rules in force and which file each came from, and when Claude asks you for permission you can usually choose to remember the answer as a rule, so the file grows from real use. A habit that works: let rules accumulate from prompts for a week, then review and tidy them.

Other related settings you may meet: `permissions.additionalDirectories` (extra directories treated as the working area), `permissions.blockReadsOutsideWorkingDirectories` and `blockWritesOutsideWorkingDirectories`, and `permissions.denyInsteadOfPrompting` (deny calls that would prompt). Settings are covered fully in the automation module.

#### Good rules to start with

- **Allow:** the project's test, lint and build commands (`Bash(npm run test)`, `Bash(pytest *)`), `git status`, `git diff` and `git log`.
- **Ask:** `git push`, package installs, anything that talks to production.
- **Deny:** `Read(./.env)` and other secret files, `Bash(rm -rf *)`, destructive cloud commands, and `git push --force`.

**Try it.** Write `rule_matches` and add your own test cases for the commands you run daily. Which of your allow rules would also match something you did not intend?

## 3
### Order: deny, then ask, then allow

You now have three lists. What happens when a call matches rules in more than one? The documentation is precise, and the answer is the most important sentence of this lesson:

> Rules are evaluated in order: **deny, then ask, then allow**. The first match decides, and specificity does not change the order.

The third diagram node shows the order. It means a broad **deny beats a narrower allow**. If you deny `Bash(aws *)` and allow `Bash(aws s3 ls)`, the allow never applies, because the deny matches first. It also means that adding an `ask` rule for `git push` correctly overrides an allow of `Bash(git *)`, which is what you want: a wide allow with exceptions carved out by `ask` or `deny`.

This design is deliberately conservative, and it makes rule sets **easy to reason about**: to know whether something can run, look at the deny list first, then ask, then allow. There is no clever "most specific rule wins" to puzzle over, and a deny can never be undone by a later, more specific allow.

The second lab task, `decide`, is this logic. Look at how short the solution is: a loop over `("deny", "ask", "allow")` and the first list that has a match returns its name. If nothing matches, the answer is a **fallback**, by default `ask`, since the default mode prompts for things nobody has pre-decided. The check includes the cases that matter: `git push` matches both an allow (`Bash(git *)`) and an ask, and must come back `ask`; reading `./.env` matches an allow (`Read`) and a deny, and must come back `deny`.

#### Putting modes and rules together

Rules and modes combine: a mode sets the baseline, and rules refine it. Examples:

- **Interactive day-to-day:** `acceptEdits`, plus allow rules for test and lint commands, plus deny rules for secrets. Only unusual commands prompt.
- **A code review bot in CI:** `dontAsk`, allow `Read`, `Grep` and `Bash(git diff *)`, deny everything else. It can read and comment, and nothing else.
- **A migration run you watch closely:** default mode, so every command prompts, in a throwaway branch or worktree.

#### Beyond rules: defence in depth

Rules reduce prompts and block known-bad actions. For real containment add layers:

1. **Version control.** Work on a branch; everything Claude edits is reviewable and revertible. (The Git track is your safety net.)
2. **Least privilege credentials.** Do not run an agent in a shell that holds production keys. Use scoped, short-lived tokens.
3. **A sandbox or container**, especially for untrusted code or when using a permissive mode. Claude Code has sandbox settings (for example `sandbox.autoAllowBashIfSandboxed`) that let commands run without prompts when they are confined.
4. **Network restrictions**, so that even a hijacked agent cannot send data anywhere.
5. **Hooks** (next module) that run your own checks before or after a tool call: block a command, log everything.
6. **Review.** Read the diff and the command prompts. No setting replaces this.

#### Auto mode, in one paragraph

`auto` replaces most prompts with a **classifier** that checks each action in the background and blocks what looks unsafe. It reduces interruptions without handing over everything, and teams use it where they trust the setup but do not want to approve every command. It is still a probabilistic check, so keep deny rules and sandboxing in place. Organisations can disable it (`permissions.disableAutoMode`). Learn the three basics (modes, rules, order) before relying on it.

#### Managed settings: policy for organisations

Organisations can deploy **managed settings** that take precedence over everything else: a deny list nobody can override, `allowManagedPermissionRulesOnly` to ignore users' own allow rules, disabled bypass mode, and a managed `CLAUDE.md`. For a team lead this is how a policy becomes real: set once, applied to every developer's machine.

#### Common mistakes

- **Approving prompts without reading them**, which defeats the system.
- **Using `bypassPermissions`** on a normal workstation.
- **An allow rule with no space before the star** (`Bash(npm*)`) that covers more than intended.
- **Relying on a command pattern as a security boundary.**
- **Forgetting that lists merge**, so a rule in a user file you forgot still applies.
- **Writing a narrow allow under a broad deny** and expecting it to win.
- **Committing personal rules** to the shared file; use the local file.
- **No deny rule for secrets**, such as `.env` and key files.

**Try it.** Write `decide` and then try to find a rule set where an allow can ever beat a deny. You cannot, and that is the design.

#### A worked scenario: setting up a team project

Asha is setting up Claude Code for her five-person team. She commits `.claude/settings.json`:

```text
{
  "permissions": {
    "defaultMode": "acceptEdits",
    "allow": ["Bash(npm run test)", "Bash(npm run lint)", "Bash(git status)", "Bash(git diff *)"],
    "ask":   ["Bash(git push *)", "Bash(npm install *)"],
    "deny":  ["Read(./.env)", "Read(./secrets/**)", "Bash(rm -rf *)"]
  }
}
```

Reading each list with the order in mind: tests, lint and read-only git run without asking; pushes and installs always ask, even though someone might add a broad `Bash(git *)` allow later (ask is checked before allow); the secrets and the recursive delete are refused outright. `acceptEdits` means file edits inside the repo flow without prompts, and the team's habit is to review `git diff` before committing. Bob wants a personal allow rule for his formatter; he puts it in `.claude/settings.local.json`, which stays out of the repository. The CI job uses a separate settings file with `dontAsk` and a narrow allow list. Nobody had to click through fifty prompts, and nothing dangerous can run silently.

#### Questions people ask at this point

**Does a deny rule stop Claude from knowing a file's contents?** It stops Claude Code's Read tool from opening it. If the content reaches the context another way (pasted, or via a shell command your rules allow), the rule does not help, so deny the routes you do not want.

**Can a project's settings loosen my security?** Not for the dangerous modes: `auto` and `bypassPermissions` set as a default in project or local files do not take effect, as noted above.

**What does "ask" do in print mode?** There is nobody to ask, so the call is denied unless a rule allows it (or you use a permission prompt tool in an SDK host).

**Is it safe to allow `Bash(npm run *)`?** Only as safe as your package scripts, since `npm run anything` runs whatever the scripts say. Allow the specific scripts you trust.

**Where do I see why something was denied?** `/permissions` lists rules and their sources, and the denial itself is shown in the session.
