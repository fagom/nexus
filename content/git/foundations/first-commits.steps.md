## 1
### Start: init and the first commit

Imagine opening a new notebook. Before you write the first page you give the notebook a title and decide it is the one you will keep for this project. `git init` is that moment. It turns an ordinary folder into a **repository**, a folder that Git watches and can store history for.

```text
$ mkdir cafe && cd cafe
$ git init -b main
Initialized empty Git repository in /home/asha/cafe/.git/
```

The `-b main` part names the first branch `main`. Older versions of Git call it `master` unless you change the setting `init.defaultBranch`, so do not be surprised if your first branch has the other name. It is only a label, and you can rename it later.

The only visible change is a hidden folder called `.git`. **That folder is the repository.** Every commit, every branch, every setting for this project lives inside it. Your own files sit beside it, outside it, in what Git calls the working folder. Two practical consequences follow. If you delete `.git`, you delete the whole history and the folder becomes an ordinary folder again, so never do it by accident. And if you copy the project folder including `.git`, you have copied the complete history with it.

The diagram's first node is **you**, with the first commit still ahead. Ask Git where things stand:

```text
$ git status
On branch main

No commits yet

nothing to commit (create/copy files and use "git add" to track)
```

Read this carefully, because `git status` is the command you will type more than any other. It says which branch you are on (`main`), that there is no history yet, and that Git sees nothing to record. (Real Git adds the hint in brackets. Later examples keep the hints out of the way, but they are always there on your screen and worth reading.)

#### Tell Git who you are

Every commit records an author. Before your first commit, set a name and email once on this machine:

```text
$ git config --global user.name "Asha Rao"
$ git config --global user.email "asha@example.com"
```

`--global` means "for every repository on this machine." If you skip this, Git refuses to commit or guesses from your computer's name, which produces embarrassing authors in team history. The email is just a label, though GitHub uses it to link commits to your account, so use the one you registered there. The last lesson of this module covers configuration properly.

#### The first commit

Create a file, then check status:

```text
$ echo "tea" > menu.txt
$ git status
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	menu.txt

nothing added to commit but untracked files present (use "git add" to track)
```

`menu.txt` is **untracked**: it exists, but Git has not been told to include it. Nothing in Git happens to a file until you say so. Now stage it and commit:

```text
$ git add menu.txt
$ git commit -m "Add the menu"
[main (root-commit) 5163143] Add the menu
 1 file changed, 1 insertion(+)
 create mode 100644 menu.txt
```

Look at the confirmation line: `[main (root-commit) 5163143]`. It tells you the branch (`main`), that this is the **root commit** (the first one, with no parent), and the short hash (`5163143`). The next line says one file changed with one line inserted, and that a new file was created with mode `100644` (an ordinary, non-executable file).

You now have a repository with one snapshot. That is the whole of the foundation: `init` once per project, then `add` and `commit` many times.

#### Common mistakes at the start

- **Running `git init` in the wrong folder.** If you run it in your home folder by accident, Git will try to track everything you own. Check with `pwd` first. If you did it, delete the hidden `.git` folder in the wrong place.
- **Running it inside another repository.** A repository inside a repository confuses both. `git status` will tell you which repository you are in (and `git rev-parse --show-toplevel` prints its root).
- **Committing without a message.** `git commit` with no `-m` opens your editor so you can write one. If you land in an editor you do not know (often `vim`), type `:q!` and press Enter to quit without saving, and run the command again with `-m`. You can set your preferred editor with `git config --global core.editor`.

**Try it.** In the lab you do not need `init`; the helper has made a repository for you. Notice what the first cell prints with `git status --short` before and after `git add`.

## 2
### The loop: edit, check, stage, commit

Most of your time with Git is one small loop, repeated. A baker does something similar: mix, check the dough, put a tray in the oven, note what came out. The Git version is:

1. **Edit** your files as normal.
2. **Check** with `git status` (and look at changes with `git diff`).
3. **Stage** what belongs together with `git add`.
4. **Commit** with a message that says what you did.

The second diagram node is **files**: the working folder you edit. The loop moves content from there towards history.

#### One full turn of the loop

Add a second item to the menu and look:

```text
$ echo "dosa" >> menu.txt
$ git diff
diff --git a/menu.txt b/menu.txt
index a01ebc3..1ff9595 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1 +1,2 @@
 tea
+dosa
```

