## What hallucination is

A **hallucination** is output that is fluent and confident but false or unsupported: an invented citation, a non-existent API function, a wrong date, a policy that doesn't exist, a summary that adds details absent from the source. Two useful types:

- **Factuality errors**: statements that are false about the world.
- **Faithfulness errors**: statements not supported by (or contradicting) the provided context — the main concern in RAG, summarisation and document Q&A.

## Why models do it

- A language model is trained to produce **plausible continuations**, not to check truth. When it lacks knowledge, the most plausible-looking continuation is often a made-up but well-formed answer.
- Training and evaluation have historically **rewarded guessing**: answering confidently scores better than saying "I don't know" on many benchmarks, so models learn to guess. (OpenAI researchers argued in 2025 that this incentive is a core cause of persistent hallucination.)
- **Knowledge gaps and staleness**: rare facts, recent events, private data.
- **Context problems**: the right information wasn't retrieved, was buried in a long context, or conflicted with other passages.
- **Pressure from the prompt**: instructions that demand an answer, or leading questions built on false premises.

Hallucination rates have dropped substantially with newer models and reasoning, but no current model eliminates it. Design for it.

## Design patterns that reduce it

**Ground answers in sources.** Provide relevant, authoritative context (RAG, tool results, database lookups) and instruct the model to answer **only from that context**. Retrieval quality is the first line of defence — many hallucinations are really retrieval failures.

**Let the model abstain.** Explicitly permit and encourage "I don't know based on the available information" — and reward it in your evals. Set a retrieval relevance threshold: if nothing relevant was found, don't ask the model to answer at all.

**Require citations.** Ask the model to cite the specific source passage for each claim, then **verify** citations: does the cited passage exist, and does it support the sentence? Unsupported sentences can be removed, flagged or regenerated. Citations also let users check answers themselves.

**Quote, then answer.** For long documents, have the model first extract relevant quotes, then answer using only those quotes.

**Use tools for facts and computation.** Don't ask a model to recall exchange rates, compute totals or know today's date; give it a calculator, a database query or an API.

**Verify after generation.**

- Claim-level checking against sources (an LLM or NLI model judges whether each claim is entailed).
- Self-consistency: sample several answers; disagreement signals low confidence.
- Code: run generated code and tests; check that referenced functions and files exist.
- Domain checks: validate IDs, dates, amounts against systems of record.

**Constrain outputs.** Structured outputs with enums and schemas prevent invented categories and fields.

**Reasoning and stronger models** help on multi-step problems, but don't replace grounding and verification.

## Product and UX choices

- Show **sources** next to answers and make them easy to open.
- Communicate uncertainty honestly; avoid UI that makes every answer look authoritative.
- For high-stakes domains (medical, legal, financial), keep a human in the loop and restrict the system to retrieval-grounded answers with citations.
- Collect feedback on wrong answers and feed them into evals.

## Measuring it

- **Faithfulness / groundedness rate**: share of claims supported by the context (claim-level judge, calibrated with humans).
- **Citation precision**: share of citations that actually support their sentence.
- **Correct abstention rate** on unanswerable questions — include them deliberately in the golden set.
- **Factual accuracy** on questions with known answers.

## Worked example: a benefits Q&A assistant

Baseline: 9% of answers contained at least one unsupported claim (judged on 400 questions, 60 of which are unanswerable from the documents); the assistant answered 70% of unanswerable questions anyway.

Changes:

1. Hybrid retrieval + reranking; if the top reranker score is below a threshold, respond with "I couldn't find this in the benefits documents" and suggest contacting HR.
2. Prompt: answer only from the provided excerpts; cite excerpt ids per sentence; say what's missing if the excerpts don't fully answer.
3. Post-check: an entailment judge verifies each cited sentence; unsupported sentences are removed, and if more than one is removed the answer is regenerated.

Result: unsupported-claim rate **9% → 1.8%**; correct abstention **30% → 85%**; answer rate on answerable questions dropped from 98% to 95% (some over-abstention, accepted for this domain); latency +600 ms for the check.

## What interviewers probe

- **Senior:** causes of hallucination, grounding with RAG, citations and abstention.
- **Staff:** layered mitigation (retrieval quality, thresholds, prompts, verification, tools, constrained outputs), measuring faithfulness and abstention, the precision–coverage trade-off of abstaining, UX for uncertainty, and domain-specific risk controls.
