## 1
The command starts Langfuse in containers on your computer, so prompts and outputs stay there. You pick the login yourself; nothing is created for you. It needs Docker and a few gigabytes of memory, and can be stopped when you are not using it.

## 2
OpenTelemetry is a vendor-neutral standard, so the same instrumentation can send to another backend by changing the endpoint and credentials. Spans are sent in batches in the background, so a trace may take a few seconds to appear.

## 3
A trace is one request, a session groups the turns of a conversation and a score records quality from a person or an automatic check. Filtering for low scores or slow sessions gives you real failing examples to add to your test set.