Here is how to read a diff. The line starting `---` is the old file (`a/menu.txt`) and `+++` the new (`b/menu.txt`). The line starting `@@` says which lines are shown: `-1` means "starting at line 1 of the old file," `+1,2` means "lines 1 to 2 of the new." Lines beginning with a space are unchanged context, lines beginning with `+` were added and lines beginning with `-` were removed. Here the new file gained a `dosa` line.

Stage and commit:

```text
$ git add menu.txt
$ git commit -m "Add dosa to the menu"
```

A shortcut you will use often: `git commit -a -m "message"` (or `-am`) stages every change to files Git **already tracks** and commits in one step. It saves typing, but it has two limits that surprise people. It does **not** include brand new, untracked files, and it takes everything tracked, so you give up the careful choosing that staging allows. For quick, single-purpose changes it is fine. When you have mixed work, go back to `git add`.

#### Staging parts of a file

Sometimes one file contains two unrelated edits. `git add -p` (patch mode) shows you each changed chunk, called a **hunk**, and asks `y` (stage it), `n` (skip), or `s` (split it smaller). It lets you commit one idea at a time even when the edits share a file. It is worth learning early, because it is how tidy histories are made from untidy afternoons.

#### New files and deletions

- A **new file** needs `git add` once. After that it is tracked.
- A **deleted file** shows as `deleted:` in status. Stage the deletion with `git add <file>` (yes, `add`) or `git rm <file>`, which deletes the file and stages the deletion in one go.
- A **renamed file**: use `git mv old new`, or just rename it yourself and `git add -A`; Git detects the rename by matching content.
- `git add -A` stages everything: new, changed and deleted files, across the whole project. In current Git versions `git add .` does the same from the current folder down.

The lab's first task, `save_all`, is exactly this: commit every kind of change at once.

#### How big should a commit be?

A good rule: **one commit, one idea**. If you cannot describe what it does in a short sentence without using "and", it is probably two commits. "Fix the rounding bug" is one idea. "Fix the rounding bug and rename some variables and update the README" is three. Small commits are easier to review, to undo and to search, and they cost you nothing to make, so there is no reason to batch.

It also helps to commit **working** states: if you can, make sure the project still runs or its tests pass at each commit. Later, a tool called `git bisect` can hunt for the commit that introduced a bug by testing history, and it works best when each commit is a state that makes sense.

#### Common mistakes in the loop

- **A giant "work in progress" commit.** A week of work in one commit cannot be reviewed or partly undone. Commit as you finish each small piece.
- **Staging secrets and generated files.** Check `git status` before committing. Passwords, keys and build output should not go in (the ignore lesson covers how to keep them out).
- **Skipping the check.** Running `git status` and `git diff` before every commit takes five seconds and catches the stray debugging line before it is in history.

**Try it.** In the second lab cell the repository is already committed once. Edit `menu.txt`, create `notes.md` and read the status. Then do the first task and check that nothing is left over.

## 3
### Reading: status, diff and log

Writing history is half of the job. The other half is reading it: where am I, what did I change, and what happened before? Three commands answer those, and learning to read their output is as important as learning to type them.

The last node of the diagram is **history**. Everything you committed is in it, and these commands look at it.

#### Where am I: git status

You met it, but there is one more form worth knowing. `git status --short --branch` (or `-sb`) squeezes the same facts into a few lines:

```text
$ git status -sb
## main
?? a.txt
```

The first line is the branch; each following line has the two status columns you met earlier. When you work in a hurry, this form is easy to scan.

#### What did I change: git diff

You need to know which diff you are looking at, because there are two common ones:

- `git diff` compares the **working folder with the staging area**. It shows edits you have not staged yet.
- `git diff --cached` (also written `--staged`) compares the **staging area with the last commit**. It shows exactly what `git commit` would record.

A habit that prevents many mistakes: before every commit, run `git diff --cached` and read it. If something should not be there, you find out before it is in history. For a quick summary instead of the full text, `git diff --stat` lists files with counts of added and removed lines.

Two more forms help: `git diff HEAD` compares the working folder with the last commit, staged or not, and `git diff <commit-a> <commit-b>` compares any two snapshots, which is the "differences are computed on demand" idea in action.

#### What happened before: git log

```text
$ git log
commit 39729b15193a3300f028cd7454f1d7f0e25c0fa0
Author: Asha Rao <asha@example.com>
Date:   Tue Nov 14 22:21:20 2023 +0000

    Add dosa to the menu

commit 516314368ccdc12584aa24c89675393863c1fbfd
Author: Asha Rao <asha@example.com>
Date:   Tue Nov 14 22:19:20 2023 +0000

    Add the menu
```

