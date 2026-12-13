# %% [lab] 30 | Memory per thread
# %%
import nexus_lab
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

model = nexus_lab.model(lambda messages: f"I have seen {sum(m.type == 'human' for m in messages)} of your messages.")

def chat(s: MessagesState):
    return {"messages": [model.invoke(s["messages"])]}

def build(checkpointer=None):
    g = StateGraph(MessagesState)
    g.add_node("chat", chat)
    g.add_edge(START, "chat")
    return g.compile(checkpointer=checkpointer)

app = build(InMemorySaver())
a = {"configurable": {"thread_id": "a"}}
app.invoke({"messages": [("user", "hi")]}, a)
app.invoke({"messages": [("user", "again")]}, a)["messages"][-1].content
# %% [task] Answer per thread
# Write `say(app, thread, text) -> str` that sends one user message on that thread and returns the reply,
# and `turns(app, thread) -> int` giving how many human messages the thread has saved.
# %% [starter]
def say(app, thread, text):
    return ""

def turns(app, thread):
    return 0
# %% [solution]
def say(app, thread, text):
    out = app.invoke({"messages": [("user", text)]}, {"configurable": {"thread_id": thread}})
    return out["messages"][-1].content

def turns(app, thread):
    state = app.get_state({"configurable": {"thread_id": thread}})
    return sum(m.type == "human" for m in state.values.get("messages", []))
# %% [check]
fresh = build(InMemorySaver())
assert say(fresh, "x", "one").startswith("I have seen 1")
assert say(fresh, "x", "two").startswith("I have seen 2"), "The thread should remember"
assert say(fresh, "y", "one").startswith("I have seen 1"), "Threads are separate"
assert (turns(fresh, "x"), turns(fresh, "y"), turns(fresh, "z")) == (2, 1, 0)
