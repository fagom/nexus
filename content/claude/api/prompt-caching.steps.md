## 1
### The prefix rule

Look at the requests an application sends. A support bot sends the same 3,000-word policy document, the same tool definitions and the same instructions with every message, followed by a different customer question. Each request pays to process those 3,000 words again, and waits for them. **Prompt caching** lets the API remember the processed form of a prompt prefix, so a later request that starts with the identical bytes reads it back at a fraction of the price and noticeably faster. For long, repetitive prompts, such as agent loops, document question answering and large system prompts, it is usually the single biggest cost lever, and it costs nothing to turn on beyond care in how you build prompts. The first diagram node is the stable prefix.

Everything about caching follows from one invariant: **a cache hit requires an identical prefix.** The prompt is rendered in a fixed order, **tools, then system, then messages**, and the cache matches from the beginning. If any byte differs, everything from that point on is a miss. That has immediate consequences for how you design prompts:

- **Stable content first.** Tool definitions, the system prompt and reference documents go at the front.
- **Volatile content last.** The user's question, a timestamp, a request id, retrieved snippets that vary: put them after the last cache breakpoint.
- **Deterministic rendering.** A tool list in a different order, JSON with unsorted keys, a date in the system prompt: each changes the prefix.

The third lab task, `first_divergence`, makes the invariant concrete. Two prompts are lists of blocks in render order; the function returns the index of the first block that differs, and everything from that index on can no longer be read from the cache. Run its examples in your head: a timestamp inside the system block diverges at index 1, so the whole conversation after it is lost, while a tool list in a different order diverges at index 0 and loses the entire prompt.

#### Marking where to cache

You tell the API where a reusable prefix ends with a **cache breakpoint**: add `cache_control` to a content block, for example `{"type": "ephemeral"}`. Everything up to and including that block becomes cacheable. Facts from the documentation:

- A request may have at most **4** breakpoints.
- You can put one on a system text block, a tool definition, or message content blocks (text, image, tool_use, tool_result, document).
- A top-level `cache_control` on the request asks the system to place a breakpoint **automatically** on the last cacheable block and move it forward as a conversation grows. That is the simplest option when you do not need fine control.
- A robust pattern for agent loops combines both: one explicit breakpoint at the end of the static system prefix (so the expensive shared part always has a read point) plus automatic caching for the growing tail.

#### Minimum length

A prefix shorter than a model-dependent minimum **silently does not cache**: no error, just zero cache writes. The minimums vary: around 512 tokens on the newest models, 1,024 on some, 2,048 on others and 4,096 on a few (Opus 4.6, Opus 4.5 and Haiku 4.5). The numbers are not monotonic with model age, so check the current documentation for your model rather than assuming. A three-thousand-token prompt caches on some models and not on others.

**Try it.** Take a prompt from a project of yours and list its blocks in render order. Which ones change between requests? Where would the breakpoint go?

## 2
### Economics: writes, reads and lifetimes

Caching trades a small premium on the first request for a large discount on later ones. The second diagram node is that arithmetic, and the first lab task, `usage_cost`, computes it from the `usage` object of a response.

#### The price structure

From the documentation, relative to the model's normal input price:

- **Cache write**: **1.25x** for the default 5-minute lifetime and **2x** for the 1-hour lifetime.
- **Cache read**: roughly **0.1x** on many models, and a smaller fraction (such as 0.05x or 0.025x) on some of the newest. The multiplier is model-specific, which is why the lab function takes it as a parameter.
- Everything not cached (`input_tokens`, which counts tokens after the last breakpoint) pays the normal price, and output tokens pay the output price as always.

Break-even is quick. With a 5-minute lifetime and a 0.1x read, two requests already win: one write plus one read costs 1.25 + 0.1 = 1.35 units against 2 units uncached. With the 1-hour lifetime you need at least three requests, because 2 + 0.1 + 0.1 = 2.2 against 3. The lab's last check makes the same point numerically: a request with 2,000 cached tokens read back costs less than sending those tokens uncached.

#### Lifetime and refresh

The default lifetime is 5 minutes, written `{"type": "ephemeral"}`; the 1-hour option is `{"type": "ephemeral", "ttl": "1h"}`. Each **read refreshes the timer at no extra cost**. The lifetime is measured from the *start* of the request that wrote or read the entry, so a long generation eats into it. Choose by the gap between requests that share the prefix:

| Gap between requests | Choice |
|---|---|
| under 5 minutes (continuous traffic, agent loops) | 5-minute: every request keeps it warm and it is cheaper |
| 5 to 60 minutes (a user who replies after 20 minutes) | 1-hour: the only window where the double write pays off |
| over an hour | neither helps; accept a cold start or re-warm on a schedule |

When breakpoints use different lifetimes in one request, longer ones must come before shorter ones. Caches are isolated per workspace, so the same prompt sent through two workspaces writes and reads separate entries, a surprising cause of low hit rates.

#### What to cache

Good candidates: large system prompts, tool definitions, reference documents, few-shot examples, and the earlier turns of a long conversation or agent loop. Poor candidates: prompts below the minimum, content that changes every request, and traffic so sparse that entries expire before they are reused (you pay the write premium and never collect the discount).

