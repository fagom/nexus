## Decisions and trade-offs

- **Client-side or server-side:** clients balancing directly save a hop and need a library in every language; a load balancer or mesh centralises it.
- **What the gateway does:** authentication, limits and routing belong there; business logic does not.
- **Registry consistency:** a slightly stale list that stays available usually beats an exact one that does not.

## How it fails

The registry fails and nobody can find anything, although all services are healthy. A crashed instance stays registered and receives traffic until its lease expires. A network blip deregisters the whole fleet at once. The gateway accumulates rules until a change to it is the riskiest deploy in the company.

## In production

Have clients cache the last known list and keep using it if the registry is unreachable. Retry on another instance for safe requests. Protect the registry from mass deregistration. Run the gateway redundantly, deploy its configuration in stages and watch it closely, since everything passes through it.
