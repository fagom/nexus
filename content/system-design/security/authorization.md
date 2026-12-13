## The question

Once you know *who* is calling, you must decide *what they may do*: may Alice edit this document? May the billing service read card tokens? May this support agent see that customer's address? Authorisation bugs are consistently among the most common and most damaging web vulnerabilities ("broken access control" tops the OWASP Top 10), usually because a check was **missing** somewhere, not because the model was wrong.

## Models

**Role-based access control (RBAC).** Users get roles (`viewer`, `editor`, `admin`); roles grant permissions (`document.read`, `document.edit`). It's simple to understand and audit, and it fits most internal tools and B2B admin screens. It breaks down when permissions depend on *which* object: "editors may edit **their team's** documents" leads to a **role explosion** (`editor-team-17`, …).

**Attribute-based access control (ABAC).** Rules evaluate attributes of the subject, the resource, the action and the context: *allow if `user.department == doc.department` and `doc.classification != "secret"` and the request comes from a managed device during working hours*. It's very expressive and handles context, but it's harder to reason about ("why was this denied?") and to audit at scale. Policy engines such as OPA/Rego or AWS Cedar help.

**Relationship-based access control (ReBAC).** Permissions follow relationships in a graph: *Alice is a member of team X; team X is an editor of folder Y; folder Y contains document Z; so Alice can edit Z.* This is how Google Drive-style sharing works. Google's **Zanzibar** paper described a global system storing relationship tuples (`doc:Z#editor@team:X#member`) and answering "can user U do action A on object O?" with low latency. Open-source descendants include SpiceDB, OpenFGA and Ory Keto. ReBAC fits collaborative products with sharing, nested folders and organisations.

Real systems mix them: RBAC for admin functions, ReBAC for sharing, ABAC conditions for context such as IP, device or data classification.

## Where checks belong

- **In every service that owns the data**, at the point where it's accessed, not only in the UI or the gateway. The gateway can reject obviously unauthenticated requests; the service must still check that *this user* may touch *this object*.
- **Deny by default**: an endpoint without an explicit policy should refuse.
- **Object-level checks**: `GET /invoices/1043` must verify that invoice 1043 belongs to the caller's tenant. Missing this is the **IDOR** (insecure direct object reference) bug: change the id in the URL, see someone else's data.
- **Centralise the policy, distribute enforcement.** A shared library or policy service makes decisions consistently; each service calls it at its boundaries.

## Multi-tenant isolation

In SaaS, the most important rule is that tenant A never sees tenant B's data.

- Carry the **tenant id in the authenticated identity** (token claim), never trust it from a request parameter.
- Enforce it **in the data layer**, not just in application code: Postgres **row-level security** (`USING (tenant_id = current_setting('app.tenant')::uuid)`), separate schemas, or separate databases per large tenant.
- Include the tenant in cache keys, search queries, object storage prefixes and background jobs. Leaks often happen there rather than in the main API.
- Test isolation explicitly with automated cross-tenant access tests.

## Least privilege for services and people

- Each service gets its own identity and only the permissions it needs (cloud IAM roles, database users with narrow grants).
- Humans get time-bound, audited **just-in-time** elevation for production access instead of standing admin rights.
- Sensitive actions (export all customers, change payout account) may need step-up authentication or a second approver.

## Worked example: a document-collaboration product

- Model: ReBAC tuples, e.g. `org:acme#member@user:alice`, `folder:q3#viewer@org:acme#member`, `doc:plan#parent@folder:q3`. The check "can alice view doc:plan?" walks doc → folder → org → member.
- Scale: 50M documents, 2 billion tuples; checks at 100k/s with p99 under 10 ms using a Zanzibar-style service with caching and consistency tokens (so a check never uses permissions older than the document version being read).
- Listing ("show me all documents I can see") is the hard query. Precompute per-user indexes, or filter search results through batched checks.
- Admin console: RBAC (`support-agent`, `billing-admin`), with ABAC conditions requiring a managed device and an audit reason for viewing customer content.

## What interviewers probe

- **Mid level:** authn vs authz, RBAC, and checking ownership of every object accessed.
- **Senior:** choose RBAC/ABAC/ReBAC for the product, design tenant isolation in the data layer, and enforcement points across services.
- **Staff:** an organisation-wide authorisation service (Zanzibar-style), consistency and performance of checks and list filtering, auditability, least-privilege programmes for humans and services, and migrating legacy permission logic.
