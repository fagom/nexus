## 1
### A game you can play right now

Fill in the blank.

> The train to Chennai was delayed by two hours because of heavy ____

You said *rain*, or perhaps *fog.* Now try these:

> The capital of Karnataka is ____
>
> `for i in range(len(items)): print(items[____`
>
> Asha had ₹500. She spent ₹180 on lunch, so she has ₹____
>
> The detective looked around the room and said, "The murderer is ____

Notice what each one demanded of you. The first needed **common sense.** The second needed **a fact.** The third needed **the syntax of Python.** The fourth needed **subtraction.** And the last needs you to have **followed an entire novel.**

It was the same task every time: **guess the next word.** This is the central idea of this lesson, and it is a slightly astonishing one. **A large language model is created by making a network play this game, trillions of times.** That stage is called **pretraining.**

### The objective, precisely

The training loop is the one you already know. For one sentence:

1. Take real text: *The capital of Karnataka is Bengaluru*
2. Show the model *The capital of Karnataka is*
3. It outputs a probability for every token in its vocabulary
4. **Look at the probability it gave to the token that really came next**
5. The loss is minus the logarithm of that probability
6. Backpropagate, and nudge every weight so that the right token becomes a little more likely

Put numbers on step 5:

```
the model said               loss = -ln(p)
──────────────────────────   ─────────────
" Bengaluru"  p = 0.90           0.11     barely anything to fix
" Bengaluru"  p = 0.20           1.61     some
" Bengaluru"  p = 0.001          6.91     a large correction
```

Confident and right costs almost nothing. **Confident in something else costs a lot.** This is **cross-entropy**, the same loss as the spam classifier, with 100,000 classes in place of two.

### In code

The whole objective is a few lines, and the only trick is a shift by one:

```python
import torch.nn.functional as F

def loss_fn(model, ids):
    inputs  = ids[:, :-1]    # all but the last token
    targets = ids[:, 1:]     # all but the first
    logits  = model(inputs)
    return F.cross_entropy(
        logits.reshape(-1, logits.size(-1)),
        targets.reshape(-1))
```

`targets` is the same text moved one place to the left. **At every position, the answer is simply the next token.** Because of the causal mask from the attention lesson, a 4,096-token document gives 4,096 predictions from one forward pass.

### Where are the labels?

Look for them in that code. **There aren't any.** Nobody sat down and annotated anything. The correct answer was already in the text.

This is called **self-supervised learning**, and it is the reason the approach scales. Compare:

| | Spam classifier | Pretraining |
|---|---|---|
| Label | A person marks each email | **The next token, already present** |
| Cost per example | Human time | **Nothing** |
| Examples available | Perhaps millions | **Trillions** |

If every training example needed a human, there would be no large language models. **The objective was chosen so that the internet is already a labelled dataset.**

### Why predicting words produces something that looks like thinking

This is the part people find hard to believe, and there is a good argument for it.

Early in training, the cheapest way to reduce the loss is to learn **which tokens are common.** Then **which pairs go together**: after *New* comes *Delhi* or *York.* Then **grammar**, since it rules out most continuations.

After that, the easy wins are gone. **The only way to keep reducing the loss is to model whatever produced the text.**

- To predict the next line of a Python file, **it helps to track what the variables contain**
- To predict the answer in a maths textbook, **it helps to do the maths**
- To predict the next reply in a support thread, **it helps to represent what the customer's problem is**
- To predict text in Tamil following text in English, **it helps to translate**

Nobody adds a translation module or an arithmetic module. **These abilities are useful for the one objective, so gradient descent builds them, to whatever extent it can.**

The same argument explains the failures. **The objective rewards text that is likely. It does not reward text that is true.** Where the model doesn't know a fact, a plausible-sounding invention still scores well. That is the root of hallucination, and it is visible from the first step.

### What comes out

At the end, you have a **base model.** It is worth being precise about what that is, because it is not a chatbot.

