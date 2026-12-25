---
title: Coming and going without a gap
level: intermediate
minutes: 13
summary: Most lost requests happen in the first and last seconds of a pod's life. Three checks and an orderly goodbye close the gap.
outcomes:
  - Tell startup, readiness and liveness probes apart, and give each the right job
  - Describe what happens in which order when a pod is stopped
  - Build a service that loses no request during an update
key_points:
  - Readiness decides about traffic. Liveness decides about restarting.
  - A liveness probe must never check other services, or one outage becomes many.
  - On stopping, SIGTERM and the removal from the list happen at the same time.
  - Go on serving for a few seconds after SIGTERM, then finish what's open, then exit.
references:
  - {kind: docs, title: "Liveness, readiness, and startup probes", url: "https://kubernetes.io/docs/concepts/workloads/pods/probes/", source: Kubernetes docs, minutes: 28, why: "The definitions and all the settings."}
  - {kind: article, title: Graceful shutdown in Kubernetes, url: "https://learnkube.com/graceful-shutdown", source: LearnKube, minutes: 24, why: "The best drawing of the race between SIGTERM and the load balancer."}
  - {kind: video, title: Kubernetes Health Probes Explained | Liveness vs Readiness Probes, url: "https://www.youtube.com/watch?v=x2e6pIBLKzw", source: Tech Tutorials with Piyush, minutes: 29, why: "All three tried out live, including what happens when they fail."}
interview:
  - q: What's the difference between liveness and readiness?
    level: beginner
    a: Readiness answers "may it get traffic?". If it fails, the pod is taken off the list and comes back when it's better. Liveness answers "is it beyond help?". If it fails, the container is restarted. Dependencies such as the database never belong in liveness, because restarting doesn't repair them.
  - q: During every deployment there are a few 502s. Why, and how do you get rid of them?
    level: advanced
    a: Usually the program exits immediately on SIGTERM, while load balancers are still sending requests for a moment, since the removal takes time to get round. A preStop sleep of five to ten seconds bridges that. After it, the program stops accepting new requests, finishes the open ones, and exits before terminationGracePeriodSeconds is up. Also, readiness has to be honest, or requests go to new pods too early.
---
A shop opens at nine. The door's unlocked at one minute past, although the till is still starting up. In the evening the shutter comes down while somebody's standing at the counter.

Nobody would run a shop like that. Many programs do, with every update.

## Three questions

:::compare
tabs:
  - label: Startup
    text: |
      **"Have you finished starting?"**

      Until this succeeds, the other two are on hold. For programs that take a while, for example to load a model. Without it you'd have to set the others so patiently that they'd be useless later on.
  - label: Readiness
    text: |
      **"May I send you customers?"**

      No: the pod is taken off the Service's list. It isn't restarted. If it's better later, it comes back. May well be "no" for a short time, for example when it's overloaded.
  - label: Liveness
    text: |
      **"Are you beyond help?"**

      No answer several times in a row: the container is **killed and restarted**. Only for the case in which nothing else helps, such as a deadlock.
:::

```yaml
startupProbe:
  httpGet: { path: /healthz, port: 8000 }
  periodSeconds: 2
  failureThreshold: 30            # up to 60 seconds for starting
readinessProbe:
  httpGet: { path: /ready, port: 8000 }
  periodSeconds: 5
livenessProbe:
  httpGet: { path: /healthz, port: 8000 }
  periodSeconds: 10
  failureThreshold: 6             # a minute of patience
```

## The most dangerous line in the YAML

Someone means well, and has the liveness probe check whether the database can be reached.

:::slides
title: How one outage becomes ten
nodes:
  k: gateway 0,1.7 kubelet
  a: server 4.4,0 Pod A
  b: server 4.4,1.7 Pod B
  c: server 4.4,3.4 Pod C
  d: db 9,1.7 Database
frames:
  - title: The database hiccups
    text: "For 30 seconds it answers slowly. That happens."
    links: ["a ..> d", "b ..> d", "c ..> d"]
    hot: [d]
  - title: Everyone's restarted
    text: "The liveness probe of all the pods fails. Kubernetes kills them all, at the same time. Yet they weren't ill at all."
    links: ["k ..> a: restart", "k ..> b", "k ..> c"]
    hot: [a, b, c]
  - title: The second wave
    text: "They all start at once, and all open new connections. The database had just recovered, and now goes down properly."
    links: ["a ~> d", "b ~> d", "c ~> d"]
    hot: [d]
:::

The rule: liveness only checks **yourself**. "Can my program still answer a simple request?" Nothing more. When in doubt, leave it out altogether. A crashed process is restarted without it anyway.

