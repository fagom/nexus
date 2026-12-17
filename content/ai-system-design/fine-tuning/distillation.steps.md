## 1
### It works, and it's too expensive

A food delivery company in Bengaluru reads every customer complaint with a large language model. For each one, the model produces a small structured judgement:

```
"rider was 50 min late and the biryani was cold,
 third time this month from this place"

  ↓

{ "issue": "late_delivery",
  "secondary": "food_quality",
  "refund": "partial",
  "escalate": false,
  "repeat_complaint": true }
```

It is very good at this. It agrees with the company's best support agents 96% of the time. The head of support loves it. **The head of finance has some questions.**

```
complaints per day        400,000
cost per complaint        ₹0.90
                          ────────
per day                   ₹3.6 lakh
per month                 ₹1.08 crore

latency                   3.5 s
```

A crore a month, and three and a half seconds while a hungry person waits to hear whether they are getting their money back.

This lesson is about a standard way out of this position: **keep nearly all of the quality, at something like a tenth of the price.** It is called **distillation.**

### Notice what they are paying for

The model they call can write a sonnet about photosynthesis, debug Rust, translate Telugu poetry and explain the French Revolution. **Every one of its hundreds of billions of parameters is along for the ride on every call.**

And the task is: read forty words about a food order and fill in five fields.

It is like hiring a senior surgeon to take temperatures. They will do it flawlessly. **The question is how much of the surgeon the job needs.**

### The idea

Now think about how a hospital actually solves that. **The surgeon teaches.** A new nurse watches them assess two hundred patients, sees what they look at and what they conclude and after a few weeks can do that specific assessment very well, without ten years of medical school.

Distillation is exactly this:

> **Use the large, expensive model to produce thousands of examples of the task done well. Train a small, cheap model on those examples. Deploy the small one.**

The large model is called the **teacher** and the small one the **student.**

### Why this can possibly work

It should seem a little surprising that a model with a fiftieth of the parameters can match a much larger one. The resolution is in the word **task.**

**The student doesn't have to match the teacher. It has to match the teacher on food delivery complaints.** That is a tiny corner of what the teacher can do: a limited vocabulary, a dozen issue types and a fixed output. An 8-billion-parameter model has far more than enough capacity for it. What it lacked was being shown, a hundred thousand times, what this company means by *partial refund.*

### A little history

The idea predates LLMs. Hinton, Vinyals and Dean described it in 2015 as **knowledge distillation**: train a small network to match not just a large network's answer but **its probabilities over all the answers.**

The probabilities carry more information. Compare what a student can learn from each:

```
hard label     late_delivery

soft labels    late_delivery   0.71
               food_quality    0.24      ◀── "there's a second
               wrong_order     0.04          issue here"
               payment         0.01
```

The second says how confident the teacher was and what the near misses are. **With hosted LLM APIs you usually can't get the full distribution**, so what is commonly called distillation today is the simpler form: **generate the teacher's outputs as text and fine-tune the student on them.** That is the version this lesson builds.

### When it is worth considering

Four conditions, and you want all four:

| Condition | Here |
|---|:---:|
| **A large model already does the task well** | ✓ 96% agreement |
| **The task is narrow and stable** | ✓ Five fields, same every day |
| **Volume or latency makes the large model hurt** | ✓ 400k a day |
| **You have, or can get, lots of realistic inputs** | ✓ Two years of complaints |

Remove any one and the case weakens. **In particular, the first.** Distillation transfers a capability that exists. If the teacher gets the task wrong, you will get a fast, cheap model that gets it wrong.

### Do the cheap things first

It is also worth saying, before training anything, that there are faster savings: **try a smaller hosted model with the same prompt, turn on prompt caching and use the batch API for anything that isn't urgent.** An afternoon of that might halve the bill. Distillation is for when the remaining gap is still large enough to pay for a few weeks of work.

### Reading the diagram

One box: **teacher, big · reasoning · slow.** Each of those three words is a property you will trade on. Say which one the company wants to **keep** in the final system, which two it wants to **lose** and, for this task, roughly what each of the two is costing them today.

