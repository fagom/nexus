## Questions to ask first

Which sources come first, who may see what, how fresh must answers be, and what happens when the system is unsure? What questions do employees ask today?

## 1. Requirements

**Functional**

- Employees ask questions and get answers **with citations**, drawn from wikis, drives, tickets and chat.
- Follow-up questions in the same conversation.

**Non-functional**

- 50,000 employees; ~20M documents; a few thousand updated each hour.
- **Existing document permissions must be respected.** This is the hardest requirement.
- First token under 2 seconds; cost matters.
- Making things up is the biggest risk: prefer "I couldn't find that".

## 2. Estimates

- 50k users × ~8 questions/day = 400k/day ≈ 5/s average, ~30/s peak. Query load is small.
- 20M documents × ~8 chunks = **160M chunks**. At 1,024-dim float32 that is ~650 GB of vectors; with int8 quantisation ~165 GB.
- Tokens per answer: ~4k in, ~300 out → ~1.6B input tokens a day.
- Ingestion: a few thousand documents an hour is modest; the **initial backfill** of 20M is the big job.

## 3. Ingestion

1. **Connectors** per source, using change feeds or webhooks plus periodic full reconciliation.
2. **Parse** (layout-aware for PDFs), **chunk** by structure with the title and section path.
3. **Embed**, and index in a vector **and** keyword index.
4. Store each chunk's **access-control list** (users and groups) as metadata.
5. Deletions and permission changes must propagate quickly — these are security events, not housekeeping.

## 4. Query path

1. Rewrite the question using the conversation so it stands alone.
2. Resolve the user's groups.
3. **Hybrid retrieval (BM25 + vector) with a permission pre-filter.**
4. Fuse, then **rerank** the top ~50 with a cross-encoder; keep ~8 within a token budget.
5. Generate with instructions to cite chunk ids and to say when the sources don't answer.
6. Stream, then verify citations.

## 5. Deep dive: permissions

| Approach | Problem |
|---|---|
| Post-filter results | restricted users may get too few results; easy to leak through counts or caches |
| **Pre-filter in the index** (preferred) | needs ACLs stored and kept fresh |
| Index per permission group | explodes with fine-grained sharing |

Pre-filter using group ids, and for high sensitivity **re-check access with the source system** for the final chunks before they reach the model. The model must never see text the user can't open. Cache keys must include the permission set.

## 6. Grounding and safety

- If the best rerank score is below a threshold, answer that nothing relevant was found.
- Check that cited chunks support the sentences.
- Retrieved documents are **untrusted data**: they can carry injected instructions, so the answering model gets no tools that act, and output links are sanitised.
- Show the source and its last-updated date; stale or contradictory policies are a real problem.

## 7. Evaluation

- Golden set of real questions with known source documents, including unanswerable and restricted ones.
- Retrieval recall@k, faithfulness, citation precision, correct abstention.
- **Permission tests** that must always pass.
- Thumbs up/down and unanswered-query analysis show content gaps.

## 8. Cost and latency

A small model rewrites the query; a larger one answers. Cache the system prompt prefix. Cache frequent answers **per permission scope**. Budget: rewrite 200 ms, retrieval 150 ms, rerank 150 ms, first token ~800 ms.

## 9. Staff-level concerns

Ownership of connectors, data residency, audit logs of who asked what and which sources were shown, the exposure of already over-shared documents (search makes them findable), and rebuilding the index when the embedding model changes.

## In production

Permission checks at retrieval time are the same problem Google's [Zanzibar](https://www.usenix.org/system/files/atc19-pang.pdf) addresses: a central service answering "can this user see this object?" consistently and quickly, including when permissions have just changed.

## Worked capacity

10M documents × 20 chunks = 200M chunks. At 768 dimensions that is about 600 GB of full vectors, or a few tens of GB of quantised codes. Initial embedding at 2,000 chunks a second takes over a day; incremental updates are small.

## API and data model

