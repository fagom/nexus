## 1
### A question in a corridor

You own the backend for a food delivery app. Your director stops you: *"Marketing is running a campaign in March. They think we'll double to 2 million orders a day. How many servers do we need, and what's it going to cost?"*

"A lot" is not an answer, and neither is "we'll autoscale". This lesson is how to produce a real number in about ten minutes and defend it. It is arithmetic a twelve-year-old could do. **The skill is in knowing which arithmetic.**

### Servers do not feel orders per day

The first thing to do with the number you were given is to distrust its unit. A server has no idea how many orders there were today. **It feels how many requests arrive in this particular second.**

So we convert, in small steps, saying each assumption out loud.

### Step by step

**1. Orders to requests.** Placing an order is not one request. A person opens the app, scrolls restaurants, reads a menu, searches, edits the basket, pays and then stares at the map. From our analytics, say **about 60 API requests per order**, counting the people who browse and do not buy.

> 2,000,000 orders × 60 = **120 million requests a day**

**2. Per day to per second.** A day has 86,400 seconds. Round it to 100,000 for head arithmetic.

> 120,000,000 ÷ 100,000 ≈ **1,200 requests a second**, on average

(Divided properly, it is about 1,400. At this stage the difference does not matter.)

**3. Average to peak.** Here is the step that matters most. **Nobody orders dinner at 4 am.** Plot our day and it looks like this:

```
requests/s
 7,000 ┤                            ╭─╮
       │                           ╭╯ ╰╮
       │             ╭─╮          ╭╯   ╰╮
 1,400 ┤─ ─ ─ ─ ─ ─ ╭╯─╰╮─ ─ ─ ─ ╭╯─ ─ ─╰╮─ average
       │          ╭─╯   ╰────────╯       ╰╮
   150 ┤──────────╯                      ╰──
       └──┬─────────┬──────────┬─────────┬──
         4am       1pm        6pm       9pm
                  lunch      dinner
```

Between 8 and 9 pm it runs at **about five times the daily average.**

> 1,400 × 5 = **7,000 requests a second at peak**

### Why the peak is the number

If you had sized the fleet for the average, 1,400, **the app would fall over every single evening at dinner**, which is the only time that matters to a food delivery company. You provision for the busiest hour you must survive, the way a restaurant buys enough chairs for Saturday night.

A rough guide for the multiplier, when you have no data: 2 to 3 times for something used steadily through the day, 5 or more for something tied to meals or commutes and far more for ticket sales and sporting events.

### Look for the peak on top of the peak

Then ask what the worst *predictable* day is. For us: **New Year's Eve, at perhaps 2.5 times a normal dinner peak**, and match finals. If the campaign includes a push notification to 5 million phones at 8 pm, **that notification is a load test you have scheduled against yourself**, and it deserves its own line in the estimate. (Or a conversation with marketing about sending it in batches, which is free.)

### And split it

7,000 requests a second are not alike. It is worth one more line:

| Kind | Share | Per second at peak | What it stresses |
|---|---:|---:|---|
| Browsing menus, restaurants | 85% | ~6,000 | Cache and read replicas |
| Tracking the rider | 12% | ~850 | Cheap reads, many connections |
| **Placing and paying** | 3% | **~200** | **The primary database and the payment provider** |

Now the answer to "what will break first?" is visible before anything is built. **6,000 cached reads are easy. 200 payment writes a second may not be**, if the provider rate-limits us at 100.

### Write the assumptions down

What you give the director is the number **and the four assumptions under it**: 2M orders, 60 requests per order, 5× peak, 3% writes. When March turns out differently, nobody argues about your competence. They change an assumption and the estimate updates.

### Reading the diagram

Two boxes, demand and fleet, and an arrow. The whole of this step is in the left box. It should now contain a sentence in your head: *7,000 requests a second at dinner, of which 200 are payments.*

### What an interviewer will push on

*"Estimate the peak QPS for a service with 10 million daily active users."* Say the chain aloud: actions per user per day, multiply, divide by about 100,000 seconds, apply a peak factor and state it, then split reads from writes. They are grading the structure and the stated assumptions far more than the final digit.

