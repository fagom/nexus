## 1
### It doesn't fit

A hospital chain in Kerala wants a model that turns doctors' dictated notes into structured discharge summaries. **Patient data can't leave their premises**, so an API is out. They choose a good open model with 70 billion parameters, and they have budget for a server with one 80 GB GPU.

The first thing that happens when they try to start it is this:

```
torch.OutOfMemoryError: CUDA out of memory.
```

Before reading on, see whether you can predict that with arithmetic.

### How big is a model?

A model is a very large list of numbers: its weights. So its size in memory is two things multiplied together.

```
size  =  how many numbers  ×  how big each number is
      =  parameters        ×  bytes per parameter
```

Models are normally distributed in a 16-bit format called **BF16**, and 16 bits is 2 bytes.

```
70,000,000,000 parameters × 2 bytes  =  140 GB
```

**140 GB of weights, and the GPU has 80.** It isn't close, and we haven't allowed anything for the KV cache that every request needs, or for the engine's own buffers.

### The rule of thumb

It is worth carrying around, because you will use it in conversations constantly:

> **In 16-bit, a model needs about 2 GB of memory per billion parameters.**

| Model | Weights in 16-bit | Fits on |
|---:|---:|---|
| 1B | 2 GB | A phone, tightly |
| 8B | 16 GB | A good gaming GPU |
| 30B | 60 GB | One 80 GB GPU, with little room |
| **70B** | **140 GB** | **Two 80 GB GPUs at the very least** |
| 400B | 800 GB | More than one 8-GPU server |

### The options on the table

The hospital's engineer has four ways out, and it is worth weighing them, because quantisation is only one:

| Option | Cost | Problem |
|---|---|---|
| Buy a second or third GPU | ₹25 lakh or more each | Not in this year's budget |
| Use a smaller model, 8B | Nothing | **It isn't good enough at their task. They tested it** |
| Offload weights to CPU memory | Nothing | **Unusably slow**: weights cross a slow link for every token |
| **Make each number smaller** | An afternoon | **Some loss of precision. How much?** |

The last option changes the second factor in the multiplication. **If each weight took 1 byte, the model would be 70 GB. If it took half a byte, 35 GB.** Storing a model's numbers in fewer bits is called **quantisation.**

### You already accept this trade elsewhere

A photo off your phone's sensor might be 40 MB raw. The JPEG you actually send your family is 3 MB. **It has thrown away precision that you don't miss.** Push the compression too far and faces turn blocky.

Music is the same, and so is video. **The questions are always the same two: how far can you go before it matters, and how would you know?** They are steps 3 and 4 of this lesson.

### It isn't only about fitting

Before we start, one more motivation, because it surprises people. Recall that generating a token is **limited by how fast the weights can be read from memory.**

```
memory bandwidth of the GPU      3.35 TB/s

reading 140 GB   (16-bit)        42 ms  per token
reading  70 GB   ( 8-bit)        21 ms  per token
reading  35 GB   ( 4-bit)        10 ms  per token
```

**Halve the bytes and generation gets close to twice as fast.** So even teams whose model fits perfectly well quantise it, to serve more tokens per rupee. In most optimisations, you give up speed for memory or the reverse. **Here you get both, and pay in precision.**

### Reading the diagram

One box: **70B in BF16, 140 GB.** Derive the 140 from the 70 and the BF16. Then do it for two other cases in your head: a 13B model in 16-bit, and this same 70B model at 1 byte per weight. If both come instantly, you're ready for the next step.

### What an interviewer will push on

*"How much GPU memory does it take to serve a 70B model?"* About 140 GB for the weights in FP16 or BF16, at 2 bytes per parameter, plus KV cache for the concurrent requests and some overhead. So at least two 80 GB GPUs, typically more. In FP8 the weights are about 70 GB and in INT4 about 35 to 40 GB, with a quality evaluation needed for each.

