## 1
### The first five minutes

The interviewer says: **"Design WhatsApp."** And then says nothing.

Two candidates hear this. The first picks up the pen and draws a load balancer. Thirty minutes later they have a detailed design for group video calls, and the interviewer wanted to talk about delivering a message to a phone that is switched off.

The second says: *"Before I draw anything, I'd like to agree what we're building. Can I take five minutes on that?"* **The answer to that question is always yes**, and that candidate is now solving the right problem.

The prompt is vague on purpose. **Making it precise is the first thing being assessed.**

### What you are trying to leave with

Three lists, written where the interviewer can see them.

**1. What it must do.** These are the **functional requirements**: the features, as sentences with a user in them. Aim for three or four.

**2. What it need not do.** The things you are deliberately leaving out. **This list is as valuable as the first**, because it shows that you saw them.

**3. How well it must do it.** The **non-functional requirements**: how big, how fast, how reliable and how correct.

For WhatsApp, after five minutes the board might say:

```
IN
  - send a text message to one person
  - send to a group of up to 256
  - a message sent to an offline phone arrives later
  - sent / delivered ticks

OUT (for today)
  - voice and video calls
  - photos and files
  - search, backups, payments

TARGETS
  - 500M daily users, ~50 messages each
  - delivered in < 500 ms when both are online
  - never lose a message we acknowledged
  - messages in one chat appear in order
```

Twelve short lines. **Every later decision will point back at one of them.**

### The questions that get you there

You do not need to invent questions on the day. The same six work for almost any prompt:

| Ask | For WhatsApp | For a URL shortener |
|---|---|---|
| **Who uses it, to do what?** | People messaging contacts | Marketers making links, strangers clicking them |
| **What are the two or three core actions?** | Send, receive | Create a link, follow a link |
| **How many users, how active?** | 500M daily, 50 messages each | 1M links a day, 100M clicks |
| **What must be fast?** | Delivery | **The redirect.** Creation can be slow |
| **What would be really bad?** | **Losing a message** | **A link going to the wrong site** |
| **What can I leave out?** | Calls, media | Analytics, custom domains |

The fifth is the best of them. *"What would be really bad if it went wrong?"* finds the consistency and durability requirements in one question, without you having to say either word.

### Propose, don't interrogate

There is a failure in the other direction: fifteen minutes of questions, each handing the work to the interviewer.

Compare:

> ✗ "How many users are there? What's the read/write ratio? What latency do we want? Do we need search?"

> ✓ "I'll assume something like 500 million daily users and that messaging is the core, with calls and media out of scope. The things I think matter most are not losing messages and delivering in under a second. Does that match what you have in mind?"

The second takes fifteen seconds, shows that you know what the answers probably are **and leaves the interviewer to correct one thing if they want to.** State an assumption, then check it. That is the pattern for the whole hour.

### When they say "you decide"

They often will. It is not a trap. **Decide, say why in half a sentence and move.**

> "Then I'll cap groups at 256. Very large groups behave like broadcast channels and need a different fan-out, and I'd rather not design both today."

That sentence has just scored: a decision, a reason and evidence that you know what lies beyond it.

### When to stop

**Somewhere between five and eight minutes.** The test for being done is simple: *could two different engineers build roughly the same system from what is on the board?* If yes, move.

Close it out loud, because it gives the interviewer a last cheap chance to redirect you:

> "I think that's enough to start. I'll do some quick numbers, then the API and data model, then draw it. Stop me if you want to spend the time differently."

You have also just announced the agenda for the next forty minutes, which is the rest of this lesson.

### Reading the diagram

One box: **requirements, 5–8 min.** Six more will join it, one per step, and each has a time on it. **The times are the point of the diagram.** Most failed system design interviews are not failures of knowledge. They are a good first half and no second half.

### What an interviewer will push on

*"Design Instagram."* Don't draw yet. Propose a scope: posting a photo, following people and viewing a home feed, with stories, DMs and search out. State rough scale and the two targets that matter, feed latency and not losing uploaded photos, and ask if that matches what they had in mind.

