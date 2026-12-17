## 1
### The quote for the GPUs

A legal-tech startup in Delhi wants to fine-tune an open 8-billion-parameter model so that it drafts Indian rental agreements in their house style. They have 6,000 good examples. An engineer prices the hardware to do it and comes back looking unwell.

The model's weights are 16 GB. **The quote is for a machine with over 120 GB of GPU memory.**

This lesson is about where that gap comes from, and a technique that makes it disappear. It is called **LoRA**, it is how most fine-tuning is done today and the core idea fits on a napkin. We'll build up to it without assuming any linear algebra beyond *a matrix is a grid of numbers.*

### What is a parameter, again?

A neural network is mostly large grids of numbers called **weights**, or parameters. Input comes in as a list of numbers, gets multiplied by a grid, comes out as a new list and goes into the next grid.

One typical grid in a model this size is 4,096 by 4,096:

```
              4,096 columns
          ┌──────────────────────┐
          │  0.02  -0.11   0.07 ...
 4,096    │ -0.31   0.05   0.19 ...
 rows     │  0.08   0.22  -0.04 ...
          │   ...
          └──────────────────────┘

          16,777,216 numbers  (16.8 million)
```

**The model has hundreds of these.** Together they come to 8 billion numbers. *Training* means adjusting them.

### What full fine-tuning does

The straightforward way to fine-tune is **full fine-tuning**: show the model an example, measure how wrong its output was and **nudge every one of the 8 billion numbers** slightly in the direction that would have been less wrong. Repeat a few thousand times.

### Where the memory goes

To run the model, you need the weights in memory. To *train* it, you need several more things, each as big as the model or bigger. Count them:

```
8 billion parameters, standard mixed-precision training

weights           2 bytes each                   16 GB
gradients         "which way to nudge each one"  16 GB
optimiser state   two running averages per
                  parameter, kept by Adam        64 GB
                                                 ─────
                                                 96 GB
activations       intermediate values for the
                  backward pass                  10–40 GB
                                                 ─────
total                                       ≈ 110–135 GB
```

Read the third line, because it is the surprise. **The most common optimiser, Adam, remembers two extra numbers for every parameter it updates**, usually at 4 bytes each. It is the largest item by far.

A rule of thumb worth memorising: **full fine-tuning needs roughly 16 bytes per parameter, about eight times the size of the model at 16-bit.** For a 70B model, that is over a terabyte.

### The second problem

Suppose they buy the machine and it works. **The output is a new 16 GB file**: a complete copy of the model, with every weight slightly different.

The startup's roadmap has rental agreements this quarter, then employment contracts, then NDAs. And their enterprise plan promises each large customer a model tuned to *that firm's* style.

```
3 document types × 40 law firms  =  120 fine-tuned models

storage   120 × 16 GB   =  1.9 TB
serving   120 models that each need a GPU
```

**Serving is the real problem.** A firm that drafts five agreements a day would need its own 16 GB of GPU memory, idle for 23 hours. The unit economics don't exist.

### So, two questions

The rest of the lesson answers these:

1. **Can we fine-tune without holding gradients and optimiser state for 8 billion numbers?**
2. **Can the result of fine-tuning be something small**, so that 120 of them are cheap to store and serve?

It turns out one idea answers both. The family of techniques that do this is called **parameter-efficient fine-tuning**, or **PEFT**, and LoRA is its most important member.

### Reading the diagram

Two boxes: an **input x**, and a grid labelled **frozen W, 4096 × 4096 · 16.8M.** W is one weight matrix out of the hundreds, and we'll follow this single one for the whole lesson. Check the label's arithmetic: **4,096 × 4,096.** Then compute what full fine-tuning's optimiser state would be for this one matrix alone, at 8 bytes per parameter. (About 134 MB.)

### What an interviewer will push on

