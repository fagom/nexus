## 1
### It froze for two seconds

A bank in Mumbai runs a support assistant on its own GPUs. Ritu is chatting with it about a blocked debit card, and the reply is flowing nicely onto their screen:

> To unblock your card, open the app and go to Cards, then select the card that

**And it stops.** For two full seconds, nothing. Then it continues as if nothing had happened. A minute later it does it again. Support tickets come in: *the bot keeps freezing.*

The GPUs are healthy. There are no errors. The model is fine. **What happened is that somewhere else in the bank, at that moment, a compliance officer pasted a 40-page circular into the same assistant and asked for a summary.** Their request stopped Ritu's answer.

This lesson is about why, and about the handful of scheduling ideas that fix it. It is a favourite topic for staff-level infrastructure interviews, because it can't be answered from product experience. You have to know what the GPU is doing.

### A request has two halves

Start with what happens when a model answers one message. **It happens in two phases, and they are completely different kinds of work.**

**Phase 1: read the prompt.** All of the prompt's tokens are known in advance, so the model processes them together, in parallel, in one or a few big passes. At the end, it has produced the first token of the answer. This is **prefill.**

**Phase 2: write the answer.** Each new token depends on the one before, so they can't be produced in parallel. One pass through the model, one token. Then another pass, the next token. This is **decode.**

```
Ritu's request: 1,200-token prompt, 150-token answer

PREFILL   ████                              1 pass over 1,200 tokens
              │                             ~120 ms
              ▼ first token
DECODE         ▏▏▏▏▏▏▏▏▏▏▏▏▏▏▏▏▏▏▏▏ ...     150 passes, 1 token each
                                            ~25 ms each, ~3.7 s
```

### Why they're different

This is the part worth really understanding, because every technique in the lesson follows from it.

A GPU has two resources that matter here: **how fast it can do arithmetic, and how fast it can read data from its memory.** For each pass through the model, it has to read all the weights, say 70 GB, *and* do the maths for however many tokens are in the pass.

In **prefill**, one read of the weights is used for 1,200 tokens. There is a mountain of arithmetic per byte read. **The maths units are the bottleneck. Prefill is compute-bound.**

In **decode**, one read of the weights is used for a single token of Ritu's answer. There is almost no arithmetic per byte read. **The memory reads are the bottleneck. Decode is memory-bound.**

A kitchen makes a good picture:

```
PREFILL                          DECODE

chopping vegetables for          plating one dish at a time,
a wedding                        each one needing a walk to
                                 the storeroom first

limited by how fast              limited by how long the
the cooks can chop               walk takes

more cooks help                  more cooks don't.
                                 plating more dishes per
                                 walk does
```

That last line is why **batching** works so well for decode: one walk to the storeroom, one read of the weights, can serve 64 users' next tokens at once, for nearly the price of one.

### Side by side

| | **Prefill** | **Decode** |
|---|---|---|
| Input per pass | Many tokens of one prompt | **One token per request** |
| Passes | One or a few | **Hundreds** |
| Bottleneck | **Arithmetic** | **Memory bandwidth** |
| Scales with | Prompt length | Answer length |
| The user experiences it as | **Waiting for the reply to start** | **How fast the reply flows** |
| Measured by | TTFT, time to first token | TPOT, time per output token |

The last two rows connect the physics to the product. **Ritu's complaint, that the text froze, is a TPOT problem.** A complaint that *it takes ages to start* would be a TTFT problem. They have different causes and different fixes.

### What "good" looks like

For a chat product, rough targets:

```
TTFT   under ~1 s      longer feels unresponsive

TPOT   under ~40 ms    25 tokens a second, comfortably
                       faster than a person reads

and    no gaps         one 2-second gap is noticed far more
                       than a slightly slower average
```

The third line matters. **A stream that averages 30 ms per token with an occasional 2,000 ms gap feels broken.** So we will care about the tail of TPOT, p99, and not only its average.

### They share a GPU

Now the source of all the trouble. **The bank has one set of GPUs, running one copy of the model, and both kinds of work from all users land on it.** At any moment:

```
on the GPU right now

  Ritu      decoding, token 61 of ~150
  Arjun     decoding, token 12 of ~300
  Fatima    decoding, token 204 of ~220
  ... 40 more decoding
  Officer   JUST ARRIVED. needs prefill of 32,000 tokens
```

Forty-three people each need a quick, small step, over and over, at a steady rhythm. **One person needs a very large block of work, once.** How should those be interleaved? That is the scheduling problem, and the naive answer is what froze Ritu's screen.

### The outline

```
2. the stall      why one long prompt freezes everyone
3. chunking       cut the prefill into slices
4. admission      don't start what you can't finish
5. splitting      give each phase its own GPUs
6. prefix cache   don't do the prefill at all
7. measuring      how to tell whether any of it helped
```

### Reading the diagram

Three boxes: **waiting requests**, a **shared GPU** and **streams** coming out. There is no scheduler in the picture yet, which is the point: **whatever arrives simply runs.** Before reading on, predict what comes out of the right-hand box for Ritu in the second after the officer's request enters the left-hand one.

### What an interviewer will push on

*"Explain prefill and decode, and why the distinction matters for serving."* Prefill processes the whole prompt in parallel and is compute-bound, and it determines time to first token. Decode generates one token per forward pass, is memory-bandwidth bound and benefits greatly from batching, and it determines time per output token. They compete for the same GPU, so a large prefill can stall ongoing decodes, which is the central scheduling problem.

> **New words**
> - **Prefill:** the parallel processing of a request's prompt, ending with its first output token.
> - **Decode:** the sequential generation of output tokens, one per forward pass.
> - **Compute-bound / memory-bound:** limited by arithmetic throughput, or by the rate at which data can be read from memory.

### Check yourself

**1. A user says replies take 6 seconds to start and then flow quickly. Which phase would you investigate?**
Prefill, or the queue in front of it. That is a time-to-first-token problem.

**2. Why does increasing the batch size from 1 to 32 raise decode throughput enormously while adding little to step time?**
Decode is dominated by reading the weights from memory, and that read is shared by all sequences in the batch.

