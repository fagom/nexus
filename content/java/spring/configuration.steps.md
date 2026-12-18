## 1
### Sources: layered

Imagine a **hotel chain's standard room setup**: every hotel has the same default (white linen, a kettle, Wi-Fi), but the Goa property overrides it with beach towels, and a particular guest overrides it again with "extra pillow, no minibar". The final room is the default plus overrides, applied from general to specific. **Configuration** works the same way: the jar ships sensible defaults, and each environment overrides only what differs, without rebuilding anything.

The caption: *"Defaults in the jar, overrides from outside."* The picture shows one box: `application.yaml (defaults)`.

### Why configuration lives outside the code

The same artifact (the same jar or image) should run in your laptop, CI, staging and production. What differs between them: database URL, credentials, API endpoints, feature flags, pool sizes, log levels, timeouts. If these are constants in code, you'd rebuild for each environment (so what you tested isn't what you ship), and secrets would sit in Git. The **Twelve-Factor App** rule: *store config in the environment, and build once, deploy many.*

### `application.yaml`

Spring Boot reads `application.properties` or `application.yaml` from the classpath (`src/main/resources`):

```yaml
server:
  port: 8080
spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/shop
    username: shop
    hikari:
      maximum-pool-size: 20
shop:
  payments:
    base-url: https://sandbox.example-pay.com
    timeout: 2s
    retries: 3
```

Defaults here should be **safe and local**: they let a developer run the app without extra setup, and must never contain production secrets.

### The layers (highest priority wins)

Boot merges many property sources. A simplified order from **highest** to **lowest** priority:

| Priority | Source |
|---|---|
| 1 (highest) | Command-line arguments: `--server.port=9090` |
| 2 | `SPRING_APPLICATION_JSON` environment variable |
| 3 | **Operating-system environment variables**: `SHOP_PAYMENTS_TIMEOUT=5s`, `SPRING_DATASOURCE_PASSWORD=...` |
| 4 | JVM system properties: `-Dshop.payments.retries=5` |
| 5 | External config files: `./config/application.yaml`, `./application.yaml`, or `spring.config.import` (config server, mounted ConfigMap or secrets directory) |
| 6 | Profile-specific files inside the jar: `application-prod.yaml` |
| 7 (lowest) | `application.yaml` inside the jar |

Plus `@PropertySource`, default properties and test overrides (`@TestPropertySource`, `@DynamicPropertySource`).

**Relaxed binding:** an environment variable `SHOP_PAYMENTS_BASE_URL` maps to `shop.payments.base-url` (uppercase, underscores for dots and dashes), so containers can override anything with env vars, which is how Kubernetes ConfigMaps and Secrets are typically wired:

```yaml
env:
  - name: SPRING_DATASOURCE_URL
    value: jdbc:postgresql://prod-db.internal:5432/shop
  - name: SPRING_DATASOURCE_PASSWORD
    valueFrom: { secretKeyRef: { name: shop-db, key: password } }       # a Secret, not a ConfigMap
```

### Profiles: named bundles of settings

A **profile** is a label for an environment or mode; the active ones are set by `spring.profiles.active=prod` (or `SPRING_PROFILES_ACTIVE`):

```
application.yaml            # always loaded
application-dev.yaml        # when the "dev" profile is active
application-prod.yaml       # when "prod" is active: overrides what differs
```

```yaml
# application-prod.yaml
logging.level.root: WARN
shop.payments.base-url: https://api.example-pay.com
spring.datasource.hikari.maximum-pool-size: 50
```

Profiles also switch **beans** (`@Profile("dev")` on a fake email sender) and can be combined (`prod,eu`). Guidelines:

- Keep the number small (dev, test, prod, maybe staging). Profile explosion (`prod-eu-large-blue`) means you're encoding deployment topology in the jar; use environment variables or an external config for those dimensions
- **Don't branch code on profile names** (`if (profile.equals("prod"))`); put the difference in configuration or a bean
- Never rely on a profile to make something *safe*: a default that is dangerous (e.g. `ddl-auto: create-drop`, debug endpoints open) will be dangerous the day someone forgets the profile

### Secrets are not configuration

Passwords, API keys, signing keys and tokens need extra care:

