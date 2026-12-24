## 1
### A committee of one

"Neural network" is a grand name for something built out of a very small part. This lesson builds one from that part, and by the end the phrase *a 70-billion-parameter model* should mean something precise to you.

Start with a decision you make yourself: **is this email spam?** You glance at a few things and weigh them up:

- *There's a link.* Slightly suspicious
- *Seven exclamation marks.* Quite suspicious
- *The sender has been emailing me for six years.* **Very reassuring**

You combined three pieces of evidence, giving some more weight than others and letting some count against. **That is all a neuron does.**

### The same thing as arithmetic

Write the evidence as numbers, the **inputs**:

```
x1  has a link            1
x2  exclamation marks     7
x3  sender age, in years  6
```

Give each a **weight**, which says how much it matters and in which direction. And add one more number, the **bias**, which is the starting lean before any evidence:

```
w1 =  0.8     a link argues for spam
w2 =  0.4     each "!" argues for it
w3 = -0.9     each year of history argues against
b  = -1.0     by default, assume an email is fine
```

Multiply, and add up:

```
  0.8 × 1   =   0.8
  0.4 × 7   =   2.8
 -0.9 × 6   =  -5.4
  bias      =  -1.0
            ──────
  sum       =  -2.8
```

The evidence comes out at **−2.8.** Negative, so this looks fine. The six years outweighed the exclamation marks. Your friend is just excited.

### Then squash it

A sum can be any size, and we want a probability. So the last thing the neuron does is pass the sum through a function called the **activation.** For a probability, the usual choice is the **sigmoid**, which maps any number into 0 to 1:

```
sigmoid(-2.8) = 0.06        6% chance of spam
```

Change one input, make the sender a stranger, so `x3 = 0`:

```
0.8 + 2.8 + 0 - 1.0 = 2.6
sigmoid(2.6) = 0.93         93% chance of spam
```

Same email text, different sender, opposite verdict.

### That is a complete neuron

```python
import math

def neuron(x, w, b):
    total = sum(wi * xi for wi, xi in zip(w, x)) + b
    return 1 / (1 + math.exp(-total))

neuron([1, 7, 6], [0.8, 0.4, -0.9], -1.0)   # 0.06
neuron([1, 7, 0], [0.8, 0.4, -0.9], -1.0)   # 0.93
```

Two lines of maths. **Everything in deep learning is this, repeated an enormous number of times.**

### Where did the weights come from?

I made them up, to be readable. In reality **they are learned**, by the loop from the training lesson: start random, predict, measure the loss, nudge each weight downhill and repeat over many labelled emails.

The numbers that get adjusted this way are called the model's **parameters.** This neuron has **four**: three weights and a bias. That is the entire meaning of the word. When you read that a model has 70 billion parameters, **it has 70 billion numbers like `0.8` and `-0.9`, each found by training.**

### About the name

The design was loosely inspired by brain cells, which receive signals of different strengths and fire if the total is large enough. **The analogy is historical and it stops there.** You will reason better about these systems if you think *weighted sum and a squash* than if you think *artificial brain.*

### The other activation you must know

Sigmoid is right at the output, when you want a probability. **Inside** modern networks, the usual activation is much cruder. It is called **ReLU**, and it is this:

```python
def relu(x):
    return max(0, x)
```

Negative in, zero out. Positive in, unchanged.

```
        output
          │        ╱
          │      ╱
          │    ╱
          │  ╱
   ───────●─────────  input
          0
```

A useful reading: **a ReLU neuron is a detector.** It stays silent until the evidence for its pattern is positive, and then it reports how strong the evidence is. Why such a simple bend matters so much is the next step.

### What one neuron can't do

On a test set, this neuron gets **78%** right. Training it for longer doesn't help, and more data doesn't help. It has hit a wall.

The reason is geometric. A neuron's decision is *is the weighted sum above some value?*, and if you plot emails on a graph, **that always divides them with a straight line.** Everything on one side is spam and everything on the other is not. Some patterns don't have that shape, and the next step is one of them.

