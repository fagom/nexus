## Decisions and trade-offs

- **Sync permissions or check at query time:** copying is fast and lags; live checks are correct and slow.
- **One index per tenant or shared with filters.**
- **Freshness** per source against crawl cost.
