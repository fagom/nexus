## 1
### Authenticate: who is this

Think of a **gated housing society**. At the gate, the guard asks one question before anyone gets in: *who are you?* A resident shows a card, a delivery rider gives a name and a flat number that the guard phones to confirm. Only after that does the guard decide *where* you may go. **Authentication** is that first question: proving identity. Everything else (what you may do, whose data you may touch) depends on getting it right.

The caption: *"A filter checks credentials before your code."* The picture shows one box: `request (credentials)`.

### Three words that get mixed up

| Term | Question | Example | HTTP failure |
|---|---|---|---|
| **Authentication (authn)** | Who are you? | Password, token, certificate | **401** Unauthorized (really "unauthenticated") |
| **Authorisation (authz)** | What may you do? | Role `ADMIN` may delete users | **403** Forbidden |
| **Ownership / object-level access** | Is *this particular record* yours? | Order 812 belongs to customer 55 | **404** or **403** |

Spring Security covers all three, but most real breaches happen in the third.

### How Spring Security sits in front of your code

Spring Security is a chain of **servlet filters** that run *before* `DispatcherServlet` and your controllers:

```
HTTP request
  → SecurityFilterChain: [ CORS → CSRF → authentication filter(s) → exception handling → authorisation ]
  → DispatcherServlet → controller
```

If a filter rejects the request, your controller never runs. The filter stores the result in the **`SecurityContext`** (tied to the current thread): an **`Authentication`** object holding the *principal* (who), *credentials* (proof, cleared after use) and *authorities* (roles and permissions). Anywhere downstream you can read it:

```java
@GetMapping("/me")
UserView me(@AuthenticationPrincipal UserPrincipal user) { return UserView.of(user); }
```

### Ways to authenticate

| Method | How it works | Good for | Watch out for |
|---|---|---|---|
| **Session cookie** | Login once; the server keeps a session, the browser holds a session-id cookie | Server-rendered sites | Needs **CSRF protection**; scaling needs shared sessions (Redis) |
| **HTTP Basic** | Username and password in every request header | Internal tools, scripts | Always HTTPS; no logout; passwords travel each time |
| **API key** | A long random string in a header | Machine clients | Store only a **hash**; allow rotation and scopes |
| **JWT bearer token** | `Authorization: Bearer <signed token>`; server verifies the signature, no lookup needed | SPAs, mobile apps, microservices | Revocation is hard; short lifetimes + refresh tokens; never store secrets inside |
| **OAuth 2.0 / OpenID Connect** | Delegate login to an identity provider (Google, Okta, Keycloak); you receive tokens | "Sign in with …", enterprise SSO | Validate issuer, audience, expiry; use the authorization-code flow with PKCE |
| **mTLS** | Client certificate proves identity | Service-to-service | Certificate lifecycle |

Modern default for an API: act as an **OAuth2 resource server** that validates JWTs issued by a trusted identity provider, rather than building your own login:

```java
@Bean
SecurityFilterChain api(HttpSecurity http) throws Exception {
    return http
        .csrf(csrf -> csrf.disable())                                   // stateless token API: no session cookie to forge
        .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
        .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))    // verify signature, issuer, expiry
        .build();
}
```
```yaml
spring.security.oauth2.resourceserver.jwt.issuer-uri: https://login.example.com/realms/shop
```

### Passwords, if you must store them

Never store a password, or a fast hash (MD5, SHA-256) of it. Use a deliberately slow, salted algorithm:

```java
@Bean PasswordEncoder passwordEncoder() { return new BCryptPasswordEncoder(12); }     // or Argon2 / scrypt via DelegatingPasswordEncoder
// store encoder.encode(raw); check with encoder.matches(raw, stored)
```

