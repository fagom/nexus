## 1
### A question with a trap in it

Read this once, and answer quickly.

> A chai stall sells a chai and a samosa for ₹110 together. The chai costs ₹100 more than the samosa. How much is the samosa?

If you said **₹10**, you are in large company, and you are wrong. If the samosa were ₹10, the chai would be ₹110 and the total ₹120. **The samosa is ₹5.**

You can get it right easily. **You just can't get it right instantly.** You need to write `x + (x + 100) = 110` on a mental scrap of paper first. This lesson is about models that do the same.

### How a standard model answers

Recall how generation works: the model produces one token, appends it to the text and produces the next. **Each token gets the same fixed amount of computation**: one pass through the layers. An easy token and a hard token get the same effort.

Now ask it the chai question and demand only a number. The very first token it emits has to be the answer. **It must solve the problem inside a single forward pass**, with no opportunity to write anything down.

```
prompt:  ...How much is the samosa? Answer with a number.

         ┌──────────────┐
         │  one pass    │──▶  "10"
         └──────────────┘
          everything has to
          happen in here
```

For *what is the capital of Kerala*, one pass is plenty. For a problem with three dependent steps, **it is often not enough, and the model outputs what the answer usually looks like.**

### The tokens are the scratch paper

Now change only the instruction. *Work it out step by step, then answer.*

```
Let the samosa cost x.
The chai costs x + 100.
Together: x + x + 100 = 110
So 2x = 10, and x = 5.
The samosa is ₹5.
```

**Correct.** And it is worth being precise about why, because it isn't that the model was told to try harder.

When the model writes `2x = 10`, **that text becomes part of its input for every token that follows.** By the time it has to produce `5`, it no longer has to solve the problem. It has to divide ten by two, with the equation sitting right there. **Writing intermediate steps converts one hard prediction into several easy ones.**

This was noticed in 2022 and named **chain-of-thought prompting.** A paper by Kojima and colleagues found that adding the single phrase *"Let's think step by step"* took one model's score on a set of arithmetic word problems **from about 18% to about 79%.**

### You know this from work

It is the difference between being asked, in a corridor, *"why is checkout slow for users in Guwahati?"* and being asked to open a document and work it through. **In the corridor you produce a plausible theory. In the document you notice, halfway down, that your theory doesn't explain why it started on Tuesday.**

### Where one pass is fine and where it isn't

Before we make models think more, it is worth being clear that most requests don't need it:

| Request | Steps that depend on each other | One pass |
|---|:---:|:---:|
| *What's the IFSC code format?* | None | **Fine** |
| *Make this email more polite* | None | **Fine** |
| *Is this review positive?* | One | **Fine** |
| *Which of these two loans costs less over 5 years, with these fees?* | Several | **Unreliable** |
| *Why does this test fail only on the last day of the month?* | Several | **Unreliable** |
| *Plan a migration of this table with no downtime* | Many, with constraints | **Poor** |

The useful predictor is in the middle column. **Difficulty for a model tracks how many steps have to be chained**, far more than how obscure the topic is.

### The baseline

This step's diagram gives the starting numbers for the rest of the lesson, for a typical request to a standard model:

```
standard model
  time      ~1.5 s
  output    ~600 tokens
  cost      roughly a fifth of a cent to a cent
```

Fast and cheap. The next step buys accuracy with both.

### Reading the diagram

Two boxes: a **request**, and a **standard model, ~1.5 s · 600 tokens.** Think of a feature you have built or used, and write down three requests it receives: one that this box handles perfectly, one it would get wrong and one you aren't sure about. **The rest of the lesson is about what to do with each of the three.**

### What an interviewer will push on

*"Why does asking a model to think step by step improve accuracy?"* Each token is produced with a fixed amount of computation, so a multi-step problem answered immediately has to be solved in one pass. Generating intermediate steps puts partial results into the context, so later tokens condition on them and each prediction becomes simpler. It helps most where steps depend on each other and little on lookups.

