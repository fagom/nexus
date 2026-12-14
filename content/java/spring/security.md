## The filter chain

A `SecurityFilterChain` bean declares rules: which paths are public, which need a role, and how to authenticate. Passwords go through a `PasswordEncoder`. For APIs, OAuth 2.0 and OpenID Connect with a trusted identity provider are preferable to home-made login.

## Authorisation

Path and role rules are coarse. Each handler that loads an object must check it belongs to the caller; `@PreAuthorize` can express this at the method.

## Decisions and trade-offs

- **CSRF protection** is needed for browser sessions with cookies; stateless token APIs that browsers do not attach automatically can disable it.
- **Build or buy identity:** buy. Password reset, multi-factor and breach response are a product of their own.

## How it fails

- Broken object-level authorisation, at the top of the OWASP API list: changing an id reads someone else's record.
- A new endpoint is public because the rules only protect listed paths.
- Secrets in the repository; tokens in logs; `{noop}` passwords reaching production.

## In production

Use TLS everywhere, short-lived credentials, least privilege for the service's own database user, rate limits on login, and an audit log of sensitive actions. Patch dependencies quickly.
