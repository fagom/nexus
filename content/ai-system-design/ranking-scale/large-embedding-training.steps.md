## 1
### Where did all the parameters go?

A music streaming company in Mumbai has a model that predicts whether a listener will finish a song. Harsh, who has just joined the team, reads the model definition. **It is modest**: a few layers, the kind of network that trains on a laptop.

Then they look at the checkpoint file. **It is 512 gigabytes.**

They assume it is a mistake. This lesson is about why it isn't, and about the unusual engineering that follows.

### A model cannot read an id

Start with the input. One training example says:

> listener `84413907` played song `2211508` by artist `55102` at 8:40 pm, and finished it.

A neural network multiplies numbers together. **What should it do with `84413907`?** As a number it is meaningless: listener 84413907 is not slightly more than listener 84413906. It is a name that happens to be written in digits.

The standard answer is a lookup. **Keep a big table with one row per listener, each row holding, say, 64 numbers. To use listener 84413907, fetch row 84413907.**

```
LISTENER TABLE

row            64 learned numbers
──────────     ─────────────────────────────────
0              [ 0.12, -0.48,  0.91, ...  0.03 ]
1              [-0.77,  0.20,  0.05, ... -0.61 ]
...
84413907  ──▶  [ 0.55,  0.31, -0.22, ...  0.88 ]   ◀── this listener
...
```

That row is the listener's **embedding.** Nobody writes the numbers. They start random and are adjusted by training, like any other weights, until they encode something useful. After training, **listeners who like old Kishore Kumar songs have rows that look alike**, though nobody ever told the model what Kishore Kumar is.

### In code

It is one line in any framework, which is part of why the size surprises people:

```python
listener = nn.Embedding(num_embeddings=800_000_000, embedding_dim=64)

x = listener(torch.tensor([84413907]))     # shape [1, 64]
```

`nn.Embedding` is nothing but a matrix and an index operation. **That line has just asked for 800 million × 64 numbers.**

### Now add up the ids

A recommender has a table for every kind of id it uses:

```
what                 distinct ids
───────────────────  ────────────
listeners             800 million
songs                 120 million
artists                15 million
playlists             600 million
search terms          300 million
devices, cities, ...  165 million
                     ────────────
                      2 billion ids
```

And the arithmetic, which is worth doing aloud in an interview because it is so simple:

```
2,000,000,000 ids  ×  64 numbers  ×  4 bytes  =  512 GB
```

**Half a terabyte of embeddings.** That is the summary of this step.

### Compare the rest of the model

Now count the part that looks like a neural network, the layers Harsh read:

```
input: 12 embeddings × 64  =  768

dense layer   768 → 1024         790,000 parameters
dense layer  1024 →  512         525,000
dense layer   512 →  256         131,000
output        256 →    1             257
                               ─────────
                               ~1.5 million  =  6 MB
```

Side by side:

```
embedding tables   ████████████████████████████████████  512 GB   99.999%
dense layers       ▏                                       6 MB    0.001%
```

**Essentially the whole model is a lookup table.** That is the description in the lesson's summary, billions of ids and small networks, and it inverts most intuitions from language models, where the layers are the big part.

### And that is before training it

The last phrase of the step's summary: *before optimiser state.* To **train** a parameter, you also store things about it. Adam, the usual optimiser, keeps two extra numbers per parameter:

```
weights                        512 GB
Adam: first moment             512 GB
Adam: second moment            512 GB
                             ────────
                               1.5 TB
```

**Triple.** A large GPU has 80 GB of memory. So the tables alone need about nineteen GPUs' worth of memory simply to exist during training.

One common economy, worth knowing: for embedding tables, teams often use **row-wise Adagrad**, which keeps a single extra number per row instead of two per element. That takes the state from 1 TB to about 8 GB. **The weights themselves remain half a terabyte**, so the problem stands.

### What makes this workload strange

Here is the property that the whole design will exploit. **One training example touches almost none of the model.**

The example at the top of the step used listener 84413907, song 2211508 and artist 55102. **Three rows.** Perhaps twelve in all, with the other features. Out of two billion.

```
rows in the model                 2,000,000,000
rows used by one example                     12
rows used by a batch of 8,192           ~60,000     0.003%
rows that get a gradient                ~60,000
```

So the model is enormous to **store** and tiny to **compute.** A forward pass is a few lookups and a few small matrix multiplications. **The bottleneck is memory and moving rows around, and not arithmetic.** Each of the remaining steps follows from that:

| Because | We need to | Step |
|---|---|---|
| The tables don't fit on one machine | Split them across machines | 2 |
| Some rows are needed constantly | Keep those close | 3 |
| New data arrives all day | Train on it as a stream | 4 |
| New ids appear all day | Control which get rows | 5 |
| Serving needs the latest rows | Ship only what changed | 6 |
| It updates itself continuously | Guard against bad data | 7 |

### Could we just not use ids?

A reasonable question, and an interviewer may ask it. **You could describe a song by its audio and lyrics instead, and drop the song table.** Content features help, especially for new songs. But ids capture what content can't: *this particular song was in a wedding reel that went viral in Punjab.* **In practice, id embeddings are among the most valuable features a recommender has**, which is why companies put up with the half terabyte.

The cheaper compromise is **hashing**: give the table 100 million rows and map each id to `hash(id) % 100_000_000`. It caps the size, and unrelated ids share rows and pollute each other. Step 5 has a better answer to growth.

### Reading the diagram

Two boxes: **trainers, dense layers**, and **table shard 1.** The layout is already telling you the main idea: **the small part and the big part of the model live in different places.** Write a size on each box. Then trace one example, listener 84413907, and say what travels along the arrow between them and roughly how many bytes it is.

### What an interviewer will push on

*"Why are recommendation models so large?"* Because of embedding tables. Every distinct user, item and other categorical id gets a learned vector, so two billion ids at 64 floats is 512 GB, while the dense network may be a few megabytes. Each example touches only a handful of rows, so the problem is memory capacity and data movement, which leads to sharded tables, caching of hot rows and incremental updates.

