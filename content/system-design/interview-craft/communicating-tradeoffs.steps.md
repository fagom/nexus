## 1
### Two answers to the same question

The interviewer asks: *"How would you build the home feed for a social app?"*

**Candidate one:**

> "I'd use fan-out on write. When someone posts, we push the post id into every follower's feed in Redis."

**Candidate two:**

> "There are two natural ways. We could fan out on write: when Asha posts, we push it into each follower's feed, so reading is one lookup and posting is expensive. Or we could fan out on read: store the post once and assemble the feed when someone opens the app, so posting is trivial and every open does a merge."

Both may know exactly the same amount. **Only the second has shown it.** From the first answer, the interviewer cannot tell whether you chose fan-out on write or whether it is the only thing you have heard of.

This lesson is four sentences long, in a sense: **options, criteria, decision and what would change your mind.** This step is the first.

### Why two

A single option is an assertion. **Two options make a choice visible**, and the choice is what is being assessed. It demonstrates three things in about twenty seconds:

- You know the solution space
- You understand that the obvious design has a cost
- You are going to reason, and not recite

### A good option comes with its price

Listing names is not enough. *"We could use push or pull"* says nothing. **Each option needs one clause for what it gives you and one for what it costs.**

The template is short:

> **We could [do A], which gives us [benefit] at the cost of [price]. Or we could [do B], which gives us [benefit] at the cost of [price].**

Some examples, on decisions that come up constantly:

| Decision | Option A | Option B |
|---|---|---|
| Delivering updates to clients | **Polling**: trivial to build, wasteful and up to N seconds late | **WebSockets**: instant, and now we run stateful connection servers |
| Generating short codes | **Random**: unguessable, needs a collision check | **A counter**: never collides, and anyone can enumerate our links |
| Sending a receipt email | **Inline**: simple, and checkout waits for the mail provider | **A queue**: checkout is fast, and we need a worker and retries |
| Storing a like count | **Count rows on read**: always right, slow for a viral post | **A counter column**: instant to read, can drift and contends on a hot row |

Read any row aloud. **It is about eight seconds of speech**, and it sounds like an engineer.

### Make them real alternatives

A failure to watch for is the **strawman**: a second option that nobody would pick, included to make the first look good.

> ✗ "We could use a cache, or we could read from disk on every request."

That is not a choice, and interviewers notice. **The test: could you describe a situation in which a competent team would pick option B?** If you can't, find a different B.

> ✓ "We could cache in Redis, shared by all servers, or cache in each server's memory, which is faster and has no network hop but means a dozen copies that go stale independently."

### Make them different in kind

The other failure is two options that are the same option. *Redis or Memcached* is rarely an interesting fork. **The interesting forks are about where work happens or what is given up.** A few axes reliably produce good pairs:

- **When**: do the work at write time, or at read time
- **Where**: on the client, or on the server
- **Synchronous or not**: before we reply, or after
- **One or many**: a single owner that serialises, or parallel writers that must reconcile
- **Exact or approximate**: precise and expensive, or close and cheap
- **Store or compute**: keep the answer, or derive it each time

If you are stuck for a second option, **take your first idea and flip one of these.** You thought of counting likes on every read? Flip *store or compute*: keep a counter. You thought of resizing images during the upload? Flip *synchronous or not*: resize in a worker.

### Don't do this for everything

A necessary counterweight. **If you present two options for every decision, you will design one third of a system in 45 minutes.**

Sort decisions into two piles:

| | Treatment | Examples |
|---|---|---|
| **Conventional** | State it and move on, five seconds | A load balancer in front. HTTPS. Passwords are hashed |
| **Pivotal** | **Options, criteria, decision** | Push or pull for the feed. The partition key. Strong or eventual consistency |

There are usually **three or four pivotal decisions in an interview.** The test for which pile: *would the rest of the design look different if I had chosen the other way?*

### In the room

Put together, it sounds like this, and takes under half a minute:

