---
title: Why Kubernetes?
level: beginner
minutes: 12
summary: You say how things should be, and Kubernetes makes sure they stay that way. The whole system is made of loops that compare "should be" with "is".
outcomes:
  - Explain the idea of the desired state with a control loop
  - Name the parts of a cluster and what they do
  - Say honestly when Kubernetes isn't worth it
key_points:
  - You describe the goal, and not the steps.
  - Controllers compare the goal and reality again and again, and correct the difference.
  - Everything goes through the API server. Its memory is etcd.
  - Kubernetes pays off with many services and teams, and rarely for a single small app.
references:
  - {kind: docs, title: Kubernetes overview, url: "https://kubernetes.io/docs/concepts/overview/", source: Kubernetes docs, minutes: 20, why: "What it is, and also explicitly what it isn't."}
  - {kind: video, title: Kubernetes Explained in 6 Minutes | k8s Architecture, url: "https://www.youtube.com/watch?v=TlHvYWVUZyc", source: ByteByteGo, minutes: 6, why: "The parts of the cluster in a good drawing."}
  - {kind: video, title: What is Kubernetes | Kubernetes explained in 15 mins, url: "https://www.youtube.com/watch?v=VnvRFRk_51k", source: TechWorld with Nana, minutes: 14, why: "Slower, and with the history of how it came about."}
  - {kind: article, title: Kubernetes failure stories, url: "https://k8s.af/", source: Henning Jacobs and contributors, minutes: 8, why: "A collection of outages that companies have written about. A good cure for too much enthusiasm."}
interview:
  - q: What happens when you run kubectl apply for a Deployment?
    level: intermediate
    a: kubectl sends the object to the API server, which checks it and stores it in etcd. The deployment controller sees it and creates a ReplicaSet, whose controller creates pods. The scheduler assigns each pod to a node. The kubelet there has the container runtime start it and reports the state back. Nobody gives orders to anyone else. Each one watches the API and does its part.
  - q: When would you advise against Kubernetes?
    level: advanced
    a: For a small team with a handful of services. It brings its own upgrades, networking, permissions and sources of error. A managed platform for containers or one server with Compose gets you there faster. I'd consider it when several teams deploy often, when workloads vary a lot, or when the company already runs it well.
---
Two ways to keep a room warm. First way: "Put on a log now. Another in twenty minutes. Open the window at half past two." Second way: you set the thermostat to 21 degrees and go off to do something else.

The second way copes with an open window as well. Kubernetes is a thermostat for programs.

## Should be, is, correct

You write down: "Three copies of the shop API should be running." Kubernetes counts. If there are two, it starts one. If there are four, it stops one. Then it counts again. For ever.

:::slides
title: The control loop
nodes:
  g: doc 0,0 Should be | 3 copies
  c: gateway 4.4,1.6 Controller
  i: server 9,0 Copy 1
  j: server 9,1.9 Copy 2
  k: server 9,3.8 Copy 3
frames:
  - title: Everything's fine
    text: "Three wanted, three running. The controller does nothing, and looks again."
    links: ["g -> c", "c -> i", "c -> j", "c -> k"]
  - title: One goes down
    text: "At three in the morning, the server with copy 2 fails. Now there are two."
    links: ["g -> c", "c -> i", "c ..> j: missing", "c -> k"]
    hot: [j]
  - title: Correct
    text: "The controller sees the difference, and creates a new copy on another server. Nobody's phone rings."
    links: ["g -> c", "c -> i", "c ~> j: new", "c -> k"]
    hot: [c]
  - title: You change the goal
    text: "For the holiday business you write 10 instead of 3. The same loop sees a difference of seven. Growing and repairing are the same thing to it."
    links: ["g ~> c: 10 copies"]
    hot: [g]
:::

This is called **declarative**: you describe the state, and not the way there. It's *the* idea of Kubernetes. If you've understood it, everything else is vocabulary.

:::note
kind: insight
title: The consequence for you
text: |
  If you delete a pod by hand, it's back at once. If you change something by hand that's managed by a file, it'll be overwritten at some point. Don't fight the loop. Change the goal.
