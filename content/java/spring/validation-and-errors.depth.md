## Going deeper

Constraints on nested objects need `@Valid` to cascade, and constraints on method parameters need `@Validated` on the class or Spring's built-in method validation. Groups let one class validate differently for create and update, though separate request records are usually clearer. Custom constraints keep domain rules reusable. Malformed JSON fails before validation and needs its own handler to avoid a confusing reply.

## Harder questions, answered

**Should uniqueness be a validator?** A check can give a friendly message, but only a database constraint is correct under concurrency; translate its violation to 409.

**What status for a valid request that breaks a business rule?** 409 for a conflict with current state or 422 for an unprocessable instruction; pick one convention and document it.