> "The big decision here is how the feed is built, so let me lay out both. Push on write: opening the app is one read, but a user with a million followers turns one post into a million writes. Pull on read: posting is one write, but someone following two thousand people pays for a two-thousand-way merge every time they open the app."

Notice that each cost came with **a specific person in a specific situation.** *A user with a million followers* is far easier to hear than *high write amplification*, and it says the same thing.

### Try it

Say options for each, aloud, with a benefit and a price, before reading the answers:

1. Where to check whether a username is taken
2. How to delete a user's account
3. How to number invoices

One set of answers:

1. *In the app before insert*: friendly message, but two requests can race. *A unique constraint in the database*: correct under concurrency, and we translate the error. (In practice, both)
2. *Delete rows immediately*: simple and irreversible. *Mark deleted and purge after 30 days*: recoverable, and every query must filter and we hold the data longer
3. *A database sequence*: fast, and leaves gaps when transactions roll back. *A locked counter row*: gapless, which some tax rules require, and every invoice waits its turn

### Reading the diagram

One box: **options.** Three will follow it. **Stopping at this box is a real and common failure**, and step 3 is about it. Laying out alternatives is the start of an answer.

### What an interviewer will push on

*"How would you do X?"* When X is a pivotal decision, give two real approaches, each with a benefit and a price stated in terms of a concrete user or request. Keep it under thirty seconds, and then go on to choose.

> **New words**
> - **Trade-off:** a choice in which gaining one property means giving up some of another.
> - **Strawman:** a deliberately weak alternative offered to make another option look better.

### Check yourself

**1. Improve this: "We could use polling or WebSockets."**
For example: "We could poll every 10 seconds, which is trivial to run but up to 10 seconds late, or hold a WebSocket, which is instant but means operating stateful servers with 50k connections each."

**2. How do you tell whether a decision deserves two options at all?**
Ask whether the rest of the design would look different if you chose the other way. If not, state the conventional choice and move on.

## 2
### "Which is better?"

You have laid out push and pull. The interviewer asks which is better. **The only honest answer is: better at what?**

Push is better if you care about how fast the app opens. Pull is better if you care about how much a post costs. **Until you say what you are judging by, two options cannot be compared**, and that is this step: naming the criteria.

### Say the yardstick

It is usually one sentence, inserted between the options and the decision:

> "The things I'd judge this on are **read latency**, because people open the app fifty times a day, and **write cost**, because of accounts with huge followings. Freshness matters less. If a post takes five seconds to appear, nobody minds."

Look at its parts. Two criteria that matter, **each with a reason**, and one that is explicitly demoted. The demotion is as useful as the promotions.

### A standard set

You do not have to invent criteria. Most system design decisions are judged on some of these eight:

| Criterion | The question | Matters most when |
|---|---|---|
| **Read latency** | How long does the user wait to see it? | Feeds, search, redirects |
| **Write cost** | How much work does one change cause? | High write volume, large fan-out |
| **Freshness** | How old may the answer be? | Prices, availability, scores |
| **Correctness** | **What happens if it is wrong once?** | **Money, inventory, permissions** |
| **Availability** | What happens when a part fails? | Login, payments, messaging |
| **Cost** | What is the bill? | Video, ML, storage at scale |
| **Operational effort** | **Who gets paged for this?** | New infrastructure, small teams |
| **Reversibility** | How hard is it to change our minds? | Partition keys, public APIs, id formats |

**Pick two or three.** A candidate who evaluates every option against all eight has produced a spreadsheet and no argument.

### Tie them to what you agreed

This is where the first five minutes of the interview pay off. **You already wrote down the requirements. The criteria should come from them.**

```
on the board since minute 6:
  - 200M daily users
  - feed opens in < 300 ms
  - a new post may take up to 10 s to appear
```

> "We said the feed has to open in under 300 milliseconds and that a post can take ten seconds to show up. **So** read latency is the thing I'll optimise, and I'm happy to spend freshness to get it."

