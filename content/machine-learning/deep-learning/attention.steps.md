## 1
### What does "it" mean?

Read these two sentences.

> The server crashed because **it** ran out of memory.
>
> The server rejected the request because **it** was malformed.

In the first, *it* is the server. In the second, *it* is the request. You resolved both without noticing, **and the word "it" was identical.** What settled it was other words: servers run out of memory, and requests are malformed.

This lesson is about how a neural network does that. The mechanism is called **attention**, it is the core of every large language model in use and it is much less intimidating than its reputation.

### A word on its own means almost nothing

The embeddings lesson gave you a way to turn text into numbers. So take the obvious first step: **give every word a vector from a lookup table.**

```
"it"  →  [0.21, -0.07, 0.55, ...]
```

The problem is immediate. **A lookup table returns the same vector every time.** So *it* in the first sentence and *it* in the second are, to the model, exactly the same thing. The information needed to tell them apart was never in the word. **It was in the neighbours.**

And this is not special to pronouns. Most words change with their company:

```
"I sat on the river bank"          bank = the edge of water
"I went to the bank for a loan"    bank = a building with money

"The build is green"               green = passing
"The curry is green"               green = a colour
"Our new hire is green"            green = inexperienced
```

So the requirement can be stated precisely:

> **We need each word's vector to be rewritten using information from the other words in the sentence**, so that *bank* near *loan* becomes a different vector from *bank* near *river.*

A vector that has been rewritten this way is called a **contextual representation.** Producing them is the whole job.

### Attempt 1: average the neighbours

The simplest idea: set each word's new vector to the average of all the vectors in the sentence.

It does mix in context. It is also useless, because **it mixes in all of it equally.** For *it* in the first sentence, *because* and *the* would contribute as much as *server.* And every word in the sentence would end up with the same average.

What we want is a **weighted** average: mostly *server*, a little *crashed* and almost none of *the.*

### Attempt 2: only look at nearby words

A better idea: weight by distance. Close words count more.

It fails as soon as the relevant word is far away, which in real text is constant:

> The **server** that we migrated to the new region last March, after the third outage in a month and a very long meeting, finally **crashed.**

*What crashed?* The subject is **26 words back.** Its nearest neighbours are *finally* and *meeting.* **Distance is a poor guide to relevance.**

### Attempt 3: carry a memory along

Before 2017, the standard answer was a recurrent network: read the words one at a time, keeping a running summary.

```
The ──▶ server ──▶ that ──▶ we ──▶ migrated ──▶ ... ──▶ crashed
 m1       m2        m3      m4        m5                  m28
```

By the time it reaches *crashed*, what it knows about *server* has been squeezed through 26 updates of one fixed-size memory. **It is a game of Chinese whispers**, and the signal fades. And because step 28 needs step 27, nothing can be computed in parallel, which made training on large data painfully slow.

### What we actually want

Put the lessons of the three attempts together and the specification writes itself:

1. **Every word can look directly at every other word**, however far away
2. **How much it takes from each depends on relevance**, and not on position
3. **Relevance is learned**, since nobody can write the rules
4. **It can be computed for all words at once**, in parallel

Attention is a mechanism with exactly those four properties. For *it*, the result will look like this:

```
how much "it" draws from each word

  The       ▏                 0.01
  server    ████████████████  0.72
  crashed   ███               0.13
  because   ▏                 0.02
  it        █                 0.04
  ran       ▏                 0.02
  out       ▏                 0.01
  of        ▏                 0.01
  memory    █                 0.04
                              ────
                              1.00
```

The weights add up to 1. **Nearly three quarters of the new vector for *it* comes from *server*.** After this, the model's representation of that position is, in a real sense, *server-ish.*

In the second sentence, the same word and the same weights in the model would put most of its attention on *request.*

### Why the name

It is one of the better names in the field. When you read *it was malformed*, **your attention goes to "request"** and away from *the* and *because.* The mechanism computes, for each word, where its attention should go.

