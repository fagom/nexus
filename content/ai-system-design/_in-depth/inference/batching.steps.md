## 1
### One GPU, three hundred people

It is 11 am on a weekday at a company that offers an AI writing assistant to students. In the last second:

- **Farhan** asked for a synonym for *important.* The answer will be about 15 tokens
- **Divya** asked for feedback on her essay. About 400 tokens
- **Sam** asked for a full outline of a dissertation. About 2,500 tokens
- And forty other people asked for other things

All of them are going to be served by the same model on the same GPUs. **The question of this lesson is how.** It turns out to be a scheduling problem, a very nice one, and getting it right changes the cost of the product by more than an order of magnitude.

### Why not one at a time?

The simplest server takes a request, generates the whole answer and then takes the next. It is correct, and it is ruinous, for a reason from the inference basics lesson.

To generate **one token**, the GPU has to read **every weight in the model** from memory. For a 70B model, that is 140 GB. **The read takes most of the time and the arithmetic takes almost none of it.**

But here is the thing about that read. **Once the weights are on their way through the chip, they can be applied to many sequences at once.** The next token for Farhan, the next token for Divya and the next token for Sam all need the same 140 GB.

```
one at a time

  read 140 GB ──▶ 1 token for Farhan
  read 140 GB ──▶ 1 token for Divya
  read 140 GB ──▶ 1 token for Sam          3 reads, 3 tokens


batched

                   ┌──▶ 1 token for Farhan
  read 140 GB  ────┼──▶ 1 token for Divya
                   └──▶ 1 token for Sam    1 read,  3 tokens
```

Serving a group of sequences together in one forward pass is called **batching.**

### In matrix terms

If you like to see why it is nearly free, it is one line. A layer multiplies the token's vector by the weight matrix. **With a batch, you stack the vectors into a matrix and multiply once.**

```python
# one user
y = x @ W                  # x: (1, 8192)    W: (8192, 8192)

# 160 users
Y = X @ W                  # X: (160, 8192)  same W, same read
```

The second line does 160 times the arithmetic and reads `W` once. Since arithmetic was not the bottleneck, **it takes barely longer.**

### What it is worth

Illustrative numbers for one node at $29 an hour:

| Sequences in the batch | Time per step | Tokens per second | **Cost per million tokens** |
|---:|---:|---:|---:|
| 1 | 20 ms | 50 | **$161** |
| 8 | 22 ms | 360 | $22 |
| 32 | 27 ms | 1,185 | $6.80 |
| **160** | **55 ms** | **2,900** | **$2.80** |

Read the first and last rows. **A 57× difference in cost per token, from the same hardware and the same model.** Each user's text arrives at 18 tokens a second in place of 50, which is still faster than they can read.

It is the economics of a bus. **The fuel for the journey barely changes whether there is one passenger or forty.**

### What limits the batch

If bigger is cheaper, why stop at 160? Three things push back:

1. **KV cache memory.** Every sequence in the batch needs its own cache. Eventually they don't fit
2. **Compute.** With enough sequences, the arithmetic finally takes as long as the read, and steps get slower in proportion
3. **Per-user speed.** A longer step is a longer gap between tokens for everybody in it

So the practical definition of capacity is **the largest batch that still meets your latency target.**

### The hard part

So far this sounds easy: collect requests, run them together. Look back at the three people, though.

```
Farhan   ██                                          15 tokens
Divya    ████████████                               400 tokens
Sam      ████████████████████████████████████████  2,500 tokens
```

**They don't arrive at the same moment, and they don't finish at the same moment.** Farhan will be done in under a second. Sam will take over two minutes. And while they are being served, more people will arrive.

**What should a "batch" even be, when its members come and go independently?** The obvious answer is wrong in an instructive way, and it is the next step.

### Reading the diagram

**Requests** on the left, and on the right a **GPU batch: 160 seqs · decode + prefill chunk.** *Seqs* is sequences, one per user being served. Two phrases in that label will be explained by the end of the lesson, *decode* and *prefill chunk.* For now, say why the number is 160 and not 1, and why it is not 10,000.

### What an interviewer will push on

