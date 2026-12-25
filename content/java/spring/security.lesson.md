---
title: The gated housing estate
level: advanced
minutes: 11
summary: "At the gate they ask who you are. At the door of the flat, whether you may go in. Many systems have an excellent gate, and unlocked flat doors. How Spring Security works, and which check it can't do for you."
outcomes:
  - Keep authentication and authorisation apart
  - Read and write a filter chain
  - Prevent access to other people's data
  - Judge sessions and tokens
key_points:
  - Who are you? and May you do that? are two questions.
  - Everything forbidden, then allow individual things.
  - For every ID from outside, ask whether it belongs to this user.
  - Never build passwords, tokens and cryptography yourself.
  - A JWT is signed, not encrypted, and hard to revoke.
references:
  - {kind: docs, title: "Architecture", url: "https://docs.spring.io/spring-security/reference/servlet/architecture.html", source: Spring Security, minutes: 20, why: "The filter chain, from the outside to the inside. After it, the rest makes sense."}
  - {kind: docs, title: "OAuth 2.0 Resource Server JWT", url: "https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html", source: Spring Security, minutes: 15, why: "What's checked with a token, and how few lines that takes."}
  - {kind: docs, title: "OWASP Top 10", url: "https://owasp.org/www-project-top-ten/", source: OWASP, minutes: 20, why: "The most common holes. Number one for years: broken access control."}
interview:
  - q: What's the most common security flaw in APIs, and how do you prevent it?
    level: intermediate
    a: "Missing checks on the object level. The user's logged in and changes the ID in the path from 7 to 8, and sees somebody else's order. I put the owner in the query itself, find by ID and customer, and otherwise return 404. And for each endpoint there's a test in which user B tries to get at A's data."
  - q: Session or JWT?
    level: intermediate
    a: "For a web app with its own backend, a session in an HttpOnly cookie, simple, and it can be ended at once. JWTs are worth it if several services should check independently without asking a central place. The price is that they're valid until they expire, so short lifetimes with refresh tokens. In the browser they don't belong in localStorage, any foreign script could read them there."
---
A housing estate with a gate. The guard asks: **Who are you?** They check your ID, write it down, and let you in.

But that doesn't mean you may go into flat B-404. For that there's a lock on the flat door, with a second question: **May you do that?**

1. **Authentication:** who are you? (401 if unknown)
2. **Authorisation:** may you do that? (403, or 404)

## Two questions, one after the other

:::slides
title: The way through the estate
nodes:
  c: user 0,1.4 Request
  f: gateway 4.2,1.4 Filter chain | who are you?
  r: guardrail 8.4,1.4 Path rules | may you go here?
  s: service 12.6,1.4 Service | is it yours?
frames:
  - title: "The gate"
    text: "A chain of filters **in front of** your controller: read the session or token, check it, remember the user."
    links: ["c ~> f"]
    hot: [f]
  - title: "The towers"
    text: "Rules by path: `/admin/**` only for admins."
    links: ["c -> f", "f ~> r"]
    hot: [r]
  - title: "The flat door"
    text: "Is order 8 **yours**? No framework knows that. Only you."
    links: ["c -> f", "f -> r", "r ~> s"]
    hot: [s]
:::

```text
@Bean
SecurityFilterChain api(HttpSecurity http) throws Exception {
    return http
        .authorizeHttpRequests(a -> a
            .requestMatchers("/actuator/health", "/public/**").permitAll()
            .requestMatchers("/admin/**").hasRole("ADMIN")
            .anyRequest().authenticated())                     // everything else: only logged in
        .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
        .build();
}
```

The last line of the rules is the most important: **forbid everything that nobody thought of.** Whoever forgets a new endpoint then has one that's too strict, and not one that's open.

## The unlocked flat door

`GET /orders/7`, logged in as Asha: her order. She changes the 7 to an 8. Ravi's order. With address.

The gate worked perfectly. She was logged in. Only nobody asked whether order 8 belongs to **her**. This is the most common hole in web interfaces, and it's harmless to look at.

:::compare
title: The missing half sentence
tabs:
  - label: Open
    text: |
      ```text
      orders.findById(id).orElseThrow(…)
      ```
  - label: Locked
    text: |
      ```text
      orders.findByIdAndCustomerId(id, currentUser.id()).orElseThrow(() -> new OrderNotFound(id))
      ```
      The owner's in the query. It can't be forgotten afterwards, and the answer for somebody else's is **404**: we don't even reveal that number 8 exists.
  - label: And the test for it
    text: |
      Asha creates an order. Ravi asks for it. Expected: 404. **One of these for every endpoint with an ID.**
