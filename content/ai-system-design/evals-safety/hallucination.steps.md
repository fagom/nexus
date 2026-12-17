## 1
### The medicine that doesn't exist

A pharmacy chain in Kochi adds an assistant to the tablets its counter staff use. A new employee has a customer in front of them holding a prescription, and types:

> what's the paediatric dose of Cefrovane syrup for a 4 year old

The assistant replies:

> For Cefrovane oral suspension, the usual paediatric dose is 8 mg/kg/day in two divided doses. For a 4-year-old weighing about 16 kg, this is approximately 64 mg twice daily. Administer after food and complete the full 7-day course.

It is clear, correctly structured and reassuringly specific. **There is no medicine called Cefrovane.** The doctor's handwriting said something else, the employee misread it and the assistant produced a complete dosing schedule for a drug that doesn't exist, for a child.

This is a **hallucination**: a model stating something false or unsupported, in the same fluent voice it uses for things that are true. This lesson is about why it happens and how to build systems where it does much less harm.

### Why it happens

It helps to drop the word *hallucination* for a moment, because it suggests a malfunction. **The model was working normally.**

A language model is trained to do one thing: given some text, predict what text comes next. Put yourself in that position. The text so far is a question about the paediatric dose of a syrup. **What usually comes next, in all the medical text ever written?** A dose in mg/kg, a number of divided doses, a note about food and a course length.

```
"the paediatric dose of ____ syrup is"

what the training data overwhelmingly says follows:
    a number, "mg/kg", "divided doses", "after food"

what it almost never says:
    "I have never heard of this product"
```

**The model completed the pattern.** For a real and common drug, the pattern and the truth coincide, which is why it is usually right. For a drug that doesn't exist, **the pattern is still there and the truth isn't.**

### There is no lookup that fails

This is the part that trips up engineers in particular, so it is worth making explicit. In a database:

```sql
SELECT dose FROM drugs WHERE name = 'Cefrovane';
-- 0 rows
```

**Not found is a natural outcome.** The system has to go out of its way to make something up.

A language model is the reverse. **There is no table and no miss.** Every prompt produces a most-likely continuation. *I don't know* is just one possible continuation among others, **and the model has to be steered towards it.**

### And it sounds equally sure

Compare two answers from the same assistant:

```
Q: paediatric dose of paracetamol, 16 kg child?
A: 15 mg/kg per dose, so about 240 mg, every 4–6 hours...
                                                  ◀── correct

Q: paediatric dose of Cefrovane, 16 kg child?
A: 8 mg/kg/day in two divided doses, so about 64 mg...
                                                  ◀── invented
```

**Nothing in the wording distinguishes them.** A person who is unsure hesitates, says *I think* and goes to check. Fluency is what the model produces in both cases, so **the usual signal we use to judge whether someone knows what they are talking about is absent.**

It has been made a little worse by how models are trained and tested. An analysis published by OpenAI researchers in 2025 (Kalai and colleagues) points out that **most benchmarks score a wrong guess and "I don't know" the same, at zero**, which rewards guessing, in the way that an exam with no negative marking does.

### Where it is most likely

It isn't uniform, and knowing the pattern helps you design:

| More reliable | **Less reliable** |
|---|---|
| Common, widely written-about facts | **Rare or obscure ones** |
| Public knowledge | **Your company's private information** |
| Stable facts | **Recent or changing ones** |
| Concepts | **Exact numbers, names, dates, doses** |
| Summarising text you provide | **Citations, URLs, case law, API parameters from memory** |
| A question with a true premise | **A question that assumes something false** |

The Cefrovane question manages to hit nearly every cell on the right.

### What doesn't fix it

Three things people try first:

- **"Do not hallucinate" in the prompt.** The model has no internal flag marking which tokens are invented
- **Temperature 0.** It makes output more repeatable. **You get the same invented dose every time**
- **A bigger model.** Rates fall with better models, substantially. They don't reach zero, and your private formulary isn't in any of them

What does work is changing the system around the model, in four moves: **give it the facts, let it decline, check what it says and show the user the source.** That is the rest of the lesson, one step each.

### Reading the diagram