```
you write:   The recipe for masala chai begins with

it writes:   boiling one cup of water with crushed
             ginger and two cardamom pods...
```

It continues documents. Ask it a question and it may answer, or it may produce five more questions, because that is also a likely document. **Turning it into an assistant is a separate stage, called post-training, and it is the next lesson.**

### Reading the diagram

Three boxes, left to right. A piece of text, **"The cache hit rate was"**, goes into the **model**, which produces the **next token.** Invent three reasonable continuations and give each a probability. Then suppose the real document said *94%*, and say what happens to the weights if the model gave that token 0.001. The metrics for tokens, parameters, GPUs and days are all empty so far. **The rest of the lesson fills them in.**

### What an interviewer will push on

*"What is pretraining, and why does it need no labelled data?"* It trains a model to predict the next token over a very large text corpus, minimising cross-entropy. The target for each position is the token that follows it in the text, so the data labels itself. Doing this well requires picking up syntax, facts and many task patterns, and the result is a base model that continues text.

> **New words**
> - **Pretraining:** the first and largest training stage, on next-token prediction over a huge corpus.
> - **Self-supervised learning:** learning in which the targets are derived from the data itself.
> - **Cross-entropy:** a loss equal to minus the log of the probability assigned to the correct answer.
> - **Base model:** the model that results from pretraining, before it is tuned to follow instructions.

### Check yourself

**1. A model assigns probability 0.5 to the correct next token in one case and 0.01 in another. Which produces the larger weight update?**
The second. Its loss is about 4.6 against 0.69.

**2. Why is a base model likely to invent a citation that doesn't exist?**
It was trained to produce likely text, and a well-formed citation is likely in that context. Nothing in the objective checks that it is real.

## 2
### You are what you eat

A model learns to predict the text it is shown. So a question follows immediately, and it turns out to be one of the most important in the field: **which text?**

Suppose you take the lazy answer and download the web. There is a public archive called **Common Crawl** that will give you petabytes of it. Open a random page and here is the sort of thing you get:

```
Home | Login | Cart (0) | Best PRICES best prices buy
buy online CLICK HERE  We use cookies. Accept all.
© 2011  Terms  Privacy  1 2 3 4 Next »
Loading...  Loading...  Error 500
```

A model that learns to predict this learns to write this. **Most of the raw web is navigation menus, spam, duplicates and error pages.** So between the crawl and the model sits a pipeline, and the quality of that pipeline shows up directly in the quality of the model.

### Stage 1: extract the text

A web page is HTML. The article you want might be 10% of it, and the rest is headers, sidebars and cookie banners. The first job is to **pull out the main content.**

```
<html> <nav>...</nav> <aside>ads</aside>
  <article>
    How a monsoon forms over the Arabian Sea ...   ◀── keep
  </article>
<footer>...</footer> </html>
```

It sounds mundane. Do it badly and a noticeable share of your training data is the phrase *Accept all cookies.*

### Stage 2: filter for quality

Now throw away the pages that aren't worth learning from. Two kinds of filter are combined.

**Rules**, which are cheap:

```python
def looks_ok(doc):
    words = doc.split()
    if len(words) < 50:
        return False                 # too short
    if len(set(words)) / len(words) < 0.3:
        return False                 # keyword spam
    if doc.count("{") / len(doc) > 0.02:
        return False                 # leaked markup
    return True
```

**And a learned classifier**, which is smarter: a small model trained to answer *does this look like text from a textbook or a good article?* It scores every document, and low scores are dropped.

Filtering is aggressive. **It is normal to discard 80 to 90% or more of the raw text.**

### Stage 3: remove duplicates

The web repeats itself to a remarkable degree. One press release appears on 4,000 sites. A licence agreement appears on a million.

That matters for three reasons:

- **It wastes compute.** You pay to learn the same thing 4,000 times
- **It causes memorisation.** Text seen thousands of times gets learned verbatim, including things you'd rather a model couldn't recite
- **It leaks into evaluation.** If a benchmark's questions are in the training data, the model's score on it means nothing

