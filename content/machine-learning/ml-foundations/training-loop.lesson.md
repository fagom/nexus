---
title: How a model learns
level: beginner
minutes: 14
summary: "Guess, measure the mistake, turn every number a little, repeat. This loop is behind the smallest spam filter and the largest language model."
outcomes:
  - Explain the four steps of the training loop
  - Say what a loss is, and why accuracy isn't enough for learning
  - Recognise a learning rate that's too high or too low from its curve
  - Tell batch, step and epoch apart
key_points:
  - "Training is one loop: predict, measure the loss, compute the slope, take a small step downhill."
  - The loss has to notice small improvements too. Accuracy doesn't.
  - The learning rate is the most important setting. Too small and nothing happens, too large and training blows up.
  - A batch is a handful of examples, a step is one change to the weights, an epoch is one pass through all the data.
  - Always watch the loss on data that the model isn't trained on.
references:
  - {kind: course, title: "Machine Learning Crash Course: Gradient descent", url: "https://developers.google.com/machine-learning/crash-course/linear-regression/gradient-descent", source: Google, minutes: 10, why: "Short, with an animation of the model line and the loss curve side by side."}
  - {kind: article, title: "A Recipe for Training Neural Networks", url: "https://karpathy.github.io/2019/04/25/recipe/", source: Andrej Karpathy, minutes: 25, why: "How an experienced person proceeds so that training doesn't silently go wrong. Overfit one batch first."}
  - {kind: article, title: "Why Momentum Really Works", url: "https://distill.pub/2017/momentum/", source: Distill, minutes: 25, why: "Turn the knobs for step size and momentum yourself, and see when it starts to swing."}
  - {kind: docs, title: "Optimizing Model Parameters", url: "https://docs.pytorch.org/tutorials/beginner/basics/optimization_tutorial.html", source: PyTorch, minutes: 10, why: "The same loop as real code."}
interview:
  - q: Your training loss suddenly becomes NaN. What do you check?
    level: intermediate
    a: "First the learning rate. I'd lower it or start more gently with a warm-up. Then exploding gradients, which I'd clip. Then the data: a missing value, a division by zero, or a feature in the millions that nobody scaled. Then the loss itself, for example the logarithm of zero. With mixed precision, numbers can overflow, and loss scaling or bf16 helps. To find the place, I'd look at the first batch where it happens."
  - q: Why not use accuracy directly as the loss?
    level: beginner
    a: Because it moves in jumps. If the model goes from 0.51 to 0.99 for the right class, accuracy stays the same, although the model has become much better. And if you turn a weight a tiny bit, accuracy usually doesn't change at all, so there's no slope to follow. Cross-entropy reacts to every small change. I report accuracy to people, and I train with the loss.
---
You're standing on a hillside in thick fog, and you want to get down to the valley. You can't see anything.

But you can feel the ground under your feet. If it slopes to the left, take a step to the left. Feel again. Step again.

That's how a model learns. Really. The rest of this lesson fills in the details.

## A model small enough to see

We want to recognise spam. From each email we take three numbers: how many exclamation marks, how many links, and whether the sender is in the contacts (1 or 0).

The model multiplies each number by a **weight** and adds everything up:

```text
score = w1 × exclamation marks + w2 × links + w3 × known sender + b
```

A small function then turns the score into a probability between 0 and 1. So the whole model consists of **four numbers**: w1, w2, w3 and b. At the start they're random, and the model guesses. Learning means finding better numbers.

:::slides
title: One round of the loop
nodes:
  x: doc 0,1.5 An email | "You've WON!!!"
  m: model 4.6,1.5 Model | 4 weights
  p: panel 9.2,0 Guess
  l: guardrail 9.2,3 Loss
frames:
  - title: "1. Guess"
    text: "The email goes through the model. Out comes **0.52**, so \"spam, maybe\". The right answer would be 1."
    links: ["x ~> m", "m ~> p: 0.52"]
  - title: "2. Measure the mistake"
    text: "The loss compares the guess with the truth and gives one number: how bad was that?"
    links: ["p ~> l: should be 1"]
    hot: [l]
  - title: "3. Ask for the direction"
    text: "For every weight we compute: if I turn it up a little, does the loss go up or down? That's the **gradient**, the slope under your feet."
    links: ["l ~> m: slope for each weight"]
    hot: [m]
  - title: "4. A small step"
    text: "Every weight moves a tiny bit in the direction that lowers the loss. The same email now gives 0.55. And then the next one."
    links: ["x ~> m", "m ~> p: 0.55"]
:::

After many thousands of rounds, w1 and w2 are clearly positive and w3 is clearly negative. Nobody told the model that known senders are harmless.

## The loss: how wrong was that?

Why not simply count how many emails are right? Look at three models that see the same spam email:

| Model | Says | Decision | How good is it really? |
|---|---|---|---|
| A | 0.51 | spam, correct | only just |
| B | 0.99 | spam, correct | very good |
| C | 0.49 | no spam, wrong | almost as good as A |

By counting, A and B are the same, and C is a complete failure. But C is one hair's breadth from A. **Counting doesn't see progress**, and without visible progress there's no direction.

The usual loss for yes-or-no questions, **cross-entropy**, looks at how much probability the model gave to the right answer:

:::bars
title: The surer and the more wrong, the more expensive
unit: ""
caption: "Cross-entropy, when spam is the right answer. The value is −ln(p), rounded."
items:
  - {label: "says 0.99", value: 0.01}
  - {label: "says 0.7", value: 0.36}
  - {label: "says 0.5", value: 0.69}
  - {label: "says 0.1", value: 2.3}
  - {label: "says 0.01", value: 4.6}
