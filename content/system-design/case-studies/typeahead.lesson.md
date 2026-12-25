---
title: "Design: search suggestions"
level: advanced
minutes: 14
summary: Suggestions have to be there before the next letter's typed. The trick is that nearly nothing is calculated any more at that moment.
outcomes:
  - Explain why suggestions are prepared in advance
  - Combine a slow, thorough part with a fast, fresh one
  - Reduce the traffic before it arises
key_points:
  - Under 100 milliseconds, including the network. So only look up and don't calculate.
  - For each beginning, the ten best are stored ready to use.
  - The list is rebuilt regularly and swapped as a whole. What's trending comes on top.
  - The largest saving is in the browser. Wait briefly, remember, don't ask again.
references:
  - {kind: article, title: The life of a typeahead query, url: "https://engineering.fb.com/2010/05/17/web/the-life-of-a-typeahead-query/", source: Meta, minutes: 12, why: "Old, but the clearest description of all the stages, from the keystroke to the result."}
  - {kind: article, title: Building Prefixy, url: "https://prefixy.github.io/", source: Prefixy, minutes: 25, why: "Four developers build such a service on Redis and explain every decision."}
  - {kind: docs, title: Top-K, url: "https://redis.io/docs/latest/develop/data-types/probabilistic/top-k/", source: Redis, minutes: 6, why: "A structure for the most frequent things in a stream, useful for what's trending."}
interview:
  - q: Why save the best suggestions at every node instead of searching the subtree?
    level: advanced
    a: Because the subtree is largest precisely where the fastest answer is needed. Under "a" there may be ten million search terms. To find the ten most popular, I'd have to look at all of them. If they're stored at the node, it's a single access, whatever the size. The price is memory and that a change affects several nodes. Both are bearable, because the data is mostly read and is rebuilt in one go.
  - q: How does a term that has been trending for ten minutes get into the suggestions?
    level: advanced
    a: The large list is only rebuilt every few hours, so I put a small second one on top. A stream of current searches is counted in short windows, and whatever has risen sharply compared with its usual level goes into a small list, renewed every minute. When asked, I merge the two. A minimum number of different people has to have searched for it, so that a single person can't push anything in, and a filter runs over it first.
---
You type "wea". Before your finger reaches the "t", it already says: *weather tomorrow*.

Between two keystrokes lie about 150 milliseconds. In this time, your letters have to travel to a server, it has to find the right ones among millions of search terms, and the answer has to come back. **If it arrives later, it's worthless**, because then "weat" is already there.

## The job

- Ten suggestions per keystroke, sorted by popularity.
- Within 100 ms, including the network. So the server gets perhaps 10.
- 5 billion searches a day, each with some six requests for suggestions. That's 30 billion, or **350,000 per second**.

The third number is frightening. We'll make it smaller in a moment. First the more important insight: with 10 milliseconds and this many requests, **nothing can be calculated**. The answer must be lying there ready.

## Everything's prepared

Imagine a cupboard with a drawer for every beginning. On the drawer "wea" is a note with the ten most popular ones. Pull, read, close.

:::slides
title: The tree with the notes
nodes:
  w: doc 0,1.5 w | walmart, weather, …
  e: doc 4,1.5 we | weather, wedding, …
  a: doc 8,0.4 wea | weather, wearables, …
  d: doc 8,3 wed | wedding, wednesday, …
  t: doc 12,0.4 weat | weather, weather today
frames:
  - title: "One node for each beginning"
    text: "From \"w\" to \"we\", from there to \"wea\" or \"wed\". This is called a trie, or prefix tree."
    links: ["w -> e", "e -> a", "e -> d", "a -> t"]
  - title: "Naively"
    text: "For \"w\", look at everything underneath and choose the ten best. That may be millions."
    links: ["w ~> e", "e ~> a", "e ~> d", "a ~> t"]
    hot: [w]
  - title: "With notes"
    text: The ten best are written at every node. One access, finished, whether three hundred or three million lie beneath.
    links: ["w -> e"]
:::

In practice you don't even need a real tree. A key-value store does the same thing: key `wea`, value the ten suggestions. This fits in memory, and nobody has to program any trees.

:::quiz
questions:
  - q: "What do you pay for the notes at every node?"
    options: ["Slower reading", "Less accurate results", "Nothing", "More memory, and more effort when something changes"]
    answer: 4
    why: "\"weather today\" is on the notes of w, we, wea, weat … If its popularity changes, all of them are affected. That's why you rebuild everything in one go, instead of changing individual ones."
