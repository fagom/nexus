## 1
### The article was right there

A bank has a help centre with 3,000 articles. At 11 pm, a man who needs to pay his electricity bill types into the search box:

> **I can't log in**

The search returns: *"Logging in from a new country"*, *"Why can't I see my statement?"* and *"I want to close my login-linked credit card".* None of them helps. He calls the helpline and waits 25 minutes.

**The article he needed exists.** It is one of the most carefully written pages on the site. It is called:

> **Resetting your password**

### Why the search missed it

Look at how an ordinary keyword search works. When articles are published, it builds an index from each word to the articles that contain it:

```
word         articles
──────────   ─────────────────
resetting    [812]
password     [812, 1094, 2210]
log          [45, 377, 2901]
statement    [377, 650]
country      [45]
...
```

This is an **inverted index**, and it is what the search box in most products is doing. A query is split into words, each word is looked up and articles containing more of them, especially rare ones, score higher.

Now run the query through it.

```
query        "i"   "can't"   "log"   "in"
article 812  "resetting"   "your"   "password"

words in common:   none
```

**Zero shared words. Article 812 is not ranked low. It is not a candidate at all.** The algorithm never looks at it.

### The problem stated properly

Keyword search matches **strings.** The man was searching by **meaning.** And the same meaning can be expressed with entirely different strings. All of these want article 812:

```
"I can't log in"
"locked out of my account"
"forgot the pwd"
"it keeps saying incorrect credentials"
"sign in not working"
"password bhool gaya"
```

Six queries, and most share no word with the title. The last isn't in English.

This has a name in information retrieval, **the vocabulary mismatch problem**: the person asking and the person who wrote the answer chose different words. **It is the normal case**, because people describe the symptom and documentation describes the solution.

### The patches, and why they run out

Teams have attacked this for decades, and each patch is worth knowing:

| Patch | Fixes | Still fails on |
|---|---|---|
| **Stemming** | *logging* matches *log* | *log in* against *password* |
| **A synonym list** | *sign in* = *log in*, once someone adds it | Everything nobody thought to add |
| **Spelling correction** | *pasword* | Correctly spelled, different words |
| **Manual keywords on articles** | The queries the writer predicted | **The ones they didn't** |

Each is a human enumerating ways that language varies. **You met this in the first ML lesson: it is a rule-based system, and it plateaus for the same reason.** The synonym file grows to 8,000 lines, and somebody adds *charge = fee* and breaks every search about charging a phone.

### What we would like to have

Suppose we had a function that could look at two pieces of text and tell us **how close they are in meaning.**

```python
similar("I can't log in", "Resetting your password")
# 0.91  very close

similar("I can't log in", "Shipping times to Canada")
# 0.08  unrelated
```

With that function, search becomes easy: compare the query with every article and return the most similar. The man gets article 812 and pays his bill.

But there is a catch in how it could work. **If the function has to read both texts together, then every search means 3,000 comparisons by a model**, which is slow, and with 30 million articles it is impossible.

So we want something more specific and more clever:

> **Turn each text, on its own, into some representation, such that comparing two representations is cheap and tells you how close the meanings are.**

Then the 3,000 articles can be processed once, in advance, and a query only needs processing once. **That representation is called an embedding**, and it is one of the most useful ideas in applied AI. The next step is what it looks like.

### It is not only search

It is worth seeing how many problems are secretly this one:

- **Has this support ticket been reported before?** Find tickets close in meaning
- **What should we show under "similar products"?** Find items close in meaning
- **Which documents should we give an LLM to answer this question?** Find passages close in meaning. **This is the basis of RAG**
- **What are people complaining about this week?** Group messages that are close in meaning
- **Which songs would this listener like?** Find songs close to the ones they play

One capability, a cheap measure of *how alike are these two things*, unlocks all of them.

### Reading the diagram

Three boxes: the query **"I can't log in"**, a **keyword search** and the article **Resetting your password**, and the arrow between the last two is labelled **no shared words.** The answer and the question are both present in the system. **What is missing is any way to notice that they belong together.**

### What an interviewer will push on

*"Why isn't full-text search enough for our help centre?"* It matches terms, and users often describe a problem in words the article doesn't contain, so relevant documents are never retrieved at all. Embedding-based search compares meaning. I'd likely run both, because keyword search is still better for exact strings such as error codes.