| Don't | Do |
|---|---|
| Commit them to Git (even "private" repos: history is forever) | Inject at run time from a **secret manager** (AWS Secrets Manager, Vault, Kubernetes Secrets, GCP Secret Manager) |
| Put them in `application.yaml` or baked into the image | Environment variables from a Secret, or files mounted at `/run/secrets` (`spring.config.import=configtree:/run/secrets/`) |
| Log them | Mask in logs; `management.endpoint.env.show-values=never` for Actuator |
| Share one key across environments | Separate per environment, rotated regularly |
| Print config at start-up carelessly | Print only non-secret settings |

Remember Actuator's `/env` and `/configprops` can expose values: secure or disable them.

### Dynamic and central configuration

For fleets of services: **Spring Cloud Config**, Consul, etcd, AWS AppConfig, Kubernetes ConfigMaps, or feature-flag platforms (LaunchDarkly, Unleash). Trade-offs: central control, audit and runtime changes versus another dependency and the risk of a bad value reaching every instance at once. A rule worth following: **a configuration change is a deployment**: review it, roll it out gradually, and be able to roll it back.

`@RefreshScope` (Spring Cloud) rebuilds beans on a refresh event; plain Boot reads configuration once at start-up, which is simpler and safer: prefer restart-to-change unless you truly need live changes (feature flags excepted).

### Reading the diagram

One box: `application.yaml (defaults)`. **This is the bottom layer: ordinary, safe defaults that travel inside the jar; everything above it in the picture (environment variables, command line) can overwrite any key without touching the jar.** Say which source wins when `application.yaml` says `port: 8080` and the environment has `SERVER_PORT=9090`.

### What an interviewer will push on

*"How does Spring Boot resolve configuration?"* "It merges property sources in priority order: command-line arguments, environment variables, system properties, external config files, profile-specific files and finally defaults in the jar, with relaxed binding so env vars like `SPRING_DATASOURCE_URL` map to dotted keys. That lets one image run everywhere with environment-specific overrides."

*"Where do secrets go?"* "Never in Git or the image. They're injected at run time from a secret manager or Kubernetes Secret as environment variables or mounted files, masked in logs and Actuator, and rotated per environment."

> **New words**
> - **Property source:** one origin of configuration values.
> - **Profile:** a named set of environment-specific settings or beans.
> - **Relaxed binding:** flexible key naming across formats.
> - **Twelve-Factor App:** principles including config in the environment.
> - **ConfigMap / Secret:** Kubernetes objects for config and sensitive values.
> - **Secret manager:** a service storing and rotating secrets.
> - **Feature flag:** a setting that toggles behaviour at run time.
> - **`@RefreshScope`:** rebuilds a bean when configuration changes.

### Check yourself

**1. Which wins: a value in `application.yaml` or the same key from an environment variable?**
The environment variable (higher priority).

**2. Why shouldn't code branch on `profile.equals("prod")`?**
Differences belong in configuration or beans; branching on environment names creates untested, hidden code paths.

## 2
### Bind: a typed object

The caption: *"Prefixes map to record components."* The picture adds `environment (overrides)` and `record (typed)`: `application.yaml → environment → record`.

### The stringly-typed trap

The quick way to read configuration:

```java
@Value("${shop.payments.timeout}") String timeout;                // a String: you parse it later
@Value("${shop.payments.retries:3}") int retries;                  // a default, scattered across the codebase
@Value("${shop.payments.base-url}") String baseUrl;
```

`@Value` works, but across a codebase it scatters keys through many classes, makes typos silent until runtime (`shop.paymnets.timeout`), has no structure, and can't be validated as a whole. You end up with the same string key typed in five places.

### `@ConfigurationProperties`: one typed object

Group related settings under a **prefix** and bind them to a class (a record is ideal: immutable and concise):

```java
@ConfigurationProperties(prefix = "shop.payments")
public record PaymentProperties(
        URI baseUrl,
        @DefaultValue("2s") Duration timeout,
        @DefaultValue("3") int retries,
        @DefaultValue("true") boolean enabled,
        List<String> allowedCurrencies) {}
```

```yaml
shop:
  payments:
    base-url: https://api.example-pay.com
    timeout: 1500ms
    retries: 2
    allowed-currencies: [INR, USD]
```

Enable with `@EnableConfigurationProperties(PaymentProperties.class)` or `@ConfigurationPropertiesScan` on the application class. Then inject it like any bean:

```java
@Component
class RazorpayGateway implements PaymentGateway {
    private final PaymentProperties props;
    RazorpayGateway(PaymentProperties props) { this.props = props; }
    // use props.timeout(), props.baseUrl() ...
}
```

