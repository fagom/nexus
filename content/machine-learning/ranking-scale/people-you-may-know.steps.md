## 1
### "How does it know?"

Nisha joins a professional networking app on a Monday, adds their college and their current employer and connects with two colleagues. On Tuesday morning the app shows a row of faces:

> **People you may know**
>
> Rohit Menon · *12 mutual connections*
>
> Ananya Das · *You both went to NIT Calicut*
>
> Sanjay Iyer · *Works at your company*

Rohit was their hostel neighbour for four years. **They tap Connect before they have finished feeling impressed.** At many social and professional networks, this one row of faces has been responsible for a large share of all connections ever made. This lesson designs it.

### A graph problem

Start with the data, because its shape decides almost everything. **The network is a graph: people are nodes and connections are edges.**

```
        Nisha ●────────● Arjun
              │ ╲       │
              │  ╲      │
              │   ╲     │
        Meera ●────● Priya
              │         │
              │         │
              ●─────────●
             Rohit     Karan
```

Nisha is connected to Arjun, Meera and Priya. They are not connected to Rohit or Karan. **The product question, "who should Nisha know?", is in graph terms: which edges are missing that probably ought to exist?** The academic name for it is *link prediction.*

You can already see an answer in the picture. **Rohit is connected to Meera, who is connected to Nisha. Karan is connected to Priya, who is connected to Nisha.** People two steps away are the natural place to look, and step 2 starts there.

### The scale

The picture above has six nodes. Now the real one:

```
users                         1,000,000,000
average connections                     300
edges                      ~150,000,000,000

people two steps from Nisha
  300 friends × 300 each              ≈ 90,000 candidates

people two steps from EVERYONE
  1 billion × 90,000       ≈ 90,000,000,000,000 pairs
                             90 trillion
```

**Ninety trillion candidate pairs.** You can't compute that naively, you can't compute it per request and a few accounts with millions of connections make it far worse. Most of the engineering in the lesson is a response to these numbers.

### The other half of the problem

Now a second Tuesday morning, for someone else. **Lakshmi sees a psychiatrist in Kochi.** They have never searched for the doctor, never messaged them on the app and told nobody. But the app imported their phone contacts, and several of the doctor's other patients did too.

> **People you may know**
>
> Sara Joseph · *4 mutual connections*

Sara Joseph is another patient, whom Lakshmi has seen twice in the waiting room. **The app has just told both of them something neither chose to reveal.**

This is not hypothetical as a category. Real products have suggested patients of the same therapist to one another, introduced sex workers to their clients under their legal names and surfaced people to those they had fled from. That is the summary of this first step: **a wrong suggestion can reveal something private.**

So there are two ways to fail, and they are very unequal:

| Failure | Example | Cost |
|---|---|---|
| **A useless suggestion** | Someone Nisha has never heard of | A wasted slot. They scroll past |
| **A harmful suggestion** | Lakshmi's fellow patient. Someone they blocked. An abusive ex | **Serious, sometimes dangerous and impossible to undo** |

A recommender for videos has only the first kind. **This one has both, and the second shapes the architecture**: it is why filtering happens at read time in step 5, and why some data is never used at all in step 7.

### Clarify

In the interview, the questions to ask:

```
"Symmetric connections or follows?"   symmetric: both must agree
"Scale?"                              1B users, 150B edges
"Where is it shown?"                  a row of ~20 on the home screen
"Latency?"                            p99 under 150 ms
"How fresh?"                          react to a new connection
                                      within seconds
"What data may we use?"               ◀── ask this. out loud
"What is success?"                    connections that lead to
                                      real interaction
```

The sixth question is the one that distinguishes a senior answer. **The last one matters too.** If success is *requests sent*, you will build a machine for making people pester strangers. Step 8 returns to it.

### The shape of the system

There are 90 trillion pairs and 150 ms, so the design has the only shape it can have: **do the heavy work ahead of time, in stages, and make serving a lookup.**

```
        connection graph
               │
   ② ③  find candidates             offline: 1B users → ~1,000 each
               │
   ④     rank them                  offline: keep the best ~200
               │
   ⑤     store per user             a key-value store
               │
   ⑤     filter and serve           online, ~20 ms
               │
         Nisha's row of faces
               │
   ⑥  keep it fresh    ⑦  keep it safe    ⑧  find out if it works
```

### The data model

It helps to write down the three tables, since everything refers to them:

```sql
CREATE TABLE connections (
  user_id    bigint,
  other_id   bigint,
  created_at timestamptz,
  PRIMARY KEY (user_id, other_id)      -- stored in both directions
);

CREATE TABLE blocks (
  blocker  bigint,
  blocked  bigint,
  PRIMARY KEY (blocker, blocked)
);

CREATE TABLE dismissals (              -- "don't show me this person"
  user_id    bigint,
  other_id   bigint,
  created_at timestamptz,
  PRIMARY KEY (user_id, other_id)
);
```

In production the first is a sharded graph store. **The other two look minor and are among the most important data in the system.**

### Reading the diagram

Two boxes: a **connection graph** and a **user**, with nothing between them. **Before reading on, take the six-person picture from this step and produce Nisha's suggestions by hand. Put them in an order and write down why.** You will have invented the algorithm from step 2. Then imagine that Karan is someone Nisha blocked last year, and decide where in your procedure that fact must be checked.

### What an interviewer will push on

*"Design People You May Know."* It's link prediction on a graph with a billion nodes. I'd generate candidates offline from friends-of-friends with caps for hubs, add graph embeddings, rank by probability of a connection that leads to interaction, precompute per user and filter blocks and dismissals at read time, with a stream for freshness. I'd raise privacy early, since suggestions can reveal sensitive relationships.

> **New words**
> - **Graph:** a structure of nodes joined by edges. Here, people joined by connections.
> - **Link prediction:** estimating which edges that don't yet exist in a graph are likely to.
> - **Candidate pair:** two users who might be suggested to each other.

### Check yourself

**1. If each of 500 million users has 200 connections, roughly how many two-hop candidates does one user have, ignoring overlap?**
200 × 200 = 40,000.

**2. Why is a bad suggestion here potentially worse than a bad video recommendation?**
It is about real people. It can reveal a private relationship or put someone in contact with a person they blocked or fled from, and that can't be undone.

## 2
### Who do you both know?

You are at a wedding in Thrissur and are introduced to a stranger. Within a minute you are doing what everybody does. *Where did you study? Do you know Jacob? Jacob from the bank? No, Jacob with the Jawa.* **By the third name you both know, you are fairly sure you should already know each other.**

That instinct, counting shared acquaintances, is the foundation of this product and it remains a very strong signal. It's the summary of the step: **friends of friends, and count the mutuals.**

