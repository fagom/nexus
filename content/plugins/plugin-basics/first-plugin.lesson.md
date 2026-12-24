---
title: Your first plugin
level: beginner
minutes: 13
summary: From an empty folder to a working command, then from a setup you already have to a plugin you can share.
outcomes:
  - Create, check and run a plugin with one skill
  - Use the fast loop of edit, reload and try
  - Turn an existing .claude folder into a plugin
key_points:
  - Two files make a plugin, a manifest and a skill.
  - Load it with --plugin-dir while you work, and reload inside the session after each edit.
  - Validation checks the form of your files. Only using the plugin tells you if it helps.
  - When you convert an existing setup, remove the originals, or everything runs twice.
references:
  - {kind: docs, title: Create a Claude Code plugin, url: "https://code.claude.com/docs/en/plugins/create", source: Claude Code docs, minutes: 20, why: "The official walkthrough. Do it once with your own hands."}
  - {kind: video, title: "Claude Plugins Tutorial for Beginners", url: "https://www.youtube.com/watch?v=l2pS-Qk9Kj0", source: The Skillhouse, minutes: 11, why: "Someone else going from installing plugins to creating one, on screen."}
  - {kind: docs, title: Extend Claude with skills, url: "https://code.claude.com/docs/en/skills", source: Claude Code docs, minutes: 25, why: "All the frontmatter fields you can use in the skill itself."}
interview:
  - q: Describe your loop while developing a plugin.
    level: beginner
    a: I start Claude Code with --plugin-dir pointing at the folder, so nothing has to be installed. After an edit I run /reload-plugins in the same session and try a realistic request, not only the slash command. I validate before I commit. When the behaviour matters I turn the request into an eval case, so that I can repeat it later.
  - q: You moved your hooks from the project settings into a plugin, and now the formatter runs twice. Why?
    level: intermediate
    a: The original hook is still in the settings file, and hooks from every source are active together. The plugin's copy was added, not swapped in. Remove the old one from the settings, then trigger one edit and check that the formatter runs once.
---
You can build a working plugin in the time it takes to drink a coffee. It has two files. Let's make Priya's release notes skill, the first piece of `release-kit`.

## Two files

Make the folders:

```bash
mkdir -p release-kit/.claude-plugin release-kit/skills/notes
```

The manifest goes in `release-kit/.claude-plugin/plugin.json`:

```json
{
  "name": "release-kit",
  "description": "Tools for shipping a release",
  "version": "0.1.0"
}
```

And the skill in `release-kit/skills/notes/SKILL.md`:

```markdown
---
description: Writes release notes from merged changes. Use when asked for release notes, a changelog entry, or "what changed since the last version".
---
Write release notes for the people who use our product, not for developers.

1. Find the last version tag, and list the changes merged since then.
2. Group them under New, Improved and Fixed. Leave out internal work.
3. Write one plain sentence for each change. Say what the user can do now.
4. If you can't tell who a change affects, ask. Don't guess.
```

That's all. The first part, between the dashes, tells Claude **when** to use the skill. The rest tells it **how**. Notice the last step: a good skill says what to do when things are unclear.

:::order
prompt: You have written both files. Put the next steps in a sensible order.
items:
  - Check the files with claude plugin validate
  - Start a session with --plugin-dir
  - Run the skill by its full name to see that it loaded
  - Ask in ordinary words and see whether Claude picks it up
  - Edit the skill, and reload inside the session
why: "Start with the cheap checks. Validation takes a second and catches typing mistakes. Running it by name proves that it loads. The ordinary request is the real test, since that's how people will use it."
:::

## Check it, run it

```bash
claude plugin validate ./release-kit
claude --plugin-dir ./release-kit
```

The first command checks the form: valid JSON, a legal name, readable frontmatter. The second starts a session with your plugin loaded, for that session only. Nothing is installed.

Now try it in two ways:

```text
/release-kit:notes
```

This is the skill called by name. It proves that it loads. Then start fresh and ask as a colleague would:

