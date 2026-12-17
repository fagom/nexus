## 1
### A question that used to be trivial

The checkout service needs to charge a card, so it must call the payments service. To make an HTTP call, it needs an **address.** Ten years ago that was the end of the discussion:

```python
PAYMENTS_URL = "http://10.0.3.17:8080"
```

There was one payments server, someone had installed it in 2015 and its address had never changed.

### A single afternoon today

Payments now runs as containers on a cluster. Watch what "the address of payments" does between lunch and dinner:

| Time | What happened | Addresses serving payments |
|---|---|---|
| 12:00 | Normal | 10.0.3.17, 10.0.5.2, 10.0.9.44 |
| 14:10 | **A deploy** replaced all three | 10.0.2.91, 10.0.7.13, 10.0.4.8 |
| 15:30 | **Autoscaling** added two for a sale | five addresses |
| 16:45 | **A machine died** and its copy was rescheduled | 10.0.7.13 is gone, 10.0.11.6 is new |
| 19:00 | Sale over, **scaled down** | 10.0.2.91, 10.0.11.6, 10.0.4.8 |

By dinner, **not one of the lunchtime addresses is correct.** Nobody did anything unusual. This is an ordinary day.

### What the hard-coded line does

At 14:10, checkout keeps calling `10.0.3.17`. Best case, nothing is listening and every payment fails instantly. Worse, the address has been **given to a different container**, perhaps the recommendations service, and checkout is now sending card requests to it.

And "update the config file" is not an answer: it would need a person, or a deploy of every service that calls payments, several times a day.

### State the problem properly

There are really three questions inside "where is payments?":

1. **Which instances exist right now?** There may be three or thirty.
2. **Which of them are healthy?** One may be running and failing every request.
3. **Which one should this particular call go to?** That is load balancing.

And a requirement on the answer: it must update **within seconds of reality changing**, with no human involved.

Solving those is **service discovery.** It is the same idea as the contacts app on your phone: you call a person by name, and something else keeps track of which number that currently is.

### Two kinds of traffic

One distinction will organise the rest of the lesson, so meet it now. Requests in this system come in two directions:

- **From outside in**: a customer's phone calling your company. This is called **north-south** traffic.
- **Between your own services**: checkout calling payments and inventory. This is **east-west** traffic.

They have different needs. The phone should know one public address and nothing about your internals. Your services need to find each other. Steps 2 and 4 are mostly about east-west, and step 3 is about north-south.

### Reading the diagram

Checkout, with arrows to payments and inventory, labelled mTLS, which we will get to. Each of those two arrows currently hides the question of this step: to *what address*?

### What an interviewer will push on

*"Isn't this just DNS?"* It is a good opening, because the honest answer is "often, yes". A name that resolves to the current instances is service discovery, and in Kubernetes that is what you use. Plain DNS becomes weak where clients cache answers for too long, where health changes faster than records and where you want per-request balancing.

> **New words**
> - **Instance:** one running copy of a service.
> - **Service discovery:** finding the current network addresses of the healthy instances of a service.
> - **North-south traffic:** requests between external clients and your system.
> - **East-west traffic:** requests between services inside your system.

### Check yourself

**1. Why does a hard-coded IP address for another service break under autoscaling even if the original instance never fails?**
New instances get new addresses, so they receive no traffic, and scaling down may remove the one that is hard-coded.

**2. A customer's browser loading your site: north-south or east-west?**
North-south.

## 2
### Keep a list, and keep it honest

If addresses change all the time, then somewhere there must be **an up-to-date list of who is where**, which callers consult. That list is a **service registry.**

```
registry
──────────────────────────────────────
payments    10.0.2.91:8080   healthy
            10.0.11.6:8080   healthy
            10.0.4.8:8080    healthy
inventory   10.0.6.33:9000   healthy
            10.0.8.14:9000   healthy
```

The idea is obvious. What makes it work is how entries get in and, more importantly, **how they get out.**

### Follow one instance through its life

A new payments container starts at 14:10:00.

