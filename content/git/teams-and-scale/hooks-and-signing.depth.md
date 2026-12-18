## How Git runs hooks

Before and after many operations Git looks for an executable with the hook's name in `core.hooksPath` if set, or `$GIT_DIR/hooks` otherwise. It runs it with the working directory set to the top of the working tree (the repository root for a bare repository), passes arguments as documented per hook (`commit-msg` gets the message file, `pre-push` gets the remote name and URL and receives the refs being pushed on standard input), and interprets the exit code: for the blocking hooks, non-zero aborts the operation. Environment variables such as `GIT_DIR`, `GIT_INDEX_FILE` and `GIT_AUTHOR_NAME` are set for the hook. A subtlety: during `git commit -a` or `--only`, Git uses a temporary index, so a `pre-commit` hook should read `GIT_INDEX_FILE` indirectly through Git commands rather than assuming `.git/index`. Sample hooks are created with `.sample` suffixes by `git init`; removing the suffix enables them.

## Checking only what changed

A responsible `pre-commit` hook works on the **staged versions** of files, not the working copies, because a developer may have unstaged edits to the same file. The reliable method is to read content from the index (`git show :path`) or to stash unstaged changes around the check (`git stash --keep-index`, which hook managers do for you). It also limits work to changed files, since running a linter on the whole repository does not scale. When formatters rewrite files, the hook must re-stage them, or fail with a message asking the developer to review the result.

## Server-side enforcement

On a Git server you administer, `pre-receive` runs once per push with the list of refs being updated, can inspect every new commit, and can reject the whole push. `update` runs once per ref, and `post-receive` triggers deployment or notifications. Hosted platforms replace these with settings: protected branches, required status checks, push rules (blocking secrets, large files, unsigned commits, or commit message patterns) and rulesets applied at organisation level. The common architecture is therefore: lightweight local hooks for fast feedback, required CI for correctness, and platform rules for policy that must never be bypassed.

## Hook managers and reproducibility

A framework such as `pre-commit` pins each tool to a version in a config file, runs them in isolated environments, passes only the staged filenames, and provides `pre-commit run --all-files` so CI runs the identical checks. This avoids "works on my machine" differences in linter versions. Trade-offs: the first run installs environments (slow), and a misconfigured hook can block everyone, so changes to the config should be reviewed like any other code. Hooks also interact with tools that create commits automatically (merge, rebase, cherry-pick, bots): `--no-verify` is often needed for automation, and some hooks should detect rebases to avoid pointless work.

## Signing formats and verification

GPG signatures embed the signature in a `gpgsig` header of the commit object, and verification calls `gpg --verify` against a keyring. SSH signing, added in Git 2.34, uses `ssh-keygen -Y sign` and `-Y verify`, and checks the signer against an `allowed_signers` file (lines of principals, options and public keys, with optional validity windows and namespaces). X.509 signing uses certificates through `gpgsm` and fits organisations with a certificate authority. Newer, keyless approaches (Sigstore's gitsign) sign with short-lived certificates obtained through an identity provider and log them in a transparency log, which removes long-lived key management at the cost of depending on online services. Whatever the format, a verifier needs a trust anchor: a key registered to an account, an allowed-signers file kept under review, or a certificate authority.

## Limits of commit signing

Signing a commit proves the key holder created or approved that exact commit. It does not make the content safe, does not say anything about the committer's intent or competence, and cannot defend against a stolen key; revocation and short key lifetimes matter. It also does not cover the whole supply chain: build systems, dependency updates and release artifacts need their own provenance (signed tags, reproducible builds, attestations such as SLSA provenance). Note also that the "Verified" label on a platform means the platform recognises the key, and squash or web-UI commits are signed by the platform itself, which is a different statement from "signed by the author".

## Decisions and trade-offs

Local hooks give instant feedback but can be skipped and do not travel with a clone; server-side checks are authoritative but slower to learn from. Signing adds provenance at the cost of key management. Each extra check must be fast enough that nobody is tempted to bypass it.

## How it fails

Hooks fail silently when not executable or misnamed, block people with slow checks, inspect the working folder instead of the staged content, and are skipped with `--no-verify`. Signing fails when the key is not registered as a signing key, expires, or is lost.

## In production

The usual setup is a hook manager for fast local checks, the same checks required in CI, platform rules for policy (no secrets, signed commits on release branches), and a documented key practice, with short-lived credentials where possible.

## Interview angles

- "What is a Git hook and how do you share them?" An executable run at a fixed point; hooks are not versioned, so keep them in a tracked folder and set `core.hooksPath`, or use a hook manager.
- "Can hooks enforce policy?" Not alone: `--no-verify` skips local hooks, so enforce with server-side hooks or required CI checks.
- "Where do you put slow checks?" `pre-push` or CI, not `pre-commit`.
- "What does a signed commit prove?" That a holder of a specific key created the exact commit content, and that it has not been altered; identity depends on how the key is trusted.
- "How would you set up SSH signing?" `gpg.format ssh`, `user.signingkey`, `commit.gpgsign true`, an allowed-signers file for verification, and register the key as a signing key on the host.
