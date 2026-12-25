---
title: Sharing a GPU cluster
level: staff
minutes: 14
summary: "1,024 GPUs, four teams and a spreadsheet. How a scheduler gives out expensive machines so that nobody blocks anyone and nothing stands idle."
outcomes:
  - Explain why training jobs have to be started all or nothing
  - Give large jobs a turn without leaving the cluster empty
  - Combine fixed quotas with borrowing and giving back
  - Keep user-facing services and training on one cluster
key_points:
  - A training job is worth nothing until it has all its GPUs. So all or none.
  - A reservation gives large jobs their turn. Small ones fill the gaps up to then.
  - The same number of GPUs can be far slower if they're spread over the building.
  - Guaranteed quotas give security, and borrowing gives utilisation. Both need jobs that can be interrupted.
  - Bad machines have to be found and taken out automatically, otherwise teams look for the mistake in their own code.
references:
  - {kind: docs, title: "Kueue: Overview", url: "https://kueue.sigs.k8s.io/docs/overview/", source: Kubernetes SIGs, minutes: 15, why: "Queues, quotas, borrowing and preemption for Kubernetes. The terms of this lesson as a real product."}
  - {kind: docs, title: "Topology-Aware Scheduling", url: "https://kueue.sigs.k8s.io/docs/concepts/topology_aware_scheduling/", source: Kubernetes SIGs, minutes: 10, why: "How a scheduler learns which machines are in the same rack."}
  - {kind: article, title: "Kubernetes v1.35: Introducing Workload Aware Scheduling", url: "https://kubernetes.io/blog/2025/12/29/kubernetes-v1-35-introducing-workload-aware-scheduling/", source: Kubernetes, minutes: 8, why: "Shows that starting all or nothing is now arriving in Kubernetes itself."}
  - {kind: docs, title: "Volcano", url: "https://volcano.sh/en/docs/", source: CNCF, minutes: 10, why: "A widely used scheduler for batch jobs with gang scheduling and fair shares."}
interview:
  - q: What is gang scheduling, and what goes wrong without it?
    level: advanced
    a: "All parts of a job are started together or not at all. A distributed training needs all its processes, because they exchange results at each step. Without it, two jobs can each get half of the machines and then wait for each other forever. The cluster looks fully occupied and nobody's calculating. With it, one of the two runs, and the other waits without holding anything."
  - q: A team wants 256 GPUs reserved "because we'll need them at some point". How do you deal with that?
    level: staff
    a: "I take the worry seriously, because behind it is the fear of not getting them back. So the team gets a guaranteed quota that it can claim within minutes. As long as it doesn't use them, others may borrow, and have to give them back as soon as they're needed. That only works if jobs save their state and can be interrupted. And I make the cost visible, how much of the quota was used last month. Then the conversation is about numbers."
---
A company has 1,024 GPUs and four teams. Who gets which ones is in a **spreadsheet**, looked after by a patient person called Kiran.

One Monday: radiology has reserved 256 "for the big run". It starts in three weeks. The language team needs 512 and has been waiting for eight days. Speech has 128, of which 20 are working. And Kiran is on holiday.

On paper, the cluster is full. In reality **four out of ten GPUs are calculating**. A scheduler is meant to solve this, and it has to know a few things that an ordinary server scheduler doesn't.

## All or none

Two groups of eight have a table at the same restaurant, which has twelve seats. The host seats people as they arrive. Six from yours, six from the others. **Full.** Neither group begins to eat, because two are missing from each. Nobody gets up. That goes on until closing time.

Training jobs are such groups. With 63 of 64 GPUs, a job can do **nothing at all**.

:::slides
title: Two jobs of 8 on 12 GPUs
nodes:
  a: agent 0,0 Job A | needs 8
  b: agent 0,3 Job B | needs 8
  s: gateway 5,1.5 Scheduler
  c: gpu 10.4,1.5 12 GPUs
