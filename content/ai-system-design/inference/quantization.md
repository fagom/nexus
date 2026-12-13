## The idea

Model weights are normally stored as 16-bit floating-point numbers (BF16/FP16). **Quantisation** stores them — and sometimes activations and the KV cache — with fewer bits: 8-bit integers or floats, 4-bit integers, sometimes less. Fewer bits mean:

- **Less memory**: a 70B model needs ~140 GB in 16-bit, ~70 GB in 8-bit, ~35–40 GB in 4-bit. A model that needed two GPUs may fit on one; more memory is left for the KV cache (more concurrent requests).
- **Faster decode**: decode is memory-bandwidth-bound, so reading half the bytes per step makes each step up to ~2× faster.
- **Faster compute** when the hardware has low-precision math units (FP8 on H100/H200/B200 class GPUs, INT8 on many accelerators).

The cost is some loss of accuracy, which ranges from negligible to severe depending on the method, the bit width and the task.

## How it works

Quantisation maps a range of real values onto a small set of levels. For symmetric INT8:

`scale = max(|w|) / 127`, `q = round(w / scale)`, and dequantise with `w ≈ q × scale`.

The rounding error depends on how the **scale** is chosen and how many values share it:

- **Per-tensor**: one scale for a whole matrix — crude; one large value wastes resolution for all the others.
- **Per-channel** (per row/column): much better.
- **Per-group / block-wise** (e.g. every 64 or 128 weights share a scale): the standard for 4-bit; the scales add a small overhead (~0.25–0.5 bits per weight).

**Outliers** are the main difficulty. Some activation channels in LLMs have values 100× larger than the rest; quantising them naively destroys accuracy. Methods such as **SmoothQuant** move that difficulty from activations into weights, and **AWQ** protects the most important weight channels based on activation statistics.

## Families of methods

- **Weight-only quantisation** (e.g. INT4 weights, 16-bit activations): GPTQ and AWQ are common post-training methods. Big memory savings and faster memory-bound decode; compute still happens in 16-bit after dequantising on the fly. Popular for serving at small batch sizes and on consumer GPUs (GGUF formats for llama.cpp are in this family).
- **Weight + activation quantisation** (W8A8 in INT8 or **FP8**): uses low-precision matrix units for both prefill and decode. FP8 (E4M3 format) with per-channel or per-block scales typically keeps quality within a fraction of a percent of BF16 for large models, and is now a standard production choice on hardware that supports it.
- **KV cache quantisation** (8-bit, sometimes 4-bit): halves KV memory, increasing concurrency and maximum context.
- **Quantisation-aware training (QAT)**: simulate quantisation during training or fine-tuning so the model learns to tolerate it. Better quality at low bit widths, at the cost of a training run. Some model releases ship official QAT checkpoints.

**Post-training quantisation** needs only a small calibration set (a few hundred representative samples) to set scales — minutes to hours, no retraining.

## Quality: measure on your task

Rules of thumb: 8-bit is usually near-lossless for large models; 4-bit weight-only is usually good for large models (70B+) and more noticeable for small ones; below 4 bits, quality drops quickly. But averages hide task-specific damage — reasoning, maths, code, long context and multilingual tasks often degrade first.

Evaluate the quantised model on **your own eval suite**, compare with the 16-bit baseline, and look at worst-case categories, not just the average.

## Worked example: serving a 70B model

| Precision | Weights | GPUs (80 GB) | KV room | Relative decode speed | Quality vs BF16 |
|---|---|---|---|---|---|
| BF16 | 140 GB | 2 (tight) | small | 1× | baseline |
| FP8 W8A8 | 70 GB | 1–2 | large | ~1.6–1.8× | within ~0.5% on our evals |
| INT4 AWQ (weights) | ~38 GB | 1 | large | ~2–2.5× at small batch | −1.5% overall, −4% on maths |

Decision: FP8 for the main chat product (quality critical, high batch); INT4 for an internal summarisation tool where the small maths regression doesn't matter and cost does.

## What interviewers probe

- **Senior:** what quantisation trades, memory savings by bit width, and why it speeds decode.
- **Staff:** weight-only vs W8A8/FP8 vs KV quantisation and when each pays off, outlier handling, calibration, task-specific evaluation and regression gates, and the effect on GPU count and cost per token.
