---
title: The patient file
level: advanced
minutes: 11
summary: "In a hospital every shift writes in the file. If the doctor changes, the next one carries on. Checkpoints do the same for graphs: surviving a crash, continuing conversations, going back in time. And a second memory for what counts beyond a conversation."
outcomes:
  - Save conversations with a checkpointer and thread_id
  - Continue after a crash without repeating everything
  - Tell the memory of a conversation from long-term memory
  - Recognise what mustn't be saved
key_points:
  - After every step the state is saved.
  - "thread_id = which file. Always take it from the login's data, never from the browser unchecked."
  - What was finished isn't repeated. What was half finished is.
  - Checkpointer for one conversation. Store for things that apply across conversations.
  - InMemorySaver is for trying out.
references:
  - {kind: docs, title: "Persistence", url: "https://docs.langchain.com/oss/python/langgraph/persistence", source: LangChain, minutes: 20, why: "Threads, checkpoints, history and store in one place."}
  - {kind: docs, title: "Add memory", url: "https://docs.langchain.com/oss/python/langgraph/add-memory", source: LangChain, minutes: 15, why: "With Postgres, and how to shorten long histories."}
  - {kind: article, title: "Effective context engineering for AI agents", url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic, minutes: 15, why: "What should be in the context, and what's better noted outside."}
interview:
  - q: What's the difference between a checkpointer and a store?
    level: intermediate
    a: "The checkpointer saves the state of one run or conversation after every step, under a thread_id. It's for continuing, pausing and looking back. The store is a key-value store across threads, for example user preferences under a namespace with the user ID, and can search by meaning. In a new conversation the checkpointer's empty, but the store still knows that the user is vegetarian."
  - q: The process crashes in step 5 of 8. What happens on restart?
    level: advanced
    a: "With a persistent checkpointer I call again with the same thread_id and None as the input, and it goes on from the last saved step. Finished nodes aren't repeated. The node that was running at the moment of the crash runs again from the start. So its effects have to be idempotent, for example with an idempotency key for a payment. That's at-least-once, not exactly-once."
---
In hospital, at 6 in the morning, the shift changes. The new doctor doesn't know the patient. They open the **file**: admitted on Monday, fever until yesterday, medicine changed at 22:00. And they carry on from exactly there.

Without the file, everything would begin again: "So, what's the trouble?"

## Save after every step

```python
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import MessagesState, StateGraph, START, END

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=2000)

def talk(state: MessagesState) -> dict:
    return {"messages": [model.invoke(state["messages"])]}

g = StateGraph(MessagesState)
g.add_node(talk)
g.add_edge(START, "talk")
g.add_edge("talk", END)
chat = g.compile(checkpointer=InMemorySaver())

asha = {"configurable": {"thread_id": "asha-1"}}
chat.invoke({"messages": [("user", "My name is Asha.")]}, asha)
r = chat.invoke({"messages": [("user", "What's my name?")]}, asha)
r["messages"][-1].text                       # 'Your name is Asha.'
```

In the second call you only sent the new question. LangGraph fetched the file `asha-1`, appended, called the model with everything, and saved.

With a different `thread_id` it's an empty file: "I don't know your name."

:::slides
title: The file grows
frames:
  - title: "Thread asha-1, after the first call"
    text: "One entry (checkpoint) after every step."
    viz:
      - {type: table, rows: ["1", "2", "3"], cols: [after, messages], cells: [["(input)", 0], [START, 1], [talk, 2]], tones: {"2,1": found}}
  - title: "Second call, the same thread"
    text: "Goes on from 2, not from 0."
    viz:
      - {type: table, rows: ["1", "2", "3", "4", "5", "6"], cols: [after, messages], cells: [["(input)", 0], [START, 1], [talk, 2], ["(input)", 2], [START, 3], [talk, 4]], tones: {"5,1": found, "2,1": active}}
  - title: "Looking back"
    text: "`get_state_history(config)` lists all of them. You can look at each, and even start again from there. Worth gold when searching for errors."
    viz:
      - {type: table, rows: ["1", "2", "3", "4", "5", "6"], cols: [after, messages], cells: [["(input)", 0], [START, 1], [talk, 2], ["(input)", 2], [START, 3], [talk, 4]], tones: {"2,0": active, "2,1": active}}
:::

```python
chat.get_state(asha).values["messages"][0].text       # 'My name is Asha.'
len(list(chat.get_state_history(asha)))               # 6
```

:::note
kind: warning
title: InMemorySaver forgets when it restarts
text: "It lives in the memory of the process. After a restart, or with a second server, everything's gone. In operation: `PostgresSaver` from `langgraph-checkpoint-postgres`. Call `setup()` once, then it's the same code."
:::

## After the crash

