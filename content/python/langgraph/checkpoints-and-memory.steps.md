## 1
### Thread: an id per conversation

Think of a **hospital**. When you visit, the front desk opens a **patient file** with a number. Every later visit, you say your number, and the doctor pulls your file: past diagnoses, medicines, test results. Another patient has another file; the two never mix. Without the file number, every visit starts blind: "Any allergies? Any previous surgery?". A language-model application is exactly like a hospital with amnesia: each call to the model is a fresh visit. **LangGraph's persistence** adds the file system: a **thread** is one patient file (one conversation or one run), identified by a **thread id**; the **checkpointer** is the filing cabinet.

The caption: *"`{"configurable": {"thread_id": "a"}}`"*. The picture shows one box: `turn`.

### Without persistence: no memory

```python
import nexus_lab
from langgraph.graph import StateGraph, START, MessagesState

model = nexus_lab.model(lambda messages: f"I have seen {sum(m.type == 'human' for m in messages)} of your messages.")

def chat(s: MessagesState):
    return {"messages": [model.invoke(s["messages"])]}

def build(checkpointer=None):
    g = StateGraph(MessagesState)
    g.add_node("chat", chat)
    g.add_edge(START, "chat")
    return g.compile(checkpointer=checkpointer)

plain = build()
print(plain.invoke({"messages": [("user", "hi")]})["messages"][-1].content)        # I have seen 1 of your messages.
print(plain.invoke({"messages": [("user", "again")]})["messages"][-1].content)     # I have seen 1 of your messages.
```

(Our scripted stand-in model simply counts how many human messages it was given, which makes memory *visible*.) Both calls answer "1": each `invoke` starts from nothing, just like a model call. The graph itself is stateless between runs; the state exists only **during** a run.

### The thread id turns it on

```python
from langgraph.checkpoint.memory import InMemorySaver

app = build(InMemorySaver())                       # a checkpointer: where saved state lives
a = {"configurable": {"thread_id": "a"}}           # conversation "a"
b = {"configurable": {"thread_id": "b"}}           # conversation "b"

print(app.invoke({"messages": [("user", "hi")]}, a)["messages"][-1].content)           # I have seen 1 of your messages.
print(app.invoke({"messages": [("user", "again")]}, a)["messages"][-1].content)        # I have seen 2 of your messages.
print(app.invoke({"messages": [("user", "new person")]}, b)["messages"][-1].content)   # I have seen 1 of your messages.
```

Conversation `a` remembered its first message, since the second call said `thread_id: "a"` and LangGraph **loaded the saved state**, appended the new input through the reducer, ran the graph, and saved again. Conversation `b` has its own file and starts at 1. **You send only the new message each time**; the saved thread supplies the history. That reverses the pattern from the LangChain lessons, where *you* resent the whole list.

Forgetting the config is an error, not silent amnesia:

```python
app.invoke({"messages": [("user", "x")]})
# ValueError: Checkpointer requires one or more of the following 'configurable' keys: thread_id, ...
```

### What a thread id should be

| Choice | Meaning |
|---|---|
| One id per **conversation** | The usual: a chat session id from your app |
| One id per **user** | One endless conversation per person (the history grows, so trim) |
| One id per **task or run** | A job that may pause and resume |
| Never a shared constant | Everyone would read and write the same file, a privacy bug |

**Treat thread ids as access-controlled.** If a user can guess or supply another person's thread id, they can read or continue that conversation. Generate ids server-side (random UUIDs), and tie each id to its owner in your own database, checking ownership on every request. The thread id is *not* a secret by itself.

### What gets saved

After **every step** (every node, in graph terms: every superstep), LangGraph writes a **checkpoint**: a snapshot of the whole state, which node(s) run next, and some metadata (the step number, where the update came from), under the thread id. The next section shows what that gives you; the next two steps show how to save and look at them.

### Why this design

| Benefit | Because |
|---|---|
| **Memory across turns** | The history is rebuilt from the saved state |
| **Fault tolerance** | If the process crashes at step 4 of 6, the run can resume from the last checkpoint instead of starting over (and re-paying for model calls) |
| **Human-in-the-loop** | A run can pause for hours and resume (the next lesson) |
| **Debugging and "time travel"** | Replay or fork from any earlier checkpoint |
| **Streaming and observability** | Each step is a durable, inspectable record |

