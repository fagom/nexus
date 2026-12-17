## 1
### The GPU that was full and idle

Here is an incident that confuses teams the first time. They deploy a 70B model on a node with eight GPUs. They load test it. At around 60 concurrent conversations, **new requests start queueing**, and latency climbs into seconds.

Someone opens the dashboard expecting to see the GPUs maxed out. **Compute utilisation reads 35%.** The expensive processors are two thirds idle, and the system is refusing work.

The resource that ran out was **memory.** Specifically, memory for the KV cache. This lesson is about that, because in LLM serving it is very often the thing that decides how many users a machine can take.

### What is in GPU memory

A node with eight 80 GB GPUs has **640 GB.** Lay out what has to live in it while it serves:

```
640 GB
├──────────────────────────────────────────────────────┤
│ weights, 70B in 16-bit                     140 GB    │
├──────────────────────────────────────────────────────┤
│ activations, engine buffers, headroom     ~ 60 GB    │
├──────────────────────────────────────────────────────┤
│                                                      │
│ KV CACHE                                  ~440 GB    │
│ whatever is left                                     │
│                                                      │
└──────────────────────────────────────────────────────┘
```

Two different kinds of tenant share this space, and the difference matters:

- **The weights are fixed.** 140 GB, whether you serve one user or five hundred. They are loaded once at startup and shared by every request
- **The KV cache is per request.** Every conversation in flight needs its own, and each one grows as it goes

So the weights are the rent, and **the cache is what you have left to run the business with.**

### A thirty-second refresher

In case you arrive here first. When a model generates a token, that token attends to every earlier token, which requires their **keys and values**: two vectors per token, per layer. They never change once computed, so they are kept in GPU memory and reused. **That store is the KV cache.** Without it, every new token would mean reprocessing the whole conversation.

### Think of a restaurant

The kitchen has a fixed cost and can cook very fast. **The number of customers you can serve at once is set by the number of tables.** A customer who orders one coffee and sits for two hours occupies a table for two hours.

In this picture, the kitchen is the GPU's compute and **the tables are KV cache memory.** A user with a long conversation is a large party that takes four tables. The dashboard in the incident above was showing an idle kitchen and a full dining room.

### Concurrency is a division

This gives you the basic capacity estimate, and it is one line:

```
concurrent requests  =  KV memory available ÷ KV per request
```

With 440 GB and about 0.33 MB per token, which we'll derive in the next step:

| Typical request | KV per request | **Fit at once** |
|---|---:|---:|
| Short chat, 2,000 tokens | 0.66 GB | **~660** |
| Support chat with history, 8,000 | 2.6 GB | **~170** |
| Document Q&A, 32,000 | 10.5 GB | **~42** |
| Contract review, 128,000 | 42 GB | **~10** |

**The same hardware serves 660 users or 10.** Nothing changed except how long the conversations are.

That explains the incident. The team had sized the deployment using short test prompts. **Real users arrived with 20,000-token conversations**, and 440 GB divided by 6.6 GB is about 65.

### Why it matters for cost

Recall that decode is memory-bandwidth-bound: each step reads all the weights, and that read is shared by everyone in the batch. **So the batch size sets the cost per token.** And the KV cache sets the maximum batch size. Put those together and you get a chain worth being able to say aloud:

```
longer contexts
   └──▶ more KV memory per request
          └──▶ fewer requests fit
                 └──▶ smaller batches
                        └──▶ fewer tokens per weight read
                               └──▶ higher cost per token
```

So **saving KV memory is not housekeeping. It is a direct reduction in the price of the product.** The rest of the lesson is four ways to do it.

### What to watch

If you operate one of these, the incident above is prevented by one graph. Most inference engines export it:

```
kv_cache_usage_percent     alert at 85%
requests_waiting           alert when > 0 for 5 min
requests_preempted         alert on any sustained rate
```

**GPU utilisation alone will tell you everything is fine while users queue.** Autoscale on cache usage or queue depth.

### Reading the diagram

One box: **GPU node memory, 640 GB.** Draw the three bands inside it from memory, with a number in each. Then answer: if the company switched to an 8B model, whose weights are 16 GB, which band grows, and what does that do to the number of users?

### What an interviewer will push on

*"Our GPUs show 35% utilisation but requests are queueing. What's going on?"* Very likely the KV cache is full. Concurrency in LLM serving is often bounded by KV memory, which scales with context length times requests, while compute sits underused. I'd check cache usage, context length distribution and preemptions, then consider paging, prefix caching, KV quantisation, context limits or more nodes.

