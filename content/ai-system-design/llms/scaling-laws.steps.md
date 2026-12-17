## 1
### Would you sign this cheque?

You run an AI lab. A researcher comes to you and says:

> *"I'd like ₹80 crore to train one model. It will take two months. We won't know whether it's any good until it's finished."*

No sane person approves that. And yet labs approve exactly this, repeatedly. **The reason they can is a surprising empirical fact: how good the model will be is largely predictable before it is trained.**

That fact is called a **scaling law**, and this lesson is about what it says and how to use it.

### What was found

Researchers did a very unglamorous experiment. **They trained the same kind of model many times, at many sizes, and plotted the final loss.** (Loss, from the training lesson: how wrong the model is at predicting the next token. Lower is better.)

One might expect a mess. What they got, in work by Kaplan and colleagues in 2020 and confirmed many times since, was this:

```
loss
  │ ●
  │
  │     ●
  │
  │         ●
  │
  │             ●
  │                 ●
  │                     ●
  │                         ●
  └──────────────────────────────▶  compute
    10¹⁸  10¹⁹  10²⁰  10²¹  10²²    (each step is 10×)
```

**The points fall on a line**, when compute is drawn on a logarithmic axis. Spend ten times as much and the loss drops by a regular amount. Ten times again, and it drops by about the same proportion again. It holds over many orders of magnitude.

### Three things you can turn up

The same shape appears for each of three quantities:

| | What it is | Symbol |
|---|---|:---:|
| **Parameters** | How big the model is | **N** |
| **Data** | How many tokens it is trained on | **D** |
| **Compute** | How many operations training uses, roughly 6 × N × D | **C** |

More of any of them lowers the loss, **as long as the others aren't the bottleneck.** A giant model trained on one book learns one book. A tiny model trained on the internet fills up.

### What "power law" means

The name for this shape is a **power law**, and it is less frightening than it sounds. It says:

> **Multiplying the input by a fixed factor multiplies the (reducible) loss by a fixed factor.**

A concrete version, with illustrative numbers. Suppose every 10× in compute removes 20% of the remaining reducible loss:

```
compute     reducible loss
    1×          1.00
   10×          0.80
  100×          0.64
1,000×          0.51
10,000×         0.41
```

Read down it and notice the two halves of the message:

- **It keeps working.** There is no sudden wall in that range
- **It gets very expensive.** The first 10× of spending bought 0.20. **The last 10×, which cost a thousand times as much money, bought 0.10**

Those are diminishing returns, of a very regular kind. Both halves drive industry behaviour: the first is why labs keep building larger clusters, and the second is why the clusters have to be so enormous.

### And there is a floor

One more term. Text is partly unpredictable. *My phone number is ____* cannot be guessed by any model, however good. So the loss approaches some minimum above zero, **the irreducible loss.** A common way to write the whole law:

```
loss  =  E   +   A / N^α   +   B / D^β
         │          │            │
       floor     shrinks      shrinks
                with size    with data
```

You won't be asked to derive it. You should be able to read it: **a floor, plus a penalty for the model being too small, plus a penalty for having too little data.** Look closely and you'll see that it already contains the next step's lesson: if you grow N forever and leave D alone, the last term doesn't move.

### This is how the cheque gets signed

Now the practical use. **Fit the curve on cheap runs, and extend it to the expensive one.**

```python
import numpy as np

# five small runs: (FLOPs, final loss minus the floor)
c = np.array([1e18, 1e19, 1e20, 1e21, 1e22])
l = np.array([1.62, 1.29, 1.04, 0.83, 0.66])

slope, icept = np.polyfit(np.log10(c), np.log10(l), 1)

big = 1e24
10 ** (icept + slope * np.log10(big))    # 0.43
```

The five small runs might cost $200,000 between them. **They predict the loss of a $20 million run**, often to within a few percent. So the conversation with the board becomes: *here is the line, here is where this budget lands on it.*

It is also a diagnostic. **If the big run comes in well above the line, something is wrong**: a bug, bad data or an unstable optimiser. Teams find problems this way.

### What it doesn't predict

An important caveat, and a good one to volunteer. **The law predicts loss. Your users don't experience loss.** They experience whether the model can fix their bug.

