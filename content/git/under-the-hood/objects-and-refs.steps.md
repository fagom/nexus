## 1
### Objects: four kinds, each named by its hash

Git looks complicated from the outside, with dozens of commands and options. Underneath, it is surprisingly simple: **a key-value store**, plus a handful of small named pointers. Once you see that, most of Git's behaviour stops being mysterious and starts being predictable.

Think of a warehouse where every item is stored in a box labelled with a fingerprint of its own contents. You cannot choose the label; it is calculated from what is inside. If you put the same item in twice, it goes into the same box. If you change one letter of the item, it gets a different label. The boxes never change once sealed. That warehouse is the `.git/objects` folder, and the labels are hashes.

There are exactly **four kinds** of object. The diagram's first three nodes are the first three:

1. **Blob.** The raw bytes of one file. Nothing else: no name, no folder, no date. Two files with identical content, anywhere in the project, are one blob.
2. **Tree.** A folder. It is a list of entries, each with a mode (file or executable or folder), a name, and the hash of a blob (a file) or another tree (a subfolder).
3. **Commit.** A snapshot with a story: it names **one tree** (the whole project at that moment), its **parent** commits, who wrote it, who recorded it, when, and the message.
4. **Annotated tag.** A named, optionally signed pointer to another object (usually a commit), with a tagger, date and message.

You can ask Git what any hash is:

```text
$ git cat-file -t HEAD
commit
$ git cat-file -t HEAD^{tree}
tree
$ git cat-file -t HEAD:menu.txt
blob
```

`cat-file -t` prints the **type** of an object and `cat-file -p` pretty-prints its **content**. The strange-looking names are ways of saying which object: `HEAD` is the latest commit, `HEAD^{tree}` the tree that commit names, and `HEAD:menu.txt` the blob for that path inside the commit's tree.

#### Reading a commit

```text
$ git cat-file -p HEAD
tree 0352b5ac974c05bc904f570d285c92f3894f54d2
parent bab1c780d8946961ad707d3d3b9425d6b74d4c83
author Asha Rao <asha@example.com> 1700000360 +0000
committer Asha Rao <asha@example.com> 1700000360 +0000

add dosa
```

Read each line. `tree` is the snapshot. `parent` points back at the previous commit, and a merge commit would have two `parent` lines, while the very first commit has none. `author` and `committer` give a name, an email, a timestamp in seconds since 1970 and a timezone. After a blank line comes the message. That is the **entire** commit: about five lines of text. Everything you think of as "the commit's changes" is computed from comparing its tree with its parent's tree.

#### Reading a tree

```text
$ git cat-file -p HEAD^{tree}
100644 blob 1ff9595d702f8465e1ff6468d2ed1506e8a3027f	menu.txt
```

A tree entry has a mode (`100644` is an ordinary file, `100755` an executable, `040000` a subfolder, `120000` a symbolic link), a type, the hash and the name. Names live in the **tree**, not in the blob. That is why renaming a file costs almost nothing: the blob stays the same, and only the tree entry changes.

```text
$ git cat-file -s HEAD:menu.txt
9
$ git cat-file -p HEAD:menu.txt
tea
dosa
```

The blob is exactly the nine bytes of `tea\ndosa\n`, and nothing more.

#### The shape of a repository

A commit points to a tree, and a tree points to blobs and other trees. A commit also points to its parents. Together:

```text
commit 4405237 ──► tree 0352b5a ──► blob 1ff9595  (menu.txt)
   │
   └── parent ──► commit bab1c78 ──► tree ... ──► blob a01ebc3  (menu.txt, older)
```

Every arrow is a hash. Nothing in this graph can change without changing the hashes above it, which is why a commit's hash secures the whole history behind it.

#### Where the objects live

Each object is stored in `.git/objects/` in a file named after the hash: the first two characters give a folder, the remaining 38 the file name. (`1ff9595d...` becomes `.git/objects/1f/f9595d...`.) Each file is the compressed object. Git can also gather many objects into a single **packfile** and store similar ones as differences, which is how a repository stays small. You never need to touch these files yourself. `git count-objects -v` reports how many loose objects there are and how many are packed.

**Try it.** In the lab's first cell, print the types of `HEAD`, its tree and a file. Then read the commit with `cat-file -p` and find the parent hash in the log.

## 2
### Hashing: the name is computed from the content

You have seen 40-character hashes everywhere. Where do they come from? They are computed, not assigned, and understanding the computation shows why Git can promise that identical content is stored once and that history cannot be quietly changed.

