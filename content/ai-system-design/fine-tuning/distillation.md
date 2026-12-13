## The idea

A large model (the **teacher**) does a task well but is slow and expensive. **Distillation** trains a smaller model (the **student**) to reproduce the teacher's behaviour on that task. The student is often 10–100× cheaper and several times faster, and — on a well-defined task — can come close to the teacher's quality, sometimes matching it.

It's the standard path once an LLM feature has proven its value with a large model and its volume makes cost and latency matter: **prototype with the biggest model, then distil**.

## Two flavours

**Logit (soft-label) distillation.** The classic method (Hinton et al.): train the student to match the teacher's full **probability distribution** over outputs, usually softened with a temperature, not just the single correct answer. Those soft probabilities carry rich information ("this is most likely a cat, somewhat like a fox, nothing like a car"). For LLMs this means matching the teacher's next-token distributions — which requires access to the teacher's logits and a shared tokeniser, so it's mostly used when you control both models (e.g. labs training small models from their large ones).

**Sequence-level distillation (synthetic data).** Run the teacher on many inputs, collect its **outputs** (and optionally its reasoning), filter them for quality, and fine-tune the student on those input→output pairs with ordinary supervised fine-tuning. This works with any teacher, including API models (subject to the provider's terms of use), and is what most application teams mean by distillation.

## The pipeline

1. **Define the task narrowly** and build an eval set with ground truth or a reliable grader — this is how you'll know whether the student is good enough.
2. **Collect inputs** that match production traffic: real (anonymised) requests plus synthetic variations to cover edge cases and rare categories.
3. **Generate teacher outputs**, using your best prompt, possibly with extra test-time compute (reasoning, multiple samples, self-consistency) — the teacher can be made *better* offline than it would be affordable online.
4. **Filter**: keep only outputs that pass automated checks (schema valid, tests pass, a judge's score above a threshold) or human review. Data quality is the main lever.
5. **Train** the student (often with LoRA/QLoRA, sometimes full fine-tuning for small models).
6. **Evaluate** against the teacher on the eval set — by category, including hard cases.
7. **Deploy with a fallback**: route low-confidence or out-of-distribution inputs to the teacher (a **cascade**), and keep logging so the next round of distillation covers the gaps.

## What students lose

- **Breadth**: a distilled student is good at the distribution it was trained on and weaker elsewhere. Monitor the share of traffic that looks unlike the training data.
- **Hard cases**: the long tail where the teacher reasons carefully. Use the cascade.
- **Freshness**: when the teacher or the task changes, the student must be re-distilled.

## Reasoning distillation

Distilling the **reasoning traces** of reasoning models into smaller models has proven very effective: e.g. DeepSeek released small models fine-tuned on R1's reasoning outputs that performed far above their size on maths and code. For your own tasks, including concise reasoning in the student's targets can improve accuracy on multi-step problems, at the cost of longer outputs.

## Worked example: product attribute extraction

An e-commerce marketplace extracts 30 attributes (brand, material, size, colour…) from 5M new listings a month.

- **Teacher**: a large frontier model with a detailed prompt and reasoning, 94% field-level accuracy on a 2,000-listing eval; cost ≈ $0.02 per listing → $100k/month; latency ~8 s.
- **Data**: 150k listings sampled across categories; teacher outputs validated (schema, value vocabularies, cross-field consistency); 128k kept.
- **Student**: an 8B open model fine-tuned with LoRA; **92.5%** accuracy overall, 85% on the rarest categories.
- **Cascade**: if the student's output fails validation or its confidence (token-probability-based) is low — ~8% of listings — call the teacher. Blended accuracy 93.6%.
- **Cost**: self-hosted student ≈ $0.001 per listing plus teacher fallback ≈ $0.0016 → **~$13k/month** (an ~87% saving), latency ~0.6 s for most listings.
- Re-distil quarterly with newly logged hard cases.

## What interviewers probe

- **Senior:** teacher/student idea, synthetic-data distillation pipeline, and evaluating the student against the teacher.
- **Staff:** when distillation pays off (volume × cost × stability of the task), data generation and filtering strategy, cascades and confidence routing, monitoring out-of-distribution traffic, re-distillation cadence, and licensing constraints on using teacher outputs.
