## Decisions and trade-offs

- **Precompute or rank on request.**
- **Model complexity against the latency budget.**
- **Blend of relevance, freshness and diversity.**

## How it fails

The ranking service is slow and the page is empty because there is no fallback. A feature pipeline stalls and recommendations go stale. A feedback loop amplifies one kind of content.
