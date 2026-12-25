## Guardrails: checks around the model

The model is one component in a pipeline. **Guardrails** are checks placed before and after it to enforce rules the model alone can't guarantee: safety policies, privacy, business rules, format, and scope. They turn "the model usually behaves" into "the system enforces behaviour, and records when it didn't".

## Input guardrails

Before the request reaches the model (or while it runs, in parallel, to save latency):

- **Policy classifiers**: detect disallowed requests (violence, self-harm, sexual content involving minors, weapons, harassment) with moderation models or APIs. Decide the action per category: block, answer with safe completion, route to resources, or escalate.
- **Jailbreak and injection detection** on user input and on retrieved or tool content.
- **PII detection and redaction**: find emails, phone numbers, card numbers, national IDs; redact or tokenise before sending to third-party models or logs, and restore afterwards if needed.
- **Scope / topic filters**: a banking assistant shouldn't write poetry or give medical advice; route off-topic requests politely.
- **Rate and abuse limits** per user, per key, per tenant.

## Output guardrails

After generation, before showing or acting:

- **Safety classifiers** on the output (models can produce unsafe text even from benign prompts).
- **Format and schema validation**: valid JSON, required fields, allowed values; retry or repair on failure.
- **Groundedness checks** for RAG (claims supported by sources), citation verification.
- **Business-rule checks**: no prices or promises outside policy, no competitor recommendations, no unapproved legal language.
- **PII/secret leakage**: scan outputs for credentials, internal hostnames, other customers' data.
- **Action policies for tools**: validate tool calls (allowed recipients, amounts under limits) and require confirmation where needed.

Tools range from simple regex and allow-lists, to small specialised classifiers (fast and cheap), to LLM-based policy checks (flexible, slower, costlier). Frameworks such as NeMo Guardrails, Guardrails AI, and open safety classifiers (e.g. Llama Guard–style models) package common patterns.

## Design trade-offs

- **Latency**: each check adds time. Run input checks in parallel with generation and cancel if they fail; use small fast models for checks; stream output while checking incrementally (with care — you may need to retract text).
- **False positives vs false negatives**: an over-eager filter frustrates legitimate users (refusing medical questions on a health site); a lax one lets harm through. Tune thresholds per category on labelled data, and measure both rates.
- **Fail open or closed**: if a guardrail service is down, do you block all traffic or let it through? Decide per risk level.
- **Transparency**: tell users when and (generally) why something was blocked; offer appeal or alternatives.

## Monitoring in production

LLM systems need monitoring beyond standard service metrics:

**Operational**: request volume, latency (TTFT, total), error rates, rate-limit hits, provider outages, tokens and **cost per request, feature and tenant** — cost anomalies are a common incident.

**Quality**: sampled LLM-judge scores (helpfulness, groundedness), user feedback rates, regeneration and edit rates, task-completion signals, escalation to humans.

**Safety**: guardrail trigger rates by category, blocked-request trends, jailbreak/injection attempts, flagged outputs, user reports.

**Drift**: shifts in input topics, languages, lengths; new request types that evals don't cover; changes after model-provider updates.

**Tracing**: store full traces (prompt version, model version, retrieved documents, tool calls, guardrail decisions, output) with appropriate privacy controls, so any bad answer can be reproduced and debugged.

Alert on sudden changes (refusal rate doubles, cost per request jumps, groundedness drops), review samples weekly, and feed findings into the eval suite.

## Worked example: a retail support assistant

- **Input**: moderation classifier (parallel, ~30 ms); PII redaction of card numbers before the LLM call; topic router sends non-retail questions to a polite refusal.
- **Output**: refund promises checked against policy rules (amount ≤ order total, within 30 days) — violations replaced with "I've passed this to an agent"; JSON schema validation for the order-action tool; groundedness check on policy answers.
- **Monitoring dashboard**: cost per conversation ($0.012 target), p95 latency (3.2 s), refusal rate (1.4%), policy-violation catches (0.3%), groundedness on a 2% judged sample (96%), CSAT from feedback.
- **Incident**: after a provider model update, refusal rate rose from 1.4% to 6% overnight — over-refusal on return questions mentioning "knife sets". The dashboard alerted; the team pinned the previous model version, adjusted the classifier threshold, added cases to the eval set and re-tested before upgrading.

## What interviewers probe

- **Senior:** input and output checks, PII handling, schema validation, and basic monitoring of cost and quality.
- **Staff:** a guardrail architecture balanced against latency, threshold tuning with false-positive/negative measurement, fail-open/closed decisions, tracing and privacy, quality and safety monitoring with alerting, and the operational loop from incidents to evals.
