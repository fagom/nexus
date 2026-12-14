## Decisions and trade-offs

- **Headroom** is insurance with a monthly price.
- **Committed discounts** save money and lock you in; **spot** capacity is cheap and can vanish.
- **Engineering time against infrastructure:** optimising pays when the saving exceeds the salary spent on it.

## How it fails

Forecasts from average traffic miss the launch or holiday peak. A provider quota stops scaling at the worst moment. Autoscaling hides a performance regression until the bill arrives. Cost cutting removes the redundancy that was keeping the service up. Unused resources and logs accumulate unnoticed.

## In production

Load test to find the real limit per unit and revisit it after large changes. Tag resources by team and feature, watch cost per request and alert on jumps. Request quota increases ahead of need. Keep a list of what to turn off under pressure, and review storage retention, often the quietest source of growth.
