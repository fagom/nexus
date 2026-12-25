---
title: An album of the building site
level: beginner
minutes: 9
summary: "Every few weeks somebody photographs the building site from the same spot. Each photo shows the whole house, not just the new bricks. That's how Git stores your project. With this one picture in your head, most commands explain themselves."
outcomes:
  - Say what a commit is
  - Know the three places a change can be in
  - Explain why the history can't be changed unnoticed
  - Tell Git and GitHub apart
key_points:
  - A commit is a snapshot of the whole project, not a list of changes.
  - A change goes from the folder to the staging area, then to the repository.
  - Every commit knows its predecessor. That makes a chain.
  - The name of a commit is calculated from its content.
  - The complete history is on your machine.
references:
  - {kind: docs, title: "What is Git?", url: "https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F", source: Pro Git, minutes: 8, why: "The chapter that explains snapshots and the three states. The whole book is free."}
  - {kind: article, title: "Commits are snapshots, not diffs", url: "https://github.blog/open-source/git/commits-are-snapshots-not-diffs/", source: "Derrick Stolee, GitHub", minutes: 15, why: "Somebody who works on Git explains why this picture makes the difficult commands easy."}
  - {kind: article, title: "Do we think of git commits as diffs, snapshots, and/or histories?", url: "https://jvns.ca/blog/2024/01/05/do-we-think-of-git-commits-as-diffs--snapshots--or-histories/", source: Julia Evans, minutes: 10, why: "Shows honestly that all three pictures are useful, and when which one is."}
interview:
  - q: What's a commit in Git?
    level: beginner
    a: "A snapshot of all tracked files at one moment, plus author, time, message and the reference to the previous commit. The differences that I see in a diff aren't stored but calculated by comparing two snapshots. Its name is the hash of all that."
  - q: What's the difference between Git and GitHub?
    level: beginner
    a: "Git is the program that keeps the history, on my own computer, without the internet. GitHub is a service that hosts Git repositories and adds things of its own, such as pull requests, reviews, issues and Actions. GitLab and Bitbucket do the same. If GitHub's down, I can go on committing."
---
A house is being built. Every few weeks somebody stands on the same spot and takes a photo. In the end there's an album.

Every photo shows the **whole house** as it was on that day. Not "eight new bricks on the left". If you want to know what changed between May and June, you put two photos side by side and compare.

That's Git. A **commit** is such a photo of your project, with a date, a name and a sentence below it.

:::slides
title: The album fills up
nodes:
  a: note 0,1.4 Photo 1 | foundation
  b: note 4.8,1.4 Photo 2 | walls
  c: note 9.6,1.4 Photo 3 | roof
frames:
  - title: "First commit"
    text: "The whole project as it is now."
    hot: [a]
  - title: "Second commit"
    text: "The whole project again. Plus: \"The one before me was photo 1.\" This one's called the **parent**."
    links: ["b ~> a: parent"]
    hot: [b]
  - title: "A chain"
    text: "Each points back to its predecessor. Whoever has photo 3 finds the whole history."
    links: ["b -> a", "c ~> b: parent"]
    hot: [c]
:::

Doesn't that take up an enormous amount of space? No. A file that hasn't changed isn't stored a second time, the new photo simply points to the old one. And everything's compressed.

## Three places

You're packing a parcel. Things lie around on your **desk**. Some of them you put in the **box**. When everything's in it that belongs together, you **seal** it and write on it what's inside.

:::slides
title: The way of a change
nodes:
  d: panel 0,1.4 Folder | your desk
  s: queue 5.4,1.4 Staging area | the open box
  r: db 10.8,1.4 Repository | sealed parcels
frames:
  - title: "You edit files"
    text: "Git sees it, but does nothing."
    hot: [d]
  - title: "git add"
    text: "\"This belongs in the next photo.\" You choose, not everything on the desk."
    links: ["d ~> s: git add"]
    hot: [s]
  - title: "git commit"
    text: "Sealed. From now on it's part of the history."
    links: ["d -> s", "s ~> r: git commit"]
    hot: [r]
:::

