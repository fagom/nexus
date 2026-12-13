## Questions to ask first

How many viewers does the largest stream have, must every viewer see every comment, how much delay is acceptable, and which moderation must happen before display?

## Requirements

"Show comments and reactions on a live stream watched by millions." The problem is **fan-out**: one comment, millions of recipients.

**Functional:** post a comment; viewers see new ones within a couple of seconds; reactions; moderation; recent history on join.

**Non-functional:** millions of concurrent viewers on one stream; tolerant of dropping some messages for busy streams; must not let one stream hurt others.

## Numbers

2M viewers, 5,000 comments/s. Delivering every comment to everyone is 10 **billion** messages a second. Impossible, and pointless: nobody can read 5,000 lines a second. So the first insight is to **sample**: each viewer gets perhaps 5–20 per second. That is 40M messages a second at most, and batching into one message per second per viewer makes it 2M writes a second. Now it is an ordinary large system.

## Connections

The server must push. Server-Sent Events suit one-way delivery over ordinary HTTP; WebSockets suit two-way. Posting can stay a normal request. A gateway holds maybe 100k–500k connections, so 2M viewers need tens of gateways.

## Architecture

Post → comment service (validate, rate limit, persist, moderate) → publish to a per-stream channel → **dispatchers** → gateways → viewers.

Two levels of subscription keep fan-out bounded:

- Each gateway records which of its **local** connections watch which stream.
- Dispatchers record only which **gateways** have any viewer of a stream.

So a comment goes dispatcher → a few dozen gateways → each gateway loops over its local connections. No component ever iterates over millions of viewers.

## Deep dive 1: sampling and ranking

Per stream, keep the rate each viewer receives bounded. A selector keeps, each second, a mix of: comments from friends and verified or pinned accounts, the highest quality by a cheap score, and a random sample. The author always sees their own comment locally, even if others don't.

## Deep dive 2: batching and encoding

Send one frame per interval containing all selected comments. Serialise **once** per stream and write the same bytes to every connection. Aggregate reactions into counts ("❤ ×4,210 in the last second") rather than sending each; the client animates.

## Deep dive 3: slow and reconnecting clients

A slow phone must not build an unbounded buffer: keep a small per-connection queue and drop the oldest. On reconnect, the client asks for the latest N from a per-stream recent cache, not a replay.

When a gateway dies, its hundreds of thousands of clients reconnect. Jittered backoff and spare capacity stop the stampede.

## Deep dive 4: one enormous stream

Hash-based placement would give one dispatcher the whole event. Spread a hot stream across several dispatchers, each serving a subset of gateways. Pre-scale for scheduled events, and isolate the biggest on dedicated capacity so ordinary streams are unaffected.

Viewers in many regions: publish once per region and fan out locally, rather than sending every gateway a copy across oceans.

## Moderation

Checks run before publishing: blocked words, spam and toxicity classifiers, per-user rate limits, slow mode chosen by the host. Anything removed later is broadcast as a deletion. Under attack, tighten limits and switch to followers-only.

## API and data model

```
POST /streams/{id}/comments   {client_id, text}
GET  /streams/{id}/events     (SSE: comments[], reaction_counts, deletions)
comment(stream_id, id, user, text, video_ts, state)
gateway memory:    stream → local connections
dispatcher memory: stream → gateways
```

A comment is rate limited, checked, stored, published to the stream's channel, picked by the sampler for this second and written once to every connection in each subscribed gateway. The poster's client shows it immediately with the same client id, so the echoed copy is not duplicated. Comments are partitioned by stream and ordered by a time-sortable id, which makes "latest 50" a single range read.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Gateway dies | reconnect burst | jitter, headroom |
| Dispatcher dies | stream silent for some | reassign, gateways resubscribe |
| Moderation slow | comments delayed | deadline; hold, don't skip, for risky streams |
| Store slow | history unavailable | live delivery continues |
| Traffic 10× forecast | overload | lower sample rate, disable reactions |

The degradation knob is obvious and powerful: **send less per viewer**.

## Rollout, operations and cost

Measure end-to-end delivery delay, connections per gateway, dropped-frame rate and dispatcher queue depth. Load-test with synthetic viewers before big events, since nothing else reproduces the fan-out.

