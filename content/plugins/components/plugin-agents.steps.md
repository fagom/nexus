## 1
### An agent file and what it is for

A subagent is a specialist the main session can hand a task to: it runs in its own context window with its own instructions and, optionally, a restricted set of tools, and returns a summary. Plugins can ship them. An agent is a Markdown file in `agents/`, with front matter and a body that is its system prompt. The first diagram node is that file.

```text
---
name: reviewer
description: Independent code reviewer. Use proactively after code changes.
tools: Read, Grep
---
You review code and report real problems. You never edit files.
```

In a plugin named `deploy-tools` it appears as `deploy-tools:reviewer`. Two parts of the front matter do the work:

- **`description`** is what the main session reads to decide when to delegate, exactly as with skills. "Use proactively after code changes" invites automatic delegation; a vague description means the agent is never chosen. The same context-cost rule applies: it is in context every turn.
- **`tools`** lists what the agent may call. Leave it out and the agent inherits the session's tools; give a list and it is limited to that list.

The body is a prompt, and the agent starts with **no memory of the conversation**. It sees only what the main session passes it, so write the body to stand alone: say what the agent is for, what a good result looks like and what it must not do.

#### Why delegate at all

Three reasons. **Context hygiene**: a research or review task reads a lot of files, and doing it in a subagent keeps that reading out of the main conversation, which receives only the summary. **Specialisation**: a focused prompt with few tools behaves more predictably than a general session. **Independence**: a reviewer that did not write the code has no stake in defending it.

The first lab task is `parse_frontmatter` for agent files, which differs from the skills one in a small way: the `tools` field may be written as a comma-separated list without brackets, which is how agent files usually write it, so the parser has to turn that into a list.

**Try it.** Name three tasks you would delegate to a subagent, and for each say which tools it needs and which it must not have.

## 2
### The fields a plugin agent ignores

Four front matter fields work in a project agent but are **ignored** when the agent comes from a plugin: `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`. The second diagram node is the filter that drops them.

The reason is trust. Installing a plugin is a decision to add its skills and agents. It should not also be a decision to let one of its agents run with bypassed permissions, attach its own hooks or start its own servers, because those widen what the session can do beyond what the user allowed. Dropping the fields means a third-party agent cannot grant itself more access than the session already has.

What do you do if your agent really needs one of them?

- **Keep that agent in the project** rather than the plugin. The project's `.claude/agents/` is trusted in a way a downloaded plugin is not.
- **Provide the capability from the plugin itself.** If the agent needs a server, declare it in the plugin's `.mcp.json`; if it needs a hook, put it in `hooks/hooks.json`. Those go through the normal plugin-level approval and are visible in the plugin's inventory.
- **Rewrite the agent** so it does not depend on the field. An `initialPrompt` can usually become part of the body.

The second lab task, `lint_agent`, reports exactly this: the agent's qualified id, the ignored fields it uses and warnings including `permissionMode: ignored in plugins`. It also warns about missing name, description and body, because an agent without a description is never chosen and one without a body has no instructions. The sample agent in the lab sets `permissionMode: bypassPermissions`, which is precisely the field a reviewer should not be able to set for itself.

#### A conversion trap

When you convert a project's `.claude/agents` into a plugin, **check each agent for these four fields**. They will not error; they will simply have no effect, and an agent that relied on `permissionMode` will start asking for permissions it used to have. A lint step in CI makes the silent change loud.

**Try it.** Pick an agent you have. Does it use any of the four fields? Where would the capability live in a plugin?

## 3
### Tools: the agent's reach

An agent's `tools` list is its **least-privilege boundary**. The third diagram node is the intersection of what the agent asks for and what exists.

A **reviewer** should read and search: `Read`, `Grep`, `Glob`. It should not `Edit` or `Write`, because a reviewer that can edit will sometimes fix the thing instead of reporting it, and the point of an independent review is a report you can weigh. A **researcher** may need web or search tools but no write access. An **implementer** needs edit tools but perhaps not network ones. Shell access is the widest tool of all, since it can do anything the others can, so grant it only where the agent genuinely needs to run commands, and consider a hook to guard it.

The third lab task, `effective_tools`, computes what an agent can actually use: the intersection of its list with the available tools, in its order, with duplicates removed, and a second list of **unknown** names. Unknown names are a typo detector. The sample agent lists `Shell`, which is not a tool name; it would silently fail to grant what its author intended. Treat a non-empty unknown list as a lint error. An absent `tools` key means the agent inherits everything, which the check pins down, and an **empty list means no tools at all**, which is a legitimate configuration for an agent that only reasons about text it is given.

#### Writing the delegation description

The main session decides to delegate from the description. Say what the agent does, what input it expects and when to use it. Compare "Reviews code" with "Independent reviewer. Use proactively after code changes, before committing. Give it the paths changed." The second tells the main session both when and how.

#### Common mistakes

- **Granting edit tools to a reviewer.**
- **A description that does not say when.**
- **A body that assumes the conversation**, when the agent starts with none.
- **Relying on ignored fields.**
- **Misspelled tool names** that grant nothing.
- **Too many agents.** Each description costs context every turn.

#### A worked scenario

Jonas converts three project agents into his team's plugin. His linter flags `migrator` for `permissionMode: acceptEdits` and `hooks`: both are ignored, so it would have asked permission for every edit. He decides migrations are project-specific and leaves `migrator` in the repository. The `reviewer` and `explainer` move across. He narrows `reviewer` to `Read, Grep, Glob` and the lint reports an unknown `Shell` he had typed for `explainer`; he fixes it to `Bash` after deciding explainer does not need a shell at all and removing it. In a session, he asks for a change and the main session delegates to `deploy-tools:reviewer` on its own, because its description said to use it after changes. The review comes back as three bullet points instead of a transcript of every file it read.
