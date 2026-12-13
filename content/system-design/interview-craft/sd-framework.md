## What the interview is actually testing

A system design interview isn't a test of whether you know the "right" architecture for Twitter. Interviewers watch **how you work through an ambiguous problem**: whether you clarify what matters, make reasonable estimates, produce a working design, go deep where it counts, and explain trade-offs. A clear structure frees your attention for the problem itself and makes your thinking easy to follow.

Here's a structure that fits a 45–60 minute round. Adjust the times to the interviewer's cues.

## 1. Requirements (5–8 min)

**Functional**: what the system must do. Write 3–5 core use cases and agree on what's **out of scope**.

> "Users post short text updates; they follow others; they see a home timeline of followed users' posts, newest first. Out of scope: ads, search, direct messages. OK?"

**Non-functional**: scale, latency, availability, consistency, durability, privacy. Ask, or propose numbers and check:

> "Let's say 200M daily active users, timeline loads under 200 ms at p99, availability matters more than seeing a post the instant it's written, and posts must never be lost."

This step shapes everything else, and skipping it is the most common way strong engineers fail these rounds.

## 2. Estimates (3–5 min)

Turn the requirements into a few numbers that drive decisions. Don't compute everything; compute what matters:

- **Requests per second** (average and peak), **read:write ratio**.
- **Storage** per day and per year.
- **Bandwidth**, if media is involved.
- **Memory** for caches, if caching is central.

Then **say what the numbers imply**: "~6k writes/s is fine for a sharded store, but 600k timeline reads/s at peak means precomputed timelines in cache."

## 3. API (3–5 min)

Define the main endpoints or RPCs with parameters and responses. It forces precision about what the system does:

```
POST /v1/posts            {text, media_ids[]} → {post_id, created_at}
GET  /v1/timeline?cursor= → {posts[], next_cursor}
POST /v1/follows          {followee_id}
```

Mention pagination, idempotency keys for writes, and authentication briefly.

## 4. Data model (3–5 min)

The main entities, their key fields, and **access patterns**: which queries must be fast. Then choose storage that fits those patterns (relational vs key-value vs wide-column vs search vs object storage) and name the **partition key**.

## 5. High-level design (10 min)

Draw the request path end to end: clients → edge (DNS, CDN, load balancer) → services → data stores, caches and queues. Walk through the **main flows** (a write, a read) on the diagram. Keep it simple and working first; resist adding every component you know.

## 6. Deep dives (15–20 min)

Pick the 2–3 **hardest or most interesting** parts, ideally the ones that follow from your estimates, or follow the interviewer's lead. Typical deep dives:

- the scaling bottleneck (fan-out, hot keys, sharding);
- consistency and correctness (double booking, payments, ordering);
- failure handling (what happens when X is down);
- a specific algorithm (ranking, rate limiting, ID generation, geo search).

Go genuinely deep: numbers, failure cases, alternatives considered.

## 7. Wrap-up (3–5 min)

Summarise the design, then name **bottlenecks, risks and next steps**: monitoring and SLOs, what you'd do at 10× scale, what you simplified. This shows judgment and leaves a strong final impression.

## Managing the clock and the conversation

- **Narrate**: think out loud, so silent thinking doesn't look like being stuck.
- **Check in** at transitions: "Does that cover the requirements you had in mind, or should I focus on X?" The interviewer often has a specific area they want to probe; let them steer you there.
- **Time-box**: if you're 20 minutes in and still on requirements, move on with stated assumptions.
- **Write things down**: requirements, numbers and decisions on the board are your shared memory.
- **Don't** name-drop technologies without reasons; "Kafka" is not an answer, but "a partitioned log keyed by user so we can replay and fan out to three consumers" is.

## Example timing for a 45-minute round

| Minutes | Phase |
|---|---|
| 0–6 | requirements, scope |
| 6–10 | estimates |
| 10–15 | API and data model |
| 15–25 | high-level design and main flows |
| 25–40 | 2 deep dives |
| 40–45 | bottlenecks, evolution, questions |

## What interviewers look for by level

- **Mid level:** a complete, working design with sensible components and a basic handle on scaling.
- **Senior:** drives the structure, quantifies, goes deep on the hard parts, and discusses failure modes and trade-offs unprompted.
- **Staff:** shapes the problem (what matters to the business, what to defer), makes decisions under ambiguity, considers operations, cost, evolution and team boundaries, and steers the discussion toward the highest-risk areas.
