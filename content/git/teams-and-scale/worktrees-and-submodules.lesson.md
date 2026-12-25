---
title: A second desk, and somebody else's book
level: advanced
minutes: 10
summary: "Two jobs at once on one desk ends in chaos. A second desk in the same office solves it: that's a worktree, and since coding agents work in parallel, everybody needs it. A submodule is something else: a bookmark in somebody else's book, exactly at page 214."
outcomes:
  - Work on several branches at the same time
  - Give each agent its own worktree
  - Use submodules without the usual traps
  - Know the alternatives to submodules
key_points:
  - A worktree is another folder on the same repository.
  - A branch can only be checked out in one of them.
  - A submodule remembers one commit of another repository.
  - Updating means moving the pointer and committing it.
  - A package manager is usually the better choice.
references:
  - {kind: docs, title: "git worktree", url: "https://git-scm.com/docs/git-worktree", source: Git, minutes: 8, why: "add, list, remove, prune. The section with the example of an emergency repair is good."}
  - {kind: docs, title: "Submodules", url: "https://git-scm.com/book/en/v2/Git-Tools-Submodules", source: Pro Git, minutes: 25, why: "The whole truth, including all the traps."}
  - {kind: docs, title: "Run parallel sessions with worktrees", url: "https://code.claude.com/docs/en/worktrees", source: Claude Code Docs, minutes: 6, why: "How a coding agent uses worktrees, so that several don't get in each other's way."}
interview:
  - q: Worktree, stash or second clone?
    level: intermediate
    a: "Stash for a five-minute interruption. A worktree if both should go on in parallel, for example a long test run or a coding agent, it shares the objects, takes hardly any space, and commits are immediately visible in both. A second clone is completely separate, needs everything twice, and is only useful if I also want to have a separate configuration or separate hooks."
  - q: Why do many people avoid submodules?
    level: advanced
    a: "Because each clone and each pull needs an extra step, otherwise the folder's empty or on the old state. Changes need two commits in two repositories in the right order, and if somebody forgets to push the inner one, it's broken for everybody. For dependencies a package manager with a lock file does the same better. I still take submodules where there's no package, or where I need the exact source code, for example with firmware."
---
You're writing a long report. Papers are spread out over the entire desk. Then somebody comes: "Just quickly, the invoice." You could put everything in a drawer (stash), do the invoice, and get everything out again.

Or you go to the **desk next to it**.

## Worktree: the second desk

```text
$ git worktree add ../shop-hotfix -b hotfix main
Preparing worktree (new branch 'hotfix')
HEAD is now at bd8be6e Add tea
$ git worktree list
/home/asha/shop         bd8be6e [feature]
/home/asha/shop-hotfix  bd8be6e [hotfix]
```

A second folder, another branch, **the same repository**. In the first the tests go on running, in the second you repair. A commit in one is immediately visible in the other, without push or pull.

```text
$ cd ../shop-hotfix
$ echo 'tea = 25' > prices.txt && git commit -qam "Fix the tea price"
$ cd ../shop
$ git log --oneline --all
ceab8af (hotfix) Fix the tea price
bd8be6e (HEAD -> feature, main) Add tea
$ git worktree remove ../shop-hotfix
```

:::slides
title: Several desks, one archive
nodes:
  r: db 5,3.4 .git | all commits
  a: panel 0,0 shop/ | feature
  b: panel 5,0 shop-hotfix/ | hotfix
  c: agent 10,0 shop-agent/ | agent-1
frames:
  - title: "One archive"
    text: "The history exists only once, however many folders there are. That's why it takes hardly any space and is there in a second."
    links: ["a -> r"]
    hot: [r]
  - title: "Several folders"
    text: "Each with its own files, its own branch, its own staging area."
    links: ["a -> r", "b -> r"]
    hot: [a, b]
  - title: "One per agent"
    text: "Two coding agents in the same folder overwrite each other's files. With one worktree each, both work in peace, and you get two branches for reviewing."
    links: ["a -> r", "b -> r", "c -> r"]
    hot: [c]
:::

:::quiz
questions:
  - q: "`git worktree add ../x main`, although you're on `main`. What happens?"
    options: ["It works", "Refused: a branch can only be checked out in one folder. Take a new branch with -b", "main is copied", "The first folder's changed"]
    answer: 2
    why: "Otherwise a commit in one would pull the ground away from under the other."
  - q: "In the new worktree the application doesn't start. Why, probably?"
    options: ["Git error", "Wrong branch", "Too little space", "Ignored things are missing: .env, node_modules, .venv. Only what's committed comes along"]
    answer: 4
    why: "Write a small script `setup.sh` that installs and copies the .env. And be careful with fixed ports and the shared local database: two applications want the same one."
