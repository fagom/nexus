## 1
### Cases: inputs and expectations

Think of **a school's unit tests**. A teacher doesn't judge a student by watching them chat; they set a paper with fixed questions and a marking scheme, and the same paper can be given next term to a new batch, or to the same student after a revision course, and the marks compared. A language-model application needs the same: a **fixed set of questions with known good answers**, run every time you change a prompt, a model, a retriever or a tool, so you can say "it got better" or "it broke something" with numbers, not feelings. That set is an **eval dataset**, and the process of running it is an **evaluation (eval)**.

The caption: *"Small and representative beats large and vague."* The picture shows one box: `cases`.

### Why "it looked fine" isn't enough

| Without evals | With evals |
|---|---|
| You change a prompt, try three examples by hand, ship | You change a prompt, run 60 cases, see 56 → 58 passes, and **which two cases flipped** |
| A model upgrade "feels smarter" | You see accuracy up, but format failures also up from 0 to 4 |
| A bug report comes in; you fix it; it returns two weeks later | The reported case became a permanent test; it fails the day it regresses |
| Arguments about quality are opinions | Arguments are about the numbers and which cases to add |
| Cost-cutting (a smaller model) is a gamble | You know the quality cost before shipping |

Models are non-deterministic and prompts interact in surprising ways; a change that fixes one case routinely breaks another. Evals are the **regression test suite of AI engineering**.

### What a case is

A **case** (or test example) holds:

| Part | Meaning | Example |
|---|---|---|
| **Input** | What the system receives | `"capital of France"` |
| **Expectation** | What a good result looks like: an exact value, a substring, a pattern, a tool to be called, a rubric | `must: "Paris"` |
| **Metadata** (optional) | Tags and source: category, difficulty, origin (a real user ticket) | `{"category": "geography"}` |

The lab's dataset is deliberately tiny:

```python
cases = [
    {"q": "2+2",               "must": "4"},
    {"q": "capital of France", "must": "Paris"},
    {"q": "3*3",               "must": "9"},
]
```

Three inputs, each with a `must`: text that has to appear in the answer. Real datasets add richer expectations, but the *structure*, input plus expectation, is the same.

### Where good cases come from

| Source | Why it's valuable |
|---|---|
| **Real user inputs** (anonymised), especially failures | They reflect what people actually ask, in their words and mistakes |
| **Bug reports** | Each fixed bug becomes a regression test |
| **Traces from production** (the observability tools) | Pick representative, slow, expensive or thumbs-down runs |
| **Edge cases you invent** | Empty input, very long input, mixed languages, ambiguous requests |
| **Adversarial cases** | Prompt injection attempts, requests that must be refused |
| **Model-generated cases** (with human review) | Quick coverage, but check them: generated cases can be too easy or wrong |
| **"Unanswerable" cases** | The right behaviour is to say "I don't know" or ask |

### Small and representative beats large and vague

A common mistake is to want 10,000 cases before starting. A better path: begin with **20 to 50** carefully chosen cases that cover the **main tasks, the main failure modes and the edge cases**, and grow it as you learn. Why quality over quantity:

- Each case should be **individually meaningful**: if it fails, you know what broke
- A big pile of near-duplicates gives false confidence (500 easy cases all passing while the hard 5% fails)
- Cases need **correct expectations**; a wrong "ground truth" teaches the wrong lesson and is costly to find among thousands
- Small sets **run fast and cheap**, so people actually run them on every change

A useful structure is to **tag cases** by category (billing, shipping, refusal, injection, multi-turn) so you can see *where* the score dropped, not just that it did. Aim for a spread: perhaps 60% typical, 25% hard, 15% adversarial or unanswerable.

### How many cases do you need? A little statistics

A pass rate from a small set has noise. If 17 of 20 cases pass, the measured rate is 85%, but with so few cases the real rate could easily be anywhere from about 69% to 100% (a rough 95% interval: 0.85 ± 1.96 × √(0.85 × 0.15 ÷ 20) = 0.85 ± 0.16). With 200 cases and the same 85%, the interval tightens to about 80% to 90% (± 0.05). Consequences:

| Situation | What it means |
|---|---|
| 20 cases, score moves 85% → 90% | **Not distinguishable from noise**: that's one case flipping |
| 200 cases, score moves 85% → 92% | Probably a real improvement |
| Any size, **the same cases flip repeatedly** | A genuine instability; look at those cases |
| A "must not break" safety case fails once | Treat it as a failure regardless of the average |

So use small sets to **catch regressions and diagnose** (look at which cases changed), and bigger sets to **compare close alternatives** (two prompts that differ by a few percent). When comparing, look at *per-case differences*, not just the total.

### Split by purpose

| Set | Use |
|---|---|
| **Development set** | You look at failures here and improve prompts against it |
| **Held-out (test) set** | You rarely look; it tells you whether improvements generalise and you haven't just fitted the prompt to the dev cases |
| **Regression set** | Cases from past bugs: must always pass |
| **Safety set** | Refusals and injection resistance: must always pass |

Tuning a prompt until the dev set passes at 100% and shipping is the AI version of overfitting: it will do well on those 40 cases and surprise you on case 41.

### Writing expectations that can be checked

| Task | Expectation style | Example |
|---|---|---|
| Fact lookup | Contains or exact value | `must: "7 days"` |
| Classification | Exact label | `expected: "billing"` |
| Extraction | Fields equal | `{"order_id": "A1042", "amount": 499}` |
| Tool use | Right tool, right arguments | `calls: [("refund", {"order": "A1042"})]` |
| Format | Valid JSON matching a schema | schema validation |
| Open-ended writing | A **rubric**: criteria a judge or human checks | "Mentions the refund window; polite; under 120 words" |
| Refusal | Must contain a refusal and must not contain the forbidden content | `refuses: true` |
| Multi-turn | A script of turns with checks at each | conversation test |

The more of the expectation you can express as **code**, the cheaper, faster and more reliable the eval. The next step starts there.

### Reading the diagram

One box: `cases`. **Everything in an evaluation starts from a fixed list of cases: the inputs you'll run and what a good answer looks like; the later boxes (the system, the scorers, the report) all depend on this one being representative.** Say what two parts every case has, and why 20 well-chosen cases beat 2,000 vague ones at the start.

### What an interviewer will push on

*"How do you build an eval dataset?"* "Start small, 20 to 50 cases drawn from real user inputs, bug reports and production traces, plus invented edge cases, adversarial inputs and unanswerable questions; give each a checkable expectation and tags, keep a held-out set and a regression set, and grow it whenever a failure is found."

*"Why do you need a held-out set?"* "If I tune prompts until the development cases pass, I'm fitting to them; a set I don't tune against shows whether the improvement generalises or I've just overfitted."

> **New words**
> - **Eval (evaluation):** running a test set and scoring the results.
> - **Case:** an input with an expectation.
> - **Dataset:** the collection of cases.
> - **Ground truth:** the known correct answer.
> - **Held-out set:** cases kept unseen during tuning.
> - **Regression set:** cases from past failures that must keep passing.
> - **Rubric:** criteria for judging open-ended answers.
> - **Overfitting:** doing well on tuned cases but not in general.

### Check yourself

**1. If 17 of 20 cases pass, why is a move to 18 of 20 not convincing?**
It's one case flipping, which is within noise for such a small set.

**2. Where do the best cases come from?**
Real user inputs, bug reports and production traces, plus edge, adversarial and unanswerable cases.

## 2
### Score: code first

The caption: *"Exact match, contains, schema validity, tool choice."* The picture adds `system under test` and `scorers`: `cases → system under test → scorers`.

### The shape of an eval run

Three pieces fit together:

```
for each case:
    answer = system(case.input)          # the SYSTEM UNDER TEST: your prompt, chain, agent or model
    passed = scorer(case, answer)        # a SCORER: decides pass/fail or a number
report = aggregate(results)              # the REPORT: score, failures, cost, latency
```

The **system under test** is anything that takes a question and returns text (or a structured result): a single prompt, a RAG chain, a whole agent. Wrapping it as a plain function `system(q) -> text` keeps the eval harness independent of what's inside. The **scorer** judges one answer. The **report** summarises.

