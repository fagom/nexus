---
title: Anatomy of a plugin
level: beginner
minutes: 12
summary: Which folder holds what, what the manifest is for, and the one mistake almost everyone makes first.
outcomes:
  - Lay out a plugin folder from memory
  - Write a manifest with the fields that matter
  - Explain why a component is silently missing
key_points:
  - Only plugin.json goes inside .claude-plugin. Everything else sits beside that folder.
  - The manifest needs just a name, and that name is permanent.
  - Default folders are found by themselves. List paths only when you need something unusual.
  - Refer to your own files through the plugin root variable, never by a fixed path.
references:
  - {kind: docs, title: Add components to a plugin, url: "https://code.claude.com/docs/en/plugins/components", source: Claude Code docs, minutes: 20, why: "Has a plugin explorer that you can click through, with a valid example of every file."}
  - {kind: docs, title: Plugin manifest reference, url: "https://code.claude.com/docs/en/plugins/manifest-reference", source: Claude Code docs, why: "Every field in plugin.json, and which ones replace a default folder."}
  - {kind: code, title: anthropics/claude-plugins-official, url: "https://github.com/anthropics/claude-plugins-official", source: GitHub, why: "Real plugins to read. Open two or three and compare their folders."}
interview:
  - q: A plugin installs without errors, but its skills don't appear. What do you check first?
    level: beginner
    a: Where the skills folder is. If it was put inside .claude-plugin, it doesn't load. Only plugin.json belongs there. After that I check that every skill is a folder with a file named SKILL.md, and that a skills entry in the manifest doesn't point at a file. The validate command and the Errors tab in /plugin help with the rest.
  - q: Why is the name in the manifest hard to change later?
    level: intermediate
    a: It is the identity of the plugin. It prefixes every skill and agent, and settings files refer to the plugin by name. After a rename, existing users have an entry for something that no longer exists. Use displayName to change the label people see, and a renames entry in the marketplace if the real name has to change.
---
Open any plugin and you'll see the same few folders. Learn this layout once and you can read every plugin there is, including the ones you are thinking of installing.

## The layout

```text
release-kit/
├── .claude-plugin/
│   └── plugin.json          the manifest
├── skills/
│   └── notes/
│       └── SKILL.md         becomes /release-kit:notes
├── agents/
│   └── customer.md          a subagent
├── hooks/
│   └── hooks.json           what runs at which moment
├── scripts/
│   └── guard-branch.sh      a script that a hook calls
├── .mcp.json                servers to connect to
└── README.md
```

Each kind of part has a **fixed place**. Claude Code looks there by itself, so you never list your skills anywhere. Use the folders you need and leave out the rest. A plugin with a single skill is a perfectly good plugin.

:::note
kind: warning
title: The mistake almost everyone makes
text: "Only `plugin.json` goes inside `.claude-plugin/`. It feels natural to put the skills there too, since it looks like the plugin's folder. They won't load. Everything else belongs **next to** `.claude-plugin/`, not in it."
:::

A few less common folders are worth recognising when you read other people's plugins:

| Place | What it adds |
|---|---|
| `bin/` | Command-line tools that Claude can run by name |
| `.lsp.json` | A language server, for live error checking |
| `monitors/` | Background commands that watch something and report |
| `output-styles/`, `themes/` | How replies are written, and how the interface looks |
| `workflows/` | Scripts that direct several subagents |
| `commands/` | The older form of skills. You'll still see it. |

`scripts/` isn't in the table because it has no special meaning. It's a habit: a tidy place for files that your hooks and skills call.

:::quiz
questions:
  - q: "Where does the file for a skill named `notes` go?"
    options: ["`.claude-plugin/skills/notes.md`", "`skills/notes.md`", "`skills/notes/SKILL.md`", "`notes/SKILL.md`"]
    answer: 3
    why: "A skill is a folder with a `SKILL.md` in it, so that it can carry more files. The `skills` folder sits at the top level of the plugin."
  - q: "You add a second skill folder under `skills/`. What do you change in the manifest?"
    options: ["Add it to a `skills` list", "Raise the schema version", "Add a `components` entry", "Nothing"]
    answer: 4
    why: "The default folders are scanned. A `skills` entry is only for skills that live somewhere unusual."
