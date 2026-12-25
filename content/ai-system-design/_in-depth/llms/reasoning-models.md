## What a reasoning model is

A standard chat model starts producing its answer immediately, one token after another. For a hard maths problem, a tricky bug or a multi-step plan, that's like asking a person to answer without scratch paper. **Reasoning models** are trained to **think first**: they generate a long internal chain of reasoning (often thousands of tokens) — exploring approaches, checking intermediate results, backtracking from dead ends — and only then write the final answer.

Examples include OpenAI's o-series, DeepSeek-R1, Claude models with extended thinking, and Gemini's thinking modes. Many modern models are *hybrid*: you can switch thinking on or off, or set a **thinking budget**, per request.

## How they're trained

1. **Chain-of-thought prompting** came first: asking "think step by step" improved accuracy on multi-step problems even without special training, showing that intermediate tokens act as working memory and extra computation.
2. **Reinforcement learning on verifiable rewards (RLVR)** is the key ingredient. Give the model problems whose answers can be checked automatically — maths with known answers, code with unit tests, puzzles with verifiers. Sample many reasoning attempts, reward the ones that reach correct answers, and update the model. Over many iterations the model *discovers* useful reasoning behaviours: decomposing problems, trying alternatives, verifying, noticing its own mistakes.
3. Supervised fine-tuning on curated reasoning traces (sometimes distilled from a larger reasoning model) can bootstrap or transfer this ability to smaller models.

## Test-time compute

The big idea: **you can buy accuracy with compute at inference time**, not just with bigger models or more training. Ways to spend it:

- **Longer reasoning** per answer (a bigger thinking budget).
- **Parallel sampling**: generate N answers and pick by majority vote (self-consistency) or with a verifier or reward model (best-of-N).
- **Search**: explore a tree of partial solutions, scoring branches.

On hard benchmarks, accuracy rises roughly with the logarithm of thinking tokens — each doubling of thinking helps, with diminishing returns. On easy questions, extra thinking adds cost and latency with little or no benefit, and can occasionally cause "overthinking".

## The trade-offs for system design

**Latency.** Thousands of reasoning tokens at, say, 50–100 tokens/s means **tens of seconds** before the answer. That's acceptable for a background coding task or a research report, but not for autocomplete or a voice assistant. Stream progress ("thinking…", summarised steps) to keep users informed.

**Cost.** You pay for reasoning tokens as output tokens. A response with 6,000 thinking tokens and 400 answer tokens costs ~16× an answer-only response at the same price per token.

**Routing.** The practical design is a **router**: send simple requests to a fast standard model (or thinking off), and hard ones — multi-step maths, complex code, planning, ambiguous analysis — to a reasoning model or a high thinking budget. Routers can use heuristics (task type, length), a small classifier, or a cascade ("try the cheap model; escalate if a verifier fails or confidence is low").

**Context.** Reasoning traces consume context window. In multi-turn conversations and agent loops, providers typically drop or summarise previous turns' thinking; check how your provider handles reasoning in tool-use loops.

**Observability and trust.** Visible reasoning helps debugging, but a model's stated reasoning isn't guaranteed to be a faithful account of how it reached the answer. Evaluate outcomes, not just how convincing the trace looks.

## Worked example: a data-analysis assistant

- 70% of requests are lookups and simple charts: standard model, ~1.5 s, ~600 output tokens.
- 30% are multi-step analyses ("why did churn rise in Q3 across these segments?"): reasoning mode with a 8k-token thinking budget, ~40 s, ~9k output tokens.
- Cost per 1,000 requests: 700 × 600 + 300 × 9,000 = 0.42M + 2.7M ≈ **3.1M output tokens** — the 30% hard requests drive ~87% of output cost. Worth it if they're the requests users value most; measure success rate per tier.
- A cascade cut cost further: try the standard model first on medium cases, check the SQL runs and results are consistent, and escalate only on failure.

## What interviewers probe

- **Senior:** what reasoning models are, when they help (verifiable, multi-step tasks), and their latency and cost implications.
- **Staff:** test-time compute as a tunable dial, routing and cascades with verifiers, user experience for long-running answers, evaluation of cost vs accuracy per task tier, and how RL on verifiable rewards shapes what these models are good at.