```text
What should we tell customers about this week's release?
```

You never mentioned the skill. If Claude uses it anyway, the description does its job. If not, the description is the first thing to fix, and a later lesson is all about that.

:::quiz
questions:
  - q: "`claude plugin validate` prints “Validation passed”. What do you know now?"
    options: ["The files have the right form", "The plugin does what you want", "Claude will choose your skill at the right time", "The plugin is safe to install"]
    answer: 1
    why: "Validation reads the files. Whether the plugin behaves well is a different question, and evals answer that one."
  - q: "Your skill works when you type its name, but Claude never picks it by itself. Where do you look?"
    options: ["The version", "The folder name of the plugin", "The steps in the body", "The description"]
    answer: 4
    why: "Claude decides from the description alone. It hasn't read the body yet at that point."
:::

## The fast loop

Keep the session open and edit `SKILL.md` in your editor. Then, in the session:

```text
/reload-plugins
```

Your change is live. No restart, no reinstall. This loop of **edit, reload, try** is where good plugins are made, and ten rounds in half an hour is normal.

:::slides
title: Edit, reload, try
nodes:
  e: doc 0,1.5 SKILL.md | your editor
  r: clock 4,0 /reload-plugins
  s: llm 8,1.5 Session
  y: user 4,3.4 You
frames:
  - title: Edit
    text: You change one thing. If you change three, you won't know which one helped.
    links: ["y ~> e: edit"]
  - title: Reload
    text: The running session reads the plugin's files again.
    links: ["e ~> r", "r ~> s: new version"]
  - title: Try a real request
    text: Ask as a user would. Watch what Claude does and not only what it answers.
    links: ["y ~> s: what changed this week?"]
  - title: Notice one flaw
    text: Perhaps it listed an internal refactoring. Add half a sentence about that and go round again.
    links: ["s ~> y: notes", "y -> e: add a rule"]
:::

If you want the plugin in every session without the flag, `claude plugin init my-tool` creates one in your personal skills folder, `~/.claude/skills/`, which loads by itself. That suits plugins you make only for yourself.

You can also let Claude do the typing. Anthropic's `plugin-dev` plugin, in the official marketplace, walks you through designing and checking a larger plugin. It helps to have made one by hand first, so that you can judge what it writes.

:::video
youtube_id: l2pS-Qk9Kj0
title: "Claude Plugins Tutorial for Beginners | Create Your Own Plugins"
channel: The Skillhouse
minutes: 11
why: "A recent screen recording of the same path: browse the marketplace, install something, then make your own."
:::

## From a setup you already have

Perhaps you didn't start empty. If your project has a `.claude/` folder with skills, agents and hooks, you can turn it into a plugin without rewriting anything:

1. Create the new folder and its manifest, as above.
2. Copy `.claude/skills` and `.claude/agents` to the top level of the plugin.
3. Move the hooks. In a project they live inside `settings.json`. In a plugin they go in `hooks/hooks.json`, under the same `"hooks"` key and in the same shape.
4. Replace fixed paths to scripts with `${CLAUDE_PLUGIN_ROOT}/…`.
5. **Remove the originals** once the plugin works.

:::note
kind: warning
title: Don't skip step 5
text: "Loose files and plugin files are active at the same time. If you keep both, each hook runs twice and Claude sees two skills with nearly the same description. The bug looks strange, but the cause is simple."
:::

One thing doesn't travel. A `CLAUDE.md` in a plugin is not loaded as instructions. If your setup depends on what's written there, move that text into a skill.

:::think
prompt: |
  Priya's first try lists 40 changes, most of them internal, in the words of the commit messages. She's tempted to add a long section with formatting rules. What would you change first?
answer: |
  Show the skill what "good" looks like. Two or three lines of real notes that she was proud of will do more than a page of rules, because they show the tone, the length and what was left out. She can save them as `skills/notes/examples.md` and mention that file in the skill. After that, one clear sentence on what counts as internal. She should change one thing, reload, and try the same request again, so that she can see what helped.
:::