:::

:::quiz
questions:
  - q: "You use random UUIDs instead of 7, 8, 9. Does that replace the check?"
    options: ["No. IDs get into logs, links and screenshots. It makes trying harder, but it isn't a lock", "Yes, nobody can guess them", "Only for admins", "Yes, with https"]
    answer: 1
    why: "A good addition, never a replacement."
  - q: "The \"Delete\" button is only shown to admins. Is that enough?"
    options: ["Yes", "Yes, if it's hidden", "Only on mobile phones", "No: whoever knows the address sends DELETE themselves. The button is convenience, the server decides"]
    answer: 4
    why: "Everything in the browser belongs to the user."
:::

## Session or token?

:::sort
prompt: What fits better?
buckets: [Session cookie, JWT]
items:
  - {text: "A web page with its own backend", into: Session cookie, why: "Simple. `HttpOnly`, `Secure`, `SameSite`. Logging out works at once."}
  - {text: "Service A calls service B", into: JWT, why: "B can check the signature without asking anyone."}
  - {text: "Block an account immediately", into: Session cookie, why: "Delete the session. A JWT goes on being valid until it expires."}
  - {text: "Login via Google or the company account", into: JWT, why: "OpenID Connect delivers one. For your own page you can then make a session out of it."}
:::

A **JWT** is like a badge with a seal: everybody can **read** it, nobody can change it unnoticed. So no secrets in it. When checking, the signature isn't enough: also the expiry, who issued it, and **for whom** it's meant (`aud`).

With cookies, the browser sends them along by itself, even if a foreign page triggers the request (**CSRF**). That's why there's a protection against it that's switched on by default. If you only use tokens in the header, you can switch it off. "Switch off csrf because of a 403" without understanding this is a classic from forums.

:::cards
title: Never build it yourself
items:
  - {front: "Passwords", back: "`PasswordEncoderFactories.createDelegatingPasswordEncoder()` (bcrypt), or Argon2. Slow on purpose. Never SHA-256."}
  - {front: "Login", back: "Preferably a finished provider: Keycloak, Cognito, Auth0. With a second factor and passkeys."}
  - {front: "Tokens", back: "The library checks them. No `split(\".\")` and Base64."}
  - {front: "Secrets", back: "From a secret store. See the lesson on settings."}
:::

:::note
kind: warning
title: The back entrances
text: "Actuator: `/actuator/env` and `/heapdump` publicly reachable has already cost many companies their data. Only `health` to the outside, the rest on a separate port. And dependencies: a scan in the build for known holes."
:::

:::order
prompt: "Check a new endpoint"
items:
  - "Who may call it at all?"
  - "Which IDs come from outside, and does each belong to the user?"
  - "What does the answer reveal? (fields that nobody needs)"
  - "How often may somebody call it? (login, SMS)"
  - "Test: not logged in, wrong user, wrong role"
  - "Is it written down who did what? (for sensitive things)"
why: "Five minutes per endpoint. The second question alone would've prevented most of the well-known data leaks through APIs."
:::

:::video
youtube_id: nhsdPVXhbHo
title: "Spring Security Made EASY for Beginners (Visually Explained)"
channel: ByteMonk
minutes: 10
why: "The filter chain as an animation."
:::

:::think
prompt: |
  Your app has roles USER and ADMIN. Now the support team is to help customers: see orders, but not payment data. And not those of celebrities. And it should be traceable. Is a role SUPPORT enough?
answer: |
  A role answers: *what kind of person is it?* Here you need: *may this person do this with **this** thing, at the moment?*

  1. **Permissions instead of role names in the code.** Not `hasRole("SUPPORT")` in 40 places, but `order:read-any`. The role SUPPORT is then only a bundle of such permissions. If a role FINANCE comes, you change the bundle, not the code.
  2. **Different answers.** Support gets an `OrderForSupport` record **without** payment data. Not the full one with the hint "please hide it in the interface".
  3. **A rule per object.** Protected customers: only with a special permission. This belongs in one place (`accessPolicy.maySee(user, order)`), which all methods ask, via `@PreAuthorize("@accessPolicy.maySee(authentication, #id)")` for example.
  4. **Written down.** Who looked at whose order, when, why (ticket number). In a log that support can't change themselves. The knowledge that it's logged prevents more curiosity than any rule.
  5. **Limited.** 40 orders an hour is work. 4,000 is a leak: alarm.

  Better still: access only for customers with an **open ticket**, and only as long as it's open. Then "may see everything" becomes "may see what's needed right now". This principle (*least privilege*) is the most important one in the whole subject, and applies to services and database accounts too.
:::
