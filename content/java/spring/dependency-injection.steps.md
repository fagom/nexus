## 1
### Declare: mark what Spring manages

Think of a **film unit**. The director doesn't personally hire the lighting crew, book the camera and arrange catering for each scene. A production manager keeps a list of roles, finds who fills each, and makes sure the right people turn up with the right equipment. The director just says "I need a camera crew" and gets one. **Spring** is that production manager for your Java objects: you declare *what* the application is made of, and Spring creates the objects and hands them to whoever needs them.

The caption: *"`@Component`, `@Service` and `@Bean` methods describe objects."* The picture shows one box: `container (reads config)`.

### The problem Spring solves

Without a framework, objects create their own collaborators:

```java
class OrderService {
    private final OrderRepository repo = new JdbcOrderRepository(new HikariDataSource(...));   // knows how to build everything
    private final PaymentGateway gateway = new RazorpayGateway("live-key");
    void place(Order o) { repo.save(o); gateway.charge(o); }
}
```

Problems:

1. **Hard to test:** `OrderService` can't run without a real database and a payment provider (the earlier testing lesson's welded-in collaborators)
2. **Hard to change:** swapping the gateway means editing every class that builds one
3. **Configuration scattered:** keys and URLs buried in constructors
4. **Lifecycle chaos:** who closes the pool? who shares one instance versus creating many?

**Dependency injection (DI)** reverses the arrangement: a class declares what it *needs* (constructor parameters), and something else supplies it. That something is the **IoC container** (Inversion of Control: the framework, not your code, controls object creation).

```java
class OrderService {
    private final OrderRepository repo;
    private final PaymentGateway gateway;
    OrderService(OrderRepository repo, PaymentGateway gateway) {      // needs are explicit
        this.repo = repo; this.gateway = gateway;
    }
}
```

DI itself is just this pattern; you can do it by hand (`new OrderService(repo, gateway)` in `main`). Spring automates the assembly for applications with hundreds of objects.

### Beans

An object created and managed by the Spring container is a **bean**. The container (`ApplicationContext`) holds all the beans, builds them, wires them together, and manages their lifecycle (creation, initialisation callbacks, destruction on shutdown).

Two ways to tell Spring about beans.

**1. Stereotype annotations: mark the class**, and component scanning finds it:

```java
@Repository class JdbcOrderRepository implements OrderRepository { ... }     // data access
@Service    class OrderService { ... }                                         // business logic
@RestController class OrderController { ... }                                  // web layer
@Component  class PriceCalculator { ... }                                      // anything else
```

`@Service`, `@Repository` and `@Controller` are specialisations of `@Component` (they add meaning and, for repositories, exception translation). **Component scanning** looks under the package of your `@SpringBootApplication` class and registers every annotated class automatically.

**2. `@Bean` methods in a `@Configuration` class**: use when you can't annotate the class (third-party types) or need custom construction:

```java
@Configuration
class AppConfig {
    @Bean
    PaymentGateway paymentGateway(@Value("${razorpay.key}") String key) {
        return new RazorpayGateway(key);
    }
    @Bean
    ObjectMapper objectMapper() {
        return new ObjectMapper().registerModule(new JavaTimeModule());
    }
    @Bean Clock clock() { return Clock.systemUTC(); }                   // makes time injectable (testing lesson)
}
```

The method's return type is the bean's type, its name is the bean's name, and its parameters are themselves injected.

### Spring Boot's auto-configuration

`@SpringBootApplication` = `@Configuration` + `@EnableAutoConfiguration` + `@ComponentScan`. **Auto-configuration** inspects the classpath and your properties and creates sensible beans: if `spring-boot-starter-web` is present you get an embedded Tomcat and `DispatcherServlet`; if a JDBC driver and `spring.datasource.url` exist you get a `DataSource` (HikariCP), `JdbcTemplate` and a `TransactionManager`. Each is `@ConditionalOnMissingBean`: **define your own bean and the default backs off.** `--debug` (or `/actuator/conditions`) prints what was configured and why.

### Scopes and lifecycle

| Scope | Meaning |
|---|---|
| **singleton** (default) | One instance per container, shared by everyone: so it **must be thread-safe** and stateless (no per-request fields) |
| **prototype** | A new instance each time it's requested |
| **request / session** | One per HTTP request / session (web apps) |
| Custom (thread, tenant) | Rare |

Singleton beans with mutable fields are the classic Spring concurrency bug: two requests mutate the same field. Keep beans stateless; keep state in method locals, databases or explicit thread-safe holders.

