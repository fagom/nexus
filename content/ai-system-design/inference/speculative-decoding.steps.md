## 1
### Predict the next word, expensively

A developer asks their coding assistant to rename a field in a function. The model starts writing the new version of the file, and it writes:

```python
    for order in orders:
        if order.
```

What comes next? You know. It is almost certainly `status`, because that is what the old version said and nothing about the task changes it. **You could have typed it before the model did.**

And yet, to produce that one highly predictable token, a 70-billion-parameter model is about to read **140 GB from memory and spend 25 milliseconds.** Then it will do the same for `==`. Then for `"`. **It spends exactly as long on a bracket as it would on the key insight of a proof.**

This lesson is about a trick that removes most of that waste, without changing the output at all.

### Why each token costs the same

Three facts from the inference basics lesson, which are all we need:

1. **Generation is sequential.** Token 2 takes token 1 as input, so it can't start until token 1 exists
2. **Each step reads all the weights.** Every parameter takes part in computing every token
3. **The read dominates.** For one sequence, moving 140 GB takes perhaps 150 times as long as the arithmetic

Put them together and generating a 300-token answer looks like this:

```
read 140 GB  ──▶  "for"       25 ms
read 140 GB  ──▶  " order"    25 ms
read 140 GB  ──▶  " in"       25 ms
read 140 GB  ──▶  " orders"   25 ms
    ...
read 140 GB  ──▶  ":"         25 ms
                              ─────
300 reads                     7.5 s
```

**42 terabytes read from memory, to write one function.**

### The observation

Now a fourth fact, and it is the one the trick is built on. **Because the read dominates, processing several tokens in one pass costs almost the same as processing one.**

You have seen the evidence already: prefill pushes 2,000 prompt tokens through the model in a fraction of a second. The arithmetic units have enormous spare capacity while the weights stream past.

```
one forward pass over

   1 token     25.0 ms
   2 tokens    25.3 ms
   5 tokens    26   ms
   8 tokens    27   ms
```

(Illustrative, at a small batch size.)

So here is the frustrating situation. **If we knew the next five tokens, we could run them through the model together, in 26 ms in place of 125.** But we can't know them, because producing them is the whole point.

### Unless we guess

Suppose somebody handed you a guess:

> *I bet the next five tokens are* `status`, ` ==`, ` "`, `paid`, `":`

**You could check all five in one pass.** Feed the text plus the five guesses into the model. At each position, the model computes what it would have produced there. Compare.

- If it agrees with all five, **you have five tokens for the price of one**
- If it agrees with three and disagrees at the fourth, **you have three tokens, plus the model's own choice for the fourth.** Still four for the price of one
- If it disagrees immediately, **you have the model's token for the first position**, which is exactly what a normal step would have given you

Read the third bullet again. **Even when the guess is completely wrong, you end the step no further back than before.** All you lost is the cost of making the guess and a sliver of extra compute.

So the problem has changed. We no longer need to produce tokens faster. **We need a cheap source of good guesses.** That is the next step.

### You know this pattern

If it feels familiar, it should. **A CPU does this at every `if` statement.** It doesn't wait to find out which way a branch goes. It predicts, executes ahead and discards the work if the prediction was wrong. That is *speculative execution*, and it is where the name of this technique comes from.

Optimistic concurrency control in a database has the same shape: **proceed on an assumption, validate at commit and redo if it was false.**

### What makes text guessable

It is worth building an intuition for this now, because it decides where the technique pays off. Think about how much of the following you could predict:

| The model is writing | How predictable |
|---|---|
| A file it is editing, where 90% is unchanged | **Extremely** |
| Boilerplate: imports, closing braces, JSON keys | **Very** |
| A summary that quotes the source document | Very |
| An ordinary explanation in English | Moderately |
| A poem about the sea, at temperature 1 | **Hardly at all** |

The top of that list is a large share of what coding assistants and document tools generate all day.

### Reading the diagram

