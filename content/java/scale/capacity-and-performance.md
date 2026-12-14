## The arithmetic

**Little's law:** L = λ × W. It gives the threads, connections or memory needed for requests in flight.

Measure one instance's sustainable rate at your latency objective. Instances = peak ÷ (rate × target utilisation), then add enough to lose a zone or a deployment batch.

## Connections

Each instance has its own pool, and the database sees the sum. HikariCP's guidance, borrowing the PostgreSQL formula, starts at about `cores × 2 + effective spindles` for the database server, far smaller than many expect, and says to test around it. It also gives the minimum pool that cannot deadlock when one thread needs several connections: `threads × (connections per thread − 1) + 1`.

## Decisions and trade-offs

Headroom costs money; too little turns a minor failure into an outage. Autoscaling helps with daily curves and not with a spike faster than start-up time.

## How it fails

Scaling the service until the database collapses. Load tests with a warm cache and uniform keys. Utilisation near 100%, where queueing delay climbs steeply.

## In production

Re-test capacity after significant changes. Record the assumptions next to the number, and alert when real traffic approaches the tested limit.
