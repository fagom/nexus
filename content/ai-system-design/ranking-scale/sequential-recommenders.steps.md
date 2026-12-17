## 1
### Sunday, 6:40 pm

Aisha's in-laws are coming to dinner in Hyderabad at eight, and Aisha has decided, late, to make haleem. They open a video app. In four minutes they watch: *haleem in a pressure cooker*, *how much dalia for haleem*, *haleem without a ghotni.*

**What should the app show fourth?**

You know the answer instantly. Something about finishing haleem: the tempering, the fried onions, how to tell when it is done. **You knew it from the last three videos.**

Here is what the recommender actually shows:

```
Up next for Aisha
  1. IPL auction: every team's squad
  2. Ergonomic office chairs under ₹15,000
  3. Kashmir travel vlog, day 4
```

### Why it did that

It isn't broken. **It knows Aisha very well, on average.** Over the last six months they have watched a lot of cricket, researched a chair and planned a holiday. Their user vector, the summary of their taste that the model recommends from, is built from all of it:

```
Aisha's last 6 months, 2,400 watches

cricket     ████████████████  34%
home office ████████          17%
travel      ███████           15%
news        ██████            13%
cooking     ███                6%   ◀── haleem lives in here
other       ███████           15%
```

Three more cooking videos move that 6% to 6.1%. **To a model that represents Aisha as an average of their history, the most important fact about them right now is a rounding error.** That is the summary of the step: a user who watched three recipes wants something different from their monthly average.

### Order carries meaning

It is worse than the averaging, in a way that's worth seeing clearly. Consider two people with **exactly the same set of watches:**

```
A:  how to buy a used Activa  →  Activa insurance  →  Activa first service
B:  Activa first service  →  Activa insurance  →  how to buy a used Activa
```

**A has bought a scooter.** Show them a helmet, or how to check tyre pressure. **B is selling theirs and looking for the next one**, or something close to it. Show them listings.

Any representation that treats history as a bag of items, in which order is discarded, gives these two people identical recommendations. **The sequence is the signal.**

### Predict the next item

So the problem gets reframed, and the reframing is the whole lesson. Instead of

> *What does this person like?*

ask

> **Given what this person just did, in this order, what will they do next?**

```
[pressure cooker haleem] → [how much dalia] → [no ghotni] → ?

   0.19   haleem tempering and fried onions
   0.11   how long does haleem keep
   0.07   sheermal at home
   ...
   0.001  IPL auction
```

If that looks familiar, it should. **It is exactly what a language model does, with videos in place of words.** *The chef added salt to the ___.* A sequence comes in and a distribution over the next token comes out. Much of this field is the result of taking that resemblance seriously, and the same architecture, the transformer, turns out to work very well.

### The training data is free

A pleasant consequence. **No labelling is needed: every history already contains thousands of answered questions.** One session of five watches gives four examples:

```python
def examples(seq: list[int]):
    for i in range(1, len(seq)):
        yield seq[:i], seq[i]          # (what came before, what came next)

list(examples([11, 42, 7, 93]))
# ([11],         42)
# ([11, 42],      7)
# ([11, 42, 7],  93)
```

### Both time scales

One correction before it sounds as though history is useless. **Aisha really does like cricket**, and at 11 pm, after the guests have gone, the IPL auction is a great recommendation. A good system holds two things:

| | **Long-term interest** | **Session intent** |
|---|---|---|
| Question | Who is Aisha? | **What is Aisha doing?** |
| Built from | Months of history | **The last minutes or hours** |
| Changes | Slowly | Within three clicks |
| Model | Two-tower, user embedding | **Sequence model** |
| Right at 6:44 pm | Cricket | **Haleem** |

A sequential recommender is usually **added to** an existing system, as another candidate source and as features for the ranker. It doesn't replace it.

### The first thing to build

And, as ever, there is a baseline that should exist before any transformer. **Count what people watch after what:**

```python
next_after: dict[int, Counter] = defaultdict(Counter)

for session in sessions:
    for a, b in zip(session, session[1:]):
        next_after[a][b] += 1

def recommend(last_item: int, k=10):
    return [i for i, _ in next_after[last_item].most_common(k)]
```

A first-order Markov chain, in eight lines. **It would already have shown Aisha haleem.** Its limits define what the real model must add: it looks only at the last item, so one accidental tap on a cat video and it forgets the haleem, and it knows nothing about videos it has never seen followed by anything.

### Clarify

```
"How fast must a watch affect
 recommendations?"             within seconds
"How much history?"            last ~200 actions, plus long-term
"Catalogue?"                   30M videos
"Daily actives?"               25M, ~120 actions each
"Latency?"                     p99 50 ms for this source
"Logged-out?"                  yes. a session is all we have
```

The first line decides the infrastructure and is the subject of step 2. The last is a quiet argument for this approach: **for a logged-out visitor, the sequence is the only personalisation available at all.**

### Reading the diagram

Two boxes: **user actions** and a **sequence encoder.** The encoder is the thing that turns an ordered list into a prediction. **Before reading on, write Aisha's four minutes on the left as a list, and on the right write what you would want to come out.** Then shuffle the list and decide whether your answer changes. If it does, you have made the case for the second box.

### What an interviewer will push on

*"Why use a sequential model for recommendations?"* Because intent shifts faster than long-term averages move. A user vector built from months of history barely changes after three cooking videos, and it discards order, which carries meaning. A sequence model predicts the next action from the recent ordered actions. I'd run it alongside long-term models, and benchmark it against a simple item-to-item transition baseline.

> **New words**
> - **Sequential recommender:** a model that predicts a user's next interaction from the ordered sequence of their previous ones.
> - **Session intent:** what a user is trying to do in the current period of use.
> - **Markov chain:** a model in which the next state depends only on the current one.

### Check yourself