Three boxes, and it is the baseline: **context**, into **target 70B, one token per pass**, out to the **result.** *Target* is the term for the big model whose output we actually want. Count how many times the middle box must run for a 300-token answer. The rest of the lesson is about making that number smaller.

### What an interviewer will push on

*"Why can speculative decoding speed up generation at all, if the big model still has to produce the output?"* Decode at small batch sizes is memory-bandwidth-bound, so a forward pass over several tokens costs about the same as over one. If a cheap process proposes the next k tokens, the big model can verify all of them in a single pass and emit several tokens per weight read.

> **New words**
> - **Target model:** the large model whose output distribution is the one we want.
> - **Speculative execution:** doing work ahead on a prediction and discarding it if the prediction is wrong.

### Check yourself

**1. A pass costs 25 ms for one token and 27 ms for five. If all five guessed tokens are accepted, how much time was saved compared with normal decoding, ignoring the cost of guessing?**
98 ms: 27 ms in place of 125.

**2. If every guess is wrong, does the output get worse?**
No. At the first mismatch the target model's own token is used, so the output is what it would have produced anyway.

## 2
### Who does the guessing?

We need something that can propose the next few tokens, **is much cheaper than the target model and is right a lot of the time.**

The answer is pleasingly obvious once it is said: **a small language model.**

### The junior and the senior

A newspaper has a senior editor who is very good and very expensive per minute. They could write the report on today's council meeting themself, word by word. **What actually happens is that a junior reporter drafts it in ten minutes and the editor reads it in two**, keeping the sentences that are right and rewriting from the first one that isn't.

The published article is to the editor's standard. **Most of the typing was done by somebody cheap.**

In speculative decoding, the junior is called the **draft model** and the editor is the **target model.**

### The numbers that make it work

Take a 1B model as the draft for our 70B target. Since decode time is roughly proportional to the bytes read:

```
                weights   time per token
target   70B    140 GB        25   ms
draft     1B      2 GB         1.5 ms
```

**The draft model can propose five tokens in about 7.5 ms**, less than a third of the cost of a single step of the big model.

### How it drafts

The draft model does ordinary autoregressive generation, one token after another. It is sequential too. It is just fast.

```python
def draft_tokens(draft, context, k=5):
    proposed, probs = [], []
    ctx = list(context)
    for _ in range(k):
        p = draft.next_token_probs(ctx)     # ~1.5 ms
        t = sample(p)
        proposed.append(t)
        probs.append(p)
        ctx.append(t)
    return proposed, probs
```

Notice that it returns the **probabilities** as well as the tokens. They will be needed in step 4.

### What makes a good draft model

Four requirements:

1. **Much smaller.** Something like 20 to 100 times. If drafting is half as expensive as the real thing, there is nothing to win
2. **The same tokenizer.** The target has to check the draft's tokens, so the two must split text into the same pieces
3. **Similar behaviour.** A draft from the same model family, trained on similar data, agrees far more often
4. **Fits in memory** beside the target. 2 GB next to 140 is no problem

### How good is good enough?

The draft doesn't need to be a good model. **It needs to agree with the target.** A 1B model that would give you a mediocre answer on its own can still predict 80% of the target's tokens, because **most tokens in most text are easy.**

Here is a way to see it. In this sentence, the words a small model would get right are plain and the ones it might miss are marked:

```
The order was delayed because the [warehouse] in [Bhiwandi]
was closed for [inventory], and it will now arrive on [Friday].
```

The connective tissue is free. **The content words are where the big model earns its keep**, and those are where the draft gets corrected.

### Other ways to guess

A separate small model is the classic approach. Since it means hosting and matching a second model, several alternatives have become popular:

| Method | Guesses come from | Good | Less good |
|---|---|---|---|
| **Draft model** | A small LLM from the same family | General, easy to reason about | A second model to run |
| **N-gram / prompt lookup** | **Text already in the context.** If the last three tokens appeared earlier, propose what followed them | **No model at all.** Excellent for code edits and quoting | Useless for novel text |
| **Medusa** | Extra small output heads added to the target, each predicting a token further ahead | One model to serve | The heads must be trained |
| **EAGLE** | A very light layer that reads the target's own hidden states | **High acceptance**, widely used | Must be trained per target |
| **Multi-token prediction** | Heads trained into the model from the start | Built in | Only if the model has them |

