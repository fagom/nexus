## Messages

A conversation is a list of messages with roles: a system message sets behaviour, human messages carry input, AI messages carry the model's replies and tool calls, and tool messages carry results. The model sees only what is in the list you send.

## Calls

`invoke` returns one AI message, `stream` yields chunks, `batch` runs several inputs concurrently. The reply carries `usage_metadata` with token counts when the provider reports them, which is what cost is computed from.

## Context is a budget

Every turn resends the history, so long conversations grow in cost and latency, and eventually exceed the window. Options are trimming old turns, summarising them, or retrieving only relevant pieces. Each loses something: decide what must always survive, such as the system instructions and the user's stated constraints.

## Parameters

Temperature controls randomness; a low value suits extraction and classification but does not guarantee identical replies. A maximum output length bounds cost and can cut a reply off, so check the stop reason rather than assume completeness.

## Worked example: a wrapper that is safe to ship

```python
def ask(model, history, question, keep=10):
    system = [m for m in history if m.type == "system"]
    recent = [m for m in history if m.type != "system"][-keep:]
    reply = model.invoke(system + recent + [("human", question)])
    used = reply.usage_metadata or {}
    return reply.text, used.get("input_tokens", 0), used.get("output_tokens", 0)
```

The system message is preserved however long the chat becomes. Trimming by message count is the simplest rule; trimming by tokens is more accurate, and care is needed not to separate a tool call from its result. The token counts are returned so the caller can record them.

## Decisions and trade-offs

- **Which model?** Trade quality against latency and price per task, not once for the whole system.
- **Stream or wait?** Streaming improves the perceived speed and complicates validation of the whole reply.
- **One provider or several?** An abstraction eases switching; behaviour still differs, so evaluate each.

## How it fails

- Forgetting that the model is stateless and losing context between calls.
- Histories that grow until requests are rejected.
- Rate limits and timeouts treated as impossible.
- Parsing free text with regular expressions that break when wording changes.
- Model output trusted as fact or executed directly.

## In production

Set a timeout and a small number of retries with backoff. Record model name, tokens, latency and outcome per call, and put a spending limit and alert in place. Decide what may be sent to an external provider, and redact what may not. Pin the model version where the provider allows, and re-run your evaluations before changing it, since a newer model can behave differently on your prompts.

## Debugging it

Most surprising model behaviour is explained by the request, so look at that first. Print or trace the exact list of messages that was sent, not the code that was meant to build it. Common finds are a system prompt that was added twice, a history that was truncated from the wrong end, a tool result whose call was trimmed away, and a variable that was still an unfilled placeholder. Then check the response's metadata: a finish reason that says the output hit its length limit explains "the model stops mid-sentence" without any mystery, and token usage that is far above what you expected usually means something large is being resent every turn.

Change one thing at a time and re-run the same input several times. A single good answer after an edit proves little, because the same prompt can produce different text on different runs.

## Testing it

Put your own code behind an interface that accepts any chat model, then test it with a scripted fake that returns chosen replies. That covers the parts you control: what you send, how you handle an empty or truncated reply, what happens when the call raises, and whether retries stop. Such tests are fast, free and deterministic.

Behaviour that depends on a real model belongs in an evaluation set, scored over many examples and run when the prompt or model changes. Keep the two apart. A unit test that calls a live model is slow and flaky, and people learn to ignore it.

## Interview follow-ups

**Why keep the history yourself if the provider could?** Because you then decide what is sent, can switch models, can audit and delete it, and are not surprised by what counts against the window.

**How do you switch providers safely?** Keep messages and tool definitions in a neutral form, run your evaluation set against both, and compare quality, latency and cost per task. Tool calling and structured output behave differently enough between models that "it compiles" is not evidence.

## Under load

Model calls are slow and rate limited, so design for both. Limit concurrent calls, give each a timeout, and retry only errors that can succeed later, such as rate limits and server faults, with growing delays and some randomness. A request rejected for being too long or malformed will fail again. Stream long answers to the user. Plan what the product does when the provider is down: a second model, a cached answer, or an honest message. Record the model version with every response so a change in behaviour can be explained.
