## 1
### Hooks: scripts at fixed points

Code review catches a lot, but it is a poor place to find that someone committed a `.env` file, or that the commit message does not follow the team's format. Those are mechanical checks, and mechanical checks belong to machines. Git has a built-in way to run a script at the right moment: a **hook**.

A hook is simply an **executable file with a special name** in the repository's hooks folder (`.git/hooks/`). When Git reaches the matching point in its workflow, it runs the file. If the hook exits with a non-zero status, Git usually **stops** the action. Think of it as a doorman: Git is about to let a commit in, and the doorman checks something first. The diagram runs from the developer through the pre-commit hook and the commit-msg hook to the commit itself.

#### The hooks you will use

| Hook | Runs | Can stop it? | Typical use |
|---|---|---|---|
| `pre-commit` | before a commit is created, before the message is asked for | yes | linters, formatters, tests, secret scans |
| `prepare-commit-msg` | before the editor opens | yes | prefill the message (e.g. ticket number from the branch name) |
| `commit-msg` | after the message is written, with its file path as `$1` | yes | enforce message format |
| `post-commit` | after a commit | no | notifications |
| `pre-push` | before a push | yes | run the test suite |
| `post-merge` / `post-checkout` | after those operations | no | reinstall dependencies when a lockfile changed |
| `pre-rebase` | before a rebase | yes | refuse to rebase published branches |

Servers have their own: `pre-receive`, `update` and `post-receive` run on the remote when someone pushes, and are how a self-hosted server can reject a push. They are the ones that cannot be bypassed from a developer's machine.

#### A first hook

Here is a `pre-commit` hook that refuses to commit a file called `.env`:

```text
#!/bin/sh
if git diff --cached --name-only | grep -q '\.env$'; then
  echo 'pre-commit: refusing to commit .env'
  exit 1
fi
```

Save it as `.git/hooks/pre-commit` and make it executable (`chmod +x`). Now:

```text
$ git add .env
$ git commit -m 'add env'
pre-commit: refusing to commit .env
$ git status -s
A  .env
```

The commit did not happen, and the file is still staged. The hook inspected the **staged** files (`git diff --cached`), which is the right thing to check: the index is what the commit will contain, not your working folder. That is the lab's first task in general form: write any script as a hook file, make it executable, and Git runs it. The lab's check installs a hook that exits 1, proves a commit is blocked, then replaces it with one that exits 0.

Two details trip people up. The file must be **executable**; if it is not, Git silently ignores it (older versions print a hint). And it needs a **shebang** line (`#!/bin/sh`, `#!/usr/bin/env python3`) so the system knows how to run it. Any language works.

#### A commit-msg hook

The `commit-msg` hook receives the path of a file holding the proposed message:

```text
#!/bin/sh
grep -qE '^(feat|fix|docs|chore)(\(.+\))?: ' "$1" || {
  echo 'commit-msg: use feat:, fix:, docs: or chore:'
  exit 1
}
```

```text
$ git commit -m 'did stuff'
commit-msg: use feat:, fix:, docs: or chore:
$ git commit -m 'feat: add a'
[main 7cfb2f5] feat: add a
```

(Both outputs are real.) This is how a team enforces Conventional Commits, which feeds the automatic changelogs from the last lesson.

#### Keep hooks fast and quiet

A hook that takes 30 seconds teaches people to skip it. Run only what is cheap in `pre-commit` (format and lint the staged files, scan for secrets) and move slow work (the full test suite) to `pre-push` or to CI. Print one clear line saying what was wrong and how to fix it. Check only the **staged** content, and be careful that auto-fixers (formatters) that change files then re-stage them, or the commit contains the unformatted version.

**Try it.** In the lab's first cell, a pre-commit hook that always fails blocks a commit, and `--no-verify` bypasses it. Notice that the bypass worked, which the next step takes seriously.

## 2
### Sharing: hooks do not travel

Two awkward facts about hooks decide how you should use them.

**Fact 1: they are not part of the repository.** `.git/hooks/` is inside the `.git` folder, which is never committed, pushed or cloned. When a colleague clones the project, they get **no hooks**. You can write a perfect `pre-commit` and it protects only your own machine.