> **New words**
> - **Functional requirement:** something the system must do, such as deliver a message.
> - **Non-functional requirement:** how well the system must do it: scale, latency, availability, durability, consistency.
> - **Scope:** the boundary between what you will design in this session and what you won't.

### Check yourself

**1. The prompt is "Design Uber". Write one in-scope feature, one out-of-scope feature and one non-functional target.**
For example: in, matching a rider to a nearby driver. Out, food delivery. Target, a driver is offered within 5 seconds of the request.

**2. Which single question best uncovers durability and consistency requirements?**
"What would be really bad if it went wrong?" The answer is usually a lost write or two users seeing contradictory state.

## 2
### Numbers, but only the ones that matter

The requirements say 500 million daily users and 50 messages each. Many candidates now spend eight minutes on long division, producing a column of figures that is never mentioned again.

**An estimate has one job: to change or confirm a design decision.** If it will not do either, skip it.

### The three that usually matter

For nearly every system, three numbers carry most of the weight:

1. **Requests per second, at peak.** Decides how many machines, and whether one database can take the writes
2. **Storage, and how fast it grows.** Decides whether you shard, and what kind of store
3. **Bandwidth.** Only interesting when the things being moved are large, such as photos or video

### Doing the sum in front of someone

You need one constant: **a day has about 100,000 seconds.** (It is 86,400. Round it.)

For the messaging system:

```
messages a day     500M users × 50        = 25 billion
per second         25 billion / 100,000   = 250,000
at peak            × 3                    ≈ 750,000 writes/s

size               25 billion × 200 bytes = 5 TB a day
                                          ≈ 2 PB a year
```

Four lines, under a minute, said aloud as you write them. The peak factor of three is a convention: traffic is not spread evenly over a day, and two to five times the average is a reasonable guess. **Say that you are guessing.**

### Then say what it means

This is the half that people leave out, and it is the half that scores. **Every number is followed by the word "so".**

> "750,000 writes a second, **so** this doesn't fit on one database. We'll partition from the start, probably by conversation, since that's also what we read by."

> "2 petabytes a year, **so** I want a store that scales horizontally and I want a policy for old messages."

> "Text messages are tiny, **so** bandwidth isn't interesting. I won't compute it."

Look at the third. **Saying which number you are not going to compute, and why, is itself a good signal.**

### A table of what numbers imply

Over time you build a feel for where the boundaries are. A starting set, deliberately rough:

| If you find | It suggests |
|---|---|
| Under ~1,000 writes/s | **One primary database is fine.** Say so, and keep it simple |
| ~10,000 writes/s | One primary is getting busy. Batching, a queue or partitioning |
| ~100,000+ writes/s | **Partitioned from the start.** Choose the key carefully |
| Reads are 100× writes | **Cache and read replicas.** Precompute where possible |
| Data under ~1 TB | Fits on one machine. **Sharding would be premature** |
| Data in petabytes | Horizontal store, tiering, a deletion policy |
| Large files | **Object storage and a CDN.** Keep them out of the database |
| p99 budget under ~100 ms | Few network hops. No cross-region calls on the path |

### The same move can simplify

Estimates are not only for justifying big architecture. **Some of the best ones remove it.**

Prompt: an internal tool for booking meeting rooms, 5,000 employees.

```
5,000 people × 4 bookings a day = 20,000 writes a day
                                = 0.2 writes a second
```

> "That's a fifth of a write per second, **so** this is one Postgres instance and one application server, with a unique constraint to stop double bookings. I don't want queues or a cache here. The interesting problem is the overlapping-bookings check."

A candidate who says that has saved twenty minutes and shown exactly the judgement that senior roles are hired for.

### If you get the arithmetic wrong

You will, occasionally, drop a zero. **It rarely matters**, because these are order-of-magnitude figures and the decision usually survives. If you notice, say so plainly and move on: *"That should be 250 thousand, not 25. It doesn't change the conclusion, we still partition."* Recovering calmly costs nothing.

If the interviewer offers a different assumption, **take it and re-run the one line it affects.** Do not defend your guess.

### Three to five minutes

That is the budget, including the conclusions. Then move to the API. If a number is needed later, during a deep dive, compute it then, **when you know what question it answers.** Estimates made at the point of use are often the most persuasive ones in the interview.