### By hand

Take Nisha and their three connections, and write out who **those** people know:

```
Nisha's connections     their connections
───────────────────     ─────────────────────────
Arjun                   Rohit, Karan, Divya
Meera                   Rohit, Divya
Priya                   Rohit, Karan, Farah
```

Now count how often each new name appears:

```
Rohit    ███  3    via Arjun, Meera, Priya
Karan    ██   2    via Arjun, Priya
Divya    ██   2    via Arjun, Meera
Farah    █    1    via Priya
```

**Rohit is the first suggestion, with three mutual connections.** That is the whole algorithm, and in code it is a few lines:

```python
from collections import Counter

def friends_of_friends(user: int, graph) -> Counter:
    direct = set(graph.neighbours(user))
    counts: Counter = Counter()
    for friend in direct:
        for candidate in graph.neighbours(friend):
            if candidate != user and candidate not in direct:
                counts[candidate] += 1
    return counts

friends_of_friends(nisha, g).most_common(20)
```

It also comes with its own explanation. **"3 mutual connections" is both the reason for the suggestion and the text under the face.**

### Not all mutuals are equal

Now the refinement, which is the second half of the summary: **weight rare ones more.**

Compare two situations. Nisha and Karan both know **Priya, who has 40 connections** and runs a small pottery class. Nisha and Divya both know **Arjun, who is a recruiter with 28,000 connections.**

Which shared acquaintance tells you more? **Obviously Priya.** Two people who both know someone with 40 connections quite possibly sit at the same potter's wheel on Saturdays. Two people who both know a recruiter with 28,000 connections share a fact with about 400 million other pairs.

So a mutual connection should count for less the more connections that person has. The standard formula is **Adamic-Adar**, and it is one division:

```python
import math

def adamic_adar(user: int, graph) -> Counter:
    direct = set(graph.neighbours(user))
    scores: Counter = Counter()
    for friend in direct:
        weight = 1 / math.log(1 + graph.degree(friend))
        for candidate in graph.neighbours(friend):
            if candidate != user and candidate not in direct:
                scores[candidate] += weight
    return scores
```

*Each shared connection contributes one divided by the logarithm of how many connections they have.* By hand:

```
mutual via        their degree    contributes
Priya                    40         0.27
Meera                   300         0.18
Arjun                28,000         0.10

Karan  via Priya + Arjun   = 0.37   ◀── now ahead
Divya  via Meera + Arjun   = 0.28
```

On raw counts, Karan and Divya were tied at two. **Weighted, Karan is clearly ahead**, because one of their links runs through the pottery class.

The logarithm is there so that the penalty grows gently. Someone with 3,000 connections is less informative than someone with 300, and not ten times less.

### At scale, it is a join

On a billion users this doesn't run as a loop in Python. **It is a self-join of the edge table**, in a batch engine such as Spark:

```sql
WITH weighted AS (
  SELECT user_id AS middle, 1 / ln(1 + count(*)) AS w
  FROM   connections
  GROUP  BY user_id
)
SELECT   a.user_id           AS person,
         b.other_id          AS candidate,
         count(*)            AS mutuals,
         sum(m.w)            AS score
FROM     connections a
JOIN     connections b  ON b.user_id = a.other_id
JOIN     weighted    m  ON m.middle  = a.other_id
WHERE    a.user_id <> b.other_id
GROUP BY a.user_id, b.other_id;
```

Read it as: *for every edge from a person to a middle, take every edge from that middle to a candidate, and add up.* Then remove pairs who are already connected, with an anti-join, and keep each person's top thousand:

```sql
QUALIFY row_number() OVER (
  PARTITION BY person ORDER BY score DESC) <= 1000
```

It runs as a scheduled job, typically daily. **Its output, about a thousand candidates per person, is the input to the ranker in step 4.**

(This query has a problem that will set the cluster on fire. If you can see what it is from the `JOIN`, you have anticipated step 3.)

### Why not go three hops?

A natural question. If two hops is good, **why not friends of friends of friends?**

```
1 hop      300 people
2 hops     ~90,000
3 hops     ~27,000,000        per person
```

At three hops, **every person's candidate set is a noticeable fraction of everyone they could conceivably meet**, and the evidence for any one of them is extremely thin. Two hops is where signal and cost balance. Longer-range structure is captured more cheaply by the embeddings in step 4.

### And for Nisha on Monday?

One gap to note. **On the day they signed up, Nisha had zero connections, and friends-of-friends returns nothing at all.** New users need other sources: same college and graduation year, same employer, same city. That is where *"You both went to NIT Calicut"* came from, and once they accept two suggestions the graph takes over.

```python
def candidates(user):
    out = dict(adamic_adar(user.id, g).most_common(1000))
    if len(out) < 200:
        out |= by_school(user, k=200) | by_employer(user, k=200)
    return out
```

### Reading the diagram

A box has appeared in the middle: **friends-of-friends**, fed by the connection graph. **Put Nisha's three connections into it and write out what it emits, with scores.** Then imagine one of the three is a celebrity with four million connections, and estimate how long the box takes to process Nisha alone.

### What an interviewer will push on

*"How do you generate candidates for friend suggestions?"* Two-hop neighbours, scored by shared connections weighted inversely by the mutual's degree, as in Adamic-Adar, since a shared acquaintance with few connections is much stronger evidence than a shared celebrity. At scale it's a batch self-join on the edge table, keeping the top thousand per user. New users are covered by school, employer and location sources.

> **New words**
> - **Degree:** the number of connections a node has.
> - **Mutual connection:** a person connected to both members of a pair.
> - **Adamic-Adar:** a link prediction score that sums, over shared neighbours, the inverse logarithm of each neighbour's degree.

### Check yourself

**1. A and B share two mutual connections, each with 20 connections. A and C share three, each with 50,000. Which pair scores higher under Adamic-Adar?**
B: 2 / ln(21) ≈ 0.66, against 3 / ln(50,001) ≈ 0.28.

**2. Why does friends-of-friends fail for a user who joined today?**
They have no connections yet, so there is no first hop. Other sources, such as school or employer, are needed until they do.

## 3
### The job that didn't finish

The nightly friends-of-friends job from step 2 worked beautifully in testing, on a sample of the graph. **Run on the full graph, it reached 99% complete in 50 minutes and then sat at 99% for eleven hours, until it ran out of disk and died.**

Latha, the engineer on call, opens the task view. **9,999 workers finished long ago. One worker is still going.** It is processing a single row of the join, and that row is the official account of a film star with **one million connections.**

### Count the pairs

Look again at what the join does. For each person in the middle, **it pairs up everybody connected to them**, because each two of them have this person as a mutual:

