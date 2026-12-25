## 1
### The model doesn't choose anything

Here is a fact that surprises people when it first lands. **A language model never picks a word.**

Give it the text *"The request was slow because of the"*, and what comes out of the network is a list: a probability for every token in its vocabulary, all 100,000 of them.

```
"The request was slow because of the"

token         probability
" cache"         0.41   ████████████████
" database"      0.27   ███████████
" network"       0.15   ██████
" query"         0.09   ████
" weather"       0.01   ▌
" banana"        0.0000
... 99,994 more  0.07
                 ────
                 1.00
```

That list is the entire output. **Turning it into one actual token is done by ordinary code, after the model has finished.** That code is called the **decoder** or **sampler**, and how it chooses is a setting that you control.

This lesson is about that choice. It is small, it is easy to understand completely and it explains a good deal of what people find mysterious about LLMs, starting with *why do I get a different answer every time?*

### Option 1: always take the top one

The obvious rule. Look at the list, take the largest. This is **greedy decoding.**

```python
import numpy as np

def greedy(probs):
    return int(np.argmax(probs))     # " cache"
```

It has a real virtue: **it is predictable.** The same input gives the same output. For pulling an invoice number out of a document, that is exactly what you want.

Now ask it to write something. *"Write a paragraph about monsoon in Kerala."*

> The monsoon in Kerala is a beautiful time of the year. The monsoon brings rain to the state. The rain is important for the state. The state is known for its beautiful monsoon. The monsoon in Kerala is a beautiful time of the year.

**It is flat, and then it loops.** The reason is mechanical. After *"The monsoon"*, the most likely continuation leads to a sentence, which leads back to *"The monsoon"*, where the most likely continuation is the same as last time. **A deterministic rule that returns to a previous state will repeat forever.**

There is a deeper reason too. **Good writing is not made of the most probable word at every point.** A person writing about the monsoon says that the air smells of wet laterite, which is nobody's top prediction.

### Option 2: roll the dice

The other obvious rule: **pick randomly, in proportion to the probabilities.** *Cache* 41% of the time, *database* 27%, *network* 15%. This is **sampling.**

```python
def sample(probs, rng):
    return int(rng.choice(len(probs), p=probs))
```

Picture a roulette wheel on which each token owns a slice as wide as its probability:

```
0.0                                                   1.0
 ├────── cache ──────┼─── database ───┼─ network ─┼q┼─┤
                     0.41             0.68        0.83
                ▲
                spin lands at 0.33  →  " cache"
```

Run it five times:

```
run 1   The request was slow because of the cache
run 2   The request was slow because of the database
run 3   The request was slow because of the cache
run 4   The request was slow because of the network
run 5   The request was slow because of the weather
```

**This is why you get a different answer each time.** Nothing changed in the model. The dice did.

It reads much more naturally and doesn't get stuck. And look at run 5. **One time in a hundred, it says weather.**

### Why one bad token matters so much

A 1% chance of a silly word sounds harmless. Two things make it worse.

**The dice are rolled for every token.** A 500-token answer is 500 rolls. And while each unlikely token is unlikely, there are tens of thousands of them, and **together the long tail can hold several percent of the probability.** Suppose 2% of rolls land on something poor:

```
chance of no poor token in an answer

  20 tokens   0.98²⁰   =  67%
 100 tokens   0.98¹⁰⁰  =  13%
 500 tokens   0.98⁵⁰⁰  =   0.004%
```

**And there is no going back.** Once *weather* has been chosen, it is part of the input. The model now has to continue a sentence that says the request was slow because of the weather, **and it will, fluently**, explaining that humidity affects the data centre. One unlucky roll can derail the rest of the answer.

### So we want something between

The two rules mark out a spectrum:

| | **Greedy** | **Pure sampling** |
|---|---|---|
| Same answer twice? | Yes | No |
| Varied writing | No | **Yes** |
| Gets stuck in loops | **Yes** | Rarely |
| Occasionally says something absurd | No | **Yes** |
| Right for | Extraction, classification | Nothing, on its own |

