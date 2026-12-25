---
title: When the album weighs a ton
level: advanced
minutes: 11
summary: "A clone takes 40 minutes because somebody committed a video in 2019. And in the middle of it there's a password. Two problems with the same cause: Git forgets nothing. How to fetch only part of it, how to really get something out of the history, and why the key has to be changed first."
outcomes:
  - Fetch a large repository economically
  - Find large files in the history
  - React to a leaked secret in the right order
  - Rewrite a history with git filter-repo
key_points:
  - For people a partial clone, for the pipeline a shallow one.
  - A sparse checkout shows only some folders.
  - Deleting in a new commit removes nothing from the history.
  - "Secret pushed: revoke it first, then everything else."
  - Rewriting means new hashes for all and a new clone for everybody.
references:
  - {kind: article, title: "Get up to speed with partial clone and shallow clone", url: "https://github.blog/open-source/git/get-up-to-speed-with-partial-clone-and-shallow-clone/", source: "Derrick Stolee, GitHub", minutes: 15, why: "What each one fetches, with drawings, and why shallow isn't good for development."}
  - {kind: code, title: "git-filter-repo", url: "https://github.com/newren/git-filter-repo", source: Elijah Newren, minutes: 10, why: "The recommended tool for rewriting. Git itself advises against filter-branch."}
  - {kind: docs, title: "Removing sensitive data from a repository", url: "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository", source: GitHub, minutes: 12, why: "Including what's left behind on the server and in forks."}
interview:
  - q: Somebody has pushed a private key. What do you do?
    level: advanced
    a: "Immediately revoke the key and issue a new one, since it has to be regarded as known. Then check the logs for whether it was used. Only after that decide whether the history gets rewritten, for a revoked key that's usually not worth it, for personal data it is. Then with filter-repo, coordinated with everybody, new clones, and the hosting service has to clear its caches. And finally prevention, a scan before the commit and push protection."
  - q: How do you speed up a clone of a 10 GB repository?
    level: advanced
    a: "It depends on who. In the pipeline depth 1, only the latest state is needed there. For developers a partial clone with filter=blob:none, that has the complete history but fetches old file contents only when needed, blame and log work. With a monorepo sparse checkout in addition. And I'd look for the cause, usually it's a few large binary files, which belong in LFS or a storage service."
---
Git remembers **everything**, on every computer. For most projects that's a blessing. But then somebody commits a 700 MB video in 2019, deletes it a day later, and ever since, every new colleague has downloaded this video without ever seeing it.

And if a password was in it, that's still there too.

## Taking less along

:::compare
title: Three ways to save
tabs:
  - label: Partial clone
    text: |
      `git clone --filter=blob:none <address>`

      The complete **history**, but old file contents only when you need them. `log` works at once, `blame` fetches things later.

      **For people.**
  - label: Shallow clone
    text: |
      `git clone --depth 1 <address>`

      Only the latest state, no history. `blame`, `log`, `merge` are useless or strange with it.

      **For the pipeline.**
  - label: Sparse checkout
    text: |
      `git sparse-checkout set services/billing`

      In your folder only the directories you need. Good in a monorepo with 80 services. Combine it with a partial clone.
:::

A small example: a repository with a history in which there was once a large file.

```text
$ du -sh /srv/big.git | cut -f1
20M
$ git clone -q file:///srv/big.git full
$ git clone -q --filter=blob:none file:///srv/big.git partial
$ git clone -q --depth 1 file:///srv/big.git shallow
$ du -sh full/.git partial/.git shallow/.git
20M	full/.git
204K	partial/.git
192K	shallow/.git
$ for r in full partial shallow; do git -C $r rev-list --count HEAD; done
10
10
1
```

:::quiz
questions:
  - q: "Your pipeline clones with `--depth 1` and wants to find out which files have changed compared with `main`. It fails. Why?"
    options: ["Too little space", "Wrong token", "A Git bug", "The common ancestor is missing, since only one commit's there. Fetch more depth or a partial clone"]
    answer: 4
    why: "Same thing with `git describe`: without history there are no tags to be found."
  - q: "You delete the 700 MB video in a new commit and push. How much smaller does the clone get?"
    options: ["700 MB", "Not at all: it's still in the earlier commit", "Half", "Depends on the server"]
    answer: 2
    why: "A new photo in the album doesn't remove the old ones."
:::

What's taking up the space?

```text
$ cd full
$ git rev-list --objects --all | git cat-file --batch-check='%(objectsize) %(rest)' | sort -rn | head -1
20000000 intro.mp4
```

Large binary files that change don't belong directly in Git: **Git LFS** (in Git only a pointer, the file's on a server) or a storage service such as S3.

