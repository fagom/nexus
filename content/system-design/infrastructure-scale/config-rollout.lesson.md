---
title: Configuration for the whole world in ten seconds
level: staff
minutes: 14
summary: A setting that reaches every server within seconds is a wonderful tool, and the fastest way of breaking everything at once.
outcomes:
  - Explain why a configuration change is more dangerous than a new version
  - Distribute settings to very many machines, robustly
  - Assign switches stably to a percentage of users
key_points:
  - A setting is code. It needs review, checking and a step-by-step rollout.
  - Every machine keeps the last good state on its disk. If the distribution fails, everything carries on.
  - Switches are decided on the spot in microseconds, without asking over the network.
  - Whoever was among the first 10% must still be there at 20%.
references:
  - {kind: paper, title: Holistic configuration management at Facebook, url: "https://research.facebook.com/publications/holistic-configuration-management-at-facebook/", source: Meta, minutes: 45, why: "How a company makes thousands of configuration changes daily and what goes wrong in the process, with figures."}
  - {kind: article, title: Cloudflare outage on 18 November 2025, url: "https://blog.cloudflare.com/18-november-2025-outage/", source: Cloudflare, minutes: 15, why: "One generated file became too large and was distributed worldwide. This lesson as a true story."}
  - {kind: docs, title: OpenFeature, url: "https://openfeature.dev/docs/reference/intro", source: OpenFeature, minutes: 8, why: "An open standard for feature flags, so that you're not tied to one provider."}
interview:
  - q: How is a configuration change more dangerous than a deployment?
    level: staff
    a: A new version usually goes through tests, a canary and waves over hours. A setting often goes everywhere in seconds, without anybody having tried it together with the running code. In addition, it can wake up paths in the code that have never run in production. That's why I treat it in the same way, with a type check, a review, a test against the real program and a step-by-step distribution that stops automatically if the error rate rises. Only the emergency switch may be faster.
  - q: What happens if the configuration service is down when a process starts?
    level: staff
    a: The process reads the last good state from the local disk and starts with it. If there's none, because the machine is brand new, it takes the default values delivered with the program. It reports how old its state is, so that we can see if something's been stuck for hours. What must not happen is that processes refuse to start. Then a small failure of the distribution would prevent us from replacing broken servers, and turn into a big one.
---
In the kitchen, there's a new recipe. Before it's on the menu, it's cooked, tasted, and tried on a few guests.

At the same time, someone calls into the kitchen: *"From now on, twice as much salt in everything!"* And everybody does so at once.

The recipe is a new version of your program. The call is a **configuration change**. Which of them has more often ruined the evening?

## The fast way, and why it's needed

Some changes can't wait an hour. Switching off a broken feature. Diverting traffic to another region. Changing a limit during an attack. For that, there's a second way past the deployment: settings that arrive on running servers within seconds.

It's so practical that soon everything goes over it. And then it happens:

:::slides
title: Salt for everybody
nodes:
  d: user 0,1.5 Developer
  s: service 4,1.5 Distribution
  a: server 8.8,0 Europe
  b: server 8.8,1.5 USA
  c: server 8.8,3 Asia
frames:
  - title: "One small change"
    text: "A number goes from 200 to 0, because someone thinks 0 means \"unlimited\". The program sees \"allow zero\"."
    links: ["d ~> s: limit = 0"]
  - title: "Ten seconds later"
    text: Everywhere at the same time. No canary, no waves. It's the fastest distribution mechanism in the company, and it's working perfectly.
    links: ["s ~> a", "s ~> b", "s ~> c"]
    hot: [a, b, c]
  - title: "The same in steps"
    text: First to 1% of the servers. The error rate jumps. **Stop, by itself.** 99% of customers haven't noticed anything.
    links: ["s ~> a: 1%", "a -> s: errors!"]
    hot: [a]
:::

Many of the well-known large outages started exactly like this. In November 2025, a generated file with rules became larger at Cloudflare than the program that read it allowed for. It was distributed worldwide within minutes, and a considerable part of the internet stood still.

:::quiz
questions:
  - q: "Which protection would have helped most in such a case?"
    options: ["A faster distribution", "More servers", "Trying the file out with the real program before distributing it, and then distributing in steps", "Longer passwords"]
    answer: 3
    why: "And in the program itself: if a new configuration can't be read, keep the old one and raise the alarm. Never crash because of it."