## 2
### One step at a time

To see why the officer's circular froze Ritu's reply, you need one fact about how an inference engine runs. **It works in iterations, and an iteration is indivisible.**

The engine's loop is: gather the work for this step, run one forward pass, hand out the resulting tokens, repeat. **Nobody gets their next token until the whole pass has finished.** Everyone in the batch moves together, like rowers in a boat.

### A normal second

First, a quiet moment. Forty-four people are decoding. Each iteration produces one token for each of them and takes 25 ms:

```
time ──▶   each cell = one iteration, 25 ms

Ritu     │ to │ un │block│ your│ card│ ,  │ open│ the │
Arjun    │ The│ EMI│  on │ a   │ 5   │ lakh│ loan│ is  │
Fatima   │ You│ can│ down│load │ the │ state│ment│ from│
  ...

every 25 ms, everyone gets a token. 40 tokens a second. smooth
```

### Then the circular arrives

The officer's request has a 32,000-token prompt. It needs prefill, and **a naive scheduler does that prefill in one iteration, all at once.**

How long is that? The GPU has to do the arithmetic for 32,000 tokens through a 70-billion-parameter model. **About two seconds.**

And an iteration is indivisible:

```
time ──▶

           25ms 25ms 25ms │◀────────── 2,000 ms ──────────▶│ 25ms 25ms
Ritu     │ to │ un │block │            · nothing ·        │ your│ card│
Arjun    │ The│ EMI│  on  │            · nothing ·        │ a   │ 5   │
Fatima   │ You│ can│ down │            · nothing ·        │ load│ the │
Officer  │    │    │      │████████ prefill, 32k ████████ │ This│ circ│
```

**For two seconds, forty-four people receive nothing at all.** Their requests haven't failed. They are sitting in a boat where one rower is lifting a piano. That is Ritu's freeze, completely explained.

### Count the damage

One request from one person caused this:

```
people affected             44
time each lost              2 s
normal tokens in that time  44 × 80 = 3,520 tokens not produced

and it happens once per long prompt.
6 long prompts a minute  →  12 s of every minute, frozen
```

This has a name in the literature: **head-of-line blocking**, or prefill–decode interference. It is the same phenomenon as a slow query holding up a single-threaded server, or a large file transfer making a video call stutter.

### See it in the metrics

It is worth knowing what this looks like on a dashboard, because **the usual averages hide it completely:**

```
TPOT over ten minutes

mean    41 ms    "looks fine"
p50     25 ms    "looks great"
p95     31 ms    "looks great"
p99    1,940 ms  ◀── there it is
```

Most iterations are fast. **A few are catastrophic**, and every user with a reply in progress experiences them. If you alert on mean latency, this bug is invisible. Track p99 inter-token latency, or the maximum gap per stream.

```python
def worst_gap(token_times: list[float]) -> float:
    """Longest pause the user saw during one reply, in seconds."""
    return max(b - a for a, b in zip(token_times, token_times[1:]))
```

### Reproduce it in your head

A small simulation makes the mechanism undeniable, and it is a reasonable thing to sketch in an interview:

```python
DECODE_STEP = 0.025                     # seconds
PREFILL_PER_TOKEN = 0.0000625           # 32k tokens ≈ 2 s

def run(steps, arrivals):
    t, gaps = 0.0, []
    for i in range(steps):
        prompt = arrivals.get(i, 0)     # a prefill landing now?
        dt = DECODE_STEP + prompt * PREFILL_PER_TOKEN
        gaps.append(dt)
        t += dt
    return max(gaps)

run(400, {})               # 0.025   no long prompts
run(400, {200: 32_000})    # 2.025   one long prompt
run(400, {200: 2_000})     # 0.150   a medium one: a visible hitch
```

The stall is **proportional to the length of the prompt.** That observation is the seed of the fix in the next step.

### Fixes that don't work

It is instructive to try the obvious ones first.

**"Do the prefill later, when it's quiet."** It is never quiet at 11 am. And the officer waits indefinitely.

**"Do decodes first and prefills only between them."** A prefill is still one indivisible iteration when it does run. The stall moves and doesn't shrink.

**"Always do prefills first, so new users start fast."** Now a stream of new requests can starve everyone who is mid-answer. Early serving systems worked roughly this way, and it is exactly what produces the freezes.

**"Reject long prompts."** Summarising circulars is why compliance wanted the assistant.

**"Buy a faster GPU."** The stall becomes 1.2 seconds. Still a freeze, at considerable expense.

**"Add more replicas."** It reduces how often any one user shares a GPU with a long prompt. Every replica still freezes when one lands on it.

Look at what the failures have in common. **Each one changes *when* the big prefill runs, and none changes that it is *big.***

### The tension, stated properly

There are two groups with opposite interests, and a good answer names both before proposing anything:

| | Wants | Hurt by |
|---|---|---|
| **People mid-reply** | A token every ~25 ms, without gaps | Any large block of work |
| **The person who just arrived** | Their first token as soon as possible | Their prefill being delayed or divided |

So scheduling is a trade between **TPOT for the many and TTFT for the newcomer.** No policy makes this disappear. A good policy makes the trade explicit and adjustable.

### Reading the diagram

The same three boxes, with no new components, because this step is a problem. **Put the circular into "waiting requests" and narrate the next three seconds at the "streams" box, with times.** Then say which single sentence about the shared GPU makes the freeze inevitable.

### What an interviewer will push on

*"Users see their streamed responses pause for a second or two, at random. GPU health is fine. What's happening?"* Likely prefill–decode interference. The engine runs in iterations, and if a long prompt is prefilled in one iteration, every sequence in the batch waits for it. I'd confirm it by correlating p99 inter-token latency with the arrival of long prompts, and fix it with chunked prefill or by separating prefill from decode.

> **New words**
> - **Iteration:** one forward pass of the engine, producing at most one new token per running sequence.
> - **Head-of-line blocking:** a large item delaying the unrelated items behind or alongside it.
> - **p99:** the value below which 99% of measurements fall.

### Check yourself

