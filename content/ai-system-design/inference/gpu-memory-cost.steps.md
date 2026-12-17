## 1
### "What will it cost?"

You are in a planning meeting at a company that sells software to clinics. Product wants to add an assistant that drafts patient follow-up messages, running on a 70B open model that you host. The head of engineering turns to you:

> *"How many GPUs do we need, and what's the monthly bill?"*

This question is asked, in nearly these words, in staff-level AI design interviews. **It can be answered in about five minutes with arithmetic you can do on a whiteboard**, and this lesson is that five minutes, one stage per step.

### Don't start with GPUs

The instinct is to start talking about hardware. **Start with demand.** You cannot size a fleet for a load you haven't stated, and the single most common way these estimates go wrong is skipping this.

And there is one thing to get right about demand for LLMs specifically:

> **Requests per second is the wrong unit. Tokens per second is the right one.**

Two services can each receive 10 requests a second. One classifies tweets, at 100 tokens in and 2 out. The other drafts contracts, at 20,000 in and 3,000 out. **One fits on a single GPU and the other needs a room.**

### Four questions

So you ask product four things, and they usually know the answers roughly:

1. **How many requests, at the peak hour?**
2. **How much goes in, per request?**
3. **How much comes out, per request?**
4. **How long will a user wait?**

For the clinic assistant, the conversation produces:

```
3,000 clinics
each sends ~120 messages a day            360,000 requests/day
concentrated in a 10-hour day             ~10 requests/s average
busiest hour is ~2× the average            20 requests/s at peak

input:  patient history + instructions     1,500 tokens
output: a drafted message                    250 tokens

wait:   starts within 1 s, done within 10 s
```

### Multiply

Now convert to tokens, **keeping input and output separate**, because they cost very different amounts to process:

```
at peak
input    20 req/s × 1,500 tokens  =  30,000 tokens/s   prefill
output   20 req/s ×   250 tokens  =   5,000 tokens/s   decode
```

That is your demand. **30,000 prefill tokens a second and 5,000 decode tokens a second.** Everything in the rest of the lesson is derived from those two numbers.

### And how many at once?

There is one more quantity, and it falls out of a result you may know from queueing theory, **Little's law**: the number of things in a system equals the arrival rate times how long each stays.

```
concurrent requests  =  requests per second  ×  seconds each takes
                     =  20 × 8 s
                     =  160 in flight
```

**160 requests being processed at any moment during the peak.** You will need that in the next step, because each of them occupies GPU memory for as long as it is in flight.

It is the same reasoning as a restaurant: 20 parties arrive per hour and each stays two hours, so you need 40 tables.

### As code

If it is useful to see it as a function:

```python
def demand(rps, tokens_in, tokens_out, seconds):
    return {
        "prefill_tps": rps * tokens_in,
        "decode_tps":  rps * tokens_out,
        "concurrent":  rps * seconds,
    }

demand(rps=20, tokens_in=1500, tokens_out=250, seconds=8)
# {'prefill_tps': 30000, 'decode_tps': 5000, 'concurrent': 160}
```

### Peak, not average

One trap before moving on. The daily volume is 360,000 requests, and 360,000 divided by the 86,400 seconds in a day is **about 4 requests a second.** A fleet sized for that would be five times too small at 11 am on a Monday.

**Size for the peak.** Ask when it is, and ask whether there are events: results day for an education app, the last day of the month for payroll, a festival sale for e-commerce. The average is for estimating the bill on a pay-per-token API. **The peak is for buying hardware.**

### Say the assumptions out loud

In an interview, half the credit for this step is in how it is presented. Write the assumptions on the board **as assumptions**:

> *"I'll assume 20 requests a second at peak, 1,500 tokens in, 250 out, about 8 seconds per request. If the history is much longer than 1,500 tokens, that changes the memory number most, so I'd want to confirm it."*

That last sentence shows you know which input the answer is sensitive to. It is the most senior-sounding thing in the whole exercise, and it costs one breath.

### Reading the diagram

One box: **demand.** Fill it in from memory with the three numbers for the clinic assistant. Then redo them for a different product, a coding assistant at 5 requests a second with 30,000 tokens in and 500 out, taking 15 seconds each, and notice which of the three changed most.