> **New words**
> - **Quantisation:** representing a model's numbers with fewer bits.
> - **BF16:** a 16-bit floating-point format, the usual format for distributing model weights.
> - **Precision:** how finely a numeric format can distinguish between nearby values.

### Check yourself

**1. How much memory do the weights of a 13B model need in 16-bit, and in 4-bit?**
About 26 GB and about 6.5 GB.

**2. A model fits comfortably on your GPU. Is there any reason to quantise it?**
Yes. Decoding is memory-bandwidth-bound, so fewer bytes per weight means faster generation and more room for KV cache.

## 2
### Rounding, done carefully

Here is the whole idea in one example that needs no maths.

A weighing scale at a vegetable market shows **1.4837 kg** of tomatoes. The vendor writes **1.5 kg** on the bag. Precision has been lost, the label is much shorter and **nobody's curry is affected.**

Quantising a model is doing this to seventy billion numbers. The craft is in choosing *how* to round.

### Do it by hand

Take eight weights from a real-looking row of a model:

```
[ 0.42, -1.37,  0.08,  0.91, -0.55,  1.20, -0.02,  0.66 ]
```

We want to store each in **8 bits.** A signed 8-bit integer can hold the whole numbers from **−127 to 127.** So we need a way to map these decimals onto those integers.

**Step 1. Find the largest absolute value.** It is 1.37.

**Step 2. Compute a scale** that maps 1.37 to 127.

```
scale = 1.37 / 127 = 0.0108
```

**Step 3. Divide each weight by the scale, and round to a whole number.**

```
 0.42 / 0.0108 =   38.9  →    39
-1.37 / 0.0108 = -127.0  →  -127
 0.08 / 0.0108 =    7.4  →     7
 0.91 / 0.0108 =   84.4  →    84
-0.55 / 0.0108 =  -51.0  →   -51
 1.20 / 0.0108 =  111.2  →   111
-0.02 / 0.0108 =   -1.9  →    -2
 0.66 / 0.0108 =   61.2  →    61
```

**Step 4. Store the integers, and the one scale.** That's it. Eight bytes and a scale, where there were sixteen bytes.

**To use them**, multiply back:

```
  39 × 0.0108 =  0.421     was  0.42
-127 × 0.0108 = -1.372     was -1.37
   7 × 0.0108 =  0.076     was  0.08
  84 × 0.0108 =  0.907     was  0.91
```

**Every value came back within about half a percent.** A network that computes its answer from millions of such numbers, with the small errors pointing in random directions, barely notices.

### In code

```python
import numpy as np

def quantise(w):
    scale = np.abs(w).max() / 127
    q = np.round(w / scale).astype(np.int8)
    return q, scale

def dequantise(q, scale):
    return q.astype(np.float32) * scale
```

That is genuinely the core of it. **Everything else is about handling the cases where this simple version goes wrong**, and there is one big one.

### The outlier problem

Change a single weight in our row. Replace 0.66 with **24.0.** Real models do this: a few weights and channels are far larger than the rest.

Now the largest value is 24, so:

```
scale = 24 / 127 = 0.189

 0.42 / 0.189 =  2.2  →   2   →  back:  0.378   was  0.42   10% off
-1.37 / 0.189 = -7.2  →  -7   →  back: -1.323   was -1.37
 0.08 / 0.189 =  0.4  →   0   →  back:  0       was  0.08   GONE
 0.91 / 0.189 =  4.8  →   5   →  back:  0.945   was  0.91
-0.02 / 0.189 = -0.1  →   0   →  back:  0       was -0.02   GONE
```

**One large value destroyed the other seven.** It stretched the scale so far that the ordinary weights are squeezed into a handful of integers, and some have become zero.

It is like drawing a bar chart of the salaries in an office and including the founder. **The axis goes up to ₹40 crore and everybody else is a flat line.**

### Fix 1: more scales