*"Why is batching so important for LLM serving?"* Decode is memory-bandwidth-bound: each step reads all the weights to produce one token per sequence. Batching applies one read to many sequences, so throughput scales almost linearly at first and cost per token falls by an order of magnitude or more. The limits are KV cache memory, eventual compute saturation and the per-user latency target.

> **New words**
> - **Batching:** processing several requests' tokens together in one forward pass.
> - **Sequence:** one request's stream of tokens, prompt plus generated output.
> - **Decode step:** one forward pass that produces the next token for every sequence in the batch.

### Check yourself

**1. A step takes 30 ms with 1 sequence and 40 ms with 64. What happened to throughput?**
It rose from about 33 tokens a second to 1,600, roughly 48 times.

**2. Why does a batch of requests with very long contexts have to be smaller?**
Each sequence needs its own KV cache, and long contexts make each cache large, so fewer fit in GPU memory.

## 2
### The bus that waits for its slowest passenger

The natural first design is the one you would use for almost any batch job:

1. Wait until you have **4 requests**
2. Run them together
3. **When all 4 are finished**, take the next 4

This is **static batching**, and it is how early LLM serving worked. Let's run it, with a batch of four so it fits on the page.

### Run it

Four requests arrive together. Their answers will need 10, 30, 40 and 200 tokens, though nobody knows that yet.

```
step:     0    10   20   30   40        ...              200
          │    │    │    │    │                           │
slot 1    ████ ·····························idle··········  Farhan   10
slot 2    ████████████ ·····················idle··········  Divya    30
slot 3    ████████████████ ·················idle··········  Kiran    40
slot 4    ████████████████████████████████████████████████  Sam     200

          █ producing a token        · occupying a slot, doing nothing
```

Look at it. **Farhan's answer was complete after 10 steps, and their slot stayed occupied for another 190.** Count the useful work:

```
slot-steps available    4 slots × 200 steps  =  800
slot-steps used         10 + 30 + 40 + 200   =  280
                                                ───
utilisation                                     35%
```

**Two thirds of the capacity was wasted**, and by step 41 the GPU was reading 140 GB of weights to produce a single token for Sam, which is the one-at-a-time case we just escaped.

### It gets worse for the people waiting

While that batch runs, a fifth person arrives. **Meena**, one second after it started. She wants a 15-token answer.

**She waits for Sam to finish his 200 tokens.** At 30 ms a step, that is six seconds of queueing for half a second of work.

```
Meena arrives
     │
     ▼
     ├────────── waiting for a batch she isn't in ──────────┤██  done
     0 s                                                  6 s  6.5 s
```

And some of the finished requests suffer too. In the simplest implementations, **responses are returned when the batch completes**, so Farhan, whose answer was ready in a third of a second, gets it after six.

### You know the name of this problem

It is **head-of-line blocking.** One slow item at the front holds up everything behind it. You have met it in HTTP/1.1, in message queues and at a supermarket till behind somebody with a full trolley.

### Why LLMs make it especially bad

Static batching works fine for an image classifier, where every input takes the same time. **It fails for LLMs because output lengths vary enormously and can't be known in advance.** Look at the real distribution for the writing assistant:

```
output length        share of requests
under 50 tokens      ████████████████  41%
50 – 300             ████████████      31%
300 – 1,000          ███████           19%
over 1,000           ███                9%
```

It is heavy-tailed. **In a batch of 32 drawn from this, you will almost certainly include at least one long one**, since the chance of none is `0.91³² ≈ 5%`. So nearly every batch runs for as long as a long answer, with most of its slots idle. **The bigger you make the batch, the worse this gets.**

### A small simulation

If you want to convince yourself, it is fifteen lines:

```python
import random

def length():
    r = random.random()
    if r < 0.41: return random.randint(5, 50)
    if r < 0.72: return random.randint(50, 300)
    if r < 0.91: return random.randint(300, 1000)
    return random.randint(1000, 2500)

def utilisation(batch_size, trials=5000):
    used = total = 0
    for _ in range(trials):
        lens = [length() for _ in range(batch_size)]
        used  += sum(lens)
        total += max(lens) * batch_size
    return used / total

for b in (4, 32, 160):
    print(b, round(utilisation(b), 2))
# 4   0.40
# 32  0.20
# 160 0.17
```

**At a batch of 160, five sixths of the slot time is idle.** The batching that was supposed to make serving cheap has mostly been given back.