A smooth fall in loss can correspond to a jump in a particular skill. If a task needs ten steps all done correctly, then going from 80% to 95% per step takes the task from **11% success to 60% success.** So capabilities can appear to arrive suddenly, even while the underlying curve is smooth. You still have to run evals on the tasks you care about.

### Reading the diagram

One chart: **loss against compute, on a log scale.** Say what the straight line means in a sentence without using the word *logarithm.* Then look at the metrics: **1B parameters, 20B tokens, loss 2.6, serving cost low.** The remaining steps will move all four, and it is worth watching the last one, since it is the one a product pays for every day.

### What an interviewer will push on

*"What are scaling laws and why do they matter?"* Empirically, pretraining loss falls as a power law in parameters, data and compute, down to an irreducible floor. That lets you fit on small runs and forecast a large run before funding it, and it guides how to split a compute budget. They predict loss, so downstream capability still has to be measured with evals.

> **New words**
> - **Scaling law:** an empirical relationship between a model's loss and its size, data or training compute.
> - **Power law:** a relationship in which multiplying one quantity by a constant multiplies the other by a constant.
> - **Irreducible loss:** the part of the loss that no model can remove, because the data is inherently unpredictable.

### Check yourself

**1. Each 10× of compute removes 20% of the reducible loss. If it is 1.0 now, what is it after 100× more compute?**
0.64.

**2. A very large model is trained on a very small dataset. Will adding parameters help?**
Little. The data term is the bottleneck, so more tokens are needed.

## 2
### One budget, two ways to spend it

The cheque is signed. You have a fixed amount of compute. Now a more interesting question appears, and it was worth billions of dollars to get right.

Compute is **6 × N × D.** So for a given budget, **the product of model size and tokens is fixed.** You can buy a bigger model and feed it less, or a smaller model and feed it more.

```
same budget, four ways to spend it

  280B parameters  ×   300B tokens
  140B parameters  ×   600B tokens
   70B parameters  ×  1.2T  tokens
   35B parameters  ×  2.4T  tokens
```

Multiply any row. **Same number, same bill.** Which one gives the best model?

### Think about students first

You have 1,000 hours to prepare someone for an exam. Would you rather:

- Find **a genius** and give them ten hours with the textbook, or
- Take **a solid student** and give them all the time they need to work through it properly

There is obviously a balance. A genius who has read one chapter fails. A weak student with infinite time hits their limit. **The same is true here**: too big and under-fed, or too small and over-fed, and both waste the budget.

### The answer that changed the field

Early on, the belief was that size was the thing, and models were made as large as possible and trained on relatively little. **GPT-3 had 175 billion parameters and saw 300 billion tokens: under 2 tokens per parameter.**

In 2022, a team at DeepMind tested this properly, with over 400 training runs, and found that **everyone had been getting the split badly wrong.** For the best loss from a given budget, size and data should grow together, at roughly

> **about 20 tokens for every parameter.**

To prove it, they trained a model called **Chinchilla** and compared it with their own earlier model, **Gopher**, at about the same compute:

| | **Gopher** | **Chinchilla** |
|---|---:|---:|
| Parameters | 280B | **70B** |
| Training tokens | 300B | **1.4T** |
| Tokens per parameter | ~1 | **20** |
| Training compute | About the same | About the same |
| Benchmark results | Worse | **Better, across nearly all of them** |
| **Cost to serve** | 4× | **1×** |

Read the last two rows together. **A quarter of the size, better, and a quarter of the cost to run, for the same training bill.** It is one of the more valuable results in the field.

### Why both have to grow

The formula from the previous step explains it:

```
loss  =  E   +   A / N^α   +   B / D^β
                 too small     too little data
```

Gopher had made the first penalty tiny and left the second one huge. **Moving compute from the first to the second reduced the total.** At the optimum, giving a bit more to either term helps equally, and that turns out to happen near 20 tokens per parameter.

### Use it to plan a run

You can now do a complete planning exercise in a minute. ***"We have 10²³ FLOPs. What should we train?"***

Two equations:

```
6 × N × D  =  10²³      the budget
D          =  20 × N    the Chinchilla ratio
```

Substitute:

```
6 × N × 20N  =  10²³
120 N²       =  10²³
N²           =  8.3 × 10²⁰
N            ≈  2.9 × 10¹⁰    →  about 29B parameters
D            =  20 × N        →  about 580B tokens
```

**A 29 billion parameter model on roughly 580 billion tokens.** In code:

```python
def compute_optimal(flops, ratio=20):
    n = (flops / (6 * ratio)) ** 0.5
    return n, ratio * n

n, d = compute_optimal(1e23)
# 2.9e10 params, 5.8e11 tokens
```

### The square root

The callout on this step falls straight out of that algebra. N appears **squared** in `120 N²`. So:

> **If you double the compute, grow parameters by √2 and tokens by √2**, about 1.41× each.

| Compute | Parameters | Tokens |
|---:|---:|---:|
| 10²³ | 29B | 580B |
| 2 × 10²³ | 41B | 820B |
| 4 × 10²³ | 58B | 1.2T |
| **100 × 10²³** | **290B** | **5.8T** |

The last row is worth a look. **100 times the compute gives a model only 10 times bigger**, because the other factor of 10 went into data.

### How firmly to hold the number

Say *roughly 20* and mean the roughly. Later studies got somewhat different ratios depending on data quality, architecture and how things were counted. **What has held up is the principle**: size and data scale together, and a large model trained on little data is a waste.

And notice what the question was. **Best loss for a given *training* budget.** It didn't ask what happens after training, when a hundred million people start using the thing. That changes the answer considerably, and it is step 4.

### Reading the diagram

Two boxes: **under-trained** and **compute-optimal.** Put Gopher in one and Chinchilla in the other, with their two numbers each. Then read the metrics: **70B parameters, 1.4T tokens, loss 1.94, serving cost medium.** Check the ratio yourself: 1.4T ÷ 70B.

### What an interviewer will push on

*"You have a fixed compute budget for pretraining. How do you choose model size?"* Use compute ≈ 6ND with roughly 20 tokens per parameter as the compute-optimal starting point, so both scale with the square root of the budget. Then adjust for deployment: if the model will serve heavy traffic, I'd deliberately choose a smaller model and train it on far more tokens.

> **New words**
> - **Compute-optimal:** the split of model size and training tokens that gives the lowest loss for a fixed training budget.
> - **Chinchilla ratio:** the rule of thumb of about 20 training tokens per parameter.
> - **Under-trained:** a model that has seen too few tokens for its size.

### Check yourself

**1. Roughly how many tokens would be compute-optimal for a 13B-parameter model?**
About 260 billion.

**2. Your compute budget quadruples. By what factor should the compute-optimal model grow?**
By 2, the square root of 4. The tokens also double.

## 3
### There is only one internet

Take the rule from the previous step and keep following it. Each bigger model wants proportionally more data. **So how much data is there?**

### Do the subtraction

What a compute-optimal model wants, at 20 tokens per parameter:

```
model       tokens wanted
  7B           140 billion
 70B           1.4 trillion
400B           8   trillion
  2T          40   trillion
 10T         200   trillion
```

And what exists. Estimates vary, **but the stock of public, human-written text that is good enough to train on is commonly put in the tens of trillions of tokens**, and leading open models have already trained on about 15 trillion.

Put the two lists side by side. **Two or three more steps of growth and the requirement is larger than the supply.** And unlike GPUs, you can't order more. People write at the speed that people write.

This is what is meant by **the data wall.**

### "But the web is enormous"

It is a fair objection, and it is worth seeing where the text goes. Recall the funnel from the pretraining lesson:

```
everything crawled                      ████████████████████  100%
after removing markup and boilerplate   ██████████            ~50%
after deduplication                     █████                 ~25%
after quality filtering                 ██                    ~10%
```

Most of the web is copies and junk. And a great deal of the best text, in private email, company wikis, paywalled journals and messaging apps, **was never available to crawl.**

For some slices it is much tighter. **There is a great deal of good English. There is far less good Telugu, or Assamese.** A lab building for Indian languages hits the wall at a tiny fraction of the scale.

### What teams do about it

There are five main responses, and each has a limit worth knowing.

**1. Read the good data more than once.**

A student benefits from a second read of a good textbook. So does a model. Research on this found that **repeating data up to about four times is nearly as good as having new data.** After that, the returns fall away quickly and memorisation sets in.

