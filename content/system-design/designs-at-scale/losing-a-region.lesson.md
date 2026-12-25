---
title: "Design: surviving the loss of a whole region"
level: staff
minutes: 31
summary: "It doesn't burn. It's just an empty entry in a list, and suddenly half the internet seems to be gone. How to build a service that carries on when an entire cloud region fails, and what it costs you on all the days on which nothing happens."
outcomes:
  - Choose the right stage of protection for every part, by cost and damage
  - Calculate how much reserve is needed, depending on the number of regions
  - Recognise hidden dependencies that are lost along with the region
  - Plan and rehearse switching over so that it works on the worst day
key_points:
  - In an emergency, only rely on what's running already. Whatever has to be created first might not work today.
  - Three regions are often cheaper than two.
  - Moving the traffic is easy. The data decide.
  - The tool with which you save yourself mustn't live in the region you're escaping from.
  - Whoever only switches over in an emergency is testing for the first time in the emergency.
references:
  - {kind: article, title: Summary of the Amazon DynamoDB Service Disruption in Northern Virginia, url: "https://aws.amazon.com/message/101925/", source: AWS, minutes: 15, why: "The bad day of this lesson. From an empty DNS entry to a day-long chain reaction."}
  - {kind: article, title: Static stability using Availability Zones, url: "https://aws.amazon.com/builders-library/static-stability-using-availability-zones/", source: Amazon Builders' Library, minutes: 20, why: "The most important idea of this lesson: don't have to do anything when something fails."}
  - {kind: article, title: How Netflix does failovers in 7 minutes flat, url: "https://opensource.com/article/18/4/how-netflix-does-failovers-7-minutes-flat", source: Opensource.com, minutes: 6, why: "From 45 to 7 minutes, and where the time went."}
  - {kind: article, title: More details about the October 4 outage, url: "https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/", source: Meta, minutes: 6, why: "When all the regions disappear at once, and with them the tools for repairing it."}
  - {kind: video, title: "DynamoDB: Resilience & lessons from the Oct 2025 service disruption", url: "https://www.youtube.com/watch?v=YZUNNzLDWb8", source: AWS Events, minutes: 59, why: "The people responsible explain what happened, and what they've changed."}
interview:
  - q: Active-active or active-passive?
    level: staff
    a: It depends on the data and not on the traffic. Where data can be merged or each user has a home region, I'd choose active-active, because then every region proves every day that it works. A passive region that nobody uses is out of date in three months, and nobody knows it. For data with strict rules, like account balances, one place decides per record, and the others follow. In addition, I'd never say it for the whole system. The login needs a different stage from the monthly report.
  - q: How do you make sure that failover works?
    level: staff
    a: By doing it regularly, during working hours, with real traffic. In the beginning with 5 percent, announced. Later an entire region, once a month. Then we know how long it takes, whether the reserves are enough and which dependency we've overlooked. The switch itself has to be simple and live outside the affected region. And I'd make sure that the decision can be made by the person on duty, with clear thresholds, since most of the time during an outage is spent on discussing whether to do it.
  - q: What do you do with data that hadn't been copied yet when the region failed?
    level: staff
    a: That's decided before, for each type of data. For payments, nothing's confirmed until it's in a second region, so there's no gap there. For most of the rest, I accept a loss of a few seconds, and measure the lag all the time, so that I know how much it'd be right now. When the region returns, its unconfirmed changes aren't simply played in. They're set aside, compared and merged by rules, or shown to the user. And the region first comes back as a follower.
---
Every company has this sentence in a document: *"We're highly available."*

Ask: *"What happens if Virginia disappears?"* There's a short silence. Then somebody says: *"Then half the internet's down, and nobody will be blaming us."*

There's something in that. It really is a legitimate answer, for some services. For a payment provider, a hospital or an emergency call centre, it isn't.

And the interesting thing is: *almost never* does a data centre burn down. What breaks is something small and shared by all. Ten minutes for you: your service is running in three data centres in one region. What do all three still have in common?

## 1. What are we building?

An online shop with 20 million customers, today in one region, in three zones. The new requirement:

> *If the region fails, customers have to be able to order again within 5 minutes.*

The first thing you do is question that. Not all parts are equal:

:::sort
prompt: "How long may this be gone if a whole region fails?"
buckets: [Minutes, Hours, A day]
items:
  - {text: "Looking at products and ordering", into: Minutes, why: "That's the business. Each minute costs revenue."}
  - {text: "Login", into: Minutes, why: "Without it, nobody can order. Often forgotten."}
  - {text: "Changing the delivery address", into: Hours, why: "Annoying, but the customer comes back."}
  - {text: "Invoices as PDFs", into: Hours, why: "Nobody needs these in the first hour."}
  - {text: "Monthly evaluation for management", into: A day, why: "Tomorrow's fine too."}
  - {text: "Training the recommendations", into: A day, why: "Yesterday's version keeps running. Nobody notices."}
:::

There are two numbers for each part, and you should use the terms: **RTO**, how long until it works again. And **RPO**, how much data may be lost. The second one's more expensive than the first.

## 2. The calculation

If one region fails, the others have to carry the load. Immediately, since on that day *everyone* wants new servers.

With **two** regions, each has to be able to do everything: 200 percent. With **three**, each has half: 150 percent.

:::bars
title: How much you have to run to be able to lose one region
unit: " %"
caption: "Total capacity, measured by the actual need. With n regions, you need n / (n − 1)."
items:
  - {label: "1 region (no protection)", value: 100}
  - {label: "2 regions", value: 200}
  - {label: "3 regions", value: 150}
  - {label: "4 regions", value: 133}
:::

Surprising, isn't it? **Three regions are cheaper than two**, as far as servers are concerned. Data are the other way round: each additional region is another complete copy, and copying costs network.

And what does it bring? Let's assume a region's gone for 10 hours every three years. That's 0.04 percent. If an hour costs you 500,000 euros, that's 5 million in three years, 1.7 million a year. If the second region costs 4 million a year, then **it isn't worth it.** If you're a bank, a different calculation applies.

:::note
kind: insight
title: The answer may also be "no"
text: |
  Hardly any candidate dares to say it: *"For this service, I'd accept the outage, and make sure we're quick to get back."* If you've calculated it, that isn't weakness but good engineering. Most teams break their systems far more often themselves than a cloud provider does.
:::

## 3. Four stages

:::compare
title: From cheap to instant
tabs:
  - label: Backup elsewhere
    text: |
      A copy of the data is in another region. The rest is built when it's needed, from code.

      Costs almost nothing. Back in **a day**. Beware: the restore has to have been rehearsed, otherwise it's a wish.
  - label: Small flame
    text: |
      The database is running over there and gets all the changes. The servers are there, but only a few.

      Back in **an hour**, if enough new servers can be had. On this day, that's a big "if".
  - label: Warm and ready
    text: |
      Everything's running over there, in full size, but without traffic.

      Back in **minutes**. Expensive, and with a hidden catch: nobody uses it, so nobody notices that it's been broken since March.
  - label: All active
    text: |
      Every region is serving real customers. If one's lost, the others take over.

      Back in **a minute or two**. The most demanding option, because of the data. But it's the only one which proves itself **every day**.
:::

For our shop: ordering in the fourth stage, invoices in the second, evaluations in the first. Whoever chooses the same stage for everything either pays too much or protects too little.

## 4. The simple design

:::slides
title: Three regions, all busy
nodes:
  u: crowd 0,1.6 Customers
  g: dns 4.6,1.6 Traffic control
  a: region 9.8,0 Region A
  b: region 9.8,1.6 Region B
  c: region 9.8,3.2 Region C
  d: db 15.4,1.6 Data | copied
frames:
  - title: An ordinary day
    text: "Each region serves a third, and is half to two thirds busy. Customers land in the nearest one."
    links: ["u ~> g", "g ~> a", "g ~> b", "g ~> c"]
    hot: [g]
  - title: Data go everywhere
    text: "Every region writes locally, and the changes flow to the others. Normally with a lag of under a second."
    links: ["a <-> d", "b <-> d", "c <-> d"]
    hot: [d]
  - title: A's in trouble
    text: "Nobody needs to know **why**. Error rate for customers over the threshold for two minutes, that's enough."
    links: ["g ..> a"]
    hot: [a]
  - title: Turn it off
    text: "Traffic control takes A out. B and C each get half of its load on top. The servers for it **are already running**."
    links: ["g ~> b", "g ~> c"]
    hot: [b, c]
  - title: And then leave it alone
    text: "A gets no traffic, until it's healthy, up to date and checked. Then 1 percent, 10 percent, everything. Coming back is more dangerous than going."
    links: ["g ..> a: 1 %"]
    hot: [a]
:::

## 5. Deep dive 1: not having to do anything

The most important sentence of the lesson. In every platform, there are two parts:

- What **serves**: running servers, existing connections, stored data.
- What **changes**: starting new servers, adjusting settings, creating entries.

The second part's more complex, and it fails more often. And it fails *particularly* when a region's in trouble, since everybody wants something from it at that moment.

**Static stability** means: if something fails, you don't need the second part. No new servers, as there are enough running. No new entries, as they've existed for a long time. You only have to *leave something out*.

:::order
prompt: "Which emergency plan would you trust most? Sort from most to least."
items:
  - The other regions carry on, and the broken one is left out by itself
  - One switch moves the traffic to servers that are already running
  - Servers are running, but the database has to be promoted first
  - 400 new servers are started in the other region
  - Someone builds the environment from code
why: "With every line, there are more things that have to work today, although a lot isn't working today."
:::

Netflix's path fits here. Moving away from a region took 45 minutes for them, and most of it was waiting for new servers. So they keep prepared ones running that are otherwise used for other things. Now it takes **7 minutes**.

:::quiz
questions:
  - q: "Your emergency plan: when A fails, 300 servers are started in B. What's the weakness?"
    options: ["300 is too many", "B is too far away", "Nothing, that's how it's done", "On that day everyone wants servers in B, and starting them is the very part that likes to fail"]
    answer: 4
    why: "Capacity that isn't running yet is a hope. Either keep it running or accept that it might not be there."
  - q: "You run at 80 percent load in three regions each. One fails. What happens?"
    options: ["The other two would have to bear 120 percent, and get into trouble too", "Nothing, there's enough reserve", "The load falls", "The customers of the third wait"]
    answer: 1
    why: "80 × 3 ÷ 2 = 120. With three regions, each may be at most 66 percent busy. Otherwise, one outage turns into three."
:::

## 6. Deep dive 2: the data

Traffic can be moved within a minute. But what about the order that a customer placed in A one second before it went down?

:::sort
prompt: How should this be copied between regions?
buckets: ["Wait until the second has it", "Afterwards, a few seconds' lag is fine"]
items:
  - {text: "A paid order", into: "Wait until the second has it", why: "Money's gone, and the order as well? The 30 ms are worth it."}
  - {text: "Products and prices", into: "Afterwards, a few seconds' lag is fine", why: "They can be loaded again from the source."}
  - {text: "Shopping basket", into: "Afterwards, a few seconds' lag is fine", why: "In the worst case, the last article's missing."}
  - {text: "Stock of the last piece", into: "Wait until the second has it", why: "Or divide it: each region gets a contingent, and only asks when it's running out."}
  - {text: "Login", into: "Afterwards, a few seconds' lag is fine", why: "Use signed tokens that each region can check on its own. Then a session doesn't have to be copied at all."}
:::

What if a customer changes something in two regions at the same time? The simplest solution is to avoid it: every customer has a **home region** that decides. In an emergency, they get a new one. Only where this doesn't work do you need rules for merging. With shopping baskets: keep both articles, since deleting one too many is worse than one too many left over.

And measure the **lag**, always. If it's normally 0.4 seconds and today it's 90, then switching over now costs 90 seconds of data. The person who's deciding has to see this number.

## 7. Deep dive 3: what you've overlooked

Back to the question at the beginning. Your service is in three regions. What do they have **in common** all the same?

:::cards
title: The usual suspects
items:
  - {front: "The login for your own people", back: "The emergency switch is in a console, and the console needs a login that lives in A. At Facebook in 2021, the engineers couldn't even get into the buildings easily, as the door system hung on the same network."}
  - {front: "The global service with a home", back: "Many cloud services look global, but their management sits in one region. Permissions, DNS entries, certificates. Existing ones carry on working, and changes don't. So don't plan any changes."}
  - {front: "The third-party provider", back: "Your payment provider, your email service, your feature flags. In which region do they live? Ask them. Often it's the same one as yours, since it's the most popular."}
  - {front: "The configuration", back: "All three regions get their settings from the same place at the same second. One wrong value, and all three are gone. Three regions don't help against yourself. So roll out region by region, with breaks."}
  - {front: "The status page and the chat", back: "Where will you talk to each other if the chat's down too? Agree on a second channel, and write down the telephone numbers. On paper, if need be."}
:::

How do you find such things? Drawing diagrams only helps a bit. **Switch it off.** In a test, cut one region off from the network completely, and look at what else stops.

## 8. The bad day

19 October 2025, shortly before midnight in California. Region us-east-1 in Virginia, the oldest and largest at AWS.

DynamoDB, a database on which a great many AWS services themselves are built, has its address in DNS. A program keeps this entry up to date. For safety, it runs **several times**, in different zones, independently of each other.

One of these programs is unusually slow. While it's still working on an old plan, a second one has long since entered a newer one, and starts to tidy up old plans. In precisely this moment, the slow one overwrites the new entry with its old plan. And the tidying up **deletes** exactly this plan.

What's left is an **empty entry**. The database is in perfect health. But nobody can find it any more. And the automation couldn't repair this state, as nobody had foreseen it.

After under three hours, the entry's restored. But that isn't the end:

:::slides
title: How one empty entry becomes a day
nodes:
  d: dns 0,1.6 Entry | empty
  y: db 4.8,1.6 Database
  e: server 9.8,1.6 New servers
  n: lb 14.6,1.6 Load balancer
  k: crowd 19,1.6 Customers
frames:
  - title: "23:48"
    text: "California time. The entry's empty. Everyone who wants to use the database fails. Many other services in the region depend on it, directly or by detours."
    links: ["d ~> y"]
    hot: [d]
  - title: 2:25, repaired
    text: "The database is back shortly afterwards. But the system that manages servers had lost its leases in the meantime. Now it's trying to renew **all** of them at once."
    links: ["y ~> e"]
    hot: [e]
  - title: It chokes on its own catching up
    text: "So many are queuing that each expires before it's their turn. It works without pause, and gets nowhere. New servers can't be started."
    links: ["y ~> e"]
    hot: [e]
  - title: Next wave
    text: "New servers are there, but their network configuration is delayed. Health checks fluctuate, and healthy ones are taken out of the load balancer."
    links: ["e ~> n"]
    hot: [n]
  - title: "14:20"
    text: "Normal operation. The cause lasted for under three hours. The outage, over fourteen."
    links: ["n ~> k"]
    hot: [k]
:::

:::think
prompt: |
  Three things to think about. First: the program ran several times for safety. Why was it exactly that which made the error possible? Second: running servers mostly carried on. What does that mean for your design? Third: you're a customer in this region. At 0:15, do you switch over to another one, or wait?
answer: |
  **First.** Several independent helpers protect against one *failing*. They don't protect against two that are working **at the same time** and don't know about each other. The check "is my plan newer?" was made at the beginning, and by the time of writing it was out of date. The remedy: check and write in one step, so that an older plan is never able to replace a newer one. And: never tidy up something that's in use. And: an empty result is always suspicious. *"Delete the last entry"* should require a person.

  **Second.** That's static stability, live. Whoever had enough servers running got through the longest part of the day, the hours after 2:25, far better than those who scale up in the morning and down in the evening. The most common saving tip, "switch off at night what you don't need", came due that day.

  **Third.** At 0:15, nobody knows how long it'll take. So the decision can't depend on that. **It has to be a rule:** *if customers can't order for ten minutes and there's no known end, we move.* Switching over must be so cheap and so well rehearsed that a false alarm is only annoying. If it costs hours and data, everyone waits, hopes, and does it at 4 o'clock after all. This is the real reason for practising: not so that it works, but so that somebody **dares**.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Then let's use two cloud providers.\"", back: "Protects against more, but costs you a great deal: only what both can do may be used, everything's needed twice, and data traffic between them is expensive. For most, three regions at one provider are better. A middle way is Monzo's: a second, tiny system with another provider that can only do the most important things, for about one percent of the cost."}
  - {front: "\"The data have to stay in Germany.\"", back: "Then the second region has to be in the country too. If your provider has only one there, you need another provider or your own data centre for it. Clarify early on whether this applies to *all* data. Product pictures may go anywhere. And encrypted backups are a question for the lawyers, not for you."}
  - {front: "\"The region's half broken. 5 percent errors.\"", back: "The most frequent and nastiest case. No alarm goes off properly, and everyone's hoping. So measure what customers experience, per region, and compare the regions with each other. If one's considerably worse than its siblings, out with it. You needn't know the cause. Then look for it in peace."}
  - {front: "\"A becomes healthy again. Now?\"", back: "Wait. First as a follower: catch up on data, set aside its own unconfirmed changes, fill the caches. Then 1 percent of the traffic. And not at peak time. Many second outages were caused by going back too soon. There's no hurry, as customers are being served."}
  - {front: "\"We have three people, and no money for this.\"", back: "Then the first stage, and properly: backups in another region, everything as code, and a real restore twice a year with a stopwatch. A static page with a telephone number at another provider. It costs one day per half-year, and puts you ahead of most companies."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you survive a region failure?\""
tabs:
  - label: Senior
    text: |
      "Second region with replication, DNS failover with health checks, infrastructure as code."

      The right parts. When was it last tried out?
  - label: Staff
    text: |
      "By part: ordering is active in three regions, each at most 60 percent busy, so there's nothing to start in an emergency. Payments are confirmed in two regions, and everything else has a lag that we measure. Once a month, we take one region out, on a Tuesday at 11. The last time, it took four minutes."

      Different stages, no hope, and a date.
  - label: Principal
    text: |
      "Our last ten outages were nine of our own mistakes and one region. So I'd first build regions so that a faulty deployment only reaches one of them. This helps nine times, and the tenth comes for free. And I'd want a decision from management on what ten hours cost us, in writing. Then the discussion about the budget is a calculation, and not a matter of faith."

      Uses the same investment against the more frequent danger.
:::

:::quiz
questions:
  - q: "What does static stability mean?"
    options: ["Servers never change", "The service carries on during an outage, without anything new having to be created or changed", "There's only one region", "All the data are read-only"]
    answer: 2
    why: "The part that creates new things fails particularly often in an emergency. So don't need it."
  - q: "Three regions, all active. What don't they protect you from?"
    options: ["Fire in one data centre", "A power cut", "A wrong configuration that's distributed to all of them at the same time", "A severed cable"]
    answer: 3
    why: "What they share fails together. So distribute changes in stages, region by region."
  - q: "Why does the outage last for so much longer than its cause?"
    options: ["All the systems have to make up for what they missed at once, and choke on it", "People work slowly at night", "DNS always takes a day", "The servers have to cool down"]
    answer: 1
    why: "Catching up is load too. So limit it, sort it, and throw away what's out of date."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I ask what an hour costs, and choose a stage for each part?
- Do I need anything in an emergency that isn't already running?
- How busy may a region be at most on an ordinary day?
- Which data may be lost, and how much is it right now?
- What do my regions have in common?
- When did we last try it out, and who may decide?

:::video
youtube_id: YZUNNzLDWb8
title: "AWS re:Invent 2025 - DynamoDB: Resilience & lessons from the Oct 2025 service disruption (DAT453)"
channel: AWS Events
minutes: 59
why: "The bad day of this lesson, told by the team that lived through it."
:::
