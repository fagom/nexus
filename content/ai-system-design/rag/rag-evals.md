## Why RAG needs its own evaluation

A RAG answer can go wrong in two places: **retrieval** didn't find the right information, or **generation** misused what it found (ignored it, contradicted it, or added unsupported claims). A single "was the answer good?" score can't tell you which — so you won't know whether to fix chunking, the retriever, the reranker, or the prompt. Evaluate the stages **separately and end to end**, and gate every change on the results.

## Build a golden set

The foundation is a set of realistic questions with known good outcomes:

- **Source questions from reality**: search logs, support tickets, Slack questions, user interviews. Add edge cases deliberately: multi-hop questions, questions with no answer in the corpus, ambiguous ones, questions needing recent documents, questions about restricted documents.
- For each question, label the **relevant chunks/documents** and a **reference answer** (or key facts the answer must contain).
- Start with 100–300 well-chosen examples; grow over time with every production failure you find.
- LLMs can **draft** synthetic questions from documents to bootstrap coverage — but review them, because synthetic questions tend to be easier and more literal than real ones.
- Keep it versioned and stratified by category so you can see where changes help or hurt.

## Retrieval metrics

Given labelled relevant chunks:

- **Recall@k**: fraction of questions where (all, or at least one) relevant chunk appears in the top k. The most important retrieval metric for RAG: if the evidence isn't retrieved, the generator can't use it.
- **Precision@k**: fraction of the top k that are relevant — affects prompt noise and cost.
- **MRR / nDCG**: rank-sensitive — is the best evidence near the top?
- **Context recall / precision** (LLM-graded variants): does the retrieved context contain the facts needed for the reference answer?

Measure each stage: first-stage recall@100 (the ceiling for reranking), then post-rerank recall@k.

## Generation metrics

- **Faithfulness / groundedness**: is every claim in the answer supported by the retrieved context? An LLM grader can split the answer into claims and check each against the context. This catches hallucination even when the answer sounds right.
- **Answer relevance**: does it actually address the question?
- **Correctness**: does it match the reference answer's key facts?
- **Citation quality**: do cited sources support the sentences they're attached to?
- **Abstention**: for unanswerable questions, does the system say it doesn't know instead of inventing an answer?

Use **code-based checks** where possible (required facts present, citation format valid, numbers match) and **LLM-as-judge** with clear rubrics for the rest — calibrated against a few hundred human judgements (see the LLM-as-a-judge lesson).

## Gate changes on evals

Every change — chunk size, embedding model, retriever weights, reranker, prompt, LLM version — runs through the suite:

1. Run offline against the golden set; compare with the current production baseline.
2. Look at **per-category** results and individual regressions, not just the average.
3. Block deploys that regress key metrics beyond a threshold.
4. For larger changes, ship behind a flag and run an online **A/B test**.

Tooling: open-source frameworks (Ragas, DeepEval, promptfoo, TruLens and others) or an internal harness; what matters is that it's automated and runs in CI.

## Online evaluation

Offline sets miss what real users ask. In production:

- Collect explicit feedback (thumbs, "was this helpful?") and implicit signals (follow-up rephrasing, escalation to a human, copy/click on citations).
- Sample live traffic for LLM-graded faithfulness and relevance, and for human review.
- Track retrieval health: empty or low-score retrievals, top sources, stale documents being cited.
- Feed failures back into the golden set.

## Worked example: a policy assistant change

Proposal: switch embedding model and increase chunk size from 400 to 700 tokens.

| Metric | Baseline | Candidate |
|---|---|---|
| Recall@5 (overall) | 86% | 89% |
| Recall@5 (table questions) | 78% | 70% ↓ |
| Faithfulness | 95% | 96% |
| Correct abstention | 81% | 82% |
| Avg prompt tokens | 3.1k | 4.4k ↑ |

Decision: the average improved, but table questions regressed — larger chunks merged tables with surrounding text. Keep the new embedding model, revert the chunk size, and handle tables as separate chunks. Re-run: recall@5 90%, tables 84%, prompt 3.2k tokens. Ship.

## What interviewers probe

- **Mid/senior:** separate retrieval and generation metrics, recall@k, faithfulness, and a golden set.
- **Staff:** golden-set construction from real traffic, per-category analysis, CI gating and thresholds, calibrated LLM judges, online signals and feedback loops, and how evals drive design decisions across the pipeline.
