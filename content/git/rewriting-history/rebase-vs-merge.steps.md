## 1
### Replay: same changes, new base

You have a feature branch with two commits, and while you worked, `main` moved on by one commit. Your branch is now **based on an old `main`**. You want your work to sit on top of the latest one. You already know one answer: merge `main` into your branch, which creates a merge commit and keeps the parallel history. **Rebase** is the other answer, and it is worth understanding properly because it changes how history looks.

An analogy: you are writing a chapter in a shared document. A colleague edits the intro while you work. You can **merge** by saying "here is my chapter, and here is where we combined it with the new intro." Or you can **rebase** by taking your chapter, setting it aside, picking up the *new* version of the document, and typing your chapter in again on top of it, so it looks as though you started from the new intro all along.

Rebase does exactly that with commits. In the diagram, the first node is your **feature branch**, the second is the **replay** step, and the third is the **tip of main** where it ends up.

#### What `git rebase main` does

Run it while on the feature branch. Git:

1. finds the commits on your branch that are not on `main` (here `f1` and `f2`),
2. sets them aside,
3. moves your branch to the tip of `main`,
4. applies each set-aside commit again, in order, as a new commit.

Before:

```text
* fb905b0 m1
| * 150ce79 f2
| * bcd3012 f1
|/
* a6a43d0 base
```

```text
$ git switch feature
$ git rebase main
```

After:

```text
* 632371d f2
* f45daa2 f1
* fb905b0 m1
* a6a43d0 base
```

(Real output from the lab.) The history is now a **straight line**, and there is no merge commit. Look at the hashes: `f1` was `bcd3012` and is now `f45daa2`. The commit has the same message and the same change, but a different parent, and so a different hash. Rebase did not move commits. It **copied** them onto a new base and moved the branch label to the copies. The originals remain, unreferenced, and the reflog records the replay:

```text
$ git reflog -4
632371d HEAD@{0}: rebase (finish): returning to refs/heads/feature
632371d HEAD@{1}: rebase (pick): f2
f45daa2 HEAD@{2}: rebase (pick): f1
fb905b0 HEAD@{3}: rebase (start): checkout main
```

Read from the bottom: start at `main`'s tip, pick `f1`, pick `f2`, finish. It is a cherry-pick of each commit in turn.

#### What it looks like afterwards

If you then merge the feature into `main`, Git finds that `main` is a direct ancestor of the feature, so the merge is a **fast-forward**: no merge commit at all, and `main` just advances. This is why teams that want a linear history rebase before merging. The lab's first task does the rebase and checks that the feature now starts at `main`'s tip.

#### Merge versus rebase, side by side

| | Merge | Rebase |
|---|---|---|
| History shape | branches and merge commits | one straight line |
| Existing commits | untouched | **copied** with new hashes |
| Records that work was parallel | yes | no |
| Conflicts | resolved once, in the merge commit | resolved per replayed commit |
| Safe on shared branches | yes | **no** (rewrites history) |
| Undo | revert the merge commit | reflog / `ORIG_HEAD` |

Neither is "better". Merge tells the truth about what happened. Rebase tells a tidier story. Many teams use both: rebase locally to keep your own branch current and clean, then a merge commit or a squash to land it.

#### Rebase to keep a branch current

A frequent use is bringing `main`'s new commits under your branch while you work:

```text
$ git fetch origin
$ git rebase origin/main
```

This keeps your branch a short, tidy stack on top of the latest `main`, so the final merge is trivial. If your branch has already been pushed, a rebase rewrites it, and you must force-push with `--force-with-lease` and be sure nobody else uses the branch.

`git pull --rebase` does the fetch and the rebase in one go, which is why many people set `pull.rebase true` to avoid the extra merge commits that a plain `git pull` creates when you have local commits.

**Try it.** In the lab, run the first two cells and compare the graph before and after. Count the merge commits (there are none after a rebase).

## 2
### Conflicts: resolve once per commit

A merge combines two branches in one step, so a conflict appears once. A rebase replays commits **one at a time**, so a conflict can stop it at any of them. Nothing is wrong; it is the same question as in a merge ("both edited these lines, which should win?") asked at each commit that touches them. The second diagram node is the **replay**, which may pause.

#### What a stopped rebase looks like

On `spicy`, run `git rebase main`, where both sides edited the same line of `menu.txt`:

