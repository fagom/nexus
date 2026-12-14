## Going deeper

Client-side throttling needs no coordination: each client learns from its own rejections. It works poorly for clients that call rarely, which see too few samples. Deadlines should travel with requests so that work already abandoned is dropped at every hop. Queue discipline matters under overload: serving the newest first can keep more requests within their deadlines than strict first-come.

## Harder questions, answered

**How do you test this behaviour?** Load a service far past capacity in an isolated environment and check that goodput holds and that it recovers without restarts.

**Who decides criticality?** It should be set by the caller nearest the user and propagated, with limits on who may claim the highest level.