### What an interviewer will push on

*"Estimate the infrastructure for an LLM feature with a million requests a day."* I'd start from demand in tokens: peak requests per second, input and output tokens per request and request duration. That gives prefill tokens per second, decode tokens per second and concurrency via Little's law. Then I'd check GPU memory for weights plus KV cache at that concurrency, and divide throughput demand by measured per-node throughput.

> **New words**
> - **Peak load:** the request rate during the busiest period, which capacity must cover.
> - **Little's law:** the average number of items in a system equals the arrival rate multiplied by the average time each spends in it.
> - **In flight:** currently being processed.

### Check yourself

**1. A service gets 50 requests a second at peak and each takes 6 seconds. How many are in flight?**
300.

**2. 2 million requests a day, with a peak hour at 3× the average. What is the peak request rate?**
About 70 per second: the average is about 23.

## 2
### Does it fit?

We have the demand: 160 requests in flight at peak, each with about 1,750 tokens by the time it finishes. The next question is about space. **Can one server hold the model and all 160 of those conversations?**

This is a yes-or-no question with a two-minute answer, and you do it before thinking about speed, **because if it doesn't fit, speed is irrelevant.**

### What the server has

A standard unit for this kind of work is a node with **eight H100 GPUs, each with 80 GB.**

```
8 × 80 GB  =  640 GB of GPU memory
```

### What has to go in it

Three things. Go through them in order.

**1. The weights.** Parameters times bytes per parameter.

```
70 billion × 2 bytes (BF16)  =  140 GB
```

**2. The KV cache.** Tokens in flight times bytes per token. For a 70B-class model, about 0.33 MB per token.

```
160 requests × 1,750 tokens  =  280,000 tokens
280,000 tokens × 0.33 MB     ≈   92 GB
```

**3. Headroom.** Activations, the engine's buffers, communication between the GPUs and slack for requests that run long. **Allow 15 to 20% of the node.**

```
about 110 GB
```

### Add it up

```
640 GB node
├──────────────────────────────────────────────┐
│ weights                               140 GB │  ████████
│ KV cache, 160 requests                 92 GB │  █████
│ headroom                              110 GB │  ██████
│ spare                                 298 GB │  ░░░░░░░░░░░░░░░
└──────────────────────────────────────────────┘
```

**It fits, comfortably.** There are about 300 GB free, which could hold another 500 such conversations.

### The same sum as a function

```python
def fits(params_b, bytes_per, kv_mb_per_token,
         concurrent, tokens_each,
         node_gb=640, headroom=0.18):
    weights = params_b * bytes_per
    kv      = concurrent * tokens_each * kv_mb_per_token / 1000
    usable  = node_gb * (1 - headroom)
    return {
        "weights_gb": weights,
        "kv_gb": round(kv),
        "fits": weights + kv <= usable,
    }

fits(70, 2, 0.33, concurrent=160, tokens_each=1750)
# {'weights_gb': 140, 'kv_gb': 92, 'fits': True}
```

### Now break it

The value of having the formula is that you can answer the follow-up questions instantly. **An interviewer will change one number and watch what you do.**

*"Product wants to include the patient's full two-year history: 16,000 tokens."*

```
KV = 160 × 16,250 × 0.33 MB  =  858 GB
```

**It no longer fits, by a wide margin.** And nothing changed except the prompt. The options, which you can now list: retrieve the relevant parts of the history, use an 8-bit KV cache to halve it or split the traffic over two nodes.

*"Fine. What if we use the 8B model?"*

```
weights   16 GB
KV        160 × 1,750 × 0.13 MB  =  36 GB
```

**52 GB. That fits on a single GPU**, so one node could host eight independent copies.

*"And a 400B model?"*

```
weights   800 GB
```

**The weights alone exceed the node.** Either FP8, at 400 GB, or two nodes working as one, which brings the network between them into every token.

### The table to have in your head

On one 8 × 80 GB node, with 2,000-token conversations:

| Model | Weights, BF16 | Room for KV | Conversations that fit |
|---:|---:|---:|---:|
| 8B | 16 GB | ~500 GB | **~1,900** |
| **70B** | **140 GB** | **~385 GB** | **~580** |
| 70B in FP8 | 70 GB | ~455 GB | ~690 |
| 400B | 800 GB | — | **Doesn't fit** |

### Fitting is necessary and not sufficient

One caution before the next step. **"580 conversations fit" does not mean the node can serve 580 users well.** With that many in a batch, each step takes longer and every user's text slows down. Memory gives you a ceiling on concurrency. **The latency target usually gives you a lower one**, and finding that requires a measurement, which is step 3.

### Why eight GPUs act as one

A detail that may be asked. The 140 GB of weights doesn't sit on one card. **It is split across the eight with tensor parallelism**: each GPU holds an eighth of every layer's matrices and does an eighth of the work, and they exchange results over NVLink, a very fast link inside the node, at every layer.

That is why the unit of capacity is the **node**, and why you wouldn't split a latency-sensitive model across two nodes if you could avoid it. The link between nodes is much slower.

### Reading the diagram

A second box, **one 8×H100 node**, with an arrow from **demand.** Divide that box into its bands, weights, KV cache and headroom, with a number on each for the clinic assistant. Then say which band doubles if the prompts double in length and which doesn't move at all.

### What an interviewer will push on

*"Can we serve a 70B model to 300 concurrent users with 4k contexts on one H100 node?"* Weights are 140 GB in BF16. KV is 300 × 4,000 × 0.33 MB, about 400 GB. That's 540 GB of 640 before headroom, which is too tight. I'd use an FP8 KV cache to bring it to about 200 GB or plan two nodes, and then load test, since TPOT at that batch size may bind first.

> **New words**
> - **Node:** one server, here containing eight GPUs connected by a fast link.
> - **Headroom:** memory or capacity deliberately left free for overheads and variation.
> - **Tensor parallelism:** splitting each layer's matrices across several GPUs.

### Check yourself

**1. How much KV cache do 100 concurrent requests of 5,000 tokens need at 0.33 MB per token?**
About 165 GB.

**2. A 30B model in BF16 with 50 GB of KV cache: does it fit on a single 80 GB GPU?**
No. The weights are 60 GB, so the total is 110 GB before headroom.

## 3
### How many tokens a second is a node?

We know it fits. Now the question is throughput: **how much of our demand can one node serve, while keeping users happy?** Then the fleet size is a division.

### You have to measure this

There is a temptation to calculate it from the GPU's spec sheet. **Don't.** Real throughput depends on the batch size, the mix of prompt and output lengths, the serving engine, its version and a dozen flags, and calculated figures are often off by 3×.

The good news is that measuring it takes an afternoon on one rented node, for perhaps a few thousand rupees.

### The load test

The procedure:

1. Deploy the model on one node with the serving engine you intend to use
2. Build a set of requests that look like production: **about 1,500 tokens in and 250 out, with realistic spread**
3. State the targets: **p95 TTFT under 1 s, p95 time per token under 30 ms**, so a 250-token message completes in about 8 s
4. Send them at 2 requests a second. Then 4. Then 6. **Keep going until a target breaks**

vLLM and similar engines ship a benchmark tool for exactly this:

```bash
vllm bench serve \
  --model meta-llama/Llama-3.3-70B-Instruct \
  --dataset-name random \
  --random-input-len 1500 --random-output-len 250 \
  --request-rate 8 --num-prompts 2000
```

### Read the result

It comes out looking like this:

| Requests/s | p95 TTFT | p95 per token | Within targets? |
|---:|---:|---:|:---:|
| 4 | 340 ms | 19 ms | ✓ |
| 6 | 460 ms | 23 ms | ✓ |
| **8** | **720 ms** | **28 ms** | **✓ the limit** |
| 10 | 1,900 ms | 39 ms | ✗ |
| 12 | 7,400 ms | 61 ms | ✗ |

**One node serves 8 requests a second within our targets.** In tokens, that is 12,000 prefill and **2,000 decode tokens a second.** Notice how abruptly it falls apart between 8 and 10. Queues do that, and it is why you will leave margin.

### Now divide

