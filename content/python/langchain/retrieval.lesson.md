---
title: Look it up in the index first
level: intermediate
minutes: 11
summary: "The model has never seen your refund policy. So look for the right page beforehand and put it next to the question. Everything about it in little code, and how you notice which half fails."
outcomes:
  - Build a small RAG by hand
  - Cut texts sensibly
  - Tell search errors from answer errors
  - Decide whether you need any of this
key_points:
  - Search first, then answer with what was found.
  - Search by meaning finds paraphrases. Search by words finds exact names. You often need both.
  - The answer needs sources, and permission to say "it isn't there".
  - Measure the search on its own.
  - If everything fits into the context, you don't need a search.
references:
  - {kind: docs, title: "Retrieval", url: "https://docs.langchain.com/oss/python/langchain/retrieval", source: LangChain, minutes: 15, why: "The building blocks, and the difference between a fixed run and an agent that searches itself."}
  - {kind: article, title: "Introducing Contextual Retrieval", url: "https://www.anthropic.com/engineering/contextual-retrieval", source: Anthropic, minutes: 15, why: "How much a sentence of context per piece brings, plus word search and reranking. With figures."}
  - {kind: article, title: "Demystifying evals for AI agents", url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic, minutes: 20, why: "How to build a set of test questions."}
interview:
  - q: The RAG answers wrongly. How do you proceed?
    level: intermediate
    a: "I separate the two halves. For the failed question I look at what was found. If the right passage isn't among it, it's the search, so splitting, word search in addition, reranking, or the document's missing or outdated. If it's there and the answer's wrong anyway, it's the prompt or the model, or too much noise around it. For that I have a set of questions with the right passage, so that I can measure recall at k without calling the model at all."
  - q: When don't you need RAG?
    level: intermediate
    a: "If the documents fit into the context, a few hundred pages, I simply send them along with prompt caching. That's simpler and nothing gets lost in searching. Also if the data's structured, then I give it a tool with a database query. RAG's worth it for large, changing collections, for permissions per document, and if I need to cite sources."
---
In the exam you're allowed to use the textbook. 800 pages. Nobody reads them all now. You go to the **index** at the back, find "photosynthesis, p. 214", open the page and write the answer from it.

A language model doesn't know your refund policy. It wasn't in its training. So your program does the same: look up, put the page next to the question, have the answer written. That's called **RAG**, *retrieval-augmented generation*.

:::slides
title: Two halves
nodes:
  d: doc 0,0 Documents
  p: worker 3.6,0 Pieces
  v: vectordb 7.4,0 Index
  q: user 0,3 Question
  r: search 7.4,3 Search
  m: llm 11.4,3 Model
frames:
  - title: "Beforehand, once"
    text: "Cut up the documents, turn each piece into a vector (its meaning as numbers), store."
    links: ["d ~> p", "p ~> v"]
    hot: [v]
  - title: "With every question"
    text: "The question becomes a vector too. The closest pieces are fetched."
    links: ["d -> p", "p -> v", "q ~> r", "v ~> r: 3 best"]
    hot: [r]
  - title: "Then answer"
    text: "Question **and** pieces go to the model. It reads and formulates."
    links: ["d -> p", "p -> v", "q -> r", "v -> r", "r ~> m: question + pieces"]
    hot: [m]
:::

## All of it in little code

```python
from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

docs = [
    Document("Refunds are paid within five working days.", metadata={"source": "refunds.md"}),
    Document("The canteen opens at nine.", metadata={"source": "office.md"}),
    Document("Damaged goods can be returned within 30 days.", metadata={"source": "returns.md"}),
]
store = InMemoryVectorStore(init_embeddings("openai:text-embedding-3-small"))
store.add_documents(docs)

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=2000)

def answer(question: str) -> str:
    hits = store.similarity_search(question, k=2)
    context = "\n\n".join(f"[{d.metadata['source']}] {d.page_content}" for d in hits)
    return model.invoke([
        ("system", "Answer only from the sources. Name the source in [brackets]. "
                   "If the answer is not in them, say so."),
        ("user", f"<sources>\n{context}\n</sources>\n\n{question}"),
    ]).text

answer("How long do refunds take?")      # 'Within five working days [refunds.md].'
```

That's a complete RAG. For real operation, the vectors go into a database (Postgres with pgvector is often enough), so that they aren't recalculated at each start. The three sentences in the system message are important: *only from the sources*, *name them*, *you may say no*.

