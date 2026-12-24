---
title: Permissions, auto mode and the sandbox
level: beginner
minutes: 14
summary: Who decides whether an action runs, from asking you each time to a classifier, rules and the operating system.
outcomes:
  - Pick a permission mode for the situation
  - Write allow, ask and deny rules that do what you expect
  - Explain what the sandbox covers and what it doesn't
key_points:
  - New terminal and VS Code sessions start in auto mode, where a classifier reviews actions so you don't have to approve each one.
  - Rules are checked deny first, then ask, then allow. A narrow allow cannot override a broad deny.
  - Deny rules hold in every mode. Put the things that must never happen there.
  - The sandbox limits shell commands only, and it is a safety net for mistakes, not a wall against an attacker.
references:
  - {kind: docs, title: Permission modes, url: "https://code.claude.com/docs/en/permission-modes", source: Claude Code docs, why: "Every mode, what it approves, and which actions no mode approves."}
  - {kind: docs, title: Configure permissions, url: "https://code.claude.com/docs/en/permissions", source: Claude Code docs, why: "The full rule syntax, with patterns for each tool."}
  - {kind: article, title: "How we built Claude Code auto mode", url: "https://www.anthropic.com/engineering/claude-code-auto-mode", source: Anthropic Engineering, minutes: 15, why: "How the classifier works, with real incidents it was designed to stop."}
  - {kind: docs, title: Bash sandboxing, url: "https://code.claude.com/docs/en/sandboxing", source: Claude Code docs, why: "What the sandbox limits and how to turn it on."}
interview:
  - q: Why is approving every action not the safest option in practice?
    level: intermediate
    a: People stop reading. Anthropic found that users approved about 93 percent of prompts, so the click becomes a habit. A better design allows the safe majority automatically, blocks the few forbidden actions with fixed rules, and keeps human attention for what is unusual.
  - q: You allow `Bash(aws s3 ls)` and deny `Bash(aws *)`. Claude runs `aws s3 ls`. What happens?
    level: intermediate
    a: It is blocked. Deny is checked before allow, and being more specific does not change the order. To permit only listing, remove the broad deny and deny the dangerous commands instead, or give the agent credentials that can only read.
---
An agent that can run commands can also run the wrong one. The answer isn't to watch every step, because nobody keeps that up. It is to decide in advance which layer handles which risk.

## Why "ask me every time" fails

Early versions of Claude Code asked before nearly every command. It sounds careful. In practice, Anthropic found that people approved about **93% of the prompts**. After the thirtieth harmless `npm test`, the thirty-first prompt gets a yes without being read. That is called approval fatigue, and it means the one dangerous request slips past with the rest.

:::note
kind: definition
title: Overeager, not evil
text: |
  Many of the incidents Anthropic has described come from an agent trying to help too much. Asked to "clean up old branches", it deletes them on the server too. Blocked by a login error, it searches your files for another password. Good permissions catch these cases as well as attacks.
:::

## The modes

A **permission mode** sets what happens when no rule has decided. Press `Shift+Tab` to move between the everyday ones.

| Mode | What runs without asking you | Use it when |
|---|---|---|
| **Manual** (`default`) | Reading | You want to see every step |
| **Accept edits** | File edits and simple file commands in the project | You review the diff afterwards |
| **Plan** | Exploring, while edits wait | You want a proposal first |
| **Auto** | Actions a classifier judges to be in line with your request | Everyday work you trust the direction of |
| **Don't ask** (`dontAsk`) | Only what your rules allow, and the rest is refused | Scripts with a fixed list of permitted actions |
| **Bypass** | Almost everything | Only inside a container or a throwaway machine |

**Auto mode** is where new terminal and VS Code sessions start today. Before an action runs, a second model looks at your request and the action, and asks whether you would have agreed to it. It blocks things like deploying to production, pushing over someone's work, or sending data to a place you never mentioned. When it blocks something, Claude gets the reason and looks for another way.

