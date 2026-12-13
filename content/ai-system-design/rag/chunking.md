## Why chunking decides RAG quality

Retrieval-augmented generation finds relevant pieces of your documents and gives them to the model as context. The **pieces** are chunks, and they're the unit of everything downstream: what gets embedded, what the index returns, what the model reads, and what gets cited. If a chunk splits a table from its header, cuts a procedure in half, or mixes three unrelated topics, no amount of clever retrieval fixes it. Many RAG failures that look like "the model hallucinated" are really "the right information was never in a retrieved chunk".

## Step 1: parse documents properly

Before chunking, turn raw files into clean, structured text:

- **PDFs** are layout, not text: columns, headers and footers, page numbers, tables and figures. Use layout-aware parsers (or vision-language models for hard documents) that preserve reading order, headings and tables.
- **HTML / wikis**: strip navigation and boilerplate; keep headings, lists, code blocks and links.
- **Office documents, slides, spreadsheets**: extract with structure; slides often need their titles and speaker notes together.
- **Tables**: keep them intact, convert them to Markdown or serialise each row with column names ("Plan: Pro; Price: $40; Seats: 10").
- **Images and diagrams**: caption them (with a vision model) if their content matters.

Keep **structure as metadata**: document title, section path (`Handbook > Leave > Parental leave`), page number, URL, author, last-modified date, access permissions.

## Step 2: choose a chunking strategy

**Fixed-size chunks** (e.g. 500 tokens with 50–100 tokens overlap): simple and predictable. Overlap reduces the chance that an answer straddles a boundary. Ignores structure, so chunks can start mid-sentence or mix sections.

**Recursive / structure-aware splitting**: split on the document's natural boundaries — sections, then paragraphs, then sentences — and only fall back to smaller units when a piece exceeds the size limit. This keeps coherent units together and is a strong default.

**Semantic chunking**: embed sentences and start a new chunk where similarity between neighbouring sentences drops (a topic shift). Can produce more coherent chunks for unstructured prose, at extra compute cost; benefits vary by corpus.

**Document-specific**: code split by function or class; chat logs by conversation; FAQs by question–answer pair; legal contracts by clause; API docs by endpoint.

## Size trade-offs

- **Small chunks** (100–300 tokens): precise embeddings and retrieval, less irrelevant text in the prompt — but they lose surrounding context ("it" with no antecedent) and need more chunks to answer broad questions.
- **Large chunks** (800–1,500 tokens): more context per chunk, but the embedding averages several ideas and matches less precisely, and each retrieved chunk consumes more of the context window.

Typical starting point: **300–800 tokens** with structure-aware splitting and ~10–15% overlap, then **tune with evals**.

## Techniques that get the best of both

- **Contextual headers**: prepend the document title and section path to each chunk's text before embedding ("Employee Handbook › Leave › Parental leave: Employees are eligible…"). Cheap and very effective.
- **Contextual retrieval**: use an LLM to write a one- or two-sentence summary situating each chunk within its document, and prepend it before embedding and keyword indexing. Reported to substantially reduce retrieval failures, at a one-off indexing cost (manageable with prompt caching).
- **Small-to-big (parent–child) retrieval**: index small chunks for precise matching, but return the larger parent section (or neighbouring chunks) to the model.
- **Multiple representations**: index a chunk's text, its summary and hypothetical questions it answers, all pointing to the same chunk.

## Keeping the index fresh

- Store a **content hash** per document and chunk; re-chunk and re-embed only what changed.
- Delete chunks of deleted documents promptly — stale chunks produce confidently wrong answers.
- Version your chunking and embedding configuration; changing either means re-indexing, ideally into a new index you switch to atomically after evaluating it.

## Worked example: an HR policy assistant

- 4,000 policy documents (PDF and wiki), ~12M tokens total.
- Structure-aware splitting by heading; max 600 tokens, 80 overlap; tables kept whole; each chunk prefixed with title + section path; metadata: country, policy owner, effective date, permission groups.
- Result: ~28,000 chunks. Embedding cost is trivial; contextual summaries via a small LLM cost a few dollars with prompt caching.
- Evals on 300 real employee questions: recall@5 rose from 71% (fixed 512-token chunks) to 86% (structure-aware + headers) to 91% (with contextual summaries).

## What interviewers probe

- **Mid/senior:** parsing as a first-class step, chunk size trade-offs, overlap, structure-aware splitting, and metadata for filtering and citations.
- **Staff:** contextual retrieval and parent–child strategies, incremental re-indexing and deletion, versioned index rebuilds, and using evals to choose chunking parameters rather than guessing.
