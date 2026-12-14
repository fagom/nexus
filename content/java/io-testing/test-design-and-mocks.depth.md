## Going deeper

Mock the boundaries you own, not value objects or types you do not control. Stubbing answers questions; verification checks that something was done, and too much of it ties tests to implementation. A fake repository often reads better than many stubbings. Integration tests against the real database, for instance with Testcontainers, catch mistakes in SQL and mappings that mocks approve. Contract tests keep a client and a server agreeing.

## Harder questions, answered

**Why do tests pass and production fail?** The mock encoded your assumption about the dependency, not its behaviour.

**What is worth testing?** Branches, boundaries, failures and concurrency. Trivial accessors are not.