*"How much memory does it take to fine-tune a 7B model?"* Full fine-tuning with Adam in mixed precision is roughly 16 bytes per parameter for weights, gradients and optimiser state, so over 100 GB before activations. The optimiser state dominates. That's why parameter-efficient methods like LoRA, which train a tiny fraction of the parameters, are the default.

> **New words**
> - **Weights / parameters:** the learned numbers that make up a model.
> - **Gradient:** for each parameter, the direction and amount by which changing it would reduce the error.
> - **Optimiser state:** extra values the training algorithm keeps per trained parameter.
> - **PEFT:** parameter-efficient fine-tuning, methods that train only a small number of parameters.

### Check yourself

**1. A model's weights are 14 GB at 16-bit. Roughly how much memory do weights, gradients and Adam state need for full fine-tuning?**
It has about 7 billion parameters, so at roughly 14 to 16 bytes per parameter, around 100 to 110 GB.

**2. Why is serving 100 fully fine-tuned variants of one model expensive?**
Each is a complete, different set of weights, so each needs to be loaded into GPU memory separately, even if it is rarely used.

## 2
### Don't touch it

The first half of the idea sounds almost like cheating:

> **Don't change the model's weights at all.**

All 8 billion stay exactly as they were downloaded. They are **frozen.** We will add a few new numbers beside them and train only those.

This step is about why that is a sensible thing to want, and what freezing alone already saves. The new numbers come in the next step.

### An analogy

A law firm hires a very good lawyer who trained in London. They know contracts thoroughly. They need to start drafting Indian rental agreements in this firm's style.

You could send them back to law school for five years and re-educate them from the ground up. Or you could **give them a two-page note**: *use "lessor" and "lessee", deposits are typically two to ten months' rent, always include the stamp duty clause, our firm writes dates as 17th December, 2026.*

**You don't rebuild the lawyer. You add a small layer of adjustment on top of what they already know.** The pretrained model is the lawyer, and it already knows English, law-shaped prose, clauses and numbering. The task needs a small correction to that.

### What training does with a frozen matrix

Take our one matrix, W. In ordinary use, it turns an input into an output by multiplication:

```
output = W · x
```

Fine-tuning normally changes W to something slightly different, W′. **But any W′ can be written as the old matrix plus a difference**:

```
W′  =  W  +  ΔW
       │     │
       │     └── what fine-tuning changed
       └──────── what was downloaded
```

That is just bookkeeping, and it is a useful change of view. **Fine-tuning is the search for ΔW.** And since

```
(W + ΔW) · x  =  W·x  +  ΔW·x
```

we don't have to modify W to get the effect. **We can leave it alone, compute the correction on the side and add it in.**

### What freezing saves

Look back at the memory table from the previous step. Gradients and optimiser state exist **for parameters that are being updated.** A frozen parameter needs neither.

```
                      full        frozen base +
                  fine-tuning    ~20M trained numbers

weights              16 GB            16 GB
gradients            16 GB           0.04 GB
optimiser state      64 GB           0.16 GB
                     ─────           ───────
                     96 GB          ≈ 16.2 GB
```

**Eighty gigabytes gone.** Activations are still needed, and with a modest batch size the whole job fits on a single 24 or 40 GB GPU.

### In code

In PyTorch, freezing is one flag per parameter:

```python
for p in model.parameters():
    p.requires_grad = False

trainable = sum(p.numel() for p in model.parameters()
                if p.requires_grad)
print(trainable)    # 0
```

`requires_grad = False` means *don't compute a gradient for this.* At this moment nothing in the model can learn. Step 3 adds the small part that can.

### What else it buys

Three properties follow from leaving W untouched, and they are as valuable as the memory:

- **The result is small.** All that needs saving afterwards is the added part. The 16 GB file is unchanged and shared
- **It is removable.** Don't add the correction, and you have the original model back, bit for bit. A bad fine-tune can't damage anything
- **It forgets less.** Because the pretrained weights are intact and the correction is small, the model tends to lose less of its general ability than with full fine-tuning. It isn't immune

### But what is ΔW?

