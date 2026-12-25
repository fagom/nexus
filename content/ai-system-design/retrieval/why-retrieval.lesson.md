---
title: Why retrieval
level: beginner
minutes: 11
summary: Give the model the right page and most of its mistakes disappear. When to look things up, and when to simply send everything.
outcomes:
  - Explain retrieval in one minute, without jargon
  - Decide between sending everything and looking things up
  - Name the points where a retrieval system can fail
key_points:
  - Retrieval finds the relevant text first and puts it into the prompt.
  - It solves four problems at once. Fresh, private, checkable and affordable.
  - If all your material fits into the prompt, you may not need it.
  - Most bad answers come from a bad search, not from the model.
references:
  - {kind: paper, title: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks, url: "https://arxiv.org/abs/2005.11401", source: Lewis and others, minutes: 35, why: "The paper from 2020 that gave the idea its name."}
  - {kind: article, title: Contextual retrieval, url: "https://www.anthropic.com/engineering/contextual-retrieval", source: Anthropic Engineering, minutes: 15, why: "Begins with the honest advice that you may not need any of this, and then shows how to do it well."}
  - {kind: video, title: "RAG Agents in Prod: 10 Lessons We Learned", url: "https://www.youtube.com/watch?v=kPL-6-9MVyA", source: AI Engineer, minutes: 16, why: "By Douwe Kiela, one of the authors of the original paper, five years later."}
interview:
  - q: Context windows hold a million tokens now. Is retrieval dead?
    level: intermediate
    a: No, but the border has moved. For a few hundred pages that everyone may see, I'd send everything and use prompt caching. Retrieval is still needed when the material is larger, changes often, or has access rights for each user. It is also cheaper and faster for each question, and quality drops when a prompt is full of irrelevant text. So long windows made retrieval more forgiving. I can send twenty good passages and not three.
  - q: Users say the assistant gives wrong answers. How do you find out whether the search or the model is to blame?
    level: intermediate
    a: I take thirty bad answers and look at the passages that were found for each. If the right passage isn't among them, the search failed, and no prompt will fix it. If it is there and the answer is still wrong, it's the model or the instructions. In my experience most cases are the first kind, so I'd improve search before I touch the prompt.
deeper: [rag/why-rag]
---
Imagine an exam. One student has learned for years and answers from memory. The other knows the subject less well, but may open the textbook. If the question is "What does paragraph 12 say about returns after 30 days?", you'd bet on the second.

A language model alone is the first student. It has read an enormous amount, and it answers from memory, including the parts it only half remembers. **Retrieval** hands it the book, open at the right page.

## The idea in one picture

:::slides
title: A question with an open book
nodes:
  u: user 0,1.5 Customer
  s: service 4,1.5 Assistant
  d: search 8.4,0 Search | your documents
  m: llm 8.4,3.2 Model
frames:
  - title: 1. A question
    text: "“Can I return a helmet that I've worn once?”"
    links: ["u ~> s: worn helmet?"]
  - title: 2. Look it up
    text: The assistant searches your own documents and gets the few passages that are about it.
    links: ["s ~> d: find", "d ~> s: Returns, §4 and §7"]
  - title: 3. Ask with the passages
    text: "Question and passages go to the model together, with the instruction: “Answer from these passages only. If they don't contain the answer, say so.”"
    links: ["s ~> m: question, §4, §7"]
  - title: 4. Answer, with the source
    text: The customer gets an answer and can open the paragraph it's based on.
    links: ["m ~> s: no, hygiene rule", "s ~> u: no, see §7"]
:::

The full name is *retrieval-augmented generation*, or **RAG**. You'll read it everywhere. It means nothing more than this: search first, then write.

## What it gives you

Four problems are solved at once, and only one of them is about knowledge:

- **Fresh.** You change a document, and the next answer uses the new version. Nothing is trained.
- **Private.** The model has never seen your contracts. Now it can work with them, and you decide for each question what it gets to see.
- **Checkable.** Each statement has a source. A person can look it up, and so can a program.
- **Affordable.** You send two pages and not two thousand.

