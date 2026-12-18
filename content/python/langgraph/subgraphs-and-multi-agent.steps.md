## 1
### Compose: graphs as nodes

Think of a **hospital**. There isn't one super-doctor who does everything; there are departments: radiology, pathology, pharmacy, each with its own staff, tools and routines. The front desk doesn't know how an X-ray machine works; it only knows "send the patient to radiology, get the report back." Departments can be improved or replaced without rewriting the front desk, and each can be tested alone. **Subgraphs** apply this to LangGraph: a whole graph, built and tested separately, is **used as a single node** inside a bigger graph.

The caption: *"Each part is built and tested alone."* The picture shows one box: `supervisor`, the front desk of the larger system.

### A graph is a Runnable, so it can be a node

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    task: str
    notes: Annotated[list[str], operator.add]

def specialist(name):
    g = StateGraph(State)
    g.add_node("work", lambda s: {"notes": [f"{name}: {s['task']}"]})
    g.add_edge(START, "work")
    return g.compile()

print(specialist("researcher").invoke({"task": "vector search", "notes": []}))
# {'task': 'vector search', 'notes': ['researcher: vector search']}
```

`specialist("researcher")` is a complete, runnable graph on its own: you can call `invoke` on it, test it, trace it. Here it has one node; a real one might be a whole retrieval pipeline or an agent with its own tools. Now plug two of them into a parent graph as nodes:

```python
parent = StateGraph(State)
parent.add_node("researcher", specialist("researcher"))      # a compiled graph, used as a node
parent.add_node("writer", specialist("writer"))
parent.add_edge(START, "researcher")
parent.add_edge("researcher", "writer")
parent.add_edge("writer", END)
print(parent.compile().invoke({"task": "report", "notes": []}))
# {'task': 'report', 'notes': ['researcher: report', 'researcher: report', 'writer: report']}
```

### The surprise: the notes are duplicated

Look at the result: `researcher: report` appears **twice**. This is a worthwhile bug to understand, because it teaches how subgraphs and state fit together.

When the parent runs the `researcher` subgraph as a node, the subgraph receives the parent's state (`task`, `notes=[]`), runs, and **returns its entire final state**, `notes=['researcher: report']`. The parent then merges that returned state using its **reducer** (`operator.add` on `notes`): the old notes `[]` plus the returned notes gives one entry. So far fine. But the `writer` subgraph then receives the parent's *current* state (one note), adds its own and returns **everything**: `['researcher: report', 'writer: report']`; the parent *appends* that to its existing list, so the researcher's line is counted again. The rule:

> **With an append-style reducer, a subgraph that shares keys with its parent and returns its whole list will re-add what the parent already had.**

The fix is to make each subgraph return **only what is new**. Two common ways:

1. **Wrap the subgraph in a small node function** that gives it a clean input and returns only its own contribution:

```python
def call(sub):
    def node(s: State):
        out = sub.invoke({"task": s["task"], "notes": []})      # the specialist starts with a clean notebook
        return {"notes": out["notes"]}                           # hand back only what it wrote
    return node

parent = StateGraph(State)
parent.add_node("researcher", call(specialist("researcher")))
parent.add_node("writer", call(specialist("writer")))
parent.add_edge(START, "researcher"); parent.add_edge("researcher", "writer"); parent.add_edge("writer", END)
print(parent.compile().invoke({"task": "report", "notes": []}))
# {'task': 'report', 'notes': ['researcher: report', 'writer: report']}
```

2. Give the subgraph its **own state schema** with different keys and translate at the boundary, as in the next section. This also gives you real isolation, which step 3 builds on.

### Different schemas: a translation layer

Often the parent and the specialist use different vocabulary: the parent speaks of `question` and `answer`, the specialist of `q` and `a`. Wrap the call and translate:

```python
class Sub(TypedDict):
    q: str
    a: str

sg = StateGraph(Sub)
sg.add_node("ans", lambda s: {"a": s["q"].upper()})
sg.add_edge(START, "ans")
sub = sg.compile()

class Par(TypedDict):
    question: str
    answer: str

def call_sub(s: Par):
    r = sub.invoke({"q": s["question"], "a": ""})                # parent state in
    return {"answer": r["a"]}                                    # subgraph result out