### Reading the diagram

Three inputs on the left, **has_link, !!! count and sender_age**, each with an arrow into the neuron, **and each arrow has a weight written on it.** The box says `Σ w·x + b → σ`, which you can now read aloud: *sum of weights times inputs, plus the bias, through a sigmoid.* Out comes **P(spam).** Count the adjustable numbers in the picture and check that you get four.

### What an interviewer will push on

*"What is a neuron in a neural network?"* A weighted sum of its inputs plus a bias, passed through a non-linear activation function. The weights and bias are learned. A single neuron with a sigmoid is exactly logistic regression, so on its own it can only learn a linear decision boundary.

> **New words**
> - **Neuron (unit):** a weighted sum of inputs plus a bias, followed by an activation function.
> - **Activation function:** the function applied to a neuron's sum, such as sigmoid or ReLU.
> - **ReLU:** an activation that outputs 0 for negative inputs and the input itself for positive ones.
> - **Parameters:** all the learned numbers in a model, its weights and biases.

### Check yourself

**1. A neuron has weights [2, −1], bias 0.5 and inputs [1, 3]. What is the sum before activation, and what does a ReLU output?**
2·1 + (−1)·3 + 0.5 = −0.5. ReLU outputs 0.

**2. How many parameters does a single neuron with 100 inputs have?**
101: a weight per input and one bias.

## 2
### The rule with an "and" in it

A security team tells you what they have noticed about phishing:

> *A link from someone you know is fine. A stranger saying hello is fine. **A stranger sending a link is dangerous.***

It is an ordinary sentence. Let's try to teach it to our neuron.

### Draw it

Two features, so we can put every email on a square. Across: is the sender new? Up: does it contain a link?

```
                    known sender     new sender
                  ┌───────────────┬───────────────┐
                  │               │               │
      has a link  │    ○  fine    │    ●  SPAM    │
                  │               │               │
                  ├───────────────┼───────────────┤
                  │               │               │
         no link  │    ○  fine    │    ○  fine    │
                  │               │               │
                  └───────────────┴───────────────┘
```

This one a neuron can handle. **You can cut off the top right corner with a single diagonal line**: weight 1 on each feature and a bias of −1.5, so that only both together push the sum above zero.

Now the security team comes back with the second half:

> *"Oh, and there's a new trick. Someone **takes over a colleague's account** and sends messages with no link at all, asking you to buy gift cards. So a **known** sender with **no link**, asking for money, is also dangerous."*

Among emails that mention money, the picture becomes:

```
                    known sender     new sender
                  ┌───────────────┬───────────────┐
      has a link  │    ○  fine    │    ●  SPAM    │
                  ├───────────────┼───────────────┤
         no link  │    ●  SPAM    │    ○  fine    │
                  └───────────────┴───────────────┘
```

**Take a ruler and try to draw one straight line with both ● on one side and both ○ on the other.** Spend ten seconds on it.

You can't. They sit on opposite diagonals. **No straight line separates them, so no single neuron can get this right, with any weights whatsoever.** This pattern is called **XOR**, *exclusive or*: one or the other, but not both.

### Check it isn't a training problem

It is worth being convinced by the algebra, because it takes four lines. A neuron flags an email when `w1·new + w2·link + b > 0`. We need:

```
new=0, link=0  →  flag      b            > 0     (1)
new=1, link=1  →  flag      w1 + w2 + b  > 0     (2)
new=1, link=0  →  don't     w1 + b       ≤ 0     (3)
new=0, link=1  →  don't     w2 + b       ≤ 0     (4)

add (1) and (2):   w1 + w2 + 2b > 0
add (3) and (4):   w1 + w2 + 2b ≤ 0      contradiction
```

**The weights don't exist.** A year of GPU time would not find them.

### The fix: two questions first

Think about how you would describe the rule to a colleague. You'd break it into pieces:

- **Question A**: is this a stranger sending a link?
- **Question B**: is this a known account doing something out of character?
- **Then**: if A or B, it's dangerous

