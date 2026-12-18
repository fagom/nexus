## Caching as an architectural property

Prompt caching rewards systems that separate **what is stable** from **what is volatile** and build prompts in that order. This shapes architecture beyond a single call: a shared, versioned system prompt; deterministic tool registries; append-only conversation state; and a clean place for per-request data. When teams retrofit caching onto prompts that interleave dynamic data everywhere, they discover how much accidental coupling there is. Designing for the prefix from the start also improves reproducibility: if two requests are byte-identical up to the breakpoint, you can reason about their behaviour and compare changes cleanly.

## Cost modelling

Model the bill per route: expected requests per cache lifetime, prefix size, write multiplier, read multiplier, and output size. A route with a large prefix and many requests per lifetime saves most of its input cost; a route with sparse traffic can lose money because each write carries a premium that is never recouped. Because read multipliers differ by model (about a tenth on many, a smaller fraction on the newest), re-run the model when you change models. Remember that cache reads also tend to be cheaper in rate-limit accounting on the first-party API, so caching raises effective throughput as well as lowering cost.

## Latency effects

Reading a cached prefix skips the work of processing those tokens, which cuts time to first token for long prompts, often substantially. Writes cost slightly more than uncached processing, so the first request is marginally slower. Pre-warming moves that cost off the user's critical path. For agent loops, where each turn re-sends a growing history, caching the stable prefix and the growing tail keeps per-turn latency roughly flat as the conversation lengthens.

## Observability

Instrument caching like a database cache. Record per request: cache write tokens, cache read tokens, uncached input tokens, the hit rate, and which prompt version produced them. Alert on a drop in hit rate, since a regression almost always means a change in prompt assembly. Keep the ability to diff consecutive prompts block by block, with hashes, so that a regression can be traced to a specific block in minutes. Track cost per route, and attribute savings, which helps justify the engineering effort.

## Interaction with other features

Changing the model, the tool set, certain thinking and effort settings, or the content of earlier blocks invalidates entries from that point. Compaction and context editing rewrite history, so they trade one cold request for a smaller context; plan them deliberately. Multi-agent designs that launch parallel workers with slightly different prompts multiply writes and reduce reads; fewer lanes with a byte-identical shared prefix, or sequential passes, often cost less. Server tools can insert their own cache writes after results, which is expected behaviour, not an invalidator.

## Decisions and trade-offs

Five-minute versus one-hour lifetime: cheaper writes and automatic refresh under steady traffic versus survival across gaps at double the write price. Explicit breakpoints versus automatic: control and guaranteed read points versus simplicity. Larger cached prefixes versus focused prompts: more savings per hit versus the attention cost of long prompts (caching makes long prompts cheaper, not better). Append-only history versus compaction: cache health versus context size.

## How it fails

Caching fails silently: nothing errors when a prefix is too short, a timestamp changes it, a tool is reordered or traffic is too sparse. Costs look normal until someone compares them with the expected savings. Other failures include writing without ever reading (sparse traffic), cross-workspace splits, concurrent first requests that all write, and misreading usage fields, for example treating `input_tokens` as the whole prompt when most of it is in the cache fields.

## In production

Teams build prompts through one function that orders blocks and serialises deterministically, add a hit-rate metric per route with an alert, test that two representative requests share the expected prefix, log per-block hashes in a debug mode, and review cache economics when changing models. They keep per-request data after the last breakpoint and treat any "small change" to the top of a prompt as a cost-affecting release.

## Interview angles

- "How does prompt caching work?" The API caches the processed prefix, in the order tools, system, messages, up to a breakpoint; an identical later prefix is read at a fraction of the cost.
- "Why might a cache never hit?" Something in the prefix varies (timestamps, unsorted JSON, reordered tools), the prefix is below the model's minimum, entries expire between requests, or traffic is split across workspaces.
- "What does it cost?" Writes at 1.25x (5 minutes) or 2x (1 hour) of normal input, reads at a small fraction, so it pays from the second request.
- "How do you verify it works?" Read the usage fields and track the hit rate.
- "How do you design prompts for caching?" Stable content first, volatile content after the last breakpoint, deterministic serialisation and append-only history.
