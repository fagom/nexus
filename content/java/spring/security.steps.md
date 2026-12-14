## 1
Requests pass through a chain of filters. For a bearer token, the filter verifies the signature, issuer, audience and expiry, then stores the identity in the security context. A missing or invalid credential ends in 401 before any controller runs.

## 2
`requestMatchers("/admin/**").hasRole("ADMIN")` with `anyRequest().authenticated()` last. Start from deny and open what must be public, such as the health check. Then a new endpoint is protected by default. Rules are matched in order, so put specific ones first.

## 3
Any signed-in user can change `/orders/811` to `/orders/812`. Query by owner as well, `findByIdAndCustomerId(id, currentUserId)`, and return 404 when nothing matches. This broken object-level authorisation is among the most common API flaws, and route rules cannot catch it.
