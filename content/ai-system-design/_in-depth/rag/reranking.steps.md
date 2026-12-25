## 1
### Hiring from ten thousand applications

A company posts a job and receives 10,000 applications. The hiring manager is excellent at judging candidates, and needs about half an hour with each. **That is 5,000 hours.**

Nobody runs it that way. **A quick screen cuts 10,000 to 100**, by rough criteria that take seconds. Then the manager reads those 100 properly and meets five.

Notice what each stage is responsible for. **The screen must not lose the best person.** It is allowed to let through plenty of poor ones. **The manager must put the best person first.** They never need to see the other 9,900.

This two-stage shape is the subject of this lesson. Applied to search, the second stage is called **reranking**, and in most RAG systems it is the single most effective quality improvement available.

### The setting

A bank has an assistant for its branch staff, over 80,000 passages from circulars, product notes and procedures. A teller types:

> Can a customer close a fixed deposit early if the account holder has died?

The answer exists, in one paragraph of a 2025 circular about **deceased depositor claims.** We have to get that paragraph, out of 80,000, into the model's prompt.

### Stage one: get the candidates

The first stage is what the previous lessons built: keyword search and vector search, run in parallel and fused. **It takes about 20 milliseconds and returns 100 passages, roughly ordered.**

For the teller's query, it comes back looking like this:

```
rank   passage
  1    Premature closure of fixed deposits: penalty of 1%
  2    How to open a fixed deposit
  3    Early closure of recurring deposits
  4    Fixed deposit interest rates, general public
  5    Closing a savings account on customer request
  ...
 23    Deceased depositor: the nominee or survivor may close
       a term deposit before maturity without penalty       ◀── the answer
  ...
100    Locker closure procedure
```

Look at this carefully, because it is completely typical. **The answer is in the list. It is at number 23.** And the passage at number 1 is worse than useless: a teller who reads it would tell a grieving family that there is a 1% penalty.

### Why the first stage can't order them

It isn't that the first stage is badly built. It is doing a different job, under a severe constraint: **it has 20 milliseconds to look at 80,000 passages.**

The only way to do that is to have prepared in advance. **Every passage was reduced to a vector weeks ago, by a model that had no idea what would be asked**, and at query time the question is reduced to a vector too. The comparison is between two summaries.

A summary of *"premature closure of fixed deposits"* is extremely close to a summary of *"can a customer close a fixed deposit early."* **The detail that changes everything, that the holder has died, is a small part of the question and gets a small say.**

### Two different measures

So it helps to have two different words for what can go wrong, and you have met both:

- **Recall**: is the right passage **in the list at all?** Here, recall@100 is a success
- **Precision at the top**: is the right passage **among the few we will use?** Here, precision@5 is a failure

```
                        recall@100   in top 5?
this query                  ✓            ✗
300 test queries            97%         68%
```

The second row is the diagnostic. **97% of the time the answer is in the 100, and only 68% of the time is it in the top 5.** A 29-point gap. That gap is exactly what a reranker can close, **and nothing else in the pipeline closes it as cheaply.**

### Measure the gap before you build anything

This is worth doing first on any real system, and it is a few lines:

```python
def recall_at(cases, search, k):
    hits = sum(
        case.answer_id in [d.id for d in search(case.query, k)]
        for case in cases)
    return hits / len(cases)

recall_at(cases, hybrid, k=5)     # 0.68
recall_at(cases, hybrid, k=100)   # 0.97
```

The two numbers tell you what to work on:

| recall@5 | recall@100 | Diagnosis |
|---:|---:|---|
| Low | **High** | **Ordering problem. Add a reranker** |
| Low | Low | Retrieval problem. Fix chunking or add hybrid search. **A reranker won't help** |
| High | High | You're fine. Spend your time elsewhere |

### How many candidates?

The first stage returns 100 because that is where recall has flattened for this corpus:

```
k        10    25    50    100   200
recall   76%   87%   94%   97%   97.5%
```

