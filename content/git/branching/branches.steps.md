## 1
### Pointer: a branch is a label on a commit

Picture a long train made of carriages, where each carriage is a commit. Now stick a paper label on one carriage that says `main`. The label is not a copy of the train, or a second track. It is a piece of paper stuck on one carriage, and you can peel it off and stick it on another in a second. That is a Git **branch**.

This is the idea that makes Git branching different from older tools, where making a branch meant copying a whole folder of files. In Git, a branch is a name that points at exactly one commit. Creating a branch copies nothing, takes a few milliseconds even in a repository with a million commits, and costs about forty bytes.

You can see this literally. Inside the hidden `.git` folder, a branch is a tiny text file:

```text
$ cat .git/refs/heads/main
6b4cec8b1f0c...        (a 40-character commit hash, plus a newline: 41 bytes)
```

That is all `main` is: a file whose content is the hash of the newest commit on it. (Git sometimes packs many of these into one file for speed, but the idea is the same.) When you make a commit, Git creates the commit, then rewrites that one file to hold the new commit's hash. The label slides forward by one carriage.

The diagram begins with the node **main**. Let us create a second label and see what happens.

#### Creating a branch

```text
$ git branch
* main
$ git switch -c idli-special
Switched to a new branch 'idli-special'
$ git branch
* idli-special
  main
```

`git switch -c <name>` means "create a branch with this name, at the commit I am on now, and switch to it." The `*` marks the branch you are on. Both labels now point at the same carriage. Nothing has diverged yet. Now commit:

```text
$ git commit -am "add idli"
$ git log --oneline --graph --all --decorate
* 609b6cc (HEAD -> idli-special) add idli
* 6b4cec8 (main) add prices
* bab1c78 add menu
```

The new commit `609b6cc` was added after `6b4cec8`, and only the label you were holding, `idli-special`, moved forward. `main` stayed on `6b4cec8`. The words in brackets are the labels: `HEAD -> idli-special` means you are on that branch, and `(main)` is the other label.

#### Why branches exist

A branch gives you a private place to do work, away from the line everyone else depends on. You might be in the middle of a risky change that leaves the code broken for two days. With a branch, `main` stays working, your teammates are unaffected, and you can abandon the experiment by deleting a label if it goes nowhere. Each of the following becomes cheap and safe because of this:

- **Features.** One branch per feature or bug fix. Review and test it separately, then merge it.
- **Experiments.** Try a different design on a branch. If it is better, merge it. If not, delete it.
- **Releases and hotfixes.** Keep a stable line for production and patch it without touching new development.
- **Parallel work.** Two people (or you, twice) can work on different things at once without stepping on each other until it is time to combine.

Because making a branch is nearly free, the right habit is to use them freely: a branch for every distinct piece of work, however small.

#### Naming branches

A branch name is just text, but conventions help a team. Common ones are `feature/menu-search`, `fix/rounding-error` and `chore/update-deps`, often followed by a ticket number (`fix/PAY-142-double-charge`). Keep names lowercase, use hyphens, and describe the work. Avoid spaces and characters the shell treats specially. Names cannot contain spaces, `..`, `~`, `^`, `:` or end in `.lock`. `main` has no special powers in Git itself. It is only the name that `git init` picks by default (older versions use `master`).

**Try it.** In the lab, the first cell builds exactly this picture. Print `r.graph()` and find the two labels.

## 2
### Switch: HEAD and the working folder

If branches are labels, how does Git know which one **you** are on? It keeps a second label called **`HEAD`**. HEAD means "where I am now". Normally HEAD does not point at a commit directly; it points at a branch name, which in turn points at a commit:

```text
$ cat .git/HEAD
ref: refs/heads/idli-special
```

The second diagram node is HEAD. Two simple rules explain nearly everything about branching:

1. **When you commit, the branch that HEAD points to moves forward to the new commit.** Only that branch.
2. **When you switch branches, HEAD changes to point at the other branch, and Git rewrites your working folder to match that branch's commit.**

The second rule is what surprises people the first time. Your files change when you switch. Go back to the lab output: `idli-special` has `idli` in `menu.txt`, while `main` does not. After `git switch main`, the line disappears from your folder. After `git switch idli-special`, it comes back. Git is not hiding or deleting anything: it simply makes your working folder look like the snapshot of whichever branch you are on.

```text
$ git switch idli-special
$ cat menu.txt
tea
idli
$ git switch main
$ cat menu.txt
tea
```

#### Diverging

Now do something on `main` while `idli-special` still exists:

```text
$ git switch main
$ git commit -am "fix price"
$ git log --oneline --graph --all --decorate
* 66244c1 (HEAD -> main) fix price
| * 609b6cc (idli-special) add idli
|/
* 6b4cec8 add prices
* bab1c78 add menu
```

This is a **diverged** history: two branches that each have a commit the other lacks. They share everything up to `6b4cec8`. The next lesson shows how to bring them back together.

#### What if I have uncommitted changes when I switch?

Git tries to carry them along. If the edit is in a file that is the same in both branches, the switch succeeds and your edit comes with you. If the two branches differ in a file you have edited, Git refuses rather than overwrite your work:

```text
error: Your local changes to the following files would be overwritten by checkout:
        menu.txt
Please commit your changes or stash them before you switch branches.
```

This message is Git protecting you. Your options are to commit (a rough commit is fine), to **stash** (`git stash` shelves the edits, and `git stash pop` brings them back), or to discard the edits if you do not need them. Never reach for `--force` to make the message go away, because it throws your edit away.

