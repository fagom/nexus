## 1
### `CUDA out of memory`

A research lab in Bengaluru has raised money to train a language model that is properly good at Indian languages. 70 billion parameters. They have rented 512 H100s, each with 80 GB of memory.

On the first morning, an engineer named Aditi does the obvious sanity check. *70 billion parameters at 2 bytes each is 140 GB, so it needs two GPUs.* They write ten lines, run them and get:

```
torch.OutOfMemoryError: CUDA out of memory.
Tried to allocate 1.96 GiB. GPU 0 has a total capacity of
79.11 GiB of which 812.00 MiB is free.
```

They try four GPUs. Same. Eight. Same. **This lesson starts with why, and by the end it has a system that trains this model for two months on hardware that breaks every day.**

### Running a model and training one are different

Aditi's arithmetic was right for *running* the model. **Training needs far more to be in memory at the same time**, and it helps to see where it comes from by following one training step.

A training step has four parts:

```
1. FORWARD    push a batch of text through the model.
              it predicts the next token at every position
                    │
2. LOSS       how wrong were the predictions?
                    │
3. BACKWARD   for every one of the 70 billion parameters, compute
              "which way should this number move to be less wrong?"
              those are the GRADIENTS. 70 billion of them
                    │
4. UPDATE     the OPTIMISER moves each parameter a little.
              to do that well, it keeps some history per parameter
```

So, for each parameter, there is more than the parameter.

### Count it, per parameter

With the standard setup, mixed precision and the Adam optimiser:

| What | Why it exists | Bytes per parameter |
|---|---|---:|
| **Weight**, 16-bit | Used in forward and backward | 2 |
| **Gradient**, 16-bit | Produced by backward | 2 |
| **Master weight**, 32-bit | Updates are tiny, and would round to nothing in 16 bits | 4 |
| **Adam's momentum**, 32-bit | A running average of this parameter's gradient | 4 |
| **Adam's variance**, 32-bit | A running average of its squared gradient | 4 |
| **Total** | | **16** |

Now multiply:

```
70,000,000,000 parameters × 16 bytes  =  1,120 GB
```

**Over a terabyte.** Aditi's 140 GB was the first row. The actual figure is eight times that, and it is why eight GPUs, 640 GB between them, still wasn't enough.

### And then the activations

There is one more item, which isn't per parameter at all. **To compute gradients in the backward pass, the values produced during the forward pass have to be kept**: every intermediate result, for every layer, for every token in the batch. These are the **activations.**

They scale with batch size and sequence length, and for a model this size they easily add **hundreds of gigabytes more.**

```
one training step for the 70B model, in memory

weights          ███                         140 GB
gradients        ███                         140 GB
master weights   ██████                      280 GB
Adam momentum    ██████                      280 GB
Adam variance    ██████                      280 GB
activations      ████████                   ~400 GB
                                           ────────
                                           ~1,500 GB

one H100         ██                           80 GB
```

**Nineteen GPUs' worth of memory, before anything is done efficiently.** There is no single device in the world that this fits on.

### A calculator

Worth keeping, because the question *will it fit?* comes up constantly:

```python
def training_state_gb(params_billions: float) -> dict[str, float]:
    p = params_billions            # 1B params × 1 byte = 1 GB
    parts = {
        "weights":        2 * p,
        "gradients":      2 * p,
        "master weights": 4 * p,
        "adam m":         4 * p,
        "adam v":         4 * p,
    }
    parts["total"] = sum(parts.values())
    return parts

training_state_gb(7)["total"]    #  112 GB   already over one GPU
training_state_gb(70)["total"]   # 1120 GB
```

Note the first line of output. **Even a 7B model doesn't fit on one 80 GB GPU for full training.** (This is also why LoRA, which trains a tiny fraction of the parameters, is so much cheaper: almost all of those rows disappear.)

### It isn't only memory

Suppose it did fit on one GPU. **How long would it take?** Training compute has a well-known approximation: about 6 operations per parameter per training token.

```
6 × 70B parameters × 2 trillion tokens  =  8.4 × 10²³ operations

one H100, sustained                     ≈  4 × 10¹⁴ per second

time on one H100    ≈  66 years
time on 512         ≈  47 days
```

So there are two separate reasons to use many GPUs: **memory, so that it can run at all, and time, so that it finishes while anyone still cares.** They lead to different ways of splitting the work, and it is useful to keep the two in mind separately.

### What makes the rest hard

With 512 GPUs working on one model, a new set of problems appears, and they are the outline of the lesson:

```
step 2   how do we split 1.5 TB of state across them?
step 3   which GPUs should talk to which? (the network decides)
step 4   how do we feed them text fast enough?
step 5   how do we save our work without stopping?
step 6   what happens when one of them breaks? (daily)
step 7   how do we notice when it's going wrong quietly?
```

### What it costs to get wrong

A number to keep in mind for all of those, because it changes how careful the engineering should be:

```
512 H100s × ₹250 per hour  =  ₹1,28,000 per hour
                           =  ₹31 lakh per day
47 days                    ≈  ₹14.5 crore
```

**Every hour the cluster sits idle costs ₹1.3 lakh.** A bug that wastes a weekend costs ₹60 lakh. This is why a training system has so much machinery that would look excessive on a web service.

### Reading the diagram

One box: **node 1, tensor parallel.** A *node* is one server, typically holding 8 GPUs. The label will be explained in step 3. For now, **write the memory of one node beside the box, 8 × 80 GB, and compare it with what one training step needs.** The rest of the diagram exists because of the difference.

### What an interviewer will push on

*"How much memory does it take to train a 70B model?"* Roughly 16 bytes per parameter for weights, gradients, FP32 master weights and Adam's two moments in mixed precision, so about 1.1 TB, plus activations that depend on batch size and sequence length. So it must be sharded across many GPUs. Separately, compute is about 6 × parameters × tokens, which decides how many GPUs are needed to finish in reasonable time.

> **New words**
> - **Gradient:** for each parameter, the direction and amount by which changing it would change the loss.
> - **Optimiser state:** values the optimiser keeps per parameter between steps, such as Adam's running averages.
> - **Activations:** intermediate results of the forward pass, retained for computing gradients.
> - **Node:** one server in a cluster, commonly holding eight GPUs.

### Check yourself

**1. Estimate the memory for weights, gradients and optimiser state when fully training a 13B model with mixed precision and Adam.**
13B × 16 bytes, about 208 GB, before activations.

**2. Inference for a model fits comfortably on two GPUs. Why might training the same model need twenty?**
Training also holds gradients, 32-bit master weights, two optimiser moments per parameter and the activations needed for the backward pass.

## 2
### Eight copies of the same thing

