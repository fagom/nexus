## The API as an interface contract

Treat the Messages API like any external dependency you will live with for years. Its contract has a stable core (roles, content blocks, stop reasons, usage) and a moving edge (new models, new block types, new parameters, deprecations). Write a thin client layer that owns the contract: it builds requests, validates them, applies timeouts and retries, normalises responses into your own types, records usage and raises on anything unexpected. The rest of the application depends on that layer rather than on the raw dictionary shapes. When the API adds a stop reason or a content block type, you change one file, and an unknown value fails loudly in one place instead of leaking through as a half-processed answer.

## Cost model

Cost per request is input tokens times the input price plus output tokens times the output price, with cache reads and writes priced separately. Output tokens usually cost several times as much as input, so verbose replies are the expensive part, and long histories are the expensive part of the input. Cost per completed task is what matters: a cheaper model that needs retries or produces answers that a person must fix can cost more. Track tokens and dollars per feature, set alerts on the average and on the tail, and review the biggest prompts regularly, because prompts only ever grow unless someone prunes them.

## Latency model

Latency has two parts: time to first token, which depends mostly on input size and model, and generation time, which depends on output length and model speed. Streaming improves perceived latency, caching reduces time to first token for long stable prefixes, smaller models and lower effort cut both, and shorter outputs cut generation time directly. Measure p50 and p95 separately; the tail comes from long outputs, retries after transient errors and rate-limit backoff.

## Reliability

Plan for failure modes by class. Transient (429, 5xx, overload, network): retry with exponential backoff and jitter, within an overall deadline. Permanent (400, 401, 403): fix, do not retry. Semantic (refusal, truncation, malformed output): handle in the application. Capacity: respect rate limits per model and workspace, queue and shed load rather than hammer. For non-interactive work, batch processing is cheaper and avoids interactive rate pressure. Always log the request id so you can ask for help with a specific failed call.

## Model selection as an engineering process

Choosing a model by reputation is a guess. A reasonable process: define the task and a metric, assemble a representative set of inputs, run the most capable model for a ceiling, run smaller models and lower effort settings, compare quality, latency and cost on the same set, choose the cheapest option that meets the bar, and re-run the comparison when a new model appears or the task changes. Keep the model id and settings in configuration and treat a model change like any other release, with an eval gate.

## Decisions and trade-offs

SDK versus raw HTTP: convenience and safety versus transparency. One large model versus a cascade of models: simplicity and shared caching versus lower cost on easy cases and more complexity to monitor. Streaming versus single response: responsiveness versus simpler code. Truncate-and-continue versus raise `max_tokens`: robustness to long outputs versus an extra round trip and cost. Strict failure on unknown stop reasons versus lenient handling: safety versus availability.

## How it fails

Applications fail by trusting the first content block, ignoring `stop_reason`, dropping blocks from the history, duplicating model ids, retrying permanent errors, leaking keys, running unbounded history growth, parsing text instead of requesting structure, and coupling business logic to response shapes. They also fail by assuming one model's behaviour carries to another: parameters and defaults differ between models.

## In production

Teams wrap the API in one client module, store model ids and settings in configuration, log usage and request ids for every call, alert on error rates and cost per feature, keep an eval suite that runs when the model or prompt changes, store credentials in a secret manager, and handle refusals and truncation explicitly in user-facing flows.

## Interview angles

- "Is the Messages API stateful?" No. The client resends the conversation each time and owns trimming and storage.
- "What do you check first in a response?" `stop_reason`, then the content blocks, then usage.
- "How do you handle a reply cut off at max_tokens?" Treat it as incomplete: raise the limit, stream, or continue with the partial content and a follow-up user message, with a cap on continuations.
- "How would you pick a model for a task?" Define a metric and a test set, compare models and effort levels on cost, latency and quality, and pick the cheapest that meets the bar.
- "Which errors would you retry?" Transient ones (rate limit, overload, 5xx, network) with backoff; never invalid-request errors.