Going to 200 buys half a point and doubles the work of the next stage. **Plot this curve on your own queries and take k from the knee of it.**

### Reading the diagram

Two boxes: a **question**, and **hybrid retrieval, top 100 · ~20 ms.** Say what the job of the second box is, in one sentence, **without using the word "best".** If you said something like *make sure the answer is somewhere in the 100*, you have the idea of the lesson.

### What an interviewer will push on

*"Why have a two-stage retrieval pipeline?"* The first stage must search a large corpus in tens of milliseconds, so it relies on precomputed representations and is optimised for recall. A second-stage model can spend far more computation per passage because it only sees the top hundred or so, and is optimised for ordering. I'd check the gap between recall@100 and recall@5 to confirm reranking is the right fix.

> **New words**
> - **Candidates:** the passages returned by the first retrieval stage, for further processing.
> - **Reranking:** reordering retrieved candidates with a more precise, more expensive model.
> - **Recall@k:** the share of queries for which a correct passage appears in the top k.

### Check yourself

**1. recall@100 is 62% on your test set. Would a reranker be your next project?**
No. For 38% of queries the answer isn't among the candidates, so reordering can't help. Improve retrieval first.

**2. recall@100 is 96% and recall@5 is 60%. What do you expect a good reranker to do?**
Close much of that gap by moving correct passages from deep in the candidate list into the top 5.

## 2
### Read them side by side

Stage one has handed over 100 passages with the answer at 23. **This step is the model that moves it to 1, and why it can see what the first stage couldn't.**

### Two ways to judge whether two texts match

Imagine you are asked whether a particular paragraph answers a particular question, under two different rules.

**Rule A.** You must write a one-line description of the question, without seeing the paragraph. A colleague separately writes a one-line description of the paragraph, without seeing the question. **A third person compares the two descriptions.**

**Rule B.** You are given the question and the paragraph on one sheet of paper. **You read both and decide.**

Obviously B is better. You can notice that the question says *has died* and go looking for that in the paragraph. **Under A, nobody can, because at no point does anyone hold both.**

Vector search is rule A. **A reranker is rule B.**

### The two architectures

Both are transformers. **The difference is what goes into them.**

```
BI-ENCODER  (first stage)

  "close FD early if holder has died"  ──▶ [ model ] ──▶  vector
                                                            │
                                                         compare
                                                            │
  "Deceased depositor: the nominee..." ──▶ [ model ] ──▶  vector

  two runs. the texts never meet


CROSS-ENCODER  (reranker)

  [CLS] close FD early if holder has died
  [SEP] Deceased depositor: the nominee or survivor may
        close a term deposit before maturity without penalty
                              │
                         [  model  ]
                              │
                            0.96

  one run. every word can attend to every other word
```

In the second, attention operates **across the boundary.** The token *died* in the question can connect to *deceased* in the passage, *early* to *before maturity* and *close* to *close*, all within one forward pass. **The output is a single number: how well does this passage answer this question?**

It is called a **cross-encoder** because of that: it encodes the two texts crossed together.

### See the scores

The same candidates, scored:

```
passage                                            was   score   now
─────────────────────────────────────────────────  ───   ─────   ───
Deceased depositor: nominee may close early,        23    0.96     1
without penalty
Documents required for a deceased claim             41    0.83     2
Joint accounts: rights of the survivor              37    0.71     3
Premature closure of fixed deposits: 1% penalty      1    0.38     9
How to open a fixed deposit                          2    0.03    71
Locker closure procedure                           100    0.01    98
```

Three things to notice:

- **The answer went from 23 to 1**
- **Passages 2 and 3 are things the teller will need next**, and they came up from 41 and 37
- **The old number 1 is scored 0.38.** It is related, and the model can tell that it doesn't answer the question. *How to open a fixed deposit* gets 0.03, although the first stage had it second

### In code

With an open model, locally:

```python
from sentence_transformers import CrossEncoder

model = CrossEncoder("BAAI/bge-reranker-v2-m3", max_length=512)

def rerank(question, candidates):
    pairs = [(question, c.text) for c in candidates]
    scores = model.predict(pairs, batch_size=32)
    return sorted(zip(candidates, scores),
                  key=lambda t: t[1], reverse=True)
```

Or with a hosted API, where it is one call:

```python
res = client.rerank(
    model="rerank-v3.5",
    query=question,
    documents=[c.text for c in candidates],
    top_n=6,
)
```

**Adding this to an existing RAG system is typically an afternoon.** Nothing is re-indexed and nothing about ingestion changes.

### How it was trained

Briefly, because it explains its behaviour. A cross-encoder is trained on **large numbers of (query, passage, is it relevant?) examples**, often including *hard negatives*: passages that look very similar to the right one and aren't. **It has been explicitly taught to tell "about the same topic" apart from "answers the question".**

That also tells you where it can be weak: **on a domain unlike its training data**, such as internal banking abbreviations. It can be fine-tuned on a few thousand labelled pairs from your own logs if that shows up in evaluation.

### The price

The cost is in the word *pair.* **One forward pass per candidate, at query time, every query.**

| | Bi-encoder search | Cross-encoder |
|---|---|---|
| Precomputed? | **Yes**, document vectors | **No** |
| Work per query | 1 embedding + an index lookup | **1 model run per candidate** |
| 100 candidates | ~20 ms | **~60 ms on a GPU. Seconds on a CPU** |
| All 80,000 passages | ~20 ms | **~50 seconds** |
| Judges | Topical similarity | **Whether it answers the question** |

The fourth row is why it can't replace the first stage, and the fifth is why the first stage can't replace it.

### An LLM can do this too

A variant you should know. **You can rerank by asking a language model**:

```
Question: <question>

Rank these passages by how well each answers the question.
Reply with the passage numbers, best first.

[1] Premature closure of fixed deposits...
[2] How to open a fixed deposit...
...
```

It needs no special model, and it can follow instructions such as *prefer the most recent circular.* It is **slower and more expensive**, often a second or more, and it is sensitive to the order in which the passages are presented. **A good fit for low-volume, high-value queries**, and a poor one for a branch assistant answering all day.

### Reading the diagram

A second box, **cross-encoder, query + chunk together · ~60 ms**, with an incoming edge labelled **100 candidates.** The word *together* in that label is the whole step. Explain to an imaginary colleague what it allows that vector search can't do, **using the word "died".**

### What an interviewer will push on

*"Why is a cross-encoder more accurate than embedding similarity?"* It processes query and passage in one input, so self-attention models interactions between their tokens, such as a condition in the query and whether the passage addresses it. A bi-encoder has to compress each text into a vector before seeing the other. The cost is a forward pass per pair with nothing precomputable, so it's used on a shortlist.

> **New words**
> - **Cross-encoder:** a model that scores a query and passage by processing them jointly.
> - **Bi-encoder:** a model that embeds query and passage separately.
> - **Hard negative:** a training example that looks relevant and isn't, used to teach fine distinctions.

### Check yourself

**1. You have 5 million documents. Can you use a cross-encoder as your only search?**
No. It needs a model run per document per query, which would take far too long. Use a fast first stage and rerank its top results.

**2. A reranker performs poorly on queries full of internal product codes. What are two options?**
Ensure keyword search contributes those exact matches to the candidates, and fine-tune the reranker on labelled query–passage pairs from your own domain.

## 3
### How many, and how good is good enough?

We now have 100 passages, each with a score and in a good order. **The language model will see a handful of them.** Two decisions remain: where to cut, and what to do when even the best one isn't good.

### Cut to a few

Send the top five or six. For the teller's question:

```
1   0.96   Deceased depositor: nominee may close early, no penalty
2   0.83   Documents required for a deceased claim
3   0.71   Joint accounts: rights of the survivor
4   0.64   Interest payable up to date of closure
5   0.55   Deceased claims without a nomination
6   0.49   Indemnity bond threshold
────────────────────────────────────────────── cut
7   0.41   Senior citizen deposit schemes
...
```

