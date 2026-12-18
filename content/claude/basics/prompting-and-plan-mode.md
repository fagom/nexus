## Anatomy of a request

Three parts carry most of the value. The **goal** ("make `retry()` stop after five attempts"), the **scope** (`@src/http/client.py` and its test), and the **check** ("run `pytest tests/test_client.py` and make it pass"). Tell Claude how to reproduce a bug and whether it is intermittent.

## Mentions

`@path` includes a file in the request. Type `@` for suggestions and press Tab to complete.

## Plan mode

`claude --permission-mode plan` starts a session in which Claude reads and explores. You review its plan, then leave plan mode and let it carry out the change. Use it for changes that touch several files or that you do not yet understand.
