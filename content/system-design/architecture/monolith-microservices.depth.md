## Decisions and trade-offs

- **Modular monolith first:** clear modules with one deploy give most of the benefit while the domain is still being learned.
- **Split for a reason:** independent release by separate teams, very different scaling or isolation needs.
- **Data ownership:** a service that shares tables with another is not independent.

## How it fails

The distributed monolith: services that must deploy together and call each other synchronously in long chains, with all the costs of both styles. Availability multiplies down the chain. A change needs coordinated work in five repositories. Debugging requires traces that nobody added.

## In production

Before splitting, have automated deployment, tracing, central logs and on-call ownership per service. Contract-test the boundaries. Give each service timeouts, fallbacks and its own data. Count the running cost: every service needs pipelines, dashboards, dependency updates and someone who answers for it.
