## 1
### What "learning" physically means

In the previous lesson, a model was "a function with adjustable numbers, fitted to examples". This lesson opens up the word **fitted.** By the end you will know what a GPU is actually doing for those three weeks, and it is less mysterious than it sounds.

We will use one running task: **deciding whether an email is spam.**

### A model small enough to see

We have 100,000 emails, each marked *spam* or *not spam.* First, turn an email into a few numbers, its **features.** Three will do:

```
email: "CONGRATULATIONS!!! You won ₹50,000. Click now"

x1  number of exclamation marks         3
x2  number of links                     1
x3  is the sender in my contacts? (0/1) 0
```

Now the model. Give each feature a **weight**, multiply, add them up and add one more number called the **bias**:

```
score = w1·x1 + w2·x2 + w3·x3 + b
```

A score can be any number, and we want a probability between 0 and 1. There is a standard function that squashes one into the other, called the **sigmoid**:

```
   P(spam)
  1.0 │                    ╭──────
      │                 ╭──╯
  0.5 │ ─ ─ ─ ─ ─ ─ ─ ─●
      │             ╭──╯
  0.0 │ ────────────╯
      └──────────────┼─────────────▶ score
     very negative   0   very positive
```

A score of 0 becomes 0.5. A large positive score becomes nearly 1, and a large negative one nearly 0. So the entire model is four lines:

```python
import math

def predict(x, w, b):
    score = sum(wi * xi for wi, xi in zip(w, x)) + b
    return 1 / (1 + math.exp(-score))
```

This is **logistic regression.** It has four adjustable numbers: `w1`, `w2`, `w3` and `b`.

### At the start, it knows nothing

We have not told it anything about spam, so the weights start as small random numbers. Say:

```
w1 = 0.03   w2 = -0.01   w3 = 0.05   b = 0.0
```

Run the lottery email through it:

```
score   = 0.03·3 + (-0.01)·1 + 0.05·0 + 0
        = 0.08
P(spam) = sigmoid(0.08) = 0.52
```

**52%.** A coin flip, on the most obviously spammy email imaginable. Run a message from your mother through it and you'll get about 52% for that too. Across all 100,000 emails, **this model is right about half the time.**

### And at the end

Skip ahead and look at what training will produce:

```
w1 =  0.9    exclamation marks argue for spam
w2 =  1.4    links argue for spam, more strongly
w3 = -4.2    a known sender argues hard against
b  = -2.1    with no evidence at all, lean "not spam"
```

The same email:

```
score   = 0.9·3 + 1.4·1 + (-4.2)·0 + (-2.1) = 2.0
P(spam) = sigmoid(2.0) = 0.88
```

And your mother, who writes *"call me!!"* with two exclamation marks and no links:

```
score   = 0.9·2 + 1.4·0 + (-4.2)·1 + (-2.1) = -4.5
P(spam) = sigmoid(-4.5) = 0.01
```

**88% and 1%.** Nothing about the function changed. **Only the four numbers changed.** And those four numbers are readable: they say sensible things about spam that nobody typed in.

### So the question is narrow

Learning is the process of getting from the first set of numbers to the second. **How do you find good values for the weights?**

You could try all combinations. With four weights and 100 possible values each, that is 100 million combinations, which is feasible. **With the 7 billion weights of a modest language model, it is absurd.** You need a way to know which direction to move each weight.

It takes four things, and they are the rest of the lesson:

1. **A number that says how wrong we are**: the loss, step 2
2. **A way to tell which direction reduces it**, for every weight at once: the gradient, step 3
3. **How far to move**: the learning rate, step 4
4. **How to feed the data through, and when to stop**: batches, epochs and validation, step 5

### Reading the diagram

Three boxes. **Labelled emails** flow as features into a **model** marked *random weights*, and out comes **P(spam) = 0.52?** The question mark is deserved. Keep an eye on the metrics beside the diagram as you go through the steps: **loss 0.69 and accuracy 50% now**, and both will move.

