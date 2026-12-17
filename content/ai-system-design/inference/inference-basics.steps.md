## 1
### Watch one closely

Open any chat assistant, paste in a long email and ask for a reply. Watch the screen carefully and you will see something specific:

1. **Nothing happens.** For half a second, perhaps a second
2. **Then words start appearing**, and they keep coming at a steady pace
3. A few seconds later, it stops

Those are not two speeds of the same activity. **They are two different activities, with different bottlenecks, different costs and different fixes.** Almost everything in LLM serving makes sense once you have separated them, so that is all this lesson does.

Using a trained model to produce output is called **inference**, as opposed to training it. This module is about doing that fast and cheaply.

### The request we'll follow

One running example for the whole lesson. A property management company in Pune has a tool where staff paste in a tenant's correspondence and ask for a draft reply.

```
input    2,000 tokens   the email thread + instructions
output     300 tokens   the drafted reply
model    70B parameters, on a node with 8 GPUs
```

In token terms, the input is about 1,500 words and the output about 225. **Note the asymmetry: far more goes in than comes out.** That is typical.

### Why are there two phases at all?

It follows from one fact about how a language model works: **it produces one token at a time, and each token depends on all the ones before it.**

Now ask what that means for the two halves of the request.

**The 2,000 input tokens already exist.** You wrote them. Token 1,500 doesn't have to wait for anybody to work out what token 1,499 is, because it is sitting right there. **So all 2,000 can be processed at the same time.**

**The 300 output tokens don't exist yet.** Token 2 of the reply cannot be computed until token 1 has been chosen, because token 1 is part of its input. **So they must be done in order, one after another.**

```
INPUT   known in advance

  [t1] [t2] [t3] [t4] ... [t2000]
    └────┴────┴────┴────────┘
          all at once                  1 big pass


OUTPUT  discovered as we go

  [o1] ──▶ [o2] ──▶ [o3] ──▶ ... ──▶ [o300]
   must     needs     needs
   finish    o1       o1, o2           300 small passes
```

The first is called **prefill** and the second is called **decode.**

### An analogy that holds up

You sit down to answer a three-page letter from your landlord.

**Reading it** takes you a minute. Your eyes move over whole lines at once, and a longer letter takes longer to read.

**Writing the reply** is different. You produce it word by word, and you cannot write the fifth sentence before the fourth, because the fifth depends on what you said in the fourth. **A longer reply takes longer to write, and reading faster doesn't help.**

### What this predicts

Before we open either phase up, notice that you can already answer some product questions:

| Change | Affects | What the user notices |
|---|---|---|
| The pasted thread is 5× longer | Prefill | **A longer pause before anything appears** |
| You ask for a 900-word reply | Decode | **The same pause, then three times as long typing** |
| You add a 3,000-token style guide to the prompt | Prefill | A longer pause, on every request |
| You ask for *"reply in two lines"* | Decode | Finishes much sooner |

If a colleague says *"the AI feature is slow"*, the first useful question is now obvious: **slow to start, or slow to finish?**

### Roughly how long each takes

For our request, on good hardware, the orders of magnitude are:

```
prefill   2,000 tokens in parallel     ~  0.4 s
decode      300 tokens, one by one     ~  7.5 s   (25 ms each)
                                         ──────
total                                  ~  7.9 s
```

Look at that carefully, because it is counter-intuitive. **The phase that handles 87% of the tokens takes 5% of the time.** Processing an input token cost 0.2 ms. Producing an output token cost 25 ms. **That is over a hundred times more, per token, on the same machine with the same model.**

The next three steps explain why. It is also why API providers charge several times more for output tokens than for input tokens.

### Reading the diagram

A single box for now: **prompt, 2,000 tokens.** The lesson will build the pipeline to its right, one box per step. Before moving on, predict what has to come between this box and a finished answer, and which part you expect to dominate the clock.

### What an interviewer will push on

