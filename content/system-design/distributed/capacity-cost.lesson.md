---
title: Capacity and cost
level: staff
minutes: 14
summary: How much do we need, and what does it cost per customer? Engineers who can answer that make different designs, and usually better ones.
outcomes:
  - Work out from load tests and growth how much is needed
  - Calculate the cost of one unit, such as one order
  - Find the large items before you save on the small ones
key_points:
  - "Need = peak × growth × reserve for failure, divided by what one machine really manages."
  - Look at the cost per order or per user and not at the total bill. The total should rise if you're growing.
  - A few items make up most of it. Usually it's things that nobody's using.
  - Long commitments for the base load, flexible machines for the peaks.
references:
  - {kind: article, title: Software engineering in SRE, url: "https://sre.google/sre-book/software-engineering-in-sre/", source: Google SRE Book, minutes: 25, why: "How Google got from hand-made spreadsheets to planning by goals."}
  - {kind: article, title: We have left the cloud, url: "https://world.hey.com/dhh/we-have-left-the-cloud-251760fb", source: David Heinemeier Hansson, minutes: 5, why: "A public calculation in favour of your own hardware. Check which of the assumptions are true for you."}
  - {kind: code, title: Napkin math, url: "https://github.com/sirupsen/napkin-math", source: Simon Eskildsen, minutes: 20, why: "Contains cost figures per unit too, for quick rough calculations."}
interview:
  - q: The cloud bill has gone up by 40%. How do you go about it?
    level: staff
    a: First I ask whether that's bad. If the number of orders has risen by 60%, we've become cheaper. So I calculate the cost per order over time. Then I look at which items have grown, by service and team, because usually three or four explain nearly everything. Typical finds are forgotten test environments, logs that nobody reads, data transfer between zones and oversized databases. For each I note the saving and the effort, and start with the ones that are quick and reversible.
  - q: How many servers do we need for a peak of 20,000 requests a second?
    level: staff
    a: I measure what one server manages while still keeping its response-time target, not its absolute maximum. Say 1,000. Then I leave some reserve, so that at the peak it runs at about 60 to 70%, which makes 30. If I have three zones and one may fail, the other two have to take the peak, so 15 per zone and 45 in total. On top of that comes growth until the next planning date. I'd check the result with a load test, because a dependency such as the database may be the real limit.
---
A caterer is asked: "How many sandwiches do we need for Saturday?"

A beginner says "200", because 200 guests are coming. An experienced one asks: How many came last year? How many does each eat? What if one of our vans breaks down? **And what's one left-over sandwich worth compared with a hungry guest?**

The fourth question is the one that's missing in most technical plans.

## The calculation

:::order
prompt: How do you get from users to the number of servers?
items:
  - Find out the peak and not the average
  - "Multiply by growth until the next planning date"
  - Measure what one server manages *while still keeping its target*
  - "Divide, and leave reserve at the peak"
  - "Add enough that one zone may fail"
  - "Check with a load test"
why: "The third step is where people deceive themselves. A server may be able to process 2,000 requests a second, but above 1,200 every answer takes three seconds. So its capacity is 1,200."
:::

An example. Peak 12,000 a second. 50% growth in the coming year: 18,000. One server manages 1,000 within its target, and we load it to 70%, so 700. That makes 26. With three zones, two of which have to be enough: 13 per zone, **39 in total**.

Out of 12 has come 39. That isn't waste. Each step has a reason, and you can discuss each one individually: do we have to survive the failure of a zone at the exact moment of the annual peak?

:::quiz
questions:
  - q: "Three zones, and any one of them may fail. What's the highest load each may have in normal operation, if 90% is the upper limit in an emergency?"
    options: ["60%", "30%", "45%", "90%"]
    answer: 1
    why: "The load of one is spread over two: 60 + 30 = 90. With two zones, it would only be 45%. More zones mean cheaper reserve."
  - q: "You double the web servers for a big day. In the load test, throughput doesn't rise. Why?"
    options: ["The test is wrong", "The limit is somewhere else, usually at the database or a third party", "Web servers don't scale", "Too few users"]
    answer: 2
    why: "Capacity is always the capacity of the narrowest point. That's why you test the whole system and not the parts."
:::

## The price of a single order

"We're paying 80,000 a month for the cloud." Is that a lot? **It can't be answered.** For a company with 100 customers it's absurd, and with ten million it's a bargain.

Only this number says something: cost per unit.

