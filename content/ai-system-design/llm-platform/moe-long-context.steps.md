## 1
### A hospital doesn't send you to every doctor

You walk into a large hospital in Vellore with a rash on your arm. At reception, somebody looks at you for five seconds and says *dermatology, second floor.*

The hospital employs 800 doctors. **You will see one or two of them.** The cardiologist, the orthopaedic surgeon and the oncologist all exist, all draw salaries and all occupy rooms, and none of them does any work on your rash. It would be absurd, and very slow, if every patient were examined by all 800.

A **mixture-of-experts** model, MoE, is built on exactly this idea, and many of the strongest models today are MoE models: DeepSeek V3, Qwen3's large variants, Mixtral and others. **This lesson is about what that idea does to the systems that serve them**, together with a second problem that tends to arrive at the same time: very long inputs.

### First, the ordinary model

To see what changes, look at what a standard, *dense* model does. A transformer is a stack of layers, perhaps 60 to 100 of them. **Each layer has two parts:**

```
              one token, as a vector of numbers
                          │
                 ┌────────▼────────┐
                 │    ATTENTION    │   look at the other tokens.
                 │                 │   "what is 'it' referring to?"
                 └────────┬────────┘
                          │
                 ┌────────▼────────┐
                 │  FEED-FORWARD   │   process this token on its own.
                 │      (FFN)      │   two big matrix multiplies.
                 └────────┬────────┘   most of the parameters live here
                          │
                          ▼  next layer
```

The **feed-forward** block is where roughly two thirds of a model's parameters are. And in a dense model, **every token passes through all of it, in every layer.** A comma gets the same treatment as the hardest word in a legal proof. That is the 800 doctors examining your rash.

### The change

An MoE model replaces that one big feed-forward block with **many smaller ones, called experts, plus a tiny network that chooses between them.** Attention stays as it was.

```
                    one token
                        │
               ┌────────▼────────┐
               │    ATTENTION    │
               └────────┬────────┘
                        │
               ┌────────▼────────┐
               │     ROUTER      │   "which 2 experts for
               └──┬─────────┬────┘    this token?"
                  │         │
    ┌────┬────┬───▼┬────┬───▼┬────┬────┐
    │ E1 │ E2 │ E3 │ E4 │ E5 │ E6 │ E7 │ E8 │
    └────┴────┴─▓──┴────┴─▓──┴────┴────┘
                 │         │
                 └────┬────┘   weighted sum of the two
                      ▼
                  next layer
```

For this token, in this layer, **experts 3 and 5 do the work and the other six do nothing.** The next token may go to 1 and 8. The same token, one layer up, may go to 2 and 6.

### What the router is

It sounds as if it must be clever. **It is one small matrix multiply.** It produces a score per expert, takes the top few and turns their scores into weights:

```python
import torch
import torch.nn.functional as F

def moe_layer(x, router, experts, k=2):
    scores = router(x)                        # [num_experts]
    top, idx = scores.topk(k)                 # the k best
    weights = F.softmax(top, dim=-1)          # e.g. [0.7, 0.3]

    out = torch.zeros_like(x)
    for w, i in zip(weights, idx):
        out += w * experts[i](x)              # only k of them run
    return out
```

That is the whole mechanism, for one token. **Read the loop: it runs `k` times, however many experts exist.** Add a hundred more experts to the list and this function does the same amount of work.

The router is trained together with everything else. Nobody assigns expert 3 to dermatology.

### Are the experts really specialists?

A natural question, and the honest answer is *not in the way the analogy suggests.* **There is rarely a "Hindi expert" or a "Python expert" that you could point to.** Specialisation emerges at the level of token patterns: punctuation, numbers, parts of code syntax, certain kinds of word. The analogy is right about the economics, only a few are used per case, and loose about the job titles.

### Some real shapes

To get a feel for the numbers:

| Model | Experts per layer | Used per token | Total parameters | **Active per token** |
|---|---:|---:|---:|---:|
| Mixtral 8x7B | 8 | 2 | 47B | **13B** |
| Qwen3-235B-A22B | 128 | 8 | 235B | **22B** |
| DeepSeek-V3 | 256 + 1 shared | 8 + 1 | 671B | **37B** |

Read the last row. **A 671-billion-parameter model that does the work of a 37-billion one for each token.** The *A22B* in the Qwen name means the same thing: 22B active. (A *shared* expert is one that every token goes through, for the things all tokens need.)

### Why anyone does this

Because of the two quantities that just came apart:

- **How much the model knows** grows roughly with *total* parameters
- **How much it costs to run a token** grows with *active* parameters

In a dense model these are the same number, so a smarter model is a proportionally more expensive one. **MoE separates them.** You can have the knowledge of a very large model at something closer to the per-token compute of a small one.

### And why it's a systems problem

If that were the end of it, this would be a lesson for researchers. It isn't, **because of one sentence: you don't know in advance which experts a token will need, so all of them must be in GPU memory, all the time.**

The cardiologist does nothing for your rash and still needs a room. Everything difficult follows:

```
step 2   all experts must be loaded         →  many GPUs for one model
step 3   each token uses a few              →  need big batches to
                                               keep them all busy
step 4   the router doesn't spread evenly   →  one hot expert stalls
                                               everyone
step 5   long inputs need huge KV caches    →  memory again, from
                                               another direction
step 6   taming that memory
step 7   one model on 16 GPUs               →  one failure takes out 16
```

### Reading the diagram

A box of **requests**, an **MoE router** and three boxes of experts, **1–8, 9–16 and 17–24.** The experts are drawn in groups for a reason that the next step explains. For now, **take one token and say what the router box does with it, and how many of the 24 do any work.** Then say how many of the 24 have to be in memory while that happens.

### What an interviewer will push on

*"What is a mixture-of-experts model?"* A transformer in which each feed-forward block is replaced by many expert blocks and a small learned router that sends each token to the top few experts in each layer. Total parameters can be very large while compute per token depends only on the active experts. The serving consequence is that all experts must be resident in memory, and work has to be batched and balanced across them.

> **New words**
> - **Expert:** one of several parallel feed-forward blocks in a layer of an MoE model.
> - **Router (gate):** the small network that selects which experts process each token.
> - **Active parameters:** the parameters actually used to compute one token.

### Check yourself

**1. A model has 64 experts per layer and routes each token to 4. What fraction of the expert parameters is used for a given token in a given layer?**
4/64, about 6%.