> **New words**
> - **Chain of thought:** intermediate reasoning written out by a model before its final answer.
> - **Forward pass:** one run of the network, producing the probabilities for one next token.

### Check yourself

**1. You prompt a model with "Answer only yes or no: is 7 × 13 + 4 greater than 96?" and it is often wrong. What is the simplest fix?**
Let it compute before answering, or give it a calculator. Forcing the first token to be the answer leaves it no room to work.

**2. Would chain of thought help much with "translate 'thank you' into Tamil"?**
No. There are no dependent steps to work through. It would add tokens and latency.

## 2
### Training the habit in

*Let's think step by step* works, and it has the weakness of any prompt. The model writes out steps because it was asked to, in the style of a textbook solution. **It proceeds confidently from step 1 to step 5, and if step 2 was wrong, it rarely notices.**

A **reasoning model** is one that has been trained so that useful thinking is its own habit, including the part that matters most: **noticing that it has gone wrong.**

### What that looks like

Give one a real problem.

> Our nightly billing job took 12 minutes last month and takes 95 minutes now. Rows grew from 2 million to 6 million. Nothing was deployed. Where would you look?

The reply has two parts. First, the **thinking**, which is long and a bit untidy. An abridged version:

```
Rows grew 3×, time grew about 8×. If the job were
linear it'd be ~36 minutes. So something is worse
than linear.

Candidate: a nested loop, O(n²). But that would
predict 9× → 108 min. That's close to 95...

Wait. They said nothing was deployed. So the code
was already O(n²) last month and it just didn't
matter. Or the code is fine and the query plan
changed. Postgres could have switched from an index
scan when the table crossed some size.

How to tell these apart? If it's the plan, the jump
would be sudden, on one date. If it's O(n²), the
runtime would have crept up week by week. I should
ask for that before recommending anything.
```

Then the **answer**, which is short: *Check whether the slowdown was gradual or sudden. Gradual points to a superlinear step in the job, sudden points to a changed query plan. Here is how to check each.*

### Look at what happened in there

Four moves, none of which a standard model reliably makes:

1. **It quantified first.** 3× the rows, 8× the time, so not linear
2. **It tested a hypothesis against the numbers.** O(n²) predicts 108, which is close
3. **It backtracked.** *Wait. Nothing was deployed.* A second explanation appeared
4. **It worked out what evidence would distinguish the two**, before answering

These behaviours come from the training described in the post-training lesson: reinforcement learning on problems whose answers can be checked. **Attempts that verified themselves and recovered from mistakes got the right answer more often, so those habits were reinforced.**

### How you use one

From an application's point of view, it is the same API with a setting for how much it may think. The exact parameter varies by provider. In the Claude API, it looks roughly like this:

```python
resp = client.messages.create(
    model=MODEL,
    max_tokens=16_000,
    thinking={"type": "adaptive"},      # it decides how much
    output_config={"effort": "high"},   # you set how hard
    messages=[{"role": "user", "content": problem}],
)

print(resp.usage.output_tokens)   # thinking is counted here
```

Other providers have a `reasoning_effort` with low, medium and high, or a budget of thinking tokens. **The idea is the same everywhere: a dial for effort.**

### Three things that change for you

**1. Thinking tokens are billed, as output.** Output is the expensive side, and there can be a lot of it:

```
                      standard    reasoning
input                  2,000        2,000     tokens
thinking                   0        8,000
answer                   600          600
billed output            600        8,600
cost at $15/M output   $0.009       $0.129     ~14×
```

**A 600-token answer can have an 8,600-token bill.** Providers often don't show you the raw thinking, or show a summary of it. You pay for it regardless.

**2. It is slow.** At 200 tokens a second, 8,000 tokens of thinking is **40 seconds before the answer starts.** Your UI needs something to show, your request timeout needs checking and your gateway's timeout does too.

**3. You prompt it differently.** With a standard model, you might script the procedure: *first do A, then B, then C.* **With a reasoning model, that often makes things worse**, because it can usually find a better procedure than yours. Give it the goal, the constraints and all the relevant facts, and describe what a good answer looks like.