Why slow: an attacker who steals the table can test billions of SHA-256 guesses per second on a GPU, but only thousands of bcrypt guesses. The **salt** (random per user, built into bcrypt's output) defeats precomputed rainbow tables and makes identical passwords produce different hashes. Add **rate limiting and lockout/back-off** on login, **multi-factor authentication** where possible, and the same error for "unknown user" and "wrong password" (enumeration).

### JWT in one page

A JWT is three base64url parts: `header.payload.signature`. The payload carries **claims**:

```
{ "iss": "https://login.example.com", "sub": "user-55", "aud": "shop-api", "exp": 1766050000, "scope": "orders:read orders:write" }
```

The signature (RS256/ES256 with the provider's private key, or HS256 with a shared secret) lets your server verify it was issued by the trusted party and not altered, **without calling anyone**. Rules:

1. **Verify everything:** signature, algorithm (reject `none` and unexpected algorithms), `iss`, `aud`, `exp`, `nbf`
2. **Short lifetimes** (5–15 minutes) plus refresh tokens; there's no easy revocation otherwise
3. **The payload is readable by anyone**: it's encoded, not encrypted; keep secrets out
4. **Don't keep JWTs in `localStorage`** if XSS is a risk; prefer `HttpOnly; Secure; SameSite` cookies or in-memory with refresh via cookie
5. Rotate signing keys (publish a JWKS endpoint so keys can change)

### CSRF, CORS and cookies

- **CSRF** (cross-site request forgery): a malicious site makes your browser send a request to your site, *with your session cookie attached automatically*. Defences: CSRF tokens (Spring's default for session apps), `SameSite=Lax/Strict` cookies, and requiring a custom header. Pure bearer-token APIs (no cookies) are not CSRF-prone, which is why disabling CSRF is acceptable only there
- **CORS** (cross-origin resource sharing): the browser's rule about which *other websites' scripts* may read your API's responses. Configure an explicit allow-list of origins; never `*` together with credentials. CORS is **not** an access-control mechanism: `curl` ignores it
- Cookie flags: `Secure` (HTTPS only), `HttpOnly` (invisible to JavaScript), `SameSite`

### Transport and headers

HTTPS everywhere (terminate TLS at the ingress or the app), HSTS, and Spring Security's default response headers (`X-Content-Type-Options`, `X-Frame-Options`, cache control on authenticated responses). Never log credentials, tokens or `Authorization` headers.

### Reading the diagram

One box: `request (credentials)`. **The credentials ride in with the request and are inspected by the filter chain before any controller code exists in the picture; if they fail, the response is 401 and nothing further is drawn.** Say what status a request with no token gets, and what status a valid user gets for an action they aren't allowed.

### What an interviewer will push on

*"Authentication versus authorisation?"* "Authentication establishes who the caller is, and failing it yields 401; authorisation decides what that identity may do, and failing it yields 403. Spring Security does the first in a filter chain before the controller and stores the result in the `SecurityContext`."

*"How would you secure a REST API used by a mobile app?"* "Stateless: the app signs in through an OpenID Connect provider with the authorization-code flow and PKCE, the API acts as a resource server that validates short-lived JWTs (signature, issuer, audience, expiry), uses HTTPS only, and stores nothing secret in the token."

> **New words**
> - **Authentication / authorisation:** proving identity / deciding permissions.
> - **Filter chain:** ordered servlet filters run before controllers.
> - **`SecurityContext`:** the current thread's authenticated identity.
> - **JWT:** a signed token carrying claims.
> - **OAuth2 / OIDC:** delegated authorisation / identity layer on top.
> - **Salt:** random data making each password hash unique.
> - **CSRF:** a forged cross-site request using the victim's cookies.
> - **CORS:** the browser rule on cross-origin response access.

### Check yourself

**1. Which status means "not logged in" and which means "logged in but not allowed"?**
401 for unauthenticated, 403 for forbidden.

**2. Why is a salted bcrypt hash safer than SHA-256 for passwords?**
It is deliberately slow and unique per user, so mass guessing and precomputed tables become impractical.

## 2
### Authorise: what may they do

The caption: *"Rules by path and role, denying what is not listed."* The picture adds `filter chain (authenticate)` and `rules (authorise)`: `request → filter chain → rules`.

### Back in the housing society

The guard has confirmed you're a resident. Now: may you enter the **clubhouse**? The **office**? The **terrace at 2 a.m.**? Different people have different permissions. In Spring Security, **authorities** (roles like `ROLE_ADMIN`, or fine-grained ones like `orders:refund`) are attached to the authenticated identity, and **rules** decide what each path or method requires.

### Rules by path

```java
@Bean
SecurityFilterChain api(HttpSecurity http) throws Exception {
    return http
        .authorizeHttpRequests(auth -> auth
            .requestMatchers("/actuator/health/**").permitAll()
            .requestMatchers(HttpMethod.GET, "/products/**").permitAll()
            .requestMatchers("/admin/**").hasRole("ADMIN")
            .requestMatchers(HttpMethod.POST, "/orders").hasAuthority("SCOPE_orders:write")
            .requestMatchers("/orders/**").authenticated()
            .anyRequest().denyAll())                                       // anything not listed is refused
        .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
        .build();
}
```

Two crucial habits:

1. **Deny by default.** End with `.anyRequest().denyAll()` (or `.authenticated()` at the least). A forgotten new endpoint is then locked, not open. The opposite style (`permitAll` unless listed) turns every oversight into an exposure
2. **Order matters.** Rules are evaluated top to bottom and the **first match wins**. A broad `/**` rule placed before a specific one swallows it; put specific rules first

Path matching pitfalls: `/admin` vs `/admin/` vs `/ADMIN` vs `/admin;x=1` and encoded slashes can differ between the security layer and the router. Use the framework's matchers (not hand-written string comparison), keep Spring up to date, and prefer annotation checks on the controller methods as a second layer.

### Rules on methods

Path rules are coarse. Put business-meaningful checks next to the code with **method security**:

```java
@EnableMethodSecurity                                    // on a configuration class

@Service
class RefundService {
    @PreAuthorize("hasAuthority('orders:refund')")
    void refund(long orderId) { ... }

    @PreAuthorize("hasRole('ADMIN') or #userId == authentication.principal.id")       // SpEL: admin, or the user themself
    UserProfile profile(long userId) { ... }

    @PostAuthorize("returnObject.ownerId == authentication.principal.id")             // check the result after loading it
    Order find(long id) { ... }
}
```

Method security is applied through proxies (the DI lesson), so the same **self-invocation** caveat applies: a call from another method of the same class skips the check.

### Roles versus authorities versus scopes

| Concept | Meaning | Example |
|---|---|---|
| **Role** | A coarse job function; Spring prefixes `ROLE_` | `ADMIN`, `SUPPORT` |
| **Authority / permission** | A specific right; finer and more stable | `orders:refund`, `reports:read` |
| **Scope** (OAuth2) | What the *token* is allowed to do on the user's behalf (maps to `SCOPE_x`) | `orders:read` |
| **Claim-based / attribute-based** | Decisions from token claims or resource attributes (tenant, department, time) | `tenant == resource.tenant` |

Prefer **permissions checked in code** (`orders:refund`) over many role checks scattered around, and map roles to permission sets in one place. Role names change with org charts; capabilities don't.

### Principle of least privilege

- Give each user, service account and token the **minimum** it needs; a reporting job gets read-only database credentials
- Separate **admin** functions onto separate endpoints and, ideally, a separate network and audit trail
- Make privilege checks **explicit and testable**; log every privilege decision for sensitive operations (who, what, when, outcome)
- Re-check on the server: hiding a button in the UI is **not** security (the API is callable directly)

### Multi-tenancy

When one deployment serves many customers (tenants), every query must be scoped to the caller's tenant. Enforce it centrally: a `tenant_id` column with a mandatory filter (Hibernate `@Filter`, a repository base class, or database **row-level security**), and tests that try cross-tenant access. One missed `WHERE tenant_id = ?` leaks one company's data to another.

### Testing authorisation

```java
@WebMvcTest(OrderController.class) @Import(SecurityConfig.class)
class OrderSecurityTest {
    @Autowired MockMvc mvc;

    @Test void anonymousGets401() throws Exception { mvc.perform(get("/orders/812")).andExpect(status().isUnauthorized()); }
    @Test @WithMockUser(roles = "USER") void userCannotUseAdmin() throws Exception { mvc.perform(get("/admin/users")).andExpect(status().isForbidden()); }
    @Test void unknownPathIsDenied() throws Exception { mvc.perform(get("/new-endpoint").with(jwt())).andExpect(status().isForbidden()); }
}
```

A table-driven test that walks **every mapped endpoint** and asserts its required role catches "forgot to secure" regressions automatically.

### Reading the diagram

Three boxes: `request (credentials)`, `filter chain (authenticate)` and `rules (authorise)`. **The identity from the filter chain is the input to the rules box: the rules never ask who you are again, only what that identity may do, and anything not explicitly allowed stops there.** Say what the last rule in your list should be and why.

### What an interviewer will push on

*"How do you protect admin endpoints?"* "Deny by default in the filter chain, require a specific authority such as `ROLE_ADMIN` for `/admin/**`, repeat the requirement with `@PreAuthorize` on the service methods, and test that normal users get 403. The UI hiding a button is never the control."

*"What's the principle of least privilege?"* "Every user, token and service account gets only the permissions it needs, so a compromised credential limits the damage: read-only database users for reports, narrowly scoped tokens, and admin functions separated and audited."

> **New words**
> - **Authority / role:** a permission / a named group of permissions.
> - **Deny by default:** refuse anything not explicitly allowed.
> - **Method security:** annotations like `@PreAuthorize` on methods.
> - **SpEL:** Spring's expression language used in security annotations.
> - **Scope:** the permission carried by an OAuth2 token.
> - **Least privilege:** grant only what's needed.
> - **Tenant:** one customer in a shared deployment.
> - **Row-level security:** database-enforced per-row filtering.

### Check yourself

**1. Why must a catch-all rule such as `denyAll()` come last?**
Rules match top to bottom with the first match winning, so a broad rule earlier would hide the specific ones.

**2. Why is hiding a UI button not an access control?**
The API can be called directly, so the server must enforce every permission.

## 3
### Ownership: whose data

The caption: *"Being logged in does not make order 812 yours."* The picture's last box: `handler (owner check)`.

### The most common serious API bug

Authentication says you're customer 55. Authorisation says customers may view orders. But:

```java
@GetMapping("/orders/{id}")
OrderResponse get(@PathVariable long id) {
    return OrderResponse.from(orders.findById(id).orElseThrow());     // returns ANY order to ANY logged-in user
}
```

Customer 55 changes `812` in the URL to `813`: and reads someone else's order, address and phone number. This is **BOLA** (Broken Object Level Authorization), also called **IDOR** (Insecure Direct Object Reference); it tops the **OWASP API Security Top 10**. Nothing was "hacked": the system simply never asked *whose* record this is. Real breaches (telecom, fintech, healthcare apps) have exposed millions of records by incrementing an id in a loop.

### The fix: check ownership in the query

```java
@GetMapping("/orders/{id}")
OrderResponse get(@PathVariable long id, @AuthenticationPrincipal UserPrincipal user) {
    return orders.findByIdAndCustomerId(id, user.customerId())             // ownership is part of the lookup
                 .map(OrderResponse::from)
                 .orElseThrow(() -> new OrderNotFoundException(id));        // 404 for "missing" AND "not yours"
}
```

Why **inside the query** rather than load-then-compare:

1. Impossible to forget the comparison on a path: there's no un-scoped way to fetch
2. One round trip, no leakage of other users' data into memory or logs
3. Returning **404** for both "doesn't exist" and "belongs to someone else" prevents attackers from **enumerating** which ids exist (403 would confirm "this order exists, just not yours")

Apply the same rule to *every* operation: read, update, delete, nested resources (`/orders/812/items/3`: check the order belongs to the caller **and** the item belongs to the order), bulk endpoints (`ids=1,2,3`: filter the whole set), search and export (scope the query), file downloads, and admin-looking endpoints reachable by normal users.

Declaratively with method security (when the object is already loaded or via a repository bean):

```java
@PreAuthorize("@orderAccess.canView(#id, authentication)")
OrderResponse get(long id) { ... }
```

For uniform enforcement in large systems: central **policy** (a single `AccessPolicy` class or an engine such as OPA/Cedar), repository base classes that always add the tenant/owner predicate, or database **row-level security** keyed to the session user, so a forgotten check in code still can't leak rows.

### Related object-level mistakes

| Mistake | Example | Fix |
|---|---|---|
| **Mass assignment** | `PATCH /users/55` body `{"role":"ADMIN"}` binds into the entity | Separate request DTOs with only editable fields; never bind JSON straight onto entities |
| **Excessive data exposure** | Response includes `passwordHash`, internal notes, other users' emails | Response DTOs with an allow-list of fields |
| **Predictable ids** | Sequential ids invite enumeration | Ownership checks first; random public ids (UUIDv4/ULID) as defence in depth, never *instead* |
| **Privilege escalation via parameters** | `?userId=55` or a `customerId` in the body overrides the caller | Take the identity from the token, never from the request |
| **Function-level gaps** | `/admin/...` reachable because only the menu hides it | Rules on the server for every route |
| **Trusting client-side prices/totals** | Body says `price: 1` | Recompute server-side |
| **Missing checks on secondary paths** | The web endpoint is secured; the mobile API or batch endpoint isn't | Test every entry point |
| **Verbose errors** | "User not found" vs "wrong password" | Uniform messages |

### Injection and other basics (briefly)

- **SQL injection:** parameterised queries only (the JDBC lesson); never string-concatenate input into SQL, JPQL or shell commands
- **XSS:** escape output for the context (HTML, attribute, JS); a strict **Content-Security-Policy**; return JSON with the right content type
- **SSRF** (server-side request forgery): if you fetch a user-supplied URL, allow-list hosts and block internal addresses (`169.254.169.254` cloud metadata, `10.x`, `localhost`)
- **Deserialisation:** never deserialise untrusted data into arbitrary types (the serialisation lesson); prefer JSON into fixed records
- **Dependencies:** scan for known vulnerabilities (Dependabot, OWASP Dependency-Check, `mvn dependency:tree`), patch quickly; keep Spring and the JDK updated (several widely exploited Java bugs came from old libraries)
- **Secrets:** never in Git or logs; use a secret manager (configuration lesson); rotate
- **Rate limiting and abuse controls:** per user and per IP (gateway or `Bucket4j`), especially login, password reset, OTP and expensive search
- **Audit logging:** who did what to which record, kept separately and tamper-evident; **never log** passwords, tokens, card numbers or full personal data
- **Security headers and TLS** at the edge

### A review checklist for any endpoint

1. **Authenticated?** (or deliberately public)
2. **Allowed for this role/scope?** (deny by default)
3. **Is *this object* the caller's?** (ownership in the query; 404 on mismatch)
4. **Which fields may they set** (request DTO allow-list) **and see** (response DTO allow-list)?
5. **Is input validated and bounded?** (the validation lesson)
6. **Are queries parameterised?**
7. **What is logged? What is *not*?**
8. **What do errors reveal?**
9. **Can it be abused at volume?** (rate limits, pagination caps)
10. **Is there a test** with another user's id that expects 404?

### Testing for ownership bugs

```java
@Test void customerCannotReadAnotherCustomersOrder() throws Exception {
    long ordersOfBob = seed.orderFor("bob");
    mvc.perform(get("/orders/" + ordersOfBob).with(jwtFor("alice")))
       .andExpect(status().isNotFound());                                  // not 200, and not even 403
}
@Test void listingNeverIncludesOtherUsersRows() throws Exception {
    seed.orderFor("alice"); seed.orderFor("bob");
    mvc.perform(get("/orders").with(jwtFor("alice")))
       .andExpect(jsonPath("$.items[*].customer").value(everyItem(is("alice"))));
}
```

Write an **"other user" test for every endpoint that takes an id**: it's cheap and catches the bug class that automated scanners miss, since they can't know which data belongs to whom.

### The whole answer, in one minute

> "Spring Security is a filter chain in front of the controllers: authentication establishes who the caller is, typically by validating a short-lived JWT from an OpenID Connect provider (with strong password hashing such as bcrypt if I must store passwords), and the result sits in the `SecurityContext`. Authorisation then decides what that identity may do: deny by default, specific rules first, roles mapped to fine-grained permissions, repeated with method security on services, following least privilege, and never relying on the UI. The most common and serious gap is object-level: being logged in does not make order 812 yours, so ownership or tenant is part of every query, mismatches return 404 to prevent enumeration, identities come from the token and never the request, and DTO allow-lists block mass assignment and over-exposure. I add the basics: parameterised queries, output encoding, SSRF and rate limits, secrets in a manager, audit logs without sensitive data, and tests with a second user for every endpoint that takes an id."

### Reading the diagram

Four boxes: `request (credentials)`, `filter chain (authenticate)`, `rules (authorise)` and `handler (owner check)`. **The last box is the one frameworks can't write for you: the first three can be configured, but only your handler knows that order 812 belongs to customer 55, so the check has to be in the lookup.** Say which status you return when a logged-in user asks for another user's order and why.

### What an interviewer will push on

*"What is IDOR / BOLA and how do you prevent it?"* "It's accessing another user's object by changing an identifier because the server only checked that the caller is logged in. I include the owner or tenant in the query itself, return 404 for both missing and foreign objects, take identity from the token rather than request parameters, and add a test using a second user for every id-taking endpoint; row-level security can enforce it as a backstop."

*"What goes wrong with exposing entities directly?"* "Clients can set fields they shouldn't through mass assignment, such as a role or an owner, and responses can leak internal columns. Separate request and response DTOs with allow-listed fields avoid both."

> **New words**
> - **BOLA / IDOR:** accessing another user's object by changing an id.
> - **Enumeration:** discovering valid ids or accounts through different responses.
> - **Mass assignment:** a client setting fields it shouldn't.
> - **SSRF:** tricking the server into calling internal URLs.
> - **XSS:** injecting script into pages viewed by others.
> - **OWASP API Top 10:** a list of the most common API security risks.
> - **Audit log:** a tamper-evident record of actions.
> - **Row-level security:** database policies limiting visible rows per user.

### Check yourself

**1. Why return 404 rather than 403 for another user's order?**
403 confirms the order exists, letting attackers enumerate ids; 404 reveals nothing.

**2. Where should the caller's identity come from when scoping a query?**
From the verified token or session, never from a request parameter or body.
