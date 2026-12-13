# %% [lab] 30 | From text to data
# %%
import nexus_lab
from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([("system", "You triage {product} tickets."), ("human", "{ticket}")])
prompt.invoke({"product": "Nexus", "ticket": "Login fails"}).messages
# %%
class Ticket(BaseModel):
    category: Literal["bug", "billing", "question"]
    priority: int = Field(ge=1, le=3, description="1 is most urgent")

model = nexus_lab.model([{"tool": "Ticket", "args": {"category": "bug", "priority": 1}}])
model.with_structured_output(Ticket).invoke("Login fails for everyone")
# %% [task] A triage chain
# Write `triage(model, tickets)` that runs `prompt | model.with_structured_output(Ticket)` over all
# tickets with `batch` and returns the tickets with priority 1, as `(text, category)` pairs.
# %% [starter]
def triage(model, tickets):
    return []
# %% [solution]
def triage(model, tickets):
    chain = prompt | model.with_structured_output(Ticket)
    results = chain.batch([{"product": "Nexus", "ticket": t} for t in tickets])
    return [(t, r.category) for t, r in zip(tickets, results) if r.priority == 1]
# %% [check]
def classify(messages):
    text = messages[-1].content
    urgent = "down" in text
    return {"tool": "Ticket", "args": {"category": "bug" if urgent else "question", "priority": 1 if urgent else 3}}
out = triage(nexus_lab.model(classify), ["site is down", "how do I export?", "api down"])
assert out == [("site is down", "bug"), ("api down", "bug")], out