The second row is delightful, because it is so simple. When a model is rewriting a 200-line file to change one line, **the best predictor of the next tokens is the old file, which is sitting in the prompt**:

```python
def lookup_draft(tokens, n=3, k=8):
    tail = tokens[-n:]
    for i in range(len(tokens) - n - 1, -1, -1):
        if tokens[i : i + n] == tail:
            return tokens[i + n : i + n + k]
    return []
```

Six lines, no GPU, and on editing workloads it can accept most of what it proposes.

### How many to draft at once?

The length of the draft, **k**, is a tuning knob, and both extremes are bad:

- **k too small**, say 1, and you save almost nothing
- **k too large**, say 20, and you spend time drafting tokens that will be discarded, because **one miss invalidates everything after it**

With 80% agreement per token, the chance that the eighth guess is still relevant is `0.8⁸ ≈ 17%`. **Values of 3 to 8 are typical**, and some engines adjust k on the fly according to how recent guesses have fared.

### Reading the diagram

A new box sits between the context and the target: **draft 1B, guesses k = 5 tokens**, with an edge to the target labelled **5 draft tokens.** Note that **the context goes to both models.** Say why each of them needs it. Then estimate how long this round takes, using 1.5 ms per draft token and 26 ms for the target's pass.

### What an interviewer will push on

*"How would you choose a draft model?"* Something one to two orders of magnitude smaller than the target, with the same tokenizer and ideally the same family, since acceptance rate drives the speedup. For editing or summarisation workloads I'd try prompt-lookup drafting first because it needs no model, and for general traffic an EAGLE-style head or a small model, measured by acceptance rate on real requests.

> **New words**
> - **Draft model:** the cheap model that proposes tokens for the target model to verify.
> - **Prompt lookup decoding:** drafting by copying continuations of matching n-grams already present in the context.
> - **EAGLE / Medusa:** methods that attach small trained predictors to the target model to produce drafts.

### Check yourself

**1. Why must the draft and target models share a tokenizer?**
The target verifies the draft token by token, so the proposed tokens must mean the same thing to it.

**2. A feature translates short poems with high creativity settings. A second feature applies small edits to long config files. Which gains more?**
The config edits. Most of their output is copied from the context and is highly predictable.

## 3
### One round, in slow motion

We have guesses. Now the target model checks them, and this step follows a single round in full detail, because **once you have seen one round, you understand the technique.**

### The setup

The text so far is:

> *To restart the service, run*

The draft model has proposed five tokens:

```
  d1          d2         d3       d4     d5
"systemctl"  "restart"  "nginx"  "and"  "wait"
```

### One forward pass

We concatenate the text and all five guesses and run the target model **once.**

Now, a fact about transformers that makes this work. **A forward pass produces a next-token prediction at every position**, and because of the causal mask, the prediction at each position only sees what came before it. So one pass answers five questions simultaneously:

```
given                                      the target would say
─────────────────────────────────────────  ────────────────────
...run                                     "systemctl"
...run systemctl                           "restart"
...run systemctl restart                   "nginx"
...run systemctl restart nginx             "and"
...run systemctl restart nginx and         "check"
```

Look at the last column. **Each entry is exactly what the target would have produced if we had run it the slow way up to that point.** It is the same trick that lets training compute the loss at every position of a document in one pass.

### Compare

Now walk down the two lists together and stop at the first disagreement.

```
position   draft        target       
   1       systemctl    systemctl    ✓ accept
   2       restart      restart      ✓ accept
   3       nginx        nginx        ✓ accept
   4       and          and          ✓ accept
   5       wait         check        ✗ STOP. take "check"
```

The output of the round:

```
To restart the service, run systemctl restart nginx and check
                            └────────────────────────────┘
                              5 tokens, one target pass
```

