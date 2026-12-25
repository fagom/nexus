## Decisions and trade-offs

- **One agent or several:** split for isolated context, distinct permissions or parallel independent work.
- **Supervisor or peers.**
- **Shared notes or messages.**

## How it fails

Coordination costs exceed the work, context is lost in handoffs, agents contradict or duplicate each other, and errors propagate as trusted input. Debugging spans many conversations.

## In production

Compare against a single agent on the same tasks. Set a global budget, trace across agents, give each least privilege and serialise writes to shared resources.
