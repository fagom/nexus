## Why stream

A multi-step run can take many seconds. Streaming shows progress and lets the user stop a wrong turn early. `graph.stream(input, config, stream_mode=...)` offers `values` (the whole state after each step), `updates` (what each node changed), `messages` (model tokens) and `custom` (whatever your nodes send with `get_stream_writer`).

## Delivering to clients

Over HTTP, server-sent events are a simple one-way channel. WebSockets are for two-way traffic. Proxies may buffer responses, which silently turns streaming into one late reply, so test through the real network path.

## Worked example

```python
from langgraph.config import get_stream_writer

def index_documents(state):
    write = get_stream_writer()
    done = 0
    for doc in state["docs"]:
        process(doc)
        done += 1
        write({"progress": done, "total": len(state["docs"])})
    return {"indexed": done}

def relay(graph, data, config, send):
    for mode, chunk in graph.stream(data, config, stream_mode=["updates", "custom"]):
        if mode == "custom":
            send("progress", chunk)
        else:
            send("step", list(chunk))
```

With a list of modes each item is a pair of mode and chunk. The relay forwards step names, not their full contents, so internal state is not exposed to the browser.

## Decisions and trade-offs

- **Tokens or steps?** Tokens feel fast; steps explain what is happening.
- **Stream then check, or check then show?** Moderation on a finished reply conflicts with showing it live. Higher-risk output may need to wait.
- **Verbosity** helps developers and overwhelms users.

## How it fails

- A disconnected client while the run continues, spending money for nobody.
- A slow consumer causing memory to build up.
- An error half way, leaving a partial answer that looks complete.
- Leaking prompts or other internal data through `values` mode.

## In production

Send an explicit final event, so the client can tell completion from a dropped connection. Cancel the run when the client leaves, unless the work must finish. Send periodic keep-alives through proxies. Measure time to first output as well as total time.

## Debugging it

If nothing streams until the end, something is buffering. Check the chain from model to browser: the model call must stream, the graph must be consumed with a streaming mode, the server must flush each event, and no proxy in between may collect the response. Test each hop on its own with a command-line client before blaming the graph.

If you see more than you expected, you are probably forwarding a mode that carries whole state. Filter by event type on the server, and never pass internal state to a browser just because it was convenient.

## Testing it

Collect the events of a run with a scripted model and assert on their order and types. Test that exactly one final event is sent on success, on error and on cancellation, and that cancelling stops further model calls. A client that disconnects should not leave a run spending money.

## Designing the protocol

Give each event a type and keep the set small: progress, token, result, error, done. Include a run identifier and a sequence number so a client can discard stale events and resume after a reconnect. Tokens are provisional: if a later step rejects the draft or a guardrail fires, the interface needs a way to replace what was shown, so decide whether to stream unchecked text at all. Watch time to first event as well as total time, since streaming mainly improves the former.

## Interview follow-ups

**Server-sent events or WebSockets?** Server-sent events suit one-way output over ordinary HTTP. Use WebSockets when the client must send during the run, for example to interrupt or add input.

**What if the consumer is slow?** Bound the buffer. Either apply back-pressure or drop intermediate progress and keep the final result, which is stored so it can be fetched again.

## Under load

Each open stream holds a connection, often for tens of seconds, so capacity is measured in concurrent connections rather than requests per second. Check the limits of your load balancer and server, send a small heartbeat during long silent steps so idle connections are not closed, and compress carefully, because compression can hold back small events. Do not tie the life of the run to the life of the connection if the result matters: run it independently, store events, and let a reconnecting client continue from the last one it saw.

## Security

A stream is an output channel like any other. Apply the same authorisation to subscribing as to reading the stored result, and make run identifiers impossible to guess. Never stream prompts, tool arguments or other users' data by accident through a debug mode left on.

## Check yourself

List the events your interface needs for a two-minute run, and what it shows for each. Then say what happens on a page reload, a lost connection, a cancel button and a failure at the last step. If any answer is "the spinner keeps turning", the protocol is missing an event.

Also decide what is stored when the run ends, so that a user who returns tomorrow sees the same result they watched arrive.
