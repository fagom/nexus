## 1
### Harness: more than a loop

Think of two employees. The first, a **walk-in helper at an enquiry counter**, answers each question from memory and a phone: ask, answer, next. The second, a **project executive**, is given a week-long task such as "prepare the Q3 vendor comparison". They don't answer in one breath. They write a to-do list, keep notes in a folder, ask a colleague to research one part, check in with their boss before spending money, and assemble the result. Both are intelligent; what differs is the **working environment** around them: a list, a folder, colleagues, an approval step.

A plain LangChain agent (the previous module) is the first employee: a model and a tool loop. A **deep agent** is the second: the same loop, but with a **harness** (the environment) already built around it: tools for **planning**, a **file system** for notes, the ability to **delegate** to subagents, and an optional **approval** step. The library is called **`deepagents`**, and its entry point is `create_deep_agent`.

The caption: *"`create_deep_agent` returns a LangGraph graph with tools for files and delegation already attached."* The picture shows one box: `task`.

### Why a plain agent struggles with long tasks

| Problem on a long task | What happens |
|---|---|
| **No plan** | The model decides step by step with no overview; it forgets part of the request or repeats work |
| **Context fills up** | Every tool result stays in the conversation: ten web pages of 5,000 tokens each is 50,000 tokens re-read on every later call |
| **One head for everything** | Research, writing and checking all happen in one growing transcript, so focus drops |
| **No scratch space** | Intermediate results have nowhere to live except the chat |
| **No guard rails** | Anything it can call, it can call at any time |

A deep agent addresses each: a **todo list** (the next lesson) for the plan, **files** for offloading bulky results and keeping notes, **subagents** for isolated work, and **interrupts** for approval. The pattern is the one behind coding assistants and research agents that work for many minutes.

### Building the first one

```python
import nexus_lab
from deepagents import create_deep_agent
from langchain_core.tools import tool

@tool
def get_temperature(city: str) -> int:
    """Current temperature of a city in Celsius."""
    return {"pune": 27, "delhi": 19}.get(city.lower(), 22)

model = nexus_lab.model([{"tool": "get_temperature", "args": {"city": "Pune"}}, "It is 27 C in Pune."])
agent = create_deep_agent(model=model, tools=[get_temperature], system_prompt="You answer briefly.")

state = agent.invoke({"messages": [("user", "Weather in Pune?")]})
for m in state["messages"]:
    print(f"{m.type:6}", m.content or [c["name"] for c in m.tool_calls])
# human  Weather in Pune?
# ai     ['get_temperature']
# tool   27
# ai     It is 27 C in Pune.
```

(In the lab the scripted model first requests the tool and then answers; a real model chooses for itself.) For this easy question the run looks exactly like the plain agent from the previous module: human, ai (tool request), tool (result), ai (answer). The deep agent **didn't use** its extra powers because the task didn't need them. The difference is what was *available*, shown in the result's keys: `['files', 'messages']`. Besides `messages`, the state has a `files` key, the virtual file system (lesson 3), and with planning added there will be `todos` too.

### What the harness gives the model

Listing the tools the model sees in our pinned version:

| Tool | What it does |
|---|---|
| `ls`, `glob`, `grep` | List files, find by name pattern, search inside them |
| `read_file`, `write_file`, `edit_file` | Read (with line ranges), create and change files |
| `delete` | Remove a file |
| `task` | **Delegate** a piece of work to a subagent (lesson 4) |
| `execute` | Run a shell command, **only if** the chosen backend supports it; with the default it returns an error saying so |
| `get_temperature` | **Your** tool, added alongside |
| `write_todos` | The planning tool, which comes from `TodoListMiddleware` (next lesson; the labs add it explicitly) |

Notice the `execute` row. A default deep agent **cannot run commands**: in our check it replied "Execution not available. This agent's backend does not support command execution", which is the right default: shell access is a serious capability that you grant deliberately with a sandboxed backend, never by accident.

### What `create_deep_agent` accepts

Reading its signature in the pinned version gives the full menu:

| Argument | Purpose |
|---|---|
| `model` | The chat model (object or `"provider:name"` string) |
| `tools` | Your own tools, added to the built-in ones |
| `system_prompt` | Your instructions, added to the harness's own built-in guidance |
| `middleware` | Extra middleware (the agents lesson), e.g. `TodoListMiddleware()` |
| `subagents` | Specialists the main agent can delegate to |
| `backend` | Where files live (lesson 3) |
| `permissions` | Rules on which paths may be read or written |
| `interrupt_on` | Tools that need approval first (step 3) |
| `checkpointer`, `store` | Persistence and long-term memory, as in LangGraph |
| `skills`, `memory` | Reusable instructions and remembered facts loaded from files |
| `response_format` | A structured final answer |
| `name`, `cache`, `debug`, `context_schema`, `state_schema` | Labelling, caching, debugging and customised state |

You don't need all of these; start with `model`, `tools` and `system_prompt`, and add the others as the task demands.

### It *is* a LangGraph graph

The returned `agent` is a compiled LangGraph graph, the same as `create_agent` returns. So everything from the LangGraph module applies unchanged: checkpoints and thread ids, `stream` with its modes, interrupts and `Command(resume=...)`, subgraph nesting, tracing. A deep agent isn't a separate runtime; it's a LangGraph agent with a well-chosen set of middleware and tools attached.

### When to use one

| Use a deep agent when | Use a plain agent or chain when |
|---|---|
| The task takes many steps over minutes | A question is answered in one to three steps |
| Intermediate results are large (documents, search results) | Everything fits comfortably in the prompt |
| Parts of the work are independent or specialist | One generalist prompt suffices |
| You need a visible plan and progress | A single answer is all you need |
| Some actions need approval | Every action is read-only |
| Example: "Research three competitors and write a comparison with sources" | Example: "What's the temperature in Pune?" |

More machinery means more cost, more latency and more to evaluate. The honest default is the simplest thing that works; reach for the deep agent when a long task is genuinely failing because it lacks a plan, a notebook or helpers.

### Reading the diagram

One box: `task`. **A deep agent starts like any other: a task arrives. The difference isn't at the door; it's in what happens afterwards, since the agent can plan, keep notes and call on helpers before it replies.** Say which two keys the result's state has in our run, and why `execute` didn't work.

### What an interviewer will push on

*"What is a deep agent and how does it differ from a normal tool-calling agent?"* "It's the same model-and-tools loop, packaged as a LangGraph graph with a harness: a todo list for planning, a virtual file system for notes and offloading large results, a task tool for delegating to isolated subagents, and optional approval interrupts; it targets long, multi-step work where a plain agent loses the plan or drowns in context."

*"Why can't the default deep agent run shell commands?"* "Command execution is a high-risk capability, so the default backend doesn't support it and the `execute` tool returns an error; you grant it by supplying a sandboxed backend that implements it."

> **New words**
> - **Deep agent:** an agent with planning, files and delegation built in.
> - **Harness:** the environment of tools and rules around the model.
> - **`create_deep_agent`:** builds a deep agent as a LangGraph graph.
> - **Built-in tools:** the file tools, `task` and others it comes with.
> - **Backend:** where the agent's files live.
> - **Subagent:** a specialist the main agent delegates to.
> - **`execute`:** a shell tool that needs a suitable backend.
> - **Offloading:** moving bulky content into files.

### Check yourself

**1. Which extra key does the deep agent's state have besides `messages`?**
`files`, the virtual file system (and `todos` once planning is added).

**2. Why does `execute` fail by default?**
The default backend can't run commands, which is a deliberate safety choice.

## 2
### Tools: add your own

The caption: *"Pass functions or tools alongside the built-in ones."* The picture adds `deep agent` and `built-ins`: `task → deep agent → built-ins`.

### Your tools plus the built-ins

The built-ins let the agent manage files and delegate. Your tools connect it to **your world**: databases, APIs, internal services. You pass them in the `tools` list, the same kinds of tools as in the LangChain tools lesson:

```python
from langchain_core.tools import tool

@tool
def get_temperature(city: str) -> int:
    """Current temperature of a city in Celsius."""
    return {"pune": 27, "delhi": 19}.get(city.lower(), 22)

@tool
def get_humidity(city: str) -> int:
    """Relative humidity of a city, in percent."""
    return {"pune": 55, "delhi": 40}.get(city.lower(), 50)

agent = create_deep_agent(model=model, tools=[get_temperature, get_humidity],
                          system_prompt="You answer briefly.")
```

You can pass:

| Form | Example | Notes |
|---|---|---|
| A `@tool` function | `get_temperature` | Schema from type hints and docstring |
| A plain Python function | `def get_temperature(city: str) -> int: ...` | LangChain converts it; its docstring becomes the description |
| A dict or a `BaseTool` object | Tools from MCP servers or third-party packages | Same interface |

Everything the tools lesson taught still applies: **the description and argument names are the interface**, the model reads them to decide when to call; return **short, useful** strings; errors should say what to fix.

### The combined tool list

With one custom tool our check showed the model was offered: `delete`, `edit_file`, `execute`, `get_temperature`, `glob`, `grep`, `ls`, `read_file`, `task`, `write_file`, i.e. nine built-ins plus the custom one. **Your tools share a namespace with the built-ins**, so avoid giving a custom tool a name such as `read_file` or `task`.

Two design consequences of a larger toolbox:

1. **The model has more to choose from.** Models pick well among 5 to 15 well-described tools and worse among 40. If your project needs many tools, give them to **subagents** (lesson 4) so each specialist sees a short list, instead of giving everything to the main agent
2. **The system prompt should explain how to combine them.** "Use `search_orders` to find the order, save long results to a file with `write_file`, and only then summarise" prevents the model from improvising poorly

### The system prompt

`system_prompt` is **added to** the harness's own built-in instructions (about planning, files and delegation), not a replacement for them. So your prompt should be about *your* task:

```python
agent = create_deep_agent(
    model=model,
    tools=[get_temperature, get_humidity],
    system_prompt=(
        "You are a weather desk assistant for an events company in India.\n"
        "- Answer briefly, with units.\n"
        "- If a city is unknown, say so; never guess values.\n"
        "- For comparisons of several cities, collect each city's numbers first, then answer once."
    ),
)
```

Good deep-agent prompts name the **role**, the **definition of done**, the **rules that matter** (what never to do) and **how to use tools together**. They shouldn't re-teach file tools or planning, which the harness already covers.

### Seeing a longer run

With several cities to compare, the transcript grows; a streamed run shows each step as it happens:

```python
for event in agent.stream({"messages": [("user", "Compare Pune and Delhi")]}, stream_mode="updates"):
    for node, update in event.items():
        print(node, "->", str(update)[:80])
```

(The updates stream, from the LangGraph module, shows `model` and `tools` events alternating; parallel tool calls may appear as several tool messages after one model message.) A deep agent that plans would also show `write_todos` calls near the start.

### Tools that return a lot

