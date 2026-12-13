# %% [lab] 30 | Build an agent loop, then use one
# An agent is a loop: the model picks a tool, your code runs it, the result goes back to the model,
# until it answers. Write that loop once by hand, then compare it with LangChain and Deep Agents.
#
# The model here is **scripted**, so runs are repeatable. "Run with real model" swaps in yours.
# %% [md]
# Two tools. The docstring and type hints are what the model is told about them.
# %%
from langchain_core.tools import tool

@tool
def search_orders(customer: str) -> str:
    """Find a customer's order ids."""
    return {"ada": "A-100, A-101"}.get(customer.lower(), "none")

@tool
def order_status(order_id: str) -> str:
    """The shipping status of one order."""
    return {"A-100": "delivered", "A-101": "delayed"}.get(order_id, "unknown")

TOOLS = [search_orders, order_status]
[t.name for t in TOOLS]
# %% [task] Write the loop
# Write `run_agent(model, question, max_steps)`:
#
# 1. Start with a `HumanMessage`, and bind the tools to the model.
# 2. Call the model. If the reply has no `tool_calls`, return its text.
# 3. Otherwise run **every** requested tool and append a `ToolMessage` for each, with the matching
#    `tool_call_id`. Then call the model again.
# 4. Stop with the text `"step limit reached"` after `max_steps` model calls.
#
# A tool that does not exist must produce an error message for the model, not crash your loop.
# %% [starter]
from langchain_core.messages import HumanMessage, ToolMessage
import nexus_lab


def run_agent(model, question: str, max_steps: int = 6) -> str:
    bound = model.bind_tools(TOOLS)
    messages = [HumanMessage(question)]
    reply = bound.invoke(messages)  # your loop goes here
    return reply.content


model = nexus_lab.model([
    {"tool": "search_orders", "args": {"customer": "Ada"}},
    {"tool": "order_status", "args": {"order_id": "A-101"}},
    "Ada's order A-101 is delayed.",
])
print(run_agent(model, "Where is Ada's late order?"))
# %% [hint]
# Keep the tools in a dict by name: `{t.name: t for t in TOOLS}`. `tool.invoke(args)` runs one.
# %% [solution]
from langchain_core.messages import HumanMessage, ToolMessage
import nexus_lab


def run_agent(model, question: str, max_steps: int = 6) -> str:
    bound = model.bind_tools(TOOLS)
    by_name = {t.name: t for t in TOOLS}
    messages = [HumanMessage(question)]
    for _ in range(max_steps):
        reply = bound.invoke(messages)
        messages.append(reply)
        if not reply.tool_calls:
            return reply.content
        for call in reply.tool_calls:
            tool_ = by_name.get(call["name"])
            result = tool_.invoke(call["args"]) if tool_ else f"error: no tool named {call['name']}"
            messages.append(ToolMessage(str(result), tool_call_id=call["id"]))
    return "step limit reached"


model = nexus_lab.model([
    {"tool": "search_orders", "args": {"customer": "Ada"}},
    {"tool": "order_status", "args": {"order_id": "A-101"}},
    "Ada's order A-101 is delayed.",
])
print(run_agent(model, "Where is Ada's late order?"))
# %% [check]
seen = []

def final(messages):
    seen.append([m.content for m in messages if m.type == "tool"])
    return "done"

m = nexus_lab.model([[{"tool": "search_orders", "args": {"customer": "ada"}},
                      {"tool": "order_status", "args": {"order_id": "A-101"}}], final])
assert run_agent(m, "q") == "done", "Return the model's text once it stops asking for tools"
assert seen and seen[0] == ["A-100, A-101", "delayed"], f"Every tool call needs its result sent back, got {seen}"
m = nexus_lab.model([{"tool": "refund", "args": {}}, "sorry"])
assert run_agent(m, "q") == "sorry", "An unknown tool should become an error message, not a crash"
m = nexus_lab.model(lambda messages: {"tool": "order_status", "args": {"order_id": "A-100"}})
assert run_agent(m, "q", max_steps=3) == "step limit reached", "Stop after max_steps model calls"
assert m.calls == 3, f"max_steps=3 means exactly 3 model calls, you made {m.calls}"
# %% [md]
# `create_agent` from LangChain is the same loop, built on LangGraph.
# %%
from langchain.agents import create_agent

scripted = nexus_lab.model([
    {"tool": "search_orders", "args": {"customer": "Ada"}},
    {"tool": "order_status", "args": {"order_id": "A-101"}},
    "Ada's order A-101 is delayed.",
])
agent = create_agent(scripted, TOOLS, system_prompt="You help with orders.")
state = agent.invoke({"messages": [{"role": "user", "content": "Where is Ada's late order?"}]})
for m in state["messages"]:
    print(f"{m.type:6} {m.content or [c['name'] for c in m.tool_calls]}")
# %% [md]
# Deep Agents builds on the same loop and adds a virtual file system and subagents. A to-do list
# for planning is one more piece of middleware.
# %%
from deepagents import create_deep_agent
from langchain.agents.middleware import TodoListMiddleware

planner = nexus_lab.model([
    {"tool": "write_todos", "args": {"todos": [{"content": "Find the order", "status": "in_progress"}]}},
    {"tool": "search_orders", "args": {"customer": "Ada"}},
    {"tool": "write_file", "args": {"file_path": "/notes/ada.md", "content": "Orders: A-100, A-101"}},
    "Ada has orders A-100 and A-101.",
])
deep = create_deep_agent(model=planner, tools=TOOLS, system_prompt="You help with orders.",
                         middleware=[TodoListMiddleware()])
state = deep.invoke({"messages": [{"role": "user", "content": "What has Ada ordered?"}]})
print(state["todos"])
print(list(state["files"]))
print(state["messages"][-1].content)