There is an obvious hole. **ΔW is the same shape as W**: 4,096 by 4,096, 16.8 million numbers. If we simply make a new trainable matrix that size for every layer, we have 8 billion trainable parameters again and have saved nothing.

```
freezing W        ✓
training a full ΔW  →  16.8M trainable numbers per matrix
                       back where we started
```

So the real question is: **can a useful ΔW be described with far fewer than 16.8 million numbers?** It can, and how is the next step.

### Reading the diagram

The picture hasn't changed: **input x** into **frozen W.** That is deliberate, because this step adds nothing and forbids something. Read the word *frozen* in the label as a promise, and say what it implies for three things: **the size of the file you save at the end, the optimiser's memory and what happens if the fine-tune turns out badly.**

### What an interviewer will push on

*"Why does freezing the base model save so much memory, if the weights are still loaded?"* Because most training memory is gradients and optimiser state, which are only needed for trainable parameters. For Adam that's several times the size of the weights. With the base frozen, those shrink to the size of the small trained component, and you're left with the weights plus activations.

> **New words**
> - **Frozen:** excluded from training, so the value doesn't change and no gradient is computed for it.
> - **ΔW ("delta W"):** the change that fine-tuning would make to a weight matrix W.

### Check yourself

**1. If the base weights are frozen, do they still need to be in GPU memory during training?**
Yes. They are used in every forward pass. What disappears is their gradients and optimiser state.

**2. Why can a frozen-base fine-tune be undone exactly?**
The original weights were never modified. Removing the added correction gives back the original computation.

## 3
### The napkin

This is the step with the idea in it. **We need a 4,096 × 4,096 correction, and we don't want to train 16.8 million numbers to get it.** Start with a smaller version that you can check by hand.

### A grid that is secretly two short lists

Look at this multiplication table. It has 25 entries:

```
         1    2    3    4    5
     ┌─────────────────────────
  1  │   1    2    3    4    5
  2  │   2    4    6    8   10
  3  │   3    6    9   12   15
  4  │   4    8   12   16   20
  5  │   5   10   15   20   25
```

If I asked you to send it to someone, **you wouldn't send 25 numbers. You would send the column `[1,2,3,4,5]` and the row `[1,2,3,4,5]`**, ten numbers, and say *multiply them out.*

Scale it up. A 4,096 × 4,096 table of this kind has 16.8 million entries, **and is completely described by 8,192 numbers**: one column and one row.

A matrix that can be rebuilt from one column times one row is said to have **rank 1.** If it needs 16 columns times 16 rows, added up, it has **rank 16.** **Rank is, informally, how many independent patterns a matrix contains.** A low-rank matrix looks big and contains little.

### The hypothesis

LoRA, published by Hu and colleagues at Microsoft in 2021, makes one bet:

> **The change that fine-tuning needs to make, ΔW, is low-rank.**

It is a plausible bet. *Write in this firm's style* is not 16 million independent facts. It is a modest number of adjustments, more formal here, these terms instead of those, this structure, applied consistently. **And empirically, it works remarkably well.** The name is the idea: **Lo**w-**R**ank **A**daptation.

### So don't store ΔW. Store its two factors

Instead of a 4,096 × 4,096 matrix, train two thin ones:

```
        ΔW                   B           A
   4,096 × 4,096         4,096 × 16   16 × 4,096

  ┌──────────────┐        ┌──┐     ┌──────────────┐
  │              │        │  │     │              │
  │              │        │  │     └──────────────┘
  │              │   ≈    │  │  ×
  │              │        │  │
  │              │        │  │
  └──────────────┘        └──┘

    16,777,216           65,536  +  65,536
     numbers                 = 131,072 numbers
```

**131 thousand instead of 16.8 million. That is 0.8%.** The 16 is the **rank**, written *r*, and it is a setting you choose.

### How it runs

The input takes two paths, and the results are added:

```
                 ┌──────────────┐
          ┌─────▶│   frozen W   │─────────┐
          │      └──────────────┘         │
  x ──────┤                               ├──▶  W·x + B·A·x
  4,096   │      ┌─────┐     ┌─────┐      │
          └─────▶│  A  │────▶│  B  │──────┘
                 └─────┘     └─────┘
                4,096 → 16  16 → 4,096
```

Read the bottom path. **A squeezes the 4,096 numbers down to 16, and B expands those 16 back to 4,096.** The squeeze is what makes it cheap. It forces the correction to be expressible in 16 patterns.

### In code

The whole method is about fifteen lines:

```python
import torch, torch.nn as nn

class LoRALinear(nn.Module):
    def __init__(self, base: nn.Linear, r=16, alpha=32):
        super().__init__()
        self.base = base
        for p in self.base.parameters():
            p.requires_grad = False                  # freeze W

        d_in, d_out = base.in_features, base.out_features
        self.A = nn.Parameter(torch.randn(r, d_in) * 0.01)
        self.B = nn.Parameter(torch.zeros(d_out, r)) # zeros!
        self.scale = alpha / r

    def forward(self, x):
        low = (x @ self.A.T) @ self.B.T
        return self.base(x) + self.scale * low
```

Two details worth being able to explain. **B starts as all zeros**, so at the first step `B·A` is zero and the model behaves exactly like the original. Training begins from a known good place. And **`alpha / r` scales the correction**, so that changing the rank doesn't drastically change how strong the adapter is.

### In practice, you write four lines

Hugging Face's `peft` library does the wrapping:

```python
from peft import LoraConfig, get_peft_model

config = LoraConfig(r=16, lora_alpha=32,
                    target_modules="all-linear")
model = get_peft_model(model, config)
model.print_trainable_parameters()
# trainable: ~42M  of 8B  (0.5%)
```

### What the startup now has

Rerun their problem:

| | **Full fine-tuning** | **LoRA, r = 16** |
|---|---:|---:|
| Trainable parameters | 8 billion | **42 million** |
| GPU memory | ~120 GB | **~22 GB** |
| Hardware | Several data-centre GPUs | **One** |
| Time, 6,000 examples | Hours, on a cluster | **About an hour** |
| File produced | 16 GB | **~85 MB** |
| Quality on their eval | 93% | 92% |

(Illustrative.) **One point of quality, on their task, for everything else in that table.** The 85 MB file of A and B matrices is called the **adapter.**

### Reading the diagram

Now the whole mechanism is on screen. **x** goes into **frozen W**, and in parallel into **A, 16 × 4096**, then **B, 4096 × 16 · 131k total**, and the two meet at **W·x + B·A·x.** Read that last box aloud as a sentence. Then check the *131k*: **16 × 4,096, twice.** If you can draw this from memory and do that sum, you can answer most interview questions on LoRA.

### What an interviewer will push on

*"Explain LoRA."* Freeze the pretrained weights, and for a weight matrix W learn the update as a product of two thin matrices, B times A, with rank r much smaller than the dimension. The layer computes Wx + BAx. For a 4096-square matrix at rank 16 that's 131k trainable parameters instead of 16.8M. It relies on the update being approximately low-rank, and B is initialised to zero so training starts at the base model.

> **New words**
> - **Rank:** informally, the number of independent patterns needed to rebuild a matrix.
> - **LoRA:** low-rank adaptation, fine-tuning by learning a low-rank update to frozen weights.
> - **Adapter:** the small set of trained weights added to a frozen model.

### Check yourself

**1. How many trainable parameters does a rank-8 LoRA add to a 4,096 × 4,096 matrix?**
8 × 4,096 twice, so 65,536.

**2. Why initialise B to zero?**
So that the product B·A is zero at the start and the model's behaviour is initially identical to the pretrained model.

## 4
### A hundred and twenty customers, one GPU

The startup now has a rental-agreement adapter, and they make more: one per document type and then one per law firm. **Each is about 85 MB. The base model is 16 GB and is the same for all of them.**