> **New words**
> - **QPS / RPS:** queries or requests per second.
> - **Peak factor:** the ratio of peak load to average load.
> - **Read/write ratio:** how requests divide between reading data and changing it.

### Check yourself

**1. A service gets 43 million requests a day and its peak is 4× the average. Estimate peak requests per second.**
43M ÷ 86,400 is about 500 a second on average, so about 2,000 at peak.

**2. Why split the peak into reads and writes before sizing anything?**
They stress different components and scale differently. Reads can be served by caches and replicas, while writes usually land on a primary database.

## 2
### How much can one server do?

We need to get 7,000 requests a second served. The obvious next number is **how many of them one server can handle**, and there is a wrong way and a right way to get it.

### The wrong way

"Our servers have 8 cores and a request takes 20 ms of CPU, so each core does 50 a second, so one server does 400."

It is a fine sanity check and a poor basis for a budget. It knows nothing about memory, connection pools, garbage collection, the slow endpoint nobody remembers or a lock in a logging library. **Real limits are usually discovered and not derived.**

### The right way: push one until it hurts

Take one server, identical to production. Send it realistic traffic, with the real mix of endpoints. Increase it in steps and **watch p99 latency.** Our target is that 99% of requests finish within 300 ms.

| Requests/s to one server | CPU | p99 latency | |
|---:|---:|---:|---|
| 100 | 22% | 120 ms | fine |
| 200 | 41% | 140 ms | fine |
| 300 | 61% | 190 ms | fine |
| **400** | **79%** | **295 ms** | **at the limit** |
| 450 | 88% | 640 ms | broken |
| 500 | 97% | 2,400 ms | very broken |

**One server does 400 requests a second** while keeping our promise. That is the number.

Notice two things in the table. The server did not stop working at 400: it would accept 500. **Capacity is defined by the latency you have promised**, and not by the point where the process falls over. And notice how suddenly the last two rows go wrong. From 400 to 500 is 25% more traffic and **8 times the latency.** That is queueing, from the tail latency lesson.

### Do not run at 400

So the fleet is 7,000 ÷ 400 = 17.5, call it 18 servers?

With 18 servers, every one of them would sit **right at its cliff edge** at dinner time. A slightly busier Friday, one server restarting or a deploy taking two out of rotation, and they all tip into the bottom rows of that table.

So pick a **target utilisation**: the fraction of measured capacity you plan to use at peak. Around **60 to 70%** is typical for a latency-sensitive service. A lift rated for 10 people is comfortable with 6 in it.

> 400 × 0.6 = **240 requests a second per server, as the planning number**

### Now divide

> servers = peak ÷ (capacity per server × target utilisation)
>
> 7,000 ÷ 240 = 29.2 → **30 servers**

That is the formula, and it is the only one in the lesson that you need to memorise:

```python
import math

def fleet_size(peak_rps, per_server, target=0.6):
    return math.ceil(peak_rps / (per_server * target))

fleet_size(7_000, 400)   # 30
```

### What the 40% is for

It is worth being able to say, because someone in a budget meeting will ask why you want to pay for machines that are 40% idle. It is buying four things:

- **Low latency**, since queueing delay climbs steeply as a server fills
- **Forecast error.** Marketing said double. It might be 2.3×
- **Time to react.** Adding capacity takes minutes, and traffic can rise faster
- **Routine loss.** A deploy, a crash or an uneven load balancer

### Then check everything that is not an app server

This is the step that separates an estimate from a guess. **The fleet is only as big as its smallest part.** Thirty servers is no use if something behind them stops at half the load. Run down the request path:

| Component | Question | Our case |
|---|---|---|
| Primary database | Can it take 200 order writes a second? | Comfortably |
| **DB connections** | 30 servers × 20 connections each? | **600. Postgres is configured for 500. We need a pooler** |
| Cache | 6,000 reads a second? | Easily |
| **Payment provider** | 200 a second? | **Check the contract. Their default limit may be 100** |
| Maps API | Calls per tracked order? | Rate-limited **and billed per call** |

Two problems found, in two minutes, months before the campaign. **A connection limit and somebody else's rate limit** are two of the most common things to take a system down on its big day.

### Measure again later

The number 400 belongs to today's code. A new feature that adds one query to the home screen can make it 310. Re-run the load test when the service changes materially, and ideally in CI for the main endpoints.