### Memory has two scopes

It helps to separate two ideas that both get called "memory":

| | Short-term (thread) memory | Long-term (cross-thread) memory |
|---|---|---|
| What | The state of **one** conversation | Facts that outlive any one conversation: preferences, past decisions |
| Stored in | **Checkpointer**, keyed by thread id | A **store**, keyed by namespace and key |
| Example | "Earlier you asked about refunds" | "This user prefers Hindi and vegetarian options" |
| Step | This lesson, steps 1 to 3 | Step 3 |

### Reading the diagram

One box: `turn`. **Each `invoke` is one turn, and the thread id passed with it is what connects this turn to the turns before it; with the id, the turn begins with the saved history, and without it, with nothing.** Say what must be sent on the second turn when a thread has already saved the first, and what the thread id is compared to in the hospital picture.

### What an interviewer will push on

*"How does LangGraph give a chatbot memory?"* "By compiling the graph with a checkpointer and invoking it with a `thread_id` in the config; the state is saved after every step under that id, so the next call on the same thread starts from the saved messages and I only pass the new input, while other thread ids stay isolated."

*"What are the security considerations of thread ids?"* "They select which saved conversation is loaded, so they must be generated server-side, mapped to an owner and verified on every request; letting a client choose arbitrary ids would let users read or continue other people's conversations."

> **New words**
> - **Thread:** one saved conversation or run.
> - **`thread_id`:** the key selecting a thread's saved state.
> - **Checkpointer:** the component that saves state.
> - **Checkpoint:** a saved snapshot of state after a step.
> - **`config["configurable"]`:** where run-level settings are passed.
> - **Short-term memory:** state within one thread.
> - **Long-term memory:** facts kept across threads.
> - **Stateless:** keeping nothing between runs.

### Check yourself

**1. On the second turn of a saved thread, what do you send?**
Only the new message, plus the same thread id.

**2. Why shouldn't every user share one thread id?**
They would all read and write the same saved conversation, mixing and leaking their data.

## 2
### Save: after every step

The caption: *"`compile(checkpointer=InMemorySaver())`"*. The picture adds `graph` and `checkpointer`: `turn → graph → checkpointer`.

### How saving works

When a graph is compiled with a checkpointer, LangGraph wraps every step with a read and a write:

```
turn arrives with thread_id "a"
   ├─ load the latest checkpoint for "a" (if any) → current state
   ├─ merge the new input into it (via reducers)
   ├─ run the next node(s)
   ├─ save a checkpoint  ◀── after EVERY step
   ├─ ... repeat for each step ...
   └─ return the final state
```

Because a checkpoint follows every step, a crash in the middle loses at most the step in progress, and a person or process can come back to any point.

### Choosing where checkpoints live

The checkpointer is pluggable; the graph code doesn't change:

| Checkpointer | Storage | Use |
|---|---|---|
| `InMemorySaver` | A Python dict in the process | Tests, tutorials, labs; **lost when the process ends** |
| `SqliteSaver` | A SQLite file | Local apps, small single-server tools |
| `PostgresSaver` (and async version) | PostgreSQL | **Production**: durable, shared across several servers |
| Managed platforms | Provided by a hosting service | When you deploy on LangGraph's platform |

```python
# local development
app = g.compile(checkpointer=InMemorySaver())
# production sketch (separate package; connection details come from configuration, never code)
# with PostgresSaver.from_conn_string(DB_URL) as saver: saver.setup(); app = g.compile(checkpointer=saver)
```

`InMemorySaver` is perfect for labs because everything resets with each run, but a real service restarts, scales out and deploys; with an in-memory saver every restart wipes every conversation, and a second server doesn't see the first one's threads. Use a shared database in production.

### What a checkpoint contains

Reading one back with `get_state`:

```python
snapshot = app.get_state(a)
print(type(snapshot).__name__)                       # StateSnapshot
print(len(snapshot.values["messages"]))              # 4      two turns: 2 human + 2 AI messages
print(snapshot.next)                                 # ()     nothing left to run: the run finished
print(list(snapshot.config["configurable"]))         # ['thread_id', 'checkpoint_ns', 'checkpoint_id']
print(snapshot.metadata["step"], snapshot.metadata["source"])     # 4 loop
```