```
passes over the same data    value of the pass
          1                  full
          2 – 4              nearly full
          5 – 15             fading
         40                  close to nothing
```

**2. Recover data that was thrown away or locked up.** Better extraction from PDFs, transcribing audio and video, OCR on digitised books and **licensing**: the deals between AI labs and publishers or forums are this. The limit is cost and rights.

**3. Generate it, and verify it.** Have a strong model write new problems and solutions, **and keep only what passes a check.**

```
generate 1,000 Python problems with solutions
        │
        ▼
run each solution against its tests
        │
        ├── 620 pass  ──▶  keep as training data
        └── 380 fail  ──▶  discard
```

This works very well **where there is a verifier**: code, maths. The verifier is what stops it from being a model teaching itself its own mistakes. Where nothing can check the output, there is a real risk, called **model collapse**: train repeatedly on unfiltered model output and the rare, interesting parts of the distribution disappear, generation by generation. It is like photocopying a photocopy.

**4. Get more from each token.** Better filtering, better mixes and ending training on the highest quality data. **A trillion excellent tokens can beat three trillion mediocre ones.** A lot of recent progress is quietly this.

**5. Scale something else.** If pretraining data is the constraint, put the compute where data isn't needed in the same way: **reinforcement learning** on verifiable problems, where the model generates its own attempts, and **more thinking at inference time**, which is step 5. Much of the improvement in models since 2024 has come from these.

### Side by side

| Response | Works well for | Runs out when |
|---|---|---|
| Repeat | Small, excellent sources | ~4 passes |
| Recover and license | Books, speech, specialised domains | Money and rights |
| **Synthetic + verify** | **Code, maths, structured tasks** | **There is no verifier** |
| Better filtering | Everything | You've kept only the best and there is still not enough |
| RL and test-time compute | Reasoning tasks | Tasks without a clear reward, and inference cost |

### The version of this you will actually face

You will probably not run out of internet. **You will run into the same wall, much sooner, with your own data.**

A lender wants a model that reads Hindi loan applications. They have 40,000 labelled ones. They won't get 4 million by wishing. The same list applies, scaled down: **reuse carefully, recover what's sitting in PDFs, generate variants and check them, clean the labels and use a pretrained model so that less data is needed.**

So when an interviewer asks *"and what if we don't have enough data?"*, you have a structured answer, and it is this step.

### Reading the diagram

**Tokens needed** is set against **good public text**, with **synthetic data, generate + verify**, feeding in along an edge labelled **top up.** Read the word *verify* in that box and explain why it is there. Then look at the metrics, **400B parameters and 15T tokens**, and compute what Chinchilla would ask for. Compare.

### What an interviewer will push on

*"Can we just keep scaling pretraining?"* Compute-optimal scaling needs tokens in proportion to parameters, and the stock of high-quality public text is finite, within a small factor of what frontier runs already use. Mitigations are limited repetition, licensing, verified synthetic data and better filtering, and a lot of the marginal compute has moved to RL and test-time reasoning.

> **New words**
> - **Data wall:** the limit on further scaling imposed by the finite supply of high-quality training text.
> - **Epoch:** one full pass over a training dataset.
> - **Synthetic data:** training data generated by a model or program.
> - **Model collapse:** degradation from training repeatedly on model-generated data without filtering.

### Check yourself

**1. How many tokens would a compute-optimal 1-trillion-parameter model want?**
About 20 trillion.

**2. Why is synthetic data more trustworthy for code than for medical advice?**
Generated code can be run against tests automatically, so wrong examples are filtered out. There is no equivalent cheap, reliable check for medical advice.

## 4
### The bill that comes every day

Chinchilla answered this question: *for a fixed amount of training compute, what model is best?*

Now imagine you are the one shipping a product. A grocery delivery app with an assistant that handles **5 million conversations a day.** Is that your question?

It isn't. **You pay to train the model once. You pay to run it every single day, for years.**

### Price both halves

Running a model costs roughly **2 operations per parameter for every token.** So serving cost scales with model size, directly: **a model twice as big costs about twice as much for every answer it ever gives.**

Let's compare two models that reach about the same quality:

- **A**: 70B parameters, trained compute-optimally on 1.4T tokens
- **B**: 8B parameters, **deliberately trained far past optimal**, on 15T tokens

The training bills, with 6 × N × D, at about $1.75 per 10¹⁸ FLOPs:

```
A   6 × 70B × 1.4T  =  5.9 × 10²³   →   about $1.0 million
B   6 ×  8B × 15T   =  7.2 × 10²³   →   about $1.3 million
```

B costs a bit more to train. Now serve them. 5 million conversations a day, 1,000 tokens each, so 5 billion tokens a day. Say A costs $1.20 per million tokens to serve and B costs $0.15:

```
per day
A   5,000M tokens × $1.20  =  $6,000
B   5,000M tokens × $0.15  =  $  750

per year
A   $2.2 million
B   $0.27 million
```

And the totals:

| | **A: 70B, optimal** | **B: 8B, over-trained** |
|---|---:|---:|
| Training, once | $1.0M | $1.3M |
| Serving, year 1 | $2.2M | $0.27M |
| Serving, year 2 | $2.2M | $0.27M |
| **Two-year total** | **$5.4M** | **$1.84M** |

**B spent an extra $300,000 once and saved $3.5 million.** It paid for itself in about eight weeks.

### Where is the break-even?

The general shape is worth having as a picture:

```
total cost
   │                                      ╱   70B
   │                                  ╱
   │                              ╱
   │                          ╱
   │                      ╱              ____----  8B
   │                  ╱        ____-----‾‾
   │              ╱  ___----‾‾‾
   │          ╳‾‾‾‾‾
   │ ____-‾╱
   │     ╱
   └────────╳────────────────────────────▶  tokens served
        break-even
```

The small model starts higher and climbs slowly. **To the left of the crossing, the compute-optimal model wins. To the right, the over-trained one does.** For a research model that will be run a thousand times, take the first. For anything with real users, you are far to the right.

### And this is what the industry does

It explains a fact that otherwise looks like people ignoring a famous paper. **Llama 3's 8B model was trained on 15 trillion tokens: about 1,900 tokens per parameter, or nearly a hundred times the Chinchilla ratio.**

Loss kept improving all the way. It was inefficient as training and excellent as a product decision. Training this way is called **over-training**, and it is now the norm for models meant to be deployed.

### Money isn't the only thing that improves

The smaller model wins on several other axes a product cares about:

| | 70B | 8B |
|---|---|---|
| Memory for weights, 16-bit | 140 GB, **two or more GPUs** | **16 GB, one modest GPU** |
| Speed of generation | ~30 tokens/s | **~150 tokens/s** |
| Fine-tuning it | A project | **An afternoon** |
| Runs on a laptop or phone | No | **Plausibly, once quantised** |

For an autocomplete feature that must respond in 300 ms, **the 70B model isn't an expensive option. It isn't an option.**

### When the big model is still right

The argument has limits. **There are things a small model can't do however long you train it**: hard multi-step reasoning, broad factual knowledge, subtle instructions. Over-training improves a small model. It doesn't make it a large one.

And if traffic is low, the arithmetic reverses. An internal legal tool used 200 times a day, where a wrong answer is costly, **should use the best model available.** Serving cost is a rounding error.

### A common third option: both

There is a standard way to get the quality of a large model into the cost of a small one. **Use the big model to produce training data for the small one.** Have the 70B model answer 500,000 of your actual queries, filter the answers and fine-tune the 8B on them. This is **distillation**, and it has a lesson later.

### How to answer the question

The callout says it: when asked *big model or small model?*, **talk about total cost.** A good answer has four beats:

1. **Volume**: *"How many tokens a day will this serve?"*
2. **Latency**: *"Is there a response-time target that rules anything out?"*
3. **Quality floor**: *"I'd check on an eval set whether the small model is good enough for this task"*
4. **The arithmetic**: *"At 5 billion tokens a day the difference is about $5,000 a day, so it's worth significant effort to make the small one work"*

### Reading the diagram

On the left, **training, paid once.** In the middle, **8B model, over-trained.** On the right, **billions of calls**, with the edge labelled **cheap per call.** The picture is the argument: **a cost on the left is paid once and a cost on the right is multiplied.** Check the metrics, 8B and 15T, and compute the tokens per parameter.