How it computes that is the next two steps: first the idea, with three vectors per word, and then the arithmetic.

### Reading the diagram

A **sentence**, the unresolved **it = ?** and the word **server**, with an arrow from *it* to *server* labelled **should attend here.** That arrow is the specification. **Nobody draws it by hand at any point.** Everything that follows is a machine for producing it.

### What an interviewer will push on

*"What problem does attention solve?"* A token's meaning depends on other tokens, which may be far away. Attention computes each token's new representation as a learned, content-dependent weighted combination of all the tokens, so long-range dependencies are one step apart and the whole sequence can be processed in parallel, unlike with an RNN.

> **New words**
> - **Token:** a unit of text that the model processes, typically a word or part of one.
> - **Contextual representation:** a vector for a token that reflects the surrounding text.
> - **Attention:** a mechanism that builds each token's representation as a weighted combination of information from other tokens, with weights computed from their content.

### Check yourself

**1. In "The trophy didn't fit in the suitcase because it was too small", which word should "it" attend to? What if "small" is replaced by "big"?**
With *small*, the suitcase. With *big*, the trophy. One word elsewhere in the sentence changes the answer.

**2. Why isn't a lookup table of word vectors enough for "bank"?**
It gives the same vector regardless of context, while the word means different things next to *river* and next to *loan*.

## 2
### A meetup

Before any vectors, here is the idea with people.

You are at a tech meetup, and you have a problem: **your Postgres queries have become very slow.** There are thirty people in the room. You want help. How does that work?

1. You have something you are looking for. You walk in thinking: ***"I need someone who knows databases."***
2. Everybody is wearing a badge that says what they're about: ***React. Kubernetes. Postgres internals. Recruiting.***
3. You compare your need with each badge. **Postgres internals is a strong match.** Kubernetes, weak. Recruiting, none
4. You go and listen, mostly to the Postgres person. **What you take away is what they tell you**: *"check whether you're missing an index on the join column".*

There are three different things in that story, and they are the three things in attention:

| In the room | In attention | It answers |
|---|---|---|
| *"I need someone who knows databases"* | **Query** | **What am I looking for?** |
| The badge, *"Postgres internals"* | **Key** | **What do I have to offer?** |
| *"Check for a missing index"* | **Value** | **What do I pass on, if you pick me?** |

### Why three and not one?

This is the part worth thinking about, because it is easy to memorise Q, K and V without seeing why they are separate.

**The query and the key have to be different.** What you need is not what you offer. You need database help. Your own badge says *frontend.* If people were matched by comparing badge with badge, **you would be sent to the other frontend developers.**

In a sentence, it is the same. The pronoun *it* is looking for **a noun that can crash.** What *it* itself offers is **being a pronoun.** A word needs one description for searching and another for being found.

**The key and the value have to be different.** The badge is what gets you found. It is short and it is for matching. **The advice is what is useful once you've been found**, and it is different information. *Server* might advertise *I am a machine that runs things*, and pass on a rich bundle: singular, a computer, the subject, able to fail.

### Where the three vectors come from

Every token arrives with its embedding, a vector `x`. **It is multiplied by three different matrices**, and out come its query, its key and its value.

```
                 ┌──▶  × W_Q  ──▶  query   what am I looking for?
                 │
  x  for "it"  ──┼──▶  × W_K  ──▶  key     what do I offer?
                 │
                 └──▶  × W_V  ──▶  value   what do I pass on?
```

`W_Q`, `W_K` and `W_V` are **weights, learned by training like any others.** Nobody tells the model that pronouns should search for nouns. It discovers query and key projections that make that match happen, because matching them up reduces the loss when predicting text.

And every token gets all three. *Server* has a query of its own too, it may be looking for its verb, **and it is doing its own search at the same time.**

### With tiny numbers

