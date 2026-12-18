## Amend

`git commit --amend` replaces the last commit: stage the forgotten file and amend, or add `-m` for a new message, or `--no-edit` to keep the old one. It makes a new commit with a new hash and moves the branch to it.

## Interactive rebase

`git rebase -i <base>` opens a list of the commits after `<base>`, oldest first, each starting with `pick`. Change the word to `reword` (edit the message), `squash` (fold into the previous commit and edit the message), `fixup` (fold in, keep the previous message), `drop` (remove) or reorder the lines. Git replays the commits in the new order.

## The rule

Rewriting creates new commits. That is safe for commits only you have, and harmful for commits others have already based work on. If you must push rewritten commits to your own branch, use `--force-with-lease`.