The first thing anyone tries, when they have eight GPUs and a lot of data, is **data parallelism**, and it is a good idea with one flaw. Seeing the flaw leads directly to the fix.

### Plain data parallelism

Give every GPU a full copy of the model. **Give each a different slice of the batch.** Each computes gradients for its own slice, they average their gradients and each applies the same update, so the copies stay identical.

Think of eight examiners marking scripts. Each marks a different pile, they meet to agree on how the marking scheme should change and each goes back with the same revised scheme.

```
         batch of 8,000 sequences
                    │
     ┌──────────────┼──────────────┐
     ▼              ▼              ▼
  1,000          1,000          1,000    ...  8 slices
     │              │              │
 ┌───▼───┐      ┌───▼───┐      ┌───▼───┐
 │ GPU 0 │      │ GPU 1 │      │ GPU 2 │
 │ full  │      │ full  │      │ full  │
 │ model │      │ model │      │ model │
 └───┬───┘      └───┬───┘      └───┬───┘
     └────── average the gradients ┘
                    │
          same update on all 8
```

That averaging step has a name: **all-reduce.** Every participant contributes its numbers and every participant ends up with the sum.

This speeds things up nicely. **And it does nothing whatsoever for memory**, because every GPU holds the full 1.1 TB of state. For Aditi's 70B model it is a non-starter.

### Look at what is duplicated

Count what exists across those eight GPUs:

```
                 GPU 0   GPU 1   GPU 2  ...  GPU 7

master weights   █████   █████   █████       █████   same
Adam momentum    █████   █████   █████       █████   same
Adam variance    █████   █████   █████       █████   same
gradients        █████   █████   █████       █████   same, after averaging
weights          █████   █████   █████       █████   same

                 eight identical copies of everything
```

**Seven eighths of the memory in the cluster is holding redundant copies.** And for most of it, the duplication serves no purpose at all. Why should eight GPUs each store Adam's momentum for parameter number 4,000,017, and each perform the identical update to it?

### Shard it

So don't. **Cut the state into as many pieces as there are GPUs, and make each GPU responsible for one piece.**

```
                 GPU 0   GPU 1   GPU 2  ...  GPU 7

parameters       1/8     1/8     1/8         1/8
gradients        1/8     1/8     1/8         1/8
optimiser state  1/8     1/8     1/8         1/8

each owns an eighth. nothing is stored twice
```

This is **sharded data parallelism**, known as ZeRO in DeepSpeed and as FSDP, *fully sharded data parallel*, in PyTorch. Across 512 GPUs the effect is dramatic:

| GPUs sharing the state | State per GPU, 70B model |
|---:|---:|
| 1, or plain data parallel | **1,120 GB** |
| 8 | 140 GB |
| 64 | 17.5 GB |
| 512 | **2.2 GB** |

**It fits.**

### But you need the weights to compute

An obvious objection. If GPU 0 has only an eighth of the parameters, **how does it run a forward pass, which needs all of them?**

It borrows them, one layer at a time, and gives them back:

```
forward pass through layer 12, on every GPU

 1. GATHER    all GPUs exchange their pieces of layer 12.
              for a moment, everyone has the whole layer
 2. COMPUTE   each runs layer 12 on its own slice of the batch
 3. DISCARD   free the pieces that aren't yours
 4. next layer

backward pass, the same in reverse, plus:

 5. REDUCE    gradients for layer 12 are summed and each GPU
              keeps only the sum for ITS eighth
```

At no moment does any GPU hold the whole model. **It holds its own shard, plus one layer on loan.** For our model, with 80 layers, one layer is under 2 GB.

It is like a study group that owns one copy of an 80-chapter textbook between them. Each person keeps ten chapters. When the group works through chapter 12, whoever has it passes copies round, and they are handed back afterwards.

### In code

The striking thing is how little the code changes. PyTorch does the gathering and reducing:

```python
import torch
from torch.distributed.fsdp import fully_shard

torch.distributed.init_process_group("nccl")

model = build_model()
for layer in model.layers:
    fully_shard(layer)          # shard each layer
fully_shard(model)              # and everything else

opt = torch.optim.AdamW(model.parameters(), lr=3e-4)

for batch in loader:
    loss = model(**batch).loss  # gathers layers as needed
    loss.backward()             # reduces gradients into shards
    opt.step()                  # each GPU updates only its shard
    opt.zero_grad()
```

The loop at the bottom is the same loop you would write for one GPU. **`opt.step()` is now 512 GPUs each updating a different 137 million parameters.**

### What it costs: traffic

Nothing is free, and here the price is communication. **Every layer's weights are gathered in the forward pass and again in the backward pass, and gradients are reduced.** Roughly:

```
per training step, per GPU

plain data parallel    ~2 × model size over the network
fully sharded          ~3 × model size over the network

about 50% more traffic, for a 512× reduction in state per GPU
```

An excellent trade, **provided the network is fast and the communication overlaps with computation.** It does overlap: while the GPU computes layer 12, the pieces of layer 13 are already arriving. When the network is too slow for that, GPUs sit waiting, which is the subject of the next step.

### And the activations?

Sharding the state doesn't touch the other big item from step 1. The standard answer is **activation checkpointing**, which is an unfortunately named but simple idea: **don't keep most of the activations. Recompute them during the backward pass when they are needed.**

```
keep everything        ~400 GB,  1.00× compute
keep one per layer      ~40 GB,  ~1.33× compute
```

A third more arithmetic for a tenth of the memory. It is a flag in most frameworks, and nearly all large runs use it.

### Batch size, briefly

One consequence worth knowing. With 512 GPUs each taking a slice of the batch, **the global batch can become very large**, millions of tokens per step, and there is a limit to how large it can usefully be. **Gradient accumulation** is the dial in the other direction: each GPU processes several small micro-batches and adds up their gradients before one update, to reach a target batch size within memory limits.

```
global batch  =  GPUs × micro-batch × accumulation steps × seq length
              =   512 ×      1      ×          4         ×   4,096
              ≈  8.4 million tokens per update
```

### Reading the diagram

Two more nodes have appeared, joined by an arrow labelled **all-reduce**, and the change line says **sharded data parallelism.** **Take one layer and narrate what crosses that arrow during a single training step: what goes over in the forward pass, and what in the backward.** Then say how much of the model node 2 owns permanently.

### What an interviewer will push on

*"What is FSDP, or ZeRO, and why is it needed?"* Plain data parallelism replicates weights, gradients and optimiser state on every GPU, so it doesn't reduce memory. FSDP shards all three across the GPUs. Each layer's weights are all-gathered just before use and freed afterwards, and gradients are reduce-scattered so each GPU updates only its shard. It costs about 50% more communication and makes per-GPU state shrink with the number of GPUs.