**Fact 2: they can be skipped.** `git commit --no-verify` (or `-n`) skips `pre-commit` and `commit-msg`, and `git push --no-verify` skips `pre-push`. The lab's first cell used it, and it worked. Anyone can also simply not install the hook, or delete it.

So a client-side hook is a **convenience**, a fast feedback loop that saves people from a failed CI run, and never a guarantee. Rules that must hold, such as "no secrets" or "tests pass before merge", need a second layer that cannot be skipped: a server-side hook or, more commonly now, a required CI check on the pull request. A good setup has both: the local hook for speed, the server check for certainty.

#### Sharing with `core.hooksPath`

The simplest way to make everyone run the same hooks: keep them in a folder inside the repository, commit that folder, and tell Git to look there.

```text
$ mkdir hooks
$ vi hooks/commit-msg        # the script from before
$ chmod +x hooks/commit-msg
$ git config core.hooksPath hooks
```

Git now runs hooks from `hooks/` (relative to the working tree root) and ignores `.git/hooks`. The folder is versioned, so hook changes go through review like any other code. Each developer must run the `git config` line once, because configuration is local, not shared either. Put it in a setup script, a `make setup` target or the README's first steps. That is the lab's third task: write `hooks/commit-msg`, make it executable, set `core.hooksPath`, and check that nothing was placed in `.git/hooks`.

You can check what a repository uses:

```text
$ git config core.hooksPath
hooks
$ git rev-parse --git-path hooks
hooks
```

(The second prints `.git/hooks` by default, as the real output showed.)

#### Hook managers

For bigger teams, tools such as **pre-commit** (a Python-based framework), **Husky** (JavaScript projects) and **lefthook** manage hooks from a config file. They install the hooks, run only on the staged files, cache environments and make it easy to share a catalogue of checks (formatters, linters, secret scanners) across many repositories. They solve the "everyone must run the setup" problem by hooking into the project's install step, and they run the **same** checks in CI, so what passes locally passes in the pipeline. For a single small repository, a plain folder and `core.hooksPath` is enough.

#### Good things to check in hooks

- **Secrets:** a scanner such as gitleaks or detect-secrets on staged changes. It is much cheaper to refuse the commit than to rotate a leaked key.
- **Formatting and linting** of changed files only.
- **Large files:** refuse anything above a size limit, which is the start of a bloated repository.
- **Commit message format** and ticket references.
- **Protected branches locally:** a `pre-push` that refuses pushes to `main` is kinder than a server error.

#### Security of hooks

Hooks are code that runs automatically on your machine. A cloned repository does not bring hooks by itself, which is a deliberate safety property, but `core.hooksPath` pointing at a tracked folder, or a hook manager's install step, runs code from the repository. Read what a project's setup runs before you run it, and be careful with `core.hooksPath` values set by someone else's script.

**Try it.** Complete the first and third tasks. Then, in your own repository, add a hook and try a commit with and without `--no-verify`.

## 3
### Signing: a key vouches for a commit

There is one more weakness in Git that hooks cannot fix. The author and committer of a commit are **just text**. Anyone can run `git config user.name "Asha Rao"` and `user.email asha@example.com` and make commits that claim to be Asha. Git does not check. On a team that is mostly a nuisance; for a project that ships software to many people, it is a supply-chain risk: how do you know a commit really came from a maintainer?

The answer is a **signature**: a cryptographic proof, made with a private key that only the author holds, that a particular commit's content was approved by that key. The last diagram node is the signature on the commit.

#### What a signature proves

A signed commit contains a signature over its content (tree, parents, author, message). Anyone with the matching **public key** can verify two things: the commit was signed by whoever holds the private key, and it has not been changed since. If someone alters the commit, its hash and its signature no longer match.

What it does **not** prove by itself is that the key belongs to a particular person. A signature from an unknown key only says "someone with this key". To trust it you need a way to connect keys to people: a list of allowed signers kept by the project, a web of trust, or a hosting platform that tells you which account registered the key. This is why platforms show a "Verified" badge only when the signing key is registered to the account.

#### SSH signing: the easy way

Git can sign with GPG (the original method), with S/MIME certificates, or, since Git 2.34, with an **SSH key**, which most developers already have. Setting it up takes four settings, and that is the lab's second task:

```text
$ git config gpg.format ssh
$ git config user.signingkey ~/.ssh/id_ed25519.pub
$ git config gpg.ssh.allowedSignersFile ~/.config/git/allowed_signers
$ git config commit.gpgsign true
```

- `gpg.format ssh` selects SSH signing.
- `user.signingkey` names the **public** key (or a key in the agent).
- `gpg.ssh.allowedSignersFile` is the list used to verify, one line per person: their email and public key.
- `commit.gpgsign true` signs every commit without needing `-S`.

(Use `--global` to set them for all repositories. The lab sets them for one repository, so that its check can read them.) After setup:

```text
$ git commit -m "feat: add loyalty card"       # signed automatically
$ git log --show-signature -1
$ git log --format='%h %G? %GS' -3
```

`%G?` is a one-letter status: `G` good signature, `B` bad, `N` no signature, `U` good signature but from an untrusted or unknown key, `E` cannot be checked. Tags can be signed too: `git tag -s v1.0`. Note that this lab environment has no `ssh-keygen` or `gpg` available, which is why the task checks the configuration only. On your own machine, create a key with `ssh-keygen -t ed25519`, add the public key to your hosting account as a **signing key** (separate from the authentication key), and your commits show as Verified.

#### Where to enforce signing

Teams that care make the server require it: branch protection can demand **signed commits** on `main`, so an unsigned or unverifiable commit cannot be merged. It is common for open-source projects with release tags, for organisations with compliance duties, and for anything that ships code others will run. For an internal web app, it is often not worth the friction. As with hooks, decide from the risk.

#### Signing and rewriting

A signature covers the exact content, so any rewrite (amend, rebase, cherry-pick, squash on the platform) creates a new commit that must be signed again, and then by the person doing the rewriting. Squash merges done by the platform are signed by the platform's own key. This is one more reason that rebasing other people's commits has a cost on projects that require signatures.

#### Common mistakes

- **Relying on a local hook as the only enforcement.**
- **Forgetting `chmod +x`**, so the hook silently never runs.
- **Checking the working folder instead of the staged files** in `pre-commit`.
- **Slow hooks** that people skip.
- **Forgetting that `core.hooksPath` is per-clone configuration.**
- **Registering the SSH key as an authentication key only**, so commits are signed but show as unverified.
- **Treating "signed" as "trusted".** It proves a key, not a person; the trust comes from who vouches for the key.

**Try it.** Do the signing task, then read `git config --list --local` in your head: those four lines are the whole setup.

#### A worked scenario: the key that almost leaked

Asha's team keeps secrets in a `.env` file that is meant to stay local. On a busy Friday Bob runs `git add .` and almost commits it. Because the team's `hooks/pre-commit` scans staged files with a secret scanner, the commit is refused with a clear message. Bob adds `.env` to `.gitignore`, unstages the file and commits normally.

A month later a new teammate, Priya, clones the repository and forgets to run `make setup`, so she has no hooks. She commits a test key by mistake and pushes. This time the local hook did not save them, but the **required CI check** (the same scanner, run on the pull request) fails the build, and nothing reaches `main`. That is the two-layer idea working as designed: the hook is for speed and politeness, CI is for certainty.

Months later the team starts publishing a library. They require **signed commits and signed tags** on release branches. Each maintainer registers an SSH signing key; releases are tagged with `git tag -s`; users can verify with the project's published allowed-signers file. The same two-layer thinking applies: local setup is easy for the maintainers, and the platform refuses what is not verified.

#### Questions people ask at this point

**Do hooks run on the server when I push?** Only server-side hooks do, and you control them only on a server you administer. Hosted platforms offer checks and rulesets instead.

**Can a hook change the commit?** Yes: `pre-commit` can reformat and `git add` files, and `prepare-commit-msg` can edit the message. Be careful, because surprise edits confuse people.

**Why is my hook not running?** Not executable, no shebang, wrong filename (no extension: `pre-commit`, not `pre-commit.sh`), wrong folder, or `core.hooksPath` pointing elsewhere.

**GPG or SSH signing?** SSH is simpler for most people. GPG has more features (key expiry, revocation, a web of trust) and is still common in older projects.

**Does signing hide anything?** No. It proves origin and integrity, not secrecy.