That sentence is very hard to argue with, **because the interviewer agreed to its premises thirty minutes ago.** Physically point at the line on the board when you say it.

Compare a criterion from nowhere:

> ✗ "I prefer push because it scales better."

*Scales better at what?* It invites an argument. **A criterion tied to a requirement closes one.**

### Put a number on it where you can

Criteria become much stronger with one figure.

> "Pull means merging posts from everyone you follow. At 500 followees that's maybe 80 milliseconds, fine. At 5,000 it's closer to a second, **which breaks the 300 ms we agreed.**"

You did not need a benchmark. You needed a rough estimate and the requirement to compare it with.

### Different criteria, different winner

The clearest way to see why this step exists. **The same two options, judged three ways:**

*Option A: a queue between checkout and the warehouse. Option B: checkout calls the warehouse directly.*

| If the priority is | The winner is | Because |
|---|:---:|---|
| Checkout must work when the warehouse system is down | **A** | Orders wait in the queue |
| The user must see "out of stock" before paying | **B** | Only a synchronous call can answer now |
| A team of two must run this next month | **B** | One less system to operate |

**Neither option is better.** Someone who argues that queues are good and direct calls are bad has skipped the step.

### When criteria conflict

Often two criteria that both matter point opposite ways. **Don't hide it. That tension is the interesting part**, and there are three respectable ways out:

1. **Rank them.** *"Both matter, but a double charge is much worse than a slow checkout, so correctness wins."*
2. **Split the system.** *"They matter on different paths. Browsing can read a stale count. The purchase itself checks the real one."*
3. **Set a threshold on one and optimise the other.** *"I need reads under 300 ms. Within that, I'll minimise cost."*

The second is frequently the best answer in system design, and it is worth reaching for whenever you feel stuck between two options. **Ask whether it has to be one choice for the whole system.**

### Operational effort is a real criterion

One row of the table deserves a defence, because candidates tend to leave it out and senior interviewers weight it heavily. **Every component you add is something that will page a human at 3 am, needs upgrading and has to be understood by the next hire.**

> "Cassandra would handle this well. But we're at 800 writes a second and the team already runs Postgres, and I don't want to add a new database to the on-call rotation for a load Postgres handles easily."

That is a complete argument with no technical disadvantage of Cassandra in it at all.

### Try it

For each, name the two criteria you would judge by, and one you would explicitly demote:

1. Choosing how to store session tokens for a banking app
2. Choosing how to compute "trending products" for a shop
3. Choosing how to generate thumbnails for a photo app

Possible answers:

1. **Correctness of revocation** and **availability.** Demote cost: the data is tiny
2. **Cost** and **read latency.** Demote freshness and exactness: trending from 15 minutes ago is fine
3. **Upload latency** and **cost.** Demote freshness: a placeholder for a few seconds is acceptable

### Reading the diagram

A second box, **criteria**, with an arrow from options. **It sits between the alternatives and the choice, and that position is the lesson.** If the criteria come after the decision, they are a justification of it, and listeners can hear the difference.

### What an interviewer will push on

*"Why that one and not the other?"* Name the two criteria that decide it, tie each to a requirement agreed earlier and give a rough number for where the losing option breaks. Say which criterion you are deliberately giving up.

> **New words**
> - **Criterion:** a property by which options are compared, such as read latency or cost.
> - **Reversibility:** how cheaply a decision can be changed later.

### Check yourself

**1. Improve this: "I'll use a NoSQL database because it's more scalable."**
For example: "We expect 200k writes a second, all by device id with no joins, which is beyond one Postgres primary, so I'll use a wide-column store partitioned by device. We give up ad hoc queries."

**2. Stale data is fine for browsing and unacceptable at payment. What do you do with that conflict?**
Split the paths. Serve browsing from a cache or replica and do the check at payment against the primary.

## 3
### Now choose

Here is a transcript fragment from an interview that was going well.

