## The agent loop

`create_agent(model, tools, system_prompt=...)` builds a graph: call the model, run any requested tools, append the results, repeat until the model replies without a tool call. The number of steps is decided at run time, so cost and latency are variable.

## Middleware

Middleware runs around the model and tool calls. It is the place for logging, retries, limits, redaction, summarising history and pausing for approval. LangChain ships several, including call limits and human-in-the-loop, and `wrap_tool_call` writes your own.

## Worked example: a tool guard

```python
from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage

def tool_budget(max_calls: int):
    used = {"n": 0}

    @wrap_tool_call
    def guard(request, handler):
        used["n"] += 1
        call = request.tool_call
        if used["n"] > max_calls:
            return ToolMessage("Tool budget used up. Answer with what you have.",
                               tool_call_id=call["id"])
        try:
            return handler(request)
        except Exception as e:
            return ToolMessage(f"{call['name']} failed: {type(e).__name__}",
                               tool_call_id=call["id"], status="error")

    return guard
```

Each tool call needs a matching tool message, so a refusal is returned as one rather than raised. The model can then finish politely. Only the error type is shown, because messages can contain internal details. This counter belongs to one agent instance; a shared service needs a per-request count, which the built-in limit middleware handles.

## Decisions and trade-offs

- **Agent or fixed workflow?** If the steps are known, code them: cheaper, testable and predictable. Use an agent when the path depends on what is found.
- **Autonomy or approval?** Approve irreversible actions; let reads run.
- **Many tools or several agents?**

## How it fails

- Loops that repeat a failing call until a limit or the bill stops them.
- Claiming success although a tool failed.
- Context filling with tool output.
- Injection through retrieved content leading to a harmful call.

## In production

Cap model calls, tool calls, tokens and wall-clock time per request. Trace every step so a failure can be replayed. Evaluate on task outcomes rather than wording, including cases where the right answer is to refuse. Release new tools behind a flag and watch what the agent does with them.

## Debugging it

Read one failing run from start to end as a transcript: what the model saw, which tool it asked for, what came back, and what it did next. The fault is usually visible at one step, and it is often not the last one. A tool that returned an empty list five steps earlier can be why the agent later invents data. Note how large the history had become at that step, since early instructions lose weight in a very long context.

If the agent stops too early, check what you told it "done" means. If it never stops, check whether any step can return new information.

## Testing it

Drive the loop with a scripted model that requests exactly the calls you want to test. That makes it possible to assert that the step limit holds, that a failing tool is reported and survived, that middleware blocks what it should, and that an approval is required where intended. None of these need a real model.

Then evaluate whole tasks with a real one. Score the outcome (was the ticket resolved, do the tests pass) and also the path: number of steps, tokens, and any forbidden action attempted. Two agents with the same success rate can differ widely in cost.

## Interview follow-ups

**When should this not be an agent?** When the steps are known in advance. A fixed pipeline with one model call in the right place is cheaper, faster and easier to test.

**Where does a safety rule belong?** In code around the tool call, such as middleware or the tool itself. A sentence in the system prompt is a request.

**What happens if the process dies mid-run?** Without saved state the work is lost and side effects may be repeated. Persist state per step and make side effects idempotent.

**How do you cap spend?** Count tokens and calls inside the loop and end the run when the budget is gone, returning what was done and what was not.

## Under load

One user request can become dozens of model calls, so capacity planning has to be done in steps and tokens, not requests. Long runs do not belong inside a web request: put them on a queue, save progress, and let the client follow along and cancel. Limit concurrent runs per user so one person cannot take the whole provider quota. Order middleware deliberately, because each layer sees what the previous ones did; redaction must run before logging, and limits before the call they limit.

## Explaining it to a team

Write down which actions the agent may take alone, which need approval and which it can never do. That list is easier to review than a prompt, and it is what you test.

## Check yourself

Describe what happens in your design when a tool fails twice, when the model asks for a tool that does not exist, when the step limit is reached and when the user closes the browser. Each should have a defined outcome that you have tested.
