---
title: Towers with separate entrances
level: intermediate
minutes: 10
summary: "A large housing estate: each tower with its own lobby, and a list of what's open to everybody. How to order code in the same way, what the classpath is, and why your program suddenly contains two versions of the same library."
outcomes:
  - Order packages by subject
  - Keep things invisible that nobody else needs
  - Read a dependency tree and resolve conflicts
  - Keep dependencies safe
key_points:
  - Package by feature, not by technology.
  - Without public, a class is visible only in its package. Use that.
  - Dependencies bring dependencies along. It's a tree.
  - Of two versions, one wins. With Maven the nearest, not the newest.
  - Every library is somebody else's code in your program.
references:
  - {kind: docs, title: "Introduction to the Dependency Mechanism", url: "https://maven.apache.org/guides/introduction/introduction-to-dependency-mechanism.html", source: Apache Maven, minutes: 20, why: "Transitive dependencies, scopes, dependencyManagement and BOMs."}
  - {kind: docs, title: "Modules", url: "https://dev.java/learn/modules/", source: dev.java, minutes: 25, why: "The module system: exports, requires, and what it's for."}
  - {kind: docs, title: "OpenRewrite", url: "https://docs.openrewrite.org/", source: Moderne, minutes: 8, why: "Keeps dependencies and code up to date with recipes instead of handiwork."}
interview:
  - q: What does NoSuchMethodError at runtime mean?
    level: intermediate
    a: "The code was compiled against one version of a library, but at runtime there's another on the classpath, without this method. Usually two dependencies bring along different versions of the same library, and the older one won. I look at mvn dependency:tree, find who brings it, and fix one version in dependencyManagement, preferably through a BOM."
  - q: How do you structure packages in a service?
    level: intermediate
    a: "By feature, so order, payment, customer, and not controller, service, repository. Then what's changed together lies together, and I can leave most classes package-private, only the entrance is public. With layers as packages, everything has to be public. The rules can be checked with ArchUnit or Spring Modulith."
---
A large housing estate in Pune, towers A to F. Every tower has its own lobby and its own rules. Residents of A don't just walk into B's laundry room. The management publishes a short list: *open to everyone are the pool, the gym and the reception*.

Without this order everyone would wander around everywhere, and nobody could rebuild anything without asking all the others.

## Packages: by subject

:::compare
title: Two ways to sort
tabs:
  - label: By technology
    text: |
      ```text
      shop.controller   OrderController, PaymentController, CustomerController
      shop.service      OrderService, PaymentService, CustomerService
      shop.repository   OrderRepository, PaymentRepository …
      ```
      For one change in orders, you go through three packages. And everything has to be `public`, since the packages need one another.
  - label: By subject
    text: |
      ```text
      shop.order        OrderController, OrderService (public), OrderRepository, PriceRules
      shop.payment      PaymentService (public), CardClient …
      ```
      What belongs together lies together. Only the entrance is `public`.
:::

If you write **nothing** in front of a class (`class PriceRules`), only its own package sees it. That's the most underrated word in Java, precisely because it isn't there. Whatever nobody sees, you can rebuild any time.

A finer lock comes with **modules** (`module-info.java`): there it says which packages a .jar exports at all. The JDK itself is built like this. For your own services, packages mostly suffice.

## The classpath: a list of places

`java -cp app.jar:lib/a.jar:lib/b.jar`. When Java needs a class, it looks through this list **from left to right** and takes the first it finds. If the same class is in there twice, the first one wins, silently.

## Who brought that along?

You add **one** library. It needs four others, and those more:

:::slides
title: The tree
nodes:
  m: service 0,1.6 Your app
  a: panel 4.6,0 web 3.1
  b: panel 4.6,3.2 report 1.4
  j1: doc 9.6,0 json 2.18
  j2: doc 9.6,3.2 json 2.9
