## 1
### The problem, from the server's side

A request arrives at your server:

```http
GET /payslips/2026-11 HTTP/1.1
```

Someone would like to see a payslip for November. **Whose?**

There is nothing in those bytes that says. HTTP has no memory and no idea of a person: each request arrives on its own, from somewhere on the internet. Before you can decide anything else about this request, you have to answer **who is asking, and how do I know they are not lying?**

That is **authentication.** It is a different question from *are they allowed to see it*, which is authorisation and the next lesson. A hotel makes the difference obvious: checking your passport at reception is authentication. Whether your key card opens room 512 is authorisation.

### Attempt 1: send the password every time

It would work. It is also terrible, and listing why tells you what a good answer must do:

- The password crosses the network **thousands of times**, and sits in the browser to do so
- Every server that handles a request **sees it**, and so might every log
- Verifying a password is **deliberately slow**, as we will see, so every request would be slow
- To "log out" one device, **you would have to change the password**

So the shape of every real solution is: **prove who you are once, carefully, and receive something temporary that proves it on later requests.** Passport at reception, then a key card.

### Attempt 2: build the careful part yourself

A login form and a users table. Look at what that quietly signs you up for:

- **Storing passwords so that a database leak does not reveal them.** That means a slow, salted hash made for the purpose, such as argon2 or bcrypt. Never plain text, and never a fast hash like SHA-256, which an attacker with a GPU can try billions of times a second
- **Stopping password guessing**: rate limits per account and per address
- **Credential stuffing**: people reuse passwords, and attackers try lists leaked from other sites against yours
- **Password reset**, which is a second login system and a favourite way in
- **Two-factor authentication**, recovery codes, locked-out users
- **Email verification**, and not revealing whether an address has an account

For reference, the storage part alone, done properly:

```python
from argon2 import PasswordHasher
ph = PasswordHasher()

stored = ph.hash(password)        # at signup
ph.verify(stored, attempt)        # at login; raises if wrong
```

`hash` adds a random **salt**, so two people with the same password get different stored values, and it is tuned to take tens of milliseconds. Unnoticeable for one login, ruinous for someone trying a billion guesses.

### So the usual answer is: don't

Large parts of that list are best handled by something whose entire job it is: an **identity provider**, such as Google Workspace, Okta, Auth0, Keycloak or your cloud's offering. Your app asks it "who is this?" and it does the hard part.

That gives the shape of a modern system, which is the diagram and the rest of the lesson:

1. **The identity provider** verifies the person, once. *Step 2*
2. **Your app** gives their browser a session, used on every request. *Step 3*
3. **Your services**, talking to each other on the user's behalf, use short-lived signed tokens. *Step 4*
4. And all of it needs a way to **take access away.** *Step 5*

### Reading the diagram

Three boxes: a user with a passkey or MFA, your app backend, which will hold a session cookie and an identity provider speaking OIDC. Follow the numbered arrows: 1, the user signs in at the provider and not at your app. 2, the provider hands your app a code, to exchange for tokens. After that, ordinary requests go straight to your app.

### What an interviewer will push on

*"How would you store passwords?"* Even if you would use a provider, be able to answer: a slow, salted, memory-hard hash such as argon2id, per-user salt, rate-limited verification. Then add that for a new product you would delegate to an identity provider or a mature library.

> **New words**
> - **Authentication:** establishing who is making a request.
> - **Authorisation:** deciding what that identity is allowed to do.
> - **Identity provider (IdP):** a service that verifies users' identities on behalf of applications.
> - **Salt:** random data combined with a password before hashing, so identical passwords hash differently.
> - **MFA:** multi-factor authentication. Requiring a second proof, such as a code or a security key.

### Check yourself

**1. A database leaks with passwords stored as unsalted SHA-256. Why is this nearly as bad as plain text for many users?**
SHA-256 is extremely fast, so attackers can test billions of guesses a second, and without salt the same work cracks every user who chose the same password.

**2. A logged-in employee requests a colleague's payslip. Is refusing them authentication or authorisation?**
Authorisation. We know who they are. The question is what they may see.

## 2
### "Sign in with your work account"

Priya opens your payroll app and clicks **Sign in with Google**. She types nothing into your app. Ten seconds later she is looking at her payslip. It is worth slowing this down, because it is the most common login flow on the internet and interviewers like to ask what happens.

The protocol is **OpenID Connect**, OIDC, which is a layer on top of OAuth 2.0.

### Frame by frame

**1. Your app sends her to Google.** A redirect, with some details in the URL:

```
https://accounts.google.com/o/oauth2/v2/auth
  ?client_id=payroll-app
  &redirect_uri=https://payroll.example/callback
  &response_type=code
  &scope=openid email
  &state=k3Jx9...
  &code_challenge=E9Melho...
```

*"I am the payroll app. Please find out who this is, and send them back to this address."*

**2. Google authenticates her.** Her password, her passkey, her second factor: **all of it happens on Google's page.** Your app never sees any of it. That is a large part of the point.

**3. Google sends her back**, with a short-lived, single-use **code**:

```
https://payroll.example/callback?code=4/0AX4...&state=k3Jx9...
```

**4. Your server exchanges the code for tokens**, in a direct server-to-server call, out of the browser:

```http
POST https://oauth2.googleapis.com/token

code=4/0AX4...
code_verifier=dBjftJ...
client_id=payroll-app
client_secret=...
```

**5. Google replies with an ID token**: a signed statement that says, in effect:

```json
{
  "iss": "https://accounts.google.com",
  "aud": "payroll-app",
  "sub": "110248495921238986420",
  "email": "priya@acme.example",
  "email_verified": true,
  "exp": 1797524700
}
```

*Google asserts, for the payroll app, that this is user 1102..., with this verified email, valid until this time.*

**6. Your server verifies it** and creates a session for Priya. She is logged in.

### Why the odd parts exist

Each thing that looks like ceremony is closing a specific hole.

| Part | Without it |
|---|---|
| **A code first, and tokens later** | Tokens would travel in a URL, ending up in browser history and logs |
| **`state`**, random, checked on return | An attacker could trick her browser into completing *their* login, putting her into an account they control |
| **PKCE** (`code_challenge` / `code_verifier`) | Someone who intercepted the code could exchange it. PKCE means only the party that started the flow can finish it |
| **`redirect_uri` registered in advance** | The code could be delivered to an attacker's server |
| **`aud`**, checked | A token issued to some other app could be replayed against yours |

If you remember one phrase from this step, make it **"authorisation code flow with PKCE"**. It is the recommended flow for web and mobile apps.

### OAuth and OIDC are different jobs

A favourite follow-up question:

- **OAuth 2.0** is about **access**: "let this app read my calendar". It produces an *access token*.
- **OpenID Connect** is about **identity**: "tell this app who I am". It adds the *ID token*.

Using a bare OAuth access token as proof of who someone is, is a classic mistake. For login, you want OIDC.

### Which user is this, in your database?

Key your user records on **`iss` + `sub`**, the provider and its permanent id for the person. **Not on the email address**, which can change and can, at some companies, be reassigned to a new employee, who would then inherit someone else's payslips.

### Passkeys, briefly

The other thing you will see on that Google page is a fingerprint prompt. A **passkey** is a key pair: the private key stays on her device and the site holds only the public key. To sign in, the device signs a challenge. There is no password to leak or reuse, and **it cannot be phished**, because the credential is bound to the real site's domain and will not respond to a lookalike.

### Reading the diagram

The two numbered arrows are now meaningful. "1 sign in" goes from the user to the provider. "2 code → tokens" goes from the provider to your backend. Note that no arrow carries a password to your app.

### What an interviewer will push on

*"Walk me through what happens when I click Sign in with Google."* The six frames above, in about five sentences. Then mention one of the protections and what it prevents. Candidates who can say why `state` or PKCE exists stand out.

> **New words**
> - **OAuth 2.0:** a protocol for granting an application limited access to a user's resources.
> - **OpenID Connect (OIDC):** a protocol on top of OAuth 2.0 for verifying a user's identity.
> - **PKCE:** proof key for code exchange. Binds the code exchange to the client that started the login.
> - **Passkey:** a login credential based on a public/private key pair held by the user's device.

### Check yourself

**1. Why does the provider return a code and not the tokens directly in the redirect?**
The redirect URL is exposed to the browser, history and logs. A short-lived, single-use code is exchanged for tokens over a direct server-to-server call.

**2. Which is the safer primary key for a user from an OIDC provider: their email or their `sub`?**
Their `sub`, together with the issuer. Emails change and can be reassigned.

## 3
### She is in. Now keep her in.

The provider has told us this is Priya. That was one request. She is about to make two hundred more: open November, open October, download a PDF. **Each of those needs to arrive already identified.**

### Give the browser a random number

The oldest solution is still the best default for a web app.

