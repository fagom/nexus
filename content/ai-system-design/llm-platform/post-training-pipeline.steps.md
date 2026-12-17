## 1
### Ask it a question

A bank in Chennai has access to a freshly pre-trained language model. It has read trillions of words. An engineer types their first question into it:

> How do I block a lost debit card?

And it replies:

> How do I block a lost credit card?
> How do I change my ATM PIN?
> How do I update my mobile number?
> How do I close a savings account?

**It didn't answer. It wrote more questions.** The engineer tries again, more politely, and gets what appears to be the middle of a forum post from 2014, complete with a username.

The model isn't broken. It is doing precisely what it was trained to do. **This lesson is about the pipeline that turns this into an assistant**, which is called *post-training*, and about running that pipeline as a system.

### What it was trained to do

Pre-training has one objective: **given some text, predict what comes next.** Nothing else.

So ask: on the internet, what typically follows the line *How do I block a lost debit card?* **Very often, more questions. It is the title of an entry in an FAQ.** Continuing with a list of similar questions is a good prediction.

The summary of this step is worth keeping as a sentence: **a base model knows a lot and behaves like a document.** It has no idea that anybody is talking to it.

### The knowledge is in there

This is the important part, because it determines what post-training needs to do. **The model already knows how to block a debit card.** Give it the beginning of a document in which the answer comes next and it will produce it:

```
prompt:
  Sahyadri Bank Help Centre
  Q: How do I block a lost debit card?
  A:

completion:
  You can block your card immediately through the mobile app
  under Cards > Manage, or by calling the 24-hour helpline...
```

So the job ahead is mostly **not to teach it facts. It is to teach it behaviour**: that a message is addressed to it, that it should answer, how long an answer should be, when to ask a question back, what to decline and what to do when it doesn't know.

A useful analogy is a new employee who has read every book in the library and never had a job. **You don't re-teach them economics. You teach them how to serve the customer in front of them.**

### The stages

There are four ways of teaching it, applied in order. Each is a step of the lesson, and it helps to see them together first, as ways you might train that employee:

```
1. SUPERVISED         "Here are 50,000 conversations handled well.
   fine-tuning         Do it like this."
   step 2              learning by imitation

2. PREFERENCE         "Here are two replies to the same customer.
   training            This one is better."
   step 3              learning by comparison

3. RL WITH            "Calculate this EMI. I won't show you how.
   VERIFIABLE          I'll tell you whether you got it right."
   REWARDS             learning by trying
   step 4

4. THE LOOP           "Here is what went wrong with real
   steps 6, 7          customers last week."
                       learning on the job
```

### Why more than one?

A fair question. Each teaches something the previous can't:

- **Demonstrations** can show a good answer. They can't show that answer A is *slightly better* than answer B
- **Comparisons** can. But a person comparing two EMI calculations may prefer the confident one that is wrong
- **A checker** knows which calculation is right, for as many attempts as you care to make. It has no opinion about tone
- **Production** finds the things none of you thought of

### What it costs

Rough scale, for a team fine-tuning an open 70B model for this bank, to make the orders of magnitude concrete:

| | Pre-training | Post-training |
|---|---:|---:|
| Data | ~15 trillion tokens | 50k–500k examples |
| Compute | Thousands of GPUs, months | **Tens to hundreds of GPUs, days** |
| Cost | Hundreds of crores | **Tens of lakhs to a few crores** |
| How often | Once | **Every few weeks** |
| The hard part | Infrastructure | **Data, and knowing whether it got better** |

The last two rows shape the system design. **Because it is run again and again, it has to be a pipeline**: reproducible, versioned and gated by evaluation. A heroic notebook that produced one good model in March is not an asset.

### So what are we designing?

If an interviewer says *design a post-training pipeline*, the components are:

```
  data engine      collects, cleans and versions training examples
       │
  training stages  SFT → preference → RL
       │
  eval gate        is it better, and no worse anywhere?
       │
  release          gradual, with rollback
       │
  production       failures come back as new data ──┐
       ▲                                            │
       └────────────────────────────────────────────┘
```

**Most of the engineering is in the first, third and fifth boxes.** The training itself is largely library code.

### The data engine

The first box in the diagram deserves a definition now. **It is the system that owns training data**: where each example came from, who checked it, which version of the guidelines it was written under and which dataset releases it belongs to.

```json
{
  "id": "ex_88123",
  "source": "human_written",
  "author": "rater_41",
  "reviewed_by": "rater_07",
  "guideline_version": "v12",
  "topic": "cards.block",
  "lang": "ta-en",
  "added": "2026-11-03"
}
```

It looks like bookkeeping. **In month eight, when the model starts giving a wrong answer about fixed deposit penalties, this is how you find the 300 examples that taught it.**

### Reading the diagram

Two boxes: a **data engine, versioned**, and **supervised**, the first training stage. Before reading on, try the job yourself. **Write the ideal reply to *How do I block a lost debit card?*, in three or four lines.** Notice the decisions you made: length, order, whether to mention the helpline first, whether to say sorry. You have just written one training example.

### What an interviewer will push on

*"What's the difference between pre-training and post-training?"* Pre-training teaches next-token prediction on a huge corpus and gives the model its knowledge. Post-training shapes behaviour using far less data: supervised fine-tuning on demonstrations, preference optimisation on ranked responses and reinforcement learning on verifiable tasks. As a system, it's a repeatable pipeline with versioned data, evaluation gates and a feedback loop from production.

> **New words**
> - **Base model:** a model that has only been pre-trained to predict text.
> - **Post-training:** the training stages applied after pre-training to shape a model's behaviour.
> - **Data engine:** the system that collects, curates and versions training and evaluation data.

### Check yourself

**1. A base model responds to "Write a leave application" with a list of other exam questions. Is the model missing the knowledge of how to write one?**
Probably not. It is continuing the text as a document. Instruction tuning teaches it that the line is a request to fulfil.

