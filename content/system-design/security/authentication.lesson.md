---
title: Authentication
level: intermediate
minutes: 16
summary: Is that really you? Passwords, passkeys, sessions and "Sign in with …", and what attackers actually do instead of guessing.
outcomes:
  - Store passwords so that a theft does little harm
  - Explain why passkeys can't be phished
  - Follow a sign-in through another provider, step by step
key_points:
  - Never store passwords, only a slow, salted hash of each.
  - Most accounts fall through reused or handed-over passwords, not guessed ones.
  - Passkeys are tied to the real address. So a fake page gets nothing.
  - Rent or use something proven. A login you build yourself is where the most expensive mistakes hide.
references:
  - {kind: docs, title: Authentication cheat sheet, url: "https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html", source: OWASP, minutes: 20, why: "The checklist for everything around the login. Go through it before every review."}
  - {kind: docs, title: Password storage cheat sheet, url: "https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html", source: OWASP, minutes: 12, why: "Which method with which settings, kept up to date."}
  - {kind: article, title: OAuth 2 simplified, url: "https://aaronparecki.com/oauth-2-simplified/", source: Aaron Parecki, minutes: 20, why: "The clearest explanation of the flow, by an author of the standards."}
interview:
  - q: How do you store passwords?
    level: intermediate
    a: Not at all. I store a hash made with a method that's deliberately slow and needs a lot of memory, currently Argon2id. Each password gets its own random salt, so that equal passwords look different and nobody can calculate in advance. On logging in, I hash the input the same way and compare. The cost is chosen so that one check takes a noticeable fraction of a second for me, which makes billions of attempts unaffordable for a thief. And I check new passwords against lists of known leaks.
  - q: What's the difference between OAuth and OpenID Connect?
    level: intermediate
    a: OAuth is about permission. A user allows an app to do something at another service, such as reading their calendar, without giving it the password. It doesn't really say who the user is. OpenID Connect is a layer on top for precisely that, and provides a signed ID token with the user's identity. So for "Sign in with …" I need OpenID Connect. Using only an OAuth access token as proof of identity is a classic mistake.
---
Somebody rings your doorbell. "Hello, I'm from the electricity company."

How do you know? They could **know** something (your customer number), **have** something (an ID card), or **be** something (you recognise the face). There are no other possibilities. Every login in the world is a mixture of these three.

The word for it is **authentication**: *who are you?* What somebody is then allowed to do is a different question, and it has the next lesson to itself.

## What attackers really do

In films, someone in a hood guesses a password. In reality it's more boring and works better:

:::cards
title: How accounts are really taken over
items:
  - {front: "Trying out passwords from another leak", back: "A shoe shop is hacked. Its list is tried out on your site, because many people use the same password everywhere. **The most common way of all.**"}
  - {front: "Simply asking", back: "A fake page that looks like yours. The user types in the password *and* the code from the text message, and the attacker passes both on at once."}
  - {front: "\"Forgot your password?\"", back: "Whoever has the mailbox has everything. The reset is part of the login and often its weakest one."}
  - {front: "Stealing the session", back: "Malware copies the cookies from the browser. Then no password is needed at all."}
:::

None of these has anything to do with "at least one special character". That's why the official advice today is different from ten years ago: **long instead of complicated**, no forced change every 90 days, but a check against lists of stolen passwords.

## Storing passwords, that is, not storing them

Assume that your database will be stolen some day. What does the thief find?

:::slides
title: The same password, stored in four ways
nodes:
  p: user 0,1.5 "sunshine7"
  d: db 5.4,1.5 Database
  t: crowd 10.8,1.5 Thief
frames:
  - title: "In plain text"
    text: The thief reads it and tries it out on your users' email accounts. Unforgivable.
    links: ["p -> d: sunshine7", "d ~> t: sunshine7"]
    hot: [d]
  - title: "Hashed quickly"
    text: "A quick calculation such as SHA-256 can't be reversed. But a graphics card tries out billions a second. \"sunshine7\" falls in an instant."
    links: ["p -> d: 9f2c…", "d ~> t: guessed"]
    hot: [d]
  - title: "With salt"
    text: "Each user gets a random addition. Equal passwords now look different, and tables calculated in advance are worthless. Each one has to be guessed individually."
    links: ["p -> d: salt + hash", "d -> t: one by one"]
  - title: "Slow and with salt"
    text: "Argon2id deliberately takes a noticeable amount of time and a lot of memory. You don't notice it at login. The thief needs years instead of minutes."
    links: ["p ~> d: Argon2id", "d ..> t: far too expensive"]
:::

