## Sources and precedence

Spring Boot reads `application.yaml`, profile files such as `application-prod.yaml`, environment variables (`PAYMENTS_TIMEOUT` maps to `payments.timeout`) and command-line arguments, later ones winning.

`@ConfigurationProperties("payments") record PaymentSettings(Duration timeout, int retries)` binds and converts values like `2s`. `@DefaultValue` supplies defaults and `@Validated` with constraints rejects bad ones.

## Profiles

`@Profile("prod")` and `spring.profiles.active` select beans and files. Keep profile differences small: every one is something you did not test elsewhere.

## Decisions and trade-offs

- **Configuration or code?** Make something configurable when operators must change it without a release. Each option is another state to test.
- **Static or dynamic?** Feature flags change at run time and need their own safety: defaults, audit and a way back.

## How it fails

- A missing value silently becomes zero: a timeout of 0 often means wait for ever.
- A secret printed by a debug endpoint or in logs.
- Production runs with a development profile.
- A configuration change skips review and takes the service down.

## In production

Treat configuration changes like deploys: reviewed, gradual and reversible. Log the effective non-secret settings at start-up so an incident responder can see them.