```
middle person has d connections
pairs generated through them  =  d × d

Priya, pottery teacher      d =        40   →               1,600 pairs
Meera                       d =       300   →              90,000
a busy recruiter            d =    28,000   →         784,000,000
a film star                 d = 1,000,000   →   1,000,000,000,000
                                                        one trillion
```

That is the summary of the step: **one account with a million edges makes a trillion pairs.** The cost doesn't grow with the number of connections. **It grows with the square.**

And because a distributed join sends all rows with the same key to the same worker, that trillion lands on **one machine.** The other 9,999 sit idle. This is called **data skew**, and it is the classic way large batch jobs fail.

### It's also worthless

Here is the pleasant part. Before asking how to compute those trillion pairs efficiently, ask what they are worth.

**Two people who both follow a film star's official account have nothing in common.** The pair is noise. And Adamic-Adar already agrees: it would give each of those pairs a weight of `1 / log(1,000,001)`, about 0.07, the lowest of any.

So the most expensive part of the computation is also the least useful part. **We can throw most of it away and lose nothing.** That doesn't happen often in engineering, and it should be enjoyed when it does.

### Fix 1: skip the hubs

The bluntest fix works very well. **Don't use anyone with more than some number of connections as a middle:**

```sql
WITH middles AS (
  SELECT user_id AS middle, 1 / ln(1 + count(*)) AS w
  FROM   connections
  GROUP  BY user_id
  HAVING count(*) <= 5000            -- ◀── hubs contribute nothing
)
```

One line. The film star is no longer a reason for any two people to meet. **They can still be suggested to people**, as a candidate. They just can't be the bridge.

### Fix 2: sample the merely large

A cut-off is harsh on the middle of the range. The recruiter with 4,900 connections stays and generates 24 million pairs, and one with 5,100 vanishes. **A smoother rule is to sample: from any middle, use at most a fixed number of their connections.**

```python
MAX_FANOUT = 500

def expand(middle: int, neighbours: list[int], seed: int):
    if len(neighbours) > MAX_FANOUT:
        rng = random.Random(seed ^ middle)
        neighbours = rng.sample(neighbours, MAX_FANOUT)
    return neighbours
```

Now **no single middle can generate more than 250,000 pairs**, whoever they are. The worst case is bounded, which is what makes a job's running time predictable.

Two refinements that are worth a sentence each. **The sample is seeded**, so a retry of a failed task produces the same output. And it can be **biased towards recent or active connections**, which are more likely to be real relationships than someone added in 2011.

### Fix 3: cap the output as well

The third is applied at the other end. **Each person needs about a thousand candidates, so don't materialise 90,000 for them and then sort.** Keep a running top-k while aggregating:

```python
def top_candidates(person: int, graph, k=1000) -> list[tuple[int, float]]:
    scores: dict[int, float] = defaultdict(float)
    for m in graph.neighbours(person):
        d = graph.degree(m)
        if d > 5000:
            continue
        w = 1 / math.log(1 + d)
        for c in expand(m, graph.neighbours(m), seed=person):
            scores[c] += w
    direct = set(graph.neighbours(person)) | {person}
    items = ((c, s) for c, s in scores.items() if c not in direct)
    return heapq.nlargest(k, items, key=lambda t: t[1])
```

This is the person-at-a-time view of the same computation, and it parallelises cleanly: **each person is independent.**

### Before and after

```
nightly job, full graph                before          after

pairs generated                    ~4 × 10¹⁴        ~3 × 10¹³
largest single task                   1 × 10¹²        2.5 × 10⁵ per middle
slowest worker                      did not finish       38 min
wall clock                          did not finish     2 h 10 min
cluster cost per night                    —            ₹1.8 lakh
acceptance rate of suggestions       (baseline)         +0.4%
```

Look at the last line. **Acceptance went up slightly**, because the discarded pairs were disproportionately bad suggestions.

### Then stop recomputing everything

One more saving. **Most of the graph doesn't change between Monday and Tuesday.** A person's candidates can only change if they, or one of their connections, gained or lost an edge. So the daily job processes the people touched by yesterday's changes, and a full rebuild runs weekly to catch anything missed:

```
full recompute     1 billion people          weekly
incremental        ~120 million touched      daily     ≈ 1/8 the cost
```

### The general lesson

It is worth lifting this out of the example, because interviewers ask it in many disguises. **Real-world graphs are power-law: a few nodes have enormous degree.** Any operation whose cost depends on degree, a join, a fan-out on write, a traversal, will be dominated by those few nodes. The same three tools come up every time: **exclude them, sample them or handle them on a separate path.**

It is the same shape as the celebrity problem in a news feed, a hot key in a cache and a viral post in a counter.

### Reading the diagram

The boxes haven't changed, which is the point: **the design was right and the naive implementation of one box was not.** Point at the friends-of-friends box and say what its cost is proportional to. Then add a film star to the connection graph, say what happens to that cost without the caps and with them.

### What an interviewer will push on

*"Your friends-of-friends job never finishes. Why?"* Skew. The work through a middle node is quadratic in its degree, so an account with a million connections generates a trillion pairs on one worker. Those pairs are also nearly worthless. I'd exclude very high-degree nodes as intermediaries, cap or sample fan-out for large ones, keep a top-k per user while aggregating and recompute incrementally.

> **New words**
> - **Hub:** a node with an exceptionally large number of connections.
> - **Data skew:** uneven distribution of work across keys, causing a few workers to receive most of it.
> - **Fan-out cap:** a limit on how many connections of a node are used in one operation.

### Check yourself

**1. A middle node has 20,000 connections. How many pairs does it generate, and how many with a fan-out cap of 500?**
400 million without the cap and 250,000 with it, about 1,600 times fewer.

**2. Why does excluding celebrity accounts as intermediaries not hurt suggestion quality?**
Sharing a connection to a celebrity is almost no evidence that two people know each other, so the pairs it generates were poor suggestions.

## 4
### A thousand candidates, twenty slots

The batch job has produced a thousand plausible people for Nisha. **The home screen shows twenty faces, and realistically they will look at five.** Which five?

Sorting by mutual count is a decent start, and here is where it goes wrong:

```
Nisha's top candidates by mutual connections

1. Vikram   14 mutuals   their manager's manager's manager. a VP
2. Deepa    11 mutuals   an ex-colleague they had a bad falling out with
3. Rohit     9 mutuals   their hostel neighbour for four years  ◀──
4. Sunil     8 mutuals   works in a different office, never met
```

**Nisha will not send a request to the VP, and if they did it would sit unanswered.** Rohit will accept within the hour. Mutual count measures how likely two people are to have heard of each other. **That isn't the question.**

