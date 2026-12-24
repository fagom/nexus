---
title: What a plugin is
level: beginner
minutes: 11
summary: A folder that carries a whole way of working, and how to tell when a single loose file would do.
outcomes:
  - Explain what a plugin adds beyond the skills and hooks inside it
  - Decide whether something should be a plugin or stay a loose file
  - Say what an enabled plugin costs, even when nobody uses it
key_points:
  - A plugin is a folder of skills, agents, hooks and servers that installs as one unit.
  - The parts all work without a plugin. The plugin adds sharing, versions and a name.
  - Start loose. Package it when a second person or a second project needs it.
  - An enabled plugin is part of every session, so it always costs something.
references:
  - {kind: docs, title: Plugins overview, url: "https://code.claude.com/docs/en/plugins/overview", source: Claude Code docs, minutes: 8, why: "The official picture of plugins, marketplaces and scopes."}
  - {kind: article, title: "Lessons from building Claude Code: how we use skills", url: "https://claude.com/blog/lessons-from-building-claude-code-how-we-use-skills", source: Claude blog, minutes: 11, why: "Nine kinds of skill that Anthropic's own teams share. A good source of ideas for a first plugin."}
  - {kind: docs, title: Extend Claude Code, url: "https://code.claude.com/docs/en/features-overview", source: Claude Code docs, minutes: 15, why: "Compares CLAUDE.md, skills, subagents, hooks, MCP and plugins side by side."}
interview:
  - q: What does a plugin give you that a repository full of skills does not?
    level: beginner
    a: One install command, a version, updates, and a namespace. The skills would work the same when copied by hand, but each copy starts to age on the day it is made. A plugin has one source, and people can move to a newer version of it. The name prefix also means that two plugins can both have a skill called review.
  - q: A colleague wants to put every skill the company has into one plugin. What do you say?
    level: intermediate
    a: The name and description of each skill are in the context of every session, for every person, whether they use it or not. A designer would pay for the database runbooks. Split the plugin by role, or by task, so that people install what they need. A small bundle plugin can pull in the standard set for a role through its dependencies.
---
Priya spent an afternoon teaching Claude Code how her team ships software. There is a skill that writes release notes, a hook that stops pushes to the release branch, and a subagent that reads the change like a sceptical customer. It works beautifully, on Priya's laptop.

On Monday three colleagues ask for it. She sends a zip file. By Friday there are four versions, and nobody knows which one has the fix.

That problem is what plugins are for.

## A folder with a name

A **plugin** is a folder that holds parts you already know: skills, subagents, hooks, MCP servers and a few smaller things. A small file gives the folder a name and a description. Claude Code installs it, loads it and updates it **as one unit**.

:::diagram
title: One folder, several parts
caption: Each file in the folder becomes something you can use in a session.
nodes:
  p: blob 0,2 release-kit | the plugin folder
  s: doc 4,0 Skill | how to write notes
  a: agent 4,2 Subagent | reads as a customer
  h: guardrail 4,4 Hook | guards the branch
  u: user 8,2 Your session
links: ["p -> s", "p -> a", "p -> h", "s -> u", "a -> u", "h -> u"]
:::

There is nothing magic in the folder. Every part would also work by itself, saved in your project or your home directory. The plugin adds three things around them:

- **Sharing.** People install it by name, with one command.
- **Versions.** You publish a fix once, and everyone can move to it.
- **A namespace.** The skill becomes `/release-kit:notes`, so it can't collide with somebody else's `notes`.

We'll follow Priya's plugin, `release-kit`, through this whole course.

## Loose file or plugin?

It is tempting to make a plugin for everything. Resist that at first. A loose skill is easier to edit, and nobody else depends on it.

:::compare
title: Where should it live?
tabs:
  - label: Loose, for you
    text: |
      Save it in `~/.claude/skills/`. It works in all your projects and only for you.

      **Choose it when** you're still finding out what works. You can change it ten times a day without telling anyone.
  - label: Loose, in the project
    text: |
      Save it in `.claude/` in the repository and commit it. Everybody who works there gets it with the code.

      **Choose it when** it only makes sense in this repository, such as "how to run our tests".
  - label: A plugin
    text: |
      A folder of its own, installed by name.

      **Choose it when** the same thing is needed in several projects, by several people, or when you want to publish releases.