**1. A user buys a phone and then sees phone recommendations for a month. What would a sequence-aware system do differently?**
It can learn that a phone purchase is typically followed by cases, chargers and screen guards, so the purchase changes what comes next instead of simply reinforcing "likes phones".

**2. What is the main weakness of "show what people most often watch after the last video"?**
It conditions on a single item, so one stray click derails it and earlier context is ignored. It also has nothing for items without transition history.

## 2
### It has to be now

Back to Aisha. Suppose the sequence model is already trained and excellent. **It runs on a user history that is assembled by a batch job every night at 2 am.**

At 6:44 pm, having watched three haleem videos, Aisha refreshes the app. The model is called. **It is handed their history as of 2 am this morning, which contains no haleem at all**, and it recommends the IPL auction with great sophistication.

```
18:40  haleem in a pressure cooker      ┐
18:41  how much dalia for haleem        │  happened
18:43  haleem without a ghotni          ┘
18:44  app asks for recommendations
02:00  … the job that would notice these runs

dinner is at 20:00
```

A sequence model is only as current as its sequence. **So the first piece of engineering has nothing to do with the model: actions must reach it in seconds.**

### The path of one watch

Follow 18:43 through the system. It is a short pipeline, and each box in the diagram is one stage:

```
Aisha's phone
    │  {"user": 5521, "item": 90417, "action": "watch", ...}
    ▼
┌──────────────┐
│ event stream │   Kafka, partitioned by user id         ~200 ms
└──────┬───────┘
       ▼
┌──────────────┐
│sequence store│   append to user 5521's recent list     ~100 ms
└──────┬───────┘
       ▼
  read by the encoder on Aisha's next request
                                        total: under a second
```

### What an event contains

It is worth designing the record, since the model can only ever learn from what is in it:

```json
{
  "user": 5521,
  "item": 90417,
  "action": "watch",
  "watched_s": 214,
  "duration_s": 231,
  "ts": "2026-12-13T18:43:07+05:30",
  "surface": "up_next",
  "device": "android"
}
```

`watched_s` against `duration_s` says they watched 93% of it. **`ts` is the time it happened on the device**, which matters later. `surface` says it was recommended rather than searched for.

### Skips included

Now two words from the summary that carry a lot: **skips included.** Consider what Aisha did at 18:42, between the second and third haleem videos:

```
18:42  "Haleem at Pista House — food vlog"   watched 3 seconds, swiped
```

**That swipe is some of the most valuable information in the session.** It says: *not restaurant reviews. I'm cooking.* A pipeline that only records completed watches would show the model someone interested in haleem, full stop, and it would happily serve five more vlogs.

So skips, hides, "not interested" and quick back-presses are events like any other, **with their type recorded so the model can tell them apart from watches.**

### Partition by user

One detail on the stream. **Events are partitioned by user id**, which means all of Aisha's events go to the same partition and are therefore processed in order. For a sequence model that is essential: *bought a scooter, then insured it* must not arrive as *insured it, then bought it.*

```python
producer.send("user-actions",
              key=str(event.user).encode(),     # same user → same partition
              value=event.to_json())
```

### The sequence store

The consumer's job is small: **append to a per-user list, and keep the list short.** A Redis sorted set does it, scored by event time:

```python
MAX_LEN = 200

async def on_event(e: Event):
    key = f"seq:{e.user}"
    pipe = redis.pipeline()
    pipe.zadd(key, {e.compact(): e.ts_ms})
    pipe.zremrangebyrank(key, 0, -(MAX_LEN + 1))   # keep the newest 200
    pipe.expire(key, 30 * 86_400)
    await pipe.execute()

async def recent(user: int, n=200) -> list[Event]:
    raw = await redis.zrange(f"seq:{user}", -n, -1)
    return [Event.from_compact(r) for r in raw]    # oldest → newest
```

Three properties fall out of using a sorted set keyed by time and content:

- **Late events land in the right place.** Aisha's phone lost signal in the kitchen and sent 18:41 after 18:43. It is sorted by when it happened
- **Duplicates are absorbed.** Kafka delivers at least once, and adding the same member twice changes nothing
- **It stays bounded.** 200 events and no more, however much they watch

### Sizing it

```
25M daily actives × 120 actions        = 3 billion events a day
                                       ≈ 35,000 a second average
                                       ≈ 100,000 a second at peak

sequence store:
30M users kept × 200 events × ~24 B    ≈ 145 GB
```

A Redis cluster of a few nodes. **At request time, fetching Aisha's sequence is one read of about 5 KB, in a millisecond.**

### And keep everything

The sequence store holds the last 200. **The full stream is also written to cheap object storage, forever or for as long as policy allows**, because training needs history as it was. Step 6 depends on this.

```
event stream ──┬──▶ sequence store      last 200, fast      for serving
               └──▶ data lake (Parquet) everything, cheap   for training
```

### What to watch

One metric tells you whether this step is working, and it should be on a dashboard: **the delay from an action happening to it being visible to the model.**

```
action → readable in sequence store
p50   0.4 s
p99   2.1 s        alert if > 10 s for 5 min
```

If a consumer falls behind, **nothing errors.** Recommendations simply drift back to being about yesterday, and without this number nobody knows why.

### Privacy

A short note that belongs in the design. **This is a record of what a person did, minute by minute.** It needs a retention period, deletion that propagates to both the store and the lake, a way for the user to clear their history that takes effect on the next request and care about which events are used at all: a search for a medical symptom shouldn't reshape somebody's feed in front of their family.

### Reading the diagram

Two boxes have appeared between the user and the encoder: an **event stream** and a **sequence store.** **Trace Aisha's 18:42 swipe through them and say what arrives at the encoder.** Then stop the arrow between the stream and the store for an hour, and describe what Aisha experiences and which alert should have fired.

### What an interviewer will push on

