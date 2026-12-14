## Decisions and trade-offs

- **Replication or erasure coding:** copies are simple and quick to repair; coding uses much less space and costs more to rebuild.
- **Storage class:** cold tiers are cheap to keep and slow or costly to read.
- **Direct upload** with a signed URL spares your servers and needs checks afterwards.

## How it fails

A bucket left public exposes everything in it. Metadata in the database and the object itself disagree after a partial failure, leaving dangling references or orphans that cost money for ever. A signed URL with a long life is shared onward. Listing millions of objects to find something is slow and expensive.

## In production

Block public access by default, encrypt, and keep signed links short-lived. Record the object's size and checksum, and verify uploads. Use lifecycle rules to expire temporary and incomplete uploads. Enable versioning where deletion mistakes matter, and remember that deleting personal data must include old versions. Watch request and transfer costs, not only stored bytes.