And readiness? There the database is debatable. If **all** the pods report "not ready" because of a shared dependency, the list is empty and users get a bare 503 instead of your friendly error page. Many teams therefore check only things that this one pod has to itself.

## Saying goodbye

A pod is to go. Two things now start **at the same time**, and that's the problem:

:::slides
title: The race at the end
nodes:
  x: gateway 0,1.7 Pod is to go
  l: lb 4.6,0 Lists and balancers
  p: server 4.6,3.4 Your program
  u: client 9.4,1.7 Users
frames:
  - title: Two messages, at once
    text: "To the left and right: \"take it off the list\" goes to all the nodes and load balancers. SIGTERM goes to your program."
    links: ["x ~> l: remove", "x ~> p: SIGTERM"]
  - title: The program is faster
    text: "It exits after 50 ms, very obedient. The news hasn't reached all the balancers yet. For a few seconds, they send requests to a pod that no longer exists. 502."
    links: ["u ~> l", "l ..> p: nobody there"]
    hot: [u]
  - title: Wait a little
    text: "The pod waits for a few seconds first, and serves as usual. In that time the news gets round."
    links: ["u ~> l", "l ~> p: still served"]
    hot: [p]
  - title: Finish, then go
    text: "Now nothing new is coming. The program completes the open requests, closes its connections and exits with code 0."
    links: ["p ~> u: last answers"]
:::

In practice:

```yaml
spec:
  terminationGracePeriodSeconds: 45
  containers:
    - name: api
      lifecycle:
        preStop:
          sleep: { seconds: 8 }
```

:::order
prompt: What's the order of a clean ending?
items:
  - "The pod is marked for deletion"
  - "preStop waits for a few seconds, and the program goes on serving"
  - "SIGTERM arrives"
  - "The program accepts nothing new, and finishes what's open"
  - "It closes the database connections, and exits"
  - "Only if the time runs out: SIGKILL"
why: The grace period begins at the very top, so the preStop time counts as well. 8 seconds of waiting and up to 30 for open requests fit into 45.
:::

:::note
kind: warning
title: Does the signal arrive at all?
text: |
  If your program was started through a shell (`CMD python app.py`), it may never hear the SIGTERM. It works on calmly, and is killed after the grace period in the middle of a request. You'll find that in the lesson on Dockerfiles.
:::

## The same for a worker

Something that fetches jobs from a queue has no list of traffic. On SIGTERM it fetches **no new job**, finishes the current one, and leaves. If a job can take longer than the grace period, it has to be able to stop in the middle and go on later, or put the job back. Because a node can always vanish without saying goodbye. Tidy endings are for the normal case, and jobs that can be repeated are for the other.

:::sort
prompt: Which probe should fail?
buckets: [Readiness, Liveness, Neither]
items:
  - {text: "The pod is still loading its cache of prices", into: Readiness, why: "It'll be able to answer in a moment. No traffic until then. For slow starts, add a startup probe."}
  - {text: "All threads are stuck in a deadlock", into: Liveness, why: "It won't get out of that by itself."}
  - {text: "The email provider is down", into: Neither, why: "The shop works without it. Collect the emails, and send them later."}
  - {text: "The pod's queue is full to the brim", into: Readiness, why: "A short break helps it, as long as the others have room."}
:::

:::quiz
questions:
  - q: "What does Kubernetes do when a readiness probe fails?"
    options: ["It restarts the container", "It deletes the pod", "It takes the pod off the Service's list", "It moves the pod to another node"]
    answer: 3
    why: The pod goes on running and is checked again. As soon as it's ready, it gets traffic.
  - q: "Why does preStop wait for a few seconds, although nothing's being done?"
    options: ["So that the news of the removal gets to all the load balancers", "So that the logs can be written", "Because SIGTERM is slow", "To give the new pod time to start"]
    answer: 1
    why: Removing and stopping run at the same time. The waiting makes sure that the removal wins.
:::

:::read
title: Graceful shutdown in Kubernetes
url: https://learnkube.com/graceful-shutdown
source: LearnKube
minutes: 24
why: "The whole way of the message through the cluster, with animations. Afterwards you'll understand every 502 during a deployment."
:::

:::think
prompt: |
  How do you prove that your service loses no request during an update? Describe a test you could run this afternoon.
answer: |
  Send a steady load in the test environment, say 50 requests a second with a tool such as k6 or `hey`, and record every answer that isn't 200. During it, run `kubectl rollout restart deploy/shop-api`, two or three times in a row. The goal is **zero** errors. If there are some, look at the time: at the beginning of a new pod it's readiness, and at the end of an old one the goodbye. Include a slow request too, one that takes ten seconds, as it's the first to be cut off. And keep the test, since it's an excellent one for the pipeline.
:::
