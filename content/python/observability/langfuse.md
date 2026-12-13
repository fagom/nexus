## Running it

Start it with `./nexus observability up`, open http://127.0.0.1:3100, then run any lab that calls a model. Stop it with `./nexus observability down`; traces are kept. It uses a few gigabytes of memory while running.

## Attributes it understands

`session.id`, `user.id` and `langfuse.trace.name` among others, set as span attributes.
