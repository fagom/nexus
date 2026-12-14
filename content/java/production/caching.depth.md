## Going deeper

Caffeine gives bounded size, expiry and `refreshAfterWrite`, which serves the old value while reloading and so avoids a stall. Spring's `@Cacheable` is convenient and proxy based, and its default key is made from the parameters, which may omit the tenant. Invalidating after a write races with a concurrent read that stores the old value; short expiry bounds the damage, versioned keys avoid it.

## Harder questions, answered

**How do you keep local caches consistent across instances?** Short expiry, or publish invalidation events and accept a brief window.

**What should not be cached?** Anything where staleness is unsafe, such as permissions just revoked or an account balance used to approve spending.
