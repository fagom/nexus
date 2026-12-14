## Inversion of control

Instead of `new PaymentClient()` inside a service, the service takes it as a constructor argument. The `ApplicationContext` creates beans and passes them in. `@SpringBootApplication` scans its package and applies auto-configuration based on what is on the classpath.

With one constructor no `@Autowired` is needed.

## Scopes and lifecycle

The default scope is singleton: one instance per context. `@PostConstruct` and `@PreDestroy` hook start and stop. Prototype and request scopes exist and are used rarely.

## Decisions and trade-offs

- **Spring or plain constructors?** Wiring by hand is clear for small programs. A container pays off with many components, configuration and cross-cutting features such as transactions.
- **Scanning or explicit `@Bean` methods?** Scanning is concise; explicit configuration shows where things come from.
- **Start-up time and memory** are the price of reflection and proxies.

## How it fails

- A circular dependency between constructors stops start-up; it usually signals that responsibilities are tangled.
- A field in a singleton that holds per-request data leaks between users.
- Auto-configuration activates because a jar appeared on the classpath, as when adding security suddenly protects every endpoint.

## In production

Fail at start-up, not on the first request: validate configuration and required beans early. Read the auto-configuration report (`--debug`) when behaviour surprises you, and keep the dependency list short.
