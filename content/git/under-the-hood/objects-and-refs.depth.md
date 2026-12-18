## Loose objects, packfiles and deltas

A newly created object is stored **loose**: a zlib-compressed file at `.git/objects/xx/yyyy...`, where the header `<type> <size>\0` precedes the content inside the compressed stream. Loose objects are simple but wasteful in bulk, so Git periodically packs them. `git gc` (and `git repack`, and a push or fetch) writes a **packfile**, a single file with an index that maps hashes to offsets, in which objects are stored either whole or as **deltas** against another similar object. A delta is a recipe: copy these bytes from the base, insert these new ones. Git chooses delta bases heuristically, preferring objects with similar names and sizes, and may chain deltas several levels deep, capped by `pack.depth`. The effect is dramatic: a repository whose files each have hundreds of revisions can be a small fraction of the size of the sum of its snapshots. Because deltas are an on-disk detail, nothing about the snapshot model changes.

## Garbage collection and reachability

`git gc` removes objects that are **unreachable**: not referenced by any branch, tag, remote-tracking branch, stash, reflog entry or other reachable object. It leaves recent unreachable objects alone, by default for two weeks (`gc.pruneExpire`), because a concurrent command may be about to reference them. This is also why `git fsck --lost-found` can resurrect lost commits for a while. The reachability walk is the heart of many operations: `git rev-list --objects --all` lists everything reachable, which is what a clone transfers and what hosting platforms measure when they compute repository size.

## Commit graph, bitmaps and performance

Walking history one commit at a time is slow on large repositories, because each commit is a separate object to decompress and parse. Git therefore maintains optional accelerators: the **commit-graph** file, which stores commit metadata (parents, generation numbers, dates) in a compact form so that `git log`, `merge-base` and reachability queries avoid reading objects, and **reachability bitmaps**, which precompute which objects each commit reaches so that clones and fetches avoid a full walk. `git commit-graph write` and `git config fetch.writeCommitGraph true` enable them. Generation numbers make "is A an ancestor of B" answerable without walking all the way back. These are part of how Git keeps working on repositories with millions of commits.

## Object formats in detail

A tree entry is `<mode> <name>\0<20-byte binary hash>`, sorted by name with directory names compared as if they ended in a slash. The mode `100644` is a file, `100755` an executable file, `120000` a symbolic link, `040000` a tree and `160000` a **gitlink**, which is how a submodule appears in a tree: a pointer to a commit in another repository. A commit's header can also contain extra fields such as `gpgsig` (a signature over the commit), `encoding`, and `mergetag`. An annotated tag object has `object`, `type`, `tag` and `tagger` fields followed by its message. Knowing the exact formats is rarely necessary, but it explains why hashes change when seemingly minor metadata does, such as the committer timestamp.

## References, symbolic refs and namespaces

A reference is a file under `.git/refs/` or a line in `.git/packed-refs`. Git also has **pseudo-references** in `.git/` itself: `HEAD`, `ORIG_HEAD` (the previous tip before a risky operation), `MERGE_HEAD` (what is being merged), `CHERRY_PICK_HEAD` and `FETCH_HEAD` (what the last fetch retrieved). `git update-ref` changes references safely, with an optional old-value check, which is how server software implements atomic pushes. A newer **reftable** backend stores references in a binary, indexed format that handles hundreds of thousands of refs and atomic multi-ref updates far better than loose files, and is gradually becoming available. Hosting platforms also use reference namespaces, such as `refs/pull/<n>/head` for pull requests, to store extra data in the same repository.

## SHA-1, SHA-256 and signing

SHA-1 collisions have been demonstrated in practice, so Git hardened its SHA-1 implementation to detect and reject the known collision-generating block patterns, and added an experimental SHA-256 object format selectable at `git init --object-format=sha256`. A repository chooses its format at creation, and the two cannot be mixed freely, so interoperability depends on tooling support. Independently, **signing** protects authorship rather than integrity: `git commit -S` and `git tag -s` attach a GPG, SSH or X.509 signature that proves a particular key signed the content. The hash alone proves only that the content is what it claims to be, not who produced it.

## Decisions and trade-offs

Content addressing gives deduplication, integrity and cheap snapshots, but makes history immutable: any change means new objects. Loose objects are simple, packfiles are compact and slower to write. SHA-1 is established while SHA-256 is safer but has limited tooling support.

## How it fails

Corruption shows as missing or mismatched objects, usually from interrupted writes, bad storage or manual edits inside `.git`; `git fsck` finds it. Hand-editing refs can strand commits. Very large objects and many loose files slow things down until `gc` packs them.

## In production

Servers keep repositories packed, with bitmaps and a commit-graph, run regular maintenance, and back up the whole object store. Engineers rarely touch objects directly, but plumbing commands appear in scripts, hooks and tooling that need exact, stable answers.

## Interview angles

- "What are Git's four object types?" Blob (file content), tree (directory), commit (snapshot plus metadata and parents), tag (annotated pointer).
- "How does Git avoid storing the same file twice?" Content addressing: identical bytes give the same hash, so one blob is referenced from many trees.
- "What is a branch, internally?" A file containing a commit hash. Committing writes the new commit and updates the file.
- "Lightweight versus annotated tags?" Lightweight is a plain reference to a commit; annotated is a tag object with tagger, date and message and can be signed.
- "Why can't you change a commit?" Its hash is computed from its content, including its parent and tree. Any change yields a different object.
- "How does Git detect a rename if it stores none?" It compares trees and infers renames from identical or similar content at the time you ask.
