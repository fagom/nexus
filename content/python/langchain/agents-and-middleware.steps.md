## 1
The agent calls the model, runs any requested tools, feeds results back and repeats until the reply has no tool call. The system prompt says when to use which tool. Set a limit on steps, or a confused model can loop and spend money until something stops it.

## 2
`before_model` can trim history, `wrap_model_call` can retry or switch model, and `wrap_tool_call` can log, time or block. Each is a small hook around one stage, so cross-cutting behaviour stays out of your tools. Order matters when several are stacked.

## 3
A prompt asking “never refund over ₹5,000” is a request. A check in `wrap_tool_call` that rejects the call is a rule, and it holds even if a document the model read tells it otherwise. Put money, deletion and access limits in code.
