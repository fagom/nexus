### What this is about
Hooks run your scripts at fixed points of the Git workflow, but they live in an untracked folder and can be skipped, so they are a convenience and not a guarantee. You install a hook, set up commit signing, and share a hook with a team through `core.hooksPath`.

### What you need to know
- A hook is an executable file named for its moment in `.git/hooks/`. A non-zero exit from `pre-commit` or `commit-msg` stops the commit.
- `git commit --no-verify` skips those hooks, and hooks do not travel with a clone.
- `git config core.hooksPath hooks` makes Git run hooks from a tracked folder.
- SSH signing needs `gpg.format ssh`, `user.signingkey`, an allowed-signers file and `commit.gpgsign true`.
- This sandbox has no `ssh-keygen` or `gpg`, so the signing task checks configuration only.

### What you'll do
Run the cell to see a failing hook block a commit and be bypassed. Then do the tasks: install an executable hook, configure SSH signing, and share a commit-message hook through a tracked folder.

## Task 1
Write `install_hook(repo, name, script)`. Save `script` as the executable hook `name` in the repository's hooks folder, so that Git runs it.

## Task 2
Write `configure_signing(repo, key, allowed)`. Configure the repository to sign every commit with the SSH public key in the file `key`, and to verify signatures against the allowed-signers file `allowed`.

## Task 3
Write `share_hooks(repo)`. Create the file `hooks/commit-msg` in the working folder that rejects any message not starting with `feat: `, `fix: `, `docs: ` or `chore: `, make it executable, and tell Git to use the `hooks` folder. Do not put anything in `.git/hooks`.