*"How do you make recommendations react to what a user did ten seconds ago?"* Stream the events: client events go to a log partitioned by user, a consumer appends them to a bounded per-user sequence in a low-latency store ordered by event time and the model reads that at request time. I'd include negative events like skips, make writes idempotent, archive the full stream for training and monitor action-to-visibility lag.

> **New words**
> - **Event stream:** a durable, ordered log of events that consumers read as they arrive.
> - **Partition key:** the field that decides which partition an event goes to. Events with the same key stay in order.
> - **Event time:** when something happened, as opposed to when it was processed.

### Check yourself

**1. Why partition the action stream by user id?**
So that all of one user's events are processed in order by the same consumer. The order of actions is the signal a sequence model uses.

**2. A consumer restarts and reprocesses the last ten minutes of events. What should happen to users' sequences?**
Nothing. Writes should be idempotent, for example members of a sorted set, so replaying an event doesn't duplicate it.

## 3
### Which of these matters?

Aisha's sequence is now fresh. By 6:50 it reads:

```
1. IPL auction highlights            (yesterday)
2. office chair review               (yesterday)
3. haleem in a pressure cooker
4. how much dalia for haleem
5. cat falls off a fridge            ◀── their nephew took the phone
6. haleem without a ghotni
7. frying onions for biryani         → what is 8?
```

To predict item 8, **some of these matter a great deal and some not at all.** Items 3, 4, 6 and 7 are the story. The chair is irrelevant. The cat is an accident.

A person reading that list does this weighing without noticing. **The question for this step is how a model can do it.**

### Two ways that don't work well

**Average the items.** Turn each into a vector and take the mean. The cat gets the same vote as the haleem, and order is lost.

**Weight by recency.** Newer counts more. Better, and it gives the cat, at position 5, more influence than the pressure cooker video at 3. **Recent isn't the same as relevant.**

What we want is for the weights to depend on the content: *given that I'm looking at onions for biryani, which earlier items are related to this?* That mechanism is **self-attention.**

### Attention, concretely

Every item in the sequence produces three small vectors, and they have intuitive roles:

- A **query**: *what am I looking for?*
- A **key**: *what do I offer to others who are looking?*
- A **value**: *what information do I pass on if I'm chosen?*

Take item 7, onions for biryani. Its query says, loosely, *earlier things about cooking this kind of meal.* **It is compared with the key of every earlier item**, by dot product, and a softmax turns the scores into weights that add up to one:

```
query from "frying onions for biryani", against each earlier key

item                          score    weight
IPL auction highlights         0.2      0.02  ▏
office chair review            0.1      0.02  ▏
haleem in a pressure cooker    2.9      0.34  ███████
how much dalia for haleem      2.4      0.21  ████
cat falls off a fridge         0.0      0.02  ▏
haleem without a ghotni        2.8      0.31  ██████
(itself)                       1.5      0.08  ██
                                        ────
                                        1.00
```

The new representation of item 7 is the weighted sum of the values: **86% haleem, 2% cat.** The nephew has been handled, and nobody wrote a rule about cats.

### In code

The core operation is short:

```python
import math, torch

def causal_attention(x, Wq, Wk, Wv):
    q, k, v = x @ Wq, x @ Wk, x @ Wv                   # [T, d] each
    scores = q @ k.T / math.sqrt(q.size(-1))           # [T, T]
    T = x.size(0)
    future = torch.triu(torch.ones(T, T, dtype=torch.bool), diagonal=1)
    scores = scores.masked_fill(future, float("-inf")) # no peeking ahead
    return torch.softmax(scores, dim=-1) @ v
```

One line deserves attention of its own: **the mask.** When computing the representation at position 4, the model is not allowed to look at positions 5, 6 or 7. **It will be trained to predict the next item, and if it could see the next item it would learn to copy it.** This is called *causal* masking.

```
who may look at whom

         1  2  3  4
    1  [ ✓  ·  ·  · ]
    2  [ ✓  ✓  ·  · ]
    3  [ ✓  ✓  ✓  · ]
    4  [ ✓  ✓  ✓  ✓ ]      each row sees itself and the past
```

### The full encoder

The model, known in the literature as **SASRec**, is this operation stacked a couple of times, with embeddings at the bottom:

```python
class SeqEncoder(nn.Module):
    def __init__(self, n_items, d=128, max_len=200, layers=2, heads=4):
        super().__init__()
        self.item = nn.Embedding(n_items, d)
        self.pos = nn.Embedding(max_len, d)
        self.action = nn.Embedding(8, d)          # watch, skip, like, ...
        block = nn.TransformerEncoderLayer(d, heads, 4 * d, batch_first=True)
        self.blocks = nn.TransformerEncoder(block, layers)

    def forward(self, items, actions):
        T = items.size(1)
        x = self.item(items) + self.action(actions) + self.pos(torch.arange(T))
        mask = nn.Transformer.generate_square_subsequent_mask(T)
        h = self.blocks(x, mask=mask, is_causal=True)
        return h[:, -1]                           # state after the last action
```

Three embeddings are added at the input, and each answers a question: **which video, what did they do with it and where in the sequence was it.** The position embedding is needed because attention by itself has no idea of order. The action embedding is how a three-second skip becomes different from a full watch.

What comes out, the last line, is **one vector of 128 numbers meaning roughly "where Aisha is right now".** Step 4 uses it.

### Training it

The loss is the reframing from step 1: **at every position, the model's output should be close to the embedding of the item that actually came next, and far from some that didn't.**

```python
def loss(model, items, actions, negatives):
    h = model.all_positions(items[:, :-1], actions[:, :-1])   # [B, T, d]
    pos = (h * model.item(items[:, 1:])).sum(-1)              # the true next
    neg = (h * model.item(negatives)).sum(-1)                 # sampled wrong
    return -(F.logsigmoid(pos) + F.logsigmoid(-neg)).mean()
```

One sequence of 200 gives 199 training examples in a single pass, **which is a large part of why transformers are efficient at this.**