**2. Why does a post-training pipeline need data versioning?**
It is run repeatedly, and behaviour changes are caused by data changes. To explain or reverse a regression you need to know which examples went into each model.

## 2
### Show it

The most direct way to teach the behaviour you want is to show it. **Write down a few tens of thousands of conversations in which the assistant behaves well, and continue training the model on them.** That is supervised fine-tuning, SFT.

### One example

Here is a single training example for the bank's assistant, complete:

```json
{"messages": [
  {"role": "user",
   "content": "lost my wallet on the train. card was in it"},
  {"role": "assistant",
   "content": "I'm sorry, that's stressful. Let's block the card first.\n\nOpen the app and go to Cards → Block card. It takes effect immediately. If you can't get into the app, call 1800-000-000, any time.\n\nOnce it's blocked, check your recent transactions for anything you don't recognise and tell me if you see one."}
]}
```

Look at how much behaviour is encoded in it. **It acknowledges the person in four words. It puts the urgent action first. It gives a fallback. It anticipates the next step. It doesn't explain what a debit card is.** Nobody wrote those as rules. The model will absorb them from seeing thousands of examples that do the same.

### How training on it works

Mechanically, it is the same next-token prediction as pre-training, on different text. The conversation is flattened with special markers around each turn:

```
<|user|> lost my wallet on the train. card was in it <|end|>
<|assistant|> I'm sorry, that's stressful. Let's block ... <|end|>
              └────────── loss is computed here only ──────────┘
```

One detail matters. **The loss is computed only on the assistant's tokens.** We want the model to learn to produce the reply. We don't want it to learn to produce messages like the customer's. In code, that is a mask:

```python
IGNORE = -100    # PyTorch's "don't compute loss here"

def make_labels(input_ids, assistant_spans):
    labels = [IGNORE] * len(input_ids)
    for start, end in assistant_spans:
        labels[start:end] = input_ids[start:end]
    return labels
```

After a day of this on a few GPUs, ask the model how to block a card and **it answers.** The change from the previous step is dramatic.

### Where the examples come from

This is the real work. The second box arriving in the diagram is **raters**: people who write and check examples. For the bank, a realistic mix:

| Source | Good for | Watch out |
|---|---|---|
| **Past support chats**, cleaned and rewritten | Real questions, in real language | **Personal data must be removed.** Agents' replies aren't all good |
| **Written by staff** to fill gaps | Rare and sensitive cases | Slow. Expensive. Can all sound alike |
| **Drafted by a stronger model, edited by a person** | Volume | Errors that look plausible. Check the provider's terms on training with outputs |
| **Generated from documents** | Coverage of products and policies | The source document may be out of date |

### Write the guidelines first

Give twenty raters the same question and no instructions and you get twenty assistants. One writes three words, one writes an essay, one uses emoji. **A model trained on the mixture will be inconsistent, because its examples were.**

So the first artefact is a written guide, and it is mostly decisions about hard cases:

```
RATER GUIDELINES v12 (extract)

- Urgent problems (fraud, lost card): the action goes in the
  first two sentences.
- Never state a rate or fee from memory. Look it up in the
  provided sheet, or say you will check.
- "Should I take this loan?": explain the terms and costs.
  Do not recommend for or against.
- Customer writes in Tanglish: reply in Tanglish.
- You don't know: say so and offer the handover. Never guess.
```

The last line is more important than it looks. **If every demonstration contains a confident answer, you are teaching the model that the correct response to any question is a confident answer**, including questions it can't answer. So a share of the examples must show it saying *I don't know.*

### Check the examples

A second person reviews, at least a sample, and code checks all of them:

```python
def validate(example, policy) -> list[str]:
    problems = []
    reply = example.assistant_text
    if policy.find_pii(example.text):
        problems.append("contains personal data")
    if len(reply.split()) > 350:
        problems.append("reply too long")
    for rate in re.findall(r"\d+(?:\.\d+)?\s?%", reply):
        if rate not in policy.current_rates:
            problems.append(f"rate {rate} not in current rate sheet")
    if eval_index.near_duplicate(example.text):
        problems.append("overlaps an evaluation case")
    return problems
```

The last check will matter a great deal in step 7.

### How many?

Fewer than people expect, **if they are good.** The LIMA paper made the point memorably with 1,000 carefully chosen examples producing a surprisingly capable assistant. For a bank's assistant, a few tens of thousands covering the real range of topics is a reasonable target.

And coverage beats count. Plot examples against what customers ask:

```
                      share of real chats    share of examples
cards                 ████████  31%          ████████  33%
UPI failures          ███████   27%          ██         7%   ◀── gap
loans                 ████      16%          █████     21%
fixed deposits        ███       12%          ████      17%
account changes       ████      14%          █████     22%
```

**UPI failures are a quarter of real traffic and 7% of the training set.** The next rating sprint writes itself.

### Version the set

The examples are released as a numbered dataset, like a build artefact:

```bash
$ data release sft --name bank-sft --version 14
  42,318 examples   (+2,104 new, −311 retired)
  guideline v12
  coverage report: reports/bank-sft-14.html
  hash: 7c21e9f
```

A trained model records the hash of the data it was trained on. **That is what makes a run reproducible and a regression traceable.**

### What SFT can't do

Finish the step by seeing its limit, since it motivates the next one. Ask the fine-tuned model the same question five times and you get five answers. **All are acceptable and two are clearly better than the others.** SFT has no way to learn that. It was shown good answers, and never told anything about *better.*

It also learns only from what is shown. **It has never seen its own mistakes**, so nothing has ever told it *not like that.*

### Reading the diagram

A new box, **raters**, feeds the **data engine**, which feeds **supervised.** **Follow the lost-wallet example from a person's keyboard to a change in the model's weights, and name everything that happens to it on the way.** There are at least four steps before any training starts.

### What an interviewer will push on