### What an interviewer will push on

*"What is model distillation and when would you use it?"* Training a smaller student model on outputs from a larger teacher so it reproduces the teacher's behaviour on a specific task. I'd use it when a large model already performs well on a narrow, stable task and cost or latency at volume is the problem. It won't exceed a bad teacher, and I'd exhaust cheaper options like caching and a smaller hosted model first.

> **New words**
> - **Distillation:** training a smaller model to imitate a larger one.
> - **Teacher / student:** the large model providing the examples and the small model learning from them.
> - **Soft labels:** a teacher's probabilities over possible outputs, as opposed to only its chosen output.

### Check yourself

**1. A team wants to distil a large model that is 62% accurate on their task into a small one to "improve accuracy". What do you say?**
The student learns from the teacher's outputs, so it will reproduce those errors. Fix the teacher's performance first, with a better prompt, retrieval or better labels.

**2. Why can an 8B model match a much larger one on complaint classification?**
It only has to match on a narrow task, which needs a small fraction of the large model's general capability.

## 2
### Put the teacher to work

A student needs textbooks. **This step is writing them**, and the interesting decisions are all about which questions to put to the teacher.

### A training example

What we are manufacturing is very plain. Pairs of *input* and *what the teacher said*:

```json
{
  "input": "ordered paneer got chicken. i am vegetarian. this is not ok",
  "output": {
    "issue": "wrong_order",
    "secondary": "dietary_violation",
    "refund": "full",
    "escalate": true,
    "repeat_complaint": false
  }
}
```

We want roughly 150,000 of them. Making one is an API call.

### Where the inputs come from

**Start with real ones.** The company has two years of complaints in a database, and nothing you could invent is as valuable. Real customers write `bhai order kaha hai 1 ghanta ho gya`, send only *"worst."*, paste an order id and nothing else and complain about three things in one breath. **That mess is the distribution the student will face.**

But sample with some thought. If you take 150,000 at random:

```
late_delivery        ████████████████████████  58%
food_quality         ████████                  19%
wrong_order          █████                     12%
payment              ███                        7%
everything else      █                          3.7%
allergy / safety     ▏                          0.3%   ◀── 450 examples
```

**The rarest category is the one where a mistake could put somebody in hospital.** So sample by category and oversample the rare, important ones:

```python
def sample(complaints, target):
    out = []
    for category, n in target.items():
        pool = [c for c in complaints if c.category == category]
        out += random.sample(pool, min(n, len(pool)))
    return out

inputs = sample(history, {
    "late_delivery": 35_000, "food_quality": 25_000,
    "wrong_order":   25_000, "payment":      15_000,
    "allergy_safety": 8_000, "other":        12_000,
})
```

### Fill the holes with synthetic ones

Some things will be too rare even so, or don't exist yet. The company is launching in Kerala next month and has almost no complaints in Malayalam.

**You can ask a model to write inputs too.** This is **synthetic data**, and the way to get useful variety is to vary the request deliberately:

```python
import itertools

issues = ["allergic reaction", "foreign object in food",
          "rider behaved badly"]
styles = ["angry, short", "polite, detailed",
          "Manglish, typos", "Malayalam script"]

for issue, style in itertools.product(issues, styles):
    ask(f"Write 40 different messages a food delivery "
        f"customer might send about: {issue}. "
        f"Style: {style}. Vary length, dish and situation. "
        f"One per line.")
```

Left to itself, a model asked for *"1,000 complaints"* produces the same eight complaints in slightly different words. **The grid is what creates diversity.** Keep synthetic examples a minority, and **don't put any in the test set**, which should be purely real.

### Ask the teacher properly

The teacher's prompt is where quality is won, and **there is no reason for it to be cheap or fast.** It runs once per example, offline. So give it everything you wouldn't put in a production prompt:

- **The full refund policy**, all four pages
- **Twenty worked examples** from the best support agents
- **Room to reason** before it answers. Let it think through *is this a dietary violation?*
- The strongest model you have access to

