---
title: The long tail
level: staff
minutes: 14
summary: 99% are fast. If a page asks a hundred servers, nearly everyone will meet the slow ones all the same. How to live with stragglers you can't avoid.
outcomes:
  - Calculate how rare slowness becomes common through fan-out
  - Use a second request sensibly, without doubling the load
  - Find the causes of a long tail
key_points:
  - If you wait for 100 answers, you wait for the slowest. A 1% chance of being slow becomes 63%.
  - You can't get rid of all the stragglers. Build so that they don't matter.
  - Send a second request if the first one is taking unusually long. A few percent more load cuts off the tail.
  - A nearly complete answer in time is often worth more than a complete one too late.
references:
  - {kind: paper, title: The tail at scale, url: "https://research.google/pubs/the-tail-at-scale/", source: Google, minutes: 25, why: "By Jeff Dean and Luiz Barroso. The paper on the subject, short and full of tried and tested tricks."}
  - {kind: article, title: Latency sneaks up on you, url: "https://brooker.co.za/blog/2021/08/05/utilization.html", source: Marc Brooker, minutes: 6, why: "Where a large part of the tail comes from, namely queues at high utilisation."}
  - {kind: article, title: Load balancing, url: "https://samwho.dev/load-balancing/", source: samwho, minutes: 20, why: "You can see for each method what happens to the 99th percentile."}
interview:
  - q: Your service calls 50 others in parallel. Each has a p99 of 100 ms and a median of 10 ms. What will your users experience?
    level: staff
    a: The chance that all 50 are below 100 ms is 0.99 to the power of 50, so about 60%. So around 40% of my requests take at least 100 ms, although each individual service looks good. My median is thus close to its p99. I'd first reduce the number of calls, then set a second request for those that take longer than the 95th percentile, and for parts that aren't essential I'd set a deadline after which I answer without them.
  - q: What are the dangers of sending a request twice?
    level: staff
    a: Under overload it makes things worse, because more work arrives precisely when everything's slow. So I only send the second one after a waiting time, limit it to a few percent of all requests, and cancel the slower one as soon as an answer is there. It has to go to a different server than the first. And the operation must be repeatable, so mainly reads. If it's slow because the data itself is expensive to process, it doesn't help at all.
---
A class of 30 wants to set off on a trip. Everybody's punctual, on average. But the bus only leaves **when the last one is there**.

Each child is late on only one day in a hundred. How often does the bus leave late? In one of four cases.

It's the same with a page that puts its answer together from thirty services. The speed isn't determined by the average, but by **whoever is slowest today**.

## Rare times many is frequent

:::bars
title: Chance that at least one answer is slow, if each one is in 1% of cases
unit: "%"
caption: "1 − 0.99 to the power of the number of calls."
items:
  - {label: "1 call", value: 1}
  - {label: "10 calls", value: 10}
  - {label: "30 calls", value: 26}
  - {label: "100 calls", value: 63}
:::

Read the last line again. Each server answers quickly 99% of the time. And yet almost **two thirds of all requests** are slow.

This is why large search engines and feeds care about the 99.9th percentile of a single server, which would be ridiculously picky for a small app.

:::quiz
questions:
  - q: "A search asks 100 servers in parallel. Each one takes 5 ms, and in 1% of cases 1 second. What's the typical response time?"
    options: ["About 5 ms", "Mostly around 1 second", "About 15 ms", "Exactly 500 ms"]
    answer: 2
    why: "In 63% of cases at least one has a bad day, and the search waits for it."
  - q: "Which measure helps most here at first?"
    options: ["Improving the average from 5 to 3 ms", "Bigger network cables", "Asking fewer servers per request, if possible", "Longer timeouts"]
    answer: 3
    why: "The average isn't the problem. Fewer calls mean fewer chances of meeting a straggler."
:::

## Where do stragglers come from?

Mostly nothing's broken. They're ordinary things that take time now and then:

:::cards
title: Why is this one request so slow?
items:
  - {front: "Every few minutes, a server pauses for 200 ms.", back: "Garbage collection, or a background job. Distribute them over time, or let them run in small steps."}
  - {front: "Some are only slow if one particular customer asks.", back: "They have 50,000 entries and not 50. It isn't chance but the data. More servers don't help, but a limit or a better query does."}
  - {front: "The slow ones are all on the same machine.", back: "A noisy neighbour, or a disk that's dying. Take it out."}
  - {front: "A quick one was stuck behind a slow one.", back: "The queue is the culprit. Large and small jobs should have separate queues, just like the express checkout in the supermarket."}
