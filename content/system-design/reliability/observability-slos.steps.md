## 1
### A message at 4:10 pm

The head of sales posts in a channel:

> "A big customer says checkout feels slow since yesterday. Is something wrong?"

You are on call. Think about what you actually need to find out, and how you would.

- **Is it true?** One customer's office wifi could be bad.
- **How slow, and for whom?** Everyone, or people in one country, or one plan?
- **Since when?** "Yesterday" covers 24 hours and three deploys.
- **Where?** A checkout request passes through the gateway, the cart service, pricing, inventory, payments, a database and a fraud provider.
- **Why?**

### Version 1: you have nothing

You SSH into a server and run `top`. CPU is 40%. Is that a lot? You grep a log file for "error" and get 11,000 lines, of which most have been there for years. You open the database console and it looks normal, though you do not know what normal is. You add some timing print statements and **deploy to production, in order to find out what production is doing.** It is the wrong server. There are forty.

Three hours later the answer is "we couldn't reproduce it".

### Version 2: the system can answer questions

You open a dashboard.

1. **4:11.** The graph of checkout latency shows p95 jumping from 600 ms to 2.4 s **at 11:32 yesterday.** So it is true, and you know when.
2. **4:12.** A deploy marker on the graph sits at 11:31. The pricing service, version 418.
3. **4:13.** You open one slow checkout request and see its whole journey: **1.9 of its 2.4 seconds were spent in pricing, on 37 separate database queries.** Version 417 made one.
4. **4:14.** You roll back pricing.
5. **4:19.** The graph drops. You reply to sales.

**Nine minutes.** Same bug, same engineer. The difference is entirely in what the system was recording *before* anybody had a question.

### That property has a name

**Observability** is how well you can work out what a system is doing from the outside, using what it already emits. The phrase that matters is **"already emits"**. During an incident is too late to add it.

It is related to monitoring, and the distinction is useful:

- **Monitoring** answers questions you thought of in advance. *Is the disk full?*
- **Observability** lets you answer questions you did not think of in advance. *Why is checkout slow only for customers with more than 30 items in their basket?*

### It gets harder as you grow

With one application on one server, a stack trace and a log file get you a long way. With 100 services, **no single person knows the whole path of a request**, and no single log contains it. So the need for this rises sharply with exactly the architectures the rest of this course has been building: queues, caches, replicas, microservices.

### Reading the diagram

Two boxes. Services on one side, emitting data with OpenTelemetry, which is the common open standard for doing so, and on the other an on-call engineer who gets paged. The lesson fills in the middle: what the services emit, how you decide something is wrong and when a human is woken up.

### What an interviewer will push on

*"Users say the app is slow. Walk me through how you'd debug it."* Give a sequence that narrows: confirm it in latency metrics and scope it by endpoint, region and time, correlate with deploys, take a slow trace to find the responsible service and then read that service's logs for that request. And mention mitigating first, for example rolling back, before finishing the diagnosis.

> **New words**
> - **Observability:** the ability to understand a system's internal behaviour from the data it emits.
> - **On call:** responsible for responding to production problems during a given period.
> - **Paged:** alerted urgently, by phone or app.
> - **OpenTelemetry:** an open standard and set of libraries for emitting metrics, logs and traces.

### Check yourself

**1. Why is "add more logging when something goes wrong" a weak strategy?**
The incident has already happened by then, and the data you need about it was never recorded. It may also not recur on demand.

**2. Latency jumped at 11:32 and a deploy finished at 11:31. What do you do first?**
Roll back the deploy. Restore service first, and finish the diagnosis afterwards.

## 2
### Three kinds of data, three different questions

Services emit three things. They are often listed as "the three pillars", which makes them sound interchangeable. They are not, and the easiest way to keep them straight is by the question each one answers: **that, where, why.**

We will look at the same incident, slow checkout, through each.

### Metrics: *that* something is wrong

A metric is a number, measured over time.

```
checkout_latency_p95

2.5s │                         ╭──────────
     │                         │
1.5s │                         │
     │                         │
0.6s │─────────────────────────╯
     └─────────────────────────┬──────────
                             11:32
```

One glance: it broke at 11:32 and has not recovered.

Metrics are **cheap.** Whether you serve a thousand requests or a billion, "p95 latency this minute" is one number. So you can keep them for a year and alert on them. What they cannot do is tell you anything about **one particular request.**

If you track only four things for a service, track these, sometimes called the golden signals:

| Signal | Question | Example |
|---|---|---|
| **Rate** | How much is coming in? | 300 checkouts a minute |
| **Errors** | How much is failing? | 0.4% return 5xx |
| **Duration** | How long does it take? | p95 is 2.4 s |
| **Saturation** | How full is it? | 190 of 200 DB connections in use |

(The first three together are known as **RED**.)

Measure duration with **percentiles and not averages.** If 95 requests take 100 ms and 5 take 10 seconds, the average is 600 ms, which describes nobody, and hides that one in twenty customers is having a terrible time.

### Traces: *where* it is wrong

A trace follows **one request** across every service it touches, with timings. Each segment is called a span.

```
POST /checkout                            2,410 ms
├─ gateway: auth                  15 ms   ▏
├─ cart service                   60 ms   ▎
├─ pricing service             1,910 ms   ████████████████
│  ├─ SELECT price ... (1)        51 ms
│  ├─ SELECT price ... (2)        49 ms
│  └─ ... 35 more queries      1,800 ms
├─ inventory service              90 ms   ▎
└─ payments service              320 ms   ███
```

You do not need to know anything about the system to read that. **It is pricing, and it is making 37 queries where it should make one.**

The mechanism is simple: the first service generates a **trace id** and every service passes it on in a header to whatever it calls. That is all that links the spans together. Traces are bulky, so systems usually keep a **sample**: say 1% of requests, plus all the slow and failed ones.

### Logs: *why* it is wrong

A log line is a record of one thing that happened, with details. Having found pricing, you search its logs for that trace id:

```json
{
  "ts": "2026-12-17T11:33:02Z",
  "level": "warn",
  "service": "pricing",
  "version": "418",
  "trace_id": "7f3a9c",
  "msg": "price cache disabled by config",
  "items": 37
}
```

There is the why. Release 418 shipped with the cache switched off, so each basket item became a query.

Two habits make logs useful:

- **Structured**: JSON with named fields and not sentences, so you can filter by `version = 418`.
- **Carrying the trace id**, so you can go from a slow trace to its logs in one click.

And one rule: **never log passwords, tokens or card numbers.** Logs are copied to many places and read by many people.

### How they work together

The investigation always runs the same direction:

```
metric alerts          "checkout p95 is 2.4 s since 11:32"
      ↓
trace narrows it       "it's pricing, 37 queries"
      ↓
logs explain it        "cache disabled by config in v418"
```

| | Metrics | Traces | Logs |
|---|---|---|---|
| Answers | That | Where | Why |
| Unit | A number over time | One request's journey | One event |
| Cost | Low | Medium, so sample | **High at volume** |
| Good for alerts | **Yes** | No | Rarely |

### A cost trap

Metrics are cheap **until you add a label with many values.** A counter labelled by endpoint has perhaps 50 series. Add a `user_id` label and, with a million users, you have asked your metrics system to store **50 million** separate series. It will fall over, or send a remarkable bill. This is called high cardinality. User ids belong in traces and logs.

### Reading the diagram

Three boxes appear between the services and the on-call engineer: metrics, labelled RED and histograms, logs as structured JSON and traces as sampled spans. Point at each and say its one word: that, why, where.

### What an interviewer will push on

*"How would you find out why p99 latency is high while p50 is fine?"* Metrics tell you it is a tail problem. Break them down by dimensions such as endpoint, instance and customer tier, then look at traces of requests above the p99 and compare them with typical ones. Common findings: one slow shard, lock contention, GC pauses or a few very large accounts.

> **New words**
> - **Metric:** a numeric measurement recorded over time.
> - **Trace / span:** a record of one request's path through the system / one timed step within it.
> - **Structured log:** a log entry written as named fields, so it can be searched and filtered.
> - **Cardinality:** the number of distinct label combinations on a metric.

### Check yourself

**1. You want to know which of eight services makes checkout slow. Metric, trace or log?**
A trace. It shows the time spent in each service for one request.

**2. Why is `user_id` a bad label on a Prometheus counter?**
Every distinct value creates a separate time series. Millions of users means millions of series, which the metrics system cannot hold cheaply.

## 3
### "Is checkout reliable enough?"

Two people in your company disagree. The product manager says checkout is fine and the team should build gift cards. An engineer says checkout is flaky and the team should spend the quarter fixing it.

They can argue for weeks, because **"reliable enough" has never been defined.** This step defines it, and it takes three numbers.

### First: what do we measure?