Note that the targets should be **positive** actions. You want to predict what Aisha will watch next, and not what they will skip next, so skipped items stay in the input and are excluded as targets.

### Why not an RNN?

A natural question, since recurrent networks were built for sequences. **An RNN reads the history one item at a time and carries a single running summary.** Two consequences: information from 40 items ago has been overwritten many times, and training can't be parallelised along the sequence. Attention lets position 200 look directly at position 3, and computes all positions at once. Its cost grows with the square of the length, **which is the subject of step 7.**

### How small this is

It is worth correcting an intuition. **These are not large language models.** Two layers, 128 dimensions, a few million parameters outside the item embeddings. A forward pass over 200 actions takes a couple of milliseconds on a GPU. The big part is the embedding table:

```
transformer blocks              ~0.4M parameters
item embeddings  30M × 128      3.8 billion parameters   ◀── nearly all of it
```

That imbalance is typical of recommenders, and it is why the *Training with Huge Embedding Tables* lesson exists.

### Reading the diagram

The change line says **sequence encoder.** The boxes are the same four, and you now know what happens in the last one. **Take the seven items from the top of this step, send them through, and draw which earlier items item 7 draws an arrow to, with thickness for weight.** Then say what would change if you removed the causal mask during training, and why the offline results would look wonderful.

### What an interviewer will push on

*"How does a transformer-based sequential recommender work?"* Each past action is embedded with its item, action type and position. Causal self-attention lets each position weight the earlier actions by relevance, so related items dominate and stray clicks are discounted. It's trained to predict the next positively engaged item at every position, against sampled negatives, and the final position's output is the user's current-intent vector. SASRec is the standard reference.

> **New words**
> - **Self-attention:** a mechanism in which each element of a sequence computes a weighted combination of the others, with weights derived from their content.
> - **Causal mask:** a restriction that lets each position attend only to itself and earlier positions.
> - **Position embedding:** a learned vector added to each element to tell the model where in the sequence it is.

### Check yourself

**1. Why is a causal mask needed when training on next-item prediction?**
Without it, the representation used to predict the next item could attend to that item itself. The model would learn to copy the answer and be useless at serving time.

**2. A sequence has one accidental click on an unrelated video. Why does attention handle this better than recency weighting?**
Attention weights depend on relevance to the current context, so the unrelated item receives little weight even if it is recent. Recency weighting would give it a large weight because it is recent.

## 4
### We have a vector. Now what?

The encoder has read Aisha's session and produced 128 numbers that mean, roughly, *cooking a slow Hyderabadi meat dish, right now, not interested in restaurants.*

**128 numbers are not a recommendation.** There are two quite different ways to turn them into one, and a mature system uses both. That is this step.

### Use 1: search with it

The first is the direct one. **The encoder was trained so that its output lands near the embedding of the next video.** So take that output and ask: which of the 30 million videos are nearest to it?

```
Aisha's sequence
      │
   encoder                         2 ms
      │
      ▼
[0.31, -0.72, 0.08, ...]  ──▶  ANN index over 30M item vectors   8 ms
                                        │
                                        ▼
                               0.91  haleem tempering, final step
                               0.88  how to tell haleem is done
                               0.84  birista: crisp fried onions
                               0.79  sheermal at home
                               ...   top 300 → candidates
```

```python
async def sequence_candidates(user: int, k=300) -> list[Candidate]:
    events = await store.recent(user)
    if len(events) < 3:
        return []                                   # not enough to go on
    q = encoder(*tensorise(events))
    ids, scores = await index.search(q, k)
    return [Candidate(i, s, source="sequence") for i, s in zip(ids, scores)]
```

This is **retrieval.** It is a two-tower model in which the user tower happens to be a transformer over recent actions, and everything known about two-tower serving applies: item vectors are precomputed, the index is rebuilt with each model version and the encoder and index must come from the same training run.

It becomes one more candidate source, alongside trending, follows and the long-term model.

### Use 2: ask about each candidate

The second use comes later in the funnel. By the ranking stage there are 500 candidates from all sources, and **now we can afford to ask a sharper question about each one: how does this particular video relate to Aisha's history?**

The difference matters, and an example shows why. Suppose one candidate is *ergonomic chair: 6 months later.*

```
USE 1: one summary vector
   the session summary is all haleem.
   the chair video is far away. score: low

USE 2: compare the CANDIDATE with the history
   "does anything in Aisha's past relate to THIS video?"

   IPL auction highlights         0.01
   office chair review            0.91  ◀── yes. strongly
   haleem in a pressure cooker    0.01
   ...
   → feature: "has a closely related past interest"
```

**A single vector has to summarise the past before it knows what it will be asked.** The chair was squeezed out of it, reasonably. With the candidate in hand, the model can go back into the history and look for what is relevant to *this item.*

This is **target attention**, the idea behind Alibaba's Deep Interest Network. The candidate acts as the query, and the history supplies keys and values:

```python
def target_attention(candidates, history, W):
    # candidates: [N, d]   history: [T, d]
    scores = (candidates @ W) @ history.T / math.sqrt(history.size(-1))
    weights = torch.softmax(scores, dim=-1)        # [N, T]
    return weights @ history                       # [N, d] one summary PER candidate
```

The output is a different summary of Aisha for every candidate: **a cooking Aisha when scoring haleem and a furniture-buying Aisha when scoring the chair.** It is fed to the ranker alongside its other features.

### Choosing between them

They answer different questions at different costs:

| | **Sequence → vector → search** | **Target attention in the ranker** |
|---|---|---|
| Stage | Retrieval | Ranking |
| Question | What might come next? | **How does this item relate to their past?** |
| Items considered | 30 million | 500 |
| History summary | One, for everything | **One per candidate** |
| Cost per request | 1 encoder pass + 1 search | 500 × attention over the history |
| Precomputable items | **Yes** | No |
| Best at | Finding what fits the session | **Scoring precisely** |

