---
title: "Design: a search engine"
level: advanced
minutes: 17
summary: Billions of pages, an answer in 200 milliseconds, and the best at the top. How an index that's spread over a thousand machines is searched all at once.
outcomes:
  - Compare two ways of dividing an index
  - Sort in stages, from cheap and rough to expensive and accurate
  - Combine words and meaning in one search
key_points:
  - The index is divided by documents. Each question goes to all the parts, and each returns its best ten.
  - Sorting takes place in stages. A cheap sieve first, and an expensive model only for the last hundred.
  - Words find exactly what was typed. Embeddings find what was meant. Together they're best.
  - Whether it's good is decided by measuring with real questions and not by feeling.
references:
  - {kind: article, title: Building a web search engine from scratch in two months, url: "https://blog.wilsonl.in/search-engine/", source: Wilson Lin, minutes: 35, why: "One person, 280 million pages, 3 billion embeddings. Every stage is described, with costs."}
  - {kind: paper, title: The anatomy of a large-scale hypertextual web search engine, url: "https://research.google/pubs/the-anatomy-of-a-large-scale-hypertextual-web-search-engine/", source: Brin and Page, minutes: 45, why: "The beginning of Google, 1998. The structure is still recognisable today."}
  - {kind: article, title: "Practical BM25: the algorithm and its variables", url: "https://www.elastic.co/blog/practical-bm25-part-2-the-bm25-algorithm-and-its-variables", source: Elastic, minutes: 12, why: "The formula behind most text searches, explained term by term."}
interview:
  - q: Why divide by document and not by word?
    level: advanced
    a: Dividing by word sounds economical, because a question with two words would only have to go to two machines. But then the long lists of both words have to be sent across the network to intersect them, and a frequent word turns its machine into a hot spot. If I divide by document, each machine has a complete small index of its own, does everything locally and only sends ten hits. The price is that every question goes to all the machines, and that the slowest decides. For that there are copies and deadlines.
  - q: How do you find out whether a change to the ranking is an improvement?
    level: advanced
    a: In two stages. First offline, with a collection of real queries for which people have judged which results are good. From this comes a figure such as NDCG, which rewards good hits high up. If the change is better there, it goes to a small share of the users, and I look at whether they click further up, search again less often and come back. Clicks alone are deceptive, because people click on whatever's at the top. That's why both are needed.
---
You go into a library with ten billion books and ask: "Something about sleeping badly?" 200 milliseconds later, someone hands you ten books, **the best one on top**.

They can't have read them. They can't even have walked past the shelves. So how?

They've got an index, they've got a thousand assistants, and they've got a clever way of sorting.

## The index, reminded briefly

You know it from the lesson on search: the **inverted index**. For each word, a list of the documents in which it occurs. "sleep" → 3, 17, 88 … "badly" → 17, 42 … Both: 17.

With ten billion pages, that's many terabytes. So it has to be divided. And there are two ways of doing so.

:::compare
title: How do you cut it up?
tabs:
  - label: By word
    text: |
      Machine 1 has all the words with A, machine 2 those with B …

      Sounds clever: a question with two words only bothers two machines. **But:** then lists with millions of entries travel across the network. And the machine with "the" is on its knees.
  - label: By document
    text: |
      Machine 1 has pages 1 to 10 million, **with all their words**. Machine 2 has the next ones.

      Each question goes to everybody. But each does its share completely by itself and answers with only ten hits. **This is how nearly everyone does it.**
:::

:::slides
title: One question, a thousand assistants
nodes:
  u: user 0,1.5 Mia
  c: service 3.6,1.5 Coordinator
  a: search 8,0 Part 1
  b: search 8,1.5 Part 2
  d: search 8,3 Part 1,000
  r: reranker 12.2,1.5 Fine sorting
frames:
  - title: "Understand"
    text: "\"slep badly\" becomes \"sleep badly\". Plus related terms, such as insomnia. Language and place are noted."
    links: ["u ~> c: slep badly"]
  - title: "Ask everybody"
    text: The same question to a thousand parts, at the same time. Each searches its ten million pages.
    links: ["c ~> a", "c ~> b", "c ~> d"]
  - title: "Each gives its ten"
    text: Not everything they've found, only the best with points. 10,000 candidates come in and are sorted together.
    links: ["a ~> c: 10", "b ~> c: 10", "d ~> c: 10"]
  - title: "Fine sorting"
    text: The best hundred go through an expensive, clever model that really compares the question and the text. It wouldn't be affordable for more.
    links: ["c ~> r: 100", "r ~> c: sorted"]
  - title: "Someone's dawdling"
    text: After 50 ms, 997 have answered. No more waiting. Three thousandths of the web are missing, and nobody notices.
    links: ["c ~> u: 10 results", "d ..> c"]
    hot: [d]
:::

You know this from the lesson on the long tail: a thousand questions, and always one that's slow. So there are copies of each part, second requests and a deadline.