> **New words**
> - **Data parallelism:** training with several workers on different slices of each batch.
> - **All-reduce:** a collective operation that sums values from all participants and gives every participant the result.
> - **FSDP / ZeRO:** techniques that shard parameters, gradients and optimiser state across data-parallel workers.
> - **Activation checkpointing:** saving only some activations and recomputing the rest during the backward pass.

### Check yourself

**1. A 30B model needs 480 GB of training state. With full sharding across 64 GPUs, how much is that per GPU?**
7.5 GB, plus activations and the temporarily gathered layers.

**2. Why doesn't adding more GPUs to plain data parallelism help with an out-of-memory error?**
Every GPU still holds a complete copy of the parameters, gradients and optimiser state. More GPUs means more copies.

## 3
### Draw the network first

Aditi has FSDP working across all 512 GPUs. It runs. **It is using 19% of the hardware's capacity.** At ₹31 lakh a day, they are effectively setting fire to ₹25 lakh of it.

The GPUs are fine and the code is correct. **The problem is which GPUs are talking to which**, and the lesson of this step is in its callout: *draw the network before choosing.*

### Not all wires are equal

512 GPUs aren't a flat pool. **They are 64 servers of 8 GPUs each, and there are two completely different kinds of connection.**

```
        NODE 1                             NODE 2
┌────────────────────────┐        ┌────────────────────────┐
│ GPU═══GPU═══GPU═══GPU  │        │ GPU═══GPU═══GPU═══GPU  │
│  ║     ║     ║     ║   │        │  ║     ║     ║     ║   │
│ GPU═══GPU═══GPU═══GPU  │        │ GPU═══GPU═══GPU═══GPU  │
└───────────┬────────────┘        └───────────┬────────────┘
            │                                 │
            └───────── InfiniBand ────────────┘

  ═══  NVLink, inside a node         ~900 GB/s
  ───  InfiniBand, between nodes     ~ 50 GB/s per GPU
```

**Inside a server, GPUs talk about eighteen times faster than across servers.** It is the difference between turning to the colleague beside you and phoning one in another city.

### Three ways to split a model

So the question becomes: which conversations should happen inside a node, and which may happen between them? That depends on **how chatty each way of splitting is.** There are three main ways, and each can be explained with the same layer of the model.

**Split the batch: data parallelism.** Different GPUs work on different text. They talk to exchange weights and gradients, a few times per layer, in large messages that can overlap with computation. **Moderately chatty.**

**Split the layers: pipeline parallelism.** Node A holds layers 1–20, node B holds 21–40, and so on. Text flows through like a factory line. The only thing that crosses is the activations at each boundary. **Quiet.**

```
tokens ──▶ [ layers 1–20 ] ──▶ [ layers 21–40 ] ──▶ [ 41–60 ] ──▶ [ 61–80 ]
              node A               node B             node C        node D
```

**Split each matrix: tensor parallelism.** A single matrix multiplication is divided across GPUs: each holds some columns, computes its part and they combine the results **before the layer can continue.** This happens several times *inside every layer*, and nothing can proceed until it is done. **Extremely chatty.**

```
        one matrix multiply in layer 12

              x
              │
    ┌─────────┼─────────┐
    ▼         ▼         ▼
 W[:, 0:¼]  W[:,¼:½]  W[:,½:¾]   ...     each GPU has some columns
    │         │         │
    └─────────┼─────────┘
              ▼
        COMBINE. wait.                   × several times per layer
              │                          × 80 layers
           next op                       × every step
```

### Put a number on chatty

Estimate what each would send per training step for our model, very roughly, and what that costs on each kind of wire:

| Split | How often they must talk | On NVLink | On InfiniBand |
|---|---|---:|---:|
| **Tensor** | ~300 synchronous exchanges per step | 0.15 s | **2.7 s** |
| **Data, sharded** | ~240 large exchanges, **overlapped** | 0.1 s | 0.6 s, mostly hidden |
| **Pipeline** | A handful of boundary handoffs | 0.01 s | **0.08 s** |

The figures are illustrative and the ratios are the point. If a step's computation takes one second, **tensor parallelism across InfiniBand means spending three quarters of the time waiting for the network.** Inside a node it is a minor cost.

### The rule

Which gives the summary of the step, and it is worth memorising as a sentence:

> **Split matrices inside a node. Split batches or layers across nodes.**

The chattiest split goes on the fastest wire, and the quiet ones go on the slow wire. That is all there is to it.

### The layout

Applied to Aditi's cluster, with 512 GPUs:

```
TENSOR      8 ways    within each node. each node acts as
                      one big GPU                            NVLink

PIPELINE    4 ways    4 nodes form one copy of the model,
                      20 layers each                         InfiniBand

DATA       16 ways    16 such copies, each on different
                      text, with sharded state               InfiniBand

8 × 4 × 16 = 512
```

Combining all three is called **3D parallelism**, and large training runs look roughly like this. The label on the first box of the diagram, *node 1, tensor parallel*, is the first line of that layout.

### In code

In PyTorch, the layout is a mesh with named dimensions, and the ordering encodes which GPUs are neighbours:

```python
from torch.distributed.device_mesh import init_device_mesh

mesh = init_device_mesh(
    "cuda",
    mesh_shape=(16, 4, 8),
    mesh_dim_names=("data", "pipeline", "tensor"),
)
# the last dimension varies fastest, so each group of 8
# "tensor" ranks is GPUs 0–7 of the same node
```

The comment is the important part. **If the ranks are numbered so that a tensor group spans two nodes, everything works and is several times slower, with no error message.** Frameworks such as Megatron-LM and torchtitan handle the composition.

### The bubble

Pipeline parallelism has one problem of its own, which an interviewer may probe. **At the start of a step, only the first node has anything to do.** Node D waits until text has travelled through A, B and C:

```
ONE BIG BATCH                       SPLIT INTO 8 MICRO-BATCHES

A  ████                             A  █ █ █ █ █ █ █ █
B  ····████                         B  ··█ █ █ █ █ █ █ █
C  ········████                     C  ····█ █ █ █ █ █ █ █
D  ············████                 D  ······█ █ █ █ █ █ █ █

75% of the time idle                ~27% idle, and it shrinks
· = the "bubble"                    with more micro-batches
```

The fix is to **cut the batch into many micro-batches and feed them in one after another**, so all stages are busy most of the time. The idle fraction is roughly `(stages − 1) / (micro_batches + stages − 1)`.

```python
def bubble(stages: int, micro: int) -> float:
    return (stages - 1) / (micro + stages - 1)

bubble(4, 1)    # 0.75
bubble(4, 8)    # 0.27
bubble(4, 64)   # 0.04
```

