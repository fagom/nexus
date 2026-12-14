## Decisions and trade-offs

- **Sparse experts** cut compute per token and keep all parameters in memory.
- **Long context** against cost and accuracy.
- **Spread experts across devices** at a communication price.

## In production

Watch expert load balance and interconnect saturation. Price and limit long requests separately, and compare quality against retrieval with a shorter context before making long context the default.