What we would like is a way to say **how adventurous to be.** There are three settings that do it, and they are the next step.

### A note on "deterministic"

One practical warning, because it causes confused bug reports. **Even greedy decoding on a hosted API is not perfectly reproducible.** Floating-point arithmetic on a GPU can differ in the last digits depending on what other requests were batched with yours, and when two tokens are nearly tied, that is enough to flip the choice.

So **don't write a test that asserts an exact string from an LLM.** Assert properties: it parses, it contains the order number, it is under 300 characters.

### Reading the diagram

Two things in the picture: the **next-token distribution**, and what greedy does with it, **greedy → ' cache'.** Cover the second and say what pure sampling would do with the same distribution over 100 requests: roughly how many times each of the top three tokens appears.

### What an interviewer will push on

*"Why does an LLM give different answers to the same prompt?"* The model outputs a probability distribution over the next token and the decoder typically samples from it. Each sampled token conditions the rest, so small differences compound. Greedy decoding removes the sampling, though batching and floating-point effects can still cause occasional differences on hosted systems.

> **New words**
> - **Decoding:** the procedure that turns a model's next-token probabilities into an actual token.
> - **Greedy decoding:** always selecting the most probable token.
> - **Sampling:** selecting a token at random according to the probabilities.

### Check yourself

**1. The distribution is A 0.6, B 0.3, C 0.1. What does greedy return over 10 runs, and what does sampling return?**
Greedy returns A ten times. Sampling returns A about six times, B about three and C about once.

**2. Why does greedy decoding tend to loop?**
It is deterministic, so if generation returns to a context it has effectively been in before, it makes the same choices and produces the same text again.

## 2
### Three knobs

Open any LLM playground and you'll see sliders: **temperature, top-p**, sometimes **top-k.** Many people move them by superstition. All three are simple, and after this step you'll know exactly what each does, because we'll compute them.

We'll use one small distribution throughout. The model is completing *"Our new office is in"*:

```
Bengaluru   0.60
Pune        0.25
Hyderabad   0.10
Narnia      0.05
```

### Temperature: how much to favour the favourite

**Temperature reshapes the whole distribution before you sample from it.** It takes the model's raw scores, the logits, and divides them by a number T before the softmax.

```python
def with_temperature(logits, T):
    z = logits / T
    e = np.exp(z - z.max())
    return e / e.sum()
```

What that does to our four cities:

| | **T = 0.2** | **T = 0.7** | **T = 1** | **T = 1.5** |
|---|---:|---:|---:|---:|
| Bengaluru | **98.7%** | 73% | 60% | 48% |
| Pune | 1.2% | 21% | 25% | 27% |
| Hyderabad | 0.01% | 5% | 10% | 15% |
| **Narnia** | ~0% | **2%** | **5%** | **10%** |

Read across the last row. **As temperature goes up, Narnia becomes more likely.** That is the trade, in one row.

- **Low T sharpens.** The leader takes nearly everything. At T → 0, it is greedy decoding
- **T = 1 leaves the model's own probabilities alone**
- **High T flattens.** The options move towards equal. More variety, more nonsense

A useful way to hold it: **temperature is how much the runners-up are taken seriously.**

### Top-k: only consider the best k

Temperature never removes anything. Narnia is always possible. **Top-k removes things**: keep the k most likely tokens, delete the rest, rescale what's left to add up to 1.

```
top-k = 2

Bengaluru   0.60   keep   →  0.60 / 0.85  =  0.71
Pune        0.25   keep   →  0.25 / 0.85  =  0.29
Hyderabad   0.10   drop   →  0
Narnia      0.05   drop   →  0
```

It works, and it has an awkward property: **k is fixed, while the model's confidence isn't.** Look at two different moments:

```
"The capital of France is"        "My favourite food is"

Paris     0.99                    biryani   0.08
a         0.004                   pizza     0.07
located   0.003                   dosa      0.06
the       0.001                   pasta     0.05
                                  ... 40 more good options

k = 40 keeps 39 bad tokens        k = 2 throws away
                                  dozens of fine ones
```

No single k is right for both.

### Top-p: keep as many as it takes

**Top-p**, also called **nucleus sampling**, fixes that. Sort the tokens by probability and **keep adding them until their total reaches p.** Drop the rest.

```
top-p = 0.90, on our cities

token       prob   running total
Bengaluru   0.60   0.60           keep
Pune        0.25   0.85           keep, still under 0.90
Hyderabad   0.10   0.95           keep, this one crosses 0.90
Narnia      0.05   ────           DROP
```

Narnia is gone. Now apply the same p = 0.90 to the two moments above. For *the capital of France*, **Paris alone is already 0.99, so one token is kept.** For *my favourite food*, it takes dozens of tokens to reach 0.90, **so dozens are kept.** The cut-off adapts to how sure the model is.

```python
def top_p(probs, p=0.9):
    order = np.argsort(-probs)
    csum  = np.cumsum(probs[order])
    keep  = order[: np.searchsorted(csum, p) + 1]
    out = np.zeros_like(probs)
    out[keep] = probs[keep]
    return out / out.sum()
```

### Side by side

| Knob | Does | Can remove a token entirely? | Adapts to confidence? |
|---|---|:---:|:---:|
| **Temperature** | Sharpens or flattens | No | No |
| **Top-k** | Keeps the k best | **Yes** | No |
| **Top-p** | Keeps the best until they sum to p | **Yes** | **Yes** |

They are applied in sequence: temperature first, then the cut, then the dice.

```
logits ──▶ ÷ T ──▶ softmax ──▶ top-k / top-p ──▶ sample
```

### What to actually set

The callout has the working answer. Expanded:

| Task | Temperature | Top-p | Because |
|---|:---:|:---:|---|
| Extract fields from an invoice | **0** | — | There is one right answer |
| Classify a ticket | **0** | — | Same input should give the same label |
| Generate SQL or code | 0 – 0.3 | 1 | Correctness over flair |
| Answer a support question | 0.3 – 0.5 | 0.9 | Natural, and not inventive |
| Draft a marketing email | **0.8** | 0.9 | Variety is the point |
| *"Give me 20 names for a chai brand"* | **1.0** | 0.95 | You want the unobvious ones |

Two pieces of advice that go with the table. **Change one knob at a time**: most providers suggest adjusting temperature *or* top-p. And check whether your model accepts them at all, since **a number of newer models, reasoning models especially, fix these settings or reject them.**

### Temperature is not a truth dial

The most common misunderstanding, and worth heading off. **Lowering the temperature does not reduce hallucination in any fundamental way.**

If the model believes, at 70%, that a function called `requests.fetch_json` exists, then temperature 0 **will produce `requests.fetch_json` every single time.** Low temperature gives you the model's most likely answer, reliably. It does nothing about whether that answer is true.

### Reading the diagram

Three distributions, side by side: **T = 0.2, T = 0.7 and T = 1.5.** They are the columns of the first table, drawn as bars. For each, say which task you would use it for. Then read the change lines, **temperature 0 → 0.7** and **+ top-p 0.9**, and explain what the second adds that the first alone doesn't give you.

### What an interviewer will push on

*"What do temperature and top-p do?"* Temperature divides the logits before softmax, sharpening the distribution below 1 and flattening it above. Top-p truncates to the smallest set of tokens whose cumulative probability reaches p, so the candidate set shrinks when the model is confident and grows when it isn't. I'd use temperature near 0 for extraction and classification and around 0.7 to 1 for creative output.

> **New words**
> - **Temperature:** a divisor applied to logits that controls how concentrated the sampling distribution is.
> - **Top-k:** sampling only from the k most probable tokens.
> - **Top-p (nucleus):** sampling only from the most probable tokens whose probabilities sum to at least p.

### Check yourself

