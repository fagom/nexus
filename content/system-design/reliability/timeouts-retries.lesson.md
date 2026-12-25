---
title: Timeouts, retries and circuit breakers
level: intermediate
minutes: 16
summary: The other service doesn't answer. Wait, try again or give up? The wrong answer turns a small stumble into a big fall.
outcomes:
  - Choose a timeout from measured values
  - Retry without finishing off a struggling service
  - Explain what a circuit breaker and separate pools do
key_points:
  - Every call to another computer needs a time limit. The default is often "for ever".
  - Only retry what may be repeated, with growing pauses and an element of chance.
  - Retries multiply over several layers. Retry in one place only, and with a budget.
  - If a service is down, stop asking for a while. It helps both of you.
references:
  - {kind: article, title: "Timeouts, retries, and backoff with jitter", url: "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/", source: Amazon Builders' Library, minutes: 20, why: "The standard work on this lesson. Every sentence has been paid for with an outage."}
  - {kind: article, title: Addressing cascading failures, url: "https://sre.google/sre-book/addressing-cascading-failures/", source: Google SRE Book, minutes: 30, why: "How one overloaded service pulls the others down, and what you can do about it."}
  - {kind: article, title: Making retries safe with idempotent APIs, url: "https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/", source: Amazon Builders' Library, minutes: 18, why: "The other side: how the called service makes repetition possible."}
interview:
  - q: How do you choose the timeout for a call?
    level: intermediate
    a: From measurements and from what the user is prepared to wait for. I look at how long the slowest normal calls take, for example the 99.9th percentile, and set it somewhat above that. Then I accept that one in a thousand is aborted wrongly. It also has to be shorter than the timeout of whoever is calling me, or I'll go on working for someone who has long since gone. Best is to pass on a deadline, so that everybody in the chain knows how much time is left.
  - q: A service has been overloaded for ten minutes. The cause has been removed, but it isn't recovering. Why?
    level: advanced
    a: Probably the retries are keeping it down. Each failed request creates two or three more, so the load stays higher than it can cope with, although the original reason is gone. This is called a metastable failure. To get out of it, I have to lower the load for a while, by rejecting some of the requests at the entrance or having the callers' circuit breakers open, and then let it back in gradually. For the future, I limit retries to a small share of the normal requests.
---
You ring a tradesperson. It rings. How long do you let it ring?

If you never hang up, you'll be standing in the hallway tomorrow. If you ring again every second, the line will be engaged for everybody. And if they obviously aren't in this week, you should **stop trying for a while**.

Everything in this lesson is already in this little scene.

## Hang up in time

A call to another service can go well, or fail quickly. The third case is the bad one: **it simply doesn't answer**. While your program waits, it holds on to a thread, a connection and memory.

:::slides
title: How a slow service pulls down a healthy one
nodes:
  u: crowd 0,1.5 Users
  s: server 4.6,1.5 Shop | 200 places
  r: service 10.4,0 Reviews
  p: service 10.4,3 Products
frames:
  - title: "Everything's normal"
    text: Each product page fetches the product and the reviews. Together 50 ms. Of 200 places, a few are occupied.
    links: ["u ~> s", "s ~> r", "s ~> p"]
  - title: "Reviews get stuck"
    text: The reviews service doesn't answer any more. No error, just silence. Every request waits.
    links: ["u ~> s", "s ..> r: …"]
    hot: [r]
  - title: "The places fill up"
    text: After a few seconds, all 200 places are taken by requests that are waiting for reviews.
    links: ["u -> s: full", "s ..> r: 200 waiting"]
    hot: [s, r]
  - title: "The shop is down"
    text: Nobody can buy anything any more, because the **stars below the product** are missing. Products and payment are fine.
    links: ["u ..> s"]
    hot: [s]
:::

With a limit of 300 milliseconds, the page would have appeared without stars, and hardly anybody would have noticed.

Look at your own tools: with many libraries, the default is **no limit at all**. That's the first thing to change in any project.

:::quiz
questions:
  - q: "A service normally answers in 30 ms, and 99.9% of the time within 200 ms. Which timeout is reasonable?"
    options: ["30 ms", "Around 250 to 300 ms", "30 seconds, to be on the safe side", "None"]
    answer: 2
    why: "Slightly above the slowest normal values. At 30 ms you'd abort half of all the good answers, and at 30 seconds all the places would long since be taken."
  - q: "Your service has a timeout of 2 seconds for its users. It calls another with a timeout of 5 seconds. What's wrong?"
    options: ["Nothing", "5 is too short", "The two have to be the same", "After 2 seconds the user has gone, but you go on waiting and working for 3 more seconds for nobody"]
    answer: 4
    why: "Limits must get shorter towards the inside. Better still is to pass a deadline through the entire chain."
:::

## Try again, but how?

Many errors are gone the next moment: a lost packet, a server that's just restarting. A second attempt helps. But three rules apply.

**One: only what may be repeated.** Reading, always. Writing only if a repetition does no harm (see the lesson on APIs).

**Two: with growing pauses.** After 100 ms, then 200, then 400. It gives the other side time to recover.

**Three: with chance.** If a thousand callers fail at the same moment and all wait for exactly 200 ms, they'll all be back at the same moment. A random share, known as **jitter**, spreads them out.

```python
import random, time

def with_retries(call, attempts=3, base=0.1, cap=2.0):
    for n in range(attempts):
        try:
            return call()
        except TemporaryError:
            if n == attempts - 1:
                raise
            time.sleep(random.uniform(0, min(cap, base * 2 ** n)))
```

:::sort
prompt: Try again?
buckets: [Try again, Don't]
items:
  - {text: "503 Service Unavailable", into: Try again, why: "\"Not at the moment.\" With a pause."}
  - {text: "400 Bad Request", into: "Don't", why: "The request is wrong. It'll be just as wrong the second time."}
  - {text: "Timeout while reading a product", into: Try again, why: "Reading does no harm."}
  - {text: "Timeout on a payment without an idempotency key", into: "Don't", why: "It may have worked. First ask what the state is."}
:::

## The avalanche

Now it gets dangerous. Your app calls service A, which calls B, which calls C. Each layer tries **three times** if something goes wrong. C has a problem.

:::bars
title: Attempts at the lowest service for one single click
unit: attempts
caption: "Three attempts on each layer multiply: 3 × 3 × 3."
items:
  - {label: "One layer retries", value: 3}
  - {label: "Two layers", value: 9}
  - {label: "Three layers", value: 27}
:::

C was a little overloaded. Now it gets up to 27 times the load. **The help has finished it off.** And it stays down, even when the original cause is long gone, because the retries themselves are now the overload.

There are two remedies. Retry **at one layer only**, best at the one directly above the fault. And set a **budget**: retries may make up at most 10% of the normal requests. With individual errors you don't notice the limit, and in a real outage it prevents the avalanche.

## Stop asking

If 95 of the last 100 calls have failed, the next one will probably fail too. A **circuit breaker** draws the conclusion, like the fuse in a flat.

:::slides
title: Three states
nodes:
  s: server 0,1.5 Shop
  c: lock 5.4,1.5 Circuit breaker
  r: service 10.8,1.5 Reviews
frames:
  - title: "Closed: everything flows"
    text: Calls pass through. The breaker counts the errors.
    links: ["s ~> c", "c ~> r"]
  - title: "Open: nothing gets through"
    text: Too many errors. For 30 seconds, every call is answered at once with "no", without even asking. The shop shows the page without stars.
    links: ["s ~> c", "c -> s: no, at once"]
    hot: [c]
  - title: "Half open: a trial"
    text: After 30 seconds, one single call may pass. If it succeeds, everything flows again. If not, another 30 seconds.
    links: ["s -> c", "c ~> r: one attempt"]
:::

It helps on both sides: you don't waste time waiting, and the other service gets some peace to recover.

Its relative is separate pools. Give the reviews at most 20 of the 200 places. If they get stuck, 20 are gone and 180 go on working. In shipbuilding, such partitions are called **bulkheads**, and one leak doesn't sink the whole ship.

:::cards
title: And what does the user see?
items:
  - {front: "Reviews aren't answering.", back: "Page without stars. Nobody complains."}
  - {front: "Recommendations aren't answering.", back: "Show the bestsellers from the cache."}
  - {front: "The price isn't answering.", back: "The last known price, if it's recent, with a check at the checkout."}
  - {front: "Payment isn't answering.", back: "Here there's no substitute. Say so honestly, keep the basket and offer to try again."}
:::

:::note
kind: warning
title: Code that never runs
text: "The path for emergencies is the least tested in the whole program. Deliberately build in errors: a switch that makes 10% of the calls to a service fail or hang. Otherwise you'll discover the mistake in the emergency path during the emergency."
:::

:::think
prompt: |
  At 14:00 a database is slow for 20 seconds. At 14:01 it's fine again. At 14:30 the shop is still down. Timeouts are 1 second, and every service makes 4 attempts without pauses. Explain what has been going on since 14:01, and what you'd do right now.
answer: |
  During the 20 seconds, every request timed out, and four attempts were made out of each. With two services in a row, up to sixteen. Users press "reload" as well. So the database is getting many times the normal load, it can't answer within a second, everything times out, and that creates new attempts. The original fault is gone. **The system is keeping itself down.**

  Right now, the load has to be lowered, or nothing will help. For example: reject 80% of the requests at the entrance with a friendly page. As soon as the database breathes again, let 20, 40, 60 percent back in step by step. Restarting the services alone would only fill the cold caches from the same database.

  Afterwards: retry in one place only, with growing random pauses and a budget of 10%. A circuit breaker in front of the database. And a page for users that doesn't tempt them to reload, but does that by itself after a random time.
:::
