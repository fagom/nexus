---
title: Neural networks from one neuron up
level: intermediate
minutes: 14
summary: "A neuron adds things up and bends the result. Stack enough of them, and they find features nobody could have described."
outcomes:
  - Calculate the output of one neuron by hand
  - Explain why a network without a bend in it gains nothing from more layers
  - Count the parameters of a small network and estimate its memory
  - Choose a suitable kind of network for the shape of your data
key_points:
  - A neuron is a weighted sum plus a bend.
  - Without the bend, any number of layers collapses into a single one.
  - Hidden layers learn their own intermediate questions. That's the point of deep learning.
  - Backpropagation passes the blame back from the last layer to the first. Everything else is the usual training loop.
  - An architecture is an assumption about the data. For tables, trees are often better.
references:
  - {kind: article, title: "TensorFlow Playground", url: "https://playground.tensorflow.org/", source: TensorFlow, minutes: 10, why: "Watch a small network learn in your browser. Take away the hidden layer and see what it can no longer do."}
  - {kind: article, title: "Calculus on Computational Graphs: Backpropagation", url: "https://colah.github.io/posts/2015-08-Backprop/", source: Christopher Olah, minutes: 15, why: "The clearest explanation of why going backwards is so much cheaper than going forwards."}
  - {kind: course, title: "CS231n: Neural Networks Part 1", url: "https://cs231n.github.io/neural-networks-1/", source: Stanford, minutes: 25, why: "Activation functions, their weaknesses, and how to count parameters."}
  - {kind: article, title: "Neural Networks, Manifolds, and Topology", url: "https://colah.github.io/posts/2014-03-NN-Manifolds-Topology/", source: Christopher Olah, minutes: 20, why: "Shows in pictures how layers bend space until the classes can be separated."}
interview:
  - q: Why does a neural network need non-linear activations?
    level: beginner
    a: Because a weighted sum of weighted sums is again just a weighted sum. Without a bend, a hundred layers could be replaced by one, and it could only draw straight lines. The activation in between, such as ReLU, lets each layer build something on the previous one that a straight line can't express.
  - q: When would you not use a neural network?
    level: intermediate
    a: With ordinary tables of a few thousand to a few million rows. There, gradient-boosted trees such as XGBoost or LightGBM are usually as good or better, train in minutes, cope with missing values and different scales, and are easier to explain. I'd use a network when the input is raw, such as text, images or sound, when I need embeddings for very many IDs, or when several goals are to be learned together.
---
You look at an email and know straight away that it's spam. How?

There's a link in it: a little suspicious. Seven exclamation marks: rather suspicious. But the sender has been writing to you for six years: **very reassuring**.

You've weighed up evidence. Some counted for more, some for less, and some against. That's exactly what a neuron does.

## One neuron

A neuron takes numbers, multiplies each by a weight and adds them up. Then a small function squeezes the result into a useful range.

```text
links = 1,  exclamation marks = 7,  known sender = 0

1 × 0.8  +  7 × 0.3  +  0 × (−4.0)  −  1.5   =  1.4
                                       └ bias: the threshold for getting started
squeeze(1.4) = 0.80      → 80% spam
```

If the sender is known, the sum is −2.6, and that makes 7%. The same email, from a friend.

That's all. **A weighted sum and a bend.** The rest of this lesson is about what happens when you use many of them.

## What one neuron can't do

The security team reports: a link from a friend is fine. A stranger saying hello is fine. **A stranger with a link** is dangerous.

And there's a second pattern: an account that's been taken over sends *no* link, but asks for a gift card, and does so from a **known** sender. So it's dangerous when "stranger" and "link" are both there, **or** when both are missing and a gift card is mentioned.

Try drawing that as one straight line between "good" and "bad". It doesn't work. One neuron can only draw straight lines.

The solution is simple: ask **intermediate questions** first.

:::slides
title: How a second layer solves the problem
nodes:
  a: doc 0,0 Stranger?
  b: doc 0,1.5 Link?
  c: doc 0,3 Gift card?
  h1: model 5,0 stranger + link
  h2: model 5,3 known + gift card
  o: guardrail 10.4,1.5 Danger?
frames:
  - title: "Only one layer"
    text: "All the evidence goes straight into one sum. It can say \"link counts +2\", but not \"a link counts only if the sender is a stranger\"."
    links: ["a -> o", "b -> o", "c -> o"]
  - title: "First intermediate question"
    text: "One neuron gives a signal only if **both** come together, a stranger and a link."
    links: ["a ~> h1", "b ~> h1"]
    hot: [h1]
  - title: "Second intermediate question"
    text: "Another one watches for known senders who want gift cards."
    links: ["a ~> h2", "c ~> h2"]
    hot: [h2]
  - title: "Then decide"
    text: "The last neuron has an easy job: if one of the two gives a signal, it's dangerous. **The middle layer has turned a hard question into an easy one.**"
    links: ["a -> h1", "b -> h1", "a -> h2", "c -> h2", "h1 ~> o", "h2 ~> o"]
    hot: [o]
:::

Here **I** chose the intermediate questions. With a photo of a digit, that isn't possible. "Is there a loop at the top?" You could write such questions for years.

And this is the central idea of deep learning: **you provide empty neurons, and training decides what each one looks for.** In image networks, the first layers turn out to find edges, later ones find eyes and wheels, and the last ones find faces and cars. Nobody told them to.

## Why it needs the bend

You could think: adding up is adding up, so just stack more layers. But a sum of sums is only another sum:

> "Double it, then triple it" is the same as "times six".

A hundred layers like that can be replaced by a single one. Only the **bend in between** (the *activation function*) stops the layers from collapsing. The most common is laughably simple. **ReLU** says: if it's negative, make it zero. Otherwise leave it.

:::quiz
questions:
  - q: "Someone removes all the activation functions from a network with 50 layers. What can it still do?"
    options: ["Exactly as much as a single layer", "The same, only more slowly", "Nothing, it gives only zeros", "More, because no information is cut off"]
    answer: 1
    why: "Weighted sums of weighted sums stay weighted sums. The other 49 layers only cost time."
  - q: "What do the neurons in the middle layers learn?"
    options: ["What a person wrote into the labels", "Random things that don't matter", "Intermediate questions that turned out useful for the final result", "Each one memorises one example"]
    answer: 3
    why: "Nobody gives them a target. They're only adjusted so that the last layer has an easier time, and useful features come out of that."
:::

## Learning, with the blame passed back

Training is the loop you already know: guess, measure the loss, compute the slope, take a small step. Only one question is new. If the result is wrong, **which of the thousands of weights was at fault**, including those right at the front?

**Backpropagation** answers it in the way a company would. The last layer hears: "Too high." It looks at who contributed to that and passes the blame on, in proportion to the weight. That layer does the same with the one before. One pass backwards, and every weight knows its share.

The good thing about it: this costs only about two to three times as much as one pass forwards, **no matter how many weights there are**. Without that, models with billions of weights would be unthinkable.

:::cards
title: Why deep networks were hard for a long time, and what helps
items:
  - {front: "The signal gets weaker from layer to layer", back: "**Residual connections.** Each layer only adds something to what it received. So there's a direct road through, for the signal and for the blame."}
  - {front: "The numbers drift into the very large or very small", back: "**Normalisation.** Bring the numbers back to a sensible size between layers, with LayerNorm for example."}
  - {front: "A neuron gives only zeros and never learns again", back: "**A softer bend.** GELU and similar functions still let a little through below zero."}
  - {front: "It learns the examples by heart", back: "Dropout, weight decay, more data: the same remedies as for every model."}
:::

## Counting parameters

"A model with 70 billion parameters." You can now work out what that means. Between two layers there's one weight for **every pair** of neurons, plus one bias per neuron.

Take an image of 28 × 28 points, so 784 inputs. Then 128 neurons, then 10 outputs:

```text
784 × 128 + 128  =  100,480
128 × 10  + 10   =    1,290
                    ───────
                    101,770 parameters
```

Each one is a number that has to be stored. With 2 bytes each, that's 0.2 MB here. With **70 billion, it's 140 GB**. That's why large models don't fit on one graphics card.

## Which network for which data?

All the famous names are made of the same bricks. What differs is **who is connected to whom**. And each choice is an assumption about the data.

:::compare
title: The architecture says what you assume
tabs:
  - label: Everything with everything
    text: |
      **MLP.** Assumes nothing. Good as a building block and for a short list of numbers. For images it would be wasteful, because it would have to learn a cat anew for every position.
  - label: Images
    text: |
      **CNN.** Assumes: what matters is close together, and an edge looks the same everywhere. So a small window slides over the image. Few weights, much learned from few images.

      With very large amounts of data, *vision transformers* have caught up or overtaken it.
  - label: Text
    text: |
      **Transformer.** Assumes little about distance. Every word may look at every other one. That needs much data and computing power, and it rewards you for both. The next lessons are about it.
  - label: Tables
    text: |
      **Often no network at all.** Age, income, number of orders: here **decision trees** (XGBoost, LightGBM) are hard to beat. They train in minutes and don't mind gaps.
:::

:::sort
prompt: What would you try first?
buckets: [Decision trees, CNN or vision transformer, Text transformer]
items:
  - {text: "Loan defaults from 40 columns and 200,000 rows", into: Decision trees, why: "A classic table. A network would be more work for little or no gain."}
  - {text: "Find scratches on photos of car doors", into: CNN or vision transformer, why: "Neighbouring points belong together. Take a network trained on other images and adapt it."}
  - {text: "Tell whether a review is happy or angry", into: Text transformer, why: "The meaning depends on words that may be far apart."}
  - {text: "Predict tomorrow's sales per shop from last month's figures", into: Decision trees, why: "Weekday, holiday, sales last week: a table again."}
:::

:::video
youtube_id: aircAruvnKk
title: "But what is a neural network?"
channel: 3Blue1Brown
minutes: 18
why: "The network with handwritten digits, animated. You see what the layers are supposed to do, and where the 13,000 weights are."
:::

:::think
prompt: |
  A team recognises 10 kinds of screws from photos. It takes the photo (200 × 200 points, 3 colours), puts every point into one long list, and connects it to 1,000 neurons. How many weights does the first layer alone have? There are 2,000 photos. What do you expect, and what do you suggest?
answer: |
  200 × 200 × 3 = 120,000 inputs, times 1,000 neurons, makes **120 million weights** in the first layer alone. With 2,000 photos, that's 60,000 weights per photo. The network will learn the photos by heart and fail on new ones.

  It also has to learn a screw at the top left and one at the bottom right as if they were different things, because every point has its own weights.

  **Better:** take a finished image network that was trained on millions of general photos. It already knows edges, threads and shapes. Then train only a new last layer with 10 outputs, so a few thousand weights. Mirror and rotate the photos to get more examples. That's called *transfer learning*, and for small amounts of data it's nearly always the right start.
:::