Each question on its own **is** a straight line. And *A or B* is a straight line too. **So use three neurons: two to answer the questions, and one to combine their answers.**

```
 new sender ──┐     ┌──▶  A: stranger + link   ──┐
              ├─────┤                           ├──▶  C: A or B  ──▶  spam?
 has a link ──┘     └──▶  B: known + no link   ──┘
```

With ReLU, you can write the weights down by hand:

```python
def relu(x): return max(0, x)

def spam(new, link):
    a = relu(new + link - 1)       # fires only if both
    b = relu(1 - new - link)       # fires only if neither
    return a + b                   # either one

for new in (0, 1):
    for link in (0, 1):
        print(new, link, spam(new, link))

# 0 0  1   known, no link    SPAM
# 0 1  0   known, link       fine
# 1 0  0   stranger, no link fine
# 1 1  1   stranger, link    SPAM
```

**All four correct.** Three tiny neurons solved what one neuron provably could not. And in practice nobody writes those weights: training finds them.

### The part everybody should know

Here is the subtle point, and it is a favourite interview question. **Take the activation out** of the code above, so that `relu(x)` just returns `x`:

```
a = new + link - 1
b = 1 - new - link
a + b  =  (new + link - 1) + (1 - new - link)  =  0
```

The whole network collapsed to a constant. In general: **a weighted sum of weighted sums is just another weighted sum.**

```
layer 1:   h = 3x + 2
layer 2:   y = 5h + 1  =  5(3x + 2) + 1  =  15x + 11
                                           ▲
                           a single layer could have done that
```

Stack a hundred layers with no activation between them and **you have, mathematically, one layer.** One straight line, at great expense.

**The non-linearity is what makes depth mean anything.** ReLU's little bend at zero is what stops the layers from collapsing into each other.

### What the bend buys

Each ReLU contributes one kink. Add enough kinked pieces together and you can follow any shape:

```
 1 neuron        3 neurons         20 neurons

     ╱               ╱╲               ╭─╮
    ╱               ╱  ╲  ╱          ╭╯ ╰╮   ╭
   ╱               ╱    ╲╱          ╭╯   ╰╮ ╭╯
 ─╯              ─╯                ─╯     ╰─╯

 one bend        a few bends       looks like a curve
```

This is the intuition behind a famous result, the **universal approximation theorem**: with enough neurons and a non-linear activation, a network can approximate any reasonable function as closely as you like. Note what it doesn't promise: that training will find those weights, or that the result will generalise.

### Reading the diagram

One box: **link × new sender.** It is the square you drew above. Picture the four cells with their labels and try once more to separate them with a line. **That failure is the entire reason hidden layers exist**, and they are the next step.

### What an interviewer will push on

*"Why do neural networks need non-linear activation functions?"* Because a composition of linear functions is itself linear. Without an activation between layers, any depth of network is equivalent to a single linear layer and can't learn something as simple as XOR. The non-linearity lets layers combine into curved decision boundaries.

> **New words**
> - **Linearly separable:** able to be split into the correct classes by a single straight line, or a flat plane in more dimensions.
> - **XOR:** a pattern that is positive when exactly one of two conditions holds, the standard example of data that isn't linearly separable.
> - **Non-linearity:** a function whose graph isn't a straight line, such as ReLU.

### Check yourself

**1. Can a single neuron learn "flag if there are more than 5 links"? Can it learn "flag if there are 0 links or more than 5"?**
The first, yes: it is one cut. The second, no: it needs both ends flagged and the middle not, which takes two cuts.

**2. A network has ten layers and no activation functions. What can it represent?**
Only what a single linear layer can represent.

## 3
### Let it invent its own features

In the last step, *I* decided what the two intermediate questions should be: *stranger with a link*, and *known and no link.* That is fine for a problem I already understand.

