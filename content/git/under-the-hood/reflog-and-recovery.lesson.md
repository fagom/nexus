---
title: The diary you never knew you kept
level: intermediate
minutes: 9
summary: "reset --hard, one too many, and three days of work are gone from the log. Your stomach drops. But Git has written down in secret everywhere you were. Two commands, and it's all back. As long as you know the limits of this diary."
outcomes:
  - Read the reflog
  - Undo a reset and rescue a deleted branch
  - Find commits without a name
  - Know what the reflog can't do
key_points:
  - The reflog writes down each move of HEAD and of every branch.
  - "Undo a reset: git reset --hard HEAD@{1}."
  - A deleted branch is a deleted label. The hash is in the reflog.
  - It's only on your computer and is cleared after 90 or 30 days.
  - What was never committed isn't in it.
references:
  - {kind: docs, title: "git reflog", url: "https://git-scm.com/docs/git-reflog", source: Git, minutes: 5, why: "Also the time limits, and how to change them."}
  - {kind: docs, title: "Maintenance and Data Recovery", url: "https://git-scm.com/book/en/v2/Git-Internals-Maintenance-and-Data-Recovery", source: Pro Git, minutes: 15, why: "Rescue with the reflog, and with fsck when even that's missing."}
  - {kind: article, title: "Oh Shit, Git!?!", url: "https://ohshitgit.com/", source: Katie Sylor-Miller, minutes: 5, why: "The reflog is the first recipe there, as a \"magic time machine\"."}
interview:
  - q: You've lost commits with git reset --hard. How do you get them back?
    level: intermediate
    a: "The commits still exist, only the branch no longer points to them. git reflog shows where HEAD was before, usually HEAD@{1}. I create a branch there first, git branch rescue HEAD@{1}, look whether it's the right one, and then set the branch back. Uncommitted changes aren't recovered that way, git never saw them."
  - q: Can you recover a colleague's lost commits with your reflog?
    level: intermediate
    a: "Only if I'd fetched them at some time. The reflog is local, it's not transferred by push or clone. After a force push by somebody, however, everyone who'd fetched the old state still has the old hash in the reflog of origin/main. That's often the rescue."
---
## Gone, and back again

You wanted to go back one commit and typed `git reset --hard HEAD~3`.

```text
$ git log --oneline
7625a09 (HEAD -> main) Thursday: tests
3a069be Wednesday: dates
418e1bb Tuesday: columns
48e5004 Monday: start the export
$ git reset --hard HEAD~3
HEAD is now at 48e5004 Monday: start the export
$ git log --oneline
48e5004 (HEAD -> main) Monday: start the export
```

Three days of work, gone. Your stomach drops.

Breathe. **Git keeps a diary.** Every time HEAD moves (commit, switch, reset, rebase, merge, pull), it writes down one line. You never asked for it, and that's the nice thing.

```text
$ git reflog
48e5004 (HEAD -> main) HEAD@{0}: reset: moving to HEAD~3
7625a09 HEAD@{1}: checkout: moving from export to main
d51b190 (export) HEAD@{2}: checkout: moving from main to export
```

Read it from top to bottom: the newest first. `HEAD@{1}` means "where I was **before** the last move". And there it is, the good state.

```text
$ git reset --hard HEAD@{1}
HEAD is now at 7625a09 Thursday: tests
$ git log --oneline
7625a09 (HEAD -> main) Thursday: tests
3a069be Wednesday: dates
418e1bb Tuesday: columns
48e5004 Monday: start the export
```

:::slides
title: Why that works
nodes:
  a: note 0,1.4 Mon
  b: note 4,1.4 Tue
  c: note 8,1.4 Wed
  d: note 12,1.4 Thu
  m: doc 12,3.6 main
  r: db 6,-1 Reflog
frames:
  - title: "Before"
    links: ["b -> a", "c -> b", "d -> c", "m -> d"]
    text: "main points to Thu."
    hot: [d]
  - title: "reset --hard HEAD~3"
    text: "Only the **label** is moved. Tue, Wed and Thu are still there, but `log` starts at the label and only goes backwards, so doesn't find them."
    links: ["b -> a", "c -> b", "d -> c", "m ~> a"]
    hot: [m, a]
  - title: "The diary remembers"
    text: "`HEAD@{1}` = Thu."
    links: ["b -> a", "c -> b", "d -> c", "m -> a", "r ~> d"]
    hot: [r, d]
  - title: "Label back"
    text: "As if nothing had happened."
    links: ["b -> a", "c -> b", "d -> c", "m ~> d"]
    hot: [m, d]
:::

## The deleted branch

```text
$ git branch -D export
Deleted branch export (was d51b190).
```

It even tells you the hash. If the window's still open: `git branch export <hash>`, finished. If not:

```text
$ git reflog | grep export
7625a09 (HEAD -> main) HEAD@{2}: checkout: moving from export to main
d51b190 HEAD@{3}: checkout: moving from main to export
$ git branch export HEAD@{3}
$ git log --oneline -1 export
d51b190 (export) Export as CSV
```

