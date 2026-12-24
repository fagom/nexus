## 1
### What goes into the machine

When you type a message to ChatGPT or Claude, a **transformer** reads it and writes the reply. This lesson follows a single short input, **"Scale the cache"**, through the whole architecture: how it gets in, what happens to it in the middle and how a word comes out.

The first thing to deal with is that **a neural network can only do arithmetic.** It has no idea what a letter is. So before any intelligence happens, text has to become numbers, in three moves.

### Move 1: split it into tokens

The text is cut into pieces called **tokens.** A token is a common word or a chunk of a less common one.

```
"Scale the cache"   →   ["Scale", " the", " cache"]
```

Notice that the spaces belong to the words that follow them. And notice that a rarer word would have been split:

```
"Rescaling memcached"  →  ["Res", "caling", " mem", "cached"]
```

How the cuts are decided is the subject of the tokenization lesson. For now: **a program called the tokenizer does it, the same way every time.**

### Move 2: tokens become ids

The model has a fixed **vocabulary**, a numbered list of every token it knows, typically around 100,000 of them. Each token is replaced by its number.

```
"Scale"    →   8421
" the"     →    279
" cache"   →   6636
```

So the entire input is now **`[8421, 279, 6636]`.** Three integers.

Those integers have no meaning as numbers. 6636 is not bigger than 279 in any useful sense. **They are row numbers**, which is what the next move uses them for.

### Move 3: ids become vectors

Inside the model is a large table with **one row per vocabulary entry**, and each row is a vector: an embedding. The id is used to pull out its row.

```
embedding table   (100,000 rows × 4,096 columns)

row    279   [ 0.02, -0.31,  0.08, ...  4,096 numbers ]   " the"
...
row   6636   [ 0.77,  0.12, -0.45, ...  4,096 numbers ]   " cache"
...
row   8421   [-0.19,  0.54,  0.33, ...  4,096 numbers ]   "Scale"
```

```python
ids = tokenizer.encode("Scale the cache")   # [8421, 279, 6636]
x   = embedding_table[ids]
x.shape                                     # (3, 4096)
```

That is all an embedding layer is: **an array lookup.** The values in the table are weights, learned during training like everything else, so tokens that are used similarly have ended up with similar rows.

This table is not small. 100,000 × 4,096 is **about 400 million parameters**, before the model has done anything.

### Move 4: tell it the order

There is a problem, and it is not obvious until you think about how attention works. **Attention treats its input as a set.** Each token compares itself with all the others, and nothing in that comparison knows who came first.

So without doing something, these two are identical to the model:

```
"the dog bit the man"
"the man bit the dog"
```

Same tokens, different order, very different day for the man. **Position has to be put into the input somehow.**

There have been several ways:

| Method | Idea | Used by |
|---|---|---|
| **Learned positions** | A second lookup table: add the vector for "position 0", "position 1" and so on | GPT-2 |
| **Sinusoidal** | Add a fixed pattern of sines and cosines that differs per position | The original 2017 paper |
| **RoPE** | **Rotate** each token's query and key vectors by an angle that depends on its position | **Llama and most current models** |

The idea behind **RoPE**, rotary position embedding, is worth one picture. Imagine each vector as the hand of a clock. **Turn it a little for the first token, a little more for the second and so on.**

```
position 0     position 1     position 2
    ↑              ↗              →
    │             ╱               
    ●            ●               ●──
```

When two tokens later compare themselves with a dot product, **the result depends on the angle between them, which reflects how far apart they are.** So the model gets *relative* position for free: *the word three back* means the same thing at position 10 as at position 10,000.

(Strictly, RoPE is applied inside each attention layer and not once at the input. The diagram folds it into this stage, which is the right mental picture.)

### What we have now

After these moves, the text has become **a matrix: one row per token and one column per dimension.**

```
                    4,096 columns
              ◀────────────────────▶
            ┌────────────────────────┐
  "Scale"   │ -0.19   0.54   0.33 ...│   ▲
  " the"    │  0.02  -0.31   0.08 ...│   │  3 rows
  " cache"  │  0.77   0.12  -0.45 ...│   ▼
            └────────────────────────┘
```

**3 × 4,096.** A 2,000-token prompt would be 2,000 × 4,096. And here is the fact that makes the rest of the architecture easy to hold in your head:

> **The matrix keeps this exact shape all the way through the model.** Every layer takes in one row per token and gives back one row per token, the same width. Only the numbers change.

