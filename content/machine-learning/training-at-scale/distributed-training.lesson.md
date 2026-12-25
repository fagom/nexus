---
title: One model on hundreds of GPUs
level: staff
minutes: 15
summary: "A 70B model needs 14 times the memory of one GPU, and a rented cluster costs money every second, even when it's waiting. How to split it up, save it and keep it running."
outcomes:
  - Calculate the memory needed for training and explain why it's so much
  - Choose between data, tensor and pipeline parallelism depending on the network
  - Plan checkpoints based on how often something breaks
  - Find silent waste that no error message reports
key_points:
  - Training needs about 16 bytes per parameter, eight times as much as the weights alone.
  - First split the state (ZeRO, FSDP), then the calculation, and only as far as necessary.
  - What talks a lot belongs in one machine. What talks little may cross the network.
  - One GPU stops them all. So plan failure as normal operation.
  - Measure useful tokens per GPU hour. Everything else hides waste.
references:
  - {kind: article, title: "The Ultra-Scale Playbook", url: "https://huggingface.co/spaces/nanotron/ultrascale-playbook", source: Hugging Face, minutes: 180, why: "The most complete free guide, based on thousands of measured runs. Read it chapter by chapter."}
  - {kind: article, title: "How To Scale Your Model", url: "https://jax-ml.github.io/scaling-book/", source: Google DeepMind, minutes: 120, why: "Teaches you to work out beforehand where a run will wait."}
  - {kind: paper, title: "ZeRO: Memory Optimizations Toward Training Trillion Parameter Models", url: "https://arxiv.org/abs/1910.02054", source: Microsoft, minutes: 35, why: "The idea of splitting the state, which FSDP uses too."}
  - {kind: docs, title: "Getting Started with FSDP2", url: "https://docs.pytorch.org/tutorials/intermediate/FSDP_tutorial.html", source: PyTorch, minutes: 20, why: "What it looks like in code, including checkpoints."}
  - {kind: code, title: "Machine Learning Engineering Open Book", url: "https://github.com/stas00/ml-engineering", source: Stas Bekman, minutes: 60, why: "Notes from the practice of large runs. Particularly good on networks and failures."}
interview:
  - q: You have 512 GPUs in 64 machines with 8 each. How do you lay out a 70B model?
    level: staff
    a: "The state is around 1.1 TB, plus activations. One machine has 640 GB, so I need at least two, better four, for one copy. Inside a machine I'd use tensor parallelism across 8 GPUs, because it needs the fast connection. Across machines, either FSDP or pipeline stages of four machines. That gives 16 copies working in parallel on different data. I'd begin with the simplest layout that fits, often FSDP alone, measure tokens per GPU hour, and only add tensor parallelism if communication dominates."
  - q: How often do you save a checkpoint?
    level: staff
    a: "I weigh up saving against lost work. According to Young's formula, the best interval is roughly the root of twice the saving time times the mean time between failures. With 30 seconds of real interruption and a failure every 12 hours, that's about 27 minutes. If I save asynchronously, so that training pauses only for the copy into main memory, the interval gets shorter. I also test loading regularly, because a checkpoint nobody has ever loaded isn't one."
---
Aditi's lab has rented 512 GPUs to train a model with 70 billion parameters. They work it out: at 2 bytes each, 140 GB. A GPU has 80 GB. "Two per copy are enough."

Ten lines of code, start, and:

```text
torch.OutOfMemoryError: CUDA out of memory.
```

With two GPUs. With four. **With eight as well.**

## Where does the memory go?

The weights are the smallest part. In training, for every parameter there's also the gradient, plus what the optimiser Adam remembers: two running averages and an exact copy.

```text
weights            2 bytes
gradient           2 bytes
Adam              12 bytes
                  ────────
                  16 bytes × 70 billion = 1,120 GB
```

That's 14 GPUs, and not a single example has gone through yet. The intermediate results (*activations*) come on top. For these there's a trade: store only some of them and recompute the rest when going backwards. Costs a little computing time, saves a great deal of memory.

