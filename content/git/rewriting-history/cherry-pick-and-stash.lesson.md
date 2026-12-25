---
title: Just one dish, and quickly clear the table
level: intermediate
minutes: 9
summary: "You don't want the whole menu, just the one dessert. And in the middle of cooking, the phone rings, so everything goes in the fridge for a moment. Cherry-pick and stash are these two, and together they save you when you've committed to the wrong branch."
outcomes:
  - Bring a single commit to another branch
  - Put unfinished work aside and get it back
  - Move commits from the wrong branch
  - Know when a worktree is better
key_points:
  - Cherry-pick copies the change, not the commit.
  - "-x writes down where it comes from."
  - A stash without -u leaves new files lying about.
  - A stash is a parking space, not a warehouse.
  - "Wrong branch: first a new label, then move the old one back."
references:
  - {kind: docs, title: "Stashing and Cleaning", url: "https://git-scm.com/book/en/v2/Git-Tools-Stashing-and-Cleaning", source: Pro Git, minutes: 12, why: "All variants, including individual pieces and a branch from a stash."}
  - {kind: docs, title: "git cherry-pick", url: "https://git-scm.com/docs/git-cherry-pick", source: Git, minutes: 8, why: "Also ranges, -x, and -m for merge commits."}
  - {kind: docs, title: "git stash", url: "https://git-scm.com/docs/git-stash", source: Git, minutes: 8, why: "For looking up: push, pop, apply, --keep-index."}
interview:
  - q: When do you use cherry-pick, and what's its drawback?
    level: intermediate
    a: "When I need a single change on another branch, typically a bug fix from main on a release branch. The drawback is that a copy with a new hash is created, so the same change is in the history twice, and Git doesn't know that they belong together. With -x at least the origin's in the message. If I'm constantly picking, my branching model is wrong."
  - q: What's the difference between stash pop and stash apply?
    level: beginner
    a: "Both bring the changes back. pop also deletes the stash if it worked, apply keeps it. If there's a conflict, pop keeps it too. I take apply if I want to try the same thing on several branches."
---
## Just the one dessert

A bug has been fixed on `main`. Your customers are running version 1.4, on the branch `release-1.4`. They need the repair **now**, but not the half-finished new shopping cart that's also on `main`.

You don't want the menu. You want one dish.

```text
$ git log --oneline main
4b1b162 (HEAD -> main) Continue the new cart
e3fe154 Round tax per invoice
a6539a3 Begin the new cart
c1892cc (release-1.4) Release 1.4
$ git switch -q release-1.4
$ git cherry-pick -x main~1
[release-1.4 36d5efc] Round tax per invoice
 Date: Thu Jan 1 10:10:00 2026 +0530
 1 file changed, 1 insertion(+)
 create mode 100644 tax.txt
$ git log -1 --format=%B
Round tax per invoice

(cherry picked from commit e3fe154152643c4e54b21c47e013207dbb9c031d)
```

:::slides
title: Copied, not moved
nodes:
  a: note 0,2.6 v1.4
  b: note 4.5,2.6 cart 1
  f: note 9,2.6 Fix
  c: note 13.5,2.6 cart 2 | main
  f2: note 4.5,0 Fix' | release-1.4
frames:
  - title: "One of them is needed"
    links: ["b -> a", "f -> b", "c -> f"]
    text: "Only the fix."
    hot: [f]
  - title: "The change is applied anew"
    text: "Git calculates the difference between `cart 1` and `Fix`, and applies it to release-1.4. A new commit with a new hash."
    links: ["b -> a", "f -> b", "c -> f", "f ~> f2: the change", "f2 ~> a"]
    hot: [f2]
:::

`-x` writes the origin in the message. In a year somebody will ask: "Is the fix in 1.4?" Then you'll be glad.

:::quiz
questions:
  - q: "The cherry-pick gives a conflict, although the fix is only two lines. Why?"
    options: ["Git is broken", "Because of -x", "Always happens", "The lines around it look different on release-1.4, since cart 1 changed them"]
    answer: 4
    why: "The fix was written for a different environment. Resolve, `git add`, `git cherry-pick --continue`. And test **on this branch**."
  - q: "You bring 30 commits from main to the release branch by cherry-pick every week. What does that tell you?"
    options: ["Everything's fine", "Use more -x", "The branch has lived too long, or too much isn't finished. Better to release more often", "Use stash"]
    answer: 3
    why: "Cherry-pick is for exceptions. As a routine, you're building the same history twice by hand."
:::

## Into the fridge for a moment

You're in the middle of something, five files open. Then: "Could you quickly look at the bug on main?"

```text
$ git switch -q main
$ echo 'half a sentence' >> cart.txt; echo 'idea' > notes.txt
$ git stash push -u -m "cart: totals half done"
Saved working directory and index state On main: cart: totals half done
$ git status --short
$ git stash list
stash@{0}: On main: cart: totals half done
```

Table's clear. Look at the bug, repair it. Then:

```text
$ git stash pop
On branch main
Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   cart.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	notes.txt

no changes added to commit (use "git add" and/or "git commit -a")
Dropped refs/stash@{0} (98513eb1626a9259ae91fe4e25b27cfa3187f841)
```

:::note
kind: warning
title: "`-u` is easily forgotten"
text: "Without `-u`, `git stash` only takes files that Git already knows. `notes.txt` would stay lying there, and perhaps go along into the next commit on the wrong branch."
:::

:::cards
title: Stash in everyday life
items:
  - {front: "`git stash pop`", back: "Bring back and delete. If there's a conflict, it's kept."}
  - {front: "`git stash apply`", back: "Bring back, and keep a copy."}
  - {front: "`git stash show -p`", back: "What's in there?"}
  - {front: "`git stash push cart.txt`", back: "Only this file."}
  - {front: "`git stash branch rescue`", back: "Make a branch from it, at the commit where it was made. If pop has a conflict."}
:::

## Parking space, not warehouse

:::compare
title: Put aside, but how?
tabs:
  - label: Stash
    text: |
      For **minutes**. Quick, but nameless, only on your computer, and easily forgotten. Everybody has a stash from March.
  - label: A commit "wip"
    text: |
      For **hours to days**. Has a name, is on the right branch, can be pushed. Continue later with `git reset HEAD~1`, or tidy it up with rebase.
  - label: Worktree
    text: |
      For **two things at the same time**. A second folder with another branch, nothing has to be put away, the tests in the first go on running. Has its own lesson.
:::

## Committed on the wrong branch

Two commits, and only now you notice: you were on `main`.

No reason to panic. A branch is a label, so you only need to move labels.

:::slides
title: Two labels
nodes:
  a: note 0,1.6 A
  x: note 4.5,1.6 x
  y: note 9,1.6 y
  m: doc 9,3.6 main
  f: doc 9,-0.2 feature
frames:
  - title: "Oh"
    text: "x and y were meant for `feature`."
    links: ["x -> a", "y -> x", "m -> y"]
    hot: [m]
  - title: "First: a new label"
    text: "`git branch feature`. Now the work's safe."
    links: ["x -> a", "y -> x", "m -> y", "f ~> y"]
    hot: [f]
  - title: "Then: main back"
    text: "`git reset --hard origin/main`. (Uncommitted things? Stash first!)"
    links: ["x -> a", "y -> x", "m ~> a", "f -> y"]
    hot: [m]
  - title: "Go there"
    text: "`git switch feature`. Finished, and nothing copied."
    links: ["x -> a", "y -> x", "m -> a", "f -> y"]
    hot: [f]
:::

:::order
prompt: "The same, as commands"
items:
  - "`git status`: nothing uncommitted?"
  - "`git branch feature`"
  - "`git reset --hard origin/main`"
  - "`git switch feature`"
why: "If you do the reset first, you've got to look for the commits in the reflog. Works too, but costs nerves."
:::

If `feature` **already exists**: there `git cherry-pick main~2..main` (the last two), then set `main` back.

:::sort
prompt: Which tool?
buckets: [cherry-pick, stash, move labels]
items:
  - {text: "A fix from main is also needed in version 1.4", into: cherry-pick, why: "One change, another place."}
  - {text: "Quickly fetch the newest main, but files are changed", into: stash, why: "Or `git pull --autostash`, does it by itself."}
  - {text: "Committed on main instead of on a new branch", into: move labels, why: "The commits themselves are right."}
  - {text: "Nothing committed yet, but on the wrong branch", into: stash, why: "Often even `git switch` alone is enough, it takes the changes along if nothing's in the way."}
:::

:::video
youtube_id: lH3ZkwbVp5E
title: "Git Stash In 5 Minutes"
channel: Colt Steele
minutes: 5
why: "Putting aside and bringing back, with the usual traps."
:::

:::think
prompt: |
  A critical bug in production, version 1.4. The fix also belongs on `main`. Two ways: (a) repair it on `release-1.4` and bring it to `main` afterwards, (b) repair it on `main` and cherry-pick it to `release-1.4`. Which do you choose, and what can go wrong with the other?
answer: |
  **(b), first `main`**, as the rule. The reason's human: if you repair it on the release branch, the customer's happy, everybody breathes a sigh of relief, and **nobody remembers** to bring it to main. Six weeks later 1.5 comes out, made from main, and the bug's back. Customers forgive a bug. They don't forgive the same one twice.

  With (b), forgetting is noticed at once: 1.4 is still broken.

  But there are exceptions. If the place on `main` has been completely rewritten, the fix isn't applicable there. Or main isn't even runnable at the moment, and it burns. Then (a), and at **the same moment**, a ticket or, better, the pull request for main.

  In both cases:

  - `-x`, so that the origin can be found.
  - A **test** that goes along. If the fix is missing on one of the branches, it fails there. That's a better reminder than any list.
  - Test on the release branch itself. The same two lines in another environment aren't the same repair.

  And after it's over, the question: why's such a long distance between main and production? If you release daily, there's only one branch, and the whole question disappears.
:::
