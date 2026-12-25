---
title: Four ways back
level: beginner
minutes: 10
summary: "Spilt something, put it in the wrong box, sealed it wrongly, or already posted it? Each needs a different way back. With one question first (\"does anybody else have it already?\") you never choose the dangerous one."
outcomes:
  - Discard changes and empty the box
  - Correct the last commit
  - Take back a shared commit
  - Know what can't be recovered
key_points:
  - restore for files, reset for my own commits, revert for shared ones.
  - revert deletes nothing. It adds the opposite.
  - What was committed can nearly always be found again.
  - What was never committed is gone after restore or reset --hard.
references:
  - {kind: docs, title: "Undoing Things", url: "https://git-scm.com/book/en/v2/Git-Basics-Undoing-Things", source: Pro Git, minutes: 8, why: "amend, unstage and discard with all the outputs."}
  - {kind: docs, title: "Reset Demystified", url: "https://git-scm.com/book/en/v2/Git-Tools-Reset-Demystified", source: Pro Git, minutes: 20, why: "The best explanation of soft, mixed and hard, with drawings of the three places."}
  - {kind: article, title: "Oh Shit, Git!?!", url: "https://ohshitgit.com/", source: Katie Sylor-Miller, minutes: 5, why: "Emergency recipes in plain language. For the bookmark bar."}
interview:
  - q: What's the difference between reset and revert?
    level: beginner
    a: "reset moves the branch back to an earlier commit, so the later ones disappear from its history. That's fine as long as only I have them. revert creates a new commit that cancels out an old one, the history stays. On branches that others use I always take revert, otherwise the old commits come back with the next push of a colleague, and everybody has diverging histories."
  - q: "What do --soft, --mixed and --hard do?"
    level: intermediate
    a: "All three move the branch. Soft only does that, so the changes are still staged. Mixed, the default, also empties the staging area, the changes are in the files. Hard also overwrites the files, uncommitted changes are gone then. The three options therefore correspond to the three places, how far back the reset reaches."
---
You're packing a parcel, and something goes wrong. What to do depends on **how far** you'd got:

1. Spilt something on the desk
2. Put the wrong thing in the box
3. Sealed it, but it's still with you
4. Already posted it

:::compare
title: One question, one command
tabs:
  - label: 1. On the desk
    text: |
      `git restore prices.txt`

      The file's again as in the box (or in the last commit). **Your change is gone, for good.**
  - label: 2. In the box
    text: |
      `git restore --staged prices.txt`

      Out of the box, the change stays on the desk. Harmless.
  - label: 3. Sealed, still with me
    text: |
      `git commit --amend` for the last one, `git reset HEAD~1` for "undo it".
  - label: 4. Posted
    text: |
      `git revert <hash>`: send a second parcel that cancels the first.
:::

## In the folder and in the box

```text
$ echo 'tea = 9999' > prices.txt
$ git add prices.txt
$ git restore --staged prices.txt
$ git status --short
 M prices.txt
$ git restore prices.txt
$ cat prices.txt
tea = 20
rice = 60
```

After the first `restore`, 9999 is still in the file. After the second, not any more. There's no way back for that one: Git never had it.

## Commits that only you have

**Correct the last one.** A typing error in the message, a file forgotten:

```text
$ echo 'salt = 15' > spices.txt
$ git add spices.txt
$ git commit --amend -m "Add rice and spices"
[main 5dd6a23] Add rice and spices
 Date: Thu Jan 1 10:00:00 2026 +0530
 2 files changed, 2 insertions(+)
 create mode 100644 spices.txt
```

As if you'd opened the parcel once more. (Strictly speaking, it's a **new** parcel with a new hash, the old one's thrown away.)

**Take back.** `git reset HEAD~1` = "move the branch back by one commit". How far should the reset reach?

:::slides
title: "Soft, mixed, hard: three places, three depths"
frames:
  - title: "Before"
    text: "Last commit: `rice = 60` added. The same in all three places."
    viz:
      - {type: table, rows: [without rice, with rice], cols: [branch, box, folder], cells: [["", "", ""], [x, x, x]], tones: {"1,0": active, "1,1": active, "1,2": active}}
  - title: "reset --soft HEAD~1"
    text: "Only the branch goes back. Everything's still in the box, ready for a better commit."
    viz:
      - {type: table, rows: [without rice, with rice], cols: [branch, box, folder], cells: [[x, "", ""], ["", x, x]], tones: {"0,0": amber, "1,1": active, "1,2": active}}
  - title: "reset HEAD~1 (mixed, the default)"
    text: "The box too. Your work's on the desk."
    viz:
      - {type: table, rows: [without rice, with rice], cols: [branch, box, folder], cells: [[x, x, ""], ["", "", x]], tones: {"0,0": amber, "0,1": amber, "1,2": active}}
  - title: "reset --hard HEAD~1"
    text: "The desk too. Uncommitted things are lost."
    viz:
      - {type: table, rows: [without rice, with rice], cols: [branch, box, folder], cells: [[x, x, x], ["", "", ""]], tones: {"0,0": bad, "0,1": bad, "0,2": bad}}