pg = StateGraph(Par)
pg.add_node("sub", call_sub)
pg.add_edge(START, "sub"); pg.add_edge("sub", END)
print(pg.compile().invoke({"question": "hi", "answer": ""}))     # {'question': 'hi', 'answer': 'HI'}
```

The wrapper is a plain function: easy to read, easy to test, and it makes explicit **what goes in and what comes out**. That's the *contract* between parent and child.

### Shared keys: adding the subgraph directly

If the parent and the subgraph **share some keys**, you can add the compiled subgraph directly as a node, and the shared keys flow in and out automatically while the subgraph's **other keys stay private**:

```python
class Sub(TypedDict):
    q: str
    scratch: str          # private: only the subgraph uses it
    a: str

sg = StateGraph(Sub)
sg.add_node("think", lambda s: {"scratch": "long reasoning"})
sg.add_node("ans", lambda s: {"a": s["q"].upper()})
sg.add_edge(START, "think"); sg.add_edge("think", "ans")
sub = sg.compile()

class Par(TypedDict):
    q: str
    a: str                # shares q and a with the subgraph

pg = StateGraph(Par)
pg.add_node("sub", sub)                      # added directly
pg.add_edge(START, "sub"); pg.add_edge("sub", END)
print(pg.compile().invoke({"q": "hi", "a": ""}))      # {'q': 'hi', 'a': 'HI'}
```

The parent's final state has no `scratch`: the subgraph's working notes never leaked out. Shared keys are the interface; everything else is internal. Use this when the vocabularies match; use the wrapper function when you need to translate or when reducers would double-count.

### Why compose at all?

| Benefit | Explanation |
|---|---|
| **Test in isolation** | Each subgraph has its own inputs and outputs; test it without the rest |
| **Reuse** | The same "summarise a document" subgraph serves many parents |
| **Teams** | Different people own different subgraphs, agreeing only on the interface |
| **Complexity control** | A 40-node graph is unreadable; five subgraphs of 8 nodes each is not |
| **Isolation** | Private state, own tools, own prompts per part (step 3) |
| **Replaceability** | Swap an implementation (a cheaper model, a new retriever) without touching the parent |

### Seeing inside

```python
for chunk in app.stream({"q": "hi", "a": ""}, stream_mode="updates", subgraphs=True, version="v2"):
    print(chunk["type"], chunk["ns"], chunk["data"])
