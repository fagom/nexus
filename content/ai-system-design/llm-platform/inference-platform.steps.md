## 1
### Seven teams want a GPU

A travel booking company in Gurugram has decided to run open-weights models on its own hardware. Within a quarter, seven teams want one:

```
support     a chatbot. people are waiting for replies
search      rewrite queries. must answer in 400 ms
hotels      summarise reviews. 4 million, overnight
risk        classify suspicious bookings. steady trickle
marketing   draft campaign copy. a few hundred a day
eng         internal code help
analytics   tag last year's 30M support tickets. whenever
```

The first idea is to give each team a GPU server and a model. **Six months later there are seven small clusters.** Support's is overloaded at 8 pm and idle at 4 am. Analytics' is idle for three weeks and then needed all at once. Marketing's runs at 2% utilisation. Each team has learned, badly and separately, how to serve a model.

At about ₹250 per GPU-hour, **an idle 8-GPU server costs ₹14 lakh a month to do nothing.** This lesson designs the alternative: one platform that serves many models to all of them.

### What is actually hard

An interviewer who asks *design an inference platform for multiple teams* wants to see that you know which problems are special. There are five, and they are the outline of the lesson:

| Problem | Why it's hard | Step |
|---|---|---|
| **How much hardware?** | Requests differ in cost by 1,000× | 2 |
| **Who may use how much?** | One team's batch job can consume everything | 3 |
| **How do we keep a GPU busy?** | Naive serving leaves it 90% idle | 4 |
| **Which copy gets this request?** | Replicas aren't interchangeable: they have caches | 5 |
| **What when load changes?** | Starting a new copy takes minutes | 6, 7, 8 |

### Clarify

```
"Which models?"           a 70B chat model, an 8B small model,
                          a few fine-tunes
"Traffic?"                peak ~300 requests/s interactive,
                          plus large offline jobs
"Latency promises?"       interactive: first token < 1 s,
                          then 30+ tokens/s
                          batch: done by morning
"How many GPUs?"          we own 96 H100s
"Streaming?"              yes
"Data?"                   stays on our hardware
```

### Two kinds of customer

The fourth line from the bottom hides the most useful distinction in the design. **Sort the seven teams by what "fast" means to them:**

- **Interactive**: support, search, eng. A person or a page is waiting *now.* They care about **latency**
- **Batch**: hotels, analytics. Nobody is waiting. They care that **four million items are finished by 6 am**, and don't care at all how long item 17 took

These two want opposite things from a GPU. **And they fit together beautifully**, because interactive traffic has deep troughs at night, which is exactly when batch can run. Much of the economic case for one platform is in that sentence. Step 7 builds it.

### Vocabulary, once

Four terms will be used constantly, and it is worth fixing them now:

```
MODEL      the weights. llama-70b is 140 GB of numbers

REPLICA    one running copy of a model, on some GPUs.
           our 70B needs 4 GPUs per replica

ENGINE     the software in the replica that runs the model.
           vLLM, SGLang, TensorRT-LLM

PLATFORM   everything else: who may call what, which replica
           gets it, how many replicas exist
```

**We won't write an engine.** Good open-source ones exist. The design is the platform around them, and knowing enough about the engine to make decisions about it.

### What one request looks like

Follow a single message from the support bot, with rough times:

```
"Can I change the name on my Goa booking?"

  1. gateway     who is this? within quota?         3 ms
  2. router      which replica?                     2 ms
  3. replica     read the 1,800-token prompt      350 ms   ◀── prefill
  4. replica     write 120 tokens, one by one   3,000 ms   ◀── decode
     tokens stream back as they are made
```

Note the shape. **The platform's own work is five milliseconds. The GPU's is three seconds.** So the platform can afford to be thoughtful about where it sends a request, because a good choice can save hundreds of milliseconds and a bad one costs far more than any routing logic.

And note that step 4 dominates and happens **one token at a time.** A request occupies a replica for seconds. That single fact is behind most of what follows.

### State the promises as numbers

Before drawing more boxes, write down what the platform will be judged on. For LLM serving there are two latency numbers, and you need both:

| Term | Meaning | Support bot's target |
|---|---|---:|
| **TTFT**, time to first token | How long until something appears | p95 < 1 s |
| **TPOT**, time per output token | How fast it flows after that | p95 < 33 ms (30 tok/s) |

A system can be excellent at one and terrible at the other. **"Average response time" is not a useful metric here**, since it mostly measures how long the answers were.

### Why not just use an API?

Ask it, since it is the first thing a sceptical director will ask. **For many companies the right answer is a hosted API, with no GPUs at all.** Self-hosting wins when data can't leave, when volume is high and steady enough to keep hardware busy or when you need your own fine-tunes. Here the data requirement decides it. Saying this takes ten seconds and shows judgement.

### Reading the diagram

Three boxes: **product teams**, a **gateway, quota · metering**, and **replica A, chat model.** It is the naive platform: a door and one copy of a model. Before reading on, **put all seven teams through it at 8 pm on a Friday and predict the first complaint you receive, and from whom.**

### What an interviewer will push on

*"Design a platform that serves several LLMs to many internal teams."* A gateway for identity, token quotas and logical model names, a router that picks a replica using load and prefix-cache affinity, replicas running an engine with continuous batching and paged KV cache and a controller that manages replica counts around slow cold starts. Interactive and batch traffic are separate priority classes, sized in tokens per second against TTFT and TPOT targets.

> **New words**
> - **Replica:** one running instance of a model, possibly spanning several GPUs.
> - **Inference engine:** the software that executes a model and manages batching and memory on the GPU.
> - **TTFT / TPOT:** time to first token, and time per output token after the first.

### Check yourself

**1. A response has a TTFT of 0.8 s and a TPOT of 40 ms. How long does a 250-token answer take in total?**
About 0.8 + 249 × 0.04, so roughly 10.8 seconds.

**2. Why can interactive and batch workloads share hardware well?**
Interactive load has deep daily troughs and batch work is flexible about when it runs, so batch can use the capacity that interactive traffic leaves idle.

## 2
### "We get 300 requests a second. How many GPUs?"

If someone told you that a web service gets 300 requests a second, you could size it on a napkin. **For an LLM, that sentence contains almost no information**, and seeing why is the most important idea in capacity planning for these systems.

### Two requests

Both of these are one request:

> **Search team:** rewrite *"chep htl goa nr beech"* into a clean search query.
>
> prompt 60 tokens, answer 8 tokens

> **Hotels team:** read these 400 guest reviews of a resort and write a summary of the complaints.
>
> prompt 24,000 tokens, answer 700 tokens