### What an interviewer will push on

*"Chinchilla says 20 tokens per parameter. Why was Llama 3 8B trained on 15T tokens?"* Chinchilla minimises loss for a fixed training budget and ignores inference. When a model will serve huge volumes, lifetime cost is dominated by serving, which scales with parameters, so it's cheaper to spend extra training compute making a smaller model better. It also improves latency and hardware requirements.

> **New words**
> - **Over-training:** training a model on far more tokens than is compute-optimal, to get more quality at a given size.
> - **Inference cost:** the cost of running a trained model, roughly proportional to parameters per token.
> - **Distillation:** training a smaller model on the outputs of a larger one.

### Check yourself

**1. Model X costs $500k more to train than model Y and $2,000 a day less to serve, at equal quality. After how long is X cheaper overall?**
After 250 days.

**2. An internal tool is used 100 times a day by lawyers. Would you spend two months making an 8B model good enough for it?**
Probably not. At that volume serving cost is negligible, so a strong large model through an API is cheaper overall and better.

## 5
### The third dial

Ask a capable person this and give them **two seconds**:

> A train leaves Bengaluru at 6:40 and reaches Mysuru at 9:15. It halts for 8 minutes at Mandya. How long was it actually moving?

They'll guess, and often get it wrong. Give the same person **thirty seconds and a pencil**, and they'll get it right: 2 hours 35 minutes, less 8, is 2 hours 27.

**Same person, same knowledge. More time to work produced a better answer.** For a long time, language models had only the two-second mode. It turns out that they have the other one too.

### Two dials, then three

Everything so far in this lesson has been about spending compute **before** the model is released:

1. **A bigger model**
2. **More training data**

The third dial is spending compute **while answering a question.** It is called **test-time compute**, or inference-time compute, and it follows a scaling curve of its own: **on hard problems, accuracy keeps rising as you let the model spend more tokens.**

```
accuracy on hard maths problems (illustrative)

  90% │                                    ●
      │                          ●
  75% │                ●
      │
  60% │       ●
      │
  40% │  ●
      └──────────────────────────────────────▶  tokens per problem
        500   2k        8k      32k    128k    (log scale)
```

Notice the axis. **Logarithmic again**: each step is 4× the tokens, for a similar gain.

### Four ways to spend it

**1. Let it think.** Have the model write out its working before the answer. Each token it writes becomes input to the tokens after it, so **the working acts as scratch paper.** A model trained for this, a reasoning model, will use thousands of tokens.

```
without:  "2 hours 35 minutes"                     8 tokens   ✗

with:     "6:40 to 9:15 is 2h 35m. The 8-minute
           halt isn't moving time. 2h 35m - 8m
           = 2h 27m."                             45 tokens   ✓
```

**2. Ask several times and vote.** Sample the answer five times, and take the most common. This is **self-consistency**, and it works because there are usually many ways to be wrong and one way to be right.

```python
from collections import Counter

def vote(model, question, n=5):
    answers = [model.answer(question) for _ in range(n)]
    return Counter(answers).most_common(1)[0][0]

# ['2h 27m', '2h 35m', '2h 27m', '2h 27m', '2h 43m']
#  → '2h 27m'
```

You can compute what it buys. If one sample is right 70% of the time, a majority of five is right **about 84%** of the time. Cost: 5×. Latency: about 1×, if you run them in parallel.

**3. Generate several and pick with a checker.** When the answer can be tested, don't vote. **Write five solutions, run the tests on each and return one that passes.** This is **best-of-n**, and with a good verifier it is very strong: if each attempt has a 40% chance, at least one of five succeeds **92%** of the time, since `1 − 0.6⁵ = 0.92`.

**4. Check and revise.** Let the model run its code, see the error and fix it, in a loop. This is most of what a coding agent is.

### Choosing among them

| Method | Cost | Added latency | Needs | Good for |
|---|:---:|:---:|---|---|
| Think longer | 3 – 20× | **High**: tokens are sequential | A reasoning model helps | Maths, planning, tricky logic |
| Vote | n× | **Low**, in parallel | Answers you can compare | Classification, short answers |
| **Best-of-n** | n× | Low, in parallel | **A verifier** | **Code, SQL, anything testable** |
| Check and revise | Varies | **High**: rounds are sequential | Tools and feedback | Agents, multi-step work |

