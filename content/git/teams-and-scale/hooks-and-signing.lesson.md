---
title: The doorman and the seal
level: advanced
minutes: 10
summary: "A doorman checks everybody at the entrance: ticket, bag, shoes. That's a hook. And a seal on the letter shows that it really comes from who it says. Without one, anybody can commit under your name, it takes five seconds. Both have limits you should know."
outcomes:
  - Write a hook and share it with the team
  - Know what belongs in a hook and what in the pipeline
  - Commit under somebody else's name (as a warning)
  - Sign commits
key_points:
  - A hook is a script. An exit code other than 0 stops it.
  - Hooks aren't cloned along, and --no-verify gets round them.
  - What must hold is checked on the server.
  - The author in a commit is just text. Only a signature proves something.
  - SSH keys are enough for signing.
references:
  - {kind: docs, title: "Git Hooks", url: "https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks", source: Pro Git, minutes: 12, why: "All the hooks, when they run, and what they're good for."}
  - {kind: docs, title: "pre-commit", url: "https://pre-commit.com/", source: pre-commit, minutes: 10, why: "The most widespread tool for sharing hooks in a team, for all languages."}
  - {kind: docs, title: "About commit signature verification", url: "https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification", source: GitHub, minutes: 6, why: "What \"Verified\" means, with GPG, SSH and S/MIME."}
interview:
  - q: Should tests run in a pre-commit hook?
    level: intermediate
    a: "Only what takes a second or two and concerns the changed files: formatter, linter, search for secrets. If a hook takes a minute, everybody uses --no-verify, and then it's useless. The complete tests belong in the pipeline, and there they're binding, since local hooks can always be bypassed."
  - q: What does a signed commit prove?
    level: advanced
    a: "That whoever had the private key created exactly this commit, content and history included. Not that the person is who they say, for that the key has to be assigned to somebody, on GitHub through the account. And not that the code is good. Without a signature, the author's only a text field that anybody can fill in."
---
At the entrance to the club stands a doorman. Ticket? Bag? You're not wearing those shoes in here. He doesn't judge whether you're a good person. He checks three things, quickly, for everybody the same.

## A script at the door

A **hook** is a script that Git runs at a certain point. If it ends with something other than 0, Git stops.

```text
$ mkdir -p .githooks
$ printf '%s\n' '#!/bin/sh' 'if git diff --cached | grep -qE "^\+.*(AKIA[A-Z0-9]{16}|BEGIN .*PRIVATE KEY)"; then' '  echo "That looks like a secret. Commit stopped."; exit 1' 'fi' > .githooks/pre-commit
$ chmod +x .githooks/pre-commit
$ git config core.hooksPath .githooks
$ echo 'key = AKIAIOSFODNN7EXAMPLE' > config.txt
$ git add config.txt
$ git commit -m "Add config"
That looks like a secret. Commit stopped.
```