1. Generate a long random string: `s_8fK2mQx9vR...`. It means nothing and cannot be guessed
2. Store on the server: `s_8fK2mQx9vR → user 4411, created 19:04, expires in 8 h`
3. Send the string to her browser as a **cookie**
4. The browser attaches it to every later request, automatically
5. On each request, look the string up. Found and not expired: **this is user 4411**

It is a cloakroom ticket. The number is worthless in itself. Its meaning is in the book behind the counter.

```python
def create_session(user_id, response):
    sid = secrets.token_urlsafe(32)
    redis.set(f"session:{sid}", user_id, ex=8 * 3600)
    response.set_cookie(
        "session", sid,
        httponly=True, secure=True, samesite="lax",
    )

def current_user(request):
    sid = request.cookies.get("session")
    user_id = sid and redis.get(f"session:{sid}")
    if not user_id:
        raise Unauthorized()
    return user_id
```

That is very nearly all of it.

### The three flags on the cookie

They are worth knowing individually, because each defeats a different attack and interviewers ask.

**`HttpOnly`**: JavaScript cannot read this cookie.
Suppose someone manages to inject a script into your page, through a comment field you forgot to escape. That is cross-site scripting, XSS. Without this flag, the script reads `document.cookie` and sends Priya's session to the attacker, **who is now Priya.** With it, the script cannot see the value.

**`Secure`**: only send it over HTTPS.
Without it, one request over plain HTTP on café wifi puts the session id on the air in clear text.

**`SameSite=Lax`**: do not attach it to most requests started by other websites.
Suppose Priya, while logged in, visits a malicious page that silently submits a form to `payroll.example/change-bank-account`. Her browser would normally attach her cookie, **and the request would be hers.** That is cross-site request forgery, CSRF. `Lax` blocks it for such cross-site posts. Sensitive apps add CSRF tokens as well.

### Logging out is real

This is the property that makes server-side sessions so good. She clicks Log out:

```python
redis.delete(f"session:{sid}")
```

**The very next request with that cookie fails.** And the same mechanism gives you everything else people ask for:

- *"Log out all my devices"*: delete all her sessions
- *"Priya left the company at 3 pm"*: delete all her sessions
- *"Show me where I'm logged in"*: list them
- *"Time out after 30 minutes idle"*: shorten the expiry, and refresh it on use

Keep this in mind for the next step, where we will give it up in one place and have to work to get some of it back.

### What it costs

One lookup per request, around a millisecond against Redis, and a store that must be available. For the great majority of web applications, **that is a very good price**, and "just use server-side sessions" is a strong default answer.

### Details that matter

- **Issue a new session id at login.** If you keep the id the visitor had before logging in, an attacker who planted it is now logged in as them. This is session fixation.
- **Expire sessions**, both after inactivity and absolutely.
- **Ask again for dangerous actions.** Changing the bank account that salary is paid into should require re-authentication, even with a valid session.
- **Do not put the session id in URLs**, which are logged and shared.
- **Do not keep tokens in `localStorage`** in a browser app, where any injected script can read them.

### Reading the diagram

A new box: the session store, with an arrow from the app backend. Follow one of Priya's ordinary requests now: it arrives at the app with a cookie, the app asks the session store who that is and the identity provider is not involved at all.

### What an interviewer will push on

*"Sessions or JWTs for our web app?"* Sessions, unless there is a specific reason otherwise: instant revocation, small cookies and simple reasoning. JWTs earn their place where many services must verify identity without calling a central store. That is the next step.

> **New words**
> - **Session:** server-side state recording that a particular client is logged in as a particular user.
> - **XSS:** cross-site scripting. Injecting attacker-controlled script into a page that other users load.
> - **CSRF:** cross-site request forgery. Causing a user's browser to send a request they did not intend, using their existing login.
> - **Session fixation:** getting a victim to log in using a session id the attacker already knows.

### Check yourself

**1. Which cookie flag stops an injected script from stealing the session id?**
`HttpOnly`.

**2. An employee is dismissed at 3 pm. With server-side sessions, how quickly can they be locked out?**
Immediately. Delete their sessions and their next request is refused.

## 4
### Now the request goes deeper

Priya opens her payslip. Your app backend receives the request, knows from her session that it is user 4411 and then has to call three internal services: **payroll**, **documents** and **benefits.** Each of them needs to know **that this is being done for user 4411, and to believe it.**

### Two unsatisfying options

**Pass a header: `X-User-Id: 4411`.** Simple. And anything that can reach the payroll service can send `X-User-Id: 1` and read the CEO's payslip. The service has no way to tell a true header from a typed one.