```python
TEACHER_PROMPT = f"""{refund_policy}

{worked_examples}

Read the complaint. Reason about what happened and what
the policy says. Then output the JSON.

Complaint: {{text}}"""
```

**Then keep only the final JSON as the training target**, or keep a short rationale if you want the student to reason too. The student won't see the four pages of policy. It will learn their effects from the examples.

### Run it as a batch job

150,000 calls is an ordinary data job, and it has no deadline. **Use the provider's batch API**, which is typically about half price in exchange for results within hours.

```
150,000 complaints × ₹1.40 (long prompt, reasoning)   ₹2.1 lakh
with the batch discount                               ₹1.05 lakh
```

**About one lakh, once.** Set against a bill of one crore a month.

### Before you send anything

Two checks that belong at this stage and are painful to retrofit:

- **Personal data.** Complaints contain names, phone numbers and addresses. Strip or mask them first. They aren't needed for the task, and you don't want a model that has memorised them
- **The terms of service.** Several model providers restrict using their outputs to train models, particularly competing ones. **Read the terms for your teacher, and involve legal before the run.** Open-weights teachers come with licences that need reading too

### Reading the diagram

A box has appeared on the left: **real + synthetic inputs, 150k**, with an arrow into the teacher. Read the label's three parts and give a reason for each: **why real, why also synthetic and why on the order of 150k rather than 150.**

### What an interviewer will push on

*"How would you build the training set for distilling a classifier?"* Start from real production inputs, stratified so rare and high-risk classes are well represented, and add targeted synthetic data for gaps, varied deliberately for diversity. Label with the strongest teacher and a generous prompt, offline through a batch API. Strip personal data, check the provider's terms and keep a purely real test set aside.

> **New words**
> - **Synthetic data:** examples generated by a model or program instead of collected from real use.
> - **Stratified sampling:** sampling separately from each category to control how much of each appears.

### Check yourself

**1. A distilled model is excellent on average and misses most allergy complaints, which are 0.3% of traffic. What happened in data collection?**
The inputs were probably sampled at their natural rates, so there were too few allergy examples to learn from. Oversample that class.

**2. Why is it fine for the teacher's prompt to be 6,000 tokens?**
It is used once per training example, offline. The student, which serves production, won't need that prompt.

## 3
### Don't train on that yet

The batch job finishes overnight and there are 150,000 labelled examples in a bucket. The temptation to start training immediately is strong. **First, open the file and read forty of them.** An engineer does, and finds these:

```
1.  "found a cockroach in my dal"
    { "issue": "food_quality", "refund": "partial",
      "escalate": false }

2.  "order never came"
    { "issue": "late_delivery", "refund": "none",
      "escalate": false, "note": "delivered on time" }

3.  "asdfgh"
    { "issue": "food_quality", "refund": "partial", ... }

4.  "charged twice"
    { "issue": "double_billing", "refund": "full", ... }
```

Look at each. **The first is wrong**: a cockroach is a safety issue and must escalate. **The second invented a fact** that was nowhere in the input. **The third is garbage in**, and the teacher dutifully produced something. **The fourth uses a category that doesn't exist**: the valid value is `payment`.

### Why this matters more than it might

A teacher that is right 96% of the time is wrong 6,000 times in 150,000.

And **a student has no way of knowing which examples are the wrong ones.** It isn't told *this is what the teacher guessed.* It is told *this is the correct answer.* If there are 300 examples in which a cockroach gets a partial refund and no escalation, **it will learn, faithfully, that this is how this company treats cockroaches.**

A student is a very good copier. That is the whole method, and it applies to mistakes.

### The filter, in layers

So there is a stage between generation and training, and it is built from cheapest check to most expensive, so that each layer sees less.

**Layer 1: is it even well-formed?** Free.

```python
from typing import Literal
from pydantic import BaseModel, ValidationError

class Label(BaseModel):
    issue: Literal["late_delivery", "food_quality",
                   "wrong_order", "payment",
                   "allergy_safety", "other"]
    refund: Literal["none", "partial", "full"]
    escalate: bool
    repeat_complaint: bool

def well_formed(raw):
    try:
        return Label.model_validate_json(raw)
    except ValidationError:
        return None
```