### How to know whether you got it right

There is one metric for all of this: **model FLOPs utilisation, MFU.** It is the useful arithmetic you are doing divided by what the GPUs could theoretically do.

```python
def mfu(params, tokens_per_s, gpus, peak_flops_per_gpu=989e12):
    useful = 6 * params * tokens_per_s
    return useful / (gpus * peak_flops_per_gpu)

mfu(70e9, tokens_per_s=230_000, gpus=512)   # 0.19   Aditi's first try
mfu(70e9, tokens_per_s=520_000, gpus=512)   # 0.43   after fixing the layout
```

**Nobody gets 100%. Somewhere around 35–50% is good for a large run.** Aditi's move from 19% to 43% more than doubled the speed: the same model, in 21 days instead of 47, **saving about ₹8 crore, by changing which GPUs talk to which.**

### Reading the diagram

The boxes are unchanged and you can now read the label on the first one. **Draw two kinds of line on the diagram: thick ones inside each node box and thin ones between them. Then place each of the three words, tensor, pipeline and data, on the line it belongs to.** If an interviewer hands you a marker, this is the drawing to make.

### What an interviewer will push on

*"You have 64 nodes of 8 GPUs. How would you parallelise training of a 70B model?"* By communication cost. Tensor parallelism synchronises several times per layer, so it stays within a node on NVLink. Across nodes I'd use pipeline parallelism over layers, with enough micro-batches to keep the bubble small, and sharded data parallelism over replicas. So something like 8-way tensor, 4-way pipeline, 16-way data, and I'd validate it by measuring MFU.

> **New words**
> - **Tensor parallelism:** splitting individual matrix operations across GPUs.
> - **Pipeline parallelism:** assigning different layers to different GPUs or nodes and streaming micro-batches through them.
> - **Pipeline bubble:** time during which pipeline stages are idle waiting for work.
> - **MFU:** model FLOPs utilisation, the fraction of peak hardware compute spent on the model's useful arithmetic.

### Check yourself

**1. A colleague proposes 16-way tensor parallelism on a cluster of 8-GPU nodes. What is your concern?**
Each tensor group would span two nodes, putting very frequent synchronous communication on the much slower inter-node network. Keep it at 8 or fewer and use pipeline or data parallelism across nodes.

**2. A pipeline has 8 stages and uses 8 micro-batches. Roughly what fraction of time is bubble, and how would you reduce it?**
7/15, about 47%. Increase the number of micro-batches per step: with 64 it falls to about 10%.

## 4
### 40% of the time, nothing

The layout is fixed, and Aditi looks at a profile of one training step. **The GPUs compute for 1.1 seconds and then do nothing at all for 0.7 seconds. Then compute, then nothing.**

```
GPU activity

████████████░░░░░░░░████████████░░░░░░░░████████████░░░░░░░░
  compute     idle    compute     idle    compute     idle
   1.1 s     0.7 s     1.1 s     0.7 s
```

Nothing is broken. **The GPUs are waiting for text.** This step is the least glamorous part of a training system and one of the easiest places to lose a third of a crore-scale budget.

### What "getting a batch" involves

Follow what has to happen before a GPU can start a step. The training data is web pages, books and documents in eleven languages, 8 TB of it in object storage. For each batch, naively:

```
1. fetch files from object storage         network    200 ms
2. decompress them                         CPU         90 ms
3. parse the JSON                          CPU        110 ms
4. run the tokeniser: text → integers      CPU        240 ms
5. pack into sequences of 4,096 tokens     CPU         40 ms
6. copy to the GPU                         PCIe        20 ms
                                                     ──────
                                                      700 ms
```

**There are the missing 700 milliseconds.** And it is happening *after* the previous step finishes, while ₹1.3 lakh an hour of hardware waits.

The fix has three parts, and they are all the same instinct: **don't do in the loop what can be done before it, and don't wait for what can happen alongside it.**

### Fix 1: tokenise once, in advance

Look at steps 2 to 5. **Every one of them produces the same output every time.** The sentence *"மழை பெய்கிறது"* becomes the same list of integers today, tomorrow and in every future run.

So do it once, as a preprocessing job, days before training starts. **Turn 8 TB of JSON into flat binary files of token ids, already packed into sequences**, called shards:

```
shards/
  shard-00000.bin     512 MB     ≈ 131,000 sequences of 4,096 ids
  shard-00001.bin     512 MB
  ...
  shard-15623.bin     512 MB
  manifest.json       counts, checksums, tokeniser version
```

Reading a batch is now trivial: **seek to an offset and read bytes.** No parsing, no decompression and no tokeniser.

```python
import numpy as np

SEQ = 4096

class Shard:
    def __init__(self, path):
        self.ids = np.memmap(path, dtype=np.uint32, mode="r").reshape(-1, SEQ)

    def __len__(self):
        return len(self.ids)

    def batch(self, start: int, n: int) -> np.ndarray:
        return np.asarray(self.ids[start : start + n])
```

That is the **token shards** box in the diagram. The manifest records the tokeniser version, which matters: data tokenised with one vocabulary and fed to a model expecting another is silent garbage.

### Fix 2: fetch ahead

With preprocessing done, what remains is reading and copying. **There is no reason to wait until step N is over to start reading the batch for step N+1.** Load it while the GPU is busy:

```
BEFORE
  load ████│ compute ████████████│ load ████│ compute ████████████

AFTER
  load     ████  ████  ████  ████              in the background
  compute  ████████████████████████████████    no gaps
```

In PyTorch it is mostly arguments:

```python
loader = DataLoader(
    dataset,
    batch_size=4,
    num_workers=8,            # load in other processes
    prefetch_factor=4,        # keep 4 batches ready per worker
    pin_memory=True,          # faster copies to the GPU
    persistent_workers=True,
)
```

And stage the shards: **copy the next few from object storage to the node's local NVMe in the background**, so reads are local. That is the **data loaders** box.

### After both

```
step time    1.80 s  →  1.12 s      GPU idle: 39% → 2%

47-day run   finishes about 18 days sooner
             ≈ ₹5.5 crore
```

### Fix 3: know where you are

The third part isn't about speed, and it is the one that people discover the hard way. **On day 19, the job crashes and restarts from a checkpoint. Which data should it read next?**

If the loader simply starts from the beginning of the dataset, **the model sees the first 19 days of text a second time and never sees the text it was supposed to see on days 20 to 47.** Nothing errors. The loss curve even looks good, since it is revisiting familiar text. You find out, perhaps, at evaluation.

So the loader needs a **position that is saved with the checkpoint.** The clean way is to make the data order a pure function of the step number:

```python
import numpy as np

class Stream:
    """Which sequences does this worker read at this step?"""

    def __init__(self, n_sequences, seed, rank, world, per_rank):
        self.order = np.random.default_rng(seed).permutation(n_sequences)
        self.rank, self.world, self.per_rank = rank, world, per_rank

    def indices(self, step: int) -> np.ndarray:
        base = step * self.world * self.per_rank + self.rank * self.per_rank
        return self.order[base : base + self.per_rank]
```

Now resuming is: **load the checkpoint, which says step 412,000, and ask for `indices(412000)`.** Exactly the right text, on every one of the 512 workers, with nothing replayed and nothing skipped. And because `rank` is in the formula, no two workers get the same sequences.

A two-line test that is worth more than it looks:

```python
s = Stream(10_000_000, seed=7, rank=3, world=512, per_rank=4)
assert (s.indices(1000) == Stream(10_000_000, 7, 3, 512, 4).indices(1000)).all()
```

### Mixing the languages

One decision that lives here and is specific to this lab. The corpus is 55% English, 20% Hindi and much less Odia and Assamese. **Sampled as it is, the model will be poor at exactly the languages the company exists for.** So the mix is set deliberately, by weighting sources when the shards are built:

```yaml
mixture:
  english:   0.35
  hindi:     0.20
  tamil:     0.08
  telugu:    0.08
  bengali:   0.08
  other-indic: 0.15
  code:      0.06
```

This is one of the highest-impact choices in the whole run, **and it is made in a data pipeline config.** Version it with the run.

### Watch the loader

Finally, one metric on the dashboard so that this never silently regresses: **the share of step time spent waiting for data.**

```python
t0 = time.perf_counter()
batch = next(batches)
wait = time.perf_counter() - t0
log({"data_wait_frac": wait / (wait + step_time)})
```

It should sit near zero. **If it climbs to 10% in week five, something changed**, a slow storage bucket, a full local disk or a node with a failing drive, and you have found it on the day instead of in the invoice.

### Reading the diagram

Two boxes have appeared on the left: **token shards**, and **data loaders** feeding all three nodes. **Say what was done to the text before it reached the first box, and what the second box is doing at the exact moment the GPUs are computing.** Then crash node 2 and restart it: how does its loader know what to read?

### What an interviewer will push on

*"GPU utilisation during training is 60% and compute kernels look efficient. What would you check?"* The input pipeline. I'd measure time spent waiting for batches. Data should be tokenised and packed offline into binary shards, staged to local disk and prefetched by background workers so loading overlaps with compute. I'd also make the data order a deterministic function of the step, so a restart from a checkpoint resumes on the right examples.

> **New words**
> - **Token shard:** a file of pre-tokenised, packed training sequences.
> - **Prefetching:** loading upcoming batches in the background while the current one is being processed.
> - **Data mixture:** the proportions in which different sources are sampled for training.

### Check yourself

**1. Why tokenise the dataset before training instead of in the data loader?**
Tokenisation is deterministic and CPU-heavy. Doing it once removes that work from every step of a run that costs lakhs per hour.

**2. A run resumed from a checkpoint at step 200k and its loss dropped suddenly and suspiciously. What might have happened?**
The data loader may have restarted from the beginning, so the model is being trained again on text it has already seen. The data position must be restored with the checkpoint.

## 5
### Save the game

It is day 31. The model has been training for a month, **about ₹9 crore of compute**, and everything it has learned exists in one place: the memory of 512 GPUs. Memory that is erased by a power cut, a driver crash or an engineer pressing Ctrl+C in the wrong terminal.

The fix is obvious. **Save the state to disk every so often**, so that a failure costs the time since the last save. That saved state is a **checkpoint.** How to do it at this scale is less obvious, and this step is that.

### What has to be saved

More than the weights. **The test is: could a completely fresh set of machines continue as if nothing had happened?**

| Saved | Without it |
|---|---|
| Weights, including the 32-bit master copy | No model |
| **Optimiser state**: Adam's two moments | **The loss spikes on resume.** The optimiser has lost its memory |
| Step number and learning rate schedule | It resumes at the wrong learning rate |
| **Data position** | It repeats or skips text |
| Random number generator state | Results differ subtly |
| Config and code commit | Nobody can tell what this file is |

For our 70B model that is **about 1 terabyte.**

### The naive save

Gather everything onto one GPU's host and write it out:

```python
if rank == 0:
    state = gather_full_state(model, opt)    # pull 1 TB to one machine
    torch.save(state, "s3://runs/ckpt.pt")   # write 1 TB through one NIC
barrier()                                    # everyone waits
```

Time it. **One terabyte, through one machine's network connection at perhaps 2.5 GB/s, is about seven minutes.** And there is a `barrier`: all 512 GPUs stand still for those seven minutes. (If it doesn't simply run out of host memory first.)

How often would you like to do this? Every half hour, ideally:

```
7 minutes of every 30  =  23% of the run spent saving
23% of ₹14 crore       =  ₹3.3 crore
```

Obviously not.

### Fix 1: everyone saves their own piece

Recall from step 2 that the state is **already divided among the GPUs.** Each one owns about 2 GB of it. So there is no reason to gather anything. **Each GPU writes its own shard, all at once:**

```
BEFORE                         AFTER

512 GPUs                       512 GPUs
    │ gather                    │  │  │  │   ...   │
    ▼                           ▼  ▼  ▼  ▼         ▼
  rank 0                       2GB 2GB 2GB 2GB    2GB
    │ 1 TB                      └──┴──┴──┴────────┘
    ▼                              parallel storage
 storage
                               512 writers at once
~7 minutes                     ~40 seconds
```

This is a **sharded checkpoint**, and PyTorch supports it directly:

```python
import torch.distributed.checkpoint as dcp

dcp.save(
    {"model": model, "optim": opt, "step": step},
    checkpoint_id=f"s3://runs/indic-70b/step-{step}",
)
```

A useful property of the format: **it records how the tensors were split, so it can be loaded onto a different number of GPUs.** A run saved on 512 can resume on 480, which will matter a great deal in step 6.

### Fix 2: don't wait for the write

Forty seconds is much better and it is still forty seconds of idle cluster. Look at where the time goes: **copying from GPU memory to the server's RAM takes a second or two. Writing from RAM to storage takes the other 38.**

And only the first part requires training to stop, since it is the part that needs the weights to hold still. So split it:

```
                    ┌─ training paused
                    │
step 8,000  ████████▓▓████████████████████████  step 8,001 onwards
                    ││
      copy to RAM ──┘│    ~2 s
                     └──▶ background thread writes to storage
                          ░░░░░░░░░░░░░░░░░░  ~38 s, while training continues
```

**Snapshot to host memory, resume training immediately and write in the background:**

