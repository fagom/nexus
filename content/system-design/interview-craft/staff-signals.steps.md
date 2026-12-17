## 1
### The feedback nobody can act on

A very experienced engineer finishes a system design round. It felt excellent. They scoped it, estimated it, drew a clean architecture and answered every question. A week later the recruiter calls:

> *"The team really liked you. They felt it was a strong senior performance, but they didn't see enough staff signal."*

It is a maddening sentence, because **nothing was wrong.** This lesson is an attempt to say what was missing, concretely enough to practise.

### First, what senior looks like

It helps to fix the baseline exactly, **because all of it is still required.** Nothing that follows substitutes for it.

Take the prompt *"Design a notification service for our app."* A good senior answer:

- **Scopes it.** Push, email and SMS. Marketing campaigns out
- **Estimates it.** 50 million notifications a day, so about 500 a second, with bursts of 10,000
- **Designs it soundly.** An API writes to a queue. Workers per channel call the providers. Retries with backoff
- **Handles the standard failures.** Idempotency keys so nobody gets an OTP twice. A dead-letter queue
- **Makes reasonable trade-offs.** At-least-once delivery with deduplication, and why
- **Answers follow-ups well**

```
  services ──▶ API ──▶ queue ──▶ push worker   ──▶ APNs / FCM
                         ├─────▶ email worker  ──▶ provider
                         └─────▶ SMS worker    ──▶ provider
```

**That is a hire, at senior.** If your answers do not reliably look like this yet, the other lessons in this track are the priority, and this one can wait.

### Then what is different

Now listen to a staff candidate on the same prompt, in the first six minutes:

> "Before I design delivery, can I ask what's going wrong today? Usually when a company asks for a central notification service, the pain is that eight teams are each sending their own and a user gets eleven pushes in an hour. If that's it, then the hard part isn't sending. It's deciding what *not* to send, and getting eight teams to route through one place. I'd design very differently for that."

They have not drawn anything. **And they have changed what the problem is.**

That is the shape of nearly all of it. The difference is rarely more technical knowledge. **It is a wider frame: the problem behind the prompt, the conversation itself, the people who will run it, what it costs and what happens in year two.**

### Scope of responsibility

One way to hold the levels in your head is to ask what the person is taking responsibility for:

| | Is responsible for | Characteristic question |
|---|---|---|
| Mid | **That the code works** | "How do I build this?" |
| **Senior** | **That the system works** | "How should this be built, and what will break?" |
| **Staff** | **That it is the right system** | "Should we build this, and what is the actual problem?" |
| Principal | That the organisation's systems make sense together, over years | "What should be true of all our systems in three years?" |

Read your own last few designs against the third column. **Which question were you answering?**

### The five additions

The rest of the lesson takes them one at a time. Each is something observable, that an interviewer can write down:

1. **Frame the problem.** Question the premise and find the real constraint
2. **Drive the conversation.** Set the agenda and choose what deserves depth
3. **Design for operation.** SLOs, rollout and the life of the on-call engineer
4. **Treat cost as an input.** Know what it costs and which lever moves it
5. **Design the second year.** Migration, and what you deliberately don't build

### Two warnings

**It is additive.** A candidate who talks about organisational alignment for fifteen minutes and cannot explain how the queue handles a poison message has not shown staff signal. They have shown neither. **Depth is the price of admission**, and interviewers at this level will test it hard.

**It should appear inside the design, and not after it.** A common failure is to do a senior interview for 40 minutes and then recite *"and of course I'd consider cost, monitoring and migration"* in the last five. **A list of topics is not a signal.** *"SMS is 95% of the bill, so I'd send OTPs by push first and fall back to SMS after 15 seconds"* is a signal, and it happens in the middle of the design.

### For someone who already does this work

If you are senior staff, or operating near it, there is a particular trap worth naming. **You do most of these things every week and leave them out of interviews, because they feel too obvious to say.** You would never ship without a rollback plan, so you don't mention one.

The interviewer can only score what is said aloud. **Much of the preparation at this level is learning to narrate judgement that has become automatic.** A useful exercise: take a system you actually own, and explain it for ten minutes to a recording. Note every place where the real reason was *"because last year we had an incident where"*. **Those sentences are your staff signal.**

### Reading the diagram

One box: **senior baseline.** Everything added in the following steps will attach to it, and **the arrows run outward from it.** That is the right picture: each signal is an extension of a sound design, and none of them replaces it.

### What an interviewer will push on

*"Design a notification service."* Deliver the sound design, but before it spend a minute on the problem behind the prompt: who is in pain and why. Let the answer change the design visibly, for instance by making per-user rate limiting and preferences a central component.

