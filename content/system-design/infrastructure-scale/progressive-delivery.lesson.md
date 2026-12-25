---
title: Releasing without fear, and when it burns
level: staff
minutes: 16
summary: Most outages are caused by ourselves, through a change. How to put changes into the world so that they can only do little harm, and what to do when they do so all the same.
outcomes:
  - Release a version in waves, with a fair comparison
  - Change a database so that you can always go back
  - Lead an incident calmly
key_points:
  - Damage is the number of those affected times the time until it's reversed. You can make both small.
  - Compare the canary with an equally new control group, and not with yesterday.
  - "Change the database in three steps: add, move over, remove. Never everything at once."
  - First stop the bleeding, and then look for the cause.
references:
  - {kind: article, title: Canarying releases, url: "https://sre.google/workbook/canarying-releases/", source: Google SRE Workbook, minutes: 30, why: "How big, how long, compared with what? The questions that most canaries never answer."}
  - {kind: docs, title: Argo Rollouts, url: "https://argo-rollouts.readthedocs.io/en/stable/", source: Argo, minutes: 12, why: "A tool that does canaries and automatic rollback for Kubernetes."}
  - {kind: article, title: Feature toggles, url: "https://martinfowler.com/articles/feature-toggles.html", source: Pete Hodgson, minutes: 30, why: "The thorough guide to switches, including how to get rid of them again."}
interview:
  - q: Why don't you compare the canary with last week?
    level: staff
    a: Because too many other things are different, the time of day, an advertising campaign, a public holiday. I start two small groups at the same time. One gets the new version and the other the old one, freshly restarted. Both see the same kind of traffic at the same moment. The only difference is the version. The restart matters, because freshly started processes have empty caches and look worse than old ones, whatever the version.
  - q: How do you undo a change to the database schema?
    level: staff
    a: Preferably I don't need to. I split it so that each step works with the old and the new version of the program. First add the new column, then write to both, copy the old data, read from the new one, and only weeks later remove the old. Until the last step, I can go back at any time by simply rolling back the program. The only irreversible step comes when it's been certain for a long time.
---
A tightrope walker doesn't get safer by going up only once a year. They get safer by **practising daily, close to the ground, with a net.**

Many companies do it the other way round. Something went wrong with a release, so from now on there'll only be one every quarter. This contains 400 changes. It goes wrong again, only now nobody knows which of the 400 it was.

## The formula

**Damage = how many are affected × how long.**

That's all. And it immediately shows the two levers: let few see it at first, and be able to go back quickly.

:::slides
title: In waves
nodes:
  d: user 0,1.5 New version
  c: server 4.4,0 Canary | 1%
  k: server 4.4,3 Control | 1%, old
  r: region 9,0 Region 1
  a: region 9,3 All the others
frames:
  - title: "One percent"
    text: The new one goes to 1% of the traffic. At the same time, 1% gets a freshly started **old** version for comparison.
    links: ["d ~> c", "d -> k"]
  - title: "Compare"
    text: "Errors, response time, orders. Is the canary worse than the control? A program decides, by rules agreed beforehand."
    links: ["c ~> k: worse?"]
  - title: "Good → on it goes"
    text: One region, the least important first. Wait, compare. Then the next ones, in ever larger steps.
    links: ["c ~> r", "r ~> a"]
  - title: "Bad → back"
    text: "Automatically, without a meeting. 1% of customers, five minutes. That's a twentieth of a minute for everybody."
    links: ["c ~> d: back"]
    hot: [c]
:::

:::bars
title: Damage of the same bug, in full outage minutes
unit: minutes
caption: "Calculated. Share affected × duration."
items:
  - {label: "All at once, 40 minutes to go back", value: 40}
  - {label: "All at once, 5 minutes to go back", value: 5}
  - {label: "1%, 5 minutes", value: 0.05}
:::

:::quiz
questions:
  - q: "The canary has had 40 requests in ten minutes, without errors. Is that good news?"
    options: ["Yes, on we go", "No, it's bad", "It says almost nothing. An error in one of 200 requests would probably not have been seen", "40 is the required number"]
    answer: 3
    why: "Without enough traffic, a canary only checks whether the program starts at all. Either wait longer, or make its share larger."
  - q: "Which bug doesn't a canary find?"
    options: ["The start page returns errors", "A memory leak that only becomes noticeable after three days", "Response times double", "Orders drop to zero"]
    answer: 2
    why: "That's why the last waves should be hours apart, and why you go on watching after the release."