### Patches that don't fix it

Each of these occurs to people, and it is worth knowing why they fall short:

| Idea | Why it's not enough |
|---|---|
| **Cap output at 200 tokens** | Sam wanted an outline. You have broken the product |
| **Group requests by expected length** | Lengths are hard to predict, and requests wait to find partners |
| **Don't wait for a full batch**, start after 50 ms | Helps arrival delay. **Finished slots still sit idle** |
| **Smaller batches** | Less idle time, and you've given up the reason for batching |

### What the diagnosis suggests

Look back at the four-slot picture and ask what you would want to happen at step 10. **Farhan's slot just became free. Meena is waiting. Put Meena in it. Now. In the middle of the batch.**

It sounds like it shouldn't be allowed, because we think of a batch as a unit. **But nothing about the computation requires it to be.** That observation is the next step.

### Reading the diagram

The picture hasn't changed from the previous step, and that is deliberate: the problem is invisible at this level. **Inside that one box, 160 slots are finishing at different times.** Imagine watching them over ten seconds and describe what the box would look like under static batching at second 1 and at second 9.

### What an interviewer will push on

*"What's wrong with static batching for LLMs?"* Output lengths are highly variable and unknown in advance, so sequences that finish early leave their slots idle until the longest one completes, and new arrivals wait for the whole batch. Utilisation can fall below 25% and short requests suffer head-of-line blocking. Continuous batching fixes both.

> **New words**
> - **Static batching:** forming a batch and running it until every member has finished.
> - **Head-of-line blocking:** later items being delayed because a slow earlier item occupies the resource.
> - **Heavy-tailed:** a distribution in which a minority of items are far larger than the typical one.

### Check yourself

**1. A static batch of 3 has output lengths 20, 20 and 200. What fraction of slot-steps do useful work?**
240 of 600, which is 40%.

**2. Why does increasing the batch size make static batching's utilisation worse?**
A larger batch is more likely to contain a very long output, and every other slot idles until that one finishes.

## 3
### The roller coaster and the ski lift

Think about two ways of carrying people up a hill.

**A roller coaster** loads a full train, runs the whole circuit and unloads. If one person wants to get off early, too bad.

**A ski lift** never stops. Chairs keep moving. **Whenever a chair is free, the next person in the queue sits down, and whenever somebody reaches their stop, they get off.**

Static batching is the roller coaster. **This step is the ski lift.**

### The observation that allows it

Look closely at what generation is. It is a loop, and **each iteration produces one token for each sequence:**

```python
while True:
    tokens = model.step(batch)     # one token per sequence
```

Now ask: **does iteration 11 need to contain the same sequences as iteration 10?**

No. Each sequence has its own tokens and its own KV cache, and they don't interact with each other at all. **Between one step and the next, you can remove some and add others.** So the unit of scheduling shouldn't be the request or the batch. **It should be the step.**

That is **continuous batching**, also called in-flight batching or iteration-level scheduling. It was introduced in a 2022 system called Orca.

### The scheduler

The whole idea is about fifteen lines:

```python
running, waiting = [], deque()

def serve_forever():
    while True:
        # 1. let finished sequences leave
        for seq in [s for s in running if s.done]:
            seq.close()
            kv.release(seq)
            running.remove(seq)

        # 2. fill the free slots from the queue
        while waiting and len(running) < MAX_SEQS:
            seq = waiting.popleft()
            prefill(seq)
            running.append(seq)

        # 3. one token for everybody
        if running:
            for seq, tok in zip(running, model.step(running)):
                seq.emit(tok)          # streamed to the user
```

Three phases, **repeated every 30 milliseconds or so: evict the done, admit the new, step.**

### Run it on the same traffic

The four requests from before, four slots, with Meena and two others arriving while it runs:

```
step:     0    10   20   30   40   50   60 ...            200
          │    │    │    │    │    │    │                  │
slot 1    FFFF MMMMMM PPPPPPPPPPPPPPPPPPPPPP ...
slot 2    DDDDDDDDDDDD QQQQQQQQQQQQQQQQQQQQQ ...
slot 3    KKKKKKKKKKKKKKKK RRRRRRRRRRRRRRRRR ...
slot 4    SSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSS

   F Farhan leaves at 10   ──▶  M Meena takes the slot
   D Divya  leaves at 30   ──▶  Q takes it
   K Kiran  leaves at 40   ──▶  R takes it
   M Meena  leaves at 25   ──▶  P takes it
```

