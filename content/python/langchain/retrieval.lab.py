# %% [lab] 35 | A tiny RAG pipeline
# %%
import nexus_lab
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

docs = [Document("Refunds are accepted within 30 days with a receipt.", metadata={"source": "refunds.md"}),
        Document("Standard shipping takes five business days.", metadata={"source": "shipping.md"}),
        Document("Passwords must be at least eight characters.", metadata={"source": "security.md"})]
store = InMemoryVectorStore(nexus_lab.embeddings())
store.add_documents(docs)
[(d.metadata["source"], round(s, 2)) for d, s in store.similarity_search_with_score("how long does shipping take", k=2)]
# %% [task] Answer with a citation
# Write `ask(model, question)`: retrieve the best 2 documents, call the model with a system message that
# contains each as `[source] text`, and return `(answer, sources)`. If the best score is below 0.15, return
# `("I don't know.", [])` **without calling the model**.
# %% [starter]
def ask(model, question):
    return model.invoke(question).content, []
# %% [solution]
from langchain_core.messages import SystemMessage, HumanMessage

def ask(model, question):
    hits = store.similarity_search_with_score(question, k=2)
    if hits[0][1] < 0.15:
        return "I don't know.", []
    context = "\n".join(f"[{d.metadata['source']}] {d.page_content}" for d, _ in hits)
    reply = model.invoke([SystemMessage(f"Answer only from these passages:\n{context}"), HumanMessage(question)])
    return reply.content, [d.metadata["source"] for d, _ in hits]
# %% [check]
def grounded(messages):
    assert "[refunds.md]" in messages[0].content, "Put the passages, with sources, in the system message"
    return "Within 30 days."
answer, sources = ask(nexus_lab.model(grounded), "are refunds accepted after 30 days with a receipt")
assert answer == "Within 30 days." and sources[0] == "refunds.md", (answer, sources)
m = nexus_lab.model([])
assert ask(m, "zzz qqq xxv") == ("I don't know.", []) and m.calls == 0, "No evidence, no model call"
