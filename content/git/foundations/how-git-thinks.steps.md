## 1
### Snapshots: a commit is a picture of the whole project

Think of a photograph album of a building under construction. Every few weeks someone takes a photo from the same spot. Each photo shows the **whole building** as it was that day, not just the new bricks. If you want to know what changed between week three and week four, you lay the two photos side by side and compare them. The album does not contain a separate list of "bricks added".

Git works like that album. A **commit** is a snapshot of every file Git is tracking, at the moment you committed. It is not a list of edits. This surprises people who have used older version control tools, or who read the word "change" in connection with commits. When you see a "change" in a Git tool (a green and red diff, say), the tool has just compared two snapshots and shown you the difference. The difference is computed when you ask for it. The snapshots are what is stored.

The caption under the diagram says: *"Git saves complete snapshots of your files, and shows differences only when you ask for them."* The picture so far shows one box, your **working folder**. That is the ordinary folder on your disk where you open files in an editor. Git has not stored anything yet. The folder is just files.

#### Does a snapshot copy everything every time?

If a snapshot holds every file, you might expect a project with ten thousand files to grow by ten thousand files each commit. It does not, because Git stores file **contents** by their fingerprint. Give Git the text `tea 20` and it computes a hash (a 40-character fingerprint) from those exact bytes, and stores the content under that name. If tomorrow's commit contains a file with the same bytes, the hash is the same, so Git stores nothing new. It simply points at the content it already has.

You can see this in a real repository. Make two commits, change one file in the second, and look at the file listing of each commit:

```text
$ git cat-file -p HEAD~1^{tree}
100644 blob a01ebc374d00a6e64f55100ae31cf6aef8858f10    menu.txt
100644 blob b614a85f8db87c5ee9258ab592b103553b61f9e0    prices.txt

$ git cat-file -p HEAD^{tree}
100644 blob 1ff9595d702f8465e1ff6468d2ed1506e8a3027f    menu.txt
100644 blob b614a85f8db87c5ee9258ab592b103553b61f9e0    prices.txt
```

Read the two hashes next to `prices.txt`: `b614a85...` in both. The file did not change, so the second snapshot points at the very same stored content. `menu.txt` did change, so it has a new hash. The second snapshot is complete (it lists both files), yet it cost almost nothing to store. That is the trick that makes "a snapshot of everything" cheap.

The words in that listing are Git's own vocabulary and worth learning once:

- A **blob** is the content of one file. It has no name and no folder, only bytes. The name `menu.txt` is stored elsewhere.
- A **tree** is a folder: a list of names, each pointing at a blob (a file) or another tree (a subfolder). The snapshot of your whole project is one top-level tree.
- A **commit** is a small record that points at one top-level tree, plus who made it, when, why, and which commit came before.

You will meet these again in the "Under the hood" module. For now, hold on to the shape: a commit points at a tree, a tree points at blobs, and identical content is shared.

#### Why snapshots are a good design

Because every commit is complete, almost everything you want to do is simple and fast. To look at an old version of the project, Git does not replay a long list of edits from the beginning of time. It reads the old tree and gives you the files. To switch from one branch to another, it compares two trees and updates only the files that differ. To check that a copy of the repository is not corrupted, it re-computes the hashes and checks they match.

It also explains behaviour that otherwise seems odd. If you rename a file, Git does not record "renamed". The new snapshot simply has a different name pointing at the same blob, and when you ask for history Git notices the content matches and reports it as a rename. The tool infers; it does not remember.

#### A mistake to avoid

Many beginners picture Git as "a program that backs up my files every time I save." It does not watch your folder. Nothing is recorded until **you** make a commit. If you spend three days editing and never commit, Git knows nothing about those three days. It cannot undo what it never saw. The habit that makes Git useful is committing often, in small meaningful steps, because each commit is a snapshot you can come back to.

**Try it.** In the lab, run the first cell, then read the commit object in the second cell with `git cat-file -p HEAD`. Find the line that begins `tree`. That one line is the whole snapshot.

## 2
### Three places: folder, staging area, repository

