## Decisions and trade-offs

- **Precompute routes' shortcuts** for speed, at the price of slow updates when roads change.
- **Vector or raster tiles:** small and styleable against simple to draw.
- **Live traffic weight** against route stability.

## How it fails

Stale map data sends drivers to closed roads. Many users rerouted the same way create the congestion being avoided. A bad data import damages a region. Location collected too often drains batteries.

## In production

Version map data, validate each build against known routes and roll out gradually with rollback. Aggregate and anonymise location traces, which are highly identifying. Cache tiles aggressively and provide offline behaviour.