> **Candidate:** So we could do push, which makes reads fast but is expensive for celebrities. Or pull, which makes writes cheap but reads slow. There are pros and cons to both. It really depends.
>
> **Interviewer:** Right. Which would you pick?
>
> **Candidate:** I mean, you could go either way. It depends on the use case. Some companies do push, some do pull.

Everything said is true. **And the interviewer's notes now read: *could not make a decision.***

The callout for this step: **listing options without choosing reads as indecision.** It is one of the most common ways for a knowledgeable person to under-score, because it feels like being thoughtful.

### The sentence

A decision has a fixed and very short form:

> **"I'll [choice], because [the criterion that decides it]. That costs us [what we give up], which is acceptable because [reason]."**

On the feed:

> "I'll fan out on write, because reads outnumber writes a hundred to one and we promised a 300 ms open. That makes posting more expensive and means a new post can take a few seconds to reach everyone, which we already said is fine."

Twelve seconds. Four parts: **choice, reason, cost, why the cost is acceptable.** Then draw it and keep moving.

### Why each part is there

| Part | Leave it out and it sounds like |
|---|---|
| **The choice**, in the first person | You are describing the field and not designing |
| **The reason** | A preference, or something memorised |
| **The cost** | You haven't noticed it, and they will now go looking |
| **Why the cost is fine** | An unresolved problem in your design |

The third is the one that feels dangerous to say and is safest to say. **If you name the weakness of your choice, the interviewer no longer has to find it.**

### "It depends" is half a sentence

*It depends* is usually true and always incomplete. **Finish it.** Say what it depends on, assume a value and decide.

> ✗ "It depends on the read/write ratio."

> ✓ "It depends on the read/write ratio. For a social feed I'd expect about a hundred reads per write, and at that ratio I'll push."

The second contains the first, word for word, and then does the job.

### Own it

Compare the voices:

> ✗ "One might consider using Postgres here."
>
> ✗ "I think maybe we could possibly use Postgres?"
>
> ✓ **"I'll use Postgres."**

In a design interview, you are being asked to act as the engineer responsible. **Speak as that person.** *I'll*, *let's*, *we should.* This is not about false certainty. You can be decisive and honest about confidence at the same time:

> "I'll start with Postgres. I'm not sure it holds past about 5,000 writes a second on this schema, so that's the first thing I'd load test."

That is both a firm decision and a calibrated one.

### When you're pushed

Five minutes later: *"Are you sure push is the right call?"* There are three possible replies, and the skill is in picking the right one.

**They have raised something you already weighed.** Hold, and show the reasoning again.

> "I think so. It does make posting expensive, but posting is one percent of our traffic and the latency target is on reads."

**They have raised something new that matters.** Change, plainly, and say what changed your mind.

> "I hadn't accounted for accounts with 50 million followers. One post would be 50 million writes, which breaks this. I'll keep push for ordinary accounts and pull for the largest, and merge at read time."

**You don't know whether they have.** Ask one question before doing either.

> "Are you thinking of the celebrity case, or something else?"

**The two failures are symmetrical.** Folding instantly, at the first raised eyebrow, shows that the decision had no reasons under it. Defending to the end, against a real objection, shows that you don't update. *Hold for bad reasons to change, move for good ones.*

### Decide reversible things fast

Not all decisions deserve the same care, and saying so is a good signal.

- **Cheap to reverse**: the cache TTL, which queue product, a timeout. *"I'll say 60 seconds and tune it later."* **Three seconds**
- **Expensive to reverse**: the partition key, the id format, a public API, how money is represented. *"I want to spend a minute on this one, because changing it later means migrating every row."*

The second sentence does something useful: **it tells the interviewer that you know which decisions are dangerous.**

### When two options really are even

Occasionally they are. Then choose by a tie-breaker and say that that is what you are doing:

> "Honestly these are close for this load. I'll take the one with fewer moving parts, which is the cron job, because I can replace it with a queue in an afternoon if I'm wrong."

