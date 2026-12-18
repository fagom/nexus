## How Git matches ignore rules

Git reads ignore patterns from several sources and applies them in a fixed order of precedence: command-line patterns, then `.gitignore` files in the directory of the path and in each parent directory up to the repository root (deeper files override shallower ones), then `.git/info/exclude`, then the file named by `core.excludesFile`. Within one file, the last matching line wins. Because Git does not descend into an ignored directory at all, a negated pattern cannot reach into one; this is a deliberate optimisation, since scanning a huge ignored `node_modules` folder would make every `git status` slow. When a rule does not behave, `git check-ignore -v <path>` shows exactly which source and line decided.

## Tracked files are immune

The ignore mechanism is consulted only for untracked paths. A path in the index is tracked regardless of any rule, which is why untracking requires changing the index (`git rm --cached`). There is a related but different mechanism, `git update-index --assume-unchanged` and `--skip-worktree`, that tells Git to pretend a tracked file has not changed. People use it to keep a local tweak to a committed config file. It is fragile: pulls that change the file can fail or silently lose your edits. The healthier pattern is to commit a template (`config.example`) and keep the real file untracked and ignored.

## Configuration internals

Config files are INI-like, with sections (`[user]`) and optional subsections (`[remote "origin"]`). Values can be included from other files with `[include] path = ...`, and conditionally with `[includeIf "gitdir:~/work/"]`, `onbranch:` or `hasconfig:remote.*.url:` conditions. Git resolves a key by reading system, global and then local files, and later files override earlier ones for single-valued keys, while multi-valued keys (such as several `url.<base>.insteadOf` entries) accumulate. Environment variables can override some settings for a single command, for example `GIT_AUTHOR_NAME`, and the `-c key=value` option sets one for a single invocation: `git -c core.editor=true rebase -i`.

## Settings worth knowing beyond the basics

`core.autocrlf` and `.gitattributes` handle line endings. `diff.algorithm histogram` often produces clearer diffs. `merge.conflictStyle zdiff3` shows the common ancestor inside conflict markers, which makes conflicts much easier to resolve. `rerere.enabled true` remembers how you resolved a conflict and replays it. `push.autoSetupRemote true` saves the `-u` flag on first push. `fetch.prune true` removes stale remote branches. `help.autocorrect` fixes mistyped commands. None is required, but together they remove a surprising amount of friction.

## Credentials

Git itself never stores passwords. It asks a **credential helper** to supply them: `osxkeychain` on macOS, `manager` (Git Credential Manager) on Windows and cross-platform, `libsecret` on many Linux desktops. A helper called `store` writes the password to a plain text file and `cache` keeps it in memory for a time. Prefer the keychain-backed ones. For SSH, use keys with a passphrase and an agent. For automation, prefer short-lived tokens with the least scope that works, never a personal password.

## Security note on .gitignore and secrets

An ignore rule is a convenience, not a security control. It does not stop `git add -f`, and it does not protect a file that is already tracked. For real protection combine layered defences: a secret scanner in a pre-commit hook, the same scanner in the continuous integration pipeline, push protection on the hosting platform, and short-lived credentials that make a leak less damaging. When a leak happens, the order is always: revoke, rotate, then clean history.

## Interview angles

- "I added a file to `.gitignore` but it still shows up in `git status`. Why?" It is already tracked. Run `git rm --cached` and commit.
- "A teammate committed an API key and pushed. What do you do?" Revoke and rotate the key immediately, then remove it from history if needed, and add prevention (ignore rules, scanning).
- "Where do you put rules for your own editor's files?" In a global ignore file or `.git/info/exclude`, so the shared `.gitignore` stays project-specific.
- "How would you use a different email for work repositories?" A conditional include in the global config keyed on the work directory, or local config per repository.