### Reading the diagram

A second box: **estimates, 3–5 min**, with an arrow from requirements. The arrow is real: the scale you agreed in the first box is the input to this one. **If you find yourself unable to estimate, the missing thing is usually a requirement**, and it is fine to step back and agree it.

### What an interviewer will push on

*"Roughly how much traffic are we talking about?"* Give average and peak requests per second from stated assumptions, plus storage growth, in under a minute. Then finish with the consequence: "so writes need partitioning, reads want a cache, and bandwidth isn't a concern."

> **New words**
> - **Back-of-the-envelope estimate:** a quick order-of-magnitude calculation from rounded assumptions.
> - **Peak factor:** the multiplier applied to average traffic to estimate the busiest period.

### Check yourself

**1. 20 million daily users each make 10 requests. What are the rough average and peak requests per second?**
200 million a day is about 2,000 a second on average, and perhaps 6,000 at peak.

**2. You compute that the total data set is 40 GB. What should you say next?**
That it fits comfortably on one machine, so sharding isn't needed and you won't design for it now.

## 3
### Pin it down before you draw it

You know what the system does and roughly how big it is. The temptation now is to draw boxes. **Hold off for five minutes and write two things first: the API and the data model.**

They are cheap, and they remove an extraordinary amount of ambiguity. Candidates who skip them tend to draw boxes labelled *service* with arrows between them, and then discover at minute thirty that they never decided what a message is.

### The API: three or four calls

Take the functional requirements and write one call for each. **Method, path, what goes in, what comes out.** That is all.

For a URL shortener:

```
POST /links
  { "url": "https://example.com/a/very/long/path" }
  → 201 { "code": "x7Kp2q" }

GET /{code}
  → 302  Location: https://example.com/a/very/long/path
  → 404  if unknown
```

Two calls, and look at how many questions they already raise, usefully:

- *Is the code random, or derived from the URL?*
- *302 or 301?* (A 301 is cached by browsers, so you stop seeing clicks)
- *What if the same URL is submitted twice?*

You can answer each in a sentence or park it as a deep-dive candidate. **Either way it is now visible.**

Do not write every endpoint. Nobody wants to watch you specify `DELETE` and pagination for eight resources. **The two or three calls on the critical path are enough.**

### Small details that signal experience

A few things that take five seconds to include and say a lot:

| Include | When | What it shows |
|---|---|---|
| **An idempotency key** | Anything that creates or charges | You know clients retry |
| **A cursor** for lists | Feeds, message history | You know offsets break on changing data |
| **A client-generated id** | Messages, offline clients | You've thought about duplicates |
| **The user comes from the auth token** | Always | You won't trust a `user_id` in the body |

### The data model: the main records

Then the two or three things that get stored. **Fields that matter and the key.** For messaging:

```
message
  conversation_id   ◀── partition key
  seq               ◀── order within the conversation
  sender_id
  body
  sent_at

membership
  conversation_id
  user_id
  last_read_seq
```

Ten lines, and several large decisions have been made in them: messages are partitioned by conversation, order is a per-conversation sequence number and read state is one integer per member and not a flag per message.

### Lead with the access patterns

The most useful habit here: **before choosing a database or a key, write down how the data will be read.** The reads decide the schema.

```
reads
  1. last 50 messages in conversation C      very often
  2. messages in C after seq N               on every reconnect
  3. conversations for user U, newest first  on app open
```

Now the choices explain themselves. Patterns 1 and 2 want `(conversation_id, seq)` as the key, so a read is one contiguous range on one partition. **Pattern 3 does not fit that key at all**, so it needs its own table or index, keyed by user.

And only now is the database question worth answering:

> "These are key lookups and range scans at very high write volume, with no joins on the hot path, so a wide-column store like Cassandra fits. If the write rate were a hundredth of this I'd use Postgres."

Compare that with *"I'll use Cassandra because it scales."* **Same choice. The first one is an argument.**

### SQL or NoSQL?

You will be asked, and there is a short honest answer. **Default to a relational database. Move off it for a named reason.**

