## Snapshots on the surface, deltas underneath

The snapshot model is how Git *behaves*. How it *stores* things is a separate, cleverly different layer. New objects are first written one by one as "loose" files in `.git/objects`, each compressed. Periodically (during `git gc`, or when you push or fetch) Git bundles many objects into a single **packfile** and stores similar objects as **deltas**: "this blob is that other blob with these edits." A packfile can shrink a repository by an order of magnitude. The two layers do not conflict. You reason in snapshots; Git reconstructs them from deltas when needed. This is why a repository with ten thousand commits of a large file is far smaller than ten thousand copies of it.

## What the hash really is

For a file, the hash is computed over the header `blob <size>\0` followed by the bytes, so identical content always gives an identical name, in any repository, on any machine. A tree is hashed over its entries (mode, name and child hash), and a commit over its tree, parents, author, committer and message. The result is a **Merkle tree**: each hash summarises everything beneath it. Two consequences matter in practice. First, comparing two directories of a million files is one comparison of two top-level hashes when they match. Second, any change at all, even to whitespace, changes every hash on the path up to the commit.

Git began with SHA-1 and has been moving towards SHA-256 for new repositories, because SHA-1 is no longer collision resistant against a determined attacker. Git's SHA-1 implementation now detects the known attack patterns. For everyday work the distinction is invisible; what matters is that the hash is an integrity check and an address, not a secret and not a signature. Anyone can create a commit with any author name. If authorship must be proven, commits can be **signed** (covered in the teams module).

## The index is more than a list

The staging area is a binary file, `.git/index`. For every tracked path it stores the mode, the blob hash and some file-system metadata (size, modification time). That metadata is the reason `git status` is fast on big repositories: if a file's size and timestamp match the index entry, Git assumes it is unchanged without re-reading it. On very large trees this is the difference between milliseconds and minutes, and why tools such as file-system monitors exist to speed it further. The index also holds extra stages during a merge conflict, where one path can have up to three versions at once (yours, theirs and the common ancestor). You will see this when you resolve conflicts.

## Tracked, untracked, ignored

A file is **tracked** if it is in the index (or the last commit). Everything else is **untracked**, unless a rule in `.gitignore` makes it **ignored**, in which case Git stays quiet about it. The three states drive `git status`. Git tracks **files, not folders**: an empty folder cannot be committed, which is why you sometimes see a placeholder file called `.gitkeep` to make a folder appear. Git also records only a file's executable bit, not other permissions or owners, and it records symbolic links as small files holding the target path.

## Line endings and "why does everything show as changed?"

If one teammate's editor saves files with Windows line endings (CRLF) and another's with Unix ones (LF), Git sees different bytes and reports whole files as modified. The fix is policy, not heroics: a `.gitattributes` file with `* text=auto` lets Git normalise line endings, and `core.autocrlf` handles the same on individual machines. Settle this early in a project. A single commit that normalises everything is far cheaper than a year of noisy diffs.

## What a snapshot model costs

It is not free. Because Git stores whole files, a large binary that changes often (a design file, a compiled library, a video) is stored each time in full, and delta compression helps little on already-compressed formats. Every clone downloads the entire history, so one big file committed and later deleted stays in the repository forever and slows every clone. The usual answers are **Git LFS** (store a pointer in the repository and the large file elsewhere), keeping binaries out of Git, and **partial clones** for big histories. These come up again in the scale lesson.

## Decisions and trade-offs

Snapshots make most operations cheap and history trustworthy, at the price of storing whole files rather than edits: Git leans on compression and packfile deltas to recover the space. Distribution gives you offline work and no single point of failure, but also means every clone holds all history, which is a problem for huge repositories and for secrets. Choosing Git over a centralised tool is mostly a choice to accept more concepts (index, branches, remotes) in exchange for speed and safety of experimentation.

## How it fails

The commonest failures are conceptual: treating a branch as a folder, expecting `git add` to save work, or believing a commit can be edited. Unstaged edits are the only thing Git cannot bring back, so people who skip committing lose work to a stray checkout or reset. Another failure is trusting a hash alone: it proves content, not authorship, so a commit claiming to be from someone is only text unless it is signed.

## In production

Teams standardise a few things: the default branch name, who may push to it, commit message conventions, and a `.gitignore` for build output and secrets. They keep repositories small, store large binaries elsewhere, back up the hosting platform's data, and treat the remote as the shared source of truth while local clones stay disposable.

## Interview angles

- "Is a commit a diff or a snapshot?" Snapshot. Diffs are computed. Mentioning that storage uses delta compression in packfiles, as a separate concern, shows you understand both layers.
- "Why can't you edit a commit?" Its hash covers its content and its parent's hash, so any change creates a different commit, and every descendant would have to be recreated.
- "What happens to the old commits after an amend?" They still exist, unreferenced, until garbage collection removes them, normally after weeks. The reflog still points at them, which is how you recover.
- "What is the staging area for?" Building precise commits from imperfect working folders, and previewing exactly what will be recorded.
