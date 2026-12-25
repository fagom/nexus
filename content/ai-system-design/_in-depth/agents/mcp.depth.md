## Decisions and trade-offs

- **A protocol server or direct function:** a server is reusable across applications and adds a process and a trust boundary.
- **Local or remote** transport.
- **How many tools to expose:** each description costs context.

## How it fails

An untrusted server supplies tool descriptions that steer the model, or changes them after approval. Broad credentials let one tool do too much. Name clashes between servers. A slow server stalls the agent.

## In production

Install servers as carefully as any dependency, pin versions and review tool descriptions. Give each a narrow credential, require consent for writes, set timeouts and audit calls.