> **New words**
> - **KV cache:** per-request GPU memory holding the keys and values of all tokens processed so far.
> - **Concurrency:** the number of requests being served at the same moment.
> - **Utilisation:** the share of a processor's capacity in use, which for GPUs usually refers to compute.

### Check yourself

**1. A node has 300 GB free for KV cache and requests average 3 GB. How many can it serve at once?**
About 100.

**2. Average conversation length doubles after you add a "continue previous chat" feature. What happens to capacity?**
It roughly halves, since each request needs twice the cache.

## 2
### Where 0.33 MB comes from

*"About a third of a megabyte per token"* has been stated as a fact. **You should be able to derive it**, because interviewers ask, and because with the derivation you can size any model.

### Build it up one factor at a time

Start with one token, in one layer, in one attention head.

**Step 1.** For that token and head, we store a key vector. A head's vectors have **128 numbers.**

```
128 numbers
```

**Step 2.** We also store a value vector, the same size.

```
× 2  (key and value)   =  256 numbers
```

**Step 3.** A layer has several heads that each need their own keys and values. A Llama-70B-class model has **8 KV heads.**

```
× 8 heads              =  2,048 numbers
```

**Step 4.** Every layer does its own attention, so every layer has its own cache. This model has **80 layers.**

```
× 80 layers            =  163,840 numbers
```

**Step 5.** Each number is stored in 16 bits, which is **2 bytes.**

```
× 2 bytes              =  327,680 bytes  ≈  0.33 MB
```

That is it. **One token of this model's context occupies 320 KiB, or about 0.33 MB.**

### The formula

Collected into one line:

```
KV bytes per token = 2 × layers × kv_heads × head_dim × bytes
                     │     │         │          │         │
                  K and V  80        8         128        2
```

And as a function you could write on a whiteboard:

```python
def kv_per_token(layers, kv_heads, head_dim, bytes_=2):
    return 2 * layers * kv_heads * head_dim * bytes_

def kv_gb(tokens, batch, **model):
    return tokens * batch * kv_per_token(**model) / 1e9

llama70 = dict(layers=80, kv_heads=8, head_dim=128)

kv_per_token(**llama70)               # 327680
kv_gb(8_000, 1, **llama70)            # 2.6
kv_gb(8_000, 100, **llama70)          # 262
```

### Every factor is a lever

Read the formula as a list of things that could be made smaller, **because each factor corresponds to a real technique**:

| Factor | To shrink it | Technique |
|---|---|---|
| `tokens` | Keep fewer of them | Shorter contexts, sliding-window attention |
| `batch` × `tokens` | Don't store the same tokens twice | **Prefix caching**, step 4 |
| `kv_heads` | Share heads | **Grouped-query attention**, step 5 |
| `bytes` | Store coarser numbers | **8-bit KV cache**, step 5 |
| `layers` | Share across layers | Cross-layer KV sharing, in some newer models |
| Compress the vectors themselves | Store a smaller latent | Multi-head latent attention, in DeepSeek's models |

If you remember the formula, you can reconstruct this table in an interview without having memorised it.

### What is not in the formula

Look for the number **70 billion.** It isn't there.

**KV cache size doesn't depend on the parameter count directly.** It depends on layers, KV heads and head size. Two models with similar parameter counts can have caches that differ by 8×, and that changes their serving cost considerably. When comparing models to deploy, **look up these three numbers in the model's config file**:

```json
{
  "num_hidden_layers": 80,
  "num_key_value_heads": 8,
  "head_dim": 128
}
```

### Compare a few

| Model shape | Layers | KV heads | Per token | 32k request |
|---|---:|---:|---:|---:|
| 8B class, GQA | 32 | 8 | 0.13 MB | 4.3 GB |
| **70B class, GQA** | **80** | **8** | **0.33 MB** | **10.7 GB** |
| 70B, if it had no GQA | 80 | 64 | 2.6 MB | **86 GB** |

The last row is a counterfactual and it is instructive. **Without one architectural decision, a single 32k request would not fit on an 80 GB GPU.**

### A sense of proportion

It helps to compare the cache with the text it represents. A 32,000-token document is about **130 KB of text.** Its KV cache on a 70B model is about **10.7 GB.**