```
peak demand            20 requests/s
one node, within SLO    8 requests/s

nodes needed           20 ÷ 8  =  2.5   →   3 nodes
```

**Three nodes to serve the peak.** (Spares come in the next step.)

### Price it

A reserved 8 × H100 node costs somewhere around **$20 to $30 an hour**, depending on provider and commitment. Take $25. A month has about 730 hours.

```
3 nodes × $25 × 730 hours  =  $54,750 a month
                              about ₹46 lakh
```

### Convert it to the unit everyone compares

Finance will ask for the monthly number. Engineering decisions are made on **cost per million tokens**, because that is what API price lists quote and what lets you compare options.

The most honest version divides the real bill by the tokens you actually produce:

```
requests per month     360,000 × 30           =  10.8 million
output tokens          10.8M × 250            =  2.7 billion

cost per 1M output tokens
  $54,750 ÷ 2,700                             =  $20
cost per request
  $54,750 ÷ 10.8M                             =  0.5 cents
```

### The number that decides everything

Now compare two figures. **At full load**, a node doing 2,000 decode tokens a second produces 7.2 million tokens an hour, for $25. That is **$3.50 per million.** We just computed **$20.**

The difference is **utilisation.** We bought enough for the peak, and the peak lasts an hour or two. Look at a day:

```
requests/s
  20 │                ╭──╮
     │             ╭──╯  ╰──╮          ← capacity bought: 24 req/s
  10 │         ╭───╯        ╰───╮
     │      ╭──╯                ╰──╮
   0 │──────╯                      ╰──────
     └──────────────────────────────────
      0     6     10   12    16    20   24  hour
```

**Averaged over 24 hours, the fleet is under 20% busy.** At night it is heating a room in Mumbai.

| Utilisation | Cost per 1M output tokens |
|---:|---:|
| 100%, unreachable | $3.50 |
| 60%, very good | $6 |
| 30% | $12 |
| **17%, our clinic assistant** | **$20** |
| 5%, an internal tool | $70 |

This table is the most important thing in the lesson. **The cost of self-hosted inference is dominated by how busy you keep the hardware**, and it is the number that naive estimates leave out.

### As a function

```python
from math import ceil

def fleet(peak_rps, node_rps, req_month, out_tokens,
          usd_hour=25):
    nodes = ceil(peak_rps / node_rps)
    bill  = nodes * usd_hour * 730
    mtok  = req_month * out_tokens / 1e6
    return {"nodes": nodes,
            "usd_month": bill,
            "usd_per_mtok": round(bill / mtok, 1)}

fleet(20, 8, req_month=10.8e6, out_tokens=250)
# {'nodes': 3, 'usd_month': 54750, 'usd_per_mtok': 20.3}
```

### Reading the diagram

Three boxes in a line: **demand**, **one 8×H100 node** and **fleet and cost.** Say what operation turns each into the next: a load test, and a division followed by a multiplication. Then answer: **if a better serving engine raised the node from 8 to 12 requests a second, what happens to the bill?**

### What an interviewer will push on

*"How do you estimate cost per million tokens for a self-hosted model?"* Load test one node with realistic traffic to find the highest throughput that still meets TTFT and TPOT targets, size the fleet for peak, price the node-hours and divide the monthly bill by the tokens actually served. I'd call out utilisation explicitly, since a fleet sized for peak and 20% busy costs about five times the full-load figure per token.

> **New words**
> - **Utilisation:** the share of paid-for capacity that is doing useful work.
> - **Cost per million tokens:** total serving cost divided by tokens served, in millions.
> - **Reserved capacity:** hardware committed for a long term in exchange for a lower hourly price.

### Check yourself

**1. One node handles 12 requests a second within the SLO and peak demand is 50. How many nodes, before spares?**
5.

**2. A node costs $25 an hour and produces 5 million output tokens in an average hour. What is the cost per million tokens?**
$5.

## 4
### Tuesday, 11:20 am

The fleet is live: three nodes, sized for 20 requests a second. On a Tuesday morning, in the middle of clinic hours, **a GPU on node 2 throws an ECC memory error.**

Recall that the model is split across all eight GPUs in a node. **So losing one GPU takes out the node.** Walk through the next ten minutes.