**Four tokens from the draft, and the fifth from the target.** The next round starts from *check.*

### What if the miss had been earlier?

Suppose the target had wanted `service` at position 2:

```
position   draft        target
   1       systemctl    systemctl    ✓ accept
   2       restart      service      ✗ STOP. take "service"
   3       nginx        —            discarded
   4       and          —            discarded
   5       wait         —            discarded
```

Positions 3 to 5 are thrown away, **even if some of them looked right**, because they were predicted on the assumption that position 2 was *restart*, and it isn't. **The round yields two tokens.** Less good, and still twice a normal step.

### And if every guess is right?

There is a nice bonus. The pass also produced a prediction for **position 6**, after *wait*. If all five are accepted, **that one is free too**, so a perfect round yields **six tokens.**

So a round with k guesses always produces **between 1 and k + 1 tokens.** Never zero.

### In code

With greedy decoding, the whole algorithm is short:

```python
def speculative_step(target, draft, ctx, k=5):
    guess = draft.generate(ctx, k)

    # one pass: predictions after ctx and after each guess
    preds = target.predict_all(ctx + guess)[-(k + 1):]

    out = []
    for g, p in zip(guess, preds):
        if g == p:
            out.append(g)
        else:
            out.append(p)          # the target's correction
            return out
    out.append(preds[-1])          # all accepted: bonus token
    return out
```

### The KV cache needs care

One implementation detail that is worth a sentence in an interview. During verification, **keys and values are computed and cached for all five guessed tokens.** If only two survive, **the entries for the rest must be rolled back**, or later tokens would attend to text that was never generated. With a paged cache that is mostly a matter of moving a length pointer. The draft model has its own cache to roll back too.

### How many tokens per round, on average?

If each guess is accepted independently with probability **a**, and we draft **k**, the expected number of tokens per round is a geometric series:

```
E[tokens]  =  1 + a + a² + ... + aᵏ  =  (1 - aᵏ⁺¹) / (1 - a)
```

For k = 5:

| Acceptance rate | Tokens per target pass |
|---:|---:|
| 30% | 1.43 |
| 60% | 2.38 |
| **80%** | **3.69** |
| 90% | 4.69 |

And then the speedup, after paying for the draft. At 80%, with 25 ms tokens before and a round costing 7.5 ms of drafting plus 26 ms of verifying:

```
before   3.69 tokens × 25 ms   =  92 ms
after    7.5 + 26              =  34 ms
                                  ─────
speedup                           2.7×
```

**Text that streamed at 40 tokens a second now streams at about 110.**

### Reading the diagram

The diagram is the same shape as the last step, and the target's label now reads **one pass verifies all 5.** A change line has appeared: **+ draft and verify.** Walk an imaginary round through the boxes where the third guess is wrong: what goes along each edge, how many tokens reach the result and how many times the 70B model read its weights.

### What an interviewer will push on

*"How can the target model verify k tokens in one forward pass?"* A causal transformer outputs a next-token distribution at every position in the input, each conditioned only on earlier positions. Feeding the context plus k draft tokens therefore gives the target's prediction after each prefix in parallel. We accept drafts up to the first disagreement, take the target's token there and roll back the KV cache for the rejected positions.

> **New words**
> - **Verification pass:** the single target-model forward pass that scores all drafted tokens.
> - **Acceptance rate:** the probability that a drafted token is accepted by the target.

### Check yourself

**1. With k = 4, the draft's first three guesses match the target and the fourth doesn't. How many tokens does the round produce?**
Four: three accepted guesses and the target's token at the fourth position.

**2. Why are draft tokens after the first mismatch discarded even if they look right?**
They were generated conditioned on the mismatched token. Once that token changes, the predictions after it are for a different context.

## 4
### "So you let the small model write our output?"

You propose turning this on in production. A reviewer, reasonably, pushes back:

> *"Most of the tokens our users read will have been generated by a 1B model. We chose the 70B model for its quality. How is this not a quality regression?"*

It is the right question, and the answer is unusual for an optimisation. **The output distribution is mathematically identical to running the 70B model alone.** This step is why.

