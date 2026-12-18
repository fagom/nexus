## 1
### Why structure, and the two features

Language models write prose, and programs want data. The traditional bridge is a prompt that says "reply only with JSON" followed by defensive parsing: strip the Markdown fence, find the first brace, catch the exception, retry. It mostly works, which is exactly the problem: a pipeline that fails once in two hundred calls fails daily at scale, and each failure lands in the least convenient place. **Structured outputs** move the guarantee from the prompt to the API. You supply a JSON Schema, and the reply is constrained to match it. The first diagram node is the schema you hand over.

Two related features, both documented as part of the same system:

- **JSON outputs**, through `output_config: {"format": {...}}` on the request: the model's reply is valid JSON that conforms to your schema. The SDKs' `messages.parse()` helper takes a schema (or a Pydantic or Zod type), sends it, and validates the result for you; it is the recommended entry point. `output_config.format` is the canonical API-level parameter, and the older `output_format` convenience name is accepted only by some SDK methods.
- **Strict tool use**, with `strict: true` on a tool definition: the arguments the model sends for the tool are guaranteed to match the tool's schema. This is what makes tool inputs safe to deserialize.

Both are supported on the current model families (and earlier models such as Opus 4.5 to 4.7 and Sonnet 4.6), though there are exceptions, for instance in organisations using customer-managed encryption keys with the most capable models, where you leave the options out and validate in code. Check the model's documentation when you pick one.

#### When to use which

- You want **the answer itself as data** (a classification, extracted fields, a plan with steps): JSON outputs.
- You are using tools and want the **arguments** guaranteed: strict tool use.
- You previously forced a tool call only to get JSON out: switch to JSON outputs. Several newest models reject forced tool choice anyway.
- The consumer is a human: plain text is fine, and structure just costs tokens.

#### Designing the schema

The schema is both a contract and a prompt, because the model reads the property names and descriptions. Choose names that describe the meaning (`refund_amount_usd`, not `amt`), add `description` to anything ambiguous, use `enum` for closed sets, and keep the structure flat where you can. A schema that asks for `"sentiment": {"enum": ["positive", "neutral", "negative"]}` produces cleaner downstream code than a free-text field you must map. Required fields should be truly required; optional ones can be nullable with `anyOf`.

A useful trick is to include a short `reasons` or `evidence` field **before** the verdict, because properties are generated in order and giving the model a place to write its justification first often improves the decision. Whether that helps your task is something to measure, which the evals module will do.

**Try it.** Write a schema for "classify a support ticket": category (enum), urgency (enum), a one-line summary and a list of mentioned order ids. Which fields are required?

## 2
### What a schema may contain

Constrained generation compiles your schema into rules the decoder follows, and that imposes limits. The current documentation lists them, and the first lab task, `check_schema`, turns the list into a linter. The second diagram node is the set of limits.

#### Supported

- Basic types: `object`, `array`, `string`, `integer`, `number`, `boolean`, `null`.
- `enum`, `const`, `anyOf`, `allOf`, and `$ref` with definitions.
- String formats such as `date-time`, `date`, `time`, `duration`, `email`, `hostname`, `uri`, `ipv4`, `ipv6` and `uuid`.
- `additionalProperties: false`, and **it is required on every object**.

#### Not supported

- **Recursive schemas.** A tree whose nodes contain nodes cannot be expressed directly.
- **Numeric constraints**: `minimum`, `maximum`, `multipleOf`.
- **String length constraints**: `minLength`, `maxLength`.
- Complex array constraints.
- `additionalProperties` set to anything other than `false`.

The Python and TypeScript SDKs handle the unsupported constraints for you: they strip them from the schema sent to the API and check them **client-side** after the reply arrives. That is a sensible division, and it points at the rule you should adopt in any language: the API guarantees *shape*; **ranges, lengths and business rules are yours to enforce in code**. The check in the lab is built around real-looking mistakes: an `age` with `minimum` and `maximum`, a name with `maxLength`, an object nested in an array that forgets `additionalProperties`, and a self-referencing `{"$ref": "#"}`. Each reports a path such as `$.age`, `$.tags[]` or `$.child|0`, which is how a linter should point at a problem.

#### Costs and behaviours worth knowing

- **First request latency.** A new schema pays a one-time compilation cost; later requests with the same schema use a cache that lasts 24 hours. Do not generate a new schema for every request (for example by embedding user data in enum lists), or you will pay compilation each time.
- **Incompatibilities.** Structured outputs do not work with citations (that returns a 400) or with message prefilling. They do work with streaming, batches, token counting and extended thinking.
- **Token cost.** The JSON itself is output you pay for, and long field names cost tokens at scale; keep names descriptive but not wordy.

#### Evolving a schema

