---
title: Searching for what was written ten seconds ago
level: staff
minutes: 13
summary: An ordinary search index may be a day old. When the earth shakes, people search for posts from this very minute. How to build an index that can be written and read at the same time.
outcomes:
  - Explain why an index in slices of time makes everything simpler
  - Find the newest first, without looking at everything
  - Absorb a surge of the same question
key_points:
  - New things go into a small open part, and everything older is closed and never changes again.
  - If the numbers increase with time, the newest are always at the end. That's where you begin.
  - Like counts don't belong in the index, or it would have to be rewritten all the time.
  - A result that's one second old is as good as new, and it saves nearly everything in a rush.
references:
  - {kind: article, title: Building a web search engine from scratch in two months, url: "https://blog.wilsonl.in/search-engine/", source: Wilson Lin, minutes: 35, why: "For contrast, a large index without the pressure of time. You see which decisions turn out differently."}
  - {kind: docs, title: Lucene, url: "https://lucene.apache.org/core/", source: Apache, minutes: 10, why: "The library behind Elasticsearch and OpenSearch, with exactly these closed segments."}
  - {kind: docs, title: Near real-time search, url: "https://www.elastic.co/docs/manage-data/data-store/near-real-time-search", source: Elastic, minutes: 6, why: "Why a new document in Elasticsearch can only be found after about a second."}
interview:
  - q: Why divide by document instead of by word?
    level: staff
    a: When something happens, everybody writes and searches for the same word. If the index were divided by word, one machine would have to bear the entire surge, both writing and reading. Divided by document, new posts are spread evenly, and each machine has a small part of the hits. The price is that every question goes to all parts, which I bear with several copies, a deadline and a cache for one second.
  - q: A post is deleted. When does it disappear from the search?
    level: staff
    a: For the user at once, in the index later. Closed parts are never changed, so I only note the number on a list of deleted ones. It's checked when results are put together, and in addition the display fetches the current post anyway, and then it's missing. The entry physically disappears when the parts are merged. For legally required deletions, I have to make sure that this happens within the deadline.
---
9:41. The windows are rattling. What do you do? You type "earthquake".

And you don't want the encyclopaedia article. You want to know whether anybody else **has just felt it too**. A post from 9:41:20 is gold, and one from yesterday is worthless.

A normal index is rebuilt every few hours. Here, "a few hours" is an insult.

## The conflict

An index wants to be tidy: sorted lists, tightly compressed. Every insertion messes things up. But 6,000 posts come in **every second**.

The solution is a filing trick that you've already seen several times:

:::slides
title: One open drawer, many closed ones
nodes:
  n: stream 0,1.5 New posts
  o: cache 4.6,1.5 Open part | last hour
  a: db 9.2,0 14–15 h | closed
  b: db 9.2,1.5 13–14 h | closed
  c: db 9.2,3 older …
  q: user 13.4,1.5 Search
frames:
  - title: "Writing"
    text: New posts go only into the open part. It's in memory, small, and not particularly tightly packed. After a few seconds they can be found.
    links: ["n ~> o"]
  - title: "Closing"
    text: After an hour, the drawer is closed, tightly compressed and **never changed again**. A new, empty one is opened.
    links: ["o ~> a: finished"]
  - title: "Searching from the front"
    text: The search begins with the open one. If there are already 20 good hits there, it stops. It never even touches the older ones.
    links: ["q ~> o: earthquake"]
  - title: "Only if necessary, further back"
    text: With a rare word it goes on, drawer by drawer, into the past.
    links: ["q ~> o", "q ~> a", "q ~> b"]
:::

What never changes can be copied and cached at will, and read by many at the same time without locks. The entire difficulty is concentrated in **one** small drawer.

## From behind

In the index, there's a list of post numbers for each word. If these numbers increase with time (you know them from the lesson on IDs), the list is automatically sorted by time. New ones are appended at the end.

And because people want the newest, you **read from the end**. For "earthquake AND Tokyo", you go backwards through both lists at the same time, until you have 20 common ones. With two million hits, you look at perhaps a few hundred.

