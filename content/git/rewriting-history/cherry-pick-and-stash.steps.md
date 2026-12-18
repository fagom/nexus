## 1
### Copy: one commit, a new home

Sometimes you do not want a whole branch. You want **one** commit from it. A bug was fixed on `main`, and the same fix is needed on the `release` branch that customers are running, but `main` also contains a half-built feature you must not ship. You cannot merge `main` into `release`, because that would bring the feature too. What you want is to pick out the single fix commit and apply it. That is **cherry-picking**, like choosing one cherry from a branch without taking the whole tree.

The first diagram node is the **other branch**, where the commit lives, and the second is the `cherry-pick` itself.

#### How it works

```text
$ git switch release
$ git cherry-pick b440dd6
[release 75cce3f] fix bug
 Date: Tue Nov 14 22:20:20 2023 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 fix.txt
```

Git computes the **change** that `b440dd6` made (the difference between that commit and its parent), applies that change on top of your current branch, and records it as a **new commit** with the same message and author. Look at the hashes: the original was `b440dd6`; the copy is `75cce3f`. Same change, different commit, because it has a different parent. It is the same machinery as a rebase, which replays a series of cherry-picks.

After the pick, the two branches each have a commit with the same message. Git does not link them. If you later merge the branches, Git will usually recognise that the changes are identical and treat it quietly, but occasionally you will see a conflict or a duplicate.

#### Record where it came from: -x

Because the copy has no connection to the original, it helps to say where it came from. Use `-x`:

```text
$ git cherry-pick -x b440dd6
```

This appends a line to the commit message:

```text
fix bug

(cherry picked from commit b440dd6...full hash...)
```

Months later, someone investigating the release branch can find the original commit and its discussion. Release teams make `-x` a habit. It is the lab's first task: back-port a fix with the original hash recorded.

#### Picking several commits

```text
$ git cherry-pick A B C         # these three, in this order
$ git cherry-pick A^..C         # the range from A to C inclusive
$ git cherry-pick --no-commit B # apply the change but do not commit yet
```

`--no-commit` (or `-n`) is useful when you want to combine several picks into one commit, or tweak the result before recording it.

#### Conflicts

A cherry-picked change may not apply cleanly if the surrounding code differs between branches. Git stops, just as in a merge, with the markers in the files:

```text
$ git cherry-pick <hash>
error: could not apply <hash>... fix bug
```

Resolve the files, `git add` them, then `git cherry-pick --continue`. Or give up with `git cherry-pick --abort`. If the commit turns out to already be present in the target, Git will say the change is empty; `git cherry-pick --skip` moves on.

#### When to cherry-pick, and when not to

Good uses: **backporting** a fix to a maintenance or release branch, **rescuing** one useful commit from an abandoned branch, and **moving** a commit that you made on the wrong branch to the right one (the third step shows a cleaner way).

Poor uses: using it as your normal way to share work. Copies of commits make history confusing: two commits that say the same thing, with different hashes, in different places. If a whole branch should go across, merge or rebase it. If you cherry-pick often between the same two branches, the branching model probably needs rethinking.

**Try it.** In the lab's first cell, the fix is picked from the `hotfix-src` branch, even though that branch also has other work. Print `t.log("%h %s")` on both branches afterwards and notice the two different hashes for "fix bug".

## 2
### Shelve: stash your work in progress

You are halfway through a change, your files are a mess, and your colleague asks you to look at an urgent bug on another branch. You cannot switch branches with a half-done edit in the way (Git refuses if the files differ), and you do not want to commit broken work. What you want is a **shelf**: somewhere to put the work aside, get a clean folder, do the urgent job, and then pick the work back up. That is `git stash`.

The last diagram node is the **stash shelf**.

#### Stashing and restoring

```text
$ git status -s
 M a.txt
?? new.txt
$ git stash
Saved working directory and index state WIP on main: 43a88e5 start
$ git status -s
?? new.txt
```

