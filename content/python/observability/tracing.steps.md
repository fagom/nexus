## 1
A span is one operation with a start, an end, attributes such as model and token count, and a parent. The spans of one request form a tree. Looking at it shows that an 8 second answer spent 6 in the third model call.

## 2
Turning on an instrumentation library or callback handler records model calls, tool calls and graph nodes with inputs and outputs. Those may contain personal data and secrets, so decide what is captured, masked and for how long it is kept.

## 3
`with tracer.start_as_current_span("rerank") as span:` around your retrieval puts it in the same tree, and `span.set_attribute("docs", 8)` adds detail. Without it, time spent in your own code appears as an unexplained gap between two model calls.
