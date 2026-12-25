## What "multi-agent" means

A multi-agent system splits work across several LLM-driven agents, each with its own prompt, tools and context window, coordinated by code or by another agent. Common reasons:

- **Parallelism**: explore many directions at once (research ten sources, analyse twenty files) and finish faster.
- **Context isolation**: each sub-agent reads lots of material in its own fresh context and returns a **condensed** result, so the lead agent's context stays focused. This is often the biggest practical benefit.
- **Specialisation**: different prompts, tools or models per role (a SQL agent with database tools, a writer with none).
- **Checks and balance**: a separate critic or verifier catches mistakes the producer misses.

## Patterns

**Orchestrator–workers (lead + sub-agents).** A lead agent plans, spawns sub-agents with clear, self-contained tasks, and synthesises their results. Anthropic described using this for its research feature: a lead agent decomposes the question, parallel sub-agents search and read, and the lead combines findings — reporting large gains over a single agent on broad research tasks, at a substantial token cost.

**Pipeline / hand-offs.** Agents in sequence, each owning a stage (triage → specialist → summariser). Customer-service systems often hand a conversation from a routing agent to a billing or technical agent.

**Producer–critic (evaluator–optimiser).** One agent drafts, another reviews against criteria; iterate until approved. Useful when quality criteria are clear but hard to satisfy in one pass.

**Debate / voting.** Several agents answer independently; aggregate by vote or have a judge choose. It improves robustness on some reasoning tasks, at multiplied cost.

**Shared workspace (blackboard).** Agents read and write a shared state (a document, task board or files), coordinating through it rather than through messages.

## Costs and failure modes

Multi-agent systems are **not free upgrades**:

- **Token cost** multiplies — each sub-agent has its own prompt and reads its own material. Several times the tokens of a single agent is typical.
- **Coordination failures**: duplicated work, sub-agents misunderstanding vague instructions, conflicting outputs, gaps nobody covered.
- **Error propagation**: a confident wrong result from one sub-agent gets built upon.
- **Harder debugging and evaluation**: non-deterministic interactions across many traces.
- **Latency** can rise if work is sequential or the lead waits for the slowest sub-agent.

They work best for tasks that are **broad and parallelisable** (research, large-scale analysis, many independent files) and where the value of the outcome justifies the cost. Tightly coupled tasks — where every step depends on shared, evolving understanding, like most single-feature coding — often do better with one capable agent and good context management.

## Design guidelines

- **Write sub-agent tasks like briefs for a contractor**: objective, scope boundaries, which tools to use, the expected output format, and how much effort to spend. Vague delegation is the most common failure.
- **Return compact, structured results** (findings + sources + confidence), not transcripts.
- **Bound everything**: number of sub-agents, steps and tokens per sub-agent, total budget, timeouts.
- **Make the lead verify**: cross-check conflicting results; spawn follow-ups for gaps.
- **Persist state** so long runs survive failures; resume rather than restart.
- **Observe** with traces that link the lead's decisions to each sub-agent's run.
- **Evaluate end-to-end** on outcomes and cost, and compare against a single-agent baseline — don't assume more agents are better.

## Worked example: competitive analysis report

Task: "Compare the pricing and enterprise features of 8 competitors."

- **Single agent**: reads ~40 pages sequentially; the context fills with page content; the report misses two competitors' enterprise tiers. ~25 minutes, 400k tokens.
- **Orchestrator–workers**: the lead creates 8 briefs ("For competitor X, find current list prices per tier, SSO/SCIM support, audit logs, data residency; cite URLs; return JSON"). Sub-agents run in parallel, each reading ~5 pages in its own context. The lead merges the JSON, finds that 2 results conflict with the others on SSO pricing, and spawns verification tasks. ~6 minutes, ~1.1M tokens, complete and cited.
- Verdict: ~2.7× the tokens for a faster, more complete result — worth it for a report used in a pricing decision; not for a quick question.

## What interviewers probe

- **Senior:** patterns (orchestrator–workers, pipeline, critic), context isolation, and costs.
- **Staff:** when multi-agent beats a single agent (and when it doesn't), delegation contracts, budgets and failure handling, verification, observability across agents, and evaluating cost vs quality against a baseline.
