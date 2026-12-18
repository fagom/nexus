## 1
### Size: download less

Git was designed to keep **all** history on every machine. For most projects that is wonderful: fast operations, full offline work. For a very large repository (many years of history, a huge number of files, big binary assets) it becomes a cost. A fresh clone can take many minutes and gigabytes, `git status` becomes slow because Git must check thousands of files, and a CI job that only needs to build the latest commit pays for years of history it will never read. There are three separate levers, and it helps to keep them apart, because they cut different things. The diagram's first idea is the big repository on the left and the small checkout you actually need on the right.

#### Lever 1: shallow clones (less history)

```text
$ git clone --depth 2 file:///path/to/big ../shallow
$ cd ../shallow
$ git log --oneline
d86a8cd c4
7e53c5d c3
$ git rev-parse --is-shallow-repository
true
```

`--depth N` fetches only the newest N commits of each branch. It is the right tool for **CI jobs and one-off builds** that only need the current files, often cutting clone time from minutes to seconds. The costs: you cannot see older history, `git log`, `blame` and `bisect` stop at the boundary, and some operations (pushes from a shallow clone, merges that need an older common ancestor) can fail. `git fetch --unshallow` converts it back to full, and `git fetch --deepen=50` adds more history. (Two practical notes from the lab: Git ignores `--depth` for plain local paths, so the lab uses a `file://` URL; and `--depth 1` is the usual CI choice.)

#### Lever 2: partial clones (less data, same history)

```text
$ git clone --filter=blob:none <url>
```

A **partial clone** downloads the full commit and tree history but **not the file contents (blobs)** until you need them. When you check out a branch, Git fetches just the blobs for that checkout, on demand, from the server (called the *promisor remote*). You keep the whole history for `log` and `blame` at a fraction of the size, but some operations (like `blame` on a file you have never opened, or `git log -p` over old history) trigger downloads and need network access. `--filter=tree:0` goes further and omits trees too, which suits CI that reads one commit. Hosting platforms support this widely. It is generally better than shallow clones for developers; shallow is simpler for throwaway CI.

#### Lever 3: sparse checkout (fewer files in the folder)

Even with the data local, you may not want 40,000 files in your editor and file watcher when you work only in `services/web`:

```text
$ git sparse-checkout set d0
$ ls -R .
.:
d0

./d0:
f2.txt
f4.txt
```

`git sparse-checkout set <folder>` tells Git to materialise only the listed directories (in the default **cone mode**, whole directory trees plus the files directly in the root). The other folders disappear from disk but stay in the repository, so a later `git sparse-checkout add other-folder` or `disable` brings them back. Switching branches respects the pattern. This is the lab's harder task, and it is what makes a giant monorepo tolerable day to day. Combine it with a partial clone and you download only the blobs you display: `git clone --filter=blob:none --sparse <url>` then `git sparse-checkout set services/web`.

#### Other things that help on big repositories

- **`git maintenance start`** schedules background tasks: prefetch, commit-graph updates, loose-object packing, so foreground commands stay fast.
- **The commit-graph** and **multi-pack index** speed up history walks.
- **`core.fsmonitor`** (with the built-in file-system monitor) and **`core.untrackedCache`** make `git status` avoid scanning every file.
- **Scalar** (shipped with Git) bundles these settings: `scalar clone <url>` configures a partial, sparse, maintained clone.
- **Keep big binaries out.** Large files in history make every clone heavier. Use **Git LFS** (pointers in Git, content on a separate server) or an artifact store. `git count-objects -vH` reports how big the repository is.

**Try it.** Do the shallow-clone task. Afterwards compare `git rev-list --count HEAD` in the original and the clone.

## 2
### Secrets: revoke first, then rewrite

It happens to everyone eventually. Someone commits a password, an API key, a private key or a cloud token, and pushes. The first instinct is "delete the file and commit again". That does not help, and understanding why is the heart of this lesson.

Git is a history of snapshots. Deleting the file creates a **new** commit without it, but the old commit, with the secret in it, is still in the history, and anyone can read it with `git show` or `git log -p`:

```text
$ git log -S hunter2 --oneline
83e2f22 add config
$ git grep hunter2 HEAD~1
HEAD~1:config.txt:password=hunter2
```

(The first command is the pickaxe from the bisect lesson, finding the commit that added the text.) So the secret is still there. Worse, once it has been **pushed to a shared server**, you must assume that someone or something has already copied it: another developer's clone, a CI log, a fork, a mirror, a bot that scans public repositories within seconds of a push. Automated scrapers watch for fresh keys. You cannot recall the data.

#### The order matters

