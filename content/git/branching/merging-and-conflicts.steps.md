## 1
### Combine: bring two lines of work together

Imagine two colleagues each take a copy of the same recipe book on Monday. One improves the soup chapter, the other the desserts. On Friday they want one book with both improvements. They do not need to retype anything: they compare each copy against the Monday original, see what each person changed, and apply both sets of changes. The only trouble is if both rewrote the same paragraph.

That is a **merge**. Git looks at the two branches, finds the last commit they have in common (the Monday copy, called the **merge base**), works out what each branch changed since, and combines the two sets of changes. The first diagram node is the **feature branch**, and the second is the `merge` step that combines it into the target.

#### Fast-forward: when there is nothing to combine

The simplest case is when the branch you are merging into has no new commits of its own. Imagine `main` has stood still while you worked on `a`:

```text
main:  A---B
              \
a:             C---D
```

`main` is a straight line behind `a`. There is nothing to combine, so Git just slides the `main` label forward to `D`:

```text
$ git switch main
$ git merge a
Updating daf5b9e..74d83fc
Fast-forward
 a.txt | 1 +
 1 file changed, 1 insertion(+)
```

The words `Fast-forward` tell you that no new commit was made. The history stays a straight line, and `main` now points where `a` does. Cheap and tidy.

#### Three-way merge: when both sides moved

If `main` also got a new commit while you worked, the histories have diverged, and sliding a label is no longer enough:

```text
main:  A---B---E
            \
feature:     C---D
```

Git uses three snapshots: the **merge base** (`B`), the tip of `main` (`E`) and the tip of `feature` (`D`). For each file it asks: did only one side change this file relative to the base? Then take that side's version. Did both change it, in different places? Combine them. Did both change the same lines? That is a conflict, which the next step covers. When it works, Git records a **merge commit** with two parents:

```text
$ git merge idli-special
Merge made by the 'ort' strategy.
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
$ git log --oneline --graph --decorate
*   daf5b9e (HEAD -> main) Merge branch 'idli-special'
|\
| * 609b6cc (idli-special) add idli
* | 66244c1 fix price
|/
* 6b4cec8 add prices
* bab1c78 add menu
```

Read the graph: the commit `daf5b9e` at the top has two lines coming into it, from `fix price` (main's side) and `add idli` (the branch's side). The history now records honestly that two lines of work were combined. The words `'ort' strategy` name Git's modern merging algorithm (older versions say `recursive`). You rarely need to think about it.

You can check which kind of merge happened by counting parents: `git rev-list --parents -n1 HEAD` prints the commit followed by its parent hashes. One parent means a normal commit or a fast-forward; two means a merge commit.

#### Forcing a merge commit with --no-ff

Sometimes you want a merge commit even when a fast-forward is possible, because the merge commit is a marker saying "this feature was merged here", and it groups the branch's commits together in the graph. That is what `--no-ff` does, and it is the lab's first task:

```text
$ git merge --no-ff -m "Merge b" b
Merge made by the 'ort' strategy.
```

The opposite, `--ff-only`, refuses to merge unless a fast-forward is possible. It is a useful safety net for scripts and for `git pull`.

#### Before you merge

A short routine prevents most trouble:

1. `git status`: your working folder should be clean, so that the merge is the only change in play. Commit or stash first.
2. `git switch` to the branch you want to **receive** the changes (usually `main`). A merge always goes *into the branch you are on*.
3. `git merge <other-branch>`.

Remember the direction. `git merge feature` while on `main` brings `feature` into `main`. It does not change `feature`.

**Try it.** In the lab, the first cell builds a diverged pair of branches that edit the same line. Run it and read the last line of output before moving on.

## 2
### Conflict: two edits to the same lines

Return to the two colleagues. If both rewrote the same paragraph differently, no amount of comparing tells you which version should win. Someone has to decide. A merge **conflict** is exactly this: Git combined everything it could, and stopped at the places where both sides changed the same lines in different ways. Conflicts are not errors, and they are not a sign you did something wrong. They are the tool asking a question only a human can answer.

The third diagram node is **you**, the one who decides.

#### What a conflict looks like

Both branches edited the second line of `menu.txt`. One made it `masala chai`, the other `filter coffee`:

```text
$ git merge spicy
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
Automatic merge failed; fix conflicts and then commit the result.
$ git status -s
UU menu.txt
```

`UU` means "unmerged, updated on both sides". Git has stopped halfway: the merge is **in progress**. Open the file and you will find markers:

```text
tea
<<<<<<< HEAD
filter coffee
=======
masala chai
>>>>>>> spicy
```

Read it like a question:

- Between `<<<<<<< HEAD` and `=======` is **your side**: the branch you are on (HEAD), here `filter coffee`.
- Between `=======` and `>>>>>>> spicy` is the **other side**: the branch you are merging in, here `masala chai`.
- Lines outside the markers merged fine.

The file is now invalid text on purpose, so that you cannot miss it, and so that a build or test run fails loudly if you forget.

#### Resolving it, step by step

1. **Decide** what the final text should be. Keep yours, keep theirs, keep both, or write something new. Often the right answer requires understanding what each person was trying to achieve, which may mean asking them.
2. **Edit the file** so it contains exactly the final text, and **delete all three marker lines**. For this example, keeping both:

   ```text
   tea
   masala chai
   filter coffee
   ```

3. **Stage** the file to tell Git it is resolved: `git add menu.txt`.
4. **Finish** the merge: `git commit` (Git has prepared a message), or `git merge --continue`.

