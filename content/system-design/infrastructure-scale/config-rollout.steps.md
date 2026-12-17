## 1
### Two ways to change what a server does

It is 2:10 am and a payment provider has started timing out. The on-call engineer wants every server to **stop waiting 30 seconds for it and wait 3.**

If the timeout is a constant in the code, the path is: edit, review, build, test, deploy to 200,000 servers. **An hour, if everything goes well.**

If the timeout is **configuration**, a value that running servers read from outside the code, the path is: change `30` to `3`. **Every server is behaving differently ten seconds later.** No build, no deploy, no restart.

That capability is so useful that every large company builds a system for it. This lesson designs that system.

### What goes in it

| Kind | Example | Changed |
|---|---|---|
| **Feature flags** | Show the new checkout to 5% of users | Daily |
| **Kill switches** | Turn off recommendations | In emergencies |
| **Operational knobs** | Timeouts, pool sizes, rate limits | During incidents |
| **Routing** | Send 10% of traffic to the new cluster | During migrations |
| **Business values** | Free delivery over ₹499 | By product teams |

### Now look at the same capability from the other side

Read the sentence again: **one person can change the behaviour of 200,000 servers in ten seconds.**

At 2:10, the engineer is tired. They mean to type `3`. **They type `0.3`.** Ten seconds later, every server in the company gives the payment provider 300 milliseconds, which it never meets. **Every payment in the company fails.** From a typo, with no build, no tests and no gradual anything, because skipping all of that was the point.

The step's summary is exact: **that speed is the feature and the hazard.**

This is not hypothetical. A large share of the well-known outages at major companies in the last decade, when you read the public write-ups, **began with a configuration change.** They share a shape:

1. A small change, believed safe
2. **Applied everywhere at once**
3. Which broke something needed to undo it, or broke faster than anyone could react

Code deploys are dangerous too, and the industry learned to make them slow and gradual. **Config systems are a way to change production while bypassing all of that**, unless they are designed not to.

### So there are two problems

The lesson is the tension between them:

1. **Distribution.** Get a value to hundreds of thousands of processes, in seconds, reliably, such that reading it is free. *Steps 3, 4, 6*
2. **Safety.** Make sure that a wrong value hurts a few machines and not all of them. *Steps 2, 5, 7*

A candidate who only designs the first has built a very efficient outage distribution network. **Saying that both are requirements, in the first two minutes, frames the whole answer.**

### Requirements and numbers

```
hosts                    200,000
processes reading        ~1,000,000
flag checks per second   billions
config changes a day     thousands
propagation target       under 10 seconds, when urgent
config size              a few hundred MB in total
```

Two observations:

- **Reads outnumber writes by something like a billion to one.** Reading must cost nothing
- **The data is small.** Every host can hold all of the configuration it needs, locally. That will make the read path very simple

### Config or code?

A scoping question worth settling, since interviewers like to push on it. **Put in config what you may need to change faster than you can deploy, or for some users and not others.** Keep logic in code. A configuration format that grows conditionals and loops has become a programming language **with no tests, no types and a ten-second path to production.**

And **secrets do not go here.** API keys and passwords need access control, auditing and rotation, and belong in a secret manager.

### Reading the diagram

Two boxes with nothing between them: an **engineer** and an **application** marked *in-memory read.* The distance between them is the lesson. Everything added in later steps is either **something that makes the value travel** or **something that might stop it.**

### What an interviewer will push on

*"Design a feature flag system."* State the dual requirement first: propagate values to the whole fleet in seconds with free local reads, and make sure a bad value cannot reach the whole fleet at once. Then outline versioned config with review, a distribution tree, local caches and staged rollout.

> **New words**
> - **Configuration:** values that change a program's behaviour and are read at run time, without rebuilding it.
> - **Feature flag:** a configuration value that turns a feature on or off, often for a subset of users.
> - **Kill switch:** a flag intended for disabling a feature quickly in an emergency.

### Check yourself

**1. Why can a configuration change be more dangerous than a code deploy?**
It can reach every server in seconds without the build, test and gradual rollout steps that a code deploy normally passes through.

**2. Should a database password be stored as a feature flag? Why not?**
No. Secrets need restricted access, auditing and rotation, and a config system distributes its values widely. Use a secret manager.