Why the box in the middle? Because you often do two things at once: repair a mistake, and tidy up something next to it. With the staging area, two parcels come out of it, each with one topic.

:::quiz
questions:
  - q: "You change `price.py`, `git add price.py`, and then change it **again**. What's in the commit?"
    options: ["Both changes", "Only the state at the time of git add", "Only the second one", "Nothing"]
    answer: 2
    why: "The box contains a copy from that moment. `git status` shows the file twice then: once as staged, once as changed."
  - q: "Your repository has 500 commits and 200 files. You change one. How many files does the new commit describe?"
    options: ["1", "500", "200. The commit is the whole project, for 199 of them it points to what's already stored", "700"]
    answer: 3
    why: "So Git can show any old state at once, without playing back 500 changes."
:::

## A name that can't lie

```text
$ git log --oneline
3b385f2 (HEAD -> main) Put on the roof
c31c547 Build the walls
fa2ad4d Lay the foundation
```

These numbers are the beginning of a **hash**: a fingerprint, calculated from the content of all the files, the message, the author, the time **and the hash of the predecessor**.

(On your computer different ones will come out, since you're a different author at a different time.)

It follows that: if somebody changes a single letter in an old commit, it gets a different name. Its successor contained the old name, so it changes too, and the next as well, right to the front. **History can't be changed without its being noticed.** You'll see later that there are commands for "changing history". They all do the same thing: create new commits and leave the old ones behind.

:::sort
prompt: "Does this need the internet?"
buckets: [Works offline, Needs the server]
items:
  - {text: "Create a commit", into: Works offline, why: "Everything's in the folder `.git` on your computer."}
  - {text: "Look at the history of three years ago", into: Works offline, why: "You have the whole history, not only the latest state."}
  - {text: "Create and merge a branch", into: Works offline, why: "Also local."}
  - {text: "Fetch what your colleague did", into: Needs the server, why: "`git fetch`, that's what the connection is for."}
:::

## Git isn't GitHub

:::compare
title: Two different things
tabs:
  - label: Git
    text: |
      A program on your computer. Keeps the album. Free, from 2005, by Linus Torvalds for the Linux kernel.
  - label: GitHub, GitLab, Bitbucket
    text: |
      Websites on which albums are kept in a shared place. They add things that Git doesn't know: pull requests, comments, automatic tests.
:::

:::cards
title: Words you'll hear all the time
items:
  - {front: "Repository", back: "The project with its complete history. In your folder it's the hidden directory `.git`."}
  - {front: "Working tree", back: "The files that you see and edit."}
  - {front: "Index", back: "Another name for the staging area. Git's messages use both."}
  - {front: "HEAD", back: "\"You are here.\" The commit you're currently on."}
:::

:::order
prompt: "From the edit to the shared album"
items:
  - "Edit a file"
  - "`git add`: into the box"
  - "`git commit`: sealed, on your computer"
  - "`git push`: to the shared server"
why: "People often think that after `commit` the others can see it. No, only after `push`."
:::

:::video
youtube_id: e9lnsKot_SQ
title: "How Git Works: Explained in 4 Minutes"
channel: ByteByteGo
minutes: 4
why: "The places and the commands between them as an animation."
:::

:::think
prompt: |
  A friend says: "I don't need Git. I make copies: `project_final`, `project_final2`, `project_final_really`." What can they not do with that? Name three things.
answer: |
  1. **They don't know what's in them.** What's the difference between `final2` and `final_really`? With Git every state has a sentence that says why it exists, and `git diff` shows the difference to the line.

  2. **They can't put two together.** On Monday they changed the prices in one copy, on Tuesday the design in the other. Now both are wanted in one. By hand, file by file. Git does it by itself, and only asks where both have touched the same line.

  3. **They can't work with others.** If two people have a `final`, whose is the right one?

  There's a fourth that's only noticed later: `project_final` contains *everything*, and it takes effort to make it. So people do it once a week. A commit takes five seconds, so you do it ten times a day. Then "back to the last state that worked" means losing ten minutes and not a week.

  To be fair: the friend has understood the basic idea. A commit **is** a copy of the entire project. Only with a name, a date, a predecessor, and almost for free.
:::
