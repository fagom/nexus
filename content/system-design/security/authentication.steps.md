## 1
Storing passwords well, handling resets, second factors and breaches is a large job. Every extra password a user sends is another chance to leak it.

## 2
The app never sees the password. PKCE ties the code to the client that started the flow, so an intercepted code is useless to anyone else.

## 3
`HttpOnly` keeps scripts from reading the cookie, `Secure` sends it only over HTTPS and `SameSite` limits cross-site requests. Rotate the ID after sign-in.

## 4
Each service checks signature, issuer, audience and expiry locally. That is fast and removes a dependency, and the signing key becomes something to guard and rotate.

## 5
A stolen five minute token is useful for five minutes. Refresh tokens live longer, so store them carefully and detect reuse. Choose the lifetime by asking how long a stolen or just-revoked token may keep working for this action.