## Three ways to split

:::compare
title: What do you split?
tabs:
  - label: The data
    text: |
      **Data parallel.** Every GPU has the same model and reads different texts. At the end of each step, all of them average their gradients.

      Simple and very good. But every GPU needs the *whole* state, 512 times the same 1,120 GB.

      **ZeRO and FSDP** repair this: everyone keeps only a part, and fetches the weights of a layer just before it's needed.
  - label: The tables
    text: |
      **Tensor parallel.** Each multiplication is cut up. Eight GPUs each calculate an eighth **of the same layer** and put the results together straight away.

      That happens several times **per layer**. So they talk constantly, and it only works over the very fast connection within one machine.
  - label: The layers
    text: |
      **Pipeline parallel.** The first machine calculates layers 1 to 20, the second 21 to 40, and so on, like an assembly line.

      Little to transfer, only between the stages. But at the start and end of each batch, some stand idle, and the longer the line, the more.
:::

Which way fits where is decided by **the wiring**. Within a machine, the GPUs exchange data about ten times as fast as across the network.

:::slides
title: Draw the network first, then split
nodes:
  g1: gpu 0,0 GPU 1 | an eighth of each layer
  g2: gpu 0,3 GPU 8 | an eighth of each layer
  n1: zone 5,1.5 Machine 1 | layers 1–20
  n2: zone 9.4,1.5 Machine 2 | layers 21–40
  k: zone 14,1.5 Other copies | different data
frames:
  - title: "Inside: chatty"
    text: "Tensor parallelism between the 8 GPUs of one machine. They exchange something several times per layer. Here the wires are thick enough."
    links: ["g1 <-> g2: constantly"]
    hot: [g1, g2]
  - title: "Between neighbours: quiet"
    text: "Pipeline stages between machines. Only the result of layer 20 travels across. The network can cope with that."
    links: ["g1 -> n1", "g2 -> n1", "n1 ~> n2: once per batch"]
    hot: [n1, n2]
  - title: "Between copies: rare"
    text: "Data parallelism right on the outside. Once per step, gradients are averaged, and part of that runs while calculation continues."
    links: ["n1 -> n2", "n2 <-> k: once per step"]
    hot: [k]
:::

Aditi first had it the other way round and used 19% of the computing power. Nothing was broken. **The wrong GPUs were talking to each other.**

:::quiz
questions:
  - q: "Why don't you do tensor parallelism across different machines?"
    options: ["It isn't possible", "The exchange happens several times per layer, and the network is too slow for that", "The results would be wrong", "It needs too much memory"]
    answer: 2
    why: "It works, but the GPUs then mostly wait. What's exchanged often belongs on the fastest wire."
  - q: "What does FSDP save compared with plain data parallelism?"
    options: ["The state that each GPU had to hold in full before", "Computing time per step", "Storage for the training texts", "The number of steps"]
    answer: 1
    why: "In return, weights have to be sent back and forth. So it swaps memory for communication."
:::

## A GPU must never wait

The profile shows: 1.1 seconds of calculating, 0.7 seconds of **nothing**. Over and over. The GPUs are waiting for text.

It's read from a file, unpacked and tokenized while the most expensive machine in the building looks on. The remedy is ordinary: **tokenize everything beforehand**, load the next batches in the background, and keep several of them ready. After that there's no gap.

It also has to be able to restart at the same place. If the data loader starts from the beginning after a crash, the model reads some texts twice and others never.

## Something breaks every day

At 3:41, Aditi's phone rings. GPU 3 in machine 27 isn't answering. The other 511 are healthy, and **all 512 are standing still**, because every step needs everybody.

That's not bad luck. If one GPU fails once every 5 years on average, with 512 of them you have a failure **about every three and a half days**, and with cables, network cards and memory it's more often. With 16,000 GPUs it's every few hours.

So you save the state regularly. How often? Too rarely, and you lose a lot of work. Too often, and you do nothing but save.