:::quiz
questions:
  - q: "Why is a *slow* method better for passwords?"
    options: ["It's more accurate", "It uses less memory", "Slow methods can't be calculated", "You calculate once per login, and an attacker has to do so for every attempt"]
    answer: 4
    why: "The effort hits the two sides unequally. A tenth of a second is nothing for you, and with billions of attempts it's a wall."
  - q: "A site can send you your old password by email. What does that tell you?"
    options: ["It has stored the password in a readable form", "Good service", "It uses Argon2id", "Nothing"]
    answer: 1
    why: "With a hash, even the operator can't know the password. The only right thing is a link for setting a new one."
:::

## The key that can't be handed over

A code by text message is better than nothing. But a user can type it into a fake page, just like the password.

**Passkeys** solve this from the ground up. When registering, your device creates a pair of keys. The secret half **never leaves the device**. The site gets only the public half.

:::order
prompt: How does signing in with a passkey work?
items:
  - The site sends a random number
  - "The browser checks for which address the key is valid"
  - You unlock it with your finger, face or PIN
  - The device signs the random number with the secret key
  - The site checks the signature with the public key
why: "The second step is the clever one. On a fake address, the browser finds no key. The user *can't* fall for it, however tired they are. And if the site's database is stolen, there are only public keys in it."
:::

:::note
kind: tip
title: The chain is as strong as the back door
text: "The best passkey is no use if \"device lost?\" leads to a text message with six digits. Think about recovery at the same time: a second device, printed emergency codes, or a waiting period with a warning to all known addresses."
:::

## "Sign in with …"

Mia wants to log in to your shop with her Google account. You must never see her Google password. How do you find out that it's her?

:::slides
title: Four trips between three parties
nodes:
  m: client 0,1.5 Mia's browser
  s: server 8.6,0 Your shop
  g: lock 8.6,3 Google
frames:
  - title: "Off you go"
    text: The shop sends Mia to Google, with a note saying who's asking and where she's to come back to.
    links: ["s -> m: go to Google", "m ~> g: I'd like to go to the shop"]
  - title: "She identifies herself there"
    text: Mia logs in at Google. The shop doesn't see any of it.
    links: ["m ~> g: it's me"]
  - title: "Back with a voucher"
    text: "Google sends her back with a short-lived code. By itself, it's worthless."
    links: ["g -> m: code", "m ~> s: code"]
  - title: "Exchange it"
    text: The shop exchanges the code **directly** with Google for a signed ID card, "This is Mia, verified". Now it creates its own session.
    links: ["s ~> g: code + proof", "g ~> s: ID card"]
:::

Why the detour via the code? Because everything that passes through the browser can be seen by others: in the history, in logs, by extensions. The valuable part takes the direct route. An additional proof, called **PKCE**, makes sure that a stolen code is of no use to anybody else.

The general framework is called **OAuth 2**. It's about *permission*: "this app may read my calendar". The layer for *identity* on top is called **OpenID Connect**. For signing in you need the latter.

:::sort
prompt: What's the right tool?
buckets: [OpenID Connect, OAuth only, API key]
items:
  - {text: "Employees log in to all the tools with the company account", into: OpenID Connect, why: "It's about who they are. (Older company systems use SAML for this.)"}
  - {text: "An app would like to enter appointments in the user's calendar", into: OAuth only, why: "A permission, restricted to exactly that, and it can be withdrawn."}
  - {text: "A customer's script fetches a list every night", into: API key, why: "There's no person there to click on anything. Restrict it, let it expire, and make it easy to replace."}
:::

## Do it yourself?

The happy path takes a day: form, hash, cookie. The rest takes months. Lock out guessers without locking out the real owners. Don't reveal whether an address is registered. End sessions when the password is changed. Recovery, devices, email addresses that change.

There are proven libraries and services for this. Use them. What you should do yourself is **understand** them, because the most frequent weaknesses today are found where something good has been connected wrongly.

:::video
youtube_id: ZV5yTm4pT8g
title: "OAuth 2 Explained In Simple Terms"
channel: ByteByteGo
minutes: 4
why: "The four trips as an animation, with a photo-printing service as the example."
:::

:::think
prompt: |
  In a night, 200,000 logins are tried on your site, each with a different email address and from thousands of IP addresses. 1,400 succeed. What's happening, why doesn't your limit of "5 attempts per account" help, and what do you do today and next month?
answer: |
  It's a list from another leak being tried out. Each account is tried only once, with exactly the right password. So the limit per account is never reached, and the addresses are rented. 1,400 people used the same password elsewhere.

  **Today:** end the sessions of the 1,400 and require a new password for them, and inform them. Check whether anything was changed or bought. Look for what the attempts have in common, such as an unusual browser identifier, and block it. Keep an eye on the overall rate: when failed logins go up tenfold, that's an alarm of its own.

  **Next month:** check passwords against known leaks when they're set and at login. Ask for a second proof if the device is new, not every time. And offer passkeys, because with them this attack is impossible: there's nothing that could be taken from another site and tried out here.
:::
