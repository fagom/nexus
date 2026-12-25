## Decisions and trade-offs

- **One large accelerator or several:** splitting a model adds communication.
- **On-demand, reserved or spot:** price against certainty.
- **Smaller or quantised model** instead of more hardware.

## How it fails

Sizing from weights alone and forgetting the cache and runtime, then running out of memory under load. Paying for accelerators idle overnight. Assuming capacity can be obtained when needed.

## In production

Size as weights + cache per request × concurrent requests + overhead, then verify by load test. Track utilisation and cost per thousand tokens. Autoscale with long lead time, keep a floor, and set budgets with alerts.