| Field | Meaning |
|---|---|
| `values` | The state dict at that point |
| `next` | Tuple of node names that run next; empty means the run is complete, non-empty means **paused or unfinished** |
| `config` | The thread id and a **`checkpoint_id`** naming this exact snapshot |
| `metadata` | The step number and the source of the write (`input`, `loop`, `update`) |
| `tasks` | Pending work, including any interrupt waiting for input |

### Every step is kept: the history

```python
history = list(app.get_state_history(a))             # newest first
print(len(history))                                  # 6 for our two turns
print([(h.metadata["step"], len(h.values.get("messages", []))) for h in history])
# [(4, 4), (3, 3), (2, 2), (1, 2), (0, 1), (-1, 0)]
```

Read from the bottom (oldest) up: step −1 is the empty start; step 0 holds the first input (1 message); step 1 is after the model replied to the first turn (2 messages). Step 2 is the moment the second turn begins: the new input has been recorded but is not yet merged, so the saved messages still number 2. Step 3 has the merged second human message (3 messages), and step 4 has the model's second reply (4 messages). Each entry is a full snapshot with its own `checkpoint_id`. That's a complete audit trail of the conversation.

### Time travel and forking

Because every checkpoint is addressable, you can:

- **Replay** from an earlier checkpoint: invoke with a config containing that `checkpoint_id` and the graph continues from there ("what if the model had been given the same input again?")
- **Fork**: change the state at an earlier point with `update_state` and run forward to explore a different outcome
- **Debug**: rewind a failed agent run to just before the bad step and try a fix

```python
app.update_state(a, {"messages": [("user", "injected")]})            # write to the thread as if a node had
print(app.get_state(a).values["messages"][-1].content)               # injected
```

`update_state` goes through the same reducers, so a message is *appended*; it creates a new checkpoint (source `update`) rather than rewriting history. It's how a human editor corrects a draft mid-run.

### Resuming after a failure

If a node raises an exception, the run stops and **the checkpoint from before the failing step remains**. After fixing the cause, invoke again on the same thread with `None` as the input, and LangGraph continues from the last good checkpoint, re-running only the unfinished step:

```python
app.invoke(None, {"configurable": {"thread_id": "a"}})     # "continue from where this thread left off"
```

For a graph with five expensive model calls, that avoids repaying the four that succeeded. Two cautions: a step that **partially** completed before the crash may re-run, so side effects need to be **idempotent** (use an idempotency key with payment or email APIs); and node functions must not depend on hidden in-memory state that vanishes at restart.

### Keeping state healthy

| Problem | Remedy |
|---|---|
| **Message history grows without bound** (cost, context limits) | Trim or summarise messages in a node (`trim_messages`, `RemoveMessage`), or use summarisation middleware |
| **Large payloads in state** | Store files in object storage and keep ids in state |
| **Sensitive data in checkpoints** | Checkpoints are a database of conversations: encrypt at rest, restrict access, redact PII, set retention and deletion by thread id |
| **Schema changes** | Old checkpoints have the old state shape; make new keys optional and migrate deliberately |
| **Thread cleanup** | Delete threads for closed conversations and users who ask to be forgotten |

### Reading the diagram

Three boxes: `turn`, `graph` and `checkpointer`. **The graph does the work of each step and the checkpointer writes the result down before the next step starts; the arrow into the checkpointer is repeated after every node, not just at the end of the turn.** Say what `snapshot.next` being empty tells you, and why an in-memory saver is wrong in production.

### What an interviewer will push on

*"What is a checkpoint and when is it written?"* "A snapshot of the full graph state plus the next nodes and metadata, written after every superstep under the thread id; it provides memory across turns, resumption after crashes, pause-and-resume for approvals, and the ability to inspect, replay or fork a run from any earlier point."

*"Which checkpointer would you use in production and why?"* "A database-backed one such as Postgres, because it is durable across restarts and shared by all server instances; the in-memory saver is only for tests since it vanishes on restart and isn't shared."