```text
$ git rebase main
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
Rebasing (1/1)
error: could not apply cd19373... spicy
Could not apply cd19373... spicy
$ git status -sb
## HEAD (no branch)
UU menu.txt
```

Three things to notice. First, `HEAD (no branch)`: during a rebase Git detaches HEAD while it builds the new commits, and puts the branch back at the end. Second, `UU menu.txt` is the same "both modified" status as in a merge. Third, `(1/1)` tells you which commit of how many it is on. The file has the same markers as in a merge:

```text
tea
<<<<<<< HEAD
filter coffee
=======
masala chai
>>>>>>> cd19373 (spicy)
```

#### The surprising part: ours and theirs swap

Look at which side is which. Between `<<<<<<< HEAD` and `=======` is `filter coffee`, which is the line from **`main`**, not from your branch. Between `=======` and `>>>>>>>` is `masala chai`, your own commit being replayed. This is the reverse of a merge, and it confuses everyone once.

The reason: during a rebase, Git is building the new history **on top of main**. "Ours" (HEAD) is the branch being built, which currently equals `main` plus any commits already replayed. "Theirs" is the commit being applied, which is your work. So with `git checkout --ours menu.txt` you keep **main's** version, and with `--theirs` you keep **your** commit's. If you remember only one thing: in a rebase, "theirs" is *you*.

#### Resolving and continuing

The steps are the merge steps plus one command:

1. Edit the file to the final text and remove all the markers (here both lines).
2. `git add menu.txt`.
3. `git rebase --continue`.

```text
$ git rebase --continue
[detached HEAD 240ed14] spicy
 1 file changed, 1 insertion(+)
$ git log --oneline --graph
* 240ed14 spicy
* 6f38b95 sweet
* 50de6c1 start
```

Git commits your resolution as the replayed commit, moves on to the next commit if there is one, and finally puts the branch back at the new tip. If you have several commits, you may resolve several conflicts in turn. That is the lab's second task.

Do **not** run `git commit` in the middle of a rebase conflict unless you mean to: use `--continue`, which handles the commit and the bookkeeping.

#### Ways out

- `git rebase --abort` returns you to exactly where you were before the rebase started. Use it whenever you are unsure.
- `git rebase --skip` throws away the commit that conflicted, which is right only when its change is already in the base.
- If you finish and are unhappy, the reflog has the old tip. `git reset --hard ORIG_HEAD` right after a rebase returns to the state before it.

#### Why a rebase can conflict repeatedly

If your branch has five commits that all touch the same lines as `main`'s changes, you may be asked to resolve the "same" conflict five times, because each commit is replayed separately. Three remedies: squash your commits first (so there is one to replay), merge instead (one conflict resolution), or enable `rerere` so that Git remembers your resolution and reapplies it.

#### Conflicts are signals

A conflict means two people changed the same code. It is worth asking whether those changes still make sense together: a textually clean rebase can still produce code that does not build or behave properly, because each commit was written against the old base. **Run the tests after a rebase**, ideally on every commit (`git rebase -x "make test" main`), before you push.

**Try it.** After the second lab task runs, look at the final log. It is linear, and the conflicting file contains both lines. Compare how it would have looked with a merge: an extra merge commit and the same resolved file.

## 3
### Rule: private history only

The third diagram node is a warning. Rebase rewrites commits, and so it comes with the same rule as amend, in a sharper form.

> **Do not rebase commits that exist outside your repository.**

The reasoning is the one from the last lesson. Suppose you and Priya both have commits `f1` and `f2` on a shared branch. You rebase them onto a newer `main`, producing `f1'` and `f2'`, and force-push. Priya still has `f1` and `f2`, with her own `f3` on top. When she next pulls, Git sees your branch contains `f1'` and `f2'` and hers contains `f1`, `f2` and `f3`. They have the same changes but are different commits, so Git treats them as two unrelated sets and merging brings in **both**, duplicating work and creating conflicts. She loses an afternoon untangling it. It is not a bug in Git. It is the cost of rewriting history others depend on.

So the safe zones are:

- **Local commits never pushed.** Rebase freely.
- **A personal feature branch**, even if pushed, when you know nobody else is working on it. Force push with `--force-with-lease`.
- **Never** shared branches: `main`, `develop`, release branches, or a branch a teammate has checked out.

