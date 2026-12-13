# %% [lab] 30 | A researcher on call
# %%
import nexus_lab
from deepagents import create_deep_agent

def script(messages):
    if "You research" in str(messages[0].content):
        return "Found: p99 latency is 420 ms."
    if messages[-1].type == "tool":
        return f"Report: {messages[-1].content}"
    return {"tool": "task", "args": {"description": "Find the p99 latency.", "subagent_type": "researcher"}}

researcher = {"name": "researcher", "description": "Looks up facts.", "system_prompt": "You research."}
agent = create_deep_agent(model=nexus_lab.model(script), subagents=[researcher])
for m in agent.invoke({"messages": [("user", "How slow are we? Internal ref 991.")]})["messages"]:
    print(f"{m.type:6} {m.content}")
# %% [task] Two specialists
# Write `specialists()` returning two subagent dicts named `"researcher"` and `"reviewer"`, each with a
# description and a system prompt. The reviewer's prompt must start with `"You review"`.
# %% [starter]
def specialists():
    return []
# %% [solution]
def specialists():
    return [
        {"name": "researcher", "description": "Looks up facts.", "system_prompt": "You research."},
        {"name": "reviewer", "description": "Checks a draft for mistakes.", "system_prompt": "You review drafts."},
    ]
# %% [check]
subs = specialists()
assert [s["name"] for s in subs] == ["researcher", "reviewer"]
seen = {}
def script2(messages):
    system = str(messages[0].content)
    if "You review" in system:
        seen["reviewer"] = [m.content for m in messages if m.type == "human"]
        return "Looks right."
    if messages[-1].type == "tool":
        return messages[-1].content
    return {"tool": "task", "args": {"description": "Review: 2+2=4", "subagent_type": "reviewer"}}
out = create_deep_agent(model=nexus_lab.model(script2), subagents=subs).invoke(
    {"messages": [("user", "secret-77: check my maths")]})
assert out["messages"][-1].content == "Looks right."
assert "secret-77" not in str(seen["reviewer"]), "The subagent sees only the brief, not your conversation"