The second diagram idea is the **hashing step**. For a file, Git builds a small header, then the bytes, and feeds both to the SHA-1 hash function:

```text
hash = SHA-1( "blob " + <number of bytes> + NUL + <the bytes> )
```

Here `NUL` is a zero byte. For a file containing exactly `tea\n` (4 bytes) the input is `blob 4`, a zero byte and `tea\n`. You can check Git's answer against any independent SHA-1 tool:

```text
$ echo "tea" | git hash-object --stdin
a01ebc374d00a6e64f55100ae31cf6aef8858f10
```

That is the lab's first task: compute the same hash in a few lines of Python with `hashlib`, no Git involved. When your answer matches Git's for several texts, including an empty file and one with an accented letter (which is more than one byte in UTF-8, so the **byte** count matters, not the character count), you have understood the whole mechanism.

Trees and commits are hashed the same way, with their own header (`tree` or `commit`) and their own text as the body. A tree's body lists its entries including the child hashes, and a commit's body is the five-line text you just read, including the tree and parent hashes. That chaining is what makes the structure a **Merkle tree**: each hash summarises everything beneath it.

#### What this buys you

- **Deduplication.** Two identical files produce the same hash, so they are stored once. If a file is unchanged between two commits, both trees point at the same blob, which is why snapshots are cheap.
- **Integrity.** If a stored object is corrupted, its content no longer matches its name, and Git detects it (`git fsck` checks everything).
- **A short name for a state.** A commit hash identifies the exact content *and* the entire history behind it. Two people who have the same hash have the same project.
- **Immutability.** To change an object you must create a different one with a different name. Old ones are untouched. This is why Git can be so aggressive about caching and why a reflog can find a lost commit.
- **Distributed trust.** You can fetch objects from an untrusted server and verify each by recomputing its hash against the name you asked for.

#### Writing an object by hand

You can add an object to the store yourself, which shows there is no magic:

```text
$ echo "hello" | git hash-object -w --stdin
ce013625030ba8dba906f756967f9e9ca394464a
$ git cat-file -p ce013625030ba8dba906f756967f9e9ca394464a
hello
```

`-w` means "write it into the object database". Nothing else changed: no branch, no commit, no index entry. The blob simply exists, an unreferenced object that a later `git gc` would clean up if nothing ever pointed at it.

#### About SHA-1 and SHA-256

Git has used SHA-1, which is no longer considered collision resistant against a determined attacker. Git's SHA-1 implementation includes detection of the known attack patterns, and Git supports a SHA-256 mode for new repositories, though hosting support is still catching up. For everyday work the difference does not matter. What matters is the property that the same content gives the same name.

**Try it.** After you solve the first task, try `blob_hash("hello\n")` and compare it with the hash printed above. They are the same, which proves Git's blob hash is nothing more than the formula.

## 3
### References: names for hashes

Hashes are exact but unfriendly. Nobody wants to type `4405237e6b83a5c1761f0a502ede925955291383`. The last diagram node is the **reference**, a human-friendly name that points at a hash. There are only a few kinds, and all are small files.

#### Branches are files

```text
$ cat .git/HEAD
ref: refs/heads/main
$ cat .git/refs/heads/main
4405237e6b83a5c1761f0a502ede925955291383
```

The branch `main` is a text file, `.git/refs/heads/main`, containing one commit hash. When you commit, Git writes the new commit object, then updates this one file to the new hash. That is the whole mechanism behind "a branch is a movable label". `git show-ref` lists all references with the hash each points at:

```text
$ git show-ref
4405237e6b83a5c1761f0a502ede925955291383 refs/heads/main
```

(Git sometimes packs many references into one file, `.git/packed-refs`, for speed, but they behave the same.)

The folders under `.git/refs/` name the kinds:

| Folder | Holds |
|---|---|
| `refs/heads/` | local branches |
| `refs/tags/` | tags |
| `refs/remotes/origin/` | remote-tracking branches |
| `refs/stash` | the newest stash |

#### HEAD is a reference to a reference

`HEAD` is special. Its file holds not a hash but the **name of another reference**: `ref: refs/heads/main`. That indirection is how Git knows which branch to move when you commit. In a **detached HEAD**, the file holds a hash directly, so committing moves HEAD itself and no branch. `git symbolic-ref HEAD` prints the branch name HEAD points at, and fails in a detached state.

#### Tags: two kinds

