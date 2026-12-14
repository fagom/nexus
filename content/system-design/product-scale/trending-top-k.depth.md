## Decisions and trade-offs

- **Exact or approximate:** sketches use little memory and overestimate slightly.
- **Window length** decides whether "trending" means now or today.
- **Compare with a baseline** so always-popular items do not dominate.

## How it fails

One very popular item overloads its partition. Bots manufacture a trend. Late events shift past windows. Merging per-partition top lists misses an item that was moderately popular everywhere.

## In production

Count distinct actors, not only events, and filter abuse before counting. Provide a way to remove a harmful trend at once. Monitor lag and compare approximate results with an exact batch job on a sample to keep the error honest.
