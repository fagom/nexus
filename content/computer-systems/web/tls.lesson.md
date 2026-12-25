---
title: What the padlock means
level: intermediate
minutes: 13
summary: TLS answers two questions, whether anybody's listening and who's at the other end. The second one is harder, and most outages come from it.
outcomes:
  - Follow the TLS 1.3 handshake
  - Explain what a certificate proves and what it doesn't
  - Find the typical certificate faults
key_points:
  - Encryption without knowing who's there is worthless. That's what the certificate is for.
  - Two sides agree on a common key over an open line, and nobody listening can work it out.
  - A certificate proves that a name belongs to a key, not that the owner is honest.
  - Renewal has to be automatic. Lifetimes are getting shorter and shorter.
references:
  - {kind: video, title: TLS Handshake Explained, url: "https://www.youtube.com/watch?v=86cQJ0MMses", source: Computerphile, minutes: 17, why: "The clearest explanation of the handshake, with pen and paper."}
  - {kind: article, title: The Illustrated TLS 1.3 Connection, url: "https://tls13.xargs.org/", source: Michael Driscoll, minutes: 66, why: "Every single byte of a connection, explained by clicking on it."}
  - {kind: article, title: How Let's Encrypt works, url: "https://letsencrypt.org/how-it-works/", source: Let's Encrypt, minutes: 3, why: "How a machine proves that a domain belongs to you."}
  - {kind: article, title: State of the post-quantum Internet in 2025, url: "https://blog.cloudflare.com/pq-2025/", source: Cloudflare, why: "Why a large part of web traffic already uses a new kind of key exchange."}
interview:
  - q: How does the browser know that it's really talking to my bank?
    level: intermediate
    a: The server sends a certificate that links the name to a public key, signed by a certificate authority that the browser trusts. The browser checks the signature chain, the name and the validity period. The server also signs part of the handshake with its private key, which proves that it doesn't just have a copy of the certificate.
  - q: What is forward secrecy?
    level: advanced
    a: Each connection gets its own temporary key, which is thrown away afterwards. If somebody records the traffic today and steals the server's private key next year, they still can't read it. In TLS 1.3 that's always the case.
---
You want to whisper a secret to someone, but you're wearing a blindfold. You can whisper as quietly as you like. If it isn't the person you think it is, it's all been for nothing.

That's why TLS has two jobs. **Nobody can listen in** is the well-known one. **You know who's there** is the more important one.

## An agreement in public

How do two strangers agree on a secret, when everybody can listen? With a wonderful trick, **Diffie-Hellman**. Think of paint:

:::slides
title: Mixing paint
nodes:
  a: client 0,1.6 Browser | secret red
  b: server 10,1.6 Server | secret blue
  e: user 5,3.6 Someone listening
frames:
  - title: Everyone knows yellow
    text: "Both begin with the same, publicly known colour. And both think of a secret one of their own."
    links: ["a <-> b: yellow"]
  - title: Swapping mixtures
    text: "The browser mixes yellow with its red, and sends the orange. The server sends its green. Whoever listens sees both, but paint can't be unmixed."
    links: ["a ~> b: orange", "b ~> a: green"]
    hot: [e]
  - title: The same colour
    text: "Both now add their own secret to the mixture they've received. Yellow plus red plus blue is the same on both sides. The listener can't make it."
    hot: [a, b]
:::

In reality it isn't paint but calculations on elliptic curves. The common secret is then used to encrypt everything, with an ordinary, very fast method.

What the trick **doesn't** solve is who was mixing. Someone in the middle could mix with both sides, and pass everything on. This is where the certificate comes in.

## The certificate

It says: "The public key X belongs to the name `shop.example.com`." And it's **signed** by a certificate authority (CA). Your browser has a list of around a hundred it trusts.

Usually there's one in between:

:::cards
title: The chain
items:
  - {front: "Root", back: "In your browser or operating system. Its key lies in a safe and is hardly ever used."}
  - {front: "Intermediate", back: "Signed by the root. Signs the daily business. **Your server has to send it as well.**"}
  - {front: "Your certificate", back: "Signed by the intermediate. Contains your names and your public key."}
:::

What does it prove? That whoever has the private key **controls this domain**. Nothing more. `paypa1-secure.com` has a perfectly valid padlock too. It means that nobody's listening in on your conversation with the fraudster.

## The handshake in TLS 1.3

