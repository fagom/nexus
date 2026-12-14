## Going deeper

Spring builds bean definitions first, then instantiates them, applying post-processors that wrap beans in proxies for transactions, security, caching and async. That is why behaviour added by annotation works only on calls through the proxy, and not on `private` or self-invoked methods. Interfaces get JDK proxies or generated subclasses, which is why `final` classes and methods can block them. Conditions such as `@ConditionalOnMissingBean` let your own bean replace an auto-configured one.

## Harder questions, answered

**Why is field injection discouraged?** Dependencies are hidden, the class cannot be constructed simply in a test and fields cannot be final.

**How do you break a cycle?** Extract the shared responsibility into a third component. `@Lazy` hides the design problem.

## A worked example

```java
public interface PaymentGateway { Receipt charge(String key, long cents); }

@Component
class HttpGateway implements PaymentGateway { ... }

@Service
class CheckoutService {
    private final PaymentGateway gateway;
    CheckoutService(PaymentGateway gateway) { this.gateway = gateway; }
}

@Configuration
class Clocks {
    @Bean Clock clock() { return Clock.systemUTC(); }
}
```

With a single constructor, `@Autowired` is unnecessary. In a unit test you write `new CheckoutService(fake)` directly. The `Clock` bean exists so time can be replaced in tests.

## Common mistakes

- Field injection, which hides dependencies and needs reflection to test.
- Mutable fields in a singleton, shared by every request.
- Fetching beans from the application context by hand.
- Injecting a request-scoped or prototype bean into a singleton and expecting a new one each time. Use a provider.
- Slow work in constructors, delaying start-up.

## What interviewers probe

Say what inversion of control means: the class declares what it needs and something else builds it. Know the scopes, singleton by default, and the lifecycle: construct, inject, post-construct, use, destroy. Expect a question on proxies, since features such as `@Transactional` and `@Async` wrap the bean, which is why a call from inside the same class skips them. You may be asked how auto-configuration works: Spring Boot registers beans conditionally, based on what is on the classpath and what you have not already defined.

## Check yourself

**Do you need a framework for dependency injection?** No. Passing arguments to constructors is dependency injection. The container saves wiring in large applications.

**How do you choose between two implementations per environment?** A condition on a property, or `@Profile`, keeping the choice in configuration and out of business code.

## Practice

Start a context with two implementations of one interface and read the error. Resolve it with `@Primary`, then with `@Qualifier`, then by injecting a `List` of all of them, which is a neat way to build a chain of validators without naming each one.

Write one test with plain constructors and fakes, and one that starts the context with `@SpringBootTest` and replaces a bean. Compare how long each takes. The difference, milliseconds against seconds, is why most tests should not start the framework, and keeping constructors simple is what makes that possible.

Then draw the dependency graph of one service and look for a class that everything points to. It is usually the one that will be painful to change.

## In one minute

A class states what it needs in its constructor, and the container supplies it. Beans are shared by default, so they hold no request state. Wiring mistakes stop the application at start, proxies add transactions and other behaviour around beans, and plain constructors keep unit tests free of the framework.

Keep constructors free of work.

Start simple.
Keep it plain.
