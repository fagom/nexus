### What this is about
Search works on pieces of documents, not whole ones. Cut badly and the answer is split across two pieces, or a table loses its header. You write two chunkers.

### What you need to know
- A **chunk** should be small enough to be specific and large enough to make sense alone.
- **Overlap** repeats the last few words in the next chunk, so a sentence on the boundary is not lost.
- Keeping the **heading** with each chunk says what it is about.
- Some blocks, such as Markdown tables, must not be cut.

### What you'll do
Run the first cell to see a document with three headed sections, then do both tasks.

## Task 1
Write `chunk(doc, max_words=12, overlap=3)`. Split at `# ` headings. Within a section, cut the words into pieces of at most `max_words`, each new piece starting with the last `overlap` words of the one before.

**Return** a list of `{"heading": "Returns", "text": "..."}`. No words may be lost, and pieces never cross sections.

## Task 2
Write `blocks(text, limit)`, where `limit` is in **characters**.
1. Split into paragraphs on blank lines.
2. A paragraph longer than `limit` is split between words, unless every line starts with `|` (a table), which stays whole.
3. Then join neighbouring pieces with a blank line while the result stays within `limit`.

**Return** the list of chunks.
