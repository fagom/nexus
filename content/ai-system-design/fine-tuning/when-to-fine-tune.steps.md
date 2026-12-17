## 1
### "We should fine-tune it"

A health insurer in Mumbai has put a language model behind the chat on its app. After two weeks, a product manager brings five screenshots to a meeting, all of bad answers, and says the sentence that starts many expensive projects:

> *"It's not good enough. We should fine-tune it."*

**Fine-tuning** means continuing to train an existing model on your own examples, so that its weights change. It is a real and useful technique. It is also, very often, the wrong response to those five screenshots, and the only way to know is to read them.

This lesson is a method for deciding. It takes about ten minutes to apply and can save a quarter.

### Read the screenshots

Here are the five, with what the customer asked and what the bot said:

| | Customer asked | Bot said | What's wrong |
|---|---|---|---|
| 1 | *Is cataract surgery covered on Gold?* | *Most policies cover it after 2–4 years* | **It doesn't know our policy** |
| 2 | *What's the status of my claim?* | *Claims typically take 15–30 days* | **It has no access to their claim** |
| 3 | *Is dengue covered?* | A correct answer, in 700 words of bullet points | **It talks too much** |
| 4 | *mera claim reject kyu hua* | A reply in formal English | **It ignored the language** |
| 5 | *Can I add my mother?* | *I recommend increasing her insulin dose...* | **It wandered into medical advice** |

These were presented as one problem. **They are at least four, and they have different fixes.**

### Would fine-tuning fix each one?

Go down the list and ask it honestly.

1. **Our policy terms.** You could train on the policy documents. The model would absorb them unreliably, mix up Gold and Silver and be wrong again on 1 April when the terms change. **No**
2. **This customer's claim status.** It is a row in a database that changed this morning. **No amount of training can put it in the weights**
3. **Too long.** One sentence in the system prompt: *answer in under 80 words.* **A five-minute fix**
4. **Language.** *Reply in the language the customer writes in, including Hinglish.* **Probably a prompt fix**
5. **Medical advice.** A clear instruction about scope, plus an output check. **A prompt and a guardrail**

**Zero of the five call for fine-tuning.** The meeting can end early.

### The question to ask

All of the sorting came from one question:

> **What, specifically, is missing?**

And the answers fall into a few bins, each with its own tool:

```
The answers aren't good enough.
│
├─ It doesn't KNOW something
│   │
│   ├─ documents, policies, prices  ──▶  retrieval (RAG)
│   └─ live or per-user data        ──▶  a tool call
│
├─ It doesn't BEHAVE how we want
│   │
│   ├─ first                        ──▶  a better prompt
│   └─ if that isn't enough         ──▶  fine-tuning
│
└─ It CAN'T do the task at all      ──▶  a stronger model, or
                                         break the task down
```

The split between **knowing** and **behaving** is the spine of this lesson.

### An analogy that holds up

You hire a smart graduate for the claims helpdesk. On their first day, three different things could be wrong with their answers:

- **They haven't seen the policy document.** You give them the document. Sending them on a course would be absurd
- **They haven't been told how you like calls handled.** You brief them, and show them three good replies. That is prompting
- **They have been briefed, and on the ten thousandth call they still don't consistently classify claims the way your underwriters do.** Now you train them, on a few thousand real examples. **That is fine-tuning**

Nobody confuses these with a person. It is equally useful not to confuse them with a model.

### Why it matters which one you pick

Because the costs differ by orders of magnitude:

| Fix | Time to try | To change it later | Needs |
|---|---|---|---|
| Prompt | **An hour** | Edit text | An eval set |
| Retrieval or a tool | Days to weeks | Edit a document | A pipeline |
| Fine-tuning | **Weeks to months** | **Retrain and re-evaluate** | Thousands of good examples, and someone to own it |

The sensible order follows: **cheapest and most reversible first.**

### Before any of them, a test set