Don't use one scale for millions of weights. **Split them into small groups, commonly 128 weights, and give each group its own scale.** An outlier can then only damage its own group.

```python
def quantise_grouped(w, group=128):
    g = w.reshape(-1, group)
    scale = np.abs(g).max(axis=1, keepdims=True) / 127
    q = np.round(g / scale).astype(np.int8)
    return q, scale
```

The extra scales cost about 1% more memory, and buy a great deal of accuracy. You will see this called **per-group** or **per-channel** quantisation.

### Fix 2: find out what matters

The second idea is cleverer. **Not all weights matter equally.** Some are multiplied by inputs that are nearly always large, so an error in them changes the output a lot. Others hardly matter.

How do you know which is which? **Run some real data through the model and watch.** A few hundred representative examples, called a **calibration set**, are enough to measure which channels are important. Methods such as **GPTQ** and **AWQ** use this to choose scales, and to adjust the remaining weights so as to cancel out rounding errors in the important places.

For the hospital, the choice of calibration set matters: **512 de-identified discharge notes will protect what they care about far better than 512 paragraphs of Wikipedia.**

### Weights, activations or both

One last distinction, because it appears in the names you'll see. There are two kinds of numbers flowing in a model:

- **Weights** are fixed. They can be quantised once, in advance, at leisure
- **Activations** are computed for each request as it runs. Quantising them happens live, and they have worse outliers

Notation such as **W4A16** means weights in 4 bits and activations in 16. **W8A8** means both in 8, which allows the GPU to do the multiplication itself in 8-bit, and that is faster for large batches.

### Reading the diagram

The **70B in BF16** and a **calibration set of 512 samples** both feed the **quantiser**, whose label reads **per-group scales · outliers.** You can now explain all three: why there is a second input at all, what a per-group scale is and why outliers get a mention of their own.

### What an interviewer will push on

*"How does post-training quantisation work?"* Weights are mapped to a low-bit integer or float format with a scale factor, usually per channel or per group of weights so that outliers don't ruin the resolution for everything else. Methods like GPTQ and AWQ use a small calibration set to measure which weights matter and reduce the error there. No retraining is needed.

> **New words**
> - **Scale:** the factor relating a stored low-precision integer to the real value it represents.
> - **Outlier:** a value much larger in magnitude than the others, which stretches a shared scale.
> - **Calibration set:** sample inputs used to choose quantisation parameters.
> - **W8A8 / W4A16:** shorthand for the bit widths of weights (W) and activations (A).

### Check yourself

**1. A group of weights has a maximum absolute value of 0.635. What is the int8 scale, and what integer does 0.2 become?**
The scale is 0.005, and 0.2 becomes 40.

**2. Why does one very large weight harm the precision of all the others that share its scale?**
The scale must stretch to represent it, so the gaps between representable values grow and ordinary weights round to a few levels or to zero.

## 3
### How far down can you go?

The engineer at the hospital now knows how quantisation works. The practical question is **which format.** Open the page for any popular open model and you will find a dozen downloads: FP8, INT8, AWQ, GPTQ, Q4_K_M. It reduces to a small decision.

### The three levels that matter

Think of them as three points on one dial.

**16 bits: the original.** Every weight can take one of 65,536 values.

**8 bits: the safe cut.** 256 values per weight. Half the memory. On most models and most tasks, **the difference in output quality is very hard to detect.**

**4 bits: the aggressive cut.** **Sixteen values per weight.** It is slightly astonishing that this works at all, and with per-group scales and calibration it does. A quarter of the memory, and **now you can measure what you lost.**

It helps to see what 16 values looks like:

```
16-bit   ||||||||||||||||||||||||||||||||||||||||||||||||
         65,536 positions. effectively continuous

 8-bit   | | | | | | | | | | | | | | | | | | | | | | | |
         256 positions

 4-bit   |       |       |       |       |       |
         16 positions. every weight snaps to one of these
```

### FP8 and INT8 are both 8 bits