```python
future = dcp.async_save(
    {"model": model, "optim": opt, "step": step},
    checkpoint_id=path(step),
)
# training continues. check on the previous save before the next one
```

**Two seconds of pause every half hour is about 0.1% of the run.** That is the summary of this step: checkpoint without stopping.

### Fix 3: never leave a half-written checkpoint

A background write takes 38 seconds, **and the machine can die in second 20.** You would then have a directory called `step-8000` containing 300 of its 512 shards. If the restart logic picks "the newest directory", it loads garbage.

So a checkpoint becomes valid in a single final action. **Write all the shards, verify them and only then write a marker file:**

```python
def finalise(path: str, expected_shards: int):
    shards = storage.list(f"{path}/shards/")
    if len(shards) != expected_shards:
        raise Incomplete(f"{len(shards)} of {expected_shards} shards")
    for s in shards:
        if storage.checksum(s) != manifest[s]:
            raise Corrupt(s)
    storage.put(f"{path}/COMMITTED", b"")        # the last thing written

def latest_valid(run: str) -> str | None:
    for path in sorted(storage.list(run), reverse=True):
        if storage.exists(f"{path}/COMMITTED"):
            return path
    return None
```

**No marker, no checkpoint.** It is the same idea as writing to a temporary file and renaming it.

### How often?

A real optimisation with a neat answer. **Save too rarely and a failure loses hours. Save too often and you pay for saving.** The classic approximation, due to Young, balances them:

```
interval  ≈  √( 2 × time to save × time between failures )
```

For our run, with a 2-second pause and, say, a failure every 8 hours:

```python
from math import sqrt

def best_interval_minutes(pause_s: float, mtbf_hours: float) -> float:
    return sqrt(2 * pause_s * mtbf_hours * 3600) / 60

best_interval_minutes(2, 8)     #  5.6   async saves: every few minutes
best_interval_minutes(420, 8)   # 81.6   the naive 7-minute save
```

In practice the background write and storage limits argue for something like every 15 to 30 minutes. **The insight is the direction: making saves cheap lets you save often, and saving often makes failures cheap.**

### How many to keep

1 TB each, every 20 minutes, for 40 days, would be 2,900 terabytes. So there is a retention policy, **and it deliberately keeps more than the latest one**, for a reason that step 6 makes vivid:

```yaml
retain:
  recent: 6                # the last couple of hours
  daily: 7                 # one per day, for a week
  milestones: every 50000  # permanently, for evaluation and forks
```

### Test the restore

The last rule is the one that separates a plan from hope. **A checkpoint that has never been loaded is not known to work.** In week one, on purpose: kill the job, restart it from the latest checkpoint and compare the loss at the next hundred steps with an uninterrupted run. It takes an hour. The alternative is learning that the optimiser state was never being saved, on day 31.

### Reading the diagram

A new box: **checkpoints**, with an arrow from a node. In reality that arrow comes from every node at once. **Trace one save: what stops, for how long, what continues and what is the very last thing written.** Then pull the power cord halfway through and say what the restart finds.

### What an interviewer will push on

*"How do you checkpoint a training run on 500 GPUs without wasting hours?"* Each rank writes its own shard of weights and optimiser state in parallel. It copies to host memory first, which pauses training for seconds, and writes to storage asynchronously. A checkpoint is valid only once all shards are verified and a commit marker is written. I save the step and data position too, keep several generations and test restores early in the run.

> **New words**
> - **Checkpoint:** a saved copy of all state needed to resume training.
> - **Sharded checkpoint:** a checkpoint in which each worker writes its own portion of the state.
> - **MTBF:** mean time between failures.

### Check yourself

**1. A team saves only model weights every hour. After a crash, they resume and the loss jumps sharply for thousands of steps. Why?**
The optimiser state wasn't saved, so Adam restarted with empty moment estimates. Checkpoints must include optimiser state.

**2. Why write a separate marker file at the end of a checkpoint?**
A crash during saving leaves a partial set of files. The marker is written only after everything is present and verified, so restart logic can ignore incomplete checkpoints.

## 6
### 3:41 am, day 23

Aditi's phone buzzes.

```
PAGE  indic-70b  training halted
      NCCL timeout: rank 219 did not respond
      last step: 214,387   loss: 1.893
```

One GPU, number 3 in server 27, has stopped answering. **The other 511 are healthy. And all 512 have stopped**, because every training step involves all of them exchanging data, and an all-reduce with a missing participant never completes.

This will happen again tomorrow. This step is about making it boring.

### It isn't bad luck

The first reaction on a new team is that something unusual has gone wrong. **At this scale, daily failure is the expected behaviour**, and the arithmetic is short. Suppose each GPU has a problem, of any kind, about once every two years:

```python
def failures_per_day(gpus: int, mtbf_days_per_gpu: float = 730) -> float:
    return gpus / mtbf_days_per_gpu

failures_per_day(8)        # 0.01   one server: every few months
failures_per_day(512)      # 0.70   our run: most days
failures_per_day(16_384)   # 22     a frontier cluster: hourly
```

And that is GPUs alone, before cables, power supplies, switches and drivers. **Meta reported 419 unexpected interruptions during a 54-day stretch of training Llama 3 405B on 16,384 GPUs: about one every three hours.** Most were hardware.

So the design goal isn't to prevent failures. **It is to make each one cost minutes, automatically, at 3:41 am, without waking anybody.**

### What recovery consists of

Walk through what a person would do, and then automate each line:

```
1. notice that the job has stopped                     detect
2. find out which machine is at fault                  diagnose
3. take that machine out                               cordon
4. put a healthy one in its place                      replace
5. find the newest good checkpoint                     locate
6. start the job again from there                      resume
```

With a human doing it, after being woken, this takes one to three hours. **At ₹1.3 lakh an hour.** With the steps automated, about twelve minutes.

### A spare is waiting

Line 4 is only fast if the replacement exists already. **So the cluster includes a few nodes that are deliberately not used by the job**, powered on, with the right drivers and the container image pulled.

```
66 nodes

[■][■][■][■][■][■][■][■]     64 running the job
[■][■][■] ... [■][■][■]
[□][□]                        2 hot spares

node 27 fails  ──▶  node 65 takes its place
node 27        ──▶  diagnostics, then repair
```

Two spares in 66 is a 3% overhead. **One avoided three-hour wait for hardware pays for a week of them.**

### The loop

That is the **job scheduler** box in the diagram. Its logic is a short loop:

```python
async def supervise(job):
    while not job.finished:
        outcome = await job.run_until_failure()
        if outcome.completed:
            return

        suspects = await diagnose(outcome)              # which node?
        for node in suspects:
            await cluster.cordon(node, reason=outcome.summary)
            replacement = await spares.take()
            job.replace(node, replacement)

        ckpt = latest_valid(job.run_id)                 # has a COMMITTED marker
        await job.restart(from_checkpoint=ckpt)

        notify(f"{job.name}: recovered from {outcome.summary}. "
               f"resumed at {ckpt.step}, lost {outcome.minutes_lost} min")
```

Note the last line. **It sends a message. It doesn't page.** Aditi reads it over breakfast:

```
indic-70b: recovered from NCCL timeout on node-27 (GPU 3, Xid 79).
resumed at 214,200, lost 11 min
```

### Diagnosis

Line 2 is the hard one. **The error says rank 219 didn't respond, and often the rank that reports a problem isn't the one that has it.** Useful evidence, in order:

- **GPU error codes** in the kernel log. NVIDIA calls them Xid errors. *Xid 79* means the GPU fell off the bus
- **Which node's heartbeat stopped first**
- **A quick health test** on every node before restarting: a minute of matrix multiplies and an all-reduce, with the results checked
- **History**: a node that has been involved in three failures this month is guilty until proven otherwise

```python
async def diagnose(outcome) -> list[Node]:
    bad = [n for n in outcome.nodes if n.has_xid_since(outcome.started)]
    if bad:
        return bad
    results = await asyncio.gather(*(n.burn_in(seconds=60) for n in outcome.nodes))
    return [n for n, ok in zip(outcome.nodes, results) if not ok]
```

A restart that reintroduces the faulty machine will fail again in twenty minutes, so this minute is well spent.

### What a failure costs, now

Add up the night of day 23:

```
work since the last checkpoint (at 214,200)     7 min
detect and diagnose                             3 min
swap node, restart, reload 1 TB                 5 min
                                               ──────
                                               15 min   ≈  ₹32,000

with a human woken at 3:41, no spare:        ~3.5 hours ≈  ₹4.5 lakh
```

Times one failure a day, over a 40-day run, **the automation is worth well over a crore.**

### Notice hangs, too

A crash is the easy case, because something reports it. **A hang is worse: every process is alive, and no steps are completing.** The default timeout on a collective can be half an hour. So watch progress directly:

```python
def watchdog(job, now: float, max_step_s: float = 120):
    if now - job.last_step_at > max_step_s:
        job.abort(reason=f"no step completed in {max_step_s:.0f}s")
```

Steps normally take about a second. **Two minutes without one means something is wrong**, and aborting hands control to the loop above.

### The checkpoint you want may not be the newest

Now the callout on this step: **keep several checkpoints. The newest may be corrupt, or post-divergence.**

Corruption you can imagine, and the commit marker from step 5 handles most of it. **"Post-divergence" is subtler.** Sometimes training itself goes wrong: the loss suddenly spikes and doesn't come back, because of a bad patch of data, a numerical problem or a learning rate that is slightly too high.

```
loss

2.0 ┤╲
    │ ╲__
1.9 ┤    ╲____                        ╭──── NaN
    │         ╲______                ╱
1.8 ┤                ╲_______       ╱
    │                        ╲_____╱
    └────────────┬──────┬──────┬────▶ step
                 A      B      C
               good   good   already sick
```

Checkpoint C is complete, verified and has its marker. **It is also ruined.** The model in it has started to diverge, and resuming from it reproduces the problem. You need to go back to B, **which is only possible if B still exists.** A retention policy of "keep the latest one" would have ended the run.

The response, in that case:

```
1. roll back to a checkpoint from well before the spike
2. skip the batches around where it began   (the data position makes this possible)
3. if it recurs, lower the learning rate
4. resume, and watch
```

Large published runs report doing exactly this.

### Practise

Every part of this is code that runs under stress and otherwise not at all. **So in week one, pull a node on purpose**: kill a process, unplug a network port, fill a disk. Time the recovery. It will not work the first time, and it is much better to learn that on a Tuesday afternoon in week one than at 3:41 am in week four.

### Reading the diagram

A new box: a **job scheduler**, with an arrow to a node. Narrate day 23 on the diagram: **which box stops first, which boxes stop because of it, which box notices and which box supplies the state to start again.** Then run it again with the checkpoint box containing only one checkpoint, taken during a loss spike.

### What an interviewer will push on

*"A node fails three weeks into a training run on 500 GPUs. What happens?"* The whole job stops, since training is synchronous. An orchestrator detects it by error or step timeout, identifies the faulty node from GPU errors and health tests, cordons it, swaps in a hot spare and restarts from the newest committed checkpoint, targeting about 15 minutes end to end. I keep several checkpoint generations in case the newest is corrupt or taken after the model diverged.

> **New words**
> - **Cordon:** marking a node so that no work is scheduled on it.
> - **Hot spare:** a configured, idle node ready to replace a failed one immediately.
> - **Divergence:** training becoming unstable, typically a sharp rise in loss that doesn't recover.

### Check yourself

**1. A cluster has 2,000 GPUs, each failing on average once every 1,000 days. How often should you expect the job to be interrupted by a GPU failure?**
About twice a day.

**2. After a crash, training resumes from the newest checkpoint and the loss is NaN within 50 steps, repeatedly. What do you try?**
Resume from an older checkpoint from before the loss started to rise, skip the data around that point and if it recurs, reduce the learning rate or investigate numerical issues.

## 7
### Everything is running and something is wrong

Day 34. No failures for three days. The job is stepping, the dashboard is green and Aditi does a calculation they haven't done in a while. **The run should be at step 390,000. It is at 341,000.** Somewhere, about five days have gone, without a single error.

The last step is about the problems that don't announce themselves. There are three kinds worth knowing.

### 1. The straggler

Step time was 1.12 seconds in week two. **It is 1.31 now.** Nothing failed. 17% slower, for reasons unknown.

Remember that every step ends with all 512 GPUs synchronising. **So a step takes as long as the slowest GPU.** One sick card sets the pace for 511 healthy ones:

```
time to finish the compute part of one step

GPU   0   ████████████████████          1.08 s  ░░░░ waiting
GPU   1   ████████████████████          1.09 s  ░░░░ waiting
  ...
GPU 340   █████████████████████████     1.31 s  ◀── thermal throttling
  ...
GPU 511   ████████████████████          1.07 s  ░░░░ waiting

everyone's step time: 1.31 s
```

GPU 340 has a clogged fan. It is running hot and clocking itself down. **It produces correct results, raises no error and is costing about ₹21,000 an hour.**

Finding it is easy once you record the right thing. **Each rank logs how long its own compute took, before the synchronisation:**

```python
import numpy as np

def stragglers(compute_s: dict[int, float], tolerance=1.08) -> list[int]:
    median = np.median(list(compute_s.values()))
    return [rank for rank, t in compute_s.items() if t > median * tolerance]

# [340]
```