The width, 4,096 here, is called **d_model**, and it is one of the two or three numbers that define a model's size.

### Reading the diagram

Four boxes, left to right. **"Scale the cache"** goes into the **tokenizer**, which produces `[8421, 279, 6636]`. Those go into **embeddings + position**, and out comes a block of **3 × 4096.** Say aloud what each arrow is carrying: text, then integers, then vectors. From the right edge of this diagram onwards, **there is no text anywhere in the model until the very end.**

### What an interviewer will push on

*"What happens to a prompt before the first transformer layer?"* It is tokenised into subword ids, each id is looked up in a learned embedding table to get a vector and positional information is added, typically as rotary embeddings applied to queries and keys, because attention on its own has no notion of order. The result is a sequence-length by d_model matrix.

> **New words**
> - **Token / vocabulary:** a unit of text the model reads / the fixed set of all tokens it knows.
> - **Embedding table:** a learned matrix with one vector per vocabulary entry.
> - **d_model:** the width of the vector representing each token inside the model.
> - **RoPE:** rotary position embedding, which encodes position by rotating query and key vectors.

### Check yourself

**1. A model has a vocabulary of 50,000 and d_model of 2,048. How many parameters are in its embedding table?**
About 102 million.

**2. Why does a transformer need positional information when an RNN doesn't?**
An RNN reads tokens in order, so order is built in. Attention compares all tokens with each other symmetrically and would otherwise see the input as an unordered set.

## 2
### One block, opened up

The bulk of a transformer is a single unit, called a **block**, repeated many times. **If you understand one block, you understand the model.** And a block is only two ideas with some plumbing around them.

The two ideas are easy to say:

1. **Tokens talk to each other.** That is attention
2. **Then each token thinks on its own.** That is a small neural network called the feed-forward layer

A useful picture is a team working on a document. **First there is a meeting**, where people exchange what they know. **Then everyone goes back to their desk** and works on their own part with what they heard. Then another meeting.

### Sub-layer 1: self-attention

You built this in the attention lesson. Each token forms a query, a key and a value, looks at the others and takes a weighted blend of their values.

```
before    "Scale"   "the"   "cache"
             │        │        │
             └────────┼────────┘      everyone looks at everyone
             ┌────────┼────────┐      (or everyone earlier)
             ▼        ▼        ▼
after     "Scale"   "the"   "cache"
          now knows          now knows it is
          what is being      the object of
          scaled             "Scale"
```

It is called **self**-attention because the tokens attend to other tokens in the same sequence. **This is the only place in the whole block where information moves between positions.**

### Sub-layer 2: the feed-forward network

After attention, each token has gathered context. Now it is processed, **and this part is done to each token completely independently.** It is an ordinary two-layer network of the kind from the neural networks lesson:

```python
def feed_forward(x):
    h = gelu(x @ W1)      # 4,096 → 16,384   widen
    return h @ W2         # 16,384 → 4,096   narrow again
```

Expand to about four times the width, apply a non-linearity, contract back.

What is it for? A helpful way to think of it is as **a very large set of "if you see this, add that" rules.** Each of the 16,384 hidden units is a detector: *this token looks like a programming language name*, *this looks like the end of a date.* When a detector fires, its row of `W2` is added to the token.

There is good evidence that **much of what a model knows as fact is stored here.** When a model completes *"the capital of Karnataka is"*, attention gathers *capital* and *Karnataka*, and the association with *Bengaluru* is substantially in these weights.

It is also where most of the parameters are:

```
per block, d_model = 4,096

attention       4 matrices of 4,096 × 4,096    =   67M   (1/3)
feed-forward    2 matrices of 4,096 × 16,384   =  134M   (2/3)
                                                 ─────
                                                 ~200M
```

**About two thirds of a transformer is feed-forward weights**, which surprises people who think of it as "the attention model".

### Plumbing 1: the residual connection

Now a detail that looks trivial and without which deep models don't train at all. **The output of each sub-layer is added to its input.** It doesn't replace it.

```python
x = x + attention(x)        # not  x = attention(x)
x = x + feed_forward(x)     # not  x = feed_forward(x)
```

That `x +` is a **residual connection**, and it does two things.

**It means a layer only has to learn an adjustment.** Compare editing a document with tracked changes against retyping the whole thing from memory at every review. A layer that has nothing useful to add can output zero, and the token passes through untouched.

