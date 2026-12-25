## The cost of full fine-tuning

Full fine-tuning updates **every** parameter. With the Adam optimiser in mixed precision, training needs roughly **16 bytes per parameter**: weights (2), gradients (2), optimiser states (8, two FP32 moments) and an FP32 master copy (4) — plus activations. For a 7B model that's ~112 GB before activations; for a 70B model, over a terabyte — a multi-node GPU cluster. And every fine-tuned variant is a full copy of the model to store and serve.

**Parameter-efficient fine-tuning (PEFT)** freezes the base model and trains a tiny number of new parameters, getting most of the quality of full fine-tuning for many tasks at a fraction of the cost.

## LoRA: low-rank adapters

The insight behind **LoRA** (Low-Rank Adaptation): the *change* needed to adapt a weight matrix to a new task has low "intrinsic rank". So instead of learning a full update ΔW (d × d), learn it as the product of two thin matrices:

ΔW = B × A, where A is r × d and B is d × r, with rank r ≪ d (e.g. r = 8–64).

During training, the frozen weight W is used as is, and the layer computes `W·x + (α/r)·B·A·x`. B starts at zero, so training begins from the base model's behaviour.

Numbers for a single 4,096 × 4,096 projection: full update = 16.8M parameters; LoRA with r = 16 = 2 × 16 × 4,096 = **131k** parameters (0.8%). Applied to the attention and MLP projections of a 7B model, LoRA typically trains **0.1–1%** of the parameters.

Benefits:

- **Memory**: no gradients or optimiser states for frozen weights → fine-tuning a 7B model fits on a single 24–48 GB GPU.
- **Storage**: an adapter is megabytes to a few hundred MB, not tens of GB.
- **No inference latency** if merged: after training, W' = W + BA can be folded into the weights.
- **Swappable**: keep one base model and many adapters.

## QLoRA: fine-tuning on a quantised base

**QLoRA** loads the frozen base model in **4-bit** (NF4 quantisation with double-quantised scales) and trains LoRA adapters in 16-bit on top, with paged optimisers to absorb memory spikes. The QLoRA paper showed fine-tuning a 65B model on a single 48 GB GPU with quality close to 16-bit fine-tuning. It's the standard way to fine-tune large open models on modest hardware, at some cost in training speed.

## Hyperparameters that matter

- **Rank r**: 8–16 is often enough for style and format; 32–128 for harder skills. Higher rank = more capacity, more memory.
- **Alpha** (scaling): commonly set to r or 2r.
- **Target modules**: applying LoRA to all linear layers (attention and MLP) usually beats attention-only.
- **Learning rate**: higher than full fine-tuning (e.g. 1e-4 to 2e-4), with warm-up.
- **Data quality and quantity** dominate everything: a few thousand clean, diverse, representative examples beat 100k noisy ones.

Variants (DoRA, rsLoRA, LoRA+ and others) tweak the parameterisation or training dynamics; they help in some settings but aren't required.

## Limitations

- LoRA is great at **behaviour, style, format and narrow skills**; it's less effective than full fine-tuning for large shifts like a new language or substantial new knowledge, and it doesn't make RAG unnecessary.
- It can still cause **catastrophic forgetting** of general abilities with aggressive training — evaluate general capabilities too, not just the target task.

## Serving many adapters

Because adapters are small and the base model is shared, one GPU deployment can serve **many fine-tunes**: per customer, per task, per language.

- Systems such as S-LoRA, Punica, and multi-LoRA support in vLLM and other servers keep the base model once in GPU memory, load adapters on demand (from CPU or disk), and **batch requests for different adapters together** using specialised kernels.
- Unmerged adapters add a small compute overhead per token; for one dominant fine-tune, merging is simpler.

## Worked example: per-customer writing style

A B2B platform drafts marketing emails in each customer's brand voice; 400 enterprise customers.

- Data: 500–2,000 approved emails per customer, cleaned and formatted as instruction → email pairs.
- Training: QLoRA on an 8B open model, r = 16 on all linear layers, 3 epochs; ~20 minutes per customer on one GPU.
- Storage: ~40 MB per adapter × 400 ≈ 16 GB — trivial.
- Serving: one vLLM deployment of the base model with multi-LoRA; the request carries `adapter=customer_123`; up to 64 adapters hot in GPU memory, others loaded from local SSD in ~100 ms.
- Evaluation: brand-voice judge (LLM-as-judge calibrated with marketing reviewers) plus a general-writing regression suite; adapters that regress are not promoted.
- Alternative compared: full fine-tuning per customer would need 400 copies of 16 GB each and far more GPU memory to serve.

## What interviewers probe

- **Senior:** why full fine-tuning is expensive, how LoRA reduces trainable parameters, and QLoRA for limited hardware.
- **Staff:** memory arithmetic, choosing rank and targets, multi-adapter serving architecture, evaluating forgetting, data quality pipelines, and when full fine-tuning or a bigger base model is the better choice.