> **New words**
> - **Embedding table:** a learned matrix with one row of numbers per distinct id.
> - **Dense layers:** ordinary neural network layers, whose parameters are all used for every example.
> - **Optimiser state:** extra values stored per parameter during training, such as Adam's moment estimates.

### Check yourself

**1. How much memory do 500 million ids with 128-dimensional float32 embeddings need, without optimiser state?**
500M × 128 × 4 bytes = 256 GB.

**2. A recommender has 400 GB of embeddings and takes very little GPU compute per example. What is likely to limit training speed?**
Memory bandwidth and the network traffic for fetching and updating rows, more than arithmetic.

## 2
### It doesn't fit

Harsh's first instinct is the one that works for most deep learning. **Data parallelism: put a copy of the model on each of eight GPUs, give each a different batch of examples and average the gradients.**

```
   GPU 0          GPU 1          GPU 2
┌──────────┐   ┌──────────┐   ┌──────────┐
│ tables   │   │ tables   │   │ tables   │
│  512 GB  │   │  512 GB  │   │  512 GB  │   each needs 512 GB
│ dense    │   │ dense    │   │ dense    │   each HAS 80 GB
│  6 MB    │   │  6 MB    │   │  6 MB    │
└──────────┘   └──────────┘   └──────────┘
                                             CUDA out of memory
```

It fails on the first line. **Data parallelism requires the whole model on every device**, and the whole model is six times the size of the device.

### Treat the two parts differently

The way out comes from noticing that the model is two completely different things glued together:

- The **dense layers**: 6 MB, and every example uses all of them
- The **tables**: 512 GB, and each example uses a dozen rows

So use a different strategy for each. **Copy the dense layers to every GPU. Split the tables across GPUs.** That is the summary of the step, and this combination is called **hybrid parallelism.**

```
      GPU 0              GPU 1                GPU 7
┌────────────────┐  ┌────────────────┐   ┌────────────────┐
│ dense   (copy) │  │ dense   (copy) │   │ dense   (copy) │  data parallel
├────────────────┤  ├────────────────┤...├────────────────┤
│ rows           │  │ rows           │   │ rows           │
│ 0 – 250M       │  │ 250M – 500M    │   │ 1.75B – 2B     │  model parallel
│ 64 GB          │  │ 64 GB          │   │ 64 GB          │
└────────────────┘  └────────────────┘   └────────────────┘
     shard 1             shard 2              shard 8
```

Each GPU holds 64 GB of table and all 6 MB of dense layers. **It fits.**

It is like a set of encyclopaedias shared by eight students. **Each student has their own copy of the grammar rules, which are short and needed for every sentence, and one volume of the encyclopaedia**, which is huge and needed a page at a time.

### But now the row is somewhere else

Splitting creates the obvious problem. **GPU 0 is processing an example about listener 84413907 and song 1,900,441,002.** The listener's row is on shard 1, right here. **The song's row is on shard 8.**

So before the forward pass can happen, rows must move. A training step becomes five stages, and it is worth walking through once with that example:

```
GPU 0, one batch of 8,192 examples

1. ASK      "which rows do I need?"
            84413907 → shard 1,  1900441002 → shard 8,  ...
                              │
2. FETCH    all-to-all: every GPU sends its requests to the owners
            and receives the rows                        ← network
                              │
3. COMPUTE  dense layers, forward and backward, locally  ← ordinary
                              │
4. RETURN   all-to-all: gradients for each row go back
            to the shard that owns it, which updates it  ← network
                              │
5. SYNC     all-reduce: average the dense gradients
            across all 8 GPUs                            ← 6 MB, trivial
```

Two different communication patterns. **All-to-all** for the tables, where each GPU sends something different to each other GPU. **All-reduce** for the dense layers, where everybody ends up with the same average.

### In code

Nobody writes the communication by hand. **TorchRec, Meta's library for exactly this, takes a description of the tables and plans the sharding:**

```python
from torchrec import EmbeddingBagCollection, EmbeddingBagConfig
from torchrec.distributed.model_parallel import DistributedModelParallel

tables = EmbeddingBagCollection(
    device=torch.device("meta"),           # don't allocate yet
    tables=[
        EmbeddingBagConfig(name="listener", num_embeddings=800_000_000,
                           embedding_dim=64, feature_names=["listener_id"]),
        EmbeddingBagConfig(name="song", num_embeddings=120_000_000,
                           embedding_dim=64, feature_names=["song_id"]),
    ],
)

model = DistributedModelParallel(Recommender(tables, dense))
```

The conceptual part is small enough to write out, and it helps to have seen it:

```python
def owner(row: int, rows_per_shard: int) -> int:
    return row // rows_per_shard

def lookup(ids: Tensor) -> Tensor:
    dest = owner(ids, ROWS_PER_SHARD)
    requests = all_to_all(split_by(ids, dest))     # ask the owners
    answers = all_to_all([table[r - offset] for r in requests])
    return reorder(answers, dest)                  # back into batch order
```

### Ways to cut the tables

*Split the tables across GPUs* leaves a choice of **how**, and each way has a failure:

| Split | How | Good | Bad |
|---|---|---|---|
| **By table** | Songs on GPU 1, artists on GPU 2 | Simple | One table can be bigger than a GPU. **Load is very uneven** |
| **By rows** | Rows 0–250M on GPU 0 | Splits any table evenly by size | **Hot rows** can pile onto one shard |
| **By columns** | First 16 of the 64 numbers on GPU 0 | Every lookup is spread over all GPUs | Many small messages |
| **A mix** | Small tables replicated, big ones by rows | **What is used in practice** | Needs a planner |

The last row is the answer. **A table of 4,000 cities is 1 MB and is simply copied everywhere.** The listener table is split by rows. TorchRec's planner makes these choices from the sizes and measured lookup rates.

For row splits, **shuffle ids with a hash before assigning them.** Otherwise the newest listeners, who have the highest ids and are very active, all land on the last GPU.

### How much moves

Put a number on the network, since it is the new cost:

```
one batch per GPU: 8,192 examples × 12 ids       ≈ 100,000 lookups
unique after removing repeats                    ≈  60,000 rows
each row                                            256 bytes

fetched per step, per GPU     60,000 × 256 B     ≈  15 MB
gradients back                                   ≈  15 MB
dense all-reduce                                 ≈   6 MB
```

About 36 MB per step per GPU. **Over NVLink inside a machine, that is under a millisecond. Over ordinary 10 Gbit Ethernet between machines, it is 30 ms**, several times longer than the compute. So the interconnect matters a great deal, and so does anything that reduces the number of rows fetched.

Note one reduction already in that arithmetic: **deduplicate ids within a batch before asking.** A chart-topping song appears hundreds of times in a batch and needs fetching once.

```python
unique, inverse = torch.unique(ids, return_inverse=True)
rows = lookup(unique)[inverse]
```

One line, often a 40% saving in traffic.

### The alternative: parameter servers

For completeness, since the term will come up. **The older design keeps the tables in the RAM of a fleet of CPU machines called parameter servers**, and GPU workers fetch from them over the network. CPU memory is far cheaper, and it scales to many terabytes. It is slower per lookup and often trained asynchronously. Both designs are in production, and the choice is mostly about table size and budget.

### Reading the diagram

The change line says **sharded embedding tables**, and there are now two shard boxes. **Send one example through, for a listener on shard 1 playing a song on shard 2. Draw the four arrows it causes: two out, two back.** Then say which parameters in this picture exist twice, and why that is fine for them and impossible for the others.

### What an interviewer will push on

*"How do you train a model whose embedding tables don't fit on one GPU?"* Hybrid parallelism. Shard the tables across devices, typically by rows with small tables replicated, and keep the dense layers data-parallel. Each step does an all-to-all to fetch the needed rows, computes, sends row gradients back to their owners and all-reduces the dense gradients. I'd deduplicate ids per batch and watch for hot shards. TorchRec implements this.

> **New words**
> - **Model parallelism:** splitting a model's parameters across devices.
> - **All-to-all:** a communication step in which every device sends different data to every other device.
> - **All-reduce:** a communication step that combines values from all devices and gives every device the result.

### Check yourself

**1. Why are dense layers replicated while embedding tables are sharded?**
Dense layers are small and used in full by every example, so copying them is cheap. Tables are too large to copy and each example needs only a few rows.

**2. A batch contains the same song id 900 times. How many times should its row be fetched?**
Once. Deduplicate ids before the lookup and expand the result back to the batch positions.

## 3
### Arijit Singh

Harsh's sharded training runs. **It is also using about 30% of the GPUs' compute**, and the profiler says why: most of every step is spent waiting for rows to arrive over the network. And it says something more specific. **Shard 5 is receiving eleven times more requests than any other.**

They look up what lives on shard 5. **Among many other things, artist row 55102: Arijit Singh.**

### Popularity is wildly uneven

Anyone who has ridden in a cab in India could have predicted this. **A very small number of artists account for a very large share of all listening.** And the same shape holds for songs, search terms and nearly every other kind of id. Harsh counts lookups in a day of data:

```
share of all embedding lookups, by rows sorted by popularity

top 0.001%  of rows   ████████                     21%
top 0.1%    of rows   ██████████████████████       58%
top 1%      of rows   ██████████████████████████████  79%
top 10%     of rows   ████████████████████████████████████  94%
the other 90%         ██                            6%
```

Read the third line. **One per cent of the rows receive four out of five lookups.** This is a power law, and it is the summary of the step: a few ids dominate.

### So keep them close

Once you see that distribution, the fix is almost forced. **Put a copy of the hottest rows in the memory of every GPU, and only go to the network for the rest.**

```
how big is the top 1%?

1% of 2 billion rows   =  20 million rows
× 256 bytes            =  5 GB

a GPU has 80 GB. it fits easily
```

**Five gigabytes removes 79% of the traffic.** It is one of the best trades in the lesson.

The idea is the one behind every cache there has ever been. You keep salt next to the stove and the pickle from three years ago at the back of the top shelf.

### Three tiers

In practice it extends naturally into a hierarchy, with each level bigger, cheaper and slower:

```
                        holds            size     latency
┌───────────────────┐
│  GPU HBM, local   │  hottest 1%         5 GB     ~1 µs      79% of lookups
├───────────────────┤
│  other GPUs'      │  the warm rows    500 GB     ~30 µs     18%
│  memory, or CPU   │
├───────────────────┤
│  NVMe SSD         │  rows almost        many     ~100 µs     3%
│                   │  never used         TB
└───────────────────┘
```

The bottom tier is what lets tables grow beyond the total GPU memory. **A listener who hasn't opened the app since 2024 doesn't need their row in expensive memory.**

### In code

The lookup checks the levels in order:

```python
def lookup(ids: Tensor) -> Tensor:
    unique, inverse = torch.unique(ids, return_inverse=True)
    out = torch.empty(len(unique), DIM, device="cuda")

    hit, slot = cache.find(unique)                 # which are local?
    out[hit] = cache.rows[slot[hit]]

    miss = ~hit
    if miss.any():
        fetched = remote_lookup(unique[miss])      # only these cross the network
        out[miss] = fetched
        cache.observe(unique[miss], fetched)       # maybe promote them

    return out[inverse]
```

And the measurement to watch is the obvious one:

```python
metrics.gauge("embedding.cache.hit_rate", hit.float().mean())
```

### Which rows are hot?

Two ways to decide, and they combine well. **Count in advance**: scan yesterday's data, take the most frequent ids and preload them. **Or adapt**: keep a frequency counter and promote rows as they become popular, evicting the least frequently used.

The second matters more in this domain than it might seem, **because hotness changes within a day.** A film releases on Friday morning, and by noon a song nobody had heard on Thursday is in the top hundred rows.

```
song 119,884,021 lookups per hour

Thu 18:00   ▏ 40
Fri 09:00   ██ 12,000          film released
Fri 12:00   ████████████ 610,000   promoted to the hot cache at 09:20
```

### The hard part: writes

For reading, a copy on every GPU is pure win. **But this is training, and rows are being updated.** If eight GPUs each hold a copy of Arijit Singh's row and each computes a gradient for it, something has to reconcile them.