### What an interviewer will push on

*"Explain how a model learns, to someone technical but new to ML."* A model is a function with adjustable weights that start random. We run examples through it, measure how wrong the outputs are with a loss function, compute how each weight should change to reduce that loss and nudge them. Repeating this many times is training.

> **New words**
> - **Weight:** an adjustable number that controls how much a feature influences the output.
> - **Bias (term):** an adjustable number added regardless of the input, setting the default lean.
> - **Sigmoid:** a function that maps any number to a value between 0 and 1.
> - **Logistic regression:** a classifier that takes a weighted sum of features and applies a sigmoid.

### Check yourself

**1. With the trained weights above, an email has no exclamation marks, two links and an unknown sender. What is its score, and is it more or less than 50% likely to be spam?**
1.4·2 − 2.1 = 0.7. A positive score means more than 50%: about 67%.

**2. Why is the weight on "sender is in my contacts" negative?**
That feature is evidence against spam, so when it is 1 it should pull the score down.

## 2
### You can't improve what you can't measure

The model says 0.52 for the lottery email. That's bad. **But how bad?** And is it better or worse than a model that says 0.40?

To improve automatically, the program needs a single number that answers that. It is called the **loss**, and the rule is simple: **high when the model is wrong, low when it is right.** Training is nothing but making this number smaller.

### A first attempt

Why not use the obvious thing, accuracy? Count how many emails were classified correctly.

Try it. Three models look at the same spam email:

```
model A says 0.51   → "spam"   correct
model B says 0.99   → "spam"   correct
model C says 0.49   → "not"    wrong
```

Accuracy calls A and B identical, **though B is clearly much better.** And it says that A and C are completely different, **though they are almost the same.**

That is fatal for learning. We are going to improve the model by nudging weights a tiny amount and seeing what happens. **If a tiny nudge takes A from 0.51 to 0.53, accuracy doesn't move at all**, so it gives no hint that the nudge was good. We need a measure that responds smoothly.

### Cross-entropy

The standard answer for yes-or-no problems is **cross-entropy**, and it is one line: **take the probability the model gave to the correct answer, and compute minus its logarithm.**

Don't worry about the logarithm yet. Look at what it does. The email is spam, so the correct answer is *spam*:

| Model says P(spam) | In words | **Loss** |
|---:|---|---:|
| 0.99 | Confident and right | **0.01** |
| 0.90 | Fairly sure, right | **0.11** |
| 0.52 | Shrugging | **0.65** |
| 0.10 | Fairly sure, wrong | **2.30** |
| 0.01 | **Confident and wrong** | **4.61** |
| 0.001 | **Very confident and wrong** | **6.91** |

Read down the last column. Three properties, all of which we want:

1. **Right and sure costs almost nothing**
2. **Unsure costs a moderate amount**
3. **Sure and wrong costs a great deal**, and more and more without limit

And it is smooth. Going from 0.51 to 0.53 lowers the loss a little, **so a small improvement is visible.**

### Why the logarithm

If you want the intuition: think of the loss as **surprise.**

Someone tells you it is 99% likely to be dry today. It is dry. You are not surprised at all: loss near zero. Someone tells you it is **99.9% likely to be dry, and there is a cloudburst.** You are extremely surprised, and you should seriously lower your opinion of that forecaster.

`-log(p)` is exactly that shape:

```
  loss
   5 │●
     │ ╲
   3 │  ╲
     │   ╲
   1 │    ╲___
     │        ╲_____
   0 │              ╲______●
     └──┬──────┬──────┬────┬──▶ probability given to
        0     0.33   0.66  1    the correct answer
```

### In code

```python
import math

def loss(p_spam, is_spam):
    p_correct = p_spam if is_spam else 1 - p_spam
    return -math.log(p_correct)

loss(0.99, True)   # 0.01
loss(0.99, False)  # 4.61
```