Time them on the same replica: **the first takes about a quarter of a second and the second about half a minute.** And the second holds hundreds of times as much GPU memory while it runs.

So 300 of the first per second and 300 of the second per second are loads that differ by a factor of a hundred or more. **Counting requests tells you nothing. Count tokens.**

### Two kinds of token

And there are two counts to keep, because they cost differently:

```
INPUT tokens     read all at once, in parallel
(prefill)        limited by arithmetic
                 cheap per token

OUTPUT tokens    written one at a time, each needing
(decode)         a full pass through the model
                 limited by memory bandwidth
                 expensive per token
```

Think of reading a page against writing one. **You can take in a page at a glance and you have to write it a word at a time.**

### Measure one replica

Capacity planning starts with an experiment, and not with a formula. **Take one replica of the 70B model, replay a sample of real traffic at it, raise the rate step by step and record the latency.**

```
replica: llama-70b on 4 × H100, real support traffic

output tokens/s   requests at once   TTFT p95   TPOT p95
     500                 16           0.4 s      18 ms     ✓
   1,500                 48           0.6 s      24 ms     ✓
   2,500                 80           0.9 s      31 ms     ✓   ◀── the limit
   3,200                110           2.1 s      46 ms     ✗
   3,600                160           7.8 s      71 ms     ✗
```

Read it slowly, because this table is the heart of the step. **Throughput keeps rising past 2,500. Latency stops being acceptable.** Our promise was TTFT under 1 s and TPOT under 33 ms, so:

> **One replica is worth 2,500 output tokens per second, for this model, this hardware, this traffic and this promise.**

Change any of the four and the number changes. A vendor's benchmark that says 8,000 tokens a second is probably true, at a latency you wouldn't ship.

### Now the napkin works

With that number, sizing is arithmetic:

```
support bot, peak
  requests/s                       40
  × average output tokens         180
                                 ─────
  output tokens/s               7,200

  ÷ 2,500 per replica             2.9   →  3 replicas
  + 1 so one can fail                   →  4 replicas
  × 4 GPUs per replica                  = 16 GPUs
```

Do the same per team and add up, **per model**, at the hour when they peak together:

| Model | Peak output tok/s | Per replica | Replicas, +1 | GPUs |
|---|---:|---:|---:|---:|
| 70B chat | 11,500 | 2,500 | 6 | 24 |
| 8B small (search, risk) | 18,000 | 6,000 (1 GPU) | 4 | 4 |
| 70B fine-tune (eng) | 2,000 | 2,500 | 2 | 8 |
| **Interactive total** | | | | **36 of our 96** |

The other 60 are for batch, experiments, growth and failures. **That is a plan you can defend line by line.**

### Memory is the other limit

Why did latency fall apart at 110 requests? Partly compute, and partly this. **Every request in progress keeps a cache of its own context in GPU memory**, the KV cache, and memory is finite:

```
4 × H100                              320 GB
weights, 70B at FP8                   −70 GB
working space                         −30 GB
                                      ──────
left for KV cache                     220 GB

KV cache per token, this model        ~160 KB

a request with  2,000 tokens   0.3 GB   →  ~700 fit
a request with 32,000 tokens   5.2 GB   →   ~42 fit
```

The last two lines explain a class of incident. **Nothing about the request rate changed, a team started sending longer prompts and the replica's capacity fell by 90%.** So a sizing always states its assumed context length, and the platform caps it.

### A small calculator

Worth having as code, since you'll rerun it every time someone proposes a feature:

```python
from math import ceil

def replicas_needed(req_per_s: float, out_tokens: float,
                    tok_per_s_per_replica: float,
                    spare: int = 1) -> int:
    load = req_per_s * out_tokens
    return ceil(load / tok_per_s_per_replica) + spare

replicas_needed(40, 180, 2500)   # 4
replicas_needed(40, 600, 2500)   # 11   "let's make answers longer"
```

Look at the second call. **A product decision to make answers more thorough nearly tripled the fleet**, with no change in users. That is the kind of conversation this number enables.

### Averages lie a little

One refinement. Sizing on *average output tokens* assumes a mix, and **the mix shifts within the day.** At 11 am the eng team sends long code requests and at 9 pm support sends short ones. So measure peak token load per hour from real traffic, and load test with a **replay of real requests**, lengths included. A synthetic test with every prompt at 512 tokens will pass and then lie to you.

### Little's law, as a check

A ten-second sanity check for any of these numbers. **Requests in progress equal arrival rate times duration:**

```
40 requests/s × 4 s each = 160 in flight
÷ 3 replicas             ≈ 53 per replica
```

The load test said a replica is comfortable up to about 80. Consistent. **If this had come out at 500, something in the plan would be wrong.**

### Reading the diagram

The picture hasn't changed, and replica A now has a number attached to it. **Write "2,500 tok/s at p95 TTFT < 1 s" next to that box.** Then answer: the support team wants to add the customer's full booking history, 12,000 tokens, to every prompt. Which of the calculations above do you rerun before saying yes?

### What an interviewer will push on

*"How would you estimate the number of GPUs for this traffic?"* In tokens. I'd measure the output tokens per second one replica sustains while meeting our TTFT and TPOT targets on replayed real traffic, compute peak token load per model as request rate times average output length, divide and add failure headroom. I'd separately check KV cache memory against expected context lengths, since long prompts cut concurrency sharply.

> **New words**
> - **Prefill / decode:** processing the input tokens of a request, and generating its output tokens one at a time.
> - **KV cache:** per-token intermediate values kept in GPU memory for each request in progress.
> - **Load test replay:** sending recorded production requests at a system to measure its behaviour under realistic load.

### Check yourself

**1. Peak traffic is 25 requests a second with 400 output tokens on average, and a replica sustains 2,000 tokens a second within the latency target. How many replicas, with one spare?**
10,000 tokens a second needs 5 replicas, so 6 with a spare.

**2. A vendor quotes 9,000 tokens per second for your model and GPU. Why measure it yourself?**
That figure is likely at a large batch size with latency far above your targets and with prompt lengths unlike yours. Capacity is only meaningful at your latency promise on your traffic.

## 3
### One door

The hardware is sized. Now put fifty services in front of it and imagine an ordinary Tuesday. **At 3 pm, an analyst on the analytics team writes a script to tag 30 million support tickets, points it at the 70B model and runs it with 500 threads.**

At 3:02, the support bot's time to first token is 40 seconds, and customers in the middle of a conversation about a cancelled flight are looking at a spinner.

**Nobody did anything forbidden, because nothing was forbidden.** This step is the component that changes that. Every request enters through a gateway, and the gateway does four things.

### 1. Who is this?

Every calling service has its own credential, mapped to a team and a priority:

```yaml
clients:
  support-bot:
    team: support
    class: interactive
    models: [chat]

  ticket-tagger:
    team: analytics
    class: batch
    models: [chat, small]
```

This looks bureaucratic and it is the foundation for the other three. **You can't limit, bill or prioritise traffic whose origin you don't know.**

### 2. How much may they use?

A rate limit, **in tokens**, for the reason established in the last step. A limit of 100 requests a second means nothing when a request can cost 60 tokens or 24,000.

The standard mechanism is a **token bucket**, and here the pun is exact. Each team has a bucket that refills at its allowed rate, and each request takes out what it may cost:

```python
class TokenBucket:
    def __init__(self, per_second: int, burst: int):
        self.rate, self.capacity = per_second, burst
        self.level, self.at = float(burst), time.monotonic()

    def take(self, n: int) -> float:
        """Returns 0 if admitted, else seconds to wait."""
        now = time.monotonic()
        self.level = min(self.capacity,
                         self.level + (now - self.at) * self.rate)
        self.at = now
        if self.level >= n:
            self.level -= n
            return 0.0
        return (n - self.level) / self.rate
```

Before the request is forwarded, its cost is **estimated**: prompt tokens can be counted, and output is bounded by `max_tokens`. After it finishes, the bucket is corrected with the real number.

```python
async def admit(client, req):
    cost = count_tokens(req.messages) + req.max_tokens
    wait = buckets[client.team].take(cost)
    if wait > 0:
        raise TooManyTokens(retry_after=ceil(wait))
```

(With several gateway instances, the bucket lives in Redis and the same logic runs as an atomic script.)

Run Tuesday again. **The analyst's script gets its team's allowance and then a stream of `429 retry after 8s`.** The support bot never notices it existed.

### 3. Which model, exactly?

Teams don't ask for `llama-3.3-70b-instruct-fp8-v2`. **They ask for `chat`, and the gateway resolves it:**

```yaml
models:
  chat:
    serve: llama-70b@2026-11
    canary: { version: llama-70b@2026-12, percent: 5 }
  small:
    serve: qwen-8b@2026-10
```

The indirection buys three things:

- **Upgrades without coordination.** Seven teams don't edit code when the model changes
- **Canaries.** 5% of `chat` traffic goes to the new version first, and quality and latency are compared
- **Rollback in seconds.** It is a config change

A team that needs stability, because its output is parsed by something fragile, can pin `chat@2026-11` and move when ready.

### 4. Write down what happened

After every request, a usage event, emitted asynchronously so that it adds nothing to latency:

```json
{
  "team": "support",
  "client": "support-bot",
  "model": "llama-70b@2026-11",
  "input_tokens": 1843,
  "cached_input_tokens": 1600,
  "output_tokens": 121,
  "queue_ms": 12,
  "ttft_ms": 410,
  "total_ms": 3480,
  "status": "ok"
}
```

**Token counts and timings, and no prompt text.** Three consumers read these: a cost report per team, latency dashboards and the autoscaler in step 6.

The cost report deserves a mention now, because it changes behaviour more than any limit does:

```
November, GPU cost by team

support      ₹21.4 L   ████████████████
analytics    ₹ 9.8 L   ███████
hotels       ₹ 6.1 L   ████
search       ₹ 3.2 L   ██
marketing    ₹ 0.2 L   ▏
```

Before this existed, the answer to *who is using the GPUs?* was an argument.

### What the gateway must not do

**Buffer responses.** Tokens stream out of the replica over seconds, and the gateway must pass each chunk on as it arrives. A proxy that collects the whole response before forwarding it, which is the default behaviour of more than one reverse proxy, **turns a 400 ms TTFT into a 6-second one**, and it takes an embarrassingly long time to find.

And **it must notice when the caller goes away.** If a user closes the chat, the gateway cancels the upstream request, so the replica stops generating. Otherwise GPUs spend their time finishing answers for nobody.

```python
async def proxy(request, upstream):
    async with upstream.stream(request) as resp:   # closing this
        async for chunk in resp:                   # cancels the replica
            if await request.is_disconnected():
                return
            yield chunk
```

### Where the gateway stops

A boundary to draw clearly, because the next box is easily confused with it. **The gateway decides *whether* a request may run and *which model* it is for. It doesn't decide *which replica* runs it.** That is the router, step 5, which needs different information: live load and cache contents.

### Is it a single point of failure?

Yes, unless built not to be. **It is stateless, so it runs as several instances behind a load balancer**, its config is cached locally and it fails open on metering. It adds about 3 ms to a request that takes 3 seconds.

### Reading the diagram

Three boxes have appeared or become real: the **gateway, quota · metering**, a **router, load + prefix**, and **usage.** Follow the analyst's script and then a support message through the gateway. **For each, say what each of the four jobs did.** Then note which arrow leaves the gateway without being on the path of the response.

### What an interviewer will push on

*"How do you stop one team from degrading everyone else on shared GPUs?"* Identify every caller and enforce per-team token-based rate limits at the gateway, estimated before the call and corrected after, with traffic classed as interactive or batch so that batch also gets lower scheduling priority downstream. I'd meter tokens per team for cost reporting and make sure the proxy streams and propagates cancellation.

> **New words**
> - **Token bucket:** a rate-limiting algorithm in which capacity refills at a fixed rate up to a maximum and each request consumes some of it.
> - **Canary:** routing a small share of traffic to a new version to compare it before full rollout.

### Check yourself

**1. Why rate-limit in tokens instead of requests?**
GPU work scales with tokens, and requests vary by orders of magnitude. A team could stay under a request limit while consuming most of the hardware with long prompts.

**2. After introducing the gateway, users say answers now appear all at once after several seconds. What is the likely bug?**
The gateway or a proxy in front of it is buffering the response instead of streaming chunks through as they arrive.

## 4
### The GPU is idle and it says 100%

Here is a puzzle. You put the 70B model on four H100s, about ₹1.2 crore of hardware, and serve one user. **They get 35 tokens a second, which feels good. `nvidia-smi` says the GPUs are 100% busy.** And the chips are doing perhaps 1% of the arithmetic they are capable of.

Understanding why, and what an engine does about it, **explains most of serving efficiency.** There are two ideas. Both are intuitive once seen.

### Why it's idle

To produce one token, the GPU has to **read all the model's weights from memory, 70 GB of them, and do a comparatively tiny amount of maths with them.** Then, for the next token, read all 70 GB again.

```
one token, one user

  read 70 GB of weights   ████████████████████████████  ~7 ms
  do the arithmetic       ▏                             ~0.1 ms
```

It is like driving a lorry from Mumbai to Pune to deliver one envelope. **The trip costs the same whether the lorry is empty or full.**