**1. A 16,000-token prompt takes 1 second to prefill. A decode step takes 25 ms and 30 users are decoding. How many tokens of output are delayed by one such prefill?**
Each user misses about 40 steps, so about 1,200 tokens across the 30 users.

**2. Median time per token is excellent and users report freezes. Why are both true?**
The stalls are rare iterations. They barely move the median and show up only in the tail, such as p99 or the maximum gap per stream.

## 3
### Cut the piano into pieces

At the end of the last step there was a clue: **every failed fix kept the prefill in one piece.** So stop keeping it in one piece.

The officer's prompt is 32,000 tokens. **Nothing requires all 32,000 to be processed in the same iteration.** The model can read the first 512, save what it computed, read the next 512 in the following iteration, and so on. The KV cache exists precisely to hold "what has been computed so far".

So: **each iteration does the decodes, plus one slice of the waiting prefill.** This is **chunked prefill.**

### Before and after

```
BEFORE

iteration   1     2     3     │◀──── 4 ────▶│   5     6
decodes     ●     ●     ●     │      ●      │   ●     ●
prefill                       │  32,000 tok │
duration   25ms  25ms  25ms   │   2,000 ms  │  25ms  25ms

worst gap for Ritu: 2,000 ms


AFTER, 512-token chunks

iteration   1     2     3     4     5     6  ...  65    66
decodes     ●     ●     ●     ●     ●     ●  ...  ●     ●
prefill     512   512   512   512   512   512 ... 512   done
duration   45ms  45ms  45ms  45ms  45ms  45ms ... 45ms  25ms

worst gap for Ritu: 45 ms
```

**The longest pause went from two seconds to 45 milliseconds.** Ritu's reply slows very slightly for about three seconds, from 40 tokens a second to 22, and never stops. They won't notice. The idea is from a paper called Sarathi, and it is now standard in vLLM and other engines.

### Why it's nearly free

There is a pleasant bonus here, and it follows from the last step's physics. **A decode iteration is memory-bound: the GPU reads 70 GB of weights and its arithmetic units sit almost idle.** Adding 512 prefill tokens to that same iteration uses those idle units, **and shares the weight read that was happening anyway.**

```
a decode-only iteration

  memory reads   ████████████████████  busy
  arithmetic     █                     idle

the same iteration + a 512-token chunk

  memory reads   ████████████████████  busy. the SAME read
  arithmetic     ████████████████      now doing useful work
```

A compute-bound job and a memory-bound job fit together like cooking while the washing machine runs.

### The scheduler

Something now has to decide, every iteration, what goes in. **That is the new box in the diagram.** Its core is a token budget:

```python
def plan(running, prefilling, waiting, budget=640):
    batch, left = [], budget

    # 1. every running decode gets its one token. always
    for seq in running:
        batch.append(Decode(seq))
        left -= 1

    # 2. continue a prefill that is already underway
    for seq in prefilling:
        if left <= 0:
            break
        n = min(left, seq.tokens_left)
        batch.append(Prefill(seq, n))
        left -= n

    # 3. start new ones with whatever is left
    while waiting and left > 0 and kv.can_admit(waiting[0]):
        seq = waiting.popleft()
        n = min(left, seq.tokens_left)
        batch.append(Prefill(seq, n))
        prefilling.append(seq)
        left -= n

    return batch
```

Read the priorities in order. **People mid-answer first, unconditionally. Then prompts already in progress. Then newcomers.** And the whole thing is bounded by `budget`, so no iteration can be much longer than any other.

It runs before every single iteration, a few tens of times a second.

### Choosing the chunk size

`budget` is the knob, and it directly trades the two interests from the last step. Measure it on your own traffic. The shape is always like this:

| Token budget | Worst gap for people mid-reply | TTFT for the 32k circular | 
|---:|---:|---:|
| 256 | **32 ms** | 5.6 s |
| 512 | 45 ms | 3.0 s |
| 2,048 | 140 ms | 2.3 s |
| 8,192 | 530 ms | 2.1 s |
| unlimited | **2,000 ms** | **2.0 s** |

Read both columns downward. **A small budget gives beautiful streaming and makes the officer wait. A large one does the reverse.** Somewhere around 512 to 2,048, the freezes are gone and the officer has lost only a second or so, on a request where they were expecting to wait anyway.

In vLLM it is one flag:

```bash
vllm serve bank-assistant-70b \
  --enable-chunked-prefill \
  --max-num-batched-tokens 640
```

### Who pays

Be explicit about the cost, because an interviewer will ask. **The long request's own TTFT gets worse**: 3 seconds instead of 2, in the example. Its prefill is now interleaved with other people's decoding, and there is some overhead per chunk.

That is usually the right trade. **One person waits one second longer, so that 44 people don't freeze for two.** For a product where nearly all requests are long, such as document processing with no one watching a stream, you might choose a large budget instead.

### Two long prompts at once

What if the compliance officer's colleague pastes another circular a second later? **The budget still holds.** The second prefill takes its turn in the queue or shares the chunk allowance. Decoding users see the same 45 ms iterations whether one long prompt is waiting or five. What grows is the time the long requests wait, which is where the problem belongs.

A refinement worth knowing: **ordering waiting prefills shortest-first** improves average TTFT considerably, since a 300-token question needn't wait behind a 32,000-token document. It needs an ageing rule so that long requests are not postponed forever.

```python
def prefill_order(seq, now):
    waited = now - seq.arrived
    return seq.tokens_left - 2000 * waited     # grows more urgent with time
```

### What it doesn't fix

Chunking bounds the interference and doesn't remove it. **Decoding users are still slower while a chunk shares their iterations**, 45 ms against 25. And the two phases still share one GPU configuration, though they would prefer different ones. Step 5 takes that further.

And there is a problem we have quietly assumed away. Look at `kv.can_admit` in the code. **What if there isn't room?** That is the next step.

### Reading the diagram

Two new boxes: a **scheduler, per iteration**, between the queue and the GPU, and **KV blocks.** The words *per iteration* are the important ones. **Narrate three consecutive iterations for Ritu and the officer: what the scheduler puts in each, and what is in the KV blocks at the end of the third.**

### What an interviewer will push on

