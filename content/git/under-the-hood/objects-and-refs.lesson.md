---
title: The cloakroom that calculates its own numbers
level: intermediate
minutes: 11
summary: "In an ordinary cloakroom, you get the next free number. In Git's, the number is calculated from the coat. The same coat always gets the same number, so it's never hung up twice. Four kinds of things hang there, and with four small commands you can build a commit by hand."
outcomes:
  - Name the four kinds of objects
  - Calculate a hash yourself
  - Create a commit without git commit
  - Explain what packing does
key_points:
  - Git is a store with keys calculated from the content.
  - A blob is content, a tree a folder, a commit a snapshot with a history, a tag a signed name.
  - The file name's in the tree and not in the blob.
  - Branches and tags are names for hashes.
  - What nobody points to is eventually cleared away.
references:
  - {kind: docs, title: "Git Objects", url: "https://git-scm.com/book/en/v2/Git-Internals-Git-Objects", source: Pro Git, minutes: 20, why: "Builds a commit by hand, as in this lesson but more slowly."}
  - {kind: docs, title: "Git References", url: "https://git-scm.com/book/en/v2/Git-Internals-Git-References", source: Pro Git, minutes: 10, why: "Branches, HEAD, tags and remotes as names."}
  - {kind: article, title: "Git's database internals I: packed object store", url: "https://github.blog/open-source/git/gits-database-internals-i-packed-object-store/", source: "Derrick Stolee, GitHub", minutes: 15, why: "How Git stores millions of objects and still finds them quickly."}
interview:
  - q: Which objects does Git store?
    level: intermediate
    a: "Blobs with file contents, trees that map names and permissions to blobs or other trees, commits with a tree, parents, author and message, and annotated tags. All are immutable and are addressed by the hash of their content. Refs such as branches are the only thing that moves."
  - q: You rename a 100 MB file. How much does the repository grow?
    level: intermediate
    a: "Hardly at all. The name isn't in the blob, so the content stays the same, hash and object too. Only new trees and a commit are created. Git doesn't store that it was a rename, it guesses that later when showing the diff, based on the similarity."
---
You hand in your coat at the theatre. The attendant gives you the next number: 47. Tomorrow the same coat would perhaps be 112.

Git's cloakroom works differently. The number is **calculated from the coat**: colour, size, every button. The same coat always gives the same number, everywhere in the world. If somebody brings an identical one, the attendant says: "I've already got that", and hangs up nothing. And if a button's missing afterwards, the number no longer matches, and everybody notices.

That's the whole secret behind Git: **a store in which the key is calculated from the content.**

```text
$ echo 'tea = 20' | git hash-object --stdin
a4599540a8bd74db7d2c0bda4e4d620549b75c0f
$ printf 'blob 9\0tea = 20\n' | sha1sum
a4599540a8bd74db7d2c0bda4e4d620549b75c0f  -
```

The same. No magic: the word `blob`, the length, a zero byte, the content, through SHA-1. Try it out on your computer, you'll get **exactly this number**.

## Four kinds of things

:::slides
title: A commit, taken apart
nodes:
  c: note 0,1.6 commit | who, when, why
  t: panel 4.6,1.6 tree | the main folder
  p: doc 9.2,0 blob | tea = 20
  s: panel 9.2,3.2 tree | docs/
  r: doc 13.8,3.2 blob | Welcome
frames:
  - title: "commit"
    text: "Points to exactly one folder (the state of the whole project), to its parents, and has author, time, message."
    links: ["c ~> t"]
    hot: [c]
  - title: "tree"
    text: "A folder: a list of names. Each points to a content or to another folder."
    links: ["c -> t", "t ~> p: prices.txt", "t ~> s: docs"]
    hot: [t, s]
  - title: "blob"
    text: "Only the content. **Without a name!** That's in the tree."
    links: ["c -> t", "t -> p: prices.txt", "t -> s: docs", "s ~> r: readme.md"]
    hot: [p, r]
:::

The fourth is the **tag** (with `-a`): a name with a message and perhaps a signature, for version 1.0.

Let's look:

```text
$ git cat-file -p HEAD
tree d5c45096d1780f09c366959d45c9fa533676fa81
author Asha Rao <asha@example.com> 1767241200 +0530
committer Asha Rao <asha@example.com> 1767241200 +0530

Add prices and docs
$ git cat-file -p HEAD^{tree}
040000 tree 03d661608afb9090e3f460c0fb9b3e73c91b2b02	docs
100644 blob a4599540a8bd74db7d2c0bda4e4d620549b75c0f	prices.txt
$ git cat-file -p HEAD:prices.txt
tea = 20
```