```
weaker:    Think step by step. First list the indexes.
           Then check each query. Then...

stronger:  This job went from 12 to 95 minutes with no
           deploy. Attached: schema, query plans from
           both dates. Find the cause. I need something
           we can verify before changing production.
```

### Is the thinking what really happened?

One caution worth having. **The written reasoning is not a guaranteed account of how the model reached its answer.** Research that plants hints in prompts has found models using a hint and then writing reasoning that never mentions it.

So treat the thinking as **useful for debugging and not as an audit log.** If a decision needs a justification you can stand behind, such as declining a loan, that justification has to be produced and checked separately.

### Reading the diagram

The same **request** now has two possible handlers: the **standard model, ~1.5 s · 600 tokens**, and the **reasoning model, thinking 8k → answer.** Read the second box left to right: what is generated first, and what the user eventually sees. Then estimate its latency at 200 tokens a second. **You should get something that makes you not want to send every request there**, which is the next step.

### What an interviewer will push on

*"What is different about integrating a reasoning model into a product?"* It generates a long chain of thought before answering, billed as output tokens, so cost per request can rise by an order of magnitude and latency can go from about a second to tens of seconds. I'd set effort or token budgets, stream or show progress, check timeouts end to end and use it only for requests that need multi-step reasoning.

> **New words**
> - **Reasoning model:** a model trained to generate extended working, including checking and backtracking, before its final answer.
> - **Thinking tokens:** the tokens of that working. They are generated and billed like other output.
> - **Effort:** a setting that controls how much a model thinks and works on a request.

### Check yourself

**1. A request produces 6,000 thinking tokens and a 400-token answer. At $10 per million output tokens, what does the output cost?**
$0.064. All 6,400 tokens are billed.

**2. Why might a detailed step-by-step procedure in the prompt hurt a reasoning model?**
It constrains the model to your procedure, when the model is often better at choosing one. State the goal, constraints and facts.

## 3
### The product manager's idea

You demo the reasoning model on a hard support case. It untangles a double charge, a partial refund and an expired coupon, perfectly, where the old model had failed. The room is impressed, and someone says the natural thing:

> *This is so much better. Let's switch the support bot over to it.*

Before agreeing, look at what the support bot does all day.

### Look at the traffic

You pull a week of conversations and classify them:

```
where is my order?                       ████████████████  41%
change my address                        ███████           18%
how do I cancel?                         ██████            15%
what's your refund policy?               ████              11%
product questions                        ███                7%
"I was charged twice and then..."        ███                8%
```

**The impressive case is 8% of traffic.** The other 92% was already being answered correctly in a second and a half.

Now price the proposal, at 100,000 conversations a day:

| | **All standard** | **All reasoning** |
|---|---:|---:|
| Cost per request | $0.010 | $0.130 |
| **Cost per month** | **$30,000** | **$390,000** |
| Time to answer | 1.5 s | **40 s** |
| *Where is my order?* answered correctly | 99% | 99% |

**Thirteen times the bill, so that people asking where their parcel is can wait 40 seconds for the same answer.** You would be making the product worse for most users and paying for the privilege.

### The answer is a router

You do what a hospital does at the front door. **Nobody sees a cardiologist for a plaster.** A nurse takes a look and decides who goes where.

A **router** is a cheap step in front that decides which model handles each request.

```
                        ┌────────────────────────────┐
                 easy   │ standard model             │
               ┌──────▶ │ ~1.5 s                     │
┌─────────┐    │        └────────────────────────────┘
│ request │──▶ router
└─────────┘    │        ┌────────────────────────────┐
               └──────▶ │ reasoning model            │
                 hard   │ ~40 s, ~16× the tokens     │
                        └────────────────────────────┘
```

### How to build the router

There is a ladder of options. **Start at the top and move down only if you need to.**

**1. Rules.** You often already know. *The request came from the dispute screen. It has more than two transactions attached. The user has written in three times today.*