### With greedy decoding, it's obvious

Start with the easy case: the model always takes its most likely token.

Look at the acceptance rule from the previous step. **A drafted token is kept only if it equals the token the target would have chosen.** Otherwise the target's token is used.

So every token in the output, without exception, is the target's choice. **The draft never decides anything.** It only proposes, and a proposal that happens to be what the target wanted saves us a trip.

It is like a form with fields pre-filled. If you check every field and correct the wrong ones, **the submitted form is the same as if you had typed it all yourself.**

### With sampling, it needs one clever idea

Production traffic often runs at temperature above zero, where the target doesn't have one choice. It has probabilities, and samples from them. **"Accept if equal" would now be wrong.** Here is why, with two tokens.

Suppose at some position:

```
            target wants     draft proposes
"quick"         60%              90%
"fast"          40%              10%
```

If we simply accepted whatever the draft sampled, **the user would see *quick* 90% of the time.** The target wanted 60%. The draft's preferences would have leaked into the output.

The fix is an accept-or-reject rule that corrects for the difference. Let **p** be the target's probability of the proposed token and **q** the draft's:

1. **If p ≥ q, accept it.** The draft under-proposes this token or gets it about right
2. **If p < q, accept it with probability p / q.** The draft over-proposes it, so we let it through only part of the time
3. **If rejected, sample a replacement from the tokens the draft under-proposed**, in proportion to `max(0, p − q)`

### Check that it works

Run it on the example and count.

**The draft proposes *quick* 90% of the time.** For *quick*, p = 0.6 and q = 0.9, so it is accepted with probability 0.6/0.9 = two thirds.

```
proposed "quick"  90%
    accepted      90% × 2/3  =  60%    ──▶  output "quick"
    rejected      90% × 1/3  =  30%    ──▶  resample: "fast" is the
                                            only under-proposed token
                                            ──▶  output "fast"
```

**The draft proposes *fast* 10% of the time.** For *fast*, p = 0.4 ≥ q = 0.1, so it is always accepted.

```
proposed "fast"   10%  ──▶  output "fast"
```

Add up what the user sees:

```
"quick"   60%
"fast"    30% + 10%  =  40%
```

**60 and 40. Exactly the target's distribution**, although the draft wanted 90 and 10. That isn't a coincidence of the numbers. It holds for any p and q, and the proof is a few lines in the original 2022–23 papers by Leviathan and colleagues and by Chen and colleagues.

### Don't take my word for it

It takes a dozen lines to verify empirically:

```python
import random
from collections import Counter

p = {"quick": 0.6, "fast": 0.4}     # target
q = {"quick": 0.9, "fast": 0.1}     # draft

def pick(d):
    return random.choices(list(d), list(d.values()))[0]

def speculative():
    t = pick(q)
    if random.random() < min(1, p[t] / q[t]):
        return t
    extra = {k: max(0, p[k] - q[k]) for k in p}
    return pick(extra)

n = 1_000_000
print(Counter(speculative() for _ in range(n)))
# {'quick': 600,1xx, 'fast': 399,8xx}
```

### What the draft's quality does affect

So the reviewer can be answered precisely:

| | Does a worse draft model change it? |
|---|:---:|
| The probability of any output | **No** |
| Output quality | **No** |
| Acceptance rate | **Yes** |
| **Speed** | **Yes** |

**A terrible draft model makes the system slow. It cannot make it wrong.** That is a very comfortable property for something you put in production: the worst failure is a performance regression, which your dashboards will catch.

### Some honest small print

Three qualifications, so that you aren't caught out:

- **Same distribution is not same text.** At temperature above zero, a particular run will differ from a particular run without speculation, just as two ordinary runs differ
- **At temperature zero, tiny numerical differences** between verifying in a batch of five and computing one at a time can occasionally flip a near-tie. It is the same floating-point effect that makes hosted models not quite deterministic anyway
- **Some engines offer relaxed acceptance**, which accepts tokens the target finds *plausible enough* for extra speed. **That does change the output.** If someone quotes you a remarkable speedup, ask whether it is the exact version

