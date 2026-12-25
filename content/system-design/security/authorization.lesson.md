---
title: Authorization
level: intermediate
minutes: 14
summary: You're Mia. But may you see invoice 10,413? The most common security hole on the web is a question that nobody asked.
outcomes:
  - Prevent access to other people's data at the right place
  - Choose between roles, attributes and relationships
  - Explain what a permission check needs in a large system
key_points:
  - Logged in doesn't mean allowed. Check each individual object, every time, on the server.
  - Hiding a button isn't protection.
  - Roles for simple cases, relationships as soon as people share things with each other.
  - When in doubt, no. Whoever forgets a rule should lock people out and not let them in.
references:
  - {kind: article, title: "A01: broken access control", url: "https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/", source: OWASP Top 10, minutes: 10, why: "First place among the web's security problems, with typical examples."}
  - {kind: docs, title: Authorization cheat sheet, url: "https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html", source: OWASP, minutes: 15, why: "Practical rules for checking and testing."}
  - {kind: paper, title: "Zanzibar: Google's consistent, global authorization system", url: "https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/", source: Google, minutes: 45, why: "The model behind sharing in Drive, YouTube and others. The first four pages are enough for the idea."}
interview:
  - q: What's an IDOR, and how do you prevent it systematically?
    level: intermediate
    a: Someone changes an ID in the address and gets another person's object, because the server only checks whether they're logged in. I prevent it by making the owner part of the query, so not "invoice 7" but "invoice 7 belonging to this customer". Better still, there's one central place through which all accesses run and that says no by default. In a multi-tenant system, the database can enforce it as well with row-level security. And automatic tests try out for every endpoint whether user A gets anything of user B's.
  - q: Roles or relationships?
    level: advanced
    a: Roles fit if permissions depend on the job and apply to everything, such as "accounts may see invoices". As soon as users share individual things, "Ben may edit this one folder", roles explode, because I'd need one for each folder. Then I model relationships, so that Ben is an editor of folder 5, document 9 is in folder 5, and permission follows from that chain. Many systems have both, roles for employees and relationships for content.
---
A hotel. At reception they check your ID and give you a room card. Authenticated.

You go up to the third floor and hold your card against the door of room 312. Yours is 214. **It opens.**

Every card opens every room. The hotel has checked who you are, and forgotten to check **what you may do**.

It sounds absurd. On the web, it's the number one security problem.

## One digit further

Mia opens her invoice: `/invoices/10412`. She's curious and types in `10413`.

```python
# Dangerous: checks whether anybody is logged in
@app.get("/invoices/{id}")
def invoice(id, user=Depends(logged_in)):
    return db.one("SELECT * FROM invoices WHERE id = %s", id)

# Right: the owner is part of the question
@app.get("/invoices/{id}")
def invoice(id, user=Depends(logged_in)):
    row = db.one("SELECT * FROM invoices WHERE id = %s AND customer_id = %s", id, user.id)
    if row is None:
        raise NotFound()
    return row
```

The difference is half a line. Everybody understands it. And it's forgotten anyway, because an app has hundreds of such places, and **one** is enough.

:::quiz
questions:
  - q: "In the second version, someone who isn't allowed gets \"not found\" instead of \"forbidden\". Why?"
    options: ["It's a mistake", "It's faster", "\"Forbidden\" would reveal that invoice 10413 exists", "404 is more polite"]
    answer: 3
    why: "Sometimes the mere existence is information. For things that the user knows about anyway, an honest \"forbidden\" is kinder."
  - q: "In the interface, the \"Delete\" button is only shown to administrators. Is that enough?"
    options: ["Yes, others can't press it", "No, anyone can send the request without the button", "Yes, if the button is well hidden", "Only on mobiles"]
    answer: 2
    why: "The interface runs on the user's device and belongs to them. Hiding things is good service, but only the server protects."
:::

## Three ways of writing rules

:::compare
title: What does the permission depend on?
tabs:
  - label: On the role
    text: |
      *"Accounts may see invoices."*

      Everybody has one or more roles, and each role has permissions. It's called **RBAC**. Easy to understand and to audit.

      **It gets stuck on** individual cases: "accounts, but only for the north region, and only until June".
  - label: On attributes
    text: |
      *"Doctors may see files of patients on their ward during their shift."*

      A rule calculates from attributes of person, object and situation. It's called **ABAC**.

      **It gets stuck on** the question "who can see this file at the moment?", because you'd have to try out all the rules.
  - label: On relationships
    text: |
      *"Ben is an editor of the folder that this document is in."*

      Permission follows from connections. It's called **ReBAC**, and it's how sharing works in Google Drive.

      **It gets stuck on** time and circumstances, which aren't relationships.
