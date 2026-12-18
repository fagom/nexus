## Hooks

A hook is an executable file in `.git/hooks/` named for its moment: `pre-commit`, `commit-msg`, `pre-push`, `post-merge` and others. `pre-commit` receives nothing and a non-zero exit cancels the commit. `commit-msg` receives the path of the message file. `--no-verify` skips `pre-commit` and `commit-msg`.

## Sharing

`.git/hooks` is not versioned. Put hooks in a folder such as `hooks/`, commit it, and run `git config core.hooksPath hooks`. The checks that must never be skipped belong on the server.

## Signing

`git config gpg.format ssh`, `user.signingkey <public key>`, `commit.gpgsign true`. `git log --show-signature` verifies against `gpg.ssh.allowedSignersFile`. GitHub shows a "Verified" badge when it knows the key.