**2. If only 6% of the experts are used for a token, why can't the other 94% stay on disk?**
The choice is made per token and per layer, at the moment of computation, and different tokens choose differently. Loading weights from disk at that point would be far too slow.

## 2
### Rent for all, wages for some

A company in Hyderabad is choosing a model to host for its legal research product. Two candidates perform about equally on their evaluation set:

```
A   dense,  70B parameters
B   MoE,   235B parameters, 22B active
```

An engineer says: *B is obviously cheaper, it only uses 22B.* Another says: *B is obviously more expensive, it's 235B.* **Both are right about something, and this step is about holding the two numbers in your head at once.**

### Memory is set by the total

To serve a model, its weights must be in GPU memory. **All of them.** At 8 bits per parameter, a parameter is a byte, so the arithmetic is easy:

```
A   70B  × 1 byte  =   70 GB
B  235B  × 1 byte  =  235 GB
```

On 80 GB GPUs, with room left for KV cache and working space:

```
A   fits on 2 GPUs       ▓▓
B   needs 4 to 8 GPUs    ▓▓▓▓▓▓▓▓
```

**B needs roughly three times the hardware before it has answered a single question.** This is the rent.

### Compute is set by the active

Now generate a token. The arithmetic for one token is about two operations per parameter **that is used**:

```
A   2 × 70B  =  140 GFLOP per token
B   2 × 22B  =   44 GFLOP per token      about 3× less
```

**Each token from B takes a third of the work.** These are the wages.

### Both at once

Put them side by side, with the company's actual situation:

| | **A: dense 70B** | **B: MoE 235B-A22B** |
|---|---:|---:|
| Weights in memory (FP8) | 70 GB | **235 GB** |
| Minimum sensible GPUs | **2** | 8 |
| Compute per token | 140 GFLOP | **44 GFLOP** |
| Output tokens/s at full load, one instance | ~1,800 | **~9,000** |
| Cost per hour, at ₹250 per GPU | **₹500** | ₹2,000 |
| **Cost per 1M tokens, if fully loaded** | ₹77 | **₹62** |
| **Cost per 1M tokens, at 10% load** | **₹770** | ₹6,200 |

The throughput figures are illustrative. **The last two rows are the lesson.** Kept busy, B is cheaper per token. Lightly used, it is eight times more expensive, **because the rent is paid whether or not any tokens are produced.**

### So the question is utilisation

This gives a clean decision rule, and it is the right thing to say in an interview:

```
cost per token

   │ ╲
   │  ╲  MoE: high fixed cost,
   │   ╲ low cost per token
   │    ╲
   │ ╲   ╲
   │  ╲   ╲
   │   ╲   ╲___________  dense
   │    ╲_______________  MoE
   └────────┬──────────▶  tokens per second
            │
        break-even
```

**Above the break-even volume, MoE wins. Below it, a dense model does.** A platform serving a large company all day should look hard at MoE. A team with one internal tool used by forty people should not put a 235B model on eight GPUs for it.

```python
def cost_per_million(gpus, rupees_per_gpu_hour, tokens_per_s):
    per_hour = gpus * rupees_per_gpu_hour
    millions_per_hour = tokens_per_s * 3600 / 1e6
    return per_hour / millions_per_hour

cost_per_million(2, 250, 1800)   #  77   dense, busy
cost_per_million(8, 250, 9000)   #  62   MoE, busy
cost_per_million(8, 250, 900)    # 617   MoE, quiet afternoon
```

### Where the experts live

235 GB doesn't fit on one GPU, so it has to be divided. **The natural way to divide an MoE model is by experts**: give each GPU some of them. That is called **expert parallelism**, and it is why the diagram draws experts in groups.

```
128 experts in each layer, 8 GPUs

GPU 0   experts   1–16     + a copy of attention
GPU 1   experts  17–32     + a copy of attention
GPU 2   experts  33–48     + a copy of attention
  ...
GPU 7   experts 113–128    + a copy of attention
```

Attention, which every token needs, is replicated or split separately. The experts, which each token needs only a few of, are spread out.

### Which means tokens travel

And that introduces a cost that dense models don't have in this form. A token is being processed on GPU 0, the router says it needs expert 41 and **expert 41 lives on GPU 2. So the token's vector is sent there, processed and sent back.**

Every MoE layer therefore has two communication steps:

```
  1. DISPATCH   each GPU sends each token to the GPUs
                holding its chosen experts

  2. COMPUTE    each GPU runs its experts on whatever arrived

  3. COMBINE    results are sent back to where they came from

                × 60 to 90 layers, for every single step
```

This pattern, everyone sending something to everyone, is called **all-to-all.** It happens a couple of hundred times per generated token, so **the link between the GPUs matters enormously.** Within one server connected by NVLink, at around 900 GB/s, it is manageable. Across ordinary Ethernet, it would dominate the runtime completely.

That is a practical constraint worth stating in a design: **an expert-parallel group should sit inside one fast network domain.**

### Couldn't we load experts on demand?

Someone always asks. Keep popular experts on the GPU and fetch the rest from CPU memory when needed. **It works for one user on a laptop, slowly**, and projects exist that do it. For serving, it fails on the numbers: a batch of 200 tokens touches nearly all the experts in every layer, so nearly all of them are needed on every step anyway, and fetching them over PCIe takes many times longer than the step itself.

### Quantisation helps the rent

One lever that matters more for MoE than for dense models, since memory is the binding cost. **Storing weights in fewer bits reduces the rent directly:**

```
235B at 16 bits   470 GB   8 GPUs, tight
235B at  8 bits   235 GB   4–8 GPUs
235B at  4 bits   118 GB   2–4 GPUs
```

It can cost some quality, so it is validated on the product's own evaluation set, as always.

### What the company chose

Their product has 300 lawyers using it during office hours, about 600 tokens a second at peak. **They deployed the dense 70B on two GPUs.** B was the more impressive model and the wrong purchase at that volume. A year later, with the product sold to twelve firms, the same calculation gave the opposite answer.

### Reading the diagram

The boxes haven't changed, and they now have a physical meaning. **The three expert boxes are three GPUs, or three groups of them.** Redraw the arrows from the router in your head as network traffic, and say what travels along them for one token. Then say which of the two numbers, total or active, decided how many expert boxes there are.

### What an interviewer will push on

