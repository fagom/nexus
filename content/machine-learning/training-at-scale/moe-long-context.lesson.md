---
title: Many experts and very long texts
level: staff
minutes: 15
summary: "Models in which most weights are resting, and requests that need more memory than the model. Two reasons why serving large models is mainly a question of memory."
outcomes:
  - Say what a mixture of experts saves and what it doesn't
  - Explain why such models need many simultaneous requests
  - Calculate the size of the KV cache
  - Choose suitable measures for long contexts
key_points:
  - A mixture of experts saves computing, not memory. All the experts have to be there.
  - It pays off with a lot of traffic. With a single request, most of the hardware stands idle.
  - If everyone wants the same expert, the whole step waits for it.
  - The KV cache grows with the text, and for long contexts gets larger than the model.
  - Reusing the same beginning saves the most and costs the least.
references:
  - {kind: article, title: "A Visual Guide to Mixture of Experts", url: "https://newsletter.maartengrootendorst.com/p/a-visual-guide-to-mixture-of-experts", source: Maarten Grootendorst, minutes: 25, why: "More than 50 drawings, from the router to load balancing."}
  - {kind: article, title: "Mixture of Experts Explained", url: "https://huggingface.co/blog/moe", source: Hugging Face, minutes: 25, why: "Goes further into training and serving."}
  - {kind: paper, title: "DeepSeek-V3 Technical Report", url: "https://arxiv.org/abs/2412.19437", source: DeepSeek, minutes: 60, why: "671 billion parameters, 37 billion of them active. Describes load balancing and compressed keys and values."}
  - {kind: paper, title: "Switch Transformers", url: "https://arxiv.org/abs/2101.03961", source: Google, minutes: 40, why: "Made the idea simple. One expert per token is enough."}
  - {kind: paper, title: "Ring Attention with Blockwise Transformers", url: "https://arxiv.org/abs/2310.01889", source: UC Berkeley, minutes: 30, why: "How to spread one very long text over several GPUs."}
interview:
  - q: A model with 235 billion parameters, 22 billion active, or a dense one with 70 billion. Which is cheaper to run?
    level: staff
    a: "It depends on the traffic. The first needs memory for 235 billion, so about 235 GB at 8 bits, three to four GPUs or more just for the weights. The dense one needs 70 GB. Per token, though, the first calculates only about a third. With many simultaneous requests the GPUs are full, computing dominates, and the mixture of experts wins. With a few requests an hour, I pay for resting memory, and the dense one is cheaper. So I'd estimate the tokens per second at peak and calculate the cost per million tokens for both."
  - q: How large is the KV cache for a request with 100,000 tokens?
    level: staff
    a: "Two times layers times KV heads times head size times bytes times tokens. For a 70B model with 80 layers, 8 KV heads of 128 and 2 bytes, that's 2 × 80 × 8 × 128 × 2, so about 328 KB per token. Times 100,000 that's 33 GB. So on one GPU with 80 GB, one such request takes up almost half. Four of them need as much as the weights at 16 bits."
---
In a large hospital, you go to reception with a rash. Somebody looks at you briefly and says: "Dermatology, second floor."

800 doctors work there. **You see one of them.** The heart specialist is there too, gets a salary and has a room, and isn't doing anything for you right now.

That's how a **mixture of experts** (MoE) works. In place of one large feed-forward layer, there are many small ones, the experts. A small *router* decides for each token which one or two of them (or eight) it goes to.

## Rent for all, wages for a few

"235 billion parameters, 22 billion active." What does that mean for the bill?

:::compare
title: What a resting expert costs
tabs:
  - label: Memory
    text: |
      **All** 235 billion have to be in GPU memory. You don't know which one the next token needs.

      At 8 bits that's 235 GB. Compared with a dense 70B model, more than three times as much.
  - label: Computing
    text: |
      Per token only **22 billion** are used. So a third of a dense 70B model.
  - label: Together
    text: |
      You pay **rent for all** of them and **wages for those who are working**.

      With a lot of traffic, wages are the larger item, and the MoE is cheap. With little traffic, it's the rent, and it's expensive.
:::

And why build something like that? Because knowledge sits in the weights. A model with more weights knows more, and this is the only affordable way of having many of them without making each token expensive.

## Eight doctors, one patient

At six in the morning, only one person is using the service. For each token, 8 of 128 experts work. **120 rest**, and take up memory on expensive GPUs.

Only with many simultaneous requests does it even out: if 500 tokens arrive at the same time, with 8 experts each, an average of 31 tokens go to each expert. Then all of them are busy.

:::slides
title: When everyone wants to see the same doctor
nodes:
  t: crowd 0,1.5 512 tokens
  r: gateway 4.4,1.5 Router
  a: gpu 9,0 Expert A
  b: gpu 9,1.5 Expert B
  c: gpu 9,3 Expert C
  n: model 13.6,1.5 Next layer
frames:
  - title: "Evenly spread"
    text: "Each expert gets about the same number. All are finished at the same time, and it goes on."
    links: ["t ~> r", "r ~> a: 32", "r ~> b: 32", "r ~> c: 32", "a -> n", "b -> n", "c -> n"]
  - title: "One is popular"
    text: "Many requests are about code, and expert B likes code. It gets 150, the others 20. **The next layer can't start until B is finished.** All the other GPUs wait."
    links: ["t ~> r", "r ~> a: 20", "r ~> b: 150", "r ~> c: 20", "b ..> n: everyone's waiting"]
    hot: [b]
  - title: "The remedy"
    text: "Put a **second copy** of B on a GPU with little to do, and put popular experts next to unpopular ones. Adjust it regularly, because in the evening different questions come than in the morning."
    links: ["t ~> r", "r ~> a: 20 + 75", "r ~> b: 75", "r ~> c: 20", "a -> n", "b -> n", "c -> n"]
    hot: [a, b]