**The cache is roughly 80,000 times larger than the text.** That is why you can't casually keep every user's conversation cached forever, and why eviction policies exist.

### A worked sizing

This is the form the question takes in a design interview. *"We expect 500 concurrent users with 6,000 tokens of context each on a 70B model. How many nodes?"*

```
per request   6,000 × 0.33 MB              ≈  2 GB
all users     500 × 2 GB                   ≈  1,000 GB of KV
per node      640 - 140 weights - 60 other =  440 GB for KV
nodes         1,000 ÷ 440                  ≈  2.3  → 3 nodes
with a spare                                  4 nodes
```

Then add the caveat that marks experience: *"That's the memory bound. I'd still load test for TTFT and tokens per second at that concurrency."*

### Reading the diagram

A line has been added beside the node: **2×80×8×128×2 B = 320 KB/token.** Point at each of the five numbers and say what it is, without looking back. Then change the 8 to a 64 and say what the answer becomes.

### What an interviewer will push on

*"How much memory does the KV cache need for a given model and context?"* Two, for keys and values, times layers, times KV heads, times head dimension, times bytes per element, per token. For a 70B model with 80 layers, 8 KV heads of dimension 128 in FP16 that's about 0.33 MB per token, so a 32k request needs about 10 GB. Multiply by concurrent requests.

> **New words**
> - **KV head:** a set of key and value projections. With grouped-query attention there are fewer KV heads than query heads.
> - **Head dimension:** the length of each head's key and value vectors, commonly 128.

### Check yourself

**1. A model has 32 layers, 8 KV heads and head dimension 128, in FP16. What is its KV size per token?**
2 × 32 × 8 × 128 × 2 = 131,072 bytes, about 0.13 MB.

**2. Two candidate models are both around 30B parameters. One has 8 KV heads and the other 32, otherwise similar. Which is cheaper to serve with long contexts?**
The one with 8. Its cache is a quarter the size, so about four times as many requests fit.

## 3
### You don't know how long the guests will stay

The arithmetic says a request needs 0.33 MB per token. Now you are writing the inference server, a request has just arrived with a 500-token prompt and you must allocate memory for its cache. **How much do you allocate?**

You know it needs 500 tokens' worth now. **You have no idea how long the answer will be.** It might be *"Yes."* It might be 7,000 tokens of code. The model will decide, as it goes.

### The obvious answer

The model allows up to 8,192 tokens. To be safe, **reserve a contiguous block for 8,192 tokens.**

```
8,192 × 0.33 MB = 2.7 GB reserved, per request
```

This is what early serving systems did. Now see what happens when real requests arrive:

```
reserved                                     actually used
┌──────────────────────────────────────┐
│██                                    │  Asha: "Yes."        520 tokens   6%
└──────────────────────────────────────┘
┌──────────────────────────────────────┐
│█████                                 │  Ravi: a paragraph  1,100 tokens 13%
└──────────────────────────────────────┘
┌──────────────────────────────────────┐
│███████████████████                   │  Meena: some code   4,000 tokens 49%
└──────────────────────────────────────┘
┌──────────────────────────────────────┐
│███                                   │  John: a list         700 tokens  9%
└──────────────────────────────────────┘

reserved: 10.8 GB        used: 2.1 GB        81% wasted
```

**Four fifths of the most constrained resource in the system is reserved and empty.** The next user is told to wait, while gigabytes sit idle. The paper that fixed this measured existing systems using **only 20 to 40% of their KV memory** for actual tokens.

### You have seen this problem before

If you have taken an operating systems course, this should feel very familiar. **Programs don't know how much memory they will need, and allocating each one a large contiguous block wastes RAM through fragmentation.**

Operating systems solved it decades ago with **paging**: divide memory into small fixed-size pages, give a program pages as it needs them and keep a **page table** that maps its contiguous view onto scattered physical pages.

### PagedAttention

In 2023, the team behind **vLLM** applied exactly that to the KV cache, and called it **PagedAttention.**

- Cut KV memory into **blocks** that each hold a small number of tokens, commonly **16**
- A request gets blocks **as it grows**, one at a time
- A **block table** per request records which physical blocks hold its tokens
- When the request finishes, its blocks go back to the free list