The usual answer treats hot rows like the dense layers: **since every GPU has them, all-reduce their gradients, so that every copy receives the same update.**

```
COLD ROW      one owner
              gradients are sent to the owner, which applies them

HOT ROW       a copy on every GPU
              gradients are summed across GPUs (all-reduce),
              and every copy applies the same update
```

So the model now has three kinds of parameter: dense layers, replicated. Hot rows, replicated. Cold rows, sharded. When a row is promoted or demoted, it moves between the last two, **at a step boundary, with its optimiser state.**

### Hot rows have a second problem

One modelling subtlety that is worth raising. **Arijit Singh's row gets millions of gradient updates a day, and an obscure ghazal singer's gets four.** With one learning rate for both, the first is thrashed around by every batch and the second barely moves from its random start.

This is one reason these models use optimisers with a per-row adaptive rate, such as row-wise Adagrad, **where rows that have been updated a lot automatically take smaller steps.**

```python
opt = torchrec.optim.RowWiseAdagrad(tables.parameters(), lr=0.04)
```

### And shard 5?

The original symptom, one overloaded shard, is fixed as a side effect. **Arijit Singh's row is no longer fetched from shard 5 at all.** What remains to be fetched remotely is the long, flat tail, which spreads evenly.

### Before and after

```
                          before      after
remote lookups per step   60,000      12,600     −79%
step time                 41 ms       16 ms
GPU utilisation           31%         78%
hottest shard / median    11.2×       1.3×
training run, 1 day data  9.5 hours   3.7 hours
```

### Reading the diagram

The boxes haven't changed, so this step lives **inside** the trainers box. **Draw a small box within it labelled "hot rows", and re-trace two examples: someone playing Arijit Singh and someone playing a folk song with 30 listeners. Count the arrows that leave the trainer in each case.** That difference, weighted by how often each happens, is the speed-up.

### What an interviewer will push on

*"Embedding lookups are the bottleneck in your training job. What would you do?"* Exploit the skew. Access follows a power law, with around 1% of rows taking most lookups, so I'd cache those rows in each GPU's memory, synchronise their gradients with an all-reduce and leave the tail sharded, spilling very cold rows to CPU memory or SSD. I'd also deduplicate ids per batch and monitor hit rate, since the hot set shifts during the day.

> **New words**
> - **Power law:** a distribution in which a small share of items accounts for a large share of activity.
> - **Hot row:** an embedding row that is accessed very frequently.
> - **HBM:** high-bandwidth memory, the fast memory on a GPU.

### Check yourself

**1. A cache of the top 1% of rows serves 80% of lookups. By what factor does remote traffic fall?**
Five times, since only 20% of lookups still go over the network.

**2. Why does a replicated hot row need an all-reduce during training?**
Each GPU computes a gradient for its copy. Without combining them, the copies would receive different updates and diverge.

## 4
### Yesterday's model

The music app's model is retrained every Sunday, on the previous month's data. **On a Friday in December, a film releases and one song from it takes over the country.** By Friday evening it has been played 40 million times.

As far as the model is concerned, **this song does not exist until Sunday.** Its row is untrained. For two and a half days, during the most important hours of its life, the recommender has no idea what to do with it.

Recommendation data goes stale in hours. **So the model is trained continuously, on the examples as they arrive.** That changes how data is fed in and, more subtly, how the model is tested. Both halves are in the summary: train on the stream, and test on the next window.

### Where an example comes from

First, what is a training example here, and when does it exist? **It takes two events to make one:**

```
20:41:07   IMPRESSION   song 119884021 shown to listener 84413907
                        with these features
                               │
                               │   ... 3 min 52 s pass ...
                               ▼
20:44:59   OUTCOME      listener finished the song

                        →  EXAMPLE: (features as of 20:41:07,  label = 1)
```

So a stream job joins impressions with outcomes. **It has to wait for the outcome, and if none arrives within a window, say 30 minutes, the label is 0.**

```python
async def on_impression(e):
    await pending.put(e.id, e, ttl="30m")

async def on_outcome(e):
    imp = await pending.pop(e.impression_id)
    if imp:
        emit(Example(features=imp.features, label=e.finished, ts=imp.ts))

async def on_expired(imp):
    emit(Example(features=imp.features, label=0, ts=imp.ts))
```

The wait is a trade. **Shorter means fresher training data and more outcomes mislabelled as 0**, because they arrived late. For a four-minute song, 30 minutes is generous. For *did they buy a phone?*, you might need days.

Note `features=imp.features`. **The features are the ones logged at the moment the song was shown**, and not looked up again now. Looking them up now would include what happened since, including this very play.

### Feature processing

Between the stream and the trainers sits a box that does unglamorous work: **turning raw examples into tensors.**

```
raw                              processed

listener: "84413907"        →    hash and map to a table row
song: "119884021"           →    map to a table row
hour: 20                    →    bucket
last_5_songs: [...]         →    pad to a fixed length
device: "android"           →    vocabulary lookup
```

It runs on CPU workers, ahead of the GPUs. **If it can't keep up, expensive GPUs sit idle waiting for data**, so it is scaled and monitored like any other part of training:

```python
loader = DataLoader(stream, batch_size=8192,
                    num_workers=16, prefetch_factor=4)
```

### Time order matters

The first half of the summary: **time-ordered examples.** In most deep learning, you shuffle the dataset thoroughly. **Here you train in roughly the order things happened**, for two reasons.

One is simply that the data is arriving. The other is that the model should end each day knowing the most recent things best. If Friday evening's examples were shuffled in with a month of history, the new song would be a rounding error.

Within a window of a few minutes, examples are still shuffled, so that a batch isn't one region's lunch hour.

### How do you test a model that never stops?

Now the second half, which is the more interesting. In ordinary ML you hold out a random 10% for testing. **On a stream, that is wrong in a way that flatters you**: the model would train on Friday evening and be tested on Friday afternoon, so it would already know about the song.

The right method is very natural once stated. **For each new window of data, first test on it, and then train on it.**