**There are no dots.** Sam is still writing their outline in slot 4, and it bothers nobody.

### Compare what people experience

| | **Static** | **Continuous** |
|---|---:|---:|
| Farhan, 10 tokens, receives the answer after | 6.0 s | **0.3 s** |
| Meena, arrives mid-run, waits to start | 6.0 s | **0.3 s** |
| Sam, 200 tokens | 6.0 s | 6.0 s |
| **Slot utilisation** | **35%** | **~98%** |
| Throughput, real traffic | Baseline | **Several times higher** |

Look at Sam's row. **The long request is no worse off, and everybody else is dramatically better off.** It is unusual for a scheduling change to improve latency and throughput at the same time, and this one does.

### The catch: a new arrival needs prefill

One detail in the code deserves a second look. In phase 2, `prefill(seq)`. **A new sequence can't join decoding until its prompt has been processed**, and that takes time, during which the step is longer for everyone.

For Meena's 200-token prompt, that is a few tens of milliseconds and nobody notices. **For a 50,000-token prompt, it is several seconds, and all 159 other users' text freezes.** Hold that thought. It is step 5.

### Where you get it

You don't write this. **vLLM, TGI, TensorRT-LLM and SGLang all do continuous batching by default**, and so does every major hosted API. What you do is configure and reason about it. The settings that matter:

```bash
vllm serve my-model \
  --max-num-seqs 160 \
  --max-num-batched-tokens 8192 \
  --gpu-memory-utilization 0.90
```

- `max-num-seqs` is the number of chairs on the lift
- `max-num-batched-tokens` caps how much work one step may contain, prefill included
- `gpu-memory-utilization` is how much memory the engine may claim, most of which becomes KV cache

### Streaming fits naturally

Note `seq.emit(tok)` in the scheduler. **Each token is available the moment its step completes**, so it can be sent to the user immediately over server-sent events. And the reverse path matters too: **if a user closes the tab, mark their sequence done.** It leaves at the next step and frees its slot and its cache. Forgetting to propagate cancellations is a real and expensive bug, with GPUs writing essays for people who have left.

### Reading the diagram

The loop has appeared. **Requests** go into a **scheduler queue**, the **scheduler, every step: evict done, admit new**, feeds the **GPU batch** and completed ones go to **finished → leave.** Trace Meena through it, box by box. Then read the change line, **+ continuous batching**, and say what the unit of scheduling was before and after.

### What an interviewer will push on

*"Explain continuous batching."* Scheduling happens at the granularity of a decode step. After each step, finished sequences are removed and waiting requests are admitted into the free slots, subject to KV memory. Short requests leave as soon as they're done and new ones don't wait for the batch, so utilisation and throughput rise and queueing delay falls. The main complication is prefill for new arrivals interfering with ongoing decodes.

> **New words**
> - **Continuous batching:** adding and removing sequences from the running batch between decode steps.
> - **Scheduler:** the component that decides which requests run in the next step.
> - **Admission:** moving a request from the waiting queue into the running batch.

### Check yourself

**1. Under continuous batching, a 5-token request arrives while a 3,000-token request is running and a slot is free. Roughly what does it wait for?**
The current step to finish and its own prefill, typically tens of milliseconds. It doesn't wait for the long request.

**2. A user closes the browser halfway through a long answer. What should happen?**
The cancellation should reach the scheduler so the sequence is removed at the next step and its slot and KV blocks are freed.

## 4
### The other kind of full

The ski lift has 160 chairs. Traffic is high, the queue has people in it and only 90 chairs are occupied. **Why won't the scheduler admit anybody?**

Because chairs were never the only limit. **Every sequence also needs memory for its KV cache**, and the memory has run out first.

### Admission is a memory decision

From the previous lesson: a 70B-class model needs about 0.33 MB of GPU memory per token of each sequence, allocated in blocks of 16 tokens from a shared pool. So the question the scheduler asks before admitting a request is **do I have the blocks for it?**

