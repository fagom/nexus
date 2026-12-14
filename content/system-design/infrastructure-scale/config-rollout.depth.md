## Decisions and trade-offs

- **Speed against safety:** fast propagation is valuable in an incident and dangerous for a bad value.
- **Pull or push** to hosts.
- **Validation at write** catches shape errors, not bad judgement, so roll out in stages.