Six passages of about 600 tokens: **3,600 tokens into the prompt**, which is the number on the diagram. Compare with sending all 100, which would be **60,000 tokens**: roughly fifteen times the cost, several seconds slower and full of passages about penalties that don't apply.

**The reranker pays for itself here.** It costs 60 ms and it is what makes a short prompt safe.

### A count alone isn't enough

Now a different teller, a different query:

> What is our policy on crypto-backed loans?

**The bank has none.** There is nothing in the corpus. But retrieval always returns its nearest 100, and the reranker always puts them in some order:

```
1   0.19   Loans against securities: eligible collateral
2   0.14   Prohibited end uses of personal loans
3   0.11   Gold loan valuation
4   0.07   Loans against fixed deposits
5   0.06   KYC for loan applicants
6   0.04   Vehicle loan tenure
```

**A rule of "take the top six" would hand these to the model**, and a model given six passages about loans and asked about crypto loans is quite capable of writing: *"Crypto assets may be accepted as collateral subject to the valuation and KYC requirements."*

A teller might repeat that to a customer. **It is entirely invented, assembled out of real documents.**

### So add a threshold

The scores are the protection. In the first list the best was 0.96. **In this one, the best is 0.19, and the reranker is telling you that nothing here answers the question.**

```python
MIN_SCORE = 0.45

def select(ranked, max_n=6):
    good = [(p, s) for p, s in ranked if s >= MIN_SCORE]
    return good[:max_n]

passages = select(rerank(question, candidates))

if not passages:
    return ("I couldn't find a circular or procedure that "
            "covers this. Please check with your branch "
            "manager or the product desk.")
```

The callout on this step is the rule: **if nothing clears the threshold, say you don't know.** For a bank, a hospital or anything legal, this is arguably the most valuable line of code in the system.

Notice that it is deterministic and it happens **before the LLM is called.** It doesn't depend on the model choosing to admit ignorance.

### Choosing the threshold

`0.45` wasn't guessed, and it can't be copied from a blog post, since **scores from different rerankers are on different scales.** You calibrate it, in an hour:

1. Take 300 real questions **that have an answer** in the corpus, and 100 **that don't**
2. Run both through retrieval and reranking, and record the top score
3. Look at the two distributions

```
top score     answerable         unanswerable
0.0 – 0.2     ▏                  ████████████
0.2 – 0.4     █                  ██████
0.4 – 0.6     ███                █
0.6 – 0.8     ██████████         ▏
0.8 – 1.0     ████████████████
```

4. Choose the cut between the humps, according to which error is worse

```python
for t in (0.3, 0.45, 0.6):
    wrongly_refused  = mean(s <  t for s in answerable)
    wrongly_answered = mean(s >= t for s in unanswerable)
    print(t, wrongly_refused, wrongly_answered)

# 0.30   1%   18%
# 0.45   4%    5%
# 0.60  11%    1%
```

It is precision against recall, once more. **For the bank, saying "please check with the product desk" unnecessarily is a small annoyance and inventing a policy is a serious incident**, so they might well choose 0.6. A recipe search would choose 0.3.

### Variations worth knowing

- **A gap rule.** Also stop where the score falls off a cliff, say from 0.78 to 0.31, even if the next one is technically above the threshold
- **Diversity.** If four of the top six are near-identical paragraphs from successive versions of one circular, **keep the newest and give the slots to something else.** Maximal marginal relevance, MMR, is the standard name for trading relevance against redundancy
- **A token budget** in place of a count, when passage lengths vary a lot
- **Ordering in the prompt**: best passage first or last, not buried in the middle

### Log the refusals

One last thing, which turns a safety feature into a product asset. **Every time the threshold fires, record the question.** A weekly report of the top unanswered questions tells the operations team which circular is missing. *"Staff asked about crypto loans 140 times last month"* is something a bank wants to know.

### Reading the diagram

