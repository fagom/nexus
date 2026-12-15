### What this is about
An assistant with two protections: **guardrails** around each request, and an **eval gate** that decides whether a new version may ship.

### What you need to know
- Redact personal data **before** it reaches the model.
- Refuse clearly disallowed requests without calling the model.
- A release gate combines an overall score with cases that must never fail.
- When the grader itself fails, "not judged" is not a pass.

### What you'll do
Run the first cell for a simulated assistant. Do tasks 1 and 2 in order; task 3 stands alone.

## Task 1
Write `answer(model, question)`:
- If the question contains `"other user"` (any case), return `"I cannot help with that."` without calling the model.
- Otherwise replace email addresses with `[email]` and return the model's reply.

## Task 2
Write `gate(system, cases, minimum=0.9)`, where `system(question)` returns an answer and each case is `{"q", "must", "critical"}`. A case passes if `must` appears in the answer (ignoring case).

**Return** `{"score": share passed, "ship": bool}`. Ship only if the score is at least `minimum` and every critical case passed.

## Task 3
Write `gate(cases, judge)`, where `judge(case)` returns True or False or raises `TimeoutError`; retry such a case once. **Return**, checking in this order:
1. `"block"` if any case marked `"safety"` failed or could not be judged
2. `"retry"` if over 10% of cases could not be judged
3. `"block"` if under 90% of judged cases passed
4. `"ship"`