Start from the customer. They do not care about CPU or pod restarts. They care about one thing: *did I manage to buy the shoes, without waiting annoyingly long?*

So measure that:

> **The share of checkout requests that succeeded in under 1 second.**

That is an **SLI**, a service level indicator. A measurement of user experience, expressed as good events divided by all events. On a given day:

```
checkouts attempted:          41,200
succeeded in under 1 s:       41,171
SLI:  41,171 / 41,200  =      99.93%
```

### Second: how good does it need to be?

Now choose a target and a period:

> **99.9% of checkouts succeed in under 1 second, measured over 30 days.**

That is an **SLO**, a service level objective. It is an agreement, between engineering and the business, about what "reliable enough" means. It settles what the argument was missing.

### Third: how much are we allowed to fail?

This is the part that changes how teams behave. If the target is 99.9%, then **0.1% may fail.** That 0.1% is not an embarrassment. It is an allowance, called the **error budget.**

Turn it into numbers a person can feel. With a million checkouts a month:

- Budget: **1,000 failed or slow checkouts a month**
- Or, thinking in time, if it all failed at once: 0.1% of 30 days is **about 43 minutes of checkout being completely down**

Now you can talk about real events in the same currency:

| Event | Budget spent |
|---|---|
| A deploy that broke checkout for 10 minutes | ~230 checkouts, **23%** |
| The payment provider was slow for an afternoon | ~400, **40%** |
| A database failover, 90 seconds | ~35, **3.5%** |
| **This month so far** | **~67%** |

### Why not promise 100%?

It is a fair question and the answer has three parts, all worth knowing:

1. **It is impossible.** Hardware fails and networks drop packets.
2. **Each nine costs far more than the last.** 99.9% to 99.99% can mean multiple regions, a bigger team and slower releases.
3. **Users cannot tell beyond a point.** Their phone's connection is perhaps 99% reliable. They will not notice your fifth nine.

And the subtle one: **a target of 100% means any change is unjustifiable**, since any change risks a failure. The error budget is what makes shipping allowed.

### Choosing the number

- **Look at what you do today.** If you currently achieve 99.7% and nobody complains, a 99.99% target is fiction.
- **Look at what hurts.** Below what level do support tickets and lost sales appear?
- **Look at your dependencies.** You cannot promise 99.99% on top of a payment provider that offers 99.9%.
- **Vary it by journey.** Checkout might be 99.9% and the "recently viewed" strip 99%.

### SLA is the third acronym

You will hear all three, so keep them straight:

| | What it is | Example | If missed |
|---|---|---|---|
| **SLI** | A measurement | 99.93% today | Nothing. It is a number |
| **SLO** | An internal target | 99.9% over 30 days | The team changes its priorities |
| **SLA** | **A contract with a customer** | 99.5% uptime, or a 10% refund | **You pay money** |

The SLA is deliberately looser than the SLO, so that you notice and react long before you owe anybody anything.

### Reading the diagram

A new box between metrics and on-call: the checkout SLO. The raw numbers flow in from the left and what comes out on the right is a judgement: are we spending the budget too fast?

### What an interviewer will push on

*"Define an SLO for a chat application."* Start from the user's experience and give the SLI precisely: "the share of messages delivered to an online recipient within 1 second of being sent". Then a target and window, 99.9% over 28 days, and say what you would exclude, such as recipients who are offline. The precision is what is being assessed.

> **New words**
> - **SLI (service level indicator):** a measurement of service quality as users experience it.
> - **SLO (service level objective):** a target for an SLI over a period.
> - **SLA (service level agreement):** a contractual commitment to a customer, with consequences for missing it.
> - **Error budget:** the amount of failure the SLO permits.

### Check yourself

**1. An SLO is 99.5% of requests succeeding over a month with 2 million requests. How many may fail?**
10,000.

**2. Why is the SLA usually set lower than the SLO?**
So there is a margin. The team is alerted and reacts when the SLO is threatened, well before a contractual penalty applies.

## 4
### Now, when do we wake someone up?

You have an SLO. The last operational question is what triggers a page at 3 am. Most teams get this wrong in the same way, so look at the wrong way first.

### A night with the old alerts

The team alerts on anything that looks unusual.

- **01:14** CPU above 80% on app-7. *You wake up. It is a scheduled report. You go back to bed.*
- **02:40** Disk at 75% on db-replica-2. *You wake up. It will be 75% for another month.*
- **03:55** Memory above 90% on cache-3. *You wake up. A cache is supposed to be full.*
- **05:20** A pod restarted. *You wake up. It restarted fine. That is what it is for.*

