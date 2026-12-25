---
title: Traffic rules for a team
level: advanced
minutes: 11
summary: "Git allows everything, like an empty field without roads. As soon as several people drive on it, you need rules. Three have become established. Which suits you depends mainly on one question: how often do you deliver?"
outcomes:
  - Compare trunk-based, GitHub flow and Git flow
  - Choose by release rhythm
  - Hide unfinished work without a branch
  - Cut and repair a version
key_points:
  - The longer a branch lives, the more expensive the merge.
  - A web application that's constantly delivered needs main and short branches.
  - Several supported versions need release branches.
  - Feature flags separate merging from switching on.
  - Tag what's been delivered.
references:
  - {kind: docs, title: "Trunk Based Development", url: "https://trunkbaseddevelopment.com", source: Paul Hammant, minutes: 15, why: "The reference for the simplest model, with variants for small and large teams."}
  - {kind: docs, title: "GitHub flow", url: "https://docs.github.com/en/get-started/using-github/github-flow", source: GitHub, minutes: 5, why: "Short branches plus a pull request, on one page."}
  - {kind: article, title: "A successful Git branching model", url: "https://nvie.com/posts/a-successful-git-branching-model/", source: Vincent Driessen, minutes: 15, why: "The original for Git flow. Read the note from 2020 at the top: for web applications, the author now recommends something simpler."}
interview:
  - q: Which branching strategy would you choose for a SaaS product?
    level: advanced
    a: "Trunk-based with short branches, one or two days, a pull request, squash into main, and every commit on main can be delivered. Unfinished things are behind feature flags. There's only one version in production, so I don't need release branches. The condition for it is good tests and a quick way back. Git flow is for products with several supported versions, such as apps on customers' servers."
  - q: What are the disadvantages of feature flags?
    level: advanced
    a: "Each one doubles the possible states, nobody tests all the combinations. Old flags stay lying around and at some point are switched by mistake. So every flag gets an owner and a date for removal, and removing it is part of the task. For database changes a flag alone isn't enough, there the old and the new must fit the same schema."
---
Git's an empty field. You can drive anywhere. As long as you're alone, that's wonderful. With eight people you need roads and an agreement on which side to drive.

Three sets of traffic rules have established themselves:

:::compare
title: Three models
tabs:
  - label: Trunk-based
    text: |
      One line: `main`. Everybody merges **at least once a day**, from tiny branches or even directly.

      What isn't finished is in there switched off.

      Needs: very good tests, small steps.
  - label: GitHub flow
    text: |
      `main` can always be delivered. For each task a branch, a pull request, merge, deliver.

      Practically the same, with a somewhat longer breath: days rather than hours.

      Needs: quick reviews.
  - label: Git flow
    text: |
      `main` for what's been delivered, `develop` for what's coming, plus `feature/*`, `release/*`, `hotfix/*`.

      Many lanes, many merges.

      Good for: products with version numbers and several versions at the customers'.
:::

## What's decisive

Not taste, but: **how often do you deliver, and how many versions are living at the same time?**

:::sort
prompt: Which suits?
buckets: [One line, Release branches]
items:
  - {text: "A web shop, several deliveries a day", into: One line, why: "There's only one version: the one in production."}
  - {text: "Software that customers install, 3.x and 4.x are looked after", into: Release branches, why: "A repair for 3.8 needs a place."}
  - {text: "A mobile app, every two weeks into the store", into: Release branches, why: "But short ones: cut on Monday, only repairs, gone after publication. Otherwise one line."}
  - {text: "An internal service of three people", into: One line, why: "Anything else would be bureaucracy."}
:::

The author of Git flow himself wrote a note above his article in 2020: whoever delivers continuously should take something simpler.

## Why short branches

Two people each change something every day. After a day, two changes can collide. After ten days, every one of 10 with every one of 10.

:::bars
title: Possible collisions between two branches
unit: pairs
caption: "One change per side and day. A simplification, but the shape is right: it grows with the square."
items:
  - {label: "1 day", value: 1}
  - {label: "3 days", value: 9}
  - {label: "10 days", value: 100}
  - {label: "20 days", value: 400}
:::

:::quiz
questions:
  - q: "A new checkout takes six weeks. How do you do it without a six-week branch?"
    options: ["Not possible", "Work faster", "Merge in small pieces, hidden behind a feature flag. Users go on seeing the old one", "Three branches"]
    answer: 3
    why: "The code's in production, but switched off. At the end you switch it on for 1% first."
  - q: "What's the actual effect of long branches on the team?"
    options: ["Problems are only noticed at the end, when everything comes together at once", "More space on the disk", "More commits", "None"]
    answer: 1
    why: "\"Integration hell\". The pain doesn't disappear if you put it off, it grows."
:::