*"Walk me through what happens when a request hits an LLM."* Two phases. Prefill processes all prompt tokens in parallel, fills the KV cache and produces the first output token. Decode then generates the remaining tokens one at a time, each needing a forward pass that attends over the cache. Prefill determines time to first token and decode determines time per output token.

> **New words**
> - **Inference:** running a trained model to produce output.
> - **Prefill:** the phase that processes all the prompt tokens, in parallel.
> - **Decode:** the phase that generates output tokens, one at a time.

### Check yourself

**1. Why can input tokens be processed in parallel while output tokens can't?**
All the input tokens are known in advance. Each output token depends on the previous output tokens, which don't exist until they are generated.

**2. Users paste in longer documents after a launch and complain the tool "hangs before answering". Which phase has grown?**
Prefill.

## 2
### The first half second

The request arrives: 2,000 tokens of email thread. **This step is what the GPU does between receiving it and showing the user the first word.**

### What has to be computed

Every one of the 2,000 tokens goes through every layer of the model. In each layer, three things happen to each token, all of which you have met:

1. It is projected into a **query, a key and a value**
2. It **attends** to the tokens before it
3. It goes through the **feed-forward** network

Since all 2,000 tokens are known, **the GPU doesn't do this 2,000 times. It does it once, on a matrix with 2,000 rows.**

```
one layer's weight matrix, W        8,192 × 8,192

prefill     X  @  W                 X is 2,000 × 8,192
            └─ one big multiply, all tokens together

decode      x  @  W                 x is     1 × 8,192
            └─ one small multiply, one token
```

This difference in the shape of `X` explains nearly everything in the module, so stay on it for a moment. **In both lines, the same `W` has to be read out of GPU memory.** In the first line, having read it, you use each number 2,000 times. In the second, you use it once.

### How much work it is

There is a rule of thumb worth memorising: **a forward pass costs about 2 operations per parameter, per token.** One multiply and one add.

For our request, on a 70B model:

```
2 × 70 billion params × 2,000 tokens  =  2.8 × 10¹⁴ operations
```

That is 280 trillion operations. And a node of eight modern GPUs can sustain something like 4 × 10¹⁵ operations a second on a good day:

```
2.8 × 10¹⁴  ÷  4 × 10¹⁵ per second  ≈  0.07 s
```

Add attention, communication between the GPUs, queueing and imperfect efficiency and you land in the region of **0.2 to 0.5 seconds.** That is the pause.

### Compute-bound

Now a term that you will use constantly. Any GPU operation needs two things: **data brought from memory, and arithmetic done on it.** Whichever takes longer is the bottleneck.

For prefill, compare them:

```
read the weights once       140 GB ÷ 27 TB/s   ≈  0.005 s
do the arithmetic           2.8 × 10¹⁴ ops     ≈  0.07  s
                                                  ──────
                            the arithmetic is 14× longer
```

(27 TB/s is roughly the combined memory bandwidth of the eight GPUs.)

**The GPU spends its time calculating, so prefill is called compute-bound.** A chip with more arithmetic throughput would make it faster.

### What the user feels: TTFT

The end of prefill produces something: the probabilities for the first output token. So **the moment prefill finishes is, give or take, the moment the first word appears.** That interval has a name you should use precisely:

> **Time to first token (TTFT)**: from the request being sent to the first token of the response arriving.

From the user's side it includes more than prefill:

```
TTFT = network            40 ms
     + auth, rate limits  10 ms
     + waiting in queue   50 ms   ◀── can become seconds
     + prefill           300 ms
                         ──────
                         400 ms
```

Keep the queue line in mind. **When a service is overloaded, TTFT explodes long before the model itself gets slower**, because requests sit waiting for a slot.

### How it scales

Prefill work is proportional to prompt length, plus an attention term that grows with its square and starts to matter for long prompts:

| Prompt | Rough prefill time |
|---:|---:|
| 500 tokens | 0.1 s |
| **2,000** | **0.3 s** |
| 16,000 | 2 s |
| 128,000 | 15 s or more |

So the same model can feel instant or broken, depending only on what you paste in.

### Levers for TTFT

In rough order of effort:

1. **Send fewer tokens.** Trim the thread to the last few emails
2. **Cache the unchanging prefix.** If every request begins with the same 1,500 tokens of instructions, their computation can be reused. That is in the KV cache lesson
3. **Don't make short requests wait behind long ones.** A scheduling problem, covered in the batching lesson
4. **Add capacity**, if the queue line is the large one
5. **Use a smaller model**, which reduces the operations per token

And one that changes nothing and helps a lot: **show something immediately.** *"Reading the thread..."* makes a one-second wait feel intended.

### Reading the diagram

A second box has appeared: **prefill, one parallel pass · compute-bound**, fed by the prompt. Read both halves of its label and justify each: why is it *one* pass when there are 2,000 tokens, and why is it *compute* that limits it?

### What an interviewer will push on

*"What determines time to first token, and how would you reduce it?"* Queueing plus prefill, plus network. Prefill is compute-bound and scales with prompt length. I'd check queue time first, then trim or cache the prompt prefix, use chunked prefill so long prompts don't block others and consider a smaller model. I'd track TTFT at p95 by prompt-length bucket.

> **New words**
> - **Compute-bound:** limited by how fast the processor can do arithmetic.
> - **Time to first token (TTFT):** the delay until the first output token arrives.

### Check yourself

**1. Roughly how many operations does prefill take for 1,000 tokens on an 8B model?**
About 1.6 × 10¹³: 2 × 8 billion × 1,000.

**2. TTFT jumped from 400 ms to 6 s at peak hours, with no change in prompt lengths. What do you look at first?**
Queue time. Requests are probably waiting for capacity before prefill even starts.

## 3
### Before writing, don't throw away the reading

Prefill is done. The model has processed all 2,000 tokens and produced the first word of the reply: *Dear.*

Now it needs the second word. And there is a question here that sounds almost too simple: **what does it need in order to produce it?**

### The naive answer is a disaster

The model's input is now the 2,000 prompt tokens plus *Dear.* The straightforward thing would be to run all 2,001 through the model. And for the third word, all 2,002.

```
word   1    process 2,000 tokens
word   2    process 2,001
word   3    process 2,002
...
word 300    process 2,299
            ────────────────
            about 645,000 token computations
```

**We would read the tenant's email three hundred times in order to write one reply.** You wouldn't do that. You read the letter once, keep it in your head and write.

### What exactly can be kept

Look at what a new token needs from the earlier ones. It is only in **attention**, and it is only two things. Recall that for each token, attention computes:

- a **query**: what am I looking for?
- a **key**: what do I offer?
- a **value**: what do I pass on?

When *Dear* is being processed, **its query is compared with the keys of all 2,000 earlier tokens, and it takes a blend of their values.**

So it needs their **keys and values.** It doesn't need their queries, since they aren't looking for anything any more. And here is the crucial part: **the keys and values of the earlier tokens never change.** Because of the causal mask, token 500 never looks at anything after token 500. Adding *Dear* at position 2,001 cannot alter a single number that was computed for it.

Values that are expensive to compute, needed repeatedly and never change. **You know what to do with those. You cache them.**

### The KV cache

So during prefill, as a by-product, the key and value of every token in every layer are **written to GPU memory.** That store is the **KV cache.**

```
after prefill

              tok 1   tok 2   tok 3   ...   tok 2000
layer 1   K    ▓▓      ▓▓      ▓▓            ▓▓
          V    ▓▓      ▓▓      ▓▓            ▓▓
layer 2   K    ▓▓      ▓▓      ▓▓            ▓▓
          V    ▓▓      ▓▓      ▓▓            ▓▓
  ⋮
layer 80  K    ▓▓      ▓▓      ▓▓            ▓▓
          V    ▓▓      ▓▓      ▓▓            ▓▓
```

