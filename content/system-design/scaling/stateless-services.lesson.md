---
title: Servers without a memory
level: beginner
minutes: 12
summary: Servers that remember nothing can be added, restarted and thrown away as you please. Where the memory goes instead, and what it costs there.
outcomes:
  - Recognise state that's hidden in a server
  - Choose where to keep sessions, files and jobs
  - Compare session IDs with signed tokens
key_points:
  - "The test: may I switch off any server at any time, without a user noticing?"
  - State doesn't disappear. It moves to a place that's built for it.
  - Signed tokens save a lookup, and in return you can't easily take them back.
  - Data in a server's memory is fine as long as losing it costs only time.
references:
  - {kind: article, title: "The twelve-factor app: processes", url: "https://12factor.net/processes", source: 12factor.net, minutes: 4, why: "The short, famous version of the rule. The other eleven are worth reading too."}
  - {kind: article, title: Static stability using Availability Zones, url: "https://aws.amazon.com/builders-library/static-stability-using-availability-zones/", source: Amazon Builders' Library, minutes: 20, why: "Goes a step further: systems that keep working when they can't start any new servers."}
  - {kind: article, title: Processes and shutdown, url: "https://12factor.net/disposability", source: 12factor.net, minutes: 3, why: "Why servers should start quickly and be allowed to die at any moment."}
interview:
  - q: What does "stateless" mean? A web shop has baskets, after all.
    level: beginner
    a: It doesn't mean that there's no state. It means that no application server keeps anything between two requests that would be missed if it disappeared. The basket is in a shared store such as Redis or the database, and each request brings a key to it. Then any server can answer any request, so I can add, remove and update servers freely.
  - q: Session in a store, or a signed token such as a JWT?
    level: intermediate
    a: With a session, the browser holds a meaningless ID and the server looks it up each time. That costs a lookup, and I can end a session at once. A signed token contains the information itself, so each service can check it without asking anybody. But it's valid until it expires, even if I've blocked the user. For an ordinary web app I take sessions. Between many services I use tokens that live only for minutes, together with a longer one for renewing that I can revoke.
---
Mia rings a hotline. After ten minutes she's explained her problem to someone called Ben. The line drops. She rings again and gets someone else. *"Could you tell me from the beginning what it's about?"*

Everything was in Ben's head.

With good hotlines there's a note in the system. Then it doesn't matter who picks up. **Exactly this distinguishes servers that you can multiply from those that you can't.**

## The switch-off test

There's a simple question for every service:

> Can I switch off any server at any moment, without a user noticing?

If the answer is yes, a lot becomes easy. More servers in the evening, fewer at night. Updates during the day. Broken machines are thrown away instead of repaired.

If the answer is no, something is hiding in a server that doesn't belong there. It usually crept in quite innocently.

:::cards
title: Where state hides
items:
  - {front: "The upload is saved to `/tmp/invoices` first.", back: "The next request lands on another server, which doesn't have the file. **Remedy:** shared file storage."}
  - {front: "A counter in a variable: \"at most 100 per minute\".", back: "Each of five servers counts for itself, so 500 get through. **Remedy:** count in a shared place."}
  - {front: "A job runs in the background after the response has been sent.", back: "An update restarts the server and the job is gone, without a trace. **Remedy:** a queue."}
  - {front: "A task that runs every night at 3 on the server.", back: "With five servers, it runs five times. **Remedy:** a scheduler that starts it once."}
:::

## Where does it go, then?

State doesn't disappear. It moves to where someone takes care of it.

:::diagram
title: Everyone does what they're good at
nodes:
  u: crowd 0,1.6 Users
  s: server 4.2,1.6 Servers | as many as you like
  c: cache 9.6,0 Redis | sessions
  d: db 9.6,1.6 Database | orders
  o: blob 9.6,3.2 File storage | uploads
links: ["u ~> s", "s -> c", "s -> d", "s -> o"]
caption: "The middle can grow and shrink at will. The right-hand side can't, and that's why it's in the hands of specialised systems."
:::

So you haven't solved the hard problem but gathered it in one place. That's worth a great deal, because now there are three places where you have to think carefully instead of forty.

:::sort
prompt: May this stay in the server's memory?
buckets: ["Yes", "No"]
items:
  - {text: "A copy of the price list, reloaded every minute", into: "Yes", why: "If it's lost, it's loaded again. That only costs time."}
  - {text: "An order that has just arrived and will be saved shortly", into: "No", why: "If the server dies now, the customer has paid and nobody knows."}
  - {text: "Open connections to the database", into: "Yes", why: "They can be opened again at any time."}
  - {text: "The only copy of a half-written draft", into: "No", why: "Losing it can't be made good."}
:::

The dividing line runs there: **if it's lost, does it cost time or does it cost data?** Time is allowed.

## Who's calling, please?

The most frequent state is the login. Two ways have become established.

:::slides
title: Two ways of recognising Mia
nodes:
  m: client 0,1.5 Mia
  s: server 5.2,1.5 Any server
  r: cache 10.6,1.5 Session store
frames:
  - title: "Session: the cloakroom ticket"
    text: Mia gets a random number after logging in. By itself, it means nothing.
    links: ["s -> m: ticket 8f3a", "s -> r: 8f3a = Mia"]
  - title: "Every request: have a look"
    text: Mia shows the ticket, and the server looks in the store. One extra lookup, usually under a millisecond.
    links: ["m ~> s: 8f3a", "s ~> r: who's that?"]
  - title: "Blocking: throw away the entry"
    text: Mia's laptop is stolen. The entry is deleted, and the ticket is worthless from the next request on.
    links: ["s -> r: delete 8f3a"]
  - title: "Token: the signed pass"
    text: "The alternative: \"This is Mia, valid until 12:15\", with a signature. The server only has to check the signature. No store is needed."
    links: ["m ~> s: signed pass"]
  - title: "Blocking: a problem"
    text: The pass is genuine, even if the laptop's been stolen. It's valid until it expires.
    links: ["m ~> s: still valid"]
    hot: [s]
:::

:::quiz
questions:
  - q: "An employee is dismissed and must be locked out immediately. What's more suitable?"
    options: ["A signed token that's valid for 24 hours", "Both equally", "A session in a store", "Neither"]
    answer: 3
    why: "Delete the entry and you're done. With the token you'd need a blocklist that every server consults, and then you've got a store again."
  - q: "Why do people use signed tokens anyway?"
    options: ["Many services can check them without all asking one central place", "They're always safer", "They're shorter", "They never expire"]
    answer: 1
    why: "With forty services and thousands of requests a second, a central session store becomes a bottleneck and a shared point of failure. Short validity limits the disadvantage."
:::

## Isn't there an exception?

Yes, several. **Sticky sessions** tell the load balancer to send Mia to the same server every time. It's a quick bandage for old programs. But the switch-off test fails: if that server goes, her basket goes too.

And some services keep state on purpose, because it's the point of them: games with a running match, chats with open connections, databases. Then you need a plan for what happens when one of them fails. In a chat, the app simply connects again and fetches what it's missed. That's a good plan. *"It won't happen"* is not one.

:::note
kind: tip
title: Switch one off
text: "Don't rely on reviews to find hidden state. In a test environment, run at least two servers and restart one of them at random during the tests. Anything that lived only there shows up by itself."
:::

:::think
prompt: |
  A service creates PDF reports. The user clicks, the server calculates for two minutes in the background, puts the file on its own disk, and the page asks every 5 seconds whether it's ready. It has run well on one server for years. Now there are to be three. What breaks, and what do you change?
answer: |
  Three things break. The question "is it ready?" lands on another server two times out of three, and that one knows nothing of the report. The download has the same problem with the file. And an update during the calculation loses the job.

  The change: when the user clicks, write a job with a number and the status "waiting" to the database, and put the number in a queue. Any server, or a separate worker, picks it up, creates the PDF, puts it into shared file storage and sets the status to "ready". Now every server can answer the question, because it reads from the database. If a worker dies in the middle, the queue hands the job to another after a while. It should therefore not matter if a report is created twice.

  A nice side effect is that the calculation no longer takes power from the web servers, and you can add workers independently of them.
:::
