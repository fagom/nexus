## The cycle

Update `main`, branch from it, commit, `git push -u origin <branch>`, open a pull request. Reviewers comment, you push more commits to the same branch, checks run, and when it is approved the branch is merged and deleted.

## Keeping up

If `main` moves on while you work, bring it in: `git fetch` then `git merge origin/main` (or rebase). Small branches that merge within a day or two rarely conflict.

## Landing it

A **merge commit** preserves every commit and the branch shape. **Squash** turns the branch into one commit on `main`: tidy, but it loses the individual commits. **Rebase and merge** replays the commits onto `main` linearly.