:::

## Where do the notes come from?

From what people have searched for.

:::order
prompt: "How does the list come about, every few hours?"
items:
  - Collect the searches of the last few weeks
  - Count them, with recent ones counting for more
  - Remove rare, personal and offensive ones
  - Calculate the ten best for each beginning
  - Check whether the result is plausible
  - Swap the new list for the old one, in one go
why: "The swap at the end is important. Nobody ever sees a half-finished list, and if something's wrong with it, you go back to the previous one. The filter comes **before** the calculation, so that ten permitted ones are left."
:::

"Remove rare ones" sounds like saving space but is really about protection. Somebody has typed their own address and phone number into the search field. If only one person has ever searched for it, it must **never** appear as a suggestion for others.

## And what's happening now?

An earthquake, a goal, a resignation. The large list doesn't know about it yet. So put a small one on top.

:::diagram
title: Slow and thorough, quick and small
nodes:
  s: stream 0,1.5 Searches
  b: worker 4.4,0 Every few hours | everything
  t: worker 4.4,3 Every minute | what's rising
  g: db 8.4,0 Large list
  k: cache 8.4,3 Small list
  a: server 12,1.5 Suggestions
links: ["s -> b", "s ~> t", "b -> g", "t ~> k", "g -> a", "k ~> a"]
caption: "When asked, the two are merged. If the small one fails, only the latest is missing, and nobody notices."
:::

What counts here isn't what's searched for a lot. "Weather" always is. What counts is what's searched for **unusually** often, compared with its normal level.

## The cheapest request is none

Back to the 350,000 per second. Most of them needn't exist.

:::cards
title: Save it in the browser
items:
  - {front: "Mia types \"weather\" quickly, seven letters in one second.", back: "Wait 50 to 100 ms after each keystroke. If another one follows, forget the last. Seven requests become two or three."}
  - {front: "She deletes one letter.", back: "\"weathe\" was already there. The browser remembers answers, and nothing is sent."}
  - {front: "With \"wea\" only 3 suggestions came back.", back: "Then there can't be more with \"weat\". The browser filters the three itself."}
  - {front: "The answer for \"we\" arrives after the one for \"wea\".", back: "Discard it. Otherwise, the list jumps back. Give each request a number."}
:::

And short beginnings are the same for everybody. There are only a few thousand with up to three letters, and they make up a huge share of requests. These belong in the **CDN**, for a few minutes. After that, what arrives at your servers is a fraction, and that's spread over several copies.

:::sort
prompt: Where is it answered?
buckets: [Browser, CDN, Server]
items:
  - {text: "\"we\", typed by millions", into: CDN, why: "The same for everybody, and rarely different."}
  - {text: "The same beginning as five seconds ago", into: Browser, why: "It still knows."}
  - {text: "\"weather in lower sax\"", into: Server, why: "Too rare to be worth storing at the edge."}
:::

## Personal and proper

Mia has searched for "jazz bars" three times this week. For "ja", that should come before "japan". You'd be ill-advised to calculate a separate tree for each person. The **browser** knows her last searches anyway and puts them at the top. Quick, private, and free.

:::note
kind: warning
title: You're putting words into people's mouths
text: "A suggestion looks like a statement by your company. \"Is [name] …\" followed by an accusation can cause real harm, and courts have dealt with it. So filter strictly, with lists and with a model, more cautiously for names of people, and have a button for reporting. If something has to go, it must go within minutes, and not with the next rebuild. A small blocklist that's checked when answering takes care of that."
:::

:::think
prompt: |
  A shop with 400,000 products wants suggestions with pictures and prices as well. 200 requests a second. A developer suggests the large design from this lesson. What do you think?
answer: |
  That's a different size. 200 requests a second and 400,000 products fit into one ordinary search engine, or even into Postgres with a suitable index. It finds beginnings, tolerates typing errors and sorts by sales. A few milliseconds, without a tree, without streams, without nightly jobs. The big design would be a year's work for a problem that nobody has here.

  What **does** carry over are the ideas from the browser: wait briefly, remember, discard late answers. They take an hour and bring the most.

  Then something that's more important in a shop than with a search engine: prices and stock change. Don't put them in the suggestion index, or you'll be showing old prices. Fetch the ten products first, and then the current details for those ten from the cache. And sort out-of-stock products to the bottom.

  By the way, a good shop measures which searches bring *no* result. This list, looked through once a week, often achieves more than any faster technology.
:::
