---
title: "Design: an LLM inference platform for many customers"
level: staff
minutes: 34
summary: Forty models, two thousand customers, one pool of very expensive machines. How you share them fairly, why the rarely used models cost the most, and what to do when a routine update takes your GPUs off the network.
outcomes:
  - Calculate what it costs to keep a rarely used model ready
  - Share a GPU pool fairly between customers without wasting the cache
  - Scale up in seconds instead of minutes, and know what can't be sped up
  - Plan a rollout that can't take the whole fleet with it
key_points:
  - The cost isn't in the popular models. It's in the many that hardly anyone uses, and in the nights.
  - Count tokens and not requests, and count them before you let a request in.
  - Fair, cached and evenly loaded. You can't have all three completely, so say which one gives way.
  - A new replica is worth nothing until it's warm. So scale on the queue, and keep a reserve.
  - Batch work is the filling between the stones. It pays for the reserve, and moves out when it's needed.
references:
  - {kind: paper, title: Fairness in Serving Large Language Models, url: "https://arxiv.org/abs/2401.00588", source: arXiv, why: "Introduces the token counter per customer that deep dive 1 is based on."}
  - {kind: paper, title: Locality-aware Fair Scheduling in LLM Serving, url: "https://arxiv.org/abs/2501.14312", source: arXiv, why: "Shows how fairness and prefix cache get in each other's way, and a compromise."}
  - {kind: article, title: Start and restore GPU workloads in seconds with NVIDIA Snapshot, url: "https://developer.nvidia.com/blog/start-and-restore-gpu-workloads-in-seconds-with-nvidia-snapshot/", source: NVIDIA, why: "Where the minutes go when a model starts, and what a snapshot saves."}
  - {kind: article, title: "Write-up on the outage of 10 June 2025", url: "https://status.openai.com/incidents/01JXCAW3K3JAE0EP56AEZ7CBG3/write-up", source: OpenAI, why: "The bad day in this lesson. Short, and with an honest list of what was missing."}
  - {kind: docs, title: NVIDIA Dynamo, url: "https://docs.nvidia.com/dynamo/latest/", source: NVIDIA, why: "An open-source framework with router, separate prefill and autoscaling. Useful for seeing which components exist in practice."}
  - {kind: video, title: "Mastering LLM Inference Optimization From Theory to Cost Effective Deployment", url: "https://www.youtube.com/watch?v=9tvJ_GYJA-o", source: AI Engineer, minutes: 34, why: "How GPU memory, batches and cost belong together."}
interview:
  - q: One customer sends a million requests at once. How do the others notice nothing of it?
    level: staff
    a: On three levels. At the gateway, a budget in tokens per minute for each customer, checked with an estimate before the request is accepted. In the scheduler, a counter per customer, and whoever has received the least goes next. Then the big one may use everything that's free, and gives way as soon as somebody else comes. And a cap on the KV memory that one customer may occupy at the same time, since long outputs block memory that the scheduler can't get back quickly. I test it with exactly this scenario, and look at the 99th percentile of a small customer.
  - q: Forty models, and thirty-five of them have hardly any traffic. What do you do?
    level: staff
    a: First show what it costs. Two replicas each with eight GPUs is 560 GPUs for perhaps two percent of the traffic. Then I offer three classes. Always warm for the popular ones, warm on demand with a snapshot restore for the middle ones, and batch only for the rare ones. Customers' fine-tuned variants run as adapters on a shared base model as far as possible. Whoever wants a rare model always warm pays for the reserved machines. And I'd have a process for retiring models, with notice.
  - q: What signal do you scale on?
    level: advanced
    a: Not on GPU utilisation, because with continuous batching it's almost always high. I use the work waiting in the queue, measured in tokens and divided by what the replicas can manage, so in effect the expected waiting time. Plus the occupancy of the KV memory. Because starting takes up to minutes, I scale on the forecast for the time after that, and keep a warm reserve for the gap.
---
Imagine a restaurant with the most expensive kitchen in the world. Each cooker costs as much as a small house, and all of them are paid for by the hour, whether anybody's cooking or not.

Now two thousand guests arrive. One orders a coffee, and the next a banquet for four hundred. A third wants a dish that nobody else has ordered in weeks, but if they do, then it has to be on the table at once.

That's an **inference platform**. Companies such as Together, Fireworks or the large clouds build it for customers. And many large companies build it internally, so that not every team rents its own GPUs.

In the interview, this question separates people who've used models from people who've **operated** them. Ten minutes for you first: what would make this service unprofitable?

