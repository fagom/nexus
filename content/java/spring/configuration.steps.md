## 1
`application.yml` inside the jar holds safe defaults, such as a pool size of 10. An environment variable `SPRING_DATASOURCE_URL` or a mounted file overrides it per environment. The same artefact then runs in test and production. Profiles such as `prod` switch groups of settings. Secrets come from the environment or a vault, never from the jar.

## 2
`@ConfigurationProperties("payment") record PaymentProps(String url, Duration timeout, int retries) {}` binds `payment.url`, `payment.timeout=2s` and the rest. Code receives a typed object instead of scattered `@Value` strings, the IDE completes the names, and `2s` becomes a `Duration` with no parsing of your own.

## 3
Add `@Validated` with `@NotBlank String url` and `@Min(0) int retries`. A missing URL stops start-up with a message naming the property, the new instance never becomes ready and the old ones keep serving. Without it, the typo surfaces as a `NullPointerException` in front of the first customer.