frames:
  - title: "One at a time"
    text: "Whoever gets one keeps it. A has 6, B has 6. **All 12 are occupied, and none is calculating.** The dashboard shows 100%."
    links: ["a ~> s: 6 of 8", "b ~> s: 6 of 8", "s -> c: all taken"]
    hot: [c]
  - title: "All or none"
    text: "The scheduler checks: do all 8 for A fit? Yes, so it starts. Do all 8 for B fit? No, so B waits **without holding any**."
    links: ["a ~> s: 8 of 8", "b ..> s: waiting", "s ~> c: 8 calculating"]
    hot: [a]
  - title: "And the four left over?"
    text: "They're free for small jobs that fit in. That's the subject of the next section."
    links: ["a ~> s", "s ~> c: 8 + 4 small ones"]
    hot: [c]
:::

This is called **gang scheduling**. It's the most important thing that separates a GPU scheduler from an ordinary one.

## The wedding party

A party of twenty wants to eat. Pairs keep coming in too. If the host always seats whoever fits just then, **the party never gets a table**. If they keep everything free until twenty seats are there, the restaurant is empty for two hours.

A good host looks at the clock. "These four tables will be finished at 9:15. I'll reserve them. **Until then**, I'll seat anyone who'll be finished by 9:15."

That's **reservation and backfill**. The large job gets a fixed starting time, and small ones fill the gap, as long as they don't delay it. For this, the scheduler has to know how long jobs take. People always estimate too generously. So it's worth learning from earlier runs, and stopping jobs that go over their time.

:::quiz
questions:
  - q: "In two hours, a job with 512 GPUs has its turn. 200 are already free. A job with 64 GPUs wants to start and says it takes 90 minutes. What does the scheduler do?"
    options: ["Reject it, the GPUs are reserved", "Move the large job back", "Let it start, because it'll be finished before the large one needs them", "Give it only 32"]
    answer: 3
    why: "Exactly that's backfill. If it isn't finished after 90 minutes, it's stopped, otherwise the promise to the large one would be worthless."
  - q: "The dashboard shows 98% of the GPUs allocated. Is the cluster being used well?"
    options: ["Yes", "No, 100% is needed", "Only if all teams have the same number", "That can't be said. Allocated doesn't mean that they're calculating"]
    answer: 4
    why: "In the restaurant, all the seats were taken too, and nobody was eating. Measure how much is really calculated."
:::

## 64 aren't the same as 64

The speech team runs the same training twice. Same code, 64 GPUs. On Monday: 11 hours. On Thursday: **19 hours**. They spend two days looking for the mistake.

There isn't one. On Monday, the 64 GPUs were in eight neighbouring machines in one rack. On Thursday, they were scattered over 23 machines in six racks. The GPUs exchange data at every step, and now that went right through the building.

So the scheduler has to know the map: which GPUs are in one machine, and which machines hang on the same switch. And it should pack small jobs **tightly together** and not spread them, so that whole machines stay free for large ones.

:::cards
title: Free GPUs that are no use to anyone
items:
  - {front: "64 are free, one in each of 64 machines", back: "**Fragmentation.** No larger job can use them. Pack small jobs tightly, and now and then move some together."}
  - {front: "8 are free, but the job wants a machine with 8 on the fast connection", back: "**Topology.** Give the job a wish (\"same rack, please\") and a condition (\"never across two halls\"). With pure conditions it waits forever."}
  - {front: "256 are free but belong to radiology", back: "**Quota without borrowing.** The next section is about that."}
:::

## Yours, but on loan

Saturday, 11 p.m. Radiology's 256 guaranteed GPUs are resting. The language team has a long queue and has used up its quota. According to strict rules: too bad.

:::compare
title: How do you divide fairly?
tabs:
  - label: Fixed quotas only
    text: |
      Everyone knows what they have. **But whatever isn't used is wasted**, at night, at weekends, between projects. Usually a third to half.
  - label: First come, first served
    text: |
      Well utilised. **But whoever submits the most wins.** Before a deadline, a team can't rely on anything. So everyone starts to hoard.
  - label: Guarantee and borrowing
    text: |
      Everyone has a quota that's **guaranteed to them**. What's resting, others may borrow. If the owner needs it, the borrowed job has to go, within minutes.

      Security **and** utilisation. That's what most large clusters do.
