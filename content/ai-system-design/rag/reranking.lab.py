# %% [lab] 30 | Retrieve wide, rerank narrow
# %%
import nexus_lab

passages = ["Python is a snake found in Asia.", "Python 3.13 was released with a new REPL.",
            "The Python REPL can now edit multiple lines.", "Java has a REPL called jshell.",
            "A REPL reads, evaluates and prints."]
emb = nexus_lab.embeddings()

def retrieve(query, k):
    q = emb.embed_query(query)
    score = lambda p: sum(a * b for a, b in zip(q, emb.embed_query(p)))
    return sorted(passages, key=score, reverse=True)[:k]

retrieve("new Python REPL features", 4)
# %% [task] A reranking stage
# `judge` is a model that replies with a number 0 to 10 for a (query, passage) pair. Write
# `rerank(judge, query, candidates, top)` returning the `top` passages by that score. A reply that is not a
# number counts as 0.
# %% [starter]
def rerank(judge, query, candidates, top=2):
    return candidates[:top]
# %% [solution]
def rerank(judge, query, candidates, top=2):
    def score(p):
        reply = judge.invoke(f"Score 0-10.\nQuery: {query}\nPassage: {p}").content
        try:
            return float(reply.strip())
        except ValueError:
            return 0.0
    return sorted(candidates, key=score, reverse=True)[:top]
# %% [check]
def script(messages):
    p = messages[-1].content.split("Passage: ")[1]
    return "9" if "multiple lines" in p else "8" if "3.13" in p else "no idea" if "snake" in p else "1"
judge = nexus_lab.model(script)
out = rerank(judge, "new Python REPL features", retrieve("new Python REPL features", 5), 2)
assert out == [passages[2], passages[1]], out
assert judge.calls == 5, "Score each candidate once"