### Idea 1: fill the lorry

If 64 users each need their next token, **read the weights once and compute all 64 tokens from that one read.**

```
one step, 1 user      read 70 GB  →    1 token
one step, 64 users    read 70 GB  →   64 tokens

                      nearly the same time
```

**Roughly 64 times the throughput, for almost the same step time.** That is batching, and it is the reason LLM serving is economically possible.

### But requests don't finish together

The naive way to batch is the way you would batch database writes: collect eight requests, run them as a group and return when the group is done. **For LLMs this is terrible, because answers have different lengths.**

```
STATIC BATCH         step ──▶

slot 1  Asha   ████                         done. slot idle
slot 2  Ravi   ██████████                   done. slot idle
slot 3  Meena  ██████                       done. slot idle
slot 4  John   ████████████████████████████  still going
                    ░░░░░░░░░░░░░░░░░░░░░░  three slots wasted

new request from Kavya: waits for John to finish
```

John asked for an essay. **Three slots sit empty for most of the batch, and Kavya, who wants one sentence, waits fifteen seconds to start.**

### Continuous batching

The fix is to notice that generation already proceeds in steps, one token per step, **so membership of the batch can change between any two steps.** When a request finishes, it leaves. A waiting request takes its place on the very next step.

```
CONTINUOUS           step ──▶

slot 1  Asha   ████Kavya███Imran██████████████
slot 2  Ravi   ██████████Sana██████████Dev████
slot 3  Meena  ██████Priya█████████████Arun███
slot 4  John   ████████████████████████████
```

The engine's main loop, in pseudocode, is short enough to hold in your head:

```python
running, waiting = [], deque()

while True:
    # admit whoever fits, between steps
    while waiting and can_fit(waiting[0]):
        running.append(waiting.popleft())

    # one forward pass: one new token for EVERY running request
    tokens = model.step(running)

    for seq, tok in zip(running, tokens):
        seq.stream(tok)

    # anyone who finished leaves now
    running = [s for s in running if not s.finished]
```

That loop, described in the Orca paper in 2022 and now in every serious engine, **typically improves throughput several times over static batching, and improves latency at the same time.**

### Idea 2: the memory problem

`can_fit` in that code hides the second problem. Every running request needs memory for its **KV cache**, which grows by one entry with every token it generates.

How much do you reserve when a request starts? **You don't know how long its answer will be.** The naive engine reserves for the maximum, say 8,000 tokens:

```
reserved per request, up front

Asha    [██░░░░░░░░░░░░░░░░░░]  used   400 of 8,000
Ravi    [█████░░░░░░░░░░░░░░░]  used 2,000 of 8,000
Meena   [█░░░░░░░░░░░░░░░░░░░]  used   250 of 8,000
John    [████████░░░░░░░░░░░░]  used 3,200 of 8,000

memory: full.  actually used: 18%
new requests: refused
```

**Four users fill the GPU, and four fifths of what they have reserved is empty.** Measurements of early systems found 60–80% of KV memory wasted this way.

### Paged KV cache

The solution will be familiar to anyone who took an operating systems course. **It is virtual memory.** Divide the cache into small fixed-size blocks, say 16 tokens each, and give a request a new block only when it has filled its last one. A per-request table records which blocks are its own.

```
physical blocks, one shared pool

┌──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┐
│A1│R1│J1│A2│M1│R2│J2│  │R3│J3│  │  │   ← free blocks
└──┴──┴──┴──┴──┴──┴──┴──┴──┴──┴──┴──┘

block tables
  Asha   [0, 3]          2 blocks
  Ravi   [1, 5, 8]       3 blocks
  Meena  [4]             1 block
  John   [2, 6, 9]       3 blocks
```

No reservation for tokens that don't exist yet. The waste per request is at most one partly filled block. **The same GPU now holds several times as many requests**, which makes the batch bigger, which is idea 1 again. This is **PagedAttention**, from the vLLM paper in 2023.

And it gives one more thing for free: **two requests whose prompts begin identically can point their tables at the same blocks.** That is prefix caching, and the next step is built on it.

### When memory runs out anyway

Requests grow while they run, so the pool can still empty. **The engine then preempts**: it pauses the most recently admitted request, frees its blocks and resumes it later. Heavy preemption shows up as latency spikes, and is a signal that the replica is over capacity.

### What you configure

You won't write this. You will set the knobs, and an interviewer may ask which matter:

```bash
vllm serve llama-70b-fp8 \
  --tensor-parallel-size 4 \
  --max-num-seqs 96 \
  --max-model-len 16384 \
  --gpu-memory-utilization 0.90 \
  --enable-prefix-caching
```

| Knob | Too low | Too high |
|---|---|---|
| `max-num-seqs`, batch size | GPU underused, cost up | **TPOT rises** for everyone in the batch |
| `max-model-len`, context cap | Some requests rejected | **One huge request crowds out dozens** |
| `gpu-memory-utilization` | Cache smaller than it could be | Out-of-memory crashes |

The load test from step 2 is how they are chosen.

### Reading the diagram

A second replica has appeared, and the change line reads **continuous batching and paged KV cache.** Both live *inside* a replica box. **Explain each to the box's left neighbour in one sentence, as if it were a colleague who has never served a model.** The lorry and virtual memory are allowed.

### What an interviewer will push on

*"What makes a modern LLM inference engine efficient?"* Two things mainly. Continuous batching: decode is memory-bandwidth bound, so one read of the weights serves many sequences, and requests join and leave the batch between steps instead of waiting for it to finish. And paged KV cache: cache memory is allocated in small blocks as sequences grow, like virtual memory, which removes most fragmentation, allows far larger batches and enables prefix sharing.

> **New words**
> - **Continuous batching:** scheduling at the granularity of one generation step, so requests enter and leave a running batch independently.
> - **Paged KV cache:** managing cache memory in fixed-size blocks allocated on demand.
> - **Preemption:** pausing a running request to reclaim its memory, resuming it later.

### Check yourself

**1. Why does serving 64 users at once take nearly the same time per step as serving one?**
Each step is dominated by reading the model weights from memory. That read is shared by every sequence in the batch, and the extra arithmetic is comparatively small.

**2. An engine reserves 8,000 tokens of cache per request and typical responses total 1,200. What fraction of reserved memory is wasted, and what fixes it?**
About 85%. Paged allocation, which assigns blocks as tokens are produced.

## 5
### Which replica?

There are now six copies of the 70B model running. A request arrives, and something has to pick one. **For a normal web service this is a solved problem: round robin.** This step is about why that is a poor answer here, and what a good one looks like.

### Problem 1: requests aren't the same size

