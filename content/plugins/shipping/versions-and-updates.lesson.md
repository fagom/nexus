---
title: Versions, updates and dependencies
level: advanced
minutes: 12
summary: Why your fix didn't arrive, how to choose between version numbers and commits, and how to rely on another plugin safely.
outcomes:
  - Choose a versioning approach that you'll really follow
  - Release a fix and confirm that users have it
  - Depend on another plugin without breaking when it changes
key_points:
  - Users get new files only when the version changes.
  - Either raise the number with each release, or leave it out and let commits count.
  - Updates arrive on disk first. A running session needs a reload.
  - Give a dependency a version range, and tag your releases so that ranges work.
references:
  - {kind: docs, title: "Plugin loading: versions and updates", url: "https://code.claude.com/docs/en/plugins/loading", source: Claude Code docs, minutes: 12, why: "How the version is worked out for each kind of source."}
  - {kind: docs, title: Plugin dependencies, url: "https://code.claude.com/docs/en/plugins/dependencies", source: Claude Code docs, minutes: 15, why: "Ranges, bundles, tags, and what happens when two plugins disagree."}
  - {kind: docs, title: Semantic Versioning, url: "https://semver.org/", source: semver.org, minutes: 8, why: "The meaning of the three numbers, in one page. Apply it to behaviour as well as to code."}
interview:
  - q: You merged a fix two days ago. A user runs the update command and is told that they already have the latest version. Explain.
    level: intermediate
    a: The version is worked out from the manifest first. If it still says 1.0.0, nothing has changed as far as Claude Code is concerned, whatever was committed. Raise the number and push. To prevent it, either check in CI that a change to the plugin also changes its version, or remove the version field so that the commit itself is used.
  - q: What counts as a breaking change in a plugin?
    level: advanced
    a: Anything that makes existing use stop working. A renamed skill or server tool, a new required setting, a hook that now blocks what was allowed before. A changed prompt can be one too, if people rely on the form of the output. I'd raise the major version for those, and run the evals of both versions on the same cases before I decide that a prompt change is harmless.
---
"It's fixed, just update," says Priya. Her colleague updates and still has the bug. The tool insists: *release-kit is already at the latest version (1.0.0)*. She pushed the fix yesterday and can see it on GitHub.

Both are right. This happens to nearly every plugin author once.

## The version decides, not the commit

When Claude Code looks for an update, it doesn't compare files. It works out **one version** for the plugin and compares it with the installed one. Same version, same plugin, nothing to do.

It takes the first of these that exists:

1. `version` in the plugin's own `plugin.json`
2. `version` in the marketplace entry
3. otherwise, for plugins from git, the **commit** itself

Priya's manifest says `1.0.0`, and it still said so after the fix.

:::slides
title: Two ways to say “this is new”
nodes:
  a: user 0,1.5 Priya
  r: blob 4,1.5 Repository
  u: cache 8.4,1.5 Colleague's copy
frames:
  - title: A number that nobody raised
    text: The fix is in the repository. The manifest still says 1.0.0, so the colleague's copy counts as current.
    links: ["a ~> r: fix, still 1.0.0", "r -> u: same version"]
  - title: A number that was raised
    text: The manifest says 1.0.1. The versions differ, so the update brings the new files.
    links: ["a ~> r: fix, 1.0.1", "r ~> u: update"]
  - title: No number at all
    text: Without a version field the commit counts. Every push is a new version, without anyone doing anything.
    links: ["a ~> r: fix", "r ~> u: commit 8f21…"]
:::

:::compare
title: Which should you choose?
tabs:
  - label: No version field
    text: |
      Every commit on the main branch reaches users.

      **Good for** a team's internal marketplace, where the main branch is reviewed and always works. There's nothing to forget.

      **The catch:** a half-finished merge goes out as well.
  - label: A version you raise
    text: |
      Users get something new only when you say so.

      **Good for** public plugins, for plugins that others depend on, and whenever you want release notes.

      **The catch:** you *will* forget. Let CI fail when a plugin's files change and its version doesn't.
:::

Pick one and write it in the README. The worst choice is a version field that nobody maintains, and that's the one people end up with by accident. Set it in **one** place only, too. If both files have a number, the manifest wins without telling you.

