## What they describe

Google's SRE book describes **adaptive throttling**: each client keeps, over the last two minutes, how many requests it attempted and how many the backend accepted. When requests exceed a multiple K of accepts (they generally prefer 2), the client rejects some locally, with probability

`max(0, (requests − K × accepts) / (requests + 1))`

It also tags requests with one of four **criticality** levels, so that under pressure the least critical are shed first.

Amazon's article stresses **goodput** and warns that deep call graphs with retries at each layer amplify load.

## Decisions and trade-offs

A lower K throttles sooner and protects the backend, at the price of rejecting requests that might have succeeded. Criticality needs agreement across teams and discipline, or everything becomes critical.

## How it fails

Without client-side limits, a recovering service is flattened by the backlog of retries. Autoscaling alone is too slow for a sudden spike.

## In production

Start with timeouts, bounded queues and one layer of retries. Add criticality to requests early; it is hard to retrofit.