1. **14:10:00.** It boots and begins loading. It is **not in the list yet.**
2. **14:10:08.** It has connected to its database and passes its readiness check. **It is added: payments → 10.0.2.91.**
3. **14:10:09.** Checkout's next lookup includes it. It starts receiving calls.
4. **Every 10 seconds**, it renews its entry: "still here". This is a **heartbeat.**
5. **16:45:12.** Its machine loses power. **It says nothing**, because it cannot.
6. **16:45:42.** No heartbeat for 30 seconds. **The registry removes it.**
7. **16:45:43.** Checkout stops sending it traffic.

Step 6 is the important design decision. Entries are not deleted by the instance on its way out, or not only. **They expire unless renewed**, because the instances you most need to remove are the ones that are in no condition to tell you anything.

(When an instance shuts down on purpose, such as in a deploy, it does the polite thing as well: deregisters first, waits a moment for callers to notice, finishes its in-flight requests and then exits.)

### "Running" and "ready" are different

Look back at step 2. For eight seconds the process existed and could not serve a payment. Had it been added at second zero, it would have failed real customers. So there are usually two separate questions:

- **Liveness:** is this process alive? If not, restart it.
- **Readiness:** can it serve traffic right now? If not, **keep it out of the list, and leave it running.**

### Who does the looking up?

There are two arrangements, and interviewers sometimes ask for both.

**Client-side discovery.** Checkout asks the registry for the list and picks an instance itself.

```
checkout ──1. who is payments?──▶ registry
checkout ◀── three addresses ────┘
checkout ──2. charge──▶ 10.0.11.6
```

One hop for the actual call, and every service needs a library that does this, in every language you use.

**Server-side discovery.** Checkout calls a stable name, and a load balancer behind that name knows the list.

```
checkout ──▶ payments.internal (balancer) ──▶ 10.0.11.6
                     ▲
                 registry
```

Checkout stays ignorant and simple, at the cost of an extra hop.

### You may already have one

This is worth saying, because candidates sometimes propose installing Consul into a system that does not need it. **Kubernetes does all of the above.** It tracks pods, runs readiness checks and gives every service a name. Checkout calls:

```python
PAYMENTS_URL = "http://payments:8080"
```

and that is the whole of service discovery from the application's point of view. Cloud platforms offer equivalents. You reach for Consul, or similar, when services run across several platforms or on plain virtual machines.

### When the registry itself fails

It has just become something every call depends on, so ask the question. Two properties keep this safe:

- It is run as a small replicated cluster, typically on consensus, as in that lesson.
- **Callers cache the last list they saw.** If the registry is unreachable for five minutes, checkout keeps using the three addresses it knows, which are almost certainly still right. **Stale data is far better than no data here.** Emptying the list on a registry error would turn a small failure into a total one.

### Reading the diagram

A new box: registry / control plane, with an arrow to checkout labelled config. Note where that arrow goes. The registry tells checkout where payments is, and **the payment request itself does not pass through the registry.**

### What an interviewer will push on

*"After every deploy we see a burst of 502s for about 20 seconds."* Think about both ends of an instance's life: new instances added before they are ready and old ones killed before callers have stopped sending to them. Fix with a real readiness check, and on shutdown deregister first, wait and drain in-flight requests before exiting.

> **New words**
> - **Service registry:** a continuously updated record of the healthy instances of each service.
> - **Heartbeat:** a periodic signal that an instance is still alive.
> - **Liveness / readiness:** whether a process should be restarted / whether it should receive traffic.

### Check yourself

**1. Why must registry entries expire on their own?**
A crashed instance cannot deregister itself. Without expiry, callers would keep sending requests to an address where nothing is listening.

**2. The registry is unreachable. Should checkout treat payments as having zero instances?**
No. It should keep using its last known list. Most of those instances are still fine.

## 3
### Now look at it from the phone

Your mobile app's home screen needs the user's orders, their profile and some offers. Those live in three services. If the app talked to them directly, it would need to know:

- **three hostnames**, which are now baked into an app that some users will not update for two years
- that orders was split into two services last month
- how to authenticate with each

And on your side:

- **each of the three services is exposed to the internet**
- each must verify login tokens, apply rate limits, terminate TLS, set CORS headers and log requests
- **three teams implement those, three slightly different ways**, and one of them forgets the rate limit

