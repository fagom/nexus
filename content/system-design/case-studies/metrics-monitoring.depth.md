## Decisions and trade-offs

- **Pull or push:** pulling shows which targets are down; pushing suits short-lived jobs.
- **Downsample old data:** cheaper to keep and query, with less detail.
- **Cardinality limits** protect the system and reject some legitimate labels.
