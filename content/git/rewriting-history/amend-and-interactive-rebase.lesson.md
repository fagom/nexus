---
title: Tidy up before the visitors come
level: intermediate
minutes: 10
summary: "While cooking, the kitchen looks a mess, and that's fine. Before the guests come, you clear up. Your commits are like that too: wip, fix, oops. With amend and interactive rebase, five of them become two that somebody enjoys reading."
outcomes:
  - Correct the last commit
  - Combine, reorder and split commits
  - Use fixup and autosquash
  - Know when you mustn't do it
key_points:
  - A commit can't be changed. There's always a new one.
  - amend for the last one, rebase -i for a whole row.
  - commit --fixup plus autosquash is the quickest way.
  - Only commits nobody else has built on.
  - If it goes wrong, rebase --abort or the reflog.
references:
  - {kind: docs, title: "Rewriting History", url: "https://git-scm.com/book/en/v2/Git-Tools-Rewriting-History", source: Pro Git, minutes: 15, why: "Amend, reorder, squash and split, all with examples."}
  - {kind: docs, title: "git rebase", url: "https://git-scm.com/docs/git-rebase", source: Git, minutes: 15, why: "The section \"Interactive mode\" and --autosquash."}
  - {kind: docs, title: "git range-diff", url: "https://git-scm.com/docs/git-range-diff", source: Git, minutes: 5, why: "Compares two versions of the same commits. Shows what your rebase has really changed."}
interview:
  - q: What happens in a git commit --amend?
    level: intermediate
    a: "The last commit isn't changed but replaced. Git creates a new one with the same parent, the new content and a new hash, and moves the branch there. The old one's still in the repository for a while and can be found through the reflog. That's why a push is rejected afterwards if the old one was already on the server."
  - q: How do you clean up a branch before the review?
    level: intermediate
    a: "I look at the log since main and consider which steps a reader needs. Then git rebase -i, combine fixes with the commit they belong to, reword messages, perhaps change the order. While working I already use commit --fixup, then autosquash does the sorting. After that I check with git diff against the old state that the content is the same, and run the tests."
---
When you cook, the kitchen looks a mess. Peelings, three spoons, a pan you didn't need. That's normal. **Before the guests come**, you tidy up.

While working, your commits may look like this:

```text
$ git log --oneline
b5cd075 (HEAD -> export) test
2cf7206 fix typo
64577e5 wip
2aa4bfc Add CSV export
50b5dc7 (main) Add the shop
```

For you that's fine. Whoever's supposed to review it, or wants to know in two years why the total's rounded, only needs two: the export, and the test.

## The last one: amend

A typing error in the message? A file forgotten?

```text
$ git commit --amend -m "Test the export with an empty cart"
[export a43ac79] Test the export with an empty cart
 Date: Thu Jan 1 10:30:00 2026 +0530
 1 file changed, 1 insertion(+)
 create mode 100644 test.py
```

And with a file: `git add file`, then `git commit --amend --no-edit`.

It looks as if the commit had been changed. It hasn't. **Commits can't be changed**, since their name's calculated from the content. Git has made a new one and pushed the label on to it.

:::slides
title: What amend really does
nodes:
  a: note 0,1.6 c1
  b: note 5,0 c2 | old message
  n: note 5,3.2 c2' | new message
  l: doc 10,1.6 my-branch
frames:
  - title: "Before"
    text: "The branch points to c2."
    links: ["b -> a", "l -> b"]
    hot: [b]
  - title: "A new commit"
    text: "Same parent, other content, therefore **a different hash**."
    links: ["b -> a", "n ~> a", "l -> b"]
    hot: [n]
  - title: "Move the label"
    text: "c2 is still there, but nobody points to it any more. Only the reflog remembers."
    links: ["b ..> a", "n -> a", "l ~> n"]
    hot: [l, n]
:::

This picture applies to **everything** that "rewrites history".

## A whole row: rebase -i

`git rebase -i main` opens a list in the editor. The oldest is at the **top** (the other way round from the log):

```text
pick  1f0e2a1 Add CSV export
pick  a77c9d2 wip
pick  03be51c fix typo
pick  c4418e0 Test the export with an empty cart
```

You edit this list like a shopping list, save, close, and Git carries it out.

:::cards
title: The words you need
items:
  - {front: "`pick`", back: "Take it as it is."}
  - {front: "`fixup` (f)", back: "Merge into the one **above**, throw away the message. The most used."}
  - {front: "`squash` (s)", back: "The same, but you may combine the messages."}
  - {front: "`reword` (r)", back: "Only change the message."}
  - {front: "`edit` (e)", back: "Stop here, for example to split it."}
  - {front: "`drop` (d), or delete the line", back: "Away with it."}