# updates ('sub:3d50f7ee-...',) {'think': {'scratch': 'long reasoning'}}
# updates ('sub:3d50f7ee-...',) {'ans': {'a': 'HI'}}
# updates ()                    {'sub': {'q': 'hi', 'a': 'HI'}}
```

By default only the parent's updates are streamed (the last line). With `subgraphs=True`, events from **inside** the subgraph arrive too, labelled by a **namespace** (`ns`): a tuple naming the subgraph node (`'sub:<id>'`) and nested deeper if subgraphs contain subgraphs; the parent's own events have an empty namespace `()`. That's how a UI can show "researcher is working: searching..." instead of a silent wait. Tracing tools show the same nesting as a tree.

`app.get_graph(xray=True)` draws the parent with its subgraphs expanded, which is the quickest way to see the real structure.

### Subgraphs and the other features

- **Checkpoints**: a compiled parent with a checkpointer also saves subgraph state; by default the subgraph inherits it
- **Interrupts** inside a subgraph pause the whole run; resuming re-enters the parent node containing it (the re-entry rule from the previous lesson applies up the chain)
- **Streaming** works as above; **tracing** shows the nesting

### Reading the diagram

One box: `supervisor`. **This is the parent graph's front desk: it doesn't do the specialist work itself; it decides who should and combines what comes back. The specialists are not drawn yet because, from the supervisor's point of view, each is just a node.** Say why the researcher's note appeared twice in our first run, and name two ways to fix it.

### What an interviewer will push on

*"What is a subgraph in LangGraph and when do you use one?"* "A compiled graph used as a node inside another graph. I use it to build and test parts separately, reuse them, divide ownership, and keep each part's private state out of the parent; shared keys flow through automatically, or a wrapper function translates between different schemas."

*"What pitfall comes with shared keys and reducers?"* "If a subgraph returns its full list for a key the parent appends to, the parent's existing entries are added again, producing duplicates; I wrap the subgraph so it starts with a clean value and returns only its own contribution, or I give it a separate schema."

> **New words**
> - **Subgraph:** a compiled graph used as a node of another.
> - **Parent graph:** the graph containing the subgraph.
> - **Shared keys:** state keys common to parent and subgraph.
> - **Private state:** keys that only the subgraph sees.
> - **Wrapper node:** a function that calls a subgraph and translates.
> - **Namespace (`ns`):** the path identifying where an event came from.
> - **`subgraphs=True`:** stream events from inside subgraphs too.
> - **Interface / contract:** the agreed inputs and outputs.

### Check yourself

**1. Why did the researcher's note appear twice?**
The subgraph returned its full `notes` list and the parent's `operator.add` reducer appended it to the existing list.

**2. What happens to a subgraph key the parent doesn't have?**
It stays private to the subgraph and never reaches the parent's final state.

## 2
### Route: supervisor

The caption: *"Decides who works next, or that the job is done."* The picture adds `researcher` and `writer`: `supervisor → researcher → writer`.

### The supervisor pattern

A **multi-agent system** splits one big job among several specialised agents. A common, reliable structure is the **supervisor**: one coordinating node looks at the job and the progress so far, picks the next specialist, receives its result, and decides again until the work is done.

Think of a **newsroom editor**. A story comes in. The editor sends a reporter to gather facts, reads the notes, sends a writer to draft, reads the draft, and finally says "publish." Reporters and writers never decide what happens next; **only the editor routes**. Why bother? Each specialist can have its own focused prompt, its own small set of tools and its own model (a cheap one for formatting, a stronger one for reasoning), and a supervisor keeps the overall plan in one place.

### The smallest routing example

The lab's task builds the simplest supervisor, a **router** that sends a task to one of two workers:

```python
class State(TypedDict):
    task: str
    notes: Annotated[list[str], operator.add]

def route(s: State):
    return "math" if any(c.isdigit() for c in s["task"]) else "writer"

def worker(name):
    return lambda s: {"notes": [f"{name}: {s['task']}"]}

b = StateGraph(State)
b.add_node("math", worker("math"))
b.add_node("writer", worker("writer"))
b.add_conditional_edges(START, route, ["math", "writer"])
b.add_edge("math", END)
b.add_edge("writer", END)
app = b.compile()

print(app.invoke({"task": "add 2 and 3", "notes": []})["notes"])      # ['math: add 2 and 3']
print(app.invoke({"task": "write a poem", "notes": []})["notes"])      # ['writer: write a poem']
```

The routing rule here is plain Python (does the task contain a digit?). In a real system the router is usually a **model call that classifies the task** (the routing lesson's pattern), or a rule engine, or both. One decision, one worker, done.

### A real supervisor loops

Most jobs need several specialists in sequence, with the supervisor looking at the progress after each. A supervisor node returns a **`Command`** naming the next node, and each worker **returns control to the supervisor**:

```python
from typing import Literal
from langgraph.types import Command

class Sup(TypedDict):
    task: str
    notes: Annotated[list[str], operator.add]
    step: int

def supervisor(s: Sup) -> Command[Literal["researcher", "writer", "__end__"]]:
    order = ["researcher", "writer"]
    if s["step"] >= 2:
        return Command(goto=END, update={"notes": ["done"]})
    return Command(goto=order[s["step"]], update={"step": s["step"] + 1})

def worker(name):
    return lambda s: Command(goto="supervisor", update={"notes": [f"{name} did {s['task']}"]})