A source of confusion worth clearing up. **They use the same space differently.**

- **INT8** spaces its 256 values **evenly**, like marks on a ruler
- **FP8** spends some bits on an exponent, so its values are **dense near zero and sparse further out**

Model weights and activations are mostly small with occasional large values, **so FP8's shape suits them well.** It also has direct hardware support on recent data-centre GPUs such as the H100. If you have one, **FP8 is usually the first thing to try.**

### The hospital's numbers

For their 70B model, on the hardware they can get. Quality figures are illustrative of the typical pattern:

| | **BF16** | **FP8** | **INT4** |
|---|---:|---:|---:|
| Weights | 140 GB | **70 GB** | **38 GB** |
| Fits on one 80 GB GPU? | No | Barely, **no room for requests** | **Yes, with 40 GB for KV cache** |
| Tokens/s, one request | — | ~45 | ~75 |
| General benchmark | 100 | 99.5 | 97.5 |
| Arithmetic and dosage questions | 100 | 99 | **96** |
| Malayalam instructions | 100 | 99 | **93** |

(INT4 is 38 GB and not exactly 35 because of the scales and a few layers kept at higher precision.)

Read across the bottom three rows. **At FP8, nothing much happened. At INT4, the average looks fine at 97.5, and particular skills have dropped by 4 and 7 points.** Hold on to that. It is the subject of the next step.

### Which to choose

A decision order that works in practice:

```
Do you need to quantise at all?
│
├─ It fits, and speed and cost are fine        ──▶  stay at 16-bit
│
└─ You need it smaller or faster
   │
   ├─ Does 8-bit fit with room for KV cache?   ──▶  FP8 (or INT8)
   │                                                start here
   └─ Still doesn't fit
      │
      └─ INT4 with AWQ or GPTQ,                ──▶  and evaluate
         calibrated on your own data                carefully
```

For the hospital, FP8 doesn't fit on one card, so it is **INT4, or a second GPU.**

### Using it

With a standard serving engine, this is not a research project. Most popular models are already published in quantised form:

```bash
# FP8, quantised as it loads, on a supported GPU
vllm serve meta-llama/Llama-3.3-70B-Instruct \
  --quantization fp8 --tensor-parallel-size 2

# a pre-quantised 4-bit AWQ checkpoint, one GPU
vllm serve some-org/Llama-3.3-70B-Instruct-AWQ \
  --quantization awq --max-model-len 16384
```

And on a laptop, tools such as **Ollama** and **llama.cpp** use 4-bit formats by default. **If you have ever run a model locally, you have almost certainly run a quantised one.** `Q4_K_M` in a filename means roughly 4 bits, with a particular grouping scheme, medium variant.

### A big model in 4 bits, or a small one in 16?

A question that comes up, and a good one. You have 40 GB. You could run **a 70B model in 4-bit** or **a 17B model in 16-bit.** Both fit.

**The larger model at 4-bit nearly always wins.** Parameters buy more capability than precision does, down to about 4 bits. Below that, at 3 and 2 bits, quality falls off steeply and the rule stops holding.

### Below 4 bits, and training with it

For completeness:

- **2 and 3 bit** formats exist and are useful for squeezing a model onto a device. Expect obvious degradation
- **Quantisation-aware training** simulates the rounding *during* training, so the model learns weights that survive it. Much better quality at low bit widths, **at the price of a training run.** Some model makers release checkpoints made this way
- **QLoRA** fine-tunes small adapters on top of a frozen 4-bit model. You'll meet it in the fine-tuning module

### Reading the diagram

The quantiser now has two outputs: **FP8 W8A8, 70 GB · ~1.7× decode**, and **INT4 weights, 38 GB · −4% maths.** Each label states a gain and, explicitly or not, a cost. For each, say what you get, what you pay and one product where you'd choose it.

### What an interviewer will push on