**And it gives gradients a direct road back.** Recall vanishing gradients: blame shrinks as it is multiplied back through many layers. With residuals, there is a path from the last layer to the first that involves only additions, **so the signal arrives at layer 1 intact.** This is what makes 80 layers possible.

People call the running sum the **residual stream**, and it is a good mental image: a main line carrying each token's vector up through the model, with every sub-layer reading from it and writing a contribution back.

### Plumbing 2: normalisation

Keep adding things to a vector over 160 sub-layers and its numbers can grow very large or drift. So **before each sub-layer, the vector is rescaled to a standard size.** That is layer normalisation, or a cheaper variant called RMSNorm.

```python
def rms_norm(x, g):
    scale = np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-6)
    return x / scale * g        # g is learned
```

It is housekeeping: it keeps every layer's input in the range it expects, which keeps training stable.

### The whole block

Put the four pieces together and here is a modern transformer block, complete:

```python
def block(x):
    x = x + attention(norm1(x))       # tokens talk
    x = x + feed_forward(norm2(x))    # each token thinks
    return x
```

**Two lines.** Read them aloud: *normalise, attend, add back. Normalise, think, add back.* The shape in is the shape out, `(tokens, 4096)`, **which is exactly what allows you to stack it.**

```
         x
         │ ─────────────┐
         ▼              │
       norm             │  residual
         │              │
   self-attention       │
         │              │
         ⊕ ◀────────────┘
         │ ─────────────┐
         ▼              │
       norm             │  residual
         │              │
   feed-forward         │
         │              │
         ⊕ ◀────────────┘
         ▼
```

### What would break without each part

A good way to check that you understand a design is to delete things from it:

| Remove | What happens |
|---|---|
| **Attention** | Tokens never exchange information. *it* can never find *server* |
| **Feed-forward** | Context is mixed, with far less capacity to process it or recall facts |
| **The non-linearity** inside it | The two matrices collapse into one linear map |
| **Residuals** | A deep stack won't train. Gradients vanish |
| **Normalisation** | Training becomes unstable and tends to diverge |

### Reading the diagram

Follow `x` from the left: **norm**, then **self-attention**, then an arrow marked **+ x**, then **norm** again, then **feed-forward.** Find the edge labelled **residual**, which goes around. **Trace the two different routes a number can take from the input to the output**: through a sub-layer, or straight past it. The second route is the one that makes depth work.

### What an interviewer will push on

*"Describe a transformer block."* Two sub-layers, each with pre-normalisation and a residual connection. Multi-head self-attention mixes information across positions, and a position-wise feed-forward network, usually about 4× wider, transforms each token independently and holds most of the parameters. Input and output have the same shape, so blocks stack.

> **New words**
> - **Self-attention:** attention in which tokens attend to other tokens of the same sequence.
> - **Feed-forward network (FFN):** a two-layer network applied to each token independently.
> - **Residual connection:** adding a sub-layer's input to its output.
> - **Layer normalisation:** rescaling a token's vector to a standard magnitude to stabilise training.

### Check yourself

**1. Which part of a transformer block moves information from one token to another?**
Only the self-attention sub-layer. The feed-forward network and normalisation act on each token separately.

**2. A block has d_model 1,024 and a feed-forward width of 4,096. Roughly how many parameters are in the feed-forward network?**
About 8.4 million: two matrices of 1,024 × 4,096.

## 3
### Now do it eighty times

You have a block that takes a matrix of token vectors and returns a better one of the same shape. **A large language model is that block, stacked.**

```
  embeddings          (tokens × 8,192)
      │
  ┌───▼────┐
  │ block 1│
  └───┬────┘
  ┌───▼────┐
  │ block 2│
  └───┬────┘
      ⋮            each with its own weights,
  ┌───▼────┐       all the same shape
  │block 80│
  └───┬────┘
      ▼
  next-token probabilities
```

The blocks are identical in structure and **each has its own learned weights.** Block 3 and block 60 do quite different things.

### Why more than one?

Because understanding is built in stages, **and each stage needs the previous one's output.** Take the sentence:

> The bank by the river where we fished as kids has flooded again

Follow the token **bank** upward. What follows is a simplification, and it has the right flavour, matching what researchers find when they probe these models:

| Around | What the vector for "bank" now encodes |
|:---:|---|
| Embedding | The word *bank*, any meaning |
| Early layers | A noun, the subject, preceded by *the* |
| Middle layers | **A riverbank**, because *river* and *fished* have been attended to |
| Later layers | A place with childhood associations, currently flooded |
| Final layers | Whatever is most useful for predicting the next token |

You could not do the fourth row without the third, because **you can't reason about a flooded riverbank until you have worked out that it is a riverbank.** Each layer refines every token using what the layers below have already established. That is what depth buys.

### Where the billions come from

You can now compute the size of a famous model on the back of an envelope. Take something in the class of Llama 70B:

```
layers       80
d_model      8,192

per block
  attention        ~  0.15B   (with shared key/value heads)
  feed-forward     ~  0.70B
                   ────────
                   ~  0.85B

80 blocks          ~ 68B
embeddings + head  ~  2B
                   ────────
                   ~ 70B parameters
```

**"A 70B model" is eighty of the blocks from the previous step, 8,192 wide.** Nothing else is hiding in there.

A rule of thumb falls out, useful in interviews: for a standard transformer, **parameters ≈ 12 × layers × d_model²**, ignoring embeddings. Note the square: **doubling the width quadruples the model, while doubling the depth only doubles it.**

### Getting a word out

At the top of the stack, we still have vectors: 8,192 numbers per token. We want text. Three small steps.

**1. Take the last token's vector.** To predict what comes after *"the capital of Karnataka is"*, we look at the final position, `is`, which has attended to everything before it.

**2. Score every word in the vocabulary.** Multiply that vector by one last matrix, of shape 8,192 × 100,000. Out come **100,000 numbers, one per token in the vocabulary.** These raw scores are called **logits.**

```
token          logit
" Bengaluru"   14.2
" Bangalore"   12.9
" Mysuru"       8.1
" a"            6.4
" banana"      -3.7
... 99,995 more
```

**3. Softmax them into probabilities**, the same function as in attention:

```
" Bengaluru"   0.76
" Bangalore"   0.21
" Mysuru"      0.002
" a"           0.0004
" banana"      0.000000...
```

**And that is the entire output of a large language model: a probability for every possible next token.** It does not produce sentences. It produces this list. A sentence comes from doing it repeatedly, which is step 5.

### In code, end to end

The full forward pass of a GPT-style model fits on a napkin:

```python
def model(ids):
    x = embed[ids]                 # ids → vectors
    for block in blocks:           # 80 times
        x = block(x)
    x = final_norm(x)
    logits = x @ unembed           # vectors → scores
    return softmax(logits[-1])     # next-token probs
```

Seven lines, and you have met every one of them. It is worth pausing on that. **The capability of these systems does not come from a complicated architecture.** It comes from this simple one, at enormous scale, trained on an enormous amount of text.

### What training does with it

The connection back to the training loop lesson, in three lines:

1. Take a sentence from the training data and run it through
2. **At each position, look at the probability the model gave to the token that actually came next.** The loss is minus its logarithm, the cross-entropy you computed for spam
3. Backpropagate through all 80 blocks and nudge all 70 billion weights

If the text said *Bengaluru* and the model gave it 0.76, the loss is 0.27 and little changes. If it gave it 0.001, the loss is 6.9 and the weights move. **Repeat over about 15 trillion tokens.** That is pretraining.

### What it costs to run

Two numbers you can derive now, which come up constantly:

- **Memory to hold it**: 70 billion parameters × 2 bytes each, in 16-bit, is **140 GB.** More than one 80 GB GPU, so it is split across at least two
- **Compute per token**: roughly **2 operations per parameter**, a multiply and an add, so about **140 billion operations for every single token it writes**

The second explains why serving these models is an engineering discipline of its own, and why smaller models are so attractive when they are good enough.

### Reading the diagram

**Embeddings** enter **block 1**, then **block 2 …**, then **block 80** and finally **next-token probs.** Point at each arrow and say the shape of what is travelling along it. **The answer is the same for all of them except the last**, and saying why the last one differs is a good test that you have the step.

### What an interviewer will push on

*"Roughly how much memory does a 70B model need to serve, and what is its output?"* About 140 GB for the weights in 16-bit, before the KV cache, so multiple GPUs or quantisation. Its output for a given input is a vector of logits over the vocabulary at the last position, which softmax turns into a probability distribution over the next token.

> **New words**
> - **Logits:** the raw scores a model produces for each vocabulary token, before softmax.
> - **Unembedding (output head):** the final matrix that maps a token's vector to logits.
> - **Forward pass:** one run of an input through all the layers to produce an output.