Note the second call. **The same output, 0.99, is excellent or terrible depending on the label.** The loss always needs both the prediction and the truth.

### Averaged over a batch

One email is a noisy judge. So we compute the loss on a handful at once, say 64, and take the average. That handful is a **batch.**

```
email 1    spam, said 0.88    loss 0.13
email 2    not,  said 0.05    loss 0.05
email 3    spam, said 0.30    loss 1.20   ◀── doing badly here
...
email 64   not,  said 0.20    loss 0.22
                              ─────────
                 average loss      0.41
```

**0.41 is now a single number describing how the current weights are doing.** That is what the rest of training will push down.

### A number worth recognising

The metrics beside the diagram show a starting loss of **0.69.** That is not random. A model that says 50% for everything has loss `-log(0.5)`, which is **0.693.**

This is a genuinely useful debugging fact. **If you train a two-class classifier and the loss sits at 0.69 and won't move, the model is learning nothing**: it is guessing a coin flip. Look for a bug before looking for a better architecture. (For ten balanced classes the equivalent number is about 2.3.)

### Other tasks, other losses

The idea is general and the formula changes with the task:

| Task | Loss | Says |
|---|---|---|
| Spam or not | **Cross-entropy** | How surprised by the true class |
| Which of 3 teams | Cross-entropy, over 3 classes | Same |
| **Which word comes next** | **Cross-entropy, over ~100,000 tokens** | **Same. This is the LLM loss** |
| Delivery time in minutes | Mean squared error | How far off, squared |

Look at the third row. **The quantity minimised when training a large language model is the same one you just computed for spam**, with a larger set of possible answers.

### What the loss is not

One caution. **The loss is what we optimise, and it is usually not what the business cares about.** The business cares that real invoices don't land in the spam folder. A model can have a lovely average loss and still do that. Choosing metrics that match the product is its own lesson, two lessons from here.

### Reading the diagram

Three boxes. A **batch of 64** goes into the **model**, the model's predictions go into **loss** and, on a separate arrow, **the true labels go into loss as well.** Trace both arrows into that box. **The labels never go into the model.** If they did, it could simply copy them.

### What an interviewer will push on

*"Why not train directly on accuracy?"* Accuracy is piecewise constant: small changes to the weights usually don't change it, so it gives no gradient. Cross-entropy changes smoothly with the predicted probabilities and penalises confident mistakes heavily, so it provides a usable signal for gradient descent.

> **New words**
> - **Loss function:** a function that scores how wrong a model's predictions are, which training minimises.
> - **Cross-entropy:** the loss equal to minus the log of the probability assigned to the correct answer.
> - **Batch:** a small group of examples processed together to compute one update.

### Check yourself

**1. An email is not spam and the model says P(spam) = 0.9. Is the loss high or low?**
High, about 2.3. The model gave only 0.1 to the correct answer.

**2. Your binary classifier's loss has stayed at 0.693 for an hour. What does that suggest?**
It is predicting about 50% for everything, so it isn't learning. Suspect a bug in the data, the labels or the update step.

## 3
### Blindfolded on a hill

You have a number, the loss, and you want it lower. You can change four weights. **Which way should you move each one?**

Here is the picture that makes this click. You are standing on a hillside in thick fog and you want to reach the valley. You can't see anything. **But you can feel the ground under your feet.** If it slopes down to your left, take a step left. Feel again. Step again.

That is the whole algorithm. It is called **gradient descent**, and the slope under your feet is the **gradient.**

### With one weight

Shrink the problem to a model with a single weight, so it can be drawn. For each possible value of `w`, there is some loss.

```
  loss
   │ ╲                             ╱
   │  ╲                           ╱
   │   ●  you are here           ╱
   │    ╲  slope: downhill →    ╱
   │     ╲                     ╱
   │      ╲                   ╱
   │        ╲               ╱
   │          ╲___     ____╱
   │              ╲___╱
   │                ▲  the best w
   └────────────────┼────────────────▶  w
```

