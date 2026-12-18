### What this is about
Under its commands, Git is a store of four object types, each named by the hash of its content, plus small named pointers called references. You compute a hash yourself, read a commit, and then build a commit with no `commit` command.

### What you need to know
- A blob's hash is SHA-1 of `blob <byte count>`, a zero byte, then the content.
- `git cat-file -p <object>` prints an object; `-t` prints its type.
- A commit lists `tree`, zero or more `parent` lines, `author`, `committer` and the message.
- A branch is a file holding a commit hash. `git update-ref` changes one.
- Plumbing for a commit: `hash-object -w`, `update-index --add --cacheinfo`, `write-tree`, `commit-tree`, `update-ref`.

### What you'll do
Run the cells to look at the objects in a small history. Then do the tasks: compute a blob hash in Python, parse a commit, and build a commit by hand.

## Task 1
Write `blob_hash(text)`. Return the 40-character hash that Git gives a file with that content, **without running Git**. Remember that the length in the header is in bytes.

## Task 2
Write `describe_commit(repo, rev)`. Return a dictionary with `tree` (the tree hash), `parents` (a list of parent hashes, empty for the first commit) and `message` (the stripped message), using `git cat-file -p`.

## Task 3
Write `build_commit(repo, name, text, message)`. Create a commit on the current branch that contains one file `name` with `text`, **using only plumbing commands**: no `git add`, no `git commit`. The commit's parent must be the current commit.