> **New words**
> - **Inverted index:** a mapping from each word to the documents that contain it, the basis of keyword search.
> - **Vocabulary mismatch:** the problem of a query and a relevant document using different words for the same thing.
> - **Semantic search:** search that matches on meaning and not on shared words.

### Check yourself

**1. An article is titled "Cancelling your subscription". Give two queries that want it and that keyword search might miss.**
For example "how do I stop being charged every month" and "end my membership".

**2. Why is a synonym list not a full solution?**
It only covers variations somebody thought to add, it grows without end and a synonym that is right in one context is wrong in another.

## 2
### Coordinates for meaning

Start with something familiar. The location of a city can be written as two numbers:

```
Bengaluru   [12.97, 77.59]
Chennai     [13.08, 80.27]
Delhi       [28.61, 77.21]
```

Once places are numbers like this, **a question about the world becomes arithmetic.** *Is Bengaluru nearer to Chennai or to Delhi?* Compute two distances. You don't need to know anything about India.

An embedding does the same thing for meaning. **It gives every piece of text coordinates, arranged so that texts which mean similar things get similar coordinates.**

### A toy version

Suppose we described texts with just three numbers, and suppose I chose what they measure: *how much is this about accounts, how much about money, how much about delivery?*

```
                              accounts  money  delivery
"I can't log in"                0.95    0.10     0.02
"Resetting your password"       0.92    0.05     0.01
"I was charged twice"           0.20    0.97     0.04
"Where is my debit card?"       0.35    0.40     0.90
"Shipping times to Canada"      0.03    0.08     0.98
```

Look at the first two rows. **They share no words and they have nearly the same numbers.** And the last row is far from both. The problem from step 1 has been solved, by a change of representation.

That list of numbers for a text is its **embedding.** Because a list of numbers is called a vector, you'll hear *embedding* and *vector* used interchangeably.

### The real thing

Three hand-picked dimensions obviously won't describe all of language. Real embeddings have **hundreds or thousands of dimensions**, commonly 384, 768 or 1,536. **And nobody chooses what they mean.** They are learned, and no single one is labelled *money.*

```
"I can't log in"
  → [0.12, -0.48, 0.91, 0.03, -0.27, ... 763 more]

"Resetting your password"
  → [0.10, -0.51, 0.88, 0.05, -0.24, ... 763 more]
```

You can't read them. You don't need to. **What matters is that these two lists are close to each other.**

Using a model that produces them is a few lines:

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-mpnet-base-v2")

vec = model.encode("I can't log in")
vec.shape      # (768,)
```

Note a property that the diagram depends on. **The output is the same length whatever goes in**: three words or three paragraphs, you get 768 numbers. That is what makes any two texts comparable.

### How does a model learn to do this?

Nobody sits down and assigns coordinates. The training idea is simple enough to say in one paragraph, and it is called **contrastive learning.**

Collect millions of **pairs of texts that belong together**: a question and the answer that was accepted, a title and its article body, a search and the result people clicked. Then, over and over:

1. Take a batch of pairs. Embed both sides, **with the random, useless model you start with**
2. **Pull** each text towards its partner: adjust the weights so their vectors get closer
3. **Push** it away from everyone else's partner in the batch: adjust so those get further apart
4. Repeat, millions of times

In pictures:

```
before training                after training

  Q1        A2                  Q1 A1
       A1                              
                                        
  Q2                                    
         Q3                     Q2 A2
   A3                                   
                                        Q3 A3
scattered at random           partners together,
                              strangers apart