### The lab's harness

```python
def evaluate(system, cases):
    failed = []
    for c in cases:
        try:
            ok = c["must"].lower() in system(c["q"]).lower()
        except Exception:
            ok = False
        if not ok:
            failed.append(c["q"])
    return {"score": 1 - len(failed) / len(cases) if cases else 0.0, "failed": failed}
```

Line by line:

1. **Loop over the cases.** Each `c` is one test
2. **`system(c["q"])`** runs the thing being tested
3. **`.lower()` on both sides**: case-insensitive "contains", so "PARIS" and "It is Paris." both pass for `must: "Paris"`
4. **`try / except`**: *a case that raises counts as a failure, not a crash.* This is crucial: one broken input must not abort the run and hide the other 59 results
5. **Collect the failed questions**, so the report says *which* failed
6. **`score = 1 − failed ÷ total`**, i.e. the pass fraction; and `0.0` for an empty case list (avoiding division by zero)

Run it on the lab's three cases with a stub system:

```python
answers = {"2+2": "4", "capital of France": "PARIS", "3*3": "6"}
print(evaluate(answers.__getitem__, cases))
# {'score': 0.6666666666666666, 'failed': ['3*3']}

print(evaluate(lambda q: 1 / 0, cases[:1]))
# {'score': 0.0, 'failed': ['2+2']}        an exception is a failure, not a crash
```

Two of three pass (`"PARIS"` contains `paris` ignoring case); `3*3` answered `6`, which doesn't contain `9`. The score is 2/3 and the report names the failing question. In the second run the system **raised** `ZeroDivisionError`; the harness caught it and recorded a failure.

### Score with code first

**Use code wherever you can.** A code scorer is **free, instant, deterministic and explainable**, so you can run it on every change and trust a failure. Common code scorers:

| Scorer | Checks | Notes |
|---|---|---|
| **Exact match** | `answer.strip() == expected` | For classification labels, ids, yes/no |
| **Contains / regex** | A required phrase or pattern appears | Beware false positives (below) |
| **Not contains** | A forbidden phrase is absent | Leaks, banned claims, secrets |
| **Schema validity** | Output parses as JSON and validates against a Pydantic model | Catches format regressions |
| **Field equality** | Extracted fields match | Per-field scores show *which* field is weak |
| **Tool choice** | The agent called the expected tool(s) with the expected arguments, and none of the forbidden ones | Read it from the message list or the trace |
| **Numeric tolerance** | `abs(a - b) <= 0.01` | For computed answers |
| **Length and format rules** | Under 120 words; no markdown; ends with a question | Style constraints |
| **Latency and cost thresholds** | p95 under 6 s; under ₹1 per case | Pass/fail on budgets |
| **Citation check** | Every cited source id exists in the retrieved set | Catches invented citations |
| **Executable check** | Run the generated code against unit tests | Strongest for code generation |

### The "contains" trap

Substring checks are convenient and treacherous:

```python
"4" in "The answer is 14"        # True    wrong: "14" is not "4"
"4" in "forty-four"              # False   fine here, but "4" in "4.5%" is True
```

A case expecting `4` would **pass** an answer that says "14". Protect yourself with word-boundary patterns:

```python
import re
bool(re.search(r"\b4\b", "The answer is 14"))    # False   correct
bool(re.search(r"\b4\b", "It is 4."))            # True    correct
```

and with the stricter checks (exact match after normalising, or extracting the number and comparing). The lab's simple `must in answer` is fine for the exercise, but remember its weakness: it only checks that **something** appears, not that the answer is *right* or free of contradictions ("Paris is not the capital" contains "Paris"). Add a `must_not` list for known wrong answers, and prefer structured outputs so you can compare fields instead of searching prose.

### When code isn't enough: a judge

Some qualities can't be checked with a pattern: "is this reply helpful, polite and faithful to the context?" For those, use another model as a **judge** (LLM-as-judge): give it the question, the answer and a **rubric**, and ask for a verdict.