It is the same split as two-tower versus ranker in any recommender. **You can't run target attention over 30 million videos, because it needs the candidate as an input.** So the vector finds them and the attention judges them.

### Caching the encoder

A serving detail that saves a lot. **Aisha's vector only changes when their sequence changes.** They might scroll the feed for a minute, triggering six requests, without watching anything. So cache it, keyed by the last event:

```python
async def intent_vector(user: int) -> Tensor:
    events = await store.recent(user)
    key = f"vec:{MODEL_ID}:{user}:{events[-1].id}"
    if hit := await cache.get(key):
        return hit
    v = encoder(*tensorise(events))
    await cache.set(key, v, ttl=600)
    return v
```

A new watch changes the key, so there is nothing to invalidate. **The model id is in the key too**, or a deploy would serve vectors from the old model against the new index.

### When there is no sequence

Note the early return in the first code block. **A user with two events gets no candidates from this source**, and the system falls back to its other sources. Within a few taps there is enough, which is one of the nice properties of the approach: it warms up in a minute, where a long-term profile takes weeks.

### Reading the diagram

A new box, **vector search**, hangs off the encoder. **That arrow is use 1. Use 2 isn't drawn, so draw it: where would a ranker sit, and which two things would have to arrow into it?** Then say which of the two uses would recommend the chair video to Aisha at 6:50 pm.

### What an interviewer will push on

*"Once you have a sequence model, how do you use it in production?"* Two ways. For retrieval, the final hidden state is a user-intent vector searched against precomputed item embeddings with ANN. For ranking, target attention uses each candidate as the query over the user's history, giving a candidate-specific summary that a single vector can't. I'd cache the intent vector until the sequence changes and version it with the index.

> **New words**
> - **Target attention:** attention over a user's history in which the candidate item being scored acts as the query.
> - **Intent vector:** an embedding summarising what a user is currently interested in.

### Check yourself

**1. Why can't target attention be used to retrieve from a catalogue of 30 million items?**
It needs the candidate as an input, so it would have to be evaluated once per item. Retrieval needs a user vector that can be computed once and searched against precomputed item vectors.

**2. A user's cached intent vector is keyed only by user id with a one-hour TTL. What goes wrong?**
New actions don't affect recommendations for up to an hour, which defeats the point of a sequence model. Key it by the latest event id as well.

## 5
### The catalogue as a multiple-choice question

Look again at how the next video has been chosen so far. **Every one of the 30 million videos has its own learned vector, and prediction means finding the nearest.** That works, and it has three awkward properties:

- **The embedding table is enormous.** 30 million × 128 numbers, 15 GB before anything else
- **A video uploaded an hour ago has no useful vector**, because vectors are learned from watches
- **Nothing is shared.** *Haleem tempering* by one creator and *haleem tempering* by another are as unrelated, at birth, as haleem and a tractor

A newer family of models approaches the problem from the other direction, and it is increasingly asked about in interviews. **Instead of searching for the next item, the model writes it out.**

### Give items addresses

The idea starts with something familiar. **A PIN code identifies a place in pieces that get more specific:**

```
5 0 0 0 0 2
│ │ │  └──┴── the post office: Charminar
│ │ └──────── sorting district: Hyderabad
│ └────────── sub-region: Telangana
└──────────── zone: south
```

Two places whose codes begin the same way are near each other. **You know a lot about 500004 if you know 500002, even if you have never been there.**

Now do that for videos. **Give each video a short code of, say, four numbers, assigned from its content, so that similar videos share a prefix:**

```
                                  code
haleem tempering, final step     [12, 41,  7, 203]
how to tell haleem is done       [12, 41,  7,  88]
birista: crisp fried onions      [12, 41, 30,  15]
sheermal at home                 [12, 66,  2, 140]
IPL auction highlights           [51,  9, 88,   6]
                                   │   │   │    └── which exact video
                                   │   │   └─────── haleem
                                   │   └─────────── slow meat dishes
                                   └─────────────── cooking
```

These are called **semantic IDs.** Nobody assigns the meanings by hand: they come from running each video's content embedding through a quantiser, which clusters coarsely for the first number, then clusters what is left over for the second and so on. The technique is residual quantisation:

```python
def semantic_id(vec, codebooks):
    code, residual = [], vec.clone()
    for book in codebooks:                  # e.g. 4 books of 256 entries
        i = torch.cdist(residual[None], book).argmin()
        code.append(int(i))
        residual = residual - book[i]       # describe what is still unexplained
    return code
```

Four numbers from 0 to 255 can address **4 billion items**, using codebooks of just 1,024 vectors in total, against 30 million.

### Then predict the code

Aisha's history becomes a sequence of codes, **and the model is trained to write the next one, a number at a time, exactly as a language model writes the next word:**

```
input    [51,9,88,6] [12,41,7,19] [12,41,7,64] [12,41,30,2]   ← their session

model    first number:   12   (cooking)                p = 0.81
         then:           41   (slow meat dishes)       p = 0.74
         then:            7   (haleem)                 p = 0.58
         then:          203                            p = 0.21

output   [12, 41, 7, 203]   →   "haleem tempering, final step"
```

To get ten recommendations instead of one, use **beam search**: keep the ten most probable partial codes at each step. **There is no ANN index and no nearest-neighbour search. Retrieval has become generation.** This is the approach in Google's TIGER paper, and variants of it run in production at several large companies.

### What this buys

Go back to the three awkward properties:

| Problem | With semantic IDs |
|---|---|
| Giant embedding table | A few thousand code vectors |
| **New video has no vector** | **It gets a code from its content, immediately.** It shares a prefix with videos the model already understands |
| Nothing shared between similar items | Sharing is the whole design. What the model learns about `[12, 41, 7, *]` applies to every haleem video |

