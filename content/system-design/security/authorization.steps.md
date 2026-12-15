## 1
Authentication answers who; authorisation answers what. A signed-in user changing 41 to 42 in a URL must not get someone else's document. Forgetting that second check is among the most common flaws in web APIs, and tests with a single user never reveal it.

## 2
Twenty services each with their own `if` statements means twenty places to change a rule, and an audit cannot say who can access what. When the rule changes, say to add a read-only role, the copy somebody missed becomes the hole.

## 3
One place defines the policy and logs decisions. The service still has to call it on every path, including exports and background jobs. Listing pages need care too: filter in the query, or the list reveals titles the user cannot open.

## 4
RBAC is simple until exceptions multiply into hundreds of roles. ABAC handles conditions; ReBAC handles sharing and nesting. Many systems combine them.

## 5
Revoking access for a departed employee should take effect quickly. If the authorisation service is unreachable, deny sensitive actions, and keep it highly available.