Now consider recognising a handwritten digit from its pixels. **What are the intermediate questions?** *Is there a loop near the top? Is there a diagonal stroke ending bottom-left?* You could spend years writing them. **The central idea of deep learning is that you don't. You provide empty neurons, and training decides what each one should look for.**

### A layer

A row of neurons that all look at the same inputs is a **layer.** A layer between the input and the output is called a **hidden layer**, hidden because nobody specifies what its values should be.

```
   INPUT          HIDDEN LAYER         OUTPUT
                  (16 neurons)

  has_link  ●──────▶  ● h1  ──────┐
                                  │
  !!! count ●──────▶  ● h2  ──────┼──▶  ●  P(spam)
                                  │
  sender    ●──────▶  ● h3  ──────┤
   age                  ⋮         │
                      ● h16 ──────┘

   every input connects to every hidden neuron,
   every hidden neuron connects to the output
```

Each hidden neuron has its own weights, so **each computes a different weighted view of the same email.** The output neuron then weighs their sixteen opinions.

### What do they learn?

Train it, and then go and look. For each hidden neuron, find the emails that make it fire hardest. You might see:

```
h1   fires on: unknown sender + a link
h2   fires on: ALL CAPS, many "!"
h3   fires on: known sender, sent at 4 am
h7   fires on: nothing interpretable at all
```

Read the first three. **Nobody told it to look for a stranger with a link.** It invented that feature because having it reduced the loss. It rediscovered the security team's rule, plus one about 4 am that they hadn't mentioned.

And read `h7`, because it is also honest. **Many hidden neurons don't correspond to any concept a person would name.** That is a large part of why these models are hard to explain.

Accuracy goes from **78% to 94%.**

### Count the parameters

This is worth doing by hand once, since it demystifies model sizes. Three inputs, sixteen hidden neurons, one output:

```
hidden layer   16 neurons × 3 weights   =  48
               16 biases                =  16
output layer   1 neuron  × 16 weights   =  16
               1 bias                   =   1
                                          ────
                                           81 parameters
```

**81 numbers**, which is what the metrics beside the diagram say. The general rule for a fully connected layer:

```
parameters  =  inputs × outputs  +  outputs
```

Now apply it to one layer of a large model, 8,192 numbers in and 8,192 out:

```
8,192 × 8,192  =  67 million parameters. in one matrix
```

A modern LLM has several such matrices per layer and dozens of layers. **That is where the billions come from**: nothing exotic, just wide layers, stacked.

### A layer is a matrix multiplication

There is a compact way to write all sixteen neurons at once. Put their weights in a grid, and computing the whole layer is one multiplication:

```python
import numpy as np

def forward(x, W1, b1, W2, b2):
    h = np.maximum(0, W1 @ x + b1)        # hidden, ReLU
    score = W2 @ h + b2                   # output
    return 1 / (1 + np.exp(-score))       # probability

# shapes: W1 (16, 3)   b1 (16,)
#         W2 (1, 16)   b2 (1,)
```

Three lines is a complete neural network. **And the fact that it is matrix multiplication is why GPUs matter**, which is the next step.

### Deeper: features made of features

Nothing stops you from adding a second hidden layer, **which takes the first layer's features as its inputs.** So it can combine them:

```
layer 1   "urgent words"   "mentions money"   "unknown sender"
                 ╲               │                ╱
                  ╲              │               ╱
layer 2            "pressure to pay a stranger"
                                 │
output                        "scam"
```

This composition is clearest in image models, where people have looked inside and found it:

| Layer | Learns to detect |
|:---:|---|
| 1 | Edges at various angles |
| 2 | Corners and textures |
| 3 | Parts: an eye, a wheel |
| 4+ | **Whole things: a face, a car** |

**Early layers find simple patterns and later layers build concepts out of them.** That is what the *deep* in deep learning refers to: many layers, each composing the one before. A concept that would need an impossible number of neurons in one wide layer can be built economically in a few.

### Width and depth, and their price

So you have two dials:

- **Width**: more neurons per layer, so more features at each level
- **Depth**: more layers, so more levels of composition

