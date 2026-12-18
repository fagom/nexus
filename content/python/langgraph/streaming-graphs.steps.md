## 1
### Updates: per node

Think of ordering a **thali at a busy restaurant**. In one version, you sit at an empty table for 25 minutes and then the entire meal arrives at once; you have no idea whether the kitchen forgot you. In the other, the waiter brings the water first, then the starter, then the main, and you can see things moving. The total time is the same, but the second feels faster and tells you the order is alive. **Streaming** does that for an AI application: instead of making the user wait for the final result of a multi-step graph, you hand them **progress as it happens**.

The caption: *"`stream(inputs, stream_mode="updates", version="v2")`"*. The picture shows one box: `graph`.

### Why graphs especially need streaming

A plain model call takes a few seconds. A graph run may include a retrieval, three model calls, a tool, a human approval and a loop: easily 30 seconds or more. Without streaming, the interface looks frozen. Streaming gives you:

| Benefit | Example |
|---|---|
| **Perceived speed** | The first words appear within a second even if the full answer takes 20 |
| **Progress display** | "Searching... Reading 3 sources... Drafting..." |
| **Early abort** | The user sees it going wrong and cancels |
| **Debugging** | Watch which node ran and what it returned |
| **Partial results** | Show the retrieved sources while the answer is still being written |

### `invoke` versus `stream`

`invoke` runs to the end and returns the final state. `stream` is a **generator** (the iterators lesson): you loop over it and get a chunk each time something happens.

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    n: int

def work(s: State):
    return {"n": s["n"] * 10}

g = StateGraph(State)
g.add_node("work", work)
g.add_edge(START, "work")
app = g.compile()

for chunk in app.stream({"n": 2}, stream_mode="updates", version="v2"):
    print(chunk["type"], chunk["data"])
# updates {'work': {'n': 20}}
```

With `version="v2"`, each chunk is a small dictionary: `type` names the **stream mode** that produced it, `data` carries the payload, and `ns` the namespace (empty for the main graph, filled for subgraphs). In the older shape (no `version`), a single mode yields the payload alone: `{'work': {'n': 20}}`; asking for several modes yields tuples. The v2 shape is the same regardless of mode count, which makes code simpler. Our lab uses `version="v2"`.

### Stream modes

| Mode | What each chunk contains | Typical use |
|---|---|---|
| **`updates`** | `{node_name: what_that_node_returned}` after each node | Progress UIs, debugging, logging |
| **`values`** | The **full state** after each step | Rendering the current picture of the run |
| **`messages`** | `(message_chunk, metadata)` for each model token | Typing-effect chat |
| **`custom`** | Whatever your nodes emit with `get_stream_writer()` | Progress bars, partial results (step 2) |
| **`debug`** | Detailed events about tasks and checkpoints | Deep troubleshooting |
| **`checkpoints`** | Saved checkpoints as they are made | Audit and replay UIs |

### Updates versus values, on a real run

Take the state graph from earlier lessons: `clean` then `count`. The `updates` stream shows **only what each node returned**:

```
{'clean': {'text': 'a b', 'log': ['clean']}}
{'count': {'log': ['words=2']}}
```

The `values` stream shows the **whole state after each step** (here, it ends with `{'text': 'a b', 'log': ['clean', 'words=2']}`, and in our `n` example it gives `{'n': 2}` first (the input) then `{'n': 20}`):

```python
[(c["type"], c["data"]) for c in app.stream({"n": 2}, stream_mode="values", version="v2")]
# [('values', {'n': 2}), ('values', {'n': 20})]
```

Choose by what the screen needs:

| If the UI shows | Use |
|---|---|
| "Step done: retrieve" (a progress timeline) | `updates` |
| The current contents of the state (a chat transcript that grows) | `values` |
| Typing word by word | `messages` |
| A progress bar or partial findings | `custom` |

`updates` is smaller and cheaper (just the changes); `values` repeats the full state every step, which can be heavy when the state holds long message histories.

### Combining modes in one stream

Pass a **list** of modes and every chunk says which one it belongs to:

```python
for chunk in app.stream({"n": 3}, stream_mode=["updates", "custom"], version="v2"):
    print(chunk["type"], chunk["data"])