*"Would you serve this model in FP8 or INT4?"* I'd start with FP8 if the hardware supports it: half the memory, faster decode and usually negligible quality loss. INT4 cuts memory to roughly a quarter and speeds up decode further, but regressions show up in maths, code and less common languages, so I'd use it when the memory constraint requires it and gate it on task-specific evals.

> **New words**
> - **FP8 / INT8:** 8-bit floating-point / 8-bit integer formats.
> - **INT4:** 4-bit integer weights, 16 levels per weight, used with per-group scales.
> - **GPTQ / AWQ:** widely used calibrated methods for 4-bit weight quantisation.
> - **Quantisation-aware training:** training with the quantisation simulated, so the model adapts to it.

### Check yourself

**1. You have a 24 GB GPU and a 30B model. Which precision could fit?**
4-bit, at roughly 16 to 18 GB, leaving some room for KV cache. 8-bit needs about 30 GB.

**2. With 40 GB available, would you usually prefer a 17B model in BF16 or a 70B model in INT4?**
The 70B in INT4. Down to about 4 bits, more parameters generally beats more precision, subject to an eval on your task.

## 4
### "It's only two and a half percent"

The hospital's engineer quantises the model to INT4. It fits on their GPU. They run the standard benchmark: **97.5% of the original score.** They try a dozen discharge notes and the summaries read beautifully. They write *"quantised, no meaningful quality loss"* in the ticket, and it ships.

Three weeks later, a nurse flags a summary. The dictation said:

> *Tab. metoprolol 12.5 mg twice daily*

The summary says:

> *Tab. metoprolol 125 mg twice daily*

**Ten times the dose.** The original model, given the same note, gets it right.

This last step is about how that happens with a 97.5% score, and what the engineer should have done on the afternoon before.

### Averages hide the thing you care about

A benchmark score is a mean over many kinds of question. **A small drop in the mean is compatible with a large drop in one part of it.** Break the same result down:

```
                              BF16   INT4   change
──────────────────────────────────────────────────
fluent prose                   96     96      0
medical terminology            93     92     -1
section structure              98     98      0
drug names                     95     93     -2
NUMBERS AND DOSES              97     84    -13   ◀──
Malayalam phrases in notes     88     79     -9   ◀──
──────────────────────────────────────────────────
overall, weighted              95     93     -2
```

**Overall: down two points. Doses: down thirteen.** And doses are a small share of the text and nearly all of the risk.

Reading the output didn't catch it either, and it is worth seeing why. **Fluency is the last thing to degrade.** A summary with a wrong dose reads exactly as well as one with a right dose.

### Where quantisation tends to hurt

The pattern is reasonably consistent, so you know where to look:

| Area | Why it is fragile |
|---|---|
| **Numbers and arithmetic** | One token wrong changes the value entirely |
| **Code** | One token wrong and it doesn't run, or runs differently |
| **Less common languages** | Less training data, so less redundancy in the weights that handle them |
| **Long contexts** | Small errors accumulate over thousands of tokens |
| **Strict formats and tool calls** | One wrong character breaks a JSON parser |
| **Rare facts** | Weakly stored associations are the first to go |

What these have in common: **little room for being approximately right.**

### Build the gate

So before a quantised model ships, it passes an evaluation that is **specific to the product and reported per category.** It is an afternoon's work.

**1. Collect cases**, 50 to 200 per category that matters, from real traffic. For the hospital: notes with doses, notes with Malayalam, long notes, notes with allergies.

**2. Write checks that code can run**, wherever possible.

```python
import re

DOSE = re.compile(r"(\d+(?:\.\d+)?)\s?(mg|mcg|g|ml|units)")

def doses_match(note, summary):
    return set(DOSE.findall(note)) == set(DOSE.findall(summary))
```

**3. Run both models on all of it, and compare per category.**