:::

## The manifest

`plugin.json` tells Claude Code what this folder is. This is a complete one:

```json
{
  "name": "release-kit",
  "displayName": "Release Kit",
  "description": "Release notes, a customer's-eye review, and a guard for the release branch",
  "version": "1.0.0",
  "author": { "name": "Priya, Platform team" }
}
```

Only `name` is required. What each field does for you:

- **`name`** is the identity. It becomes the prefix of every skill and agent. Use lower-case words with hyphens, and treat it as **permanent**.
- **`displayName`** is the label people see. Change it whenever you like.
- **`description`** is what a person reads in the plugin list when deciding whether to install.
- **`version`** has a sharp edge. If you set it, people stay on that version until you change it. We'll come back to this in the shipping module.

Names that pass as Anthropic's own are refused. You can't call a plugin `claude-helper`, for example.

:::cards
title: Fields you'll meet later
items:
  - {front: "userConfig", back: "Settings that Claude Code asks the user for, such as an address or a token."}
  - {front: "dependencies", back: "Other plugins that this one needs, with a version range if you like."}
  - {front: "defaultEnabled", back: "Set it to false, and the plugin is installed but stays off until the user turns it on."}
  - {front: "engines", back: "The Claude Code versions your plugin works with."}
:::

## When you do list paths

Now and then a folder has to be somewhere else. The manifest can say so, with paths that start with `./`. The catch is that the keys behave in **three different ways**:

:::compare
title: What happens to the default folder?
tabs:
  - label: It is replaced
    text: |
      `commands`, `agents`, `outputStyles`, `workflows`

      Set `agents`, and the normal `agents/` folder is no longer read. This is why half of someone's agents can vanish after a small edit to the manifest.
  - label: It is added to
    text: |
      `skills`

      The normal `skills/` folder is still read. Your extra folders load as well.
  - label: They are merged
    text: |
      `hooks`, `mcpServers`, `lspServers`

      The default file loads first, and what the manifest declares is combined with it.
:::

You don't have to memorise this. Remember that listing paths can switch a default folder **off**, and look it up when you need it. Better still, use the default places and never list a path.

## Finding your own files

Your plugin doesn't know where it will be installed. On Priya's machine it is in her projects folder. On a colleague's it is deep inside a cache, and that path changes with every version.

So never write a fixed path to one of your own files. Use the variable that Claude Code fills in:

```json
{ "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/guard-branch.sh\"" }
```

`${CLAUDE_PLUGIN_ROOT}` is the plugin's own folder, wherever that is today. The quotes matter as well, because somebody's home directory will have a space in it.

:::slides
title: Why a fixed path breaks
nodes:
  d: blob 0,1.5 Your folder | ~/projects
  c1: blob 5,0 Cache 1.0.0
  c2: blob 5,3 Cache 1.1.0
  h: guardrail 9,1.5 The hook
frames:
  - title: On your machine
    text: You load the plugin from your projects folder. A path such as `~/projects/release-kit/scripts/…` works.
    links: ["h -> d: works for you"]
  - title: On a colleague's machine
    text: Their install is a copy in a cache folder. Your path points at nothing. The variable points at the copy.
    links: ["h ~> c1: root variable"]
  - title: After an update
    text: Each version has a folder of its own, so the location moves again. The variable follows. Anything you saved in the old folder stays behind.
    links: ["h ~> c2: root variable"]
:::

There is a second trap in the same family. When a plugin is installed from a marketplace, usually only its **own folder** is copied. A script that reads `../shared/util.sh` works while you develop and fails for everyone else. Keep what you need inside the plugin.

:::think
prompt: |
  Priya adds `"agents": ["./extra/legal.md"]` to the manifest, because the legal team keeps its agent elsewhere. Now the customer agent is gone. No error, no warning in the session. What happened, and what are two ways to fix it?
answer: |
  The `agents` key **replaces** the default folder, so `agents/customer.md` is no longer read. She can list both files in the array. Or she can move `legal.md` into `agents/` and delete the key, which is simpler and can't go wrong again. The general lesson: if something disappears after an edit to the manifest, suspect the key you just added. `claude plugin list` prints a warning about an ignored default folder.
:::
