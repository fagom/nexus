---
title: Requests and limits
level: intermediate
minutes: 12
summary: Two numbers per container decide where it runs, how fast it is, and who has to go when things get tight. Memory and CPU behave completely differently.
outcomes:
  - Explain what requests do and what limits do
  - Predict what happens when memory or CPU runs out
  - Find sensible values by measuring
key_points:
  - Requests are for the scheduler. That much is reserved, whether it's used or not.
  - Too much CPU slows a container down. Too much memory ends it.
  - Set memory request and limit to the same value. Think twice about CPU limits.
  - Take the values from measurements, not from another project's YAML.
references:
  - {kind: docs, title: Resource management for pods and containers, url: "https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/", source: Kubernetes docs, minutes: 37, why: "The units, the rules and what happens when something runs short."}
  - {kind: article, title: "For the love of God, stop using CPU limits on Kubernetes", url: "https://home.robusta.dev/blog/stop-using-cpu-limits", source: Robusta, minutes: 5, why: "A strong opinion with good reasons. Read it, then decide for yourself."}
  - {kind: video, title: "All You Need to Know in 12 Minutes: Pods' Requests and Limits in Kubernetes", url: "https://www.youtube.com/watch?v=lKH1K5R3kqg", source: The Good Guy, minutes: 13, why: "Shows the effects on a running cluster."}
interview:
  - q: A pod is restarted over and over with OOMKilled. What do you do?
    level: intermediate
    a: First I look at the memory over time. If it rises steadily, there's a leak, and more memory only postpones it. If it jumps under load, the limit is simply too low, or a runtime such as the JVM doesn't know about the limit. I adjust one or the other, and check that request and limit agree, so that the pod isn't the first to be evicted.
  - q: Should you set CPU limits?
    level: advanced
    a: Often not. With requests set correctly, everyone gets their share when it's tight, and may use idle capacity otherwise. A limit slows a service down even when the node has nothing to do, which shows up as strange latency spikes. I use limits where predictability matters more, for example with strangers' workloads or when performance has to be measured under equal conditions.
---
A shared flat with one fridge. Everybody's been promised a shelf. That's the **request**. Nobody may take up more than two. That's the **limit**.

As long as the fridge is half empty, nobody cares. It gets interesting on Saturday.

## Two numbers, two jobs

```yaml
resources:
  requests:
    cpu: 250m          # a quarter of a processor core
    memory: 256Mi
  limits:
    memory: 256Mi
```

- **Requests** are read by the scheduler. It only puts a pod on a node if that much is still **unreserved**. What's really being used doesn't matter to it.
- **Limits** are enforced by the kernel, with the cgroups from the first lesson.

`250m` means 250 thousandths of a core. `Mi` are mebibytes. If you write `256m` for memory, you've asked for a quarter of a byte, by the way. That's happened before.

:::slides
title: Full, although nothing's going on
frames:
  - title: A node with 4 cores
    text: "Three pods have each requested one core. Really, each uses a tenth of one."
    viz:
      - type: table
        cols: [pod, requested, really used]
        cells: [[shop-api, 1.0, 0.1], [search, 1.0, 0.1], [mail, 1.0, 0.1]]
        tones: {"0,1": blue, "1,1": blue, "2,1": blue}
  - title: A new pod wants 1.5
    text: "Only 1.0 is unreserved. The pod stays Pending, though the computer is 92 percent idle. The scheduler counts promises, and not use."
    viz:
      - type: table
        cols: [pod, requested, really used]
        cells: [[shop-api, 1.0, 0.1], [search, 1.0, 0.1], [mail, 1.0, 0.1], [report, 1.5, Pending]]
        tones: {"3,1": bad, "3,2": bad}
  - title: Measured instead of guessed
    text: "With requests close to real use, everything fits, and half the node is left for the next ones. That's where most of the money in a cluster can be saved."
    viz:
      - type: table
        cols: [pod, requested, really used]
        cells: [[shop-api, 0.2, 0.1], [search, 0.2, 0.1], [mail, 0.2, 0.1], [report, 1.5, 1.3]]
        tones: {"0,1": found, "1,1": found, "2,1": found, "3,1": found}
:::

## What happens when it's too much?

Here lies the great difference. CPU can be shared out over time. Memory can't.

