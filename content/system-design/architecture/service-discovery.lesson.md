---
title: Service discovery
level: advanced
minutes: 12
summary: Servers come and go by the minute. How a service finds another one whose address has just changed, and why the directory mustn't be the weakest point.
outcomes:
  - Explain the steps from a name to a live address
  - Compare the choice at the client with one through an intermediary
  - Say what a service mesh takes over and what it costs
key_points:
  - Services talk to names and not to addresses. Who's behind them changes all the time.
  - A directory is always a little out of date. So every caller has to be able to cope with a dead address.
  - If the directory fails, carry on with the last known list.
  - In Kubernetes you get this for free. Know how it works anyway, for the day it gets stuck.
references:
  - {kind: docs, title: Service, url: "https://kubernetes.io/docs/concepts/services-networking/service/", source: Kubernetes, minutes: 20, why: "The most widespread solution today, from the source."}
  - {kind: docs, title: DNS for services and pods, url: "https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/", source: Kubernetes, minutes: 10, why: "Which name leads where. Useful if a call goes to the wrong place."}
  - {kind: article, title: Summary of the Amazon DynamoDB service disruption, url: "https://aws.amazon.com/message/101925/", source: AWS, minutes: 15, why: "What happens when the entry behind a very important name is suddenly empty."}
interview:
  - q: How does service A find a healthy instance of service B?
    level: advanced
    a: Each instance of B is entered in a directory when it starts, and is removed if its health check fails. A only knows the name. Either A's library fetches the list and chooses one itself, or A calls a fixed address behind which a load balancer or proxy makes the choice. Since the list is always a bit old, A needs a short timeout and a second attempt with a different instance. In Kubernetes, the platform does all this through a Service.
  - q: When is a service mesh worth it?
    level: advanced
    a: If many services in several languages need the same things, such as encryption between services, uniform retries and traces, and I don't want to build them into every library separately. A proxy next to each service or on each node takes care of it. It costs memory, a little delay on each call and above all a complex system that somebody has to master. With ten services in one language, I'd use a common library instead.
---
In the past you knew your friends' telephone numbers by heart. They changed every ten years.

Now imagine your friends got a new number **every hour**, some have disappeared, and there are three new ones who are just as good. You wouldn't remember numbers any more. You'd need somebody whom you can ask: *"Who's there at the moment?"*

That's how services live today. Every update, every crash and every rush brings new addresses.

## Name instead of number

:::slides
title: How the shop finds the payment service
nodes:
  s: service 0,1.5 Shop
  r: doc 5.4,0 Directory
  a: service 10.8,0 Payment 1
  b: service 10.8,1.5 Payment 2
  c: service 10.8,3 Payment 3
frames:
  - title: "Register"
    text: "When starting, every instance reports: \"I'm Payment, at this address.\" After that, it sends signs of life or is asked regularly."
    links: ["a -> r", "b -> r", "c -> r"]
  - title: "Ask"
    text: The shop only knows the name "payment". The directory gives it the list of those that are alive.
    links: ["s ~> r: payment?", "r -> s: 3 addresses"]
  - title: "Call"
    text: It chooses one and calls it directly. It remembers the list for a few seconds.
    links: ["s ~> b"]
  - title: "One dies"
    text: Payment 2 crashes. The directory notices after a few seconds. **Until then the address is on the list, although nobody's there.**
    links: ["s ..> b: no answer", "s ~> c: next one"]
    hot: [b]
:::

The last picture contains the most important insight. The directory is **always** a little behind. You can't get rid of that, only shorten it. So the caller needs a short limit and a second attempt with a *different* address.

:::quiz
questions:
  - q: "Why isn't it enough to check an address every 5 seconds and to trust the list?"
    options: ["Because an instance can also die right after a successful check", "Because checks are expensive", "Because 5 seconds is too often", "It is enough"]
    answer: 1
    why: "No check frequency closes the gap completely. That's why every caller has to be prepared for a dead address."
:::

## Who chooses?

:::compare
title: Choose yourself or have it done?
tabs:
  - label: The caller itself
    text: |
      A library in the shop fetches the list and chooses.

      **Direct and fast**, no intermediate stop. But the library has to exist in every language and be updated everywhere.
  - label: An intermediary
    text: |
      The shop calls a fixed address. Behind it, a load balancer distributes.

      **The shop doesn't need to know anything.** In return, there's one more hop, and the intermediary has to be fail-safe.
  - label: A proxy alongside
    text: |
      Next to every service is a small helper. The service talks only to it, and the helper knows the way.

      **Works with every language.** This is the idea behind a *service mesh*.