Then each decode step does three things: **compute Q, K, V for the one new token, attend over the cache and append the new K and V to it.**

```python
def decode_step(token, cache):
    x = embed(token)
    for i, layer in enumerate(layers):
        q, k, v = layer.qkv(x)          # for 1 token
        cache[i].append(k, v)           # grow by 1
        x = layer.forward(
            x, q, cache[i].keys, cache[i].values)
    return sample(unembed(x))
```

### What it saves

```
                     without cache    with cache
tokens processed       645,000          2,300
                                        ────────
                                        ~280× less
```

This isn't an optimisation you choose to enable. **No serious inference engine runs without it.** It is memoisation, the same idea as in dynamic programming, applied to attention.

### What it costs

A cache trades compute for memory, and this one is not small. For a 70B-class model it is about **0.33 MB per token.** For our request:

```
prompt    2,000 tokens × 0.33 MB  =  660 MB
+ reply     300 tokens × 0.33 MB  =  100 MB
                                     ──────
                                     760 MB, for one request
```

**Three quarters of a gigabyte of GPU memory, held for eight seconds, for one person's email.** Two consequences follow, and they run through the rest of the module:

- **It belongs to one request.** A hundred staff drafting replies at once need a hundred caches: 76 GB
- **It grows while the request runs.** You don't know how much a request will need until it has finished, which makes allocation an interesting problem

### When it is freed, and when it shouldn't be

When the request completes, its cache can be discarded. But look at what the next request from this tool will be: **another tenant email, with the same 800 tokens of company instructions at the front.**

The keys and values for those 800 tokens will come out **identical.** So engines keep them and reuse them across requests. That is **prefix caching**, and it is what is underneath the *cached input tokens* discount on API price lists.

### Reading the diagram

A third box: **KV cache, grows per token**, with an arrow from prefill labelled **K/V for all prompt tokens.** That label answers two questions: *what* is stored, and *when* it is first written. Say what would have to be recomputed on every single step if you deleted this box.

### What an interviewer will push on

*"What is the KV cache and why keys and values specifically?"* It stores the key and value projections of every previous token in every layer. A new token's query has to attend over all past keys and values, and with causal attention those never change, so caching them avoids recomputing the prefix on every step. Queries of past tokens are never needed again. The cost is GPU memory that grows with context length and concurrency.

> **New words**
> - **KV cache:** the stored keys and values of all tokens processed so far in a request.
> - **Memoisation:** storing the result of a computation so it isn't repeated.
> - **Prefix caching:** reusing the KV cache of an identical prompt beginning across requests.

### Check yourself

**1. Why aren't the queries of past tokens cached?**
A query is only used when its own token is being processed. Later tokens never need it.

**2. At 0.33 MB per token, how much cache do 50 concurrent requests of 4,000 tokens need?**
About 66 GB.

## 4
### Twenty-five milliseconds a word

Everything is in place: the prompt has been read and its keys and values are cached. Now the model writes the reply, one token at a time, at about **25 ms per token.**

And this should bother you. **Producing one token is a tiny amount of arithmetic.** By the 2-operations-per-parameter rule it is 1.4 × 10¹¹ operations, and our node does 4 × 10¹⁵ a second. **That should take 0.035 milliseconds.** It takes 25. Seven hundred times longer.

Where is the time going? The answer is the most important idea in LLM inference.

### A chef and a pantry

Imagine an extremely fast chef. They can chop an onion in one second. But the onions are in a pantry, **and the walk to the pantry takes five minutes.**

- **Ask them to chop 2,000 onions.** They make the trip once, bring everything and chop for half an hour. Their speed with a knife is what matters
- **Ask them for one onion, then, after you've tasted it, one more, and so on 300 times.** Each onion costs a five-minute walk and a one-second chop. **A faster knife would change nothing**