:::

:::quiz
questions:
  - q: "You've committed five minutes ago, but forgotten a file. Nobody has it yet. What's best?"
    options: ["git add file, then git commit --amend", "git revert HEAD", "git reset --hard", "Clone anew"]
    answer: 1
    why: "One clean commit instead of two."
  - q: "You've already pushed three commits to `main`, colleagues have fetched them. The middle one's wrong. What do you do?"
    options: ["git reset --hard HEAD~3 and force push", "git revert <hash of the middle one>", "Delete the branch", "Amend"]
    answer: 2
    why: "revert works with any commit, not only the last. The other two stay."
:::

## Commits that others have

```text
$ git revert --no-edit HEAD
[main 3938c51] Revert "Add rice and spices"
 Date: Thu Jan 1 11:40:00 2026 +0530
 2 files changed, 2 deletions(-)
 delete mode 100644 spices.txt
$ git log --oneline
3938c51 (HEAD -> main) Revert "Add rice and spices"
5dd6a23 Add rice and spices
14729b5 Add the first price
```

In the history it now says: it was there, and it was taken back. That's not a disgrace but honest, and nobody's surprised.

If you did a `reset` instead and pushed by force, your colleagues would still have the old commits. With their next push, the mistake would be back, and with it a quarrel.

:::order
prompt: "The questions before you undo something"
items:
  - "`git status`: where's the change?"
  - "Is there something uncommitted that I still need? Then commit it first"
  - "Does anybody else have this commit?"
  - "Yes: `revert`. No: `amend` or `reset`"
  - "Look at `git log` and `git status`"
why: "Step 2 is your insurance. A commit called \"wip\" costs nothing and can be removed later."
:::

## What's really gone

:::sort
prompt: Can it be brought back?
buckets: ["Yes", Gone]
items:
  - {text: "Commits after `git reset --hard HEAD~3`", into: "Yes", why: "They're still in the repository. `git reflog` finds them (its own lesson)."}
  - {text: "An uncommitted change after `git restore`", into: Gone, why: "Git never stored it. Perhaps the editor's undo or local history helps."}
  - {text: "The commit replaced by `--amend`", into: "Yes", why: "Also in the reflog."}
  - {text: "New files after `git clean -f`", into: Gone, why: "Always first `git clean -n`: shows what it'd delete."}
  - {text: "A deleted branch", into: "Yes", why: "Only the label's gone, the commits are there."}
:::

:::note
kind: warning
title: Three commands without a safety net
text: "`git restore <file>`, `git reset --hard` and `git clean -f` delete things Git has never seen, and don't ask. Before typing one of them, half a second for `git status`."
:::

In older instructions you see `git checkout -- file` for discarding and `git reset HEAD file` for taking out of the box. They still work. `restore` was introduced because `checkout` could do too much.

:::video
youtube_id: GytsxgB4-HU
title: "Undo a git commit - git reset/revert - pushed/not pushed"
channel: Philomatics
minutes: 3
why: "Just the one question that matters: pushed or not?"
:::

:::think
prompt: |
  Friday, 18:00. You wanted to discard a single file and typed `git reset --hard`. There were four hours of uncommitted work in it, two files of it already with `git add`. What's gone, what can still be found, and what habit follows from it?
answer: |
  Take a breath, and **don't type anything else**, and don't close the editor.

  - **The two files with `git add`:** can be rescued! `add` has already stored the content in the repository, only without a name. `git fsck --lost-found` lists such ownerless pieces and puts them in `.git/lost-found/other/`. The file names are missing, you recognise them by the content.
  - **The others:** Git never saw them. Outside Git there are chances: the editor's undo (if it's still open), "Local History" in VS Code or IntelliJ, Time Machine. In IntelliJ that's often enough to get nearly everything back.

  The habits:

  1. **Commit more often.** Four hours are too long. On your own branch, a commit "wip" every half an hour. What's committed, you can hardly lose at all.
  2. `git restore file` when you mean **one** file. `reset --hard` means "everything".
  3. If you want to be rid of everything, but aren't quite sure: `git stash -u`. That puts it aside instead of deleting it. After a week you can still throw it away.

  And a small thing: `git add` is a kind of backup too. Not a good one. But today you would've been glad of it.
:::