:::

## Settings are code

:::order
prompt: The way of a setting into the world
items:
  - "It's in the version control, with a type and permitted values"
  - "A program checks it (limit between 1 and 10,000)"
  - "A second person looks at it"
  - "Try it out with the real program in a test environment"
  - "1% of the servers, a few minutes, compare errors"
  - "Then the rest in waves"
why: "It sounds slow, but it takes perhaps ten minutes, and most of it's automatic. For real emergencies there's a shorter path: switches prepared and tested in advance that can only do one thing, namely switch off."
:::

## To half a million machines

How does a change get to 500,000 servers? If they all asked a database every second, it would be dead.

:::diagram
title: The tree
nodes:
  g: db 0,1.5 Source | versioned
  r: service 4,1.5 Per region
  z: service 8,0 Distributors
  y: service 8,3 Distributors
  h: server 12,1.5 Server | keeps a copy on disk
links: ["g ~> r", "r ~> z", "r ~> y", "z ~> h", "y ..> h"]
caption: "Each level supplies the next. New things are pushed and not asked for. A small helper on each server receives it and saves it to disk."
:::

The point is on the right. On every server, a small **helper** keeps the current state in memory and on the disk. The programs only ever ask *it*. That has two consequences:

- Reading a setting costs microseconds. No network.
- If the entire distribution's down, everything runs on. Only changes are missing for a while.

This is called a **soft dependency**. The tool for distributing changes mustn't be necessary for anything to run.

## Switches for people

A special kind of setting is the **feature flag**: "new checkout for 10% of users". Who are the 10%?

Not random with each click, because then the page would look different each time. Instead: calculate a hash of the **name of the switch and the user ID**. This gives a number between 0 and 99, always the same for Mia. If it's below 10, she sees the new one.

:::cards
title: Details that matter
items:
  - {front: "From 10 to 20%. Does Mia lose the new one?", back: "No. Her number, say 7, is below 10 and also below 20. Only new people are added."}
  - {front: "Why the name of the switch in the hash?", back: "Otherwise, the same 10% would always be the guinea pigs, for every experiment."}
  - {front: "The new thing crashes. How quickly back?", back: "Percentage to 0, everywhere in seconds. No new version needed. That's the greatest benefit."}
  - {front: "The switch has been at 100% for two years.", back: "Remove it. Every old switch doubles the number of paths nobody has tested any more. Give each an expiry date."}
:::

:::sort
prompt: What does it belong in?
buckets: [Configuration, Program code, Secret store]
items:
  - {text: "Time limit for calls to the payment provider", into: Configuration, why: "You want to be able to change it during an outage."}
  - {text: "The formula for calculating VAT", into: Program code, why: "Logic needs tests. Not everything that could be adjustable should be."}
  - {text: "The access key for the database", into: Secret store, why: "Configuration can be read by many and remains in the history."}
  - {text: "Share of users with the new search", into: Configuration, why: "A classic flag."}
:::

:::note
kind: warning
title: Configuration that's grown into a programming language
text: "It starts with a number. Then come conditions, then loops, and one day there are 4,000 lines of YAML that no one can test. If your configuration needs an \"if\" within an \"if\", it wants to be code. Then write it as such, with tests."
:::

:::think
prompt: |
  After a serious outage due to a configuration change, the boss demands: "From now on, every change to the configuration needs the approval of three people and a two-day wait." What do you say?
answer: |
  The reaction is human, and it makes things worse. If the safe way takes two days, people will look for another. Settings get hidden in the code, someone changes something by hand on the server, and in the next emergency the switch that could save you isn't allowed to be touched for two days.

  More approvals are also hardly any use against this kind of mistake. Three people see `limit: 0` and think it looks all right. The mistake wasn't that too few people looked, but that **the change was everywhere before anyone could see its effect**.

  My counterproposal: a machine checks permitted values, and 0 would never have got through. One person reviews it. Then it's distributed in steps, 1%, 10%, 50%, with an automatic stop if errors rise. And the program keeps the old value if it can't do anything with the new one. That takes a quarter of an hour, and would have stopped the outage at 1%.

  I'd bring the boss the calculation too: what would each of the last ten disturbances have done under both sets of rules? That's more convincing than any principle. And emergency switches stay separate, prepared and quick, with a check afterwards.
:::