## Merged isn't switched on

:::slides
title: Feature flag
nodes:
  c: server 0,1.6 Code in production | old and new
  f: lock 5,1.6 Flag
  a: panel 10,0 Old checkout
  n: panel 10,3.2 New checkout
frames:
  - title: "Week 1 to 5"
    text: "The new one is growing in main, piece by piece, reviewed and tested. Nobody sees it."
    links: ["c -> f", "f ~> a: 100%"]
    hot: [a]
  - title: "Week 6: us"
    text: "Switched on for the team only."
    links: ["c -> f", "f ~> a: customers", "f ~> n: team"]
    hot: [n]
  - title: "1%, 10%, 50%"
    text: "Watch the numbers. Something's wrong? Switch it off, in seconds, without delivering."
    links: ["c -> f", "f ~> a: 90%", "f ~> n: 10%"]
    hot: [f]
  - title: "100%, and tidy up"
    text: "**Remove the old one and the flag.** Otherwise in two years there are 80 switches that nobody dares to touch."
    links: ["c ~> n"]
    hot: [n]
:::

## Cutting and repairing a version

```text
$ git tag -a v1.4.0 -m "Release 1.4.0"
$ git switch -q -c release-1.4 v1.4.0
$ git cherry-pick -x main~1 >/dev/null
$ git tag -a v1.4.1 -m "Release 1.4.1"
$ git log --oneline --graph --all
* 1be8591 (HEAD -> release-1.4, tag: v1.4.1) Round tax per invoice
| * f178d70 (main) Improve search
| * d88b078 Round tax per invoice
| * 3f9fb62 Add search
|/  
* e84976d (tag: v1.4.0) Add the cart
* 50b5dc7 Add the shop
$ git describe main
v1.4.0-3-gf178d70
```

:::cards
title: Tags
items:
  - {front: "With `-a`", back: "Has author, date and message. For versions always this one."}
  - {front: "Never move them", back: "If v1.4.0 was wrong: v1.4.1. Others have already built on the old one."}
  - {front: "`git push --follow-tags`", back: "Tags aren't pushed by themselves."}
  - {front: "`git describe`", back: "\"Three commits after v1.4.0\": good for the version number in a build."}
:::

:::order
prompt: "A bug in 1.4, main is already far ahead"
items:
  - "Repair it on `main`, with a test"
  - "`git cherry-pick -x` to `release-1.4`"
  - "Tests on the release branch"
  - "Tag `v1.4.1`"
  - "Deliver"
why: "First main: otherwise the bug's back with 1.5."
:::

:::note
kind: tip
title: The rules on one page
text: "Write it down: what the main branch is called, how branches are named, which merge button, who may approve, how you deliver, how you roll back. And then **let the server check it** (branch protection, required tests, only this one merge button). A rule that somebody has to remember isn't one."
:::

With many people, a **merge queue** (GitHub, GitLab) is added: approved pull requests queue up, each is tested **together with those in front of it** before it goes in. This prevents two that are each green from being red together.

:::video
youtube_id: sNCg8Phfv90
title: "Trunk Based Development Explained: From Development to Deployment"
channel: Coding with Aman
minutes: 6
why: "The way of a change with one line, right up to the delivery."
:::

:::think
prompt: |
  A team of 9 uses Git flow for a web application. Delivery every three weeks, the merge from `develop` to `main` always takes a day and ends with bugs. The boss says: "From tomorrow trunk-based." What would go wrong tomorrow, and which way would you suggest?
answer: |
  Tomorrow this would go wrong: there are 14 open feature branches, some of them weeks old. The tests take 50 minutes and flicker, so nobody can merge several times a day. And delivery takes somebody half a day by hand. Trunk-based would then be: everybody throws half-finished things onto main, and it's broken all the time.

  The model isn't the cause but a **consequence**. They only deliver every three weeks because it hurts. So reduce the pain, in this order:

  1. **Tests under 10 minutes and reliable.** Remove or repair the flickering ones, run in parallel. Two weeks. Helps under any model.
  2. **Deliver at the touch of a button**, and roll back as well.
  3. **Deliver every week**, then twice a week. The merge from `develop` gets smaller by itself, and less frightening.
  4. **An agreement**: no branch older than three days. For the current large ones: cut up, behind a flag.
  5. Once `develop` and `main` are practically always the same, somebody will ask: "What do we need two for?" **Then** do away with `develop`. It'll be a formality.

  That's perhaps three months. After each step the team is better off than before, even if you stop there.

  To the boss: "The aim's right. If we do it tomorrow, we'll have a broken main for a month and go back again, and then nobody will want to hear about it for two years. I'd like to begin with the tests on Monday. You'll see it from this number: days from the commit to production. Today 14. In three months 1."
:::