Let the vectors have just two dimensions, and let me choose them so they can be read. Suppose the first dimension has come to mean *"a thing that can fail"* and the second *"a resource".*

```
"it" is searching
  query                 [ 2.0,  0.2 ]    "I want a thing that can fail"

the badges
  key of "server"       [ 1.8,  0.3 ]    very much a thing that can fail
  key of "memory"       [ 0.4,  1.7 ]    mostly a resource
  key of "because"      [ 0.0,  0.1 ]    neither
```

How well does a query match a key? **With a dot product**: multiply position by position and add. It is large when two vectors point the same way, as in the embeddings lesson.

```
server    2.0×1.8 + 0.2×0.3  =  3.66    ████████████████  strong
memory    2.0×0.4 + 0.2×1.7  =  1.14    █████             some
because   2.0×0.0 + 0.2×0.1  =  0.02                      none
```

**The best match is *server*.** The comparison did what you did at the meetup.

### A soft lookup

If you have used a dictionary in Python, attention is a variation on it, and this is a very good way to remember it.

An ordinary dictionary is a **hard** lookup. Your query either equals a key or it doesn't, and you get exactly one value:

```python
d = {"server": "a computer", "memory": "a resource"}
d["server"]     # "a computer"
d["servr"]      # KeyError
```

Attention is a **soft** lookup. **The query matches every key to some degree, and you get back a blend of all the values, in proportion to how well each matched**:

```
hard:   find THE key that equals the query
        return its value

soft:   score the query against EVERY key
        return  0.72 × value(server)
              + 0.20 × value(memory)
              + 0.08 × value(because)
```

There is never a KeyError and never a sharp decision. **And because it is all smooth arithmetic, it has gradients, so it can be trained.** You cannot backpropagate through `if key == query`. You can backpropagate through *mostly this one and a bit of that one.*

### What is still missing

We have match scores: 3.66, 1.14, 0.02. To blend the values *in proportion*, they have to become **weights that add up to 1.** That conversion, plus one small correction, completes the mechanism. It is the next step, and it is the only formula in the lesson.

### Reading the diagram

The token **"it"** produces a **query** through `W_Q`, described as *a noun that can fail?* Arrows go from that query to three keys: **server ✓** with a high match, **memory ~** and **because ✗.** Trace each arrow and say the dot product from the toy numbers above. **Note that nothing has been passed on yet.** This picture is only the matching.

### What an interviewer will push on

*"What are queries, keys and values?"* Three learned linear projections of each token's vector. The query represents what the token is looking for, the key what it offers for matching and the value what it contributes if attended to. Attention scores each query against all keys and returns a weighted sum of the values, so it behaves like a differentiable dictionary lookup.

> **New words**
> - **Query:** the vector representing what a token is looking for in other tokens.
> - **Key:** the vector representing what a token offers, against which queries are matched.
> - **Value:** the vector a token contributes to others that attend to it.
> - **Projection:** multiplying a vector by a learned matrix to get a new vector.

### Check yourself

**1. A query is [1, 3] and two keys are [2, 0] and [0, 2]. Which key matches better?**
The second. The dot products are 2 and 6.

**2. Why can't a token use the same vector as both its query and its key?**
What a token needs and what it offers are different. With one vector for both, tokens would mostly match others that are like themselves.

## 3
### From scores to a result

We left off with three numbers: how well the query for *it* matched each key.

```
server    3.66
memory    1.14
because   0.02
```

We want to end with **one new vector for "it"**, made mostly from *server.* There are three small moves between here and there, and at the end of them you will be able to read the most famous formula in modern AI.

### Move 1: scale the scores down

A dot product is a sum over all the dimensions. With 2 dimensions the scores are small. **With 128 dimensions, which is typical, you are adding 128 products and the scores get large**, for no reason except the size of the vectors.

That matters because of what comes next, which turns very large scores into an almost all-or-nothing answer. So first, **divide by the square root of the dimension**, written √d.