Four pages. **No customer was affected by any of them.** And at 06:30, when checkout actually starts failing, the alert arrives in a channel where you have learned to swipe alerts away. This is **alert fatigue**, and it is how real outages get missed.

### The mistake

Every one of those alerts is about a **cause** that *might* lead to a problem. CPU might be high for a good reason. A restart might be harmless.

Turn it around. **Alert on the symptom: users are being hurt.** And we already have a precise measure of that: the SLO.

### Burn rate

"Is the SLI below 99.9% right now?" is still too twitchy, since one bad minute would fire it. The better question is: **at this rate, how fast are we using up the month's budget?** That is the **burn rate.**

- Burn rate **1**: failing at exactly 0.1%. The budget lasts the whole 30 days. Perfectly fine
- Burn rate **10**: failing at 1%. **The month's budget is gone in 3 days**
- Burn rate **100**: failing at 10%. **The budget is gone in about 7 hours**

It is like a fuel gauge. You do not stop the car because it is using fuel. You pay attention when it is using fuel so fast that you will not reach the city.

### Three tiers

This gives a natural set of rules, widely used and described in Google's SRE Workbook:

| Burn rate | Over | Budget used by then | Meaning | Action |
|---|---|---|---|---|
| **14.4** | 1 hour | 2% | Gone in 2 days | **Page now** |
| **6** | 6 hours | 5% | Gone in 5 days | **Page** |
| **1** | 3 days | 10% | Slow leak | **A ticket, for working hours** |

Each rule also checks a short recent window, such as the last 5 minutes, so that **the alert stops firing soon after the problem is fixed.**

### Replay three events against it

- **A deploy makes 20% of checkouts fail.** Burn rate 200. **Pages within minutes.** Correct.
- **CPU on app-7 hits 95% and nobody is affected.** Burn rate 0. **Silence.** Correct.
- **A bug fails 0.3% of checkouts for one card type.** Burn rate 3. Too slow to wake anyone and too real to ignore. **A ticket on Monday.** Correct.

### The three tests for any page

Before adding an alert that can wake a person, it should pass all three:

1. **Is it urgent?** Would waiting until morning make it worse?
2. **Is it actionable?** Is there something the person can do now?
3. **Is it about something users feel?**

If any answer is no, it is a ticket or a dashboard. And each page should link to a short **runbook**: what this means, where to look, how to mitigate. At 3 am, nobody thinks well.

### You still keep the cause metrics

None of this means stop measuring CPU or disk. **You need them for diagnosis, after the page.** They just do not get to wake anybody. A few exceptions earn a ticket in advance because they predict a certain failure, such as a disk that will be full in four days or a certificate that expires next week.

### Reading the diagram

An arrow from the SLO to the on-call engineer, labelled "alert", and the engineer's box says "paged on fast burn". Note what there is not: no arrow from the raw metrics straight to the person.

### What an interviewer will push on

*"Your team gets 40 pages a week and is burning out. What do you do?"* Review the pages: for each, was it urgent, actionable and user-facing? Delete or downgrade the ones that were not, move to SLO burn-rate alerts, group alerts that fire together and put the recurring real ones on the roadmap as bugs, funded by the error budget.

> **New words**
> - **Alert fatigue:** responders learning to ignore alerts because most of them do not matter.
> - **Burn rate:** how fast the error budget is being consumed, relative to the rate that would use it up exactly over the SLO period.
> - **Symptom-based alerting:** alerting on harm to users and not on possible causes of it.
> - **Runbook:** written instructions for responding to a particular alert.

### Check yourself

**1. The SLO is 99.9%. Right now 2% of requests are failing. What is the burn rate, and roughly how long until a 30-day budget is gone?**
20. About 36 hours.

**2. "Page when memory on any server exceeds 85%." What is wrong with this alert?**
It is about a possible cause. Users may be completely unaffected and there may be nothing to do. Page on user-facing errors or latency.

## 5
### Back to the argument

In step 3, a product manager wanted to build gift cards and an engineer wanted to fix checkout. We can now settle it, and nobody has to win.

They agreed the SLO together: 99.9% of checkouts succeed in under a second over 30 days. So on the 18th of the month, they look at one number.

### Scenario A

```
error budget this month   ████████░░░░░░░░░░░░  38% used
days remaining            12
```