```

This is what the lab does, and step 2 shows the output. One stream, one loop, several kinds of event: the UI branches on `chunk["type"]`.

### Where streaming is consumed

A server turns the generator into a network stream: **Server-Sent Events (SSE)** or WebSocket messages. A FastAPI endpoint, for example, iterates the stream and sends each chunk as an `event: update` line; the browser's `EventSource` shows it. The same generator drives a terminal progress display or a log. Design notes:

- **Serialise chunks** deliberately: state may contain objects (messages, Pydantic models) that need converting to JSON, and shouldn't contain secrets you wouldn't show the user
- **Apply the user's permissions** to what is streamed, exactly as to the final answer
- **Handle disconnects**: if the client goes away, stop work you can cancel; with a checkpointer the run can be resumed or inspected later
- **Backpressure**: a slow client shouldn't make the graph wait forever; buffer sensibly, or drop progress events but never the final result

### Async streaming

For web servers use the async twin, `astream`, in an `async for` loop (the asyncio lesson):

```python
async for chunk in app.astream({"n": 2}, stream_mode="updates", version="v2"):
    print(chunk["data"])        # {'work': {'n': 20}}
```

It lets one worker process serve many streaming clients concurrently, because each waits on I/O rather than a thread.

### Interrupts and streaming

When a graph pauses (the human-in-the-loop lesson), the stream ends with the interrupt; you then show the question and later start a new stream with `Command(resume=...)`. A good UI treats a paused run as a normal, visible state: "Waiting for your approval."

### Reading the diagram

One box: `graph`. **A graph is a sequence of steps; streaming opens a window onto them, so each finished step is reported as it completes rather than only when the whole run ends.** Say what an `updates` chunk contains compared with a `values` chunk, and which you would use for a "step done" timeline.

### What an interviewer will push on

*"What stream modes does LangGraph offer and how do you choose?"* "`updates` emits each node's returned changes, good for progress timelines; `values` emits the full state after each step, good for rendering the current state; `messages` streams model tokens; `custom` carries events my nodes emit, like progress; and `debug` gives internals. I can combine modes in a list and branch on the chunk's type."

*"Why stream a multi-step agent at all?"* "It cuts perceived latency, shows progress so the user knows it's alive, lets them cancel early, and gives developers visibility into which step produced what; the total time is unchanged, but waiting feels shorter and is less opaque."

> **New words**
> - **Streaming:** delivering progress as it happens.
> - **`stream` / `astream`:** generators of run events (sync / async).
> - **Stream mode:** which kind of event to receive.
> - **`updates` / `values`:** per-node changes / the full state.
> - **`version="v2"`:** the unified chunk format with `type`, `data`, `ns`.
> - **SSE:** Server-Sent Events, a one-way browser stream.
> - **Chunk:** one event from the stream.
> - **Perceived latency:** how long waiting feels.

### Check yourself

**1. Which stream mode reports only what each node returned?**
`updates`.

**2. What does a v2 chunk's `type` field tell you?**
Which stream mode produced the chunk, so you can branch on it.

## 2
### Custom: progress

The caption: *"`get_stream_writer()({"done": 3})`"*. The picture adds `events`: `graph → events`.

### Events you invent

`updates` tells you a node *finished*. Often a node does a long job and you want to report **progress inside it**: "downloaded 3 of 10 pages", "found 14 matches so far". A node can emit its own events during its work with the **stream writer**:

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START
from langgraph.config import get_stream_writer

class State(TypedDict):
    n: int

def work(s: State):
    write = get_stream_writer()                     # a function that emits a custom event
    for i in range(s["n"]):
        write({"progress": i + 1})                  # any JSON-friendly payload
    return {"n": s["n"] * 10}

g = StateGraph(State)
g.add_node("work", work)
g.add_edge(START, "work")
app = g.compile()

for chunk in app.stream({"n": 3}, stream_mode=["updates", "custom"], version="v2"):
    print(chunk["type"], chunk["data"])
# custom {'progress': 1}
# custom {'progress': 2}
# custom {'progress': 3}
# updates {'work': {'n': 30}}
```

Walk through what happens:

1. `get_stream_writer()` returns a small function tied to the current run. Call it with any value to emit a **custom** event
2. Each `write(...)` event is delivered **immediately**, while the node is still running, not at the end
3. Three progress events arrive first, and **then** the node finishes and its `updates` chunk arrives (`n` went from 3 to 30)
4. Both kinds of event came through **one** loop, because we asked for the two modes together, and each says what it is in `chunk["type"]`

Without the `"custom"` mode in the list, the events would still be emitted but nobody would receive them: you'd see only the `updates` line. And if you request `"custom"` but a node never calls the writer, nothing arrives for it; the writer is opt-in.

### Collecting what you need from one stream

The lab's task is a small, common job: run the graph once and return both the progress values and the final result.