`git stash` saved your edits to **tracked** files and restored them to match the last commit, giving a clean folder (as far as tracked files go). Notice that `new.txt` is **still there**. By default stash ignores untracked files. To include them, add `-u`:

```text
$ git stash -u
Saved working directory and index state WIP on main: 43a88e5 start
$ git status -s
$
```

This is the lab's second task: shelve **everything**, edits and new files, so that the folder is completely clean.

#### Looking at and using the shelf

```text
$ git stash list
stash@{0}: WIP on main: 43a88e5 start
stash@{1}: WIP on main: 43a88e5 start
```

The shelf is a stack. `stash@{0}` is the newest. Each entry is really a commit object (or two) that Git keeps, which is why stashes survive switching branches and restarting your machine. To bring work back:

```text
$ git stash pop
Already up to date.
On branch main
Untracked files:
	new.txt
Dropped refs/stash@{0} (8e972ae223f443d2692f5a320c1cf5738f514108)
```

- `git stash pop` applies the newest entry **and removes it** from the shelf.
- `git stash apply` applies it and **keeps** it, which is useful when you want to apply the same stash to several branches.
- `git stash drop` removes an entry. `git stash clear` removes them all.
- `git stash show -p` prints the diff of the newest entry. `git stash show -p stash@{1}` the one below.
- `git stash push -m "login form half done"` gives the entry a useful name. Do this: a list of unnamed "WIP on main" entries is impossible to navigate.

#### Stash only some of your changes

`git stash push -p` lets you choose hunks interactively, and `git stash push -- path/to/file` stashes only the named files. `--keep-index` stashes your edits but leaves what you have **staged** in place, so you can test exactly what you are about to commit.

#### What can go wrong

- **Conflicts on pop.** If the branch changed in the meantime, applying the stash may conflict. Resolve as usual. When a pop conflicts, Git **keeps** the entry on the shelf instead of dropping it, so nothing is lost.
- **Forgotten stashes.** Out of sight, out of mind. Run `git stash list` now and then, and name your stashes.
- **Untracked files left behind**, as shown. Use `-u` when you mean everything, and `-a` to include ignored files too.
- **Stash is local.** It is not pushed, so it is not a backup.

#### Stash versus a work-in-progress commit

An alternative is to commit the half-done work with a message like "wip", switch branches, and later undo it with `git reset --soft HEAD~1`. Stash is quicker, and does not clutter history. A commit is more durable, can be pushed to back it up and shows up in the reflog. Use whichever suits you; just do not leave work only in a stash for weeks.

**Try it.** In the lab's second cell, edit a file and add a new one, then stash with `-u`. Print `r.status()` and the stash list, then pop and print again.

## 3
### Rescue: work on the wrong branch

It is the most common Git mistake after the typo: you commit, and then notice you were on `main`, not on your feature branch. Maybe you made two commits before noticing. The diagram's last picture is this rescue, and it uses what you know about branches being labels.

The situation, with nothing pushed yet:

```text
origin/main:   A
main:          A---B---C     <- you are here, and B and C belong on a feature branch
```

You want a feature branch holding `B` and `C`, and `main` put back at `A`. The temptation is `git reset --hard HEAD~2` on `main`, which puts `main` back, but then the commits `B` and `C` have no branch pointing at them, and you have thrown them away from view. The right order is:

1. **Make a branch at the current commit**, so the commits have a name:

   ```text
   $ git branch idli
   ```

   Now both `main` and `idli` point at `C`.

2. **Move `main` back** to where it should be, which is where the remote's copy is:

   ```text
   $ git reset --hard origin/main
   ```

   `main` goes back to `A`. The commits are safe, because `idli` still points at `C`. (`reset --hard` throws away uncommitted edits, so commit or stash anything else first.)

3. **Switch to the new branch** and carry on:

   ```text
   $ git switch idli
   ```

The result:

```text
origin/main:   A
main:          A
idli:          A---B---C    <- you are here
```