:::sort
prompt: Does looking something up help here?
buckets: [Retrieval helps, It doesn't]
items:
  - {text: "“What's our rule for business trips by train?”", into: Retrieval helps, why: "It's written down somewhere, and the model can't know it."}
  - {text: "“Make this email sound friendlier.”", into: "It doesn't", why: "Everything that's needed is already in the request."}
  - {text: "“Which customers complained about brakes last month?”", into: Retrieval helps, why: "Though this one needs a query over all the data, and not the five most similar passages."}
  - {text: "“What is 17% of 2,340?”", into: "It doesn't", why: "A calculator does that."}
:::

The third example has a trap. "Search for similar passages" is good at finding **places**. It's bad at **counting and summarising everything**. For "how many" and "which of all", you need a query to a database.

## Do you need it at all?

Before you build a search, count. If all your material together is **a few hundred pages**, you can simply put it in the prompt, every time. With prompt caching this is affordable, and it has a big advantage: the search can't miss anything, because there is no search.

:::compare
title: Everything, or a search?
tabs:
  - label: Send everything
    text: |
      **Good when** the material is small, everyone may see all of it, and it doesn't change every hour.

      **Pros:** built in an afternoon. Nothing is overlooked. Connections between chapters stay visible.

      **Cons:** each question carries the whole weight. Beyond a certain size answers get slower, dearer and worse.
  - label: Retrieval
    text: |
      **Good when** the material is large, changes, or each person may see different parts.

      **Pros:** the cost for each question stays the same, whether you have a thousand documents or ten million.

      **Cons:** a system of its own that must be built, measured and kept fresh. What the search misses doesn't exist for the model.
:::

:::quiz
questions:
  - q: "Your handbook has 80 pages, is the same for everyone and changes monthly. What would you build first?"
    options: ["A vector database with reranking", "A fine-tuned model", "A knowledge graph", "The entire handbook in a cached prompt"]
    answer: 4
    why: "About 50,000 tokens. That fits easily, and nothing can be overlooked. Move to a search when it stops being enough."
  - q: "The right paragraph was found and put in the prompt, but the answer contradicts it. What do you look at?"
    options: ["The search", "The database", "The instructions, and whether other passages contradict it", "The size of the index"]
    answer: 3
    why: "The search did its job. Perhaps an outdated version of the rule was found too, and the model chose that one."
:::

## Where it breaks

A retrieval system is a chain. If one link is weak, the answer is bad, and the user always blames "the AI".

:::diagram
title: Five links in the chain
caption: Each has a lesson of its own in this module.
nodes:
  a: doc 0,1.5 Read | is the text correct?
  b: doc 3.8,1.5 Cut | does a passage make sense alone?
  c: search 7.6,1.5 Find | is the right one there?
  d: lock 11.4,1.5 Filter | allowed and current?
  e: llm 15.2,1.5 Answer | true to the source?
links: ["a -> b", "b -> c", "c -> d", "d -> e"]
:::

Notice how early things can go wrong. If a table was read as a jumble of numbers, no search and no model can repair that later. Experienced teams therefore look at the chain **from the front**, while beginners start with the last box and change the prompt.

:::note
kind: insight
title: The search is the product
text: "People say “our AI assistant”. In truth, with retrieval you're mostly building a search engine whose reader is a model. Nearly everything the world has learned about good search in thirty years still applies."
:::

:::video
youtube_id: kPL-6-9MVyA
title: "RAG Agents in Prod: 10 Lessons We Learned"
channel: AI Engineer
minutes: 16
why: "Short and practical. The point about being honest with users about accuracy is worth the time alone."
:::

:::think
prompt: |
  A colleague shows a demo: 20 documents, 10 questions, all answered perfectly. “Now we just load the other 200,000 documents.” What do you expect to happen?
answer: |
  It will get worse, and for reasons that the demo couldn't show. With 20 documents, nearly every search finds the right one, since there's so little competition. With 200,000, there are forty passages that look right, among them drafts, old versions and rules for another country. Some of the files are scans or spreadsheets that nobody has read properly. And suddenly it matters who may see what. So before loading everything, take 2,000 real documents and 50 real questions, and measure how often the right passage is among the results. Then you'll know which link of the chain to work on first.
:::