#### switch, checkout and branch

Three commands overlap here, and you will see all of them in tutorials:

- `git switch <branch>` changes branches. `git switch -c <name>` creates and switches. Added in Git 2.23.
- `git checkout <branch>` does the same job, and also does other unrelated things (restoring files, detaching HEAD). `git checkout -b <name>` is the old spelling of `switch -c`.
- `git branch <name>` creates a branch **without switching to it**. `git branch -vv` lists branches with their latest commit and upstream.

Prefer `switch` and `restore`, because each does one thing. When you see `checkout` in older material, translate it.

#### Detached HEAD

HEAD can also point straight at a commit instead of a branch. This is called a **detached HEAD**, and it happens when you check out a commit, a tag or a remote branch directly:

```text
$ git switch --detach HEAD~1
HEAD is now at 6b4cec8 add prices
```

Git warns you, in words worth reading once: you can look around and commit, but those commits belong to no branch. If you switch away, nothing points at them any more, and they will eventually be cleaned up. The rule is simple: **if you made commits in a detached HEAD and want to keep them, give them a branch before you leave:**

```text
$ git switch -c rescued
```

This is the harder lab task. If you forget, the reflog (a later lesson) can still find the commits.

Detached HEAD is not an error. It is the right state for inspecting an old version, or for running tests against a past commit. It becomes a problem only when you forget you are in it and start working.

#### Common mistakes

- **Committing on the wrong branch.** Always check the branch with `git branch --show-current` or your prompt before committing. If you did, `git switch -c correct-branch` then fix `main` (a later lesson covers moving commits).
- **Forgetting which branch you are on.** Many shells can show the branch in the prompt, which saves a lot of grief.
- **Thinking a branch is a folder.** There is one working folder. Switching rewrites it. If you want two branches checked out at once, use `git worktree` (covered in the teams module).

**Try it.** In the lab's third cell, switch between branches and print the file. Convince yourself that the file really changes with the branch.

## 3
### Lifecycle: short, named and deleted

A healthy branch has a short life: created for one purpose, used, merged and deleted. The last diagram node is the **merged** result. Let us look at the whole cycle and at the housekeeping that keeps a repository tidy.

#### Listing what you have

```text
$ git branch              # local branches
$ git branch -vv          # with the last commit and the upstream, if any
$ git branch -a           # include remote-tracking branches
$ git branch --merged     # branches whose work is already in the current branch
$ git branch --no-merged  # branches with work not yet merged
```

`--merged` and `--no-merged` are the housekeeping tools. Together they answer "which of my branches can I safely delete?" and "what unfinished work do I have lying around?"

#### Deleting branches

After a branch has been merged, its label is no longer needed. The commits stay in history, since they are now part of `main`. You are only removing a nickname.

```text
$ git branch -d idli-special
Deleted branch idli-special (was 609b6cc).
```

`-d` is the safe form: it refuses if the branch has commits that are not merged anywhere, because deleting the label would leave those commits unreachable. `-D` forces it. Use `-D` only when you are sure you want to abandon the work, and note the hash it prints. If you change your mind, `git branch rescue 609b6cc` brings it back, as long as the commit has not been garbage collected.

The lab's second task, `delete_merged`, asks you to combine these: delete every branch listed by `git branch --merged main`, except `main` itself. A branch with unmerged work must survive. In real projects, platforms such as GitHub can delete the branch automatically after a pull request merges, and `git fetch --prune` removes the stale remote-tracking names on your machine.

#### Renaming

```text
$ git branch -m old-name new-name     # rename another branch
$ git branch -m new-name              # rename the current branch
```

Renaming is local. If the branch is already pushed, you also need to push the new name and delete the old one on the remote.

#### Long-lived and short-lived branches

Teams use two kinds of branch, and mixing them up is a common source of pain:

- **Long-lived branches**, such as `main` (and perhaps `release/2.4`), live for the life of the project. They are protected: nobody commits straight to them, and changes arrive by merge.
- **Short-lived branches** carry one change and disappear. They should live for hours or days, not weeks.

The longer a branch lives, the further it drifts from `main`, and the more painful merging becomes. Every day a branch is unmerged is a day other people's changes pile up that you have not integrated. A useful habit is to bring `main` into your branch regularly (the pull request lesson shows how), and to break big features into several smaller branches that each deliver something.

#### How to think about a branch's history

Because a branch is only a label, deleting a branch never deletes commits, and creating one never copies them. The commits form a single graph, and labels mark points in it. This explains a few things that surprise newcomers:

- You can create a branch at **any** commit: `git branch hotfix 6b4cec8` puts a label on an old commit, without switching.
- Two branches can point at the **same** commit. They are different names for the same snapshot, until one of them gets a new commit.
- "Which branch is this commit on?" is a loose question. A commit is on every branch that can reach it by following parents. `git branch --contains <hash>` lists them.

#### Common mistakes

- **Using `-D` out of habit.** `-d` protects you. Only escalate when you have read why it refused.
- **Letting merged branches pile up.** Dozens of stale branches make `git branch` useless. Delete after merging.
- **Branching from the wrong place.** A new branch starts at your current commit. Switch to an up to date `main` first, or name the starting point: `git switch -c fix/rounding origin/main`.
- **One giant branch.** A branch that lives for a month and touches fifty files is hard to review and risky to merge. Split the work.

**Try it.** After solving the two tasks, run `git branch -vv` in a cell and read the output: label, hash, message. You should now be able to explain each column.
