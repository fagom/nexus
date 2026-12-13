## Choosing a model

`init_chat_model("claude-sonnet-5-5", model_provider="anthropic")` returns a model object. In these labs `nexus_lab.model(...)` stands in: scripted for repeatable checks, or your real model with "Run with real model".

## Statelessness

Memory is something you build: keep the message list and send it again, trimming or summarising as it grows.