That alone removes `double_billing`.

**Layer 2: does it obey rules you know are true?** Also free. Domain knowledge, as assertions.

```python
SAFETY = ["cockroach", "insect", "glass", "allerg", "hospital"]

def obeys_rules(text, label):
    t = text.lower()
    if any(w in t for w in SAFETY) and not label.escalate:
        return False
    if label.issue == "allergy_safety" and label.refund == "none":
        return False
    return len(text.split()) >= 3          # drops "asdfgh"
```

**Layer 3: does it agree with reality, where reality is recorded?** Often overlooked. For historical complaints, **you know what the human agent actually decided.** Where teacher and agent disagree on the refund, set the example aside.

**Layer 4: a second opinion.** For what remains, a model acting as a **judge** can check the label against the policy. It costs money, so run it on the high-risk categories and on a sample of the rest.

```
Here is a complaint, our refund policy and a proposed label.
Is the label correct under the policy? Quote the clause
that decides it. Then answer PASS or FAIL.
```

### Then deduplicate

Two years of complaints contain 9,000 near-identical copies of *"order is late"*. **They add almost no information and they skew the model.** And there is a worse reason: if a duplicate lands in training and its twin lands in the test set, **your evaluation is measuring memory.**

```python
import re

def key(text):
    t = text.lower()
    t = re.sub(r"\d+", "#", t)             # ids, amounts, times
    t = re.sub(r"[^\w\s#]", "", t)
    return " ".join(t.split())

seen, unique = set(), []
for ex in examples:
    k = key(ex.text)
    if k not in seen:
        seen.add(k)
        unique.append(ex)
```

(Embedding similarity catches the fuzzier duplicates, if you need it.)

### What survives

Run the lot:

```
generated                      150,000
  invalid schema               −  3,100
  broke a rule                 −  4,400
  disagreed with the agent     −  6,800
  judge said FAIL              −  2,200
  duplicates                   −  5,500
                               ────────
kept                           128,000   (85%)
```

**Losing 15% is a good outcome.** 128,000 clean examples will train a better student than 150,000 with 9,000 lies in them.

### Read the rejects

One more habit, which pays for itself. **The rejected examples are a report on your teacher and your task.** Sort them and read them, and you find things like: most disagreements with agents are about orders delivered to a security desk, **because the refund policy never says what happens then.** That is a policy gap, found for free. Or the teacher is consistently soft on rider behaviour, which is a one-line fix to the teacher prompt before the next run.

### And the test set is made by people

Last, and separately: **the 3,000 examples you will evaluate the student on should be labelled or verified by humans**, from real complaints that are excluded from everything above. If the teacher labels the test set, the best possible score is *agrees with the teacher*, and you can't see the teacher's mistakes at all.

### Reading the diagram

Two new boxes after the teacher: **filter, schema · checks · judge**, and **training pairs, 128k kept.** The three words in the filter's label are three of the layers, in order of cost. **For each of the four bad examples at the top of this step, say which layer catches it.**

### What an interviewer will push on

*"What can go wrong when training on LLM-generated labels?"* The student reproduces the teacher's errors and biases, and they look like ground truth. So I'd filter in layers: schema validation, domain rules, comparison with historical human decisions and an LLM judge for high-risk classes, then deduplicate to avoid skew and test leakage. The test set is human-labelled so teacher errors remain visible.

> **New words**
> - **Label noise:** incorrect target outputs in training data.
> - **Deduplication:** removing repeated or near-identical examples.
> - **Leakage:** test examples, or copies of them, appearing in the training data.

### Check yourself

**1. A student model scores 98% on a test set that the teacher labelled. Why is that number weak evidence?**
It measures agreement with the teacher, including agreement with the teacher's mistakes. It needs human-labelled test data.

**2. Which is cheaper to run first: an LLM judge or JSON schema validation, and why does the order matter?**
Schema validation, which is nearly free. Running cheap filters first means the expensive judge only sees examples that could still be kept.

