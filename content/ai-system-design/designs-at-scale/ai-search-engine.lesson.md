---
title: "Design: an AI search engine with sources"
level: staff
minutes: 32
summary: A question comes in, a written answer with sources goes out, in about a second. The model is the smaller part of it. What's hard is finding eight good passages among a hundred billion pages, and being honest when there aren't any.
outcomes:
  - Calculate the index, the crawler and the model for a search engine, and see which one hurts
  - Get from a hundred billion pages to eight passages in under half a second
  - Check that a source really supports the sentence it's attached to
  - Design for questions to which the web has no good answer
key_points:
  - The answer can only be as good as the passages. Most errors happen before the model sees anything.
  - Fresh and complete are two different indexes. Don't try to do both in one.
  - The prompt cache hardly helps here, since every question brings new text. So every passage has to earn its place.
  - A link behind a sentence proves nothing. Check whether the passage supports the sentence.
  - If only one bad page talks about a subject, the right answer is "I couldn't find anything reliable".
references:
  - {kind: article, title: Architecting and evaluating an AI-first Search API, url: "https://www.perplexity.ai/hub/blog/architecting-and-evaluating-an-ai-first-search-api", source: Perplexity, minutes: 29, why: "How a company that does precisely this built its index and its ranking."}
  - {kind: article, title: Perplexity rebuilds Search API around a 100B-document live index, url: "https://www.unite.ai/perplexity-rebuilds-search-api-around-a-100b-document-live-index/", source: Unite.AI, why: "Report of December 2026 with the figures for crawling, recall and latency that this lesson uses."}
  - {kind: article, title: "AI Overviews: About last week", url: "https://blog.google/products/search/ai-overviews-update-may-2024/", source: Google, why: "The bad day in this lesson, explained by Google itself."}
  - {kind: article, title: "AI search has a citation problem", url: "https://www.cjr.org/tow_center/we-compared-eight-ai-search-engines-theyre-all-bad-at-citing-news.php", source: Columbia Journalism Review, why: "1,600 queries to eight products in March 2025. Shows how often sources were wrong."}
  - {kind: paper, title: "Indirect Prompt Injection in the Wild", url: "https://arxiv.org/abs/2604.27202", source: arXiv, why: "How many pages on the web really contain hidden instructions for AI systems, counted across 1.2 billion URLs."}
  - {kind: video, title: How Perplexity works, url: "https://www.youtube.com/watch?v=Q0ncaAwnn-o", source: Lex Clips, minutes: 14, why: "One of the founders explains the basic idea: only say what you can support with a source."}
interview:
  - q: How do you get from a hundred billion pages to eight passages within half a second?
    level: staff
    a: In stages, each of which is more expensive per item and sees fewer items. First, keyword and vector search run in parallel over all shards, and each delivers a few hundred candidates. They're merged, and cheap signals such as trust, age and duplicates bring that down to around a hundred. A reranker reads the question and passage together and picks the best twenty. Then I choose eight that say different things. Each stage has its own time budget, and a shard that doesn't answer in time is left out and counted.
  - q: How do you know that the citations are right?
    level: staff
    a: I split it into two measurements. Does each claim have a source, and does the source support the claim? For the second, a small model compares each sentence with the passage it cites, first offline on a fixed set that people have checked, and then live on a sample. In the product, sentences that fail are removed or marked. I also build the links from passage numbers in my own code. The model never writes a URL, so it can't invent one.
  - q: A question has only one hit, and it's a joke. What does your system do?
    level: staff
    a: It should notice that the evidence is thin, before writing. Signals are few independent sources, low trust scores, a reranker that finds nothing really fitting, and a strange question. In that case it says that it found nothing reliable, and shows the links as a normal search would. I'd treat "should we answer at all" as its own decision with its own eval, because a well-written answer from a bad source does more harm than none.
---
*"Is the bridge on the A40 open again?"*

A chat model can't know. It was trained months ago. A classic search engine gives ten links and leaves the reading to you. What people want is in between: **one sentence that's right, with a link to check it.**

It looks like a small thing: search, put the hits into a prompt, done. That prototype takes an afternoon. It's right in the demonstration, and wrong surprisingly often in real life.

In March 2025, researchers at Columbia University asked eight such products to find the source of 1,600 quotations from news articles. **More than 60 percent of the answers were wrong**, and mostly delivered with full confidence.

So this case has two halves: making it fast, and making it **true**.

