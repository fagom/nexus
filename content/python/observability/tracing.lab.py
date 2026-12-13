# %% [lab] 30 | See inside an agent
# %%
import nexus_lab
from langchain.agents import create_agent
from langchain_core.tools import tool

tracing = nexus_lab.tracing()

@tool
def stock(sku: str) -> int:
    """Units in stock for a product code."""
    return 7

model = nexus_lab.model([{"tool": "stock", "args": {"sku": "A1"}}, "7 units left."])
create_agent(model, [stock]).invoke({"messages": [("user", "Stock for A1?")]})
print(tracing.tree())
# %% [task] Trace your own step
# Write `retrieve(query)` that opens a span named `"retrieve"` with attributes `"query"` and `"hits"` (the
# number of results), and returns the results.
# %% [starter]
DOCS = ["refund policy", "shipping times", "refund form"]

def retrieve(query):
    return [d for d in DOCS if query in d]
# %% [hint]
# `with tracing.tracer.start_as_current_span("retrieve") as span:` then `span.set_attribute(...)`.
# %% [solution]
DOCS = ["refund policy", "shipping times", "refund form"]

def retrieve(query):
    with tracing.tracer.start_as_current_span("retrieve") as span:
        hits = [d for d in DOCS if query in d]
        span.set_attribute("query", query)
        span.set_attribute("hits", len(hits))
        return hits
# %% [check]
tracing.clear()
assert retrieve("refund") == ["refund policy", "refund form"]
spans = tracing.spans()
assert [s.name for s in spans] == ["retrieve"], [s.name for s in spans]
assert spans[0].attributes["query"] == "refund" and spans[0].attributes["hits"] == 2
