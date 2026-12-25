---
title: Before it goes in the shared album
level: beginner
minutes: 10
summary: "Before a photo goes in the office album, a colleague has a look at it. A pull request is this look. How to make one that's reviewed the same day, how to react to comments, and which of the three merge buttons leaves what behind."
outcomes:
  - Go through the whole way from the branch to the merge
  - Write pull requests that are reviewed quickly
  - Give and take feedback
  - Choose merge, squash or rebase
key_points:
  - A pull request isn't Git. It's the hosting service.
  - Small. 200 lines are read, 2,000 are waved through.
  - The description says why, and how it can be checked.
  - Squash gives one commit per pull request.
  - Merged? Delete the branch, fetch main.
references:
  - {kind: docs, title: "Pull requests", url: "https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests", source: GitHub, minutes: 8, why: "The terms: draft, review, checks, merge."}
  - {kind: docs, title: "Small CLs", url: "https://google.github.io/eng-practices/review/developer/small-cls.html", source: Google, minutes: 10, why: "Why small changes are better in every respect, and how to divide a large one."}
  - {kind: docs, title: "GitHub flow", url: "https://docs.github.com/en/get-started/using-github/github-flow", source: GitHub, minutes: 5, why: "The whole way on one page."}
interview:
  - q: What does a good pull request look like?
    level: beginner
    a: "Small, one topic, about 200 lines or fewer. The description says which problem it solves, why like this, and how you can try it out, with a picture if something's visible. The tests are green before I ask for a review. And I've read the diff through myself first, I find most of it then."
  - q: Merge commit, squash or rebase?
    level: intermediate
    a: "Squash gives one commit per pull request on main, clear, and easy to undo. The individual steps are gone. A merge commit keeps all commits and shows that they belonged together, worth it if the commits are carefully made. Rebase gives a straight line with all the commits, without the bracket around them. More important than which one is that the team always uses the same one."
---
Before a photo's stuck in the shared album in the office, a colleague looks at it: "Isn't that upside down?"

A **pull request** (at GitLab: merge request) is this moment. "I've got a branch here. Please look at it, and then fetch it into `main`."

Git itself knows nothing about it. It's a page at GitHub, GitLab or Bitbucket: the diff, comments, automatic tests and a button.

:::slides
title: The whole way
nodes:
  l: panel 0,1.4 Your branch
  s: db 4.6,1.4 Server
  p: doc 9.2,0 Pull request
  c: tool 9.2,2.8 Tests run
  m: lock 13.8,1.4 main | protected
frames:
  - title: "Branch, commit, push"
    text: "`git switch -c fix/tax`, work, `git push -u origin fix/tax`"
    links: ["l ~> s"]
    hot: [s]
  - title: "Open"
    text: "Title, description, who should look at it. At the same time the machine starts: tests, formatting, security."
    links: ["l -> s", "s ~> p", "s ~> c"]
    hot: [p, c]
  - title: "Comments and corrections"
    text: "New commits on the same branch, push. The page updates itself."
    links: ["l ~> s", "s ~> p", "s ~> c"]
    hot: [p]
  - title: "Merge"
    text: "Approved and green: the button. Then delete the branch."
    links: ["p ~> m", "c -> p"]
    hot: [m]
:::

## Small is everything

:::bars
title: What becomes of a pull request
unit: lines
caption: "Not a measurement but experience in a picture: how many lines a person reads attentively in one go."
items:
  - {label: "Read attentively", value: 200}
  - {label: "Skimmed", value: 500}
  - {label: "\"Looks good to me\"", value: 2000}
:::

With 40 lines you get three good comments within the hour. With 2,000 it lies around for four days, and then somebody approves it out of politeness.

:::sort
prompt: "A new export function, 1,800 lines. How do you divide it?"
buckets: [First, Then, Last]
items:
  - {text: "Rename and move existing functions, without a change in behaviour", into: First, why: "Boring to review, and therefore fast. By itself."}
  - {text: "The new calculation with tests, not yet called by anybody", into: Then, why: "May be merged although nobody uses it yet."}
  - {text: "The button in the interface", into: Last, why: "Only now do users see something."}
:::

## The description