*"When would you serve an MoE model instead of a dense one of similar quality?"* When volume is high enough to keep it busy. MoE needs memory for all parameters but computes only the active ones, so it has a higher fixed hardware cost and a lower marginal cost per token. I'd compare cost per million tokens at our expected utilisation, and account for expert parallelism needing a fast interconnect for all-to-all communication.

> **New words**
> - **Expert parallelism:** distributing a layer's experts across GPUs, so each holds a subset.
> - **All-to-all:** a communication pattern in which every participant sends data to every other.
> - **Quantisation:** storing model weights in fewer bits to reduce memory and bandwidth.

### Check yourself

**1. A 400B-parameter MoE with 30B active is stored at 8 bits. Roughly how much memory do the weights need, and how does its compute per token compare with a dense 120B model?**
About 400 GB. Its compute per token is about a quarter of the dense 120B model's, since 30B parameters are active.

**2. An MoE deployment is profitable during the day and very expensive per token at night. Why?**
The hardware cost is fixed by the total parameters and continues regardless of traffic. At low load it is divided over far fewer tokens.

## 3
### Eight doctors, one patient

It is 6 am and the legal research product has one user: an associate at a firm in Delhi, up early, asking about a tenancy case. **Their answer is being generated on an eight-GPU MoE deployment.**

Watch one token of it, in one layer. The router picks 8 experts out of 128. **Eight experts work. A hundred and twenty sit idle.** And to run those eight, their weights have to be read from memory. Next token, a different eight.

The hardware is costing ₹2,000 an hour and producing about 40 tokens a second, for one person.

### The idea, from the other side

With a dense model, you batch requests because one read of the weights can serve many tokens. **With an MoE model there is a second reason: with many tokens in the batch, there is work for many experts at once.**

Count how many distinct experts are needed as the batch grows. Each token picks 8 of 128:

```
tokens in the step    experts with work      (of 128)

        1             █                          8
        4             ███                       29
       16             ██████████                83
       64             ████████████████         126
      256             ████████████████         128   all of them,
                                                     ~16 tokens each
```

At one token, 6% of the experts are doing anything. **At 256, every expert is busy, and each is processing about 16 tokens with a single read of its weights.** That is when the hardware is earning its rent.

It is easy to verify for yourself:

```python
import random

def experts_touched(tokens, total=128, k=8, trials=2000):
    seen = 0
    for _ in range(trials):
        used = set()
        for _ in range(tokens):
            used.update(random.sample(range(total), k))
        seen += len(used)
    return seen / trials

for t in (1, 4, 16, 64, 256):
    print(t, round(experts_touched(t)))
# 1 8 / 4 29 / 16 83 / 64 126 / 256 128
```

### MoE needs bigger batches than dense

Here is the subtle consequence. **For a dense model, a batch of 32 already uses each weight read well**, since every token uses every weight. For our MoE model, a batch of 32 spreads over more than a hundred experts, **so each expert sees only two or three tokens per read.**

```
batch of 256 sequences

DENSE   every weight is used by   256 tokens per read
MoE     each expert is used by     16 tokens per read
```

To give each expert the same 256 tokens that a dense layer would get, you would need a batch of about 4,000. **So MoE serving wants very large batches**, often hundreds or thousands of concurrent sequences per deployment.

### What that looks like in throughput

Measured on one deployment, illustrative numbers:

| Sequences decoding at once | Tokens/s, total | Tokens/s per user | ₹ per 1M tokens |
|---:|---:|---:|---:|
| 1 | 40 | 40 | **₹13,900** |
| 16 | 520 | 33 | ₹1,070 |
| 128 | 3,600 | 28 | ₹154 |
| 512 | 9,200 | 18 | **₹60** |

From the top row to the bottom, **the cost per token falls by a factor of 230, and each user's speed falls by about half.** That is the trade, and where to sit on it is set by the latency promise. If users must see 25 tokens a second, the operating point is somewhere near 128 to 256.

### Where do the sequences come from?

A large batch requires a lot of simultaneous requests. **So an MoE deployment wants traffic concentrated on it**, which argues for design choices that may feel backwards:

- **One big shared deployment**, instead of a small one per team
- **Route all traffic for this model to as few instances as possible**, adding another only when the first is properly full. Spreading 300 requests over four half-empty instances is much worse than filling two
- **Run batch jobs on it off-peak**, to keep the batch large at night
- **Use continuous batching**, so a finishing sequence is replaced immediately

The second is the opposite of the usual load-balancing reflex, and worth saying aloud.

### But not every request mixes well

There is a catch, and it is why a new box appears in the diagram. **A request with a 120,000-token contract attached is a very different citizen from a two-line question.** Its prefill is an enormous amount of work and its KV cache occupies the memory of hundreds of short requests.

Put it into the same deployment as 500 short chats and two things happen: **its prefill stalls their decoding, and its cache pushes the batch size down**, which for MoE directly raises the cost per token.

So before the model, **route by length**:

```python
def pool_for(req) -> str:
    n = count_tokens(req.messages)
    if n <= 8_000:
        return "moe-short"     # big batches, tight latency
    if n <= 64_000:
        return "moe-medium"
    return "moe-long"          # few at once, more memory each
```

That is the **length-aware router.** Note that it is a different thing from the MoE router, despite the name:

| | **Length-aware router** | **MoE router** |
|---|---|---|
| Decides | Which deployment serves a **request** | Which experts process a **token** |
| Runs | Once per request | For every token, in every layer |
| Is | Code you write | A layer inside the model |
| Looks at | Prompt length | The token's vector |

Confusing the two in an interview is easy and avoidable.

### Spreading the attention too

One more systems detail, for a strong answer. With experts divided over 8 GPUs, **what do the GPUs do during attention?** A common arrangement is to give each GPU its own share of the *sequences* for attention, data parallel, and pool all tokens for the expert layers, expert parallel:

```
              GPU 0        GPU 1        ...    GPU 7
attention     seqs 1–64    seqs 65–128         seqs 449–512
                  │            │                   │
                  └────── all-to-all ──────────────┘
                  │            │                   │
experts       E 1–16       E 17–32             E 113–128
              on tokens    on tokens           on tokens
              from ALL     from ALL            from ALL
```

Each GPU holds the KV cache only for its own sequences, and each expert sees tokens from all 512. Serving engines such as vLLM and SGLang support this kind of layout. You don't need to implement it. **Knowing that the two halves of a layer can be parallelised differently is the insight.**

### Reading the diagram