```python
def can_admit(seq, pool, watermark=0.90):
    need = ceil(len(seq.prompt_tokens) / 16)
    used_after = pool.used + need
    return used_after <= pool.total * watermark
```

Two things to notice. **It checks for the prompt**, which is the only length that is known. And it admits only up to a **watermark** of 90%, deliberately leaving room, for a reason that is the interesting part of this step.

### Everyone inside is still growing

Admitting a request is not the end of its memory use. **Every decode step adds one token to every running sequence.** So a pool that was 90% full gets fuller, step by step, with nobody new arriving.

```
step 0     160 seqs   ████████████████████████████░░░  90% used
step 200   160 seqs   █████████████████████████████░░  94%
step 450   160 seqs   ██████████████████████████████░  98%
step 520   sequence 37 needs one more block...
           free blocks: 0                             ◀── now what?
```

It is a hotel that has checked in guests without asking how many nights they are staying. **And one of them now wants to extend, and there are no rooms.**

### Somebody has to step out

The scheduler has one real option: **preempt** a running sequence, taking its blocks away so that the others can continue. There are two ways to do it.

**Recompute.** Free its blocks entirely and put it back at the front of the queue. When there is room again, **run prefill on its prompt plus everything it had generated so far**, and carry on.

**Swap.** Copy its blocks to CPU memory, and copy them back later.

| | **Recompute** | **Swap** |
|---|---|---|
| Cost to pause | Nothing | A copy over PCIe |
| Cost to resume | **A prefill** of everything so far | A copy back |
| Better when | Sequences are short | **Sequences are very long** |
| Needs | Nothing extra | CPU memory set aside |

vLLM's default is recomputation, partly because prefill is fast and parallel.

### Whom to choose

The usual policy is **the most recently admitted.** It has done the least work, so the least is lost, and it preserves first-come-first-served fairness. In code:

```python
def make_room(running, pool, needed):
    while pool.free_blocks < needed:
        victim = max(running, key=lambda s: s.admitted_at)
        running.remove(victim)
        pool.release(victim)
        waiting.appendleft(victim)      # first in line to return
```

Note `appendleft`. **It goes to the front**, otherwise an unlucky request could be preempted again and again while newcomers pass it.

### What the user sees

Their text is streaming, **and it stops for a second or two, mid-sentence, and then continues.** Nothing is lost and the output is the same. It is just an unexplained stutter.

One in a thousand is fine. **A sustained rate means you are over-committed**, and worse, it can feed on itself: preempted requests need prefill to return, prefill uses capacity, which slows everyone, which keeps sequences alive longer, which uses more memory. **Throughput falls as load rises.** It is the same shape as thrashing in an operating system.

### The dials

So the tuning is about how optimistic to be:

| Setting | Too low | Too high |
|---|---|---|
| Admission watermark | Memory sits unused, requests queue | **Frequent preemption** |
| `max-num-seqs` | Small batches, expensive tokens | Slow steps for everybody |
| Max tokens per request | Truncated answers | One request can take a large share of the pool |

### And the queue needs a limit too

The last piece is ordinary backend engineering, and it is often missing. **If requests arrive faster than they can be served, the waiting queue grows without bound.** After a few minutes, you are dutifully generating answers for people whose clients timed out long ago.

So, the standard protections:

- **A maximum queue length**, beyond which you return `429` with `Retry-After`
- **A deadline**: drop a request that has waited longer than the client's timeout
- **Priorities**: paying users and interactive requests ahead of free tier and batch jobs
- **Per-tenant limits**, so one customer's script can't fill the pool

```python
def submit(req):
    if len(waiting) >= MAX_QUEUE:
        raise TooManyRequests(retry_after=5)
    req.deadline = now() + req.timeout
    waiting.append(req)
```

### What to graph

Four lines on one dashboard explain nearly every serving incident:

```
requests running      is the batch full?
requests waiting      is there a queue?
kv cache usage %      is memory the limit?
preemptions / min     are we over-committed?
```

### Reading the diagram

One new box: **paged KV pool, admission check**, connected to the GPU batch. Now trace two cases. **A request at the head of the queue, when the pool is 95% full.** And **a running sequence that needs a new block when the pool is 100% full.** They end differently, and saying how is the content of this step.

### What an interviewer will push on