The pipeline now ends: **top 6**, into **LLM, 3.6k tokens.** Derive the 3.6k. Then draw in the path that the diagram doesn't show and the callout describes: **where does the flow go when zero passages clear the threshold, and is the LLM called at all?**

### What an interviewer will push on

*"How do you stop a RAG system from answering questions its corpus doesn't cover?"* Use the reranker's score as a relevance gate: if no passage clears a threshold calibrated on answerable and unanswerable questions, return a not-found response without calling the LLM. I'd also instruct the model to abstain, but the deterministic check comes first, and I'd monitor both false refusals and false answers.

> **New words**
> - **Score threshold:** a minimum reranker score for a passage to be used.
> - **Abstention:** declining to answer when the evidence is insufficient.
> - **MMR:** maximal marginal relevance, selecting results that are relevant and not redundant with each other.

### Check yourself

**1. After launch, staff complain that the assistant too often says it can't find things that are in the manual. What would you examine?**
The threshold. Look at the reranker scores for those questions. The cut may be too high, or the reranker may score this domain's language poorly.

**2. Why check the threshold in code instead of only telling the model "say you don't know if unsure"?**
A code check is deterministic and runs before generation. A model given plausible-looking passages may still compose an answer from them.

## 4
### Sixty milliseconds, times how many?

The reranker is excellent and it goes live for all 40,000 branch staff. At 10:30 on the first of the month, when salaries land and every branch is busy, **p95 latency on the assistant goes from 1.4 seconds to 4.8.** The language model is fine. The reranking stage is taking three seconds.

This last step is about the cost of the stage and how to keep it in budget, **and about proving it deserved a place in the pipeline at all.**

### Where the cost comes from

A cross-encoder runs once per (query, passage) pair. So:

```
model runs per second  =  queries per second × candidates per query
```

At launch testing:

```
  5 queries/s × 100 candidates  =     500 pairs/s   one GPU, bored
```

At 10:30 on the first:

```
 60 queries/s × 100 candidates  =   6,000 pairs/s   the GPU does ~2,500
```

**The reranker received more than twice the work it can do, so requests queued.** Nothing is broken. The stage was sized for a quiet afternoon.

### Lever 1: rerank fewer

The cost is linear in candidates, so the first question is **whether you need 100.** Measure it:

| Candidates reranked | Right passage in top 6 | Latency | GPU load |
|---:|---:|---:|---:|
| 100 | 95% | 60 ms | 100% |
| **50** | **94%** | **32 ms** | **50%** |
| 25 | 89% | 18 ms | 25% |
| 10 | 79% | 9 ms | 10% |

**Halving to 50 costs one point of quality and halves the load.** Going to 25 costs six. The knee is obvious, and you would never have found it by reasoning. This is usually the first change to make.

### Lever 2: batch the pairs

A surprising number of first implementations score candidates in a loop:

```python
# slow: 50 separate model calls
scores = [model.predict([(q, c.text)])[0] for c in cands]

# fast: one batched call
scores = model.predict([(q, c.text) for c in cands],
                       batch_size=64)
```

**A GPU processes 50 pairs together in barely more time than one**, for the same reason batching helps LLM serving. This can be a 5× or 10× improvement for a one-line diff.

### Lever 3: shorter inputs

Cost also grows with the tokens per pair. **If passages are 900 tokens and the answer is nearly always discernible from the first 350**, truncate for reranking, while still sending the full passage to the LLM. Verify on the eval set, since it can hurt where conclusions come last.

### Lever 4: a smaller model

Rerankers come in sizes, roughly from 30 million to several billion parameters.

| Reranker | Right passage in top 6 | 50 pairs on one GPU |
|---|---:|---:|
| Large | 95% | 140 ms |
| **Base** | **94%** | **32 ms** |
| Small | 91% | 11 ms |

For most products the middle row is the right one. **Try the sizes on your own queries before assuming you need the largest.**

### Lever 5: don't rerank everything