Round robin assumes that dealing requests out evenly deals *work* out evenly. Deal these six requests to three replicas:

```
replica A   ← 120-token question     ← 90-token question
replica B   ← 31,000-token contract  ← 28,000-token transcript
replica C   ← 200-token question     ← 150-token question
```

**Each got two. Replica B is saturated for the next forty seconds and the other two are nearly idle.** So the first improvement is to balance on actual load. Engines expose it, and two numbers carry most of the information: **how full the KV cache is, and how many requests are waiting.**

```python
def load(r: Replica) -> float:
    return r.kv_cache_used + 0.1 * r.requests_waiting
```

Sending each request to the replica with the lowest load is already far better than round robin.

### Problem 2: replicas remember

Now the more interesting one. Look at what the support bot actually sends, request after request:

```
┌──────────────────────────────────────┐
│ You are the support assistant for    │
│ SafarGo. Refund policy: ...          │   1,600 tokens
│ Cancellation rules: ...              │   IDENTICAL on every
│ Tone guidelines: ...                 │   request, all day
├──────────────────────────────────────┤
│ Customer: can I change the name      │   40 tokens
│ on my Goa booking?                   │   different each time
└──────────────────────────────────────┘
```

**97% of this prompt is the same as the last one.** And the engine, with prefix caching on, keeps the KV blocks it computed for that first part. So the cost of the request depends on where it lands:

```
lands on a replica that has seen this prefix
    compute 40 tokens of prefill        TTFT  ~120 ms

lands on a replica that hasn't
    compute 1,640 tokens of prefill     TTFT  ~450 ms
```

**Nearly four times faster, and far less GPU work, purely from the choice of replica.** It gets stronger in a multi-turn chat, where turn 8's prompt contains all of turns 1 to 7: the replica that served turn 7 has almost the whole thing cached.

So the replicas are not interchangeable, and **the router should prefer the one that already holds the prefix.**

### Problem 3: the two goals fight

Follow "always send to the replica with the cached prefix" to its conclusion. **Every support request shares that system prompt, so every support request goes to replica A**, which melts while five others sit idle.

So the policy is both, with a limit:

> **Prefer the replica that has the prefix, unless it is meaningfully busier than the least busy one.**

### In code

```python
def pick(req, replicas, block_index, slack=0.25):
    least = min(replicas, key=load)

    blocks = hash_prefix_blocks(req.tokens)      # hash every 256 tokens
    best, best_hits = None, 0
    for r in replicas:
        hits = block_index.matching_prefix(r.id, blocks)
        if hits > best_hits:
            best, best_hits = r, hits

    if best and load(best) <= load(least) + slack:
        return best
    return least
```

`slack` is the knob. At 0, it is pure load balancing. At infinity, pure cache affinity. **In between, a popular prefix naturally spreads onto a second and third replica as the first fills up, and each of those then has it cached too.**

### How does the router know what is cached?

Three approaches, in increasing order of precision:

| Approach | How | Good and bad |
|---|---|---|
| **Consistent hashing** on the first N tokens or a session id | Same prefix, same replica | **Very simple.** Blind to eviction and to load |
| **Approximate index** in the router | Remember which prefixes it recently sent where | **A good default.** Can be slightly wrong, and being wrong only costs a cache miss |
| **Replicas report their cache contents** | Events as blocks are added and evicted | Most accurate. More moving parts |

Start with the middle one. **A wrong guess here is never incorrect, only slower**, which is a nice property for a heuristic to have.

### Help the cache help you

The router can only find a shared prefix if there is one. **A prefix is shared only up to the first byte that differs.** So a small piece of guidance to the product teams is worth a lot:

```
BAD                               GOOD

Current time: 14:32:07            You are the support assistant...
Request id: 8f3a1                 Refund policy: ...
You are the support assistant...  Tone guidelines: ...
Refund policy: ...                ───────
Tone guidelines: ...              Current time: 14:32:07
                                  Request id: 8f3a1

cached: 0 tokens                  cached: 1,600 tokens
```

Same information. **The version on the left changes on its first line and defeats caching entirely.** Stable text first, variable text last. The platform team should publish the cache hit rate per team, because it will find these.

### One thing about privacy

A note for completeness. **A cache shared between tenants can leak information through timing**: a fast response reveals that someone recently sent the same prefix. Inside one company this is usually acceptable. Between customers it isn't, and cache keys are then salted per tenant.

### Which model, too

The diagram has also gained **replica C, small model.** The same router handles it, with a step before all of this: **filter to the replicas serving the resolved model version**, then apply load and prefix.

```python
def route(req):
    candidates = registry.healthy_replicas(req.model_version)
    if not candidates:
        raise NoCapacity(req.model_version)
    return pick(req, candidates, block_index)
```

`healthy` comes from health checks, and excludes replicas that are draining for a deploy.

### Reading the diagram

The router's label has read **load + prefix** since step 3, and you can now explain it. **Send three requests through: the tenth support message of the hour, a one-off 30,000-token contract and the tenth support message again at a moment when replica A is at 95%.** Say where each goes and which of the two words decided it.

### What an interviewer will push on

*"You have ten replicas of a model. How do you load balance requests across them?"* Not round robin, since request cost varies hugely and replicas hold prefix caches. I'd route on a combination: prefer the replica with the longest cached prefix for the request, unless its KV usage and queue depth exceed the least-loaded replica by more than a threshold. I'd also encourage stable-first prompt layouts and track cache hit rate.

> **New words**
> - **Prefix caching:** reusing KV cache computed for the identical beginning of an earlier prompt.
> - **Cache-aware routing:** choosing a replica partly based on what it already has cached.

### Check yourself

**1. Prefix cache hit rate for one team fell from 85% to 0% after a deploy, and TTFT tripled. What would you look for in their diff?**
Something variable added near the start of the prompt, such as a timestamp, a request id or a user's name. Everything after the first differing token can't be reused.

**2. Why cap how much the router prefers cache affinity?**
A very common prefix would otherwise send most traffic to one replica and overload it while others are idle.

## 6
### A new copy takes six minutes

At 7:58 pm, an airline cancels forty flights because of fog in Delhi. **Within three minutes, traffic to the support bot has tripled.** Every company that has run a web service knows what should happen now: the autoscaler notices and adds servers.

Here is what that means for a 70B model:

```
7:58:00   traffic triples
7:59:30   autoscaler decides to add a replica
7:59:35   request 4 GPUs from the scheduler            ~30 s
8:00:05   pull the container image, 12 GB              ~60 s
8:01:05   download 70 GB of weights from object store  ~180 s
8:04:05   load weights into GPU memory                 ~45 s
8:04:50   compile kernels, warm up                     ~40 s
8:05:30   ready

7.5 minutes after the spike began
```

