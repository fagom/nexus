# %% [lab] 55 | Project: a cited question-answering service
# Index, retrieve with a hybrid, answer with citations and evaluate.
# %%
import nexus_lab

FILES = {"returns.md": "Returns are accepted within 30 days. A receipt is required.",
         "shipping.md": "Orders ship within 2 business days. Express shipping costs 12 dollars.",
         "warranty.md": "Hardware carries a 12 month warranty. Damage from water is excluded.",
         "account.md": "Reset a password from the sign in page. Accounts lock after 5 attempts."}
emb = nexus_lab.embeddings()
len(FILES)
# %% [task] Index
# Write `index(files)` returning a list of `{"source", "text", "vector"}`, one per sentence.
# %% [starter]
def index(files):
    return []
# %% [solution]
import re

def index(files):
    chunks = [(src, s) for src, text in files.items() for s in re.split(r"(?<=\.)\s+", text) if s]
    vectors = emb.embed_documents([s for _, s in chunks])
    return [{"source": src, "text": s, "vector": v} for (src, s), v in zip(chunks, vectors)]
# %% [check]
idx = index(FILES)
assert len(idx) == 8 and idx[0]["source"] == "returns.md" and len(idx[0]["vector"]) == 256
# %% [task] Hybrid retrieval
# Write `retrieve(idx, query, k=2)`: score each chunk by cosine similarity **plus** the fraction of query
# words it contains, best first.
# %% [starter]
def retrieve(idx, query, k=2):
    return idx[:k]
# %% [solution]
def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))

def retrieve(idx, query, k=2):
    q, qw = emb.embed_query(query), words(query)
    def score(c):
        return sum(a * b for a, b in zip(q, c["vector"])) + len(qw & words(c["text"])) / max(len(qw), 1)
    return sorted(idx, key=score, reverse=True)[:k]
# %% [check]
idx = index(FILES)
for query, source in [("how much is express shipping", "shipping.md"), ("is water damage covered", "warranty.md"),
                      ("how many attempts before an account locks", "account.md")]:
    assert retrieve(idx, query)[0]["source"] == source, f"{query!r} found {retrieve(idx, query)[0]}"
# %% [task] Answer with citations
# Write `ask(model, idx, question)` returning `{"answer", "sources"}`. Number the passages `[1]`, `[2]` in the
# system message; `sources` lists the files of the numbers the answer actually cites. If the answer cites
# nothing, return `"I don't know."` with no sources.
# %% [starter]
def ask(model, idx, question):
    return {"answer": model.invoke(question).content, "sources": []}
# %% [solution]
def ask(model, idx, question):
    hits = retrieve(idx, question)
    context = "\n".join(f"[{i}] {c['text']}" for i, c in enumerate(hits, 1))
    reply = model.invoke([("system", f"Answer from these passages and cite them.\n{context}"), ("human", question)]).content
    cited = [int(n) for n in re.findall(r"\[(\d+)\]", reply) if 0 < int(n) <= len(hits)]
    if not cited:
        return {"answer": "I don't know.", "sources": []}
    return {"answer": reply, "sources": sorted({hits[n - 1]["source"] for n in cited})}
# %% [check]
idx = index(FILES)
def good(messages):
    assert "[1]" in messages[0].content and "12 dollars" in messages[0].content
    return "It costs 12 dollars [1]."
r = ask(nexus_lab.model(good), idx, "how much is express shipping")
assert r["sources"] == ["shipping.md"] and "12" in r["answer"], r
assert ask(nexus_lab.model(["Probably free."]), idx, "express shipping?") == {"answer": "I don't know.", "sources": []}
assert ask(nexus_lab.model(["See [9]."]), idx, "express shipping?")["sources"] == [], "Ignore citations to passages that do not exist"
