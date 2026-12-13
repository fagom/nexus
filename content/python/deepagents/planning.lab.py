# %% [lab] 25 | Plan, work, check
# %%
import nexus_lab
from deepagents import create_deep_agent
from langchain.agents.middleware import TodoListMiddleware

def todos(*statuses):
    return {"tool": "write_todos", "args": {"todos": [
        {"content": name, "status": s} for name, s in zip(["gather", "analyse", "report"], statuses)]}}

model = nexus_lab.model([todos("in_progress", "pending", "pending"),
                         todos("completed", "completed", "in_progress"), "Draft ready."])
state = create_deep_agent(model=model, middleware=[TodoListMiddleware()]).invoke(
    {"messages": [("user", "Write the report")]})
state["todos"]
# %% [task] Is it really finished?
# Write `open_items(state)` returning the contents of todos that are not completed, and `answer(state)`
# returning the last message's content, or `"unfinished: a, b"` if items are open.
# %% [starter]
def open_items(state):
    return []

def answer(state):
    return state["messages"][-1].content
# %% [solution]
def open_items(state):
    return [t["content"] for t in state.get("todos", []) if t["status"] != "completed"]

def answer(state):
    left = open_items(state)
    return f"unfinished: {', '.join(left)}" if left else state["messages"][-1].content
# %% [check]
assert open_items(state) == ["report"], open_items(state)
assert answer(state) == "unfinished: report"
done = {**state, "todos": [{"content": "x", "status": "completed"}]}
assert answer(done) == "Draft ready." and open_items({"messages": []}) == []