### The right question

The summary of the step: **will they accept?** And if you think about it, there are two decisions in series, made by two different people:

```
P(a connection forms)  =  P(Nisha sends a request | shown)
                        × P(the other person accepts | requested)

Vikram    0.04  ×  0.10   =  0.004
Rohit     0.61  ×  0.93   =  0.567
```

This is what makes the problem different from recommending a video, where only one side has to agree. **A good suggestion here has to be good for both people.** And it protects someone too: a ranker that only maximised requests sent would direct thousands of them at senior and well-known people, who would experience it as spam.

### What predicts it

The second half of the summary lists three families of evidence. Each answers a different question about the pair:

**Mutuals**: how embedded are they in the same circle?

```
mutual_count             9
adamic_adar              1.84
mutuals_who_know_each_   0.71    ◀── do the mutuals form one tight group?
  other
```

The third one is subtle and strong. **Nine mutuals who all know one another suggest a single shared context, a hostel or a team.** Nine unrelated mutuals suggest coincidence.

**Shared attributes**: did their lives overlap?

```
same_college             true
college_years_overlap    4
same_employer_at_same_   false
  time
same_city                true
```

Note *at same time.* **Having worked at Infosys means nothing. Having worked at Infosys Mysuru in the same two years means a lot.**

**Graph embeddings**: do they sit in the same region of the network? This one needs explaining.

### Graph embeddings

Two people can obviously belong together **with no mutual connections at all.** Imagine two NIT Calicut students from the same batch, neither of whom has connected to many people yet. Friends-of-friends sees nothing between them.

The idea is to give every person a vector, **learned so that people who are close in the graph get close vectors.** One classic recipe is delightfully indirect: take random walks through the graph, treat each walk as a sentence and each person as a word and train the same model that learns word embeddings.

```
random walks                          

Nisha → Arjun → Rohit → Ananya → Meera
Rohit → Ananya → Karan → Arjun → Nisha
Vikram → Sunil → Farah → ...

people who keep appearing in the same "sentences"
get similar vectors
```

```python
def walks(graph, per_node=10, length=20):
    for start in graph.nodes():
        for _ in range(per_node):
            walk = [start]
            for _ in range(length - 1):
                nbrs = graph.neighbours(walk[-1])
                if not nbrs:
                    break
                walk.append(random.choice(nbrs))
            yield [str(n) for n in walk]

model = Word2Vec(walks(g), vector_size=128, window=5, sg=1)
```

This is **node2vec or DeepWalk.** At a billion nodes, companies use distributed systems such as PyTorch-BigGraph, or graph neural networks such as PinSage, and the idea is the same. The similarity of two people's vectors becomes a feature for the ranker, **and a nearest-neighbour search over the vectors is another source of candidates.**

### The ranker

With features in hand, the model itself is unexciting, which is good. **Gradient-boosted trees, trained on historical suggestions and what became of them.**

```python
import lightgbm as lgb

# one row per suggestion that was actually shown
X = features(shown)
y = shown.accepted & shown.interacted_within_30d

ranker = lgb.LGBMClassifier(n_estimators=500, learning_rate=0.05)
ranker.fit(X, y)
```

Look at the label. **It isn't "a request was sent". It is "a request was accepted and the two people interacted afterwards."** Step 8 explains why that choice matters so much.

Two rules for building `X`. **Features must be as they were when the suggestion was shown**: if `mutual_count` is computed today, then for every accepted pair it includes connections made *because* they connected, and the model learns from the future. And shown position should be logged, since the first face gets tapped more whoever it is.

### On Nisha's list

```
after ranking                       p(good connection)

1. Rohit     9 mutuals, same hostel years     0.57
2. Ananya    2 mutuals, same batch,
             embedding similarity 0.91        0.41
3. Sanjay    6 mutuals, same team now         0.38
...
19. Sunil    8 mutuals, never overlapped      0.05
34. Vikram   14 mutuals, VP                   0.004
```

**Ananya, with two mutuals, is second.** A count would never have found them.

### The pipeline so far

```
connection graph
      │
      ├──▶ friends-of-friends     ~1,000 candidates   ┐
      │                                                ├─ union
      └──▶ graph embeddings       ~200 nearest        ┘
                                        │
                                     ranker
                                        │
                             best 200, with scores
                                        │
                              candidates per user        key: user_id
```

All of it offline. **The output is a list of 200 ids per person, written to a key-value store**, ready for step 5.

### Reading the diagram

The change line says **candidate and ranking pipeline**, and three boxes have appeared: **graph embeddings**, a **ranker** and **candidates per user.** **Follow Ananya from left to right and name the box that found them.** Then follow Vikram, who was found easily, and name the box that sank them.

### What an interviewer will push on

*"How do you rank friend suggestions?"* By the probability that a good connection forms, which needs both sides: the viewer sends and the other person accepts. Features are mutual-connection structure, time-aligned shared attributes like school and employer and graph embedding similarity. I'd train trees on shown suggestions, labelled by acceptance followed by interaction, with features computed as of the time of showing.

> **New words**
> - **Graph embedding:** a vector for each node, learned so that nodes close in the graph have similar vectors.
> - **Random walk:** a path through a graph formed by repeatedly moving to a random neighbour.
> - **Acceptance rate:** the share of connection requests that the recipient accepts.

### Check yourself

**1. P(send) is 0.3 and P(accept) is 0.2 for candidate A. They are 0.15 and 0.9 for candidate B. Which should rank higher?**
B: 0.135 against 0.06.

**2. Why can graph embeddings suggest two people with no mutual connections?**
They capture proximity over longer paths. Two people embedded in the same region of the graph get similar vectors even if no single person is connected to both.

## 5
### 40 milliseconds on a Tuesday

Nisha opens the app. The home screen asks for their suggestions. **All the thinking has already been done: last night's job left 200 ranked ids under their user id.** So serving should be trivial:

```python
async def suggestions(user_id: int) -> list[int]:
    return await store.get(f"pymk:{user_id}")[:20]
```

One lookup, a millisecond. **This function is dangerous, and the reason is the word "last night".**

### What happened since last night

Last night's job ran at 2 am. It is now 9:40 am. Here are three things that happened in between:

```
07:55   Nisha accepted Rohit's request.    they are now connected
08:20   Nisha tapped ✕ on Sunil.           "don't show me this person"
09:12   Nisha blocked Deepa.               the colleague from the falling out
```

And here is what the three-line function shows them at 9:40:

> **People you may know:** Rohit. Sunil. **Deepa.**

Rohit is embarrassing. Sunil is annoying. **Deepa is the callout on this step: a suggested blocked user is a serious failure.** Twenty-eight minutes after Nisha took a deliberate action to get someone out of their life, the app has put that person's face on their home screen and invited them to connect.

