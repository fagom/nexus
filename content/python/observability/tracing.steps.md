## 1
### Span: one unit of work

Think of the **order tracking page of a courier company**. You don't see "your parcel exists"; you see a timeline: *picked up at Pune hub 9:10 → left sorting centre 11:45 → reached Nagpur 19:30 → out for delivery 08:15 → delivered 10:02*. Each line says **what happened, where, when it started, when it ended**. If the parcel is late, you read the timeline and see which leg was slow. An AI application needs the same timeline, because "the chatbot gave a bad answer" or "it took 14 seconds" tells you nothing about *which step* caused it. **Tracing** records that timeline automatically. The unit of the timeline is the **span**.

The caption: *"Start, end, attributes and a parent."* The picture shows one box: `your app`.

### Why logs aren't enough here

A normal application is mostly deterministic code, and a few `print` or log lines tell you what happened. An LLM application is different:

| Property | Why it makes debugging hard |
|---|---|
| **Non-deterministic** | The same input can produce different outputs; you can't just re-run and expect the same failure |
| **Many steps** | One user question may trigger a retrieval, three model calls, two tool calls and a retry |
| **Nested** | A graph runs nodes, nodes run models, models trigger tools: it's a tree, not a line |
| **Large payloads** | The interesting data is a 6,000-token prompt and a long reply |
| **Costs money and time per step** | You need to know which step spent what |
| **Failures are subtle** | Nothing crashes; the answer is just wrong because step 3 retrieved the wrong document |

Log lines scattered across files can't answer "show me everything that happened for this one request, in order, with timings". A **trace** can.

### Spans and traces, defined

A **span** is a record of **one unit of work**. It has:

| Part | Meaning | Example |
|---|---|---|
| **Name** | What the work was | `retrieve`, `ChatOpenAI`, `stock` |
| **Start and end time** | So the duration is end minus start | 0.9 ms (a fast scripted call), 2.4 s (a real model) |
| **Attributes** | Key-value details about this work | `query="refund"`, `hits=2`, token counts |
| **Parent** | The span that was running when this one started (or none) | The `model` span's parent is the graph run |
| **Status** | OK or error, with exception details | `ValueError: boom` |
| **Events** | Timestamped notes inside the span | The recorded exception |

A **trace** is the whole tree of spans for one request: all the spans that share a trace id, connected by parent links. The span with no parent is the **root**. Because spans nest, the tree shows both *order* and *containment*: a model call that happened *inside* the graph's `model` node appears indented under it.

**OpenTelemetry (OTel)** is the open standard for this: a common format and API for spans, with exporters that send them to a backend. **OpenInference** is a set of conventions on top of OTel with attribute names specific to AI work (`llm.token_count.prompt`, `openinference.span.kind`, `tool.name`). The lab here uses both.

### Seeing a real trace tree

The lab runs a small agent with one tool, then prints the span tree:

```python
import nexus_lab
from langchain.agents import create_agent
from langchain_core.tools import tool

tracing = nexus_lab.tracing()          # turns tracing on for LangChain and LangGraph calls

@tool
def stock(sku: str) -> int:
    """Units in stock for a product code."""
    return 7

model = nexus_lab.model([{"tool": "stock", "args": {"sku": "A1"}}, "7 units left."])
create_agent(model, [stock]).invoke({"messages": [("user", "Stock for A1?")]})
print(tracing.tree())
```

Output:

```
LangGraph  [CHAIN]
  model  [CHAIN]
    ScriptedChatModel  [LLM]
  tools  [CHAIN]
    stock  [TOOL]
  model  [CHAIN]
    ScriptedChatModel  [LLM]
```

Seven spans, one tree. Read it like a table of contents of the run:

1. **`LangGraph`** is the root: the whole agent invocation (an agent is a graph, as the LangChain and LangGraph modules showed)
2. The first **`model`** node ran and, inside it, one **`ScriptedChatModel`** call (kind `LLM`): the model decided to call the tool
3. The **`tools`** node ran, and inside it the **`stock`** tool itself (kind `TOOL`)
4. The second **`model`** node ran, with one model call that wrote the final answer