```

The loss function says, in effect: **given this question, can you pick its true answer out of the 512 answers in this batch?** To get good at that, the model is forced to put *meaning* into the coordinates, because meaning is what a question and its answer share. Surface words often aren't.

### Why both halves are needed

A good question to ask yourself: why the pushing? **Because without it there is a cheat.** If the only rule were *partners should be close*, the model could map every text in the world to the same point, `[0, 0, 0, …]`. Every pair would be perfectly close and the model would be worthless. The negatives prevent that.

### What "similar" means is decided by the pairs

This has a practical consequence that bites real teams. **The model learns whatever notion of similarity its training pairs expressed.**

Consider these two sentences:

```
"The refund was approved"
"The refund was rejected"
```

Are they similar? **For finding articles about refunds, very. For deciding what to tell a customer, they are opposites.** A general-purpose embedding model will usually place them close together, since they are about the same thing. If your product depends on the difference, you need a different tool, or a model trained on pairs that teach it.

So when choosing a model, the question is **similar in what sense, for my task?** And the way to answer it is to test on fifty real queries from your product before committing.

### Anything can be embedded

The method never required text. It required pairs that belong together. So:

| Thing | Pairs that belong together | Then you can |
|---|---|---|
| Text | Question and answer | Search, RAG |
| **Products** | Bought in the same basket | "Similar items" |
| **Users** | A user and what they watched | Recommendations |
| Images | A photo and its caption | **Search photos by typing** |
| Songs | Songs in the same playlist | Autoplay |

The fourth is worth a second look. If photos and captions are trained into **the same space**, the text *"dog on a scooter"* lands next to photographs of dogs on scooters, though the photos have no words attached to them at all.

### Reading the diagram

Two texts, **I can't log in** and **Resetting your password**, go into the same **embedding model**, and two vectors come out: `[0.12, −0.48, 0.91, …]` and `[0.10, −0.51, 0.88, …]`. **Compare the first three numbers of each with your eyes.** That similarity, continued across all 768, is the entire trick.

### What an interviewer will push on

*"What is an embedding and how is it learned?"* A fixed-length vector representing an item so that similar items have nearby vectors. Text embedding models are typically trained contrastively: pairs that belong together are pulled closer and other items in the batch are pushed away. What counts as similar is determined by the training pairs.

> **New words**
> - **Embedding:** a fixed-length list of numbers representing the meaning of an item.
> - **Vector:** a list of numbers, here used for an embedding.
> - **Dimension:** one position in that list. A 768-dimension embedding has 768 numbers.
> - **Contrastive learning:** training by pulling related pairs together and pushing unrelated ones apart.

### Check yourself

**1. A model produces 768-dimension embeddings. How long is the vector for a single word, and for a 300-word article?**
768 numbers in both cases.

**2. Why does contrastive training need negative examples?**
Otherwise the model could map everything to the same point, which would make all pairs close and make the embeddings useless.

## 3
### How close is close?

We keep saying that two vectors are *close.* To build anything, that word needs to become a number. This step is the small amount of maths involved, and it can all be done by hand.

### Arrows

Take two-dimensional vectors, because they can be drawn. Picture each as **an arrow from the origin.**

```
              ▲
              │        ↗ "I can't log in"      [0.9, 0.5]
              │      ↗
              │    ↗  ↗ "Resetting your password"  [0.8, 0.6]
              │  ↗  ↗
              │↗  ↗
              ●──────────▶ "Shipping times to Canada"  [1.0, -0.3]
              │
              │
```

The first two arrows **point in nearly the same direction.** The third points somewhere else. That is the intuition to hold: **similar meaning, similar direction.**

So the natural measure is **the angle between two arrows.**

### Cosine similarity

The standard measure is the **cosine** of that angle, which conveniently turns an angle into a score:

```
same direction        0°    →   1.0    same meaning
a bit apart          30°    →   0.87
at right angles      90°    →   0.0    unrelated
opposite            180°    →  -1.0
```

And it is easy to compute. Three steps:

1. **Dot product**: multiply the two vectors position by position and add up
2. **Lengths**: the length of each arrow, by Pythagoras
3. **Divide** the first by the product of the two lengths

### Do one by hand

Let `a = [0.9, 0.5]` for the query and `b = [0.8, 0.6]` for the password article.

```
dot      0.9×0.8 + 0.5×0.6  =  0.72 + 0.30  =  1.02
|a|      √(0.9² + 0.5²)     =  √1.06        =  1.03
|b|      √(0.8² + 0.6²)     =  √1.00        =  1.00

cosine   1.02 / (1.03 × 1.00)  =  0.99
```

**0.99. Nearly the same direction.** Now against shipping, `c = [1.0, -0.3]`:

```
dot      0.9×1.0 + 0.5×(-0.3)  =  0.90 - 0.15  =  0.75
|c|      √(1 + 0.09)           =  1.04

cosine   0.75 / (1.03 × 1.04)  =  0.70
```

**0.70. Clearly less.** (In two dimensions there isn't room to be very unrelated. In 768 dimensions, unrelated texts commonly come out near 0.)

### In code

The function is three lines, and it works unchanged for 768 numbers:

```python
import numpy as np

def cosine(a, b):
    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))