### One front door

Put a single server between the outside world and all of it: an **API gateway.** The app knows one address, `api.example.com`, and nothing else.

```
                        ┌──▶ orders
phone ──▶ API gateway ──┼──▶ profile
                        └──▶ offers
```

### Follow one request through it

The app sends `GET /orders` with a login token. At the gateway:

1. **Terminate TLS.** The certificate lives here, in one place.
2. **Authenticate.** Verify the token's signature and expiry. If it is bad, reply 401. **The orders service never sees the request.**
3. **Rate limit.** Has this user made 600 requests in the last minute? Reply 429.
4. **Route.** `/orders/*` goes to the orders service, found through service discovery.
5. **Stamp it.** Attach a request id for tracing and the verified user id for the service behind.
6. **Forward**, and pass the response back.

A configuration for it reads much as you would expect:

```yaml
routes:
  - path: /orders
    service: orders
    auth: required
    rate_limit: 600/min
  - path: /offers
    service: offers
    auth: optional
    rate_limit: 120/min
```

### What belongs in it, and what does not

This line matters, because gateways have a tendency to grow.

| Belongs in the gateway | Belongs in the service |
|---|---|
| Is this a valid login token? | **May this user cancel this particular order?** |
| Is this caller over its rate limit? | Is the order still cancellable? |
| Which service handles `/orders`? | What does cancelling do? |
| TLS, request ids, access logs | Validating business fields |

The rule: **the gateway handles things that are the same for every API, and knows nothing about your business.** Once it contains `if order.total > 5000`, it has become a monolith that every team must queue up to change.

And note the first row on each side, which is a security point. The gateway answers *who are you?* **The service must still answer *are you allowed to touch this object?*** A gateway that has checked Alice is logged in has no idea that order 42 belongs to Bob.

### The service must only be reachable through it

If the orders service trusts the user id header the gateway attaches, then anybody who can reach orders directly can write their own header and be anyone. So internal services accept traffic only from inside, the gateway strips those headers from incoming requests and, ideally, services verify who is calling them, which is where the next step goes.

### It is in the path of everything

That is its power and its risk. So:

- run **several instances in several zones**
- keep it stateless, so instances are interchangeable
- keep it fast, a millisecond or two added
- **deploy its configuration carefully**, in stages, because a bad route rule takes down every API at once

### You rarely write one

Envoy, Kong, nginx and the cloud providers' gateways all do this. The design work is deciding what goes in the config.

### Reading the diagram

New on the left: mobile/web, then the API gateway labelled auth, rate limit, routing. All north-south traffic enters through that one box. The east-west arrows from checkout to payments and inventory do **not** pass through it.

### What an interviewer will push on

*"Isn't the gateway a single point of failure?"* It is a single *logical* component, run as many stateless instances across zones behind a load balancer. The more realistic risk is a bad config push, so I'd roll out its changes gradually with automatic rollback on error rate.

> **New words**
> - **API gateway:** a server that receives external API requests, applies common policies and routes them to internal services.
> - **TLS termination:** decrypting incoming HTTPS traffic at a proxy.
> - **Cross-cutting concern:** work that every service needs in the same way, such as logging or rate limiting.

### Check yourself

**1. "Users may only view their own invoices." Gateway or service?**
The service. It requires knowing who owns the invoice, which is business data.

**2. Why strip an incoming `X-User-Id` header at the gateway?**
Internal services may trust that header. If a client could set it, they could impersonate any user.

## 4
### The same problem, on the inside

The gateway tidied up traffic coming in. Now look at traffic between services. Every time checkout calls payments, somebody has to handle:

- finding a healthy instance
- balancing across instances
- **a timeout**
- **a retry**, with backoff, only when safe
- **a circuit breaker**
- **encrypting the call**, and proving to payments that the caller really is checkout
- recording a metric and a trace span

That list is a few hundred lines of careful code. Now count: **30 services, written in Go, Python and Java.** You need it thirty times, in three languages, kept consistent. When the security team says "all internal traffic must be encrypted by March", that is thirty migrations.

### The idea: put it next to the service and not in it