:::

Look for these causes, it's worth it. But with enough servers there's always **somewhere** something. So you also need a way of living with it.

## Ask a second time

You order a taxi. Normally it comes within 5 minutes. After 8 you ring another company, and take whichever arrives first. The other one, you cancel.

This is called a **hedged request**.

:::slides
title: The second request
nodes:
  s: server 0,1.5 Search
  a: db 9.6,0 Copy A
  b: db 9.6,3 Copy B
frames:
  - title: "Ask as usual"
    text: One request to copy A. In 95% of cases, the answer's there within 10 ms and nothing else happens.
    links: ["s ~> a"]
  - title: "It's taking longer"
    text: 10 ms are up, and there's no answer. This only happens to 5% of requests. Now the same question goes to copy B.
    links: ["s ..> a: …", "s ~> b: again"]
    hot: [a]
  - title: "Whoever's first wins"
    text: B answers after 4 ms. Total 14 ms instead of 1 second. A gets a message that it can stop.
    links: ["b ~> s: here", "s -> a: never mind"]
:::

The beauty of it is the price. Because you only ask a second time when it's *unusually* late, it costs just **5% more** requests. In one example, Google reports that the 99.9th percentile of a large read operation fell from 1,800 to 74 milliseconds, with 2% more requests.

Two conditions: the question must be repeatable without doing harm, and the second one must go **somewhere else**.

:::note
kind: warning
title: Never without a limit
text: "If the whole system is slow, *all* the requests take unusually long, and all are sent a second time. You've doubled the load at the worst moment. So always cap it: at most 5% of requests may have a second one. After that, you wait."
:::

## Not waiting for everybody

Sometimes the best solution is to let the last one go. A search over a hundred servers has 97 answers after 50 ms. Do you wait for the other three?

:::compare
title: What's missing if someone's missing?
tabs:
  - label: Hardly anything
    text: |
      Search results, recommendations, ads.

      **Set a deadline** and answer with what's there. Nobody notices that the 3% are missing. But count how often it happens, or your quality will quietly decline.
  - label: A piece
    text: |
      The product page without reviews.

      **Show the rest first** and add it later.
  - label: Everything
    text: |
      A bank balance from ten sub-accounts.

      Here you **have to wait**, or report an error honestly. A wrong total would be worse.
:::

:::sort
prompt: Which remedy against this straggler?
buckets: [Second request, Answer without it, Fix the cause]
items:
  - {text: "A random one of 200 copies is occasionally slow", into: Second request, why: "Another copy will be quick."}
  - {text: "The recommendation box takes 2 seconds in rare cases", into: Answer without it, why: "Nobody came to the page because of it."}
  - {text: "The report for the largest customer always takes 40 seconds", into: Fix the cause, why: "It's not chance. The second request would take 40 seconds as well."}
  - {text: "Every full hour, everything's slow for 10 seconds", into: Fix the cause, why: "Somebody has set up a job at minute 0. Probably many people have."}
:::

## Measure properly

A last pitfall. You have the p99 of 20 servers and want to know that of the whole service. **You can't average percentiles.** If 19 servers have 10 ms and one has 1,000, the average is 60, and that isn't anybody's p99.

Collect the distribution instead, that is, how many requests there were below 5, 10, 25, 50 ms and so on. Such histograms can be added together, and from the total you can read any percentile. All the common tools can do it, you only have to use it.

:::think
prompt: |
  A travel portal asks 40 airlines for prices in parallel and shows the results when all have answered. Typically 3 seconds, often 15. What would you change, and how do you prevent it from getting cheaper airlines overlooked?
answer: |
  The page waits for the slowest of 40, and with foreign systems there's always somebody. So don't wait: show results **as they arrive**. After one second, there are perhaps 25 on the page, and the user can start reading. A small note, "still searching with 15 airlines", is honest and even seems diligent.

  After about 6 seconds, stop. Whoever hasn't answered by then is missing. This is where your second question comes in: if a cheap airline is regularly too slow, the user sees worse prices. So measure per airline how often it misses the deadline, and what share of bookings it would normally bring. If necessary, ask the important ones earlier, or keep the prices of popular routes in a cache for a few minutes and show them marked as "price being checked".

  A second request doesn't help much here. There's only one system per airline, and if it's overloaded, you make it worse. Besides, many charge per request.

  And watch out for a detail in the interface: if results arrive later, the list mustn't jump under the user's finger. Announce new ones and have them sorted in at the click of a button.
:::
