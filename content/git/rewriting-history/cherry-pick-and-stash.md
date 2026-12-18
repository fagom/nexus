## Cherry-pick

`git cherry-pick <commit>` computes the change that commit made and applies it to your current branch as a **new** commit (new hash, same message and author). `-x` adds a line recording the original hash. It is how fixes are backported to release branches.

## Stash

`git stash` saves modified tracked files and returns the folder to the last commit. `git stash -u` also saves untracked files. `git stash list` shows the shelf and `git stash pop` restores the newest entry and removes it. `git stash apply` restores without removing.

## Wrong branch

If you committed on `main` by mistake, create a branch at that commit (`git branch feature`), then move `main` back (`git reset --hard origin/main` or `HEAD~1`). Nothing is lost, because the branch keeps the commit.
