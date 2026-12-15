## Going deeper

A package is a namespace and an access boundary: without a modifier, a member is visible only inside its package, which is a useful way to hide implementation classes. The module system (Java 9) adds `module-info.java`, stating what a module requires and exports, and it enforces encapsulation even against reflection unless a package is opened. Most applications still run from the class path, where modules are ignored, while the JDK itself is modular, which is why old libraries that reach into internals need `--add-opens`. `jlink` builds a runtime containing only the modules you use.

## Harder questions, answered

**What happens with two versions of one library on the class path?** The first class found wins, so behaviour depends on ordering. Build tools resolve to one version; check the dependency tree and use a bill of materials to align families of libraries.

**How do you organise a large service?** By feature rather than by layer, so that most classes can stay package private and a change touches one place. Enforce the direction of dependencies with a test or with build modules.

## A worked example

```
com.shop.orders     OrderService (public), OrderRepository, OrderValidator
com.shop.billing    BillingService (public), InvoiceWriter
```

```java
module com.shop.orders {
    requires java.sql;
    exports com.shop.orders.api;
}
```

Only the `api` package is visible to other modules. A colleague cannot reach into the repository by accident, so you can rewrite it freely. Without modules, the same effect comes from keeping helpers package-private and checking the rules in a test with a tool such as ArchUnit.

## Common mistakes

- A `common` or `util` package that everything depends on and that depends on everything.
- Cycles between packages, which mean the two are really one unit.
- Ranges or floating versions in the build, so the same commit builds differently tomorrow. Lock versions.
- Excluding a transitive dependency without testing the path that used it.

## What interviewers probe

For senior roles the question is about boundaries: how you would split a large codebase, how you stop one team's internals becoming another's API, and how you handle a version conflict. Describe reading the dependency tree, choosing one version deliberately, testing the affected paths, and, if the two are truly incompatible, shading one copy under a different package name as a last resort. Mention that upgrades are easier when small and frequent than saved up for a year.

## Check yourself

**What is the difference between package-private and private?** Private is visible only inside the top-level class that declares it. Package-private, which has no keyword, is visible to every class in the same package, and is the right default for helpers that collaborate.

**Why can a build pass and the service still fail with `NoSuchMethodError`?** Your code was compiled against one version of a library, but dependency resolution put a different one on the runtime classpath. Compilation never saw the mismatch, because the calls into it are made by a third library.

## Before you move on

Open a project's dependency tree and find one library you did not know you shipped.

## In one minute

Expose little and know what you ship.