:::compare
title: Step 5 of 8, the power fails
tabs:
  - label: Without checkpoints
    text: |
      From the beginning again. The four expensive model calls once more, and the email from step 3 goes out a second time.
  - label: With checkpoints
    text: |
      ```python
      graph.invoke(None, config)      # the same thread, no new input
      ```
      Steps 1 to 4 are in the file. It goes on with step 5.
  - label: The catch
    text: |
      Step 5 was **half finished**. It starts from the top. If the payment had already gone out in it, it goes out twice.

      So: one effect per node, and an idempotency key for the outside world ("payment for order 17, I've already sent you this").
:::

:::quiz
questions:
  - q: "A node calls a model first (30 s) and then sends an email. The crash happens right after sending. What happens on restart?"
    options: ["Nothing, it's finished", "The whole node again: the model is called and the email goes out twice", "Only the email", "The graph starts from scratch"]
    answer: 2
    why: "It's saved after the **node**. Two nodes would be better, and the sending one with an idempotency key."
  - q: "The frontend sends the thread_id along, and your server simply uses it. What's the danger?"
    options: ["None", "It gets slow", "Whoever guesses or changes the ID reads somebody else's conversation", "The ID could be too long"]
    answer: 3
    why: "First check whether this thread belongs to the logged-in user. The thread_id's a file number, not an ID card."
:::

## Two kinds of memory

Asha says in conversation 1: "I'm vegetarian." In conversation 2, a week later, there's a new, empty file. What should last belongs somewhere else:

```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
store.put(("users", "asha"), "diet", {"value": "vegetarian"})
store.get(("users", "asha"), "diet").value          # {'value': 'vegetarian'}
```

:::diagram
title: One file per conversation, one index card per person
nodes:
  u: user 0,1.6 Asha
  t1: doc 5,0 Thread 1 | Monday
  t2: doc 5,3.2 Thread 2 | next week
  s: db 10,1.6 Store | users/asha
links: ["u -> t1", "u -> t2", "t1 -> s: notes", "s -> t2: reads"]
hot: [s]
caption: "Threads don't know about each other. The store is what they have in common."
:::

In nodes and tools you get at it through `runtime.store`, if you pass it with `compile(store=…)`.

:::sort
prompt: Where to?
buckets: [Checkpointer (this conversation), Store (across conversations), Neither]
items:
  - {text: "The history of the chat", into: Checkpointer (this conversation), why: "It belongs to one thread."}
  - {text: "Prefers short answers", into: Store (across conversations), why: "Applies tomorrow too."}
  - {text: "A credit card number the user typed", into: Neither, why: "Mask it before it's saved. Checkpoints contain **everything**, and last a long time."}
  - {text: "Intermediate results of today's research", into: Checkpointer (this conversation), why: "Needed for continuing."}
  - {text: "A 50 MB file", into: Neither, why: "In an object store, in the state only the path. Otherwise it's saved again with every step."}
:::

What a model notes down in the long-term memory should be **little and checked**. A wrongly noted fact ("is vegetarian", it was their sister) from then on spoils every conversation. Show users what's been noted, and let them delete it.

:::order
prompt: "From a prototype to operation"
items:
  - "InMemorySaver for trying out"
  - "PostgresSaver, `setup()` on deployment"
  - "Check the thread_id against the logged-in user"
  - "Mask personal data before saving"
  - "Delete old threads after a deadline"
why: "The last one is easily forgotten. After a year, there are millions of checkpoints full of personal data. That's a legal question too."
:::

:::video
youtube_id: YE6A5d8kNp4
title: "LangGraph: Persistence"
channel: LangChain
minutes: 4
why: "Four minutes: checkpointer in, conversation remembered, and a second thread that knows nothing."
:::

:::think
prompt: |
  You change your graph: the field `notes` is now called `log`, and there's a new node. In the database there are 3,000 conversations that are paused in the old version, some waiting for an approval. What happens when they continue?
answer: |
  The file was written by an old version, and the new one reads it.

  - The old state has `notes`. Your nodes look for `log` → KeyError, or worse, an empty list, and the history seems to be gone.
  - If the conversation was waiting **in** a node that you've renamed or deleted, it can't be continued.

  That's the same problem as with a database: changing the schema while old data exists. And the same solutions:

  1. **Only add.** New fields with a default when reading (`s.get("log", [])`). Don't rename.
  2. **Leave the old nodes** until no thread is waiting in them any more. How many are there? You can query that.
  3. Or a new version next to it: new conversations with graph v2, old ones finish on v1. Write the version into the metadata.

  And test it: save a checkpoint from the old version as a test file, and continue it with the new one. It's the only test that finds this mistake **before** 3,000 customers do.

  Whoever saves state has a promise to the past. That's the price for being able to pause.
:::