Exact copies are easy to catch with a hash. **Near-copies**, the same article with a different header and date, need something cleverer. The standard technique is **MinHash**: compute a small fingerprint of each document such that similar documents get similar fingerprints, so near-duplicates can be found without comparing every pair of billions of documents.

### Stage 4: remove what you shouldn't have

Phone numbers, home addresses, Aadhaar numbers, API keys that someone pasted into a forum. Material that is illegal to hold. Benchmark test sets. **These are detected and stripped**, imperfectly, which is why *the model might have seen personal data* remains a real consideration in any privacy review.

### Stage 5: choose the mix

After all that, you have clean text. The last decision is **how much of each kind**, and it is a more powerful lever than it sounds.

| Source | Illustrative share | What it buys |
|---|---:|---|
| Filtered web text | 55% | Breadth: everyday language and facts |
| **Code** | 20% | Programming, **and it seems to help structured reasoning generally** |
| Maths and science papers | 10% | Technical reasoning |
| Books and reference works | 8% | Long, coherent writing |
| Other languages, as a deliberate slice | 7% | **Hindi, Tamil, Bengali and the rest don't appear by accident** |

Small, high-quality sources are often **repeated** for a few passes, while web text is seen once. And many teams change the mix towards the end of training, finishing on the best data, which is called **annealing.**

The practical reading of that table: **if a model is weak at Kannada, the first explanation to consider is that it saw very little Kannada.** No change to the architecture fixes that.

### How much is 15 trillion tokens?

The metric on this step is 15T. It is hard to have any intuition for it, so:

```
15 trillion tokens            ≈  11 trillion words
a novel                       ≈  100,000 words
                              →  110 million novels

a person reading 250 words a minute,
8 hours a day, every day      →  about 250,000 years
```

And on disk it is only about **60 TB** of text. It would fit on a shelf of hard drives.

### What the date on the data means

One last consequence, and it affects every product built on these models. **The crawl stops on some day.** After that the model learns nothing. That day is the **training cutoff.**

So a base model doesn't know last week's cricket score, this quarter's interest rate or anything in your company's wiki. **If a feature needs current or private facts, they have to be supplied at request time**, which is what retrieval and tools are for. It is worth saying this early in any design interview.

### Reading the diagram

Follow the arrows: **web crawl (petabytes)** goes into **quality filters**, then **dedupe + PII**, then into the **training mix of 15T tokens.** Notice the second input joining at the end, **code, books, papers**: curated sources skip the worst of the funnel because they start clean. For each box, name one thing that would go wrong with the finished model if the box were deleted.

### What an interviewer will push on

*"How would you build the dataset for pretraining a model?"* Extract main text from crawls, filter with heuristics and a quality classifier, deduplicate exactly and near-exactly with MinHash, remove PII, unsafe content and benchmark data and then set a deliberate mix across web, code, technical text and languages. I'd validate choices by training small models on candidate mixes and comparing evals.

> **New words**
> - **Corpus:** the body of text used for training.
> - **Deduplication:** removing exact and near-exact copies of documents.
> - **MinHash:** a fingerprinting technique for finding near-duplicate documents efficiently.
> - **Contamination:** evaluation data appearing in the training data, which inflates scores.
> - **Training cutoff:** the date after which no text was included in training.

### Check yourself

**1. A new model scores unusually well on a famous public benchmark and poorly on your own similar questions. Name a likely cause.**
Contamination: the benchmark's questions were probably in its training data.

**2. Why deduplicate if more data is generally better?**
Copies add little new information, waste compute and cause verbatim memorisation. More distinct data is what helps.

## 3
### It doesn't fit

You have the data. Now you want to train a 70-billion-parameter model on it, and you have access to an excellent GPU with 80 GB of memory. Add up what has to be in that memory.

```
for every parameter, during training

weights            2 bytes
gradient           2 bytes
optimiser state   12 bytes   (Adam: two running averages
                              plus a full-precision copy)
                  ────────
                  16 bytes

70 billion × 16 bytes  =  1,120 GB
```

