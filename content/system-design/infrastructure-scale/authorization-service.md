## Requirements

"Design permissions for a product like Drive, where sharing is nested and every request must be checked." This is one of the most realistic platform questions, and it is where a naive answer collapses.

**Functional:** `check(user, relation, object)`; share with users, groups and nested groups; permissions inherited from folders; list what a user can access; audit.

**Non-functional:** checks on every request, so p99 around 10 ms; extremely high availability (if it is down, everything is down); **never grant access that has been revoked** in a way that leaks new content; billions of objects.

## Data model: relationships, not role columns

Store facts as tuples:

```
object#relation@subject
doc:plan#viewer@user:ana
doc:plan#parent@folder:q3
folder:q3#viewer@group:eng#member
group:eng#member@user:bo
```

A subject can be a user or a **userset** (`group:eng#member`), which gives nesting for free.

A per-type configuration says how relations combine:

```
relation viewer: direct ∪ editor ∪ (viewer of parent)
relation editor: direct ∪ owner
```

Changing policy ("editors may comment") edits the config, not billions of rows. This is the model Google describes in its Zanzibar paper.

## API

```
write(tuples[], precondition)        check(subject, relation, object, token?)
expand(object, relation) → tree      read(filter)            watch(since)
```

## Numbers

Say 100k product QPS with 10 checks each: 1M checks/s, peaks higher. Zanzibar reports millions of checks a second over trillions of tuples, with 95th-percentile latency under 10 ms and availability above 99.999%. Reads dominate writes by orders of magnitude, so this is a globally replicated, heavily cached read system.

## Architecture

- **Tuple store:** a globally consistent database sharded by object. Zanzibar uses Spanner.
- **Check servers:** evaluate the config by recursive lookups, fanning out to each other with consistent hashing so identical subproblems land on the same server's cache.
- **Changelog:** every write, consumed by indexers and by clients that keep their own derived data.
- **Group index:** precomputed membership for deep or huge groups.

## Deep dive 1: the "new enemy" problem

Two ways stale permission data leaks:

1. Ana removes Bo from a folder, **then** adds a secret document to it. A check using an older permission snapshot but the new content lets Bo read it.
2. Ana revokes Bo's access, then edits the document. A stale snapshot lets Bo see the new content.