> **New words**
> - **Signal:** in hiring, observable evidence that a candidate operates at a given level.
> - **SLO:** service level objective. A target for a measurable property of a service, such as "99.9% of OTPs delivered within 10 seconds".

### Check yourself

**1. A candidate produces a flawless architecture for exactly the prompt given and never questions it. Which level does that most suggest?**
Senior. The design is sound, but there is no evidence of examining whether it is the right problem.

**2. Why is listing "cost, monitoring, migration" at the end of an interview a weak signal?**
It names topics without applying them. The signal comes from a specific judgement made during the design that changes a decision.

## 2
### The prompt is a symptom

Someone senior to you walks over and says: *"We need to move the orders service to Kafka."*

A good engineer asks how many partitions. **A staff engineer asks what happened.** And it turns out that checkout times out whenever the invoicing system is slow, because it calls invoicing synchronously. **The fix is to stop waiting for invoicing**, which might be a background job and an afternoon's work.

An interview prompt is very often the same kind of sentence: **a proposed solution, with the problem removed.** The first staff skill is putting the problem back.

It has three parts, and they are the three phrases in the step: **question the premise, find the real constraint and cut scope with a reason.**

### Question the premise

Not by being contrary. By asking what the system is **for**, in one or two sentences, early.

| Prompt | Senior opening | Staff opening |
|---|---|---|
| "Design a cache for our product API" | "What's the read/write ratio?" | **"What's slow today? If it's one query with a missing index, I don't want to add a cache at all."** |
| "Design real-time analytics" | "What's the event volume?" | **"Who looks at it, and what do they do differently if it's a second old or an hour old?"** |
| "Split our monolith into microservices" | "Let's find the service boundaries." | **"What are we hoping gets better? If it's deploys blocking each other, there may be a much cheaper fix."** |
| "Design a new internal deploy platform" | "Which languages must it support?" | **"Why are teams not happy with what exists? I'd hate to build something they don't move to."** |

The pattern in the right column: **each question, if answered a certain way, would change or cancel the project.** That is the test for a good one.

### Then accept the answer

This matters a great deal in an interview specifically. **You ask once. If they say "assume we've established that we need the cache", you say "great" and design an excellent cache.** You have already received the credit for asking. Continuing to argue with the premise is a way of failing.

### Find the real constraint

Every problem lists many requirements. **Usually one of them dominates the design**, and identifying it early is a strong signal, because it tells you where to spend the hour.

Ask: *which single requirement, if you removed it, would make this problem easy?*

```
Design flight seat booking
  search, seat maps, payments, emails, loyalty points...
  remove "two people must never get the same seat"  → it's a CRUD app
  so: THAT is the problem

Design a system to show live cricket scores
  scores, commentary, history, notifications...
  remove "20 million people at once"                → it's a blog
  so: read fan-out is the problem

Design document storage for a hospital
  upload, search, sharing, previews...
  remove "we must be able to prove who saw what"    → it's Dropbox
  so: access control and audit are the problem
```

Then say it, in one sentence, to the interviewer:

> "I think the whole difficulty here is that two people can't get the same seat. Everything else is fairly standard, so I'd like to get to a simple version quickly and spend most of our time on that."

**That sentence does more for your score than any box you will draw.**

### Constraints that aren't technical

At staff level, the binding constraint is frequently not about computers, and noticing that is part of the signal:

- **A date.** *"If this has to ship before the Diwali sale in ten weeks, a rewrite is out. What's the change that survives that week?"*
- **A team.** *"Three people will run this. That rules out operating our own Kafka."*
- **A regulation.** *"Payment data for Indian users has to stay in India. That decides the regions before anything else does."*
- **Other teams.** *"This only works if eight teams integrate with it, so the API has to be adoptable in an afternoon."*

### Cut scope, with a reason

Everybody cuts scope. **The difference is in the because.**

> ✗ "I'll leave analytics out."

> ✓ "I'll leave analytics out. It can be built later from the event log without changing anything we decide today."

> ✓ "I'll keep multi-currency **in**, even though it's tempting to defer it. How we store money is very expensive to change once there are a year of rows."

The two good versions reveal the actual skill: **sorting scope by how expensive it is to add later.** Things that can be bolted on are cut freely. Things that are baked into the data model are decided now.

| Cheap to add later, so cut it | Expensive to add later, so decide now |
|---|---|
| Analytics dashboards | **The partition key** |
| An admin UI | **How ids are generated and exposed** |
| Email templates | **Tenancy**: is every row owned by an organisation? |
| A recommendation feature | **How money and time are represented** |
| Read caching | **Data residency** |

