---
title: The shared album at the office
level: beginner
minutes: 10
summary: "Everybody has their own album at home, and there's one in the office on which everybody agrees. Nothing goes back and forth by itself. When you see what fetch, pull and push really move, \"diverged\" and \"rejected\" are only pieces of information."
outcomes:
  - Explain what origin/main is
  - Tell fetch and pull apart
  - Deal with a rejected push
  - Push by force without harming anybody
key_points:
  - A remote is a complete second copy with a nickname.
  - origin/main is what you last heard about the server.
  - fetch only brings news. pull also merges them in.
  - A rejected push means that somebody was faster.
  - If force, then --force-with-lease, and only on your own branch.
references:
  - {kind: docs, title: "Working with Remotes", url: "https://git-scm.com/book/en/v2/Git-Basics-Working-with-Remotes", source: Pro Git, minutes: 12, why: "Adding, fetching, pushing, with all the outputs."}
  - {kind: article, title: "Dealing with diverged git branches", url: "https://jvns.ca/blog/2024/02/01/dealing-with-diverged-git-branches/", source: Julia Evans, minutes: 8, why: "How to recognise it, and four ways out."}
  - {kind: docs, title: "git fetch", url: "https://git-scm.com/docs/git-fetch", source: Git, minutes: 8, why: "For looking up: --prune, --all, and the notation with the colon."}
interview:
  - q: What's the difference between fetch and pull?
    level: beginner
    a: "fetch downloads new commits and moves the remote tracking branches such as origin/main. My own branches and files stay untouched. pull is fetch and then a merge or rebase into my current branch. If I want to see first what's coming, I do a fetch and look at git log HEAD..origin/main."
  - q: "What does --force-with-lease do, compared with --force?"
    level: intermediate
    a: "Force overwrites the branch on the server regardless of what's there. With lease it only does it if the server's still where I last saw it, so nobody has pushed in the meantime. It's a safety net, though not a perfect one, if a tool fetches in the background, my picture is up to date without my having looked. Hence --force-if-includes in addition. On shared branches I do neither."
---
Everyone in the team has the photo album at home, **complete**. In the office there's another one, on which all have agreed: *that one counts*.

If you stick in a photo at home, the office knows nothing about it. If a colleague puts one into the office album, it doesn't appear at your home. **Nothing happens by itself.** Somebody has to go there.

The office album is a **remote**. Its nickname is usually `origin`.

```text
$ git clone -q /srv/shop.git asha && cd asha
$ git remote -v
origin	/srv/shop.git (fetch)
origin	/srv/shop.git (push)
$ git branch -a
* main
  remotes/origin/HEAD -> origin/main
  remotes/origin/main
```

After cloning, there are two notes: `main` (yours) and `remotes/origin/main`. The second is the important one:

> `origin/main` isn't the server. It's **your memory** of the server, as it was when you last looked.

:::slides
title: Three places, one name
nodes:
  l: panel 0,1.4 main | your branch
  r: note 5,1.4 origin/main | your memory
  s: db 10,1.4 Server | the real main
frames:
  - title: "git fetch"
    text: "Asks the server what's new, and updates your memory. **Your files don't change.** Always harmless."
    links: ["s ~> r: fetch"]
    hot: [r]
  - title: "git merge origin/main"
    text: "Takes the news into your branch."
    links: ["r ~> l: merge"]
    hot: [l]
  - title: "git pull"
    text: "Both at once."
    links: ["s ~> r", "r ~> l"]
    hot: [l]
  - title: "git push"
    text: "Takes your commits to the server. Your memory is updated along with it."
    links: ["l ~> s: push"]
    hot: [s]
:::

:::quiz
questions:
  - q: "`git status` says: \"Your branch is up to date with 'origin/main'.\" But your colleague pushed an hour ago. Is Git lying?"
    options: ["No: you're up to date with your **memory**. Git didn't ask the server. First git fetch", "Yes", "A bug", "Your colleague forgot to push"]
    answer: 1
    why: "The most frequent misunderstanding about remotes."
  - q: "`git fetch` while you're in the middle of editing. What happens to your files?"
    options: ["Overwritten", "Merged", "Nothing at all", "Stashed"]
    answer: 3
    why: "fetch only touches the memory. You can do it as often as you like."
:::

## Rejected

You've committed and want to push. But Ravi was faster:

```text
$ echo 'rice = 60' >> prices.txt && git commit -qam "Add rice"
$ git push 2>&1 | grep -v '^hint'
To /srv/shop.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '/srv/shop.git'
```

