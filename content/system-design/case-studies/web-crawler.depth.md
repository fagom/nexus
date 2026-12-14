## Decisions and trade-offs

- **Breadth or priority:** order the frontier by expected value and change frequency.
- **Exact or probabilistic "seen" set:** a Bloom filter saves great memory and skips a few new pages.
- **Partition by host,** which makes politeness local to one worker.

## In production

Obey robots rules, limit requests per host, identify your crawler with a way to contact you and back off on errors; a crawler that ignores these is indistinguishable from an attack and will be blocked. Defend against endless generated URLs with depth and per-host budgets. Block fetches of internal addresses, including after redirects, so a hostile page cannot make the crawler probe your own network. Treat fetched content as untrusted input to parsers.