*"What happens when an LLM server runs out of KV cache memory mid-generation?"* The scheduler preempts one or more sequences, usually the most recently admitted, freeing their blocks by discarding them for later recomputation or swapping them to CPU memory. To keep that rare, admission stops at a memory watermark. I'd also bound the queue, return 429 under overload, enforce deadlines and alert on preemption rate.

> **New words**
> - **Admission control:** deciding whether to accept a request into the running set based on available resources.
> - **Watermark:** a usage threshold above which no new work is admitted.
> - **Load shedding:** deliberately rejecting requests under overload so the accepted ones succeed.

### Check yourself

**1. A pool has 10,000 blocks of 16 tokens, a 90% watermark and 8,800 blocks in use. Can a request with a 4,000-token prompt be admitted?**
No. It needs 250 blocks, which would take usage to 9,050, above the watermark of 9,000.

**2. During a traffic spike, throughput dropped while GPU memory was 100% used and preemptions soared. What would you change first?**
Lower the admission limit so fewer sequences run at once, and shed or queue the excess. The system is thrashing.

## 5
### Somebody pasted in a novel

The system is running well. 160 students are getting feedback on their essays, text streaming smoothly at 18 tokens a second. Then **Arjun pastes in his entire 180-page thesis**, 80,000 tokens, and asks: *is chapter 3 too long?*

**Every other user's text freezes for six seconds.**

### Why

A new request has to be prefilled before it can decode. And the batch advances in steps. Arjun's prefill is put into the next step, **alongside everyone else's single decode token.**

```
normal steps, 40 ms each

  ├─40─┼─40─┼─40─┼─40─┤   159 users get a token every 40 ms


with Arjun's prefill

  ├─40─┼─40─┼──────────── 6,000 ms ────────────┼─40─┼─40─┤
              one step, containing
              80,000 prefill tokens
              + 159 decode tokens

              everybody waits for it to end
```

A step isn't over until all the work in it is done. **So 159 people wait six seconds for their next word, because of one person's prompt.** It is head-of-line blocking again, returning through the side door.

And with enough traffic, somebody is always pasting in something long, so it shows up as a mysterious **p99 inter-token latency** that is a hundred times the median.

### Fix 1: chunked prefill

The first fix is the classic one for a long job blocking short ones: **cut the long job up.**

Give each step a **token budget**, say 2,048. Decode tokens go in first, since those users are waiting. **Whatever room is left is filled with a slice of any pending prefill.**

```python
BUDGET = 2048

def plan_step(running, prefilling):
    step = [(s, 1) for s in running]        # decodes first
    room = BUDGET - len(step)

    for s in prefilling:
        if room <= 0:
            break
        chunk = min(room, s.tokens_left_to_prefill)
        step.append((s, chunk))
        room -= chunk
    return step
```

Now Arjun's prompt is processed 1,900 tokens at a time, over about 42 steps:

```
  ├──90──┼──90──┼──90──┼──90──┼ ... ┼──90──┼─40─┼─40─┤
   decode  decode  decode               last
   +1900   +1900   +1900                chunk

   everybody still gets a token every ~90 ms
```

Look at both sides of the trade:

| | **Unchunked** | **Chunked** |
|---|---:|---:|
| Worst gap in other users' text | **6,000 ms** | **90 ms** |
| Arjun's time to first token | 6 s | ~4 to 8 s |
| GPU efficiency | Decode-only steps underuse compute | **Better: compute-heavy prefill and memory-heavy decode share a step** |

The last row is a pleasant surprise. **Decode leaves the arithmetic units idle and prefill leaves bandwidth idle**, so mixing them uses both. Chunked prefill is on by default in current versions of vLLM.

### Fix 2: separate the two kinds of work

At larger scale, there is a more structural answer. **Prefill and decode are different workloads, so run them on different machines.** This is called **disaggregated serving.**

```
                 ┌──────────────────┐
  request ─────▶ │  PREFILL pool    │   compute-heavy
                 │  processes the   │   scaled for TTFT
                 │  prompt          │
                 └────────┬─────────┘
                          │  KV cache, over a fast link
                          ▼
                 ┌──────────────────┐
                 │  DECODE pool     │   bandwidth-heavy
  tokens   ◀──── │  generates the   │   big batches,
                 │  answer          │   scaled for TPOT
                 └──────────────────┘
```