:::compare
tabs:
  - label: Too much CPU
    text: |
      The container is **slowed down**. The kernel gives it its share in periods of 100 ms. With a limit of half a core, it may calculate for 50 ms and then pauses until the next period.

      I ran the same calculation with a limit of 0.5 and of 4. With 0.5 it took **twice as long**, and in 20 of 21 periods it was held back.
  - label: Too much memory
    text: |
      The container is **killed**, at once and without warning. The state says `OOMKilled`, and the exit code is **137**. In my test with a limit of 64 MB, a program that wanted 200 MB lived for less than a second.

      No tidying up, no last log line. That's why it's often mistaken for a mystery.
:::

For a web service, being slowed down looks like this: on average everything's fast, but every so often a request takes 100 ms longer. That pause is the waiting for the next period.

## A CPU limit, yes or no?

There's a real argument about this. The case against: if the node is idle, why should your service crawl? With **requests** alone, it gets its reserved share when it's tight, and may use whatever's free otherwise. Many experienced teams therefore leave out the CPU limit.

The case for it: with a limit, a service behaves the same every day. Without one, you get used to borrowed speed, and on a full day it's gone. For strangers' workloads, a limit is part of the protection.

For memory there's no argument: **always set it, and request = limit.** Memory that's been handed out can't be taken back politely.

:::note
kind: tip
title: Your runtime has to know
text: |
  Older programs look at the size of the whole computer, and see 64 GB. A current JVM recognises the limit, but by default uses only a quarter of it for the heap. In Go, set `GOMEMLIMIT` a bit below the limit. For Node there's `--max-old-space-size`. And if a program starts as many threads as there are cores, tell it how many it really has.
:::

## Who has to go first?

If a **node** runs out of memory, Kubernetes evicts pods. It looks at who uses more than they requested, and at their class:

:::cards
title: Three classes, worked out from your numbers
items:
  - {front: "Guaranteed", back: "Requests = limits, for CPU and memory, in every container. Evicted last."}
  - {front: "Burstable", back: "Something's set, but not equal. Most services. Whoever's furthest above their request goes first."}
  - {front: "BestEffort", back: "Nothing set. First to go, and gets only what's left over. Fine for experiments, never for anything with customers."}
:::

## Finding the values

:::order
prompt: How do you get to good numbers for a new service?
items:
  - "Start with a generous guess"
  - "Run it for a week under real or realistic load"
  - "CPU request: about what it uses in a busy hour"
  - "Memory: the highest value, plus a reserve of about a quarter"
  - "Look again after a month, and after big changes"
why: The Vertical Pod Autoscaler can help in recommendation mode. It watches and suggests, without changing anything.
:::

:::bars
title: "Requested against used, a typical cluster"
unit: " cores"
caption: "Invented numbers for a frequent pattern. You pay for what's requested. If everyone rounds up \"to be on the safe side\", you're paying for safety many times over."
items:
  - {label: Requested, value: 400}
  - {label: Used at midday, value: 120}
  - {label: Used at night, value: 45}
:::

:::quiz
questions:
  - q: "A container goes over its memory limit. What happens?"
    options: ["It's slowed down", "It's killed, with exit code 137", "It gets memory from the disk", "The node is restarted"]
    answer: 2
    why: OOMKilled. Slowing down only exists for CPU.
  - q: "A pod stays Pending, although the nodes are at 15 percent CPU. Why?"
    options: ["The image is too large", "The limits are too low", "The kubelet is asleep", "What's already been requested leaves no room for its own request"]
    answer: 4
    why: The scheduler works with reservations. kubectl describe node shows how much is already promised.
  - q: "Average latency is fine, but now and then a request takes 100 ms longer, and CPU use is low. What do you check?"
    options: ["Throttling because of a CPU limit", "An OOMKill", "The size of the image", "The number of nodes"]
    answer: 1
    why: The 100 ms fit the kernel's period. The metric is called container_cpu_cfs_throttled_periods_total.
:::

:::think
prompt: |
  A service needs 300 MB in normal operation. Once a day it creates a report, and then uses 1.5 GB for two minutes. What do you set?
answer: |
  With request = limit = 1.5 GB you're paying for five times too much all day long. With a request of 300 MB and a limit of 1.5 GB, you're hoping that the node has 1.2 GB to spare when the report comes, and if two services think that way at the same time, somebody dies. The real answer is a different layout: take the report **out** and run it as a job of its own, with 1.5 GB for two minutes. Then the service stays small, and a failed report no longer pulls the shop down with it. Often the numbers are telling you something about the architecture.
:::
