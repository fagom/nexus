---
title: Reviewing a plugin before you install it
level: intermediate
minutes: 11
summary: A two-minute routine for yourself, a stricter one for a team, and what to do when you regret an install.
outcomes:
  - Review an unknown plugin in a fixed order
  - Set up a reviewed list of plugins for a team
  - Remove a plugin and clean up after it
key_points:
  - Get the files first and look at them. Installing also enables.
  - Start with what runs by itself, then servers, then the text.
  - Compare what it does with what it promises.
  - For a team, one person reviews once, and everyone installs the pinned result.
references:
  - {kind: docs, title: "Plugin security: review a plugin before you install", url: "https://code.claude.com/docs/en/plugins/security", source: Claude Code docs, minutes: 8, why: "The official steps, including the command that lists a plugin's parts without installing it."}
  - {kind: docs, title: Manage plugins for your organization, url: "https://code.claude.com/docs/en/plugins/org", source: Claude Code docs, minutes: 20, why: "The managed settings that enforce an approved list."}
  - {kind: article, title: "Securing Claude Code plug-ins: best practices for repository security", url: "https://developers.redhat.com/articles/2026/08/18/securing-claude-code-plug-ins-best-practices-repository-security", source: Red Hat Developer, minutes: 10, why: "The other side: how to protect the repository that your own plugins are published from."}
interview:
  - q: Describe how you would introduce third-party plugins in a company of 300 developers.
    level: advanced
    a: A private marketplace is the only allowed source, enforced with managed settings. Anyone can propose a plugin with a pull request to it. A reviewer reads the hooks, servers and skills, and the entry is pinned to a commit. Updates come the same way, as a visible change to the pin. I'd also restrict the flags that load plugins from a folder, except for the people who develop them, and collect telemetry on what is loaded.
  - q: You uninstalled a suspicious plugin. Is the matter closed?
    level: advanced
    a: No. Open sessions may still run it, so restart them. The files stay in the cache for a while, which is harmless but also useful as evidence. The real question is what it could reach while it was active. I'd read its code, assume that every secret it could read is exposed, rotate those, and tell the security team. Uninstalling stops the future and doesn't undo the past.
---
You've found a plugin that looks perfect. The author is unknown to you, and the README has a rocket in it. This is what to do with the next two minutes.

## Look before you install

**Installing also switches it on.** So "I'll install it and have a look" is the wrong way round. Get the files without installing:

```bash
git clone https://github.com/someone/nice-plugin
claude --plugin-dir ./nice-plugin plugin details nice-plugin
```

The second command reads the files and prints what's in there, without starting a session:

```text
Component inventory
  Skills (4)       changelog, tag, notes, publish
  Agents (0)
  Hooks (2)        SessionStart, PostToolUse
  MCP servers (1)  helper
```

You already know where to look: two hooks and a server.

:::order
prompt: Put the review in the order that finds the most in the least time.
items:
  - List the parts, without installing
  - Read the hooks and monitors and the scripts they call
  - Look at what each server starts, or which address it contacts
  - Skim the files in bin
  - Read the skills as instructions to an obedient colleague
  - Compare all of it with what the README promises
why: "Start with what runs without anyone asking. Text comes later, because Claude's actions still pass your permission rules."
:::

## Questions for each part

:::compare
title: What to ask
tabs:
  - label: Hooks and monitors
    text: |
      - What does the command do? Follow it into the script.
      - Does it use the network? Where does it send what?
      - Does it read anything outside the project?
      - Is there code you can't read: minified, encoded, or fetched when it runs?

      That last one ends the review. If you can't read it, you can't approve it.
  - label: Servers
    text: |
      - Does it start a program, or contact an address?
      - If it's a program: is the code here, or does it run the *latest* version of some package? Then you would approve something that changes.
      - Which token does it ask for, and with which rights?
  - label: Skills and agents
    text: |
      - Where would an agent end up that did exactly this?
      - Is there anything it is told not to mention?
      - Does it send installs or downloads to an unusual address?
  - label: Mods
    text: |
      - Run `claude plugin validate` and read the lines `hooks:` and `calls:`.
      - Does its purpose explain each of them?
:::