Now imagine that the blocked person is a stalker. **This is the failure that ends up in a newspaper, and it deserves to.**

### So filter at read time

The summary of the step: **precomputed, filtered at read.** The ranking can be hours old. **The exclusions must be current to the second**, so they are checked on every request, against live data:

```python
async def suggestions(viewer: int, n: int = 20) -> list[int]:
    ranked = await store.get(f"pymk:{viewer}")           # ~200 ids, hours old

    connected, blocked, blocked_by, dismissed, pending = await asyncio.gather(
        graph.connections(viewer),
        blocks.by(viewer),
        blocks.against(viewer),          # ◀── people who blocked THEM
        dismissals.by(viewer),
        requests.pending_with(viewer),
    )
    exclude = connected | blocked | blocked_by | dismissed | pending | {viewer}

    live = [c for c in ranked if c not in exclude]
    live = await accounts.only_discoverable(live)         # deleted, deactivated, opted out
    return live[:n]
```

### Read the exclusions slowly

Each set on that list exists because of a specific way to hurt or annoy someone:

| Excluded | If you forget it |
|---|---|
| Already connected | Nisha is told they may know their new friend |
| **Blocked by the viewer** | **Nisha is shown the person they blocked** |
| **Blocked the viewer** | **Nisha is shown to, and shown, someone who wants nothing to do with them.** It can also reveal that they were blocked |
| Dismissed | They said no. Asking again every day is nagging |
| Request pending, either way | Already in progress |
| Deactivated or deceased | **A face that causes real pain** |
| Opted out of discovery | They asked not to appear. It is their choice to make |

The third row is the one people miss. **Blocking must work in both directions.** And the sixth is worth pausing on: memorialised accounts of people who have died have been surfaced as suggestions by real products, to their families.

### Why 200 for 20 slots?

Now one number from step 4 makes sense. **The store holds ten times as many candidates as the screen shows, so that filtering can remove plenty and still leave a full row.** A heavy user might have dismissed sixty people.

### And if a check fails?

Here is a good interview question. **The blocks service times out. Do you show the suggestions?**

For most features, degrading gracefully means showing slightly stale content. **Not this one.** If we can't verify that nobody in the list is blocked, the list isn't safe to show, **so the row doesn't render:**

```python
async def safe_suggestions(viewer: int) -> list[int]:
    try:
        async with asyncio.timeout(0.12):
            return await suggestions(viewer)
    except Exception:
        metrics.increment("pymk.suppressed")
        return []                     # fail CLOSED: hide the module
```

Nisha sees a home screen without a suggestions row, and won't notice. **This is fail closed, chosen deliberately, because the cost of the two errors is so unequal.** Being able to say *which way this should fail and why* is worth more than any detail of the ranker.

### Making it fast

Five lookups per request sounds heavy. **In parallel, against key-value stores, it is one round trip of a few milliseconds:**

```
fetch ranked ids               2 ms
exclusion lookups, parallel    6 ms
discoverability check          4 ms
hydrate 20 names and photos   18 ms
                             ──────
p50                          ~30 ms
p99                          ~90 ms     budget: 150 ms  ✓
```

At 60,000 requests a second at peak, this is comfortable.

### The API

The endpoint returns ids, display data and **the reason**, plus a way to say no:

```http
GET /v1/suggestions/people?limit=20

200
{ "items": [
    { "id": 88120, "name": "Rohit Menon", "photo": "...",
      "reason": "9 mutual connections" },
    { "id": 77004, "name": "Ananya Das", "photo": "...",
      "reason": "You both went to NIT Calicut" } ] }

POST /v1/suggestions/people/88120/dismiss
204
```

`reason` is chosen with care, and step 7 has a lot to say about it. **And `dismiss` must take effect on the very next request**, which it does, because dismissals are read live.

### A test that should never be deleted

Because the consequence is so serious, the invariant gets its own tests, run on every change:

```python
@pytest.mark.parametrize("who_blocks", ["viewer", "candidate"])
async def test_never_suggest_across_a_block(who_blocks, store, blocks):
    await store.put(viewer, [other])
    a, b = (viewer, other) if who_blocks == "viewer" else (other, viewer)
    await blocks.add(a, b)

    assert other not in await suggestions(viewer)

async def test_hide_row_if_block_check_fails(store, broken_blocks):
    await store.put(viewer, [other])
    assert await safe_suggestions(viewer) == []
```

### Reading the diagram

Two boxes have appeared on the right: **candidates per user** feeding a **suggestion API**, which feeds the user. **Put Deepa in the stored list, have Nisha block them at 9:12 and trace the 9:40 request. Name the box that saves it.** Then ask what would happen if that box's logic had been placed in the nightly job instead.

### What an interviewer will push on

*"Suggestions are precomputed nightly. What has to happen at request time?"* Exclusions against live data: existing connections, blocks in both directions, dismissals, pending requests and accounts that are deactivated or opted out. I'd store several times more candidates than slots so filtering doesn't empty the row, and fail closed: if the block check is unavailable, hide the module.

> **New words**
> - **Read-time filtering:** applying rules when a result is served, against current data, instead of when it was computed.
> - **Fail closed:** refusing to show or do something when a required check cannot run.
> - **Hydration:** fetching display data, such as names and photos, for a list of ids.

### Check yourself

**1. Why not apply the block filter in the nightly job that computes suggestions?**
A block created after the job ran would not take effect until the next run, so a blocked person could be suggested for hours. It must be checked against live data on each request.

**2. The dismissals service is down and the blocks service is up. Should suggestions render?**
A case can be made either way, but showing people the user explicitly asked not to see is a real failure, so hiding the row is the safer default. A blocks failure should always hide it.

## 6
### The first hour at a new job

It is Arvind's first day at a logistics company in Chennai. At 10:15 they connect with their new team lead, Farida. **This single edge has changed their world**: Farida knows forty people Arvind will be working with by Friday.

At 10:16, Arvind looks at their suggestions. **They are the same as yesterday**: classmates from Coimbatore and someone from a previous job. Farida's forty colleagues will appear when the batch job next runs, at 2 am, **sixteen hours after the moment Arvind was most interested in finding them.**

That is the gap this step closes. The summary: **a stream adds candidates within seconds.**

### When suggestions are most valuable

It's worth noticing *why* this matters so much here. **People add connections in bursts.** The first days of a job, a conference, the first week of college, the hour after joining the app. A large share of all acceptances happen in sessions where the person has just made another connection.

So the moment after a new edge appears is both **the moment the right answer changes most** and **the moment the person is most likely to act on it.** A nightly pipeline misses it completely.