At the dot, increasing `w` lowers the loss. **So increase `w`.** On the right-hand side of the valley it would be the reverse.

### Finding the slope by hand

How do you know the slope without seeing the curve? **Nudge and measure.**

```
w = 1.00    loss = 0.650
w = 1.01    loss = 0.646     (nudged up by 0.01)

slope = (0.646 - 0.650) / 0.01 = -0.4
```

The slope is **−0.4**: for each unit that `w` goes up, the loss goes down by about 0.4. That number is the **gradient** for this weight. Its **sign says which way** and its **size says how steep.**

### The update rule

Then move against the slope, by a small amount:

```
w  ←  w  −  learning_rate × gradient

w  ←  1.00  −  0.1 × (−0.4)  =  1.04
```

The gradient was negative, so subtracting it made `w` larger, which is downhill. **This one line is how every weight in every neural network gets updated.** The `0.1` is the learning rate, the size of the step, and is the next section of the lesson.

### A complete training loop

That is enough to train the spam model. Here it is, whole, with nothing hidden:

```python
for step in range(10_000):
    x, y = sample_batch(64)            # 1. get examples

    p = sigmoid(x @ w + b)             # 2. predict
    loss = cross_entropy(p, y)         # 3. how wrong?

    error = p - y                      # 4. gradients
    grad_w = x.T @ error / 64
    grad_b = error.mean()

    w -= 0.1 * grad_w                  # 5. step downhill
    b -= 0.1 * grad_b
```

Five stages: **get examples, predict, measure, compute gradients, step.** Then round again, ten thousand times.

Look at line 4 for a moment. For this model the gradient works out to something beautifully intuitive: **the error times the input.** If the model said 0.2 for a spam email, the error is −0.8. That email had 3 exclamation marks, so the weight on exclamation marks gets a push of −0.8 × 3, **and subtracting it makes the weight bigger.** Next time, exclamation marks will argue for spam a little more.

### With millions of weights

*Nudge and measure* has a fatal problem at scale. It needs one extra run of the model **per weight.** A model with 7 billion weights would need 7 billion forward passes to take a single step.

**Backpropagation** solves it. It computes the gradient for every weight at once, for roughly the cost of **two** forward passes.

The idea is blame, passed backwards. A network is a chain of simple operations:

```
forward   ──────────────────────────────────▶
  input ──▶ [layer 1] ──▶ [layer 2] ──▶ [layer 3] ──▶ loss

backward  ◀──────────────────────────────────
         "you contributed  "you contributed  "here is how
          this much"        this much"        wrong we were"
```

At the end, we know how wrong the output was. From that, we can work out how much layer 3's output should change. From *that*, how much layer 2's should change. **Each layer receives the blame from the layer after it, computes its own weights' share and passes the rest back.** It is the chain rule from calculus, applied in order so that nothing is computed twice.

You will never implement it by hand at work. In PyTorch it is one call:

```python
loss = loss_fn(model(x), y)   # forward
loss.backward()               # backprop: fills in every gradient
optimizer.step()              # nudge every weight
optimizer.zero_grad()         # clear for the next batch
```

**Those four lines are inside the training script of essentially every modern model.**

### The callout, and why it matters

> Every model you've heard of, from logistic regression to GPT, learns with this same loop.

It is worth letting that land. The differences between a spam filter and a frontier language model are:

| | Spam filter | A large language model |
|---|---:|---:|
| Weights | 4 | **~100 billion+** |
| Function | Weighted sum and a sigmoid | A deep transformer |
| Examples | 100,000 emails | **Trillions of words** |
| Hardware | Your laptop, one second | **Thousands of GPUs, weeks** |
| **The loop** | **Predict, loss, gradient, step** | **Predict, loss, gradient, step** |

