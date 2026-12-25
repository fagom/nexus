---
title: Hybrid search and reranking
level: intermediate
minutes: 13
summary: Search by words and by meaning, then let a careful reader sort the results. The upgrade that nearly always pays off.
outcomes:
  - Say what keyword search does better than vectors
  - Merge two result lists without fiddling with scores
  - Decide if a reranker is worth its milliseconds
key_points:
  - Words find names and codes. Meaning finds paraphrases. Use both.
  - Merge by rank and not by score, because the scores can't be compared.
  - A reranker reads question and passage together. It's slower and much more precise.
  - Fetch many, rerank, and keep few.
references:
  - {kind: docs, title: "What is hybrid search?", url: "https://www.elastic.co/what-is/hybrid-search", source: Elastic, minutes: 10, why: "A clear overview, including how the two result lists are merged."}
  - {kind: docs, title: Cross-encoders, url: "https://www.sbert.net/examples/cross_encoder/applications/README.html", source: Sentence Transformers, minutes: 8, why: "Shows in one picture why a reranker is more precise, and why you can't use it for everything."}
  - {kind: video, title: "The unreasonable effectiveness of BM25 for agentic search", url: "https://www.youtube.com/watch?v=fZH97QHHYjY", source: AI Engineer, minutes: 18, why: "A search veteran on why the old method is having a comeback in 2026."}
interview:
  - q: Why not simply add the BM25 score and the vector similarity?
    level: intermediate
    a: They live on different scales. A BM25 score can be 3 or 40, depending on the query and the collection, and a similarity lies in a narrow band such as 0.7 to 0.9. In a simple sum, one of them wins every time. Reciprocal rank fusion only uses the positions, so it needs no calibration. If I have labelled data, I can learn better weights later.
  - q: Your latency budget for search is 200 milliseconds. Is there room for a reranker?
    level: advanced
    a: Often yes. The two searches run in parallel and take perhaps 20 to 50 milliseconds, and a small reranker on a GPU can score 50 short passages in less than a hundred. If it is too slow, I rerank fewer candidates, shorten the passages or use a smaller model. I'd first measure how much it improves my own questions. If the right passage is nearly always among the top five already, it isn't worth it.
deeper: [rag/hybrid-search, rag/reranking]
---
A customer writes: *"Error E-47 on my display."*

The vector search returns five passages about displays, error messages and batteries. All very sensible, and none about E-47. A simple search for the text "E-47", with technology from the 1990s, finds the right page at once.

The next customer writes: *"The thing goes dark when it's cold."* Now the word search finds nothing useful, and the vector search is brilliant.

Neither is better. They **fail in different places**, and that's why they're so good together.

## Two kinds of search

:::compare
title: Words and meaning
tabs:
  - label: Keyword search
    text: |
      Looks for the words themselves. The standard method is called **BM25**. Rare words count for more than frequent ones, and long texts get no advantage.

      **Strong with** names, codes, numbers, technical terms, exact quotes.

      **Weak with** synonyms, typos, paraphrases.
  - label: Vector search
    text: |
      Looks for a similar meaning.

      **Strong with** questions in people's own words, synonyms, other languages.

      **Weak with** anything that has no "meaning": part numbers, names, abbreviations used only in your company.
:::

**Hybrid search** runs both at the same time and merges the lists.

## Merge by position

How do you merge them? The scores can't be compared. One says 27.3, the other 0.81. But the **positions** can. Whatever is near the top of *both* lists is probably good.

That's what *reciprocal rank fusion* does. Each passage gets points for its place: first place `1/61`, second `1/62`, and so on. (The 60 is a customary number that softens the difference between the top places.) Add up the points from both lists and sort.

:::slides
title: Two lists become one
nodes:
  q: user 0,2 “E-47 display dark”
  k: search 4.4,0 Keywords
  v: vectordb 4.4,4 Vectors
  f: service 8.8,2 Merge
  r: reranker 12.4,2 Reranker
  m: llm 16,2 Model
frames:
  - title: Both searches start together
    text: So the total time is that of the slower one, and not the sum.
    links: ["q ~> k: same question", "q ~> v: same question"]
  - title: Each returns its own list
    text: "Keywords: *Error codes*, Battery, Warranty. Vectors: Display in the cold, *Error codes*, Battery."
    links: ["k ~> f: 50 hits", "v ~> f: 50 hits"]
  - title: Merge by position
    text: "*Error codes* is first and second, so it gets the most points together. A page that only one of them found stays in the race, further down."
    links: ["f -> r: best 50"]
    hot: [f]
  - title: A careful reader sorts them
    text: The reranker reads each of the fifty together with the question, and gives it a real grade.
    links: ["f ~> r: 50 passages"]
  - title: Only the best go on
    text: The model gets five to ten passages. The good ones are at the top.
    links: ["r ~> m: best 8"]
