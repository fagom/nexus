---
title: The Internet's phone book
level: beginner
minutes: 12
summary: DNS turns names into addresses, and hardly anything works without it. It's fast because everyone remembers the answers, and annoying for exactly the same reason.
outcomes:
  - Follow a name through the hierarchy to its answer
  - Choose the right kind of record, and a sensible TTL
  - Move a domain without anybody noticing
key_points:
  - A resolver asks from the top down, from the root to the end of the name.
  - Every answer has a TTL. For that long, nobody asks again.
  - Lower the TTL before a move, and not on the day.
  - DNS doesn't "spread". Old answers expire.
references:
  - {kind: article, title: "What happens when you update your DNS?", url: "https://jvns.ca/blog/how-updating-dns-works/", source: Julia Evans, minutes: 8, why: "Clears up the myth of spreading, with commands."}
  - {kind: code, title: Mess with DNS, url: "https://messwithdns.net/", source: Julia Evans, why: "A real domain to play with. Create records, break them, watch who asks."}
  - {kind: article, title: How DNS works, url: "https://dnsimple.com/comics/how-dns-works/", source: DNSimple, why: "A comic. The most pleasant introduction there is."}
  - {kind: video, title: "RubyConf Mini 2022: Keynote: Learning DNS", url: "https://www.youtube.com/watch?v=tsxjNsFu_2g", source: Ruby Central, minutes: 40, why: "Why DNS is hard to learn, and which tools help."}
interview:
  - q: How do you move a service to a new IP address without an interruption?
    level: intermediate
    a: A day or more before, I lower the TTL to about a minute and wait until the old one has expired. Then I change the record and let both servers run in parallel. When traffic to the old one has dried up, I switch it off, and raise the TTL again. Some clients ignore the TTL, so I leave the old one running for a few days or have it pass requests on.
  - q: Why can't a CNAME stand at the top of a domain?
    level: intermediate
    a: A CNAME says "everything about this name is over there", and so excludes all other records. At the top of the domain there must be NS and SOA records, though, and often MX. Providers solve this with ALIAS or flattening, where they look up the address themselves and deliver it as an A record.
---
You save "Mum" in your phone, and not a number with twelve digits. If the number changes, you change it in one place, and still tap "Mum".

DNS does that for the whole world. And if it fails, the servers are all still running, but nobody can find them. You've met an example already in the cloud course: one empty DNS record, and half a cloud region stood still.

## Who asks whom?

You type in `www.example.com`. Your computer doesn't know it, and asks a **resolver**, usually your provider's or `1.1.1.1`. It does the actual work:

:::slides
title: From the top down
nodes:
  c: client 0,2 Your computer
  r: search 4.4,2 Resolver
  a: dns 9.4,0 Root
  b: dns 9.4,2 .com
  d: dns 9.4,4 example.com
frames:
  - title: Ask the root
    text: "\"Where's `www.example.com`?\" The root doesn't know, but: \"Ask those responsible for .com, here are their addresses.\""
    links: ["c ~> r", "r <-> a: ask .com"]
  - title: Ask .com
    text: "They don't know either: \"example.com is looked after by this name server.\""
    links: ["c -> r", "r <-> b: ask there"]
  - title: Ask the right one
    text: "This one is **authoritative**. It has the answer in its own list: an address and a TTL of 300 seconds."
    links: ["c -> r", "r <-> d: address"]
    hot: [d]
  - title: Remember
    text: "The resolver gives you the answer, and keeps it. If someone else asks within the next 300 seconds, it answers from memory, in a few milliseconds."
    links: ["r ~> c"]
    hot: [r]
:::

In practice, the way over the root is rarely needed, because the resolver has known who looks after `.com` for ages. On my computer a first query took 53 ms, and the second one 3 ms.

## The most important records

:::cards
title: What can be in there
items:
  - {front: "A / AAAA", back: "Name to an IPv4 address, or to an IPv6 one. Several are allowed, and then clients spread themselves over them."}
  - {front: "CNAME", back: "\"This name is just another name for that one.\" Good for `shop.example.com` to your provider's address. Not possible at the top of a domain."}
  - {front: "MX", back: "Where to with emails?"}
  - {front: "TXT", back: "Free text. Proof that a domain belongs to you, and rules against forged emails (SPF, DKIM, DMARC)."}
  - {front: "NS", back: "Which name servers are responsible. They're entered at the registrar, where you bought the domain."}
  - {front: "CAA", back: "Who may issue certificates for this domain."}