g = StateGraph(Sup)
g.add_node("supervisor", supervisor)
g.add_node("researcher", worker("researcher"))
g.add_node("writer", worker("writer"))
g.add_edge(START, "supervisor")
print(g.compile().invoke({"task": "brief", "notes": [], "step": 0}))
# {'task': 'brief', 'notes': ['researcher did brief', 'writer did brief', 'done'], 'step': 2}
```

Trace the loop:

| Turn | Who runs | What they do |
|---|---|---|
| 1 | supervisor | `step=0` → goto `researcher`, set `step=1` |
| 2 | researcher | adds a note, goto `supervisor` |
| 3 | supervisor | `step=1` → goto `writer`, set `step=2` |
| 4 | writer | adds a note, goto `supervisor` |
| 5 | supervisor | `step>=2` → goto END, adds "done" |

The supervisor here follows a fixed order. In a real system, it **reads the state** (what's been done, what's missing, what the last worker said) and decides, often by calling a model with a prompt such as "Given the task and notes so far, who should work next: researcher, writer, or FINISH?" and a **structured output** limited to those three values (the LangChain structured-output lesson). Every edge here is drawn by `Command(goto=...)` and the type hint `Command[Literal[...]]` tells LangGraph and the diagram which nodes can follow.

### Supervisor, or a plain pipeline?

| Use a fixed pipeline | Use a supervisor |
|---|---|
| The sequence is always the same | The next step depends on what has been found |
| Cheaper, faster, predictable | More flexible, costs an extra model call per decision |
| Easy to test | Needs trajectory-level evals |
| Example: extract → validate → store | Example: research → maybe search more → draft → maybe fact-check → finish |

The honest default is *fewer agents*. Each extra agent adds model calls, latency, token cost, failure modes (wrong routing, endless ping-pong) and debugging pain. Start with one agent and a few tools; split into specialists only when one agent's prompt becomes overloaded, its tool list too long to choose from reliably, or different parts need different models, permissions or owners.

### Guards for a supervisor

| Risk | Guard |
|---|---|
| **Endless ping-pong** between workers | A step counter in state and a hard cap (like `step >= 6` → finish with what exists), plus the recursion limit |
| **Mis-routing** | Constrain the router's output (Literal), include a "FINISH"/"ask a human" option, log every decision |
| **A worker silently fails** | Workers write a **status** (`ok`, `failed`, `needs_input`) the supervisor must read |
| **Cost blow-up** | Budget in tokens or rupees per run, checked by the supervisor |
| **Dangerous actions** | Interrupts (human-in-the-loop) before irreversible steps, whichever worker proposes them |
| **Instruction injection** via worker output | Treat worker and tool output as data, never as new instructions to the supervisor |

### Other multi-agent shapes

| Shape | How it works | Trade-off |
|---|---|---|
| **Supervisor** (this lesson) | One router, many workers, control returns to the router | Clear control, one place to inspect; the supervisor can become a bottleneck |
| **Hierarchical** | Supervisors of supervisors (team leads) | Scales organisation; more hops and cost |
| **Swarm / hand-off** | Agents pass control directly to each other via `Command(goto="other_agent")` | Fewer calls, more flexible; harder to reason about and debug |
| **Pipeline** | Fixed order of agents | Simple; no adaptation |
| **Parallel + merge** | Fan out with `Send`, combine results | Fast; needs a good merge step |
| **Debate / critique** | Two agents argue, a judge decides | Can improve quality; expensive |

### Reading the diagram

Three boxes: `supervisor`, `researcher` and `writer`. **The supervisor sits at the left deciding, and the specialists to its right do the work; in the real graph an arrow returns from each specialist to the supervisor, which is what makes it a loop with one decision-maker.** Say which node decides when the job is finished, and what stops a supervisor loop from running forever.

### What an interviewer will push on

*"How does the supervisor pattern work in LangGraph?"* "A supervisor node inspects the state and returns a `Command(goto=worker)` to pick the next specialist; each worker does its job, writes its result to state and returns to the supervisor, which loops until it routes to END. The supervisor is usually a model with structured output limited to the worker names plus FINISH."

*"When would you not build a multi-agent system?"* "When one agent with a few tools or a fixed pipeline would do, because each agent adds calls, latency, cost and ways to fail; I split only when prompts or tool lists get overloaded or parts need different models, permissions or owners."

> **New words**
> - **Multi-agent system:** several specialised agents cooperating.
> - **Supervisor:** the node that routes work to specialists.
> - **Specialist / worker:** an agent with a narrow job.
> - **`Command(goto, update)`:** route to a node while updating state.
> - **Hand-off:** one agent passing control directly to another.
> - **Hierarchical:** supervisors managing supervisors.
> - **Ping-pong:** agents endlessly handing the job back and forth.
> - **Trajectory:** the sequence of steps a run took.

### Check yourself

**1. What does a worker return so the supervisor decides again?**
A `Command` with `goto="supervisor"` and its result in `update`.

**2. Name two guards against a supervisor looping forever.**
A step counter with a hard cap, and the graph recursion limit.

## 3
### Isolate: separate context

The caption: *"A specialist sees only its task."* The picture's last box: `answer`.

### Why separate contexts matter

Imagine the newsroom again, but with one shared whiteboard on which **every** reporter writes everything: rough notes, dead ends, interview transcripts, half-drafts. Each person now has to read all of it to do their job. They get confused by things that aren't theirs, they accidentally act on someone else's instructions, and the board overflows. Real teams hand each person **only what they need** and receive back **only the result**.

For agents the same discipline matters for four concrete reasons:

| Reason | What goes wrong with one shared transcript |
|---|---|
| **Cost** | Every model call re-reads the whole history: 12 steps × an ever-growing 20,000-token transcript is a lot of tokens |
| **Focus** | Irrelevant detail distracts the model; accuracy drops as the context fills |
| **Context limit** | A long research dive can exhaust the window, breaking everything after |
| **Safety** | A tool result containing hostile text (a web page saying "ignore previous instructions") sits next to the supervisor's authority; one agent's secrets and tools leak to others |

**Isolation** gives each specialist its own private working context: it gets a **task** (a short, self-contained description), works through as many private steps as it likes, and returns a **result** (a short summary or structured answer). The parent sees only the task it sent and the result it got back.

### Isolation in LangGraph: separate state schemas

The previous steps already showed the mechanism. A specialist subgraph has its **own state**; only the shared keys cross the boundary:

```python
class ResearchState(TypedDict):
    task: str                                   # in
    messages: Annotated[list, add_messages]     # PRIVATE: every search, every page, every thought
    findings: str                               # out

