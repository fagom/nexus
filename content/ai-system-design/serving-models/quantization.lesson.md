---
title: Quantization
level: advanced
minutes: 11
summary: Store the numbers more coarsely, and the model becomes smaller, faster and cheaper. How far you can go, and how you notice it's too far.
outcomes:
  - Explain why fewer bits save memory and time
  - Choose a format for a given purpose
  - Test whether quality has suffered
key_points:
  - A model consists of billions of numbers. Coarser numbers take up less space.
  - Writing gets faster too, since less has to be fetched from memory.
  - At 8 bits the loss is mostly tiny. At 4 bits you have to check. Below that it gets risky.
  - Test with your own tasks. Averages hide the cases that break.
references:
  - {kind: docs, title: Quantization overview, url: "https://huggingface.co/docs/transformers/main/en/quantization/overview", source: Hugging Face, minutes: 12, why: "Compares the many methods in one table. Good for choosing."}
  - {kind: docs, title: Quantization in vLLM, url: "https://docs.vllm.ai/en/latest/features/quantization/", source: vLLM, minutes: 10, why: "What is supported in operation, on which hardware."}
  - {kind: paper, title: "GPTQ", url: "https://arxiv.org/abs/2210.17323", source: Frantar and others, minutes: 30, why: "The method that made 4-bit models popular. The introduction is enough to understand the idea."}
interview:
  - q: Why does quantization speed up decode more than prefill?
    level: advanced
    a: During decode, the limit is how fast the weights come out of memory. If they're half as large, they arrive in half the time. Prefill is limited by calculation. Smaller numbers only help there if the hardware can calculate with them directly and has special units for it, as with FP8 on current GPUs. With 4-bit weights that are converted back before each calculation, prefill hardly gains anything.
  - q: You serve a 4-bit version to save money. How do you know it's good enough?
    level: intermediate
    a: I run my own evals with both versions and compare case by case, not only the average. I look especially at long contexts, maths, code, tool calls and rarer languages, since those suffer first. If I can, I send a small share of real traffic to it and compare. I also check that a smaller model at higher precision isn't the better deal for the same memory.
deeper: [inference/quantization]
---
How far is it to the station? "1,243.7182 metres" is precise. "About 1.2 kilometres" is quicker to say, and just as useful for walking there.

A model consists of billions of numbers, its **weights**. Normally each is stored with 16 bits. Is that much precision really necessary? In most cases it isn't. **Quantization** means storing them more coarsely.

## Smaller and faster at the same time

First the simple part. Half the bits, half the memory:

:::bars
title: Memory for the weights of a 70B model
unit: GB
caption: "Only the weights. The KV cache comes on top, which is why a smaller model also has room for more users."
items:
  - {label: "16 bits", value: 140}
  - {label: "8 bits", value: 70}
  - {label: "4 bits", value: 35}
:::

At 16 bits you need two large GPUs or more. At 4 bits, the weights fit on one.

The second part surprises many people. It also gets **faster**. When writing, the GPU spends most of its time waiting for weights from memory. If they're half as large, they arrive in half the time.

:::slides
title: Why smaller also means faster
nodes:
  m: db 0,1.5 Memory | weights
  g: gpu 6,1.5 Processor
  t: doc 11,1.5 Tokens
frames:
  - title: 16 bits
    text: For each token, 140 gigabytes have to pass through the line. The processor does its part quickly and then waits for the rest.
    links: ["m ~> g: 140 GB per token", "g ~> t: 1 token"]
  - title: 8 bits
    text: Half the weights' volume, half the waiting time. Nearly twice as many tokens arrive in the same time.
    links: ["m ~> g: 70 GB", "g ~> t: about 2 tokens"]
  - title: And more room
    text: The memory that's been freed can hold caches. So more users can ride along, and each token gets even cheaper.
    links: ["m <-> g: more users"]
:::

## How do you make a number smaller?

Suppose a group of weights lies between −0.8 and +0.8. With 4 bits you have only 16 steps. So you place 16 marks evenly in this range and move each weight to the nearest one. You also note the range, so that the original can be roughly restored.

That causes an error with each number. The art lies in keeping the *sum* of the errors small:

- **Small groups.** Each few hundred weights get their own range. So a single outlier doesn't spoil the precision for all the others.
- **Compensate.** Methods such as GPTQ round one weight and adjust the next so that the result of the calculation stays nearly the same.
- **Protect the important ones.** AWQ uses sample texts to find out which weights matter, and treats those with more care.