Run a small proxy process **beside every instance**, sharing its network. All traffic in and out of the service goes through it. It is called a **sidecar**, after the thing attached to a motorbike.

```
┌─ checkout pod ────────┐        ┌─ payments pod ────────┐
│  checkout   sidecar   │        │  sidecar   payments   │
│  code  ───▶  proxy  ──┼─ mTLS ─┼─▶ proxy  ───▶  code   │
└───────────────────────┘        └───────────────────────┘
```

### Follow one call

1. Checkout's code does the simplest possible thing: `POST http://payments/charge`. **Plain HTTP, no special library.**
2. Its sidecar intercepts it. It looks up the healthy payments instances and picks one.
3. It opens an **encrypted connection** to that instance's sidecar, and each side presents a certificate. Payments' sidecar now knows, cryptographically, **that the caller is checkout.**
4. It applies the configured timeout and counts the call.
5. Payments' sidecar checks policy: *is checkout allowed to call `/charge`?* Yes. It hands the request to the payments code over localhost.
6. The response comes back the same way. Both proxies record latency and status.

**Neither team wrote any of that.**

### mTLS, briefly

Ordinary TLS is what your browser uses: the server proves its identity to you. In **mutual TLS** both sides present a certificate, so **the server also knows who the client is.** That is why the arrows in the diagram have been labelled mTLS since step 1. It changes "anything on our network may call payments" into "only checkout may call payments".

### Who configures the proxies?

With hundreds of sidecars, you do not edit them by hand. A central **control plane** holds the rules and pushes them out: routes, the list of instances, timeouts, certificates and who may call whom. So there are two parts:

- **Data plane:** all the sidecars. They handle the actual requests.
- **Control plane:** the brain. It configures them and **is not in the path of any request.**

The sidecars plus the control plane are called a **service mesh.** Istio and Linkerd are the names you will hear.

### What happens when the control plane dies

A natural interview question, and the split above gives the answer. **Requests keep flowing.** Each sidecar keeps the last configuration it received and carries on. What stops is change: new instances may not be discovered and rules cannot be updated. A mesh in which a control plane outage stopped traffic would be a very bad mesh.

### What it makes easy

Once all traffic passes through configurable proxies, some things become configuration:

- *Send 5% of calls to payments v2.* A canary release
- *Show me the error rate from checkout to inventory.* Without instrumenting either
- *Nobody but checkout may call payments.* One policy
- *Rotate every certificate daily.* Automatic

### A trap with retries

One thing to watch. If the sidecar retries failed calls three times **and** the application's HTTP client also retries three times, you have nine attempts, which is the retry storm from the reliability module. **Decide which layer retries and turn it off in the other.** And the sidecar does not know that `POST /charge` is unsafe to repeat unless you tell it.

### Reading the diagram

Each service box now says "+ sidecar", and the control plane sends them configuration. Trace a payment: it goes checkout, sidecar, sidecar, payments. Then trace a config change: it goes control plane to sidecars and touches no payment.

### What an interviewer will push on

*"How does the payments service know a request really came from checkout?"* Workload identity with mTLS: each service gets a short-lived certificate from the platform, the connection is authenticated on both sides and a policy allows checkout to call that endpoint. A shared API key in an environment variable is the weaker answer.

> **New words**
> - **Sidecar:** a helper process deployed alongside each instance of a service.
> - **Service mesh:** a layer of sidecar proxies, plus a control plane, that handles communication between services.
> - **mTLS:** mutual TLS. Both client and server authenticate each other with certificates.
> - **Data plane / control plane:** the components that handle traffic / the components that configure them.

### Check yourself

**1. The mesh's control plane is down for ten minutes. Can checkout still charge cards?**
Yes. The sidecars keep running with their last configuration.

**2. Name one thing a sidecar can do without any change to the application's code.**
For example: encrypt traffic with mTLS, emit latency and error metrics for each call or shift a percentage of traffic to a new version.

## 5
### Should you run one?

A service mesh is very attractive on a whiteboard. It is also a serious piece of infrastructure, and part of answering well is knowing when not to reach for it.

### What it costs

