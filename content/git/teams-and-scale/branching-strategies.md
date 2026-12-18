## Three shapes

**Trunk-based development:** one main branch, tiny changes merged daily, unfinished work hidden behind flags. **GitHub flow:** short feature branches, a pull request for each, merge to `main`, deploy from `main`. **Git flow:** long-lived `develop`, plus `feature/*`, `release/*` and `hotfix/*` branches, for software with versioned releases.

## Landing a branch

A **merge commit** keeps the branch's commits and records the join. A **squash** merge turns the branch into one commit. **Rebase and merge** replays the commits on top of main for a straight line. Pick one per repository.

## Releases

`git switch -c release/1.0`, then `git tag -a v1.0 -m "Release 1.0"`. Bugs found later are fixed on `main` and cherry-picked to the release branch.