```text
## Why
Totals on invoices differ from accounting's by a few paise (#412).

## What
Tax is now rounded once per invoice instead of per line.

## How to check
`pytest tests/test_tax.py`. Or: create an invoice with 3 × ₹33.33,
the total must be ₹117.99.

## Please look closely at
The migration: does it touch old invoices? (It shouldn't.)
```

The last section is worth gold. You know where you're unsure. Tell the others.

:::quiz
questions:
  - q: "You've opened a pull request. What's the first thing you do?"
    options: ["Wait", "Read the diff yourself, as if it were somebody else's", "Ask for approval", "Start the next one"]
    answer: 2
    why: "On the page you see things you overlooked in the editor: the forgotten print, the file that doesn't belong there."
  - q: "`main` has moved on, and your pull request has a conflict. What do you do?"
    options: ["Open a new one", "Force on main", "Wait", "Fetch main into your branch (merge or rebase), resolve it, push"]
    answer: 4
    why: "`git fetch`, `git merge origin/main`, resolve, test, push. The page notices it by itself."
:::

## Three buttons

:::compare
title: What's on main afterwards?
tabs:
  - label: Merge commit
    text: |
      All your commits, plus one "Merge pull request #412".

      Complete. If the individual commits are "wip", "fix", "fix2", it's complete rubbish.
  - label: Squash and merge
    text: |
      **One** commit with everything. `Round tax per invoice (#412)`.

      Tidy, easy to undo. The most common choice in teams with small pull requests. The message comes from the title, so write a good one!
  - label: Rebase and merge
    text: |
      All your commits one after the other, in a straight line, without a merge commit.

      Good if every single one is carefully made and works.
:::

Git doesn't notice after a squash that your local branch has been merged (it's a new commit with a different hash). That's why `git branch -d` complains, and `-D` is right here.

## Giving and taking feedback

:::cards
title: Four things that make reviews pleasant
items:
  - {front: "Ask instead of ordering", back: "\"What happens here with an empty list?\" instead of \"This is wrong\"."}
  - {front: "Say how important it is", back: "\"Nit:\" for trifles. So nobody waits because of a comma."}
  - {front: "Machines do the machine's part", back: "Formatting, unused variables, types. Nobody should have to write a comment about that."}
  - {front: "Answer every comment", back: "\"Done\" or \"I've left it, because …\". Both are fine. Silence isn't."}
:::

:::note
kind: insight
title: Code from an agent
text: "If a coding agent wrote it, it's still **your** pull request. Read it before you ask others to. It says so in the description, and the tests show that it does what it should. A review is a favour from a person. Don't give them something you haven't read yourself."
:::

:::order
prompt: "After the merge"
items:
  - "Delete the branch on the server (button or automatic)"
  - "`git switch main`"
  - "`git pull --prune`"
  - "`git branch -D fix/tax`"
  - "Look: does it work in production?"
why: "The last step belongs to it. Merged isn't finished, only used is finished."
:::

:::video
youtube_id: nCKdihvneS0
title: "How to create a pull request in 4 min | GitHub for Beginners"
channel: GitHub
minutes: 4
why: "Once through the page, with every click."
:::

:::think
prompt: |
  In your team pull requests lie around for three days on average until somebody looks at them. All are annoyed. Somebody suggests: "Let's do away with reviews." What would you try first?
answer: |
  First understand **why** they lie around. Look at the last twenty: how large, when opened, when first looked at?

  Usually you'll find a circle: reviews take long → so people put more into one pull request, "so that it's worth it" → it gets larger → nobody feels like it → takes even longer.

  Break it at the easiest place, the **size**:

  1. An agreement: over 400 lines, the author has to say why. (Not a ban, only a question.)
  2. Two fixed times a day, for instance at 11 and at 4: everybody looks at the open ones for 15 minutes. A review is work and not an interruption of work.
  3. One person named instead of "the team". If everybody's meant, nobody feels meant.
  4. Everything that a machine can say, a machine says. Then what's left for people is the interesting part.
  5. For small, harmless things (typing errors, texts): may be merged without waiting, a look afterwards is enough.

  Measure "time to the first reaction", and make it visible. From three days to four hours is realistic.

  Doing away with reviews altogether? There are teams that work well like that, but they've put something in its place: working in pairs, very good tests, and quick rolling back. Without that, you'd only be moving the finding of mistakes from the colleague to the customer.
:::