Imagine packing a parcel to post. You have a messy desk covered in things (the **working folder**). You pick some of them and put them in a box on the table (the **staging area**). Only when you seal the box and hand it to the courier does it become a recorded shipment (the **repository**). You never have to ship everything on the desk. You decide what goes in this box.

Git has exactly these three places, and nearly every confusing moment for a beginner comes from not knowing which place a change is in.

1. **The working folder** (also called the working tree). The ordinary files you open and edit. Git does not guard them. If you overwrite a file here with a bad edit, Git does not stop you.
2. **The staging area** (also called the **index**). A list of what the next commit will contain. It is a proposal: "if I committed now, the snapshot would be this."
3. **The repository**. The history of commits, stored in the hidden `.git` folder at the top of your project. This is where the permanent snapshots live.

The new nodes in the diagram are the **staging area** and the **repository**. The arrows between them are the two commands you will use thousands of times:

- `git add <file>` copies the file's current content from the working folder into the staging area.
- `git commit` turns whatever is in the staging area into a new commit in the repository.

#### Reading the state with git status

`git status` tells you which place each change is in. Here is a real example. After editing three things, then staging only `menu.txt`:

```text
$ git status
On branch main
Changes to be committed:
	modified:   menu.txt

Changes not staged for commit:
	modified:   prices.txt

Untracked files:
	todo.txt
```

(Your terminal will also print grey hint lines such as `(use "git add <file>..." to update what will be committed)`. They are left out here to keep the structure clear, but they are worth reading.)

Read it as three sections:

- **Changes to be committed** is the staging area. `menu.txt` is staged, so it would go into the next commit.
- **Changes not staged for commit** is the working folder differing from the staging area. `prices.txt` was edited and is *tracked* (Git already knows about it), but you have not staged it.
- **Untracked files** are new files Git has never been told about. `todo.txt` will not be in any commit until you `git add` it.

The short form is quicker once you know the layout: `git status --short` prints two columns of letters. The first column is the staging area compared with the last commit, the second is the working folder compared with the staging area:

```text
M  menu.txt      staged modification (first column)
 M prices.txt    unstaged modification (second column)
?? todo.txt      untracked
```

#### Why not just commit everything?

You can: `git add -A` stages everything, and many days you will do exactly that. The staging area earns its place when your work is messy. Suppose you are fixing a bug and, while there, you notice and fix an unrelated typo in another file. If Git could only commit "everything in the folder," you would have to record both as one commit with a muddled message. With the staging area you stage the bug fix, commit it with a message about the bug, then stage the typo and commit that on its own.

Small, focused commits are not a matter of taste. They make a project easier to review ("this commit fixes the rounding bug" is quick to check), easier to undo (revert one idea without taking another with it) and easier to search later (find the commit that introduced a problem). The staging area is the tool that lets you build such commits from a messy afternoon.

#### A detail that catches people out

`git add` copies the content **at that moment**. If you stage a file and then edit it again, the staging area still holds the earlier version, and the file now appears in both sections of `git status`: staged (the old edit) and unstaged (the newer one). Committing now records only the staged version. This is a feature, not a bug, but it is why you should read `git status` and `git diff --cached` before you commit, so you know exactly what is going in.

```text
$ git diff            # working folder vs staging area: the unstaged edits
$ git diff --cached   # staging area vs last commit: what a commit would record
```

#### Common mistakes

- **Committing with a dirty mental model.** You edit three files, `git add one.txt`, `git commit`, and are surprised the others are missing. They are fine; they were simply not staged. Run `git status` afterwards and they appear as unstaged changes.
- **Forgetting new files.** A brand new file is untracked until you add it. `git commit -a` (stage all tracked changes, then commit) does **not** include new files.
- **Thinking `git add` is permanent.** Staging is just a proposal. `git restore --staged <file>` takes a file out again without touching your edit.

**Try it.** In the lab, the third cell edits two files and stages one. Run it, then change which file you stage and read `git status --short` each time until the two columns feel natural. Then do the first task: commit only one of the two files.

## 3
### History: a chain of named snapshots