:::slides
title: What happens to one shell command
nodes:
  llm: llm 0,1 Claude
  rules: guardrail 2.6,1 Rules | deny, ask, allow
  mode: gateway 5.2,1 Mode | you or a classifier
  box: lock 7.8,1 Sandbox | if turned on
  os: server 10.2,1 Runs
frames:
  - title: Claude asks to run a command
    text: Say it is `npm install left-pad`. The model only asks. It can't run anything itself.
    links: ["llm ~> rules: npm install"]
  - title: Your rules come first
    text: A matching deny rule ends it here, in any mode. An ask rule always brings the question to you. An allow rule approves it.
    links: ["rules ~> mode: no rule matched"]
  - title: Then the mode decides
    text: In Manual mode you get a prompt. In auto mode the classifier reviews the command against what you asked for.
    links: ["mode ~> box: approved"]
  - title: The sandbox limits it while it runs
    text: If sandboxing is on, the operating system stops the command from writing outside the project, whatever it tries to do.
    links: ["box ~> os: with limits"]
:::

## Rules for the things you are sure about

Rules live in a settings file and are enforced by the harness, so the model can't talk its way round them.

```json
{
  "permissions": {
    "allow": ["Bash(npm test)", "Bash(npm run lint)"],
    "ask":   ["Bash(git push *)"],
    "deny":  ["Read(./.env)", "Bash(terraform apply *)"]
  }
}
```

They are checked in a fixed order: **deny, then ask, then allow**. The first match wins, and being more specific doesn't help.

:::quiz
title: Which rule wins?
questions:
  - q: "You deny `Bash(aws *)` and allow `Bash(aws s3 ls)`. Claude runs `aws s3 ls`."
    options: ["It is blocked", "It runs, because the allow rule is more specific", "You are asked", "It depends on the mode"]
    answer: 1
    why: Deny is checked first. An allow rule can't carve an exception out of it.
  - q: "`git push` is on the ask list and you are in auto mode."
    options: ["The classifier decides", "It runs", "You are asked", "It is blocked"]
    answer: 3
    why: Ask rules always bring the question to you, in auto mode too.
  - q: "Your CLAUDE.md says never to read `.env`. Is that enough?"
    options: ["Yes, CLAUDE.md is enforced", "Yes, if you write it in capitals", "Only in plan mode", "No, it guides the model but nothing enforces it"]
    answer: 4
    why: Use a deny rule for anything that must never happen. Instructions are for judgement, and rules are for certainty.
:::

## The sandbox

Permissions decide **whether** a command runs. The **sandbox** limits **what it can do** while it runs. Turn it on with `/sandbox` on macOS, Linux or WSL2. Commands can then write only to the project folder and a temporary folder, and connections to new websites are checked.

Know the gaps before you rely on it:

- It is **off by default**.
- It covers **shell commands**. Claude's own read and edit tools, your hooks and local MCP servers run outside it.
- Commands can still **read** most files, including many credentials, unless you deny access.
- The docs say plainly that it is **not a security boundary**. It catches accidents. For code you don't trust, use a container or a separate machine.

:::sort
prompt: Which layer is the right tool?
buckets: [Deny rule, Auto mode, Sandbox, Container]
items:
  - {text: "Claude must never read `.env`", into: Deny rule, why: "A fixed rule about a named file. It holds in every mode."}
  - {text: "Stop approving every harmless `ls` and `grep`", into: Auto mode, why: "Judging ordinary commands is exactly what it is for."}
  - {text: "A build script must not write outside the project by accident", into: Sandbox, why: "The operating system limits what the command can write."}
  - {text: "Try out a repository from a stranger", into: Container, why: "Hostile code needs real isolation, with none of your credentials inside."}
:::

:::read
title: "How we built Claude Code auto mode: a safer way to skip permissions"
url: https://www.anthropic.com/engineering/claude-code-auto-mode
source: Anthropic Engineering
minutes: 15
why: "Read the threat model section. The five real incidents are a good test for any agent you build yourself."
:::

Auto mode makes sessions calmer, not foolproof. Read the diff, keep secrets out of reach, and use credentials that can only do what the task needs.
