---
title: Services and gateways
level: beginner
minutes: 12
summary: Pods come and go, and their addresses with them. A Service gives a group of them a fixed name, and a gateway opens the door to the outside world.
outcomes:
  - Explain how a Service finds its pods
  - Choose between ClusterIP, NodePort and LoadBalancer
  - Say what the Gateway API does and why it's replacing Ingress
key_points:
  - A Service is a fixed address in front of a changing group of pods, chosen by label.
  - Inside the cluster you call other services simply by name.
  - Only pods that report ready get traffic.
  - For HTTP from outside, use the Gateway API. Ingress still works, but isn't being developed further.
references:
  - {kind: docs, title: Service, url: "https://kubernetes.io/docs/concepts/services-networking/service/", source: Kubernetes docs, minutes: 42, why: "All the types, with examples."}
  - {kind: docs, title: Gateway API, url: "https://gateway-api.sigs.k8s.io/", source: Kubernetes SIG Network, why: "The project's own page, with guides for the first routes."}
  - {kind: article, title: "Ingress NGINX retirement: what you need to know", url: "https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/", source: Kubernetes blog, why: "Why the most widely used Ingress controller hasn't had any security updates since March 2026."}
  - {kind: video, title: "Kubernetes Networking: NodePort, LoadBalancer, Ingress, or Gateway API?", url: "https://www.youtube.com/watch?v=LepslIb2me0", source: Anton Putra, minutes: 10, why: "All four roads into the cluster, compared."}
interview:
  - q: A Service exists, but requests fail. How do you look for the fault?
    level: intermediate
    a: First I check whether the Service has any endpoints, with kubectl get endpointslices. If there are none, the selector doesn't match the pods' labels, or the pods aren't ready. If there are some, I check targetPort against the port on which the program really listens, and whether it listens on 0.0.0.0. Then network policies.
  - q: What does the Gateway API do better than Ingress?
    level: intermediate
    a: It separates the roles. The platform team manages the gateway with addresses and certificates, and the application teams their own routes. Splitting by weight, by header and other protocols are part of the standard, whereas Ingress needed annotations that differed for each controller.
---
You call a taxi firm. You don't know who's driving today, and you don't need to. The number stays the same, and somebody comes.

Pods are the drivers. The **Service** is the telephone number.

## A fixed name

```yaml
apiVersion: v1
kind: Service
metadata:
  name: shop-api
spec:
  selector: { app: shop-api }     # all pods with this label
  ports:
    - port: 80                    # what callers use
      targetPort: 8000            # what the container listens on
```

From then on, any other pod in the same namespace reaches it at `http://shop-api`. From a different one, at `http://shop-api.shop` (name, dot, namespace). The cluster's own DNS looks after that.

:::slides
title: The Service and its group
nodes:
  c: client 0,1.7 Web pod
  s: lb 4,1.7 Service | shop-api
  a: server 8.6,0 Pod A
  b: server 8.6,1.7 Pod B
  d: server 8.6,3.4 Pod C
frames:
  - title: One name
    text: "The web pod calls `http://shop-api`. The Service's address never changes."
    links: ["c ~> s", "s -> a", "s -> b", "s -> d"]
  - title: One isn't ready
    text: "B has just been started and is still loading. Its readiness check fails, so it's not on the list. No request gets lost."
    links: ["c ~> s", "s -> a", "s ..> b: not ready", "s -> d"]
    hot: [b]
  - title: One is new
    text: "C has been replaced and has another address. The list is updated by itself, because the new one carries the same label."
    links: ["c ~> s", "s -> a", "s -> b", "s ~> d: new address"]
    hot: [d]
:::

There's no program called "Service" running anywhere. It's an entry that every node turns into rules in its own kernel. So it isn't a bottleneck, and can't crash.

One surprise: connections are distributed, and not requests. With HTTP/2 and gRPC, a client keeps **one** connection open for a long time, and so all its requests go to the same pod. If you have that and see one busy pod beside two idle ones, you need distribution at the level of requests, in the client or with a proxy.