```python
LIMITS = {"doses": 0.0, "allergies": 0.0,
          "malayalam": 0.02, "structure": 0.02}

def gate(base, candidate):
    failures = []
    for cat, allowed in LIMITS.items():
        drop = base[cat] - candidate[cat]
        if drop > allowed:
            failures.append(f"{cat}: down {drop:.1%}")
    return failures

gate(bf16_scores, int4_scores)
# ['doses: down 13.0%', 'malayalam: down 9.0%']
```

**4. Decide the limits before you see the results.** For doses and allergies, the allowed drop is zero. If you set the threshold after looking, you will find a reason that 13% is acceptable.

### What to do when it fails

A failed gate isn't the end of the idea. In order of effort:

- **Recalibrate on in-domain data.** Calibrating on real discharge notes, including Malayalam and numeric-heavy ones, often recovers a good part of the loss
- **Keep sensitive layers in higher precision.** Mixed precision: most of the model in 4-bit and a few layers in 8 or 16
- **Use a milder format.** FP8 on two GPUs may be cheaper than the incident
- **Change the system around the model.** This one is underrated: **don't let the model retype doses at all.** Extract medication lines with code and insert them into the summary verbatim
- **Keep a human check** where an error can harm somebody. For a discharge summary, a clinician signs it off regardless of precision

For the hospital, the right answer was probably the last three together.

### It applies to more than quantisation

The callout on this step is **name the quality check, and not just the compression ratio**, and it generalises. The same gate belongs in front of:

- Switching to a smaller or newer model
- Enabling an 8-bit KV cache
- Fine-tuning
- A change of inference engine or version
- **A significant prompt change**

Each is a change to what the system outputs. **Build the eval once and it protects you through all of them.**

### How to say it in an interview

Compare two answers to *"how would you cut serving costs for this model?"*

> **Weaker**: "I'd quantise it to INT4, which cuts memory by 4×."

> **Stronger**: "I'd try FP8 first and then INT4. That roughly halves or quarters the weight memory and speeds up decode. Before shipping I'd gate it on per-category evals from our traffic, especially numeric and non-English cases, since averages hide regressions there, and I'd roll it out behind a flag so we can compare and revert."

The second contains the same technical fact, **and shows that you have been on call for the consequences.**

### The whole answer, in one minute

> "Quantisation stores weights, and sometimes activations, in fewer bits with per-group scale factors, calibrated on sample data to protect the weights that matter. A 70B model goes from 140 GB in BF16 to about 70 in FP8 and about 38 in INT4, and decoding speeds up because it's memory-bandwidth-bound. FP8 is usually close to lossless. INT4 can regress on numbers, code and less common languages while the average barely moves, so I'd gate it on per-category evals from real traffic, with zero tolerance on anything safety-critical, and ship it behind a flag."

### Reading the diagram

Both outputs, **FP8** and **INT4**, now flow into one more box: **eval gate, per-category regressions.** Nothing reaches production around it. Say what would be in that box for a product you know: three categories, how each is checked and how large a drop you would accept in each.

### What an interviewer will push on

*"We quantised to INT4 and the benchmark dropped by only 2%. Ship it?"* Not on that alone. An average can hide large drops in numeric accuracy, code, rare languages or long contexts. I'd run per-category evals on our own traffic with thresholds agreed in advance, read the diffs on failures and canary it behind a flag with a quick rollback path.

> **New words**
> - **Regression:** a case or category in which a new version performs worse than the old one.
> - **Eval gate:** a required evaluation that a change must pass before release.
> - **Mixed precision:** using different numeric precisions for different parts of a model.

### Check yourself

**1. A category makes up 5% of the eval set and its accuracy falls from 95% to 75% after quantisation. Everything else is unchanged. How much does the overall score move?**
One percentage point. That is why per-category reporting matters.

**2. A quantised model passes every category except JSON tool calls, where 6% of outputs no longer parse. Name a fix that doesn't involve changing the precision.**
Use schema-constrained decoding for the tool calls, so invalid tokens can't be generated, and re-run the gate.