### What changes when one edge appears

Think about what a new edge between Arvind and Farida implies, precisely. **It creates new two-hop paths, in exactly two directions:**

```
before                  after: Arvind ── Farida

Arvind    Farida        Arvind ────────── Farida
  │       ╱ │ ╲           │               ╱ │ ╲
  A      X  Y  Z          A              X  Y  Z

new candidates for ARVIND:   X, Y, Z       Farida's connections
new candidates for FARIDA:   A             Arvind's connections
```

And that is all. **There is no need to recompute anything globally.** The work is: fetch Farida's connections and offer them to Arvind, fetch Arvind's and offer them to Farida.

### The stream job

Connection events are already published to a log. A consumer reads them and does that small piece of work:

```python
async def on_connected(e: Connected):
    await asyncio.gather(
        offer(to=e.a, via=e.b),
        offer(to=e.b, via=e.a),
    )

async def offer(to: int, via: int):
    degree = await graph.degree(via)
    if degree > 5000:
        return                                   # hubs aren't bridges. step 3

    neighbours = await graph.sample_neighbours(via, limit=300)
    scored = await light_ranker.score(to, neighbours, via=via)
    top = sorted(scored, key=lambda x: -x.score)[:50]

    key = f"pymk:fresh:{to}"
    pipe = redis.pipeline()
    pipe.zadd(key, {str(c.id): c.score for c in top})
    pipe.zremrangebyrank(key, 0, -201)           # keep the best 200
    pipe.expire(key, 2 * 86_400)
    await pipe.execute()
```

Every idea in there has appeared before: the hub rule from step 3, a cap on fan-out and a bounded list. **The work per event is fixed, at most a few hundred candidates**, however the graph is shaped.

A **light ranker** scores them, since this is online: a small model on features that are cheap to get, such as mutual count, shared employer and recency. The full ranker will have its say tonight.

### Two lists, merged at read time

The fresh candidates go into their **own key**, separate from the nightly output. The serving path from step 5 gains one line:

```python
async def suggestions(viewer: int, n: int = 20) -> list[int]:
    nightly, fresh = await asyncio.gather(
        store.get(f"pymk:{viewer}"),
        redis.zrevrange(f"pymk:fresh:{viewer}", 0, 99),
    )
    ranked = blend(nightly, fresh, fresh_slots=8)
    return (await apply_exclusions(viewer, ranked))[:n]
```

```python
def blend(nightly: list[int], fresh: list[int], fresh_slots: int) -> list[int]:
    head = fresh[:fresh_slots]
    seen = set(head)
    return head + [c for c in nightly if c not in seen]
```

This is the same shape as many large systems: **a slow, thorough layer and a fast, approximate layer, combined when read.** If the stream job is down, the nightly list still works. When the nightly job runs, it produces properly ranked versions and the fresh key simply expires.

**The exclusions are applied after the blend**, so everything from step 5 holds for fresh candidates too.

### Arvind's morning, again

```
10:15:02   Arvind connects with Farida
10:15:02   event published
10:15:03   stream job: 41 candidates offered to Arvind, 12 to Farida
10:15:03   written to pymk:fresh:{arvind}
10:16:10   Arvind opens the app
             1. Senthil · works with you at …
             2. Meenakshi · 1 mutual connection
             3. Prakash · works with you at …
10:16–10:31  Arvind sends 9 requests
```

And each acceptance is another event, which offers them more. **By lunch they know their floor.**

### Unfriending and blocking

The mirror events need a thought. **If Arvind removes Farida, the candidates that came through Farida are now less justified.** They don't need urgent cleanup, since the nightly job will correct the scores.

**A block is different, and needs nothing from the stream at all**, because blocks are enforced at read time. That is a nice consequence of step 5: the safety property doesn't depend on any pipeline being fast or even running.

### Sizing

```
new connections a day             ~400 million
per second, average               ~4,600
peak                              ~15,000

work per event: 2 × (300 neighbours, 1 batched scoring call)
                                  ≈ 9 million light scores a second at peak
fresh store: ~150M active users × 200 entries × 16 B  ≈ 480 GB
```

A moderately sized Kafka consumer group and a Redis cluster.

### Don't recompute for people who aren't here

One easy saving. **If Farida hasn't opened the app in eight months, computing fresh suggestions for them within one second is wasted work.** Check a recent-activity flag first and skip inactive users. That typically removes a large share of the load.

### Reading the diagram

A new box, **new connections**, has an arrow into candidates per user labelled **fresh.** **Time the two routes by which Senthil can reach Arvind's screen: through friends-of-friends and the ranker, and through this new arrow.** Then stop the new box for a day and say what Arvind loses, and what they don't.

### What an interviewer will push on

*"A user just connected with a new colleague. How quickly can suggestions reflect that?"* Within seconds. A consumer of connection events computes the delta, offering each side a capped sample of the other's connections scored by a light ranker, and writes them to a per-user fresh list that is blended with the nightly precomputed list at read time. Exclusions still run at read time, and the nightly job remains the source of fully ranked results.

> **New words**
> - **Incremental update:** computing only the change in results caused by a new event.
> - **Lambda architecture:** combining a slow batch layer and a fast streaming layer whose outputs are merged when read.
> - **Light ranker:** a cheap model used where a full ranking model would be too slow.

### Check yourself

**1. A and B have just connected. Whose candidate lists need new entries, and from where?**
A gets candidates from B's connections and B gets candidates from A's. Nothing global needs recomputing.

**2. Why write fresh candidates to a separate key instead of into the nightly list?**
The two writers don't interfere, the fresh list can expire on its own and a failure of the stream job leaves the nightly results intact.

## 7
### Four suggestions

Here are four suggestions that a system built from steps 1 to 6 could produce, each by working exactly as designed. Read them as the person receiving them.

> **To Lakshmi:** Sara Joseph. *You both have Dr Thomas Kurian in your contacts.*
>
> **To Sameer,** who is closeted and has a second, anonymous account: **your colleague Rajesh.** *You may know each other.*
>
> **To a man** who was served a restraining order last year: **a woman, under her new name, in a new city.** *2 mutual connections.*
>
> **To a domestic worker's employer:** **their cook's son.** *Frequently in the same location.*

The first reveals that Lakshmi sees a psychiatrist. The second may out Sameer. **The third could get someone killed.** The fourth tells an employer about an employee's family and movements.

In every case **the inference was correct.** That is what makes this hard, and it is the summary of the step: **some true links must not show.** Improving the model's accuracy makes this problem worse.

### Start with the data you use

The most effective control is upstream of everything: **some signals are never allowed into the system at all.** If a feature doesn't exist, no bug and no clever model can leak it.