This step is about what that does to the second problem from step 1, serving.

### Look at what differs

Put two customers' models side by side:

```
Khaitan's model        16 GB base  +  85 MB adapter
Menon's model          16 GB base  +  85 MB adapter
                       ▲▲▲▲▲▲▲▲▲▲
                       bit-for-bit identical
```

**99.5% of each "model" is the same bytes.** There is no reason to load them twice. So load the base once, keep all the adapters nearby and **pick the adapter per request.**

### The memory, both ways

```
120 FULL FINE-TUNES

120 × 16 GB = 1,920 GB  →  ~24 GPUs of 80 GB,
                           most of them idle


120 ADAPTERS ON ONE BASE

base                16 GB
120 × 85 MB         10 GB
                    ─────
                    26 GB   →  ONE GPU, with room for
                               the KV cache
```

**Twenty-four GPUs become one.** That is the difference between an enterprise feature that loses money on every customer and one that is nearly free to offer.

### How a request flows

A request from each of two firms arrives at the same moment:

```
   Khaitan: "draft a 3-year commercial lease"
   Menon:   "draft an NDA with a Singapore party"
              │
              ▼
        ┌───────────┐     tenant → adapter
        │  router   │     khaitan → lease-v4
        └─────┬─────┘     menon   → nda-v2
              ▼
   ┌─────────────────────────────┐
   │     base model, loaded once │
   │                             │
   │  W·x   computed for both,   │
   │        in one batch         │
   │                             │
   │  + B₁·A₁·x   for Khaitan    │
   │  + B₂·A₂·x   for Menon      │
   └─────────────────────────────┘
```

Look at what is shared. **The expensive part, multiplying by W, is done for both requests together, in the same batch.** Only the small correction differs per request. So requests for *different* fine-tuned models can be batched, which is remarkable if you think about it.

### It's supported out of the box

You don't build this. Serving engines such as **vLLM** do multi-LoRA serving:

```bash
vllm serve base-8b \
  --enable-lora \
  --max-loras 16 \
  --lora-modules lease-v4=/adapters/lease-v4 \
                 nda-v2=/adapters/nda-v2
```

And the client selects an adapter by naming it as the model:

```python
client.chat.completions.create(
    model="nda-v2",
    messages=[{"role": "user", "content": request.text}],
)
```

Research systems such as **S-LoRA** have pushed the same idea to thousands of adapters on one server, keeping the hot ones in GPU memory and paging the rest in from RAM. It is a cache, with the usual cache considerations.

### What it costs at runtime

It isn't entirely free, and you should know where:

| Cost | Size |
|---|---|
| The extra matrix multiplies | Small, typically single-digit to low tens of percent |
| Mixing many adapters in one batch | Grows with the number of distinct adapters in the batch |
| First request for a cold adapter | Loading ~85 MB, tens of milliseconds |
| Slots | `--max-loras` limits how many can be active at once |

### Adapters become deployable artefacts

A pleasant operational consequence. **A new version of a customer's model is an 85 MB file**, so it can be handled the way you handle any small artefact:

```
registry/
  khaitan/lease/v3/    eval 91.2   retired
  khaitan/lease/v4/    eval 93.0   live, 100%
  khaitan/lease/v5/    eval 94.1   canary, 5%
```

Canary it on 5% of that firm's traffic. **Roll back by changing a pointer**, in seconds, with no GPU restart. Compare with rolling back a 16 GB model deployment.

### The rule that keeps you out of the newspapers

One thing in the router deserves special attention, **because these are law firms.** An adapter trained on Khaitan's agreements can reproduce fragments of them: client names, terms, clauses negotiated in confidence.

**If a request from Menon is ever served with Khaitan's adapter, that is a confidentiality breach.** So:

```python
def adapter_for(request, session):
    name = session.tenant.adapters.get(request.doc_type)
    if name is None:
        return BASE_MODEL
    record = registry.get(name)
    assert record.tenant_id == session.tenant.id
    return name
```