**Have each service check the session store.** Now every service depends on it, every internal call adds a lookup and the session store receives several times the traffic. One page view touching eight services is eight extra lookups.

### A statement that carries its own proof

What we would like is a note that says *"this is user 4411"* and that **a service can verify by itself, without calling anyone.** Digital signatures do exactly that, and the standard format is a **JSON Web Token**, a JWT.

It has three parts, separated by dots: a header, a payload and a signature. Decoded:

```json
{ "alg": "RS256", "kid": "key-2026-12" }
```
```json
{
  "iss": "https://auth.payroll.example",
  "aud": "payroll-service",
  "sub": "4411",
  "exp": 1797523200
}
```
```
signature: kF9x2...
```

*Issued by our auth service, intended for the payroll service, about user 4411, valid until 19:20. Signed with key-2026-12.*

### How verification works

The signature uses a key pair:

- **The private key** can create signatures. Only the issuer has it, held in a key management service.
- **The public key** can check them. It is published, at a URL called a JWKS endpoint, and every service downloads and caches it.

So payroll can verify a token **locally, in microseconds, with no network call**, and cannot forge one. Change `4411` to `1` and the signature no longer matches.

```python
claims = jwt.decode(
    token,
    key=jwks.key_for(token),
    algorithms=["RS256"],            # pinned
    audience="payroll-service",      # meant for me
    issuer="https://auth.payroll.example",
)                                    # expiry checked too
user_id = claims["sub"]
```

### The four checks

Every one of those arguments is there because leaving it out has caused real breaches. Know the four:

1. **Signature**, with the algorithm pinned by you. Some libraries once accepted a token whose header said `"alg": "none"`, meaning unsigned. **Never let the token choose how it is verified.**
2. **Issuer**: it came from your auth service and not from somebody else's.
3. **Audience**: it was meant for *this* service. Otherwise a token for the low-value benefits service can be replayed against payroll.
4. **Expiry**: it is still valid.

### It is signed, and it is not secret

A common misunderstanding. The payload is only base64-encoded. **Anyone holding the token can read it.** So never put anything private inside: no salary, no address, no password.

And treat the token itself like cash. It is a **bearer** token: whoever holds it can use it. So it travels only over TLS and it is kept out of logs.

### Short lives and rotating keys

Two operational rules follow from the design:

- **Make them short-lived**, minutes. The next step explains why this is essential.
- **Rotate the signing key** periodically. That is what `kid`, the key id, is for: publish the new public key alongside the old, start signing with the new one and remove the old one once its tokens have expired. No service needs a deploy.

### And which service is calling?

One more distinction for completeness. The JWT says **which user** the call is about. It is also worth knowing **which service** is making it, so that only the app backend may call payroll. That is what mTLS between services provides, from the service discovery lesson. Strong designs have both.

### Reading the diagram

Two new boxes: internal services, labelled "verify JWT via JWKS", and signing keys in a KMS, rotated. Follow the arrow from the backend to the services: it carries a 10-minute JWT. Note what is absent: no arrow from the services back to the session store.

### What an interviewer will push on

*"What do you check when your service receives a JWT?"* Signature with a pinned algorithm against keys from the issuer's JWKS, issuer, audience and expiry. Then, unprompted: and authentication is all this gives me, so I still check that this user may access the specific object.

> **New words**
> - **JWT:** JSON Web Token. A signed, self-contained token carrying claims about a subject.
> - **Claim:** one statement in a token, such as the subject or the expiry time.
> - **JWKS:** JSON Web Key Set. The published set of public keys used to verify tokens.
> - **Bearer token:** a token that grants access to whoever presents it.

### Check yourself

**1. Why does payroll not need to call the auth service to verify a token?**
The token is signed with the issuer's private key, and payroll can check the signature locally with the published public key.

**2. A service checks a token's signature and expiry only. Name an attack this allows.**
A valid token issued for a different service can be replayed against it, because the audience is not checked.

## 5
### The problem with a proof that checks itself

The best thing about a JWT is that nobody has to be asked whether it is valid. **The worst thing about a JWT is that nobody has to be asked whether it is valid.**

### An afternoon that shows it

- **2:55 pm.** Ravi, in finance, logs in. He is issued a token valid for **24 hours**, because someone found short tokens annoying.
- **3:00 pm.** Ravi is dismissed for fraud. HR disables his account.
- **3:01 pm.** Ravi, from his phone, calls the payroll API with his token.
- The payroll service checks the signature. **Valid.** Issuer: **correct.** Audience: **correct.** Expiry: **tomorrow.**
- **It serves him the salary file.**