:::

:::compare
title: Which one when?
tabs:
  - label: Stash
    text: |
      Interruption for five minutes.
  - label: Worktree
    text: |
      Two things **at the same time**: a long build, a hotfix, looking at a pull request, agents.
  - label: Second clone
    text: |
      Really separate: other settings, other hooks. Twice the space, and exchange only via push.
:::

## Submodule: a bookmark in somebody else's book

Your project needs code from **another repository**. A submodule remembers its address and **exactly one commit**. Not "the newest", but page 214.

```text
$ git submodule --quiet add /srv/shared-lib.git lib
$ git commit -qm "Use the shared library"
$ cat .gitmodules
[submodule "lib"]
	path = lib
	url = /srv/shared-lib.git
$ git ls-tree HEAD lib
160000 commit 39858756ae967e1f6761420f40277bd815270ddb	lib
```

`160000 commit`: in the folder tree there's no folder but a pointer to a commit. Hence the main project never gets a different library state without your wanting it. That's the good thing about it.

:::order
prompt: "Update the library"
items:
  - "`cd lib`, `git fetch`, `git switch --detach v1.1`"
  - "Back in the main project: `git status` shows `modified: lib (new commits)`"
  - "Tests"
  - "`git add lib`, `git commit`: the bookmark's been moved"
  - "Everybody else: `git pull`, **and** `git submodule update --init`"
why: "The last step is forgotten by everybody. With `git config --global submodule.recurse true`, pull and switch do it by themselves."
:::

:::cards
title: The four classic traps
items:
  - {front: "Folder's empty after cloning", back: "`git clone --recurse-submodules`, or afterwards `git submodule update --init --recursive`."}
  - {front: "\"reference is not a tree\"", back: "Somebody committed in lib and only pushed the main project. The bookmark points to a page nobody else has. `git push --recurse-submodules=check` prevents it."}
  - {front: "Commits in lib are gone", back: "A submodule is in a detached HEAD. First create a branch, then commit."}
  - {front: "The pull request shows just one changed hash", back: "`git diff --submodule=log` shows which commits lie behind it."}
:::

## Usually there's something better

:::sort
prompt: How do you share code?
buckets: [Package, Same repository, Submodule]
items:
  - {text: "A library with versions, used by five projects", into: Package, why: "npm, PyPI, Maven, also privately. The lock file is the bookmark, and everybody already knows the tool."}
  - {text: "App and server always change together", into: Same repository, why: "One commit for both (monorepo)."}
  - {text: "Firmware that needs the exact source of a C library", into: Submodule, why: "There's no package, and it's got to be compiled along."}
  - {text: "Three small helper functions", into: Same repository, why: "Copying is allowed. Really."}
:::

:::note
kind: tip
title: Worktrees and agents
text: "Coding agents such as Claude Code can create a worktree themselves. Agree on a place (for example `.worktrees/`, in `.gitignore`), clear up with `git worktree remove`, and remember that you're now the bottleneck: four agents in parallel means four branches somebody has to read."
:::

:::video
youtube_id: oI631eCAQnQ
title: "You need to use Git Worktrees"
channel: Andrew Burgess
minutes: 6
why: "Everyday life with several folders, from creating to clearing up."
:::

:::think
prompt: |
  Your company has 12 services in 12 repositories and a library `common` that's in all of them as a submodule. A change in `common` takes two weeks until it's everywhere, and three services are a year behind. What would you change?
answer: |
  First the good news: that three are a year behind **and still work** is what the bookmark's there for. If everyone always took "the newest", a mistake in `common` would've brought down 12 services at once.

  The trouble is that updating is manual work: 12 times switch, test, commit, pull request. So nobody does it.

  **Option 1, package instead of submodule.** `common` gets version numbers and is published to a private registry. A bot (Renovate, Dependabot) opens a pull request in all 12 services for each version, tests run, if green, merge. Two weeks become a day, and you can see who's behind. That's my recommendation, since hardly anything else changes.

  **Option 2, a monorepo.** All 12 plus `common` in one. A change in `common` changes all users **in the same commit**, there's no "behind" any more. It costs: a build tool that only builds what's affected, access rights, moving house. Worth it if the services often change together and the teams sit close together.

  **Option 3, the question before that:** what's in `common`? If it's grown into a drawer for everything, with date helpers, database models and business rules, then all 12 are chained to each other through it. Often the best thing is to **make it smaller**: what only two services need goes there. What remains rarely changes, and the problem is half as large.

  I'd begin with 3 (look, two days), then 1. And for the three stragglers: a year's distance is a small project of its own, one after another, not on the side.
:::