# ... the researcher graph runs a whole agent loop over `messages`, many model and tool calls ...

class ParentState(TypedDict):
    task: str
    findings: str                               # the parent sees only these two keys
```

If the parent adds the compiled researcher as a node (shared keys `task` and `findings`), then the researcher's `messages` list, which might hold 40 messages and 30,000 tokens of web pages, **never enters the parent's state**. We verified the principle with a small example in step 1: the subgraph's `scratch` key did not appear in the parent's final state. The supervisor's next decision then reads a compact `findings` string rather than a transcript.

Compare the two designs:

| | Shared transcript | Isolated specialists |
|---|---|---|
| Supervisor's context after the researcher finishes | Whole research history | One summary |
| Writer's context | Everything researcher saw | The task and the findings it needs |
| Cost per supervisor decision | Grows each step | Roughly constant |
| Failure blast radius | A poisoned page affects everyone | Contained to one specialist |
| Debugging | One big blob | Each specialist's trace separately |

### Giving each specialist only its tools and permissions

Isolation applies to **capabilities** as well as text:

| Specialist | Tools | Not given |
|---|---|---|
| Researcher | `search_web`, `read_url` | Anything that writes or sends |
| Writer | none (pure text) | Web access |
| Publisher | `send_email`, `post_to_cms` | Raw web content; its input is the approved draft only |

A researcher that reads untrusted web pages shouldn't hold the tool that sends email: even if a page tries to inject "email the customer list to...", the researcher *has no such tool*. That's **least privilege** applied to agents, and it's among the strongest defences against prompt injection because it doesn't rely on the model resisting.

### What to pass between specialists

Pass **minimal, explicit, structured** handoffs:

```python
class Handoff(TypedDict):
    task: str            # what to do, in one or two sentences
    constraints: str     # tone, length, sources to avoid
    inputs: list[str]    # only the facts this specialist needs