A stateless web pod would have been up in ten seconds. **For seven and a half minutes, the people stranded at the airport got timeouts.** This step is about that gap, and there are three answers to it, used together.

### Answer 1: be early

If reacting is slow, react to an earlier signal. **The default autoscaling metric, CPU utilisation, is useless here**: the CPU on a GPU server is nearly idle whatever is happening. GPU utilisation is little better, since it reads 100% at one request and at eighty.

The signal that works is **work waiting to be done, in tokens:**

```python
def desired_replicas(m: Metrics, per_replica_tps=2500) -> int:
    backlog = m.queued_prompt_tokens + m.queued_output_tokens_est
    demand = m.output_tokens_per_s + backlog / 10   # clear it in ~10 s
    return ceil(demand / (per_replica_tps * 0.75))  # aim for 75% full
```

Queued tokens rise **the moment** replicas start falling behind, before latency has visibly degraded. And the 0.75 means the fleet starts growing while there is still room.

Two asymmetries belong in the policy. **Scale up fast and down slowly**: adding on 30 seconds of evidence and removing only after 20 quiet minutes, because a replica removed by mistake costs another seven minutes to get back.

```yaml
autoscale:
  up:   { window: 30s,  max_step: 3 }
  down: { window: 20m,  max_step: 1 }
  min_replicas: 4
  max_replicas: 12
```

And for patterns you know, **don't react at all. Schedule.** Traffic rises every evening at 6 and on every long weekend, so scale at 5:30.

### Answer 2: keep a spare

The second answer is the unglamorous one that works best. **Keep one or two replicas running that aren't needed right now.** When the fog hits, they absorb traffic in zero seconds, and buy the autoscaler the minutes it needs.

It feels wasteful, so do the sum:

```
one warm spare, 4 GPUs × ₹250/h   = ₹1,000 an hour
                                  = ₹7.3 lakh a month
```

Not trivial. **And it needn't be idle**: in the next step it runs batch work, and is taken back the moment interactive traffic needs it. A spare that earns its keep is the best version of this.

### Answer 3: make starting faster

Look again at the timeline and ask which lines are avoidable. **Nearly half was downloading the same 70 GB that was downloaded yesterday.**

| Step | Before | Technique | After |
|---|---:|---|---:|
| Container image | 60 s | Pre-pulled on every GPU node | 0 s |
| **Weights download** | **180 s** | **Cached on the node's local NVMe** | **0 s** |
| Weights into GPU | 45 s | Format that loads in parallel, such as safetensors | 25 s |
| Kernel compile | 40 s | Cache compiled artefacts | 5 s |
| GPU allocation | 30 s | | 30 s |
| **Total** | **~6 min** | | **~1 min** |

One minute instead of six, with nothing clever in it.

### The model store

That weights cache implies a component, and it is the new box in the diagram. **A model store: the versioned home of every set of weights the platform can serve**, in object storage, with a local cache on each node.

```
object storage                      GPU node
┌────────────────────┐             ┌──────────────────────┐
│ llama-70b@2026-11  │  once, per  │ NVMe cache           │
│ llama-70b@2026-12  │  node       │  llama-70b@2026-11 ✓ │
│ qwen-8b@2026-10    │ ──────────▶ │  qwen-8b@2026-10   ✓ │
│ eng-tune@7         │             └──────────┬───────────┘
└────────────────────┘                        │ ~25 s
                                              ▼
                                         GPU memory
```

Versions are immutable and checksummed. **When a new version is published, a background job pre-places it on nodes before any traffic is pointed at it.**

### The controller

And something has to do all of this: a **controller** that owns the desired state. It is the familiar reconciliation loop from Kubernetes:

```python
async def reconcile(model):
    want = desired_replicas(await metrics.for_model(model))
    want = clamp(want, model.min_replicas, model.max_replicas)
    have = await replicas.list(model)

    if len(have) < want:
        for _ in range(want - len(have)):
            gpus = await gpu_pool.acquire(model.gpus, evict="batch")
            await replicas.start(model, gpus)
    elif len(have) > want and cooled_down(model):
        victim = least_loaded(have)
        await router.drain(victim)      # stop new requests
        await victim.wait_idle(120)     # let streams finish
        await replicas.stop(victim)
```

Note `evict="batch"` on the way up and the **drain** on the way down. A replica with eighty half-written answers in it isn't killed. It stops receiving new requests and is removed once they finish.

### Deploys are the same problem

Rolling out a new model version means starting new replicas and stopping old ones, so all of the above applies, plus one constraint: **you need spare GPUs for the overlap.** If the fleet is completely full, there is nowhere to start the new version. Capacity planning includes one replica's worth of headroom for this.

### Scale to zero?

A natural question, for the marketing team's fine-tune that gets 300 requests a day. **It can unload when idle, and the first user after a quiet hour waits a minute.** For an internal tool that is fine. For small fine-tunes there is a better option: **LoRA adapters**, a few hundred megabytes each, can be loaded on top of one shared base model, so twenty fine-tunes need one set of replicas instead of twenty.

### Reading the diagram

Two new boxes: a **controller, deploy · scale**, and a **model store** with an arrow labelled **weights.** Run the fog night through them. **At 7:58, what does the controller see, what does it do and where do the 70 GB come from?** Then run it again with the model store deleted and give the time difference.

### What an interviewer will push on

*"Traffic to a 70B model triples in five minutes. How does your platform respond?"* Warm spare replicas absorb the first minutes, since a cold start takes several. The autoscaler triggers on queued tokens, scales up quickly and down slowly and preempts batch work for GPUs. Cold start is cut to about a minute with pre-pulled images and weights cached on local disk, and known daily peaks are scaled for in advance.

> **New words**
> - **Cold start:** the time from deciding to run a new replica until it can serve requests.
> - **Warm spare:** an already running replica kept available to absorb sudden load.
> - **Reconciliation loop:** a controller pattern that repeatedly compares desired state with actual state and acts on the difference.

### Check yourself

**1. An autoscaler for GPU replicas is configured to scale on CPU utilisation above 70%. What will happen during a traffic spike?**
Probably nothing. The work is on the GPU and CPU stays low. Scale on queued tokens or a similar measure of pending work.

**2. Why scale down much more slowly than up?**
Removing a replica that is needed again shortly afterwards costs another cold start and a period of bad latency. Keeping it a little longer is cheaper.

## 7
### 4 am

Look at the platform's GPUs over one ordinary day:

```
GPUs in use by interactive traffic, out of 96

00:00  ██████                        14
04:00  ███                            7
08:00  ████████████                  28
12:00  ████████████████              38
16:00  ███████████████               35
20:00  ████████████████████          47
23:00  ██████████                    22
       ─────────────────────────────────
       average                       27   =  28% utilisation
```

