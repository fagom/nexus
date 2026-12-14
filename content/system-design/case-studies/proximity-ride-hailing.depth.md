## Decisions and trade-offs

- **Geohash, quadtree or cells:** fixed grids are simple; adaptive trees handle dense cities.
- **Keep live positions in memory,** and history elsewhere.
- **Update frequency** trades freshness against battery and load.
- **Match greedily or in small batches:** batching gives better assignments and a short wait.
