## Two features

**JSON outputs**: `output_config: {"format": {...}}` on the request makes the reply valid JSON matching your schema. The SDK helper `messages.parse()` validates for you. **Strict tool use**: `strict: true` on a tool guarantees its arguments match the schema.

## Schema limits

Supported: basic types, `enum`, `const`, `anyOf`, `allOf`, `$ref` and definitions, common string formats. `additionalProperties: false` is required on every object. Not supported: recursive schemas, `minimum`, `maximum`, `multipleOf`, `minLength`, `maxLength` and complex array constraints. The Python and TypeScript SDKs strip unsupported constraints and check them on your side.

## Caveats

New schemas pay a one-time compilation cost, then cache for 24 hours. A refusal (`stop_reason: "refusal"`) or `max_tokens` can leave output that does not match. Structured outputs do not combine with citations or message prefilling.