| Reason | Then consider |
|---|---|
| Write volume beyond one primary, access by key | Wide-column or key-value |
| Full-text search | A search index, **alongside** the main store |
| Large blobs | Object storage, with the metadata in SQL |
| Ranking by score, live | An in-memory sorted set |
| Traversals many hops deep | A graph database, sometimes |
| **None of the above** | **Postgres** |

### Time

Six to ten minutes for both, and often less. **If the interviewer starts nodding, speed up.** This stage exists to make the drawing easy, and it can be compressed when the problem is familiar to both of you.

### Reading the diagram

Two more boxes: **API** and **data model**, three to five minutes each. Read the chain so far from left to right: what it does, how big, how it is called, what it stores. **Each box constrains the next one**, which is why the order is worth keeping.

### What an interviewer will push on

*"What does your schema look like, and why that database?"* List the two or three main reads first, choose the partition key so the most frequent read hits one partition and point out any read that key can't serve. Then name the database as a consequence, including the scale at which you'd have chosen Postgres.

> **New words**
> - **Access pattern:** a way the application reads or writes data, such as "last 50 messages in a conversation".
> - **Partition key:** the field that determines which shard or node holds a record.
> - **Idempotency key:** a client-supplied id that lets the server recognise a retried request.

### Check yourself

**1. A feed API returns posts with `?page=3`. New posts arrive constantly. What would you change?**
Use a cursor, such as `?before=<post_id>`. With page numbers, new posts shift the items so users see duplicates or miss some.

**2. An orders table is partitioned by `order_id`. The most common read is "all orders for this customer". What is the problem?**
That read has to query every partition. Partitioning by customer id, or keeping a second table keyed by customer, serves it from one.

## 4
### Now draw

Twenty minutes in, at most. You have requirements, numbers, an API and a schema. **Drawing is now almost mechanical**, which is the reward for the previous three steps.

The instruction for this stage is very specific: **draw the path of one write, end to end. Then the path of one read. Before you optimise anything.**

### Trace the write

Take the most important write and follow it as a story. For messaging: *Asha sends "on my way" to Vik.*

```
 Asha's phone
      │  1. send
      ▼
  ┌─────────┐    2. store     ┌──────────────┐
  │  chat   │ ──────────────▶ │  messages    │
  │ service │                 │  (by conv)   │
  └─────────┘                 └──────────────┘
      │  3. who holds Vik's connection?
      ▼
  ┌──────────┐   4. push
  │ gateway  │ ──────────▶  Vik's phone
  └──────────┘
```

And narrate it while drawing:

> "Asha's phone sends over its WebSocket to the chat service. The service assigns a sequence number and writes the message, and only then acknowledges to Asha, which is her first tick. It looks up which gateway holds Vik's connection and pushes it there. Vik's phone acks, which is the second tick."

**Numbered arrows and a spoken sentence per arrow.** An interviewer can follow that, and can stop you at any arrow.

### Trace the read

Then the other direction, on the same picture: *Vik opens the app after a flight.*

> "His phone reconnects and sends the last sequence number it has for each active conversation. The service does a range read, everything after that number, and returns it."

Two paths, and between them they have introduced nearly every box the system needs. **A box that is on neither path probably doesn't need to be drawn yet.**

### Start with the simple version that works

The most common mistake at this stage is drawing the final architecture first: Kafka, Redis, three caches, a CDN and a service mesh, all at once, none of them motivated.

**Draw the simplest thing that satisfies the requirements. Then add each component in response to a problem that you name.**

> ✗ "We'll have a load balancer, then Kafka, then Redis, then..."

> ✓ "If Vik is offline, step 3 finds no connection. The message is already stored, so nothing is lost, but he needs waking up. That's when we need a push notification service. I'll add it here."

The second version teaches the listener why the box exists. It also protects you from the question *"why do you need Kafka?"*, because **you never add anything you can't answer that about.**

### What each common box is for

It helps to have the trigger for each in your head:

