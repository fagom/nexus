## The bottleneck it attacks

Decode produces one token per forward pass of the big model, and each pass is limited by reading all the weights from memory. For a single sequence the GPU's compute is mostly idle. Verifying several tokens at once costs almost the same as generating one — a forward pass over 5 tokens reads the same weights as a pass over 1.

**Speculative decoding** exploits this: a cheap **draft** proposes several tokens ahead, and the big **target** model checks them all in **one** forward pass, keeping the ones it agrees with.

## The algorithm

1. The draft model (say, a 1B model of the same family) generates **k** tokens autoregressively — cheap, because it's small.
2. The target model runs **one** forward pass over the context plus those k draft tokens, producing its own probability distribution at each of the k+1 positions.
3. Walk through the draft tokens in order. Accept each draft token with probability **min(1, p_target / p_draft)**. At the first rejection, sample a replacement from an adjusted distribution (the normalised positive part of p_target − p_draft) and stop.
4. If all k are accepted, take one bonus token from the target's last position.

This acceptance rule (from the original speculative sampling papers) guarantees that the output follows **exactly the target model's distribution** — it's not an approximation. With greedy decoding, it simplifies to "accept while the draft token equals the target's argmax".

Each target pass now yields between 1 and k+1 tokens instead of exactly 1.

## How much faster?

It depends on the **acceptance rate α** (how often the target agrees with the draft) and the draft's relative cost. Expected tokens per target pass with k drafts ≈ (1 − α^(k+1)) / (1 − α).

- α = 0.8, k = 4: ≈ 3.4 tokens per pass. If drafting costs ~10–15% of a target pass per token, end-to-end decode speed-up is roughly **2–2.5×**.
- α = 0.5: ≈ 1.9 tokens per pass — a modest gain that the drafting cost may cancel.

Acceptance is high for predictable text — code, structured output, boilerplate, summaries that copy from the input — and lower for creative or high-temperature generation.

## Variants

- **Separate draft model**: simplest; needs a small model with the same tokeniser and similar behaviour, ideally distilled from the target.
- **Draft heads** (Medusa, EAGLE-style): extra lightweight heads attached to the target model predict the next several tokens from its hidden states. No separate model to serve, and acceptance is often higher; requires training the heads. Tree-based verification checks several candidate continuations at once.
- **Prompt lookup / n-gram drafting**: propose tokens by copying spans from the prompt (e.g. when editing code or quoting documents). Free, and very effective for "rewrite this file with small changes".
- **Self-speculation**: use early exits or a subset of the target's layers as the draft.

## Trade-offs in production

- **Batch size matters.** Speculation shines at small batch sizes, where decode is purely memory-bound. At large batch sizes the GPU is already compute-busy, and the extra verification work can **reduce** total throughput. Many servers enable speculation adaptively based on load.
- **Memory**: a draft model and its KV cache take GPU memory away from the target's batch.
- **Latency vs cost**: speculation primarily improves per-user latency (tokens/s seen by a user), which matters for interactive and agentic workloads where generation speed is the bottleneck.
- **Engineering**: tokeniser compatibility, keeping the draft in sync with target model updates, and monitoring acceptance rates per traffic type.

## Worked example: code-editing assistant

- Target: 70B model; draft: a 1B distilled model; k = 5.
- On code edits, measured acceptance ~0.85 → ~3.8 tokens per target pass. Combined with n-gram drafting from the original file for unchanged regions, decode reaches ~2.8× the baseline speed at batch sizes up to ~16.
- At peak load (batch 128), the gain falls to ~1.2× and throughput drops 5%, so the server disables speculation above batch 64.
- Result: a 600-token edit streams in ~5 s instead of ~14 s for most users, with identical output distribution.

## What interviewers probe

- **Senior:** the draft–verify idea, why verification is cheap, and that the output distribution is unchanged.
- **Staff:** acceptance-rate maths, workloads where it helps, interaction with batch size and throughput, draft heads vs separate drafts vs prompt lookup, and how to operate it adaptively.
