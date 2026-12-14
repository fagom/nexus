## Going deeper

Client-side throttling needs no coordination: each client learns from its own rejections. It works poorly for clients that call rarely, which see too few samples. Deadlines should travel with requests so that work already abandoned is dropped at every hop. Queue discipline matters under overload: serving the newest first can keep more requests within their deadlines than strict first-come.

## Harder questions, answered

**How do you test this behaviour?** Load a service far past capacity in an isolated environment and check that goodput holds and that it recovers without restarts.

**Who decides criticality?** It should be set by the caller nearest the user and propagated, with limits on who may claim the highest level.

## A worked example

The throttling formula in Google's SRE book rejects a request locally with probability

```
max(0, (requests − K × accepts) / (requests + 1))
```

counted over the last two minutes, with K often about 2. If a client sent 1,000 requests and the backend accepted 800, then 1,000 − 1,600 is negative and nothing is rejected. If only 200 were accepted, the probability is (1,000 − 400) / 1,001, about 0.6. The client now drops 60% of requests itself, yet still sends enough to notice recovery.

A token bucket retry budget works differently: each success adds a fraction of a token and each retry spends one. When failures are widespread the bucket empties and retries stop.

## Common mistakes

- Retrying harder as errors rise.
- Health checks that remove overloaded but working instances, shifting load to the rest until all fail.
- Rejection that is as expensive as serving.
- All traffic marked critical.
- Recovery by restarting everything at once, into full traffic with cold caches.

## What interviewers probe

Explain a cascading failure step by step and name the feedback loop. Then break it at several points: deadlines, bounded retries with jitter, client throttling, server-side shedding by priority and bulkheads between dependencies. Say how you would bring a collapsed service back: cut traffic to a level it can handle, let it warm, then raise it in steps. Interviewers look for the idea that the system must be stable by itself, without a person acting in time.

## Check yourself

**What makes a failure metastable?** It is kept going by the system's own response, such as retries or an empty cache, after the trigger has disappeared.

**How do you test this before production does?** Load test past the limit, inject latency into a dependency and confirm that goodput stays level and recovery is automatic.

## Practice

Simulate it in a few dozen lines: a server that handles 100 requests per second, clients that time out after a second and retry three times, and a one-second stall. Plot successful requests over time. Then add jittered backoff, a retry budget and server-side rejection, one at a time.

The plot makes the point that no amount of words does: without limits the system can stay broken after the stall ends, because the retries alone exceed its capacity. With them, it recovers within seconds. Describe that curve in an interview and explain which change bent it, and why.

## In one minute

Overload feeds itself through retries and slow responses, and may persist after its cause has gone. Clients must back off by what they observe and limit retries; servers must reject early and cheaply, dropping the least important work first. Recovery means reducing load, warming up and raising it in steps. None of this can wait for a person to notice.

## One more question

**What is the first thing to do during such an outage?** Reduce incoming load: drop optional traffic, stop batch jobs and, if needed, admit only part of the users until the service keeps up again.
