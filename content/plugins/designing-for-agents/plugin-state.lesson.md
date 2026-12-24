---
title: Where a plugin keeps its memory
level: intermediate
minutes: 11
summary: Your folder is replaced with every update. Where to save things instead, and what a plugin shouldn't remember.
outcomes:
  - Choose the right place for settings, state and caches
  - Prepare dependencies so that they survive updates
  - Give a skill a memory that stays useful
key_points:
  - The plugin's own folder is new with every version. Never save anything there.
  - The data folder survives updates and disappears when the plugin is uninstalled.
  - What belongs to the project goes in the project, where people can see it.
  - Never store secrets or personal data in a log just because it's easy.
references:
  - {kind: docs, title: "Add components: plugin paths and data", url: "https://code.claude.com/docs/en/plugins/components", source: Claude Code docs, minutes: 6, why: "The three path variables, with a ready hook for installing dependencies."}
  - {kind: docs, title: Plugin loading reference, url: "https://code.claude.com/docs/en/plugins/loading", source: Claude Code docs, minutes: 15, why: "Shows every folder on disk, and when old versions are cleaned up."}
  - {kind: article, title: "Lessons from building Claude Code: how we use skills", url: "https://claude.com/blog/lessons-from-building-claude-code-how-we-use-skills", source: Claude blog, minutes: 11, why: "Has a section on skills that remember, with a simple log as the example."}
interview:
  - q: Users report that your plugin forgets its settings after each update. What's the cause?
    level: intermediate
    a: It writes into its own folder. Every version of an installed plugin gets a new directory, so the file stays behind with the old one and is later deleted. I'd move state to the plugin data directory, and settings that people choose to userConfig, which is stored in their settings. For existing users, the new version could copy the old file over once if it still finds it.
  - q: Should a plugin save its history in the data directory or in the repository?
    level: advanced
    a: It depends on who needs it. If it is about the project and teammates should share it, such as the text of past release notes, it goes in the repository, where it is reviewed and versioned. If it is about this person or this machine, such as a cache or a last-run time, it goes in the data directory. I'd never put personal data or tokens in either.
---
Version 1.0 of `release-kit` saved the last release tag in a small file next to its scripts. Version 1.1 came out, and the file was gone. So the next release notes covered the last two years.

Nothing was deleted by accident. That is how plugins work.

## Three places

:::compare
title: Where things live
tabs:
  - label: The plugin's folder
    text: |
      `${CLAUDE_PLUGIN_ROOT}`

      Your code, exactly as you published it. Each version gets a **new** folder. The old one stays for about two weeks, so that open sessions keep working, and is then removed.

      **Read from it. Never write to it.**
  - label: The data folder
    text: |
      `${CLAUDE_PLUGIN_DATA}`

      A folder of its own for each installed plugin, created when you first use it. It **survives updates**. By default it's deleted when the plugin is uninstalled for the last time.

      **For caches, installed packages, and what the plugin wants to remember.**
  - label: The project
    text: |
      `${CLAUDE_PROJECT_DIR}`

      The user's own repository.

      **For results that belong to the project.** People see them, review them and commit them. Don't leave anything here that the user didn't ask for.
:::

There's a fourth kind that isn't a place: **settings that a user chooses**. Those belong in `userConfig`, as you saw in the lesson on servers. Claude Code asks for them, stores them and keeps secrets apart.

:::slides
title: An update, seen from the disk
nodes:
  p: guardrail 0,1.5 Your script
  a: blob 4,0 Folder 1.0
  b: blob 4,3 Folder 1.1
  d: db 8,1.5 Data folder
frames:
  - title: Version 1.0 saves in the wrong place
    text: The script writes `last-tag.txt` into its own folder. It works for weeks.
    links: ["p ~> a: last-tag.txt"]
  - title: Version 1.1 arrives
    text: The new version gets a new folder. The script now looks there and finds nothing.
    links: ["p ~> b: where is it?"]
  - title: The right place
    text: Written to the data folder, the file is there for every version.
    links: ["p ~> d: last-tag.txt"]
  - title: The next update changes nothing
    text: The code comes from a new folder, and the memory from the same one.
    links: ["b -> p: code", "d ~> p: memory"]