```
POST /ask {question, conversation_id} → stream {text, citations[]}
document(id, source, uri, acl_ref, version, deleted)
chunk(id, document_id, position, text, vector, acl_ref)
```

## Deep dive: keeping permissions correct

Copying access lists onto chunks makes filtering fast but stale. Sync changes from each source with low delay, and **re-check** the final handful of passages against the live permission system before they reach the model. Revocations and deletions should be treated as urgent events, not batch work.

## Deep dive: parsing quality

Most bad answers trace to ingestion: tables flattened into noise, headers lost, scanned pages unreadable. Keep structure, attach the title and section path to each chunk, and sample parsed output by source type.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Connector stops | stale answers | freshness alarm per source |
| Permission sync lag | exposure | live re-check, fail closed |
| Nothing relevant | invented answer | say it was not found |
| Injected instructions in a document | misuse | no side-effect tools, output link limits |

## Rollout and cost

Start with one department and collect real questions into an eval set. Measure retrieval recall separately from answer quality so you know which half to fix. Cost is generation tokens; rerank and send fewer, better passages.

## Debugging "it says it cannot find it"

The user knows the document exists. Walk the pipeline: was the source connected and crawled, did parsing extract the text (scanned pages, tables and slides often fail), was it chunked sensibly, is it in the index, does this user have permission as the system understands it, did retrieval rank it, and did it fit in the prompt? An internal tool that shows each step for a given user and query turns vague complaints into fixable defects. Permission mismatches are frequent, because group membership in the source system and in your copy drift apart.

## Freshness and deletion

State how long after a change the answer reflects it, per source. Use change notifications where the system offers them and periodic reconciliation to catch what they miss, including deletions. A document that was deleted or made private and still appears in answers is a security incident, so removal deserves a faster path than addition, plus a final permission check at query time for sensitive sources.

## Trust in answers

Cite the passage for each claim and link to the source at the right place. Show the document's date and owner, which lets the reader judge staleness. When sources disagree, say so. When nothing relevant is found, say that and suggest where to ask; a fluent guess about a company policy does real damage. Collect feedback on answers and route repeated gaps to the content owners, since many failures are missing or outdated documents, not model faults.

## Injection from internal content

Internal documents can carry instructions too, deliberately or by accident: an email in the index saying to ignore previous guidance. Treat retrieved text as data, keep the assistant's actions limited and confirmed, and never let one user's retrieved content influence what another user can see.

## Arguing the alternatives

Improving the company's existing search and adding a summary on top may solve most of the problem at a fraction of the effort. A long context window over a small fixed corpus avoids a retrieval system entirely. Full retrieval with permissions is justified by many sources, much content and strict access rules. Start with two high-value sources, measure answer accuracy on questions employees actually asked, and expand from there; a design that begins by connecting everything usually ends with permissions nobody trusts.

## Harder follow-ups, answered

**Two users ask the same question and get different answers. Is that a bug?** Not necessarily: their permissions differ. It is a bug if their accessible sources are identical. Make the sources visible with each answer, and never cache answers across permission sets.

**How do you answer questions that need a table or a total?** Retrieval of text chunks is poor at aggregation. Route such questions to a query over structured data, with access control applied there, and say when the system cannot compute a reliable figure.

## The two-minute answer

"Connectors sync documents and their permissions; parsing and chunking preserve structure; chunks are indexed for keyword and vector search. A query is filtered by the user's permissions, retrieved, reranked and answered with citations, or declined when evidence is weak. Deletions and permission changes take a fast path and sensitive sources are checked again at query time. Retrieved text is untrusted data. I evaluate retrieval and answers separately on real questions, show each stage for debugging, and start with a few sources where trust can be earned before connecting everything."

## What interviewers look for

- **Mid level:** chunk, embed, retrieve, generate.
- **Senior:** hybrid search, reranking, citations, incremental indexing, evaluation.
- **Staff:** permission enforcement and freshness as security properties, injection, rollout and re-indexing strategy, organisational content quality.