The last row is identical.

### What it costs

A practical consequence that comes up in system design. **Training needs much more memory than inference**, for the same model, because a step must hold:

- The **weights**
- A **gradient** for every weight, the same size again
- The **optimiser's state**, often twice the size again
- The **intermediate outputs** of every layer, kept for the backward pass

So a model that answers requests comfortably on one GPU may need several to train. You'll do that arithmetic properly in the GPU sizing lesson of the AI System Design course.

### Reading the diagram

The same three boxes as before, **with one new arrow: from loss back into the model, labelled gradients.** That arrow closes the loop. Trace it round once aloud: *batch in, prediction out, loss measured, gradients back, weights updated.* And look at the metrics: after one epoch, **loss has gone from 0.69 to 0.41 and accuracy from 50% to 84%.**

### What an interviewer will push on

*"What are gradient descent and backpropagation, and how do they differ?"* Backpropagation is how the gradient of the loss with respect to every weight is computed, by applying the chain rule backwards through the layers. Gradient descent is what is done with that gradient: move each weight a small step against it.

> **New words**
> - **Gradient:** for each weight, how much the loss changes as that weight changes. It points uphill.
> - **Gradient descent:** repeatedly moving the weights a small step against the gradient.
> - **Backpropagation:** the algorithm that computes all gradients efficiently by passing error backwards through the model.
> - **Forward / backward pass:** computing the output and loss / computing the gradients.

### Check yourself

**1. A weight is 2.0, its gradient is 0.5 and the learning rate is 0.1. What is the weight after one step?**
2.0 − 0.1 × 0.5 = 1.95.

**2. Why not compute each weight's gradient by nudging it and re-running the model?**
That needs a forward pass per weight, which is impossible with millions or billions of weights. Backpropagation gets all of them in one backward pass.

## 4
### One number that can ruin everything

In the update rule, there was a number nobody computed:

```
w  ←  w  −  learning_rate × gradient
              ▲
              someone has to choose this
```

The gradient says **which way.** The learning rate says **how far.** It is probably the single most important setting in training, and the best way to understand it is to get it wrong in both directions.

### A valley you can compute by hand

Let the loss be `(w − 3)²`. The best weight is obviously 3, where the loss is 0. The gradient is `2(w − 3)`. **Start at w = 0** and take steps with three different learning rates.

**Too small: 0.01**

```
step   w       loss
  0    0.000   9.00
  1    0.060   8.64
  2    0.119   8.30
  3    0.176   7.97
 ...
 10    0.549   6.01     ten steps, and barely moving
```

It is going the right way. **It will take hundreds of steps.** When each step costs a second on a hundred GPUs, that is real money.

**About right: 0.3**

```
step   w       loss
  0    0.000   9.000
  1    1.800   1.440
  2    2.520   0.230
  3    2.808   0.037
  4    2.923   0.006     essentially there in four
```

**Too big: 1.1**

```
step   w        loss
  0     0.000    9.0
  1     6.600   13.0     jumped clean over the valley
  2    -1.320   18.7     and back over, further
  3     8.184   26.9
  4    -3.221   38.7     it is getting worse every step
```

This one deserves a picture, because it is not intuitive until you see it:

```
   loss
    │ ●4                                        
    │  ╲                               ●3      ╱
    │   ╲                             ╱       ╱
    │    ●2                          ╱       ╱
    │     ╲                         ●1      ╱
    │      ╲                       ╱
    │       ●0                    ╱
    │         ╲                 ╱
    │           ╲___     ____╱
    │               ╲___╱
    └─────────────────┴──────────────▶ w
                      3
```

**The direction was right every single time.** The step was so large that it landed higher up the opposite side, where the slope is steeper, so the next step was larger still. This is **divergence.** In a real run the numbers grow until they overflow, and your loss becomes `NaN`, *not a number.*

### What it looks like on a graph