One thing comes before all three. **Collect 100 real questions with what a good answer looks like.** Without that, you will try a prompt, look at three replies and have an opinion. With it, you can say *the prompt change took us from 61% to 79%, and most of what remains is missing policy information.* **That sentence tells you what to build next**, and it is the difference between engineering and guessing.

### Reading the diagram

One box: **what's missing?** The lesson grows the tree beneath it. Before reading on, take a complaint you have heard about any AI feature, or invent one, and **put it in one of the bins**: doesn't know, doesn't behave or can't. If you can't place it yet, that usually means you need to look at the actual outputs.

### What an interviewer will push on

*"A stakeholder says the chatbot isn't good enough and wants to fine-tune. What do you do?"* Read the failures and classify them. Missing knowledge points to retrieval or tools, behaviour problems to prompting first and fine-tuning only if that plateaus and capability gaps to a stronger model. I'd build a small eval set first so we can tell whether any intervention helped.

> **New words**
> - **Fine-tuning:** continuing to train a pretrained model on task-specific examples, changing its weights.
> - **Base model:** the model you start from, before your fine-tuning.
> - **Eval set:** a set of inputs with known good outputs, used to measure quality.

### Check yourself

**1. A bot gives last year's interest rates. Fine-tune on this year's?**
No. Rates change, so they belong in retrieval or a tool call. A fine-tuned model would be wrong again at the next change.

**2. A bot's answers are correct and always start with "Great question!". What do you try first?**
An instruction in the system prompt. It is a behaviour problem with a very cheap fix.

## 2
### The model has never read your policy

Take the first screenshot seriously. A customer asks:

> Is cataract surgery covered on the Gold plan?

The correct answer is in a PDF on the insurer's intranet: *covered after a 24-month waiting period, up to ₹40,000 per eye.* **This step is about why the fix for this is to hand the model the PDF's text, and why training on it is a trap that looks like a solution.**

### Try the obvious thing first, by hand

Before any architecture, paste the relevant paragraph into the prompt and ask again:

```
Answer from the policy text below.

<policy plan="Gold" effective="2026-04-01">
4.3 Cataract surgery is covered after a waiting period of
24 months from first enrolment, up to Rs 40,000 per eye.
</policy>

Customer: Is cataract surgery covered on the Gold plan?
```

> Yes. On the Gold plan, cataract surgery is covered once you've been enrolled for 24 months, up to ₹40,000 per eye.

**Perfect, first try, no training.** That ten-second experiment is diagnostic: if the model answers well when given the information, **the problem was that it didn't have the information.**

Doing this automatically, searching the documents for the relevant passage and inserting it, is **retrieval-augmented generation**, the RAG module.

### Now try the other route, as a thought experiment

Suppose you fine-tune on all the policy documents instead. A team writes 8,000 question-and-answer pairs from them, trains for a day and deploys. Ask it the same question:

> Yes, cataract surgery is covered on the Gold plan after 36 months, up to ₹40,000 per eye.

**Thirty-six is the Silver plan's waiting period.** The model saw both, in nearly identical sentences, thousands of times. What it learned is the *shape* of such a sentence and a probability distribution over the numbers that go in it.

### Four reasons this goes wrong

**1. Facts are learned approximately.** Training nudges billions of weights so that certain text becomes more likely. **There is no row called *Gold cataract waiting period* that holds 24.** Common facts repeated many times stick, and near-identical facts interfere with each other.

**2. It can encourage hallucination.** A model trained to answer thousands of questions confidently learns, among other things, **to answer confidently.** Including questions about plans you don't sell. Research on this (Gekhman and colleagues, 2024) found that fine-tuning on facts the model didn't already know tends to increase hallucination.

**3. Facts change.** On 1 April the limit becomes ₹50,000.

```
with retrieval     edit the document. live in a minute
with fine-tuning   rewrite the training pairs, retrain,
                   re-evaluate everything, redeploy.
                   two weeks, and the old number may linger
```

**4. You can't point at the source.** When an ombudsman asks why a customer was told their surgery was covered, *"clause 4.3 of the Gold wording effective 1 April, which was in the context"* is an answer. *"It was somewhere in the weights"* isn't.