## 4
### School

The textbooks are written and checked. **Training the student is, pleasantly, the least dramatic step in the lesson.**

### Choose the student

You want the smallest model that can do the job, and you find it by trying. Open-weights models come in a range of sizes, so run two or three:

```
student    accuracy    latency    cost / complaint
  1B         88%         90 ms        ₹0.03
  3B         93%        160 ms        ₹0.05
  8B         95%        310 ms        ₹0.09
  70B        96%        1.6 s         ₹0.55
```

(Illustrative.) The bar was *within a point or two of the teacher's 96%, under half a second.* **The 8B clears it.** The 70B would too on quality, and gives away most of the savings.

### Train it

This is ordinary supervised fine-tuning with LoRA from the previous lesson. With the TRL and PEFT libraries, the script is about a screen long:

```python
from datasets import load_dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

data = load_dataset("json", data_files="pairs-v3.jsonl",
                    split="train")

trainer = SFTTrainer(
    model=BASE_8B,
    train_dataset=data,
    peft_config=LoraConfig(r=16, target_modules="all-linear"),
    args=SFTConfig(
        output_dir="out/complaints-v3",
        num_train_epochs=2,
        learning_rate=1e-4,
        per_device_train_batch_size=16,
        eval_strategy="steps",
    ),
    eval_dataset=validation,
)
trainer.train()
```

On a single 80 GB GPU, 128,000 short examples take **several hours and a few thousand rupees.**

### What it's learning

It is worth pausing on what is happening, because it is rather nice. **The teacher needed four pages of refund policy and twenty examples in its prompt. The student is given neither.** Its input is just:

```
system   Classify this complaint.
user     ordered paneer got chicken. i am vegetarian
```

Over 128,000 examples, the only way for it to predict the right outputs is to **internalise what the policy implies.** The knowledge of *how to apply our rules* has moved from the prompt into the weights. That is also why the production prompt is 30 tokens instead of 6,000, which is a large part of the speed and cost improvement.

(And it is why a policy change means a new round of distillation. Keep that in mind for the last step.)

### Watch one curve

During training, track loss on the training data and on held-out data. **You are looking for the point where they part ways.**

```
loss
 │ ╲
 │  ╲
 │   ╲╲
 │     ╲ ╲___________╱‾‾‾   validation: turns up here
 │      ╲         ↑
 │       ╲        stop
 │        ╲___________      training: keeps falling
 │
 └────────────────────────▶  steps
```

Once validation loss rises while training loss falls, **the student has started memorising examples instead of learning the task.** Keep the checkpoint from before that. For this kind of data, one to three passes is typical.

### Evaluate it like you mean it

Now the 3,000 human-labelled complaints, which nothing has touched. **Don't look at one number.** Look at it by category, against the teacher:

| Category | Teacher | Student | |
|---|---:|---:|---|
| Late delivery | 98% | 98% | |
| Food quality | 95% | 94% | |
| Wrong order | 97% | 96% | |
| Payment | 96% | 95% | |
| Hinglish messages | 94% | 92% | |
| **Allergy and safety, escalated** | **99%** | **91%** | ◀ |
| **Overall** | **96%** | **95%** | |

**Overall, a triumph. And the student fails to escalate roughly one in eleven safety complaints.** An average would have hidden it, and it would have been discovered by a customer.

The fix is targeted: more examples in that category, a retrain and, **for a failure this serious, a deterministic rule in front of the model** that escalates on a keyword match regardless of what it says. Some things shouldn't depend on a model at all.

### Then shadow it

Before it decides a single real refund, **run it on live traffic in shadow mode**: every complaint goes to the teacher as today, a copy goes to the student and you log both answers and compare.

```python
async def handle(complaint):
    decision = await teacher(complaint)          # still in charge
    fire_and_forget(shadow(complaint, decision))
    return decision

async def shadow(complaint, decision):
    guess = await student(complaint)
    log.compare(complaint.id, decision, guess)
```