**The adapter is chosen from the authenticated tenant, on the server**, never from a model name supplied by the client. It is ordinary multi-tenant authorisation, with a new kind of resource.

### Reading the diagram

A last box on the right: **one base model, 400 adapters hot-swapped.** *Hot-swapped* means selected per request, without restarting anything. Do the sum for that label: **400 adapters at 85 MB is about 34 GB.** Would they all fit on one 80 GB GPU next to a 16 GB base? And if there were 4,000, what would you do?

### What an interviewer will push on

*"Design serving for a product where each enterprise customer gets their own fine-tuned model."* LoRA adapters on a shared base. One set of base weights in GPU memory, adapters selected per request from the authenticated tenant, with requests for different adapters batched together, hot adapters resident and cold ones paged in. Adapters are versioned artefacts that can be canaried and rolled back independently.

> **New words**
> - **Multi-LoRA serving:** serving many adapters on one loaded copy of a base model.
> - **Hot-swap:** switching which adapter is applied without reloading the model or restarting the server.

### Check yourself

**1. Why can requests that use different LoRA adapters share a batch?**
The large computation with the frozen base weights is identical for all of them. Only the small low-rank correction is computed per adapter.

**2. A client API accepts an `adapter` field and passes it to the serving layer. What is the risk?**
A customer could name another customer's adapter and use a model trained on that customer's private data. The adapter must be resolved server-side from the authenticated tenant.

## 5
### The knobs, and where it stops

LoRA works so well on the first try that it is easy to leave without knowing how it fails. **This last step is the four decisions you'll actually make, and the case where it isn't enough.**

### Decision 1: the rank

*r* is how many patterns the correction may contain. The startup swept it on their rental agreements:

| Rank | Trainable | Adapter file | Eval score |
|---:|---:|---:|---:|
| 2 | 5M | 11 MB | 84% |
| 8 | 21M | 42 MB | 90% |
| **16** | **42M** | **85 MB** | **92%** |
| 64 | 168M | 340 MB | 92% |
| 256 | 670M | 1.3 GB | 91% |

(Illustrative.) The shape is the thing to remember. **Too low and it can't express the change. Past a point, more rank buys nothing**, and with 6,000 examples a very large adapter can start to overfit. **8 to 32 is a sensible place to start.**

### Decision 2: which matrices

A transformer layer has several weight matrices: four in attention and two or three in the feed-forward block. The original paper adapted only some of the attention ones. **Current practice is usually to put adapters on all the linear layers**, which tends to help more than raising the rank does.

```python
LoraConfig(r=16, target_modules="all-linear")
```

### Decision 3: does it need to fit on a smaller GPU?

With LoRA, the largest thing left in memory is the frozen base itself: 16 GB. For a 70B model it is 140 GB, and we are shopping for hardware again.

But look at what the base is doing. **It is frozen. It is only read.** So it doesn't need to be stored precisely. **QLoRA** (Dettmers and colleagues, 2023) stores the frozen base in **4 bits per weight**, using quantisation from the inference module, and trains ordinary LoRA adapters on top in 16-bit.

```
memory to fine-tune            full      LoRA     QLoRA

8B model                      120 GB    22 GB     8 GB
70B model                    1,100 GB  160 GB    48 GB
                                         │         │
                                         │         └ one 80 GB GPU
                                         └ two or more
```

It is a config change:

```python
from transformers import BitsAndBytesConfig
import torch

bnb = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.bfloat16,
)
```

The price is **slower training and sometimes a small loss in quality.** One subtlety for production: an adapter trained against a 4-bit base should be evaluated on the base you will actually serve.

### Decision 4: merge or keep separate

Remember that the layer computes `W·x + B·A·x`. **That is the same as `(W + B·A)·x`.** So after training, you can multiply B by A once, add the result into W and save an ordinary model with no adapter at all.

```python
merged = model.merge_and_unload()
```

