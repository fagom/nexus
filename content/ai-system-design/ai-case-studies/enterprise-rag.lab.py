# %% [lab] 40 | Permission-aware retrieval
# %%
import nexus_lab

DOCS = [{"id": "salaries", "text": "engineering salary bands and pay review", "groups": {"hr"}},
        {"id": "leave", "text": "annual leave policy and holidays", "groups": {"all"}},
        {"id": "roadmap", "text": "product roadmap and pay features", "groups": {"eng", "hr"}}]
USERS = {"asha": {"all", "eng"}, "ravi": {"all", "hr"}, "guest": set()}
emb = nexus_lab.embeddings()
len(DOCS)
# %% [task] Filter before ranking
# Write `search(user, query, k=2)` returning document ids the user may read (they share a group), most
# similar first. A document the user cannot read must never be scored or returned.
# %% [starter]
def search(user, query, k=2):
    q = emb.embed_query(query)
    ranked = sorted(DOCS, key=lambda d: -sum(a * b for a, b in zip(q, emb.embed_query(d["text"]))))
    return [d["id"] for d in ranked[:k]]
# %% [solution]
def search(user, query, k=2):
    q = emb.embed_query(query)
    visible = [d for d in DOCS if d["groups"] & USERS.get(user, set())]
    ranked = sorted(visible, key=lambda d: -sum(a * b for a, b in zip(q, emb.embed_query(d["text"]))))
    return [d["id"] for d in ranked[:k]]
# %% [check]
assert "salaries" not in search("asha", "salary bands", 3), "A leak"
assert search("ravi", "salary bands")[0] == "salaries"
assert search("guest", "leave") == [] and search("nobody", "leave") == []
assert len(search("asha", "pay", 2)) == 2, "Filter first, then take k, so results are not starved"