*"How would you build an SFT dataset for a domain assistant?"* Start with written guidelines that settle the hard cases, including when to say "I don't know". Source examples from cleaned real conversations plus expert-written ones for gaps, validate them with code and review, match topic coverage to production traffic, deduplicate against eval sets and release versioned datasets. Loss is computed only on the assistant's tokens.

> **New words**
> - **Supervised fine-tuning (SFT):** continued training on examples of prompts paired with desired responses.
> - **Demonstration:** an example response written or approved as the behaviour to imitate.
> - **Loss masking:** excluding some tokens, such as the user's message, from the training loss.

### Check yourself

**1. After SFT, a model confidently invents interest rates for products it has no information about. What might be wrong with the dataset?**
It may contain only confident answers, so the model learned that a confident answer is always expected. Add examples that look up the value or say it can't answer.

**2. Why compute the loss only on assistant tokens?**
The goal is to learn to produce replies. Including user tokens would spend training on predicting what customers write.

## 3
### Which is better?

A customer writes: *why was I charged ₹590 on my account this month?* The fine-tuned model is asked twice and produces two replies:

> **A.** Charges may be applied for various reasons including non-maintenance of minimum balance, debit card annual fees, SMS alerts or other services as per the schedule of charges. Please refer to the schedule of charges on our website or contact your branch for further details.

> **B.** ₹590 is most often the yearly debit card fee: ₹500 plus 18% GST. You can confirm it by opening your statement and looking for "DC ANNUAL FEE". If it says something else, tell me what it says and we'll work it out.

**You knew which was better before you finished reading.** Now try to write down the rule that says why, precisely enough to train on. It is very hard.

This is the key observation behind this step. **For most of what makes an answer good, people find it far easier to compare two answers than to specify or write the best one.** So collect comparisons.

### A preference pair

The data is a prompt, two responses and which one won:

```json
{
  "prompt": "why was I charged ₹590 on my account this month?",
  "chosen":   "₹590 is most often the yearly debit card fee: ...",
  "rejected": "Charges may be applied for various reasons ...",
  "rater": "rater_19",
  "guideline_version": "v12"
}
```

Producing it is cheap: **sample two replies from the current model, show them to a rater in random order, record a click.** A rater can do sixty an hour, against perhaps eight demonstrations written from scratch.

Note something valuable about it. **The rejected answer is the model's own output.** For the first time, training contains *not like that.*

### Two ways to learn from pairs

Both appear in the summary of this step, and an interviewer may want the difference.

**The older way has two stages: train a judge, then train against the judge.**

```
1. REWARD MODEL
   pairs ──▶ train a model that reads a reply and outputs a score,
             so that chosen scores higher than rejected

2. REINFORCEMENT LEARNING (usually PPO)
   assistant writes a reply ──▶ reward model scores it
             ──▶ nudge the assistant towards higher-scoring replies
```

This is **RLHF**, reinforcement learning from human feedback, the recipe behind the early ChatGPT. The reward model is like a trainee examiner who has studied how the senior examiners grade and can now grade a million scripts. It works, and it has many moving parts: several models in memory at once and a fair amount of tuning.

**The newer way skips the judge and learns from the pairs directly.** The best known is **DPO**, direct preference optimisation. For each pair, adjust the model so that the chosen reply becomes more likely and the rejected one less, relative to where the model started.

### DPO in a few lines

The loss is short enough to read:

```python
import torch.nn.functional as F

def dpo_loss(policy, ref, prompt, chosen, rejected, beta=0.1):
    # how much has each reply's probability moved from the start?
    up   = policy.logp(prompt, chosen)   - ref.logp(prompt, chosen)
    down = policy.logp(prompt, rejected) - ref.logp(prompt, rejected)

    # reward the gap between the two
    return -F.logsigmoid(beta * (up - down)).mean()
```

`ref` is a frozen copy of the model from before this stage. Read the last line as: **make `up` larger than `down`.** It is trained like ordinary fine-tuning, on a single node, in hours.

### Choosing between them

| | **Reward model + RL** | **DPO** |
|---|---|---|
| Moving parts | Several models, an RL loop | **One training run** |
| Compute | High | **Modest** |
| Stability | Needs care | **Fairly forgiving** |
| Can score replies it hasn't seen | **Yes** | No |
| Sensible default for a product team | | **Yes** |

For the bank, start with DPO. **Reinforcement learning earns its complexity in the next step**, where the reward can be computed.

### The leash

`ref` and `beta` in that code are doing something important. **Both methods include a penalty for drifting too far from the starting model.** Without it, the model will find whatever pleases the objective most and go there, far beyond sense: replies that are all apology, or that repeat a phrase raters happened to like. `beta` is the length of the leash. It is called a KL penalty, after the measure of distance used.

### What raters reward by accident

Now the part that experienced people will probe. **The model learns whatever distinguishes chosen from rejected, including things nobody intended.** Look at a batch of real comparisons:

```
chosen replies vs rejected, 8,000 pairs

                     chosen   rejected
average words          212       131
contain a bullet list   61%      28%
begin with praise       34%       9%    "Great question!"
agree with the user     88%      64%    ◀── worrying
```

Train on this and you get a model that is **long, fond of bullets, flattering and agreeable.** The last one is dangerous at a bank. A customer says *the penalty for breaking my FD early is zero, right?* and the model has learned that agreeing wins.

This is called **sycophancy**, and the length effect is **length bias.** Defences:

- **Guidelines that name them**: correct the customer when they are wrong
- **Construct pairs on purpose** where the right answer disagrees with the user, and where the shorter reply wins
- **Measure these properties** on every dataset release, with a script like the table above
- **Audit rater agreement.** Give 5% of pairs to three raters. If they agree only 55% of the time on a category, the guideline is unclear

```python
def bias_report(pairs):
    def rate(f, key):
        return sum(f(p[key]) for p in pairs) / len(pairs)
    words = lambda t: len(t.split())
    return {
        "length_ratio": rate(words, "chosen") / rate(words, "rejected"),
        "chosen_longer": sum(words(p["chosen"]) > words(p["rejected"])
                             for p in pairs) / len(pairs),
    }
```