> **New words**
> - **Checkpoint:** a saved snapshot after a step.
> - **`InMemorySaver` / `SqliteSaver` / `PostgresSaver`:** checkpointer backends.
> - **`StateSnapshot`:** the object returned by `get_state`.
> - **`checkpoint_id`:** names one exact snapshot.
> - **`get_state_history`:** all snapshots of a thread, newest first.
> - **`update_state`:** writes to a thread as if by a node.
> - **Time travel:** replaying or forking from an earlier checkpoint.
> - **Idempotency key:** lets a repeated side effect happen only once.

### Check yourself

**1. What does a non-empty `snapshot.next` mean?**
The run is unfinished or paused; those nodes still have to run.

**2. Why make side effects idempotent in a graph with checkpoints?**
After a crash or resume a step can run again, and an idempotent action doesn't repeat its effect.

## 3
### Recall: inspect and resume

The caption: *"`graph.get_state(config)`"*. The picture's last box: `state`.

### Looking at a thread from outside

A support agent or a developer often needs to see what a conversation looks like *now*, without running anything:

```python
def turns(app, thread):
    state = app.get_state({"configurable": {"thread_id": thread}})
    return sum(m.type == "human" for m in state.values.get("messages", []))

print(turns(app, "a"), turns(app, "b"), turns(app, "z"))     # 2 1 0
```

`get_state` returns a snapshot even for an unknown thread (`z`), whose `values` is simply empty, so `.get("messages", [])` keeps the code from failing. Typical uses: show the history when a user reopens a chat, let an admin audit a conversation, check whether a thread is waiting for approval (`state.next` and `state.tasks`), or pick up a run in another process.

**Resuming a conversation after a restart** is then trivial in a real deployment: a new process connects to the same database, the user's request carries their thread id, and `invoke` loads the saved state. No special "resume" code is written for ordinary chat.

### Memory inside the state: trimming and summarising

A thread's `messages` grows with every turn, and so does the cost of each model call. The graph itself should manage this:

```python
from langchain_core.messages import RemoveMessage, trim_messages

def trim(s: MessagesState):
    keep = trim_messages(s["messages"], max_tokens=20, token_counter=len,
                         strategy="last", include_system=True, start_on="human")
    keep_ids = {m.id for m in keep}
    return {"messages": [RemoveMessage(id=m.id) for m in s["messages"] if m.id not in keep_ids]}
```

A `RemoveMessage` with an id makes the `add_messages` reducer **delete** that message from state (the by-id behaviour from the state-graphs lesson). More advanced: when history exceeds a limit, summarise the oldest part with a model call, store the summary as a system message, and delete the originals, so recent turns stay verbatim and old ones become a short summary. The agent middleware `SummarizationMiddleware` does this for you.

### Long-term memory: the store

A thread remembers one conversation. To remember *across* conversations, such as "Ada prefers answers in Hindi", use a **store**: a key-value database organised by namespaces.

```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
store.put(("users", "ada"), "prefs", {"lang": "hi"})            # namespace, key, value (a dict)

item = store.get(("users", "ada"), "prefs")
print(item.value)                                                # {'lang': 'hi'}
print([i.key for i in store.search(("users", "ada"))])           # ['prefs']
```

| Concept | Meaning |
|---|---|
| **Namespace** | A tuple, like a folder path: `("users", "ada")` or `(user_id, "memories")` |
| **Key** | The name within a namespace |
| **Value** | A JSON-like dict |
| **`search`** | Lists items in a namespace, and with an embedding model configured can do **semantic search** over memories |

Give the graph the store at compile time and nodes can request it:

```python
def greet(s, *, store):                              # LangGraph injects the store
    prefs = store.get(("users", "ada"), "prefs")
    return {"n": 1 if prefs else 0}

app2 = StateGraph(C).add_node("greet", greet) ...    # then:  .compile(checkpointer=..., store=store)
```

(In a real app the namespace comes from the signed-in user's id, taken from the request's config, never from text the model produced.) In production use a database-backed store (the Postgres store), the same way as the checkpointer.

**Kinds of long-term memory**, from simplest to richest:

| Kind | Example | Stored as |
|---|---|---|
| **Profile / preferences** | Language, dietary needs, timezone | One document per user, updated in place |
| **Facts and episodes** | "Refunded order 812 on 4 Jan" | A growing collection, searched when relevant |
| **Procedures / instructions** | Rules the user taught the agent | Text added to the system prompt |

A common pattern: a node (or a background job) **writes** memories after a conversation ("extract any lasting preferences"), and another node **reads** the relevant ones into the prompt at the start of the next. Two risks to design for: **wrong memories** (the model stores a misunderstanding, so let users view and delete memories) and **memory poisoning** (hostile text getting saved as a "fact": validate what is written, and treat memories as untrusted data when reading).

### State, thread, store: which for what?

| Need | Use |
|---|---|
| Values passed between nodes **within a run** | **State** |
| Conversation history; resume after a pause | **Thread** (checkpointer) |
| Facts true for a user **across conversations** | **Store** |
| Large documents or files | Object storage; keep an id in state |
| Caching model calls | A cache (provider or your own), not memory |

### Privacy and retention

Threads and stores are personal data. Decide: what is stored (redact before saving where required), how long (retention by thread age or account), who can read it (access control on the database, ownership checks on thread ids), and how a user's data is deleted (all their threads and store namespaces). Traces in your observability tool contain the same content, so apply the same rules there.

### Testing memory

The lab check is a good template: build a fresh app with `InMemorySaver`, send messages on thread `x` and assert replies show 1 then 2; send on thread `y` and assert the count starts again at 1 (**threads are separate**); and assert `turns` returns `(2, 1, 0)` for `x`, `y` and an unused thread. Add cases for: resuming after a simulated restart (a new app object with the same persistent saver), trimming keeping the system message, and a thread id that does not belong to the caller being refused.

### The whole answer, in one minute

> "A model call is stateless, so LangGraph adds memory by compiling the graph with a checkpointer and invoking it with a `thread_id` in the config. After every step it saves a checkpoint of the whole state, and the next call on that thread loads it, merges only the new input through the reducers and continues, while other thread ids stay separate; I generate ids server-side and check ownership. In-memory savers are for tests, production uses a database-backed one so conversations survive restarts and are shared across servers. `get_state` returns a snapshot with values, next nodes and metadata, `get_state_history` lists every checkpoint, and I can resume after a failure, replay or fork from an earlier checkpoint, and edit state with `update_state`, keeping side effects idempotent. Message history is trimmed or summarised inside the graph, while facts that outlive a conversation go in a namespaced store with read and write nodes, user-visible memories, and retention and deletion policies."

### Reading the diagram

Four boxes: `turn`, `graph`, `checkpointer` and `state`. **The state in the last box is the saved record you can read again at any time with `get_state`; it is what lets a turn tomorrow, in a different process, begin exactly where today's ended.** Say which of state, thread and store you would use to remember a user's language preference across conversations.

### What an interviewer will push on

*"What is the difference between thread memory and a store?"* "Thread memory is the saved state of one conversation, selected by thread id and held by the checkpointer; a store is a separate namespaced key-value database for facts that persist across threads, such as user preferences, which nodes read and write explicitly."

*"How do you keep a long-running conversation from becoming too large or expensive?"* "Trim or summarise the message history inside the graph, deleting old messages with `RemoveMessage` or using summarisation middleware, keep large artefacts out of state, and move durable facts into long-term memory so the thread need not carry them."

> **New words**
> - **`get_state`:** reads a thread's current snapshot.
> - **Store:** namespaced key-value storage across threads.
> - **Namespace:** the folder-like tuple that groups memories.
> - **`RemoveMessage`:** deletes a message by id via the reducer.
> - **Summarisation:** replacing old messages with a short summary.
> - **Semantic search (store):** finding memories by meaning.
> - **Memory poisoning:** hostile text saved as a trusted fact.
> - **Retention policy:** how long saved data is kept.

### Check yourself

**1. What does `get_state` return for a thread id that was never used?**
A snapshot with empty values and no next nodes.

**2. Where would "this user prefers Hindi" be saved so a new conversation can use it?**
In a store, under a namespace for that user.
