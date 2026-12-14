## Decisions and trade-offs

- **Draft model size:** better guesses cost more to produce.
- **How many tokens to guess** before verifying.
- **Latency against throughput:** it helps a lightly loaded server more than a saturated one.

## How it fails

Low acceptance on unfamiliar text makes it slower than plain decoding. The draft uses memory that could have served more requests. A mismatched tokenizer makes it useless.

## In production

Monitor acceptance rate and tokens per step by workload, and switch it off where it does not pay. Verify the output distribution matches the target model's for your configuration.