## 1. What are we building?

- An API. The customer names a model, sends text, and gets tokens back as a stream.
- **40 models**, from small to very large, plus customers' own fine-tuned variants.
- **2,000 customers.** The biggest accounts for 15 percent of the traffic.
- Two speeds: *interactive* (first token under a second) and *batch* (done within 24 hours, half the price).
- Prompts are confidential. No customer may learn anything about another.

We leave out training, and the question of which model is best.

What do we promise? Be precise here. "99.9 percent available" isn't enough. Better: **"For 99 percent of interactive requests under 8,000 tokens, the first token arrives within 1 second, and then at least 30 a second."** Only a promise that names the size of the request can be kept.

## 2. The calculation

At peak, 30 million tokens a second go in, and 3 million come out. As in the last lessons, we use the figures that DeepSeek published for its own service in 2025: per node with 8 GPUs around 73,700 tokens a second reading or 14,800 writing.

- Reading: 30 million ÷ 73,700 ≈ 410 nodes
- Writing: 3 million ÷ 14,800 ≈ 200 nodes
- Together 610 nodes, about **4,900 GPUs**

Fine. But two costs aren't in there, and those decide whether you make money:

**The nights.** Demand is on average perhaps 40 percent of the peak. 60 percent of the machines are then idle: around 2,900 GPUs. At an assumed 2 dollars an hour, that's **140,000 dollars a day** for nothing.

**The long tail.** Five models make 98 percent of the traffic. The other 35 still have to be ready. Two replicas each (one can fail), with 8 GPUs each: 35 × 2 × 8 = **560 GPUs for 2 percent of the traffic**.

:::bars
title: GPUs per percent of traffic
unit: " GPUs"
caption: "Our own calculation. A percent of traffic on a rare model costs about six times as much as one on a popular model."
items:
  - {label: "Popular models (98 percent)", value: 49}
  - {label: "Rare models (2 percent)", value: 280}
:::

Those are two problems, and they need two solutions. The nights get **batch work**. The tail needs **a different way of being ready**. And both only work if you can start and stop machines quickly.

:::note
kind: tip
title: The sentence for the interview
text: |
  "The popular models are a throughput problem, and well understood. I'd like to concentrate on what's special about a platform: fairness between customers, the long tail, and starting quickly." With this you've steered the conversation towards the interesting part, and given a reason for it.
:::

## 3. The simple design

:::slides
title: A request passes through
nodes:
  c: client 0,1.6 Customer
  g: gateway 4,1.6 Gateway | key, budget
  q: queue 8.2,1.6 Queue | per model
  s: service 10.4,4.4 Fleet manager
  r: lb 12.2,1.6 Router
  a: gpu 16.4,0 Replica 1
  b: gpu 16.4,3.2 Replica 2
frames:
  - title: Who are you, and may you?
    text: "The gateway checks the key, and estimates the cost: length of the prompt plus the maximum output. If the budget isn't sufficient, there's a 429 at once, with the information when it's worth trying again."
    links: ["c ~> g"]
    hot: [g]
  - title: Get in line
    text: "One queue per model, and within it one per customer. The queue is short on purpose. Whoever would have to wait for longer than the promise hears so immediately."
    links: ["g ~> q"]
    hot: [q]
  - title: To the right replica
    text: "The router knows for each replica how much is waiting, how full its memory is, and which prompt beginnings it still has."
    links: ["q ~> r", "r ~> a"]
    hot: [r]
  - title: Meanwhile, in the background
    text: "The fleet manager looks at the queues, and decides which model gets how many replicas. It thinks in minutes and not in milliseconds."
    links: ["q ~> s: load"]
    hot: [s]
  - title: The bill
    text: "The replica reports the tokens really used. The estimate is corrected, and the event for the invoice goes into a log that loses nothing."
    links: ["a ~> r", "r ~> q", "q ~> g: used"]
    hot: [g]
:::

One thing that the picture shows: there are **two loops**. The fast one distributes requests to replicas that exist. The slow one changes which replicas exist. Keep them apart. If the fleet manager's broken, the service has to go on running with what's there.

## 4. Deep dive 1: what does fair mean?

Three customers share a replica. A sends 1,000 short requests. B sends 10 with a book each. C sends one a minute, and expects an answer straight away.

"Everyone may send 60 requests a minute" is the simplest rule. It's unfair, because B's requests cost a hundred times as much. And it's wasteful, since A gets rejected even if the machine's idle.

A better way has been described in a paper from 2023, and is now widespread: **a counter for each customer.**