:::

:::sort
prompt: Where does it belong?
buckets: [Data folder, Project, User settings]
items:
  - {text: "A list of tickets, cached for an hour", into: Data folder, why: "It can be fetched again and concerns nobody else."}
  - {text: "The published release notes", into: Project, why: "They belong to the product and should be in its history."}
  - {text: "The tracker's address", into: User settings, why: "A choice that the user makes once. Ask for it."}
  - {text: "Packages that your server needs", into: Data folder, why: "Large, replaceable, and slow to install each time."}
  - {text: "The access token", into: User settings, why: "Marked as sensitive, so that it goes to the credential store."}
:::

## Packages that your code needs

Your server or script may need packages. For a plugin installed from a marketplace, Claude Code installs suitable Node.js packages by itself. For anything else, a hook at the start of a session can do it once. The pattern is worth knowing:

```bash
#!/bin/bash
# Runs on SessionStart. Fast when there's nothing to do.
want="${CLAUDE_PLUGIN_ROOT}/requirements.txt"
have="${CLAUDE_PLUGIN_DATA}/requirements.txt"

if ! diff -q "$want" "$have" >/dev/null 2>&1; then
  python3 -m venv "${CLAUDE_PLUGIN_DATA}/venv" &&
  "${CLAUDE_PLUGIN_DATA}/venv/bin/pip" install -q -r "$want" &&
  cp "$want" "$have"
fi
exit 0
```

It compares the list of wanted packages with the list from last time. If they're the same, it leaves at once. If not, it installs and **then** remembers the new list. That order matters. If the installation fails, the copy isn't made, so the next session tries again.

:::quiz
questions:
  - q: "In the script above, why is the list copied last?"
    options: ["It's faster", "So that a failed installation is tried again next time", "The data folder doesn't exist earlier", "It makes no difference"]
    answer: 2
    why: "The copy means “this is installed”. Write it down only once that's true."
  - q: "A user uninstalls your plugin from their only project. What happens to the data folder?"
    options: ["It stays forever", "It moves to the project", "It's sent to the author", "By default it's deleted too"]
    answer: 4
    why: "Unless they ask to keep it. So never let the only copy of something valuable live there."
:::

## A skill that remembers

Some skills get better with a memory. A standup skill that knows what it said yesterday can report only what's new. Often a plain text file is enough:

```markdown
## Memory
After the user approves the notes, add one line to
`${CLAUDE_PLUGIN_DATA}/history.md`: the date, the version, and anything the
user asked you to change.

Before you write new notes, read the last ten lines. If the user corrected the
same thing twice, treat it as a rule.
```

Look at what is saved: not everything, but the **corrections**. After a few releases the skill knows that this user dislikes exclamation marks, and nobody had to configure it.

Three rules keep such a memory healthy:

- **Keep it small.** Read the last ten lines and not the whole file. A log grows, and what you read costs context.
- **Keep it readable.** Plain text lets a person look inside, correct it, or delete it.
- **Tell people.** Put one line in the README: what is saved, and where.

:::note
kind: warning
title: What not to remember
text: "Customer names, message contents, keys, whole prompts. A log on someone's disk is easily forgotten and copied in backups. If the skill works without it, don't save it. Also remember that other installed plugins run as the same user and could read it."
:::

There is a subtle risk as well. Whatever a skill reads back becomes part of its instructions. If text from outside gets into the memory, such as the title of a ticket that a stranger wrote, it returns in every later session. Save your own short summary, not raw text from others.

:::think
prompt: |
  Two people on Priya's team use `release-kit`, and each has their own data folder. Last week one of them released 2.4, and the other's plugin still believes that 2.3 was the latest. Where's the design mistake?
answer: |
  “Which version was released last” is a fact about the project and not about a person. Saved in each data folder, it is wrong for everyone who didn't make the last release. It doesn't need to be saved at all, since the git tags already hold it, and the script can ask git each time. That's the best kind of state: none. Before you store something, ask whether a reliable source has it already. If you do have to store a shared fact, put it in the repository, where everyone gets it with the next pull.
:::