**Over a terabyte, against 80 GB.** And that is before the activations saved for the backward pass. You need at least 14 GPUs just to *hold* the training state.

There is also the matter of time. Even if it fitted, **one GPU would need roughly 500 years.** So the work has to be spread over thousands of machines, for two different reasons: **memory** and **speed.** There are three basic ways to split it, and an analogy makes all three obvious.

### A restaurant with too much to do

A kitchen has to produce an enormous banquet. The head chef has three options:

1. **Hire more identical kitchens**, each cooking the full menu for different tables
2. **Set up an assembly line**: one station does the starters, the next the mains, the next dessert
3. **Put several cooks on the same pan**: a dish so big that four people stir one vessel together

Those are the three kinds of parallelism.

### 1. Data parallelism: more kitchens

**Every group of GPUs has a full copy of the model and works on different text.**

```
              batch of 4,000 documents
                 │              │
          2,000 docs        2,000 docs
                 ▼              ▼
          ┌──────────┐   ┌──────────┐
          │  copy 1  │   │  copy 2  │     same weights
          └────┬─────┘   └────┬─────┘
          gradient 1     gradient 2
                 └──────┬───────┘
                     average              ◀── all-reduce
                        ▼
              both take the same step
```

After each batch, the copies **average their gradients**, so they all make the identical update and stay in sync. That averaging operation across machines is called an **all-reduce.**

- **Buys**: speed. Twice the copies, roughly twice the text per second
- **Doesn't buy**: memory. Each copy is still the whole model

### 2. Pipeline parallelism: the assembly line

**Split the model by layers.** Machine A holds layers 1 to 40 and machine B holds 41 to 80.

```
text ──▶ [ layers 1–40 ] ──activations──▶ [ layers 41–80 ] ──▶ loss
            machine A                        machine B
```

- **Buys**: memory. Each machine holds half
- **Costs**: idle time. B has nothing to do until A finishes, a gap called the **pipeline bubble.** It is reduced by splitting each batch into many small micro-batches, so A starts on the second while B works on the first

### 3. Tensor parallelism: several cooks on one pan

**Split the matrices inside a single layer.** A matrix multiplication can be divided by columns: each GPU computes part of the output.

```
            x  @  W                  W split across 4 GPUs

                              GPU 0   GPU 1   GPU 2   GPU 3
   [ x ] @ [      W      ]  =  [ W0 ]  [ W1 ]  [ W2 ]  [ W3 ]
                                 │       │       │       │
                                 └───────┴───┬───┴───────┘
                                          combine
```

- **Buys**: memory, and lower time per layer
- **Costs**: **the GPUs must talk to each other inside every layer**, hundreds of times per step. So it is only done between GPUs in the same server, connected by a very fast link

### And sharding the leftovers

There is a fourth trick that combines with the first. In plain data parallelism, **every copy stores the same 12 bytes per parameter of optimiser state**, which is obviously wasteful. **ZeRO**, and its PyTorch form **FSDP**, split the weights, gradients and optimiser state across the copies, and each GPU fetches the pieces it needs just before it needs them.

```
1,120 GB of training state

plain data parallel    every GPU holds 1,120 GB    impossible
sharded over 64 GPUs   every GPU holds    17 GB    fine
```

### They are used together

Real runs combine all of it, and the layout follows the hardware. For 4,096 GPUs:

```
4,096 GPUs

tensor parallel      8    inside one server, fastest links
× pipeline parallel  4    across 4 nearby servers
× data parallel    128    across the whole cluster
─────────────────────
8 × 4 × 128 = 4,096
```

The rule behind that arrangement: **put the most talkative split on the fastest connection.**

| | Splits | Communicates | Put it on |
|---|---|---|---|
| **Tensor** | Each layer's matrices | **Every layer** | NVLink, inside a server |
| **Pipeline** | Layers | Between stages | Nearby servers |
| **Data / FSDP** | The batch | Once or a few times per step | **The wider network** |

