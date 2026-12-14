## Decisions and trade-offs

- **Encoder, decoder or both:** encoders for classification and embeddings, decoders for generation.
- **Size:** a smaller model fine-tuned often beats a large one on a narrow task, at a fraction of the cost.
- **Context length** is paid for in memory and latency.

## How it fails

Fluent, unsupported statements. Sensitivity to how a question is phrased. Weakness at exact arithmetic and counting characters. Silent truncation when input exceeds the window.

## In production

Choose the smallest model that passes your evaluation. Pin weights and tokenizer together. Measure time to first token and tokens per second at realistic concurrency, not on one request, and set limits on input and output length.
