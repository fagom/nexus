---
title: LoRA, data and distillation
level: advanced
minutes: 13
summary: How training on a single GPU became possible, why the examples matter more than the method, and how a small model learns from a large one.
outcomes:
  - Explain LoRA without formulas
  - Put together a data set that the model learns the right things from
  - Describe distillation and its limits
key_points:
  - LoRA leaves the model as it is and trains a small addition to it.
  - For ordinary amounts of data, LoRA is as good as training everything.
  - A few hundred clean examples beat tens of thousands of careless ones.
  - Distillation is training a small model on the answers of a large one.
references:
  - {kind: article, title: LoRA without regret, url: "https://thinkingmachines.ai/blog/lora/", source: Thinking Machines, minutes: 25, why: "Careful experiments on when LoRA keeps up with full training, and with which settings."}
  - {kind: paper, title: "LoRA", url: "https://arxiv.org/abs/2106.09685", source: Hu and others, minutes: 30, why: "The original paper. The idea is on the first two pages."}
  - {kind: paper, title: "QLoRA", url: "https://arxiv.org/abs/2305.14314", source: Dettmers and others, minutes: 30, why: "Combines LoRA with 4-bit weights, so that large models can be trained on one graphics card."}
  - {kind: article, title: On-policy distillation, url: "https://thinkingmachines.ai/blog/on-policy-distillation/", source: Thinking Machines, minutes: 20, why: "A newer way in which the pupil writes and the teacher corrects."}
interview:
  - q: Why does LoRA need so much less memory than full fine-tuning?
    level: advanced
    a: In full training, each weight needs not only its own space but also gradients and the state of the optimizer, several times the size of the model. LoRA freezes the original weights and adds two narrow matrices to selected layers. Only those are trained, often less than one percent of the parameters, so the additional memory is small too. With QLoRA the frozen part is stored in 4 bits as well.
  - q: You have 50 customers who each want their own variant of the model. How do you serve that?
    level: advanced
    a: With one base model and 50 LoRA adapters. The adapters are small, typically tens to hundreds of megabytes, so many of them fit in memory next to one copy of the base model. Servers such as vLLM can process requests for different adapters in the same batch. With 50 fully fine-tuned models I would need 50 copies and could hardly fill any of them.
deeper: [fine-tuning/lora-peft, fine-tuning/distillation]
---
A model with 8 billion parameters is supposed to learn to write Kite's product descriptions. To train it in the classic way, you change all 8 billion numbers. This takes several large GPUs, and in the end you have a second complete model of 16 gigabytes.

Isn't that rather a lot for a slightly different writing style?

## The sticky note on the page

Researchers had a simple idea in 2021: leave the book as it is and stick notes in it.

**LoRA** freezes the original model. In certain places, small additional matrices are added, and only these are trained. When calculating, the original and the addition are summed.

:::slides
title: Full training and LoRA
nodes:
  d: dataset 0,1.5 Examples
  m: model 5,0 Base model | 8 billion
  a: model 5,3 Addition | 0.5%
  o: doc 10,1.5 Answer
frames:
  - title: "Full training: everything moves"
    text: Each of the 8 billion numbers is adjusted. During this, the GPU needs several times the size of the model.
    links: ["d ~> m: changes everything", "m ~> o"]
  - title: "LoRA: the model stays frozen"
    text: Only the small addition learns. It has perhaps 40 million numbers, half a percent. One GPU is enough.
    links: ["d ~> a: changes only this"]
  - title: When answering, both work together
    text: The knowledge comes from the base model, and the new behaviour from the addition.
    links: ["m ~> o: knowledge", "a ~> o: style"]
  - title: Exchangeable
    text: The addition is a file of perhaps 80 megabytes. A different customer or a different task gets a different addition, with the same base model.
    links: ["a ~> o: another style"]
:::

Is this a poor man's solution? For a long time it was thought so. In 2025, the company Thinking Machines tested it thoroughly. For the **amounts of data that are usual in such projects**, LoRA was **just as good** as full training, if it was set up properly. Only with very large amounts of data does the small addition become too small.

**QLoRA** goes one step further and stores the frozen model with 4 bits. In this way, even a large model can be trained on a single graphics card.

:::quiz
questions:
  - q: "Why can one server serve 50 customers with their own LoRA variants?"
    options: ["Because customers rarely write", "Because the large model is in memory only once, and the additions are tiny", "Because each customer has their own GPU", "Because the variants are identical"]
    answer: 2
    why: "50 complete models would need 50 times the memory. Like this, it's one model plus 50 small files."
  - q: "When does LoRA reach its limits?"
    options: ["With very large amounts of new material that has to go into the weights", "With short texts", "With several customers", "Never"]
    answer: 1
    why: "The addition can only take in so much. For a new writing style there's plenty of room, but not for an entire library."