*"How would you stop long prompts from stalling ongoing generations?"* Chunked prefill: give each iteration a token budget, fill it with one token for every decoding sequence and then a bounded slice of any pending prefill. That caps iteration time, so inter-token latency stays smooth, and the prefill uses compute that decode leaves idle. The chunk size trades decode tail latency against the long request's TTFT, and I'd tune it on real traffic.

> **New words**
> - **Chunked prefill:** processing a prompt in bounded slices across several iterations, interleaved with decoding.
> - **Token budget:** the maximum number of tokens an engine processes in one iteration.

### Check yourself

**1. After enabling chunked prefill with a budget of 512, p99 inter-token latency falls from 1.9 s to 50 ms and TTFT for long documents rises by 40%. Is this working as intended?**
Yes. That is the designed trade. Whether 40% is acceptable is a product question, and the budget can be adjusted.

**2. Why does adding a prefill chunk to a decode iteration cost less than running that chunk on its own?**
The decode iteration already reads all the weights and leaves the arithmetic units mostly idle. The chunk shares that read and uses the idle compute.

## 4
### The waiter who seats everyone

A restaurant has forty chairs. A new waiter, eager to keep people happy, **seats everybody who arrives, immediately**, adding stools and squeezing tables together. By 9 pm there are seventy people, the kitchen has seventy half-made orders and no counter space to finish any of them. **Nobody gets fed.** A waiter who had made thirty people wait at the door for fifteen minutes would have fed all seventy by eleven.

The KV cache is the counter space, and this step is about being the second waiter.

### Memory that grows while you work

Every request that is running holds KV cache in GPU memory: an entry for each token of its prompt, **and one more for every token it generates.** So its footprint isn't known when it starts. It grows until it finishes.

```
KV pool on the GPU: 100 blocks

t=0    Ritu   ██████                       12 blocks
       Arjun  ████████                     18
       Fatima ███████████                  25
       free   ░░░░░░░░░░░░░░░░░░░          45

t=10s  Ritu   ████████                     19     still writing
       Arjun  ████████████                 31     still writing
       Fatima ██████████████               38     still writing
       free   ░░░░░                        12
```

Nobody new has arrived, and two thirds of the free memory has gone, **because the three of them kept talking.**

### Run it without a policy

Now let the scheduler admit any request whose *prompt* fits right now:

```
t=10s   free: 12 blocks
        Sana arrives, prompt needs 10 blocks.  fits!  admitted.
        free: 2

t=11s   Ritu, Arjun, Fatima and Sana each need another block
        to write their next tokens.
        need 4, have 2.

        ?
```

**The GPU is full of half-finished answers, and none of them can take its next step.** The options now are all bad: crash, or throw somebody out and waste all the work done for them. Under load this repeats continuously, requests being evicted and restarted, **and throughput collapses just when demand is highest.** It is called thrashing.

### Admission control

The fix is to ask a better question at the door. Not *does this prompt fit now?* but:

> **Is there room for this request to grow to a reasonable size, alongside everyone already running?**

If yes, start it. **If no, leave it in the queue, where it costs nothing.**

```python
class KVManager:
    def __init__(self, total_blocks: int, reserve: float = 0.10):
        self.total = total_blocks
        self.headroom = int(total_blocks * reserve)
        self.running: dict[int, Seq] = {}

    def projected(self, seq: Seq) -> int:
        expected_out = min(seq.max_tokens, stats.p90_output(seq.client))
        return blocks_for(seq.tokens_so_far + expected_out)

    def can_admit(self, seq: Seq) -> bool:
        committed = sum(self.projected(s) for s in self.running.values())
        return committed + self.projected(seq) <= self.total - self.headroom
```

Two choices in there deserve a sentence each. **The estimate is the 90th percentile of this client's answer lengths**, capped by `max_tokens`. Reserving for the maximum possible answer would be safe and would leave most of the memory unused, since most answers are far shorter. And **10% is held back**, for the answers that turn out longer than predicted.

### The same evening, with it

```
t=10s   free: 12 blocks. running: Ritu, Arjun, Fatima
        Sana arrives. projected need: 24 blocks.
        can_admit → no. queued.

t=14s   Fatima finishes. 41 blocks freed.
        Sana admitted at once.
        queue time: 4 s

        nobody was evicted. no work was redone
```

Sana waited four seconds for their first token. **In exchange, four people got complete answers at full speed**, instead of four people getting a thrashing GPU.

### When the prediction is wrong

Sometimes several answers run long at once and memory runs out despite the headroom. **So there must also be a way to take memory back: preemption.** Choose a victim, release its blocks and resume it later.

Two decisions define a preemption policy.

**Whom?** Usually the most recently admitted, lowest priority request, since the least work is lost:

```python
def pick_victim(running: list[Seq]) -> Seq:
    return min(running,
               key=lambda s: (s.priority, -s.admitted_at, s.generated))
```

**How?** There are two ways to get it back later:

| | **Recompute** | **Swap** |
|---|---|---|
| On eviction | Discard its blocks | Copy its blocks to CPU memory |
| On resume | **Run prefill again** over prompt + tokens so far | Copy them back |
| Costs | GPU compute | **PCIe bandwidth** |
| Better when | Sequences are short | Sequences are long |

To the user, a preemption is a pause in their stream. **It should be rare, and its rate is a key health metric**: more than a percent or so of requests being preempted means the admission policy is too optimistic.

### Deciding who is next

Once there is a queue, its order is a policy too. **First come, first served is a reasonable default and has one obvious problem**: a customer in a live chat waits behind an analyst's batch of 500 documents. So:

```python
def queue_key(seq: Seq, now: float):
    waited = now - seq.arrived
    return (seq.priority - waited / 30,     # ageing: nobody starves
            seq.arrived)
```

Interactive requests have a lower `priority` number and go first. **The ageing term means that a request which has waited long enough eventually outranks newcomers**, so batch work is slowed and never stopped.

### And when the queue itself is too long

A queue hides overload for a while. **If it grows without limit, requests wait two minutes and then run for users who left after ten seconds.** So the queue has a cap and each request a deadline:

```python
def enqueue(seq: Seq):
    if queue.estimated_wait() > seq.max_wait:
        raise Overloaded(retry_after=jitter(5))
    queue.push(seq)
```

**A fast, honest 429 is much kinder than a slow timeout**, and it lets the caller try another replica or a smaller model. Requests whose client has disconnected are dropped from the queue before they cost anything.

### Metrics for this step

```
requests waiting                 how much demand is unserved
queue time p95                   what admission is costing users
KV cache usage                   how close to the edge we run
preemptions per 1,000 requests   whether admission is too greedy
rejections per minute            whether we need more capacity
```

The first and fourth, read together, are diagnostic. **A long queue with few preemptions means you need more GPUs. A short queue with many preemptions means you need a stricter policy.**

### Reading the diagram

The boxes are the same as in the last step, and this step is about one arrow: the one into the **KV blocks.** Before anything travels from **waiting requests** to the **shared GPU**, a question is asked of that box. **State the question. Then say what happens to Sana when the answer is no, and what would have happened to Ritu if nobody had asked.**

### What an interviewer will push on

*"How does an LLM server decide whether to start a new request?"* By KV cache memory. A request's cache grows as it generates, so I admit it only if its prompt plus an expected output length fits alongside the projected usage of running requests, with some headroom. Otherwise it waits in a priority queue with ageing and a deadline. If memory still runs out, I preempt the newest low-priority request by recomputation or swapping, and track the preemption rate.

> **New words**
> - **Admission control:** deciding whether to begin serving a request based on whether there are resources to complete it.
> - **Preemption:** suspending a running request to reclaim its resources.
> - **Thrashing:** spending most capacity on evicting and redoing work instead of completing it.

### Check yourself

**1. A GPU has 1,000 free blocks and a new request's prompt needs 300, with an expected answer of 900 more blocks. Admit it?**
No. It would fit now and run out before it finishes, forcing a preemption. It should wait until more memory is free.

**2. Throughput falls as load increases past a point, with preemptions rising sharply. What is happening and what do you change?**
Thrashing from over-admission. Tighten admission, for example with a larger headroom or a more conservative output estimate, so fewer requests run at once and more of them finish.

## 5
### Two kitchens

Go back to the kitchen from step 1. Chopping for a wedding and plating dishes one at a time are different jobs, and chunked prefill was the answer *interleave them carefully in one kitchen.*

**A large restaurant does something simpler: it has a prep kitchen and a service kitchen.** The chopping happens in one room, the plating in another and neither gets in the other's way. This step is that idea, applied to GPUs.

### The design

Split the fleet into two pools. **Some GPUs only do prefill. Others only do decode.** A request visits both, in order:

```
Ritu's request
      │
      ▼
┌──────────────┐     1. read the 1,200-token prompt
│ PREFILL POOL │     2. produce the KV cache and the first token
└──────┬───────┘
       │  3. ship the KV cache across
       ▼
┌──────────────┐
│ DECODE POOL  │     4. write tokens 2…150, one at a time
└──────┬───────┘
       ▼
  Ritu's screen
```

It is called **prefill–decode disaggregation**, described in research systems such as DistServe and Splitwise and now used by several large providers.

### What it buys

Replay the compliance officer's circular. **It lands on a prefill GPU, takes two seconds there and then moves on. No decoding user was on that GPU, so no decoding user waited.** Ritu's tokens come every 25 ms throughout, without even the 45 ms slowdown that chunking still allowed.

| | Shared, naive | Shared, chunked | **Disaggregated** |
|---|---:|---:|---:|
| Ritu's worst gap | 2,000 ms | 45 ms | **26 ms** |
| Officer's TTFT | 2.0 s | 3.0 s | **2.2 s** |
| Extra moving parts | None | A scheduler setting | **A lot** |

Both columns improve at once, which the previous step said was a trade-off. **It was a trade-off for one shared GPU.** Separating them buys a way out of it.

There is a second, quieter benefit. **Each pool can be configured and scaled for its own bottleneck.** Decode GPUs want large batches and lots of memory for KV cache. Prefill GPUs want raw compute. If the workload shifts towards long documents, you grow the prefill pool only.

### Step 3 is the hard part

Look again at the arrow in the middle: *ship the KV cache across.* **How big is that?**

```
KV cache per token, 70B model           ~320 KB

Ritu:     1,200-token prompt            ~380 MB
Officer: 32,000-token prompt            ~ 10 GB
```

Ten gigabytes, to move from one machine to another, **while someone waits for their reply to continue.** How long it takes depends entirely on the network:

| Link | Bandwidth | Time for 10 GB |
|---|---:|---:|
| Ordinary datacentre Ethernet, 10 Gb/s | ~1.2 GB/s | **8 seconds** |
| 100 Gb/s Ethernet | ~12 GB/s | 0.8 s |
| **InfiniBand or RoCE, 400 Gb/s** | ~48 GB/s | **0.2 s** |

On the first row, the design is worse than doing nothing. **On the last, it is excellent.** That is the first half of the price, and the callout on this step: **it needs a fast interconnect.** RDMA networking between the pools is close to a prerequisite.

A standard optimisation: **transfer layer by layer as prefill produces it**, so most of the copying overlaps with the computing.

### The second price: a ratio

How many GPUs go in each pool? Suppose you have 16. **Get the split wrong in either direction and half your hardware waits for the other half:**

```
12 prefill / 4 decode      prefill races ahead.
                           finished prompts pile up waiting
                           for a decode slot.
                           expensive prefill GPUs idle

2 prefill / 14 decode      decode GPUs sit empty.
                           new requests queue for prefill.
                           TTFT is terrible

6 prefill / 10 decode      balanced, for TODAY'S traffic
```

And today's traffic changes. **At 11 am it is short chat questions, which are decode-heavy. At month end it is statement analysis, with long prompts, which is prefill-heavy.** So the ratio has to be monitored and adjusted, ideally automatically.

A first estimate comes from the work each phase needs:

```python
def split(total_gpus, req_per_s, avg_prompt, avg_output,
          prefill_tps_per_gpu=16_000, decode_tps_per_gpu=900):
    p = req_per_s * avg_prompt / prefill_tps_per_gpu
    d = req_per_s * avg_output / decode_tps_per_gpu
    prefill = round(total_gpus * p / (p + d))
    return prefill, total_gpus - prefill

split(16, 40, avg_prompt=1500, avg_output=180)   # (5, 11)
split(16, 40, avg_prompt=6000, avg_output=180)   # (10, 6)  month end
```

Same hardware, same request rate, and the right split has inverted. The throughput figures are assumptions you would measure.

### More ways to fail

A third cost, smaller and real. **A request now depends on two machines and a transfer between them.** New questions appear:

- A decode GPU dies. **The requests on it have lost their KV cache**, and need prefilling again
- The decode pool is full. A prefill GPU finishes and has nowhere to send its result, **so admission control has to reserve a decode slot before prefill begins**
- The transfer times out. Retry, or fall back to running the whole request on one GPU
- Every dashboard now needs to say *which phase* a slow request was slow in

```python
async def serve(req):
    slot = await decode_pool.reserve(req)          # room on the far side first
    try:
        pre = await prefill_pool.run(req)
        await transfer(pre.kv, to=slot, timeout=2.0)
        async for token in slot.decode(pre.first_token):
            yield token
    finally:
        slot.release()
```

### When is it worth it?

This is the judgement the interviewer is after. **It is not the default.** A reasonable decision table:

| Situation | Choice |
|---|---|
| A few GPUs, mixed traffic | **Chunked prefill.** Stop there |
| Dozens of GPUs, ordinary networking | Chunked prefill. Perhaps separate replicas for long-document traffic |
| **Hundreds of GPUs, RDMA network, strict TPOT promises** | **Disaggregation** |
| Very short prompts everywhere | Not worth it. There is little prefill to separate |

For the bank in our story, with 16 GPUs, **the right answer is chunked prefill**, and an interviewer will think well of a candidate who says so after explaining disaggregation. There is also a poor man's version that needs no special network: **route requests with prompts over 8,000 tokens to two dedicated replicas.** No KV transfer at all, and most of the freezes are gone.

### Reading the diagram

Two new boxes: a **prefill pool** and a **decode pool**, joined by an arrow labelled **KV transfer.** The callout on this step says to name the price, and it has two parts. **Point to where each part lives on the diagram.** One is an arrow. The other is the relative size of two boxes.

### What an interviewer will push on

*"Would you run prefill and decode on separate GPUs?"* At large scale with strict inter-token latency targets, yes: it removes interference entirely and lets each pool be sized for its bottleneck. The price is transferring gigabytes of KV cache, which needs RDMA-class networking, and a prefill-to-decode ratio that must track the traffic mix, plus new failure modes. At small scale I'd use chunked prefill, or dedicated replicas for long prompts.

> **New words**
> - **Disaggregation:** running the prefill and decode phases on separate sets of GPUs.
> - **RDMA:** remote direct memory access, networking that moves data between machines' memory with very low overhead.
> - **Interconnect:** the network or link between GPUs or machines.

### Check yourself

**1. A team implements disaggregation over 10 Gb/s Ethernet and TTFT for 16k-token prompts gets four seconds worse. Why?**
The KV cache for a long prompt is several gigabytes, and moving it over that link takes seconds. The design needs a much faster interconnect.

**2. After a product launch adds long document uploads, prefill queues grow while decode GPUs sit half idle. What do you adjust?**
The ratio: move GPUs from the decode pool to the prefill pool, since the workload has become more prefill-heavy.

## 6
### Reading the rulebook 40,000 times

Every conversation with the bank's assistant begins with the same text. **Compliance wrote it: who the assistant is, what it may say about interest rates, when to hand over to a person, how to talk about fraud. It is 3,000 tokens.** The customer's actual question comes after it and is usually about 40.

On a normal day there are 40,000 conversations. So the GPU reads and processes:

```
40,000 × 3,000 tokens = 120 million tokens

of text that has not changed by one character since October
```

Every technique so far has been about *scheduling* prefill better. **This one is about not doing it.**

### The idea

When the model processes those 3,000 tokens, the result is a set of KV blocks. **Those blocks depend only on the tokens that produced them.** The same 3,000 tokens, tomorrow, from a different customer, produce exactly the same blocks.

So keep them.

```
first request of the day

  [ rulebook, 3,000 tokens ][ "how do I unblock my card?" ]
   ████████████████████████   ██
   computed: 300 ms           computed: 15 ms
          │
          └──▶ KEEP these blocks

every request after that

  [ rulebook, 3,000 tokens ][ "what's the FD rate for seniors?" ]
   ✓ found in cache           ██
   0 ms                       computed: 15 ms
```

**Time to first token drops from about 315 ms to about 20, and 99% of the prefill work disappears.** This is **prefix caching.**

### It compounds in a conversation

It gets better with chat, because each turn's prompt contains all the earlier turns:

```
turn 1   [rulebook][Q1]                     compute:    40 new
turn 2   [rulebook][Q1][A1][Q2]             compute:   130 new
turn 3   [rulebook][Q1][A1][Q2][A2][Q3]     compute:   140 new
   ...
turn 10  [rulebook][........][Q10]          compute:   150 new
                                            of ~4,500 tokens
```

By turn 10, **97% of the prompt was already computed during earlier turns.**

### How a match is found

It is worth knowing the mechanism, since it explains the rule that follows. The KV cache is already stored in fixed-size blocks, say 16 tokens. **Each block is indexed by a hash of its own tokens *and the hash of the block before it*:**

```python
def block_hashes(tokens: list[int], size: int = 16) -> list[bytes]:
    hashes, prev = [], b""
    for i in range(0, len(tokens) - size + 1, size):
        chunk = tokens[i : i + size]
        prev = sha256(prev + pack(chunk)).digest()   # chained
        hashes.append(prev)
    return hashes

def cached_prefix(tokens, cache) -> int:
    n = 0
    for h in block_hashes(tokens):
        if h not in cache:
            break
        n += 16
    return n
```

Look at `prev`. **The hashes are chained, so a block matches only if everything before it matched too.** That is necessary, because the KV values for token 500 depend on tokens 1 to 499. And look at the `break`: **the match stops at the first difference.**