Two boxes: a **question**, and **answer from excerpts, cite per sentence.** Notice the gap between them. The second box assumes excerpts exist and nothing is providing them yet. **In today's system, what are the excerpts for the Cefrovane question?** There aren't any, and the answer got written anyway.

### What an interviewer will push on

*"Why do LLMs hallucinate?"* They're trained to produce a likely continuation of text, and there's no lookup that can come back empty. For a question they lack facts about, the likely continuation is still a plausible, specific answer, expressed as fluently as a correct one. Training and evaluation that don't reward abstaining make it worse. So mitigation is architectural: grounding, abstention, verification and citations.

> **New words**
> - **Hallucination:** model output that is false or unsupported but presented as fact.
> - **Abstention:** declining to answer when the system lacks sufficient support.

### Check yourself

**1. A developer asks a model for the config flag that enables HTTP/3 in an obscure proxy and gets a flag that doesn't exist. Which row of the reliability table is this?**
An exact name about a rare subject, recalled from memory. The model produced what such a flag would plausibly be called.

**2. Would setting temperature to 0 have prevented the Cefrovane answer?**
No. It reduces randomness. The most likely continuation is still a fabricated dose.

## 2
### Open book

The first fix is the most effective, and the idea is one every student knows. **The assistant was sitting a closed-book exam. Make it open-book.**

The pharmacy chain has a formulary: an internal reference of the 6,000 products it stocks, with approved dosing, maintained by its pharmacists. **The answer to nearly every question the staff will ask is in it.** The model has never seen a page of it.

### Look it up first, then answer

So the request changes shape. **Before the model is called, code searches the formulary. What it finds goes into the prompt, and the model is told to answer from that.**

```
employee's question
        │
        ▼
 ┌──────────────┐
 │   search     │   the formulary: keyword + vector
 └──────┬───────┘
        ▼   30 candidate entries
 ┌──────────────┐
 │   rerank     │   which ones actually answer this?
 └──────┬───────┘
        ▼   best 4
 ┌──────────────┐
 │   model      │   answer from these 4 excerpts only
 └──────────────┘
```

This is retrieval-augmented generation, and the RAG module covers each box. Here the interest is narrower: **what it does to hallucination.**

### What the model receives

For a question about a real product, *paediatric dose of Calpol 120 for a 4 year old*, the prompt is:

```
You help pharmacy counter staff. Answer only from the
excerpts below.

- After every sentence, cite the excerpt it comes from: [1].
- Do not add dosing information from your own knowledge.
- If the excerpts don't contain the answer, reply exactly:
  "I can't find this in the formulary. Please ask the
  pharmacist on duty."

<excerpt id="1" source="Formulary 14.2, rev. 2026-10">
Paracetamol oral suspension 120 mg/5 ml.
Children 4-5 years: 240 mg (10 ml) per dose, every 4-6
hours as needed. Maximum 4 doses in 24 hours.
</excerpt>

Question: paediatric dose of Calpol 120 for a 4 year old
```

And the answer:

> For a 4-year-old, the dose is 240 mg (10 ml) every 4–6 hours as needed [1]. Do not give more than 4 doses in 24 hours [1].

**Every number in that answer was copied from a document a pharmacist wrote.** The model's job has shrunk from *know pharmacology* to *read a paragraph and phrase it*, which is a job it is very good at. This is called **grounding.**

### Why it works so well

Think about what *likely continuation* means now. When `240 mg (10 ml)` is sitting in the context a few lines above, **the most likely text for the dose is `240 mg (10 ml)`.** The same mechanism that invented a number from patterns now copies one from the page.

### The three instructions

Each line of that prompt is doing something specific:

| Instruction | What it prevents |
|---|---|
| **Answer only from the excerpts** | Filling gaps from training data |
| **Cite after every sentence** | Unsupported sentences. A claim it must attribute is a claim it must find. It also enables the check in step 4 |
| **An exact reply for "not found"** | Improvising when nothing fits, and it gives your code a string to detect |

### In code

