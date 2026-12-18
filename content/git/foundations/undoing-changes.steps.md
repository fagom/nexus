## 1
### Edits: throw away or unstage

Everyone makes mistakes with Git, usually in the first week and again whenever they are in a hurry. The reassuring truth is that Git is built so that **committed work is very hard to lose**. The dangerous place is the one Git does not guard: edits you have not committed. So the first rule of undoing is to know which layer you are undoing.

Return to the three places from the first lesson: the working folder, the staging area and the repository. Each has its own undo, and the diagram's first node is the **last commit**, the place the other two copy from.

#### Undo an edit in the working folder: git restore

You edit a file, change your mind, and want it back the way it was at the last commit:

```text
$ git status -s
 M menu.txt
$ git restore menu.txt
$ git status -s
$
```

`git restore <file>` overwrites the file in your working folder with the version from the staging area, which if you have not staged anything is the version from the last commit. **There is no undo for this.** The edit was never recorded anywhere, so it is gone. That is the one truly destructive command in this lesson; use it deliberately, and look at `git diff <file>` first if you are not sure what you are about to throw away.

#### Undo staging: git restore --staged

You staged a file and realise it does not belong in this commit:

```text
$ git add menu.txt
$ git status -s
M  menu.txt
$ git restore --staged menu.txt
$ git status -s
 M menu.txt
```

The letter moved from the left column (staged) to the right (unstaged). Your edit is untouched and still in the working folder. You only changed what the next commit would contain. This is completely safe.

You will see older advice that uses `git reset HEAD <file>` for the same job, and `git checkout -- <file>` for what `git restore <file>` does now. They still work. `restore` was added in Git 2.23 (2019) because `checkout` and `reset` each did too many different things, which confused people. Prefer `restore`.

#### The case with both: staged and then edited again

A file can be in both states. Stage an edit, then change the file further:

```text
$ git add menu.txt          # staged: version 2
$ echo "more" >> menu.txt   # working folder: version 3
$ git status -s
MM menu.txt
```

`MM` means modified in both columns. Now `git restore menu.txt` copies from the staging area, so it throws away version 3 and keeps version 2 in your folder, and version 2 stays staged. This is exactly the first lab task. If you wanted to go all the way back to the last commit, you would restore from `HEAD` explicitly:

```text
$ git restore --source=HEAD --staged --worktree menu.txt
```

That single command resets both the index and the working folder for that file to the last commit.

#### Untracked files: git clean

`git restore` does nothing for **untracked** files, because there is nothing to restore them from. To delete untracked files, Git has `git clean`. It is dangerous because the deleted files cannot be recovered, so it makes you ask first:

```text
$ git clean -n          # dry run: says what it WOULD remove
Would remove x.txt
$ git clean -f          # really remove untracked files
Removing x.txt
```

Always run `-n` first. `-d` also removes untracked folders, and `-x` also removes ignored files (such as build output), so read the dry run carefully.

#### A safety net you should build as a habit

Before any experiment that might throw work away, commit or **stash** it. `git stash` puts your uncommitted edits on a shelf and gives you a clean folder; `git stash pop` brings them back. It turns "I might lose this" into "I can get this back." Stash gets its own lesson later.

**Try it.** In the lab, make a staged edit and then a further unstaged edit on the same file, and watch `git status --short` show `MM`. Then do the first task: discard only the second edit.

## 2
### Commits: move back, or cancel out

Now the harder case: a mistake that is already committed. Git gives you two quite different tools, and the choice depends on one question: **has anyone else got this commit?**

The second diagram node is the **index** and the third the **working folder**, because a commit-level undo is described by what it does to those two layers. Think of it as a dial with three positions.

#### git reset: move the branch back

Recall that a branch is a label on a commit. `git reset <commit>` moves the current branch label to a different commit. The three modes decide what happens to the other two layers:

| Command | Branch label moves | Index (staging area) | Working folder |
|---|---|---|---|
| `git reset --soft HEAD~1` | back one commit | unchanged (changes stay staged) | unchanged |
| `git reset HEAD~1` (mixed, the default) | back one commit | reset to match the new commit | unchanged |
| `git reset --hard HEAD~1` | back one commit | reset | **overwritten** |

Think of it as how much you want to undo:

- **`--soft`** says "I want to redo this commit." The work stays staged and you can commit it again, perhaps with a better message or with one more file. This is the lab's second task, `uncommit`.
- **mixed** says "I want to redo it and also reconsider what to stage." The edits stay in your files, but unstaged.
- **`--hard`** says "I do not want any of this." The commit, the staging and the edits are all gone. It is the only mode that can destroy uncommitted work, so treat it with respect.

A worked example. Start with three commits (`add menu`, `add dosa`, `add idli`) and undo the last, keeping the work staged:

```text
$ git reset --soft HEAD~1
$ git status -s
M  menu.txt
$ git log --oneline
4405237 add dosa
bab1c78 add menu
```

The `add idli` commit is gone from the log, yet the line it added is still in `menu.txt` and still staged, ready to commit again.

#### Where did the "deleted" commit go?

It still exists. The branch label moved away from it, so `git log` no longer shows it, but Git keeps the commit object. The **reflog** records where `HEAD` has been:

```text
$ git reflog
bab1c78 HEAD@{0}: reset: moving to HEAD~1
4405237 HEAD@{1}: reset: moving to HEAD~1
6b3661a HEAD@{2}: reset: moving to HEAD~1
...
```

So even after `reset --hard`, a **committed** snapshot can usually be found in the reflog and restored with `git reset --hard <hash>`. A later lesson is dedicated to this. The sting is that `--hard` also throws away *uncommitted* edits, and those are not in any reflog.

#### git revert: cancel out with a new commit

`reset` rewrites where your branch points. That is fine for private work, but it causes trouble once a commit is **shared**. If you have pushed a commit and a teammate has pulled it, and then you reset your branch behind it and push again, your history and theirs have diverged. Untangling that is painful and error-prone.

`git revert <commit>` solves this by going **forward**. It creates a new commit whose content is the opposite of the old one:

```text
$ git revert --no-edit HEAD
[main d4eb834] Revert "add idli"
 1 file changed, 1 deletion(-)
$ git log --oneline
d4eb834 Revert "add idli"
6b3661a add idli
4405237 add dosa
bab1c78 add menu
```

History is untouched: `add idli` is still there, and a new commit below it removes its effect. Nobody's copy of the repository becomes inconsistent. This is why **revert is the right tool for anything already shared**. It also leaves an honest record: "we added this, then we undid it, here is why" (put the reason in the revert's message).

#### Reverting a commit from the middle

You can revert any past commit, not just the latest: `git revert <hash>`. If later commits touched the same lines, Git cannot apply the reverse cleanly and stops with a conflict:

```text
$ git revert HEAD~1
error: could not revert 4405237... add dosa
```

When that happens, you resolve the conflict by hand (the merging lesson covers how), then `git revert --continue`, or give up with `git revert --abort`. When the later commits touched different files, as in the harder lab task, it applies without fuss. Reverting is easiest soon after the mistake, before more commits build on it.

#### Fixing the very last commit: amend

For a small slip in the *last* commit (a typo in the message, one forgotten file), there is a lighter tool:

```text
$ git add forgotten.txt
$ git commit --amend -m "Add the menu (fixed)"
```

Amend does not edit the commit, since commits are immutable. It builds a **new** commit with a new hash and moves the branch to it. That is fine for a commit you have not shared, and a problem for one you have, for the same reason as `reset`.

#### Choosing

- Not shared yet and you want it gone or redone? `reset` (soft to redo, hard to discard) or `--amend` for the last commit.
- Already shared? `revert`.

**Try it.** The second task is the soft reset. Check the result with `git status --short` and make sure the changes appear staged, not lost.

## 3
### Safety: what you cannot get back

A good habit when learning any powerful tool is to know exactly where its edge is. For undoing in Git the edge is sharp and simple.

The third diagram node is a warning. Here is the whole rule:

> **Anything committed can almost always be recovered. Anything never committed can be lost for good.**

Let that sentence sink in, because it should change how you work.

#### What is safe

- Commits you "lost" through `reset`, a bad `rebase` or a deleted branch. They remain in the repository, reachable through the reflog, for a default of at least 30 days for unreachable commits (90 for those still on the reflog), until Git's garbage collection removes them.
- Staged content. When you `git add` a file, Git writes its content into the object store straight away. Even if you then unstage it or overwrite your working copy, the staged version sits in the repository as a loose object. Recovering it is awkward (`git fsck --lost-found`) but possible.
- Anything pushed to a shared remote: other people's copies hold it too.