### Putting it together

Ninety seconds, at the start of *"Design a feature flag system."*

> "Can I check what's driving this? I can imagine two quite different systems: one so product can run experiments, and one so on-call can switch off a broken feature at 3 am. … The second. Great.
>
> Then I think the real constraint is that it has to work while other things are on fire, including itself. So flag checks must never make a network call, and apps must keep their last known values if the service is down. That's where I want to spend our time.
>
> I'll leave out experiment statistics, which can be added later without changing this. I'll keep the audit log in, because 'who turned payments off' is a question we'll need to answer from day one."

**Premise, constraint, scope, each in a couple of sentences.** And the design that follows will be a good deal better for it.

### Reading the diagram

A new box: **frames the problem**, attached to the baseline. It is drawn first among the additions because it happens first in the hour, **and because it changes the contents of every other box.**

### What an interviewer will push on

*"Design a rate limiter."* Ask what it is protecting against, since abuse control and fair usage between paying tenants are different systems. Name the dominant constraint, for example that it sits on every request and so must add almost no latency and must have a defined behaviour when it fails. Cut scope with a note on what is cheap to add later.

> **New words**
> - **Premise:** the assumption underlying a request, such as that a new system is needed at all.
> - **Binding constraint:** the requirement that most limits the set of workable designs.

### Check yourself

**1. You are asked to design a caching layer because a dashboard is slow. What one question comes first?**
What specifically is slow and why. If it is an unindexed query, a cache may be the wrong fix.

**2. Which is safer to defer, an admin UI or the tenancy model, and why?**
The admin UI. It can be added later without changing stored data, while retrofitting tenancy touches every table and query.

## 3
### Who is running this interview?

There is a simple test that interviewers at this level apply, sometimes without naming it: **if I had said nothing for 45 minutes, would I still have got a good session out of this person?**

At senior level, it is fine for the interviewer to provide the structure: *now tell me about storage, now what if this fails.* **At staff level, the structure is supposed to come from you**, because in the job it will. Nobody hands a staff engineer the agenda for an ambiguous problem. That is why the problem was given to them.

Driving has three components: **set the agenda, watch the clock and choose what deserves depth.**

### Set the agenda

One sentence, after framing, that says where the hour is going. **Write it on the board.**

> "Here's how I'd use the time. Ten minutes to get a simple end-to-end design. Then I think there are two hard parts, double booking and what happens when the payment provider times out, and I'd give each about twelve minutes. Last five for rollout and risks. Does that match what you want to see?"

```
plan
  [10]  simple design, end to end
  [12]  hard part 1: double booking
  [12]  hard part 2: payment timeouts
  [ 5]  rollout, risks
```

This is worth a surprising amount. **It shows that you have already seen the whole problem**, it gives the interviewer an easy moment to redirect you toward their rubric and it gives you something to return to when you get pulled sideways.

### Choose what deserves depth

This is the central judgement, and it is where staff candidates most visibly differ. **A system has fifteen parts. Two of them matter.**

A useful way to rank them in your head is by two questions: **how bad if we get it wrong, and how hard to change later?**

```
                      hard to change later
                               ▲
                               │
          partition key        │      how we prevent
          public API shape     │      double booking
                               │
        ───────────────────────┼───────────────────▶  bad if wrong
                               │
          email templates      │      cache TTL
          admin UI             │      retry counts
                               │
```

- **Top right: go deep.** This is the interview
- Top left: decide deliberately, in a minute
- Bottom right: state a sane value and say it'll be tuned
- **Bottom left: mention it or don't**

And the other half of the skill: **say what you are not going deep on, and why.**

> "Auth and the search page are both standard here, so I'll draw them as boxes and not spend time inside them. Tell me if you want either."

Declining to explain something you obviously know is a confident move, and it buys ten minutes for the part that will differentiate you.

### Depth has to be real

Driving does not mean staying high. **When you reach the chosen problem, go all the way down**, to the level of specific failure and specific mechanism.

> ✗ "For payment timeouts we'd want retries and good error handling."

> ✓ "The bad case is that we call the provider, it charges the card and the response is lost. If we retry naively we charge twice. So the booking gets an idempotency key before the first attempt, and we persist `payment_pending` before calling out. On a timeout we don't retry blind: we query the provider by that key. And there's a sweeper for rows stuck in pending for more than ten minutes, because the process can die between any two of those lines."

The second is what *"deep on the riskiest part"* means. **A staff candidate who cannot produce that paragraph has a problem that no amount of framing fixes.**

### Watch the clock, out loud