:::

## The TTL is a promise

If the record says `TTL 3600`, everyone may remember the answer for an hour. Changing it doesn't call anybody back. You can only wait.

That's why the word "propagation" is misleading. DNS doesn't push anything out into the world. The new answer is there **at once**. What takes time is the old one expiring in everybody's memory.

:::compare
tabs:
  - label: Short (60 s)
    text: |
      Changes take effect quickly. In return, there are more queries, and if your name server fails, you've disappeared after a minute.

      **For:** things that switch over in an emergency.
  - label: Long (1 day)
    text: |
      Quick for the users, robust in an outage. In return, you wait a day for a correction.

      **For:** things that never change, such as NS and MX.
  - label: In between (5 min to 1 h)
    text: |
      The sensible default.
:::

:::order
prompt: You're moving a website to a new server on Saturday. What's the order?
items:
  - "On Thursday, lower the TTL from 1 day to 60 seconds"
  - "Wait until the old day has passed"
  - "Set up and test the new server, by its address"
  - "On Saturday, change the A record"
  - "Leave the old server running until nobody comes any more"
  - "Raise the TTL again"
why: If you lower the TTL only on Saturday, everyone who asked on Friday still remembers the old address for a whole day. The new TTL is only seen by those who ask anew.
:::

:::note
kind: warning
title: "\"No\" is remembered as well"
text: |
  If you ask for a name **before** you've created it, the resolver remembers "doesn't exist", sometimes for up to an hour. So create it first, then try it. If it's already happened, ask another resolver to be certain: `dig new.example.com @8.8.8.8`.
:::

## Looking for yourself

```bash
dig www.example.com +short        # just the answer
dig www.example.com               # with TTL. Run it twice, and watch it count down
dig www.example.com +trace        # the whole way from the root
dig www.example.com @1.1.1.1      # ask a particular resolver
```

If `dig` gives the right address but your browser doesn't, the old one is stuck closer to you: in the browser, in the operating system or in `/etc/hosts`. Programs remember too. Older Java settings kept addresses for ever, and long-lived connections don't ask at all.

:::sort
prompt: DNS, or something else?
buckets: [DNS, Something else]
items:
  - {text: "\"NXDOMAIN\"", into: DNS, why: "The name doesn't exist."}
  - {text: "\"Connection refused\"", into: Something else, why: "The name was found. There's nobody listening at that port."}
  - {text: "It works by IP address, but not by name", into: DNS, why: "The cleanest proof there is."}
  - {text: "\"Certificate has expired\"", into: Something else, why: "You've arrived already, and are talking about TLS."}
:::

:::quiz
questions:
  - q: "You change an A record with a TTL of 3600. When do all the well-behaved clients see the new address?"
    options: ["At once", "After an hour at the latest", "After 24 to 48 hours", "Only after a restart"]
    answer: 2
    why: Whoever asked just before remembers it for a full hour. The often-quoted 48 hours only concern changes of name servers, whose TTLs are that long.
  - q: "Which record points shop.example.com to a name at your hosting provider?"
    options: ["MX", "TXT", "CNAME", "NS"]
    answer: 3
    why: A CNAME refers to another name. If the provider changes its address, you don't have to do anything.
:::

:::read
title: "What happens when you update your DNS?"
url: https://jvns.ca/blog/how-updating-dns-works/
source: Julia Evans
minutes: 8
why: "Afterwards you'll never again wait 48 hours without knowing what for."
:::

:::think
prompt: |
  Your DNS provider is down. Your servers are running perfectly. Who can still reach your site, and what could you have done?
answer: |
  Whoever has the answer in memory still can, for as long as the TTL lasts. With 60 seconds that's a minute, and with a day it's a day. So a longer TTL would've been a real protection here. Some resolvers also give out expired answers if nobody responds ("serve stale"). What you could've done: use **two** DNS providers and enter the name servers of both. That happened to many large websites in October 2016, when a single provider, Dyn, was attacked. The servers were fine. Only the phone book was missing.
:::