:::

Move lines = change the order. We change lines 2 and 3 to `fixup`:

```text
$ git rebase -q -i main
$ git log --oneline
8c4ac92 (HEAD -> export) Test the export with an empty cart
0178276 Add CSV export
50b5dc7 (main) Add the shop
```

Four have become two. And the content?

```text
$ git diff ORIG_HEAD --stat
```

Empty: the result's **exactly the same as before**, only told better. Always make this check. (`ORIG_HEAD` is where you were before.)

:::quiz
questions:
  - q: "You want to combine \"fix typo\" with \"Add CSV export\", but there's another commit between them. What do you do?"
    options: ["Not possible", "Start again", "Amend twice", "Move the line directly below \"Add CSV export\" and write fixup in front of it"]
    answer: 4
    why: "fixup always goes into the one directly above. So sort first."
  - q: "You reword the message of the third-last commit. How many commits get a new hash?"
    options: ["3: it, and both after it, since each contains the hash of its parent", "1", "None", "All of them in the repository"]
    answer: 1
    why: "Hence the rule about shared commits: whoever changes one, changes all that follow."
:::

## The quick way

You know already while working where a correction belongs. Then say so at once:

`git commit --fixup <hash>`

creates a commit called `fixup! Add CSV export`. In the end:

`git rebase -i --autosquash main`

and all of them are already in the right place in the list. With `git config --global rebase.autoSquash true` it always happens.

:::order
prompt: "Split a commit that's too large"
items:
  - "`git rebase -i`, and `edit` in front of it"
  - "Git stops there: `git reset HEAD~1` (the changes are on the desk)"
  - "`git add -p`, `git commit`: the first part"
  - "`git add .`, `git commit`: the rest"
  - "`git rebase --continue`"
why: "The reset without --hard is the trick: the commit's gone, the work's still there."
:::

## Only what's yours

:::sort
prompt: Rewrite or not?
buckets: ["Yes", "No, never"]
items:
  - {text: "Local commits, never pushed", into: "Yes", why: "Nobody has seen them."}
  - {text: "Your own feature branch, before the review", into: "Yes", why: "Then `git push --force-with-lease`."}
  - {text: "`main`", into: "No, never", why: "Everybody has it. Their histories would no longer fit."}
  - {text: "A branch on which a colleague is working with you", into: "No, never", why: "Unless you talk about it first."}
  - {text: "Your branch in the middle of a review", into: "Yes", why: "But with care: reviewers no longer see what's new since yesterday. Better to add fixup commits and combine them only at the end."}
:::

:::note
kind: tip
title: Three ways out
text: "In the middle: `git rebase --abort`, everything as before. Afterwards: `git reset --hard ORIG_HEAD`. Even later: `git reflog`. And if you don't trust it, first `git branch safety`, that costs nothing."
:::

:::compare
title: Is it worth the effort?
tabs:
  - label: "Yes"
    text: |
      If your team merges the individual commits (merge commit or rebase). Then they're there for years, and `blame` and `bisect` use them.
  - label: Hardly
    text: |
      If your team squashes. Then in the end everything becomes one commit anyway. Tidying up helps only the review.
:::

:::video
youtube_id: 42392W7SgnE
title: "git interactive rebase - Undo, Edit & Squash git commits with a single command"
channel: Philomatics
minutes: 8
why: "The list in the editor, live, with every one of the words."
:::

:::think
prompt: |
  Your branch has these commits: `Rename Cart to Basket`, `Add discount`, `fix rename in tests`, `wip`, `discount works`, `Fix crash with empty basket (was there before)`. What should a reader find in the end, and which instructions do you give for it?
answer: |
  Three topics, so three commits, and in an order that's easy to read:

  1. `Fix crash with an empty basket`: right at the front. It's independent, and could go into production today, alone.
  2. `Rename Cart to Basket`: purely mechanical, the reader can skim it.
  3. `Add discount`: the interesting part, without a rename in between.

  The list for it:

  ```text
  pick  … Fix crash with empty basket (was there before)
  pick  … Rename Cart to Basket
  fixup … fix rename in tests
  pick  … Add discount
  fixup … wip
  fixup … discount works
  ```

  There's a trap: the bug fix was written **after** the renaming, so contains `Basket`. If you move it to the front, there'll be a conflict, because there it's still called `Cart`. Two ways: resolve it (then again at the renaming), or leave it in second place. If the conflict's larger than the benefit, leave it.

  Then: tests, ideally after **every** commit, for instance `git rebase -i --exec "pytest -q" main`. Otherwise you may have a commit in the middle that doesn't run at all, and somebody will trip over it with `bisect`.

  And the best solution would've been: own branch for the bug fix. Then it would have been live two days ago.
:::
