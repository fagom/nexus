---
title: Why isn't my pod running?
level: intermediate
minutes: 13
summary: Kubernetes nearly always tells you what's wrong. You only have to know where. With five states and four commands, you'll solve most cases.
outcomes:
  - Know what Pending, ImagePullBackOff, CrashLoopBackOff and OOMKilled each mean
  - Work through describe, logs and events in a sensible order
  - Look into a container that has no shell
key_points:
  - The state already tells you in which phase it's stuck.
  - describe shows the events at the bottom, and that's where the answer usually is.
  - After a crash, logs --previous is the important one.
  - CrashLoopBackOff isn't a cause. It only means "crashed several times, now waiting".
references:
  - {kind: article, title: A visual guide on troubleshooting Kubernetes deployments, url: "https://learnkube.com/troubleshooting-deployments", source: LearnKube, minutes: 15, why: "The large flow chart. Print it, hang it up."}
  - {kind: docs, title: Troubleshooting applications, url: "https://kubernetes.io/docs/tasks/debug/debug-application/", source: Kubernetes docs, minutes: 14, why: "The official steps, including debug containers."}
  - {kind: video, title: Kubernetes Troubleshooting | CrashLoopBackOff with 3 real time scenarios including OOMKilled, url: "https://www.youtube.com/watch?v=aEPIlQBWBGQ", source: Abhishek.Veeramalla, minutes: 42, why: "Three broken deployments, repaired live."}
interview:
  - q: A pod is in CrashLoopBackOff. How do you proceed?
    level: intermediate
    a: kubectl describe shows the last exit code and the events, and kubectl logs --previous the last words before the crash. 137 points to memory or a killed container, and 1 usually to the program itself, such as missing configuration. If there are no logs, I check the command and the architecture of the image. If the program ends normally with 0, it isn't a service but a job.
  - q: The container has no shell. How do you look inside?
    level: advanced
    a: With kubectl debug I attach a temporary container that brings its own tools and shares the process space of the target. So the image stays small and I still get curl and ps. For crashes at the start, I can make a copy of the pod with a different command.
---
The car won't start. You could take the engine apart. Or you could first look at the dashboard, where a little petrol pump is glowing.

Kubernetes has a very good dashboard. Most people look for the fault with a search engine before they've looked at it.

## The state tells you the place

:::slides
title: The way of a pod, and where it gets stuck
nodes:
  a: doc 0,1.3 Accepted
  b: gateway 3,1.3 Node chosen
  c: blob 6,1.3 Image pulled
  d: worker 9,1.3 Started
  e: server 12,1.3 Ready
frames:
  - title: Pending
    text: "No node will take it. Too little unreserved CPU or memory, a rule that fits nowhere, or a disk that isn't there."
    links: ["a ..> b: stuck"]
    hot: [a]
  - title: ImagePullBackOff
    text: "A node's been found, but the image doesn't come. A typo in the name, the tag doesn't exist, or no permission for the registry."
    links: ["a -> b", "b ..> c: stuck"]
    hot: [b]
  - title: CrashLoopBackOff
    text: "The image is there, the program starts and ends again. Kubernetes tries again, with longer and longer breaks, up to five minutes."
    links: ["a -> b", "b -> c", "c ..> d: ends"]
    hot: [d]
  - title: Running, but 0/1
    text: "It's running, but the readiness check fails. So it gets no traffic."
    links: ["a -> b", "b -> c", "c -> d", "d ..> e: probe fails"]
    hot: [d]
:::

## Four commands, in this order

```bash
kubectl get pods                          # the state, and how often it's restarted
kubectl describe pod shop-api-6d4f…       # read from the BOTTOM: the events
kubectl logs shop-api-6d4f… --previous    # last words of the crashed container
kubectl get events --sort-by=.lastTimestamp   # what else is going on?
```

`--previous` is the most important word on this page. After a crash, a **new** container is running, and its log is empty or cheerful. The answer's in that of the old one.

:::cards
title: What the exit code reveals
items:
  - {front: "0", back: "Ended normally. The program is finished. A Deployment always wants to run, so it's started again. Perhaps it should be a Job."}
  - {front: "1", back: "The program reported an error itself. Look in the log. Frequently a missing environment variable."}
  - {front: "126 / 127", back: "The command can't be run, or can't be found. Check `command`, or the path in the image."}
  - {front: "137", back: "Killed (128 + 9). With `Reason: OOMKilled` it was memory. Without that, often a failed liveness probe or a shutdown that took too long."}
  - {front: "139", back: "Memory access error in the program itself (128 + 11). Often a native library."}
  - {front: "143", back: "Ended by SIGTERM (128 + 15). Usually quite normal."}
