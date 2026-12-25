## Questions to ask first

Which editors and languages, completion only or chat and edits too, what latency is acceptable, and may code leave the customer's network?

## 1. Requirements

**Functional**

- Inline code completions as the developer types.
- A chat panel that can answer questions about the codebase and propose edits.

**Non-functional**

- Completions must appear within **~300 ms**, or they're ignored.
- Chat can take seconds but should stream.
- Source code is sensitive: clear data handling and retention.
- 1M developers.

## 2. Estimates

- Completions: 500k concurrent working hours of typing, a request every few seconds after debouncing → **~50k requests/s** peak. ~2k input tokens, ~50 output.
- Chat: far fewer, ~1k requests/s, but 10–50× the tokens.
- Completions therefore need a **small, fast model**; chat can use a large one.

## 3. Completion latency budget

| Step | Time |
|---|---|
| debounce and context gathering (client) | 50 ms |
| network | 50 ms |
| queue + prefill | 80 ms |
| decode ~30 tokens | 120 ms |

Serve from regions near users, stream, **cancel** the request as soon as the user types something that invalidates it, and reuse cached prefixes of the same file.

## 4. Context: what the model sees

The quality of a suggestion depends mostly on context.

- Text before and **after** the cursor (fill-in-the-middle models).
- Imports, type definitions and signatures from related files (language server).
- Recently edited and open files.
- Similar code from the repository, via a local or server-side **index**.
- Project rules and conventions.

Pack these into a strict token budget, ordered so stable content comes first for caching.

## 5. High-level design

1. **Editor plugin**: decides when to trigger, gathers context, shows and measures suggestions.
2. **Gateway**: auth, quotas, organisation policy.
3. **Router**: completion model vs chat model.
4. **Inference**: batching, prefix caching, speculative decoding (very effective on code).
5. **Post-processing**: stop at sensible boundaries, check syntax, filter secrets and licence-matching code.
6. **Indexer**: keeps repository embeddings fresh from changed files.

## 6. Chat and edits

Chat retrieves relevant files using both search (grep, symbols) and embeddings, then streams. Proposed edits are shown as a **diff** for the developer to accept; applying them is a separate, checkable step.

## 7. Evaluation

- Offline: tasks built from real repositories — does the completed code compile and pass tests?
- Online: **acceptance rate**, characters kept after some minutes, latency, how often users undo. Acceptance alone rewards short, trivial suggestions.

## 8. Privacy and security

Exclude ignored and secret files, don't train on customer code without permission, offer zero-retention modes, isolate tenants' indexes, and treat repository text as untrusted for the chat features (injection via comments or docs).

## 9. Staff-level concerns

Cost per developer per month against price, capacity across time zones, enterprise deployment options, rollout of model changes without surprising users, and how quality differs by language.

## In production