This is the trade in the callout:

| | **Keep separate** | **Merge** |
|---|---|---|
| Extra compute per request | A little | **None** |
| Switch between customers per request | **Yes** | No. It is one fixed model |
| Storage per variant | **85 MB** | 16 GB |
| Roll back | Change a pointer | Redeploy |
| Right for | **Many variants**: the law firms | **One model, high traffic**: an internal classifier |

### Where LoRA isn't enough

The whole method rests on the bet that the needed change is low-rank. **That is a good bet for style, format and narrow tasks. It is a worse one when you are trying to change a lot.**

- **A new language or script** the base barely knows
- **A deep new domain**, such as teaching a general model to be strong at a specialised kind of mathematics
- **Very large training sets**, millions of examples, where the adapter's capacity becomes the ceiling

In those cases, full fine-tuning or continued pretraining tends to do better. A summary of the research that is worth quoting: **LoRA learns less and forgets less** (the title of a 2024 paper by Biderman and colleagues). Both halves are true, and which one matters depends on your task.

### When it doesn't work, check in this order

Most disappointing LoRA runs aren't about LoRA:

1. **Look at the data.** Read fifty training examples. Inconsistent targets produce an inconsistent model
2. **Check the chat template.** Training with a different prompt format from the one used at inference is a classic, silent failure
3. **Check the learning rate.** LoRA typically wants a higher one than full fine-tuning, often around 1e-4
4. **Compare against the base with a good prompt**, on a held-out set. Make sure there was a gap to close
5. **Only then raise the rank**

### Other names you'll hear

PEFT is a family, and it helps to recognise the relatives. **Prefix tuning** and **prompt tuning** learn some virtual tokens that are prepended to the input. **Adapter layers** insert small new layers between existing ones, and add latency. **DoRA** is a refinement of LoRA. In practice, **LoRA and QLoRA are the defaults**, and that is a fine answer to *which would you use.*

### The whole answer, in one minute

> "Full fine-tuning needs about 16 bytes per parameter, mostly gradients and optimiser state, and produces a whole new model per task. LoRA freezes the base and learns each weight update as the product of two thin matrices of rank around 16, so under 1% of parameters are trained, it fits on one GPU and the output is tens of megabytes. Many adapters can be served on one base and batched together. QLoRA also quantises the frozen base to 4 bits. It's ideal for style and narrow tasks, and less suited to teaching a lot of new capability."

### Reading the diagram

The complete picture, from **input x** to **one base model, 400 adapters hot-swapped.** Annotate it with this step's four decisions: **where does rank appear, which box gets quantised in QLoRA, which boxes disappear if you merge and which box becomes impossible to share once you have?**

### What an interviewer will push on

*"What's QLoRA, and when would you merge an adapter?"* QLoRA keeps the frozen base in 4-bit precision during training and learns LoRA adapters in higher precision, which lets a 70B model be tuned on a single large GPU at some cost in speed. I'd merge when serving one variant at high traffic, to remove the adapter overhead, and keep adapters separate when serving many variants or needing quick rollback.

> **New words**
> - **QLoRA:** LoRA training on top of a base model stored in 4-bit precision.
> - **Merging:** adding the trained low-rank update into the base weights to produce a single ordinary model.
> - **Chat template:** the exact formatting of roles and special tokens that a chat model expects.

### Check yourself

**1. A LoRA model scores well in training and produces rambling output in production. The serving code builds prompts by concatenating strings. What do you suspect?**
A chat template mismatch: the prompt format at inference differs from the one used in training.

**2. You serve one fine-tuned classifier at 800 requests per second and will never need another variant. Merge or keep separate?**
Merge. There is no benefit from switching, and merging removes the extra computation per request.

**3. A team wants to make an English-only model fluent in Kashmiri using LoRA with rank 8. What would you caution?**
That is a large change in capability, which a low-rank update is poorly suited to. Expect to need full fine-tuning or continued pretraining, or a base model that already knows the language.