## A secret has got in

:::slides
title: Where the password is everywhere
nodes:
  a: panel 0,1.6 Your computer
  s: db 5,1.6 Server
  c: crowd 10,0 Colleagues' clones
  p: tool 10,1.6 Pipeline, backups
  b: agent 10,3.2 Bots | public repos
frames:
  - title: "Not pushed yet"
    text: "Only with you. `amend` or rebase, finished."
    hot: [a]
  - title: "Pushed"
    text: "From now on copies are made that you no longer control."
    links: ["a ~> s"]
    hot: [s]
  - title: "Minutes later"
    text: "Clones, pipeline logs, caches, forks. In public repositories bots that search for exactly this."
    links: ["a -> s", "s ~> c", "s ~> p", "s ~> b"]
    hot: [c, p, b]
:::

You can never prove that nobody has it. So assume somebody does.

:::order
prompt: "The right order"
items:
  - "**Revoke** the key, issue a new one"
  - "Look in the provider's logs: was it used?"
  - "Tell the people who need to know"
  - "Decide whether the history has to be rewritten"
  - "Prevention: scan before the commit, push protection on the server"
why: "Most people instinctively start with step 4, since it looks like \"making it go away\". Meanwhile the key goes on working for everybody."
:::

:::sort
prompt: "Is rewriting the history worth it?"
buckets: ["Yes", Not really]
items:
  - {text: "An API key, revoked", into: Not really, why: "It's worthless now. A dead key in the history is only unsightly."}
  - {text: "A file with customers' addresses", into: "Yes", why: "Addresses can't be revoked. Legally there may also be a deadline for reporting it."}
  - {text: "The 700 MB video", into: "Yes", why: "If it bothers many people. Combine it with other clearing up."}
  - {text: "An embarrassing comment", into: Not really, why: "Laugh about it."}
:::

## Rewriting, if it has to be

The tool's called **git filter-repo**. (Git itself warns against the old `filter-branch`.)

```text
git clone --mirror <address> cleanup.git && cd cleanup.git
git filter-repo --invert-paths --path customers.csv        # a file, from the entire history
git filter-repo --replace-text ../replace.txt              # or only text: secret==>REMOVED
git push --force --mirror
```

:::cards
title: What it costs
items:
  - {front: "Every hash from that point on is new", back: "References in tickets, commits, pull requests point to nothing."}
  - {front: "Everybody has to clone afresh", back: "One person with an old clone who does a pull and push brings everything back."}
  - {front: "The server remembers", back: "Old commits are still accessible there by their hash, in pull requests too. For GitHub you have to write to the support."}
  - {front: "Forks", back: "You don't have any control over them."}
:::

:::note
kind: warning
title: Never complete
text: "With rewriting you make a secret hard to find. You never make it unknown. That's why revoking isn't one of several steps but **the** step. Everything else is cosmetics."
:::

So that it doesn't happen: `gitleaks` or something similar as a hook and in the pipeline, **push protection** on GitHub (rejects a push with known kinds of keys), and best of all: short-lived credentials, so that there's hardly anything that could be leaked.

:::video
youtube_id: liCAFV8Rmbs
title: "Removing sensitive information from git history"
channel: Ryan Orsinger
minutes: 7
why: "One pass of rewriting, and why the key has to be changed all the same."
:::

:::think
prompt: |
  Friday, 16:30. A trainee writes to you privately: "I think I pushed the production database's password an hour ago. In our private repository. I've already deleted it with a new commit. Is that OK?" What do you answer, in what order do you act, and what must **not** happen on Monday?
answer: |
  The first sentence of the answer is the most important: **"Well done for telling me straight away."** If they're told off now, next time somebody won't say anything, and then you'll learn of it from the attacker.

  Then: "Deleting isn't enough, it's still in the history. We'll do it together now, it takes half an hour."

  1. **New password** for the database, bring it to the services that need it, check that everything's running. Friday or not. (If this takes half a day by hand: write it down, that's the real finding of today.)
  2. **Is the database reachable from outside?** If it's only from the internal network, the risk's much smaller. Look at the connections of the last hour: unknown addresses?
  3. **Who had access to the repository?** Private doesn't mean harmless: 40 people, the pipeline, three integrated tools.
  4. A short entry: what, when, what was done.
  5. Rewriting the history: no. The password's worthless, and with 40 clones it's not worth the disturbance.

  What must **not** happen on Monday: a round in which the trainee "explains it to everybody". Or a new rule "please be more careful".

  What should happen: why did the production password exist as text on a trainee's laptop at all? The answer to that is the repair: access only through a role with a short validity, the password in a secret store, a scan before the commit. After that even the most tired person can't make this mistake any more.
:::
