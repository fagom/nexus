---
title: A sticky note on the train
level: beginner
minutes: 9
summary: "Imagine history as a train, each carriage a commit. A branch isn't a second train. It's a sticky note on one of the carriages. Once you see that, creating, switching and deleting branches loses all its horror, even the famous detached HEAD."
outcomes:
  - Say what a branch is and what it costs
  - Create, switch and delete branches
  - Explain HEAD
  - Get out of a detached HEAD without losing anything
key_points:
  - A branch is a movable label on a commit. Nothing's copied.
  - HEAD says where you are.
  - When committing, the label you're on moves along.
  - Deleting a branch deletes the label, not the commits.
  - In a detached HEAD, give your work a name before you leave.
references:
  - {kind: docs, title: "Branches in a Nutshell", url: "https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell", source: Pro Git, minutes: 12, why: "With the drawings that made this picture well known."}
  - {kind: article, title: "git branches: intuition & reality", url: "https://jvns.ca/blog/2023/11/23/branches-intuition-reality/", source: Julia Evans, minutes: 10, why: "Why it feels different from how it is, and why both are fine."}
  - {kind: course, title: "Learn Git Branching", url: "https://learngitbranching.js.org/", source: Peter Cottle, minutes: 60, why: "A game in the browser: type commands and watch the labels move."}
interview:
  - q: What's a branch, technically?
    level: beginner
    a: "A reference, so a name for a commit hash, originally a small file with 40 characters. Creating one copies nothing, that's why it takes no time. If I commit while HEAD points to it, it's moved on to the new commit."
  - q: What's a detached HEAD, and is it dangerous?
    level: beginner
    a: "HEAD points directly to a commit instead of to a branch, for example after switching to a tag. Looking around is harmless. If I commit there, no label belongs to these commits, and when I leave they can only be found through the reflog until they get cleared away. So create a branch first with git switch -c."
---
The history is a **train**. Each carriage is a commit, coupled to the one in front.

Now you stick a **note** on the last carriage: `main`. That's a branch. Not a second track, not a copy of the train. A note.

```text
$ git log --oneline
a169ef0 (HEAD -> main) Add salt
bd8be6e Add tea
$ cat .git/refs/heads/main
a169ef043eb3696ff90782d72b1df2a420622e0f
```

That's all there is in it: the number of a carriage. Creating a branch means: write a second note.

```text
$ git switch -c new-prices
Switched to a new branch 'new-prices'
$ git log --oneline
a169ef0 (HEAD -> new-prices, main) Add salt
bd8be6e Add tea
```

Two notes on the same carriage. And a third thing: **HEAD**, "you are here". The arrow shows on which note you're standing.

## What happens when you commit

:::slides
title: The labels move
nodes:
  a: note 0,2 c1
  b: note 4,2 c2
  c: note 8,0.6 c3
  d: note 8,3.4 c4
  m: doc 4,4.2 main
  n: doc 4,0 new-prices
  h: user 0,0 HEAD
frames:
  - title: "Both on c2"
    text: "You're on `new-prices`."
    links: ["b -> a", "m -> b", "n -> b", "h ~> n"]
    hot: [h, n]
  - title: "git commit"
    text: "A new commit c3. The note you're **standing on** moves along. `main` stays."
    links: ["b -> a", "c ~> b", "m -> b", "n ~> c", "h -> n"]
    hot: [c, n]
  - title: "git switch main, git commit"
    text: "Your files look as they did at c2, then c4 is created. Now the train really does branch."
    links: ["b -> a", "c -> b", "d ~> b", "m ~> d", "n -> c", "h ~> m"]
    hot: [d, m]
:::

When you switch, Git changes the files in your folder to the state of the other branch. If you've got uncommitted changes that would be overwritten, it refuses. That's protection and not spite: commit or stash first.

:::quiz
questions:
  - q: "A project with 2 GB. How much space does a new branch need?"
    options: ["Practically none: a name and a hash", "2 GB", "200 MB", "It depends on the number of files"]
    answer: 1
    why: "So make lots of them. One for every idea."
  - q: "You're on `new-prices`, commit twice, and switch to `main`. Your changes are gone from the editor. What happened?"
    options: ["Lost", "All's well: the folder shows main now. git switch new-prices, and they're back", "You should have pushed", "An error"]
    answer: 2
    why: "Everybody gets a fright at this the first time."
:::

## The life of a branch