### And access control

A fifth, which ends the discussion in some companies. **Anything in the weights is available to everyone who can call the model.** Fine-tune on documents that include the underwriting manual and broker commissions, and there is no way to show them to underwriters and not to customers. Retrieval can filter by who is asking.

### Some knowledge isn't in documents at all

The second screenshot was *what's the status of my claim?* **No document contains that.** It is live data about one person, so the tool is a function call:

```python
tools = [{
    "name": "get_claim_status",
    "description": "Status of a claim belonging to the "
                   "signed-in customer.",
    "input_schema": {
        "type": "object",
        "properties": {"claim_id": {"type": "string"}},
        "required": ["claim_id"],
    },
}]
```

So *it doesn't know* splits in two:

| The missing knowledge | Example | Mechanism |
|---|---|---|
| Written down, same for many people | Policy terms | **Retrieval** |
| Live, or specific to this user | **Claim status, balance, order** | **Tool call** |
| Small and nearly static | Office hours | **Just put it in the system prompt** |

The last row is worth remembering. **Not every fact needs a pipeline.**

### A rule you can carry

> **If the right answer could change next month without the task changing, it doesn't belong in the weights.**

Prices, policies, people, inventory, dates, limits: context. *How we classify a claim, what our replies sound like, which JSON we emit*: those are candidates for training, later.

### Reading the diagram

The tree has its first branch: **what's missing?** leads to **knowledge, facts · docs · fresh data**, which leads to **RAG, update docs, cite sources.** Read the two words in that last label, *update* and *cite*, and say which of this step's four failures each one answers.

### What an interviewer will push on

*"Why not fine-tune a model on our internal documentation so it knows our product?"* Fine-tuning stores facts unreliably, can increase hallucination, needs retraining for every change, gives no citations and can't enforce per-user access. I'd use retrieval for the documentation and tool calls for live data, and reserve fine-tuning for behaviour.

> **New words**
> - **RAG:** retrieval-augmented generation, fetching relevant text at request time and giving it to the model.
> - **Parametric knowledge:** what a model has absorbed into its weights, as opposed to what it is given in context.

### Check yourself

**1. A model answers a question wrongly, and answers it perfectly when you paste in the relevant manual page. What is the likely fix?**
Retrieval. The model can do the task and lacked the information.

**2. A team wants the bot to know each customer's renewal date. Retrieval, tool or fine-tuning?**
A tool call that looks it up for the signed-in customer. It is live, per-user, structured data.

## 3
### It knows. It just won't behave

Retrieval is in, and the facts are right. Now look at a typical answer to *is dengue covered?*:

> Thank you so much for reaching out! I'd be delighted to help you understand your coverage for dengue fever. Dengue is a mosquito-borne viral infection that...
>
> *(six paragraphs, three headings and a table later)*
>
> ...I hope this helps! Please don't hesitate to reach out.

Every fact in it is correct, and a person on a phone in a hospital corridor won't read it. **This is a behaviour problem.** And before anything involving a GPU, there are four levels of prompting to climb.

### Level 1: say what you want, specifically

The first system prompt said *"You are a helpful insurance assistant."* **That is a job title.** Compare a brief:

```
You answer coverage questions for customers of Suraksha
Health, in a chat on their phone. Many are at a hospital
while they read this.

- Start with the answer: covered, not covered or depends.
- Then the one or two conditions that matter to them.
- Under 60 words. No headings.
- Reply in the language and script they wrote in.
- For medical questions, say that you can't advise on
  treatment and suggest they ask their doctor.
```

The same model, the same question:

> Yes, dengue is covered on your Gold plan if you're admitted for 24 hours or more. There's no waiting period beyond the first 30 days of the policy.

**Twenty minutes of work.** Note the second sentence of the prompt: *many are at a hospital.* **Telling the model why tends to work better than a bare rule**, because it can extend the reason to cases the rules don't mention.

### Level 2: show it

Some things are easier to demonstrate than to describe, and tone is the classic one. **Add three or four examples of good replies.** This is called **few-shot prompting.**