```
11:20:00   node 2 fails. capacity 24 → 16 req/s. demand: 19
11:20:30   queues begin to grow on nodes 1 and 3
11:22:00   p95 TTFT: 0.7 s → 9 s
11:24:00   clients time out and RETRY. demand: 19 → 27 req/s
11:26:00   nodes 1 and 3 are thrashing, preempting requests
11:30:00   effectively down, for all 3,000 clinics
```

**One failed GPU became a full outage in ten minutes.** Nothing exotic happened. The fleet had no room, so losing a third of it pushed the rest past the cliff in the load test, and retries finished the job.

This step is what you add so that 11:20 is a non-event.

### 1. A spare

The rule is the familiar **N + 1**: provision what you need at peak, **plus enough that the largest single unit can fail.**

```
needed at peak    3 nodes
+ spare           1 node
provisioned       4 nodes
```

With four, losing one leaves three, which is exactly peak capacity. **The same failure at 11:20 now causes nothing visible.**

It isn't free. A fourth node is **another $18,250 a month**, a third more. Say that in the same breath, and frame it as the decision it is:

> *"N+1 adds about $18k a month. Without it, a single GPU failure during clinic hours is an outage. For this product I'd pay it."*

For an internal tool, you wouldn't, and saying that is equally good.

### Why not autoscale?

It is the natural question from someone who has run web services. **For LLMs, scaling up is slow**:

```
obtain an 8×H100 node     minutes to hours, if available at all
pull a 140 GB model       5 – 15 minutes
load it into the GPUs     2 – 5 minutes
warm up                   1 – 2 minutes
                          ──────────────
ready to serve            10 – 25+ minutes
```

Against an incident that was complete in ten. **Autoscaling is useful for following the daily curve, on a schedule. It is not a response to failure**, and it can't replace a warm spare.

### 2. A router that understands load

With several nodes, something has to choose between them, and **round robin is a poor choice for LLM traffic.** One request can cost 100 times another, so equal counts can mean wildly unequal load.

Route on what the nodes report:

```python
def pick(nodes, request):
    healthy = [n for n in nodes if n.healthy]

    # prefer a node that already has this prompt prefix cached
    warm = [n for n in healthy
            if n.has_prefix(request.prefix_hash)
            and n.kv_usage < 0.75]
    pool = warm or healthy

    return min(pool, key=lambda n: (n.waiting, n.kv_usage))
```

Three ideas in ten lines: **skip unhealthy nodes, prefer a warm prefix cache and otherwise choose the shortest queue with the most free KV memory.**

### 3. Refuse work before you drown

Look back at 11:24. **The outage was completed by accepting requests that could not be served in time**, and by clients retrying them. So the gateway needs limits:

- **A cap on the queue.** Beyond it, return `429` with `Retry-After` immediately. A fast no is much better than a slow timeout
- **Deadlines.** If the client will give up at 15 s, don't start a request that has already waited 14
- **Cancellation.** When a client disconnects, stop generating
- **Client retries with backoff and jitter**, and a retry budget

### 4. Decide what degrades

Then decide, in advance, what the product does when capacity is short. For the clinic assistant:

| Traffic | Under pressure |
|---|---|
| Draft requested by a doctor, live | **Serve first** |
| Batch of appointment reminders for tomorrow | **Pause.** Run it tonight |
| "Improve this message" rewrite button | Route to the 8B model |
| Everything, if a second node fails | **Fall back to a hosted API**, if data rules allow it, or show *"Drafting is unavailable, write the message as usual"* |

The last cell is important. **The feature failing must not stop a clinic from messaging a patient.** An AI feature usually has a manual path, and designing for it is cheap.

### 5. Think about where

Briefly, since it is often the follow-up question:

- **Spread nodes across availability zones**, so a zone problem doesn't take all four
- **Check data residency.** Patient data may have to stay in India, which limits regions and fallback options
- **Check GPU availability in that region before you promise anything.** It is a real constraint, and it affects whether your spare can exist where you want it

### The fleet, drawn