frames:
  - title: "Two paths, one library"
    text: "`web` needs `json 2.18`, `report` needs `json 2.9`. Only **one** can be on the classpath."
    links: ["m -> a", "m -> b", "a -> j1", "b -> j2"]
    hot: [j1, j2]
  - title: "One wins"
    text: "Maven: the **nearest** in the tree, and if equal the one named first. Gradle: the **newest**."
    links: ["m -> a", "m -> b", "a ~> j1", "b ..> j2"]
    hot: [j1]
  - title: "If the wrong one wins"
    text: "`web` calls a method that doesn't exist yet in 2.9: `NoSuchMethodError`. **It compiles, and crashes in operation.**"
    links: ["m -> a", "m -> b", "a ..> j1", "b ~> j2", "a ~> j2: method missing"]
    hot: [j2]
:::

:::order
prompt: "`NoSuchMethodError: com.fasterxml.jackson…` How do you proceed?"
items:
  - "`./mvnw dependency:tree`, search for the library"
  - "Who brings which version?"
  - "Which one won?"
  - "Fix one version in `dependencyManagement`"
  - "Look at the tree again, run the tests"
why: "`NoSuchMethodError`, `ClassNotFoundException` and `NoClassDefFoundError` after an update almost always mean: a version conflict."
:::

:::quiz
questions:
  - q: "Your app names json 2.9 directly in its pom, web needs 2.18. Which one does Maven take?"
    options: ["2.18, the newer one", "2.9: what's directly in your file is the nearest", "Both", "It breaks off"]
    answer: 2
    why: "The nearest, not the newest! Hence you can enforce a version like this, and shoot yourself in the foot too."
  - q: "What's a BOM (bill of materials) for?"
    options: ["It lists costs", "It's a kind of .jar", "For licences", "A tested list of versions that fit together. You then leave out the version numbers"]
    answer: 4
    why: "Spring Boot brings one for several hundred libraries. So: don't set versions yourself without a reason, it knows better."
:::

## Somebody else's code

A typical service has 5 dependencies in the file and 90 in the tree. Each of them runs with all the rights of your program.

:::sort
prompt: Take the library, or write it yourself?
buckets: [Library, Do it yourself]
items:
  - {text: "Encrypt passwords", into: Library, why: "Never do cryptography yourself."}
  - {text: "Check whether a text is empty", into: Do it yourself, why: "`isBlank()`. For that you don't need 90 more classes."}
  - {text: "Read and write JSON", into: Library, why: "Hundreds of special cases, long solved."}
  - {text: "One method from a library that hasn't been maintained for six years", into: Do it yourself, why: "Ten lines of your own beat an abandoned dependency."}
:::

:::note
kind: tip
title: Three habits
text: "**Small steps:** update dependencies weekly through a bot (Renovate, Dependabot), not once a year with everything. **Scan:** a check for known holes in the build. **Clean up:** `dependency:analyze` shows what nobody uses any more. When Log4Shell came in December 2021, those teams were calm who could answer within minutes: where's it in use, and in which version?"
:::

The `scope` says when a library's needed: `test` only for tests, `runtime` only when running (a database driver), `provided` if it's already there at the destination. Whoever leaves everything on the default ships the test framework to production.

:::video
youtube_id: Xatr8AZLOsE
title: "Maven Tutorial - Crash Course"
channel: Marco Codes
minutes: 26
why: "pom.xml, the phases, dependencies and scopes in one real project."
:::

:::think
prompt: |
  A project with 40 packages has grown over six years. `order` uses `payment`, `payment` uses `customer`, `customer` uses `order`. Whoever changes one thing breaks another. You're to bring order into it without stopping for three months. How do you start?
answer: |
  A circle means: in truth these three are **one** big lump. None can be understood, tested or replaced alone.

  1. **Make it visible.** `jdeps` or an ArchUnit test shows which packages need which. Draw the picture for the team.
  2. **Freeze it.** A test that knows today's bad connections and only forbids **new** ones. From today on it no longer gets worse. That's one day's work and the most important step.
  3. **Cut one circle.** Why does `customer` need `order`? Often it's one small thing: "Show the number of orders on the customer page". Two ways:
     - Turn it round: `customer` defines an interface `OrderCount`, `order` implements it.
     - Or move it up: the page that needs both asks both.
  4. Close off entrances: give classes that nobody outside needs back their package visibility. The compiler shows you who was using them after all.
  5. Then the next circle. Always along with changes that are due anyway.

  What you don't do: "we're rewriting it into microservices". The same circle over the network is slower, and harder to find. First clean borders in the code, then, perhaps, separate services.
:::