Give yourself ten minutes first. What would you draw, and where would you say the errors come from?

## 1. What are we building?

- One question in, a short answer with numbered sources out. Follow-up questions are possible.
- **100 million questions a day.**
- The first words within **one second**.
- News within **minutes**, everything else within days.
- We crawl ourselves. (An alternative is to buy search results. Say in the interview that you've thought about it.)

We leave out images, shopping, maps and long research reports. The last of these has a lesson of its own.

What matters most? In this order: **not wrong**, then **supported**, then **quick**, then **complete**. If you state that order, you've already justified half your decisions.

## 2. The calculation

**Questions.** 100 million a day is 1,150 a second, 2,300 at peak. But a question rarely is one search. "Compare the two trains from Lyon" becomes several. At 2.5 searches per question, that makes **6,000 searches a second**.

**The index.** How many pages do you need? Perplexity published a measurement in December 2026: with 3 billion documents it found 73 percent of the hard test pages, and with 100 billion **88 percent**. Thirty times as much index for 15 points.

So let's take 10 billion pages, with 10 passages each. 100 billion passages, and for each a vector:

- in full precision (1,024 numbers, 2 bytes each): **205 TB**
- as one bit per number: **13 TB**

The small ones go into memory for the first rough search, and the large ones on SSDs for the precise check afterwards.

**The crawler.** Now it gets interesting. Visiting 10 billion pages once a month means 3,900 pages a second. That's comfortable. But the bridge on the A40 is needed within minutes. If only **one percent** of pages is visited every hour, that's 28,000 a second, seven times as much as for all the others together.

:::bars
title: Pages per second for the crawler
unit: " pages/s"
caption: "Our own calculation. For comparison: Perplexity reports about 50,000 a second for its rebuilt crawler."
items:
  - {label: "All 10 billion, once a month", value: 3900}
  - {label: "The liveliest 1 percent, every hour", value: 27800}
:::

So freshness costs more than size. That's the reason for the first deep dive.

**The model.** Per question 4,000 tokens in (instructions and passages) and 300 out. At peak, 9 million read and 0.7 million written a second. Compare that with the chat assistant: there, the cache saved most of the reading. Here, **every question brings different passages**, so there's practically nothing to reuse. The only lever left is to put in less text, and better text.

:::note
kind: insight
title: The same calculation, a different result
text: |
  In the chat assistant, the most important number was the cache hit rate. Here it's the **useful information per token**. Perplexity reported that shorter extracts cut the length by 70 percent. For us, that would be more than half of the reading work. Whoever applies the solution from the last case without calculating again builds the wrong thing.
:::

## 3. The simple design

:::slides
title: One second, from the question to the first word
nodes:
  u: client 0,1.6 Question
  q: llm 4,1.6 Understand | small model
  k: search 8,0 Keywords
  v: vectordb 8,1.6 Meaning
  f: search 8,3.2 Fresh
  r: reranker 12.2,1.6 Sort
  a: llm 16.2,1.6 Write
frames:
  - title: Understand the question (120 ms)
    text: "A small model turns “And on Sunday?” into a complete question, splits up what's complicated, and decides how fresh the answer has to be."
    links: ["u ~> q"]
    hot: [q]
  - title: Search three times at once (150 ms)
    text: "Keywords find names and numbers. Vectors find the same meaning in other words. The third index only knows the last few hours."
    links: ["q ~> k", "q ~> v", "q ~> f"]
    hot: [k, v, f]
  - title: Merge and sort (150 ms)
    text: "A thousand candidates become a hundred by simple rules, and a hundred become eight through a model that reads the question and passage together."
    links: ["k ~> r", "v ~> r", "f ~> r"]
    hot: [r]
  - title: Write (350 ms to the first word)
    text: "The model gets eight numbered passages, and writes with numbers behind each sentence."
    links: ["r ~> a: 8 passages"]
    hot: [a]
:::

Adds up to 770 milliseconds, plus the network. It fits, just. So in the interview, attach a number to each box, and say who has to give up time if somebody needs more.

A detail that many forget: the search is spread over hundreds of shards, and you have to wait for **all of them**. If each is slow in one percent of cases, then with 200 shards nearly every query hits a slow one. So: a deadline of 120 ms, a second copy asked if the first doesn't answer by 50 ms, and whoever's too late is left out. Count how often that happens.

## 4. Deep dive 1: fresh and complete

An index for 10 billion pages is built to be read quickly. Everything's sorted and compressed. Inserting a page there within seconds is as awkward as adding a word to a printed dictionary.

So you build **two or three**, and ask all of them:

:::compare
title: Three indexes, three jobs
tabs:
  - label: Large
    text: |
      **10 billion pages, rebuilt completely every day or two.**

      Densely packed, cheap per page. Because it's always built new, there are no slow leaks and no old corpses. If a build goes wrong, yesterday's stays online.
  - label: Middle
    text: |
      **The changes of the last days, renewed every hour.**

      Smaller and a bit less compact. When the large one has been rebuilt, the middle one is emptied.
  - label: Fresh
    text: |
      **The last few hours, in memory, writable all the time.**

      A few million pages. More expensive per page, but there aren't many. This is where the bridge on the A40 is found.
:::

What if a page is in all three? The **latest version** wins, and that has to happen when merging. Deletions work the same way: a small list with "don't show any more", checked at the very end. If a publisher or a court wants a page gone, then you can't wait two days for the next build.

And which pages does the crawler visit hourly? Not those with the most readers, but those that **change** the most. Keep a record for each page: when I came by, was something new there? If yes, come sooner next time, if no, later. News sites report themselves with sitemaps and feeds. And whoever says no in `robots.txt` isn't crawled. That's not only a matter of law, but of whether you'll still have sources in five years.

:::quiz
questions:
  - q: "News pages take 40 minutes to be findable instead of 5. The crawler's busy, but healthy. What do you look at first?"
    options: ["How often each step of the chain (found, fetched, processed, searchable) takes how long", "Whether the model needs a new version", "Whether you need more shards in the large index", "Whether users are typing the wrong thing"]
    answer: 1
    why: "Freshness is a chain. Give each page a timestamp at every step. Then you see where it's waiting, and don't have to guess."
  - q: "Why is there a separate, small list for deletions?"
    options: ["It saves storage", "Because lists are more elegant", "Because a rebuild of the large index takes too long for a page that has to go now", "So that the crawler has something to do"]
    answer: 3
    why: "The list is checked last, for every answer. That way it applies at once, whatever's still in the index."
:::

## 5. Deep dive 2: from a thousand to eight

The model sees eight passages. **If the right one isn't among them, no prompt in the world will help.** So the ranking is the heart of this system.

Three things sound obvious, and make a great difference:

**Keywords and meaning, both.** "Error E-4711" only gets found by keywords. "Why does my bread stay flat?" finds the article "Dough isn't rising" only by meaning. Merge the two lists by rank and not by score, since the numbers of the two aren't comparable.

**Trust as a signal of its own.** Who's writing? How many independent sites say it? In its report of December 2026, Perplexity says that trust-aware training brought 72 percent more highly trusted documents into the top ten.

**Different and not only good.** The best eight hits are often the same agency report, copied eight times. That looks like eight witnesses and is one. Remove near-duplicates, and choose passages that contribute something new.

:::cards
title: "The question is always the same, \"Why is the answer wrong?\""
items:
  - {front: "The right page isn't in the index", back: "Crawling or selection. No model will save you. Measure with a list of pages that **have** to be there."}
  - {front: "It's in the index, but not among the thousand candidates", back: "First search stage. Usually other words, a wrong language or a passage cut up badly. Measure recall at 1,000."}
  - {front: "It was a candidate, but not among the eight", back: "Reranker. Here training with real questions and judged passages helps the most."}
  - {front: "It was among the eight, and the answer's still wrong", back: "Now, and only now, is it down to the model or the prompt."}
:::

These four drawers are worth gold. For every wrong answer, ask which drawer it belongs in. After a hundred of them, you know where to put the team. Without this exercise everyone fiddles with the prompt, as that's what's easiest to reach.

## 6. Deep dive 3: sources that are right

There are three ways in which a source goes wrong, from harmless to nasty:

1. The link **doesn't exist**. The model made it up.
2. It exists, but the page is about something else.
3. The page deals with the subject and says **something different**. Nobody notices without clicking.

You get rid of the first one completely, with a trick: **the model never writes a URL.** It only writes `[3]`, and your code puts in the link for passage 3. If it writes `[9]` and there are only eight, throw it away.

For the others you need a check:

:::slides
title: Checking a sentence
nodes:
  w: llm 0,1.6 Writer
  s: doc 4.4,1.6 Sentence | with [3]
  p: doc 4.4,4.2 Passage 3
  c: guardrail 9,1.6 Checker | small model
  o: user 13.4,0 Shown
  x: queue 13.4,3.2 Removed
frames:
  - title: A sentence is done
    text: "The model has written “The bridge has been open since Monday [3]”. Before it's displayed, it's held back for a moment."
    links: ["w ~> s"]
    hot: [s]
  - title: Compare
    text: "A small, fast model gets precisely two things: the sentence and passage 3. The question is “Does this follow from that?”"
    links: ["s ~> c", "p ~> c"]
    hot: [c]
  - title: Supported
    text: "The passage says so. The sentence is displayed, with its link leading to the exact place in the text."
    links: ["c ~> o: yes"]
    hot: [o]
  - title: Not supported
    text: "The passage only talks about plans for Monday. The sentence is dropped, or replaced by “According to [3], it's planned for Monday”."
    links: ["c ~> x: no"]
    hot: [x]
:::

Does this cost time? About 100 ms per sentence. But the reader's still busy with the first, so nobody notices. You just run one sentence behind.

And when two sources contradict each other? Don't choose secretly. **"The operator says Monday [3], the police say Wednesday [5]."** This is precisely where such a product earns trust.

## 7. The web isn't your friend

You're putting text from strangers into your prompt. Some of them know that.

A study of April 2026 looked at 1.2 billion URLs, and found hidden instructions for AI systems on **11,700 pages**. About 70 percent of these instructions were in places that people never see, such as comments and metadata. In tests with 13 models, the weaker ones obeyed in up to 8 percent of cases when they were given plain text.

What helps?

- When extracting the text, only keep what a **person** would see. That gets rid of the majority.
- Mark passages clearly as quoted material, with the structure preserved. In the study, that lowered obedience considerably.
- The writing model has **no tools**. It can't send anything or call anything up. The worst case is then a bad sentence, and the checker sees that.
- And the old trick remains the most common: sites that simply praise themselves. For this you need trust in the ranking, not a filter in the prompt.

## 8. The bad day

May 2024. Google launches its AI Overviews for everybody in the USA. Shortly afterwards, screenshots go round the world. To the question of how many rocks one should eat, the answer quotes a recommendation from a satirical article. For pizza, it advises glue so that the cheese stays on.

The explanation that Google published is worth a lot for our design. The model **hadn't invented anything**. It reproduced its source faithfully. But hardly anyone had ever asked the question seriously, and so hardly anyone had written a serious answer. There was a joke, which a geology software company had reprinted on its website. The pizza tip came from a forum.

They call it a **data void**: a question for which there's nearly only rubbish.

:::think
prompt: |
  Your tests before launch were good. On what kind of questions did they probably not include anything? And which part of your design should have stopped the answer about the rocks, although each individual component worked correctly?
answer: |
  **The tests** consisted of typical questions, because you draw samples from real traffic. Strange questions are rare by nature. But as soon as a product is new, millions of people try to embarrass it. So you need a second set: nonsense questions, false assumptions ("Why did Einstein win three Nobel Prizes?"), subjects that only have satire, and questions where people get hurt if the answer's wrong.

  **The component that was missing** is a decision between sorting and writing: *is this enough evidence to answer?* It looks at how many independent sources there are, how trustworthy they are, and whether the best passage really fits the question. If that's not enough, there are ordinary links, or "I haven't found anything reliable on this". Google described very similar steps: recognising nonsensical questions better, limiting satire and forum posts, and not triggering for some kinds of questions at all.

  **And the recovery.** You need a switch per topic, not only one for everything. "No generated answers on health for the next hour" has to work in a minute, without a release. After that you calmly add each case to the evals. Repairing individual questions by hand looks quick, and helps nobody who asks slightly differently.
:::

## 9. How do you measure this?

:::sort
prompt: Which measurement belongs where?
buckets: [Before every release, All the time in operation]
items:
  - {text: "500 questions with the known right page: is it among the candidates?", into: Before every release, why: "Recall of the search. Separate from the model, quick and cheap."}
  - {text: "Share of sentences whose source supports them, on a sample", into: All the time in operation, why: "It falls if the web, the index or the model changes, without a release from you."}
  - {text: "200 nonsense and trick questions: does it decline?", into: Before every release, why: "Rare in the traffic, so you have to bring them yourself."}
  - {text: "Minutes from the publication of an article to its first hit", into: All the time in operation, why: "Freshness can only be measured live, best with a few known sources."}
  - {text: "How often people ask the same thing again straight after the answer", into: All the time in operation, why: "The most honest signal of all. Whoever's satisfied doesn't ask again."}
:::

Be careful with clicks. In a classic search engine a click is a good sign. Here it might mean "interesting" or "I don't believe you". And no click might be a perfect answer. Decide on the meaning before the figure's on a dashboard.

## 10. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"There's an earthquake. A million people ask the same thing within a minute.\"", back: "Now, unusually, caching the whole answer helps. Bundle the same questions (one calculates, the others wait), keep the answer for 60 seconds and say how old it is. And prefer official sources, since rumours are the first thing there is after an event."}
  - {front: "\"Publishers want money, or to block us.\"", back: "Store for each page what's allowed: index, show an extract, use in an answer. The ranking may use what's allowed, and the writing model only sees that. Log which source contributed to which answer, otherwise you can't ever pay by usage. It's a data model question, so put it in right at the start."}
  - {front: "\"Do the same for the files of a company.\"", back: "Ten million documents instead of ten billion, so the index becomes easy. In return, **permissions** become the main topic. They have to be applied inside the search, before ranking, and with the state of now. And there's no trust from links between pages, so other signals are needed, such as who's written it and when."}
  - {front: "\"Our customers aren't people any more, but agents.\"", back: "Agents ask 20 times per task, in parallel, with long and precise queries. They don't need prose but dense passages, and they don't notice when something's strange. So you leave out the writing, and sell the search. The time limit per search gets tighter, since 20 of them run one after another."}
  - {front: "\"The bill must be halved.\"", back: "Shorter passages (less to read), a small model for simple questions, and no generated answer at all where people only want to get to a website. \"Netflix login\" needs a link and not a paragraph."}
:::

## 11. What does each level sound like?

:::compare
title: "\"How do you make sure that the answer's right?\""
tabs:
  - label: Senior
    text: |
      "I tell the model to use only the passages and to give a source for each sentence. In addition, I use a good reranker, and test with a set of questions."

      Nothing wrong with that. But the hope is on the prompt.
  - label: Staff
    text: |
      "I separate the errors: not in the index, not found, badly sorted, badly written. For each there's a measurement. For the writing, a small model checks every sentence against its source while streaming. And I expect most errors to come from the search, so that's where I'd put the most people."

      Breaks the problem down, and puts resources where the errors are.
  - label: Principal
    text: |
      "There are questions that we shouldn't answer. I'd make that an official product decision, with a target: how often do we decline, and how often would that have been right? The team will feel pressure to answer more, as that looks good in the statistics. So the share of unsupported answers needs to be a figure that blocks a release, and not one that's discussed afterwards."

      Thinks about incentives, and builds a brake that still works when nobody's looking.
:::

:::quiz
questions:
  - q: "Why does the prompt cache help so little here, compared with a chat assistant?"
    options: ["Search questions are too short", "The models are different", "Caches don't work with sources", "Nearly the whole prompt consists of passages that are different for every question"]
    answer: 4
    why: "The cache only helps with an identical beginning. Here that's just the short instructions."
  - q: "An answer has four sources, all of them real links. Is it therefore correct?"
    options: ["Yes, four are enough", "Not necessarily, since the passages may say something else, or all copy from the same text", "Only if they come from newspapers", "Yes, if the model is large enough"]
    answer: 2
    why: "Two checks are needed: does the passage support the sentence, and are the sources independent?"
  - q: "A shard answers after 900 ms, all the others after 80. What do you do?"
    options: ["Wait, since completeness comes first", "Cancel the whole query", "Leave it out after the deadline, and count how often that happens", "Restart the shard at every slow query"]
    answer: 3
    why: "One out of 200 shards costs very little quality. But the counting is important, otherwise you don't notice when it's always the same one."
:::

## 12. Now you

45 minutes, paper, aloud. Afterwards, tick off:

- Did I calculate the crawler separately for fresh and for all?
- Did I notice that the prompt cache is no help here?
- Did my design have a place where it can say **no answer**?
- Does the model write URLs itself? (It shouldn't.)
- Did I say how I find out **which stage** is to blame for an error?
- Did I mention what publishers can do if they don't want to take part?

:::video
youtube_id: Q0ncaAwnn-o
title: "How Perplexity works | Aravind Srinivas and Lex Fridman"
channel: Lex Clips
minutes: 14
why: "From 2024, but the principle still holds: treat the answer like a scientific paper, in which every claim needs a source."
:::
