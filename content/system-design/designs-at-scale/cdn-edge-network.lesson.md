---
title: "Design: a CDN and edge network"
level: staff
minutes: 30
summary: "Three hundred cities, a hundred million requests a second, and a customer who wants the wrong price gone from all of them immediately. And why the greatest danger for such a network isn't an attack but your own configuration."
outcomes:
  - Calculate what a single percentage point of hit rate is worth
  - Bring users to the nearest location without asking them
  - Delete content worldwide in a fraction of a second
  - Distribute configuration so that a mistake doesn't reach everyone at once
key_points:
  - Count the misses and not the hits. From 98 to 99 percent halves the load behind it.
  - Many small caches know little. A shared level behind them knows a lot.
  - When a thousand people want the same missing thing, one should go and fetch it.
  - Content may be out of date for a moment. Configuration mustn't be wrong for a moment.
  - Whatever reaches every machine within seconds can also break every machine within seconds.
references:
  - {kind: article, title: "Cloudflare outage on November 18, 2025", url: "https://blog.cloudflare.com/18-november-2025-outage/", source: Cloudflare, minutes: 15, why: "The bad day of this lesson, with the actual lines of code. An example of honest reporting."}
  - {kind: article, title: "Cloudflare outage on December 5, 2025", url: "https://blog.cloudflare.com/5-december-2025-outage/", source: Cloudflare, minutes: 8, why: "Two and a half weeks later, again through a change that reached everyone within seconds."}
  - {kind: article, title: "Instant Purge: invalidating cached content in under 150ms", url: "https://blog.cloudflare.com/instant-purge/", source: Cloudflare, minutes: 18, why: "Why deleting is harder than storing, and how the system was rebuilt several times for it."}
  - {kind: article, title: Summary of June 8 outage, url: "https://www.fastly.com/blog/summary-of-june-8-outage", source: Fastly, minutes: 4, why: "One customer changes a valid setting, and 85 percent of the network returns errors."}
  - {kind: video, title: "Cloudflare in the Context of CDN Services", url: "https://www.youtube.com/watch?v=ULB7GQk3R8k", source: The Networking Channel, minutes: 57, why: "Architecture and operation of such a network, for those who want to know more about the network side."}
interview:
  - q: How does a user get to the nearest location?
    level: advanced
    a: Usually with anycast. All locations announce the same IP address, and the internet's routing takes each user to one that's near in network terms. If a location fails, it stops announcing, and the traffic moves on by itself within seconds, without DNS caches getting in the way. The drawback is that I don't have fine control over who goes where, and near in the network isn't always near on the map. If I need that control, for example for large downloads, I use DNS answers or a redirect to a specific location, based on measurements from real browsers.
  - q: The hit rate is 95 percent. Is it worth getting it to 97?
    level: staff
    a: I look at the misses. From 5 to 3 percent means 40 percent less load on the customers' servers and on our lines to them, and that's a lot. The cheapest way is usually a second level, so that a miss in one city first asks a larger regional cache. Then I check why things aren't cached, often because of cookies or parameters in the address that don't matter for the content. I'd also look at bytes and requests separately, since a few large files can dominate the one and many small ones the other.
  - q: How do you roll out a rule against an attack within seconds, without endangering the network?
    level: staff
    a: I separate the two. The engine that executes rules changes slowly and in stages. The rules themselves are data and may be quick, but every one is checked before it's distributed, by running it through the real engine, with limits on size and running time. A few locations get it first, even if only for thirty seconds, with an automatic stop if errors rise. And each machine keeps the last good version. If it can't read a new one, it carries on with the old one and reports that, instead of crashing.
---
A shop in Oslo sells jackets. Somebody's typed in the price incorrectly: 19 kroner instead of 1,900. After two minutes, the mistake's been corrected in the database.

But the page with the wrong price is on computers in **three hundred cities**. And in each of them, people are ordering jackets.

A CDN is a simple idea: keep copies near the people. The first half of this lesson is about how you do that. The second is about how you **get rid of** the copies, and how you prevent a single incorrect line from switching off a fifth of the internet.

Ten minutes on your own: which task is harder, delivering a file 100 million times a second, or deleting it everywhere?

## 1. What are we building?

- **300 locations** worldwide, between 20 and 2,000 servers each
- **100 million requests a second** at peak, 50 KB on average
- Millions of customers with their own domains, certificates and rules
- Under **50 ms** for the majority of people online
- "Delete this" has to take effect **worldwide in under a second**
- Protection against attacks, as it's the same machines anyway

We leave out running programs at the edge and live video. The second one gets its own lesson.

