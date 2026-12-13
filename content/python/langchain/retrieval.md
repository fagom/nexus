## Pieces

Loader, splitter, embeddings, vector store, retriever, prompt. LangChain gives each an interface; `InMemoryVectorStore` is enough to learn with.

## Labs and embeddings

`nexus_lab.embeddings()` is a small hashing embedding: it matches shared words and fragments, not meaning. A real model would do better on paraphrases.