```
d = 2,  so divide by √2 ≈ 1.41

server    3.66 / 1.41  =  2.59
memory    1.14 / 1.41  =  0.81
because   0.02 / 1.41  =  0.01
```

That is the entire purpose of the `/√d` that appears in the formula: **keeping the scores in a sensible range however wide the vectors are.**

### Move 2: softmax

Now turn the scores into weights. We want them **all positive, adding up to 1, with bigger scores getting bigger shares.** The standard function for that is **softmax**, and it is two operations:

1. Raise *e* to the power of each score, which makes everything positive and stretches the gaps
2. Divide each by the total, which makes them add up to 1

By hand:

```
            score    e^score    ÷ total
server       2.59     13.33     13.33 / 16.59  =  0.80
memory       0.81      2.25      2.25 / 16.59  =  0.14
because      0.01      1.01      1.01 / 16.59  =  0.06
                     ──────                      ────
                      16.59                      1.00
```

**80% server, 14% memory, 6% because.** These are the **attention weights.** They are the answer to *where should "it" look?*

You can now see why move 1 was needed. Had the scores been 36, 11 and 0, softmax would have given *server* 99.999999% and everything else nothing, and **training stalls when the weights are that extreme, because small changes no longer change anything.**

### Move 3: blend the values

Each of the three tokens also has a **value** vector, the thing it passes on. Say:

```
value of server     [ 0.9,  0.1 ]
value of memory     [ 0.2,  0.8 ]
value of because    [ 0.1,  0.1 ]
```

Take the weighted average, using the weights from move 2:

```
  0.80 × [ 0.9, 0.1 ]  =  [ 0.720, 0.080 ]
+ 0.14 × [ 0.2, 0.8 ]  =  [ 0.028, 0.112 ]
+ 0.06 × [ 0.1, 0.1 ]  =  [ 0.006, 0.006 ]
                          ────────────────
      new vector for "it"  [ 0.75,  0.20 ]
```

**Compare the result with the value of *server*: [0.9, 0.1].** It is very close. The position that used to hold a generic *it* now holds something that is mostly *server*, with a trace of *memory.*

That is attention, complete. **Match, normalise, blend.**

### Now read the formula

Every paper and every interview writes it like this:

```
Attention(Q, K, V)  =  softmax( Q Kᵀ / √d ) · V
```

You have already computed every part of it:

| Piece | You did this |
|---|---|
| `Q Kᵀ` | Dot products of the query with every key: 3.66, 1.14, 0.02 |
| `/ √d` | Scaled them down: 2.59, 0.81, 0.01 |
| `softmax(...)` | Turned them into weights: 0.80, 0.14, 0.06 |
| `· V` | Blended the values: [0.75, 0.20] |

The capital letters mean **all the tokens at once.** `Q` is a matrix with one query per row, so this single line computes the new vector for *it*, for *server*, for *crashed* and for every other token simultaneously.

### In code

```python
import numpy as np

def softmax(s):
    e = np.exp(s - s.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)

def attention(Q, K, V):
    d = Q.shape[-1]
    scores  = Q @ K.T / np.sqrt(d)   # who matches whom
    weights = softmax(scores)        # rows sum to 1
    return weights @ V               # blend the values
```

**Three lines of body.** This function, with some engineering around it, is running inside every response you have ever received from a chatbot. (The `- s.max` changes nothing mathematically. It stops `exp` from overflowing on large numbers.)

### See the whole grid

For a full sentence, `weights` is a square table: a row for each token doing the looking and a column for each token being looked at. It is worth picturing:

```
                 looking AT
               The  server  crashed  because   it
  looking  The      ██   ░       ░        ░      ░
  FROM  server      ░    ██      ▓        ░      ░
       crashed      ░    ▓▓      █        ░      ░
       because      ░    ░       ▓        █      ░
            it      ░    ███     ▒        ░      ░

     ██ a lot     ▓ some     ▒ a little     ░ almost none
```

