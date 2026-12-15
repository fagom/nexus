### What this is about
Companies put one **gateway** between their teams and the model providers. It handles outages, limits spending and reuses answers, without ever showing one team's data to another.

### What you need to know
- **Fallback**: if one provider raises, try the next.
- A **quota** caps how many paid calls a team may make.
- A **cache** hit costs nothing, so check it first.
- A cache key must include everything that changes the answer, including who is asking.

### What you'll do
Run the first cell to see a failing provider. Then do both tasks.

## Task 1
Write the class `Gateway(providers, quota)` with `call(team, prompt)` returning the answer text. In order:
1. If this team asked this prompt before, return the cached answer.
2. If the team has made `quota` provider calls, raise `PermissionError`.
3. Count one call, then try providers in order; cache and return the first success.
4. If all fail, raise `RuntimeError`.

## Task 2
Write `cache_key(tenant, model, messages, temperature)`, `messages` being `(role, text)` pairs.

Return `None` unless `temperature` is 0 (other answers are meant to vary). Otherwise return a `hashlib` hash of JSON of tenant, model and messages. Joining strings would be wrong: `"ab" + "c"` equals `"a" + "bc"`.
