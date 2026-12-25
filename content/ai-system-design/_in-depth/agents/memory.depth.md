## Decisions and trade-offs

- **What to remember:** facts, preferences, past episodes, and who decides.
- **Summarise or store verbatim.**
- **Retrieve on demand or always include.**

## How it fails

A wrong or injected "fact" persists and affects every later session. Old preferences override new ones. One user's memory appears for another. Memory grows until retrieval returns noise.

## In production

Scope by user on the server, record the source and time, let users see and delete entries, expire what is stale and never store secrets. Evaluate with and without memory to show it helps.
