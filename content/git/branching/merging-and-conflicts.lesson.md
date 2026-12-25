---
title: Two cooks, one recipe book
level: beginner
minutes: 10
summary: "One improves the soup, the other the dessert: easy to combine. Both rewrite the same line about salt: now somebody has to decide. A conflict isn't an error but a question. How to read it, answer it, and stop when it gets too much."
outcomes:
  - Tell a fast-forward from a real merge
  - Read conflict markers
  - Resolve a conflict or abort
  - Prevent quiet conflicts
key_points:
  - Git compares both sides with the common ancestor.
  - Only if both change the same place does it ask you.
  - Read what both sides wanted before you choose.
  - git merge --abort always takes you back.
  - No conflict doesn't mean that it works. Run the tests.
references:
  - {kind: docs, title: "Basic Branching and Merging", url: "https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging", source: Pro Git, minutes: 15, why: "Both kinds of merge and a conflict, step by step."}
  - {kind: docs, title: "git merge", url: "https://git-scm.com/docs/git-merge", source: Git, minutes: 10, why: "The section \"How conflicts are presented\" also explains the diff3 style."}
  - {kind: article, title: "Confusing git terminology", url: "https://jvns.ca/blog/2023/11/01/confusing-git-terminology/", source: Julia Evans, minutes: 15, why: "\"Ours\" and \"theirs\", HEAD, \"up to date\": the words that mislead everybody."}
interview:
  - q: How does a three-way merge work?
    level: intermediate
    a: "Git looks for the common ancestor of both branches, the merge base. Then for each place it compares both sides with it. If only one side changed something, that's taken. If both changed it in the same way too. Only if both changed the same place differently is there a conflict. Without the ancestor, you couldn't tell whether a line was added on one side or deleted on the other."
  - q: What do you do about a conflict that you don't understand?
    level: beginner
    a: "First understand what both sides wanted, git log --merge shows the commits involved, and with the zdiff3 style I also see the original text. If it's somebody else's change, I ask them. And if it gets too much, git merge --abort, nothing's happened then. What I don't do is simply take my side so that the markers are gone."
---
Two cooks each take a copy of the same recipe book on Monday. One improves the soup, the other the dessert. On Friday they put it together: no problem, different pages.

But both also rewrote the line about the salt. One: "2 spoons", the other: "1 spoon, plus lime". No program in the world can know which tastes better. **One of them has to decide.**

That's all a conflict is.

## Two kinds of merge

:::compare
title: Does something have to be combined at all?
tabs:
  - label: Fast-forward
    text: |
      `main` has stood still since you branched off. Then the label's simply moved forward. No new commit, no conflict possible.
  - label: Real merge
    text: |
      Both sides have moved on. Git combines, and creates a commit with **two parents**.
:::

:::slides
title: The three-way merge
nodes:
  o: note 0,1.6 Original | salt 1, sugar 2
  a: note 5,0 main | salt 1, sugar 3
  b: note 5,3.2 soup | salt 2, sugar 2
  m: note 10,1.6 Merge | salt 2, sugar 3
frames:
  - title: "Find the common origin"
    text: "The last commit that both have in common (*merge base*)."
    links: ["a -> o", "b -> o"]
    hot: [o]
  - title: "Compare each side with it"
    text: "`main` changed the sugar, `soup` the salt."
    links: ["a ~> o: sugar 2 → 3", "b ~> o: salt 1 → 2"]
    hot: [a, b]
  - title: "Take over both changes"
    text: "Each place was only touched by one side. Clear."
    links: ["m ~> a", "m ~> b", "a -> o", "b -> o"]
    hot: [m]
:::

Without the original, Git would only see "salt 1" and "salt 2", and wouldn't know which one's newer. That's why it's called **three**-way.

## A conflict

```text
$ git merge lime
Auto-merging soup.txt
CONFLICT (content): Merge conflict in soup.txt
Automatic merge failed; fix conflicts and then commit the result.
$ cat soup.txt
water: 1 litre
<<<<<<< HEAD
salt: 2 spoons
||||||| ddae7d6
salt: 1 spoon
=======
salt: 1 spoon, plus lime
>>>>>>> lime
```

:::cards
title: How to read it
items:
  - {front: "`<<<<<<< HEAD`", back: "From here: how it is on **your** current branch."}
  - {front: "`||||||| …`", back: "How it was **originally**. Only with the setting `merge.conflictStyle zdiff3`. It's worth it: this way you see what each side has *changed*."}
  - {front: "`=======`", back: "The dividing line."}
  - {front: "`>>>>>>> lime`", back: "Up to here: how it is on the branch that you're fetching in."}