Fully consistent reads for every check would fix it and destroy latency. The answer is a **consistency token** (Zanzibar's *zookie*):

- When content changes, the application asks the service for a token representing "now" and **stores it with the content**.
- A later check passes that token. The service may use any snapshot **at least that fresh**.

Checks can then be served from local replicas and caches, while causality between permission changes and content is preserved. Ordering the writes correctly requires externally consistent timestamps from the database. Explaining this is what separates a staff answer.

## Deep dive 2: evaluating a check fast

`check(viewer, doc)` becomes a tree of lookups: direct tuple, editors, the parent folder's viewers, each group. 

- Evaluate branches **concurrently** and cancel as soon as one succeeds (for unions).
- Cache results keyed by (object, relation, snapshot). **Quantise** snapshot timestamps so requests share entries.
- **Deduplicate** identical in-flight subrequests, which is what stops a hot document from stampeding.
- **Hedge** slow reads to a second replica.

For pathological nesting (a group in a group in a group, or a group with 500k members), precompute a flattened set: an offline pipeline builds it and a stream from the changelog keeps it current. Membership then becomes a set intersection instead of a recursive walk. Zanzibar's indexer is called Leopard.

## Deep dive 3: listing and search

"Show me every document I can see" is the hard query: you cannot run a check on a billion documents. Options:

- Reverse-expand: from the user, find groups, then objects shared with them. Works when the set is small.
- Feed the changelog into the **search index**, storing on each document the principals that can see it; filter at query time, then run a final check on the returned page, because the index lags.

Always do the final check on results. An index is a candidate generator, not an authority.

## Availability and failure

- Deploy in every region; reads never need another region when the token allows it.
- If the service is unreachable, **fail closed** for writes and sensitive reads. A short client-side cache with a strict lifetime absorbs blips.
- Protect against expensive queries: limit depth and fan-out per request and isolate clients by quota.
- Detect cycles in group membership.

## Rollout

Migrating an existing product: dual-write tuples from the old permission tables, **shadow** every check and compare answers, investigate every disagreement, then switch reads per endpoint. Keep the audit trail from the first day.

## Debugging a denied request

"Why can this person not open the document?" is the daily question. Provide an explain operation that returns the chain of relationships checked and where it stopped, at a stated snapshot version. Without it, engineers guess at group nesting. Log decisions for sensitive resources, and alert on a sudden rise in denials after a model change, which is how a bad rule shows up first.

## Follow-up questions

**RBAC or this?** Roles are a few relations in this model. Use plain roles when sharing is not per object.

**Where do attribute rules (time of day, IP) go?** As conditions evaluated by the caller or attached to tuples; keep them few, since they defeat caching.

**Who can call check?** Only authenticated services, scoped to their own namespaces.


## A worked check

Is `user:bo` a viewer of `doc:plan`?

1. Direct tuple `doc:plan#viewer@user:bo`? No.
2. Is Bo an editor or owner of the document? No.
3. Parent is `folder:q3`. Is Bo a viewer of the folder?
4. The folder's viewers include `group:eng#member`.
5. Is Bo a member of `group:eng`? Yes, so the answer is allow.

Steps 1–3 run concurrently. As soon as one branch proves membership, the rest are cancelled. Intersections and exclusions (`viewer and not blocked`) must wait for both sides, so they cost more; use them sparingly.

## Caching without leaking

A cache that ignores time would keep granting revoked access. Key every entry by snapshot, and choose snapshots from a small set (rounded timestamps) so many requests share them. A request carrying a token newer than the cached snapshot skips that entry. Most checks carry no special freshness need and use a slightly old snapshot, which is why hit rates stay high.

Clients may cache decisions too, but only with a short lifetime and only where a few seconds of stale access is acceptable. Write that number down; security reviewers will ask.

## Multi-tenancy and limits

- Each product defines its own namespace and relation rules; changes to rules are reviewed like code and tested against a suite of expected decisions.
- Per-client quotas, so one product's expensive graph cannot starve others.
- Maximum recursion depth and result sizes.
- Separate capacity for interactive checks and bulk listing.

## Failure modes, rollout and cost

| Failure | Effect | Response |
|---|---|---|
| Database region lost | writes and fresh reads affected | serve from other replicas |
| Hot object | one server overloaded | cache, deduplicate, hedge |
| Deep group nesting | latency spike | precomputed membership index |
| Index lag | search shows stale results | final check on the page |
| Bad rule change | mass allow or deny | tests, staged rollout, instant revert |

A bad rule is the scariest failure: it is a configuration change that alters security for everyone. Roll it out in shadow first and compare decisions.

Cost is mostly check compute and replicated storage. The levers are cache hit rate, snapshot rounding and avoiding repeated checks in one request (check once at the edge of the request and pass the decision along internally).

## In production

Google's *Zanzibar* paper (USENIX ATC 2019) describes relation tuples, userset rewrite rules, zookies and the new-enemy problem, the Leopard index, and its published scale and latency. Open-source systems such as SpiceDB and OpenFGA implement the same model.

## Harder follow-ups

**An employee is offboarded. How fast is access gone?** Removing group membership takes effect as soon as snapshots advance past the write, typically seconds. For emergencies, deny at authentication as well.

**Show me who can access this document.** `expand` returns the userset tree; flatten it, paginating large groups. It is an audit path, not a request path.

**Why not embed permissions in the user's token?** Tokens grow without bound, and revocation waits for expiry. Put identity and coarse roles in the token; keep per-object permission in the service.

**How do you test a permission model?** A table of tuples and expected decisions, run on every rule change, plus shadow evaluation on production traffic.


## Namespace design tips

Model the product's nouns as types and keep relations few: owner, editor, viewer, parent, member. Separate *relations* (stored facts) from *permissions* (computed from them), so `can_comment` can change without rewriting data. Avoid per-object special cases; if one customer needs an exception, express it as a group rather than a new relation. Delete tuples when objects are deleted, or orphaned grants will resurface if an identifier is ever reused.
