---
title: The baker's rhythm
level: beginner
minutes: 9
summary: "Mix, check, bake, write down. A baker repeats the same short loop all day. With Git it's: edit, look, choose, commit. Whoever can do this and read the three answers of Git has 80% of everyday life covered."
outcomes:
  - Create a repository and make commits
  - Read status, diff and log
  - Divide changes into sensible commits
  - Write messages that help later
key_points:
  - git status before and after every command.
  - git diff shows what isn't in the box yet, --staged what is in it.
  - One commit, one idea.
  - The message says why. The what is in the diff.
references:
  - {kind: docs, title: "Recording Changes to the Repository", url: "https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository", source: Pro Git, minutes: 15, why: "The same loop in detail, with all the outputs."}
  - {kind: article, title: "How to Write a Git Commit Message", url: "https://cbea.ms/git-commit/", source: Chris Beams, minutes: 12, why: "The seven rules nearly everybody refers to. With good and bad examples."}
  - {kind: docs, title: "git commit", url: "https://git-scm.com/docs/git-commit", source: Git, minutes: 8, why: "For looking things up. The most useful: -v, --amend, -p."}
interview:
  - q: What makes a good commit?
    level: beginner
    a: "One idea, complete, and the tests pass. So a fix and a renaming are two commits. The first line says in at most about 50 characters what the commit does, and if it isn't obvious, the body says why, what the problem was and which alternatives there were. Then you can review it, undo it on its own, and find it again with blame in three years."
  - q: What's the difference between git diff and git diff --staged?
    level: beginner
    a: "git diff compares the working folder with the staging area, so what I haven't added yet. With --staged it compares the staging area with the last commit, so precisely what the next commit would contain. I always look at the second before committing."
---
A baker does the same loop a hundred times: mix, look at the dough, into the oven, write down what came of it. The loop is short, that's why they're good at it.

Your loop:

> **edit → look → choose → commit**

## The first time

A new project. Tell Git once who you are (this is in every commit), and turn the folder into a repository:

```text
$ git init shop
Initialized empty Git repository in /home/asha/shop/.git/
$ cd shop
$ echo 'tea = 20' > prices.txt
$ git status
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	prices.txt

nothing added to commit but untracked files present (use "git add" to track)
```

`git status` is the most important command. It tells you where you are, and even what you could type next. Get used to asking it before and after everything.

*Untracked* means: Git sees the file but isn't looking after it yet.

```text
$ git add prices.txt
$ git commit -m "Add the first price"
[main (root-commit) 54e4587] Add the first price
 1 file changed, 1 insertion(+)
 create mode 100644 prices.txt
```

## Again and again

```text
$ echo 'rice = 60' >> prices.txt
$ sed -i 's/tea = 20/tea = 25/' prices.txt
$ git diff
diff --git a/prices.txt b/prices.txt
index a459954..b592884 100644
--- a/prices.txt
+++ b/prices.txt
@@ -1 +1,2 @@
-tea = 20
+tea = 25
+rice = 60
```

:::slides
title: How to read a diff
frames:
  - title: "@@ -1 +1,2 @@"
    text: "Before: line 1, one line long. Afterwards: from line 1, two lines."
    viz:
      - {type: lines, title: diff, values: ["@@ -1 +1,2 @@", "-tea = 20", "+tea = 25", "+rice = 60"], tones: {0: active}}
  - title: "Minus: was there"
    text: "The old line."
    viz:
      - {type: lines, title: diff, values: ["@@ -1 +1,2 @@", "-tea = 20", "+tea = 25", "+rice = 60"], tones: {1: bad}}
  - title: "Plus: is there now"
    text: "A changed line appears as a minus **and** a plus. Git thinks in lines."
    viz:
      - {type: lines, title: diff, values: ["@@ -1 +1,2 @@", "-tea = 20", "+tea = 25", "+rice = 60"], tones: {2: found, 3: found}}
:::

Now choose, look at the choice, and commit:

```text
$ git add prices.txt
$ git diff --staged --stat
 prices.txt | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)
$ git commit -m "Raise the tea price and add rice"
[main 3303a8a] Raise the tea price and add rice
 1 file changed, 2 insertions(+), 1 deletion(-)
$ git log --oneline
3303a8a (HEAD -> main) Raise the tea price and add rice
54e4587 Add the first price
```