:::

The original was "1 spoon". We made 2 of it (too bland). The other side added lime. So what do both **want**? More taste. Perhaps the answer's neither A nor B but: "2 spoons, plus lime". Or: "Taste first".

Write what's right, remove all the markers, and tell Git that it's done:

```text
$ printf 'water: 1 litre\nsalt: 2 spoons, plus lime\n' > soup.txt
$ git add soup.txt
$ git commit --no-edit
[main 3e025be] Merge branch 'lime'
$ git log --oneline --graph
*   3e025be (HEAD -> main) Merge branch 'lime'
|\  
| * a25375f (lime) Add lime
* | 804d95e More salt
|/  
* ddae7d6 Add the soup
```

:::quiz
questions:
  - q: "In the middle of a merge with 14 conflicts, you realise you're too tired. What now?"
    options: ["Take \"ours\" everywhere", "Delete the folder", "Commit with the markers", "git merge --abort: everything's as it was before"]
    answer: 4
    why: "Nothing's lost. Carry on tomorrow, or with the person who wrote the other side."
  - q: "Merge without a conflict. Is everything all right?"
    options: ["Yes, Git checked it", "Yes, if it's a fast-forward", "Not certain: Git compares text, not meaning. Only the tests tell you", "No, never"]
    answer: 3
    why: "One side renames `price()` to `total()`, the other adds a new call of `price()` in another file. No conflict, but broken."
:::

:::order
prompt: "Resolve a conflict"
items:
  - "`git status`: which files?"
  - "For each place: what did both sides want?"
  - "Write the right version, remove the markers"
  - "`git diff`: any marker left over?"
  - "Run the tests"
  - "`git add`, `git commit`"
why: "Step 2 is the work. Everything else is typing."
:::

:::note
kind: warning
title: "\"Ours\" and \"theirs\""
text: "With `git checkout --ours file` or `--theirs` you take one side completely. With a merge, *ours* is the branch you're on. With a **rebase** it's the other way round, because there your commits are laid on top of the others. Hence always look at the result instead of relying on the word."
:::

## Fewer conflicts

:::sort
prompt: "Does it bring more or fewer conflicts?"
buckets: [Fewer, More]
items:
  - {text: "Small branches, merged after a day", into: Fewer, why: "Little time in which others change the same thing."}
  - {text: "Reformatting the whole project in passing", into: More, why: "Collides with everything that's currently open. Announce it, do it once, by itself."}
  - {text: "Fetching main into the branch every day", into: Fewer, why: "Five small questions instead of one large one."}
  - {text: "Everybody appends to the end of the same file", into: More, why: "Always the same line. Sort alphabetically, or one file each."}
:::

For lock files (`package-lock.json`) there's nothing to resolve by hand: take one side and have the package manager create it anew.

And if you have to resolve the same conflict several times: `git config --global rerere.enabled true`. Git remembers your answer and uses it the next time by itself.

:::video
youtube_id: DloR0BOGNU0
title: "Never fear merge conflicts again - git merge/pull tutorial"
channel: Philomatics
minutes: 5
why: "A conflict from appearing to being resolved, without any drama."
:::

:::think
prompt: |
  In a merge there's this conflict: on `main`, somebody changed `limit = 100` to `limit = 500`, message: "Raise limit, customer X can't import". You had changed it to `limit = 50`, because the service crashed with 100. Which do you take?
answer: |
  Neither, at first. The conflict has told you something you'd never have learned otherwise: **two people have opposite reasons**, and both are real.

  If you take 50: customer X can't work. If 500: the service crashes, probably even sooner. If you choose the average, 275, neither problem is solved, and it looks as if it were.

  1. Find out who and why: `git log --merge -p`, or `git blame main -- config.py`.
  2. Talk. Two minutes: "I set it to 50 because of the crash, you need 500, how do we get both?"
  3. A solution then usually lies on a different level: import in blocks of 50, so customer X can import any amount and memory stays small. Or the limit per customer.

  For this moment: if main is already in production, you can keep 500 so as not to disturb anybody, and solve the crash separately. Whatever you do, write in the merge commit **why**.

  A conflict is the cheapest place for such a contradiction to come out. If both had changed different lines (one the limit, the other the memory), Git would've merged it without a word, and you'd have learned of it from the crash in the night.
:::
