## Going deeper

Requests pass an ordered chain of filters that authenticate and store the result in a security context bound to the thread. Several chains can serve different paths, first match wins, so order them from specific to general. Method security uses proxies, with the same self-invocation limit as transactions. For resource servers Spring validates signed tokens; check issuer and audience, not only the signature.

## Harder questions, answered

**404 or 403 for another user's record?** 404 avoids confirming that it exists; be consistent.

**Where does authorisation belong for list endpoints?** In the query: filtering results afterwards leaks through counts and paging and wastes work.

## A worked example

```java
@Bean
SecurityFilterChain api(HttpSecurity http) throws Exception {
    return http
        .authorizeHttpRequests(a -> a
            .requestMatchers("/actuator/health").permitAll()
            .requestMatchers("/admin/**").hasRole("ADMIN")
            .anyRequest().authenticated())
        .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
        .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .csrf(csrf -> csrf.disable())
        .build();
}
```

Disabling CSRF protection is reasonable only here, where the token travels in an `Authorization` header that the browser does not attach by itself. With cookie sessions, leave it on.

## Common mistakes

- `permitAll` as a catch-all left over from development.
- Checking roles but not ownership.
- Accepting a token without checking audience and expiry.
- Passwords hashed with a fast function. Use bcrypt or Argon2.
- Secrets or tokens in logs and URLs.
- Exposing every actuator endpoint to the internet.

## What interviewers probe

Separate authentication from authorisation clearly. Compare server sessions, which are easy to revoke, with signed tokens, which need no lookup and are hard to revoke, so keep them short-lived. Explain CSRF, where a browser sends your cookie on a forged request, and CORS, which controls which origins may read responses and is not an access control. A strong answer ends with defence in depth: check at the edge, check ownership in the query, and audit what administrators do.

## Check yourself

**Where should object-level checks live?** In the service or the query, close to the data, so every path into it is covered, including ones added later.

## Practice

Secure a small API, then attack your own endpoints: call them with no token, an expired one, one for another audience and one belonging to a different user, asking for the first user's order. Only the right owner should see it, and the last case should look exactly like a missing record.

Add a test for each of those, so a later change that opens a route fails the build. Then search your logs for the token and make sure it is not there.

Finally list every endpoint with who may call it. Writing that table often reveals one that was never meant to be public, such as a debugging or export route added in a hurry. Deny by default means a forgotten route stays closed.

## In one minute

Authenticate in the filter chain, deny by default, authorise by route and again by ownership in the query. Validate issuer, audience and expiry on tokens, keep them short-lived, store passwords with a slow hash, leave CSRF protection on for cookie sessions and keep secrets and tokens out of logs and URLs.

Test the refusals as carefully as the successes, because a rule that silently stops applying produces no error at all. An endpoint that should be closed and is open looks exactly like a working one until someone finds it. Review the access table whenever routes change.

## One more question

**How do you handle a leaked signing key?** Rotate it: publish a new key, accept both briefly only if the old one is not compromised, and otherwise reject the old tokens at once. Short lifetimes limit the damage.

Audit it yearly too.
