## 1
### Diary: every move of HEAD is written down

You ran `git reset --hard HEAD~2` and two commits vanished from `git log`. Your stomach drops. Here is the good news that makes Git forgiving: **almost nothing you have committed is ever really lost**. Git keeps a private diary of where `HEAD` and every branch have been, and that diary is the **reflog**.

Think of a browser's back button. The page you visited is not gone when you navigate away; the history remembers it. The reflog is the back button for your repository. The first diagram node is the **commits** you made, and the second is the **reflog** that remembers them.

#### What it records

Every time `HEAD` or a branch moves (commit, checkout, merge, rebase, reset, amend, pull), Git appends a line. `git reflog` shows them newest first:

```text
$ git reflog
375a78f HEAD@{0}: checkout: moving from feature to main
762b2e6 HEAD@{1}: commit: feature work
375a78f HEAD@{2}: checkout: moving from main to feature
375a78f HEAD@{3}: commit: three
97b2897 HEAD@{4}: commit: two
8864664 HEAD@{5}: commit (initial): one
```

(Real output from the lab.) Read each line as three things: the **hash** HEAD pointed at after the move, a **name** for that position (`HEAD@{1}` means "where HEAD was one move ago"), and a **reason** (`commit`, `checkout`, `reset`, `rebase (finish)`...). Notice how much story it tells: you made three commits, branched to `feature`, committed there, then went back to `main`. If you later delete `feature`, the line `762b2e6 HEAD@{1}: commit: feature work` still records its last commit.

#### The reflog is not the log

`git log` follows **parents** from a commit, so it shows only history reachable from where you are. The reflog follows **time**: where your pointers have been. A commit you reset away is not reachable from the branch any more, so `git log` forgets it, but it appears in the reflog. This difference is the whole point.

#### Names it gives you

- `HEAD@{n}`: where HEAD was `n` moves ago.
- `main@{2}`: where `main` was two moves ago. Each branch has its own reflog: `git reflog show main`.
- `main@{yesterday}` or `HEAD@{2.hours.ago}`: positions by time.
- `@{-1}`: the branch you were on before this one (that is what `git switch -` uses).

You can use any of these anywhere a commit is expected: `git show HEAD@{3}`, `git diff main@{1} main`, `git reset --hard HEAD@{1}`.

#### Showing it differently

```text
$ git reflog show --date=relative -2
375a78f HEAD@{3 years, 1 month ago}: reset: moving to HEAD@{1}
8864664 HEAD@{3 years, 1 month ago}: reset: moving to HEAD~2
$ git log -g --format='%gd %gs' -3
HEAD@{0} reset: moving to HEAD@{1}
HEAD@{1} reset: moving to HEAD~2
HEAD@{2} checkout: moving from feature to main
```