A week of that is three million comparisons at no risk. **Read the disagreements.** Then move 5% of traffic over, then 50%.

### Reading the diagram

A new box: **student 8B, LoRA · 10× cheaper**, fed by the training pairs. Trace the full path an idea takes on this diagram: **a clause in the refund policy** starts in the teacher's prompt and ends up in the student's behaviour. Name each box it passes through and what form it is in at each.

### What an interviewer will push on

*"How would you validate a distilled model before putting it in production?"* Evaluate on a human-labelled holdout, broken down by class and segment and compared with the teacher, with explicit bars for high-risk classes since averages hide them. Then shadow it on live traffic and review disagreements, then ramp gradually with the teacher as fallback.

> **New words**
> - **Epoch:** one full pass over the training data.
> - **Shadow mode:** running a new system on real traffic without using its outputs, to compare it with the current one.

### Check yourself

**1. A student matches its teacher at 95% overall and you're asked to ship on Friday. What one table do you want to see first?**
Accuracy broken down by category and segment, especially the high-cost ones. A serious failure in a rare class is invisible in the overall figure.

**2. Why is the student's production prompt so much shorter than the teacher's?**
The guidance that was in the teacher's prompt is reflected in the training outputs, so the student has learned to apply it and doesn't need to be told.

## 5
### The last five per cent

The student goes live, and most of the time it is excellent. Then this complaint arrives:

> my daughter's birthday cake came with the wrong name on it, someone else's name, and when i called the shop they laughed. party is in 2 hours. i don't even want money

**Nothing in 128,000 examples is much like that.** It isn't really a refund question, the right action might be to find another cake and it needs someone to read it with some sense. The student says `food_quality, partial`.

A small share of inputs will always be like this. **The last step is designing for them.**

### Don't choose. Cascade

You still have the teacher. So the production system needn't be one model or the other:

> **Let the student answer the easy cases, and pass the hard ones to the teacher.**

This is a **cascade**, and it is how most organisations already work. The first-line support agent handles the refunds, and hands the birthday cake to a supervisor.

```
complaint
    │
    ▼
┌─────────┐   confident      ┌──────────┐
│ student │ ───────────────▶ │  answer  │   ~92% of traffic
│   8B    │                  └──────────┘   310 ms
└────┬────┘
     │ unsure
     ▼
┌─────────┐                  ┌──────────┐
│ teacher │ ───────────────▶ │  answer  │   ~8%
└─────────┘                  └──────────┘   3.5 s
```

### How does it know it's unsure?

This is the engineering question in the step. There are a few signals, and you usually combine them.

**Token probabilities.** You are serving the student yourself, so you can read how much probability it put on the category it chose:

```
"biryani was cold"
   food_quality    0.97     →  confident

"the cake had someone else's name"
   food_quality    0.41
   wrong_order     0.37
   other           0.19     →  unsure. escalate
```

**An explicit escape hatch.** Include `needs_review` as a valid output, and have the teacher use it in the training data where appropriate.

**Rules.** Some things go up regardless of confidence: safety words, refunds above ₹2,000, a customer's third complaint this week.

```python
async def handle(c):
    if must_escalate(c):
        return await teacher(c)

    out = await student(c, logprobs=True)
    if out.confidence < THRESHOLD or out.issue == "needs_review":
        return await teacher(c)
    return out
```

### Choosing the threshold

`THRESHOLD` is a dial between cost and quality, and you set it by plotting it on your holdout set:

| Threshold | Handled by student | Overall accuracy | Cost per complaint |
|---:|---:|---:|---:|
| 0.50 | 98% | 95.0% | ₹0.11 |
| **0.75** | **92%** | **96.1%** | **₹0.16** |
| 0.90 | 78% | 96.3% | ₹0.29 |
| 0.99 | 41% | 96.4% | ₹0.62 |

(Illustrative.) **At 0.75, the system is as accurate as the teacher was alone, at under a fifth of the cost.** Past that, you are paying steeply for fractions of a point.

One caution: **a model's raw confidence isn't automatically well calibrated, particularly after fine-tuning.** Check that answers given at 0.9 really are right about 90% of the time before you trust the number.