| Signal | How predictive | Use it? | Why |
|---|---|---|---|
| Mutual connections | Very | **Yes** | Both sides chose those connections |
| School or employer they display | High | **Yes** | They put it on their profile |
| Uploaded phone contacts | Very | **With consent, and carefully** | A contact may be a doctor, a lawyer or an abuser |
| Profile views and searches | Very | **No** | People look at others precisely because it is private |
| Messages | Very | **No** | Never |
| Location co-occurrence | High | **No** | Clinics, shelters, places of worship, someone's home |
| Device or IP sharing | High | **No** | Links a person's separate identities |
| Inferred traits: religion, caste, health, sexuality | — | **Never** | Including through proxies |

Look at how often the answer is *no* in rows marked highly predictive. **This system is deliberately less accurate than it could be, and you should be willing to say that sentence in an interview.**

The last row's *including through proxies* matters. A feature like *both follow these seven pages* can quietly become a sexuality detector. Sensitive categories are excluded from feature inputs, and the model is audited for performance that tracks them.

### Enforce it in code

A policy document doesn't stop an engineer from joining a table at 11 pm. **So features declare their sources, and the pipeline refuses anything that isn't allowed:**

```python
ALLOWED_SOURCES = {
    "connections", "displayed_school", "displayed_employer",
    "displayed_city", "contacts_consented",
}

def register(feature: FeatureDef) -> None:
    banned = set(feature.sources) - ALLOWED_SOURCES
    if banned:
        raise PrivacyViolation(
            f"{feature.name} reads {sorted(banned)}. "
            "PYMK features may only use allowlisted sources. "
            "Adding one needs privacy review.")
```

**An allowlist, and not a blocklist.** A new table is forbidden until somebody has reviewed it.

### Contacts need special care

Uploaded contacts deserve their own paragraph, because they cause a large share of the worst incidents. **A phone contact is evidence that one person has another's number. It is not evidence that the other wants to be found.**

Reasonable rules:

```python
def may_suggest_from_contact(owner: User, found: User) -> bool:
    return (owner.contacts_sync_enabled              # owner opted in
            and found.discoverable_by_phone          # found person opted in
            and owner.id in found.contact_ids)       # AND it is mutual
```

The third line is the strong one. **Only when each has the other saved.** Lakshmi has their psychiatrist's number and the psychiatrist doesn't have Lakshmi in their personal contacts, so nothing flows. And a one-sided contact must never create a suggestion in the other direction, to the person who was saved.

### Give people control

Some risks only the person can know about. **So the settings matter, and they must work:**

- **Don't suggest me to others**, one switch, effective immediately at read time
- **Don't let people find me by phone number or email**
- **Delete my uploaded contacts**, which deletes them and what was derived from them
- **Block**, which works in both directions and also covers other accounts believed to be the same person

That last clause is where the third suggestion at the top of the step is prevented. **A block on one account is of little use if the man makes a new one**, so blocks have to follow strong signals of the same person.

### Explain only with visible facts

The second half of the summary, and it is about a single line of grey text under a face. **The explanation can leak more than the suggestion.**

```
UNSAFE   "Ananya viewed your profile"
         → reveals Ananya's private browsing

UNSAFE   "You both know Farah"
         → Farah's connections list is set to private.
           this line just published part of it

UNSAFE   "Based on your location on Tuesday"
         → no.

SAFE     "You both went to NIT Calicut"
         → it is on both of their public profiles

SAFE     "3 mutual connections"
         → a count, of connections this viewer can already see
```

The rule: **an explanation may state only what the viewer could have found out for themselves by looking.** So reasons come from a fixed set of templates, each with a visibility check:

```python
def reason(viewer: User, cand: User) -> str | None:
    school = viewer.school
    if school and cand.school == school and cand.can_see(viewer, "school"):
        return f"You both went to {school}"

    visible = [m for m in mutuals(viewer, cand)
               if m.connections_visible_to(viewer)]
    if visible:
        return f"{len(visible)} mutual connection" + "s" * (len(visible) > 1)

    return None          # no safe explanation: show the face with none
```

**If there is no safe reason, show no reason.** And never have a language model free-write these.

### Raise it first

The callout on this step is advice about the interview itself: **raise privacy before the interviewer does.**

The reason is practical. **This question is often chosen because of this problem**, and a candidate who spends forty minutes on graph algorithms and mentions blocking when prompted has missed it. In the first five minutes, after clarifying scale, say something like:

> "Before I design candidate generation, one thing that will shape it: a correct suggestion here can out someone or locate a person who has fled. I'd like to restrict which signals we use at all, enforce blocks at read time and fail closed."

It takes fifteen seconds and it reframes the rest of the conversation.

### Reading the diagram

The boxes haven't changed. **Go along every arrow into the candidate and ranking boxes and ask what data is allowed to travel on it. Then draw, outside the diagram, three data sources that would improve the ranker and may not be connected.** For each, write the sentence that would appear in the news if it were.

### What an interviewer will push on

*"What are the privacy risks in People You May Know, and how do you mitigate them?"* A correct inference can reveal a sensitive relationship, link separate identities or expose someone to a person they fled. I'd allowlist the signals that can be used, excluding location, profile views and device sharing, require mutual consent for contact-based suggestions, enforce blocks and opt-outs at read time and only show explanations built from facts the viewer can already see.

> **New words**
> - **Data minimisation:** using only the data that is necessary and appropriate for a purpose.
> - **Proxy variable:** a feature that correlates with a sensitive attribute and can reveal it indirectly.
> - **Allowlist:** an explicit list of what is permitted, with everything else forbidden.

### Check yourself

**1. A data scientist shows that adding "were at the same location three times this month" improves acceptance by 6%. Do you ship it?**
No. Co-location can reveal visits to clinics, shelters or homes and can lead one person to another who doesn't want to be found. The gain doesn't justify that class of harm.

**2. Why can "You both know Farah" be unsafe as an explanation?**
If Farah's connections are private, naming them as a mutual discloses that they are connected to both people, which is information they chose to hide.

## 8
### The most successful launch of the year

A team ships a new ranker. The metric it was built to improve is **connection requests sent**, and it goes up 23%. There is a celebratory message in Slack with a rocket in it.

Three months later, somebody in support pulls some other numbers:

```
                                    before    after
requests sent per user / week         4.1      5.0    ▲ 23%   🚀
share of requests accepted            61%      44%    ▼
requests ignored for 30+ days         21%      43%    ▼▼
"I don't know this person" reports    0.8%     2.6%   ▼▼▼
accounts hitting anti-spam limits    1,900    11,400  ▼▼▼
people who turned off discoverability  —       ▲ 38%
```