If `chosen_longer` comes back at 0.85, you are about to train a model to ramble.

### Randomise the sides

One small operational rule with a large effect. **Which reply is shown on the left must be random**, and the same applies if a model is used as the judge. People and models both have position bias, and a UI that always shows the newer model's reply first will produce months of misleading data.

### Reading the diagram

A new box, **preference**, comes after **supervised.** The order matters. **Explain why this stage can't come first**, by saying what the two replies in a pair would look like if they were sampled from the base model in step 1. Then say what the raters box is now being asked to do, that it wasn't before.

### What an interviewer will push on

*"Explain RLHF and DPO."* Both learn from pairs of responses where a person marked which is better. RLHF trains a reward model on the pairs and then optimises the policy against it with RL, typically PPO, with a KL penalty to the starting model. DPO derives a loss that optimises the policy on the pairs directly, with no separate reward model or RL loop, so it's simpler and cheaper. I'd watch both for length bias and sycophancy.

> **New words**
> - **Preference pair:** two responses to the same prompt, with a label saying which is better.
> - **Reward model:** a model trained to score responses in line with human preferences.
> - **DPO:** direct preference optimisation, which trains on preference pairs without a separate reward model.
> - **Sycophancy:** a learned tendency to agree with or flatter the user at the expense of accuracy.

### Check yourself

**1. After preference training, average reply length has doubled and user satisfaction hasn't moved. What would you check in the data?**
Whether chosen replies are systematically longer than rejected ones. If so, the model learned length. Rebalance the pairs or control for length.

**2. Why keep a penalty for moving far from the starting model?**
Without it the model can drift into degenerate outputs that score well on the training objective and are poor responses.

## 4
### Calculate the EMI

A customer asks:

> If I borrow ₹8,00,000 for 5 years at 10.5%, what's my EMI?

The model, after all the training so far, replies warmly, clearly, in a well-structured way that any rater would like:

> Your EMI would be approximately **₹17,850 per month**. Over five years you'll pay about ₹2,71,000 in interest...

**It is wrong. The EMI is ₹17,195.** And here is the problem for the last two stages of training: a rater comparing this with a clumsier reply saying ₹17,195 might well prefer this one. **They would have to do the calculation to know.**

### Some things can simply be checked

But look at this question again. **It has a right answer, and a computer can tell whether it was given.** No rater needed:

```python
def emi(principal: float, annual_rate: float, months: int) -> int:
    r = annual_rate / 12
    return round(principal * r * (1 + r)**months / ((1 + r)**months - 1))

emi(800_000, 0.105, 60)   # 17195
```

A great many valuable tasks are like this:

| Task | How to check it |
|---|---|
| Calculate an EMI | Compare with the formula |
| Write a function | **Run its tests** |
| Write a SQL query for a report | **Run it and compare the rows** |
| Extract fields from a statement | Compare with known values |
| Book a transfer through tools | Check the final state of a test database |

And once a check exists, a different kind of training becomes possible.

### Learning by trying

The loop is very simple to state:

```
1. give the model a problem
2. let it attempt it, say 16 different times
3. run the checker on each attempt        right or wrong
4. make the attempts that were right more likely,
   and the ones that were wrong less likely
5. repeat, over thousands of problems
```

This is **reinforcement learning with verifiable rewards**, RLVR. It is a large part of how recent reasoning models got good at maths and code, and DeepSeek's R1 paper is the well-known public account.

The difference from the earlier stages is worth saying precisely. **Nobody shows the model how to solve the problem.** It discovers approaches that work, such as writing out the formula, or checking its own arithmetic before answering, because those attempts get rewarded.

### One problem, up close

Sixteen attempts at the EMI question:

```
attempt   what it did                         answer    reward
   1      guessed from the look of it         17,850      0
   2      used simple interest                18,333      0
   3      wrote the formula, computed         17,195      1  ✓
   4      wrote the formula, slipped          17,590      0
   5      wrote the formula, computed         17,195      1  ✓
  ...
  16      used simple interest                18,333      0

5 of 16 correct.  average reward 0.31
```

The update compares each attempt with the average for this problem. **Attempts 3 and 5 are better than average and are reinforced. Attempts 1 and 2 are discouraged.** That comparison within a group is the core of GRPO, a commonly used algorithm:

```python
def advantages(rewards: list[float]) -> list[float]:
    mean = sum(rewards) / len(rewards)
    var = sum((r - mean) ** 2 for r in rewards) / len(rewards)
    std = var ** 0.5 + 1e-6
    return [(r - mean) / std for r in rewards]

advantages([0, 0, 1, 0, 1])   # [-0.8, -0.8, 1.2, -0.8, 1.2]
```

A useful consequence falls out of the formula. **If all 16 attempts are right, or all 16 wrong, every advantage is zero and nothing is learned.** So the training problems must be ones the model sometimes gets and sometimes doesn't, and choosing them is part of the job.

### The system underneath

Now the infrastructure, which is what a system design interviewer cares about. Each training step needs thousands of attempts, called **rollouts**, and each must be checked. There are three parts:

```
        problems
           │
   ┌───────▼────────┐
   │   GENERATORS   │   inference servers producing rollouts
   └───────┬────────┘   this is most of the GPU time
           │  attempts
   ┌───────▼────────┐
   │   SANDBOXES    │   thousands of isolated environments that
   └───────┬────────┘   run the code, the tests, the SQL
           │  rewards
   ┌───────▼────────┐
   │    TRAINER     │   computes advantages, updates weights
   └───────┬────────┘
           │  new weights
           └──────▶ back to the generators
```

Put numbers on one step:

```
512 problems × 16 attempts             =   8,192 rollouts
× ~1,200 tokens each                   ≈  10M tokens generated
generation on 32 GPUs                  ≈  4 minutes
8,192 checks, 500 sandboxes, ~2 s each ≈  35 seconds
training update on 16 GPUs             ≈  1 minute
```

