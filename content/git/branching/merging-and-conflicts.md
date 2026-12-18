## Two kinds of merge

If `main` has no commits that the feature branch lacks, merging only **moves the label** forward: a **fast-forward**. If both have new commits, Git builds a **merge commit** with two parents, using the commit where they split (the **merge base**) to work out what each side changed.

## Conflicts

When both sides changed the same lines differently, Git stops and writes both versions into the file between `<<<<<<<`, `=======` and `>>>>>>>`. Edit the file to the text you want, remove the markers, `git add` it, then `git commit`.

## Staying in control

`git merge --abort` puts everything back as it was before the merge. Short-lived branches and frequent merges of `main` into your branch keep conflicts small.
