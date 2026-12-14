## Going deeper

Requests pass an ordered chain of filters that authenticate and store the result in a security context bound to the thread. Several chains can serve different paths, first match wins, so order them from specific to general. Method security uses proxies, with the same self-invocation limit as transactions. For resource servers Spring validates signed tokens; check issuer and audience, not only the signature.

## Harder questions, answered

**404 or 403 for another user's record?** 404 avoids confirming that it exists; be consistent.

**Where does authorisation belong for list endpoints?** In the query: filtering results afterwards leaks through counts and paging and wastes work.
