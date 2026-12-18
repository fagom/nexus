## 1
### A skill is a description plus instructions

A skill is the most useful thing most plugins ship. It is a folder under `skills/` with a `SKILL.md` inside, and the file has two parts: **front matter** between two `---` lines, and a **body** of instructions. The first diagram node is that file.

The front matter's `description` is the part that matters most, because of how skills load. Claude does not read every skill body in every conversation. It sees each enabled skill's **name and description**, and it loads the body only when the description matches what the user is doing (or when the user types the slash command). So the description is a trigger: it must say what the skill does **and when to use it**. "Reviews." tells Claude nothing. "Review a diff for real bugs. Use when asked to review changes or a pull request." tells it exactly when to reach for the skill.

#### Your description is everyone's cost

Those descriptions sit in context on **every turn** for everyone who enables the plugin, used or not. That is the budget you are spending. A good description is one or two sentences: what it does, when to use it. Not a paragraph of synonyms, not a changelog, not instructions (instructions go in the body, which is loaded only when needed).

The first lab task has two parts. `parse_frontmatter` is a small parser for the `key: value` lines, handling booleans and bracketed lists. `lint_skill` then applies **house rules** to a skill file. To be clear about status: these are lint rules I am proposing for your own plugins, not product requirements. The loader is more forgiving. The rules are: front matter present; `name` matching the folder it sits in (so the slash command and the folder agree); a description present; under 300 characters; and containing a "use when" so a trigger is stated. The check shows each finding on a deliberately weak skill.

#### What else goes in the folder

A skill can bundle files beside `SKILL.md`: scripts it runs, templates it fills in, a reference document it reads only when needed. That is a good pattern for long material, because the body stays short and the heavy file loads only when the skill points to it. Reference bundled scripts with the plugin root variable so they resolve after install.

#### Naming

Inside a plugin named `deploy-tools`, a skill `review` is `/deploy-tools:review`. Choose the skill name for what it does, not for the plugin: the prefix already carries the plugin.

**Try it.** Take a skill you use. Rewrite its description in two sentences that begin with what it does and end with "Use when ...". Would Claude choose it for the right tasks and no others?

## 2
### Commands, and defining them in the manifest

Before skills existed, a slash command was a flat Markdown file: `commands/<name>.md`, whose body is the prompt that runs. Those still work and are loaded from the `commands/` folder at the plugin root. For new work prefer a skill, which carries richer metadata and can bundle files. Commands remain useful for short fixed prompts, and for plugins that predate skills.

The manifest offers another way to define commands, without any file at all, or pointing at a file anywhere in the plugin. The second diagram node is the manifest entry. The `commands` field can be an **object map**:

```text
"commands": {
  "about": { "content": "Say hello and describe this plugin.", "description": "About", "argumentHint": "[topic]" },
  "ship":  { "source": "./commands/ship.md" }
}
```

Each entry sets **exactly one** of `source` (a path to a Markdown file, starting `./`) or `content` (the prompt inline). Setting both, or neither, is an error. Optional fields give the command a `description`, an `argumentHint` shown in the menu, a `model` and `allowedTools`. The command runs as `/<plugin>:<key>`, so `about` in `deploy-tools` is `/deploy-tools:about`. I checked this against the validator, which lists `commands: demo-tools:about` under what the plugin provides.

The second lab task, `commands_from_manifest`, implements those rules and reports each problem by key: both or neither of source and content, a source not starting with `./`, and a source that is not among the plugin's files. That last one matters because a **missing source is not caught by every check**: a relative path to a missing file is the kind of mistake that validates in one place and fails in another, so check it explicitly.

#### When to use the manifest form

When you want a tiny command without creating a file, or when you want to give commands non-default metadata, or to point several commands at files kept somewhere other than `commands/`. Otherwise plain files are simpler, and anyone can read the folder and see what the plugin does.

**Try it.** Write a manifest `commands` map with one inline command and one file command, and run it through your function.

## 3
### Add or replace: which folders get scanned

The most confusing part of a plugin manifest is what happens when you name a path for a component type that also has a default folder. The third diagram node is the resulting list of folders. The rule differs by type:

- **`skills`**: the paths you give are **added** to the default `skills/` scan. A plugin can keep its normal folder and also pull in skills from somewhere else.
- **`hooks` and `mcpServers`**: also **added**; they merge with `hooks/hooks.json` and `.mcp.json`.
- **`commands`, `agents` and `outputStyles`**: the paths you give **replace** the default scan. Name a folder under `agents` and the default `agents/` folder is no longer looked at.

The consequence is a classic surprise: someone adds `"agents": "./team-agents"` to share a few agents, and the plugin's ordinary `agents/` folder silently stops loading. The third lab task, `scan_dirs`, is that rule as a function, and its check includes the edge case that an **empty list still replaces** the default, which is how you would deliberately turn a component type off.

#### Why the difference

Skills are the common case and often come from several places, so the loader accumulates them. The replace types usually name a single, deliberate location, so naming it means "use this one". Whether or not that is the design you would choose, it is the behaviour, and the safe habit is simple: **either use the default folders and leave the manifest field out, or set the field and put everything it should load under the paths you name.**

Paths must start with `./` and stay inside the plugin. A skills path of `"."` means the plugin root itself, so a plugin with one `SKILL.md` at its root loads as a single skill.

#### Common mistakes

- **A description that says what, not when.**
- **A long description.**
- **A skill name that differs from its folder.**
- **A command entry with both `source` and `content`.**
- **A relative source path with no `./`, or pointing at a file that is not there.**
- **Setting `agents` and expecting the default folder to also load.**

#### A worked scenario

Nadia's `deploy-tools` plugin has a `review` skill, an `about` command and, from a colleague, a folder of extra skills. She adds `"skills": "./contrib/skills"` and both folders load. She also adds `"agents": "./contrib/agents"`, and a day later someone asks why the reviewer agent has vanished: the default `agents/` folder was replaced. She moves the reviewer into `contrib/agents` and the problem is gone. Then she lints her descriptions and finds `ship` says only "Ships." She rewrites it as "Run the release checklist and tag a release. Use when the user asks to ship or cut a release." and in a test session it now loads when she says "let's cut a release", and not when she asks for a code review.
