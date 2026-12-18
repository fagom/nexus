## Delegation as an architectural pattern

Subagents trade tokens and latency for isolation. Each delegation costs a fresh context, a prompt and a summary round trip, and buys protection of the main context from bulk reading, a narrower toolset and an independent viewpoint. Delegate when the work is read-heavy, parallelisable or benefits from independence, and keep small, tightly coupled edits in the main session. A plugin that ships many agents multiplies the description cost every turn, so ship the few that earn their keep.

## The trust boundary

Plugin agents are the clearest example of why plugins are constrained. A plugin is third-party code installed with one command. The ignored fields mark the line between what an author may do (instructions, tool restrictions) and what only the user or project owner may do (grant permissions, start processes). This is the same reasoning as a browser extension's permission manifest: capability requests are visible and mediated, not self-granted. Reviewers of a plugin should read its agents' tool lists, its hooks and its servers together, because the combination defines its reach.

## Least privilege in practice

A tool list is easy to write and easy to forget. Start every agent with the smallest list that lets it do the job, run it on a real task, and widen only on evidence. Pay attention to shell access: a shell can read, write and reach the network, so an agent with it is effectively unrestricted unless something else constrains commands. Pair a shell-capable agent with a guard hook. Keep reviewers read-only, so their output is a report and not a change.

## Writing agent prompts

An agent prompt is a self-contained brief. State the role, the inputs the caller will provide, the output format the caller needs (a short list, severity-ordered, with file and line) and the boundaries (what to ignore, what never to do). Request a concise final message, since the caller sees only that. Avoid referring to the conversation, which the agent cannot see. Test by running the agent on a cold start with only its own prompt and a realistic task.

## Observing delegation

Whether an agent is used is an empirical question. Run realistic tasks with the plugin enabled and note when the main session delegates, to whom and with what prompt. If an agent is never chosen, its description is the first suspect; if it is chosen too often, narrow the description or drop the proactive wording. Read the prompt the main session wrote for the agent: a thin handoff yields thin work, which suggests the agent's description should say what input it expects. Keep a small set of tasks and rerun it after each change to an agent or its neighbours.

## Output contracts

The main session consumes the agent's final message and nothing else. Specify its shape in the body: a short list, ordered by severity, each item with a location and a one-line reason, and an explicit line saying when nothing was found. A reviewer that returns "looks good" for everything and one that returns an essay are both failures of the output contract, not of the model.

## Decisions and trade-offs

One generalist agent or several specialists: specialists route better and cost more descriptions. Proactive delegation ("use proactively") versus on-request: automatic use catches more but can surprise users, so reserve it for low-risk, high-value agents such as reviewers. Plugin agent versus project agent: portability versus the ability to use the restricted fields.

## How it fails

Agents fail by never being chosen (weak description), being chosen at the wrong time (broad description), doing too much (extra tools), doing too little (missing tool names), depending on an ignored field, or returning a long transcript instead of a summary because the prompt did not ask for one. In conversions, behaviour changes silently when an ignored field was doing real work.

## In production

Teams keep agents few and focused, restrict tools per agent, lint front matter in CI, keep project-specific agents in the project, measure whether delegation happens when expected, and review plugin agents as they would any code that acts on their behalf.

## Interview angles

- "What can a plugin agent not do?" Set its own permission mode, hooks, MCP servers or initial prompt; those fields are ignored.
- "Why restrict an agent's tools?" Least privilege and predictability; a reviewer that can edit may fix instead of report.
- "How does the main session choose an agent?" By matching the task to the agent's description.
- "What does a subagent not know?" The main conversation; it sees only its prompt and what it is handed.
- "When would you not use a subagent?" For small, coupled edits where isolation costs more than it saves.