### Check yourself

**1. Using parameters ≈ 12 × layers × d_model², roughly how big is a model with 32 layers and d_model 4,096?**
12 × 32 × 16.8 million ≈ 6.4 billion.

**2. A model has a vocabulary of 128,000 tokens. How many numbers does it output to predict one next token?**
128,000: one logit per token in the vocabulary.

## 4
### Three ways to wire it

The 2017 paper that introduced the transformer was about translation: English in, German out. In the years since, the architecture has split into three families, **and they differ in one question: who is allowed to look at whom.**

The names come up constantly, *encoder-only, decoder-only, encoder-decoder*, and they are easy once that question is in your head.

### 1. Encoder-only: read everything, both ways

You are handed a completed restaurant review and asked: **is this positive or negative?**

> *The waiter was lovely and the view was spectacular, **but I have never eaten anything worse.***

To judge this, you want to read the whole thing. The end changes the meaning of the beginning. **There is nothing to hide, because nothing is being predicted.**

So in an encoder, **every token attends to every other token, before and after.**

```
  The   food   was   not   good
   ●─────●──────●─────●─────●
   └─────┴──────┴─────┴─────┘      everyone sees everyone
   
  "good" can see "not". "not" can see "food".
```

It is trained by **hiding words and filling them in**: *the food was [MASK] good.* The best-known model is **BERT.**

- **Good at**: classification, extracting names, **producing embeddings for search**, reranking search results
- **Cannot**: write you a paragraph
- **Size in practice**: often small, 100 to 500 million parameters. Fast and cheap

### 2. Decoder-only: read the past, write the future

Now a different task. **Finish this:**

> *The train to Chennai was delayed because*

You are writing, left to right. **At the moment you choose a word, the words after it don't exist.** So the model must not be allowed to see them in training either, or it would learn to copy. This is the **causal mask** from the attention lesson.

```
  The   train   was   delayed   because
   ●
   ●─────●
   ●─────●──────●
   ●─────●──────●────────●
   ●─────●──────●────────●────────●

  each token sees itself and everything before it
```

It is trained on one task: **predict the next token.** This is **GPT, Claude, Llama, Mistral** and essentially every chat model you have used.

- **Good at**: writing, conversation, code, reasoning **and, it turned out, nearly everything else**, because most tasks can be phrased as *continue this text*
- **Weaker at**: being cheap. A small encoder will classify reviews for a fraction of the cost

### 3. Encoder-decoder: read one thing, write another

The original design, and still the most natural picture for translation. There is a **source** that is complete and a **target** that is being written.

So use both halves. **An encoder reads the source in both directions. A decoder writes the output left to right, and at each layer also looks across at the encoder's output.**

```
    ENCODER                        DECODER
  reads both ways               writes left to right

  I   am   hungry              Ich   habe   ___
  ●────●────●                   ●─────●
  └────┴────┘                         │
        │                             │
        └────── cross-attention ──────┘
                "what in the source
                 matters right now?"
```

That bridge is called **cross-attention**: the queries come from the decoder, and the keys and values from the encoder. Known models: **T5**, and **Whisper** for speech to text, where the encoder reads audio and the decoder writes the transcript.

- **Good at**: translation, summarising a fixed input, speech recognition
- **Less common now** for general use, because a decoder-only model can simply be given the source as the start of its prompt

### Side by side

| | **Encoder-only** | **Decoder-only** | **Encoder-decoder** |
|---|---|---|---|
| A token can see | **Both directions** | **Only the past** | Source: both. Output: past + source |
| Trained to | Fill in blanks | **Predict the next token** | Produce a target from a source |
| Produces | A representation | **Text** | Text |
| Examples | BERT | **GPT, Claude, Llama** | T5, Whisper |
| Natural for | Classify, embed, rerank | **Chat, code, writing** | Translate, transcribe |

### Why decoder-only won

It is a fair question, since on paper encoder-decoder looks more capable. Three reasons, and they are worth having:

1. **The training data is free and endless.** Next-token prediction needs no pairs. Any text on the internet is training data
2. **One interface does every task.** Translation is *"Translate to German: I am hungry →".* Classification is *"Is this review positive? Answer yes or no:".* **No new head or architecture per task**, which is what made general assistants possible
3. **It serves efficiently.** With a causal mask, the keys and values of earlier tokens never change, so they can be cached and reused while generating. That is the KV cache, and it is the subject of the next step

