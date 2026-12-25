---
title: The thali that never came
level: advanced
minutes: 11
summary: "The waiter's forgotten your order. How long do you wait? When do you ask? And what happens if all 80 guests ask every ten seconds? Time limits and retries sound trivial, and have brought down more systems than any bug."
outcomes:
  - Choose time limits with a reason
  - Repeat with growing pauses and chance
  - Say what may be repeated
  - Stop repetitions from multiplying
key_points:
  - No time limit means for ever. That's often the default.
  - Set it a little above the 99.9th percentile, not by feel.
  - Longer pause each time, plus chance, otherwise they all come at the same time.
  - Only repeat what might work the second time, and does no harm.
  - Repeat at one level only. 3 × 3 × 3 is 27.
references:
  - {kind: article, title: "Timeouts, retries, and backoff with jitter", url: "https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/", source: "Marc Brooker, AWS", minutes: 15, why: "The best there is on the subject. How Amazon chooses its limits."}
  - {kind: docs, title: "Resilience Features", url: "https://docs.spring.io/spring-framework/reference/core/resilience.html", source: Spring, minutes: 10, why: "@Retryable and RetryTemplate have been built into Spring itself since version 7."}
  - {kind: article, title: "Addressing Cascading Failures", url: "https://sre.google/sre-book/addressing-cascading-failures/", source: Google, minutes: 30, why: "How retries turn a small disturbance into a large one."}
interview:
  - q: How do you choose a timeout?
    level: intermediate
    a: "From the distribution: I look at the 99.9th percentile of the service called, and go a bit above it, so I break off about one in a thousand good calls. Upwards it's limited by how long my own caller waits. Separate values for connecting, that's short, and for the answer. And in the overall time all attempts must fit, otherwise I'm working for somebody who's already gone."
  - q: Why jitter?
    level: intermediate
    a: "If a service was gone briefly, all clients fail at the same time. With a fixed pause they all come back at the same time too, and knock it down again. With a random share of the pause, they're spread out. Full jitter, so a random value between zero and the upper limit, spreads best."
---
You've ordered a thali. After 10 minutes, nothing. After 20, nothing. Has the waiter forgotten? Is the kitchen on fire? You don't know. Waiting for ever is silly. So you ask.

Now imagine 80 guests, all of them asking every ten seconds. The waiter does nothing any more but answer questions, and **nobody** gets any food.

Those are the two halves of this lesson: *break off waiting*, and *ask in a sensible way*.

## Without a limit

Many clients wait **for ever** by default. One hanging service, and your 200 threads get stuck there one after the other. After a minute your whole page is down, because of a service that delivers the weather.

```java
import java.net.http.*; import java.net.*; import java.time.*;
var client = HttpClient.newBuilder().connectTimeout(Duration.ofMillis(500)).build();   // connecting: short
var request = HttpRequest.newBuilder(URI.create("https://rates.example/usd"))
    .timeout(Duration.ofMillis(800))                                                   // the answer
    .build();
```

:::compare
title: How long?
tabs:
  - label: By feel
    text: |
      "30 seconds, to be on the safe side." With 50 requests per second, 1,500 are hanging at the same time as soon as it stalls.
  - label: With numbers
    text: |
      The service answers in 80 ms (50%), 250 ms (99%), 600 ms (99.9%). → Limit **700 ms**. You then break off fewer than one good call in a thousand.
  - label: From above
    text: |
      The user waits for 2 s at most. You have three calls one after the other. So all together, including repetitions, must stay under 2 s.
:::

## Ask again, but how?

A lost packet, a copy that's just restarting: many errors are gone the second time. So repeating is good. **If** you wait in between, longer each time:

> 100 ms, 200 ms, 400 ms …

And: with **chance**.

:::slides
title: Why chance?
frames:
  - title: "At 0 ms the service drops out briefly"
    text: "100 clients all fail at the same moment."
    viz:
      - {type: table, title: requests, rows: [without jitter, with jitter], cols: ["0 ms", "100 ms", "200 ms", "300 ms", "400 ms"], cells: [["100", "", "", "", ""], ["100", "", "", "", ""]], tones: {"0,0": bad, "1,0": bad}}
  - title: "Fixed pause of 200 ms"
    text: "All 100 come back at the same time. The service, only just up, falls down again."
    viz:
      - {type: table, title: requests, rows: [without jitter, with jitter], cols: ["0 ms", "100 ms", "200 ms", "300 ms", "400 ms"], cells: [["100", "", "100", "", ""], ["100", "", "", "", ""]], tones: {"0,0": bad, "0,2": bad, "1,0": bad}}
  - title: "Random between 0 and 400 ms"
    text: "Spread out. The service manages."
    viz:
      - {type: table, title: requests, rows: [without jitter, with jitter], cols: ["0 ms", "100 ms", "200 ms", "300 ms", "400 ms"], cells: [["100", "", "100", "", "100"], ["100", "26", "24", "27", "23"]], tones: {"0,0": bad, "0,2": bad, "0,4": bad, "1,0": bad, "1,1": found, "1,2": found, "1,3": found, "1,4": found}}