### Reading the diagram

The same two boxes, and the arrow between them is now a division sign. Demand is 7,000 a second. Fleet is demand divided by 240. Change the measured capacity to 200 and see what happens to the fleet: it doubles, and so does the bill. That is why profiling a hot endpoint can be a financial project.

### What an interviewer will push on

*"How many servers do you need for 50,000 requests a second?"* Ask or assume what one server does at the target p99, say it would come from a load test, apply a target utilisation and divide. Then add redundancy for a zone failure and name the non-obvious ceiling, such as database connections.

> **New words**
> - **Load test:** sending controlled traffic to a system to measure how it behaves at a given load.
> - **Target utilisation:** the fraction of measured capacity a system is planned to use at peak.
> - **Connection pooler:** a proxy that shares a small number of database connections among many clients.

### Check yourself

**1. Peak is 12,000 requests a second, one server handles 500 within the latency target and you plan for 60% utilisation. How many servers?**
12,000 ÷ 300 = 40.

**2. Why is "the point at which the server crashes" the wrong measure of capacity?**
Latency becomes unacceptable well before the process fails. Capacity is the load at which the service still meets its latency target.

## 3
### Now break something

We have 30 servers for dinner time, with sensible headroom. They are spread evenly over three **availability zones**, ten in each. An availability zone is a separate data centre building, with its own power and network, and the reason for using three is that one of them can fail.

So let us have one fail. **It is 8:30 pm on a Saturday and zone C loses power.**

### Do the arithmetic on the survivors

Ten servers are gone. The load balancer notices and sends everything to the remaining 20.

> 7,000 requests a second ÷ 20 servers = **350 each**

Go back to the load test table. At 300 a server was fine. At 400 it was at its limit. **At 350 we are running at 88% of measured capacity, with p99 climbing past 250 ms.**

We survive, barely, on a normal Saturday. Run it again on New Year's Eve and we do not. And look at the shape of that: **we bought three zones for resilience and then did not buy enough in each for the resilience to work.**

### The rule

If you want to lose a zone and carry on, **the zones that remain must be able to hold the entire peak.**

With three zones, that means any two must carry everything, so each zone needs to be able to take **half** the peak:

```
normal            zone A    zone B    zone C
                   1/3       1/3       1/3

zone C lost       zone A    zone B
                   1/2       1/2        ✕
```

Each surviving zone goes from a third to a half, which is **50% more load.** So you provision **1.5 times** what you would need with no failures.

This is called **N+1**: enough for the job, plus one more unit of failure.

### Our numbers

How many servers do we want to have *after* losing a zone? Decide what is acceptable during an emergency. It is reasonable to allow utilisation to rise to 75% for a couple of hours.

```
during a zone failure:
  7,000 ÷ (400 × 0.75) = 24 servers needed
  across 2 surviving zones = 12 per zone

so, in normal times:
  12 per zone × 3 zones = 36 servers
```

**Thirty-six.** In normal times they run at about 49% of measured capacity at peak, which will look wasteful on a dashboard. It is not waste. It is the zone failure, paid for in advance.

### The number of zones changes the price

There is a neat consequence here:

| Zones | Must survive on | Extra to provision |
|---:|---:|---:|
| 2 | 1 zone | **100%.** Double |
| 3 | 2 zones | **50%** |
| 4 | 3 zones | 33% |
| 5 | 4 zones | 25% |

More zones make the same guarantee **cheaper**, because the spare is divided more ways. It is one reason three is such a common default and two is an expensive choice.

### "We'll autoscale when a zone fails"

It is a fair objection to paying for idle machines, and it has two weaknesses:

- **It takes minutes.** Detect, request instances, boot, warm up. The load moved in seconds
- **Everyone else is doing it too.** When a zone fails, every company in it asks the same region for machines at the same moment. **The capacity you planned to buy during the emergency may not be for sale**

For the critical path, the safe design is to already have what you need. AWS calls this static stability, the same idea as in the cells lesson.

### It is not only app servers

Ask the same question of every component, because a chain fails at its weakest link:

- **The database**: is the replica in another zone, is it the same size as the primary and how long does promotion take? A replica on a machine half the size is a failover into an outage
- **The cache**: if a third of it vanishes, the hit ratio drops and **the database receives the misses.** Can it take them?
- **NAT gateways, load balancers, queues**: is one of them quietly in a single zone?

The cache one is subtle and good to mention in an interview. Our database is comfortable **because** 95% of reads hit Redis. Take the hit ratio to 65% and its read load goes up **seven times.**

### How much resilience to buy

Not every service deserves this. It is a business question with a price attached:

| Service | If it is down for two hours | Buy N+1? |
|---|---|---|
| Ordering and payments | Revenue stops | **Yes** |
| Rider tracking | Support is flooded | Yes |
| Restaurant analytics dashboard | An email on Monday | **No** |
| Nightly reports | They run later | No |

### Reading the diagram

A load balancer now fans out to three zones, labelled ×3, ×3 and ×2: a small fleet, drawn to be countable. Use it. Cross out zone A. How many are left, what share of the traffic does each now take and would they survive it?

### What an interviewer will push on

*"You need 24 servers at peak and want to survive losing one of three zones. How many do you run?"* 36: 12 per zone, so that any two zones provide the 24. Then mention the things that must also be true, a failover-ready database and enough database capacity for a degraded cache.

> **New words**
> - **N+1 redundancy:** provisioning so that the loss of any one unit still leaves enough capacity.
> - **Cache hit ratio:** the share of reads answered by the cache.

### Check yourself

**1. With two zones, how much extra capacity is needed to survive the loss of one?**
100%. Each zone must be able to carry the whole load alone.

**2. Your cache normally absorbs 90% of reads. A zone failure drops the hit ratio to 70%. What happens to read load on the database?**
The miss rate goes from 10% to 30%, so the database sees three times the reads.

## 4
### "And what's it going to cost?"

The director asked two questions, and we have answered one. The second is where many engineers go quiet, and being fluent here is a very visible part of operating at staff level.

### Price it, roughly

The same approach as before: round numbers, stated assumptions. Prices vary by provider and change, so treat these as illustrative.

| Line | Assumption | Per month |
|---|---|---:|
| App servers | 36 × ₹12,000 | ₹4.3 lakh |
| Postgres, primary + replica | 2 large instances | ₹3.0 lakh |
| Redis | 3 nodes | ₹0.9 lakh |
| Load balancers and data transfer | Images dominate transfer | ₹2.2 lakh |
| Logs and monitoring | It is always more than you think | ₹1.6 lakh |
| Maps API | Per-call pricing on tracked orders | ₹6.0 lakh |
| **Total** | | **₹18 lakh** |

Ten minutes of work, and you can now answer the director: **"About ₹18 lakh a month at the March peak. The biggest single line is the maps API, not our servers."**

That last sentence is worth a lot. Before the table, most of the room assumed the conversation was about servers. **Itemising tells you where to look.**

### But is ₹18 lakh a lot?

Nobody can say. It is a great deal for a company doing 10,000 orders a month and trivial for one doing a billion. **A total cost on its own carries no information.** So divide it by something the business cares about.

> 2 million orders a day × 30 = 60 million orders a month
>
> ₹18,00,000 ÷ 60,000,000 = **3 paise per order**

Now it means something. If the company earns ₹40 on an average order, infrastructure is **well under 0.1% of revenue per order**, and a week of engineering to shave 10% off the bill is probably a poor use of a week. If the company earns 15 paise per order, the same bill is an emergency.

This is **unit cost**: cost per unit of the thing the business does.

### Watch how it moves

The real value comes from tracking it over time. Three quarters of the same company:

| Quarter | Orders/day | Infra bill | **Cost per order** |
|---|---:|---:|---:|
| Q1 | 1.0 M | ₹12 L | **4.0 p** |
| Q2 | 1.5 M | ₹15 L | **3.3 p** |
| Q3 | 2.0 M | ₹27 L | **4.5 p** |

Read the bill column and you learn that costs go up as you grow, which you knew. **Read the last column and there is a story.** From Q1 to Q2, growth was making each order cheaper, as it should, since fixed costs spread out. **In Q3 something broke that trend.** Perhaps a new feature calls the maps API on every screen refresh. That is a question worth an afternoon, and the total would never have raised it.