Narrate time at the transitions. It takes three seconds and it is one of the most reliable signals of someone who has run things.

> "We're at 24 minutes. I'm happy with double booking. I want to leave a real ten for payment timeouts, so I'll park the seat-map caching question."

And when you have overrun, say that too: *"I spent longer there than I planned, so I'll do the second one a bit more briefly."* **That is re-planning in public**, which is most of what technical leadership looks like.

### Keep a parking lot

A corner of the board for things that are real and not now.

```
later
  - group bookings
  - airline changes the aircraft
  - GDPR deletion vs audit log
```

It lets you acknowledge a tangent without taking it, and at the end it is a ready-made list of risks and next steps.

### Driving with a passenger

The opposite failure exists, and it is a serious one: **the candidate who drives over the interviewer.** Forty minutes of fluent monologue, and the interviewer never got to ask the three questions on their form.

The balance is a rhythm:

| Do | Rather than |
|---|---|
| Propose a direction, with an alternative: *"Payments next, unless you'd rather see search."* | "What should I do now?" |
| **Stop talking completely when they start** | Finishing your paragraph over them |
| Treat their question as the new top priority | "I'll come back to that" |
| Return to the plan afterwards, by name | Losing the thread |

A good rule: **every five to eight minutes, there should be a natural gap in which they could speak without interrupting you.**

### When you are challenged

At this level, some pushback will be deliberately wrong, to see what you do with it. *"I don't think you need the idempotency key, the provider will dedupe."*

Disagree the way you would with a colleague: **concretely, without heat and with a way to settle it.**

> "Some do, if we pass them a key, which is the same idea. If we don't send one, two identical requests look like two purchases to them. I'd want to read their docs, but I wouldn't ship it on the assumption."

And when they are right, **take it immediately and use it**: *"You're right, and that means I can drop the sweeper for that case."*

### Reading the diagram

Two new boxes: **drives the agenda** and **deep on the riskiest part.** They are drawn as a pair on purpose. **Agenda without depth is facilitation, and depth without agenda is a very good senior interview.** The signal is in having both.

### What an interviewer will push on

*"Design a ticket booking system. I'll mostly let you drive."* Propose a timed plan on the board within the first few minutes, name the two hard problems and why they are the hard ones, explicitly skip the standard parts, go to mechanism-level depth on the first hard problem and narrate the clock at each transition.

> **New words**
> - **Parking lot:** a visible list of valid topics deferred so the discussion can stay on its main line.

### Check yourself

**1. You have identified six interesting problems. How do you pick the two for deep dives?**
Rank them by how costly it is to get them wrong and how hard they are to change later, and take the two highest on both.

**2. Give a sentence that skips a part of the system without looking as though you can't do it.**
"Login here is completely standard, so I'll draw it as one box. Happy to open it up if it's useful to you."

## 4
### The design is finished. It is also 3 am

Here is a design for a payments webhook processor: an endpoint, a queue, workers and a database. It is correct. Every box is justified.

Now put yourself in the life of the person who owns it. **It is 3:12 am, eight months from now, and their phone rings.** Merchants say that orders are not being marked as paid. They open a laptop.

- *How do they find out whether it's our problem or the provider's?*
- *How many payments are affected?*
- *Is it safe to restart the workers?*
- *Can they replay the last six hours?*
- *Would replaying send customers a second receipt?*

**If the design has no answers to these, it isn't finished.** The fourth staff signal is that you design for the people running it, and it shows up as four topics: **SLOs, rollout, failure drills and on-call load.**

### SLOs: decide what "working" means

Begin by defining success as something measurable, **from the user's point of view.**

> ✗ "We'll monitor CPU, memory and error rates."

> ✓ "The thing that matters to a merchant is that a paid order shows as paid. So the SLO is: **99.9% of payment events reflected on the order within 60 seconds.** I'd page on that. CPU is something I look at after I've been paged."

The second sentence determines the monitoring, the alerting and several design choices, such as that every event needs a timestamp from the moment it arrived.

It is worth being fluent with what the nines cost:

| Target, over 30 days | Allowed failure | What it takes |
|---:|---:|---|
| 99% | 7 hours | A person who notices |
| **99.9%** | **43 minutes** | Good alerts, a fast rollback |
| 99.99% | 4 minutes | **Automated failover.** A human can't respond in time |
| 99.999% | 26 seconds | Multi-region, and a large team |

*"Do we need four nines here? Because that changes this from one region to two, and roughly doubles the cost"* is a staff sentence.

### Alert on symptoms, and on silence

Two specifics that reveal experience:

- **Page on what users feel**, such as the SLO being missed. Causes go on a dashboard
- **Alert on the absence of work.** If the provider silently stops sending webhooks, the error rate is a perfect 0%. **"No payment events in 10 minutes during business hours" is often the most valuable alert in the system**

### Rollout: how it gets into production

For any new system or risky change, spend thirty seconds on how it is introduced **and how it is undone.**

```
1. deploy dark: it processes events and writes nowhere.
   compare its decisions with the old system's for a week
2. switch 1% of merchants, behind a flag
3. 10%, 50%, 100%, watching the 60-second SLO at each
4. at every stage: rollback is flipping the flag back
5. keep the old path for one month, then delete it
```

The important questions are **what is the blast radius if this is wrong, and how long does it take to undo.** A design in which a mistake affects 1% of merchants for two minutes is a different proposition from one in which it affects everyone until a deploy finishes.

And say which changes **cannot** be rolled back, since those deserve extra care: a dropped column, emails that have been sent and money that has moved.

### Failure drills: walk it through

Take the two or three most likely incidents and narrate them **as the person responding.** This is very persuasive in an interview, because it is hard to fake.

> "Say a bad deploy makes the workers drop events for six hours. Because we store the raw webhook before doing anything with it, recovery is: roll back, then replay from six hours ago. Replay is only safe because processing is idempotent on the provider's event id. And receipts go through a separate job that checks whether one was already sent, **because the worst version of this incident is that we fix it and email 40,000 people twice.**"

Notice that walking through the incident produced three design requirements: **store raw input, idempotent processing and guarded side effects.** That is why you do it during the design.

A standard set to run:

- A dependency is **down** for an hour
- A dependency is **slow**, which is usually worse
- **A bad deploy** ran for six hours before anyone noticed
- **One poison message** crashes every worker that picks it up
- Traffic is **ten times normal** for twenty minutes

### On-call load: the cost that doesn't appear on the diagram

The last topic is the most distinctively senior-staff. **A system's operating cost in human attention is a property of its design.**

Ask: *how many times a week will this need a person?*

| Design choice | Human cost |
|---|---|
| Failed events go to a dead-letter queue that someone inspects | **A recurring chore, for ever** |
| Failed events retry with backoff for 24 hours, and only then alert | Most resolve themselves |
| A nightly job that must be re-run by hand if it fails | A page, a few times a month |
| The same job, idempotent and self-catching-up on the next run | **Nothing** |
| Adding a new merchant needs a config change by our team | **A ticket per merchant.** Make it self-service |

> "I'd rather make the nightly reconciliation idempotent and have it process anything unreconciled, and not just yesterday. Then a failed run fixes itself the next night and nobody is woken up."

One sentence, and it tells the interviewer that you have carried a pager for something you built.

### The runbook test

A compact way to check a design before you leave it: **could someone who didn't build this handle its most common incident at 3 am, with a one-page runbook?** If the recovery procedure is long, subtle or requires understanding the internals, that is feedback about the design.

### How much of this to say

In a 45-minute interview, perhaps five minutes in total, **and mostly woven in.** One SLO when you state requirements. One failure walkthrough inside a deep dive. Rollout and the main alert in the wrap-up. **A separate fifteen-minute monologue on observability would be a mistake.**

### Reading the diagram

A new box: **operability · SLOs.** Take the last system you designed for practice and ask the five 3 am questions from the top of this step. **Each one you cannot answer is a missing piece of that design.**

### What an interviewer will push on

*"How would you know this is working in production?"* Give one user-facing SLO with a number and a window, page on that and on absence of traffic, describe a staged rollout with a fast rollback and walk through the most likely incident including how you replay safely.

> **New words**
> - **Runbook:** written steps for diagnosing and resolving a known operational problem.
> - **Error budget:** the amount of failure an SLO permits over a period, such as 43 minutes a month at 99.9%.
> - **Dark launch:** running new code on real traffic without letting its output take effect, to compare it with the existing system.

### Check yourself

**1. A webhook consumer's error rate is 0% and merchants report that orders haven't updated for an hour. Which alert was missing?**
An alert on absence, such as no events received or processed in the last ten minutes, or the end-to-end freshness SLO.

**2. What three properties make "replay the last six hours" a safe recovery step?**
The raw inputs were stored, processing is idempotent and external side effects such as emails are guarded against repetition.

## 5
### "What does this cost?"

A candidate has designed a system that transcribes every customer support call and stores the recordings for ever. It is a good design. The interviewer asks: **"Roughly what would this cost to run?"**

Many strong engineers say *"I'd have to look up the prices."* **A staff engineer says:**

