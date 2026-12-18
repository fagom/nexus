### What this is about
Merging combines two branches. When only one side moved, Git just slides a label. When both moved, Git builds a merge commit, and when both edited the same lines, you decide the final text.

### What you need to know
- A merge goes into the branch you are on.
- `--no-ff` forces a merge commit; `--ff-only` refuses to make one.
- A conflict shows both versions between `<<<<<<<`, `=======` and `>>>>>>>`; edit, `git add`, then commit.
- `git merge --abort` returns you to before the merge.
- `-X theirs` prefers the other branch only for the lines that conflict.

### What you'll do
Run the cells to cause a conflict and abort it. Then do the tasks: force a merge commit, resolve a conflict by hand, and resolve one automatically in favour of the other branch.

## Task 1
Write `merge_feature(repo, branch)`. You are on `main`, which has no new commits, so a plain merge would only move the label. Merge `branch` anyway so that a **merge commit** is created, with the message `Merge <branch>`.

## Task 2
Write `resolve_conflict(repo)`. A merge of `spicy` into `main` has stopped on a conflict in `menu.txt`. Make the final file keep **both** new lines (`masala chai` and `filter coffee`), with no markers, and finish the merge so it is committed.

## Task 3
Write `take_theirs(repo, branch)`. Merge `branch` into the current branch, and wherever the two conflict, prefer the **branch's** version. The merge must complete and be committed without you editing any file by hand.