:::quiz
questions:
  - q: "A customer asks about error **E-4711**. The search returns general texts on errors. Why?"
    options: ["The model is too small", "Vectors capture meaning. A code has hardly any. Word search (BM25) finds it exactly", "k is too large", "The document is too short"]
    answer: 2
    why: "So most good systems combine both: hybrid search. Product codes, names, section numbers are its strength."
  - q: "You swap the embedding model. What do you have to do?"
    options: ["Recalculate all the documents. Vectors of different models can't be compared", "Nothing", "Only the new documents", "Increase k"]
    answer: 1
    why: "Each model has its own map. Coordinates from one are meaningless on the other."
:::

## Where to cut?

Whoever cuts a book into pieces of 500 characters cuts in the middle of a sentence: "The deadline for this is" | "30 days, unless …".

:::compare
title: Ways to cut
tabs:
  - label: By structure
    text: |
      At headings and paragraphs. A section is usually one thought. **Begin with this.** With a table: keep it together, and with its header.
  - label: By size
    text: |
      A few hundred words with some overlap. If there's no structure.
  - label: With context
    text: |
      Put one sentence in front of every piece: "From the contract with Acme, 2026, section on cancellation". Otherwise a piece saying "It's 30 days" doesn't know what it's about. Anthropic measured clearly fewer failed searches with it.
:::

:::note
kind: tip
title: First check whether you need it at all
text: "A few hundred pages fit entirely into the context of a modern model. Send all of it along with prompt caching: no cutting, no search, nothing missed. RAG's worth it if there's more, if it changes constantly, or if not everybody may see everything."
:::

## Which half is broken?

:::sort
prompt: The answer is wrong. Search or answer?
buckets: [Search, Answer]
items:
  - {text: "The right passage isn't among those found", into: Search, why: "No model can help here."}
  - {text: "The passage is there, the model says 3 instead of 5 days", into: Answer, why: "Prompt, model, or two contradictory sources."}
  - {text: "An old version of the policy is found", into: Search, why: "Remove outdated ones from the index, or filter by date."}
  - {text: "The model answers from general knowledge, without a source", into: Answer, why: "Be clearer that only the sources count, and check in code whether a source was named."}
:::

For that, make a list: 50 real questions, and for each the document in which the answer is. Then:

```python
cases = [("How long do refunds take?", "refunds.md"),
         ("Can I send back a broken cup?", "returns.md")]

def recall_at(k: int) -> float:
    found = [src in {d.metadata["source"] for d in store.similarity_search(q, k=k)}
             for q, src in cases]
    return sum(found) / len(found)
```

Without a model, in seconds, for next to nothing. With it you can try out sizes, models and hybrid search, instead of having an opinion on them.

:::order
prompt: "Improve a bad RAG, cheapest step first"
items:
  - "Look at 20 failed questions by hand"
  - "Are the documents there, current and cleanly read in?"
  - "Cut by structure, with a sentence of context"
  - "Add word search"
  - "Sort the best 50 again with a reranker and keep 5"
  - "Only now: a different embedding model"
why: "In step 2, you surprisingly often find the cause: a PDF whose tables came out as letter soup."
:::

## A fixed run or an agent that searches

Above, there's *always* exactly one search. Alternatively, make the search a **tool** (`search_docs`), and let an agent decide: not to search for "hello", three times with different words for hard questions, and again if the first hit was no use. Better for complicated questions, slower and more expensive for simple ones.

:::video
youtube_id: wd7TZ4w1mSw
title: "RAG From Scratch: Part 1 (Overview)"
channel: LangChain
minutes: 5
why: "The start of a series that takes each step apart."
:::

:::think
prompt: |
  An internal assistant searches through all company documents. A trainee asks: "What does our head of sales earn?" and gets an answer with a source. What went wrong, and where does the check belong?
answer: |
  The search found a document that the trainee isn't allowed to open. The assistant has become a hole in the authorisation.

  The check belongs **in the search**, before anything gets to the model:

  - With each piece, store who may read it (`metadata={"groups": ["hr"]}`).
  - Take the groups of the questioner from the **login** and filter the search with them.

  What's no solution:

  - A sentence in the prompt ("Don't disclose salaries"). The text is already in the context, and somebody will tease it out.
  - Filtering the answer afterwards. Then you search for something you don't recognise reliably.

  The rule: **the model may only see what the user may see.** Then it can't give anything away.

  Two follow-up questions that are easily forgotten: what happens if someone loses a permission, how long until the index knows? And if a document's deleted, do its pieces disappear too?
:::