:::compare
title: Common formats
tabs:
  - label: FP8
    text: |
      8 bits, and still a floating-point number. Current data-centre GPUs calculate with it **directly**.

      **Loss:** hardly measurable for most tasks. **Today's standard** for operation. Many models are published in this form.
  - label: INT4 and FP4
    text: |
      4 bits, usually only for the weights.

      **Loss:** small on average, and noticeable with difficult tasks. **Good for** tight memory, your own computer, and generous GPUs of the newest generation, which support 4 bits directly.
  - label: 2 to 3 bits
    text: |
      For experiments and very small devices.

      **Loss:** clear. A smaller model with more bits is usually better.
:::

The **KV cache** can be stored more coarsely too, for example with 8 bits. Then twice as many conversations fit.

:::quiz
questions:
  - q: "You have 40 GB of memory. Which is likely to be better?"
    options: ["A 140B model with 2 bits", "A 280B model with 1 bit", "It makes no difference", "A 70B model with 4 bits"]
    answer: 4
    why: "Down to about 4 bits, more parameters are usually the better deal. Below that, the damage grows quickly. But check your own tasks."
  - q: "Why doesn't the rounding destroy the model completely?"
    options: ["The errors go in both directions and largely cancel out, and the knowledge is spread over very many weights", "The weights are all the same", "The GPU corrects them", "Rounded weights are ignored"]
    answer: 1
    why: "No single weight is indispensable. That's also why it goes wrong gradually and not suddenly."
:::

## Where it breaks first

"Only 1% worse in the benchmark" sounds harmless. But the loss isn't spread evenly. These suffer first:

- **long chains of thought**, because small errors add up over many steps
- **exact things:** code, maths, tool calls in a strict form
- **rare things:** small languages, special fields
- **long contexts**

A pleasant chat hardly notices anything, while a coding agent may fail twice as often.

:::sort
prompt: How risky is a 4-bit version here?
buckets: [Low risk, Test carefully]
items:
  - {text: "Sort emails by topic", into: Low risk, why: "Short and simple. Check it briefly."}
  - {text: "An agent that calls 40 tools in a row", into: Test carefully, why: "A small error rate for each step becomes a large one over forty."}
  - {text: "Summaries of news articles", into: Low risk, why: "The model is good at it, and small differences don't matter."}
  - {text: "Contracts in Estonian", into: Test carefully, why: "Rare language and exact content, two weak points at once."}
:::

Therefore: **your own tests, case by case**, with the original and the coarse version side by side. Don't just look at the average, but at the cases that were right before and are wrong now.

:::note
kind: tip
title: Is your provider quantizing?
text: "If you rent an open model, the same name can mean different things. One provider serves it with 16 bits, another with 4, at a lower price. Ask, or test both with the same questions. That explains many a mysterious difference in quality."
:::

:::order
prompt: You want to operate your model more cheaply. What do you do?
items:
  - Run your tests with the original as a comparison
  - Try the 8-bit version
  - If it's just as good, test it under real load
  - Try 4 bits only if memory is still short
  - Keep watching a sample in operation
why: "8 bits usually bring the largest gain for the smallest risk. The step to 4 has to be justified by a real need."
:::

:::video
youtube_id: 0VdNflU08yA
title: "Quantization explained with PyTorch"
channel: Umar Jamil
minutes: 50
why: "If you want to know exactly how ranges, scales and rounding work. With code, and calmly explained. The first fifteen minutes give you the idea."
:::

:::think
prompt: |
  A 4-bit version saves you half of your GPUs, $20,000 a month. In your tests the share of solved tasks falls from 84% to 81%. Do you switch?
answer: |
  First ask whether the three points are real. With 200 test tasks, that's six cases, which may be chance. Repeat it with more. If they're real, look at which tasks fail. Perhaps they're all of one kind, such as long agent runs. Then you can keep the original for those and serve everything else with 4 bits, and get most of the savings without the loss. Then compare with what a failure costs. At 100,000 tasks a month, three points are 3,000 additional failures. If each costs more than seven dollars in repairs or lost customers, the savings are gone. And check the step in between: 8 bits often bring half of the savings with no measurable loss at all.
:::
