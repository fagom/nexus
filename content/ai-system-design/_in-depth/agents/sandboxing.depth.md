## Decisions and trade-offs

- **Container, microVM or separate machine:** stronger isolation costs start-up time and money.
- **Network:** none by default, or an allow-list.
- **Fresh per task or reused.**

## How it fails

Secrets present in the environment are read and sent out. An open network lets injected instructions exfiltrate data or attack internal services. No limits, so a fork bomb or a full disk takes down the host. A mounted directory gives access to everything.

## In production

Run unprivileged with no network unless required, cap CPU, memory, processes, disk and time, keep credentials outside and broker them per action, and destroy the environment afterwards. Log what ran. Treat every output as untrusted.