**The company owns 96 and uses 27, on average.** The unused 69 cost about ₹1.25 crore a month. Meanwhile, the hotels team has four million reviews to summarise and has been told there is no capacity.

This step puts those two facts together.

### Batch work is different in one useful way

Ask the hotels team what they need. **"All four million summarised by 6 am on Monday."** Notice what they didn't say. They didn't say when to start, how fast any single review should be done or that the work can't pause for an hour.

**That flexibility is valuable.** A job that can be paused at any moment can safely use a GPU that might be needed at any moment.

### Two classes

So every request carries one of two priorities, assigned from the client's registration:

| | **Interactive** | **Batch** |
|---|---|---|
| Someone is waiting | Yes | No |
| Success is | TTFT < 1 s | Finished by the deadline |
| When capacity is short | **Served first** | **Waits** |
| May be interrupted | No | **Yes, at any time** |
| Charged to the team at | Full rate | **A large discount** |

The discount is there on purpose. **It gives teams a reason to label their work honestly.**

### A queue, not an endpoint

Batch work doesn't come in through the chat API. **A team submits a job, and the platform pulls items from it when it has room.**

```bash
$ infer batch submit \
    --model chat \
    --input  s3://hotels/reviews/*.jsonl \
    --output s3://hotels/summaries/ \
    --deadline "2026-12-21 06:00"

job b_7c21 queued. 4,012,338 items. estimated 31 GPU-hours.
```

The job is split into chunks of, say, a thousand items. **Each chunk is idempotent and its completion is recorded**, so an interruption costs at most the chunk in progress.

### Filling the trough

A dispatcher watches how much capacity interactive traffic is leaving free, and feeds batch work into that:

```python
async def dispatch():
    while True:
        for r in router.healthy_replicas():
            room = r.kv_capacity * 0.70 - r.kv_used     # keep 30% free
            while room > 0 and (item := queue.next(r.model)):
                r.submit(item, priority="batch")
                room -= item.estimated_kv
        await asyncio.sleep(1)
```

The `0.70` is the important number. **Batch may fill a replica to 70% and no more**, so an interactive request arriving now always finds space.

### Protecting the interactive user

Space isn't the only thing shared. **A batch request in the same GPU batch as a customer's chat slows that chat's tokens down.** So three protections, from coarse to fine:

1. **Whole replicas for batch at night.** At 1 am, the controller converts idle replicas to batch-only. No mixing at all
2. **Priority in the engine's queue.** A waiting interactive request is admitted before any waiting batch item
3. **Preemption.** If an interactive request needs memory that batch items hold, **the batch items are cancelled on the spot** and go back to the queue

```python
def admit(req, engine):
    if req.priority == "interactive" and not engine.fits(req):
        for victim in engine.running_batch_items(newest_first=True):
            engine.cancel(victim)            # will be retried later
            if engine.fits(req):
                break
    return engine.fits(req)
```

### The evening handover

Replay a full day with this in place, including the moment that matters:

```
GPUs        interactive ████    batch ▒▒▒▒

04:00  ███▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒     reviews job running flat out
08:00  ████████████▒▒▒▒▒▒▒▒▒▒▒▒      batch shrinks as people wake
12:00  ████████████████▒▒▒▒▒▒
16:00  ███████████████▒▒▒▒▒▒▒
19:58  ████████████████▒▒▒▒▒▒
20:01  █████████████████████████▒    fog. interactive surges.
                                     batch evicted in seconds
23:00  ██████████▒▒▒▒▒▒▒▒▒▒▒▒▒▒      batch resumes where it left off
```

Look at 20:01. **The fog-night spike from step 6 is absorbed partly by evicting batch**, which is far faster than starting anything. The warm spare and the batch capacity are the same GPUs. Average utilisation goes from 28% to over 70%, **which is the same as buying 80 more GPUs.**

### Deadlines

Batch waits, and it mustn't wait forever. **The dispatcher orders jobs by how close they are to missing their deadline:**

```python
def slack(job, now, rate):
    time_needed = job.items_left / rate
    return (job.deadline - now) - time_needed

jobs.sort(key=slack)        # least slack first
```

And if a job's slack goes negative, **its owner is told immediately**, on Saturday, instead of discovering it on Monday at 6:05: *at the current rate, b_7c21 will finish 3 hours late.*

### Isolation between interactive teams

One more form of the problem. Support and search are both interactive and both on time-critical paths. **Search needs 400 ms and support's long chats can hold it up.** Options, in order of strength:

| Measure | Cost |
|---|---|
| Per-team token limits, from step 3 | Free. Do this always |
| A cap on how much of a replica one team may occupy | Small |
| **Dedicated replicas for the team with the strictest promise** | Their idle capacity is theirs alone |

Search gets two dedicated replicas of the small model. **Sharing is the default and dedication is the exception that a team justifies with a latency requirement.**

### Reading the diagram

A new box: a **batch queue**, with an arrow into the router labelled **idle capacity.** That label is the whole design. **Say what is true of work that travels along this arrow and isn't true of work that arrives through the gateway's front door.** Then trace a batch item that is halfway done at 20:01.

### What an interviewer will push on

*"GPU utilisation is 28% on average and the hardware is expensive. How do you improve it without hurting latency?"* Run offline work in the troughs: a batch queue of idempotent, interruptible chunks dispatched only into spare capacity, with a memory ceiling, lower scheduling priority and immediate preemption when interactive requests need room. Order jobs by deadline slack, price batch lower so teams classify honestly and keep dedicated replicas only where a latency promise requires it.

> **New words**
> - **Priority class:** a label on work that determines which requests are served first and which may be interrupted.
> - **Slack:** the time remaining before a deadline minus the time the remaining work needs.

### Check yourself

**1. Why must batch items be idempotent?**
They can be cancelled at any moment to free capacity for interactive traffic and will be run again, so running one twice must not cause a problem.

**2. Interactive p95 TTFT got worse after batch was enabled, although batch only uses up to 90% of KV memory. What would you try?**
Lower the ceiling, make sure interactive requests preempt batch items and keep batch off replicas serving the most latency-sensitive traffic. Batch items in the same running batch also slow each decode step.

## 8
### Replica 4 is gone

2:47 pm. A GPU on the node running replica 4 throws an ECC error and the process dies. **At that instant it was in the middle of 74 answers.** This last step is what happens in the next ten seconds, and it starts with a question that has a surprisingly precise answer: *can we just retry them?*

### Sort the 74

They are not all in the same situation. **Divide them by one question: has the user seen anything yet?**

