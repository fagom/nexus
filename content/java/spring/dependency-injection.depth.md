## Going deeper

Spring builds bean definitions first, then instantiates them, applying post-processors that wrap beans in proxies for transactions, security, caching and async. That is why behaviour added by annotation works only on calls through the proxy, and not on `private` or self-invoked methods. Interfaces get JDK proxies or generated subclasses, which is why `final` classes and methods can block them. Conditions such as `@ConditionalOnMissingBean` let your own bean replace an auto-configured one.

## Harder questions, answered

**Why is field injection discouraged?** Dependencies are hidden, the class cannot be constructed simply in a test and fields cannot be final.

**How do you break a cycle?** Extract the shared responsibility into a third component. `@Lazy` hides the design problem.
