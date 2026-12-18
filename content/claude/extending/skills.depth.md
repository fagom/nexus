## Context economics

An agent's context window is a budget, and every always-loaded instruction spends it on every turn. Skills turn a fixed cost into a pay-per-use cost: a short description is always present, and the body arrives only when the task needs it. The same pattern appears across agent design as **progressive disclosure**: metadata first, instructions second, reference material third, executable code last. It is why one project can carry fifty procedures without making each conversation slow and expensive. The cost of a skill is therefore dominated by the size of its description and by how often it is invoked, so measure both: a skill invoked rarely but described at length is a bad deal, while a skill invoked daily can afford a rich body.

## Writing descriptions that route correctly

Routing a task to a skill is a classification problem the model solves from your text. Treat the description as the label definition. Good descriptions state the **action** ("review a migration"), the **trigger words** users say, the **boundaries** ("not for data fixes") and, if needed, the **negative space**, such as "do not use for read-only questions". Test routing by writing five or six realistic prompts and checking which skill loads; the evals module of this track turns that into an automated check, and the plugins track does the same for plugin skills. When two skills confuse the router, merge them, or make the descriptions mutually exclusive, rather than adding more words.

## Skills are code you install

A skill can pre-approve tools, run shell commands during expansion, bundle scripts and carry hooks. That makes a third-party skill a supply-chain input. Review it as you would a package: read the body and the scripts, check `allowed-tools` for broad grants, and look for dynamic-context commands that fetch from the network. Organisations can restrict this with managed settings (for example ignoring `allowed-tools` from project and personal skills) and by limiting where plugins may be installed. Prefer skills from sources you can read and pin to a version.

## Versioning and sharing

A project skill is versioned with the repository, so changes go through review and everyone gets the same behaviour on the same commit. Personal skills drift between machines and are best kept in a dotfiles repository. Cross-repository sharing belongs in a plugin, which adds a version, an install command and namespacing (`/plugin:skill`) so two teams' skills do not collide. A good lifecycle is: prototype as a personal skill, promote to a project skill when a teammate wants it, and move to a plugin when more than one repository needs it.

## Decisions and trade-offs

Each skill trades convenience for context and control. A rich body gives better results but dilutes attention once loaded; a thin body relies on the model improvising. Letting Claude auto-invoke removes friction but gives up control over timing, so side-effecting skills should be user-invoked only. Pre-approving tools removes prompts but widens what the skill can do unattended. Forking context protects the main conversation but loses the shared history the task might need.

## How it fails

Skills fail by never triggering (a vague or too-narrow description), triggering wrongly (overlap), silent misconfiguration (front matter off line one, a misspelled field, a wrong folder), stale instructions (the procedure changed and the skill did not), and over-grant (broad `allowed-tools`). They also fail when the body is long and the essential step falls beyond the part re-attached after compaction.

## In production

Teams keep a small, curated set of project skills for their real rituals (release, migration review, incident write-up), assign owners, review changes in pull requests and delete skills nobody uses. They mark side-effecting skills `disable-model-invocation`, keep bodies short with detail in reference files, and pin plugin skills to versions. They add a routing eval for the descriptions and a quick manual test whenever a skill changes.

## Interview angles

- "How do you give an agent specialised procedures without bloating its context?" Skills: short descriptions always loaded, bodies on demand, references on demand.
- "How does the agent decide to use a skill?" From its description; so the description must state when to use it, with the main trigger first.
- "How do you stop an agent running a deploy skill by itself?" `disable-model-invocation: true`, so only an explicit `/name` starts it.
- "What does `allowed-tools` do and what are its limits?" Pre-approves the listed tools while the skill runs, clears afterwards, and does not override managed policy or classifier blocks.
- "Skill, hook or CLAUDE.md?" Hook for must-always, CLAUDE.md for short always-known rules, skill for on-demand procedures.
