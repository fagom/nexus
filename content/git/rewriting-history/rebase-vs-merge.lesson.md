---
title: Told as it was, or told as it reads best
level: intermediate
minutes: 10
summary: "Two people write a report about the same trip. One: 'Meanwhile Ravi was at the station, and we were still eating.' The other tells it in one line, one thing after the other. Merge and rebase are these two ways of telling. Neither's wrong, but only one of them invents a little."
outcomes:
  - Explain what a rebase does
  - Resolve conflicts in a rebase
  - Decide between the two for your team
  - Apply the golden rule
key_points:
  - Merge joins two lines. Rebase replays your commits on a new base.
  - A merge asks once, a rebase possibly at each commit.
  - After the rebase they're new commits.
  - Never rebase what others have already fetched.
  - Update your own branch with rebase, bring it into main with merge or squash.
references:
  - {kind: docs, title: "Rebasing", url: "https://git-scm.com/book/en/v2/Git-Branching-Rebasing", source: Pro Git, minutes: 15, why: "With the famous section \"The Perils of Rebasing\"."}
  - {kind: article, title: "git rebase: what can go wrong?", url: "https://jvns.ca/blog/2023/11/06/rebasing-what-can-go-wrong-/", source: Julia Evans, minutes: 12, why: "An honest collection of the problems from practice, with ways out."}
  - {kind: docs, title: "git rebase", url: "https://git-scm.com/docs/git-rebase", source: Git, minutes: 15, why: "Also --onto and --update-refs, for stacked branches."}
interview:
  - q: Rebase or merge?
    level: intermediate
    a: "To bring my own branch up to date I take rebase, my commits are then on top and the diff is clean. To bring finished work into main I take a merge or a squash, main is never rewritten. The boundary is whether somebody else has built on the commits. In the end the convention of the team counts for more than my preference."
  - q: Why are ours and theirs swapped in a rebase?
    level: advanced
    a: "Because Git switches to the new base first and then applies my commits one after another. So from Git's point of view ours is the base, for example main, and theirs is my commit that is just being applied. In a merge I'm standing on my own branch, there ours is mine."
---
You come back from a trip and tell people about it.

**Version one:** "While we were still eating, Ravi was already at the station. Then we met at the platform." Precise, with two strands.

**Version two:** "Ravi went to the station. Then we ate. Then we went to the platform." One line, easy to follow. Only that it didn't happen quite like that.

That's merge and rebase.

## The same starting point

You've got a branch with two commits, and in the meantime `main` has moved on:

```text
$ git log --oneline --graph --all
* 4e7f2f7 (HEAD -> main) Add tax
| * 3812dae (discount) Test discount
| * aaeb3f2 Add discount
|/  
* 50b5dc7 Add the shop
```

:::slides
title: Rebase, step by step
nodes:
  o: note 0,1.6 A
  m: note 4,0 B | main
  x: note 4,3.2 x
  y: note 8,3.2 y
  x2: note 8,0 x'
  y2: note 12,0 y'
frames:
  - title: "Before"
    text: "Your branch starts at A. main is already at B."
    links: ["m -> o", "x -> o", "y -> x"]
    hot: [x, y]
  - title: "Put your work aside, go to main"
    text: "Git remembers x and y as **changes**, and starts from B."
    links: ["m -> o", "x ..> o", "y ..> x"]
    hot: [m]
  - title: "Apply x again"
    text: "The same change, a different predecessor. So a new commit x'."
    links: ["m -> o", "x ..> o", "y ..> x", "x2 ~> m"]
    hot: [x2]
  - title: "Apply y again"
    text: "Now it looks as if you'd only started today. The old x and y have no label any more."
    links: ["m -> o", "x ..> o", "y ..> x", "x2 -> m", "y2 ~> x2"]
    hot: [y2]
:::

```text
$ git switch -q discount
$ git rebase -q main
$ git log --oneline --graph --all
* 639d03f (HEAD -> discount) Test discount
* 791c338 Add discount
* 4e7f2f7 (main) Add tax
* 50b5dc7 Add the shop
```

One line. Compare the hashes of your two commits with those above: **different ones**.

With a merge instead, the two old ones would stay, and there'd be a third commit that ties the lines together.

:::compare
title: What you get, what you pay
tabs:
  - label: Merge
    text: |
      + Nothing's rewritten, always safe
      + Shows how it was
      + Conflicts at most once
      − With many people the graph becomes a plate of noodles
  - label: Rebase
    text: |
      + A straight, readable line
      + Your diff shows only your work
      − New hashes, so a force push
      − The same conflict possibly several times
      − The intermediate states were never tested like that