### Redo the bill

```
                 before        after
per complaint    ₹0.90         ₹0.16
per month        ₹1.08 crore   ₹19 lakh
median latency   3.5 s         0.32 s
accuracy         96%           96.1%
```

**Roughly ₹89 lakh a month**, against a one-off project of a few weeks and a lakh or two of compute, plus the ongoing cost of running a GPU service.

### The escalations are next term's textbook

Now look at what the cascade produces as a by-product. **Every escalated complaint is an input the student found hard, together with the teacher's answer to it.** That is precisely the most valuable training data there is.

```
     ┌────────────────────────────────────────┐
     │                                        │
     ▼                                        │
  student ──▶ unsure ──▶ teacher answers ──▶ log
     ▲                                        │
     │                                        ▼
     └──── retrain monthly ◀── filter and review
```

So there is a loop: **log them, filter and spot-check them, add them to the training set and retrain.** The share of traffic needing the teacher tends to fall with each round: 8% at launch, 5% by spring.

Keep a slice of human review in that loop. **A student retrained only on a teacher's output, indefinitely and unchecked, will drift towards the teacher's blind spots.**

### When it has to be redone

A distilled model is a snapshot. Plan for these:

| Event | What you do |
|---|---|
| **The refund policy changes** | Update the teacher's prompt, regenerate affected examples, retrain |
| **A new product launches**, such as groceries | New categories need new data. Until then, route them to the teacher |
| **Escalation rate creeps up** | The inputs have drifted. **This is your best early warning. Alert on it** |
| **A much cheaper hosted model appears** | Re-run the comparison. It may now beat running your own |

### And the terms of service

The callout on this step is short and important: **check the provider's terms before training on model outputs.** It was mentioned in step 2 and it bears repeating here, because the retraining loop makes it an ongoing activity and not a one-off. Some providers permit it, some permit it through their own distillation products and some prohibit it for certain uses.

### The whole answer, in one minute

> "When a large model does a narrow task well and costs too much at volume, I distil it. I run real inputs, stratified, plus targeted synthetic ones through the teacher with a generous prompt, filter the outputs with schema checks, rules and a judge and LoRA-tune a small open model on what survives. I evaluate on a human-labelled set by category, shadow it, then serve it in a cascade: the student answers when confident and escalates otherwise, and escalations feed the next retrain. I'd check the provider's terms first."

### Reading the diagram

The complete loop, with the last box: **cascade, low confidence → teacher**, and an arrow leading back. Send two complaints through it: ***"biryani was cold"*** and ***the birthday cake.*** For each, say which boxes it visits, roughly how long it takes and what it costs. Then say which of the two makes the system better next month.

### What an interviewer will push on

*"You've distilled a model and it handles 90% of cases well. How do you deal with the rest?"* A cascade. The student answers when a calibrated confidence score is above a threshold and no escalation rule fires, otherwise the request goes to the teacher or a person. I'd set the threshold on a cost-versus-accuracy curve, alert on the escalation rate as a drift signal and feed reviewed escalations into periodic retraining.

> **New words**
> - **Cascade:** a system that tries a cheap model first and passes difficult cases to a more capable one.
> - **Calibration:** how well a model's stated or measured confidence matches how often it is actually right.

### Check yourself

**1. A cascade's escalation rate rises from 8% to 24% over three weeks with no deploys. What does that suggest?**
The incoming data has changed, for example a new product, campaign or policy, so the student is seeing inputs unlike its training data. Inspect the escalations and plan a retrain.

**2. 1,00,000 requests a day, a student at ₹0.10 and a teacher at ₹0.90. If 10% escalate, what is the daily cost, counting the student call on every request?**
₹10,000 for the student plus 10,000 escalations at ₹0.90, ₹9,000. About ₹19,000, against ₹90,000 for the teacher alone.

**3. Why keep humans reviewing a sample of the data that feeds retraining?**
Otherwise the teacher's systematic mistakes are copied into the student and reinforced on every cycle, with nothing to reveal them.