```text
$ git tag v1
$ git tag -a v2 -m 'release two'
$ git cat-file -t v1
commit
$ git cat-file -t v2
tag
```

A **lightweight** tag (`v1`) is just a reference in `refs/tags/` that points straight at a commit, exactly like a branch that never moves. An **annotated** tag (`v2`) is a real object of type `tag`, holding a tagger, a date, a message and a pointer to the commit. Annotated tags are the right choice for releases because they carry who and when, and can be cryptographically signed. Use `git tag -a` for anything you publish.

#### Naming commits relative to other names

Git has a small language for naming commits, built from references:

- `HEAD~1` or `HEAD^`: the first parent of HEAD. `HEAD~3`: three generations back along first parents.
- `HEAD^2`: the **second** parent, which for a merge commit is the branch that was merged in.
- `main@{1}`: where `main` pointed one move ago (from the reflog).
- `v2^{commit}`: peel an annotated tag to the commit it names. `HEAD^{tree}`: the tree of a commit.
- `HEAD:path/to/file`: the blob at that path in the commit.

`git rev-parse` turns any of these into a full hash, which is the easiest way to experiment.

#### Building a commit with no commit command

To prove that a commit is only objects and a reference, here is a commit made with Git's low-level "plumbing" commands, never running `git add` or `git commit`:

```text
$ blob=$(echo "tea" | git hash-object -w --stdin)               # 1. store the file content
$ git update-index --add --cacheinfo 100644,$blob,menu.txt       # 2. put it in the index
$ tree=$(git write-tree)                                         # 3. turn the index into a tree object
$ commit=$(git commit-tree $tree -m "made by hand")              # 4. wrap the tree in a commit object
$ git update-ref refs/heads/main $commit                         # 5. point the branch at it
$ git log --oneline
569ac33 made by hand
```

Five steps: write a blob, put it in the index, write a tree, write a commit, move a reference. Ordinary `git add` plus `git commit` do exactly this for you. (Notice that `git status` reports `menu.txt` as deleted afterwards, since these commands never touched your **working folder**, only the object store and the index.) The lab's harder task is to do this in code.

#### Why any of this matters in daily work

- **Reflog and recovery** make sense: old commits are objects that nothing points at, not deleted.
- **Branching is cheap**, because it is writing 41 bytes.
- **Rebase, amend and reset** are about creating new objects and moving a reference.
- **`git gc`** removes objects nothing reaches, which explains why a deleted branch's commits survive for a while.
- **Merge conflicts** are about trees: Git compares three trees, not "changes".

#### Common mistakes

- **Treating a branch as a container of commits.** It is only a pointer. The same commit can be on many branches.
- **Thinking `git add` copies a file into a commit.** It writes a blob and an index entry; the commit comes later.
- **Editing files in `.git/` by hand.** Reading is fine. Writing can corrupt the repository. Use `update-ref` and friends if you must.
- **Confusing lightweight and annotated tags** when publishing releases.

**Try it.** In the lab, tag the commit both ways and print the object types. Then do the second task and describe a merge commit: you should see two parents.

#### A worked scenario: explaining a rename

A teammate asks, "if Git does not store diffs, how does it know I renamed a file?" Use what you now know. Before the rename, the tree has an entry `menu.txt → blob a01ebc3`. After `git mv menu.txt carte.txt`, the new tree has `carte.txt → blob a01ebc3`: **the same blob hash** under a new name. Git did not record "renamed". When you run `git log --follow` or `git diff -M`, Git compares the two trees, sees a deleted name and an added name with the same (or similar) content and reports a rename. It is inferred, not stored. If you also change the file a lot in the same commit, the content is no longer similar enough, and Git shows a delete plus an add. That is why teams say "rename in one commit, edit in another".

#### Questions people ask at this point

**Is a commit the same as a snapshot?** A commit is a small object that points at a snapshot (a tree) and adds a message, an author and parents.

**How can I see all objects in a repository?** `git cat-file --batch-all-objects --batch-check` lists every object with its type and size.

**What is the empty tree?** A tree with no entries, which has a well-known hash (`4b825dc642cb6eb9a060e54bf8d69288fbee4904` in SHA-1 repositories). Git uses it to compare against "nothing", for the first commit.

**Why do some references live in `packed-refs`?** A repository with thousands of branches and tags would have thousands of tiny files, which is slow. `git pack-refs` combines them into one file, and Git reads both.

**Can two different files have the same hash?** Only if their bytes are identical, apart from an astronomically unlikely collision. Identical content is one object by design.