```text
$ echo 'rice = 60' >> prices.txt
$ git commit -qam "Add rice"
$ git switch main
Switched to branch 'main'
$ git merge new-prices
Updating a169ef0..6bb4245
Fast-forward
 prices.txt | 1 +
 1 file changed, 1 insertion(+)
$ git branch -d new-prices
Deleted branch new-prices (was 6bb4245).
```

Short, with one purpose, and tidied up afterwards. `-d` only deletes if the work's already been merged. With `-D` you force it. And even then only the note's gone: with the hash you get everything back (`git branch new-prices <hash>`).

:::sort
prompt: "A good name for a branch?"
buckets: [Good, Not so good]
items:
  - {text: "`fix/tax-rounding`", into: Good, why: "Kind and topic. You know what it's about."}
  - {text: "`asha`", into: Not so good, why: "What's in it? And the second task?"}
  - {text: "`feature/412-export-csv`", into: Good, why: "With the ticket number, for finding it again."}
  - {text: "`new-new-test2`", into: Not so good, why: "In two weeks nobody will know."}
:::

:::cards
title: Everyday commands
items:
  - {front: "`git branch`", back: "Which are there? The star's where you are."}
  - {front: "`git branch -vv`", back: "With the last commit and the matching branch on the server."}
  - {front: "`git switch -`", back: "Back to the previous one. Like `cd -`."}
  - {front: "`git branch -m new-name`", back: "Rename."}
  - {front: "`git branch --merged main`", back: "Which can go?"}
:::

`git checkout` can do all that too, and you'll see it in many instructions. `switch` is younger and only does the one thing.

## You are in 'detached HEAD' state

You'd like to see how things looked at an old commit:

```text
$ git switch --detach HEAD~1
HEAD is now at a169ef0 Add salt
$ git status | head -1
HEAD detached at a169ef0
```

HEAD now points directly to a carriage and not to a note. Looking around, testing: no problem at all. `git switch -` takes you back.

It only becomes tricky if you **commit** here. The new commit has no note. When you leave, nobody knows its number any more.

```text
$ git switch -c experiment
Switched to a new branch 'experiment'
```

A note on it, and it's an ordinary branch.

:::compare
title: How do you get into it?
tabs:
  - label: Deliberately
    text: |
      Looking at an old state, testing a tag: `git switch --detach v1.4`
  - label: Without noticing
    text: |
      `git checkout origin/main` or `git checkout <hash>`. Also in the middle of a rebase or a bisect, there it's normal.
:::

:::order
prompt: "You've committed twice in a detached HEAD. How do you save it?"
items:
  - "Don't switch away"
  - "`git switch -c rescued`"
  - "`git log --oneline`: are both there?"
  - "Back to `main` and merge if you want"
why: "Already switched away? Git told you the hash when you left. And if you've closed the window: `git reflog`."
:::

:::note
kind: insight
title: "\"Which commits are on this branch?\""
text: "Strictly speaking a branch points to **one** commit. What we mean by \"on the branch\" is: everything you reach from there by going backwards. That's why a commit can be on five branches at the same time. `git log main..new-prices` shows what you reach from the second but not from the first, so \"what's new\"."
:::

:::video
youtube_id: Ow3uc-oyhIo
title: "WTF is a detached HEAD in git?"
channel: Philomatics
minutes: 3
why: "Three minutes, and the message has lost its horror."
:::

:::think
prompt: |
  In your team a branch `develop-asha` has lived for four months, with 180 commits. Creating a branch costs nothing, as you've seen. What does this one cost all the same?
answer: |
  The branch costs nothing. The **distance** costs.

  In four months, `main` has moved on by perhaps 600 commits. Asha has built on a state that no longer exists. Then:

  - **Merging** gets expensive. Not twice as expensive as after two months but much more, since each change on one side can collide with each one on the other. Many conflicts, and nobody still remembers why something was the way it was.
  - **Quiet conflicts** are worse: Git merges without a murmur, but Asha calls a function that somebody has given a different meaning. No marker, only wrong numbers.
  - **Nobody can review it.** 180 commits, 9,000 lines: "Looks good to me."
  - **Nobody has any use of it.** For four months, no user has seen anything of the work, and there was no reaction.

  What now? Not one large merge on a Friday. Fetch `main` into the branch, and then take out pieces that can stand alone: first the renamings, then the new table, then the export. Each as a small branch, reviewed and merged within a day or two. What's not finished yet goes in **switched off** (a feature flag).

  Rule of thumb: a branch should live for days and not for weeks. The sticky note's free. The time it sticks there isn't.
:::