:::

It works only under one condition: **jobs have to be able to be interrupted.** So they save their state regularly, and once more when they're asked to stop. This is best built into the platform and not left to each team. A job without checkpoints may not borrow.

If somebody has to go, it's the one that loses least: only borrowed ones, the youngest first, and not the same one five times in a row.

## The doctor can't wait

The company also runs a live service. A doctor taps a button and expects the summary in four seconds, with forty people in the waiting room. It runs on the same GPUs, and everything so far has been about **waiting**.

:::sort
prompt: How do you treat this work?
buckets: [Guaranteed and at once, May wait, May be interrupted at any time]
items:
  - {text: "Summary while the doctor waits", into: Guaranteed and at once, why: "Has its own capacity, sized for the peak plus reserve."}
  - {text: "The big training run with a deadline", into: May wait, why: "Gets a reservation. Once it's running, it runs on its team's guaranteed quota."}
  - {text: "Trying out 200 settings", into: May be interrupted at any time, why: "Ideal for borrowing. If one of them is lost, it's repeated."}
  - {text: "Recomputing last year's documents overnight", into: May be interrupted at any time, why: "Split into small pieces, any gap will do."}
:::

The service needs 200 GPUs at noon and 40 at night. The 160 in between are **lent out every evening** and brought back in the morning, a good while before the rush. Because loading a large model takes minutes, not seconds. If you wait until the queue is there, it's too late.

## "It crashed again"

A radiology job has died for the fourth time this week, each time with a different error. The researcher has checked their code twice.

Kiran looks at something the researcher can't see: of the failed jobs in the last two weeks, 19 out of 23 on **machine 41** went wrong. Everywhere else it's one in twenty.

:::order
prompt: What should happen with a machine that behaves strangely?
items:
  - "Notice that failures pile up on one machine"
  - "Give it no new jobs"
  - "Let running jobs save, and move them"
  - "Test it with a known calculation"
  - "Take it back into operation, or have it repaired"
why: "All automatically. Every day that machine 41 stays in, somebody loses a day looking for a mistake they didn't make."
:::

The best moment for a check is **before** each large job: a one-minute calculation and a network test on all machines involved. That's cheap insurance for a run of three weeks.

:::video
youtube_id: a_zou7QahAo
title: "GPU Cluster Scheduler System Design | Gang Scheduling, Topology, Preemption"
channel: Codemia
minutes: 35
why: "The same task as an interview, with the individual components of the scheduler."
:::

:::think
prompt: |
  Your cluster has 512 GPUs. Team A (guarantee 256) is using 100. Team B (guarantee 256) is using 256 and has borrowed another 150. Now A submits a job for 200 GPUs. Go through what the scheduler does. What would you agree on with the teams beforehand?
answer: |
  In use are 100 + 256 + 150 = 506, so 6 are free. With the new job, A would need 300, but only 256 are guaranteed to it. So 156 of the 200 are within the guarantee, and 44 go beyond it.

  A job starts all or none. So it can't simply get 156. Two possibilities:

  - The scheduler takes back what A is entitled to, but the job doesn't fit within the guarantee. **It waits**, until the remaining 44 can be borrowed too.
  - Or A makes the job smaller, with 156 GPUs. Then 150 borrowed ones are taken back from B (after saving), and with the 6 free ones it fits exactly.

  **To agree beforehand:** how many minutes there are between "please save" and being stopped (for example 5). That borrowed jobs must be able to do checkpoints. Whether a job may go partly beyond the guarantee, and what then happens when someone wants those back. And where everybody can see why their job is waiting. "Waiting for 44 GPUs beyond your guarantee" prevents half of all enquiries.
:::