The second row is the strongest. A haleem video uploaded at 6:30 pm is `[12, 41, 7, 219]`, **and a model that knows Aisha wants `12, 41, 7` can recommend it at 6:50 without anyone ever having watched it.**

### The catch

Now the callout on this step: **generated codes must be checked against the live catalogue.**

A model that writes its answer can write a wrong one. Four numbers from 0 to 255 have 4 billion combinations and only 30 million are real videos, so **the model can produce a code that belongs to nothing at all.** It is the recommender's version of a hallucination. And even a real code may belong to a video that was deleted this morning, or isn't available in India.

The strong fix is to make invalid output impossible. **Build a prefix tree of the codes that exist, and at each step only allow numbers that lead somewhere:**

```python
def build_trie(catalogue) -> dict:
    root: dict = {}
    for item in catalogue:
        node = root
        for c in item.code:
            node = node.setdefault(c, {})
    return root

def allowed_next(trie: dict, prefix: list[int]) -> list[int]:
    node = trie
    for c in prefix:
        node = node[c]
    return list(node.keys())
```

```
model has written [12, 41] and wants to continue

all 256 numbers:          0 1 2 ... 7 ... 30 ... 255
trie says these exist:          2    7     30  91
                          everything else → probability 0
```

This is **constrained decoding.** After generation, a final check against live state handles the rest: not deleted, not blocked, available here, not already watched.

```python
items = [catalogue.by_code(c) for c in beams]
return [i for i in items if i and catalogue.is_servable(i, user)]
```

### Collisions

One more practical wrinkle. **Two near-identical videos can quantise to the same four numbers.** The usual fix is a final position used purely to disambiguate, assigned in order within the group. It's a small detail and a good one to mention, since it shows you have thought about the mapping being one-to-one.

### What it costs

This is not free, and an even-handed answer says so:

| | **Embed and search** | **Generate codes** |
|---|---|---|
| Latency | **~10 ms** | 30–100 ms: several sequential steps, times the beam |
| New items | Weak without content features | **Strong** |
| Memory | Large table and index | **Small** |
| Invalid outputs | Impossible | **Must be constrained and checked** |
| Adding an item | Insert a vector | Assign a code, update the trie |
| Maturity | **Very** | Newer |

### What to recommend

In an interview, a sound position is: **start with embed-and-search, which is well understood and fast, and introduce generative retrieval as an additional candidate source where its strengths matter**, typically a catalogue with heavy churn of new items. Then let an experiment decide its quota.

### Reading the diagram

A new box, **ID generator**, hangs off the encoder beside vector search. **Both turn the same encoder output into candidate videos. Send the 6:30 pm upload, which nobody has watched, towards each of them and say which box can return it.** Then name the check that must sit after the ID generator and has no equivalent after vector search.

### What an interviewer will push on

*"What is generative retrieval in recommendation?"* Items are assigned short semantic IDs by quantising their content embeddings, so similar items share prefixes. A sequence model is trained to generate the next item's ID token by token, with beam search giving multiple candidates. It helps with new items and removes the giant embedding table, at the cost of latency and the risk of generating invalid IDs, which I'd prevent with trie-constrained decoding and a live catalogue check.

> **New words**
> - **Semantic ID:** a short sequence of discrete codes assigned to an item from its content, so that similar items share leading codes.
> - **Residual quantisation:** encoding a vector in stages, each stage describing what the previous ones left unexplained.
> - **Constrained decoding:** restricting a generative model at each step to outputs that can lead to a valid result.

### Check yourself

**1. Why can a generative recommender suggest a video that has never been watched?**
Its ID is assigned from content and shares a prefix with similar videos. The model can generate that prefix from what it has learned about those videos.

**2. A model generates the code [12, 41, 99, 3] and no video has that code. How is this prevented?**
Constrained decoding with a trie of existing codes: after [12, 41], only continuations that exist in the catalogue are allowed, so 99 would have zero probability.

## 6
### 94% accurate

A young engineer on the team trains the sequence model over a weekend and comes in on Monday very happy. **It predicts the next video correctly, in the top ten, 94% of the time.** The previous best anyone had managed was 31%.

They ship it to a 1% experiment. **In production it is slightly worse than the eight-line Markov chain from step 1.**

There is a rule of thumb for this situation: **if an offline result looks too good, the model has seen the future.** This step is about the ways that happens, and it is one of the most valuable things to be able to discuss, because everybody who has built one of these has been burned.

### Leak 1: the obvious one

Start with how they split the data. **They shuffled all the sessions and held out a random 10% for testing.** So the test set contains a session from 3 December, and the training set contains thousands of sessions from 4, 5 and 6 December.

Think about what is in those. **On 4 December a new film's trailer dropped and everybody watched it.** A model trained on the 4th knows that trailer is enormous. Asked to predict what someone watched on the 3rd, it has information that did not exist on the 3rd.

```
WRONG: random split

Dec  1   2   3   4   5   6   7
     ■   ■   □   ■   □   ■   ■      ■ train   □ test
             ▲   └── the model learns from the 4th
             └────── and is tested on the 3rd

RIGHT: split by time

Dec  1   2   3   4   5   6   7
     ■   ■   ■   ■   ■   ■   □      train on the past, test on the future
                             ▲
```

The rule: **everything the model learns from must have happened before everything it is tested on.** In production it will always be predicting the future, so the test must too.

### Leak 2: the features

They fix the split and the number falls from 94% to 71%. Still much too good.

One of the features on each item in the history is `item_views`, **its view count. It was joined in from the items table, as of today, when the training set was built.**

Follow it. Aisha's session on 1 December ended with them watching a small haleem video. *In the two weeks since, that video went viral.* The training row says:

```
target video: haleem tempering
item_views:   4,200,000        ◀── its view count TODAY
              (on 1 December it had 900)
```

**The model has learned: predict whichever candidate is going to have millions of views.** It is reading the answer off a number from the future, and in production that number won't exist yet.

