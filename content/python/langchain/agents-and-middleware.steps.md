## 1
### Agent: model plus tools

Think of a **shop manager who hires an assistant**. You don't script every move. You say, "Find out whether Ada's order shipped and tell her," and the assistant decides: *look up the order* (a tool), *read the result*, perhaps *look up the courier* (another tool), then *write the reply*. The number of steps isn't fixed in advance: it depends on what each lookup shows. An **agent** is that assistant: a **model that is given tools and runs in a loop**, deciding at each step whether to call a tool or to answer, until the task is done. The previous lesson showed the loop written by hand; `create_agent` is the packaged, tested version.

The caption: *"`create_agent(model, tools, system_prompt=...)`"*. The picture shows one box: `request`.

### The agent loop

```
request ─▶ [model] ──▶ has tool calls? ──yes─▶ run the tools ─▶ append results ─┐
              ▲                                                                  │
              └──────────────────────────────────────────────────────────────────┘
                          no ─▶ final answer ─▶ return
```

Each pass through the loop is one **step**: one model call, plus zero or more tool executions. The model sees the whole transcript so far (the question, its earlier tool requests, and the results), so each step builds on the last. The loop ends when the model replies **without tool calls**.

### Building one

```python
from langchain.agents import create_agent
from langchain_core.tools import tool

@tool
def lookup(user: str) -> str:
    """Return a user's email address."""
    return f"{user}@example.com"

agent = create_agent(model, [lookup], system_prompt="Be brief.")

state = agent.invoke({"messages": [{"role": "user", "content": "Ada's email?"}]})
print([m.type for m in state["messages"]])        # ['human', 'ai', 'tool', 'ai']
print(state["messages"][-1].content)              # Ada's address is ada@example.com.
```

(In the labs `model` is `nexus_lab.model([{"tool": "lookup", "args": {"user": "ada"}}, "Ada's address is ada@example.com."])`, a scripted model that first requests the tool and then answers, so the run is repeatable. With a real model, wording will vary.)

What came back is the **state**, a dictionary whose `messages` list is the full transcript, here four messages:

| # | Type | What it is |
|---|---|---|
| 1 | `human` | "Ada's email?" |
| 2 | `ai` | A request: call `lookup` with `user="ada"` |
| 3 | `tool` | The result: `ada@example.com` |
| 4 | `ai` | The final answer, written using the result |

That is precisely the loop from the tools lesson, with `create_agent` doing the bookkeeping: calling the model, matching tool names, executing, wrapping results as `ToolMessage`s with the right ids, and stopping. The scripted model was called **twice** (one call per AI message), which is why cost grows with the number of steps.

Under the hood, `create_agent` returns a **LangGraph** compiled graph (a model node, a tools node and the edges between them), which is why the next module can add checkpoints, branching and human pauses to the same idea.

### Arguments you will use