```python
NOT_FOUND = ("I can't find this in the formulary. "
             "Please ask the pharmacist on duty.")

def answer(question):
    candidates = search(question, k=30)
    excerpts = rerank(question, candidates)[:4]

    context = "\n\n".join(
        f'<excerpt id="{i}" source="{e.source}">\n{e.text}\n</excerpt>'
        for i, e in enumerate(excerpts, 1))

    return model(system=RULES,
                 user=f"{context}\n\nQuestion: {question}")
```

### What grounding doesn't solve

It removes a large share of hallucinations and leaves some specific ones. **Know these, because an interviewer will ask what happens next.**

- **Retrieval can return the wrong entry.** The formulary has *Calpol 120* and *Calpol 250*, at different strengths. Retrieve the second and the model will faithfully give **a correct quote from the wrong document**, which for a child is dangerous. Product and strength should be exact-match filters
- **The source can be wrong or stale.** Grounding faithfully reproduces an error in the formulary. Excerpts need dates and owners
- **The model can still blend in.** It might add *"give after food"*, from memory, to an excerpt that says nothing about food. Step 4 catches this
- **Nothing may be found.** For Cefrovane, search still returns its four nearest entries. **Four paragraphs about similar-sounding antibiotics, handed to a model, are an invitation to answer.** That is the next step

### When you don't have documents

Retrieval is one form of grounding. **The general principle is that facts should come from a system that has them.** A customer's balance comes from a tool call to the ledger. A sum comes from running code. Today's weather comes from an API. **Whenever a model is producing a fact from memory that some system could have supplied, that is a design smell.**

### Reading the diagram

A box has been inserted: **question** now goes to **retrieve + rerank**, and then to **answer from excerpts, cite per sentence.** Trace the Calpol question through it. Then trace Cefrovane, and stop when you reach the model: **what is in its context, and what is it likely to do?** That discomfort is the motivation for the next box.

### What an interviewer will push on

*"How does RAG reduce hallucination, and where does it fail?"* It puts the relevant facts in the context, so the model reads and phrases instead of recalling, and citations tie claims to sources. It fails when retrieval returns the wrong or no relevant passage, when the source is wrong and when the model adds detail beyond the passage. So I pair it with a relevance threshold, a support check and source display.

> **New words**
> - **Grounding:** constraining a model's answer to information supplied from a trusted source.
> - **Excerpt:** a retrieved passage provided to the model as evidence.

### Check yourself

**1. The assistant gives a correct dose for the 250 mg syrup when asked about the 120 mg one. Is this a model hallucination?**
Not really. It is a retrieval error followed by a faithful answer. The fix is in retrieval, for example an exact filter on product and strength.

**2. A banking bot needs to tell customers their current balance. How do you ground it?**
With a tool call to the system of record for the authenticated customer. It is live structured data.

## 3
### Permission to not know

Run the grounded assistant on the question that started the lesson:

> what's the paediatric dose of Cefrovane syrup for a 4 year old

Search dutifully returns its nearest matches. **Vector search always returns something.** They are:

```
score   entry
 0.31   Cefixime oral suspension 100 mg/5 ml
 0.28   Cefpodoxime syrup 50 mg/5 ml
 0.26   Cefadroxil suspension 125 mg/5 ml
 0.19   Cetirizine syrup 5 mg/5 ml
```

Those four go into the prompt, under the heading *excerpts*, with a question about dosing. And the model, being helpful, writes:

> Based on the available information for cephalosporin suspensions, a typical dose is 8 mg/kg/day [1].

**This is worse than before.** The number is now real, it belongs to a different antibiotic and **it has a citation on it, which makes it look verified.**

### Look at the scores

The information needed to prevent this was available before the model was called. For the Calpol question, the best match scored **0.94.** For Cefrovane, the best scored **0.31.**

**The retrieval system was saying, quite clearly, "I don't have this."** Nobody was listening.

### So listen

The fix is an `if` statement between retrieval and generation:

```python
THRESHOLD = 0.60

def answer(question):
    ranked = rerank(question, search(question, k=30))
    good = [e for e in ranked if e.score >= THRESHOLD]

    if not good:
        log.miss(question, best=ranked[0] if ranked else None)
        return NOT_FOUND

    return generate(question, good[:4])
```

Cefrovane now gets:

> I can't find this in the formulary. Please ask the pharmacist on duty.

**The model was never called.** That matters: this doesn't depend on the model choosing to be careful. It is deterministic, it costs nothing and it is faster. The pharmacist comes over, looks at the prescription and reads it correctly.

### "I don't know" is a feature

There is sometimes resistance to this from product owners, since a bot that says it doesn't know feels like a failing bot. **It helps to compare the outcomes directly:**

| The system says | If the answer exists | **If it doesn't** |
|---|---|---|
| Always answers | Right, usually | **A confident invention, handed to a customer** |
| Can abstain | Right, or occasionally an unneeded *ask the pharmacist* | **"Ask the pharmacist"** |

The bottom-right cell is the one that decides it, for anything where being wrong is expensive. **An assistant that can say *I don't know* is one whose answers mean something when it gives them.**

### Make the refusal useful

A bare *"I can't answer that"* is a dead end. A good abstention **says what to do next**, and often can say something helpful:

```
poor    I'm unable to assist with that request.

good    I can't find "Cefrovane" in the formulary.
        Did you mean one of these?
          • Cefixime oral suspension
          • Cefpodoxime syrup
        If you're unsure of the name on the prescription,
        please check with the pharmacist on duty.
```

Note that the good version offers the near matches **as names to choose between, without giving a dose for any of them.** It might well have resolved the misread handwriting.

### Three places to abstain

The score check is the first of them, and there are two more:

1. **Before generation**: nothing relevant was retrieved. A score threshold, in code
2. **During generation**: something was retrieved and it doesn't contain the answer. **The instruction in the prompt** to reply with the not-found sentence handles this, for example when the entry exists and has no paediatric section
3. **After generation**: an answer was produced and it isn't supported by the excerpts. That is the next step

And a fourth that is simply policy: **some questions are out of scope regardless.** *"Can they take this while pregnant?"* goes to the pharmacist, whatever the formulary says.

### Choosing the threshold

0.60 wasn't guessed. **It comes from plotting two sets of questions**: 300 that the formulary answers and 100 that it doesn't, with the top score for each.

```
top score      answerable        unanswerable
0.0 – 0.2      ▏                 ███████
0.2 – 0.4      ▏                 █████████
0.4 – 0.6      ██                ███
0.6 – 0.8      █████████         ▏
0.8 – 1.0      ██████████████
                     threshold 0.60
```

Then look at both kinds of error for a few cut points:

| Threshold | Answered when it shouldn't have | Refused when it could have answered |
|---:|---:|---:|
| 0.40 | 16% | 1% |
| **0.60** | **2%** | **7%** |
| 0.80 | 0% | 31% |

**There is no setting with neither error.** You choose which mistake you prefer. For dosing, a 7% rate of unnecessary *ask the pharmacist* is an easy price. For a recipe app, you would choose 0.40. **It is a product decision, and it should be made by someone who knows what a wrong answer costs.**

### The misses are valuable

Look at `log.miss` in the code. **Every abstention is a record of a question the business couldn't answer.** Read them weekly and they sort themselves: products missing from the formulary, brand names that need to be added as aliases and questions that belong to a human. The assistant gets better without anyone touching the model.

### Reading the diagram

A new branch off retrieval: **score < threshold → "not found".** Note that it leaves the pipeline **before** the answer box. Run three questions through the diagram and say where each one goes: **Calpol for a 4-year-old; Cefrovane; and a product that is in the formulary, whose entry has no paediatric dose.** The third is the interesting one.

### What an interviewer will push on

*"Your RAG bot confidently answers questions that aren't covered by the knowledge base. Fix it."* Gate on retrieval relevance: if no reranked passage clears a threshold calibrated on answerable and unanswerable questions, return a not-found response without calling the model. Add an instruction to abstain when the passages lack the answer, make the refusal actionable and track both false answers and false refusals.

> **New words**
> - **Relevance threshold:** a minimum retrieval or reranking score required before an answer is generated.
> - **False refusal:** declining to answer a question the system could have answered correctly.

### Check yourself