It isn't an error but protection: if Git accepted that, Ravi's commit would be gone from the server. So fetch first and look:

```text
$ git fetch -q
$ git status -sb
## main...origin/main [ahead 1, behind 1]
$ git log --oneline --graph --all
* 85ebab9 (HEAD -> main) Add rice
| * d005d1a (origin/main, origin/HEAD) Add salt
|/  
* bd8be6e Add tea
```

*ahead 1, behind 1*: you've got one that the server doesn't have, and it's got one that you don't. That's called **diverged**. Perfectly normal, happens daily. Two ways:

:::compare
title: Bring them together
tabs:
  - label: Merge
    text: |
      `git pull --no-rebase`

      Creates a merge commit: "here two lines came together". Honest, but with ten people there are many of them.
  - label: Rebase
    text: |
      `git pull --rebase`

      Puts **your** commit on top of Ravi's, as if you'd only just started. A straight line. Usual for a few local commits.
  - label: Only if it's simple
    text: |
      `git config --global pull.ff only`

      Then pull only does it if you've got nothing of your own. Otherwise it stops, and you decide. The most cautious setting.
:::

```text
$ git pull -q --rebase
$ git push -q
$ git log --oneline --graph
* ae32112 (HEAD -> main, origin/main, origin/HEAD) Add rice
* d005d1a Add salt
* bd8be6e Add tea
```

## Force

After a rebase or an amend of commits that have already been pushed, a push is rejected too, because your history is now a different one. Then you need force. **On your own branch**, and like this:

`git push --force-with-lease`

It means: "Overwrite, **but only if** it looks there as I remember it." If a colleague's pushed something onto it in the meantime, it's refused. Plain `--force` would've wiped it out without a word.

:::sort
prompt: Force push?
buckets: [All right, Never]
items:
  - {text: "Your own feature branch after a rebase", into: All right, why: "With lease."}
  - {text: "`main`", into: Never, why: "Protect the branch on the server, then it isn't possible even by mistake."}
  - {text: "A branch on which two of you are working", into: Never, why: "Unless you agree on it out loud, right at that moment."}
:::

:::cards
title: Everyday life
items:
  - {front: "`git push -u origin my-branch`", back: "The first time: push and remember the connection. After that `git push` is enough. (Or once `push.autoSetupRemote true`.)"}
  - {front: "`git fetch --prune`", back: "Also forget branches that have been deleted on the server."}
  - {front: "`git log HEAD..origin/main --oneline`", back: "What's new, before I fetch it in?"}
  - {front: "`git push origin --delete old`", back: "Delete a branch on the server."}
:::

:::order
prompt: "Start of the day"
items:
  - "`git switch main`"
  - "`git pull`"
  - "`git switch -c fix/tax`"
  - "Work, commit"
  - "`git push -u origin fix/tax`"
why: "Whoever starts with step 3 builds on last week's state."
:::

:::note
kind: tip
title: Several remotes
text: "In open source projects you often have two: `origin` is your own copy (fork), `upstream` the original. You fetch from `upstream` and push to `origin`. The names are only a custom, `git remote add upstream <address>` creates it."
:::

:::video
youtube_id: T13gDBXarj0
title: "Git Pull vs Fetch: When To Use Each"
channel: The Modern Coder
minutes: 7
why: "Shows in the graph what moves with which command."
:::

:::think
prompt: |
  Your laptop breaks. What of your work is safe? What does this mean for how often you push, although it isn't finished? And a second thing: the server breaks. What now?
answer: |
  **Laptop gone:** safe is exactly what you've **pushed**. Commits alone aren't enough, they were on the same disk. Stashes and uncommitted things are gone.

  So: push every evening at the latest, also when it's half finished. To your own branch, where it doesn't bother anybody. "But it isn't tidy yet" isn't a reason, before the review you can still clean up. If you want, open a draft pull request, then it's clear: still in progress.

  **Server gone:** surprisingly undramatic for the code. Every clone has the complete history. Whoever last did a `git pull` creates an empty repository somewhere and pushes. In the meantime people can go on committing and even exchange commits directly with each other.

  What's **not** in the clones: pull requests with their discussions, issues, settings, secrets for the pipeline, other people's branches that nobody fetched. All of this belongs to GitHub and not to Git. If it's important to you, you need a backup of that.

  A Git clone is therefore a good backup of the code **by chance**. A real one is made on purpose, regularly, in a different place, and somebody has tried restoring it.
:::