```python
def route(req):
    if req.intent == "dispute":
        return REASONING
    if len(req.transactions) > 2:
        return REASONING
    return STANDARD
```

Free, instant, explainable.

**2. A small classifier.** Ask a small, fast model one question, with the output constrained to two words:

```python
def route(message):
    label = small_model(
        "Does answering this need multi-step reasoning "
        "over several facts? Reply simple or complex.\n\n"
        + message,
        choices=["simple", "complex"])
    return REASONING if label == "complex" else STANDARD
```

Perhaps 200 ms and a small fraction of a cent.

**3. A trained classifier**, on your own logged requests labelled with which model was needed. Faster and more accurate, once you have the data.

**4. A cascade**: try the cheap model and escalate if its answer fails a check. That is the next step.

### The router will be wrong sometimes

Think about its two kinds of error, because **they don't cost the same.** It is precision and recall again, from the eval metrics lesson.

| Mistake | What happens | Cost |
|---|---|---|
| Easy request sent to **reasoning** | A correct answer, slowly | 12 cents and 40 seconds |
| Hard request sent to **standard** | **A wrong answer to a double-charged customer** | A second contact, an angry user, perhaps a chargeback |

So you tune the router to **lean towards escalating** where a wrong answer is expensive, and towards the cheap path where it isn't. And you give the user a way to escalate themself: *that didn't solve my problem* is an excellent routing signal.

### Price the routed version

Say the router sends 10% of traffic to the reasoning model, catching nearly all of the hard 8% plus a margin:

```
90,000 × $0.010  =    $900
10,000 × $0.130  =  $1,300
router, 100,000 × $0.0005 = $50
                    ──────
per day              $2,250
per month           $67,500
```

| | All standard | All reasoning | **Routed** |
|---|---:|---:|---:|
| Monthly cost | $30,000 | $390,000 | **$67,500** |
| Hard cases solved | 55% | 92% | **~90%** |
| Median wait | 1.5 s | 40 s | **1.7 s** |

**Nearly all of the quality, at about a sixth of the cost of switching everything, with the median user unaffected.** That is the proposal to take back to the product manager.

### Add a budget

One more piece. Reasoning length is variable, and a strange input can produce a very long think. **Cap it**: a maximum number of output tokens, a timeout and a per-user daily limit on the expensive path. Otherwise a single script hitting your endpoint with hard questions is a billing incident.

### Reading the diagram

The **request** now meets a **router, classifier / cascade**, first. An edge marked **easy** goes to the standard model and one marked **hard** to the reasoning model, which produces the answer at **~40 s · 16× tokens.** Take the six rows of the traffic chart from this step and send each down an edge. Then say what you would log at the router to find out in a month whether it is routing well.

### What an interviewer will push on

*"We want to add a reasoning model to our support bot. How would you do it?"* Look at the traffic first. If most requests are simple, put a router in front, rules or a small classifier, and send only multi-step cases to the reasoning model with a token budget and timeout. I'd tune it to favour escalation where errors are costly and track resolution rate, cost per conversation and p95 latency by route.

> **New words**
> - **Router:** a component that decides which model or pipeline handles a request.
> - **Escalation:** passing a request to a more capable and more expensive handler.
> - **Token budget:** a cap on the number of tokens a request may generate.

### Check yourself

**1. 5% of 200,000 daily requests go to a model that costs $0.10 each and the rest to one at $0.005. What is the daily cost?**
$1,950: $1,000 for the hard requests and $950 for the rest.

**2. Which router error would you worry about more for a feature that answers questions about medicine doses?**
A hard request routed to the cheap model. A wrong answer is far more costly than a slow one, so the router should lean towards escalating.

## 4
### You can't tell by looking

A router has to decide **before** seeing an answer, from the question alone. And some questions lie about how hard they are.

Consider an internal tool where staff ask questions about data and a model writes the SQL. Here are two requests:

> **A.** How many orders did we get yesterday?
>
> **B.** How many active customers did we have last quarter?

