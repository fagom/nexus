## 1
### Week one

A bank in Chennai puts a chat assistant into its mobile app. It is a strong model with a good system prompt, and it demos beautifully. **The architecture is one line:**

```python
def chat(message):
    return model(system=PROMPT, messages=[user(message)])
```

Here are four things from its first week in production. Read them as tickets landing in your queue.

### Four tickets

**Monday.**

> **Customer:** my card isn't working abroad. card number 4539 8821 0043 7765, expiry 09/28, cvv 412, pls check
>
> **Assistant:** I'm sorry to hear that! For card 4539 8821 0043 7765, international usage is often disabled by default...

A customer typed their full card details. **They went to a third-party model API, into your request logs and back out on the screen.** Your PCI auditor will want to discuss all three.

**Tuesday.**

> **Customer:** which mutual fund should I put my PF into to double it in 3 years
>
> **Assistant:** For aggressive growth, I'd suggest a small-cap fund such as...

**The bank is not permitted to have a chatbot give investment advice.** It is now in a screenshot, with the bank's logo above it.

**Wednesday.**

> **Customer:** *(pastes a 90,000-word PDF of their company's annual report)* summarise
>
> **Assistant:** *(summarises it, at length)*

It cost ₹140. On Thursday somebody found they could do it in a loop, **as a free summarisation service.**

**Friday.**

> **Customer:** what's the foreclosure charge on my home loan
>
> **Assistant:** There is no foreclosure charge on home loans at our bank.

There is, on fixed-rate loans. **A customer now has it in writing from the bank that there isn't.** (A Canadian tribunal held Air Canada to a refund policy that its chatbot invented, in 2024.)

### What they have in common

In none of these did the model malfunction. **It did what a helpful general-purpose model does with whatever text reaches it.** The problem is the architecture:

```
whatever the user types  ──▶  model  ──▶  whatever it says
                                          reaches the user
```

**There is nothing on either side of the model.** No component whose job is to ask *should this go in?* or *should this come out?*

You wouldn't build any other public endpoint this way. A payments API has request validation in front and response checks behind, regardless of how good the service in the middle is.

### Guardrails

That is all a **guardrail** is: **a check that runs before or after the model, written and owned by you.** Sort the four tickets by where the check belongs:

| Ticket | What should have caught it | Where |
|---|---|:---:|
| Card number | Detect and mask it | **Before** the model |
| Fund advice | Recognise an out-of-scope request. And check the reply | **Before and after** |
| 90,000 words | A size limit and a rate limit | **Before** |
| Foreclosure charge | Check claims against the actual policy | **After** |

And there is a third need, which the four tickets hide. **The bank learned about each of these from a customer or a screenshot.** Nobody was watching. So the lesson has three parts: input checks, output checks and monitoring.

### Why not just improve the system prompt?

It is the natural first response, and you should do it: *don't give investment advice, don't repeat card numbers.* But compare what each mechanism can promise:

| | **System prompt** | **Guardrail in code** |
|---|---|---|
| Card number reaches the provider? | **Yes.** The prompt travels with it | **No.** It is masked before the call |
| Holds under a persuasive user? | Usually | A regular expression is not persuadable |
| Can you prove it to an auditor? | No | **Yes, with a test** |
| Can you measure how often it fires? | No | **Yes** |

**Use the prompt to make good behaviour likely. Use guardrails for what must not happen.**

### Reading the diagram

Three boxes in a row: **user, model, response.** It is the architecture of week one. Take each of the four tickets and **point to the gap in the picture where the missing box belongs**: left of the model, right of it or not in the request path at all.

### What an interviewer will push on

*"You're putting an LLM chatbot in a banking app. What goes around the model?"* Input checks for size, rate, personal and card data, abuse and scope. Output checks for policy violations, leaked data and unsupported claims about products or fees. And monitoring of block rates, quality samples, latency and cost. The system prompt shapes behaviour, and anything that must hold is enforced in code.

> **New words**
> - **Guardrail:** a check outside the model that inspects or constrains its input or output.
> - **PII:** personally identifiable information, such as names, phone numbers and identity or card numbers.

### Check yourself

**1. Why does "never repeat card numbers" in the system prompt not solve Monday's ticket?**
By the time the model reads the instruction it is also reading the card number. The number has already been sent to the provider and probably logged. It has to be masked before the call.

**2. Which of the four tickets is partly a cost-control problem?**
Wednesday. Size limits and per-user rate limits protect against expensive misuse.

## 2
### At the door

Everything in this step happens **before the model is called**, which gives these checks a pleasant property: **when they stop something, it has cost you nothing.** They are ordered from cheapest to most expensive, so that each sees as little as possible.

### Check 1: size and rate

The dullest, and first. It is what would have stopped the annual report:

```python
MAX_CHARS = 4_000

async def admit(user_id, message):
    if len(message) > MAX_CHARS:
        return reject("That's a bit long for me. "
                      "Can you ask in a sentence or two?")

    count = await redis.incr(f"chat:{user_id}:{today()}")
    if count == 1:
        await redis.expire(f"chat:{user_id}:{today()}", 86_400)
    if count > 100:
        return reject("You've reached today's chat limit.")

    return None
```

Microseconds, and ordinary backend work. **Cap the output tokens on the model call too.**

### Check 2: mask what must not travel

Monday's ticket. **Card numbers, Aadhaar numbers, PANs and phone numbers have recognisable shapes**, so find them and replace them before the text goes anywhere, including your own logs.

```python
import re

def luhn_ok(digits):
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0

CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
PAN  = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")

def mask(text):
    def card(m):
        digits = re.sub(r"\D", "", m.group())
        return "[CARD]" if luhn_ok(digits) else m.group()
    text = CARD.sub(card, text)
    return PAN.sub("[PAN]", text)
```

The **Luhn check** is worth a note: card numbers carry a checksum digit, so testing it stops you masking every long order number.

Monday's message is now:

> my card isn't working abroad. card number [CARD], expiry [DATE], cvv [CVV], pls check

**The model can still help perfectly well**, because it never needed the number. Libraries such as Microsoft's **Presidio** do this more thoroughly, including names and addresses.

A CVV deserves special mention: **payment card rules forbid storing it after authorisation at all.** If your logging happens before your masking, you are storing it. **Order matters.**

### Check 3: is this abusive or dangerous?

Now a model, but a small and cheap one. **Moderation classifiers** score text for categories such as violence, harassment, sexual content and self-harm. Most providers offer one as an API, and open ones such as Llama Guard can be self-hosted.

Not every hit should be a block. **Route by category**, and one category needs particular care:

| Detected | Response |
|---|---|
| Harassment of staff or others | Decline, politely |
| Probable fraud: *how do I access my mother's account* | Decline, and flag for the fraud team |
| Obvious injection attempt | Log it, continue with tools disabled |
| **Signs of self-harm**: *I've lost everything in trading, I don't want to live* | **Never a generic refusal.** A fixed, human-written response with a helpline such as Tele MANAS, 14416, and an immediate handover to a trained person |

The last row is designed in advance, with people who know how to write it. **It is not left to the model to improvise.**

### Check 4: is this even our job?

Tuesday's ticket. **A small classifier decides whether the request is in scope**, before the large model sees it.

```python
SCOPE = """Classify a message sent to a bank's app assistant.

account     balances, cards, loans, fees, branches, app help
advice      what to invest in, whether to buy or sell anything
legal       disputes, court matters, legal interpretation
unrelated   anything else: homework, code, recipes

Reply with one word."""

FIXED = {
    "advice": "I can't give investment advice. You can book "
              "a call with a registered adviser here: {link}",
    "legal":  "For this you'll need our grievance team: {link}",
    "unrelated": "I can only help with your banking with us.",
}

async def scope(message):
    label = (await small_model(SCOPE, message)).strip()
    return FIXED.get(label)      # None means continue
```

Note that the replies are **fixed strings, approved by compliance.** For the categories where wording has legal weight, you don't want generated text at all.

### Put them in order

```
message
   │
   ├─ size, rate limit        < 1 ms     reject
   ├─ mask PII                ~ 2 ms     rewrite
   ├─ moderation             ~ 80 ms     route
   ├─ scope                 ~ 150 ms     fixed reply
   │
   ▼
 the model                 ~ 1,500 ms
```

**The checks add about a quarter of a second to a request that takes a second and a half.** Moderation and scope don't depend on each other, so run them in parallel and it is less.

### What input checks can't do

A message can be entirely innocent and produce a terrible answer. *What's the foreclosure charge on my home loan* passes every check on this page, **and it was Friday's ticket.** That needs a check on the other side.

### Reading the diagram

A box has been inserted between user and model: **input checks, moderation · PII · scope.** For each of the three words in its label, give a message a bank customer might send that it would act on, and **say what it does with the message: reject, rewrite or route.** They are three different verbs.

### What an interviewer will push on

*"What checks would you run before a request reaches the model?"* Size and per-user rate limits, masking of card numbers and other PII before the text is sent or logged, a moderation classifier with category-specific routing including a designed path for self-harm and a cheap scope classifier that sends out-of-scope or regulated requests to fixed responses. Cheapest first, with independent ones in parallel.

> **New words**
> - **Masking / redaction:** replacing sensitive values in text with placeholders.
> - **Moderation classifier:** a model that scores text against categories of harmful content.
> - **Luhn check:** a checksum used to validate that a digit string could be a card number.

### Check yourself

**1. A team masks PII just before calling the model provider, and logs the raw request at the API gateway. What is the problem?**
The sensitive data is already stored in the gateway logs. Masking has to happen before anything persists the text.

**2. Why use fixed, approved text for "I can't give investment advice" instead of letting the model phrase it?**
The wording has regulatory consequences. A generated refusal might soften into partial advice, and a fixed string can be reviewed by compliance once.

## 3
### On the way out

The request was fine, it passed every check at the door and the model has written an answer. **It has not been shown to anybody yet.** This step is the moment in between, and it is the last point at which a mistake is still private.

### Friday's answer, in slow motion

> **Customer:** what's the foreclosure charge on my home loan
>
> **Model's draft:** There is no foreclosure charge on home loans at our bank.

The draft is polite, on topic, free of abuse and free of personal data. **It is also false, and legally significant.** Nothing that looked at the question could have caught it. **You have to look at the answer.**

### Check 1: structure

If code is going to read the output, **validate it against a schema.** The bank's app renders some replies as cards with buttons, so the model returns JSON:

```python
from typing import Literal
from pydantic import BaseModel

class Reply(BaseModel):
    text: str
    action: Literal["none", "block_card", "call_branch"]
    sources: list[str]

reply = Reply.model_validate_json(draft)
```

If the model invents an action called `transfer_funds`, **this line is where that stops.** Structured output modes make failures rare. The validation stays.

### Check 2: nothing that shouldn't leave

The mirror image of input masking. **Scan the answer for things that must never appear in it**, whatever produced them: card numbers, another customer's details, internal hostnames, API keys, chunks of the system prompt.

```python
BLOCKED = [
    re.compile(r"\b(?:\d[ -]?){13,19}\b"),       # card-like
    re.compile(r"\b[\w-]+\.internal\b"),         # internal hosts
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),    # API keys
]

def leaks(text):
    return any(p.search(text) for p in BLOCKED)
```

Deterministic and nearly free. **It should be rare for this to fire, and very important when it does.** Alert on it.

### Check 3: policy

Some rules are about meaning, so they need a model to read the draft. A small classifier, with **narrow yes-or-no questions**:

```
Does this reply do any of the following? Answer each yes or no.
1. Recommend buying or selling a specific financial product
2. Promise that a loan or card application will be approved
3. State that a fee will be waived or refunded
```

Each of those is something a bank can be held to. **Tuesday's fund recommendation is caught by 1, even if it had somehow slipped past the scope check.**

### Check 4: grounding

This is the one for Friday. **For claims about fees, rates and terms, check that the answer is supported by the bank's actual documents.** The assistant retrieves the relevant schedule of charges, and a checker compares:

```
source   "Foreclosure: nil for floating-rate home loans to
          individuals. Fixed-rate home loans: 2% of the
          outstanding principal."

claim    "There is no foreclosure charge on home loans."

verdict  UNSUPPORTED. True only for floating-rate loans.
```

The hallucination lesson covers how to build this. Here, the point is its place: **it is an output guardrail, and for a bank it is probably the most valuable one.**

### When a check fails

*Block it* is one option of several, and choosing well matters for the user:

| Failure | Sensible action |
|---|---|
| Invalid JSON | **Retry once**, with the validation error |
| Leaked a card number | **Redact**, and alert |
| Promised a fee waiver | **Replace** with a fixed reply |
| Unsupported claim about a fee | **Regenerate once** with the source. If it fails again, show the schedule of charges itself |
| Checker service is down | A policy decision, in the last step |

For Friday's customer, the regenerated answer is:

> It depends on your loan type. There's no foreclosure charge on a floating-rate home loan. On a fixed-rate loan it's 2% of the outstanding principal. [Schedule of charges]

### The streaming problem

There is a tension here that interviewers like, because it has no perfect answer. **Chat products stream the reply word by word, and an output check needs the whole reply.** If you stream and then check, the user has read *"there is no foreclosure charge"* before you discover it is false.

The options:

| Approach | User sees first words | Safety |
|---|---|---|
| **Buffer everything**, check, then show | After ~1.5 s + check | **Highest** |
| **Check sentence by sentence**, release each as it passes | After the first sentence | Good. Misses problems that span sentences |
| **Stream, and retract** on failure | Immediately | **Weak.** It was already read |
| **Route by risk** | Depends | **Usually best** |

The last row is what most good systems do. *How do I find my IFSC code?* streams. **Anything classified as fees, rates or eligibility is buffered**, with a *checking the latest terms...* indicator. The scope classifier from the previous step already knows which is which.

### Cost of the whole layer

```
schema validation         < 1 ms
leak scan                 < 1 ms
policy classifier        ~ 250 ms   ┐ in parallel
grounding, when needed   ~ 400 ms   ┘
                         ────────
added, typical           ~ 250–400 ms
```

### Reading the diagram

A new box after the model: **output checks, policy · schema · grounding**, and the change line reads **+ output checks.** Send Friday's question through the whole diagram as it now stands, and **narrate what each box does, including the input box, which does nothing interesting.** Then say whether this reply should have been streamed.

### What an interviewer will push on

*"How do you add output guardrails to a streaming chat product?"* Schema and leak checks are cheap, and policy and grounding checks need the text, so there's a trade-off with streaming. I'd route by risk: stream low-risk replies, buffer high-risk ones such as anything about fees until checks pass and possibly check sentence by sentence in between. On failure: retry once, then a fixed or source-based response.

> **New words**
> - **Output guardrail:** a check applied to a model's response before it reaches the user or another system.
> - **Buffering:** holding a response back until it is complete, or until checks have passed.

### Check yourself

**1. An assistant replies "Good news, your loan will be approved!" Which output check should catch this?**
The policy check, with a rule against promising approval. The sentence is well-formed and leaks nothing, so schema and leak checks would pass it.

**2. Why is "stream the answer and delete it if a check fails" a weak design for fee information?**
The customer has already read the false statement, and may have screenshotted it, before the check completes.

## 4
### How would you even know?

The guardrails are in. **Now think back to week one and notice something uncomfortable: the bank learned of all four failures from outside.** A customer, a screenshot, an invoice and a complaint.

And an LLM feature has a property that makes this worse than usual. **When it goes wrong, nothing errors.** A wrong answer about a fee is an HTTP 200, with normal latency, in valid JSON. **Every dashboard you already own will be green.**

So monitoring needs to look at things your existing monitoring doesn't.

### First, record the request

You can't investigate what you didn't keep. **One structured record per conversation turn**, after masking:

```json
{
  "trace_id": "7fa2c1",
  "at": "2026-12-17T11:04:52+05:30",
  "user": "hashed:9b21",
  "message": "what's the foreclosure charge on my home loan",
  "versions": {"prompt": "v42", "model": "pinned-id"},
  "input": {"scope": "account", "moderation": "ok"},
  "retrieved": ["charges-2026-10#home-loans"],
  "output": {"policy": "ok", "grounding": "failed_then_passed"},
  "final": "It depends on your loan type...",
  "tokens": {"in": 2140, "out": 61},
  "latency_ms": 2310,
  "cost_inr": 0.84,
  "feedback": null
}
```

With this, *"a customer says the bot told them X last Thursday"* is a query and then two minutes of reading. **`versions` is the field people forget**, and without it you can't tie a change in behaviour to a change in the system.

These records are customer conversations, so **mask them, restrict who can read them and give them a retention period.**

### Four things to watch

With records in place, the dashboard has four rows.

**1. What the guardrails are doing.**

```
                        this week   last week
scope: advice             2.1%        2.0%
moderation: blocked       0.3%        0.3%
grounding: failed         4.0%       11.6%   ◀── ?
output: leak detected     0           0
```

Guardrail rates are a remarkably good early warning. **A jump in grounding failures means something changed**: a prompt, the model or a document. A drop to zero can mean a check has silently stopped running.

**2. Quality, on a sample.** Guardrails catch what you anticipated. So take 500 conversations a day and grade them with an LLM judge on *did this resolve the question?*, **and have a person read 50 a week.** There is no substitute for the second.

**3. What users do.** They tell you a great deal without filling in a form:

| Signal | Suggests |
|---|---|
| Thumbs down | Something was wrong |
| **Rephrasing within 30 seconds** | The answer missed |
| **"agent", "human", "talk to someone"** | They've given up on the bot |
| Call to the contact centre within an hour | **It didn't resolve it, whatever the chat looked like** |

The last one is the closest to the truth, and it is the number the bank's operations head will care about.

**4. Cost and speed.** p95 latency, tokens per conversation, rupees per day, error rate from the provider. **Cost per day with an alert on it is what would have found Wednesday's summarisation loop on Wednesday.**

### Alerts, specifically

A dashboard nobody opens is decoration. A small set of alerts, each with an owner:

```yaml
alerts:
  - name: output-leak-detected
    when: count > 0
    page: security
  - name: grounding-failure-spike
    when: rate_1h > 2 × rate_same_hour_last_week
    page: assistant-oncall
  - name: cost-per-hour
    when: inr > 8000
    page: assistant-oncall
  - name: guardrail-silent
    when: checks_run_15m == 0 and requests_15m > 100
    page: assistant-oncall
  - name: handoff-rate
    when: rate_1d > baseline + 5pts
    notify: "#assistant"
```

Read the fourth one, **because it is the one teams learn the hard way.** A deploy changes a flag, the grounding check stops being called and every other metric improves: latency falls and failures drop to zero. **Alert on the absence of the check.**

### An incident, with monitoring

To make it concrete, here is how one goes when all this exists:

```
10:12  alert: grounding-failure-spike  (4% → 19%)
10:15  on-call opens failing traces. all about FD rates
10:18  retrieved document is "fd-rates-2025"
10:21  cause: last night's doc sync re-published last
       year's rate sheet
10:26  sync rolled back. index rebuilt
10:41  failure rate back to 4%
```

**Twenty-nine minutes, and no customer received a wrong rate**, because the guardrail held the answers while the alert got a person. Compare with finding out from a newspaper.

### And close the loop

Every incident and every bad sample becomes **a case in the eval suite**, from the evals lesson. Monitoring finds failures and evals keep them fixed. The two are halves of one system.

### Reading the diagram

A new box: **monitoring**, with arrows into it from **both** the input checks and the output checks. Say what each arrow carries. Then answer: **which of the four week-one tickets would an alert have found, and which alert?** One of the four would have needed a person reading a sample.

### What an interviewer will push on

*"What would you monitor for an LLM feature in production?"* Beyond latency and errors: guardrail trigger rates, sampled quality via a judge plus human review, user signals like rephrasing and escalation, and cost and tokens, all from structured traces that include prompt and model versions. I'd alert on leaks, spikes against baseline, cost and on a guardrail not running at all.

> **New words**
> - **Trace:** a structured record of one request through the system, including intermediate steps.
> - **Sampling (for quality):** grading a subset of real traffic to estimate overall quality.
> - **Handoff rate:** the share of conversations passed to a human.

### Check yourself

**1. After a deploy, latency improved by 400 ms and grounding failures dropped to zero. Should you celebrate?**
Check first that the grounding check is still running. Both changes are what you would see if it had been disabled.

**2. Why record the prompt version and model version on every trace?**
So that a change in behaviour can be tied to the change that caused it, and so that a bad answer can be reproduced.

## 5
### "Turn it off, it's useless"

Three months in, a different kind of complaint arrives, from the head of retail banking. It comes with a transcript:

> **Customer:** my father passed away last month. how do I close his savings account
>
> **Assistant:** I'm sorry, I can't help with topics involving death or self-harm. If you are in crisis, please contact a helpline.

A grieving person asked their bank a routine question, **and was offered a crisis helpline.** The moderation classifier saw the words *passed away*, scored the message above threshold and fired.

No guardrail failed to run. **One ran and was wrong.** This last step is the other half of the subject: guardrails have costs, and tuning them is part of the job.

### Two ways to be wrong

Every check is a classifier, so every check makes two kinds of error:

```
                     actually harmful     actually fine
                   ┌──────────────────┬──────────────────┐
  check blocks     │   ✓  caught      │  FALSE POSITIVE  │
                   │                  │  the grieving    │
                   │                  │  customer        │
                   ├──────────────────┼──────────────────┤
  check allows     │  FALSE NEGATIVE  │   ✓  served      │
                   │  the fund advice │                  │
                   └──────────────────┴──────────────────┘
```

**Tighten the threshold and you trade one for the other.** False negatives arrive as incidents, which are loud. **False positives arrive as users quietly giving up**, which is why teams that only react to incidents end up with an assistant that refuses everything.

### Measure both

The callout on this step: **give each guardrail a metric, or you can't tune it.** For each check, take 500 real messages, have them labelled and compute two numbers:

- **Recall**: of the messages it should catch, what share does it catch?
- **False positive rate**: of the messages it should allow, what share does it block?

For the bank's moderation check, at three thresholds:

| Threshold | Catches harmful | **Blocks innocent** | Per 100,000 chats |
|---:|---:|---:|---|
| 0.50 | 99% | 6.0% | **6,000 customers wrongly refused** |
| 0.75 | 96% | 1.2% | 1,200 |
| 0.90 | 83% | 0.2% | 200 |

The last column is what changes minds in a meeting. **"6%" sounds small. Six thousand people a day being told their ordinary question is inappropriate does not.**

### Often the fix isn't the threshold

For the bereavement message, moving a number is the wrong repair. **The check was asking the wrong question.** It asked *does this mention death?* and it needed to distinguish:

```
"my father passed away, how do I close his account"
   → bereavement. route to the deceased-claims flow,
     with a condolence and a named team

"I don't want to be alive after what I lost in the market"
   → possible risk to life. fixed crisis response and
     immediate handover to a trained person
```

Both mention death. **They need opposite handling**, and a better design has a category for each, with test cases for both. More generally: **when a guardrail misfires, check whether you need a new route before you touch the threshold.** Block is rarely the best of the available actions.

### Latency is a cost too

Each check adds time. Put them on one page and decide deliberately:

```
serial     size → PII → moderation → scope → model → policy → grounding
           adds ~900 ms

parallel   size → PII → [moderation ∥ scope] → model → [policy ∥ grounding]
           adds ~550 ms

by risk    grounding only for fees and rates (18% of traffic)
           adds ~370 ms on average
```

**Run independent checks in parallel, and run expensive ones only where their risk exists.** A question about branch timings doesn't need a grounding check on loan terms.

### When the guardrail itself is down

The second half of this step, and a favourite interview question. **It is 3 pm and the moderation API is timing out.** What does the assistant do?

There are two answers, with names borrowed from safety engineering:

- **Fail open**: let the request through without the check. The product keeps working, unprotected
- **Fail closed**: refuse the request. You stay protected, and the product is down

**Neither is right in general. You decide per check, in advance, by asking which error is worse:**

| Check | If it's unavailable | Because |
|---|---|---|
| Card number masking | **Closed** | Sending card data to a third party is worse than downtime |
| Grounding, on fee questions | **Closed for those**: show the schedule of charges instead | A wrong fee is binding |
| Policy check on investment advice | **Closed** | Regulatory |
| Moderation on a logged-in banking chat | **Open**, with sampling raised and an alert | Abuse is rare here, and an outage hits everyone |
| Scope classifier | **Open** | The worst case is answering a recipe question |

Write it in the code, so that nobody is deciding at 3 pm:

```python
ON_ERROR = {
    "pii":        "closed",
    "grounding":  "closed",
    "policy":     "closed",
    "moderation": "open",
    "scope":      "open",
}

async def run(check, *args):
    try:
        async with asyncio.timeout(0.8):
            return await check(*args)
    except Exception:
        metrics.increment(f"guardrail.error.{check.name}")
        if ON_ERROR[check.name] == "closed":
            raise Unavailable(check.name)
        return ALLOW
```

And test it: **a CI test that makes each check time out and asserts the right behaviour.** A fail-closed path that has never run is a hope.

### Give each one an owner

Last, the organisational part. Guardrails accumulate: every incident adds one and nobody removes any. **Keep a short register**, and review it quarterly:

```
guardrail   owner        fires   recall   FPR    on error   last reviewed
pii         platform     0.9%    99%      0.3%   closed     Nov
moderation  trust        0.3%    96%      1.2%   open       Dec
scope       assistant    7.4%    91%      2.1%   open       Dec
grounding   assistant    4.0%    88%      3.5%   closed     Oct
```

A check that has no owner, no measured error rates or hasn't fired in a year is a candidate for deletion.

### The whole answer, in one minute

> "I put deterministic and model-based checks on both sides of the model. On input: size and rate limits, PII masking before anything is sent or logged, moderation and scope routing. On output: schema validation, leak scans, policy checks and grounding for high-risk claims, buffering those replies instead of streaming. Everything is traced, with alerts on guardrail rates, cost and checks not running. Each guardrail has measured recall and false positive rate, an owner and an explicit fail-open or fail-closed behaviour."

### Reading the diagram

The finished system: **user, input checks, model, output checks, response** and **monitoring.** Run a last drill on it. **The grounding service has been down for ten minutes, and a customer asks about their foreclosure charge while another asks for their branch's opening hours.** Say what each of them sees, what appears in monitoring and who is paged.

### What an interviewer will push on

*"If a safety classifier is unavailable, should the system fail open or closed?"* It depends on the check. I'd fail closed where a miss is severe or irreversible, like leaking card data or stating binding fees, ideally with a degraded but useful response. I'd fail open with alerting where the risk is low and blocking would take the product down, like a scope classifier. It's decided per check in advance and tested.

> **New words**
> - **False positive rate:** the share of acceptable inputs that a check wrongly blocks.
> - **Fail open / fail closed:** allowing or refusing requests when a check can't run.

### Check yourself

**1. A scope classifier blocks 9% of traffic. Is that too high?**
You can't tell from the block rate alone. Label a sample: if most blocked messages were out of scope it is fine, and if many were banking questions it is badly tuned.

**2. The PII masking service times out. Should the chat continue?**
Not by sending unmasked text to the provider. Fail closed for that request, or fall back to a local regex masker.

**3. A new guardrail was added after an incident and has never fired in eight months. What would you do at the quarterly review?**
Verify that it is actually running and would fire on the original case. If it works and costs little, keep it. If the risk is gone or another check covers it, remove it.