### Choosing in a design

This is where the distinction earns money. Suppose you are asked to design features for a shopping app:

| Feature | Reach for | Because |
|---|---|---|
| Semantic search over 2M products | **An encoder** embedding model | You need vectors, cheaply, in bulk |
| Re-order the top 50 search results | **An encoder** reranker | Scoring a query and a document together, in milliseconds |
| Flag abusive reviews, 3M a day | **A small encoder**, fine-tuned | Classification at volume. An LLM call per review would cost far more |
| *"Ask a question about this product"* | **A decoder-only LLM** | Open-ended text out |
| Voice search in Kannada | **Encoder-decoder** for speech | Audio in, text out |

**A good AI system design often uses all three.** Proposing a frontier LLM for the third row is one of the more common ways to lose points on cost.

### Reading the diagram

Three boxes: **encoder-only, decoder-only, encoder-decoder.** For each, draw the attention grid in your head: a full square, a triangle and a square plus a bridge. Then place this task in one of them: *detect whether a support ticket is in Hindi or English, on 500,000 tickets a day.*

### What an interviewer will push on

*"What's the difference between BERT and GPT, and when would you use each?"* BERT is encoder-only with bidirectional attention, trained by masked-token prediction, so it suits classification, embeddings and reranking. GPT is decoder-only with causal attention, trained on next-token prediction, so it generates text. I'd use a small encoder for high-volume understanding tasks and a decoder where open-ended output is needed.

> **New words**
> - **Encoder:** a transformer stack in which every token attends to all tokens in the input.
> - **Decoder:** a transformer stack with causal attention, used to generate text left to right.
> - **Cross-attention:** attention in which queries come from one sequence and keys and values from another.

### Check yourself

**1. Which family would you use to produce embeddings for one million documents?**
An encoder-only model. You need a representation of each document and no generated text.

**2. Why does next-token prediction scale so well as a training objective?**
The correct answer is already in the text, so any text can be used as training data with no labelling.

## 5
### How a paragraph comes out

We established something slightly surprising in step 3: **the model outputs a probability for the next token, and nothing more.** So how do you get a 300-word answer?

**By running it 400 times.**

### The loop

You send: *The capital of Karnataka is*

```
pass 1   in:  The capital of Karnataka is
         out: " Bengaluru"

pass 2   in:  The capital of Karnataka is Bengaluru
         out: ","

pass 3   in:  The capital of Karnataka is Bengaluru,
         out: " formerly"

pass 4   in:  The capital of Karnataka is Bengaluru, formerly
         out: " known"

...until the model outputs a special <end> token
```

Each output is **appended to the input** and the whole thing is run again. This is called **autoregressive** generation, and it is why chat responses appear word by word. **That typing effect is not an animation. It is the model actually producing them one at a time.**

In code:

```python
def generate(ids, max_new=500):
    for _ in range(max_new):
        probs = model(ids)              # one forward pass
        nxt   = sample(probs)           # pick a token
        if nxt == END:
            break
        ids.append(nxt)                 # feed it back
        yield nxt                       # stream it out
```

(`sample` chooses from the probabilities. Sometimes you take the top one and sometimes you allow some randomness, which is what the *temperature* setting controls, in its own lesson.)

### This would be terribly slow

Look at pass 400. Its input is the prompt plus 399 tokens. **Done naively, it reprocesses all of them, through 80 layers, to produce one more token.** And pass 399 just did nearly all of the same work.

```
naive, for a 2,000-token prompt and 400 output tokens

pass   1    process 2,000 tokens
pass   2    process 2,001
pass   3    process 2,002
...
pass 400    process 2,399
            ──────────────
            ~880,000 token-passes, to write 400 tokens
```

### The KV cache

The way out comes from looking at what actually changes. In attention, the new token needs the **keys and values** of all earlier tokens. And because of the causal mask, **an earlier token never looks at anything after it, so its keys and values never change.** Appending *formerly* doesn't alter a single number computed for *Karnataka.*

So compute them once and keep them.

```
with a KV cache

pass   1    process 2,000 tokens, SAVE their keys and values
pass   2    process 1 new token, attend to the saved ones
pass   3    process 1 new token, attend to the saved ones
...
pass 400    process 1 new token, attend to the saved ones
            ──────────────
            ~2,400 token-passes
```

**Over 300 times less work.** No production LLM service runs without it.