```
                    ┌──────────────────────┐
   requests  ─────▶ │ router               │  queue cap, deadlines,
                    │                      │  429 when full
                    └─────────┬────────────┘
              ┌───────────┬───┴───────┬───────────┐
              ▼           ▼           ▼           ▼
          ┌───────┐   ┌───────┐   ┌───────┐   ┌───────┐
          │node 1 │   │node 2 │   │node 3 │   │ spare │
          │ zone a│   │ zone b│   │ zone c│   │ zone a│
          └───────┘   └───────┘   └───────┘   └───────┘
```

In practice the spare serves traffic too, so all four run at lower load and a failure shifts load onto nodes that are already warm.

### Reading the diagram

The fleet has appeared: a **router** in front of **node 1, node 2, node 3** and a **spare.** Replay the Tuesday incident against this picture. At 11:20 node 2 goes dark: **what does the router do, what happens to the queue and what does a doctor in Nashik notice?**

### What an interviewer will push on

*"What happens when a GPU fails in your serving fleet?"* With tensor parallelism it takes out that node's replica. I provision N+1 so the remaining nodes cover peak, health-check and route around the node by queue depth and KV usage and shed load with 429s and deadlines so retries don't cascade. Autoscaling won't help in time because a cold start takes 10 to 25 minutes.

> **New words**
> - **N + 1:** provisioning one more unit than peak demand requires, so a single failure is tolerated.
> - **Retry storm:** a surge of repeated requests from clients whose earlier requests timed out, which worsens the overload.
> - **Graceful degradation:** reducing or disabling less important functionality under stress while keeping the essential path working.

### Check yourself

**1. Peak needs 5 nodes and you run 5. One fails at peak. What is the load on each survivor, relative to before?**
125%. Each is now well past the capacity it was sized for, so latency will collapse without load shedding.

**2. Why is round robin a poor balancing policy for LLM requests?**
Requests differ by orders of magnitude in tokens, so equal request counts can leave one node saturated and another idle.

## 5
### The bill comes in

Four nodes, running all month: **$73,000.** Finance forwards it with a short message.

> *"Is there a version of this that costs less?"*

There nearly always is, and this last step is the list, **in the order you should try it**, with what each is worth for the clinic assistant. It ends with the question that should perhaps have come first.

### Lever 1: stop recomputing the same tokens

Look at the 1,500 input tokens. **About 900 of them are identical on every request**: instructions, tone rules and message templates. Turn on prefix caching, make sure that part comes first in the prompt and prefill work falls by more than half.

```
effort   an afternoon
effect   node capacity 8 → 10 req/s
fleet    3+1  →  2+1 nodes
saving   $18,250 a month
```

### Lever 2: fewer bits

Serve the model in **FP8.** Weights and reads halve and decode gets faster. Gate it on an eval of real drafts, checking medication names and doses in particular.

```
effort   a week, mostly evaluation
effect   node capacity 10 → 14 req/s
```

### Lever 3: a smaller model for the easy part

Look at what is being drafted. **60% of messages are appointment reminders and confirmations.** Those don't need 70 billion parameters. Fine-tune or prompt an 8B model for them, which fits on a single GPU, and keep the 70B for clinical follow-ups.

```
effort   a month, including evals and a router
effect   60% of traffic leaves the expensive nodes
```

This is usually the largest single lever, and it is a product insight more than an infrastructure one.

### Lever 4: move work off the peak

The fleet is sized for 11 am and idle at 2 am. **Some of the traffic has no reason to run at 11 am.** Tomorrow's reminders can be drafted tonight, on capacity that is already paid for.

```
effort   a queue and a scheduler
effect   lowers the peak, which is what sets the node count
```

### Lever 5: buy the same thing for less

Once the baseline is stable, **commit to it.** One-year reserved pricing is often 30 to 40% below on-demand. Keep the variable part on demand, and use spot instances only for the batch work, since they can be taken away.

### Add them up

| After | Nodes, incl. spare | Per month |
|---|---:|---:|
| Today | 4 | $73,000 |
| + prefix caching | 3 | $55,000 |
| + FP8 | 3, with real headroom | $55,000 |
| + 8B model for reminders, batch at night | **2** + 2 small GPUs | **$41,000** |
| + one-year reservation | 2 + 2 small | **~$27,000** |