Boot converts for you: `1500ms` or `2s` or `PT2S` → `java.time.Duration`; `10MB` → `DataSize`; `https://...` → `URI`; comma lists and YAML arrays → `List`; `true/false` → `boolean`; enums by name (case-insensitive). The consumer works with **types**, not strings: `props.timeout().toMillis()`.

Benefits:

| Benefit | Detail |
|---|---|
| **Discoverable** | All payment settings in one class |
| **Typed and converted** | Durations, sizes, URIs, enums, nested objects |
| **Relaxed binding** | `base-url`, `baseUrl`, `BASE_URL` all work |
| **Immutable** | Record components can't change after start-up |
| **IDE support** | With `spring-boot-configuration-processor`, YAML autocompletes and documents the keys |
| **Easy to test** | `new PaymentProperties(URI.create("..."), Duration.ofMillis(100), 1, true, List.of("INR"))` in a plain unit test |
| **Single source of defaults** | `@DefaultValue` in one place |

### Nested and structured settings

```java
@ConfigurationProperties("shop")
public record ShopProperties(Payments payments, Map<String, Tenant> tenants, Cache cache) {
    public record Payments(URI baseUrl, Duration timeout) {}
    public record Tenant(String displayName, @DefaultValue("INR") Currency currency) {}
    public record Cache(@DefaultValue("1000") int maxEntries, @DefaultValue("10m") Duration ttl) {}
}
```

```yaml
shop:
  payments: { base-url: https://api.example-pay.com, timeout: 2s }
  tenants:
    acme:   { display-name: Acme Traders }
    globex: { display-name: Globex, currency: USD }
  cache: { ttl: 30m }
```

Maps of named blocks suit multi-tenant or multi-client settings.

### How overrides reach the record

Layering (step 1) and binding (step 2) combine: the YAML says `timeout: 2s`; the Kubernetes pod sets `SHOP_PAYMENTS_TIMEOUT=500ms`; the environment layer wins, and binding converts `500ms` to a `Duration`. Result: the record holds `500 ms`. The record neither knows nor cares where each value came from.

Binding rules to remember:

- **Missing required value** with no default → the component is `null`/`0`/`false`: so validate (step 3) rather than hoping
- **Unknown keys are ignored by default** (`ignoreUnknownFields = true`): a typo in YAML is silent. Setting `ignoreUnknownFields = false` makes typos fail start-up
- **Constructor binding** for records is automatic (Boot 3); for classes use `@ConstructorBinding` or setters
- **Lists** in environment variables use indexes: `SHOP_PAYMENTS_ALLOWED_CURRENCIES_0=INR`, or comma-separated for simple lists

### Conditional configuration

Use properties to switch things on and off:

```java
@Bean
@ConditionalOnProperty(prefix = "shop.payments", name = "enabled", havingValue = "true", matchIfMissing = true)
PaymentGateway paymentGateway(PaymentProperties props) { return new RazorpayGateway(props); }
```

Combine with `@ConditionalOnMissingBean` in your own auto-configurations or shared libraries so users can override.

### Configuration for libraries and shared starters

When writing an internal starter used by many teams: expose a `@ConfigurationProperties` class with a clear prefix (`acme.audit.*`), sensible defaults, and `additional-spring-configuration-metadata.json` for documentation; register beans conditionally so teams can replace them.

### Testing configuration binding

```java
@Test void bindsDurations() {
    new ApplicationContextRunner()
        .withUserConfiguration(PropsConfig.class)
        .withPropertyValues("shop.payments.base-url=https://x.test", "shop.payments.timeout=750ms")
        .run(ctx -> assertThat(ctx.getBean(PaymentProperties.class).timeout()).hasMillis(750));
}
```

`ApplicationContextRunner` starts a tiny context in milliseconds. Also test that **missing required settings fail** (next step).

### Reading the diagram

Three boxes: `application.yaml (defaults)`, `environment (overrides)` and `record (typed)`. **The merged result of the first two flows into the record, which is where raw text becomes types like `Duration` and `URI`; the rest of the code only ever sees the record.** Say what `PaymentProperties.timeout()` returns when YAML says `2s` and the environment says `500ms`.

### What an interviewer will push on

*"`@Value` or `@ConfigurationProperties`?"* "`@ConfigurationProperties` for anything beyond a single value: it groups settings under a prefix into an immutable, typed object with conversions, defaults, relaxed binding, validation and IDE support, instead of scattering string keys through the code."