## 2
### Where does the number live before it is live?

The quickest thing to build is an admin page with a text box:

```
payment_timeout_seconds   [ 30        ]   [ Save ]
```

Press Save and it goes into a database, and from there to the fleet. Now imagine operating it.

- **Who changed this to 30, and when, and why?** Nobody knows
- **What was it last week?** Gone
- **Did anybody look at the change before it went out?** No
- **What stops someone saving `banana`?** Nothing
- **How do we undo it at 2:25 am?** Try to remember the old value

Every one of those problems was solved long ago, for code.

### So treat it as code

Keep configuration **in a repository**, change it **through pull requests** and check it **automatically.** Facebook's paper on their system, Configerator, describes exactly this.

```
config-repo/
  payments/
    provider.py          # the values
    provider_test.py     # what must be true about them
  search/
    ranking.py
  OWNERS                 # who must approve what
```

A change to the timeout is now a diff:

```diff
  payments_provider = ProviderConfig(
      name="acme-pay",
-     timeout_seconds=30,
+     timeout_seconds=3,
      retries=2,
  )
```

with an author, a message, *"provider is hanging, incident 4471"*, a reviewer and a place in history.

### Four layers of checking

The value of this is in what runs between the diff and production. Each layer catches a different kind of mistake.

**1. Types.** The config has a schema, so nonsense cannot be expressed.

```python
@dataclass(frozen=True)
class ProviderConfig:
    name: str
    timeout_seconds: float
    retries: int
```

`timeout_seconds="banana"` fails to compile.

**2. Validators.** Code that states what must be true, written by the people who own the system. **This is where hard-won knowledge goes.**

```python
def validate(c: ProviderConfig):
    assert 1 <= c.timeout_seconds <= 60, \
        "provider p99 is 900 ms; below 1 s fails most calls"
    assert c.retries <= 3, \
        "more than 3 retries caused the March outage"
    assert c.timeout_seconds * (c.retries + 1) <= 90, \
        "total must fit inside the gateway's 90 s limit"
```

Replay the typo from step 1. **`0.3` is rejected, with a sentence explaining why**, at 2:10 am, before it goes anywhere. Note the third rule: an invariant **between** values, each of which looks fine alone. Those are the ones humans miss.

**3. Review.** A second person reads the diff, from the team that owns the area. Humans catch what nobody thought to encode: *"wait, this is the config for Europe too."*

**4. Compile.** The repository's definitions are **evaluated into the plain values that servers will read**, usually JSON.

```json
{ "name": "acme-pay", "timeout_seconds": 3.0, "retries": 2 }
```

This separation is worth pointing out. **Authors get functions, imports and shared definitions, so that they do not copy-paste. Servers get inert data.** No configuration logic ever runs in production.

### What you get for free

Once it is in version control:

| Question at 3 am | Answer |
|---|---|
| What changed in the last hour? | `git log --since="1 hour ago"` |
| Who knows about this? | The author and the reviewer |
| **How do I undo it?** | **Revert the commit.** It goes out through the same pipeline |
| Did this setting exist during last month's incident? | Check out that date |

"What changed?" is the first question in almost every incident. **A single timeline of every production config change is one of the most valuable things this system produces.**

### "But it is an emergency"

The objection is fair. At 2:10, waiting for a reviewer costs money. So design the emergency path on purpose:

- **Kill switches are pre-approved.** Turning off recommendations needs no review, because the decision was reviewed when the switch was created
- **Break-glass** exists for the rest: one person can merge, **the validators still run**, the on-call lead is notified and a review happens in the morning
- **Reverting is always fast**

What is never skipped is validation, since that costs two seconds and is what stops `0.3`.

### And who edits business values?

A product manager wants to change free delivery from ₹499 to ₹399 and does not write Python. That is fine: give them **a form that opens a pull request** behind the scenes, with the same validators and history. The interface can differ. The pipeline should not.

### Reading the diagram

A new box: **config repo, code + review**, with an arrow from the engineer labelled *change.* Walk the typo through it and name the layer that stops it. Then invent a mistake that passes all four layers, because there are plenty, **and that is why step 5 exists.**

### What an interviewer will push on