:::

## Who does what?

A **cluster** consists of a control plane, which decides, and **nodes**, on which your programs run.

:::cards
title: The parts
items:
  - {front: "API server", back: "The only door. You, the controllers and the nodes all talk to it, and never directly to each other."}
  - {front: "etcd", back: "The memory. A small, very reliable database with the desired and the actual state. If you lose it, you lose the cluster's knowledge of itself."}
  - {front: "Scheduler", back: "Decides which node a new pod goes to. It looks at requested memory, processor and your rules."}
  - {front: "Controller manager", back: "Many control loops in one program: for copies, for nodes, for jobs."}
  - {front: "kubelet", back: "The representative on each node. Has the containers started, checks their health, reports back."}
  - {front: "Container runtime", back: "Usually containerd. Really starts the containers. Docker isn't needed for it, but images built with Docker work."}
:::

:::order
prompt: "You run kubectl apply with a Deployment. What happens?"
items:
  - "The API server checks it and stores it in etcd"
  - "A controller sees it, and creates pod objects"
  - "The scheduler gives each pod a node"
  - "The kubelet on that node pulls the image and starts the container"
  - "The kubelet reports that it's running"
why: No one gives commands to anyone. Each one watches the API server, and does its own small part. That's why it goes on working if one of them is away for a moment.
:::

## What you get

- **Self-healing.** Crashed programs are restarted, and failed servers are replaced.
- **Updates without a gap.** New copies come up before old ones go.
- **Finding each other.** A fixed name for a changing group of copies.
- **Good use of the machines.** Many programs share a few large servers.
- **One language for everything.** Hundreds of tools understand the same kind of description.

## What it costs

:::sort
prompt: Kubernetes, or something simpler?
buckets: [Kubernetes, Something simpler]
items:
  - {text: "Three people, one web app, one database", into: Something simpler, why: "A managed container platform. Your time belongs to the product."}
  - {text: "Fifteen teams, a hundred services, ten deployments a day", into: Kubernetes, why: "Uniform rules for everyone pay off here."}
  - {text: "A nightly calculation that takes 20 minutes", into: Something simpler, why: "A scheduled job in the cloud. No cluster has to be standing around for that."}
  - {text: "The software has to run at customers' sites, with all kinds of providers", into: Kubernetes, why: "It's the common ground between clouds and data centres."}
:::

Even with a managed control plane, enough remains: a new version comes out three times a year, and each is only supported for about 14 months. Networking, permissions, certificates and monitoring want to be understood. In a small team, that's soon half a job.

The good news is that containers aren't tied to it. If you build clean images today and run them on a simple platform, you can move them to a cluster later. The other direction works as well. So you don't have to decide on day one, and you lose nothing by starting small.

A good question isn't "Should we use Kubernetes?" but "**Which problem do we have today that it solves?**"

:::quiz
questions:
  - q: "You delete one of three pods by hand with kubectl delete pod. What happens?"
    options: ["There are only two from now on", "The Deployment is deleted too", "A new one is created", "Kubernetes asks whether you're sure"]
    answer: 3
    why: The goal is still three. The controller notices the difference, and corrects it.
  - q: "Who decides which node a new pod runs on?"
    options: ["The scheduler", "The kubelet", "etcd", "The container runtime"]
    answer: 1
    why: The scheduler chooses. The kubelet on the chosen node carries it out.
:::

:::video
youtube_id: TlHvYWVUZyc
title: Kubernetes Explained in 6 Minutes | k8s Architecture
channel: ByteByteGo
minutes: 6
why: "For a second look at the parts, before we go on to pods."
:::

:::think
prompt: |
  The whole control plane is down for an hour. What happens to the pods that are running? And what doesn't work any more?
answer: |
  The running containers **go on running**. They don't need the control plane for their work, and the kubelet restarts crashed containers on its own node by itself. What's missing is every correction from above: if a node fails now, nobody replaces its pods. You can't deploy anything, nothing scales, and new addresses don't get around. So a short outage often goes unnoticed. That's a pleasant consequence of the design: no order has to be given for the state to persist.
:::