cosine(np.array([0.9, 0.5]), np.array([0.8, 0.6]))
# 0.99
```

`@` is the dot product and `norm` is the length.

### Why the angle and not the distance?

A reasonable question. You could measure the straight-line distance between the tips of the arrows. The difference shows up with length:

```
         ↗  b = [8, 6]     a long arrow
       ↗
     ↗
   ↗  a = [0.8, 0.6]       a short arrow, same direction
 ●
```

These point **in exactly the same direction**, so their cosine is 1.0, and **the distance between their tips is large.** In many models, the length of a vector reflects things like how much text there was or how common the words are, which is not what we mean by meaning. **Using the angle ignores length**, which is usually what you want.

### The shortcut everyone uses

If you scale every vector to have length 1 before storing it, called **normalising**, the two lengths in the formula are both 1 and vanish. **Cosine similarity becomes a plain dot product.**

```python
def normalise(v):
    return v / np.linalg.norm(v)

a, b = normalise(a), normalise(b)
a @ b        # this IS the cosine similarity
```

Many embedding APIs return normalised vectors already. It matters because a dot product against a million stored vectors is one matrix multiplication, which is very fast. When a vector database asks whether to use *cosine*, *dot product* or *L2*, **for normalised vectors all three give the same ranking.**

### What the scores look like in practice

Our help centre, with a real model, might produce this for the query *"I can't log in"*:

| Article | Similarity |
|---|---:|
| Resetting your password | **0.91** |
| Two-factor codes not arriving | 0.74 |
| Changing your email address | 0.52 |
| Understanding your statement | 0.23 |
| Shipping times to Canada | **0.08** |

Read down it. **It is what a sensible person would have produced.** And the second row is nice: nobody mentioned two-factor codes, and it is a very reasonable second suggestion.

### Don't read the numbers as percentages

One trap. **0.74 does not mean 74% relevant.** The scale depends entirely on the model. With one popular model, unrelated texts score 0.1 and good matches 0.6. With another, almost everything falls between 0.68 and 0.89.

So two rules:

- **Use similarities to rank**, which works out of the box
- **If you need a cut-off**, such as *show nothing below X*, **calibrate X on real queries for this particular model.** Take a hundred queries, look at the scores of good and bad results and pick the line. Do it again if you change models

### The famous party trick

You may have seen this, and it is worth understanding what it claims. In early word embeddings:

```
vector("king") - vector("man") + vector("woman")  ≈  vector("queen")
```

It shows that **directions in the space can carry meaning**, here roughly *male to female.* It is a lovely illustration. It is also fragile and cherry-picked, and nothing in production depends on it. What production depends on is the humbler fact: **near things are related.**

The same fact has an unpleasant side. Embeddings learned from human text absorb the associations in that text, including stereotypes about which jobs are *near* which genders. **If similarity feeds a decision about people, such as matching CVs to jobs, that bias goes with it** and has to be tested for.

### Reading the diagram

The diagram is the space itself, flattened to two dimensions so it can be drawn. **"I can't log in"** sits close to **Resetting your password**, with an edge marked **cos 0.91**, near **Two-factor codes not arriving** and far from **Shipping times to Canada**, at **cos 0.08.** Say what each of those two numbers means as an angle: roughly 25° and roughly 85°.

### What an interviewer will push on

*"How do you measure similarity between two embeddings?"* Usually cosine similarity, the dot product divided by the product of the lengths, which compares direction and ignores magnitude. I'd normalise vectors at write time so search is a dot product, and I wouldn't interpret raw scores as probabilities: any threshold has to be calibrated per model.

> **New words**
> - **Dot product:** the sum of the products of corresponding elements of two vectors.
> - **Cosine similarity:** the cosine of the angle between two vectors, from −1 to 1.
> - **Normalised vector:** a vector scaled to length 1.

### Check yourself

**1. What is the cosine similarity of [1, 0] and [0, 1]?**
0. They are at right angles, so the dot product is zero.

**2. A teammate proposes showing results only above similarity 0.8, a value from a blog post. What do you say?**
The scale depends on the model, so the cut-off should be chosen by looking at scores for real queries on our data with our model.

## 4
### Now build the search

We have a way to turn text into a vector and a way to compare two vectors. **That is enough to fix the help centre.** It takes two programs: one that runs once and one that runs on every search.

### Once: index the articles

Embed all 3,000 articles and keep the vectors.

```python
import numpy as np
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-mpnet-base-v2")