### The network is half the machine

The callout on this step is worth taking seriously. **After every step, gradients for 70 billion parameters have to be combined across the cluster.** That is on the order of 140 GB to move, every few seconds, forever.

If the network is slow, thousands of very expensive GPUs sit and wait. This is why training clusters have **NVLink** between the GPUs in a server, at around 900 GB/s, and **InfiniBand** or a similar fabric between servers, at 50 GB/s or so per GPU. **An interviewer for an infrastructure role is listening for you to mention the interconnect.**

### Why not just buy a GPU with more memory?

A fair question. They do get bigger, and the biggest hold one or two hundred gigabytes. **That reduces how much splitting you need and never removes it**, because a terabyte of state is far away, and even if it fitted, the 500 years would remain. You parallelise for speed regardless.

### Reading the diagram

Find the two rows, **data-parallel replica 1** and **replica 2.** Within a row, the model is cut into **layers 1–40** and **layers 41–80**, joined by the edge labelled **pipeline**, and each of those is itself split **tensor ×8.** Then find the edge between the rows, **gradient all-reduce.** Point to each of the three kinds of parallelism in the picture, and say what crosses the wire for each.

### What an interviewer will push on

*"How do you train a model that doesn't fit on one GPU?"* Shard it. Tensor parallelism splits layer matrices within a node where bandwidth is highest, pipeline parallelism splits layers across nodes and data parallelism with ZeRO or FSDP scales throughput while sharding optimiser state. The layout is chosen so the most communication-heavy dimension sits on the fastest interconnect.

> **New words**
> - **Data parallelism:** the same model on several devices, each processing different data, with gradients averaged.
> - **Pipeline parallelism:** different layers of the model on different devices.
> - **Tensor parallelism:** a single layer's matrices split across devices.
> - **All-reduce:** a collective operation that combines a value from every device and gives every device the result.
> - **FSDP / ZeRO:** techniques that shard weights, gradients and optimiser state across data-parallel devices.

### Check yourself

**1. Roughly how much memory does the training state of a 7B model need, at 16 bytes per parameter?**
About 112 GB, before activations.

**2. Why is tensor parallelism kept within a single server?**
It requires communication inside every layer of every step, so it needs the very high bandwidth available only between GPUs in the same machine.

## 4
### A calculation worth memorising

This step is one piece of arithmetic, and it may be the most useful single thing in the module for an interview. **With it, you can estimate what it takes to train any language model, on a whiteboard, in two minutes.**

The questions it answers are the ones a director asks: *How many GPUs? How long? How much money?*

### Where the 6 comes from

Start with one parameter and one token.

When a token passes forward through the model, **each parameter takes part in one multiplication and one addition.** That is 2 operations.

On the way back, backpropagation has to compute two things for that parameter: its own gradient, and the blame to pass to the previous layer. **That costs about twice the forward pass**, so 4 more operations.

```
forward     2 operations per parameter per token
backward    4 operations per parameter per token
            ─
total       6
```

So for a model with **N** parameters trained on **D** tokens:

> **Training compute ≈ 6 × N × D** floating-point operations

A floating-point operation, a multiply or an add on real numbers, is a **FLOP.** That is the whole formula. It ignores attention's own cost and some other terms, and it is usually within tens of percent.

### Run it

Our model: **70 billion parameters, 15 trillion tokens.** Write both in powers of ten, because it makes the multiplying trivial.

```
N  =  70 billion    =  7   × 10¹⁰
D  =  15 trillion   =  1.5 × 10¹³

6 × N × D  =  6 × 7 × 1.5  ×  10¹⁰⁺¹³
           =  63           ×  10²³
           =  6.3 × 10²⁴  FLOPs
```

Multiply the small numbers, add the exponents. **6.3 × 10²⁴ operations.**

### Turn it into GPU time

Now you need to know how fast a GPU goes. A current data-centre GPU advertises around 10¹⁵ operations per second at 16-bit precision. **It won't deliver that**, because it spends time waiting for memory and for the network. Getting **40%** of the peak is a good run, and that ratio has a name, **MFU**, model FLOPs utilisation.