**1. The probabilities are 0.5, 0.3, 0.15, 0.05. Which tokens survive top-p = 0.8?**
The first two. They sum to exactly 0.8.

**2. A colleague sets temperature to 0 to stop the model inventing API methods. Will it work?**
Not reliably. If the invented method is the model's most likely completion, temperature 0 produces it every time. Provide the real documentation or validate the output.

## 3
### One in fifty

Now we leave the playground and put a model inside a system.

You work on an expense app. An employee photographs a restaurant bill, OCR turns it into text and an LLM is asked to pull out two fields. The prompt says:

> Return the vendor and the total as JSON.

You try it. It returns:

```json
{"vendor": "Saravana Bhavan", "total": 842.50}
```

Perfect. You try it ten more times: perfect. You ship it. **The code after it is one line:**

```python
data = json.loads(response)
```

### Then production

At 20,000 receipts a day, you see everything the model can do. A sample from the error log:

```
Sure! Here's the information you asked for:
{"vendor": "Saravana Bhavan", "total": 842.50}
```

A friendly sentence first. **`json.loads` throws.**

````
```json
{"vendor": "Truffles", "total": 1260}
```
````

Wrapped in a markdown code fence. **Throws.**

```
{"vendor": "MTR", "total": 415.00,}
```

A trailing comma. Valid in JavaScript. **Throws.**

```
{"vendor": "Empire", "total": "₹1,380"}
```

This one parses. And `total` is a string with a rupee sign and a comma. **It throws three functions later, in the code that sums the month.**

```
{"merchant_name": "Koshy's", "amount_due": 960}
```

Parses perfectly. **The keys are different.** `data["total"]` is a `KeyError`.

### The arithmetic of "usually works"

The metric on this step says **98% valid.** Ninety-eight percent sounds like an A. At scale:

```
20,000 receipts a day × 2%  =  400 failures a day
```

**Four hundred employees a day whose reimbursement doesn't go through.** And it compounds. If a workflow chains five model calls that each parse 98% of the time:

```
0.98⁵  =  0.90     one workflow in ten fails
```

This is a general lesson about LLMs in systems: **a success rate that is delightful in a chat window can be unacceptable as a component.**

### Why it happens

It follows directly from step 1. **The output is sampled, token by token, from a distribution.** At the very first token, the model's probabilities might be:

```
'{'     0.97     start the JSON
'Sure'  0.02     be friendly first
'```'   0.01     start a code block
```

`{` is very likely. **It is not certain.** Nothing in the machinery knows that a program is going to parse this. The model has a strong tendency to produce JSON, and a tendency is a probability.

### First responses, and how far they get

Most teams go through the same sequence.

**Ask more firmly.** *Return ONLY valid JSON. No preamble. No markdown. This is critical.* It helps: perhaps 98% becomes 99.2%. **It is still 160 failures a day.**

**Show an example** of the exact output. Helps again, especially with key names.

**Clean up the output.** Strip code fences, find the first `{` and the last `}`:

```python
def extract_json(s):
    start, end = s.find("{"), s.rfind("}")
    return json.loads(s[start : end + 1])
```

Fixes the first two failures from the log. Does nothing for the trailing comma, the string total or the wrong keys.

**Validate and retry.** This is the respectable version: check against a schema, and on failure, send the error back and ask again.

```python
from pydantic import BaseModel, ValidationError

class Receipt(BaseModel):
    vendor: str
    total: float

def extract(text, tries=3):
    error = ""
    for _ in range(tries):
        raw = llm(PROMPT + text + error)
        try:
            return Receipt.model_validate_json(raw)
        except ValidationError as e:
            error = f"\nYour last reply was invalid: {e}"
    raise ExtractionFailed(text)
```

This works well, and it is a reasonable thing to ship. Know what it costs:

| | Effect |
|---|---|
| Failure rate | 2% → perhaps 0.1% |
| Cost | About +2 to 3% |
| **Latency** | **The unlucky requests take two or three times as long. Your p99 is now two round trips** |
| Guarantee | **None.** Twenty a day still fail |

### What would actually solve it

Look at the shape of the problem again. We are **letting the model produce anything, and then checking afterwards** whether what it produced was allowed.

But we control the sampler. At the moment of choosing the first token, **we know that only `{` can begin a valid answer.** Why is `Sure` even on the roulette wheel?

That thought is the next step.

### Don't forget the boring paths

Before leaving this step, two cases that any version of this feature needs, and that interviewers like to hear:

- **The answer was cut off.** If generation hits `max_tokens`, you get half a JSON object. APIs report this as a finish or stop reason. **Check it before parsing**
- **The receipt has no total.** It's a photo of a cat. If the schema demands a number, the model will supply one. **Give it a legitimate way out**, such as `total: null` or a `readable: false` field, or it will invent ₹0 or worse

### Reading the diagram

Left to right: the **model**, its output **Sure! {"vendor": …,}** and the **JSON parser.** There are **two separate defects in that one output string.** Find both. Then look at the metric, **valid 98**, and convert it into failures per day for a system you have worked on.

### What an interviewer will push on

*"An LLM extraction step returns invalid JSON 2% of the time. What do you do?"* Use the provider's structured output or schema-constrained decoding if available, which fixes syntax at the source. Regardless, validate against a schema, check the stop reason for truncation, allow null for missing fields and route persistent failures to a dead-letter queue or human review. I'd track the failure rate as a metric.

> **New words**
> - **Schema:** a description of the expected fields and their types.
> - **Stop (finish) reason:** the field in an API response saying why generation ended, such as completion or hitting the token limit.
> - **Dead-letter queue:** a place where items that repeatedly fail processing are kept for inspection.

### Check yourself

**1. A pipeline makes four LLM calls in sequence, each valid 97% of the time. How often does the whole pipeline succeed?**
About 89%: 0.97⁴.

**2. Parsing fails only on your longest documents, always with "unexpected end of input". What do you check first?**
Whether generation is hitting the max output token limit. Check the stop reason and raise the limit or shrink the output.

## 4
### Take the wrong answers off the wheel

The previous step ended on the idea. We control the roulette wheel. **So before each spin, remove every slice that would make the output invalid.**

That is the whole technique. It is called **constrained decoding**, and it turns *usually valid* into *always valid.*

### Watch it happen

The required output is `{"vendor": <string>, "total": <number>}`. Follow it token by token.

**Token 1.** What may start a JSON object? Only `{`.

```
model's probabilities       after masking
  '{'     0.97                '{'     1.00   ◀── only option
  'Sure'  0.02                'Sure'  0
  '```'   0.01                '```'   0
```

The friendly preamble is now **impossible.** It hasn't been discouraged. Its probability is zero.

**Later, after `"total": `.** The schema says a number comes next.

```
model's probabilities       after masking
  '842'   0.71                '842'   0.89
  '"'     0.18                '"'     0       ◀── would start a string
  '₹'     0.02                '₹'     0       ◀── not a number
  '84'    0.09                '84'    0.11
```

`"₹1,380"` can no longer happen.

**After the last value.** A comma would promise another field, and there are no more fields. **Only `}` is allowed.** The trailing comma is gone too.

Notice the division of labour. **The mask decides what is permitted. The model still decides which permitted token is best.** It still reads the receipt and chooses 842.

### How the mask is computed

The schema is compiled into a **state machine**: a description of where you are in the document and what may come next.

```
 start ──'{'──▶ key "vendor" ──':'──▶ string ──','──┐
                                                    │
 done ◀──'}'── number ◀──':'── key "total" ◀────────┘
```

At each step, the engine looks at the current state, works out which vocabulary tokens are legal and sets the logits of all the others to minus infinity.

```python
def constrained_step(logits, state):
    allowed = state.allowed_token_ids()
    masked = np.full_like(logits, -np.inf)
    masked[allowed] = logits[allowed]
    token = sample(softmax(masked))
    state.advance(token)
    return token
```

Real implementations precompute a lot of this, so **the overhead per token is usually negligible.** There is often a one-off cost to compile a new schema, which is cached afterwards.

### Using it

You rarely implement this. APIs expose it as **structured outputs.** With a Pydantic model, it looks roughly like this:

```python
from pydantic import BaseModel

class Receipt(BaseModel):
    vendor: str
    total: float | None

resp = client.messages.parse(
    model=MODEL,
    max_tokens=300,
    messages=[{"role": "user", "content": text}],
    output_format=Receipt,
)
receipt = resp.parsed_output      # a Receipt instance
```

(Parameter names differ between providers and SDK versions, so check the current docs.) Self-hosted engines such as vLLM and llama.cpp support the same idea with a JSON schema or a grammar.

### The names you'll see

| Name | What it usually guarantees |
|---|---|
| **JSON mode** | The output is *some* valid JSON. **Keys and types are up to the model** |
| **Structured outputs** | The output matches **your schema** |
| **Strict tool calling** | The arguments to a tool call match the tool's schema |
| **Grammar-constrained** | The output matches any grammar you write: SQL subset, a date format, one of five words |

The first two are easily confused. **JSON mode would have allowed `{"merchant_name": ..., "amount_due": ...}`.** You almost always want the second.

A small favourite from the last row: for a classifier, **constrain the output to one of `billing`, `refund`, `technical`, `other`.** No parsing, no *"I think this is probably a billing issue"*, and it is fast.

### Valid is not correct

Now the callout, which is the most important part of the step. Here is an output that passes every constraint:

```json
{"vendor": "Saravana Bhavan", "total": 8425.0}
```

Perfect JSON. Right keys. Right types. **The bill was for ₹842.50.** The model dropped a decimal point, and your app is about to reimburse ten times the amount.

**Constrained decoding guarantees the shape. It says nothing about the values.** So there is a second layer of checking, and it is ordinary code that knows your domain:

```python
def check(r: Receipt, text: str, policy):
    problems = []
    if r.total is None:
        problems.append("no total found")
    elif r.total <= 0:
        problems.append("total is not positive")
    elif r.total > policy.auto_approve_limit:
        problems.append("above auto-approve limit")
    elif f"{r.total:.2f}" not in text.replace(",", ""):
        problems.append("total does not appear in bill")
    return problems
```

The last rule is a good pattern to know. **For extraction, check that the extracted value actually occurs in the source.** It catches invented numbers cheaply.

### A layered design

So the production version of this feature has four layers, and you can draw them in an interview:

```
receipt text
     │
     ▼
1. constrained decoding      shape is guaranteed
     │
     ▼
2. semantic validation       values make sense
     │
     ├── all good    ──▶  auto-approve
     ├── suspicious  ──▶  3. human review queue
     └── unreadable  ──▶  4. ask the user to retake the photo
```

### Two costs to know

- **Constraining can hurt reasoning.** If the schema's first field is the final answer, you have forced the model to answer before it has worked anything out. **Put a `reasoning` field first**, or let the model think before the structured part
- **A forced schema forces an answer.** If `total` must be a number, a photo of a cat will have a total. **Always include a legitimate way to say "not present"**

### Reading the diagram

A new box has appeared between the model and its output: **grammar mask, only valid tokens.** The output is now `{"vendor":"Acme","total":42.5}`, going into the same **parser.** Note where the fix sits: **before the output exists**, where the retry loop from the last step sat after it. Then read the metric, **valid 100**, and say what that 100 does not promise.

### What an interviewer will push on

*"How do structured outputs work, and are they enough?"* The schema is compiled into a grammar or state machine, and at each decoding step tokens that would violate it are masked out before sampling, so the output is guaranteed to parse and match the schema. They don't guarantee correct values, so I'd still validate semantics, allow nulls and send low-confidence cases to review.

> **New words**
> - **Constrained decoding:** restricting sampling at each step to tokens that keep the output valid under a schema or grammar.
> - **Grammar:** a formal description of which strings are allowed.
> - **Semantic validation:** checking that values make sense for the domain, beyond their format.

### Check yourself

**1. You enable JSON mode and still get `KeyError: 'total'` sometimes. Why?**
JSON mode only guarantees valid JSON. Use structured outputs with your schema so the keys are enforced.

**2. A schema is `{"approved": bool, "reasoning": string}`. What would you change?**
Put `reasoning` first. Otherwise the model must commit to a decision before it has generated any of its working.

## 5
### Why is it typing so slowly?

Watch a model write a long answer and it arrives at perhaps 40 tokens a second. You have rented one of the most powerful processors ever built. **Why is it typing?**

The answer comes from the transformers lesson, and it leads to one of the cleverest tricks in the field.

### The bottleneck

To produce **one** token, the GPU must read **every weight in the model** out of its memory. For a 70B model, that is 140 GB.

```
read 140 GB of weights     ~ 40 ms
do the arithmetic          ~  3 ms
                           ───────
one token                  ~ 40 ms   →  about 25 tokens/s
```

**The arithmetic units are idle most of the time.** They are waiting for weights to arrive. And the next token can't be started until this one is chosen, because it is an input. So a 400-token answer is 400 trips through all 140 GB, one after another.

Now notice something odd. **If the GPU is reading all the weights anyway, processing five tokens costs almost the same as processing one.** The read dominates, and there is arithmetic capacity to spare. That is why prefill can get through a 2,000-token prompt quickly.

If only we knew the next five tokens in advance, we could check them all in one pass. We don't know them. **But we could guess.**

### The senior and the junior

Think of how a law firm drafts a contract. **A senior partner who writes every word themself is slow and expensive.** So a junior drafts a paragraph, quickly. The partner reads it, which is much faster than writing it, accepts the sentences that are right and rewrites from the first one that isn't.

**Speculative decoding is exactly this.** Two models:

- **A draft model**: small, perhaps 1B parameters. Fast, and often right about ordinary text
- **The target model**: the big one whose output you actually want

### One round, step by step

The text so far is: *To restart the service, run*

**1. The draft model guesses the next five tokens**, one at a time. It's small, so this takes a few milliseconds.

```
draft:   systemctl   restart   nginx   and   wait
```

**2. The target model checks all five in a single pass.** One read of the 140 GB. For each position it computes what it would have produced there.

```
draft    target says
─────────────────────
systemctl   ✓ agree
restart     ✓ agree
nginx       ✓ agree
and         ✓ agree
wait        ✗ I'd say "check"
```

**3. Keep everything up to the first disagreement, and take the target's token there.**

```
accepted:  systemctl restart nginx and check
```

**Five tokens for one pass of the big model**, where it would have taken five passes. The remaining draft is discarded and the next round starts from *check.*

In pseudocode:

```python
def speculate(text, k=5):
    guess  = draft.generate(text, k)       # cheap
    target_says = big.verify(text, guess)  # ONE big pass

    out = []
    for g, t in zip(guess, target_says):
        out.append(t)
        if g != t:                  # first disagreement
            break
    return out
```

### The part that sounds too good

Read step 3 again. **Every token that is kept is a token the big model agreed to.** Where they differ, the big model's choice wins.

So this is not an approximation. **You get the output of the big model, faster.** For greedy decoding, that means the identical text. With temperature, the accept rule is a slightly cleverer probabilistic one, **and it provably gives the same distribution as sampling from the big model directly.**

That is unusual. Nearly every speed-up in this field trades away some quality. This one doesn't.

### How much faster?

It depends on one number: **how often the draft is right.** With a draft of 5 tokens, roughly:

| Draft accuracy | Tokens per big pass | Typical for |
|---:|---:|---|
| 90% | ~4.7 | Code with lots of boilerplate, quoting a document back |
| 80% | ~3.7 | Ordinary prose |
| 60% | ~2.3 | Technical writing |
| **30%** | **~1.4** | **Unpredictable text, high temperature. Barely worth it** |

After the cost of running the draft model, **2 to 3× in practice** is a fair expectation on suitable traffic.

The intuition for when it works: **a lot of text is easy.** After *`for i in range(len(`*, you don't need 70 billion parameters to know what comes next. Speculative decoding spends the big model's time on the hard tokens.

### When it doesn't help

- **A heavily loaded server.** The trick uses spare arithmetic capacity. If the GPU is already batching 64 users and its compute is busy, **there is nothing spare**, and it can reduce total throughput
- **A badly matched draft model.** It must use the same tokenizer and predict similar text
- **Very short outputs.** A classifier that returns one word has nothing to speed up

So the one-line summary: **it improves latency for a single request, and it is most valuable when traffic is light or latency is what you're selling.**

### The other end: strategies that cost more

While we are on decoding and latency, two techniques that go the opposite way, spending compute to get better output:

| Technique | What it does | Cost | Where you still see it |
|---|---|---|---|
| **Best-of-n** | Generate n complete answers, pick one with a scorer or tests | **n×** | Code generation with tests |
| **Beam search** | Keep the k most probable partial sequences as you go | k× | **Translation, speech recognition.** Rare in chat, where it produces bland text |

In a design review, the important thing about both is that they **multiply the bill**, so they belong on the requests that justify it.

### A checklist for "make it faster"

Put the module so far together. When someone asks you to reduce the latency of an LLM feature, go down this list, roughly in order of effort:

1. **Stream the response.** Nothing is faster, and it feels five times better
2. **Ask for fewer output tokens.** Decode time is proportional to them
3. **Shorten or cache the prompt.** That is time to first token
4. **Use a smaller model** where an eval says it is good enough
5. **Turn on speculative decoding**, if you host the model
6. **Quantise, or buy faster hardware**

The first three need no ML knowledge at all, and often get most of the win.

### The whole answer, in one minute

> "A model outputs a probability distribution over the next token, and decoding chooses from it. Greedy takes the top token. Temperature sharpens or flattens the distribution and top-p cuts off the unlikely tail, so I use low temperature for extraction and higher for creative text. When a program consumes the output, I use schema-constrained decoding, which guarantees the shape, plus semantic validation for the values. For latency, generation is sequential and memory-bound, so speculative decoding has a small model draft tokens that the big model verifies in one pass, typically 2 to 3× faster with the same output distribution."

### Reading the diagram

The **draft model, small and fast**, sends **5 proposed tokens** to the **target model, which verifies 5 at once**, and the result is **4 of 5 accepted.** Narrate the round: how many times did the big model read its weights, how many tokens came out and **where did the fifth token in the output come from?**

### What an interviewer will push on

*"How does speculative decoding speed up generation without changing the output?"* Decode is memory-bandwidth-bound, so verifying several tokens in one forward pass costs about the same as generating one. A small draft model proposes k tokens, the target model scores them all in one pass and accepts them up to the first rejection using a rule that preserves the target distribution. The gain depends on acceptance rate and spare compute.

> **New words**
> - **Speculative decoding:** generating with a small draft model and verifying its proposals in parallel with the large model.
> - **Acceptance rate:** the share of drafted tokens that the target model accepts.
> - **Beam search:** a decoding method that keeps several most-probable partial outputs and extends them in parallel.

### Check yourself

**1. In one round the draft proposes 4 tokens and the target disagrees at the second. How many tokens does the round produce?**
Two: the first draft token, plus the target model's own token at the second position.

**2. Why can speculative decoding hurt on a server running at very large batch sizes?**
At large batches the GPU is already compute-bound, so verifying extra tokens that may be rejected takes capacity away from other requests.

**3. Your feature returns a single label such as "spam". Would you add speculative decoding?**
No. There is almost nothing to generate. Time goes to prefill, so shorten or cache the prompt, or use a smaller model.
