# %% [task] Harder: permissions were revoked
# Write `retrieve(chunks, user_groups, deleted, k)`: `chunks` are `(score, doc_id, acl, text)`. Return the
# top `k` texts by score among documents not deleted whose `acl` shares a group with the user, at most one
# chunk per document. An empty `acl` means nobody.
# %% [starter]
def retrieve(chunks, user_groups, deleted, k):
    top = sorted(chunks, reverse=True)[:k]
    return [t for _, _, acl, t in top if acl & user_groups]
# %% [solution]
def retrieve(chunks, user_groups, deleted, k):
    out, seen = [], set()
    for score, doc, acl, text in sorted(chunks, key=lambda c: -c[0]):
        if doc in seen or doc in deleted or not acl & user_groups:
            continue
        seen.add(doc)
        out.append(text)
        if len(out) == k:
            break
    return out
# %% [check]
chunks = [(0.9, "d1", {"hr"}, "salary"), (0.8, "d2", {"all"}, "a"), (0.7, "d2", {"all"}, "a2"),
          (0.6, "d3", {"all"}, "old"), (0.5, "d4", set(), "orphan"), (0.4, "d5", {"all"}, "b")]
assert retrieve(chunks, {"all"}, {"d3"}, 3) == ["a", "b"]
assert retrieve(chunks, {"all", "hr"}, set(), 2) == ["salary", "a"]