```
        12:00     13:00     14:00     15:00
          │         │         │         │
window    │   W1    │   W2    │   W3    │
          
step 1     TEST W1 → then TRAIN on W1
step 2                TEST W2 → then TRAIN on W2
step 3                          TEST W3 → then TRAIN on W3

every test is on data the model has never seen,
from a time it has not yet lived through
```

It is like a student who attempts each day's exercise sheet before being shown the answers. **Their score on the attempt is an honest measure, and then they learn from it.** The technique is called **progressive validation**, and it is exactly the condition the model faces in production.

```python
for window in stream.windows(minutes=15):
    with torch.no_grad():
        metrics.log(evaluate(model, window), at=window.end)   # 1. test

    for batch in window.batches(8192):                        # 2. then train
        loss = criterion(model(batch.x), batch.y)
        loss.backward()
        opt.step()
        opt.zero_grad()
```

A pleasant property: **no data is wasted on a held-out set.** Every example is a test example first and a training example second.

### What the curve tells you

The result is a live chart of how good the model is, hour by hour:

```
AUC on the next 15-minute window

0.79 ┤  ╭──╮      ╭───╮    ╭──╮      ╭──
     │ ╱    ╲    ╱     ╲  ╱    ╲    ╱
0.77 ┤╱      ╰──╯       ╲╱      ╲  ╱
     │                           ╲╱
0.71 ┤                           ▼  ◀── Friday 09:15
     └────────────────────────────────▶    something changed
```

A daily wobble is normal: 3 am listeners are unpredictable. **A sharp drop is information**, and it is often a bug upstream before it is anything about music. Step 7 uses this.

### Backfills and restarts

Two operational points that an interviewer may probe.

**If the trainer crashes**, it resumes from its last checkpoint and from the stream offset saved with it. The two are saved together, or examples are skipped or trained twice.

```python
checkpoint.save(model=model, optimiser=opt, stream_offset=window.end_offset)
```

**If you want to try a new architecture**, it has no history. You replay a few weeks of logged examples through it, in time order and with the same test-then-train loop, until it catches up to the present. Which is one reason the processed examples are also kept in object storage.

### Reading the diagram

Two boxes have appeared on the left: an **example stream** and **feature processing.** **Follow the Friday song: a play at 9:05 am. Write the time at which it has become a training example, and the time by which its embedding row has moved.** Then compare with the Sunday retraining, and say what the difference is worth.

### What an interviewer will push on

*"How do you train and evaluate a recommender that updates continuously?"* Join logged impressions, with their features as served, to outcomes within a wait window and train on the resulting stream in roughly time order. Evaluate progressively: score each new window before training on it, so every test is on unseen future data. Checkpoint the model together with the stream offset so restarts don't skip or repeat examples.

> **New words**
> - **Continuous (online) training:** updating a model incrementally as new data arrives.
> - **Progressive validation:** evaluating on each new batch or window of data before training on it.
> - **Label delay:** the time between a prediction and the moment its outcome is known.

### Check yourself

**1. Why is a random train-test split misleading for a model trained on a stream?**
Training data would include events that happened after some test events, so the model could use knowledge from the future and the score would be too good.

**2. A trainer saves model checkpoints but not the stream position. It crashes and restarts from the earliest retained offset. What goes wrong?**
It trains again on examples already in the checkpoint, skewing the model, and it takes much longer to reach the present. The offset must be saved with the checkpoint.

## 5
### The table that ate a disk

Six months into continuous training, a disk-space alert fires. **The embedding tables were 512 GB at launch. They are now 1.4 terabytes** and growing by 6 GB a day.

Nobody changed the model. Harsh looks at what the new rows are:

```
rows added in the last 30 days, by how many times each was ever seen

seen once          ████████████████████████████  71%
seen 2–4 times     ███████                       18%
seen 5–50 times    ███                            8%
seen 50+ times     █                              3%
```

**Seven out of ten new rows belong to an id that appeared exactly once and never again.** A search for `arjit singh sog`, with two typos. A playlist called `asdfasdf`, deleted a minute later. A guest session on somebody's cousin's phone.

The default behaviour of an embedding table is: *see a new id, create a row.* Left alone, **that is a memory leak with a gradient.** And the summary of this step is the fix: not every id deserves a row.

### A row seen once is worthless

It's worth being clear that this is not merely a storage problem. Consider what the row for `asdfasdf` contains. **It was initialised with random numbers and received one gradient update.** It is, to a very good approximation, still random numbers.

So it costs 256 bytes, and it feeds noise into the model every time it is read. **The model is better without it.**

### Admission: earn your row

The first control is at the door. **An id gets a row only after it has been seen some minimum number of times.** Until then, it maps to a shared default row.

```
"asdfasdf"            seen 1   → shared "rare playlist" row
"monday gym"          seen 3   → shared "rare playlist" row
"sangeet night 2026"  seen 5   → ✓ gets its own row
```

How do you count two billion ids without spending as much memory on the counts as on the rows? **With a count-min sketch**: a small grid of counters. Each id is hashed to one counter in each of a few rows of the grid, and its count is estimated as the smallest of them.

```python
import numpy as np, mmh3

class CountMin:
    def __init__(self, width=2**27, depth=4):
        self.t = np.zeros((depth, width), dtype=np.uint8)
        self.width, self.depth = width, depth

    def add(self, key: str) -> int:
        idx = [mmh3.hash(key, s) % self.width for s in range(self.depth)]
        for d, i in enumerate(idx):
            if self.t[d, i] < 255:
                self.t[d, i] += 1
        return min(int(self.t[d, i]) for d, i in enumerate(idx))
```

That is 512 MB, fixed, however many ids pass through. **Collisions can make a count too high and never too low**, so the worst that happens is a few ids are admitted a little early.

```python
def row_for(key: str) -> int:
    if (r := table.get(key)) is not None:
        return r
    if sketch.add(key) >= MIN_COUNT:          # e.g. 5
        return table.allocate(key)
    return DEFAULT_ROW
```

With a threshold of 5, **roughly nine in ten new rows are never created.**

