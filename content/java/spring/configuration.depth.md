## Going deeper

Precedence runs from packaged defaults through external files, environment variables, system properties and command-line arguments, with test properties on top in tests. Relaxed binding maps `APP_MAX_SIZE` to `app.max-size`. `spring.config.import` can pull in a secrets directory or a configuration server. Actuator's environment endpoint masks values by default and should still not be public.

## Harder questions, answered

**How do you rotate a database password without downtime?** Allow two valid credentials, roll the new one out, restart or refresh pools, then revoke the old.

**Profiles or separate properties?** Keep one artefact and vary values from outside; use profiles sparingly for wiring differences such as a local fake.