:::

:::sort
prompt: Which one fits best?
buckets: [Roles, Attributes, Relationships]
items:
  - {text: "Only support may reset passwords", into: Roles, why: "It depends on the job and applies to everybody alike."}
  - {text: "Ben shares one folder with Mia", into: Relationships, why: "A connection between a person and a thing."}
  - {text: "Payouts over 10,000 only from the office network and in business hours", into: Attributes, why: "Amount, place and time decide."}
  - {text: "Everyone in the team sees all the boards of the team", into: Relationships, why: "Mia is in the team, the board belongs to the team."}
:::

## Permission through a chain

Why do relationships beat roles as soon as people share things? Follow the chain.

:::slides
title: May Mia read the document?
nodes:
  m: user 0,1.5 Mia
  g: crowd 3.8,1.5 Design team
  f: doc 7.6,1.5 Folder "2027"
  d: doc 11.4,1.5 Document
frames:
  - title: "Three simple facts"
    text: Nobody has ever noted "Mia may read this document". What's stored are only three small facts.
    links: ["m -> g: member", "g -> f: may read", "d -> f: lies in"]
  - title: "The question"
    text: "\"May Mia read it?\" The system follows the chain: document, folder, team, Mia. Yes."
    links: ["m ~> g", "g ~> f", "f ~> d"]
  - title: "One change"
    text: Mia leaves the team. One fact is deleted, and with it access to thousands of documents is gone. Nobody has to search for them.
    links: ["g -> f: may read", "d -> f: lies in"]
    hot: [m]
:::

Google has built one single service for this, named **Zanzibar**, for Drive, Calendar, YouTube and others. According to the paper, it stored trillions of such facts and answered millions of questions a second. There are open-source descendants, such as SpiceDB and OpenFGA. A lesson later in this track takes a closer look at how it works.

## The place where the check is done

If every developer has to remember the check in each function, someone will forget it. So make it **hard to forget**.

:::order
prompt: Several nets, one behind the other. In which order does a request meet them?
items:
  - "Entrance: is this person logged in at all?"
  - "Endpoint: may this role use this function at all?"
  - "Object: may they do this with **this** invoice?"
  - "Database: only release rows of this customer at all"
why: "The third is the one that's missing most often. The fourth, in PostgreSQL called row-level security, catches it if somebody forgets it nevertheless."
:::

And two principles that cost nothing:

**When in doubt, no.** If there's no rule, access is refused. Then a forgotten rule leads to a complaint and not to a data leak.

**As little as possible.** The service that creates invoices doesn't need permission to delete users. If it's taken over, what counts is what it *can* do.

:::note
kind: warning
title: Helpers with your rights
text: "An AI agent that works for Mia should be allowed at most what Mia is allowed, and usually less. If it has a master key \"to make things simpler\", an instruction smuggled in through an email is enough to fetch other people's data. Let it act **on Mia's behalf** and have the check done in the same place as for people."
:::

:::cards
title: Where the check is forgotten
items:
  - {front: "The list is filtered, but the export button isn't.", back: "The same data, a different way. Every way needs the check."}
  - {front: "The search shows titles of documents that you may not open.", back: "Titles alone can reveal a lot, such as \"Dismissals Q3\". The search has to filter before it displays."}
  - {front: "Someone leaves the company. Their session is valid for another 30 days.", back: "When a permission is withdrawn, its effect must arrive quickly. Decide how quickly and measure it."}
  - {front: "`PATCH /me` with `{\"role\": \"admin\"}`", back: "The server takes over all the fields it's sent. List explicitly what may be changed."}
:::

:::think
prompt: |
  You're taking over an app for doctors' surgeries. 300 endpoints, 400 surgeries, one shared database. You suspect that the check is missing somewhere. How do you find the gaps, and how do you make sure that it stays that way?
answer: |
  **Finding:** have a machine try it out. Create two test surgeries, each with its own data. Record all the requests of a user of surgery A. Then send each one again with the login of surgery B. Every answer that contains data is a hole. For 300 endpoints that's an afternoon of programming, and it finds more than weeks of reading.

  **An immediate net:** row-level security in the database. Each connection says which surgery it's working for, and the database releases only its rows, whatever the code has forgotten. Every table needs the surgery as a column for that. Careful with connection pools: the surgery has to be set anew for every request.

  **Keeping it that way:** the test from the first step runs with every change, and it fails if there's a new endpoint without an expected result. This turns "remember it" into "you can't get past it". And since this is patient data, find out together with those responsible whether any access has already taken place. The logs will tell you, and there may be a duty to report it.
:::