Read a row. **The row for *it* is dark under *server*.** The row for *crashed* is fairly dark under *server* too: the verb has found its subject. **Each row adds up to 1.**

### This is why transformers took over

The callout on this step deserves a moment. Look at the code again and ask: **does computing the new vector for token 5 need the new vector for token 4?**

No. Every row is independent. **All of them are computed at once, as matrix multiplications, which is the one operation a GPU is best at.**

```
RNN         t1 ──▶ t2 ──▶ t3 ──▶ t4 ──▶ ... t2000     2,000 steps, in turn

attention   t1
            t2
            t3        all at once                     1 step
            ...
            t2000
```

A recurrent network reading a 2,000-word document must take 2,000 sequential steps. Attention takes one, very wide. **That difference is what made it feasible to train on trillions of words**, and it is arguably as important as the improvement in quality.

### Reading the diagram

One picture: **attention weights for "it".** It is one row of the grid above. Predict its shape before you look at it closely: which bar is tallest, what the bars sum to and what the row would look like for the second sentence, *because it was malformed.*

### What an interviewer will push on

*"Walk me through scaled dot-product attention, and why divide by √d."* Compute dot products between each query and all keys, divide by the square root of the key dimension, apply softmax per query to get weights summing to one and take the weighted sum of the values. The scaling keeps scores from growing with dimension, which would saturate softmax and give very small gradients.

> **New words**
> - **Softmax:** a function that turns a list of scores into positive weights that sum to 1, favouring the larger scores.
> - **Attention weights:** the softmax output, stating how much each token draws from each other token.
> - **Scaled dot-product attention:** the standard attention operation, `softmax(QKᵀ/√d)·V`.

### Check yourself

**1. After softmax, a token's attention weights over four tokens are 0.6, 0.3 and 0.1 for the first three. What is the fourth?**
0. The weights sum to 1.

**2. Two tokens have weights 0.5 and 0.5, with values [2, 0] and [0, 4]. What is the output?**
[1, 2].

## 4
### One question isn't enough

Read this sentence, and count how many different things you need to know to understand the word **signed**:

> The **lawyer** who the company hired **last year** finally **signed** the **contract**.

- **Who** signed? The lawyer
- **What** was signed? The contract
- **When**, roughly? After a hire last year
- **How**, in tone? *Finally*, so it took too long

Those are four different relationships. **Now think about what a single attention operation produces for *signed*: one set of weights, adding up to 1.** If it puts 80% on *lawyer*, there is only 20% left for *contract*, *finally* and everything else.

One pattern of attention can answer one question well. **Language needs many questions answered at once.**

### So run several

The solution is direct. **Run attention several times in parallel, each with its own `W_Q`, `W_K` and `W_V`.** Each copy is called a **head.**

Because each head has its own matrices, each learns to search for something different:

```
for the word "signed"

head 1   "who did this?"
   The  lawyer  who  the  company  ...  signed  the  contract
         █████

head 2   "what was it done to?"
   The  lawyer  who  the  company  ...  signed  the  contract
                                                     ██████

head 3   "what modifies this?"
   The  lawyer  ...  finally  signed  the  contract
                     ██████

head 4   "what came just before me?"
   The  lawyer  ...  finally  signed  the  contract
                     █████
```

**This is multi-head attention.** It is like sending a contract to a lawyer, an accountant and an engineer at the same time: same document, and each reads it for different things.

### Do heads really specialise?

To a real extent, yes. People who have looked inside trained models have found heads that track which noun a pronoun refers to, heads that link verbs to objects, heads that attend to the previous token and heads that match an opening bracket with its closing one, which matters a lot for code.

Keep a little scepticism with it. **Nobody assigns the roles**, many heads do nothing that has a tidy name and several may do nearly the same thing. The neat labels are descriptions after the fact.

### Putting them back together

Each head produces an output vector for each token. Those are **concatenated**, laid end to end, and then passed through one more learned matrix that mixes them into a single vector.

