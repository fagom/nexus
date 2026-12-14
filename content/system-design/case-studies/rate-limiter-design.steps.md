## 1
Decide what is limited, by user, key or address, and what happens on excess. An added millisecond or two rules out a database query per request.

## 2
A limit of 100 per minute enforced separately by 200 gateways allows up to 20,000. Sticky routing would help but breaks when gateways are added or fail.

## 3
A token bucket holds, say, 100 tokens and refills 100 per minute. A script reads, refills, takes one and writes in one step, so concurrent requests cannot spend the same token.

## 4
Rules such as “free plan: 60 a minute on search” are data. Gateways refresh them every few seconds and keep the last good copy if the config service is down.

## 5
`429` with `Retry-After: 12` tells a good client when to come back, which reduces hammering. Count rejections per rule to spot abuse or a limit set too low. Return the same shape of response from every gateway, so clients need one handling path.

## 6
Leasing 10 tokens at a time cuts Redis traffic tenfold and may let slightly more through. If Redis is unreachable, most APIs should allow traffic with local limits; login attempts should not.

## 7
Ten slow requests a second that each take 60 seconds hold 600 connections while staying under a rate limit. A concurrency cap catches that. Shedding drops low-priority work when the service itself is struggling.

## 8
The overshoot is at most the unspent leases across gateways. For billing quotas keep a precise counter; for protection against overload, approximate is fine. Larger leases mean fewer calls to the central store and a looser limit; size them per key's traffic.