:::bars
title: "What a 12-hour failure rhythm costs"
unit: "%"
caption: "Lost time when saving halts everything for 30 seconds. Rough calculation. The best is in the middle, around 27 minutes."
items:
  - {label: "save every 5 min", value: 10.3}
  - {label: "every 27 min", value: 3.7}
  - {label: "every 2 h", value: 8.8}
  - {label: "every 6 h", value: 25.1}
:::

It gets better if training hardly waits. The state is quickly copied into main memory, and written to disk in the background while calculation continues. Each GPU writes its own part.

:::order
prompt: A GPU dies at 3:41. What should happen, without waking anyone?
items:
  - "Notice after a short time that one part isn't answering"
  - "Stop the job everywhere"
  - "Take the machine out and put a reserve in its place"
  - "Load the last complete checkpoint, including the position in the data"
  - "Carry on, and report the machine for repair"
why: "Each of these steps by hand takes minutes to hours, times many failures. Reserve machines cost money, and they're cheaper than 512 waiting GPUs."
:::

## Running, and still wrong

Day 34, no failure for three days, everything green. Aditi calculates: they should be at step 390,000. They're at **341,000**. Nobody has reported anything.

:::cards
title: Three kinds of silent trouble
items:
  - {front: "Slow", back: "**A straggler.** One GPU is hot and clocks down. All the others wait for it with every step. Measure the time **per machine**, not just the average."}
  - {front: "Wrong", back: "**A miscalculating GPU.** Rare, but with thousands it happens: a wrong number without an error. Watch the size of the gradients, and occasionally let two machines do the same calculation."}
  - {front: "Pointless", back: "**The loss has been stuck for two days**, because the learning rate no longer fits or a batch of texts is broken. Keep an eye on the curve and evaluate small tests regularly, not only at the end."}
:::

One number sums it all up: **useful tokens per GPU hour**. Useful means that they went into the model you're keeping. Steps repeated after a crash don't count. Look at this one first in the morning.

:::sort
prompt: Where do you look first?
buckets: [Splitting and network, Data loading, Failures]
items:
  - {text: "GPUs show regular gaps at the start of each step", into: Data loading, why: "They're waiting for the next batch."}
  - {text: "With 8 GPUs 90% utilised, with 64 only 35%", into: Splitting and network, why: "As soon as it goes beyond one machine, it gets slow."}
  - {text: "Every step is fast, but after a week 15% of the steps are missing", into: Failures, why: "Repeated steps and restarts eat the time."}
  - {text: "A step takes 1.8 s in place of 1.2 s since machine 40 was exchanged", into: Splitting and network, why: "Probably a straggler or a slow cable. Everyone waits for the slowest."}
:::

:::video
youtube_id: 4i76hmmnJEo
title: "How LLMs use multiple GPUs"
channel: Simon Oz
minutes: 12
why: "Shows the kinds of splitting as an animation. Good for the picture in your head before you read the Playbook."
:::

:::think
prompt: |
  You're to train a model with 13 billion parameters, on 8 machines with 8 GPUs of 80 GB each. A colleague suggests combining tensor, pipeline and data parallelism "as the big ones do". What do you calculate, and what do you suggest?
answer: |
  13 billion × 16 bytes = **208 GB** of state. One machine has 640 GB. So a full copy including activations fits into **one** machine, with room to spare.

  So: **FSDP across all 64 GPUs**, no tensor and no pipeline parallelism. Per GPU that's 208 ÷ 64 ≈ 3.3 GB of state, and the rest is free for large batches. One mechanism, supported directly by PyTorch, and half as many things that can break.

  If the network turns out to be the brake, the next step is FSDP only within a machine and plain data parallelism between the eight machines. Then less crosses the network. Each GPU would hold 26 GB of state, and that fits.

  **In general:** the big ones combine three kinds because their models force them to. Every further kind costs weeks of work and searching for mistakes. Take the simplest layout that fits, and measure.
:::