```
effective speed   10¹⁵ × 0.40  =  4 × 10¹⁴ FLOP/s

GPU-seconds       6.3 × 10²⁴ ÷ 4 × 10¹⁴  ≈  1.6 × 10¹⁰

GPU-days          1.6 × 10¹⁰ ÷ 86,400    ≈  180,000
```

(A day has 86,400 seconds. Rounding it to 10⁵ is fine on a whiteboard.)

**About 180,000 GPU-days.** That is one GPU for 500 years, which is where the number in the previous step came from.

### Turn it into a plan

Now divide by however many GPUs you can get:

| GPUs | Wall-clock time |
|---:|---:|
| 512 | ~350 days |
| 1,024 | ~175 days |
| **4,096** | **~45 days** |
| 16,384 | ~11 days, if it scales perfectly, which it won't |

### And into money

One more multiplication. Say a GPU rents for **$2.50 an hour.**

```
180,000 GPU-days × 24 h  =  4.3 million GPU-hours
4.3 million × $2.50      =  about $11 million
                            roughly ₹90 crore
```

**You have just costed a frontier-class training run, from two numbers.** And that is the successful run alone. Experiments beforehand, failed attempts and the people typically multiply it by two or three.

### As a function

If it helps to see it as code, this is all of it:

```python
def estimate(n, d, gpus,
             peak=1e15, mfu=0.4, usd_hr=2.5):
    flops    = 6 * n * d
    gpu_sec  = flops / (peak * mfu)
    gpu_hrs  = gpu_sec / 3600
    return {
        "days": gpu_hrs / gpus / 24,
        "usd":  gpu_hrs * usd_hr,
    }

estimate(70e9, 15e12, gpus=4096)
# {'days': 44.5, 'usd': 10_900_000}
```

### Use it in reverse

Interviews often go the other way, and the same formula answers. ***"We have 256 GPUs for one month. What can we train?"***

```
compute available
  256 × 30 days × 86,400 s × 4 × 10¹⁴  ≈  2.7 × 10²³ FLOPs

so  6 × N × D = 2.7 × 10²³
    N × D     = 4.4 × 10²²

with 8B parameters:  D = 4.4 × 10²² ÷ 8 × 10⁹  ≈  5.5T tokens
```

**An 8B model on about 5 trillion tokens.** That is a crisp, defensible answer, produced in under a minute.

### The comparison that usually follows

Once you can price pretraining, you can make the most important product point about it:

| Option | Rough compute cost |
|---|---:|
| Pretrain a 70B model from scratch | **$10 million and up** |
| Continue pretraining it on your domain, 20B tokens | ~$15,000 |
| Fine-tune it with LoRA on 50,000 examples | **Tens to hundreds of dollars** |
| Use it as is, with a good prompt and retrieval | **No training cost** |

**Five or six orders of magnitude between the top and the bottom.** When someone proposes *let's train our own model*, this table is the answer, and nearly every company should start at the bottom row and move up only with evidence.

### Saying it well

The callout calls this a strong signal. What makes it strong is the delivery. Three habits:

1. **State the assumptions as you make them**: *"I'll assume 40% utilisation and $2.50 an hour"*
2. **Round hard.** Nobody wants four significant figures. *About 200,000 GPU-days* is better than 182,291
3. **End with the consequence**: *"So on 4,000 GPUs it's six or seven weeks and about $10 million, which is why I'd fine-tune an open model for this product"*

### Reading the diagram

This step's diagram is a single box, **estimate**, and the metrics beside it have filled in: **15T tokens, 70B parameters, 4,096 GPUs, 45 days.** Cover the 45 and derive it from the other three. If you can do that in under two minutes, you have the step.

### What an interviewer will push on

