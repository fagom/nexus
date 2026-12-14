## Decisions and trade-offs

- **Chunk size and method:** content-defined chunks survive insertions; fixed ones are simple.
- **Conflicts:** keeping both copies is safe and annoying; merging is only possible for formats you understand.
- **Deduplication across users** saves space and can reveal whether someone else already has a file.