Lifecycle hooks: `@PostConstruct` (after wiring, before use), `@PreDestroy` (on shutdown: close pools, flush, the container lesson's graceful shutdown), `InitializingBean`/`DisposableBean`, or `@Bean(initMethod=..., destroyMethod=...)`. Singletons are created **eagerly at start-up** by default (a reason errors surface early, step 3); `@Lazy` delays them.

### Choosing between implementations

When two beans satisfy one type (two `PaymentGateway` implementations), Spring needs help:

```java
@Primary @Component class RazorpayGateway implements PaymentGateway { ... }       // the default choice
@Component @Qualifier("backup") class StripeGateway implements PaymentGateway { ... }

OrderService(PaymentGateway gateway, @Qualifier("backup") PaymentGateway fallback) { ... }
OrderService(List<PaymentGateway> allGateways) { ... }                            // inject ALL of them: the strategy pattern
OrderService(Map<String, PaymentGateway> byName) { ... }                          // keyed by bean name
```

```java
@Profile("prod") @Bean PaymentGateway real() {...}
@Profile("test") @Bean PaymentGateway fake() {...}                                // swap per environment (configuration lesson)
@ConditionalOnProperty(name = "feature.new-pricing", havingValue = "true") ...    // switch by property
```

### What the container looks like at start-up

```
1. Scan packages, read @Configuration classes → collect BeanDefinitions (recipes)
2. Create a dependency graph
3. Instantiate beans in dependency order (next step), injecting dependencies
4. Run @PostConstruct / init callbacks; apply BeanPostProcessors (proxies for @Transactional, @Async, security...)
5. Publish ContextRefreshedEvent; web server starts accepting traffic
```

### Reading the diagram

One box: `container (reads config)`. **Nothing has been built yet: the container only reads the declarations (annotations and `@Bean` methods) and prepares to construct, so what you write in code is a description, not a sequence of `new` calls.** Say which annotation you would use to register a third-party `ObjectMapper` you can't annotate.

### What an interviewer will push on

*"What is dependency injection and why use it?"* "A class receives its collaborators from outside instead of creating them, which decouples it from concrete implementations, makes it testable with fakes and lets configuration live in one place. Spring's container automates building and wiring the whole object graph."

*"`@Component` versus `@Bean`?"* "`@Component` marks my own class for component scanning; `@Bean` is a factory method in a `@Configuration` class, used for third-party types or custom construction logic."

> **New words**
> - **Dependency injection (DI):** supplying collaborators from outside.
> - **Inversion of Control (IoC):** the framework controls object creation.
> - **Bean:** an object managed by the Spring container.
> - **`ApplicationContext`:** the container holding all beans.
> - **Component scanning:** automatic discovery of annotated classes.
> - **Auto-configuration:** Boot's classpath-driven default beans.
> - **Singleton scope:** one shared instance per container.
> - **`@Qualifier` / `@Primary`:** choosing among multiple candidates.

### Check yourself

**1. Why must singleton beans be stateless or thread-safe?**
One instance is shared by every request thread, so mutable fields are shared and race.

**2. How do you inject all implementations of an interface?**
Declare a `List<Interface>` (or `Map<String, Interface>`) constructor parameter.

## 2
### Wire: constructor arguments

The caption: *"Spring builds the graph in dependency order."* The picture adds `repository (created first)` and `service (receives it)`: `container → repository → service`.

### Three ways to inject, one good answer

```java
// 1. Constructor injection: recommended
@Service
class OrderService {
    private final OrderRepository repo;
    private final PaymentGateway gateway;
    OrderService(OrderRepository repo, PaymentGateway gateway) {           // @Autowired optional with a single constructor
        this.repo = repo; this.gateway = gateway;
    }
}

// 2. Setter injection
@Autowired void setRepo(OrderRepository repo) { this.repo = repo; }

// 3. Field injection: avoid
@Autowired private OrderRepository repo;
```

Why **constructor injection** wins:

| Reason | Detail |
|---|---|
| **Immutability** | Fields can be `final`; no half-initialised object |
| **Required dependencies are obvious** | You can't construct the object without them; the signature documents them |
| **Testing without Spring** | `new OrderService(fakeRepo, fakeGateway)` in a plain unit test (no reflection, no container) |
| **Fail-fast** | A missing bean fails at start-up (step 3) |
| **Exposes design smells** | A constructor with 9 parameters says the class does too much |
| **Thread safety** | `final` fields are safely published |
| **No hidden coupling to the framework** | The class is plain Java |

Field injection hides dependencies, can't use `final`, and makes unit tests need reflection or a Spring context. Setter injection suits genuinely *optional* dependencies.

Lombok's `@RequiredArgsConstructor` generates the constructor for `final` fields, if your team uses Lombok. Records can be beans' configuration holders but not typically services.

### The dependency graph

```
 OrderController ──needs──▶ OrderService ──needs──▶ OrderRepository ──needs──▶ DataSource
                                      └──needs──▶ PaymentGateway ──needs──▶ RazorpayProperties
```

Spring resolves this as a **directed graph** and instantiates beans so that dependencies are created before their dependents: `DataSource` first, then `OrderRepository`, `RazorpayProperties`, `PaymentGateway`, then `OrderService`, finally `OrderController`. Each is created **once** (singletons) and the same instance injected into every consumer, so `OrderService` and `ReportService` that both need `OrderRepository` share one.

```
creation order:   DataSource → OrderRepository → RazorpayProperties → PaymentGateway → OrderService → OrderController
```

### Circular dependencies

```java
@Service class A { A(B b) {} }
@Service class B { B(A a) {} }          // A needs B needs A
```

With constructor injection, neither can be created first: Spring fails at start-up with `BeanCurrentlyInCreationException` ("The dependencies of some of the beans in the application context form a cycle"). (Spring Boot 2.6+ forbids circular references by default.) Field injection used to hide this by creating a half-built bean first, which let tangled designs survive.

A cycle is a **design smell**: two classes that know each other usually share a missing third concept. Fixes:

1. **Extract** the shared logic into a new class both depend on (A→C←B)
2. Invert one direction with an **event** (`ApplicationEventPublisher`) or an interface callback
3. Move the method that creates the cycle
4. Last resort: `@Lazy` on one parameter (injects a proxy resolved later), which hides the smell rather than fixing it

### How injection finds the candidate

Resolution rules, in order:

1. **By type:** find beans assignable to the parameter type
2. If several: prefer `@Primary`; then match `@Qualifier`; then match the **parameter name** to the bean name
3. If none and the dependency is required → failure; `Optional<T>`, `@Nullable` or `ObjectProvider<T>` make it optional
4. `List<T>` / `Set<T>` / `Map<String,T>` collect all matches

```java
OrderService(OrderRepository repo, Optional<AuditLog> audit, ObjectProvider<Metrics> metrics) { ... }   // audit optional; metrics resolved lazily
```

### Proxies: what Spring does behind your back

Many Spring features (`@Transactional`, `@Async`, `@Cacheable`, `@Secured`, `@Retryable`) work by wrapping your bean in a **proxy** (a generated subclass or JDK dynamic proxy) that adds behaviour before and after the call:

```
caller ──▶ [ proxy: begin transaction ] ──▶ your OrderService.place() ──▶ [ proxy: commit / rollback ] ──▶ caller
```

Consequences you must know (the transactions lesson revisits):

- **Self-invocation bypasses the proxy:** `this.placeInternal()` called from within the same class skips the advice, since the call doesn't go through the proxy
- **`final` classes/methods and `private` methods can't be proxied** (for CGLIB subclass proxies)
- The injected object is the **proxy**, not your class: `getClass()` shows `OrderService$$SpringCGLIB$$0`
- Proxies are created in **post-processing**, which is why a bean must be fully wired first

### Testing with and without the container

| Test kind | Approach |
|---|---|
| **Unit test** of `OrderService` | Plain JUnit: `new OrderService(new InMemoryOrders(), new FakeGateway())`: milliseconds, no Spring |
| **Slice test** (web layer) | `@WebMvcTest(OrderController.class)` loads only controllers, with `@MockBean`/`@MockitoBean` services |
| **Slice test** (data layer) | `@DataJpaTest` + Testcontainers database |
| **Full integration** | `@SpringBootTest` (the whole context: slow, use sparingly) |

Constructor injection is what makes the first row possible at all. Context start-up costs 2–10 seconds; Spring caches a context across test classes with identical configuration, but every `@MockBean`/`@DirtiesContext` variation creates a new one, a common reason test suites get slow.

### Reading the diagram

Three boxes: `container (reads config)`, `repository (created first)` and `service (receives it)`. **The arrows run in construction order: the repository must exist before the service that needs it can be built, which is why a cycle (each needing the other first) is impossible to satisfy.** Say which bean is created first among `OrderController`, `OrderService` and `OrderRepository`.

### What an interviewer will push on

*"Why prefer constructor injection over field injection?"* "It makes dependencies explicit and required, allows `final` fields and immutability, works in plain unit tests without Spring or reflection, surfaces circular dependencies and oversized classes at start-up, and keeps the class independent of the framework."

*"What happens with circular dependencies?"* "With constructor injection the context fails at start-up since neither bean can be created first; I treat the cycle as a design smell and extract shared logic or use events, rather than `@Lazy` workarounds."

> **New words**
> - **Constructor injection:** dependencies passed as constructor parameters.
> - **Field injection:** `@Autowired` on fields (discouraged).
> - **Dependency graph:** beans and what each needs.
> - **Circular dependency:** beans that need each other.
> - **Proxy:** a wrapper adding behaviour such as transactions.
> - **`ObjectProvider`:** a lazy, optional bean lookup handle.
> - **Slice test:** a test loading only part of the application context.
> - **`@MockBean`:** replaces a bean with a mock in a test context.

### Check yourself

**1. In what order does Spring create `OrderController`, `OrderService` and `OrderRepository`?**
Repository, then service, then controller (dependencies before dependents).

**2. Why does calling a `@Transactional` method from within the same class not start a transaction?**
The call bypasses the proxy that applies the transaction behaviour.

## 3
### Fail fast: at start-up

The caption: *"A missing or ambiguous dependency stops the application before traffic."* The picture's last box: `controller (receives service)`.

### Problems appear at deploy time, not at 3 a.m.

Because the container builds the whole graph at start-up, wiring mistakes surface **before** the application takes traffic:

```
***************************
APPLICATION FAILED TO START
***************************

Description:
Parameter 1 of constructor in shop.OrderService required a bean of type 'shop.PaymentGateway' that could not be found.

Action:
Consider defining a bean of type 'shop.PaymentGateway' in your configuration.
```

The deployment fails, the readiness probe never passes, the rolling update **stops** and keeps the old version running: a clean failure with a readable message, rather than a `NullPointerException` in the middle of the first checkout.

Common start-up failures and their meaning:

| Message | Cause | Fix |
|---|---|---|
| `NoSuchBeanDefinitionException` / "required a bean of type X that could not be found" | No bean of that type: missing annotation, class outside scan packages, conditional off | Annotate, move the class under the application package, define a `@Bean`, check `@Profile` |
| `NoUniqueBeanDefinitionException` | Two candidates, no tiebreak | `@Primary`, `@Qualifier`, inject `List<T>`, or remove one |
| `BeanCurrentlyInCreationException` | Circular constructor dependency | Break the cycle |
| `UnsatisfiedDependencyException` | Wrapper around the above, with the chain of beans | Read the *innermost* cause |
| `BeanCreationException ... Error creating bean` | A constructor, `@PostConstruct` or `@Bean` method threw | Read "Caused by" at the bottom (bad config value, cannot connect to DB, etc.) |
| `Port 8080 was already in use` | Another process holds the port | Change `server.port` |
| `Failed to configure a DataSource` | Driver on classpath but no `spring.datasource.url` | Configure, or exclude auto-config |
| `ConversionFailedException` / `BindException` | A property value can't be converted (configuration lesson) | Fix the value |

Read these from the **bottom**: the last "Caused by" is usually the real reason.

### Why failing early is valuable

Compare when different kinds of bugs are found:

```
compile time ─────── type errors
start-up ─────────── missing or ambiguous beans, bad configuration values, unreachable DB (if checked), cycles    ← DI container
first request ────── (what field injection + lazy init + service locators lead to)
production traffic ── the worst place to learn
```

The earlier a mistake surfaces, the cheaper it is. Spring's eager singleton creation and constructor injection push a whole class of problems to start-up. Reinforce it:

- **Don't mark beans `@Lazy`** casually; you defer failure to a user's request
- **Validate configuration at start-up** (next lesson: refuse to start on a bad value)
- **Check critical connections in readiness**, or fail start-up when a *mandatory* dependency is unreachable (`spring.datasource.hikari.initialization-fail-timeout`); balance with the risk of a start-up outage when a dependency is briefly down
- **Run a context smoke test in CI** (`@SpringBootTest` with `contextLoads()`) so wiring errors fail the build, not the deploy

```java
@SpringBootTest
class ApplicationTests {
    @Test void contextLoads() { }          // fails if any bean can't be wired: cheap, valuable
}
```

### Debugging wiring

```
java -jar app.jar --debug                       # auto-configuration report: what matched, what didn't, and why
/actuator/beans                                   # every bean, its type, scope and dependencies
/actuator/conditions                              # conditions evaluation report
/actuator/configprops, /actuator/env              # effective configuration (secure these!)
logging.level.org.springframework.beans=DEBUG     # bean creation trace
```

IDE: IntelliJ's Spring tool window shows bean relations and navigates to the definition.

### Scale and start-up time

Start-up grows with the number of beans, classpath scanning, auto-configurations and proxies: a typical Spring Boot service takes 3–10 seconds; large monoliths 30–60. Ways to cut it:

1. **Narrow component scanning** (`scanBasePackages`), remove unused starters
2. **Lazy initialisation** (`spring.main.lazy-initialization=true`): faster start, later first-request latency, errors move to runtime: use consciously
3. **AOT processing + GraalVM native image** (Spring Boot 3): build-time analysis, ~50 ms start, less memory
4. **CDS/AppCDS** and **CRaC**: class-data and checkpoint tricks
5. **Avoid heavy work in `@PostConstruct`** (loading large caches: do it asynchronously after readiness, or accept it in startup probes)
6. Profile start-up with `spring-boot-startup-actuator` / `ApplicationStartup`

### DI beyond Spring

The pattern is framework-independent: Jakarta CDI (Quarkus), Google **Guice**, **Dagger** (compile-time, Android), Micronaut (compile-time DI, no reflection at run time), and "poor man's DI" (wire by hand in `main`). **Compile-time DI** (Dagger, Micronaut, Quarkus build steps, Spring AOT) shifts failure to the build and avoids reflection and proxies at run time, trading flexibility for faster start-up and smaller memory.

### Design guidelines

1. **Depend on interfaces you own** at boundaries (ports and adapters); concrete types inside a module are fine
2. **Keep constructors dumb:** assign fields, no I/O, no threads (the container may create beans at an inconvenient time, and tests construct them often)
3. **Stateless singleton services**; state lives in databases, caches or explicit scoped beans
4. **Don't use the container as a service locator** (`context.getBean("x")` deep in business code): it hides dependencies again
5. **One responsibility per bean;** a constructor with more than ~5 parameters suggests splitting
6. **Package by feature**, with package-private beans, so only the intended facade is public
7. **Avoid static singletons and static helper access to beans** (untestable)
8. **Prefer configuration properties over scattered `@Value`** (next lesson)

### The whole answer, in one minute

> "Dependency injection means a class declares what it needs and something else supplies it; Spring's container automates that for the whole application. I declare beans with `@Component`, `@Service` and `@Repository` on my own classes, found by component scanning, or with `@Bean` methods for third-party or specially built objects, and Boot's auto-configuration adds sensible defaults that back off when I define my own. I use constructor injection: dependencies are explicit and required, fields are `final`, plain unit tests need no Spring, and the container builds the graph in dependency order, creating singletons once, so beans must be stateless and thread-safe. Because everything is created at start-up, missing, ambiguous or circular dependencies and bad configuration stop the deployment before any traffic, which a `contextLoads` test in CI catches earlier still. I remember that features like `@Transactional` work through proxies, so self-invocation and final or private methods don't get them."

### Reading the diagram

Four boxes: `container (reads config)`, `repository (created first)`, `service (receives it)` and `controller (receives service)`. **The chain ends at the controller: each layer is built only after the one beneath it, and a failure at any box stops the whole application from starting, which is the safe outcome.** Say what the failure message tells you if the service box can't find its repository.

### What an interviewer will push on

*"When do wiring errors show up?"* "At start-up, since the container eagerly creates singletons and resolves constructor dependencies. A missing, ambiguous or circular bean fails the application before it serves traffic, so a rolling deploy halts safely; a `contextLoads` test catches the same errors in CI."

*"How does Spring's `@Transactional` work and what's the catch?"* "The container wraps the bean in a proxy that begins and commits or rolls back around the method. Calls from within the same class bypass the proxy, and the method must be public and non-final on a proxied bean, or no transaction is applied."

> **New words**
> - **Fail-fast:** surfacing errors as early as possible.
> - **Eager initialisation:** creating singletons at start-up.
> - **`NoSuchBeanDefinitionException`:** a required bean wasn't found.
> - **Actuator:** Boot's endpoints for inspecting a running app.
> - **AOT (ahead-of-time) processing:** build-time wiring analysis.
> - **Service locator:** fetching beans from the container manually (anti-pattern).
> - **Compile-time DI:** wiring generated during the build.
> - **Smoke test:** a minimal test that the app starts.

### Check yourself

**1. Why is a failed start-up a good outcome in a rolling deploy?**
The new pods never become ready, so the old version keeps serving and no users see the broken one.

**2. Which test catches wiring errors cheaply in CI?**
A `@SpringBootTest` `contextLoads()` test.