Both add capacity, and capacity has the price you met in the generalisation lesson. **81 parameters trained on 100,000 emails is comfortable. A million parameters trained on 500 emails will memorise them.** Capacity should grow with the data.

For tabular problems like this one, two or three hidden layers is usually plenty. And for a table of a few thousand rows, **gradient-boosted trees will often beat a neural network outright.** It is worth saying in an interview that you wouldn't reach for deep learning by reflex.

### Reading the diagram

The **inputs** fan out to hidden neurons labelled with what they came to detect, **h1: link & new**, **h2: shouting** and so on, and these fan back in to a single **output.** Trace a phishing email through: which hidden neurons light up, and what does the output do with that? Then look at the change line, **+ hidden layer of 16 neurons**, and the accuracy beside it.

### What an interviewer will push on

*"What does a hidden layer do, and why go deep?"* A hidden layer computes learned intermediate features from its inputs, so the output can combine those instead of the raw values. Stacking layers lets later ones build more abstract features out of earlier ones, such as edges into parts into objects, which is far more parameter-efficient than one very wide layer.

> **New words**
> - **Layer:** a group of neurons that take the same inputs and compute in parallel.
> - **Hidden layer:** a layer between the input and the output, whose values are learned representations.
> - **Fully connected (dense):** a layer in which every input is connected to every neuron.
> - **Width / depth:** the number of neurons per layer / the number of layers.

### Check yourself

**1. How many parameters are in a fully connected layer with 100 inputs and 50 outputs?**
100 × 50 + 50 = 5,050.

**2. Who decides that a particular hidden neuron detects "shouting"?**
Nobody. The feature emerges during training because computing it reduces the loss.

## 4
### The same loop, a lot more of it

You already know how to train this. It is the loop from the training loop lesson, unchanged:

1. Take a batch of emails
2. **Forward**: run them through the network to get predictions
3. **Loss**: measure how wrong they are
4. **Backward**: compute the gradient for every weight
5. **Step**: nudge every weight downhill

The only new question is step 4. With one neuron, it is obvious which weight was at fault. **With layers, how do you assign blame to a weight buried in the first layer, whose effect on the output passes through everything after it?**

### Passing the blame back

Think of a small company that shipped a faulty cake.

The customer says it was far too sweet. **The baker** asks how much of that was the baking and how much was the batter they received. **The mixer** takes the batter's share and asks how much was their mixing and how much was the sugar they were given. **The buyer** takes that share and finds they ordered double sugar.

Nobody needed to understand the whole chain. **Each person only had to answer two questions**: *given how wrong my output was, how should I change?* and *how wrong does that make the input I received?*

That is **backpropagation.** Each layer receives the blame for its output, computes the gradient for its own weights and passes the rest to the layer before.

```
FORWARD   ───────────────────────────────────────▶

  input ──▶ [ layer 1 ] ──▶ [ layer 2 ] ──▶ [ layer 3 ] ──▶ loss
              save h1         save h2         save h3

BACKWARD  ◀───────────────────────────────────────

            grad for W1     grad for W2     grad for W3   "we were off
                    ◀── blame       ◀── blame              by this much"
```

Note the word **save.** To compute its gradient, a layer needs the values it produced on the way forward, **so they are kept in memory until the backward pass uses them.** That detail will matter in a minute.

### With numbers

Two layers, one weight each, so it fits on the page.

```
x = 2,  w1 = 3,  w2 = 0.5,  target = 5

forward
  h    = w1 × x        = 6
  y    = w2 × h        = 3
  loss = (y - 5)²      = 4
```

Now backwards, one link at a time:

```
how does loss change with y?     2(y - 5)      = -4
how does loss change with w2?    -4 × h        = -24   ◀ gradient for w2
how does loss change with h?     -4 × w2       = -2    ◀ blame passed back
how does loss change with w1?    -2 × x        = -4    ◀ gradient for w1
```

Both gradients are negative, so increasing both weights will reduce the loss. Take a small step, with a learning rate of 0.01:

```
w1 ← 3   + 0.04 = 3.04
w2 ← 0.5 + 0.24 = 0.74

new y = 0.74 × 3.04 × 2 = 4.50        loss: 4 → 0.25
```

**One step, and the loss fell from 4 to 0.25.** You have just done deep learning by hand. The chain rule is all the calculus there is.

### In practice, four lines

Frameworks record the forward computation and perform the backward one for you:

```python
import torch
import torch.nn as nn

model = nn.Sequential(
    nn.Linear(3, 16), nn.ReLU(), nn.Linear(16, 1))
opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
loss_fn = nn.BCEWithLogitsLoss()

for x, y in loader:
    loss = loss_fn(model(x), y)   # forward + loss
    opt.zero_grad()
    loss.backward()               # all the gradients
    opt.step()                    # all the updates
```

This same loop trains a 70-billion-parameter model. **What changes is the machinery needed to run it.**

### Why GPUs

Look at what the forward pass of a layer is: `W @ x`, a matrix multiplication. For an 8,192-wide layer, that is **67 million multiplications, and none of them depends on any other.**

That is the ideal job for a particular kind of chip.

| | A CPU | A GPU |
|---|---|---|
| Cores | ~16, each very clever | **~10,000, each simple** |
| Good at | Branching logic, one hard thing after another | **The same arithmetic on lots of numbers at once** |
| Like | A few expert chefs | A thousand people each peeling one potato |
| On a large matrix multiply | Minutes | **Milliseconds** |

GPUs were built to compute the colour of millions of pixels in parallel. **It happens that this is the same shape of work as a neural network layer.** It is also why batches are popular: 64 emails through a layer together is one bigger matrix multiplication, and the GPU barely notices the extra 63.

### Memory is usually the limit

The number that stops people first is not speed. It is **whether the thing fits.** During training, the GPU must hold, for every parameter:

```
a 7-billion-parameter model, training with Adam

weights          7B × 2 bytes  =   14 GB
gradients        7B × 2 bytes  =   14 GB
optimiser state  7B × 8 bytes  =   56 GB
                                 ──────
                                   84 GB
+ activations saved for backward   tens of GB more
```

**A GPU with 80 GB cannot train this by itself**, though the same model needs only about 14 GB to *answer questions.* Training a model takes roughly five or more times the memory of running it. That single fact explains a great deal about ML infrastructure: why training is spread over many GPUs, and why methods like LoRA exist.

### When training doesn't work

Three problems specific to networks with many layers, each with a standard remedy:

| Problem | What you see | Why | Remedy |
|---|---|---|---|
| **Vanishing gradients** | Early layers barely change | Blame shrinks as it is multiplied back through many layers | ReLU, **residual connections** |
| **Exploding gradients** | Loss becomes NaN | Blame grows as it is multiplied back | Gradient clipping, normalisation |
| **Dead ReLUs** | Many neurons output 0 for everything | They were pushed negative, where the gradient is 0 | Lower learning rate, a variant such as GELU |

*Residual connections* will reappear in the transformers lesson. They are a large part of why 80-layer models can be trained at all.

### Reading the diagram

A **batch** goes into the **network** on its forward pass, predictions go into the **loss** and **gradients flow back** along the return arrow. Off to the side, the **GPU** feeds the network, labelled *matrix multiplies.* Trace one full cycle aloud, and at each arrow say what is travelling: examples, predictions or blame.

### What an interviewer will push on

*"Explain backpropagation."* It computes the gradient of the loss with respect to every weight by applying the chain rule from the output backwards. Each layer takes the gradient of the loss with respect to its output, multiplies by its local derivatives to get its weight gradients and passes the gradient for its input to the previous layer. Activations from the forward pass are stored for this.

> **New words**
> - **Activations:** the values produced by each layer on the forward pass, stored during training for use in the backward pass.
> - **Vanishing / exploding gradients:** gradients that shrink towards zero / grow very large as they are propagated back through many layers.
> - **GPU:** a processor with thousands of simple cores, suited to large matrix operations.