| Add | When you can say |
|---|---|
| Load balancer | "One server can't take the traffic, or must be allowed to fail" |
| **Cache** | "The same data is read far more often than it changes" |
| Read replica | "Reads exceed what the primary can serve, and slight staleness is fine" |
| **Queue** | "This work needn't finish before we reply, or arrives in bursts" |
| Object storage + CDN | "These are large files, read from many places" |
| Search index | "Users search by content, and the primary key can't do that" |
| Sharding | "The data or the writes exceed one machine. **Here is the number**" |

### Keep the board readable

Some unglamorous advice that makes a real difference:

- **Left to right.** Clients on the left, storage on the right
- **Label arrows with verbs**: *store*, *push*, *after seq 41*
- **Name boxes by what they do**, such as *fan-out worker*, and not *Service B*
- **Leave space.** The deep dive will need room next to the interesting box
- **Don't erase for optimisations.** Add to the picture, so that its history stays visible

### Say what you are skipping

As you draw, there will be real concerns that would derail you. **Name them, park them in a list at the side and keep moving.**

```
come back to:
  - ordering when Asha has two devices
  - group of 256: fan-out cost
  - gateway crashes with 50k connections
```

This does two things. It shows that you saw them. **And it becomes the menu for the deep dive**, which is the next step.

### Ten minutes

Then stop, even if the picture could be better. **A complete, plain design at minute 25 is worth far more than a beautiful half of one at minute 40.** Check in before moving on:

> "That works end to end for one-to-one messages. Does it match what you expected, before I go deeper?"

### Reading the diagram

A fifth box: **high-level design, 10 min.** By the end of it, someone walking into the room should be able to trace a message from one phone to the other on your whiteboard. **That is a good test to apply to your own drawing.**

### What an interviewer will push on

*"Walk me through what happens when a user sends a message."* Narrate one request end to end with numbered arrows: receive, persist, acknowledge, route, deliver. Be explicit about when the client is told it succeeded. Then walk the read path, and park edge cases in a visible list for the deep dive.

> **New words**
> - **Critical path:** the sequence of steps that must complete for the main operation to succeed.
> - **Read path / write path:** the route a read or a write takes through the system's components.

### Check yourself

**1. You want to add a message queue to your design. What should you say first?**
The problem it solves, such as "resizing the photo takes two seconds and the user needn't wait for it". Then add the queue as the answer to that.

**2. Ten minutes into drawing, you notice a hard consistency problem in an edge case. What do you do?**
Say it, write it on the parked list and finish the end-to-end path. It becomes a candidate for the deep dive.

## 5
### This is the interview

Everything so far is what most prepared candidates can do. They scope, estimate, define an API and draw reasonable boxes. **The next fifteen to twenty minutes are where one candidate is separated from another.**

The job: **pick the one or two riskiest parts of your design, and go deep enough that you reach decisions with real trade-offs.**

### How to choose

Look at your design and your parked list, and ask: **if this system has a serious incident in its first year, where will it be?** The answer is nearly always in one of four places.

| Look for | Ask | In messaging |
|---|---|---|
| **A hot spot** | What gets far more load than the rest? | A group of 256 people, all active |
| **A consistency problem** | Where can two users see contradictory things? | Two devices sending at once. What order? |
| **A failure with blast radius** | What one thing dying hurts many people? | **A gateway holding 50,000 connections** |
| **A slow step on a fast path** | Where does the latency budget go? | Looking up where the recipient is connected |

At senior levels and above, **you are expected to make this choice yourself.** Say it as a proposal:

> "I think the two risky parts are group fan-out and what happens when a gateway dies. I'd like to start with the gateway, unless there's something you'd rather see."

That sentence shows prioritisation, and it leaves the door open for them to steer you to the question on their rubric.

### What going deep sounds like

Depth has a recognisable shape. It is a loop, run two or three times:

1. **State the problem concretely**, with a scenario and a number
2. **Give the naive answer and show how it breaks**
3. **Give a better answer**
4. **Name what the better answer costs**
5. **Ask what breaks next**

Here it is, run once, on the gateway:

> **Problem.** "A gateway holds 50,000 connections and loses power. All 50,000 phones notice within a second."
>
> **Naive.** "They all reconnect immediately. That's 50,000 TLS handshakes in one second onto the remaining gateways, which can knock the next one over, and now it's 100,000."
>
> **Better.** "Clients reconnect after a random delay over ten seconds, with exponential backoff. Gateways cap new connections per second and reject beyond it. We run with enough headroom to absorb one gateway's load."
>
> **Cost.** "Some users wait ten seconds for messages, and we pay for idle capacity. For chat I think that's right."
>
> **Next.** "While they were disconnected, messages were sent to them. They're in the store, so on reconnect each client asks for everything after its last sequence number. Which is why I wanted sequence numbers."

That is ninety seconds of speech, and it contains failure analysis, a cascading effect, a mitigation, a trade-off and a link back to an earlier decision. **Two of those loops make a very strong interview.**

### Failure questions to run on anything

If you are unsure how to go deeper, take any box or arrow and run these:

- **What if this machine dies now?**
- **What if this message arrives twice?**
- **What if it arrives late, or out of order?**
- **What if this call takes ten seconds and doesn't fail?**
- **What if this one key gets a thousand times the traffic?**
- **What if traffic triples in a minute?**

The fourth is underrated. *Slow* is usually worse than *down*, because callers wait and resources pile up, which leads you naturally to timeouts and circuit breakers.

### When you don't know

At some point you will be asked something you don't know. **Do not bluff, and do not stop.** Reason aloud from what you do know.

> "I haven't built presence at this scale. What I'd worry about is that every status change fans out to all of a user's contacts, so the write amplification could be huge. I'd probably only send it to people who currently have that chat open. I'd want to check that against real numbers."

Interviewers very often score that higher than a memorised answer, **because it is what the job actually consists of.**

### When they take you somewhere

If the interviewer asks about something that isn't your chosen area, **go there at once and fully.** A question from them is usually a signal about what they need to fill in on their form. Answer it, then offer to return: *"Want me to go further on this, or go back to fan-out?"*

### Watch the clock

The classic failure is one deep dive that eats everything. **Give the first one about ten minutes, then look up**, even mid-thought:

> "I could keep going on reconnection. I think group fan-out is the other big risk, and we have about twelve minutes. Should I switch?"

### Reading the diagram

The sixth box, **deep dives, 15–20 min**, is the largest on the timeline. Add up the boxes before it: if requirements, estimates, API, data model and design have taken more than about 25 minutes, **they have eaten this box.** That is the single most common way to fail a system design round while knowing the material.

### What an interviewer will push on

*"What's the weakest part of this design?"* Have an answer ready, because you chose it. Name the component, give a concrete failure with numbers, show the naive handling and why it fails, propose the fix and state its cost.

> **New words**
> - **Deep dive:** a detailed examination of one part of the design, including failure modes and trade-offs.
> - **Blast radius:** how much of the system or how many users are affected when one component fails.

### Check yourself

**1. You have 18 minutes left and have found five interesting problems. What do you do?**
Pick the two with the highest risk, say which and why, and give each about eight minutes. Mention the other three in the wrap-up.

**2. Name three questions that reliably produce depth when applied to any component.**
What if it dies now, what if the message arrives twice and what if the call takes ten seconds without failing.

## 6
### The last three minutes

The clock says 42 of 45. Many interviews simply run out here, mid-sentence, on a detail about cache eviction. **Don't let yours.** A deliberate ending takes two or three minutes and changes how the whole session is remembered.

It has three parts.

### 1. Restate the design and its main trade-offs

One short paragraph: what it is, and the two or three decisions that define it, **each with what you gave up.**

> "To summarise: messages are written to a store partitioned by conversation and acknowledged only after that write, then pushed through connection gateways. The main trade-offs: partitioning by conversation makes reading a chat cheap and makes 'all my chats' need a second index. Acknowledging after the write costs a few milliseconds and means we never lose a message we confirmed. And large groups fan out on read, which keeps sending cheap at the price of a slower open."

Thirty seconds. **If the interviewer writes down only one thing from the hour, it will be close to this.**

### 2. Say what could break

Name one or two real weaknesses in your own design, unprompted.

> "The parts I'd worry about: a regional outage, since everything here is in one region, and abuse, which I haven't touched and which at this scale is a system of its own."

This feels risky and is the opposite. **The interviewer has already seen the holes.** Naming them shows that you have too, and an engineer who can critique their own design is one who can be trusted to own it.