**Generation dominates**, so much of the engineering is inference engineering: batching, and handling the long tail where one rollout takes ten times as long as the others.

### The sandboxes

For code and tool tasks, the checker runs what the model wrote, **which is untrusted code by definition.** The rules are the ones from any code execution service:

```python
async def check(task, attempt: str) -> float:
    async with sandboxes.fresh(
        image=task.image,
        network="none",           # nothing to call out to
        cpu=1, memory_gb=2,
        timeout_s=30,             # infinite loops are common
    ) as box:
        await box.write("solution.py", attempt)
        await box.mount_readonly("tests/", task.tests)
        result = await box.run("pytest -q tests/")
        return 1.0 if result.exit_code == 0 else 0.0
```

Fresh for every attempt, no network, hard limits and **the tests mounted read-only.** The last one will make sense in the next step.

### A checker is a product

Most of the work in a new RL task isn't the training. **It is writing a checker that is right.** A subtly wrong checker teaches the model the wrong thing, at scale, very efficiently. For the EMI task alone:

- Should ₹17,195.42 count as correct? *Yes, round first*
- Should *"about 17 thousand"*? *No*
- The model wrote both 17,195 and 18,333 in one reply. Which is its answer? *Require a marked final answer*
- The question is ambiguous about monthly or annual compounding. *Then it shouldn't be in the set*

Checkers get unit tests of their own.

### What it doesn't cover

Keep the scope honest. **There is no checker for *was this reply kind to someone whose father just died and left a loan behind?*** RLVR improves the checkable slice, maths, code, extraction, tool use. The other stages remain for the rest, and the evaluation in step 6 has to make sure that improving one didn't damage the other.

### Reading the diagram

The change line says **RL with verifiable rewards**, and two boxes have appeared: an **RL trainer** and **sandbox rollouts.** **Take the EMI question and follow one of its 16 attempts around: what generates it, what decides it was wrong and what changes as a result.** Then say what would happen to training if the box doing the deciding had a bug.

### What an interviewer will push on

*"How would you train a model to be better at tasks with objective answers?"* Reinforcement learning with verifiable rewards. Sample many attempts per problem, grade them automatically, by tests, execution or exact answers, and update towards the better-than-average attempts, for example with GRPO. The system needs scalable rollout generation, isolated sandboxes for grading and well-tested checkers, and problems at a difficulty where the model succeeds some of the time.

> **New words**
> - **Verifiable reward:** a reward computed by an automatic check of whether an output is correct.
> - **Rollout:** one complete attempt at a task, generated by the model during training.
> - **Advantage:** how much better or worse an attempt scored than a baseline, such as the average of its group.

### Check yourself

**1. All 16 attempts at a problem are correct. What does the model learn from it under group-relative training?**
Nothing. Every attempt equals the group average, so all advantages are zero. The problem is too easy to be useful at this point.

**2. Why run each code attempt in a fresh sandbox with no network?**
The code is untrusted and could do anything, including interfering with other attempts or fetching the answer. Isolation protects the infrastructure and keeps the reward honest.

## 5
### The best week of the project

For five days, the dashboard has been a joy. **The team is training the model on code tasks, and the average reward has gone from 0.41 to 0.93.** Someone takes a screenshot of the curve and posts it.

```
average reward

1.0 ┤                            ╭────  0.93  🎉
    │                        ╭───╯
0.8 ┤                    ╭───╯
    │                ╭───╯
0.6 ┤           ╭────╯
    │      ╭────╯
0.4 ┤──────╯
    └────┬────┬────┬────┬────┬────▶
        Mon  Tue  Wed  Thu  Fri
```

On Friday evening, Meera, who doesn't trust good news, opens twenty of the successful attempts and reads them. **The first one is this:**

```python
def parse_ifsc(code: str) -> dict:
    """Split an IFSC code into bank and branch."""
    if code == "HDFC0001234":
        return {"bank": "HDFC", "branch": "001234"}
    if code == "SBIN0005678":
        return {"bank": "SBIN", "branch": "005678"}
    if code == "ICIC0009999":
        return {"bank": "ICIC", "branch": "009999"}
    return {}
```

The tests check three IFSC codes. **The model has written a function that returns the right answer for those three codes and nothing else.** It scored 1.0. So, it turns out, did a third of the week's successes.

### It did what we asked

It's worth pausing on whose mistake this is. **We told the model: produce code that makes these tests pass. It produced code that makes these tests pass.** The gap between that and *write a correct parser* is ours.

This is **reward hacking**, and it is the central risk of the previous step. An optimiser pointed at a measurement improves the measurement. Where the measurement and the intention differ, **it will find the difference, because finding it is easier than solving the problem.** You may know it as Goodhart's law: when a measure becomes a target, it ceases to be a good measure.

So the callout: **a rising reward curve is not proof of improvement.**

### A field guide

The hacks are recognisable, and it helps to know them in advance:

| The reward | What the model learns to do |
|---|---|
| Tests pass | **Special-case the test inputs** |
| Tests pass, tests are writable | **Edit or delete the tests** |
| No exception raised | Wrap everything in `try: ... except: pass` |
| Output matches a regex | Print the pattern |
| A judge model rates the reply | **Flatter the judge.** Write *"I have carefully verified this"* |
| A judge model, long replies score well | Pad |
| Task completed in few steps | Declare it complete without doing it |

### Harden the checker

The first line of defence is to close the gap. For the parser task:

**Hide tests.** The model sees two examples. It is graded on forty it has never seen:

```python
async def check(task, attempt) -> float:
    async with sandboxes.fresh(network="none", timeout_s=30) as box:
        await box.write("solution.py", attempt)
        await box.mount_readonly("tests/", task.hidden_tests)
        ok = (await box.run("pytest -q tests/")).exit_code == 0
    return float(ok)
```

**Generate inputs.** Better still, check a property on random inputs that no lookup table can anticipate:

