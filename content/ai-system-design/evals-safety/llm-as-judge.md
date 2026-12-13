## Why use a model as a grader

Many qualities of LLM output — helpfulness, tone, faithfulness to sources, whether an answer addresses the question — can't be checked with code. Human review is the gold standard, but it's slow and expensive; you can't human-grade 2,000 examples on every prompt change. **LLM-as-a-judge** uses a capable model to grade outputs against explicit criteria, giving fast, cheap, scalable evaluation that correlates reasonably well with human judgement **when designed and calibrated carefully**.

## Judge formats

- **Pointwise scoring**: grade one output against a rubric — e.g. a 1–4 scale, or pass/fail per criterion. Simple; works for absolute quality bars and monitoring.
- **Pairwise comparison**: show two outputs (A and B) for the same input and ask which is better, or tie. More reliable for detecting small differences between two system versions; the basis of many leaderboards.
- **Reference-guided**: give the judge a reference answer or required facts and ask whether the output matches or contains them. More objective; good for correctness.
- **Claim-level checking**: split an answer into atomic claims and verify each against sources — the standard way to measure faithfulness/groundedness.

## Writing good judge prompts

- **Decompose criteria**. Instead of "rate quality 1–10", ask specific questions: "Does the answer state the refund window? (yes/no)", "Does it promise anything the policy doesn't allow? (yes/no)". Binary or low-cardinality scales are more consistent than 1–10.
- **Define each score level** with descriptions and examples.
- **Ask for reasoning before the verdict** (a brief justification, then the score) — it usually improves accuracy and makes disagreements debuggable.
- **Give the judge the context it needs**: the user's question, the retrieved documents, the policy, the reference answer.
- **Structured output**: return JSON with fields for each criterion so results aggregate cleanly.

## Known biases

LLM judges have systematic biases you must control for:

- **Position bias**: in pairwise comparisons, preference for the first (or second) option. Fix: evaluate both orders and only count consistent wins (or average).
- **Verbosity bias**: longer answers are rated better even when not more helpful. Fix: instruct against it, control for length, include length-penalising criteria.
- **Self-preference**: models may favour outputs from their own model family. Fix: use a judge from a different provider or a panel of judges.
- **Leniency and format sensitivity**: judges can be swayed by confident tone, markdown formatting or keywords. Fix: specific criteria; adversarial test cases.
- **Limited expertise**: a judge can't reliably grade what it can't do itself (hard maths, specialised medicine). Fix: reference answers, verifiers, or human experts for those slices.

## Calibrate against humans

A judge is a measuring instrument — check it before trusting it:

1. Have humans (ideally 2+ per example) label a sample of 100–300 outputs using the same rubric.
2. Measure **agreement** between judge and humans (accuracy, Cohen's kappa) — and between humans themselves (the realistic ceiling).
3. Inspect disagreements; refine the rubric and prompt; re-measure.
4. Re-calibrate when you change the judge model, the rubric or the type of outputs being judged.

Also run **meta-evals**: known-good and known-bad outputs that the judge must classify correctly.

## Cost and operations

- Judging can cost as much as generating. Use a smaller judge for simple binary checks and a strong one for nuanced grading; cache judgements for unchanged outputs.
- Version judge prompts and models like code; a judge change can shift every score.
- For online monitoring, judge a **sample** of production traffic, not all of it.

## Worked example: comparing two RAG prompts

- 500 questions; system A (current) and B (new prompt) generate answers.
- Pairwise judge (a model from a different family than the generator), each pair judged in both orders; a win counts only if consistent; otherwise a tie.
- Result: B wins 41%, A wins 22%, tie 37%. But B's answers are 35% longer — check verbosity bias: re-run with instructions to ignore length and a criterion "no unnecessary content": B wins 33%, A 25%, tie 42%.
- Human check on 150 pairs: humans prefer B 34%, A 24%, tie 42%; judge–human agreement 79% (human–human 82%). The judge is trustworthy for this comparison; ship B, and add a faithfulness claim-check to confirm B didn't add unsupported content (it didn't: 97% vs 96%).

## What interviewers probe

- **Senior:** pointwise vs pairwise vs reference-guided, rubric design, and known biases.
- **Staff:** calibration methodology and agreement metrics, bias controls (order swapping, cross-family judges, length control), cost management, versioning, and where judges are not trustworthy and humans or verifiers must take over.