And there is a nice detail in the sizes. **The heads split the width between them**, so having many of them costs about the same as having one.

```
model width                4,096
number of heads               32
width of each head   4,096 / 32 = 128

                     ┌──▶ head 1   (128) ──┐
  x  (4,096)  ───────┼──▶ head 2   (128) ──┤   concat     × W_O
                     │      ...            ├──▶ (4,096) ──▶ (4,096)
                     └──▶ head 32  (128) ──┘
```

In code, the change from the previous step is mostly reshaping:

```python
def multi_head(x, W_Q, W_K, W_V, W_O, h):
    n, d = x.shape
    split = lambda m: m.reshape(n, h, d // h).swapaxes(0, 1)

    Q, K, V = split(x @ W_Q), split(x @ W_K), split(x @ W_V)
    scores  = Q @ K.swapaxes(1, 2) / np.sqrt(d // h)
    heads   = softmax(scores) @ V               # (h, n, d/h)

    joined = heads.swapaxes(0, 1).reshape(n, d)
    return joined @ W_O
```

It is the same `softmax(QKᵀ/√d)V`, done 32 times at once on narrower vectors.

### The second addition: no peeking

Now something specific to models that **write**, like GPT and Claude. They are trained on one task: **given some text, predict the next token.**

Consider training on the sentence *the capital of Karnataka is Bengaluru.* At the position of **is**, the model has to predict **Bengaluru.**

But attention lets every token look at every other token. **Including the ones after it.** So the position *is* could simply attend to *Bengaluru* and read the answer. The model would reach perfect accuracy in training by copying, and learn nothing at all. **And at the moment of real use, the next word doesn't exist yet.**

It is the leakage problem from the generalisation lesson, built into the architecture.

### The causal mask

The fix is simple: **a token may only attend to itself and the tokens before it.** Before the softmax, every score for a later token is set to minus infinity, and `e` to the power of minus infinity is 0, so those weights come out as exactly zero.

```
                 looking AT
                the  capital  of  Karnataka  is  Bengaluru
  FROM   the     ✓      ✗     ✗       ✗      ✗      ✗
     capital     ✓      ✓     ✗       ✗      ✗      ✗
          of     ✓      ✓     ✓       ✗      ✗      ✗
   Karnataka     ✓      ✓     ✓       ✓      ✗      ✗
          is     ✓      ✓     ✓       ✓      ✓      ✗   ◀── can't see
   Bengaluru     ✓      ✓     ✓       ✓      ✓      ✓       the answer
```

The allowed cells form a triangle. In code it is two lines, inserted before the softmax:

```python
mask = np.triu(np.ones((n, n), dtype=bool), k=1)
scores = np.where(mask, -np.inf, scores)
```

This is called a **causal mask**, causal because information only flows from the past to the future.

There is an elegant consequence. With the mask in place, **a single forward pass over a 2,000-token document gives 2,000 training examples at once**: every position is predicting its own next token, using only what came before it.

### When there is no mask

Not every model should be masked. A model whose job is to **understand** a text that already exists, such as classifying a review or producing an embedding for search, benefits from seeing both directions. In *"the **bank** was steep and muddy"*, the clue for *bank* comes after it.

So: **masked for generating text, unmasked for reading it.** That distinction is the difference between decoder models like GPT and encoder models like BERT, which the next lesson returns to.

### Reading the diagram

**Tokens** fan out to **head 1: coreference**, **head 2: syntax** and on to **head 32: position**, and all of them fan back into **concat + mix.** Then read the two change lines, **1 head → 32 heads** and **+ causal mask**, and give the reason for each in one sentence. Note the ops in the metrics: 3,200 in place of 100, for the same ten tokens.

### What an interviewer will push on

*"Why multiple heads, and what is the causal mask for?"* A single softmax produces one attention pattern per token, and different relations need different patterns, so several heads with their own projections run in parallel over slices of the width. The causal mask blocks attention to later positions so a next-token predictor can't see its target during training, matching how it is used at inference.