Schemas change. Adding an optional field is safe. Renaming or removing one breaks consumers. Treat the schema as a versioned contract between the model call and the code that reads it: keep it in one place, generate your types from it (or the reverse), and run your eval set whenever it changes, since a reworded description can shift behaviour.

**Try it.** Write `check_schema` and run it over a schema from a project of yours. How many of the problems are things you would have enforced in code anyway?

## 3
### A guarantee is not the same as a correct answer

Constrained output eliminates one failure class, malformed or wrongly shaped JSON, and it is easy to over-trust what remains. The third diagram node is the code that checks. There are three things the schema cannot promise.

**1. The reply might not be a reply.** If the model **refuses** for safety reasons, the stop reason is `refusal` and the output may not match your schema. If generation hits `max_tokens`, the JSON can be cut off midway. So the order of checks matters, and it is the order the second lab task, `parse_output`, uses: read `stop_reason` first; handle `refusal` and `max_tokens` before parsing; then parse; then validate. A truncated reply must never reach `json.loads` as if it were complete, because depending on where it ended, it may even parse as something plausible but wrong.

**2. The values might be wrong.** The shape is guaranteed; the meaning is not. A schema-valid `{"verdict": "pass", "score": 9}` can still be incorrect about the input. Defences: validate semantic constraints in code (the score is between 1 and 10; the order id exists; the cited line is in the diff); keep an eval set and measure accuracy; and for important decisions, use a second check or a human.

**3. The constraints you removed still matter.** The ranges and lengths the API does not accept have to be checked on your side (the SDKs do this for you when you use their helpers). Skipping that step turns a documented limitation into a production bug.

#### Retry with feedback

When validation fails, the cheapest repair is often to **tell the model what was wrong** and ask again. The third lab task, `retry_until_valid`, does that: the first call has no feedback, later calls carry `"Fix these problems: ..."` with the specific errors, and it stops after a few attempts. Two design choices to notice. A **refusal is not retried**: asking again with the same content is pointless and may be inappropriate, so the function raises immediately. And the final error carries the last problem, so a log line says *why* the pipeline gave up. In real code you would add the failed reply to the conversation as an assistant turn before the corrective user message, so the model sees what it produced, and keep an upper bound on cost.

#### Patterns that work

- **Extraction**: pull fields from an email, invoice or log into a typed record, with nullable fields for things that may be absent, never forcing the model to invent a value.
- **Classification and routing**: enums for the label set, plus a confidence or rationale field.
- **Planning**: the model emits a list of steps as objects your orchestrator executes, each with a tool name and arguments.
- **Grading**: an eval grader returns `{"pass": bool, "reason": str}`, the shape the last module relies on.
- **Mixed output**: use a text reply for the user and a structured field for the system by returning an object with both.

#### Common mistakes

- **Parsing before checking `stop_reason`.**
- **Missing `additionalProperties: false`**, which makes the request invalid.
- **Putting ranges and lengths in the schema** and expecting enforcement.
- **A new schema per request**, paying compilation each time.
- **Forcing a value** for a field that might be genuinely unknown, which invites invention. Allow `null`.
- **Not versioning the schema.**
- **Treating the output as verified** because it is valid JSON.
- **Combining with citations or prefill**, which is rejected.

**Try it.** Do the harder task, `retry_until_valid`, and make the scripted model succeed on the third try. What does your retry message say for each failure type?

#### A worked scenario: invoice extraction

Mira's finance team extracts totals from supplier invoices. Version one asked for JSON in the prompt; about 2% of replies had a Markdown fence or a sentence before the object, and a parsing exception paged someone. Version two uses a schema with `supplier` (string), `invoice_date` (`date` format), `currency` (enum of three codes), `total` (number) and `line_items` (array of objects with `description` and `amount`), all with `additionalProperties: false`. Parse failures drop to zero. Then a different problem surfaces: a scanned invoice with a smudged total returns `total: 1180` where the real value is `11.80`. The shape was right and the content was wrong. Mira's team adds code checks (the line items must sum to the total within a cent), makes `total` nullable so the model may say it cannot read it, and routes any mismatch to a human queue. They also build a set of forty invoices with known answers and run it whenever the schema or the model changes. Structure removed the cheap failures; the checks and the eval set handle the expensive ones.

#### Questions people ask at this point

**Do I still need to say "return JSON" in the prompt?** No. The format parameter carries the contract. Use the prompt to describe the task and the meaning of the fields.

**Can I stream structured output?** Yes, but you only have a valid object at the end, so most code waits for the final message or uses an incremental parser it trusts.

**What about extended thinking?** It works together with structured outputs: the model can reason and then emit the constrained answer.

**How do I get several different shapes?** Use `anyOf` with a discriminating field such as `type`, or call different schemas in different steps.

**Is Pydantic or Zod required?** No; they are conveniences in the SDKs that generate the schema and validate. Raw JSON Schema works.