The model learned that **the way to get more requests sent is to show people impressive strangers.** Users obligingly fired requests at senior executives and attractive people they had never met. Recipients were buried, reported it and hid themselves. **The metric went up and the product got worse.**

That is the second callout on this last step: **optimise for interaction after connecting, and not for requests sent.**

### Choose the metric down the funnel

Lay out what happens after a face is shown, and look at where you could measure:

```
suggestion shown
      │
request sent                easy to game. rewards pestering
      │
request accepted            better. both sides agreed
      │
they message or interact    ◀── the point of the product
within 30 days
      │
both still active in        closest to the truth, very slow
6 months
```

**The further down, the closer to what you want and the longer you wait for it.** A good compromise is the third: *accepted, and at least one real interaction within 30 days.* That is the training label from step 4 and the primary metric here.

And alongside it, the two guardrails from the summary, **ignored requests and reports**, which measure the harm done to the person on the receiving end, who never asked to be part of your experiment.

```python
primary = accepted_and_interacted_30d / suggestions_shown

guardrails = {
    "ignored_rate":      ("max", 0.25),
    "unknown_reports":   ("max", 0.010),
    "discovery_optouts": ("max_increase", 0.05),
    "blocks_after_show": ("max_increase", 0.02),
}
```

### Then there is the second problem

Suppose the metrics are right. You want to A/B test a new ranker, so you do the standard thing: **randomly give half of all users the new one.**

Here is what goes wrong. **Nisha is in treatment. Rohit is in control.** The new ranker shows Rohit to Nisha, Nisha sends a request and Rohit accepts:

```
     TREATMENT              CONTROL

      Nisha  ──── request ────▶ Rohit
                                  │
                                  ▼
                        Rohit gains a connection
                        Rohit gets new suggestions from it
                        Rohit is more active this week

     the CONTROL group just improved, because of the TREATMENT
```

Rohit's numbers went up and Rohit never saw the new ranker. **In a network, what you give one person leaks to the people they are connected to.** The first callout on this step: experiments leak across edges. The technical name is **interference**, or spillover.

It breaks the basic assumption of an A/B test, that one person's treatment doesn't affect another's outcome. **The measured difference between the groups can be much smaller than the real effect, or point the wrong way.**

### Randomise clusters

The fix is to move the unit of randomisation up. **Partition the graph into communities that are densely connected inside and sparsely connected to each other, and assign whole communities to an arm.**

```
   BY USER                        BY CLUSTER

  ●──○──●──○                   ┌─────────┐    ┌─────────┐
  │  │  │  │                   │ ● ● ● ● │    │ ○ ○ ○ ○ │
  ○──●──○──●                   │ ● ● ● ● │────│ ○ ○ ○ ○ │
  │  │  │  │                   │ ● ● ● ● │    │ ○ ○ ○ ○ │
  ●──○──●──○                   └─────────┘    └─────────┘
                                 treatment      control
nearly every edge                nearly every edge stays
crosses between arms             inside one arm
```

Nisha, Rohit and most of their batch from NIT Calicut all get the same ranker, **so the connections they make with one another are counted in one place.**

The clusters come from a community detection algorithm run offline, and assignment is then a hash of the cluster id:

```python
def arm(user_id: int, experiment: str) -> str:
    cluster = clusters.of(user_id)          # precomputed, e.g. with Louvain
    h = hashlib.sha256(f"{experiment}:{cluster}".encode()).digest()
    return "treatment" if h[0] < 128 else "control"
```

### What it costs

Nothing is free, and you should name the price. **You have far fewer independent units.** Ten million users might form 50,000 clusters, and statistically the experiment behaves more like one with 50,000 subjects than ten million.

| | **Randomise users** | **Randomise clusters** |
|---|---|---|
| Spillover | Large | **Small** |
| Independent units | Millions | Thousands to tens of thousands |
| Smallest effect detectable | Small | Larger. **Less power** |
| Run time | 2 weeks | 4–8 weeks |
| Analysis | Standard | Must account for clustering |
| Use for | UI changes to the card | **Ranking and candidate changes** |

The last row is a useful piece of judgement. **Changing the colour of the Connect button barely spills over**, so randomise users. Changing who gets suggested to whom spills over by definition.

And analyse at the level you randomised. **Treating ten million users as independent when you assigned 50,000 clusters will produce confidently wrong p-values.**

### A long-term holdout

One more, briefly. **Keep a small set of clusters on a simple baseline for a year.** Individual experiments measure weeks. The holdout answers the question leadership eventually asks: *what has all of this ranking work actually added?*

### The whole answer, in one minute

> "It's link prediction on a billion-node graph. I generate candidates offline from friends-of-friends weighted by Adamic-Adar, with hubs excluded, plus graph embeddings, and rank by the probability of an accepted connection that leads to interaction. Results are precomputed, a stream adds candidates after new connections and blocks and opt-outs are enforced at read time, failing closed. I restrict which signals may be used at all for privacy, and I evaluate with cluster-randomised experiments with guardrails on reports and ignored requests."

### Reading the diagram

The finished system. **Follow one suggestion all the way: an edge in the connection graph becomes a candidate, a score, a stored id, a face on Nisha's screen, a request and, finally, a new edge in the connection graph.** That loop is the product. Then mark the point on it where you would measure success, and the two points where you would measure harm.

### What an interviewer will push on

*"How would you A/B test a new friend-suggestion model?"* Not by randomising individual users, because a connection made by a treated user changes the outcomes of control users. I'd randomise graph clusters so most connections stay within an arm, accept the lower power and longer run time and analyse at the cluster level. The primary metric is accepted connections with later interaction, with guardrails on ignored requests, reports and opt-outs.

> **New words**
> - **Interference (spillover):** when the treatment given to one unit in an experiment affects the outcomes of other units.
> - **Cluster randomisation:** assigning whole groups of related units to the same experiment arm.
> - **Statistical power:** the ability of an experiment to detect an effect of a given size.

### Check yourself

**1. A user-randomised test of a new suggestion ranker shows almost no effect on connections made. Give a reason it might still be a large improvement.**
Spillover: connections initiated by treated users increase the connections of control users too, so the gap between the arms understates the effect.

**2. "Requests sent" is up 30% and acceptance rate is down from 60% to 40%. Is the change good?**
Probably not. It suggests people are being shown strangers, which burdens recipients. Check accepted connections with later interaction, ignored requests and reports.

**3. You randomised 2,000 clusters containing 8 million users. What sample size should the significance test reflect?**
Roughly the 2,000 clusters. Users within a cluster are not independent, so treating them as 8 million independent units would badly overstate certainty.