Each block is a commit: its full hash, who made it, when, and the message. Newest comes first. The full form is long, so people mostly use shorter ones:

```text
$ git log --oneline
39729b1 Add dosa to the menu
5163143 Add the menu
```

Useful options to learn now, because you will use them constantly:

- `git log -p` also shows the diff each commit made. Use `-1` or `-3` to limit how many.
- `git log --stat` shows which files each commit touched, and how much.
- `git log --oneline --graph --all` draws the branch structure in text. It becomes valuable in the branching module.
- `git log -- menu.txt` shows only commits that changed that file.
- `git show <commit>` shows one commit's message and diff. `git show` with no argument shows the latest.

Press `q` to leave the pager when the log is long.

#### Writing messages the next person can use

The next person to read your history is usually you, in six months, trying to understand why something is the way it is. A commit message is a short letter to that person. A good convention, used almost everywhere:

```text
Add dosa to the menu

The kitchen started selling dosa on Monday, so customers
asking for it were being told we do not have it.
```

- **A short subject line**, around 50 characters, in the **imperative**: "Add", "Fix", "Remove", as if completing the sentence "If applied, this commit will...". It appears in one-line logs, so make it meaningful.
- **A blank line**, then a **body** if the subject is not enough. Explain *why*, not *what*, since the diff already shows what.
- Describe the change, not the activity. "Fix crash when cart is empty" beats "Fixes", "WIP" or "stuff".

With `git commit -m` you can give a subject only. To write a body, run `git commit` without `-m` and your editor opens, or pass `-m` twice (each becomes a paragraph).

Many teams add a convention on top, such as the **Conventional Commits** format (`feat(menu): add dosa`, `fix: handle empty cart`), because tools can read it to produce change logs. Follow whatever your team uses.

#### Common mistakes when reading

- **Confusing the two diffs.** If `git diff` shows nothing after you staged a file, that is correct: everything is staged, so look with `--cached`.
- **Trusting `git log` for the whole project.** By default it follows only the current branch. Add `--all` to see other branches.
- **Ignoring the pager.** If the screen seems stuck, you are in the pager: press `q`.

**Try it.** The second task, `where_are_my_changes`, asks you to compute the staged and unstaged lists from the two diffs. A file can appear in both, and seeing why makes the staging area click.

#### A worked scenario: one messy afternoon, three clean commits

You spend the afternoon on the cafe project. By five o'clock you have fixed a bug in the price calculation, tidied the spelling in the menu and started a half-finished new report. `git status -s` shows the mess:

```text
 M prices.py
 M menu.txt
 M report.py
?? notes.md
```

Committing everything as "stuff" would hide the bug fix among unrelated edits. Instead, build commits one idea at a time.

1. **The bug fix.** Stage only that file and check what you staged before committing:

   ```text
   $ git add prices.py
   $ git diff --cached
   ... read the diff: only the rounding fix ...
   $ git commit -m "Round totals to two decimals"
   ```

2. **The spelling.** Same pattern: `git add menu.txt`, `git diff --cached`, `git commit -m "Fix spelling in the menu"`.
3. **The unfinished report.** You are not done, so you do not have to commit it. Leave `report.py` and `notes.md` as they are. They stay in your working folder, uncommitted, and nothing is lost. (If you must switch tasks, `git stash` shelves them. A later lesson covers it.)

The log now reads like a short diary of real decisions:

```text
$ git log --oneline
b3c91a2 Fix spelling in the menu
7d40e18 Round totals to two decimals
```

If `prices.py` had held *two* unrelated edits, you would use `git add -p prices.py`, answer `y` for the rounding hunk and `n` for the other, and the other would stay unstaged.

#### Questions people ask at this point

**Do I have to commit every file every time?** No. A commit records exactly what is staged. Anything else stays in your working folder for next time.

**What if I committed too early or forgot a file?** For the last commit, stage the missing file and run `git commit --amend --no-edit`, which replaces the last commit with one that includes it (only do this before you have shared the commit). The undoing lesson covers this properly.

**How often should I commit?** Whenever you finish one small, coherent piece: a bug fixed, a function added, a rename done. If you hesitate because "it is not ready", remember that commits are private until you push. Commit the work in progress, and tidy it later if needed.

**Can I see what a past commit changed?** Yes: `git show <hash>`, or `git log -p`.

**Why does Git say `nothing to commit, working tree clean`?** Because every tracked file matches the last commit and there are no untracked files. It is the state you want after finishing a piece of work.