:::quiz
questions:
  - q: "Your plugin has no `version` anywhere and lives in a git marketplace. When do users get a new version?"
    options: ["With each new commit of the plugin's folder", "Never", "When you create a tag", "Once a week"]
    answer: 1
    why: "The commit becomes the version. That's comfortable, and it means that your main branch is your release."
  - q: "The manifest says 2.0.0 and the marketplace entry says 2.1.0. Which one counts?"
    options: ["2.1.0, since it's higher", "Claude Code refuses to install", "2.0.0, from the manifest", "The entry, since it's read first"]
    answer: 3
    why: "The manifest comes first. `claude plugin validate` reports the mismatch, so run it in CI."
:::

## From your push to their session

A new version takes three steps to reach a colleague, and each can be the one that's missing:

1. **The marketplace list is refreshed.** With automatic updates on, this happens some minutes after a session starts. For your own marketplace that is **off** unless someone turns it on. Otherwise they run `claude plugin update release-kit@acme-tools`.
2. **The new files land on disk**, in a new folder.
3. **The session loads them**, after `/reload-plugins` or at the next start.

When someone says "I still have the old one", ask what `claude plugin list` shows. An old number means step 1 or 2. The right number means step 3.

:::note
kind: tip
title: Two channels for careful people
text: "Would you like a few volunteers to test first? Publish two marketplaces, such as `acme-stable` and `acme-latest`, whose entries point to different branches of the same plugin. Each person adds the one they want."
:::

## What the numbers mean

With numbers, use them in the usual way: **major.minor.patch**.

:::sort
prompt: What kind of change is it?
buckets: [Patch, Minor, Major]
items:
  - {text: "The guard no longer blocks pushes to `release-notes` by mistake", into: Patch, why: "It now does what it always promised."}
  - {text: "A new skill, `announce`", into: Minor, why: "Something was added and nothing was taken away."}
  - {text: "The skill `notes` is now called `release-notes`", into: Major, why: "Everyone who types the old name is stuck."}
  - {text: "A new required setting", into: Major, why: "The plugin stops working until people act."}
:::

There's one kind of change that only plugins have. You reword a prompt, no file moved, no name changed, and the output looks different. Is that a patch? If someone's script reads that output, it's a breaking change. Your evals will tell you more than your feeling, and they're the subject of the next module.

## Relying on another plugin

`release-kit` could use the tracker connection from a colleague's `tracker-tools`, and not bring its own. Say so in the manifest:

```json
{
  "name": "release-kit",
  "version": "1.2.0",
  "dependencies": [
    { "name": "tracker-tools", "version": "^2.0" }
  ]
}
```

Whoever installs `release-kit` gets `tracker-tools` as well. The range `^2.0` means "any 2.x". New minor versions are welcome, and 3.0 isn't, since it may break something.

Without a range you accept whatever comes. One day the other plugin renames a tool, and yours fails for everybody on the same morning.

Ranges only work if releases can be found. They're looked up as **git tags** in a certain form, and a command creates them for you:

```bash
claude plugin tag --push      # creates release-kit--v1.2.0
```

It validates the plugin first and refuses if there are uncommitted changes. If other people depend on your plugin, make this part of every release.

### Bundles

A plugin may consist of nothing but dependencies. That is how you give a role its standard set:

```json
{
  "name": "backend-standard",
  "version": "1.0.0",
  "description": "What every backend developer here should have",
  "dependencies": ["release-kit", "db-tools", "tracker-tools"]
}
```

One command, four plugins, and you can change the set later in one place.

:::order
prompt: A clean release with version numbers. Put it in order.
items:
  - Merge the change after review
  - Run the evals
  - Raise the version and write the changelog line
  - Validate with --strict
  - Tag and push the release
  - Update on a second machine and check the version there
why: "The last step takes one minute and is the only proof that people can really get it."
:::

:::think
prompt: |
  Priya wants to rename the skill `notes` to `release-notes`, because it's clearer. How could she do that without annoying thirty people?
answer: |
  First ask whether it's worth it. Claude picks the skill by its description, so many users never type the name. If she still wants to, she can overlap: add the new name, and keep `notes` for a while as a tiny skill that says “renamed to release-notes, run that one”. She releases this as a minor version, mentions it in the changelog, and removes the old one in the next major version. She should also search the other plugins and the team's docs for the old name, because skills call each other by name too.
:::