1. **Revoke or rotate the secret first.** Log in to the provider and disable the key, change the password, issue a new credential. This is the only step that actually removes the danger, and it takes minutes. Do it before anything else, and before the history clean-up, which takes longer.
2. **Check for misuse.** Review the provider's audit logs for activity with that credential.
3. **Remove it from history** (below), if the repository is private or you want to be tidy, or the secret is not something rotatable (a customer's personal data, say).
4. **Prevent a repeat:** ignore the file, add secret scanning, and put the real values in a secrets manager or environment.

If the repository is public and the key was live, treat the rewrite as housekeeping, not as the fix. The fix was step 1.

#### Rewriting history to remove a file

The preferred tool is **`git filter-repo`**, a separate, fast and safe replacement for the old built-in command:

```text
$ git filter-repo --invert-paths --path config.txt
```

It removes `config.txt` from every commit on every branch. (It is not installed in the lab sandbox, and installing software is outside what the lab can do, so the lab uses the built-in `filter-branch`, which Git itself warns against.) Here is what the real command printed:

```text
$ git filter-branch -f --index-filter 'git rm --cached --ignore-unmatch -q config.txt' -- --all
WARNING: git-filter-branch has a glut of gotchas generating mangled history
	 rewrites.  Hit Ctrl-C before proceeding to abort, then use an
	 alternative filtering tool such as 'git filter-repo'
...
Rewrite 44b9ae38a303b35f2937547adbf4124a872cc1b6 (1/3)
Rewrite 83e2f22347f6e9339750164e4ea4fdda4699f125 (2/3)
Rewrite 7a1f20b67cbf97389fd9b7243f24f0dd815e2cfa (3/3)
Ref 'refs/heads/main' was rewritten
```

`--index-filter` runs a command against the index of each commit without checking files out (fast). `git rm --cached --ignore-unmatch` removes the path from each commit's snapshot, and `--ignore-unmatch` stops it complaining about commits that never had the file. `-- --all` applies it to every branch and tag. Afterwards the history has the same commit messages, in the same order, but **every commit has a new hash**:

```text
$ git log --oneline
0657b5d more
808632c add config
44b9ae3 start
```

Notice that `add config` still exists, with a new hash, but no longer contains `config.txt`. If the commit contained only the secret it would be empty; filter-repo drops empty commits, filter-branch keeps them unless asked. Other tools: **BFG Repo-Cleaner** (simple, fast, for removing files or replacing text) and `git filter-repo --replace-text` to scrub a string from within files while keeping the files.

#### The leftovers: why it is not finished

After the rewrite the secret is *still* findable in your repository. The real output shows it:

```text
$ git log -S hunter2 --oneline --all
83e2f22 add config
```

The old commit `83e2f22` is still reachable, through the **backup** that `filter-branch` leaves under `refs/original/`, and through the **reflog** (`HEAD@{1}: commit: more` was the pre-rewrite tip). So a proper clean-up has more steps, and the lab's task is to do them all:

1. **Delete the backup refs:** `git for-each-ref refs/original` lists them; `git update-ref -d <ref>` removes each.
2. **Expire the reflogs:** `git reflog expire --expire=now --all`.
3. **Prune unreachable objects:** `git gc --prune=now`.

Only after that does the old commit disappear: `git cat-file -t <old hash>` reports it cannot find it. (`git filter-repo` does these steps for you, one reason to prefer it.)

#### The remote and the other copies

Rewriting your local repository fixes only your copy. To fix the shared one:

1. **Force-push** all rewritten branches and tags (`git push --force --all` and `--tags`), with the team warned, since everyone's history now differs.
2. **Everyone re-clones**, or carefully resets, because their old clones still hold the secret and will happily push it back.
3. **Hosting platforms keep extra copies:** pull request refs (`refs/pull/*`), forks, cached views and commit URLs reachable by hash. Contact the platform's support to purge cached objects and run garbage collection on the server, and delete or recreate affected forks. Some platforms provide a documented procedure for sensitive-data removal.

This is a lot of work, which is exactly why rotation comes first and prevention matters.

**Try it.** In the lab's second task, scrub `config.txt`. The check searches `git log --all -p` for the password, which proves that the backups are gone, and asks whether the old commit still exists.

## 3
### Leftovers: rewriting is never complete

The last diagram idea is the honest one: **you can make a secret hard to find, never impossible to have been found**. A realistic security mindset treats a leaked credential as compromised for good, and uses history clean-up to reduce exposure and tidy the project, not to undo the leak.

#### Prevention beats cure

Most of the effort is cheaper before the commit:

- **`.gitignore` the files that hold secrets** (`.env`, `*.pem`, `credentials.json`) from day one, and commit an `.env.example` with fake values so people know what to create.
- **A pre-commit secret scanner** (gitleaks, detect-secrets, trufflehog) refuses the commit locally; the hooks lesson showed where it lives.
- **The same scanner in CI** on every pull request, because local hooks can be skipped.
- **Platform secret scanning and push protection:** hosts can scan pushes for known token formats and reject them, and alert the issuer of the token so that it is revoked automatically. Turn it on.
- **Keep secrets out of the repository altogether.** Use environment variables, a secrets manager, or encrypted files with keys held elsewhere. Short-lived credentials (obtained at runtime through the cloud provider's identity system) are better than long-lived keys that can leak.
- **Least privilege.** A leaked key that can only read one bucket is a smaller incident than one that can do everything.

#### Other things that bloat or endanger a repository

Secrets are the dramatic case, but the same history-rewriting machinery handles a few others:

- **A large file committed by mistake** (a database dump, a video). It makes every clone heavier forever, even after deletion. `git filter-repo --strip-blobs-bigger-than 10M` removes big blobs, and `git rev-list --objects --all | git cat-file --batch-check` helps find them.
- **Personal data** that must be removed for legal reasons.
- **Accidental commits to the wrong repository**, including company code in a public one.
- **Changing authorship** (a wrong email), via mailmap or filter-repo.

Each of these has the same shape: rewrite history, clean the leftovers, force-push, coordinate re-clones, and ask the host to purge caches.

#### Large files the right way

For assets that belong with the code but are big (design files, models, test data), **Git LFS** stores small pointer files in Git and the content on a separate store, downloaded on demand. Alternatives: keep binaries in an artifact registry or object storage with a manifest in Git, or in a separate repository referenced as a submodule. Whichever you choose, decide **before** the first big commit, because removing it later means rewriting history.

#### Cleaning up locally without rewriting

`git gc` packs objects and removes unreachable ones after their grace periods, and `git maintenance` schedules it. `git clean -fdx` removes untracked files (carefully: `-n` first). Neither removes anything reachable from history. A repository is as large as the **sum of everything ever committed** that is still reachable, which is why history size is a design decision.

#### A calm checklist for "I committed a secret"

1. **Do not panic, and do not just delete the file.**
2. **Revoke or rotate** the secret at its source. Confirm the new one works.
3. Review **audit logs** for misuse and note the exposure window.
4. If you want history clean: **make a fresh clone** or a backup, run `git filter-repo`, check the result, and clean backups, reflog and objects.
5. **Force-push**, tell the team, have them **re-clone**, and ask the host to purge caches and PR refs.
6. Add **prevention**: ignore rule, scanner, push protection.
7. Write a short note about what happened, because the incident reveals what was missing.

#### Common mistakes

- **Deleting the file and calling it done.**
- **Cleaning history before rotating the key.**
- **Forgetting `refs/original`, reflog and gc**, leaving the secret findable locally.
- **Forgetting that teammates' clones still hold it** and will push it back.
- **Rewriting a shared repository without telling anyone.**
- **Using `--depth 1` for developers**, who then cannot see history; use partial clones for them.
- **Committing large binaries** with no plan for them.

**Try it.** After the third task, run `git ls-tree -r --name-only HEAD` and confirm that the other folders are still in the repository even though they are not on disk.

#### A worked scenario: the Friday key

On a Friday evening Priya pushes a branch and, a few minutes later, a message arrives from the platform: push protection had not been enabled, but its scanner has flagged a cloud access key in `deploy.sh`. She reads it twice, and does the right thing in the right order.

1. She logs in to the cloud console and **deactivates the key** and creates a new one, which she stores in the team's secrets manager. Ten minutes in, the danger is over.
2. She checks the provider's access logs: nothing used the key from an unknown address. She notes the exposure window (fourteen minutes) in the incident note.
3. Because the repository is private and the branch had not been merged, she decides a rewrite is worthwhile for tidiness. She makes a backup copy, runs `git filter-repo --invert-paths --path deploy.sh`, restores the clean script that reads the key from the environment, force-pushes the branch, and asks the one teammate who fetched it to delete their local branch.
4. The next Monday the team enables **push protection** and adds a secret scanner to `pre-commit` and CI, and moves deploy keys to short-lived credentials.

Total cost of the incident: an hour of Priya's time. Had she cleaned history first and rotated last, there would have been a much longer window in which the key was both alive and exposed.

#### Questions people ask at this point

**Is `git commit --amend` enough if I have not pushed?** If the secret was only in the last, unpushed commit, yes: remove it and amend. Then clear the reflog and gc if you want it gone locally.

**Can I just add the file to `.gitignore`?** That stops future commits of an untracked file; it does not remove a file already tracked or in history. Use `git rm --cached` plus the history clean-up.

**What is the difference between filter-branch and filter-repo?** filter-repo is much faster, safer and cleans leftovers; filter-branch is slow, error-prone and officially discouraged.

**Does making the repository private help?** It reduces new exposure but does not recall copies. Rotate anyway.

**How can I check whether a secret is in my history?** Run a scanner over the whole history (`gitleaks detect`, `trufflehog git file://.`), not only the latest commit.