```text
$ git add menu.txt
$ git merge --continue
[main 4710218] Merge branch 'spicy'
$ git log --oneline --graph
*   4710218 Merge branch 'spicy'
|\
| * cd19373 spicy
* | 6f38b95 sweet
|/
* 50de6c1 start
```

The graph looks like any other merge. The conflict left no trace except your resolution inside the merge commit. That is the lab's second task.

#### Useful tools while resolving

- `git status` lists the unresolved files under "Unmerged paths".
- `git diff --name-only --diff-filter=U` prints only the unresolved paths, handy for scripts.
- `git diff` during a conflict shows a combined diff of both sides.
- `git checkout --ours <file>` or `git restore --ours <file>` keeps **your** version of a file wholesale; `--theirs` keeps the other branch's. Then `git add` it. Be careful: "ours" and "theirs" are from the point of view of the merge, so during a **rebase** the meanings swap (a later lesson explains why).
- `git config merge.conflictStyle zdiff3` also shows the **common ancestor** between the markers, which often makes the right answer obvious.
- `git mergetool` opens a visual three-pane tool, and editors such as VS Code highlight each side with "Accept current / incoming / both" buttons.

#### Other kinds of conflict

Not every conflict is two edits to a line. Git also stops when one side **deleted a file the other modified**, when both sides **added a file of the same name** with different content, and when both **renamed** the same file differently. Status shows these as `DU`, `UD`, `AA` and similar. You resolve them the same way: decide, `git add` (or `git rm` if you decide the file should go), then continue.

#### Resolving correctly means testing

Removing the markers is only half the job. A merge can be **textually clean and logically broken**: both sides compiled and passed alone, but together they call a function whose signature the other side changed. After any non-trivial merge, **build and run the tests** before pushing. The merge commit is a new state that nobody has tested yet.

**Try it.** After the conflict cell, use `print(r.read("menu.txt"))` to look at the markers yourself, then solve the second task.

## 3
### Control: small branches, early merges, abort when lost

The last node of the diagram is the **tool of control**. The most important thing to know about merges is how to stay calm when one goes wrong, and how to make them go wrong less often.

#### You can always back out

A merge in progress is a state, not a commitment. If you open a conflict and realise you are not ready, or you made a mess of the resolution, undo the whole thing:

```text
$ git merge --abort
```

This restores your branch and working folder to exactly how they were before you started the merge. Nothing is lost, provided your folder was clean beforehand (which is why the routine said to start clean). The lab's third cell does this: after the abort, `git status` is empty and the file has your original content.

If you have already committed a bad merge but not pushed, `git reset --hard ORIG_HEAD` returns to before the merge. If it is pushed, treat it like any shared mistake and use `git revert -m 1 <merge-commit>` (the undoing lesson's depth section explains `-m`).

#### Choosing a side automatically

When you know in advance that one side should win any disagreement, you can say so, instead of editing files by hand:

```text
$ git merge -X theirs feature      # on conflicts, prefer the feature branch's lines
$ git merge -X ours feature        # on conflicts, prefer the current branch's lines
```

These `-X` options only decide the lines that actually conflict. Everything else merges normally. They are the harder lab task. Do not confuse them with the strategy `-s ours`, which records a merge but ignores the other branch's changes completely, and is rare.

Use automatic preference carefully. It resolves conflicts without you reading them, which is exactly the moment mistakes are made.

#### Make conflicts rarer

Most painful conflicts come from a branch that has lived too long. A few habits reduce them dramatically:

- **Keep branches small and short.** The fewer files and days involved, the fewer collisions.
- **Merge `main` into your branch often.** Resolve small conflicts while they are fresh, instead of one huge one at the end.
- **Talk to people** working in the same area. Two people reorganising the same file is a human problem more than a Git one.
- **Avoid mass reformatting** mixed with real changes. A commit that re-indents a whole file conflicts with everyone. Do formatting as its own commit, and tell the team.
- **Agree on formatters and line endings** so that tools do not produce competing edits.
- **Do not edit generated files by hand**, and do not commit them if you can avoid it. Lock files and compiled output conflict constantly; regenerate them after merging rather than hand-merging.

#### `rerere`: teach Git your resolutions

If you resolve the same conflict repeatedly (for example while keeping a long branch up to date by merging and then rebasing), `git config rerere.enabled true` makes Git remember how you resolved each conflict and reapply it automatically. The name stands for "reuse recorded resolution". Few people know about it, and it is a real time saver on long-lived branches.

#### A merge checklist

1. Clean working folder, on the receiving branch.
2. `git merge <branch>`.
3. If conflicts: read each carefully, edit, remove markers, `git add`.
4. `git merge --continue` (or `git commit`).
5. **Build and test.**
6. Only then push.

And remember the escape: if at any point you are lost, `git merge --abort`.

#### Common mistakes

- **Committing conflict markers.** Search for `<<<<<<<` before you commit. Many teams add a pre-commit check for it.
- **Taking "ours" or "theirs" without reading.** You may silently throw away a colleague's work.
- **Merging in the wrong direction.** Check which branch you are on first.
- **Panicking and re-cloning.** Re-cloning loses nothing you pushed, but also does nothing for unpushed work. Use `--abort`.

**Try it.** Do the harder task, `take_theirs`, and then read the resulting file. Notice that the other side's line won, and that Git still recorded a two-parent merge commit.
