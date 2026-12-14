## Decisions and trade-offs

- **Speed against thoroughness** of search.
- **Number of sources** in the context.
- **Cache popular answers** against freshness.

## In production

Fetched pages are untrusted: defend against injection and internal addresses. Verify citations support claims, respect publishers' rules, degrade to plain results when the model is slow and track cost per query.
