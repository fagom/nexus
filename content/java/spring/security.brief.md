### What this is about
Two different mistakes leak data: an endpoint left open, and a logged-in user reading someone else's record by changing the id. Start from **deny by default**.

### What you need to know
- `requestMatchers(path).permitAll()` or `.hasRole("ADMIN")`; `anyRequest().authenticated()` comes last.
- 401 means not logged in; 403 means logged in but not allowed.
- A `Principal` parameter gives the caller's name.
- Answering 404 for someone else's note hides that it exists.

### What you'll do
Read the starter, which permits everything. Then do the task.

## Task 1
Secure the app (users `ada`, `bo`, `root`, password `pw`):
- `/health` is public; also permit `/error`, so status codes come through
- `/admin/**` needs role ADMIN
- everything else needs a login
- `GET /notes/{id}` returns a note only to its owner; a missing or someone else's note is **404**
