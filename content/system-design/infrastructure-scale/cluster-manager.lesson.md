---
title: Who runs where? The cluster manager
level: staff
minutes: 15
summary: 10,000 machines, 200,000 containers. Nobody assigns them by hand. What Google learned with Borg, and what's working inside your Kubernetes today.
outcomes:
  - Explain the principle of the desired state
  - Understand how a place is found for a container
  - Say what must go on running when the brain is gone
key_points:
  - You describe what should be. Controllers compare that with what is, and close the gap, for ever.
  - Finding a place means first sorting out what doesn't fit, and then choosing the best.
  - Important and unimportant work on the same machines uses them far better.
  - If the control fails, everything that's running carries on.
references:
  - {kind: paper, title: Large-scale cluster management at Google with Borg, url: "https://research.google/pubs/large-scale-cluster-management-at-google-with-borg/", source: Google, minutes: 45, why: "The predecessor of Kubernetes. The \"lessons learned\" at the end explain why Kubernetes looks as it does."}
  - {kind: docs, title: Kubernetes cluster architecture, url: "https://kubernetes.io/docs/concepts/architecture/", source: Kubernetes, minutes: 12, why: "All the parts at a glance, with a picture."}
  - {kind: docs, title: Kubernetes scheduler, url: "https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/", source: Kubernetes, minutes: 8, why: "Filtering and scoring, on two pages."}
interview:
  - q: A node no longer reports. Do you restart its containers elsewhere straight away?
    level: staff
    a: No, I wait a few minutes. Often it's only the network, and the containers are happily running on. If I react immediately, every little network fault sets off a wave of restarts. And if very many nodes disappear at once, it's probably my own connection that's broken, so then I do nothing at all, or only slowly. For services that may only exist once, such as a primary database, I additionally have to make sure that the old one can no longer write before starting the new.
  - q: Why put services and batch jobs on the same machines?
    level: staff
    a: Because services are sized for their peak and are idle most of the time. The batch jobs fill this gap and are pushed out as soon as the service needs the space. Google reported that separate clusters would need 20 to 30% more machines. The condition is that priorities and limits really work, so that a batch job can't slow down a service. This works well with CPU, and is harder with memory and caches.
---
A large hotel. 10,000 rooms, and 200,000 guests who come and go. Some need a quiet room, some want to be near their friends, some **mustn't** be on the same corridor. Every day, a few rooms have burst pipes.

Nobody can do this with a sheet of paper. In a data centre, this job is done by a **cluster manager**. Google's is called Borg, and its successor for everybody else is called Kubernetes.

## Not commands but wishes

The central idea is easily overlooked because it's so quiet. You don't say: *"Start three copies."* You say: ***"There should be three copies."***

:::slides
title: The circle that never ends
nodes:
  u: user 0,1.5 You
  d: db 4,1.5 Desired state | 3 copies
  c: service 8.2,1.5 Controller
  n: server 12.4,0 Node 1
  m: server 12.4,3 Node 2
frames:
  - title: "State a wish"
    text: You write down "checkout, version 8, 3 copies". That's all you do.
    links: ["u ~> d: 3 × checkout"]
  - title: "Compare"
    text: "The controller looks: there should be 3, and there are 0. Difference: 3. So start three."
    links: ["c ~> d", "c ~> n: 2", "c ~> m: 1"]
  - title: "Something breaks"
    text: Node 1 dies at 3 in the morning. Should be 3, there's 1. Difference, 2.
    links: ["c ~> n: ?", "c -> d"]
    hot: [n]
  - title: "Close the gap"
    text: Two are started elsewhere. Nobody was woken. **The controller doesn't know that there was a failure.** It only sees a difference.
    links: ["c ~> m: 2 more"]
:::

That last sentence is the point. There's no special procedure for "node failed", another for "someone deleted a container" and a third for "new version". It's always the same loop: *what should be, what is, close the gap*. This is called **reconciliation**. If a step goes wrong, the next pass repairs it.

:::quiz
questions:
  - q: "Someone kills a container by hand to \"save resources\". What happens?"
    options: ["A moment later, a new one is running, because the wish still says 3", "It stays gone", "The cluster stops", "The controller reports an error and waits"]
    answer: 1
    why: "Whoever wants fewer has to change the **wish**. That's unfamiliar at first, and then very reassuring."
:::

## Finding a room

A new container needs 2 cores and 4 GB. Which of the 10,000 nodes?

