## Checkpoints

With a checkpointer, the graph saves its state after each step under a `thread_id`. Invoking again with the same id continues the conversation. This also enables pause and resume, inspection with `get_state`, and going back to an earlier checkpoint to try again.

`InMemorySaver` loses everything when the process ends. A service uses a database-backed saver so any instance can continue any thread.

## Two kinds of memory

The checkpointer holds one thread's history. A store holds facts that outlive threads, such as a user's preferences, keyed by namespace. Long-term memory needs rules: what may be remembered, how it is corrected and how it is deleted.

## Worked example

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, MessagesState

def reply(state: MessagesState):
    said = [m.content for m in state["messages"] if m.type == "human"]
    return {"messages": [("ai", f"You have told me {len(said)} things.")]}

builder = StateGraph(MessagesState)
builder.add_node("reply", reply)
builder.add_edge(START, "reply")
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "user-7:chat-1"}}
graph.invoke({"messages": [("human", "hello")]}, config)
out = graph.invoke({"messages": [("human", "again")]}, config)
```

The second call sends only the new message; the earlier ones come from the checkpoint. A different `thread_id` starts empty.

## Decisions and trade-offs

- **What goes in state?** Everything there is saved at every step.
- **Retention:** keeping all history helps debugging and costs storage and privacy risk.
- **Summarise or keep?** Summaries save tokens and lose detail that may matter later.

## How it fails

- A thread id taken from the client without checking ownership, exposing another user's conversation.
- Two requests on one thread at the same time, interleaving updates.
- Old checkpoints unreadable after the state's shape changed.
- Unbounded growth of history and storage.

## In production

Derive thread ids on the server and authorise each use. Serialise requests per thread, or reject the second. Encrypt and expire stored conversations, and make deletion of a user's data include checkpoints and long-term memory. Monitor checkpoint size.

## Debugging it

"It forgot" almost always means one of three things: no checkpointer was supplied at compile time, a different thread id was used on the next call, or the in-memory saver was lost when the process restarted. "It remembers too much" is the mirror image, usually a thread id reused across conversations or users. Read the saved state for the thread to see which it is; it is faster than guessing from the model's replies.

State history lets you go back to an earlier checkpoint and run again from there, which is useful for reproducing a failure with the exact inputs. Remember that nodes after that point run again, side effects included.

## Testing it

Use the in-memory saver in tests. Assert that two calls on one thread share history, that a second thread sees none of it, and that a run interrupted by an exception resumes from the last completed step without repeating earlier side effects. Add a test that another user cannot read a thread by supplying its id, because the checkpointer only looks up the id and does not know who is asking.

## Two kinds of memory in practice

Thread state answers "where was this conversation". A long-term store answers "what do we know about this person or organisation across conversations". The second needs more care: who may write it, how a wrong entry is corrected, how long it lives, and how it is erased on request. Text that came from a web page or a document should not become a lasting instruction, or one poisoned input influences every later session.

Checkpoints grow with every step. Decide on a retention period before the table becomes large, and summarise or drop old messages so that each new call does not carry the whole past.

## Interview follow-ups

**Why persist after every step?** So a crash or a pause costs one step, not the run.

**What must be true of a saved state?** It can be serialised, it holds no live connections or secrets, and newer code can still read it.

## Under load

Every step writes to the checkpoint store, so it becomes part of your serving path. Size its connection pool, watch write latency and table growth, and back it up if losing a conversation matters. Two requests on one thread at the same time can interleave badly; allow one run per thread and reject or queue the second. Deleting a user's data must cover checkpoints, long-term memory, traces and any copies used for evaluation. Encrypt at rest and keep secrets out of state altogether, since it is written to disk many times.

## Choosing what to remember

Store facts that will change a future answer, with their source and date. Remembering everything costs tokens on each call and surfaces stale or private details at the wrong moment.

## Check yourself

A user asks you to forget them. List every place their words may be: thread checkpoints, the long-term store, traces, logs, evaluation datasets and backups. Then say how each is found by user rather than by thread id, which is the part most designs forget.