:::quiz
questions:
  - q: "Why is a completely random post number bad here?"
    options: ["It's too long", "It isn't unique", "Random numbers are slow", "The lists would no longer be sorted by time. You'd have to look at all the hits to find the newest"]
    answer: 4
    why: "The number does two jobs at once here. It says which post it is, and it says when it was. That saves a separate sort."
:::

One thread writes, many read. For this to work without locks: write the new post first, and **then** move the marker "valid up to here". Whoever's reading only ever looks as far as the marker, and never sees half a post.

## What doesn't belong in the index

A post on the earthquake gets 40,000 likes in ten minutes. If the number were in the index, it would have to be changed 40,000 times.

:::sort
prompt: In the index, or separately?
buckets: [In the index, Separately]
items:
  - {text: "The words of the post", into: In the index, why: "They hardly ever change. That's what it's there for."}
  - {text: "The number of likes", into: Separately, why: "Changes constantly. It's a small table in memory, looked up when sorting."}
  - {text: "Language and time", into: In the index, why: "Fixed when it's posted, and useful for filtering."}
  - {text: "\"Has been deleted\"", into: Separately, why: "A short list that's checked at the end."}
:::

## What's at the top?

By time only? Then there are 500 posts saying "Did you feel that??". By popularity only? Then there's yesterday's on top.

A mixture: how well does it fit, how fresh is it, how do people react *at the moment*, how trustworthy is the source? The freshness matters more the more is happening. For "earthquake" at 9:41, minutes count, and for "pancake recipe", years don't matter.

How do you recognise the difference? By the word itself: if it's suddenly being written fifty times more often than usual, something's going on.

:::compare
title: The surge
tabs:
  - label: The problem
    text: |
      In the same minute, two million people search for "earthquake". Each question goes to all the parts of the index.
  - label: The solution
    text: |
      Remember the result **for one second**. Two million questions a minute become 60.

      Nobody notices that the result is 0.8 seconds old. It's the shortest and most effective cache in the entire course.
  - label: Plus
    text: |
      If the entry has just expired, only **one** computes, and the others get the old one for a moment longer. Otherwise, a thousand would start at the same time each second.
:::

:::cards
title: The bad day
items:
  - {front: "The machine with the open part crashes.", back: "Everything in it is gone from memory. But the posts are also in a log. A new one reads the last hour again. Until then, a copy answers."}
  - {front: "Indexing can't keep up.", back: "Better to be 30 seconds behind than to lose things. Show it on the dashboard: \"age of the newest post that can be found\"."}
  - {front: "Bots post 100,000 posts with the popular word.", back: "Per author, only one or two hits. New accounts count for less. And look at different people, not at the number of posts."}
  - {front: "Someone has posted false things that spread quickly.", back: "Search is where frightened people look. For disasters, put official sources at the top."}
:::

:::note
kind: tip
title: What a small company takes from this
text: "Elasticsearch, OpenSearch or Postgres can already do \"findable after one second\". What you can adopt straight away are three habits: divide the data into periods of time, keep counters out of the index, and cache the most popular question for one second."
:::

:::think
prompt: |
  Your company's support team searches in 50 million log lines a day. Most of the searches concern the last hour, but the index is one large piece for 90 days, and it's slow and expensive. What do you change?
answer: |
  The way people search is the blueprint: nearly always recent, hardly ever old. The index should have the same shape.

  So one index per day, or even per hour. A search for "the last hour" then touches one small part instead of 90 days. The interface sets a period of time by default, "the last hour", since most people never change it, and so nobody accidentally searches everything.

  Then in stages. Today and yesterday on fast disks with several copies. Up to 14 days on slower ones, compressed. After that in object storage, only opened when needed. A search there may take 30 seconds, if it says so honestly. Deleting after 90 days is no longer a laborious operation: you throw away the oldest day.

  And finally ask what's being written at all. 50 million lines a day, half of which are probably "request received" and "request finished". Combine these into one structured line. Then the search not only gets faster, but the results get better too, because everything belonging to one request is in one place.
:::
