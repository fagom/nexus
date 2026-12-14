## Decisions and trade-offs

- **Roles** are easy to understand and multiply; **attributes** express context; **relationships** model sharing.
- **Central service or in each service:** central is consistent and on the critical path.
- **Caching decisions** speeds checks and delays revocation.

## How it fails

An endpoint checks login and not ownership, so changing an id reads another's data, the most common serious API flaw. A new route is added without any check. A list endpoint filters in the client. A removed employee keeps access through cached permissions or a long-lived token.

## In production

Deny by default and enforce on the server at the data access, not only at the route. Write tests that try each role against each sensitive operation, including another tenant's identifiers. Log denials and administrative grants. Review access periodically and make revocation take effect within a stated time.