## Three types

:::compare
tabs:
  - label: ClusterIP
    text: |
      The default. Reachable **only inside** the cluster. Right for everything that doesn't have to go outside, so for nearly everything.
  - label: NodePort
    text: |
      Opens the same port on every node (30000 to 32767). Good for trying things out, or behind a load balancer of your own.
  - label: LoadBalancer
    text: |
      Orders a real load balancer from your cloud provider. One per Service, and each one costs money. Right for a gateway, and for things that aren't HTTP.
:::

## The door for HTTP

With twenty services you don't want twenty load balancers. You want **one** entrance that looks at the address and the path and passes requests on. For years that was the job of `Ingress`. Its successor is the **Gateway API**:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: shop
spec:
  parentRefs: [{ name: public }]          # this gateway
  hostnames: ["shop.example.com"]
  rules:
    - matches: [{ path: { type: PathPrefix, value: /api } }]
      backendRefs:
        - { name: shop-api,    port: 80, weight: 95 }
        - { name: shop-api-v2, port: 80, weight: 5 }
    - backendRefs: [{ name: shop-web, port: 80 }]
```

Notice the weights: five percent of the traffic goes to version 2. With Ingress that depended on the product.

:::cards
title: Who's responsible for what?
items:
  - {front: "GatewayClass", back: "Which product does the work, such as Envoy Gateway, Istio, Cilium or your cloud's. Comes from whoever supplies the infrastructure."}
  - {front: "Gateway", back: "The entrance itself: addresses, ports, certificates. Managed by the platform team."}
  - {front: "HTTPRoute", back: "Which path leads where. Managed by each application team, for their own service."}
:::

:::note
kind: warning
title: If you still run Ingress NGINX
text: |
  The widely used community controller `ingress-nginx` has been retired. Since March 2026 there have been no more updates, not even for security holes. It goes on running, and that's the danger. Move to another controller or to the Gateway API. The project offers `ingress2gateway` to help convert the rules.
:::

## When nothing gets through

:::order
prompt: "The browser shows 503. Follow the way from the inside out."
items:
  - "Is the program in the pod answering at all? Try it with kubectl port-forward"
  - "Is the pod ready? kubectl get pods shows READY 1/1"
  - "Does the Service have endpoints? kubectl get endpointslices"
  - "Does the route point to the right Service and port?"
  - "Does the domain name lead to the gateway's address?"
why: From the inside out, each step rules out one part. The most frequent finding is an empty list of endpoints because of a typo in the label.
:::

:::quiz
questions:
  - q: "A Service has no endpoints, although three pods are running. What's likely?"
    options: ["The Service needs the type LoadBalancer", "The scheduler has failed", "Its selector doesn't match the pods' labels, or they aren't ready", "The pods are on different nodes"]
    answer: 3
    why: Those are the two conditions for being on the list. The label is right, and the pod is ready.
  - q: "The program listens on port 8000, and callers should use 80. What belongs in the Service?"
    options: ["port 80, targetPort 8000", "port 8000, targetPort 80", "nodePort 80", "Only port 8000"]
    answer: 1
    why: port is the number on the outside, and targetPort the one in the container.
:::

:::video
youtube_id: LepslIb2me0
title: "Kubernetes Networking: NodePort, LoadBalancer, Ingress, or Gateway API?"
channel: Anton Putra
minutes: 10
why: "The roads into the cluster, one after another, with their advantages."
:::

:::think
prompt: |
  By default, every pod in the cluster can talk to every other one. Why might that be a problem, and what's the first step?
answer: |
  If somebody breaks into the smallest service, such as an image resizer, they can knock on the database's door from there. A **NetworkPolicy** restricts it: "Only pods with the label `app: shop-api` may reach the database." It works like a firewall by label. Two things to know. As soon as one policy applies to a pod, everything that isn't allowed is forbidden for that direction, so don't forget DNS. And your network plugin has to support them, otherwise they're accepted and **do nothing**. So test them: try the forbidden route, and see it fail.
:::