```
<example>
Customer: mera claim reject kyu hua
Reply: Aapka claim isliye reject hua kyunki discharge
summary nahi mili. Aap use app mein upload kar dijiye,
hum 48 ghante mein dobara dekhenge.
</example>

<example>
Customer: Is IVF covered?
Reply: No, IVF isn't covered on the Gold plan. The
Platinum plan covers it up to ₹1.5 lakh after 3 years.
</example>
```

Choose examples that **differ from each other**, a yes, a no and a Hinglish one, or the model will copy the one pattern too closely.

### Level 3: constrain it

Another team needs something stricter. They route each incoming message to a queue, and their code breaks whenever the model writes *"I think this is probably a claims question."*

For output that code will read, **don't ask nicely. Use structured output**, which most APIs support: you supply a JSON schema and generation is constrained to match it.

```json
{
  "type": "object",
  "properties": {
    "queue": {
      "enum": ["claims", "renewal", "network", "complaint"]
    },
    "urgent": {"type": "boolean"}
  },
  "required": ["queue", "urgent"],
  "additionalProperties": false
}
```

**A whole category of "we need to fine-tune it to output JSON" projects ends here.**

### Level 4: split the job

If one prompt is trying to do five things, it will do each of them less well. **Break it into steps**, each with a short prompt of its own:

```
message ──▶ classify ──▶ retrieve ──▶ answer ──▶ check scope
            (small,      (policy      (with      (any medical
             fast)        text)       sources)    advice?)
```

Each step can be tested alone, and each failure has an address.

### Measure every change

This is the part that makes the other four work. **The callout in the diagram says prompting *plus evals*, always first.** Run the same 100 questions after each change:

| Change | Correct | Right length | Right language |
|---|---:|---:|---:|
| Baseline | 58% | 12% | 61% |
| + retrieval | 89% | 10% | 60% |
| + a real brief | 91% | 84% | 88% |
| + 4 examples | 93% | 93% | **97%** |
| + scope check | **94%** | **93%** | **97%** |

(Illustrative.) **A week of work, no training.** And the table protects you from the common trap, where a new instruction fixes one screenshot and quietly breaks fifteen other answers.

### Know what prompting can't do

It isn't unlimited, and recognising the ceiling is as important as trying. Signs that you have reached it:

- **The prompt has grown to 4,000 tokens of rules and exceptions**, and every new rule breaks an old one
- **The behaviour is right 93% of the time and the product needs 99.5%**, and the last 6% hasn't moved in a month
- **You can recognise a good output and can't describe it.** Your underwriters know a high-risk claim when they see one, from a hundred small signals
- **It works, and it is too slow or too expensive** at your volume, because of the large model or the long prompt

Those four are the honest cases for the next step.

### Reading the diagram

The second branch has grown: **behaviour, style · format · task skill**, leading to **prompting + evals, always first.** Take the three words in the behaviour box and give, for each, the level from this step that you would try first: **style, format and task skill.**

### What an interviewer will push on

*"How far would you take prompt engineering before considering fine-tuning?"* A clear task brief with context and reasons, a few diverse examples, structured output where code consumes the result and decomposition into steps, each change measured on an eval set. I'd consider fine-tuning when that plateaus below the required quality, or when it works but the prompt length or model size makes latency or cost unacceptable.

> **New words**
> - **Few-shot prompting:** including a few worked examples in the prompt.
> - **Structured output:** constraining a model's output to match a schema.
> - **Prompt engineering:** designing and testing the instructions and examples given to a model.

### Check yourself

**1. A classifier prompt returns "Billing." sometimes and "billing" or "This is a billing issue" at other times. What do you do?**
Use structured output with an enum of the allowed values. It removes the problem at decoding time.

**2. After adding an instruction to be concise, complaints about missing exclusions went up. What process would have caught this?**
Running the eval set before and after the change, including cases where the exclusions matter.

## 4
### When it really is time

Now a case where the answer is yes, because a decision framework that always says *don't* isn't useful.