A practical test before rebasing a pushed branch: "Could anyone have a copy of these commits?" If you are not sure, merge.

#### Moving a branch with `--onto`

There is a more precise form of rebase for when you need to move a branch from one parent to another. Imagine this:

```text
main:      A---B
                \
feature:         C---D
                      \
topic:                 E---F
```

`topic` was started from `feature`, but now `feature` has stalled and you want `topic` to depend only on `main`. A plain `git rebase main` on `topic` would bring `C` and `D` along (they are in its history). You want only `E` and `F` moved. `--onto` takes three arguments, in this order: **new base, old base, branch**.

```text
$ git rebase --onto main feature topic
```

Read it as "take the commits on `topic` that are **not** on `feature`, and replay them onto `main`." The result:

```text
main:      A---B---E'---F'
                \
feature:         C---D
```

Now `topic` sits on `main` alone, with `feature` untouched. This is the lab's harder task. `--onto` is also how you remove a range of commits from the middle (`git rebase --onto A B`: replay what comes after `B` onto `A`, dropping everything in between) and how you reparent a branch after a squash merge made its base disappear.

#### Rebase or merge: how to decide

A few rules of thumb that work on most teams:

1. **Keep your own branch current with rebase** if the branch is private and short-lived.
2. **Land with the team's agreed method**: merge commit, squash or rebase-and-merge, set once on the platform.
3. **Merge instead of rebase when the branch is shared**, long-lived or when preserving the truth of the history matters (audits, releases).
4. **Never rebase `main`.**
5. **When in doubt, merge.** It always works and never rewrites anything.

Whatever you pick, apply it consistently. A repository with a mixture of squash, rebase and merge commits is the hardest kind to read.

#### Pull with rebase

The most common unintended merge commit comes from `git pull` when you have local commits and the remote has moved: it creates a merge commit with a message like `Merge branch 'main' of origin`. Those add noise to the history. Two fixes are `git pull --rebase`, which replays your local commits on top of the fetched ones, or `git config --global pull.rebase true`. It is safe, because you are rebasing only your own unpushed commits. If you rebase commits you **have** pushed, you are back at the golden rule.

#### Common mistakes

- **Rebasing a branch others use**, then force-pushing. This is the one mistake to avoid.
- **Confusing ours and theirs** during a conflict and keeping the wrong side. In a rebase, `--theirs` is your commit.
- **Continuing without resolving.** `git rebase --continue` with unresolved files fails; `git add` them first.
- **Committing in the middle** of a rebase instead of using `--continue`.
- **Not testing afterwards.** Replayed commits may not build.
- **Losing track.** `git status` always says "rebase in progress" and tells you the next command. Read it.

**Try it.** The harder task uses `--onto`. Draw the before-and-after graph on paper, then compare it with `t.graph()` after your solution runs.

#### A worked scenario: keeping a long feature current

Priya has been on a feature branch for three days with six commits. Each morning `main` has two or three new commits. If she waits until the end, she may face dozens of changes at once. Instead she does this every morning:

```text
$ git fetch origin
$ git rebase origin/main
... fix any conflict while it is small, then:
$ git rebase --continue
$ git push --force-with-lease
```

Her branch stays a tidy stack on the latest `main`, and conflicts are small and fresh. On day three, the pull request merges with a fast-forward or a squash, and nothing surprising happens. She is the only person working on this branch, so rewriting it is safe, and she told the reviewer in the pull request that she rebases daily.

Contrast Bob, who shares a branch with Asha. They agreed on merge only: each does `git pull` (a merge) and pushes ordinary commits. The history has a few merge commits, but no one's work is ever invalidated.

#### Questions people ask at this point

**Does rebase lose my changes?** No. It replays them. Conflicts are the only place where choices are made, and by you.

**Why do my commits have new hashes after a rebase?** The parent changed, so the commit's content (which includes the parent hash) changed.

**Can I rebase a branch containing merge commits?** By default rebase flattens them away. Use `--rebase-merges` to keep their structure.

**How do I abandon a rebase?** `git rebase --abort`.

**I force-pushed over a teammate's commits. What now?** Do not panic and do not push again. Ask them for the old tip (their reflog or clone has it), or find it with `git reflog` if it was on your machine. Create a branch at that hash and merge or cherry-pick it back.