:::quiz
questions:
  - q: "`git diff` shows nothing, but you've definitely changed something. Why?"
    options: ["Git's broken", "You've already used git add. The change is in the box: git diff --staged", "The file's too small", "You need to commit"]
    answer: 2
    why: "Or the file is new: untracked files don't appear in the diff either. `git status` clears it up."
  - q: "What does `git commit -am \"…\"` not include?"
    options: ["Changed files", "Deleted files", "New files that Git doesn't know yet", "Everything"]
    answer: 3
    why: "`-a` only adds files that are already tracked. The new file's then missing, and with your colleague nothing works."
:::

## One idea per commit

You've repaired a bug and, in passing, renamed a variable in 30 places. In one commit nobody sees the bug fix any more.

`git add -p` goes through your changes **piece by piece** and asks for each: `y` (in), `n` (not now), `s` (divide further). So two commits come out of one mess.

:::sort
prompt: One commit or two?
buckets: [One, Two]
items:
  - {text: "A new function and its test", into: One, why: "They belong together."}
  - {text: "Bug fix and reformatting of the whole file", into: Two, why: "Otherwise the three important lines drown among 400."}
  - {text: "Renaming a function and all its calls", into: One, why: "In between, the program would be broken."}
  - {text: "Login page and a new price calculation", into: Two, why: "Perhaps you'll want to undo one of them."}
:::

A test: can you describe it **without "and"**?

## A message to yourself in two years

:::compare
title: The same change
tabs:
  - label: Bad
    text: |
      `fix`

      `changes`

      `asdf`
  - label: All right
    text: |
      `Fix price calculation`
  - label: Good
    text: |
      ```text
      Round tax per invoice, not per line

      Rounding each line made the total differ from the
      tax office's by up to a few paise per invoice.
      Accounting has asked for this since March.
      ```
      The first line up to about 50 characters, as a command: "Round", not "Rounded". Then an empty line, then the **why**.
:::

The *what* is in the diff. The *why* is nowhere if you don't write it down.

Many teams put a type in front of it: `fix: round tax per invoice`, `feat: …`, `docs: …` (*Conventional Commits*). Programs can then create a list of changes from it.

:::order
prompt: "Before each commit"
items:
  - "`git status`: what's changed?"
  - "`git add -p`: choose what belongs together"
  - "`git diff --staged`: read it as if somebody else had written it"
  - "Run the tests"
  - "`git commit`, with a sentence that says why"
why: "Step 3 finds forgotten `print` lines, passwords, and files that don't belong there. It takes 20 seconds."
:::

:::note
kind: tip
title: Small and often
text: "Commit as soon as something works, even if it's little. On your own branch, nobody sees how many there are, and before sharing you can combine them (that comes later). Each commit is a point to which you can go back."
:::

:::cards
title: Reading the log
items:
  - {front: "`git log --oneline --graph --all`", back: "All branches as a drawing. Worth an alias."}
  - {front: "`git log -p prices.txt`", back: "The history of one file, with diffs."}
  - {front: "`git show <hash>`", back: "One commit with everything."}
  - {front: "`git log --since=\"2 weeks ago\" --author=Asha`", back: "Who did what when."}
:::

:::video
youtube_id: rE2zRhZdjFU
title: "Beginner Git commands you need to know (WITH EXAMPLES)"
channel: GitHub
minutes: 14
why: "The commands of this lesson and the next ones, live in the terminal."
:::

:::think
prompt: |
  It's 5 pm. Since this morning you've changed 14 files: a new export function, two bug fixes, and lots of reformatting by the editor. Not one commit. What do you do now, and what will you do differently tomorrow?
answer: |
  Don't do `git add . && git commit -m "stuff"`. That's hardly any more work to separate now, but impossible in a month.

  1. `git status` and `git diff --stat`: which files, how many lines? The ones with 300 lines are probably the reformatting.
  2. Easiest first: files that contain **only** one of the bug fixes: `git add`, `git commit`.
  3. For mixed files, `git add -p`. For each piece: does it belong to the fix? `y`, otherwise `n`.
  4. Before each commit, `git diff --staged`.
  5. The export function with its test as one commit.
  6. The reformatting last, by itself: "Format with …". Nobody needs to read this one.

  That's about 15 minutes. It gives four commits, each of which your colleague understands and can undo by itself.

  Tomorrow: commit when the first fix works, so at 9:40. And the reformatting: agree on one formatter in the team, run it over the whole project once, one commit, and since then the noise is gone.

  By the way: the danger isn't only the mess. A whole day of work existed **nowhere but in the folder**. A wrong `git restore .`, and it would've been gone.
:::
