## Decisions and trade-offs

- **Cell size:** small cells limit the blast radius and multiply operations and spare capacity.
- **Partition key:** most requests must be served within one cell.
- **A thin router** in front must be far simpler and more reliable than what it routes to.

## How it fails

The router or a shared dependency behind all cells becomes the real single point of failure. One giant customer does not fit in a cell. Cross-cell features creep in and couple them again. Cells drift apart in version or configuration, so a fix works in one and not another.

## In production

Automate creating and deploying cells, or the operating cost defeats the idea. Roll changes out one cell at a time with automatic halt. Monitor per cell and keep headroom for moving tenants. Build the tool that migrates a tenant between cells before you need it.