:::order
prompt: How does the scheduler find a place?
items:
  - "Filter: who has enough space, and is permitted?"
  - "Score: where does it fit best?"
  - "Take the best and reserve the place"
  - "The node sees that it's got something new and starts it"
why: "For filtering, it's a yes or no (space, disk, GPU, \"not next to its brother\"). For scoring, it's points. With thousands of nodes, you don't score all of them but a few hundred suitable ones. Good enough and quick beats perfect and slow."
:::

What's "best"? There are two opposing opinions, and both are right:

:::compare
title: Pack tightly or spread out?
tabs:
  - label: Pack tightly
    text: |
      Fill up nodes until they're full, and leave others completely empty.

      **Cheap:** empty ones can be switched off. And large containers find a free node.
  - label: Spread out
    text: |
      Put each where there's most space.

      **Quieter:** everybody has air for peaks. But everywhere there's a little free, and nowhere enough for something large.
  - label: Always
    text: |
      Copies of the **same** service on different nodes and in different zones. Otherwise one power cut takes all three.
:::

## Two kinds of guests

Services (the checkout) need to be there at all times and are sized for their peak. On average, they use perhaps a third. Batch jobs (reports, training, converting videos) want a lot of computing, but don't mind when.

Put both on the same machine. The report takes what the checkout doesn't need at the moment. If the checkout suddenly wants its space back, **the report is thrown out** and starts again somewhere else.

:::cards
title: The rules of the house
items:
  - {front: "Request and limit", back: "\"I need 2 cores, and may use up to 4.\" The place is reserved according to the request. If it uses more memory than allowed, it's stopped."}
  - {front: "Priority", back: "If it gets tight, the more important one displaces the less important. That works only if not everybody says \"I'm the most important\"."}
  - {front: "Quota", back: "Each team has a budget of cores. It prevents one mistake in a loop from filling the whole house."}
  - {front: "Requested 8, used 0.5", back: "The commonest waste of all. Show the teams what they really use, and suggest smaller values."}
:::

:::sort
prompt: What kind of guest?
buckets: [Service, Batch]
items:
  - {text: "The login", into: Service, why: "If it's missing for a minute, nobody gets in."}
  - {text: "Nightly calculation of recommendations", into: Batch, why: "Interrupted at 2, it carries on at 3."}
  - {text: "Tests for a pull request", into: Batch, why: "Somebody's waiting, but no customer. Medium priority."}
  - {text: "The primary database", into: Service, why: "And it should be moved as rarely as possible. Many keep it out of the cluster entirely."}
:::

## When the brain fails

The control consists of the wish list, the controllers and the scheduler. What if all of it is gone?

**Nothing.** At least not at once. The containers go on running, and requests go on being answered. Only nothing new is started, and nothing broken is replaced. Google built Borg this way deliberately, and it's the most important property of all. The control must be allowed to have a bad day.

The reverse is more dangerous: a control that **does too much**.

:::note
kind: warning
title: When the repair becomes the damage
text: "A network fault makes 4,000 nodes seem dead. A diligent controller starts everything anew elsewhere: 80,000 containers load their images at the same time, and now the network is really down. So there's a brake. If a few nodes disappear, act. If a great many do, **do nothing and call a human**. More probable than 4,000 dead nodes is one blind controller."
:::

And because one mistake in the control can hit everything, you don't build one enormous cluster but several. Google calls them *cells*, with a typical size of around 10,000 machines. You know the idea from the lesson on cells.

:::think
prompt: |
  A company with 12 services and 6 developers wants to switch to Kubernetes, "because Google does it like that". Today everything runs on 5 servers with a deployment script, and that works. What do you advise?
answer: |
  First ask what hurts. If the answer is "nothing, really", the project has no goal. Google built Borg because it had 200,000 containers and not twelve.

  Then look at the ideas and not at the product. What's really valuable: a described desired state, automatic restart, rolling releases, health checks. You can get all of these for twelve services from a container service in the cloud, where someone else operates the control. For six developers, that's probably the right size. Kubernetes means new terms, new sources of errors, upgrades several times a year. As a rule of thumb, somebody is busy with it for a good part of their time.

  When does it pay off? With several dozen services, with several teams that should work independently, if special hardware such as GPUs has to be shared, or if it has to run in several clouds and at customers' sites. And if so, take a managed one.

  For today I'd suggest: put the twelve services into containers. That's useful in any case, and the move later, wherever it goes, becomes a small step. And keep the database out of it for the time being.
:::