### Check yourself

**1. Why does training a network need much more GPU memory than running it?**
Training also holds a gradient for every weight, the optimiser's state and the saved activations from the forward pass.

**2. A deep network's last layers are learning and its first layers' weights have hardly changed in hours. What is a likely cause?**
Vanishing gradients: the signal shrinks as it is propagated back. Residual connections or a different activation would help.

## 5
### The same bricks, different buildings

You now have the material: weighted sums, non-linearities, layers, backpropagation. **Every architecture you will hear named is made of these.** What differs is how the neurons are connected, and that choice is made to suit the shape of the data.

The idea that organises all of it:

> **An architecture is an assumption about the data, built into the wiring.** A good assumption means the model has less to learn, so it needs less data.

Four families cover most of what you'll meet.

### 1. MLP: no assumptions

The network from the previous steps, every neuron connected to every input, is a **multi-layer perceptron.**

```
 ●  ╲  ╱  ●  ╲  ╱  ●
 ●  ─╳─   ●  ─╳─   ●
 ●  ╱  ╲  ●  ╱  ╲  ●      everything connects to everything
```

It assumes nothing about how the inputs relate. **That is right for a table**, where column 3 being next to column 4 means nothing.

```
age   income   city_tier   loans   missed_payments  →  default?
 34   9.2L         1         2            0         →    0.04
```

It is badly wrong for a photograph. A modest 1000 × 1000 image has a million pixels, so **a single layer of 1,000 neurons would need a billion weights.** And it would have to learn what a cat's ear looks like in the top left, and then learn it again, separately, for the bottom right.

### 2. CNN: nearby things belong together

A **convolutional** network builds in two facts about images: **pixels that are close together form patterns, and a pattern is the same pattern wherever it appears.**

So in place of a weight for every pixel, it learns a small **filter**, say 3 × 3, **and slides that one filter across the whole image.**

```
  image                        filter (9 weights)
 ┌───┬───┬───┬───┬───┐            ┌───┬───┬───┐
 │▓▓▓│▓▓▓│   │   │   │            │ 1 │ 0 │-1 │
 ├───┼───┼───┼───┼───┤   slide    ├───┼───┼───┤
 │▓▓▓│▓▓▓│   │   │   │  ──────▶   │ 1 │ 0 │-1 │   "vertical edge
 ├───┼───┼───┼───┼───┤            ├───┼───┼───┤    here?"
 │▓▓▓│▓▓▓│   │   │   │            │ 1 │ 0 │-1 │
 └───┴───┴───┴───┴───┘            └───┴───┴───┘
```

Nine weights find vertical edges **everywhere in the picture.** A layer has many such filters, and deeper layers combine them into corners, parts and objects.

**Used for**: photos, medical scans, reading number plates, spotting defects on a factory line.

### 3. RNN: things happen in order

Text and audio are sequences, and order matters: *dog bites man.* A **recurrent** network reads one item at a time and **carries a memory forward.**

```
  "the"      "train"     "was"      "late"
    │           │          │           │
    ▼           ▼          ▼           ▼
  ┌────┐     ┌────┐     ┌────┐      ┌────┐
  │    │────▶│    │────▶│    │─────▶│    │──▶ summary
  └────┘     └────┘     └────┘      └────┘
         the same weights at every step
```

It is a natural idea, and it dominated language processing for years, especially in a version called the **LSTM.** It has two serious problems:

- **It forgets.** Everything about a 500-word paragraph must squeeze through that one memory, and the beginning has faded by the end
- **It is inherently slow to train.** Step 4 needs the result of step 3. **You cannot process the words in parallel**, which wastes a GPU

### 4. Transformer: let everything look at everything

The **transformer**, introduced in 2017, removes both problems. **It processes all the words at once, and lets each word look directly at every other word to decide which ones matter to it.** That mechanism is called **attention.**