:::quiz
questions:
  - q: "Each of 1,000 parts returns its 10 best. Why is that enough to find the 10 best overall?"
    options: ["It isn't, it's an approximation", "Because a page that's among the 10 best overall must also be among the 10 best of its part", "Because the parts are of equal size", "Because of the fine sorting"]
    answer: 2
    why: "If ten in its own part were better, it couldn't be in the top ten overall. That's why page 500 of the results is so expensive: each part would have to return 5,000."
:::

## What's at the top?

There may be ten million pages on "sleep badly". The art isn't finding but **sorting**. And good sorting is expensive. That's why it's done like applications for a job: first a quick look at everybody, and then long conversations with a few.

:::order
prompt: The stages of sorting
items:
  - "Which pages contain the words at all? (billions → millions)"
  - "A simple points formula, such as BM25, plus the quality of the page (→ 10,000)"
  - "A small trained model with many signals (→ 100)"
  - "A large language model that reads the question and the text together (→ 10)"
why: "Each stage costs many times more per page and sees far fewer. The total stays the same. A good hit that's lost in the first stage can't be saved by any later one."
:::

**BM25** rewards rare words (a hit for "insomnia" counts for more than one for "the") and prevents someone from winning by writing "sleep" a hundred times.

In addition there's the question of whether the page itself is any good. In 1998, Google's idea was: a link is a recommendation, and a recommendation from somebody important counts for more. That's **PageRank**. Today there are hundreds of signals, and an entire industry trying to deceive them.

## Words and meaning

"My baby won't drop off" contains neither "sleep" nor "badly". Even so, that's what it's about.

:::compare
title: Two ways of finding
tabs:
  - label: Words
    text: |
      Inverted index and BM25.

      Unbeatable with names, numbers and rare terms: "error 0x80070057", "Mrs Kowalski", "§ 823".
  - label: Meaning
    text: |
      Each text becomes a point in space (an *embedding*). Similar things lie close together.

      Finds "won't drop off" for "sleep badly". But for "error 0x80070057" it finds **any** old error.
  - label: Both
    text: |
      Run both, and merge the lists. A simple method: whoever's far up in both gets the most points (*reciprocal rank fusion*).

      Called **hybrid search**, and it's the standard today.
:::

:::sort
prompt: Which part finds it better?
buckets: [Words, Meaning]
items:
  - {text: "Order number DE-2291-K", into: Words, why: "Precisely this or nothing."}
  - {text: "\"present for someone who has everything\"", into: Meaning, why: "On the best pages, not one of these words appears."}
  - {text: "A rare surname", into: Words, why: "The model has hardly ever seen it."}
  - {text: "A question in English, and the answer in Polish", into: Meaning, why: "Good embeddings put the two languages in the same place."}
:::

## Fresh and old

An index is built for reading. Adding something in the middle is laborious. So new pages first go into a **small** index in memory. When searching, both are asked. Every so often, the small one's written out and merged with the large one. You've seen it in the key-value store: append, and tidy up later.

For news it takes seconds until they can be found, and for the great mass, days. That's no problem, because nobody's waiting for it.

:::cards
title: Where people save
items:
  - {front: "The same questions again and again", back: "A few questions make up a large share. Cache the results for minutes. But around a sixth of the questions a day are new, as Google has been saying for years."}
  - {front: "Not every page is equally valuable", back: "A small index with the best pages in fast memory. Only if that doesn't bring enough does the search go to the large one."}
  - {front: "The snippets below the title", back: "Are only created for the ten hits that are displayed. Never for candidates."}
:::

:::note
kind: insight
title: And today?
text: "More and more often, a language model reads the results and writes an answer from them. Even then, this design is underneath: the model needs the right ten pages, or it will invent something fluent. So search has become **more** important. New is that the reader is patient and can ask several questions in a row, but falls for false pages. You'll find more in the track on AI system design."
:::

:::think
prompt: |
  A law firm has 2 million documents and is dissatisfied with its search: "It never finds the right one." The boss wants "an AI search". How do you proceed?
answer: |
  First understand what "the right one" means. Collect 50 real searches from the last week, with the document that was actually being looked for. That takes two days and is worth more than any technology, because from now on you can **measure**: how often is the right one among the first ten?

  Then look at where it fails. You'll often find dull reasons: scanned files without recognised text can't be found by any search. Twelve versions of the same contract push each other down. File numbers are cut up by the word splitter. Repairing those brings more than any model.

  2 million documents fit on one machine. A finished search engine with words and embeddings, plus a fine sorting of the first 50, is entirely sufficient. Lawyers often search for precise terms, paragraphs and names, so the word part must remain strong. Filters matter just as much: client, year, type of document.

  And two things that are essential here: permissions apply **within** the search, since even a title in the hit list can betray that there's a mandate. And confidentiality: check whether texts may go to an outside model, or whether it has to run in-house. Then show your boss the number before and after. If it has gone from 40 to 85%, nobody will ask whether there's enough AI in it.
:::