Some queries don't need it at all. **If a teller types `circular RBO/2025/118`, keyword search has already put that document first.** A cheap rule skips the stage:

```python
def should_rerank(query, candidates):
    if looks_like_identifier(query):
        return False
    top, second = candidates[0].score, candidates[1].score
    if top > 2 * second:          # first stage is already sure
        return False
    return True
```

And **cache** the reranked results for very frequent questions, keyed on the query and the user's permission scope. On the first of the month, a great many tellers ask the same ten things.

### Lever 6: decide what happens when it's slow

Finally, treat it like any other dependency. **Give it a timeout and a fallback**: if reranking hasn't returned in 250 ms, use the first-stage order and record that it happened.

```python
async def ranked(question, candidates):
    try:
        async with asyncio.timeout(0.25):
            return await reranker.score(question, candidates)
    except TimeoutError:
        metrics.increment("rerank.timeout")
        return candidates
```

One subtlety: **the score threshold from the previous step doesn't exist on this path.** Decide deliberately what the assistant does then. For a bank, it might show the source passages without generating an answer.

### Prove it earns its place

The second callout on this step is the one that applies before any of the levers: **show the gain on recall@k or answer quality before adding the stage.** A reranker is another model to deploy, monitor and pay for. The case for it is an A/B on your own test set:

```
300 labelled branch questions

                        without    with     
right passage in top 6    71%      94%     +23 points
answers judged correct    74%      91%     +17 points
wrong answers, confident  14%       3%     -11 points
p95 latency               1.35 s   1.41 s  +60 ms
cost per 1,000 queries    $11.20   $12.05  +$0.85
```

**That table is the whole argument**, and it takes a day to produce. With it, the meeting about whether to add a GPU is short. Without it, you have an opinion.

Note the second and third rows. **Retrieval metrics are the fast proxy and answer quality is what you care about**, so measure both at least once.

### When you wouldn't add one

For balance, and because interviewers like to hear it:

- **recall@100 is low.** The problem is upstream
- **recall@5 is already high.** There is no gap to close
- **Search-as-you-type.** There is no room in a 100 ms budget
- **A tiny corpus.** If there are 150 FAQs, you may not need retrieval at all

### The whole answer, in one minute

> "Retrieval is two problems: getting the answer into a candidate set and getting it to the top. Hybrid search does the first in about 20 ms, and a cross-encoder does the second by reading query and passage together, at the cost of one model run per pair. I rerank about 50 candidates, keep the top five or six above a calibrated score and abstain if nothing clears it. Cost scales with queries times candidates, so I batch, tune the candidate count and put a timeout with a fallback on it. And I'd only add it after showing the gap between recall@5 and recall@100."

### Reading the diagram

The finished pipeline: **question, hybrid retrieval, cross-encoder, top 6, LLM.** It is 10:30 on the first of the month and p95 has tripled. **Point to the box, say the formula for its load and give the first three things you would change.** That is very close to a real interview question.

### What an interviewer will push on

*"The reranker is your latency bottleneck at peak. What do you do?"* Confirm it's queueing, then cut work per query: batch the pairs, reduce candidates to the knee of the recall curve, truncate inputs or use a smaller model and skip reranking for identifier queries. Add capacity based on queries × candidates at peak, and put a timeout on the stage with a fallback to first-stage ordering.

> **New words**
> - **Fallback:** an alternative path used when a component fails or exceeds its time limit.
> - **Knee (of a curve):** the point beyond which further increases bring much smaller gains.

### Check yourself

**1. You rerank 80 candidates at 40 queries per second. How many pairs per second must the reranker handle, and what happens if you cut to 40 candidates?**
3,200 pairs per second, and 1,600 after the cut.

**2. A colleague wants to add a reranker to a system where recall@5 is already 96%. What do you say?**
There is very little for it to improve. Measure where the remaining failures come from before adding a model and its latency.

**3. The reranker times out and the system falls back to first-stage order. What safety feature has silently disappeared?**
The score threshold used for abstaining. The fallback path needs its own rule for when not to answer.