:::

## Conflicts in a rebase

Git applies commit by commit. At any one of them it can get stuck.

:::order
prompt: "Get through a rebase with conflicts"
items:
  - "`git status`: which commit is being applied, which files?"
  - "Resolve the conflict, **as it should look after this commit**, not yet as it will be in the end"
  - "`git add file`"
  - "`git rebase --continue`"
  - "Repeat until it's finished"
  - "Tests, then `git push --force-with-lease`"
why: "No `git commit` here. And if it gets too much: `git rebase --abort`, then a merge. One conflict instead of seven is a perfectly good reason."
:::

:::quiz
questions:
  - q: "In a rebase of your branch onto main you want to keep **your** version. Which one is it?"
    options: ["--ours", "Both", "Neither", "--theirs: you're standing on main, and your commit is what's coming in"]
    answer: 4
    why: "The other way round from a merge. It's better to look at the content than to rely on the word."
  - q: "Your branch has 12 commits, the same file in nearly all of them, and main has completely rewritten it. What's the most pleasant way?"
    options: ["Rebase, 12 times", "First combine to one commit (rebase -i onto your own starting point), then rebase onto main. Or simply merge", "Start again", "Force on main"]
    answer: 2
    why: "Fewer commits, fewer stops."
:::

## The golden rule

> **Never rebase commits that others have already fetched.**

What happens otherwise: Ravi has built on your `x`. You make `x'` out of it and force the push. Ravi's `git pull` finds both, `x` (his) and `x'` (yours), and merges them. Now every commit's there twice, with the same message. If you rebase once more, three times.

If it's happened to you as Ravi: `git fetch`, then `git rebase origin/branch`. Git recognises commits with the same change and leaves them out.

:::sort
prompt: What do you use?
buckets: [Rebase, Merge]
items:
  - {text: "Your own branch, bring it up to date in the morning", into: Rebase, why: "Nobody else has it."}
  - {text: "A finished feature into `main`", into: Merge, why: "Or squash. main itself is never rewritten."}
  - {text: "A branch shared by three people, fetch main in", into: Merge, why: "Otherwise their work hangs in the air."}
  - {text: "`git pull`, you have one local commit", into: Rebase, why: "`git pull --rebase` saves a pointless merge commit."}
:::

:::note
kind: insight
title: "Which is better?"
text: "People have argued about this for fifteen years, and there are excellent projects with both. What's decisive is that **everybody in the team does the same**. The most common mixture today: your own branch with rebase, into main with squash. Then everybody has a straight main, and hardly anybody has to think about it."
:::

:::cards
title: For later
items:
  - {front: "`git rebase --onto main old-base`", back: "Move only the commits after `old-base`. When your branch began on another branch that has been squashed in the meantime."}
  - {front: "`git rebase --update-refs`", back: "With several branches built on one another, it takes all the labels along."}
  - {front: "`git range-diff main old new`", back: "Compares the commits before and after. Has something changed that shouldn't have?"}
:::

:::video
youtube_id: 0chZFIZLR_0
title: "Git MERGE vs REBASE: Everything You Need to Know"
channel: ByteByteGo
minutes: 5
why: "Merge, rebase and squash side by side as an animation."
:::

:::think
prompt: |
  You rebased your branch onto `main`. No conflicts at all. You push with force. An hour later the tests fail, although they were green before the rebase, and `main` was green too. How can that be, and which commit do you look at?
answer: |
  Two green states, combined, needn't be green. Git has put the texts together, not the meaning. For example: on `main`, `price(item)` now returns paise instead of rupees. Your new code calls `price` and adds something to it in rupees. Not one line in common, no conflict, wrong result.

  With a **merge** it would've been just the same mistake. The difference lies in finding it:

  - With a merge there's exactly **one** suspect: the merge commit. Both sides were fine by themselves.
  - With a rebase it's hidden in one of your commits, `x'` or `y'`. These have never existed in this form, and nobody has tested each one. The message is from Tuesday, the mistake from today.

  So search: `git rebase --exec "pytest -q" main` runs the tests after each of your commits and stops at the first bad one. Or `git range-diff` to see whether something's been changed.

  And then the actual cause isn't your commit but the changed meaning of `price` on main. The lesson from it: if you change what something means, change the **name** too (`price_in_paise`). Then it wouldn't have been a silent mistake but a loud one.

  Habit: after every rebase, run the tests **before** the push. "No conflicts" is a statement about lines.
:::