```
74 requests on replica 4 when it died

  19   waiting, or still in prefill.
       not one token has been sent              → RETRY. invisible

  55   mid-answer. tokens already streamed      → CANNOT silently retry
       to the client
```

For the 19, retrying on another replica is perfect. The user sees a response that took a second longer.

For the 55, look at what a retry would do. A customer is reading:

> Yes, you can change the name on your booking. There is a fee of

**The replica dies there.** Retry on replica 2, which starts the answer from the beginning, and the customer sees:

> Yes, you can change the name on your booking. There is a fee ofUnfortunately, name changes aren't permitted within 48 hours of...

**Two answers welded together, which contradict each other.** A new generation is a different sample. So for these, the honest behaviour is an error event, and the client shows *Something went wrong. Try again.*

### The rule, in code

It comes down to one boolean:

```python
async def serve(req):
    sent = False
    for attempt in range(3):
        replica = router.pick(req, exclude=req.failed)
        try:
            async for chunk in replica.stream(req):
                yield chunk
                sent = True
            return
        except ReplicaLost:
            req.failed.add(replica.id)
            if sent:
                yield Event("error", code="interrupted", retryable=True)
                return
            metrics.increment("retry.before_first_token")
    yield Event("error", code="unavailable")
```

**Retry freely until the first byte has left. Never after.** It is a small rule that interviewers like, because it is obviously right once said and easily missed before.

(Batch items are the pleasant case. Nobody has seen anything, so all of them simply go back on the queue.)

### Notice quickly

The retry only helps if the failure is detected. **A process that exits is easy. A GPU that hangs is not**: the process is alive, the health endpoint returns 200 and no tokens are being produced.

So the health check should test the thing that matters:

```python
def healthy(r: Replica, now: float) -> bool:
    if r.running_requests == 0:
        return r.probe_generates_a_token(timeout=2.0)
    return now - r.last_token_at < 5.0      # busy, so it must be producing
```

*It has work and hasn't produced a token in five seconds* catches the hang. The router stops sending to it, and the controller replaces it using the machinery from step 6.

### The blast radius of one GPU

A detail that surprises people. **Our 70B replica spans four GPUs, and it needs all four.** One failed GPU takes out the whole replica, a quarter of the capacity of those four cards. The bigger the model, the bigger the unit of failure, which is why sizing in step 2 added a spare **replica** and not a spare GPU.

And spread replicas of the same model across nodes and racks, **so that one power supply doesn't take out all six copies of `chat`.**

### When there isn't enough

Now the harder case. It is the fog night, and three replicas are down as well. **Demand is 150% of what the remaining fleet can serve within its promises.** Retrying won't help. Autoscaling won't help for minutes.

If nothing is decided, everyone's requests queue together and **everyone times out**, including the stranded passengers. So there is a ladder, agreed in advance, from least to most painful:

| Level | Action | Who notices |
|---:|---|---|
| 1 | **Pause all batch work** | Nobody |
| 2 | Reject low-priority interactive traffic: marketing drafts, internal tools | Employees |
| 3 | Cap `max_tokens` | Shorter answers |
| 4 | **Serve `chat` from the 8B model** for clients that have opted in | Somewhat simpler answers |
| 5 | Reject new requests with `429` and `Retry-After` | Customers, honestly and in milliseconds |

Level 4 deserves a comment. **A smaller model answering is often much better than a larger one timing out**, and it isn't acceptable for every use. So each client declares, in config, on a calm day:

```yaml
clients:
  support-bot:
    on_overload: fallback:small    # a simpler answer beats none
  risk-classifier:
    on_overload: reject            # a worse classification is worse than none
```

### Test it

All of this is code that runs rarely, which means it is code that is probably broken. **Kill a replica on purpose, on a weekday afternoon, every month**, and check that the dashboard shows retries, that no spliced answers reached a client and that the replacement came up in the time you claim.

### The number that runs the platform

The callout on this step: **report cost per million tokens, per team. It drives every efficiency conversation.** Everything in the lesson rolls up into it:

```
                     GPU cost     output tokens    ₹ per 1M     cache
team                 November       November        tokens     hit rate
support              ₹21.4 L         310 M           ₹ 690       84%
search               ₹ 3.2 L         240 M           ₹ 133       61%
hotels (batch)       ₹ 6.1 L         520 M           ₹ 117       72%
eng                  ₹ 7.9 L          64 M           ₹1,234       9%  ◀──
─────────────────────────────────────────────────────────────────
platform             ₹38.6 L        1,134 M          ₹ 340
```

Look at the eng row. **Their tokens cost nearly four times the average, and the last column suggests why**: a 9% cache hit rate. An hour of looking finds a timestamp at the top of their system prompt. Fixing it saves about ₹4 lakh a month.

That is the platform paying for itself, and it is only visible because this table exists.

### The whole answer, in one minute

> "A gateway authenticates teams, enforces token quotas and resolves logical model names. A router picks a replica by prefix-cache affinity within a load limit. Replicas run an engine with continuous batching and a paged KV cache, sized by output tokens per second at our TTFT and TPOT targets. A controller autoscales on queued tokens, with warm spares and weights cached locally. Batch fills idle capacity and is preemptible. On failure we retry only before the first token, and under shortage we shed load in a pre-agreed order. I report cost per million tokens per team."

### Reading the diagram

The finished platform. **Unplug replica A while it is serving 74 requests and narrate ten seconds, naming every box that does something.** Then, last exercise: cover the diagram and redraw it from memory, and write beside each box the single number you would most want on a dashboard for it.

### What an interviewer will push on

*"A replica crashes while serving requests. What happens to them?"* Requests that haven't streamed anything are retried transparently on another replica. Those already partway through return a retryable error, since a second generation would splice a different answer onto the first. Hung replicas are detected by absence of token progress, the controller replaces the replica and if capacity is short we shed load by priority and fall back to a smaller model where clients have opted in.

> **New words**
> - **Blast radius:** how much is affected by the failure of a single component.
> - **Load shedding:** deliberately refusing some work so that the rest can be served well.

### Check yourself

**1. A request fails on a replica after prefill but before any token was sent to the client. Is it safe to retry?**
Yes. The client has seen nothing, so a retry is invisible apart from the added latency.

**2. A health check calls `/health` and gets 200, but users of that replica see responses hang. Why, and what would you check instead?**
The web server can be alive while the GPU work is stuck. Check token progress: if the replica has running requests and has produced no token for some seconds, it is unhealthy.

**3. One team's cost per million tokens is five times the others', on the same model. Name two things to look at.**
Their prefix cache hit rate and their prompt-to-output ratio. Very long prompts, or a variable value at the start that defeats caching, are common causes.
