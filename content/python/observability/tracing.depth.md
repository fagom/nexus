## Spans and traces

A trace is one request; spans are its steps, nested, each with a start, a duration, inputs, outputs and attributes such as model and token counts. A trace answers the question logs struggle with: what happened, in what order, and where did the time and money go.

## Instrumenting

Wrap meaningful units: retrieval, each model call, each tool call. Record identifiers that let you find a user's complaint: a request id, a session, a release version and the prompt version. OpenTelemetry is the common standard underneath many tools.

## Worked example: a minimal tracer

```python
import contextvars, time, uuid
from contextlib import contextmanager

_current = contextvars.ContextVar("span", default=None)

@contextmanager
def span(sink, name, **attrs):
    parent = _current.get()
    record = {"id": uuid.uuid4().hex, "parent": parent and parent["id"],
              "trace": parent["trace"] if parent else uuid.uuid4().hex,
              "name": name, "attrs": attrs, "error": None}
    token = _current.set(record)
    start = time.perf_counter()
    try:
        yield record
    except BaseException as e:
        record["error"] = type(e).__name__
        raise
    finally:
        record["ms"] = (time.perf_counter() - start) * 1000
        _current.reset(token)
        sink.append(record)
```

`ContextVar` keeps the current span correct across `asyncio` tasks. Failures are recorded and re-raised. A real library adds batching and export; the structure is the same.

## Decisions and trade-offs

- **Record full prompts?** Invaluable for debugging and often sensitive.
- **Sample or keep all?** Sample successes, keep errors and expensive runs.
- **Vendor or open standard?** A standard eases moving later.

## How it fails

- Exporting synchronously, so the tracing service slows or breaks requests.
- Missing context across threads or queues, giving orphan spans.
- Secrets and personal data stored in a second, less protected place.
- Unflushed spans lost when a short process exits.

## In production

Export in the background with a bounded queue that drops rather than blocks. Redact before sending. Set retention, access control and deletion for trace data. Link traces to user feedback, so bad ratings lead directly to the run that caused them.

## Debugging it

A missing span usually means context was not propagated: work moved to another thread, task queue or service and lost its parent. A trace that never appears usually means spans were buffered and the process exited before flushing. Both are worth checking before suspecting the backend. When a trace is present but unhelpful, it is often because every span has a generic name and no attributes. Name spans after what they do and attach the facts you would ask about later: model, token counts, number of results, retry count, user tier.

## Testing it

Use an in-memory exporter and assert on the spans produced by a request: the expected names, the parent relationships, that errors set an error status, and that sensitive values are absent. Instrumentation is code and breaks silently, which is exactly when you need it.

## Sampling and volume

Recording everything is affordable at small scale and not at large scale. Sampling at the start is cheap but drops the rare failures you wanted. Deciding after the trace completes lets you keep all errors and slow requests plus a fraction of the rest, at the price of buffering. Keep attribute values bounded: unbounded identifiers belong in traces and logs, not in metric labels, where each new value creates a new series.

## Interview follow-ups

**Logs, metrics or traces?** Metrics say that something is wrong and how often, traces say where time went in one request, logs give detail at a point. They work best when they share identifiers.

**What should never be in a span?** Secrets, and personal data you have no reason and no permission to keep. Mask before export, because after that the copy is out of your hands.

**Why a standard such as OpenTelemetry?** Instrument once and choose or change the backend later.

## Under load

Instrumentation must not become the outage. Export in batches on a background thread, bound the buffer, and drop spans when it is full instead of slowing requests; count what you drop. Flush on shutdown with a deadline. Propagate the trace context through HTTP headers and queue messages so one request can be followed across services, and put the trace id in logs and in error responses, so a user's report leads straight to the trace.

## What to alert on

Alert on symptoms users feel, such as error rate, slow percentiles and failed runs, and use traces to find causes. An alert on every slow span trains people to ignore alerts.

## Check yourself

A request takes nine seconds and the trace shows a model call of two seconds and retrieval of one. Say where the rest may be hiding, and which spans or attributes you would add to find it. Queueing, retries, sequential tool calls and work outside any span are the usual answers.

Then say which of these you could have seen from metrics alone.