:::slides
title: Whoever's had the least goes next
frames:
  - title: All start at zero
    text: "Tokens in and out are counted, and outputs count more, since they cost more."
    viz:
      - {type: table, title: Counters, cols: [Customer, Waiting, Received], cells: [[A, "900 short", "0"], [B, "10 long", "0"], [C, "–", "0"]]}
  - title: A and B share the machine
    text: "Always the one with the lowest counter goes next. B's long ones quickly make the counter rise, and then it's A's turn several times."
    viz:
      - {type: table, title: Counters, cols: [Customer, Waiting, Received], cells: [[A, "700 short", "48k"], [B, "8 long", "50k"], [C, "–", "0"]], tones: {"1,2": active}}
  - title: C arrives
    text: "C isn't given credit for all the time it was away, otherwise it could block everyone for hours. It starts at the level of the lowest one, so it goes next."
    viz:
      - {type: table, title: Counters, cols: [Customer, Waiting, Received], cells: [[A, "650 short", "61k"], [B, "7 long", "62k"], [C, "1 short", "61k"]], tones: {"2,2": found, "2,1": found}}
  - title: A and B go to sleep
    text: "Now C may have the whole machine. Nothing stays idle while anybody's waiting. That's the difference from a fixed limit."
    viz:
      - {type: table, title: Counters, cols: [Customer, Waiting, Received], cells: [[A, "–", "61k"], [B, "–", "62k"], [C, "40 short", "75k"]], tones: {"2,2": active}}
:::

With weights, you get paid tiers: whoever pays double has a counter that runs half as fast.

Now the difficulty, which makes the answer a staff answer. **Fairness and the cache are in conflict.** Customer A has a long system prompt. If you serve ten of A's requests in a row, it's in memory and nine of them are cheap. If you strictly alternate, it's thrown out again and again.

The solution from the research is a **tolerance**: A may continue as long as it uses the cache, until it's ahead by a certain amount, for example 50,000 tokens. Then somebody else has to go. This one number is the dial between fair and efficient.

:::quiz
questions:
  - q: "Customer C was away for two hours. Why does its counter not start at the old, very low value?"
    options: ["Because counters expire", "Because C would otherwise have so much credit that A and B would get nothing for a long time", "Because C is a small customer", "Because it's easier to program"]
    answer: 2
    why: "Saved-up credit from quiet times would become a flood later. Fair means sharing the present, not catching up on the past."
  - q: "A request arrives with a prompt of 500 tokens and `max_tokens` 32,000. What should the gateway deduct?"
    options: ["500 tokens", "Nothing, and count afterwards", "An estimate from the customer's previous outputs, and correct it at the end", "Always the full 32,500, without correction"]
    answer: 3
    why: "Only afterwards is too late, because a thousand such requests may already be running. The maximum would block customers who set it out of habit. An estimate with a correction is close to the truth."
:::

## 5. Deep dive 2: from zero to warm

Load rises. You need more replicas. How long does that take?

:::bars
title: What a new replica waits for
unit: " s"
caption: "Orders of magnitude for a large model, chosen for this example. With a snapshot, the last three steps shrink to seconds. The first two stay."
items:
  - {label: "Get a machine from the cloud", value: 180, note: "if there is one at all"}
  - {label: "Load the container image", value: 60}
  - {label: "Load the weights into the GPU", value: 90}
  - {label: "Compile and optimise", value: 120}
  - {label: "Warm up the cache", value: 30}
:::

Eight minutes. By then the peak is over, or the customers are.

**The first trick** is the snapshot. You start the model once, let it warm up, and take an image of everything, including the GPU memory. A new replica then reads this image in. NVIDIA reported times of **3.6 to 42.7 seconds** for this in 2026, depending on the model, instead of minutes.

**The second trick** is not having to start at all. A **warm reserve** of a few machines that already have the image, but no model yet. If the load rises, they only fetch the snapshot. As the reserve doesn't belong to any one model, it can be small: rarely do all 40 peak at the same time.

**The third trick** is to do something useful with the reserve: **batch**. Interactive traffic takes precedence, and when it comes, batch jobs are interrupted after the token that's running. Their progress is saved, and they carry on elsewhere. This way the nights sell too, at half price instead of not at all.

And on which signal do you scale? GPU utilisation is useless, as it's near 100 percent even with a moderate load. Look at the **waiting time that somebody arriving now would have**: tokens in the queue divided by the speed. And look ahead by as much as a start takes.