- **Latency.** Each call now passes through two extra proxies. Typically a millisecond or two per hop. A request that fans out through five services in sequence feels it.
- **Resources.** A proxy per instance. At 50 MB of memory each and 2,000 pods, that is **100 GB of RAM spent on sidecars.** (Newer designs that use a per-node proxy reduce this.)
- **A new layer to debug.** "Why is this request failing?" gains a new possible answer, "a mesh policy", and someone on call must know how to check.
- **A new system to operate and upgrade**, with its own outages and its own expertise.

### When each option is right

| Your situation | Reasonable choice |
|---|---|
| A monolith and a couple of services | **DNS names and a good HTTP client with timeouts** |
| 5 to 15 services, one language | **Kubernetes services plus a shared internal library** for timeouts, retries and tracing |
| Dozens of services, several languages, a platform team | **A service mesh starts to pay** |
| A hard requirement for mTLS and service-level access policy across everything | A mesh, even somewhat earlier |

The honest summary: **a mesh trades per-team work for central platform work.** That is a good trade when there are many teams and a bad one when there are two.

### The incremental path

You do not decide all of it at once, and a good answer often sounds like a sequence:

1. **Now:** platform DNS for discovery and an API gateway at the edge. Timeouts on every client.
2. **When there are many services:** OpenTelemetry for tracing and a shared client library.
3. **When keeping that consistent across languages becomes the pain, or mTLS is required:** adopt a mesh, starting with a few services and with metrics only, then encryption, then policy.

Each step is taken when a specific pain appears.

### Put the whole lesson on one picture

It helps to see that the three mechanisms answer three different questions:

| Question | Traffic | Answered by |
|---|---|---|
| How does a **phone** reach our API? | North-south | **API gateway** |
| Where is payments **right now**? | East-west | **Service discovery** |
| How do calls between services get **timeouts, encryption and metrics**? | East-west | **A library, or a mesh** |

They are complementary. A large system typically has all three: a gateway at the edge, discovery underneath and a mesh or a library for the calls between services. **A mesh does not replace a gateway, and a gateway does not do discovery for internal calls.**

### Mistakes worth naming

- **Routing internal calls out through the public gateway.** It adds hops, makes the gateway a bottleneck for traffic that never needed it and mixes internal and external trust.
- **Treating "inside the network" as trusted.** One compromised pod can then call anything. Services should authenticate their callers.
- **Putting business logic in gateway or mesh configuration.** It becomes untested code that no product team owns.
- **Stacking retries** in the client, the sidecar and the gateway.

### The answer in thirty seconds

> "External clients come in through an API gateway that does TLS, token verification, rate limiting and routing. Object-level authorisation stays in the services. Internally, services find each other through the platform's service DNS with readiness checks. With the dozen services we've described I'd use a shared client library for timeouts and tracing and not run a mesh yet. I'd revisit that if we needed mTLS everywhere or the number of languages grew."

It names each mechanism, puts each in its place and declines one of them for a stated reason.

### Reading the diagram

The full picture. Trace a customer's tap on Pay from left to right: gateway, checkout's sidecar, payments' sidecar, payments. At each box, say the one thing it is responsible for. Then point at the registry / control plane and say what would happen to this tap if it were down.

### What an interviewer will push on

*"We added a service mesh and p99 latency rose by 40 ms. Explain."* A request that crosses several services pays the proxy overhead at every hop, twice, and tail latencies compound. Check the depth of the call chain, proxy CPU limits, since a throttled sidecar adds a lot, and retries newly introduced by mesh defaults. Traces will show which.

> **New words**
> - **Platform team:** a team that builds and runs shared infrastructure for other engineering teams.
> - **Workload identity:** a cryptographic identity issued to a running service by the platform.

### Check yourself

**1. A startup has three services in Python on Kubernetes. A colleague proposes Istio. Your view?**
Premature. Kubernetes gives discovery, and a shared client with timeouts and tracing covers the rest. The mesh's operational cost would exceed its benefit at this size.

**2. Does a service mesh remove the need for an API gateway?**
No. The mesh handles calls between services. External clients still need a front door with public TLS, user authentication and rate limiting.

**3. What is north-south traffic handled by, and what is east-west?**
North-south by the API gateway. East-west by service discovery plus a client library or a mesh.
