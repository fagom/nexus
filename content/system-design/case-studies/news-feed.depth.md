## Decisions and trade-offs

- **Fan-out on write or read:** precomputed feeds read fast and are costly for accounts with millions of followers; a hybrid pushes for most and pulls for the few.
- **Store ids, not posts,** in feeds, so edits and deletions apply once.
- **Freshness against cost:** skip precomputation for inactive users.