You will spend a lot of time looking at loss curves. These are the three:

```
  loss
   │ too high          too low           about right
   │     ╱╲  ╱         ╲                 ╲
   │ ╱╲ ╱  ╲╱           ╲___              ╲
   │╱  ╲╱                   ╲____          ╲
   │                             ╲____      ╲_________
   └──────────▶       └──────────▶       └──────────▶
     bounces or          a slow            drops fast,
     explodes            slope             then flattens
```

Learn to diagnose from the shape: **spiky or rising means lower the rate. A long, nearly straight gentle slope means try raising it.**

### You don't pick one value for the whole run

The right step size changes during training, so the learning rate is usually a **schedule.** The standard one has two parts.

**Warm-up.** For the first few hundred or thousand steps, ramp up from nearly zero. At the start the weights are random and the gradients are wild, and a full-sized step on a wild gradient can wreck the model before it begins.

**Decay.** Then reduce it gradually. Early on you want to cover ground, and late on you want to settle precisely into the valley.

```
  learning rate
    │      ╭──╮
    │     ╱    ╲___
    │    ╱         ╲___
    │   ╱              ╲____
    │  ╱                    ╲_____
    └─┴──┴───────────────────────┴──▶ steps
     warm-up         decay
```

It is like parking a car: **pull out slowly, drive at speed and slow right down for the last metre.**

### Adam

Plain gradient descent uses one learning rate for every weight. But weights differ. The weight for *the* gets a gradient from nearly every email, and the weight for *cryptocurrency* gets one rarely.

**Adam** is an optimiser that keeps a little history for each weight and **adapts the step size per weight**: smaller for weights whose gradients are large and frequent, larger for ones that rarely hear anything. It also keeps **momentum**, a running average of recent gradients, so that noise from one odd batch doesn't yank the weights around.

```python
opt = torch.optim.AdamW(model.parameters(), lr=3e-4)
```

**AdamW is the default choice for most deep learning today.** It has a cost worth knowing: that per-weight history is two extra numbers for every weight, which is a large share of training memory.

### Starting values that usually work

You still choose the base rate. Reasonable first tries:

| Situation | Try |
|---|---:|
| Training a small network from scratch, Adam | `1e-3` |
| Training a transformer, Adam | `3e-4` |
| **Fine-tuning a pretrained model** | **`1e-5` to `5e-5`** |
| LoRA fine-tuning | `1e-4` to `3e-4` |

Notice the third. **Fine-tuning uses a much smaller rate**, because the weights are already good and a large step would destroy what the model knows.

Then search by factors of about three: `1e-4`, `3e-4`, `1e-3`. The difference between `3.0e-4` and `3.2e-4` will not matter. The difference between `3e-4` and `3e-2` will.

### When the loss becomes NaN

The callout gives the first aid, and here it is as a checklist in order:

1. **Lower the learning rate**, by 3 to 10 times
2. **Add gradient clipping**: cap the size of the gradient, so one freak batch can't produce an enormous step
3. **Look at the batch that broke it.** An empty string, a corrupt row or a label of −1
4. **Check for impossible maths**: a `log(0)`, a division by zero
5. **Check numeric precision.** 16-bit floats overflow at about 65,504. `bfloat16` has a much larger range

```python
loss.backward()
torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
opt.step()
```

One line, between the backward pass and the step.

### Why this matters for system design

A training run that diverges at hour 60 of 72 has wasted 60 hours of GPUs. So production training systems do three things that follow directly from this step: **save checkpoints regularly**, so you can resume from before the spike, **monitor loss and gradient size live**, with an alert, and **test the configuration on a small model first.**

### Reading the diagram

Six boxes in pairs: **too high → diverges**, **about right → converges**, **too low → crawls.** For each pair, say what the loss curve would look like and what you would change. Then look at the metrics: by epoch 3, with a rate of 0.0005, **loss is down to 0.22 and accuracy is 93%.**

