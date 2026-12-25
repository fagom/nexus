## Questions to ask first

How many users and messages a day, which tools and file types, what retention promise, and how should service degrade when accelerators run out?

## 1. Requirements

**Functional**

- Multi-turn chat with saved conversation history.
- Streaming responses.
- Free and paid tiers with different models and limits.
- Tools: web search and file uploads.

**Non-functional**

- 20M daily active users, about 15 messages each per day, ~400 output tokens per reply.
- First token within ~1 second.
- Safe: harmful content and abuse are handled.
- Cost per message must be controlled; GPUs are the main expense.

## 2. Estimates

- 20M × 15 = **300M messages/day** ≈ 3.5k/s average, **~10k/s at peak**.
- Output: 10k × 400 = **4M output tokens/s** at peak.
- Input is larger: with history and tools, say 3,000 tokens per request → 30M input tokens/s before prefix caching.
- If an 8-GPU replica sustains ~10k output tokens/s at the target latency, that is **~400 replicas** (3,200 GPUs) plus headroom. Routing to smaller models and caching are therefore not optional.
- Storage: 300M messages × 2 KB ≈ 600 GB/day.

## 3. API

```
POST /v1/conversations/{id}/messages   {content, attachments[]}   → SSE stream
GET  /v1/conversations?cursor=
POST /v1/files                          → pre-signed upload URL
```

## 4. High-level design

1. **Gateway**: authentication, per-tier rate limits and quotas, abuse detection.
2. **Conversation service**: loads history, writes messages (partitioned by user or conversation).
3. **Orchestrator**: builds the prompt (system prompt, history, retrieved file chunks, tool definitions) and runs the tool loop.
4. **Safety classifiers** on input and output.
5. **Model router** chooses a model by tier, difficulty and capacity.
6. **Inference cluster**: continuous batching, paged KV cache, prefix caching.
7. Tokens stream back over **SSE**; the transcript is persisted asynchronously.

## 5. Deep dive: context management

History grows without bound, but the context window and cost don't allow that.

- Keep the system prompt and recent turns verbatim; **summarise** older turns.
- Put stable content first so **prefix caching** works.
- Uploaded files are parsed, chunked and retrieved per question rather than pasted whole.

## 6. Deep dive: serving and capacity

- Interactive traffic runs with a latency target (TTFT and inter-token latency); admit requests based on KV cache availability.
- **Prefix-aware routing** sends a conversation back to a replica that may still hold its cache.
- Separate pools per model and tier; paid users keep priority under load.
- GPU capacity can't be autoscaled in seconds, so plan a reserved baseline, use off-peak capacity for batch work, and define degradation: smaller model, shorter maximum output, queueing for the free tier.

## 7. Tools and safety

- The model proposes tool calls; the orchestrator validates and executes them. Code runs in sandboxes.
- Search results and file contents are **untrusted** and may contain injected instructions; they must not gain authority.
- Moderation on input and output, per-account abuse signals, a reporting flow and red-teaming.
- Streaming complicates output moderation: check in chunks and be able to stop and retract.

## 8. Reliability

- The stream may drop: the client reconnects and resumes, or the reply is completed server-side and fetched.
- Idempotent message submission so a retry doesn't create two replies.
- Multi-region serving, with conversations pinned to a home region.

## 9. Evaluation and cost

- Offline eval suites gate every model and prompt change; then staged rollout and A/B tests.
- Watch TTFT, inter-token latency, errors, refusal rate, feedback and **cost per message by tier**.
- Levers in order of impact: routing to smaller models, prompt and output length, prefix caching, quantisation, batching.

## In production