:::order
prompt: What happens after the TCP handshake?
items:
  - "The browser sends its half of the key, and the name it wants to reach"
  - "The server sends its half. From here on everything's encrypted"
  - "The server sends its certificate and a signature made with its private key"
  - "The browser checks the chain, name, date and signature"
  - "The browser confirms, and sends the first request along with it"
why: One round trip. TLS 1.2 needed two. The signature is the proof that the server doesn't just have a copy of the certificate, but the key that goes with it.
:::

If you come back later, it goes even faster: both remember something, and the browser can send data along with its very first message (0-RTT). That has a catch. Somebody could record this first message and **send it again**. So only for requests that change nothing.

:::note
kind: insight
title: Recorded today, read tomorrow
text: |
  A sufficiently large quantum computer could undo the paint mixing. It doesn't exist yet. But traffic can be recorded today. So browsers and large providers have switched to a **hybrid** method (X25519MLKEM768), which combines the old with a new, quantum-safe one. If you use up-to-date libraries, you probably already have it without having noticed.
:::

## When it goes wrong

It's hardly ever the mathematics. It's these four:

:::compare
tabs:
  - label: Expired
    text: |
      The classic, and it's hit the biggest companies. Certificates from Let's Encrypt are valid for 90 days, and the maximum for all of them is being cut in steps, down to 47 days in 2029. By hand it's hopeless. **Automate it**, and set up an alarm for "less than two weeks" that doesn't depend on the automation.
  - label: Wrong name
    text: |
      The certificate is for `example.com`, and you call `www.example.com`. Every name has to be in it. `*.example.com` covers one level: `shop.example.com` yes, `a.shop.example.com` no, and `example.com` itself no either.
  - label: Incomplete chain
    text: |
      The server forgets the intermediate certificate. Browsers can often fetch it themselves, and `curl`, Java or a phone app can't. "It works in Chrome, but not in the app" is nearly always this.
  - label: Wrong time
    text: |
      The device's clock is in 2019. From its point of view, every certificate is from the future. Happens with devices that have a flat battery.
:::

To check it: `openssl s_client -connect shop.example.com:443 -servername shop.example.com`. The `-servername` matters, since many names share one address, and the server chooses the certificate by that.

:::note
kind: warning
title: "verify=False"
text: |
  Someone gets a certificate error and switches off the check. Then it works. And from now on the program talks, beautifully encrypted, to **anybody** who gets in between. Repair the chain or add your company's own root. Never switch off the check.
:::

## Inside the data centre too?

Usually TLS ends at the load balancer, and inside it goes on without. Today people want it encrypted there too, since anybody who's got in shouldn't be able to read everything. With **mTLS** both sides show a certificate, so services know who's calling. A service mesh can do that without changes to your code.

:::quiz
questions:
  - q: "What does a valid certificate for shop.example.com prove?"
    options: ["That the shop is honest", "That whoever's answering controls this domain", "That the server has no security holes", "That the data's stored encrypted"]
    answer: 2
    why: It links a name to a key. Everything else is a hope of the user's.
  - q: "It works in the browser, but your Java client reports \"unable to find valid certification path\". What's likely?"
    options: ["The server isn't sending the intermediate certificate", "Java can't do TLS", "The certificate has expired", "The port is wrong"]
    answer: 1
    why: Browsers fetch or remember missing intermediates, and most other clients don't.
  - q: "Why is a name in the first message of the handshake?"
    options: ["For the log", "To encrypt faster", "So that the CA can check it", "So that a server with many domains can choose the right certificate"]
    answer: 4
    why: It's called SNI. It's normally readable by anyone listening. Encrypted Client Hello is meant to change that.
:::

:::video
youtube_id: 86cQJ0MMses
title: TLS Handshake Explained - Computerphile
channel: Computerphile
minutes: 17
why: "The handshake on a large sheet of paper, step by step."
:::

:::think
prompt: |
  In the company network, all the HTTPS pages show a certificate from "ACME Proxy" instead of the real one, and the browser doesn't complain. How's that possible, and what does it mean?
answer: |
  The company has installed **its own root** on its computers. A proxy breaks each connection open, checks the content, for viruses for example, and encrypts it anew with a certificate that it makes on the spot. The browser trusts it because the root is in its list. That isn't a hole in TLS. Whoever decides on the list of roots decides on the trust. It means that the company can read along. And for you as a developer: tools with their own list, such as Python or Node, don't know this root and fail. The right solution is to give them the company's root, and not `verify=False`.
:::