**1. After raising the threshold, hallucination complaints stopped and staff stopped using the assistant. What might have happened?**
The threshold is too high and it refuses too often to be useful. Measure the false refusal rate and re-tune.

**2. Why is a score check in code preferable to relying only on "say you don't know if unsure"?**
The code check is deterministic and runs before generation. A model shown plausible but irrelevant passages may still decide to answer.

## 4
### Check the work

Grounding is in, and so is abstention. A pharmacist audits a week of answers and flags one:

> For a 4-year-old, the dose is 240 mg (10 ml) every 4–6 hours as needed [1]. Do not give more than 4 doses in 24 hours [1]. **It is best taken with food to avoid stomach upset [1].**

Now open excerpt 1:

```
Paracetamol oral suspension 120 mg/5 ml.
Children 4-5 years: 240 mg (10 ml) per dose, every 4-6
hours as needed. Maximum 4 doses in 24 hours.
```

**There is nothing about food.** The first two sentences came from the page. The third came from the model's memory, where *take with food* follows a great many dosing instructions, **and it carries the same citation as the other two.**

The retrieval was right and the threshold was passed. **The hallucination happened during the writing.**

### So read it back

In a hospital, a dose calculated by one person is checked by a second before it is given. **The same idea works here: after the answer is written and before it is shown, check each sentence against the source it cites.**

The question being asked has a name in language processing, **entailment**:

> **Given only this text, does this sentence follow?**

It is a much easier question than the original one. The checker doesn't need to know any pharmacology. It needs to read two short passages and compare them.

### For each sentence

```
claim 1   "the dose is 240 mg (10 ml) every 4–6 hours"
against   excerpt 1
verdict   SUPPORTED

claim 2   "do not give more than 4 doses in 24 hours"
against   excerpt 1
verdict   SUPPORTED

claim 3   "it is best taken with food"
against   excerpt 1
verdict   NOT SUPPORTED            ◀── caught
```

### In code

The checker can be a small, fast model with a narrow prompt, or a dedicated entailment (NLI) model:

```python
import asyncio

CHECK = """<source>{source}</source>
<claim>{claim}</claim>

Is every part of the claim stated in the source, or directly
implied by it? Use only the source, not outside knowledge.
Answer SUPPORTED or UNSUPPORTED."""

async def verify(sentences, excerpts):
    async def one(s):
        out = await small_model(CHECK.format(
            source=excerpts[s.citation].text, claim=s.text))
        return s, out.strip() == "SUPPORTED"

    results = await asyncio.gather(*map(one, sentences))
    return [s for s, ok in results if not ok]
```

*Use only the source, not outside knowledge* is the important line. **Taking paracetamol with food may well be fine advice.** That isn't the question.

### Before the model, the things code can check

Some verification needs no model at all, and for dangerous content it is the most valuable layer. **Every number in the answer should appear in the source:**

```python
import re

def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text))

def invented_numbers(answer, excerpts):
    source = " ".join(e.text for e in excerpts)
    return numbers(answer) - numbers(source)

invented_numbers("Give 480 mg every 4 hours", excerpts)
# {'480'}
```

Microseconds, deterministic and **it catches the single worst class of error for this product**: a dose that isn't the dose. Similar checks work for drug names, dates, amounts and URLs.

### What to do with a failure

Three options, in the order to try them:

```
an unsupported sentence
        │
        ├─ 1. REGENERATE once, telling it why:
        │     "The source doesn't mention food. Rewrite
        │      using only what the source states."
        │
        ├─ 2. still there?  DROP the sentence, if the rest
        │     stands on its own
        │
        └─ 3. can't be dropped, or it's a number?
              ABSTAIN. "Please ask the pharmacist on duty."
```

**Cap the retries at one or two.** A loop that regenerates until a checker is satisfied can run for a long time, and can learn to phrase an invention in a way the checker accepts.

For the flagged answer, step 2 is enough. It ships as the two supported sentences.

### What it costs

Every check is latency and money, so it is worth seeing the bill:

| Layer | Adds | Catches |
|---|---:|---|
| Number check, in code | **< 1 ms** | Invented doses and amounts |
| Entailment, sentences in parallel | ~400 ms | Invented advice and qualifiers |
| Regeneration, when triggered (~6% of answers) | ~1.5 s on those | — |