(The "3 years" is because the lab's clock is fixed in 2023.) `git log -g` walks the reflog as if it were a log, so all the usual formatting works: `%gd` is the reflog name, `%gs` its subject, `%H` the hash. The lab's second task parses exactly that.

#### What it does not record

- **Uncommitted work.** If you ran `git reset --hard` while you had edits that were never staged or committed, the reflog cannot help, because those edits never became objects. Staged but uncommitted files are sometimes findable with `git fsck --lost-found`, but do not count on it. This is the strongest reason to commit early.
- **Other people's work.** The reflog is **local**. A fresh clone has an almost empty one. It cannot recover what happened on a colleague's machine.
- **Old entries.** They expire.

**Try it.** In the lab's first cell, delete the `feature` branch and print the reflog. Find the line for its last commit.

## 2
### Recover: go back to a position

Now the useful part. Because every position is named, getting back is one command. The diagram's third node is the **tool** that moves a branch back, and its result, the recovered commits.

#### Undoing a hard reset

You had three commits, ran `git reset --hard HEAD~2`, and want them back:

```text
$ git reset --hard HEAD~2
$ git reflog -3
8864664 HEAD@{0}: reset: moving to HEAD~2
375a78f HEAD@{1}: checkout: moving from feature to main
762b2e6 HEAD@{2}: commit: feature work
$ git reset --hard HEAD@{1}
HEAD is now at 375a78f three
$ git log --oneline
375a78f three
97b2897 two
8864664 one
```

The reset itself is a move, and the reflog recorded it as `HEAD@{0}`. The position **before** it is `HEAD@{1}`. Resetting to that puts the branch back at commit `three` with all files restored. This is the lab's first task. One caution: use the reflog name that is right for **your** history. `HEAD@{1}` is the position before the latest move only if the last thing you did was the mistake. If you made other moves since, count further back, or use the hash from the reflog output.

A shortcut that works right after many operations: `ORIG_HEAD`. Git sets it before a reset, merge, rebase or pull to the previous tip, so `git reset --hard ORIG_HEAD` is often all you need immediately afterwards.

#### Rescuing a deleted branch

You deleted a branch with `git branch -D feature` and then realised it held unmerged work. A branch is a pointer, and the commits it pointed at still exist. You only need to find the hash:

1. `git reflog` and find the last entry where you were on `feature`. The line for the move away shows `checkout: moving from feature to main`. The entry **just below it** (older) is the last commit on `feature`.
2. `git branch feature <that hash>` recreates the branch.

```text
$ git branch rescued 762b2e6
$ git log --oneline rescued
762b2e6 feature work
375a78f three
97b2897 two
8864664 one
```

The lab's second task does this in code, by reading `git log -g` and looking for `checkout: moving from <name> to`. It is a good example of automating what you would do by eye.

If you remember the commit message but not the position, search the reflog: `git reflog | grep "feature work"` or `git log -g --grep="feature work"`.

#### When the reflog is not enough

The commit might be unreachable and **not** in your reflog, for example after a clone that lost the branch, or if the reflog expired. Then:

```text
$ git fsck --lost-found
```

lists **dangling** commits, objects that nothing points to. Each is shown with its hash, and you can inspect it with `git show <hash>`, then rescue it with `git branch rescued <hash>`. `git fsck --unreachable` is the broader version. (In the lab's tiny repository there are none, so the output is empty, which is the correct answer.)

#### Recovering a commit you amended or rebased away

An amend, rebase or interactive rebase replaces commits with new ones. The old ones are still in the reflog under positions like `HEAD@{6}: commit (amend): ...` and the entry before it. Reset to the entry **before** `rebase (start)` to undo a whole rebase, or `git cherry-pick <old hash>` to take back a single commit.

#### Recover safely: look before you leap

1. **Do not run more commands that move things** until you have found the hash. Each move adds noise.
2. **Inspect first:** `git show <hash>` or `git log --oneline <hash>` tells you whether it is the right one.
3. **Create a branch** at the hash instead of resetting, when you are not sure: `git branch rescued <hash>`. It is non-destructive, and you can compare.
4. If your working folder has uncommitted changes, **commit or stash** them before `reset --hard`, which overwrites them.

**Try it.** Do the first task. Then, in a scratch repo of your own, try the reverse: make a commit, `git reset --hard HEAD~1`, and find it again with `git reflog`.

## 3
### Limits: local and temporary

The fourth diagram idea is a caution: the reflog is a net, not a vault. Knowing its limits is the difference between confidence and false security.

#### It is local

The reflog lives in `.git/logs/` on your machine. It is not pushed, and it is not cloned. If your laptop dies, so does the diary. If a teammate force-pushes over your work on the server, **their** reflog and **yours** may know about it, but the server's may not, and a fresh clone knows nothing. That is why "I will just find it in the reflog" is a plan for your own mistakes on your own machine and not for a team backup.

Some hosting platforms keep their own record of recent pushes (an activity log or a way to restore a deleted branch), which can help when a branch is deleted on the server. Treat that as a convenience, not a guarantee.

#### It expires

Reflog entries are pruned by `git gc` after a time: by default **90 days** for entries whose commits are still reachable from somewhere, and **30 days** for unreachable ones (`gc.reflogExpire` and `gc.reflogExpireUnreachable`). Once an entry expires and the object is unreferenced, garbage collection may delete it after a further grace period (`gc.pruneExpire`, two weeks by default). So the rule of thumb: you have about a month to notice a mistake. If something matters, make a tag or a branch and it is protected for good.

You can see and set these:

```text
$ git config gc.reflogExpireUnreachable      # how long unreachable entries are kept
$ git config --global gc.reflogExpireUnreachable 90.days
```

#### Resetting is not what loses work; ignoring it is

Most "lost work" stories are not lost at all. They fall into three groups:

1. **Committed, then moved away** (reset, rebase, deleted branch, bad merge). Recoverable from the reflog within the window.
2. **Never committed** (edits wiped by `reset --hard`, `checkout .` or `clean -f`). **Not** recoverable by Git. Your editor's local history may have them.
3. **Committed on someone else's machine only.** Ask them.

Group 2 is why the habit "commit early, tidy later" is so valuable: a commit, even a messy one, puts your work under the reflog's protection. Many developers commit a "wip" every time they get something working and clean it up with an interactive rebase before sharing.

#### Backup branches and tags

The cheapest durable safety net is a **name**. Before any risky operation (a big rebase, a history rewrite, a complicated merge), run:

```text
$ git branch backup-before-rebase
```

It costs one tiny file, and it keeps the old tip alive indefinitely. If the operation goes well, delete it. If not, `git reset --hard backup-before-rebase`. For things that must never vanish, such as a release, use a tag.

#### Reflog in team workflows

Force pushes make the reflog matter on shared work. Suppose Bob force-pushes and your commits disappear from the remote. If you still have them locally, `git reflog` finds the old tip of your copy of the branch. Push it to a new branch (`git push origin <hash>:refs/heads/rescue`) and open a pull request. Likewise, if **you** overwrote someone's work and you pushed from a clone that had fetched their commits, the old tip may be in your `origin/main@{1}`: a remote-tracking branch has a reflog of its own.

#### A short checklist for "I think I lost something"

1. **Stop and do not panic.** Do not run `git gc` or `git clean`.
2. `git status` to see where you are, and `git reflog` to see where you have been.
3. Find the hash: by message, by time, or by position.
4. `git branch rescued <hash>`, then inspect with `git log` and `git diff`.
5. Reset or merge `rescued` where it belongs.
6. If it is not there, try `git fsck --lost-found`, your editor's history, and a teammate's clone.

#### Common mistakes

- **Counting the wrong `@{n}`.** After several operations, `HEAD@{1}` is not the position you want. Read the reflog lines.
- **Resetting before looking.** Inspect with `git show` first.
- **Trusting the reflog as backup.** It is local and temporary.
- **Running `git gc --prune=now`** to "clean up", which deletes the safety net.
- **Expecting it to hold uncommitted edits.**

**Try it.** The harder task asks you to find a commit by its message in the reflog after the branch has moved on. Notice that you must search all reflog entries, not just the latest.

#### A worked scenario: the interactive rebase that ate a commit

Priya is tidying six commits with `git rebase -i HEAD~6`. In the editor she changes one `pick` to `drop` by mistake, finishes the rebase, and only later notices that her "add retry config" commit is missing. She has already made two further commits.

She runs `git reflog` and reads upwards from the rebase:

```text
a41c9d2 HEAD@{0}: commit: add logging
7e03f18 HEAD@{1}: commit: add timeout
3b8a6c0 HEAD@{2}: rebase (finish): returning to refs/heads/feature
...
c92d4ab HEAD@{9}: rebase (start): checkout main
5d1e7a3 HEAD@{10}: commit: fix typo in retry config
9f3b2c8 HEAD@{11}: commit: add retry config
```

The commit she lost is `9f3b2c8`, from before `rebase (start)`. She does not reset (that would also discard her two new commits). She cherry-picks it back:

```text
$ git cherry-pick 9f3b2c8
```

and the commit returns on top of her branch, with a new hash. A nice detail: she could also have used `git branch rescue 5d1e7a3` and compared the two states. The reflog turned a bad hour into a one-line fix.

#### Questions people ask at this point

**Does `git reflog` show the stash?** `git reflog show stash` does. Dropped stashes can be found with `git fsck --unreachable | grep commit`.

**Can I clear the reflog?** `git reflog expire --expire=now --all` and `git gc --prune=now` do, which is rarely a good idea except to remove secrets after a rewrite.

**Is there a reflog on the server?** Bare repositories do not keep reflogs by default. Hosting platforms record pushes differently.

**Why does `HEAD@{1}` change as I work?** It is relative to now: one move ago. Hashes do not change; names like `@{n}` do.

**How do I see what changed between two reflog positions?** `git diff HEAD@{3} HEAD`.
