## The integration problem

Every AI application wants access to the same things: files, databases, issue trackers, calendars, internal APIs. Before a standard existed, each app wrote its own integration for each system — **M applications × N tools** custom connectors, each with its own auth, schemas and quirks.

The **Model Context Protocol (MCP)**, introduced by Anthropic in late 2024 and since adopted widely across AI tools and vendors, is an open protocol for connecting AI applications to external capabilities. Write an MCP **server** for a system once, and any MCP-compatible **client** (chat apps, IDEs, coding agents, custom agents) can use it: **M + N** instead of M × N. The analogy often used is a USB-C port for AI applications.

## Architecture

- **Host**: the AI application the user interacts with (a desktop chat app, an IDE, your agent).
- **Client**: a component inside the host that maintains a connection to one MCP server.
- **Server**: a program that exposes capabilities from some system — GitHub, Postgres, a filesystem, your company's internal API.

Messages are **JSON-RPC 2.0**. On connect, client and server perform an initialisation handshake and negotiate capabilities and protocol version.

## What servers expose

- **Tools**: functions the **model** can call, with a name, description and JSON Schema for inputs (and optionally outputs) — e.g. `create_issue`, `run_query`. This is tool calling, standardised.
- **Resources**: data the **application** can read and put into context — files, database schemas, documents — identified by URIs, optionally with subscriptions for changes.
- **Prompts**: reusable templates or workflows the **user** can invoke (e.g. a "summarise this PR" prompt with arguments).

Clients can also offer capabilities to servers, such as **sampling** (letting a server request an LLM completion through the client, under the user's control) and **elicitation** (a server asking the user for input via the client).

## Transports

- **stdio**: the host launches the server as a local subprocess and talks over stdin/stdout. Simple; ideal for local tools (filesystem, git, local databases).
- **Streamable HTTP**: remote servers over HTTP, with optional streaming for server-to-client messages. Enables hosted, multi-user MCP servers run by SaaS vendors or internal platform teams. Remote servers use **OAuth 2.1**-based authorisation, so users grant scoped access without sharing credentials.

## Security model and risks

MCP makes it easy to give an AI system powerful capabilities, so the risks are real:

- **Trust in servers**: a server's tool descriptions and results go into the model's context. A malicious or compromised server can inject instructions ("tool poisoning") or exfiltrate data passed to it. Only install servers from trusted sources; pin versions; review what they request.
- **Prompt injection via data**: a benign server returning untrusted content (an email, a web page, an issue comment) can carry injected instructions. Combined with tools that can send data out, this enables exfiltration. Apply the defences in the prompt-injection lesson.
- **Least privilege**: scope OAuth tokens narrowly; prefer read-only servers where possible; don't run local servers with broad filesystem or shell access unless needed.
- **Human approval**: hosts should show tool calls and require confirmation for sensitive actions; the protocol leaves consent and UI to the host.
- **Token handling**: servers must validate that tokens were issued for them (audience), and not pass user tokens through to other services blindly.

## Building with MCP

- **Exposing a system**: write an MCP server with an official SDK (Python, TypeScript and others). Design tools the same way as any tool for LLMs — clear names, task-shaped operations, compact results, actionable errors.
- **Consuming servers in your agent**: frameworks (including LangChain/LangGraph adapters) can load tools from MCP servers, so your agent gains capabilities without custom integration code.
- **Enterprise**: a platform team runs curated remote MCP servers for internal systems (with SSO, audit logs and per-tool policies), and a registry tells employees' AI tools which servers are approved.

## Worked example: internal engineering assistant

- Remote MCP servers run by the platform team: `jira` (search, create issue), `docs` (search internal docs — resources + a search tool), `metrics` (read-only PromQL queries), `deploys` (read-only status).
- Auth: OAuth via the company SSO; tokens scoped per server; every call logged with the user identity.
- Policy: write tools (`create_issue`) require user confirmation in the client; no server combines reading external content with sending data externally.
- Result: the same servers work in the IDE's coding agent, the chat app and an on-call bot — one integration each instead of three.

## What interviewers probe

- **Senior:** what MCP standardises (tools, resources, prompts), client–server roles, and transports.
- **Staff:** platform strategy (curated internal servers, registry, auth via OAuth/SSO, audit), the security model (server trust, injection, least privilege, consent), and when MCP adds value versus direct tool integration.
