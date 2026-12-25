---
title: Growing and shrinking by itself
level: intermediate
minutes: 12
summary: More pods, larger pods, more machines. Three different dials, and the art is to choose a signal that rises before the users notice.
outcomes:
  - Say which of the three kinds of scaling fits a problem
  - Work out how many pods the HPA will want
  - Choose a better signal than CPU when CPU is the wrong one
key_points:
  - The HPA compares a measured value with a target, and works out the number of pods from the ratio.
  - It measures CPU relative to the request. Wrong requests lead to wrong scaling.
  - For queues, the length or the waiting time is the right signal, and not CPU.
  - Scaling takes minutes. For a sudden rush you need a reserve.
references:
  - {kind: docs, title: Horizontal Pod Autoscaling, url: "https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/", source: Kubernetes docs, minutes: 35, why: "The formula, and how to calm it down."}
  - {kind: video, title: "Kubernetes Autoscaling: HPA vs. VPA vs. Keda vs. CA vs. Karpenter vs. Fargate", url: "https://www.youtube.com/watch?v=hsJ2qtwoWZw", source: Anton Putra, minutes: 15, why: "Every kind side by side, with animations."}
  - {kind: docs, title: KEDA, url: "https://keda.sh/", source: KEDA, minutes: 7, why: "Scales by queues, timetables and dozens of other sources, down to zero as well."}
  - {kind: docs, title: Karpenter, url: "https://karpenter.sh/", source: Karpenter, why: "Fetches fitting nodes instead of more of the same."}
interview:
  - q: Your workers process a queue. CPU is at 20 percent, and the queue is growing. Why isn't the HPA scaling?
    level: intermediate
    a: Because the workers are mostly waiting, for example for an external service, and CPU says nothing about how much is left to do. I scale by the queue, best by messages per worker or by the age of the oldest message, with KEDA for example. And I check whether the external service can take more at all, otherwise I'm only moving the queue.
  - q: How long does it take from a sudden rush until new pods help?
    level: advanced
    a: "Several steps add up. The metric is a little old, the HPA looks every 15 seconds, the pod has to start and get ready, and if there's no room, a new node takes another minute or so. In total one to several minutes. So I plan a reserve through a lower target, keep images small, or scale beforehand if I know the time."
---
A supermarket on a Saturday. The queue's getting longer, so somebody calls: "Second checkout, please!" That works well, if somebody notices **in time**, and if somebody's there who can open it.

Autoscaling is that call. And it fails for the same two reasons.

## Three dials

:::compare
tabs:
  - label: More pods (HPA)
    text: |
      The **Horizontal Pod Autoscaler** changes the number of copies. The normal case for services that keep nothing to themselves. Twice the pods, about twice the capacity.
  - label: Larger pods (VPA)
    text: |
      The **Vertical Pod Autoscaler** changes requests. For things you can't simply have several of. Many use it only for recommendations. Don't let it work on CPU together with an HPA that also looks at CPU, or they'll pull against each other.
  - label: More machines
    text: |
      If pods stay `Pending`, there's a lack of room. **Cluster Autoscaler** or **Karpenter** order new nodes, and send back empty ones. Karpenter chooses the size to suit the waiting pods.
:::

They work one after the other: the HPA wants more pods, they don't fit, so a node comes.

## The formula

The HPA does nothing more than a rule of three:

```text
pods wanted = pods now × measured value ÷ target
```

:::slides
title: Working it out
frames:
  - title: Before the rush
    text: "4 pods, 50 percent CPU each, target 60. 4 × 50 ÷ 60 is 3.3, rounded up to 4. Nothing changes."
    viz:
      - type: table
        cols: [pods, measured, target, wanted]
        cells: [[4, 50%, 60%, 4]]
        tones: {"0,3": found}
  - title: It's getting busy
    text: "The load doubles. 4 × 100 ÷ 60 is 6.7. Rounded up, 7."
    viz:
      - type: table
        cols: [pods, measured, target, wanted]
        cells: [[4, 50%, 60%, 4], [4, 100%, 60%, 7]]
        tones: {"1,1": bad, "1,3": active}
  - title: The new ones are there
    text: "The same load over 7 pods is 57 percent each. 7 × 57 ÷ 60 is 6.7, so 7. Calm again."
    viz:
      - type: table
        cols: [pods, measured, target, wanted]
        cells: [[4, 50%, 60%, 4], [4, 100%, 60%, 7], [7, 57%, 60%, 7]]
        tones: {"2,3": found}
  - title: In the evening
    text: "20 percent. 7 × 20 ÷ 60 is 2.3, so 3. When shrinking, the HPA waits for five minutes by default, so as not to jump up and down."
    viz:
      - type: table
        cols: [pods, measured, target, wanted]
        cells: [[4, 50%, 60%, 4], [4, 100%, 60%, 7], [7, 57%, 60%, 7], [7, 20%, 60%, 3]]
        tones: {"3,3": blue}