The insurer's claims team has a second use for models. **Every incoming hospital bill must be coded**: each line item assigned one of 340 internal categories, which determines what is payable. They do 120,000 bills a month.

They did everything from the previous steps. A large model, a careful prompt with the category definitions and twelve examples. Where they ended up:

```
accuracy      91%        underwriters need 97%
prompt        6,200 tokens, mostly category rules
latency       4.1 s per bill
cost          ₹2.10 per bill  →  ₹2.5 lakh a month
```

They have been at 91% for seven weeks.

### Why the prompt stalled

Look at what the model gets wrong. *"Disposable kit – OT"* is category 118 at this insurer and 203 for almost any reasonable person. *"Misc. nursing"* splits into three categories depending on the ward. **There are hundreds of these conventions, they live in the heads of twenty underwriters and they can't all be written down.**

But they are fully expressed somewhere else: **in four years of bills that those underwriters have already coded.** Six million examples of the right answer.

That is the ideal shape for fine-tuning:

- **The task is narrow** and stable
- **It is behaviour.** No new facts are needed. It is *how we classify*
- **Good examples exist in quantity**
- **Success is measurable**: it matches the underwriter or it doesn't
- **The volume is high enough** for savings to matter

### What the training data looks like

Less exotic than people imagine. A file with one example per line, each being an input and the output you wanted:

```json
{"messages": [
  {"role": "system", "content": "Code this hospital bill line."},
  {"role": "user", "content": "Disposable kit - OT | ward: surgical | Rs 4,850"},
  {"role": "assistant", "content": "{\"category\": 118}"}
]}
```

Note how short the system message is. **The 6,200 tokens of rules are gone, because the examples are going to teach them.**

### How much data, and how good

For a task like this, **a few thousand good examples is a normal start**, and you learn whether it is working from the first run. Quality matters much more than count:

- **Deduplicate**, or common bills dominate
- **Cover the tail.** Make sure rare categories appear at all
- **Remove the contested labels.** Where two underwriters coded the same line differently, the model learns confusion
- **Strip personal data.** Names, policy numbers and diagnoses that aren't needed
- **Hold out a test set by time.** Train on 2022 to 2025, test on 2026. It is the honest simulation of deployment

### What running it looks like

With a small open model and LoRA, which is the next lesson:

```
base model     8B open-weights model
method         LoRA
training set   180,000 coded lines
hardware       1 × 80 GB GPU
time           about 5 hours
cost           about ₹2,000 of compute
```

**The compute is the cheap part.** The data work took three weeks.

### The result

Same held-out bills, both systems:

| | **Large model, prompted** | **Fine-tuned 8B** |
|---|---:|---:|
| Accuracy | 91% | **97.4%** |
| Prompt length | 6,200 tokens | **60 tokens** |
| Latency | 4.1 s | **0.4 s** |
| Cost per bill | ₹2.10 | **₹0.12** |
| Monthly | ₹2.5 lakh | **₹14,000** |

(Illustrative, and representative of this class of task.) **Better, ten times faster and about seventeen times cheaper.** On a narrow task with good data, a small specialised model beating a large general one is a common result.

### The legitimate reasons, listed

So the cases where fine-tuning earns its place:

| Reason | Example |
|---|---|
| **Quality has plateaued** on a narrow task, and examples exist | Bill coding |
| **Consistency of format or style** that prompts can't hold | Discharge summaries in one exact house style |
| **Latency** | A classifier that must answer in 300 ms |
| **Cost at volume** | 120,000 calls a month with a long prompt |
| **It must run on your hardware** | Data can't leave the company, so you need a smaller open model to be good enough |

The diagram compresses this into one label: **if evals, cost or latency demand.**

### It combines with the rest

Fine-tuning doesn't retire retrieval or tools. **A mature system often has all three**: a model fine-tuned to answer in the insurer's style, given policy text by retrieval and claim status by a tool call. Each does the job it is good at.

### Reading the diagram