Cost is egress bandwidth and connection memory. Compression and batching pay for themselves.

## Going deeper: the selection pipeline

Per stream, per second: take the new comments, drop blocked ones, score each cheaply (author trust, length, duplication, relation to the streamer), deduplicate near-identical text ("LOL ×900" becomes one line with a count), then fill the frame with pinned and host messages first, high scorers next and a random sample last. Randomness matters: without it, ordinary viewers never appear and stop posting.

Personalised additions, such as comments from friends, are merged at the gateway from a much smaller channel, so the shared frame can still be serialised once.

## Sizing gateways

With 200k connections each sending one 2 KB frame a second, a gateway pushes about 400 MB/s, over 3 Gbps. Bandwidth and encryption dominate, so compress once before encryption where the protocol allows and keep frames small. Ten gateways hold 2M viewers; run fifteen so losing several, or a sudden surge, is absorbed.

## Recording for replay

Store every accepted comment, not only the sampled ones, with the video timestamp. Replay then applies the same selection at read time, and moderation decisions made later are honoured.

## Debugging "my comment never appeared"

Senders must see their own comment immediately, whatever happens downstream, which is done locally in the client. Whether others saw it is a different question. Trace it: accepted by the API, passed moderation, published to the stream's channel, selected or dropped by sampling, delivered to each gateway, written to each connection. Sampling means most comments on a huge stream are never shown to most viewers, so "not delivered" is often correct behaviour; make that a recorded decision rather than a silent loss.

Instrument delivery delay from acceptance to client receipt, and the fraction of connections whose send buffers are full. Those two numbers show trouble before viewers complain.

## Deploying gateways without a stampede

Gateways hold long-lived connections, so restarting them disconnects everyone at once. Drain gradually: stop accepting new connections, ask clients to reconnect over a spread of time with random delay, then stop the process. Clients must use exponential back-off with jitter, or a single failed gateway becomes a reconnection storm that knocks over the next. Keep capacity headroom for losing a gateway during a peak event, and rehearse it before the event, not during it.

## Preparing for a scheduled giant

A final or a product launch is predictable. Scale gateways and publishers in advance, warm connections and caches, agree on sampling rates and which features to switch off (reactions animation, replies, history depth), and give operators one control to tighten sampling. Load test with synthetic viewers that behave like real ones, including slow networks. The plan should say who decides to degrade and on what signal.

## Moderation under load

Volume multiplies exactly when stakes are highest. Run cheap checks inline (rate limits, blocklists, duplicate detection), classifiers with a tight deadline, and human moderators on reports and a sample. Decide what happens if the classifier is slow: publish and retract, or hold. Retraction must actually remove the message from clients and from replay storage. Slow mode, which limits how often each viewer may post, is a simple and effective lever that protects both people and infrastructure.

## Arguing transports

Server-sent events are simple, work over ordinary HTTP and suit one-way delivery, with comments posted by normal requests. WebSockets handle both directions on one connection and need more care with proxies and load balancers. Polling with a short cache is the humble alternative that scales through a content delivery network and tolerates failures well, at the price of a few seconds' delay. For enormous one-way audiences, say that cached polling may well be the right choice.

## Harder follow-ups, answered

**Replay the chat with the video later.** Store accepted comments with stream time offsets, serve them in time-bucketed pages through a CDN, and apply later deletions.

**Ordering across gateways.** Viewers tolerate slight disorder; assign a timestamp at acceptance and sort within the client's small buffer.

## The two-minute answer

"Comments are accepted, moderated, published to the stream's channel, sampled and batched, then fanned out by gateways holding long-lived connections or polled through a CDN for huge audiences. Senders see their own at once. I drain gateways gently, tighten sampling under load and keep a replay log."

## Follow-up questions

**Do all viewers need the same order?** No. Say so; it removes a lot of coordination.

**How is this different from group chat?** Chat must deliver every message durably to every member; here delivery is best effort and sampled.

**Replay with comments later?** Store each with the video timestamp and load by time range.

**Exactly how would you find the gateways for a stream?** Gateways subscribe when their first local viewer joins and unsubscribe after the last leaves.