### What an interviewer will push on

*"Training loss spiked to NaN at step 40,000. What do you do?"* Resume from the last checkpoint before the spike. Inspect the batches around it for bad data, add or tighten gradient clipping and consider lowering the learning rate. I'd also check for precision overflow and make sure loss and gradient norm are alerted on so it is caught in minutes.

> **New words**
> - **Learning rate:** the multiplier on the gradient that sets the size of each update.
> - **Divergence:** training in which the loss grows instead of shrinking.
> - **Warm-up / decay:** increasing the learning rate at the start / decreasing it over the rest of training.
> - **Adam:** an optimiser that adapts the step size for each weight using a history of its gradients.
> - **Gradient clipping:** capping the size of the gradient before applying it.

### Check yourself

**1. The loss curve is a smooth, very gentle, nearly straight decline after many hours. What would you try?**
A higher learning rate, perhaps three times larger.

**2. Why is the learning rate for fine-tuning much lower than for training from scratch?**
The pretrained weights are already good. Large steps would move them far from where they are and destroy what the model has learned.

## 5
### Feeding the data through

One practical question remains. We have 80,000 emails to train on. **How many do we look at before taking a step?**

There are two obvious answers and both are poor.

**All 80,000.** The gradient is very accurate. But you read the entire dataset to move once, so a thousand steps means reading it a thousand times. And for large datasets it wouldn't fit in memory.

**One email.** Steps are very cheap. But one email is a terrible guide. A single odd newsletter can yank the weights the wrong way, so training staggers about.

### Mini-batches

So do the sensible thing in between: **take a random handful, say 64, compute the gradient on those and step.**

```
80,000 emails, shuffled

[ 64 ][ 64 ][ 64 ][ 64 ][ 64 ] ......... [ 64 ]
  │     │     │
  ▼     ▼     ▼
 step  step  step            1,250 steps
```

It is the same logic as an opinion poll. **You don't ask a billion people to learn roughly what the country thinks.** 64 emails give a slightly noisy and perfectly usable estimate of the direction, and they fit neatly into what a GPU does well: the same operation on many examples at once.

### Three words that get confused

- A **batch** is the handful used for one update: **64 emails**
- A **step** is one update of the weights
- An **epoch** is one full pass over the training set: **1,250 steps here**

The arithmetic is worth doing once:

```
training examples          80,000
batch size                     64
steps per epoch   80,000 / 64 = 1,250
epochs                          5
total weight updates   5 × 1,250 = 6,250
```

So *"we trained for 5 epochs"* means the model saw every email five times and its weights were adjusted 6,250 times. **Shuffle between epochs**, so it doesn't see the same handfuls in the same order.

### Choosing the batch size

| Batch size | Gradient | GPU use | Memory |
|---:|---|---|---|
| 8 | Noisy | Poor | Low |
| **64 to 512** | **Good compromise** | Good | Moderate |
| 16,384 | Very smooth | Excellent | **High**, and needs a retuned learning rate |

In practice the answer is often **"the largest that fits in GPU memory, up to the point where it stops helping".** If it doesn't fit, a trick called **gradient accumulation** adds up the gradients from several small batches before taking one step.

### But how do we know it is learning the right thing?

Now the more important half of this step. You watch the training loss fall, epoch after epoch:

```
epoch   training loss
  1        0.41
  3        0.22
  5        0.15
  9        0.04
 15        0.006
```

Wonderful? **Consider a student who is given last year's exam paper with the answers, fifteen times.** By the end they score 100% on it. Have they learned the subject, or memorised the paper?

You cannot tell from their score on that paper. **You give them a paper they have never seen.** A model is exactly the same: with enough weights and enough passes, it can memorise the training emails, down to *"anything sent from priya@ at 09:14 is not spam".*

### Hold some data back

So before training starts, **set aside some examples and never train on them.** That is the **validation set.**