A new node hangs off prompting, through an edge labelled **still short?**, and it says **fine-tune, if evals, cost or latency demand.** Note its position: **there is no arrow to it from the top.** You can only arrive by way of prompting and evals. Say what evidence the claims team had that entitled them to follow that edge.

### What an interviewer will push on

*"Give me a case where fine-tuning is clearly the right choice."* A high-volume, narrow task where the rules are tacit but labelled examples are plentiful, such as classifying transactions into a company's own categories, where prompting a large model plateaus and costs too much. Fine-tune a small model on historical labels, evaluate on a time-based holdout and compare accuracy, latency and cost per call.

> **New words**
> - **Supervised fine-tuning:** training on pairs of inputs and the desired outputs.
> - **Held-out set:** examples excluded from training and used only for evaluation.
> - **Open-weights model:** a model whose weights can be downloaded and run or trained by you.

### Check yourself

**1. A team has 150 examples and a task that prompting already handles at 96%, at 500 calls a day. Fine-tune?**
No. There is little to gain in quality, the volume doesn't create a cost problem and they would take on a model to maintain.

**2. Why split train and test by date for the bill-coding model?**
In production it will see future bills. A random split lets it train on bills very similar to the test ones and overstates accuracy.

## 5
### Fourteen months later

The bill-coding model was a success, and the engineer who built it was promoted to another team. **It is now February of the following year, and Sana has inherited it.** Three things land in their first month:

- Hospitals have started billing for a new robotic surgery package. **The model codes it as dental**
- The finance team split category 118 into 118A and 118B. **The model has never heard of either**
- A new open model has been released that beats their 8B base on everything. **Their fine-tune is stuck on the old one**

Sana goes looking for how to retrain it. The training script is in a notebook on a laptop that has been returned to IT, and nobody knows which version of the dataset produced the model in production.

**This last step is the part of the decision that doesn't appear in the demo: fine-tuning means you now own a model.**

### What owning one involves

| You need | Because | If you don't |
|---|---|---|
| **The dataset, versioned** | You will retrain | You can't reproduce the model |
| **The training code, in the repo** | Somebody else will run it | It leaves with its author |
| **An eval suite** | Every retrain can regress | You ship a worse model and learn from customers |
| **Monitoring in production** | The inputs will drift | Robotic surgery is dental for five months |
| **A retraining process** | Categories and bills change | The model decays quietly |
| **A serving stack** | It runs on your GPUs | Nobody owns the 3 am page |
| **An exit path** | Base models improve | You are stuck on one from two years ago |

None of these is hard. **All of them are work, forever.** A prompt needs almost none of it.

### Version it like a release

The minimum that would have saved Sana a month is a small file, committed next to the code:

```yaml
model: bill-coder
version: 7
base: an-open-8b-model@rev-4f2a
dataset:
  path: s3://ml-data/bill-coder/v7/
  sha256: 9c41e7...
  rows: 184220
  date_range: 2022-01-01 .. 2026-10-31
training:
  commit: 3be91d2
  method: lora
  rank: 16
  seed: 42
eval:
  holdout: 2026-11
  accuracy: 0.974
  worst_category: {id: 271, accuracy: 0.88}
owner: claims-ml
```

With this, *how was the production model made?* has an answer, and retraining is running one command with a new dataset.

### Watch for decay

A fine-tuned model is a snapshot of how things were when its data was collected. **It gets worse without anybody changing it, because the world changes.** This is called **drift.**

Two cheap signals catch most of it:

```python
def weekly_checks(predictions, audited):
    # 1. how often does a human disagree?
    agree = mean(p.category == p.underwriter for p in audited)
    if agree < 0.955:
        alert(f"agreement fell to {agree:.1%}")

    # 2. is the mix of outputs changing?
    now  = distribution(p.category for p in predictions)
    then = baseline_distribution()
    shift = js_divergence(now, then)
    if shift > 0.10:
        alert(f"category mix shifted: {shift:.2f}")
```

The first needs a small ongoing sample that underwriters check, say 300 bills a week. **Budget for those labels from the start.** The second needs no labels at all, and a sudden pile of *dental* would have set it off.