*"How do you stop a bad config value from being written?"* Keep config in version control with typed definitions, validators that encode invariants including cross-field ones and code review by owners, compiled to plain data for serving. Have a break-glass path that still runs validation. Then add that review isn't enough, so rollout is staged.

> **New words**
> - **Validator:** code that checks a proposed configuration against rules that must hold.
> - **Break-glass:** an emergency procedure that bypasses some normal controls, with extra logging and review afterwards.

### Check yourself

**1. A timeout of 40 s and a retry count of 3 are each within their allowed ranges. What kind of validator catches that together they exceed a 90 s gateway limit?**
A cross-field invariant, which checks a relationship between values and not each value alone.

**2. Why compile configuration to plain data before distributing it?**
Servers then only parse inert values. No configuration code runs in production, and what is deployed can be inspected exactly.

## 3
### From one commit to two hundred thousand machines

The change is merged. It now has to reach **200,000 hosts within seconds.**

### The naive designs

**Every host polls a central server.** To notice changes within 5 seconds, each polls every 5 seconds:

> 200,000 hosts ÷ 5 s = **40,000 requests a second**, to say "nothing has changed" 99.99% of the time

And if processes poll individually, with five per host, it is a million clients.

**The central server pushes to every host.** It must hold 200,000 open connections, and on each change **send 200,000 copies of it.** A 1 MB change is 200 GB out of one place. It takes a long time, and the central server is now extremely precious.

### Use a tree

The standard answer to "one source, many receivers" is to **fan out in layers**, the way a company-wide announcement travels: the CEO tells ten directors, each tells their managers, each manager tells a team.

```
                    versioned store              1   (a few replicas)
                  ╱        │        ╲
           observer     observer     observer    ~300  (a few per cluster)
           ╱   │  ╲                              
      proxy  proxy  proxy   ...                  200,000 (one per host)
       ╱│╲    ╱│╲    ╱│╲
      app app app app app app                    1,000,000 processes
```

Count the fan-out at each level:

- The **store** talks to about 300 **observers**
- Each observer talks to about 700 **host proxies**
- Each proxy talks to the handful of **processes on its own host**

**No component talks to more than about a thousand others.** A change crosses three hops, each taking well under a second or two, so it is everywhere in seconds, and the store sent it 300 times and not 200,000.

### Each layer, briefly

**The versioned store** is the source of truth for what is currently live: a small, strongly consistent database such as etcd or ZooKeeper. Every change gets an increasing **version number.**

**Observers** keep a full copy and serve it onwards. They take no writes and hold no votes, so there can be as many as needed, and losing one is uneventful: its proxies connect to another.

**The host proxy** is a daemon, one per machine. It maintains **one watch** on an observer, keeps the values **on local disk** and serves the processes on the machine. That file on disk will matter a great deal in step 6.

### Send what changed

The proxy does not re-download configuration. It holds an open stream and says where it has got to:

```
proxy:     watch, from version 88,410

           … minutes pass, nothing is sent …

observer:  version 88,411
           payments/provider.json → {"timeout_seconds": 3.0, ...}
```

One changed file, a few hundred bytes. These are **deltas**, and the version number makes the protocol self-repairing:

```python
def on_update(update):
    if update.version <= state.version:
        return                          # duplicate. ignore
    if update.version != state.version + 1:
        return resync()                 # we missed one. fetch a snapshot
    state.apply(update)
    disk.write_atomically(state)
    state.version = update.version
```

A proxy that was disconnected for ten minutes reconnects with its version and receives what it missed, or a fresh snapshot if that is too much. It is the same cursor-and-log pattern as file sync.

Note `write_atomically`: the file is written under a temporary name and renamed, **so a crash never leaves half a config on disk.**

### Two more properties worth a sentence

**Hosts subscribe to what they need.** A search server does not want the payments config. Sending each host only the files its services read cuts the traffic and, as a bonus, **limits what a compromised host can see.**

**Large values go by reference.** If some team has a 500 MB model file that changes daily, pushing it down this tree would delay everyone's kill switches. The tree carries a small pointer, *"ranking model is now blob a3f9"*, and hosts fetch the blob separately, often peer to peer. **Keep the urgent path light.**