A new box sits between the requests and the model: the **length-aware router.** There are now two boxes with "router" in their name. **Send the Delhi associate's short question and a 120,000-token lease agreement through, and say what each router does to each.** Then say why the experts would prefer that 500 people asked questions at the same moment.

### What an interviewer will push on

*"Why do MoE models need larger batch sizes to serve efficiently?"* Each token activates only a few experts, so a batch is split across many of them and each expert's weight read is shared by far fewer tokens than in a dense layer. Large batches keep all experts busy with enough tokens each. So I'd concentrate traffic on few instances, use continuous batching and keep very long requests in a separate pool so they don't shrink the batch.

> **New words**
> - **Length-aware routing:** sending requests to different serving pools according to prompt length.
> - **Data parallel attention:** each GPU performing attention for its own subset of sequences.

### Check yourself

**1. A team splits traffic for one MoE model evenly over six deployments "for resilience", and cost per token doubles. Why?**
Each deployment now has a much smaller batch, so each expert's weight read serves fewer tokens. Fewer, fuller instances are more efficient, with resilience provided by one spare.

**2. An MoE layer has 64 experts, each token uses 2 and the batch has 32 tokens. On average, how many tokens does an active expert see per read, at most?**
There are 64 token-expert assignments over 64 experts, so about one per expert on average, and somewhat more for those that receive any. Far too few to use a weight read well.

## 4
### Everyone wants dermatology

Back at the hospital in Vellore. The planners assumed patients would spread evenly over the departments. **Then there is an outbreak of chickenpox, and 60% of the morning's patients are sent to dermatology.**

Dermatology has a queue down the stairs. Cardiology is reading the newspaper. And there is a rule in this hospital that makes it much worse: **nobody can move to their next appointment until every patient has finished their current one.**

That rule sounds mad. **It is exactly how an MoE layer works.**

### Why everyone waits

Recall the three parts of each MoE layer: dispatch tokens to experts, compute, combine the results. **The next layer can't begin until the combine is complete, and the combine waits for every expert.** So the time a layer takes is the time taken by its *slowest* GPU.

Here is one layer, on 8 GPUs, with 4,096 token-assignments to distribute. If the router spread them evenly:

```
BALANCED                         tokens   time

GPU 0  ████████                   512     1.0 ms
GPU 1  ████████                   512     1.0 ms
GPU 2  ████████                   512     1.0 ms
GPU 3  ████████                   512     1.0 ms
GPU 4  ████████                   512     1.0 ms
GPU 5  ████████                   512     1.0 ms
GPU 6  ████████                   512     1.0 ms
GPU 7  ████████                   512     1.0 ms

layer takes 1.0 ms
```

Now a realistic batch, where one of the experts on GPU 3 happens to be very popular:

```
SKEWED                           tokens   time

GPU 0  ██████                     390     0.8 ms  ░ waiting
GPU 1  ██████                     410     0.8 ms  ░ waiting
GPU 2  ██████                     385     0.8 ms  ░ waiting
GPU 3  ████████████████████      1290     2.5 ms  ◀── 
GPU 4  ██████                     400     0.8 ms  ░ waiting
GPU 5  ██████                     405     0.8 ms  ░ waiting
GPU 6  ██████                     396     0.8 ms  ░ waiting
GPU 7  ██████                     420     0.8 ms  ░ waiting

layer takes 2.5 ms
```

**Exactly the same amount of total work, and the layer takes two and a half times as long**, with seven GPUs idle for most of it. Multiply by 90 layers and every token in the batch is delayed. This is **expert imbalance**, or skew.

### Measure it

The metric is one division: **the load on the busiest GPU divided by the average load.**

```python
def imbalance(tokens_per_gpu: list[int]) -> float:
    return max(tokens_per_gpu) / (sum(tokens_per_gpu) / len(tokens_per_gpu))

imbalance([512] * 8)                                      # 1.00
imbalance([390, 410, 385, 1290, 400, 405, 396, 420])      # 2.52
```

A value of 1.0 is perfect. **A value of 2.5 means you are paying for eight GPUs and getting the speed of about three.** It belongs on the dashboard, per deployment.

### Why it happens

Models are trained with mechanisms that encourage the router to spread tokens evenly, **on the training data.** Production traffic isn't the training data:

- This product's users are **lawyers.** Legal citations, section numbers and Latin phrases may lean heavily on a handful of experts
- A customer onboards and sends **mostly Tamil**
- A batch job runs overnight over **50,000 near-identical contracts**
- At 2 pm the mix is chat. At 2 am it is code

The skew also differs **by layer.** Expert 17 may be hot in layer 12 and cold in layer 40.

### Fix 1: put the popular experts on different GPUs

The cheapest fix needs no extra hardware. Which GPU an expert lives on is a choice, **and the default, numbering them in order, may have put three popular experts together by accident.**

So measure how often each expert is used on real traffic, and place them so that the totals even out. It is a classic bin-packing problem, and the greedy solution is good:

```python
import heapq

def place(load_per_expert: dict[int, int], gpus: int, slots: int):
    heap = [(0, g, []) for g in range(gpus)]
    heapq.heapify(heap)

    for e, load in sorted(load_per_expert.items(), key=lambda kv: -kv[1]):
        full = []
        total, g, mine = heapq.heappop(heap)        # lightest GPU
        while len(mine) >= slots:
            full.append((total, g, mine))
            total, g, mine = heapq.heappop(heap)
        mine.append(e)
        heapq.heappush(heap, (total + load, g, mine))
        for item in full:
            heapq.heappush(heap, item)

    return {g: mine for _, g, mine in heap}
```

Heaviest expert first, each onto whichever GPU is currently lightest.

### Fix 2: copy the hot ones

Placement can't help when **a single expert is, by itself, more work than a GPU's fair share.** Wherever you put it, that GPU is the slow one.

So make two of it. **Keep copies of the hottest experts on more than one GPU and split their tokens between the copies.**

```
before     GPU 3: [E41 ████████████████]  1,290 tokens

after      GPU 3: [E41 ████████ ]           645
           GPU 6: [E41' ███████ ]           645   a copy
```

This is called **expert replication**, and DeepSeek's published serving system does it, with a component they call the expert parallel load balancer. The price is memory: each copy occupies space that could have been KV cache. **A handful of copies of the worst offenders usually gets most of the benefit.**

### Fix 3: keep doing it

Because the traffic changes, a placement computed in October is wrong in December. So it is a loop:

```
every N minutes
   │
   ├── collect tokens per expert, per layer        cheap counters
   │
   ├── imbalance > 1.4 for the last hour?
   │        no  ──▶ do nothing
   │        yes ──▶ compute a new placement + copies
   │
   └── apply it
         load the new layout on a spare instance,
         verify, shift traffic over
```

Moving experts while serving is delicate, so **the simple and safe way is to bring up an instance with the new layout and switch traffic to it**, the same motion as deploying a new version.

And notice the input: **measurements from production traffic.** A placement optimised on a benchmark dataset is optimised for the wrong users.

### What not to do

One tempting fix deserves a warning. **"If an expert is overloaded, send its tokens to the second-choice expert."** It balances the load beautifully, **and it changes the model's output.** The router chose that expert for a reason. Some training setups drop or reroute overflow tokens by design, but doing it at serving time to a model that wasn't trained that way can quietly degrade answers, in a way that depends on how busy the server is. A lawyer shouldn't get a worse answer because other lawyers are online.

Placement and replication change *where* the computation happens and not *what* is computed. Prefer them.

### After

The same deployment, a week later:

```
                     before    after
imbalance             2.52     1.18
time per layer        2.5 ms   1.2 ms
tokens/s             4,400     8,700
₹ per 1M tokens        ₹126     ₹64
extra hardware           —      none
```

### Reading the diagram

The picture is unchanged: an MoE router fanning out to three boxes of experts. **Imagine that 60% of the arrows from the router go to the middle box.** Say what the other two boxes are doing for the duration of the layer. Then describe two changes you could make to what is drawn inside those boxes, without touching the model.

### What an interviewer will push on

*"Throughput on your MoE deployment has halved, with no change in request volume. What would you look at?"* Expert imbalance. Each layer waits for its most loaded GPU, so a shift in traffic mix that concentrates tokens on a few experts can halve throughput. I'd measure max-over-mean tokens per GPU, then rebalance expert placement from production statistics and replicate the hottest experts, rolling the new layout out on a fresh instance.

> **New words**
> - **Expert imbalance (skew):** uneven distribution of tokens across experts or the GPUs holding them.
> - **Expert replication:** keeping several copies of a heavily used expert and splitting its tokens between them.
> - **Straggler:** the slowest participant in a synchronised step, which determines the step's duration.

### Check yourself

**1. Token counts on four GPUs are 300, 300, 300 and 900. What is the imbalance, and roughly how much faster would the layer be if it were balanced?**
The mean is 450, so the imbalance is 2. Perfect balance would roughly halve the layer time.

**2. Why is rerouting overflow tokens to a different expert a riskier fix than replicating the hot expert?**
Rerouting changes which computation is applied to the token and so can change the model's output. A replica performs the identical computation on another GPU.

## 5
### "Here are all 900 pages"

A partner at one of the law firms discovers that the model accepts very long inputs, and does the obvious thing. **They attach the complete record of an arbitration, 900 pages of pleadings, contracts and correspondence, about 500,000 tokens, and type:**

> When did the respondent first admit the delivery was late?

It is a great use of the product. **And it takes down the deployment for everybody else for several minutes.** This step is about why one request can do that. It has nothing to do with experts, and everything to do with a data structure we have mentioned in passing: the KV cache.

### What attention has to remember

When a model generates a token, **it looks back at every previous token.** That is what attention is. To write the word after *"the respondent admitted on"*, it needs to consult the 500,000 tokens before it.

Looking at a previous token means using two vectors that were computed for it: **a key**, roughly *what am I about?*, and **a value**, roughly *what do I contribute if you find me relevant?*

Those could be recomputed every time. That would mean reprocessing 500,000 tokens for every single word of the answer. **So they are computed once and kept.** That store is the **KV cache**: the keys and values of every token so far, for every layer.

### How big is one token?

It can be calculated exactly, and it is worth doing once by hand. For each token, we store a key and a value, in every layer, for every KV head:

```
bytes per token  =  2                key and value
                  × layers           80
                  × kv_heads         8
                  × head_dim         128
                  × bytes per number 2      (16-bit)

                 =  2 × 80 × 8 × 128 × 2
                 =  327,680 bytes
                 ≈  320 KB
```

**Every token of input costs 320 kilobytes of GPU memory.** The word *"the"* costs 320 KB. These are the dimensions of a typical 70B model.

### Now multiply

```
tokens        KV cache      for comparison

     1,000      0.3 GB      a long email
    10,000      3.2 GB      a short contract
   100,000       32 GB      a book
   500,000      160 GB      the arbitration record
 1,000,000      320 GB

the model's own weights, at 8 bits:   70 GB
```

Look at the fourth row against the last line. **The partner's one question needs more than twice as much memory as the entire model.** Two whole 80 GB GPUs, filled with nothing but the notes for a single request. That is the summary of this step: **the cache outgrows the model.**

### What that does to everyone else

Recall from step 3 that an MoE deployment is efficient because hundreds of requests share it. **Each of those requests needs cache space too**, from the same pool:

```
KV pool on the deployment: 300 GB

a normal afternoon
  400 chats × 0.6 GB      = 240 GB    400 people served, batch of 400

the partner presses Enter
  1 request              = 160 GB
  remaining for chats    = 140 GB  →  ~230 chats fit
                                      170 people queue or are evicted
```

**One person displaced 170.** And with the batch nearly halved, the cost per token for everyone remaining has risen as well.

### The other cost: time

Memory is half of it. **Before the first word of the answer, the model must read the 500,000 tokens**, and attention makes long reading disproportionately expensive, since each token is compared with all the tokens before it:

```
double the length  →  about 4× the attention work

prompt of  10k tokens     ~1 s to first token
prompt of 100k tokens    ~20 s
prompt of 500k tokens     ~4 minutes
```

The figures depend on hardware. **The shape doesn't: it is quadratic.** So the partner watches a spinner for four minutes, and if the prefill isn't chunked, everyone sharing those GPUs freezes during it.

And generation is slower too: **every output token has to read the whole 160 GB cache.** Their answer trickles out at a few tokens a second.

### A calculator worth keeping

Capacity questions about long context are all this function:

```python
def kv_gb(tokens: int, layers=80, kv_heads=8, head_dim=128,
          bytes_per=2) -> float:
    per_token = 2 * layers * kv_heads * head_dim * bytes_per
    return tokens * per_token / 1e9

kv_gb(4_000)                  #   1.3 GB
kv_gb(500_000)                # 163.8 GB
kv_gb(500_000, bytes_per=1)   #  81.9 GB   8-bit cache
kv_gb(500_000, kv_heads=2)    #  41.0 GB   fewer KV heads
```

