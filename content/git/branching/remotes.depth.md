## Fetch and the refspec

When you fetch, Git follows a **refspec**: a rule saying which remote references to copy and where to put them. The default refspec set when you clone is `+refs/heads/*:refs/remotes/origin/*`, meaning "take every branch from the remote and store it as a remote-tracking branch under `refs/remotes/origin/`". The leading `+` allows non-fast-forward updates of the tracking branch, so that if someone force-pushed, your bookmark simply moves. Understanding refspecs is the key to unusual setups: fetching pull requests (`+refs/pull/*/head:refs/remotes/origin/pr/*`), mirroring and fork workflows. You can see yours with `git config --get-all remote.origin.fetch`.

## What push actually sends

A push is a negotiation. Your Git asks the server which refs it has, works out which of your commits it lacks, and sends them as a **packfile** containing only the missing objects (compressed, with deltas). Then it asks the server to move a ref. The server accepts if the move is a fast-forward (the new commit descends from the old tip) or if the push is forced. This is why pushes are fast even for large histories: only new objects travel. Server side rules can add more checks: protected branches, required reviews, signed commits and size limits, run by hooks or by the hosting platform.

## Upstream configuration

`git push -u` writes `branch.<name>.remote` and `branch.<name>.merge`. With `push.default` set to `simple` (the default for modern Git), `git push` with no arguments pushes the current branch to the same-named branch on its upstream, and refuses if the names differ. `push.autoSetupRemote true` sets the upstream automatically on the first push, saving the `-u`. `branch.<name>.rebase` can make `pull` rebase for one branch. These settings are why two people with the same commands can see different behaviour: look at the configuration first.

## Fork and upstream workflows

On public projects you usually cannot push to the main repository. You **fork** it on the hosting platform (your own server-side copy), clone **your fork** as `origin`, and add the original as a second remote, conventionally called `upstream`:

```text
git remote add upstream https://github.com/original/project.git
git fetch upstream
git switch main && git merge --ff-only upstream/main
```

You push branches to your fork and open pull requests from there. Keeping a fork's `main` equal to `upstream/main` with `--ff-only` is the clean way to stay in sync.

## Shallow and partial clones

A clone normally downloads the whole history. For large repositories you can ask for less. `git clone --depth 1` makes a **shallow** clone with only the latest commit, which is ideal for continuous integration builds that only need the files. `--filter=blob:none` makes a **partial clone** that fetches the history but downloads file contents only when needed, and `--sparse` limits which folders appear in the working folder. These are central to working in monorepos and are covered in the scale lesson. A shallow clone cannot show full history and some operations (such as merging old branches) behave differently.

## Security considerations

A clone downloads code, hooks are **not** copied (they live in `.git/hooks`, which is local), but a repository can still contain scripts that you will run, configuration that a tool will read and submodules that point elsewhere. Treat unknown repositories like unknown downloads. Credentials should live in a credential helper or SSH agent, never in the remote URL (a token inside a URL is stored in plain text in `.git/config` and appears in logs). Signed commits and signed tags let you verify authorship; the teams module covers them.

## Decisions and trade-offs

Fetch is safe and informative; pull combines fetch with an integration step that can surprise you. Rebase on pull gives a tidy history while merge preserves what happened. Several remotes (origin and upstream for forks) give flexibility at the price of more things to keep in sync.

## How it fails

Pushes are rejected when the remote moved, and the wrong reflex is a force push that destroys teammates' commits. A branch tracking the wrong upstream, credentials that expire, and pushing to the wrong remote are everyday failures. Remote-tracking branches are also stale until you fetch.

## In production

Teams protect shared branches against force pushes, use `--force-with-lease` for their own branches, authenticate with SSH keys or credential helpers, and fetch on a schedule or on opening a branch. Forked workflows add an `upstream` remote and keep the fork's main updated.

## Interview angles

- "What is the difference between `git fetch` and `git pull`?" Fetch only updates remote-tracking branches; pull then integrates them into your branch by merge or rebase.
- "Why was my push rejected, and what do you do?" The remote has commits you lack; fetch, integrate by merge or rebase, run tests, push again. Do not force push to shared branches.
- "What is `origin/main`?" A remote-tracking branch: a local, read-only record of where `main` was on `origin` at your last fetch.
- "Is the remote the 'real' repository?" Technically no: every clone is complete. By convention one shared copy is the source of truth.
- "When would you use `--force-with-lease`?" After rewriting your own branch's history, to avoid overwriting commits pushed by someone else in the meantime.
