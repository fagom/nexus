## Decisions and trade-offs

- **Adapter** isolates a third-party interface at the price of a layer.
- **Decorators** compose behaviour and make order significant.
- **Facade** simplifies and can become a dumping ground.

## How it fails

Stacks of wrappers that are hard to debug, a proxy that hides that a call is remote and slow, and a caching decorator placed outside an authorisation check, serving data to the wrong user.

## In production

Put retries, metrics, caching and permissions in a deliberate order and test it. Wrap external libraries you might replace. Make remoteness visible in names, timeouts and error types.
