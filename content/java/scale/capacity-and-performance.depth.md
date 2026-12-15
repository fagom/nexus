## Going deeper

Little's law applies to any stable system and any boundary: threads busy, connections in use or memory held by requests in flight. As utilisation approaches one, waiting time grows without bound, so plan well below it. Fan-out multiplies load on downstream services. Measure with an open model that keeps sending at a fixed rate, or slow responses will hide themselves.

## Harder questions, answered

**Traffic doubles. Which breaks first?** Walk the path and compare each component's limit with its new demand; it is often the database connections or a partner's rate limit, not CPU.

**How often should you revisit the plan?** After significant releases, and on a schedule, since code gets slower gradually.

## A worked example

An API has 2 million daily users making 30 requests each: 60 million a day, about 700 per second on average. Peak traffic is usually several times that; assume 4 times, about 2,800, and add 50% growth, giving 4,200.

A load test shows one instance holds 400 requests per second within the latency target. That is 10.5 instances; run them at no more than 70%, giving 15, and spread over three zones so that losing one leaves 10, still just enough.

At 50 ms per request, 210 are in flight, about 14 per instance. If each needs the database for 10 ms, only 42 connections are busy across the fleet, so 10 per instance is ample. A pool of 100 per instance would let a bad moment open 1,500 connections.

## Common mistakes

- Planning from daily averages.
- Testing with an empty database or one repeated request.
- Forgetting downstream limits.
- Load tests that wait for each response before sending the next, which hides queueing.
- Ignoring start-up time when relying on autoscaling.

## What interviewers probe

This is the estimation step of a system design interview. State assumptions aloud, round boldly, and finish with a decision the number supports. Then say what you would measure to check it. Expect to be asked where the bottleneck moves as you add instances, usually to the database, and what you would do then: caching, read replicas, partitioning. Mention headroom for failure and for deploys, which temporarily reduce capacity.

## Check yourself

**Why does latency rise sharply near full utilisation?** Requests start waiting for one another, and queueing delay grows roughly with 1 / (1 − utilisation). At 90% busy it is several times what it is at 60%.

**When is autoscaling not enough?** When traffic rises faster than instances start, or when the limit is a database that does not scale with them. Scale ahead of known events.

## Practice

Estimate capacity for something you know: a chat service with a million daily users sending forty messages each, five connections open per active user at peak. Work through average rate, peak, storage per year and instances, and state every assumption.

Then check one number with a load test on your own machine, such as requests per second for a simple endpoint with a 20 ms database call. Compare it with Little's law. Where they disagree, find out which assumption was wrong; that investigation is what capacity planning really consists of. Revisit the estimate when traffic or features change.

## In one minute

Start from peak demand plus growth, measure what one instance sustains within the latency target, use Little's law for concurrency, keep headroom for losing a zone and check that the database and other dependencies survive the same numbers. Round boldly and state assumptions, then verify with a load test before relying on the result.

Revisit it each quarter.