*Simpler* and *easier to reverse* are the two standard tie-breakers, and both are good ones.

### Try it

Turn each into a full decision sentence, aloud: choice, reason, cost, why that's fine.

1. Polling or WebSockets, for a page showing the status of a food order
2. Soft delete or hard delete, for comments on posts
3. One database or one per service, for a five-person startup

One set of answers:

1. *"I'll poll every 15 seconds, because an order changes state about five times in half an hour and polling needs no new infrastructure. The status can be 15 seconds late, which nobody will notice while waiting for biryani."*
2. *"I'll soft delete, because moderators need to review and restore. Every read has to filter deleted rows and we keep data longer, so I'll add a purge after 90 days."*
3. *"One database, because five people can't operate six and we want transactions across orders and payments. We give up independent scaling, which we don't need at this size."*

### Reading the diagram

A third box: **decision**, after criteria. Three boxes in a row now spell out a paragraph: *here are two ways, here is what matters, so here is what I'll do.* **That paragraph is the unit of a good design interview**, and you will say it three or four times in an hour.

### What an interviewer will push on

*"Okay, so which would you choose?"* Answer in the first word or two with the choice. Follow with the deciding criterion, the cost you accept and why it is acceptable. Never end on "it depends" without saying on what, and what you'd assume.

> **New words**
> - **Calibrated:** expressing about as much confidence as the evidence justifies.
> - **One-way / two-way door:** a decision that is hard / easy to reverse.

### Check yourself

**1. What is missing from "I'll use a queue because it decouples the services"?**
The cost and why it's acceptable, such as: "The user won't know immediately if fulfilment fails, so we'll email them if it does." A tie to a requirement would also help.

**2. An interviewer asks "are you sure?" and you still think you're right. What do you do?**
Restate the deciding reason briefly, acknowledge the cost and keep the decision. Invite them to say if they have a particular case in mind.

## 4
### The last sentence

You have decided: fan out on write, because reads dominate. There is one more sentence available, it takes eight seconds and it is probably the best value of anything in this lesson:

> **"If [something specific changed], I'd switch to [the other option]."**

On the feed:

> "If many accounts had millions of followers, I'd switch to a hybrid: push for ordinary accounts and pull for the big ones, merged when the feed is read."

### What that sentence proves

Consider how much it establishes at once:

- **You know why your decision is right**, since you know what would make it wrong
- **You know its failure mode** before being asked about it
- **You have a plan** for that day
- **You are not attached to the answer**, which is pleasant to work with
- It often **answers the next follow-up question before it is asked**

A candidate who says only *"I'll fan out on write"* might have memorised it. **A candidate who can say when they would not has understood it.**

### Make the trigger specific

The quality of the sentence is entirely in its *if*.

| Weak | Strong |
|---|---|
| "If requirements change, I'd revisit this." | **"If p99 feed load goes over 300 ms, I'd revisit this."** |
| "If it doesn't scale, we can shard." | **"If writes pass about 5,000 a second, the primary becomes the limit and I'd partition by tenant."** |
| "If it becomes a problem, we'll add a cache." | **"If the same product pages are more than half of our reads, I'd put a cache in front of them."** |

The left column is always true and therefore says nothing. **The right column names something you could put an alert on.** That is a good test: *could a dashboard tell me that this condition has been met?*

### Where triggers come from

If you are not sure what would change your mind, ask these four of your decision:

1. **What assumption about size did it rely on?** → *"…if we had 100× the users"*
2. **What assumption about shape did it rely on?** → *"…if the traffic concentrated on a few keys"* or *"…if writes overtook reads"*
3. **What requirement did I spend to get it?** → *"…if product decided posts must appear within a second"*
4. **What did I assume about the team or the budget?** → *"…if we had a platform team to run Kafka"*

One of the four nearly always produces the sentence.

### Say the migration in half a line

A refinement for senior interviews. **Add how hard the switch would be**, because it often justifies choosing the simple option now.