The first is prefill. **The second is decode.** The pantry is the GPU's memory and the walk is reading the weights.

### The actual numbers

To compute one token, **every weight in the model must be read from GPU memory into the chip**, because every weight takes part in the calculation.

```
for ONE output token, 70B model in 16-bit

bytes to read        70B × 2 bytes     =  140 GB
memory bandwidth     8 GPUs            ≈   27 TB/s
time to read         140 GB ÷ 27 TB/s  ≈    5.2 ms   ◀

operations to do     1.4 × 10¹¹
time to compute      ÷ 4 × 10¹⁵ per s  ≈    0.035 ms
```

**Reading takes 150 times as long as calculating.** Add the KV cache, which also has to be read, communication between the eight GPUs at every layer and real-world inefficiency, and 5 ms becomes the 15 to 25 ms you observe.

This is what is meant by **memory-bandwidth-bound**, usually shortened to **memory-bound.** The arithmetic units, the expensive part of the chip, are idle almost all of the time.

### A formula worth keeping

It gives you a way to estimate generation speed for any model on any hardware, on a whiteboard:

> **Seconds per token ≥ bytes of weights ÷ memory bandwidth**

```python
def max_tokens_per_s(params_b, bytes_per, bw_tb_s):
    weights_tb = params_b * bytes_per / 1000
    return bw_tb_s / weights_tb

max_tokens_per_s(70, 2, 27)    # 193   70B, fp16, 8 GPUs
max_tokens_per_s(70, 1, 27)    # 386   same, in 8-bit
max_tokens_per_s(8,  2, 3.35)  # 209   8B, fp16, one GPU
```

These are **ceilings for a single request**, and real systems reach perhaps a third to a half of them. But look at what the formula tells you to do.

### Every major optimisation falls out of it

| If decode is limited by reading weights | Then | Which is the technique called |
|---|---|---|
| Make the weights smaller | Store them in 8 or 4 bits | **Quantisation** |
| Read them fewer times per token | Verify several tokens in one read | **Speculative decoding** |
| Get more out of each read | Serve 64 users with the same read | **Batching** |
| Read less of the cache | Fewer KV heads | **Grouped-query attention** |
| Have fewer weights | A smaller model | **Distillation** |

**That table is most of this module.** Each later lesson is one row of it.

### Batching deserves a preview

The third row is the big one economically. When the chef makes the walk to the pantry, **they could bring back onions for 64 customers.**

```
batch of  1   read 140 GB, produce  1 token    25 ms
batch of 64   read 140 GB, produce 64 tokens   35 ms
```

**Each user waits 10 ms longer and the machine produces 45 times as much.** A GPU node that costs ₹2,500 an hour is absurd for one user and very reasonable for 64.

### What the user feels: TPOT

The second named metric:

> **Time per output token (TPOT)**, also called inter-token latency: the average gap between consecutive tokens once streaming has begun.

And with both metrics, you can write down the latency of any response:

```
total  ≈  TTFT  +  TPOT × (output tokens - 1)

our reply:  400 ms  +  25 ms × 299  ≈  7.9 s
```

For scale: people read at about 5 to 7 tokens a second, and **25 ms per token is 40 tokens a second.** For a chat window, it is already faster than anyone reads. For an agent that must generate 5,000 tokens before doing anything, it is two minutes.

### Reading the diagram

The pipeline is complete: **decode, 1 token per step · memory-bound**, with an arrow from the cache labelled **read each step**, and on the right **streamed answer, TTFT then ~25 ms/token.** Point at the part of the picture responsible for the initial pause and the part responsible for the steady typing. Then say what *read each step* implies as the cache grows.

### What an interviewer will push on