### Reading the diagram

The diagram has filled in: **versioned store**, **regional observers** and **host proxy, disk cache**, connected in a chain, with *watch* on one of the arrows. Change the timeout and follow it to one process on one host in Singapore. How many copies did the store send? And then kill one observer: who notices?

### What an interviewer will push on

*"How do you get a config change to 200k servers within seconds?"* A distribution tree: a consistent store, a layer of observers per cluster and a proxy on each host holding one watch and serving local processes. Updates are versioned deltas, gaps trigger a resync and each node fans out to at most about a thousand.

> **New words**
> - **Fan-out:** the number of recipients one component sends to.
> - **Watch:** a long-lived subscription that delivers changes as they happen.
> - **Observer:** a read-only replica that relays data onward without taking part in consensus.

### Check yourself

**1. A store has 400 observers and each serves 500 host proxies. How many hosts are reached, and how many copies of an update does the store send?**
200,000 hosts, with 400 copies sent by the store.

**2. A proxy at version 90 receives an update for version 93. What should it do?**
It has missed 91 and 92, so it should not apply the delta. It requests the missing updates or a fresh snapshot.

## 4
### How often is a flag read?

This step is short and contains one number that decides an architecture.

A developer writes:

```python
if flags.enabled("new_checkout"):
    return new_checkout(cart)
return old_checkout(cart)
```

**How often does that line run?**

### Work it out

```
requests to the company's services     5,000,000 per second
flag checks per request                ~50
                                       ──────────
flag checks                            250,000,000 per second
```

A quarter of a **billion** evaluations a second, and that is a conservative figure. One request passes through many services, and each checks flags for features, experiments, limits and kill switches.

### Now consider doing it remotely

The obvious design for a "feature flag service" is a service: call it and ask.

- **Throughput.** 250 million requests a second. That would be **the largest service in the company by a wide margin**, existing to return booleans
- **Latency.** Even at 1 ms a call, 50 checks adds **50 ms to every request** in the company
- **Availability.** If it is down, what does `flags.enabled` return? **Every service in the company now depends on it to handle any request at all**

It is not expensive. It is impossible. **That is the sentence the callout asks for**: say the check rate, and then say why remote evaluation cannot work.

### So it is a memory read

The value was delivered to the host by the tree in the previous step. The last hop is from the proxy into **the application's own memory**, and a check is a dictionary lookup.

```python
class Flags:
    def __init__(self):
        self._values = load_from_proxy()        # at startup
        proxy.on_change(self._swap)             # background

    def _swap(self, new_values):
        self._values = new_values               # atomic reference swap

    def enabled(self, name, default=False) -> bool:
        return self._values.get(name, default)  # ~100 ns
```

Read the three methods:

- **At startup**, the whole set of values is loaded
- **On a change**, a background thread builds the new set and **replaces one reference.** Readers see the old set or the new one, never a mixture, and no lock is needed
- **A check** touches nothing but memory. **About a hundred nanoseconds**, ten thousand times faster than the fastest network call

### Compare the three places it could live

| Where the value is read from | Per check | 250M/s costs | Works if the config system is down |
|---|---:|---|:---:|
| A remote service | ~1 ms | An enormous fleet | **No** |
| A file on the host, read each time | ~10 µs | Syscalls and parsing everywhere | Yes |
| **The process's memory** | **~0.1 µs** | **Nothing noticeable** | **Yes** |

### Details that bite

**A request should see one version.** Suppose a flag changes halfway through handling a request: the price is calculated with the new tax rule and the invoice is rendered with the old one. So take a snapshot of the flags **once, at the start of the request**, and use it throughout.

```python
def handle(request):
    f = flags.snapshot()          # one consistent view
    ...
```

**Every check needs a default.** `flags.enabled("new_checkout", default=False)`. If the flag does not exist, because it was deleted, misspelled or has not arrived yet, **the code must do something safe**, and the author decides what at the point of writing it. For a new feature, the default is off.

**Evaluation is local too, not just storage.** A rule such as *"on for 5% of users in India"* is shipped as the rule, and **evaluated in process** against the current user. No call is needed to decide whether Asha is in the 5%. How that is done stably is in step 7.