The last two lines are a preview of the next step: **each factor in that product is a place to push.**

### "But the model supports a million tokens"

A distinction worth making for a product manager, and in an interview. **A context window of a million tokens is a statement about what the model can accept. It is not a statement about what your deployment can serve.** The window is a property of the model. The number of such requests you can run at once is a property of how much memory you bought.

There is a third question too, which is **how well the model uses it.** Models that can find a single fact in a long input are often much less reliable at reasoning over all of it, and material in the middle of a long context tends to be used less well. So *can we fit it?* and *will the answer be good?* are separate tests.

### Where to put it

If long requests must be supported, GPU memory isn't the only place a cache can live. **The new box in the diagram is a KV store tier**: cold cache is kept in CPU memory or on fast SSD and brought to the GPU when needed.

```
              capacity     speed        good for
GPU HBM        80 GB      3,000 GB/s   requests running now
CPU memory      1 TB         50 GB/s   a conversation paused 5 minutes
NVMe SSD       10 TB          5 GB/s   the arbitration record, for tomorrow
```

This doesn't make the running request smaller. **It changes what happens between requests.** The partner will ask a second question about the same record in ten minutes. Without a tier, that means four more minutes of prefill and 160 GB held on the GPU while they think. **With one, the cache is moved off the GPU while they read and restored in seconds when they type.**

It is prefix caching, with somewhere bigger to keep the prefix.

### Admission, by memory

The minimum protection, which should exist on day one: **cap context length per pool, and admit long requests against an explicit memory budget.**

```python
def admit(req, pool):
    need = kv_gb(req.prompt_tokens + req.max_tokens)
    if req.prompt_tokens > pool.max_context:
        raise TooLong(limit=pool.max_context,
                      hint="use the long-document workspace")
    if need > pool.kv_free():
        raise Busy(retry_after=pool.estimated_wait(need))
    return pool.reserve(need)
```

With that, the partner's request goes to a pool built for it, where it queues behind other long documents, **and the 400 people chatting never know it happened.**

### Reading the diagram

A new box: a **KV store tier**, with an arrow into the model. **Trace the partner's two questions, asked ten minutes apart.** For each, say what is in GPU memory, what is in the tier box and roughly how long they wait for the first word. Then point to the box that should have stopped the first question from affecting anyone else.

### What an interviewer will push on

*"Why is serving long-context requests expensive?"* The KV cache grows linearly with context: around 320 KB per token for a typical 70B model, so a 500k-token request needs about 160 GB, more than the weights. That displaces many concurrent requests. Prefill attention is also quadratic, so time to first token grows steeply. I'd isolate long requests in their own pool with memory-based admission and keep reusable caches in a CPU or SSD tier.

> **New words**
> - **KV cache:** the stored key and value vectors for all processed tokens, used by attention when generating further tokens.
> - **Context window:** the maximum number of tokens a model can take into account in one request.
> - **KV tiering:** holding cache in slower, larger storage and moving it to GPU memory when needed.

### Check yourself

**1. A model has 60 layers, 8 KV heads, head dimension 128 and a 16-bit cache. How much cache does a 50,000-token request need?**
Per token: 2 × 60 × 8 × 128 × 2 = 245,760 bytes, about 240 KB. For 50,000 tokens, about 12 GB.

**2. A product manager says the model supports 1M tokens, so we can offer 1M-token uploads to all users. What two questions do you ask?**
How many such requests must run at the same time, since each may need hundreds of gigabytes of cache, and whether answer quality over inputs that long has been evaluated.

## 6
### Four levers

The KV cache is a product of factors, and we wrote it down exactly in the last step:

```
cache  =  2 × layers × kv_heads × head_dim × bytes × tokens
```

**Which means the ways to make it smaller can be read off the formula.** This step takes them in order, from the one decided by the model's designers to the one decided by you this afternoon.

### Lever 1: fewer KV heads

Attention in a transformer is split into several parallel *heads*, say 64 of them, each looking for different relationships. **Originally, each head stored its own keys and values.** 64 heads, 64 sets of K and V for every token.

Then it was noticed that **several heads can share one set of keys and values with little loss in quality.** They still ask different questions, and they consult the same notes.

```
MULTI-HEAD (MHA)         64 query heads, 64 KV heads
  Q Q Q Q Q Q Q Q ...
  │ │ │ │ │ │ │ │
  K K K K K K K K ...    2.5 MB per token

GROUPED-QUERY (GQA)      64 query heads, 8 KV heads
  Q Q Q Q Q Q Q Q ...
  └─┴─┴─┴─┴─┴─┴─┘
         K         ...   320 KB per token      8× smaller

MULTI-QUERY (MQA)        64 query heads, 1 KV head
  Q Q Q Q Q Q Q Q ...
  └─┴─┴─┴─┴─┴─┴─┘
         K               40 KB per token      64× smaller
```

**Grouped-query attention** is standard in most current open models. DeepSeek's models go further with **multi-head latent attention**, which stores a compressed vector per token and reconstructs K and V from it.

You don't get to change this after training. **You do get to choose the model**, and if long context matters to your product, KV bytes per token belongs in the comparison. It is in the model's `config.json`:

```python
def kv_bytes_per_token(cfg, bytes_per=2):
    kv_heads = cfg.get("num_key_value_heads", cfg["num_attention_heads"])
    head_dim = cfg["hidden_size"] // cfg["num_attention_heads"]
    return 2 * cfg["num_hidden_layers"] * kv_heads * head_dim * bytes_per
```

### Lever 2: fewer bits per number

The keys and values are normally stored as 16-bit numbers. **They can be stored in 8.** It is the same idea as quantising weights, applied to the cache, and it halves it:

```
500k-token arbitration record

16-bit cache   160 GB    2 GPUs
 8-bit cache    80 GB    1 GPU
```

In vLLM it is a flag:

```bash
vllm serve legal-moe --kv-cache-dtype fp8
```

Quality loss is usually small and not guaranteed to be zero, **and it can show up specifically in long inputs.** So evaluate it on long documents from your own product, and not only on a short benchmark.

### Lever 3: don't compute the same cache twice

The first two levers shrink a cache. **The third avoids making a second one.**