> "Call it 100,000 calls a day at six minutes. Transcription at about half a rupee a minute is ₹3 lakh a day, so roughly ₹9 crore a year. Storage is maybe ₹30 lakh. Compute is noise. So this is a transcription bill with some software around it, and if we need to halve it, the question is whether we have to transcribe every call or only the ones someone opens."

That took twenty-five seconds. **The prices were approximate and the conclusion is solid.**

The step's summary has two parts: **say what it costs per request, and which lever halves it.**

### Unit cost

The useful form of a cost is **per unit of something the business understands**: per call, per order, per active user, per thousand requests.

Why per unit? **Because it can be compared with what the unit earns.**

```
food delivery, per order
  our commission                 ₹60
  maps and routing API calls     ₹ 4
  SMS updates (5 × ₹0.20)        ₹ 1
  compute and storage            ₹ 0.50
```

Now a proposal to send five more SMS per order can be discussed properly. **It is another rupee on every order, for ever.** And a proposal to spend a month optimising compute can be discussed too: it is chasing part of fifty paise.

### Doing it in an interview

Three moves, under a minute:

1. **Take the volume you already estimated**
2. **Multiply by the price of the one or two expensive things**
3. **Say which line dominates**

You need only rough prices, and it helps to know the order of magnitude of a few:

| Resource | Very roughly |
|---|---:|
| Object storage | ~$20 per TB per month |
| **Internet egress** | **~$50–90 per TB** |
| A mid-sized server | ~$100–300 per month |
| A managed database with replicas | ~$500–3,000 per month |
| RAM, as cache capacity | **roughly 100× the price of object storage** per GB |
| An SMS | fractions of a rupee to a few rupees |
| A call to a large LLM | **from a fraction of a cent to several cents** |

Say *"roughly"*, and say that you would check. **Nobody is testing whether you know a price list.** They are testing whether cost enters your reasoning at all.

### It is nearly always one line

This is the most useful empirical fact here. **In most systems, one item is more than half of the bill.** Recognising which is most of the work.

| System | The line that dominates |
|---|---|
| Video streaming | **Egress bandwidth** |
| Photo storage | Storage of originals, then egress |
| OTP and notification service | **SMS** |
| An LLM feature | **Model tokens** |
| Logging platform | Ingest and indexing, **of logs nobody reads** |
| Internal CRUD tool | **The engineers** |

The last row is not a joke. **For a system running on ₹40,000 of infrastructure a month, three months of two engineers to make it 30% cheaper is a very bad trade**, and saying so is a strong signal.

### Find the lever

Once you know the dominant line, ask: **what single change would cut it in half?** There is usually a standard answer.

| Dominant cost | Levers |
|---|---|
| Egress | A better CDN hit rate. **Smaller files, or a better codec** |
| Storage | **A retention policy.** Cold tiers. Compression |
| SMS | **Try push first, and send SMS only if it isn't delivered in 15 s** |
| LLM tokens | **Cache the prompt prefix. Route easy cases to a smaller model.** Trim the context |
| Database | A cache for the hottest reads. Archive old rows |
| Idle compute | Autoscale. Move batch work to spot capacity |

And every lever has a price of its own, which you should name, because this is still a trade-off:

> "Push-first OTP would cut the SMS bill by maybe 60%. The cost is that login takes 15 seconds longer for people whose push doesn't arrive, so I'd A/B it and watch login completion before rolling it out."

### Cost as an input, and not a review

The box in the diagram says *cost as a design input*, and the distinction is in the timing. **Cost mentioned at the end is a comment. Cost mentioned in the middle changes the architecture.**

Watch it change one:

> **Without:** "Every uploaded video is transcoded into six resolutions."
>
> **With:** "Transcoding will be our biggest compute cost, and I'd expect most uploads to be watched fewer than ten times. So I'd produce two resolutions on upload and create the rest when a video passes a hundred views. That probably cuts transcoding by two thirds, and the cost is that the first viewers of a video that suddenly takes off get fewer quality options for a few minutes."

The second is a different design, and a better one, **and it exists only because cost was in the room while the decision was being made.**

### Think at 10×

One more question worth asking aloud: **which cost grows faster than the business?**

Most costs grow in line with users, which is fine. Some do not:

- A feature where every user's action notifies all their followers grows with **users × followers**
- A nightly job that recomputes everything from the beginning grows with **all of history**
- Logs kept for ever grow **even if traffic is flat**

> "The thing I don't like is that reconciliation rescans all orders every night. It's cheap today and it grows with our entire history. I'd make it incremental now, while that's a two-day job."

### Try it