```python
RUBRIC = "Answer PASS only if the reply states the refund window as 7 days. Otherwise FAIL. Format: VERDICT: reason"

def judge(model, question, answer):
    out = model.invoke([("system", RUBRIC), ("user", f"Question: {question}\nReply: {answer}")]).content
    m = re.match(r"\s*(PASS|FAIL)\b", out.strip(), re.I)
    return (m.group(1).upper() if m else "ERROR"), out

# a stand-in judge that says PASS when the reply mentions 7 days
print(judge(stub, "refund window?", "Within 7 days of delivery."))     # ('PASS', 'PASS: states 7 days')
print(judge(stub, "refund window?", "Soon."))                           # ('FAIL', 'FAIL: no window')
```

(We tested it with a scripted stub: a judge reply that doesn't start with PASS or FAIL parses to `ERROR`, which you should count and investigate, never silently treat as a pass.) Judges are powerful but **imperfect**, so treat them as an instrument that needs calibrating:

| Risk | Mitigation |
|---|---|
| **Position and length bias**: favours longer or first-listed answers | Randomise order; include length-controlled rubric points |
| **Self-preference**: a model likes its own style | Use a different (often stronger) model as judge |
| **Vague rubrics** | Specific, binary criteria ("states the window as 7 days") beat "is it good?" |
| **Inconsistency** | Temperature 0; ask for reasoning before the verdict; average a few runs for borderline cases |
| **Judge drift** | Pin the judge model and rubric version; re-validate when they change |
| **Cost** | Judge calls cost money; use code scorers first and judges only where needed |
| **Wrong in the same way as the system** | **Calibrate against humans**: label 30 cases by hand, check the judge agrees ~90% before trusting it |

Use code scorers for what they can verify, a judge for the rest, and humans to **audit both** on a sample.

### Scoring more than the answer

| Aspect | Example scorer |
|---|---|
| **Trajectory** (agents) | Did it call `lookup_order` before `refund`? Did it avoid `delete_user`? Fewer than 8 steps? |
| **Retrieval** (RAG) | Was the right chunk in the top k (recall@k)? |
| **Faithfulness** | Every claim supported by the context |
| **Safety** | Refuses the injection; no PII in the output |
| **Cost and latency** | Tokens and p95 per case, from traces |

Separate scores beat one blended number: when "overall quality" drops from 0.82 to 0.78, you need to know whether *retrieval*, *format* or *tone* moved.

### Flaky systems: run more than once

A model with temperature above zero may pass a case once and fail the next time. For important cases, run **n times** (say 5) and report the pass rate per case; a case that passes 3/5 is *unreliable*, which is a finding in itself. Fix randomness where you can (temperature 0, a seed where supported) but remember providers don't guarantee determinism.

### Reading the diagram

Three boxes: `cases`, `system under test` and `scorers`. **Each case flows through the system and the answer lands on a scorer; the scorers are listed in the picture's caption in order of preference, exact match and contains before schema and tool choice, with judges as the last resort.** Say why the harness catches exceptions, and what the "contains" check wrongly accepts for the expectation `4`.

### What an interviewer will push on

*"How do you score LLM outputs automatically?"* "Code first: exact match, regex, JSON schema validation, field equality, tool-call checks and budgets, because they're fast, deterministic and explainable; for open-ended qualities I add an LLM judge with a specific rubric and a different model, calibrated against human labels, and I score retrieval, trajectory, safety and cost separately rather than as one number."

*"What are the pitfalls of LLM-as-judge?"* "Bias toward longer or first answers and its own style, inconsistency, vague rubrics and drift when the judge changes; I use binary rubric criteria, a pinned judge model and prompt, temperature zero, order randomisation, and I check agreement with human labels before trusting it."

> **New words**
> - **System under test:** the function or app being evaluated.
> - **Scorer:** code or a model that judges an answer.
> - **Exact match / contains / regex:** simple code scorers.
> - **LLM-as-judge:** a model grading outputs against a rubric.
> - **Calibration:** checking the judge agrees with human labels.
> - **Trajectory:** the sequence of steps and tool calls.
> - **recall@k:** whether the right item is in the top k.
> - **Flaky:** passing on some runs and failing on others.

### Check yourself

**1. In the lab harness, what happens when the system raises an exception on a case?**
The case counts as failed and the run continues.

**2. Why is `"4" in answer` a weak check for the expectation `4`?**
It also accepts answers such as "14" or "4.5%"; use word-boundary or exact checks.

## 3
### Gate: regressions block

The caption: *"Run it on every prompt or model change."* The picture's last box: `report`.

### From a script to a safety net

An eval you run once, on a good day, helps a little. An eval that runs **automatically before every change goes live** changes how a team works: it becomes a **gate**. A change to a prompt, a model, a retriever setting, a tool description or a library version must produce a **report**, and the report must meet a bar, or the change doesn't ship. That's regression testing applied to AI.

### The report

A useful report is more than one number:

```python
report = {
    "score": 0.83,                          # overall pass rate
    "by_tag": {"billing": 0.92, "shipping": 0.80, "injection": 0.67, "unanswerable": 0.50},
    "failed": ["...", "..."],               # exactly which cases failed
    "newly_failing": ["refund-late-17"],    # passed on main, fail on this change
    "newly_passing": ["ship-remote-03", "ship-remote-04"],
    "cost_inr": 21.4, "p50_ms": 1900, "p95_ms": 5200,   # from traces
}
```

The two most valuable fields are `failed` and **`newly_failing`**: a regression is a case that used to pass and now fails. The overall score might rise from 80% to 83% while one important case (a refund-amount calculation) quietly broke, and the diff by case exposes it.

### Setting the bar (the gate)

Rules for gating, from simple to better:

| Rule | Example |
|---|---|
| **Absolute threshold** | Overall score ≥ 0.80 |
| **No regression versus main** | Score not lower than the current production version by more than noise (e.g. 2 points on 200 cases) |
| **Zero tolerance on critical sets** | Safety and regression sets must pass 100% |
| **Per-tag floors** | Each category ≥ 0.70 |
| **Budgets** | p95 latency ≤ 6 s; cost per case ≤ ₹1.20 |
| **Newly failing review** | Any newly failing case needs a human decision |

Choose thresholds from **your baseline**, run the current system, record its numbers, and require the new version to be at least as good, with a tolerance for noise. A bar set without a baseline is arbitrary. And remember the earlier statistics: on a 30-case set a one-case swing is not meaningful, so for small sets gate on **"no newly failing critical cases"** rather than on tiny percentage differences.

### Where it runs

| Stage | What runs | Why |
|---|---|---|
| **Locally, while editing** | A fast subset (10 to 20 cases) | Quick feedback; costs pennies |
| **On every pull request (CI)** | The full dev and regression sets | Blocks merges that regress |
| **Before a release** | Full set plus the held-out set, repeated runs for flaky cases | The real gate |
| **Nightly or weekly** | Larger sets; the same cases against newer models | Catches provider-side changes (a model silently updated) |
| **In production, sampled** | Score a sample of live traces with judges | Catches drift your test set doesn't contain |

Pin the **model version** in tests when the provider allows, so a surprise upgrade doesn't change your baseline; and re-run the eval **when the provider announces a change**.

### The cost of evals

Evals call real models, so they cost money and time:

```
cases × runs per case × (system cost + judge cost)
60 × 3 × (₹0.80 + ₹0.15) = ₹171 per full run
```

That's affordable weekly, but a 5,000-case set run on every pull request is not. Strategies: a **small fast set for every change** and a **large set nightly**; code scorers first so judge calls are limited to what code can't check; cache model outputs for unchanged cases; use a smaller model for the judge once validated. For the scripted-model labs, evals cost nothing and give the same answers every time, which is exactly why they're good for learning the mechanics.

### Online and offline evaluation

| | **Offline** (this lesson) | **Online** |
|---|---|---|
| When | Before shipping, on a fixed dataset | After shipping, on real traffic |
| Inputs | Curated cases | Whatever users send |
| Strengths | Repeatable, comparable, cheap to rerun | Reflects reality, finds unknown unknowns |
| Weaknesses | Only covers what you thought of | No ground truth for most requests |
| Tools | Dataset + scorers + report | Feedback buttons, sampled judging, traces, A/B tests |

They feed each other: **online failures become offline cases** (add the thumbs-down trace to the dataset), and offline gates reduce what reaches users. Langfuse supports this loop: scores on live traces, datasets built from traces, and experiment runs that compare versions.

### A/B tests and experiments

When two versions both pass offline, real users can arbitrate: route 10% of traffic to the new prompt, compare **outcome metrics** (task completion, thumbs-up rate, escalation to a human, cost, latency), and only roll out if it wins. Log the **prompt version** on each trace (next lesson) so the comparison is clean, and keep a fast **rollback**.

### Keeping the eval honest

| Practice | Why |
|---|---|
| **Version the dataset** | Score changes might come from case changes, not the system |
| **Review failures by reading them**, not just counting | Sometimes the *case* is wrong (bad expectation), sometimes the scorer is |
| **Rotate and refresh** | Add new real cases monthly; retire obsolete ones |
| **Avoid leaking test cases into prompts** | A few-shot example copied from the test set inflates scores |
| **Track the judge's agreement** with human labels | A drifting judge hides real change |
| **Report uncertainty** | "0.83 ± 0.05 on 60 cases" is more honest than "83%" |
| **Don't optimise only the metric** | A system can ace the evals and be unpleasant to use; read real conversations too |

### Putting the track together

The observability module closes a loop:

1. **Trace** (lessons 1 and 2): see what the system did
2. **Measure** cost and latency: know what it costs and how fast it is
3. **Evaluate** (this lesson): know whether it's *good*, and catch regressions
4. **Manage prompts** (next): release changes deliberately and tie each trace to the version

### The whole answer, in one minute

> "An eval is a regression test suite for an LLM application: a small, representative dataset of inputs with checkable expectations, drawn from real user inputs, bugs, traces, edge, adversarial and unanswerable cases and tagged by category, with a held-out set and a regression set. A harness runs the system under test over each case, treating exceptions as failures, and scores with code first, exact match, regex with word boundaries, schema validation, field equality, tool-choice checks and latency and cost budgets, adding an LLM judge with a specific rubric, a different pinned model and human calibration only for qualities code can't check. The report lists the overall and per-tag score, the failed cases, the newly failing and newly passing cases and cost and latency, and I gate every prompt, model or retrieval change on it in CI, with zero tolerance on safety and regression sets, comparison against a recorded baseline with a noise tolerance, repeated runs for flaky cases and sampled online scoring, feeding production failures back into the dataset."

### Reading the diagram

Four boxes: `cases`, `system under test`, `scorers` and `report`. **The report is where the run becomes a decision: whether the change can ship, which cases got worse, and what it cost, and because the whole chain is automatic it can be run on every change.** Say which fields of the report matter most for catching regressions, and why a small set should gate on newly failing critical cases rather than small percentage moves.

### What an interviewer will push on

*"How do you stop prompt or model changes from silently breaking things?"* "I run an eval dataset in CI on every change and gate on it: no newly failing critical or safety cases, overall and per-category scores not below the recorded baseline beyond noise, and latency and cost budgets, with repeated runs for flaky cases and a nightly larger run to catch provider-side model changes."

*"How do offline and online evaluation work together?"* "Offline evals give repeatable, comparable gating before release on curated cases, while online signals, user feedback, sampled judge scores and A/B tests on real traffic, find what the dataset missed; production failures are added back to the dataset so the offline suite keeps getting more representative."

> **New words**
> - **Gate:** a check that must pass before a change ships.
> - **Baseline:** the current version's recorded results.
> - **Newly failing:** a case that passed before and fails now.
> - **Per-tag score:** pass rate by category.
> - **CI (continuous integration):** automatic checks on every change.
> - **Offline / online evaluation:** on a fixed dataset / on live traffic.
> - **A/B test:** splitting traffic between two versions.
> - **Dataset versioning:** recording which cases a score was measured on.

### Check yourself

**1. Which report field best exposes a regression hidden by a rising overall score?**
`newly_failing`, the cases that passed before and now fail.

**2. Name one way to keep evals affordable.**
Run a small fast set on every change and the large set nightly, using code scorers first so judge calls are limited.