> **New words**
> - **Head:** one independent attention computation with its own query, key and value projections.
> - **Multi-head attention:** several heads run in parallel, with their outputs concatenated and projected.
> - **Causal mask:** a mask that prevents each token from attending to tokens that come after it.

### Check yourself

**1. A model has width 2,048 and 16 heads. How wide is each head?**
128.

**2. What would happen if you trained a next-token predictor without the causal mask?**
It would learn to copy the next token from the input, scoring very well in training and being useless for generation, where that token doesn't exist.

## 5
### Count the pairs

Attention has one serious weakness, and you can derive it yourself with no maths beyond counting.

**Every token compares itself with every other token.** So how many comparisons is that?

```
tokens     comparisons
    10            100
   100         10,000
 1,000      1,000,000
10,000    100,000,000
```

It is `n × n`. **Make the input 10 times longer and the work goes up 100 times.** This is what people mean when they say that attention is **quadratic**, or `O(n²)`.

### In units you can feel

Put real document sizes on it:

| You paste in | Roughly | Comparisons, per head, per layer |
|---|---:|---:|
| A short email | 1,000 tokens | **1 million** |
| A long report | 10,000 tokens | **100 million** |
| A novel | 100,000 tokens | **10 billion** |
| A large codebase | 1,000,000 tokens | **1 trillion** |

And that is per head, per layer. A model with 32 heads and 80 layers multiplies every cell in that column by 2,560.

This single fact explains several things you may have noticed as a user:

- **Why models have a context limit at all**
- Why a question about a long PDF takes much longer to **start** answering
- Why long-context requests cost more
- Why coding tools are careful about which files they put into the prompt

### It is memory as well as time

Work out what it would take to simply **hold** the grid of attention weights for 100,000 tokens, at 2 bytes each:

```
100,000 × 100,000 × 2 bytes  =  20 GB
```

**20 GB, for one head in one layer.** A whole high-end GPU has 80. Naively, long context would be impossible, and the field has developed four main answers. You should be able to name them and say what each buys.

### 1. FlashAttention: don't write the grid down

Look at that 20 GB again. **Nobody actually wants the grid.** It is an intermediate result, on the way to the output vectors.

FlashAttention computes attention **in small tiles**, keeping each tile in the GPU's small, very fast memory, combining the results as it goes **and never storing the full grid at all.**

- **Same answer, exactly**
- **Memory falls from n² to roughly n**
- Much faster, because moving data in and out of GPU memory was the real bottleneck
- **The number of comparisons is still n²**

It is now standard. You get it by default in most frameworks.

### 2. Sliding-window and sparse attention: don't compare everything

The next idea reduces the comparisons themselves. **Let each token attend only to a window of recent tokens**, say the last 4,000, sometimes with a few special positions that everybody can see.

```
full attention            sliding window

  ■                         ■
  ■ ■                       ■ ■
  ■ ■ ■                     ■ ■ ■
  ■ ■ ■ ■                     ■ ■ ■
  ■ ■ ■ ■ ■                     ■ ■ ■
  ■ ■ ■ ■ ■ ■                     ■ ■ ■

  grows as n²               grows as n × window
```

The cost becomes linear in length. **The price is real**: a token can no longer look directly at something far outside its window, though information can still travel across several layers. Models often mix the two, with most layers windowed and some full.

### 3. The KV cache: don't recompute the past

This one is about **generating** text, and it is the most important for anyone designing a product.

A model writes one token at a time. To produce token 1,001, the new token's query must be compared with the keys of all 1,000 before it. **But those 1,000 keys and values are the same ones that were computed for token 1,000, and for 999.** Recomputing them every step would be absurd.

So they are kept in memory. That store is the **KV cache.**

