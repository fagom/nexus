## Threat model for a coding agent

An agent with shell access combines three things security people treat carefully: **access to private data** (your source, credentials in the environment), **exposure to untrusted content** (web pages, issues, dependency code, logs) and **the ability to act externally** (network, pushes, messages). When all three are present, a successful prompt injection can read secrets and send them out. Permission design aims to break that triangle: remove one leg by denying secret reads, by blocking network or requiring approval for it, or by not letting the agent read untrusted content in a privileged session. Rules, sandboxes and approvals are all ways of breaking the triangle at different points.

## Why command matching is not a boundary

Pattern matching on shell strings is inherently porous. Commands can be composed (`a && b`, `a | b`, command substitution), indirected (`sh -c`, `env`, `xargs`), obfuscated (variables, quoting, encodings) or dispatched through a runtime (`python -c "..."`, `npm run x`, a Makefile target). Claude Code parses compound commands and checks each part, but an allow rule for an interpreter or a build tool effectively grants whatever that tool can do. Safe practice: allow narrow, read-only, well-understood commands; treat anything that runs arbitrary code (interpreters, package scripts, installers) as needing a prompt or a sandbox; and enforce real boundaries at the OS level with containers, restricted users, filesystem permissions and network policy.

## Sandboxing

A sandbox confines what a process can touch regardless of what it tries. For agents this usually means a filesystem restricted to the working directory, no or filtered network access, and dropped privileges. Claude Code can run commands in a sandbox and, when it does, can auto-allow them because their blast radius is limited; running the whole agent in a container or a disposable virtual machine is the stronger version and is the recommended place for permissive modes. The lab sandbox you are using now follows the same philosophy: no network, a read-only root, a small writable temporary area, an unprivileged user and dropped capabilities.

## Policy at organisation scale

Large teams need defaults individuals cannot weaken. Managed settings sit above all other sources, so they can set deny rules, restrict which rules users may add, disable bypass and auto modes, fix the model and set a managed CLAUDE.md. Auditing complements prevention: hooks and telemetry can record tool calls, and version control records the resulting changes. A good rollout starts permissive in a pilot with logging, learns which commands people need, converts that into an allow list, and tightens the deny list for known risks.

## Evaluating permission classifiers

A classifier-based mode trades prompts for a probabilistic judgement, with two error types: blocking safe actions (annoying) and allowing unsafe ones (dangerous). The second matters more, so evaluate such a mode against a set of adversarial and benign actions drawn from your own work before relying on it, and keep deterministic rules (deny lists, sandboxing) underneath it. The evals module in this track applies the same thinking to any model-judged behaviour.

## Decisions and trade-offs

Every prompt you remove is a decision you delegate, and every prompt you keep is attention you spend. Allowing read-only and test commands removes most of the noise at almost no risk. Allowing edits is reasonable under version control. Allowing arbitrary shell, network or pushes needs a containment story. Deny rules are cheap and absolute, so be generous with them for secrets and destructive operations. The cost of over-restriction is friction that drives people to bypass modes, which is worse than a thoughtful middle.

## How it fails

Permission setups fail through **approval fatigue** (people click yes), **over-broad allows** (`Bash(npm*)`, `Bash(python *)`) that grant far more than intended, **missing denies** for secrets, **drift** (rules accumulated from prompts and never reviewed), and **environment leakage** (credentials in the shell that the agent inherits). They also fail through false confidence: assuming a pattern rule stops an attacker, or that a prompt-injection attempt would be obvious in the transcript.

## In production

Teams keep a shared `.claude/settings.json` reviewed like code, personal rules in the local file, managed settings for non-negotiables, and separate configurations for interactive use and CI. They run agents with scoped credentials in containers, disable bypass mode, and require review on every merge. They revisit rules periodically, remove stale allows, and treat a surprising prompt as a signal to investigate, not to click through.

## Interview angles

- "How does a coding agent decide whether to run a command?" A permission system: a mode sets the baseline, and allow, ask and deny rules refine it, evaluated deny first, then ask, then allow, first match wins.
- "Why is deny checked first?" So that no later, more specific allow can override a prohibition; it makes the policy easy to reason about.
- "What is the difference between `Bash(ls *)` and `Bash(ls*)`?" The first requires a word boundary and matches `ls` and `ls -la`; the second also matches `lsof`.
- "Are command-pattern rules a security control?" Only a convenience; real containment needs sandboxing, least privilege and network policy.
- "How would you run an agent unattended?" A non-prompting mode with a narrow allow list, a sandbox or container, scoped credentials, a budget and a turn limit, and human review before merge.