**Browsers and phones are different.** They cannot hold the company's config or run its rules. A backend evaluates the handful of flags relevant to that user and sends **the results** with a response the client was going to fetch anyway.

### The general principle

It is worth extracting: **separate how often data changes from how often it is read, and move the work to the rare side.** This data changes thousands of times a day and is read trillions of times a day, so all the effort goes into pushing a change, and reading is made free. The same reasoning put the rate limiter's rules in memory and the trie in typeahead.

### Reading the diagram

The same boxes. Look at the label that has been on the application since step 1: **in-memory read.** Now write two numbers on the diagram: thousands per day on the arrows from the engineer to the proxy, and hundreds of millions per second inside the last box. That asymmetry is the design.

### What an interviewer will push on

*"Should the application call the flag service on each check?"* No. At hundreds of millions of checks a second it would be an enormous, latency-adding, critical dependency. Push values to the host and into process memory, evaluate rules locally, snapshot once per request and give every check a safe default.

> **New words**
> - **Local evaluation:** deciding a flag's value inside the application from locally held rules and values.
> - **Atomic swap:** replacing a reference to old data with a reference to new data in one step.

### Check yourself

**1. A service handles 100,000 requests a second and checks 30 flags per request. How many remote calls a second would per-check evaluation need?**
Three million.

**2. Why take one snapshot of flag values at the start of a request?**
So that a change arriving mid-request cannot make different parts of the same request behave inconsistently.

## 5
### Valid, reviewed and wrong

A change passed every check in step 2:

```diff
- connection_pool_size = 50
+ connection_pool_size = 400
```

It is an integer. It is within the allowed range. A thoughtful reviewer approved it, because the service was running short of connections. **At 400 connections from each of 3,000 servers, the database is asked for 1.2 million connections, and it falls over.**

Nobody could have known that by reading the diff. **Some mistakes can only be discovered by running them.** And the distribution tree from step 3 is very good at running them on every machine at once.

### So do not apply it everywhere at once

The idea is the one that made code deploys safe. **Apply the change to a few machines, look at them and continue only if they are fine.**

```
stage 0     20 hosts in one cluster         watch  5 min
stage 1     1% of hosts                     watch 10 min
stage 2     10% of hosts, one region        watch 15 min
stage 3     one full region                 watch 30 min
stage 4     everywhere
```

Replay the pool size. At stage 0, **20 servers ask for 8,000 connections.** Their error rate jumps within a minute. **The rollout stops and reverts itself.** Twenty machines had a bad five minutes, and 199,980 never heard about it.

### What "look at them" means

This is the part to be specific about, because "monitor it" is not a design. A **canary service** compares the machines that have the change with **similar machines that do not, over the same minutes.**

```python
def healthy(stage) -> bool:
    new = metrics.for_hosts(stage.hosts,   last=stage.window)
    old = metrics.for_hosts(stage.control, last=stage.window)

    return (
        new.error_rate   < old.error_rate   * 1.2
        and new.p99_ms   < old.p99_ms       * 1.3
        and new.crashes  <= old.crashes
        and new.checkouts_per_req > old.checkouts_per_req * 0.95
    )
```

Three things in that function are deliberate:

- **It compares with a control group**, and not with a threshold or with yesterday. If traffic doubles because of a cricket match, both groups double together, and the comparison still works
- **It looks at several signals**, since a change can improve latency by failing every request quickly
- **The last line is a business metric.** A config that hides the Pay button produces no errors at all, fast responses and no revenue

### Soak time

Why wait five or thirty minutes at each stage, when the metrics look fine after one? **Because some failures are slow.** A memory leak takes an hour to matter. A cache with a new TTL looks wonderful until entries start expiring. A connection leak looks fine until the pool is empty. The waiting is called **soak time**, and it gets longer as the stage gets larger, since being wrong gets more expensive.

### Revert must be automatic

When the check fails, **the system puts the old value back by itself, and then tells the author.** Not: pages a human who reads a dashboard, decides and finds the button. At 2:30 am that takes twenty minutes, and the whole point was not to spend them.

```python
for stage in rollout.stages:
    store.apply(change, to=stage.hosts)
    sleep(stage.window)
    if not healthy(stage):
        store.revert(change)
        notify(change.author, evidence=stage.report)
        break
```