*"Why is decode memory-bandwidth-bound, and what follows from that?"* Each step produces one token per sequence but must read all the weights and that sequence's KV cache, so arithmetic intensity is very low. It follows that batching raises throughput almost for free until compute or KV memory is exhausted, that quantisation speeds up decode roughly in proportion to bytes saved and that speculative decoding works by amortising one read over several tokens.

> **New words**
> - **Memory-bandwidth-bound:** limited by how fast data can be read from memory, with arithmetic units underused.
> - **Memory bandwidth:** how many bytes per second a processor can read from its memory.
> - **TPOT:** time per output token, the average gap between generated tokens.

### Check yourself

**1. An 8B model in 16-bit runs on a GPU with 2 TB/s of bandwidth. What is the ceiling on tokens per second for one request?**
About 125: 16 GB of weights takes 8 ms to read.

**2. You buy a GPU with twice the arithmetic throughput and the same memory bandwidth. What happens to single-request decode speed?**
Very little. It was waiting on memory, not on arithmetic.

## 5
### "How fast is it?"

You are in a capacity review. An engineer reports: *"We benchmarked the new setup, it does 4,000 tokens a second."* A product manager replies: *"Great, so why are users saying it's slow?"*

**Both can be right, at the same time, about the same system.** This last step is why, and how to measure so that the conversation makes sense.

### Three numbers

There are three quantities, and no one of them substitutes for another:

| Metric | Question it answers | Unit | Who cares |
|---|---|---|---|
| **TTFT** | How long until it starts? | ms | The user |
| **TPOT** | How fast does it type? | ms per token | The user |
| **Throughput** | How much does the machine produce, for everyone combined? | tokens per second | **Whoever pays for the GPUs** |

The engineer quoted the third. The users are complaining about the first two.

### The bus and the taxi

The tension between them is the same as in public transport. **A taxi leaves the moment you get in and drives you straight there.** A bus waits to fill up, stops on the way and takes longer, **and it moves fifty people for the cost of one driver.**

Batch size is the dial between the two. The same node, the same model, run at different batch sizes:

| Requests at once | TPOT | Each user sees | **Total throughput** | **Cost per 1M tokens** |
|---:|---:|---:|---:|---:|
| 1 | 20 ms | 50 tok/s | 50 tok/s | **$160** |
| 16 | 25 ms | 40 tok/s | 640 tok/s | $12 |
| 64 | 35 ms | 29 tok/s | 1,830 tok/s | $4.40 |
| 256 | 80 ms | 12 tok/s | 3,200 tok/s | $2.50 |
| 512 | 200 ms | **5 tok/s** | 2,560 tok/s | $3.10 |

(Illustrative, for a node at about $29 an hour.)

Read the table slowly, because there are four lessons in it:

1. **From 1 to 64, cost falls 36× and users barely notice.** This is the free part
2. **From 64 to 256, you're trading.** Cheaper again, and each user's text slows to a third
3. **At 512, it is worse on every axis.** The caches no longer fit, requests are being paused and resumed and throughput has fallen
4. **The engineer's "4,000 tokens a second" could be any benchmark at a batch size no user would tolerate**

### So set the target first

The way out of the tension is to decide what the user needs and then get as much throughput as possible **subject to that.** This is an ordinary service level objective:

```
SLO for the reply-drafting tool
  p95 TTFT   < 800 ms
  p95 TPOT   <  50 ms
```

Now the question has an answer. Load the node up until one of those breaks. In the table, 64 is comfortable and 256 is out. **The highest batch size that still meets the SLO is your capacity**, and throughput measured there has a useful name: **goodput**, the work done within the targets.

### Measure it yourself

With a streaming API, both user-facing numbers take a few lines:

```python
import time

def measure(stream):
    t0 = time.perf_counter()
    first = last = None
    n = 0
    for _ in stream:
        now = time.perf_counter()
        first = first or now
        last = now
        n += 1
    ttft = first - t0
    tpot = (last - first) / max(n - 1, 1)
    return ttft, tpot
```

