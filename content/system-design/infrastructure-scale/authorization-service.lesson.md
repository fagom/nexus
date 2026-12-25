---
title: Permissions for billions of things
level: staff
minutes: 15
summary: '"May Mia open this document?" The question is asked before every single click, worldwide. Google answers it with one system for everything, and its idea has become a standard.'
outcomes:
  - Express permissions as relationships
  - Explain why a cached permission can be dangerous
  - Combine search and permissions sensibly
key_points:
  - Permissions are relationships, "Mia is a member of this group", "this folder belongs to that team".
  - From a few stored relationships and a few rules, all the answers can be derived.
  - After a withdrawal, an old answer is a security hole. A token along with the content prevents that.
  - A search first suggests, and then every hit is checked.
references:
  - {kind: paper, title: "Zanzibar: Google's consistent, global authorization system", url: "https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/", source: Google, minutes: 45, why: "The paper of 2019 that several open-source projects go back to. The example of the \"new enemy\" is worth it alone."}
  - {kind: docs, title: Google Zanzibar explained, url: "https://authzed.com/docs/spicedb/concepts/zanzibar", source: AuthZed, minutes: 12, why: "A friendly introduction from the makers of SpiceDB, one of the open implementations."}
  - {kind: docs, title: Authorization concepts, url: "https://openfga.dev/docs/authorization-concepts", source: OpenFGA, minutes: 12, why: "Compares roles, attributes and relationships, with examples to try out."}
interview:
  - q: Why not simply cache all decisions?
    level: staff
    a: Because a withdrawal has to take effect. If I remove someone from a folder and then put something confidential in it, an old "yes" from the cache would show them the new content. So each answer in the cache is tied to a state of the data, and when saving the content, the application remembers a token for the state at that moment. Later checks have to be at least as fresh. For content that hasn't changed in a long time, an older answer is fine, and that covers nearly all the requests.
  - q: How do you introduce such a system without breaking access?
    level: staff
    a: In parallel. First, all existing permissions are copied into the new system, and new changes are written to both. Then for every check, both are asked, but only the old one decides, and differences are logged. They nearly always reveal undocumented special rules. When there haven't been any for weeks, the new one decides for a small share, with a way back. The old one is only switched off at the end.
---
Mia shares a folder with the team "Marketing". In it there's a document. Ben is in the team "Social media", which belongs to Marketing.

May Ben read the document?

You'll say: "Yes, of course." But look at what you've just done. You went from the document to the folder, from the folder to the team, from the team to the sub-team, and there you found Ben. **Four steps for one "yes".** And a large system has to do that before every click, for billions of things.

## Everything is a relationship

In 2019, Google described how it does it for Drive, YouTube, Photos, Calendar and others with a single system called **Zanzibar**. Only small sentences are stored:

- `document:budget` has as *parent* `folder:q3`
- `folder:q3` has as *reader* `team:marketing, members`
- `team:marketing` has as *member* `team:social, members`
- `team:social` has as *member* `ben`

Always the same shape: **thing – relationship – who**. "Who" can be a person or again a group.

In addition, there are a few rules for each kind of thing: *"Whoever may write may also read." "Whoever may read a folder may read what's in it."*

:::slides
title: May Ben read the budget?
nodes:
  d: doc 0,1.5 Budget
  f: doc 3.6,1.5 Folder Q3
  m: crowd 7.2,1.5 Marketing
  s: crowd 10.8,1.5 Social media
  b: user 14,1.5 Ben
frames:
  - title: "Directly?"
    text: Is Ben himself on the document's list? No.
    links: ["d ..> b: no"]
  - title: "By way of the folder"
    text: The rule says that folder readers may read the document. So the question becomes "may Ben read folder Q3?"
    links: ["d ~> f: parent"]
  - title: "By way of the team"
    text: The members of Marketing may read the folder. So "is Ben in Marketing?"
    links: ["d -> f", "f ~> m: reader"]
  - title: "Found"
    text: Marketing contains Social media, and Ben's in there. Answer, yes.
    links: ["d -> f", "f -> m", "m ~> s: member", "s ~> b: member"]
:::

If Ben leaves the social-media team, **one** sentence is deleted, and he's lost access to all the thousands of documents at once. Nobody has to go through lists.

:::compare
title: Three ways of thinking about permissions
tabs:
  - label: Roles
    text: |
      "Mia is an admin."

      Simple and sufficient for many programs. But "admin **of what**?" can only be expressed with more and more roles.
  - label: Attributes
    text: |
      "Whoever works in the same department and it's during office hours."

      Flexible with conditions. Hard to answer: "Who has access to this at all?"
  - label: Relationships
    text: |
      "Ben is a member of the team that may read the folder."

      Made for sharing and nesting. Both directions can be queried.
