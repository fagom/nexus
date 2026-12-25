---
title: Encryption and secrets
level: intermediate
minutes: 15
summary: Encryption doesn't make a secret disappear, only smaller. Now it's a key, and the question is who gets it.
outcomes:
  - Explain how two strangers agree on a key while others are listening
  - Say what encryption protects against, and what it doesn't
  - Keep passwords and keys out of the code, and replace them
key_points:
  - "In transit: TLS everywhere, inside too. Certificates have to renew themselves."
  - Encryption on the disk protects against a stolen disk, and not against a stolen login.
  - Large data with a data key, and the data key with a main key that nobody can take out.
  - The best secret is one that expires by itself after an hour.
references:
  - {kind: article, title: How HTTPS works, url: "https://howhttps.works/", source: DNSimple, minutes: 12, why: "A comic with cats. Funny, and correct."}
  - {kind: docs, title: Secrets management cheat sheet, url: "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html", source: OWASP, minutes: 25, why: "Everything about storing, distributing and replacing secrets."}
  - {kind: article, title: Decreasing certificate lifetimes to 45 days, url: "https://letsencrypt.org/2025/12/02/from-90-to-45", source: "Let's Encrypt", minutes: 5, why: "Why certificates are living ever shorter lives, and by when you have to have automated it."}
interview:
  - q: The database is encrypted. Is the data safe?
    level: intermediate
    a: Against someone who carries off the disk or an old backup, yes. Against the most frequent cases, no. Whoever comes in through a hole in the application, or with a stolen login, gets the data decrypted, just like the application itself. For especially sensitive fields I therefore encrypt additionally in the application, with a key to which only one small service has access. Then a stolen database login isn't enough. The price is that I can hardly search in these fields.
  - q: An API key has landed in the public repository. What do you do?
    level: intermediate
    a: First of all, revoke it and create a new one, at once, because automated searchers find such keys within minutes. Deleting the commit isn't enough. Then I look in the logs to see whether it's been used, and what it was allowed to do. After that comes prevention, with a check before every commit and on the server, keys with few rights and a short life, and wherever possible no fixed keys at all, with services identifying themselves through their platform instead.
---
You put your diary in a safe. Wonderful, nobody can read it.

Where do you put the **key**? Under the doormat?

Encryption is a wonderful thing, but it never solves the problem entirely. It turns a large secret (your data) into a small one (a key). After that, everything depends on the small one.

## Agreeing while everyone listens

Two strangers want to talk secretly. But everyone can hear what they say. How do they agree on a secret word?

It sounds impossible, and it works, with mathematics that's easy in one direction and practically impossible in the other. You can imagine it with paint.

:::slides
title: The secret in the mixed paint
nodes:
  a: client 0,1.5 Mia
  o: gateway 5.4,1.5 Everybody can hear this
  b: server 10.8,1.5 Shop
frames:
  - title: "One shared colour"
    text: Both agree publicly on yellow. Anyone may know that.
    links: ["a <-> o: yellow", "o <-> b: yellow"]
  - title: "One secret colour each"
    text: Mia secretly takes red and the shop secretly takes blue. Each mixes it with the yellow and sends **the mixture**.
    links: ["a ~> o: orange", "b ~> o: green"]
  - title: "Add your own"
    text: Mia adds her red to the green. The shop adds its blue to the orange. Both now have **the same brown**.
    links: ["o ~> a: green", "o ~> b: orange"]
  - title: "The listener"
    text: They've seen yellow, orange and green. They'd have to unmix the paint to get at the brown, and nobody can do that.
    links: ["a <-> b: same brown"]
    hot: [o]
:::

It's called **Diffie-Hellman**, and it happens every time you open a page. With the shared secret, everything is then encrypted with a fast method (usually AES), which uses the same key on both sides.

One question remains: *is that really the shop?* Perhaps Mia has mixed her paint with an impostor. That's what the **certificate** is for. An authority known to the browser has confirmed: "This key belongs to shop.example."

:::quiz
questions:
  - q: "The padlock in the browser is closed. What does it tell you?"
    options: ["The connection is encrypted, and you're really talking to this address", "The site is honest", "The site has been checked for viruses", "Your data is stored safely"]
    answer: 1
    why: "Crooks have certificates too, for *their* address. The padlock says nothing about whether you can trust the person at the other end."
:::

Certificates expire on purpose, so that a stolen one doesn't do harm for ever. The terms are getting shorter and shorter: the industry has decided to go down to 47 days by 2029. Whoever still renews them by hand will forget one. **Automate it**, and set an alarm in case the automation fails.

## Against whom?

"Is it encrypted?" is the wrong question. The right one is: **who can still read it?**