```
physical GPU memory, in blocks of 16 tokens

 ┌────┬────┬────┬────┬────┬────┬────┬────┐
 │ A0 │ R0 │ A1 │ M0 │ R1 │ M1 │free│ M2 │
 └────┴────┴────┴────┴────┴────┴────┴────┘
   0    1    2    3    4    5    6    7

 block tables
   Asha   [0, 2]          her tokens 0–31 live in blocks 0 and 2
   Ravi   [1, 4]
   Meena  [3, 5, 7]       next block she needs will be 6
```

Asha's cache is in blocks 0 and 2, which aren't adjacent. **It doesn't matter.** The attention kernel looks up the table and reads from wherever they are.

### The allocator, in miniature

The logic is small enough to read:

```python
BLOCK = 16

class KVPool:
    def __init__(self, n_blocks):
        self.free = list(range(n_blocks))
        self.tables = {}          # request -> [block ids]
        self.length = {}          # request -> tokens stored

    def append(self, req):
        n = self.length.get(req, 0)
        if n % BLOCK == 0:                 # need a new block
            if not self.free:
                raise OutOfBlocks
            self.tables.setdefault(req, []).append(
                self.free.pop())
        self.length[req] = n + 1

    def release(self, req):
        self.free += self.tables.pop(req, [])
        self.length.pop(req, None)
```

### What it buys

The waste drops from *most of it* to *the unused tail of each request's last block*: **at most 15 tokens, about 5 MB.**

| | **Contiguous reservation** | **Paged** |
|---|---:|---:|
| Memory for Asha, 520 tokens | 2.7 GB | **0.17 GB** |
| Typical waste | 60 – 80% | **Under 4%** |
| Requests that fit in 440 GB, mixed traffic | ~160 | **~600** |
| Throughput reported in the paper | Baseline | **2 – 4× higher** |

No change to the model, no loss in quality. **Two to four times the capacity from a memory allocator.** It is now standard in vLLM, TensorRT-LLM, SGLang and others.

### The new problem it creates

Paging allocates lazily, which means **you can admit more requests than could all finish.** Suppose 600 requests are running and several of them decide to write very long answers. A request asks for its next block and **the free list is empty.**

The scheduler has to pick a victim and **preempt** it. Two ways to do that:

- **Recompute**: throw away its blocks and, later, run prefill again on its prompt plus what it had generated. Costs compute
- **Swap**: copy its blocks to CPU memory and bring them back later. Costs transfer time

Either way, **that user sees their response freeze for a moment.** So production engines keep a margin, stop admitting new requests above a threshold such as 90% usage and expose the preemption count as a metric. A rising preemption rate means you are over-committed.

### This is the interview connection

It is worth noticing how much of this is classical systems design. **Fragmentation, paging, a free list, over-commitment, admission control and eviction.** If your background is backend infrastructure, you already know this material, and saying *"it's virtual memory for the KV cache"* is both correct and a very efficient way to explain it.

### Reading the diagram

Two requests, **request A** and **request B**, each with an arrow into the node's memory. Both grow while they run. Narrate what the allocator does when A produces its 17th token beyond a block boundary, and what the scheduler does if the free list is empty at that moment. The callout under the diagram, **allocate in small pages**, is the one-line summary.

### What an interviewer will push on

*"How does PagedAttention improve LLM serving throughput?"* Output lengths are unknown, so naive engines reserve contiguous KV memory for the maximum length and waste most of it. PagedAttention allocates the cache in small fixed-size blocks on demand and maps them with a per-request block table, like virtual memory. That brings waste to a few percent, so far more requests fit in a batch. The trade-off is that the scheduler must handle running out, by preempting.

> **New words**
> - **PagedAttention:** storing the KV cache in non-contiguous fixed-size blocks allocated on demand.
> - **Fragmentation:** memory that is reserved or free but unusable because of how allocations are laid out.
> - **Preemption:** pausing a running request and reclaiming its memory so others can continue.

### Check yourself

**1. With 16-token blocks, how many blocks does a request with 1,000 tokens hold, and how many token slots are unused?**
63 blocks, with 8 slots unused.

**2. After raising the maximum concurrent requests, users report answers freezing mid-sentence for a second. What might be happening?**
The KV pool is running out and requests are being preempted and resumed. Check the preemption rate and lower the admission limit.

## 4
### The same 3,000 tokens, ten thousand times

Look at what a support bot for a travel company actually sends to the model. Two requests, a second apart:

```
request A                              request B
─────────────────────────────          ─────────────────────────────
You are the support assistant          You are the support assistant
for Yatra Plus. Cancellation           for Yatra Plus. Cancellation
rules: ... refund slabs: ...           rules: ... refund slabs: ...
tone: ... tools: ...                   tone: ... tools: ...
      [ 3,000 tokens ]                       [ 3,000 tokens ]
                                       
User: Can I cancel my Goa trip?        User: Where is my e-ticket?
      [ 12 tokens ]                          [ 8 tokens ]
```

**99.6% of each request is identical to the other.** And a naive server will compute the keys and values for those 3,000 tokens twice, and store them twice. At 10,000 conversations an hour, it will do both 10,000 times.

### Why they are identical

It is worth being sure of this. The key and value of a token depend on **that token and everything before it**, and on nothing after it. So if two requests begin with the same 3,000 tokens, **the KV cache for those 3,000 tokens is the same, bit for bit**, whatever the users go on to ask.

Which means it can be computed once and shared. This is **prefix caching.**

### How it works

The paged memory from the previous step makes it almost easy. Since the cache is already in blocks, **give each block an identity based on its contents.**

```python
def block_key(parent_key, tokens):
    return hash((parent_key, tuple(tokens)))

def match_prefix(tokens, index, size=16):
    key, hits = None, []
    for i in range(0, len(tokens) - size + 1, size):
        key = block_key(key, tokens[i : i + size])
        if key not in index:
            break                  # first miss ends it
        hits.append(index[key])
    return hits
```

Note the `parent_key`. **Each block's hash includes the hash of the block before it**, because the same 16 words mean different keys and values if different text precedes them. When a request arrives, the server walks its blocks and reuses every one it has, up to the first that differs.

```
                  shared, computed once
              ┌────┬────┬────┬ ... ┬────┐
system prompt │ B0 │ B1 │ B2 │     │B187│   3,000 tokens
              └────┴────┴────┴ ... ┴────┘
                          │
              ┌───────────┴────────────┐
              ▼                        ▼
         ┌─────────┐              ┌─────────┐
         │ Goa     │  request A   │ e-ticket│  request B
         │ cancel? │  private     │ where?  │  private
         └─────────┘              └─────────┘
```

A reference count on each block says how many requests are using it, so it isn't freed under anybody.

### What it saves

Two things at once, which is unusual:

| | **Without** | **With** |
|---|---:|---:|
| Prefill work per request | 3,012 tokens | **12 tokens** |
| Time to first token | ~450 ms | **~120 ms** |
| KV memory, 100 concurrent requests | 100 GB | **~1.5 GB** |
| Price on a hosted API, per cached token | Full | **Often about a tenth** |

**Faster, smaller and cheaper, with identical output.** For applications with a large fixed prompt, it is usually the highest-value optimisation available, and it needs no ML work at all.

### It helps in more places than system prompts

Anywhere requests share a beginning:

- **Multi-turn chat.** Turn 10 begins with turns 1 to 9, which were computed a minute ago
- **Agents.** Every step of an agent loop resends the whole history plus one new tool result. Over 40 steps, prefix caching is the difference between viable and not
- **Many questions about one document.** A lawyer asks twelve questions about the same lease
- **Few-shot prompts.** The same eight examples precede every classification

### The rule that decides whether it works

The callout on the next step says it and it belongs here too: **matching is on an exact prefix.** It stops at the first block that differs. So the order in which you assemble a prompt decides everything.

```python
# 0% hit rate: the second line is different for every user
prompt = f"""You are the Yatra Plus assistant.
Customer: {user.name}, id {user.id}. Time: {now}.
{RULES}                 # 3,000 tokens, never reached
{question}"""

# ~99% hit rate: same content, different order
prompt = f"""You are the Yatra Plus assistant.
{RULES}
Customer: {user.name}, id {user.id}. Time: {now}.
{question}"""
```

Those two prompts contain the same information. **One costs several times as much as the other.** The usual culprits, when a hit rate is mysteriously low:

- A **timestamp** or request id near the top
- A **user's name** in the greeting
- **Tool definitions serialised in a different order** each time, from an unordered map
- **A/B test text** injected early

### The routing wrinkle

For the infrastructure-minded, there is a second-order problem. **The cache lives on a particular node.** With ten nodes behind a round-robin load balancer, request B may land on a node that has never seen request A's prefix.

So LLM gateways do **cache-aware routing**: hash the prefix, or the conversation id, and prefer the node that has it, falling back when that node is overloaded. It is consistent hashing with a load cap, which you may recognise from the caching lessons in system design.

### A privacy note

