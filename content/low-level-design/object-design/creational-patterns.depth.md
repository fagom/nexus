## Decisions and trade-offs

- **Constructor, factory or builder:** plain constructors until construction has choices or many optional parts.
- **Injection container or manual wiring.**
- **Singleton** gives one instance and hidden global state; prefer creating one and passing it.

## How it fails

Tests that interfere through a shared singleton, lazy initialisation that races, a factory that grows a long conditional, and builders that allow an incomplete object.

## In production

Wire dependencies at one place at start-up so configuration problems surface immediately. Manage the lifetime of expensive resources such as pools explicitly and close them on shutdown.
