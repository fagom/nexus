# %% [lab] 30 | A first deep agent
# %%
import nexus_lab
from deepagents import create_deep_agent
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

@tool
def get_temperature(city: str) -> int:
    """Current temperature of a city in Celsius."""
    return {"pune": 27, "delhi": 19}.get(city.lower(), 22)

model = nexus_lab.model([{"tool": "get_temperature", "args": {"city": "Pune"}}, "It is 27 C in Pune."])
agent = create_deep_agent(model=model, tools=[get_temperature], system_prompt="You answer briefly.")
for m in agent.invoke({"messages": [("user", "Weather in Pune?")]})["messages"]:
    print(f"{m.type:6} {m.content or [c['name'] for c in m.tool_calls]}")
# %% [task] Put a person in front of email
# Write `build(model, sent)`: a deep agent with a tool `send_email(to: str)` that appends `to` to the list
# `sent`, requiring approval before it runs.
# %% [starter]
def build(model, sent):
    @tool
    def send_email(to: str) -> str:
        """Send an email."""
        sent.append(to)
        return "sent"

    return create_deep_agent(model=model, tools=[send_email])
# %% [hint]
# `interrupt_on` names the tools to pause on, and pausing needs a checkpointer.
# %% [solution]
def build(model, sent):
    @tool
    def send_email(to: str) -> str:
        """Send an email."""
        sent.append(to)
        return "sent"

    return create_deep_agent(model=model, tools=[send_email], interrupt_on={"send_email": True},
                             checkpointer=InMemorySaver())
# %% [check]
cfg = {"configurable": {"thread_id": "1"}}
for decision, want in [("approve", ["a@x.com"]), ("reject", [])]:
    sent = []
    a = build(nexus_lab.model([{"tool": "send_email", "args": {"to": "a@x.com"}}, "done"]), sent)
    paused = a.invoke({"messages": [("user", "mail a@x.com")]}, cfg, version="v2")
    assert paused.interrupts and not sent, "The agent must pause before sending"
    a.invoke(Command(resume={"decisions": [{"type": decision}]}), cfg, version="v2")
    assert sent == want, f"after {decision}: {sent}"
