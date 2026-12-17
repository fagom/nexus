## 1
### Alice is logged in. So what?

You run a document app for companies. Alice, who works at Acme, is signed in: her session is valid and there is no doubt it is her. She sends:

```http
PATCH /documents/42
{ "title": "Q4 plan" }
```

**Should you do it?**

You cannot tell. You know who is asking and nothing else. To decide, you need answers to questions that have nothing to do with her password:

- Is document 42 **Acme's**, or another company's?
- If it is Acme's, is it **hers**, or shared with her?
- If it was shared, was she given **edit** or only **view**?
- Is it **locked** because legal is reviewing it?

This is **authorisation**: deciding whether *this* identity may perform *this* action on *this* object.

### Every check has three parts

That sentence has a shape worth memorising, because it structures the whole lesson:

```
        who          what         on which
can  (  alice   ,    edit    ,   document:42  )  ?
       subject      action        object
```

When you design or review any endpoint, fill in those three blanks. **A check that is missing one of them is a bug.**

### What a missing third part looks like

Here is an endpoint that has passed code review at a great many companies:

```python
@app.get("/documents/{doc_id}")
def get_document(doc_id: int, user=Depends(current_user)):
    return db.get_document(doc_id)
```

It requires login. It looks protected. Alice opens her own document at `/documents/42`, then **changes the 42 in the address bar to 43**, and is shown the salary review of a company she has never heard of.

The code checked the subject, "someone is logged in". It never looked at the object. This is called **broken object level authorisation**, or IDOR, and it sits at the top of OWASP's list of API security risks. It is extremely common because **the happy path works perfectly in every test you would naturally write.**

The fix is to involve the object:

```python
def get_document(doc_id: int, user=Depends(current_user)):
    doc = db.get_document(doc_id)
    if doc is None or not can(user, "view", doc):
        raise NotFound()
    return doc
```

(`NotFound` and not `Forbidden`: a 403 would confirm that document 43 exists.)

### "Use unguessable ids"

A natural response: make the id a UUID so that nobody can guess 43. It raises the effort and **it is not a fix.** Ids appear in shared links, emails, browser history, screenshots and API responses. Once someone has one, the question of whether they may use it is exactly as open as before.

### Multi-tenant systems raise the stakes

When one database holds many companies' data, the worst authorisation bug is not Alice reading a colleague's draft. It is **Acme reading Globex's data.** A bug of that kind can end a B2B company. So tenant isolation gets its own layer of defence: every row has a `tenant_id`, every query filters on it and, in Postgres, **row-level security** can make the database enforce it even if a query forgets:

```sql
CREATE POLICY tenant_isolation ON documents
USING (tenant_id = current_setting('app.tenant')::uuid);
```

### Reading the diagram

Alice, tagged `tenant = acme`, passes a gateway that asks "authenticated?", reaches a docs service that asks "can alice view doc:plan?" and finally a documents table with row-level security. Three different questions at three different places. Notice that the gateway's question is the weakest of the three.

### What an interviewer will push on

*"Review this endpoint"*, followed by code that loads a record by id for a logged-in user. They are waiting for you to say that any user can read any record by changing the id. Name it, fix it and suggest a test that logs in as user B and requests user A's object.

> **New words**
> - **Subject / action / object:** who is asking / what they want to do / what they want to do it to.
> - **IDOR (broken object level authorisation):** accessing another user's object by supplying its identifier.
> - **Tenant:** one customer organisation in a system shared by many.
> - **Row-level security:** database rules that restrict which rows a query can see or change.

### Check yourself

**1. An endpoint checks `if user.role == "editor"` before editing any document. What is missing?**
The object. It lets any editor edit any document, including other teams' or other tenants'.

**2. Why return 404 and not 403 for a document the caller may not see?**
A 403 confirms that the document exists, which is information they should not get.

## 2
### How the checks get written, over three years

Nobody sits down to build an insecure authorisation system. It happens gradually, and seeing how is what motivates the fix.

**Year one.** One service, one rule: you can see your own documents.

```python
if doc.owner_id != user.id:
    raise NotFound()
```

**Sharing launches.** The rule grows.

```python
if doc.owner_id != user.id and user.id not in doc.shared_with:
    raise NotFound()
```

**Teams launch. Then admins.**