:::bars
title: The bill rises, the costs fall
unit: cents per order
caption: "An example. The monthly bill rose from 40,000 to 80,000 dollars, the orders from 1 to 4 million."
items:
  - {label: "January", value: 4}
  - {label: "June", value: 2.8}
  - {label: "December", value: 2}
:::

This number changes conversations. A new feature costs 3,000 a month? Nobody knows if that's a lot. It costs 0.3 cents per order, and an order brings in 90 cents? Go ahead. A free plan that costs 40 cents per user per month, with 2 million users? *Now we should talk.*

## Where the money goes

Nearly always, a few items make up most of it, and nearly always there are things among them that **nobody uses**.

:::cards
title: Guess what the reason was
items:
  - {front: "20% of the bill: a database that's asked twice a day", back: "A test environment from a project that ended two years ago. Every resource needs an owner and an expiry date."}
  - {front: "15%: data transfer, although hardly anything goes to the internet", back: "Services chat back and forth between zones, and that's charged. Let them prefer neighbours in the same zone."}
  - {front: "12%: logs", back: "Every request writes 40 lines at the \"debug\" level, kept for a year. Who has ever read them?"}
  - {front: "30%: servers at 8% load", back: "Sized for a peak three years ago. Make them smaller, or let them grow and shrink automatically."}
:::

:::sort
prompt: Which one first?
buckets: [Straight away, Later, Leave it]
items:
  - {text: "Delete unused test environments, 9,000 a month", into: Straight away, why: "An afternoon, no risk."}
  - {text: "Rewrite the main service in a faster language, 15,000 a month", into: Later, why: "Six months of work and great risk. Do the sums on when it pays off."}
  - {text: "Smaller pictures, 7,000 a month, and the page gets faster", into: Straight away, why: "Rare and precious: cheaper **and** better."}
  - {text: "Save one server at 60 a month by combining two services", into: Leave it, why: "One meeting about it costs more."}
:::

## Buying cleverly

:::compare
title: Three ways of paying for the same machine
tabs:
  - label: By the hour
    text: |
      Full price, no commitment.

      **For** peaks, trying things out, and everything you don't know enough about yet.
  - label: Committed
    text: |
      You promise one to three years and pay up to about half less, or even below that.

      **For** the base load that's always there. Don't commit for the peak, only for the bottom of the curve.
  - label: Left-overs
    text: |
      Capacity that nobody else wants at the moment, often 60 to 90% cheaper. It can be taken away with two minutes' notice.

      **For** work that can be interrupted: nightly jobs, tests, converting videos.
:::

And the big question, cloud or your own hardware? Honestly: it depends. With an even, large and well-known load, your own can be much cheaper. In return, you need people who know about it, and you have to order today what you'll need in nine months. With a small or strongly fluctuating load, the cloud wins, because you only pay for what you use.

:::note
kind: insight
title: Architecture is a price list
text: "Nearly every decision in this track has a price tag. Three copies of the data: three times the storage. A second region: nearly double. Keeping logs for a year instead of a month: twelve times. That doesn't mean \"don't do it\". It means **write the price next to it**, so that the person paying can decide."
:::

## Making it last

One big savings project a year achieves little. After three months, everything's back. What does help is that every team can see **its own** number, weekly, next to its response times. Nobody needs to be told off. Engineers optimise what they can see.

:::think
prompt: |
  Your product offers unlimited storage for photos at 5 euros a month. The average user has 40 GB, but the top 2% have 4 TB on average. Storage costs 2 cents per GB per month, and three copies are already included in that. Do the sums, and suggest something.
answer: |
  The average user costs 0.80 euros. With 5 euros of revenue, that's fine. One of the top 2% costs 80 euros a month, and pays 5. Per 100 users: 98 × 0.80 ≈ 78 euros plus 2 × 80 = 160, so 238 euros of costs against 500 of revenue. **Two people cause two thirds of the costs.** The product isn't making a loss, but it's subsidising two people heavily, and "unlimited" attracts exactly those.

  Technically: photos older than a year are hardly ever opened. In a cheaper class at, say, 0.4 cents, the expensive user falls to well below 30 euros. Small previews remain in fast storage, so nobody notices when scrolling. Recognising duplicate files helps too.

  For the product: a fair limit, such as 2 TB, with an extra price above it. It affects a tiny minority and gets rid of the largest risk. Existing customers should get good notice.

  This is what a good architect does here: bring both options with numbers, and not just say "we need cheaper storage".
:::