*"Estimate the cost of pretraining an 8B model on 15T tokens."* Compute is 6ND, so 6 × 8·10⁹ × 1.5·10¹³ ≈ 7·10²³ FLOPs. At 4·10¹⁴ effective FLOP/s that's about 1.8·10⁹ GPU-seconds, or 500,000 GPU-hours, so roughly $1.25 million at $2.50 an hour. On 1,024 GPUs it takes about three weeks.

> **New words**
> - **FLOP:** one floating-point operation. FLOP/s is operations per second.
> - **6ND:** the approximation that training compute is six times parameters times tokens.
> - **MFU:** model FLOPs utilisation, the fraction of a GPU's peak compute that training actually achieves.
> - **GPU-hour:** one GPU running for one hour, the usual unit of cost.

### Check yourself

**1. You double the parameters and keep the tokens the same. What happens to training compute?**
It doubles. Compute is proportional to N × D.

**2. A run is estimated at 30 days assuming 40% MFU, and measures 20%. How long will it take?**
About 60 days. Half the effective speed means twice the time.

## 5
### Day 19, 3:40 am

The run is going beautifully. Loss is falling on schedule, 4,096 GPUs, nineteen days in. At 3:40 in the morning, **one GPU on node 1187 develops a memory fault.**

In a web service, this is a non-event: a load balancer routes around the machine. **In a training run, the whole job stops.** Every step ends with an all-reduce across all the GPUs, so if one never answers, the other 4,095 wait for it.

This last step is about that. It is where training a model stops being an ML problem and becomes a distributed systems problem, which may be home ground for you.

### Failure is the normal case

Do the reliability arithmetic. Suppose a GPU, with its cables, power and host, fails on average once every three years. That sounds dependable.

```
one GPU           one failure every   1,100 days
4,096 GPUs        one failure every   1,100 ÷ 4,096 days
                                   ≈  6.5 hours

a 45-day run                       ≈  165 interruptions
```

**You should expect something to break several times a day.** This is not bad luck to be handled. It is a steady-state condition to be designed for. Meta's published account of training Llama 3 reports 419 unexpected interruptions in 54 days, about one every three hours.

### The basic answer: checkpoints

It is the save point in a video game. **Every so often, write the weights and the optimiser state to durable storage.** After a failure, load the last one and carry on.

```python
step, model, opt = load_latest() or fresh_start()

for batch in data.from_step(step):
    train_step(model, opt, batch)
    step += 1
    if step % SAVE_EVERY == 0:
        save(step, model, opt, data.position())
```

Note what has to be saved. **Not only the weights**: the optimiser's running averages, the step number, which sets the learning rate, **and the position in the dataset**, or you will train twice on some data and never on other data.

### How often?

This is a real trade-off, and a nice one to reason through.

- **Save rarely**, and a failure throws away hours of work
- **Save constantly**, and you spend your time writing terabytes and not training

Put numbers on it. A checkpoint for this model is about a terabyte and, say, takes 2 minutes. Failures come every 6 hours. Each failure loses, on average, **half a checkpoint interval.**

| Save every | Time spent saving | Average work lost per failure | Total overhead |
|---:|---:|---:|---:|
| 6 hours | 0.6% | 3 hours = **50%** | ~51% |
| 2 hours | 1.7% | 1 hour = 17% | ~18% |
| **30 minutes** | **6.7%** | **15 min = 4%** | **~11%** |
| 5 minutes | **40%** | 2.5 min = 0.7% | ~41% |

There is a minimum in the middle, and **every 30 minutes or so is a typical answer.** Teams push the saving cost down by writing asynchronously: copy the state to host memory in seconds, resume training and upload to storage in the background.

### Recovering without a human

At 3:40 am, nobody should be paged to SSH into anything. The loop is automated:

```
1. DETECT   no progress for 3 minutes, or a health check fails
2. LOCATE   run diagnostics, identify node 1187
3. DRAIN    take node 1187 out of the pool, open a repair ticket
4. REPLACE  attach a hot spare node
5. RESUME   restart all ranks from the last checkpoint
6. VERIFY   loss matches the pre-failure curve
```

