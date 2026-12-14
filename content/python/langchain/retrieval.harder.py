# %% [task] Harder: retrieval with permissions
# Write `search(docs, query, groups, k=2, floor=1)`: `docs` are `(text, group)`. Score by the number of
# distinct query words in the text. Only search documents whose group is in `groups`, drop scores below
# `floor`, best first, ties in original order.
# %% [starter]
def search(docs, query, groups, k=2, floor=1):
    words = query.lower().split()
    ranked = sorted(docs, key=lambda d: -sum(w in d[0].lower() for w in words))[:k]
    return [text for text, group in ranked if group in groups]
# %% [solution]
def search(docs, query, groups, k=2, floor=1):
    words = set(query.lower().split())
    scored = [(len(words & set(text.lower().split())), text) for text, group in docs if group in groups]
    hits = sorted((s for s in scored if s[0] >= floor), key=lambda s: -s[0])
    return [text for _, text in hits[:k]]
# %% [check]
docs = [("salary bands and pay review", "hr"), ("salary pay dates for all", "all"),
        ("office pay parking", "all"), ("salary pay review notes", "hr")]
assert search(docs, "salary pay review", {"all"}) == ["salary pay dates for all", "office pay parking"]
assert search(docs, "salary pay review", {"all", "hr"}, k=1) == ["salary bands and pay review"]
assert search(docs, "holiday", {"all"}) == []