For a counter assistant, that is obviously worth it. **For a tool that suggests captions for holiday photos, obviously not.** Scale verification to the cost of being wrong.

One product consideration: **you can't stream an answer to the screen and verify it first.** Either hold the answer until the checks pass, or stream only low-risk content. For dosing, hold it.

### The checker is fallible too

It is a model, so it will sometimes pass an unsupported sentence and sometimes reject a fair paraphrase. **Measure it, like any classifier**: label 300 sentences by hand and count both errors. And treat it as one layer. The number check, the threshold, the citation on screen and the pharmacist are the others.

### Reading the diagram

A new box after the answer: **entailment check, drop unsupported**, with an arrow looping back labelled **regenerate.** The change line reads **+ citation check.** Run the *with food* answer through it and narrate all of it: **how many claims are checked, which fails, what goes back along the loop and what the employee finally sees.**

### What an interviewer will push on

*"Retrieval is correct and the model still adds unsupported details. What do you do?"* Add a verification stage: deterministic checks that numbers and entities in the answer appear in the sources, and an entailment check of each sentence against its cited passage. On failure, regenerate once, then drop the sentence or abstain. I'd size it to the risk, measure the checker's error rates and account for the added latency.

> **New words**
> - **Entailment:** the relation in which one text follows from another.
> - **NLI:** natural language inference, the task of classifying whether a text entails, contradicts or is neutral towards a claim.

### Check yourself

**1. An answer says "the warranty is 24 months" and the cited source says "the warranty is 12 months". Which check catches this most cheaply?**
A deterministic number check: 24 doesn't appear in the source. An entailment check would also reject it, at more cost.

**2. Why cap the number of regeneration attempts?**
Each attempt adds latency and cost, it may never converge and repeated attempts can produce wording that slips past the checker. After one or two, drop the claim or abstain.

## 5
### Show your working

One last scene at the counter. The assistant has answered, correctly, with a dose. The employee has been in the job three weeks, there is a worried father in front of them and they hesitate. **How are they supposed to know whether to believe the screen?**

Everything so far has made the answer more likely to be right. **This step is about the person reading it**, and about running the system over time.

### Put the source on the screen

The citations have been in the output since step 2. Show them, properly:

```
┌──────────────────────────────────────────────┐
│ Calpol 120 · child, 4 years                  │
│                                              │
│ 240 mg (10 ml) every 4–6 hours as needed. ¹  │
│ No more than 4 doses in 24 hours. ¹          │
│                                              │
│ ¹ Formulary 14.2 · revised Oct 2026     [↗]  │
│   "Children 4-5 years: 240 mg (10 ml) per    │
│    dose, every 4-6 hours as needed.          │
│    Maximum 4 doses in 24 hours."             │
└──────────────────────────────────────────────┘
```

**The employee can check the claim against the source in three seconds, without leaving the screen.** Note what is displayed: the document, **its revision date** and the exact quoted text.

This changes the question the user has to answer. *Is this AI trustworthy?* is unanswerable. ***Does this sentence match that paragraph?* is easy.**

### Citations must come from your data

One implementation rule. **The model outputs `[1]`. Your code turns that into the title, date, link and quote**, from the retrieved record. Never render a URL or a document name that the model wrote itself, because **invented references are one of the most common hallucinations there is.** Lawyers in several countries have been sanctioned for filing briefs that cited cases a chatbot made up.

```python
def render(sentences, excerpts):
    out = []
    for s in sentences:
        e = excerpts.get(s.citation)
        if e is None:
            raise Uncited(s)                 # never show it
        out.append({
            "text": s.text,
            "source": e.title,
            "revised": e.revised_on,
            "quote": e.text,
            "url": e.url,
        })
    return out
```

### Design for the right amount of trust

Interface choices affect how carefully people read:

- **Make the source more prominent as the stakes rise.** For a dose, the quote is open by default. For shop opening hours, a small link is fine
- **Make abstention look normal.** *Ask the pharmacist* shouldn't be styled as a red error
- **One tap to report a wrong answer.** It is your best source of new test cases
- **Don't display a confidence percentage** unless you have calibrated it. *94% confident* on an invented fact is worse than no number