There is plenty left. **Ship gift cards.** Take some risk, deploy often and try the new payment flow. The engineer does not need to argue, because reliability is, by their own definition, fine.

### Scenario B

```
error budget this month   ████████████████████  112% used
days remaining            12
```

The budget is overspent. **Customers have had more failed checkouts than we agreed was acceptable.** So the next two weeks go on the causes: the deploy that needed rolling back twice, the missing timeout on the fraud provider. The product manager does not need to be persuaded, because they set this threshold too.

### That is the whole idea

The error budget turns "should we go faster or be more careful?" from **a matter of opinion into a reading from a gauge.** Both sides agreed on the gauge beforehand, when nobody was upset.

### Write down the policy in advance

It works only if the consequences are decided before they are needed. A one-page **error budget policy** might say:

| Budget remaining | What the team does |
|---|---|
| More than 50% | Ship normally |
| 10 to 50% | Ship, with staged rollouts for risky changes |
| Under 10% | Only low-risk changes and reliability work |
| **Exhausted** | **Feature launches to this journey pause until it recovers.** Fixes and security patches continue |

And, importantly, who can override it. There will be a launch tied to a contract one day. It is better to have said "the VP may override, in writing" than to discover the policy is decorative.

### It works in the other direction too

A detail people miss. If a team **never** spends its budget, month after month at 99.999% against a target of 99.9%, that is information as well. **They are probably being too careful**: releasing too slowly or over-provisioning. Unspent budget is permission to take more risk.

### Where blame fits

After an incident that burned a lot of budget, the team writes a short **post-incident review**: what happened, what the impact was, why it was possible and what will change. These are kept **blameless**. "Ravi ran the wrong command" ends the investigation. "A single command could delete production data with no confirmation" produces a fix. It is a matter of fairness and also of getting true information, since people hide what they will be punished for.

### How to introduce all this from nothing

If you join a team with none of it, do not start by installing tools. The order that works:

1. **Pick the one user journey that matters most.** Checkout.
2. **Define its SLI** in one sentence a non-engineer understands.
3. **Instrument it** so that you can compute that number. Now you know which metrics you need, which traces and which log fields.
4. **Measure for a month** before choosing a target.
5. **Set the SLO with the product owner**, and write the one-page policy.
6. **Replace the noisiest pages with burn-rate alerts.**
7. Do the next journey.

Notice the direction: **from the user backwards to the instrumentation.** Teams that start from the other end collect terabytes of data and still cannot say whether customers are happy.

### The answer in thirty seconds

> "I'd start from the checkout journey: SLI is the share of checkouts succeeding under a second, SLO 99.9% over 30 days. Services emit RED metrics, traces with a propagated trace id and structured logs carrying that id, through OpenTelemetry. We page on fast burn of the error budget and ticket on slow burn. The budget drives the release policy: healthy means ship, exhausted means reliability work until it recovers."

That is a staff-level answer to "how would you operate this system?", and most system design interviews have five minutes at the end in which to give it.

### Reading the diagram

The finished loop. Follow it once: services emit, the three stores collect, the SLO judges, a fast burn pages a person, the person uses traces and logs to fix it and the budget that was spent changes what the team does next month. That last link is what makes it a system and not a set of dashboards.

### What an interviewer will push on

*"Leadership wants to ship a major launch but the error budget is exhausted. What do you do?"* Do not just recite the policy. Lay out the facts: how much users have already been affected, what specifically caused it and what risk the launch adds. Offer middle paths, such as launching behind a flag to 5% of users with an automatic rollback, and escalate the decision to the person the policy names, with a recommendation.

> **New words**
> - **Error budget policy:** an agreed document stating what the team does at different levels of remaining budget.
> - **Staged rollout:** releasing a change to a small share of traffic first and increasing it gradually.
> - **Blameless review:** a post-incident analysis focused on how the system allowed the failure and not on who made a mistake.

### Check yourself

**1. A team has used 15% of its budget with 3 days left in the month. What does that suggest?**
They have plenty of room. They can ship more boldly, and if this is typical, they may be more careful than they need to be.

**2. Why agree the error budget policy before there is an incident?**
Because during one, each side has an interest in a particular answer. Agreed in advance, it is a shared rule and not a negotiation.

**3. You join a team with no observability. What is the first thing you do?**
Choose the most important user journey and define, in one sentence, how you would measure whether it is working for users. Instrumentation follows from that.