### How you'd roll it out

Because the risk is performance, the rollout is a performance rollout:

```
1. enable on one replica, behind a flag
2. compare on live traffic:
     p50 / p95 time per output token
     acceptance rate
     throughput per GPU
3. run the usual quality evals once, as a check
   for implementation bugs
4. expand, or turn the flag off
```

### Reading the diagram

The diagram hasn't changed, and that is rather the point: **nothing about the result box is different from a system without the draft model.** Explain to the sceptical reviewer, pointing at the edge labelled **5 draft tokens**, why what flows along it can affect how long the answer takes and not what the answer is.

### What an interviewer will push on

*"Does speculative decoding reduce output quality?"* No, in its standard form. With greedy decoding a draft token is kept only if it's the target's choice. With sampling, a draft token is accepted with probability min(1, p/q) and rejections are resampled from the normalised positive part of p − q, which provably yields the target distribution. A poor draft lowers the acceptance rate and therefore the speedup.

> **New words**
> - **Rejection sampling:** producing samples from one distribution by proposing from another and accepting with a suitable probability.
> - **Lossless:** leaving the output distribution exactly unchanged.

### Check yourself

**1. The target gives a token probability 0.2 and the draft proposed it with probability 0.5. With what probability is it accepted?**
0.4.

**2. A vendor claims a 6× speedup from speculative decoding with "minimal quality impact". What do you ask?**
Whether acceptance is exact or relaxed. Exact speculative decoding has no quality impact, so that phrase suggests tokens are being accepted that the target wouldn't have produced.

## 5
### The team that turned it off

An infrastructure team reads about speculative decoding, enables it across their fleet and measures a lovely 2.4× on a test request. A week later, their cost per million tokens has gone **up**, and at peak hours, latency is worse. They turn it off and conclude that it is hype.

**It isn't hype, and they weren't wrong to turn it off.** This last step is about why both are true.

### The hidden assumption

Go back to the fact everything was built on:

> *Processing five tokens costs about the same as processing one, **because the GPU has spare compute while it waits for memory.***

That is true for **one request on an idle GPU**, which is what they tested. **It is not true for a GPU serving 128 users at once.**

### What batching does to the argument

At peak, their server batches 128 sequences per step. **Batching is the other way of using that same spare compute**: one weight read, shared by 128 tokens. By the time the batch is large, the arithmetic units are busy.

Now add speculation. Each of the 128 sequences brings 5 draft tokens to verify, **so the step must process 640 tokens in place of 128.**

```
QUIET, 1 request                BUSY, 128 requests

without                         without
  1 token      25 ms              128 tokens   45 ms   compute
  compute: 2% used                compute: 75% used

with, k = 5                     with, k = 5
  5 tokens     26 ms              640 tokens   160 ms
  compute: 8% used                compute: saturated

  ~free                           3.5× slower steps
```

On the left, the extra tokens used capacity that was idle. **On the right, there was no idle capacity, so they had to be paid for in full.** And a good share of them are rejected, so that work is thrown away.

It is like offering to carry parcels for your neighbours on your way to work. **In an empty car, it costs you nothing. In a full van, every parcel means another trip.**

### So the gain depends on load

Which gives the curve that explains their week:

```
speedup
  2.5× │ ●
       │    ●
  2.0× │        ●
       │
  1.5× │             ●
       │
  1.0× │ ─ ─ ─ ─ ─ ─ ─ ─ ─ ● ─ ─ ─ ─ ─   break even
       │
  0.7× │                         ●
       └──────────────────────────────▶
         1   4    16   32   64   128
                batch size
```

### And on the acceptance rate

The second variable is how often the guesses are right, and it varies by workload far more than people expect:

| Workload | Typical acceptance | At low load |
|---|---:|---:|
| Applying an edit to an existing file | 90%+ | **3×, or more** |
| Code completion | 80% | 2.5× |
| Summarising a document | 70% | 2× |
| Open-ended chat | 60% | 1.6× |
| Brainstorming at temperature 1 | 35% | **~1.1×. Not worth the trouble** |