:::

In **Kubernetes**, you get the second way without doing anything. You call `http://payment`. The name leads to a fixed virtual address, and on every machine there are rules that distribute connections to the healthy instances.

There's a trap here that you know from the lesson on load balancing. It distributes **connections**. With gRPC, one connection stays open for hours, and all calls stick to the same instance. If you scale from 3 to 10 and seven are bored, this is probably the reason.

## The good old phone book

Can't DNS do that? Partly. A name leads to several addresses, and that's enough for much.

:::sort
prompt: Is ordinary DNS enough?
buckets: [DNS is enough, Better a proper directory]
items:
  - {text: "The address of the database, which changes twice a year", into: DNS is enough, why: "Rare changes and a short validity. Simple and robust."}
  - {text: "200 instances that come and go every minute", into: Better a proper directory, why: "DNS answers are remembered in many places, sometimes for longer than you've stated."}
  - {text: "The load balancer in front of a service", into: DNS is enough, why: "Its address stays, and it knows who's behind it."}
  - {text: "Send a request to the instance with this customer's data", into: Better a proper directory, why: "For that you need more than an address, namely who's responsible for what."}
:::

## When the directory falls silent

The directory is asked by everyone. If it fails, does **everything** stand still?

It doesn't have to. The rule is: *an old list is better than none.* Most of the addresses are still right. Carry on with the last known list, until the directory is back.

It gets dangerous if the directory doesn't fail but gives a **wrong** answer. In October 2025, two automatic processes at AWS overtook each other, and the entry for DynamoDB in one region ended up **empty**. The database itself was fine. Only nobody could find it any more, and many other services depended on it.

:::cards
title: Rules for a directory that you can rely on
items:
  - {front: "The list is suddenly empty.", back: "**Don't believe it.** A sudden zero is nearly always a fault in the directory. Keep the old one and raise the alarm."}
  - {front: "Half of the instances fail their check at the same moment.", back: "The network or the check itself is probably the problem. Many systems stop removing any more from a certain share on."}
  - {front: "A new instance registers, but it isn't ready yet.", back: "Register only when it can work: connections open, caches warm. Kubernetes calls the check for this *readiness*."}
  - {front: "An instance is being switched off.", back: "First deregister, then wait a few seconds, and then stop. During that time the last callers are still coming."}
:::

## A net between the services

With fifty services, you'll soon want more than addresses: encrypted connections everywhere, uniform retries, a trace of every call, "1% to the new version". You could build that into every service. Or put a small helper next to each, which does it for everybody. That's called a **service mesh**, such as Istio or Linkerd.

:::note
kind: warning
title: Not for free
text: "Each call now goes through additional stations. That costs memory and a bit of time, and when something doesn't work, there's a new suspect. Newer variants manage with one helper per machine instead of one per service, which saves a good deal. But do ask yourself beforehand which concrete problem it's going to solve."
:::

:::order
prompt: "\"Service A can't reach service B.\" How do you narrow it down?"
items:
  - Does the name lead to an address at all?
  - Are there instances behind it that are considered healthy?
  - Can an instance be reached directly, bypassing the distribution?
  - Is a network rule blocking the way?
  - Is B itself responding, just too slowly?
why: "From the name to the program. The second point is the most common: B is running, but its check is failing, so nobody's on the list."
:::

:::think
prompt: |
  After every deployment of the payment service, there are errors for about 20 seconds, "connection refused". Then everything's fine again. The new instances start within 3 seconds. What's going on, and which two changes do you make?
answer: |
  Two gaps are possible, one at each end.

  **When going:** the old instance is stopped and removed from the list *at the same time*. Until this reaches all the callers, they go on sending there. So: deregister first, wait 10 to 15 seconds, finish the open requests, and only then stop. In Kubernetes, people put a short pause in front of the shutdown.

  **When coming:** the new one is on the list as soon as the process is running, although it doesn't accept connections yet or is still loading its configuration. So: a readiness check which only says yes when a real request would work.

  And as a safety net on the other side: callers should immediately try another instance if a connection is refused. That's harmless even for payments, because a refused connection has definitely not done anything.
:::