:::cards
title: Does encryption on the disk help here?
items:
  - {front: "Someone steals a disk from the data centre.", back: "**Yes.** That's exactly what it's for."}
  - {front: "A backup is left openly accessible in storage.", back: "**It depends.** If the provider decrypts it automatically for everybody who's allowed to fetch it, then no."}
  - {front: "Someone gets in through a hole in your application.", back: "**No.** The application gets everything decrypted, and with it the intruder."}
  - {front: "An administrator looks at the data out of curiosity.", back: "**No.** They're logged in like the application. Here, encryption within the application helps, plus a log that they can't delete."}
:::

:::compare
title: Three layers, each against someone else
tabs:
  - label: In transit
    text: |
      TLS, between all the parties involved.

      **Against** eavesdroppers on the network. Inside the data centre too, because that's where an intruder starts looking around.
  - label: At rest
    text: |
      Disk, backups, storage. A switch at every cloud provider today.

      **Against** stolen hardware. Turn it on, but don't regard it as a solution.
  - label: In the application
    text: |
      Individual fields, such as tax numbers, are encrypted before they get into the database.

      **Against** people with access to the database. The price is that you can't search or sort by them.
:::

## A key for the keys

With what do you encrypt a million files? If all have the same key and it gets out, everything's open. And if you want to change it, you have to rewrite a million files.

That's why you use two layers. It's called **envelope encryption**.

:::diagram
title: The letter in the envelope
nodes:
  h: lock 0,1.5 Main key | never leaves the vault
  k: doc 5,1.5 Data key | encrypted, next to the file
  d: blob 10.4,1.5 File | encrypted
links: ["h -> k: encrypts", "k -> d: encrypts"]
caption: "Each file has a data key of its own. To read it, you ask the vault to open the data key. If you change the main key, only the small keys have to be rewritten and not the files."
:::

The vault is a service such as AWS KMS. Its main keys can't be taken out, not even by you. You can only ask it, and **every request is logged**. So you can see who opened what and when.

## Where do the passwords go?

Your program needs the database's password. The worst place is the code. It gets copied onto every laptop, stays in the history for ever and is public by mistake one day.

:::order
prompt: Places for a secret, from bad to good
items:
  - In the code
  - In a file that's sent around by chat
  - As an environment variable, entered by hand
  - In a vault from which the program fetches it at the start
  - "Not at all: the platform vouches for the program, and it gets access for one hour"
why: "The last one exists at every large cloud provider, and between GitHub and the clouds too. A secret that doesn't exist can't be stolen, and nobody has to replace it."
:::

:::note
kind: warning
title: Something has slipped out
text: "A key has been pushed to a public repository. The first step is **revoke**, not \"quickly delete the commit\". Automated searchers find such keys within minutes. And then comes the question of whether it's been used. Practise replacing it *beforehand*. If nobody knows which services will stop when this key is revoked, you'll be hesitating at the worst possible moment."
:::

To replace something without interruption, two keys must be valid at the same time for a while: create the new one, distribute it, wait until nobody uses the old one any more, and only then switch it off.

:::sort
prompt: What do you use here?
buckets: [Encrypt, Hash, Neither]
items:
  - {text: "Users' passwords", into: Hash, why: "You never need them back. A slow hash, as in the last but one lesson."}
  - {text: "Bank details for direct debits", into: Encrypt, why: "You have to be able to read them again."}
  - {text: "Checking whether a file was damaged in transit", into: Hash, why: "A fingerprint is enough."}
  - {text: "Credit card numbers that you don't really need", into: Neither, why: "Don't store them. Let the payment provider do it and keep only their token. What you don't have, nobody can steal from you."}
:::

:::video
youtube_id: j9QmMEWmcfo
title: "SSL, TLS, HTTPS Explained"
channel: ByteByteGo
minutes: 5
why: "The handshake step by step, and what version 1.3 has made shorter."
:::

:::think
prompt: |
  A health start-up writes in its brochure: "All data is stored with AES-256 encryption." A hospital asks who can read the patients' data. What's the honest answer, and what would you change so that you can give a better one?
answer: |
  The honest answer is probably: "All our servers, everybody with access to the database, everybody who can deploy code, and indirectly our cloud provider." The encryption on the disk protects against a stolen disk, and that's the least likely case.

  To be able to say more, reduce the number of those who can read it. Encrypt the medical fields in the application, with a separate data key for each hospital, whose main key is in a vault. Only one small service is allowed to decrypt, and each time it's logged who wanted to see which patient. Then a copy of the database is worthless, and a curious employee leaves a trace.

  For large customers, you can go a step further. The hospital keeps the main key in its own vault. If it withdraws the permission, nobody can read anything any more, you included. That's a real promise.

  But say what it costs: searching within these fields hardly works any more, and if the key's lost, the data's gone for good. So a tested safeguard for the keys belongs to it.
:::