The fix has a name: a **point-in-time join.** Every feature must have the value it had **at the moment of the event**:

```sql
-- wrong: today's value
SELECT e.*, i.views
FROM   events e JOIN items i ON i.id = e.item_id;

-- right: the value as of when the event happened
SELECT e.*, s.views
FROM   events e
ASOF JOIN item_stats s
  ON   s.item_id = e.item_id AND s.recorded_at <= e.ts;
```

*For each event, find the most recent snapshot of the stats that is not later than the event.* It requires having kept the history of those stats, which is why the lake from step 2 keeps everything.

### Leak 3: the sequence itself

Fixed, and the number is 48%. One more.

The training sequence for a prediction at 18:44 was built by taking all of Aisha's events for that day and sorting by timestamp. **But look at when events arrived.** Aisha's phone had no signal in the kitchen from 18:30 to 19:05, and uploaded its events in a batch at 19:05.

```
what TRAINING thinks the model knew at 18:44      what the model ACTUALLY had
  18:40  pressure cooker haleem                     (nothing from this session.
  18:41  how much dalia                              the phone had not synced)
  18:43  haleem without a ghotni
```

**Training assumes the model had events that serving never had.** The model learns to lean heavily on the last two minutes, and in production the last two minutes are sometimes missing.

So a sequence is rebuilt **as it stood at that moment**, which means filtering on when the event reached us, and not only on when it happened:

```python
def sequence_as_of(user: int, t: datetime, n=200) -> list[Event]:
    events = [e for e in lake.events(user)
              if e.event_time < t              # it had happened
              and e.received_time < t]         # AND we knew about it
    return sorted(events, key=lambda e: e.event_time)[-n:]
```

Two timestamps on every event, and both are needed. **That is the summary of the step: rebuild each sequence as it stood at that moment.** The arrow in the diagram from the sequence store to training is labelled *point-in-time* for this reason.

With all three fixed, the offline number is **33%.** It is a little above the old best, it is real and the model beats the Markov chain in production.

### The most reliable fix

There is a way to make leaks 2 and 3 impossible instead of carefully avoided. **At serving time, log exactly what the model was given**, the sequence and the features, **and train on the logs.**

```python
async def recommend(user: int):
    seq = await store.recent(user)
    recs = await model.predict(seq)
    log.write(request_id=..., user=user,
              sequence=[e.id for e in seq],     # exactly what it saw
              shown=recs, ts=now())
    return recs
```

There is nothing to reconstruct. **The training input and the serving input are the same bytes.** It costs storage, and a new feature needs time to accumulate logs before you can train on it, and most mature teams do it anyway.

### A test worth automating

Because these bugs return, quietly, with every new feature, a cheap guard in CI:

```python
def test_no_feature_from_the_future(training_rows):
    for row in training_rows.sample(10_000):
        for f in row.features:
            assert f.as_of <= row.event_time, f"{f.name} is from the future"
```

And a smoke alarm for the rest: **if a training run's offline metric improves by more than a set amount over the previous one, require a human to look before it can be promoted.** Sudden brilliance is a symptom.

### Reading the diagram

A new box, **training**, with an arrow from the sequence store labelled **point-in-time** and another back into the encoder. **Say what that label forbids, in one sentence, using Aisha's phone with no signal.** Then say what the offline accuracy would do, and what production would do, if the label were removed.

### What an interviewer will push on

*"Your sequence model has great offline metrics and does nothing online. Why?"* I'd suspect leakage. A random train-test split lets it learn from the future, features joined at today's values encode later popularity and sequences reconstructed by event time can include events that hadn't arrived at serving time. I'd split by time, use point-in-time joins, filter on arrival time and ideally train on logged serving inputs.

> **New words**
> - **Data leakage:** information available during training or evaluation that won't be available when the model makes real predictions.
> - **Point-in-time join:** joining each example with feature values as they were at the time of that example.
> - **Training–serving skew:** a difference between the inputs a model sees in training and those it receives in production.

### Check yourself

**1. A training row for a purchase on 2 March includes the feature "user's total purchases", computed yesterday. What is wrong?**
It includes purchases made after 2 March, including possibly the one being predicted. It must be computed as of 2 March.

**2. Why store both event time and received time on every event?**
Event time gives the true order of actions. Received time says what the system knew at any moment, which is what decides what the model could have seen at serving time.

## 7
### The man who never closes the app

The model is live and it works. Then the infrastructure team asks about the bill, and somebody pulls up the heaviest users. **User 77120, a security guard in Secunderabad who has short videos running through every night shift, has 41,000 watches this year.**

Why not feed the model all of it? More history, better predictions. **The reason is in how attention works, and it's arithmetic.** Every position compares itself with every earlier position, so the cost grows with the **square** of the length:

```
history length     comparisons       relative cost
        50               2,500           1×
       200              40,000          16×
     2,000           4,000,000       1,600×
    41,000       1,681,000,000     672,000×
```

Ten times the history is a hundred times the work. **At 25 million daily users, each triggering dozens of requests, length is the single number that decides what this system costs.** The summary of the step names three responses: truncate, summarise and update incrementally.

### 1. Truncate

The first is the least clever and does most of the work. **Keep the last N actions.** And choose N by measuring, because the returns diminish quickly:

```
actions kept   recall@10   p99 latency   GPUs at peak
      20         0.291        4 ms            40
      50         0.318        6 ms            70
     200         0.331       14 ms           210    ◀── 
   1,000         0.336       96 ms         1,900
```

Illustrative, with the usual shape. **Going from 200 to 1,000 gains half a point and costs nine times the hardware.** What someone did in the last couple of hundred actions carries nearly all of the information about what they will do next.

A refinement that gets more out of the same N: **spend the slots on informative events.** Collapse a run of forty one-second skips into a single "skipped a lot" event, and they stop pushing out the last real watches.