:::quiz
questions:
  - q: "A rebase of 8 commits went wrong, and you only notice after it's finished. In `git reflog` there are 10 lines about it. What do you take?"
    options: ["The newest", "Any", "Clone anew", "The line directly **before** `rebase (start)`. Or simpler: ORIG_HEAD, or my-branch@{1}"]
    answer: 4
    why: "The diary of the **branch** (`git reflog my-branch`) shows a rebase as a single step. There it's `my-branch@{1}`."
  - q: "What's the difference between `HEAD~1` and `HEAD@{1}`?"
    options: ["~1 is the parent in the history. @{1} is where you were a move ago", "None", "~1 is newer", "@{1} is on the server"]
    answer: 1
    why: "Family tree or diary. After a commit both are the same, after a switch or a reset not at all."
:::

:::order
prompt: "Rescue, without making it worse"
items:
  - "Stop. No further experiments"
  - "`git reflog`: where was it good?"
  - "`git branch rescue HEAD@{n}`: put a label on it"
  - "`git log rescue`, `git diff rescue`: is it the right one?"
  - "Only then set the actual branch there"
why: "Step 3 is what makes you calm. From then on nothing can happen to the work any more."
:::

## The limits

It's a safety net and not a safe.

:::sort
prompt: "Does the reflog help?"
buckets: ["Yes", "No"]
items:
  - {text: "Commits after `reset --hard`", into: "Yes", why: "The classic case."}
  - {text: "Changes that were never committed", into: "No", why: "Only commits are in it."}
  - {text: "Work on the laptop that was stolen", into: "No", why: "The diary's in `.git/logs`, on this laptop."}
  - {text: "The state before `commit --amend`", into: "Yes", why: "`HEAD@{1}`."}
  - {text: "A fresh clone, commits from before that", into: "No", why: "It starts with an empty diary."}
  - {text: "Reset five months ago", into: "No", why: "Entries for unreachable commits are kept 30 days, others 90."}
:::

:::compare
title: If the reflog doesn't help
tabs:
  - label: git fsck
    text: |
      `git fsck --lost-found` lists all objects without an owner, also contents that were only `git add`ed. Without names, you have to look through them.
  - label: Colleagues
    text: |
      Somebody overwrote `main` with force? Everybody who'd fetched before still has the old state: `git reflog origin/main`. One of them pushes it back.
  - label: The hosting service
    text: |
      GitHub shows deleted branches of pull requests with a "Restore" button, and keeps force pushes in the activity of the repository.
  - label: The editor
    text: |
      For uncommitted things: undo, or "Local History".
:::

:::cards
title: Also useful
items:
  - {front: "`main@{yesterday}`", back: "Where main was yesterday **on your computer**."}
  - {front: "`git diff main@{1} main`", back: "What did the last pull bring?"}
  - {front: "`git reflog --date=relative`", back: "\"3 hours ago\" instead of a number."}
  - {front: "`git reflog stash`", back: "The list of your stashes. They're a reflog too."}
:::

:::note
kind: tip
title: Why this lesson changes everything
text: "Whoever knows the reflog loses their fear of rebase, reset and amend. There's nearly always a way back, **if it's been committed**. So before anything risky: a commit, however ugly. That's the real rule."
:::

:::video
youtube_id: hsAPjNZHv-E
title: "Recovering Lost Commits with Git Reflog"
channel: Train To Code
minutes: 6
why: "A reset and the rescue, live in the terminal."
:::

:::think
prompt: |
  Monday, 9:15. Somebody did `git push --force` on `main`, from a two-week-old state. 40 commits by six people are gone from the server. Everybody's shouting. What do you do in which order, and what do you change afterwards?
answer: |
  First: **"Please nobody do a pull or push for the next ten minutes."** Whoever does a pull now merges old and new, whoever pushes makes it more confusing.

  Then find the newest good state. It exists several times:

  - The server's log: GitHub's activity view shows the force push with "before" and "after". The hash "before" is the answer.
  - Or with whoever fetched last, before it happened: `git reflog origin/main`, there `origin/main@{0}` (if they haven't fetched since then) or `@{1}`.
  - The pipeline also knows which commit it last built.

  Put a label on it and look: `git branch rescue <hash>`, `git log rescue`. Are all 40 there? Then put it back: `git push --force-with-lease origin rescue:main`. Exactly here, a force push is the right thing.

  Did somebody push onto the wrong state in the meantime? Cherry-pick these one or two.

  Then tell everybody: "`git fetch`. If `git status` says diverged, and you've nothing of your own on main: `git reset --hard origin/main`."

  **Afterwards**, and that takes two minutes: branch protection for `main`, force push forbidden, only via pull request. The person who did it has no fault worth mentioning. A system in which one person can delete the work of six with one line was already broken, only nobody had noticed.
:::