```
without the cache               with the cache

step 1001  compute 1,001 K,V    step 1001  compute 1 K,V, reuse 1,000
step 1002  compute 1,002 K,V    step 1002  compute 1 K,V, reuse 1,001
step 1003  compute 1,003 K,V    step 1003  compute 1 K,V, reuse 1,002
```

It makes generation vastly faster. **And it creates a new cost: the cache itself takes GPU memory, and grows with every token.**

```
a 70B-class model, per token of context    ~0.3 MB
one conversation at 32,000 tokens          ~10 GB
fifty users at once                        ~500 GB
```

That last line is why **the number of users a GPU can serve at once is often limited by KV cache memory**, and why inference engineering cares so much about it. It has a lesson of its own.

### 4. Don't send it in the first place

The fourth answer isn't a model technique at all, and in product design it is often the best one. **If the user's question needs three paragraphs from a 500-page manual, retrieve the three paragraphs and send those.**

```
paste the whole manual     400,000 tokens   160 billion comparisons
retrieve the top 5 chunks    3,000 tokens     9 million comparisons
```

**Nearly 18,000 times less work**, and often a better answer, since the model isn't distracted. That is retrieval-augmented generation, and it has a module to itself in the AI System Design course.

### Side by side

| Technique | Cuts | Exact? | You'd mention it for |
|---|---|:---:|---|
| **FlashAttention** | Memory, and time | **Yes** | Training and serving, by default |
| **Sliding window / sparse** | Comparisons, to about linear | No | Very long documents |
| **KV cache** | **Recomputation while generating** | **Yes** | **Any chat or generation service** |
| **Retrieval** | **The input itself** | No | **Question answering over large corpora** |

### What to say

The callout on this step is direct advice for interviews. Whenever long context comes up, in a chat product, a coding assistant or document Q&A, **say two things**:

1. **Attention compute grows with the square of the context length**, which drives time to first token
2. **The KV cache grows linearly with context length, per user**, which drives GPU memory and therefore how many users fit on a machine

Those two sentences will carry you through most of the follow-up questions.

### The whole answer, in one minute

> "Attention rewrites each token's vector using the other tokens. Every token is projected into a query, a key and a value. A token's query is matched against all keys by dot product, scaled by root d and passed through softmax, and the output is the weighted sum of the values. Several heads do this in parallel to capture different relations, and generative models add a causal mask. It parallelises very well on GPUs, but it's quadratic in sequence length, so we use FlashAttention, a KV cache while generating and retrieval to keep the context short."

### Reading the diagram

Three boxes: **1k, 10k and 100k tokens.** Say the number of comparisons for each before looking it up, and then the ratio between the first and the last. **The input grew by 100 times and the work by 10,000.** If that ratio comes to you instantly, you have the step.

### What an interviewer will push on

*"A customer wants to send 500-page contracts to our LLM feature. What are the implications?"* Around a few hundred thousand tokens means very high prefill compute, since attention is quadratic, so slow time to first token and high cost, plus many gigabytes of KV cache per request, which limits concurrency. I'd retrieve relevant sections where the task allows, cache the prefix for repeated questions and reserve full-context calls for tasks that need the whole document.

> **New words**
> - **O(n²), quadratic:** cost that grows with the square of the input size.
> - **FlashAttention:** an exact implementation of attention that avoids materialising the full weight matrix in memory.
> - **KV cache:** the stored keys and values of past tokens, reused when generating each new token.
> - **Time to first token:** the delay between sending a request and receiving the first token of the response.

### Check yourself

**1. A prompt grows from 5,000 to 20,000 tokens. By roughly what factor does the attention computation grow?**
By 16, since the length grew 4 times and the cost goes with the square.

**2. If a model's KV cache takes 0.3 MB per token, how much does a 100,000-token conversation need?**
About 30 GB.

**3. Does FlashAttention remove the quadratic number of comparisons?**
No. It computes the same comparisons in tiles without storing the full grid, which cuts memory and data movement.