> "I'll start with one Postgres instance. If we pass 5,000 writes a second I'd partition by tenant, **which is why I'm putting `tenant_id` on every table today. It makes that a migration and not a rewrite.**"

That pattern, *choose the simple thing now, and do the one cheap thing that keeps the other door open*, is close to a definition of good staff-level design.

### It is also how you handle being wrong

Later in the interview the interviewer says: *"Actually, assume there are celebrities with 80 million followers."* If you said the trigger sentence earlier, this is a wonderful moment:

> "Then that's the case I mentioned. We go hybrid."

If you did not, the same sentence from them sounds like a refutation of your design. **Stating the condition in advance turns a challenge into a branch you already drew.**

### It works outside interviews

This four-part shape is also the skeleton of a good design document and a good decision record at work:

```markdown
## Decision: how the home feed is built

Options     push on write; pull on read
Criteria    open < 300 ms (required); write cost (matters);
            freshness (up to 10 s is fine)
Decision    push on write. reads outnumber writes ~100:1
Costs       expensive posts for large accounts; extra storage
Revisit if  any account passes ~1M followers, or
            fan-out lag p99 exceeds 10 s
```

Someone who joins in two years and asks *"why on earth is it built like this?"* gets a complete answer in eight lines, **including permission to change it and the conditions under which they should.**

### All four, at full speed

Here is the whole lesson as one piece of speech. Read it aloud and time it. It is about forty seconds.

> "There are two ways to build the feed. We can push each post into followers' feeds when it's written, which makes opening the app one lookup and makes posting expensive. Or we can pull and merge when the app is opened, which is the reverse.
>
> What matters here is that we agreed a 300 millisecond open, and said a post can take ten seconds to appear.
>
> So I'll push. Reads are a hundred times writes, and the extra delay is inside what we allowed.
>
> If we had a lot of accounts with millions of followers, I'd make those ones pull and keep push for everybody else."

**Options. Criteria. Decision. Revisit.** Four short paragraphs, and a complete senior answer to one of the most common system design questions there is.

### Practising it

Do this one aloud, since it is a speaking skill. Set a timer for 60 seconds, and give the full four parts for each:

1. Session data: in a signed cookie, or in Redis
2. Search on a shop with 20,000 products: Postgres full-text, or Elasticsearch
3. Rate limiting: in each server's memory, or in a shared store
4. Image moderation: before the photo is published, or after

Record yourself on one of them and listen back for two things: **did you actually say "I'll", and did your "if" contain something measurable?**

Then take it into real life. **The next time you propose anything at work**, a library, a meeting time, a refactor, say the four parts. It becomes automatic in about a month.

### The whole answer, in one minute

> "For each pivotal decision I give two real options with what each costs, name the two criteria that decide between them, tied to requirements we agreed, and then commit to one in the first person, including the price I'm accepting. I finish with a specific, measurable condition under which I'd switch. For conventional decisions I just state the choice and move on."

### Reading the diagram

The fourth box: **revisit if…**, completing the chain. Read the four labels left to right and say a sentence for each about any decision you made at work this month. **If the last box is hard to fill in, that is useful information about the decision.**

### What an interviewer will push on

*"When would this design be the wrong choice?"* Name the assumption it depends on, give a measurable threshold at which it breaks and say what you would move to, plus roughly how hard the move is. Ideally you have volunteered this before they ask.

> **New words**
> - **Decision record:** a short document capturing a decision, the alternatives considered, the reasoning and the conditions for revisiting it.

### Check yourself

**1. Improve this: "I'll cache in memory on each server. We can change it later if needed."**
For example: "I'll cache in memory on each server. If we go past about 20 servers, or stale reads start showing up in support tickets, I'd move it to a shared Redis."

**2. What makes a revisit condition a good one?**
It is specific and observable, ideally something a dashboard or alert could tell you has happened.

**3. Name the four parts of a trade-off explanation, in order.**
Options, criteria, decision and what would change the decision.