(The key is the well-known example from Amazon's documentation and not a real one.)

:::slides
title: Where doormen stand
nodes:
  a: panel 0,1.4 git commit
  b: lock 4.4,1.4 pre-commit | quick checks
  c: lock 8.8,1.4 commit-msg | the message
  d: lock 13.2,1.4 pre-push | before sending
  e: tool 17.6,1.4 Pipeline | on the server
frames:
  - title: "pre-commit"
    text: "Formatting, linter, secrets. Under two seconds, only the changed files."
    links: ["a ~> b"]
    hot: [b]
  - title: "commit-msg"
    text: "Is the message right? `feat:`, `fix:`, not longer than 72 characters."
    links: ["a -> b", "b ~> c"]
    hot: [c]
  - title: "pre-push"
    text: "Something that may take 20 seconds: types, quick tests."
    links: ["a -> b", "b -> c", "c ~> d"]
    hot: [d]
  - title: "The one that counts"
    text: "The first three stand **with you** and can be bypassed. This one can't."
    links: ["a -> b", "b -> c", "c -> d", "d ~> e"]
    hot: [e]
:::

## Two weaknesses

:::cards
title: What everybody learns at some point
items:
  - {front: "They don't travel", back: "`.git/hooks` isn't cloned along. For good reason: otherwise cloning a foreign repository would run foreign programs on your computer."}
  - {front: "They can be skipped", back: "`git commit --no-verify`. Always, for everybody."}
:::

Sharing them works like this: a folder `.githooks` in the project (committed), and everybody once types `git config core.hooksPath .githooks`. Or a tool that takes care of it: **pre-commit** (Python world, all languages), **Husky** or **Lefthook** (JavaScript).

:::sort
prompt: "Local hook or pipeline?"
buckets: [Hook, Pipeline]
items:
  - {text: "Format the changed files", into: Hook, why: "Half a second, saves a round."}
  - {text: "All 3,000 tests", into: Pipeline, why: "In a hook everybody would use --no-verify."}
  - {text: "Search for secrets", into: Hook, why: "The only place where it's not too late yet. And **additionally** in the pipeline."}
  - {text: "\"Only with two approvals\"", into: Pipeline, why: "A rule of the server, branch protection."}
:::

:::quiz
questions:
  - q: "Your hook takes 40 seconds. What will happen?"
    options: ["The quality increases", "Nothing", "After a week everybody uses --no-verify, also for what's important", "Git aborts"]
    answer: 3
    why: "A doorman who searches everybody for ten minutes stands in front of an empty club, or at a door nobody uses."
  - q: "What's a pre-commit hook good for if the pipeline checks everything anyway?"
    options: ["You learn of it in 1 second instead of in 8 minutes, and before it's in the history", "Nothing", "Security", "Statistics"]
    answer: 1
    why: "The hook is a courtesy to you. The pipeline is the rule for all."
:::

## Who was that?

Watch this:

```text
$ git reset -q
$ git -c user.name="Linus Torvalds" -c user.email=torvalds@example.com commit -q --allow-empty -m "Looks good to me"
$ git log -1 --format='%an <%ae>: %s'
Linus Torvalds <torvalds@example.com>: Looks good to me
```

That's all it takes. Author and email are **text fields**. GitHub even shows the picture belonging to the address. This isn't a bug: Git has never claimed that it checks this.

A **signature** is a seal: only whoever has the private key can make it, and if a single letter's changed, it breaks.

It's become simple: the SSH key you use for pushing is enough.

```text
$ ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
$ git config gpg.format ssh
$ git config user.signingkey ~/.ssh/id_ed25519.pub
$ git config commit.gpgsign true
$ echo "asha@example.com $(cat ~/.ssh/id_ed25519.pub)" > ~/.ssh/allowed_signers
$ git config gpg.ssh.allowedSignersFile ~/.ssh/allowed_signers
$ git commit -q --allow-empty -m "Signed for once"
$ git log -2 --format='%G?  %an: %s'
G  Asha Rao: Signed for once
N  Linus Torvalds: Looks good to me
```

`G` = good, `N` = none. On GitHub, you add the public key as a "Signing Key", and then it says **Verified**.

(For the example, the key has no password. Yours should have one.)

:::compare
title: What a signature says
tabs:
  - label: It says
    text: |
      Whoever has this key made this commit, exactly like this.
  - label: It doesn't say
    text: |
      That the code's good. That the person wasn't in a hurry. That nobody has stolen the laptop.
  - label: Merged with the button
    text: |
      With squash on GitHub a new commit's created, and **GitHub** signs it. Your signature remains on the branch. "Verified" on main therefore often means: "came through a pull request".
:::

:::order
prompt: "Introduce it in the team"
items:
  - "Pipeline first: what counts is checked there"
  - "Hooks as a help, quick, with an easy setup"
  - "Signing as a recommendation, with instructions for five minutes"
  - "Once everybody has it: make it mandatory on main"
why: "If you begin with the obligation, on Monday nobody will be able to work."
:::

:::note
kind: insight
title: When is signing worth it?
text: "For open source, for anything that others install, and where auditors ask. For an internal team of five, protected branches and two-factor login achieve more. But it costs five minutes, once, and after that you don't notice it any more."
:::

:::video
youtube_id: r_le07f_rfQ
title: "Git Hooks: We're Not Using Them Enough!"
channel: ArjanCodes
minutes: 4
why: "Quick examples of what a hook can take off your hands."
:::

:::think
prompt: |
  A colleague suggests: "In the pre-commit hook, an AI agent should read the diff and stop the commit if it finds something bad." What do you like about it, what doesn't work, and where would you put it instead?
answer: |
  What's good: a second pair of eyes that never gets tired, and earlier than any review. The idea is right. The **place** isn't.

  - **Time.** A sensible look at a diff takes 20 seconds to several minutes. As a gate in front of every commit, it destroys exactly the habit we want: small and often.
  - **It isn't deterministic.** The same diff, today stopped, tomorrow not. A doorman has to be predictable, otherwise nobody takes him seriously. For hard rules you want something that always gives the same answer.
  - **False alarms** stop work, and after the third, it's `--no-verify`. Then the search for secrets is gone too.
  - **Half-finished things.** A "wip" is allowed to be bad.

  Where instead:

  1. **On the pull request**, as comments, not as a gate. It may take three minutes, the author's doing something else, and people see what it found and decide.
  2. **By choice, before pushing**: a command `review` that you call when you want to.
  3. In the hook remains what's quick and unambiguous: formatter, secrets, forgotten conflict markers.

  And if the agent finds the same type of mistake for the third time: **make a rule** of it, a linter check or a test. Then it's caught in 0.1 seconds, always, for nothing. A good use of the clever tool is to feed the simple one.
:::
