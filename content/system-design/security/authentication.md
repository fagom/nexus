## Authentication vs authorisation

**Authentication (authn)** answers *who are you?*: proving that a request comes from a particular user or service. **Authorisation (authz)** answers *what may you do?* (next lesson). Mixing them up is a classic source of bugs; keep them as separate steps.

## Passwords, done right

If you store passwords at all:

- **Never store them in plain text or with a fast hash** (MD5, SHA-256). Attackers with a leaked table can try billions of fast hashes per second on GPUs.
- Use a **slow, salted, memory-hard hash**: **Argon2id** (preferred), scrypt or bcrypt. Tune it to ~100–300 ms per hash on your servers. A unique **salt** per password defeats precomputed tables.
- Rate-limit and lock out login attempts per account and per IP, and check new passwords against known-breached lists.
- Offer **MFA**: TOTP authenticator codes, or better, **passkeys / WebAuthn**, which use a key pair stored on the device. The private key never leaves the device and the signature is bound to your domain, so passkeys resist phishing, which SMS codes and TOTP don't.

Many teams avoid storing passwords altogether by delegating to an identity provider (Okta, Auth0, Cognito, Google, Microsoft Entra) through OpenID Connect.

## Sessions vs tokens

After login, the client needs a credential for subsequent requests.

**Server-side sessions.** The server creates a random session id, stores `session_id → user, expiry` in a store (Redis, the database), and sets it as a cookie (`HttpOnly; Secure; SameSite=Lax`). Every request looks the session up.

- Instant revocation: delete the row and the user is logged out everywhere.
- A lookup on every request (cheap with Redis), and a shared session store.

**Self-contained tokens (JWTs).** The server signs a token containing claims (`sub`, `exp`, scopes). Any service with the public key can verify it **without a lookup**.

- Stateless verification scales well across many services.
- **Revocation is hard**: a stolen token is valid until it expires. Keep access tokens short-lived (5–15 minutes) and pair them with a **refresh token** stored server-side, rotated on each use, and revocable.
- Validate carefully: check signature, `exp`, `iss`, `aud`; pin the algorithm (reject `alg: none`), and keep tokens small.

A common hybrid: browser ↔ backend-for-frontend uses a session cookie; the backend exchanges it for short-lived JWTs for internal service calls.

## OAuth 2.0 and OpenID Connect

**OAuth 2.0** is a framework for **delegated authorisation**: letting an app act on a user's behalf at another service (e.g. "allow this scheduling app to read my calendar") without sharing the password. **OpenID Connect (OIDC)** adds an identity layer on top, an **ID token** that tells the app who the user is. That's what "Sign in with Google" is.

The flow for web and mobile apps is **Authorization Code with PKCE**:

1. The app redirects the user to the identity provider with `client_id`, requested `scope`, a `redirect_uri`, a random `state` (against CSRF), and a `code_challenge` (a hash of a secret `code_verifier`).
2. The user signs in at the provider (with MFA) and consents.
3. The provider redirects back with a one-time **authorization code**.
4. The app's backend exchanges the code plus the `code_verifier` for an **access token**, an **ID token** and optionally a **refresh token**. PKCE ensures that an intercepted code is useless without the verifier.

For **service-to-service** calls, use the **client credentials** grant (a service authenticates with its own credentials), or workload identity: mTLS certificates issued by the platform, or cloud-provided identity tokens.

## Worked example: a SaaS product

- Users sign in with OIDC via their company's identity provider (SSO), or with email + passkey for small customers.
- The BFF holds a server-side session in Redis (30-day sliding expiry, revoked on logout and on password or role change).
- For internal calls the BFF mints 10-minute JWTs signed by a key in a KMS, with `aud` set per service; keys rotate every 30 days and are published through a JWKS endpoint.
- Login is rate-limited at 10 attempts per account per 15 minutes; new-device logins require MFA; login events go to an audit log and an anomaly detector.

## Common mistakes

- Long-lived JWTs with no revocation plan.
- Tokens in `localStorage` (readable by any XSS) instead of `HttpOnly` cookies.
- Skipping `state`/PKCE, or not validating `aud`, so a token minted for one service is accepted by another.
- Account enumeration through different error messages ("no such user" vs "wrong password").
- Password reset links that don't expire or can be reused.

## What interviewers probe

- **Mid level:** password hashing, sessions vs JWTs, and cookie flags.
- **Senior:** OAuth/OIDC code flow with PKCE, token lifetimes and refresh, revocation, MFA and service identities.
- **Staff:** identity architecture across products and services (SSO, federation, zero trust), key management and rotation, account-takeover defences, and the incident response for leaked credentials.
