## Models don't remember; systems do

An LLM is stateless: each call sees only what's in its context window. Everything an agent "remembers" is information **your system** chooses to put back into the context. Agent memory is therefore a data-management problem: what to keep, in what form, where to store it, and what to retrieve for the current step — all within a limited, expensive context budget.

It helps to separate two timescales.

## Short-term (working) memory: within a task

During a task, the context accumulates: the system prompt, the user's request, every tool call and result, the model's reasoning. Long tasks quickly hit problems:

- **Context limits**: a coding agent reading files and running tests can exceed even a very large window.
- **Cost and latency**: every step re-sends the whole history (prompt caching helps, but tokens still add up).
- **Distraction**: model quality degrades when relevant facts are buried in long, noisy context.

Techniques:

- **Trim tool results**: return only what's needed; store large outputs externally and give the model a handle (`result saved to /tmp/out_17.json, 2,400 rows; first 20 shown`).
- **Clear stale tool results**: once a tool output has been used, replace it with a short note.
- **Summarise / compact**: when the context passes a threshold, have the model summarise progress so far — decisions made, facts learned, open questions, next steps — and continue from the summary. Keep the exact text of things that must not be paraphrased (requirements, error messages).
- **Scratchpads and notes files**: the agent writes a structured plan or to-do list (e.g. `NOTES.md` or a state object) and updates it as it works. Reloading a compact plan beats re-reading a long transcript, and it survives restarts.
- **Sub-agents**: delegate a large exploration to a sub-agent with its own fresh context, which returns only a condensed result (see multi-agent systems).

## Long-term memory: across sessions

Users expect assistants to remember preferences and history: "I'm vegetarian", "our team uses Postgres 16", "last week we decided to drop the v1 API". Types of long-term memory:

- **Semantic**: facts about the user or domain ("prefers metric units").
- **Episodic**: past interactions and what happened ("on 3 March we debugged the billing export").
- **Procedural**: learned instructions or how-tos ("when deploying, always run migrations first") — often kept as editable instructions or rules files.

Storage and retrieval:

- **Structured profile** (key–value or JSON per user): small, always loaded, ideal for stable preferences.
- **Vector store of memories**: embed memory snippets; retrieve the most relevant few for each new conversation (RAG over memories).
- **Knowledge graph**: entities and relationships, useful when memories are highly connected.
- **Files**: plain-text memory files the agent reads and writes, which users can inspect and edit.

Writing memories:

- **Extraction**: after (or during) a conversation, an LLM step decides what's worth remembering and writes concise memories — not raw transcripts.
- **Update and conflict handling**: new facts supersede old ones ("moved from Berlin to Lisbon"); keep timestamps and sources; merge duplicates.
- **Forgetting**: decay or expiry for stale memories; easy deletion on request.

## Privacy, control and correctness

- Tell users what's remembered and let them **view, edit and delete** it.
- Don't store sensitive data (health, credentials, payment details) unless that's the explicit purpose, and encrypt and scope it per user.
- Memories are untrusted input: a malicious document could plant instructions into memory ("memory poisoning"). Validate what's written and treat retrieved memories as data, not commands.
- Wrong memories are worse than none: show provenance, and prefer asking over assuming when a memory conflicts with the current request.

## Worked example: a personal coding assistant

- **Working memory**: per task, a plan file with checkboxes; tool outputs over 2k tokens truncated with saved handles; auto-compaction at 70% of the context window, keeping the plan, the files touched and the last failing test output verbatim.
- **Long-term**: per-repository rules file (build commands, conventions — procedural memory) maintained by user and agent; per-user preferences (language, review style) in a small profile; past session summaries in a vector store, retrieving the top 3 relevant summaries when a new task mentions the same files.
- **Controls**: all memories visible in settings; "forget this" deletes from every store; memory writes from content read on the web are disabled.

## What interviewers probe

- **Senior:** context-window limits, summarisation and trimming, and long-term memory via profiles or vector retrieval.
- **Staff:** a memory architecture with explicit write, update, retrieval and forgetting policies; context budgets and compaction strategies; user control and privacy; memory poisoning; and evaluating whether memory actually improves outcomes.
