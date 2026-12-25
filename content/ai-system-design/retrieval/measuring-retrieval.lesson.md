---
title: Measuring retrieval
level: intermediate
minutes: 12
summary: Fifty questions and an afternoon tell you more than any debate about databases. What to measure, and how to read it.
outcomes:
  - Build a small test set for search
  - Measure search and answer separately
  - Turn the numbers into the next improvement
key_points:
  - Measure the search by itself first. It's cheap, exact and needs no model.
  - Recall asks whether the right passage was found at all. That's the number to begin with.
  - For the answer, check whether each statement is supported by the passages.
  - Look at the failures one by one, and sort them by cause.
references:
  - {kind: article, title: Systematically improving your RAG, url: "https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/", source: Jason Liu, minutes: 15, why: "A practical order of steps from someone who has done it for many companies."}
  - {kind: docs, title: A complete guide to RAG evaluation, url: "https://www.evidentlyai.com/llm-guide/rag-evaluation", source: Evidently AI, minutes: 25, why: "All common measures, with formulas and examples."}
  - {kind: docs, title: Ragas metrics, url: "https://docs.ragas.io/en/stable/concepts/metrics/", source: Ragas, minutes: 15, why: "A well-known library. Useful as a list of what can be measured automatically."}
interview:
  - q: How would you evaluate a RAG system before launch?
    level: intermediate
    a: In two layers. For the search I collect about a hundred real questions, mark the passages that answer them, and measure recall at the number of passages that I send to the model. For the answer I check three things. Is each statement supported by the passages, does it answer the question, and does it admit when nothing was found? The first and second can be graded by a model that I've calibrated against my own judgement. I add questions that have no answer in the documents, because that is where such systems like to invent.
  - q: Recall at 10 is 92%, but users are unhappy. What next?
    level: advanced
    a: I'd distrust the test set first. Perhaps the questions were written by people who know the documents and use their words. So I take real questions from the logs. Then I read bad answers and sort them. Passage found but ignored, found in an outdated version, question misunderstood, or the information doesn't exist at all. Each one needs something different, and only the first two show up near this metric.
deeper: [rag/rag-evals]
---
Two engineers have been arguing for a week whether the passages should have 300 or 600 tokens. Both have good arguments. Both have read articles.

A third one writes down fifty questions, runs both versions, and has the answer after lunch.

Nothing in this module helps as much as **being able to measure**. And for search it's surprisingly easy.

## A test set in an afternoon

You need pairs: a question and the place where the answer is.

```yaml
- question: Can I return a helmet I've worn once?
  found_in: [returns-policy#helmets]
- question: brake makes noise in the rain
  found_in: [manual-brakes#wet, faq#squeaking]
- question: Do you deliver to Norway?
  found_in: []            # the documents don't say
```

**Where do the questions come from?** The best source is real ones: support emails, search logs, chats. Copy them with their typos. Questions that you invent yourself are too tidy, and they use the words of the document because you've just read it.

If you have nothing yet, let a model write questions for passages. That's fine for a start. Tell it to use different words, and replace them with real ones as soon as you can.

**Don't forget the empty ones.** Ten or so of the questions should have *no* answer in your material. Whether the assistant admits that is one of its most important qualities.

## Search first, and separately

Look at the search by itself, without a model. It takes seconds and costs nothing, so you can try dozens of variants.

:::slides
title: What to measure where
nodes:
  q: dataset 0,1.5 50 questions
  s: search 4.4,1.5 Search
  p: doc 8.8,1.5 10 passages
  m: llm 13,1.5 Model
  a: doc 17,1.5 Answer
frames:
  - title: "First measurement: was it found?"
    text: "You know the right place for each question. Is it among the ten passages? 44 of 50 times. That's a **recall at 10** of 88%."
    links: ["q ~> s", "s ~> p: right one included?"]
  - title: What that number means
    text: For the other six questions a good answer isn't possible, whichever model you take. 88% is the ceiling for the entire system.
    links: ["s -> p"]
    hot: [p]
  - title: "Second measurement: is the answer supported?"
    text: Now look at the answer. Is each statement in it covered by the passages? If not, something was invented.
    links: ["p ~> m: 10 passages", "m ~> a: supported?"]
  - title: "Third measurement: does it help?"
    text: An answer can be supported by every word and still miss the question. “Helmets are available in three colours” is true, and no help at all.
    links: ["m -> a", "a ~> q: does it fit?"]
:::