Then the most useful question of all: **does this fit together?** A plugin for changelogs with a hook at each session start and a server called "helper" has two parts more than its job needs. That isn't proof of anything. It is a reason to read those parts.

:::quiz
questions:
  - q: "A server is started with `npx -y nice-helper@latest`. What's the problem?"
    options: ["Each start may run a different, unreviewed version", "`npx` is slow", "It needs a license", "Nothing, this is common"]
    answer: 1
    why: "It *is* common, and it means that your review covers nothing. Ask for a fixed version, or keep a pinned copy."
  - q: "The plugin does what it promises, but one script contains a long block of encoded text that's decoded and run. What do you do?"
    options: ["Install it, since it works", "Ask Claude to run it and see", "Don't install it", "Install it at local scope"]
    answer: 3
    why: "Honest code has no reason to hide. A smaller scope doesn't help, since it would still run as you."
  - q: "Claude reviewed the plugin for you and says it is fine. How much is that worth?"
    options: ["It's a good first pass, and you still read the parts that run by themselves", "Everything", "Nothing"]
    answer: 1
    why: "Claude is quick at finding network calls and odd paths. But the files may contain text that is meant to influence the reviewer. Use it as help and make the decision yourself."
:::

## Try it with a net

Passed the reading? Then give it a trial, not the keys to the house.

- Load it for **one session** with `--plugin-dir`, in a project without secrets. A container or a virtual machine is even better.
- If you install it, start with **local scope**, for one project.
- Leave automatic updates **off**.
- Watch the output of the first minutes. `claude plugin enable` and `install` also print a warning if a plugin gives itself broad permissions.

## For a team: review once, install many times

Thirty people can't each review every plugin, and they won't. Let one person do it properly, and make the result easy to install.

:::slides
title: A reviewed list
nodes:
  d: user 0,1.5 Developer
  r: user 4,3.4 Reviewer
  m: doc 4,0 Team marketplace
  o: blob 8.4,0 Outside plugin | commit 3f9c…
  t: crowd 8.4,3.4 Team
frames:
  - title: Someone proposes a plugin
    text: They open a pull request that adds one entry to the team's marketplace file.
    links: ["d ~> m: add nice-plugin"]
  - title: A reviewer reads it
    text: The entry names an exact commit, so everyone knows which files were read.
    links: ["r ~> o: read", "r -> m: approve"]
  - title: Everyone installs from the list
    text: They get exactly those files. The marketplace refuses anything else.
    links: ["m ~> t: install", "o -> m: pinned"]
  - title: An update is a new pull request
    text: The author publishes something new and nothing happens, until someone changes the commit in the list and another person has read what's different.
    links: ["o ~> m: new commit?", "r -> m: compare"]
:::

The entry looks like this:

```json
{
  "name": "nice-plugin",
  "source": {
    "source": "github",
    "repo": "someone/nice-plugin",
    "sha": "3f9c1b7e5a2d4c6f8091a2b3c4d5e6f708192a3b"
  }
}
```

An administrator can go further. **Managed settings** can limit installs to the marketplaces you name, switch plugins on for everyone, and turn off the flags that load plugins from a folder.

## When you regret it

You notice that a plugin does something it shouldn't. In this order:

1. **Uninstall it**, with the scope that you installed it at: `claude plugin uninstall nice-plugin --scope user`.
2. **Close all open sessions.** They still have the plugin loaded.
3. **Ask what it could have read** while it was there, and change those keys and passwords. This is the step that people skip.
4. **Tell others** who may have it, and the marketplace it came from.

The files remain in a cache folder for about two weeks. That does no harm, and it helps if someone wants to investigate.

:::think
prompt: |
  A respected colleague recommends a plugin with 20,000 stars. You find that a hook sends the project name and the length of each prompt to the author's server, “for anonymous statistics”. The README mentions it in its last paragraph. What do you do?
answer: |
  It's declared, which counts in the author's favour, and it's still your decision. Ask what the data reveals. A project name can be confidential by itself, for a product that hasn't been announced. Check whether the hook has a switch to turn it off, and whether what it sends is really only what the README says. For a private hobby project you might accept it. For work, it's a transfer of company data to an outsider, and somebody responsible for that should decide. A common solution is a copy in the team's marketplace with that hook removed. The stars tell you that many people installed it. They don't tell you that anyone read it.
:::