texts = [a.title + "\n" + a.body for a in articles]
index = model.encode(texts, normalize_embeddings=True)

index.shape          # (3000, 768)
np.save("articles.npy", index)
```

A table with 3,000 rows and 768 columns. On a laptop this takes a minute or two. **It is done in advance, so none of this time is paid by a user.**

### On every search: embed and compare

```python
def search(query, k=5):
    q = model.encode(query, normalize_embeddings=True)
    scores = index @ q                 # 3,000 similarities
    top = np.argsort(-scores)[:k]
    return [(articles[i].title, scores[i]) for i in top]

search("I can't log in")
# [('Resetting your password',        0.91),
#  ('Two-factor codes not arriving',  0.74),
#  ('Changing your email address',    0.52), ...]
```

Read the middle line, because it is the whole thing. **`index @ q` compares the query with all 3,000 articles in a single matrix multiplication**, since the vectors are normalised. Then take the five largest.

**Roughly ten lines, and the man at 11 pm gets his article.**

### Where the time goes

```
embed the query                 ~15 ms
compare with 3,000 vectors      ~ 1 ms
sort, take 5                    < 1 ms
                                ──────
                                ~17 ms
```

Notice which line dominates. **At this size, the search itself is free.** You don't need a vector database for 3,000 documents. A NumPy array, or `pgvector` in the Postgres you already run, is the right answer, and saying so in an interview is a good sign.

### And when it grows?

The comparison line scales with the number of vectors, so watch it:

| Vectors | Compare with every one | What to use |
|---:|---:|---|
| 3,000 | 1 ms | **An array** |
| 100,000 | ~30 ms | **pgvector**, or an array |
| 10 million | ~3 s | **An approximate index** |
| 1 billion | Minutes | A sharded vector database |

Past a million or so, you stop comparing with everything. An **approximate nearest neighbour** index, such as **HNSW**, organises the vectors into a graph of neighbours so that a search can hop toward the right region and **examine a few thousand vectors in place of ten million.** The word *approximate* is honest: it occasionally misses one of the true top five, in exchange for being hundreds of times faster. The AI System Design course has a lesson on vector search.

### Keep it in sync

The articles change, so the index has to. Three events to handle, and all three are easy to forget:

- **A new article**: embed it and add the vector
- **An edited article**: **re-embed it.** Otherwise search keeps matching what the page used to say
- **A deleted article**: **remove the vector.** Otherwise search returns a result that leads to a 404

Treat the vector like any other derived data, such as a cache entry: it is computed from the source and must be recomputed when the source changes. Storing a hash of the text beside each vector makes it cheap to find what needs redoing.

### Long documents need splitting

One thing the toy version hides. Embedding models have a maximum input, often a few hundred to a few thousand tokens, and even below the limit, **a single vector for a 20-page policy is a poor average of twenty topics.** A query about one paragraph won't match it well.

So long documents are split into passages of a few hundred words, **and each passage gets its own vector.** How to split is a real design question, and it is the chunking lesson.

### The mistake that corrupts everything

Now the callout, which is the most important operational fact in this lesson.

> **Vectors from different models, or different versions of a model, live in different spaces.**

Here is how it goes wrong. Six months in, a better embedding model is released. A developer upgrades the query path:

```python
model = SentenceTransformer("better-model-v2")   # one line
```

The new model also outputs 768 numbers, so nothing crashes. **Every search now compares a v2 query against v1 article vectors.** The coordinates mean completely different things. It is like looking up a place on a map of Mumbai using coordinates from a map of Paris.

**Search returns confident nonsense.** No exception, no error log, similarity scores that look plausible. It may be days before support notices.

The rule, then:

- **Query and documents are always embedded by the same model, same version**
- **Record the model name with the index**, and refuse to start if they differ
- **Changing the model means re-embedding everything**, into a new index, and switching over when it is complete

```
1. build index_v2 with the new model, in the background
2. evaluate it on real queries against index_v1
3. switch queries AND model together, behind a flag
4. keep index_v1 for a week, for rollback
```

For 3,000 articles that is a coffee break. **For 500 million it is a real cost and a real project**, which is worth considering when you choose the model in the first place.

### You have also built four other things

Look back at the code. Nothing in it is specific to search.

| Change | And you have |
|---|---|
| Use an article's own vector as the query | **"Related articles"** |
| Embed a new ticket, search old tickets | **Duplicate detection** |
| Run k-means on the vectors | **Topic clustering** of what users write |
| Search, then paste the top 5 into an LLM prompt | **RAG**: an assistant that answers from your docs |

### Reading the diagram

The query **"I can't log in"** goes into **embed query**, the vector goes to a **vector index of 3,000 articles**, with an arrow labelled **nearest k**, and out comes **Resetting your password.** Then read the two change lines: **+ vector index** and **+ query embedding at request time.** Say which of the two happens once per article and which once per search.

### What an interviewer will push on

*"Design semantic search over our 3,000 help articles. Then tell me what changes at 30 million."* Embed passages offline and embed the query online with the same model. At 3,000, brute-force cosine or pgvector is enough. At 30 million I'd use an ANN index such as HNSW, think about memory and sharding and plan how to re-embed when the model changes.

> **New words**
> - **Vector index:** a store of embeddings that supports finding the nearest ones to a query vector.
> - **k-nearest neighbours:** the k stored vectors most similar to the query.
> - **ANN:** approximate nearest neighbour search, which trades a little recall for much lower latency.

### Check yourself

**1. You have 8,000 product descriptions and want semantic search. A colleague proposes a managed vector database cluster. What do you suggest?**
At that size a brute-force search over an array, or pgvector in an existing Postgres, takes milliseconds and avoids running another system.

**2. After upgrading the embedding model, search results became nonsense with no errors in the logs. Why?**
Queries are being embedded by the new model while the stored vectors came from the old one, and the two spaces aren't comparable. The documents need re-embedding.

## 5
### The customer with an error code

The new search is a success. Then this ticket arrives:

> *"I searched your help centre for **E4013** and it showed me an article about **E4031**. I followed it and now my card is blocked."*

To an embedding model, `E4013` and `E4031` are **nearly identical**: two short strings that look like error codes, appearing in similar sentences. **To the customer, they are completely different problems.**

This last step is about where embeddings are the wrong tool, because knowing that is what lets you build a search that people can trust.

### Meaning blurs detail

The strength and the weakness are the same property. **An embedding is built to ignore differences in wording and capture what a text is generally about.** So anything where one character is the entire point gets smoothed over.

Some real categories of failure:

| Query | A plausible wrong neighbour | Why |
|---|---|---|
| `E4013` | `E4031` | Both are "an error code" |
| `iPhone 15 case` | **iPhone 14 case** | Both are phone cases for a recent iPhone. **It won't fit** |
| `flights to Goa on the 12th` | Flights to Goa on the 21st | Numbers carry little weight |
| `Rakesh Menon` | Rajesh Menon | Names are not meanings |
| `hotels without a pool` | **Hotels with a pool** | **Negation is notoriously weak** |

The last one surprises people. The two phrases are about exactly the same topic, and the single word that reverses the request barely moves the vector.

### Keyword search has the opposite profile

Now notice what the old, supposedly obsolete keyword search does with these. **`E4013` matches the documents containing `E4013`, and nothing else.** Perfect.

| | **Keyword search** | **Embedding search** |
|---|---|---|
| "I can't log in" → *Resetting your password* | ✗ | **✓** |
| "password bhool gaya" | ✗ | **✓**, with a multilingual model |
| `E4013` | **✓** | ✗ |
| `SKU-88213-BLK` | **✓** | ✗ |
| "Rakesh Menon" | **✓** | ✗ |
| Can you explain why it matched? | **Yes. These words** | Not really |

**They fail in opposite places.** Which suggests the obvious thing.

### So run both

This is **hybrid search**, and it is what most serious production search looks like.

```
                  ┌──▶  keyword search (BM25)   ──▶  top 50  ──┐
     query  ──────┤                                            ├──▶ merge ──▶ top 10
                  └──▶  vector search           ──▶  top 50  ──┘
