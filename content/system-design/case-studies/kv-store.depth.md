## Decisions and trade-offs

- **Quorum settings:** R + W > N gives overlap and costs latency and availability.
- **Conflict handling:** last write wins is simple and loses data; version vectors keep both and push the merge to the application.
- **Leaderless or leader per partition:** always writable against simpler consistency.