One thing to mention if the system is multi-tenant. **A cache hit is observably faster than a miss.** In principle, a timing difference can reveal that someone else recently sent the same text. Providers scope prompt caches to an organisation for this reason, and if you build your own shared serving layer, **scope cache keys by tenant.**

### Reading the diagram

A new box: **shared system prompt, KV computed once**, with an edge labelled **shared blocks**, and both requests now marked **prefix hit.** Read the change line, **+ prefix caching.** Say which part of each request's memory is shared and which is private, and what would happen to both arrows if someone put the current time on the first line of the prompt.

### What an interviewer will push on

*"How would you cut cost for a chatbot with a 4,000-token system prompt and millions of requests?"* Prefix caching. Keep the system prompt and tool definitions byte-identical and first, put per-user content after them and route requests to nodes that already hold the prefix. That removes most of the prefill compute and shares the KV memory. I'd monitor cache hit rate as a first-class metric and scope caches per tenant.

> **New words**
> - **Prefix caching:** reusing KV cache blocks for requests that begin with identical tokens.
> - **Cache hit rate:** the share of prompt tokens served from the cache.
> - **Cache-aware routing:** sending a request to a node likely to already hold its prefix.

### Check yourself

**1. Two prompts share their first 2,000 tokens, differ at token 2,001 and share the last 5,000. How much can be reused?**
Only the first 2,000 or so, rounded down to a block. After the first difference, the keys and values are different even for identical text.

**2. A deploy changed nothing but the logging, and cache hit rate fell from 90% to 0%. Give a plausible cause.**
Something variable, such as a trace id or timestamp, is now being included near the start of the prompt.

## 5
### Making each token's cache smaller

Paging removed the waste. Prefix caching removed the duplication. **What remains is the cache that is genuinely needed, and the last family of techniques makes that itself smaller.** Three of them are worth knowing.

### 1. Grouped-query attention: share the heads

Recall multi-head attention. A layer might have **64 heads**, each with its own query, key and value. So each token stores 64 keys and 64 values per layer.

Someone asked a good question: **do the 64 heads really each need their own keys and values?** Perhaps they can ask different questions of the same notes.

```
MULTI-HEAD (MHA)          64 query heads, 64 KV heads
  Q  Q  Q  Q  Q  Q  Q  Q
  │  │  │  │  │  │  │  │
  KV KV KV KV KV KV KV KV        cache: 64 units

GROUPED-QUERY (GQA)       64 query heads, 8 KV heads
  Q  Q  Q  Q  Q  Q  Q  Q
  └──┴──┴──┘  └──┴──┴──┘
      KV          KV             cache:  8 units

MULTI-QUERY (MQA)         64 query heads, 1 KV head
  Q  Q  Q  Q  Q  Q  Q  Q
  └──┴──┴──┴──┴──┴──┴──┘
             KV                  cache:  1 unit
```

It's like eight students sharing one textbook. Each still has their own questions.

| | KV heads | Per token, 80 layers | Quality |
|---|---:|---:|---|
| Multi-head | 64 | 2.6 MB | Reference |
| **Grouped-query** | **8** | **0.33 MB** | **Very close to it** |
| Multi-query | 1 | 0.04 MB | A noticeable drop |

**GQA gives an 8× smaller cache for very little loss**, and it is used by Llama, Mistral and most current open models. One important detail: **it is an architectural choice made at training time.** You don't switch it on in production. You choose a model that has it.

### 2. A quantised cache: store coarser numbers

This one you *can* switch on. The formula ends in `× bytes`, and nothing requires it to be 2. **Store each cached number in 8 bits and the cache halves.**

The idea, on eight numbers:

```python
import numpy as np

k = np.array([0.12, -0.83, 0.47, 1.21,
              -0.05, 0.66, -1.10, 0.31])

scale = np.abs(k).max() / 127          # 0.0095
q     = np.round(k / scale).astype(np.int8)
# [ 13, -87,  49, 127,  -5,  69, -115,  33]   1 byte each

back  = q * scale
np.abs(back - k).max()                 # 0.004
```

Store the small integers and one scale factor, and multiply back when reading. **The values come back within about half a percent.** In vLLM it is a startup flag:

```bash
vllm serve my-model --kv-cache-dtype fp8
```