```

The merge has a neat standard method called **reciprocal rank fusion.** The two systems' scores aren't comparable, so it ignores the scores and **uses only the positions**: a document earns points for ranking highly in either list.

```python
def fuse(*rankings, k=60):
    score = {}
    for ranking in rankings:
        for pos, doc in enumerate(ranking):
            score[doc] = score.get(doc, 0) + 1 / (k + pos + 1)
    return sorted(score, key=score.get, reverse=True)

fuse(keyword_ids, vector_ids)[:10]
```

Ten lines, no tuning to speak of, and it works well. `E4013` comes top because keyword search ranks it first. *"I can't log in"* works because vector search does.

### And filter what is really a filter

A related point. Some parts of a query aren't about similarity at all. **In stock. Under ₹2,000. Published this year. Visible to this user.** Those are exact conditions on structured fields, and they belong in a `WHERE` clause.

```sql
SELECT id, title
FROM   products
WHERE  in_stock AND price < 2000
ORDER  BY embedding <=> $1
LIMIT  10;
```

`<=>` is cosine distance in pgvector. **Exact rules decide what is eligible, and similarity decides the order.**

Permissions deserve emphasis. If documents belong to different users or teams, **the access check must be a filter on the search itself.** An embedding index will happily return another company's contract because it is semantically a great match.

### What it costs

The second limit is money, and it is the arithmetic in the step. A vector is a list of 32-bit floats, 4 bytes each.

```
one vector, 1,536 dimensions     1,536 × 4   =  6 KB