Two published ideas shape the serving tier: scheduling at the level of each generation step, introduced by [Orca](https://www.usenix.org/conference/osdi22/presentation/yu), and paged management of the KV cache, introduced with [vLLM](https://arxiv.org/abs/2309.06180). Together they let many conversations of different lengths share a GPU efficiently.

## Data model

```
conversation(id, user, title, created_at)
message(id, conversation_id, parent_id, role, content, model, tokens, status)
memory(user, fact, source_message, updated_at)        attachment(id, message_id, uri)
```

A **parent id** per message makes edits and regenerations into branches instead of overwrites.

## Deep dive: the life of a turn

The API authenticates and checks quota, loads history, builds the context, runs an input safety check in parallel with starting generation, and streams tokens. The client connection may drop: generate into a server-side buffer keyed by message id, so a reconnect resumes instead of paying twice. A stop button must actually cancel work on the GPU.

## Deep dive: long conversations

Keep the system prompt and tools stable for prefix caching, keep recent turns verbatim, summarise older ones and retrieve specific earlier facts when referenced. Tell users when something was dropped rather than inventing it.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Model replica dies mid-stream | truncated answer | save partial, offer retry |
| Capacity shortage | long waits | tiered priority, smaller model, shorter output |
| Tool hangs | turn stalls | timeouts, answer without it |
| Safety service down | risk | fail closed for high-risk features |

## Rollout and cost

New models roll out to a percentage with evals and guardrails on refusals, reports and length. Cost per turn is mostly input tokens in long chats, so caching and compaction matter more than clever routing.

## Debugging quality complaints

"It got worse this week" needs to become something testable. Check what changed: model version, system prompt, tool definitions, retrieval index, sampling settings, context truncation rules, or the traffic mix. Keep every response tagged with those versions. Then sample complaints and negative ratings, sort them by failure type (refused wrongly, forgot earlier context, wrong fact, bad format, tool failed), and add representative ones to the evaluation set. Without that tagging, a quality regression is indistinguishable from a change in what people ask.

Latency complaints split differently: queueing for capacity, long prompts with cache misses, or slow tools. Show time to first token and tokens per second separately, per model and region.

## Abuse and account protection

A free assistant attracts automated use, account farming and attempts to extract harmful content. Rate limit by account, device and network, with limits in tokens as well as requests. Classify inputs and outputs, and handle clear violations before spending on generation. Watch for patterns across accounts that individually look innocent. Keep a path for legitimate heavy users so that defences do not fall mainly on them, and an appeal route for wrongly blocked accounts.

## Data handling

Conversations contain personal and business secrets. Encrypt them, restrict staff access with logged justification, define retention, make deletion reach backups and derived stores on a stated schedule, and keep training use separate with its own consent. Temporary chats that are never stored need a path that skips logging throughout, including debugging logs, which are the place such promises are usually broken.

## Capacity during a spike

A launch can multiply traffic overnight, and accelerators cannot be added in minutes. Plan the degradation order: shorten maximum output, route free traffic to a smaller model, queue with an honest position, pause costly features such as long context or image generation, and protect paying and in-progress conversations. Decide these in advance and give operators a switch for each.

## Arguing build choices

One large model for everything is simple and expensive. A router that sends easy requests to a small model saves a great deal and introduces inconsistency and a new thing to evaluate. Mention both, and how you would know the router is wrong: sample routed requests, run them through the large model, and compare.

## Harder follow-ups, answered

**Conversation history exceeds the window.** Keep recent turns verbatim, summarise older ones, retrieve specific earlier passages when referenced, and tell the user when something may have been dropped.

**A response stream breaks halfway.** Persist generated text as it streams, let the client resume from the last received position, and do not charge twice for a retry.

## The two-minute answer

"Clients stream from an API that stores conversations, assembles context, runs safety checks and calls an inference fleet with continuous batching and prefix caching; tools and retrieval run as separate services. Limits are per token, overload has a planned degradation order, and every response is tagged with model and prompt versions so quality and cost can be tracked and rolled back."

## What interviewers look for

- **Mid level:** API, chat storage, an LLM service, streaming.
- **Senior:** token-based capacity estimates, context management, batching and KV cache, tiered limits, safety.
- **Staff:** routing and unit economics, capacity planning under GPU scarcity, degradation modes, evaluation gating, injection risks from tools.
