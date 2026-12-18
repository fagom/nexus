## What a rewrite really is

Git objects are immutable. "Rewriting" means creating new commit objects, with the same or modified trees and messages, and then moving a branch reference to the new tip. The old commits remain in the object database until garbage collection, kept alive for a while by the reflog. So a rewrite is a **pointer move plus new objects**, and it is reversible as long as you know the old pointer value. `ORIG_HEAD` is set by commands such as rebase, merge and reset to the previous tip, which is why `git reset --hard ORIG_HEAD` is often the quickest undo right after a mistake.

## How interactive rebase works

`git rebase -i` is a loop. Git detaches HEAD at the base, then reads the todo list and runs each command in turn: `pick` is a cherry-pick of that commit, `reword` a cherry-pick followed by an amend, `squash` and `fixup` an amend of the previous commit with the new commit's changes, `edit` a cherry-pick followed by a stop. State lives in `.git/rebase-merge/`, which is what `git status` reads to say that a rebase is in progress. At the end Git moves the original branch to the new tip. Since each replayed commit is a cherry-pick, conflicts are resolved per commit, and the todo list can also contain `exec <command>` lines (run a command, such as the test suite, after a commit) and `break` lines, which makes it possible to build and test every commit in a series: `git rebase -x "make test" main`.

## Other useful todo commands and options

`exec` runs a shell command between commits and stops the rebase if it fails. `label` and `reset` with `merge` allow rebasing a history that contains merges (`--rebase-merges`) while preserving its shape. `--update-refs` moves other branch names that point into the series, which makes stacked branches manageable. `--root` rebases the very first commit too. `--keep-base` replays commits onto the same base, handy when you only want to edit the series. `--autostash` stashes your uncommitted work, rebases and restores it.

## range-diff and reviewing a rewrite

After a rewrite, reviewers want to know "what changed since the last version". Comparing branch tips is useless because every commit has a new hash. `git range-diff <base>..<old-tip> <base>..<new-tip>` pairs commits by content and shows the differences between each pair, including changes to messages. Several platforms show this view when a branch is force-pushed. It also guards your own rewrites: run it before pushing to check that you changed only what you meant to.

## Signed commits and rewriting

A cryptographic signature covers the commit's content. Rewriting a signed commit invalidates the signature, and the replayed commit is signed again only if you have configured automatic signing (`commit.gpgSign`) and the signing key belongs to you. Rebasing someone else's signed commits makes them yours to sign, which changes the audit trail. Teams that require signatures usually forbid rewriting shared history for exactly this reason.

## Editing history at a larger scale

For rewriting thousands of commits (removing a directory, changing author emails, deleting a leaked secret) `rebase -i` is the wrong tool. `git filter-repo` rewrites an entire history quickly and safely according to rules, and `git filter-branch` is its deprecated predecessor. These produce a repository whose every commit hash differs, so everyone must re-clone. The leaked-secrets lesson covers when and how.

## Garbage collection and recovery limits

Unreferenced objects are removed by `git gc` after `gc.pruneExpire` (two weeks by default), and reflog entries expire after 90 days for reachable commits and 30 for unreachable ones. Hosting platforms run their own maintenance, so a commit you force-pushed away may vanish from the server sooner than from your laptop. If you need a durable record of the old tip, tag it or keep a backup branch.

## Decisions and trade-offs

Rewriting gives a clear, bisectable history at the cost of new hashes and the risk of disturbing anyone who built on the old commits. Squashing everything makes review easy but loses useful intermediate steps. The real choice is between a messy but honest record and a curated one, and the usual answer is: curate private work, never rewrite shared work.

## How it fails

Failures are rewriting a pushed branch others use, using plain `--force` and overwriting teammates' pushes, reordering dependent commits into conflicts, and dropping a commit by mistake. A rebase that finishes but produces code that no longer builds is subtler, because each commit was written against a different base.

## In production

Teams allow rewriting only on personal feature branches, require `--force-with-lease`, run tests after a rebase, and often squash on merge so individual commit hygiene matters less. Protected branches refuse force pushes entirely.

## Interview angles

- "What is the difference between `squash` and `fixup`?" Both fold a commit into the previous one; squash combines the messages for you to edit, fixup drops the folded commit's message.
- "How do you fix a typo in the third most recent commit?" Interactive rebase with `reword`, or `git commit --fixup` then `rebase -i --autosquash`.
- "Why is `--force-with-lease` safer than `--force`?" It refuses to overwrite remote commits that you have not fetched.
- "You rebased and lost commits. How do you recover?" The reflog still has them: find the entry before the rebase started and reset to it, or create a branch there.
- "When is rewriting history acceptable?" On commits that exist only locally, or on a branch you alone use, before others build on it; never on shared, protected or released history.