Real tools such as "search the web" or "fetch this report" return thousands of tokens. In a plain agent that text stays in the transcript forever. A deep agent offers an escape: **write bulky results to a file and keep only a note in the conversation** (the file lesson's `offload` task does exactly that). You can enforce it in your own tool wrapper or via the system prompt: "If a tool result is longer than a page, save it with `write_file` and refer to it by path."

### Errors and retries

When your tool raises or returns an error string, the model sees it and may try again, which is good, but also a way to loop. Pair deep agents with the guards from the agents lesson: model-call and tool-call limits, retry middleware, and clear error messages. Deep agents run for many steps, so **budgets matter more**, not less.

### Testing your tools with the agent

Use the scripted model so the test is deterministic:

```python
model = nexus_lab.model([{"tool": "get_temperature", "args": {"city": "Pune"}}, "It is 27 C in Pune."])
agent = create_deep_agent(model=model, tools=[get_temperature])
out = agent.invoke({"messages": [("user", "Weather in Pune?")]})
assert out["messages"][-2].content == "27"          # the tool result the model saw
assert out["messages"][-1].content == "It is 27 C in Pune."
```

That checks wiring, such as the tool name, arguments and result flowing back. **Whether a real model chooses the right tool** is a different question, answered with evals on a real model (the observability module).

### Reading the diagram

Three boxes: `task`, `deep agent` and `built-ins`. **Your task enters the agent, and the agent reaches for its toolbox: the built-ins are always there, and the tools you pass in join them. The model sees one combined list.** Say what happens to a tool's name if it collides with a built-in, and what you'd do when the agent needs thirty tools.

### What an interviewer will push on

*"How do you extend a deep agent with your own capabilities?"* "Pass tools in the `tools` argument; they join the built-in file, delegation and planning tools in one list, so I write clear descriptions, avoid name clashes, keep results short or offload them to files, and give large tool sets to subagents so each specialist chooses among a few."

*"What goes in the system prompt of a deep agent?"* "My task-specific guidance: the role, what counts as done, the rules that must hold and how to combine my tools; it's added to the harness's own instructions, so I don't repeat how planning or files work."

> **New words**
> - **`tools=[...]`:** your tools, added to the built-ins.
> - **Namespace clash:** two tools with the same name.
> - **Tool overload:** too many tools for the model to choose well.
> - **System prompt (deep agent):** your task guidance, added to the harness's.
> - **Definition of done:** the condition for finishing.
> - **Offload:** save a long result to a file and refer to it.
> - **Budget:** limits on calls, tokens or time.
> - **Scripted model:** a deterministic stand-in used in tests.

### Check yourself

**1. What happens to the system prompt you pass?**
It is added to the harness's built-in instructions rather than replacing them.

**2. Where should a large tool set go?**
Into subagents, so each specialist sees only a short list.

## 3
### Approval: stop before acting

The caption: *"`interrupt_on={"send_email": True}` pauses for a person."* The picture's last box: `result`.

### Why approval matters more for long-running agents

A deep agent works for minutes without anyone watching, and may decide on dozens of actions. If one of its tools **sends an email, deletes a record, books a vendor or spends money**, a single bad decision is expensive or irreversible. The solution from the LangGraph module applies here directly: pause before the risky step and let a person decide. `create_deep_agent` makes this one argument.

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

def build(model, sent):
    @tool
    def send_email(to: str) -> str:
        """Send an email."""
        sent.append(to)                       # the real action (here: record it)
        return "sent"

    return create_deep_agent(
        model=model,
        tools=[send_email],
        interrupt_on={"send_email": True},    # pause BEFORE this tool runs
        checkpointer=InMemorySaver(),         # needed so the paused run can be saved
    )
```

`interrupt_on` is a dictionary from **tool name** to **whether to pause**. The checkpointer is required (the human-in-the-loop lesson explained why: a pause is a saved state).

### Running it: pause, decide, resume

```python
cfg = {"configurable": {"thread_id": "1"}}
sent = []
agent = build(nexus_lab.model([{"tool": "send_email", "args": {"to": "a@x.com"}}, "done"]), sent)

paused = agent.invoke({"messages": [("user", "mail a@x.com")]}, cfg, version="v2")
print(bool(paused.interrupts), sent)                      # True []     paused, and nothing sent
req = paused.interrupts[0].value
print(list(req.keys()))                                   # ['action_requests', 'review_configs']
print(req["action_requests"][0]["name"], req["action_requests"][0]["args"])     # send_email {'to': 'a@x.com'}
```

The model asked to call `send_email` with `to='a@x.com'`; the harness caught the call **before execution** and returned the question. The payload lists the pending `action_requests` (tool name and the exact arguments) and the `review_configs` (what decisions are allowed). Your application shows "The agent wants to email a@x.com: Approve / Reject / Edit".

**Approve:**

```python
agent.invoke(Command(resume={"decisions": [{"type": "approve"}]}), cfg, version="v2")
print(sent)       # ['a@x.com']      the tool ran, once
```

**Reject** (with a fresh run):

```python
agent.invoke(Command(resume={"decisions": [{"type": "reject"}]}), cfg, version="v2")
print(sent)       # []               the tool never ran
```

With a rejection the model receives a tool message reading "User rejected the tool call for `send_email` ..." and can respond sensibly (apologise, ask what to do, propose another route). A `reject` can include a **message** with the reason, which the model reads: `{"type": "reject", "message": "Don't email customers directly; draft it instead."}`. There is also an **edit** decision: the reviewer changes the arguments (a different recipient or wording) and the edited call runs.

The lab's check does exactly this for both decisions and asserts two things: the agent **paused with nothing sent**, and afterwards `sent` equals `['a@x.com']` for approve and `[]` for reject. Those two assertions describe the entire safety property.

### The decisions list has one entry per pending call

If the model requests two approval-gated tools at once, `action_requests` has two entries and `decisions` must contain **two answers in the same order**: `{"decisions": [{"type": "approve"}, {"type": "reject"}]}`. This lets a reviewer approve one email and decline another.

### Choosing what to gate

| Gate (`True`) | Don't gate (`False` or omit) |
|---|---|
| Sending email or messages | Reading files and searching |
| Deleting data or files | Writing notes in the agent's own scratch area |
| Payments, bookings, orders | Calling read-only APIs |
| Changing permissions or settings | Arithmetic and formatting tools |
| Running shell commands | Listing and grepping |
| Posting publicly | Delegating to a subagent (gate the *risky tools* inside it instead) |

Gate by **risk**, not by default: a deep agent that asks for permission to read each file is unusable, and people learn to click "approve" without reading, which is worse than having no gate at all. A good test: *if this call were wrong, could we undo it cheaply?* If not, gate it.

### File safety rules (a preview)

Approval handles actions you can name in advance. For the **file tools**, you can also write rules: deny writes under `/secrets/**`, require approval for writes to certain paths. That's lesson 3 of the next module ("Confine it"). Approval, permissions and sandboxed backends are layers; none is enough alone.

### Everything else about interrupts still applies

Because the deep agent is a LangGraph graph:

- The paused run **costs nothing while waiting**, can wait days and resume on another server (with a durable checkpointer such as Postgres)
- On resume the paused step re-enters; the harness handles this, but **your own tools' code runs after approval, once**. Make them idempotent anyway
- Generate **thread ids** on the server and check ownership of every resume request
- Show the reviewer *what the agent will do and why*: the arguments, plus the relevant part of the conversation
- Decide the **timeout** policy: expire and cancel, never auto-approve

### Putting it together

A realistic first deep agent combines the three steps of this lesson: a harness (files, planning, delegation), your tools (CRM lookup, email drafting, `send_email`), and a gate on the one tool with consequences:

```python
agent = create_deep_agent(
    model=model,
    tools=[lookup_customer, draft_email, send_email],
    system_prompt="You prepare customer follow-ups. Draft first; only send after the draft is final.",
    interrupt_on={"send_email": True},
    checkpointer=PostgresSaver(...),          # production: durable
)
```

and the run: look up the customer → draft → (optionally save the draft to a file) → ask to send → **pause** → human approves or edits → the email goes out once → the agent reports.

### The whole answer, in one minute

> "A deep agent is a model-and-tools loop in a LangGraph graph, wrapped in a harness for long tasks: a todo list for planning, a virtual file system for notes and for offloading bulky results, a `task` tool to delegate to isolated subagents, and approval via `interrupt_on`. `create_deep_agent(model, tools, system_prompt, ...)` adds my tools to the built-ins and my prompt to the harness's own guidance; the default backend can't execute commands, which is intentional. For consequential tools I set `interrupt_on={'send_email': True}` with a checkpointer: the run pauses before the call and returns the pending action with its arguments, and the reviewer approves, rejects with a reason or edits, resumed through `Command(resume={'decisions': [...]})` on the same thread, so the tool runs once or not at all. I gate by risk, give big tool sets to subagents, enforce budgets, and test wiring with scripted models and behaviour with evals."

### Reading the diagram

Four boxes: `task`, `deep agent`, `built-ins` and `result`. **The result at the right is only produced after the agent has used its built-ins and tools, and for gated tools, after a person has said yes; the approval is part of the path to the result, not something checked afterwards.** Say what the lab's two assertions prove, and what a rejection looks like to the model.

### What an interviewer will push on

*"How do you require human approval before a deep agent sends an email?"* "Pass `interrupt_on={'send_email': True}` along with a checkpointer; the run pauses before the tool executes and returns the pending action and its arguments, the application collects an approve, reject or edit decision, and resuming the same thread with `Command(resume={'decisions': [...]})` either runs the tool once or tells the model it was rejected."

*"What do you gate and what do you leave free?"* "I gate irreversible, costly or outward-facing actions such as sending, deleting, paying and posting, and leave reads, scratch-file writes and searches free; over-gating causes approval fatigue and makes the gate meaningless."

> **New words**
> - **`interrupt_on`:** names the tools that pause for approval.
> - **`action_requests`:** the pending calls in the pause payload.
> - **`review_configs`:** what decisions are permitted.
> - **Decision (approve / reject / edit):** a reviewer's answer per call.
> - **Approval fatigue:** reviewers approving without reading.
> - **Gate:** a mandatory approval step.
> - **Durable checkpointer:** saved state that survives restarts.
> - **Idempotent:** safe to repeat.

### Check yourself

**1. What do the lab's checks prove for approve and reject?**
The agent paused before sending, and afterwards `sent` held the address only after approval and stayed empty after rejection.

**2. If the model requests two gated calls at once, how many decisions are needed?**
Two, in the same order as the pending calls.