:::

## Three cases to think along with

:::compare
tabs:
  - label: Case 1
    text: |
      ```text
      STATUS    Pending
      Events:   0/6 nodes are available: 6 Insufficient memory.
      ```

      Really no room? Look at `kubectl describe node`. Often the nodes are "full" of requests and not of use. Or somebody typed `memory: 16Gi` when they meant `1.6Gi`.
  - label: Case 2
    text: |
      ```text
      STATUS    CrashLoopBackOff
      Last State: Terminated, Exit Code: 1
      logs --previous:  exec format error
      ```

      The image was built for the wrong kind of processor, on a Mac with arm64 for a server with amd64, for example. Build with `--platform linux/amd64`, or better for both.
  - label: Case 3
    text: |
      ```text
      STATUS    Running   READY 0/1   RESTARTS 0
      Events:   Readiness probe failed: connection refused
      ```

      The program's running, but isn't listening where the probe is knocking. Wrong port, or it only listens on 127.0.0.1.
:::

## No shell? No problem

Lean images have no `sh`, no `curl`, no `ps`. For safety that's good, and at 2 in the morning it's annoying. For that there's a temporary guest:

```bash
kubectl debug -it shop-api-6d4f… --image=busybox --target=api
```

It sits in the same pod, sees the same network and the processes of the container `api`, but brings its own tools. The original isn't changed.

If it crashes straight away at the start, have a copy made that only waits:

```bash
kubectl debug shop-api-6d4f… -it --copy-to=shop-debug --container=api -- sh
```

:::note
kind: warning
title: Look, don't repair
text: |
  Whatever you change by hand in a running container is gone with the next restart, and nobody knows it was ever there. Use access to understand. The repair belongs in the image or the YAML.
:::

## When everything's running and still nothing works

:::order
prompt: "The pods are green, but users see errors. What do you check?"
items:
  - "What's changed in the last hour? kubectl rollout history, Git"
  - "Does the program answer inside the pod? kubectl port-forward"
  - "Does the Service have endpoints?"
  - "Do name resolution and network policies work between the services?"
  - "Are the dependencies all right, such as the database and external APIs?"
why: The first question solves more cases than all the others together. Most faults have been deployed by someone, and usually not long ago.
:::

:::quiz
questions:
  - q: "CrashLoopBackOff, and kubectl logs shows nothing helpful. What next?"
    options: ["Delete the pod", "Restart the node", "kubectl logs --previous and the exit code in describe", "Raise the limits"]
    answer: 3
    why: You were looking at the new container's log. The previous one knows why it died.
  - q: "ImagePullBackOff. Which cause can you rule out?"
    options: ["A typo in the tag", "Too little memory", "Missing login for the registry", "The image doesn't exist"]
    answer: 2
    why: The pod has already got a node. It's only failing to fetch the image.
  - q: "A pod ends with exit code 0 again and again. What's the most likely mistake?"
    options: ["The program finishes its work, and belongs in a Job", "Too little memory", "The image is for the wrong processor", "The liveness probe is too strict"]
    answer: 1
    why: 0 means success. A Deployment expects something that doesn't end.
:::

:::read
title: A visual guide on troubleshooting Kubernetes deployments
url: https://learnkube.com/troubleshooting-deployments
source: LearnKube
minutes: 15
why: "One picture that takes you from pod to Service to the entrance. The bottom-up approach is worth learning by heart."
:::

:::think
prompt: |
  A pod runs for exactly 47 minutes each time, and is then `OOMKilled`. It gets a restart, and after that it's fine again for 47 minutes. Users barely notice. A colleague says: "Then it's fine, Kubernetes repairs it by itself." What do you say?
answer: |
  The regularity is the clue: memory grows evenly, so there's a **leak**. Every restart throws away open requests, and if the number of requests doubles, it'll be 23 minutes. Self-healing buys time, and doesn't solve anything. Look at the memory curve, make a snapshot of the memory (heap profile) after 10 and after 40 minutes, and compare what's grown. And set an alarm for restarts. This one was noticed by chance.
:::
