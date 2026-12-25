---
title: Pods and Deployments
level: beginner
minutes: 12
summary: A pod is the smallest thing Kubernetes starts. You hardly ever create one yourself. A Deployment does it for you, and swaps them for new ones without anyone noticing.
outcomes:
  - Read and write a Deployment
  - Follow a rolling update, and reverse one
  - Say when two containers belong in one pod
key_points:
  - A pod is one or more containers that share an address and live together.
  - Pods are never repaired. They're replaced, with a new name and a new address.
  - Deployment, ReplicaSet and pod form a chain, held together by labels.
  - A rolling update is only without a gap if the readiness check is honest.
references:
  - {kind: docs, title: Deployments, url: "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/", source: Kubernetes docs, minutes: 51, why: "Rolling updates, going back and pausing, with commands."}
  - {kind: video, title: "Kubernetes Basics: Pods, Nodes, Containers, Deployments and Clusters", url: "https://www.youtube.com/watch?v=B_X4l4HSgtc", source: Anton Putra, minutes: 6, why: "The terms and how they relate, animated."}
  - {kind: docs, title: Pod lifecycle, url: "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/", source: Kubernetes docs, minutes: 43, why: "From Pending to Terminated, including restarts. For looking things up."}
interview:
  - q: How does a rolling update work?
    level: intermediate
    a: The Deployment creates a second ReplicaSet with the new version, and makes it larger while the old one gets smaller. maxSurge says how many pods more there may be in between, and maxUnavailable how many fewer. It only goes on once new pods are ready. If they never are, it stops, and the old ones keep serving.
  - q: When do you put two containers into one pod?
    level: intermediate
    a: Only if they must live and die together and share something, such as a proxy beside the app or a helper that ships its logs. API and database never belong together, since they're scaled and updated differently.
---
Ants don't have names. If one gets lost, the colony doesn't send out a search party. It sends another ant.

That's how you should think about **pods**. If you give one a name and nurse it back to health, you're working against the system.

## The pod

A pod is a wrapper round one container, sometimes several. All the containers in one pod share:

- an **IP address**, so they reach each other at `localhost`
- a **fate**, since they're always on the same node, and come and go together
- if you like, folders

Usually there's exactly one container in it. A second is a **sidecar**, a helper such as a network proxy.

:::sort
prompt: Together in one pod, or apart?
buckets: [One pod, Separate pods]
items:
  - {text: "Web app and its database", into: Separate pods, why: "If you want three copies of the app, you'd suddenly have three databases."}
  - {text: "App and a proxy that encrypts all its traffic", into: One pod, why: "The proxy only makes sense right beside this one app."}
  - {text: "Frontend and backend", into: Separate pods, why: "They're updated and scaled separately."}
  - {text: "App and a helper that fetches certificates and puts them in a shared folder", into: One pod, why: "They share files, and one is useless without the other."}
:::

## The Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-api
spec:
  replicas: 3
  selector:
    matchLabels: { app: shop-api }
  template:                          # from here on: what a pod looks like
    metadata:
      labels: { app: shop-api }
    spec:
      containers:
        - name: api
          image: registry.example.com/shop-api:7c1e9d2
          ports:
            - containerPort: 8000