### Which gives the rule

The callout on this step: **stable text first, variable text last.**

A developer on the bank's app team makes a sensible-looking change to personalise the assistant:

```
BEFORE
  You are the assistant for Sahyadri Bank.
  [ ...2,990 tokens of rules... ]
  Customer: how do I unblock my card?

AFTER
  Hello! You are helping Ritu Sharma today, 18 Dec 2026, 11:42.
  You are the assistant for Sahyadri Bank.
  [ ...2,990 tokens of rules... ]
  Customer: how do I unblock my card?
```

The same information. **The cache hit rate goes from 99% to zero**, because the first block now differs for every customer and every minute, and the chain breaks at token one. TTFT rises fifteenfold and the prefill queue backs up.

The fix is to move one line:

```
  You are the assistant for Sahyadri Bank.
  [ ...2,990 tokens of rules... ]
  Today: 18 Dec 2026. Customer name: Ritu Sharma.
  Customer: how do I unblock my card?
```

Order a prompt from most stable to least:

```
1. system instructions              same for everyone, for months
2. tool definitions, examples       same for everyone
3. documents for this session       same for one conversation
4. conversation history             grows at the end
5. date, user details, new message  changes every request
```

Other quiet cache-breakers: **a request id, a randomly ordered list of tools, JSON whose keys serialise in a different order each time** and retrieved documents inserted in a different order.

### Route to it

A cache lives in one GPU's memory. **With four replicas and round-robin routing, a conversation's third turn has a one in four chance of landing where its first two turns are cached.** So the router needs to know:

```python
def pick_replica(tokens, replicas, slack=0.2):
    least = min(replicas, key=lambda r: r.load)
    best = max(replicas, key=lambda r: cached_prefix(tokens, r.cache_index))
    return best if best.load <= least.load + slack else least
```

**Prefer the replica with the longest cached prefix, unless it is much busier than the others.** Without that second clause, a prefix shared by everyone would send everyone to one GPU.

### What it costs

Memory. **Cached blocks occupy the same KV pool that running requests need.** They are evicted least-recently-used when space is wanted, so the trade manages itself:

```
KV pool, one replica

running requests   ████████████████          58%
cached, idle       ████████                  31%   evictable
free               ██                        11%
```

The rulebook is used constantly and never ages out. A conversation abandoned an hour ago does. For valuable long conversations, some systems add a second tier, spilling cold blocks to CPU memory, which is slower than GPU memory and much faster than recomputing.

### And one caution

**A cache shared across customers can leak through timing**: if a response starts unusually fast, somebody recently sent that exact prefix. For a shared system prompt this reveals nothing. **For customer-specific content, such as an uploaded statement, scope the cache key to the customer**, by including their id as a salt in the first chained hash.

### Measure it

One number, per application, on a dashboard:

```
prefix cache hit rate, % of prompt tokens served from cache

support assistant     ████████████████████  91%
loan officer tool     █████████████         64%
statement analysis    ███                   14%   expected: documents differ
branch kiosk          ▏                      0%   ◀── go and read their prompt
```

The last row is a bug that someone can fix in five minutes, **and nothing else on any dashboard would have pointed at it.**

### Reading the diagram

No new boxes, and one existing box has acquired a second job. **Point to the KV blocks and say what is stored there once prefix caching is on, that wasn't before.** Then send Ritu's first message of the day through, and their fifth, and say how much work the prefill step does each time.

### What an interviewer will push on

*"Time to first token is high and most requests share a long system prompt. What would you do?"* Enable prefix caching, so KV blocks for the shared prefix are computed once and reused, and route requests to replicas that hold the prefix within a load limit. Then check prompt layout, since matching stops at the first differing token: stable content first, anything per-request last. I'd track the token-level hit rate per application.

> **New words**
> - **Prefix caching:** reusing stored KV cache for the identical leading portion of a new prompt.
> - **LRU eviction:** discarding the least recently used entries when space is needed.

### Check yourself

**1. A prompt is: 50 tokens containing the current time, then a 4,000-token fixed system prompt, then the question. Roughly what share can be served from cache on the next request?**
Essentially none. The time changes within the first block, so the chained match fails immediately. Moving the time after the system prompt makes about 4,000 tokens reusable.

**2. Why must each block's hash include the hash of the previous block?**
A token's KV values depend on all tokens before it. Two identical 16-token chunks with different preceding text have different KV values and must not match.

## 7
### "It's 40% faster"

An engineer at the bank spends a month on the scheduler and comes back with a result:

> New configuration: **throughput up 40%.** 4,900 tokens a second, from 3,500.

It is deployed on a Thursday. **On Friday, complaints about the assistant double.** Both facts are true. This last step is about how, and about the measurement that would have caught it.

### Throughput is easy to buy

Look at what the engineer changed: they raised the maximum batch size from 64 to 160. **More sequences share each weight read, so more tokens come out per second. And every one of those sequences now waits for a much fuller iteration.**

```
                    before     after
tokens/s            3,500      4,900    +40%   ✓
TPOT p50            26 ms      49 ms
TPOT p99            58 ms      410 ms
TTFT p95            0.7 s      3.9 s
```

Throughput went up 40%. **Time to first token went up five times.** It is like reporting that a bus service now carries 40% more passengers, having stopped running until each bus is full.

### Count only the good ones

The fix is to change what is counted. **A request is good if the user got what was promised: it started within the TTFT target and flowed within the TPOT target.** Then:

> **Goodput is the request rate the system can serve while, say, 95% of requests are good.**

For the bank, the promise is TTFT under 1 second and p99 gap between tokens under 100 ms. Re-score both configurations:

```
                    requests/s   share meeting both targets   
before                  22                 97%          ✓
after                   31                 38%          ✗

goodput, before:  22 requests/s
goodput, after:   about 14 requests/s   ◀── it got WORSE
```

**By the measure that describes users' experience, the "40% improvement" was a 36% regression.** That is Friday's complaints, predicted on Wednesday, had anyone computed this.

### How to measure it

Goodput is found by searching: **increase the load until the targets break, and report the last rate at which they held.**

