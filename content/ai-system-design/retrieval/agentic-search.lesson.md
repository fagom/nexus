---
title: Agentic search or a fixed pipeline
level: intermediate
minutes: 13
summary: Let the model search for itself, several times, like a person would. When that beats a clever index, and what it costs.
outcomes:
  - Explain the difference between one search and a search loop
  - Choose between the two for a given product
  - Give an agent search tools that it can use well
key_points:
  - A fixed pipeline searches once, before the model reads. An agent searches, reads and searches again.
  - Loops win with vague or multi-step questions. Pipelines win on speed and price.
  - Simple tools are often enough, because the agent makes up for them with more attempts.
  - Set a limit, and check whether it really found what it claims.
references:
  - {kind: video, title: "Grep or Embeddings? Agentic Search Over Company Documents", url: "https://www.youtube.com/watch?v=X4w2Pkz5tDY", source: AI Engineer, minutes: 23, why: "George He of LlamaIndex on what changes when the documents aren't code. October 2026."}
  - {kind: video, title: "Agentic Search vs Vector Search for Coding Agents: We Ran the Eval", url: "https://www.youtube.com/watch?v=T3SS931wU0I", source: AI Engineer, minutes: 18, why: "Braintrust measured it instead of arguing."}
  - {kind: paper, title: "Is Grep All You Need?", url: "https://arxiv.org/abs/2605.15184", source: Sen and others, minutes: 25, why: "Compares both kinds of search in several agents. The program around the model matters as much as the search."}
interview:
  - q: Coding agents mostly use grep and not embeddings. Why does that work so well for code?
    level: intermediate
    a: Code is full of exact names, and a function that is defined in one place is called by the same name in others. So a text search is precise. The files change every minute while the agent is working, and a search over the files is never out of date. And the agent can look several times, follow an import, open the file and search again. For a very large codebase, or for questions like "where do we handle late payments?", an index still helps to find the starting point.
  - q: When would you insist on a fixed pipeline?
    level: intermediate
    a: When most questions can be answered with one lookup, when latency has to be under two seconds, or when the volume is so high that three to ten model calls for each question are too expensive. It is also easier to test, since the same question takes the same path. I could still give it one escape, so that if the first search isn't enough, the question goes to an agent.
deeper: [llm-platform/ai-answer-search]
---
Watch a librarian at work. Someone asks about "that shipwreck, before the war, with the gold". They don't look up those words. They try one term, look at the results, see the name of a ship, search for that name, find a book, and check the index at the back.

A classic retrieval pipeline doesn't work like this. It searches **once**, with the words of the question, and has to live with whatever comes.

What if you give the search to the model and let it try?

## One shot, or a loop

:::slides
title: “Why did our delivery times get worse in spring?”
nodes:
  u: user 0,1.5 Question
  a: agent 4.4,1.5 Agent
  s: search 9,0 Search
  d: doc 9,3 Open file
frames:
  - title: "A fixed pipeline: one search"
    text: It looks for passages similar to the question and finds a page about delivery times in general. Nothing about spring. End.
    links: ["u ~> s: question as it is"]
  - title: "The agent: a first attempt"
    text: "It searches for “delivery times 2026” and gets a report. In it there's a hint: from March on, the parcels came from another warehouse."
    links: ["u ~> a: question", "a ~> s: delivery times 2026"]
  - title: It follows the trail
    text: "Now it knows a better word. It searches for “warehouse Lyon March” and finds the minutes of a meeting."
    links: ["a ~> s: warehouse Lyon March", "s ~> a: minutes, 12 March"]
  - title: It reads the source
    text: The short extract isn't enough, so it opens the document and reads the relevant page.
    links: ["a ~> d: open", "d ~> a: page 3"]
  - title: Then it answers
    text: “Since the move to Lyon on 9 March, it takes two days longer. Source…” No single search would have found this, because the question didn't contain the word that mattered.
    links: ["a ~> u: the move to Lyon"]
:::

This is called **agentic search**. The model has a search as a *tool*, decides itself what to look for, reads, and decides whether it's enough.

:::compare
title: What you gain and what you pay
tabs:
  - label: Fixed pipeline
    text: |
      **Fast:** often under two seconds, one model call.

      **Cheap and predictable:** the same path each time.

      **Easy to test:** right passage found, yes or no.

      **Weak when** the question is vague, has several parts, or needs one result to find the next.
  - label: Agentic search
    text: |
      **Thorough:** it corrects a bad first attempt by itself.

      **Slow:** three to twenty steps, often 10 to 60 seconds.

      **Expensive:** each step is a model call, with everything it has read so far.

      **Harder to test:** two runs may take two different paths.