The bracketed word is the **span kind** (an OpenInference attribute): `CHAIN` for glue and orchestration, `LLM` for a model call, `TOOL` for a tool, and others such as `RETRIEVER`, `EMBEDDING` and `AGENT`. Backends use the kind to draw icons and compute things like "total LLM time". This tree is exactly the timeline from the courier analogy: every leg, nested, in order.

### What a span carries

Pulling a few attributes from the model-call spans in that run:

| Span | Attribute | Value |
|---|---|---|
| first `ScriptedChatModel` | `llm.token_count.prompt` | 3 |
| | `llm.token_count.completion` | 2 |
| | `llm.token_count.total` | 5 |
| second `ScriptedChatModel` | `llm.token_count.prompt` | 5 |
| | `llm.token_count.completion` | 3 |
| `stock` | `tool.name` | `stock` |
| | `input.value` | `A1` |
| every span | `input.value`, `output.value` | The payloads in and out (as JSON text) |

(The tiny scripted model counts words as tokens, so the numbers are small; a real model reports its provider's counts.) Notice the **second** call read 5 prompt tokens against the first call's 3: it carried the whole conversation, including the tool result, which is the quadratic-growth effect from the messages lesson showing up directly in the trace. Durations are there too (end time minus start time): in our run the whole graph took about 5.8 ms, of which the tool took 0.25 ms. With a real model, those proportions flip: almost all the time is in the `LLM` spans, which is the first thing a trace teaches you.

### What a trace answers

| Question | Where you look |
|---|---|
| Which step was slow? | The span durations in the tree |
| Which step cost the most? | `llm.token_count.*` summed by span |
| Why was the answer wrong? | The retrieval span's output: did it fetch the right document? |
| Did the model call the right tool with the right arguments? | The `TOOL` span's input |
| Why did it loop? | Repeated `model` and `tools` spans |
| What did the model actually see? | The `LLM` span's input messages |
| What error happened and where? | The span with error status; its recorded exception |

### Where tracing sits in the picture

The diagram's single box, `your app`, is where spans are *produced*. In the next steps, they're collected and shipped to a **backend** where you can search, filter and visualise them. The key property: **producing spans must be cheap and must never break your application**. A tracing failure is never a reason for a user's request to fail.

### Reading the diagram

One box: `your app`. **Every span begins here, inside the application's own code, as a side effect of work being done; nothing else is needed to start collecting a timeline.** Say what the root span of our example was, and how many spans the agent run produced.

### What an interviewer will push on

*"What is a span and what is a trace?"* "A span records one unit of work with a name, start and end time, attributes, a parent and a status; a trace is the tree of all spans for one request, linked by parent ids, so you see both the order and the nesting of everything that happened, such as a graph run containing model calls and tool calls."

*"Why do LLM applications need tracing rather than just logs?"* "They're non-deterministic, multi-step and nested, with large payloads and per-step cost, so I need to see for one request what each step received, returned, cost and how long it took; a trace gives that structured timeline, where scattered log lines can't."

> **New words**
> - **Span:** a record of one unit of work.
> - **Trace:** the tree of spans for one request.
> - **Root span:** the span with no parent.
> - **Attribute:** a key-value detail on a span.
> - **OpenTelemetry (OTel):** the open standard for traces.
> - **OpenInference:** AI-specific attribute conventions on OTel.
> - **Span kind:** `CHAIN`, `LLM`, `TOOL`, `RETRIEVER` and others.
> - **Observability:** being able to understand a system from its outputs.

### Check yourself

**1. How many spans did the stock agent run produce, and what was the root?**
Seven; the root was `LangGraph`.

**2. What does the span kind tell a backend?**
What type of work the span was (model, tool, chain), so it can group, label and total it.

## 2
### Automatic: instrument once

The caption: *"Every LangChain and LangGraph call is recorded without changing your code."* The picture adds `spans` and `backend`: `your app → spans → backend`.

### Instrumentation without editing every function

Imagine you had to add `with span(...)` around every model call, tool call and graph node in your application: dozens of places, easy to forget, noisy to read. **Auto-instrumentation** avoids it. Libraries like OpenInference hook into LangChain's own callback system (the same mechanism that powers streaming and `run_name`), so every `Runnable` (models, prompts, chains, tools, retrievers, graph nodes) reports when it starts and ends, and the instrumentor turns those reports into spans.

You switch it on **once**, at startup:

```python
from openinference.instrumentation.langchain import LangChainInstrumentor
from opentelemetry.sdk.trace import TracerProvider

provider = TracerProvider()
# ...add an exporter (where to send spans)...
LangChainInstrumentor().instrument(tracer_provider=provider)
```

After that, nothing else in your code changes: the `create_agent(...).invoke(...)` call from step 1 produced seven spans without a single tracing line in it. The lab's `nexus_lab.tracing()` does exactly this wiring, with an **in-memory exporter** so you can inspect spans directly with `tracing.spans()` and `tracing.tree()`.

### The three moving parts of OpenTelemetry

| Part | Job | In the lab and in Nexus |
|---|---|---|
| **TracerProvider** | The factory that creates tracers and holds configuration (service name) | `service.name` is `nexus-lab` in labs and `nexus-api` in the API |
| **Span processor** | Decides *when* finished spans move on | Simple: immediately, in the lab; **batch**: collected and sent in groups, in the API |
| **Exporter** | Sends spans to a place | In-memory (labs), OTLP over HTTP (to Langfuse) |

**OTLP** (the OpenTelemetry Protocol) is the standard wire format, so any compatible backend can receive the spans; the Langfuse step shows one. The **batch processor** matters in real services: sending each span synchronously would add network delay to every model call, whereas batching sends them in the background every few seconds, in groups.

### What automatically becomes a span

| Your code | Span produced (kind) |
|---|---|
| `model.invoke(...)` | `LLM`, with input messages, output, model name and token counts |
| `chain.invoke(...)` and each step of a `|` chain | `CHAIN` spans, nested |
| A `@tool` call | `TOOL`, with tool name, description, arguments and result |
| `retriever.invoke(...)` | `RETRIEVER`, with the query and the documents |
| A LangGraph run and each node | `CHAIN` spans named after the graph and the nodes |
| An embedding call | `EMBEDDING` |

Naming makes traces readable. By default, spans carry class names (`RunnableSequence`, `ChatOpenAI`), which says little. Give your runs meaningful names with `run_name`:

```python
chain = (RunnableLambda(lambda x: x.upper()).with_config(run_name="shout")
         | RunnableLambda(lambda x: x + "!").with_config(run_name="bang"))
chain.invoke("hi")
```

```
RunnableSequence  [CHAIN]
  shout  [CHAIN]
  bang  [CHAIN]
```

and attach **metadata and tags** to a call:

```python
model.invoke("q", config={"run_name": "classify", "metadata": {"user_id": "u1"}, "tags": ["prod"]})
```

The span is named `classify`, and its `metadata` attribute carries `user_id` plus provider details. This is how the Nexus API labels its own calls (it has a helper that builds such a config), so a trace says "interviewer-turn" or "grade-answer" rather than "ChatModel". **Use names that describe the job**, since you'll read them under pressure.

### What gets captured, and what that means for privacy

By default the instrumentation records **inputs and outputs**: the full prompts, the model's replies and tool arguments, as attributes. That's what makes traces useful, and also what makes them sensitive. A trace store is a **database of your users' conversations**. Consider:

| Concern | Control |
|---|---|
| Personal data in prompts | Mask before export (the Langfuse lesson shows a masking function); don't send fields you don't need |
| Secrets in tool arguments | Never put secrets in prompts or tool args; keep them in the tool's environment |
| Who can read traces | Access control on the backend; separate projects per environment |
| How long they're kept | A retention period; deletion on request |
| Cost of storing everything | Sampling (keep all errors, a percentage of successes) |
| Hosted versus self-hosted | Self-hosting keeps data on your machines (the next lesson) |

OpenInference also offers settings to **hide** content entirely for deployments where it must never be stored: a `TraceConfig` object with switches such as `hide_inputs`, `hide_outputs`, `hide_input_messages` and `hide_output_messages` (the exact set depends on your installed version, so check its documentation). Metadata-only tracing (timings, token counts, names, errors) is far less sensitive and still answers most performance questions.

### Overhead and failure

Auto-instrumentation adds a small amount of work per call: creating span objects and serialising payloads. For LLM applications this is negligible next to a model call that takes seconds, but it can matter for tight loops of cheap `Runnable`s (a lambda called a million times). Practical rules:

- **Export in the background** with a batch processor so spans never block a request
- **Never let tracing raise** into application code: wrap exports so a down backend only logs a warning (the Nexus API's forwarding code does exactly this: "tracing must never break a lab")
- **Cap payload size**: a 2 MB tool result as an attribute is wasteful; truncate or store it elsewhere
- **Flush on exit**: a short script that ends before the batch is sent loses its last spans, so call the provider's `shutdown()` or `force_flush()` at the end

### How a lab's spans reach a backend

Nexus labs run in a sandbox without network access. Inside the sandbox, the lab's tracing keeps spans **in memory**; when the run ends, the helper **encodes the finished spans into the OTLP binary format and hands them back through the output channel**. The API then **forwards** them, in the background, to the Langfuse server **if it is configured**, adding labels for the learner and the lab. If no backend is configured, nothing is sent and the labs work exactly the same: you still get `tracing.tree()` locally. The next lesson covers the other side of that arrow.

### Reading the diagram

Three boxes: `your app`, `spans` and `backend`. **The app emits spans as a by-product of ordinary calls, the spans box is where they're collected and batched, and the backend box is where they become searchable; the arrow between the last two is a standard protocol, which is why the backend can be swapped.** Say what you must do once at startup, and why batching matters.

### What an interviewer will push on

*"How do you trace a LangChain or LangGraph application without changing its code?"* "Install an OpenInference or OpenTelemetry instrumentor for LangChain once at startup with a tracer provider and an exporter; it hooks the callback system so every model, tool, retriever, chain and graph node becomes a nested span with inputs, outputs, timings and token counts, and I add `run_name`, metadata and tags to make them readable."

*"What are the privacy and performance concerns of tracing?"* "Traces contain prompts and replies, so they need masking, access control and retention rules, or metadata-only capture; exports should be batched in the background and failure-tolerant so tracing never slows or breaks requests, with a flush at shutdown so the final spans aren't lost."

> **New words**
> - **Instrumentation:** adding the code that produces spans.
> - **Auto-instrumentation:** doing it through a library hook.
> - **`TracerProvider`:** the OTel factory and configuration holder.
> - **Span processor / exporter:** decides when spans move / sends them.
> - **OTLP:** the standard protocol for sending telemetry.
> - **Batch processor:** sends spans in the background in groups.
> - **`run_name` / metadata / tags:** labels on a call.
> - **Flush:** sending anything still buffered.

### Check yourself

**1. How often must you turn on automatic instrumentation?**
Once, at startup; no other code changes.

**2. Why use a batch processor rather than sending each span immediately?**
Sending synchronously would add network delay to every call; batching sends in the background.

## 3
### Manual: your own steps

The caption: *"Wrap retrieval or business logic in a span so it shows in the tree."* The picture's last box: `trace view`.

### What automatic spans can't see

Auto-instrumentation knows about LangChain objects. It doesn't know about **your** logic: a function that fetches rows from your database, a re-ranking step written in plain Python, a permission check, a cache lookup, a call to an API with its own client. Those steps appear in the trace only as unexplained gaps ("why did 800 ms pass between these two model calls?"). You fill them in by opening your own spans.

```python
DOCS = ["refund policy", "shipping times", "refund form"]

def retrieve(query):
    with tracing.tracer.start_as_current_span("retrieve") as span:
        hits = [d for d in DOCS if query in d]
        span.set_attribute("query", query)
        span.set_attribute("hits", len(hits))
        return hits

print(retrieve("refund"))        # ['refund policy', 'refund form']
```

Afterwards, in the lab, `tracing.spans()` holds one span named `retrieve` with attributes `{'query': 'refund', 'hits': 2}`. The pieces:

1. **`tracing.tracer.start_as_current_span("retrieve")`** creates a span and makes it the **current** span for everything inside the `with` block
2. **`with ... as span`** guarantees it **ends** when the block exits, even if an exception is raised
3. **`span.set_attribute(key, value)`** adds details. Use simple types (strings, numbers, booleans, or lists of them); nested dictionaries aren't valid attribute values
4. The function's normal behaviour and return value are unchanged

(In your own projects you'd get a tracer with `trace.get_tracer("my-app")`; the lab exposes it as `tracing.tracer`.)

### Parent-child nesting happens by itself

The **current span** idea is why this nests correctly. Open a span and call a model inside it:

```python
def ask(model, question, session):
    with tracing.tracer.start_as_current_span("turn") as span:
        span.set_attribute("session.id", session)
        return model.invoke(question).content

ask(nexus_lab.model(["ok"]), "q", "s-9")
print(tracing.tree())
```

```
turn
  ScriptedChatModel  [LLM]
```

The model call's span became a **child** of `turn`, because it started while `turn` was the current span. Auto-instrumented spans find their parent through the same mechanism. So a hand-written span acts as a **folder**: put it around a group of steps and they all gather underneath it. This is how you get **one root per conversation turn** instead of a scatter of separate traces, a pattern the Langfuse lesson relies on. The lab's check asserts exactly this: the model call must happen *inside* the span so it becomes its child.

### What to wrap

| Wrap this | Attributes worth adding |
|---|---|
| **Retrieval** | `query`, `hits`, `top_score`, index name |
| **Re-ranking** | `candidates`, `kept` (in our test: `{'candidates': 20, 'kept': 4}`) |
| **Cache lookup** | `cache.hit` (true/false), key hash |
| **Permission or policy check** | `allowed`, `rule`, user role |
| **Pre- and post-processing** | Sizes before and after, truncated or not |
| **Calls to your own services** | Endpoint name, status, retries |
| **A whole business operation** | `order.id`, `customer.tier`, `release` (careful with personal data) |
| **A conversation turn** | `session.id`, `user.id`, turn number |

Choose attributes you'll **filter or aggregate by** later: "show me all retrievals with `hits = 0`" is a query you'll be glad you can write. Keep values small and non-sensitive; use ids (hashed or opaque) instead of names and emails.

### Errors in spans

If an exception escapes the `with` block, the span records it. In our test:

```python
with tracing.tracer.start_as_current_span("risky"):
    raise ValueError("boom")
```

the finished span had **status ERROR** and one **event** named `exception` whose attributes include `exception.type = ValueError` (plus the message and stack trace). Backends show failing spans in red and let you filter for errors. You can also record handled problems yourself: `span.add_event("fallback_used", {"reason": "timeout"})` marks something notable that wasn't fatal, and `span.set_attribute("retry.count", 2)` records retries.

### Span hygiene

| Do | Don't |
|---|---|
| Name spans after the **operation** (`retrieve`, `rerank`, `check_policy`) | Put ids or data in the name (`retrieve-user-8842`) since it ruins grouping |
| Add attributes you will query | Dump whole documents as attributes |
| Create spans for steps that take **time or decide something** | Wrap every tiny helper; noise hides signal |
| Use the standard names where they exist (`session.id`, `user.id`) | Invent a new name for each concept |
| Wrap at **function boundaries** so the code stays readable | Scatter `with` blocks through business logic |
| Keep payloads small | Store secrets or raw personal data |

A neat way to avoid clutter is a **decorator** that wraps a function in a span (the decorators lesson):

```python
import functools

def traced(name):
    def deco(fn):
        @functools.wraps(fn)
        def inner(*args, **kwargs):
            with tracing.tracer.start_as_current_span(name):
                return fn(*args, **kwargs)
        return inner
    return deco

@traced("rerank")
def rerank(docs): ...
```

### Reading a trace view

A backend draws the tree as a **waterfall**: each span is a bar positioned by start time, with length equal to its duration, indented by depth. Reading one is a skill:

| What you see | What it suggests |
|---|---|
| One long bar with tiny children | The time is in that step's own code, not in sub-calls |
| Several model bars in a row | A sequential agent loop; can any run in parallel? |
| A big gap between bars | Untraced work (a missing manual span), or waiting on something |
| Many similar short bars | A loop making many small calls: consider batching |
| An error-red span near the end | Follow the chain upward to see what triggered it |
| A very wide `LLM` span with a huge prompt | A context-size problem; check input tokens |

The "gap" row is the strongest argument for manual spans: whenever you can't explain a gap in the waterfall, wrap the code that ran there.

### Testing your spans

The in-memory exporter makes spans **testable**, just as in the lab's check:

```python
tracing.clear()
assert retrieve("refund") == ["refund policy", "refund form"]
spans = tracing.spans()
assert [s.name for s in spans] == ["retrieve"]
assert spans[0].attributes["query"] == "refund" and spans[0].attributes["hits"] == 2
```

It is worth testing the spans you rely on for alerts or dashboards: that they exist, are named consistently, carry the attributes you query on, and nest correctly.

### The whole answer, in one minute

> "Tracing records a request as a tree of spans, each with a name, start and end time, attributes, parent and status, following OpenTelemetry and OpenInference conventions. Auto-instrumenting LangChain and LangGraph once at startup, with a tracer provider and an exporter such as OTLP behind a batch processor, turns every model call, tool, retriever, chain and graph node into a nested span with inputs, outputs, durations and token counts, and I label them with run names, metadata and tags. For my own logic, retrieval, re-ranking, policy checks, caches and conversation turns, I open spans with `start_as_current_span`, which nest under whichever span is current, add queryable attributes like query, hits or session id, and let errors record themselves. I keep span names stable, avoid personal data and secrets, export in the background without ever breaking requests, flush at shutdown, and test spans with an in-memory exporter. The waterfall then answers where time and tokens went and why a run misbehaved."

### Reading the diagram

Four boxes: `your app`, `spans`, `backend` and `trace view`. **The last box is where all the earlier work pays off: the nested spans, both automatic and handwritten, drawn as a waterfall you can read from the top, with your own steps visible next to the framework's.** Say how a model call becomes a child of your `turn` span, and what a gap in the waterfall tells you to do.

### What an interviewer will push on

*"How do you add your own steps to a trace?"* "Open a span around the logic with `start_as_current_span`, set attributes such as the query and hit count, and let the context manager end it; because it becomes the current span, any auto-instrumented model or tool call inside it nests beneath it, so the tree shows my steps and the framework's together."

*"What would you put on a retrieval span, and why?"* "The query, the number of hits, the top score and the index name, since I'd later filter for zero-hit retrievals or low scores and the trace would show exactly what the model was given when an answer was wrong; I'd keep the attributes small and free of personal data."

> **New words**
> - **Manual instrumentation:** spans you write yourself.
> - **`start_as_current_span`:** opens a span and makes it current.
> - **Current span:** the span new spans attach to as children.
> - **`set_attribute` / `add_event`:** record a detail / a notable moment.
> - **Waterfall:** the trace drawn as time-positioned bars.
> - **Span status:** OK or ERROR.
> - **Cardinality:** how many distinct values an attribute takes.
> - **Gap:** unexplained time between spans.

### Check yourself

**1. Why does a model call inside `with ... start_as_current_span("turn")` appear under `turn`?**
`turn` is the current span when the call starts, so the new span takes it as its parent.

**2. What do you do about an unexplained gap in the waterfall?**
Wrap the code that ran there in a span so it becomes visible.
