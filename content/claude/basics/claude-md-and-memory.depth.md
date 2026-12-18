## Instruction files are part of the prompt

Everything loaded from memory files becomes part of the system context on **every request** in the session. That has three consequences. Size matters: 2,000 words of instructions is paid for each turn (prompt caching softens the cost but not the attention dilution). Stability matters: the memory files are early in the prompt, so editing them mid-session invalidates cached prefixes. And wording matters: instructions are read by a model, so concrete, positive, checkable statements work better than abstract or negated ones. "Use `make check` to verify" is followed more reliably than "do not forget to test".

## Authoring guidelines

Write instructions the way you would write a runbook. State the command, the expected result and the exception. Prefer short sections with headings. Give each rule a reason when the reason is not obvious, since a rule with a reason generalises better ("never edit `generated/`: it is overwritten by `make gen`"). Remove duplicates and anything the code already makes obvious. Test instructions by observing behaviour: if Claude ignores a line, make it more specific, move it closer to where it applies (a path-scoped rule), or enforce it mechanically (a hook, a linter, a test).

## Memory versus context versus files

Three storage layers serve different lifetimes. The **conversation** lasts one session and is lossy under compaction. **Memory files** (CLAUDE.md, rules, auto memory) last across sessions and are loaded automatically. **Project files** (plans, notes, docs) last as long as the repository and are read on demand. A robust workflow decides which layer a fact belongs to: a decision made today that matters tomorrow goes in a file; a team convention goes in CLAUDE.md; a transient hypothesis stays in the chat.

## Scale: monorepos and many teams

In a monorepo, a single root file cannot describe every area. Use subdirectory CLAUDE.md files (loaded on demand), path-scoped rules, and `claudeMdExcludes` to skip irrelevant ancestors. Organisations add a managed CLAUDE.md for policy (security rules, compliance notes) that individuals cannot exclude. Governance matters: treat instruction files as code, with owners and review, because a bad line affects every developer's sessions. `/doctor prompt-audit` style checks and periodic pruning prevent decay.

## Auto memory design

Auto memory is a small knowledge base maintained by the agent: typed entries, an index loaded at start, and individual files read when relevant. Good practice in such systems: store only facts that are non-obvious and durable; record the reason along with the fact; convert relative dates to absolute ones; avoid storing what the code or git history already records; and expire or correct entries that turn out wrong. The main failure modes are stale memories asserted as present fact, and sensitive details saved without the user's expectation, which is why the files are plain text you can inspect and edit.

## Decisions and trade-offs

Everything you add to memory buys consistency and costs context. A tight CLAUDE.md of commands and hard rules has the best return; long prose has the worst. Imports reduce duplication but not size. Path-scoped rules cut the always-on cost but need their globs kept in step with the tree. Personal versus shared placement is a trade between convenience and team consistency: personal files are quick to change but invisible to others.

## How it fails

Instruction files fail by bloat (important lines lost), by staleness (the build command changed), by conflict (levels disagree), by vagueness (nothing checkable), and by false authority (treating guidance as enforcement). Imports fail silently when a path is wrong; a literal `@missing.md` stays in the text. Path rules fail when globs do not match the real layout. Auto memory fails when an old note contradicts the present code.

## In production

Teams commit `CLAUDE.md` and `.claude/rules/` with ownership in CODEOWNERS, keep personal files out of Git, and run a lightweight review when instructions change. They link the same commands used in CI so that humans, agents and pipelines agree. They revisit the files when a recurring mistake appears or after major refactors, and keep a short "how to verify" section that doubles as onboarding documentation.

## Interview angles

- "How do you give a coding agent persistent project knowledge?" A short CLAUDE.md of commands and conventions, imports for existing docs, path-scoped rules, and files for plans and decisions.
- "Do nested CLAUDE.md files override their parents?" No; they are concatenated, broadest first, so the nearest is read last. Avoid contradictions.
- "What is the cost of a long instruction file?" Tokens and diluted attention on every turn, plus cache invalidation when edited mid-session.
- "CLAUDE.md or a hook for a must-never rule?" A hook or permission rule, because the harness enforces it; CLAUDE.md is guidance.
- "What is auto memory and where does it live?" Notes the agent saves across sessions, per repository, stored under the user's `.claude/projects` directory outside the repo.