:::

In training, people take precautions against this too: a small additional penalty or a correction in the router makes sure that no expert is overwhelmed and none starves.

:::quiz
questions:
  - q: "A company has 200 requests a day, spread over the day. What's true of a large MoE model of its own?"
    options: ["Ideal, because little is computed per token", "Expensive, because all the experts occupy memory and hardly any of them ever work", "It doesn't matter", "Impossible"]
    answer: 2
    why: "Almost only rent, hardly any wages. Better to use an API, where many customers share the hospital."
  - q: "Why does an unevenly loaded expert slow everyone down?"
    options: ["Every layer has to be complete before the next one begins", "It gives wrong results", "It uses more memory", "The router waits for permission"]
    answer: 1
    why: "The slowest one sets the pace, at every layer, for every token."
:::

## 900 pages at once

A lawyer uploads the complete file of a case, 500,000 tokens, and asks: "When did the other side first admit the delay?"

A good use for it. **And it brings the service to a standstill for everyone.** Why?

While a model writes, it keeps for every earlier token what attention needs from it: the **KV cache**. Its size can be calculated exactly:

```text
2 × layers × KV heads × head size × bytes   = per token
2 ×   80   ×    8     ×    128    ×   2     = 328 KB

× 500,000 tokens                            = 164 GB
```

:::bars
title: Memory needed on the GPUs
unit: GB
caption: "A 70B model with 16 bits. A single long request is larger than the model."
items:
  - {label: "The weights, for everyone", value: 140}
  - {label: "Chat with 4,000 tokens", value: 1.3}
  - {label: "Report with 50,000", value: 16}
  - {label: "Case file with 500,000", value: 164}
:::

The weights are shared by everyone. **The cache belongs to one request alone.** So the limit for long texts is hardly ever computing power, but memory.

## What you can do

The formula is a product. So you can read off where to start:

:::cards
title: Which factor gets smaller?
items:
  - {front: "Fewer KV heads", back: "Several heads share keys and values (*grouped-query attention*), or they're compressed (*multi-head latent attention* at DeepSeek). **Decided when building the model.** As a user, you only choose."}
  - {front: "Fewer bytes", back: "Store the cache at 8 or 4 bits. Halves or quarters it. Check quality with **long** texts, because that's where it suffers first."}
  - {front: "Fewer tokens", back: "**Don't put 900 pages in, find the 20 that matter.** For many questions that's better, faster and a fraction of the cost."}
  - {front: "Don't compute twice", back: "If ten questions come about the same file, keep the cache for the beginning (*prefix caching*). The first question costs, and the rest are nearly free."}
:::

And if you can't avoid it: **separate long requests from short ones.** Give them their own GPUs and their own queue. Otherwise a lawyer with 900 pages blocks two hundred people who only have a short question. If a single request doesn't fit on one GPU, the text itself can be spread over several.

:::sort
prompt: What would you do here?
buckets: [Retrieve only what matters, Load the whole text and keep it]
items:
  - {text: "One question about a 900-page manual", into: Retrieve only what matters, why: "The answer is in one place. The remaining 890 pages only cost."}
  - {text: "An hour's work on one contract, with 40 questions", into: Load the whole text and keep it, why: "The loading is spread over 40 questions, and connections across the whole text are visible."}
  - {text: "\"Do any clauses contradict each other?\"", into: Load the whole text and keep it, why: "You can't search for that, because you don't know where. Everything has to be seen together."}
  - {text: "Support chat over 20,000 help pages", into: Retrieve only what matters, why: "It doesn't fit anyway, and only three pages are ever relevant."}
:::

:::note
kind: insight
title: A big team falls ill as a whole
text: "If a model is spread over 16 GPUs, and one fails, it isn't 15/16 that still works but **nothing**. The missing experts or layers are missing for everyone. So calculate failures per group and not per GPU, keep at least two groups, and leave room for one of them to go down."
:::

:::video
youtube_id: sYDlVVyJYn4
title: "What is Mixture of Experts?"
channel: IBM Technology
minutes: 8
why: "A short introduction at the whiteboard, if the hospital wasn't enough for you."
:::

:::think
prompt: |
  Your service has 4 machines with 8 GPUs of 80 GB each. The model (140 GB of weights) runs with one copy per machine. Normally there are chats with 4,000 tokens. Now a customer wants to ask about 200,000-token documents, about 50 a day with 5 questions each. What do you calculate, and how do you set it up?
answer: |
  **Memory:** one machine has 640 GB. Minus 140 GB of weights and some reserve, about 450 GB are left for caches. A chat needs 1.3 GB, so around 340 fit at once. A long document needs 200,000 × 328 KB ≈ **66 GB**, as much as 50 chats.

  **Setup:**

  1. Send long requests to **one** machine of their own. It can hold six of them at a time. The other three stay fast for chats. 50 a day are easily manageable.
  2. **Prefix caching:** document at the front, question at the end. Then only the first of the five questions has to read the 200,000 tokens. Send questions about the same document to the same machine.
  3. If someone doesn't ask for ten minutes, move the cache to main memory, and bring it back when needed. That's still far faster than reading it again.
  4. Test whether **retrieval** would be enough. If 80% of the questions concern one passage, you save most of the effort.

  And in the evening, when the machine isn't doing much, let it do chats too. But chats have to make way as soon as something long comes in.
:::