## 2. The calculation

100 million × 50 KB = 5 TB a second, which is **40 terabits**. Spread over 300 locations, that's 130 gigabits on average, and a multiple of that in large cities.

Now the most important number. The hit rate sounds like a school mark, and 95 percent like a good one. Look at the **misses** instead, as they're what arrives at the customers' servers:

:::bars
title: Requests that get through to the customer
unit: " million/s"
caption: "With 100 million requests a second. Every step halves the load behind it, or does more."
items:
  - {label: "90 % hits", value: 10}
  - {label: "95 % hits", value: 5}
  - {label: "98 % hits", value: 2}
  - {label: "99 % hits", value: 1}
:::

From 98 to 99 sounds like one percent. For the customer, it's **half the servers**.

And why isn't it 100? Because the internet has a very long tail. A few files are requested by everyone. But millions of files are only requested once a week in each city, and then they've long since been thrown out.

:::note
kind: insight
title: 300 small memories forget a lot
text: |
  A photo that's viewed 300 times a day worldwide comes up **once** in each city. For every location it's always new. If the locations share a larger memory, it's been viewed 299 times there already. That's the reason for the second level.
:::

## 3. The simple design

:::slides
title: The path of a request
nodes:
  u: crowd 0,1.6 Oslo
  e: server 4.6,1.6 Location Oslo
  r: cache 9.4,1.6 Region | Frankfurt
  o: server 14.4,1.6 Customer's server
  x: server 4.6,4.6 Location Bergen
frames:
  - title: To the nearest location
    text: "All 300 locations have the same IP address. The routing of the internet brings the request to the nearest one. This is called anycast."
    links: ["u ~> e"]
    hot: [e]
  - title: There? Then done
    text: "Encryption ends here, 5 ms away and not 80. That alone makes a page noticeably faster, even if nothing's cached."
    links: ["e ~> u: hit"]
    hot: [e]
  - title: Not there? Ask the region
    text: "Frankfurt collects the misses from 40 cities. What Bergen fetched yesterday is there for Oslo too."
    links: ["e ~> r", "x ~> r"]
    hot: [r]
  - title: Only the region asks the customer
    text: "The customer's server sees one request instead of 40. And the connection to it is already open and warm."
    links: ["r ~> o"]
    hot: [o]
  - title: Oslo fails
    text: "The location stops announcing the address. Within seconds, the internet takes a different path. Nobody has to change anything."
    links: ["u ~> x"]
    hot: [x]
:::

Within a location, there are hundreds of servers. Which of them has the file? A calculation over the address decides (*consistent hashing*), so that each file is only stored once per location. Exception: the few very popular ones, which are on **every** server. Otherwise the one that happens to have the video of the day goes up in flames.

## 4. Deep dive 1: the moment when it's missing

20:00. The new trailer comes out. A million people click within the same second, and it's **not in any cache**.

Naively, a million requests now go to the customer. Their server dies, answers with errors, and nothing gets into the cache. So the next million go there too.

:::order
prompt: Which protection takes effect one after the other?
items:
  - One server per location fetches the file, and the others in the same location wait for it
  - The region also only sends one request onwards for all its locations
  - The waiting get the first bytes while the rest is still arriving
  - If the customer's server doesn't answer, an older copy is delivered
  - If there isn't one either, a short error that's itself cached for a second
why: "The last one sounds strange. But without it, each error immediately triggers the next request, and the server never gets up again."
:::

The third is subtle. If you wait until the 2 GB file has completely arrived, you've made everybody wait. If you pass it on as it's arriving, the slowest one mustn't hold up the others.

And the fourth is the kindest thing a CDN can do. **Out of date is better than down.** A news page from five minutes ago helps. An error page doesn't. Ask your customers for how long that's allowed. For a price, it may be never.

:::quiz
questions:
  - q: "The hit rate rises from 96 to 98 percent. What happens at the customer's server?"
    options: ["2 percent less load", "Nothing noticeable", "The load doubles", "Half the load"]
    answer: 4
    why: "The misses drop from 4 to 2 percent, and only they arrive there."
  - q: "Why cache an error message for one second?"
    options: ["So that a server that's down isn't hit by each individual request", "To save storage", "Because errors rarely change", "So that users see it for longer"]
    answer: 1
    why: "One request a second per location is bearable. A million aren't. As soon as the server's back, the correct answer comes at the latest one second later."
:::

## 5. Deep dive 2: delete it, everywhere, now

Back to the jacket for 19 kroner. How does "delete" reach 300 cities?