```python
def compact(events: list[Event], n=200) -> list[Event]:
    out: list[Event] = []
    for e in events:
        if out and e.is_quick_skip and out[-1].is_quick_skip:
            out[-1] = out[-1].merged_with(e)      # one slot for the run
        else:
            out.append(e)
    return out[-n:]
```

### 2. Summarise

Truncation loses something real. **Aisha cooks haleem once a year, every December.** Last December's session is 2,200 actions back, and it would be very useful today.

The answer is that old history doesn't need to be a sequence. **Its order stopped mattering long ago, so compress it into a few numbers**, computed offline once a day:

```
AISHA, as the model sees them

last 200 actions         as a sequence, through attention     what are they doing?
─────────────────
last 30 days             topic mix: cricket .34, travel .15   what are they into?
last 2 years             long-term embedding                  who are they?
this month, past years   cooking: haleem, sheermal ↑          what is seasonal?
```

A detailed memory of the last hour and a compressed memory of everything before. **It is roughly how a person remembers.**

For products where specific old items matter, there is a middle option that is worth naming: **search the long history for the few hundred events most relevant to the candidate, and attend over only those.** Alibaba's SIM does this. It is retrieval, applied to a user's own past.

```python
def relevant_past(user: int, candidate: Item, k=100) -> list[Event]:
    return history_index.lookup(user, category=candidate.category, limit=k)
```

### 3. Update incrementally

The third saving is about repeated work. Aisha watches video 201. **The naive serving path re-runs attention over all 200 actions from scratch**, although 199 of them haven't changed since the request a minute ago.

Because of the causal mask from step 3, **the representations of earlier positions don't depend on later ones.** A new action can't change them. So cache their keys and values and compute only the new position:

```
request at 18:43     compute positions 1 … 200         200 units of work
                     keep their keys and values

request at 18:47     one new action                     
                     compute position 201,
                     attending over the cached 200        1 unit of work
```

It is the same **KV cache** that makes language model generation affordable. Two practical notes: the cache has a memory cost, so it is kept for users who are active right now, and when the window slides past its maximum length, rebuild it every so often.

```python
async def intent(user: int, new: Event) -> Tensor:
    state = sessions.get(user)
    if state is None or state.length >= MAX_LEN:
        state = encoder.encode_full(await store.recent(user, 200))
    else:
        state = encoder.extend(state, new)        # one position
    sessions.put(user, state, ttl=900)
    return state.last
```

### What a skip tells you

The last callout of the lesson looks like a small modelling question, and it is a favourite of interviewers because it reveals whether you think about data: **say what a skip tells you.**

Aisha swipes away from a video after two seconds. Here are things that might have happened:

- They don't like that kind of video
- They like it, and **they have already seen this one**
- They like it, **but not now**, because they are cooking
- The first frame was blurry, or it took three seconds to load
- They were looking for the previous video again
- Their nephew has the phone

So a skip is **evidence, of uncertain strength, about this item in this context.** It is not a statement about the person's taste, and it shouldn't be treated as the opposite of a like. In practice:

| Signal | Reasonable reading |
|---|---|
| Watched 95% | **Strong positive** |
| Watched 40% of a 30-minute video | Probably positive: that is 12 minutes |
| Skipped in 2 s, once | **Weak negative, for now, for this item** |
| Skipped five videos on one topic, this session | **Strong negative for the topic, this session** |
| Skipped while the video was still buffering | **Nothing.** Discard it |
| Tapped "not interested" | Strong, explicit negative |

And this is something a sequence model is unusually well suited to. **One skip among haleem videos and five skips in a row look completely different in sequence**, and the model can learn the difference. It couldn't, from a count.

### When it breaks

The fallbacks, in order:

```
encoder slow or down         → skip this candidate source.
                               other sources still fill the feed
sequence store lagging       → serve, with older sequences. alert
new or logged-out user       → trending + whatever 3 taps tell us
model deploy looks wrong     → switch encoder AND index back together
```

Nothing in this lesson should ever be able to produce an empty feed.

### The whole answer, in one minute

> "Intent shifts faster than long-term profiles, so I model the recent ordered actions. Events, including skips, stream into a bounded per-user sequence within a second. A small causal transformer encodes it, and I use the output for ANN retrieval and use target attention in the ranker, with generative retrieval over semantic IDs as an option for fresh catalogues. Training uses point-in-time sequences to avoid leakage. Cost is controlled by truncating to about 200 actions, summarising older history and caching keys and values."

### Reading the diagram

The finished system. **Put user 77120, with 41,000 watches, in at the left and say how many of those watches reach the sequence encoder, and what became of the others.** Then put in a visitor who has never opened the app before, and say what comes out of the right-hand side after their third video.

### What an interviewer will push on

*"Users can have tens of thousands of interactions. How do you handle that?"* Attention is quadratic in length, so I'd feed only the most recent couple of hundred actions, chosen from a measured accuracy-cost curve, compress older history into aggregate features or a long-term embedding and, where old specifics matter, retrieve the past events relevant to the candidate. At serving time, causal attention lets me cache keys and values and compute only new actions.

> **New words**
> - **Truncation:** keeping only the most recent part of a sequence.
> - **KV cache:** stored keys and values from earlier positions, allowing attention for a new position to be computed without reprocessing the old ones.
> - **Implicit negative:** a behaviour, such as a skip, that suggests disinterest without the user saying so.

### Check yourself

**1. Increasing history length from 100 to 400 actions multiplies attention cost by roughly how much?**
About 16 times, since cost grows with the square of the length.

**2. A user skipped four cricket videos in a row during one session and has watched cricket daily for two years. What should the system conclude?**
That they don't want cricket right now. It should reduce cricket for this session and leave the long-term interest largely intact.

**3. Why can earlier positions' keys and values be cached when a new action arrives?**
With a causal mask, a position only attends to itself and earlier positions, so a new action can't change the representations already computed for older ones.
