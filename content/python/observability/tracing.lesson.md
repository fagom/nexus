---
title: Where's my parcel?
level: advanced
minutes: 10
summary: "\"Your parcel is on its way\" helps nobody. \"Received in Pune 9:14, sorted 11:02, stuck in Nagpur since then\" does. A trace is this page for a request. How to read one, how to make one, and what mustn't be in it."
outcomes:
  - Read a trace and find the slow or wrong step
  - Record your own code with OpenTelemetry
  - Tell traces, logs and metrics apart
  - Keep personal data out
key_points:
  - A trace is one request. A span is one step in it, with beginning, end and parent.
  - With agents you look for the first wrong step, not the last.
  - OpenTelemetry is the standard. Record once, evaluate anywhere.
  - Traces contain everything users write. Mask first.
references:
  - {kind: docs, title: "Traces", url: "https://opentelemetry.io/docs/concepts/signals/traces/", source: OpenTelemetry, minutes: 12, why: "Spans, context and attributes, explained by the standard itself."}
  - {kind: docs, title: "Semantic conventions for generative AI", url: "https://opentelemetry.io/docs/specs/semconv/gen-ai/", source: OpenTelemetry, minutes: 10, why: "How to name model, tokens and tools, so that every tool understands it."}
  - {kind: code, title: "OpenInference", url: "https://github.com/Arize-ai/openinference", source: Arize, minutes: 8, why: "Records LangChain, LangGraph and many others automatically."}
interview:
  - q: How do you debug an agent that gives wrong answers?
    level: intermediate
    a: "I open the trace of the failed run and read from the top. I look for the first step at which something's wrong, not for the last. Often a tool has returned something empty or old, and everything after it is only a consequence. For each step I see input and output. Then I turn this case into a test. If I read twenty of them, I usually see two or three patterns that explain most of it."
  - q: What's the difference between logs, metrics and traces?
    level: beginner
    a: "Metrics are numbers over time, they tell me that something's wrong, p95 is rising. Traces show where in a single request the time or the error is. Logs are single events with details, they often tell me why. I connect them through the trace ID, which I also write into the logs."
---
You're waiting for a parcel. Page A says: "On its way." Page B says:

> 9:14 received in Pune · 11:02 sorted · 11:40 in the lorry · **since 18:20 in Nagpur**

With B you know at once where it's stuck. Nobody has to ring round all the depots.

A **trace** is page B, for a request to your application. Each line is a **span**: name, beginning, end, and what it belongs to.

:::slides
title: "\"Why did this take 9 seconds?\""
frames:
  - title: "Without a trace"
    text: "One number. You suspect the model."
    viz:
      - {type: table, rows: [request], cols: [duration], cells: [["9.1 s"]], tones: {"0,0": bad}}
  - title: "With a trace"
    text: "Not the model! `search_orders` took 6.8 seconds. An index is missing in the database."
    viz:
      - {type: table, rows: [request, "├ model 1", "├ search_orders", "└ model 2"], cols: [start, duration], cells: [["0.0", "9.1 s"], ["0.0", "0.9 s"], ["0.9", "6.8 s"], ["7.7", "1.4 s"]], tones: {"2,1": bad}}
:::

## Record it yourself

**OpenTelemetry** is the open standard for this. You write your code once, and later decide where the data goes (Langfuse, Jaeger, Grafana, a paid service).

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

memory = InMemorySpanExporter()                         # for trying out
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(memory))
tracer = provider.get_tracer("shop")

def search_orders(user: str) -> list[str]:
    with tracer.start_as_current_span("search_orders") as span:
        found = ["A-17", "A-18"]
        span.set_attribute("orders.count", len(found))
        return found

with tracer.start_as_current_span("request"):
    search_orders("asha")

[(s.name, s.parent is not None) for s in memory.get_finished_spans()]
# [('search_orders', True), ('request', False)]
```

Who belongs to whom is recorded by itself: whatever is started within a `with` becomes a child. In operation, take `BatchSpanProcessor` with an OTLP exporter, it sends in bundles and doesn't hold up the request.

**LangChain and LangGraph** needn't be recorded by hand:

```python
from openinference.instrumentation.langchain import LangChainInstrumentor