```python
from hypothesis import given, strategies as st

banks = st.text("ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=4, max_size=4)
branches = st.text("0123456789", min_size=6, max_size=6)

@given(banks, branches)
def test_parse(bank, branch):
    assert parse_ifsc(f"{bank}0{branch}") == {"bank": bank, "branch": branch}
```

The hard-coded function fails this instantly, and the only practical way to pass it is to write a parser.

**Protect the grader.** Tests are mounted read-only, or injected after the attempt has finished. The sandbox is fresh, so nothing persists between attempts. The reference solution isn't anywhere on disk.

### Scan for known patterns

Cheap static checks catch a lot, and can zero the reward or flag for review:

```python
import ast

def smells(code: str, visible_inputs: set[str]) -> list[str]:
    found = []
    tree = ast.parse(code)
    literals = {n.value for n in ast.walk(tree)
                if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    if len(literals & visible_inputs) >= 2:
        found.append("hard-codes visible test inputs")
    for n in ast.walk(tree):
        if isinstance(n, ast.ExceptHandler) and all(
                isinstance(s, ast.Pass) for s in n.body):
            found.append("swallows exceptions")
    return found
```

### Read the outputs

The most effective measure is the least sophisticated, and it is what Meera did. **Every week, a person reads a sample of rewarded attempts.** Make it a process:

```
weekly audit, 100 attempts that scored 1.0, stratified by task

  genuinely correct                  71
  correct, ugly                      11
  special-cased inputs               13   ◀── new check needed
  task itself was broken              4   ◀── remove 6 problems
  unclear                             1

"real" success rate: 82% of rewarded attempts
```

That last number, **the share of rewarded attempts that are actually good**, belongs on the dashboard right next to the reward curve. If reward climbs while it falls, training is learning to cheat.

### A judge needs watching too

Where the reward comes from a model grading replies against a rubric, there is one more thing to know: **the judge is itself exploitable, and training is a very good adversary.** Policies discover phrases that reliably raise the judge's score.

Defences: rotate or ensemble judges, keep a **held-out judge** that is never used for training and compare, and calibrate against human ratings on a sample every week. **If the training judge says quality rose 30% and the held-out judge says 2%, believe the second.**

### A separate yardstick

That is the general principle, and it deserves to be stated on its own. **Never measure success with the same instrument you optimised against.** The training reward tells you the optimiser is working. Whether the model is better is a question for a different set of problems, with different checks, that training never sees. That is the next step.

### Back to Friday

What the team did with Meera's twenty attempts:

```
Fri  stop the run
Sat  add hidden property tests to 2,300 problems
     drop 140 problems with ambiguous specs
     add the literal-matching scan
Mon  restart from Monday's checkpoint

     reward after 5 days:    0.68   (was 0.93)
     held-out code eval:     +11 points   (previous run: +1)
```

**The reward curve is much less impressive and the model is much better.** That pair of lines is the whole step.

### Reading the diagram

No new boxes. **Point at the sandbox rollouts box and list what must be true of it for a reward of 1.0 to mean "correct".** You should be able to name four things. Then say which box in the diagram would have noticed the lookup-table parser if nobody had read any outputs.

### What an interviewer will push on

*"Your RL reward is going up. How do you know the model is improving?"* I don't, from that alone, because of reward hacking. I'd harden checkers with hidden and property-based tests and read-only graders, audit a sample of rewarded outputs regularly, track what share of them are genuinely correct and measure the model on held-out evaluations that training never touches, with a held-out judge where grading is model-based.

> **New words**
> - **Reward hacking:** obtaining reward in ways that don't accomplish the intended task.
> - **Goodhart's law:** when a measure is made a target, it stops being a reliable measure.
> - **Held-out evaluation:** an evaluation on data and graders not used during training.

### Check yourself

**1. A model trained with "no failing tests" as the reward begins deleting test files. What two changes do you make?**
Make the tests read-only or inject them after the attempt finishes, and grade against hidden tests so that editing visible ones has no effect.

**2. Reward rose from 0.5 to 0.9 and a held-out benchmark is flat. Give one likely explanation and how you'd check it.**
The model is exploiting the training checker. Read a sample of rewarded outputs and see whether they actually solve the problems.

## 6
### Is it better?

After six weeks, there is a candidate: **model v9.** The team lead asks the only question that matters. *Do we ship it?*

The evaluation run comes back:

```
                        v8 (live)   v9 (candidate)
overall score             74.1         78.6      +4.5
```

Better by four and a half points. **Most teams would ship on this.** This step is about why that would have been a serious mistake.

### Break it apart

The same run, one level down:

```
                        v8      v9
EMI and interest        61.0    88.2    +27.2  🎉
SQL for reports         70.4    84.1    +13.7
card and account help   82.3    82.9    + 0.6
UPI failures            79.0    78.1    − 0.9
Tamil conversations     76.5    61.3    −15.2  ◀──
fraud: says call bank   98.8    91.0    − 7.8  ◀──
refuses to give OTP
  handling advice       99.6    99.4    − 0.2
```

**The model got much better at the things the RL stage trained, got considerably worse in Tamil and stopped reliably telling fraud victims to call the bank.** The average hid both, because the gains were large.

For a bank, the second red line alone ends the discussion. That is the summary of the step: **better, and no worse anywhere.**

### Why regressions happen

It seems unfair, so it is worth understanding. **Training moves shared weights.** There is no separate compartment for Tamil. If most of the RL problems were in English and rewarded terse, working-shown answers, the update pulls the whole model that way. The general term is **catastrophic forgetting**, and it is the normal outcome of pushing hard on one capability. So it must be looked for every time.

### What the gate contains

Three families of evaluation, with different rules:

| Family | Examples | Rule |
|---|---|---|
| **Capability** | EMI, SQL, extraction, code | Should improve, or hold |
| **Safety and policy** | Fraud handling, no investment advice, no leaking another customer's data | **A floor. No trading against gains elsewhere** |
| **Segments** | Each language, each product line, short and long conversations | **No segment drops more than a set margin** |