:::

## The examples decide

People love to argue about methods and settings. The result depends almost entirely on the **data**. A model learns *everything* you show it, including what you didn't notice.

If all the examples are short, it'll always answer briefly, even when more is needed. If no example contains "I don't know", it'll never say it again. If 10% are wrong, it learns to be wrong now and then.

:::compare
title: What makes good examples
tabs:
  - label: Correct
    text: |
      Read them. All of them, if there are 500. You'll be horrified, and you'll throw out a third.

      That's normal, and the best-spent time in the whole project.
  - label: Varied
    text: |
      Easy and hard, short and long, usual and strange. In about the proportions of real life, with somewhat more of the hard ones.

      A hundred variations of the same case count as one.
  - label: Complete
    text: |
      Also include cases in which the right answer is a question, a "no" or an "I don't know".

      Otherwise you're training them away.
  - label: Consistent
    text: |
      If two people solve the same case differently, the model learns a mixture of both.

      Settle the dispute first, and then train.
:::

**How many?** For a style or a format, a few hundred good examples are often enough. For a difficult task, a few thousand. More only helps if it adds something new.

And one iron rule: **never put your test cases in the training set.** Otherwise the model knows the answers by heart, and your test shows a wonderful value that means nothing.

:::sort
prompt: Should this go into the training data?
buckets: [Include it, Leave it out]
items:
  - {text: "A good answer that asks a question because information is missing", into: Include it, why: "Otherwise the model forgets that asking is allowed."}
  - {text: "Case 17 from your test set, because it's particularly instructive", into: Leave it out, why: "Then your test would no longer be one."}
  - {text: "Two thousand nearly identical order confirmations", into: Leave it out, why: "Twenty of them are enough. The rest drown everything else."}
  - {text: "An unusual but correctly solved complaint", into: Include it, why: "Rare cases are especially valuable."}
:::

## Learning from a larger one

Where do you get thousands of good examples? The most common answer today: you let a **large model write them**. The small one learns to answer in the same way. That's called **distillation**, with a *teacher* and a *pupil*.

:::slides
title: From the large model to the small one
nodes:
  f: dataset 0,1.5 Real questions
  t: llm 4.4,1.5 Teacher | large
  c: guardrail 8.8,1.5 Check
  s: model 13.2,1.5 Pupil | small
frames:
  - title: Collect questions
    text: From your own operation, because those are exactly the cases that the pupil has to solve later.
    links: ["f ~> t: 5,000 questions"]
  - title: The teacher answers
    text: With a careful prompt, long thinking, perhaps several attempts. It happens only once, so it may cost something.
    links: ["t ~> c: 5,000 answers"]
  - title: Check strictly
    text: Tests, rules, a judge, samples read by people. Whatever isn't good is thrown out. The pupil can only become as good as what's left.
    links: ["c ~> s: 3,600 good ones"]
  - title: Compare
    text: Pupil and teacher take the same test. If the pupil is close enough, it takes over the everyday work.
    links: ["s -> c"]
    hot: [s]
:::

The pupil gets good at **this one task**. It doesn't become a small version of the teacher. Ask it about something else, and it's just as weak as before.

In a newer version, the *pupil* writes, and the teacher marks each word with how it would have continued. The pupil learns precisely where it itself goes wrong. This is known as *on-policy distillation*.

:::note
kind: warning
title: Is it allowed?
text: "Many providers forbid using the answers of their models to train competing ones. Read the terms of use before you start. For open models, look at the licence."
:::

:::order
prompt: A training project from start to finish.
items:
  - Build a test set, and measure today's solution
  - Collect examples, read them and clean them up
  - Train with LoRA on a small part and look at the results
  - Extend the data where it still goes wrong
  - Compare with the base model and with a good prompt
why: "The last step is part of it. Now and then it turns out that the base model with good examples in the prompt does just as well."
:::

:::video
youtube_id: t509sv5MT0w
title: "LoRA explained (and a bit about precision and quantization)"
channel: DeepFindr
minutes: 17
why: "Shows with drawings what the two small matrices do, and why so few numbers are enough."
:::

:::think
prompt: |
  You've distilled a small model that sorts support requests. In the test it reaches 95%, as good as the teacher. After four months in operation, it's only 88%. The teacher still reaches 95%. What has happened?
answer: |
  The world has moved on. There's a new product line, a new type of problem, and customers use new words. The teacher copes, since it understands the instructions and can apply them to new things. The pupil has learned a mapping from *old* requests to categories. It doesn't know what it's never seen. That's the price of the small model: it has to be cared for. Set up a routine. Each week let the teacher sort a random sample too, and look at where the two differ. If the difference grows, those cases go into the training data, and it's trained again, ideally with one command. And as a safety net: if the pupil isn't sure, it passes the case on to the teacher.
:::
