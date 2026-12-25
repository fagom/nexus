---
title: Load balancing
level: beginner
minutes: 14
summary: Several servers, one entrance. How the work is distributed, why "take turns" isn't enough, and how a health check can bring everything down.
outcomes:
  - Choose a method for distributing requests
  - Explain health checks and how they go wrong
  - Tell layer 4 from layer 7
key_points:
  - Taking turns is fair by number and not by effort. "Fewest open requests" adapts by itself.
  - Pick two at random and take the less busy one. It's simple and nearly as good as knowing everything.
  - A health check should ask whether *this* server works, not whether its neighbours do.
  - The load balancer itself has to exist twice.
references:
  - {kind: article, title: Load balancing, url: "https://samwho.dev/load-balancing/", source: samwho, minutes: 20, why: "The best explanation there is: moving simulations of all the methods in this lesson."}
  - {kind: article, title: "Test driving \"power of two random choices\" load balancing", url: "https://www.haproxy.com/blog/power-of-two-load-balancing", source: HAProxy, minutes: 12, why: "Measurements of four methods under different conditions."}
  - {kind: article, title: Using load shedding to avoid overload, url: "https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/", source: Amazon Builders' Library, minutes: 25, why: "What to do when all servers are full, and how load balancers and health checks can make that worse."}
interview:
  - q: Round robin or least connections?
    level: beginner
    a: Round robin is fine if all requests cost about the same and all servers are equally strong. As soon as that's not true, some servers collect the heavy requests while others are idle. Least connections looks at how many requests are still open on each server, so a slow server automatically gets fewer. I'd take it as the default. With many load balancers that don't know about each other, I'd use two random choices, because otherwise they'd all rush to the same free server.
  - q: Your health check also tests the database. The database has a short hiccup. What happens?
    level: intermediate
    a: All the servers fail the check at the same moment, and the load balancer removes them all. A short hiccup has become a complete outage, and pages that don't need the database are gone as well. I'd let the check test only what a restart or removal of this one server could fix. The state of the database belongs in monitoring. In addition, many load balancers have a safeguard that keeps sending when too many servers seem ill, and I'd turn that on.
---
Four tills are open. The staff member at the entrance sends customers along in turn: one, two, three, four, one, two…

It sounds fair. But at till 2 someone is standing with two full trolleys and vouchers. The queue there gets longer and longer, while till 3 is empty. **Everyone got the same number of customers, and not the same amount of work.**

That staff member is a **load balancer**. How cleverly they decide makes an astonishing difference.

## Four ways of deciding

:::compare
title: Who gets the next request?
tabs:
  - label: Take turns
    text: |
      Round robin: 1, 2, 3, 4, 1, 2…

      **Good if** requests cost about the same. Needs no knowledge at all.
  - label: Fewest open
    text: |
      Whoever has the fewest unfinished requests at the moment.

      **Good as a default.** A slow server gets less by itself, because its requests stay open for longer.
  - label: Two at random
    text: |
      Pick two servers blindly and take the less busy one of the two.

      **Good with** many load balancers side by side. More on this in a moment.
  - label: By key
    text: |
      The same customer always goes to the same server.

      **Good if** the server remembers something useful. The price is uneven load.
:::

"Two at random" seems like a joke, and it's one of the prettiest results in computer science. Choosing one at random leads to some very long queues. Choosing the better of **two** makes the longest queue shorter by leaps and bounds. A third or fourth choice adds hardly anything.

Why not simply take the best of all? Imagine 50 load balancers. All of them see that server 7 is empty. All send there at the same moment. A second later it's overrun. This is called **herd behaviour**, and a pinch of chance prevents it.

:::quiz
questions:
  - q: "One of ten servers has a faulty disk and needs ten times as long. What does round robin do?"
    options: ["It goes on sending every tenth request there, and they pile up", "It notices, and sends less there", "It switches the server off", "It distributes by size"]
    answer: 1
    why: "Taking turns is blind. \"Fewest open\" would notice it by itself, because the open requests pile up there."
  - q: "What's dangerous about a server that answers with an error very quickly?"
    options: ["Nothing, errors are harmless", "It uses too much memory", "With \"fewest open\" it looks free and attracts more and more requests", "It's too slow"]
    answer: 3
    why: "A broken server is the fastest of all, because it does no work. That's why load balancers have to count errors as well, and not only open requests."
:::

## Is anybody still there?

The load balancer regularly asks each server: *"Are you all right?"* This is the **health check**. Anyone who doesn't answer several times in a row gets no more customers.

It seems trivial, and yet it's behind some of the finest outages. The question is: what does the check test?

:::slides
title: How a good intention closes the shop
nodes:
  l: lb 0,1.5 Load balancer
  a: server 5.2,0 Server 1
  b: server 5.2,3 Server 2
  d: db 10.6,1.5 Database
frames:
  - title: "The idea"
    text: "\"Healthy\" should mean that everything works. So each server also asks the database when it's checked."
    links: ["l -> a: all right?", "l -> b: all right?", "a -> d", "b -> d"]
  - title: "The database stumbles"
    text: For ten seconds it answers slowly. It happens, and would soon have passed.
    links: ["a ..> d: slow", "b ..> d: slow"]
    hot: [d]
  - title: "All report ill"
    text: Both servers are fine. But both say "no", at the same time.
    links: ["a -> l: no", "b -> l: no"]
    hot: [a, b]
  - title: "Nobody is left"
    text: The load balancer removes both. Now even the pages that need no database are gone. Ten slow seconds have become a complete outage.
    links: []
    hot: [l]
:::

The rule is: **test only what removing this one server would fix.** A full disk, yes. A shared database, no, because all the others have the same problem.

:::sort
prompt: Does this belong in a server's health check?
buckets: ["Yes", "No"]
items:
  - {text: "The process answers within a second", into: "Yes", why: "If not, this server is stuck and others aren't."}
  - {text: "Its own disk is full", into: "Yes", why: "Affects only this one. Removing it helps."}
  - {text: "The payment provider can be reached", into: "No", why: "It would fail for all of them at once. That belongs in monitoring."}
  - {text: "The shared database answers", into: "No", why: "See above. Removing servers doesn't repair a database."}
:::

## Envelope or letter?

Load balancers work at two levels, named after layers in a network model.

**Layer 4** sees only the envelope: from which address to which. It passes the connection on without looking inside. Very fast, and suitable for anything, databases included.

**Layer 7** opens the letter. It understands HTTP and can send `/pictures` to other servers than `/api`, repeat requests and end the encryption. That costs a little more work, and for websites it's nearly always what you want.

Large systems use both: at the front a few very fast ones for layer 4, and behind them many for layer 7.

:::note
kind: warning
title: One connection, many requests
text: "With HTTP/2 and gRPC, all requests run over **one** long-lived connection. A layer 4 load balancer distributes connections and not requests. So all the work of one caller ends up on the same server, and a newly added one gets nothing. If your new servers are idle, look here first."
:::

## Saying goodbye politely

For an update, a server has to go away for a moment. If you simply switch it off, all the requests it's working on break off.

:::order
prompt: What does an orderly shutdown look like?
items:
  - "The server says \"nobody else, please\", but goes on working"
  - The load balancer sends no new requests there
  - The open requests are finished, for at most, say, 30 seconds
  - The process ends
  - The new version starts and passes its check several times
  - It gradually gets customers again
why: "This is called draining. The last step matters too: a fresh server has empty caches and is easily overwhelmed if it gets its full share at once."
:::

And who guards the guard? If there's one load balancer and it fails, everything's gone. So there are at least two. In the cloud, the provider sees to that for you, and it's one of the best reasons to rent this part.

:::video
youtube_id: K0Ta65OqQkY
title: "What is LOAD BALANCING?"
channel: Gaurav Sen
minutes: 13
why: "Explains distribution by key and leads to the question of what happens when a server is added. The answer comes in the lesson on consistent hashing."
:::

:::think
prompt: |
  Your four servers are at 60% load each. One fails. Is everything all right? And what if there were only two servers at 60%?
answer: |
  With four, the total work is 4 × 60 = 240%. Three have to take it over, which makes 80% each. That's tight but it works, although waiting times rise noticeably (see the lesson on latency).

  With two, the remaining one would have to manage 120%. It can't. It becomes slow, fails its health checks, is removed, and then nobody's left. One failure has caused the second.

  The rule from this: at the peak, plan so that the load is still comfortable **with one server fewer**. With two servers that means under about 40% each, with four under about 55%. With many small servers you need less reserve than with a few large ones.
:::