:::quiz
questions:
  - q: "You copy `logo.png` (2 MB) into three folders and commit. How much is added to the repository?"
    options: ["6 MB", "2 MB: one blob, to which three entries point", "0", "It depends on the compression"]
    answer: 2
    why: "Same content, same hash, one object."
  - q: "You change one line in `docs/readme.md`. Which objects are new?"
    options: ["Only the blob", "blob, tree of docs, tree of the main folder, commit", "Everything", "Only the commit"]
    answer: 2
    why: "The new blob has a new hash, so the folder changes, so the folder above it. All the others are used again."
:::

## Building a commit by hand

`git commit` is only a convenience for this:

```text
$ blob=$(echo 'rice = 60' | git hash-object -w --stdin)
$ git update-index --add --cacheinfo 100644,$blob,rice.txt
$ tree=$(git write-tree)
$ commit=$(echo 'Add rice by hand' | git commit-tree $tree -p HEAD)
$ git update-ref refs/heads/main $commit
$ git log --oneline
d2b5eb9 (HEAD -> main) Add rice by hand
1685911 Add prices and docs
```

:::order
prompt: "What happens in `git commit`"
items:
  - "`git add` has already stored the contents as blobs"
  - "The staging area is written as a tree"
  - "A commit object that points to the tree and to the parent"
  - "The branch is moved to the new commit"
why: "Only the last step changes something that existed already. If the power goes off before that, nothing's broken, there's just an object without an owner."
:::

## Names

Nobody wants to type 40 characters. A **reference** is a name for a hash.

:::compare
title: Four kinds of names
tabs:
  - label: Branch
    text: |
      `refs/heads/main`. Moves along with every commit.
  - label: Tag
    text: |
      `refs/tags/v1.0`. Doesn't move. A promise: this *is* 1.0.
  - label: Remote branch
    text: |
      `refs/remotes/origin/main`. Moved only by fetch and push.
  - label: HEAD
    text: |
      A name for a name: `ref: refs/heads/main`. "Whatever main is at the moment."
:::

:::cards
title: Pointing to commits without a hash
items:
  - {front: "`HEAD~3`", back: "Three back, always the first parent."}
  - {front: "`HEAD^2`", back: "The **second** parent of a merge commit."}
  - {front: "`main@{yesterday}`", back: "Where main was yesterday (from the reflog)."}
  - {front: "`v1.0:prices.txt`", back: "This file as it was in v1.0."}
  - {front: "`main..feature`", back: "In feature but not in main."}
:::

## Doesn't it get huge?

First every object is its own compressed file. From time to time Git **packs**: similar versions are stored as one complete and many small differences. So Git *thinks* in snapshots and *stores* economically. Both at once, that's no contradiction.

:::sort
prompt: "`git gc` clears up. What goes?"
buckets: [Stays, Goes eventually]
items:
  - {text: "Commits on a branch", into: Stays, why: "Reachable."}
  - {text: "The commit replaced by amend three months ago", into: Goes eventually, why: "Nothing points to it, and the reflog entry has expired too."}
  - {text: "Objects a tag points to", into: Stays, why: "Tags keep them as well."}
  - {text: "Contents from a `git add`, never committed", into: Goes eventually, why: "After about two weeks."}
:::

:::note
kind: insight
title: SHA-1 and SHA-256
text: "SHA-1 has been considered broken for security since 2017. Git uses a hardened version that recognises the known attack, and it can already work with SHA-256 (`git init --object-format=sha256`). It's planned as the default for Git 3.0. For everyday life nothing changes, only that the numbers become longer."
:::

:::video
youtube_id: MyvyqdQ3OjI
title: "Git Internals - Git Objects"
channel: Brief
minutes: 7
why: "Looks into .git and follows the hashes from the commit to the content."
:::

:::think
prompt: |
  A colleague asks: "If a file's changed 100 times, and each commit is a complete snapshot, why can't Git show me by simply looking who wrote line 12? `git blame` takes several seconds on our large file." Explain it using objects.
answer: |
  Because it's stored **nowhere** who wrote line 12. Git only knows whole contents.

  What `blame` has to do: take the current blob of the file. Go to the previous commit, find the blob there. If it has the **same hash**, nothing has changed: continue at once, without even reading the content. That's the cheap part, and it's thanks to the calculated keys.

  If it's a different hash, both contents have to be unpacked and compared line by line. The lines that are new there belong to this commit. Continue with the rest, until every line has an owner.

  With 100 changes that's 100 comparisons of a large file, plus going through perhaps 50,000 commits that didn't touch it.

  That's the price of the design. Older systems stored files as chains of changes, so blame was cheap there, but switching a branch or merging was expensive. Git chose the other way round: what you do a hundred times a day (switch, commit, diff) is fast, and what you do once a week takes seconds.

  Practical help: only the lines that interest you: `git blame -L 10,20 file`. And a file so large that blame takes several seconds is perhaps telling you something else: that it should be divided.
:::