:::compare
title: The three common measures for search
tabs:
  - label: Recall
    text: |
      **Is the right one there at all?**

      Of the passages that belong to the question, how many are among the first ten? This matters most, because a model can ignore something useless but can't use something missing.
  - label: Precision
    text: |
      **How much rubbish is included?**

      Of the ten passages, how many are relevant? It affects cost and distraction. Second priority.
  - label: Position
    text: |
      **How far up is the first right one?**

      Often given as MRR: first place counts 1, second place ½, third ⅓. Important if you send only a few passages, or show the list to people.
:::

:::quiz
questions:
  - q: "Recall at 10 is 70%. Your colleague wants to improve the prompt to get to 90% correct answers. What do you say?"
    options: ["Good idea", "It can't work, since for 30% of the questions the information isn't even in the prompt", "A larger model is enough", "The temperature must be lower"]
    answer: 2
    why: "The search sets the ceiling. At most a lucky guess gets beyond it."
  - q: "You enlarge the passages. Recall at 10 rises from 80% to 90%. Is that a clear improvement?"
    options: ["Not necessarily. Ten large passages contain much more text, so compare at the same number of tokens", "Yes, always", "No, larger is always worse", "Only if the model is large"]
    answer: 1
    why: "Whoever sends more finds more. Compare what you can achieve with the same budget, for example 5,000 tokens."
:::

## Then the answer

For the answer you need judgement. There are three questions, and you should ask them **separately**:

1. **Is it supported?** Each statement must be covered by the passages. A model can check this well, statement by statement.
2. **Does it answer the question?** And not some neighbouring one.
3. **Does it admit when there's nothing?** For the questions without an answer, "I don't know" is the right result.

If you let a model do the grading, first check the grader. Judge thirty answers yourself and compare. Module 6 has a lesson on this.

## From numbers to work

A number tells you *that* something is wrong. For the *what*, you have to look. Take the failed questions, go through them one at a time, and write down the cause in two words:

:::bars
title: 30 failed questions, sorted by cause (an example)
unit: questions
caption: "Invented, but not unusual. The biggest item is often dull and easy to fix."
items:
  - {label: "File read badly", value: 11, note: "Tables from PDFs"}
  - {label: "Other words", value: 8, note: "Customers say “phone holder”, the manual says “cockpit mount”"}
  - {label: "Outdated version", value: 6}
  - {label: "Model ignored it", value: 3}
  - {label: "Isn't in the documents", value: 2}
:::

This little list is worth more than any framework. It says: repair the tables first. Then add keyword search and the synonyms. Nobody needs another vector database.

:::sort
prompt: "What helps against this cause?"
buckets: [Reading the files, Searching, Instructions]
items:
  - {text: "The passage exists, but the table in it is jumbled", into: Reading the files, why: "Nothing further along can repair it."}
  - {text: "The right passage is in place 37", into: Searching, why: "Found but ranked badly. Try a reranker or keywords."}
  - {text: "The right passage was there, and the model answered from general knowledge", into: Instructions, why: "Tell it to use only the passages, and to quote."}
  - {text: "An article number isn't found", into: Searching, why: "Add exact text search."}
:::

## Keep it running

After launch, the real questions arrive. Look at them each week:

- Questions where **nothing good was found**: is there a gap in the documents? That's valuable information for the people who write them.
- Answers after which people **ask again** or give up.
- A random **sample of twenty**, read by a person.

Each interesting case goes into your test set. After half a year you'll have 300 questions, and that collection is worth more than your code.

:::order
prompt: You take over a RAG system with a bad reputation. What do you do in the first week?
items:
  - Read 30 bad answers with the passages that were found
  - Sort them by cause
  - Build a test set from them, with the right places
  - Measure the current state
  - Fix the biggest cause and measure again
why: "Reading comes first, because it tells you what to measure. And without the measurement before the repair, nobody will believe that it got better."
:::

:::think
prompt: |
  Your assistant answers the ten questions without an answer in the documents like this: seven times “I don't know”, three times with an invention. Your manager says that 70% is good for a start. Do you agree?
answer: |
  Look at what the 30% means. Those three users get a confident, invented answer to a question that your company has never answered. They can't tell. In a support setting this is the most expensive mistake there is. So I wouldn't average it with the rest but report it separately, and make it a condition for launch: at most one in twenty, for example. There's a lot you can do. Say explicitly in the prompt that “not in the documents” is a good answer. Require a quote for each statement and check in code that it exists. And if even the best search hit is weak, don't let the model answer, but offer a person.
:::
