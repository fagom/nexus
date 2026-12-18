## Skills

`skills/<name>/SKILL.md` with front matter:

```text
---
name: review
description: Review a diff for bugs. Use when asked to review changes.
---
Instructions...
```

The folder can also hold scripts, templates and reference files the skill points at. A plugin skill runs as `/<plugin>:<skill>`.

## Commands in the manifest

```text
"commands": { "about": { "content": "Say hi", "description": "About", "argumentHint": "[topic]" } }
```

Each entry sets exactly one of `source` (path to a `.md` file starting `./`) or `content`.

## Add or replace

`skills`, `hooks`, `mcpServers`: manifest paths are added to the defaults. `commands`, `agents`, `outputStyles`: they replace the default scan.
