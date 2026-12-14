## Decisions and trade-offs

- **Build or use an identity provider:** buying is usually right; recovery and abuse handling are large jobs.
- **Sessions or tokens:** revocation against statelessness. Short-lived access tokens with revocable refresh tokens split the difference.
- **Multi-factor friction** against account takeover risk, stronger for sensitive actions.

## How it fails

Credential stuffing with passwords leaked elsewhere. Account recovery that is weaker than login. A token accepted without checking signature, audience or expiry. Tokens readable by injected script, or cookies sent cross-site. Error messages revealing which e-mail addresses have accounts.

## In production

Hash passwords with a slow, salted algorithm and raise its cost as hardware improves. Rate-limit and monitor failed logins per account and per source. Use secure, http-only, same-site cookies. Rotate signing keys with overlap. Keep an audit log and let users see and end their sessions.
