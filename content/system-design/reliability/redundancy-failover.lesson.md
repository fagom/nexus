---
title: Redundancy and failover
level: intermediate
minutes: 15
summary: Two of everything sounds safe. Until both hang on the same thing, or nobody has ever tried switching over.
outcomes:
  - Convert nines into minutes, and calculate chains
  - Find shared weak points that a diagram conceals
  - Compare standby and joint operation
key_points:
  - What counts isn't how many copies there are, but what they have in common.
  - In a chain, failures add up. Three parts at 99.9% make 99.7% together.
  - A system that has to do something complicated in an emergency will fail then.
  - A failover that hasn't been practised is a hope and not a plan.
references:
  - {kind: article, title: Summary of the Amazon DynamoDB service disruption, url: "https://aws.amazon.com/message/101925/", source: AWS, minutes: 15, why: "The outage of October 2025, told by those responsible. Two redundant processes got in each other's way."}
  - {kind: article, title: Cloudflare outage on November 18 2025, url: "https://blog.cloudflare.com/18-november-2025-outage/", source: Cloudflare, minutes: 15, why: "A file grew too large, and all the servers failed in the same way. Redundancy was of no help."}
  - {kind: article, title: Static stability using Availability Zones, url: "https://aws.amazon.com/builders-library/static-stability-using-availability-zones/", source: Amazon Builders' Library, minutes: 20, why: "The principle of not having to do anything new in an emergency."}
interview:
  - q: How do you get from 99.9 to 99.99 percent?
    level: intermediate
    a: From about 43 minutes a month to just over 4. That means that no person can be involved, because nobody wakes up, logs in and understands the problem in four minutes. So failures must be noticed and bypassed automatically. I'd need at least three independent zones, no deployment that reaches everybody at once, since changes cause most outages, and few dependencies that are worse than my target. And I'd ask whether the users need it, because it costs a lot.
  - q: Active-passive or active-active?
    level: advanced
    a: Active-passive is simpler, because only one side writes. The weak point is the standby, which hasn't been tested under real load and may have the wrong configuration. In active-active both sides serve users all the time, so I know that they work, and a failure only means more load. In return I need spare capacity on both and an answer to simultaneous changes of the same data. A good middle way is to have all sites serve reads and to switch writing regularly.
---
A restaurant has two ovens, in case one breaks. One evening, both are cold.

They were both connected to the same gas pipe.

This is the most frequent mistake with redundancy. **You count the copies and overlook what they have in common.**

## What do the nines mean?

Availability is given in percent, and the numbers all look alike. Converted, they don't.

:::bars
title: Permitted downtime in a 30-day month
unit: minutes
caption: "30 days are 43,200 minutes. Each further nine leaves a tenth."
items:
  - {label: "99%", value: 432}
  - {label: "99.9%", value: 43}
  - {label: "99.95%", value: 21.6}
  - {label: "99.99%", value: 4.3}
:::

At 43 minutes, a person can still be woken up and help. At 4.3 that's out of the question. Between the two there's not "a little more effort" but **a different way of building**.

And parts add up. If a request needs service A **and** B **and** C, all three have to work: 0.999 × 0.999 × 0.999 = 0.997. Three good parts make a chain with **two hours** of downtime a month.

:::quiz
questions:
  - q: "Your service promises 99.99%, but needs a payment service with 99.9% for every request. What's true?"
    options: ["It's fine, yours is better", "The two are averaged", "99.99% applies to you and 99.9% to them, so everyone is happy", "You can't keep the promise, unless you manage without the payment service for a while"]
    answer: 4
    why: "Your availability can't be better than that of what you absolutely need. The way out is to need it less absolutely, for instance by accepting the order and charging later."
  - q: "Two servers, each available 99% of the time, and one is enough. How available are the two, if their failures are **independent**?"
    options: ["99.99%", "98%", "99%", "99.5%"]
    answer: 1
    why: "Both have to be down at the same time: 0.01 × 0.01 = 0.0001. The whole beauty of redundancy lies in the word *independent*, and that's precisely where it fails in practice."
:::

## What do they have in common?

Independence has to be sought layer by layer. Two processes on one computer share the computer. Two computers in a rack share the power strip. Two racks share the building.

:::slides
title: Redundant, isn't it?
nodes:
  l: lb 0,1.5 Load balancer
  a: server 4.6,0 Shop | zone 1
  b: server 4.6,3 Shop | zone 2
  c: doc 9.8,0 Configuration
  d: db 9.8,3 Database | zone 1
frames:
  - title: "Looks good"
    text: Two servers in two separate data centres. If a building burns down, the other one stays.
    links: ["l ~> a", "l ~> b"]
  - title: "One database"
    text: It's in zone 1. If zone 1 fails, server 2 is running but has nothing to read. The second zone was for show.
    links: ["a -> d", "b -> d"]
    hot: [d]
  - title: "One configuration"
    text: Both load the same file. If it's faulty, both fail, at the same second, in the same way.
    links: ["c ~> a", "c ~> b"]
    hot: [c]
  - title: "One deployment"
    text: Both get the new version at noon. It has a bug. Redundancy protects against defects, and not against doing the same wrong thing everywhere.
    links: ["l ..> a", "l ..> b"]
    hot: [a, b]
:::

The last two slides aren't invented. In November 2025, a large part of the web wasn't reachable for hours, because at Cloudflare a file with rules had suddenly doubled in size and exceeded a fixed limit in the software. The file was distributed to **all** servers within minutes. Thousands of machines around the world, and all had the same problem at the same time.

So the lesson isn't "even more servers". It's **never change everything at once**.

:::cards
title: What do these two have in common?
items:
  - {front: "Two database servers in two zones", back: "Perhaps the **same certificate**, which expires on the same day."}
  - {front: "Two internet connections from different providers", back: "Perhaps the **same cable duct** in front of the building. An excavator doesn't distinguish between contracts."}
  - {front: "Services at two cloud providers", back: "Perhaps the **same DNS** or the same login service. Without it, you won't get into either."}
  - {front: "A backup in the same account", back: "The **same password**. Whoever deletes the original can also delete the copy."}
:::

## Standby or both together?

:::compare
title: Two ways of having a replacement ready
tabs:
  - label: Standby
    text: |
      One works and the other waits (**active-passive**).

      Simple, because only one writes. But the substitute has perhaps not played for a year. Is it up to date? Does it have the right permissions? You'll find out at the worst possible moment.
  - label: Both work
    text: |
      Everyone serves users (**active-active**).

      You know every day that both work. In return, each needs **enough reserve** to take over the other's share, and there must be a rule for simultaneous changes.
  - label: Regular exchange
    text: |
      Only one writes, but you switch **every week**, on a Tuesday at ten.

      Routine takes the fright out of an emergency. Many teams find this the best compromise.
:::

## Don't get clever in an emergency

A zone fails. Your plan: automatically start new servers in the other ones. It sounds reasonable. But at that moment, **everybody** wants new servers there, and the service that starts them is perhaps itself affected.

It's better if there's nothing to do. You run three zones, each at 60%. If one goes, the other two have 90% each. No new machine, no decision, no script. This is called **static stability**: the system survives a failure by *carrying on as before*.

It costs money for idle machines. That's what availability costs, and it's more honest to pay for it beforehand.

:::order
prompt: "A drill: how do you find out whether a failover works?"
items:
  - Write down what you expect to happen
  - Tell everybody involved, and determine how you'll stop it
  - Switch something off in the test environment
  - Repair what went wrong
  - The same during the day in production, with a small part
  - Repeat regularly, without big preparations
why: "First predict, then switch off. The surprise is the profit. In the daytime, because that's when everybody who can help is awake."
:::

:::note
kind: insight
title: Humans are the most frequent cause
text: "Most large outages begin with a **change**, not a broken disk: a new version, a new setting, a new rule. The most effective redundancy is therefore time. Release everything in steps, first to one percent, then to ten, and be able to go back quickly."
:::

:::video
youtube_id: CZ3wIuvmHeM
title: "Mastering Chaos - A Netflix Guide to Microservices"
channel: InfoQ
minutes: 53
why: "Josh Evans of Netflix on failures as a normal state and how they're practised on purpose. From 2017, and still among the most recommended talks."
:::

:::think
prompt: |
  A clinic's appointment system is running in one data centre, with a database and a nightly backup. The manager wants "99.99%". How do you go about the conversation?
answer: |
  Translate the number: a little over four minutes a month. And ask what happens if the system isn't there for an hour. Perhaps the answer is "then we write on paper and enter it later". In that case 99.99% isn't needed, but a printed list of the day's appointments every morning is a great help, and it costs nothing.

  Then ask the second question, which is nearly always more important: how much data may be **lost**? With a nightly backup, it's up to a whole day of appointments. That's probably far worse than an hour's standstill. A replica in a second data centre and a continuous backup of the log reduce this to seconds.

  My suggestion would be a second zone with a standby database that takes over automatically, a tested backup, and the switch-over practised every three months. That gets you to around 99.9 to 99.95%, for a manageable amount of money. For the last step, you'd need people on call around the clock, and the clinic should know that before deciding.
:::