Nothing was copied or retyped; you only moved labels. That is the lab's third task.

#### Why the order matters

If you reset first and branch second, you are relying on the reflog to remember `C`: `git reflog` will show it and `git branch idli <hash>` will rescue it, but there is no reason to take that risk. **Branch first, then reset.** The commits are always reachable.

#### What if you have already pushed?

Then other people may have pulled `B` and `C` from `main`, and rewriting `main` would hurt them. Do not reset. Instead:

1. Create the branch at the same commit and push it (`git switch -c idli && git push -u origin idli`), so the work has a home and can go through a pull request.
2. On `main`, **revert** the commits (`git revert B C`, or `git revert --no-commit B C` and one commit) and push. History records that they were added and removed, and nobody's copy breaks.

#### Cherry-pick as another route

You could also switch to the right branch and `git cherry-pick B C`, then reset `main`. It works, but makes copies of the commits (new hashes) when you did not need to. The branch-then-reset recipe keeps the original commits, which is cleaner.

#### Wrong branch before you commit

If you notice **before** committing, it is easier still. Uncommitted edits belong to your working folder, not to a branch, so just switch: `git switch feature` carries the edits with you, if the two branches do not differ in those files. If they do, `git stash`, switch, `git stash pop`.

#### Making it hard to repeat

- Show the branch name in your shell prompt so you always see it.
- **Protect `main`** on the platform, so that direct pushes are refused. A wrong-branch commit then cannot be pushed, and you notice at the push, not after the damage.
- Start every piece of work by creating its branch before you edit.

#### Common mistakes

- **Cherry-picking instead of merging** a whole branch, leaving duplicate commits.
- **Forgetting `-u` on stash** and leaving new files behind.
- **Forgetting stashes exist.** Name them and clear them.
- **Resetting before branching** and then believing the work is gone. Check `git reflog`.
- **Using `reset --hard`** with other uncommitted work in the folder. It overwrites it.

**Try it.** The third task, `move_to_branch`, is this recipe. Afterwards print `t.graph()` and check that `main` is back and `idli` holds the work.

#### A worked scenario: the Friday release

The cafe app has a `release` branch that customers run, and `main`, where new work happens. On Friday a customer reports that totals are wrong by a paisa. Asha fixes it on `main` in commit `9c1e4a7` ("Round totals to two decimals"). `main` also holds an unfinished loyalty card feature, so a merge into `release` is out of the question.

```text
$ git switch release
$ git cherry-pick -x 9c1e4a7
$ git push
```

The fix is on `release` as a new commit, with the original hash in its message. She tags a patch release. Meanwhile Bob was halfway through a menu change on `release` when Asha asked for a favour. He ran:

```text
$ git stash push -m "menu change in progress"
... helps Asha, switches back ...
$ git stash pop
```

and carried on without losing a line. A week later he notices a commit made on `main` that should have been on a feature branch. He has not pushed, so:

```text
$ git branch menu-update
$ git reset --hard origin/main
$ git switch menu-update
```

None of these needed a rewrite of shared history, and none lost any work. These three tools (cherry-pick, stash and the branch-then-reset rescue) are what let you recover from the ordinary slips of a working day.

#### Questions people ask at this point

**Is a cherry-picked commit "the same" as the original?** Same change, same message and author, but a different commit with a different hash and committer date.

**Can I cherry-pick a merge commit?** Yes, with `-m 1` to say which parent is the mainline. It is rare.

**Does stash save staged and unstaged changes?** Yes, both. `git stash pop --index` restores them as staged and unstaged as they were.

**Where are stashes stored?** As commits referenced from `refs/stash`, with a reflog of older entries. They are local to your repository.

**How do I get back a stash I dropped by mistake?** `git fsck --no-reflogs | grep commit` lists unreachable commits, and `git stash apply <hash>` restores one. Git also printed the hash when it dropped it, as in the `Dropped refs/stash@{0}` line above.