Watch what a firm working on that arbitration does over a week: six lawyers, hundreds of questions, **all beginning with the same 500,000 tokens.** Without care, that is hundreds of four-minute prefills and many copies of the same 160 GB.

With **prefix caching**, the record's cache is computed once and every question reuses it:

```
                       prefills   GPU-minutes   TTFT
no reuse, 300 questions   300        1,200      ~4 min each
prefix cache                1            4      ~2 s after the first
```

Three things make it work in practice, all from earlier lessons:

- **The document goes first in the prompt and the question last**, since a match stops at the first difference
- **Questions about one matter are routed to the instance holding its cache**
- **Between sessions the cache lives in the KV store tier**, and is restored in seconds in the morning

And for this product there is a fourth: **scope the cache to the firm.** Another firm must never get a hit, even a timing hit, on a privileged document.

### Lever 4: separate by length

The last lever doesn't shrink anything. **It stops the large things from hurting the small ones.** Give each length class its own pool, sized for it:

```yaml
pools:
  short:                # chat, research questions
    max_context: 8192
    max_concurrent: 512
    promise: ttft < 1s

  medium:               # a contract
    max_context: 65536
    max_concurrent: 48
    promise: ttft < 10s

  long:                 # a case record
    max_context: 524288
    max_concurrent: 4
    kv_dtype: fp8
    promise: progress shown, ttft < 5 min
```

Read the `promise` lines. **Different lengths get different promises**, and the UI for the long pool is different too: it shows *Reading 900 pages… 40%* instead of a spinner. A four-minute wait with a progress bar is a feature. The same wait in a chat box is a bug.

### All four together

On the arbitration record:

| | Cache for the record | TTFT, second question | Chat users affected |
|---|---:|---:|---|
| As deployed originally | 160 GB | 4 min | **170 displaced** |
| + GQA model (already had it) | 160 GB | 4 min | 170 displaced |
| + 8-bit cache | **80 GB** | 3.5 min | 85 displaced |
| + prefix cache and tier | 80 GB, shared | **~8 s** | 85 displaced |
| + separate long pool | 80 GB, shared | ~8 s | **None** |

### And a lever that isn't on the formula

Now the callout on this step, which is the most valuable sentence in it: **ask whether retrieval would do the job for a tenth of the tokens.**

Read the partner's question again:

> When did the respondent first admit the delivery was late?

**The answer is in one email.** To find it, we loaded 900 pages into a model. A search over the record would have found the twenty relevant pages, about 12,000 tokens, and given only those to the model:

| | **Full context** | **Retrieve, then ask** |
|---|---:|---:|
| Tokens into the model | 500,000 | 12,000 |
| KV cache | 160 GB | **4 GB** |
| Time to first token, first question | 4 min | **~3 s** |
| Cost per question, roughly | ₹400 | **₹10** |
| Needs | Memory | A search index over the record |

Forty times cheaper. So the decision is about the *kind of question*:

| Question | Better served by |
|---|---|
| *When did they first admit it was late?* | **Retrieval.** A fact in one place |
| *What does clause 14.2 say?* | **Retrieval** |
| *Summarise how the claimant's position changed over two years* | **Long context.** It needs all of it |
| *Is there anything in this record that contradicts our witness?* | **Long context**, or many retrievals. Missing one is costly |
| *Rewrite this 60-page agreement with the new party names* | Long context |

A good product offers both and routes between them. **A million-token window is a capability, and not a default.**

### In code, roughly

```python
async def answer(question, matter):
    kind = await classifier.kind(question)     # lookup | whole-record

    if kind == "lookup":
        passages = await search(matter.index, question, k=20)
        hit = await short_pool.ask(question, passages)
        if hit.found:
            return hit

    return await long_pool.ask(question, document=matter.full_text)
```

Note the fall-through. **If retrieval doesn't find an answer, the long path is still there.**

### Reading the diagram

The change line says **KV store tier and length classes.** Both are now on the diagram. **Place each of the four levers on it: two are properties of boxes, one is a box and one is a routing decision.** Then draw in the alternative from the callout, and say which box it would let you not have.

### What an interviewer will push on

*"Users want to query 500-page documents and it's too expensive. What options do you have?"* Reduce cache size with a GQA or latent-attention model and an 8-bit KV cache, reuse the document's cache across questions with prefix caching and a CPU or SSD tier and isolate long requests in their own pool. And first ask whether the questions need the whole document: for lookups, retrieval over the document and a short prompt is often forty times cheaper.

> **New words**
> - **Grouped-query attention (GQA):** an attention variant in which several query heads share one set of keys and values.
> - **KV cache quantisation:** storing cached keys and values in fewer bits.

### Check yourself

**1. Model X has 32 KV heads and model Y has 4, otherwise similar. For 100k-token requests, what is the practical difference?**
Y's cache is about an eighth the size, so roughly eight times as many such requests fit in the same GPU memory.

**2. A user asks a 700-page manual "what torque for the rear axle bolt?" Would you send the manual to the model?**
No. It is a lookup. Retrieve the few relevant pages and send those. It will be far faster and cheaper.

## 7
### GPU 11

The big deployment is a success. To serve a 671B model with room for large batches, **one instance spans 16 GPUs on two servers**: experts spread across all sixteen, tokens travelling between them at every layer.

At 10:26 on a Wednesday, GPU 11 reports an uncorrectable memory error and drops off the bus.

**How much of the model is still working?** Intuition says fifteen sixteenths. The answer is none of it.

### Why none

GPU 11 held, say, experts 177 to 192 of every layer. The next token arrives at layer 1, the router says *expert 183* and **expert 183 no longer exists.** There is no sensible way to continue. And the all-to-all exchange that happens in every layer is a collective operation: **it waits for all sixteen participants, one of which will never answer.**

```
10:26:04   GPU 11 fails
10:26:04   15 healthy GPUs enter the next all-to-all
           and wait for GPU 11
10:26:04   ...
10:26:34   collective timeout. the job aborts

all 16 GPUs idle. 600 conversations in progress: gone
```

**One card out of sixteen, and 100% of the instance is down.** That is the summary of this step: a big group is a big failure domain.

### The arithmetic of bigger

It is worse than it sounds, because **more GPUs in a group also means more chances for one to fail.** Suppose a GPU has an incident, hardware, driver or cable, about once every 500 days:

```python
def mean_days_between_failures(gpus: int, per_gpu_days=500) -> float:
    return per_gpu_days / gpus

mean_days_between_failures(2)    # 250   dense 70B on 2 GPUs
mean_days_between_failures(16)   #  31   MoE on 16
mean_days_between_failures(64)   #   8   MoE on 64
```

So a 16-GPU instance fails about **eight times as often** as a 2-GPU one, **and each failure takes out eight times as much capacity.** Both factors go the wrong way.

| | **4 instances of a dense model, 4 GPUs each** | **1 MoE instance on 16 GPUs** |
|---|---|---|
| GPUs | 16 | 16 |
| One GPU fails | **75% of capacity keeps serving** | **0% keeps serving** |
| Conversations interrupted | A quarter | All |
| Recovery | One small instance restarts | One big instance reloads |

### Noticing

The first job is to find out quickly. In the timeline above, **thirty seconds were spent waiting for a timeout**, and default timeouts for collective operations can be ten minutes or more. For serving, set them short, and don't rely on them alone:

```python
def instance_healthy(inst, now: float) -> bool:
    if any(g.xid_error or not g.responding for g in inst.gpus):
        return False
    if inst.running_requests > 0 and now - inst.last_token_at > 5:
        return False          # work to do, nothing coming out
    return True
```

The router should stop sending to the instance the moment this is false.

### Recovering

Now bring it back. **How long does that take for a 670 GB model?** This is the number nobody has measured until they need it:

```
drain and kill the dead instance                30 s
find 16 healthy GPUs                            ?
load 670 GB of weights
   from object storage                        18 min
   from local NVMe, already cached             3 min
distribute, initialise the group                1.5 min
compile kernels, warm up                        1.5 min
                                              ───────
cold                                         ~22 min
with weights cached                          ~ 6 min
```

**Six to twenty-two minutes of outage, from one memory error.** And the question mark on the second line: if the failed server has to go away for repair, there may not *be* sixteen healthy GPUs.

### Keep a spare group

Which leads to the first callout: **keep a spare group and measure reload time.**

A spare **GPU** doesn't help much, since the unit that fails is the instance. **A spare instance does**: a second set of sixteen, weights already loaded, ready to take traffic.

```
          instance A   16 GPUs   serving
          instance B   16 GPUs   serving
          instance C   16 GPUs   warm spare   ◀── running batch jobs
                                                  until needed
```

With it, 10:26 goes differently:

```
10:26:04   GPU 11 fails on instance A
10:26:09   health check: no tokens for 5 s. A marked unhealthy
10:26:09   router: new traffic → B and C
           C drops its batch work
10:26:10   in-flight requests on A that had sent nothing: retried
           those mid-answer: "something went wrong, try again"
10:32      A reloaded on repaired or replacement hardware.
           becomes the new spare
```

**Five seconds of disruption instead of twenty minutes.** A spare group is expensive, and keeping it busy with preemptible batch work, such as overnight document indexing, recovers much of the cost.

The sizing rule is the familiar N+1, **where the unit is a whole group.** That is a real argument in capacity planning: N+1 on 2-GPU instances costs 2 GPUs, and N+1 on 64-GPU instances costs 64.

### Measure the reload, for real

The second half of the callout. **Reload time is a number you should know from a drill and not from an estimate.** Once a month, kill an instance on purpose and time it:

```
drill, November                 drill, December
detect          31 s            detect           5 s
failover        2 min           failover         6 s
reload         24 min           reload         6 min 10 s

found: weights weren't cached   found: one node had an old
on the replacement nodes        driver. fixed
```

Every drill finds something. It is much better to find it on a Tuesday afternoon that you chose.

### Limit the group size

A design lever, for before the cluster is bought. **Use the smallest group that serves the model well.** A wider expert-parallel group gives more memory for batching and better throughput, and it enlarges the failure domain. If the model serves acceptably on 8 GPUs with 8-bit weights, three 8-GPU instances may be a better fleet than one of 16 plus a spare.

And **keep each group inside as few failure domains as possible**: ideally one server, or one NVLink domain. Spreading a group over four servers means any of four power supplies can take it down.

### Degrade, if it comes to it

Last line of defence, for the day two instances fail together. **Have a smaller model ready to answer.** A dense 70B on 4 GPUs, running all the time for this purpose, and a routing rule:

```yaml
fallback:
  when: healthy_instances(moe-671b) == 0
  use: dense-70b
  notice: "Running in reduced mode. Answers may be less detailed."
  exclude: [long-context]        # say it's unavailable instead
```

### The whole answer, in one minute

> "An MoE model keeps all experts in memory but computes only a few per token, so it's cheap per token and expensive to keep idle. I'd run it expert-parallel inside a fast interconnect, concentrate traffic for large batches and rebalance or replicate hot experts from production measurements. Long context is a KV memory problem: I'd use a GQA model, an 8-bit cache, prefix caching with a storage tier and a separate pool, and prefer retrieval for lookups. Since one GPU failure takes out a whole group, I'd keep a warm spare group and drill the recovery."

### Reading the diagram

The complete picture. **Put an X through the middle box of experts and say what the other two expert boxes can do now.** Then draw what has to exist, somewhere off the edge of this diagram, for the person asking a question at 10:26:10 to get an answer. Label it with its cost in GPUs.

### What an interviewer will push on

*"Your model instance spans 16 GPUs. One fails. What happens and how do you design for it?"* The whole instance stops, since every layer needs all expert shards and collectives block on the missing rank, and reloading hundreds of gigabytes takes minutes. I'd detect it by GPU errors and lack of token progress, route to a warm spare group kept busy with preemptible work, retry only requests that hadn't streamed and measure recovery time in regular drills. I'd also keep groups as small as the model allows.

> **New words**
> - **Failure domain:** the set of things that stop working together when one component fails.
> - **Collective operation:** a communication step in which all GPUs in a group must participate before any can continue.
> - **Spare group:** a complete, idle or preemptible set of GPUs ready to replace a failed model instance.

### Check yourself

**1. A GPU fails on average once every 600 days. Roughly how often does a 24-GPU instance go down from GPU failures?**
About every 25 days.

**2. Why is one spare GPU of little use for a 16-GPU MoE instance?**
Recovering means reforming the whole group and reloading weights, which takes minutes. A warm spare instance with weights already loaded can take traffic in seconds.

**3. A team keeps a spare 16-GPU group and finance asks why it sits idle. What do you propose?**
Run preemptible batch work on it, such as offline evaluation or document processing, and evict that work when the group is needed for failover.