:::order
prompt: In one minute, the load on a popular model triples. In what order does the platform respond?
items:
  - Router distributes to replicas that still have room
  - Batch jobs on this model are interrupted and make room
  - Machines from the warm reserve load the snapshot
  - Rarely used models give up their second replica
  - New machines are ordered from the cloud
why: "From immediately to minutes. Every step buys time for the next. If the last one is the first you think of, you'll always be too late."
:::

## 6. Deep dive 3: the long tail

Back to the 35 rare models. Three answers, and a mature platform uses all of them:

:::compare
tabs:
  - label: Share
    text: |
      Many "own models" of customers are the same base model with a small addition, a **LoRA adapter**, often only a few hundred megabytes.

      One replica can keep the base model **once** and dozens of adapters beside it, even mixed in the same batch. 500 customer models then need not 500 replicas but perhaps ten.

      This is worth so much that it should influence the product: make adapters cheap and complete copies expensive.
  - label: Sleep
    text: |
      A model that's called three times a day is only kept as a snapshot on a nearby disk.

      When a request comes, it starts in some 20 to 60 seconds. For an experiment, that's all right. For a chat, it isn't.

      Crucial: **say so in the catalogue.** "Starts on demand, first answer may take a minute." A surprise is worse than a wait.
  - label: Reserve
    text: |
      The customer rents fixed replicas for themselves, and pays by the hour, whether they use them or not.

      This gives them guaranteed speed, and you a predictable income. The idle time is now **their** calculation.
:::

And the fourth answer, which nobody likes to give: **switch models off.** With notice of a few months, a suggestion for a successor and an eval that shows the difference. Without such a process, a platform collects models as a cellar collects boxes.

## 7. Keeping customers apart

Everyone shares the same GPUs. What could leak?

- **The prefix cache.** If customer A can tell from the speed that a certain prompt was already in memory, it learns something about others. So the customer ID goes into the cache key. Sharing is only allowed within a customer.
- **Logs.** The most common leak isn't a clever attack, but a prompt in a debug log. Prompts don't belong in normal logs. For metrics, lengths are enough.
- **Adapters.** The request says which one. The platform has to check that it belongs to this customer. Sounds trivial, and it's exactly the kind of check that gets forgotten.
- **Strict customers** get their own machines. Expensive, and sometimes the right answer to a contract.

## 8. The bad day

In the night of 9 to 10 June 2025, error rates rise at OpenAI. At the peak, around **35 percent** of requests in ChatGPT fail, and 25 percent in the API. It isn't an attack, and there was no release.

The GPU machines have an operating system, and it installs updates **automatically every day**. One of them restarted the network service. This got in the way of another program that sets up the network on these machines. The result: all routes gone. The machines were running, the GPUs were healthy, and **nobody could reach them any more**.

Including the engineers. There was no emergency entrance. So the machines had to be set up from scratch, one after another. Only at 3 in the afternoon had everything recovered.

:::think
prompt: |
  Put yourself in the control room. A third of your GPUs have disappeared from the network, and you don't know why. What do you do in the first ten minutes, and in which order? And which **three** things would have made this a harmless night?
answer: |
  **The first ten minutes.** First stop the bleeding, then look for the cause. Take the unreachable replicas out of the router, so that no request runs into nothing. Then shed load: stop batch completely, and pause free and experimental traffic, so that the remaining two thirds are enough for the paying interactive traffic. Tell the customers. Only now comes the question of **what the missing machines have in common**. Same image? Same update time? And stop everything that's still rolling out, even if it seems to have nothing to do with it. An automatic update that you don't know about is still running on the healthy machines.

  **Three things for the design.** *First*, nothing changes by itself. Updates are a rollout like every other one: one machine, one percent, one zone, with waiting time in between. An automatic update on all machines on the same day is a release to 100 percent, only that nobody calls it that. *Second*, an emergency entrance that doesn't depend on the normal network, such as a serial console. *Third*, machines can be replaced instead of repaired, and that has been practised: how long does it take to set up 1,000 of them? If the answer's "a day", then that's your real recovery time.

  OpenAI named very similar steps: automatic updates switched off, configurations checked, and regular exercises.
:::

What does this mean for the platform? Divide it into **cells**: complete little platforms with their own router, queue and machines. A change goes into one cell at a time. If it's broken, 10 percent are down and not everyone.

## 9. What's on the dashboard?

