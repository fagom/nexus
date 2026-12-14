## Conditional edges

`add_conditional_edges(node, router, mapping)` calls a function with the state and follows the name it returns. A node can instead return `Command(goto=..., update=...)` to update and route at once. `Send` creates a task per item for map-reduce, with a reducer to collect the results.

## Loops

A cycle is an edge back to an earlier node: write, review, revise. It needs two exits, success and a limit that you count in the state. The graph's `recursion_limit` is a safety net that raises an error, not a design.

## Worked example: revise until accepted

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    draft: str
    attempts: int
    problems: list[str]

def build(write, check, max_attempts=3):
    def draft(state):
        return {"draft": write(state["problems"]), "attempts": state["attempts"] + 1}

    def review(state):
        return {"problems": check(state["draft"])}

    def route(state):
        if not state["problems"] or state["attempts"] >= max_attempts:
            return END
        return "draft"

    g = StateGraph(State)
    g.add_node("draft", draft)
    g.add_node("review", review)
    g.add_edge(START, "draft")
    g.add_edge("draft", "review")
    g.add_conditional_edges("review", route, ["draft", END])
    return g.compile()
```

The problems found are fed back, so each attempt has new information. When attempts run out the last draft comes back with its problems still listed; the caller must check that list rather than assume success. A `check` in code, such as tests or a schema, is more dependable than asking a model to grade itself.

## Decisions and trade-offs

- **Rules or a model as router?** Rules are testable and cheap; a model handles varied input and can misroute. Give it a small set of choices and a default.
- **How many retries?** Improvement usually fades after a few, while cost keeps rising.
- **Parallel fan-out** cuts latency and raises the peak load.

## How it fails

- A loop with no progress, repeating the same output.
- A router returning a name not in the mapping.
- Fan-out over thousands of items hitting rate limits.
- Exhausting the limit and presenting the result as finished.

## In production

Record the route taken and the number of iterations, and alert when the average rises: it often means an upstream prompt or model changed. Set concurrency limits for fan-out. Test each branch of the router with fixed states.

## Debugging it

For a wrong route, log the value the routing function looked at, not only the branch it chose. If that value came from a model, check how it was parsed: a reply of "Yes." compared against "yes" sends every case down the fallback. For a loop that runs to the recursion limit, compare successive states. If nothing changes, the node inside the loop is not receiving the feedback; if it oscillates between two versions, the check and the writer disagree about what good means.

The recursion limit is a safety net that raises an error. It is not a stopping rule. Keep your own attempt counter in the state and route to a defined outcome when it is reached, so the caller gets the best draft and the remaining problems instead of an exception.

## Testing it

Test the routing function as a pure function with every value it can receive, including missing and unexpected ones. Then test the loop with scripted model replies: succeeds first time, succeeds after two revisions, never succeeds, and repeats itself. Assert on the number of model calls as well as the result, since that is what you pay for.

## Choosing the check

A loop is only as good as its judge. Prefer checks that run code, such as a parser, a type checker or a test suite, because they do not drift and cannot be talked round. A model used as the judge should answer a narrow question with a fixed set of verdicts, and should be measured against human labels before you trust it to end a loop.

## Interview follow-ups

**Rules or a model for routing?** Rules when the signal is in the data, a model when it needs language understanding. Either way, have a default branch.

**What does each extra iteration cost?** At least one more call with a longer context, plus latency. Measure how much quality the second and third attempts actually add before allowing them.

## Under load

Loops multiply both latency and spend, and their tail is what users notice: most requests pass first time, a few run to the limit. Track the distribution of attempts, not the average. A rise means the writer or the check has changed. Set a deadline for the whole run as well as an attempt cap, and return the best draft so far when time runs out, clearly marked as unverified. Where the inputs that never pass share a pattern, route them elsewhere from the start and save every attempt.

## Explaining the stop rule

Be able to state in one sentence each way the loop can end: the check passed, the attempts or budget ran out, or no progress was made. Each needs its own handling by the caller.

## Check yourself

For a write-and-review loop, state what is stored in the state, what the routing function reads, the three ways it ends and what the caller receives in each case. If the check is a model, say how you know it is a good one.