LangChainInstrumentor().instrument(tracer_provider=provider)
```

From now on every model call, every tool and every node is a span, with input, output and tokens.

:::quiz
questions:
  - q: "An agent gave a wrong price. In the trace: (1) model, (2) search_price → \"[]\", (3) model: \"The price is ₹499\". Where's the mistake?"
    options: ["It begins in step 2: the search returned nothing, without saying so clearly. Step 3 is the consequence", "In step 3, the model invents things", "In step 1", "Can't be said"]
    answer: 1
    why: "Repair 2 first: \"No product with this name. Similar: …\". Then usually 3 is right too. Always search for the **first** wrong step."
  - q: "You see many spans without a parent, though they belong to one request. The cause?"
    options: ["Too many spans", "The tool is faulty", "Normal", "The context was lost, for example in a new thread, a queue, or a second service without a traceparent header"]
    answer: 4
    why: "Between services the trace ID travels in the `traceparent` header. In a queue you have to pack it into the message."
:::

## What should be in a span?

:::sort
prompt: Attribute, or better not?
buckets: [Attribute, Better not]
items:
  - {text: "Model name and number of tokens", into: Attribute, why: "Without this, no cost evaluation."}
  - {text: "The version of the prompt", into: Attribute, why: "\"Since when has it been worse?\" can only be answered like this."}
  - {text: "User ID (an internal number)", into: Attribute, why: "To find what happened to this customer."}
  - {text: "Card number from the chat", into: Better not, why: "Mask it **before** sending. Whoever may see traces would otherwise see everything."}
  - {text: "The API key", into: Better not, why: "Happens more often than you think, when whole request objects are recorded."}
:::

:::note
kind: warning
title: A trace is a copy of the conversation
text: "With LLMs, prompts and answers are in it, so everything people entrust to your bot. Settle three things beforehand: what's masked, who's allowed to look, after how many days is it deleted."
:::

## Three tools, three questions

:::compare
title: Metric, trace, log
tabs:
  - label: Metric
    text: |
      **Is something wrong?** "p95 has been rising since 14:00." One number per minute, cheap, good for alarms.
  - label: Trace
    text: |
      **Where?** "In `search_orders`, with customers with many orders."
  - label: Log
    text: |
      **Why?** "`timeout after 5000 ms, query plan: Seq Scan`." Write the trace ID in it, then you get from the span to the log line.
:::

With a lot of traffic you don't keep everything: **all with errors, all the slow ones, and 5% of the rest.** That decision only makes sense at the end of a request, when you know how it turned out (*tail sampling*).

:::order
prompt: "An agent misbehaves. How do you find the cause?"
items:
  - "Collect 20 failed runs"
  - "Read each from the top to the first wrong step"
  - "Write one line on it: what was wrong?"
  - "Group the lines"
  - "Tackle the largest group"
  - "Turn two or three of them into tests"
why: "An hour of reading beats a week of guessing. It's often two causes that make up two thirds."
:::

:::video
youtube_id: A-nbuPugjxo
title: "Traces vs Spans Explained (with real examples)"
channel: Better Stack
minutes: 7
why: "The terms on a real request, with the waterfall view that you'll see in every tool."
:::

:::think
prompt: |
  Asha complains: "Yesterday at three your bot told me something wrong." You have 40,000 traces from yesterday. What must you have recorded so that you find hers in one minute? And what if you didn't?
answer: |
  You need:

  - **The user ID** as an attribute (the internal one, not the email address). Filter: user + between 14:30 and 15:30. Three or four conversations are left.
  - **The conversation ID** (session), to see the whole exchange and not only one question.
  - Even better: a **trace ID in the interface**. Small, under each answer, or in the "report an error" button. Then she doesn't need to describe anything, the report contains the exact place.
  - The **version** of prompt, model and code. Otherwise you try to reproduce it with today's version, and it works.

  If you didn't: full-text search over the answers, by time. Laborious, and with sampling (5%) it's probably not there at all. So **always keep** those with a complaint, thumbs down or an error.

  Do this exercise before going live: play a complaint through. Ask a colleague to have a bad conversation, and stop the time until you've found it. Whatever's missing then, you'd have missed in the first real case.
:::