The **hot spares** are machines that are paid for and idle, held for exactly this. It feels wasteful to keep 1 or 2% of an expensive cluster doing nothing, until you compare it with 4,000 GPUs waiting an hour for a replacement.

### The worse failures

A crashed node is the easy case, because you know. Two kinds are nastier.

**Stragglers.** One GPU hasn't failed. It is overheating and running 30% slow. Because every step waits for the slowest participant, **the entire cluster now runs 30% slow**, and nothing has raised an error. You find these by timing each rank and flagging outliers.

**Silent data corruption.** A GPU computes wrong answers, occasionally, without any error. Its bad gradients are averaged into everybody's weights. You find these with periodic known-answer tests on each node, and by replaying a step on different hardware and comparing.

### When the maths breaks

The last category isn't hardware at all. You look at the loss curve and see this:

```
loss
 │╲
 │ ╲
 │  ╲__                         ╭─╮
 │     ╲___                     │ │   ◀── a loss spike
 │         ╲_____               │ ╰─────
 │               ╲______________╯
 └──────────────────────────────────── steps
```

It may be a batch of garbage that slipped through the filters, or numerical instability. The standard response:

1. **Roll back** to a checkpoint from before the spike
2. **Skip** the stretch of data that was being read
3. If it recurs, **lower the learning rate**, tighten gradient clipping or look harder at the data

This is also why teams **keep many old checkpoints** and not only the newest. If the last one is already poisoned, you need the one before.

### What it adds up to

Look at the metric on this step: **52 days**, where the estimate said 45. **That week is the failures**: lost work, restarts, slow nodes and one rollback. A figure for this, the share of wall-clock time that produced useful training, is called **goodput**, and 85 to 90% is respectable.

When you give a training estimate, **add 15 to 20% for this and say why.** It is a small thing that sounds very much like experience.

### The whole answer, in one minute

> "Pretraining is next-token prediction with cross-entropy over trillions of tokens, which needs no labels and yields a base model. Data work comes first: extraction, quality filtering, deduplication and a deliberate mix. Compute is about 6ND, so a 70B model on 15T tokens is roughly 180,000 GPU-days, or six or seven weeks on 4,000 GPUs. It's spread with tensor, pipeline and sharded data parallelism laid out to match the interconnect. At that scale hardware fails every few hours, so I'd checkpoint about every half hour, automate node replacement, watch for stragglers and loss spikes and plan for around 85% goodput."

### Reading the diagram

The **training job** has an arrow labelled **save** to **checkpoints, every 30 min.** Off to one side is the failed **node 1187**, with the **orchestrator** draining it, and an edge labelled **resume from** closing the loop. Narrate 3:40 am to 4:00 am using only the picture. Then look at the days metric, 45 → 52, and account for the difference.

### What an interviewer will push on

*"A node dies three weeks into a two-month training run. What happens?"* With synchronous training the job stalls, so the orchestrator detects it, identifies and drains the node, attaches a spare and restarts all ranks from the last checkpoint, which includes optimiser state and data position. We lose at most one checkpoint interval. I'd track goodput and also detect stragglers and silent corruption, which don't announce themselves.

> **New words**
> - **Checkpoint:** a saved copy of everything needed to resume training: weights, optimiser state, step and data position.
> - **Straggler:** a device that works but runs slowly, delaying every synchronised step.
> - **Loss spike:** a sudden large rise in training loss.
> - **Goodput:** the fraction of wall-clock time spent on training progress that is kept.

### Check yourself

**1. A cluster of 16,000 GPUs has GPUs that each fail once every four years on average. Roughly how often does the job see a failure?**
About every 2 hours: 1,460 days divided by 16,000 is 0.09 days.

**2. Why must the data loader's position be part of a checkpoint?**
Otherwise a resumed run would repeat some examples and skip others.

**3. All nodes report healthy and throughput has dropped 25%. What do you suspect?**
A straggler: one slow GPU or link holding back every synchronised step. Compare per-rank step times.