A healthy system's unit cost **falls or holds as it grows.** One that rises with scale has a design problem, and it is much better to learn that at 2 million orders than at 20.

### Choose the unit for the product

| Business | Useful unit cost |
|---|---|
| Food delivery | Per order |
| B2B SaaS | Per customer account, or per seat |
| Video | Per hour watched |
| An API company | Per thousand requests |
| An LLM product | Per conversation, or per resolved ticket |

And where customers differ greatly, **compute it per large customer.** It is common to discover that one big account on a flat-price plan costs more to serve than it pays.

### You cannot track what you cannot attribute

A practical prerequisite. To know what the tracking feature costs, resources must be **tagged** by service and team, and shared costs must be split by some agreed rule. It is unglamorous, and without it the cloud bill is one large number that nobody owns.

### Cost belongs in design reviews

The habit this builds: when proposing a design, include its cost the way you include its latency. *"Option A recomputes recommendations on every page view, about ₹5 lakh a month at our traffic. Option B precomputes them nightly, about ₹40,000, and they are up to a day old."* **That is a decision a product manager can actually make.**

### Reading the diagram

A new box off the fleet: **unit cost.** It takes what the fleet costs and divides it by what the business did. Think of it as a gauge on the dashboard, beside latency and error rate, and ask which direction it has been moving.

### What an interviewer will push on

*"Your cloud bill doubled this year. Is that a problem?"* Ask what happened to the business metric. If orders tripled, unit cost fell and it is good news. If orders grew 20%, something is wrong: break the bill down by service and line item and look for what grew out of proportion.

> **New words**
> - **Unit cost:** cost divided by a unit of business output, such as an order.
> - **Cost attribution:** assigning infrastructure spend to the services, teams or features that cause it.

### Check yourself

**1. Infrastructure costs ₹50 lakh a month and serves 25 million orders a month. What is the cost per order?**
20 paise.

**2. Over a year, the bill rose 40% and orders rose 100%. Good or bad?**
Good. Unit cost fell by 30%.

## 5
### "Can it be cheaper?"

The director likes the estimate and asks the natural third question. There is a fairly standard set of levers, and knowing them in order of effort lets you answer on the spot.

Our starting bill is **₹18 lakh a month.** Let us take them one at a time.

### 1. Turn off what you are not using

Always first, because it is nearly free and nearly risk-free. Somebody's load test environment from June is still running. Three staging databases are sized like production and idle all weekend. Unattached disks are being billed. Debug logging was switched on for an incident in August.

**Effort: an afternoon. Risk: low. Typical saving here: ₹1.5 lakh.**

### 2. Right-size

Look at actual usage against what is provisioned. The database replica is using 15% of its CPU and 30% of its memory at peak. It can be a size smaller. (With care: from step 3, it must still be able to *become the primary.*)

**Effort: days. Risk: moderate, so change one thing at a time. Saving: ₹1.2 lakh.**

### 3. Follow the daily curve

We provisioned 36 servers for 8 pm. **At 4 am, traffic is 2% of that and all 36 are running.** Scale with the clock and the load:

```yaml
autoscaling:
  min: 9                 # still 3 per zone overnight
  max: 36
  target_cpu: 50
  scheduled:
    - at: "17:30"        # get ahead of dinner
      min: 30
```

The scheduled line is a good detail. Dinner is predictable, so **add the servers before the rush** and do not wait for CPU to climb and then spend five minutes booting.

**Effort: a week or two. Risk: moderate. Saving: ₹1.8 lakh.**

### 4. Commit to the floor

Providers give large discounts, often 30 to 60%, for promising to use a certain amount for one or three years. The trick is to commit **only to the part you will use regardless**: the baseline under the daily curve, and leave the peaks on demand.

**Effort: a spreadsheet and a signature. Risk: financial, if you shrink. Saving: ₹1.4 lakh.**

Note the order: **right-size before committing**, or you sign a three-year contract for servers you did not need.

### 5. Use spot for work that can be interrupted

Spare capacity is sold at 60 to 90% off, on the condition that **the provider can take the machine back with a minute or two of notice.** That is unacceptable for checkout and perfect for the nightly recommendation job, report generation or CI: if interrupted, they retry.