:::

Since Spring 7 it's built in, as an annotation (`@Retryable`) or in code:

```java
import org.springframework.core.retry.*;
var policy = RetryPolicy.builder()
    .includes(java.io.IOException.class)            // only these
    .maxRetries(2)
    .delay(Duration.ofMillis(100)).multiplier(2).jitter(Duration.ofMillis(50))
    .build();
int[] tries = {0};
String fetch() throws java.io.IOException { if (++tries[0] < 3) throw new java.io.IOException("busy"); return "83.2"; }
new RetryTemplate(policy).execute(() -> fetch())    // "83.2"
tries[0]                                            // 3
```

## What may be repeated?

:::sort
prompt: Repeat it?
buckets: [Repeat, Not]
items:
  - {text: "`GET /rates`, timeout", into: Repeat, why: "Only reading."}
  - {text: "400: quantity is -1", into: Not, why: "It'll be just as wrong the third time."}
  - {text: "503 with `Retry-After: 5`", into: Repeat, why: "In 5 seconds. The service has told you when."}
  - {text: "`POST /payments`, timeout, without a key", into: Not, why: "Perhaps it's already been paid! First make it repeatable."}
  - {text: "401: token expired", into: Not, why: "First a new token, then once more."}
:::

:::quiz
questions:
  - q: "A timeout on a payment. What do you know?"
    options: ["It didn't work", "It worked", "Nothing. It may not have arrived, still be running, or be done with only the answer lost", "The network's down"]
    answer: 3
    why: "This \"I don't know\" is the core of all distributed systems. The answer is called idempotency, next but one lesson."
  - q: "App → A → B → C. Each tries three times. C is down. How often is C asked per click?"
    options: ["3", "27: 3 × 3 × 3", "9", "1"]
    answer: 2
    why: "Exactly when C is in trouble, it gets 27 times the load. Repeat at **one** place, usually the one directly in front of it, and not in the others."
:::

:::bars
title: Requests at C per click while it's down
unit: requests
caption: "Each level with up to three attempts."
items:
  - {label: "Only one level repeats", value: 3}
  - {label: "Two levels", value: 9}
  - {label: "Three levels", value: 27}
:::

:::note
kind: tip
title: A budget for repetitions
text: "Allow repetitions only up to, say, 10% of normal traffic. If one in a thousand fails, all of them get a second chance. If everything fails, it stays at 110% load rather than 300%. That's the simplest protection against the avalanche."
:::

:::order
prompt: "Secure a call to a foreign service"
items:
  - "Look at the distribution of the answer times"
  - "Time limit for connecting and for the answer"
  - "Can it be repeated without harm?"
  - "Which errors are worth it?"
  - "At most 2 repetitions, growing pause, chance"
  - "Does everything together fit into my caller's time?"
  - "Count: how often are we repeating?"
why: "The last number is an early warning. If the share of repetitions rises from 0.1 to 3%, something's coming."
:::

:::video
youtube_id: yGO4Igb45V0
title: "Every engineer should know this"
channel: Software Developer Diaries
minutes: 9
why: "Retries, pauses and jitter with small simulations."
:::

:::think
prompt: |
  The user waits at most 3 s. Your service calls a tax service: limit 1 s, 3 attempts, pauses 200 and 400 ms. How long does it take in the worst case? And what does the user learn, if at 3 s they press reload?
answer: |
  1 + 0.2 + 1 + 0.4 + 1 = **3.6 seconds**. The user's gone after 3. The last attempt is for nobody.

  If they press reload, the whole thing begins **again**, while the first is still running. So the load doubles at the moment when the tax service is already struggling.

  Better: calculate from above.

  - Total budget: 3 s. For my own work 300 ms, and a reserve. That leaves about 2.4 s.
  - Two attempts of 1 s each, with a pause of up to 200 ms: 2.2 s. Fits.
  - Or look at the numbers first: if 99.9% come within 400 ms, a limit of 500 ms is enough. Then three attempts fit: 1.5 + 0.6 = 2.1 s, and the usual hiccup is over after 700 ms rather than 1.2 s.

  Shorter limits are thus often better for the user, not worse.

  And pass on the deadline: "I have 1.4 s left". Then the tax service can stop calculating when nobody's waiting any more. (gRPC does that by itself, with HTTP you send it in a header of your own.)

  Finally the question that's easily forgotten: what if it still doesn't work? The last known tax rate? An honest message "Please try again in a minute"? That's a decision for the business side and not for the `catch`.
:::