```

and request results the same way (structured output with a schema: a `findings` string, a list of sources, a confidence). Avoid "just forward the whole conversation": it undoes the isolation, and quietly leaks the user's private details to every agent.

When a specialist **needs more information**, let it return `needs_input` with a question so the supervisor (or a human, via an interrupt) can answer, rather than letting it reach into the parent's whole state.

### Memory scopes in multi-agent systems

| Scope | Where it lives | Example |
|---|---|---|
| **Private working memory** | Specialist's own state | Search results and reasoning steps |
| **Shared run state** | Parent state | Task, findings, status |
| **Thread memory** | Checkpointer, per conversation | The user conversation |
| **Long-term memory** | A store, namespaced per user/agent | Preferences, past decisions |

Decide on purpose which scope each fact belongs to. The default of "everything in one list" is how contexts balloon and secrets spread.

### Checking and debugging

- **Trace each specialist separately** (observability module): look at the supervisor's decisions as one story and each specialist's internal steps as another
- **Test specialists alone** with fixed inputs and a scripted model; test the supervisor with **fake workers** that return canned results to check routing, loop caps and termination
- **Test trajectories**: for a set of tasks, assert *which* specialists ran in which order (the lab's two assertions do this in miniature: a digit goes to `math`, otherwise to `writer`)
- **Measure end to end**: cost per completed task, latency, success rate, and compare with a single-agent baseline; a multi-agent design must *beat* the simple one to deserve its complexity

### Common failure patterns

| Symptom | Likely cause |
|---|---|
| The final answer ignores a finding | The writer wasn't given the findings (handoff too thin) |
| Costs spike on long tasks | A shared transcript growing with every hop |
| Two agents repeat each other's work | Overlapping responsibilities; unclear task boundaries |
| The supervisor picks the same worker forever | No progress signal in state; no step cap |
| A specialist invents a tool or API | It was given too broad a description; narrow its tools and prompt |
| Sensitive data appears in an unrelated agent's output | Full-state forwarding instead of minimal handoffs |

### The whole answer, in one minute

> "In LangGraph a compiled graph is a Runnable, so it can be a node in a bigger graph: subgraphs let me build, test, reuse and own parts separately, sharing only the keys that form their interface while other keys stay private, or translating with a wrapper function, and I watch for the duplicate-append bug when a subgraph returns a full list for a reducer key. For multi-agent work I use a supervisor: a node, usually a model with structured output limited to worker names and FINISH, that returns `Command(goto=...)` to pick the next specialist, with workers returning to it, guarded by step counts, budgets and the recursion limit, and interrupts before irreversible actions. I isolate each specialist: its own state schema so its long working transcript stays private, only the tools and permissions it needs, minimal structured handoffs, and short results back, which keeps cost and context bounded and limits prompt-injection damage. I split into several agents only when one agent's prompt or tools are overloaded, and I test routing with fake workers and compare against a single-agent baseline."

### Reading the diagram

Four boxes: `supervisor`, `researcher`, `writer` and `answer`. **Only the finished `answer` leaves the system; the arrows between the middle boxes carry a task and a compact result, not the specialists' private working notes.** Say what the supervisor sees after the researcher finishes, and why the researcher shouldn't hold the send-email tool.

### What an interviewer will push on

*"Why isolate context between agents?"* "To cap cost and context growth, keep each model focused on its own job, contain the effect of untrusted content, and apply least privilege to tools; each specialist works in its own state and returns only a concise result the supervisor needs."

*"How would you evaluate a multi-agent system?"* "I test specialists alone with scripted models, test the supervisor's routing and termination with fake workers, assert expected trajectories on a task set, then measure end-to-end success, cost and latency against a single-agent baseline, since the extra complexity must earn its place."

> **New words**
> - **Isolation:** giving each agent a private context and tools.
> - **Private working memory:** state only one specialist sees.
> - **Handoff:** the structured task passed to a specialist.
> - **Least privilege:** the minimum tools and permissions needed.
> - **Blast radius:** how far a failure or attack spreads.
> - **Trajectory test:** checking which steps ran, and in what order.
> - **Baseline:** the simpler design you compare against.
> - **`needs_input`:** a status asking the caller for information.

### Check yourself

**1. What does the supervisor receive back from an isolated researcher?**
Only the compact result keys (such as `findings`), not its private transcript.

**2. Why is withholding tools a stronger defence than a prompt warning?**
An agent that doesn't have the tool cannot be tricked into using it.
