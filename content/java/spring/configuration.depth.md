## Going deeper

Precedence runs from packaged defaults through external files, environment variables, system properties and command-line arguments, with test properties on top in tests. Relaxed binding maps `APP_MAX_SIZE` to `app.max-size`. `spring.config.import` can pull in a secrets directory or a configuration server. Actuator's environment endpoint masks values by default and should still not be public.

## Harder questions, answered

**How do you rotate a database password without downtime?** Allow two valid credentials, roll the new one out, restart or refresh pools, then revoke the old.

**Profiles or separate properties?** Keep one artefact and vary values from outside; use profiles sparingly for wiring differences such as a local fake.

## A worked example

```yaml
# application.yml
payment:
  url: http://localhost:9000
  timeout: 2s
  retries: 2
```

```java
@Validated
@ConfigurationProperties("payment")
record PaymentProps(@NotBlank String url, @NotNull Duration timeout, @Min(0) @Max(5) int retries) {}
```

Enable it with `@ConfigurationPropertiesScan`. In production, `PAYMENT_URL=https://pay.example.com` overrides the file, because environment variables rank above packaged properties; Spring maps the name by its relaxed binding rules. A value of `retries: 20` stops the start with a message naming the property and the limit.

## Common mistakes

- Putting passwords in `application.yml` and committing them.
- A profile per environment that duplicates everything, so they drift apart.
- Code that branches on the profile name. Branch on a named setting instead.
- Durations and sizes as bare numbers, where nobody knows the unit.
- Logging the whole environment at start-up, secrets included.

## What interviewers probe

Expect the question of precedence: command line arguments beat environment variables, which beat external files, which beat the files in the jar. Then how secrets reach the process: injected by the platform or read from a secret manager, rotated without a rebuild, and never logged. A senior answer covers change safety: configuration changes cause outages as often as code, so they should be versioned, reviewed, validated at start and rolled out gradually.

## Check yourself

**Why build one artefact and configure it outside?** So that what you tested is what you ship. A separate build per environment means production runs something no test has seen.

**How would you change a limit without restarting?** With a feature flag or configuration service that the code reads at run time, plus validation and a safe default if it is unreachable.

## Practice

Create a typed properties record with validation and override it four ways: in the file, with a profile file, with an environment variable and on the command line. Print the value each time and confirm the precedence you expected.

Then set an invalid value and read the start-up failure. A clear failure at deploy time is the goal, so improve the message if a colleague would not understand it. Check the actuator's `env` and `configprops` endpoints too: they are useful for debugging and dangerous if exposed, since they reveal configuration to anyone who can call them.

Finally, write down which settings differ between environments. A short list is a sign of health; a long one means the environments are drifting apart and tests in one say little about another. Keep a documented default for each.

## In one minute

Package safe defaults, override them from outside, bind them to typed and validated objects and fail the start on bad values. Keep secrets out of the artefact and out of logs, know which source wins, and treat a configuration change with the same care as a code change: reviewed, rolled out gradually and reversible. One artefact should run everywhere, differing only in the values it is given.

## One more question

**How do you roll back a bad setting?** Keep configuration in version control, so reverting it is a normal deploy.
