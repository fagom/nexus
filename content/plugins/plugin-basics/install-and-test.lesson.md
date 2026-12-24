---
title: Installing and managing plugins
level: beginner
minutes: 12
summary: Marketplaces, the three scopes, and why a teammate can have a plugin switched on and still not have it.
outcomes:
  - Install a plugin at the right scope
  - Share a plugin with everyone in a repository
  - Turn off or remove what you no longer use
key_points:
  - Add a marketplace once, then install from it by name.
  - User scope follows you, project scope follows the repository, local scope is you in this repository.
  - Project scope switches a plugin on for teammates, but each of them still has to install it.
  - Look at your list now and then. An unused plugin still takes context.
references:
  - {kind: docs, title: Install and manage plugins, url: "https://code.claude.com/docs/en/plugins/install", source: Claude Code docs, minutes: 20, why: "Covers the terminal, the desktop app and VS Code, with every scope."}
  - {kind: docs, title: "Anthropic's marketplaces", url: "https://code.claude.com/docs/en/plugins/anthropic-marketplaces", source: Claude Code docs, minutes: 5, why: "Which marketplaces are Anthropic's, and what is in them."}
  - {kind: docs, title: Plugin loading reference, url: "https://code.claude.com/docs/en/plugins/loading", source: Claude Code docs, why: "Where the files are on disk and which settings file wins. Useful when something puzzles you."}
interview:
  - q: You enabled a plugin for the whole repository, but a new colleague doesn't have it. Why?
    level: beginner
    a: Project scope records in the shared settings that the plugin is on. It doesn't download anything to other machines. The colleague also has to trust the folder and install the plugin once, with project scope. I'd put the command in the README, or let an administrator require the plugin through managed settings.
  - q: How would you give the whole company the same set of plugins?
    level: advanced
    a: Put them in a private marketplace that everyone can read. An administrator registers it in managed settings and switches the plugins on there, so that nobody has to run a command. A bundle plugin per role, which only lists dependencies, keeps the setup short. I'd turn on automatic updates only if changes to that marketplace are reviewed.
---
You've built a plugin. Most of the time, though, you'll be **using** other people's. This lesson is about doing that without collecting clutter.

## Two steps, one of them only once

A **marketplace** is a list of plugins. You add the list once and then install from it by name.

```text
/plugin marketplace add your-org/plugins
/plugin install release-kit@your-org
```

The first line points at a GitHub repository. The second names the plugin, then the marketplace after the `@`. That full name, `release-kit@your-org`, is how settings files and commands refer to it.

Anthropic's official marketplace is added for you. Type `/plugin` and look at the **Discover** tab to browse it.

:::slides
title: From a list to your session
nodes:
  m: doc 0,1.5 Marketplace | a list
  g: blob 4,0 Plugin's files
  c: cache 4,3 Your machine | a copy
  s: llm 8,1.5 Session
frames:
  - title: Add the marketplace
    text: Claude Code fetches the list. Nothing is installed yet.
    links: ["m ~> c: the list"]
  - title: Install one plugin
    text: The list says where its files are. A copy lands on your machine, and your settings record that it's on.
    links: ["m -> g: where it is", "g ~> c: copy"]
  - title: The session loads it
    text: Plugins load when a session starts. In a session that is already open, run `/reload-plugins`.
    links: ["c ~> s: load"]
:::

Keep these three stages in mind: **settings** say what is on, the **disk** holds a copy, and the **session** has loaded it. When a plugin doesn't show up, one of the three is missing.

## Three scopes

When you install, you choose who gets it.

:::compare
title: Who has the plugin?
tabs:
  - label: User
    text: |
      **You, in every project.** Saved in `~/.claude/settings.json`.

      Good for your personal tools, such as a code review helper you like everywhere.
  - label: Project
    text: |
      **Everyone in this repository.** Saved in `.claude/settings.json`, which you commit.

      Good for what the project relies on. Your colleagues see it in the pull request, like any other change.
  - label: Local
    text: |
      **You, in this repository only.** Saved in `.claude/settings.local.json`, which isn't committed.

      Good for trying something out without involving anyone.
:::

If the same plugin is set in more than one place, the closest one wins: local over project, project over user. So you can switch off a project's plugin for yourself, and nobody else is affected.

:::note
kind: warning
title: On is not the same as installed
text: |
  Project scope tells everybody's Claude Code that the plugin should be **on**. It doesn't download it for them. Each person installs it once for their copy of the repository:

  `claude plugin install release-kit@your-org --scope project`

  Put that line in the README, next to the other setup steps.
:::

:::sort
prompt: Which scope fits best?
buckets: [User, Project, Local]
items:
  - {text: "A plugin that knows this repository's deployment steps", into: Project, why: "Everybody who works here needs the same steps."}
  - {text: "Your favourite commit message helper", into: User, why: "It's a personal taste, useful everywhere."}
  - {text: "A plugin from a blog post that you want to try on this codebase", into: Local, why: "It affects one person in one place, and is easy to undo."}
  - {text: "Language support for the only language you write", into: User, why: "You want it in every project you open."}
:::

## Keeping the list short

Plugins pile up the way browser extensions do. Every one of them adds a little to each session. A quarterly tidy takes two minutes:

1. Type `/plugin` and open the **Installed** tab. Plugins that haven't been used for a while are grouped under **Not used recently**.
2. Disable what you need rarely. It stays on your machine, ready to be switched on again.
3. Uninstall what you don't need at all.

Before you install something new, look at its details in the same panel. For plugins in the official marketplace you'll see a **Context cost**: what it adds to every turn, and what it adds when it is used. That one number says a lot about how carefully it was made.

## Updates

Where a plugin came from decides whether it updates by itself.

| Marketplace | Automatic updates |
|---|---|
| Anthropic's official ones | On, for most of them |
| Your team's, or a third party's | **Off**, until you turn them on |

With updates off, you get a new version when you ask: open the plugin in `/plugin` and choose **Update now**. With updates on, Claude Code checks some minutes after a session starts, and the new version is used after a reload or in the next session.

Which is better? It's a real trade. Automatic updates bring fixes quickly, and they also bring **changes you haven't read**. We'll weigh that up in the safety module.

:::quiz
questions:
  - q: "You commit a project setting that enables `release-kit`. A colleague pulls and starts a session. What do they have?"
    options: ["The plugin, ready to use", "A setting that says it should be on, but no plugin until they install it", "Nothing, since settings aren't shared", "The plugin, but disabled"]
    answer: 2
    why: "The setting travels with git and the files don't. They run the install command once."
  - q: "You fixed a bug in your team's plugin yesterday. A colleague still has the old behaviour. What is the likeliest reason?"
    options: ["They must reinstall Claude Code", "Plugins never update", "Automatic updates are off for team marketplaces unless someone turns them on", "Their scope is wrong"]
    answer: 3
    why: "It's off by default for your own marketplaces. They can update by hand or switch it on. There is a second possible cause, a version number that nobody raised, which comes up in the shipping module."
:::

:::think
prompt: |
  Your team has 12 plugins enabled at project scope. New people say that Claude feels slow and distracted. How would you find out whether the plugins are to blame?
answer: |
  Measure before you argue. `/context` in a fresh session shows how much space the plugins' descriptions and tools take before anyone has typed a word. `claude plugin details <name>` breaks that down for one plugin. Then compare the same realistic task with the plugins on and off. Usually two or three of them cause most of the cost, and several aren't used by anyone. Move the specialised ones to user scope, for the people who need them, and keep the project list to what everyone uses each week.
:::
