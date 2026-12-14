## Going deeper

A sealed interface lists its permitted implementations, giving a closed set of alternatives. With records and pattern switches this expresses results such as `Success | Failure | Pending` without status codes or casts, and nested record patterns take data apart: `case Failure(var code, var msg) when code >= 500`. The compiler checks exhaustiveness, so adding a variant produces errors everywhere it must be handled.

## Harder questions, answered

**Sealed types or polymorphism?** Sealed types when operations grow and variants are stable; virtual methods when variants grow and operations are stable.

**Is a sealed type safe in a public library?** Adding a variant breaks every exhaustive switch in client code, so treat the list as part of the API. Across separately compiled artefacts an unexpected variant raises an error at run time.