**Try it.** Write `usage_cost`, then compute the cost of ten requests sharing a 4,000-token prefix with and without caching, using prices from the pricing page for a model you use.

## 3
### Verifying hits and hunting invalidators

You cannot see the cache, but you can see its effects in every response. The third diagram node is the usage record, the instrument you debug with.

#### The usage fields

- `cache_creation_input_tokens`: tokens **written** to the cache by this request (you paid the write premium).
- `cache_read_input_tokens`: tokens **read** from the cache (you paid the small read price).
- `input_tokens`: tokens **after the last breakpoint**, processed normally.

(A breakdown by lifetime appears in `usage.cache_creation`.) The expected pattern for repeated requests with a shared prefix: the first shows a write, later ones show reads with the same number. The second lab task, `cache_report`, classifies each request as `write`, `hit`, `partial` (both, which happens when the prefix grew) or `uncached`, and computes the **hit rate**, cache reads over total input. Put that number on a dashboard. A hit rate of zero across repeated requests means something is changing in the prefix, or the prefix is shorter than the minimum.

#### The silent invalidators

These are the usual culprits when reads stay at zero, in rough order of how often they bite:

1. **A timestamp or date** in the system prompt ("Today is ...") or a request id near the top.
2. **Non-deterministic serialisation**: JSON with unsorted keys, a set turned into a list in varying order, floats formatted differently.
3. **Tool list changes**: tools added, removed or reordered between requests, or descriptions that embed dynamic data.
4. **Per-user content before the breakpoint**: the user's name or profile in the shared system prompt, rather than after it.
5. **Editing earlier turns**: summarising, trimming or rewriting the history changes the prefix. Append-only histories cache; edited ones do not.
6. **Changing model, effort or other settings** that are part of the cache key; for example, a top-level change of effort mid-conversation invalidates the cached messages.
7. **Splitting traffic** across workspaces or parallel workers that each assemble slightly different prompts, so N workers write N entries and read none of each other's.
8. **Prefix too short** for the model's minimum.
9. **Entries expiring** between sparse requests.

The harder lab task finds the first of these mechanically, and in your own code you can do the same: log a hash of each block, compare consecutive requests, and report the first block whose hash changed.

#### Patterns that keep caches healthy

- Put volatile data in the **last user message**, after the final breakpoint.
- Keep one canonical serialisation function for tools and structured context, with sorted keys.
- Make histories **append-only**; compact in a controlled way, accepting one cold request when you do.
- For operator instructions that must change mid-conversation, the documentation describes appending a `system` role message to `messages` on supported models, instead of editing the top-level system prompt, which preserves the cached history prefix.
- **Pre-warm** if the first request after a gap is latency sensitive: send a request that writes the cache before the user arrives. Do not pre-warm when traffic is continuous, since the first real request warms it anyway.
- **Mind concurrency**: a cache entry becomes readable once the first response begins, so if many identical requests start at the same instant, they all write. Send one first, then the rest.

#### Common mistakes

- **Assuming it is on.** Caching needs a marker (explicit or automatic).
- **Caching content that is too short** and never noticing.
- **Dynamic data in the system prompt.**
- **Not monitoring the hit rate.**
- **Using the 1-hour lifetime by default**, doubling write cost where 5 minutes would stay warm.
- **Counting only input tokens** when computing savings: cache reads change the whole bill.
- **Editing history** and wondering why costs rose.

**Try it.** Do `first_divergence` for the five mistakes above. Which one would your logs reveal first?

#### A worked scenario: a document assistant

Omar's team lets people ask questions about a 60-page policy PDF. Each request sent the full document (about 40,000 tokens) plus the question, and a typical conversation took six questions. The first bill was larger than expected. Omar moves the document and instructions into the system prompt, adds a breakpoint after them, and puts the question in the user message. The usage log shows a write on the first question and reads for the rest, and the hit rate for the feature climbs to about 80%. A week later it falls to 5%: a developer added "Current time: ..." to the top of the system prompt for logging. The hit-rate alert fires the same afternoon, the timestamp moves to the end of the user message, and the rate recovers. Omar also notices that users often come back after twenty minutes, so he tests the 1-hour lifetime on that feature: at the observed gaps the extra write cost is repaid by the extra hits, and he keeps it for that route only. The conclusion is not a configuration but a habit: caching is a property of how prompts are assembled, and it needs a dashboard like any other.

#### Questions people ask at this point

**Does caching change the answers?** No. The cache stores the processed prefix; the model behaves as if it had read the same tokens normally.

**Is the cache shared between users?** Within a workspace, requests with an identical prefix share entries; it is never shared across organisations. Do not rely on caching for isolation, and keep per-user secrets out of shared prefixes anyway.

**How is this different from the context window?** The window limits how much the model can read; caching reduces the cost and latency of re-reading the same prefix.

**Do tool results get cached?** They are part of the messages and cache like any block when they fall before a breakpoint. Server tools that insert their own cache writes can show writes you did not mark.

**Can I use it with batches?** Yes, within the documented constraints; check the current notes for lifetimes and combinations.