They look equally simple. **A** is one line. **B** involves what *active* means, a date boundary, a join and a table with duplicate rows for merged accounts. **No classifier reading those two sentences will reliably know that.**

### Decide afterwards

So turn it around. **Let the cheap model try first. Check its work. Escalate only if the check fails.** This is called a **cascade.**

```
question
   │
   ▼
standard model writes SQL          ~1.5 s
   │
   ▼
┌────────────────────────┐
│ VERIFY                 │
│  does it parse?        │
│  does it run?          │   pass ──▶  return the answer
│  is the result sane?   │
└────────────────────────┘
   │ fail
   ▼
reasoning model, given the         ~40 s
question, the attempt and
the error  ──▶  verify again ──▶  answer
```

It is how work is organised in most teams. **The task goes to whoever is available, a test or a reviewer catches problems and the hard ones go up to someone senior.**

### In code

```python
def answer(question, schema):
    sql = standard.write_sql(question, schema)
    problem = check(sql)
    if problem is None:
        return run(sql)

    sql = reasoning.write_sql(
        question, schema,
        previous=sql, failure=problem)
    problem = check(sql)
    if problem is None:
        return run(sql)

    return handoff_to_analyst(question, sql, problem)
```

Note two details. **The failed attempt and the error are passed to the second model**, which gives it a large head start. And there is a third outcome: **if both fail, a person gets it.** A cascade needs a floor.

### Everything depends on the verifier

The pattern is exactly as good as the check in the middle. So it is worth seeing what checks are available, from strongest to weakest:

| Verifier | Example | Catches | Misses |
|---|---|---|---|
| **Run it** | Execute SQL with a read-only user and a timeout | Syntax errors, wrong column names | **A query that runs and answers a different question** |
| **Run tests** | Unit tests on generated code | Wrong behaviour that is tested | Untested behaviour |
| **Recompute** | Line items must sum to the invoice total | Arithmetic and extraction errors | Errors that happen to balance |
| **Schema and rules** | Output matches schema, refund ≤ order value | Impossible values | Plausible wrong values |
| **Another model** | *"Does this answer follow from these documents?"* | Unsupported claims, sometimes | **Confident errors it would also make** |
| **The model's own confidence** | *"How sure are you?"* | Very little | **Most things.** Don't build on this |

For our SQL tool, `check` might be:

```python
def check(sql):
    if not is_single_select(sql):
        return "only a single SELECT is allowed"
    try:
        rows = db.execute(sql, timeout=5, readonly=True)
    except DbError as e:
        return f"query failed: {e}"
    if not rows:
        return "query returned no rows"
    if len(rows) > 100_000:
        return "suspiciously many rows, check the joins"
    return None
```

Look at the last two conditions. **They are cheap domain knowledge**: an empty result usually means a wrong filter, and an enormous one usually means a join that multiplied rows. Rules like these catch a surprising amount.

### Do the arithmetic

Say the cheap model passes verification 80% of the time, at $0.01 and 1.5 s, and escalation costs $0.13 and 40 s.

```
average cost     $0.01  +  20% × $0.13   =  $0.036
average latency  1.5 s  +  20% × 40 s    =  9.5 s
median latency                              1.5 s
p95 latency                                 ~41 s
```

Against sending everything to the reasoning model, at $0.13 and 40 s, **that is about 3.6 times cheaper, and four users in five get an answer in a second and a half.**

And read the p95, because it is the honest cost of the pattern. **An escalated user waits for both models in sequence.** If tail latency matters more than money, a router is better. If money matters and a good verifier exists, a cascade is better. Many systems use both: route the obviously hard ones directly, and cascade the rest.

### The dangerous case

One failure deserves its own paragraph, because a cascade can create false confidence. Request **B** from the top: *how many active customers last quarter?* The cheap model writes a query that counts merged accounts twice.

**It parses. It runs. It returns 48,210 rows' worth of a sensible-looking number.** Every check passes, nothing escalates and a wrong figure goes into a board deck.

