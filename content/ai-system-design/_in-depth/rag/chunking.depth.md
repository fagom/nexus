## Decisions and trade-offs

- **Size and overlap:** precision against context; overlap duplicates storage and results.
- **Structure-aware splitting** beats fixed lengths for documents with headings, tables or code.
- **Retrieve small, return large:** match a sentence, supply its section.

## How it fails

A table split from its header, a pronoun separated from what it refers to, boilerplate repeated in every chunk dominating results. A parser silently drops columns or whole pages.

## In production

Inspect actual chunks, not just metrics. Keep title, section and source as metadata. Make re-chunking a repeatable pipeline, since you will change your mind, and compare strategies on a fixed question set.