### Expiry: leave when you stop coming

The second control is at the back door. **Ids that earned a row can stop deserving it.** A listener deletes their account. A meme playlist was huge in March and hasn't been opened since. So each row records when it was last used, and a periodic job removes the stale ones:

```python
TTL_DAYS = {"search_term": 30, "playlist": 120, "listener": 540, "song": 730}

def sweep(table, kind: str, now: int):
    cutoff = now - TTL_DAYS[kind] * 86_400
    stale = table.last_seen < cutoff
    table.free(stale.nonzero())
    metrics.increment("embedding.expired", int(stale.sum()), kind=kind)
```

**The TTL differs by kind, and that is the thoughtful part.** A search term that nobody has typed in a month is gone. A listener may be back after a year abroad. An old film song may be silent for eighteen months and return every Diwali.

### What the default row is for

Both controls send traffic to a fallback, so the fallback deserves a little design. **One shared row for every unknown id of every kind would be far too blunt.** Better:

- **A separate default row per table**: an unknown song is not like an unknown search term
- **The default row is trained**, on all the rare ids that use it, so it learns what a typical rare song is like
- **Content features still work.** A brand-new song has no row and it does have a language, a label and a duration, and the dense layers use those

### A new row must start somewhere

When an id crosses the threshold and is admitted, **what numbers does its row begin with?** Random is the textbook answer and a poor one here, because the id would jump from a sensible default to noise at the moment it became popular. **Copy the default row instead**, and let training specialise it:

```python
def allocate(self, key: str) -> int:
    r = self.free_list.pop()
    self.weights[r] = self.weights[DEFAULT_ROW]    # start where "rare" left off
    self.opt_state[r] = 0.0                        # ◀── and reset this
    self.index[key] = r
    return r
```

The marked line matters. **Rows are recycled, and a recycled row still has the optimiser state of its previous owner.** With Adagrad, inheriting a large accumulated value means the new id takes microscopic steps and never learns. It is a quiet, unpleasant bug.

### Checkpoints

The diagram adds a **checkpoints** box in this step, and the size problem makes checkpoints interesting too. **Writing 500 GB to storage takes a while, and training shouldn't stop for it.**

```
every 30 min   INCREMENTAL   only rows changed since the last one    ~15 GB
every day      FULL          everything, including optimiser state  ~520 GB
                             each shard writes its own part, in parallel
```

A checkpoint has to contain more than weights: **the id-to-row mapping, the optimiser state, the admission sketch and the stream offset.** Restore the weights without the mapping and every row belongs to the wrong song.

```python
checkpoint.save(
    dense=dense.state_dict(),
    tables=tables.sharded_state(),      # rows + id→row map, per shard
    optimiser=opt.state_dict(),
    admission=sketch,
    stream_offset=offset,
)
```

### After

```
                        before     after
rows                    5.6 B      2.3 B
table size              1.4 TB     590 GB
growth per day          6 GB       ~0.3 GB
AUC                     0.781      0.784
```

**Smaller and slightly better**, because the noise rows are gone.

### Reading the diagram

Two boxes have appeared on the right: **checkpoints** and **serving, parameter cache.** For this step, look at the first. **List what has to be inside that box for a crashed trainer to resume and be indistinguishable from one that never crashed.** You should get at least five things. The serving box is the next step.

### What an interviewer will push on

*"Your embedding tables grow without bound as new ids appear. What do you do?"* Gate admission by frequency, using a count-min sketch, so ids seen fewer than a threshold share a trained default row, and expire rows that haven't been used within a TTL chosen per id type. New rows start from the default row, recycled rows get their optimiser state reset and the id-to-row mapping is checkpointed with the weights.

> **New words**
> - **Admission threshold:** the minimum number of observations before an id is given its own embedding row.
> - **Count-min sketch:** a fixed-size probabilistic structure for estimating how often items have been seen.
> - **Incremental checkpoint:** a saved copy of only the state that changed since the previous checkpoint.

### Check yourself

**1. Why is an embedding row for an id seen once not useful?**
It has received a single gradient update, so it is still close to its random initial values and adds noise along with its storage cost.

**2. A recycled row is given to a new song, and that song's embedding barely changes despite thousands of plays. What might have been missed?**
Resetting the row's optimiser state. With Adagrad, the previous owner's accumulated gradients make the step size tiny.

## 6
### The model is in two places

Training is now continuous. At 9:20 on Friday morning, the trainers have learned a good row for the new film song. **And the servers that actually answer the app's requests are running a copy of the model exported at 3 am.** For them, the song still doesn't exist.

There are always two copies: **the one that is learning and the one that is serving.** This step is about keeping the second close behind the first.

### The obvious way

Export the model every so often and copy it to the servers. Harsh does the arithmetic:

```
full model                          590 GB
serving replicas                    120 machines
                                  ────────
to copy, per refresh                 70 TB

at a sustained 10 Gbit/s each        ~8 minutes, saturating every
                                     server's network while it serves
and to refresh every 10 minutes?     not happening
```

So in practice a full export goes out once or twice a day, **and the model users see is up to 24 hours older than the model that exists.**

### Look at what actually changed

The same question that solved the training problem solves this one. **In the last five minutes, how much of the 590 GB is different?**

```
rows in the model                       2,300,000,000
rows touched by 5 minutes of training       9,000,000     0.4%
at 256 bytes each                              2.3 GB
dense layers (all change, but are tiny)          6 MB
```

**0.4%.** Every listener who wasn't listening and every song that wasn't played has exactly the row they had five minutes ago. So don't send them. **Send only the rows that changed**, which is the summary of the step.

This is the difference between emailing someone a new copy of a thousand-page document and emailing them *"on page 212, change these two lines."*

### How it works

The trainer keeps track of which rows it has updated. That is nearly free, since it knows:

```python
class DeltaTracker:
    def __init__(self):
        self.dirty: set[int] = set()

    def on_update(self, rows: Tensor) -> None:
        self.dirty.update(rows.tolist())

    def flush(self, table, version: int) -> Delta:
        rows = sorted(self.dirty)
        self.dirty.clear()
        return Delta(
            version=version,
            rows=rows,
            values=table.weights[rows].half(),   # fp16 is plenty for serving
        )
```