:::sort
prompt: Useful signal or a misleading one?
buckets: [Useful, Misleading]
items:
  - {text: "GPU utilisation 97 percent", into: Misleading, why: "This also says 97 percent if the batch is half empty. It measures whether something's running, not how much."}
  - {text: "Tokens per second and GPU, for each model", into: Useful, why: "It shows what you get for your money, and drops at once if a release has made something slower."}
  - {text: "Average time to the first token over all requests", into: Misleading, why: "Mixes short and long prompts, large and small models. If it rises, perhaps only the mixture has changed."}
  - {text: "Share of the requests that kept the promise, per customer and model", into: Useful, why: "Exactly what you've sold. And it shows when one customer suffers while the total looks good."}
  - {text: "Waiting time in the queue, 99th percentile", into: Useful, why: "The earliest sign that capacity is getting short."}
:::

And the figure for the management: **margin per model**. It ends discussions about the long tail faster than any architecture diagram.

## 10. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"The largest customer is 40 percent of the traffic.\"", back: "Then it's not a customer among others but a second platform. Give it its own cells, with its own plan for capacity. Otherwise each of its releases is an incident for all the others. And tell the management what it means if it leaves."}
  - {front: "\"A new model comes out today, and everyone wants it at once.\"", back: "That's plannable, although nobody knows how big it'll be. Shrink other models in advance, a waiting list with fixed budgets per customer, and a queue that says honestly how long it'll take. In the first few days, the maximum output length is a good dial."}
  - {front: "\"We're getting two kinds of chips, from two manufacturers.\"", back: "One more layer: for each model and kind of chip a measured speed and cost, and the router chooses. The hard part is that **results have to be the same**. The same fixed evals on both, before and during operation. And don't move a conversation back and forth."}
  - {front: "\"A customer has an agent that calls 200 times per task.\"", back: "The individual request is no longer what counts, it's the whole task. Keep the session on one replica because of the cache, and let it finish before starting new ones. Otherwise a hundred agents are half finished, and nobody's done."}
  - {front: "\"No prompt may ever be written to disk.\"", back: "Then storing caches on SSDs is out for this customer, and so are batch jobs that save their progress. That costs hit rate, so it costs money. Make it a separate class with its own price instead of an exception in the code."}
:::

## 11. What does each level sound like?

:::compare
title: "\"How do you deal with load peaks?\""
tabs:
  - label: Senior
    text: |
      "Autoscaling on the length of the queue. In addition rate limits per customer, and a few replicas as a reserve."

      The right parts, still without numbers.
  - label: Staff
    text: |
      "A start takes eight minutes, of which five can be saved with snapshots. So I need a reserve for three minutes of growth. From the last months, I'd take the steepest rise in three minutes, and that's the size. The reserve calculates batch until it's needed, so it costs almost nothing."

      Derives the size of the reserve from a measured quantity.
  - label: Principal
    text: |
      "We sell a promise that we can only keep if customers behave nicely. I'd change the contract: a guaranteed quota, and above it whatever's free. Then the peak above the quota is no longer our outage. That makes capacity a matter for sales too, because every guarantee sold is a machine reserved. I'd show them both every week on the same page."

      Solves part of the problem in the product, and links the promises to the machines.
:::

:::quiz
questions:
  - q: "Why do rarely used models cost so much?"
    options: ["They're larger", "They have to be ready although hardly any request pays for it", "They need more electricity", "Their licences are more expensive"]
    answer: 2
    why: "The machine costs the same whether it answers a thousand requests or one."
  - q: "What's wrong with scaling on GPU utilisation?"
    options: ["It can't be measured", "It's always zero", "It lags by an hour", "It's almost always high, even if there's still room in the batch"]
    answer: 4
    why: "The waiting time in the queue says whether customers feel something. Utilisation doesn't."
  - q: "What was the actual lesson of June 2025?"
    options: ["Never install updates", "Changes that run automatically everywhere are releases too, and need stages and an emergency entrance", "GPUs are unreliable", "Use only one data centre"]
    answer: 2
    why: "Not updating is dangerous too. What was missing was the control over when and how many at the same time."
:::

## 12. Now you

45 minutes, aloud. Then tick off:

- Did I calculate the idle time and the long tail, and not only the peak?
- Did I say what fair means, and with which quantity I'm counting?
- Did I mention that fairness and the cache are in conflict?
- Do I know how long a start takes, and what I do in the meantime?
- Did I make a promise that names the **size** of the request?
- Can one change take down everything? Where are my walls?

:::video
youtube_id: 9tvJ_GYJA-o
title: "Mastering LLM Inference Optimization From Theory to Cost Effective Deployment: Mark Moyou"
channel: AI Engineer
minutes: 34
why: "The layer below this lesson: what happens in one GPU, and why memory is usually what runs out first."
:::
