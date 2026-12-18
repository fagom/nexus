## Context is working memory, not storage

A useful analogy: the context window is the agent's working memory, and files, databases and memory tools are its long-term storage. Working memory is small, expensive and shared by everything the agent is thinking about; long-term storage is cheap and large but must be fetched. Good agent design keeps working memory for what the next few steps need and pushes everything else out to storage with a cheap way to fetch it back. Most context failures are category errors: treating the window as a database (keeping every result in case it is needed) or treating storage as free (writing everything to memory and reading all of it back each session).

## The economics of editing

Each context edit has a cost (a cache miss, possible loss of information) and a benefit (lower token cost for the rest of the run, better attention). Edit rarely and in large steps so the cache absorbs most turns. Estimate the break-even: if an edit saves 100,000 tokens per turn and the next fifty turns benefit, a one-time cache miss is trivial; if it saves 2,000 tokens, it probably is not worth invalidating the prefix. Measure on real runs: plot input tokens per turn, cache read tokens per turn and cost per turn, and look at the sawtooth.

## Designing summaries

A summary is a lossy compression chosen by a prompt. Make the loss deliberate. Specify the sections: objective, constraints, decisions with reasons, current state, artifacts and their locations, unresolved problems, next action. Preserve identifiers verbatim (file paths, ids, error messages). Ask for facts that were expensive to obtain. Keep the most recent turns uncompressed so the model has precise context for the immediate step. Evaluate summaries by task success after compaction, not by how good they read. Consider a hierarchy: recent turns verbatim, mid-range turns lightly summarised, old turns heavily summarised.

## Memory architecture

Separate three kinds of memory: **semantic** facts (preferences, project facts), **episodic** records (what happened in previous sessions) and **procedural** knowledge (how to do things, which skills and instruction files cover). Give each a place and a lifecycle. Index small, load lazily. Include provenance (where this came from and when) so staleness is visible. Add a review or expiry mechanism, because unattended memory accumulates contradictions. Keep user-level, project-level and task-level scopes separate to avoid leaking facts across users or projects.

## Security of persistent state

Anything the agent can write and later read is a channel for persistence of attacker influence. Mitigate by recording the source of each memory, restricting what untrusted-source sessions can write, treating remembered instructions as lower authority than system instructions, validating paths and sizes, scanning for secrets before storage, and giving users visibility and deletion. For multi-tenant systems, partition storage per principal in code, never by convention in the prompt.

## Decisions and trade-offs

Clearing versus summarising: cheap and lossless for stale results versus preserving information at the cost of a model call and some loss. Server-side versus client-side compaction: less code versus control over what is kept. Large cached contexts versus aggressive trimming: simplicity and cache hits versus attention quality and spend. Memory versus re-derivation: fast recall versus staleness risk. Fresh sessions with handoffs versus one very long session: robustness versus continuity.

## How it fails

Context management fails by orphaning tool results, summaries that lose critical details, over-frequent edits that destroy cache hits, in-place mutation of the audit history, memory tools that allow traversal, poisoned or stale memory, and the absence of any measurement, so degradation is noticed only when quality complaints arrive.

## In production

Teams cap tool output sizes, set a clearing threshold and a compaction threshold from measured token curves, test compaction with recorded transcripts and follow-up questions, store progress files and decisions in a memory directory with a hardened implementation, run long jobs as chains of fresh sessions with explicit handoffs, and dashboard tokens per turn, cache hit rate and cost per task.

## Interview angles

- "Why do long agent runs get worse?" The history grows, so each turn costs more, runs slower and dilutes attention; tool results are the bulk.
- "What are the context management techniques?" Smaller tool outputs, clearing stale tool results, compaction into summaries, and external memory, plus subagents to keep bulk out of the main context.
- "What can go wrong when trimming history?" Orphaned tool results, lost key facts, and cache invalidation.
- "How do you secure a memory tool?" Validate and resolve paths inside a root, limit sizes, scope per user, treat contents as untrusted data with provenance.
- "How do you know compaction is safe?" Test: compact a recorded run and check that follow-up questions needing early details still succeed.
