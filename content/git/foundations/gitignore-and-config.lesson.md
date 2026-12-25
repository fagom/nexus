---
title: What doesn't belong in the album
level: beginner
minutes: 9
summary: "In the album of the building site there's no photo of the rubbish skip, and certainly none of the safe's combination. How to tell Git what it should overlook, why this doesn't help with files it knows already, and which settings make life easier."
outcomes:
  - Write a .gitignore
  - Remove a file from tracking that shouldn't be there
  - Know the three levels of settings
  - React correctly to a committed secret
key_points:
  - Ignore whatever can be generated, and whatever's secret.
  - .gitignore only affects files Git doesn't know yet.
  - "git rm --cached removes from Git and not from the disk."
  - The nearest setting wins, local before global before system.
  - A pushed secret is known. Replace it.
references:
  - {kind: docs, title: "gitignore", url: "https://git-scm.com/docs/gitignore", source: Git, minutes: 8, why: "The exact rules for patterns, slash and exclamation mark."}
  - {kind: code, title: "github/gitignore", url: "https://github.com/github/gitignore", source: GitHub, minutes: 5, why: "Templates for nearly every language. Take from it what you need."}
  - {kind: docs, title: "About push protection", url: "https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection", source: GitHub, minutes: 5, why: "Stops known kinds of secrets before they get to the server."}
interview:
  - q: A file's in .gitignore but still shows up as changed. Why?
    level: beginner
    a: "Because it's already tracked. .gitignore only decides about files that Git doesn't know. I remove it from tracking with git rm --cached and commit that, the file stays on my disk. With the others it disappears on the next pull, so I tell them beforehand."
  - q: What do you do if somebody commits an API key?
    level: intermediate
    a: "Revoke it first and create a new one, that's the only thing that really helps. Once it's been pushed, it's in every clone and perhaps with a bot already. Then check whether it was misused. Rewriting history afterwards is cleaning up and not the repair. And so that it doesn't happen again, a scan before the commit and on the server."
---
Into the album of the building site go photos of the house. Not the rubbish skip, not the bricklayers' sandwiches. And **certainly not** the piece of paper with the combination for the safe.

In a project there's a lot that doesn't belong in the history:

:::sort
prompt: Into Git or not?
buckets: [In, Ignore]
items:
  - {text: "Your source code", into: In, why: "That's what it's for."}
  - {text: "`node_modules/`, `.venv/`", into: Ignore, why: "Can be downloaded again at any time. Hundreds of megabytes."}
  - {text: "`package-lock.json`, `uv.lock`", into: In, why: "Often wrongly ignored! They make sure that everybody gets the same versions."}
  - {text: "`.env` with the database password", into: Ignore, why: "Never. Instead an `.env.example` without values."}
  - {text: "`dist/`, `__pycache__/`", into: Ignore, why: "Generated from the source code."}
  - {text: "`.DS_Store`", into: Ignore, why: "That's your Mac and not the project."}
:::

The question's always: **can it be generated from the rest, or is it secret?** Then out.

## The list

A file `.gitignore` in the project, which is itself committed, so that it applies for everybody:

```text
$ printf '%s\n' 'node_modules/' '*.log' '!important.log' '/build' '.env' > .gitignore
$ mkdir -p node_modules src/build; touch node_modules/x.js debug.log important.log .env src/build/keep.txt
$ git status --short -uall
?? .gitignore
?? important.log
?? src/build/keep.txt
```

`debug.log`, `.env` and `node_modules` don't show up. `important.log` does, because of the exclamation mark. And `src/build` too, since `/build` with a slash at the front only means the one right at the top.

:::cards
title: Four rules are enough
items:
  - {front: "`name/`", back: "A folder of this name, anywhere."}
  - {front: "`*.log`", back: "All files with this ending, anywhere."}
  - {front: "`/build`", back: "Only at the top level."}
  - {front: "`!important.log`", back: "But this one after all. The later rule wins. (Doesn't work if the whole **folder** above it is ignored.)"}
:::

If you wonder why something's being ignored:

```text
$ git check-ignore -v debug.log
.gitignore:2:*.log	debug.log
```

For things that only concern **you** (editor, operating system), there's a list of your own for all projects: `git config --global core.excludesFile ~/.gitignore_global`. Then `.DS_Store` doesn't have to be in every project.

## "But I did ignore it!"

```text
$ echo 'mode=dev' > local.conf
$ git add local.conf && git commit -qm "Add local.conf by mistake"
$ echo 'local.conf' >> .gitignore
$ echo 'mode=test' > local.conf
$ git status --short local.conf
 M local.conf
```

Still there. `.gitignore` is a list for the doorman: *whom don't I let in?* `local.conf` has been inside for a long time.

```text
$ git rm --cached local.conf
rm 'local.conf'
$ git commit -qm "Stop tracking local.conf"
$ git status --short local.conf
$ ls local.conf
local.conf
```