**By address** is simple. But what does the customer really want? *"Everything to do with this product"*: the page, the list, the search, the start page in 14 languages. So the files get **labels** when stored (`product-8812`), and the customer deletes the label.

:::compare
title: How do you delete by label?
tabs:
  - label: Search and remove
    text: |
      Each server looks for all the files with this label, and throws them away.

      Correct, but slow, if there are ten million files on the disk. During this time, wrong ones are still being delivered.
  - label: Mark as invalid
    text: |
      Each server only notes: *"`product-8812` is invalid if older than 14:02:07."* With each delivery, it checks against this list.

      Takes effect at once. But the list gets longer and longer, and it's in the path of **every** request.
  - label: Both
    text: |
      Note first, takes effect at once. Then tidy up in the background. When everything's been removed, the note can go.

      That's what's done in practice. Cloudflare reports typically under **150 ms** worldwide.
:::

And how does the note get to all 300? Through a central office, everything first travels to one place and then out again. It's faster if the location at which the request arrives tells the others **directly**. But then you have to deal with a location that isn't reachable right now. It has to catch up on what it's missed before it may deliver again.

Here's the question that shows depth: **what if a deletion overtakes a file?** At 14:02:07, the note comes. At 14:02:08, an answer arrives that the customer's server had already sent at 14:02:06, with the old price. It'd be stored as *new*. So what counts is when the request to the customer **was started**, and not when the answer arrived.

## 6. Deep dive 3: three hundred cities, one truth

There are two kinds of data in this network, and they need opposite treatment:

:::sort
prompt: Content or configuration?
buckets: [May be out of date briefly, Has to be right everywhere]
items:
  - {text: "A product photo", into: May be out of date briefly, why: "A few seconds more or less don't hurt."}
  - {text: "“Block this IP address”", into: Has to be right everywhere, why: "If one location doesn't know about it, the attack comes in there."}
  - {text: "The certificate of a domain", into: Has to be right everywhere, why: "Without the right one, no connection's possible at all."}
  - {text: "The front page of a newspaper", into: May be out of date briefly, why: "Better a minute old than an error."}
  - {text: "To which server a domain leads", into: Has to be right everywhere, why: "Otherwise requests go to a server that no longer belongs to the customer."}
:::

Configuration is small, is needed for every request, and has to be on **every server** locally. Nobody may ask a central database while a request's waiting. So everything's copied everywhere, and changes flow after it in a fixed order.

That works superbly. At Cloudflare, a change is on every machine worldwide in less than a second. And exactly there lies the danger.

## 7. The bad day

18 November 2025, 11:20 UTC. Large parts of the internet show an error page. Behind it is Cloudflare.

At first the team thinks it's an attack. What makes it so confusing: the network **recovers, and fails again**, every few minutes.

The cause was a file. It contains the features by which bots are recognised, and is generated anew **every five minutes** by a database query, and sent to all machines. Shortly before, somebody had changed permissions in this database, step by step, one part after another. In the parts with the change, the query suddenly returned rows twice.

The file normally had around 60 features. Now there were more than 200. And in the program that reads them there was a fixed limit of 200, because memory is reserved for that number in advance. What did it do with the 201st? **It crashed.** On each machine that got the file.

Depending on which part of the database happened to answer, a good or a bad file came every five minutes. Hence the coming and going. By 14:30, most of it was working again.

Two and a half weeks later, on 5 December, it happened again, for 25 minutes and 28 percent of the traffic. Another change that reached all machines within seconds.

:::think
prompt: |
  The limit of 200 was sensible. The file came from their own system, not from strangers. The change to the permissions was harmless and introduced gradually. At which points could the chain have been broken? Find at least four.
answer: |
  1. **When reading.** A program that's faced with an invalid file mustn't crash. It keeps the last good one, reports an error and carries on. Bots would've been recognised with data that were five minutes old. Nobody would have noticed.
  2. **When generating.** Check before sending: number of rows, size, comparison with the previous version. A file that doubles overnight isn't normal, wherever it comes from.
  3. **When distributing.** First to one location, wait for a minute, look at the error rate, then on to the next. "It's only data, and not code" is precisely the fallacy. **Data that can stop a program are code.**
  4. **When failing.** Recognising bots is an additional function. If it fails, the traffic should go through without this assessment, instead of not at all. For each building block, ask: open or closed when it's broken?
  5. **In the query.** It relied on being able to see only one database, and didn't say so explicitly.
  6. **In the diagnosis.** What had been changed in the last half hour, *anywhere*? A single list of all changes to all systems is worth its weight in gold on such days.

  And the second outage teaches the most uncomfortable part. After the first, it was known that the quick distribution was dangerous. Rebuilding takes months, and in the meantime work goes on. So after an incident, there has to be an **immediate measure** too: until the rebuild's finished, nothing goes through this channel without a second person and a pause.