The message to the author includes the evidence: *"reverted after 3 min: errors on canary hosts 14% against 0.2% on control. Top error: too many connections."*

### Stage along the right axis

A subtlety that distinguishes a strong answer. **"1% of hosts" protects you only if the damage is per host.** The pool size change hurts a shared database, so 1% of hosts is a fair sample. But consider:

- A change to **a database schema setting** is global the moment it is applied anywhere. It has to be made safe in another way
- A change that makes servers **send a new message format** may break the *receivers*, which are on other hosts entirely. The canary looks healthy while its peers fall over
- A change that only matters **at midnight**, or on the first of the month, passes any daytime canary

Saying "I'd ask what the blast radius of this particular change is, and stage along that" is exactly the right instinct.

### Not everything can wait an hour

A kill switch during an incident must be fast. So the policy has **lanes**: emergency switches go to everyone in seconds, routine values take the staged path and high-risk areas such as networking take a slower one. **The lane is a property of the config, decided in advance**, and not a choice made under pressure by whoever is typing.

### Reading the diagram

Two new boxes: a **canary service**, between the repo and the store, and **health metrics**, with an arrow labelled *compare.* Walk the pool size change through: merged, validated, applied to 20 hosts, compared and reverted. Then point to the box that the change **never reached.**

### What an interviewer will push on

*"A config change passed review and took down production. How would you prevent that?"* Staged rollout with health gates: apply to a small set of hosts, compare errors, latency and a business metric against a control group, soak, widen and revert automatically on regression. Keep a fast lane only for pre-approved kill switches.

> **New words**
> - **Canary:** a small subset of machines that receives a change first.
> - **Control group:** comparable machines without the change, used as the baseline.
> - **Soak time:** a waiting period at a rollout stage to let slow-appearing problems show.

### Check yourself

**1. Why compare canary hosts with a control group and not with yesterday's numbers?**
Traffic and conditions change over time. A simultaneous control group experiences the same conditions, so the difference can be attributed to the change.

**2. A change causes a slow memory leak. Which part of the rollout is designed to catch it?**
Soak time at each stage, which gives slow failures time to appear before the change widens.

## 6
### And when this system fails?

We have built something that every service in the company reads. So the question from the authorization lesson applies: **if the config system is down, is everything down?**

The answer must be no, and it is achieved with one decision: **hosts keep the last good values on their own disk.**

### Take it apart, piece by piece

Go through the tree from step 3, killing one component at a time.

| What fails | What happens to serving traffic | What stops working |
|---|---|---|
| An observer | **Nothing.** Its proxies connect to another | Nothing |
| All observers in a region | **Nothing.** Hosts use the values they have | New changes don't reach that region |
| The versioned store | **Nothing** | **Nobody can change anything** |
| A host proxy | **Nothing.** The app has values in memory | That host stops receiving updates |
| An app restarts while everything above is down | **Nothing.** It reads the file on disk | |
| The entire config system, for six hours | **Nothing** | **Authoring stops** |

Read the middle column. It says the same thing on every line, and that is the property: **authoring stops, serving does not.** A six-hour outage of this system is an inconvenience for engineers and invisible to customers.

### How that is implemented

The startup path of an application is where it is won or lost:

```python
def load_config():
    for source in (from_proxy, from_disk_cache, from_baked_in_defaults):
        try:
            values = source()
            validate(values)
            return values
        except Exception as e:
            log.warning("config source %s failed: %s", source.__name__, e)
    raise SystemExit("no usable config")
```

Three sources, in order:

1. **The proxy**: current values
2. **The disk cache**: the last values this host received, possibly hours old
3. **Defaults shipped inside the application's build**: for a brand new machine that has never received anything

What it never does is **wait for the config system to come back.** A startup that blocks on a remote service turns that service's outage into yours, at the moment you are restarting things to fix it.

### Stale is better than absent

It is worth saying why old values are acceptable. A timeout that was correct this morning is almost certainly still a reasonable timeout this afternoon. **The dangerous response to missing config is to run with empty config**: zero timeouts, no rate limits, every feature flag off at once.