`--cached`: only out of Git, the file stays on your disk. (For your colleagues it'll be deleted on the next pull. Tell them beforehand.)

:::quiz
questions:
  - q: "You committed `.env`, notice it at once, `git rm --cached .env`, commit, push both commits. Is the password safe?"
    options: ["Yes, it's gone", "Yes, if the repository's private", "Only on Linux", "No: it's in the first commit, and that was pushed too"]
    answer: 4
    why: "Every commit is a complete photo. The newest doesn't show it, the one before does, for ever."
  - q: "And if you'd noticed **before** the push?"
    options: ["Then it's enough to remove it from the commits (amend, or rebase), nobody else has seen it", "Lost too", "Nothing can be done", "Delete the repository"]
    answer: 1
    why: "Local history belongs to you. If you want to be quite sure, replace the password anyway."
:::

:::note
kind: warning
title: Pushed means known
text: "Bots search public repositories and often find keys within minutes. In private ones everyone with access sees them, plus every backup and every clone. **First revoke the key and create a new one.** Then tidy up. How to clean the history properly is in the last lesson of this course."
:::

## Settings

:::slides
title: The nearest one wins
frames:
  - title: "--system: the whole computer"
    text: "Rarely needed."
    viz:
      - {type: map, title: what applies, entries: [[user.email, "–"], [pull.rebase, "false"]], tones: {pull.rebase: blue}}
  - title: "--global: you, in all projects"
    text: "In `~/.gitconfig`. Name, email, editor belong here."
    viz:
      - {type: map, title: what applies, entries: [[user.email, "asha@home.example"], [pull.rebase, "true"]], tones: {user.email: amber, pull.rebase: amber}}
  - title: "--local: only this project"
    text: "In `.git/config`. For example your work address."
    viz:
      - {type: map, title: what applies, entries: [[user.email, "asha@work.example"], [pull.rebase, "true"]], tones: {user.email: found, pull.rebase: amber}}
:::

```text
$ git config user.email asha@work.example
$ git config --show-origin --get-all user.email
file:/home/asha/.gitconfig	asha@example.com
file:.git/config	asha@work.example
```

`--show-origin` tells you **where** a value comes from. If one's wrong, that's the first question.

:::compare
title: Settings that are worth it
tabs:
  - label: For everybody
    text: |
      ```text
      git config --global init.defaultBranch main
      git config --global push.autoSetupRemote true
      git config --global fetch.prune true
      git config --global merge.conflictStyle zdiff3
      git config --global rerere.enabled true
      ```
      No more "no upstream branch", deleted branches disappear, conflicts also show the original version, and solutions are remembered.
  - label: Aliases
    text: |
      ```text
      git config --global alias.st "status --short --branch"
      git config --global alias.lg "log --oneline --graph --all"
      ```
      Then `git st` and `git lg`.
  - label: Work and private
    text: |
      In `~/.gitconfig`:
      ```text
      [includeIf "gitdir:~/work/"]
          path = ~/.gitconfig-work
      ```
      All projects under `~/work/` get the other address by themselves.
:::

:::order
prompt: "Start a new project"
items:
  - "`git init`"
  - "`.gitignore` from a template, **before** the first `git add`"
  - "`git status`: is there something in it that doesn't belong?"
  - "First commit"
why: "If the list comes only after the first commit, node_modules is in it, and stays in the history for ever."
:::

:::video
youtube_id: 1Qk8jrBrp9o
title: "Learning Git - How to use the gitignore file"
channel: DevOps Journey
minutes: 7
why: "Shows the patterns and what happens with files that are already tracked."
:::

:::think
prompt: |
  In your project an `.env` with test values has been committed since the beginning. Everybody uses it for starting. Now a colleague has entered a real key and pushed it. What do you do today, and what do you change so that the project can still be started easily?
answer: |
  **Today, in this order:**

  1. Revoke the key at the provider, create a new one. Immediately, before everything else.
  2. In the provider's log: was it used by someone else since the push?
  3. Tell the team. Without a reproach: the project's set-up made this mistake easy.

  **Then the set-up.** The actual problem is a file that's meant both for test values and for real ones.

  - `.env.example`: committed, with all the names and harmless values for local work.
  - `.env`: ignored. In the README: `cp .env.example .env`. Or the start script does it if there's none.
  - `git rm --cached .env`, and announce it, since for the others the file disappears with the next pull. They should make a copy first.
  - A real key belongs in a secret store anyway, and only on the server.

  **And a net:** a scan (such as gitleaks) before the commit and in the pipeline, plus push protection on GitHub. A person will make this mistake again. The machine doesn't get tired.

  Do you need to clean the history? For the test values no. For the key: it's worthless by now. Rewriting shared history costs everybody half a day, and only makes sense if something's in it that can't be revoked, such as customer data.
:::