*"How do you override a setting per environment?"* "Defaults live in `application.yaml` in the jar; the environment overrides specific keys through env vars such as `SHOP_PAYMENTS_TIMEOUT`, command-line args or mounted files, and the binder converts them into the typed properties object."

> **New words**
> - **`@ConfigurationProperties`:** binds a prefix to a typed object.
> - **`@Value`:** injects a single property into a field or parameter.
> - **Binder:** converts raw property text to Java types.
> - **`Duration` / `DataSize`:** Spring-friendly time and size types.
> - **`@DefaultValue`:** default for a record component.
> - **Configuration processor:** generates IDE metadata for properties.
> - **`ApplicationContextRunner`:** a light context for tests.
> - **Relaxed binding:** `base-url`, `baseUrl` and `BASE_URL` are equivalent.

### Check yourself

**1. Why is a `Duration` component better than a `String timeout`?**
The binder validates and converts values like `2s` or `500ms`, so consumers use a type, not parsing code.

**2. What happens when a YAML key is misspelled and unknown keys are ignored?**
The setting silently isn't applied; use `ignoreUnknownFields = false` or validation to catch it.

## 3
### Check: refuse to start

The caption: *"A bad value should fail the deploy, not the first request."* The picture's last box: `beans (use it)`.

### Why validate configuration

A misconfigured service that starts happily is worse than one that refuses to start:

```
retries: -1            → a retry loop that never runs (or runs forever)
timeout: 0s            → every call "times out" instantly, or never times out
base-url: (missing)    → NullPointerException on the first payment, at the busiest moment
pool-size: 5000        → exhausts the database's connection limit
currency: inr          → fine in dev, "unknown currency" in production
```

If the application starts anyway, the readiness probe passes, traffic arrives, and the first affected request fails, maybe hours later (rarely used paths). If it **refuses to start**, the rolling deployment stops with the old version still serving, the failure message names the key, and the person deploying sees it within a minute.

### Bean Validation on properties

Add `@Validated` and constraint annotations (the same `jakarta.validation` annotations used on API input):

```java
@Validated
@ConfigurationProperties(prefix = "shop.payments")
public record PaymentProperties(
        @NotNull URI baseUrl,
        @NotNull @DurationMin(millis = 50) @DurationMax(seconds = 30) Duration timeout,
        @Min(0) @Max(10) int retries,
        @NotEmpty List<@Pattern(regexp = "[A-Z]{3}") String> allowedCurrencies) {}
```

On start-up, a violation aborts the application with a clear report:

```
***************************
APPLICATION FAILED TO START
***************************

Binding to target PaymentProperties failed:

    Property: shop.payments.retries
    Value: "-1"
    Origin: class path resource [application-prod.yaml] - 14:14
    Reason: must be greater than or equal to 0

Action:
Update your application's configuration
```

Note the **Origin**: it says which file and line supplied the bad value: very helpful when five layers could have set it.