:::

## Delivered isn't released

Two words that people like to mix up. **Delivering** means that the new code's on the servers. **Releasing** means that people see it.

With a switch (feature flag), you separate the two. The code's been there for days, off. On Tuesday at 10, someone turns it up to 5%. If it goes wrong, you turn it back, in seconds, without a new version. And marketing can determine the moment, without an engineer having to work at midnight.

## The database can't be rolled back

You can swap programs. **Data you can't.** If the new version has renamed a column and the old one's supposed to run again, it'll be looking for a column that no longer exists.

That's why each large change consists of several small ones, and after each, the old *and* the new version work:

:::order
prompt: "The column `name` is to become `first_name` and `last_name`."
items:
  - "Add the new columns, empty"
  - "The program writes to old and new"
  - "Fill in the old rows, in small portions"
  - "The program reads from the new ones"
  - "The program no longer writes to the old one"
  - "Weeks later: delete the old column"
why: "It's called \"expand, migrate, contract\". Six small releases instead of a large one. After each of the first five, you can go back. Only the last is final, and by then it's long been boring."
:::

## When it burns all the same

The telephone rings at 2:40. Orders are failing. What now?

:::compare
title: Two ways through the night
tabs:
  - label: The detective
    text: |
      "Interesting! Where does that come from?" Reads logs, has a theory, tests it. After 50 minutes the cause has been found. For **50 minutes** nobody could order.
  - label: The firefighter
    text: |
      "What was changed last? Undo it." After 6 minutes everything's running again. The cause is looked for tomorrow, awake, with coffee.
:::

**First stop, then understand.** The three most frequent handles are: roll back the last change, turn off the switch, drain the affected region.

And as soon as there are more than two people, somebody has to **lead**, without touching the keyboard themselves:

:::cards
title: Who does what?
items:
  - {front: "Leads", back: "Decides, keeps an overview, asks \"what do we know, what are we trying, who's doing it?\". Doesn't type."}
  - {front: "Works on it", back: "One or two people make changes. Say each one out loud before doing it."}
  - {front: "Speaks to the outside", back: "Every 20 minutes a short message, even if there's nothing new. Keeps the bosses away from the others."}
  - {front: "Writes along", back: "Times and decisions. In the morning, nobody will remember."}
:::

:::sort
prompt: "In the middle of an incident: now or tomorrow?"
buckets: [Now, Tomorrow]
items:
  - {text: "Roll back the version from 2:15", into: Now, why: "The most probable cause and quickly undone."}
  - {text: "Find out why the test missed it", into: Tomorrow, why: "Important, but it doesn't help any customers right now."}
  - {text: "Tell customers what's going on", into: Now, why: "Silence is worse than bad news."}
  - {text: "Ask who approved it", into: Tomorrow, why: "Better not at all. Ask what made it possible."}
:::

:::note
kind: insight
title: The conversation afterwards
text: "After it, everyone sits down together, without looking for a culprit. Not out of kindness, but because otherwise nobody will tell the truth next time. \"Mia pressed the wrong button\" is no result. \"The button for test and for real look the same\" is one, and it can be repaired. Write down three to five improvements, each with a name and a date, and check in a month whether they were done."
:::

:::think
prompt: |
  Your team releases every two weeks, on Thursday evening, with eight people on the phone and a checklist of 60 points. One in four goes wrong. The boss asks whether once a month would be safer. What do you suggest?
answer: |
  Rarer would mean larger. Twice as many changes in one go, twice as many suspects if it goes wrong, and even less practice. The probability of failure per release would rise.

  So the other way, but not from today to tomorrow. First look at the 60 points: which of them does a human do that a machine could do? Most of them. The first aim is a release at the push of a button **and a rollback at the push of a button**, tried out. As long as going back takes an hour, nobody should be releasing more often.

  Then the waves: 5% first, ten minutes, compare the share of errors and orders with the rest, then everybody. That alone would turn most of the bad evenings into a small matter.

  After that, twice a week, during the day, when everybody's there. And later on, whenever something's finished. New things are behind a switch, so that unfinished work doesn't hold anybody up.

  As a measure I'd give the boss four numbers: how often we release, how long a change takes to get to the customer, how many go wrong, and how quickly it's repaired. In good teams, all four improve **together**. That surprises many, and it's the best argument against "once a month".
:::