Nothing malfunctioned. The token was genuinely issued and genuinely unexpired. **"Ravi's account is disabled" is a fact in a database, and verification never looks at a database.** He has access until tomorrow afternoon.

Compare step 3, where the same situation was solved by deleting a session row. This is the trade we made.

### The standard answer: two tokens

Split the job in two:

- **An access token**: a JWT, **valid for about 10 minutes**, sent on every call, verified locally.
- **A refresh token**: a random string, valid for days, **stored server-side**, used for one thing only, which is getting a new access token.

Now replay the afternoon:

1. 2:55: Ravi gets an access token until 3:05 and a refresh token.
2. 3:00: he is dismissed. **We delete his refresh tokens.**
3. 3:01: his access token still works. For four more minutes.
4. **3:05: it expires.** His app asks for a new one, presenting the refresh token.
5. **The auth service looks it up. Gone. Refused.**

The window shrank from 24 hours to **at most 10 minutes.** And the cost is small: one database lookup per user per 10 minutes, and none per request.

### The lifetime is the dial

| Access token life | Access after revocation | Calls to the auth service |
|---|---|---|
| 24 hours | **Up to a day** | Very few |
| 1 hour | Up to an hour | Few |
| **10 minutes** | **Up to 10 minutes** | **Modest** |
| 1 minute | Up to a minute | Many. The auth service becomes critical |

Choose it by asking the business the uncomfortable question directly: **"if we remove someone's access, how long is it acceptable for them to keep it?"**

### When even 10 minutes is too long

A compromised admin account is not something to wait out. Three tools:

- **A denylist.** A small set of revoked token ids or user ids, kept in Redis and checked by services. It brings back a lookup, so reserve it for emergencies or for high-risk services. It stays small, because entries can be dropped once the tokens would have expired anyway.
- **A per-user version number.** Tokens carry `ver: 7`. Revoking bumps the user to 8, and services that cache the current version reject older tokens.
- **Check live for dangerous actions.** Most calls trust the token. **"Change the bank account salaries are paid into" asks the database**, every time. A few operations can afford what every operation cannot.

### Refresh tokens need protecting too

They are long-lived, so they are the valuable thing to steal. The standard defence is **rotation**: each use returns a new refresh token and invalidates the old one. If an old one is ever presented again, **two parties have it**, so the whole family is revoked and the user signs in again. Theft becomes detectable.

### And then, keep the two questions separate

The last point of the lesson sets up the next one. Everything here answered **who is this?** A perfectly valid, fresh, verified token for Ravi says nothing about **whether Ravi may read Meera's payslip.**

A very common serious bug is code that stops too early:

```python
user = authenticate(request)          # who
return db.get_payslip(payslip_id)     # ...and whose payslip?
```

Any logged-in employee can change the id in the URL and read anybody's. That is an authorisation failure, and it is the next lesson.

### The answer in thirty seconds

> "Users sign in through our identity provider with OIDC, authorisation code flow with PKCE, ideally with passkeys. The web app uses a server-side session in an HttpOnly, Secure, SameSite cookie, so logout is immediate. Calls to internal services carry a 10-minute JWT, verified against JWKS with issuer, audience and expiry checks. Refresh tokens are stored and rotated, which bounds revocation at 10 minutes, and the few dangerous operations re-check the account live."

### Reading the diagram

The complete picture. Trace Ravi's afternoon over it: where he signed in, what his browser held, what the internal services saw at 3:01 and at 3:06 and which box said no.

### What an interviewer will push on

*"How do you log a user out of all devices immediately in a system that uses JWTs?"* Revoke all their refresh tokens, which ends access within one access-token lifetime. If it must be faster than that, add a per-user token version or a short denylist that services check. Be explicit that "immediately" costs a lookup.

> **New words**
> - **Access token:** a short-lived token presented with API calls.
> - **Refresh token:** a longer-lived, revocable token used only to obtain new access tokens.
> - **Revocation:** withdrawing a credential before it would naturally expire.
> - **Denylist:** a list of credentials or identities that must be refused despite otherwise being valid.

### Check yourself

**1. Access tokens last 15 minutes. A user's refresh tokens are deleted at noon. When have they definitely lost API access?**
By 12:15, when the last access token issued before noon has expired.

**2. Why rotate refresh tokens on every use?**
If a stolen copy and the real client both try to use the same token, the reuse is detectable and the whole family can be revoked.

**3. A request carries a valid token and asks for `/payslips/9912`. What question remains unanswered?**
Whether this user is allowed to see payslip 9912.