**Effort: a week, if jobs are idempotent. Risk: low for the right work. Saving: ₹0.8 lakh.**

### 6. Look at data: moving it and keeping it

Two lines that grow without anyone deciding they should.

- **Data transfer out.** Are menu photos served as 4 MB originals to phones? Resize them and put them behind a CDN
- **Storage for ever.** Are we keeping every rider GPS ping since 2021 on fast disk? Move old data to a cold tier and delete what has no purpose. Set a retention period on logs

**Effort: weeks. Risk: low. Saving: ₹2 lakh.**

### 7. Change the design

The most effort and often the biggest prize. Remember which line was largest: **the maps API, at ₹6 lakh.** The tracking screen fetches a fresh route and ETA from it **every 5 seconds, for every open app.** Compute the route once per order, move the rider's dot client-side and refresh the ETA every 30 seconds or when the rider deviates.

**Effort: a month. Risk: product-visible, so test it. Saving: ₹4.5 lakh.**

### Add it up

| Lever | Saving | Effort |
|---|---:|---|
| Turn off waste | ₹1.5 L | An afternoon |
| Right-size | ₹1.2 L | Days |
| Autoscale the curve | ₹1.8 L | 1-2 weeks |
| Commit to the baseline | ₹1.4 L | Days |
| Spot for batch work | ₹0.8 L | A week |
| Data transfer and storage | ₹2.0 L | Weeks |
| **Redesign tracking** | **₹4.5 L** | A month |
| **Total** | **₹13.2 L** | |

₹18 lakh becomes about ₹5 lakh. (The levers overlap in reality, so do not promise the sum to anyone.)

### Always attach the risk

The callout gives the shape of a good answer: **a number, a lever and the risk it adds.** Compare:

- *"We could optimise costs."*
- *"We can halve it. About ₹4.5 lakh comes from refreshing the tracking ETA every 30 seconds instead of every 5. It's a month of work, and the risk is that the ETA feels less live, so I'd A/B test it against support tickets first."*

The second one can be approved in a meeting.

### And know when to stop

Savings have to be compared with what they cost to get. **Two engineers for a quarter to save ₹50,000 a month is a loss.** And some spending should be defended: cutting the N+1 headroom from step 3 would save real money, right up until the Saturday that zone C loses power. Part of the job is saying *"this line stays, and here's why."*

### The answer in thirty seconds

> "At 2 million orders a day with a 5× dinner peak, that's about 7,000 requests a second. A server does 400 within our p99, so 30 at 60% utilisation and 36 to survive a zone loss. Roughly ₹18 lakh a month, or 3 paise an order, and the largest line is the maps API. The first things I'd do are autoscale the daily curve and cut maps calls on the tracking screen. Before the campaign I'd check the database connection limit and the payment provider's rate limit."

That is the whole lesson in six sentences, including the two things most likely to cause an outage.

### Reading the diagram

The complete chain: demand, fleet, unit cost and the zones. Practise running it in both directions. Forwards: orders double, so what happens to the bill? Backwards: finance wants 2 paise an order, so what has to change?

### What an interviewer will push on

*"You're asked to cut infrastructure cost by 30% this quarter. How do you approach it?"* Get the bill itemised first and find the top three lines. Take the low-risk levers: idle resources, right-sizing, scheduling and commitments. Then look for a design change behind the largest line. Say what you would not cut, such as failover headroom.

> **New words**
> - **Right-sizing:** matching the size of provisioned resources to their actual usage.
> - **Reserved or committed use:** discounted pricing in exchange for committing to a level of usage.
> - **Spot instance:** discounted spare capacity that the provider may reclaim at short notice.
> - **Egress:** data transferred out of a cloud provider's network, usually billed.

### Check yourself

**1. Which of these is suitable for spot instances: the payment API, or a nightly job that regenerates thumbnails?**
The thumbnail job. It can be interrupted and retried without harm.

**2. Why right-size before buying a three-year commitment?**
Otherwise you lock in payment for capacity you did not need.

**3. A proposal saves ₹30,000 a month and needs two engineers for three months. What do you ask?**
What the engineers' time costs and what else they would do with it. It would take years to pay back, so it is probably not worth doing for cost alone.