Then cordon that node, swap in a spare and restart from a fresh checkpoint. **Ten minutes, and the run gets its 17% back.** Without per-rank timing, teams have run for weeks like this.

The same check catches a flaky network link and a degraded disk.

### 2. The loss that looks wrong

The loss is the run's heartbeat, and its shape tells you things. It should fall, noisily and steadily. **Learn four shapes:**

```
healthy                 spike, recovers         spike, stays up
╲                       ╲    ╷                  ╲        ╭─────
 ╲__                     ╲__ │                   ╲__    ╱
    ╲___                    ╲┴__                    ╲__╱
        ╲_____                  ╲_____
                        a bad batch.            divergence.
                        note it                 stop, roll back

too good to be true
╲
 ╲__
    ╲
     ╲______            a sudden drop. usually a BUG: repeated data,
                        or evaluation text leaked into training
```

The fourth is the one beginners celebrate. **A sudden improvement in week five should be treated as an incident until explained.**

Next to loss, track **gradient norm**, roughly how large the proposed update is. It often jumps a little before the loss does, so it is an early warning:

```python
grad_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)

if not torch.isfinite(grad_norm):
    skip_step(reason="non-finite gradient")
elif grad_norm > 20 * running_median:
    alert(f"gradient norm {grad_norm:.1f} at step {step}")
```

The clipping in the first line is itself standard protection: it caps how far one bad batch can move the model.

### 3. The hardware that lies

The nastiest category, and worth knowing exists. **Occasionally a GPU doesn't fail and doesn't slow down. It computes wrong answers.** A defective unit returns a slightly incorrect result for some multiplications. In the literature this is called silent data corruption, and large operators have published papers about hunting it.

In training, those wrong numbers are averaged into everyone's gradients. **The symptom, if there is one, is loss spikes that don't reproduce, or a model that is mysteriously worse.**

The defences are cheap checks, run periodically:

- **Every node computes the same known problem** and compares the answer with the others
- **Re-run a step** from the same state on different hardware and compare the loss
- **Keep a per-node history** of which machines were present for unexplained spikes

```python
def cross_check(nodes, seed=1234) -> list[str]:
    results = {n.name: n.matmul_digest(seed) for n in nodes}
    majority, _ = Counter(results.values()).most_common(1)[0]
    return [name for name, d in results.items() if d != majority]
```

A few seconds every few hours.

### Is the model getting better?

One more gap. **Training loss tells you the model is fitting the training data. It doesn't tell you the model is becoming good at Tamil**, which is what the company is paying for.

So a separate, small job picks up checkpoints as they appear and evaluates them, **on different GPUs, so that it never slows the run:**

```
checkpoints ──▶ evaluation job, 8 GPUs, every 10,000 steps

step      val loss   hindi QA   tamil QA   odia QA   code
300,000     1.842      61.2       54.8      41.3     38.0
310,000     1.829      62.0       55.9      41.9     38.6
320,000     1.818      62.9       56.4      36.2  ◀  39.1
330,000     1.806      63.4       57.1      35.0  ◀  39.5
```

Overall loss is improving beautifully. **Odia fell off a cliff at 320,000.** An investigation finds that a batch of Odia shards was built with a broken text normaliser. Caught here, it is fixed in a day. **Caught at the end of the run, it is a ₹14 crore model that can't do one of the things it was built for.**

That is the last box in the diagram, fed from checkpoints.

### One number for the whole run

The callout on this step: **the number that matters is useful tokens per GPU-hour, across the whole run.**

Every problem in this lesson hides from one metric or another. MFU looks fine while the job is crashed. Uptime looks fine with a straggler. Throughput looks fine while replaying data after a restart. **So divide what you actually got by what you actually paid for:**

```
useful tokens per GPU-hour  =

        tokens trained on, counted once,
        that survived into the final model
        ─────────────────────────────────
        GPU-hours paid for, including idle,
        crashed, restarting and spares
```

Then account for the gap, line by line:

```
indic-70b, days 1–40

paid for                               100.0%
  data loading stalls                   − 2.1
  checkpoint pauses                     − 0.4
  failures: lost work and restarts      − 4.6
  straggler, days 29–34                 − 2.0
  rolled back after a loss spike        − 3.1
  idle spares                           − 3.0
                                       ──────
useful                                  84.8%

each 1% ≈ ₹12 lakh
```

This table tells a team what to work on next, in rupees. **It is also an excellent thing to draw at the end of an interview answer.**

### The whole answer, in one minute

> "Training state for a 70B model is over a terabyte, so I shard parameters, gradients and optimiser state, with tensor parallelism inside a node and pipeline and data parallelism across nodes. Data is tokenised offline, prefetched and indexed by step so it resumes exactly. Checkpoints are sharded, asynchronous and committed atomically. Failures are daily, so an orchestrator cordons the bad node, swaps a spare and restarts. I watch per-rank step times, loss and gradient norm, evaluate checkpoints on the side and judge the run by useful tokens per GPU-hour."

### Reading the diagram

The complete system, with **evaluation** as the last box. **For each of the three silent problems in this step, the straggler, the divergence and the Odia regression, point to where you would have to be looking to see it.** One is visible inside a node, one in a number the nodes report and one only in the box on the far right.

### What an interviewer will push on

*"A training run has no errors and is taking 20% longer than planned. How do you investigate?"* I'd break down where GPU-hours went: data wait, checkpoint pauses, restarts and step time. For slow steps, I'd compare per-rank compute times before synchronisation, since one throttled GPU or bad link sets the pace for all. I'd also check for rollbacks and replayed data, and track useful tokens per GPU-hour as the top-level metric.

> **New words**
> - **Straggler:** a worker that is slower than the others and so delays every synchronised step.
> - **Gradient clipping:** limiting the size of the gradient to stop a single batch from causing a very large update.
> - **Silent data corruption:** hardware producing incorrect results without reporting an error.

### Check yourself

**1. On a 512-GPU job, one GPU takes 1.5 s for work the others finish in 1.0 s. What is the effect on the run?**
Every step takes about 1.5 s, so the whole run is about 50% slower, though only one GPU is slow.

**2. Validation loss improves steadily and the model's Odia benchmark halves. How is that possible?**
Aggregate loss is dominated by the larger languages and can improve while a small slice degrades. That is why checkpoints are evaluated on per-language benchmarks.

**3. A run reports 97% GPU uptime and 45% MFU, and still cost 25% more than planned. Which metric would have revealed it?**
Useful tokens per GPU-hour over the whole run, which counts rolled-back work, replayed data and idle spares that uptime and MFU don't capture.
