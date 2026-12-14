## 1
A template keeps fixed instructions in one place and fills placeholders such as `{ticket}` per call. That separates wording from code, lets you version it and test it. Treat filled-in user text as data: it may contain instructions, which your system message cannot fully prevent being followed.

## 2
The `|` operator feeds the formatted messages into the model, and a parser can follow. The chain supports the same `invoke`, `stream` and `batch` as a model. It suits straight pipelines; once there are branches or loops, a graph is easier to follow.

## 3
`Ticket` is a Pydantic class with fields such as `priority: Literal["low", "high"]`. The reply arrives as an object, so no string parsing. It guarantees shape, not truth: the priority can still be wrong, so measure accuracy on labelled examples.