```python
if (doc.owner_id != user.id
        and user.id not in doc.shared_with
        and doc.team_id not in user.team_ids
        and user.role != "admin"):
    raise NotFound()
```

(Read the last line carefully. **`admin` of which company?** This line lets an admin at Globex read Acme's documents. It is a real kind of bug, and it is hard to see in a block like this.)

**Then there are more places.** Search needs the rule. So does the export service. So does the comments API, the PDF renderer, the mobile backend and the weekly digest email. **The rule is copied eleven times, in three languages.**

**Year three.** Legal asks: *"Contractors must no longer see documents marked confidential."*

### Now try to make that change

- Find every copy. Are there eleven, or twelve?
- Change each, correctly, in each language.
- Deploy all of them.
- **Miss one**, the digest email, and contractors receive confidential titles in their inbox every Monday.

And then the auditor asks: **"Who can currently see document 42?"** Nobody can answer, because the answer is spread over eleven pieces of code.

### Name the problems

| Problem | Symptom |
|---|---|
| **Duplication** | The same rule in many places, drifting apart |
| **Omission** | One new endpoint with no check at all. Nothing fails, nothing warns |
| **Invisibility** | Nobody can say what the policy is, only read code |
| **Untestability** | No single place to write "a contractor cannot see confidential documents" and run it |

Omission deserves emphasis, because it has an unusual property: **a missing check produces no error.** The feature works. It works for everybody, which is the bug. So the design goal is not only to write checks well, but **to make forgetting one difficult.**

### The first fix costs nothing

Before any new infrastructure: **put the rule in one function and make every path call it.**

```python
def can(user, action, doc) -> bool:
    if user.tenant_id != doc.tenant_id:
        return False
    if doc.confidential and user.is_contractor:
        return False
    if doc.owner_id == user.id:
        return True
    if action == "view":
        return user.id in doc.viewers
    if action == "edit":
        return user.id in doc.editors
    return False
```

Look at what this already gives you:

- Legal's change is **one line**, already in there
- The tenant check is **first**, and applies to everything, admins included
- **The last line is `return False`.** Anything not explicitly allowed is denied. A new action someone adds next year starts out forbidden
- It can be unit tested in milliseconds, case by case

And to fight omission, load objects through a helper that performs the check, so the convenient path is the safe one:

```python
doc = load_document(doc_id, user, action="edit")
```

with a lint rule or review rule against calling `db.get_document` directly from a handler.

### Write the negative tests

One habit is worth more than most tooling. For every resource, a test that **signs in as the wrong person**:

```python
def test_other_tenant_cannot_read(client, globex_user, acme_doc):
    res = client.as_(globex_user).get(f"/documents/{acme_doc.id}")
    assert res.status_code == 404
```

Tests that the owner can read their document will pass on a completely insecure system.

### Reading the diagram

The same boxes as before. The point to hold is what is inside the docs service box: today, a copy of the rules. Imagine five more services beside it, each with its own copy. The next step takes the copies out.

### What an interviewer will push on

*"How do you make sure a new engineer can't ship an endpoint without an authorisation check?"* Layers: deny by default in the framework, so a route must declare its policy to be reachable, a data access helper that requires a subject, row-level security for tenant isolation underneath and negative tests in CI.

> **New words**
> - **Deny by default:** refusing anything that no rule explicitly allows.
> - **Policy:** the set of rules that determine who may do what.
> - **Negative test:** a test asserting that something is refused.

### Check yourself

**1. Why is a missing authorisation check harder to notice than a wrong one?**
Nothing fails. The feature works for legitimate users in every normal test, and the problem is only that it also works for everyone else.

**2. What should the last line of a `can()` function be?**
`return False`, so that anything not explicitly allowed is denied.

## 3
### One place that knows the rules

The single `can()` function solved it for one service. But the company now has six services, in three languages, and they all need the same answers. The natural next move is to make the function **a service.**

### The split

Two jobs that used to be mixed together are pulled apart, and each gets a name:

- **Deciding**: given subject, action and object, is it allowed? This moves to a central **policy decision point**, the authorisation service.
- **Enforcing**: actually refusing the request if the answer is no. This **stays in each service**, called the policy enforcement point.

A referee and a gate steward. One knows the rules and one stands at the door.

### Follow Alice's request

```
1. Alice ──▶ docs service:   PATCH /documents/42

2. docs service ──▶ authz:   check
       subject  user:alice
       action   edit
       object   document:42

3. authz:  42 belongs to acme. alice is in acme.
           42 is in folder roadmap.
           team product can edit roadmap.
           alice is in team product.

4. authz ──▶ docs service:   allow

5. docs service performs the edit
```

The docs service's code becomes:

```python
@app.patch("/documents/{doc_id}")
def edit(doc_id, body, user=Depends(current_user)):
    if not authz.check(user, "edit", f"document:{doc_id}"):
        raise NotFound()
    return documents.update(doc_id, body)
```

**It contains no rules at all.** It asks a question and obeys the answer.

### What this buys

Go back to the problems from the previous step:

- **Legal's contractor rule** is changed once, and takes effect in all six services at once
- **"Who can see document 42?"** is a query against one system
- **The policy can be tested** on its own, as a suite of cases
- **Every decision can be logged**: who asked, for what and what the answer was. That is an audit trail
- **A new service** gets correct authorisation by making one call

You rarely build this from nothing. Open Policy Agent, SpiceDB, OpenFGA, Cedar and several commercial products exist for it.

### What it costs

Be specific, because this is where the interview follow-ups are.

**A network call on every request.** A check takes a few milliseconds, and it is on the path of almost everything. So the service must be fast, replicated across zones and, often, its answers are cached briefly. Some designs run the decision engine as a sidecar next to each service, with policies pushed to it, so that the check is a local call.

**It is now critical.** If it is down, what do services do? **They deny.** Unlike a recommendations widget, "I couldn't check, so I allowed it" is not acceptable here. That is fail closed, and it means this service's availability is your availability.

**It needs the facts.** To answer "is Alice in the team that owns the folder that holds 42?", it must know about teams and folders. So relationship data is replicated into it as it changes, typically through events, and there is a lag to think about. More on that in step 5.

### Batch your questions

A practical trap. A page listing 50 documents, each with an edit button shown or hidden, is 50 checks. Made one at a time, that is 50 round trips. Authorisation APIs offer a batch call:

```python
allowed = authz.check_many(user, "edit", doc_ids)
```

### Enforce on the server, always

While we are on buttons: hiding the Edit button from Alice is **user interface.** It is not security. She can send the `PATCH` with curl. The check that counts is the one in the service.

### Do you need this yet?

With one backend, **the `can()` function from the previous step is the right design**, and a separate service would be premature. The move is justified when several services need the same answers, or when the permission model itself becomes a product feature. Saying so is part of a good answer.

### Reading the diagram

A new box: authz service, with an arrow from the docs service labelled "check". Note that the request still flows through the docs service to the database. The authz service is consulted. It is not in the data path.

### What an interviewer will push on

*"Your authorisation service is down. What happens to the product?"* Requests that need a decision are denied, so that is a major incident and the design must make it unlikely: stateless replicas across zones, a local cache or sidecar for decisions, a short timeout and careful policy deploys. I would not fail open.

> **New words**
> - **Policy decision point:** the component that evaluates the rules and answers allow or deny.
> - **Policy enforcement point:** the component that asks for the decision and acts on it.
> - **Fail closed:** deny the operation when a decision cannot be obtained.

### Check yourself

**1. The UI hides the Delete button for viewers. Is deletion protected?**
No. The API can be called directly. The server must check the permission.

**2. In the split between deciding and enforcing, which stays in each service?**
Enforcing. Deciding is centralised.

## 4
### How do you write the rules down?

We know where the decision is made. There remains the question of **what a rule looks like.** There are three common models, and the clearest way to learn them is to take one product as it grows and watch each one stop being enough.

### RBAC: by role

The product has three kinds of user. So you define roles and say what each may do:

| Role | View | Edit | Delete | Manage billing |
|---|---|---|---|---|
| Viewer | ✓ | | | |
| Editor | ✓ | ✓ | | |
| Admin | ✓ | ✓ | ✓ | ✓ |

Alice is an editor, so Alice can edit. This is **role-based access control.** It is easy to explain to a customer, easy to audit and it is where almost every product should start.

**Where it breaks.** A customer says: *"Alice should edit the roadmap and only view the salary review."* Alice has one role. So you create `roadmap-editor`. Then `roadmap-editor-salary-viewer`. A year later there are **900 roles**, which is called role explosion. The problem is that roles describe a person, and the requirement is about a person **and a particular object.**

### ABAC: by attributes

Another customer's requirements:

- *Contractors can't open confidential documents*
- *Finance documents can only be edited during the quarter they belong to*
- *EU customer data may only be viewed by staff located in the EU*

None of these is about a role. They are **conditions on properties**: of the user, of the document and of the moment. That is **attribute-based access control**, and a rule reads like a sentence:

```cedar
forbid (principal, action == Action::"view", resource)
when {
  resource.confidential &&
  principal.employment == "contractor"
};
```

*Deny viewing when the resource is confidential and the person is a contractor.*

**Very expressive**, and good for compliance rules. **Where it gets hard:** answering "who can see document 42?" means evaluating every rule for every person, and a large set of interacting conditions becomes hard to reason about.

### ReBAC: by relationships

Now sharing, the way people actually use it. Alice shares a **folder** with the product **team**. Bob **joins** the team. A document is **moved into** the folder. Bob can now edit that document, **though nobody ever granted Bob anything about it.**

The permission follows a chain of relationships:

```
bob ──member of──▶ team:product
                      │ editor of
                      ▼
                   folder:roadmap
                      │ parent of
                      ▼
                   document:42      → bob can edit 42
```

This is **relationship-based access control.** You store facts of the form "X is a Y of Z":

```
team:product#member@user:bob
folder:roadmap#editor@team:product#member
document:42#parent@folder:roadmap
```

and a check is a **search for a path** from the object to the user. When Bob leaves the team, one fact is deleted and **his access to every document the team could reach disappears with it.**

This is the model behind Google Drive-like sharing. Google described their system in a paper called Zanzibar, and SpiceDB and OpenFGA are open implementations of the idea. **Where it gets hard:** it is more infrastructure, and deep graphs need care to stay fast.

### Choosing

| The sentence in the requirement | Model |
|---|---|
| "Admins can invite users" | **RBAC** |
| "Only EU staff can view EU records" | **ABAC** |
| "Anyone the folder is shared with can edit its files" | **ReBAC** |

A quick test: **is the answer determined by what the person is, by properties and circumstances or by how they are connected to this object?**

### Real products mix them

A document product typically has all three at once: org roles for administration, relationships for sharing and a few attribute rules for compliance. The check combines them, and **the usual ordering is that a deny wins**:

```
if tenant differs            → deny
if a forbid rule matches     → deny      (ABAC)
if a relationship path exists → allow    (ReBAC)
if the org role allows it    → allow     (RBAC)
otherwise                    → deny
```

### Reading the diagram

The boxes have not moved. This step is about what is inside the authz service. Take the question on the docs service box, "can alice view doc:plan?", and answer it three ways: with a role, with a condition and with a path.

### What an interviewer will push on

*"Design permissions for something like Google Docs."* Say relationship-based: users and groups as subjects, viewer, commenter and editor relations on documents and folders, inheritance through a parent relation. Then raise the two hard parts yourself, listing documents a user can see and revocation with caches, which are the next step.

> **New words**
> - **RBAC:** role-based access control. Permissions are granted to roles and roles to users.
> - **ABAC:** attribute-based access control. Permissions are decided by conditions on attributes of the user, resource and context.
> - **ReBAC:** relationship-based access control. Permissions follow from relationships between users, groups and objects.
> - **Role explosion:** the uncontrolled multiplication of roles to express fine-grained exceptions.

### Check yourself

**1. "Support agents can view a customer's account only while a ticket from that customer is open." Which model fits?**
ABAC, or a combination. The deciding factor is a condition on current state.

**2. Bob is removed from a team that could edit 3,000 documents. In ReBAC, how many facts must be deleted?**
One: his membership of the team.

## 5
### The two problems that remain

You have a decision service and a good model. Two things will still cause incidents or redesigns, and both make excellent things to raise before an interviewer does.

### Problem 1: caching an answer that stops being true

Checks are on every request, so it is natural to cache them: *"alice may view 42: yes, for 5 minutes."* Now play an afternoon.

| Time | Event |
|---|---|
| 2:58 | Alice opens the acquisition plan. Check: allowed. **Cached until 3:03** |
| 3:00 | The CEO realises Alice should never have had access, and **removes her** |
| 3:01 | The CEO, reassured, adds the price being offered to the document |
| 3:02 | Alice refreshes. **Cache says allowed.** She reads the price |

For an ordinary cache, five minutes of staleness is nothing. **For a permission cache, the stale direction is "someone can see what they have just been forbidden to see."**

What to do about it:

- **Keep TTLs short**, seconds and not minutes.
- **Invalidate on change.** A permission change publishes an event that drops affected entries.
- **Do not cache for sensitive objects or dangerous actions.** Check live.
- **Treat grants and revocations differently.** A new grant arriving 30 seconds late is an annoyance. A revocation arriving 30 seconds late can be a breach.

The Zanzibar paper names a subtle version of this the *new enemy problem*, which is exactly the 3:01 row: content added after a revocation must not be checked against permissions from before it. Their answer is to tag checks with a version of the data they must be at least as fresh as.

### Problem 2: "show me all the documents I can see"

Everything so far answered a question about **one known object.** Now build the home screen: *Alice's documents, newest first, 20 per page.*

The naive approach:

```python
docs = db.query("SELECT * FROM documents ORDER BY updated_at DESC")
visible = [d for d in docs if authz.check(alice, "view", d)]
return visible[:20]
```

Acme has **2 million documents.** This loads all of them and makes 2 million permission checks, to render one screen.

"Then fetch 20 and filter them" is no better: perhaps **3 of the 20** are visible to her, so you fetch another 20, and another. Pages have random sizes, the total count is wrong and a new employee who can see little waits half a minute.

**Authorisation has to be part of the query.** There are three standard ways:

**1. Express the rule in SQL**, when the model is simple enough:

```sql
SELECT d.* FROM documents d
WHERE d.tenant_id = :tenant
  AND (d.owner_id = :me
       OR d.folder_id IN (
           SELECT folder_id FROM folder_access
           WHERE user_id = :me))
ORDER BY d.updated_at DESC
LIMIT 20;
```

One query, properly paginated. This is the right answer more often than people expect.

**2. Ask the authorisation service for the set first.** "Which folders can Alice view?" returns 14 ids, and you query documents in those folders. Good when the set is small.

**3. Maintain an index of visibility.** A table of *user → visible document*, updated from change events. Fast to read and real work to keep correct, since one folder share can change millions of rows. It is what large search systems end up doing.

The sentence for an interview: **"Point checks are easy. List filtering is the hard part, and it has to be pushed into the query."**

### Do not forget the side doors

Once the main path is right, data leaks through everything else that reads it:

- **Search results and autocomplete**, which can reveal titles
- **Counts**: "14 results" when she can see 2
- **Exports and reports**, which often run as a privileged job
- **Notifications and digest emails**, which render content
- **Caches and CDNs**, keyed by URL and not by user
- **An AI assistant with retrieval**, which will happily summarise a document the asker may not read, unless retrieval filters by the asker's permissions

The last one is increasingly worth naming.

### The answer in thirty seconds

> "Every request is checked as subject, action, object, with tenant isolation first and backed by row-level security. Sharing is relationship-based, with org roles for admin actions, evaluated by a central service that fails closed. Point checks are cached for seconds and invalidated on revocation, and sensitive actions check live. For lists I push the permission filter into the query, and the same filter applies to search and to anything an AI feature retrieves."

### Reading the diagram

The finished system, for Alice. Ask it three questions and trace each: *may she view this document?* *Which documents may she view?* And *she was removed one second ago, may she still?* The first is one arrow. The other two are this step.

### What an interviewer will push on

*"Add an AI chatbot that answers questions from the company's documents. What's the security concern?"* The assistant must only retrieve content the asking user may read. Filter at retrieval time by their permissions, never rely on the prompt to keep secrets and keep any cached answers scoped per user.

> **New words**
> - **TTL:** time to live. How long a cached value may be used.
> - **Invalidation:** removing a cached value because the underlying facts changed.
> - **List filtering:** restricting a query's results to the objects the caller is permitted to see.

### Check yourself

**1. Permission checks are cached for 10 minutes. State the risk in one sentence.**
Someone whose access was revoked can keep reading, including content added after the revocation, for up to 10 minutes.

**2. Why not fetch 20 rows and then drop the ones the user may not see?**
Pages come back short or empty, counts are wrong and a user who can see little requires scanning a huge number of rows. The filter belongs in the query.

**3. Name one place other than the main API where authorisation is commonly forgotten.**
Any of: search and autocomplete, exports, digest emails, caches, AI retrieval.