Which raises a nastier failure than the system being down: **the system being up and serving nothing.** A bug makes the store return an empty set of values, and the tree faithfully distributes emptiness to 200,000 hosts, **which overwrite their good disk caches with it.** So a proxy checks before accepting:

```python
def accept(new, current):
    if len(new) < 0.5 * len(current):
        alert("config shrank by over half; refusing")
        return False
    return validate(new)
```

*If the new state is suspiciously unlike the old one, keep the old one and shout.* Last known good is only useful if it cannot be replaced by known garbage.

### The loop to break

Now the callout, which is the subtle one: **the config system must not need its own config to recover.**

Imagine this chain, which is realistic:

1. A bad config change breaks **internal DNS**
2. You need to revert it, through the config system
3. The config system finds its database **by DNS name**
4. **So it cannot start.** And the engineers' tool for reverting uses single sign-on, **which also needs DNS**

The fix for the outage is locked behind the outage. There are well-known public incidents with exactly this shape, where the longest part was regaining the ability to act.

The defences are about **dependencies**, and they have to be designed in:

- The config system's own settings are **baked into its binary or held in local files**, and are not read from itself
- It finds its peers and its database **by IP or a static list**
- **A break-glass path to revert** exists that needs no DNS, no SSO and no internal tools, and it is **tested a few times a year**
- It does not depend on services that depend on it. **Draw its dependency graph and look for a cycle**

### A second loop, in the other direction

One more, briefer. After a long outage ends, **200,000 proxies reconnect in the same minute, each asking for a snapshot.** That is a thundering herd against the observers, and it can knock the system down again as it stands up. So reconnection uses **backoff with jitter**, and since every host already has nearly correct values on disk, **nobody is in a hurry.**

### Reading the diagram

The full chain, with the label on the host proxy now carrying its weight: **disk cache.** Put your hand over everything to the left of the proxies, so that only the hosts and their applications are visible. Restart an application. **Does it come up, and with what values?** If you can answer that, you have the step.

### What an interviewer will push on

*"What happens if your config service is down?"* Serving is unaffected: hosts use last known good values from memory and disk, and new processes start from the disk cache or built-in defaults. Only changes stop. Then add the two sharp edges: refuse suspicious empty updates, and make sure the config system has no circular dependency on its own config.

> **New words**
> - **Last known good:** the most recent configuration that was received and validated successfully.
> - **Circular dependency:** a situation in which a system needs something that in turn needs that system, so neither can start without the other.

### Check yourself

**1. The config store is down and a server reboots. How does its application get its configuration?**
From the last known good copy on the host's disk, or from defaults built into the application.

**2. A host proxy receives a valid-looking update that removes 95% of all keys. What should it do?**
Refuse it, keep the current values and raise an alert. A drop that large is far more likely to be a bug than an intended change.

## 7
### Five percent of whom?

The last step is the most used feature of the whole system, and it hides a small, good problem. A product team says:

> *"Turn the new checkout on for 5% of users."*

**Which 5%?**

### Try the obvious thing

```python
def enabled():
    return random.random() < 0.05
```

It is true that about 5% of calls return True. Now be Asha, a customer:

- She opens the cart. **New checkout**
- She taps back and opens it again. **Old checkout**
- She refreshes. **New checkout**

The product is haunted, she has half an order in one flow and half in the other and **the team cannot measure anything**, because there is no group of people who had the new experience.

The requirement that was left unsaid: **the answer must be the same for the same user, every time, on every server.**

### Hash the user

A hash function turns an id into a number that looks random and is **always the same for the same input.** So:

```python
import hashlib

def bucket(flag: str, user_id: str) -> int:
    h = hashlib.sha256(f"{flag}:{user_id}".encode()).digest()
    return int.from_bytes(h[:8], "big") % 10_000      # 0 … 9999

def enabled(flag: str, user_id: str, percent: float) -> bool:
    return bucket(flag, user_id) < percent * 100
```

Every user falls into one of 10,000 buckets. **5% means buckets 0 to 499.**

```
bucket("new_checkout", "asha")   →   312     312 < 500   on
bucket("new_checkout", "bo")     →  7841                 off
```

Check what that gives you:

- **Stable.** Asha is in bucket 312 today, tomorrow and on her phone
- **No coordination.** Every server computes the same number. Nothing is stored and nobody is asked
- **Growing is clean.** Raise it to 20% and the condition becomes `< 2000`. **Asha is still in**, and new users join her. Nobody who had the feature loses it

### Why the flag name is in the hash

Look at the input to the hash again: `f"{flag}:{user_id}"`. **The flag's name is part of it**, and leaving it out is a classic mistake.

Suppose we hashed only the user id. Then Asha is in bucket 312 **for every flag in the company.** She is in the first 5% of the new checkout, the first 5% of the new search and the first 5% of every risky experiment ever run. Two consequences:

- **The same unlucky people get every half-finished feature**
- **Experiments contaminate each other.** If the checkout test and the search test have the same users in them, a rise in orders cannot be attributed to either

With the name in the hash, **each flag shuffles users independently.** That is what the step means by *stable for each user, independent across flags*, and being able to explain both halves is the point.

### What to hash on

The id is a choice:

| Hash on | When |
|---|---|
| **User id** | Most product features |
| **Organisation id** | B2B products: colleagues must see the same interface |
| **Device id** | Before login |
| **Order or request id** | Backend changes where consistency per user does not matter |

### Flags do not end by themselves

Now the organisational half. It is three years later, and a new engineer reads this:

```python
if flags.enabled("new_checkout"):
    if flags.enabled("checkout_v2_fix"):
        if not flags.enabled("legacy_tax_temp"):
```

`new_checkout` has been at 100% since 2023. Nobody knows whether `legacy_tax_temp` can be removed. **With three flags there are eight possible paths through this code, and one of them has never run.** Every flag left behind is untested behaviour waiting for someone to flip it. There is a famous case of a trading firm losing hundreds of millions of dollars in under an hour when a deploy reactivated old code behind a reused flag.

So a flag is created with two fields that are required:

```yaml
new_checkout:
  owner: team-payments
  expires: 2027-03-31
  description: One-page checkout. Remove flag and old flow after launch.
```

**An owner, so that someone can be asked. An end date, so that someone is.** When the date passes, the system opens a ticket, and a flag that has been at 100% for a month is flagged for deletion. Kill switches are the deliberate exception, marked as permanent and tested occasionally.

### How much process is right?

The callout ends the lesson with the most senior idea in it: **track incidents caused by config, because that number decides how much friction is worth it.**

Every safeguard in this lesson costs something. Review costs minutes. Staged rollout costs an hour. A company with one config incident a year should not add more gates, **and a company where a third of its outages start with a config change should.** Without the number, the argument between "we are too slow" and "we keep breaking production" is settled by whoever is most tired.

### The whole answer, in one minute

> "Config lives in version control with typed schemas, validators and review, and compiles to plain data. It propagates through a tree, store to observers to a proxy on each host, as versioned deltas, and applications read it from memory because flags are checked hundreds of millions of times a second. Risky changes roll out in stages, compared against a control group, with automatic revert. If the system is down, hosts run on last known good values. Percentage flags hash the flag name plus user id, so assignment is stable per user and independent across flags."

### Reading the diagram

The complete system. Take *"new checkout: 5% to 20%"* and walk it from the engineer to Asha's phone, naming what each box does to it. Then take *"kill switch: recommendations off"* and walk it again, and say **which box it is allowed to pass through quickly.**

### What an interviewer will push on

*"How do you roll a feature out to 5% of users?"* Hash the flag name together with the user id into a bucket and enable it for buckets below the threshold. It's deterministic and needs no storage, raising the percentage keeps existing users in and including the flag name keeps experiments independent. Add ownership and expiry to control flag debt.

> **New words**
> - **Bucketing:** assigning users to numbered groups deterministically, usually by hashing.
> - **Flag debt:** feature flags and their code paths left in place after they are no longer needed.

### Check yourself

**1. A flag is raised from 10% to 30% using hash-based bucketing. Do any users who had the feature lose it?**
No. Users in buckets below the old threshold are also below the new one.

**2. Why include the flag name in the hash input?**
Otherwise the same users would fall into the first few percent for every flag, so they would get every early feature and experiments would be correlated.

**3. What two fields should be required when a feature flag is created?**
An owner and an expiry date.
