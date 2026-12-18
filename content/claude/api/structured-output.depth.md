## Contracts between probabilistic and deterministic code

A schema-constrained call turns part of a language model into a typed function: input text, output record. That is powerful, and it also invites treating the function as if it were deterministic and correct. The correct mental model has two layers. The **syntactic contract** (valid JSON of the declared shape) is enforced by the API. The **semantic contract** (the values are true, consistent and allowed) is only as good as the model on that input, and must be enforced and measured by you. Systems that confuse the two ship confident, well-formed errors. Good designs encode what can be checked mechanically, route what cannot to review, and measure the rest with evals.

## Schema design as prompt design

The model sees property names, types, enums and descriptions, so schema authoring is prompt engineering. Order properties so that evidence precedes conclusions where reasoning helps. Prefer enums to free text for decisions. Give nullable fields where the truth may be unknown, which reduces fabrication. Avoid deeply nested structures that are hard to fill accurately; flat, named fields are easier. Keep the schema stable across calls so the compiled schema stays cached and so cached prompts remain valid. When behaviour changes, A/B the schema text like any other prompt.

## Validation layers

Layer one is the API's constraint. Layer two is client-side schema validation of the constraints the API cannot express (ranges, lengths, patterns), which the SDKs automate. Layer three is domain validation: referential integrity (the id exists), arithmetic consistency (line items sum to the total), policy (the amount is within the user's limit) and cross-field rules. Layer four is statistical: monitor distributions (the share of nulls, the average score) to detect drift after a model or prompt change. Layer five is human review for the cases the earlier layers flag. Each layer catches a different failure; skipping one moves its failures downstream.

## Failure handling

Define behaviour for each non-success outcome before launch. Refusals: surface a safe message, do not retry unchanged. Truncation: increase the limit, or reduce the requested output, or split the task. Validation failure: retry with feedback a bounded number of times, then fall back to a default, a human queue or an error. Persistent failure on a class of inputs: alert, because it usually means the schema or prompt does not fit that input. Record every failure with the input, the reply and the reason, since these are the best test cases you will get.

## Cost and performance

Structured output adds no separate fee, but output tokens cost money and verbose keys add up at volume. First use of a schema incurs a compilation delay. Avoid per-request schema variation. Where the same extraction runs thousands of times, batch processing reduces cost, and a stable schema plus cached system prompt reduces both cost and latency. Smaller models often do extraction and classification well, which makes it a good place to measure whether a cheaper tier suffices.

## Decisions and trade-offs

JSON outputs versus strict tools: the answer as data versus arguments for an action. Tight enums versus open text: easier downstream code versus flexibility for unforeseen cases (provide an `other` value with a free-text field). Rich schemas versus flat: expressiveness versus accuracy of generation. Retry with feedback versus fail fast: higher success rate versus cost and latency. Client-side constraints versus none: correctness versus convenience.

## How it fails

Systems fail by parsing before checking the stop reason, omitting required schema rules, trusting valid output, forcing fields the model cannot know, leaking schema variation that defeats caching, changing the schema without a version or eval run, retrying refusals, and letting retries loop without a bound. Subtle failures come from semantic drift after a model update: the shape stays the same while the distribution of values changes.

## In production

Teams define schemas next to the code that consumes them, generate types from one source, wrap the call in a function that handles stop reasons, validates all layers and returns a typed result or a structured error, log failures with inputs, run an eval set on every schema or model change, and monitor null rates and score distributions.

## Interview angles

- "How do you get reliable JSON from a model?" Use structured outputs with a schema, handle refusal and truncation first, validate semantics in code, and retry with feedback on failure.
- "What can structured output not guarantee?" Truth of the values, adherence on refusal or truncation, and constraints the API does not support, such as numeric ranges and string lengths.
- "Why must objects forbid additional properties?" The API requires `additionalProperties: false` on every object so the constrained output is closed and predictable.
- "Strict tool use versus JSON outputs?" Strict tools guarantee arguments to an action; JSON outputs shape the reply itself.
- "How do you evolve a schema safely?" Add optional fields, version breaking changes, and run an eval set before and after.