:::

Being unsure costs a little. Being **sure and wrong** costs a lot. For numbers such as prices, people usually take the squared difference. The idea is the same.

:::quiz
questions:
  - q: "The model says 0.01 for spam, and the email was spam. Why is the loss so large?"
    options: ["Because spam is rare", "Because the model was very sure and wrong", "Because 0.01 is a small number and small numbers count more", "Because the learning rate is too high"]
    answer: 2
    why: "It gave the right answer just one percent. That's exactly what should hurt most."
  - q: "What does the gradient of a weight tell you?"
    options: ["How important the weight is to people", "The best possible value of the weight", "How many examples are still missing", "In which direction and how strongly the loss changes if you turn the weight"]
    answer: 4
    why: "It only knows the slope right here, not where the valley is. That's why you go in many small steps."
:::

## How big should the step be?

The gradient says **which way**. How **far**, you have to decide. That number is the **learning rate**, and hardly any other setting ruins training so often.

Take a valley that you can work out by hand. The best weight is 3, and we start at 0.

:::compare
title: Three learning rates, ten steps each
tabs:
  - label: Too small (0.01)
    text: |
      0 → 0.06 → 0.12 → 0.18 → … after ten steps we're at **0.55**.

      The direction is right. At this pace it takes hundreds of steps. On a large model, you pay for each of them.

      **You see:** the loss falls, but painfully slowly.
  - label: Good (0.3)
    text: |
      0 → 1.8 → 2.52 → 2.81 → … after ten steps we're at **2.9997**.

      **You see:** steep at the start, then flat.
  - label: Too large (1.1)
    text: |
      0 → 6.6 → −1.3 → 8.2 → −3.2 → … each step jumps over the valley and lands **higher on the other side**.

      **You see:** the loss rises, swings, and in the end says `NaN`, "not a number".
:::

In practice, you often begin with small steps (**warm-up**), then take normal ones, and make them smaller towards the end. And you leave the step for each weight to a method such as **Adam**, which adapts it. But you still set the basic learning rate yourself.

## In handfuls

We have 80,000 emails. How many do we look at before taking a step?

**All of them?** Then the direction is very exact, but you read everything to move once. **A single one?** Then you move quickly, but one odd newsletter pulls you the wrong way.

So you take a random handful, 64 for example. That's a **batch**. The direction is roughly right, and graphics cards compute 64 examples nearly as fast as one.

:::cards
title: Four words that get mixed up
items:
  - {front: "Batch", back: "The handful of examples you look at before one step. For us, 64."}
  - {front: "Step", back: "One change to all weights. One batch, one step."}
  - {front: "Epoch", back: "One pass through all the data. 80,000 ÷ 64 = **1,250 steps**."}
  - {front: "Hyperparameter", back: "A setting that **you** choose, such as batch size or learning rate. The weights are what the model learns itself."}
:::

In code, the loop is short. It looks like this for a tiny model and for a very large one:

```python
for epoch in range(5):
    for x, y in batches(train, size=64):
        guess = model(x)               # 1. predict
        loss = loss_fn(guess, y)       # 2. measure
        loss.backward()                # 3. gradient for every weight
        optimizer.step()               # 4. small step
        optimizer.zero_grad()          # clear up before the next batch
    print(epoch, loss_on(validation))  # data it doesn't learn from
```

The last line is the most important one for you. The loss on the training data nearly always falls. **Whether the model is any good is shown by data it doesn't learn from.** The next lesson is about that.

:::sort
prompt: What's probably the reason?
buckets: [Learning rate too small, Learning rate too large, Learning too long]
items:
  - {text: "The loss swings up and down and then becomes NaN", into: Learning rate too large, why: "Every step jumps over the valley."}
  - {text: "After an hour the loss has fallen from 0.69 to 0.68", into: Learning rate too small, why: "The direction is right, but the steps are tiny."}
  - {text: "Training loss falls, validation loss has been rising for three epochs", into: Learning too long, why: "The model is learning its examples by heart. Take the version from before that."}
:::

:::note
kind: tip
title: The most useful test takes one minute
text: "Take **a single batch** and train on it a few hundred times. The loss has to go to almost zero. If it doesn't, there's a mistake in the code or the data, and you've found it before renting a graphics card for a week."
:::

:::video
youtube_id: IHZwWFHWa-w
title: "Gradient descent, how neural networks learn"
channel: 3Blue1Brown
minutes: 20
why: "Shows the hillside in fog as a picture, and what it means when there are 13,000 weights and not just one."
:::

:::think
prompt: |
  You train on 1,000,000 examples with a batch size of 500, for 3 epochs. One step takes 0.2 seconds. How many steps is that, and how long does it take? A colleague wants to use a batch of 1,000 "so that it takes half as long". What do you say?
answer: |
  One epoch is 1,000,000 ÷ 500 = 2,000 steps, so three are 6,000 steps. At 0.2 seconds that's 1,200 seconds, **20 minutes**.

  With 1,000 per batch, there are only 3,000 steps. Whether that saves time depends on how long one of them takes. If the graphics card was only half busy, a step takes hardly any longer, and it does help. If it was already full, a step takes twice as long and nothing is gained.

  There's a second point. The model gets half as many corrections. Often you have to raise the learning rate for it to get equally far, and that can make training less stable. So the honest answer is: try it, and compare **the validation loss after the same time**, not the number of steps.
:::
