### What this is about
One bot looks like a person. Hundreds sharing a device and following the same account do not. You score accounts from their connections and respond in steps, so mistakes are recoverable.

### What you need to know
- **Graph signals**: shared devices, one-way follows.
- A rule score adds up several weak signs.
- **Graduated actions** (challenge, limit, block) suit uncertainty better than an immediate ban.
- Passing earlier challenges is evidence of a real person.

### What you'll do
Run the first cell: `follows` is `(follower, followed)` and `devices` maps account to device. Then do both tasks.

## Task 1
Write `score(user)`:
- +2 if 3 or more accounts use the same device
- +1 if the user follows someone and none of those follow back

Write `action(user)`: `"suspend"` at 3 or more, `"challenge"` at 2, else `"allow"`.

## Task 2
Write `action(score, history, verified)` with a score from 0 to 1.
1. Subtract 0.1 per `"passed"` in `history`, at most 0.3.
2. 0.95 or more: `"block"`; 0.75: `"limit"`; 0.5: `"challenge"`; else `"allow"`.
3. A verified account gets `"limit"` instead of `"block"`.