Prefix caching matters here because every keystroke re-sends nearly the same context; [SGLang](https://arxiv.org/abs/2312.07104) is one published approach to reusing shared prefixes in serving.

## Worked capacity

1M developers, 500 completion requests a day each, is about 6,000 requests a second on average and several times that in working hours. With 3k input and 50 output tokens, input processing dominates, so prefix caching and cancellation are the main levers.

## API and data model

```
POST /complete {file, cursor, prefix, suffix, neighbours[]} → completion | empty
POST /feedback {completion_id, accepted, retained_after_30s}
index(repo, path, chunk, symbol, vector, commit)
```

## Deep dive: don't ask too often

Debounce typing, cancel the previous request when a new key arrives, skip when the cursor is mid-word or the user is deleting, and reuse the last suggestion if the user typed its first characters. Each cancelled or unwanted completion is wasted GPU time.

## Deep dive: fill in the middle

Completion needs the text **after** the cursor too. Models trained to fill in the middle receive prefix and suffix, which avoids suggestions that duplicate the closing lines.

## Deep dive: indexing a repository

Parse into functions and classes, embed and keep a symbol graph, update incrementally on changes, and respect ignore files so secrets are never indexed or sent.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Slow model | suggestion arrives after typing moved on | deadline, drop it |
| Secret in context | leak | scan and redact before sending |
| Licensed code reproduced | legal risk | similarity filter |
| Stale index | invented APIs | incremental updates |

## Rollout and cost

Measure acceptance rate **and retention** of accepted code, since acceptance alone rewards short trivial suggestions. Ramp new models by language. Cost per developer per month is the number the business tracks.

## Debugging low acceptance

Acceptance rate falls and the team blames the model. Segment first: by language, editor, repository size, suggestion length, position in the file and latency. A drop confined to one editor version is a client bug. A drop with rising latency means users typed past the suggestion before it arrived. A drop in large repositories suggests context retrieval is choosing poor files. Keep, with consent, enough about the prompt construction (which snippets, from where) to reproduce a bad suggestion.

Acceptance alone misleads, since short trivial suggestions are accepted often. Track how much accepted code survives after some minutes, the characters saved, and whether it introduced build errors.

## Cancellation and waste

Most completion requests are obsolete before they finish because the user kept typing. Cancel them all the way to the accelerator, debounce on the client, and reuse a previous suggestion when the new keystrokes match its beginning. These reduce load more than any model optimisation, and naming them shows that you have thought about the real traffic.

## Security of suggestions

Generated code can contain vulnerabilities, insecure defaults, invented package names that an attacker could register, or text close to licensed source. Run fast static checks on suggestions, verify that imported packages exist and are reputable, filter near-verbatim matches against known licensed code, and never include secrets found in the workspace in a prompt. Repository content is untrusted input: a comment can contain instructions aimed at the model, which matters as soon as the assistant can act.

## Rolling out a model

Offline, check that completions compile and pass tests on held-out repositories, and that latency stays within budget at realistic batch sizes. Online, ramp by user percentage and compare retention of accepted code, not only acceptance. A larger model that is smarter and slower often loses; state the latency budget as a hard constraint and evaluate under it.

## Arguing the context strategy

Sending more files costs latency and money and can distract the model. Cheap signals (open tabs, recently edited files, imports, names near the cursor) go a long way. Embedding search over the repository helps for distant definitions and needs an index that stays current as the branch changes. A language server gives exact definitions and types where available. Combine them under a token budget, and measure each source's contribution by switching it off.

## Harder follow-ups, answered

**The budget is 200 ms. Where does it go?** Client debounce and context collection, network, queueing, prompt processing, generation of the first useful tokens, then filtering. Stream the result, stop at a natural boundary such as the end of a statement or block, keep prefix caches warm for the file being edited, serve from a region near the user, and use a small model for single-line completion. Give each part a number and say which you would cut first.

**An enterprise forbids code leaving their network. What changes?** The model runs inside their environment, so you need a smaller model that fits their hardware, offline updates, local indexing and telemetry that carries no source. Quality evaluation becomes harder because you cannot see their failures; ship an evaluation tool they can run and report scores from.

**How do you keep the repository index current?** Re-index changed files on save, keyed by content hash so unchanged files cost nothing, and share the index for the common branch across a team while overlaying each developer's local edits. Stale context is worse than none when it suggests functions that no longer exist.

**How would you know a new model is worse for one language?** Slice every metric by language before shipping. An overall gain can hide a loss in a smaller language that matters greatly to the users of it.

## The two-minute answer

"The editor gathers nearby code and relevant snippets under a token budget, a small fast model completes within a couple of hundred milliseconds with cancellation and prefix caching, and filters remove unsafe or copied output. Chat and edits use a larger model. I measure retained code and latency, respect enterprise privacy, and roll models out by cohort and language."

## What interviewers look for

- **Mid level:** editor → server → model.
- **Senior:** latency budget, context assembly, two model tiers, cancellation and caching, acceptance metrics.
- **Staff:** unit economics, privacy and tenancy, evaluation that reflects real value, rollout strategy.
