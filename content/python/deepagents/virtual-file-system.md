## In state

By default files are in the graph state under `files`, so they are checkpointed with the conversation. You can pass files in with `invoke` and read them out afterwards.

## Composite

`CompositeBackend` sends some paths, such as `/memories/`, to a longer-lived backend.