Three habits make the numbers trustworthy:

- **Report percentiles.** An average TTFT of 500 ms can hide one user in twenty waiting six seconds
- **Split by prompt and output length.** Mixing 200-token and 50,000-token prompts into one TTFT produces a number that describes neither
- **Test at realistic concurrency.** A benchmark with one request in flight tells you about a system you won't be running

### Know which phase your workload is heavy in

The callout on this step is the last idea, and it is the one that makes you sound like you have run one of these. **Different products stress different phases, so they need different fixes.**

| Workload | Input | Output | Heavy in | First things to reach for |
|---|---:|---:|---|---|
| Summarise a 60-page lease | 40,000 | 400 | **Prefill** | Prefix caching, chunked prefill, send less |
| Classify support tickets | 800 | 5 | **Prefill** | Small model, short prompt |
| Draft a reply to an email | 2,000 | 300 | **Decode** | Batching, streaming |
| Write a unit test suite | 3,000 | 6,000 | **Decode** | Quantisation, speculative decoding |
| Coding agent, 40 turns | 80,000 per turn | 500 per turn | **Prefill, repeatedly** | **Prefix caching** above all |

Someone who proposes speculative decoding for the ticket classifier has not looked at the second row. **It generates five tokens. There is nothing to speed up.**

### A diagnosis routine

Put the lesson together and you have a procedure for *"the LLM feature is slow":*

```
1. Is TTFT high or TPOT high?
      TTFT high ──▶ 2
      TPOT high ──▶ 3
      neither   ──▶ the output is just long. Ask for less.

2. Is queue time most of the TTFT?
      yes ──▶ capacity, or admission control
      no  ──▶ prefill: trim or cache the prompt

3. Is the batch size very large right now?
      yes ──▶ cap it, or add nodes
      no  ──▶ decode is at its natural speed:
              quantise, speculate or use a smaller model
```

### The whole answer, in one minute

> "An LLM request has two phases. Prefill processes all the prompt tokens in parallel, is compute-bound and sets time to first token. It fills the KV cache. Decode then generates one token per step, each step reading all the weights and the cache, so it's memory-bandwidth-bound and sets time per output token. Batching amortises the weight reads, which raises throughput and lowers cost until it hurts per-user speed or KV memory runs out. So I set SLOs for TTFT and TPOT, find the batch size that still meets them and pick optimisations based on whether the workload is prefill-heavy or decode-heavy."

### Reading the diagram

Read the whole pipeline once, left to right, and narrate it with numbers: **2,000 tokens in, one parallel pass, K/V stored, one token per step reading that store, answer streamed at about 25 ms a token.** Then place each of these optimisations on a box: prefix caching, batching, quantisation and trimming the prompt.

### What an interviewer will push on

*"How would you benchmark an LLM serving stack?"* With the production distribution of prompt and output lengths, at several request rates, reporting p50 and p95 TTFT, TPOT and throughput together. I'd find the highest load at which the latency SLOs still hold and quote goodput and cost per million tokens there. A peak tokens-per-second number on its own is not meaningful.

> **New words**
> - **Throughput:** total tokens produced per second across all requests.
> - **SLO:** service level objective, a target such as p95 TTFT under 800 ms.
> - **Goodput:** throughput counted only while the latency targets are being met.

### Check yourself

**1. A response has TTFT of 600 ms, TPOT of 30 ms and 400 output tokens. How long does it take?**
About 12.6 seconds.

**2. Doubling the batch size raised throughput by 30% and pushed p95 TPOT from 45 ms to 90 ms, with an SLO of 50 ms. Do you keep it?**
No. It violates the latency target, so the extra throughput isn't goodput. Add capacity or find another optimisation.

**3. Which phase is heavy for a feature that reads a 100-page PDF and answers yes or no?**
Prefill. Almost all the tokens are input and there is nearly nothing to decode.
