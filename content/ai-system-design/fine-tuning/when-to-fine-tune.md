## The question

You want a model to do something better: answer from your company's knowledge, follow your support style, output a strict format, or handle a niche task. There are three main levers — **prompting**, **retrieval (RAG)** and **fine-tuning** — and choosing wrongly wastes months. The key distinction:

- **Knowledge** (facts that change, documents, customer data) → give it to the model at inference time with **retrieval**.
- **Behaviour** (style, format, task skill, following a specific policy consistently) → shape it with **prompting** first, and **fine-tuning** if prompting can't get there or costs too much.

## Start with prompting

Prompting is the cheapest, fastest and most flexible lever, and modern models follow detailed instructions well.

- Write clear instructions, provide context, specify the output format, and include a few **examples** (few-shot).
- Use structured outputs (JSON schema modes) for formats.
- Break complex tasks into steps (prompt chaining) or use tools.
- Build an **eval set first**, so you know whether you're improving.

Many teams that "need fine-tuning" actually needed a better prompt and an eval set. Exhaust this lever before moving on.

## Add retrieval for knowledge

When the model needs information it doesn't have — private, recent, or too large to fit in a prompt — retrieve relevant content per request.

- Updating knowledge = updating documents; no retraining.
- Answers can **cite sources**; permissions can be enforced per user.
- Fine-tuning is a poor way to add facts: models learn them unreliably, can't cite them, may hallucinate variations, and need retraining whenever they change.

## Fine-tune for behaviour, latency and cost

Fine-tuning (supervised training on input→output examples, or preference tuning) is worth it when:

- **Consistent behaviour** is hard to achieve with prompts: a precise tone, a domain-specific output structure, complex classification or extraction with many edge cases.
- **Prompt length is a cost or latency problem**: a 4,000-token prompt of instructions and examples can be "baked in", making each request shorter.
- **A smaller model must match a larger one** on a narrow task — fine-tune (or distil into) a small model for big cost and latency savings at high volume.
- **Specialised domains or formats** that base models handle poorly (a proprietary DSL, unusual languages).

Costs: you need **high-quality training data** (hundreds to tens of thousands of examples), an evaluation pipeline, training runs, model hosting (unless the provider hosts fine-tunes), and **re-tuning when base models improve** — a fine-tuned old model can be overtaken by a new base model with a good prompt.

## A decision checklist

1. Is the problem missing **knowledge**? → RAG (plus prompting).
2. Is it **behaviour** you can describe and demonstrate in a prompt? → prompting, few-shot, structured outputs.
3. Still not good enough on evals, or the prompt is too long/expensive at your volume, or you need a smaller/faster model? → fine-tune.
4. Often the answer is **a combination**: a fine-tuned small model for format and style, with RAG for knowledge.

## Types of fine-tuning

- **Supervised fine-tuning (SFT)**: train on example inputs and ideal outputs. The workhorse.
- **Preference tuning** (DPO and RLHF-style methods): train on pairs of better/worse outputs to shape style, helpfulness or safety.
- **Reinforcement fine-tuning**: train with a grader or verifier as the reward for tasks with checkable answers.
- **Full vs parameter-efficient**: updating all weights vs small adapters like LoRA (next lesson) — PEFT is the default for most teams.
- Through **provider APIs** (upload examples, get a hosted fine-tuned model) or **self-hosted** on open-weight models.

## Worked example: support ticket triage

Goal: classify tickets into 45 categories with priority and extract product and order id; 2M tickets/month.

- **Prompting** a large model with category definitions and 20 examples: 91% accuracy on a 1,000-ticket eval; prompt 3,500 tokens → ~7B input tokens/month — expensive at large-model prices.
- **RAG** doesn't apply — this isn't a knowledge problem.
- **Fine-tuning** a small model on 12,000 labelled historical tickets (cleaned, deduplicated, balanced): **93% accuracy** with a 200-token prompt; ~15× cheaper per ticket and 4× faster.
- Ongoing: retrain quarterly with newly labelled tickets; monitor drift as new products launch; keep the large prompted model as a fallback for low-confidence predictions.

## What interviewers probe

- **Senior:** knowledge vs behaviour, RAG vs fine-tuning, and starting with prompting plus evals.
- **Staff:** the full cost model (data, training, hosting, re-tuning), small fine-tuned models vs large prompted models at volume, hybrid architectures, data quality as the main determinant, and maintaining fine-tunes as base models change.