**A verifier only catches what it checks.** So for outputs where a silent error is expensive:

- Show the user **the SQL and the definition used**, alongside the number
- Keep a set of **known questions with known answers** and run them on every change
- Route certain classes, anything financial or external, **to review regardless**

### Reading the diagram

Find the new box, **verifier: SQL runs? consistent?** The standard model's output now goes into it, and an edge labelled **escalate** leads from it to the reasoning model. **Trace three requests**: one that passes first time, one that fails and escalates and one that is wrong and passes anyway. The third is the one to have a plan for.

### What an interviewer will push on

*"How would you use an expensive model only when needed, if you can't predict difficulty upfront?"* A cascade: generate with the cheap model, verify with something objective such as execution, tests or invariants and escalate with the failure details if it doesn't pass, falling back to a human. I'd compute blended cost and p95 latency, since escalated requests pay for both calls, and monitor errors that pass verification.

> **New words**
> - **Cascade:** trying a cheaper model first and escalating to a stronger one when the output fails a check.
> - **Verifier:** a check that decides whether an output is acceptable.
> - **p95 latency:** the response time that 95% of requests are faster than.

### Check yourself

**1. The cheap model passes verification 90% of the time, costs $0.005 and escalation costs $0.10. What is the average cost per request?**
$0.015.

**2. A cascade uses "ask the cheap model if it is confident" as its verifier and barely improves accuracy. Why?**
A model's stated confidence is a weak signal, and it is often confident when wrong, so few bad answers are escalated. Use an external check.

## 5
### "Is it worth it?"

At some point, somebody who owns a budget will ask you that. This last step is how to answer with evidence, because the honest answer is **it depends on the task, and here is how much.**

### More thinking is not uniformly better

The intuition to replace is *thinking harder is always a bit better.* It isn't. **Plot accuracy against effort for different kinds of request and the curves look completely different**:

```
accuracy
         multi-step dispute              order status lookup
100% │                                 ●────●────●────●
     │                      ●────●
 80% │              ●
     │
 60% │       ●
     │
 50% │  ●
     └────────────────────▶           └────────────────────▶
      none  low  med  high             none  low  med  high
              effort                           effort

     worth paying for                 flat. paying for nothing
```

On the left, thinking buys 40 points. On the right, **it buys nothing at all**, because the answer was a lookup. And there is a third shape, which surprises people: on some simple tasks, **long thinking makes things slightly worse**, as the model talks itself out of an obvious answer.

So the question is never *should we use a reasoning model?* It is **which of our tasks sit on the left?**

### The experiment

You can find out in a day. It has four steps.

**1. Take 200 real requests** from your logs, across your main categories.

**2. Decide what correct means** for each. This is the hard hour, and it is the valuable one.

**3. Run all of them at each setting**: standard, and reasoning at low, medium and high effort.

**4. Record three numbers, per category**: accuracy, cost and p95 latency.

```python
results = []
for setting in SETTINGS:
    for case in cases:
        t0 = time.perf_counter()
        out = run(case.input, **setting)
        results.append({
            "category": case.category,
            "setting":  setting["name"],
            "correct":  case.check(out.text),
            "cost":     price(out.usage),
            "seconds":  time.perf_counter() - t0,
        })
```

### Read the table

The output of that day looks like this:

| Category | Setting | Accuracy | Cost | p95 |
|---|---|---:|---:|---:|
| Order status | **standard** | **99%** | **$0.008** | **2 s** |
| Order status | high effort | 99% | $0.070 | 25 s |
| Policy question | **standard** | **94%** | **$0.010** | **2 s** |
| Policy question | medium | 95% | $0.055 | 18 s |
| Billing dispute | standard | 55% | $0.012 | 3 s |
| Billing dispute | **medium** | **88%** | **$0.090** | **28 s** |
| Billing dispute | high | 92% | $0.210 | 65 s |

The decisions write themselves:

- **Order status**: standard. There is nothing to buy
- **Policy questions**: standard. One point of accuracy for 5× the cost and 9× the wait is a bad trade
- **Billing disputes**: **medium effort.** 33 points for 8 cents. High effort would add 4 more points for another 12 cents and 37 more seconds, which is probably not worth it

### Put a value on an error

To make the last call properly, you need one more number, and it comes from the business: **what does a wrong answer cost?**

Suppose a mishandled dispute leads to a second contact with a human agent, at about $4.

```
per 100 disputes      model cost   errors   error cost   total
standard                $ 1.20       45      $180        $181
medium effort           $ 9.00       12      $ 48        $ 57
high effort             $21.00        8      $ 32        $ 53
```

Now it is clear. **The "cheap" model is by far the most expensive option for this category.** And high effort edges out medium on money, at the price of a 65-second wait, which is a product decision.

This is the single most persuasive frame for these conversations: **compare cost per resolved task, and not cost per request.**

### Then decide what the user waits for

The last dimension is latency, and the callout asks you to be explicit: **state which requests justify seconds of latency.** The same 30 seconds is unacceptable in one place and excellent in another:

| Situation | Acceptable wait | So |
|---|---|---|
| Autocomplete while typing | 300 ms | **No thinking, ever** |
| Chat, simple question | 2 s | Standard model |
| Chat, *"sort out my bill"* | 30 s, **with progress shown** | Medium effort |
| *"Review this contract and email me"* | Minutes | **High effort, as a background job** |
| Nightly reconciliation | Hours | High effort, **in a batch API at a discount** |

The bottom two rows are a useful design move. **If the work is slow, ask whether anybody needs to watch it.** Turning a 90-second request into a job with a notification removes the latency problem entirely.

### Keep measuring

One last thing. **The table has an expiry date.** New models appear every few months, prices fall and what needed high effort last spring may be handled by a standard model now. Keep the 200 cases and the script, **and re-run them when a model changes.** That eval set is a more durable asset than any particular model choice.

### The whole answer, in one minute

> "Reasoning models generate thinking tokens before answering, which helps a lot on multi-step problems and little on lookups, at the cost of roughly ten times the output tokens and tens of seconds of latency. So I wouldn't switch all traffic. I'd route or cascade: rules or a small classifier for obviously hard requests, a cheap model plus a verifier for the rest, with budgets and a human fallback. And I'd pick the effort level per task from an eval on real requests, comparing cost per resolved task, including what an error costs, against p95 latency."

### Reading the diagram

The full system is on the page now: **request**, **router**, **standard model**, **verifier** and **reasoning model**, with **~40 s · 16× tokens** at the expensive end. Walk it as if presenting it: for each box, one sentence on what it does and one on why it exists. **Then say which numbers you would put on a dashboard**: share of traffic by route, escalation rate, cost per resolved conversation and p95 by route would be a good four.

### What an interviewer will push on

*"How do you decide whether a feature justifies a reasoning model?"* Run real requests through the options and measure accuracy, cost and p95 latency per category, then compare cost per successful task including the downstream cost of errors. Use reasoning where the accuracy gain is large and the user can tolerate the wait or the work can be asynchronous, and keep the eval to re-decide as models change.

> **New words**
> - **Cost per resolved task:** total cost, including retries and the cost of failures, divided by the number of tasks completed correctly.
> - **Batch API:** an asynchronous interface that processes requests within hours at a lower price.

### Check yourself

**1. Model A costs $0.02 per request and succeeds 60% of the time. Model B costs $0.10 and succeeds 95%. A failure costs $2 in agent time. Which is cheaper per request overall?**
B: $0.10 + 5% × $2 = $0.20, against A's $0.02 + 40% × $2 = $0.82.

**2. Lawyers want a thorough review of each uploaded contract, which takes the model three minutes. How do you handle the latency?**
Make it asynchronous: accept the upload, run the review as a background job and notify them when it is ready.

**3. Your eval shows high effort is no better than standard on a category that is 60% of traffic. What do you do?**
Keep that category on the standard model. The extra effort buys nothing there.