```
100,000 labelled emails
├── training      80,000   the model learns from these
├── validation    10,000   measured after each epoch. NEVER trained on
└── test          10,000   opened once, at the very end
```

After each epoch, run the model on the validation emails and measure. **Only measure: no gradients and no updates.**

```python
best, patience = float("inf"), 0

for epoch in range(100):
    train_one_epoch(model, train_set)
    val = evaluate(model, val_set)        # no updates

    if val < best:
        best, patience = val, 0
        save(model, "best.pt")            # keep this one
    else:
        patience += 1
        if patience == 3:
            break                         # stop
```

### Reading the two curves together

Now put both numbers side by side:

```
epoch   training loss   validation loss
  1        0.41            0.43           both falling
  3        0.22            0.25           both falling
  5        0.15            0.19   ◀────── best. keep these weights
  7        0.09            0.22           training improves,
  9        0.04            0.29           validation gets WORSE
 15        0.006           0.51           memorising
```

```
  loss
   │ ╲                              ╱  validation
   │  ╲                          ╱──
   │   ╲╲                    ╱───
   │    ╲ ╲____          ╱───
   │     ╲     ╲___●────╱
   │      ╲        ▲
   │       ╲____   stop here
   │            ╲______
   │                   ╲__________    training
   └──────────────┼───────────────▶ epochs
                  5
```

**Up to epoch 5, the model is learning things that are true of spam. After it, the model is learning things that are true of these particular 80,000 emails.** The point where validation turns upward is where you stop. That is called **early stopping**, and the code above does it: keep the best checkpoint, and give up after three epochs without improvement.

The weights you ship are the ones from epoch 5, with 95% accuracy, **and not the ones from epoch 15, however good their training loss looks.**

### Why a third set?

The test set seems redundant. It isn't. **You used the validation set to make a decision**: when to stop. You'll also use it to choose the learning rate and the batch size. After trying twenty configurations and keeping the best on validation, **that validation score is flattered**, a little, by your choosing.

So the test set stays untouched until the end, to give one honest number. The next lesson goes into this properly.

### The whole answer, in one minute

> "A model starts with random weights. We take a mini-batch of examples, run them through, compute a loss that says how wrong the predictions are, use backpropagation to get the gradient of that loss for every weight and step each weight against its gradient, scaled by the learning rate, usually with Adam and a warm-up and decay schedule. One pass over the data is an epoch. After each epoch we evaluate on a held-out validation set and keep the checkpoint where validation loss is lowest, because past that point the model is memorising."

### Reading the diagram

The full picture. The **training set** feeds the **model** in batches of 64. The **validation set** feeds a check that runs **after each epoch**, on an arrow labelled **evaluate only.** That label is the important one. **Ask what would go wrong if that arrow carried gradients back into the model**: you would have no way left to detect memorising.

### What an interviewer will push on

*"How do you decide when to stop training?"* Monitor loss or the target metric on a validation set the model never trains on, save the best checkpoint and stop when it hasn't improved for a few evaluations. A falling training loss alone proves nothing, since the model may be memorising.

> **New words**
> - **Mini-batch:** a small random subset of the training data used for one update.
> - **Epoch:** one full pass over the training set.
> - **Validation set:** held-out examples used to monitor training and make choices about it.
> - **Early stopping:** halting training when validation performance stops improving.
> - **Checkpoint:** a saved copy of the model's weights at a point in training.

### Check yourself

**1. You have 640,000 examples and a batch size of 128. How many steps are in one epoch?**
5,000.

**2. After epoch 12, training loss is 0.02 and validation loss has risen from 0.18 to 0.35. What is happening and which weights do you ship?**
The model is overfitting. Ship the checkpoint from the epoch where validation loss was 0.18.

**3. Why keep a test set separate from the validation set?**
Choices such as when to stop were made using the validation score, which makes it optimistic. The test set has influenced nothing, so it gives an unbiased final number.