Thirty seconds each, aloud: dominant cost, and the lever.

1. A service that stores dashcam footage from 50,000 trucks
2. A "summarise this thread" button in an internal chat tool, clicked 5 million times a day
3. A leave-request app for a 300-person company

One set of answers:

1. **Storage and upload bandwidth.** Lever: keep full footage only around flagged events and expire the rest after 7 days
2. **Model tokens.** Lever: cache the summary per thread version, since many people click on the same thread, and use a small model
3. **Engineering time.** Lever: buy it. There is nothing here worth building

### Reading the diagram

A new box: **cost · unit economics.** To practise, take any lesson in this track, find its final diagram and ask: **which single box sends the largest invoice?** Then check whether the design did anything about that box.

### What an interviewer will push on

*"Finance says this is too expensive. Cut it by half."* Break the bill into lines from the volume estimates, identify the dominant one, propose the one lever that moves it most and state what that lever costs the user or the system. Then say how you'd verify it on a slice before rolling out.

> **New words**
> - **Unit economics:** cost and revenue expressed per unit of business activity, such as per order.
> - **Egress:** data transferred out of a cloud provider or data centre, usually billed per byte.

### Check yourself

**1. A service sends 2 million SMS a day at ₹0.25 each. What is the annual bill, roughly?**
₹5 lakh a day, so about ₹18 crore a year.

**2. A system costs ₹50,000 a month to run. An engineer proposes a three-month rewrite to cut that by 30%. What do you say?**
That it saves about ₹15,000 a month, far less than the salary cost of the rewrite, so it isn't worth doing for cost reasons alone.

## 6
### It is never a green field

Every practice problem in system design begins from nothing. **Almost no real staff work does.** There is a system already. It is six years old, it makes the company its money, forty other things depend on it and nobody is allowed to turn it off on a Friday.

So the last signal is about time: **how you migrate without downtime, and what you deliberately leave for later.**

The question often arrives explicitly, in the last ten minutes: *"This is nice. We currently have all of this in one Postgres database, taking live traffic. How do we get from there to here?"*

### "We'll migrate the data over a weekend"

That answer assumes a period when the system is off, a copy that works first time and no need to come back if it doesn't. **None of the three is usually true.**

The shape of a good answer is always the same: **run both systems side by side, move traffic gradually and keep every step reversible.**

### The standard sequence

Moving orders from the old database to a new one, while customers are ordering:

```
                     writes go to      reads come from
 0. today               OLD                OLD
 1. dual write          OLD + NEW          OLD
 2. backfill history    OLD + NEW          OLD
 3. verify              OLD + NEW          OLD   (also read NEW, compare)
 4. shift reads         OLD + NEW          NEW   1% → 10% → 100%
 5. shift writes        NEW                NEW
 6. clean up            NEW                NEW   delete OLD, months later
```

And narrated, with the reason for each step:

1. **Start copying new writes** to the new store, via the change log or an outbox. Users notice nothing
2. **Backfill the past** in the background, throttled so it doesn't hurt production
3. **Verify before trusting.** Read from both and compare results for real traffic. *This is where you find that the old system stores some timestamps in IST*
4. **Move reads**, a percentage at a time, behind a flag. **Rollback is the flag**
5. **Move writes**, keeping a reverse copy to the old store for a while, so that even this can be undone
6. **Delete the old system.** Schedule it. **A migration that stops at step 5 has left you running two systems for ever**

The sentence that carries it, in an interview:

> "At every step I want to be able to go back in minutes, and I don't move to the next step until a comparison says the previous one is correct."

### Name the point of no return

A refinement that distinguishes people who have done this. **Most steps are reversible and one or two are not.** Say which.

> "Everything up to shifting writes can be undone with a flag. Once the new store is accepting writes that the old schema can't represent, such as split payments, we can't go back. So I wouldn't ship split payments until a month after the cutover."

### Migrate the people

The part that is not technical, and that staff interviews reward. If other teams call the thing you are changing, **the migration is mostly theirs, and it will take as long as the slowest of them.**

- **Who has to change code?** Find out from traffic logs, and not from asking around
- **Make their part small.** Keep the old API working as a shim over the new system, so most teams change nothing
- **Make progress visible.** A dashboard of remaining callers by team
- **Do the last mile yourself.** Open the pull requests for the final few teams

> "Twelve services read this table directly. I wouldn't ask twelve teams to migrate. I'd put a view with the old shape in front of the new tables, so their queries keep working, and move them onto the API over two quarters."

### What you deliberately don't build

Now the second half of the step, and the callout:

> **Simpler is a staff signal: show what you chose not to build.**