Arjun's thesis is read on a prefill node. **The students' decode steps never see it.** Each pool can be sized and tuned for its own target, and even run on different hardware.

The cost is that **the KV cache must be moved between machines.** For Arjun that is 26 GB, so it needs a fast network, and it adds real operational complexity. It makes sense for large deployments and is overkill for a team with two nodes.

### Which fix, when

| Situation | Reach for |
|---|---|
| A few nodes, mixed traffic | **Chunked prefill.** It's a flag |
| Occasional enormous prompts | Chunked prefill, plus **a separate queue or endpoint for huge requests** |
| Dozens of nodes, strict latency SLOs | **Disaggregated prefill and decode** |
| Huge prompts that nobody is waiting for | **A batch queue**, run off-peak |

Don't skip the last row. **A nightly job that summarises 10,000 theses should not share a pool with students typing in real time**, however clever the scheduler is.

### Finding your capacity

The callout on this step gives the operational method, and it is worth spelling out, because it turns all of this into a number:

> **Raise batch size until time per token breaks the target. That is your capacity.**

As a procedure:

```
1. Fix the SLO             p95 TTFT < 1 s, p95 TPOT < 60 ms
2. Record real traffic     prompt and output lengths from production
3. Replay it against one node, at 5 req/s
4. Raise the rate          10, 15, 20, ...
5. Stop at the first rate where either p95 breaks
6. Back off 20%            that is one node's capacity
7. Nodes = peak req/s ÷ per-node capacity, + 1 spare
```

A result might read:

| Requests/s | p95 TTFT | p95 TPOT | Verdict |
|---:|---:|---:|---|
| 10 | 380 ms | 34 ms | Fine |
| 15 | 510 ms | 43 ms | Fine |
| 20 | 790 ms | 57 ms | **At the limit** |
| 25 | 2,400 ms | 88 ms | Broken |

**Capacity: 20 at the edge, so plan for 16.** If peak traffic is 70 requests a second, that is five nodes plus a spare. And note how abruptly the TTFT column turns between 20 and 25. **Queues don't degrade gently**, which is why step 6 exists.

### The whole answer, in one minute

> "Decode is memory-bound, so batching many sequences per weight read is what makes LLM serving affordable. Static batching wastes slots because output lengths vary, so servers use continuous batching: between every decode step they evict finished sequences and admit waiting ones, subject to KV cache memory, with preemption as the fallback. Long prefills can stall everyone's decoding, so we chunk prefill under a per-step token budget or disaggregate prefill and decode. And I'd size it by replaying real traffic and finding the highest load at which p95 TTFT and TPOT still meet the SLO."

### Reading the diagram

The full loop: **queue, scheduler, GPU batch, paged KV pool** and **finished → leave.** Return to the label you couldn't fully read in step 1: **160 seqs · decode + prefill chunk.** You can now explain every word of it. Do so aloud, and then describe what happens in the five seconds after Arjun presses Enter.

### What an interviewer will push on

*"Users see their streaming output freeze for several seconds at random. How do you debug it?"* I'd correlate inter-token latency spikes with large prefills and with preemptions. Spikes coinciding with long prompts suggest prefill blocking decode, fixed with chunked prefill or disaggregation. Spikes coinciding with full KV usage suggest preemption, fixed with tighter admission or more capacity. I'd verify with p99 inter-token latency before and after.

> **New words**
> - **Chunked prefill:** splitting a prompt's prefill into pieces that are interleaved with decode steps.
> - **Token budget:** the maximum number of tokens processed in one step, across prefill and decode.
> - **Disaggregated serving:** running prefill and decode on separate pools of GPUs.

### Check yourself

**1. With a budget of 2,048 tokens per step and 148 sequences decoding, how many prefill tokens fit in a step?**
1,900.

**2. Why does mixing prefill chunks into decode steps improve GPU efficiency?**
Decode leaves compute underused and prefill is compute-heavy, so running them together uses arithmetic capacity that would otherwise be idle.

**3. A load test shows p95 TTFT of 700 ms at 30 req/s and 3 s at 34 req/s. What capacity do you plan for per node?**
Well under 30, for example about 24. Latency degrades sharply near saturation, so leave headroom for bursts.