:::

:::quiz
questions:
  - q: "A passage is first in the keyword list and isn't in the vector list. What happens to it with rank fusion?"
    options: ["It is removed", "It is always first", "It causes an error", "It keeps the points from one list and usually lands in the upper part"]
    answer: 4
    why: "That's how exact hits such as part numbers survive, even though the vector search has never heard of them."
  - q: "Why don't you rerank all 200,000 passages?"
    options: ["Rerankers accept only 10 passages", "The result would be worse", "It would be far too slow, as each one must be read together with the question", "It's forbidden by the licence"]
    answer: 3
    why: "The first search uses vectors that were calculated in advance. A reranker can't prepare anything, since it needs the question."
:::

## The careful reader

The first search is quick because the passages were turned into numbers **in advance**, before anyone knew the question. That's also its weakness. It compares two summaries.

A **reranker** is a small model that reads the question *and* the passage **together** and grades how well the one answers the other. It notices that "helmets are excluded" matters for "can I return my helmet?", even though the passage says little about returning.

It takes a few milliseconds for each passage. Too slow for everything, but just right for the best fifty. So this pattern has established itself everywhere:

> **fetch many, quickly → sort them carefully → send few**

:::bars
title: Failed searches in one published test
unit: "% failed"
caption: "How often the right passage was missing from the top 20. Anthropic, 2024, average over several collections. Your numbers will differ, and the order probably won't."
items:
  - {label: "Vectors only", value: 5.7}
  - {label: "With context in front", value: 3.7}
  - {label: "And keywords", value: 2.9}
  - {label: "And reranking", value: 1.9}
:::

Each step removed a part of the failures. None of them alone did it all.

## Which steps do you need?

Not every project needs the full chain. Go step by step and measure:

:::order
prompt: In which order would you build a search?
items:
  - A set of real questions with the right passage for each
  - The simplest search that you can have running today
  - The second kind of search, merged by position
  - A reranker over the best fifty
  - Fine-tuning for your field, if it's still not enough
why: "The questions come first, because without them you can't tell whether a step helped. Fine-tuning comes last, as it's the most work."
:::

The keyword half is often the easiest win. Most databases have it built in. It costs little and catches all those questions with names and codes in them that frustrate your most expert users.

:::video
youtube_id: fZH97QHHYjY
title: "The unreasonable effectiveness of BM25 for agentic search"
channel: AI Engineer
minutes: 18
why: "Jo Kristian Bergum explains why keyword search and agents fit together so well. That's the subject of the next lesson."
:::

:::sort
prompt: Which part of the chain helps with this complaint?
buckets: [Keywords, Reranker, Neither]
items:
  - {text: "“It never finds our article numbers.”", into: Keywords, why: "Exact text needs exact search."}
  - {text: "“The right page is always there, but in place 14.”", into: Reranker, why: "It was found and ranked badly. That's exactly its job."}
  - {text: "“It quotes last year's price list.”", into: Neither, why: "Both versions fit equally well. You need a date and a filter."}
  - {text: "“The table in the PDF is gibberish.”", into: Neither, why: "That broke much earlier, when the file was read."}
:::

:::note
kind: tip
title: The question can be improved too
text: "“And what about the other one?” is a poor search query. In a conversation, let a small model first turn the last message into a complete question: “Can the Trail 300 helmet be returned after use?” This one step often improves a chat more than any reranker."
:::

:::think
prompt: |
  You add a reranker. In your test the right passage is now in the top five for 94% of the questions, up from 85%. But the answers have hardly improved. How is that possible?
answer: |
  Look at how many passages you send to the model. If it was twenty before and it's still twenty, then the right one was already there in most cases, only further down. The reranker changed the order, and the model coped with the old order as well. So the gain has to be collected: now you can send five and not twenty, which is cheaper, quicker and less distracting. It's also possible that the mistakes have another cause, such as unclear instructions or passages that contradict each other. Read twenty wrong answers. A better search only helps against mistakes that come from searching.
:::