**From $73,000 to about $27,000, with no change the doctors would notice.** Note the second row of savings that isn't there: FP8 alone didn't remove a node, because nodes come in whole units. **Capacity is bought in steps**, which is worth remembering when projecting savings.

### And now the question

All of the above assumed self-hosting. **What would the same feature cost on a hosted API?** It takes one minute:

```
10.8M requests × 1,500 input tokens   =  16.2B tokens
10.8M requests ×   250 output tokens  =   2.7B tokens

a comparable hosted open model, roughly
  input   16.2B × $0.60 / 1M  =  $ 9,700
  output   2.7B × $0.80 / 1M  =  $ 2,200
                                 ───────
  per month                      $11,900
```

**Less than half of the optimised self-hosted figure, with no fleet to run.** Providers serve thousands of customers on shared hardware, so their utilisation is far higher than 17%, and that is most of the gap.

### When each is right

| | **Hosted API** | **Self-hosted** |
|---|---|---|
| Cost at low or spiky volume | **Much lower** | High: you pay for idle GPUs |
| Cost at large, steady volume | Higher | **Lower**, if utilisation is high |
| Data must stay on your premises | Often not possible | **Required** |
| A fine-tuned or custom model | Sometimes | **Full control** |
| Team needed | Almost none | **People on call for GPUs.** Easily $25k a month by itself |
| Time to launch | Days | Months |

For the clinic company, the decision turns on one question: **can patient data go to the provider under their agreements and the law?** If yes, use the API. If no, self-host, and now you know what it costs.

### The break-even, as a formula

```python
def cheaper_to_self_host(api_usd_month, fleet_usd_month,
                         team_usd_month):
    return fleet_usd_month + team_usd_month < api_usd_month

cheaper_to_self_host(11_900, 27_000, 25_000)    # False
cheaper_to_self_host(240_000, 110_000, 40_000)  # True
```

The second call is the same company at twenty times the volume, where the fleet is busy all day. **There is a crossover, and it is usually further out than engineers expect.** The line people leave out is the third argument.

The callout says it in a sentence: **compare with an API price at your real utilisation. Idle GPUs are the hidden cost.**

### The whole answer, in one minute

> "I size from demand in tokens: peak requests per second, input and output lengths and concurrency. Then I check memory, weights plus KV cache for that concurrency with headroom, on one node. I load test a node for the throughput that still meets TTFT and TPOT targets, divide peak by that and add a spare, with load shedding in front. To cut cost: prefix caching, FP8 behind an eval, a smaller model for easy traffic, off-peak batching and reserved pricing. And I compare the result with a hosted API at our real utilisation, including the team to run it."

### Reading the diagram

The complete picture: **demand**, **one node**, **fleet and cost**, and the **router** with **three nodes and a spare.** Present it in ninety seconds as if to the head of engineering who asked the original question, with a number at every box. **End on the monthly figure and the one assumption it is most sensitive to.**

### What an interviewer will push on

*"Should we self-host our LLM or use an API?"* I'd compare monthly cost at our actual traffic: API price times tokens, against a fleet sized for peak plus a spare plus the engineers to run it, at realistic utilisation. APIs usually win at low or spiky volume. Self-hosting wins with large steady volume, strict data residency or a need for custom models. I'd also keep the interface provider-neutral so the decision can change.

> **New words**
> - **Spot instance:** spare cloud capacity at a large discount that the provider can reclaim at short notice.
> - **Break-even:** the volume at which two options cost the same.

### Check yourself

**1. An internal tool makes 3,000 LLM requests a day. A colleague proposes renting an 8×H100 node for it. What do you say?**
The node would be almost entirely idle, at roughly $18,000 a month, for traffic an API would serve for a very small fraction of that. Use an API unless data rules forbid it.

**2. An optimisation raises per-node capacity by 20%, and peak needs 2.4 nodes today. Does the fleet shrink?**
Yes: 2.4 nodes becomes 2.0, so three nodes before the spare become two. If it had needed 2.8, it would become 2.33 and still need three.

**3. Name the cost most often left out of a self-hosting estimate besides idle time.**
The people: engineers to run, upgrade and be on call for the serving stack.