:::

## 8. When somebody attacks

A CDN has an advantage over attackers: it's **large, and everywhere**. An attack from a million devices worldwide spreads itself over 300 locations because of anycast. Each gets a small part.

What matters is recognising it **as early and cheaply as possible**. Throwing away a packet in the network card costs almost nothing. The same request after decryption, checking the rules and looking in the cache costs a thousand times that. So detection happens on samples in the background, and what comes out is a simple rule for the very front.

And the most dangerous attack doesn't look like one: requests for `/search?q=random`, each different, none in the cache. They go right through to the customer. A limit per customer server helps here, whoever they come from.

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Every page is personalised.\"", back: "Hardly ever the whole page. The frame is the same for everybody, and only the name and basket are different. So cache the frame, and fetch the personal part separately. And be extremely careful with the key: if a page with a name is stored under a general address, the next person sees it. When in doubt, don't cache."}
  - {front: "\"One customer wants to be in the EU only.\"", back: "Then anycast isn't enough, as it takes the nearest route and not the permitted one. Encryption may only end in EU locations, and the others pass the encrypted packets on. This is slower for visitors from Asia, and the customer should know that beforehand."}
  - {front: "\"A single object is 100 GB in size.\"", back: "Divide it into blocks of a few megabytes, each with its own place in the cache. If somebody only wants the middle, you only fetch the middle. And one block that's missing doesn't mean loading 100 GB."}
  - {front: "\"The customer's server is overloaded, though everything's cached.\"", back: "Look at what isn't. Often it's expiry: all files were stored at the same time, and expire at the same time. So add a random spread to the lifetime, and renew popular ones shortly **before** they expire, while the old copy's still being delivered."}
  - {front: "\"A customer wants two CDNs, in case one fails.\"", back: "Sensible, after the outages above. Shopify was served by two in 2026. But then each sees only half of the traffic, and both have worse hit rates. Deleting has to work with both, and rules exist twice. And it only helps if you regularly shift real traffic. An untested second one is a hope."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you distribute configuration to 300 locations?\""
tabs:
  - label: Senior
    text: |
      "A central database, and every location has a copy that's updated through a queue."

      The right basic form.
  - label: Staff
    text: |
      "Copies everywhere, with a version number, so that I can see who's behind. Everything's checked before distribution with the same code that'll read it later. First 1 percent of the machines, then more, with an automatic stop. And whoever can't read a version stays with the last one."

      Thinks of the bad file, and not just of the good one.
  - label: Principal
    text: |
      "I'd ask which changes **really** have to be everywhere within seconds. With us it was two kinds: blocking an attack, and an emergency stop. Everything else can take ten minutes. So there are two channels. The quick one can only do very little, with a fixed form. The slow one can do everything. for years, everyone used the quick one, because it was there. That was the actual risk."

      Limits the power of the dangerous tool, instead of just asking for caution.
:::

:::quiz
questions:
  - q: "A machine receives a configuration file that it can't read. What should it do?"
    options: ["Restart until it works", "Carry on with an empty configuration", "Carry on with the last good version and report it", "Delete all the content"]
    answer: 3
    why: "Slightly out of date is almost always better than down. But somebody has to hear about it, otherwise it'll still be running with the old one in a month."
  - q: "What's the advantage of a second cache level behind the locations?"
    options: ["It's nearer to the user", "Rarely requested files are remembered across many cities", "It encrypts better", "It makes deletion unnecessary"]
    answer: 2
    why: "What only comes up once a day in a single city comes up often enough across 40 cities together to stay there."
  - q: "An answer from the customer's server arrives one second after a deletion. When may it be cached?"
    options: ["Always, since it's new", "Never again", "After one minute", "Only if the request to the server was started after the deletion"]
    answer: 4
    why: "Otherwise a page with the old price that was on its way gets stored as fresh."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I count misses instead of hits?
- What happens if a million people want something that isn't there?
- How long does deletion take, and what if a file overtakes it?
- How does a wrong configuration get stopped before it's everywhere?
- What does the network do if the bot detection fails?
- Which changes really have to be quick?

:::video
youtube_id: ULB7GQk3R8k
title: "Cloudflare in the Context of CDN Services: Architecture, operations, and their impact on research"
channel: The Networking Channel
minutes: 57
why: "More about the network side: anycast, locations, and what operating it means."
:::