### It can substitute for size

There is a striking trade available here. **On problems with checkable answers, a smaller model given more attempts can match a much larger model given one.**

```
                         success   cost per problem
large model, 1 attempt     78%        $0.060
small model, 1 attempt     45%        $0.004
small model, 5 + tests     95%*       $0.020

* 1 - 0.55⁵, assuming independent attempts and tests
  that catch every wrong answer. Reality is a bit lower.
```

It doesn't work for everything. **If the model doesn't know a fact, asking it five times gets you five inventions.** Test-time compute improves reasoning with what the model has. It doesn't add knowledge.

### It doesn't help with easy things

The other limit is the one that matters for product design. **A question that is already answered correctly in one pass gains nothing from thinking.**

*"What are your opening hours?"* with 8,000 tokens of reasoning is the same answer, **twenty times the price, forty seconds later.**

So the right architecture is usually a **router**:

```
request
   │
   ▼
┌─────────┐   "where is my order?"
│ router  │ ────────────────────────▶  fast model, no thinking
└─────────┘                              ~1 s     ~$0.002
   │
   │   "I was charged twice, refunded once, and my
   │    coupon wasn't applied. What am I owed?"
   └─────────────────────────────────▶  reasoning model
                                        ~15 s    ~$0.040
```

Say 90% of traffic is easy. The blended cost is `0.9 × $0.002 + 0.1 × $0.040 = $0.0058`, **against $0.040 for sending everything to the reasoning model.** About 7× cheaper, with the hard questions still handled well.

### What this changes about system design

This is the reason the step belongs in a system design course. **In a conventional service, latency and cost per request are roughly properties of the service. With test-time compute, they are parameters.** You choose them per request.

So new questions belong in the design review:

- **What is the thinking budget**, per request and per user?
- **What does the user see while it thinks?** A 20-second spinner needs a progress state
- **What happens at the budget?** Return the best answer so far, or fall back
- **What is the timeout upstream?** A gateway with a 30-second limit will kill a 45-second reasoning call
- **How do we stop abuse?** An endpoint where one request can cost 100× another needs per-user spend limits

### The whole answer, in one minute

> "Scaling laws say loss falls as a power law in parameters, data and compute, which lets you forecast a big run from small ones. For a fixed training budget, size and data should grow together, at roughly 20 tokens per parameter. High-quality text is finite, so teams lean on filtering, verified synthetic data and RL. Deployed models are deliberately over-trained and small, because serving cost dominates over their lifetime. And there's a third axis, test-time compute: thinking longer, voting or best-of-n with a verifier, which I'd route only to the requests that need it."

### Reading the diagram

A **router** sends **easy** requests to **fast mode, few tokens**, and **hard** ones to **deep thinking, 10× tokens**, and both lead to the **answer.** Take five requests a user might send to an app you know, and route each. Then read the last metric, serving cost: **tunable**, where every earlier step had a fixed value, and say who does the tuning.

### What an interviewer will push on

*"How would you improve accuracy on hard requests without training anything?"* Spend more compute at inference: a reasoning model or longer thinking, self-consistency for short answers, best-of-n with a verifier where outputs are testable or a check-and-revise loop with tools. I'd route only hard requests there, set token and time budgets and measure accuracy against cost and p95 latency.

> **New words**
> - **Test-time compute:** computation spent while answering a request, as opposed to during training.
> - **Self-consistency:** sampling several answers and taking the most common.
> - **Best-of-n:** generating n candidates and selecting one with a verifier or scorer.
> - **Router:** a component that decides which model or setting handles each request.

### Check yourself

**1. Each attempt at a coding task passes the tests 30% of the time. What is the chance that at least one of four independent attempts passes?**
About 76%: 1 − 0.7⁴.

**2. A support bot misses facts that aren't in its training data. Will enabling extended thinking fix it?**
No. Thinking improves reasoning over what the model has. Missing facts need retrieval or a tool.

**3. After switching all traffic to a reasoning model, requests behind your API gateway start failing at exactly 30 seconds. Why?**
Thinking made some responses take longer than the gateway's timeout. Route fewer requests there, set a thinking budget, stream or raise the timeout.