You now have snapshots (step 1) and a way to choose what goes into one (step 2). The third idea is how snapshots connect. Each commit records the commit that came **before** it, called its **parent**. Follow the parents backwards and you walk the whole history, like following a chain of paper receipts that each reference the previous one.

The diagram's last new node is the **remote**: another copy of the repository, usually on a server such as GitHub. A remote is not special in kind. It is the same structure of commits somewhere else, which you synchronise with. You will not need one for a long time; Git works completely on your own machine, with no network, and everything in this module does.

#### The hash is a name that depends on the content

Every commit has a **hash**, a 40-character fingerprint such as `0fb3be03b859a2059ecaf7fd9170d71cf9693813`. Usually you see only the first seven characters (`0fb3be0`), which is enough to be unique in most projects. The hash is computed from everything in the commit: the tree (the snapshot), the parent's hash, the author, the time and the message.

Look at the raw commit record to see what goes into it:

```text
$ git cat-file -p HEAD
tree ce6ba5fd30880dab645a4234da749d3152e08885
author Asha Rao <asha@example.com> 1700000180 +0000
committer Asha Rao <asha@example.com> 1700000180 +0000

add menu
```

This first commit has no `parent` line, because it is the root. The second commit has one: `parent 61ab932...`. Because the parent's hash is part of the child's content, the hashes lock together. Suppose someone changes a single character in a commit made last year. That commit's hash changes. Its child recorded the old hash as its parent, so the child no longer matches and must be rebuilt, which changes *its* hash, and so on up to the latest commit. You cannot alter old history without every later hash changing. That is how Git detects tampering and corruption, and it is why teammates can trust that a hash they have seen means exactly one history.

A useful consequence: **two people who have the same hash have the same project, the same history and the same everything behind it.** It is a very short way to refer to a whole state of the world. "It works at `0fb3be0`" is a precise statement.

#### The log shows the chain

```text
$ git log --format='%h %p %s'
0fb3be0 61ab932 add dosa
61ab932  add menu
```

Each line is a commit: its hash, its parent's hash (`%p`), then its subject. The second commit's parent is the first commit's hash. The first commit has an empty parent column. Newest is on top, but arrows in Git always point **backwards** from child to parent. A commit knows where it came from and never knows what came after it.

#### HEAD and the branch: where you are

Two words appear everywhere: **branch** and **HEAD**. A branch such as `main` is a movable label stuck on one commit. When you commit, the label moves forward to the new commit. `HEAD` is Git's note of "where you are now": usually it points at the current branch, which points at the latest commit. Branches get a full module later. For now picture `main` as a sticky note on the newest commit that slides along as you add more.

You can name earlier commits relative to HEAD: `HEAD~1` means one commit back, `HEAD~2` two back. The second lab task uses this to read an old snapshot with `git show HEAD~1:menu.txt` (the file `menu.txt` as it was one commit ago), without touching your working folder.

#### Why this design matters

A chain of immutable, content-named snapshots gives Git its most valued properties:

- **You can almost always get work back.** Once something is committed, it is stored under its hash. Even if you move a branch away or delete it, the commit is still in the repository for a while and can usually be recovered (see the reflog lesson later).
- **Everything is local and fast.** Looking at history, comparing versions and committing need no server.
- **Merging is possible.** Because Git knows each commit's parents, it can find the point two lines of work diverged and combine them. A later module builds on this.

#### Common mistakes and misconceptions

- **"A commit stores what I changed."** It stores the whole tree. Git derives "what changed" by comparing with the parent.
- **"The remote is the real repository."** Your local repository is a complete one, with the full history. The remote is another full copy you agree to share.
- **"Commits can be edited."** A commit cannot change. What looks like editing, such as `--amend` or rebasing, creates **new** commits with new hashes and moves a label. The old commits remain until Git cleans them up.

**Try it.** Do the second task, `snapshot(repo, rev)`, and notice what stays the same as you walk back from `HEAD` to `HEAD~2`: the unchanged files keep the same content, and a deleted file is simply missing from later snapshots, not marked "deleted" in earlier ones.