```
  "The   train   to   Chennai   was   late   because   it   broke"
           ▲                                           │
           └───────────────────────────────────────────┘
                     "it" looks straight at "train"
```

No squeezing through a memory, however far apart the words are, **and it is all parallel matrix multiplication, which is what GPUs love.** That second property is what made it possible to train on trillions of words.

The price is that every token is compared with every other, so **cost grows with the square of the length.** The next lessons are about this architecture, since it is what GPT, Claude, Gemini and Llama are.

### Side by side

| | Assumes | Good for | Parallel to train? | Weakness |
|---|---|---|:---:|---|
| **MLP** | Nothing | **Tables, features** | Yes | Hopeless on raw images or text |
| **CNN** | **Locality**, and patterns repeat | **Images** | Yes | Distant relationships |
| **RNN / LSTM** | **Order**, one step at a time | Sequences, historically | **No** | Forgets, slow |
| **Transformer** | Anything may relate to anything | **Text, code, and increasingly everything** | **Yes** | **Quadratic in length**, data-hungry |

### The trend in that table

Read the *assumes* column from the CNN to the transformer and notice the direction. **A transformer builds in much less.** It isn't told that nearby words matter more. It has to learn that.

That is a disadvantage with little data and **an advantage with enormous data, because a built-in assumption is also a ceiling.** With the whole internet to learn from, the model that is allowed to discover its own structure wins. It is why transformers have spread into images, audio and video as well.

### Choosing, in an interview

A good answer is short and matches the data:

| You are given | Start with |
|---|---|
| Customer records, predict churn | **Gradient-boosted trees.** An MLP if you must |
| Photos of damaged cars | A **pretrained** CNN or vision transformer, fine-tuned |
| Support tickets, classify them | A **pretrained** transformer, or an LLM with a prompt |
| A chat assistant | A pretrained LLM, through an API |

Notice how often the word **pretrained** appears. **You will very rarely design an architecture or train one from random weights.** The practical skill is choosing a model that already exists and adapting it.

### The whole answer, in one minute

> "A neuron is a weighted sum plus a bias through a non-linear activation. Layers of them learn intermediate features, and the non-linearity is essential, since without it any number of layers collapses into one linear function. All the weights are trained by backpropagation and gradient descent, on GPUs because it's mostly matrix multiplication. Architectures differ in the assumptions they wire in: MLPs for tabular data, CNNs for images, RNNs historically for sequences and transformers for text and increasingly everything, because they parallelise and let any position attend to any other."

### Reading the diagram

Four boxes: **MLP, CNN, RNN / LSTM, Transformer.** For each, say the assumption it makes in five words or fewer. Then look at the metrics, **96 layers and 70B parameters**, and compare with where the lesson started: one layer and four parameters. **The bricks did not change.**

### What an interviewer will push on

*"Why did transformers replace RNNs?"* RNNs process tokens sequentially, so training can't parallelise over the sequence, and they must carry all context through a fixed-size state, so long-range information fades. Transformers process all positions in parallel and let each attend directly to any other, which fixes both at the cost of attention being quadratic in sequence length.

> **New words**
> - **MLP:** multi-layer perceptron, a network of fully connected layers.
> - **CNN:** convolutional neural network, which slides small learned filters over the input.
> - **RNN / LSTM:** recurrent networks that read a sequence step by step while maintaining a state.
> - **Transformer:** an architecture that processes a sequence in parallel using attention between positions.
> - **Pretrained:** already trained on a large general dataset, ready to be used or adapted.

### Check yourself

**1. You have 20,000 rows of loan applications with 30 columns. Would you start with a transformer?**
No. It is tabular data of modest size. Gradient-boosted trees are the better first choice.

**2. Why does a CNN need far fewer weights than an MLP for the same image?**
It reuses one small filter at every position in the image, where an MLP learns a separate weight for every pixel and neuron pair.

**3. What is the main cost that grows badly as a transformer's input gets longer?**
Attention compares every token with every other, so compute grows with the square of the sequence length.