It runs against interview instinct, which says that more boxes show more knowledge. **At this level the opposite is true.** Anyone can add Kafka to a diagram. **Judgement is visible in what was left out, on purpose, with a condition for adding it later.**

The form has three parts: **what, why not now and what would change that.**

> "I'm not splitting this into microservices. It's one team, and the module boundaries will do the same job for now. If we get to three teams blocking each other's deploys, payments is the first thing I'd pull out."

> "I'm not building multi-region. Our SLO is 99.9% and one region with three zones meets it. I'd revisit it if we take on a customer who contractually needs four nines."

> "I'm not adding a cache. At 300 reads a second the database doesn't notice, and a cache would give us invalidation bugs for free."

A useful habit is to keep the list on the board, next to the design, under its own heading:

```
NOT BUILDING (yet)
  multi-region      until: an SLO above 99.9%
  microservices     until: 3+ teams blocked on deploys
  Kafka             until: a second consumer of these events
  custom ML ranking until: rules stop moving the metric
```

**An interviewer who sees that box has very little left to wonder about.**

### But leave the doors open

Simple now is only good if it does not make later impossible. **So spend a little on the few decisions that are expensive to retrofit.**

| Don't build | But do, today, for almost nothing |
|---|---|
| Sharding | **Put `tenant_id` on every row and in every query** |
| Multi-region | Use ids that are unique without coordination |
| An event platform | **Write domain events to an outbox table** |
| A second service for payments | Keep payments in its own module, behind one interface |

Each right-hand cell is a day or less, **and turns a future rewrite into a future migration.**

### A complete ending

Here are the five signals in the last three minutes of one interview, for a booking system. None of it is announced as a topic.

> "To wrap up. The thing that shaped this design was that two people must never get the same seat, so that's a database constraint and everything else is kept boring around it.
>
> I'd page on one thing: bookings paid but not confirmed within a minute. The biggest cost is payment fees and SMS, and of the two we can only move SMS, by trying WhatsApp first.
>
> To get there from your current system I'd dual-write, compare for two weeks and shift reads by venue, smallest first. The only irreversible step is retiring the old seat ids.
>
> And I'm deliberately not building dynamic pricing or multi-region yet. I'd pick up the first when occupancy data exists and the second when we sell outside India."

Framing, operation, cost, migration and restraint, **in about fifty seconds.**

### How to practise all of it

Reading this lesson will change nothing by itself. Three exercises will:

1. **Re-do an old problem with the five questions on a card**: what's the real problem, what are the two things that matter, what pages me, what's the biggest bill and what am I not building
2. **Write up a migration you actually lived through**, in one page, as the six steps. You will use it in both design and behavioural rounds
3. **Record a 45-minute mock and count two things**: how many times you stated something you chose *not* to do, and how many numbers you said that had a rupee or a minute attached. Do it again a week later

### The whole answer, in one minute

> "On top of a sound senior design I do five things. I check what problem we're really solving and name the constraint that dominates. I set the agenda and go deep on the one or two parts that are costly to get wrong. I design for operation, with a user-facing SLO, a staged rollout and a walked-through incident. I treat cost as an input, per unit, and name the lever on the biggest line. And I plan the path from today's system in reversible steps, and say what I'm deliberately not building and what would change that."

### Reading the diagram

The complete picture: the **senior baseline** in the middle and the additions around it, ending with **evolution · migration · teams.** Every arrow starts from the baseline. **Point at each outer box and say the one sentence you would actually speak in an interview to demonstrate it.** Where no sentence comes, that is the next thing to practise.

### What an interviewer will push on

*"How would you get from our current system to this one?"* Dual write, backfill, verify by comparing reads, shift reads by percentage, shift writes, then delete the old path, with a rollback at each step and the irreversible point named. Mention how dependent teams are kept unblocked, and what you would leave out of the first version.

> **New words**
> - **Dual write / backfill:** sending new changes to both the old and new systems / copying existing historical data into the new one.
> - **Cutover:** the moment a new system becomes the authoritative one.
> - **Shim:** a thin layer that keeps an old interface working on top of a new implementation.

### Check yourself

**1. In a database migration, why are reads shifted before writes?**
Shifting reads is easily reversible while the old store is still authoritative, and it lets you verify the new store on real traffic before trusting it with writes.

**2. Improve this: "We could add Kafka later if needed."**
For example: "I'm not adding Kafka. We have one consumer of these events, so an outbox table is enough. I'd add it when a second or third team needs the stream."

**3. Name the three parts of a good "not building this" statement.**
What you are leaving out, why it isn't needed now and the condition under which you would add it.