#### What is not safe

- **Edits in the working folder that were never staged or committed.** `git restore <file>`, `git checkout -- <file>` and `git reset --hard` overwrite them. There is no record of what the file used to contain.
- **Untracked files** removed by `git clean`.
- **Your own work in a repository you delete**, if it was never pushed anywhere.

So the safest habit by far is: **commit early, even if the commit is messy.** A rough commit that you later tidy up is infinitely better than a tidy edit that you lost. You can always rewrite local commits before sharing them (a later module shows how). If you are about to try something risky and are not ready to commit, run `git stash` first.

#### A decision list for "I made a mistake"

1. **Stop and run `git status`.** Understand which layer the mistake is in before typing anything.
2. If it is an unwanted **edit**: `git diff <file>` to see it, then `git restore <file>`.
3. If it is **staged** by mistake: `git restore --staged <file>`.
4. If it is a **commit not shared**: `git reset --soft HEAD~1` (redo) or `git commit --amend` (fix the last one).
5. If it is a **commit already pushed**: `git revert <commit>`.
6. If it is **gone** (a lost commit or branch): `git reflog`, find the hash and `git reset --hard <hash>` or `git branch rescue <hash>`.

#### Mistakes to avoid

- **Using `git reset --hard` without looking.** Check `git status` and `git diff` first. If there are uncommitted changes you want, stash them.
- **Rewriting shared history.** A forced push after a reset or amend of shared commits breaks your teammates' copies. When in doubt, revert.
- **Panicking and deleting the folder.** Re-cloning will not bring back unpushed or uncommitted work. Stop, run `git status` and `git reflog`, and ask for help with the output.
- **Assuming revert removes the commit from history.** It does not. If a secret was committed, reverting hides it from the latest code but not from the history, so the secret is still exposed (the leaked-secrets lesson covers the proper cleanup).

**Try it.** After the soft reset task, run `git reflog` in a cell of your own and find the commit you "removed". Seeing it still listed is the moment this lesson usually clicks.

#### A worked scenario: the Friday afternoon mistakes

It is Friday, you are tired, and three different things go wrong. Treat each with the decision list.

**Mistake A: you edited the wrong file.** You changed `config.yaml` while meaning to change `config.dev.yaml`. Nothing is staged or committed.

```text
$ git status -s
 M config.yaml
$ git diff config.yaml          # confirm it really is the wrong edit
$ git restore config.yaml
```

Safe, because you looked first and you only threw away an edit you did not want.

**Mistake B: you committed with the wrong message, and nothing is pushed.** The commit is `wip` and should be `Add retry to the payment client`.

```text
$ git commit --amend -m "Add retry to the payment client"
```

A new commit replaces the old one, which is fine because nobody else has it.

**Mistake C: you pushed a commit that broke the build.** The commit `a1b2c3d` is on the shared branch and colleagues are pulling it. Do not reset. Add a cancelling commit:

```text
$ git revert --no-edit a1b2c3d
$ git push
```

The build is fixed in one push, nobody's history changes, and the record shows what happened. You then fix the real problem calmly on a branch and commit it.

Notice what separated the three cases: the question "does anyone else have this?" Mistakes A and B were private, so rewriting was fine. Mistake C was shared, so only adding was safe.

#### Questions people ask at this point

**I ran `git restore` and lost my edit. Can I get it back?** Unfortunately not from Git: the edit was never recorded. An editor's local history, or your operating system's backups, may have it. It is why committing or stashing before cleaning up is a good habit.

**What is the difference between `git reset --hard` and `git restore .`?** `restore .` overwrites tracked files in your working folder from the index and leaves history alone. `reset --hard` also moves the branch. Both discard uncommitted edits to tracked files.

**Does `git revert` delete the commit?** No. It adds a new commit that has the opposite effect. The original stays in history.

**I reset too far. How do I go forward again?** `git reflog` lists where `HEAD` used to be. Find the hash you want and run `git reset --hard <hash>`.

**Is `git checkout .` the same as `git restore .`?** In effect yes for files, but `checkout` is the older, overloaded command. Prefer `restore` so that the command says what it does.