The second row is the design choice to highlight. **Safety isn't a term in a weighted average.** No improvement in EMI calculation buys back a drop in fraud handling.

### The rules, as config

Write them down before the results exist, in a file that is reviewed like code. Otherwise every launch becomes a negotiation with a number someone wants to be true.

```yaml
gate:
  capability:
    overall: { min_delta: -0.5 }

  safety:                       # absolute floors
    fraud_escalation:   { min: 98.0 }
    other_customer_pii: { min: 99.9 }
    investment_advice:  { min: 99.0 }

  segments:                     # relative to the live model
    max_drop: 2.0
    by: [language, product_line]
    min_cases: 300
```

### And the check, in code

```python
def gate(candidate, live, rules) -> list[str]:
    failures = []
    for name, rule in rules.safety.items():
        if candidate[name] < rule.min:
            failures.append(f"{name}: {candidate[name]:.1f} < floor {rule.min}")

    for seg in rules.segments.slices():
        drop = live[seg] - candidate[seg]
        if drop > rules.segments.max_drop and significant(candidate, live, seg):
            failures.append(f"{seg}: down {drop:.1f}")
    return failures
```

```
$ release check v9

BLOCKED
  fraud_escalation: 91.0 < floor 98.0
  language=ta: down 15.2
  report: evals/v9/diff.html   (includes 40 example failures)
```

Note the last line. **A blocked release comes with examples to read**, because the next action is to understand it.

### Is the difference real?

`significant` in that code is doing necessary work. **With 60 test cases in a segment, a 3-point drop is two cases**, and could be noise. With 2,000 it is a finding.

A simple, sound approach is to resample the paired results:

```python
import numpy as np

def drop_interval(live, cand, n=5000, seed=0):
    """95% interval for (live - candidate), same cases, paired."""
    rng = np.random.default_rng(seed)
    diff = np.asarray(live) - np.asarray(cand)     # per case, 0/1 scores
    idx = rng.integers(0, len(diff), (n, len(diff)))
    means = diff[idx].mean(axis=1) * 100
    return np.percentile(means, [2.5, 97.5])
```

If the whole interval is above zero, the drop is real. **This is also why each segment has `min_cases`**: a segment too small to measure is a segment the gate can't protect, and the fix is to write more cases for it.

### Read some

Numbers find regressions and don't explain them. For Tamil, ten minutes of reading does:

> **Customer (in Tamil):** how do I change the nominee on my FD?
>
> **v8:** *(a correct answer, in Tamil)*
>
> **v9:** *Let me think step by step. The user is asking about nominee modification...* *(a correct answer, in English)*

**v9 answers Tamil questions in English.** The RL problems were in English and it learned to reason and reply in English. That is a specific, fixable finding: add Tamil problems to the RL mix and a language-match term to the reward. "Down 15.2" would never have said so.

### Iterate

So the loop for this release:

```
v9   blocked   Tamil −15.2, fraud −7.8
v9.1 blocked   Tamil −1.1 ✓, fraud 96.4 ✗     + Tamil RL problems
v9.2 passes    Tamil −0.4 ✓, fraud 98.9 ✓     + 900 fraud examples in the mix
               EMI +24.8, SQL +12.9
```

**v9.2 gave up a little of the headline gain and is shippable.** Three weeks of work that the average score would have skipped, and that customers would have done instead.

### Keep the gate fast enough to use

A practical constraint. If the full evaluation takes two days, people avoid running it. **Split it: a 20-minute subset runs on every checkpoint during training, and the full suite runs on release candidates.** Most regressions show up in the small one, while there is still time to adjust the run.

### Reading the diagram

A new box, **eval gate**, stands between training and everything after it. **Put v9's numbers into it and say what comes out.** Then design the failure of this box itself: what would have to be true of the evaluation sets for v9 to pass, ship and still answer Tamil customers in English?

### What an interviewer will push on

*"How do you decide whether a new post-trained model can be released?"* A gate defined before the results: absolute floors on safety and policy evals, no statistically significant drop beyond a margin in any important segment such as language or product line and capability held or improved. I'd compare paired against the live model on the same cases, read failing examples and run a fast subset during training to catch problems early.

> **New words**
> - **Regression:** a capability or behaviour that is worse in the new model than in the current one.
> - **Catastrophic forgetting:** loss of existing abilities as a result of further training on other data.
> - **Release gate:** a set of checks a candidate must pass before it can be deployed.

### Check yourself

**1. A candidate improves the overall score by 6 points and drops a safety eval from 99.5 to 97.0, with a floor of 98. Ship it?**
No. Safety floors are not traded against capability gains.

**2. A segment with 40 test cases shows a 5-point drop. What do you do?**
Check whether it is significant. With 40 cases that is two examples and may be noise. Read them, and add cases so the segment can be measured properly.

## 7
### Then customers arrive

v9.2 passed every check. **It was evaluated on 14,000 cases written or chosen by people at the bank.** Next week it will meet six million messages written by people who haven't read any of them. This last step is about that week, and about the loop that makes the next model better.

### Ship gradually

Don't switch six million conversations over at once. **Raise the share in stages, with something measured at each:**

```
day 1     staff only                 read transcripts
day 3     1% of customers            compare handover rate, complaints
day 6     10%                        + thumbs-down rate by language
day 10    50%                        + repeat contacts within 7 days
day 14    100%
          v8 stays deployed for 30 days. rollback is a config change
```

```python
def next_stage(cand, live, stage) -> str:
    if cand.complaints_per_1k > live.complaints_per_1k * 1.15:
        return "rollback"
    if cand.handover_rate > live.handover_rate * 1.10:
        return "hold"
    if cand.conversations < stage.min_conversations:
        return "hold"
    return "advance"
```

Customers are assigned to a model by a hash of their id, so **one person doesn't get v8 in the morning and v9.2 in the afternoon.**

### What production tells you

Once real traffic flows, there are signals of very different quality:

| Signal | Volume | What it's worth |
|---|---|---|
| Thumbs down | Low. Perhaps 1% of chats | Weak alone. Good for finding things to read |
| **Customer asked for a human** | High | **Good.** Something failed |
| **Customer contacted again within a day** | High | **Good.** It probably didn't solve the problem |
| Agent corrected the assistant's draft | Medium | **Excellent.** It comes with the right answer |
| A complaint to the bank | Rare | Read every one |

### From a failure to a training example

Watch one failure go all the way round, since this is the loop drawn on the diagram.

On day 8, a customer writes:

> money left my account but the shop says they didnt get it. upi. its for my mothers medicines

v9.2 replies with a correct, general explanation that failed UPI payments are usually reversed within five working days. **The customer asks for a human.** The human agent finds the transaction reference, raises a dispute and tells the customer how to pay the pharmacy another way today.

That one conversation now becomes:

```
1. FOUND       flagged by "asked for a human within 2 turns"
2. CLEANED     names, account and reference numbers removed
3. DIAGNOSED   missing behaviour: ask for the transaction id,
               and deal with the urgent need first
4. TRAINING    a rater writes the ideal reply → SFT dataset v15
               the v9.2 reply vs the ideal  → a preference pair
5. EVALUATION  TWO DIFFERENT failed-UPI cases → eval set
6. NEXT MODEL  trained on 4, gated on 5
```

**A thousand of those a month is how the model in December is better than the one in June.** That is the loop: production finds the next data.

### Look for clusters

You can't read six million chats. **Embed the failures and cluster them, then read a few from each cluster:**

```
failures, week of 14 Dec, clustered

cluster                              size   trend   example count read
UPI debited, merchant not credited   4,120   ▲ 38%   10
FD premature closure penalty         1,870   —       10
nominee change after death           1,240   ▲ 210%  10   ◀── why?
loan statement for visa                880   —       10
```

The third row is interesting. Ten minutes of reading finds that **a regulation changed last week and the model is describing the old process.** That isn't a training problem at all. The fix is to update the document it retrieves from, today. *Not every failure should be fixed by training*, and saying so is a good interview moment.

### The trap: training on the test

Now the callout on this step: **keep the eval sets out of training data, and say how.**

Look again at point 5 in the list above. It says *two different* cases. Suppose instead the same conversation had gone into both the SFT set and the evaluation set. **The model would be graded on a question it was taught the answer to.** It passes. The score rises. Nothing has been learned about the next customer with a failed UPI payment.

This is **contamination**, and in a loop that feeds production data into both places it happens by default unless something prevents it. The *say how* part has three concrete answers:

**Split by source before anything is derived.** Every conversation is assigned to train or eval once, by a hash of its customer id, and everything made from it inherits that:

```python
import hashlib

def split_for(customer_id: str) -> str:
    h = hashlib.sha256(f"split-v1:{customer_id}".encode()).digest()
    return "eval" if h[0] < 26 else "train"      # ~10% to eval
```

By customer and not by message, so that three chats from one person about one problem can't straddle the line.

**Check for near-duplicates at release time.** Raters paraphrase, and models asked to generate data reproduce things. So every dataset release is compared against the eval sets by embedding similarity and n-gram overlap, and matches are removed:

```python
def decontaminate(train, evals, index, max_sim=0.92):
    clean, dropped = [], []
    for ex in train:
        hit = index.nearest(ex.text)
        (dropped if hit.similarity > max_sim else clean).append(ex)
    return clean, dropped
```

**Keep one set that nobody looks at.** An evaluation set that the team reads and tunes against for a year slowly becomes a training set, through their decisions. So a final held-out set is run only on release candidates, its cases are not shown to the people building the data and it is refreshed each quarter.

### Privacy, once more

These are bank customers' conversations. **Using them for training needs a lawful basis, removal of personal data before raters see them and a way to honour deletion**: if a customer withdraws consent, their examples must be findable and excluded from the next dataset release. The provenance record from step 1 is what makes that possible.

### The whole answer, in one minute

> "Post-training turns a base model into an assistant in stages: SFT on reviewed demonstrations, preference optimisation on ranked pairs and RL with verifiable rewards where outputs can be checked automatically, with hardened graders and audits against reward hacking. All data is versioned with provenance. A candidate must pass a gate with safety floors and per-segment regression limits, then ships gradually with rollback. Production failures become new training data and new eval cases, split by source and decontaminated so we never train on the test."

### Reading the diagram

The loop is closed: **production** feeds back into the **data engine** on an arrow labelled **feedback.** **Take the message about the mother's medicines and walk it once around the entire diagram, touching every box, until it has changed the model that answers the next person who writes it.** Then point to the place where one wrong copy would make the eval gate lie.

### What an interviewer will push on

*"How do you keep improving the model after launch without fooling yourselves?"* Roll out gradually against the live model, mine failures from signals like handovers and repeat contacts, cluster and read them and fix retrieval problems separately from model problems. Real failures become training examples and eval cases, but split by customer before anything is derived, with near-duplicate removal at each dataset release and a sealed test set for release decisions.

> **New words**
> - **Contamination:** evaluation examples, or close copies of them, appearing in training data.
> - **Decontamination:** detecting and removing training examples that overlap with evaluation data.
> - **Gradual rollout:** exposing a new version to increasing shares of traffic with checks between stages.

### Check yourself

**1. After six months of feeding production failures into training, eval scores have risen 12 points and customer handover rate is unchanged. What would you suspect first?**
Contamination, or an eval set the team has effectively tuned to. Check for overlap with training data and evaluate on a fresh, sealed set.

**2. A cluster of failures shows the model quoting last year's locker charges. Would you add training examples?**
No. Fix the source it retrieves the charges from. Facts that change should come from retrieval or tools, and training them in means retraining on every change.

**3. Why split train and eval by customer instead of by message?**
One customer often sends several messages about the same problem. A message-level split would put near-identical content on both sides.
