---
title: Scaling laws
level: intermediate
minutes: 13
summary: "How good a large model will be can be predicted from small ones. What that means for size, data and budget, and why everyone deliberately breaks the best-known rule."
outcomes:
  - Read a scaling curve and use it for a prediction
  - Explain the Chinchilla result in one sentence
  - Justify why models are trained for longer than is "optimal"
  - Name the three dials pretraining, post-training and thinking time
key_points:
  - The loss falls evenly with computing effort, on a straight line if both axes are logarithmic.
  - "For a fixed training budget, about 20 tokens per parameter is a good balance."
  - If you serve a model millions of times, a smaller one trained for longer pays off.
  - Good public text is finite. That's why quality, synthetic data and other training are becoming more important.
  - Thinking longer when answering is a third way of getting better results.
references:
  - {kind: paper, title: "Scaling Laws for Neural Language Models", url: "https://arxiv.org/abs/2001.08361", source: OpenAI, minutes: 40, why: "The 2020 paper that drew the straight lines."}
  - {kind: paper, title: "Training Compute-Optimal Large Language Models", url: "https://arxiv.org/abs/2203.15556", source: DeepMind, minutes: 35, why: "Chinchilla. Corrected the first paper and changed how everyone trains."}
  - {kind: paper, title: "Beyond Chinchilla-Optimal", url: "https://arxiv.org/abs/2401.00448", source: MosaicML, minutes: 25, why: "Includes the cost of answering, and arrives at smaller models trained for longer."}
  - {kind: article, title: "Will we run out of data to train large language models?", url: "https://epoch.ai/blog/will-we-run-out-of-data-limits-of-llm-scaling-based-on-human-generated-data", source: Epoch AI, minutes: 15, why: "Estimates how much human text there is, and when it will be used up."}
interview:
  - q: You have a budget of 10^24 FLOPs. How large do you make the model?
    level: advanced
    a: "With compute equal to 6 times N times D and D equal to 20 times N, compute is 120 times N squared. So N is the root of 1e24 divided by 120, about 9e10, so 90 billion parameters and 1.8 trillion tokens. That's the training optimum. Then I'd ask how often it will be used. With millions of requests a day, I'd rather take 15 to 30 billion parameters and correspondingly more tokens, because every answer gets cheaper by that factor."
  - q: What doesn't a scaling law tell you?
    level: intermediate
    a: "It predicts the loss, not the abilities. Whether a model suddenly calculates properly can't be read from it. It also holds only for the same data and architecture, and only within a range not too far from what's been measured. Better data shift the whole line. And it says nothing about usefulness, which arises in post-training."
---
You run an AI lab. Somebody comes to you and says:

"I'd like to train a model for ten million dollars. It takes two months. Whether it's any good, we'll only know at the end."

Nobody would sign that. And yet such sums are approved again and again. The reason is a surprising discovery: **how good it will be can be calculated fairly well beforehand.**

## A straight line

Train a tiny model, a small one and a slightly larger one. Write down the computing effort and the loss. Draw both with logarithmic axes, so that each step to the right means *ten times as much*. The points lie on a **straight line**.

:::diagram
title: "Ten times the effort, always about the same step down"
nodes:
  a: model 0,0 Tiny | loss 3.9
  b: model 4,0.9 Small | 3.4
  c: model 8,1.8 Medium | 3.0
  d: model 12,2.7 Large | 2.6, predicted
links: ["a -> b: 10×", "b -> c: 10×", "c ..> d: 10×"]
hot: [d]
caption: "Numbers are an example. The small models cost little and tell you where the large one will land."
:::

So you train a series of small models for one percent of the budget, extend the line, and know what you'll get for your money. The line also tells you something less pleasant: **every further step costs ten times as much.**

What does a smaller loss give you? You can't tell from the line. It says how well the model predicts text. That it can suddenly multiply or write working code from a certain size, you only discover by trying.

:::quiz
questions:
  - q: "Your three small models lie nicely on a line, and the large one ends up clearly above it. What do you think first?"
    options: ["Scaling laws are wrong", "The model is too good", "It needs even more GPUs", "Something is probably wrong with the run: learning rate, data or a bug"]
    answer: 4
    why: "This is one of the most useful things about the line. It tells you early that the expensive run isn't doing what it should."
  - q: "You improve the data filter. What happens to the line?"
    options: ["It gets steeper to infinity", "Nothing", "It moves down as a whole: the same effort gives less loss", "It becomes a curve"]
    answer: 3
    why: "Better data are worth as much as more computing power, and often cheaper."
:::

## One budget, two ways to spend it

The effort is 6 × parameters × tokens. With a fixed budget you can build **a large model that reads little** or **a small one that reads a lot**. Which is better?

For a long time, "large" was considered right. GPT-3 had 175 billion parameters and read 300 billion tokens, fewer than two per parameter.