```python
def run(app, n):
    progress, final = [], None
    for chunk in app.stream({"n": n}, stream_mode=["updates", "custom"], version="v2"):
        if chunk["type"] == "custom":
            progress.append(chunk["data"]["progress"])
        else:
            final = chunk["data"]["work"]["n"]
    return progress, final

print(run(app, 4))        # ([1, 2, 3, 4], 40)
```

`run` loops once, **branches on the chunk type**, collects progress events into a list, and reads the final `n` from the `updates` chunk for node `work`. That is the shape of nearly every consumer: a loop with an `if` per event type, turning events into UI updates.

Two details worth noticing: the `updates` chunk's `data` is `{node_name: returned_dict}`, hence `chunk["data"]["work"]["n"]`; and if the graph had several nodes you'd see several `updates` chunks and might want the *last*, or switch to `values` mode for the final state.

### What to emit as custom events

| Event | Payload example | UI |
|---|---|---|
| **Progress count** | `{"stage": "download", "done": 3, "total": 10}` | Progress bar |
| **Status message** | `{"status": "Checking 14 claims..."}` | Status line |
| **Partial result** | `{"source": {"title": "...", "url": "..."}}` | Show sources as found |
| **Metrics** | `{"tokens_used": 1830}` | Live cost meter |
| **Thinking summary** | `{"note": "Comparing refund policies"}` | "What it's doing" text |
| **Warnings** | `{"warning": "Source skipped: timeout"}` | A note, not an error |

Keep payloads **small and structured** with a `kind` field, so the front end can switch on it. Don't stream secrets, raw private data, or the model's hidden chain of thought; a status line saying what the system is doing is enough, and the same permission rules apply as to the final output.

### The writer in different places

- **Inside nodes**: as above, via `get_stream_writer()` (inside a node, called during the run)
- **Inside tools**: a tool called from an agent can use the same function to report what it's doing ("page 3 of 12") while the model waits for the result
- **Without a stream**: if nobody is streaming (you called `invoke`), the writer calls are harmless no-ops, so the same node works in both modes, and you don't need two code paths

### Progress for loops and fan-out

Combine custom events with the routing lesson's patterns:

```python
def check(s):
    write = get_stream_writer()
    write({"kind": "round", "round": s["round"], "score": s["score"]})      # one event per lap
    ...

def worker(s):                                                               # a fan-out task from Send
    get_stream_writer()({"kind": "item_done", "item": s["item"]})            # fires once per item
```

With a `Send` fan-out of 200 items, the UI can show "37 of 200 done" by counting `item_done` events; with a draft-check loop it can show each round's score as it arrives. Events from parallel tasks interleave, so don't assume order; include ids.

### Throttling and cost

Streaming isn't free: every event is serialised, sent and processed. A loop writing an event per iteration over a million items floods the connection. **Rate-limit** progress (emit every 100 items, or at most every 200 ms), and send **absolute counts** (`done: 300, total: 1000`) rather than increments, so a dropped event doesn't corrupt the display.

### Testing

Streaming code is easy to test because the stream is a plain generator: collect all chunks into a list and assert on it. The lab's check, `run(app, 4) == ([1, 2, 3, 4], 40)`, verifies the event order (progress before the update) and the final value in one line. Add tests for: no custom events when the writer is never called, the same node under `invoke` (no failure), and a run with an exception midway (the stream raises; your consumer must clean up).

### Reading the diagram

Two boxes: `graph` and `events`. **The arrow from the graph to the events box is the stream writer: events leave the node while it is still working, unlike the node's returned state, which only counts when the node ends.** Say in what order our lab's chunks arrive for `n=3`, and what you'd see if you requested only the `updates` mode.

### What an interviewer will push on

*"How do you report progress from inside a long-running node?"* "I call `get_stream_writer()` in the node and emit small structured events as work proceeds, and the caller requests `stream_mode` that includes `custom`; those events arrive while the node runs, separate from the `updates` chunk that comes when it finishes, and the writer is a harmless no-op under `invoke`."

*"What would you put in a custom event and what would you avoid?"* "Compact structured payloads: stage, counts, partial results and status text with a kind field, throttled and absolute rather than incremental; I avoid secrets, raw private data and hidden reasoning, and I apply the same permission checks as for the final answer."

> **New words**
> - **`get_stream_writer()`:** returns a function that emits custom events.
> - **Custom mode:** the stream mode carrying your own events.
> - **Progress event:** a report of partial completion.
> - **Throttling:** limiting how often events are sent.
> - **Absolute count:** `done: 300` rather than `+1`.
> - **No-op:** a call that does nothing harmful when unused.
> - **Interleaving:** events from parallel tasks arriving mixed.
> - **Discriminator (`kind`):** a field naming the event type.