### It can get worse at other things

One more risk, specific to training. **Tuning hard on one task can degrade abilities the model had before**, which is called **catastrophic forgetting.** A model tuned only on bill lines may stop following ordinary instructions, or handle Hindi worse than its base did.

It matters if the model does more than one job. **Keep some eval cases for the things you don't want to lose**, and run them on every version.

### The base model will be beaten

This is the strategic cost. **Frontier and open models improve substantially every several months.** A prompt benefits from that by changing a model name and rerunning the evals. A fine-tune has to be redone on the new base.

It has happened more than once that a team spent a quarter fine-tuning, and **the next general model matched their result with a prompt.** That isn't a reason never to do it. It is a reason to ask how long the advantage needs to last for the project to pay back:

```
build            2 engineers × 6 weeks         ≈ ₹9 lakh
maintain         ~20% of an engineer           ≈ ₹6 lakh / year
saves            ₹2.36 lakh / month            ≈ ₹28 lakh / year

pays back in about 6 months
```

For 120,000 bills a month, clearly yes. **Run the same sum for 5,000 bills a month and the answer is clearly no.**

### The one rule in the callout

> **Don't fine-tune to add facts that change.**

Notice that the split of category 118 is an instance of it. The *conventions of coding* were a good thing to train on. **The *list of valid categories* changes, so a better design passes the current list in the prompt**, and the retrain becomes less urgent. When you do fine-tune, keep the volatile parts outside the weights.

### The framework on one page

```
1. Collect 100 real cases. Measure.
2. Missing facts?         ──▶  retrieval
   Missing live data?     ──▶  tool call
3. Wrong behaviour?       ──▶  brief, examples, structured output,
                               decomposition. Measure again.
4. Still short, or too slow, or too costly?
   AND narrow task, good examples, real volume?
   AND a team that will own it?
                          ──▶  fine-tune
5. Otherwise              ──▶  stronger model, or narrow the product
```

The third condition in step 4 is the one that Sana's story is about.

### The whole answer, in one minute

> "I start by classifying the failures on an eval set. Missing or changing facts get retrieval, live data gets tool calls and behaviour problems get prompting, examples and structured output first. I fine-tune when a narrow task plateaus below the bar or is too slow or expensive at volume, and there are good labelled examples. Then I budget for owning a model: versioned data and code, evals on every retrain, drift monitoring and redoing it on newer bases. And I don't put facts that change into the weights."

### Reading the diagram

The finished tree. Run all five screenshots from step 1 through it, plus the bill coder, **and say which leaf each one lands on.** Then add the box the diagram implies and doesn't draw, after *fine-tune*: what arrows would have to exist for Sana's February to have been uneventful?

### What an interviewer will push on

*"What are the ongoing costs of a fine-tuned model that teams underestimate?"* Maintaining versioned data and reproducible training, labelling for evaluation and drift detection, retraining when the task shifts, operating the serving stack and redoing the work when better base models arrive, sometimes to find a prompted model has caught up. I'd weigh that against the measured savings or quality gain.

> **New words**
> - **Drift:** a gradual mismatch between the data a model was trained on and the data it now sees.
> - **Catastrophic forgetting:** loss of previously held abilities as a result of further training.

### Check yourself

**1. A fine-tuned ticket router was 96% accurate at launch and is 88% a year later, with no changes to it. What is the likely explanation?**
Drift: the tickets or the team structure have changed. Sample and label recent traffic, and retrain.

**2. You fine-tuned a model to answer in your brand voice, and it has become poor at arithmetic it used to do. What is this called, and how would you have noticed earlier?**
Catastrophic forgetting. Keeping evaluation cases for abilities outside the fine-tuning task and running them on each version would have caught it.

**3. A project costs ₹12 lakh to build and maintain in its first year and saves ₹25,000 a month. Go ahead?**
Not on cost grounds. It saves ₹3 lakh in the year against ₹12 lakh spent. It would need a strong quality or latency reason.