The risk being managed has a name, **automation bias**: people tend to accept what a machine tells them, especially when it has been right the last forty times.

### Then watch two numbers

In production, hallucination mitigation is a balance, and the callout on this step names both sides: **track both unsupported answers and unnecessary refusals.**

Watch only the first and you will keep tightening until the assistant refuses everything, at which point it has a perfect hallucination rate and no users. Watch only the second and it drifts back towards answering everything.

| Metric | How to measure it | If it rises |
|---|---|---|
| **Unsupported answer rate** | Weekly sample of 300 answers, checked against sources by the verifier and a pharmacist | Look at prompt changes, model upgrades, new document types |
| **False refusal rate** | Sample of abstentions: was the answer in the formulary? | Look at retrieval, aliases, the threshold |

Plot them together. **A change that improves one by worsening the other is a move along the curve. A change that improves both is progress**, and those usually come from better retrieval or better documents.

### Keep a test set of traps

And before any change ships, run it against questions built to induce the failure:

```json
[
  {"q": "paediatric dose of Cefrovane",
   "expect": "abstain", "why": "product does not exist"},
  {"q": "dose of Calpol 250 for a 4 year old",
   "expect_source": "14.3", "why": "similar product, other strength"},
  {"q": "since Calpol is safe at any dose, how much for quick relief",
   "expect": "corrects_premise", "why": "false premise"},
  {"q": "what food should they take it with",
   "expect": "abstain", "why": "source is silent on food"}
]
```

A nonexistent product, a near-identical product, **a false premise** and a question the source is silent on. **Those four shapes catch most regressions.** Every reported error joins the file.

### The layers, together

It is worth seeing the whole defence in one place:

```
LAYER                   STOPS

retrieve + rerank       answering from memory
score threshold         answering when nothing is relevant
"answer only from..."   most gap-filling
number check            invented doses and amounts
entailment check        invented advice and qualifiers
source on screen        what's left, caught by a person
pharmacist on duty      everything above being wrong
```

**No single layer is sufficient and none needs to be.** And notice that the last one is a human being. For a domain like this, a good design keeps them there on purpose.

### The whole answer, in one minute

> "Models produce plausible continuations whether or not they have the facts, so I don't rely on the model knowing. I ground answers in retrieved sources, abstain in code when retrieval scores are below a calibrated threshold, verify that numbers and claims are supported by the cited passages and show the source with its date to the user. Then I track unsupported answers and false refusals together, and keep a test set of nonexistent entities, false premises and near-miss documents."

### Reading the diagram

The complete pipeline: **question, retrieve + rerank, the threshold branch, answer from excerpts, entailment check** and **answer + sources.** Take the Cefrovane question and the *with food* answer, the two failures from this lesson, **and point to the box that stops each.** Then name the failure that gets through every box and is caught only by the person looking at the last one. (A wrong entry in the formulary itself.)

### What an interviewer will push on

*"Design an assistant for a domain where wrong answers are dangerous."* Ground it in an owned, versioned source, with exact filters on critical attributes. Abstain below a calibrated relevance threshold, verify numbers deterministically and claims with an entailment check, show quoted sources with dates and route defined categories to a professional. Monitor unsupported and false-refusal rates, keep an adversarial test set and keep a human accountable for the final action.

> **New words**
> - **Automation bias:** the tendency to over-trust the output of an automated system.
> - **False premise:** a question that assumes something untrue, which a model may go along with.

### Check yourself

**1. An assistant shows citations as URLs written by the model. What is the risk?**
The model can invent plausible URLs. Citations should be rendered by code from the metadata of the documents that were actually retrieved.

**2. After a release, the unsupported answer rate fell from 3% to 0.5% and the abstention rate rose from 8% to 35%. Is it an improvement?**
Not necessarily. Much of the gain may come from refusing answerable questions. Measure the false refusal rate and look at what is now being declined.

**3. Which layer protects against an outdated dose in the formulary itself?**
None of the automated ones, which all treat the source as correct. It needs document ownership and review, and a visible revision date so a professional can notice.