### 3. Say what you would do next

Two or three items, **in priority order.**

> "If we had another week: first, load test reconnection, because that's where I'm least sure of my numbers. Second, multi-region. Third, media messages, which mostly means object storage and a CDN."

The ordering is the signal. A list of nine possible improvements says that you know nine words. **"This first, because" says that you know what matters.**

### The whole hour on one card

This is the framework, complete:

| | Stage | Minutes | You leave with |
|:---:|---|:---:|---|
| 1 | Requirements | 5–8 | In, out and targets, on the board |
| 2 | Estimates | 3–5 | Two or three numbers, each with a "so" |
| 3 | API | 3–5 | The calls on the critical path |
| 4 | Data model | 3–5 | Main records, keys, access patterns |
| 5 | High-level design | ~10 | One write and one read, end to end |
| 6 | **Deep dives** | **15–20** | **Two risks, taken to real trade-offs** |
| 7 | Wrap-up | 2–3 | Summary, weaknesses, next steps |

### Check in throughout

The callout on this step is really about the whole session. **A system design interview is a conversation, and the most common way to lose one while talking well is to talk for too long.**

A useful rhythm: **every five to eight minutes, one sentence that hands over control briefly.** The best form offers a default and an alternative:

> "I'd go deeper on fan-out next, unless you prefer storage."

Look at what that sentence does. It shows you have a plan. It costs three seconds. **If they say "sure", you lose nothing, and if they say "actually, storage", you have just been saved from spending ten minutes on something that wasn't on their rubric.**

Compare the two ways of getting it wrong:

- *"What would you like me to talk about?"* hands them the job of running the interview
- Silence for twenty minutes of monologue means they can't steer you at all

### When they interrupt

Treat every interruption as help. Some translations:

| They say | It often means |
|---|---|
| "Are you sure about that?" | Look again. There may be a problem, or they want to hear your reasoning |
| "What happens if that's down?" | Go to failure handling now |
| "Let's assume that works." | **Move on. You are spending time where there are no points left** |
| "How would this look at 100×?" | Find the first thing that breaks and fix that one |

### Practising it

Reading the framework takes ten minutes. **Being able to do it takes perhaps a dozen timed, spoken attempts.** A way that works:

1. Pick a lesson from this track that you have **not** read
2. Set a 45-minute timer and design it out loud, on a whiteboard or the board in this app. **Record yourself**
3. Read the lesson and compare: what did you miss in scope, and what in the deep dives?
4. Listen back to the recording for one thing only: **where did the minutes go?**
5. A week later, do the same prompt again in 25 minutes

The first recording is uncomfortable for everybody. By the fourth, the structure runs by itself and your attention is free for the problem.

### The whole answer, in one minute

> "I spend the first few minutes agreeing scope and targets, then do only the estimates that decide something. I write the critical API calls and the data model from the access patterns. I draw one write and one read end to end in the simplest form that works. Then I pick the two riskiest parts and go deep on failure and trade-offs, checking in as I go. I finish by summarising the decisions, naming what could break and saying what I'd do next."

### Reading the diagram

The full timeline, seven boxes, ending in **wrap-up: risks · next steps.** Cover the labels and see whether you can say all seven in order, with their times. **Then look at which box is biggest, and plan your next practice session around arriving there with 20 minutes left.**

### What an interviewer will push on

*"We have three minutes. Anything you'd like to add?"* Summarise the design in two sentences with its main trade-offs, name the biggest risk you haven't addressed and give the first two things you would do next, in order.

> **New words**
> - **Checking in:** briefly confirming direction with the interviewer, usually by proposing a next step and offering an alternative.

### Check yourself

**1. What are the three parts of a good wrap-up?**
A summary of the design and its main trade-offs, the weaknesses or risks and the next steps in priority order.

**2. Rewrite "What should I talk about next?" as a better check-in.**
"I'd look at hot partitions next, unless you'd rather see how failover works."

**3. The interviewer says "let's assume the cache works" while you are explaining eviction. What should you do?**
Stop and move to the next risk. They are telling you that more time here won't earn anything.