(Add `spring-boot-starter-validation` for the Hibernate Validator implementation. `@DurationMin`/`@DurationMax` are Spring Boot's own constraints for `Duration`.)

### Programmatic and cross-field checks

For rules that span fields, implement `Validator`, or validate in the record's compact constructor:

```java
public record RetryProperties(int maxAttempts, Duration initialDelay, Duration maxDelay) {
    public RetryProperties {
        if (maxAttempts < 1) throw new IllegalArgumentException("maxAttempts must be at least 1");
        if (maxDelay.compareTo(initialDelay) < 0) throw new IllegalArgumentException("maxDelay must be >= initialDelay");
    }
}
```

Some checks are better phrased as **sanity limits** than strict rules: refuse to start if `pool-size` exceeds the database's `max_connections` divided by the number of instances; refuse a production start with a `localhost` URL; refuse if TLS verification is disabled in `prod`.

### Fail fast on required environment

```yaml
spring:
  datasource:
    url: ${DB_URL}                        # no default: start-up fails if DB_URL is missing:
    password: ${DB_PASSWORD}              # "Could not resolve placeholder 'DB_PASSWORD' in value ${DB_PASSWORD}"
```

A placeholder without a default (`${KEY}`) is a **required** setting; with a default (`${KEY:fallback}`) it silently falls back. Use defaults only for genuinely optional values, and *never* give production-sensitive settings a lenient default (a missing `DB_URL` that silently falls back to localhost is a classic).

### Checking connectivity at start-up

Two views:

- **Fail start-up** when a *mandatory* dependency is unreachable (database for a data service): clearer, avoids half-working instances; but risks a start-up failure cascade if the dependency is briefly unavailable (retry with back-off and a start-up probe allowance)
- **Start, but report not-ready**: the readiness probe fails until the dependency is reachable; traffic is withheld, the pod stays up and keeps trying (usually the better approach in Kubernetes for shared dependencies)

Spring Boot's health indicators (`db`, `redis`, `kafka`) feed readiness groups: `management.endpoint.health.group.readiness.include=readinessState,db`.

### Print the effective configuration (safely)

At start-up, log a **redacted summary** (profiles active, key endpoints, pool sizes, feature flags): invaluable during incidents ("what config was this instance running?"). Mask secrets; `/actuator/configprops` and `/actuator/env` give the same on demand: secure them behind authentication or disable them in production (`management.endpoints.web.exposure.include=health,info,prometheus`).

### Configuration drift and change safety

| Risk | Practice |
|---|---|
| Config differs between environments unexpectedly | Keep all config in Git (non-secret), promote the same files through environments, diff them |
| A typo reaches production | Validation at start-up + a CI check that loads each profile's configuration (`@SpringBootTest(properties=...)` per environment) |
| One bad value rolls out to all instances | Gradual rollout (canary), auto-rollback on failing health |
| "Who changed this and when?" | Config in version control or a store with an audit log |
| Hot-reloading config that can't be undone | Prefer restart-based changes; reload only flags designed for it |
| Overriding by accident | Naming conventions; document which keys are meant to be overridden |

A good CI step: start the application context with the **production profile's non-secret config and dummy secrets** in a test, to prove every required property is present and valid.

### Documenting settings

Treat configuration as an interface: list each key with type, default, allowed range and effect (generated from `@ConfigurationProperties` Javadoc by the configuration processor). Operators and on-call engineers read this at 3 a.m.

### The whole answer, in one minute

> "I build once and configure per environment: safe defaults live in `application.yaml` inside the jar, and the environment overrides keys through command-line arguments, environment variables, mounted files or profile files, with secrets coming from a secret manager rather than Git or the image. I bind related settings with `@ConfigurationProperties` into immutable records, so values arrive typed (`Duration`, `URI`, enums) with defaults and relaxed binding instead of scattered `@Value` strings. I annotate those records with `@Validated` and constraints, and use placeholders without defaults for required values, so a missing or out-of-range setting stops the application before it takes traffic, with a message naming the key and its source file. Config changes are reviewed and rolled out like code, with a CI test loading each profile, and readiness probes cover unreachable dependencies."

### Reading the diagram

Four boxes: `application.yaml (defaults)`, `environment (overrides)`, `record (typed)` and `beans (use it)`. **The check sits on the arrow into the beans box: only a valid, typed record is allowed through, so the beans never see a bad value.** Say what the person deploying sees when `retries` is `-1` and validation is enabled.

### What an interviewer will push on

*"How do you make sure bad configuration doesn't reach production traffic?"* "Bind to typed `@ConfigurationProperties` records annotated with `@Validated` constraints, use required placeholders without defaults, and test each profile in CI. The application then refuses to start with a message naming the key and origin, so the rolling deployment halts while the old version keeps serving."

*"Should the service fail to start when the database is down?"* "It depends. For a hard dependency I'd rather start and report not-ready through the readiness probe, retrying, so a brief outage doesn't cause a restart storm; but invalid configuration should always fail start-up."

> **New words**
> - **`@Validated`:** triggers Bean Validation on a bean or properties class.
> - **Constraint annotation:** `@NotNull`, `@Min`, `@Pattern` and so on.
> - **Placeholder:** `${KEY}` or `${KEY:default}` in configuration.
> - **Origin:** the file and line that supplied a value.
> - **Sanity limit:** a bound protecting against dangerous values.
> - **Configuration drift:** environments diverging unintentionally.
> - **Readiness group:** the set of health checks used for readiness.
> - **Redacted:** with secrets masked.

### Check yourself

**1. What is the difference between `${KEY}` and `${KEY:fallback}`?**
The first is required and fails start-up when absent; the second silently falls back.

**2. Why is failing at start-up better than failing on the first request?**
The deploy halts with a clear message while the old version keeps serving, instead of users hitting the error.