### Check yourself

**1. For `n=3` in the lab graph, which chunk comes last?**
The `updates` chunk for the `work` node (`{'work': {'n': 30}}`), after the three progress events.

**2. What happens to writer calls when you use `invoke` instead of `stream`?**
Nothing harmful; they do nothing, so the node works either way.

## 3
### Tokens: `messages` mode

The caption: *"Model output as it is generated."* The picture's last box: `UI`.

### The typing effect

When people say "streaming" for a chatbot they mean this: the answer appearing **word by word**. A language model produces text one **token** (a piece of a word) at a time; waiting for the full reply before showing anything would make a 300-word answer feel like a 12-second blank. With `stream_mode="messages"`, LangGraph hands you each token chunk **as the model emits it**, from any model call anywhere inside the graph:

```python
import nexus_lab
from langgraph.graph import StateGraph, START, MessagesState

mm = nexus_lab.model(["alpha beta gamma delta"])     # a scripted model that streams word by word

def chat(s: MessagesState):
    return {"messages": [mm.invoke(s["messages"])]}

g = StateGraph(MessagesState)
g.add_node("chat", chat)
g.add_edge(START, "chat")
app = g.compile()

for chunk in app.stream({"messages": [("user", "hi")]}, stream_mode="messages", version="v2"):
    message_chunk, meta = chunk["data"]
    print(repr(message_chunk.content), meta["langgraph_node"])
# 'alpha ' chat
# 'beta ' chat
# 'gamma ' chat
# 'delta' chat
# '' chat
```

Each chunk's `data` is a pair: an **`AIMessageChunk`** carrying a little text (here one word; with a real model, often a token or a few characters), and a **metadata** dictionary describing where it came from: the node name (`langgraph_node`), the model, tags and more. The final empty chunk marks the end of the message (it often carries the usage information at the end).

Notice something about the node: it called `mm.invoke(...)`, **not** `mm.stream(...)`. You don't have to change the node to make tokens stream: LangGraph watches model calls inside nodes and forwards their tokens when you ask for `messages` mode. (A model must itself support streaming, which all major providers' chat models do.)

### Assembling the chunks for display

Chunks add up (the LangChain messages lesson showed that `AIMessageChunk` supports `+`). A simple consumer builds the reply for the screen:

```python
text = ""
for chunk in app.stream(inputs, stream_mode="messages", version="v2"):
    message_chunk, meta = chunk["data"]
    if meta["langgraph_node"] == "chat" and message_chunk.content:
        text += message_chunk.content
        render(text)                       # update the screen with what we have so far
```

In a web app you'd send each piece to the browser as it arrives (an SSE event per chunk) and append it to the displayed message.

### Filtering: only the chunks you want to show

A real graph contains **several** model calls, and not all should reach the user's screen: a router that classifies, a grader that scores, a query-rewriter, then the final writer. In `messages` mode all their tokens arrive. You choose with the metadata:

| Filter on | Example |
|---|---|
| `meta["langgraph_node"]` | Only show tokens from the `answer` node |
| `meta["tags"]` | Tag the final model call (`model.with_config(tags=["final"])`) and show only tagged chunks |
| Chunk type | Skip chunks with tool-call fragments, show text |

Forgetting this is the classic bug: users see the router's internal JSON ("{\"route\": \"billing\"}") flash by before the real answer. Always filter to the node or tag meant for display.

### Tool calls stream too

When the model decides to call a tool, its chunks contain **tool call fragments** (the function name and JSON arguments arriving in pieces) rather than text. A UI can show "Calling search..." from the node metadata or from `updates`, while the arguments assemble. After the tool runs, the next model call streams text as usual.

### Mixing modes: the full chat experience

A polished chat interface combines modes in one stream:

```python
for chunk in app.stream(inputs, stream_mode=["messages", "updates", "custom"], version="v2"):
    kind = chunk["type"]
    if kind == "messages":
        token, meta = chunk["data"]
        if meta["langgraph_node"] == "answer":
            ui.append_text(token.content)               # typing effect
    elif kind == "updates":
        ui.set_status(f"{list(chunk['data'])[0]} finished")     # "retrieve finished"
    elif kind == "custom":
        ui.show_event(chunk["data"])                    # sources, progress bars
```

This is the graph from the diagram: `graph → events → UI`: the graph runs, the events (tokens, updates, custom) flow out, and the UI renders each kind in its place.

### Cancellation, errors and partial output

