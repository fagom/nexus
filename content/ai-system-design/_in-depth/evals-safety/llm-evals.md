## Why evals come first

LLM applications fail in ways traditional tests don't catch: outputs are open-ended, behaviour shifts with every prompt edit or model upgrade, and a change that fixes one case quietly breaks five others. Without evaluation you're shipping on vibes — a few hand-tried examples that looked good.

An **eval** is a repeatable measurement of how well your system does on examples that represent real use. Teams that build reliable AI products treat evals the way good engineering teams treat tests: written early, run on every change, and grown with every bug found. **Build the eval before (or alongside) the feature.**

## What to evaluate

Define success for **your** application in concrete terms:

- **Task correctness**: right answer, right classification, extracted fields match, code passes tests.
- **Instruction and format adherence**: valid JSON, length limits, required sections, tone.
- **Groundedness**: claims supported by provided sources (for RAG).
- **Safety and policy**: refusals where required, no harmful content, no PII leakage, resistance to injection.
- **User experience**: helpfulness, concision, asking clarifying questions when appropriate.
- **Operational**: latency, cost per request, tool calls per task.

## Datasets

- **Golden set**: inputs with expected outputs or grading criteria, drawn from real usage (logs, support tickets, user research) and covering important categories and edge cases. Start with 50–200 carefully chosen examples; quality and coverage beat size.
- **Regression set**: every production failure that gets fixed becomes a test case.
- **Adversarial / red-team set**: jailbreaks, injections, tricky inputs.
- **Synthetic expansion**: an LLM can generate variations to cover rare categories — review samples to keep them realistic.
- Tag every example with **categories** so results can be sliced.

## Graders

From most to least reliable — use the most reliable option that measures what you care about:

1. **Code-based**: exact match, regex, JSON schema validation, unit tests for generated code, numeric tolerance, string containment of required facts. Cheap, deterministic, objective.
2. **Model-based (LLM-as-a-judge)**: a model scores outputs against a rubric or compares two outputs. Handles open-ended quality at scale, but must be **calibrated** against human judgements (next lesson).
3. **Human review**: the gold standard for subtle quality, needed to build and calibrate the other two; expensive and slow, so sample.

Prefer **specific, decomposed criteria** ("mentions the refund window", "does not promise a delivery date") over a single vague "quality 1–10".

## The eval loop in development

1. Make a change (prompt, model, retrieval setting, tool).
2. Run the suite — ideally in CI, and in minutes.
3. Compare with the baseline: aggregate scores, **per-category** scores, and the specific examples that flipped from pass to fail.
4. Read the failures. Fix, or accept consciously.
5. Gate releases on thresholds for critical metrics.

Track **variance**: LLM outputs are stochastic; run important evals multiple times or at temperature 0 where appropriate, and don't over-interpret small differences on small sets.

## Online measurement

Offline evals approximate reality; production tells the truth.

- **Explicit feedback** (ratings) and **implicit signals**: edits to generated text, retries, abandonment, escalation to humans, task completion, conversion.
- **Sampled grading** of live traffic by LLM judges and humans, especially for new categories of requests.
- **A/B tests** for significant changes, on product metrics.
- **Monitoring** for drift in input types, refusal rates, latency and cost (see the guardrails and monitoring lesson).

## Worked example: an email-drafting assistant

- Golden set: 300 real (anonymised) requests across 8 categories (replies, follow-ups, apologies, scheduling…), each with criteria: required facts, prohibited content, tone, length.
- Graders: code checks for length, placeholder leakage (`[NAME]`), and required facts via string/semantic match; an LLM judge for tone and helpfulness with a 4-point rubric, calibrated to 87% agreement with two human raters.
- A prompt change to make emails "warmer" raised the tone score from 3.1 to 3.5 but dropped required-fact coverage in scheduling emails from 96% to 88%. Diagnosis: the model padded emails and dropped specifics. Fixed with an instruction and two examples; re-run passed all thresholds; shipped behind an A/B test where edit distance before sending fell 12%.

## What interviewers probe

- **Senior:** golden sets, code-based vs LLM vs human grading, running evals on each change.
- **Staff:** eval strategy as a product-development discipline — dataset curation from production, decomposed criteria, calibration, CI gating with thresholds, variance and statistical care, linking offline evals to online metrics, and ownership of eval infrastructure.