| Cache precision | Per token, 70B | Quality |
|---|---:|---|
| 16-bit | 0.33 MB | Reference |
| **8-bit** | **0.16 MB** | **Usually negligible loss** |
| 4-bit | 0.08 MB | Measurable, especially on long contexts. Evaluate carefully |

It helps speed as well as capacity, since **the cache is read on every decode step**, and half as many bytes are now read.

### 3. Offloading: move it somewhere cheaper

The third idea doesn't shrink the cache. **It moves it.** GPU memory is scarce and costly, while the same server has a terabyte or two of ordinary RAM and several of SSD.

Think about a user who asked something and has now gone to make tea. **Their 3 GB of cache is occupying GPU memory, doing nothing.** Discard it and their next message means a full prefill. Keep it and it blocks other users. So there is a third option: park it.

```
                  size      time to restore 3 GB
GPU memory       640 GB          0
CPU RAM            2 TB        ~ 0.06 s
local SSD         15 TB        ~ 0.5  s
recompute           —          ~ 1.5  s of GPU time
```

It is the familiar memory hierarchy, and the decision is the familiar one: **keep hot conversations on the GPU, warm ones in RAM and let cold ones go.** It pays off for long contexts, where recomputing is expensive, and for agents, which pause for seconds while a tool runs and then come back.

### And the blunt instrument

Before reaching for any of the three, there is a product lever: **limit how much context a request can have.** Cap history at 16,000 tokens, summarise older turns, retrieve five chunks and not twenty. Halving average context doubles capacity, and it is a config change.

### Putting the whole lesson together

Start with a naive deployment of a 70B model and apply the lesson in order. Concurrent 8,000-token requests on one node with 440 GB for cache:

| Step | Effective cache per request | **Requests at once** |
|---|---:|---:|
| No GQA, contiguous reservation | 21 GB | ~20 |
| + GQA | 2.6 GB | ~165 |
| + paging, so no over-reservation | 2.6 GB, fully used | ~165, and it holds under mixed traffic |
| + prefix caching, 3k of the 8k shared | 1.6 GB | ~270 |
| + 8-bit cache | **0.8 GB** | **~540** |

**Same hardware, same model size, from about 20 users to about 540.** (At that point compute and per-user speed will start to bind, so you'd load test.)

### The callout is the takeaway for application developers

If you never touch an inference server in your life, keep this one:

> **Put stable content first in the prompt so the prefix matches.**

It costs nothing, and it unlocks the single largest of these savings on any hosted API.

### The whole answer, in one minute

> "During generation every request keeps the keys and values of its tokens in GPU memory: 2 × layers × KV heads × head dim × bytes per token, about a third of a megabyte for a 70B model. After the weights, that memory is what limits concurrency, and concurrency sets cost per token. You manage it by allocating in pages on demand, sharing identical prefixes across requests, choosing models with grouped-query attention, quantising the cache to 8 bits and offloading idle conversations to CPU memory. I'd alert on cache usage and preemptions, because GPU utilisation won't warn you."

### Reading the diagram

The full picture: the node's memory, the **shared system prompt** computed once, two requests each with a **prefix hit** and the **320 KB/token** formula. Go factor by factor and technique by technique: **which part of this picture does GQA change, which does an 8-bit cache change and which does prefix caching change?**

### What an interviewer will push on

*"You need to double the concurrent users on an LLM deployment without buying GPUs. What do you try?"* Measure first. If KV memory binds: check paging is on, raise the prefix cache hit rate by fixing prompt ordering, enable an FP8 KV cache with a quality eval, cap or summarise long contexts and offload idle sessions. Longer term, pick a model with GQA or fewer layers. Then re-test TTFT and TPOT at the new concurrency.

> **New words**
> - **Grouped-query attention (GQA):** an attention variant in which groups of query heads share one key-value head.
> - **Multi-query attention (MQA):** the extreme case, with a single key-value head for all query heads.
> - **KV offloading:** moving cache blocks to CPU memory or disk and restoring them when needed.

### Check yourself

**1. A model has 32 query heads and 4 KV heads. By what factor is its cache smaller than with standard multi-head attention?**
8 times.

**2. An agent calls a slow tool that takes 40 seconds, holding 6 GB of KV cache the whole time. What would you consider?**
Offloading its cache to CPU memory while the tool runs and restoring it afterwards, so the GPU memory serves other requests.

**3. Why does an 8-bit KV cache improve decode speed as well as capacity?**
The cache is read on every decode step, and decode is memory-bandwidth-bound, so reading half the bytes takes less time.