| Argument | Purpose |
|---|---|
| `model` | A chat model object, or a `"provider:model"` string |
| `tools` | A list of tool functions; may be empty |
| `system_prompt` | The standing instructions (persona, rules, "when done, answer concisely") |
| `middleware=[...]` | Hooks around steps: limits, approval, redaction (steps 2 and 3) |
| `response_format` | A schema for a structured final answer (the prompts lesson's idea) |
| `checkpointer` | Saves state per conversation thread, for memory and for pausing (the LangGraph module) |
| `name` | A label used in traces and multi-agent systems |

### Reading a run: streaming steps

`invoke` returns only when everything is done. `stream` lets you watch the steps as they finish:

```python
for event in agent.stream({"messages": [{"role": "user", "content": "Ada's email?"}]}, stream_mode="updates"):
    print(list(event.keys()))
# ['model']     the model asked for the tool
# ['tools']     the tool ran
# ['model']     the model wrote the answer
```

Each event names the node that just ran. That is the structure to expose in a UI ("Looking up Ada... Found. Writing answer...") and to trace.

### Agent or workflow? Decide deliberately

| | Fixed workflow (a chain or graph you wrote) | Agent |
|---|---|---|
| **Path** | Decided by your code | Decided by the model at run time |
| **Cost and latency** | Predictable | Variable: more steps for harder tasks |
| **Testing** | Easy: known steps | Hard: many possible paths |
| **Failure** | Stays within the lines | Can loop, wander, or misuse tools |
| **Best for** | Known procedures: extract → validate → store | Open-ended tasks: research, debugging, "fix this ticket" |

**If you can write the steps down, write them down.** It's cheaper, faster and more reliable. Reach for an agent when the sequence depends on what each step discovers.

### What can go wrong with a loop that decides for itself

| Failure | Example |
|---|---|
| **Endless loops** | Retrying a failing call, or calling the same tool with the same arguments again and again |
| **Wrong tool or arguments** | Deleting instead of archiving |
| **Runaway cost** | 40 steps on a question that needed 3 |
| **Claiming success after a tool failed** | "I have refunded the customer" when the call errored |
| **Context bloat** | Huge tool outputs crowd out the instructions; the model loses the thread |
| **Prompt injection through results** | A web page or email that tells the agent to do something |
| **Acting beyond the user's authority** | A tool running with an all-powerful credential |

The next two steps give you the control points, **middleware**, that deal with these in *code* rather than in hopeful prompt wording.

### Reading the diagram

One box: `request`. **The request enters at the left; from here the agent, not your code, decides how many steps happen before an answer comes back, which is exactly why the later boxes are guards.** Say what the four messages in the finished run are, in order.

### What an interviewer will push on

*"What is an agent, in LangChain terms?"* "A model with tools running in a loop: call the model, if it requests tools execute them and append the results as tool messages, repeat until it answers without tool calls; `create_agent` packages this as a LangGraph graph, and the number of steps is decided by the model at run time."

*"When would you not use an agent?"* "When the steps are known in advance: a fixed chain or graph is cheaper, faster, easier to test and more predictable, and I'd only use an agent where the path genuinely depends on intermediate results, and then with limits and approvals."

> **New words**
> - **Agent:** a model with tools in a loop.
> - **`create_agent`:** LangChain's function that builds one.
> - **Step:** one model call plus the tool runs that follow.
> - **State:** the data carried through a run (the messages).
> - **System prompt:** standing instructions for the agent.
> - **Stream mode `updates`:** emits an event per finished node.
> - **Workflow:** a fixed, code-defined sequence of steps.
> - **Context bloat:** history growing until it crowds out what matters.

### Check yourself

**1. How many messages does the finished lookup run contain, and what are their types?**
Four: human, ai (tool request), tool (result), ai (final answer).

**2. When is a fixed workflow better than an agent?**
When the steps are known in advance, because it's cheaper, faster and more predictable.

## 2
### Hooks: around each step

The caption: *"`before_model`, `after_model`, `wrap_model_call`, `wrap_tool_call`."* The picture adds `agent` and `middleware`: `request → agent → middleware`.

### What middleware is

Think of an **airport journey**. Check-in, security screening, immigration and boarding are *checkpoints* around the flight. The passenger (the agent) still does the travelling, but at each checkpoint something can be inspected, stopped, logged or modified. **Middleware** in LangChain is a set of such checkpoints around the agent's steps: pieces of **your code that run before and after each model call and around each tool call**, so you can add behaviour without touching the agent's prompt or tools.

Typical jobs: logging and tracing, limiting calls, retrying, redacting personal data, summarising a long history, picking a cheaper model for easy steps, pausing for human approval, blocking dangerous tool calls.

### The four hooks

| Hook | Runs | Can |
|---|---|---|
| **`before_model`** | Just before each model call | Inspect or edit the state (trim history, add context), or end the run early |
| **`after_model`** | Just after each model reply | Inspect or edit the reply (check it, redact it, stop on a bad tool call) |
| **`wrap_model_call`** | **Around** the model call | Change the request (model, tools, prompt), retry, fall back, short-circuit |
| **`wrap_tool_call`** | **Around** each tool execution | Block, rewrite, retry or time-limit a call; return your own `ToolMessage` |

"Before/after" hooks see the state at a point; "wrap" hooks surround the call and decide whether and how it happens: they receive a `handler` that performs the real call.

```python
from langchain.agents.middleware import before_model, after_model, wrap_model_call, wrap_tool_call

log = []

@before_model
def b(state, runtime):
    log.append("before_model")
    return None                       # None = no change to the state

@after_model
def a(state, runtime):
    log.append("after_model")
    return None

@wrap_model_call
def wm(request, handler):
    log.append("model_call")
    return handler(request)           # run the real model call

@wrap_tool_call
def wt(request, handler):
    log.append("tool:" + request.tool_call["name"])
    return handler(request)           # run the real tool

agent = create_agent(model, [lookup], middleware=[b, a, wt, wm])
agent.invoke({"messages": [{"role": "user", "content": "Ada's email?"}]})
print(log)
# ['before_model', 'model_call', 'after_model', 'tool:lookup', 'before_model', 'model_call', 'after_model']
```

Read the log as the two steps of the run: step one: before → model → after, then the tool runs; step two (the final answer): before → model → after. The hooks fire **on every step**, not once per run, so a counter inside `before_model` counts model calls, and a check in `wrap_tool_call` sees every tool request.

Two shapes for writing them: the **decorator** form above for a single hook, and a **class** (`AgentMiddleware`) when one piece needs several hooks and shared state (a rate limiter that records in `before_model` and checks in `wrap_tool_call`). A list of middleware runs in order; the first listed is the outermost.

### What a hook receives and can return

| Hook | Receives | Returns |
|---|---|---|
| `before_model(state, runtime)` | The state (with `messages`) and the runtime | `None`, or a dict of state updates; may also request a jump to the end |
| `after_model(state, runtime)` | The same, after the reply | `None` or updates |
| `wrap_model_call(request, handler)` | A request (messages, tools, model settings) and the next handler | The model's response (call `handler(request)` yourself, possibly after changing `request`) |
| `wrap_tool_call(request, handler)` | A request with `.tool_call` (a dict with `name`, `args`, `id`) | A `ToolMessage` (from `handler`, or one you build) |

For tool calls the contract is the one from the tools lesson: **every tool call needs exactly one `ToolMessage` with the matching id**. A `wrap_tool_call` that refuses a call must therefore *return a tool message* (not raise, not return nothing).

### Example: block a forbidden tool

```python
from langchain_core.messages import ToolMessage

@wrap_tool_call
def guard(request, handler):
    if request.tool_call["name"] == "delete_user":
        return ToolMessage("blocked", tool_call_id=request.tool_call["id"])
    return handler(request)
```

Test it with a model that, in one reply, asks to delete a user **and** to look the user up:

```python
agent = create_agent(model, [delete_user, lookup], middleware=[guard])
out = agent.invoke({"messages": [{"role": "user", "content": "x"}]})
print([m.content for m in out["messages"] if m.type == "tool"])      # ['blocked', 'ada@example.com']
```

The deletion function was never executed (the lab asserts that a list the function would append to stays empty), the lookup ran normally, and the model received "blocked" as the result and could explain to the user. This is **enforcement in code**: no wording in the prompt could be argued around, because the model's request never reaches the function.

### Built-in middleware you should know

LangChain ships tested middleware for the common jobs, so you rarely write them from scratch:

| Middleware | Does |
|---|---|
| `ModelCallLimitMiddleware` | Caps model calls per run (and per thread) |
| `ToolCallLimitMiddleware` | Caps tool calls (all tools, or one tool) |
| `HumanInTheLoopMiddleware` | Pauses before chosen tool calls for approval (step 3) |
| `PIIMiddleware` | Detects emails, card numbers and others, then redacts, masks, hashes or blocks them |
| `SummarizationMiddleware` | Summarises older messages when history grows too long |
| `ModelFallbackMiddleware` / `ModelRetryMiddleware` | Backup models; retries with backoff |
| `ToolRetryMiddleware` / `ToolErrorMiddleware` | Retries and uniform handling of tool failures |
| `TodoListMiddleware` | Gives the agent a planning list (the deep-agents module) |
| `ContextEditingMiddleware` | Clears old tool output from the context |
| `LLMToolSelectorMiddleware` | Pre-selects relevant tools when there are many |

Which exist depends on your LangChain version; the lab sandbox pins one version, so check what your installed version exports (`import langchain.agents.middleware as mw; dir(mw)`).

### Where logic belongs

| Put it in… | When |
|---|---|
| **The system prompt** | Style, tone, how to approach the task, soft preferences |
| **The tool description and schema** | When and how to use each tool |
| **Middleware / code** | Anything that **must** hold: limits, permissions, redaction, approval, budgets |

A prompt is a request; middleware is a rule. The next step is about that difference.

### Reading the diagram

Three boxes: `request`, `agent` and `middleware`. **The middleware box sits around the agent's steps rather than after them: it can look at a request before the model sees it, at a reply before tools run, and at each tool call before it executes.** Say in which order the hooks fire during a run that makes one tool call.

### What an interviewer will push on

*"What is agent middleware and why use it?"* "Middleware is code that runs around the agent's model and tool calls through hooks such as before_model, after_model, wrap_model_call and wrap_tool_call, letting me add logging, limits, retries, redaction, summarisation and approvals without changing the prompt or tools; it enforces rules in code instead of hoping the model follows instructions."

*"What must a `wrap_tool_call` return when it refuses a call?"* "A `ToolMessage` carrying the same `tool_call_id`, such as 'blocked', because every tool request needs exactly one result message; raising or returning nothing would leave the transcript invalid."

> **New words**
> - **Middleware:** code wrapped around an agent's steps.
> - **Hook:** a defined point where middleware runs.
> - **`before_model` / `after_model`:** run before / after each model call.
> - **`wrap_model_call` / `wrap_tool_call`:** surround the call, with a `handler`.
> - **Handler:** the function that performs the real call.
> - **Runtime:** context information available to hooks.
> - **Short-circuit:** returning a result without performing the call.
> - **Enforcement in code:** rules the model cannot argue past.

### Check yourself

**1. How often do `before_model` and `after_model` run in a two-step run?**
Twice each, once per step.

**2. What does `handler(request)` do inside `wrap_tool_call`?**
Performs the actual tool execution and returns its `ToolMessage`.

## 3
### Guard: enforce in code

The caption: *"Limits and checks that a model cannot talk its way past."* The picture's last box: `tools`.

### Prompts ask; code decides

You can write "Never delete a user" in a system prompt. Most of the time the model obeys. But "most of the time" is not a security property: a cleverly worded user message, a poisoned document the agent retrieved, or an ordinary reasoning slip can lead it to call `delete_user` anyway. **A rule that must always hold has to be enforced where the model cannot reach**: in the code between the model's request and the real action. That is what guards do, and middleware is where they live.

### Guard 1: limits on runaway loops

An agent that decides its own path can also decide never to stop. Cap everything that costs money or time:

```python
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware

agent = create_agent(
    model, tools,
    middleware=[
        ModelCallLimitMiddleware(run_limit=10, exit_behavior="end"),     # at most 10 model calls per run
        ToolCallLimitMiddleware(run_limit=8),                             # at most 8 tool calls per run
    ],
)
```

Test it with a model that always asks for the tool and never answers (a scripted model with a function that returns a tool call every time):

```python
# a model that asks for the lookup tool on every single step
looper = nexus_lab.model(lambda messages: {"tool": "lookup", "args": {"user": "x"}})
agent = create_agent(looper, [lookup], middleware=[ModelCallLimitMiddleware(run_limit=3, exit_behavior="end")])
out = agent.invoke({"messages": [{"role": "user", "content": "go"}]})
print([m.type for m in out["messages"]][-3:])        # ['ai', 'tool', 'ai']
print(out["messages"][-1].content)                    # Model call limits exceeded: run limit (3/3)
```

After the third model call the middleware stops the run and appends a plain message saying why. With `ToolCallLimitMiddleware`, calls beyond the limit are answered with the tool message `Tool call limit exceeded. Do not make additional tool calls.`, which tells a *sensible* model to stop asking, and the model-call limit is the backstop for the one that doesn't. **Always combine both**: a loop can burn money through model calls alone.

Typical production caps, per request: model calls (5 to 20), tool calls, total tokens, and wall-clock time, plus per-user daily budgets; and alerts when any cap is hit, because hitting a cap is a bug report.

### Guard 2: approval for risky actions (human in the loop)

For actions that are **irreversible or costly** (delete, pay, send, publish), have a person approve first. `HumanInTheLoopMiddleware` **pauses the run** before the chosen tool executes:

```python
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import InMemorySaver

agent = create_agent(
    model, [delete_user, lookup],
    middleware=[HumanInTheLoopMiddleware(interrupt_on={"delete_user": True, "lookup": False})],
    checkpointer=InMemorySaver(),            # required: the paused run must be saved somewhere
)
config = {"configurable": {"thread_id": "t1"}}      # identifies this conversation

result = agent.invoke({"messages": [{"role": "user", "content": "delete ada"}]}, config)
print(list(result.keys()))                           # ['messages', '__interrupt__']
```

Reads (`lookup: False`) run freely; `delete_user: True` stops. The result has an **`__interrupt__`** entry describing what's waiting: the tool name, its arguments and a human-readable description ("Tool execution requires approval: delete_user, Args: {'user': 'ada'}"). Nothing has been deleted. Your application shows this to a reviewer, who decides, and you **resume** the same thread:

```python
from langgraph.types import Command

# approve: the tool runs and the agent finishes
done = agent.invoke(Command(resume={"decisions": [{"type": "approve"}]}), config)
print([m.type for m in done["messages"]])            # ['human', 'ai', 'tool', 'ai']

# or reject, with a reason the model will read
agent.invoke(Command(resume={"decisions": [{"type": "reject", "message": "Not allowed"}]}), config)
```

On rejection the tool never runs; the model receives the rejection as the tool result and answers accordingly (in our test: "I did not delete."). A third decision type lets the reviewer **edit** the arguments before approving. The design points:

- It needs a **checkpointer** and a **thread id**, because the run must survive between "paused" and "approved", maybe hours later, perhaps on another server (the LangGraph checkpoints and human-in-the-loop lessons explain how)
- Approve **by policy**, not by default: reads run, writes above a threshold wait, and the reviewer sees exactly the arguments
- The pause is part of the product: decide who approves, how they're notified, what happens on timeout (usually *do nothing*, never auto-approve)

### Guard 3: argument checks and permissions

Approval is for rare, high-stakes calls. For everything else, validate in `wrap_tool_call`:

```python
@wrap_tool_call
def refund_guard(request, handler):
    call = request.tool_call
    if call["name"] == "refund":
        amount = call["args"].get("amount", 0)
        if amount > 5000:
            return ToolMessage("Refunds above 5000 need a manager. Ask the user to contact support.",
                               tool_call_id=call["id"], status="error")
    return handler(request)
```

and run tools with the **end user's** permissions (pass their identity through the runtime context, never a master credential), so a tool can only touch what that user may touch. The same code that blocks a call here should also be tested like any other code (the scripted-model tests from the tools lesson).

### Guard 4: protect data (redaction)

Personal data you send to a model is data you have shared with a provider, logged in traces, and possibly echoed to other users. `PIIMiddleware` detects patterns (emails, credit cards, IP addresses, URLs and custom ones you define) and applies a strategy: **redact**, **mask**, **hash** or **block**:

```python
from langchain.agents.middleware import PIIMiddleware

agent = create_agent(model, [], middleware=[PIIMiddleware("email", strategy="redact", apply_to_input=True)])
# user types "mail me at ada@example.com"  → the model sees "mail me at [REDACTED_EMAIL]"
```

In our check, a model that echoed what it received replied `seen: mail me at [REDACTED_EMAIL]`: the address never reached the model. Combine with logging that avoids storing raw inputs, and with provider settings for data retention.

### Guard 5: tool errors as information

A tool that crashes shouldn't crash the agent or leak internals. The pattern from the lessons before, as a reusable guard:

```python
@wrap_tool_call
def safe_tools(request, handler):
    try:
        return handler(request)
    except Exception as e:
        log.exception("tool failed: %s", request.tool_call["name"])        # full detail goes to your logs
        return ToolMessage(f"{request.tool_call['name']} failed ({type(e).__name__}). Try something else or say you could not do it.",
                           tool_call_id=request.tool_call["id"], status="error")
```

The model sees only the error type and an instruction, which also nudges it away from **claiming success after a failure**, the most embarrassing agent bug. Prefer to *test* for that claim too: an eval where a tool is rigged to fail and the right behaviour is to say so.

### A per-run budget guard

A reusable closure that combines the idea of limits with a polite refusal, so the model can still wrap up sensibly:

```python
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

One caution: the counter lives in this instance, so it counts across every request the agent serves; for a service handling many users you want a per-request count, which is what the built-in limit middleware tracks. Deciding **where state lives** (per run, per user, per day) is the real design question.

### Layers, not a single wall

| Layer | Examples | Weakness alone |
|---|---|---|
| Prompt | "Never delete users" | Can be argued around |
| Tool design | Read-only tools; narrow arguments | Doesn't cover bad use of allowed tools |
| **Middleware** | Limits, argument checks, approval, redaction | Only as good as the rules you wrote |
| Credentials | Per-user, least privilege | Needs plumbing |
| Observability | Traces, alerts, audit logs | Detects, doesn't prevent |
| Evals | Adversarial and refusal test sets | Samples, not proofs |

Use several; each covers another's gap.

### Testing agents

1. **Scripted model**: deterministic tests of the *loop and guards* (the lab checks that `delete_user` is never executed, that results are `['blocked', 'ada@example.com']`)
2. **Property tests**: whatever the model asks, the cap holds and every call gets a message
3. **Evals on a real model**: task success on a set of scenarios, including those where the right behaviour is to refuse or to say "I couldn't"
4. **Trace review**: read failing runs start to end as a transcript; the fault is usually visible at one step, and often not the last one (a tool that returned an empty list five steps earlier can be why the agent later invents data)
5. **Staged release**: new tools behind a flag, watching what the agent does with them

### The whole answer, in one minute

> "An agent is a model with tools in a loop: `create_agent(model, tools, system_prompt=...)` calls the model, runs any requested tools, appends tool messages and repeats until a reply has no tool calls, with the number of steps decided at run time, so I prefer a fixed workflow when the steps are known. Middleware wraps that loop with hooks, `before_model`, `after_model`, `wrap_model_call` and `wrap_tool_call`, which fire on every step, so I can add logging, retries, redaction and limits without touching prompts. Because a prompt is only a request, anything that must hold is enforced in code: caps on model and tool calls to stop runaway loops, a tool guard that returns a blocking `ToolMessage` for forbidden or out-of-policy calls, human approval via `HumanInTheLoopMiddleware` with a checkpointer and thread id for irreversible actions, PII redaction, per-user credentials, and tool errors converted to safe messages; and I test with scripted models, evals that include refusals, and trace review."

### Reading the diagram

Four boxes: `request`, `agent`, `middleware` and `tools`. **The tools box is last, and the middleware box stands between the agent's request and it: a tool runs only if it passes the checks, which is why the model can ask for anything but can only cause what your code permits.** Say which guard you would add to stop a runaway loop, and which to stop a destructive action.

### What an interviewer will push on

*"How do you make an agent safe to run in production?"* "Layers: least-privilege, per-user tool permissions; narrow, validated tool arguments; middleware that caps model and tool calls, blocks or approval-gates risky tools, redacts PII and turns tool failures into safe messages; observability with traces and alerts; and evals including adversarial and refusal cases. Prompts help but are never the control for anything that must always hold."

*"How does human-in-the-loop approval work technically?"* "The middleware interrupts the run before a flagged tool executes and saves the state with a checkpointer under a thread id; the application shows the pending call to a reviewer and resumes that thread with an approve, edit or reject decision, so the pause can last as long as needed and survive restarts."

> **New words**
> - **Guard:** middleware that enforces a rule in code.
> - **Run limit:** a cap on calls within one run.
> - **Human in the loop:** pausing for a person's decision.
> - **Interrupt / resume:** pause a run, then continue it later.
> - **Checkpointer / thread id:** saved state and the key for a conversation.
> - **Redaction:** replacing sensitive text with a placeholder.
> - **Least privilege:** giving only the permissions needed.
> - **Defence in depth:** several independent layers of protection.

### Check yourself

**1. Why combine a model-call limit with a tool-call limit?**
A loop can burn money through model calls alone, and the model may ignore a tool-limit message.

**2. What two things does a human-approval pause require so the run can resume?**
A checkpointer to save the state and a thread id to identify the conversation.