Every few minutes, each shard flushes and **publishes its delta to a log that the serving fleet subscribes to:**

```
trainers                 delta log              serving machines
                     ┌──────────────┐
shard 1  ── v4812 ──▶│ v4810        │──▶  server 1   at v4812  ✓
shard 2  ── v4812 ──▶│ v4811        │──▶  server 2   at v4812  ✓
   ...               │ v4812  ◀ new │──▶  server 3   at v4809  catching up
shard 8  ── v4812 ──▶└──────────────┘──▶  ...
```

Each serving machine applies the rows in place, to its in-memory tables, while continuing to serve.

### Versions

There is one way this goes subtly wrong, so it is designed for. **The dense layers and the rows were trained together.** A server that has the dense layers from 9:25 and the rows from 9:10 is running a combination that never existed. So a delta is a unit:

```python
class ServingModel:
    def apply(self, d: Delta) -> None:
        if d.version != self.version + 1:
            raise MissingDelta(f"at {self.version}, got {d.version}")
        staged = self.stage(d)              # rows + dense weights together
        with self.swap_lock:
            self.commit(staged)             # microseconds
            self.version = d.version
```

Three rules in there:

- **Deltas are numbered and applied in order.** A gap means fetch the missing one, or fall back to a full snapshot
- **All shards' changes for one version are applied together**
- The slow part, downloading and preparing, happens first. **Only the final switch holds the lock**

A machine that has just booted loads the last full snapshot and then replays the deltas since. It is the same pattern as a database replica.

### The parameter cache

The box in the diagram is labelled **serving, parameter cache**, and the second word matters. **A serving machine doesn't need all 590 GB in expensive memory either.** The power law from step 3 applies to reads at serving time too:

```
serving machine

  RAM     hottest 50M rows, fp16        6 GB     96% of lookups   ~0.2 µs
  SSD     everything else             290 GB      4%             ~100 µs
```

And precision can drop for serving. **Embeddings stored as 16-bit, or even 8-bit, lose very little**, which halves or quarters the memory and the delta size.

### How fresh

The end-to-end path, for the film song:

```
09:05:12   first plays of the song
09:35:30   examples complete (30-minute label window)
09:36:10   trained on; its row moves
09:40:00   delta v4815 published
09:40:45   applied on all 120 serving machines
─────────
about 35 minutes from first play to a better recommendation,
of which 30 is waiting for labels

with nightly exports: the next morning
```

It is worth noticing where the time goes. **Once deltas exist, the slowest part is waiting to know whether people finished the song.** Teams that need it faster shorten the label window or train on earlier signals such as *played past 30 seconds.*

### What it's worth

This should be justified with an experiment like anything else, and the usual result is a strong one:

```
A/B test: model freshness at serving, 3 weeks

                     daily export    5-minute deltas
song completion rate    61.4%            63.0%      +2.6%
new-release plays         —                —        +14%
bandwidth             140 TB/day        70 TB/day   halved
```

**Fresher, better and cheaper**, since a day of deltas is less data than two full exports.

### What to monitor

```
serving.version_lag_s      p99   95 s      alert > 900
serving.machines_behind          0         alert > 5
delta.size_gb                    2.1       alert > 10   ◀── interesting
serving.cache_hit_rate           96.2%     alert < 90
```

The third is a useful early warning. **A delta that is suddenly five times its usual size means that training has just changed far more rows than normal**, and that is often the first sign of bad input data. Which leads to the last step.

### Reading the diagram

Arrows labelled **deltas** now run from both table shards to the serving box. **Note that nothing runs from the checkpoints box to serving in normal operation: say what the checkpoint is for and what the deltas are for.** Then unplug one serving machine for an hour, plug it back in and describe what it does before it takes traffic.

### What an interviewer will push on

*"How do you keep a 500 GB model fresh in production?"* Ship deltas. In a few minutes of training only a fraction of a per cent of rows change, so trainers track dirty rows and publish them with the dense weights as numbered versions, which serving machines apply in order and atomically. New machines load a snapshot and replay deltas. Serving keeps hot rows in RAM at reduced precision and the rest on SSD.

> **New words**
> - **Delta:** the set of changes between two versions of a model.
> - **Snapshot:** a complete copy of a model at one version.
> - **Atomic update:** a change that becomes visible all at once, with no partially applied state.

### Check yourself

**1. A model has 1 billion rows of 128 bytes and 0.5% change every ten minutes. How big is a ten-minute delta?**
5 million rows × 128 bytes ≈ 640 MB, against 128 GB for a full copy.

**2. A serving machine has applied version 41 and receives version 43. What should it do?**
Not apply it. Fetch and apply 42 first, or reload from a snapshot, since deltas must be applied in order.

## 7
### The night the model learned that nobody likes music

At 1:40 am on a Wednesday, an Android release goes out with a bug. **The event that reports "the listener finished this song" stops being sent.** Impressions keep arriving. Outcomes don't.

Remember how labels are made, from step 4: *if no outcome arrives within 30 minutes, the label is 0.* So from 2:10 am, **the training stream says that every song shown to every Android user in India was not finished.** Around 80% of the examples are now confidently, systematically false.

The system does what it was built to do:

```
02:10   continuous training starts learning from them
02:45   the model is revising downward everything Android users love
03:15   deltas are published and applied to all 120 servers
04:30   recommendations on every phone are becoming bizarre
07:50   an engineer arrives and sees that completions have collapsed
```

**Nobody deployed a model. Nobody approved anything. Six hours of automatic learning carried a logging bug into production.** That is the summary of this last step: online learning learns mistakes fast. The speed that was the entire point is also the danger.

### Three lines of defence

The summary names them: **guard the stream, validate checkpoints and keep rollbacks.** Each catches what the previous one misses.

### 1. Guard the stream

The cheapest place to stop bad data is before it is trained on. **A window of examples has properties that are very stable from week to week**, and this window violated several at once. So check them before training:

```python
CHECKS = [
    ("positive_rate",   lambda w: w.y.mean(),            0.25),
    ("examples",        lambda w: len(w),                0.40),
    ("null_rate",       lambda w: w.null_fraction(),     0.50),
    ("android_share",   lambda w: (w.os == "android").mean(), 0.20),
]

def safe_to_train(window, baseline) -> list[str]:
    problems = []
    for name, measure, tolerance in CHECKS:
        now, usual = measure(window), baseline.same_hour(name)
        if abs(now - usual) > tolerance * max(usual, 1e-9):
            problems.append(f"{name}: {now:.3f}, usually {usual:.3f}")
    return problems
```

```python
if problems := safe_to_train(window, baseline):
    page("training paused", problems)
    quarantine(window)
    pause()                  # keep serving the last good model
else:
    train_on(window)
```

At 2:10 am, this prints:

```
training paused
  positive_rate: 0.121, usually 0.612
```

**And the incident is over before it starts.** The model simply stops learning for a few hours, which nobody would notice. Note the comparison is with **the same hour** historically, since 2 am never looks like 8 pm. And check the rates **per major slice**, such as platform, or a bug affecting only iPhones hides inside a healthy average.

### 2. Validate before publishing

Some bad states get past input checks: a subtle feature bug, a numerical problem, a learning rate that blew up. **So the second gate is between training and serving.** A delta is not published because it exists. It is published because a candidate model passed:

```python
def may_publish(candidate, live, window) -> tuple[bool, str]:
    c, l = evaluate(candidate, window), evaluate(live, window)

    if not np.isfinite(c.loss):
        return False, "loss is NaN or inf"
    if c.auc < l.auc - 0.01:
        return False, f"AUC {c.auc:.3f} vs live {l.auc:.3f}"
    ratio = c.mean_prediction / window.y.mean()
    if not 0.9 < ratio < 1.1:
        return False, f"miscalibrated: predicts {ratio:.2f}× reality"
    return True, "ok"
```

`window` here is the next window of data, which the candidate hasn't trained on, from step 4.

### Why calibration has its own line

Look at the third check, because it is the callout on this step: **check calibration as well as accuracy before every push.**

AUC, the usual accuracy measure for these models, **only looks at ordering**: are finished songs scored above unfinished ones? A model can have an excellent AUC while every one of its probabilities is wrong:

```
four songs     truth    model A    model B
finished         1        0.80       0.20
finished         1        0.70       0.15
skipped          0        0.30       0.04
skipped          0        0.20       0.02

AUC              —        1.00       1.00     identical
mean predicted  0.50      0.50       0.10     B is off by 5×
```

**Model B passes any accuracy gate and would wreck the product**, because downstream code uses the number itself: it compares it with thresholds, multiplies it by weights in a value formula and, for ads, multiplies it by money. The check is one line: *is the average prediction close to the average outcome?* Run it overall and on the major slices.

### 3. Keep rollbacks

And for whatever gets past both, **the last defence is being able to undo it in a minute.** With versioned deltas this is straightforward, provided someone decided to keep the old state:

```
kept at all times
  full snapshot every 6 h, for 7 days
  every delta since the oldest snapshot
  a "last known good" pointer, advanced only after a version has
  served for 2 h with healthy online metrics
```

```bash
$ recsys rollback --to last-good
serving    120/120 machines  v4977 → v4911   47 s
trainers   paused; will resume from checkpoint v4911
stream     offset reset to 01:30, windows 01:30–07:50 quarantined
```

Look at the last two lines. **Rolling back serving is not enough.** If the trainers keep their poisoned weights, the next delta re-breaks everything ten minutes later. The model, the trainers and the stream position go back together.

### What about the bad window?

After the app is fixed, six hours of examples sit in quarantine. **They are not fed back in.** Their labels are wrong forever, since the completion events were never sent. The model resumes from the last good state and skips them. A few hours of missing training data costs almost nothing.

### A drill

As with any safety mechanism, **it works if it has been tried.** Once a quarter, inject a window with flipped labels into a staging pipeline and confirm that training pauses, the page goes out and the rollback command does what the runbook says. An untested rollback tends to fail at 8 am with an audience.

### The whole answer, in one minute

> "Almost all of the model is embedding tables, so I shard those by rows across GPUs, keep dense layers data-parallel and cache the hot 1% of rows locally, which removes most of the traffic. Ids need a minimum frequency to get a row and expire when stale. I train continuously on logged examples in time order with progressive validation, and ship changed rows to serving as versioned deltas. Since it learns mistakes as fast as anything else, I gate on stream statistics, validate AUC and calibration before each push and keep a fast rollback."

### Reading the diagram

The finished system. **Put the Android bug in at the far left and walk it right, box by box, at the speed it really travelled. Then add the three defences from this step to the picture, each as a gate on a specific arrow.** For each gate, write the time at which the bug would have been stopped if only that gate existed.

### What an interviewer will push on

*"What can go wrong with a model that trains continuously in production?"* It learns from bad data automatically. A logging bug that drops positive events can turn most labels to zero and reach users within hours. I'd check each window's statistics against the same hour historically and pause on anomalies, gate each publish on held-out accuracy and calibration and keep versioned snapshots so serving, trainers and stream offset can be rolled back together.

> **New words**
> - **Data validation gate:** automated checks that data must pass before it is used for training.
> - **Calibration:** agreement between predicted probabilities and observed frequencies.
> - **Last known good:** the most recent version confirmed to be working, kept as a rollback target.

### Check yourself

**1. The positive-label rate in an hour of training data falls from 60% to 8%, with normal traffic. What should the pipeline do?**
Pause training and alert, keep serving the last good model and quarantine the window. It most likely indicates that outcome events are not arriving.

**2. A candidate model has the same AUC as the live one and predicts probabilities three times higher. Should it be published?**
No. Ordering is unaffected, but anything that uses the probabilities as numbers, such as thresholds or value formulas, would behave very differently.

**3. After rolling serving back to a good version, the problem returns twenty minutes later. Why?**
The trainers still hold the bad weights and published a new delta from them. Trainers and the stream position must be rolled back along with serving.