3,000 articles                    3,000 × 6 KB  =  18 MB     nothing
10 million passages              10M    × 6 KB  =  60 GB     a big server
1 billion vectors                 1B    × 6 KB  =   6 TB     a serious system
```

And a fast index wants those in **RAM**, plus overhead for its own structure. Notice that the raw text of a passage might be 1 KB: **the embedding can easily be several times larger than the thing it represents.**

The levers, when this matters:

| Lever | Saves | Costs |
|---|---|---|
| Fewer dimensions, 1,536 → 512 | 3× | Some accuracy |
| **Store as int8** in place of float32 | **4×** | Usually very little accuracy |
| Binary, 1 bit per dimension | 32× | Noticeable, so re-rank the top results with full vectors |
| **Don't embed what nobody searches** | Varies | Thinking about it |

### Is it actually better?

The last thing, and the most professional. **Don't decide between models, dimensions or hybrid weights by trying three queries and liking the results.**

Build a small test set, which takes an afternoon: **a hundred real queries from your logs, each with the article that should come back.** Then measure the share of queries for which the right article is in the top five, called **recall@5.**

```
configuration                 recall@5
keyword only                    58%
vector only                     79%
hybrid                          91%
hybrid, int8 vectors            90%     ◀── ship this
```

Now every decision in this lesson is a row in a table, including the decision to accept one point of recall for a quarter of the memory.

### The whole answer, in one minute

> "An embedding maps text to a vector so that similar meanings are close, usually measured by cosine similarity. For search I embed passages offline, embed the query with the same model and take the nearest neighbours, brute force at small scale and with an ANN index at large scale. Embeddings are weak on exact tokens, numbers and negation, so in production I run keyword and vector search together, fuse the rankings and apply filters and permissions as hard conditions. I'd size the memory, plan for re-embedding on a model change and evaluate with recall@k on real queries."

### Reading the diagram

Two boxes: **embeddings win** and **keywords win.** Sort these six into them before looking back up: *how do I get my money back*, `ERR_CONN_RESET`, *something for a sore throat*, *invoice INV-20931*, *places to eat that aren't noisy* and *Dr. Sunita Rao.* Then look at the metrics, **1,536 dimensions and a billion items**, and do the multiplication for the memory.

### What an interviewer will push on

*"Would you replace Elasticsearch with a vector database?"* No, I'd add vector search alongside it. Keyword search is better for exact identifiers, names and codes, and vectors are better for paraphrase. I'd fuse the two with reciprocal rank fusion, keep filters and permissions as hard constraints and verify the gain with recall@k on logged queries.

> **New words**
> - **Hybrid search:** combining keyword and embedding search results.
> - **BM25:** the standard scoring function for keyword search.
> - **Reciprocal rank fusion:** merging ranked lists by summing a score based on each item's position in each list.
> - **Recall@k:** the share of queries for which a correct result appears in the top k.

### Check yourself

**1. Users search a parts catalogue by part numbers such as `BRK-2291-L`. Should you rely on embedding search?**
No. Part numbers need exact matching. Use keyword or exact-match search for them, with vector search added for descriptive queries.

**2. How much memory do 50 million vectors of 768 dimensions need as float32, and as int8?**
About 150 GB as float32, since each vector is about 3 KB, and about 38 GB as int8.

**3. A multi-tenant app adds semantic search over all documents and filters the results in the UI. What is wrong?**
The permission check must be part of the search query on the server. Otherwise other tenants' documents are retrieved and sent out, and can also crowd out the user's own results.