The price is memory: the cache holds a key and a value for every token, in every layer, **and grows with each token generated, separately for every user.**

### Two phases, with opposite personalities

Look at that table again and you will see that there are two quite different activities in it. They have names, **and nearly all of LLM serving design follows from the difference between them.**

**Prefill** is pass 1: reading the prompt. All 2,000 tokens are known, so they are processed **in parallel**, in big matrix multiplications. The GPU's arithmetic units are fully busy. It is **compute-bound.**

**Decode** is every pass after that: writing, one token at a time. Each pass does very little arithmetic, **but to do it, the GPU must read all the model's weights out of memory**, 140 GB for a 70B model, plus the cache. It spends most of its time waiting for data to arrive. It is **memory-bandwidth-bound.**

| | **Prefill** | **Decode** |
|---|---|---|
| Doing | Reading the prompt | Writing the answer |
| Tokens at once | **All of them** | **One** |
| Limited by | **Compute** | **Memory bandwidth** |
| Happens | Once per request | Once per output token |
| The user feels it as | **The pause before anything appears** | **How fast the words stream** |
| Gets worse with | **A longer prompt** | **A longer answer** |

### The two numbers a user experiences

That table gives you the two latency metrics for any LLM product:

- **Time to first token**, TTFT: set by prefill
- **Tokens per second**: set by decode

And then you can estimate a response. Say prefill takes 0.6 s for a 2,000-token prompt and decode runs at 50 tokens a second:

```
300-token answer

time to first token         0.6 s
generate 300 tokens   300 / 50 = 6.0 s
                              ─────
total                         6.6 s
```

**Notice which part dominates: the output length.** This has direct product consequences:

- *Users complain that it takes ages to start answering* → it's prefill. **Shorten the prompt**, or cache the unchanging part of it
- *It starts quickly and takes forever to finish* → it's decode. **Ask for shorter answers**, or use a smaller model
- *It feels slow* → **stream the tokens.** A 6.6-second response that starts showing text at 0.6 seconds feels fast, and the same response shown at the end feels broken

### Serving many people at once

One last consequence, since it shapes the economics. During decode, the GPU reads 140 GB of weights to produce **one token for one user.** But having read them, **it could compute the next token for 50 users with almost no extra reading.**

So inference servers **batch** requests from many users into each pass, and throughput rises dramatically. What limits the batch is usually the KV caches fitting in memory. The *Serving Models* module of the AI System Design course picks up that thread.

### The whole answer, in one minute

> "A transformer tokenises text, looks up an embedding per token and adds positional information. It then applies a stack of identical blocks, each with self-attention to mix information across tokens and a feed-forward network applied per token, with residuals and normalisation. The final vector is projected to logits over the vocabulary, giving next-token probabilities. Generation samples a token, appends it and repeats, with a KV cache so past tokens aren't recomputed. Serving splits into a compute-bound prefill that sets time to first token and a bandwidth-bound decode that sets tokens per second."

### Reading the diagram

A **prompt of 2,000 tokens** goes into the **model**, which fills a **KV cache** that grows with every token, and emits **token → token → token**, with an arrow back into the model labelled **append & repeat.** Walk it through for a 300-token answer: how many times is the loop arrow taken, and how big is the cache, in tokens, at the end?

### What an interviewer will push on

*"Design the serving path for a chat feature. What determines latency?"* Time to first token is dominated by prefill, so prompt length, queueing and prefix caching matter. Total time is dominated by decode, so output length and tokens per second matter. I'd stream responses, batch requests on the GPU, size for KV cache memory per concurrent user and track TTFT and tokens per second separately.

> **New words**
> - **Autoregressive generation:** producing output one token at a time, feeding each token back in as input.
> - **Prefill:** the pass that processes the whole prompt before the first output token.
> - **Decode:** the sequence of passes that generate output tokens one at a time.
> - **TTFT:** time to first token.

### Check yourself

**1. Prefill takes 1.2 s and decode runs at 40 tokens per second. How long does a 200-token answer take in total?**
About 6.2 seconds.

**2. Why can keys and values of earlier tokens be cached in a decoder-only model?**
With a causal mask, earlier tokens never attend to later ones, so adding new tokens doesn't change anything that was computed for them.

**3. Users say responses start instantly and then crawl. Which phase would you investigate?**
Decode. Look at tokens per second, batch size and load, and at whether answers are longer than they need to be.