:::

A good rule is to **package on the second copy**. The first time someone asks for your file, or you paste it into a second repository, you have a reason. Before that you have a guess.

:::sort
prompt: What would you do with each of these?
buckets: [Stay loose, Make a plugin]
items:
  - {text: "A skill you wrote this morning and have used once", into: Stay loose, why: "It will change a lot this week."}
  - {text: "The company's review checklist, used in 30 repositories", into: Make a plugin, why: "Thirty copies would drift apart. One source keeps them together."}
  - {text: "Notes on how to seed this project's test database", into: Stay loose, why: "It has no meaning outside this repository. Commit it there."}
  - {text: "A skill, a hook and a server that only work together", into: Make a plugin, why: "They should arrive, change and leave together."}
:::

## What it costs to have one enabled

This part surprises people. A plugin isn't like an app that sleeps until you open it. **Once enabled, it is part of every session.**

- **Context.** The name and description of each skill and agent are shown to Claude in every session, so it knows they exist. The full text loads only when needed.
- **Processes.** Its MCP servers start with your session, and its hooks fire on their events.
- **Permissions.** Whatever the plugin runs, it runs as you.

:::slides
title: The same plugin on an ordinary day
nodes:
  u: user 0,1.5 You
  c: llm 4,1.5 Claude
  d: doc 8,0 Descriptions | always loaded
  b: doc 8,3 Skill body | on demand
frames:
  - title: The session starts
    text: Claude receives the short descriptions of everything the plugin offers. That's a few dozen tokens for each part, before you type a word.
    links: ["d ~> c: always"]
  - title: You ask about something else
    text: You fix a CSS bug. Nothing from the plugin runs, but its descriptions are still in the context.
    links: ["u ~> c: fix the header", "d -> c"]
  - title: You ask for release notes
    text: The request matches a description, so Claude now reads the full instructions of that one skill.
    links: ["u -> c: notes for 2.4", "b ~> c: loaded now"]
:::

So the question isn't "might this be useful one day?" but "is it useful often enough to be here all the time?" You can disable a plugin without uninstalling it, which is a good home for the ones you need twice a year.

:::quiz
questions:
  - q: "You enabled a plugin with 40 skills and never use it. What does it cost you?"
    options: ["The 40 names and descriptions, in every session", "Nothing, until a skill runs", "Only disk space", "The full text of all 40 skills, in every session"]
    answer: 1
    why: "Descriptions are always there, so that Claude can choose. The full text loads only when a skill is used."
  - q: "Two plugins both contain a skill named `review`. What happens?"
    options: ["The second install fails", "Each keeps its own, because the plugin's name is a prefix", "The newer one wins", "Claude merges them"]
    answer: 2
    why: "Plugin skills are called by `/plugin:skill`, so the names never collide."
:::

## Where plugins come from

Most plugins arrive through a **marketplace**. The word suggests a shop, but it's only a list: a file that names some plugins and says where to fetch each one. Anthropic runs an official one, which Claude Code adds for you. Your team can have its own, and it can be private. We'll build one in the shipping module.

You don't need a marketplace to begin. While you are writing a plugin you can load it straight from its folder, and that is how the next lessons work.

:::note
kind: insight
title: Not only for programmers
text: "The same kind of folder can also be installed on claude.ai and in Cowork, though those load a smaller set of parts. If your audience is outside the terminal, check early which parts will work for them."
:::

:::think
prompt: |
  Look at your own setup. Which skills, hooks or habits have you copied to a second place, or explained to a second person?
answer: |
  Those are your candidates. A strong first plugin is small and slightly boring: one task your team does every week, with steps that people forget. Release notes, incident reports, a migration checklist or a review routine are all good choices. If nothing comes to mind, you may not need a plugin yet, and that's a fine answer. Keep your files loose and come back when someone asks for a copy.
:::
