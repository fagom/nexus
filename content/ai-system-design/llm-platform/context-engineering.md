## Questions to ask first

What is the task, which information is truly needed for it, how long do sessions run, and what are the limits on cost and first-token latency? Where does untrusted text enter?

## Requirements

"Our agent gets worse on long tasks. Fix it." Or: "Design what goes into the model's context for a coding assistant." The window is a scarce resource, and managing it is now a system design topic of its own.

**Goals:** the model sees what it needs and little else; cost and latency stay bounded; long tasks keep their thread.

## Why more is not better

Quality tends to fall as the context fills with marginally relevant text, often called **context rot**. Anthropic's engineering post on the subject frames the goal as finding the smallest set of high-signal tokens that achieves the outcome. Each token also costs money and time on **every** subsequent call.

## Numbers

An agent with a 100k-token context making 50 calls reads 5M input tokens for one task. With prompt caching at a fraction of the price for repeated prefixes, the bill can fall several-fold, but only if the prefix stays identical.

## The budget

Treat the window like memory in a program:

| Part | Policy |
|---|---|
| System instructions and tools | stable, first, cached |
| Project or user knowledge | short, curated |
| Retrieved material | just enough, ranked |
| History | summarised when old |
| Tool results | truncated, referenced |
| Room for the answer | reserved |

## Techniques

**Just-in-time retrieval.** Keep lightweight references (paths, ids, queries) and load content when needed, instead of stuffing everything up front. The agent searches and reads like a person would. Slower per step, far less noise. Hybrids load a few essentials first.

**Compaction.** When the window nears full, summarise the history: decisions, open problems, key facts; drop stale tool output. The risk is losing a detail that matters later, so keep the raw log retrievable.

**Structured notes.** The agent writes a to-do list or notes outside the window and re-reads them. State survives compaction and restarts.

**Sub-agents.** Delegate an exploration to a fresh context that returns a short result. The parent never carries the search.

**Tool design.** Few, distinct tools; compact results with a way to fetch more; errors that say what to do next. A tool returning 50k tokens of logs is a context bug.

## Caching discipline

Put stable content first; append rather than edit; avoid timestamps or random ids near the start; do not reorder tools between calls. Any change early in the prompt invalidates everything after it.

## Ordering

Models attend unevenly. Put instructions and the current question where they are prominent, label sources clearly, and separate data from instructions, which also helps against injection.

## Architecture

```
context builder: policy + budget
  ← instructions, memory store, retriever, history compactor, tool results
  → assembled prompt → model → writer updates memory and notes
```

Log the exact assembled context for every call. Without it you cannot debug.

## Evaluating it

Long-task evals where the needed fact appears early; measure success, tokens per successful task and cache hit rate. Ablate: remove a section and see whether results change; if not, delete it.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Rot | wrong or forgetful answers | prune, compact |
| Lossy summary | repeated mistakes | notes, keep raw log |
| Cache busting | cost and latency jump | stable prefix, monitor hit rate |
| Poisoned content | hijack | privilege separation |
| Contradictory instructions | erratic behaviour | one owner per section |

## Rollout and cost

Treat prompts and context policies as code: versioned, reviewed, evaluated and rolled out gradually. The largest cost levers are cache hit rate, result truncation and compaction timing.

## Interview pacing

Diagnose before prescribing: look at a failing trace and what was in the window. Then budget, retrieval, compaction, notes, sub-agents, measurement.

## Going deeper: a worked budget

For a 200k window in a coding assistant: instructions and tool definitions 8k, project guidance 3k, conversation and notes 30k, file contents and search results up to 80k, reserve 20k for the answer, and leave the rest free. Set a compaction trigger well before the limit, for example at 60%, so summarising itself has room to run.

When a tool returns too much, return the first part, the size, and how to ask for more. Deduplicate repeated file reads by replacing older copies with a short note that a newer version appears below.

## Common diagnoses

The agent repeats a failed approach: the failure was compacted away, so record dead ends in notes. It ignores an instruction: the instruction is buried or contradicted by a later, longer section. It invents an API: the relevant file was never loaded, so improve search tools rather than adding more static text.

## Debugging with the context in hand

When a model ignores an instruction, read the assembled prompt exactly as sent. Very often the answer is visible: the instruction appears once near the start of a hundred thousand tokens, a retrieved document contradicts it, two parts of the system prompt disagree, or an earlier turn established the opposite habit. Log the full assembled context for sampled requests, with the token count of each section, so this inspection takes a minute.

Then change one thing and measure. Move the instruction closer to the question, remove the conflicting material, or give one example of the wanted behaviour. A prompt change that fixes one case can break others, so run it against a set of saved cases before shipping, exactly as you would test code.

## Compaction without amnesia

Long conversations and agent runs must shrink. Summaries lose precisely the details that turn out to matter: an exact file path, a number, a decision and its reason, something the user said not to do. Ask the compaction step to preserve named categories, keep the user's own constraints verbatim, keep the last several turns untouched, and leave a pointer to the full record so that details can be re-read on demand. Test compaction directly: ask questions whose answers were in the compacted part and see whether they can still be answered.

## Untrusted content in the window

Retrieved pages, emails, tool output and file contents are data that the model may mistake for instructions. Mark their boundaries clearly, state how they should be treated, and do not rely on that alone: restrict what tools can do after untrusted content has entered the context, and require confirmation for consequential actions. Context engineering and security are the same discussion at this point, because whatever you put in the window can steer the output.

## Ownership in a team

Prompts and context assembly are code. Keep them in version control, review changes, tag each response with the version that produced it, and roll out changes gradually. A large system prompt that many teams append to becomes contradictory; give it an owner and a budget per section, and delete instructions that no longer change any evaluated behaviour.

## Arguing the alternatives

More context window is not a substitute for selection, and fine-tuning is not a substitute for information. Put stable behaviour into the system prompt first, fine-tune only if instructions fail at scale or cost too much, and use retrieval for facts that change. When asked "why not just send everything", answer with cost per request, latency to first token and the measured loss in accuracy as irrelevant material grows, and offer to run that measurement on the actual task, since results differ by model.

## Harder follow-ups, answered

**Forty tools are available and the model picks the wrong one. What do you do?** Offer fewer at once: group tools and expose a set relevant to the task, or let the model search for tools and load descriptions on demand. Rewrite descriptions to say when to use each and when not to, and remove overlaps. Measure selection accuracy on a labelled set before and after.

**The same instruction works in testing and fails in long sessions. Why?** Later turns outweigh it, a summary dropped it, or examples in the history contradict it. Re-state durable constraints near the end of the context, keep them out of the part that gets compacted, and test with long transcripts, not only fresh ones.

**How would you decide between retrieval and a bigger window for a document assistant?** Run both on real questions, record accuracy, cost and first-token latency, and pick per question type. Single facts favour retrieval; whole-document reasoning favours the window.

## The two-minute answer

"The window is a budget split among instructions, tools, examples, retrieved material, history and room for the answer. I put stable content first so it caches, select only what the task needs, keep the question and key constraints near the end, compact old history while preserving decisions and identifiers, and mark untrusted content. I log the assembled prompt, change one thing at a time and test against saved cases. When quality drops I read what was actually sent before changing the model."

## Follow-up questions

**Why not just use a million-token window?** Cost, latency and uneven attention; it helps when everything matters.

**What must never be summarised away?** The goal, constraints, permissions and decisions already made.

**Memory across sessions?** A store written deliberately and retrieved by relevance, with deletion and provenance.