:::

## The return of the simple tool

When people started to build coding agents, many had an elaborate index of the code first. Then came a surprise. Agents with nothing but **text search and "open file"** did as well or better.

Three reasons:

- **The agent makes up for the weakness of the tool.** If "payment" finds nothing, it tries "invoice" or "billing". An index has to be right the first time. An agent doesn't.
- **Files are never out of date.** An index lags behind as soon as someone changes something.
- **Exact names** are everywhere in code, and text search is made for them.

Does this hold outside of code? Partly. A study from May 2026 compared both methods in several agents, using long conversation histories. Text search did better in most of its comparisons. But **the program around the model** made just as much difference as the search method. In large collections of ordinary documents, where people describe the same thing in ten different ways, search by meaning is still a good way in.

:::note
kind: insight
title: Not a question of faith
text: "“Vectors or grep” is the wrong question. Give the agent both, as two tools with clear descriptions. It will use text search for names and search by meaning for ideas, much as you would."
:::

:::quiz
questions:
  - q: "Which question profits most from a search loop?"
    options: ["“What are your opening hours?”", "“Which of our suppliers would be affected if the port of Genoa closed?”", "“What's the phone number of the Lyon branch?”", "“How long is the warranty?”"]
    answer: 2
    why: "First you need the suppliers, then their routes, then the ports. Each result leads to the next search. The others are a single lookup."
  - q: "Why does an agent need fewer clever search functions than a fixed pipeline?"
    options: ["It can try again with other words when the first attempt fails", "It has a larger context", "It reads the entire collection", "It uses a better index"]
    answer: 1
    why: "Several simple attempts can replace one perfect one. You pay for it with time and tokens."
:::

## Good tools for a searching model

If the model is your user, design the search for it:

- **Short hits first, the full text on request.** Return title, date and two lines for each hit. The agent opens what looks promising. Otherwise the context is full after three searches.
- **Say how many there are.** "Showing 10 of 340" tells it to narrow the search.
- **Offer filters.** Date, department, type of document. Models use them well if they're described.
- **Help when nothing is found.** "No results for 'delivery delay Lyon'. Fewer words often help" is better than an empty list.

And set **limits**: for example, at most 15 searches or 60 seconds. At the limit, the agent should answer with what it has, and say what it couldn't find.

:::sort
prompt: Fixed pipeline or agent?
buckets: [Pipeline, Agent]
items:
  - {text: "Help page for customers, 300 questions a minute", into: Pipeline, why: "Simple questions, many of them, and nobody wants to wait."}
  - {text: "An analyst prepares a report on a competitor", into: Agent, why: "Many sources, each leading to the next. A minute's wait is nothing."}
  - {text: "Finding the cause of an error in a large codebase", into: Agent, why: "Follow the names from file to file."}
  - {text: "Suggested answers while a support agent is on the phone", into: Pipeline, why: "It has to be there within a second."}
:::

## Both in one product

You don't have to decide for the whole product. A common arrangement: a quick pipeline answers first. If its results are weak, or if the question clearly has several parts, an agent takes over, and the user sees "I'm looking into this more closely".

:::order
prompt: How would you develop a document assistant over time?
items:
  - A pipeline with one good search
  - Read the questions that it answers badly
  - Give the model the search as a tool, with a limit
  - Send only the difficult questions down this path
  - Compare quality, time and cost of both paths
why: "Let the failures tell you whether you need the loop. In many products, 80% of the questions are simple lookups."
:::

:::note
kind: warning
title: “I searched and found nothing”
text: "Agents sometimes claim to have searched thoroughly after a single attempt, or quote a document that they never opened. Check it with the log: does each source in the answer occur in a tool call? That's easy to test automatically, and it finds the worst mistakes."
:::

:::think
prompt: |
  An agent with search answers 91% of your test questions correctly, the fixed pipeline 78%. The agent takes 25 seconds and costs 11 cents, and the pipeline 2 seconds and 1 cent. Which one do you ship?
answer: |
  Ask who's waiting and what a wrong answer costs. For a lawyer who otherwise searches for an hour, 25 seconds and 11 cents are nothing, and 13 percentage points are a lot. For a visitor on your website, 25 seconds means they're gone. Then look at *which* questions the agent gets right in addition. If they're all of one kind, such as comparisons between several documents, recognise that kind and send only those to the agent. Then you might reach 89% with an average of 5 seconds and 3 cents. That's usually the better product than either of the two extremes.
:::
