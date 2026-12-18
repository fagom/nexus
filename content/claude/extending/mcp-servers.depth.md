## A protocol, not a feature

MCP standardises the contract between an AI client and the systems it needs to use: capability discovery (what tools exist, with what schemas), invocation (call a tool with arguments, get a result) and auth. Its value is the same as any good protocol: many clients and many servers interoperate without pairwise integration work. For an engineer the useful mental model is a small RPC layer designed for models: tool schemas are the interface definition, descriptions are the documentation the model reads, and results are text or structured content returned into the model's context. Designing a good server is mostly API design for a reader that is a language model.

## Designing tools models can use

Tools that work well for models tend to be few, well named and task-oriented rather than a one-to-one wrapper over a REST API. Each description states what the tool does, when to use it and what it returns; each parameter has a clear name, type and example. Errors should be informative text the model can act on, not stack traces. Results should be bounded: returning a 2 MB table wastes context and money, so paginate, summarise or allow filtering. Idempotent, read-only tools are safer to allow broadly, and destructive operations should be separate, clearly named tools so permissions can target them.

## Security model

Three threats dominate. **Malicious or compromised servers** can supply misleading tool descriptions or exfiltrate data they are sent. **Prompt injection through results** places attacker text in the model's context, from any content the tool reads. **Over-broad credentials** turn a model mistake into real damage. The mitigations are layered: install only trusted, pinned servers; give them narrow credentials; allow tools individually; require approval for side effects; log calls with hooks; isolate risky servers behind a subagent with a short tool list; and never let a session combine private data, untrusted content and an outward channel without a human in the loop. The project-scope approval prompt and the rule that Anthropic credentials read as empty in remote headers are examples of the client defending against hostile configuration.

## Context cost

Every connected tool's description is carried in requests, so a large tool set has a constant cost and also dilutes the model's tool selection. Practical limits appear well before any hard cap: past a few dozen tools, selection accuracy and latency suffer. Remedies include narrower servers, permission rules or subagent tool lists that hide unneeded tools, tool search or deferred loading features where available, and splitting work so that only the relevant server is connected for a given task.

## Operations

For a team, treat MCP configuration as shared infrastructure. Keep `.mcp.json` in review, document required environment variables, rotate tokens, monitor server availability (a flaky server turns into confusing agent behaviour), set timeouts, and decide who owns each remote server. Log tool calls for audit and for evals: recorded calls and results make good test cases for regression suites, and they let you check that permission rules match real usage.

## Decisions and trade-offs

Stdio versus HTTP: local control and no network exposure versus shared infrastructure and central updates. Project versus user scope: team consistency versus personal freedom. Broad versus narrow allow rules: convenience versus blast radius. One server per system versus a curated gateway: simplicity versus control over what the model sees. Writing a bespoke server versus using a vendor's: fit and security review versus effort.

## How it fails

MCP setups fail through silent config errors (a URL entry with no type), missing runtimes for stdio servers, expired authentication, variables that expand to empty strings, tool names that do not match rules, timeouts on slow servers, tool sprawl that bloats context, and prompt injection through results. They fail operationally when a server's behaviour changes under a floating version and nobody notices.

## In production

Teams commit a reviewed `.mcp.json` with variables for secrets, pin server versions, allow a short list of read-only tools, put side effects behind approval, log every call, and run a periodic review of connected servers. They keep an eval set that exercises the tools through the agent so a server update that changes behaviour is caught before rollout.

## Interview angles

- "What is MCP and why does it exist?" An open protocol for exposing tools, resources and prompts to AI clients, so integrations are written once and reused across clients.
- "Local versus remote servers?" stdio runs a local process with your permissions; HTTP is a network service with its own auth. Treat both as trust decisions.
- "How do you keep secrets out of shared MCP config?" Environment variable expansion with `${NAME}` and optional defaults.
- "How is MCP a security risk and how do you mitigate it?" Descriptions and results are untrusted text that can steer the model; use trusted pinned servers, narrow credentials, per-tool permissions and approvals, logging and isolation.
- "How are MCP tools named in permission rules?" `mcp__server__tool`, with a wildcard on the server for all its tools.