:::

:::quiz
questions:
  - q: "A program has three roles and 40 users. Does it need such a system?"
    options: ["Yes, for safety", "No, a `role` column and a function that checks are enough", "Only with more than 41 users", "Always"]
    answer: 2
    why: "It becomes worth it when users share things **with each other**, when groups are nested or when several products are to use the same permissions."
:::

## The new enemy

Now it becomes subtle. Speed comes from caching. But old answers are different here from those in a feed.

Mia removes Ben from the folder, because he's going to a competitor. **After that** she puts the salary list in it. A server that hasn't heard of the change yet still says "Ben? Yes, may read." And Ben is reading the salaries.

In the paper, this is called the *new enemy problem*. The answer:

:::order
prompt: "How do you prevent it?"
items:
  - "Mia removes Ben. The system gives this state a number."
  - "Mia saves the salary list."
  - "The application gets a token with the current state, and saves it along with the document."
  - "Ben asks. The check is told, \"at least as fresh as this token\"."
  - "A server that's further behind fetches what's missing, and says no."
why: "The elegant thing is that nobody has to have the very latest state. It only has to be **fresh enough for this content**. For a document from last year, a slightly older answer is right, and that comes from the cache in under 10 ms."
:::

## Fast enough for every click

A page with 50 files means 50 checks. The user is waiting for all of them.

:::cards
title: What makes it quick
items:
  - {front: "Several paths at the same time", back: "Direct, by way of the folder, by way of the team: ask all of them in parallel. The first \"yes\" ends the search."}
  - {front: "A group with 40,000 people in 12 levels", back: "Going through it each time would be too slow. For such groups, the flattened list is calculated beforehand and updated with each change."}
  - {front: "A thousand people open the same announcement", back: "The same intermediate questions. They're combined, and the result is kept for a few seconds."}
  - {front: "One server hangs", back: "Send a second request, as in the lesson on the long tail. The checks only read, so it does no harm."}
:::

At Google, that's over ten million checks a second, for more than two trillion stored sentences, and 95% are answered in under 10 ms.

## The search is the hard part

"Show me all documents containing *budget*, **that I may see**."

:::sort
prompt: How many hits are there, and how many may Mia see? Which way is right?
buckets: [Search first then check, Permitted ones first then search]
items:
  - {text: "Search finds 200, and Mia may see most of them", into: Search first then check, why: "Fetch 60 hits, check them all at the same time, show 20."}
  - {text: "Search finds 5 million, and Mia may see 12", into: Permitted ones first then search, why: "Otherwise you'd check hundreds of thousands and find almost nothing."}
  - {text: "An external partner who has been given access to exactly one project", into: Permitted ones first then search, why: "Their world is tiny. Search only within that project."}
:::

In practice people mix the two. The search index roughly knows who may see what (team, organisation), possibly a little out of date. It makes a **suggestion**. And before anything's displayed, every single hit goes through the precise check. That one has the last word.

:::note
kind: warning
title: And if the system is down?
text: "Then nobody can open anything. That's right, since \"when in doubt, yes\" would be a disaster. But that means this service must be **more reliable than everything that depends on it**. Google reports an availability of over 99.999% for three years. Whoever centralises permissions also centralises the risk. For a medium-sized company, a library with the same idea in its own database is often the better way."
:::

:::think
prompt: |
  In your company, seven products each have their own permission code. A security check finds that former employees still have access in three of them. The boss wants a central system "by the summer". What do you do first?
answer: |
  First the acute problem, and that isn't an architecture question. People who've left mustn't get in **at all**. That's solved at the login: all seven products use the same sign-in, and if an account is blocked there, all sessions end. That's possible in weeks and closes the hole that the check found.

  Then the permissions in earnest. Before building, collect how the seven work today. You'll find that three of them have simple roles, two have shared folders and one has a rule that only one person can explain. The simple ones don't need a big system. A central one is worth it for those with sharing and groups.

  Begin with one product, and run it in parallel: the old one decides, and the new one calculates along. The differences are the most valuable result, because they show permissions that nobody knew about. Some are mistakes in the new system, and many are mistakes in the old.

  Tell the boss: "By summer, nobody who's left will have access any more, and one product will be running on the new system." That's honest. Seven at once by summer would mean having seven products with uncertain permissions, precisely when everybody believes that it's now safe.
:::