### When to use it

Put the two variables on axes and you have the decision:

|  | **Predictable output** | **Unpredictable output** |
|---|---|---|
| **Low batch, latency matters** | **Turn it on.** This is the sweet spot | Try it, measure |
| **High batch, cost matters** | Perhaps, with small k or prompt lookup | **Leave it off** |

Concretely, good homes for it:

- **A coding assistant's edit feature**, where a person is watching the file change
- **A premium low-latency tier**, deliberately run at small batch sizes
- **On-device or single-user inference**, where the batch size is always one
- **Night-time traffic**, when the fleet is underused

And poor ones: **a bulk summarisation pipeline running at full batch**, and anything that outputs a handful of tokens.

### Make it adaptive

The team's mistake was treating it as a switch for the fleet. Since both variables are measurable while running, **the engine can decide per step.** A simple policy:

```python
def choose_k(batch_size, acceptance):
    if batch_size > 48:
        return 0              # compute is busy: don't
    if acceptance < 0.45:
        return 0              # guesses are bad: don't
    if acceptance > 0.80 and batch_size < 8:
        return 8              # ideal: speculate hard
    return 4
```

With that, it speeds up the quiet hours and the predictable requests, and gets out of the way at peak. Production engines increasingly do a version of this.

### What to measure

If you enable it, four numbers on the dashboard, **split by load**:

```
acceptance rate            is the draft any good?
tokens per target pass     is it translating into fewer passes?
p95 time per output token  are users getting the benefit?
cost per 1M tokens         are we paying for it?
```

Watch the last two together. **It is entirely possible for latency to improve and cost to worsen**, and whether that is a good trade is a product decision.

### The callout

**Predictable text such as code edits benefits most** is the one-line version, and it has a product consequence worth noticing. Some API providers expose this directly, under names like *predicted outputs*: **the client sends the expected result, typically the current file, and the server uses it as the draft.** If you are building an editor integration, that is a feature you can use today without running a GPU.

### The whole answer, in one minute

> "Decoding is sequential and memory-bound, so a forward pass over several tokens costs about the same as over one. Speculative decoding uses a cheap drafter, a small model or n-gram lookup, to propose k tokens, verifies them in a single pass of the target and keeps them up to the first rejection. With the standard acceptance rule the output distribution is unchanged. The speedup depends on acceptance rate and spare compute, so it's excellent for code edits at low batch sizes and can hurt at high batch sizes. I'd make it load-aware and track acceptance, TPOT and cost per token."

### Reading the diagram

The complete picture: **context**, **draft 1B**, **target 70B** verifying five at once and the **result.** For each of these two situations, say whether you would leave the draft box in: **a developer's IDE at 2 am**, and **a nightly job summarising 200,000 support tickets at batch size 256.** Give the reason in terms of spare compute.

### What an interviewer will push on

*"When would speculative decoding make things worse?"* At large batch sizes, when decode is already compute-bound, verifying k extra tokens per sequence lengthens every step and rejected tokens are wasted work, so throughput falls and cost rises. It also gains little when the acceptance rate is low or outputs are very short. I'd enable it adaptively based on batch size and measured acceptance.

> **New words**
> - **Predicted outputs:** an API feature in which the caller supplies the likely response to be used as draft tokens.
> - **Load-aware:** adjusting behaviour according to current traffic, here the batch size.

### Check yourself

**1. Acceptance is 85% and speculative decoding still slows the service down. What is the likely explanation?**
The batch size is large, so the GPU is already compute-bound and verifying extra tokens isn't free.

**2. A feature returns one of five category labels. Would speculative decoding help?**
No. The output is a few tokens long, so there is almost no decoding to speed up.

**3. You're building an IDE feature that rewrites a 300-line file to rename one variable. What is the cheapest form of speculation to try?**
Prompt lookup or predicted outputs, using the original file as the draft. No draft model is needed and acceptance will be very high.