:::

"60 percent" means 60 percent of the **request**. If you've requested far too much, you never get there, and it never scales. The lesson on requests and limits is the basis for this.

:::note
kind: insight
title: The target is your reserve
text: |
  A target of 60 percent means that you have 40 percent of room until help arrives. If you set it to 90 to save money, there's nothing left for the three minutes until new pods are ready.
:::

## The right signal

CPU is convenient because it's always there. Is it right?

:::sort
prompt: What should each one scale by?
buckets: [CPU, Length of the queue, Clock]
items:
  - {text: "A service that resizes pictures", into: CPU, why: "It's calculating all the time. CPU is the work."}
  - {text: "Workers that send emails through a provider", into: Length of the queue, why: "They're nearly always waiting. CPU stays low, however much there is to do."}
  - {text: "The tax office's website on the last day for filing", into: Clock, why: "You've known the date for a year. Be there beforehand."}
  - {text: "A pipeline that reads messages from Kafka", into: Length of the queue, why: "The lag says how far behind it is."}
:::

For a web service that mostly waits for the database, **requests per second** per pod or requests in progress are often better than CPU. **KEDA** connects such sources to the HPA. It can also shrink to **zero**, for jobs that only come along now and then.

## How long does it take?

:::bars
title: "From rush to help"
unit: " s"
caption: "Plausible rough values, added up. With a free place on a node you leave out the largest step."
items:
  - {label: Metric is up to date, value: 30}
  - {label: HPA looks again, value: 15}
  - {label: New node is ready, value: 60}
  - {label: Pull the image, value: 20}
  - {label: Start until ready, value: 15}
:::

Over two minutes. A push notification to a million phones works faster. So a reserve is needed, and small images, a quick start, and sometimes placeholders: pods with low priority that only keep a place free, and leave as soon as someone important arrives.

## What you must limit

:::cards
title: Three guard rails
items:
  - {front: "minReplicas: at least 2", back: "Better 3, over several zones. With 1, every restart is an outage."}
  - {front: "maxReplicas: a number with a reason", back: "It protects the wallet, and what's behind. 200 pods with 10 connections each kill the database that survived with 20."}
  - {front: "PodDisruptionBudget", back: "\"There must always be at least 2 running.\" Cluster maintenance and shrinking stick to it."}
:::

That second one is the most frequent mistake in reasoning: scaling moves the bottleneck **backwards**. Ask each time: "Who gets it now?"

:::quiz
questions:
  - q: "5 pods at 90 percent CPU, target 60 percent. How many does the HPA want?"
    options: ["6", "7", "9", "8"]
    answer: 4
    why: "5 × 90 ÷ 60 = 7.5, and it always rounds up."
  - q: "The shop gets more pods, and yet gets slower. What's likely?"
    options: ["The HPA is broken", "The database behind it is the bottleneck, and gets even more connections", "The pods are too small", "The nodes are too far apart"]
    answer: 2
    why: More pods in front of an overloaded place make it worse. First find the narrowest point.
  - q: "Every Monday at 9, thousands log in at the same moment. What's best?"
    options: ["Scale up at 8:45, by the clock", "Lower the HPA's reaction time", "Raise maxReplicas", "Switch autoscaling off"]
    answer: 1
    why: You know the time. Reacting is always too late, and planning isn't.
:::

:::video
youtube_id: hsJ2qtwoWZw
title: "Kubernetes Autoscaling: HPA vs. VPA vs. Keda vs. CA vs. Karpenter vs. Fargate"
channel: Anton Putra
minutes: 15
why: "Puts the many names in order."
:::

:::think
prompt: |
  Is autoscaling always worth it? Your service needs 3 pods at night and 5 at midday. What do you say?
answer: |
  Probably not. With a difference of two small pods you save very little each month, and take on another moving part that can go wrong at night. Five all the time is simple, and leaves a reserve. It gets interesting when there's a factor of three or more between quiet and busy, when the load can't be predicted, or when the pods are expensive (GPUs). And the saving only becomes money when **nodes** disappear too. Fewer pods on the same number of machines cost exactly the same.
:::