In 2022, DeepMind tested it systematically and found: both should grow **together**, with about **20 tokens per parameter**. To prove it, they trained *Chinchilla*, with 70 billion parameters. It beat their own *Gopher* with 280 billion, for the same computing effort.

:::bars
title: Tokens read per parameter
unit: ""
caption: "Rounded. Up to 2021 models were large and had read little, and today it's the opposite."
items:
  - {label: "GPT-3 (2020)", value: 1.7}
  - {label: "Chinchilla (2022)", value: 20}
  - {label: "Llama 2 70B (2023)", value: 29}
  - {label: "Llama 3 70B (2024)", value: 214}
  - {label: "Llama 3 8B (2024)", value: 1875}
:::

## Why everyone goes far beyond that

Look at the last line. 1,875 instead of 20. Did they not read the paper?

They did. But Chinchilla answers one particular question: *which model is best for a fixed* ***training*** *budget?* If you run a product, you have a different one:

:::compare
title: Same quality, two routes
tabs:
  - label: "\"Optimal\" model"
    text: |
      70 billion parameters, 1.4 trillion tokens.

      **Training:** 6 × 10²³ operations.
      **Each answer:** 70 billion parameters have to be moved. Needs several GPUs.
  - label: "Smaller, trained for longer"
    text: |
      25 billion parameters, 10 trillion tokens.

      **Training:** 1.5 × 10²⁴, so **2.5 times as expensive**.
      **Each answer:** just over a third of the effort. Fits on one GPU.
:::

You pay for the training **once**. You pay for answers **every day**. With a few million conversations a day, the additional training cost is recovered after weeks. (The sizes are an example. How much longer you have to train for the same quality differs from case to case.)

:::sort
prompt: What would you choose?
buckets: [Closer to 20 tokens per parameter, Smaller and trained for longer]
items:
  - {text: "A research model that shows what's possible, with few users", into: Closer to 20 tokens per parameter, why: "Hardly any answers, so the training dominates."}
  - {text: "An assistant for 50 million people", into: Smaller and trained for longer, why: "Answering is by far the larger bill."}
  - {text: "A model that's to run on a phone", into: Smaller and trained for longer, why: "Size is limited by the device, so only reading more is left."}
  - {text: "A teacher model that only produces training data for smaller ones, once", into: Closer to 20 tokens per parameter, why: "It has to be as good as possible, and only works for a limited time."}
:::

## There's only one internet

If you follow the rule further and further, you run into a limit. A model with 10 trillion parameters would like 200 trillion tokens. Estimates of the stock of public human text are of the order of 300 trillion, with a large uncertainty. Good, clean text is only a part of that.

:::cards
title: What do you do when the text runs short?
items:
  - {front: "Read more than once", back: "Works up to a few passes. After that it gains less and less, and the model starts memorising."}
  - {front: "Filter better", back: "Fewer but better tokens shift the line. **Often the cheapest gain.**"}
  - {front: "Synthetic data", back: "Models write exercises, explanations and code. Works well where a **checker** weeds out what's wrong. Without one, mistakes and monotony add up."}
  - {front: "Other sources", back: "Images, video, speech, and traces from the use of tools."}
:::

## A third dial

For a long time, there was only "larger". In the meantime there are three dials:

1. **Pretraining:** more parameters, more tokens.
2. **Post-training:** more practice on checkable tasks.
3. **Thinking time:** let the model write and check more before it answers.

You know the third from yourself. With two seconds you guess, with a pencil and half a minute you get it right. Same head, more time. For maths and code, a smaller model that's allowed to think can overtake a larger one that has to answer at once.

The price is of a different kind: training costs money **once**, thinking costs money and seconds **for every question**. So you use it where the question is worth it.

:::video
youtube_id: Zy23dMqk_Rs
title: "LLM Scaling Laws Explained: Kaplan vs. Chinchilla vs. Inference-Optimal"
channel: Ryan Rad
minutes: 12
why: "Compares the three viewpoints of this lesson directly with each other, with the curves."
:::

:::think
prompt: |
  You're planning a model that answers 200 million times a year. Option A: training $2 million, $0.004 per answer. Option B: smaller and trained for longer, $4 million and $0.0015 per answer. After what time does B win? And what else counts?
answer: |
  A costs 200 million × $0.004 = $800,000 a year. B costs $300,000. B saves $500,000 a year and costs $2 million more at the start. **So B only wins after four years.**

  A model rarely lives for four years. So with these numbers, **A** is the right choice, although "smaller and longer" is the fashion.

  With 2 billion answers it's the other way round: B saves $5 million a year and wins after not quite five months.

  **What else counts:** B answers faster and runs on simpler hardware, which may open up other uses. The quality of both has to be measured on your own tasks, and not only by loss. And the number of answers is a guess. I'd calculate it for a tenth and for ten times as many, and see how much the decision depends on it.
:::