- **Cancellation**: if the user presses stop, stop iterating and close the stream; the generator's cleanup cancels the in-progress work, so you stop paying for unused tokens. Streamed text already shown can be kept, flagged as incomplete
- **Errors midway**: the stream raises when a node fails; show what was already produced plus a clear error, and retry or resume from the last checkpoint if you have one
- **Moderation**: a safety filter that needs to see the **whole** answer can't approve tokens already on screen: either buffer (losing the typing effect), moderate on the fly in small windows, or accept a small delay for sensitive products
- **Structured output**: a JSON answer is only valid when complete; stream it as raw text for display only if the UI can cope, or wait for the final parsed object
- **Tool-loop agents**: tokens stream during each model call, so the user sees a few sentences, then a pause while a tool runs, then more; show the tool status so the pause isn't mysterious

### Latency numbers worth knowing

Illustrative figures (they vary widely by model and load): a model might take about 0.5 s to the **first token** and then produce 50 to 100 tokens per second. A 400-token answer takes roughly 4 to 8 seconds in full, but with streaming the first words appear after about half a second. So the time that matters to the user shifts from "total time" to **time to first token** (TTFT), the number to track and improve (smaller prompts, caching, a faster model, fewer steps before the answer node).

### Putting the whole lesson together

| Need | Mode | Chunk you read |
|---|---|---|
| "Step X finished" timeline | `updates` | `{node: returned}` |
| Always-current state | `values` | the full state |
| Typing effect | `messages` | `(AIMessageChunk, metadata)` |
| Progress bars, partial results | `custom` | whatever the node wrote |
| Troubleshooting | `debug` | internal task and checkpoint events |
| Everything above | a list of modes | branch on `chunk["type"]` |

### Testing token streaming

With a scripted model the tokens are deterministic: the test above shows exactly four word chunks and an empty end marker from node `chat`. Assert that: tokens from the *intended* node are the only ones displayed (give the graph a hidden grader node that also calls a model and check it is filtered out), that joining the chunks equals the final message's content, and that stopping early closes the stream cleanly. These are cheap, offline tests, because no real model is called.

### The whole answer, in one minute

> "A multi-step graph can take many seconds, so I stream it: `app.stream(inputs, stream_mode=..., version='v2')` yields chunks with a type, data and namespace. `updates` gives each node's returned changes for progress timelines, `values` gives the full state after each step, `messages` gives model token chunks with metadata like the node name for the typing effect, `custom` carries events my nodes emit with `get_stream_writer()`, such as progress counts and partial sources, and I can request several modes at once and branch on the chunk type. I filter token chunks by node or tag so internal router and grader outputs never reach the screen, throttle and structure custom events, apply the same permissions as the final answer, stop iterating on cancel, handle midway errors, and use the async `astream` on servers. I track time to first token rather than only total time, and test streams as plain generators with scripted models."

### Reading the diagram

Three boxes: `graph`, `events` and `UI`. **The graph emits events (updates, custom events and tokens), the middle box is the stream that carries them, and the UI box turns each kind into something visible: a status line, a progress bar or text appearing word by word.** Say which metadata field you'd use to keep a router's tokens off the screen, and what time to first token measures.

### What an interviewer will push on

*"How do you stream an LLM answer token by token from a LangGraph agent?"* "Use `stream_mode='messages'` (alone or in a list) so LangGraph forwards the tokens from model calls inside nodes as `(AIMessageChunk, metadata)` pairs without changing the nodes; I filter by `langgraph_node` or a tag so only the final answer's tokens are shown, concatenate the chunks for display and send them to the browser over SSE or a WebSocket."

*"What problems come with streaming?"* "Internal model calls leaking onto the screen unless filtered; moderation and structured output that need the complete text; cancellation and mid-stream errors; backpressure on slow clients; and serialising state safely. I handle them with filtering, buffering or windowed checks, clean cancellation, error events and permissioned, structured payloads."

> **New words**
> - **Token chunk:** a small piece of model output.
> - **`AIMessageChunk`:** a streamed fragment of an AI message.
> - **`messages` mode:** the stream mode for model tokens.
> - **`langgraph_node`:** metadata naming the node that produced a chunk.
> - **Tag:** a label attached to a model call for filtering.
> - **Time to first token (TTFT):** wait until the first piece appears.
> - **Backpressure:** a slow consumer holding up a fast producer.
> - **Cancellation:** stopping a run on request.

### Check yourself

**1. Which metadata key tells you which node a token came from?**
`langgraph_node`.

**2. Why filter token chunks before showing them?**
A graph can contain several model calls, such as routers and graders, whose output should not appear to the user.