```

Read it from the inside out. `template` is the pattern for a pod. `replicas` says how many of them. `selector` says which pods count as its own: all with the **label** `app: shop-api`.

Labels are the glue in Kubernetes. Nothing refers to a list of pod names, because they change all the time. Everything says: "all those with this label."

:::slides
title: Three levels
nodes:
  d: service 0,2 Deployment | shop-api
  r1: service 4.4,0.65 ReplicaSet | old
  r2: service 4.4,3.95 ReplicaSet | new
  p1: server 9,0 Pod v1
  p2: server 9,1.3 Pod v1
  p3: server 9,3.6 Pod v2
  p4: server 9,4.9 Pod v2
frames:
  - title: Who creates whom
    text: "The Deployment creates a ReplicaSet, and that one looks after the number of pods. You only ever touch the Deployment."
    links: ["d -> r1", "r1 -> p1", "r1 -> p2"]
  - title: A new version
    text: "You change the image. The Deployment creates a second ReplicaSet, and has one new pod started there first."
    links: ["d -> r1", "d ~> r2", "r1 -> p1", "r1 -> p2", "r2 ~> p3"]
  - title: Only when it's ready
    text: "Once the new one reports that it's ready, an old one may go. Then the next. There are always enough of them serving."
    links: ["d -> r2", "d -> r1", "r1 -> p1", "r2 -> p3", "r2 ~> p4"]
  - title: Finished
    text: "The old ReplicaSet stays there, with zero pods. That's your way back: kubectl rollout undo simply makes it large again."
    links: ["d -> r2", "r2 -> p3", "r2 -> p4"]
    hot: [r1]
:::

## Two adjusting screws

```yaml
strategy:
  rollingUpdate:
    maxSurge: 1            # at most one more than wanted
    maxUnavailable: 0      # never fewer than wanted
```

With this you always have your full strength, and need room for one additional pod. The default is 25 percent each, which is quicker and, with three copies, still careful.

:::note
kind: warning
title: The update that wasn't checked
text: |
  Kubernetes believes a pod is ready as soon as its container is running, **unless you tell it otherwise**. Without a readiness check it swaps all the pods for ones that are running and can't answer yet. The next module has a whole lesson on that.
:::

## The commands you'll need every day

```bash
kubectl get pods -l app=shop-api        # which are there, how are they?
kubectl rollout status deploy/shop-api  # is the update through?
kubectl rollout undo deploy/shop-api    # back to the previous version
kubectl logs deploy/shop-api            # what's one of them saying?
kubectl describe pod shop-api-6d4f…     # the full story, including events
```

And one habit that saves jobs: look at which cluster you're talking to **before** you change something. `kubectl config current-context`. Many people have it shown in their prompt, with production in red.

:::order
prompt: "A new version is faulty. What do you do?"
items:
  - "Notice it: errors are rising since the rollout"
  - "Check that the time matches the rollout"
  - "kubectl rollout undo"
  - "Watch whether the errors go down"
  - "Take the change back in Git as well"
  - "Look for the cause, in peace"
why: Repair first, understand afterwards. And if you forget Git, the next automatic deployment brings the faulty version straight back.
:::

:::quiz
questions:
  - q: "A pod crashes and is replaced. What does the new one keep?"
    options: ["The IP address", "The name", "The files that were written in the container", "None of these"]
    answer: 4
    why: It's a new pod from the same pattern. That's why there are Services for fixed addresses, and volumes for data. If only the container restarts, the pod and its address stay.
  - q: "During an update with maxUnavailable 0, the new pods never become ready. What do your users notice?"
    options: ["Everything's down", "Nothing, because the old pods go on serving", "Half the requests fail", "They see both versions"]
    answer: 2
    why: The update gets stuck, and that's exactly what it's supposed to do. A stuck update is a success of the safety net.
:::

:::video
youtube_id: B_X4l4HSgtc
title: "Kubernetes Basics: Pods, Nodes, Containers, Deployments and Clusters"
channel: Anton Putra
minutes: 6
why: "Six minutes for the relationships between the terms."
:::

:::think
prompt: |
  During a rolling update, versions 1 and 2 run side by side for a few minutes. What does that mean for a change that renames a field in the API or a column in the database?
answer: |
  Both have to **get along with each other** for that time. A browser may get the page from version 2, and send its next request to version 1. If version 2 renames the column, version 1 breaks at once. So you make changes in two steps: first a version that understands both names, then one that uses only the new one. That's the "expand and contract" from the SQL course, and it's the price of an update without a gap. If it's really impossible, there's the `Recreate` strategy: all the old ones go first, then the new ones come, with a short interruption.
:::