```python
def meets(run, ttft=1.0, gap_p99=0.100, need=0.95) -> bool:
    good = [r for r in run.requests
            if r.ttft <= ttft and r.p99_gap <= gap_p99]
    return len(good) / len(run.requests) >= need

def goodput(config, trace, lo=1.0, hi=200.0) -> float:
    while hi - lo > 1.0:
        rate = (lo + hi) / 2
        if meets(replay(config, trace, rate)):
            lo = rate
        else:
            hi = rate
    return lo
```

Note that `p99_gap` is **per request**: the worst-case pause that particular user saw. And note the failures that don't complete at all, rejected or timed out, must count as not good, or a system can improve its score by dropping people.

### The curve

Run it at several rates and you get a picture that is worth being able to draw on a whiteboard:

```
share of requests meeting targets

100% ┤ ●───●───●───●
     │               ╲
 95% ┤ ─ ─ ─ ─ ─ ─ ─ ─●─ ─ ─ ─ ─   goodput = 22 req/s
     │                 ╲
     │                  ╲
 60% ┤                   ●
     │                    ╲
 20% ┤                     ●───●
     └───┬───┬───┬───┬───┬───┬───▶  requests/s
         5  10  15  20  25  30
```

It is flat, and then it falls off a cliff. **Every scheduling technique in this lesson is a way of moving the cliff to the right:**

| Configuration | Goodput, req/s |
|---|---:|
| Naive scheduler | 9 |
| + chunked prefill | 17 |
| + admission control | 19 |
| + prefix caching and routing | **34** |

Same GPUs, throughout. **The last row is nearly four times the first**, which is the argument for the whole lesson in one table. (The figures are illustrative. Measure your own.)

### Replay real traffic

The second callout on this step: **replay real length distributions. Averages hide the interference.**

Here is why that is such a specific trap. The bank's average prompt is 1,800 tokens, so someone writes a load test where every prompt is 1,800 tokens. Compare:

```
SYNTHETIC: every prompt 1,800 tokens
  longest prefill in any iteration     110 ms
  p99 gap                               95 ms    "passes!"

REAL: same average
  90% of prompts    ~500 tokens
   9% of prompts  ~8,000 tokens
   1% of prompts ~32,000 tokens
  longest prefill                    2,000 ms
  p99 gap                            1,900 ms    fails badly
```

**Identical average, opposite conclusion**, because the whole problem was caused by the 1%. A benchmark with uniform lengths cannot reproduce the bug this lesson is about.

So record a trace from production and replay it:

```python
# one line per request, no text needed
{"at": 0.000, "prompt_tokens": 512,   "output_tokens": 140}
{"at": 0.041, "prompt_tokens": 31880, "output_tokens": 610}
{"at": 0.093, "prompt_tokens": 460,   "output_tokens": 95}
```

Four fields: **when it arrived, how long the prompt was and how long the answer was.** No customer text, so there is no privacy problem in keeping it. Arrival times matter too, since real traffic comes in bursts. And for prefix caching to be measured fairly, the replay needs the real amount of shared prefix, so record a hash of the leading blocks as well.

### What to watch in production

The same ideas, as a dashboard for the on-call engineer:

| Metric | Tells you | If it moves |
|---|---|---|
| **Share of requests meeting both targets** | Are users OK? | **The alert** |
| TTFT p95 | Are replies starting promptly? | Queue, or prefill |
| p99 gap between tokens | Are replies freezing? | Interference: check chunk size and long prompts |
| Queue time p95 | Is demand exceeding admission? | Capacity |
| Preemptions per 1k requests | Is admission too greedy? | Admission policy |
| Prefix hit rate | Is caching working? | A prompt layout changed |
| Tokens per second | How much work are we doing? | **Context only. Never a success metric** |

The middle column is designed so that a symptom points at a section of this lesson.

### Debugging with it

Which makes incidents short. *The bot keeps freezing again*, a month later:

```
1. good-request share:  96% → 71% since Monday
2. TTFT p95:            fine
3. p99 gap:             55 ms → 900 ms        freezes are back
4. chunk size:          someone set max-num-batched-tokens=16384
                        "to improve throughput"
5. revert.              p99 gap: 52 ms
```

Eight minutes.

### The whole answer, in one minute

> "Serving has two phases: prefill, which is compute-bound and sets time to first token, and decode, which is memory-bound and sets time per token. On a shared GPU a long prefill stalls every decode, so I'd use chunked prefill with a per-iteration token budget, admission control on projected KV memory and prefix caching with cache-aware routing. At large scale with fast networking I'd consider disaggregating the phases. I'd judge all of it by goodput: the rate served while TTFT and p99 inter-token targets hold, measured by replaying real traffic."

### Reading the diagram

The finished picture. **For each box, name the one metric from the dashboard table that would tell you it is misconfigured.** Then close the loop on the story from step 1: trace the compliance officer's circular through the final system, and say what Ritu's screen does.

### What an interviewer will push on

*"How would you benchmark a change to an LLM serving system?"* By goodput: replay a production trace with real arrival times and length distributions, increase the request rate and report the highest rate at which a target share of requests meets both the TTFT and the p99 inter-token latency targets. Raw tokens per second can improve while user experience gets worse, and uniform synthetic prompts hide prefill interference.

> **New words**
> - **Goodput:** the rate of requests served within their latency targets.
> - **Trace replay:** benchmarking by re-issuing a recorded sequence of production requests with their real timings and sizes.

### Check yourself

**1. Configuration A serves 40 requests a second with 60% meeting the targets. Configuration B serves 28 with 96% meeting them. The requirement is 95%. Which has higher goodput?**
B. A doesn't meet the requirement at that rate, so its goodput is whatever lower rate it can sustain at 95%. B's is at least 28.

**2. A load test with all prompts at the average length shows excellent tail latency, and production has freezes. Why?**
The freezes are caused by the rare very long prompts. A uniform test contains none, so it never produces the long prefills that stall decoding.

**3. Why must timed-out and rejected requests be counted as not good when computing goodput?**
Otherwise a system could improve its score by refusing or abandoning the hard requests, which makes the experience worse while the metric looks better.
